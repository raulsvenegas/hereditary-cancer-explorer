# Scientific and Technical Validation

## Local validation scope

The following results summarize the final local
technical audit performed on 9 December 2026.

They describe the validated development snapshot,
not continuous external monitoring.

## Reference database

| Metric | Verified result |
|---|---:|
| Reference genes | 68 |
| Public database tables | 27 |
| Research database tables | 15 |
| Rows across selected public scientific tables | 598,667 |
| Ensembl transcripts | 2,849 |
| Ensembl exons | 6,212 |
| UniProt references | 69 |
| AlphaFold models validated | 97/97 |
| Structural residue rows | 99,619 |
| Canonical residues covered | 66,019 |
| Protein coordinate maps | 176 |
| Residue mapping records | 139,887 |
| PubMed publications | 1,771 |

## Original research

| Metric | Result |
|---|---:|
| Original HGVS references | 103 |
| Genes represented | 58 |
| VEP transcript annotations | 6,587 |
| Preferred transcript references | 102 |
| Exact preferred transcript matches | 102 |
| Protein HGVS coverage | 87 |
| Missense references | 64 |
| Exact missense mappings | 61 |
| Computational mapping candidates | 3 |
| Stop-gained references | 11 |
| Frameshift references | 10 |
| Distinct truncating references | 21 |
| Truncating reference checks passed | 19 |
| Truncating references requiring review | 2 |
| Preferred transcript splice references | 18 |
| All-transcript splice references | 21 |

Consequence groups may overlap.

## Clinical classification coverage

| Metric | Result |
|---|---:|
| ClinVar classifications available | 93 |
| Franklin classifications available | 9 |
| References with both classifications | 0 |
| Exact classification agreement | Not assessable |

These results refer to classifications recorded
in the local research catalogue.

They do not imply complete coverage of all
external clinical databases.

## Application verification

- Public route regression: 18/18 passed.
- Private route protection: 7/7 passed.
- Study database access attempts in the tested
  public application: zero.
- Archived static backup URLs blocked: 28/28.
- Independent repository application tests:
  28/28 passed across both operating modes.
- Final technical audit: zero failed checks.

## Database schema installation

Clean schema installation test: **PASS**.

Both schema-only SQL scripts were successfully installed in an isolated MySQL 8.0 Docker container. The resulting architecture contains 42 tables, 497 columns and 31 foreign key constraints. The original databases were not modified. Scientific data population remains a separate step.

This test, when executed successfully, verifies
creation of the tables and reconciliation of table,
column and foreign key counts in temporary databases.

It does not establish independent data population
or full application reproducibility.

## Outstanding scientific limitations

1. A historical splicing audit reported 19
   references. The current preferred-transcript
   and all-transcript scopes contain 18 and 21,
   respectively. The historical scope requires
   methodological reconciliation.

2. The current catalogue contains 101 distinct
   complete genomic keys, one additional record
   sharing a key, and one incomplete genomic record.
   These counts do not independently establish
   the historical normalized allele count.

3. Three missense mappings are computational
   candidates rather than exact mappings.

4. Two truncating references require further review.

5. Splicing validator execution succeeded, but its
   complete aggregate output requires separate
   scientific interpretation.

6. Classification concordance cannot be assessed
   without paired comparable classifications.

7. Structural predictions are not experimental
   evidence of mutant protein function.

8. Local security tests do not certify the
   security of a future remote deployment.
