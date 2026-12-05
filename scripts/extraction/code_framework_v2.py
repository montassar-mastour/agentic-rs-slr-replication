"""Stage-7 provisional codings for the two NEW framework dimensions.

Why this exists: the revised framework (obsidian/dashboards/Taxonomy_Codebook.md)
replaces the `learning` axis with `optimisation` and adds `agentic span`. Neither
is present in Data/synthesis/_taxonomy_coded.csv, so the codings lived nowhere in
the artefact and could not be recomputed or contested.

STATUS: FULL-TEXT VALIDATED, 22 Sep 2026. Every code below was re-derived from
Data/fulltext/NNN.txt by extracting each paper's OWN optimisation statements --
sentences matching the optimisation vocabulary AND a first-person/self-referential
marker AND no citation marker, with the references section cut. That filter exists
because lexical matching over the whole text cannot separate what a paper does from
what it discusses; the first pass without it returned related-work sentences for
paper 5 and would have mis-coded it.

All 55 validated at full text. Optimisation: three codes changed (24, 46, 92).
Paper 88 was validated last (23 Sep 2026), from a pdftotext extract: optimisation
confirmed; SPAN CHANGED ACRD -> ARD, because its 20-item candidate set is produced
by a tuned SASRec (ground truth + top-19 predictions), not by the agents.

Persistence: `--write` adds the framework as columns of _taxonomy_coded.csv --
coord, optimisation, opt_mechanism, span_stages, span_n -- so the data file, not
this script, is what the manuscript's Table 2 is checked against
(reconcile_taxonomy_categories.py). Scope decisions are NOT applied here; they
live on the notes (`scope_decision` in frontmatter) and reach the data through
the `classified` flag that reconcile_taxonomy_categories.py sets.

Run:  python3 scripts/extraction/code_framework_v2.py            # report
      python3 scripts/extraction/code_framework_v2.py --write    # persist
"""
import csv
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODED = ROOT / "Data/synthesis/_taxonomy_coded.csv"

