
"""Extend study mapping with conservative computational alignments."""

import json

from pathlib import Path
from collections import defaultdict, Counter
from getpass import getpass

from db import get_connection, get_study_connection

from refseq_reference_catalogue import (
    build_public_catalogue,
    reference_key
)

from validate_study_structural_mapping import (
    validate_variant as validate_exact_variant,
    parse_protein_change,
    load_study_annotations,
    verify_database,
    load_maps,
    parse_json,
    query
)

from audit_refseq_alignments import (
    consensus_mapping,
    local_window_matches
)

from import_mane_references import extract_accession


REPORT = (
    Path.home()
    / "hereditary_cancer_public_reference"
    / "refseq"
    / "2026_04"
    / "refseq_alignment_candidates.json"
)


# ==========================================
# 1. VALIDATE STRUCTURAL MAPPING
# ==========================================

def validate_variant(
    connection,
    row,
    index,
    catalogue
):

    status, result = validate_exact_variant(
        connection,
        row,
        index,
        catalogue
    )

    # Preserve all existing exact mappings.

    if status != "NO_IDENTICAL_LOCAL_SEQUENCE":
        return status, result

    nm = extract_accession(
        row["hgvsc"], "NM_"
    )

    np = extract_accession(
        row["hgvsp"], "NP_"
    )

    key = (row["gene_symbol"], nm, np)

    references = index.get(key, [])

    if len(references) != 1:
        return "ALIGNMENT_REFERENCE_REVIEW", None

    reference = references[0]

    report = json.loads(
        REPORT.read_text(encoding="utf-8")
    )

    if report["uniprot_release"] != "2026_04":
        return "ALIGNMENT_RELEASE_MISMATCH", None

    candidates = [
        item for item in report["references"]
        if reference_key(item) == key
        and item["status"] ==
            "COMPUTATIONAL_ALIGNMENT_CANDIDATE"
    ]

    if len(candidates) != 1:
        return "ALIGNMENT_REVIEW_REQUIRED", None

    candidate = candidates[0]

    canonical_maps = [
        item for item in load_maps(connection)
        if item["gene_symbol"] == row["gene_symbol"]
        and item["map_id"] == item["uniprot_accession"]
        and item["uniprot_accession"] ==
            candidate["uniprot_accession"]
    ]

    if len(canonical_maps) != 1:
        return "CANONICAL_REFERENCE_REVIEW", None

    canonical_map = canonical_maps[0]

    if (
        canonical_map["isoform_sha256"]
        != candidate["canonical_sha256"]
    ):
        return "CANONICAL_SEQUENCE_CHANGED", None

    allowed = reference.get("source_accessions")

    if allowed and candidate["uniprot_accession"] not in allowed:
        return "REFERENCE_ACCESSION_MISMATCH", None

    sequence = reference["protein_sequence"]

    canonical = canonical_map["isoform_sequence"]

    change = parse_protein_change(
        row["hgvsp"]
    )

    if change is None:
        return "INVALID_PROTEIN_HGVS", None

    original, position, alternative = change

    # Validate the original study annotation.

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

    # Recompute the alignment rather than blindly
    # trusting the previously saved coordinates.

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

    saved_position = candidate[
        "residue_mapping"
    ].get(str(position))

    if canonical_position != saved_position:
        return "ALIGNMENT_REPRODUCIBILITY_REVIEW", None

    if canonical[canonical_position - 1] != original:
        return "CANONICAL_RESIDUE_MISMATCH", None

    # Find the corresponding reference residue
    # in every available AlphaFold model.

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
        candidate["uniprot_accession"],
        canonical_position,
        original
    ))

    if not models:
        return "NO_STRUCTURAL_COVERAGE", None

    result = {
        "uniprot_accession":
            candidate["uniprot_accession"],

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
# 2. FULL STUDY REGRESSION TEST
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

        if len({
            row["source_sha256"]
            for row in variants
        }) != 1:

            raise ValueError("Unexpected snapshots")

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

        if len(preferred) != 64 or len({
            row["study_hgvs"] for row in preferred
        }) != 64:

            raise ValueError("Unexpected missense catalogue")

        statuses = Counter()

        for row in preferred:

            status, result = validate_variant(
                public,
                row,
                index,
                catalogue
            )

            statuses[status] += 1

        print("\n--- FINAL MAPPING REGRESSION TEST ---")

        print(json.dumps(dict(statuses), indent=2))

        expected = {
            "REFERENCE_STRUCTURE_MAPPING_PASS": 61,
            "COMPUTATIONAL_STRUCTURE_MAPPING_CANDIDATE": 2,
            "ALTERNATIVE_REFSEQ_REFERENCE": 1
        }

        if dict(statuses) != expected:

            raise ValueError(
                "Unexpected structural mapping results"
            )

    finally:

        public.close()

    print("\nSTRUCTURAL MAPPING REGRESSION: PASS")
    print("Exact mappings: 61")
    print("Computational candidates: 2")
    print("Pending references: 1")
    print("No external network requests.")
    print("No private variant records exported.")
    print("No database records modified.")


if __name__ == "__main__":

    main()
