# Database Architecture

Hereditary Cancer Explorer uses two separate
MySQL databases, integrated through the Flask
application layer.

## Architecture metrics

| Metric | Public reference | Research study | Total |
|---|---:|---:|---:|
| Tables | 27 | 15 | 42 |
| Columns | 302 | 195 | 497 |
| Index entries | 103 | 60 | 163 |
| Foreign key constraints | 24 | 7 | 31 |

No cross-schema foreign keys are declared.

Index entries refer to indexed column entries,
not the number of distinct indexes.

## Entity-relationship diagrams

- [Complete architecture](complete-architecture.md)
- [Public reference database](public-reference-erd.md)
- [Research study database](research-study-erd.md)
- [Data dictionary](data-dictionary.md)

All diagrams were derived from live MySQL metadata.
Only declared foreign keys are represented as
physical relational constraints.

Application-level associations are not necessarily
represented by database foreign keys.

## Schema installation

The repository provides two schema-only SQL scripts:

- [Public reference schema](../../database/schema/public_reference.sql)
- [Research study schema](../../database/schema/research_study.sql)

The scripts preserve column types, primary keys,
foreign keys and index definitions extracted from
the original databases.

Tables are ordered according to their foreign key
dependencies.

Run each script only against a new, empty database
with the appropriate name and permissions.

The application expects:

- `hereditary_cancer_l10`
- `hereditary_cancer_etl`

Schema creation does not populate scientific data.

Database population requires the corresponding
reference datasets and authorized research data.

## Data governance

Patient-level records, restricted research exports,
database passwords and credentials are not included
in the schema documentation.

The study database must remain unavailable to
unauthorized users.

## Validation scope

Schema definitions and relationship metadata were
extracted from the working MySQL implementation.

Both installation scripts have been successfully
executed against an isolated MySQL 8.0 instance.

Database population and independent reproducibility
remain separate validation steps.
