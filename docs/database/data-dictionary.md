# Database Data Dictionary

Schema metadata extracted from MySQL.
No scientific or clinical row data is included.

## hereditary_cancer_l10

### alphafold_models

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| model_id | `varchar(40)` | NO | PRI |
| model_version | `smallint unsigned` | NO | PRI |
| uniprot_accession | `varchar(20)` | NO | MUL |
| coverage_type | `varchar(20)` | NO | - |
| fragment_number | `smallint unsigned` | YES | - |
| canonical_start | `int unsigned` | NO | - |
| canonical_end | `int unsigned` | NO | - |
| model_position_start | `int` | NO | - |
| model_position_end | `int` | NO | - |
| residue_count | `int unsigned` | NO | - |
| mean_plddt | `decimal(7,4)` | NO | - |
| minimum_plddt | `decimal(5,2)` | NO | - |
| maximum_plddt | `decimal(5,2)` | NO | - |
| sequence_sha256 | `char(64)` | NO | - |
| fragment_sequence_sha256 | `char(64)` | NO | - |
| pdb_sha256 | `char(64)` | NO | - |
| pdb_gzip | `mediumblob` | NO | - |
| source_url | `text` | NO | - |
| validation_status | `varchar(100)` | NO | - |
| metadata_json | `json` | NO | - |

Foreign key column mappings:

- `uniprot_accession` -> `hereditary_cancer_l10.uniprot_references.uniprot_accession` 

### alphafold_residues

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| model_id | `varchar(40)` | NO | PRI |
| model_version | `smallint unsigned` | NO | PRI |
| model_position | `int` | NO | PRI |
| canonical_position | `int unsigned` | NO | - |
| chain_id | `varchar(4)` | NO | - |
| amino_acid | `char(1)` | NO | - |
| residue_name | `varchar(3)` | NO | - |
| x | `decimal(10,3)` | NO | - |
| y | `decimal(10,3)` | NO | - |
| z | `decimal(10,3)` | NO | - |
| plddt | `decimal(5,2)` | NO | - |
| confidence_category | `varchar(20)` | NO | - |

Foreign key column mappings:

- `model_id` -> `hereditary_cancer_l10.alphafold_models.model_id` 
- `model_version` -> `hereditary_cancer_l10.alphafold_models.model_version` 

### clingen_gene_validity

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| source_sha256 | `char(64)` | NO | PRI |
| record_number | `int unsigned` | NO | PRI |
| gene_symbol | `varchar(20)` | NO | MUL |
| hgnc_id | `varchar(30)` | NO | MUL |
| disease_name | `text` | NO | - |
| mondo_id | `varchar(50)` | YES | MUL |
| inheritance | `varchar(255)` | YES | - |
| evidence_level | `varchar(100)` | NO | MUL |
| expert_panel | `text` | YES | - |
| sop_version | `varchar(100)` | YES | - |
| assertion_date | `varchar(100)` | YES | - |
| source_url | `text` | YES | - |
| downloaded_at | `varchar(50)` | YES | - |
| payload | `json` | NO | - |
| imported_at | `timestamp` | YES | - |

### clinvar_variants

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| clinvar_variation_id | `int` | NO | PRI |
| gene_symbol | `varchar(20)` | NO | MUL |
| variant_description | `text` | NO | - |
| clinical_significance | `text` | NO | - |
| associated_condition | `mediumtext` | YES | - |
| source_code | `varchar(20)` | NO | MUL |
| source_url | `varchar(255)` | NO | - |
| molecular_consequence | `varchar(255)` | YES | - |
| genome_assembly | `varchar(20)` | YES | - |
| chromosome | `varchar(20)` | YES | - |
| genomic_position | `bigint` | YES | - |
| reference_allele | `text` | YES | - |
| alternative_allele | `text` | YES | - |
| franklin_url | `varchar(500)` | YES | - |
| variant_type | `varchar(100)` | YES | - |
| review_status | `varchar(255)` | YES | - |

Foreign key column mappings:

- `gene_symbol` -> `hereditary_cancer_l10.genes.gene_symbol` 
- `source_code` -> `hereditary_cancer_l10.source_databases.source_code` 

