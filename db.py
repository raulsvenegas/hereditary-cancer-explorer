
import json
import re

import mysql.connector

from urllib.parse import urlparse


# ==========================================
# DATABASE CONNECTIONS
# ==========================================

def get_connection(password):


    # Production connection configuration.
    import os

    if os.environ.get("HCE_PUBLIC_DEPLOYMENT") == "1":

        return mysql.connector.connect(
            host=os.environ["HCE_DB_HOST"],
            port=int(os.environ.get("HCE_DB_PORT", "3306")),
            user=os.environ["HCE_DB_USER"],
            password=os.environ["HCE_DB_PASSWORD"],
            database=os.environ["HCE_DB_NAME"],
            connection_timeout=10
        )

    return mysql.connector.connect(
        host="localhost",
        user="flask_reader",
        password=password,
        database="hereditary_cancer_l10"
    )


def get_study_connection(password):


    import os

    if os.environ.get("HCE_PUBLIC_DEPLOYMENT") == "1":

        raise PermissionError(
            "Study database access is disabled "
            "in the public deployment."
        )

    return mysql.connector.connect(
        host="localhost",
        user="flask_study_reader",
        password=password,
        database="hereditary_cancer_etl"
    )


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def fetch_rows(password, sql, params=(), study=False):

    connector = (
        get_study_connection
        if study else get_connection
    )

    with connector(password) as connection:
        with connection.cursor(dictionary=True) as cursor:

            cursor.execute(sql, params)

            return cursor.fetchall()


def fetch_one(password, sql, params=(), study=False):

    rows = fetch_rows(
        password, sql, params, study
    )

    return rows[0] if rows else None


def parse_json_list(value):

    if isinstance(value, (str, bytes, bytearray)):

        try:
            value = json.loads(value)

        except (ValueError, TypeError):
            return []

    return value if isinstance(value, list) else []


def clean_value(value):

    if isinstance(value, str):

        if value.strip().lower() in (
            "", "null", "none"
        ):
            return None

    return value


def safe_url(value, allowed_hosts):

    if not isinstance(value, str):
        return None

    try:
        parsed = urlparse(value)

        if (
            parsed.scheme == "https"
            and parsed.hostname in allowed_hosts
        ):
            return value

    except ValueError:
        pass

    return None


# ==========================================
# DATABASE STATISTICS
# ==========================================

def get_genes(password):

    rows = fetch_rows(password, """
        SELECT gene_symbol
        FROM genes
        ORDER BY gene_symbol
    """)

    return [row["gene_symbol"] for row in rows]


def get_statistics(password):

    return fetch_one(password, """
        SELECT
            (SELECT COUNT(*) FROM genes)
                AS genes,

            (SELECT COUNT(*) FROM clinvar_variants)
                AS variants,

            (SELECT COUNT(*) FROM uniprot_proteins)
                AS proteins,

            (SELECT COUNT(*) FROM source_databases)
                AS sources
    """)


def get_variants_by_gene(password):

    return fetch_rows(password, """
        SELECT
            g.gene_symbol,
            COUNT(v.clinvar_variation_id)
                AS variant_count

        FROM genes g

        LEFT JOIN clinvar_variants v
            ON g.gene_symbol = v.gene_symbol

        GROUP BY g.gene_symbol

        ORDER BY g.gene_symbol
    """)


# ==========================================
# GENE AND PROTEIN PROFILES
# ==========================================

def get_gene_profile(password, gene):

    return fetch_one(password, """
        SELECT *
        FROM genes
        WHERE gene_symbol = %s
    """, (gene,))


def get_gene_proteins(password, gene):

    return fetch_rows(password, """
        SELECT *
        FROM uniprot_proteins
        WHERE gene_symbol = %s
        ORDER BY reviewed DESC, uniprot_accession
    """, (gene,))


# ==========================================
# PUBLIC CLINVAR EXPLORER
# ==========================================

def search_gene(
    password,
    gene,
    page=1,
    page_size=25,
    query=""
):

    return fetch_rows(password, """
        SELECT
            v.gene_symbol,
            v.clinvar_variation_id,
            v.variant_description,
            v.clinical_significance,
            v.associated_condition,
            v.molecular_consequence,
            v.genome_assembly,
            v.chromosome,
            v.genomic_position,
            v.reference_allele,
            v.alternative_allele,
            v.franklin_url,
            v.source_url,
            p.uniprot_accession,
            p.protein_name

        FROM clinvar_variants v

        LEFT JOIN uniprot_proteins p
            ON p.uniprot_accession = (
                SELECT p2.uniprot_accession
                FROM uniprot_proteins p2
                WHERE p2.gene_symbol = v.gene_symbol
                ORDER BY
                    p2.reviewed DESC,
                    p2.uniprot_accession
                LIMIT 1
            )

        WHERE v.gene_symbol = %s

        AND (
            %s = ''
            OR LOCATE(%s, v.variant_description) > 0
            OR CAST(v.clinvar_variation_id AS CHAR) = %s
        )

        ORDER BY v.clinvar_variation_id

        LIMIT %s OFFSET %s

    """, (
        gene,
        query,
        query,
        query,
        page_size,
        (page - 1) * page_size
    ))


def public_gene_counts(password, gene, query=""):

    return fetch_rows(password, """
        SELECT
            clinical_significance,
            COUNT(*) AS total

        FROM clinvar_variants

        WHERE gene_symbol = %s

        AND (
            %s = ''
            OR LOCATE(%s, variant_description) > 0
            OR CAST(clinvar_variation_id AS CHAR) = %s
        )

        GROUP BY clinical_significance

    """, (
        gene,
        query,
        query,
        query
    ))


