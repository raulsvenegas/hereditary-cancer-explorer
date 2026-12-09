"""Public AlphaFold Molecular Explorer powered by MySQL."""

import gzip
import hashlib

from statistics import mean

from flask import (
    Blueprint,
    current_app,
    request,
    render_template_string,
    abort
)

from db import fetch_rows


molecular = Blueprint("molecular", __name__)

MODEL_VERSION = 6


def query(sql, params=()):

    return fetch_rows(
        current_app.config["DB_PASSWORD"],
        sql,
        params,
        study=False
    )


# ==========================================
# 2. COMPLETE PUBLIC MODEL CATALOGUE
# ==========================================

def get_catalogue():

    return query("""
        SELECT
            p.gene_symbol,
            p.protein_name,
            u.protein_length,
            m.uniprot_accession,
            m.model_id,
            m.model_version,
            m.coverage_type,
            m.fragment_number,
            m.canonical_start,
            m.canonical_end,
            m.residue_count
        FROM alphafold_models m

        JOIN uniprot_references u
            ON m.uniprot_accession =
               u.uniprot_accession

        JOIN uniprot_proteins p
            ON m.uniprot_accession =
               p.uniprot_accession

        WHERE m.model_version = %s
          AND p.reviewed = 1

        ORDER BY
            p.gene_symbol,
            m.uniprot_accession,
            m.fragment_number
    """, (MODEL_VERSION,))


# ==========================================
# 3. LOAD SELECTED PDB FROM MYSQL
# ==========================================

def load_model(selected, genes, proteins, models):

    symbol = selected["gene_symbol"]
    accession = selected["uniprot_accession"]
    model_id = selected["model_id"]
    version = selected["model_version"]

    records = query("""
        SELECT
            m.*,
            u.amino_acid_sequence,
            u.protein_length,
            u.sequence_sha256 AS reference_hash
        FROM alphafold_models m

        JOIN uniprot_references u
            ON m.uniprot_accession =
               u.uniprot_accession

        WHERE m.model_id = %s
          AND m.model_version = %s
          AND m.uniprot_accession = %s
    """, (model_id, version, accession))

    if len(records) != 1:

        raise ValueError("Selected structure unavailable.")

    record = records[0]

    if record["validation_status"] not in {
        "EXACT_SEQUENCE_AND_RESIDUE_MATCH",
        "EXACT_FRAGMENT_SEQUENCE_MATCH"
    }:

        raise ValueError("Structure is not validated.")

    pdb_bytes = gzip.decompress(
        bytes(record["pdb_gzip"])
    )

    if (
        hashlib.sha256(pdb_bytes).hexdigest()
        != record["pdb_sha256"]
    ):

        raise ValueError("PDB integrity failure.")

    pdb = pdb_bytes.decode("ascii")

    sequence = record["amino_acid_sequence"]

    length = record["protein_length"]

    start = record["canonical_start"]
    end = record["canonical_end"]

    if (
        len(sequence) != length
        or not 1 <= start <= end <= length
        or hashlib.sha256(
            sequence.encode("ascii")
        ).hexdigest() != record["reference_hash"]
        or record["sequence_sha256"]
            != record["reference_hash"]
    ):

        raise ValueError("Sequence integrity failure.")


    # ======================================
    # 4. CANONICAL AND MODEL COORDINATES
    # ======================================

    rows = query("""
        SELECT
            model_position,
            canonical_position,
            chain_id,
            amino_acid,
            residue_name,
            x, y, z,
            plddt,
            confidence_category
        FROM alphafold_residues
        WHERE model_id = %s
          AND model_version = %s
        ORDER BY model_position
    """, (model_id, version))

    if (
        not rows
        or len(rows) != record["residue_count"]
        or len(rows) != end-start+1
    ):

        raise ValueError("Structural residue count mismatch.")

    residues = []

    for i, row in enumerate(rows):

        canonical = start + i

        if (
            row["canonical_position"] != canonical
            or row["model_position"]
                != record["model_position_start"] + i
            or row["amino_acid"]
                != sequence[canonical-1]
        ):

            raise ValueError("Residue mapping mismatch.")

        residues.append(dict(
            position=canonical,
            model_position=row["model_position"],
            chain=row["chain_id"],
            amino_acid=row["amino_acid"],
            residue_name=row["residue_name"],
            x=float(row["x"]),
            y=float(row["y"]),
            z=float(row["z"]),
            plddt=float(row["plddt"]),
            confidence_category=row["confidence_category"]
        ))

    observed = "".join(
        row["amino_acid"] for row in residues
    )

    if (
        hashlib.sha256(
            observed.encode("ascii")
        ).hexdigest()
        != record["fragment_sequence_sha256"]
    ):

        raise ValueError("Model sequence hash mismatch.")

    if (
        residues[-1]["model_position"]
        != record["model_position_end"]
    ):

        raise ValueError("Model numbering mismatch.")

    residue_map = {
        row["position"]: row
        for row in residues
    }


    # ======================================
    # 5. FUNCTIONAL FEATURES IN THIS MODEL
    # ======================================

    features = query("""
        SELECT
            feature_rank,
            feature_type,
            description,
            position_start,
            position_end
        FROM uniprot_features

        WHERE uniprot_accession = %s
          AND canonical_exact = 1
          AND sequence_reference IS NULL
          AND feature_type IN (
              'Domain',
              'Zinc finger',
              'DNA binding',
              'Motif',
              'Region',
              'Binding site',
              'Active site'
          )

        ORDER BY
            feature_type,
            position_start
    """, (accession,))

    domains = []

    for feature in features:

        a = feature["position_start"]
        b = feature["position_end"]

        if (
            a is None
            or b is None
            or not 1 <= a <= b <= length
        ):

            raise ValueError("Invalid functional coordinates.")

        # Keep only the intersection with the model.

        covered_start = max(a, start)
        covered_end = min(b, end)

        if covered_start > covered_end:
            continue

        partial = (
            covered_start != a
            or covered_end != b
        )

        label = (
            feature["description"]
            or feature["feature_type"]
        )

        if partial:

            label += (
                f" [partial coverage; "
                f"full feature {a}-{b}]"
            )

        confidence = mean(
            residue_map[pos]["plddt"]
            for pos in range(
                covered_start,
                covered_end+1
            )
        )

        domains.append(dict(
            feature_rank=feature["feature_rank"],
            feature_type=feature["feature_type"],
            label=label,
            original_start=a,
            original_end=b,
            position_start=covered_start,
            position_end=covered_end,
            partial=partial,
            mean_plddt=round(confidence, 2)
        ))


    # ======================================
    # 6. BUILD VIEWER MODEL
    # ======================================

    return dict(
        symbol=symbol,
        accession=accession,
        model_id=model_id,
        protein_name=selected["protein_name"],
        genes=genes,
        proteins=proteins,
        models=models,
        length=length,
        residue_count=len(residues),
        canonical_start=start,
        canonical_end=end,
        coverage_type=record["coverage_type"],
        coverage_percentage=round(
            100 * len(residues) / length, 2
        ),
        coverage_x=round(
            10 + (start-1)/length*980, 4
        ),
        coverage_width=round(
            len(residues)/length*980, 4
        ),
        default_position=(
            605 if symbol == "RECQL4"
            and start <= 605 <= end
            else start
        ),
        summary=dict(
            alphafold_model=model_id,
            alphafold_version=version
        ),
        pdb=pdb,
        residues=residues,
        domains=domains,
        mean_plddt=round(
            mean(r["plddt"] for r in residues), 2
        )
    )


