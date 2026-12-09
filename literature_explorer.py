
import json
import re
import unicodedata

from collections import Counter, defaultdict
from urllib.parse import quote

from flask import (
    Blueprint,
    current_app,
    request,
    render_template_string,
    url_for,
    abort
)

from science_preview import query, safe_link


literature = Blueprint("literature", __name__)

PAGE_SIZE = 25

CONFIRMED = (
    "Source link confirmed - relevance unassessed"
)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def normalize(value):

    text = unicodedata.normalize(
        "NFKD", str(value or "")
    )

    return "".join(
        char for char in text
        if not unicodedata.combining(char)
    ).casefold().strip()


def as_list(value):

    if isinstance(value, list):
        return value

    if isinstance(value, (str, bytes)):

        try:
            parsed = json.loads(value)

            if isinstance(parsed, list):
                return parsed

        except (ValueError, TypeError):
            pass

    return []


def author_names(value):

    names = []

    for author in as_list(value):

        if not isinstance(author, dict):
            continue

        name = author.get("collective_name")

        if not name:

            name = " ".join(
                str(author.get(field) or "")
                for field in [
                    "last_name", "initials"
                ]
            ).strip()

        if name:
            names.append(name)

    return names


def doi_url(doi):

    if not doi:
        return None

    doi = str(doi).strip()

    if not re.fullmatch(r"10\.\d{4,9}/\S+", doi):
        return None

    return "https://doi.org/" + quote(
        doi, safe="/"
    )


def pmc_url(pmcid):

    if not pmcid:
        return None

    if not re.fullmatch(
        r"PMC\d+", str(pmcid)
    ):
        return None

    return (
        "https://pmc.ncbi.nlm.nih.gov/articles/"
        + str(pmcid) + "/"
    )


def title_observation(publication, link):

    # Specific observation from our local review.
    # This is not a confirmed scientific error.

    if (
        str(publication["pmid"]) == "35025765"
        and link["gene_symbol"] == "RECQL4"
    ):

        return (
            "The article title identifies RECQL1. "
            "Review its relevance to this RECQL4 "
            "association before interpreting it "
            "as supporting evidence."
        )

    return None


# ==========================================
# LITERATURE EXPLORER
# ==========================================



# HCE PUBLIC LITERATURE 125.4.1.10

@literature.route("/literature")
def explorer():

    return render_catalogue(study=False)


@literature.route("/study/literature")
def study_explorer():

    if not current_app.config.get("STUDY_MODE", False):
        abort(404)

    return render_catalogue(study=True)


