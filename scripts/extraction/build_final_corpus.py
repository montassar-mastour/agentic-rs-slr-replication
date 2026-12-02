"""Apply the post-hoc eligibility audit and emit the final included corpus.

Inputs : Data/prisma/paper1_screening_triaged.xlsx      (screening decisions)
         Data/prisma/paper1_screening_corrections.csv   (audit reversals)
Output : Data/prisma/paper1_included_final.csv          (corrected corpus)
         Data/prisma/paper1_exclusion_reasons_final.csv (reason counts)

The source workbook is never modified. Corrections are applied here so the
audit stays visible and the whole chain remains re-executable.
"""
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Data/prisma/paper1_screening_triaged.xlsx"
CORR = ROOT / "Data/prisma/paper1_screening_corrections.csv"
OUT = ROOT / "Data/prisma"


def build():
    d = pd.read_excel(SRC, sheet_name="Screening")
    corr = pd.read_csv(CORR)

    d["Decision_final"] = d["Decision"]
    d["Reason_final"] = d["Exclusion Reason"]
    # clear reasons attached to included records (stale annotations)
    d.loc[d["Decision"] == "include", "Reason_final"] = pd.NA

    for _, c in corr.iterrows():
        m = d["#"] == c["row"]
        if not m.any():
            raise SystemExit(f"correction targets missing row #{c['row']}")
        if d.loc[m, "Decision"].iloc[0] != c["original_decision"]:
            raise SystemExit(f"row #{c['row']}: original decision does not match")
        # exclude -> exclude is a reason reclassification, not a status change;
        # used when a reason code stops being valid under revised criteria.
        d.loc[m, "Decision_final"] = c["corrected_decision"]
        d.loc[m, "Reason_final"] = c["corrected_reason"]

    inc = d[d["Decision_final"] == "include"].copy().reset_index(drop=True)
    exc = d[d["Decision_final"] == "exclude"]

    inc.to_csv(OUT / "paper1_included_final.csv", index=False)
    reasons = (exc["Reason_final"].value_counts()
               .rename_axis("exclusion_reason").reset_index(name="n"))
    reasons.to_csv(OUT / "paper1_exclusion_reasons_final.csv", index=False)

    print(f"candidates screened      : {len(d)}")
    print(f"corrections applied      : {len(corr)}")
    print(f"included (was {(d['Decision']=='include').sum()})       : {len(inc)}")
    print(f"excluded (was {(d['Decision']=='exclude').sum()})        : {len(exc)}")
    assert len(inc) + len(exc) == len(d)
    assert reasons["n"].sum() == len(exc), "exclusion reasons must sum to exclusions"
    print("\nexclusion reasons:")
    for _, r in reasons.iterrows():
        print(f"  {r['exclusion_reason']:24s} {r['n']:3d}")
    return inc


if __name__ == "__main__":
    build()
