"""Number the reports included through the corrected keyword rule (decision D4) and
the reinforcement-learning update search (decision D6), December 2026, and fetch
their OpenAlex metadata.

1. Exports the screening workbooks to CSV, so that the PRISMA rebuild reads plain files:
     Data/rule_patch_dec2026/title_abstract_decisions.csv   one row per screened record
     Data/rule_patch_dec2026/fulltext_decisions.csv         one row per report sought
     Data/rule_patch_dec2026/changed_decisions.csv          corpus studies excluded under
                                                            the revised criteria (D1, D2)
2. Appends the included reports to Data/update_dec2026/update_numbering.csv
   (n = 432..) and one entry per new n to metadata_openalex.json. Records already
   numbered are kept, so the script can be re-run.

Document type and venue follow the database record of the screened pool where it
exists, since OpenAlex labels most proceedings papers as articles.

Run:  python3 -I scripts/extraction/number_rule_patch_records.py
"""
import csv
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/preprocessing"))
from sensitivity_rl_search import norm_title  # noqa: E402

csv.field_size_limit(10**9)
UPD = ROOT / "Data/update_dec2026"
RP = ROOT / "Data/rule_patch_dec2026"
FIRST_NEW = 432
UA = {"User-Agent": "Mozilla/5.0 (systematic-review metadata; academic research)"}
TA_REASON = {"EC1": "not_recommender", "EC2": "not_agentic", "EC3": "editorial", "EC4": "retracted",
             "EC5": "outside_window"}
FT_REASON = {"EC1": "not_recommender", "EC2": "not_agentic", "EC3": "wrong_document_type"}
# published versions recorded by the source database under the preprint's DOI, and records
# whose database type is missing or wrong
TYPE_OVERRIDE = {"P079": "conference-paper", "P089": "conference-paper", "P180": "conference-paper",
                 "P198": "article", "P188": "preprint", "P206": "preprint"}