### ensembl_exons

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| exon_key | `char(64)` | NO | PRI |
| exon_id | `varchar(40)` | NO | MUL |
| exon_version | `int` | YES | - |
| assembly | `varchar(32)` | NO | - |
| chromosome | `varchar(64)` | NO | - |
| genomic_start | `bigint unsigned` | NO | - |
| genomic_end | `bigint unsigned` | NO | - |
| strand | `tinyint` | NO | - |

### ensembl_genes

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| gene_id | `varchar(40)` | NO | PRI |
| gene_version | `int` | YES | - |
| gene_symbol | `varchar(64)` | NO | UNI |
| assembly | `varchar(32)` | NO | - |
| chromosome | `varchar(64)` | NO | - |
| genomic_start | `bigint unsigned` | NO | - |
| genomic_end | `bigint unsigned` | NO | - |
| strand | `tinyint` | NO | - |
| biotype | `varchar(100)` | YES | - |
| description | `text` | YES | - |
| canonical_transcript | `varchar(64)` | YES | - |
| source | `varchar(100)` | YES | - |
| source_url | `text` | YES | - |
| retrieved_at | `varchar(64)` | YES | - |
| response_sha256 | `char(64)` | YES | - |
| coordinate_system | `varchar(64)` | YES | - |
| validation_status | `varchar(128)` | YES | - |

### ensembl_transcript_exons

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| transcript_id | `varchar(40)` | NO | PRI |
| exon_rank | `int unsigned` | NO | PRI |
| exon_key | `char(64)` | NO | MUL |

Foreign key column mappings:

- `transcript_id` -> `hereditary_cancer_l10.ensembl_transcripts.transcript_id` 
- `exon_key` -> `hereditary_cancer_l10.ensembl_exons.exon_key` 

### ensembl_transcripts

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| transcript_id | `varchar(40)` | NO | PRI |
| transcript_version | `int` | YES | - |
| gene_id | `varchar(40)` | NO | MUL |
| display_name | `varchar(128)` | YES | - |
| chromosome | `varchar(64)` | NO | - |
| genomic_start | `bigint unsigned` | NO | - |
| genomic_end | `bigint unsigned` | NO | - |
| strand | `tinyint` | NO | - |
| biotype | `varchar(100)` | YES | - |
| transcript_length | `int` | YES | - |
| is_canonical | `tinyint` | YES | - |
| translation_id | `varchar(40)` | YES | - |
| translation_version | `int` | YES | - |
| translation_start_raw | `bigint` | YES | - |
| translation_end_raw | `bigint` | YES | - |
| protein_length | `int` | YES | - |

Foreign key column mappings:

- `gene_id` -> `hereditary_cancer_l10.ensembl_genes.gene_id` 

### ensembl_uniprot_validations

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| uniprot_accession | `varchar(20)` | NO | PRI |
| mapping_rank | `int unsigned` | NO | PRI |
| map_id | `varchar(32)` | NO | MUL |
| ensembl_gene_id | `varchar(40)` | YES | - |
| ensembl_transcript_id | `varchar(40)` | NO | MUL |
| ensembl_protein_id | `varchar(40)` | NO | MUL |
| uniprot_isoform_id | `varchar(32)` | YES | - |
| local_gene_id | `varchar(40)` | YES | - |
| local_transcript_id | `varchar(40)` | YES | - |
| local_protein_id | `varchar(40)` | YES | - |
| local_status | `varchar(80)` | NO | - |
| gene_version_status | `varchar(80)` | NO | - |
| isoform_status | `varchar(80)` | NO | - |
| coordinate_status | `varchar(80)` | NO | - |
| preliminary_genomic_eligible | `tinyint` | NO | - |
| ensembl_release | `int unsigned` | NO | - |
| uniprot_release | `varchar(30)` | NO | - |
| ensembl_sha256 | `char(64)` | NO | - |
| metadata_json | `json` | NO | - |

Foreign key column mappings:

