"""Direct test of the review's screening premise: do the research traditions
that share the word 'agent' actually co-occur in the field's own vocabulary?

Reports observed vs expected co-occurrence for tradition anchor terms.
Counts only -- no figures.
"""
import csv, io, re, collections
POOL='Data/prisma/paper1_cleaned_pool.csv'

def toks(r):
    t=' '.join([(r.get('TI') or ''),(r.get('DE') or ''),(r.get('AB') or '')]).lower()
    return t

ANCHORS={
 'language-model':      r'\b(large language model|llm|gpt|chatgpt|prompt|transformer backbone|foundation model)\b',
 'reinforcement-learn': r'\b(reinforcement learning|markov decision process|mdp|q-learning|policy gradient|actor.critic|reward function)\b',
 'multi-agent/MAS':     r'\b(multi.agent|marl|agent.based model|swarm|coordination game)\b',
 'recommendation-task': r'\b(recommender system|recommendation system|user.item|collaborative filtering|top.k recommendation)\b',
}
rows=list(csv.DictReader(io.open(POOL,encoding='utf-8',errors='replace')))
N=len(rows)
hits={k:set() for k in ANCHORS}
for i,r in enumerate(rows):
    t=toks(r)
    for k,pat in ANCHORS.items():
        if re.search(pat,t): hits[k].add(i)
print(f"pool = {N} records\n")
for k,v in hits.items(): print(f"  {k:22} {len(v):5}  ({100*len(v)/N:4.1f}%)")
print("\nPairwise co-occurrence  (observed / expected under independence = lift)\n")
ks=list(ANCHORS)
print(f"  {'':22}"+''.join(f"{k[:12]:>14}" for k in ks))
for a in ks:
    line=f"  {a:22}"
    for b in ks:
        if a==b: line+=f"{'--':>14}"; continue
        obs=len(hits[a]&hits[b]); exp=len(hits[a])*len(hits[b])/N
        line+=f"{obs:>6}/{exp:5.0f}"
    print(line)
print()
for a in ks:
    for b in ks:
        if a>=b: continue
        obs=len(hits[a]&hits[b]); exp=len(hits[a])*len(hits[b])/N
        print(f"  {a:22} x {b:22} obs {obs:5}  exp {exp:6.1f}  lift {obs/exp if exp else 0:5.2f}")
print("\n--- the review's screening question, restricted to the recommendation task ---")
rec=hits['recommendation-task']
lm=hits['language-model']&rec; rl=hits['reinforcement-learn']&rec; mas=hits['multi-agent/MAS']&rec
print(f"  records on the recommendation task            : {len(rec)}")
print(f"    ... mentioning a language model             : {len(lm)}  ({100*len(lm)/len(rec):.1f}%)")
print(f"    ... mentioning reinforcement learning       : {len(rl)}  ({100*len(rl)/len(rec):.1f}%)")
print(f"    ... mentioning multi-agent / MAS            : {len(mas)} ({100*len(mas)/len(rec):.1f}%)")
print(f"    ... language model AND reinforcement learning: {len(lm&rl)}  ({100*len(lm&rl)/len(rec):.1f}%)")
print(f"    ... RL but NOT a language model             : {len(rl-lm)}")
print(f"    ... multi-agent but NOT a language model    : {len(mas-lm)}")
print("\n--- and the converse: agentic vocabulary OFF the recommendation task ---")
off=set(range(N))-rec
print(f"  records NOT on the recommendation task        : {len(off)}")
print(f"    ... mentioning multi-agent / MAS            : {len(hits['multi-agent/MAS']&off)}")
print(f"    ... mentioning a language model             : {len(hits['language-model']&off)}")
