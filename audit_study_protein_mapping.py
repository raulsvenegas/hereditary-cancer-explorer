
"""Audit private VEP annotations against validated public protein references."""

import json
import re

from getpass import getpass
from collections import Counter, defaultdict
from urllib.parse import unquote

from db import get_connection, get_study_connection


AMINO_ACIDS = set("ACDEFGHIKLMNPQRSTVWY")


# ==========================================
# 1. DATABASE ACCESS
# ==========================================

def read_rows(connection, sql):

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(sql)
        return cursor.fetchall()

    finally:
        cursor.close()


def verify_database(connection, expected):

    rows = read_rows(
        connection,
        "SELECT DATABASE() AS db"
    )

    if rows[0]["db"] != expected:
        raise ValueError("Unexpected database")


# ==========================================
# 2. IDENTIFIER VALIDATION
# ==========================================

def stable_id(identifier):

    return str(identifier or "").split(".")[0]


def resolve_identifier(raw, hgvs, prefix):

    pattern = rf"{prefix}\d+(?:\.\d+)?"

    identifiers = set()

    raw = str(raw or "").strip()

    if re.fullmatch(pattern, raw):
        identifiers.add(raw)

    hgvs = unquote(str(hgvs or ""))

    match = re.match(
        rf"^({pattern}):",
        hgvs
    )

    if match:
        identifiers.add(match.group(1))

    if not identifiers:
        return "", "MISSING"

    stable = {
        stable_id(value)
        for value in identifiers
    }

    versioned = {
        value for value in identifiers
        if "." in value
    }

    if len(stable) != 1 or len(versioned) > 1:
        return "", "CONFLICT"

    if versioned:
        return next(iter(versioned)), "VERSIONED"

    return next(iter(stable)), "UNVERSIONED"


def parse_json(value):

    if isinstance(value, (str, bytes, bytearray)):
        return json.loads(value)

    return value


# ==========================================
# 3. LOAD VALIDATED PUBLIC REFERENCES
# ==========================================

def load_references(connection):

    rows = read_rows(connection, """
        SELECT
            p.gene_symbol,
            v.uniprot_accession,
            v.ensembl_transcript_id,
            v.ensembl_protein_id,
            v.map_id,
            v.preliminary_genomic_eligible,
            m.isoform_sequence,
            m.isoform_length

        FROM ensembl_uniprot_validations v

        JOIN protein_coordinate_maps m
            ON v.map_id = m.map_id
            AND v.uniprot_accession =
                m.uniprot_accession

        JOIN uniprot_proteins p
            ON p.uniprot_accession =
                v.uniprot_accession

        WHERE m.validation_status = 'PASS'
          AND v.ensembl_release = 116
          AND v.uniprot_release = '2026_04'
    """)

    if len(rows) != 480:
        raise ValueError(
            "Incomplete public reference catalogue"
        )

    index = defaultdict(list)

    for row in rows:

        key = (
            row["gene_symbol"],
            stable_id(row["ensembl_protein_id"])
        )

        index[key].append(row)

    print("Public validated references:", len(rows))

    return index


# ==========================================
# 4. LOAD PRIVATE VEP ANNOTATIONS
# ==========================================

def load_study_annotations(connection):

    catalogue = read_rows(connection, """
        SELECT COUNT(*) AS total
        FROM study_web_catalog_cache
    """)

    print(
        "Study catalogue HGVS references:",
        catalogue[0]["total"]
    )

    variants = read_rows(connection, """
        SELECT
            source_sha256,
            study_hgvs,
            gene_symbol,
            validation_status,
            genomic_match,
            matched_protein_change
        FROM study_vep_variants
    """)

    transcripts = read_rows(connection, """
        SELECT
            t.source_sha256,
            t.study_hgvs,
            t.transcript_number,
            t.gene_symbol,
            t.transcript_id,
            t.protein_id,
            t.hgvsc,
            t.hgvsp,
            t.amino_acids,
            t.protein_start,
            t.protein_end,
            t.consequence_terms,
            t.exact_study_transcript,
            t.preferred_annotation,

            v.genomic_match,
            v.matched_protein_change,

            c.gene_symbol AS catalogue_gene,
            c.resolution_status

        FROM study_vep_transcripts t

        JOIN study_vep_variants v
            ON t.source_sha256 = v.source_sha256
            AND t.study_hgvs = v.study_hgvs

        LEFT JOIN study_web_catalog_cache c
            ON t.study_hgvs = c.study_hgvs
    """)

    print("VEP variant records:", len(variants))
    print("VEP transcript annotations:", len(transcripts))

    return variants, transcripts


# ==========================================
# 5. AUDIT INDIVIDUAL CONSEQUENCES
# ==========================================