- `uniprot_accession` -> `hereditary_cancer_l10.uniprot_ensembl_mappings.uniprot_accession` 
- `mapping_rank` -> `hereditary_cancer_l10.uniprot_ensembl_mappings.mapping_rank` 
- `map_id` -> `hereditary_cancer_l10.protein_coordinate_maps.map_id` 
- `uniprot_accession` -> `hereditary_cancer_l10.protein_coordinate_maps.uniprot_accession` 

### gencc_gene_disease

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| source_sha256 | `char(64)` | NO | PRI |
| sgc_id | `varchar(100)` | NO | PRI |
| version_number | `varchar(50)` | NO | PRI |
| gene_symbol | `varchar(20)` | NO | MUL |
| hgnc_id | `varchar(30)` | NO | MUL |
| disease_name | `text` | NO | - |
| disease_id | `varchar(100)` | YES | MUL |
| original_disease_id | `varchar(100)` | YES | - |
| mondo_ids | `json` | YES | - |
| omim_ids | `json` | YES | - |
| evidence_level | `varchar(100)` | NO | MUL |
| classification_id | `varchar(100)` | YES | - |
| inheritance | `varchar(255)` | YES | - |
| inheritance_id | `varchar(100)` | YES | - |
| submitter | `varchar(255)` | NO | MUL |
| submitter_id | `varchar(100)` | YES | - |
| assertion_date | `varchar(100)` | YES | - |
| public_report_url | `text` | YES | - |
| assertion_criteria_url | `text` | YES | - |
| pubmed_ids | `text` | YES | - |
| downloaded_at | `varchar(50)` | YES | - |
| payload | `json` | NO | - |
| imported_at | `timestamp` | YES | - |

### genes

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| gene_symbol | `varchar(20)` | NO | PRI |
| research_topic | `varchar(100)` | NO | - |
| official_gene_name | `varchar(255)` | YES | - |
| hgnc_id | `varchar(30)` | YES | - |
| chromosome | `varchar(20)` | YES | - |
| hgnc_url | `varchar(255)` | YES | - |

### mondo_omim_mappings

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| source_sha256 | `char(64)` | NO | PRI |
| mondo_id | `varchar(50)` | NO | PRI |
| omim_id | `varchar(30)` | NO | PRI |
| gene_symbols | `json` | NO | - |
| mapping_predicate | `varchar(255)` | YES | - |
| mapping_justification | `text` | YES | - |
| mapping_source | `varchar(100)` | YES | - |
| source_url | `text` | YES | - |
| downloaded_at | `varchar(50)` | YES | - |
| already_present_in_gencc | `tinyint(1)` | YES | - |
| requires_review | `tinyint(1)` | YES | - |
| payload | `json` | NO | - |
| imported_at | `timestamp` | YES | - |

### previous_study_summary

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| cancer_scope_original | `varchar(50)` | NO | PRI |
| genetic_outcome_original | `varchar(50)` | NO | PRI |
| number_of_cases | `int` | NO | - |

### protein_coordinate_maps

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| map_id | `varchar(32)` | NO | PRI |
| uniprot_accession | `varchar(20)` | NO | MUL |
| mapping_method | `varchar(50)` | NO | - |
| ensembl_release | `int unsigned` | NO | - |
| uniprot_release | `varchar(30)` | NO | - |
| canonical_length | `int unsigned` | NO | - |
| isoform_length | `int unsigned` | NO | - |
| canonical_sha256 | `char(64)` | NO | - |
| isoform_sha256 | `char(64)` | NO | - |
| isoform_sequence | `longtext` | NO | - |
| mapped_residues | `int unsigned` | NO | - |
| unmapped_residues | `int unsigned` | NO | - |
| mapping_coverage | `decimal(7,4)` | NO | - |
| validation_status | `varchar(30)` | NO | - |
| metadata_json | `json` | NO | - |

Foreign key column mappings:

- `uniprot_accession` -> `hereditary_cancer_l10.uniprot_references.uniprot_accession` 

