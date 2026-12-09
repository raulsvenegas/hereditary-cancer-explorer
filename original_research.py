
"""Public research methodology and scientific workflow."""

from flask import Blueprint, render_template_string

research = Blueprint("research", __name__)


@research.get("/research")
def explorer():

    workflow = [

        (
            "01", "Genetic variant identification",
            "HGVS nomenclature and reference sequence validation.",
            "/genome", "Genome Explorer"
        ),

        (
            "02", "Variant annotation",
            "Integration of genomic and transcript-level annotations.",
            "/science", "Gene Profile"
        ),

        (
            "03", "Clinical evidence",
            "Comparison of classifications and disease associations.",
            "/cancer", "Cancer & Disease"
        ),

        (
            "04", "Protein reference validation",
            "Comparison of RefSeq, Ensembl and UniProt sequences.",
            "/protein", "Protein Explorer"
        ),

        (
            "05", "Coordinate mapping",
            "Translation between isoform and canonical residue positions.",
            "/coordinates", "Coordinate Mapper"
        ),

        (
            "06", "Structural interpretation",
            "AlphaFold reference structures, confidence and functional domains.",
            "/molecular", "Molecular 3D"
        ),

        (
            "07", "Scientific literature",
            "Bibliographic evidence, source provenance and quality control.",
            "/literature", "Literature Explorer"
        )

    ]

    return render_template_string(
        TEMPLATE,
        workflow=workflow
    )


TEMPLATE = '\n<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport"\n      content="width=device-width, initial-scale=1">\n<title>Original Research | Hereditary Cancer Explorer</title>\n\n<style>\n\n.hce-research {\n    max-width: 1450px;\n    width: 92%;\n    margin: 32px auto;\n    color: #2A2038;\n    font-family: Manrope, Arial, sans-serif;\n}\n\n.hce-research * {\n    box-sizing: border-box;\n}\n\n.research-hero {\n    padding: clamp(26px, 5vw, 65px);\n    background: linear-gradient(\n        135deg, #2A2038, #675078\n    );\n    color: #FFFFFF;\n    border-radius: 22px;\n    position: relative;\n    overflow: hidden;\n    margin-bottom: 24px;\n}\n\n.research-hero h1 {\n    font-family: "Instrument Serif", Georgia, serif;\n    font-size: clamp(40px, 6vw, 76px);\n    font-weight: 400;\n    color: #FFFFFF !important;\n    margin: 15px 0;\n}\n\n.research-hero p {\n    max-width: 760px;\n    color: #F0EAF4 !important;\n    line-height: 1.8;\n}\n\n.research-eyebrow {\n    color: #E2BE78;\n    font-size: 12px;\n    font-weight: 700;\n    letter-spacing: 2px;\n}\n\n.research-hero-icon {\n    width: 58px;\n    height: 58px;\n    color: #E2BE78;\n}\n\n.research-section {\n    background: #FFFFFF;\n    border: 1px solid #E4DDE6;\n    border-radius: 18px;\n    padding: clamp(20px, 3vw, 34px);\n    margin-bottom: 24px;\n    box-shadow: 0 5px 22px #2A203808;\n}\n\n.research-section h2 {\n    color: #2A2038;\n    font-family: "Instrument Serif", Georgia, serif;\n    font-size: 34px;\n    font-weight: 400;\n    margin: 0 0 12px;\n}\n\n.research-section p {\n    line-height: 1.7;\n}\n\n.research-grid {\n    display: grid;\n    grid-template-columns: repeat(3, minmax(0,1fr));\n    gap: 16px;\n    margin-top: 24px;\n}\n\n.research-card {\n    display: flex;\n    flex-direction: column;\n    align-items: flex-start;\n    padding: 24px;\n    border: 1px solid #E4DDE6;\n    border-radius: 16px;\n    background: #F7F4F8;\n    transition: transform .22s ease,\n                box-shadow .22s ease;\n    animation: research-enter .65s ease both;\n}\n\n.research-card:hover {\n    transform: translateY(-4px);\n    box-shadow: 0 10px 28px #2A203812;\n}\n\n.research-number {\n    display: inline-flex;\n    align-items: center;\n    justify-content: center;\n    width: 44px;\n    height: 44px;\n    background: #EEE8F2;\n    color: #675078;\n    font-size: 17px;\n    font-weight: 700;\n    border-radius: 12px;\n}\n\n.research-card h3 {\n    color: #2A2038;\n    margin: 15px 0 6px;\n    font-size: 17px;\n}\n\n.research-card p {\n    flex-grow: 1;\n    color: #655C6C;\n    font-size: 14px;\n}\n\n.hce-research a.research-button {\n    display: inline-flex;\n    background: #675078;\n    color: #FFFFFF !important;\n    -webkit-text-fill-color: #FFFFFF !important;\n    border-radius: 9px;\n    padding: 10px 15px;\n    text-decoration: none;\n    font-size: 13px;\n    font-weight: 650;\n}\n\n.hce-research a.research-button:hover {\n    background: #2A2038;\n}\n\n.hce-research a.research-button:focus-visible {\n    outline: 2px solid #675078;\n    outline-offset: 3px;\n}\n\n.research-note {\n    border-left: 4px solid #D6B675;\n    background: #FFF8EA;\n    padding: 18px;\n    border-radius: 8px;\n    line-height: 1.7;\n}\n\n@keyframes research-enter {\n    from {\n        opacity: 0;\n        transform: translateY(12px);\n    }\n    to {\n        opacity: 1;\n        transform: translateY(0);\n    }\n}\n\n@media (max-width: 950px) {\n    .research-grid {\n        grid-template-columns: repeat(2,minmax(0,1fr));\n    }\n}\n\n@media (max-width: 600px) {\n    .research-grid {\n        grid-template-columns: 1fr;\n    }\n}\n\n@media (prefers-reduced-motion: reduce) {\n    .research-card {\n        animation: none !important;\n        transition: none !important;\n    }\n}\n\n\n/* HCE RESEARCH NAVIGATION 125.4.2.3 */\n\n.hce-research .research-hero a.research-results-button {\n    background: #E2BE78 !important;\n    color: #2A2038 !important;\n    -webkit-text-fill-color: #2A2038 !important;\n    padding: 14px 22px;\n    margin-top: 15px;\n    font-size: 14px;\n    font-weight: 700;\n}\n\n.hce-research .research-hero a.research-results-button:hover {\n    background: #F0D69C !important;\n}\n\n.research-grid .research-card:last-child {\n    grid-column: 1 / -1;\n}\n\n</style>\n</head>\n\n<body>\n\n<main class="hce-research">\n\n<section class="research-hero">\n\n    <svg class="research-hero-icon"\n         viewBox="0 0 24 24"\n         fill="none"\n         stroke="currentColor"\n         stroke-width="1.4"\n         stroke-linecap="round"\n         stroke-linejoin="round"\n         aria-hidden="true">\n\n        <path d="M4 3c12 0 4 18 16 18"/>\n        <path d="M20 3C8 3 16 21 4 21"/>\n        <path d="m7 5 10 10M7 19 17 9"/>\n\n    </svg>\n\n    <div class="research-eyebrow">\n        HEREDITARY CANCER RESEARCH\n    </div>\n\n    <h1>Original Research</h1>\n\n    <p>\n        An integrated bioinformatic framework connecting\n        hereditary cancer variants with genomic references,\n        clinical evidence, protein sequences and\n        molecular structures.\n    </p>\n\n\n{% if config.get("STUDY_MODE", False) %}\n\n    <a class="research-button research-results-button"\n       href="{{ url_for(\'research.study_dashboard\') }}">\n\n        Explore research results &rsaquo;\n\n    </a>\n\n{% endif %}\n</section>\n\n\n<section class="research-section">\n\n    <div class="research-eyebrow"\n         style="color:#675078">\n        RESEARCH OVERVIEW\n    </div>\n\n    <h2>From variants to molecular interpretation</h2>\n\n    <p>\n        This research investigates how genetic variants\n        can be systematically annotated and connected\n        to genomic, protein and structural reference data.\n        The workflow emphasizes reference validation,\n        reproducibility, scientific provenance and\n        transparent interpretation of evidence.\n    </p>\n\n    <p>\n        The platform integrates public scientific resources\n        with a separate research workspace for\n        study-specific analyses.\n    </p>\n\n</section>\n\n\n<section class="research-section">\n\n    <h2>Bioinformatic workflow</h2>\n\n    <p>\n        Explore the scientific reference modules\n        supporting each stage of the research.\n    </p>\n\n    <div class="research-grid">\n\n        {% for number, title, description, route, label in workflow %}\n\n        <article class="research-card"\n                 style="animation-delay:{{ loop.index0 * 65 }}ms">\n\n            <span class="research-number">\n                {{ number }}\n            </span>\n\n            <h3>{{ title }}</h3>\n\n            <p>{{ description }}</p>\n\n            <a class="research-button"\n               href="{{ request.script_root }}{{ route }}">\n\n                {{ label }} &rsaquo;\n\n            </a>\n\n        </article>\n\n        {% endfor %}\n\n    </div>\n\n</section>\n\n\n<section class="research-section">\n\n    <h2>Scientific validation principles</h2>\n\n    <p>\n        Reference sequences and coordinate systems\n        must be validated before structural interpretation.\n        Alternative isoforms and fragmented AlphaFold\n        models require explicit coordinate correspondence.\n    </p>\n\n    <p>\n        Computational predictions and structural confidence\n        are interpreted separately from clinical\n        classifications and experimental evidence.\n    </p>\n\n    <div class="research-note">\n        This platform is intended for research and education.\n        Computational annotations, AlphaFold predictions\n        and bibliographic associations do not independently\n        establish variant pathogenicity.\n    </div>\n\n</section>\n\n\n<section class="research-section">\n\n    <h2>Research data and availability</h2>\n\n    <p>\n        The public platform provides reference data\n        and research methodology.\n        Study-specific findings, variant catalogues\n        and comparative analyses are subject to\n        data governance and publication review.\n    </p>\n\n    {% if config.get("STUDY_MODE", False) %}\n\n    <p>\n        <a class="research-button"\n           href="{{ url_for(\'research.study_dashboard\') }}">\n            Open Study Research Dashboard &rsaquo;\n        </a>\n    </p>\n\n\n    <p>\n        The local research workspace is currently enabled.\n        Study-specific analyses remain available through\n        the existing research navigation.\n    </p>\n\n    {% endif %}\n\n</section>\n\n</main>\n\n</body>\n</html>\n'



