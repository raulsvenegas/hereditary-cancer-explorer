
import sys
import math

from pathlib import Path
from getpass import getpass
from collections import Counter

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    abort,
    send_from_directory
)

import plotly.graph_objects as go

from db import (
    get_genes,
    get_statistics,
    search_gene,
    get_variants_by_gene,
    get_gene_profile,
    get_gene_proteins,
    public_gene_counts,
    get_study_variants,
    get_study_variant,
    get_study_overview,
    get_study_gene_diseases,
    get_study_clingen,
    get_study_acmg,
    get_study_population
)


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

app = Flask(__name__)

app.config["STUDY_MODE"] = False

PAGE_SIZE = 25

IMAGE_DIR = (
    Path.home()
    / "study_all_variant_images"
)


@app.after_request
def protect_study_responses(response):

    if app.config["STUDY_MODE"]:

        response.headers["Cache-Control"] = (
            "private, no-store"
        )

        response.headers["Referrer-Policy"] = (
            "no-referrer"
        )

    return response


# ==========================================
# CHART GENERATION
# ==========================================


# HCE PLOTLY CACHE 125.2.2

def hce_plotly_url():

    from flask import url_for

    return url_for(
        "static",
        filename="vendor/plotly-3b6e15d45dbb7fca.min.js"
    )


def create_pie_chart(
    classifications,
    title,
    include_plotly=True
):

    if not classifications:
        return None

    fig = go.Figure(
        data=[go.Pie(
            labels=list(classifications.keys()),
            values=list(classifications.values()),
            hole=0.45
        )]
    )

    fig.update_layout(
        title=title,
        template="plotly_white",
        height=400
    )

    return fig.to_html(
        full_html=False,
        include_plotlyjs=hce_plotly_url() if include_plotly else False
    )


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")