### protein_residue_mappings

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| map_id | `varchar(32)` | NO | PRI |
| isoform_position | `int unsigned` | NO | PRI |
| isoform_amino_acid | `char(1)` | NO | - |
| canonical_position | `int unsigned` | YES | - |
| canonical_amino_acid | `char(1)` | YES | - |
| mapping_status | `varchar(40)` | NO | - |
| feature_id | `varchar(40)` | YES | - |

Foreign key column mappings:

- `map_id` -> `hereditary_cancer_l10.protein_coordinate_maps.map_id` 

### pubmed_association_links

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| snapshot_sha256 | `char(64)` | NO | PRI |
| association_id | `char(64)` | NO | PRI |
| pmid | `varchar(20)` | NO | - |
| gene_symbol | `varchar(20)` | NO | MUL |
| disease_name | `text` | NO | - |
| quality_status | `varchar(150)` | NO | - |
| scientific_relevance | `varchar(150)` | NO | - |
| source_link_confirmed | `tinyint(1)` | NO | - |
| review_required | `tinyint(1)` | NO | - |
| original_sources | `json` | NO | - |

Foreign key column mappings:

- `gene_symbol` -> `hereditary_cancer_l10.genes.gene_symbol` 
- `snapshot_sha256` -> `hereditary_cancer_l10.pubmed_publications.snapshot_sha256` 
- `pmid` -> `hereditary_cancer_l10.pubmed_publications.pmid` 

### pubmed_publications

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| snapshot_sha256 | `char(64)` | NO | PRI |
| pmid | `varchar(20)` | NO | PRI |
| title | `text` | YES | - |
| authors | `json` | NO | - |
| journal | `text` | YES | - |
| journal_abbreviation | `varchar(255)` | YES | - |
| publication_year | `smallint unsigned` | YES | - |
| publication_month | `varchar(30)` | YES | - |
| publication_day | `varchar(30)` | YES | - |
| doi | `text` | YES | - |
| pmcid | `varchar(30)` | YES | - |
| publication_types | `json` | NO | - |
| related_publication_notices | `json` | NO | - |
| quality_flags | `json` | NO | - |
| retrieval_status | `varchar(100)` | NO | - |
| source_url | `text` | NO | - |
| retrieved_at | `varchar(50)` | YES | - |

Foreign key column mappings:

- `snapshot_sha256` -> `hereditary_cancer_l10.pubmed_snapshots.snapshot_sha256` 

### pubmed_snapshots

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| snapshot_sha256 | `char(64)` | NO | PRI |
| catalogue_sha256 | `char(64)` | NO | - |
| metadata_sha256 | `char(64)` | NO | - |
| gencc_source_hashes | `json` | NO | - |
| publication_count | `int unsigned` | NO | - |
| retrieved_count | `int unsigned` | NO | - |
| association_count | `int unsigned` | NO | - |
| citation_link_count | `int unsigned` | NO | - |
| metadata | `json` | NO | - |
| imported_at | `timestamp` | YES | - |

### refseq_alignment_audits

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| reference_id | `int unsigned` | NO | PRI |
| alignment_status | `varchar(128)` | NO | - |
| source_sha256 | `char(64)` | NO | - |
| audit_json | `json` | NO | - |

Foreign key column mappings:

- `reference_id` -> `hereditary_cancer_l10.refseq_references.reference_id` 

### refseq_protein_sequences

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| sequence_sha256 | `char(64)` | NO | PRI |
| amino_acid_sequence | `longtext` | NO | - |
| protein_length | `int unsigned` | NO | - |

### refseq_references

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| reference_id | `int unsigned` | NO | PRI |
| gene_symbol | `varchar(20)` | NO | MUL |
| refseq_transcript | `varchar(40)` | NO | MUL |
| refseq_protein | `varchar(40)` | NO | MUL |
| sequence_sha256 | `char(64)` | NO | MUL |
| map_id | `varchar(32)` | YES | MUL |
| reference_source | `varchar(40)` | NO | - |
| validation_status | `varchar(128)` | NO | MUL |
| catalogue_name | `varchar(255)` | NO | - |
| catalogue_sha256 | `char(64)` | NO | - |
| metadata_json | `json` | NO | - |

Foreign key column mappings:

