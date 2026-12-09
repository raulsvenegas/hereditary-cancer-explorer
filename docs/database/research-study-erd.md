# Research Study Database

Generated from the live MySQL schema metadata.

Only declared foreign key relationships are drawn.

```mermaid
erDiagram
    hereditary_cancer_etl__study_acmg_web_cache {
        varchar study_hgvs PK
        varchar gene_symbol
        varchar franklin_classification
        json acmg_criteria
        varchar identity_status
        varchar annotation_source
    }
    hereditary_cancer_etl__study_clingen_web_cache {
        char source_sha256
        varchar association_id
        varchar gene_symbol
        longtext disease_name
        longtext franklin_evidence
        longtext external_source
        longtext external_evidence
        longtext inheritance
        longtext assertion_date
        longtext source_url
    }
    hereditary_cancer_etl__study_extended_records {
        char snapshot_sha256 PK, FK
        varchar section_name PK
        int record_number PK
        char record_sha256
        varchar gene_symbol
        varchar variant_id
        varchar association_id
        json payload
        timestamp imported_at
    }
    hereditary_cancer_etl__study_extended_snapshots {
        char snapshot_sha256 PK
        char json_sha256
        char catalog_sha256
        varchar genome_assembly
        int genomic_alleles
        int hgvs_references
        int total_records
        json metadata
        timestamp imported_at
    }
    hereditary_cancer_etl__study_extended_variant_links {
        char snapshot_sha256 PK, FK
        varchar study_hgvs PK
        varchar gene_symbol
        varchar variant_id
        varchar resolution_status
    }
    hereditary_cancer_etl__study_gene_disease_web_cache {
        char source_sha256
        varchar association_id
        varchar gene_symbol
        longtext disease_name
        longtext omim_id
        longtext mondo_id
        longtext evidence_level
        longtext inheritance
        longtext franklin_url
        longtext evidence_scope
        json reference_links
        longtext context_type
        json cancer_types
    }
    hereditary_cancer_etl__study_gnomad_frequencies {
        char source_sha256 PK, FK
        varchar study_hgvs PK, FK
        int frequency_number PK
        varchar gene_symbol
        varchar variant_id
        varchar population_database
        varchar dataset
        varchar dataset_id
        varchar release_family
        varchar exact_release
        varchar population_group
        bigint allele_count
        bigint allele_number
        double allele_frequency
        bigint homozygote_count
        varchar frequency_status
        text gnomad_url
        json payload
        timestamp imported_at
    }
    hereditary_cancer_etl__study_gnomad_variants {
        char source_sha256 PK
        varchar study_hgvs PK
        varchar gene_symbol
        varchar variant_id
        varchar dataset_id
        varchar query_status
        varchar validation_status
        varchar original_resolution_status
        text gnomad_url
        varchar downloaded_at
        json payload
        timestamp imported_at
    }
    hereditary_cancer_etl__study_population_web_cache {
        varchar study_hgvs
        varchar gene_symbol
        longtext allele_key
        longtext population_database
        longtext population_group
        longtext dataset
        longtext release_family
        longtext exact_release
        longtext allele_count
        longtext allele_number
        longtext allele_frequency
        longtext homozygote_count
        longtext franklin_percent
        longtext frequency_status
        longtext reporting_source
        longtext gnomad_url
        longtext franklin_url
    }
    hereditary_cancer_etl__study_pubmed_association_links {
        char snapshot_sha256 PK, FK
        int link_number PK
        varchar pmid FK
        varchar association_id
        varchar gene_symbol
        text disease_name
        varchar quality_status
        varchar scientific_relevance
        tinyint source_link_confirmed
        tinyint omim_disease_collision
        tinyint omim_mapping_collision
        tinyint review_required
        json payload
    }
    hereditary_cancer_etl__study_pubmed_publications {
        char snapshot_sha256 PK, FK
        varchar pmid PK
        text title
        json authors
        text journal
        varchar journal_abbreviation
        smallint publication_year
        varchar publication_month
        varchar publication_day
        text doi
        varchar pmcid
        json publication_types
        json related_publication_notices
        varchar retrieval_status
        text source_url
        varchar retrieved_at
        json payload
    }
    hereditary_cancer_etl__study_pubmed_snapshots {
        char snapshot_sha256 PK
        char extended_snapshot_sha256 FK
        char pubmed_sha256
        char quality_sha256
        int publication_count
        int retrieved_count
        int association_count
        json metadata
        timestamp imported_at
    }
    hereditary_cancer_etl__study_vep_transcripts {
        char source_sha256 PK, FK
        varchar study_hgvs PK, FK
        int transcript_number PK
        varchar gene_symbol
        varchar gene_id
        varchar transcript_id
        varchar protein_id
        text hgvsc
        text hgvsp
        text amino_acids
        text codons
        int protein_start
        int protein_end
        json consequence_terms
        varchar impact
        varchar biotype
        varchar mane_select
        varchar mane_plus_clinical
        tinyint canonical
        varchar sift_prediction
        double sift_score
        varchar polyphen_prediction
        double polyphen_score
        tinyint exact_study_transcript
        tinyint preferred_annotation
        json payload
        timestamp imported_at
    }
    hereditary_cancer_etl__study_vep_variants {
        char source_sha256 PK
        varchar study_hgvs PK
        varchar gene_symbol
        varchar original_resolution_status
        varchar validation_status
        tinyint genomic_match
        int transcript_count
        int exact_transcript_count
        tinyint matched_protein_change
        varchar downloaded_at
        json payload
        timestamp imported_at
    }
    hereditary_cancer_etl__study_web_catalog_cache {
        varchar study_hgvs PK
        varchar gene_symbol
        bigint clinvar_id
        longtext clinvar_classification
        longtext franklin_classification
        longtext molecular_consequence
        longtext clinvar_conditions
        longtext genome_assembly
        longtext chromosome
        bigint genomic_position
        longtext reference_allele
        longtext alternative_allele
        varchar variant_category
        varchar image_filename
        varchar clinvar_url
        varchar resolution_status
        int has_genomic_image
    }
    hereditary_cancer_etl__study_extended_snapshots ||--o{ hereditary_cancer_etl__study_extended_records : "fk_extended_record_snapshot"
    hereditary_cancer_etl__study_extended_snapshots ||--o{ hereditary_cancer_etl__study_extended_variant_links : "fk_extended_link_snapshot"
    hereditary_cancer_etl__study_gnomad_variants ||--o{ hereditary_cancer_etl__study_gnomad_frequencies : "fk_gnomad_variant"
    hereditary_cancer_etl__study_pubmed_publications ||..o{ hereditary_cancer_etl__study_pubmed_association_links : "fk_pubmed_link_publication"
    hereditary_cancer_etl__study_pubmed_snapshots ||--o{ hereditary_cancer_etl__study_pubmed_publications : "fk_pubmed_publication_snapshot"
    hereditary_cancer_etl__study_extended_snapshots ||..o{ hereditary_cancer_etl__study_pubmed_snapshots : "fk_pubmed_extended_snapshot"
    hereditary_cancer_etl__study_vep_variants ||--o{ hereditary_cancer_etl__study_vep_transcripts : "fk_vep_variant"
```

Relationships requiring manual cardinality review: 0
