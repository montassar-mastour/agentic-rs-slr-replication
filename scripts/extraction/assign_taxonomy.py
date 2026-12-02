"""First-pass taxonomy assignment for the 66 in-scope studies.

Four axes, each with an explicit category set. Rules fire only on unambiguous
evidence; everything else is returned as REVIEW so that it is read rather than
guessed. Earlier validation on this corpus showed lexical matching cannot
separate what a paper *does* from what it *discusses*, so silence is preferred
to a confident wrong label.

Output: Data/synthesis/_taxonomy_assignment.csv
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Data/synthesis"

# --- A. Agent role: what the agents do in the system --------------------
ROLE = [
    ("agent-as-simulator",
     r"\bsimulat(?:e|es|ing|or|ion)\s+(?:human|user|real)|user simulator|"
     r"\bsimulate user behaviou?r|user[- ]agent(?:s)? and item[- ]agent|"
     r"\bbelievable (?:human )?proxies|synthetic user"),
    ("agent-as-benchmark",
     r"\bwe (?:propose|present|introduce) (?:a |an )?(?:\w+ )?benchmark|"
     r"\bbenchmark(?:ing)? (?:llm|agentic|agent-based)|evaluation (?:protocol|framework) for"),
    ("agent-as-adversary",
     r"\bshilling attack|\bpoison\w+|adversarial attack|\battack(?:s|ing)? (?:id-free|recommender)|"
     r"\bunveil risks|jailbreak"),
    ("agent-assisted",
     r"\bre[- ]?rank\w*|\bfeature extraction|augment(?:s|ing)? (?:a |the )?(?:conventional|traditional|existing) recommend|"
     r"\bexplanation generation|\bassist(?:s|ing)? (?:the |a )?recommend"),
    ("agent-as-recommender",
     r"\bagent(?:s|ic)?\b[^.]{0,60}\b(?:generate|produce|make|provide|deliver)s?\b[^.]{0,30}recommend|"
     r"\bagentic recommender|\bmulti[- ]agent recommend\w*|\brecommendation (?:agent|framework)\b|"
     r"\bagents? (?:to )?(?:tackle|address|perform) recommendation"),
]

# --- B. Coordination topology -------------------------------------------
TOPOLOGY = [
    ("user-item agents",
     r"\buser[- ]agents?\b[^.]{0,40}\bitem[- ]agents?|\bitem[- ]agents?\b[^.]{0,40}\buser[- ]agents?|"
     r"\binstantiat\w+ (?:similar )?users and (?:relevant )?items as"),
    ("peer debate / negotiation",
     r"\bdebate|\bnegotiat\w+|\bconsensus\b|\bcritique\b[^.]{0,40}\bagent|"
     r"\bagents? (?:argue|vote|deliberat)"),
    ("orchestrator-worker",
     r"\borchestrat\w+|\bmanager agent|\bcentral agent|\bplanner\b[^.]{0,60}\bexecut|"
     r"\bcoordinat\w+ (?:by|via) (?:a |an )?(?:central|orchestrat|manager)|\brouter agent"),
    ("role-specialised pipeline",
     r"\bspecialized agents|\bspecialised agents|\bfour agents|\bthree agents|\bfive agents|"
     r"\bseven agents|\bsix agents|\beach (?:agent|specialist)\b[^.]{0,50}\bresponsible"),
    ("single-agent", r"\bsingle[- ]agent\b(?![^.]{0,40}\bcompar)"),
]

# --- C. Memory architecture ---------------------------------------------
MEMORY = [
    ("graph / collaborative",
     r"\bmemory graph|\bcollaborative memory|\bcross[- ]user memory|\bshared memory pool|"
     r"\bmemory\b[^.]{0,40}\bpropagat"),
    ("tiered",
     r"\bshort[- ]?term\b[^.]{0,50}\blong[- ]?term\b|\blong[- ]?term\b[^.]{0,50}\bshort[- ]?term\b|"
     r"\bhierarchical\b[^.]{0,20}memory|\bthree tiers|\bevent memory\b|\bmemory (?:bus|lifecycle)"),
    ("flat / profile",
     r"\bmemory module|\bmemory mechanism|\bprofile memory|\buser profile\b[^.]{0,40}\bmemor|"
     r"\bmemory\b(?![^.]{0,30}\bno\b)"),
]

# --- D. Learning paradigm ------------------------------------------------
LEARNING = [
    ("self-evolving",
     r"\bself[- ]evolv\w+|\bco[- ]evolv\w+|\bevolutionary\b[^.]{0,30}agent|"
     r"\bcontinuously (?:improve|refine)s?\b[^.]{0,40}\bitself|\bskill librar"),
    ("RL / RLHF",
     r"\breinforcement learning\b|\bRLHF\b|\bpolicy gradient|\bQ[- ]learning|\bPPO\b|\bDQN\b|"
     r"\bGRPO\b|\breward model|\bmulti[- ]armed bandit"),
    ("supervised fine-tuning",
     r"\bfine[- ]tun\w+|\bSFT\b|\binstruction[- ]tun\w+|\bdistill\w+"),
    ("prompting only",
     r"\bzero[- ]shot|\bfew[- ]shot|\bprompt(?:ing|-based)\b|\btraining[- ]free|\bin[- ]context learning"),
]


def first(rules, text):
    for label, pat in rules:
        if re.search(pat, text, re.I):
            return label
    return "REVIEW"


def main():
    inc = pd.read_csv(ROOT / "Data/prisma/paper1_included_final.csv")
    idx = pd.read_csv(OUT / "_index.csv")
    qa = pd.read_csv(ROOT / "Data/quality/manual/scores.csv").set_index("n")
    tax = set(idx[idx.folder == "taxonomy"].n)

    rows = []
    for i, r in inc.iterrows():
        n = i + 1
        if n not in tax:
            continue
        note = str(qa.loc[n]["note"]) if n in qa.index else ""
        text = f"{r['Title']} {r['Abstract']} {note}"
        rows.append({
            "n": n, "title": r["Title"],
            "agent_role": first(ROLE, text),
            "topology": first(TOPOLOGY, text),
            "memory": first(MEMORY, text),
            "learning": first(LEARNING, text),
        })

    df = pd.DataFrame(rows)
    df.to_csv(OUT / "_taxonomy_assignment.csv", index=False)
    print(f"in-scope studies: {len(df)}\n")
    for c in ("agent_role", "topology", "memory", "learning"):
        print(f"--- {c} ---")
        print(df[c].value_counts().to_string())
        need = sorted(df[df[c] == "REVIEW"].n)
        print(f"  needs reading: {len(need)}  {need}\n")
    any_review = sorted(df[(df == "REVIEW").any(axis=1)].n)
    print(f"studies with >=1 axis needing reading: {len(any_review)}")


if __name__ == "__main__":
    main()
