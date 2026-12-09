
import json
import unicodedata

from flask import (
    Blueprint,
    current_app,
    request,
    render_template_string
)

from disease_network import disease_key, normalise_mondo
from science_preview import (
    query,
    latest,
    safe_link
)
from cancer_navigation import set_explorer_context


cancer = Blueprint("cancer", __name__)


# ==========================================
# SEARCH AND TRANSLATION
# ==========================================

CANCER_TERMS = {

    "Breast cancer": [
        "breast cancer",
        "breast carcinoma",
        "cancer de mama"
    ],

    "Colorectal cancer": [
        "colorectal cancer",
        "colon cancer",
        "colorectal carcinoma",
        "cancer colorrectal"
    ],

    "Ovarian cancer": [
        "ovarian cancer",
        "ovarian carcinoma",
        "cancer de ovario"
    ],

    "Gastric cancer": [
        "gastric cancer",
        "gastric carcinoma",
        "cancer gastrico"
    ],

    "Prostate cancer": [
        "prostate cancer",
        "prostate carcinoma",
        "cancer de prostata"
    ],

    "Renal cancer": [
        "renal cancer",
        "renal cell carcinoma",
        "kidney cancer",
        "cancer renal"
    ],

    "Osteosarcoma": [
        "osteosarcoma"
    ],

    "Leukemia": [
        "leukemia",
        "leukaemia",
        "leucemia"
    ],

    "Lymphoma": [
        "lymphoma",
        "linfoma"
    ],

    "Melanoma": [
        "melanoma"
    ],

    "Pancreatic cancer": [
        "pancreatic cancer",
        "pancreatic carcinoma",
        "cancer de pancreas"
    ],

    "Endometrial cancer": [
        "endometrial cancer",
        "endometrial carcinoma",
        "cancer de endometrio"
    ],

    "Sarcoma": [
        "sarcoma"
    ]

}


def normalize(value):

    text = unicodedata.normalize(
        "NFKD", str(value or "")
    )

    return "".join(

        char for char in text

        if not unicodedata.combining(char)

    ).casefold().strip()


def as_list(value):

    if value is None:
        return []

    if isinstance(value, list):
        return value

    if isinstance(value, str):

        try:

            parsed = json.loads(value)

            if isinstance(parsed, list):
                return parsed

            if parsed is None:
                return []

        except (ValueError, TypeError):
            pass

        return [value]

    return [value]


def translate_cancer(value):

    for label, terms in CANCER_TERMS.items():

        if normalize(value) in [
            normalize(term) for term in terms
        ]:

            return label

    # Preserve unmapped source terminology

    return str(value)



