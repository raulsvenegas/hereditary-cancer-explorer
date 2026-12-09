
"""Private study variant molecular explorer."""

from collections import defaultdict

from flask import (
    Blueprint,
    current_app,
    request,
    render_template_string,
    make_response,
    abort
)

from db import get_connection, get_study_connection

from validate_study_structural_mapping import (
    query,
    verify_database,
    parse_json
)

from study_structure_mapping_final import (
    validate_variant,
    build_public_catalogue
)

from study_truncation_analysis import analyse_truncation

from study_splicing_analysis import (
    analyse_splicing,
    splice_terms
)


variant_molecular = Blueprint(
    "variant_molecular",
    __name__
)


# ==========================================
# 1. AMINO ACID PROPERTIES
# ==========================================

AMINO_ACIDS = {
    "A": ("Alanine", "Nonpolar", "Neutral"),
    "C": ("Cysteine", "Polar", "Neutral"),
    "D": ("Aspartic acid", "Acidic", "Negative"),
    "E": ("Glutamic acid", "Acidic", "Negative"),
    "F": ("Phenylalanine", "Aromatic", "Neutral"),
    "G": ("Glycine", "Small, flexible", "Neutral"),
    "H": ("Histidine", "Basic, aromatic", "pH-dependent"),
    "I": ("Isoleucine", "Nonpolar", "Neutral"),
    "K": ("Lysine", "Basic", "Positive"),
    "L": ("Leucine", "Nonpolar", "Neutral"),
    "M": ("Methionine", "Nonpolar", "Neutral"),
    "N": ("Asparagine", "Polar", "Neutral"),
    "P": ("Proline", "Conformationally restricted", "Neutral"),
    "Q": ("Glutamine", "Polar", "Neutral"),
    "R": ("Arginine", "Basic", "Positive"),
    "S": ("Serine", "Polar", "Neutral"),
    "T": ("Threonine", "Polar", "Neutral"),
    "V": ("Valine", "Nonpolar", "Neutral"),
    "W": ("Tryptophan", "Aromatic", "Neutral"),
    "Y": ("Tyrosine", "Aromatic, polar", "Neutral")
}


# ==========================================
# 2. PRIVATE STUDY ACCESS
# ==========================================

def get_study_catalogue(connection):

    return query(connection, """
        SELECT
            study_hgvs,
            gene_symbol,
            clinvar_classification,
            franklin_classification,
            resolution_status

        FROM study_web_catalog_cache

        ORDER BY gene_symbol, study_hgvs
    """)


def get_preferred_annotation(connection, hgvs):

    snapshots = query(connection, """
        SELECT DISTINCT source_sha256
        FROM study_vep_variants
    """)

    if len(snapshots) != 1:
        abort(
            503,
            description="VEP snapshot review required."
        )

    rows = query(connection, """
        SELECT
            t.source_sha256,
            t.study_hgvs,
            t.transcript_number,
            t.gene_symbol,
            t.transcript_id,
            t.protein_id,
            t.hgvsc,
            t.hgvsp,
            t.amino_acids,
            t.protein_start,
            t.protein_end,
            t.consequence_terms,
            t.exact_study_transcript,
            t.preferred_annotation,
            t.sift_prediction,
            t.sift_score,
            t.polyphen_prediction,
            t.polyphen_score,

            v.genomic_match,
            v.matched_protein_change,
            v.validation_status,

            c.gene_symbol AS catalogue_gene,
            c.resolution_status

        FROM study_vep_transcripts t

        JOIN study_vep_variants v
            ON t.source_sha256 = v.source_sha256
            AND t.study_hgvs = v.study_hgvs

        JOIN study_web_catalog_cache c
            ON t.study_hgvs = c.study_hgvs

        WHERE t.study_hgvs = %s
          AND t.source_sha256 = %s
          AND t.preferred_annotation = 1
          AND t.exact_study_transcript = 1

    """, (
        hgvs,
        snapshots[0]["source_sha256"]
    ))

    if len(rows) == 1:
        return rows[0], "AVAILABLE"

    if not rows:
        return None, "NO_CONFIRMED_STUDY_TRANSCRIPT"

    return None, "AMBIGUOUS_STUDY_ANNOTATION"


# ==========================================
# 3. PUBLIC FUNCTIONAL ANNOTATIONS
# ==========================================

