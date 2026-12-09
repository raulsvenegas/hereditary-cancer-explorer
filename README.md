# Hereditary Cancer Explorer

An integrated bioinformatics platform for exploring
hereditary cancer-associated genes, genomic annotations,
protein references, molecular structures and
scientific evidence.

## Overview

Hereditary Cancer Explorer connects established
biological databases through a relational data
architecture and interactive scientific explorers.

The platform integrates genomic, transcriptomic,
proteomic, structural and bibliographic information
to support reproducible research workflows.

## Core modules

- Gene Profile
- Genome Explorer
- Protein Explorer
- Protein Coordinate Mapper
- Molecular 3D Explorer
- Cancer and Disease Network
- Scientific Literature Explorer
- Original Research Methodology

## Technology stack

- Python
- Flask
- MySQL
- Plotly
- 3Dmol.js
- HTML, CSS and JavaScript

## Scientific reference sources

- NCBI ClinVar
- Ensembl
- UniProt
- AlphaFold Protein Structure Database
- NCBI RefSeq
- ClinGen
- GenCC
- MONDO
- PubMed

## Data governance

Public reference data and restricted research data
are maintained in separate database environments.

Private research datasets, individual study records,
database credentials and restricted source exports
are not distributed through this repository.

Third-party resources remain subject to their
respective licenses and attribution requirements.

## Research use

This platform is intended for research and
educational purposes. It is not a clinically
validated diagnostic or treatment decision system.

## Project status

The platform has completed a local technical audit.
Scientific limitations, reproducibility instructions,
database architecture and deployment requirements
will be documented before public release.


## Complete scientific implementation

The source code includes two operating modes:

- **Public reference mode:** biological reference
  databases and interactive scientific explorers.

- **Research study mode:** original variant analysis,
  clinical classification, transcript consequences,
  protein mapping and molecular interpretation.

The underlying database architecture comprises
27 reference tables and 15 research tables.

### Scientific validation

The local technical audit verified:

- 68 hereditary cancer-associated reference genes.
- 69 UniProt protein references.
- 97 AlphaFold structural models.
- 66,019 canonical amino acid positions covered.
- 176 protein coordinate maps.
- 139,887 residue mapping records.
- 1,771 PubMed publication records.

Structural predictions and computational mappings
must not be interpreted as clinical diagnoses.

### Research reproducibility

Research algorithms are preserved in the source code.
Database credentials and restricted research datasets
are not included.

Access to study mode requires a separately configured
research database and authorized data.

Database setup instructions, architecture diagrams
and scientific limitations are documented as part
of the academic delivery.


## Database architecture

The platform integrates 42 relational tables:
27 public reference tables and 15 research tables.

- [Database architecture](docs/database/README.md)
- [Complete ER diagram](docs/database/complete-architecture.md)
- [Public reference ER diagram](docs/database/public-reference-erd.md)
- [Research study ER diagram](docs/database/research-study-erd.md)
- [Data dictionary](docs/database/data-dictionary.md)

Schema-only installation scripts are available in
`database/schema/`. Scientific data population is
a separate setup step.
