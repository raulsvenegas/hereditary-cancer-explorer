"""Public UniProt protein explorer powered by MySQL."""

from collections import defaultdict

from flask import (
    Blueprint,
    request,
    render_template_string,
    current_app,
    abort
)

from db import fetch_rows


protein = Blueprint("protein", __name__)


COLORS = {
    "Domain": "#087f83",
    "Zinc finger": "#587eb3",
    "DNA binding": "#087f83",
    "Region": "#7899ac",
    "Motif": "#d49b36",
    "Binding site": "#b85065",
    "Active site": "#b85065",
    "Site": "#8d70a8",
    "Repeat": "#749b89",
    "Coiled coil": "#659da8",
    "Transmembrane": "#496b9c",
    "Topological domain": "#8496ae",
    "Signal": "#bd984f",
    "Transit peptide": "#bd984f",
    "Helix": "#c66b75",
    "Beta strand": "#d4a34e",
    "Turn": "#8f91b8"
}


SECONDARY = {
    "Helix",
    "Beta strand",
    "Turn"
}


# ==========================================
# 2. PUBLIC MYSQL QUERIES
# ==========================================

def query(sql, params=()):

    return fetch_rows(
        current_app.config["DB_PASSWORD"],
        sql,
        params,
        study=False
    )


def get_catalogue():

    return query("""
        SELECT
            p.gene_symbol,
            p.uniprot_accession,
            p.protein_name,
            r.protein_length
        FROM uniprot_proteins p
        JOIN uniprot_references r
            ON p.uniprot_accession = r.uniprot_accession
        WHERE p.reviewed = 1
        ORDER BY
            p.gene_symbol,
            p.uniprot_accession
    """)


# ==========================================
# 3. LOAD PROTEIN REFERENCE
# ==========================================

