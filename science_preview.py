
import json

from flask import (
    Blueprint,
    current_app,
    render_template_string,
    request,
    abort
)

from urllib.parse import urlsplit

from db import fetch_rows


science = Blueprint("science", __name__)


# ==========================================
# DATABASE CONNECTION
# ==========================================

def query(sql, params=(), study=False):

    key = (
        "STUDY_PASSWORD"
        if study else "DB_PASSWORD"
    )

    return fetch_rows(
        current_app.config[key],
        sql,
        params,
        study=study
    )


def latest(table, study=False):

    rows = query(
        f"""
        SELECT source_sha256
        FROM {table}
        ORDER BY imported_at DESC,
                 source_sha256 DESC
        LIMIT 1
        """,
        study=study
    )

    return rows[0]["source_sha256"] if rows else None


def safe_link(value):

    if not value:
        return None

    parsed = urlsplit(str(value))

    if parsed.scheme in ("http", "https") and parsed.netloc:
        return value

    return None


def format_value(value):

    if value is None or value == "":
        return "Not available"

    if isinstance(value, list):
        return ", ".join(str(v) for v in value)

    if isinstance(value, str):

        try:
            parsed = json.loads(value)

            if isinstance(parsed, list):
                return ", ".join(str(v) for v in parsed)

        except (ValueError, TypeError):
            pass

    return value


def percent(value):

    if value is None:
        return "Not available"

    return f"{float(value) * 100:.8g}%"


# ==========================================
# SCIENTIFIC EXPLORER ROUTE
# ==========================================

