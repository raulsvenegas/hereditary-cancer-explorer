
import json
import re

from collections import Counter

from flask import (
    Blueprint,
    current_app,
    request,
    render_template_string,
    abort
)

from science_preview import query


classification = Blueprint(
    "classification", __name__
)


# ==========================================
# CLASSIFICATION NORMALIZATION
# ==========================================

MISSING = "Not available"

COLORS = {
    "Pathogenic": "#ad4659",
    "Likely pathogenic": "#d48772",
    "Pathogenic / Likely pathogenic": "#b86b70",
    "Uncertain significance": "#d5aa45",
    "Likely benign": "#70a997",
    "Benign": "#328b76",
    "Conflicting classifications": "#9b79b5",
    "Not available": "#aab6bd"
}


def normalize_classification(value):

    if value is None:
        return MISSING

    text = str(value).strip().lower()

    text = text.replace("_", " ")

    text = re.sub(r"\s+", " ", text)

    if text in {
        "", "none", "null",
        "not available", "not reported"
    }:
        return MISSING

    parts = [

        item.strip()

        for item in re.split(r"[;|]", text)

        if item.strip()

    ]

    normalized = []

    for part in parts:

        part = re.sub(r"\s*/\s*", "/", part)

        mapping = {

            "pathogenic": "Pathogenic",

            "likely pathogenic":
                "Likely pathogenic",

            "pathogenic/likely pathogenic":
                "Pathogenic / Likely pathogenic",

            "uncertain significance":
                "Uncertain significance",

            "vus": "Uncertain significance",

            "likely benign": "Likely benign",

            "benign": "Benign",

            "conflicting classifications of pathogenicity":
                "Conflicting classifications",

            "association": "Association",

            "risk factor": "Risk factor"

        }

        normalized.append(
            mapping.get(part, part.capitalize())
        )

    return " + ".join(
        dict.fromkeys(normalized)
    )


def classification_group(value):

    if value.startswith(
        "Conflicting classifications"
    ):
        return "Conflicting classifications"

    return value


def classification_color(value):

    return COLORS.get(

        classification_group(value),

        "#8399a5"

    )


def parse_payload(value):

    if isinstance(value, dict):
        return value

    if isinstance(value, (str, bytes)):

        try:
            result = json.loads(value)

            if isinstance(result, dict):
                return result

        except (ValueError, TypeError):
            pass

    return {}


def format_category(value):

    if not value:
        return "Not reported"

    return str(value).replace(
        "_", " "
    ).capitalize()


def make_distribution(values):

    counts = Counter(values)

    maximum = max(
        counts.values(), default=1
    )

    return [

        {
            "label": label,
            "count": count,
            "width": count / maximum * 100,
            "color": classification_color(label)
        }

        for label, count in counts.most_common()

    ]


# ==========================================
# CLASSIFICATION EXPLORER
# ==========================================

