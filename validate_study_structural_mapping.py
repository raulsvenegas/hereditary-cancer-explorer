
"""Validate RefSeq protein consequences against local structural references."""

import json
import re
import hashlib

from pathlib import Path
from getpass import getpass
from collections import Counter, defaultdict
from urllib.parse import unquote

from db import get_connection, get_study_connection

from audit_study_protein_mapping import (
    verify_database,
    load_study_annotations,
    parse_json
)

from import_mane_references import extract_accession


ROOT = (
    Path.home()
    / "hereditary_cancer_public_reference"
    / "mane"
    / "1.5"
)

REPORT = ROOT / "mane_reference_catalogue.json"

AA3 = dict(zip(
    "Ala Cys Asp Glu Phe Gly His Ile Lys Leu "
    "Met Asn Pro Gln Arg Ser Thr Val Trp Tyr".split(),
    "ACDEFGHIKLMNPQRSTVWY"
))

AA1 = set(AA3.values())


# ==========================================
# 1. DATABASE ACCESS
# ==========================================

def query(connection, sql, params=()):

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(sql, params)
        return cursor.fetchall()

    finally:
        cursor.close()


def require(condition, message):

    if not condition:
        raise ValueError(message)


def sha256(sequence):

    return hashlib.sha256(
        sequence.encode("ascii")
    ).hexdigest()


# ==========================================
# 2. LOAD ALL VALIDATED COORDINATE MAPS
# ==========================================

def load_maps(connection):

    rows = query(connection, """
        SELECT
            m.map_id,
            p.gene_symbol,
            m.uniprot_accession,
            m.isoform_sequence,
            m.isoform_sha256,
            m.isoform_length,
            m.canonical_length,
            m.mapping_method

        FROM protein_coordinate_maps m

        JOIN uniprot_proteins p
            ON m.uniprot_accession =
                p.uniprot_accession

        WHERE m.validation_status = 'PASS'
          AND m.ensembl_release = 116
          AND m.uniprot_release = '2026_04'
    """)

    require(
        len(rows) == 176,
        "Incomplete coordinate map catalogue"
    )

    for row in rows:

        require(
            sha256(row["isoform_sequence"])
                == row["isoform_sha256"],
            "Invalid coordinate map sequence hash"
        )

        require(
            len(row["isoform_sequence"])
                == row["isoform_length"],
            "Invalid coordinate map sequence length"
        )

    return rows


# ==========================================
# 3. RESOLVE ALL PUBLIC MANE REFERENCES
# ==========================================

def build_public_catalogue(connection):

    report = json.loads(
        REPORT.read_text(encoding="utf-8")
    )

    require(
        report["release"] == "1.5",
        "Unexpected MANE release"
    )

    require(
        len(report["references"]) == 73,
        "Incomplete MANE catalogue"
    )

    maps = load_maps(connection)

    map_index = {
        row["map_id"]: row
        for row in maps
    }

    catalogue = []

    for original in report["references"]:

        record = dict(original)

        sequence = record["protein_sequence"]

        record["resolved_map_id"] = None

        record["resolved_accession"] = None

        if (
            not sequence
            or not record["protein_sequence_match"]
            or sha256(sequence)
                != record["refseq_sequence_sha256"]
            or sha256(sequence)
                != record["ensembl_sequence_sha256"]
        ):

            record["resolution"] = (
                "PUBLIC_SEQUENCE_REVIEW"
            )

            catalogue.append(record)
            continue

        if record["validation_status"] == (
            "EXACT_MANE_PROTEIN_MAPPING"
        ):

            selected = map_index.get(
                record["map_id"]
            )

            require(
                selected is not None
                and selected["gene_symbol"]
                    == record["gene_symbol"]
                and selected["uniprot_accession"]
                    == record["uniprot_accession"]
                and selected["isoform_sequence"]
                    == sequence,
                "Existing MANE mapping mismatch"
            )

            record["resolution"] = (
                "EXACT_MANE_PROTEIN_MAPPING"
            )

        else:

            candidates = [
                row for row in maps
                if row["gene_symbol"]
                    == record["gene_symbol"]
                and row["isoform_sequence"]
                    == sequence
            ]

            if len(candidates) == 1:

                selected = candidates[0]

                record["resolution"] = (
                    "EXACT_PROTEIN_SEQUENCE_ONLY"
                )

            elif not candidates:

                selected = None

                record["resolution"] = (
                    "NO_IDENTICAL_LOCAL_SEQUENCE"
                )

            else:

                selected = None

                record["resolution"] = (
                    "AMBIGUOUS_SEQUENCE_MAPPING"
                )

            print(
                "[PUBLIC REVIEW]",
                record["gene_symbol"],
                record["mane_status"],
                record["resolution"]
            )

        if selected is not None:

            record["resolved_map_id"] = (
                selected["map_id"]
            )

            record["resolved_accession"] = (
                selected["uniprot_accession"]
            )

        catalogue.append(record)

    return catalogue