def render_catalogue(study):

    from db import fetch_rows

    if study and not current_app.config.get(
        "STUDY_MODE", False
    ):
        abort(404)

    prefix = "study_" if study else ""

    def read(sql, params=()):

        if study:
            return query(sql, params, study=True)

        return fetch_rows(
            current_app.config["DB_PASSWORD"],
            sql,
            params,
            study=False
        )

    snapshots = read(f"""
        SELECT
            snapshot_sha256,
            imported_at,
            publication_count,
            retrieved_count,
            association_count

        FROM {prefix}pubmed_snapshots

        ORDER BY imported_at DESC,
                 snapshot_sha256 DESC

        LIMIT 1
    """)

    if not snapshots:
        abort(503)

    snapshot = snapshots[0]
    snapshot_hash = snapshot["snapshot_sha256"]

    quality_expression = (
        "JSON_ARRAY()" if study else "quality_flags"
    )

    publications = read(f"""
        SELECT
            pmid,
            title,
            authors,
            journal,
            publication_year,
            doi,
            pmcid,
            publication_types,
            related_publication_notices,
            retrieval_status,
            source_url,
            {quality_expression} AS quality_flags

        FROM {prefix}pubmed_publications

        WHERE snapshot_sha256 = %s

    """, (snapshot_hash,))

    original_source_expression = (
        "JSON_EXTRACT(payload, "
        "'$.original_source_matches')"
        if study
        else "original_sources"
    )

    links = read(f"""
        SELECT
            pmid,
            association_id,
            gene_symbol,
            disease_name,
            quality_status,
            scientific_relevance,
            source_link_confirmed,
            review_required,
            {original_source_expression}
                AS original_sources

        FROM {prefix}pubmed_association_links

        WHERE snapshot_sha256 = %s

        ORDER BY gene_symbol, disease_name

    """, (snapshot_hash,))

    if (
        len(publications) != snapshot["publication_count"]
        or len(links) != snapshot["association_count"]
        or sum(
            row["retrieval_status"] == "Retrieved"
            for row in publications
        ) != snapshot["retrieved_count"]
    ):
        abort(
            503,
            description="Incomplete literature snapshot."
        )

    for publication in publications:

        publication["quality_flags"] = as_list(
            publication["quality_flags"]
        )

    links_by_pmid = defaultdict(list)

    for link in links:

        link["original_sources"] = as_list(
            link["original_sources"]
        )

        links_by_pmid[
            str(link["pmid"])
        ].append(link)


    available_genes = sorted({

        link["gene_symbol"]

        for link in links

        if link["gene_symbol"]

    })

    available_years = sorted({

        int(row["publication_year"])

        for row in publications

        if row["publication_year"] is not None

    }, reverse=True)

    available_quality = sorted({

        row["quality_status"]

        for row in links

    })


    # ======================================
    # SEARCH PARAMETERS
    # ======================================

    filters = {

        "q": request.args.get(
            "q", ""
        ).strip()[:200],

        "gene": request.args.get(
            "gene", ""
        ).strip().upper()[:50],

        "disease": request.args.get(
            "disease", ""
        ).strip()[:150],

        "year": request.args.get(
            "year", ""
        ).strip()[:4],

        "journal": request.args.get(
            "journal", ""
        ).strip()[:150],

        "quality": request.args.get(
            "quality", ""
        ).strip()[:150],

        "status": request.args.get(
            "status", ""
        ).strip()[:100]

    }

    page = max(
        1,
        request.args.get("page", 1, type=int)
    )

    search = normalize(filters["q"])

    matching = []


    # ======================================
    # FILTER PUBLICATIONS AND ASSOCIATIONS
    # ======================================

    for publication in publications:

        pmid = str(publication["pmid"])

        authors = author_names(
            publication["authors"]
        )

        if filters["year"]:

            if str(
                publication["publication_year"]
            ) != filters["year"]:

                continue

        if filters["journal"]:

            if normalize(
                filters["journal"]
            ) not in normalize(
                publication["journal"]
            ):

                continue

        if filters["status"]:

            if (
                publication["retrieval_status"]
                != filters["status"]
            ):

                continue


        publication_text = normalize(

            " ".join([

                pmid,

                str(publication["title"] or ""),

                str(publication["doi"] or ""),

                str(publication["journal"] or ""),

                " ".join(authors)

            ])

        )


        selected_links = []

        for link in links_by_pmid[pmid]:

            if filters["gene"]:

                if (
                    link["gene_symbol"]
                    != filters["gene"]
                ):

                    continue

            if filters["disease"]:

                if normalize(
                    filters["disease"]
                ) not in normalize(
                    link["disease_name"]
                ):

                    continue

            if filters["quality"] == "review":

                if not link["review_required"]:
                    continue

            elif filters["quality"]:

                if (
                    link["quality_status"]
                    != filters["quality"]
                ):

                    continue


            association_text = normalize(

                " ".join([

                    str(link["gene_symbol"] or ""),

                    str(link["disease_name"] or ""),

                    str(link["association_id"] or "")

                ])

            )

            if search:

                if (
                    search not in publication_text
                    and search not in association_text
                ):

                    continue

            selected_links.append({

                **link,

                "title_observation":
                    (title_observation(publication, link) if study else None)

            })


        if not selected_links:
            continue


        matching.append({

            **publication,

            "author_names": authors,

            "links": selected_links,

            "all_link_count":
                len(links_by_pmid[pmid]),

            "doi_url":
                doi_url(publication["doi"]),

            "pmc_url":
                pmc_url(publication["pmcid"]),

            "publication_types":
                as_list(
                    publication["publication_types"]
                ),

            "notices":
                as_list(
                    publication[
                        "related_publication_notices"
                    ]
                ),

            "pubmed_url":
                "https://pubmed.ncbi.nlm.nih.gov/"
                + pmid + "/"

        })


    # ======================================
    # SORTING AND STATISTICS
    # ======================================

    matching.sort(

        key=lambda row: (

            -(row["publication_year"] or 0),

            -int(row["pmid"])

        )

    )


    matched_links = [

        link

        for row in matching

        for link in row["links"]

    ]

    quality_counts = Counter(

        link["quality_status"]

        for link in links

    )

    matched_review_count = sum(

        bool(link["review_required"])

        for link in matched_links

    )

    observations_count = sum(

        bool(link["title_observation"])

        for link in matched_links

    )


    # ======================================
    # PUBLICATION YEAR CHART
    # ======================================

    years = Counter(

        int(row["publication_year"])

        for row in matching

        if row["publication_year"]

    )

    chart_years = sorted(years)[-20:]

    maximum = max(

        (years[year] for year in chart_years),

        default=1

    )

    chart = [

        {

            "year": year,

            "count": years[year],

            "height": round(
                years[year] / maximum * 100, 2
            )

        }

        for year in chart_years

    ]


    # ======================================
    # PAGINATION
    # ======================================

    total = len(matching)

    pages = max(

        1,

        (total + PAGE_SIZE - 1) // PAGE_SIZE

    )

    page = min(page, pages)

    start = (page - 1) * PAGE_SIZE

    displayed = matching[
        start:start + PAGE_SIZE
    ]


    return render_template_string(

        TEMPLATE,
        literature_study=study,

        filters=filters,

        publications=displayed,

        available_genes=available_genes,

        available_years=available_years,

        available_quality=available_quality,

        total_publications=len(publications),

        total_retrieved=sum(
            row["retrieval_status"] == "Retrieved"
            for row in publications
        ),

        total_links=len(links),

        total_review=sum(
            bool(row["review_required"])
            for row in links
        ),

        quality_counts=quality_counts,

        matched_publications=total,

        matched_link_count=len(matched_links),

        matched_review_count=matched_review_count,

        observations_count=observations_count,

        chart=chart,

        page=page,

        pages=pages,

        first_result=start + 1 if total else 0,

        last_result=start + len(displayed),

        previous_url=url_for(
            request.endpoint,
            **{**filters, "page": page - 1}
        ),

        next_url=url_for(
            request.endpoint,
            **{**filters, "page": page + 1}
        ),

        safe_link=safe_link,

        confirmed_status=CONFIRMED

    )


