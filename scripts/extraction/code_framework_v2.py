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
 # update search (December 2026): n = 300 + sequence; Data/update_dec2026/coding.csv
 301: ("none","none","auxiliary LLM prompted to craft injected evidence"),
 302: ("rec","nonpar","failure-driven evolution of a shared communication-skill bank from wrong final recommendations"),
 303: ("rec","param","projector and LoRA memory reader trained by contrastive alignment and listwise ranking"),
 304: ("none","none","training-free harness attached to prompted agents"),
 305: ("none","none","prompted reference agents evaluated on fixed tasks"),
 306: ("none","none","memory evolves with new interactions; no update from recommendation quality"),
 307: ("rec","nonpar","memories reinforced or reflected according to agreement with observed feedback"),
 308: ("proxy","param","generative retrieval LLM fine-tuned on topic-media pairs to align semantic IDs with language"),
 309: ("none","none","prompted user and platform agents; reliability records are updated but not from a recommendation-quality signal to the agents' parameters or prompts"),
 310: ("rec","nonpar","feedback-learning agent revises the preference memory from feedback episodes"),
 311: ("none","none","rules mined once from questionnaire data; feedback-driven rule adjustment described but not implemented"),
 312: ("proxy","param","alignment scorer fine-tuned by SFT and DPO on profile-feedback pairs"),
 313: ("none","none","prompted LLM with location and weather tools"),
 314: ("rec","param","Qwen3-0.6B fine-tuned and optimised by GRPO in a sandbox on business metrics of the cascade"),
 315: ("rec","nonpar","single-pass reflective update of the user profile from the outcome of the next interaction"),
 316: ("none","none","nine prompted LLMs evaluated"),
 317: ("none","none","prompted persona GUI agents; imitation of recorded GUI interactions"),
 318: ("none","none","blueprint; RL training of the recommender proposed but not run"),
 320: ("rec","param","Qwen3-4B trained in two stages with tool-integrated RL on an NDCG reward and bidirectional preference reasoning"),
 321: ("none","none","prompted Gemini and LLaMA agents"),
 322: ("rec","nonpar","Skill agent evolves a skill hub from online A/B outcomes on production engagement and diversity metrics"),
 323: ("rec","param","anchored reinforcement training: distillation from reasoning models then RL with preference-aligned (NDCG) reward"),
 324: ("rec","param","experiences extracted from interactions are distilled on-policy into the RecAgent and UserAgent backbones"),
 325: ("none","none","agents prompted; only an evidence-consistency verifier module is fine-tuned on claim-evidence labels"),
 326: ("rec","param","Ranking Agent fine-tuned with LoRA and a scalar head on ranking; planning and memory agents frozen"),
 327: ("proxy","nonpar","anchored meta-optimisation of rewriting prompts from citation-rank (visibility) feedback"),
 328: ("none","none","prompted coordinator and workers; strategy adapted at run time without updating the agents"),
 329: ("rec","param","decision-transformer planning and execution agents trained on trajectory rewards of long-term engagement"),
 330: ("proxy","param","open-weight simulators fine-tuned by teacher-student distillation on synthetic conversations"),
 331: ("none","none","LLM-as-judge metrics and persona simulator"),
 333: ("rec","nonpar","closed loop: the agent acts on a live recommender and revises later decisions from measured A/B consequences"),
 334: ("rec","nonpar","bandit router and experiment skill updated from validation recommendation metrics"),
 336: ("none","none","RecBole system agent trained conventionally; prompted LLM user agents"),
 337: ("rec","param","domain-specific DQN agents; a central DQN agent trained on their pooled replay buffers"),
 338: ("rec","nonpar","refinement knowledge accumulated from diagnosed bad cases of recommendation experience"),
 339: ("rec","nonpar","reflection updates a per-user tool-suitability vector by comparing tools' ranked lists"),
 340: ("rec","nonpar","collaborative reflection updates tiered agent memories; memory dynamics distilled into GNN encoders"),
 341: ("none","none","prompted attacker, user and item agents"),
 342: ("none","none","prompted supervisor and agents"),
 343: ("none","none","prompted LLM agent detects preference shifts and schedules CF and content modules"),
 344: ("none","none","prompted shopping agent; deterministic merchant agent"),
 345: ("none","none","prompted preference, diversity and selector agents"),
 346: ("rec","param","QMIX value mixing over user agents with SAC policy, rewarded on user feedback"),
 347: ("rec","param","role-specific LoRA adapters on a frozen LLM trained end to end on the ranking loss"),
 348: ("rec","param","graph-aware RL policy selects learning activities, rewarded on mastery gain"),
 349: ("rec","param","six agents trained with centralised-training decentralised-execution MARL"),
 350: ("none","none","prompted agents; genetic algorithm for scheduling"),
 351: ("rec","nonpar","researcher agent edits training code and keeps changes that raise the held-out recommendation metric; critic and fixer agents"),
 352: ("rec","param","SFT then DPO on verified typed counterfactual Ask/Search/Respond actions"),
 353: ("none","none","prompted role agents"),
 354: ("none","none","evaluated agents are prompted"),
 355: ("rec","param","learner-state and competency-aware scoring trained on interaction data"),
 356: ("proxy","nonpar","reflection writes detection policies to memory from contrastive failure analysis"),
 357: ("rec","nonpar","agents evolve generative-recommender code over a DAG of branches scored on recommendation metrics"),
 358: ("none","none","prompted evaluator agents with moderator; Monte Carlo aggregation"),
 # December core re-run (Scopus, Web of Science, IEEE Xplore) and late update reports: n = 361..
 361: ("none","none","prompted LangGraph agent with cyclic retrieval and reformulation"),
 362: ("none","none","design only; agents described as prompted generative models"),
 363: ("rec","param","role-specific LoRA modules on a frozen Qwen2.5-72B and a mixture-of-agents controller trained by DPO on preferred trajectories of the challenge tasks"),
 364: ("none","none","adversarial triggers optimised on a surrogate agentic recommender; the attacking component is not an agent that learns from recommendation quality"),
 365: ("none","none","prompted foundation model with latency-aware prompt and model optimisation; no update from recommendation quality"),
 366: ("proxy","param","modality detection agents trained on attack labels; intent layer prompted"),
 367: ("rec","nonpar","natural-language profile items and weights refined against a ranking reward (AUROC, nDCG@5) on the user's validation interactions"),
 368: ("none","none","prompted supervisor and specialist agents"),
 369: ("none","none","prompted GPT agents; preference decay functions are fixed"),
 370: ("proxy","param","exercise-advisor agent fine-tuned on domain prompt-completion pairs"),
 371: ("none","none","profiles generated by prompted LLMs; simulator agents are not updated"),
 372: ("none","none","prompted orchestrator and worker agents on Google ADK"),
 373: ("none","none","rule-based cognitive user agents; LLM used only to write reviews"),
 374: ("rec","param","embedding model fine-tuned on API co-use structure and fusion weights learned from ground-truth mashup-API sets"),
 375: ("none","none","prompted controller and elicitor sub-agent; retrieval and reranking run as functions"),
 376: ("none","none","prompted Qwen and DeepSeek agents with retrieval"),
 377: ("none","none","prompted GPT-4 and GPT-3.5 agents"),
 378: ("rec","nonpar","teacher and student agents revise their strategies by reflection when the student's response diverges from the teacher's prediction"),
 379: ("none","none","prompted five-agent deterministic pipeline"),
 380: ("rec","nonpar","reflection agent revises the heuristic rule base from errors against physician-quality labels"),
 381: ("none","none","prompted generation, summarisation and clustering agents; downstream recommender trained conventionally"),
 382: ("none","none","prompted agent; memory rewritten by reflection without a recommendation-quality signal"),
 383: ("none","none","prompted GPT-4 supporting and opposing agents; injection module trained with the recommender"),
 384: ("none","none","prompted agent with RAG and tool calling; quantisation for cost"),
 385: ("none","none","prompted agent with a planner that decides when to retrieve"),
 386: ("none","none","prompted Llama 3.1 8B agents in a LangGraph DAG"),
 387: ("none","none","training-free prompted agents"),
 388: ("none","none","prompted evaluator and supervisor LLMs; fusion trained on the recommender, not the agents"),
 389: ("rec","nonpar","per-user tool-suitability memory set by comparing each tool's ranking with the user's held-out interactions"),
 390: ("rec","nonpar","prompts revised in a closed loop from an AutoML oracle that scores the CTR model with and without each feature"),
 391: ("none","none","prompted Gemma agents behind a rule-based intent router"),
 392: ("none","none","prompted pre-trained LLMs; collaborative signals from fixed LightGCN and Swing models"),
 393: ("rec","nonpar","trust policy refined from case experience stored in episodic memory according to whether revisions matched user feedback"),
 394: ("none","none","prompted open-source LLMs over retrieved candidates"),
 395: ("none","none","coordinated agents with semantic, rule-based and graph scoring; LLM used for grounded explanations"),
 396: ("rec","param","Bayesian consumer world model fitted to basket transactions; governance levers and guardrails set by design"),
 397: ("none","none","prompted DeepSeek-R1-Distill-Qwen-32B agents"),
 398: ("proxy","param","sentiment agent's classifier trained on sentiment labels with metaheuristic hyperparameter tuning; belief exchange fixed"),
 399: ("rec","nonpar","group reactions to earlier posts are indexed into the social knowledge base and steer later selection"),
 400: ("none","none","prompted agent with memory and chain-of-thought; knowledge fusion by pre-ranking and ensembling"),
 402: ("none","none","prompted reader agents deliberate in a social simulator; news recommender trained conventionally"),
 403: ("none","none","prompted recommendation and user agents; memory records rationales and feedback within the loop"),
 404: ("none","none","prompted GPT-4.1-nano agent routes requests; news recommenders trained separately"),
 405: ("none","none","prompted Qwen3 ReAct agent with self-updating factual memory"),
 406: ("none","none","design only"),
 407: ("none","none","prompted planner, refiner and reflector; reflections stored per sample"),
 408: ("none","none","prompted Qwen2.5-7B CrewAI agents"),
 409: ("none","none","prompted LLM tools (web research, location analysis, email, recommendation); service classifiers trained conventionally"),
 410: ("proxy","param","Qwen2.5-7B fine-tuned on CoT-enriched interaction data for simulation fidelity"),
 411: ("rec","nonpar","learning agent re-ranks results from users' click and feedback history"),
 412: ("rec","param","Bunt agents pre-trained on cloze tasks, then fine-tuned by RL on conversational bundle rewards with a user simulator"),
 413: ("none","none","prompted LLM components for action choice, retrieval, recommendation and response"),
 414: ("none","none","prompted agents with deterministic validators and bounded retry"),
 415: ("none","none","prompted GPT-4.1-mini sub-graph agents"),
 416: ("none","none","prompted LangGraph tour-guide agent; other components trained conventionally"),
 418: ("none","none","prompted LLM with a residential design knowledge base"),
 419: ("rec","param","multi-agent teacher trajectories distilled into a single model by SFT and GRPO with a ranking-accuracy reward"),
 420: ("rec","param","VLM instruction-tuned on chain-of-thought recommendation tasks with an evidence-horizon curriculum"),
 421: ("none","none","prompted GPT-4o manager and specialists"),
 # core pool rebuilt from the December exports
 422: ("rec","nonpar","hypotheses drawn from a knowledge base updated with production-scale evaluation results of the recommender"),
 423: ("none","none","prompted multimodal LLM user agents"),
 424: ("proxy","nonpar","planning prompt refined by contrastive optimisation and a coding agent from LLM-judged synthetic conversations"),
 425: ("rec","nonpar","configurations proposed on proxy losses and promoted on live engagement metrics"),
 426: ("none","none","participant agents evaluated on fixed tasks in a simulator"),
 427: ("proxy","param","creator agents fine-tuned with PPO for behaviour under information asymmetry"),
 428: ("none","none","prompted gpt-3.5-turbo generative agents"),
 429: ("proxy","param","attack prompt tuned on victim feedback; objective is attack success"),
 430: ("none","none","prompted Llama-3-8B-Instruct agents with a sentence-transformer retriever"),
 431: ("proxy","param","Gemma-3-27B fine-tuned on teacher dialogues to reproduce behavioural stereotypes"),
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
 # update search (December 2026)
 301:"A", 302:"R", 303:"R", 304:"CR", 305:"ACR", 306:"R", 307:"R", 308:"CR", 309:"CR", 310:"ACRD", 311:"AR", 312:"AR", 313:"CR", 314:"CR", 315:"R", 316:"CR", 317:"A", 318:"AR", 320:"R", 321:"ACR", 322:"S", 323:"R", 324:"R", 325:"R", 326:"CR", 327:"C", 328:"A", 329:"RD", 330:"A", 331:"D", 333:"S", 334:"S", 336:"D", 337:"ACR", 338:"S", 339:"R", 340:"R", 341:"A", 342:"AR", 343:"CR", 344:"ACR", 345:"R", 346:"R", 347:"R", 348:"ACR", 349:"ARD", 350:"ACR", 351:"S", 352:"ACR", 353:"ACR", 354:"CR", 355:"CRD", 356:"C", 357:"S", 358:"D",
 # December core re-run and late update reports
 361:"ACR", 362:"AR", 363:"AR", 364:"A", 365:"ACRD", 366:"C", 367:"A", 368:"ACR", 369:"ARD", 370:"ACRD", 371:"A", 372:"ARD", 373:"A", 374:"ACR", 375:"ACR", 376:"R", 377:"ARD", 378:"AR", 379:"CR", 380:"CR", 381:"A", 382:"CRD", 383:"A", 384:"ACRD", 385:"CR", 386:"ACRD", 387:"ACR", 388:"A", 389:"CR", 390:"S", 391:"ACR", 392:"R", 393:"R", 394:"ACRD", 395:"ACRD", 396:"CR", 397:"ACR", 398:"R", 399:"CRD", 400:"R", 402:"R", 403:"AR", 404:"ARD", 405:"ACRD", 406:"ACRD", 407:"D", 408:"ACRD", 409:"CRD", 410:"A", 411:"ACR", 412:"ACR", 413:"ACRD", 414:"ACRD", 415:"ACRD", 416:"CRD", 418:"ACR", 419:"R", 420:"RD", 421:"ACR",
 422:"S", 423:"A", 424:"ACRD", 425:"S", 426:"AR", 427:"A", 428:"A", 429:"A", 430:"ACRD", 431:"A",
}

