"""Cross-lineage citation test, restricted to pairs in which citing was possible.

Section 3.2 reports how many classified systems of one lineage cite any system of
the other. A system can only cite work that appeared before it, so this script
counts, for each citing system with an indexed reference list, the systems of the
other lineage published strictly earlier (OpenAlex publication_date), and reports:

  * citing systems that had at least one earlier system of the other lineage to cite;
  * how many of those cite at least one;
  * possible citing pairs and realised citing pairs.

Run:  python3 -I scripts/bibliometrics/citation_lineage_dated.py
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    inc = [json.loads(line) for line in open(ROOT / "Data/openalex/included.jsonl", encoding="utf-8")]
    tax = {r["n"]: r for r in csv.DictReader(open(ROOT / "Data/synthesis/_taxonomy_coded.csv"))
           if r["classified"] == "True"}
    lineage = {r: ("LM" if tax[r]["llm"] == "True" else "non-LM") for r in tax}
    work = {x["record"]: x["work"] for x in inc if x["record"] in lineage}
    wid = {w["id"]: r for r, w in work.items()}
    date = {r: w.get("publication_date") or f"{w['publication_year']}-12-31" for r, w in work.items()}
    refs = {r: {wid[x] for x in w.get("referenced_works", []) if x in wid} for r, w in work.items()}
    has_refs = {r for r, w in work.items() if w.get("referenced_works")}

    for src, dst in (("LM", "non-LM"), ("non-LM", "LM")):
        citing = [r for r in has_refs if lineage[r] == src]
        targets = [r for r in work if lineage[r] == dst]
        eligible, citers, possible, realised = 0, 0, 0, 0
        for r in citing:
            earlier = {t for t in targets if date[t] < date[r]}
            if not earlier:
                continue
            eligible += 1
            possible += len(earlier)
            hit = refs[r] & earlier
            realised += len(hit)
            citers += bool(hit)
        print(f"{src} -> {dst}: {len(citing)} citing systems with reference lists; "
              f"{eligible} had an earlier {dst} system to cite; {citers} cite at least one; "
              f"pairs possible {possible}, realised {realised} "
              f"({100 * realised / possible if possible else 0:.2f}%)")
        same = [t for t in work if lineage[t] == src]
        possible_s, realised_s = 0, 0
        for r in citing:
            earlier = {t for t in same if t != r and date[t] < date[r]}
            possible_s += len(earlier)
            realised_s += len(refs[r] & earlier)
        print(f"   within {src}: pairs possible {possible_s}, realised {realised_s} "
              f"({100 * realised_s / possible_s if possible_s else 0:.2f}%)")


if __name__ == "__main__":
    main()