# ---------------------------------------------------------------- D4
# obj  -- what the AGENTIC COMPONENT is optimised against:
#         rec | proxy | none          <- THE DIMENSION (reviewer decision, 22 Sep 2026)
# mech -- how:  param | nonpar | infer | none
#         Recorded as an ATTRIBUTE only. The parametric/non-parametric split was
#         considered as a fourth and fifth characteristic and REJECTED: it would
#         have raised V(dimension x substrate) from 0.377 to 0.560, because all
#         six non-parametric systems are language-model systems. Consequence
#         accepted deliberately: papers 56 and 73 now code identically, so the
#         prompted-vs-trained lineage claim can no longer be expressed by the
#         taxonomy and leaves s1 and s4.5.
#
# THE LOAD-BEARING CODING RULE: the unit of assessment is the agentic component,
# not the system. A system whose conventional backbone is trained on the
# recommendation objective while its agents are prompted codes as `none`.
# Papers 3, 78 and 94 are the worked examples.
OPTIMISATION = {
 2:  ("none","none","prompted CrewAI chain"),
 3:  ("none","none","GBM/RF trained on plan suitability; the agentic reasoning layer is not"),
 4:  ("none","none","one-shot prompting throughout; explicit 'no training'"),
 5:  ("rec","nonpar","prompt-optimisation loop; Evaluate ranks, UCB over prompt candidates"),
 6:  ("none","none","benchmark of workflow patterns"),
 8:  ("none","none","CHANGED from proxy: the learning module accrues a UI knowledge base; "
                    "knowledge accumulation, not optimisation against an objective"),
 9:  ("rec","param","MARL over conversational policy, five reward types"),
 11: ("rec","param","per-item RL, experience replay"),
 13: ("none","none","explicit no-gradient; memory graph propagates but targets no reward"),
 14: ("none","none","benchmark; zero-LLM-call typed rewards"),
 16: ("rec","nonpar","backward optimisation pipeline refines propagation from feedback"),
 17: ("rec","param","hierarchical RL objective; four reward models trained"),
 18: ("none","none","prompted; structured memory compression"),
 19: ("proxy","infer","Shannon-entropy question selection: information gain at inference"),
 22: ("rec","param","SBERT fine-tuned + RLHF on its own matching objective. SCOPE: fails the "
                    "task condition (item 0, preference 0, personalize 0) -- exclusion proposed"),
 24: ("rec","param","CHANGED from proxy at full text: not only the intent LLMs. The "
                    "Preference-Aligned Recommendation Agent is 'a preference-aligned LLM "
                    "trained on product profiles and user intent profiles' with a contrastive "
                    "loss over positive products -- trained on the recommendation objective"),
 26: ("none","none","adversary, prompted"),
 28: ("none","none","BERT cosine matching, no training"),
 29: ("none","none","critic feedback is within-episode only"),
 31: ("rec","infer","evolutionary populations optimise the constrained objective at inference"),
 32: ("proxy","param","specialists fine-tuned on document sensitivity labels"),
 33: ("none","none","list fixed before the explanation phase; agents explain only"),
 34: ("proxy","nonpar","Observer/Prompt Optimizer target SIMULATION FIDELITY vs real logs"),
 36: ("none","none","adversary, prompted"),
 37: ("rec","param","coordination weights learned via MLP; the agents are zero-shot"),
 41: ("none","none","simulator, prompted profile updates"),
 42: ("none","none","in-context learning, explicit no training"),
 43: ("proxy","param","13B chat LLM fine-tuned multi-task: elicitation, query gen, chit-chat"),
 46: ("rec","nonpar","CHANGED from proxy at full text: 'adaptive learning from execution "
                      "history' forms 'a feedback loop in which each pipeline execution "
                      "generates new evidence that improves future recommendations'. Execution "
                      "success IS the quality signal for the recommendation here. "
                      "SCOPE NOTE: recommends ML microservices, not items to users -- same "
                      "class as records excluded on the task condition; not re-opened here"),
 47: ("none","none","CHANGED from rec: memories evolve by similarity-linking and recurrence "
                    "reinforcement; no reward signal, explicit 'we do not fine-tune'"),
 51: ("none","none","benchmark"),
 52: ("rec","nonpar","Thought Pattern Distillation harvests successes and corrected failures"),
 53: ("none","none","simulator, prompted"),
 54: ("none","none","prompted routing and decomposition; A/B tested but not trained"),
 56: ("rec","param","value-decomposition MARL, shared reward from the target-domain backbone"),
 57: ("none","none","six prompted agents"),
 64: ("none","none","prompted multi-round discussion"),
 66: ("proxy","param","SFT + S-GRPO on attitude judgement, not on ranking"),
 67: ("none","none","MACRec, prompted"),
 69: ("proxy","param","RE-INCLUDED at full text: MARL-JCR reward minimises download latency; "
                     "constraint 9e guarantees quality of recommendation. IEEE TMC, non-LM"),
 70: ("none","none","HCI persona prototype"),
 71: ("none","none","prompted manager/analyst/reflector"),
 72: ("rec","nonpar","user-feedback-aware reflection at info AND strategy level"),
 73: ("rec","nonpar","collaborative memory-based optimisation, explicitly without gradient"),
 77: ("none","none","three prompted dataset agents"),
 78: ("none","none","MGCN/ResNet trained; 'multi-agent' is multi-persona prompting in one model"),
 79: ("proxy","param","smaller model distilled for TOOL LEARNING"),
 84: ("proxy","param","GAIL/TRPO targets environment fidelity for offline RL"),
 86: ("rec","nonpar","Research/Code agents evaluated on rec metrics; Skill library distils"),
 87: ("none","none","POMDP belief state but prompted policies"),
 88: ("rec","param","VALIDATED at full text 23 Sep 2026 (Data/fulltext/088.txt, extracted with "
                     "pdftotext): RL with an interaction reward giving the recommender agent its "
                     "own task-level signal; self-distilled credit assignment internalises "
                     "trajectories into parameters"),
 89: ("proxy","param","transparency scorer fine-tuned on 5000 annotated pairs"),
 90: ("rec","param","RL fine-tuning shifts retrieval frequency"),
 92: ("rec","infer","CHANGED from none at full text: LLM parameters are frozen, but Stage 2 "
                     "'conducts exposure-aware re-ranking through tri-party utility "
                     "optimization' over a defined user/item/platform utility. Target-only "
                     "coding scores the target, not the mechanism; consistent with paper 31"),
 93: ("rec","param","planner trained offline from expert CoT traces plus policy learning"),
 94: ("none","none","HGNN trained; the Mixture-of-Agents layer is prompted"),
 # supplementary RL search (sensitivity analysis, Nov 2026)
 103: ("rec","param","MARL (CTDE, AWRQ-Mixer) trained on business revenue under a computation budget; revenue treated as the ad recommender's objective"),
 108: ("rec","param","two PPO agents rewarded on CTR, long-term satisfaction and serendipity"),
 109: ("rec","param","counterfactual MARL on a global utility of retention, diversity and engagement"),
 111: ("rec","param","cooperative MARL, one agent per source domain, credit assignment against target-domain recommendation loss"),
 112: ("rec","param","actor-critic (DRR) on learner reward"),
 113: ("rec","param","agentic RL with generative intrinsic motivation on trajectory-level recommendation success"),
 116: ("rec","param","constrained RL over tag-prediction and explanation rewards; LLM backbone frozen, adaptors trained"),
 119: ("rec","param","DDPG actor-critic per user on long-term reward"),
 125: ("rec","param","clustered DQN agents on user-interest, popularity and crowd rewards"),
 126: ("rec","param","user-simulation agent trained with RL to predict the user's actual next video; IP agent enriches item semantics"),
 128: ("rec","param","multi-agent actor-critic, separate agents for positive and negative feedback states"),
 134: ("rec","param","cooperative MARL on a global educational reward (engagement, knowledge, performance)"),
 139: ("rec","param","RL agent refines ensemble recommendations from listening feedback"),
 149: ("proxy","param","policy learner rewarded on advising efficiency and compliance, not recommendation quality"),
 150: ("rec","param","MAPPO-style CTDE on swapping time, acceptance and station-load rewards"),
 151: ("rec","param","MARL with pricing and recommendation agents on a multi-objective reward (revenue, satisfaction, retention)"),
 155: ("rec","param","three collaborating MARL agents on conversational success and diversity rewards"),
 159: ("rec","param","QMIX with curriculum learning on individual satisfaction and collective crowd-distribution rewards"),
 # supplementary search, round 2 (six sources, Dec 2026): n = 200 + round-2 id
 202: ("rec","param","positive and negative RL agents jointly trained on path rewards toward user-favoured and counterfactual items"),
 206: ("rec","param","MADDPG with COMA credit assignment, one agent per traveller, on a recommendation reward"),
 203: ("rec","param","hierarchical MARL (planning and execution agents) on a composite reward of consolidation, exploration and cognitive load"),
 211: ("rec","param","retrieval and preference-alignment agents and the LLM recommender trained jointly by multi-agent policy optimisation on recommendation accuracy and retrieval utility"),
 212: ("proxy","param","MADDPG agents rewarded on fetching the preferred service at minimum navigation and caching cost, not on recommendation quality"),
 214: ("rec","param","selector and recommender agents trained offline on a dynamically refined recommendation reward"),
 216: ("rec","param","MARL actor-critic agents, one per prompt pattern, rewarded on the LLM's ranking quality; LLM frozen"),
 223: ("rec","param","recommender and classifier agents jointly trained on the cumulative return of recommendations"),
 245: ("rec","param","cooperative MADDPG, one agent per page position, on a multi-component business reward"),
}

