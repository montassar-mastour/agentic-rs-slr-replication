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
| OpenAlex | 152 (+82 update) | July 2026 (update December 2026) | 1,594 | November 2026 |
| Semantic Scholar | 476 (+439 update) | July 2026 (update December 2026) | 993 | November 2026 |
| arXiv | 70 (+34 update) | July 2026 (update December 2026) | 356 | November 2026 |

Total: 11,036 records.

Deduplication proceeds in the order RS AND AG pool (`data/12c_agentic_block_pool_counts.csv`;
3,847 records after cleaning), then RS AND RL records new to it (2,371), then the update
records new to both. `data/1b_retrieved_records_6218.csv` holds the 6,218 records of the
first two steps, used for the descriptive analysis of Section 3. The update overlap
(update records already in the pool) is counted on a re-execution of the update
sub-queries on 7 December 2026; candidate counts are exact.

Processing scripts: `scripts/preprocessing/core_rerun_three_sources.py`,
`rebuild_core_pool_december.py` and `rebuild_prisma_december.py` (PRISMA counts and
`data/12d_candidate_outcomes.csv`), with `sensitivity_rl_search.py`,
`sensitivity_six_sources.py` (RS AND RL) and `update_core_search.py` (update).
