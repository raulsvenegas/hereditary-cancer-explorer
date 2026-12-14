"""Guided case backed by a fixed public ClinVar and RefSeq snapshot."""

from dataclasses import dataclass

from flask import Blueprint, abort, render_template, request, url_for


cases = Blueprint("cases", __name__)
CASE_VERSION = "1"
CLINVAR_ACCESSION = "VCV000017661.167"
GENOMIC_CHANGE = "NC_000017.11:g.43106487A>C"


@dataclass(frozen=True)
class ProteinReference:
    label: str
    transcript: str
    protein: str
    coding_change: str
    variant_position: int
    windows: dict[int, str]


# ClinVar supplies the allele representations. Each five-residue window
# was extracted from NCBI RefSeq FASTA and is centered on the keyed position.
REFERENCES = {
    "mane": ProteinReference(
        "MANE Select", "NM_007294.4", "NP_009225.1", "c.181T>G",
        61, {14: "QNVIN", 61: "SQCPL"},
    ),
    "alternative": ProteinReference(
        "Alternative transcript", "NM_001408466.1", "NP_001395395.1", "c.40T>G",
        14, {14: "SQCPL", 61: "NFAKK"},
    ),
}


def case_url(reference, position):
    return url_for(
        "cases.brca1", version=CASE_VERSION, reference=reference, position=position
    )


@cases.get("/cases/brca1")
def brca1():
    reference_key = request.args.get("reference", "mane")
    reference = REFERENCES.get(reference_key)
    if reference is None or request.args.get("version", CASE_VERSION) != CASE_VERSION:
        abort(404)

    position_arg = request.args.get("position", str(reference.variant_position))
    if position_arg not in ("14", "61"):
        abort(404)

    position = int(position_arg)
    window = reference.windows[position]
    middle = len(window) // 2
    observed = window[middle]
    matches = observed == "C" and position == reference.variant_position

    options = [
        (
            item,
            case_url(key, item.variant_position),
            reference_key == key,
        )
        for key, item in REFERENCES.items()
    ]

    return render_template(
        "brca1_case.html",
        reference=reference,
        position=position,
        residues=list(zip(range(position - middle, position + middle + 1), window)),
        observed=observed,
        observed_name={"A": "alanine", "C": "cysteine", "V": "valine"}[observed],
        matches=matches,
        options=options,
        clinvar_accession=CLINVAR_ACCESSION,
        genomic_change=GENOMIC_CHANGE,
        share_url=case_url(reference_key, position),
        control_url=case_url("alternative", 61),
        correction_url=case_url(reference_key, reference.variant_position),
    )
