
from flask import Blueprint, current_app, jsonify, request, url_for
from html import escape
from urllib.parse import urlencode
from threading import Lock
from time import monotonic

from db import fetch_rows


reference_search = Blueprint(
    "reference_search", __name__
)


def versioned(identifier, version):

    identifier = str(identifier or "")

    if version and "." not in identifier:
        return f"{identifier}.{version}"

    return identifier


def build_catalogue(password):

    catalogue = []

    def rows(sql):

        return fetch_rows(
            password,
            sql,
            study=False
        )

    def add(kind, label, description, path, params, aliases=()):

        if not label:
            return

        catalogue.append({
            "kind": kind,
            "label": str(label),
            "description": str(description or ""),
            "path": path,
            "params": params,
            "aliases": [
                str(value)
                for value in aliases
                if value
            ]
        })


    # --------------------------------------
    # Ensembl genes
    # --------------------------------------

    for row in rows("""
        SELECT gene_symbol, gene_id,
               gene_version, description
        FROM ensembl_genes
        ORDER BY gene_symbol
    """):

        gene = row["gene_symbol"]

        identifier = versioned(
            row["gene_id"],
            row["gene_version"]
        )

        add(
            "Gene",
            gene,
            row["description"],
            "/science",
            {"gene": gene},
            (identifier, row["gene_id"])
        )

        add(
            "Ensembl gene",
            identifier,
            gene + " | Genomic reference",
            "/genome",
            {"gene": gene},
            (gene, row["gene_id"])
        )


    # --------------------------------------
    # Ensembl transcripts
    # --------------------------------------

    for row in rows("""
        SELECT t.transcript_id,
               t.transcript_version,
               t.biotype,
               t.is_canonical,
               g.gene_symbol
        FROM ensembl_transcripts t
        JOIN ensembl_genes g
          ON g.gene_id = t.gene_id
        ORDER BY t.is_canonical DESC,
                 t.transcript_id
    """):

        gene = row["gene_symbol"]

        identifier = versioned(
            row["transcript_id"],
            row["transcript_version"]
        )

        description = (
            gene + " | " + str(row["biotype"])
        )

        if row["is_canonical"]:
            description += " | Canonical"

        add(
            "Transcript",
            identifier,
            description,
            "/genome",
            {
                "gene": gene,
                "transcript": row["transcript_id"]
            },
            (gene, row["transcript_id"])
        )


    # --------------------------------------
    # UniProt proteins
    # --------------------------------------

    for row in rows("""
        SELECT uniprot_accession,
               gene_symbol,
               protein_name
        FROM uniprot_proteins
        ORDER BY gene_symbol
    """):

        accession = row["uniprot_accession"]
        gene = row["gene_symbol"]

        add(
            "UniProt",
            accession,
            gene + " | " + str(row["protein_name"] or ""),
            "/protein",
            {
                "gene": gene,
                "accession": accession
            },
            (gene,)
        )


    # --------------------------------------
    # Validated Ensembl protein references
    # --------------------------------------

    for row in rows("""
        SELECT DISTINCT
               v.ensembl_protein_id,
               v.uniprot_accession,
               p.gene_symbol
        FROM ensembl_uniprot_validations v
        JOIN uniprot_proteins p
          ON p.uniprot_accession = v.uniprot_accession
        WHERE v.ensembl_protein_id IS NOT NULL
        ORDER BY v.ensembl_protein_id
    """):

        protein = row["ensembl_protein_id"]
        gene = row["gene_symbol"]
        accession = row["uniprot_accession"]

        add(
            "Ensembl protein",
            protein,
            gene + " | " + accession,
            "/coordinates",
            {
                "gene": gene,
                "protein": protein,
                "accession": accession
            },
            (
                gene,
                protein.split(".")[0],
                accession
            )
        )


    # --------------------------------------
    # AlphaFold models
    # --------------------------------------

    for row in rows("""
        SELECT DISTINCT
               m.model_id,
               m.uniprot_accession,
               m.coverage_type,
               p.gene_symbol
        FROM alphafold_models m
        JOIN uniprot_proteins p
          ON p.uniprot_accession = m.uniprot_accession
        ORDER BY m.model_id
    """):

        gene = row["gene_symbol"]
        accession = row["uniprot_accession"]

        add(
            "AlphaFold",
            row["model_id"],
            gene + " | " + str(row["coverage_type"]),
            "/molecular",
            {
                "gene": gene,
                "accession": accession,
                "model": row["model_id"]
            },
            (gene, accession)
        )


    # --------------------------------------
    # RefSeq reference catalogue
    # --------------------------------------

    for row in rows("""
        SELECT gene_symbol,
               refseq_transcript,
               refseq_protein,
               validation_status
        FROM refseq_references
        ORDER BY gene_symbol, refseq_transcript
    """):

        gene = row["gene_symbol"]
        transcript = row["refseq_transcript"]
        protein = row["refseq_protein"]

        add(
            "RefSeq",
            transcript,
            f"{gene} | {protein} | Gene reference",
            "/science",
            {"gene": gene},
            (
                gene,
                protein,
                transcript.split(".")[0],
                protein.split(".")[0] if protein else ""
            )
        )


    # --------------------------------------
    # Public disease network catalogue
    # --------------------------------------

    from disease_network import (
        load_public_data,
        build_disease_catalogue
    )

    public_data = load_public_data(password)

    if isinstance(public_data, dict):

        candidates = list(public_data.values())

    elif isinstance(public_data, (list, tuple)):

        candidates = [public_data] + list(public_data)

    else:

        candidates = []

    collections = [
        candidate
        for candidate in candidates
        if isinstance(candidate, (list, tuple))
        and candidate
        and all(
            isinstance(item, dict)
            and {
                "key", "disease_name",
                "gene_symbol", "source"
            }.issubset(item)
            for item in candidate
        )
    ]

    if len(collections) != 1:

        raise RuntimeError(
            "Public disease catalogue structure requires review"
        )

    records = [
        row for row in collections[0]
        if str(row["source"]).casefold() in {
            "clingen", "gencc"
        }
    ]

    if not records:

        raise RuntimeError(
            "Public disease records unavailable"
        )

    diseases = build_disease_catalogue(records)

    for disease in diseases.values():

        key = disease["key"]
        name = disease["name"]

        sources = ", ".join(
            sorted(disease["sources"])
        )

        aliases = [
            key,
            *sorted(disease["names"])
        ]

        if key.startswith("MONDO:"):

            aliases.append(
                key.replace(":", "_")
            )

        add(
            "Disease",
            name,
            f"{key} | {sources}",
            "/diseases",
            {
                "gene": "",
                "disease": key
            },
            aliases
        )


    # Remove exact duplicate destinations.

    unique = {}

    for item in catalogue:

        identity = (
            item["kind"],
            item["label"],
            item["path"],
            tuple(sorted(item["params"].items()))
        )

        unique.setdefault(identity, item)

    return list(unique.values())


