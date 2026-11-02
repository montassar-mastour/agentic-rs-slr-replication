# Replication package: Agentic Recommender Systems: A Systematic Literature Review Across Learning Paradigms

Materials supporting the review. Section numbers refer to the paper.

## Data

| File | Content | Paper |
|---|---|---|
| `data/1_screened_pool_1271.csv` | Records entering screening, with the keyword-screen axes | 2.3 |
| `data/2_title_abstract_decisions.csv` | Title/abstract decisions and exclusion reasons | 2.3 |
| `data/3_audit_reversals.csv` | Decisions reversed at the verification audit, with justifications | 2.3 |
| `data/4_fulltext_decisions_94.csv` | Full-text outcome, stratum, reason and overall appraisal score | 2.3, 2.4 |
| `data/5_prisma_counts.csv` | Counts behind the PRISMA flow diagram | 2.3 |
| `data/6_quality_criteria_scores.csv` | Criterion-level appraisal with supporting notes | 2.4, 4.9 |
| `data/7_structural_profile.csv` | Structural coding of the primary studies | 4.1 |
| `data/8_taxonomy_coding.csv` | Five-dimension coding of the classified systems | 4.2–4.8 |

Records are linked across files by the identifier `n`, where present.

## Scripts

| Script | Produces | Paper |
|---|---|---|
| `scripts/preprocessing/cleaning_paper1_agentic_rs.R` | Collection, harmonisation, deduplication and the automatic keyword screen | 2.1–2.3 |
| `scripts/bibliometrics/make_prisma_flow.py` | PRISMA flow diagram | 2.3 |
| `scripts/bibliometrics/make_source_flow.py` | Flow of records from source to publisher | 2.1 |
| `scripts/bibliometrics/field_map_stats.py` | Descriptive statistics of the retrieved literature and the corpus | 3 |
| `scripts/bibliometrics/keyword_network.py` | Keyword co-occurrence over the screened pool | 3 |
| `scripts/bibliometrics/tradition_association.py` | Association between research-tradition vocabularies | 3 |
| `scripts/bibliometrics/openalex_enrich.py`, `openalex_stats.py` | Authorship, affiliation and citation statistics | 3 |
| `scripts/bibliometrics/make_figures.py`, `figstyle.py` | Figures of Section 3 | 3 |
| `scripts/bibliometrics/make_taxonomy_figure.py` | Taxonomy figure | 4 |
| `scripts/extraction/make_structural_table.py` | Structural profile table | 4.1 |
| `scripts/extraction/code_framework_v2.py` | Optimisation and agentic-span codes | 4.6, 4.7 |
| `scripts/extraction/code_performance_evidence.py` | Performance comparisons by protocol | 5.2 |

The R pipeline reads the Scopus, Web of Science and IEEE Xplore exports from the working directory and needs the environment variables `OPENALEX_API_KEY`, `SS_API_KEY` and `OPENALEX_MAILTO` for the API sources. Run it and the Python scripts from the repository root. Scripts that read full texts or abstracts need those files, which are not redistributed.

The queries for each source are in `search_strategy.md`.

## Not included

Full texts, abstracts and raw database exports are not redistributed, for copyright and licence reasons. Records can be located through their DOIs.

## Licence

Code in `scripts/` is released under the MIT License (`LICENSE`). Data and documentation, including `data/`, `README.md` and `search_strategy.md`, are released under the Creative Commons Attribution 4.0 International licence (`LICENSE-DATA`).

Both licences cover the author's own work: the screening decisions, appraisal scores, coding and notes. Bibliographic metadata originating from third-party databases remains subject to the terms of those sources.
