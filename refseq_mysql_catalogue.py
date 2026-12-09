
"""Public MANE and RefSeq catalogue backed by MySQL."""

import json
import hashlib

from collections import Counter


EXPECTED_SOURCES = {
    "MANE": 73,
    "UNIPROT_REFSEQ": 236,
    "NCBI_REFSEQ": 690
}

EXACT_STATUSES = {
    "EXACT_MANE_PROTEIN_MAPPING",
    "EXACT_REFSEQ_PROTEIN_SEQUENCE",
    "EXACT_NCBI_PROTEIN_SEQUENCE"
}

UNRESOLVED_STATUSES = {
    "NO_EXACT_LOCAL_ENSEMBL_REFERENCE",
    "NO_IDENTICAL_LOCAL_SEQUENCE"
}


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


def decode_json(value):

    if isinstance(value, dict):
        return dict(value)

    return json.loads(value)


def build_public_catalogue(connection):

    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute("SELECT DATABASE() AS db")

        require(
            cursor.fetchone()["db"]
                == "hereditary_cancer_l10",
            "Unexpected database"
        )

        cursor.execute("""
            SELECT gene_symbol
            FROM genes
        """)

        public_genes = {
            row["gene_symbol"]
            for row in cursor.fetchall()
        }

        cursor.execute("""
            SELECT
                r.reference_id,
                r.gene_symbol,
                r.refseq_transcript,
                r.refseq_protein,
                r.sequence_sha256,
                r.map_id,
                r.reference_source,
                r.validation_status,
                r.metadata_json,
                s.amino_acid_sequence,
                s.protein_length,
                m.isoform_sha256 AS map_sequence_sha256,
                m.uniprot_accession AS map_accession
            FROM refseq_references AS r
            JOIN refseq_protein_sequences AS s
                ON r.sequence_sha256 = s.sequence_sha256
            LEFT JOIN protein_coordinate_maps AS m
                ON r.map_id = m.map_id
            ORDER BY
                CASE r.reference_source
                    WHEN 'MANE' THEN 1
                    WHEN 'UNIPROT_REFSEQ' THEN 2
                    WHEN 'NCBI_REFSEQ' THEN 3
                    ELSE 4
                END,
                r.reference_id
        """)

        rows = cursor.fetchall()

    finally:

        cursor.close()

    catalogue = []
    keys = set()
    sources = Counter()
    covered_genes = set()
    unique_sequences = set()
    exact_count = 0

    for stored in rows:

        metadata = decode_json(
            stored["metadata_json"]
        )

        sequence = stored["amino_acid_sequence"]

        key = reference_key(stored)

        require(
            reference_key(metadata) == key,
            f"Reference metadata mismatch: {key}"
        )

        require(
            key not in keys,
            f"Duplicate reference: {key}"
        )

        require(
            bool(sequence),
            f"Missing sequence: {key}"
        )

        require(
            len(sequence) == stored["protein_length"],
            f"Sequence length mismatch: {key}"
        )

        require(
            sequence_hash(sequence)
                == stored["sequence_sha256"],
            f"Sequence hash mismatch: {key}"
        )

        original_hash = (
            metadata.get("refseq_sequence_sha256")
            or metadata.get("protein_sequence_sha256")
        )

        require(
            original_hash == stored["sequence_sha256"],
            f"Original sequence hash mismatch: {key}"
        )

        original_status = (
            metadata.get("validation_status")
            or metadata.get("resolution")
        )

        require(
            original_status == stored["validation_status"],
            f"Validation status mismatch: {key}"
        )

        original_map = (
            metadata.get("map_id")
            or metadata.get("resolved_map_id")
            or None
        )

        require(
            original_map == stored["map_id"],
            f"Coordinate map mismatch: {key}"
        )

        if stored["map_id"] is not None:

            require(
                original_status in EXACT_STATUSES,
                f"Unexpected exact mapping status: {key}"
            )

            require(
                stored["map_sequence_sha256"]
                    == stored["sequence_sha256"],
                f"Mapped sequence mismatch: {key}"
            )

            original_accession = (
                metadata.get("uniprot_accession")
                or metadata.get("resolved_accession")
            )

            require(
                original_accession
                    == stored["map_accession"],
                f"UniProt accession mismatch: {key}"
            )

            exact_count += 1

        else:

            require(
                original_status in UNRESOLVED_STATUSES,
                f"Unexpected unresolved status: {key}"
            )

        # Reconstruct the original catalogue format.


        # Preserve the original MANE compatibility fields.

        if stored["reference_source"] == "MANE":

            resolution_map = {
                "EXACT_MANE_PROTEIN_MAPPING":
                    "EXACT_MANE_PROTEIN_MAPPING",

                "NO_EXACT_LOCAL_ENSEMBL_REFERENCE":
                    "NO_IDENTICAL_LOCAL_SEQUENCE"
            }

            metadata["resolution"] = resolution_map[
                metadata["validation_status"]
            ]

            metadata["resolved_map_id"] = (
                metadata.get("map_id") or None
            )

            metadata["resolved_accession"] = (
                metadata.get("uniprot_accession") or None
            )

        metadata["protein_sequence"] = sequence

        catalogue.append(metadata)

        keys.add(key)
        covered_genes.add(key[0])
        sources[stored["reference_source"]] += 1

        unique_sequences.add(
            stored["sequence_sha256"]
        )

    require(
        len(catalogue) == 999,
        "Unexpected catalogue size"
    )

    require(
        len(keys) == 999,
        "Unexpected unique reference count"
    )

    require(
        len(covered_genes) == 68
        and covered_genes == public_genes,
        "Incomplete public gene coverage"
    )

    require(
        dict(sources) == EXPECTED_SOURCES,
        "Unexpected source distribution"
    )

    require(
        len(unique_sequences) == 562,
        "Unexpected unique sequence count"
    )

    require(
        exact_count == 271,
        "Unexpected exact mapping count"
    )

    return catalogue


def load_alignment_audits(connection):

    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute("SELECT DATABASE() AS db")

        require(
            cursor.fetchone()["db"]
                == "hereditary_cancer_l10",
            "Unexpected database"
        )

        cursor.execute("""
            SELECT
                r.gene_symbol,
                r.refseq_transcript,
                r.refseq_protein,
                a.alignment_status,
                a.audit_json
            FROM refseq_alignment_audits AS a
            JOIN refseq_references AS r
                ON a.reference_id = r.reference_id
            ORDER BY a.reference_id
        """)

        rows = cursor.fetchall()

    finally:

        cursor.close()

    audits = {}

    for stored in rows:

        metadata = decode_json(
            stored["audit_json"]
        )

        key = reference_key(stored)

        require(
            reference_key(metadata) == key,
            f"Alignment reference mismatch: {key}"
        )

        require(
            metadata["status"]
                == stored["alignment_status"],
            f"Alignment status mismatch: {key}"
        )

        require(
            key not in audits,
            f"Duplicate alignment audit: {key}"
        )

        audits[key] = metadata

    require(
        len(audits) == 41,
        "Unexpected alignment audit count"
    )

    statuses = Counter(
        row["status"]
        for row in audits.values()
    )

    require(
        statuses == {
            "COMPUTATIONAL_ALIGNMENT_CANDIDATE": 10,
            "INSUFFICIENT_EXACT_COVERAGE": 31
        },
        "Unexpected alignment status distribution"
    )

    return audits
