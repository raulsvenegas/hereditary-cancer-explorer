
"""Unified MANE, RefSeq and NCBI structural mapping."""

import json

from collections import defaultdict, Counter
from getpass import getpass

from db import get_connection, get_study_connection

from refseq_reference_catalogue import (
    build_public_catalogue as build_previous_catalogue,
    reference_key
)

from study_structure_mapping import (
    validate_variant as validate_previous_variant
)

from audit_ncbi_remaining import load_ncbi_extension

from validate_study_structural_mapping import (
    query,
    load_maps,
    verify_database,
    load_study_annotations,
    parse_protein_change,
    parse_json
)

from audit_refseq_alignments import (
    consensus_mapping,
    local_window_matches
)

from import_mane_references import extract_accession


def require(condition, message):

    if not condition:
        raise ValueError(message)


# ==========================================
# 1. BUILD COMPLETE PUBLIC CATALOGUE
# ==========================================

def build_public_catalogue(connection):

    from refseq_mysql_catalogue import (
        build_public_catalogue as load_mysql_catalogue
    )

    return load_mysql_catalogue(connection)



# ==========================================
# 2. VALIDATE STRUCTURAL CORRESPONDENCES
# ==========================================

def validate_variant(
    connection,
    row,
    index,
    catalogue
):

    status, result = validate_previous_variant(
        connection,
        row,
        index,
        catalogue
    )

    # Preserve previous exact and computational mappings.

    if status != "ALIGNMENT_REVIEW_REQUIRED":
        return status, result

    nm = extract_accession(row["hgvsc"], "NM_")
    np = extract_accession(row["hgvsp"], "NP_")

    key = (row["gene_symbol"], nm, np)

    matches = index.get(key, [])

    if len(matches) != 1:
        return status, None

    reference = matches[0]

    if reference.get("source") != (
        "NCBI Datasets gene product report"
    ):
        return status, None

    if "missense_variant" not in (
        parse_json(row["consequence_terms"]) or []
    ):
        return "NON_MISSENSE_CONSEQUENCE", None

    # Validate original RefSeq consequence.

    sequence = reference["protein_sequence"]

    change = parse_protein_change(row["hgvsp"])

    if not sequence or change is None:
        return "PROTEIN_REFERENCE_REVIEW", None

    original, position, alternative = change

    if (
        row["gene_symbol"] != row["catalogue_gene"]
        or nm != row["transcript_id"]
        or nm != extract_accession(
            row["study_hgvs"], "NM_"
        )
        or row["genomic_match"] != 1
        or row["matched_protein_change"] != 1
        or row["exact_study_transcript"] != 1
        or row["preferred_annotation"] != 1
        or position != row["protein_start"]
        or position != row["protein_end"]
        or not 1 <= position <= len(sequence)
        or sequence[position - 1] != original
        or original == alternative
        or str(row["amino_acids"] or "").strip()
            != f"{original}/{alternative}"
    ):

        return "STUDY_CONSEQUENCE_REVIEW", None

    candidates = [
        item for item in load_maps(connection)
        if item["gene_symbol"] == row["gene_symbol"]
        and item["map_id"] == item["uniprot_accession"]
    ]

    if len(candidates) != 1:
        return "CANONICAL_REFERENCE_AMBIGUOUS", None

    selected = candidates[0]

    canonical = selected["isoform_sequence"]

    # Reproduce the conservative global alignment.

    alignment, alignment_status = consensus_mapping(
        canonical,
        sequence
    )

    if alignment is None:
        return alignment_status, None

    mapping = alignment["mapping"]

    if not local_window_matches(
        mapping,
        sequence,
        canonical,
        position
    ):

        return "RESIDUE_ALIGNMENT_AMBIGUOUS", None

    canonical_position = mapping.get(position)

    if (
        canonical_position is None
        or canonical[canonical_position - 1] != original
    ):

        return "CANONICAL_RESIDUE_MISMATCH", None

    # Find validated AlphaFold reference residues.

    models = query(connection, """
        SELECT
            m.model_id,
            m.model_version,
            r.model_position,
            r.plddt,
            r.confidence_category

        FROM alphafold_models m

        JOIN alphafold_residues r
            ON m.model_id = r.model_id
            AND m.model_version = r.model_version

        WHERE m.uniprot_accession = %s
          AND m.model_version = 6
          AND r.canonical_position = %s
          AND r.amino_acid = %s

        ORDER BY r.plddt DESC, m.model_id

    """, (
        selected["uniprot_accession"],
        canonical_position,
        original
    ))

    if not models:

        return "NO_STRUCTURAL_COVERAGE", None

    result = {
        "uniprot_accession":
            selected["uniprot_accession"],

        "map_id":
            "Computational alignment",

        "reference_resolution":
            "COMPUTATIONAL_ALIGNMENT_CANDIDATE",

        "original_amino_acid": original,

        "alternative_amino_acid": alternative,

        "refseq_position": position,

        "canonical_position": canonical_position,

        "refseq_coverage":
            alignment["refseq_coverage"],

        "canonical_coverage":
            alignment["canonical_coverage"],

        "models": models
    }

    return (
        "COMPUTATIONAL_STRUCTURE_MAPPING_CANDIDATE",
        result
    )


