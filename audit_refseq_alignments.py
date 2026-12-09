
"""Conservative computational mapping of alternative RefSeq proteins."""

import json
import Bio

from pathlib import Path
from getpass import getpass
from collections import Counter, defaultdict

from Bio.Align import PairwiseAligner

from db import get_connection, get_study_connection

from refseq_reference_catalogue import (
    build_public_catalogue,
    reference_key
)

from validate_study_structural_mapping import (
    query,
    verify_database,
    load_maps,
    load_study_annotations,
    validate_variant,
    parse_protein_change,
    parse_json
)

from import_mane_references import extract_accession


ROOT = (
    Path.home()
    / "hereditary_cancer_public_reference"
    / "refseq"
    / "2026_04"
)

AA = set("ACDEFGHIKLMNPQRSTVWY")

MAX_ALIGNMENTS = 100

MIN_EXACT_COVERAGE = 0.90

WINDOW = 5

SCORING = [
    (2, -3, -8, -0.5),
    (2, -2, -12, -1)
]


# ==========================================
# 1. COMPUTE GLOBAL PROTEIN ALIGNMENTS
# ==========================================

def residue_mapping(alignment, canonical, refseq):

    result = {}

    target_blocks, query_blocks = alignment.aligned

    for target, source in zip(
        target_blocks, query_blocks
    ):

        start_t, end_t = map(int, target)
        start_s, end_s = map(int, source)

        if end_t - start_t != end_s - start_s:
            raise ValueError("Invalid alignment block")

        for offset in range(end_t - start_t):

            t = start_t + offset
            s = start_s + offset

            if (
                canonical[t] == refseq[s]
                and canonical[t] in AA
            ):

                result[s + 1] = t + 1

    return result


def consensus_mapping(canonical, refseq):

    consensus = None
    alignment_counts = []

    for match, mismatch, opening, extension in SCORING:

        aligner = PairwiseAligner()

        aligner.mode = "global"
        aligner.match_score = match
        aligner.mismatch_score = mismatch
        aligner.open_gap_score = opening
        aligner.extend_gap_score = extension

        alignments = aligner.align(
            canonical,
            refseq
        )

        count = 0

        for alignment in alignments:

            count += 1

            if count > MAX_ALIGNMENTS:

                return None, "TOO_MANY_OPTIMAL_ALIGNMENTS"

            mapping = residue_mapping(
                alignment,
                canonical,
                refseq
            )

            if consensus is None:

                consensus = mapping

            else:

                consensus = {
                    source: target
                    for source, target in consensus.items()
                    if mapping.get(source) == target
                }

        alignment_counts.append(count)

    if not consensus:

        return None, "NO_CONSENSUS_MAPPING"

    coverage_refseq = len(consensus) / len(refseq)

    coverage_canonical = len(consensus) / len(canonical)

    if min(
        coverage_refseq,
        coverage_canonical
    ) < MIN_EXACT_COVERAGE:

        return None, "INSUFFICIENT_EXACT_COVERAGE"

    return {
        "mapping": consensus,
        "refseq_coverage": coverage_refseq,
        "canonical_coverage": coverage_canonical,
        "optimal_alignment_counts": alignment_counts
    }, "COMPUTATIONAL_ALIGNMENT_CANDIDATE"


# ==========================================
# 2. REQUIRE UNIQUE LOCAL SEQUENCE CONTEXT
# ==========================================

def local_window_matches(
    mapping,
    refseq,
    canonical,
    position
):

    target = mapping.get(position)

    if target is None:
        return False

    start = position - WINDOW
    end = position + WINDOW

    if start < 1 or end > len(refseq):
        return False

    for p in range(start, end + 1):

        expected = target + p - position

        if mapping.get(p) != expected:
            return False

    ref_window = refseq[start - 1:end]

    if len(ref_window) != 2 * WINDOW + 1:
        return False

    def occurrences(sequence, fragment):

        count = 0
        start = 0

        while True:

            index = sequence.find(fragment, start)

            if index == -1:
                return count

            count += 1
            start = index + 1

    return (
        occurrences(refseq, ref_window) == 1
        and occurrences(canonical, ref_window) == 1
    )


