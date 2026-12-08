"""Number the reports included from the December core re-run (Scopus, Web of Science,
IEEE Xplore) and the three reports of the API update search assessed after their
retrieval (s01, s02, s37), the reports surfaced by the rebuild of the core pool
from the December exports (rebuild_*.csv, ids m..), and fetch their OpenAlex metadata.

Appends to Data/update_dec2026/update_numbering.csv (n = 361..; 359 and 360 are
taken by the excluded and not-retrieved records of the earlier integration) and
adds one entry per new n to metadata_openalex.json. Records already numbered are
kept, so the script can be re-run as further reports are assessed.

Document type follows the database record (Scopus/IEEE document type), since
OpenAlex labels most proceedings papers as articles.

Run:  python3 -I scripts/extraction/number_core3_records.py
"""
import csv
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UPD = ROOT / "Data/update_dec2026"
FIRST_NEW = 361
UA = {"User-Agent": "Mozilla/5.0 (systematic-review metadata; academic research)"}
LATE_UPDATE = ["s01", "s02", "s37"]          # update-search reports assessed after retrieval


def rows(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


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


def doc_type(dt):
    dt = (dt or "").lower()
    if "conference" in dt or "proceeding" in dt or dt.startswith("ieee conf"):
        return "conference-paper"
    if "preprint" in dt:
        return "preprint"
    return "article"


def main():
    code = {r["id"]: r for r in rows(UPD / "coding.csv")}
    num = rows(UPD / "update_numbering.csv")
    have = {r["id"] for r in num}
    meta = json.loads((UPD / "metadata_openalex.json").read_text(encoding="utf-8"))

    ta = {r["id"]: r for r in rows(UPD / "core3_ta_screening.csv")}
    ft_old = {r["id"]: r for r in rows(UPD / "fulltext_decisions.csv")}
    ft_new = rows(UPD / "core3_fulltext_decisions.csv")
    # records surfaced when the core pool was rebuilt from the December exports
    ta.update({r["id"]: r for r in rows(UPD / "rebuild_ta_screening.csv")})
    ft_new += rows(UPD / "rebuild_fulltext_decisions.csv")
    todo = [(i, ft_old[i]["title"], ft_old[i]["doi"], ft_old[i]["venue"], "conference-paper")
            for i in LATE_UPDATE if i not in have]
    todo += [(r["id"], r["title"], r["doi"], ta[r["id"]]["venue"], doc_type(ta[r["id"]]["document_type"]))
             for r in ft_new if r["decision"] == "include" and r["id"] not in have]

    n = max([int(r["n"]) for r in num] + [FIRST_NEW - 1])
    for i, title, doi, venue, typ in todo:
        n += 1
        w = openalex(doi, title)
        time.sleep(0.2)
        loc = (w or {}).get("primary_location") or {}
        src = loc.get("source") or {}
        b = (w or {}).get("biblio") or {}
        meta[str(n)] = {
            "id": i, "oa_title": (w or {}).get("title") or title,
            "year": (w or {}).get("publication_year") or int(ta.get(i, {}).get("year") or 2026),
            "date": (w or {}).get("publication_date"), "type": typ,
            "venue": venue or src.get("display_name"), "publisher": src.get("host_organization_name"),
            "biblio": {k: b.get(k) for k in ("volume", "issue", "first_page", "last_page")},
            "doi": doi or ((w or {}).get("doi") or "").replace("https://doi.org/", "") or None,
            "authors": [{"name": a["author"]["display_name"],
                         "inst": [x["display_name"] for x in a.get("institutions", [])],
                         "country": a.get("countries", [])} for a in (w or {}).get("authorships", [])]}
        num.append({"n": n, "id": i, "short": code[i]["short"], "doi": doi, "title": title, "venue": venue})
        print(f"{n} {i} {'OK ' if w else 'NO-OA'} {len(meta[str(n)]['authors'])} authors  {title[:60]}")

    with open(UPD / "update_numbering.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=["n", "id", "short", "doi", "title", "venue"])
        wr.writeheader()
        wr.writerows(num)
    (UPD / "metadata_openalex.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"numbered {len(todo)} reports; last n = {n}")


if __name__ == "__main__":
    main()