def matches(row, search):

    import re

    def clean(value):

        text = normalize(value)

        return " ".join(
            re.sub(r"[^a-z0-9]+", " ", text).split()
        )

    def contains(text, term):

        text = clean(text)
        term = clean(term)

        if not term:
            return False

        return f" {term} " in f" {text} "

    row["match_basis"] = None
    row["match_reference"] = None

    search = clean(search)

    if not search:
        row["match_basis"] = "Unfiltered record"
        return True

    gene = str(row.get("gene") or "").upper()

    disease = row.get("disease") or ""

    disease_id = str(
        row.get("disease_id") or ""
    ).upper()

    if search == clean(gene):

        row["match_basis"] = "Gene symbol match"
        return True

    if disease_id and search == clean(disease_id):

        row["match_basis"] = "Disease identifier match"
        return True

    terms = [search]
    canonical_cancer = None

    for label, aliases in CANCER_TERMS.items():

        candidates = [
            clean(label),
            *[clean(alias) for alias in aliases]
        ]

        if search in candidates:

            terms = candidates
            canonical_cancer = label
            break

    # 1. Direct disease-name matching

    if any(contains(disease, term) for term in terms):

        row["match_basis"] = "Direct disease-name match"
        return True

    # 2. Documented cancer contexts

    for context in row.get("cancer_types", []):

        if any(contains(context, term) for term in terms):

            row["match_basis"] = "Documented cancer context"
            return True

    # 3. Curated gene-syndrome-cancer relationships

    brca_contexts = {

        "BRCA1": {
            "MONDO:0700268",
            "MONDO:0011450",
            "MONDO:0003582"
        },

        "BRCA2": {
            "MONDO:0700269",
            "MONDO:0012933",
            "MONDO:0003582"
        }

    }

    brca_diseases = {

        "BRCA1": {
            "brca1 related cancer predisposition",
            "breast ovarian cancer familial susceptibility to 1",
            "hereditary breast ovarian cancer syndrome"
        },

        "BRCA2": {
            "brca2 related cancer predisposition",
            "breast ovarian cancer familial susceptibility to 2",
            "hereditary breast ovarian cancer syndrome"
        }

    }

    if (
        gene in brca_contexts

        and canonical_cancer in {
            "Breast cancer",
            "Ovarian cancer"
        }

        and (
            disease_id in brca_contexts[gene]

            or (
                not disease_id
                and clean(disease) in brca_diseases[gene]
            )
        )
    ):

        row["match_basis"] = "Curated hereditary syndrome context"

        row["match_reference"] = (
            "https://www.ncbi.nlm.nih.gov/books/NBK1247/"
        )

        return True

    # Li-Fraumeni contexts apply specifically to TP53.
    # Do not transfer these associations to CHEK2.

    if (
        gene == "TP53"

        and canonical_cancer in {
            "Breast cancer",
            "Osteosarcoma",
            "Sarcoma"
        }

        and (
            disease_id in {
                "MONDO:0018875",
                "MONDO:0007903"
            }

            or (
                not disease_id
                and clean(disease) in {
                    "li fraumeni syndrome",
                    "li fraumeni syndrome 1"
                }
            )
        )
    ):

        row["match_basis"] = "Curated hereditary syndrome context"

        row["match_reference"] = (
            "https://www.ncbi.nlm.nih.gov/books/NBK1311/"
        )

        return True

    return False




def evidence_value(value):

    if value in (None, "", "null"):

        return "Not reported"

    return str(value)


# ==========================================
# PUBLIC SCIENTIFIC EVIDENCE
# ==========================================

def load_public_evidence():

    results = []

    clingen_hash = latest(
        "clingen_gene_validity"
    )

    clingen = query("""
        SELECT
            gene_symbol,
            disease_name,
            mondo_id,
            evidence_level,
            inheritance,
            expert_panel,
            assertion_date,
            source_url
        FROM clingen_gene_validity
        WHERE source_sha256 = %s
    """, (clingen_hash,))


    for row in clingen:

        results.append({

            "gene": row["gene_symbol"],

            "disease": row["disease_name"],

            "disease_id": row["mondo_id"],

            "evidence": evidence_value(
                row["evidence_level"]
            ),

            "inheritance": row["inheritance"],

            "source": "ClinGen",

            "submitter": row["expert_panel"],

            "assertion_date":
                row["assertion_date"],

            "source_url":
                safe_link(row["source_url"]),

            "cancer_types": []

        })


    gencc_hash = latest(
        "gencc_gene_disease"
    )

    gencc = query("""
        SELECT
            gene_symbol,
            disease_name,
            disease_id,
            evidence_level,
            inheritance,
            submitter,
            assertion_date,
            public_report_url
        FROM gencc_gene_disease
        WHERE source_sha256 = %s
    """, (gencc_hash,))


    for row in gencc:

        results.append({

            "gene": row["gene_symbol"],

            "disease": row["disease_name"],

            "disease_id": row["disease_id"],

            "evidence": evidence_value(
                row["evidence_level"]
            ),

            "inheritance": row["inheritance"],

            "source": "GenCC",

            "submitter": row["submitter"],

            "assertion_date":
                row["assertion_date"],

            "source_url": safe_link(
                row["public_report_url"]
            ),

            "cancer_types": []

        })

    return results


# ==========================================
# PRIVATE CANCER CONTEXTS
# ==========================================