# ==========================================
# 3. ANALYSE ALL UNRESOLVED PUBLIC REFERENCES
# ==========================================

def build_alignments(catalogue, maps):

    canonical_maps = [
        row for row in maps
        if row["map_id"] == row["uniprot_accession"]
    ]

    if len(canonical_maps) != 69:
        raise ValueError("Incomplete canonical catalogue")

    results = []
    statuses = Counter()

    unresolved = [
        row for row in catalogue
        if row["resolution"] == (
            "NO_IDENTICAL_LOCAL_SEQUENCE"
        )
    ]

    if len(unresolved) != 41:
        raise ValueError("Unexpected unresolved catalogue")

    for reference in unresolved:

        gene = reference["gene_symbol"]
        refseq = reference["protein_sequence"]

        candidates = [
            row for row in canonical_maps
            if row["gene_symbol"] == gene
        ]

        allowed = reference.get("source_accessions")

        if allowed:

            candidates = [
                row for row in candidates
                if row["uniprot_accession"] in allowed
            ]

        record = {
            "gene_symbol": gene,
            "refseq_transcript":
                reference["refseq_transcript"],
            "refseq_protein":
                reference["refseq_protein"]
        }

        if len(candidates) != 1:

            status = "CANONICAL_REFERENCE_AMBIGUOUS"

        else:

            candidate = candidates[0]

            canonical = candidate["isoform_sequence"]

            aligned, status = consensus_mapping(
                canonical,
                refseq
            )

            if aligned:

                stable_mapping = {
                    source: target

                    for source, target in
                    aligned["mapping"].items()

                    if local_window_matches(
                        aligned["mapping"],
                        refseq,
                        canonical,
                        source
                    )
                }

                record.update({
                    "uniprot_accession":
                        candidate["uniprot_accession"],

                    "canonical_sha256":
                        candidate["isoform_sha256"],

                    "refseq_length": len(refseq),

                    "canonical_length": len(canonical),

                    "refseq_coverage":
                        aligned["refseq_coverage"],

                    "canonical_coverage":
                        aligned["canonical_coverage"],

                    "optimal_alignment_counts":
                        aligned["optimal_alignment_counts"],

                    "consensus_residues":
                        len(aligned["mapping"]),

                    "unique_context_residues":
                        len(stable_mapping),

                    "residue_mapping":
                        stable_mapping
                })

                if not stable_mapping:

                    status = "NO_UNIQUE_LOCAL_CONTEXT"

        record["status"] = status

        statuses[status] += 1
        results.append(record)

        print(
            "[ALIGNMENT]",
            gene,
            reference["refseq_protein"],
            status
        )

    return results, statuses


# ==========================================
# 4. CHECK PRIVATE VARIANT CANDIDATES
# ==========================================

