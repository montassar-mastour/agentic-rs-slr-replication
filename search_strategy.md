# Search strategy

One search with two agency blocks: RS AND (AG OR RL). Each pairing, RS AND AG and RS AND RL, was run as a separate query on every source, and the results were merged before deduplication. `data/13_search_log.md` gives the month of execution and records returned for each source and block.

## Agentic block (RS AND AG)

### Scopus, Web of Science, IEEE Xplore (web interfaces, December 2026)

```
("recommender system" OR "recommendation system")
AND ("agentic" OR "autonomous agent" OR "AI agent" OR "multi-agent"
     OR "large language model" OR "LLM" OR "RAG"
     OR "retrieval augmented generation" OR "POMDP"
     OR "markov decision process" OR "generative AI")
```

Scopus: `TITLE-ABS-KEY`, 2021–2026, English; Web of Science: `TS=`, 2021–2026, English; IEEE Xplore: Command Search, All Metadata, 2021–2026. All results exported.

### OpenAlex (API, title and abstract search, 2021-01-01 to 2026-07-01)

- agentic recommender system
- agentic recommendation
- LLM recommender system
- large language model recommender system
- multi-agent recommender system
- multi-agent recommendation
- RAG recommender system
- retrieval augmented generation recommender system

### Semantic Scholar (API, relevance search, 2021 to 2026)

- agentic recommender system
- autonomous agent recommendation LLM
- large language model recommender system
- multi-agent recommendation
- RAG recommender system

### arXiv (API, title or abstract)

- agentic recommender system
- agentic recommendation
- autonomous agent recommendation
- LLM recommender system
- large language model recommendation
- multi-agent recommender system
- multi-agent recommendation
- RAG recommender system
- conversational recommender agent
- reasoning agent recommendation

## Reinforcement-learning block (RS AND RL)

Run on all six sources with the same fields and publication window: OpenAlex, Semantic Scholar and arXiv in November 2026 (`scripts/preprocessing/sensitivity_rl_search.py`), and Scopus, Web of Science and IEEE Xplore in December 2026 (merged by `scripts/preprocessing/sensitivity_six_sources.py`).

```
("recommender system" OR "recommendation system")
AND ("reinforcement learning" OR "policy learning" OR "sequential decision-making"
     OR "multi-agent reinforcement learning" OR "MARL" OR "Q-learning" OR "actor-critic")
```

On Scopus (`TITLE-ABS-KEY`), Web of Science (`TS=`) and IEEE Xplore (All Metadata) the full expression was used. Each API source was queried with one sub-query per pair of terms from the two blocks (14 sub-queries).

## Update

The agentic-block sub-queries of the API sources were re-executed in December 2026 on OpenAlex, Semantic Scholar and arXiv for records published from 2026-07-02 to 2026-12-05 (`scripts/preprocessing/update_core_search.py`), with the same fields, cleaning and keyword screen. Records already in the pool were removed by DOI and normalised title before screening. `data/13_search_log.md` gives the record count for each source.
