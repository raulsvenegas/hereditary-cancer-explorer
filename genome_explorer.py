"""Local GRCh38 gene/transcript viewer. No external API calls at runtime."""
from genome_reference import list_genes, load_reference as load_mysql_reference
from flask import Blueprint, current_app, request, render_template_string, abort
from science_preview import query
from classification_explorer import (
    normalize_classification, classification_group,
    classification_color
)


genome = Blueprint('genome', __name__)
LEFT, WIDTH = 65, 1070


def chromosome(value):
    return str(value or '').strip().upper().removeprefix('CHR')


def accession(record):
    base = str(record['id'])
    version = record.get('version')
    return f'{base}.{version}' if version is not None and '.' not in base else base


def load_reference(symbol):
    try:
        return load_mysql_reference(symbol, query)
    except (ValueError, KeyError, TypeError):
        abort(503, description='Invalid Ensembl reference in MySQL.')
    except LookupError:
        abort(404, description='Gene not available in Ensembl reference.')


def select_transcript(gene, requested):
    transcripts = gene['Transcript']
    canonical = str(gene.get('canonical_transcript') or '').split('.')[0]
    if requested:
        for t in transcripts:
            if requested in (t['id'], accession(t)):
                return t
        abort(400, description='Transcript is not available for this gene.')
    return next((t for t in transcripts if str(t['id']).split('.')[0] == canonical),
                next((t for t in transcripts if t.get('is_canonical') == 1), transcripts[0]))


def build_model(gene, t, rows, scope):
    gstart, gend = int(gene['start']), int(gene['end'])
    ts, te = int(t['start']), int(t['end'])
    if (t.get('assembly_name') != 'GRCh38' or t['strand'] != gene['strand']
            or chromosome(t['seq_region_name']) != chromosome(gene['seq_region_name'])
            or not gstart <= ts <= te <= gend):
        abort(503, description='Invalid transcript coordinates.')
    lo, hi = (ts, te) if scope == 'transcript' else (gstart, gend)
    span = hi - lo + 1
    def x(p):
        return LEFT + (p - lo) / span * WIDTH
    exons = []
    for i, e in enumerate(sorted(t.get('Exon', []), key=lambda e: int(e['start']),
                                 reverse=t['strand'] == -1), 1):
        a, b = int(e['start']), int(e['end'])
        if (e.get('assembly_name') != 'GRCh38' or e['strand'] != t['strand']
                or chromosome(e['seq_region_name']) != chromosome(t['seq_region_name'])
                or not ts <= a <= b <= te):
            abort(503, description='Invalid exon coordinates.')
        exons.append(dict(rank=i, id=accession(e), start=a, end=b, length=b-a+1,
                          x=x(a), width=x(b+1)-x(a), anchors=0))
    variants, groups = [], {}
    for i, row in enumerate(rows, 1):
        try:
            pos = int(row['genomic_position'])
        except (ValueError, TypeError):
            pos = None
        valid = (pos is not None and row.get('genome_assembly') == 'GRCh38'
                 and chromosome(row.get('chromosome')) == chromosome(gene['seq_region_name'])
                 and bool(row.get('reference_allele')) and bool(row.get('alternative_allele')))
        hits = [e for e in exons if valid and e['start'] <= pos <= e['end']]
        if not valid:
            location = 'Coordinate unavailable or incompatible'
        elif not gstart <= pos <= gend:
            location = 'Outside Ensembl gene span'
        elif not ts <= pos <= te:
            location = 'Outside selected transcript'
        elif hits:
            location = 'Exon ' + ', '.join(str(e['rank']) for e in hits)
        elif exons:
            location = 'Intronic anchor'
        else:
            location = 'Transcript anchor; exon data unavailable'
        for e in hits:
            e['anchors'] += 1
        v = dict(row, pos=pos, location=location, number=i,
                 plotted=bool(valid and lo <= pos <= hi))
        variants.append(v)
        if v['plotted']:
            groups.setdefault(pos, []).append(v)
    markers = []
    # Stagger marker lanes in crowded genomic regions. Same-coordinate references share a marker.
    lanes = [-1000] * 4
    for p, vs in sorted(groups.items()):
        px = x(p + .5)
        lane = next((i for i, last in enumerate(lanes) if px-last >= 18),
                    min(range(4), key=lambda i: lanes[i]))
        lanes[lane] = px
        labels = sorted({
            v['marker_class'] for v in vs
        })

        color = (
            vs[0]['marker_color']
            if len(labels) == 1
            else '#334155'
        )

        markers.append(dict(
            x=px,
            y=32+lane*19,
            pos=p,
            count=len(vs),
            first=vs[0]['number'],
            color=color,
            label=' / '.join(labels),
            mixed=len(labels) > 1
        ))
    ticks = [dict(x=x(lo + round((span-1)*i/4) + .5), pos=lo+round((span-1)*i/4)) for i in range(5)]
    return dict(exons=exons, variants=variants, markers=markers, ticks=ticks,
                lo=lo, hi=hi, span=span, tx_x=x(ts), tx_w=x(te+1)-x(ts))


