
"""Interactive public gene-disease association explorer."""

import json
import re

from collections import defaultdict
from urllib.parse import urlsplit

from flask import (
    Blueprint,
    current_app,
    render_template_string,
    request
)

from cancer_navigation import set_explorer_context
from db import get_connection


disease_network = Blueprint(
    "disease_network",
    __name__
)


# ==========================================
# 1. IDENTIFIER NORMALISATION
# ==========================================

def clean(value):

    return str(value or "").strip()


def normalise_mondo(value):

    match = re.fullmatch(
        r"MONDO[:_](\d+)",
        clean(value),
        re.IGNORECASE
    )

    if match:

        return "MONDO:" + match.group(1)

    return ""


def safe_url(value):

    value = clean(value)
    parsed = urlsplit(value)

    if parsed.scheme == "https" and parsed.hostname:

        return value

    return ""


def disease_key(row):

    mondo = normalise_mondo(
        row.get("disease_id")
    )

    if mondo:

        return mondo

    identifier = clean(
        row.get("disease_id")
    )

    if identifier:

        return (
            "ID:"
            + identifier.upper()
        )

    # Do not automatically merge diseases
    # across databases using names alone.

    return (
        row["source"]
        + ":NAME:"
        + clean(row["disease_name"]).casefold()
    )


def parse_json(value):

    if isinstance(value, (list, dict)):

        return value

    if not value:

        return []

    try:

        return json.loads(value)

    except (ValueError, TypeError):

        return []


# ==========================================
# 2. PUBLIC DATABASE QUERIES
# ==========================================

def load_public_data(password):

    from os import environ as _hce_environ
    connection = get_connection(password)

    cursor = connection.cursor(
        dictionary=True
    )

    try:

        cursor.execute("""
            SELECT DATABASE() AS db
        """)

        if cursor.fetchone()["db"] != (
            (_hce_environ["HCE_DB_NAME"] if _hce_environ.get("HCE_PUBLIC_DEPLOYMENT") == "1" else "hereditary_cancer_l10")
        ):

            raise ValueError(
                "Unexpected database"
            )

        cursor.execute("""
            SELECT
                gene_symbol,
                official_gene_name,
                chromosome
            FROM genes
            ORDER BY gene_symbol
        """)

        genes = cursor.fetchall()

        cursor.execute("""
            SELECT
                gene_symbol,
                disease_name,
                disease_id,
                mondo_ids,
                omim_ids,
                evidence_level,
                inheritance,
                submitter AS organisation,
                assertion_date,
                public_report_url AS source_url,
                sgc_id AS record_id
            FROM gencc_gene_disease
            ORDER BY gene_symbol, disease_name
        """)

        gencc = cursor.fetchall()

        for row in gencc:

            row["source"] = "GenCC"

        cursor.execute("""
            SELECT
                gene_symbol,
                disease_name,
                mondo_id AS disease_id,
                evidence_level,
                inheritance,
                expert_panel AS organisation,
                assertion_date,
                source_url,
                record_number AS record_id
            FROM clingen_gene_validity
            ORDER BY gene_symbol, disease_name
        """)

        clingen = cursor.fetchall()

        for row in clingen:

            row["source"] = "ClinGen"

        cursor.execute("""
            SELECT
                mondo_id,
                omim_id,
                mapping_predicate,
                mapping_source,
                requires_review
            FROM mondo_omim_mappings
            ORDER BY mondo_id, omim_id
        """)

        mappings = cursor.fetchall()

    finally:

        cursor.close()
        connection.close()

    allowed_genes = {
        row["gene_symbol"]
        for row in genes
    }

    records = []

    for row in gencc + clingen:

        if row["gene_symbol"] not in allowed_genes:

            continue

        row["disease_name"] = (
            clean(row["disease_name"])
            or "Unspecified disease"
        )

        row["evidence_level"] = (
            clean(row["evidence_level"])
            or "Not reported"
        )

        row["inheritance"] = (
            clean(row["inheritance"])
            or "Not reported"
        )

        row["key"] = disease_key(row)

        row["source_url"] = safe_url(
            row["source_url"]
        )

        row["mondo_ids"] = parse_json(
            row.get("mondo_ids")
        )

        row["omim_ids"] = parse_json(
            row.get("omim_ids")
        )

        records.append(row)

    return genes, records, mappings


# ==========================================
# 3. DISEASE CATALOGUE
# ==========================================

def build_disease_catalogue(records):

    catalogue = {}

    for row in records:

        key = row["key"]

        if key not in catalogue:

            catalogue[key] = {
                "key": key,
                "name": row["disease_name"],
                "genes": set(),
                "sources": set(),
                "names": set()
            }

        entry = catalogue[key]

        entry["genes"].add(
            row["gene_symbol"]
        )

        entry["sources"].add(
            row["source"]
        )

        entry["names"].add(
            row["disease_name"]
        )

    return catalogue


# ==========================================
# 4. INTERACTIVE GRAPH DATA
# ==========================================

def build_network(
    records,
    catalogue,
    selected_gene,
    selected_disease
):

    nodes = []
    edges = []

    grouped = defaultdict(list)

    if selected_disease:

        focus = {
            "id": "focus",
            "label": catalogue[
                selected_disease
            ]["name"],
            "kind": "disease",
            "value": selected_disease
        }

        for row in records:

            grouped[
                row["gene_symbol"]
            ].append(row)

        node_kind = "gene"

    else:

        focus = {
            "id": "focus",
            "label": selected_gene,
            "kind": "gene",
            "value": selected_gene
        }

        for row in records:

            grouped[
                row["key"]
            ].append(row)

        node_kind = "disease"

    focus["count"] = len(records)

    nodes.append(focus)

    ordered = sorted(
        grouped.items(),
        key=lambda item: (
            -len(item[1]),
            item[0]
        )
    )

    # Keep dense networks readable.
    # Every matching record remains available
    # in the evidence table.

    visible_limit = 24

    for index, (key, rows) in enumerate(
        ordered[:visible_limit]
    ):

        node_id = f"node-{index}"

        label = (
            key
            if node_kind == "gene"
            else catalogue[key]["name"]
        )

        nodes.append({
            "id": node_id,
            "label": label,
            "kind": node_kind,
            "value": key,
            "count": len(rows),
            "sources": sorted({
                row["source"]
                for row in rows
            }),
            "evidence": sorted({
                row["evidence_level"]
                for row in rows
            })
        })

        edges.append({
            "source": "focus",
            "target": node_id,
            "count": len(rows)
        })

    return {
        "nodes": nodes,
        "edges": edges,
        "hidden": max(
            0,
            len(ordered) - visible_limit
        )
    }