@classification.route("/classification")
def explorer():

    if not current_app.config.get(
        "STUDY_MODE", False
    ):
        abort(404)


    # ======================================
    # LOAD STUDY CLASSIFICATIONS
    # ======================================

    variants = query("""
        SELECT
            study_hgvs,
            gene_symbol,
            clinvar_classification,
            franklin_classification,
            resolution_status,
            clinvar_id,
            molecular_consequence,
            genome_assembly,
            chromosome,
            genomic_position,
            reference_allele,
            alternative_allele
        FROM study_web_catalog_cache
        ORDER BY gene_symbol, study_hgvs
    """, study=True)


    # ======================================
    # LOAD DOCUMENTED DISCREPANCIES
    # ======================================

    snapshots = query("""
        SELECT snapshot_sha256
        FROM study_extended_snapshots
        ORDER BY imported_at DESC,
                 snapshot_sha256 DESC
        LIMIT 1
    """, study=True)

    issues = []

    if snapshots:

        snapshot_hash = snapshots[0][
            "snapshot_sha256"
        ]

        issue_rows = query("""
            SELECT
                record_number,
                gene_symbol,
                variant_id,
                association_id,
                payload
            FROM study_extended_records
            WHERE snapshot_sha256 = %s
              AND section_name =
                  'discrepancies_and_gaps'
            ORDER BY record_number
        """, (snapshot_hash,), study=True)

        for row in issue_rows:

            data = parse_payload(
                row["payload"]
            )

            category = data.get(
                "category"
            ) or "unknown"

            issues.append({

                "gene": (
                    row["gene_symbol"]
                    or data.get("gene_symbol")
                ),

                "variant_id": (
                    row["variant_id"]
                    or data.get("variant_id")
                ),

                "category": category,

                "category_label":
                    format_category(category),

                "issue_id": data.get(
                    "issue_id"
                ),

                "status": format_category(
                    data.get("status")
                ),

                "source": data.get(
                    "source"
                ),

                "clinvar_id": data.get(
                    "clinvar_variation_id"
                ),

                "original_detail": data.get(
                    "detail_es"
                ),

                "payload": data

            })


    # ======================================
    # NORMALIZE CLASSIFICATION LABELS
    # ======================================

    for variant in variants:

        cv = normalize_classification(

            variant["clinvar_classification"]

        )

        fr = normalize_classification(

            variant["franklin_classification"]

        )

        variant["cv"] = cv

        variant["fr"] = fr

        variant["cv_color"] = (
            classification_color(cv)
        )

        variant["fr_color"] = (
            classification_color(fr)
        )

        cv_available = cv != MISSING

        fr_available = fr != MISSING

        if cv_available and fr_available:

            coverage = "Both sources available"

        elif cv_available:

            coverage = "ClinVar only"

        elif fr_available:

            coverage = "Franklin only"

        else:

            coverage = "Neither source available"

        variant["coverage"] = coverage


    # ======================================
    # GLOBAL STATISTICS
    # ======================================

    coverage_counts = Counter(

        row["coverage"]

        for row in variants

    )

    cv_count = sum(

        row["cv"] != MISSING

        for row in variants

    )

    fr_count = sum(

        row["fr"] != MISSING

        for row in variants

    )

    both_count = coverage_counts.get(

        "Both sources available", 0

    )

    cv_conflicts = sum(

        row["cv"].startswith(
            "Conflicting classifications"
        )

        for row in variants

    )

    issue_counts = Counter(

        row["category"]

        for row in issues

    )

    classification_issues = [

        row for row in issues

        if row["category"]
        == "classification_discrepancy"

    ]

    unique_issue_alleles = len({

        row["variant_id"]

        for row in classification_issues

        if row["variant_id"]

    })


    # ======================================
    # SEARCH FILTERS
    # ======================================

    genes = sorted({

        row["gene_symbol"]

        for row in variants

        if row["gene_symbol"]

    })

    categories = sorted(issue_counts)

    labels = sorted({

        classification_group(row[key])

        for row in variants

        for key in ["cv", "fr"]

        if row[key] != MISSING

    })

    gene = request.args.get(
        "gene", ""
    ).strip().upper()[:50]

    selected_class = request.args.get(
        "class", ""
    ).strip()[:150]

    coverage = request.args.get(
        "coverage", ""
    ).strip()[:100]

    selected_issue = request.args.get(
        "issue", ""
    ).strip()[:100]

    search = request.args.get(
        "q", ""
    ).strip()[:200]


    filtered = []

    for row in variants:

        if gene and row["gene_symbol"] != gene:
            continue

        if selected_class:

            if selected_class not in {

                classification_group(row["cv"]),

                classification_group(row["fr"])

            }:
                continue

        if coverage and row["coverage"] != coverage:
            continue

        searchable = " ".join(

            str(row.get(field) or "")

            for field in [

                "study_hgvs",
                "gene_symbol",
                "clinvar_id",
                "cv",
                "fr",
                "resolution_status"

            ]

        ).casefold()

        if search.casefold() not in searchable:
            continue

        filtered.append(row)


    filtered_issues = [

        row for row in issues

        if (
            not gene
            or row["gene"] == gene
        )

        and (
            not selected_issue
            or row["category"] == selected_issue
        )

    ]


    # ======================================
    # SOURCE DISTRIBUTIONS
    # ======================================

    cv_distribution = make_distribution([

        classification_group(row["cv"])

        for row in filtered

        if row["cv"] != MISSING

    ])

    fr_distribution = make_distribution([

        classification_group(row["fr"])

        for row in filtered

        if row["fr"] != MISSING

    ])


    # ======================================
    # RENDER PAGE
    # ======================================

    return render_template_string(

        TEMPLATE,

        variants=filtered,

        genes=genes,

        categories=categories,

        labels=labels,

        gene=gene,

        selected_class=selected_class,

        selected_coverage=coverage,

        selected_issue=selected_issue,

        search=search,

        total=len(variants),

        cv_count=cv_count,

        fr_count=fr_count,

        both_count=both_count,

        missing_count=coverage_counts.get(
            "Neither source available", 0
        ),

        coverage_counts=coverage_counts,

        cv_conflicts=cv_conflicts,

        cv_distribution=cv_distribution,

        fr_distribution=fr_distribution,

        total_issues=len(issues),

        classification_issue_count=len(
            classification_issues
        ),

        unique_issue_alleles=unique_issue_alleles,

        issue_counts=issue_counts,

        issues=filtered_issues,

        format_category=format_category

    )