def load_model(symbol, accession, selected, proteins):

    rows = query("""
        SELECT
            protein_length,
            sequence_version,
            entry_version,
            uniprot_release,
            validation_status
        FROM uniprot_references
        WHERE uniprot_accession = %s
    """, (accession,))

    if not rows:

        abort(404, description="Protein reference not found.")

    reference = rows[0]

    if (
        reference["validation_status"]
        != "Protein reference validated"
    ):
        abort(503, description="Reference not validated.")

    length = reference["protein_length"]

    raw = query("""
        SELECT
            feature_rank,
            feature_type,
            description,
            position_start,
            position_end,
            canonical_exact,
            sequence_reference
        FROM uniprot_features
        WHERE uniprot_accession = %s
        ORDER BY feature_rank
    """, (accession,))


    # ======================================
    # 4. SCIENTIFIC EVIDENCE
    # ======================================

    evidence_rows = query("""
        SELECT
            feature_rank,
            evidence_code,
            evidence_source,
            source_identifier
        FROM uniprot_feature_evidence
        WHERE uniprot_accession = %s
        ORDER BY feature_rank, evidence_rank
    """, (accession,))

    evidence_by_feature = defaultdict(list)

    for row in evidence_rows:

        evidence_by_feature[
            row["feature_rank"]
        ].append(row)


    # ======================================
    # 5. ENSEMBL CROSS-REFERENCES
    # ======================================

    mappings = query("""
        SELECT
            ensembl_xref_id,
            ensembl_gene_id,
            ensembl_protein_id,
            uniprot_isoform_id,
            mapping_status
        FROM uniprot_ensembl_mappings
        WHERE uniprot_accession = %s
        ORDER BY mapping_rank
    """, (accession,))


    # ======================================
    # 6. CANONICAL PROTEIN FEATURES
    # ======================================

    features = []

    for row in raw:

        kind = row["feature_type"]

        if kind not in COLORS:
            continue

        if (
            row["canonical_exact"] != 1
            or row["sequence_reference"]
        ):
            continue

        a = row["position_start"]
        b = row["position_end"]

        if (
            a is None
            or b is None
            or not 1 <= a <= b <= length
        ):
            abort(503, description="Invalid feature coordinates.")

        rank = row["feature_rank"]

        evidence = evidence_by_feature[rank]

        pmids = sorted({
            str(item["source_identifier"])
            for item in evidence
            if item["evidence_source"] == "PubMed"
            and str(item["source_identifier"]).isdigit()
        })

        codes = sorted({
            item["evidence_code"]
            for item in evidence
            if item["evidence_code"]
        })

        features.append(dict(
            id=rank,
            kind=kind,
            start=a,
            end=b,
            label=row["description"] or kind,
            color=COLORS[kind],
            evidence=len(evidence),
            evidence_codes=codes,
            pmids=pmids
        ))


    # ======================================
    # 7. FEATURE TYPE FILTERS
    # ======================================

    types = [
        kind
        for kind in COLORS
        if any(
            f["kind"] == kind
            for f in features
        )
    ]

    allowed = {"all", "secondary"} | set(types)

    if selected not in allowed:
        selected = "all"

    if selected == "all":

        shown = [
            f for f in features
            if f["kind"] not in SECONDARY
        ]

    elif selected == "secondary":

        shown = [
            f for f in features
            if f["kind"] in SECONDARY
        ]

    else:

        shown = [
            f for f in features
            if f["kind"] == selected
        ]


    # ======================================
    # 8. INTERACTIVE FEATURE TRACKS
    # ======================================

    tracks = []

    for kind in types:

        lanes = []

        for f in sorted(
            (
                f for f in shown
                if f["kind"] == kind
            ),
            key=lambda f: (f["start"], f["end"])
        ):

            lane = next(
                (
                    lane for lane in lanes
                    if lane[-1]["end"] < f["start"]
                ),
                None
            )

            if lane is None:

                lane = []
                lanes.append(lane)

            f["x"] = (
                155 + (f["start"] - 1) / length * 900
            )

            f["width"] = (
                (f["end"] - f["start"] + 1)
                / length * 900
            )

            lane.append(f)

        for i, lane in enumerate(lanes):

            tracks.append(dict(
                label=kind if i == 0 else "",
                features=lane,
                y=66 + len(tracks) * 28
            ))

    ticks = [1] + [
        round(1 + (length - 1) * i / 4)
        for i in range(1, 5)
    ]

    protein_name = next(
        p["protein_name"]
        for p in proteins
        if p["uniprot_accession"] == accession
    )

    return dict(
        symbol=symbol,
        accession=accession,
        protein_name=protein_name,
        proteins=proteins,
        length=length,
        release=reference["uniprot_release"],
        version=reference["sequence_version"],
        total=len(raw),
        functional=sum(
            f["kind"] not in SECONDARY
            for f in features
        ),
        shown=shown,
        types=types,
        selected=selected,
        tracks=tracks,
        height=100 + len(tracks) * 28,
        ticks=[
            dict(
                n=n,
                x=155 + (n-1) / length * 900
            )
            for n in ticks
        ],
        natural=sum(
            f["feature_type"] == "Natural variant"
            for f in raw
        ),
        evidence_total=len(evidence_rows),
        mappings=mappings
    )


# ==========================================
# 9. FLASK ROUTE
# ==========================================

@protein.get("/protein")
def explorer():

    catalogue = get_catalogue()

    if not catalogue:

        abort(503, description="Protein catalogue unavailable.")

    genes = sorted({
        p["gene_symbol"]
        for p in catalogue
    })

    symbol = request.args.get(
        "gene", "RECQL4"
    ).strip().upper()

    if symbol not in genes:

        abort(404, description="Gene not found.")

    proteins = [
        p for p in catalogue
        if p["gene_symbol"] == symbol
    ]

    accession = request.args.get(
        "accession", ""
    ).strip().upper()

    if not accession:

        accession = proteins[0]["uniprot_accession"]

    if accession not in {
        p["uniprot_accession"]
        for p in proteins
    }:

        abort(
            400,
            description="Protein does not belong to selected gene."
        )

    model = load_model(
        symbol,
        accession,
        request.args.get("feature_type", "all"),
        proteins
    )

    return render_template_string(
        TEMPLATE,
        m=model,
        genes=genes
    )