# ==========================================
# 7. FLASK ROUTE
# ==========================================



# HCE MOLECULAR PAYLOAD 125.2.3

def hce_payload_cache():

    from collections import OrderedDict
    from threading import Lock

    return current_app.extensions.setdefault(
        "hce_molecular_payload_cache",
        (OrderedDict(), Lock())
    )


def hce_payload_bytes(model):

    import hashlib

    payload = current_app.json.dumps(
        {
            "gene": model["symbol"],
            "accession": model["accession"],
            "model": model["model_id"],
            "version": model["summary"]["alphafold_version"],
            "pdb": model["pdb"],
            "residues": model["residues"],
            "domains": model["domains"]
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False
    ).encode("utf-8")

    digest = hashlib.sha256(payload).hexdigest()

    key = (
        model["symbol"],
        model["accession"],
        model["model_id"],
        digest
    )

    return key, payload


def hce_store_payload(key, payload):

    cache, lock = hce_payload_cache()

    maximum_bytes = 16 * 1024 * 1024

    if len(payload) > maximum_bytes:
        return

    with lock:

        cache[key] = payload
        cache.move_to_end(key)

        while (
            len(cache) > 8
            or sum(len(v) for v in cache.values())
                > maximum_bytes
        ):
            cache.popitem(last=False)


def hce_prepare_payload(model):

    from flask import url_for

    key, payload = hce_payload_bytes(model)

    hce_store_payload(key, payload)

    return url_for(
        ".hce_reference_payload",
        digest=key[3],
        gene=key[0],
        accession=key[1],
        model=key[2]
    )


@molecular.get("/api/molecular-reference/<digest>")
def hce_reference_payload(digest):

    import re

    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        abort(404)

    symbol = request.args.get("gene", "")
    accession = request.args.get("accession", "")
    model_id = request.args.get("model", "")

    if (
        not symbol or len(symbol) > 30
        or not accession or len(accession) > 30
        or not model_id or len(model_id) > 100
    ):
        abort(404)

    key = (symbol, accession, model_id, digest)

    cache, lock = hce_payload_cache()

    with lock:

        payload = cache.get(key)

        if payload is not None:
            cache.move_to_end(key)

    # Reconstruct validated public data after cache eviction
    # or when using a different application worker.

    if payload is None:

        catalogue = get_catalogue()

        genes = sorted({
            row["gene_symbol"]
            for row in catalogue
        })

        gene_models = [
            row for row in catalogue
            if row["gene_symbol"] == symbol
        ]

        proteins = sorted({
            row["uniprot_accession"]
            for row in gene_models
        })

        models = [
            row for row in gene_models
            if row["uniprot_accession"] == accession
        ]

        selected = next(
            (
                row for row in models
                if row["model_id"] == model_id
            ),
            None
        )

        if selected is None:
            abort(404)

        try:

            model = load_model(
                selected,
                genes,
                proteins,
                models
            )

            verified_key, payload = hce_payload_bytes(model)

        except (OSError, EOFError, ValueError, KeyError, TypeError):

            abort(503, description="Invalid structural reference.")

        if verified_key != key:
            abort(404)

        hce_store_payload(key, payload)

    response = current_app.response_class(
        payload,
        mimetype="application/json"
    )

    if current_app.config.get("STUDY_MODE", False):

        response.headers["Cache-Control"] = "private, no-store"

        response.headers["Referrer-Policy"] = "no-referrer"

        response.headers["X-Robots-Tag"] = "noindex, nofollow"

    else:

        response.headers["Cache-Control"] = (
            "public, max-age=31536000, immutable"
        )

        response.set_etag(digest)

        response.make_conditional(request)

    return response



@molecular.get("/molecular")
def explorer():

    catalogue = get_catalogue()

    if not catalogue:

        abort(503, description="Model catalogue unavailable.")

    genes = sorted({
        row["gene_symbol"]
        for row in catalogue
    })

    symbol = request.args.get(
        "gene", "RECQL4"
    ).strip().upper()

    if symbol not in genes:

        abort(404, description="Gene not found.")

    gene_models = [
        row for row in catalogue
        if row["gene_symbol"] == symbol
    ]

    proteins = sorted({
        row["uniprot_accession"]
        for row in gene_models
    })

    accession = request.args.get(
        "accession", proteins[0]
    ).strip().upper()

    if accession not in proteins:

        abort(400, description="Invalid protein selection.")

    models = [
        row for row in gene_models
        if row["uniprot_accession"] == accession
    ]

    model_id = request.args.get(
        "model", models[0]["model_id"]
    ).strip()

    selected = next(
        (
            row for row in models
            if row["model_id"] == model_id
        ),
        None
    )

    if selected is None:

        abort(400, description="Invalid structural model.")

    try:

        model = load_model(
            selected,
            genes,
            proteins,
            models
        )

    except (OSError, EOFError, ValueError, KeyError, TypeError):

        current_app.logger.exception(
            "Invalid molecular structure reference"
        )

        abort(503, description="Invalid structural reference.")

    model['payload_url'] = hce_prepare_payload(model)

    return render_template_string(
        TEMPLATE,
        m=model
    )

TEMPLATE = '<!doctype html>\n<html lang="en">\n\n<head>\n\n<meta charset="utf-8">\n\n<meta name="viewport"\ncontent="width=device-width, initial-scale=1">\n\n<title>\nMolecular Explorer | Hereditary Cancer Explorer\n</title>\n\n<script src="{{ url_for(\'static\', filename=\'vendor/3Dmol-min.js\') }}"></script>\n\n<style>\n\n:root{\n    --navy:#103747;\n    --teal:#087f83;\n    --bg:#f2f6fa;\n    --line:#dce5eb;\n}\n\n*{box-sizing:border-box;}\n\nbody{\n    margin:0;\n    background:var(--bg);\n    color:#203746;\n    font:15px/1.5 Arial,sans-serif;\n}\n\nheader{\n    background:var(--navy);\n    color:white;\n    padding:25px 5%;\n}\n\nheader h1{margin:0;}\n\nheader a{\n    color:#9ce5dd;\n    margin-right:18px;\n}\n\nmain{\n    max-width:1450px;\n    margin:auto;\n    padding:24px;\n}\n\nh2,h3{\n    color:var(--navy);\n    margin-top:0;\n}\n\na{color:var(--teal);}\n\n.panel,.metric{\n    background:white;\n    padding:20px;\n    border:1px solid var(--line);\n    border-radius:13px;\n    margin-bottom:16px;\n}\n\n.metrics{\n    display:grid;\n    grid-template-columns:\n        repeat(auto-fit,minmax(170px,1fr));\n    gap:12px;\n}\n\n.metric strong{\n    display:block;\n    color:var(--teal);\n    font-size:26px;\n}\n\n.workspace{\n    display:grid;\n    grid-template-columns:minmax(0,3fr) minmax(240px,1fr);\n    gap:16px;\n}\n\n@media(max-width:900px){\n    .workspace{\n        grid-template-columns:1fr;\n    }\n}\n\n#viewer{\n    position:relative;\n    height:560px;\n    width:100%;\n    border:1px solid var(--line);\n    border-radius:10px;\n    overflow:hidden;\n    background:#ffffff;\n}\n\n#viewer:fullscreen{\n    height:100vh;\n    width:100vw;\n}\n\n.controls{\n    display:flex;\n    flex-wrap:wrap;\n    gap:8px;\n    margin:12px 0;\n    align-items:center;\n}\n\nbutton,select,input{\n    border:1px solid var(--line);\n    padding:9px;\n    border-radius:7px;\n    font:inherit;\n}\n\nbutton{\n    background:var(--teal);\n    color:white;\n    cursor:pointer;\n}\n\ninput[type=number]{width:100px;}\n\nselect{\n    max-width:100%;\n    background:white;\n}\n\nbutton:hover{background:#09666a;}\n\n.legend{\n    display:flex;\n    flex-wrap:wrap;\n    gap:16px;\n    margin:15px 0;\n    font-size:13px;\n}\n\n.swatch{\n    width:13px;\n    height:13px;\n    display:inline-block;\n    border-radius:3px;\n}\n\n.muted{color:#647987;}\n\n.info{\n    padding:12px;\n    background:#f0f6f7;\n    border-radius:8px;\n    overflow-wrap:anywhere;\n}\n\ntable{\n    width:100%;\n    border-collapse:collapse;\n}\n\nth,td{\n    padding:10px;\n    border-bottom:1px solid var(--line);\n    text-align:left;\n}\n\nth{background:#e5f1f1;}\n\n.table-wrap{overflow:auto;}\n\n.small{font-size:13px;}\n\n#error{\n    color:#9b3232;\n    font-weight:bold;\n}\n\n</style>\n\n</head>\n\n<body>\n\n<header>\n\n<h1>3D Molecular Explorer</h1>\n\n<p>Hereditary Cancer Explorer | AlphaFold DB</p>\n\n<a href="/">Home</a>\n\n<a href="/genome?gene={{ m.symbol }}">\nGenome Explorer\n</a>\n\n<a href="/protein?gene={{ m.symbol }}&accession={{ m.accession }}">\nProtein Domain Viewer\n</a>\n\n{% if request.args.get(\'origin_protein\')\n      and request.args.get(\'origin_position\') %}\n\n<a href="{{ url_for(\n    \'coordinates.explorer\',\n    gene=m.symbol,\n    accession=m.accession,\n    protein=request.args.get(\'origin_protein\'),\n    position=request.args.get(\'origin_position\')\n) }}#residue-result">\n    Return to original residue mapping\n</a>\n\n{% endif %}\n\n<a href="{{ url_for(\n    \'coordinates.explorer\',\n    gene=m.symbol,\n    accession=m.accession\n) }}">\n    Protein Coordinate Mapper\n</a>\n\n\n</header>\n\n\n<main>\n\n<section class="panel">\n\n\n<h2>{{ m.symbol }} — Molecular structure</h2>\n\n<form method="get" action="/molecular">\n\n<div class="controls">\n\n<div>\n<label for="gene">Gene</label><br>\n\n<select name="gene" id="gene"\nonchange="document.getElementById(\'accession\').disabled=true;document.getElementById(\'modelSelect\').disabled=true;this.form.submit()">\n\n{% for gene in m.genes %}\n\n<option value="{{ gene }}"\n{% if gene == m.symbol %}selected{% endif %}>\n{{ gene }}\n</option>\n\n{% endfor %}\n\n</select>\n</div>\n\n<div>\n<label for="accession">Protein</label><br>\n\n<select name="accession" id="accession"\nonchange="document.getElementById(\'modelSelect\').disabled=true;this.form.submit()">\n\n{% for accession in m.proteins %}\n\n<option value="{{ accession }}"\n{% if accession == m.accession %}selected{% endif %}>\n{{ accession }}\n</option>\n\n{% endfor %}\n\n</select>\n</div>\n\n<div>\n<label for="modelSelect">Structural model</label><br>\n\n<select name="model" id="modelSelect"\nonchange="this.form.submit()">\n\n{% for model in m.models %}\n\n<option value="{{ model.model_id }}"\n{% if model.model_id == m.model_id %}selected{% endif %}>\n\n{{ model.model_id }} |\n{{ model.canonical_start }}-{{ model.canonical_end }}\n\n</option>\n\n{% endfor %}\n\n</select>\n</div>\n\n<button type="submit">Update viewer</button>\n\n</div>\n\n</form>\n\n<p class="muted">\n\n{{ m.protein_name }}\n\n</p>\n\n<p>\n<strong>{{ m.coverage_type }}</strong> |\nCanonical positions:\n{{ m.canonical_start }}-{{ m.canonical_end }}\nof {{ m.length }} aa\n</p>\n\n<svg viewBox="0 0 1000 68"\nstyle="width:100%;display:block">\n\n<rect x="10" y="12"\nwidth="980" height="22"\nrx="5" fill="#dce5eb"/>\n\n<rect x="{{ m.coverage_x }}" y="12"\nwidth="{{ m.coverage_width }}" height="22"\nrx="4" fill="#087f83"/>\n\n<text x="10" y="51" font-size="12">\n1\n</text>\n\n<text x="990" y="51" font-size="12"\ntext-anchor="end">\n{{ m.length }} aa\n</text>\n\n</svg>\n\n<p class="muted">\n\nSelected model coverage:\n{{ m.coverage_percentage }}% of the reference sequence.\n\n{% if m.coverage_type == \'Fragment\' %}\n\nThis is an independently predicted fragment.\nOverlapping models are not combined into a single\nfull-length structure.\n\n{% endif %}\n\n</p>\n\n\n<p>\n\n<a href="https://alphafold.ebi.ac.uk/entry/{{ m.accession }}"\ntarget="_blank" rel="noopener noreferrer">\nAlphaFold reference\n</a>\n\n</p>\n\n<p class="muted">\n\nPredicted structure ·\n{{ m.summary.alphafold_model }} ·\nVersion {{ m.summary.alphafold_version }} ·\nValidated MySQL public reference\n\n</p>\n\n</section>\n\n\n<div class="metrics">\n\n<div class="metric">\n<strong>{{ m.accession }}</strong>\nUniProt accession\n</div>\n\n<div class="metric">\n<strong>{{ m.residue_count }}</strong>\nValidated residues\n</div>\n\n<div class="metric">\n<strong>100%</strong>\nModel sequence identity\n</div>\n\n<div class="metric">\n<strong>{{ m.mean_plddt }}</strong>\nMean pLDDT\n</div>\n\n</div>\n\n\n<div class="workspace">\n\n<section class="panel">\n\n<h2>Interactive molecular structure</h2>\n\n<div class="controls">\n\n<select id="representation"\nonchange="restyle()">\n\n<option value="cartoon">Cartoon</option>\n<option value="stick">Sticks</option>\n<option value="sphere">Spheres</option>\n\n</select>\n\n<select id="colorMode"\nonchange="restyle()">\n\n<option value="confidence">AlphaFold confidence</option>\n<option value="domains">Functional domains</option>\n<option value="spectrum">Sequence spectrum</option>\n\n</select>\n\n<button onclick="resetView()">Reset view</button>\n\n<button onclick="toggleSpin()">Rotate / Stop</button>\n\n<button onclick="fullscreen()">Fullscreen</button>\n\n</div>\n\n<div id="viewer"></div>\n\n<p id="error" role="alert"></p>\n\n<p class="muted small">\n\nDrag to rotate. Scroll to zoom.\nSelect a residue or feature to inspect its location.\n\n</p>\n\n<p id="colorExplanation"\nclass="muted small"></p>\n\n<div class="legend" id="confidenceLegend">\n\n<span>\n<i class="swatch" style="background:#0053d6"></i>\nVery high (90–100)\n</span>\n\n<span>\n<i class="swatch" style="background:#65cbf3"></i>\nConfident (70–&lt;90)\n</span>\n\n<span>\n<i class="swatch" style="background:#ffdb13"></i>\nLow (50–&lt;70)\n</span>\n\n<span>\n<i class="swatch" style="background:#ff7d45"></i>\nVery low (&lt;50)\n</span>\n\n</div>\n\n</section>\n\n\n<aside class="panel">\n\n<h3>Residue inspector</h3>\n\n<label for="position">\nAmino acid position\n</label>\n\n<div class="controls">\n\n<input type="number" id="position"\nmin="{{ m.canonical_start }}"\nmax="{{ m.canonical_end }}"\nstep="1" value="{{ m.default_position }}">\n\n<button onclick="selectResidue()">\nLocate\n</button>\n\n</div>\n\n<div id="residueInfo" class="info">\n\nSelect a residue to inspect its confidence\nand overlapping annotations.\n\n</div>\n\n<hr>\n\n<h3>Functional feature</h3>\n\n<select id="domainSelect">\n\n{% for d in m.domains %}\n\n<option value="{{ loop.index0 }}">\n\n{{ d.label }} ({{ d.position_start }}–{{ d.position_end }})\n\n</option>\n\n{% endfor %}\n\n</select>\n\n<div class="controls">\n\n<button onclick="selectDomain()">\nHighlight feature\n</button>\n\n</div>\n\n<div id="domainInfo" class="info">\n\nSelect a functional feature.\n\n</div>\n\n</aside>\n\n</div>\n\n\n<section class="panel">\n\n<h2>Functional features and structural confidence</h2>\n\n<div class="table-wrap">\n\n<table>\n\n<thead>\n\n<tr>\n<th>Feature</th>\n<th>Description</th>\n<th>Covered start</th>\n<th>Covered end</th>\n<th>Mean pLDDT (covered residues)</th>\n<th>Structure</th>\n</tr>\n\n</thead>\n\n<tbody>\n\n{% for d in m.domains %}\n\n<tr>\n\n<td>{{ d.feature_type }}</td>\n<td>{{ d.label }}</td>\n<td>{{ d.position_start }}</td>\n<td>{{ d.position_end }}</td>\n<td>{{ d.mean_plddt }}</td>\n\n<td>\n\n<button onclick="selectDomain({{ loop.index0 }})">\nLocate in 3D\n</button>\n\n</td>\n\n</tr>\n\n{% endfor %}\n\n</tbody>\n\n</table>\n\n</div>\n\n</section>\n\n\n<section class="panel">\n\n<h3>Scientific interpretation</h3>\n\n<p>\n\nThe structure is a computational prediction,\nnot an experimentally determined structure.\n\npLDDT measures local prediction confidence,\nnot variant pathogenicity or biological function.\n\n</p>\n\n<p class="muted">\n\nSequence correspondence is validated against UniProt.\nPrivate study variants are not loaded in this viewer.\n\n</p>\n\n<p class="small">\n\nData sources: AlphaFold DB and UniProtKB.\nMolecular visualization powered by 3Dmol.js.\n\n</p>\n\n</section>\n\n</main>\n\n\n<script>\n\n// ==========================================\n// 6. VALIDATED PUBLIC DATA\n// ==========================================\n\n\nlet pdb = "";\nlet residues = [];\nlet domains = [];\n\nlet residueMap = new Map();\nlet modelResidueMap = new Map();\n\nconst palette = [\n    "#087f83",\n    "#6483bc",\n    "#b85065",\n    "#d49b36",\n    "#8d70a8",\n    "#749b89"\n];\n\nlet viewer = null;\nlet spinning = false;\nlet selectedResidue = null;\nlet selectedDomain = null;\n\nconst element = id => document.getElementById(id);\n\n\n// ==========================================\n// 7. CONFIDENCE COLORS\n// ==========================================\n\nfunction confidenceColor(score){\n\n    if(score >= 90) return "#0053d6";\n\n    if(score >= 70) return "#65cbf3";\n\n    if(score >= 50) return "#ffdb13";\n\n    return "#ff7d45";\n}\n\n\nfunction confidenceCategory(score){\n\n    if(score >= 90) return "Very high";\n\n    if(score >= 70) return "Confident";\n\n    if(score >= 50) return "Low";\n\n    return "Very low";\n}\n\n\nfunction positions(a,b){\n\n    return residues\n        .filter(r => r.position >= a && r.position <= b)\n        .map(r => r.model_position);\n}\n\n\n// ==========================================\n// 8. MOLECULAR REPRESENTATION\n// ==========================================\n\nfunction restyle(){\n\n    if(!viewer) return;\n\n    viewer.removeAllLabels();\n\n    const representation =\n        element("representation").value;\n\n    const mode =\n        element("colorMode").value;\n\n    element("confidenceLegend").style.display =\n        mode === "confidence" ? "flex" : "none";\n\n    element("colorExplanation").textContent =\n        mode === "domains"\n        ? "Functional feature colors. Pink indicates the selected feature."\n        : mode === "spectrum"\n        ? "Sequence spectrum: blue at the N-terminus and red at the C-terminus."\n        : "Colors indicate local AlphaFold prediction confidence. Pink marks selections.";\n\n    let style = {};\n\n    if(mode === "spectrum"){\n\n        style.colorfunc = atom => {\n\n            const r = modelResidueMap.get(\n                Number(atom.resi)\n            );\n\n            if(!r) return "#aab5bc";\n\n            const length = {{ m.length|tojson }};\n\n            const t = (\n                (r.position-1)\n                / Math.max(1,length-1)\n            );\n\n            const red = Math.round(255*t);\n\n            const blue = Math.round(255*(1-t));\n\n            const green = Math.round(\n                255*(1-Math.abs(2*t-1))\n            );\n\n            return "#" + [red,green,blue]\n                .map(v=>v.toString(16).padStart(2,"0"))\n                .join("");\n        };\n\n    }else if(mode === "domains"){\n\n        style.color = "#c5cdd1";\n\n    }else{\n\n        style.colorfunc = atom => {\n\n            const r = modelResidueMap.get(\n                Number(atom.resi)\n            );\n\n            return r\n                ? confidenceColor(r.plddt)\n                : "#aab5bc";\n        };\n    }\n\n    viewer.setStyle(\n        {},\n        {[representation]:style}\n    );\n\n    if(mode === "domains"){\n\n        const primary = domains.filter(\n            d => ["Domain","Zinc finger","DNA binding"]\n                .includes(d.feature_type)\n        );\n\n        primary.forEach((d,i)=>{\n\n            viewer.setStyle(\n                {\n                    resi:positions(\n                        d.position_start,\n                        d.position_end\n                    )\n                },\n                {\n                    [representation]:{\n                        color:palette[i % palette.length]\n                    }\n                }\n            );\n        });\n    }\n\n    if(selectedDomain !== null){\n\n        const d = domains[selectedDomain];\n\n        viewer.setStyle(\n            {\n                resi:positions(\n                    d.position_start,\n                    d.position_end\n                )\n            },\n            {\n                [representation]:{\n                    color:"#b85065"\n                }\n            }\n        );\n    }\n\n    if(selectedResidue !== null){\n\n        const r = residueMap.get(selectedResidue);\n\n        viewer.addStyle(\n            {\n                resi:r.model_position,\n                atom:"CA"\n            },\n            {\n                sphere:{\n                    color:"#b85065",\n                    radius:1.6\n                }\n            }\n        );\n\n        viewer.addLabel(\n            r.residue_name + " " + r.position,\n            {\n                position:{\n                    x:r.x,\n                    y:r.y,\n                    z:r.z\n                },\n                backgroundColor:"#103747",\n                fontColor:"white",\n                fontSize:12,\n                inFront:true\n            }\n        );\n    }\n\n    viewer.render();\n}\n\n\n// ==========================================\n// 9. RESIDUE INSPECTOR\n// ==========================================\n\nfunction selectResidue(position){\n\n    if(!viewer) return;\n\n    const n = Number(\n        position ?? element("position").value\n    );\n\n    const r = residueMap.get(n);\n\n    if(!Number.isInteger(n) || !r){\n\n        element("residueInfo").textContent =\n            "Residue is outside the selected model coverage.";\n\n        return;\n    }\n\n    selectedResidue = n;\n    selectedDomain = null;\n\n    element("position").value = n;\n\n    const overlapping = domains.filter(\n        d => d.position_start <= n\n          && d.position_end >= n\n    );\n\n    element("residueInfo").textContent = [\n        r.residue_name + " (" + r.amino_acid + ") " + n,\n        "PDB residue: " + r.model_position,\n        "pLDDT: " + r.plddt.toFixed(2),\n        confidenceCategory(r.plddt),\n        "Features: " + (\n            overlapping.map(d=>d.label).join("; ")\n            || "None in selected feature categories"\n        )\n    ].join(" | ");\n\n    element("domainInfo").textContent =\n        "Select a functional feature.";\n\n    restyle();\n\n    viewer.zoomTo({resi:r.model_position},500);\n\n    viewer.render();\n}\n\n\n// ==========================================\n// 10. FUNCTIONAL FEATURE SELECTION\n// ==========================================\n\nfunction selectDomain(index){\n\n    if(!viewer) return;\n\n    const i = Number(\n        index ?? element("domainSelect").value\n    );\n\n    const d = domains[i];\n\n    if(!d) return;\n\n    selectedDomain = i;\n    selectedResidue = null;\n\n    element("domainSelect").value = i;\n\n    element("domainInfo").textContent = [\n        d.label,\n        d.position_start + "–" + d.position_end,\n        "Mean pLDDT: " + d.mean_plddt.toFixed(2)\n    ].join(" | ");\n\n    element("residueInfo").textContent =\n        "Select a residue to inspect.";\n\n    restyle();\n\n    viewer.zoomTo(\n        {\n            resi:positions(\n                d.position_start,\n                d.position_end\n            )\n        },\n        500\n    );\n\n    viewer.render();\n}\n\n\n// ==========================================\n// 11. VIEWER CONTROLS\n// ==========================================\n\nfunction resetView(){\n\n    if(!viewer) return;\n\n    viewer.spin(false);\n\n    spinning = false;\n\n    selectedResidue = null;\n\n    selectedDomain = null;\n\n    element("residueInfo").textContent =\n        "Select a residue to inspect.";\n\n    element("domainInfo").textContent =\n        "Select a functional feature.";\n\n    restyle();\n\n    viewer.zoomTo();\n\n    viewer.render();\n}\n\n\nfunction toggleSpin(){\n\n    if(!viewer) return;\n\n    spinning = !spinning;\n\n    viewer.spin(spinning ? "y" : false);\n}\n\n\nasync function fullscreen(){\n\n    if(document.fullscreenElement){\n\n        await document.exitFullscreen();\n\n    }else{\n\n        await element("viewer").requestFullscreen();\n    }\n}\n\n\ndocument.addEventListener(\n    "fullscreenchange",\n    ()=>{\n\n        if(viewer){\n\n            viewer.resize();\n            viewer.render();\n        }\n    }\n);\n\n\n// ==========================================\n// 12. INITIALIZE 3D VIEWER\n// ==========================================\n\n\nconst hceMolecularReady = (async () => {\n\ntry{\n\n    const response = await fetch(\n        {{ m.payload_url|tojson }},\n        {credentials: "same-origin"}\n    );\n\n    if (!response.ok) {\n        throw new Error(\n            "Structural reference unavailable: HTTP "\n            + response.status\n        );\n    }\n\n    const data = await response.json();\n\n    if (\n        typeof data.pdb !== "string"\n        || !Array.isArray(data.residues)\n        || !Array.isArray(data.domains)\n    ) {\n        throw new Error("Invalid structural payload.");\n    }\n\n    pdb = data.pdb;\n    residues = data.residues;\n    domains = data.domains;\n\n    residueMap = new Map(\n        residues.map(r => [r.position, r])\n    );\n\n    modelResidueMap = new Map(\n        residues.map(r => [r.model_position, r])\n    );\n\n\n\n    if(typeof $3Dmol === "undefined"){\n\n        throw new Error(\n            "Local 3Dmol.js library not loaded."\n        );\n    }\n\n    viewer = $3Dmol.createViewer(\n        element("viewer"),\n        {backgroundColor:"white"}\n    );\n\n    viewer.addModel(pdb,"pdb");\n\n    viewer.setClickable(\n        {},\n        true,\n        atom => {\n\n            const row = modelResidueMap.get(\n                Number(atom.resi)\n            );\n\n            if(row){\n\n                selectResidue(row.position);\n            }\n        }\n    );\n\n    restyle();\n\n    viewer.zoomTo();\n\n    viewer.render();\n\n    return true;\n\n}catch(error){\n\n    element("error").textContent =\n        "Molecular viewer error: " + error.message;\n\n    console.error(error);\n    return false;\n}\n})();\n\n</script>\n\n\n<script>\n\n\nasync function locateRequestedCanonicalResidue() {\n\n    if (!(await hceMolecularReady)) {\n        return;\n    }\n\n\n\n    const params = new URLSearchParams(\n        window.location.search\n    );\n\n    const raw = params.get("position");\n\n    if (raw === null) {\n        return;\n    }\n\n    if (!/^[1-9][0-9]*$/.test(raw)) {\n        return;\n    }\n\n    const position = Number(raw);\n\n    if (!Number.isSafeInteger(position)) {\n        return;\n    }\n\n    const buttons = Array.from(\n        document.querySelectorAll("button")\n    );\n\n    const locateButton = buttons.find(\n        button => button.textContent.trim() === "Locate"\n    );\n\n    if (!locateButton) {\n        console.warn("Residue locator unavailable.");\n        return;\n    }\n\n    let container = locateButton.parentElement;\n    let residueInput = null;\n\n    while (container && container !== document.body) {\n\n        const candidates = container.querySelectorAll(\n            \'input[type="number"]\'\n        );\n\n        if (candidates.length === 1) {\n            residueInput = candidates[0];\n            break;\n        }\n\n        container = container.parentElement;\n    }\n\n    if (!residueInput) {\n        console.warn("Residue input unavailable.");\n        return;\n    }\n\n    const minimum = Number(residueInput.min);\n    const maximum = Number(residueInput.max);\n\n    if (\n        !residueInput.min ||\n        !residueInput.max ||\n        position < minimum ||\n        position > maximum\n    ) {\n        console.warn(\n            "Requested residue is outside model coverage."\n        );\n        return;\n    }\n\n    residueInput.value = String(position);\n\n    if (!residueInput.checkValidity()) {\n        return;\n    }\n\n    // Reuse the original molecular residue locator.\n\n    locateButton.click();\n\n    const viewer = document.getElementById("viewer");\n\n    if (viewer) {\n\n        viewer.scrollIntoView({\n            behavior: "smooth",\n            block: "center"\n        });\n\n    }\n\n}\n\nif (document.readyState === "complete") {\n\n    locateRequestedCanonicalResidue();\n\n} else {\n\n    window.addEventListener(\n        "load",\n        locateRequestedCanonicalResidue,\n        {once: true}\n    );\n\n}\n\n</script>\n\n\n<script id="hce-clean-molecular-navigation">\n\ndocument.addEventListener("DOMContentLoaded", function () {\n\n    const globalNav = document.getElementById(\n        "hce-global-nav"\n    );\n\n    if (!globalNav) {\n        return;\n    }\n\n    const heading = document.querySelector("h1");\n    const firstSection = document.querySelector("h2");\n\n    if (!heading || !firstSection) {\n        return;\n    }\n\n    const duplicateLinks = {\n        "Home": "/",\n        "Genome Explorer": "/genome",\n        "Protein Domain Viewer": "/protein",\n        "Protein Coordinate Mapper": "/coordinates"\n    };\n\n    const root = {{ request.script_root|tojson }};\n\n    const globalLinks = Array.from(\n        globalNav.querySelectorAll("a.hce-link")\n    );\n\n    document.querySelectorAll("a[href]").forEach(link => {\n\n        if (globalNav.contains(link)) {\n            return;\n        }\n\n        // Only inspect links within the page heading.\n\n        const afterHeading = Boolean(\n            heading.compareDocumentPosition(link)\n            & Node.DOCUMENT_POSITION_FOLLOWING\n        );\n\n        const beforeSection = Boolean(\n            link.compareDocumentPosition(firstSection)\n            & Node.DOCUMENT_POSITION_FOLLOWING\n        );\n\n        if (!afterHeading || !beforeSection) {\n            return;\n        }\n\n        const label = link.textContent\n            .replace(/\\s+/g, " ")\n            .trim();\n\n        if (!Object.prototype.hasOwnProperty.call(\n            duplicateLinks, label\n        )) {\n            return;\n        }\n\n        const expectedPath = root + duplicateLinks[label];\n\n        const destination = new URL(\n            link.href,\n            window.location.href\n        );\n\n        if (\n            destination.origin !== window.location.origin\n            || destination.pathname !== expectedPath\n        ) {\n            return;\n        }\n\n        const replacement = globalLinks.find(item => {\n\n            const url = new URL(item.href);\n\n            return (\n                url.origin === window.location.origin\n                && url.pathname === expectedPath\n            );\n        });\n\n        if (!replacement) {\n            return;\n        }\n\n        // Preserve the scientific context of the\n        // original navigation link.\n\n        if (destination.search || destination.hash) {\n            replacement.href = destination.href;\n        }\n\n        // Hide only the confirmed redundant link.\n\n        link.style.setProperty(\n            "display",\n            "none",\n            "important"\n        );\n\n    });\n\n});\n\n</script>\n\n</body>\n</html>'
