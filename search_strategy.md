# Search strategy

Queries as they appear in `scripts/preprocessing/cleaning_paper1_agentic_rs.R`.

## Scopus, Web of Science, IEEE Xplore (web interfaces)

```
("recommender system" OR "recommendation system")
AND ("agentic" OR "autonomous agent" OR "AI agent" OR "multi-agent"
     OR "large language model" OR "LLM" OR "RAG"
     OR "retrieval augmented generation" OR "POMDP"
     OR "markov decision process" OR "generative AI")
```

The string was adapted to each interface's syntax.

## OpenAlex (API, title and abstract search, 2021-01-01 to 2026-07-01)

- agentic recommender system
- agentic recommendation
- LLM recommender system
- large language model recommender system
- multi-agent recommender system
- multi-agent recommendation
- RAG recommender system
- retrieval augmented generation recommender system

## Semantic Scholar (API, relevance search, 2021 to 2026)

- agentic recommender system
- autonomous agent recommendation LLM
- large language model recommender system
- multi-agent recommendation
- RAG recommender system

## arXiv (API, title or abstract)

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

## Supplementary reinforcement-learning search

Run on all six sources with the same fields and publication window as the main search: OpenAlex, Semantic Scholar and arXiv in November 2026 (`scripts/preprocessing/sensitivity_rl_search.py`), and Scopus, Web of Science and IEEE Xplore in December 2026 (merged by `scripts/preprocessing/sensitivity_six_sources.py`). Appendix A of the paper and `data/9e_supplementary_search_log.md` give the string, filters, limit and record count for each source.

```
("recommender system" OR "recommendation system")
AND ("reinforcement learning" OR "policy learning" OR "sequential decision-making"
     OR "multi-agent reinforcement learning" OR "MARL" OR "Q-learning" OR "actor-critic")
```

On Scopus (`TITLE-ABS-KEY`), Web of Science (`TS=`) and IEEE Xplore (All Metadata) the full expression was used. Each API source was queried with one sub-query per pair of terms from the two blocks (14 sub-queries). Records already in the screened pool were removed by DOI and normalised title before screening.