TEMPLATE = '<!doctype html>\n<html lang="en">\n\n<head>\n\n<meta charset="utf-8">\n\n<meta name="viewport"\ncontent="width=device-width, initial-scale=1">\n\n<title>\nProtein Domain Viewer | Hereditary Cancer Explorer\n</title>\n\n<style>\n\n:root{\n    --navy:#103747;\n    --teal:#087f83;\n    --bg:#f2f6fa;\n    --line:#dce5eb;\n}\n\n*{\n    box-sizing:border-box;\n}\n\nbody{\n    margin:0;\n    background:var(--bg);\n    color:#203746;\n    font:15px/1.5 Arial,sans-serif;\n}\n\nheader{\n    background:var(--navy);\n    color:white;\n    padding:25px 5%;\n}\n\nheader h1{\n    margin:0;\n}\n\nheader a{\n    color:#9ce5dd;\n    margin-right:15px;\n}\n\na{\n    color:var(--teal);\n}\n\nmain{\n    max-width:1450px;\n    margin:auto;\n    padding:24px;\n}\n\n.panel,.metric{\n    background:white;\n    border:1px solid var(--line);\n    border-radius:13px;\n    padding:20px;\n    margin-bottom:16px;\n}\n\n.metrics{\n    display:grid;\n    grid-template-columns:\n        repeat(auto-fit,minmax(170px,1fr));\n    gap:12px;\n}\n\n.metric strong{\n    display:block;\n    color:var(--teal);\n    font-size:27px;\n}\n\nh2{\n    color:var(--navy);\n    margin-top:0;\n}\n\nlabel{\n    display:block;\n    font-weight:bold;\n}\n\nform{\n    display:flex;\n    gap:14px;\n    flex-wrap:wrap;\n    align-items:end;\n}\n\nselect,button{\n    padding:10px;\n    border:1px solid var(--line);\n    border-radius:8px;\n    font:inherit;\n}\n\nbutton{\n    background:var(--teal);\n    color:white;\n    cursor:pointer;\n}\n\n.muted{\n    color:#647987;\n}\n\n.plot{\n    overflow:auto;\n    background:#f8fafb;\n    border:1px solid var(--line);\n    border-radius:10px;\n    padding:10px;\n}\n\nsvg{\n    display:block;\n    width:100%;\n    min-width:650px;\n}\n\nsvg text{\n    font:12px Arial,sans-serif;\n    fill:#203746;\n}\n\nsvg a:focus rect,\nsvg a:hover rect{\n    stroke:#103747;\n    stroke-width:2;\n}\n\ntable{\n    width:100%;\n    border-collapse:collapse;\n}\n\nth,td{\n    text-align:left;\n    padding:10px;\n    border-bottom:1px solid var(--line);\n}\n\nth{\n    background:#e5f1f1;\n}\n\ntr:target{\n    background:#fff1c7;\n}\n\n.table-wrap{\n    overflow:auto;\n}\n\n</style>\n\n</head>\n\n<body>\n\n<header>\n\n<h1>Protein Domain Viewer</h1>\n\n<p>\nHereditary Cancer Explorer | UniProtKB / Swiss-Prot\n</p>\n\n<a href="/">Home</a>\n\n<a href="/genome?gene={{ m.symbol }}">\nGenome Explorer\n</a>\n\n<a href="{{ url_for(\n    \'coordinates.explorer\',\n    gene=m.symbol,\n    accession=m.accession\n) }}">\n    Protein Coordinate Mapper\n</a>\n\n<a href="/molecular?gene={{ m.symbol|urlencode }}&amp;accession={{ m.accession|urlencode }}">\n    Molecular Explorer\n</a>\n\n\n</header>\n\n\n<main>\n\n<section class="panel">\n\n<h2>Reference protein</h2>\n\n<form method="get" action="/protein">\n\n<div>\n\n<label for="gene">Gene</label>\n\n<select name="gene" id="gene"\nonchange="document.getElementById(\'accession\').disabled=true;document.getElementById(\'feature_type\').value=\'all\';this.form.submit()">\n\n{% for gene in genes %}\n\n<option {% if gene==m.symbol %}selected{% endif %}>\n{{ gene }}\n</option>\n\n{% endfor %}\n\n</select>\n\n</div>\n\n\n<div>\n\n<label for="accession">Protein</label>\n\n<select name="accession" id="accession"\nonchange="document.getElementById(\'feature_type\').value=\'all\';this.form.submit()">\n\n{% for p in m.proteins %}\n\n<option value="{{ p.uniprot_accession }}"\n{% if p.uniprot_accession==m.accession %}selected{% endif %}>\n\n{{ p.uniprot_accession }} ({{ p.protein_length }} aa)\n\n</option>\n\n{% endfor %}\n\n</select>\n\n</div>\n\n<div>\n\n<label for="feature_type">Feature type</label>\n\n<select name="feature_type" id="feature_type"\nonchange="this.form.submit()">\n\n<option value="all"\n{% if m.selected==\'all\' %}selected{% endif %}>\nAll functional features\n</option>\n\n<option value="secondary"\n{% if m.selected==\'secondary\' %}selected{% endif %}>\nSecondary structure\n</option>\n\n{% for kind in m.types %}\n\n<option {% if kind==m.selected %}selected{% endif %}>\n{{ kind }}\n</option>\n\n{% endfor %}\n\n</select>\n\n</div>\n\n<button type="submit">Update viewer</button>\n\n</form>\n\n<p>\n\n<a href="https://www.uniprot.org/uniprotkb/{{ m.accession }}/entry"\nrel="noreferrer" target="_blank">\nUniProt reference\n</a>\n\n</p>\n\n<p class="muted">\n\n{{ m.symbol }} · {{ m.accession }} · {{ m.protein_name }}\n· Release {{ m.release }}\n· Sequence version {{ m.version }}\n· MySQL public reference\n\n</p>\n\n</section>\n\n\n<div class="metrics">\n\n<div class="metric">\n<strong>{{ m.accession }}</strong>\nUniProt accession\n</div>\n\n<div class="metric">\n<strong>{{ m.length }} aa</strong>\nProtein length\n</div>\n\n<div class="metric">\n<strong>{{ m.total }}</strong>\nAll UniProt features\n</div>\n\n<div class="metric">\n<strong>{{ m.functional }}</strong>\nSelected functional annotations\n({{ m.shown|length }} shown)\n</div>\n\n<div class="metric">\n<strong>{{ m.evidence_total }}</strong>\nScientific evidence records\n</div>\n\n</div>\n\n\n<section class="panel">\n\n<h2>Interactive protein architecture</h2>\n\n<p class="muted">\n\nCanonical entry sequence ·\n1-based inclusive amino acid coordinates.\nFeature bars preserve interval widths.\n\n</p>\n\n<label for="zoom">Zoom</label>\n\n<input id="zoom" type="range"\nmin="1" max="5" step="0.5" value="1"\noninput="document.getElementById(\'map\').style.width=(this.value*100)+\'%\'">\n\n<button type="button"\nonclick="document.getElementById(\'zoom\').value=1;document.getElementById(\'map\').style.width=\'100%\';document.getElementById(\'plot\').scrollLeft=0">\n\nReset view\n\n</button>\n\n\n<div class="plot" id="plot">\n\n<svg id="map"\nviewBox="0 0 1100 {{ m.height }}"\nrole="img"\naria-label="Protein functional feature tracks">\n\n<rect x="155" y="18"\nwidth="900" height="16"\nrx="4" fill="#b9c9d0"/>\n\n\n{% for tick in m.ticks %}\n\n<path d="M{{ tick.x }} 34 v5"\nstroke="#8195a0"/>\n\n<text x="{{ tick.x }}" y="53"\ntext-anchor="middle">\n{{ tick.n }}\n</text>\n\n{% endfor %}\n\n\n{% for track in m.tracks %}\n\n<text x="8" y="{{ track.y+15 }}">\n{{ track.label }}\n</text>\n\n<rect x="155" y="{{ track.y }}"\nwidth="900" height="20"\nrx="3" fill="#e6edf0"/>\n\n\n{% for f in track.features %}\n\n<a href="#feature-{{ f.id }}"\naria-label="{{ f.label }}, {{ f.start }} to {{ f.end }}">\n\n<rect x="{{ f.x }}"\ny="{{ track.y }}"\nwidth="{{ f.width }}"\nheight="20"\nfill="{{ f.color }}">\n\n<title>\n{{ f.label }} | {{ f.start }}-{{ f.end }} aa\n</title>\n\n</rect>\n\n</a>\n\n{% endfor %}\n\n{% endfor %}\n\n</svg>\n\n</div>\n\n\n<p class="muted">\n\nHover over a feature for details.\nClick a feature to jump to its table row.\nScroll horizontally at high zoom.\n\n</p>\n\n<p>\n\n{{ m.natural }} UniProt natural variant annotations\nare not plotted here.\n\nPrivate study variants are not loaded\nor mapped in this viewer.\n\n</p>\n\n</section>\n\n\n<section class="panel">\n\n<h2>Functional feature details</h2>\n\n<div class="table-wrap">\n\n<table>\n\n<thead>\n\n<tr>\n<th>Type</th>\n<th>Description</th>\n<th>Start</th>\n<th>End</th>\n<th>Length (aa)</th>\n<th>Evidence records</th>\n</tr>\n\n</thead>\n\n<tbody>\n\n{% for f in m.shown %}\n\n<tr id="feature-{{ f.id }}">\n\n<td>{{ f.kind }}</td>\n<td>{{ f.label }}</td>\n<td>{{ f.start }}</td>\n<td>{{ f.end }}</td>\n<td>{{ f.end-f.start+1 }}</td>\n<td>\n\n{{ f.evidence }}\n\n{% if f.evidence_codes or f.pmids %}\n\n<details>\n\n<summary>View evidence</summary>\n\n{% for code in f.evidence_codes %}\n<div>{{ code }}</div>\n{% endfor %}\n\n{% for pmid in f.pmids %}\n\n<div>\n<a href="https://pubmed.ncbi.nlm.nih.gov/{{ pmid }}/"\ntarget="_blank" rel="noopener noreferrer">\nPubMed {{ pmid }}\n</a>\n</div>\n\n{% endfor %}\n\n</details>\n\n{% endif %}\n\n</td>\n\n</tr>\n\n{% else %}\n\n<tr>\n<td colspan="6">\nNo matching features.\n</td>\n</tr>\n\n{% endfor %}\n\n</tbody>\n\n</table>\n\n</div>\n\n</section>\n\n\n<section class="panel">\n\n<h2>Ensembl cross-references</h2>\n\n<p class="muted">\n\n{{ m.mappings|length }} annotated cross-references.\nSequence identity has not yet been verified.\n\n</p>\n\n<div class="table-wrap">\n\n<table>\n\n<thead>\n\n<tr>\n<th>Transcript cross-reference</th>\n<th>Ensembl protein</th>\n<th>Ensembl gene</th>\n<th>UniProt isoform</th>\n<th>Validation status</th>\n</tr>\n\n</thead>\n\n<tbody>\n\n{% for x in m.mappings %}\n\n<tr>\n\n<td>\n<a href="https://www.ensembl.org/Homo_sapiens/Transcript/Summary?t={{ x.ensembl_xref_id|urlencode }}"\ntarget="_blank" rel="noopener noreferrer">\n\n{{ x.ensembl_xref_id }}\n\n</a>\n\n<a href="{{ url_for(\n    \'coordinates.explorer\',\n    gene=m.symbol,\n    accession=m.accession,\n    transcript=x.ensembl_xref_id\n) }}">\n    Map residues\n</a>\n\n</td>\n\n<td>{{ x.ensembl_protein_id or \'—\' }}</td>\n<td>{{ x.ensembl_gene_id or \'—\' }}</td>\n<td>{{ x.uniprot_isoform_id or \'Not specified\' }}</td>\n<td>{{ x.mapping_status }}</td>\n\n</tr>\n\n{% else %}\n\n<tr>\n<td colspan="5">No Ensembl cross-references.</td>\n</tr>\n\n{% endfor %}\n\n</tbody>\n\n</table>\n\n</div>\n\n</section>\n\n<p class="muted">\n\nResearch and education only.\nFeature overlap alone does not establish pathogenicity.\n\n</p>\n\n</main>\n\n</body>\n\n</html>'