def load_private_contexts():

    if not current_app.config.get(
        "STUDY_MODE", False
    ):

        return []

    snapshot = query("""
        SELECT snapshot_sha256
        FROM study_extended_snapshots
        ORDER BY imported_at DESC,
                 snapshot_sha256 DESC
        LIMIT 1
    """, study=True)

    if not snapshot:
        return []

    snapshot_hash = snapshot[0][
        "snapshot_sha256"
    ]

    rows = query("""
        SELECT
            gene_symbol,
            association_id,
            payload
        FROM study_extended_records
        WHERE section_name = 'cancer_contexts'
          AND snapshot_sha256 = %s
    """, (snapshot_hash,), study=True)

    results = []

    for row in rows:

        payload = row["payload"]

        if isinstance(payload, (str, bytes)):
            payload = json.loads(payload)

        original_types = as_list(
            payload.get("cancer_types")
        )

        translated_types = [

            translate_cancer(value)

            for value in original_types

        ]

        results.append({

            "gene": row["gene_symbol"],

            "disease": payload.get(
                "syndrome_or_disease"
            ),

            "disease_id": None,

            "association_id":
                row["association_id"],

            "evidence": evidence_value(
                payload.get("evidence_level")
            ),

            "reported_evidence": as_list(
                payload.get(
                    "reported_evidence_levels"
                )
            ),

            "inheritance":
                payload.get("inheritance"),

            "cancer_types": translated_types,

            "original_cancer_types":
                original_types,

            "predisposition_status":
                payload.get(
                    "cancer_predisposition_status"
                ),

            "germline_or_somatic":
                payload.get(
                    "germline_or_somatic"
                ),

            "source": payload.get("source"),

            "source_url": safe_link(
                payload.get("source_url")
            ),

            "interpretation":
                payload.get("evidence_interpretation"),

            "original_interpretation":
                payload.get("interpretation_es"),

            "scope": payload.get("scope")

        })

    return results


# ==========================================
# SEARCH ROUTE
# ==========================================

@cancer.route("/cancer")
def explorer():

    study_mode = current_app.config.get(
        "STUDY_MODE", False
    )

    gene_symbols = {
        row["gene_symbol"]
        for row in query("SELECT gene_symbol FROM genes")
    }
    requested_gene = request.args.get("gene", "").strip().upper()
    default_search = requested_gene if requested_gene in gene_symbols else "Breast cancer"
    search = request.args.get("q", default_search).strip()[:150]

    evidence_filter = request.args.get(
        "evidence", ""
    ).strip()

    source_filter = request.args.get(
        "source", ""
    ).strip()

    public = load_public_evidence()

    private = load_private_contexts()

    available_evidence = sorted({

        row["evidence"]

        for row in public + private

    })


    def filter_rows(rows):

        return sorted(

            [

                row for row in rows

                if matches(row, search)

                and (

                    not evidence_filter

                    or row["evidence"]
                    == evidence_filter

                )

            ],

            key=lambda row: (

                row["gene"] or "",

                row["disease"] or ""

            )

        )


    public_results = filter_rows(public)

    private_results = filter_rows(private)

    if source_filter == "ClinGen":

        public_results = [

            row for row in public_results

            if row["source"] == "ClinGen"

        ]

        private_results = []

    elif source_filter == "GenCC":

        public_results = [

            row for row in public_results

            if row["source"] == "GenCC"

        ]

        private_results = []

    elif source_filter == "Research":

        public_results = []


    if source_filter != "Research":
        gene = search.upper()
        mondo = normalise_mondo(search)
        if mondo and not any(
            normalise_mondo(row["disease_id"]) == mondo
            and row["gene"] in gene_symbols
            for row in public
        ):
            mondo = ""

        set_explorer_context(
            gene=gene if gene in gene_symbols else "",
            mondo=mondo,
            source=source_filter,
        )

    for row in public_results:
        if row["gene"] in gene_symbols:
            disease_name = (row["disease"] or "").strip() or "Unspecified disease"
            row["network_disease"] = disease_key({
                "disease_id": row["disease_id"],
                "disease_name": disease_name,
                "source": row["source"],
            })

    found_genes = sorted({

        row["gene"]

        for row in public_results + private_results

        if row["gene"]

    })

    available_types = sorted(

        set(CANCER_TERMS)

        | {

            value

            for row in private

            for value in row["cancer_types"]

        }

    )


    return render_template_string(

        TEMPLATE,

        search=search,

        study_mode=study_mode,

        evidence_filter=evidence_filter,

        source_filter=source_filter,

        available_evidence=available_evidence,

        available_types=available_types,

        public_results=public_results,

        private_results=private_results,

        public_total=len(public),

        private_total=len(private),

        found_genes=found_genes,

        gene_symbols=gene_symbols

    )


