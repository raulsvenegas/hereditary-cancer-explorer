
"""Import public MANE references and audit local study compatibility."""

import csv
import gzip
import json
import re
import hashlib

from pathlib import Path
from datetime import datetime, timezone
from getpass import getpass
from collections import Counter, defaultdict
from urllib.request import urlopen, Request
from urllib.parse import unquote

from db import get_connection, get_study_connection

from audit_study_protein_mapping import (
    read_rows,
    verify_database,
    load_references,
    load_study_annotations,
    parse_json
)


# ==========================================
# 1. PUBLIC REFERENCE CONFIGURATION
# ==========================================

RELEASE = "1.5"

ROOT = (
    Path.home()
    / "hereditary_cancer_public_reference"
    / "mane"
    / RELEASE
)

BASE_URL = (
    "https://ftp.ncbi.nlm.nih.gov/"
    "refseq/MANE/MANE_human/release_1.5/"
)

FILES = {
    "summary": "MANE.GRCh38.v1.5.summary.txt.gz",
    "refseq": "MANE.GRCh38.v1.5.refseq_protein.faa.gz",
    "ensembl": "MANE.GRCh38.v1.5.ensembl_protein.faa.gz"
}


def require(condition, message):

    if not condition:
        raise ValueError(message)


def sha256(data):

    return hashlib.sha256(data).hexdigest()


# ==========================================
# 2. DOWNLOAD PUBLIC MANE FILES
# ==========================================

def download(filename):

    ROOT.mkdir(parents=True, exist_ok=True)

    path = ROOT / filename
    url = BASE_URL + filename

    if path.exists():

        data = path.read_bytes()

        # Verify gzip integrity before reuse.
        gzip.decompress(data)

        print("[CACHED]", filename)

    else:

        print("[DOWNLOAD]", filename, flush=True)

        request = Request(
            url,
            headers={
                "User-Agent": "HereditaryCancerExplorer/1.0"
            }
        )

        with urlopen(request, timeout=120) as response:

            data = response.read()

        # Validate the complete compressed file.
        gzip.decompress(data)

        temporary = path.with_suffix(".gz.tmp")

        temporary.write_bytes(data)
        temporary.replace(path)

        print("[OK]", filename)

    return path, {
        "source": "NCBI MANE",
        "source_url": url,
        "sha256": sha256(data),
        "size_bytes": len(data)
    }


# ==========================================
# 3. READ MANE SUMMARY
# ==========================================

def load_summary(path, genes):

    with gzip.open(
        path,
        "rt",
        encoding="utf-8"
    ) as handle:

        reader = csv.DictReader(
            handle,
            delimiter="\t"
        )

        required = {
            "symbol",
            "RefSeq_nuc",
            "RefSeq_prot",
            "Ensembl_nuc",
            "Ensembl_prot",
            "MANE_status"
        }

        require(
            required.issubset(reader.fieldnames or []),
            "Unexpected MANE summary columns"
        )

        rows = [
            row for row in reader
            if row["symbol"] in genes
        ]

    require(bool(rows), "No MANE references found")

    print("MANE records for catalogue:", len(rows))

    return rows


# ==========================================
# 4. READ PUBLIC PROTEIN FASTA SEQUENCES
# ==========================================

def load_fasta(path, wanted, prefix):

    sequences = {}

    pattern = re.compile(
        rf"(?<![A-Za-z0-9_])"
        rf"{prefix}\d+\.\d+"
        rf"(?![A-Za-z0-9_.])"
    )

    current = None
    parts = []

    def save_record():

        if current is None:
            return

        sequence = "".join(parts).upper()

        require(
            bool(sequence),
            "Empty protein sequence"
        )

        if current in sequences:

            require(
                sequences[current] == sequence,
                "Conflicting FASTA sequences"
            )

        sequences[current] = sequence

    with gzip.open(
        path,
        "rt",
        encoding="utf-8"
    ) as handle:

        for line in handle:

            line = line.strip()

            if line.startswith(">"):

                save_record()

                identifiers = set(
                    pattern.findall(line)
                ) & wanted

                require(
                    len(identifiers) <= 1,
                    "Ambiguous FASTA identifier"
                )

                current = (
                    next(iter(identifiers))
                    if identifiers
                    else None
                )

                parts = []

            elif current is not None:

                parts.append(line)

        save_record()

    return sequences


