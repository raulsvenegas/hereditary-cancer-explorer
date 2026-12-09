# Scientific Methodology

## Research objective

Hereditary Cancer Explorer integrates heterogeneous
biological reference resources into a relational
bioinformatics platform for hereditary cancer research.

The methodology connects genetic variation,
transcript annotation, clinical evidence, protein
references and structural interpretation.

## 1. Genomic reference integration

The reference catalogue comprises 68 genes.

Ensembl reference information provides:

- Genomic coordinates.
- Transcript identifiers.
- Exon organization.
- Canonical transcript annotations.
- Translation and protein identifiers.

The reference architecture includes:

- 2,849 transcript records.
- 6,212 exon records.
- 40,284 transcript-exon associations.

Assembly and transcript identity must be preserved
during subsequent coordinate interpretation.

## 2. Variant annotation

The research catalogue contains 103 original
HGVS references representing 58 genes.

Ensembl VEP annotations provide transcript-level
consequences.

The validated local snapshot contains 6,587
transcript annotation records.

Preferred transcript annotations were identified
for 102 original references.

Counts of original HGVS references must not be
interpreted as numbers of independent patients
or normalized unique alleles.

## 3. Clinical evidence integration

The application connects ClinVar and available
research-specific classification evidence.

Classification labels are normalized while
retaining combined, conflicting and additional
risk or association categories.

Exact category agreement is assessed only when
both sources contain comparable classifications.

Missing classifications are not interpreted
as benign.

## 4. Protein reference validation

UniProt, Ensembl and RefSeq protein information
is integrated through sequence-aware mappings.

Reference validation includes:

- Protein sequence lengths.
- Sequence SHA-256 checksums.
- Transcript and protein identifiers.
- Residue identity.
- Canonical and isoform coordinates.
- Explicit unresolved mapping states.

The platform contains 69 canonical UniProt
protein references.

## 5. Coordinate mapping

The coordinate mapper translates residue
positions between validated protein references.

The local reference catalogue contains:

- 176 coordinate maps.
- 139,887 residue mapping records.
- 138,231 mapped residue records.
- 1,656 unmapped residue records.

An unresolved position is retained as unresolved
rather than silently assigned to another residue.

## 6. Structural interpretation

AlphaFold reference structures provide
three-dimensional protein context.

The local structural reference audit covers
97 models and 99,619 structural residue records.

Protein coverage comprises 66,019 distinct
canonical residue positions across the reference
protein catalogue.

Fragmented models are not interpreted as a single
complete three-dimensional structure.

pLDDT describes local model confidence and does not
independently establish variant pathogenicity.

## 7. Original molecular analyses

The study workflow includes:

- Missense residue mapping.
- Exact and computational candidate mappings.
- Stop-gained consequence analysis.
- Frameshift consequence analysis.
- Splice-context interpretation.

Computational mapping candidates are explicitly
distinguished from exact sequence mappings.

Reference structures are not mutant structures.

Predicted molecular effects do not establish
experimental functional effects.

## 8. Literature integration

The public literature catalogue connects GenCC
gene-disease evidence with PubMed publications.

Bibliographic retrieval, source provenance,
quality flags and unresolved metadata are
documented separately.

The presence of a publication link does not
independently establish its scientific relevance
to a particular clinical assertion.

## 9. Scientific scope

The platform supports research and education.

It is not a clinically validated diagnostic
system and does not replace professional
clinical variant interpretation.