# ---------------------------------------------------------------- 6 Dec 2026
# SECOND-CODER ADJUDICATION. Codes changed after comparison with the independent
# second coder and re-reading of the full text; the agreement statistics are
# computed on the codes as first submitted (scripts/agreement/). Each entry states
# the reason. Records 68, 74, 164, 168 and 215 were included at the same adjudication.
OPTIMISATION.update({
 66: ("rec", "param", "ADJUDICATED: Video and Reason agents trained by SFT + S-GRPO on real user negative feedback on recommendations"),
 312: ("rec", "param", "ADJUDICATED: alignment scorer tuned by SFT then DPO on real user feedback on the feed"),
 68: ("rec", "param", "MADDPG on waiting time, charging price and failure rate of the recommended station"),
 74: ("rec", "param", "multi-agent actor-critic (CTDE) on waiting time, charging price and failure rate, with imitation of expert actions"),
 164: ("rec", "param", "distributed dueling DQN with proximal updates on learner engagement and accuracy rewards"),
 168: ("rec", "param", "MADDPG on total trip time of the recommended station and load balance"),
 215: ("rec", "param", "PPO with engagement, conversion, diversity and curiosity rewards; QMIX mixer in CTDE"),
})
SPAN.update({
 # adjudicated: preference profiling or summarisation counts as acquisition (87, 315, 323, 326, 46, 134)
 46: "ACRD", 87: "AR", 134: "ACR", 315: "AR", 323: "AR", 326: "ACR",
 77: "R",    # ranks 20 supplied candidates; feature extraction is rule-based
 94: "R",    # Mixture-of-Agents layer scores supplied candidates
 312: "ACR", # perception (intent), candidate augmentation from the agent's cache, scoring
 329: "D",   # decides whether and when to push; item ranking stays conventional
 68: "R", 74: "R", 164: "R", 168: "R", 215: "R",
})
INTERACTION_NEW = {74: "single", 68: "single", 164: "single", 168: "single", 215: "single"}
ROLE_ADJUDICATED = {
 66: "agent-assisted",       # deployed as a dislike filter on a production recommender's candidates
 116: "agent-assisted",      # agents output tags that conventional recommenders ground into items
 329: "agent-assisted",      # push trigger and send decision around a conventional ranking pipeline
 345: "agent-assisted",      # agents select among lists produced by a generative recommender
 336: "agent-as-simulator",  # produces simulated user ratings; not released as a protocol
 309: "agent-as-benchmark",  # market testbed; the paper studies the mechanism, not a recommender
}
COORD_ADJUDICATED = {
 9: "Orchestrated roles",          # meta-agent selects the acting agent each turn (order: before jointly trained)
 37: "Role pipeline",              # the coordinator only aggregates specialist scores (codebook rule)
 41: "Entity/population agents",   # a population of simulated users
 77: "Single agent",               # one prompted agent per scenario
 134: "Jointly trained agents",    # central critic and global reward
 312: "Orchestrated roles",        # orchestrator routes intents at run time
 358: "Role pipeline",             # plans fixed once, then executed in order
}