# ---------------------------------------------------------------- D5
# Which pipeline stages the agentic component controls.
#   A acquisition/elicitation  C candidate generation  R ranking/selection
#   D delivery/explanation/execution   S system self-modification
# The DIMENSION is len(set) -- a count, so it stays mutually exclusive.
# The set itself is kept as an attribute for the stage-coverage table.
#
# APPLIED 22 Sep 2026: 'S' is EXCLUDED from the count, so span_n measures only
# stages of the recommendation pipeline.
#
# Paper 86 (the sole optimiser) acts on the recommender rather than on any stage
# of the pipeline, so span is NOT DEFINED for it and it is coded n/a. A `span = 0`
# characteristic was tried first and rejected: with n = 1, perfectly predicted by
# role = optimiser, it pushed V(role x span) from 0.477 to 0.658 -- a statistic
# inflated by a single paper rather than a real dependence. Reporting span over
# the systems it applies to is the honest reading, and it follows the codebook's
# existing rule that the taxonomy stratifies before it describes.
SPAN = {
 2:"ACRD", 3:"AR", 4:"ACRD", 5:"R", 6:"ACR", 8:"ACD", 9:"AR", 11:"R",
 13:"CR", 14:"ACRD", 16:"CR", 17:"ACRD", 18:"ACR", 19:"AR", 22:"CR", 24:"AR",
 26:"A", 28:"CR", 29:"ARD", 31:"R", 32:"CR", 33:"D", 34:"A", 36:"C",
 37:"R", 41:"A", 42:"ACD", 43:"ACD", 46:"CRD", 47:"R", 51:"ACR", 52:"ACR",
 53:"A", 54:"ACRD", 56:"C", 57:"ACRD", 64:"ACR", 66:"A", 67:"ACRD", 69:"CR",
 70:"D", 71:"ACRD", 72:"ARD", 73:"AR", 77:"CR", 78:"CR", 79:"ACRD", 84:"A",
 86:"S", 87:"ACR", 88:"ARD", 89:"ACRD", 90:"CR", 92:"CRD", 93:"ACRD", 94:"CR",
 # supplementary RL search (sensitivity analysis, Nov 2026)
 103:"CR", 108:"R", 109:"R", 111:"R", 112:"AR", 113:"ACRD", 116:"ACD", 119:"R", 125:"R", 126:"CR", 128:"R", 134:"AR", 139:"R", 149:"ARD", 150:"RD", 151:"R", 155:"AR", 159:"R",
 202:"RD", 203:"CR", 206:"R", 211:"R", 212:"CD", 214:"R", 216:"R", 223:"R", 245:"R",
}