- `gene_symbol` -> `hereditary_cancer_l10.genes.gene_symbol` 
- `map_id` -> `hereditary_cancer_l10.protein_coordinate_maps.map_id` 
- `sequence_sha256` -> `hereditary_cancer_l10.refseq_protein_sequences.sequence_sha256` 

### source_databases

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| source_code | `varchar(20)` | NO | PRI |
| database_name | `varchar(100)` | NO | - |
| institution | `varchar(255)` | NO | - |
| home_url | `varchar(255)` | NO | - |

### uniprot_ensembl_mappings

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| uniprot_accession | `varchar(20)` | NO | PRI |
| mapping_rank | `int unsigned` | NO | PRI |
| ensembl_xref_id | `varchar(100)` | NO | MUL |
| ensembl_gene_id | `varchar(100)` | YES | - |
| ensembl_protein_id | `varchar(100)` | YES | MUL |
| uniprot_isoform_id | `varchar(100)` | YES | - |
| mapping_status | `varchar(100)` | NO | - |
| mapping_json | `json` | NO | - |

Foreign key column mappings:

- `uniprot_accession` -> `hereditary_cancer_l10.uniprot_references.uniprot_accession` 

### uniprot_feature_evidence

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| uniprot_accession | `varchar(20)` | NO | PRI |
| feature_rank | `int unsigned` | NO | PRI |
| evidence_rank | `int unsigned` | NO | PRI |
| evidence_code | `varchar(30)` | YES | MUL |
| evidence_source | `varchar(100)` | YES | - |
| source_identifier | `varchar(255)` | YES | - |
| evidence_json | `json` | NO | - |

Foreign key column mappings:

- `uniprot_accession` -> `hereditary_cancer_l10.uniprot_features.uniprot_accession` 
- `feature_rank` -> `hereditary_cancer_l10.uniprot_features.feature_rank` 

### uniprot_features

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| uniprot_accession | `varchar(20)` | NO | PRI |
| feature_rank | `int unsigned` | NO | PRI |
| feature_id | `varchar(100)` | YES | - |
| feature_type | `varchar(100)` | NO | MUL |
| description | `text` | YES | - |
| position_start | `int` | YES | - |
| position_end | `int` | YES | - |
| start_modifier | `varchar(30)` | YES | - |
| end_modifier | `varchar(30)` | YES | - |
| sequence_reference | `varchar(100)` | YES | - |
| canonical_exact | `tinyint` | NO | - |
| feature_json | `json` | NO | - |

Foreign key column mappings:

- `uniprot_accession` -> `hereditary_cancer_l10.uniprot_references.uniprot_accession` 

### uniprot_proteins

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| uniprot_accession | `varchar(20)` | NO | PRI |
| gene_symbol | `varchar(20)` | NO | MUL |
| protein_name | `text` | NO | - |
| organism | `varchar(100)` | NO | - |
| reviewed | `tinyint(1)` | NO | - |
| source_code | `varchar(20)` | NO | MUL |
| source_url | `varchar(255)` | NO | - |
| protein_function | `text` | YES | - |
| protein_length | `int` | YES | - |
| ensembl_id | `varchar(50)` | YES | - |

Foreign key column mappings:

- `gene_symbol` -> `hereditary_cancer_l10.genes.gene_symbol` 
- `source_code` -> `hereditary_cancer_l10.source_databases.source_code` 

### uniprot_references

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| uniprot_accession | `varchar(20)` | NO | PRI |
| amino_acid_sequence | `longtext` | NO | - |
| protein_length | `int unsigned` | NO | - |
| sequence_version | `int` | YES | - |
| entry_version | `int` | YES | - |
| sequence_sha256 | `char(64)` | NO | - |
| source | `varchar(50)` | NO | - |
| source_url | `text` | NO | - |
| retrieved_at | `varchar(64)` | NO | - |
| response_sha256 | `char(64)` | YES | - |
| uniprot_release | `varchar(30)` | YES | - |
| coordinate_system | `varchar(100)` | YES | - |
| validation_status | `varchar(100)` | YES | - |

