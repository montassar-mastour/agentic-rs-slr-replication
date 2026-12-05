"""Stage-7 re-test of the Discussion's performance claim (section 5.2).

Why this exists: section 5.2 previously asserted that evidence of gains is
LINEAGE-dependent -- that multi-agent RL systems trained on the recommendation
objective beat properly-trained conventional baselines while prompted
language-model systems do not -- and that "exactly one study" compared an
agentic system against properly-trained conventional recommenders on equal terms.
Re-coded against the full texts and the validated framework codes
(code_framework_v2.py), neither statement holds:

  * twenty-three studies report such a comparison, not one (fifteen until the
    31 Oct 2026 full-text re-check, which added 9, 29, 51, 64, 66, 72, 78, 94);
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
#   session    re-ranking the items of the user's current session
#   simulation simulated environment (no user simulator in dialogue)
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
                                   "against the production keyword search. Added 23 Sep 2026 -- missed "
                                   "by the first pass, which searched for conventional baseline NAMES "
                                   "and so could not find a comparison whose baseline is 'the production "
                                   "system'. Caveats: the incumbent has no model of the user; a new "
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
 # --- supplementary RL search (sensitivity analysis), coded 15 Nov 2026 -------------
 # Single-agent RL recommenders count as CONVENTIONAL comparators: under the
 # eligibility criteria a single learned policy is not agentic (section 2.3).
 103: ("LM-free", "online",     "W", "MaRCA: four-week randomised online A/B at JD.com, +16.67% ad revenue "
                                    "against the production computation-allocation policy (static/DCAF); the "
                                    "recommender is unchanged, so the test isolates the agentic allocation"),
 108: ("LM-free", "unstated",   "M", "MARL serendipity: more serendipitous than NCF, SASRec while accuracy is "
                                    "only 'maintained'; split or candidate protocol not stated"),
 111: ("LM-free", "prediction", "W", "MARCO: beats MF, CMF, EMCDR, PTUP, REMIT on MAE/RMSE in three cold-start "
                                    "scenarios; rating prediction, not ranking; code released"),
 112: ("LM-free", "unstated",   "W", "MOOC DRR: beats DQN and single-agent DRL recommenders on HR, Recall, "
                                    "Precision, NDCG (Coursera); protocol not stated"),
 119: ("LM-free", "unstated",   "W", "per-user DDPG agents beat the single-agent DDPG recommender (+2.9% "
                                    "NDCG@5, MovieLens); the only baseline"),
 125: ("LM-free", "simulation", "W", "crowd-aware itinerary MARL beats RPMTD itinerary recommendation in a "
                                    "simulated city environment; heuristic metrics"),
 126: ("LM",      "unstated",   "W", "VRAgent-R1: item-perception agent improves conventional video recommenders "
                                    "(+6.0% NDCG@10 on MicroLens-100K); candidate protocol not stated"),
 128: ("LM-free", "session",    "W", "MDRR-att: beats Popularity, PMF, SVD++ and deep models, re-ranking the "
                                    "items of each session (ML-100K, ML-1M)"),
 134: ("LM-free", "unstated",   "W", "curriculum MARL beats DKT and a transformer recommender on custom indices; "
                                    "dataset unnamed"),
 139: ("LM-free", "unstated",   "W", "AI-agent music: above conventional CF/content models on Precision@K, "
                                    "Recall@K; data and protocol underspecified"),
 150: ("LM-free", "simulation", "W", "battery-swapping MARL beats single-agent PPO and DDPG and rule-based "
                                    "selection in a simulated delivery fleet"),
 155: ("LM-free", "dialogue",   "W", "DECREC: user simulator; beats SCPR, UNICORN, EAR on success rate and "
                                    "diversity; code released"),
 # --- supplementary search, round 2 (six sources, Dec 2026) ----------------------
 202: ("LM-free", "pool",       "W", "DualPMPR: beats BPR, CKE, PGPR and other KG recommenders on P/R/NDCG/HR@10 "
                                    "over the item pool; some baseline figures copied from their papers -- UNCERTAIN"),
 203: ("LM-free", "simulation", "W", "Path-Mentor: shorter learning paths than prior path recommenders in offline "
                                    "simulation on historical data; knowledge-tracing gains over DKT, DKVMN, GKT"),
 212: ("LM-free", "prediction", "W", "SIoT MADRL: lower RMSE/MAE and higher precision than earlier SIoT service "
                                    "recommenders; error metrics on held-out ratings"),
 214: ("LM-free", "simulation", "W", "DARLR: higher cumulative reward than single-agent offline RL recommenders "
                                    "(DORL, ROLeR, CQL, CRR) against learned world models"),
 216: ("LM",      "sampled-10", "W", "RPP: frozen LLM with personalised prompts beats BPRMF, LightGCN, SASRec on "
                                    "NDCG; candidate list small enough that HR@10 is always 1"),
 223: ("LM-free", "unstated",   "W", "TIARec: beats BPR, APR, CDAE and RL recommenders on HR, Recall, NDCG; "
                                    "whether the ranking list is sampled is not stated"),
 245: ("LM-free", "online",     "W", "Amazon CRO: online A/B on search traffic; the myopic treatment adds "
                                    "multi-million revenue against the production bandit rankers, the long-horizon "
                                    "treatment is flat overall; relative figures only"),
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
 # supplementary RL search
 109: "GEAR: baselines are allocation policies and multi-agent learners; no trained conventional recommender",
 113: "GIMO: all baselines are LLM agents (ChatRec, ReAct, MACRS, ACR-Agent) or prompting/SFT variants",
 116: "RecGPT-V2: Taobao online A/B compares against RecGPT-V1, its own LLM-based predecessor, so it "
      "tests the agentic redesign, not agentic against non-agentic",
 149: "academic advising: compared with human advisors, not with a recommender",
 151: "telecom MARL: baselines named only collectively; the six-month pilot is not a randomised test",
 159: "QMIX tourist: baselines are independent multi-agent learners and historical visit patterns",
 206: "hotel MADDPG: baselines are RL learners (IQL, DDPG, PPO, DQN, MARL variants) and random or greedy heuristics",
 211: "MixRAGRec: all baselines are LLM prompting, fine-tuned LLM recommenders or KG-RAG methods",
}


def tab(label, key):
    c = Counter((key(k), v[2]) for k, v in EVIDENCE.items())
    groups = sorted({g for g, _ in c})
    print(f"\n{label}")
    for g in groups:
        print(f"    {g:34s} W={c[(g, 'W')]:2d}  L={c[(g, 'L')]:2d}  M={c[(g, 'M')]:2d}")


PROTOCOL_ROWS = [
    ("sampled", "Sampled candidates (10, 20 or 100)"),
    ("dialogue", "Conversational benchmark or simulator"),
    ("simulation", "Simulated environment"),
    ("session", "Re-ranking within the session"),
    ("replay", "Logged-data replay"),
    ("pool", "Whole candidate pool"),
    ("prediction", "Prediction task, not ranking"),
    ("unstated", "Protocol not stated"),
]


def write_table():
    """tables/tab_protocol_outcomes.tex, generated (was hand-made until 15 Nov 2026)."""
    import re
    keys = {int(n): k for n, k in re.findall(r"^% record (\d+) \[[PS]\][^\n]*\n(?:%[^\n]*\n)*@\w+\{([^,]+),",
                                             (ROOT / "refs.bib").read_text(encoding="utf-8"), re.M)}
    keys[125] += ",albayouk2026travel"   # record 204 is the journal report of study 125
    cite = lambda ks: r"\cite{" + ",".join(keys[k] for k in sorted(ks)) + "}" if ks else "---"
    proto = lambda k: EVIDENCE[k][1].split("-")[0]
    lines = ["% GENERATED by scripts/extraction/code_performance_evidence.py -- do not edit by hand.",
             r"\begin{table}[htbp]", r"\centering",
             rf"\caption{{Reported outcomes by evaluation protocol ($n = {len(EVIDENCE)}$).}}",
             r"\label{tab:protocol_outcomes}", r"\renewcommand{\arraystretch}{1.2}", r"\footnotesize",
             r"\begin{tabular}{L{4.2cm} L{6.6cm} L{3.4cm}}", r"\hline",
             r"\textbf{Protocol} & \textbf{Agentic system better} & \textbf{Worse or mixed} \\", r"\hline"]
    for key, label in PROTOCOL_ROWS:
        ks = [k for k in EVIDENCE if proto(k) == key]
        if not ks:
            continue
        w = [k for k in ks if EVIDENCE[k][2] == "W"]
        o = [k for k in ks if EVIDENCE[k][2] != "W"]
        lines.append(f"{label} & {cite(w)} & {cite(o)} \\\\")
    ks = [k for k in EVIDENCE if proto(k) == "online"]
    lines += [r"\hline", f"Randomised online test & {cite([k for k in ks if EVIDENCE[k][2] == 'W'])} & "
              f"{cite([k for k in ks if EVIDENCE[k][2] != 'W'])} \\\\", r"\hline", r"\end{tabular}\\[2pt]",
              r"\parbox{\linewidth}{\footnotesize Comparisons against at least one trained conventional recommender "
              r"or a production system; single-agent reinforcement-learning recommenders count as conventional. "
              r"Outcomes are as reported by each study, not an effect-size synthesis. "
              r"Mixed outcomes are listed with the losses.}",
              r"\end{table}"]
    (ROOT / "tables/tab_protocol_outcomes.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote tables/tab_protocol_outcomes.tex")


def main():
    write_table()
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
