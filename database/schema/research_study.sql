-- Hereditary Cancer Explorer
-- Source schema: hereditary_cancer_etl
-- Schema-only installation script.
-- Select a new, empty MySQL database first.
-- No scientific or clinical row data included.
-- No DROP or destructive statements.
-- Tables ordered by foreign key dependencies.

SET NAMES utf8mb4;

CREATE TABLE `study_acmg_web_cache` (
  `study_hgvs` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `gene_symbol` varchar(20) DEFAULT NULL,
  `franklin_classification` varchar(100) DEFAULT NULL,
  `acmg_criteria` json DEFAULT NULL,
  `identity_status` varchar(150) DEFAULT NULL,
  `annotation_source` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`study_hgvs`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `study_clingen_web_cache` (
  `source_sha256` char(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `association_id` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `gene_symbol` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `disease_name` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `franklin_evidence` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `external_source` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `external_evidence` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `inheritance` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `assertion_date` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `source_url` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  KEY `idx_clingen_gene` (`gene_symbol`),
  KEY `idx_clingen_association` (`association_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `study_extended_snapshots` (
  `snapshot_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `json_sha256` char(64) CHARACTER SET ascii COLLATE ascii_general_ci NOT NULL,
  `catalog_sha256` char(64) CHARACTER SET ascii COLLATE ascii_general_ci NOT NULL,
  `genome_assembly` varchar(20) NOT NULL,
  `genomic_alleles` int unsigned NOT NULL,
  `hgvs_references` int unsigned NOT NULL,
  `total_records` int unsigned NOT NULL,
  `metadata` json NOT NULL,
  `imported_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`snapshot_sha256`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `study_gene_disease_web_cache` (
  `source_sha256` char(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `association_id` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `gene_symbol` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `disease_name` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `omim_id` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `mondo_id` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `evidence_level` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `inheritance` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `franklin_url` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `evidence_scope` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `reference_links` json DEFAULT NULL,
  `context_type` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `cancer_types` json,
  KEY `idx_disease_gene` (`gene_symbol`),
  KEY `idx_disease_association` (`association_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `study_gnomad_variants` (
  `source_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `study_hgvs` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `gene_symbol` varchar(30) DEFAULT NULL,
  `variant_id` varchar(500) DEFAULT NULL,
  `dataset_id` varchar(50) DEFAULT NULL,
  `query_status` varchar(100) DEFAULT NULL,
  `validation_status` varchar(150) DEFAULT NULL,
  `original_resolution_status` varchar(150) DEFAULT NULL,
  `gnomad_url` text,
  `downloaded_at` varchar(50) DEFAULT NULL,
  `payload` json NOT NULL,
  `imported_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`source_sha256`,`study_hgvs`),
  KEY `idx_gnomad_variant_gene` (`gene_symbol`),
  KEY `idx_gnomad_variant_hgvs` (`study_hgvs`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `study_population_web_cache` (
  `study_hgvs` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL,
  `gene_symbol` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `allele_key` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `population_database` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `population_group` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `dataset` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `release_family` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `exact_release` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `allele_count` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `allele_number` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `allele_frequency` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `homozygote_count` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `franklin_percent` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `frequency_status` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `reporting_source` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `gnomad_url` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `franklin_url` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  KEY `idx_population_hgvs` (`study_hgvs`),
  KEY `idx_population_gene` (`gene_symbol`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `study_vep_variants` (
  `source_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `study_hgvs` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `gene_symbol` varchar(20) DEFAULT NULL,
  `original_resolution_status` varchar(150) DEFAULT NULL,
  `validation_status` varchar(150) NOT NULL,
  `genomic_match` tinyint(1) NOT NULL,
  `transcript_count` int unsigned DEFAULT NULL,
  `exact_transcript_count` int unsigned DEFAULT NULL,
  `matched_protein_change` tinyint(1) NOT NULL,
  `downloaded_at` varchar(50) DEFAULT NULL,
  `payload` json NOT NULL,
  `imported_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`source_sha256`,`study_hgvs`),
  KEY `idx_vep_variant_gene` (`gene_symbol`),
  KEY `idx_vep_variant_hgvs` (`study_hgvs`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `study_web_catalog_cache` (
  `study_hgvs` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `gene_symbol` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `clinvar_id` bigint DEFAULT NULL,
  `clinvar_classification` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `franklin_classification` longtext COLLATE utf8mb4_unicode_ci,
  `molecular_consequence` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `clinvar_conditions` longtext COLLATE utf8mb4_unicode_ci,
  `genome_assembly` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `chromosome` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `genomic_position` bigint unsigned DEFAULT NULL,
  `reference_allele` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `alternative_allele` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin,
  `variant_category` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci,
  `image_filename` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci,
  `clinvar_url` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL,
  `resolution_status` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `has_genomic_image` int NOT NULL DEFAULT '0',
  PRIMARY KEY (`study_hgvs`),
  KEY `idx_study_gene` (`gene_symbol`),
  KEY `idx_study_clinvar` (`clinvar_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `study_extended_records` (
  `snapshot_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `section_name` varchar(80) NOT NULL,
  `record_number` int unsigned NOT NULL,
  `record_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `gene_symbol` varchar(50) DEFAULT NULL,
  `variant_id` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL,
  `association_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL,
  `payload` json NOT NULL,
  `imported_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`snapshot_sha256`,`section_name`,`record_number`),
  KEY `idx_extended_gene` (`section_name`,`gene_symbol`),
  KEY `idx_extended_variant` (`variant_id`),
  KEY `idx_extended_association` (`association_id`),
  KEY `idx_extended_record_hash` (`record_sha256`),
  CONSTRAINT `fk_extended_record_snapshot` FOREIGN KEY (`snapshot_sha256`) REFERENCES `study_extended_snapshots` (`snapshot_sha256`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `study_extended_variant_links` (
  `snapshot_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `study_hgvs` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `gene_symbol` varchar(50) DEFAULT NULL,
  `variant_id` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `resolution_status` varchar(200) DEFAULT NULL,
  PRIMARY KEY (`snapshot_sha256`,`study_hgvs`),
  KEY `idx_extended_link_variant` (`variant_id`),
  KEY `idx_extended_link_gene` (`gene_symbol`),
  CONSTRAINT `fk_extended_link_snapshot` FOREIGN KEY (`snapshot_sha256`) REFERENCES `study_extended_snapshots` (`snapshot_sha256`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `study_gnomad_frequencies` (
  `source_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `study_hgvs` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `frequency_number` int unsigned NOT NULL,
  `gene_symbol` varchar(30) DEFAULT NULL,
  `variant_id` varchar(500) DEFAULT NULL,
  `population_database` varchar(50) DEFAULT NULL,
  `dataset` varchar(50) DEFAULT NULL,
  `dataset_id` varchar(50) DEFAULT NULL,
  `release_family` varchar(30) DEFAULT NULL,
  `exact_release` varchar(50) DEFAULT NULL,
  `population_group` varchar(100) DEFAULT NULL,
  `allele_count` bigint unsigned DEFAULT NULL,
  `allele_number` bigint unsigned DEFAULT NULL,
  `allele_frequency` double DEFAULT NULL,
  `homozygote_count` bigint unsigned DEFAULT NULL,
  `frequency_status` varchar(100) DEFAULT NULL,
  `gnomad_url` text,
  `payload` json NOT NULL,
  `imported_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`source_sha256`,`study_hgvs`,`frequency_number`),
  KEY `idx_gnomad_frequency_hgvs` (`study_hgvs`),
  KEY `idx_gnomad_frequency_gene` (`gene_symbol`),
  KEY `idx_gnomad_frequency_status` (`frequency_status`),
  CONSTRAINT `fk_gnomad_variant` FOREIGN KEY (`source_sha256`, `study_hgvs`) REFERENCES `study_gnomad_variants` (`source_sha256`, `study_hgvs`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `study_pubmed_snapshots` (
  `snapshot_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `extended_snapshot_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `pubmed_sha256` char(64) CHARACTER SET ascii COLLATE ascii_general_ci NOT NULL,
  `quality_sha256` char(64) CHARACTER SET ascii COLLATE ascii_general_ci NOT NULL,
  `publication_count` int unsigned NOT NULL,
  `retrieved_count` int unsigned NOT NULL,
  `association_count` int unsigned NOT NULL,
  `metadata` json NOT NULL,
  `imported_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`snapshot_sha256`),
  KEY `fk_pubmed_extended_snapshot` (`extended_snapshot_sha256`),
  CONSTRAINT `fk_pubmed_extended_snapshot` FOREIGN KEY (`extended_snapshot_sha256`) REFERENCES `study_extended_snapshots` (`snapshot_sha256`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `study_vep_transcripts` (
  `source_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `study_hgvs` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `transcript_number` int unsigned NOT NULL,
  `gene_symbol` varchar(20) DEFAULT NULL,
  `gene_id` varchar(100) DEFAULT NULL,
  `transcript_id` varchar(100) DEFAULT NULL,
  `protein_id` varchar(100) DEFAULT NULL,
  `hgvsc` text,
  `hgvsp` text,
  `amino_acids` text,
  `codons` text,
  `protein_start` int DEFAULT NULL,
  `protein_end` int DEFAULT NULL,
  `consequence_terms` json DEFAULT NULL,
  `impact` varchar(50) DEFAULT NULL,
  `biotype` varchar(100) DEFAULT NULL,
  `mane_select` varchar(100) DEFAULT NULL,
  `mane_plus_clinical` varchar(100) DEFAULT NULL,
  `canonical` tinyint DEFAULT NULL,
  `sift_prediction` varchar(100) DEFAULT NULL,
  `sift_score` double DEFAULT NULL,
  `polyphen_prediction` varchar(100) DEFAULT NULL,
  `polyphen_score` double DEFAULT NULL,
  `exact_study_transcript` tinyint(1) DEFAULT NULL,
  `preferred_annotation` tinyint(1) DEFAULT NULL,
  `payload` json NOT NULL,
  `imported_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`source_sha256`,`study_hgvs`,`transcript_number`),
  KEY `idx_vep_transcript_hgvs` (`study_hgvs`),
  KEY `idx_vep_transcript_gene` (`gene_symbol`),
  KEY `idx_vep_transcript_id` (`transcript_id`),
  KEY `idx_vep_preferred` (`study_hgvs`,`preferred_annotation`),
  CONSTRAINT `fk_vep_variant` FOREIGN KEY (`source_sha256`, `study_hgvs`) REFERENCES `study_vep_variants` (`source_sha256`, `study_hgvs`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `study_pubmed_publications` (
  `snapshot_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `pmid` varchar(20) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `title` text,
  `authors` json DEFAULT NULL,
  `journal` text,
  `journal_abbreviation` varchar(255) DEFAULT NULL,
  `publication_year` smallint unsigned DEFAULT NULL,
  `publication_month` varchar(30) DEFAULT NULL,
  `publication_day` varchar(30) DEFAULT NULL,
  `doi` text,
  `pmcid` varchar(30) DEFAULT NULL,
  `publication_types` json DEFAULT NULL,
  `related_publication_notices` json DEFAULT NULL,
  `retrieval_status` varchar(100) NOT NULL,
  `source_url` text,
  `retrieved_at` varchar(50) DEFAULT NULL,
  `payload` json NOT NULL,
  PRIMARY KEY (`snapshot_sha256`,`pmid`),
  KEY `idx_pubmed_pmid` (`pmid`),
  KEY `idx_pubmed_year` (`publication_year`),
  KEY `idx_pubmed_status` (`retrieval_status`),
  CONSTRAINT `fk_pubmed_publication_snapshot` FOREIGN KEY (`snapshot_sha256`) REFERENCES `study_pubmed_snapshots` (`snapshot_sha256`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `study_pubmed_association_links` (
  `snapshot_sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `link_number` int unsigned NOT NULL,
  `pmid` varchar(20) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `association_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL,
  `gene_symbol` varchar(50) DEFAULT NULL,
  `disease_name` text,
  `quality_status` varchar(150) NOT NULL,
  `scientific_relevance` varchar(150) DEFAULT NULL,
  `source_link_confirmed` tinyint(1) NOT NULL,
  `omim_disease_collision` tinyint(1) NOT NULL,
  `omim_mapping_collision` tinyint(1) NOT NULL,
  `review_required` tinyint(1) NOT NULL,
  `payload` json NOT NULL,
  PRIMARY KEY (`snapshot_sha256`,`link_number`),
  KEY `idx_pubmed_link_pmid` (`pmid`),
  KEY `idx_pubmed_link_gene` (`gene_symbol`),
  KEY `idx_pubmed_link_association` (`association_id`),
  KEY `idx_pubmed_link_quality` (`quality_status`),
  KEY `fk_pubmed_link_publication` (`snapshot_sha256`,`pmid`),
  CONSTRAINT `fk_pubmed_link_publication` FOREIGN KEY (`snapshot_sha256`, `pmid`) REFERENCES `study_pubmed_publications` (`snapshot_sha256`, `pmid`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
