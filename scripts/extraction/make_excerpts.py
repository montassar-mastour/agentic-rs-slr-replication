"""Build compact, reviewable excerpts from each full text.

Pattern matching cannot separate "this paper reports X" from "this paper
discusses X" (validation showed roughly half of automated dataset/metric/code
hits came from related-work or critique passages). The appraisal is therefore
done by reading. This script prepares what has to be read: for each study, the
abstract-region opening plus the experimental region, capped so the whole
corpus can be reviewed in batches.

Output: Data/fulltext/excerpts/NNN.txt
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
INC = ROOT / "Data/prisma/paper1_included_final.csv"
FT = ROOT / "Data/fulltext"
OUT = FT / "excerpts"
OUT.mkdir(parents=True, exist_ok=True)

_NUM = r"(?:[IVXL]{1,5}\.|\d+(?:\.\d+)*\.?|[A-H]\.|\d+\))"
EXP = re.compile(r"(?:^|\n|(?<=[.\s]))\s*" + _NUM + r"\s*"
                 r"(experiment|evaluation|empirical|results?\s+and|performance\s+)", re.I)
STOP = re.compile(r"(?:^|\n|(?<=[.\s]))\s*" + _NUM + r"\s*"
                  r"(related\s+work|conclusions?|acknowledg|references)\b", re.I)
# fallback anchors when no numbered heading survives conversion
ANCHOR = re.compile(r"\b(we (?:conduct|perform|evaluate|compare)|experimental setup|"
                    r"evaluation metrics?|datasets? used|baselines?|implementation details)\b", re.I)

HEAD, BODY = 1500, 5200


def excerpt(text):
    head = re.sub(r"\s+", " ", text[:HEAD]).strip()
    m = EXP.search(text)
    if m:
        tail = text[m.start():]
        s = STOP.search(tail)
        body = tail[:s.start()] if s else tail
        where = "experimental section"
    else:
        a = ANCHOR.search(text)
        if a:
            body = text[max(0, a.start() - 400):a.start() + BODY]
            where = "anchor phrase (no numbered heading found)"
        else:
            body = text[len(text) // 3: len(text) // 3 + BODY]
            where = "document midpoint (no heading or anchor found)"
    return head, re.sub(r"\s+", " ", body[:BODY]).strip(), where


def main():
    inc = pd.read_csv(INC)
    made = 0
    for i, r in inc.iterrows():
        n = i + 1
        src = FT / f"{n:03d}.txt"
        if not src.exists():
            continue
        t = src.read_text(errors="ignore")
        if len(t) < 3000 or len(re.findall(r"[a-z]{4,}", t)) < 500:
            continue
        head, body, where = excerpt(t)
        (OUT / f"{n:03d}.txt").write_text(
            f"### n={n} | {r['Title']}\n"
            f"### type={r['Type']} year={r['Year']} | body region: {where}\n\n"
            f"[OPENING]\n{head}\n\n[EXPERIMENTAL REGION]\n{body}\n")
        made += 1
    print(f"wrote {made} excerpts to {OUT.relative_to(ROOT)}")
    sizes = [len(p.read_text()) for p in OUT.glob("*.txt")]
    print(f"median {sorted(sizes)[len(sizes)//2]} chars; total {sum(sizes)//1000}k chars")


if __name__ == "__main__":
    main()
