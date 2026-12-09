# Installation and User Guide

## System requirements

- Python 3.14, as used in the development environment.
- MySQL 8.0.
- Git.
- A modern web browser.
- Access to the corresponding biological reference data.

The repository includes version-pinned Python
dependencies in `requirements.txt`.

## 1. Clone the repository

```bash
git clone https://github.com/raulsvenegas/hereditary-cancer-explorer.git
cd hereditary-cancer-explorer
```

## 2. Create a Python environment

Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Linux or macOS, using a compatible Python installation:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Cross-platform installation has not yet been
independently validated.

## 3. Configure MySQL

The application uses two database environments:

- `hereditary_cancer_l10`
- `hereditary_cancer_etl`

Create empty databases and configure the appropriate
MySQL accounts and permissions.

Review the connection settings in `db.py`.
Use dedicated read-only application accounts rather
than administrative credentials.

The schema definitions are available at:

- [Public reference schema](../database/schema/public_reference.sql)
- [Research study schema](../database/schema/research_study.sql)

Import each SQL file into its corresponding empty
database using MySQL Workbench or an equivalent
MySQL client.

Do not execute these installation scripts against
an existing populated production database.

## 4. Populate scientific reference data

The schema files define the relational structure.
They do not populate the scientific tables.

A compatible reference database snapshot or a
complete reconstruction of the reference datasets
is required for the application to function.

Research mode additionally requires authorized
study data.

The repository includes scientific processing
and validation modules, but a complete independent
data reconstruction has not yet been demonstrated.

## 5. Run the application

Public reference mode, on Windows:

```powershell
.venv\Scripts\python.exe app.py
```

Authorized local research mode:

```powershell
.venv\Scripts\python.exe app.py --study
```

Enter the appropriate MySQL credentials when prompted.

Open:

http://127.0.0.1:5000

Keep research mode restricted to a trusted local
environment.

Do not expose the Flask development server directly
to the internet.

## 6. Explore the application

| Module | Route |
|---|---|
| Homepage | `/` |
| Gene Profile | `/science` |
| Genome Explorer | `/genome` |
| Protein Explorer | `/protein` |
| Coordinate Mapper | `/coordinates` |
| Molecular 3D | `/molecular` |
| Cancer Explorer | `/cancer` |
| Disease Network | `/diseases` |
| Literature Explorer | `/literature` |
| Original Research | `/research` |
| Research Dashboard | `/study/research` |
| Classification | `/classification` |
| Study Molecular Explorer | `/study/molecular` |
| Study Literature | `/study/literature` |

Research routes require the local research mode.

## 7. Reproducibility status

The application has been tested in an independent
local repository directory using the existing MySQL
databases.

A complete clean-machine installation with newly
populated reference databases remains pending.
