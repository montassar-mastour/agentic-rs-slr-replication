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
 150: ("LM-free", "simulation", "W", "battery-swapping MARL beats single-agent PPO and DDPG and rule-based "
                                    "selection in a simulated delivery fleet"),
 # included at the second-coder adjudication (6 Dec 2026)
 68: ("LM-free", "simulation", "W", "EV charging MADDPG beats single-agent DQN and DDPG, random and popularity "
                                   "recommendation on waiting time, cost and failure rate"),
 74: ("LM-free", "simulation", "W", "RLCharge beats centralised DQN, greedy and multi-agent baselines on waiting time, "
                                   "price and failure rate in two cities, with ablations"),
 164: ("LM-free", "prediction", "W", "D2P-D2QN: accuracy, F1, AUC above DQN, DDQN, A3C, SASRec and BERT4Rec on a "
                                    "2,000-record dataset; classification, not ranking"),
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
 # update search (December 2026)
 302: ("LM",      "sampled-20", "W", "AgentCom: lifts SASRec, social and agentic backbones; 20 candidates are SASRec's top 19 plus the "
                                   "ground truth, Hit@1"),
 303: ("LM",      "sampled-10", "L", "CoVeMem: recovers most of the Hit@1 gap between a vanilla LLM and the strongest conventional "
                                   "recommender without closing it; 1 + 9 random negatives"),
 306: ("LM",      "sampled-10", "W", "AtomRec: beats traditional, LM-based and agentic baselines on four datasets; candidate size 10"),
 320: ("LM",      "sampled-20", "W", "AgenticRec: beats sequential recommenders and LLM recommenders; 1 + 19 random negatives"),
 323: ("LM",      "sampled-20", "W", "STARec: beats RecBole recommenders and LLM agents; 1 + 19 random negatives"),
 325: ("LM",      "pool",       "W", "MADRec: re-ranks SASRec's top 30 retrieved from the full catalogue; beats sequential and "
                                   "multi-agent LLM baselines on Recall@10 and NDCG@10"),
 326: ("LM",      "pool",       "W", "Agent-R: plans over five retrieval routes; beats the specialised recommenders and fusion methods "
                                   "on Recall and NDCG@50"),
 337: ("LM-free", "dialogue",   "W", "ACRS-MOOC: best on all metrics against SCPR and greedy/entropy policies in a simulated "
                                   "conversational setting"),
 339: ("LM",      "pool",       "W", "PRTA: full-ranking evaluation; beats its own RecBole tools and LLM recommenders"),
 340: ("LM",      "sampled-100", "W", "Hybrid-GraphRAG: beats SASRec, LLMRank and AgentCF; 1 + 99 random negatives, 100-user subsets"),
 343: ("LM",      "unstated",   "M", "LLM-agent hybrid: higher NDCG@100 but lower Recall@k than a simple bandit baseline"),
 345: ("LM",      "unstated",   "W", "Debate4Rec: best on most metrics against DLCM, PRM, MMR, FastDPP and LLM re-rankers when "
                                   "selecting among a generator's candidate lists"),
 346: ("LM-free", "sampled-2000", "W", "QMIX live commerce: beats deep and RL recommenders; 1 positive + 2,000 random negatives"),
 347: ("LM",      "pool",       "W", "HyperAgent4POI: beats 15 baselines incl. hypergraph recommenders; full catalogue, five seeds, "
                                   "Holm-corrected significance"),
 349: ("LM",      "unstated",   "W", "EduAgent-RL: NDCG@10 above CF and single-agent RL baselines on OULAD (pilot)"),
 355: ("LM",      "unstated",   "W", "ICG-AGLS: above educational recommendation baselines on Recall@10"),
 312: ("LM",      "online",     "W", "Shape Your Feed: randomised online test on live production traffic over several months; "
                                   "feed relevance and engagement improve against the production feed"),
 314: ("LM",      "online",     "W", "MARS: two-week A/B tests in five Taobao scenarios; positive point estimates on each "
                                   "scenario's key metrics against the production pipeline"),
 329: ("LM-free", "online",     "W", "STEPS: online A/B against the production push system; +0.28% user active days, "
                                   "-1.9% push-permission disablement"),
 322: ("LM",      "online",     "W", "AgenticRecTune: online A/B, engagement +0.21 to +0.75% and diversity +3.43% against the "
                                   "production configuration it tunes"),
 333: ("LM",      "online",     "W", "CORAL: A/B experiments on two social platforms; +0.16% sessions and +0.15% watch time against "
                                   "the production allocation on one, efficiency savings at equal engagement on the other"),
 334: ("LM",      "online",     "W", "RecHarness: 7-day online A/B in short-video advertising, +0.53% revenue against the "
                                   "production model"),
 338: ("LM",      "online",     "W", "SR-Agent: one-month online A/B at Kuaishou e-commerce, +0.71% orders against the "
                                   "production post-ranking strategy"),
 357: ("LM",      "online",     "W", "TGR-EvoDAG: 14-day A/B on 5% of Tencent traffic, significant +0.40% CTR with the evolved "
                                   "generative recommender added as a retrieval channel"),
 # core re-run on Scopus, Web of Science and IEEE Xplore (December 2026)
 389: ("LM",      "pool",       "W", "AgentDR: full-ranking evaluation; above LightGCN, SASRec, SimpleX and LLM-agent recommenders "
                                   "on most metrics, about twice its underlying tools on average"),
 392: ("LM",      "unstated",   "W", "MARS food: re-ranks vendors from collaborative retrieval; HR@3 +4.4% over SNPR and NDCG@3 +7.3% "
                                   "over DPVP, the strongest non-LLM baselines"),
 403: ("LM",      "sampled-20", "W", "AFL: LLaRA protocol, 1 + 19 random negatives, HitRatio@1; with its base model as a tool it "
                                   "matches or beats SASRec, GRU4Rec and Caser in most settings"),
 367: ("LM",      "session",    "W", "Personal profile agents: ranks MIND impression lists and Goodreads items; above NRMS, MINER and "
                                   "GLIMPSE after two to eight refinement iterations"),
 374: ("LM",      "unstated",   "W", "MARS service: Recall@5 63.3% against 43.4% for ServeNet, the best traditional method, and "
                                   "58.3% for native RAG"),
 378: ("LM",      "simulation", "W", "BiLPR: learning-path effectiveness in a knowledge-tracing simulator; significantly above "
                                   "RLTutor, KnowLP, CSEAL, GEHRL and bandit methods"),
 379: ("LM",      "unstated",   "W", "CG-MAR: best HR, MRR and NDCG@10 against eleven conventional, LLM and multi-agent baselines "
                                   "on four Amazon datasets"),
 383: ("LM",      "dialogue",   "W", "EyeCRS: conversational benchmarks; significantly above KBRD, KGSF, UniCRS, UCCR and MemoCRS"),
 384: ("LM",      "unstated",   "W", "SmartEstateGPT: above a collaborative-filtering recommender and a rule-based chatbot on its "
                                   "own query set"),
 387: ("LM",      "pool",       "W", "PAE-MA: re-ranks the top 20 of its own filtering of the POI catalogue; Acc@10 0.855 against "
                                   "0.614 for GETNext on NYC"),
 393: ("LM",      "sampled-20", "W", "MMC-Rec: 1 + 19 sampled negatives, 199 users per dataset; HIT@1 gains of 5.8-15.3% over "
                                   "traditional and LLM baselines"),
 397: ("LM",      "unstated",   "W", "MOOC course MAS: above BiLSTM, LightGCN, SMGCN and SMRGAT on accuracy, recall and F1"),
 398: ("LM-free", "unstated",   "W", "FBMAR: above deep-learning and transformer recommenders; NDCG@10 0.935"),
 402: ("LM",      "session",    "W", "SRec: MIND impression ranking; the news recommender fed by the agents' social review has the "
                                   "highest AUC against NPA, NRMS, LSTUR and eight other news recommenders"),
 412: ("LM-free", "dialogue",   "W", "Bundle MCR: simulated conversations; Bunt-Learn above individual-item MCR models adapted to "
                                   "bundles and classic bundle recommenders"),
 420: ("LM",      "unstated",   "W", "ReasonRec: HR@5 and NDCG@5 above classical sequential, multimodal and generative "
                                   "recommenders (VBPR, P5, VIP5) on all datasets"),
 388: ("LM",      "unstated",   "W", "ZOOM: value features from the agents lift MoRec and EasyRec on HR and NDCG in most settings"),
 369: ("LM",      "unstated",   "W", "Emotion-aware music MAS: reported above Spotify and Last.fm on accuracy, ranking and "
                                   "Hit Ratio@K; the comparison protocol is not described"),
 381: ("LM",      "online",     "W", "MoMoREC: 14-day online A/B on the Taobao 88VIP best-seller list against the online model; "
                                   "GMV +6.3%, conversion +1%, user CTR -1.3%"),
 # core pool rebuilt from the December exports
 422: ("LM",      "online",     "W", "RecEvolve: production A/B of the agent-evolved retriever against the production model; "
                                   "user satisfaction +3.77%, unique content +7.44%"),
 424: ("LM",      "online",     "W", "Spotify conversational agent: two-week A/B on about 15 million users against the prior "
                                   "session-refinement experience; listening +14%, weekly active users +5%, skip rate -5%"),
 425: ("LM",      "online",     "W", "YouTube self-evolving system: online A/B of agent-discovered changes against the production "
                                   "models; significant gains on YouTube- and surface-level metrics, up to +1.10%"),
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
 168: "EV charging MADDPG: baselines are heuristic optimisers (PSO, WOA, SSA, ALO) and a load-balancing rule; no recommender",
 215: "every reported result uses the single-user PPO; the multi-agent extension is evaluated only for training convergence",
 113: "GIMO: all baselines are LLM agents (ChatRec, ReAct, MACRS, ACR-Agent) or prompting/SFT variants",
 116: "RecGPT-V2: Taobao online A/B compares against RecGPT-V1, its own LLM-based predecessor, so it "
      "tests the agentic redesign, not agentic against non-agentic",
 149: "academic advising: compared with human advisors, not with a recommender",
 151: "telecom MARL: baselines named only collectively; the six-month pilot is not a randomised test",
 159: "QMIX tourist: baselines are independent multi-agent learners and historical visit patterns",
 206: "hotel MADDPG: baselines are RL learners (IQL, DDPG, PPO, DQN, MARL variants) and random or greedy heuristics",
 211: "MixRAGRec: all baselines are LLM prompting, fine-tuned LLM recommenders or KG-RAG methods",
 # update search (December 2026)
 310: "five-agent framework: a ranking comparison against popularity and SASRec is described but its results are not reported",
 324: "OEAR: baselines are agentic recommenders and user simulators",
 304: "ANTIDOTE: baselines are a vanilla LLM and agentic recommenders",
 307: "MMEACR: baselines are LLM-based and agent-based recommenders",
 315: "HARP: baselines are memory-augmented agentic recommenders",
 351: "AutoResearch: offline comparison of agent-optimised against hand-tuned production models; no randomised online test",
 # core re-run (December 2026)
 419: "STAR: AgentRecBench, whose conventional baselines (MF, LightGCN) sit at chance-level constants (see record 93)",
 404: "VOZ: the reported win over MINER is Prompt4NR's, a separately trained recommender the agent routes to",
 407: "RefineX: explanation-generation task; it refines the outputs of the explainable recommenders it is compared with",
 391: "HealthAgent: baselines are keyword and TF-IDF retrieval, not trained recommenders",
 411: "literature search MAS: baselines are literature search engines (PaperQA, Semantic Scholar, Google Scholar)",
 390: "Agent0: offline comparison of a CTR model with and without agent-generated features; no randomised online test",
 386: "VIMOS: collaborative filtering compared functionally; no results reported",
}

