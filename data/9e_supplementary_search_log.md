# Supplementary reinforcement-learning search — execution log

Dates are reported by month in the paper (author decision, 3 Dec 2026). The paper states that the
supplementary search was executed in **November–December 2026**. The November API results are kept
as run; `api_nov2026/` holds an identical archive copy.

| Source | Executed | Records returned | Retrieval | File |
|---|---|---|---|---|
| OpenAlex | November 2026 | 1,594 | API, all matching records, 14 sub-queries | raw_openalex.csv |
| Semantic Scholar | November 2026 | 993 | API, top 100 per sub-query, 14 sub-queries | raw_semantic_scholar.csv |
| arXiv | November 2026 | 356 | API, up to 2,000 per sub-query, 14 sub-queries | raw_arxiv.csv |
| IEEE Xplore | December 2026 | 348 | Command Search, All Metadata, 2021–2026, all results exported | ieee_rl.csv |
| Scopus | December 2026 | 1,677 | TITLE-ABS-KEY, 2021–2026, English, all results exported | scopus_rl.csv |
| Web of Science | December 2026 | 377 | TS=, 2021–2026, English, Full Record, all results exported | wos_rl.xls |

Processing: `scripts/preprocessing/sensitivity_six_sources.py` → `counts_6src.csv`.