@genome.route('/genome')
def explorer():
    symbol = request.args.get('gene', 'RECQL4').strip().upper()
    genes = list_genes(query)

    if symbol not in genes:
        abort(404, description='Gene not available in Ensembl reference.')

    reference, gene = load_reference(symbol)

    biotypes = sorted({
        tr['biotype']
        for tr in gene['Transcript']
    })

    biotype = request.args.get('biotype', 'all')

    if biotype != 'all' and biotype not in biotypes:
        abort(400, description='Biotype not available for this gene.')

    selected = [
        tr for tr in gene['Transcript']
        if biotype == 'all' or tr['biotype'] == biotype
    ]

    t = select_transcript(
        dict(gene, Transcript=selected),
        request.args.get('transcript', '')
    )
    scope = request.args.get('scope', 'gene')
    if scope not in ('gene', 'transcript'):
        scope = 'gene'
    study = bool(current_app.config.get('STUDY_MODE', False))
    rows = []
    if study:
        rows = query('''SELECT study_hgvs, genome_assembly, chromosome, genomic_position,
                        reference_allele, alternative_allele, resolution_status,
                        clinvar_classification, franklin_classification
                        FROM study_web_catalog_cache WHERE gene_symbol = %s
                        ORDER BY genomic_position, study_hgvs''', (symbol,), study=True)
    source = 'clinvar'
    selected_class = 'all'
    classes = []
    study_total = len(rows)

    if study:

        source = request.args.get('source', 'clinvar')

        if source not in ('clinvar', 'franklin'):
            abort(400, description='Invalid classification source.')

        field = source + '_classification'

        for row in rows:

            row['marker_class'] = classification_group(
                normalize_classification(row.get(field))
            )

            row['marker_color'] = classification_color(
                row['marker_class']
            )

        classes = sorted({
            row['marker_class'] for row in rows
        })

        selected_class = request.args.get(
            'variant_class', 'all'
        )

        if selected_class != 'all' and selected_class not in classes:
            selected_class = 'all'

        if selected_class != 'all':

            rows = [
                r for r in rows
                if r['marker_class'] == selected_class
            ]

    model = build_model(gene, t, rows, scope)

    legend = [
        dict(label=c, color=classification_color(c))
        for c in classes
        if selected_class == 'all' or c == selected_class
    ]

    transcripts = [dict(id=accession(tr), name=tr.get('display_name') or '',
                        canonical=str(tr['id']).split('.')[0] == str(gene.get('canonical_transcript') or '').split('.')[0]
                                  or tr.get('is_canonical') == 1,
                        biotype=tr['biotype'], has_translation=bool(tr.get('Translation')),
                        exons=len(tr.get('Exon', [])))
                   for tr in selected]
    return render_template_string(TEMPLATE, symbol=symbol, genes=genes,
        biotypes=biotypes,
        biotype=biotype,
        total_transcripts=len(gene['Transcript']),
        gene=gene, transcript=t, tid=accession(t), transcripts=transcripts,
        reference=reference, scope=scope, study=study, m=model,
        classification_source=source, selected_class=selected_class,
        classes=classes, legend=legend, study_total=study_total,
        length=(t.get('Translation') or {}).get('length'),
        ensembl_gene_url='https://www.ensembl.org/Homo_sapiens/Gene/Summary?g='+gene['id'],
        ensembl_transcript_url='https://www.ensembl.org/Homo_sapiens/Transcript/Summary?t='+t['id'],
        direction='Reverse (-)' if t['strand'] == -1 else 'Forward (+)')


