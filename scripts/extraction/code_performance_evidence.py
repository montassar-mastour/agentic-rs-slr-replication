"""Code the performance evidence reported in section 5.2.

Records every study that compares its agentic system against a conventional
recommender, with the evaluation protocol and the reported outcome. Results:

  * twenty-three studies report such a comparison;
  * wins and losses are separated neither by model substrate nor by the
    optimisation dimension;
  * what the positive evidence shares is its PROTOCOL: most offline comparisons
    rank one held-out item among 10 or 100 randomly sampled candidates, which
    Krichene & Rendle (KDD 2020) show does not preserve relative orderings
    between recommenders; and the only comparisons against production baselines
    on a recommendation outcome are THREE randomised online tests, spanning both
    lineages (TTR's A/B reports only a proxy; JD.com's compares two agentic
    configurations of the same system; neither is counted).

UNIT: one row per study that compares its agentic system against at least one
conventional recommender (sequential, CF, graph, an earlier trained
conversational recommender, or a production model).
Outcome is as REPORTED by the study, read from its results tables and the
extraction note; this is a count of reported outcomes, not an effect-size
synthesis, and it is labelled as such wherever it is used.

Excluded from the count, with reasons recorded below:
  93  conventional baselines are AgentRecBench's chance-level constants
  47  conventional models discussed but never used as baselines
  79  tools ARE conventional models; no standalone baseline reported

Run:  python3 scripts/extraction/code_performance_evidence.py
"""
import importlib.util
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "fw", ROOT / "scripts/extraction/code_framework_v2.py")
fw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fw)

# protocol:
#   sampled-N  one held-out positive ranked against N-1 random negatives
#   online     randomised online test against a production system, reporting a
#              RECOMMENDATION outcome (orders, revenue, CTR). An online test that
#              reports only a proxy (e.g. intent-recognition accuracy) does not count.
#   replay     logged data replayed in time order
#   dialogue   conversational benchmark or user simulator
#   prediction task other than ranking (e.g. predicting negative feedback)
#   pool       ranked against the full item pool (or close to it)
#   unstated   protocol not recoverable from the full text
# outcome: W = agentic system reported better than the best trained
#          conventional baseline on most metrics; L = reported worse;
#          M = mixed, the two sides split the reported task results evenly
EVIDENCE = {
 56: ("LM-free", "sampled-100", "W", "MARL4CDSR: beats 13 baselines incl. SASRec, BERT4Rec, "
                                   "GRU4Rec on all six metrics; 1 + 99 random negatives"),
 84: ("LM-free", "online",      "W", "POMEE: randomised online trial, 3 cities, +11.74% finished "
                                   "orders against the incumbent production policy"),
 11: ("LM-free", "replay",      "W", "beats LR, Wide&Deep, FM -- but learns on the test stream while "
                                   "the baselines do not: structurally advantaged"),
 73: ("LM",      "sampled-10",  "L", "AgentCF: SASRec trained on full data beats it on all four "
                                   "datasets; BPR does not on every metric"),
 16: ("LM",      "sampled-10",  "W", "RecNet: AgentCF's protocol, same group; SASRec-full wins 1 of 9 "
                                   "metrics (CDs N@1). 100 users per dataset"),
 13: ("LM",      "sampled-10",  "W", "MemRec: beats LightGCN, SASRec in a 10-item re-ranking harness"),
 87: ("LM",      "sampled-10",  "W", "'consistently outperforms both categories' incl. BPR, LightGCN, "
                                   "SASRec; 1 + 9 random negatives"),
  5: ("LM",      "sampled-100", "W", "LLMGreenRec: beats FPMC, NARM, STAMP, GCE-GNN; 100 random "
                                   "candidates filtered to 20"),
 24: ("LM",      "dialogue",    "W", "TTR: offline win over SASRec on TG-ReDial, but SASRec cannot read "
                                   "the dialogue -- the mismatch s5 uses to dismiss conventional FAILURES. "
                                   "Its online A/B is NOT counted as online evidence: it holds the "
                                   "recommending agents fixed and reports only +12.3% intent-recognition "
                                   "accuracy, a proxy, with no CTR, conversion or GMV"),
 86: ("LM",      "online",      "W", "EvoRec: online A/B, +1.85% revenue, +1.02% CTR against the "
                                   "production model it optimises"),
 90: ("LM",      "pool",        "W", "RRCM: 'significantly outperforms traditional baselines' incl. "
                                   "SASRec; embedding match over the candidate pool -- UNCERTAIN"),
 37: ("LM",      "unstated",    "W", "MASRank: above SASRec on reported datasets; no variance, no "
                                   "significance, protocol not stated"),
 89: ("LM",      "unstated",    "W", "MATRAG: beats BPR, LightGCN, SASRec, TALLRec, p < 0.05; "
                                   "protocol not stated"),
 42: ("LM",      "dialogue",    "L", "ChatCRS: the fully fine-tuned UniMIND beats it on the "
                                   "recommendation task"),
 18: ("LM",      "online",      "W", "ScienceDB AI: online A/B on a national data platform, >200% CTR "
                                   "against the production keyword search. Caveats: the incumbent has no model of the user; a new "
                                   "interface replaces an old one, so novelty is uncontrolled; relative "
                                   "figures only, no duration or interval"),
 51: ("LM",      "sampled-20",  "M", "AgentRecBench: MF, LightGCN are constants on two tasks but TRAINED "
                                   "on evolving-interest (Table 4): agents lead on 3 of 6 cells, "
                                   "trained models on Amazon short-term and both Yelp cells"),
 78: ("LM",      "unstated",    "W", "MMAgentRec: accuracy 0.9526 against LightGCN 0.9210, DualGNN "
                                   "0.9285; ranking protocol not stated"),
 94: ("LM",      "unstated",    "W", "HGLMRec: beats sequential MBHT, PBAT; no candidate or split "
                                   "protocol stated"),
 64: ("LM",      "dialogue",    "W", "MACF: user simulator; beats ItemCF, UserCF (query-adapted CF; no "
                                   "training details stated), 0.5238 vs 0.3804 H@10 on Clothing"),
 66: ("LM",      "prediction",  "W", "ENF: negative-feedback prediction, SASRec 0.448 accuracy on "
                                   "fast-skip; a prediction task, not ranking"),
 72: ("LM",      "dialogue",    "W", "MACRS: user simulator; KBRD, BARCOR at 0.00, 0.03 success rate "
                                   "in free-form dialogue they were not designed for"),
 29: ("LM",      "dialogue",    "W", "PFMAR: user simulator; beats CRM, EAR and other trained CRS"),
  9: ("LM-free", "dialogue",    "W", "Deng et al.: user simulator; beats CRM, EAR, SCPR and others"),
}
EXCLUDED = {
 93: "conventional baselines are AgentRecBench's chance-level constants (see shang2025agentrecbench)",
 47: "conventional models discussed in s2 of the paper, never used as baselines",
 79: "tools are themselves trained conventional models; no standalone baseline reported",
 88: "SASRec generates the 20-item candidate set but is not a baseline; all baselines are agentic",
 43: "JD.com 7-day online A/B (GMV +1.7%): the comparator is the system's own two-agent predecessor, "
     "so it tests decomposition, not agentic against non-agentic",
 54: "Walmart pilot A/B: outcomes are conversation rounds and latency, comparators are agentic or RAG",
 57: "Roblox: internal testing only, no production A/B, no user-behaviour outcome",
}