# ==========================================
# HTML AND DESIGN
# ==========================================

TEMPLATE = """
<!DOCTYPE html>
<html lang="en">

<head>

<meta charset="UTF-8">

<meta name="viewport"
      content="width=device-width, initial-scale=1">

<title>Cancer Explorer | Hereditary Cancer Explorer</title>

<style>

:root {
    --navy: #103747;
    --teal: #087f83;
    --bg: #f2f6fa;
    --border: #dce5eb;
    --text: #203746;
    --muted: #647987;
}

* { box-sizing: border-box; }

body {
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: Arial, sans-serif;
    line-height: 1.6;
}

header {
    background: var(--navy);
    color: white;
    padding: 28px 5%;
}

header h1 { margin: 0; }

header p { color: #b9d8df; }

header a { color: #9ce5dd; }

main {
    max-width: 1500px;
    padding: 25px;
    margin: auto;
}

a {
    color: var(--teal);
    text-decoration: none;
}

a:hover { text-decoration: underline; }

.panel {
    background: white;
    border: 1px solid var(--border);
    border-radius: 15px;
    padding: 24px;
    margin-bottom: 22px;
    box-shadow: 0 5px 18px #10374708;
    animation: appear .3s ease;
}

@keyframes appear {
    from {
        opacity: 0;
        transform: translateY(6px);
    }

    to {
        opacity: 1;
        transform: translateY(0);
    }
}

h2, h3 { color: var(--navy); }

h2 { margin-top: 0; }

.search-form {
    display: flex;
    gap: 12px;
    flex-wrap: wrap;
}

input, select, button {
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px 15px;
    font-size: 15px;
}

input {
    flex: 1;
    min-width: 230px;
}

button {
    background: var(--teal);
    color: white;
    cursor: pointer;
}

button:hover {
    background: #06686c;
}

.metrics {
    display: grid;
    grid-template-columns:
        repeat(auto-fit, minmax(160px, 1fr));
    gap: 15px;
    margin: 20px 0;
}

.metric {
    padding: 18px;
    background: white;
    border: 1px solid var(--border);
    border-radius: 12px;
}

.metric strong {
    display: block;
    font-size: 30px;
    color: var(--teal);
}

.chips {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
}

.chip {
    background: #e3f3f2;
    border: 1px solid #c3e3e3;
    padding: 8px 14px;
    border-radius: 8px;
    font-weight: bold;
    transition: transform .15s ease;
}

.chip:hover {
    transform: translateY(-2px);
}

.table-wrap { overflow-x: auto; }

table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
}

th {
    background: #edf5f6;
    color: var(--navy);
    text-align: left;
}

th, td {
    padding: 12px;
    border-bottom: 1px solid var(--border);
    vertical-align: top;
    overflow-wrap: anywhere;
}

tr:hover td {
    background: #f6fbfc;
}

.tag {
    display: inline-block;
    border-radius: 12px;
    padding: 4px 9px;
    background: #edf0f3;
    color: #526371;
    font-size: 12px;
}

.definitive, .strong {
    background: #d8f1e7;
    color: #17684a;
}

.moderate {
    background: #e2edf9;
    color: #285d91;
}

.limited, .supportive {
    background: #fff1d5;
    color: #8d5f09;
}

.disputed, .refuted {
    background: #fce4e7;
    color: #a62940;
}

.muted {
    color: var(--muted);
    font-size: 13px;
}

.notice {
    border-left: 4px solid #d9a441;
    background: #fff6e4;
    padding: 15px;
    margin: 15px 0;
}

details {
    padding: 10px;
    margin-top: 8px;
    border: 1px solid var(--border);
    border-radius: 8px;
}

summary {
    cursor: pointer;
    color: var(--teal);
}

footer {
    color: var(--muted);
    text-align: center;
    padding: 25px;
}

@media(max-width: 650px) {
    main { padding: 12px; }
    .panel { padding: 15px; }
    input, select, button { width: 100%; }
}

@media(prefers-reduced-motion: reduce) {
    * {
        animation: none !important;
        transition: none !important;
    }
}

</style>

</head>

<body>

<header>
    <h1>Cancer &amp; Disease Explorer</h1>
</header>

<main>

<section class="panel">

<h2>Explore hereditary disease associations</h2>

<p>
Search for a cancer type, genetic syndrome,
disease, gene symbol or disease identifier.
</p>

<form class="search-form" method="get"
      action="{{ url_for('cancer.explorer') }}">

<input name="q" value="{{ search }}"
       list="cancer-types"
       placeholder="Search cancer or disease"
       aria-label="Cancer or disease search">

<datalist id="cancer-types">

{% for item in available_types %}

<option value="{{ item }}">

{% endfor %}

</datalist>

<select name="evidence" aria-label="Evidence level">

<option value="">All evidence levels</option>

{% for item in available_evidence %}

<option value="{{ item }}"
    {% if evidence_filter == item %}
        selected
    {% endif %}>

    {{ item }}

</option>

{% endfor %}

</select>

<select name="source" aria-label="Evidence source">

<option value="">All sources</option>

<option value="ClinGen"
    {% if source_filter == 'ClinGen' %}
        selected
    {% endif %}>
    ClinGen
</option>

<option value="GenCC"
    {% if source_filter == 'GenCC' %}
        selected
    {% endif %}>
    GenCC
</option>

{% if study_mode %}

<option value="Research"
    {% if source_filter == 'Research' %}
        selected
    {% endif %}>
    Research contexts
</option>

{% endif %}

</select>

<button type="submit">Explore</button>

</form>

<p class="muted">

Popular searches:

<a href="?q=Breast+cancer">Breast cancer</a> ·

<a href="?q=Colorectal+cancer">Colorectal cancer</a> ·

<a href="?q=Osteosarcoma">Osteosarcoma</a> ·

<a href="?q=Li-Fraumeni">Li-Fraumeni syndrome</a> ·

<a href="?q=Lynch">Lynch syndrome</a>

</p>

</section>


<div class="metrics">

<div class="metric">

<strong>{{ found_genes | length }}</strong>

Matching genes

</div>

<div class="metric">

<strong>{{ public_results | length }}</strong>

Matching public assessments

</div>

<div class="metric">

<strong>{{ public_total }}</strong>

Available public assessments

</div>

{% if study_mode %}

<div class="metric">

<strong>{{ private_results | length }}</strong>

Matching research contexts

</div>

<div class="metric">

<strong>{{ private_total }}</strong>

Available research contexts

</div>

{% endif %}

</div>


<section class="panel">

<h2>Gene association explorer</h2>

<p>Search: <strong>{{ search or "All diseases" }}</strong></p>

<div class="chips">

{% for gene in found_genes %}

{% if gene in gene_symbols %}

<a class="chip"
   href="{{ url_for('science.explorer', gene=gene) }}">

    {{ gene }} &#8599;

</a>

{% else %}

<span class="chip">{{ gene }}</span>

{% endif %}

{% else %}

<p>No matching genes found.</p>

{% endfor %}

</div>

<div class="notice">

A matching gene may have positive, limited,
conflicting or refuted evidence.

A gene–disease association does not establish
the pathogenicity of an individual variant.

</div>

</section>


{% if study_mode %}

<section class="panel">

<h2>Research cancer contexts</h2>

<p class="muted">

Locally compiled gene- and syndrome-level
annotations. These are not new Franklin
classifications or variant-specific risk estimates.

</p>

<div class="table-wrap">

<table>

<thead>

<tr>
    <th>Gene</th>
    <th>Syndrome or disease</th>
    <th>Cancer context</th>
    <th>Evidence</th>
    <th>Inheritance</th>
    <th>Predisposition status</th>
    <th>Source</th>
</tr>

</thead>

<tbody>

{% for row in private_results %}

<tr>

<td>

{% if row.gene in gene_symbols %}

<a href="{{ url_for(
    'science.explorer', gene=row.gene
) }}">
    {{ row.gene }}
</a>

{% else %}

{{ row.gene or "Not assigned" }}

{% endif %}

</td>


<td>

    {{ row.disease }}

    {% if row.get("match_basis") %}

    <div class="muted">

        Match: {{ row.match_basis }}

    </div>

    {% endif %}

    {% if row.get("match_reference") %}

    <a href="{{ row.match_reference }}"
       target="_blank"
       rel="noopener noreferrer">

       Syndrome context source (GeneReviews)

    </a>

    <div class="muted">
        Evidence level refers to the original disease
        assessment, not a separate cancer-specific curation.
    </div>

    {% endif %}

</td>


<td>

{{ row.cancer_types | join(", ")
   if row.cancer_types else "Not specified" }}

{% if row.original_cancer_types %}

<details>
    <summary>Original labels</summary>
    {{ row.original_cancer_types | join(", ") }}
</details>

{% endif %}

</td>

<td>

<span class="tag {{ row.evidence | lower }}">
    {{ row.evidence }}
</span>

{% if row.reported_evidence %}

<details>
    <summary>Reported evidence</summary>
    {{ row.reported_evidence | join(", ") }}
</details>

{% endif %}

</td>

<td>{{ row.inheritance or "Not reported" }}</td>

<td>

{{ row.predisposition_status
   or "Not reported" }}

<details>

<summary>Evidence interpretation</summary>

<p>
    {{ row.interpretation or "Not reported" }}
</p>

<p>
    Scope: {{ row.scope or "Not reported" }}
</p>

<p>
    Germline / somatic:
    {{ row.germline_or_somatic or "Not reported" }}
</p>

{% if row.original_interpretation %}

<p class="muted">
Original interpretation:
{{ row.original_interpretation }}
</p>

{% endif %}

</details>

</td>

<td>

{% if row.source_url %}

<a href="{{ row.source_url }}"
   target="_blank"
   rel="noopener noreferrer">

   {{ row.source or "Source record" }}

</a>

{% else %}

{{ row.source or "Not reported" }}

{% endif %}

</td>

</tr>

{% else %}

<tr>
<td colspan="7">No matching research contexts.</td>
</tr>

{% endfor %}

</tbody>

</table>

</div>

</section>

{% endif %}


<section class="panel">

<h2>Public gene–disease evidence</h2>

<p class="muted">

Directly retrieved ClinGen and GenCC assessments.
These sources may include overlapping evaluations.

</p>

<div class="table-wrap">

<table>

<thead>

<tr>
    <th>Gene</th>
    <th>Disease</th>
    <th>Identifier</th>
    <th>Evidence</th>
    <th>Inheritance</th>
    <th>Source</th>
    <th>Submitter / expert panel</th>
    <th>Assertion date</th>
</tr>

</thead>

<tbody>

{% for row in public_results %}

<tr>

<td>

{% if row.gene in gene_symbols %}

<a href="{{ url_for(
    'science.explorer', gene=row.gene
) }}">
    {{ row.gene }}
</a>

{% else %}

{{ row.gene }}

{% endif %}

</td>


<td>

    {{ row.disease }}

    {% if row.get("match_basis") %}

    <div class="muted">

        Match: {{ row.match_basis }}

    </div>

    {% endif %}

    {% if row.get("match_reference") %}

    <a href="{{ row.match_reference }}"
       target="_blank"
       rel="noopener noreferrer">

       Syndrome context source (GeneReviews)

    </a>

    <div class="muted">
        Evidence level refers to the original disease
        assessment, not a separate cancer-specific curation.
    </div>

    {% endif %}

</td>


<td>

{{ row.disease_id or "Not reported" }}

{% if row.network_disease %}
<div class="muted">
    <a href="{{ url_for('disease_network.disease_network_page',
                        gene=row.gene, disease=row.network_disease,
                        source=row.source) }}">
        View in Disease Network
    </a>
</div>
{% endif %}

</td>

<td>

<span class="tag {{ row.evidence | lower }}">

{{ row.evidence }}

</span>

</td>

<td>{{ row.inheritance or "Not reported" }}</td>

<td>

{% if row.source_url %}

<a href="{{ row.source_url }}"
   target="_blank"
   rel="noopener noreferrer">

   {{ row.source }}

</a>

{% else %}

{{ row.source }}

{% endif %}

</td>

<td>{{ row.submitter or "Not reported" }}</td>

<td>

{{ (row.assertion_date | string)[:10]
   if row.assertion_date else "Not reported" }}

</td>

</tr>

{% else %}

<tr>
<td colspan="8">No matching public assessments.</td>
</tr>

{% endfor %}

</tbody>

</table>

</div>

</section>


<footer>

Hereditary Cancer Explorer · Research and education

<br>

Not a clinical diagnostic tool

</footer>

</main>

</body>
</html>
"""
