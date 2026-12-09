
"""Step 112: connect validated protein coordinates to AlphaFold."""

from flask import (
    Blueprint,
    current_app,
    request,
    render_template_string,
    abort
)

from db import fetch_rows


coordinates = Blueprint("coordinates", __name__)


# ==========================================
# 1. PUBLIC DATABASE ACCESS
# ==========================================

def query(sql, params=()):

    return fetch_rows(
        current_app.config["DB_PASSWORD"],
        sql,
        params,
        study=False
    )


# ==========================================
# 2. VALIDATED PROTEIN CATALOGUE
# ==========================================

def get_catalogue():

    return query("""
        SELECT
            p.gene_symbol,
            v.uniprot_accession,
            v.ensembl_transcript_id,
            v.ensembl_protein_id,
            v.uniprot_isoform_id,
            v.local_status,
            v.local_transcript_id,
            v.gene_version_status,
            v.isoform_status,
            v.preliminary_genomic_eligible,
            v.map_id,
            m.mapping_method,
            m.isoform_length,
            m.canonical_length,
            m.mapping_coverage,
            m.mapped_residues,
            m.unmapped_residues

        FROM ensembl_uniprot_validations v

        JOIN protein_coordinate_maps m
            ON v.map_id = m.map_id
            AND v.uniprot_accession =
                m.uniprot_accession

        JOIN uniprot_proteins p
            ON v.uniprot_accession =
                p.uniprot_accession

        WHERE m.validation_status = 'PASS'
          AND v.ensembl_release = 116
          AND v.uniprot_release = '2026_04'

        ORDER BY
            p.gene_symbol,
            v.uniprot_accession,
            v.ensembl_transcript_id
    """)


# ==========================================
# 3. MAP INDIVIDUAL PROTEIN RESIDUES
# ==========================================

def map_residue(selected, position):

    records = query("""
        SELECT
            isoform_position,
            isoform_amino_acid,
            canonical_position,
            canonical_amino_acid,
            mapping_status,
            feature_id

        FROM protein_residue_mappings

        WHERE map_id = %s
          AND isoform_position = %s

    """, (
        selected["map_id"],
        position
    ))

    if len(records) != 1:
        abort(503, description="Residue mapping unavailable.")

    residue = records[0]

    if residue["mapping_status"] == "ALTERNATIVE_SEGMENT":

        return residue, []

    if (
        residue["mapping_status"] != "EXACT_RESIDUE_MAPPING"
        or residue["canonical_position"] is None
        or residue["canonical_amino_acid"]
            != residue["isoform_amino_acid"]
    ):

        abort(503, description="Invalid residue correspondence.")

    # Retrieve every structural model covering
    # the validated canonical residue.

    models = query("""
        SELECT
            m.model_id,
            m.model_version,
            m.coverage_type,
            m.canonical_start,
            m.canonical_end,
            r.model_position,
            r.canonical_position,
            r.amino_acid,
            r.plddt,
            r.confidence_category

        FROM alphafold_models m

        JOIN alphafold_residues r
            ON m.model_id = r.model_id
            AND m.model_version = r.model_version

        WHERE m.uniprot_accession = %s
          AND m.model_version = 6
          AND r.canonical_position = %s
          AND r.amino_acid = %s

        ORDER BY
            r.plddt DESC,
            m.model_id

    """, (
        selected["uniprot_accession"],
        residue["canonical_position"],
        residue["canonical_amino_acid"]
    ))

    if not models:
        abort(503, description="Structural coverage unavailable.")

    return residue, models


# ==========================================
# 4. FIND REPRESENTATIVE ISOFORM POSITIONS
# ==========================================

def get_examples(map_id):

    records = query("""
        SELECT
            MIN(
                CASE
                    WHEN mapping_status =
                        'EXACT_RESIDUE_MAPPING'
                    AND isoform_position <>
                        canonical_position
                    THEN isoform_position
                END
            ) AS shifted_position,

            MIN(
                CASE
                    WHEN mapping_status =
                        'ALTERNATIVE_SEGMENT'
                    THEN isoform_position
                END
            ) AS alternative_position

        FROM protein_residue_mappings
        WHERE map_id = %s

    """, (map_id,))

    return records[0]


# ==========================================
# 5. FLASK ROUTE
# ==========================================