# ---------------------------------------------------------------- 8 Dec 2026
# SECOND-CODER ADJUDICATION, December sample (scripts/agreement/
# build_second_coder_package_dec.py). Same procedure as above: agreement is computed
# on the codes as first submitted. Memory recodes live in Data/update_dec2026/coding.csv.
# Span rule applied: a stage counts where an agent carries it out, including through
# a tool it invokes; delivery counts where an agent composes the user-facing output.
OPTIMISATION.update({
 383: ("rec", "param", "ADJUDICATED: judge agent's scoring head trained with a pairwise loss on weak labels from recommendation gain (Sec. 3.2.2); debate agents prompted"),
 408: ("rec", "param", "ADJUDICATED: Qwen2.5-7B backbone of the CrewAI agents fine-tuned with cross-entropy on curated itineraries and user preference data (Sec. VI-F)"),
})
SPAN.update({
 368: "ACRD",  # Answer Synthesizer composes the resolution bundle
 385: "ACRD",  # intent parser acquires the request; agent composes grounded advice
 404: "AD",    # retrieval and ranking done by the separately trained Prompt4NR module
 408: "CRD",   # preferences entered through a form, not elicited by an agent
 421: "ACRD",  # Manager synthesises the specialists' findings into the reply
 430: "ACR",   # Environment Agent re-ranks; no agent composes or executes the output
})
COORD_ADJUDICATED.update({
 403: "Role pipeline",       # retry loop around a fixed recommender-then-user sequence (codebook rule)
 412: "Orchestrated roles",  # management policy dispatches the item or attribute agent each round
})

