# Public Reference Database

Generated from the live MySQL schema metadata.

Only declared foreign key relationships are drawn.

```mermaid
erDiagram
    hereditary_cancer_l10__alphafold_models {
        varchar model_id PK
        smallint model_version PK
        varchar uniprot_accession FK
        varchar coverage_type
        smallint fragment_number
        int canonical_start
        int canonical_end
        int model_position_start
        int model_position_end
        int residue_count
        decimal mean_plddt
        decimal minimum_plddt
        decimal maximum_plddt
        char sequence_sha256
        char fragment_sequence_sha256
        char pdb_sha256
        mediumblob pdb_gzip
        text source_url
        varchar validation_status
        json metadata_json
    }
    hereditary_cancer_l10__alphafold_residues {
        varchar model_id PK, FK
        smallint model_version PK, FK
        int model_position PK
        int canonical_position
        varchar chain_id
        char amino_acid
        varchar residue_name
        decimal x
        decimal y
        decimal z
        decimal plddt
        varchar confidence_category
    }
    hereditary_cancer_l10__clingen_gene_validity {
        char source_sha256 PK
        int record_number PK
        varchar gene_symbol
        varchar hgnc_id
        text disease_name
        varchar mondo_id
        varchar inheritance
        varchar evidence_level
        text expert_panel
        varchar sop_version
        varchar assertion_date
        text source_url
        varchar downloaded_at
        json payload
        timestamp imported_at
    }
    hereditary_cancer_l10__clinvar_variants {
        int clinvar_variation_id PK
        varchar gene_symbol FK
        text variant_description
        text clinical_significance
        mediumtext associated_condition
        varchar source_code FK
        varchar source_url
        varchar molecular_consequence
        varchar genome_assembly
        varchar chromosome
        bigint genomic_position
        text reference_allele
        text alternative_allele
        varchar franklin_url
        varchar variant_type
        varchar review_status
    }
    hereditary_cancer_l10__ensembl_exons {
        char exon_key PK
        varchar exon_id
        int exon_version
        varchar assembly
        varchar chromosome
        bigint genomic_start
        bigint genomic_end
        tinyint strand
    }
    hereditary_cancer_l10__ensembl_genes {
        varchar gene_id PK
        int gene_version
        varchar gene_symbol
        varchar assembly
        varchar chromosome
        bigint genomic_start
        bigint genomic_end
        tinyint strand
        varchar biotype
        text description
        varchar canonical_transcript
        varchar source
        text source_url
        varchar retrieved_at
        char response_sha256
        varchar coordinate_system
        varchar validation_status
    }
    hereditary_cancer_l10__ensembl_transcript_exons {
        varchar transcript_id PK, FK
        int exon_rank PK
        char exon_key FK
    }
    hereditary_cancer_l10__ensembl_transcripts {
        varchar transcript_id PK
        int transcript_version
        varchar gene_id FK
        varchar display_name
        varchar chromosome
        bigint genomic_start
        bigint genomic_end
        tinyint strand
        varchar biotype
        int transcript_length
        tinyint is_canonical
        varchar translation_id
        int translation_version
        bigint translation_start_raw
        bigint translation_end_raw
        int protein_length
    }
    hereditary_cancer_l10__ensembl_uniprot_validations {
        varchar uniprot_accession PK, FK
        int mapping_rank PK, FK
        varchar map_id FK
        varchar ensembl_gene_id
        varchar ensembl_transcript_id
        varchar ensembl_protein_id
        varchar uniprot_isoform_id
        varchar local_gene_id
        varchar local_transcript_id
        varchar local_protein_id
        varchar local_status
        varchar gene_version_status
        varchar isoform_status
        varchar coordinate_status
        tinyint preliminary_genomic_eligible
        int ensembl_release
        varchar uniprot_release
        char ensembl_sha256
        json metadata_json
    }
    hereditary_cancer_l10__gencc_gene_disease {
        char source_sha256 PK
        varchar sgc_id PK
        varchar version_number PK
        varchar gene_symbol
        varchar hgnc_id
        text disease_name
        varchar disease_id
        varchar original_disease_id
        json mondo_ids
        json omim_ids
        varchar evidence_level
        varchar classification_id
        varchar inheritance
        varchar inheritance_id
        varchar submitter
        varchar submitter_id
        varchar assertion_date
        text public_report_url
        text assertion_criteria_url
        text pubmed_ids
        varchar downloaded_at
        json payload
        timestamp imported_at
    }
    hereditary_cancer_l10__genes {
        varchar gene_symbol PK
        varchar research_topic
        varchar official_gene_name
        varchar hgnc_id
        varchar chromosome
        varchar hgnc_url
    }
    hereditary_cancer_l10__mondo_omim_mappings {
        char source_sha256 PK
        varchar mondo_id PK
        varchar omim_id PK
        json gene_symbols
        varchar mapping_predicate
        text mapping_justification
        varchar mapping_source
        text source_url
        varchar downloaded_at
        tinyint already_present_in_gencc
        tinyint requires_review
        json payload
        timestamp imported_at
    }
    hereditary_cancer_l10__previous_study_summary {
        varchar cancer_scope_original PK
        varchar genetic_outcome_original PK
        int number_of_cases
    }
    hereditary_cancer_l10__protein_coordinate_maps {
        varchar map_id PK
        varchar uniprot_accession FK
        varchar mapping_method
        int ensembl_release
        varchar uniprot_release
        int canonical_length
        int isoform_length
        char canonical_sha256
        char isoform_sha256
        longtext isoform_sequence
        int mapped_residues
        int unmapped_residues
        decimal mapping_coverage
        varchar validation_status
        json metadata_json
    }
    hereditary_cancer_l10__protein_residue_mappings {
        varchar map_id PK, FK
        int isoform_position PK
        char isoform_amino_acid
        int canonical_position
        char canonical_amino_acid
        varchar mapping_status
        varchar feature_id
    }
    hereditary_cancer_l10__pubmed_association_links {
        char snapshot_sha256 PK, FK
        char association_id PK
        varchar pmid FK
        varchar gene_symbol FK
        text disease_name
        varchar quality_status
        varchar scientific_relevance
        tinyint source_link_confirmed
        tinyint review_required
        json original_sources
    }
    hereditary_cancer_l10__pubmed_publications {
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
        json quality_flags
        varchar retrieval_status
        text source_url
        varchar retrieved_at
    }
    hereditary_cancer_l10__pubmed_snapshots {
        char snapshot_sha256 PK
        char catalogue_sha256
        char metadata_sha256
        json gencc_source_hashes
        int publication_count
        int retrieved_count
        int association_count
        int citation_link_count
        json metadata
        timestamp imported_at
    }
    hereditary_cancer_l10__refseq_alignment_audits {
        int reference_id PK, FK
        varchar alignment_status
        char source_sha256
        json audit_json
    }
    hereditary_cancer_l10__refseq_protein_sequences {
        char sequence_sha256 PK
        longtext amino_acid_sequence
        int protein_length
    }
    hereditary_cancer_l10__refseq_references {
        int reference_id PK
        varchar gene_symbol FK
        varchar refseq_transcript
        varchar refseq_protein
        char sequence_sha256 FK
        varchar map_id FK
        varchar reference_source
        varchar validation_status
        varchar catalogue_name
        char catalogue_sha256
        json metadata_json
    }
    hereditary_cancer_l10__source_databases {
        varchar source_code PK
        varchar database_name
        varchar institution
        varchar home_url
    }
    hereditary_cancer_l10__uniprot_ensembl_mappings {
        varchar uniprot_accession PK, FK
        int mapping_rank PK
        varchar ensembl_xref_id
        varchar ensembl_gene_id
        varchar ensembl_protein_id
        varchar uniprot_isoform_id
        varchar mapping_status
        json mapping_json
    }
    hereditary_cancer_l10__uniprot_feature_evidence {
        varchar uniprot_accession PK, FK
        int feature_rank PK, FK
        int evidence_rank PK
        varchar evidence_code
        varchar evidence_source
        varchar source_identifier
        json evidence_json
    }
    hereditary_cancer_l10__uniprot_features {
        varchar uniprot_accession PK, FK
        int feature_rank PK
        varchar feature_id
        varchar feature_type
        text description
        int position_start
        int position_end
        varchar start_modifier
        varchar end_modifier
        varchar sequence_reference
        tinyint canonical_exact
        json feature_json
    }
    hereditary_cancer_l10__uniprot_proteins {
        varchar uniprot_accession PK
        varchar gene_symbol FK
        text protein_name
        varchar organism
        tinyint reviewed
        varchar source_code FK
        varchar source_url
        text protein_function
        int protein_length
        varchar ensembl_id
    }
    hereditary_cancer_l10__uniprot_references {
        varchar uniprot_accession PK, FK
        longtext amino_acid_sequence
        int protein_length
        int sequence_version
        int entry_version
        char sequence_sha256
        varchar source
        text source_url
        varchar retrieved_at
        char response_sha256
        varchar uniprot_release
        varchar coordinate_system
        varchar validation_status
    }
    hereditary_cancer_l10__uniprot_references ||..o{ hereditary_cancer_l10__alphafold_models : "alphafold_models_ibfk_1"
    hereditary_cancer_l10__alphafold_models ||--o{ hereditary_cancer_l10__alphafold_residues : "alphafold_residues_ibfk_1"
    hereditary_cancer_l10__genes ||..o{ hereditary_cancer_l10__clinvar_variants : "fk_variant_gene"
    hereditary_cancer_l10__source_databases ||..o{ hereditary_cancer_l10__clinvar_variants : "fk_variant_source"
    hereditary_cancer_l10__ensembl_transcripts ||--o{ hereditary_cancer_l10__ensembl_transcript_exons : "ensembl_transcript_exons_ibfk_1"
    hereditary_cancer_l10__ensembl_exons ||..o{ hereditary_cancer_l10__ensembl_transcript_exons : "ensembl_transcript_exons_ibfk_2"
    hereditary_cancer_l10__ensembl_genes ||..o{ hereditary_cancer_l10__ensembl_transcripts : "ensembl_transcripts_ibfk_1"
    hereditary_cancer_l10__uniprot_ensembl_mappings ||--o| hereditary_cancer_l10__ensembl_uniprot_validations : "ensembl_uniprot_validations_ibfk_1"
    hereditary_cancer_l10__protein_coordinate_maps ||..o{ hereditary_cancer_l10__ensembl_uniprot_validations : "ensembl_uniprot_validations_ibfk_2"
    hereditary_cancer_l10__uniprot_references ||..o{ hereditary_cancer_l10__protein_coordinate_maps : "protein_coordinate_maps_ibfk_1"
    hereditary_cancer_l10__protein_coordinate_maps ||--o{ hereditary_cancer_l10__protein_residue_mappings : "protein_residue_mappings_ibfk_1"
    hereditary_cancer_l10__genes ||..o{ hereditary_cancer_l10__pubmed_association_links : "fk_pubmed_link_gene"
    hereditary_cancer_l10__pubmed_publications ||..o{ hereditary_cancer_l10__pubmed_association_links : "fk_pubmed_link_publication"
    hereditary_cancer_l10__pubmed_snapshots ||--o{ hereditary_cancer_l10__pubmed_publications : "fk_pubmed_snapshot"
    hereditary_cancer_l10__refseq_references ||--o| hereditary_cancer_l10__refseq_alignment_audits : "fk_refseq_alignment_reference"
    hereditary_cancer_l10__genes ||..o{ hereditary_cancer_l10__refseq_references : "fk_refseq_gene"
    hereditary_cancer_l10__protein_coordinate_maps |o..o{ hereditary_cancer_l10__refseq_references : "fk_refseq_map"
    hereditary_cancer_l10__refseq_protein_sequences ||..o{ hereditary_cancer_l10__refseq_references : "fk_refseq_sequence"
    hereditary_cancer_l10__uniprot_references ||--o{ hereditary_cancer_l10__uniprot_ensembl_mappings : "uniprot_ensembl_mappings_ibfk_1"
    hereditary_cancer_l10__uniprot_features ||--o{ hereditary_cancer_l10__uniprot_feature_evidence : "uniprot_feature_evidence_ibfk_1"
    hereditary_cancer_l10__uniprot_references ||--o{ hereditary_cancer_l10__uniprot_features : "uniprot_features_ibfk_1"
    hereditary_cancer_l10__genes ||..o{ hereditary_cancer_l10__uniprot_proteins : "fk_protein_gene"
    hereditary_cancer_l10__source_databases ||..o{ hereditary_cancer_l10__uniprot_proteins : "fk_protein_source"
    hereditary_cancer_l10__uniprot_proteins ||--o| hereditary_cancer_l10__uniprot_references : "uniprot_references_ibfk_1"
```

Relationships requiring manual cardinality review: 0