# ==========================================
# 4. CHECK PROTEIN HGVS
# ==========================================

def parse_protein_change(hgvsp):

    text = unquote(str(hgvsp or ""))

    if ":p." not in text:
        return None

    change = text.split(":p.", 1)[1]

    if change.startswith("(") and change.endswith(")"):
        change = change[1:-1]

    match = re.fullmatch(
        r"([A-Za-z]{1,3})(\d+)([A-Za-z]{1,3})",
        change
    )

    if not match:
        return None

    original, position, alternative = match.groups()

    original = AA3.get(original, original)
    alternative = AA3.get(alternative, alternative)

    if original not in AA1 or alternative not in AA1:
        return None

    return original, int(position), alternative


# ==========================================
# 5. DIAGNOSE REFERENCES OUTSIDE MANE
# ==========================================

def diagnose_missing_pair(row, nm, np, catalogue):

    same_gene = [
        record for record in catalogue
        if record["gene_symbol"] == row["gene_symbol"]
    ]

    if any(
        record["refseq_protein"] == np
        for record in same_gene
    ):
        return "EXACT_NP_DIFFERENT_NM"

    if any(
        record["refseq_transcript"].split(".")[0]
            == nm.split(".")[0]
        for record in same_gene
    ):
        return "NM_VERSION_OR_PROTEIN_DIFFERS"

    if any(
        record["refseq_protein"].split(".")[0]
            == np.split(".")[0]
        for record in same_gene
    ):
        return "NP_VERSION_DIFFERS"

    return "ALTERNATIVE_REFSEQ_REFERENCE"


# ==========================================
# 6. VALIDATE INDIVIDUAL MISSENSE VARIANT
# ==========================================

def validate_variant(
    connection,
    row,
    index,
    catalogue
):

    if row["gene_symbol"] != row["catalogue_gene"]:

        return "GENE_REVIEW_REQUIRED", None

    nm = extract_accession(
        row["hgvsc"], "NM_"
    )

    np = extract_accession(
        row["hgvsp"], "NP_"
    )

    original_nm = extract_accession(
        row["study_hgvs"], "NM_"
    )

    if (
        not nm
        or not np
        or nm != original_nm
        or nm != row["transcript_id"]
    ):
        return "REFSEQ_IDENTIFIER_REVIEW", None

    candidates = index.get(
        (row["gene_symbol"], nm, np),
        []
    )

    if not candidates:

        return diagnose_missing_pair(
            row, nm, np, catalogue
        ), None

    if len(candidates) != 1:

        return "AMBIGUOUS_MANE_PAIR", None

    reference = candidates[0]

    if not reference["resolved_map_id"]:

        return reference["resolution"], None

    position = row["protein_start"]

    amino = str(
        row["amino_acids"] or ""
    ).strip().split("/")

    if (
        len(amino) != 2
        or any(aa not in AA1 for aa in amino)
        or amino[0] == amino[1]
        or not isinstance(position, int)
        or position < 1
        or position != row["protein_end"]
    ):

        return "INVALID_AMINO_ACID_CHANGE", None

    original, alternative = amino

    hgvs_change = parse_protein_change(
        row["hgvsp"]
    )

    if hgvs_change != (
        original, position, alternative
    ):

        return "PROTEIN_HGVS_MISMATCH", None

    sequence = reference["protein_sequence"]

    if (
        position > len(sequence)
        or sequence[position - 1] != original
    ):

        return "REFERENCE_AMINO_ACID_MISMATCH", None

    if (
        row["genomic_match"] != 1
        or row["matched_protein_change"] != 1
        or row["exact_study_transcript"] != 1
    ):

        return "STUDY_VALIDATION_REVIEW", None

    # Convert the original RefSeq protein position
    # into the validated UniProt canonical position.

    mapped = query(connection, """
        SELECT
            isoform_amino_acid,
            canonical_position,
            canonical_amino_acid,
            mapping_status

        FROM protein_residue_mappings

        WHERE map_id = %s
          AND isoform_position = %s

    """, (
        reference["resolved_map_id"],
        position
    ))

    if len(mapped) != 1:

        return "RESIDUE_MAPPING_UNAVAILABLE", None

    residue = mapped[0]

    if residue["isoform_amino_acid"] != original:

        return "ISOFORM_RESIDUE_MISMATCH", None

    if residue["mapping_status"] == "ALTERNATIVE_SEGMENT":

        return "NO_CANONICAL_RESIDUE_EQUIVALENT", None

    if (
        residue["mapping_status"]
            != "EXACT_RESIDUE_MAPPING"
        or residue["canonical_amino_acid"]
            != original
        or residue["canonical_position"] is None
    ):

        return "CANONICAL_RESIDUE_REVIEW", None

    canonical_position = residue["canonical_position"]

    # Find every AlphaFold model containing the
    # validated reference amino acid.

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
        reference["resolved_accession"],
        canonical_position,
        original
    ))

    if not models:

        return "NO_STRUCTURAL_COVERAGE", None

    result = {
        "uniprot_accession":
            reference["resolved_accession"],

        "map_id":
            reference["resolved_map_id"],

        "reference_resolution":
            reference["resolution"],

        "original_amino_acid": original,

        "alternative_amino_acid": alternative,

        "refseq_position": position,

        "canonical_position": canonical_position,

        "models": models
    }

    return "REFERENCE_STRUCTURE_MAPPING_PASS", result