# ==========================================
# 5. VALIDATE PUBLIC MANE REFERENCES
# ==========================================

def validate_mane(rows, refseq, ensembl, references):

    result = []

    for row in rows:

        gene = row["symbol"]

        nm = row["RefSeq_nuc"]
        np = row["RefSeq_prot"]

        enst = row["Ensembl_nuc"]
        ensp = row["Ensembl_prot"]

        a = refseq.get(np)
        b = ensembl.get(ensp)

        candidates = references.get(
            (gene, ensp.split(".")[0]),
            []
        )

        exact = [
            ref for ref in candidates
            if ref["ensembl_protein_id"] == ensp
            and ref["ensembl_transcript_id"] == enst
        ]

        sequence_match = (
            a is not None
            and b is not None
            and a == b
        )

        matching_maps = [
            ref for ref in exact
            if sequence_match
            and ref["isoform_sequence"] == a
        ]

        selected = (
            matching_maps[0]
            if len(matching_maps) == 1
            else None
        )

        if a is None or b is None:

            status = "MANE_SEQUENCE_UNAVAILABLE"

        elif not sequence_match:

            status = "MANE_SEQUENCE_MISMATCH"

        elif not exact:

            status = "NO_EXACT_LOCAL_ENSEMBL_REFERENCE"

        elif not matching_maps:

            status = "LOCAL_SEQUENCE_MISMATCH"

        elif len(matching_maps) > 1:

            status = "AMBIGUOUS_LOCAL_MAP"

        else:

            status = "EXACT_MANE_PROTEIN_MAPPING"

        record = {
            "gene_symbol": gene,
            "refseq_transcript": nm,
            "refseq_protein": np,
            "ensembl_transcript": enst,
            "ensembl_protein": ensp,
            "mane_status": row["MANE_status"],
            "mane_release": RELEASE,
            "assembly": "GRCh38",
            "protein_sequence_match": sequence_match,
            "protein_sequence": a,
            "protein_length": len(a) if a else None,
            "refseq_sequence_sha256": (
                sha256(a.encode("ascii")) if a else None
            ),
            "ensembl_sequence_sha256": (
                sha256(b.encode("ascii")) if b else None
            ),
            "uniprot_accession": (
                selected["uniprot_accession"]
                if selected else None
            ),
            "map_id": (
                selected["map_id"]
                if selected else None
            ),
            "validation_status": status,
            "source_record": row
        }

        result.append(record)

        print(
            "[MANE]",
            gene,
            row["MANE_status"],
            status
        )

    return result


# ==========================================
# 6. LOCAL PRIVATE STUDY AUDIT
# ==========================================

def extract_accession(value, prefix):

    value = unquote(str(value or "")).strip()

    match = re.match(
        rf"^({prefix}\d+\.\d+)(?=:|$)",
        value
    )

    return match.group(1) if match else None