def get_functional_features(
    connection,
    accession,
    position
):

    return query(connection, """
        SELECT
            feature_type,
            description,
            position_start,
            position_end

        FROM uniprot_features

        WHERE uniprot_accession = %s
          AND canonical_exact = 1
          AND position_start <= %s
          AND position_end >= %s

          AND feature_type IN (
              'Domain',
              'Region',
              'Motif',
              'Binding site',
              'Active site',
              'Site',
              'DNA binding',
              'Zinc finger',
              'Repeat',
              'Coiled coil',
              'Transmembrane',
              'Helix',
              'Beta strand',
              'Turn',
              'Modified residue',
              'Disulfide bond'
          )

        ORDER BY position_start, position_end

    """, (
        accession,
        position,
        position
    ))


# ==========================================
# 4. STATUS EXPLANATIONS
# ==========================================

STATUS_TEXT = {
    "REFERENCE_CONSEQUENCE_CHECK_PASS":
        "Reference protein and predicted consequence "
        "checks passed.",

    "VEP_POSITION_REVIEW":
        "The VEP position and HGVS first changed "
        "residue differ. Additional review is required.",

    "COMPUTATIONAL_STRUCTURE_MAPPING_CANDIDATE":
        "Computational residue correspondence supported "
        "by conservative sequence alignment and unique "
        "local sequence context. Not an exact full-length "
        "protein sequence match.",

    "REFERENCE_STRUCTURE_MAPPING_PASS":
        "Validated reference residue mapping.",

    "NO_IDENTICAL_LOCAL_SEQUENCE":
        "The reference protein is not represented "
        "by an identical validated local sequence.",

    "ALTERNATIVE_REFSEQ_REFERENCE":
        "This alternative RefSeq reference requires "
        "additional sequence validation.",

    "NO_CONFIRMED_STUDY_TRANSCRIPT":
        "No confirmed original transcript annotation "
        "is currently available.",

    "AMBIGUOUS_STUDY_ANNOTATION":
        "Multiple preferred annotations require review.",

    "NON_MISSENSE_CONSEQUENCE":
        "This consequence requires a different analysis "
        "and cannot be represented as a single "
        "amino acid substitution.",

    "NO_CANONICAL_RESIDUE_EQUIVALENT":
        "This residue belongs to an isoform-specific "
        "segment without a validated canonical position."
}


# ==========================================
# 5. PRIVATE FLASK ROUTE
# ==========================================

@variant_molecular.route(
    "/study/molecular",
    methods=["GET", "POST"]
)
def explorer():

    # Never access private data in public mode.

    if not current_app.config.get("STUDY_MODE", False):
        abort(404)

    study = get_study_connection(
        current_app.config["STUDY_PASSWORD"]
    )

    selected = None
    annotation = None
    result = None
    truncation = None
    splice_result = None
    splice_status = None
    features = []
    terms = []
    status = None

    try:

        verify_database(
            study,
            "hereditary_cancer_etl"
        )

        catalogue = get_study_catalogue(study)

        requested = request.form.get(
            "hgvs", ""
        ).strip()

        if requested:

            selected = next(
                (
                    row for row in catalogue
                    if row["study_hgvs"] == requested
                ),
                None
            )

            if selected is None:
                abort(404)

            annotation, status = get_preferred_annotation(
                study,
                requested
            )

    finally:

        study.close()

    if annotation is not None:

        terms = parse_json(
            annotation["consequence_terms"]
        ) or []

        if splice_terms(terms):

            splice_status, splice_result = (
                analyse_splicing(annotation)
            )

        if (
            "missense_variant" not in terms
            and {"frameshift_variant", "stop_gained"}
                .intersection(terms)
        ):

            public = get_connection(
                current_app.config["DB_PASSWORD"]
            )

            try:

                verify_database(
                    public,
                    "hereditary_cancer_l10"
                )

                references = build_public_catalogue(public)

                index = defaultdict(list)

                for record in references:

                    key = (
                        record["gene_symbol"],
                        record["refseq_transcript"],
                        record["refseq_protein"]
                    )

                    index[key].append(record)

                status, truncation = analyse_truncation(
                    annotation,
                    index
                )

            finally:

                public.close()

        elif "missense_variant" not in terms:

            status = "NON_MISSENSE_CONSEQUENCE"

        else:

            public = get_connection(
                current_app.config["DB_PASSWORD"]
            )

            try:

                verify_database(
                    public,
                    "hereditary_cancer_l10"
                )

                references = build_public_catalogue(
                    public
                )

                index = defaultdict(list)

                for record in references:

                    key = (
                        record["gene_symbol"],
                        record["refseq_transcript"],
                        record["refseq_protein"]
                    )

                    index[key].append(record)

                status, result = validate_variant(
                    public,
                    annotation,
                    index,
                    references
                )

                if result is not None:

                    features = get_functional_features(
                        public,
                        result["uniprot_accession"],
                        result["canonical_position"]
                    )

            finally:

                public.close()

    response = make_response(
        render_template_string(
            TEMPLATE,
            catalogue=catalogue,
            selected=selected,
            annotation=annotation,
            result=result,
            truncation=truncation,
            splice_result=splice_result,
            splice_status=splice_status,
            status=status,
            status_text=STATUS_TEXT.get(
                status,
                "Additional reference review is required."
            ),
            terms=terms,
            features=features,
            amino_acids=AMINO_ACIDS
        )
    )

    response.headers["Cache-Control"] = (
        "private, no-store, max-age=0"
    )

    response.headers["Referrer-Policy"] = "no-referrer"

    response.headers["X-Robots-Tag"] = "noindex, nofollow"

    return response