# ==========================================
# 7. MAIN
# ==========================================

def main():

    print("--- STUDY STRUCTURAL MAPPING ---")

    public_password = getpass(
        "Public MySQL password: "
    )

    study_password = getpass(
        "Study MySQL password: "
    )

    public = get_connection(public_password)

    try:

        verify_database(
            public,
            "hereditary_cancer_l10"
        )

        catalogue = build_public_catalogue(public)

        print("\n--- PUBLIC REFERENCE RESOLUTION ---")

        print(json.dumps(dict(Counter(
            record["resolution"]
            for record in catalogue
        )), indent=2))

        index = defaultdict(list)

        for record in catalogue:

            index[(
                record["gene_symbol"],
                record["refseq_transcript"],
                record["refseq_protein"]
            )].append(record)

        study = get_study_connection(study_password)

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
            "Unexpected VEP snapshot count"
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
            len(preferred) == 64,
            "Unexpected missense annotation count"
        )

        require(
            len({
                row["study_hgvs"]
                for row in preferred
            }) == 64,
            "Duplicate preferred missense references"
        )

        statuses = Counter()
        confidence = Counter()
        methods = Counter()
        metrics = Counter()

        for row in preferred:

            status, result = validate_variant(
                public,
                row,
                index,
                catalogue
            )

            statuses[status] += 1

            if result is None:
                continue

            metrics["structural_matches"] += 1

            methods[
                result["reference_resolution"]
            ] += 1

            if (
                result["refseq_position"]
                != result["canonical_position"]
            ):

                metrics["shifted_positions"] += 1

            if len(result["models"]) > 1:

                metrics["multiple_structural_models"] += 1

            best = result["models"][0]

            confidence[
                best["confidence_category"]
            ] += 1

        print("\n--- STUDY STRUCTURAL AUDIT ---")

        print(json.dumps(dict(statuses), indent=2))

        print("\n--- REFERENCE MAPPING METHODS ---")

        print(json.dumps(dict(methods), indent=2))

        print("\n--- BEST AVAILABLE RESIDUE CONFIDENCE ---")

        print(json.dumps(dict(confidence), indent=2))

        print("\n--- STRUCTURAL MAPPING SUMMARY ---")

        print("Original missense references:", len(preferred))

        print(
            "Reference structure mappings:",
            metrics["structural_matches"]
        )

        print(
            "References requiring review:",
            len(preferred) - metrics["structural_matches"]
        )

        print(
            "Shifted canonical positions:",
            metrics["shifted_positions"]
        )

        print(
            "Multiple structural models:",
            metrics["multiple_structural_models"]
        )

    finally:

        public.close()

    print("\nSTUDY STRUCTURAL MAPPING AUDIT: COMPLETE")
    print("Reference structures only.")
    print("No mutant structures generated.")
    print("Aggregate study statistics only.")
    print("No private variant records exported.")
    print("No external network requests.")
    print("No database records modified.")


if __name__ == "__main__":

    main()