TEMPLATE = '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">\n<title>Gene &amp; Transcript Viewer | Hereditary Cancer Explorer</title>\n<style>\n:root{--navy:#103747;--teal:#087f83;--bg:#f2f6fa;--line:#dce5eb;--muted:#647987}\n*{box-sizing:border-box}body{margin:0;background:var(--bg);color:#203746;font:15px/1.5 Arial,sans-serif}\nheader{background:var(--navy);color:white;padding:25px 5%}header h1{margin:0}header p{color:#b6d8df}header a{color:#9ce5dd;margin-right:15px}\na{color:var(--teal)}main{max-width:1450px;margin:auto;padding:24px}.panel,.metric{background:white;border:1px solid var(--line);border-radius:13px;padding:20px;margin-bottom:16px}\nh2,h3{color:var(--navy);margin-top:0}.metrics,.filters{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}.metric strong{display:block;font-size:26px;color:var(--teal)}\nlabel{display:block;font-size:13px;color:var(--muted)}select,button{padding:10px;border:1px solid var(--line);border-radius:8px;background:white;color:#203746}select{width:100%}button{cursor:pointer}button.primary{background:var(--teal);color:white}button:focus-visible,a:focus-visible{outline:3px solid #d5aa45;outline-offset:3px}.toolbar{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:15px 0}.toolbar label{display:flex;align-items:center;gap:6px}.muted{color:var(--muted);font-size:13px}.notice{background:#fff6e4;border-left:4px solid #d5aa45;padding:12px}.tablewrap{overflow:auto}table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:9px;border-bottom:1px solid var(--line);vertical-align:top}th{background:#e7f2f4}tr:target{background:#fff1cf}.plot{width:100%;height:230px;background:#fafcfd;border:1px solid var(--line);border-radius:10px;display:block}.exon{fill:#087f83}.exon-link:hover .exon,.exon-link:focus .exon{fill:#d5aa45}.marker{fill:#b85065;stroke:white;stroke-width:1}.marker-link:hover .marker,.marker-link:focus .marker{fill:#103747;stroke:#d5aa45;stroke-width:3}.legend{display:flex;flex-wrap:wrap;gap:20px;font-size:13px}.swatch{display:inline-block;width:12px;height:12px;margin-right:5px;border-radius:2px}.tag{display:inline-block;background:#e4f2f2;padding:3px 8px;border-radius:10px}.long{overflow-wrap:anywhere;max-width:320px}footer{color:var(--muted);text-align:center;padding:15px}@media(max-width:650px){main{padding:10px}.panel{padding:12px}}\n</style></head><body>\n<header><h1>Hereditary Cancer Explorer</h1><p>Gene &amp; Transcript Viewer | Genomic architecture</p>\n<a href="/">Home</a><a href="/science">Scientific Explorer</a><a href="/cancer">Cancer Explorer</a>{% if study %}<a href="/literature">Literature Explorer</a><a href="/classification">Classification Comparison</a>Private research mode{% else %}Public reference mode{% endif %}</header>\n\n\n<main class="hce-genome">\n\n<section class="panel genome-reference">\n\n    <div class="genome-identity">\n\n        <span class="genome-icon genome-icon-large"\n              data-icon="dna"\n              aria-hidden="true"></span>\n\n        <div>\n\n            <div class="genome-eyebrow">\n                ENSEMBL GENOMIC REFERENCE\n            </div>\n\n            <h2>{{ symbol }}</h2>\n\n            <p>\n                GRCh38 &middot;\n                Chromosome {{ gene.seq_region_name }}\n                &middot; {{ direction }}\n            </p>\n\n        </div>\n\n    </div>\n\n    <div class="genome-eyebrow">\n        REFERENCE SELECTION\n    </div>\n\n\n<form method="get" class="filters"><div><label for="gene">Reference gene</label><select id="gene" name="gene" onchange="document.getElementById(\'transcript\').disabled=true;document.getElementById(\'biotype\').disabled=true;const c=document.getElementById(\'variant_class\');if(c)c.value=\'all\';this.form.submit()">{% for g in genes %}<option {% if g==symbol %}selected{% endif %}>{{ g }}</option>{% endfor %}</select></div>\n<div>\n<label for="biotype">Transcript biotype</label>\n<select id="biotype" name="biotype"\nonchange="document.getElementById(\'transcript\').disabled=true;this.form.submit()">\n\n<option value="all"\n{% if biotype==\'all\' %}selected{% endif %}>\nAll biotypes\n</option>\n\n{% for b in biotypes %}\n<option value="{{ b }}"\n{% if b==biotype %}selected{% endif %}>\n{{ b }}\n</option>\n{% endfor %}\n\n</select>\n</div>\n\n<div><label for="transcript">Ensembl transcript</label><select id="transcript" name="transcript">{% for tr in transcripts %}<option value="{{ tr.id }}" {% if tr.id==tid %}selected{% endif %}>{{ tr.id }}{% if tr.name %} · {{ tr.name }}{% endif %}{% if tr.canonical %} · Canonical{% endif %} · {{ tr.exons }} exons · {{ tr.biotype }}{% if not tr.has_translation %} · No annotated translation{% endif %}</option>{% endfor %}</select></div>\n<div><label for="scope">Region</label><select id="scope" name="scope"><option value="gene" {% if scope==\'gene\' %}selected{% endif %}>Entire gene</option><option value="transcript" {% if scope==\'transcript\' %}selected{% endif %}>Selected transcript</option></select></div>{% if study %}\n\n<div>\n<label for="source">Classification source</label>\n\n<select id="source" name="source"\nonchange="document.getElementById(\'variant_class\').value=\'all\';this.form.submit()">\n\n<option value="clinvar"\n{% if classification_source==\'clinvar\' %}selected{% endif %}>\nClinVar\n</option>\n\n<option value="franklin"\n{% if classification_source==\'franklin\' %}selected{% endif %}>\nFranklin (stored historical data)\n</option>\n\n</select>\n</div>\n\n<div>\n<label for="variant_class">Variant classification</label>\n\n<select id="variant_class" name="variant_class"\nonchange="this.form.submit()">\n\n<option value="all"\n{% if selected_class==\'all\' %}selected{% endif %}>\nAll classifications\n</option>\n\n{% for c in classes %}\n\n<option value="{{ c }}"\n{% if c==selected_class %}selected{% endif %}>\n{{ c }}\n</option>\n\n{% endfor %}\n\n</select>\n</div>\n\n{% endif %}\n\n<div style="align-self:end"><button class="primary" type="submit">Update viewer</button></div></form>\n<div class="genome-actions"><a href="{{ ensembl_gene_url }}" target="_blank" rel="noopener noreferrer">Ensembl gene</a>\n<a href="{{ ensembl_transcript_url }}" target="_blank" rel="noopener noreferrer">Ensembl transcript</a>\n<a href="/science?gene={{ symbol }}">Scientific profile</a>\n\n{% if transcript.get(\'Translation\') %}\n\n<a href="{{ url_for(\n    \'coordinates.explorer\',\n    gene=symbol,\n    local_transcript=tid\n) }}">\n    Protein Coordinate Mapper\n</a>\n\n{% else %}\n\n<span>\n    No protein translation for selected transcript\n</span>\n\n{% endif %}\n\n<a href="{{ url_for(\n    \'coordinates.explorer\',\n    gene=symbol\n) }}">\n    Validated protein catalogue\n</a>\n</div>\n\n\n<div class="genome-reference-grid">\n\n    <div class="genome-reference-item">\n\n        <small>Ensembl gene</small>\n        <strong>{{ gene.id }}</strong>\n\n    </div>\n\n    <div class="genome-reference-item">\n\n        <small>Selected transcript</small>\n        <strong>{{ tid }}</strong>\n\n    </div>\n\n    <div class="genome-reference-item">\n\n        <small>Reference storage</small>\n        <strong>{{ reference.storage }}</strong>\n\n    </div>\n\n</div>\n\n<p class="muted genome-provenance">\n\n    Reference retrieved:\n    {{ reference.retrieved_at }}\n\n</p>\n\n</section>\n<div class="metrics"><div class="metric"><span class="genome-icon" data-icon="chromosome" aria-hidden="true"></span><strong>Chr {{ gene.seq_region_name }}</strong>Chromosome</div><div class="metric"><span class="genome-icon" data-icon="ruler" aria-hidden="true"></span><strong>{{ \'{:,}\'.format(gene.end-gene.start+1) }} bp</strong>Gene span</div><div class="metric"><span class="genome-icon" data-icon="transcript" aria-hidden="true"></span><strong>{{ total_transcripts }}</strong>Transcripts ({{ transcripts|length }} shown)</div><div class="metric"><span class="genome-icon" data-icon="exons" aria-hidden="true"></span><strong>{{ m.exons|length }}</strong>Selected exons</div><div class="metric"><span class="genome-icon" data-icon="protein" aria-hidden="true"></span><strong>{{ length if length is not none else \'N/A\' }}</strong>Translation length (aa)</div>{% if study %}<div class="metric"><span class="genome-icon" data-icon="research" aria-hidden="true"></span><strong>{{ study_total }}</strong>Study HGVS references ({{ m.variants|length }} shown)</div>{% endif %}</div>\n<section class="panel"><h2>Interactive genomic architecture</h2><p class="muted">Chromosome {{ gene.seq_region_name }}: {{ \'{:,}\'.format(m.lo) }}–{{ \'{:,}\'.format(m.hi) }} · {{ \'{:,}\'.format(m.span) }} bp · 1-based inclusive coordinates. Exon widths and positions are proportional to genomic coordinates.</p>\n<div class="toolbar"><label>Zoom <input id="zoom" type="range" min="1" max="12" step="1" value="1"><output id="zoomval">1×</output></label><label>Pan <input id="pan" type="range" min="0" max="100" value="50" disabled></label><button id="reset" type="button">Reset view</button>{% if study %}<label><input id="showVariants" type="checkbox" checked> Show study markers</label>{% endif %}</div>\n<svg id="plot" class="plot" viewBox="0 0 1200 230" preserveAspectRatio="none" data-lo="{{ m.lo }}" data-hi="{{ m.hi }}" xmlns="http://www.w3.org/2000/svg" role="group" aria-label="Genomic coordinates, exons and optional study variant anchor positions">\n<rect x="65" y="112" width="1070" height="36" rx="4" fill="#eef3f6"/><line x1="{{ m.tx_x }}" x2="{{ m.tx_x+m.tx_w }}" y1="130" y2="130" stroke="#91aab6" stroke-width="2"/>\n{% for i in range(1,20) %}{% set ax=m.tx_x+m.tx_w*i/20 %}<path d="M{{ ax-4 if transcript.strand==1 else ax+4 }} 126 L{{ ax }} 130 L{{ ax-4 if transcript.strand==1 else ax+4 }} 134" stroke="#91aab6" fill="none"/>{% endfor %}\n{% for e in m.exons %}<a class="exon-link" href="#exon-{{ e.rank }}" aria-label="Exon {{ e.rank }}"><title>Exon {{ e.rank }} | {{ e.id }} | {{ e.start }}–{{ e.end }} | {{ e.length }} bp</title><rect class="exon" x="{{ e.x }}" y="116" width="{{ e.width }}" height="28"/><rect x="{{ e.x+e.width/2-4 }}" y="112" width="8" height="36" fill="transparent"/>{% if e.width>=18 %}<text x="{{ e.x+e.width/2 }}" y="157" font-size="10" text-anchor="middle" fill="#103747">{{ e.rank }}</text>{% endif %}</a>{% endfor %}\n{% if study %}<g id="variantLayer">{% for v in m.markers %}<a class="marker-link" href="#variant-{{ v.first }}" aria-label="{{ v.count }} reference anchors at {{ v.pos }}"><title>{{ v.pos }} | {{ v.count }} study HGVS reference(s) | {{ v.label }}</title><line x1="{{ v.x }}" x2="{{ v.x }}" y1="{{ v.y }}" y2="112" stroke="{{ v.color }}" stroke-opacity=".6"/><circle class="marker" style="fill:{{ v.color }}" cx="{{ v.x }}" cy="{{ v.y }}" r="5"/>{% if v.count>1 %}<text x="{{ v.x+7 }}" y="{{ v.y-4 }}" font-size="10" fill="#a34457">{{ v.count }}</text>{% endif %}</a>{% endfor %}</g>{% endif %}\n<line x1="65" x2="1135" y1="177" y2="177" stroke="#9babb4"/>{% for tick in m.ticks %}<line x1="{{ tick.x }}" x2="{{ tick.x }}" y1="177" y2="183" stroke="#9babb4"/><text x="{{ tick.x }}" y="199" font-size="11" fill="#526371" text-anchor="middle">{{ \'{:,}\'.format(tick.pos) }}</text>{% endfor %}\n<text x="600" y="221" text-anchor="middle" font-size="12" fill="#526371">{{ \'← Transcription direction (reverse strand)\' if transcript.strand==-1 else \'Transcription direction (forward strand) →\' }}</text></svg>\n<p id="visibleRange" class="muted" aria-live="polite"></p><p class="legend"><span><i class="swatch" style="background:#087f83"></i>Exon</span><span><i class="swatch" style="background:#91aab6"></i>Transcript / introns</span>{% if study %}{% for item in legend %}\n\n<span>\n<i class="swatch" style="background:{{ item.color }}"></i>\n{{ item.label }}\n</span>\n\n{% endfor %}\n\n{% if m.markers|selectattr(\'mixed\')|list %}\n\n<span>\n<i class="swatch" style="background:#334155"></i>\nMixed classifications at one position\n</span>\n\n{% endif %}{% endif %}</p>\n<p class="muted">Select an exon or marker to jump to its details. Zoom and pan are local browser operations. At high zoom, use the tables for exact coordinates.</p>\n{% if study %}<div class="notice">Markers represent stored genomic anchor positions, not complete variant intervals. For indels, the anchor may be outside the affected bases. Exon overlap does not establish a transcript-specific HGVS consequence. Same-position references share a marker; identity status is preserved below.</div><p class="muted">\n\nColors and filters use\n{{ \'ClinVar\' if classification_source==\'clinvar\'\nelse \'stored historical Franklin classifications\' }}\nonly.\n\nBoth original classifications remain in the table.\n\nMissing classification is not benign.\n\nCounts refer to HGVS references, not unique alleles.\n\nExon anchor counts follow the active filter.\n\n</p>\n\n<p>{{ m.variants|selectattr(\'plotted\')|list|length }} plotted HGVS references at {{ m.markers|length }} positions.</p>{% endif %}</section>\n<section class="panel"><h2>Exon details — transcript order</h2><div class="tablewrap"><table><thead><tr><th>Rank</th><th>Ensembl exon</th><th>Start</th><th>End</th><th>Length (bp)</th>{% if study %}<th>Study anchors</th>{% endif %}</tr></thead><tbody>{% for e in m.exons %}<tr id="exon-{{ e.rank }}"><td>{{ e.rank }}</td><td>{{ e.id }}</td><td>{{ \'{:,}\'.format(e.start) }}</td><td>{{ \'{:,}\'.format(e.end) }}</td><td>{{ e.length }}</td>{% if study %}<td>{{ e.anchors }}</td>{% endif %}</tr>{% else %}<tr><td colspan="6">No exon features returned.</td></tr>{% endfor %}</tbody></table></div></section>\n{% if study %}<section class="panel"><h2>Study variant anchors</h2><div class="tablewrap"><table><thead><tr><th>Study HGVS</th><th>Position</th><th>REF → ALT (stored)</th><th>Anchor location</th><th>Identity status</th><th>ClinVar</th><th>Franklin</th></tr></thead><tbody>{% for v in m.variants %}<tr id="variant-{{ v.number }}"><td class="long"><a href="{{ \'/variant?hgvs=\'+ (v.study_hgvs|urlencode) }}">{{ v.study_hgvs }}</a></td><td>{{ v.pos if v.pos is not none else \'N/A\' }}</td><td class="long">{{ v.reference_allele or \'N/A\' }} → {{ v.alternative_allele or \'N/A\' }}</td><td>{{ v.location }}{% if not v.plotted %}<br><small>Not plotted</small>{% endif %}</td><td>{{ v.resolution_status or \'Not reported\' }}</td><td>\n\n{% if classification_source==\'clinvar\' %}\n<i class="swatch" style="background:{{ v.marker_color }}"></i>\n{% endif %}\n\n{{ v.clinvar_classification or \'Not available\' }}\n\n</td>\n\n<td>\n\n{% if classification_source==\'franklin\' %}\n<i class="swatch" style="background:{{ v.marker_color }}"></i>\n{% endif %}\n\n{{ v.franklin_classification or \'Not available\' }}\n\n</td></tr>{% else %}<tr><td colspan="7">{% if study_total %}\n\nNo references match this filter.\n\n{% else %}\n\nNo study HGVS references assigned to this gene.\nThis does not indicate absence of public variants.\n\n{% endif %}</td></tr>{% endfor %}</tbody></table></div></section>{% endif %}\n<footer>Source: Ensembl REST API · MySQL public reference snapshot · Research and education</footer></main>\n<script>\nconst plot=document.getElementById(\'plot\'), zoom=document.getElementById(\'zoom\'), pan=document.getElementById(\'pan\');\nfunction redraw(){\n const z=Number(zoom.value),w=1200/z,left=z===1?0:65+(1070-w)*Number(pan.value)/100;\n pan.disabled=z===1;plot.setAttribute(\'viewBox\',`${left} 0 ${w} 230`);\n document.getElementById(\'zoomval\').textContent=z+\'×\';\n for(const el of plot.querySelectorAll(\'text,circle\')){\n   if(el.tagName.toLowerCase()===\'text\' && el.getAttribute(\'y\')===\'221\') {el.setAttribute(\'x\',left+w/2);}\n   const x=Number(el.getAttribute(el.tagName.toLowerCase()===\'circle\'?\'cx\':\'x\'));\n   el.setAttribute(\'transform\',`translate(${x} 0) scale(${1/z} 1) translate(${-x} 0)`);\n }\n const lo=Number(plot.dataset.lo),hi=Number(plot.dataset.hi),span=hi-lo+1;\n const a=Math.max(lo,Math.min(hi,lo+Math.floor((left-65)*span/1070)));\n const b=Math.max(lo,Math.min(hi,lo+Math.ceil((left+w-65)*span/1070)-1));\n document.getElementById(\'visibleRange\').textContent=\'Approximate visible reference interval: \'+a.toLocaleString(\'en-US\')+\'–\'+b.toLocaleString(\'en-US\');\n}\nzoom.addEventListener(\'input\',redraw);pan.addEventListener(\'input\',redraw);document.getElementById(\'reset\').addEventListener(\'click\',()=>{zoom.value=1;pan.value=50;redraw();});\nredraw();\nconst toggle=document.getElementById(\'showVariants\');if(toggle){toggle.addEventListener(\'change\',()=>{document.getElementById(\'variantLayer\').style.display=toggle.checked?\'\':\'none\';});}\n</script></body></html>'