# ==========================================
# HTML TEMPLATE
# ==========================================

TEMPLATE = """
<!DOCTYPE html>
<html lang="en">

<head>

<meta charset="UTF-8">

<meta name="viewport"
      content="width=device-width, initial-scale=1">

<title>
Classification Comparison | Hereditary Cancer Explorer
</title>

<style>

:root {
    --navy: #103747;
    --teal: #087f83;
    --background: #f2f6fa;
    --border: #dce5eb;
    --text: #203746;
    --muted: #647987;
}

* { box-sizing: border-box; }

body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: var(--background);
    color: var(--text);
    line-height: 1.6;
}

header {
    background: var(--navy);
    color: white;
    padding: 28px 5%;
}

header h1 { margin: 0; }

header p { color: #b6d8df; }

header a { color: #9ce5dd; }

a {
    color: var(--teal);
    text-decoration: none;
}

a:hover { text-decoration: underline; }

main {
    max-width: 1450px;
    margin: auto;
    padding: 25px;
}

h2, h3 { color: var(--navy); }

h2 { margin-top: 0; }

.panel {
    background: white;
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 23px;
    margin-bottom: 20px;
    box-shadow: 0 4px 18px #10374708;
}

.metrics {
    display: grid;
    grid-template-columns:
        repeat(auto-fit, minmax(160px, 1fr));
    gap: 14px;
    margin-bottom: 20px;
}

.metric {
    padding: 18px;
    background: white;
    border: 1px solid var(--border);
    border-radius: 12px;
}

.metric strong {
    color: var(--teal);
    font-size: 30px;
    display: block;
}

.muted {
    font-size: 13px;
    color: var(--muted);
}

.notice {
    border-left: 4px solid #d4a64a;
    background: #fff6e4;
    padding: 15px;
    margin: 12px 0;
}

.columns {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 20px;
}

.filters {
    display: grid;
    grid-template-columns:
        repeat(auto-fit, minmax(190px, 1fr));
    gap: 12px;
    align-items: end;
}

label {
    color: var(--muted);
    font-size: 13px;
    display: block;
}

input, select, button {
    width: 100%;
    padding: 12px;
    border: 1px solid var(--border);
    border-radius: 8px;
    font-size: 14px;
}

button {
    background: var(--teal);
    color: white;
    cursor: pointer;
}

.bar-track {
    background: #edf2f5;
    height: 12px;
    border-radius: 8px;
    overflow: hidden;
    margin: 6px 0 16px;
}

.bar {
    height: 100%;
    border-radius: 8px;
    animation: grow .6s ease-out;
}

@keyframes grow {
    from { transform: scaleX(0); }
    to { transform: scaleX(1); }
}

.bar { transform-origin: left; }

.bar-label {
    display: flex;
    justify-content: space-between;
    gap: 10px;
    font-size: 14px;
}

.table-wrap {
    overflow-x: auto;
}

table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
}

th {
    background: #e7f2f4;
    color: var(--navy);
    text-align: left;
}

td, th {
    padding: 12px;
    border-bottom: 1px solid var(--border);
    vertical-align: top;
}

tr:hover td { background: #f8fafb; }

.label {
    display: inline-block;
    border-left: 4px solid;
    background: #f0f3f5;
    padding: 6px 10px;
    border-radius: 5px;
}

details {
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px;
    margin-top: 7px;
}

summary {
    cursor: pointer;
    color: var(--teal);
}

pre {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    font-size: 12px;
}

footer {
    color: var(--muted);
    text-align: center;
    padding: 25px;
}

@media(max-width: 800px) {
    .columns {
        grid-template-columns: 1fr;
    }

    main { padding: 12px; }
}

@media(prefers-reduced-motion: reduce) {
    * { animation: none !important; }
}

</style>

</head>

<body>

<header>

<h1>Hereditary Cancer Explorer</h1>

<p>
Classification Comparison |
Clinical interpretation and evidence discrepancies
</p>

<a href="/">Home</a> &nbsp; | &nbsp;
<a href="/science">Scientific Explorer</a>
&nbsp; | &nbsp;
<a href="/cancer">Cancer Explorer</a>
&nbsp; | &nbsp;
<a href="/literature">Literature Explorer</a>
&nbsp; | &nbsp;
Private research mode

</header>

<main>

<div class="metrics">

<div class="metric">
    <strong>{{ total }}</strong>
    Study HGVS references
</div>

<div class="metric">
    <strong>{{ cv_count }}</strong>
    ClinVar classifications
</div>

<div class="metric">
    <strong>{{ fr_count }}</strong>
    Franklin classifications
</div>

<div class="metric">
    <strong>{{ both_count }}</strong>
    Both sources available
</div>

<div class="metric">
    <strong>{{ missing_count }}</strong>
    Neither source available
</div>

</div>


<section class="panel">

<h2>Cross-source classification coverage</h2>

{% for label, count in coverage_counts.items() %}

<div class="bar-label">

<span>{{ label }}</span>

<strong>{{ count }}</strong>

</div>

<div class="bar-track">

<div class="bar"
     style="width: {{ count / (total or 1) * 100 }}%;
            background: #087f83;">

</div>

</div>

{% endfor %}

{% if both_count == 0 %}

<div class="notice">

<strong>
Cross-source concordance is not currently estimable.
</strong>

<p>

No study HGVS reference currently has an
available classification from both platforms
in this catalogue.

Missing classifications must not be interpreted
as benign classifications or disagreements.

</p>

</div>

{% else %}

<div class="notice">

<strong>
Cross-source comparison requires validation.
</strong>

<p>

Availability in both sources does not by itself
establish allele equivalence, comparable clinical
scope or concordance.

</p>

</div>

{% endif %}

<p class="muted">

Counts refer to study HGVS references,
not necessarily unique genomic alleles.

</p>

</section>


<section class="panel">

<h2>Explore clinical classifications</h2>

<form method="get">

<div class="filters">

<div>

<label for="q">Variant search</label>

<input id="q" name="q"
       value="{{ search }}"
       placeholder="HGVS, gene or ClinVar ID">

</div>

<div>

<label for="gene">Gene</label>

<select id="gene" name="gene">

<option value="">All genes</option>

{% for item in genes %}

<option value="{{ item }}"
    {% if gene == item %}selected{% endif %}>

{{ item }}

</option>

{% endfor %}

</select>

</div>


<div>

<label for="class">Classification</label>

<select id="class" name="class">

<option value="">All classifications</option>

{% for item in labels %}

<option value="{{ item }}"
    {% if selected_class == item %}
        selected
    {% endif %}>

{{ item }}

</option>

{% endfor %}

</select>

</div>


<div>

<label for="coverage">Source coverage</label>

<select id="coverage" name="coverage">

<option value="">All sources</option>

{% for item in [
    "ClinVar only",
    "Franklin only",
    "Both sources available",
    "Neither source available"
] %}

<option value="{{ item }}"
    {% if selected_coverage == item %}
        selected
    {% endif %}>

{{ item }}

</option>

{% endfor %}

</select>

</div>

<div>

<button type="submit">Apply filters</button>

</div>

</div>

</form>

<p>

<a href="/classification">Reset filters</a>
&nbsp; | &nbsp;

<a href="?gene=RECQL4">RECQL4</a>
&nbsp; | &nbsp;

<a href="?coverage=Franklin+only">
Franklin records
</a>

&nbsp; | &nbsp;

<a href="?class=Conflicting+classifications">
ClinVar conflicts
</a>

</p>

</section>


<div class="columns">

{% for source, distribution in [
    ("ClinVar", cv_distribution),
    ("Franklin", fr_distribution)
] %}

<section class="panel">

<h2>{{ source }} distribution</h2>

<p class="muted">

Classification labels in the selected
study references.

</p>

{% for item in distribution %}

<div class="bar-label">

<span>{{ item.label }}</span>

<strong>{{ item.count }}</strong>

</div>

<div class="bar-track">

<div class="bar"

     style="width: {{ item.width }}%;
            background: {{ item.color }};">

</div>

</div>

{% else %}

<p>No available classifications for this selection.</p>

{% endfor %}

</section>

{% endfor %}

</div>


<section class="panel">

<h2>Variant classification catalogue</h2>

<p>

<strong>{{ variants|length }}</strong>
matching study HGVS references

</p>

<div class="table-wrap">

<table>

<thead>

<tr>

<th>Gene</th>
<th>Study HGVS</th>
<th>ClinVar</th>
<th>Franklin</th>
<th>Identity status</th>
<th>Resources</th>

</tr>

</thead>

<tbody>

{% for v in variants %}

<tr>

<td>

{% if v.gene_symbol %}

<a href="/science?gene={{ v.gene_symbol|urlencode }}">

{{ v.gene_symbol }}

</a>

{% else %}

Unresolved

{% endif %}

</td>

<td>

<a href="/variant?hgvs={{ v.study_hgvs|urlencode }}">

{{ v.study_hgvs }}

</a>

<p class="muted">

{{ v.molecular_consequence or "" }}

</p>

</td>

<td>

<span class="label"
      style="border-color: {{ v.cv_color }};">

{{ v.cv }}

</span>

{% if v.clinvar_classification
      and v.clinvar_classification != v.cv %}

<details>

<summary>Original label</summary>

{{ v.clinvar_classification }}

</details>

{% endif %}

</td>

<td>

<span class="label"
      style="border-color: {{ v.fr_color }};">

{{ v.fr }}

</span>

{% if v.franklin_classification
      and v.franklin_classification != v.fr %}

<details>

<summary>Original label</summary>

{{ v.franklin_classification }}

</details>

{% endif %}

</td>

<td>

{{ v.resolution_status or "Not reported" }}

</td>

<td>

{% if v.clinvar_id %}

<a href="https://www.ncbi.nlm.nih.gov/clinvar/variation/{{ v.clinvar_id|urlencode }}/"
   target="_blank"
   rel="noopener noreferrer">

ClinVar

</a>

<br>

{% endif %}

<a href="/variant?hgvs={{ v.study_hgvs|urlencode }}">

Variant profile

</a>

</td>

</tr>

{% else %}

<tr>

<td colspan="6">

No variants match the selected filters.

</td>

</tr>

{% endfor %}

</tbody>

</table>

</div>

</section>


<section class="panel">

<h2>Scientific discrepancies and evidence gaps</h2>

<div class="metrics">

<div class="metric">

<strong>{{ cv_conflicts }}</strong>

HGVS references with conflicting ClinVar labels

</div>

<div class="metric">

<strong>{{ classification_issue_count }}</strong>

Recorded classification discrepancy issues

</div>

<div class="metric">

<strong>{{ unique_issue_alleles }}</strong>

Distinct variant IDs in classification issues

</div>

<div class="metric">

<strong>{{ total_issues }}</strong>

Total discrepancy and gap records

</div>

</div>

<div class="notice">

The conflicting ClinVar labels and the
extended discrepancy audit are separate data
layers. Their counts must not be assumed
to represent the same variants.

</div>


{% for item, count in issue_counts.items() %}

<div class="bar-label">

<a href="?issue={{ item|urlencode }}#audit">

{{ format_category(item) }}

</a>

<strong>{{ count }}</strong>

</div>

<div class="bar-track">

<div class="bar"
     style="width: {{ count / (total_issues or 1) * 100 }}%;
            background: #087f83;">

</div>

</div>

{% endfor %}

</section>


<section class="panel" id="audit">

<h2>Evidence discrepancy audit</h2>

<form method="get" action="/classification#audit">

<div class="filters">

<div>

<label for="audit_gene">Gene</label>

<select id="audit_gene" name="gene">

<option value="">All genes</option>

{% for item in genes %}

<option value="{{ item }}"
    {% if gene == item %}selected{% endif %}>

{{ item }}

</option>

{% endfor %}

</select>

</div>


<div>

<label for="issue">Issue category</label>

<select id="issue" name="issue">

<option value="">All issue categories</option>

{% for item in categories %}

<option value="{{ item }}"
    {% if selected_issue == item %}
        selected
    {% endif %}>

{{ format_category(item) }}

</option>

{% endfor %}

</select>

</div>

<div>

<button type="submit">Filter audit</button>

</div>

</div>

</form>

<p>

<strong>{{ issues|length }}</strong>
matching discrepancy records

</p>


<div class="table-wrap">

<table>

<thead>

<tr>

<th>Gene</th>
<th>Variant identifier</th>
<th>Category</th>
<th>Status</th>
<th>Source</th>
<th>Details</th>

</tr>

</thead>

<tbody>

{% for issue in issues %}

<tr>

<td>

{% if issue.gene %}

<a href="/science?gene={{ issue.gene|urlencode }}">

{{ issue.gene }}

</a>

{% else %}

Not assigned

{% endif %}

</td>

<td>

{{ issue.variant_id or "Not applicable" }}

</td>

<td>

{{ issue.category_label }}

</td>

<td>

{{ issue.status }}

</td>

<td>

{{ issue.source or "Not reported" }}

{% if issue.clinvar_id %}

<br>

<a href="https://www.ncbi.nlm.nih.gov/clinvar/variation/{{ issue.clinvar_id|urlencode }}/"
   target="_blank"
   rel="noopener noreferrer">

ClinVar record

</a>

{% endif %}

</td>

<td>

<details>

<summary>Original audit record</summary>

<p class="muted">

Original source fields and language preserved
for traceability.

</p>

{% if issue.original_detail %}

<p lang="es">{{ issue.original_detail }}</p>

{% endif %}

<pre>{{ issue.payload | tojson(indent=2) }}</pre>

</details>

</td>

</tr>

{% else %}

<tr>

<td colspan="6">

No discrepancy records match the selection.

</td>

</tr>

{% endfor %}

</tbody>

</table>

</div>

</section>


<footer>

Hereditary Cancer Explorer · Research and education

<br>

Clinical classifications are source-reported
interpretations, not independent diagnoses.

</footer>

</main>

</body>
</html>
"""