def audit_private_study(
    public,
    catalogue,
    alignments
):

    index = defaultdict(list)

    for row in catalogue:

        index[reference_key(row)].append(row)

    aligned_index = {
        reference_key(row): row
        for row in alignments
    }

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

    if len({
        row["source_sha256"] for row in variants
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
        row["study_hgvs"] for row in preferred
    }) != 64:
        raise ValueError("Unexpected missense catalogue")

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

        if result is not None:

            statuses[
                "EXISTING_REFERENCE_STRUCTURE_MAPPING_PASS"
            ] += 1

            continue

        if status != "NO_IDENTICAL_LOCAL_SEQUENCE":

            statuses[status] += 1
            continue

        nm = extract_accession(
            row["hgvsc"], "NM_"
        )

        np = extract_accession(
            row["hgvsp"], "NP_"
        )

        key = (row["gene_symbol"], nm, np)

        matches = index.get(key, [])

        aligned = aligned_index.get(key)

        if (
            len(matches) != 1
            or aligned is None
            or aligned["status"] != (
                "COMPUTATIONAL_ALIGNMENT_CANDIDATE"
            )
        ):

            statuses["ALIGNMENT_REVIEW_REQUIRED"] += 1
            continue

        reference = matches[0]

        change = parse_protein_change(
            row["hgvsp"]
        )

        if change is None:

            statuses["INVALID_PROTEIN_HGVS"] += 1
            continue

        original, position, alternative = change

        sequence = reference["protein_sequence"]

        if (
            row["gene_symbol"] != row["catalogue_gene"]

            or nm != row["transcript_id"]

            or nm != extract_accession(
                row["study_hgvs"], "NM_"
            )

            or row["genomic_match"] != 1

            or row["matched_protein_change"] != 1

            or row["exact_study_transcript"] != 1

            or position != row["protein_start"]

            or position != row["protein_end"]

            or not 1 <= position <= len(sequence)

            or sequence[position - 1] != original

            or original == alternative

            or str(row["amino_acids"] or "").strip()
                != f"{original}/{alternative}"
        ):

            statuses["STUDY_CONSEQUENCE_REVIEW"] += 1
            continue

        canonical_position = aligned[
            "residue_mapping"
        ].get(position)

        if canonical_position is None:

            statuses[
                "RESIDUE_ALIGNMENT_AMBIGUOUS"
            ] += 1

            continue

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
            aligned["uniprot_accession"],
            canonical_position,
            original
        ))

        if not models:

            statuses["NO_STRUCTURAL_COVERAGE"] += 1
            continue

        statuses[
            "COMPUTATIONAL_STRUCTURE_MAPPING_CANDIDATE"
        ] += 1

        confidence[
            models[0]["confidence_category"]
        ] += 1

        if position != canonical_position:
            shifted += 1

    print("\n--- EXTENDED STUDY ALIGNMENT AUDIT ---")

    print(json.dumps(dict(statuses), indent=2))

    print("\n--- NEW CANDIDATE CONFIDENCE ---")

    print(json.dumps(dict(confidence), indent=2))

    print("New shifted positions:", shifted)

    print(
        "Previously validated:",
        statuses[
            "EXISTING_REFERENCE_STRUCTURE_MAPPING_PASS"
        ]
    )

    print(
        "New computational candidates:",
        statuses[
            "COMPUTATIONAL_STRUCTURE_MAPPING_CANDIDATE"
        ]
    )


# ==========================================
# 5. MAIN
# ==========================================

def main():

    print("--- REFSEQ ALIGNMENT AUDIT ---")

    print("Biopython:", Bio.__version__)

    password = getpass("Public MySQL password: ")

    public = get_connection(password)

    try:

        verify_database(
            public,
            "hereditary_cancer_l10"
        )

        catalogue = build_public_catalogue(public)

        maps = load_maps(public)

        alignments, statuses = build_alignments(
            catalogue,
            maps
        )

        report = {
            "biopython_version": Bio.__version__,
            "uniprot_release": "2026_04",
            "method": "Conservative global alignment",
            "scoring_configurations": SCORING,
            "maximum_optimal_alignments":
                MAX_ALIGNMENTS,
            "minimum_exact_coverage":
                MIN_EXACT_COVERAGE,
            "local_window_radius": WINDOW,
            "summary": dict(statuses),
            "references": alignments
        }

        destination = ROOT / (
            "refseq_alignment_candidates.json"
        )

        destination.write_text(
            json.dumps(report, indent=2),
            encoding="utf-8"
        )

        print("\n--- PUBLIC ALIGNMENT SUMMARY ---")

        print(json.dumps(dict(statuses), indent=2))

        print("Public report:", destination)

        audit_private_study(
            public,
            catalogue,
            alignments
        )

    finally:

        public.close()

    print("\nREFSEQ ALIGNMENT AUDIT: COMPLETE")
    print("Computational candidates require review.")
    print("No external network requests.")
    print("No private variant records exported.")
    print("No database records modified.")


if __name__ == "__main__":

    main()
