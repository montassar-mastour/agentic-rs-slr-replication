# Replication package: Agentic Recommender Systems: A Cross-Paradigm Systematic Review and Taxonomy

Materials supporting the review. Section numbers refer to the paper.

## Data

The review runs one search, RS AND (AG OR RL), with two agency blocks (Section 2.2 of the paper and `search_strategy.md`). Each pairing was run as a separate query on every source, and the results were merged before deduplication. `data/13_search_log.md` gives the records returned per source and block.

| File | Content | Paper |
|---|---|---|
| `data/0_included_reports.csv` | The 270 included reports: number, title, year, venue, DOI, stratum, overall appraisal and bibliography key | 2.4 |
| `data/1_screened_pool_1271.csv` | Records of the first execution of the agentic block on the API sources and of the first screening round, with the keyword-screen axes | 2.4 |
| `data/1b_screened_records.csv` | The records screened: both agency blocks and the update of the API sources after cleaning and deduplication (`data/13_search_log.md`), with source, year, venue, DOI and block; basis of Figure 2 and the descriptive analysis | 2.2, 3 |
| `data/2_title_abstract_decisions.csv` | Title/abstract decisions and exclusion reasons, first screening round | 2.4 |
| `data/3_audit_reversals.csv` | Decisions reversed at the verification audit, with justifications | 2.4 |
| `data/4_fulltext_decisions_core.csv` | Report-level outcome, stratum, reason and overall appraisal score, first screening round | 2.4, 2.6 |
| `data/5_prisma_counts.csv` | Counts behind the PRISMA flow diagram, by source and block | 2.4 |
| `data/6_quality_criteria_scores.csv` | Criterion-level assessment with supporting notes | 2.6, 4.10 |
| `data/7_structural_profile.csv` | Structural coding of the 249 primary studies | 3.3, 3.5 |
| `data/8_taxonomy_coding.csv` | Five-dimension coding; 248 classified systems | 4.2–4.9, App. A |
| `data/9a_rl_block_search_counts.csv` | Cleaning counts for the reinforcement-learning block on the six sources | 2.2, 2.4 |
| `data/9b_rl_block_title_abstract_decisions.csv` | Title/abstract decisions for reinforcement-learning-block records new to the agentic-block pool | 2.4 |
| `data/9c_rl_block_fulltext_decisions.csv` | Report-level decisions for those records, including those not retrieved; `n` for included studies | 2.4 |
| `data/9d_rl_block_extraction_and_coding.csv` | Extraction, appraisal and five-dimension coding of the included studies | 4 |
| `data/10_user_model_and_deployment_coding.csv` | Deployment maturity, recommendation task, preference representation, elicitation and update, and explanation for the 249 primary studies | 3.4, 3.6 |
| `data/11a_update_title_abstract_decisions.csv` | Title/abstract decisions for the December update candidates and for records passing the keyword screen with singular or plural matching | 2.2, 2.4 |
| `data/11b_update_fulltext_decisions.csv` | Report-level decisions for those records, including those not retrieved; `n` for included studies | 2.4 |
| `data/11c_update_and_december_extraction_and_coding.csv` | Extraction, appraisal and five-dimension coding of the reports numbered 301–431 | 4 |
| `data/12a_december_title_abstract_decisions.csv` | Title/abstract decisions for the December records of Scopus, Web of Science and IEEE Xplore (`c`) and the remaining records of the merged pool (`m`) | 2.4 |
| `data/12b_december_report_decisions.csv` | Report-level decisions for those records, including those not retrieved; `n` for included studies | 2.4 |
| `data/12c_agentic_block_pool_counts.csv` | Cleaning counts for the agentic block on the six sources | 2.4 |
| `data/12d_candidate_outcomes.csv` | Block, source and outcome of every keyword-screen candidate | 2.4 |
| `data/15a_december_screen_title_abstract_decisions.csv` | Title/abstract decisions for records of the screened pools and of the agentic-block update that pass the keyword screen through the agency terms *agents*, *language-model agent*, *MARL* and related forms, and for the candidates of the reinforcement-learning-block update | 2.2, 2.4 |
| `data/15b_december_screen_report_decisions.csv` | Report-level decisions for those records, including those not retrieved; `n` for included reports | 2.4 |
| `data/15c_december_screen_extraction_and_coding.csv` | Extraction, appraisal and five-dimension coding of the reports numbered 432–480 | 4 |
| `data/15d_reassessed_inclusions.csv` | Reports first included and excluded on reassessment against the agency (EC2) or task (EC1) condition, with the justification | 2.4 |
| `data/16_rl_update_search_counts.csv` | Cleaning counts for the update of the reinforcement-learning block on OpenAlex, Semantic Scholar and arXiv | 2.2, 2.4 |
| `data/13_search_log.md` | Records returned and month of execution per source and block | 2.2 |
| `data/14_coding_agreement.csv` | Agreement between the original and second coding, per item: percent agreement, Cohen's kappa with confidence interval, and Gwet's AC1, for each sample and pooled (the pooled rows are those reported) | 2.5.2 |

Records are linked across files by the identifier `n`, where present. Studies from the reinforcement-learning block carry `n` = 100 + their identifier in round 1 (103–159), run on OpenAlex, Semantic Scholar and arXiv, and `n` = 200 + their identifier in round 2 (202–245), run on Scopus, Web of Science and IEEE Xplore. Reports from the December update and from records passing the keyword screen with singular or plural matching carry `n` = 301–363, reports from the December records of Scopus, Web of Science and IEEE Xplore and the rest of the merged pool `n` = 364–431, and reports from the December screen of `data/15a` `n` = 432–480.

## Scripts

`scripts/preprocessing/cleaning_paper1_agentic_rs.R` is the R pipeline for collection, harmonisation, deduplication and the automatic keyword screen of the first execution on the API sources. It needs the environment variables `OPENALEX_API_KEY`, `SS_API_KEY` and `OPENALEX_MAILTO`. Its header also mentions sources that were not used in the review; the six sources are those listed in the paper.

The December pipeline is in Python. `scripts/preprocessing/core_rerun_three_sources.py` cleans the agentic-block exports of Scopus, Web of Science and IEEE Xplore; `sensitivity_rl_search.py` and `sensitivity_six_sources.py` run and clean the reinforcement-learning block; `update_core_search.py` re-executes the agentic block on the API sources for the update; `rebuild_core_pool_december.py` and `rebuild_prisma_december.py` merge the blocks, deduplicate in the order given in `data/13_search_log.md`, and produce the PRISMA counts and `data/12d_candidate_outcomes.csv`; `build_screened_records.py` lists the records screened (`data/1b_screened_records.csv`), which the figure scripts read. `scripts/extraction/number_core3_records.py` and `integrate_update_search.py` number and merge the coded reports into the corpus files.

The other folders hold the Python used for coding checks, tables and figures. Paths assume the original project layout, so scripts that read reports, abstracts or raw exports will not run from this package alone.

The queries for each source are in `search_strategy.md`.

## Not included

Full texts, abstracts and raw database exports are not redistributed, for copyright and licence reasons. Records can be located through their DOIs.

## Licence

Code (`scripts/`) is released under the MIT License (`LICENSE`). Data (`data/`) and documentation are released under the Creative Commons Attribution 4.0 International licence, CC BY 4.0 (`LICENSE-DATA`).

## How to cite

Please cite the paper and this package. DOI: [10.5281/zenodo.24800877](https://doi.org/10.5281/zenodo.24800877) (all versions; v1.2.0: [10.5281/zenodo.25574903](https://doi.org/10.5281/zenodo.25574903))
