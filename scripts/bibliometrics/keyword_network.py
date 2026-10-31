"""Keyword co-occurrence over the 1,271 screened pool.

Tests whether the research traditions the review's screening rule distinguishes
are visible as separate communities in the field's own vocabulary.
Outputs counts only -- no figures.
"""
import csv, io, re, collections, sys
import networkx as nx

POOL = 'Data/prisma/paper1_cleaned_pool.csv'
DROP = {'na', 'computer science', 'psychology', 'business', 'medicine', 'engineering',
        'political science', 'sociology', 'mathematics', 'economics', 'philosophy',
        'biology', 'physics', 'geography', 'history', 'art', 'chemistry', 'materials science'}

def norm(k):
    k = k.strip().lower()
    k = re.sub(r'\((llms?|llm)\)', '', k).strip()
    k = re.sub(r'\s+', ' ', k)
    aliases = {
        'llm': 'large language model', 'llms': 'large language model',
        'large language models': 'large language model',
        'recommender systems': 'recommender system',
        'recommendation system': 'recommender system',
        'recommendation systems': 'recommender system',
        'recommendation': 'recommender system',
        'recommender': 'recommender system',
        'multi-agent systems': 'multi-agent system',
        'multiagent systems': 'multi-agent system',
        'multi agent system': 'multi-agent system',
        'conversational recommender systems': 'conversational recommender system',
        'graph neural networks': 'graph neural network',
        'agents': 'agent', 'ai agents': 'agent', 'llm agents': 'llm agent',
        'reinforcement learning (rl)': 'reinforcement learning',
        'generative artificial intelligence': 'generative ai',
        'retrieval augmented generation': 'retrieval-augmented generation',
        'rag': 'retrieval-augmented generation',
    }
    return aliases.get(k, k)

def keywords(row):
    d = (row.get('DE') or '').strip()
    if not d:
        return set()
    parts = re.split(r'[;|]', d)
    if len(parts) == 1:
        parts = d.split(',')
    out = {norm(p) for p in parts if p.strip()}
    return {k for k in out if k and k not in DROP and len(k) > 2}

rows = list(csv.DictReader(io.open(POOL, encoding='utf-8', errors='replace')))
docs = [keywords(r) for r in rows]
docs = [d for d in docs if len(d) >= 2]
freq = collections.Counter(k for d in docs for k in d)

MIN = int(sys.argv[1]) if len(sys.argv) > 1 else 8
vocab = {k for k, v in freq.items() if v >= MIN}
co = collections.Counter()
for d in docs:
    ks = sorted(d & vocab)
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            co[(ks[i], ks[j])] += 1

G = nx.Graph()
for k in vocab:
    G.add_node(k, freq=freq[k])
for (a, b), w in co.items():
    if w >= 2:
        G.add_edge(a, b, weight=w)
G.remove_nodes_from([n for n in list(G) if G.degree(n) == 0])

print(f"documents with >=2 keywords : {len(docs)}")
print(f"keywords at freq >= {MIN}      : {len(vocab)}")
print(f"network                      : {G.number_of_nodes()} nodes, {G.number_of_edges()} edges\n")

comms = nx.community.greedy_modularity_communities(G, weight='weight')
print(f"communities detected         : {len(comms)}")
print(f"modularity                   : {nx.community.modularity(G, comms, weight='weight'):.3f}\n")
for i, c in enumerate(sorted(comms, key=len, reverse=True), 1):
    members = sorted(c, key=lambda k: -freq[k])
    print(f"--- community {i}  ({len(c)} keywords) ---")
    print('    ' + ', '.join(f"{k} ({freq[k]})" for k in members[:14]))
    print()
