
"""Analyse predicted truncating consequences from stored VEP annotations."""

import json
import re

from urllib.parse import unquote
from getpass import getpass
from collections import Counter, defaultdict

from db import get_connection, get_study_connection

from study_structure_mapping_final import (
    build_public_catalogue
)

from refseq_reference_catalogue import reference_key

from validate_study_structural_mapping import (
    verify_database,
    load_study_annotations,
    parse_json
)

from import_mane_references import extract_accession


AA3 = dict(zip(
    "Ala Cys Asp Glu Phe Gly His Ile Lys Leu "
    "Met Asn Pro Gln Arg Ser Thr Val Trp Tyr".split(),
    "ACDEFGHIKLMNPQRSTVWY"
))

AA1 = set(AA3.values())


# ==========================================
# 1. PARSE PROTEIN HGVS
# ==========================================

def amino_acid(value):

    aa = AA3.get(value, value)

    return aa if aa in AA1 else None


def parse_truncation(hgvsp):

    text = unquote(str(hgvsp or ""))

    if ":p." not in text:
        return None

    change = text.split(":p.", 1)[1]

    if change.startswith("(") and change.endswith(")"):
        change = change[1:-1]

    # Nonsense substitution.

    match = re.fullmatch(
        r"([A-Za-z]{1,3})([1-9]\d*)(?:Ter|\*)",
        change
    )

    if match:

        original = amino_acid(match.group(1))
        position = int(match.group(2))

        if original is None:
            return None

        return {
            "type": "stop_gained",
            "reference_aa": original,
            "alternative_aa": None,
            "position": position,
            "stop_position": position,
            "conserved_length": position - 1,
            "altered_length": 0,
            "predicted_length": position - 1
        }

    # Frameshift with known or unknown termination.

    match = re.fullmatch(
        r"([A-Za-z]{1,3})([1-9]\d*)"
        r"([A-Za-z]{1,3})?fs"
        r"(?:(?:Ter|\*)([1-9]\d*|\?))?",
        change
    )

    if not match:
        return None

    original = amino_acid(match.group(1))
    position = int(match.group(2))

    alternative = (
        amino_acid(match.group(3))
        if match.group(3)
        else None
    )

    if original is None:
        return None

    if match.group(3) and alternative is None:
        return None

    if alternative == original:
        return None

    distance = match.group(4)

    distance = (
        int(distance)
        if distance and distance.isdigit()
        else None
    )

    if distance == 1:
        return None

    return {
        "type": "frameshift_variant",
        "reference_aa": original,
        "alternative_aa": alternative,
        "position": position,
        "stop_position": (
            position + distance - 1
            if distance is not None
            else None
        ),
        "conserved_length": position - 1,
        "altered_length": (
            distance - 1
            if distance is not None
            else None
        ),
        "predicted_length": (
            position + distance - 2
            if distance is not None
            else None
        )
    }


# ==========================================
# 2. VALIDATE ORIGINAL STUDY REFERENCE
# ==========================================

def analyse_truncation(row, index):

    terms = parse_json(
        row["consequence_terms"]
    ) or []

    supported = {
        "frameshift_variant",
        "stop_gained"
    }

    if not supported.intersection(terms):
        return "OTHER_CONSEQUENCE", None

    effect = parse_truncation(row["hgvsp"])

    if effect is None:
        return "PROTEIN_HGVS_REVIEW", None

    if effect["type"] not in terms:
        return "CONSEQUENCE_TYPE_MISMATCH", None

    nm = extract_accession(row["hgvsc"], "NM_")
    np = extract_accession(row["hgvsp"], "NP_")

    if (
        not nm or not np
        or nm != row["transcript_id"]
        or nm != extract_accession(
            row["study_hgvs"], "NM_"
        )
        or row["gene_symbol"] != row["catalogue_gene"]
    ):

        return "REFERENCE_IDENTITY_REVIEW", None

    if (
        row["genomic_match"] != 1
        or row["matched_protein_change"] != 1
        or row["preferred_annotation"] != 1
        or row["exact_study_transcript"] != 1
    ):

        return "STUDY_VALIDATION_REVIEW", None

    candidates = index.get(
        (row["gene_symbol"], nm, np),
        []
    )

    if len(candidates) != 1:
        return "REFSEQ_REFERENCE_REVIEW", None

    reference = candidates[0]

    sequence = reference["protein_sequence"]

    if not sequence:
        return "REFERENCE_SEQUENCE_UNAVAILABLE", None

    position = effect["position"]

    if (
        not 1 <= position <= len(sequence)
        or sequence[position - 1]
            != effect["reference_aa"]
    ):

        return "REFERENCE_AMINO_ACID_MISMATCH", None

    if row["protein_start"] != position:
        return "VEP_POSITION_REVIEW", None

    # A predicted stop outside the reference
    # protein is not necessarily a truncation.

    length = effect["predicted_length"]

    effect["reference_length"] = len(sequence)

    effect["refseq_transcript"] = nm

    effect["refseq_protein"] = np

    effect["reference_tail_replaced"] = (
        len(sequence) - position + 1
    )

    if length is None:

        effect["length_difference"] = None
        effect["length_ratio"] = None
        effect["length_status"] = "UNKNOWN_TERMINATION"

    else:

        effect["length_difference"] = (
            length - len(sequence)
        )

        effect["length_ratio"] = (
            length / len(sequence)
        )

        if length < len(sequence):

            effect["length_status"] = "SHORTER"

        elif length > len(sequence):

            effect["length_status"] = "LONGER"

        else:

            effect["length_status"] = "SAME_LENGTH"

    effect["interpretation"] = (
        "Predicted protein consequence. "
        "RNA stability and protein expression "
        "have not been established."
    )

    return "REFERENCE_CONSEQUENCE_CHECK_PASS", effect