@science.route("/science")
def explorer():

    study_mode = current_app.config.get(
        "STUDY_MODE", False
    )

    genes = query("""
        SELECT gene_symbol
        FROM genes
        ORDER BY gene_symbol
    """)

    symbols = [r["gene_symbol"] for r in genes]

    default_gene = (
        "RECQL4" if study_mode else "BRCA1"
    )

    gene = request.args.get(
        "gene", default_gene
    ).strip().upper()

    if gene not in symbols:
        abort(404)

    hgvs = request.args.get("hgvs", "").strip()

    if hgvs and not study_mode:
        abort(404)


    # ======================================
    # PUBLIC GENE PROFILE
    # ======================================

    profile_rows = query("""
        SELECT *
        FROM genes
        WHERE gene_symbol = %s
    """, (gene,))

    profile = profile_rows[0]


    proteins = query("""
        SELECT
            uniprot_accession,
            protein_name,
            protein_length,
            protein_function,
            ensembl_id,
            source_url
        FROM uniprot_proteins
        WHERE gene_symbol = %s
    """, (gene,))


    counts = query("""
        SELECT COUNT(*) AS total
        FROM clinvar_variants
        WHERE gene_symbol = %s
    """, (gene,))

    public_count = counts[0]["total"]


    # ======================================
    # CLINGEN
    # ======================================

    clingen_hash = latest(
        "clingen_gene_validity"
    )

    clingen = query("""
        SELECT
            disease_name,
            mondo_id,
            inheritance,
            evidence_level,
            expert_panel,
            assertion_date,
            source_url
        FROM clingen_gene_validity
        WHERE gene_symbol = %s
          AND source_sha256 = %s
        ORDER BY disease_name, assertion_date DESC
    """, (gene, clingen_hash))


    # ======================================
    # GENCC
    # ======================================

    gencc_hash = latest(
        "gencc_gene_disease"
    )

    gencc = query("""
        SELECT
            disease_name,
            disease_id,
            omim_ids,
            mondo_ids,
            evidence_level,
            inheritance,
            submitter,
            assertion_date,
            public_report_url
        FROM gencc_gene_disease
        WHERE gene_symbol = %s
          AND source_sha256 = %s
        ORDER BY disease_name, submitter
    """, (gene, gencc_hash))


    # ======================================
    # MONDO AND OMIM
    # ======================================

    mondo_hash = latest(
        "mondo_omim_mappings"
    )

    mondo = query("""
        SELECT
            mondo_id,
            omim_id,
            mapping_predicate,
            already_present_in_gencc,
            requires_review
        FROM mondo_omim_mappings
        WHERE JSON_CONTAINS(
            gene_symbols,
            JSON_QUOTE(%s)
        )
          AND source_sha256 = %s
        ORDER BY mondo_id
    """, (gene, mondo_hash))


    # ======================================
    # PRIVATE STUDY ANNOTATIONS
    # ======================================

    variants = []
    selected = None
    transcripts = []
    frequencies = []
    selected_vep = None
    selected_gnomad = None

    if study_mode:

        vep_hash = latest(
            "study_vep_variants",
            study=True
        )

        gnomad_hash = latest(
            "study_gnomad_variants",
            study=True
        )

        variants = query("""
            SELECT
                study_hgvs,
                gene_symbol,
                clinvar_classification,
                franklin_classification,
                resolution_status,
                molecular_consequence,
                has_genomic_image
            FROM study_web_catalog_cache
            WHERE gene_symbol = %s
            ORDER BY study_hgvs
        """, (gene,), study=True)


        vep_rows = query("""
            SELECT
                study_hgvs,
                validation_status,
                genomic_match,
                matched_protein_change
            FROM study_vep_variants
            WHERE gene_symbol = %s
              AND source_sha256 = %s
        """, (gene, vep_hash), study=True)

        vep_map = {
            r["study_hgvs"]: r
            for r in vep_rows
        }


        preferred = query("""
            SELECT
                study_hgvs,
                hgvsp,
                impact,
                consequence_terms
            FROM study_vep_transcripts
            WHERE gene_symbol = %s
              AND source_sha256 = %s
              AND preferred_annotation = 1
            ORDER BY transcript_number
        """, (gene, vep_hash), study=True)

        preferred_map = {}

        for row in preferred:

            preferred_map.setdefault(
                row["study_hgvs"], []
            ).append(row)


        population = query("""
            SELECT
                study_hgvs,
                query_status,
                variant_id
            FROM study_gnomad_variants
            WHERE gene_symbol = %s
              AND source_sha256 = %s
        """, (gene, gnomad_hash), study=True)

        population_map = {
            r["study_hgvs"]: r
            for r in population
        }


        for row in variants:

            key = row["study_hgvs"]

            row["vep"] = vep_map.get(key, {})

            row["preferred"] = preferred_map.get(
                key, []
            )

            row["gnomad"] = population_map.get(
                key, {}
            )


        # ==================================
        # SELECTED VARIANT
        # ==================================

        if hgvs:

            selected = next(
                (
                    r for r in variants
                    if r["study_hgvs"] == hgvs
                ),
                None
            )

            if selected is None:
                abort(404)

            selected_vep = selected["vep"]

            selected_gnomad = selected["gnomad"]


            transcripts = query("""
                SELECT
                    transcript_id,
                    protein_id,
                    gene_symbol,
                    hgvsc,
                    hgvsp,
                    amino_acids,
                    codons,
                    protein_start,
                    protein_end,
                    consequence_terms,
                    impact,
                    sift_prediction,
                    sift_score,
                    polyphen_prediction,
                    polyphen_score,
                    mane_select,
                    mane_plus_clinical,
                    exact_study_transcript,
                    preferred_annotation
                FROM study_vep_transcripts
                WHERE study_hgvs = %s
                  AND source_sha256 = %s
                ORDER BY preferred_annotation DESC,
                         exact_study_transcript DESC,
                         transcript_number
            """, (hgvs, vep_hash), study=True)


            frequencies = query("""
                SELECT
                    dataset,
                    dataset_id,
                    allele_count,
                    allele_number,
                    allele_frequency,
                    homozygote_count,
                    frequency_status,
                    gnomad_url
                FROM study_gnomad_frequencies
                WHERE study_hgvs = %s
                  AND source_sha256 = %s
                ORDER BY dataset
            """, (hgvs, gnomad_hash), study=True)


    return render_template_string(

        TEMPLATE,

        study_mode=study_mode,
        genes=symbols,
        gene=gene,
        profile=profile,
        proteins=proteins,
        public_count=public_count,
        clingen=clingen,
        gencc=gencc,
        mondo=mondo,
        variants=variants,
        selected=selected,
        selected_vep=selected_vep,
        selected_gnomad=selected_gnomad,
        transcripts=transcripts,
        frequencies=frequencies,
        display=format_value,
        percent=percent,
        safe_link=safe_link

    )


# ==========================================
# HTML AND CSS
# ==========================================