Foreign key column mappings:

- `uniprot_accession` -> `hereditary_cancer_l10.uniprot_proteins.uniprot_accession` 

## hereditary_cancer_etl

### study_acmg_web_cache

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| study_hgvs | `varchar(255)` | NO | PRI |
| gene_symbol | `varchar(20)` | YES | - |
| franklin_classification | `varchar(100)` | YES | - |
| acmg_criteria | `json` | YES | - |
| identity_status | `varchar(150)` | YES | - |
| annotation_source | `varchar(100)` | YES | - |

### study_clingen_web_cache

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| source_sha256 | `char(64)` | NO | - |
| association_id | `varchar(100)` | YES | MUL |
| gene_symbol | `varchar(20)` | YES | MUL |
| disease_name | `longtext` | YES | - |
| franklin_evidence | `longtext` | YES | - |
| external_source | `longtext` | YES | - |
| external_evidence | `longtext` | YES | - |
| inheritance | `longtext` | YES | - |
| assertion_date | `longtext` | YES | - |
| source_url | `longtext` | YES | - |

### study_extended_records

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| snapshot_sha256 | `char(64)` | NO | PRI |
| section_name | `varchar(80)` | NO | PRI |
| record_number | `int unsigned` | NO | PRI |
| record_sha256 | `char(64)` | NO | MUL |
| gene_symbol | `varchar(50)` | YES | - |
| variant_id | `varchar(500)` | YES | MUL |
| association_id | `varchar(255)` | YES | MUL |
| payload | `json` | NO | - |
| imported_at | `timestamp` | YES | - |

Foreign key column mappings:

- `snapshot_sha256` -> `hereditary_cancer_etl.study_extended_snapshots.snapshot_sha256` 

### study_extended_snapshots

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| snapshot_sha256 | `char(64)` | NO | PRI |
| json_sha256 | `char(64)` | NO | - |
| catalog_sha256 | `char(64)` | NO | - |
| genome_assembly | `varchar(20)` | NO | - |
| genomic_alleles | `int unsigned` | NO | - |
| hgvs_references | `int unsigned` | NO | - |
| total_records | `int unsigned` | NO | - |
| metadata | `json` | NO | - |
| imported_at | `timestamp` | YES | - |

### study_extended_variant_links

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| snapshot_sha256 | `char(64)` | NO | PRI |
| study_hgvs | `varchar(255)` | NO | PRI |
| gene_symbol | `varchar(50)` | YES | MUL |
| variant_id | `varchar(500)` | NO | MUL |
| resolution_status | `varchar(200)` | YES | - |

Foreign key column mappings:

- `snapshot_sha256` -> `hereditary_cancer_etl.study_extended_snapshots.snapshot_sha256` 

### study_gene_disease_web_cache

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| source_sha256 | `char(64)` | NO | - |
| association_id | `varchar(100)` | YES | MUL |
| gene_symbol | `varchar(20)` | YES | MUL |
| disease_name | `longtext` | YES | - |
| omim_id | `longtext` | YES | - |
| mondo_id | `longtext` | YES | - |
| evidence_level | `longtext` | YES | - |
| inheritance | `longtext` | YES | - |
| franklin_url | `longtext` | YES | - |
| evidence_scope | `longtext` | YES | - |
| reference_links | `json` | YES | - |
| context_type | `longtext` | YES | - |
| cancer_types | `json` | YES | - |

### study_gnomad_frequencies

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| source_sha256 | `char(64)` | NO | PRI |
| study_hgvs | `varchar(255)` | NO | PRI |
| frequency_number | `int unsigned` | NO | PRI |
| gene_symbol | `varchar(30)` | YES | MUL |
| variant_id | `varchar(500)` | YES | - |
| population_database | `varchar(50)` | YES | - |
| dataset | `varchar(50)` | YES | - |
| dataset_id | `varchar(50)` | YES | - |
| release_family | `varchar(30)` | YES | - |
| exact_release | `varchar(50)` | YES | - |
| population_group | `varchar(100)` | YES | - |
| allele_count | `bigint unsigned` | YES | - |
| allele_number | `bigint unsigned` | YES | - |
| allele_frequency | `double` | YES | - |
| homozygote_count | `bigint unsigned` | YES | - |
| frequency_status | `varchar(100)` | YES | MUL |
| gnomad_url | `text` | YES | - |
| payload | `json` | NO | - |
| imported_at | `timestamp` | YES | - |