# Records 139, 396 (EVIDENCE) and 400 (EXCLUDED) left the corpus under the revised
# agency rule of the V3 revision (Data/rule_patch_dec2026/changed_decisions.csv).


def _load_rule_patch():
    """Studies included through the corrected keyword rule and the reinforcement-learning
    update search (V3 revision, n = 432..), coded at full text under the same unit and
    rules: Data/rule_patch_dec2026/performance_evidence.csv (status evidence or excluded)."""
    import csv
    p = ROOT / "Data/rule_patch_dec2026/performance_evidence.csv"
    num = {r["id"]: int(r["n"]) for r in csv.DictReader(
        (ROOT / "Data/update_dec2026/update_numbering.csv").open(encoding="utf-8"))}
    for r in csv.DictReader(p.open(encoding="utf-8")):
        n = num[r["id"]]
        if r["status"] == "evidence":
            EVIDENCE[n] = (r["substrate"], r["protocol"], r["outcome"], r["note"])
        else:
            EXCLUDED[n] = r["note"]


_load_rule_patch()


def tab(label, key):
    c = Counter((key(k), v[2]) for k, v in EVIDENCE.items())
    groups = sorted({g for g, _ in c})
    print(f"\n{label}")
    for g in groups:
        print(f"    {g:34s} W={c[(g, 'W')]:2d}  L={c[(g, 'L')]:2d}  M={c[(g, 'M')]:2d}")


PROTOCOL_ROWS = [
    ("sampled", "Sampled candidates (10 to 2,000)"),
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
    keys[26] += ",gu2025agent4sr"   # record 462 is the arXiv preprint of study 26
    cite = lambda ks: r"\cite{" + ",".join(keys[k] for k in sorted(ks)) + "}" if ks else "---"
    proto = lambda k: EVIDENCE[k][1].split("-")[0]
    lines = ["% GENERATED by scripts/extraction/code_performance_evidence.py -- do not edit by hand.",
             r"\begin{table}[htbp]", r"\centering",
             r"\caption{Reported outcomes by evaluation protocol.}",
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
              f"{cite([k for k in ks if EVIDENCE[k][2] != 'W'])} \\\\", r"\hline", r"\end{tabular}\par\vspace{2pt}",
              rf"\parbox{{\linewidth}}{{\footnotesize $n = {len(EVIDENCE)}$ studies compared with at least one trained conventional "
              r"recommender or a production system, single-agent reinforcement-learning recommenders counting as conventional. "
              r"Outcomes are as reported by each study, not an effect-size synthesis; mixed outcomes are listed with the losses.}",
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