def get_catalogue():

    cache = current_app.extensions["hce_search_cache"]

    with cache["lock"]:

        now = monotonic()

        if (
            cache["catalogue"] is not None
            and now < cache["expires"]
        ):

            return cache["catalogue"]

        catalogue = build_catalogue(
            current_app.config["DB_PASSWORD"]
        )

        cache["catalogue"] = catalogue
        cache["expires"] = monotonic() + 180

        return catalogue


def rank(item, query):

    label = item["label"].casefold()

    aliases = [
        alias.casefold()
        for alias in item["aliases"]
    ]

    description = item["description"].casefold()

    searchable = " ".join(
        [label, description, *aliases]
    )

    if label == query:
        return 0

    if query in aliases:
        return 1

    if label.startswith(query):
        return 2

    if any(alias.startswith(query) for alias in aliases):
        return 3

    if query in searchable:
        return 4

    if all(word in searchable for word in query.split()):
        return 5

    return None


@reference_search.get("/api/reference-search")
def suggest():

    query = request.args.get(
        "q", ""
    ).strip().casefold()

    if not 2 <= len(query) <= 100:

        response = jsonify({"results": []})

        response.headers["Cache-Control"] = "no-store"

        return response

    try:

        catalogue = get_catalogue()

    except Exception as error:

        current_app.logger.error(
            "Public reference search unavailable: %s",
            type(error).__name__
        )

        response = jsonify({
            "results": [],
            "error": "Reference catalogue unavailable"
        })

        response.headers["Cache-Control"] = "no-store"

        return response, 503

    matches = []

    for index, item in enumerate(catalogue):

        score = rank(item, query)

        if score is not None:

            matches.append((score, index, item))

    matches.sort(key=lambda item: (item[0], item[1]))

    results = []
    counts = {}

    for score, index, item in matches:

        kind = item["kind"]

        if counts.get(kind, 0) >= 4:
            continue

        href = (
            request.script_root
            + item["path"]
            + "?"
            + urlencode(item["params"])
        )

        results.append({
            "kind": kind,
            "label": item["label"],
            "description": item["description"],
            "href": href
        })

        counts[kind] = counts.get(kind, 0) + 1

        if len(results) >= 24:
            break

    response = jsonify({
        "results": results
    })

    response.headers["Cache-Control"] = "no-store"

    return response


def build_search_button():

    endpoint = escape(
        url_for("reference_search.suggest"),
        quote=True
    )

    return (
        '<button type="button" id="hce-search-open" '
        f'data-search-url="{endpoint}" '
        'aria-haspopup="dialog" '
        'aria-label="Search scientific references" '
        'title="Search scientific references (Ctrl+K)">'
        '<span>Search references</span>'
        '<kbd>Ctrl K</kbd>'
        '</button>'
    )


def build_search_assets():

    css = escape(
        url_for("static", filename="css/global-search.css"),
        quote=True
    )

    js = escape(
        url_for("static", filename="js/global-search.js"),
        quote=True
    )

    return (
        f'<link rel="stylesheet" href="{css}?v=1242">'
        f'<script defer src="{js}?v=1242"></script>'
    )


def install_global_search(app):

    app.extensions["hce_search_cache"] = {
        "catalogue": None,
        "expires": 0,
        "lock": Lock()
    }

    app.register_blueprint(reference_search)