def audit_annotation(row, references):

    terms = parse_json(row["consequence_terms"]) or []

    if "missense_variant" not in terms:
        return "OTHER_CONSEQUENCE", None

    amino = str(row["amino_acids"] or "").strip()

    parts = amino.split("/")

    if (
        len(parts) != 2
        or any(aa not in AMINO_ACIDS for aa in parts)
        or parts[0] == parts[1]
    ):
        return "UNSUPPORTED_AMINO_ACID_CHANGE", None

    original, alternative = parts

    position = row["protein_start"]

    if (
        not isinstance(position, int)
        or position < 1
        or position != row["protein_end"]
    ):
        return "INVALID_PROTEIN_POSITION", None

    if row["gene_symbol"] != row["catalogue_gene"]:
        return "STUDY_GENE_REVIEW_REQUIRED", None

    protein, protein_status = resolve_identifier(
        row["protein_id"],
        row["hgvsp"],
        "ENSP"
    )

    transcript, transcript_status = resolve_identifier(
        row["transcript_id"],
        row["hgvsc"],
        "ENST"
    )

    if "CONFLICT" in (
        protein_status,
        transcript_status
    ):
        return "IDENTIFIER_CONFLICT", None

    if not protein:
        return "ENSEMBL_PROTEIN_MISSING", None

    key = (
        row["gene_symbol"],
        stable_id(protein)
    )

    candidates = references.get(key, [])

    if transcript:

        candidates = [
            ref for ref in candidates
            if stable_id(ref["ensembl_transcript_id"])
                == stable_id(transcript)
        ]

    if not candidates:
        return "NO_VALIDATED_REFERENCE", None

    exact = [
        ref for ref in candidates
        if ref["ensembl_protein_id"] == protein
        and ref["ensembl_transcript_id"] == transcript
    ]

    if len(exact) != 1:

        if len(exact) > 1:
            return "AMBIGUOUS_REFERENCE", None

        if (
            protein_status != "VERSIONED"
            or transcript_status != "VERSIONED"
        ):
            return "REFERENCE_VERSION_UNCONFIRMED", None

        return "REFERENCE_VERSION_DIFFERS", None

    reference = exact[0]

    sequence = reference["isoform_sequence"]

    if (
        position > reference["isoform_length"]
        or position > len(sequence)
    ):
        return "POSITION_OUTSIDE_REFERENCE", None

    if sequence[position - 1] != original:
        return "REFERENCE_AMINO_ACID_MISMATCH", None

    if row["genomic_match"] != 1:
        return "GENOMIC_MATCH_UNCONFIRMED", None

    if row["matched_protein_change"] != 1:
        return "STUDY_PROTEIN_CHANGE_UNCONFIRMED", None

    if row["exact_study_transcript"] != 1:
        return "STUDY_TRANSCRIPT_UNCONFIRMED", None

    result = {
        "map_id": reference["map_id"],
        "position": position,
        "reference_aa": original,
        "alternative_aa": alternative,
        "local_genomic_eligible":
            reference["preliminary_genomic_eligible"]
    }

    return "PRELIMINARY_PROTEIN_MATCH", result


# ==========================================
# 6. AGGREGATE RESULTS
# ==========================================

def audit_snapshot(variants, transcripts, references):

    print("HGVS references:", len({
        row["study_hgvs"]
        for row in variants
    }))

    print("Transcript annotations:", len(transcripts))

    print("Stored VEP validation statuses:")

    print(json.dumps(dict(Counter(
        row["validation_status"]
        for row in variants
    )), indent=2))

    metrics = Counter()
    statuses = Counter()

    missense_variants = set()
    matched_variants = set()
    preferred_matches = set()

    for row in transcripts:

        if row["protein_id"]:
            metrics["with_protein_id"] += 1

        if row["hgvsp"]:
            metrics["with_protein_hgvs"] += 1

        if row["amino_acids"]:
            metrics["with_amino_acids"] += 1

        if row["exact_study_transcript"] == 1:
            metrics["exact_study_transcript"] += 1

        if row["preferred_annotation"] == 1:
            metrics["preferred_annotations"] += 1

        status, result = audit_annotation(
            row,
            references
        )

        statuses[status] += 1

        if status != "OTHER_CONSEQUENCE":
            missense_variants.add(row["study_hgvs"])

        if result is not None:

            matched_variants.add(row["study_hgvs"])

            if row["preferred_annotation"] == 1:
                preferred_matches.add(
                    row["study_hgvs"]
                )

            if result["local_genomic_eligible"] == 1:
                metrics["local_genomic_eligible_matches"] += 1

    print("\nAnnotation completeness:")

    print(json.dumps(dict(metrics), indent=2))

    print("\nProtein mapping audit:")

    print(json.dumps(dict(statuses), indent=2))

    print("\n--- VARIANT COVERAGE ---")

    print(
        "HGVS references with missense consequences:",
        len(missense_variants)
    )

    print(
        "HGVS references with preliminary protein matches:",
        len(matched_variants)
    )

    print(
        "HGVS references with preferred annotation matches:",
        len(preferred_matches)
    )

    print(
        "Missense references without preliminary matches:",
        len(missense_variants - matched_variants)
    )


# ==========================================
# 7. MAIN
# ==========================================

def main():

    print("--- STUDY PROTEIN MAPPING AUDIT ---")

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

        references = load_references(public)

    finally:

        public.close()

    study = get_study_connection(study_password)

    try:

        verify_database(
            study,
            "hereditary_cancer_etl"
        )

        variants, transcripts = load_study_annotations(
            study
        )

    finally:

        study.close()

    snapshots = sorted({
        row["source_sha256"]
        for row in variants
    })

    print("VEP source snapshots:", len(snapshots))

    if not snapshots:
        raise ValueError("No VEP snapshots found")

    for number, snapshot in enumerate(
        snapshots, start=1
    ):

        print(f"\n--- SOURCE SNAPSHOT {number} ---")

        audit_snapshot(
            [
                row for row in variants
                if row["source_sha256"] == snapshot
            ],
            [
                row for row in transcripts
                if row["source_sha256"] == snapshot
            ],
            references
        )

    print("\nSTUDY PROTEIN MAPPING AUDIT: COMPLETE")
    print("Variant-level structural validation: PENDING")
    print("Aggregate statistics only.")
    print("No individual variant records exported.")
    print("No external network requests.")
    print("No database records modified.")


if __name__ == "__main__":

    main()
