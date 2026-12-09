
"""Analyse stored splice and intronic variant annotations."""

import json
import re

from collections import Counter
from getpass import getpass
from urllib.parse import unquote

from db import get_study_connection

from validate_study_structural_mapping import (
    verify_database,
    load_study_annotations,
    parse_json
)

from import_mane_references import extract_accession


# ==========================================
# 1. CONSEQUENCE TYPES
# ==========================================

def splice_terms(terms):

    return sorted({
        term for term in terms
        if term.startswith("splice_")
        or term == "intron_variant"
    })


# ==========================================
# 2. PARSE INTRONIC HGVS POSITIONS
# ==========================================

def parse_intronic_position(hgvsc):

    text = unquote(str(hgvsc or "")).strip()

    if ":c." not in text:
        return None

    change = text.split(":c.", 1)[1]

    # Only unambiguous single-position annotations.
    # Complex intervals remain under review.

    match = re.fullmatch(
        r"(-?[1-9]\d*|\*[1-9]\d*)"
        r"([+-])([1-9]\d*)"
        r"(?:[ACGT]>[ACGT]|del[ACGT]*|dup[ACGT]*)",
        change
    )

    if not match:
        return None

    anchor, sign, distance = match.groups()

    distance = int(distance)

    return {
        "exonic_anchor": anchor,
        "signed_offset": (
            distance if sign == "+" else -distance
        ),
        "distance": distance,
        "junction_side": (
            "Donor side" if sign == "+"
            else "Acceptor side"
        ),
        "canonical_dinucleotide_position":
            distance in (1, 2)
    }


# ==========================================
# 3. ANALYSE STUDY ANNOTATION
# ==========================================

def analyse_splicing(row):

    terms = parse_json(
        row["consequence_terms"]
    ) or []

    relevant = splice_terms(terms)

    if not relevant:
        return "OTHER_CONSEQUENCE", None

    nm = extract_accession(
        row["hgvsc"], "NM_"
    )

    original_nm = extract_accession(
        row["study_hgvs"], "NM_"
    )

    if (
        not nm
        or nm != original_nm
        or nm != row["transcript_id"]
        or row["gene_symbol"] != row["catalogue_gene"]
    ):

        return "REFERENCE_IDENTITY_REVIEW", None

    if (
        row["genomic_match"] != 1
        or row["exact_study_transcript"] != 1
        or row["preferred_annotation"] != 1
    ):

        return "STUDY_VALIDATION_REVIEW", None

    position = parse_intronic_position(
        row["hgvsc"]
    )

    result = {
        "transcript": nm,
        "consequences": relevant,
        "all_consequences": terms,
        "position": position,
        "protein_hgvs": row["hgvsp"],
        "rna_effect_confirmed": False,
        "protein_effect_confirmed": False
    }

    if position is None:

        return (
            "ANNOTATION_ONLY_NO_SIMPLE_INTRONIC_OFFSET",
            result
        )

    # Check agreement between HGVS position
    # and stored essential splice-site terms.

    if "splice_donor_variant" in relevant:

        if position["signed_offset"] not in (1, 2):

            return (
                "SPLICE_POSITION_REVIEW",
                result
            )

    if "splice_acceptor_variant" in relevant:

        if position["signed_offset"] not in (-1, -2):

            return (
                "SPLICE_POSITION_REVIEW",
                result
            )

    return "INTRONIC_CONTEXT_CHECK_PASS", result


# ==========================================
# 4. SYNTHETIC PARSER TESTS
# ==========================================

def test_parser():

    result = parse_intronic_position(
        "NM_000000.1:c.500+1G>A"
    )

    assert result["signed_offset"] == 1

    assert result["junction_side"] == "Donor side"

    result = parse_intronic_position(
        "NM_000000.1:c.501-2A>G"
    )

    assert result["signed_offset"] == -2

    assert result["junction_side"] == "Acceptor side"

    result = parse_intronic_position(
        "NM_000000.1:c.501-15T>C"
    )

    assert result["distance"] == 15

    assert not result[
        "canonical_dinucleotide_position"
    ]

    assert parse_intronic_position(
        "NM_000000.1:c.500A>G"
    ) is None

    assert parse_intronic_position(
        "NM_000000.1:c.500+1_500+4del"
    ) is None

    print("HGVS splice parser tests: PASS")


# ==========================================
# 5. AUDIT ALL STUDY REFERENCES
# ==========================================

def main():

    test_parser()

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
    ]

    if len(preferred) != 102 or len({
        row["study_hgvs"]
        for row in preferred
    }) != 102:

        raise ValueError(
            "Unexpected preferred annotation count"
        )

    consequences = Counter()
    statuses = Counter()
    metrics = Counter()
    junctions = Counter()

    for row in preferred:

        terms = parse_json(
            row["consequence_terms"]
        ) or []

        relevant = splice_terms(terms)

        if not relevant:
            continue

        consequences.update(relevant)

        metrics["unique_references"] += 1

        if not row["hgvsp"]:

            metrics["without_protein_hgvs"] += 1

        else:

            metrics["with_protein_hgvs"] += 1

        if "missense_variant" in terms:

            metrics["overlapping_missense"] += 1

        status, result = analyse_splicing(row)

        statuses[status] += 1

        if result and result["position"]:

            junctions[
                result["position"]["junction_side"]
            ] += 1

            if status == "INTRONIC_CONTEXT_CHECK_PASS":

                if result["position"][
                    "canonical_dinucleotide_position"
                ]:

                    metrics[
                        "canonical_dinucleotide_positions"
                    ] += 1

    print("\n--- SPLICE CONSEQUENCES ---")
    print(json.dumps(dict(consequences), indent=2))

    print("\n--- SPLICE CONTEXT VALIDATION ---")
    print(json.dumps(dict(statuses), indent=2))

    print("\n--- JUNCTION DISTRIBUTION ---")
    print(json.dumps(dict(junctions), indent=2))

    print("\n--- SPLICING SUMMARY ---")
    print(json.dumps(dict(metrics), indent=2))

    print("\nSPLICING AUDIT: COMPLETE")
    print("Stored VEP annotations and HGVS context only.")
    print("No experimental RNA evidence inferred.")
    print("No alternative transcripts invented.")
    print("No external network requests.")
    print("No private variant records exported.")
    print("No database records modified.")


if __name__ == "__main__":

    main()