# ==========================================
# 5. FLASK ROUTE
# ==========================================

@disease_network.route("/diseases")
def disease_network_page():

    password = current_app.config[
        "DB_PASSWORD"
    ]

    genes, records, mappings = (
        load_public_data(password)
    )

    catalogue = build_disease_catalogue(
        records
    )

    gene_symbols = [
        row["gene_symbol"]
        for row in genes
    ]

    selected_disease = request.args.get(
        "disease", ""
    )

    if selected_disease not in catalogue:

        selected_disease = ""

    default_gene = (
        ""
        if selected_disease
        else "BRCA2"
    )

    selected_gene = request.args.get(
        "gene",
        default_gene
    ).strip().upper()

    if selected_gene not in gene_symbols:

        selected_gene = ""

    tab_gene = selected_gene if "gene" in request.args else ""

    if not selected_gene and not selected_disease:

        selected_gene = (
            "BRCA2"
            if "BRCA2" in gene_symbols
            else gene_symbols[0]
            if gene_symbols
            else ""
        )

    evidence_options = sorted({
        row["evidence_level"]
        for row in records
    })

    inheritance_options = sorted({
        row["inheritance"]
        for row in records
    })

    selected_source = request.args.get(
        "source", ""
    )

    if selected_source not in (
        "",
        "GenCC",
        "ClinGen"
    ):

        selected_source = ""

    selected_evidence = request.args.get(
        "evidence", ""
    )

    if selected_evidence not in evidence_options:

        selected_evidence = ""

    selected_inheritance = request.args.get(
        "inheritance", ""
    )

    if selected_inheritance not in inheritance_options:

        selected_inheritance = ""

    filtered = []

    for row in records:

        if selected_gene and (
            row["gene_symbol"] != selected_gene
        ):

            continue

        if selected_disease and (
            row["key"] != selected_disease
        ):

            continue

        if selected_source and (
            row["source"] != selected_source
        ):

            continue

        if selected_evidence and (
            row["evidence_level"] != selected_evidence
        ):

            continue

        if selected_inheritance and (
            row["inheritance"] != selected_inheritance
        ):

            continue

        filtered.append(row)

    network = build_network(
        filtered,
        catalogue,
        selected_gene,
        selected_disease
    )

    relevant_mondo = {
        row["key"]
        for row in filtered
        if row["key"].startswith("MONDO:")
    }

    relevant_mappings = [

        row for row in mappings

        if normalise_mondo(
            row["mondo_id"]
        ) in relevant_mondo

    ]

    metrics = {
        "genes": len({
            row["gene_symbol"]
            for row in filtered
        }),
        "diseases": len({
            row["key"]
            for row in filtered
        }),
        "records": len(filtered),
        "sources": len({
            row["source"]
            for row in filtered
        })
    }

    set_explorer_context(
        gene=tab_gene,
        mondo=normalise_mondo(selected_disease),
        source=selected_source,
    )

    return render_template_string(
        TEMPLATE,
        genes=genes,
        diseases=sorted(
            catalogue.values(),
            key=lambda row: (
                row["name"].casefold(),
                row["key"]
            )
        ),
        selected_gene=selected_gene,
        selected_disease=selected_disease,
        selected_source=selected_source,
        selected_evidence=selected_evidence,
        selected_inheritance=selected_inheritance,
        evidence_options=evidence_options,
        inheritance_options=inheritance_options,
        records=filtered,
        network=network,
        metrics=metrics,
        mappings=relevant_mappings,
        total_records=len(records)
    )


# ==========================================
# 6. HTML TEMPLATE
# ==========================================