def audit_study(rows, catalogue):

    index = defaultdict(list)

    for record in catalogue:

        key = (
            record["gene_symbol"],
            record["refseq_transcript"],
            record["refseq_protein"]
        )

        index[key].append(record)

    stats = Counter()

    preferred = [
        row for row in rows
        if row["preferred_annotation"] == 1
        and row["exact_study_transcript"] == 1
    ]

    for row in preferred:

        terms = parse_json(
            row["consequence_terms"]
        ) or []

        if "missense_variant" not in terms:
            continue

        stats["preferred_missense_annotations"] += 1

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
            not nm or not np
            or nm != original_nm
            or nm != row["transcript_id"]
        ):

            stats["REFSEQ_IDENTIFIER_REVIEW"] += 1
            continue

        if row["gene_symbol"] != row["catalogue_gene"]:

            stats["GENE_REVIEW_REQUIRED"] += 1
            continue

        candidates = index.get(
            (row["gene_symbol"], nm, np),
            []
        )

        if not candidates:

            stats["NO_EXACT_MANE_PAIR"] += 1
            continue

        if len(candidates) != 1:

            stats["AMBIGUOUS_MANE_PAIR"] += 1
            continue

        record = candidates[0]

        if record["validation_status"] != (
            "EXACT_MANE_PROTEIN_MAPPING"
        ):

            stats[record["validation_status"]] += 1
            continue

        parts = str(
            row["amino_acids"] or ""
        ).split("/")

        position = row["protein_start"]

        if (
            len(parts) != 2
            or any(
                len(aa) != 1
                or aa not in "ACDEFGHIKLMNPQRSTVWY"
                for aa in parts
            )
            or parts[0] == parts[1]
            or not isinstance(position, int)
            or position < 1
            or position != row["protein_end"]
            or position > record["protein_length"]
        ):

            stats["PROTEIN_CHANGE_REVIEW"] += 1
            continue

        if record["protein_sequence"][position - 1] != parts[0]:

            stats["REFERENCE_AMINO_ACID_MISMATCH"] += 1
            continue

        if (
            row["genomic_match"] != 1
            or row["matched_protein_change"] != 1
        ):

            stats["STUDY_VALIDATION_REVIEW"] += 1
            continue

        stats["PRELIMINARY_MANE_PROTEIN_MATCH"] += 1

    return dict(stats)


# ==========================================
# 7. MAIN
# ==========================================

def main():

    print("--- MANE PUBLIC REFERENCE IMPORT ---")

    public_password = getpass(
        "Public MySQL password: "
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

    genes = {
        key[0] for key in references
    }

    require(
        len(genes) == 68,
        "Unexpected gene catalogue"
    )

    paths = {}
    provenance = {}

    for key, filename in FILES.items():

        paths[key], provenance[key] = download(
            filename
        )

    rows = load_summary(
        paths["summary"], genes
    )

    refseq_ids = {
        row["RefSeq_prot"]
        for row in rows
        if row["RefSeq_prot"].startswith("NP_")
    }

    ensembl_ids = {
        row["Ensembl_prot"]
        for row in rows
        if row["Ensembl_prot"].startswith("ENSP")
    }

    refseq = load_fasta(
        paths["refseq"], refseq_ids, "NP_"
    )

    ensembl = load_fasta(
        paths["ensembl"], ensembl_ids, "ENSP"
    )

    print("\n--- FASTA RETRIEVAL ---")

    print(
        "RefSeq sequences:",
        len(refseq), "/", len(refseq_ids)
    )

    print(
        "Ensembl sequences:",
        len(ensembl), "/", len(ensembl_ids)
    )

    catalogue = validate_mane(
        rows, refseq, ensembl, references
    )

    summary = {
        "genes_requested": len(genes),
        "genes_covered": len({
            row["gene_symbol"]
            for row in catalogue
        }),
        "mane_references": len(catalogue),
        "mane_status": dict(Counter(
            row["mane_status"]
            for row in catalogue
        )),
        "validation_status": dict(Counter(
            row["validation_status"]
            for row in catalogue
        )),
        "genes_without_mane": sorted(
            genes - {
                row["gene_symbol"]
                for row in catalogue
            }
        )
    }

    report = {
        "release": RELEASE,
        "assembly": "GRCh38",
        "processed_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "source_files": provenance,
        "summary": summary,
        "references": catalogue
    }

    destination = ROOT / "mane_reference_catalogue.json"

    destination.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("\n--- PUBLIC MANE SUMMARY ---")

    print(json.dumps(summary, indent=2))

    print("Public report:", destination)

    # All external downloads are completed
    # before accessing any private study records.

    study_password = getpass(
        "\nStudy MySQL password: "
    )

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

    audit = audit_study(
        transcripts, catalogue
    )

    print("\n--- PRIVATE STUDY MANE AUDIT ---")

    print(json.dumps(audit, indent=2))

    print("\nMANE REFERENCE AUDIT: COMPLETE")

    print("Only public reference files downloaded.")
    print("Private variants processed locally.")
    print("Aggregate study statistics only.")
    print("No private variant records exported.")
    print("No database records modified.")


if __name__ == "__main__":

    main()