Foreign key column mappings:

- `source_sha256` -> `hereditary_cancer_etl.study_gnomad_variants.source_sha256` 
- `study_hgvs` -> `hereditary_cancer_etl.study_gnomad_variants.study_hgvs` 

### study_gnomad_variants

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| source_sha256 | `char(64)` | NO | PRI |
| study_hgvs | `varchar(255)` | NO | PRI |
| gene_symbol | `varchar(30)` | YES | MUL |
| variant_id | `varchar(500)` | YES | - |
| dataset_id | `varchar(50)` | YES | - |
| query_status | `varchar(100)` | YES | - |
| validation_status | `varchar(150)` | YES | - |
| original_resolution_status | `varchar(150)` | YES | - |
| gnomad_url | `text` | YES | - |
| downloaded_at | `varchar(50)` | YES | - |
| payload | `json` | NO | - |
| imported_at | `timestamp` | YES | - |

### study_population_web_cache

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| study_hgvs | `varchar(255)` | YES | MUL |
| gene_symbol | `varchar(20)` | YES | MUL |
| allele_key | `longtext` | YES | - |
| population_database | `longtext` | YES | - |
| population_group | `longtext` | YES | - |
| dataset | `longtext` | YES | - |
| release_family | `longtext` | YES | - |
| exact_release | `longtext` | YES | - |
| allele_count | `longtext` | YES | - |
| allele_number | `longtext` | YES | - |
| allele_frequency | `longtext` | YES | - |
| homozygote_count | `longtext` | YES | - |
| franklin_percent | `longtext` | YES | - |
| frequency_status | `longtext` | YES | - |
| reporting_source | `longtext` | YES | - |
| gnomad_url | `longtext` | YES | - |
| franklin_url | `longtext` | YES | - |

### study_pubmed_association_links

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| snapshot_sha256 | `char(64)` | NO | PRI |
| link_number | `int unsigned` | NO | PRI |
| pmid | `varchar(20)` | NO | MUL |
| association_id | `varchar(255)` | YES | MUL |
| gene_symbol | `varchar(50)` | YES | MUL |
| disease_name | `text` | YES | - |
| quality_status | `varchar(150)` | NO | MUL |
| scientific_relevance | `varchar(150)` | YES | - |
| source_link_confirmed | `tinyint(1)` | NO | - |
| omim_disease_collision | `tinyint(1)` | NO | - |
| omim_mapping_collision | `tinyint(1)` | NO | - |
| review_required | `tinyint(1)` | NO | - |
| payload | `json` | NO | - |

Foreign key column mappings:

- `snapshot_sha256` -> `hereditary_cancer_etl.study_pubmed_publications.snapshot_sha256` 
- `pmid` -> `hereditary_cancer_etl.study_pubmed_publications.pmid` 

### study_pubmed_publications

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| snapshot_sha256 | `char(64)` | NO | PRI |
| pmid | `varchar(20)` | NO | PRI |
| title | `text` | YES | - |
| authors | `json` | YES | - |
| journal | `text` | YES | - |
| journal_abbreviation | `varchar(255)` | YES | - |
| publication_year | `smallint unsigned` | YES | MUL |
| publication_month | `varchar(30)` | YES | - |
| publication_day | `varchar(30)` | YES | - |
| doi | `text` | YES | - |
| pmcid | `varchar(30)` | YES | - |
| publication_types | `json` | YES | - |
| related_publication_notices | `json` | YES | - |
| retrieval_status | `varchar(100)` | NO | MUL |
| source_url | `text` | YES | - |
| retrieved_at | `varchar(50)` | YES | - |
| payload | `json` | NO | - |

Foreign key column mappings:

- `snapshot_sha256` -> `hereditary_cancer_etl.study_pubmed_snapshots.snapshot_sha256` 

