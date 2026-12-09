# Data Sources and Governance

## Integrated scientific resources

| Resource | Scientific role |
|---|---|
| ClinVar | Clinical variant classification evidence |
| Ensembl | Genomic and transcript reference annotations |
| Ensembl VEP | Variant consequence annotation |
| UniProt | Protein sequences and functional annotations |
| AlphaFold DB | Predicted protein reference structures |
| NCBI RefSeq | Reference nucleotide and protein sequences |
| gnomAD | Population genetic variation information |
| ClinGen | Gene-disease validity and clinical evidence |
| GenCC | Gene-disease association evidence |
| MONDO | Disease identifiers and ontology mappings |
| PubMed | Scientific bibliographic metadata |
| Franklin | Available study-specific classification evidence |

## Reference websites

- [NCBI ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/)
- [Ensembl](https://www.ensembl.org/)
- [Ensembl VEP](https://www.ensembl.org/info/docs/tools/vep/)
- [UniProt](https://www.uniprot.org/)
- [AlphaFold DB](https://alphafold.ebi.ac.uk/)
- [NCBI RefSeq](https://www.ncbi.nlm.nih.gov/refseq/)
- [gnomAD](https://gnomad.broadinstitute.org/)
- [ClinGen](https://clinicalgenome.org/)
- [GenCC](https://thegencc.org/)
- [MONDO](https://mondo.monarchinitiative.org/)
- [PubMed](https://pubmed.ncbi.nlm.nih.gov/)

## Data separation

The application distinguishes public reference
resources from restricted research records.

Repository source code and database schemas
do not include the complete scientific database
contents.

Original research datasets must be handled
according to applicable permissions and data
governance requirements.

A local research-mode switch is not equivalent
to remote user authentication.

## Redistribution

Scientific database content remains subject
to its respective provider terms, licenses
and attribution requirements.

Source code publication does not automatically
authorize the redistribution of underlying data.

Dataset-specific redistribution rights must be
reviewed before publishing database snapshots.

In particular, restricted study-specific source
exports must not be redistributed without the
necessary authorization.

## Third-party software

The bundled visualization libraries and fonts
are documented in:

[Third-party notices](../THIRD_PARTY_NOTICES.md)

Third-party licenses do not establish a license
for the original project code.

## Scientific responsibility

The platform is intended for research and
educational use.

No computational classification or structural
prediction independently establishes a clinical
diagnosis.
