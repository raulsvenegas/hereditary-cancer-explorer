
"""Audit the remaining study missense reference locally."""

import json
import hashlib

from pathlib import Path
from getpass import getpass
from collections import Counter, defaultdict

from db import get_connection, get_study_connection

from refseq_reference_catalogue import (
    build_public_catalogue,
    reference_key
)

from study_structure_mapping import validate_variant

from validate_study_structural_mapping import (
    query,
    verify_database,
    load_maps,
    load_study_annotations,
    parse_protein_change,
    parse_json
)

from audit_refseq_alignments import (
    consensus_mapping,
    local_window_matches
)

from import_mane_references import extract_accession


ROOT = (
    Path.home()
    / "hereditary_cancer_public_reference"
    / "refseq"
    / "ncbi_datasets"
)


# ==========================================
# 1. VALIDATE THE PUBLIC NCBI CATALOGUE
# ==========================================

def load_ncbi_extension():

    report = json.loads(
        (ROOT / "ncbi_refseq_extension.json")
        .read_text(encoding="utf-8")
    )

    package_hash = hashlib.sha256(
        (ROOT / "public_gene_catalogue.zip").read_bytes()
    ).hexdigest()

    if package_hash != report["package_sha256"]:
        raise ValueError("Public package hash mismatch")

    rows = report["references"]

    if len(rows) != 690:
        raise ValueError("Unexpected NCBI catalogue size")

    for row in rows:

        sequence = row["protein_sequence"]

        if sequence:

            sequence_hash = hashlib.sha256(
                sequence.encode("ascii")
            ).hexdigest()

            if sequence_hash != row["protein_sequence_sha256"]:
                raise ValueError("Sequence hash mismatch")

    print("NCBI public reference records:", len(rows))

    print("Public catalogue integrity: PASS")

    return rows


# ==========================================
# 2. AUDIT THE REMAINING PROTEIN REFERENCE
# ==========================================

def audit_remaining(public, row, reference, maps):

    sequence = reference["protein_sequence"]

    if not sequence:
        return "REFSEQ_SEQUENCE_UNAVAILABLE"

    change = parse_protein_change(row["hgvsp"])

    if change is None:
        return "INVALID_PROTEIN_HGVS"

    original, position, alternative = change

    nm = extract_accession(row["hgvsc"], "NM_")
    np = extract_accession(row["hgvsp"], "NP_")

    if (
        row["gene_symbol"] != row["catalogue_gene"]
        or nm != reference["refseq_transcript"]
        or np != reference["refseq_protein"]
        or nm != row["transcript_id"]
        or nm != extract_accession(row["study_hgvs"], "NM_")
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

        return "STUDY_CONSEQUENCE_REVIEW"

    candidates = [
        item for item in maps
        if item["gene_symbol"] == row["gene_symbol"]
        and item["map_id"] == item["uniprot_accession"]
    ]

    if len(candidates) != 1:
        return "CANONICAL_REFERENCE_AMBIGUOUS"

    selected = candidates[0]

    canonical = selected["isoform_sequence"]

    alignment, status = consensus_mapping(
        canonical,
        sequence
    )

    if alignment is None:
        return status

    print(
        "RefSeq consensus coverage:",
        round(alignment["refseq_coverage"] * 100, 4),
        "%"
    )

    print(
        "Canonical consensus coverage:",
        round(alignment["canonical_coverage"] * 100, 4),
        "%"
    )

    mapping = alignment["mapping"]

    if not local_window_matches(
        mapping,
        sequence,
        canonical,
        position
    ):

        return "RESIDUE_ALIGNMENT_AMBIGUOUS"

    canonical_position = mapping.get(position)

    if canonical[canonical_position - 1] != original:
        return "CANONICAL_RESIDUE_MISMATCH"

    models = query(public, """
        SELECT
            m.model_id,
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
        return "NO_STRUCTURAL_COVERAGE"

    print("Unique local sequence context: PASS")
    print("Reference amino acid: PASS")
    print("Structural coverage: PASS")

    print(
        "Shifted canonical position:",
        position != canonical_position
    )

    print(
        "Available structural models:",
        len(models)
    )

    print(
        "Confidence category:",
        models[0]["confidence_category"]
    )

    return "COMPUTATIONAL_STRUCTURE_MAPPING_CANDIDATE"


# ==========================================
# 3. FULL STUDY AUDIT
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

        existing = build_public_catalogue(public)

        extension = load_ncbi_extension()

        catalogue = existing + extension

        index = defaultdict(list)

        for reference in catalogue:

            index[reference_key(reference)].append(
                reference
            )

        if len(index) != 999:
            raise ValueError("Unexpected combined catalogue")

        maps = load_maps(public)

        extension_keys = {
            reference_key(item)
            for item in extension
        }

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

            raise ValueError("Unexpected VEP snapshots")

        preferred = [
            row for row in transcripts
            if row["preferred_annotation"] == 1
            and row["exact_study_transcript"] == 1
            and "missense_variant" in (
                parse_json(row["consequence_terms"]) or []
            )
        ]

        if len(preferred) != 64 or len({
            row["study_hgvs"]
            for row in preferred
        }) != 64:

            raise ValueError("Unexpected missense catalogue")

        statuses = Counter()
        newly_audited = 0

        for row in preferred:

            status, result = validate_variant(
                public,
                row,
                index,
                catalogue
            )

            if status == "ALIGNMENT_REVIEW_REQUIRED":

                key = (
                    row["gene_symbol"],
                    extract_accession(row["hgvsc"], "NM_"),
                    extract_accession(row["hgvsp"], "NP_")
                )

                matches = index.get(key, [])

                if key in extension_keys and len(matches) == 1:

                    print("\n--- REMAINING REFERENCE ALIGNMENT ---")

                    status = audit_remaining(
                        public,
                        row,
                        matches[0],
                        maps
                    )

                    newly_audited += 1

            statuses[status] += 1

        print("\n--- FINAL MISSENSE AUDIT ---")

        print(json.dumps(dict(statuses), indent=2))

        exact = statuses[
            "REFERENCE_STRUCTURE_MAPPING_PASS"
        ]

        computational = statuses[
            "COMPUTATIONAL_STRUCTURE_MAPPING_CANDIDATE"
        ]

        print("New references audited:", newly_audited)

        print("Exact mappings:", exact)

        print("Computational candidates:", computational)

        print(
            "Total structural correspondences:",
            exact + computational,
            "/ 64"
        )

        print(
            "Pending:",
            64 - exact - computational
        )

    finally:

        public.close()

    print("\nFINAL MISSENSE AUDIT: COMPLETE")
    print("No external network requests.")
    print("No private variant records exported.")
    print("No database records modified.")


if __name__ == "__main__":

    main()