# ==========================================
# HTML TEMPLATE
# ==========================================

TEMPLATE = '\n<!DOCTYPE html>\n\n<html lang="en">\n\n<head>\n\n<meta charset="UTF-8">\n\n<meta name="viewport"\n      content="width=device-width, initial-scale=1">\n\n<title>\nLiterature Explorer | Hereditary Cancer Explorer\n</title>\n\n<style>\n\n:root {\n    --navy: #103747;\n    --teal: #087f83;\n    --background: #f2f6fa;\n    --border: #dce5eb;\n    --text: #203746;\n    --muted: #647987;\n}\n\n* { box-sizing: border-box; }\n\nbody {\n    margin: 0;\n    background: var(--background);\n    color: var(--text);\n    font-family: Arial, sans-serif;\n    line-height: 1.6;\n}\n\nheader {\n    background: var(--navy);\n    color: white;\n    padding: 28px 5%;\n}\n\nheader h1 { margin: 0; }\n\nheader p { color: #b6d8df; }\n\nheader a { color: #9ce5dd; }\n\nmain {\n    max-width: 1350px;\n    margin: auto;\n    padding: 25px;\n}\n\na {\n    color: var(--teal);\n    text-decoration: none;\n}\n\na:hover { text-decoration: underline; }\n\n.panel, .publication {\n    background: white;\n    border: 1px solid var(--border);\n    border-radius: 14px;\n    padding: 22px;\n    margin-bottom: 18px;\n    box-shadow: 0 4px 18px #10374708;\n}\n\n.publication {\n    animation: appear .3s ease;\n}\n\n@keyframes appear {\n    from {\n        opacity: 0;\n        transform: translateY(5px);\n    }\n\n    to {\n        opacity: 1;\n        transform: translateY(0);\n    }\n}\n\nh2, h3 { color: var(--navy); }\n\nh2 { margin-top: 0; }\n\n.metrics {\n    display: grid;\n    grid-template-columns:\n        repeat(auto-fit, minmax(165px, 1fr));\n    gap: 14px;\n    margin-bottom: 20px;\n}\n\n.metric {\n    padding: 18px;\n    background: white;\n    border: 1px solid var(--border);\n    border-radius: 12px;\n}\n\n.metric strong {\n    display: block;\n    font-size: 30px;\n    color: var(--teal);\n}\n\n.filters {\n    display: grid;\n    grid-template-columns:\n        repeat(auto-fit, minmax(190px, 1fr));\n    gap: 12px;\n}\n\n.filters label {\n    display: block;\n    font-size: 13px;\n    color: var(--muted);\n}\n\ninput, select, button {\n    width: 100%;\n    padding: 11px;\n    border: 1px solid var(--border);\n    border-radius: 8px;\n    font-size: 14px;\n}\n\nbutton {\n    background: var(--teal);\n    color: white;\n    cursor: pointer;\n}\n\n.search-wide {\n    grid-column: 1 / -1;\n}\n\n.muted {\n    color: var(--muted);\n    font-size: 13px;\n}\n\n.tag {\n    display: inline-block;\n    background: #e3f3f2;\n    color: #086a6d;\n    border-radius: 15px;\n    font-size: 12px;\n    padding: 4px 10px;\n    margin: 3px;\n}\n\n.warning {\n    background: #fff1d5;\n    color: #855b0c;\n}\n\n.danger {\n    background: #fce4e7;\n    color: #a62940;\n}\n\n.neutral {\n    background: #edf0f3;\n    color: #526371;\n}\n\n.notice {\n    border-left: 4px solid #d9a441;\n    background: #fff6e4;\n    padding: 15px;\n    margin: 12px 0;\n}\n\ndetails {\n    border: 1px solid var(--border);\n    border-radius: 9px;\n    padding: 13px;\n    margin-top: 12px;\n}\n\nsummary {\n    cursor: pointer;\n    color: var(--teal);\n    font-weight: bold;\n}\n\n.chart {\n    display: flex;\n    align-items: flex-end;\n    gap: 10px;\n    overflow-x: auto;\n    padding: 12px 0;\n}\n\n.bar-column {\n    flex: 1;\n    min-width: 40px;\n    text-align: center;\n    font-size: 11px;\n}\n\n.bar-space {\n    height: 150px;\n    display: flex;\n    align-items: flex-end;\n    justify-content: center;\n}\n\n.bar {\n    width: 75%;\n    background: var(--teal);\n    border-radius: 5px 5px 0 0;\n    min-height: 3px;\n}\n\n.link-card {\n    border-bottom: 1px solid var(--border);\n    padding: 12px 0;\n}\n\n.link-card:last-child {\n    border-bottom: 0;\n}\n\n.publication h3 {\n    margin: 6px 0;\n    font-size: 19px;\n}\n\n.links {\n    display: flex;\n    flex-wrap: wrap;\n    gap: 15px;\n    margin: 12px 0;\n}\n\n.pagination {\n    display: flex;\n    align-items: center;\n    justify-content: center;\n    gap: 20px;\n    padding: 15px;\n}\n\n.pagination a {\n    padding: 9px 16px;\n    border: 1px solid var(--border);\n    border-radius: 8px;\n    background: white;\n}\n\nfooter {\n    color: var(--muted);\n    text-align: center;\n    padding: 25px;\n}\n\n@media(max-width: 600px) {\n    main { padding: 12px; }\n    .panel, .publication { padding: 15px; }\n}\n\n@media(prefers-reduced-motion: reduce) {\n    * { animation: none !important; }\n}\n\n\n\n/* HCE LITERATURE PREMIUM 125.4.1.12 */\n\n.hce-literature {\n    max-width: 1500px;\n    width: 100%;\n}\n\n.hce-literature .panel,\n.hce-literature .publication {\n    border: 1px solid #E4DDE6;\n    border-radius: 16px;\n    background: #FFFFFF;\n    box-shadow: 0 5px 22px #2A203808;\n}\n\n.hce-literature .literature-intro {\n    padding: 28px;\n    border-top: 3px solid #675078;\n}\n\n.hce-literature .literature-intro h2 {\n    font-family: "Instrument Serif", Georgia, serif;\n    font-size: clamp(32px, 4vw, 45px);\n    font-weight: 400;\n    color: #2A2038;\n    margin: 10px 0;\n}\n\n.hce-literature .literature-intro p {\n    max-width: 900px;\n}\n\n.hce-literature .lit-icon {\n    display: inline-flex;\n    width: 40px;\n    height: 40px;\n    align-items: center;\n    justify-content: center;\n    background: #EEE8F2;\n    color: #675078;\n    border-radius: 11px;\n    flex-shrink: 0;\n}\n\n.hce-literature .lit-icon svg {\n    width: 23px;\n    height: 23px;\n}\n\n.hce-literature .literature-intro > .lit-icon {\n    width: 58px;\n    height: 58px;\n    margin-bottom: 16px;\n}\n\n.hce-literature .literature-intro > .lit-icon svg {\n    width: 32px;\n    height: 32px;\n}\n\n.hce-literature .metrics {\n    display: grid;\n    grid-template-columns: repeat(5, minmax(0, 1fr));\n    gap: 14px;\n}\n\n.hce-literature .lit-metric {\n    min-width: 0;\n    border-radius: 15px;\n    padding: 20px;\n    transition: transform .2s ease, box-shadow .2s ease;\n}\n\n.hce-literature .lit-metric .lit-icon {\n    margin-bottom: 12px;\n}\n\n.hce-literature .lit-metric strong {\n    display: block;\n    font-size: clamp(25px, 2.5vw, 35px);\n    color: #675078 !important;\n    font-variant-numeric: tabular-nums;\n}\n\n.hce-literature .lit-metric:hover {\n    transform: translateY(-3px);\n    box-shadow: 0 8px 24px #2A203814;\n}\n\n.hce-literature h2 {\n    color: #2A2038;\n    font-weight: 700;\n}\n\n.hce-literature .filters {\n    gap: 16px;\n    align-items: end;\n}\n\n.hce-literature .filters > div {\n    min-width: 0;\n}\n\n.hce-literature .filters label {\n    font-weight: 650;\n    margin-bottom: 5px;\n    color: #51465B;\n}\n\n.hce-literature .filters input,\n.hce-literature .filters select {\n    min-width: 0;\n    max-width: 100%;\n    background: #FFFFFF;\n    border: 1px solid #DDD5E2;\n    border-radius: 9px;\n}\n\n.hce-literature .filters button {\n    background: #675078 !important;\n    color: white !important;\n    -webkit-text-fill-color: white !important;\n    border-radius: 9px;\n    font-weight: 650;\n}\n\n.hce-literature .filters button:hover {\n    background: #2A2038 !important;\n}\n\n.hce-literature .publication {\n    padding: 26px;\n    transition: border-color .2s ease, box-shadow .2s ease;\n    animation: lit-appear .45s ease both;\n}\n\n.hce-literature .publication:hover {\n    border-color: #CBBBD5;\n    box-shadow: 0 10px 28px #2A20380D;\n}\n\n.hce-literature .publication h3 {\n    font-size: clamp(18px, 2vw, 22px);\n    line-height: 1.45;\n    margin: 14px 0 9px;\n    overflow-wrap: anywhere;\n}\n\n.hce-literature .publication h3 a {\n    color: #2A2038 !important;\n}\n\n.hce-literature .links {\n    gap: 8px;\n}\n\n.hce-literature .links a,\n.hce-literature .pagination a {\n    display: inline-flex;\n    align-items: center;\n    background: #EEE8F2;\n    color: #675078 !important;\n    -webkit-text-fill-color: #675078 !important;\n    padding: 9px 14px;\n    border: 1px solid #E4DDE6;\n    border-radius: 8px;\n    font-size: 13px;\n    font-weight: 650;\n    text-decoration: none;\n}\n\n.hce-literature .links a:hover,\n.hce-literature .pagination a:hover {\n    background: #E4D9EB;\n}\n\n.hce-literature details {\n    border: 1px solid #E4DDE6;\n    border-radius: 10px;\n    padding: 14px;\n}\n\n.hce-literature summary {\n    color: #675078;\n}\n\n.hce-literature .chart {\n    padding: 16px 4px;\n}\n\n.hce-literature .bar-space {\n    height: 180px;\n}\n\n.hce-literature .chart .bar {\n    background: linear-gradient(\n        180deg, #927CA5, #675078\n    ) !important;\n    transform-origin: bottom;\n    animation: lit-bar .9s ease-out both;\n}\n\n.hce-literature .tag:not(.warning):not(.danger) {\n    background: #EEE8F2;\n    color: #675078;\n}\n\n.hce-literature .tag.warning {\n    background: #FFF1D5 !important;\n    color: #855B0C !important;\n}\n\n.hce-literature .tag.danger {\n    background: #FCE4E7 !important;\n    color: #A62940 !important;\n}\n\n.hce-literature .notice {\n    border-left: 4px solid #D6B675;\n    background: #FFF8EA;\n    border-radius: 8px;\n}\n\n.hce-literature .lit-sr-only {\n    position: absolute;\n    width: 1px;\n    height: 1px;\n    padding: 0;\n    overflow: hidden;\n    clip-path: inset(50%);\n    white-space: nowrap;\n}\n\n@keyframes lit-appear {\n    from {\n        opacity: 0;\n        transform: translateY(10px);\n    }\n    to {\n        opacity: 1;\n        transform: translateY(0);\n    }\n}\n\n@keyframes lit-bar {\n    from { transform: scaleY(0); }\n    to { transform: scaleY(1); }\n}\n\n@media (max-width: 950px) {\n    .hce-literature .metrics {\n        grid-template-columns: repeat(3, minmax(0, 1fr));\n    }\n}\n\n@media (max-width: 600px) {\n    .hce-literature .metrics {\n        grid-template-columns: repeat(2, minmax(0, 1fr));\n    }\n\n    .hce-literature .filters {\n        grid-template-columns: 1fr;\n    }\n\n    .hce-literature .panel,\n    .hce-literature .publication,\n    .hce-literature .lit-metric {\n        padding: 15px;\n    }\n\n    .hce-literature .pagination {\n        flex-wrap: wrap;\n    }\n}\n\n@media (prefers-reduced-motion: reduce) {\n    .hce-literature .publication,\n    .hce-literature .chart .bar,\n    .hce-literature .lit-metric {\n        animation: none !important;\n        transition: none !important;\n    }\n}\n\n\n\n\n.hce-literature .links a.lit-disease-link {\n    background: #675078 !important;\n    color: #FFFFFF !important;\n    -webkit-text-fill-color: #FFFFFF !important;\n}\n\n.hce-literature .links a.lit-disease-link:hover {\n    background: #2A2038 !important;\n}\n\n\n</style>\n\n</head>\n\n<body>\n\n<header>\n\n<h1>Literature Explorer</h1>\n\n<p>Literature Explorer |\nScientific publications and evidence provenance</p>\n\n<a href="/">Home</a> &nbsp; | &nbsp;\n\n<a href="/science">Scientific Explorer</a>\n\n&nbsp; | &nbsp;\n\n<a href="/cancer">Cancer Explorer</a>\n\n&nbsp; | &nbsp; \n    {% if literature_study %}\n        Private research mode\n    {% else %}\n        Public reference mode\n    {% endif %}\n    \n\n\n{% if config.get("STUDY_MODE", False) %}\n    &nbsp; | &nbsp;\n    <a href="/classification">Classification Comparison</a>\n{% endif %}\n\n</header>\n\n\n<main class="hce-literature">\n\n<section class="panel literature-intro"><span class="lit-icon" aria-hidden="true"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M3 4h6l3 3 3-3h6v16h-6l-3 2-3-2H3zM12 7v15"/></svg></span>\n\n    <small style="color:#675078;letter-spacing:1.5px;font-weight:700">\n        SCIENTIFIC EVIDENCE &middot; NCBI PUBMED\n    </small>\n\n    {% if literature_study %}\n\n        <h2>Original research literature</h2>\n\n        <p>\n            Bibliographic references and original\n            scientific provenance audits.\n        </p>\n\n    {% else %}\n\n        <h2>Public scientific literature</h2>\n\n        <p>\n            Scientific publications associated with\n            hereditary cancer genes and diseases,\n            reconstructed from public GenCC submissions\n            and NCBI PubMed metadata.\n        </p>\n\n        <p class="muted">\n            Source confirmation does not establish\n            scientific relevance or variant pathogenicity.\n        </p>\n\n    {% endif %}\n\n    {% if config.get("STUDY_MODE", False) %}\n\n        <div class="links">\n\n            <a href="{{ url_for(\n                \'literature.explorer\',\n                gene=filters.gene\n            ) }}">Public literature</a>\n\n            <a href="{{ url_for(\n                \'literature.study_explorer\',\n                gene=filters.gene\n            ) }}">Study literature</a>\n\n        </div>\n\n    {% endif %}\n\n</section>\n\n\n<div class="metrics">\n\n<div class="metric lit-metric" data-motion="literature-metric"><span class="lit-icon" aria-hidden="true"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M3 4h6l3 3 3-3h6v16h-6l-3 2-3-2H3zM12 7v15"/></svg></span>\n    <strong>{{ "{:,}".format(total_publications) }}</strong>\n    Unique publications\n</div>\n\n<div class="metric lit-metric" data-motion="literature-metric"><span class="lit-icon" aria-hidden="true"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/></svg></span>\n    <strong>{{ "{:,}".format(total_retrieved) }}</strong>\n    Retrieved publications\n</div>\n\n<div class="metric lit-metric" data-motion="literature-metric"><span class="lit-icon" aria-hidden="true"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><circle cx="4" cy="4" r="2"/><circle cx="20" cy="4" r="2"/><circle cx="4" cy="20" r="2"/><circle cx="20" cy="20" r="2"/><path d="m6 6 4 4m4 4 4 4M6 18l4-4m4-4 4-4"/></svg></span>\n    <strong>{{ "{:,}".format(total_links) }}</strong>\n    Publication-association links\n</div>\n\n<div class="metric lit-metric" data-motion="literature-metric"><span class="lit-icon" aria-hidden="true"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M4 4c12 0 4 16 16 16M20 4C8 4 16 20 4 20"/><path d="m8 6 8 8M8 18l8-8"/></svg></span><strong>{{ available_genes|length }}</strong>Genes represented</div>\n<div class="metric lit-metric" data-motion="literature-metric"><span class="lit-icon" aria-hidden="true"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 4 7v6c0 5 8 8 8 8s8-3 8-8V7z"/><path d="m8 12 3 3 5-6"/></svg></span>\n    <strong>{{ total_review }}</strong>\n    Links flagged by source audit\n</div>\n\n</div>\n\n\n<section class="panel">\n\n<h2>Search scientific literature</h2>\n\n<form method="get"\n      action="{{ url_for(request.endpoint) }}">\n\n<div class="filters">\n\n<div class="search-wide">\n\n<label for="q">Global search</label>\n\n<input id="q" name="q"\n       value="{{ filters.q }}"\n       placeholder="Title, PMID, DOI, author, gene or disease">\n\n</div>\n\n<div>\n\n<label for="gene">Gene</label>\n\n<select id="gene" name="gene">\n\n<option value="">All genes</option>\n\n{% for gene in available_genes %}\n\n<option value="{{ gene }}"\n    {% if filters.gene == gene %}\n        selected\n    {% endif %}>\n\n    {{ gene }}\n\n</option>\n\n{% endfor %}\n\n</select>\n\n</div>\n\n\n<div>\n\n<label for="disease">Disease or syndrome</label>\n\n<input id="disease" name="disease"\n       value="{{ filters.disease }}"\n       placeholder="Rothmund-Thomson">\n\n</div>\n\n\n<div>\n\n<label for="year">Publication year</label>\n\n<select id="year" name="year">\n\n<option value="">All years</option>\n\n{% for year in available_years %}\n\n<option value="{{ year }}"\n    {% if filters.year == year|string %}\n        selected\n    {% endif %}>\n\n    {{ year }}\n\n</option>\n\n{% endfor %}\n\n</select>\n\n</div>\n\n\n<div>\n\n<label for="journal">Journal</label>\n\n<input id="journal" name="journal"\n       value="{{ filters.journal }}"\n       placeholder="Journal name">\n\n</div>\n\n\n<div>\n\n<label for="quality">Reference quality</label>\n\n<select id="quality" name="quality">\n\n<option value="">All quality statuses</option>\n\n<option value="review"\n    {% if filters.quality == "review" %}\n        selected\n    {% endif %}>\n    All source-audit review flags\n</option>\n\n{% for quality in available_quality %}\n\n<option value="{{ quality }}"\n    {% if filters.quality == quality %}\n        selected\n    {% endif %}>\n    {{ quality }}\n</option>\n\n{% endfor %}\n\n</select>\n\n</div>\n\n\n<div>\n\n<label for="status">Retrieval status</label>\n\n<select id="status" name="status">\n\n<option value="">All records</option>\n\n{% for status in [\n    "Retrieved",\n    "Not returned or unsupported record"\n] %}\n\n<option value="{{ status }}"\n    {% if filters.status == status %}\n        selected\n    {% endif %}>\n    {{ status }}\n</option>\n\n{% endfor %}\n\n</select>\n\n</div>\n\n\n<div>\n\n<button type="submit">Search publications</button>\n\n</div>\n\n</div>\n\n</form>\n\n<p>\n    <a href="{{ url_for(request.endpoint) }}">Reset filters</a>\n    &nbsp; | &nbsp;\n    <a href="?gene=RECQL4">RECQL4</a>\n    &nbsp; | &nbsp;\n    <a href="?gene=TP53">TP53</a>\n    &nbsp; | &nbsp;\n    <a href="?quality=review">Quality audit</a>\n</p>\n\n</section>\n\n\n<section class="panel">\n\n<h2>Scientific data quality control</h2>\n\n{% for status, count in\n       quality_counts.items() %}\n\n<p>\n\n<span class="tag\n    {% if \'collision\' in status|lower %}\n        danger\n    {% elif status != confirmed_status %}\n        warning\n    {% else %}\n        neutral\n    {% endif %}">\n\n    {{ status }}\n\n</span>\n\n<strong>{{ count }}</strong>\n\n</p>\n\n{% endfor %}\n\n<div class="notice">\n\nA confirmed source link does not establish\nscientific relevance or clinical pathogenicity.\n\nReferences with unresolved provenance or\nidentifier collisions must be reviewed before\nbeing treated as supporting evidence.\n\n</div>\n\n</section>\n\n\n<section class="panel">\n\n<h2>Publication timeline</h2>\n\n<p class="muted">\n\nCounts of unique matching publications with\nknown publication years. Showing up to the\n20 most recent represented years.\n\n</p>\n\n{% if chart %}\n\n<div class="chart">\n\n{% for item in chart %}\n\n<div class="bar-column">\n\n<strong>{{ item.count }}</strong>\n\n<div class="bar-space">\n\n<div class="bar"\n     style="height: {{ item.height }}%;"\n     title="{{ item.year }}: {{ item.count }}">\n\n</div>\n\n</div>\n\n{{ item.year }}\n\n</div>\n\n{% endfor %}\n\n</div>\n\n{% else %}\n\n<p>No publication years available for this search.</p>\n\n{% endif %}\n\n</section>\n\n\n<section class="panel">\n\n<h2>Search results</h2>\n\n<strong>{{ matched_publications }}</strong>\nunique publications\n\n&nbsp; | &nbsp;\n\n{{ matched_link_count }} matching association links\n\n&nbsp; | &nbsp;\n\n{{ matched_review_count }} source-audit review flags\n\n{% if observations_count %}\n\n<p class="muted">\nAdditional title-based observations:\n{{ observations_count }} matching links.\nThese are separate from the original audit.\n</p>\n\n{% endif %}\n\n<p class="muted">\n\nShowing {{ first_result }}–{{ last_result }}\nof {{ matched_publications }} publications.\n\n</p>\n\n</section>\n\n\n{% for p in publications %}\n\n<article class="publication">\n\n<span class="tag">PMID: {{ p.pmid }}</span>\n\n{% if p.publication_year %}\n\n<span class="tag">\n    {{ p.publication_year }}\n</span>\n\n{% endif %}\n\n{% if p.retrieval_status != "Retrieved" %}\n\n<span class="tag warning">\n    Metadata unavailable\n</span>\n\n{% endif %}\n\n<h3>\n\n<a href="{{ p.pubmed_url }}"\n   target="_blank"\n   rel="noopener noreferrer">\n\n{{ p.title or "Publication title not retrieved" }}\n\n</a>\n\n</h3>\n\n{% if p.author_names %}\n\n<p class="muted">\n\n{{ p.author_names[:8] | join(", ") }}\n\n{% if p.author_names|length > 8 %}\n    et al.\n{% endif %}\n\n</p>\n\n{% endif %}\n\n<p><em>{{ p.journal or "Journal not available" }}</em></p>\n\n<div class="links">\n\n<a href="{{ p.pubmed_url }}"\n   target="_blank"\n   rel="noopener noreferrer">\n\n   PubMed\n\n</a>\n\n{% if p.doi_url %}\n\n<a href="{{ p.doi_url }}"\n   target="_blank"\n   rel="noopener noreferrer">\n\n   DOI\n\n</a>\n\n{% endif %}\n\n{% if p.pmc_url %}\n\n<a href="{{ p.pmc_url }}"\n   target="_blank"\n   rel="noopener noreferrer">\n\n   PubMed Central\n\n</a>\n\n{% endif %}\n\n</div>\n\n\n\n{% if not literature_study and p.quality_flags %}\n\n    <div class="notice">\n\n        <strong>Publication quality notices</strong>\n\n        {% for flag in p.quality_flags %}\n\n            <p>\n                <span class="tag\n                    {% if \'retraction\' in flag|lower %}\n                        danger\n                    {% else %}\n                        warning\n                    {% endif %}">\n\n                    {{ flag }}\n\n                </span>\n            </p>\n\n        {% endfor %}\n\n        <p class="muted">\n            Consult the original PubMed record.\n            Scientific relevance has not been\n            independently established.\n        </p>\n\n    </div>\n\n{% endif %}\n\n{% if p.publication_types %}\n\n\n{% for kind in p.publication_types[:4] %}\n\n<span class="tag neutral">{{ kind }}</span>\n\n{% endfor %}\n\n{% endif %}\n\n\n{% if p.notices %}\n\n<details>\n\n<summary>Related publication notices</summary>\n\n{% for notice in p.notices %}\n\n<p>\n\n{{ notice.relationship or "Related record" }}\n\n— {{ notice.reference or "Reference unavailable" }}\n\n{% if notice.pmid %}\n\n<a href="https://pubmed.ncbi.nlm.nih.gov/{{ notice.pmid|urlencode }}/"\n   target="_blank"\n   rel="noopener noreferrer">\n\n   PMID {{ notice.pmid }}\n\n</a>\n\n{% endif %}\n\n</p>\n\n{% endfor %}\n\n</details>\n\n{% endif %}\n\n\n<details>\n\n<summary>\n\n{{ p.links|length }} matching scientific associations\n\n{% if p.links|length != p.all_link_count %}\n    of {{ p.all_link_count }} total\n{% endif %}\n\n</summary>\n\n\n{% for link in p.links %}\n\n<div class="link-card">\n\n<strong>\n\n{% if link.gene_symbol %}\n\n<a href="{{ url_for(\n    \'science.explorer\',\n    gene=link.gene_symbol\n) }}">\n\n{{ link.gene_symbol }}\n\n</a>\n\n{% else %}\n\nGene not assigned\n\n{% endif %}\n\n</strong>\n\n— {{ link.disease_name or "Disease not assigned" }}\n\n<p>\n\n<span class="tag\n    {% if \'collision\' in link.quality_status|lower %}\n        danger\n    {% elif link.review_required %}\n        warning\n    {% else %}\n        neutral\n    {% endif %}">\n\n{{ link.quality_status }}\n\n</span>\n\n</p>\n\n\n\n<!-- HCE LITERATURE DISEASE LINK 125.4.1.14 -->\n\n{% if link.gene_symbol %}\n\n<div class="links">\n\n    <a href="{{ url_for(\n        \'science.explorer\',\n        gene=link.gene_symbol\n    ) }}">\n\n        Gene Profile\n\n    </a>\n\n    <a class="lit-disease-link"\n       href="{{ request.script_root }}/diseases?gene={{ link.gene_symbol|urlencode }}">\n\n        Disease Network\n\n    </a>\n\n</div>\n\n{% endif %}\n\n<p class="muted">\n\nScientific relevance:\n{{ link.scientific_relevance or "Not assessed" }}\n\n</p>\n\n{% if link.title_observation %}\n\n<div class="notice">\n\n<strong>Additional title observation</strong>\n\n<p>{{ link.title_observation }}</p>\n\n</div>\n\n{% endif %}\n\n\n{% if link.original_sources %}\n\n<details>\n\n<summary>Original curation sources</summary>\n\n{% for source in link.original_sources %}\n\n<p>\n\n{{ source.submitter or "Submitter not reported" }}\n\n<br>\n\n<span class="muted">\n{{ source.curation_id or "Curation ID unavailable" }}\n</span>\n\n\n{% if source.version_number is defined\n      and source.version_number %}\n\n    <br>\n\n    <span class="muted">\n        Source version: {{ source.version_number }}\n    </span>\n\n{% endif %}\n\n{% if source.source_url is defined\n      and safe_link(source.source_url) %}\n\n\n<br>\n\n<a href="{{ safe_link(source.source_url) }}"\n   target="_blank"\n   rel="noopener noreferrer">\n\n   Original scientific assessment\n\n</a>\n\n{% endif %}\n\n</p>\n\n{% endfor %}\n\n</details>\n\n{% endif %}\n\n</div>\n\n{% endfor %}\n\n</details>\n\n</article>\n\n{% else %}\n\n<section class="panel">\n\n<p>No publications match the selected filters.</p>\n\n</section>\n\n{% endfor %}\n\n\n<div class="pagination">\n\n{% if page > 1 %}\n\n<a href="{{ previous_url }}">Previous</a>\n\n{% endif %}\n\n<span>Page {{ page }} of {{ pages }}</span>\n\n{% if page < pages %}\n\n<a href="{{ next_url }}">Next</a>\n\n{% endif %}\n\n</div>\n\n\n<footer>\n\nHereditary Cancer Explorer · Research and education\n\n<br>\n\n\nBibliographic metadata: NCBI PubMed / NLM\n\n{% if not literature_study %}\n\n    <br>\n\n    Association provenance:\n    <a href="https://thegencc.org/"\n       target="_blank"\n       rel="noopener noreferrer">GenCC</a>\n\n{% endif %}\n\n\n<br>\n\nNot a clinical diagnostic tool\n\n</footer>\n\n</main>\n\n\n\n<script>\n(() => {\n\n    if (\n        matchMedia("(prefers-reduced-motion: reduce)").matches\n    ) return;\n\n    const cards = document.querySelectorAll(\n        ".hce-literature .lit-metric strong"\n    );\n\n    const formatter = new Intl.NumberFormat("en-US");\n\n    function animateCounter(element) {\n\n        const original = element.textContent.trim();\n        const clean = original.replace(/,/g, "");\n\n        if (!/^\\d+$/.test(clean)) return;\n\n        const target = Number(clean);\n\n        if (!Number.isSafeInteger(target)) return;\n\n        const accessible = document.createElement("span");\n        accessible.className = "lit-sr-only";\n        accessible.textContent = original;\n\n        const visible = document.createElement("span");\n        visible.setAttribute("aria-hidden", "true");\n        visible.textContent = original;\n\n        element.replaceChildren(accessible, visible);\n\n        const start = performance.now();\n        const duration = 1200;\n\n        function tick(now) {\n\n            const progress = Math.min(\n                (now - start) / duration, 1\n            );\n\n            const eased = 1 - Math.pow(\n                1 - progress, 3\n            );\n\n            visible.textContent = formatter.format(\n                Math.round(target * eased)\n            );\n\n            if (progress < 1) {\n                requestAnimationFrame(tick);\n            } else {\n                visible.textContent = original;\n            }\n\n        }\n\n        requestAnimationFrame(tick);\n\n    }\n\n    if ("IntersectionObserver" in window) {\n\n        const observer = new IntersectionObserver(\n            entries => entries.forEach(entry => {\n\n                if (!entry.isIntersecting) return;\n\n                animateCounter(entry.target);\n\n                observer.unobserve(entry.target);\n\n            }),\n            {threshold: 0.25}\n        );\n\n        cards.forEach(card => observer.observe(card));\n\n    } else {\n\n        cards.forEach(animateCounter);\n\n    }\n\n})();\n</script>\n\n\n</body>\n\n</html>\n'
