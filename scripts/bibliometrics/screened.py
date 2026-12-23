"""The screened records, for every figure and statistic drawn over them.

Data/prisma/screened_records.csv is written by
scripts/preprocessing/build_screened_records.py from the latest search data, and the
reported count is PRISMA "Records screened" (Data/prisma/paper1_prisma_numbers.csv).
The two can differ by a record or two (see the builder), so

  * shares are labelled only at a precision the difference cannot change,
    whichever category the missing records belong to (share_label checks every
    label it writes);
  * counts by year close on the PRISMA count: the records the file lacks are
    update records, all published in 2026 (year_counts).
"""
from __future__ import annotations
import collections
import csv
import io

SCREENED = "Data/prisma/screened_records.csv"
PRISMA = "Data/prisma/paper1_prisma_numbers.csv"
UPDATE_YEAR = "2026"


def load() -> list[dict]:
    with io.open(SCREENED, encoding="utf-8", errors="replace", newline="") as fh:
        return list(csv.DictReader(fh))


def prisma_count() -> int:
    with io.open(PRISMA, encoding="utf-8") as fh:
        return int(next(r["Count"] for r in csv.DictReader(fh) if r["Step"] == "Records screened"))


def unresolved(rows: list[dict]) -> int:
    """Records counted by PRISMA but not in the file (negative if the file has more)."""
    return prisma_count() - len(rows)


def year_counts(rows: list[dict]) -> collections.Counter:
    """Records by year, closed on the PRISMA count (update records are all from 2026)."""
    c = collections.Counter(r["PY"].strip()[:4] for r in rows if r["PY"].strip()[:4].isdigit())
    assert sum(c.values()) == len(rows), "record without a year"
    c[UPDATE_YEAR] += unresolved(rows)
    assert sum(c.values()) == prisma_count()
    return c


def share_label(c: int, n: int, digits: int = 0) -> str:
    """Share of c in the n records drawn, rounded to `digits`. Stops unless the label
    also holds for the PRISMA count, whichever category the records by which the two
    differ belong to (at least one record either way)."""
    fmt = lambda v: f"{v:.{digits}f}"
    lab = fmt(100 * c / n)
    N = prisma_count()
    slack = max(1, abs(N - n))
    alt = {fmt(100 * max(c + a, 0) / N) for a in range(-slack, slack + 1)}
    assert alt == {lab}, f"share label {lab}% not robust ({c} of {n})"
    return lab