# APPLIED 6 Dec 2026 (rule fixed after the second-coder check): span is NOT
# DEFINED for any instrument role. Simulators, benchmarks and adversaries act on
# or around a recommender rather than as one, exactly as optimisers do, so the
# stage count is reported over recommending and agent-assisted systems only.
INSTRUMENT_ROLES = {"agent-as-simulator", "agent-as-benchmark",
                    "agent-as-adversary", "agent-as-optimiser"}


# ---------------------------------------------------------------- D3 memory
# APPLIED 6 Dec 2026 (rule fixed after the second-coder check): the codebook's
# External store is read LITERALLY -- any persistent store outside the agent that
# the system keeps or queries on demand: a replay buffer, a retrieval corpus or
# vector index, a knowledge base, or an item database or catalogue search tool.
# Open web search is not a store. A user-item graph that propagates preference
# outranks it (dominance order). memory_g is otherwise a stored column; these
# recodes overwrite it in write(), each with its full-text evidence.
MEMORY_RECODE = {
 # replay buffers (reinforcement-learning systems)
 109:("External store","experience replay buffer D (Alg.) and game metadata database"),
 111:("External store","replay buffer R of trajectories (Alg. 1)"),
 119:("External store","experience replay buffer D; IMDb/TMDb APIs"),
 125:("External store","prioritised replay buffer shared per cluster"),
 128:("External store","prioritised replay buffer D (Alg. 1)"),
 151:("External store","experience replay; replay buffer capacity (Table 3)"),
 155:("External store","dynamically calibrated experience replay pools"),
 159:("External store","prioritised replay buffer"),
 203:("External store","counterfactuals added to the replay buffer; concept graph is not user-item"),
 206:("External store","replay buffer D of transitions"),
 212:("External store","replay buffer of experience samples"),
 223:("External store","replay buffer B (Alg.)"),
 245:("External store","experience replay buffer of joint transitions"),
 346:("External store","shared experience replay buffer with graph information"),
 # retrieval corpora, vector indexes, knowledge bases, item databases
 2:("External store","InsightAgent applies retrieval-augmented reasoning"),
 4:("External store","product embeddings indexed in a vector database"),
 6:("External store","agents query structured influencer database tables"),
 14:("External store","catalogue search, filter and metadata tools"),
 19:("External store","SQL constraints over a car database"),
 24:("External store","retrieval-augmented ranking over product profiles"),
 26:("External store","memory module with hybrid relevance/recency retrieval"),
 28:("External store","46-theory knowledge base and algorithm database"),
 37:("External store","content agent scores with RAG(c_i)"),
 42:("External store","knowledge retrieval agent over an external knowledge base"),
 43:("External store","product search engine API"),
 52:("External store","domain knowledge base; retrieved thought patterns"),
 57:("External store","real-time game database tools and RAG"),
 64:("External store","GetSimilarUsers/GetRelevantItems/RetrieveByQuery tools"),
 67:("External store","info database and interaction retriever tools"),
 77:("External store","retrieval-augmented feature extraction"),
 78:("External store","memory role retrieves relevant past interactions"),
 89:("External store","item knowledge-graph-augmented retrieval"),
 113:("External store","external item database and retriever tool"),
 305:("External store","catalogue search, metadata and reading-history tools"),
 310:("External store","catalogue database, vector index and evidence ledger"),
 313:("External store","restaurant search tool"),
 316:("External store","MCP item-detail and search servers"),
 318:("External store","engagement memory stored, filtered and retrieved from history"),
 324:("External store","recommender and user experience banks replayed"),
 325:("External store","item-level evidence corpus retrieved (EG-RAR)"),
 327:("External store","search tool returning item descriptions"),
 342:("External store","long-term memory and FAISS item index"),
 343:("External store","agent memory and vectorised item database recall"),
 344:("External store","SQL product database and knowledge-graph queries"),
 352:("External store","item database and external retriever"),
 # adjudicated against the second coder: two or more stores by time scale or abstraction
 116:("Tiered","ADJUDICATED: lifelong behaviour log plus a profile of static attributes and dynamic interests"),
 312:("Tiered","ADJUDICATED: persistent semantic profile plus intent trajectory"),
 338:("Tiered","ADJUDICATED: bad-case (event), diagnosis (pattern) and strategy memories"),
 # user-item graphs
 9:("Graph / collaborative","dynamic user-item-attribute graph (HMA-UNICORN)"),
 94:("Graph / collaborative","hypergraph encoder over users and items"),
 202:("Graph / collaborative","knowledge graph of users, items and entities walked by the agents"),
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
 # update search (December 2026)
 301:"none", 302:"single", 303:"single", 304:"single", 305:"multi", 306:"single", 307:"single", 308:"single", 309:"single", 310:"multi", 311:"single", 312:"multi", 313:"single", 314:"single", 315:"single", 316:"single", 317:"none", 318:"multi", 320:"single", 321:"multi", 322:"none", 323:"single", 324:"multi", 325:"single", 326:"single", 327:"none", 328:"none", 329:"none", 330:"none", 331:"none", 333:"none", 334:"none", 336:"none", 337:"multi", 338:"none", 339:"single", 340:"none", 341:"none", 342:"multi", 343:"none", 344:"multi", 345:"none", 346:"none", 347:"none", 348:"multi", 349:"single", 350:"multi", 351:"none", 352:"multi", 353:"multi", 354:"single", 355:"single", 356:"none", 357:"none", 358:"none",
 # December core re-run and late update reports
 361:"multi", 362:"single", 363:"single", 364:"none", 365:"multi", 366:"none", 367:"single", 368:"multi", 369:"multi", 370:"multi", 371:"none", 372:"multi", 373:"none", 374:"single", 375:"multi", 376:"single", 377:"multi", 378:"single", 379:"single", 380:"single", 381:"single", 382:"single", 383:"multi", 384:"multi", 385:"single", 386:"single", 387:"single", 388:"single", 389:"single", 390:"none", 391:"multi", 392:"single", 393:"single", 394:"single", 395:"multi", 396:"single", 397:"multi", 398:"single", 399:"single", 400:"single", 402:"single", 403:"single", 404:"multi", 405:"multi", 406:"multi", 407:"none", 408:"single", 409:"single", 410:"none", 411:"single", 412:"multi", 413:"multi", 414:"single", 415:"multi", 416:"multi", 418:"single", 419:"single", 420:"single", 421:"multi", 422:"none", 423:"none", 424:"multi", 425:"none", 426:"single", 427:"none", 428:"none", 429:"none", 430:"multi", 431:"none",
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
JOINTLY_TRAINED = {9, 56, 84, 103, 108, 109, 111, 128, 151, 155, 202, 203, 214, 216, 223, 245,
                   337, 349,   # update search: ACRS-MOOC (pooled DQN experience), EduAgent-RL (CTDE)
                   412}         # core re-run: Bundle MCR (agents trained together on the conversation reward)


# ---------------------------------------------------------------- 22 Dec 2026
# Records included through the corrected keyword rule and the reinforcement-learning
# update search (V3 revision, decisions D4 and D6), n = 432..: coded at full text with
# the codebook rules above (span: a stage counts where an agent carries it out, including
# through a tool it invokes; delivery where an agent composes the user-facing output).
# Codes are read from Data/rule_patch_dec2026/coding.csv, numbers from update_numbering.csv.
def _load_rule_patch():
    p = ROOT / "Data/rule_patch_dec2026/coding.csv"
    nump = ROOT / "Data/update_dec2026/update_numbering.csv"
    if not p.exists():
        return
    num = {r["id"]: int(r["n"]) for r in csv.DictReader(nump.open(encoding="utf-8"))}
    for r in csv.DictReader(p.open(encoding="utf-8")):
        if r["stratum"] != "P" or r["id"] not in num:
            continue
        n = num[r["id"]]
        OPTIMISATION[n] = (r["optimisation"], r["opt_mechanism"], r["opt_rationale"])
        SPAN[n] = r["span_stages"]
        INTERACTION[n] = r["interaction"]
        if r["coord"] == "Jointly trained agents":
            JOINTLY_TRAINED.add(n)


_load_rule_patch()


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


def span_n(k, role=""):
    if role in INSTRUMENT_ROLES:
        return "n/a"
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
        if k in ROLE_ADJUDICATED:
            r["agent_role"] = ROLE_ADJUDICATED[k]
        r["coord"] = coord(r["control"], r["instantiation"], k) if r.get("control") else ""
        if k in COORD_ADJUDICATED:
            r["coord"] = COORD_ADJUDICATED[k]
        r["optimisation"] = OPTIMISATION[k][0] if coded else ""
        r["opt_mechanism"] = OPTIMISATION[k][1] if coded else ""
        r["span_stages"] = SPAN[k] if coded else ""
        r["span_n"] = span_n(k, r.get("agent_role", "")) if coded else ""
        if k in MEMORY_RECODE:
            r["memory_g"] = MEMORY_RECODE[k][0]
        r["interaction"] = INTERACTION.get(k, INTERACTION_NEW.get(k, ""))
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
