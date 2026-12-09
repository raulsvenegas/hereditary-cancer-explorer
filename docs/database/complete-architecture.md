# Complete Database Architecture

Generated from the live MySQL schema metadata.

Only declared foreign key relationships are drawn.

```mermaid
erDiagram
    hereditary_cancer_etl__study_acmg_web_cache
    hereditary_cancer_etl__study_clingen_web_cache
    hereditary_cancer_etl__study_extended_records
    hereditary_cancer_etl__study_extended_snapshots
    hereditary_cancer_etl__study_extended_variant_links
    hereditary_cancer_etl__study_gene_disease_web_cache
    hereditary_cancer_etl__study_gnomad_frequencies
    hereditary_cancer_etl__study_gnomad_variants
    hereditary_cancer_etl__study_population_web_cache
    hereditary_cancer_etl__study_pubmed_association_links
    hereditary_cancer_etl__study_pubmed_publications
    hereditary_cancer_etl__study_pubmed_snapshots
    hereditary_cancer_etl__study_vep_transcripts
    hereditary_cancer_etl__study_vep_variants
    hereditary_cancer_etl__study_web_catalog_cache
    hereditary_cancer_l10__alphafold_models
    hereditary_cancer_l10__alphafold_residues
    hereditary_cancer_l10__clingen_gene_validity
    hereditary_cancer_l10__clinvar_variants
    hereditary_cancer_l10__ensembl_exons
    hereditary_cancer_l10__ensembl_genes
    hereditary_cancer_l10__ensembl_transcript_exons
    hereditary_cancer_l10__ensembl_transcripts
    hereditary_cancer_l10__ensembl_uniprot_validations
    hereditary_cancer_l10__gencc_gene_disease
    hereditary_cancer_l10__genes
    hereditary_cancer_l10__mondo_omim_mappings
    hereditary_cancer_l10__previous_study_summary
    hereditary_cancer_l10__protein_coordinate_maps
    hereditary_cancer_l10__protein_residue_mappings
    hereditary_cancer_l10__pubmed_association_links
    hereditary_cancer_l10__pubmed_publications
    hereditary_cancer_l10__pubmed_snapshots
    hereditary_cancer_l10__refseq_alignment_audits
    hereditary_cancer_l10__refseq_protein_sequences
    hereditary_cancer_l10__refseq_references
    hereditary_cancer_l10__source_databases
    hereditary_cancer_l10__uniprot_ensembl_mappings
    hereditary_cancer_l10__uniprot_feature_evidence
    hereditary_cancer_l10__uniprot_features
    hereditary_cancer_l10__uniprot_proteins
    hereditary_cancer_l10__uniprot_references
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
    hereditary_cancer_etl__study_extended_snapshots ||--o{ hereditary_cancer_etl__study_extended_records : "fk_extended_record_snapshot"
    hereditary_cancer_etl__study_extended_snapshots ||--o{ hereditary_cancer_etl__study_extended_variant_links : "fk_extended_link_snapshot"
    hereditary_cancer_etl__study_gnomad_variants ||--o{ hereditary_cancer_etl__study_gnomad_frequencies : "fk_gnomad_variant"
    hereditary_cancer_etl__study_pubmed_publications ||..o{ hereditary_cancer_etl__study_pubmed_association_links : "fk_pubmed_link_publication"
    hereditary_cancer_etl__study_pubmed_snapshots ||--o{ hereditary_cancer_etl__study_pubmed_publications : "fk_pubmed_publication_snapshot"
    hereditary_cancer_etl__study_extended_snapshots ||..o{ hereditary_cancer_etl__study_pubmed_snapshots : "fk_pubmed_extended_snapshot"
    hereditary_cancer_etl__study_vep_variants ||--o{ hereditary_cancer_etl__study_vep_transcripts : "fk_vep_variant"
```

Relationships requiring manual cardinality review: 0