### study_pubmed_snapshots

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| snapshot_sha256 | `char(64)` | NO | PRI |
| extended_snapshot_sha256 | `char(64)` | NO | MUL |
| pubmed_sha256 | `char(64)` | NO | - |
| quality_sha256 | `char(64)` | NO | - |
| publication_count | `int unsigned` | NO | - |
| retrieved_count | `int unsigned` | NO | - |
| association_count | `int unsigned` | NO | - |
| metadata | `json` | NO | - |
| imported_at | `timestamp` | YES | - |

Foreign key column mappings:

- `extended_snapshot_sha256` -> `hereditary_cancer_etl.study_extended_snapshots.snapshot_sha256` 

### study_vep_transcripts

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| source_sha256 | `char(64)` | NO | PRI |
| study_hgvs | `varchar(255)` | NO | PRI |
| transcript_number | `int unsigned` | NO | PRI |
| gene_symbol | `varchar(20)` | YES | MUL |
| gene_id | `varchar(100)` | YES | - |
| transcript_id | `varchar(100)` | YES | MUL |
| protein_id | `varchar(100)` | YES | - |
| hgvsc | `text` | YES | - |
| hgvsp | `text` | YES | - |
| amino_acids | `text` | YES | - |
| codons | `text` | YES | - |
| protein_start | `int` | YES | - |
| protein_end | `int` | YES | - |
| consequence_terms | `json` | YES | - |
| impact | `varchar(50)` | YES | - |
| biotype | `varchar(100)` | YES | - |
| mane_select | `varchar(100)` | YES | - |
| mane_plus_clinical | `varchar(100)` | YES | - |
| canonical | `tinyint` | YES | - |
| sift_prediction | `varchar(100)` | YES | - |
| sift_score | `double` | YES | - |
| polyphen_prediction | `varchar(100)` | YES | - |
| polyphen_score | `double` | YES | - |
| exact_study_transcript | `tinyint(1)` | YES | - |
| preferred_annotation | `tinyint(1)` | YES | - |
| payload | `json` | NO | - |
| imported_at | `timestamp` | YES | - |

Foreign key column mappings:

- `source_sha256` -> `hereditary_cancer_etl.study_vep_variants.source_sha256` 
- `study_hgvs` -> `hereditary_cancer_etl.study_vep_variants.study_hgvs` 

### study_vep_variants

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| source_sha256 | `char(64)` | NO | PRI |
| study_hgvs | `varchar(255)` | NO | PRI |
| gene_symbol | `varchar(20)` | YES | MUL |
| original_resolution_status | `varchar(150)` | YES | - |
| validation_status | `varchar(150)` | NO | - |
| genomic_match | `tinyint(1)` | NO | - |
| transcript_count | `int unsigned` | YES | - |
| exact_transcript_count | `int unsigned` | YES | - |
| matched_protein_change | `tinyint(1)` | NO | - |
| downloaded_at | `varchar(50)` | YES | - |
| payload | `json` | NO | - |
| imported_at | `timestamp` | YES | - |

### study_web_catalog_cache

| Column | MySQL type | Nullable | Key |
|---|---|---|---|
| study_hgvs | `varchar(255)` | NO | PRI |
| gene_symbol | `varchar(20)` | YES | MUL |
| clinvar_id | `bigint` | YES | MUL |
| clinvar_classification | `longtext` | YES | - |
| franklin_classification | `longtext` | YES | - |
| molecular_consequence | `longtext` | YES | - |
| clinvar_conditions | `longtext` | YES | - |
| genome_assembly | `longtext` | YES | - |
| chromosome | `longtext` | YES | - |
| genomic_position | `bigint unsigned` | YES | - |
| reference_allele | `longtext` | YES | - |
| alternative_allele | `longtext` | YES | - |
| variant_category | `varchar(100)` | YES | - |
| image_filename | `varchar(255)` | YES | - |
| clinvar_url | `varchar(500)` | YES | - |
| resolution_status | `varchar(100)` | YES | - |
| has_genomic_image | `int` | NO | - |
