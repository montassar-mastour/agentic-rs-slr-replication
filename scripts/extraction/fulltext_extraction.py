"""Full-text pass: quality appraisal (QA2-QA5) and evaluative extraction.

Reads Data/fulltext/NNN.txt (produced by fetch_fulltexts.py / pdftotext) and
emits, for every included study:

  Data/quality/paper1_qa_fulltext.csv      QA2-QA5 with the evidence sentence
  Data/extraction/paper1_fulltext_items.csv datasets, metrics, baselines, code

Design rules
------------
* Positive evidence only. A criterion is scored 1 when the full text carries a
  matching statement; it is left BLANK when no evidence is found, never 0.
  Absence of a match in a text we could not read, or a phrasing the patterns do
  not anticipate, must not masquerade as a failed criterion.
* Every score carries the sentence that produced it, so the human verification
  pass is a check against evidence rather than a re-reading.
* QA1 (clarity of objective and method) is not scored here: it is a judgement
  about exposition, not a detectable string, and is left to the reviewer.
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
INC = ROOT / "Data/prisma/paper1_included_final.csv"
FT = ROOT / "Data/fulltext"
QOUT = ROOT / "Data/quality"
EOUT = ROOT / "Data/extraction"

# ---- quality criteria -------------------------------------------------
QA = {
    "QA2_evaluation": (
        r"(?:we|the paper|this (?:paper|study|work))?\s*(?:conducte?d?|perform(?:ed)?|"
        r"report|present)?\s*(?:extensive |comprehensive )?experiments?\b"
        r"|\bexperimental (?:results?|setup|evaluation)\b|\bwe evaluate\b"
        r"|\bablation (?:study|studies|experiments?)\b|\bempirical (?:evaluation|study)\b"),
    "QA3_dataset": (
        r"\b(?:MovieLens|ML-?1M|ML-?10M|ML-?20M|Amazon(?:-\w+)?|Yelp|Steam|Goodreads|"
        r"Last\.?fm|Netflix|Criteo|Taobao|Tmall|Douban|BookCrossing|Book-Crossing|"
        r"MIND|Gowalla|Foursquare|Beauty|Sports and Outdoors|Toys and Games)\b"
        r"|\b(?:public|benchmark|real[- ]world|three|four|five|two)\s+datasets?\b"),
    "QA4_metrics": (
        r"\bnDCG@?\d*\b|\bNDCG@?\d*\b|\bRecall@\d+\b|\bHR@\d+\b|\bHit[- ]Rate@?\d*\b"
        r"|\bMRR@?\d*\b|\bPrecision@\d+\b|\bF1[- ]?score\b|\bAUC\b|\bMAP@\d+\b"
        r"|\bRMSE\b|\bMAE\b|\bMAPE\b|\bBLEU\b|\bROUGE\b"),
    "QA5_reproducibility": (
        r"https?://github\.com/[\w.\-]+/[\w.\-]+|https?://huggingface\.co/[\w.\-/]+"
        r"|\bcode (?:is |are |and data )?(?:publicly )?available\b"
        r"|\bwe (?:release|open[- ]source|make .{0,30}available)\b"
        r"|\bopen[- ]sourced?\b|zenodo\.org/record"),
}

# ---- evaluative extraction items --------------------------------------
# Restricted to the paper's own experimental section (see experiment_span);
# ambiguous short tokens (MF, Pop, Random) are excluded because they collide
# with ordinary prose.
DATASETS = (r"\b(MovieLens|ML-?1M|ML-?10M|ML-?20M|Amazon|Yelp|Steam|Goodreads|Last\.?fm|"
            r"Netflix|Criteo|Taobao|Tmall|Douban|BookCrossing|MIND|Gowalla|Foursquare)\b")
METRICS = (r"\b(NDCG@?\d*|nDCG@?\d*|Recall@\d+|HR@\d+|Hit[- ]Rate|MRR|Precision@\d+|"
           r"F1[- ]?score|AUC|MAP@\d+|RMSE|MAE|MAPE|BLEU|ROUGE)\b")
BASELINES = (r"\b(BPR-?MF|NCF|LightGCN|SASRec|BERT4Rec|GRU4Rec|Caser|NGCF|"
             r"ItemKNN|DeepFM|Wide ?& ?Deep|TALLRec|ChatRec|P5)\b")

CODE = r"(https?://github\.com/[\w.\-]+/[\w.\-]+|https?://huggingface\.co/[\w.\-/]+)"
# Repositories belonging to third-party tools a paper merely cites. A link to
# one of these is not evidence that the authors released their own artefact.
THIRD_PARTY = re.compile(
    r"significant-gravitas|autogpt|langchain|llama_?index|/openai/|huggingface/transformers"
    r"|microsoft/autogen|crewai|/pytorch/|/tensorflow/|scikit-learn|AiDLab|TheRepoForRA"
    r"|/facebookresearch/|ollama|vllm", re.I)
# The authors releasing their own artefact.
OWN_CODE = re.compile(
    r"\b(?:our|the)\s+(?:source\s+)?code\b[^.]{0,60}\bavailable\b"
    r"|\bcode\s+(?:and\s+data\s+)?(?:is|are)\s+(?:publicly\s+)?available\s+at\b"
    r"|\bwe\s+(?:publicly\s+)?release\b|\bwe\s+open[- ]sources?\b"
    r"|\b(?:code|implementation|artefacts?|artifacts?)\s+(?:can\s+be\s+found|is\s+released)\b"
    r"|\breproducibility\s+(?:statement|checklist)\b", re.I)

# Papers with no experiments of their own: dataset/metric names in these come
# from the work they discuss, not from work they did.
SECONDARY = re.compile(
    r"\b(survey|literature review|systematic review|taxonomy|position paper|"
    r"vision paper|roadmap|research agenda|tutorial)\b", re.I)

# Section numbering seen in this corpus: "IV.", "4", "4.1", "A.", "3)".
# Matched either at line start (pdftotext output) or inline, because HTML-derived
# texts have had their newlines collapsed during conversion.
_NUM = r"(?:[IVXL]{1,5}\.|\d+(?:\.\d+)*\.?|[A-H]\.|\d+\))"
EXP_HEAD = re.compile(
    r"(?:^|\n|(?<=[.\s]))\s*" + _NUM + r"\s*"
    r"(experiment(?:s|al)?(?:\s+(?:setup|settings?|design|results?|evaluation))?"
    r"|evaluation(?:\s+(?:setup|metrics?|methodology|results?|protocol))?"
    r"|empirical\s+(?:study|evaluation|results?)"
    r"|results?\s+and\s+(?:discussion|analysis)|performance\s+(?:comparison|evaluation))\b",
    re.I)
STOP_HEAD = re.compile(
    r"(?:^|\n|(?<=[.\s]))\s*" + _NUM + r"\s*"
    r"(related\s+work|conclusions?|acknowledg|references|limitations?|future\s+work)\b",
    re.I)


def experiment_span(text):
    """Text from the first experimental heading to the next terminal heading.

    Falls back to the whole document when no heading is recognised, so that
    papers with unconventional structure are not silently dropped; the caller
    records which case applied.
    """
    m = EXP_HEAD.search(text)
    if not m:
        return text, False
    tail = text[m.end():]
    s = STOP_HEAD.search(tail)
    return (tail[:s.start()] if s else tail), True


def sentence_around(text, m, width=190):
    a = text.rfind(".", max(0, m.start() - width), m.start()) + 1
    b = text.find(".", m.end())
    b = b if 0 < b < m.end() + width else m.end() + 90
    s = re.sub(r"\s+", " ", text[a:b]).strip()
    return (s[:230] + "...") if len(s) > 230 else s


def load(n):
    p = FT / f"{n:03d}.txt"
    if not p.exists():
        return None
    t = p.read_text(errors="ignore")
    if len(t) < 3000 or len(re.findall(r"[a-z]{4,}", t)) < 500:
        return None          # missing or undecodable (garbled font encoding)
    return t


def uniq(pat, text, cap=8):
    seen, out = set(), []
    for m in re.finditer(pat, text, re.I):
        v = m.group(1) if m.groups() else m.group(0)
        k = v.lower().replace("-", "")
        if k not in seen:
            seen.add(k)
            out.append(v)
        if len(out) >= cap:
            break
    return out


def main():
    inc = pd.read_csv(INC)
    qrows, erows = [], []

    for i, r in inc.iterrows():
        n = i + 1
        text = load(n)
        base = {"n": n, "title": r["Title"], "year": r["Year"], "type": r["Type"]}
        if text is None:
            qrows.append({**base, "fulltext": "no", "secondary": "",
                          "exp_section_found": "", **{c: "" for c in QA},
                          **{f"ev_{c}": "" for c in QA}})
            erows.append({**base, "fulltext": "no", "secondary": "", "datasets": "",
                          "metrics": "", "baselines": "", "code_url": ""})
            continue

        secondary = bool(SECONDARY.search(str(r["Title"]) + " " + str(r["Abstract"])[:600]))
        span, found_head = experiment_span(text)

        # own-code evidence: an author-release phrase, or a repo link that is
        # not a third-party tool
        own_links = [u for u in uniq(CODE, text, 6) if not THIRD_PARTY.search(u)]
        own_stmt = OWN_CODE.search(text)

        q = {**base, "fulltext": "yes", "secondary": "yes" if secondary else "",
             "exp_section_found": "yes" if found_head else ""}
        for c, pat in QA.items():
            if c == "QA5_reproducibility":
                m = own_stmt if own_stmt else None
                hit = bool(own_stmt or own_links)
                q[c] = 1 if hit else ""
                q[f"ev_{c}"] = (sentence_around(text, m) if m
                                else ("; ".join(own_links[:2]) if own_links else ""))
                continue
            # Evaluative criteria are judged on the paper's own experiments.
            # Where the experimental section could be located, match inside it;
            # otherwise require repeated mention, since a dataset or metric named
            # once in a whole paper is usually a citation of someone else's work.
            if c in ("QA3_dataset", "QA4_metrics"):
                scope = span
                ms = list(re.finditer(pat, scope, re.I))
                hit = bool(ms) if found_head else len(ms) >= 3
                m = ms[0] if ms else None
            else:
                m = re.search(pat, text, re.I)
                scope, hit = text, bool(m)
            q[c] = 1 if hit else ""
            q[f"ev_{c}"] = sentence_around(scope, m) if (hit and m) else ""
        qrows.append(q)

        # secondary studies report no experiments of their own
        src = "" if secondary else span
        erows.append({**base, "fulltext": "yes",
                      "secondary": "yes" if secondary else "",
                      "datasets": "; ".join(uniq(DATASETS, src)),
                      "metrics": "; ".join(uniq(METRICS, src)),
                      "baselines": "; ".join(uniq(BASELINES, src)),
                      "code_url": "; ".join(own_links[:2])})

    qdf, edf = pd.DataFrame(qrows), pd.DataFrame(erows)
    QOUT.mkdir(parents=True, exist_ok=True)
    EOUT.mkdir(parents=True, exist_ok=True)
    qdf.to_csv(QOUT / "paper1_qa_fulltext.csv", index=False)
    edf.to_csv(EOUT / "paper1_fulltext_items.csv", index=False)

    have = qdf[qdf.fulltext == "yes"]
    n, N = len(have), len(qdf)
    prim = have[have.secondary != "yes"]
    print(f"full texts read: {n}/{N}   (no text: {N - n})")
    print(f"  primary studies: {len(prim)}   secondary (survey/position): {n - len(prim)}")
    print(f"  experiment section located: {int((have.exp_section_found=='yes').sum())}/{n}\n")
    print("QUALITY (primary studies read, n=%d):" % len(prim))
    for c in QA:
        k = int((prim[c] == 1).sum())
        print(f"  {c:22s} {k:3d}/{len(prim)}  ({k/len(prim):.0%})")
    print("\nEXTRACTION (of the studies read):")
    ep = edf[(edf.fulltext == "yes") & (edf.secondary != "yes")]
    for col in ("datasets", "metrics", "baselines", "code_url"):
        k = int((ep[col].astype(str).str.strip().str.len() > 0).sum())
        print(f"  {col:22s} {k:3d}/{len(ep)}  ({k/len(ep):.0%})")


if __name__ == "__main__":
    main()