@coordinates.get("/coordinates")
def explorer():

    catalogue = get_catalogue()

    if not catalogue:
        abort(503, description="Protein catalogue unavailable.")

    genes = sorted({
        row["gene_symbol"]
        for row in catalogue
    })

    gene = request.args.get(
        "gene", "BRCA2"
    ).strip().upper()

    if gene not in genes:
        abort(404, description="Gene not found.")

    references = [
        row
        for row in catalogue
        if row["gene_symbol"] == gene
    ]

    # Preserve the incoming scientific reference.

    requested_accession = request.args.get(
        "accession", ""
    ).strip().upper()

    requested_transcript = request.args.get(
        "transcript", ""
    ).strip()

    local_transcript = request.args.get(
        "local_transcript", ""
    ).strip()

    requested_protein = request.args.get(
        "protein", ""
    ).strip()

    candidates = references[:]

    if requested_accession:

        candidates = [
            row for row in candidates
            if row["uniprot_accession"]
                == requested_accession
        ]

    if requested_transcript:

        candidates = [
            row for row in candidates
            if row["ensembl_transcript_id"]
                == requested_transcript
        ]

    if local_transcript:

        candidates = [
            row for row in candidates
            if row["local_transcript_id"]
                == local_transcript
            and row["local_status"]
                != "LOCAL_TRANSCRIPT_MISSING"
        ]

    if requested_protein:

        candidates = [
            row for row in candidates
            if row["ensembl_protein_id"]
                == requested_protein
        ]

    if not candidates:

        return render_template_string(
            NO_MAPPING_TEMPLATE,
            gene=gene,
            reference=(
                local_transcript
                or requested_transcript
                or requested_protein
                or requested_accession
            )
        ), 404

    # Do not silently switch between different
    # proteins when a transcript was requested.

    if (
        (requested_transcript or local_transcript)
        and len(candidates) != 1
    ):

        abort(
            409,
            description=(
                "Multiple validated protein references. "
                "Select a specific protein."
            )
        )

    # Prefer a canonical sequence when opening
    # the mapper from a protein-level explorer.

    if requested_accession and not (
        requested_transcript
        or local_transcript
        or requested_protein
    ):

        candidates.sort(
            key=lambda row: (
                row["map_id"] != row["uniprot_accession"],
                row["ensembl_transcript_id"]
            )
        )

    selected = candidates[0]

    raw_position = request.args.get("position", "1")

    try:

        position = int(raw_position)

    except ValueError:

        abort(400, description="Invalid amino acid position.")

    if not 1 <= position <= selected["isoform_length"]:

        abort(
            400,
            description="Position outside selected sequence."
        )

    residue, models = map_residue(
        selected,
        position
    )

    examples = get_examples(
        selected["map_id"]
    )

    return render_template_string(
        TEMPLATE,
        genes=genes,
        gene=gene,
        references=references,
        selected=selected,
        position=position,
        residue=residue,
        models=models,
        examples=examples,
        total_mappings=len(catalogue)
    )


# ==========================================
# 6. HTML INTERFACE
# ==========================================