# ---------------------------------------------------------------- attribute
# INTERACTION -- a recorded ATTRIBUTE, deliberately not a dimension: it describes
# the user's participation rather than the organisation of agency, so it fails the
# meta-characteristic (s4.2). Coded at stage 3 from the extraction records; NOT
# re-validated at full text, unlike D4 and D5. Paper 5 corrected 23 Sep 2026
# from `none` to `single`: it serves recommendations to real sessions.
#   multi  = multi-turn dialogue with the user is part of the loop
#   single = one-shot; the user receives recommendations but does not converse
#   none   = no user in the loop (instrument, attack or optimiser studies)
INTERACTION = {
 2:"single", 3:"multi", 4:"multi", 5:"single", 6:"none", 8:"multi", 9:"multi",
 11:"single", 13:"single", 14:"multi", 16:"single", 17:"multi", 18:"multi",
 19:"multi", 22:"single", 24:"multi", 26:"none", 28:"single", 29:"multi",
 31:"single", 32:"single", 33:"single", 34:"none", 36:"none", 37:"single",
 41:"none", 42:"multi", 43:"multi", 46:"single", 47:"single", 51:"multi",
 52:"single", 53:"none", 54:"multi", 56:"single", 57:"single", 64:"single",
 66:"single", 67:"multi", 69:"single", 70:"multi", 71:"single", 72:"multi",
 73:"single", 77:"single", 78:"single", 79:"multi", 84:"none", 86:"none",
 87:"multi", 88:"multi", 89:"single", 90:"single", 92:"single", 93:"multi",
 94:"single",
 # supplementary RL search (sensitivity analysis, Nov 2026)
 103:"single", 108:"single", 109:"single", 111:"single", 112:"single", 113:"multi", 116:"single", 119:"single", 125:"single", 126:"single", 128:"single", 134:"single", 139:"single", 149:"multi", 150:"single", 151:"single", 155:"multi", 159:"single",
 202:"single", 203:"single", 206:"single", 211:"single", 212:"single", 214:"single", 216:"single", 223:"single", 245:"single",
}

# ---------------------------------------------------------------- scope
# Full-text re-assessment, stage 7, validated by the reviewer 22 Sep 2026.
# AUTHORITATIVE COPY: the `scope_decision` field in each note's frontmatter.
# This summary is kept for reading alongside the codes and changes nothing.
SCOPE_APPLIED = {
 22: "EXCLUDE (task condition: item 0, preference 0, personalize 0) -- same class as 91",
 69: "RE-INCLUDE (passes all three registered criteria; excluded on a ground s2 disclaims)",
 44: "exclusion STANDS but ground changes to the task condition (item count 0)",
 81: "exclusion STANDS but ground changes to agent-based modelling of a social process",
 91: "exclusion stands (task condition) -- unchanged",
}


# Coordination characteristic added 5 Dec 2026 (supervisor-review revision, solution 2):
# multi-agent systems not covered by a structural pattern whose agents are trained
# together on a shared or decomposed objective (shared reward, centralised critic,
# value decomposition, credit assignment, adversarial imitation). It replaces the
# residual for 16 of its 20 systems; the residual keeps persona ensembles (33, 70)
# and neural-module ensembles (78, 94). Applied after every structural pattern, so
# per-user / per-entity learners stay entity or population agents and RL role
# pipelines stay pipelines. Known overlap, reported: a jointly trained system is by
# construction optimised, so this characteristic never co-occurs with `none`.
JOINTLY_TRAINED = {9, 56, 84, 103, 108, 109, 111, 128, 151, 155, 202, 203, 214, 216, 223, 245}


