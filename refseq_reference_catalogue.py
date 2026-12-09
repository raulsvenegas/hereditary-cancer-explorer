
"""Unified public MANE and RefSeq reference catalogue."""

import json
import hashlib

from pathlib import Path
from getpass import getpass
from collections import Counter, defaultdict

from db import get_connection, get_study_connection

from validate_study_structural_mapping import (
    build_public_catalogue as build_mane_catalogue,
    load_maps,
    validate_variant,
    verify_database,
    load_study_annotations,
    parse_json
)

from import_mane_references import extract_accession


EXTENSION_PATH = (
    Path.home()
    / "hereditary_cancer_public_reference"
    / "refseq"
    / "2026_04"
    / "refseq_extension.json"
)


def require(condition, message):

    if not condition:
        raise ValueError(message)


def reference_key(row):

    return (
        row["gene_symbol"],
        row["refseq_transcript"],
        row["refseq_protein"]
    )


def sequence_hash(sequence):

    return hashlib.sha256(
        sequence.encode("ascii")
    ).hexdigest()


# ==========================================
# 1. BUILD AND VALIDATE UNIFIED CATALOGUE
# ==========================================

def build_public_catalogue(connection):

    mane = build_mane_catalogue(connection)

    maps = load_maps(connection)

    report = json.loads(
        EXTENSION_PATH.read_text(encoding="utf-8")
    )

    require(
        report["uniprot_release"] == "2026_04",
        "Unexpected UniProt release"
    )

    extension = report["references"]

    require(
        len(extension) == 236,
        "Unexpected RefSeq extension size"
    )

    catalogue = list(mane)

    keys = {
        reference_key(row)
        for row in mane
    }

    for row in extension:

        key = reference_key(row)

        require(
            key not in keys,
            "Duplicate RefSeq reference"
        )

        keys.add(key)

        sequence = row["protein_sequence"]

        require(
            bool(sequence),
            "Missing RefSeq sequence"
        )

        require(
            sequence_hash(sequence)
                == row["protein_sequence_sha256"],
            "RefSeq sequence hash mismatch"
        )

        candidates = [
            item for item in maps
            if item["gene_symbol"] == row["gene_symbol"]
            and item["uniprot_accession"]
                in row["source_accessions"]
            and item["isoform_sequence"] == sequence
        ]

        if row["resolution"] == (
            "EXACT_REFSEQ_PROTEIN_SEQUENCE"
        ):

            require(
                len(candidates) == 1,
                "Ambiguous RefSeq reference"
            )

            selected = candidates[0]

            require(
                selected["map_id"]
                    == row["resolved_map_id"]
                and selected["uniprot_accession"]
                    == row["resolved_accession"],
                "RefSeq coordinate map mismatch"
            )

        elif row["resolution"] == (
            "NO_IDENTICAL_LOCAL_SEQUENCE"
        ):

            require(
                not candidates
                and row["resolved_map_id"] is None
                and row["resolved_accession"] is None,
                "Unexpected unresolved mapping"
            )

        else:

            raise ValueError(
                "Unsupported reference status"
            )

        catalogue.append(row)

    require(
        len(catalogue) == 309,
        "Incomplete unified catalogue"
    )

    return catalogue


# ==========================================
# 2. DIAGNOSE REFERENCES OUTSIDE CATALOGUE
# ==========================================

def diagnose_reference(row, catalogue):

    nm = extract_accession(
        row["hgvsc"], "NM_"
    )

    np = extract_accession(
        row["hgvsp"], "NP_"
    )

    if not nm or not np:
        return "MISSING_VERSIONED_ACCESSION"

    same_gene = [
        item for item in catalogue
        if item["gene_symbol"] == row["gene_symbol"]
    ]

    if any(
        item["refseq_protein"] == np
        for item in same_gene
    ):
        return "EXACT_NP_OTHER_TRANSCRIPT"

    if any(
        item["refseq_protein"].split(".")[0]
            == np.split(".")[0]
        for item in same_gene
    ):
        return "NP_OTHER_VERSION"

    if any(
        item["refseq_transcript"] == nm
        for item in same_gene
    ):
        return "EXACT_NM_OTHER_PROTEIN"

    if any(
        item["refseq_transcript"].split(".")[0]
            == nm.split(".")[0]
        for item in same_gene
    ):
        return "NM_OTHER_VERSION"

    return "REFSEQ_PAIR_OUTSIDE_PUBLIC_CATALOGUE"


# ==========================================
# 3. AUDIT PRIVATE STUDY LOCALLY
# ==========================================

def audit_study(public, catalogue):

    index = defaultdict(list)

    for row in catalogue:
        index[reference_key(row)].append(row)

    password = getpass("Study MySQL password: ")

    study = get_study_connection(password)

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
            parse_json(row["consequence_terms"]) or []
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
    diagnostics = Counter()

    for row in preferred:

        status, result = validate_variant(
            public,
            row,
            index,
            catalogue
        )

        statuses[status] += 1

        if status == "ALTERNATIVE_REFSEQ_REFERENCE":

            diagnostics[
                diagnose_reference(row, catalogue)
            ] += 1

        elif status != "REFERENCE_STRUCTURE_MAPPING_PASS":

            diagnostics[status] += 1

    print("\n--- UNIFIED STRUCTURAL AUDIT ---")

    print(json.dumps(dict(statuses), indent=2))

    print("\n--- REMAINING REFERENCE DIAGNOSTICS ---")

    print(json.dumps(dict(diagnostics), indent=2))

    print(
        "\nMapped:",
        statuses["REFERENCE_STRUCTURE_MAPPING_PASS"],
        "/ 64"
    )


# ==========================================
# 4. MAIN
# ==========================================

def main():

    password = getpass("Public MySQL password: ")

    public = get_connection(password)

    try:

        verify_database(
            public,
            "hereditary_cancer_l10"
        )

        catalogue = build_public_catalogue(public)

        print("\n--- UNIFIED PUBLIC CATALOGUE ---")

        print("References:", len(catalogue))

        print("Genes:", len({
            row["gene_symbol"]
            for row in catalogue
        }))

        print(json.dumps(dict(Counter(
            row["resolution"]
            for row in catalogue
        )), indent=2))

        print("\nPUBLIC CATALOGUE VALIDATION: PASS")

        audit_study(public, catalogue)

    finally:

        public.close()

    print("\nUNIFIED REFSEQ AUDIT: COMPLETE")
    print("No external network requests.")
    print("No private variant records exported.")
    print("No database records modified.")


if __name__ == "__main__":

    main()