def tab(label, key):
    c = Counter((key(k), v[2]) for k, v in EVIDENCE.items())
    groups = sorted({g for g, _ in c})
    print(f"\n{label}")
    for g in groups:
        print(f"    {g:34s} W={c[(g, 'W')]:2d}  L={c[(g, 'L')]:2d}  M={c[(g, 'M')]:2d}")


def main():
    n = len(EVIDENCE)
    w = sum(1 for v in EVIDENCE.values() if v[2] == "W")
    m = sum(1 for v in EVIDENCE.values() if v[2] == "M")
    print(f"studies comparing against conventional recommenders: {n}  "
          f"(reported wins {w}, losses {n - w - m}, mixed {m})")
    print(f"excluded: {len(EXCLUDED)}  -> {sorted(EXCLUDED)}")

    tab("by substrate", lambda k: EVIDENCE[k][0])
    tab("by optimisation target (validated framework code)",
        lambda k: fw.OPTIMISATION[k][0])
    tab("by protocol", lambda k: EVIDENCE[k][1].split("-")[0])

    offline_stated = [k for k, v in EVIDENCE.items()
                      if v[1] not in ("online", "unstated")]
    sampled = [k for k in offline_stated if EVIDENCE[k][1].startswith("sampled")]
    print(f"\noffline comparisons with a stated protocol: {len(offline_stated)}; "
          f"of which sampled-candidate: {len(sampled)} {sorted(sampled)}")
    online = sorted(k for k, v in EVIDENCE.items() if v[1] == "online")
    print(f"online tests against production: {online}  "
          f"substrates: {[EVIDENCE[k][0] for k in online]}")


if __name__ == "__main__":
    main()