TEMPLATE = '\n<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="UTF-8">\n<meta name="viewport"\n      content="width=device-width, initial-scale=1">\n\n<title>{{ gene }} | Hereditary Cancer Explorer</title>\n\n<style>\n\n:root {\n    --navy: #103747;\n    --teal: #087f83;\n    --background: #f2f6fa;\n    --border: #dce5eb;\n    --text: #203746;\n    --muted: #647987;\n}\n\n* { box-sizing: border-box; }\n\nhtml { scroll-behavior: smooth; }\n\nbody {\n    margin: 0;\n    background: var(--background);\n    color: var(--text);\n    font-family: Arial, sans-serif;\n    line-height: 1.6;\n}\n\nheader {\n    background: var(--navy);\n    color: white;\n    padding: 25px 5%;\n}\n\nheader h1 {\n    margin: 0;\n    font-size: 26px;\n}\n\nheader p {\n    color: #b9d8df;\n    margin: 4px 0;\n}\n\nheader a { color: #9ce5dd; }\n\nmain {\n    max-width: 1500px;\n    padding: 28px;\n    margin: auto;\n}\n\na {\n    color: var(--teal);\n    text-decoration: none;\n}\n\na:hover { text-decoration: underline; }\n\n.panel {\n    background: white;\n    border: 1px solid var(--border);\n    border-radius: 15px;\n    padding: 24px;\n    margin-bottom: 22px;\n    box-shadow: 0 5px 18px #10374708;\n    animation: appear .3s ease;\n}\n\n@keyframes appear {\n    from { opacity: 0; transform: translateY(6px); }\n    to { opacity: 1; transform: translateY(0); }\n}\n\nh2, h3 { color: var(--navy); }\n\nh2 { margin-top: 0; }\n\n.metrics {\n    display: grid;\n    grid-template-columns:\n        repeat(auto-fit, minmax(165px, 1fr));\n    gap: 15px;\n    margin: 20px 0;\n}\n\n.metric {\n    background: white;\n    border: 1px solid var(--border);\n    border-radius: 12px;\n    padding: 18px;\n}\n\n.metric strong {\n    display: block;\n    font-size: 30px;\n    color: var(--teal);\n}\n\n.muted {\n    color: var(--muted);\n    font-size: 13px;\n}\n\nselect, button {\n    border-radius: 8px;\n    padding: 11px 16px;\n    font-size: 15px;\n    border: 1px solid var(--border);\n}\n\nbutton {\n    background: var(--teal);\n    color: white;\n    cursor: pointer;\n}\n\nnav {\n    display: flex;\n    flex-wrap: wrap;\n    gap: 10px;\n    margin: 20px 0;\n}\n\nnav a {\n    padding: 9px 14px;\n    background: white;\n    border: 1px solid var(--border);\n    border-radius: 8px;\n}\n\n.table-wrap { overflow-x: auto; }\n\ntable {\n    border-collapse: collapse;\n    width: 100%;\n    font-size: 13px;\n}\n\nth {\n    background: #edf5f6;\n    text-align: left;\n    color: var(--navy);\n}\n\nth, td {\n    padding: 12px;\n    border-bottom: 1px solid var(--border);\n    vertical-align: top;\n    overflow-wrap: anywhere;\n}\n\ntr:hover td { background: #f6fbfc; }\n\ndetails {\n    margin: 12px 0;\n    padding: 15px;\n    border: 1px solid var(--border);\n    border-radius: 9px;\n}\n\nsummary {\n    cursor: pointer;\n    color: var(--teal);\n    font-weight: bold;\n}\n\n.tag {\n    display: inline-block;\n    padding: 3px 9px;\n    border-radius: 15px;\n    background: #e3f3f2;\n    color: #086a6d;\n    font-size: 12px;\n}\n\n.HIGH {\n    color: #ad273c;\n    background: #fce8ed;\n}\n\n.MODERATE {\n    color: #8b620e;\n    background: #fff2d6;\n}\n\n.notice {\n    background: #fff6e4;\n    border-left: 4px solid #d9a441;\n    padding: 14px;\n    margin: 15px 0;\n}\n\nfooter {\n    padding: 25px;\n    text-align: center;\n    color: var(--muted);\n}\n\n@media(max-width: 600px) {\n    main { padding: 12px; }\n    .panel { padding: 15px; }\n}\n\n</style>\n</head>\n\n<body>\n\n<header>\n\n    <h1>Hereditary Cancer Explorer</h1>\n\n    <p>Scientific Explorer |\n       Genomic and Clinical Research</p>\n\n    <a href="/">Original homepage</a>\n    | <a href="/cancer">Cancer Explorer</a>\n\n    {% if study_mode %}\n        · Private study mode\n    {% else %}\n        · Public reference mode\n    {% endif %}\n\n\n{% if study_mode %}\n    | <a href="/literature">Literature Explorer</a>\n{% endif %}\n\n\n{% if config.get("STUDY_MODE", False) %}\n    &nbsp; | &nbsp;\n    <a href="/classification">Classification Comparison</a>\n{% endif %}\n\n</header>\n\n<main class="hce-gene-profile">\n\n<section class="panel">\n\n    <form method="get"\n          action="{{ url_for(\'science.explorer\') }}">\n\n        <label for="gene">Explore gene:</label>\n\n        <select name="gene" id="gene">\n\n            {% for symbol in genes %}\n\n            <option value="{{ symbol }}"\n                {% if symbol == gene %}selected{% endif %}>\n                {{ symbol }}\n            </option>\n\n            {% endfor %}\n\n        </select>\n\n        <button type="submit">Explore</button>\n\n    </form>\n\n    \n<div class="science-identity">\n\n    <span class="science-icon science-icon-large"\n          data-icon="dna" aria-hidden="true"></span>\n\n    <div>\n        <div class="science-eyebrow">\n            GENOMIC REFERENCE\n        </div>\n\n        <h1>{{ gene }}</h1>\n\n        <p>{{ display(profile.official_gene_name) }}</p>\n    </div>\n\n</div>\n\n<div class="science-reference-grid">\n\n    <div class="science-reference-item">\n        <small>Chromosome</small>\n        <strong>{{ display(profile.chromosome) }}</strong>\n    </div>\n\n    <div class="science-reference-item">\n        <small>HGNC identifier</small>\n        <strong>{{ display(profile.hgnc_id) }}</strong>\n    </div>\n\n</div>\n\n<div class="science-actions">\n\n    {% if safe_link(profile.hgnc_url) %}\n\n    <a class="science-action"\n       href="{{ safe_link(profile.hgnc_url) }}"\n       target="_blank" rel="noopener noreferrer">\n        HGNC reference profile &#8599;\n    </a>\n\n    {% endif %}\n\n    <a class="science-action science-primary"\n       href="{{ url_for(\'search\', gene=gene) }}">\n        Explore detailed gene results &#8250;\n    </a>\n\n</div>\n\n</section>\n\n\n<div class="metrics">\n\n    <div class="metric">\n        <span class="science-icon" data-icon="database" aria-hidden="true"></span>\n<strong>{{ "{:,}".format(public_count) }}</strong>\n        ClinVar records\n    </div>\n\n    <div class="metric">\n        <span class="science-icon" data-icon="layers" aria-hidden="true"></span>\n<strong>{{ proteins | length }}</strong>\n        UniProt proteins\n    </div>\n\n    <div class="metric">\n        <span class="science-icon" data-icon="shield" aria-hidden="true"></span>\n<strong>{{ clingen | length }}</strong>\n        ClinGen curations\n    </div>\n\n    <div class="metric">\n        <span class="science-icon" data-icon="network" aria-hidden="true"></span>\n<strong>{{ gencc | length }}</strong>\n        GenCC submissions\n    </div>\n\n    <div class="metric">\n        <span class="science-icon" data-icon="mapping" aria-hidden="true"></span>\n<strong>{{ mondo | length }}</strong>\n        OMIM mappings\n    </div>\n\n    {% if study_mode %}\n\n    <div class="metric">\n        <span class="science-icon" data-icon="research" aria-hidden="true"></span>\n<strong>{{ variants | length }}</strong>\n        Study references\n    </div>\n\n    {% endif %}\n\n</div>\n\n\n\n<section class="science-explorers">\n\n    <div class="science-eyebrow">\n        INTEGRATED RESEARCH PLATFORM\n    </div>\n\n    <h2>Explore scientific references</h2>\n\n    {% set root = request.script_root %}\n\n    {% set modules = [\n        ("Genome Explorer", "/genome",\n         "Transcripts and exons", "dna"),\n\n        ("Protein Explorer", "/protein",\n         "Functional domains and features", "layers"),\n\n        ("Coordinate Mapper", "/coordinates",\n         "Validated reference mappings", "mapping"),\n\n        ("Molecular 3D", "/molecular",\n         "AlphaFold structures", "cube"),\n\n        ("Cancer & Disease", "/diseases",\n         "Gene-disease associations", "network"),\n\n        ("ClinVar Explorer", "/search",\n         "Public variant evidence", "database")\n    ] %}\n\n    <div class="science-explorer-grid">\n\n    {% for title, path, description, icon in modules %}\n\n        <a class="science-explorer-card card"\n           href="{{ root }}{{ path }}?gene={{ gene | urlencode }}{% if path == \'/search\' %}&amp;public=1{% endif %}">\n\n            <span class="science-icon"\n                  data-icon="{{ icon }}"\n                  aria-hidden="true"></span>\n\n            <div class="science-card-text">\n\n                <strong>{{ title }}</strong>\n\n                <small>{{ description }}</small>\n\n            </div>\n\n            <span class="science-arrow"\n                  aria-hidden="true">&#8250;</span>\n\n        </a>\n\n    {% endfor %}\n\n    </div>\n\n</section>\n\n\n<nav>\n\n    {% if study_mode %}\n        <a href="#variants">Study Variants</a>\n    {% endif %}\n\n    <a href="#proteins">Proteins</a>\n    <a href="#clingen">ClinGen</a>\n    <a href="#gencc">GenCC</a>\n    <a href="#mondo">OMIM & MONDO</a>\n\n</nav>\n\n\n{% if study_mode %}\n\n<section class="panel" id="variants">\n\n<h2>Study Variant Explorer</h2>\n\n{% if variants %}\n\n<div class="table-wrap">\n\n<table>\n\n<thead>\n<tr>\n    <th>HGVS</th>\n    <th>Protein change</th>\n    <th>VEP impact</th>\n    <th>ClinVar</th>\n    <th>Franklin</th>\n    <th>gnomAD</th>\n</tr>\n</thead>\n\n<tbody>\n\n{% for v in variants %}\n\n<tr>\n\n<td>\n    <a href="{{ url_for(\n        \'science.explorer\',\n        gene=gene,\n        hgvs=v.study_hgvs\n    ) }}#selected-variant">\n\n        {{ v.study_hgvs }}\n\n    </a>\n</td>\n\n<td>\n\n    {% for p in v.preferred %}\n        {{ display(p.hgvsp) }}\n        {% if not loop.last %}<br>{% endif %}\n    {% else %}\n        Not available\n    {% endfor %}\n\n</td>\n\n<td>\n\n    {% for p in v.preferred %}\n        <span class="tag {{ p.impact }}">\n            {{ display(p.impact) }}\n        </span>\n    {% else %}\n        Not available\n    {% endfor %}\n\n</td>\n\n<td>{{ display(v.clinvar_classification) }}</td>\n\n<td>{{ display(v.franklin_classification) }}</td>\n\n<td>{{ display(v.gnomad.get(\'query_status\')) }}</td>\n\n</tr>\n\n{% endfor %}\n\n</tbody>\n\n</table>\n\n</div>\n\n{% else %}\n\n<p>No study HGVS references assigned to this gene.</p>\n\n<p class="muted">\nPublic scientific evidence remains available below.\nThis does not imply absence of variants in the study.\n</p>\n\n{% endif %}\n\n</section>\n\n\n{% if selected %}\n\n<section class="panel" id="selected-variant">\n\n<h2>Variant molecular profile</h2>\n\n<h3>{{ selected.study_hgvs }}</h3>\n\n<p>\n    Original resolution:\n    {{ display(selected.resolution_status) }}\n</p>\n\n<p>\n    VEP validation:\n    {{ display(selected_vep.get(\'validation_status\')) }}\n</p>\n\n<a href="/variant?hgvs={{ selected.study_hgvs | urlencode }}">\n    Open full clinical and genomic variant profile\n</a>\n\n\n<h3>Preferred transcript annotations</h3>\n\n{% for t in transcripts\n   if t.preferred_annotation %}\n\n<div class="panel">\n\n    <h3>{{ display(t.hgvsp) }}</h3>\n\n    <span class="tag {{ t.impact }}">\n        {{ display(t.impact) }}\n    </span>\n\n    <p>Transcript: {{ display(t.transcript_id) }}</p>\n\n    <p>Amino acids: {{ display(t.amino_acids) }}</p>\n\n    <p>Codons: {{ display(t.codons) }}</p>\n\n    <p>Protein position: {{ display(t.protein_start) }}</p>\n\n    <p>\n        Consequence:\n        {{ display(t.consequence_terms) }}\n    </p>\n\n    <p>\n        SIFT: {{ display(t.sift_prediction) }}\n        | Score: {{ display(t.sift_score) }}\n    </p>\n\n    <p>\n        PolyPhen: {{ display(t.polyphen_prediction) }}\n        | Score: {{ display(t.polyphen_score) }}\n    </p>\n\n</div>\n\n{% else %}\n\n<p>No validated preferred transcript available.</p>\n\n{% endfor %}\n\n\n<details>\n\n<summary>\n    Explore all {{ transcripts | length }}\n    transcript annotations\n</summary>\n\n<div class="table-wrap">\n\n<table>\n\n<thead>\n<tr>\n    <th>Gene</th>\n    <th>Transcript</th>\n    <th>HGVSc</th>\n    <th>HGVSp</th>\n    <th>Consequence</th>\n    <th>Impact</th>\n</tr>\n</thead>\n\n<tbody>\n\n{% for t in transcripts %}\n\n<tr>\n    <td>{{ display(t.gene_symbol) }}</td>\n    <td>{{ display(t.transcript_id) }}</td>\n    <td>{{ display(t.hgvsc) }}</td>\n    <td>{{ display(t.hgvsp) }}</td>\n    <td>{{ display(t.consequence_terms) }}</td>\n    <td>{{ display(t.impact) }}</td>\n</tr>\n\n{% endfor %}\n\n</tbody>\n\n</table>\n\n</div>\n\n</details>\n\n\n<h3>Population Frequency Explorer</h3>\n\n<p>\n    gnomAD v4 · GRCh38\n    | {{ display(selected_gnomad.get(\'query_status\')) }}\n</p>\n\n<p class="muted">\nExact dataset release not independently confirmed.\n</p>\n\n{% if frequencies %}\n\n<div class="table-wrap">\n\n<table>\n\n<thead>\n<tr>\n    <th>Dataset</th>\n    <th>AC</th>\n    <th>AN</th>\n    <th>AF</th>\n    <th>Frequency (%)</th>\n    <th>Homozygotes</th>\n    <th>Status</th>\n</tr>\n</thead>\n\n<tbody>\n\n{% for f in frequencies %}\n\n<tr>\n\n<td>{{ f.dataset }}</td>\n<td>{{ display(f.allele_count) }}</td>\n<td>{{ display(f.allele_number) }}</td>\n<td>{{ display(f.allele_frequency) }}</td>\n<td>{{ percent(f.allele_frequency) }}</td>\n<td>{{ display(f.homozygote_count) }}</td>\n<td>{{ f.frequency_status }}</td>\n\n</tr>\n\n{% endfor %}\n\n</tbody>\n\n</table>\n\n</div>\n\n{% if safe_link(frequencies[0].gnomad_url) %}\n\n<p>\n<a href="{{ safe_link(frequencies[0].gnomad_url) }}"\n   target="_blank" rel="noopener noreferrer">\n    View external gnomAD record\n</a>\n</p>\n\n{% endif %}\n\n{% else %}\n\n<p>No population frequency records available.</p>\n\n{% endif %}\n\n<div class="notice">\n    Missing frequency data does not mean zero frequency.\n    Molecular predictions do not establish clinical\n    pathogenicity.\n</div>\n\n</section>\n\n{% endif %}\n\n{% endif %}\n\n\n<section class="panel" id="proteins">\n\n<h2>UniProt protein information</h2>\n\n{% for p in proteins %}\n\n<details>\n\n<summary>\n    {{ p.uniprot_accession }} —\n    {{ p.protein_name }}\n</summary>\n\n<p>Protein length: {{ display(p.protein_length) }} aa</p>\n\n<p>Ensembl ID: {{ display(p.ensembl_id) }}</p>\n\n<p>{{ display(p.protein_function) }}</p>\n\n{% if safe_link(p.source_url) %}\n\n<a href="{{ safe_link(p.source_url) }}"\n   target="_blank" rel="noopener noreferrer">\n    Open UniProt\n</a>\n\n{% endif %}\n\n</details>\n\n{% else %}\n\n<p>No protein records available.</p>\n\n{% endfor %}\n\n</section>\n\n\n<section class="panel" id="clingen">\n\n<h2>ClinGen — Gene Disease Validity</h2>\n\n<div class="table-wrap">\n\n<table>\n\n<thead>\n<tr>\n    <th>Disease</th>\n    <th>Evidence</th>\n    <th>Inheritance</th>\n    <th>Expert panel</th>\n    <th>Assertion date</th>\n</tr>\n</thead>\n\n<tbody>\n\n{% for c in clingen %}\n\n<tr>\n\n<td>\n\n{% if safe_link(c.source_url) %}\n\n<a href="{{ safe_link(c.source_url) }}"\n   target="_blank" rel="noopener noreferrer">\n    {{ c.disease_name }}\n</a>\n\n{% else %}\n    {{ c.disease_name }}\n{% endif %}\n\n</td>\n\n<td><span class="tag">{{ c.evidence_level }}</span></td>\n<td>{{ display(c.inheritance) }}</td>\n<td>{{ display(c.expert_panel) }}</td>\n<td>{{ display(c.assertion_date) }}</td>\n\n</tr>\n\n{% else %}\n\n<tr><td colspan="5">No ClinGen records available.</td></tr>\n\n{% endfor %}\n\n</tbody>\n\n</table>\n\n</div>\n\n</section>\n\n\n<section class="panel" id="gencc">\n\n<h2>GenCC — Gene Disease Associations</h2>\n\n<details open>\n\n<summary>\n    {{ gencc | length }} scientific submissions\n</summary>\n\n<div class="table-wrap">\n\n<table>\n\n<thead>\n\n<tr>\n    <th>Disease</th>\n    <th>Evidence</th>\n    <th>Inheritance</th>\n    <th>Submitter</th>\n    <th>Assertion date</th>\n    <th>OMIM</th>\n</tr>\n\n</thead>\n\n<tbody>\n\n{% for g in gencc %}\n\n<tr>\n\n<td>\n\n{% if safe_link(g.public_report_url) %}\n\n<a href="{{ safe_link(g.public_report_url) }}"\n   target="_blank" rel="noopener noreferrer">\n    {{ g.disease_name }}\n</a>\n\n{% else %}\n    {{ g.disease_name }}\n{% endif %}\n\n</td>\n\n<td>{{ display(g.evidence_level) }}</td>\n<td>{{ display(g.inheritance) }}</td>\n<td>{{ display(g.submitter) }}</td>\n<td>{{ display(g.assertion_date) }}</td>\n<td>{{ display(g.omim_ids) }}</td>\n\n</tr>\n\n{% else %}\n\n<tr><td colspan="6">No GenCC submissions available.</td></tr>\n\n{% endfor %}\n\n</tbody>\n\n</table>\n\n</div>\n\n</details>\n\n<p class="muted">\nGenCC submissions may reproduce ClinGen assessments.\nThey should not automatically be counted as independent\nclinical evidence.\n</p>\n\n</section>\n\n\n<section class="panel" id="mondo">\n\n<h2>OMIM & MONDO — Disease References</h2>\n\n<div class="table-wrap">\n\n<table>\n\n<thead>\n<tr>\n    <th>MONDO identifier</th>\n    <th>OMIM identifier</th>\n    <th>Mapping</th>\n    <th>Review status</th>\n</tr>\n</thead>\n\n<tbody>\n\n{% for m in mondo %}\n\n<tr>\n\n<td>\n\n<a href="https://monarchinitiative.org/disease/{{ m.mondo_id }}"\n   target="_blank" rel="noopener noreferrer">\n    {{ m.mondo_id }}\n</a>\n\n</td>\n\n<td>\n\n<a href="https://omim.org/entry/{{ m.omim_id.split(\':\')[-1] }}"\n   target="_blank" rel="noopener noreferrer">\n    {{ m.omim_id }}\n</a>\n\n</td>\n\n<td>{{ m.mapping_predicate }}</td>\n\n<td>\n\n{% if m.requires_review %}\n    Review required\n{% else %}\n    Exact ontology mapping\n{% endif %}\n\n</td>\n\n</tr>\n\n{% else %}\n\n<tr><td colspan="4">No exact OMIM mappings available.</td></tr>\n\n{% endfor %}\n\n</tbody>\n\n</table>\n\n</div>\n\n</section>\n\n\n<footer>\nHereditary Cancer Explorer · Research and education\n· Not a clinical diagnostic tool\n</footer>\n\n</main>\n</body>\n</html>\n'