def rows(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


def write(p, fields, data):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(data)


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
        return json.loads(r.read())


def words(s):
    return set(re.findall(r"[a-z0-9]{4,}", (s or "").lower()))


def openalex(doi, title):
    if doi:
        try:
            return get("https://api.openalex.org/works/doi:" + urllib.parse.quote(doi))
        except Exception:
            pass
    q = urllib.parse.quote(re.sub(r"[^\w\s-]", " ", title)[:200])
    res = get(f"https://api.openalex.org/works?search={q}&per-page=5").get("results", [])
    tw = words(title)
    for w in res:
        if tw and len(tw & words(w.get("title"))) / len(tw) >= 0.85:
            return w
    return None


def doc_type(dt, so):
    dt, so = (dt or "").lower(), (so or "").lower()
    if "conference" in dt or "proceeding" in dt:
        return "conference-paper"
    if "preprint" in dt or "arxiv" in so or not so:
        return "preprint"
    return "article"


def export_decisions():
    ws = load_workbook(RP / "screening_sheet.xlsx", read_only=True)["Screening"]
    ta = []
    for r in list(ws.iter_rows(values_only=True))[1:]:
        if not r[0]:
            continue
        dec = r[8]
        reason = TA_REASON.get(r[9], "") if dec == "exclude" else ""
        if dec == "exclude" and not r[9]:
            reason = "duplicate"          # P084: second record of a work already included
        ta.append({"id": r[0], "origin": r[1], "source": r[2], "year": r[3], "title": r[4], "doi": r[7] or "",
                   "decision": "exclude" if dec == "exclude" else "sought", "reason": reason,
                   "user_decision": dec, "note": r[10] or ""})
    write(RP / "title_abstract_decisions.csv",
          ["id", "origin", "source", "year", "title", "doi", "decision", "reason", "user_decision", "note"], ta)

    ws = load_workbook(RP / "fulltext_decisions.xlsx", read_only=True)["FullText"]
    ft = []
    tad = {r["id"]: r for r in ta}
    for r in list(ws.iter_rows(values_only=True))[1:]:
        if not r[0]:
            continue
        dec = {"not retrieved": "not_retrieved"}.get(r[7], r[7])
        # title and DOI as screened (the workbook shortens a few titles)
        ft.append({"id": r[0], "title": tad[r[0]]["title"], "doi": tad[r[0]]["doi"] or r[2] or "",
                   "fulltext": "not_retrieved" if dec == "not_retrieved" else "available",
                   "decision": dec, "reason": FT_REASON.get(r[5], "") if dec == "exclude" else "",
                   "stratum": {"primary": "P", "secondary": "S"}.get(r[9] or "", ""),
                   "note": r[6] or "", "decided_by": r[10] or ""})
    write(RP / "fulltext_decisions.csv",
          ["id", "title", "doi", "fulltext", "decision", "reason", "stratum", "note", "decided_by"], ft)

    ws = load_workbook(RP / "supervisor_verification.xlsx", read_only=True)["Changed decisions"]
    ch = [{"n": r[0], "key": r[1], "title": r[2], "decision": "exclude",
           "reason": FT_REASON[r[5]], "criterion": r[5], "justification": r[6],
           "decision_ref": "D1" if r[5] == "EC2" else "D2"}
          for r in list(ws.iter_rows(values_only=True))[1:] if r and r[0]]
    write(RP / "changed_decisions.csv",
          ["n", "key", "title", "decision", "reason", "criterion", "justification", "decision_ref"], ch)
    print(f"exported {len(ta)} title/abstract, {len(ft)} full-text and {len(ch)} changed decisions")
    return ta, ft


def main():
    ta, ft = export_decisions()
    code = {r["id"]: r for r in rows(RP / "coding.csv")}
    num = rows(UPD / "update_numbering.csv")
    have = {r["id"] for r in num}
    meta = json.loads((UPD / "metadata_openalex.json").read_text(encoding="utf-8"))

    rec = {}
    for f in (ROOT / "Data/prisma/merged_pool_december.csv", UPD / "update_api_records.csv",
              ROOT / "Data/update_dec2026_rl/new_records.csv"):
        for r in rows(f):
            for k in ((r.get("DI") or "").strip().lower(), norm_title(r.get("TI") or "")):
                if k:
                    rec.setdefault(k, r)
    taid = {r["id"]: r for r in ta}

    n = max([int(r["n"]) for r in num] + [FIRST_NEW - 1])
    todo = [r for r in ft if r["decision"] == "include" and r["id"] not in have]
    for r in todo:
        i, title, doi = r["id"], r["title"], r["doi"]
        src = rec.get(doi.lower()) or rec.get(norm_title(title)) or {}
        n += 1
        w = openalex(doi, title)
        time.sleep(0.2)
        loc = (w or {}).get("primary_location") or {}
        osrc = loc.get("source") or {}
        b = (w or {}).get("biblio") or {}
        venue = src.get("SO") or osrc.get("display_name") or ""
        if venue.lower().startswith("arxiv"):
            venue = "arXiv"
        typ = TYPE_OVERRIDE.get(i) or doc_type(src.get("DT"), venue)
        doi = doi or ((w or {}).get("doi") or "").replace("https://doi.org/", "") or ""
        meta[str(n)] = {
            "id": i, "oa_title": (w or {}).get("title") or title,
            "year": (w or {}).get("publication_year") or int(src.get("PY") or taid[i]["year"] or 2026),
            "date": (w or {}).get("publication_date"), "type": typ,
            "venue": venue or None, "publisher": osrc.get("host_organization_name"),
            "biblio": {k: b.get(k) for k in ("volume", "issue", "first_page", "last_page")},
            "doi": doi or None,
            "authors": [{"name": a["author"]["display_name"],
                         "inst": [x["display_name"] for x in a.get("institutions", [])],
                         "country": a.get("countries", [])} for a in (w or {}).get("authorships", [])]}
        num.append({"n": n, "id": i, "short": code[i]["short"], "doi": doi, "title": title, "venue": venue})
        print(f"{n} {i} {'OK ' if w else 'NO-OA'} {typ:16s} {len(meta[str(n)]['authors']):2d} authors  "
              f"{meta[str(n)]['year']}  {title[:55]}")

    ftid = {r["id"]: r for r in ft}
    for r in num:                     # keep title and DOI in step with the screening record
        if r["id"] in ftid:
            r["title"] = ftid[r["id"]]["title"]
            r["doi"] = ftid[r["id"]]["doi"] or r["doi"]
    write(UPD / "update_numbering.csv", ["n", "id", "short", "doi", "title", "venue"], num)
    (UPD / "metadata_openalex.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"numbered {len(todo)} reports; last n = {n}")


if __name__ == "__main__":
    main()