def coord(control, instantiation, n=None):
    """Merge the two degenerate coordination axes (V = 0.749) into one."""
    if control == "Single agent":
        return "Single agent"
    if instantiation == "User and item agents":
        return "User/item agents"
    if instantiation in ("Entity agents", "User population") or control == "Distributed":
        return "Entity/population agents"
    if control == "Pipeline":
        return "Role pipeline"
    if control == "Orchestrated":
        return "Orchestrated roles"
    if control == "Peer / adversarial":
        return "Peer / adversarial"
    if n in JOINTLY_TRAINED:
        return "Jointly trained agents"
    return "Composite / other"


def cramers_v(rows, a, b):
    """Descriptive only -- expected cell counts are far below the chi-square threshold."""
    n = len(rows)
    tab = Counter((r[a], r[b]) for r in rows)
    ra, rb = Counter(r[a] for r in rows), Counter(r[b] for r in rows)
    chi = sum((tab.get((x, y), 0) - ra[x] * rb[y] / n) ** 2 / (ra[x] * rb[y] / n)
              for x in ra for y in rb)
    return math.sqrt(chi / (n * (min(len(ra), len(rb)) - 1)))


NEW_COLS = ["coord", "optimisation", "opt_mechanism", "span_stages", "span_n", "interaction"]


def span_n(k):
    core = [c for c in SPAN[k] if c != "S"]
    return str(len(core)) if core else "n/a"


def write():
    """Persist the framework into _taxonomy_coded.csv. Rows without a code
    (records excluded before the framework existed) get empty cells."""
    rows = list(csv.DictReader(CODED.open(encoding="utf-8")))
    fields = [f for f in rows[0] if f not in NEW_COLS] + NEW_COLS
    for r in rows:
        k = int(r["n"])
        coded = k in OPTIMISATION and k in SPAN
        r["coord"] = coord(r["control"], r["instantiation"], k) if r.get("control") else ""
        r["optimisation"] = OPTIMISATION[k][0] if coded else ""
        r["opt_mechanism"] = OPTIMISATION[k][1] if coded else ""
        r["span_stages"] = SPAN[k] if coded else ""
        r["span_n"] = span_n(k) if coded else ""
        r["interaction"] = INTERACTION.get(k, "")
    with CODED.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(NEW_COLS)} framework columns into {CODED.relative_to(ROOT)} "
          f"({sum(1 for r in rows if r['optimisation'])} coded rows of {len(rows)})\n")


def main():
    if "--write" in sys.argv:
        write()
    rows = [r for r in csv.DictReader(CODED.open(encoding="utf-8"))
            if r["classified"] == "True"]
    missing = [r["n"] for r in rows if not r.get("optimisation")]
    if missing:
        sys.exit(f"! classified rows without framework columns: {missing} -- run with --write")
    for r in rows:
        r["obj"] = r["optimisation"]

    print(f"classified systems: {len(rows)}\n")
    dims = ["agent_role", "coord", "memory_g", "obj", "span_n"]
    for d in dims:
        c = Counter(r[d] for r in rows if r[d] != "n/a")
        tot = sum(c.values())
        h = -sum(v / tot * math.log(v / tot) for v in c.values()) / math.log(len(c))
        print(f"{d}  (k={len(c)}, Hnorm={h:.2f})")
        for k, v in c.most_common():
            print(f"    {k:34s} {v:3d}  {v / tot:4.0%}")

    print("\npairwise Cramer's V")
    worst = 0.0
    for i, a in enumerate(dims):
        for b in dims[i + 1:]:
            sub = [r for r in rows if "n/a" not in (r[a], r[b])]
            v = cramers_v(sub, a, b)
            worst = max(worst, v)
            print(f"    {a:11s} x {b:11s} = {v:.3f}")
    print(f"    max = {worst:.3f}")
    print(f"\n  V(memory x optimisation)    = {cramers_v(rows, 'memory_g', 'obj'):.3f}")
    print(f"  V(optimisation x substrate) = {cramers_v(rows, 'obj', 'llm'):.3f}"
          f"   (former learning axis: {cramers_v(rows, 'learning_g', 'llm'):.3f})")
    prof = Counter(tuple(r[d] for d in dims) for r in rows)
    print(f"  distinct profiles: {len(prof)} over {len(rows)} systems")


if __name__ == "__main__":
    main()