# ==========================================
# 6. USER INTERFACE
# ==========================================

TEMPLATE = '\n<!DOCTYPE html>\n<html lang="en">\n\n<head>\n\n<meta charset="UTF-8">\n\n<meta name="viewport"\ncontent="width=device-width, initial-scale=1">\n\n<title>Variant Molecular Explorer</title>\n\n<style>\n\n* {box-sizing:border-box}\n\nbody {\n    margin:0;\n    background:#f0f5f7;\n    color:#173747;\n    font-family:Arial,sans-serif;\n    line-height:1.5;\n}\n\nheader {\n    padding:28px 5%;\n    background:#103747;\n    color:white;\n}\n\nheader a {\n    color:white;\n    margin-right:20px;\n}\n\nheader h1 {\n    margin:10px 0;\n}\n\nmain {\n    max-width:1450px;\n    margin:auto;\n    padding:25px 4%;\n}\n\n.card {\n    background:white;\n    border:1px solid #dce5e9;\n    border-radius:12px;\n    padding:24px;\n    margin-bottom:20px;\n}\n\n.grid {\n    display:grid;\n    grid-template-columns:\n        repeat(auto-fit,minmax(210px,1fr));\n    gap:16px;\n}\n\n.metric {\n    background:#f4f9fa;\n    padding:18px;\n    border-radius:8px;\n}\n\n.metric strong {\n    display:block;\n    color:#087f83;\n    font-size:22px;\n    overflow-wrap:anywhere;\n}\n\nlabel {\n    font-weight:bold;\n    display:block;\n    margin-bottom:8px;\n}\n\nselect {\n    width:100%;\n    padding:12px;\n    border:1px solid #c6d5dc;\n    border-radius:6px;\n    margin-bottom:14px;\n    background:white;\n    color:#173747;\n}\n\nbutton,.button {\n    display:inline-block;\n    background:#087f83;\n    border:0;\n    border-radius:6px;\n    color:white;\n    padding:11px 17px;\n    text-decoration:none;\n    cursor:pointer;\n}\n\n.muted {\n    color:#617986;\n    font-size:14px;\n}\n\n.notice {\n    background:#e8f5f3;\n    border-left:4px solid #087f83;\n    padding:15px;\n    margin:16px 0;\n}\n\n.warning {\n    background:#fff4df;\n    border-left:4px solid #d9a64e;\n    padding:15px;\n    margin:16px 0;\n}\n\n.substitution {\n    display:flex;\n    align-items:center;\n    justify-content:center;\n    gap:24px;\n    flex-wrap:wrap;\n}\n\n.amino {\n    min-width:235px;\n    padding:25px;\n    border-radius:12px;\n    text-align:center;\n}\n\n.original {\n    background:#e8f5f3;\n    border:1px solid #c4e3de;\n}\n\n.alternative {\n    background:#fcebf0;\n    border:1px solid #ecc5d1;\n}\n\n.amino strong {\n    display:block;\n    font-size:48px;\n}\n\n.original strong {\n    color:#087f83;\n}\n\n.alternative strong {\n    color:#ad4f70;\n}\n\n.arrow {\n    font-size:34px;\n}\n\n.sequence {\n    position:relative;\n    height:18px;\n    border-radius:6px;\n    background:#b7c9cf;\n    margin:55px 10px 20px;\n}\n\n.marker {\n    position:absolute;\n    top:-10px;\n    height:38px;\n    width:4px;\n    background:#ad4f70;\n}\n\n.marker span {\n    position:absolute;\n    bottom:42px;\n    transform:translateX(-50%);\n    font-weight:bold;\n    color:#ad4f70;\n    white-space:nowrap;\n}\n\ntable {\n    border-collapse:collapse;\n    width:100%;\n    font-size:14px;\n}\n\nth,td {\n    text-align:left;\n    padding:12px;\n    border-bottom:1px solid #e1e9ed;\n}\n\nth {\n    background:#f0f5f7;\n}\n\n.table-scroll {\n    overflow-x:auto;\n}\n\nh2 {\n    margin-top:0;\n}\n\n</style>\n</head>\n\n<body>\n\n<header>\n\n<nav>\n    <a href="/">Home</a>\n\n    {% if selected %}\n    <a href="{{ url_for(\'coordinates.explorer\',\n        gene=selected.gene_symbol) }}">\n        Protein Coordinate Mapper\n    </a>\n    {% endif %}\n</nav>\n\n<h1>Variant Molecular Explorer</h1>\n\n<p>\n    Private research study · RefSeq · UniProt · AlphaFold\n</p>\n\n</header>\n\n<main>\n\n<div class="card">\n\n<h2>Select a study variant</h2>\n\n<p>\n    {{ catalogue|length }} study HGVS references available.\n</p>\n\n<form method="post"\naction="{{ url_for(\'variant_molecular.explorer\') }}">\n\n<label for="hgvs">Study variant</label>\n\n<select name="hgvs" id="hgvs" required>\n\n<option value="" disabled\n{% if not selected %}selected{% endif %}>\nSelect a variant\n</option>\n\n{% for item in catalogue %}\n\n<option value="{{ item.study_hgvs }}"\n{% if selected and\nitem.study_hgvs == selected.study_hgvs %}\nselected\n{% endif %}>\n\n{{ item.gene_symbol }} |\n{{ item.study_hgvs }}\n\n</option>\n\n{% endfor %}\n\n</select>\n\n<button type="submit">\nAnalyse variant\n</button>\n\n</form>\n\n</div>\n\n{% if selected %}\n\n<div class="card">\n\n<h2>{{ selected.gene_symbol }}</h2>\n\n<p><strong>{{ selected.study_hgvs }}</strong></p>\n\n<div class="grid">\n\n<div class="metric">\n    <strong>\n        {{ selected.clinvar_classification\n           or \'Not available\' }}\n    </strong>\n    ClinVar classification\n</div>\n\n<div class="metric">\n    <strong>\n        {{ selected.franklin_classification\n           or \'Not available\' }}\n    </strong>\n    Stored Franklin classification\n</div>\n\n</div>\n\n{% if annotation %}\n\n<p>\n    <strong>Protein HGVS:</strong>\n    {{ annotation.hgvsp or \'Not available\' }}\n</p>\n\n<p>\n    <strong>Consequences:</strong>\n    {{ terms|join(\', \') }}\n</p>\n\n<p class="muted">\n    Stored VEP validation:\n    {{ annotation.validation_status }}\n</p>\n\n{% endif %}\n\n</div>\n\n\n{% if splice_status %}\n\n<div class="card">\n\n<h2>Splicing and intronic context</h2>\n\n{% if splice_result %}\n\n<div class="grid">\n\n<div class="metric">\n\n<strong>{{ splice_result.transcript }}</strong>\n\nOriginal RefSeq transcript\n\n</div>\n\n<div class="metric">\n\n<strong>\n{{ splice_result.protein_hgvs or \'Not available\' }}\n</strong>\n\nProtein HGVS\n\n</div>\n\n</div>\n\n<h3>Annotated consequences</h3>\n\n{% for term in splice_result.consequences %}\n\n<p>\n\n<strong>{{ term|replace(\'_\', \' \') }}</strong>\n\n</p>\n\n{% endfor %}\n\n{% if splice_status == \'INTRONIC_CONTEXT_CHECK_PASS\' %}\n\n{% set pos = splice_result.position %}\n\n<div class="notice">\n\n<strong>Intronic context check passed</strong>\n\n<p>\nThe HGVS offset is consistent with the stored\nsplice-site annotation where applicable.\n</p>\n\n</div>\n\n<div class="grid">\n\n<div class="metric">\n\n<strong>c.{{ pos.exonic_anchor }}</strong>\n\nExonic anchor\n\n</div>\n\n<div class="metric">\n\n<strong>{{ "%+d"|format(pos.signed_offset) }} bp</strong>\n\nIntronic offset\n\n</div>\n\n<div class="metric">\n\n<strong>{{ pos.junction_side }}</strong>\n\nJunction context\n\n</div>\n\n<div class="metric">\n\n<strong>\n{{ \'Yes\' if pos.canonical_dinucleotide_position\n   else \'No\' }}\n</strong>\n\nCanonical dinucleotide position\n\n</div>\n\n</div>\n\n<h3>Splice junction visualization</h3>\n\n{% set marker_x = (\n    205 if pos.signed_offset > 0 else 695\n) %}\n\n<svg viewBox="0 0 900 250"\nstyle="width:100%;max-width:1000px"\nrole="img"\naria-label="Schematic intronic variant location">\n\n<defs>\n\n<marker id="spliceArrow"\nmarkerWidth="10"\nmarkerHeight="10"\nrefX="8"\nrefY="3"\norient="auto">\n\n<path d="M0 0 L0 6 L9 3 Z"\nfill="#617986"/>\n\n</marker>\n\n</defs>\n\n<text x="450" y="22"\ntext-anchor="middle"\nfont-size="15"\nfill="#617986">\n\nTranscript direction\n\n</text>\n\n<line x1="320" y1="37"\nx2="580" y2="37"\nstroke="#617986"\nstroke-width="2"\nmarker-end="url(#spliceArrow)"/>\n\n<line x1="180" y1="110"\nx2="720" y2="110"\nstroke="#9caeb7"\nstroke-width="4"/>\n\n<rect x="20" y="80"\nwidth="160" height="60"\nrx="7" fill="#087f83"/>\n\n<rect x="720" y="80"\nwidth="160" height="60"\nrx="7" fill="#087f83"/>\n\n<text x="100" y="117"\ntext-anchor="middle"\nfont-size="18" fill="white">\n\nExon\n\n</text>\n\n<text x="800" y="117"\ntext-anchor="middle"\nfont-size="18" fill="white">\n\nExon\n\n</text>\n\n<text x="450" y="95"\ntext-anchor="middle"\nfont-size="17" fill="#617986">\n\nIntron\n\n</text>\n\n<text x="180" y="65"\ntext-anchor="middle"\nfont-size="14" fill="#173747">\n\nDonor junction\n\n</text>\n\n<text x="720" y="65"\ntext-anchor="middle"\nfont-size="14" fill="#173747">\n\nAcceptor junction\n\n</text>\n\n<circle cx="{{ marker_x }}" cy="110"\nr="11"\nfill="#ad4f70"\nstroke="white"\nstroke-width="3"/>\n\n<line x1="{{ marker_x }}"\ny1="122"\nx2="{{ marker_x }}"\ny2="170"\nstroke="#ad4f70"\nstroke-width="2"/>\n\n<text x="{{ marker_x }}"\ny="190"\ntext-anchor="middle"\nfont-size="17"\nfont-weight="bold"\nfill="#ad4f70">\n\n{{ "%+d"|format(pos.signed_offset) }} bp\n\n</text>\n\n<text x="{{ marker_x }}"\ny="212"\ntext-anchor="middle"\nfont-size="14"\nfill="#617986">\n\nVariant offset\n\n</text>\n\n</svg>\n\n<p class="muted">\n\nSchematic representation, not drawn to scale.\nThe exact exon number and genomic junction\ncoordinates have not been independently verified.\n\n</p>\n\n{% elif splice_status ==\n    \'ANNOTATION_ONLY_NO_SIMPLE_INTRONIC_OFFSET\' %}\n\n<div class="warning">\n\n<strong>Annotation-based splice context</strong>\n\n<p>\n\nThe stored VEP consequence is available,\nbut a simple intronic offset could not be assigned.\n\nNo precise junction marker has been generated.\n\n</p>\n\n</div>\n\n{% else %}\n\n<div class="warning">\n\n<strong>{{ splice_status }}</strong>\n\n<p>\nThe splice context requires additional review.\nNo automatic junction marker has been generated.\n</p>\n\n</div>\n\n{% endif %}\n\n{% else %}\n\n<div class="warning">\n\n<strong>{{ splice_status }}</strong>\n\n<p>\nThe original transcript or variant reference\nrequires additional review.\n</p>\n\n</div>\n\n{% endif %}\n\n<div class="warning">\n\n<h3>Scientific interpretation</h3>\n\n<p>\n\nA splice-site annotation does not independently\ndemonstrate exon skipping, intron retention or\na specific altered protein product.\n\nRNA and protein effects require additional evidence.\n\n</p>\n\n</div>\n\n<p>\n\n<a class="button"\nhref="/genome?gene={{ selected.gene_symbol|urlencode }}">\n\nOpen Genome Explorer ? gene overview\n\n</a>\n\n</p>\n\n</div>\n\n{% endif %}\n\n\n{% if result %}\n\n{% set a = amino_acids[result.original_amino_acid] %}\n{% set b = amino_acids[result.alternative_amino_acid] %}\n\n<div class="card">\n\n<h2>Amino acid substitution</h2>\n\n<div class="substitution">\n\n<div class="amino original">\n\n    Reference amino acid\n\n    <strong>{{ result.original_amino_acid }}</strong>\n\n    <h3>{{ a[0] }}</h3>\n\n    {{ a[1] }}\n\n    <br>\n\n    Side chain charge: {{ a[2] }}\n\n</div>\n\n<div class="arrow">→</div>\n\n<div class="amino alternative">\n\n    Alternative amino acid\n\n    <strong>{{ result.alternative_amino_acid }}</strong>\n\n    <h3>{{ b[0] }}</h3>\n\n    {{ b[1] }}\n\n    <br>\n\n    Side chain charge: {{ b[2] }}\n\n</div>\n\n</div>\n\n<div class="{{ \'warning\' if status ==\n    \'COMPUTATIONAL_STRUCTURE_MAPPING_CANDIDATE\'\n    else \'notice\' }}">\n\n    {% if status ==\n        \'COMPUTATIONAL_STRUCTURE_MAPPING_CANDIDATE\' %}\n\n    <strong>Computational alignment candidate</strong>\n\n    {% else %}\n\n    <strong>Validated reference mapping</strong>\n\n    {% endif %}\n\n    <br>\n\n    {{ status_text }}\n\n</div>\n\n<p class="muted">\n\nAmino acid properties are descriptive.\nThey do not independently establish pathogenicity.\n\n</p>\n\n</div>\n\n<div class="card">\n\n<h2>Validated protein coordinates</h2>\n\n<div class="grid">\n\n<div class="metric">\n\n    <strong>{{ result.refseq_position }}</strong>\n\n    Original RefSeq position\n\n</div>\n\n<div class="metric">\n\n    <strong>{{ result.canonical_position }}</strong>\n\n    UniProt canonical position\n\n</div>\n\n<div class="metric">\n\n    <strong>{{ result.uniprot_accession }}</strong>\n\n    Canonical protein\n\n</div>\n\n<div class="metric">\n\n    <strong>{{ result.map_id }}</strong>\n\n    Validated coordinate map\n\n</div>\n\n</div>\n\n{% if result.refseq_position != result.canonical_position %}\n\n<div class="notice">\n\nThe original protein and canonical reference\nuse different residue numbering.\n\nThe canonical position has been obtained\nusing a validated coordinate map.\n\n</div>\n\n{% endif %}\n\n<p class="muted">\n    Mapping method: {{ result.reference_resolution }}\n</p>\n\n{% if status ==\n    \'COMPUTATIONAL_STRUCTURE_MAPPING_CANDIDATE\' %}\n\n<div class="warning">\n\n<h3>Computational alignment evidence</h3>\n\n<div class="grid">\n\n<div class="metric">\n\n<strong>\n{{ "%.2f"|format(result.refseq_coverage * 100) }}%\n</strong>\n\nRefSeq consensus exact residue coverage\n\n</div>\n\n<div class="metric">\n\n<strong>\n{{ "%.2f"|format(result.canonical_coverage * 100) }}%\n</strong>\n\nCanonical consensus exact residue coverage\n\n</div>\n\n</div>\n\n<p>\n\nThe selected residue has a reproducible correspondence\nunder two global alignment scoring configurations\nand a unique local sequence context.\n\n</p>\n\n<p>\n\nThe structural model represents the canonical\nreference protein, not the complete alternative\nisoform or the mutant protein.\n\n</p>\n\n</div>\n\n{% endif %}\n\n</div>\n\n<div class="card">\n\n<h2>Functional protein context</h2>\n\n{% if features %}\n\n<div class="table-scroll">\n\n<table>\n\n<thead>\n<tr>\n    <th>Feature type</th>\n    <th>Description</th>\n    <th>Canonical interval</th>\n</tr>\n</thead>\n\n<tbody>\n\n{% for feature in features %}\n\n<tr>\n    <td>{{ feature.feature_type }}</td>\n\n    <td>{{ feature.description or \'Not specified\' }}</td>\n\n    <td>\n        {{ feature.position_start }}–\n        {{ feature.position_end }}\n    </td>\n</tr>\n\n{% endfor %}\n\n</tbody>\n</table>\n\n</div>\n\n{% else %}\n\n<p>\nNo overlapping feature of the selected annotation\ntypes was found in the local UniProt reference.\n</p>\n\n{% endif %}\n\n<p>\n\n<a class="button"\nhref="/protein?gene={{ selected.gene_symbol|urlencode }}&amp;accession={{ result.uniprot_accession|urlencode }}">\n\nOpen Protein Domain Viewer\n\n</a>\n\n</p>\n\n</div>\n\n<div class="card">\n\n<h2>AlphaFold structural context</h2>\n\n<p>\n\nReference residue:\n\n<strong>\n{{ result.original_amino_acid }}{{ result.canonical_position }}\n</strong>\n\n</p>\n\n<div class="table-scroll">\n\n<table>\n\n<thead>\n\n<tr>\n    <th>Model</th>\n    <th>PDB position</th>\n    <th>pLDDT</th>\n    <th>Confidence</th>\n    <th>3D viewer</th>\n</tr>\n\n</thead>\n\n<tbody>\n\n{% for model in result.models %}\n\n<tr>\n\n<td>{{ model.model_id }}</td>\n\n<td>{{ model.model_position }}</td>\n\n<td>{{ "%.2f"|format(model.plddt) }}</td>\n\n<td>{{ model.confidence_category }}</td>\n\n<td>\n\n<a class="button"\nrel="noreferrer"\nhref="/molecular?gene={{ selected.gene_symbol|urlencode }}&amp;accession={{ result.uniprot_accession|urlencode }}&amp;model={{ model.model_id|urlencode }}&amp;position={{ result.canonical_position }}">\n\nView affected residue\n\n</a>\n\n</td>\n\n</tr>\n\n{% endfor %}\n\n</tbody>\n\n</table>\n\n</div>\n\n<div class="warning">\n\nThe viewer displays the affected residue in the\npredicted reference protein, not a simulated mutant\nstructure.\n\n</div>\n\n</div>\n\n<div class="card">\n\n<h2>Stored computational predictions</h2>\n\n<div class="grid">\n\n<div class="metric">\n\n    <strong>\n        {{ annotation.sift_prediction\n           or \'Not available\' }}\n    </strong>\n\n    SIFT\n\n    {% if annotation.sift_score is not none %}\n        · {{ annotation.sift_score }}\n    {% endif %}\n\n</div>\n\n<div class="metric">\n\n    <strong>\n        {{ annotation.polyphen_prediction\n           or \'Not available\' }}\n    </strong>\n\n    PolyPhen\n\n    {% if annotation.polyphen_score is not none %}\n        · {{ annotation.polyphen_score }}\n    {% endif %}\n\n</div>\n\n</div>\n\n<p class="muted">\n\nPredictions are supporting evidence only and\nmust not be interpreted as a clinical classification.\n\n</p>\n\n</div>\n\n{% elif truncation %}\n\n<div class="card">\n\n<h2>Protein consequence analysis</h2>\n\n<div class="notice">\n\n<strong>Reference consequence checks passed</strong>\n\n<p>\n{{ annotation.hgvsp }}\n</p>\n\n</div>\n\n<div class="grid">\n\n<div class="metric">\n    <strong>\n    {{ \'Frameshift\' if truncation.type ==\n       \'frameshift_variant\' else \'Nonsense\' }}\n    </strong>\n    Consequence\n</div>\n\n<div class="metric">\n    <strong>{{ truncation.position }}</strong>\n    First affected reference residue\n</div>\n\n<div class="metric">\n    <strong>{{ truncation.reference_length }} aa</strong>\n    Reference protein length\n</div>\n\n<div class="metric">\n    <strong>\n    {% if truncation.predicted_length is not none %}\n        {{ truncation.predicted_length }} aa\n    {% else %}\n        Unknown\n    {% endif %}\n    </strong>\n    Predicted translated length\n</div>\n\n<div class="metric">\n    <strong>{{ truncation.conserved_length }} aa</strong>\n    Conserved reference sequence\n</div>\n\n<div class="metric">\n    <strong>\n    {% if truncation.altered_length is not none %}\n        {{ truncation.altered_length }} aa\n    {% else %}\n        Unknown\n    {% endif %}\n    </strong>\n    New reading frame length\n</div>\n\n<div class="metric">\n    <strong>\n    {{ truncation.stop_position\n       if truncation.stop_position is not none\n       else \'Unknown\' }}\n    </strong>\n    Predicted stop codon position\n</div>\n\n<div class="metric">\n    <strong>\n    {{ truncation.reference_tail_replaced }} aa\n    </strong>\n    Reference tail affected\n</div>\n\n</div>\n\n<p class="muted">\n\nRefSeq transcript: {{ truncation.refseq_transcript }}\n\n<br>\n\nRefSeq protein: {{ truncation.refseq_protein }}\n\n</p>\n\n</div>\n\n<div class="card">\n\n<h2>Reference and predicted protein lengths</h2>\n\n{% set scale = [\n    truncation.reference_length,\n    truncation.predicted_length or 0\n]|max %}\n\n<p>\n<strong>Reference protein</strong>\n? {{ truncation.reference_length }} aa\n</p>\n\n<div style="\n    height:24px;\n    background:#e7edef;\n    border-radius:5px;\n    overflow:hidden;\n">\n\n<div style="\n    background:#087f83;\n    height:100%;\n    width:{{ 100 * truncation.reference_length / scale }}%;\n"></div>\n\n</div>\n\n<p>\n<strong>Predicted translated product</strong>\n\n{% if truncation.predicted_length is not none %}\n    ? {{ truncation.predicted_length }} aa\n{% endif %}\n\n</p>\n\n<div style="\n    display:flex;\n    height:24px;\n    background:#e7edef;\n    border-radius:5px;\n    overflow:hidden;\n">\n\n<div title="Conserved reference sequence"\nstyle="\n    background:#087f83;\n    flex:0 0 {{ 100 * truncation.conserved_length / scale }}%;\n"></div>\n\n{% if truncation.altered_length is not none %}\n\n<div title="Altered reading frame"\nstyle="\n    background:#ad4f70;\n    flex:0 0 {{ 100 * truncation.altered_length / scale }}%;\n"></div>\n\n{% endif %}\n\n</div>\n\n{% if truncation.predicted_length is none %}\n\n<p class="muted">\nThe remaining translated length is unknown.\nOnly the conserved portion is displayed.\n</p>\n\n{% else %}\n\n<p>\n<strong>Predicted length difference:</strong>\n\n{{ "%+d"|format(truncation.length_difference) }} aa\n\n</p>\n\n<p>\n<strong>Predicted length relative to reference:</strong>\n\n{{ "%.2f"|format(\n    100 * truncation.length_ratio\n) }}%\n\n</p>\n\n{% endif %}\n\n<p>\n\n<span style="color:#087f83">?</span>\nConserved sequence\n\n&nbsp;&nbsp;\n\n<span style="color:#ad4f70">?</span>\nNew reading frame\n\n&nbsp;&nbsp;\n\n<span style="color:#a2b2ba">?</span>\nUnoccupied comparison scale\n\n</p>\n\n<div class="warning">\n\n<h3>Scientific interpretation</h3>\n\n<p>\n\nThese lengths are inferred from the stored protein\nHGVS annotation. No mutant sequence or structure\nhas been generated.\n\n</p>\n\n<p>\n\nThe predicted transcript may undergo\nnonsense-mediated decay (NMD). RNA stability and\nprotein expression have not been established.\n\n</p>\n\n</div>\n\n</div>\n\n{% elif not splice_status\n        or \'missense_variant\' in terms\n        or \'frameshift_variant\' in terms\n        or \'stop_gained\' in terms %}\n\n<div class="card">\n\n<h2>Structural mapping status</h2>\n\n<div class="warning">\n\n<strong>{{ status }}</strong>\n\n<p>{{ status_text }}</p>\n\nNo automatic structural assignment has been made.\n\n</div>\n\n</div>\n\n{% endif %}\n\n{% endif %}\n\n<div class="card">\n\n<h2>Research interpretation</h2>\n\n<p class="muted">\n\nThis module combines stored study VEP annotations\nwith validated public protein reference sequences.\n\nProtein identity does not independently establish\ngenomic coordinate equivalence.\n\nAlphaFold confidence, amino acid properties and\nfunctional annotations do not establish pathogenicity\non their own.\n\nPrivate study data are processed locally.\n\n</p>\n\n</div>\n\n</main>\n\n</body>\n</html>\n'