# ==========================================
# 3. BASIC PARSER TESTS
# ==========================================

def test_parser():

    result = parse_truncation(
        "NP_004251.4:p.Cys525AlafsTer33"
    )

    assert result["conserved_length"] == 524
    assert result["altered_length"] == 32
    assert result["predicted_length"] == 556
    assert result["stop_position"] == 557

    result = parse_truncation(
        "NP_000000.1:p.(Arg100Ter)"
    )

    assert result["predicted_length"] == 99

    result = parse_truncation(
        "NP_000000.1:p.Arg100GlyfsTer?"
    )

    assert result["predicted_length"] is None

    assert parse_truncation(
        "NP_000000.1:p.Arg100Gly"
    ) is None

    print("HGVS parser tests: PASS")


# ==========================================
# 4. AUDIT ALL PREFERRED STUDY ANNOTATIONS
# ==========================================

def main():

    test_parser()

    public = get_connection(
        getpass("Public MySQL password: ")
    )

    try:

        verify_database(
            public,
            "hereditary_cancer_l10"
        )

        catalogue = build_public_catalogue(public)

    finally:

        public.close()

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

    snapshots = {
        row["source_sha256"]
        for row in variants
    }

    if len(snapshots) != 1:
        raise ValueError("Unexpected VEP snapshots")

    snapshot = next(iter(snapshots))

    preferred = [
        row for row in transcripts
        if row["source_sha256"] == snapshot
        and row["preferred_annotation"] == 1
        and row["exact_study_transcript"] == 1
    ]

    if len(preferred) != 102 or len({
        row["study_hgvs"]
        for row in preferred
    }) != 102:
        raise ValueError("Unexpected preferred annotations")

    consequences = Counter()
    statuses = Counter()
    length_statuses = Counter()
    by_type = defaultdict(Counter)

    for row in preferred:

        terms = parse_json(
            row["consequence_terms"]
        ) or []

        target_terms = {
            "frameshift_variant",
            "stop_gained"
        }.intersection(terms)

        if not target_terms:
            continue

        consequences.update(target_terms)

        status, result = analyse_truncation(
            row,
            index
        )

        statuses[status] += 1

        for term in target_terms:
            by_type[term][status] += 1

        if result:

            length_statuses[
                result["length_status"]
            ] += 1

    print("\n--- TRUNCATION CONSEQUENCES ---")

    print(json.dumps(
        dict(consequences),
        indent=2
    ))

    print("\n--- REFERENCE VALIDATION ---")

    print(json.dumps(
        dict(statuses),
        indent=2
    ))

    print("\n--- VALIDATION BY CONSEQUENCE ---")

    print(json.dumps({
        key: dict(value)
        for key, value in by_type.items()
    }, indent=2))

    print("\n--- PREDICTED LENGTH STATUS ---")

    print(json.dumps(
        dict(length_statuses),
        indent=2
    ))

    print("\n--- TRUNCATION SUMMARY ---")

    print(
        "Unique references analysed:",
        sum(statuses.values())
    )

    print(
        "Reference consequence checks passed:",
        statuses["REFERENCE_CONSEQUENCE_CHECK_PASS"]
    )

    print(
        "References requiring review:",
        sum(statuses.values())
        - statuses["REFERENCE_CONSEQUENCE_CHECK_PASS"]
    )

    print("\nTRUNCATION AUDIT: COMPLETE")
    print("Predicted protein consequences only.")
    print("No mutant sequences or structures generated.")
    print("No experimental NMD assessment.")
    print("No external network requests.")
    print("No private variant records exported.")
    print("No database records modified.")


if __name__ == "__main__":

    main()