# HCE STUDY DASHBOARD 125.4.2.2

from collections import Counter
from flask import current_app, request, abort
from db import fetch_rows


@research.get("/study/research")
def study_dashboard():

    # Reject public requests before accessing study data.

    if not current_app.config.get("STUDY_MODE", False):
        abort(404)

    password = current_app.config["STUDY_PASSWORD"]

    def read(sql, params=()):
        return fetch_rows(
            password, sql, params, study=True
        )

    variants = read("""
        SELECT
            study_hgvs,
            gene_symbol,
            clinvar_classification,
            franklin_classification,
            molecular_consequence,
            variant_category,
            resolution_status,
            genome_assembly,
            chromosome,
            genomic_position,
            reference_allele,
            alternative_allele
        FROM study_web_catalog_cache
        ORDER BY gene_symbol, study_hgvs
    """)

    counts = read("""
        SELECT
            (SELECT COUNT(*)
             FROM study_vep_transcripts)
                AS vep_annotations,

            (SELECT COUNT(DISTINCT study_hgvs)
             FROM study_vep_variants)
                AS vep_references,

            (SELECT COUNT(*)
             FROM study_gnomad_variants)
                AS gnomad_records,

            (SELECT COUNT(*)
             FROM study_acmg_web_cache)
                AS acmg_records,

            (SELECT COUNT(*)
             FROM study_gene_disease_web_cache)
                AS disease_records
    """)[0]

    genes = sorted({
        row["gene_symbol"]
        for row in variants
        if row["gene_symbol"]
    })

    selected_gene = request.args.get(
        "gene", ""
    ).strip().upper()

    if selected_gene and selected_gene not in genes:
        abort(400, description="Invalid gene selection.")

    displayed = [
        row for row in variants
        if not selected_gene
        or row["gene_symbol"] == selected_gene
    ]

    categories = Counter(
        row["variant_category"] or "Not assigned"
        for row in variants
    )

    # Count complete genomic keys only.
    # No equivalence between HGVS records is assumed.

    genomic_fields = (
        "genome_assembly",
        "chromosome",
        "genomic_position",
        "reference_allele",
        "alternative_allele"
    )

    complete_keys = set()
    incomplete = 0

    for row in variants:

        values = tuple(
            row[field] for field in genomic_fields
        )

        if any(
            value is None
            or not str(value).strip()
            for value in values
        ):
            incomplete += 1
            continue

        complete_keys.add(
            tuple(str(value).strip() for value in values)
        )

    metrics = [

        ("HGVS references", len(variants), "dna"),

        ("Genes represented", len(genes), "gene"),

        ("VEP transcript annotations",
         counts["vep_annotations"], "layers"),

        ("VEP reference records",
         counts["vep_references"], "check"),

        ("gnomAD records",
         counts["gnomad_records"], "database"),

        ("Complete genomic keys",
         len(complete_keys), "key")

    ]


    # HCE CLINICAL DASHBOARD 125.4.2.5

    from classification_explorer import (
        normalize_classification,
        MISSING
    )

    left_counts = Counter()
    right_counts = Counter()

    coverage = Counter({
        "ClinVar only": 0,
        "Franklin only": 0,
        "Both sources": 0,
        "Neither source": 0
    })

    standard_classes = {
        "Pathogenic",
        "Likely pathogenic",
        "Uncertain significance",
        "Likely benign",
        "Benign"
    }

    comparable = 0
    concordant = 0
    discordant = 0

    for variant in variants:

        left = normalize_classification(
            variant["clinvar_classification"]
        ) or MISSING

        right = normalize_classification(
            variant["franklin_classification"]
        ) or MISSING

        left_counts[left] += 1
        right_counts[right] += 1

        has_left = left != MISSING
        has_right = right != MISSING

        if has_left and has_right:
            coverage["Both sources"] += 1

        elif has_left:
            coverage["ClinVar only"] += 1

        elif has_right:
            coverage["Franklin only"] += 1

        else:
            coverage["Neither source"] += 1

        # Compare only unambiguous single-category labels.
        # Combined and conflicting labels remain separate.

        if (
            left in standard_classes
            and right in standard_classes
        ):

            comparable += 1

            if left == right:
                concordant += 1
            else:
                discordant += 1

    assert sum(coverage.values()) == len(variants)
    assert sum(left_counts.values()) == len(variants)
    assert sum(right_counts.values()) == len(variants)
    assert concordant + discordant == comparable

    labels = sorted(
        set(left_counts) | set(right_counts),
        key=lambda label: (
            label == MISSING,
            -max(left_counts[label], right_counts[label]),
            label
        )
    )

    clinical = {
        "total": len(variants),
        "clinvar_available":
            len(variants) - left_counts[MISSING],
        "franklin_available":
            len(variants) - right_counts[MISSING],
        "coverage": list(coverage.items()),
        "paired": coverage["Both sources"],
        "comparable": comparable,
        "concordant": concordant,
        "discordant": discordant,
        "agreement": (
            100 * concordant / comparable
            if comparable else None
        ),
        "rows": [
            (
                label,
                left_counts[label],
                right_counts[label]
            )
            for label in labels
        ]
    }




    # HCE FINAL RESEARCH DASHBOARD 125.4.2.6

    import json

    annotation_rows = read("""
        SELECT
            source_sha256,
            study_hgvs,
            consequence_terms,
            exact_study_transcript,
            preferred_annotation,
            hgvsp,
            protein_id
        FROM study_vep_transcripts
        WHERE preferred_annotation = 1
    """)

    catalogue_ids = {
        row["study_hgvs"]
        for row in variants
    }

    annotation_ids = set()

    exact_ids = set()
    protein_ids = set()

    terms_by_variant = {}

    source_hashes = {
        row["source_sha256"]
        for row in annotation_rows
    }

    if len(source_hashes) > 1:
        abort(
            503,
            description="Multiple VEP snapshots require review."
        )

    for row in annotation_rows:

        hgvs = row["study_hgvs"]

        if hgvs not in catalogue_ids:
            abort(
                503,
                description="VEP catalogue reconciliation failed."
            )

        annotation_ids.add(hgvs)

        if row["exact_study_transcript"] == 1:
            exact_ids.add(hgvs)

        if row["hgvsp"] and str(row["hgvsp"]).strip():
            protein_ids.add(hgvs)

        terms = row["consequence_terms"]

        if isinstance(terms, (str, bytes)):
            terms = json.loads(terms)

        if not isinstance(terms, list):
            abort(
                503,
                description="Unexpected VEP consequence format."
            )

        bucket = terms_by_variant.setdefault(
            hgvs, set()
        )

        bucket.update(
            str(term).strip()
            for term in terms
            if term
        )

    missense = set()
    stop_gained = set()
    frameshift = set()
    splice_related = set()
    inframe = set()
    start_lost = set()

    consequence_counts = Counter()

    for hgvs, terms in terms_by_variant.items():

        consequence_counts.update(terms)

        if "missense_variant" in terms:
            missense.add(hgvs)

        if "stop_gained" in terms:
            stop_gained.add(hgvs)

        if "frameshift_variant" in terms:
            frameshift.add(hgvs)

        if any(
            term.startswith("splice_")
            for term in terms
        ):
            splice_related.add(hgvs)

        if terms.intersection({
            "inframe_insertion",
            "inframe_deletion"
        }):
            inframe.add(hgvs)

        if "start_lost" in terms:
            start_lost.add(hgvs)

    truncating = stop_gained | frameshift


    # HCE SPLICING SCOPE 125.5.1

    all_splice_rows = read("""
        SELECT DISTINCT
            t.source_sha256,
            t.study_hgvs

        FROM study_vep_transcripts AS t

        JOIN JSON_TABLE(
            t.consequence_terms,
            '$[*]' COLUMNS (
                term VARCHAR(150) PATH '$'
            )
        ) AS jt

        ON LEFT(jt.term, 7) = 'splice_'
    """)

    if any(
        row["source_sha256"] not in source_hashes
        for row in all_splice_rows
    ):
        abort(
            503,
            description="Splicing snapshot mismatch."
        )

    all_splice = {
        row["study_hgvs"]
        for row in all_splice_rows
    }

    assert all_splice.issubset(catalogue_ids)
    assert splice_related.issubset(all_splice)

    additional_splice = all_splice - splice_related

    molecular_summary = {

        "total": len(catalogue_ids),

        "preferred": len(annotation_ids),

        "exact": len(exact_ids),

        "protein_hgvs": len(protein_ids),

        "missing_preferred":
            len(catalogue_ids - annotation_ids),

        "missense": len(missense),

        "stop_gained": len(stop_gained),

        "frameshift": len(frameshift),

        "truncating": len(truncating),

        "splice": len(splice_related),
        "splice_all": len(all_splice),
        "splice_additional": len(additional_splice),

        "inframe": len(inframe),

        "start_lost": len(start_lost),

        "consequences":
            consequence_counts.most_common(12),

        "examples": {
            name: sorted(group)[0]
            for name, group in (
                ("Missense", missense),
                ("Truncating", truncating),
                ("Splicing", splice_related)
            )
            if group
        }

    }

    assert exact_ids.issubset(annotation_ids)
    assert annotation_ids.issubset(catalogue_ids)


    return render_template_string(
        STUDY_TEMPLATE,
        molecular_summary=molecular_summary,
        clinical=clinical,
        metrics=metrics,
        counts=counts,
        genes=genes,
        selected_gene=selected_gene,
        variants=displayed,
        total_variants=len(variants),
        categories=categories.most_common(),
        incomplete=incomplete
    )