TEMPLATE = '\n<!DOCTYPE html>\n<html lang="en">\n\n<head>\n<meta charset="UTF-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n\n<title>Protein Coordinate Mapper</title>\n\n<style>\n\n* {box-sizing:border-box}\n\nhtml {\n    scroll-behavior:smooth;\n}\n\n#residue-result {\n    scroll-margin-top:24px;\n}\n\nbody {\n    margin:0;\n    background:#f0f5f7;\n    color:#173747;\n    font-family:Arial,sans-serif;\n    line-height:1.5;\n}\n\nheader {\n    background:#103747;\n    color:white;\n    padding:28px 5%;\n}\n\nheader h1 {\n    margin:8px 0;\n}\n\nnav a {\n    color:white;\n    margin-right:20px;\n}\n\nmain {\n    max-width:1500px;\n    margin:auto;\n    padding:25px 4%;\n}\n\n.card {\n    background:white;\n    border:1px solid #dce5e9;\n    border-radius:12px;\n    padding:22px;\n    margin-bottom:18px;\n}\n\n.grid {\n    display:grid;\n    grid-template-columns:\n        repeat(auto-fit,minmax(210px,1fr));\n    gap:15px;\n}\n\n.metric {\n    background:#f4f9fa;\n    border-radius:8px;\n    padding:16px;\n}\n\n.metric strong {\n    display:block;\n    font-size:26px;\n    color:#087f83;\n}\n\nlabel {\n    display:block;\n    font-weight:bold;\n    margin-bottom:6px;\n}\n\nselect,input {\n    width:100%;\n    padding:11px;\n    border:1px solid #c6d5dc;\n    border-radius:6px;\n    background:white;\n    color:#173747;\n}\n\nbutton,.button {\n    display:inline-block;\n    padding:11px 17px;\n    background:#087f83;\n    color:white;\n    border:0;\n    border-radius:6px;\n    cursor:pointer;\n    text-decoration:none;\n}\n\na {\n    color:#087f83;\n}\n\n.notice {\n    background:#e8f5f3;\n    border-left:4px solid #087f83;\n    padding:15px;\n    margin:16px 0;\n}\n\n.warning {\n    background:#fff4df;\n    border-left:4px solid #d9a64e;\n    padding:15px;\n    margin:16px 0;\n}\n\n.muted {\n    color:#627985;\n    font-size:14px;\n}\n\n.mapping {\n    display:flex;\n    align-items:center;\n    justify-content:center;\n    gap:18px;\n    flex-wrap:wrap;\n}\n\n.residue {\n    text-align:center;\n    background:#e8f5f3;\n    border:1px solid #c4e3de;\n    padding:20px;\n    min-width:190px;\n    border-radius:10px;\n}\n\n.residue strong {\n    display:block;\n    color:#087f83;\n    font-size:32px;\n}\n\n.arrow {\n    font-size:30px;\n    color:#087f83;\n}\n\n.table-scroll {\n    overflow-x:auto;\n}\n\ntable {\n    border-collapse:collapse;\n    width:100%;\n    font-size:14px;\n}\n\nth,td {\n    text-align:left;\n    padding:12px;\n    border-bottom:1px solid #e1e9ed;\n}\n\nth {\n    background:#f0f5f7;\n}\n\nh2 {\n    margin-top:0;\n}\n\n</style>\n</head>\n\n<body>\n\n<header>\n\n<nav>\n    <a href="/">Home</a>\n    \n{% if selected.local_transcript_id\n      and selected.local_status != \'LOCAL_TRANSCRIPT_MISSING\' %}\n\n<a href="/genome?gene={{ gene|urlencode }}&amp;transcript={{ selected.local_transcript_id|urlencode }}&amp;scope=transcript">\n    Genome Explorer — local transcript\n</a>\n\n{% else %}\n\n<a href="/genome?gene={{ gene|urlencode }}">\n    Genome Explorer — gene overview\n</a>\n\n{% endif %}\n\n    <a href="/protein?gene={{ gene }}&amp;accession={{ selected.uniprot_accession }}">\n        Protein Explorer\n    </a>\n</nav>\n\n<h1>Protein Coordinate Mapper</h1>\n\n<p>\n    Ensembl → UniProt isoforms → Canonical sequence → AlphaFold\n</p>\n\n</header>\n\n<main>\n\n<div class="card">\n\n<h2>Validated reference catalogue</h2>\n\n<div class="grid">\n\n    <div class="metric">\n        <strong>{{ genes|length }}</strong>\n        Genes\n    </div>\n\n    <div class="metric">\n        <strong>{{ total_mappings }}</strong>\n        Validated cross-references\n    </div>\n\n    <div class="metric">\n        <strong>116</strong>\n        Ensembl release\n    </div>\n\n    <div class="metric">\n        <strong>2026_04</strong>\n        UniProt release\n    </div>\n\n</div>\n</div>\n\n<div class="card">\n\n<h2>Select a protein reference</h2>\n\n<form method="get"\naction="{{ url_for(\'coordinates.explorer\') }}"\nonsubmit="this.action=this.action.split(\'#\')[0]+\'#residue-result\'">\n\n<div class="grid">\n\n<div>\n<label for="gene">Gene</label>\n\n<select name="gene" id="gene"\nonchange="document.getElementById(\'protein\').disabled=true;document.getElementById(\'position\').disabled=true;this.form.submit()">\n\n{% for item in genes %}\n\n<option value="{{ item }}"\n{% if item == gene %}selected{% endif %}>\n{{ item }}\n</option>\n\n{% endfor %}\n</select>\n</div>\n\n<div>\n\n<label for="protein">Ensembl transcript / protein</label>\n\n<select name="protein" id="protein"\nonchange="document.getElementById(\'position\').disabled=true;this.form.submit()">\n\n{% for item in references %}\n\n<option value="{{ item.ensembl_protein_id }}"\n{% if item.ensembl_protein_id == selected.ensembl_protein_id %}\nselected\n{% endif %}>\n\n{{ item.ensembl_transcript_id }} |\n{{ item.uniprot_isoform_id or item.uniprot_accession }}\n\n</option>\n\n{% endfor %}\n\n</select>\n</div>\n\n<div>\n\n<label for="position">Protein amino acid position</label>\n\n<input type="number"\nname="position"\nid="position"\nmin="1"\nmax="{{ selected.isoform_length }}"\nstep="1"\nrequired\nvalue="{{ position }}">\n\n</div>\n</div>\n\n<br>\n\n<button type="submit">Map amino acid</button>\n\n</form>\n\n{% if examples.shifted_position %}\n\n<p>\n    <a href="{{ url_for(\'coordinates.explorer\',\n        gene=gene,\n        protein=selected.ensembl_protein_id,\n        position=examples.shifted_position) }}#residue-result">\n        Test a shifted isoform position\n    </a>\n</p>\n\n{% endif %}\n\n{% if examples.alternative_position %}\n\n<p>\n    <a href="{{ url_for(\'coordinates.explorer\',\n        gene=gene,\n        protein=selected.ensembl_protein_id,\n        position=examples.alternative_position) }}#residue-result">\n        Test an isoform-specific residue\n    </a>\n</p>\n\n{% endif %}\n\n</div>\n\n<div class="card">\n\n<h2>Reference validation</h2>\n\n<div class="grid">\n\n<div>\n    <label>Ensembl transcript (UniProt xref)</label>\n    {{ selected.ensembl_transcript_id }}\n</div>\n\n<div>\n    <label>Ensembl protein</label>\n    {{ selected.ensembl_protein_id }}\n</div>\n\n<div>\n    <label>UniProt reference</label>\n    {{ selected.uniprot_isoform_id\n       or selected.uniprot_accession }}\n</div>\n\n<div>\n    <label>Canonical accession</label>\n    {{ selected.uniprot_accession }}\n</div>\n\n<div>\n    <label>Isoform length</label>\n    {{ selected.isoform_length }} aa\n</div>\n\n<div>\n    <label>Canonical length</label>\n    {{ selected.canonical_length }} aa\n</div>\n\n<div>\n    <label>Coordinate mapping coverage</label>\n    {{ "%.2f"|format(selected.mapping_coverage) }}%\n</div>\n\n<div>\n    <label>Mapping method</label>\n    {{ selected.mapping_method }}\n</div>\n\n</div>\n\n<div class="notice">\n\n<strong>Protein sequence validation:</strong>\n{{ selected.isoform_status }}\n\n</div>\n\n{% if selected.local_status == "LOCAL_TRANSCRIPT_MISSING" %}\n\n<div class="warning">\n\nThe referenced transcript is not included in\nthe local genomic reference catalogue.\n\nProtein coordinates can be mapped, but genomic\ncoordinates must not be transferred automatically.\n\n</div>\n\n{% elif selected.local_status == "LOCAL_TRANSCRIPT_VERSION_DIFFERS" %}\n\n<div class="warning">\n\nTranscript version differs from the local reference:\n\n<br>\n\nExternal: {{ selected.ensembl_transcript_id }}\n\n<br>\n\nLocal: {{ selected.local_transcript_id }}\n\n<br>\n\nProtein sequence identity does not establish\ngenomic coordinate equivalence.\n\n</div>\n\n{% else %}\n\n<p class="muted">\n\nLocal transcript and protein versions match.\nVariant-level genomic validation is still required.\n\n</p>\n\n{% endif %}\n\n<p class="muted">\nGene version audit: {{ selected.gene_version_status }}\n</p>\n\n</div>\n\n<div class="card" id="residue-result">\n\n<h2>Residue correspondence</h2>\n\n<div class="mapping">\n\n<div class="residue">\n\n    Ensembl / UniProt reference\n\n    <strong>\n        {{ residue.isoform_amino_acid }}{{ residue.isoform_position }}\n    </strong>\n\n    {{ selected.uniprot_isoform_id\n       or selected.uniprot_accession }}\n\n</div>\n\n<div class="arrow">→</div>\n\n<div class="residue">\n\n    UniProt canonical\n\n    {% if residue.canonical_position is not none %}\n\n    <strong>\n        {{ residue.canonical_amino_acid }}{{ residue.canonical_position }}\n    </strong>\n\n    {{ selected.uniprot_accession }}\n\n    {% else %}\n\n    <strong>Not mapped</strong>\n\n    Isoform-specific segment\n\n    {% endif %}\n\n</div>\n\n</div>\n\n{% if residue.mapping_status == "EXACT_RESIDUE_MAPPING" %}\n\n<div class="notice">\n\n<strong>EXACT_RESIDUE_MAPPING</strong>\n\n<br>\n\nValidated amino acid identity and canonical\ncoordinate correspondence.\n\n</div>\n\n{% else %}\n\n<div class="warning">\n\n<strong>ALTERNATIVE_SEGMENT</strong>\n\n<br>\n\nThis residue belongs to a modified isoform segment.\nNo automatic canonical coordinate has been assigned.\n\n<br>\n\nUniProt feature: {{ residue.feature_id }}\n\n</div>\n\n{% endif %}\n\n</div>\n\n{% if models %}\n\n<div class="card">\n\n<h2>Available AlphaFold structures</h2>\n\n<p>\n\nCanonical residue:\n\n<strong>\n{{ residue.canonical_amino_acid }}{{ residue.canonical_position }}\n</strong>\n\n</p>\n\n<p class="muted">\n\nModels are ordered by local residue pLDDT.\nThis does not rank overall structural quality.\n\n</p>\n\n<div class="table-scroll">\n\n<table>\n\n<thead>\n\n<tr>\n    <th>Model</th>\n    <th>Coverage</th>\n    <th>PDB position</th>\n    <th>pLDDT</th>\n    <th>Confidence</th>\n    <th>Structure</th>\n</tr>\n\n</thead>\n\n<tbody>\n\n{% for model in models %}\n\n<tr>\n\n<td>\n    {{ model.model_id }}\n    <br>\n    <span class="muted">{{ model.coverage_type }}</span>\n</td>\n\n<td>\n    {{ model.canonical_start }}–\n    {{ model.canonical_end }}\n</td>\n\n<td>{{ model.model_position }}</td>\n\n<td>{{ "%.2f"|format(model.plddt) }}</td>\n\n<td>{{ model.confidence_category }}</td>\n\n<td>\n\n<a class="button"\nhref="/molecular?gene={{ gene }}&amp;accession={{ selected.uniprot_accession }}&amp;model={{ model.model_id }}&amp;position={{ residue.canonical_position }}&amp;origin_protein={{ selected.ensembl_protein_id|urlencode }}&amp;origin_position={{ residue.isoform_position }}">\n\nOpen 3D\n\n</a>\n\n</td>\n\n</tr>\n\n{% endfor %}\n\n</tbody>\n\n</table>\n</div>\n\n<div class="notice">\n\nOpen 3D to automatically locate canonical residue\n\n<strong>{{ residue.canonical_position }}</strong>\n\nin the selected structural model.\n\n</div>\n\n</div>\n\n{% endif %}\n\n<div class="card">\n\n<h2>Scientific interpretation</h2>\n\n<p class="muted">\n\nThis tool uses validated public reference sequences\nand curated UniProt alternative sequence annotations.\n\nAlphaFold structures represent predicted reference\nproteins, not experimentally determined mutant\nstructures.\n\nSequence mapping and structural confidence alone\ndo not establish variant pathogenicity.\n\nNo private study records are accessed.\n\n</p>\n\n</div>\n\n</main>\n</body>\n</html>\n'


NO_MAPPING_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>

<meta charset="UTF-8">
<title>Reference mapping unavailable</title>

<style>
body {
    margin:0;
    background:#f0f5f7;
    font-family:Arial,sans-serif;
    color:#173747;
}
main {
    max-width:850px;
    margin:60px auto;
    padding:30px;
    background:white;
    border:1px solid #dce5e9;
    border-radius:12px;
}
.warning {
    background:#fff4df;
    border-left:4px solid #d9a64e;
    padding:16px;
}
a {
    color:#087f83;
}
</style>

</head>

<body>
<main>

<h1>Validated protein mapping unavailable</h1>

<p>Gene: <strong>{{ gene }}</strong></p>

<p>Requested reference:
<strong>{{ reference }}</strong></p>

<div class="warning">

No validated protein correspondence was found
for this exact reference.

A different transcript or protein has not been
selected automatically.

</div>

<p>
<a href="/genome?gene={{ gene|urlencode }}">
    Return to Genome Explorer
</a>
</p>

<p>
<a href="{{ url_for('coordinates.explorer', gene=gene) }}">
    Browse available validated protein references
</a>
</p>

</main>
</body>
</html>
"""