TEMPLATE = '\n<!DOCTYPE html>\n<html lang="en">\n\n<head>\n\n<meta charset="UTF-8">\n\n<meta name="viewport"\ncontent="width=device-width, initial-scale=1">\n\n<title>Disease Network | Hereditary Cancer Explorer</title>\n\n<style>\n\n:root {\n    --graphite: #24262B;\n    --accent: #91483F;\n    --copper: #D4A28C;\n    --ivory: #F8F7F3;\n    --sand: #E5DED3;\n    --muted: #716B65;\n}\n\n* {\n    box-sizing: border-box;\n}\n\nbody {\n    margin: 0;\n    background: var(--ivory);\n    color: var(--graphite);\n    font-family: "Manrope", "Segoe UI", Arial, sans-serif;\n    line-height: 1.6;\n}\n\nmain {\n    width: min(1450px, 94%);\n    margin: 26px auto 55px;\n}\n\n.hero {\n    padding: 32px;\n    border-radius: 18px;\n    background: linear-gradient(\n        115deg,\n        #24262B,\n        #443635\n    );\n    color: white;\n}\n\n.hero h1 {\n    font-family: "Instrument Serif", Georgia, serif;\n    font-size: clamp(30px, 4vw, 45px);\n    font-weight: 400;\n    margin: 8px 0;\n    letter-spacing: -1px;\n}\n\n.hero p {\n    margin: 0;\n    color: #E2D5CF;\n}\n\n.eyebrow {\n    color: var(--copper);\n    font-size: 11px;\n    font-weight: 700;\n    letter-spacing: 2px;\n    text-transform: uppercase;\n}\n\n.panel {\n    margin-top: 20px;\n    padding: 24px;\n    background: white;\n    border: 1px solid var(--sand);\n    border-radius: 16px;\n}\n\nh2 {\n    margin: 0 0 10px;\n    font-size: 23px;\n    letter-spacing: -.5px;\n}\n\n.muted {\n    color: var(--muted);\n    font-size: 13px;\n}\n\n.filters {\n    display: grid;\n    grid-template-columns:\n        repeat(auto-fit, minmax(170px, 1fr));\n    gap: 15px;\n    align-items: end;\n}\n\nlabel {\n    display: block;\n    margin-bottom: 6px;\n    font-size: 12px;\n    font-weight: 650;\n}\n\nselect {\n    width: 100%;\n    min-width: 0;\n    border: 1px solid var(--sand);\n    border-radius: 9px;\n    padding: 11px;\n    background: white;\n    color: var(--graphite);\n    font: inherit;\n    font-size: 13px;\n}\n\nbutton,\n.action-link {\n    display: inline-flex;\n    align-items: center;\n    justify-content: center;\n    padding: 10px 17px;\n    border: 1px solid var(--accent);\n    border-radius: 8px;\n    background: var(--accent);\n    color: white;\n    font: inherit;\n    font-size: 13px;\n    cursor: pointer;\n    text-decoration: none;\n    transition:\n        background .18s,\n        transform .18s;\n}\n\nbutton:hover,\n.action-link:hover {\n    background: #733B34;\n    transform: translateY(-2px);\n}\n\nbutton:focus-visible,\na:focus-visible,\nselect:focus-visible {\n    outline: 3px solid var(--copper);\n    outline-offset: 3px;\n}\n\n.secondary-button {\n    background: white;\n    color: var(--accent);\n    border-color: var(--sand);\n}\n\n.secondary-button:hover {\n    color: white;\n}\n\n.metrics {\n    display: grid;\n    grid-template-columns: repeat(4, 1fr);\n    gap: 15px;\n    margin-top: 20px;\n}\n\n.metric {\n    padding: 22px;\n    border-radius: 15px;\n    background: white;\n    border: 1px solid var(--sand);\n    transition:\n        transform .2s ease,\n        box-shadow .2s ease,\n        border-color .2s ease;\n}\n\n.metric:hover {\n    transform: translateY(-5px);\n    border-color: var(--copper);\n    box-shadow: 0 10px 24px #44363512;\n}\n\n.metric strong {\n    display: block;\n    color: var(--accent);\n    font-size: 35px;\n    font-weight: 650;\n    font-variant-numeric: tabular-nums;\n    letter-spacing: -1px;\n}\n\n.network-layout {\n    display: grid;\n    grid-template-columns: minmax(0, 1fr) 250px;\n    gap: 20px;\n}\n\n.network-frame {\n    min-width: 0;\n    background: #FAF8F5;\n    border: 1px solid var(--sand);\n    border-radius: 12px;\n    overflow: hidden;\n}\n\n#network {\n    display: block;\n    width: 100%;\n    min-height: 430px;\n    touch-action: pan-y;\n}\n\n.network-node {\n    cursor: grab;\n    touch-action: none;\n}\n\n.network-node:active {\n    cursor: grabbing;\n}\n\n.network-node circle {\n    transition: stroke-width .15s;\n}\n\n.network-node:hover circle,\n.network-node:focus circle {\n    stroke: #24262B;\n    stroke-width: 3;\n}\n\n.network-node text {\n    pointer-events: none;\n    user-select: none;\n    font-family: inherit;\n}\n\n.network-controls {\n    display: flex;\n    gap: 7px;\n    flex-wrap: wrap;\n    margin: 14px 0;\n}\n\n.legend {\n    display: flex;\n    flex-wrap: wrap;\n    gap: 18px;\n    margin: 14px;\n    font-size: 12px;\n}\n\n.dot {\n    width: 12px;\n    height: 12px;\n    border-radius: 50%;\n    display: inline-block;\n    margin-right: 6px;\n}\n\n.gene-dot {\n    background: var(--accent);\n}\n\n.disease-dot {\n    background: var(--copper);\n}\n\n.details {\n    padding: 18px;\n    background: var(--ivory);\n    border: 1px solid var(--sand);\n    border-radius: 12px;\n    align-self: start;\n    overflow-wrap: anywhere;\n}\n\n.details h3 {\n    margin: 5px 0 12px;\n}\n\n.details .action-link {\n    margin-top: 12px;\n    width: 100%;\n}\n\n.table-wrap {\n    overflow-x: auto;\n}\n\ntable {\n    border-collapse: collapse;\n    width: 100%;\n    font-size: 13px;\n}\n\nth, td {\n    padding: 12px;\n    border-bottom: 1px solid var(--sand);\n    text-align: left;\n    vertical-align: top;\n}\n\nth {\n    background: var(--ivory);\n    font-size: 12px;\n    color: var(--muted);\n}\n\ntbody tr:hover {\n    background: #FCFAF7;\n}\n\ntd a {\n    color: var(--accent);\n    font-weight: 600;\n    text-decoration: none;\n}\n\ntd a:hover {\n    text-decoration: underline;\n}\n\n.identifier {\n    font-family: "IBM Plex Mono", monospace;\n    font-size: 11px;\n    color: var(--muted);\n}\n\n.source-tag {\n    display: inline-block;\n    border: 1px solid var(--sand);\n    padding: 3px 8px;\n    border-radius: 5px;\n    background: var(--ivory);\n    font-size: 11px;\n    white-space: nowrap;\n}\n\n.notice {\n    padding: 14px;\n    margin-top: 16px;\n    border-left: 3px solid var(--copper);\n    background: var(--ivory);\n    font-size: 13px;\n}\n\n@media (max-width: 900px) {\n\n    .network-layout {\n        grid-template-columns: 1fr;\n    }\n\n    .metrics {\n        grid-template-columns: repeat(2, 1fr);\n    }\n\n}\n\n@media (max-width: 550px) {\n\n    .panel, .hero {\n        padding: 17px;\n    }\n\n    .metrics {\n        gap: 8px;\n    }\n\n    .metric {\n        padding: 14px;\n    }\n\n    .metric strong {\n        font-size: 28px;\n    }\n\n    #network {\n        min-height: 300px;\n    }\n\n}\n\n@media (prefers-reduced-motion: reduce) {\n\n    * {\n        transition: none !important;\n        animation: none !important;\n    }\n\n}\n\n\n\n\n/* HCE NETWORK MOTION 123.5 */\n\n.network-frame {\n\n    overflow-x: auto;\n\n}\n\n#network {\n\n    height: auto;\n\n    min-width: 850px;\n\n}\n\n#network .hce-network-label {\n\n    fill: #2A2038;\n\n    paint-order: stroke;\n\n    stroke: #FAF8F5;\n\n    stroke-width: 3px;\n\n    stroke-linejoin: round;\n\n}\n\n#network .hce-network-edge {\n\n    stroke: #BBA9C8;\n\n    transition:\n\n        stroke 180ms ease,\n\n        opacity 180ms ease;\n\n}\n\n#network .hce-edge-related {\n\n    stroke: #675078;\n\n    opacity: .9;\n\n}\n\n#network .hce-edge-muted {\n\n    opacity: .20;\n\n}\n\n#network .hce-node-selected circle {\n\n    stroke: #2A2038;\n\n    stroke-width: 3px;\n\n}\n\n#network .network-node:focus-visible circle {\n\n    stroke: #2A2038;\n\n    stroke-width: 4px;\n\n}\n\n.details h3 {\n\n    line-height: 1.4;\n\n    overflow-wrap: anywhere;\n\n}\n\n@media (prefers-reduced-motion: reduce) {\n\n    #network .hce-network-edge {\n\n        transition: none !important;\n\n    }\n\n}\n\n</style>\n\n</head>\n\n<body>\n\n{% set root = request.script_root %}\n\n<main>\n\n<section class="hero reveal">\n\n<div class="eyebrow">\nGenomic and clinical evidence\n</div>\n\n<h1>Interactive Disease Network</h1>\n\n<p>\n\nExplore relationships between hereditary cancer\ngenes, associated disorders and clinical validity evidence.\n\n</p>\n\n</section>\n\n\n<!-- Filters -->\n\n<section class="panel">\n\n<h2>Explore associations</h2>\n\n<p class="muted">\n{{ total_records }} imported GenCC and ClinGen records\navailable for the public gene catalogue.\n</p>\n\n<form class="filters"\nid="network-form"\nmethod="get"\naction="{{ root }}/diseases">\n\n<div>\n\n<label for="gene-select">Gene</label>\n\n<select name="gene" id="gene-select">\n\n<option value="">All genes (disease view)</option>\n\n{% for gene in genes %}\n\n<option\nvalue="{{ gene.gene_symbol }}"\n{% if selected_gene == gene.gene_symbol %}\nselected\n{% endif %}>\n\n{{ gene.gene_symbol }}\n\n</option>\n\n{% endfor %}\n\n</select>\n\n</div>\n\n<div>\n\n<label for="disease-select">Disease</label>\n\n<select name="disease" id="disease-select">\n\n<option value="">All associated diseases</option>\n\n{% for disease in diseases %}\n\n<option\nvalue="{{ disease.key }}"\n{% if selected_disease == disease.key %}\nselected\n{% endif %}>\n\n{{ disease.name }}\n({{ disease.genes|length }} genes)\n— {{ disease.key }}\n\n</option>\n\n{% endfor %}\n\n</select>\n\n</div>\n\n<div>\n\n<label>Scientific source</label>\n\n<select name="source">\n\n<option value="">All sources</option>\n\n{% for source in ["GenCC", "ClinGen"] %}\n\n<option value="{{ source }}"\n{% if selected_source == source %}selected{% endif %}>\n\n{{ source }}\n\n</option>\n\n{% endfor %}\n\n</select>\n\n</div>\n\n<div>\n\n<label>Evidence level</label>\n\n<select name="evidence">\n\n<option value="">All evidence levels</option>\n\n{% for evidence in evidence_options %}\n\n<option value="{{ evidence }}"\n{% if selected_evidence == evidence %}\nselected\n{% endif %}>\n\n{{ evidence }}\n\n</option>\n\n{% endfor %}\n\n</select>\n\n</div>\n\n<div>\n\n<label>Inheritance</label>\n\n<select name="inheritance">\n\n<option value="">All inheritance types</option>\n\n{% for inheritance in inheritance_options %}\n\n<option value="{{ inheritance }}"\n{% if selected_inheritance == inheritance %}\nselected\n{% endif %}>\n\n{{ inheritance }}\n\n</option>\n\n{% endfor %}\n\n</select>\n\n</div>\n\n<button type="submit">\nExplore network &rsaquo;\n</button>\n\n</form>\n\n</section>\n\n\n<!-- Animated statistics -->\n\n<section class="metrics">\n\n{% for key, label in [\n    ("genes", "Associated genes"),\n    ("diseases", "Grouped disease identifiers"),\n    ("records", "Evidence records"),\n    ("sources", "Scientific sources")\n] %}\n\n<article class="metric reveal">\n\n<strong data-count="{{ metrics[key] }}">\n{{ metrics[key] }}\n</strong>\n\n<div class="muted">{{ label }}</div>\n\n</article>\n\n{% endfor %}\n\n</section>\n\n\n<!-- Interactive network -->\n\n<section class="panel reveal">\n\n<h2>Gene–disease connections</h2>\n\n<p class="muted">\n\nSelect a node to inspect its evidence.\nDrag nodes to rearrange the network.\nUse the zoom controls to examine individual connections.\n\n</p>\n\n<div class="network-controls">\n\n<button type="button"\nclass="secondary-button"\nid="zoom-in">+ Zoom</button>\n\n<button type="button"\nclass="secondary-button"\nid="zoom-out">− Zoom</button>\n\n<button type="button"\nclass="secondary-button"\nid="reset-network">Reset view</button>\n\n</div>\n\n<div class="network-layout">\n\n<div class="network-frame">\n\n<svg id="network"\nviewBox="0 0 900 660"\nxmlns="http://www.w3.org/2000/svg"\naria-label="Interactive gene and disease association graph">\n\n<g id="edges-layer"></g>\n<g id="nodes-layer"></g>\n\n</svg>\n\n<div class="legend">\n\n<span>\n<span class="dot gene-dot"></span>\nGene\n</span>\n\n<span>\n<span class="dot disease-dot"></span>\nDisease\n</span>\n\n<span>Lines represent recorded associations</span>\n\n</div>\n\n</div>\n\n<aside class="details" aria-live="polite">\n\n<div class="eyebrow" style="color:#91483F">\nSelected node\n</div>\n\n<h3 id="detail-title">Overview</h3>\n\n<p id="detail-type" class="muted"></p>\n\n<p id="detail-count"></p>\n\n<p id="detail-sources" class="muted"></p>\n\n<p id="detail-evidence" class="muted"></p>\n\n<button type="button"\nid="detail-explore"\nhidden>\n\nExplore connections &rsaquo;\n\n</button>\n\n<a id="detail-profile"\nclass="action-link"\nhidden>\n\nOpen gene profile &rsaquo;\n\n</a>\n\n</aside>\n\n</div>\n\n{% if network.hidden %}\n\n<div class="notice">\n\nFor readability, the graph displays the first\n24 connected nodes ordered by record count.\n\n{{ network.hidden }} additional nodes are represented\nin the complete evidence table below.\n\n</div>\n\n{% endif %}\n\n{% if not records %}\n\n<div class="notice">\n\nNo records match the selected filters.\nThis does not establish that a biological association\nis absent.\n\n</div>\n\n{% endif %}\n\n</section>\n\n\n<!-- Evidence table -->\n\n<section class="panel reveal">\n\n<h2>Scientific evidence</h2>\n\n<p class="muted">\n\n{{ records|length }} matching records.\nIndividual database assertions remain separate.\n\n</p>\n\n<div class="table-wrap">\n\n<table>\n\n<thead>\n\n<tr>\n<th>Gene</th>\n<th>Disease</th>\n<th>Evidence</th>\n<th>Inheritance</th>\n<th>Source</th>\n<th>Organisation</th>\n<th>Assertion date</th>\n<th>Reference</th>\n</tr>\n\n</thead>\n\n<tbody>\n\n{% for row in records %}\n\n<tr>\n\n<td>\n\n<a href="{{ root }}/science?gene={{ row.gene_symbol|urlencode }}">\n\n{{ row.gene_symbol }} &rsaquo;\n\n</a>\n\n</td>\n\n<td>\n\n<strong>{{ row.disease_name }}</strong>\n\n<div class="identifier">\n\n{{ row.disease_id or "No explicit disease ID" }}\n\n</div>\n\n</td>\n\n<td>{{ row.evidence_level }}</td>\n\n<td>{{ row.inheritance }}</td>\n\n<td>\n\n<span class="source-tag">\n\n{{ row.source }}\n\n</span>\n\n</td>\n\n<td>{{ row.organisation or "—" }}</td>\n\n<td>{{ row.assertion_date or "—" }}</td>\n\n<td>\n\n{% if row.source_url %}\n\n<a href="{{ row.source_url }}"\ntarget="_blank"\nrel="noopener noreferrer">\n\nSource &#8599;\n\n</a>\n\n{% else %}\n\n—\n\n{% endif %}\n\n</td>\n\n</tr>\n\n{% else %}\n\n<tr>\n\n<td colspan="8">\n\nNo matching evidence records.\n\n</td>\n\n</tr>\n\n{% endfor %}\n\n</tbody>\n\n</table>\n\n</div>\n\n</section>\n\n\n<!-- Disease identifier cross-references -->\n\n{% if mappings %}\n\n<section class="panel reveal">\n\n<h2>MONDO–OMIM cross-references</h2>\n\n<p class="muted">\n\nIdentifier mappings for diseases displayed in\nthe selected evidence records.\n\n</p>\n\n<div class="table-wrap">\n\n<table>\n\n<thead>\n\n<tr>\n<th>MONDO</th>\n<th>OMIM</th>\n<th>Mapping predicate</th>\n<th>Mapping source</th>\n<th>Review status</th>\n</tr>\n\n</thead>\n\n<tbody>\n\n{% for row in mappings %}\n\n<tr>\n\n<td class="identifier">\n{{ row.mondo_id }}\n</td>\n\n<td class="identifier">\n{{ row.omim_id }}\n</td>\n\n<td>\n{{ row.mapping_predicate or "Not reported" }}\n</td>\n\n<td>\n{{ row.mapping_source or "Not reported" }}\n</td>\n\n<td>\n\n{% if row.requires_review %}\n\nRequires review\n\n{% else %}\n\nNot flagged for review\n\n{% endif %}\n\n</td>\n\n</tr>\n\n{% endfor %}\n\n</tbody>\n\n</table>\n\n</div>\n\n<div class="notice">\n\nCross-references are identifier mappings, not independent\ngene–disease validity assertions.\n\n</div>\n\n</section>\n\n{% endif %}\n\n\n<div class="notice">\n\n<strong>Scientific interpretation:</strong>\n\nA gene–disease association does not establish the\npathogenicity of an individual variant.\n\nRecord counts are not patient counts, disease prevalence\nor independent confirmations. GenCC and ClinGen may contain\noverlapping evidence.\n\nDisease nodes use explicit identifiers where available.\nNames without identifiers are grouped conservatively\nwithin their original source.\n\n</div>\n\n</main>\n\n\n<script>\n\nconst networkData = {{ network|tojson }};\n\nconst root = {{ request.script_root|tojson }};\n\nconst reducedMotion = matchMedia(\n    "(prefers-reduced-motion: reduce)"\n).matches;\n\n\n/* ==========================================\n   ANIMATED STATISTICS\n   ========================================== */\n\ndocument.querySelectorAll("[data-count]")\n.forEach(element => {\n\n    const target = Number(element.dataset.count);\n\n    if (reducedMotion) {\n\n        element.textContent = target.toLocaleString("en-US");\n\n        return;\n    }\n\n    const start = performance.now();\n    const duration = 450;\n\n    function animate(now) {\n\n        const progress = Math.min(\n            1,\n            Math.max(0, (now - start) / duration)\n        );\n\n        const eased = 1 - Math.pow(\n            1 - progress,\n            3\n        );\n\n        element.textContent = Math.round(\n            target * eased\n        ).toLocaleString("en-US");\n\n        if (progress < 1) {\n\n            requestAnimationFrame(animate);\n        }\n    }\n\n    requestAnimationFrame(animate);\n});\n\n\n/* ==========================================\n   SECTION TRANSITIONS\n   ========================================== */\n\nif (\n    !reducedMotion\n    && "IntersectionObserver" in window\n) {\n\n    const observer = new IntersectionObserver(\n        entries => {\n\n            entries.forEach(entry => {\n\n                if (!entry.isIntersecting) {\n                    return;\n                }\n\n                if (entry.target.animate) {\n\n                    entry.target.animate(\n                        [\n                            {\n                                opacity: .25,\n                                transform: "translateY(12px)"\n                            },\n                            {\n                                opacity: 1,\n                                transform: "translateY(0)"\n                            }\n                        ],\n                        {\n                            duration: 350,\n                            easing: "ease-out"\n                        }\n                    );\n\n                }\n\n                observer.unobserve(entry.target);\n\n            });\n        }\n    );\n\n    document.querySelectorAll(".reveal")\n    .forEach(element => observer.observe(element));\n}\n\n\n/* ==========================================\n   SVG NETWORK\n   ========================================== */\n\nconst svg = document.getElementById("network");\n\nconst svgNS = "http://www.w3.org/2000/svg";\n\nconst edgesLayer = document.getElementById(\n    "edges-layer"\n);\n\nconst nodesLayer = document.getElementById(\n    "nodes-layer"\n);\n\nconst positions = new Map();\n\nconst elements = new Map();\n\nlet selectedNode = null;\n\nlet scale = 1;\n\nlet drag = null;\n\n\nfunction makeSVG(tag, attributes) {\n\n    const element = document.createElementNS(\n        svgNS,\n        tag\n    );\n\n    Object.entries(attributes).forEach(\n        ([key, value]) => {\n\n            element.setAttribute(key, value);\n\n        }\n    );\n\n    return element;\n}\n\n\n/* HCE NETWORK MOTION 123.5 */\n\nconst networkWidth = 1000;\n\nlet networkHeight = 660;\n\nlet currentScale = 1;\n\nlet zoomFrame = 0;\n\nlet detailAnimation = null;\n\n\nfunction wrapNetworkLabel(text, focus = false) {\n\n    const canvas = document.createElement("canvas");\n\n    const context = canvas.getContext("2d");\n\n    const fontFamily = getComputedStyle(svg).fontFamily;\n\n    const fontSize = focus ? 15 : 13;\n\n    const weight = focus ? 700 : 500;\n\n    const maxWidth = focus ? 210 : 215;\n\n    if (context) {\n\n        context.font = `${weight} ${fontSize}px ${fontFamily}`;\n\n    }\n\n    function width(value) {\n\n        return context\n            ? context.measureText(value).width\n            : value.length * fontSize * .65;\n\n    }\n\n    const words = String(text).trim().split(/\\s+/);\n\n    const lines = [];\n\n    let current = "";\n\n    words.forEach(word => {\n\n        const combined = current\n            ? current + " " + word\n            : word;\n\n        if (width(combined) <= maxWidth) {\n\n            current = combined;\n\n            return;\n\n        }\n\n        if (current) {\n\n            lines.push(current);\n\n            current = "";\n\n        }\n\n        // Preserve long identifiers without truncation.\n\n        for (const character of Array.from(word)) {\n\n            if (\n                current\n                && width(current + character) > maxWidth\n            ) {\n\n                lines.push(current);\n\n                current = "";\n\n            }\n\n            current += character;\n\n        }\n\n    });\n\n    if (current) lines.push(current);\n\n    return lines.length ? lines : [""];\n\n}\n\n\nfunction initialisePositions() {\n\n    positions.clear();\n\n    const nodes = networkData.nodes;\n\n    const leaves = nodes.slice(1);\n\n    const left = leaves.filter((_, index) => index % 2 === 0);\n\n    const right = leaves.filter((_, index) => index % 2 === 1);\n\n    const longestLabel = Math.max(\n        1,\n        ...leaves.map(node => wrapNetworkLabel(node.label).length)\n    );\n\n    const rowGap = Math.max(\n        78,\n        longestLabel * 16 + 24\n    );\n\n    const rows = Math.max(\n        left.length,\n        right.length,\n        1\n    );\n\n    networkHeight = Math.max(\n        660,\n        rows * rowGap + 90\n    );\n\n    const centreY = networkHeight / 2;\n\n    svg.style.aspectRatio =\n        `${networkWidth} / ${networkHeight}`;\n\n    if (!nodes.length) return;\n\n    positions.set(nodes[0].id, {\n\n        x: networkWidth / 2,\n\n        y: centreY\n\n    });\n\n    function placeColumn(column, x) {\n\n        column.forEach((node, index) => {\n\n            positions.set(node.id, {\n\n                x,\n\n                y: centreY\n                    + (index - (column.length - 1) / 2)\n                    * rowGap\n\n            });\n\n        });\n\n    }\n\n    placeColumn(left, 280);\n\n    placeColumn(right, 720);\n\n}\n\n\nfunction updatePositions() {\n\n    networkData.nodes.forEach(node => {\n\n        const point = positions.get(node.id);\n\n        const group = elements.get(node.id);\n\n        if (group) {\n\n            group.setAttribute(\n                "transform",\n                `translate(${point.x},${point.y})`\n            );\n        }\n\n    });\n\n    networkData.edges.forEach((edge, index) => {\n\n        const line = edgesLayer.children[index];\n\n        const start = positions.get(edge.source);\n\n        const end = positions.get(edge.target);\n\n        line.setAttribute("x1", start.x);\n        line.setAttribute("y1", start.y);\n        line.setAttribute("x2", end.x);\n        line.setAttribute("y2", end.y);\n\n    });\n}\n\n\nfunction selectNode(node) {\n\n    const previousSelection = selectedNode;\n    selectedNode = node;\n\n    document.getElementById(\n        "detail-title"\n    ).textContent = node.label;\n\n    document.getElementById(\n        "detail-type"\n    ).textContent = node.kind === "gene"\n        ? "Gene"\n        : "Disease";\n\n    document.getElementById(\n        "detail-count"\n    ).textContent = (\n        node.count\n        + " matching evidence records"\n    );\n\n    document.getElementById(\n        "detail-sources"\n    ).textContent = node.sources\n        ? "Sources: " + node.sources.join(", ")\n        : "";\n\n    document.getElementById(\n        "detail-evidence"\n    ).textContent = node.evidence\n        ? "Evidence: " + node.evidence.join(", ")\n        : "";\n\n    const profile = document.getElementById(\n        "detail-profile"\n    );\n\n    const explore = document.getElementById(\n        "detail-explore"\n    );\n\n    profile.hidden = node.kind !== "gene";\n\n    profile.style.display = node.kind === "gene"\n        ? "inline-flex"\n        : "none";\n\n    if (node.kind === "gene") {\n\n        profile.href = (\n            root\n            + "/science?gene="\n            + encodeURIComponent(node.value)\n        );\n\n    }\n\n    explore.hidden = false;\n\n    networkData.nodes.forEach(item => {\n\n        const group = elements.get(item.id);\n\n        const circle = group.querySelector("circle");\n\n        circle.setAttribute(\n            "stroke",\n            item.id === node.id\n                ? "#24262B"\n                : "#FFFFFF"\n        );\n\n        circle.setAttribute(\n            "stroke-width",\n            item.id === node.id ? 3 : 2\n        );\n\n    });\n\n\n\n    networkData.nodes.forEach(item => {\n\n        const group = elements.get(item.id);\n\n        if (!group) return;\n\n        group.classList.toggle(\n            "hce-node-selected",\n            item.id === node.id\n        );\n\n        group.setAttribute(\n            "aria-pressed",\n            item.id === node.id ? "true" : "false"\n        );\n\n    });\n\n\n    networkData.edges.forEach((edge, index) => {\n\n        const line = edgesLayer.children[index];\n\n        if (!line) return;\n\n        const related = (\n            edge.source === node.id\n            || edge.target === node.id\n        );\n\n        line.classList.toggle("hce-edge-related", related);\n\n        line.classList.toggle("hce-edge-muted", !related);\n\n    });\n\n\n    if (\n        previousSelection\n        && previousSelection.id !== node.id\n        && !window.matchMedia(\n            "(prefers-reduced-motion: reduce)"\n        ).matches\n    ) {\n\n        const panel = document.getElementById(\n            "detail-title"\n        ).closest(".details");\n\n        if (panel && panel.animate) {\n\n            if (detailAnimation) detailAnimation.cancel();\n\n            detailAnimation = panel.animate(\n\n                [\n                    {opacity: .65},\n                    {opacity: 1}\n                ],\n\n                {\n                    duration: 220,\n                    easing: "ease-out"\n                }\n\n            );\n\n        }\n\n    }\n\n\n}\n\n\nfunction renderNetwork() {\n\n    edgesLayer.replaceChildren();\n\n    nodesLayer.replaceChildren();\n\n    elements.clear();\n\n    networkData.edges.forEach(edge => {\n\n        const line = makeSVG("line", {\n\n            class: "hce-network-edge",\n            stroke: "#C9B7AA",\n\n            "stroke-width": Math.min(\n                4,\n                1.2 + Math.log1p(edge.count)\n            ),\n\n            opacity: .8\n\n        });\n\n        edgesLayer.appendChild(line);\n\n    });\n\n    networkData.nodes.forEach((node, index) => {\n\n        const focus = index === 0;\n\n        const group = makeSVG("g", {\n\n            class: "network-node",\n\n            tabindex: "0",\n\n            role: "button",\n\n            "aria-label": (\n                node.label\n                + ", "\n                + node.count\n                + " records"\n            )\n\n        });\n\n        const radius = focus\n            ? 34\n            : Math.min(\n                24,\n                15 + Math.sqrt(node.count)\n            );\n\n        const circle = makeSVG("circle", {\n\n            r: radius,\n\n            fill: node.kind === "gene"\n                ? "#91483F"\n                : "#D4A28C",\n\n            stroke: "#FFFFFF",\n\n            "stroke-width": 2\n\n        });\n\n        const count = makeSVG("text", {\n\n            "text-anchor": "middle",\n\n            y: 4,\n\n            fill: node.kind === "gene"\n                ? "#FFFFFF"\n                : "#24262B",\n\n            "font-size": focus ? 15 : 12,\n\n            "font-weight": 700\n\n        });\n\n        count.textContent = node.count;\n\n        const label = makeSVG("text", {\n\n            "text-anchor": "middle",\n\n            y: radius + 17,\n\n            "font-size": focus ? 14 : 10,\n\n            "font-weight": focus ? 700 : 500,\n\n            fill: "#24262B"\n\n        });\n\n        label.classList.add("hce-network-label");\n\n        const labelLines = wrapNetworkLabel(node.label, focus);\n\n        const leftSide = !focus && index % 2 === 1;\n\n        const labelX = focus\n            ? 0\n            : leftSide\n                ? -(radius + 12)\n                : radius + 12;\n\n        const labelY = focus\n            ? radius + 23\n            : -((labelLines.length - 1) * 16) / 2 + 4;\n\n        label.setAttribute(\n            "text-anchor",\n            focus ? "middle" : leftSide ? "end" : "start"\n        );\n\n        label.setAttribute("font-size", focus ? 15 : 13);\n\n        label.setAttribute("y", labelY);\n\n        labelLines.forEach((lineText, lineIndex) => {\n\n            const line = makeSVG("tspan", {\n\n                x: labelX,\n\n                dy: lineIndex === 0 ? 0 : 16\n\n            });\n\n            line.textContent = lineText;\n\n            label.appendChild(line);\n\n        });\n\n        const tooltip = makeSVG("title", {});\n\n        tooltip.textContent = (\n            node.label\n            + " — "\n            + node.count\n            + " records"\n        );\n\n        group.append(\n            circle,\n            count,\n            label,\n            tooltip\n        );\n\n        group.addEventListener(\n            "pointerdown",\n            event => startDrag(event, node)\n        );\n\n        group.addEventListener(\n            "keydown",\n            event => {\n\n                if (\n                    event.key === "Enter"\n                    || event.key === " "\n                ) {\n\n                    event.preventDefault();\n\n                    selectNode(node);\n                }\n            }\n        );\n\n        nodesLayer.appendChild(group);\n\n        elements.set(node.id, group);\n\n    });\n\n    updatePositions();\n\n    if (networkData.nodes.length) {\n\n        selectNode(networkData.nodes[0]);\n\n    }\n\n\n\n    if (\n        !window.matchMedia(\n            "(prefers-reduced-motion: reduce)"\n        ).matches\n    ) {\n\n        // Reveal the edges as a group.\n\n        if (edgesLayer.animate) {\n\n            edgesLayer.animate(\n\n                [\n                    {opacity: 0},\n                    {opacity: 1}\n                ],\n\n                {\n                    duration: 400,\n                    easing: "ease-out"\n                }\n\n            );\n\n        }\n\n        // Reveal nodes without changing their coordinates.\n\n        Array.from(nodesLayer.children).forEach(\n            (group, index) => {\n\n                if (!group.animate) return;\n\n                group.animate(\n\n                    [\n                        {opacity: 0},\n                        {opacity: 1}\n                    ],\n\n                    {\n                        duration: 320,\n                        delay: Math.min(index * 30, 180),\n                        easing: "ease-out",\n                        fill: "backwards"\n                    }\n\n                );\n\n            }\n        );\n\n    }\n\n\n}\n\n\n/* ==========================================\n   NODE DRAGGING\n   ========================================== */\n\nfunction svgPoint(event) {\n\n    const point = svg.createSVGPoint();\n\n    point.x = event.clientX;\n    point.y = event.clientY;\n\n    return point.matrixTransform(\n        svg.getScreenCTM().inverse()\n    );\n}\n\n\nfunction startDrag(event, node) {\n    stopZoom();\n\n    if (event.button !== 0) {\n        return;\n    }\n\n    event.preventDefault();\n\n    const point = svgPoint(event);\n\n    const original = positions.get(node.id);\n\n    drag = {\n\n        node,\n\n        startX: point.x,\n        startY: point.y,\n\n        offsetX: original.x - point.x,\n        offsetY: original.y - point.y\n\n    };\n\n    svg.setPointerCapture(event.pointerId);\n}\n\n\nsvg.addEventListener("pointermove", event => {\n\n    if (!drag) {\n        return;\n    }\n\n    const point = svgPoint(event);\n\n    positions.set(drag.node.id, {\n\n        x: point.x + drag.offsetX,\n\n        y: point.y + drag.offsetY\n\n    });\n\n    updatePositions();\n\n});\n\n\nsvg.addEventListener("pointerup", event => {\n\n    if (!drag) {\n        return;\n    }\n\n    selectNode(drag.node);\n\n    drag = null;\n\n    if (svg.hasPointerCapture(event.pointerId)) {\n\n        svg.releasePointerCapture(event.pointerId);\n    }\n\n});\n\n\nsvg.addEventListener("pointercancel", () => {\n\n    drag = null;\n\n});\n\n\n/* ==========================================\n   ZOOM AND RESET\n   ========================================== */\n\nfunction stopZoom() {\n\n    if (zoomFrame) {\n\n        cancelAnimationFrame(zoomFrame);\n\n        zoomFrame = 0;\n\n    }\n\n    scale = currentScale;\n\n}\n\n\nfunction applyZoom(immediate = false) {\n\n    if (zoomFrame) {\n\n        cancelAnimationFrame(zoomFrame);\n\n        zoomFrame = 0;\n\n    }\n\n    const target = scale;\n\n    const initial = currentScale;\n\n    const start = performance.now();\n\n    function setViewport(value) {\n\n        const width = networkWidth / value;\n\n        const height = networkHeight / value;\n\n        svg.setAttribute(\n\n            "viewBox",\n\n            `${(networkWidth - width) / 2} `\n            + `${(networkHeight - height) / 2} `\n            + `${width} ${height}`\n\n        );\n\n        currentScale = value;\n\n    }\n\n    if (\n        immediate\n        || window.matchMedia(\n            "(prefers-reduced-motion: reduce)"\n        ).matches\n    ) {\n\n        setViewport(target);\n\n        return;\n\n    }\n\n    function frame(now) {\n\n        const progress = Math.min(\n            1,\n            Math.max(0, (now - start) / 240)\n        );\n\n        const eased = 1 - Math.pow(1 - progress, 3);\n\n        setViewport(\n            initial + (target - initial) * eased\n        );\n\n        zoomFrame = progress < 1\n            ? requestAnimationFrame(frame)\n            : 0;\n\n    }\n\n    zoomFrame = requestAnimationFrame(frame);\n\n}\n\n\ndocument.getElementById("zoom-in")\n.addEventListener("click", () => {\n\n    scale = Math.min(3, scale * 1.2);\n\n    applyZoom();\n\n});\n\n\ndocument.getElementById("zoom-out")\n.addEventListener("click", () => {\n\n    scale = Math.max(.5, scale / 1.2);\n\n    applyZoom();\n\n});\n\n\ndocument.getElementById("reset-network")\n.addEventListener("click", () => {\n\n    scale = 1;\n\n    initialisePositions();\n\n    updatePositions();\n\n    applyZoom();\n\n});\n\n\n/* ==========================================\n   BIDIRECTIONAL EXPLORATION\n   ========================================== */\n\ndocument.getElementById("detail-explore")\n.addEventListener("click", () => {\n\n    if (!selectedNode) {\n        return;\n    }\n\n    const gene = document.getElementById(\n        "gene-select"\n    );\n\n    const disease = document.getElementById(\n        "disease-select"\n    );\n\n    if (selectedNode.kind === "gene") {\n\n        gene.value = selectedNode.value;\n\n        disease.value = "";\n\n    } else {\n\n        gene.value = "";\n\n        disease.value = selectedNode.value;\n\n    }\n\n    document.getElementById(\n        "network-form"\n    ).submit();\n\n});\n\n\ninitialisePositions();\napplyZoom(true);\nrenderNetwork();\n\n</script>\n\n</body>\n\n</html>\n'