# ==========================================
# 3. COMPLETE REGRESSION TEST
# ==========================================

def main():

    public = get_connection(
        getpass("Public MySQL password: ")
    )

    try:

        verify_database(
            public,
            "hereditary_cancer_l10"
        )

        catalogue = build_public_catalogue(public)

        print("Public references:", len(catalogue))

        print("Public genes:", len({
            row["gene_symbol"]
            for row in catalogue
        }))

        index = defaultdict(list)

        for reference in catalogue:

            index[reference_key(reference)].append(
                reference
            )

        study = get_study_connection(
            getpass("Study MySQL password: ")
        )

        try:

            verify_database(
                study,
                "hereditary_cancer_etl"
            )

            variants, transcripts = (
                load_study_annotations(study)
            )

        finally:

            study.close()

        require(
            len({
                row["source_sha256"]
                for row in variants
            }) == 1,
            "Unexpected VEP snapshots"
        )

        preferred = [
            row for row in transcripts
            if row["preferred_annotation"] == 1
            and row["exact_study_transcript"] == 1
            and "missense_variant" in (
                parse_json(
                    row["consequence_terms"]
                ) or []
            )
        ]

        require(
            len(preferred) == 64
            and len({
                row["study_hgvs"]
                for row in preferred
            }) == 64,
            "Unexpected missense catalogue"
        )

        statuses = Counter()
        confidence = Counter()
        shifted = 0

        for row in preferred:

            status, result = validate_variant(
                public,
                row,
                index,
                catalogue
            )

            statuses[status] += 1

            if result:

                confidence[
                    result["models"][0]["confidence_category"]
                ] += 1

                if (
                    result["refseq_position"]
                    != result["canonical_position"]
                ):

                    shifted += 1

        print("\n--- COMPLETE MISSENSE REGRESSION ---")

        print(json.dumps(dict(statuses), indent=2))

        print("\n--- STRUCTURAL CONFIDENCE ---")

        print(json.dumps(dict(confidence), indent=2))

        print("Shifted canonical positions:", shifted)

        expected = {
            "REFERENCE_STRUCTURE_MAPPING_PASS": 61,
            "COMPUTATIONAL_STRUCTURE_MAPPING_CANDIDATE": 3
        }

        require(
            dict(statuses) == expected,
            "Unexpected final mapping results"
        )

        require(
            sum(confidence.values()) == 64,
            "Incomplete structural confidence coverage"
        )

        require(
            shifted == 4,
            "Unexpected shifted position count"
        )

    finally:

        public.close()

    print("\nCOMPLETE MISSENSE REGRESSION: PASS")
    print("Structural correspondences: 64 / 64")
    print("Exact mappings: 61")
    print("Computational candidates: 3")
    print("Pending references: 0")
    print("Reference structures only.")
    print("No external network requests.")
    print("No private variant records exported.")
    print("No database records modified.")


if __name__ == "__main__":

    main()
