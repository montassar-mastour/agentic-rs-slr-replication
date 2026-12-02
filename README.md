# Replication package: Agentic Recommender Systems: A Cross-Paradigm Systematic Review and Taxonomy

Materials supporting the review. Section numbers refer to the paper.

## Data

| File | Content | Paper |
|---|---|---|
| `data/1_screened_pool_1271.csv` | Records entering screening, with the keyword-screen axes | 2.4 |
| `data/2_title_abstract_decisions.csv` | Title/abstract decisions and exclusion reasons | 2.4 |
| `data/3_audit_reversals.csv` | Decisions reversed at the verification audit, with justifications | 2.4 |
| `data/4_fulltext_decisions_94.csv` | Full-text outcome, stratum, reason and overall appraisal score | 2.4, 2.6 |
| `data/5_prisma_counts.csv` | Counts behind the PRISMA flow diagram | 2.4 |
| `data/6_quality_criteria_scores.csv` | Criterion-level assessment with supporting notes | 2.6, 4.10 |
| `data/7_structural_profile.csv` | Structural coding of the primary studies | 3.3, 3.5 |
| `data/8_taxonomy_coding.csv` | Five-dimension coding of the classified systems | 4.2–4.9, App. C |
| `data/9a_sensitivity_search_counts.csv` | Counts for the supplementary reinforcement-learning search | 2.2 |
| `data/9b_sensitivity_title_abstract_decisions.csv` | Title/abstract decisions for the 74 new candidates | 2.2, 2.4 |
| `data/9c_sensitivity_fulltext_decisions.csv` | Full-text decisions for the 27 assessed reports; `n` for included studies | 2.2, 2.4 |
| `data/9d_sensitivity_extraction_and_coding.csv` | Extraction, appraisal and five-dimension coding of the 18 included studies | 2.2, 4 |
| `data/10_user_model_and_deployment_coding.csv` | Deployment maturity, recommendation task, preference representation, elicitation and update, and explanation for the 74 primary studies | 3.4, 3.6 |

Records are linked across files by the identifier `n`, where present. Studies from the supplementary search carry `n` = 100 + their supplementary identifier (103–159).

## Scripts

`scripts/preprocessing/cleaning_paper1_agentic_rs.R` is the R pipeline for collection, harmonisation, deduplication and the automatic keyword screen. It reads the Scopus, Web of Science and IEEE Xplore exports from the working directory and needs the environment variables `OPENALEX_API_KEY`, `SS_API_KEY` and `OPENALEX_MAILTO` for the API sources. Its header also mentions sources that were not used in the review; the six sources are those listed in the paper.

The other folders hold the Python used for corpus assembly, coding checks, tables and figures. Paths assume the original project layout, so scripts that read full texts or abstracts will not run from this package alone.

The queries for each source are in `search_strategy.md`. `scripts/preprocessing/sensitivity_rl_search.py` runs the supplementary search on the three API sources and applies the same cleaning and keyword screen.

## Not included

Full texts, abstracts and raw database exports are not redistributed, for copyright and licence reasons. Records can be located through their DOIs.

## Licence

Code (`scripts/`) is released under the MIT License (`LICENSE`). Data (`data/`) and documentation are released under the Creative Commons Attribution 4.0 International licence, CC BY 4.0 (`LICENSE-DATA`).

## How to cite

Please cite the paper and this package. DOI: [ZENODO DOI]
