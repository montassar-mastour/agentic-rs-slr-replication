"""Corrected agentic axis of the keyword screen (decision D4, Dec 2026).

The original agentic axis (sensitivity_rl_search.AXES_FIRST["agentic"]) matched agent
vocabulary only in fixed phrases, so records that describe their system as
"LLM agents", "LLM-based agents", "language-model agents", "agents", "MARL" or "an agent framework"
were removed by the automatic keyword screen. The corrected axis adds those
forms; the singular "agent" alone is not added, since in the reinforcement-
learning literature it usually denotes a single policy, which the review treats
as a conventional recommender (IC2/EC2).

This script lists every record of the screened pool that passes the corrected
rule but failed the original one, together with the new records of the
reinforcement-learning update search (Data/update_dec2026_rl) that pass the
corrected rule, and writes a screening workbook.

Outputs (Data/rule_patch_dec2026/):
  newly_captured.csv     records to screen, with origin and axis flags
  screening_sheet.xlsx   the same records as a title/abstract screening sheet

Run:  python3 -I scripts/preprocessing/agentic_axis_patch.py
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sensitivity_rl_search import ADDED_AGENTIC, AXES, AXES_FIRST, norm_title  # noqa: E402

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(HERE))
J = lambda *p: os.path.join(ROOT, *p)  # noqa: E731
OUT = J("Data", "rule_patch_dec2026")
os.makedirs(OUT, exist_ok=True)

# the corrected rule (AXES) and the rule as first executed (AXES_FIRST) now live in
# sensitivity_rl_search.py; ADDED_AGENTIC lists the forms the correction adds
RX_OLD = {a: re.compile(r"\b(" + "|".join(t) + r")s?\b") for a, t in AXES_FIRST.items()}
RX_NEW = {a: re.compile(r"\b(" + "|".join(t) + r")s?\b") for a, t in AXES.items()}


def passes(rx, r):
    text = " ".join([r.get("TI") or "", r.get("AB") or "", r.get("DE") or ""]).lower()
    f = {a: bool(x.search(text)) for a, x in rx.items()}
    return f["rs_core"] and f["agentic"] and (f["technique"] or f["explainability"])


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main():
    pool = read(J("Data", "prisma", "merged_pool_december.csv"))
    for r in pool:
        r["origin"] = "pool"
    keys = {(r["DI"] or "").strip().lower() for r in pool if (r["DI"] or "").strip()}
    titles = {norm_title(r["TI"]) for r in pool}
    upd = []
    for r in read(J("Data", "update_dec2026", "update_api_records.csv")):
        d, t = (r["DI"] or "").strip().lower(), norm_title(r["TI"])
        if (d and d in keys) or t in titles:
            continue
        keys.add(d) if d else None
        titles.add(t)
        r["origin"] = "update (first block)"
        upd.append(r)
    screened = pool + upd
    newly = [r for r in screened if passes(RX_NEW, r) and not passes(RX_OLD, r)]

    rl_path = J("Data", "update_dec2026_rl", "new_records.csv")
    rl = read(rl_path) if os.path.exists(rl_path) else []
    rl_cand = []
    for r in rl:
        d, t = (r["DI"] or "").strip().lower(), norm_title(r["TI"])
        if (d and d in keys) or t in titles or not passes(RX_NEW, r):
            continue
        r["origin"] = "update (second block)"
        rl_cand.append(r)

    rows, seen = [], set()
    for r in newly + rl_cand:                    # one row per title (preprint and published version)
        t = norm_title(r["TI"])
        if t not in seen:
            seen.add(t)
            rows.append(r)
    print(f"screened records (pool + first-block update): {len(screened)}")
    print(f"  pass original rule:  {sum(passes(RX_OLD, r) for r in screened)}")
    print(f"  pass corrected rule: {sum(passes(RX_NEW, r) for r in screened)}")
    print(f"  newly captured:      {len(newly)}")
    print(f"second-block update records: {len(rl)}; passing corrected rule: {len(rl_cand)}")
    print(f"records to screen: {len(rows)}")

    fields = ["id", "origin", "SOURCE_DB", "PY", "TI", "AB", "DE", "DI"]
    for i, r in enumerate(rows, 1):
        r["id"] = f"P{i:03d}"
    with open(os.path.join(OUT, "newly_captured.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    wb = Workbook()
    ins = wb.active
    ins.title = "Instructions"
    for line in [
        "Title/abstract screening of records captured by the corrected keyword rule (decision D4).",
        "",
        "Decision: include = goes to full text; exclude = stop here; unsure = goes to full text.",
        "Reason (for exclude): EC1 not a recommendation task (items recommended to users);",
        "  EC2 no agentic component: several agents must divide the recommendation decision, or a",
        "  single agent must choose its own actions at run time beyond producing the ranking",
        "  (tool use, retrieval, querying the user, multi-step planning). A fixed retrieve-then-",
        "  generate pipeline, or a single RL policy whose only action is the ranked list, is EC2;",
        "  EC3 editorial/didactic; EC4 retracted; EC5 outside 2021-2026 or not English.",
        "Secondary studies (surveys, reviews, position papers) that meet IC1-IC2: include, and write",
        "  'secondary' in the notes.",
        "LLM user simulators, benchmarks and attacks on recommenders are recommendation-task",
        "  instruments: include if they are agentic in the sense above.",
    ]:
        ins.append([line])
    ins.column_dimensions["A"].width = 110
    ws = wb.create_sheet("Screening")
    head = ["id", "origin", "source", "year", "title", "abstract", "keywords", "doi",
            "decision", "reason", "notes"]
    ws.append(head)
    for r in rows:
        ws.append([r["id"], r["origin"], r["SOURCE_DB"], r["PY"], r["TI"], r["AB"], r["DE"], r["DI"],
                   "", "", ""])
    widths = [7, 20, 15, 6, 45, 90, 25, 20, 11, 9, 30]
    for col, wdt in zip("ABCDEFGHIJK", widths):
        ws.column_dimensions[col].width = wdt
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DDDDDD")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    dv1 = DataValidation(type="list", formula1='"include,exclude,unsure"', allow_blank=True)
    dv2 = DataValidation(type="list", formula1='"EC1,EC2,EC3,EC4,EC5"', allow_blank=True)
    ws.add_data_validation(dv1)
    ws.add_data_validation(dv2)
    dv1.add(f"I2:I{len(rows) + 1}")
    dv2.add(f"J2:J{len(rows) + 1}")
    ws.freeze_panes = "E2"
    wb.save(os.path.join(OUT, "screening_sheet.xlsx"))
    print(f"wrote {os.path.relpath(os.path.join(OUT, 'screening_sheet.xlsx'), ROOT)}")


if __name__ == "__main__":
    main()
