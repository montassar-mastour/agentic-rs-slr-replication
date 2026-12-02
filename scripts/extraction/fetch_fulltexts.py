"""Retrieve full texts for the included corpus, for the quality appraisal.

Tries, in order: arXiv HTML -> arXiv PDF -> OpenAlex best_oa pdf_url ->
OA landing page. Writes extracted plain text to Data/fulltext/<n>.txt and a
per-study retrieval log to Data/fulltext/_retrieval_log.csv.

Nothing here scores anything; it only obtains text. Scoring is a separate step
so that what was read and what was judged stay auditable.
"""
import json
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
INC = ROOT / "Data/prisma/paper1_included_final.csv"
OA = ROOT / "Data/quality/oa_availability.csv"
OUT = ROOT / "Data/fulltext"
OUT.mkdir(parents=True, exist_ok=True)

UA = {"User-Agent": "Mozilla/5.0 (SLR full-text retrieval; academic research)"}
MIN_CHARS = 3000          # below this, treat as landing page rather than paper


def get(url, timeout=45):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.headers.get("Content-Type", "")


def pdf_to_text(raw, tmp):
    tmp.write_bytes(raw)
    txt = tmp.with_suffix(".txt")
    subprocess.run(["pdftotext", "-q", str(tmp), str(txt)],
                   check=False, timeout=90)
    out = txt.read_text(errors="ignore") if txt.exists() else ""
    for f in (tmp, txt):
        f.unlink(missing_ok=True)
    return out


def html_to_text(raw):
    s = raw.decode("utf-8", errors="ignore")
    s = re.sub(r"(?is)<(script|style|nav|footer|header)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    s = re.sub(r"&[a-z]+;|&#\d+;", " ", s)
    return re.sub(r"\s+", " ", s)


def arxiv_id(doi, url):
    for s in (str(doi), str(url)):
        m = re.search(r"(?:arxiv\.org/(?:abs|pdf|html)/|10\.48550/arxiv\.)([0-9]{4}\.[0-9]{4,5})",
                      s, re.I)
        if m:
            return m.group(1)
    return None


def routes_for(row):
    """Ordered candidate URLs for one study."""
    out = []
    aid = arxiv_id(row.get("doi"), row.get("pdf_url") or "")
    if aid:
        out += [f"https://arxiv.org/html/{aid}v1",
                f"https://arxiv.org/html/{aid}",
                f"https://arxiv.org/pdf/{aid}"]
    for k in ("pdf_url", "landing"):
        v = row.get(k)
        if isinstance(v, str) and v.startswith("http") and v not in out:
            out.append(v)
    return out


def main(limit=None):
    inc = pd.read_csv(INC)
    oa = pd.read_csv(OA)
    tmp = OUT / "_tmp.pdf"
    log = []

    rows = list(oa.iterrows())[:limit]
    for idx, (_, row) in enumerate(rows, 1):
        n = int(row["n"])
        dest = OUT / f"{n:03d}.txt"
        if dest.exists() and len(dest.read_text(errors="ignore")) > MIN_CHARS:
            log.append({"n": n, "status": "cached", "chars": len(dest.read_text(errors='ignore')),
                        "url": "", "title": row["title"]})
            continue

        status, chars, used = "unreachable", 0, ""
        for url in routes_for(row):
            try:
                raw, ctype = get(url)
                text = (pdf_to_text(raw, tmp) if ("pdf" in ctype.lower() or url.endswith(".pdf"))
                        else html_to_text(raw))
                if len(text) >= MIN_CHARS:
                    dest.write_text(text)
                    status, chars, used = "ok", len(text), url
                    break
                status = "too_short"
            except Exception as e:
                status = f"err:{type(e).__name__}"
            time.sleep(0.4)

        log.append({"n": n, "status": status, "chars": chars, "url": used,
                    "title": row["title"]})
        print(f"[{idx:3d}/{len(rows)}] n={n:3d} {status:16s} {chars:7d}  "
              f"{str(row['title'])[:52]}", flush=True)

    df = pd.DataFrame(log)
    df.to_csv(OUT / "_retrieval_log.csv", index=False)
    ok = int((df.status.isin(["ok", "cached"])).sum())
    print(f"\nretrieved {ok}/{len(df)} full texts")
    print(df.status.str.replace(r"err:.*", "err", regex=True).value_counts().to_string())


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)