@research.after_request
def protect_study_research(response):

    if request.endpoint == "research.study_dashboard":

        response.headers["Cache-Control"] = (
            "private, no-store, max-age=0"
        )

        response.headers["Referrer-Policy"] = "no-referrer"

        response.headers["X-Robots-Tag"] = "noindex, nofollow"

    return response


STUDY_TEMPLATE = '\n<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport"\n      content="width=device-width, initial-scale=1">\n\n<title>Study Research | Hereditary Cancer Explorer</title>\n\n<style>\n\n.hce-study-dashboard {\n    width: 92%;\n    max-width: 1450px;\n    margin: 30px auto;\n    color: #2A2038;\n    font-family: Manrope, Arial, sans-serif;\n}\n\n.hce-study-dashboard * {\n    box-sizing: border-box;\n}\n\n.study-hero {\n    background: linear-gradient(135deg,#2A2038,#675078);\n    color: white;\n    border-radius: 20px;\n    padding: clamp(24px,5vw,54px);\n    margin-bottom: 22px;\n}\n\n.study-hero h1 {\n    color: white !important;\n    font-family: "Instrument Serif", Georgia, serif;\n    font-size: clamp(32px,5vw,60px);\n    font-weight: 400;\n    margin: 12px 0;\n}\n\n.study-hero p {\n    color: #EEE8F2 !important;\n}\n\n.study-eyebrow {\n    color: #E2BE78;\n    font-size: 12px;\n    font-weight: 700;\n    letter-spacing: 1.5px;\n}\n\n.study-panel {\n    background: #FFFFFF;\n    border: 1px solid #E4DDE6;\n    border-radius: 16px;\n    padding: 22px;\n    margin-bottom: 22px;\n}\n\n.study-metrics {\n    display: grid;\n    grid-template-columns: repeat(3,minmax(0,1fr));\n    gap: 14px;\n    margin-bottom: 22px;\n}\n\n.study-metric {\n    background: #FFFFFF;\n    border: 1px solid #E4DDE6;\n    border-radius: 15px;\n    padding: 20px;\n    min-width: 0;\n    animation: study-enter .6s ease both;\n}\n\n.study-metric strong {\n    display: block;\n    color: #675078;\n    font-size: 33px;\n    margin: 8px 0;\n    font-variant-numeric: tabular-nums;\n}\n\n.study-icon {\n    display: inline-flex;\n    width: 40px;\n    height: 40px;\n    align-items: center;\n    justify-content: center;\n    background: #EEE8F2;\n    color: #675078;\n    border-radius: 11px;\n}\n\n.study-icon svg {\n    width: 23px;\n    height: 23px;\n}\n\n.study-grid {\n    display: grid;\n    grid-template-columns: repeat(3,minmax(0,1fr));\n    gap: 14px;\n}\n\n.study-card {\n    padding: 20px;\n    background: #F7F4F8;\n    border: 1px solid #E4DDE6;\n    border-radius: 13px;\n}\n\n.study-card h3 {\n    margin: 12px 0 8px;\n}\n\n.hce-study-dashboard .study-button {\n    display: inline-flex;\n    background: #675078;\n    color: white !important;\n    -webkit-text-fill-color: white !important;\n    border: 0;\n    border-radius: 8px;\n    padding: 10px 14px;\n    font-size: 13px;\n    font-weight: 650;\n    text-decoration: none;\n    cursor: pointer;\n}\n\n.hce-study-dashboard .study-button:hover {\n    background: #2A2038;\n}\n\n.study-category {\n    margin: 15px 0;\n}\n\n.study-category-label {\n    display: flex;\n    justify-content: space-between;\n    gap: 12px;\n    font-size: 14px;\n}\n\n.study-bar-track {\n    height: 10px;\n    background: #EEE8F2;\n    border-radius: 6px;\n    overflow: hidden;\n    margin-top: 6px;\n}\n\n.study-bar-fill {\n    height: 100%;\n    background: #675078;\n    border-radius: 6px;\n    transform-origin: left;\n    animation: study-bar .8s ease both;\n}\n\n.study-table-wrap {\n    overflow-x: auto;\n}\n\n.study-table {\n    width: 100%;\n    min-width: 850px;\n    border-collapse: collapse;\n}\n\n.study-table th,\n.study-table td {\n    text-align: left;\n    vertical-align: top;\n    padding: 13px 10px;\n    border-bottom: 1px solid #E4DDE6;\n    font-size: 13px;\n}\n\n.study-table th {\n    background: #EEE8F2;\n    color: #2A2038;\n}\n\n.study-table tbody tr:hover {\n    background: #F7F4F8;\n}\n\n.study-table form {\n    margin: 0;\n}\n\n.study-filter {\n    display: flex;\n    flex-wrap: wrap;\n    align-items: center;\n    gap: 12px;\n    margin-bottom: 18px;\n}\n\n.study-filter select,\n.study-filter input {\n    padding: 10px;\n    border-radius: 8px;\n    border: 1px solid #DDD5E2;\n}\n\n.study-note {\n    background: #FFF8EA;\n    border-left: 4px solid #D6B675;\n    padding: 15px;\n    border-radius: 8px;\n}\n\n@keyframes study-enter {\n    from {opacity:0; transform:translateY(10px);}\n    to {opacity:1; transform:translateY(0);}\n}\n\n@keyframes study-bar {\n    from {transform:scaleX(0);}\n    to {transform:scaleX(1);}\n}\n\n@media(max-width:700px) {\n\n    .study-metrics {\n        grid-template-columns: repeat(2,minmax(0,1fr));\n    }\n\n    .study-grid {\n        grid-template-columns: 1fr;\n    }\n\n    .study-panel {\n        padding: 15px;\n    }\n}\n\n@media(prefers-reduced-motion:reduce) {\n\n    .study-metric, .study-bar-fill {\n        animation: none !important;\n    }\n}\n\n\n\n/* HCE CLINICAL DASHBOARD 125.4.2.5 */\n\n.hce-study-dashboard .clinical-panel {\n    padding: clamp(18px, 3vw, 32px);\n}\n\n.clinical-panel h3 {\n    color: #2A2038;\n    margin-top: 28px;\n    margin-bottom: 14px;\n}\n\n.clinical-legend {\n    display: flex;\n    gap: 10px;\n    align-items: center;\n    margin-bottom: 22px;\n    font-size: 13px;\n}\n\n.clinical-dot {\n    width: 11px;\n    height: 11px;\n    border-radius: 3px;\n}\n\n.clinvar-dot {\n    background: #675078;\n}\n\n.franklin-dot {\n    background: #D6B675;\n}\n\n.clinical-row {\n    display: grid;\n    grid-template-columns: minmax(180px, 1fr) 2fr;\n    gap: 20px;\n    padding: 12px 0;\n    border-bottom: 1px solid #EEE8F2;\n    align-items: center;\n}\n\n.clinical-label {\n    font-size: 13px;\n    font-weight: 600;\n    overflow-wrap: anywhere;\n}\n\n.clinical-series {\n    display: grid;\n    gap: 6px;\n}\n\n.clinical-bar-line {\n    display: grid;\n    grid-template-columns: 1fr 36px;\n    gap: 12px;\n    align-items: center;\n}\n\n.clinical-bar-line strong {\n    color: #675078;\n    text-align: right;\n    font-size: 13px;\n}\n\n.clinical-bar-line .study-bar-track {\n    margin: 0;\n    height: 11px;\n}\n\n.clinical-panel .franklin-bar {\n    background: #D6B675;\n}\n\n.clinical-muted {\n    color: #716978;\n    font-size: 13px;\n    line-height: 1.65;\n    margin: 18px 0;\n}\n\n@media(max-width:700px) {\n\n    .clinical-row {\n        grid-template-columns: 1fr;\n        gap: 8px;\n    }\n\n}\n\n\n\n\n/* HCE FINAL RESEARCH DASHBOARD 125.4.2.6 */\n\n.hce-study-dashboard .molecular-number {\n    display: block;\n    font-size: 32px;\n    font-weight: 700;\n    color: #675078;\n    margin: 12px 0;\n    font-variant-numeric: tabular-nums;\n}\n\n.molecular-research-panel h3 {\n    margin-top: 24px;\n    color: #2A2038;\n}\n\n.molecular-research-note {\n    margin: 22px 0;\n}\n\n.molecular-actions {\n    display: flex;\n    flex-wrap: wrap;\n    gap: 10px;\n}\n\n.study-dashboard-shortcuts {\n    display: flex;\n    flex-wrap: wrap;\n    gap: 10px;\n    margin: 22px 0;\n}\n\n.study-dashboard-shortcuts a {\n    background: #EEE8F2;\n    color: #675078 !important;\n    border: 1px solid #E4DDE6;\n    padding: 10px 14px;\n    border-radius: 9px;\n    font-size: 13px;\n    font-weight: 650;\n    text-decoration: none;\n}\n\n.study-dashboard-shortcuts a:hover {\n    background: #E4D9EB;\n}\n\n\n\n\n/* HCE SPLICING SCOPE 125.5.1 */\n\n.splice-scope-panel {\n    margin: 24px 0;\n    background: #F7F4F8;\n}\n\n.splice-scope-track {\n    display: flex;\n    height: 18px;\n    background: #EEE8F2;\n    border-radius: 10px;\n    overflow: hidden;\n    margin: 22px 0;\n}\n\n.splice-preferred {\n    background: #675078;\n}\n\n.splice-additional {\n    background: #D6B675;\n}\n\n</style>\n</head>\n\n<body>\n\n{% macro icon(name) %}\n<span class="study-icon" aria-hidden="true">\n<svg viewBox="0 0 24 24" fill="none"\n     stroke="currentColor" stroke-width="1.6"\n     stroke-linecap="round" stroke-linejoin="round">\n\n{% if name == "dna" %}\n<path d="M4 4c12 0 4 16 16 16M20 4C8 4 16 20 4 20M8 6l8 8M8 18l8-8"/>\n\n{% elif name == "layers" %}\n<path d="m12 3 9 5-9 5-9-5 9-5zM3 12l9 5 9-5M3 16l9 5 9-5"/>\n\n{% elif name == "database" %}\n<ellipse cx="12" cy="5" rx="8" ry="3"/>\n<path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/>\n\n{% elif name == "check" %}\n<path d="M12 3 4 7v6c0 5 8 8 8 8s8-3 8-8V7zM8 12l3 3 5-6"/>\n\n{% elif name == "key" %}\n<circle cx="8" cy="8" r="5"/>\n<path d="m12 12 9 9m-4-4 3-3"/>\n\n{% else %}\n<circle cx="12" cy="12" r="8"/>\n<circle cx="12" cy="12" r="3"/>\n{% endif %}\n\n</svg>\n</span>\n{% endmacro %}\n\n<main class="hce-study-dashboard">\n\n<section class="study-hero">\n\n    <div class="study-eyebrow">\n        ORIGINAL RESEARCH &middot; PRIVATE WORKSPACE\n    </div>\n\n    <h1>Hereditary Cancer Variant Analysis</h1>\n\n    <p>\n        Genomic, clinical and molecular characterization\n        of the original research catalogue.\n    </p>\n\n</section>\n\n\n\n    <nav class="study-dashboard-shortcuts"\n         aria-label="Research sections">\n\n        <a href="#clinical-analysis">\n            Clinical evidence\n        </a>\n\n        <a href="#molecular-results">\n            Molecular research\n        </a>\n\n        <a href="#variant-catalogue">\n            Variant catalogue\n        </a>\n\n    </nav>\n\n    \n<div class="study-metrics">\n\n{% for label, value, symbol in metrics %}\n\n    <div class="study-metric"\n         style="animation-delay:{{ loop.index0 * 70 }}ms">\n\n        {{ icon(symbol) }}\n\n        <strong>{{ "{:,}".format(value) }}</strong>\n\n        {{ label }}\n\n    </div>\n\n{% endfor %}\n\n</div>\n\n\n<section class="study-panel">\n\n    <h2>Research explorers</h2>\n\n    <div class="study-grid">\n\n        <article class="study-card">\n\n            {{ icon("check") }}\n\n            <h3>Classification Comparison</h3>\n\n            <p>\n                Clinical classification concordance\n                and differences between sources.\n            </p>\n\n            <a class="study-button"\n               href="{{ request.script_root }}/classification">\n                Explore classifications\n            </a>\n\n        </article>\n\n        <article class="study-card">\n\n            {{ icon("layers") }}\n\n            <h3>Molecular Variant Explorer</h3>\n\n            <p>\n                Protein mapping, structural context\n                and predicted molecular consequences.\n            </p>\n\n            <a class="study-button"\n               href="{{ request.script_root }}/study/molecular">\n                Explore molecular analysis\n            </a>\n\n        </article>\n\n        <article class="study-card">\n\n            {{ icon("database") }}\n\n            <h3>Study Literature</h3>\n\n            <p>\n                Original bibliographic references\n                and scientific provenance audits.\n            </p>\n\n            <a class="study-button"\n               href="{{ request.script_root }}/study/literature">\n                Explore research literature\n            </a>\n\n        </article>\n\n    </div>\n\n</section>\n\n\n\n\n<section class="study-panel clinical-panel"\n         id="clinical-analysis">\n\n    <div class="study-eyebrow"\n         style="color:#675078">\n        CLINICAL EVIDENCE &middot; SOURCE COMPARISON\n    </div>\n\n    <h2>Clinical Classification Analysis</h2>\n\n    <p>\n        Classification coverage across the complete\n        original HGVS catalogue.\n    </p>\n\n    <div class="study-metrics">\n\n        <div class="study-metric">\n            {{ icon("check") }}\n            <strong>{{ clinical.clinvar_available }}</strong>\n            ClinVar classifications available\n        </div>\n\n        <div class="study-metric">\n            {{ icon("database") }}\n            <strong>{{ clinical.franklin_available }}</strong>\n            Franklin classifications available\n        </div>\n\n        <div class="study-metric">\n            {{ icon("layers") }}\n            <strong>{{ clinical.paired }}</strong>\n            References with both classifications\n        </div>\n\n    </div>\n\n    <h3>Classification coverage</h3>\n\n    {% for label, count in clinical.coverage %}\n\n    <div class="study-category">\n\n        <div class="study-category-label">\n            <span>{{ label }}</span>\n            <strong>{{ count }}</strong>\n        </div>\n\n        <div class="study-bar-track">\n            <div class="study-bar-fill"\n                 style="width:{{ 100 * count / (clinical.total or 1) }}%">\n            </div>\n        </div>\n\n    </div>\n\n    {% endfor %}\n\n    <h3>Classification distribution</h3>\n\n    <div class="clinical-legend">\n        <span class="clinical-dot clinvar-dot"></span>\n        ClinVar\n        <span class="clinical-dot franklin-dot"></span>\n        Franklin\n    </div>\n\n    {% for label, left, right in clinical.rows %}\n\n    <div class="clinical-row">\n\n        <div class="clinical-label">{{ label }}</div>\n\n        <div class="clinical-series">\n\n            <div class="clinical-bar-line">\n\n                <div class="study-bar-track">\n                    <div class="study-bar-fill"\n                         style="width:{{ 100 * left / (clinical.total or 1) }}%">\n                    </div>\n                </div>\n\n                <strong>{{ left }}</strong>\n\n            </div>\n\n            <div class="clinical-bar-line">\n\n                <div class="study-bar-track">\n                    <div class="study-bar-fill franklin-bar"\n                         style="width:{{ 100 * right / (clinical.total or 1) }}%">\n                    </div>\n                </div>\n\n                <strong>{{ right }}</strong>\n\n            </div>\n\n        </div>\n\n    </div>\n\n    {% endfor %}\n\n    <p class="clinical-muted">\n        Denominator: {{ clinical.total }} original HGVS references.\n        Combined classifications and additional risk or association\n        labels are retained after normalization.\n    </p>\n\n    <h3>Exact category agreement</h3>\n\n    {% if clinical.comparable %}\n\n        <div class="study-metrics">\n\n            <div class="study-metric">\n                <strong>{{ clinical.concordant }}</strong>\n                Concordant classifications\n            </div>\n\n            <div class="study-metric">\n                <strong>{{ clinical.discordant }}</strong>\n                Different classifications\n            </div>\n\n            <div class="study-metric">\n                <strong>{{ "%.2f"|format(clinical.agreement) }}%</strong>\n                Exact category agreement\n            </div>\n\n        </div>\n\n        <p>\n            Comparable references: {{ clinical.comparable }}\n            of {{ clinical.paired }} paired references.\n        </p>\n\n    {% else %}\n\n        <div class="study-note">\n\n            <strong>Concordance not assessable</strong>\n\n            <p>\n                No references currently have comparable\n                single-category classifications from both\n                sources in this catalogue.\n                An agreement percentage cannot be calculated.\n            </p>\n\n        </div>\n\n    {% endif %}\n\n    <p class="clinical-muted">\n        Missing classifications are not interpreted as benign.\n        Classification agreement does not independently establish\n        clinical pathogenicity.\n    </p>\n\n    <a class="study-button"\n       href="{{ request.script_root }}/classification">\n        Open Classification Explorer &rsaquo;\n    </a>\n\n</section>\n\n\n<section class="study-panel">\n\n    <h2>Variant category distribution</h2>\n\n    <p>Recorded categories in the original HGVS catalogue.</p>\n\n    {% for category, count in categories %}\n\n    <div class="study-category">\n\n        <div class="study-category-label">\n            <span>{{ category }}</span>\n            <strong>{{ count }}</strong>\n        </div>\n\n        <div class="study-bar-track">\n\n            <div class="study-bar-fill"\n                 style="width:{{ 100 * count / total_variants }}%">\n            </div>\n\n        </div>\n\n    </div>\n\n    {% endfor %}\n\n    <div class="study-note">\n        Complete genomic keys are distinct recorded combinations\n        of assembly, chromosome, position and alleles.\n        They are not independently normalized allele counts.\n        Incomplete genomic records: {{ incomplete }}.\n    </div>\n\n</section>\n\n\n\n\n<section class="study-panel molecular-research-panel"\n         id="molecular-results">\n\n    <div class="study-eyebrow"\n         style="color:#675078">\n        MOLECULAR RESEARCH &middot; ENSEMBL VEP\n    </div>\n\n    <h2>Molecular Research Results</h2>\n\n    <p>\n        Molecular consequences derived from preferred\n        VEP transcript annotations in the original\n        research catalogue.\n    </p>\n\n    <div class="study-metrics">\n\n        {% for label, value, symbol in [\n\n            ("Missense references",\n             molecular_summary.missense, "dna"),\n\n            ("Truncating references",\n             molecular_summary.truncating, "layers"),\n\n            ("Splice-related (preferred transcripts)",\n             molecular_summary.splice, "gene"),\n\n            ("Preferred transcript coverage",\n             molecular_summary.preferred, "check"),\n\n            ("Exact preferred transcript matches",\n             molecular_summary.exact, "check"),\n\n            ("References with protein HGVS",\n             molecular_summary.protein_hgvs, "key")\n\n        ] %}\n\n        <div class="study-metric"\n             style="animation-delay:{{ loop.index0 * 65 }}ms">\n\n            {{ icon(symbol) }}\n\n            <strong>{{ "{:,}".format(value) }}</strong>\n\n            {{ label }}\n\n        </div>\n\n        {% endfor %}\n\n    </div>\n\n    <h3>Protein-altering consequences</h3>\n\n    <div class="study-grid">\n\n        <article class="study-card">\n            {{ icon("dna") }}\n            <h3>Missense variants</h3>\n            <strong class="molecular-number">\n                {{ molecular_summary.missense }}\n            </strong>\n            <p>\n                Amino acid substitutions requiring\n                protein reference and residue validation.\n            </p>\n        </article>\n\n        <article class="study-card">\n            {{ icon("layers") }}\n            <h3>Truncating variants</h3>\n            <strong class="molecular-number">\n                {{ molecular_summary.truncating }}\n            </strong>\n            <p>\n                {{ molecular_summary.stop_gained }}\n                stop-gained references\n                &middot;\n                {{ molecular_summary.frameshift }}\n                frameshift references.\n            </p>\n        </article>\n\n        <article class="study-card">\n            {{ icon("gene") }}\n            <h3>Splicing consequences</h3>\n            <strong class="molecular-number">\n                {{ molecular_summary.splice }}\n            </strong>\n            <p>\n                References with splice-related terms\n                in their preferred VEP annotations.\n            </p>\n        </article>\n\n    </div>\n\n    \n\n<div class="study-panel splice-scope-panel"\n     id="splice-coverage">\n\n    <div class="study-eyebrow"\n         style="color:#675078">\n\n        TRANSCRIPT CONSEQUENCE COVERAGE\n\n    </div>\n\n    <h3>Splicing annotation scope</h3>\n\n    <div class="study-grid">\n\n        <article class="study-card">\n\n            {{ icon("gene") }}\n\n            <strong class="molecular-number">\n                {{ molecular_summary.splice }}\n            </strong>\n\n            Preferred transcript references\n\n        </article>\n\n        <article class="study-card">\n\n            {{ icon("layers") }}\n\n            <strong class="molecular-number">\n                {{ molecular_summary.splice_all }}\n            </strong>\n\n            All annotated transcript references\n\n        </article>\n\n        <article class="study-card">\n\n            {{ icon("check") }}\n\n            <strong class="molecular-number">\n                {{ molecular_summary.splice_additional }}\n            </strong>\n\n            Additional nonpreferred references\n\n        </article>\n\n    </div>\n\n    <div class="splice-scope-track">\n\n        <div class="splice-preferred"\n             style="width:{{ 100 *\n                molecular_summary.splice /\n                (molecular_summary.splice_all or 1) }}%">\n        </div>\n\n        <div class="splice-additional"\n             style="width:{{ 100 *\n                molecular_summary.splice_additional /\n                (molecular_summary.splice_all or 1) }}%">\n        </div>\n\n    </div>\n\n    <p>\n        Preferred transcript annotations and the full\n        transcript catalogue represent different\n        annotation scopes.\n    </p>\n\n    <p class="study-note">\n        These counts identify VEP splice-related\n        consequences. They do not independently\n        demonstrate altered RNA splicing or clinical\n        pathogenicity.\n    </p>\n\n</div>\n\n<h3>Transcript consequence distribution</h3>\n\n    {% for consequence, count in\n           molecular_summary.consequences %}\n\n    <div class="study-category">\n\n        <div class="study-category-label">\n\n            <span>{{ consequence|replace("_", " ") }}</span>\n\n            <strong>{{ count }}</strong>\n\n        </div>\n\n        <div class="study-bar-track">\n\n            <div class="study-bar-fill"\n                 style="width:{{ 100 * count /\n                    (molecular_summary.total or 1) }}%">\n\n            </div>\n\n        </div>\n\n    </div>\n\n    {% endfor %}\n\n    <h3>Reference annotation coverage</h3>\n\n    <div class="study-grid">\n\n        <article class="study-card">\n\n            <h3>Preferred annotations</h3>\n\n            <strong class="molecular-number">\n                {{ molecular_summary.preferred }}\n                / {{ molecular_summary.total }}\n            </strong>\n\n            <p>\n                References without a preferred annotation:\n                {{ molecular_summary.missing_preferred }}.\n            </p>\n\n        </article>\n\n        <article class="study-card">\n\n            <h3>Exact transcript correspondence</h3>\n\n            <strong class="molecular-number">\n                {{ molecular_summary.exact }}\n            </strong>\n\n            <p>\n                Original transcript matched within\n                preferred VEP annotation records.\n            </p>\n\n        </article>\n\n        <article class="study-card">\n\n            <h3>Additional protein consequences</h3>\n\n            <p>\n                In-frame insertions or deletions:\n                <strong>{{ molecular_summary.inframe }}</strong>\n            </p>\n\n            <p>\n                Start lost:\n                <strong>{{ molecular_summary.start_lost }}</strong>\n            </p>\n\n        </article>\n\n    </div>\n\n    <div class="study-note molecular-research-note">\n\n        <strong>Scientific interpretation</strong>\n\n        <p>\n            Consequence groups may overlap. Counts refer\n            to distinct original HGVS references, not\n            independent patients or normalized alleles.\n        </p>\n\n        <p>\n            An exact transcript match or a protein HGVS\n            annotation does not by itself establish\n            structural coordinate equivalence.\n        </p>\n\n        <p>\n            Consult the individual molecular explorer\n            for protein mapping, AlphaFold confidence,\n            truncation and splice-context analysis.\n        </p>\n\n    </div>\n\n    <div class="molecular-actions">\n\n        <a class="study-button"\n           href="{{ request.script_root }}/study/molecular">\n            Open Molecular Variant Explorer &rsaquo;\n        </a>\n\n        <a class="study-button"\n           href="#variant-catalogue">\n            Explore original variants &rsaquo;\n        </a>\n\n    </div>\n\n</section>\n\n\n<section class="study-panel" id="variant-catalogue">\n\n    <h2>Original Variant Catalogue</h2>\n\n    <form class="study-filter"\n          method="get"\n          action="{{ url_for(\'research.study_dashboard\') }}">\n\n        <label for="study-gene">Gene</label>\n\n        <select id="study-gene" name="gene">\n\n            <option value="">All genes</option>\n\n            {% for gene in genes %}\n\n            <option value="{{ gene }}"\n                {% if gene == selected_gene %}selected{% endif %}>\n                {{ gene }}\n            </option>\n\n            {% endfor %}\n\n        </select>\n\n        <button class="study-button" type="submit">\n            Filter catalogue\n        </button>\n\n    </form>\n\n    <div class="study-filter">\n\n        <label for="study-search">Search displayed variants</label>\n\n        <input id="study-search"\n               type="search"\n               placeholder="HGVS, classification or consequence"\n               autocomplete="off">\n\n    </div>\n\n    <p id="study-result-count" role="status">\n        Showing {{ variants|length }} of {{ total_variants }}\n        original references.\n    </p>\n\n    <div class="study-table-wrap">\n\n        <table class="study-table">\n\n            <thead>\n            <tr>\n                <th>Gene</th>\n                <th>Original HGVS</th>\n                <th>ClinVar</th>\n                <th>Franklin</th>\n                <th>Molecular consequence</th>\n                <th>Analysis</th>\n            </tr>\n            </thead>\n\n            <tbody>\n\n            {% for v in variants %}\n\n            <tr>\n\n                <td>{{ v.gene_symbol }}</td>\n\n                <td>{{ v.study_hgvs }}</td>\n\n                <td>\n                    {{ v.clinvar_classification or "Not available" }}\n                </td>\n\n                <td>\n                    {{ v.franklin_classification or "Not available" }}\n                </td>\n\n                <td>\n                    {{ v.molecular_consequence or "Not available" }}\n                </td>\n\n                <td>\n\n                    <form method="post"\n                          action="{{ request.script_root }}/study/molecular">\n\n                        <input type="hidden"\n                               name="hgvs"\n                               value="{{ v.study_hgvs }}">\n\n                        <button class="study-button" type="submit">\n                            Molecular analysis\n                        </button>\n\n                    </form>\n\n                </td>\n\n            </tr>\n\n            {% endfor %}\n\n            </tbody>\n\n        </table>\n\n    </div>\n\n</section>\n\n\n<section class="study-panel">\n\n    <h2>Additional evidence coverage</h2>\n\n    <p>\n        ACMG cache records: {{ counts.acmg_records }}\n    </p>\n\n    <p>\n        Gene-disease evidence records: {{ counts.disease_records }}\n    </p>\n\n    <div class="study-note">\n        Research use only. Computational annotations\n        and structural predictions do not independently\n        establish clinical pathogenicity.\n    </div>\n\n</section>\n\n</main>\n\n<script>\n(() => {\n\n    const input = document.getElementById("study-search");\n\n    const rows = Array.from(\n        document.querySelectorAll(".study-table tbody tr")\n    );\n\n    const count = document.getElementById("study-result-count");\n\n    input.addEventListener("input", () => {\n\n        const term = input.value.trim().toLowerCase();\n\n        let visible = 0;\n\n        rows.forEach(row => {\n\n            const match = row.textContent\n                .toLowerCase().includes(term);\n\n            row.hidden = !match;\n\n            if (match) visible++;\n\n        });\n\n        count.textContent =\n            visible + " matching references in displayed catalogue.";\n\n    });\n\n})();\n</script>\n\n</body>\n</html>\n'
