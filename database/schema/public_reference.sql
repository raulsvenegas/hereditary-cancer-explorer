-- Hereditary Cancer Explorer
-- Source schema: hereditary_cancer_l10
-- Schema-only installation script.
-- Select a new, empty MySQL database first.
-- No scientific or clinical row data included.
-- No DROP or destructive statements.
-- Tables ordered by foreign key dependencies.

SET NAMES utf8mb4;

CREATE TABLE `clingen_gene_validity` (
  `source_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `record_number` int unsigned NOT NULL,
  `gene_symbol` varchar(20) NOT NULL,
  `hgnc_id` varchar(30) NOT NULL,
  `disease_name` text NOT NULL,
  `mondo_id` varchar(50) DEFAULT NULL,
  `inheritance` varchar(255) DEFAULT NULL,
  `evidence_level` varchar(100) NOT NULL,
  `expert_panel` text,
  `sop_version` varchar(100) DEFAULT NULL,
  `assertion_date` varchar(100) DEFAULT NULL,
  `source_url` text,
  `downloaded_at` varchar(50) DEFAULT NULL,
  `payload` json NOT NULL,
  `imported_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`source_sha256`,`record_number`),
  KEY `idx_clingen_gene` (`gene_symbol`),
  KEY `idx_clingen_hgnc` (`hgnc_id`),
  KEY `idx_clingen_mondo` (`mondo_id`),
  KEY `idx_clingen_evidence` (`evidence_level`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `ensembl_exons` (
  `exon_key` char(64) NOT NULL,
  `exon_id` varchar(40) NOT NULL,
  `exon_version` int DEFAULT NULL,
  `assembly` varchar(32) NOT NULL,
  `chromosome` varchar(64) NOT NULL,
  `genomic_start` bigint unsigned NOT NULL,
  `genomic_end` bigint unsigned NOT NULL,
  `strand` tinyint NOT NULL,
  PRIMARY KEY (`exon_key`),
  KEY `exon_id` (`exon_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `ensembl_genes` (
  `gene_id` varchar(40) NOT NULL,
  `gene_version` int DEFAULT NULL,
  `gene_symbol` varchar(64) NOT NULL,
  `assembly` varchar(32) NOT NULL,
  `chromosome` varchar(64) NOT NULL,
  `genomic_start` bigint unsigned NOT NULL,
  `genomic_end` bigint unsigned NOT NULL,
  `strand` tinyint NOT NULL,
  `biotype` varchar(100) DEFAULT NULL,
  `description` text,
  `canonical_transcript` varchar(64) DEFAULT NULL,
  `source` varchar(100) DEFAULT NULL,
  `source_url` text,
  `retrieved_at` varchar(64) DEFAULT NULL,
  `response_sha256` char(64) DEFAULT NULL,
  `coordinate_system` varchar(64) DEFAULT NULL,
  `validation_status` varchar(128) DEFAULT NULL,
  PRIMARY KEY (`gene_id`),
  UNIQUE KEY `gene_symbol` (`gene_symbol`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `gencc_gene_disease` (
  `source_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `sgc_id` varchar(100) NOT NULL,
  `version_number` varchar(50) NOT NULL,
  `gene_symbol` varchar(20) NOT NULL,
  `hgnc_id` varchar(30) NOT NULL,
  `disease_name` text NOT NULL,
  `disease_id` varchar(100) DEFAULT NULL,
  `original_disease_id` varchar(100) DEFAULT NULL,
  `mondo_ids` json DEFAULT NULL,
  `omim_ids` json DEFAULT NULL,
  `evidence_level` varchar(100) NOT NULL,
  `classification_id` varchar(100) DEFAULT NULL,
  `inheritance` varchar(255) DEFAULT NULL,
  `inheritance_id` varchar(100) DEFAULT NULL,
  `submitter` varchar(255) NOT NULL,
  `submitter_id` varchar(100) DEFAULT NULL,
  `assertion_date` varchar(100) DEFAULT NULL,
  `public_report_url` text,
  `assertion_criteria_url` text,
  `pubmed_ids` text,
  `downloaded_at` varchar(50) DEFAULT NULL,
  `payload` json NOT NULL,
  `imported_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`source_sha256`,`sgc_id`,`version_number`),
  KEY `idx_gencc_gene` (`gene_symbol`),
  KEY `idx_gencc_hgnc` (`hgnc_id`),
  KEY `idx_gencc_disease` (`disease_id`),
  KEY `idx_gencc_evidence` (`evidence_level`),
  KEY `idx_gencc_submitter` (`submitter`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `genes` (
  `gene_symbol` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `research_topic` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'Hereditary cancer',
  `official_gene_name` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `hgnc_id` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `chromosome` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `hgnc_url` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`gene_symbol`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `mondo_omim_mappings` (
  `source_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `mondo_id` varchar(50) NOT NULL,
  `omim_id` varchar(30) NOT NULL,
  `gene_symbols` json NOT NULL,
  `mapping_predicate` varchar(255) DEFAULT NULL,
  `mapping_justification` text,
  `mapping_source` varchar(100) DEFAULT NULL,
  `source_url` text,
  `downloaded_at` varchar(50) DEFAULT NULL,
  `already_present_in_gencc` tinyint(1) DEFAULT NULL,
  `requires_review` tinyint(1) DEFAULT NULL,
  `payload` json NOT NULL,
  `imported_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`source_sha256`,`mondo_id`,`omim_id`),
  KEY `idx_mapping_mondo` (`mondo_id`),
  KEY `idx_mapping_omim` (`omim_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `previous_study_summary` (
  `cancer_scope_original` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `genetic_outcome_original` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `number_of_cases` int NOT NULL,
  PRIMARY KEY (`cancer_scope_original`,`genetic_outcome_original`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `pubmed_snapshots` (
  `snapshot_sha256` char(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `catalogue_sha256` char(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `metadata_sha256` char(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `gencc_source_hashes` json NOT NULL,
  `publication_count` int unsigned NOT NULL,
  `retrieved_count` int unsigned NOT NULL,
  `association_count` int unsigned NOT NULL,
  `citation_link_count` int unsigned NOT NULL,
  `metadata` json NOT NULL,
  `imported_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`snapshot_sha256`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `refseq_protein_sequences` (
  `sequence_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `amino_acid_sequence` longtext NOT NULL,
  `protein_length` int unsigned NOT NULL,
  PRIMARY KEY (`sequence_sha256`),
  CONSTRAINT `refseq_protein_sequences_chk_1` CHECK ((`protein_length` > 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `source_databases` (
  `source_code` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `database_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `institution` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `home_url` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`source_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `clinvar_variants` (
  `clinvar_variation_id` int NOT NULL,
  `gene_symbol` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `variant_description` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `clinical_significance` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `associated_condition` mediumtext COLLATE utf8mb4_unicode_ci,
  `source_code` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `source_url` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `molecular_consequence` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `genome_assembly` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `chromosome` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `genomic_position` bigint DEFAULT NULL,
  `reference_allele` text COLLATE utf8mb4_unicode_ci,
  `alternative_allele` text COLLATE utf8mb4_unicode_ci,
  `franklin_url` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `variant_type` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `review_status` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`clinvar_variation_id`),
  KEY `fk_variant_gene` (`gene_symbol`),
  KEY `fk_variant_source` (`source_code`),
  CONSTRAINT `fk_variant_gene` FOREIGN KEY (`gene_symbol`) REFERENCES `genes` (`gene_symbol`),
  CONSTRAINT `fk_variant_source` FOREIGN KEY (`source_code`) REFERENCES `source_databases` (`source_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `ensembl_transcripts` (
  `transcript_id` varchar(40) NOT NULL,
  `transcript_version` int DEFAULT NULL,
  `gene_id` varchar(40) NOT NULL,
  `display_name` varchar(128) DEFAULT NULL,
  `chromosome` varchar(64) NOT NULL,
  `genomic_start` bigint unsigned NOT NULL,
  `genomic_end` bigint unsigned NOT NULL,
  `strand` tinyint NOT NULL,
  `biotype` varchar(100) DEFAULT NULL,
  `transcript_length` int DEFAULT NULL,
  `is_canonical` tinyint DEFAULT NULL,
  `translation_id` varchar(40) DEFAULT NULL,
  `translation_version` int DEFAULT NULL,
  `translation_start_raw` bigint DEFAULT NULL,
  `translation_end_raw` bigint DEFAULT NULL,
  `protein_length` int DEFAULT NULL,
  PRIMARY KEY (`transcript_id`),
  KEY `gene_id` (`gene_id`),
  CONSTRAINT `ensembl_transcripts_ibfk_1` FOREIGN KEY (`gene_id`) REFERENCES `ensembl_genes` (`gene_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `pubmed_publications` (
  `snapshot_sha256` char(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `pmid` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `title` text COLLATE utf8mb4_unicode_ci,
  `authors` json NOT NULL,
  `journal` text COLLATE utf8mb4_unicode_ci,
  `journal_abbreviation` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `publication_year` smallint unsigned DEFAULT NULL,
  `publication_month` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `publication_day` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `doi` text COLLATE utf8mb4_unicode_ci,
  `pmcid` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `publication_types` json NOT NULL,
  `related_publication_notices` json NOT NULL,
  `quality_flags` json NOT NULL,
  `retrieval_status` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `source_url` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `retrieved_at` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`snapshot_sha256`,`pmid`),
  KEY `idx_pubmed_pmid` (`pmid`),
  KEY `idx_pubmed_year` (`snapshot_sha256`,`publication_year`),
  CONSTRAINT `fk_pubmed_snapshot` FOREIGN KEY (`snapshot_sha256`) REFERENCES `pubmed_snapshots` (`snapshot_sha256`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `uniprot_proteins` (
  `uniprot_accession` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `gene_symbol` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `protein_name` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `organism` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `reviewed` tinyint(1) NOT NULL,
  `source_code` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `source_url` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `protein_function` text COLLATE utf8mb4_unicode_ci,
  `protein_length` int DEFAULT NULL,
  `ensembl_id` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`uniprot_accession`),
  KEY `fk_protein_gene` (`gene_symbol`),
  KEY `fk_protein_source` (`source_code`),
  CONSTRAINT `fk_protein_gene` FOREIGN KEY (`gene_symbol`) REFERENCES `genes` (`gene_symbol`),
  CONSTRAINT `fk_protein_source` FOREIGN KEY (`source_code`) REFERENCES `source_databases` (`source_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `ensembl_transcript_exons` (
  `transcript_id` varchar(40) NOT NULL,
  `exon_rank` int unsigned NOT NULL,
  `exon_key` char(64) NOT NULL,
  PRIMARY KEY (`transcript_id`,`exon_rank`),
  UNIQUE KEY `uq_transcript_exon` (`transcript_id`,`exon_key`),
  KEY `exon_key` (`exon_key`),
  CONSTRAINT `ensembl_transcript_exons_ibfk_1` FOREIGN KEY (`transcript_id`) REFERENCES `ensembl_transcripts` (`transcript_id`),
  CONSTRAINT `ensembl_transcript_exons_ibfk_2` FOREIGN KEY (`exon_key`) REFERENCES `ensembl_exons` (`exon_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `pubmed_association_links` (
  `snapshot_sha256` char(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `association_id` char(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `pmid` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `gene_symbol` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `disease_name` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `quality_status` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `scientific_relevance` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `source_link_confirmed` tinyint(1) NOT NULL,
  `review_required` tinyint(1) NOT NULL,
  `original_sources` json NOT NULL,
  PRIMARY KEY (`snapshot_sha256`,`association_id`),
  KEY `idx_pubmed_link_gene` (`snapshot_sha256`,`gene_symbol`),
  KEY `idx_pubmed_link_pmid` (`snapshot_sha256`,`pmid`),
  KEY `idx_pubmed_link_quality` (`snapshot_sha256`,`quality_status`),
  KEY `fk_pubmed_link_gene` (`gene_symbol`),
  CONSTRAINT `fk_pubmed_link_gene` FOREIGN KEY (`gene_symbol`) REFERENCES `genes` (`gene_symbol`),
  CONSTRAINT `fk_pubmed_link_publication` FOREIGN KEY (`snapshot_sha256`, `pmid`) REFERENCES `pubmed_publications` (`snapshot_sha256`, `pmid`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `uniprot_references` (
  `uniprot_accession` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `amino_acid_sequence` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `protein_length` int unsigned NOT NULL,
  `sequence_version` int DEFAULT NULL,
  `entry_version` int DEFAULT NULL,
  `sequence_sha256` char(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `source` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `source_url` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `retrieved_at` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `response_sha256` char(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `uniprot_release` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `coordinate_system` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `validation_status` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`uniprot_accession`),
  CONSTRAINT `uniprot_references_ibfk_1` FOREIGN KEY (`uniprot_accession`) REFERENCES `uniprot_proteins` (`uniprot_accession`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `alphafold_models` (
  `model_id` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `model_version` smallint unsigned NOT NULL,
  `uniprot_accession` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `coverage_type` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `fragment_number` smallint unsigned DEFAULT NULL,
  `canonical_start` int unsigned NOT NULL,
  `canonical_end` int unsigned NOT NULL,
  `model_position_start` int NOT NULL,
  `model_position_end` int NOT NULL,
  `residue_count` int unsigned NOT NULL,
  `mean_plddt` decimal(7,4) NOT NULL,
  `minimum_plddt` decimal(5,2) NOT NULL,
  `maximum_plddt` decimal(5,2) NOT NULL,
  `sequence_sha256` char(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `fragment_sequence_sha256` char(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `pdb_sha256` char(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `pdb_gzip` mediumblob NOT NULL,
  `source_url` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `validation_status` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `metadata_json` json NOT NULL,
  PRIMARY KEY (`model_id`,`model_version`),
  KEY `idx_af_coverage` (`uniprot_accession`,`canonical_start`,`canonical_end`),
  CONSTRAINT `alphafold_models_ibfk_1` FOREIGN KEY (`uniprot_accession`) REFERENCES `uniprot_references` (`uniprot_accession`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `protein_coordinate_maps` (
  `map_id` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `uniprot_accession` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `mapping_method` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `ensembl_release` int unsigned NOT NULL,
  `uniprot_release` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `canonical_length` int unsigned NOT NULL,
  `isoform_length` int unsigned NOT NULL,
  `canonical_sha256` char(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `isoform_sha256` char(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `isoform_sequence` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `mapped_residues` int unsigned NOT NULL,
  `unmapped_residues` int unsigned NOT NULL,
  `mapping_coverage` decimal(7,4) NOT NULL,
  `validation_status` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `metadata_json` json NOT NULL,
  PRIMARY KEY (`map_id`),
  UNIQUE KEY `uq_map_accession` (`map_id`,`uniprot_accession`),
  KEY `uniprot_accession` (`uniprot_accession`),
  CONSTRAINT `protein_coordinate_maps_ibfk_1` FOREIGN KEY (`uniprot_accession`) REFERENCES `uniprot_references` (`uniprot_accession`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `uniprot_ensembl_mappings` (
  `uniprot_accession` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `mapping_rank` int unsigned NOT NULL,
  `ensembl_xref_id` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `ensembl_gene_id` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `ensembl_protein_id` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `uniprot_isoform_id` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `mapping_status` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `mapping_json` json NOT NULL,
  PRIMARY KEY (`uniprot_accession`,`mapping_rank`),
  KEY `idx_uniprot_ensembl_xref` (`ensembl_xref_id`),
  KEY `idx_uniprot_ensembl_protein` (`ensembl_protein_id`),
  CONSTRAINT `uniprot_ensembl_mappings_ibfk_1` FOREIGN KEY (`uniprot_accession`) REFERENCES `uniprot_references` (`uniprot_accession`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `uniprot_features` (
  `uniprot_accession` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `feature_rank` int unsigned NOT NULL,
  `feature_id` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `feature_type` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `description` text COLLATE utf8mb4_unicode_ci,
  `position_start` int DEFAULT NULL,
  `position_end` int DEFAULT NULL,
  `start_modifier` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `end_modifier` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `sequence_reference` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `canonical_exact` tinyint NOT NULL,
  `feature_json` json NOT NULL,
  PRIMARY KEY (`uniprot_accession`,`feature_rank`),
  KEY `idx_uniprot_feature_type` (`feature_type`),
  CONSTRAINT `uniprot_features_ibfk_1` FOREIGN KEY (`uniprot_accession`) REFERENCES `uniprot_references` (`uniprot_accession`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `alphafold_residues` (
  `model_id` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `model_version` smallint unsigned NOT NULL,
  `model_position` int NOT NULL,
  `canonical_position` int unsigned NOT NULL,
  `chain_id` varchar(4) COLLATE utf8mb4_unicode_ci NOT NULL,
  `amino_acid` char(1) COLLATE utf8mb4_unicode_ci NOT NULL,
  `residue_name` varchar(3) COLLATE utf8mb4_unicode_ci NOT NULL,
  `x` decimal(10,3) NOT NULL,
  `y` decimal(10,3) NOT NULL,
  `z` decimal(10,3) NOT NULL,
  `plddt` decimal(5,2) NOT NULL,
  `confidence_category` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`model_id`,`model_version`,`model_position`),
  UNIQUE KEY `uq_af_canonical` (`model_id`,`model_version`,`canonical_position`),
  CONSTRAINT `alphafold_residues_ibfk_1` FOREIGN KEY (`model_id`, `model_version`) REFERENCES `alphafold_models` (`model_id`, `model_version`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `ensembl_uniprot_validations` (
  `uniprot_accession` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `mapping_rank` int unsigned NOT NULL,
  `map_id` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `ensembl_gene_id` varchar(40) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `ensembl_transcript_id` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `ensembl_protein_id` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `uniprot_isoform_id` varchar(32) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `local_gene_id` varchar(40) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `local_transcript_id` varchar(40) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `local_protein_id` varchar(40) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `local_status` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `gene_version_status` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `isoform_status` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `coordinate_status` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `preliminary_genomic_eligible` tinyint NOT NULL,
  `ensembl_release` int unsigned NOT NULL,
  `uniprot_release` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `ensembl_sha256` char(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `metadata_json` json NOT NULL,
  PRIMARY KEY (`uniprot_accession`,`mapping_rank`),
  KEY `map_id` (`map_id`,`uniprot_accession`),
  KEY `idx_validated_transcript` (`ensembl_transcript_id`),
  KEY `idx_validated_protein` (`ensembl_protein_id`),
  CONSTRAINT `ensembl_uniprot_validations_ibfk_1` FOREIGN KEY (`uniprot_accession`, `mapping_rank`) REFERENCES `uniprot_ensembl_mappings` (`uniprot_accession`, `mapping_rank`),
  CONSTRAINT `ensembl_uniprot_validations_ibfk_2` FOREIGN KEY (`map_id`, `uniprot_accession`) REFERENCES `protein_coordinate_maps` (`map_id`, `uniprot_accession`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `protein_residue_mappings` (
  `map_id` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `isoform_position` int unsigned NOT NULL,
  `isoform_amino_acid` char(1) COLLATE utf8mb4_unicode_ci NOT NULL,
  `canonical_position` int unsigned DEFAULT NULL,
  `canonical_amino_acid` char(1) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `mapping_status` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `feature_id` varchar(40) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`map_id`,`isoform_position`),
  UNIQUE KEY `uq_map_canonical` (`map_id`,`canonical_position`),
  CONSTRAINT `protein_residue_mappings_ibfk_1` FOREIGN KEY (`map_id`) REFERENCES `protein_coordinate_maps` (`map_id`),
  CONSTRAINT `protein_residue_mappings_chk_1` CHECK ((((`mapping_status` = _utf8mb4'EXACT_RESIDUE_MAPPING') and (`canonical_position` is not null) and (`canonical_amino_acid` is not null) and (`isoform_amino_acid` = `canonical_amino_acid`)) or ((`mapping_status` = _utf8mb4'ALTERNATIVE_SEGMENT') and (`canonical_position` is null) and (`canonical_amino_acid` is null) and (`feature_id` is not null))))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `refseq_references` (
  `reference_id` int unsigned NOT NULL,
  `gene_symbol` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL,
  `refseq_transcript` varchar(40) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `refseq_protein` varchar(40) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `sequence_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `map_id` varchar(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `reference_source` varchar(40) NOT NULL,
  `validation_status` varchar(128) NOT NULL,
  `catalogue_name` varchar(255) NOT NULL,
  `catalogue_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `metadata_json` json NOT NULL,
  PRIMARY KEY (`reference_id`),
  UNIQUE KEY `uq_refseq_reference` (`gene_symbol`,`refseq_transcript`,`refseq_protein`),
  KEY `idx_refseq_transcript` (`refseq_transcript`),
  KEY `idx_refseq_protein` (`refseq_protein`),
  KEY `idx_refseq_status` (`validation_status`),
  KEY `fk_refseq_sequence` (`sequence_sha256`),
  KEY `fk_refseq_map` (`map_id`),
  CONSTRAINT `fk_refseq_gene` FOREIGN KEY (`gene_symbol`) REFERENCES `genes` (`gene_symbol`),
  CONSTRAINT `fk_refseq_map` FOREIGN KEY (`map_id`) REFERENCES `protein_coordinate_maps` (`map_id`),
  CONSTRAINT `fk_refseq_sequence` FOREIGN KEY (`sequence_sha256`) REFERENCES `refseq_protein_sequences` (`sequence_sha256`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `uniprot_feature_evidence` (
  `uniprot_accession` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `feature_rank` int unsigned NOT NULL,
  `evidence_rank` int unsigned NOT NULL,
  `evidence_code` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `evidence_source` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `source_identifier` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `evidence_json` json NOT NULL,
  PRIMARY KEY (`uniprot_accession`,`feature_rank`,`evidence_rank`),
  KEY `idx_uniprot_evidence_code` (`evidence_code`),
  CONSTRAINT `uniprot_feature_evidence_ibfk_1` FOREIGN KEY (`uniprot_accession`, `feature_rank`) REFERENCES `uniprot_features` (`uniprot_accession`, `feature_rank`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `refseq_alignment_audits` (
  `reference_id` int unsigned NOT NULL,
  `alignment_status` varchar(128) NOT NULL,
  `source_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `audit_json` json NOT NULL,
  PRIMARY KEY (`reference_id`),
  CONSTRAINT `fk_refseq_alignment_reference` FOREIGN KEY (`reference_id`) REFERENCES `refseq_references` (`reference_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
