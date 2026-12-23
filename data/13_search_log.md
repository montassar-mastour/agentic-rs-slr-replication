# Search log

One search: RS AND (AG OR RL), with the blocks given in `search_strategy.md`. Each
pairing (RS AND AG, RS AND RL) was run as a separate query on every source, and the
results were merged before deduplication. Counts are records returned per source and
block, before cross-source deduplication (`data/5_prisma_counts.csv`).

| Source | RS AND AG | Executed | RS AND RL | Executed |
|---|---|---|---|---|
| Scopus | 3,446 | December 2026 | 1,677 | December 2026 |
| Web of Science | 558 | December 2026 | 377 | December 2026 |
| IEEE Xplore | 434 | December 2026 | 348 | December 2026 |
| OpenAlex | 152 (+82 update) | July 2026 (update December 2026) | 1,594 (+168 update) | November 2026 (update December 2026) |
| Semantic Scholar | 476 (+439 update) | July 2026 (update December 2026) | 993 (+862 update) | November 2026 (update December 2026) |
| arXiv | 70 (+34 update) | July 2026 (update December 2026) | 356 (+24 update) | November 2026 (update December 2026) |

Total: 12,090 records.

Deduplication proceeds in the order RS AND AG pool (`data/12c_agentic_block_pool_counts.csv`;
3,847 records after cleaning), then RS AND RL records new to it (2,371), then the update
records new to both. The update of both blocks on the API sources covers records
published 2026-07-02 to 2026-12-05 (`data/16_rl_update_search_counts.csv` for the
RS AND RL update). The overlap of the RS AND AG update with the pool is counted on a
re-execution of its sub-queries on 7 December 2026; candidate counts are exact.
`data/1b_screened_records.csv` lists the records screened, used for Figure 2 and the
descriptive analysis of Section 3; for the RS AND AG update it holds the candidates as
screened and the other records of the re-execution.

Processing scripts: `scripts/preprocessing/core_rerun_three_sources.py`,
`rebuild_core_pool_december.py` and `rebuild_prisma_december.py` (PRISMA counts and
`data/12d_candidate_outcomes.csv`), with `sensitivity_rl_search.py`,
`sensitivity_six_sources.py` (RS AND RL) and `update_core_search.py` (update).