def home():

    from db import get_connection

    password = app.config["DB_PASSWORD"]

    genes = get_genes(password)
    stats = get_statistics(password)
    variant_data = get_variants_by_gene(password)

    # Retrieve live public database statistics.

    connection = get_connection(password)
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT
                (SELECT COUNT(*) FROM genes)
                    AS gene_count,

                (SELECT COUNT(*) FROM clinvar_variants)
                    AS variant_count,

                (SELECT COUNT(*) FROM uniprot_proteins)
                    AS protein_count,

                (SELECT COUNT(*) FROM alphafold_models)
                    AS structure_count
        """)

        home_metrics = cursor.fetchone()

    finally:

        cursor.close()
        connection.close()

    # Private research statistics remain separate.

    study_stats = None

    if app.config["STUDY_MODE"]:

        study_stats = get_study_overview(
            app.config["STUDY_PASSWORD"]
        )

    # Interactive public ClinVar distribution.

    fig = go.Figure(
        data=[
            go.Bar(
                x=[
                    row["gene_symbol"]
                    for row in variant_data
                ],
                y=[
                    row["variant_count"]
                    for row in variant_data
                ],
                marker=dict(
                    color="#675078",
                    line=dict(width=0)
                ),
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Variant records: %{y:,}"
                    "<extra></extra>"
                )
            )
        ]
    )

    fig.update_layout(
        xaxis_title="Gene",
        yaxis_title="Variant records",
        template="plotly_white",
        height=400,
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font=dict(
            family="Arial, sans-serif",
            color="#365563",
            size=12
        ),
        margin=dict(
            l=65,
            r=20,
            t=25,
            b=100
        ),
        bargap=0.25,
        hoverlabel=dict(
            bgcolor="#2A2038",
            font_color="white"
        ),
        yaxis=dict(
            gridcolor="#e7eef1",
            zeroline=False,
            tickformat=",d"
        ),
        xaxis=dict(
            tickangle=-45
        )
    )

    home_graph = fig.to_html(
        full_html=False,
        include_plotlyjs=hce_plotly_url(),
        config={
            "displaylogo": False,
            "responsive": True
        }
    )

    return render_template(
        "index.html",
        title="Hereditary Cancer Explorer",
        results_found=bool(genes),
        genes=genes,
        stats=stats,
        home_metrics=home_metrics,
        study_stats=study_stats,
        study_mode=app.config["STUDY_MODE"],
        home_graph=home_graph
    )



# ==========================================
# GENE EXPLORER
# ==========================================

@app.route("/search")
def search():

    password = app.config["DB_PASSWORD"]

    gene = request.args.get(
        "gene", ""
    ).strip().upper()[:20]

    query = request.args.get(
        "q", ""
    ).strip()[:255]

    page = max(
        1,
        request.args.get(
            "page", 1, type=int
        )
    )

    profile = get_gene_profile(
        password, gene
    )

    proteins = get_gene_proteins(
        password, gene
    )

    study_mode = app.config["STUDY_MODE"]

    study_variants = []

    if study_mode:

        study_variants = get_study_variants(
            app.config["STUDY_PASSWORD"],
            gene
        )

    study_classifications = Counter(
        variant["clinvar_classification"]
        or "Not available"
        for variant in study_variants
    )

    study_graph = create_pie_chart(
        study_classifications,
        "Study Variants — ClinVar Classification"
    )

    show_public = (
        request.args.get("public") == "1"
        or not study_mode
    )

    results = []
    public_total = 0
    total_pages = 0
    graph = None

    # Public variants are loaded only when requested

    if show_public and profile:

        counts = public_gene_counts(
            password,
            gene,
            query
        )

        public_total = sum(
            row["total"]
            for row in counts
        )

        total_pages = math.ceil(
            public_total / PAGE_SIZE
        )

        page = min(
            page,
            max(1, total_pages)
        )

        results = search_gene(
            password,
            gene,
            page=page,
            page_size=PAGE_SIZE,
            query=query
        )

        classifications = {
            row["clinical_significance"]
            or "Not available": row["total"]
            for row in counts
        }

        graph = create_pie_chart(
            classifications,
            "Public ClinVar Clinical Significance — "
            + gene,
            include_plotly=not bool(study_graph)
        )

    return render_template(
        "results.html",
        gene=gene,
        profile=profile,
        proteins=proteins,
        study_mode=study_mode,
        study_variants=study_variants,
        study_graph=study_graph,
        show_public=show_public,
        results=results,
        public_total=public_total,
        page=page,
        total_pages=total_pages,
        query=query,
        graph=graph
    )


# ==========================================
# INDIVIDUAL VARIANT PROFILE
# ==========================================

@app.route("/variant")
def variant_profile():

    if not app.config["STUDY_MODE"]:
        abort(404)

    hgvs = request.args.get(
        "hgvs", ""
    ).strip()

    if not hgvs or len(hgvs) > 255:
        abort(404)

    password = app.config["STUDY_PASSWORD"]

    variant = get_study_variant(
        password, hgvs
    )

    if variant is None:
        abort(404)

    gene = variant["gene_symbol"]

    # Gene-level disease evidence

    diseases = get_study_gene_diseases(
        password, gene
    )

    cancer_associations = [
        row for row in diseases
        if row["cancer_types"]
    ]

    # Independent gene-level ClinGen evidence

    clingen = get_study_clingen(
        password, gene
    )

    # Variant-specific ACMG annotations

    acmg = get_study_acmg(
        password, hgvs
    )

    # Variant-specific population frequencies

    population = get_study_population(
        password, hgvs
    )

    return render_template(
        "variant.html",
        variant=variant,
        diseases=diseases,
        cancer_associations=cancer_associations,
        clingen=clingen,
        acmg=acmg,
        population=population
    )


# ==========================================
# GENOMIC SEQUENCE IMAGE ROUTE
# ==========================================

@app.route("/variant-image")
def variant_image():

    if not app.config["STUDY_MODE"]:
        abort(404)

    hgvs = request.args.get(
        "hgvs", ""
    ).strip()

    if not hgvs or len(hgvs) > 255:
        abort(404)

    variant = get_study_variant(
        app.config["STUDY_PASSWORD"],
        hgvs
    )

    if variant is None:
        abort(404)

    filename = variant["image_filename"]

    if not filename:
        abort(404)

    if Path(filename).name != filename:
        abort(404)

    if not filename.lower().endswith(".svg"):
        abort(404)

    response = send_from_directory(
        IMAGE_DIR,
        filename,
        mimetype="image/svg+xml",
        as_attachment=(
            request.args.get("download") == "1"
        )
    )

    response.headers["Cache-Control"] = (
        "private, no-store"
    )

    response.headers["X-Content-Type-Options"] = (
        "nosniff"
    )

    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; sandbox"
    )

    return response


# ==========================================
# INFORMATION PAGES
# ==========================================

@app.route("/about")
def about():

    return render_template("about.html")


@app.route("/help")
def help_page():

    return render_template("help.html")


@app.route("/contact")
def contact_page():
    return render_template("contact.html")


@app.route("/api")
def api_page():

    return render_template("api.html")


# ==========================================
# PUBLIC REST API
# ==========================================

@app.route("/api/genes")
def api_genes():

    genes = get_genes(
        app.config["DB_PASSWORD"]
    )

    return jsonify({
        "count": len(genes),
        "genes": genes
    })


@app.route("/api/genes/<gene>")
def api_gene(gene):

    password = app.config["DB_PASSWORD"]

    gene = gene.strip().upper()

    profile = get_gene_profile(
        password, gene
    )

    if profile is None:

        return jsonify({
            "error": "Gene not found",
            "gene": gene
        }), 404

    proteins = get_gene_proteins(
        password, gene
    )

    page = max(
        1,
        request.args.get(
            "page", 1, type=int
        )
    )

    query = request.args.get(
        "q", ""
    ).strip()[:255]

    counts = public_gene_counts(
        password,
        gene,
        query
    )

    total = sum(
        row["total"]
        for row in counts
    )

    total_pages = math.ceil(
        total / PAGE_SIZE
    )

    page = min(
        page,
        max(1, total_pages)
    )

    results = search_gene(
        password,
        gene,
        page=page,
        page_size=PAGE_SIZE,
        query=query
    )

    return jsonify({
        "gene": gene,
        "profile": profile,
        "protein_count": len(proteins),
        "proteins": proteins,
        "count": len(results),
        "total_variants": total,
        "page": page,
        "page_size": PAGE_SIZE,
        "total_pages": total_pages,
        "query": query,
        "results": results
    })


@app.route("/api/statistics")
def api_statistics():

    return jsonify(
        get_statistics(
            app.config["DB_PASSWORD"]
        )
    )


# ==========================================
# START APPLICATION
# ==========================================


from science_preview import science
app.register_blueprint(science)

from brca1_case import cases
app.register_blueprint(cases)


from cancer_explorer import cancer
app.register_blueprint(cancer)


from literature_explorer import literature
app.register_blueprint(literature)

from original_research import research
app.register_blueprint(research)


from classification_explorer import classification
app.register_blueprint(classification)


from genome_explorer import genome
app.register_blueprint(genome)

from protein_explorer import protein
app.register_blueprint(protein)

from molecular_explorer import molecular
app.register_blueprint(molecular)

from coordinate_explorer import coordinates

app.register_blueprint(coordinates)

from variant_molecular_explorer import variant_molecular

app.register_blueprint(variant_molecular)

from disease_network import disease_network

app.register_blueprint(disease_network)

from site_navigation import install_navigation

from http_compression import install_http_compression
install_http_compression(app)

install_navigation(app)

if __name__ == "__main__":

    app.config["DB_PASSWORD"] = getpass(
        "Public MySQL password: "
    )

    app.config["STUDY_MODE"] = (
        "--study" in sys.argv
    )

    if app.config["STUDY_MODE"]:

        app.config["STUDY_PASSWORD"] = getpass(
            "Study MySQL password: "
        )

        print("Research study mode enabled.")

    else:

        print("Public reference mode enabled.")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