# ==========================================
# RESEARCH STUDY CATALOG
# ==========================================

def get_study_variants(password, gene):

    return fetch_rows(password, """
        SELECT
            study_hgvs,
            gene_symbol,
            clinvar_classification,
            franklin_classification,
            molecular_consequence,
            resolution_status,
            has_genomic_image

        FROM study_web_catalog_cache

        WHERE gene_symbol = %s

        ORDER BY study_hgvs

    """, (gene,), study=True)


def get_study_variant(password, hgvs):

    return fetch_one(password, """
        SELECT *
        FROM study_web_catalog_cache
        WHERE study_hgvs = %s

    """, (hgvs,), study=True)


def get_study_overview(password):

    return fetch_one(password, """
        SELECT
            COUNT(*) AS references_total,

            COALESCE(
                SUM(has_genomic_image), 0
            ) AS images_total

        FROM study_web_catalog_cache

    """, study=True)


# ==========================================
# OMIM AND GENE-DISEASE ASSOCIATIONS
# ==========================================

def get_study_gene_diseases(password, gene):

    if not gene:
        return []

    rows = fetch_rows(password, """
        SELECT
            association_id,
            gene_symbol,
            disease_name,
            omim_id,
            mondo_id,
            evidence_level,
            inheritance,
            evidence_scope,
            context_type,
            cancer_types

        FROM study_gene_disease_web_cache

        WHERE gene_symbol = %s

        ORDER BY
            CASE evidence_level
                WHEN 'Definitive' THEN 1
                WHEN 'Strong' THEN 2
                WHEN 'Moderate' THEN 3
                WHEN 'Supportive' THEN 4
                WHEN 'Limited' THEN 5
                WHEN 'Disputed' THEN 6
                WHEN 'Refuted' THEN 7
                ELSE 8
            END,

            disease_name,
            association_id

    """, (gene,), study=True)

    for row in rows:

        row["cancer_types"] = parse_json_list(
            row["cancer_types"]
        )

        row["omim_id"] = clean_value(
            row["omim_id"]
        )

        row["mondo_id"] = clean_value(
            row["mondo_id"]
        )

        match = re.fullmatch(
            r"(?:OMIM:)?(\d{6})",
            str(row["omim_id"] or "").strip()
        )

        row["omim_url"] = (
            "https://www.omim.org/entry/"
            + match.group(1)
            if match else None
        )

    return rows


# ==========================================
# CLINGEN EXTERNAL CURATIONS
# ==========================================

def get_study_clingen(password, gene):

    if not gene:
        return []

    rows = fetch_rows(password, """
        SELECT
            association_id,
            gene_symbol,
            disease_name,
            franklin_evidence,
            external_source,
            external_evidence,
            inheritance,
            assertion_date,
            source_url

        FROM study_clingen_web_cache

        WHERE gene_symbol = %s

        ORDER BY
            disease_name,
            assertion_date DESC

    """, (gene,), study=True)

    seen = set()

    for row in rows:

        key = (
            row["association_id"],
            row["external_source"]
        )

        row["latest_imported"] = key not in seen

        seen.add(key)

        franklin = (
            row["franklin_evidence"] or ""
        ).strip()

        external = (
            row["external_evidence"] or ""
        ).strip()

        if franklin == "No Known":

            franklin = (
                "No Known Disease Relationship"
            )

        if not franklin or not external:

            comparison = "Not comparable"

        elif franklin.casefold() == external.casefold():

            comparison = "Concordant"

        else:

            comparison = "Different evidence levels"

        row["comparison"] = comparison

        row["source_url"] = safe_url(
            row["source_url"],
            {"search.clinicalgenome.org"}
        )

    return rows


# ==========================================
# FRANKLIN ACMG EVIDENCE
# ==========================================

def get_study_acmg(password, hgvs):

    row = fetch_one(password, """
        SELECT
            study_hgvs,
            gene_symbol,
            franklin_classification,
            acmg_criteria,
            identity_status,
            annotation_source

        FROM study_acmg_web_cache

        WHERE study_hgvs = %s

    """, (hgvs,), study=True)

    if row is None:
        return None

    row["acmg_criteria"] = [
        criterion

        for criterion in parse_json_list(
            row["acmg_criteria"]
        )

        if isinstance(criterion, dict)
    ]

    return row


# ==========================================
# GNOMAD POPULATION FREQUENCIES
# ==========================================

def get_study_population(password, hgvs):

    rows = fetch_rows(password, """
        SELECT
            allele_key,
            population_database,
            population_group,
            dataset,
            release_family,
            exact_release,
            allele_count,
            allele_number,
            allele_frequency,
            homozygote_count,
            franklin_percent,
            frequency_status,
            reporting_source,
            gnomad_url,
            franklin_url

        FROM study_population_web_cache

        WHERE study_hgvs = %s

        ORDER BY
            population_database,
            dataset,
            population_group

    """, (hgvs,), study=True)

    for row in rows:

        for key in row:

            row[key] = clean_value(row[key])

        row["gnomad_url"] = safe_url(
            row["gnomad_url"],
            {
                "gnomad.broadinstitute.org",
                "gnomad-browser.broadinstitute.org"
            }
        )

        row["franklin_url"] = safe_url(
            row["franklin_url"],
            {"franklin.genoox.com"}
        )

    return rows
