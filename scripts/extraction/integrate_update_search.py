"""Integrate the studies of the update search (December 2026) into the synthesis data.

Reads the full-text coding of the update search and the records recovered by the
singular/plural keyword screen (Data/update_dec2026/coding.csv), their record
numbers (update_numbering.csv, n = 301..) and their OpenAlex metadata
(metadata_openalex.json), and upserts one row per report into:

  Data/synthesis/landscape.csv               every report (primary, secondary, companion)
  Data/quality/manual/scores.csv             every report
  Data/synthesis/_taxonomy_coded.csv         primary studies (framework columns are
                                             added by code_framework_v2.py --write)
  Data/extraction/stage6_coding.csv          primary studies
  Data/extraction/paper1_fulltext_profile.csv primary studies
  refs.bib                                   one entry per report, tagged "% record N [P|S]"

A companion report (a second report of a study already in the corpus) enters the
landscape, the quality scores and the bibliography only; its system is counted
once, under the study it describes (COMPANION_OF).

Idempotent: rows with n >= 301 are replaced on every run.

Run:  python3 scripts/extraction/integrate_update_search.py
"""
import csv
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UPD = ROOT / "Data/update_dec2026"
FIRST = 301

# report -> study it describes (record 319, RecAI, is the demonstration paper of InteRecAgent)
COMPANION_OF = {319: 79, 401: 399}   # 401 PaperPing demo describes the Social-RAG system (399)

DOMAIN = {"Tourism and POI": "Tourism and travel", "Food and dining": "Food"}
TYPE = {"article": "ARTICLE", "review": "ARTICLE", "conference-paper": "CONFERENCE PAPER",
        "preprint": "preprint"}
KIND = {"ARTICLE": "journal article", "CONFERENCE PAPER": "conference paper", "preprint": "preprint"}
DEPLOY = {"offline": "offline only", "simulation": "simulation only", "online_ab": "plus online A/B test",
          "production": "in production", "user_study": "plus user study", "conceptual": "no evaluation"}
STOP = {"a", "an", "the", "on", "of", "for", "in", "to", "and", "with", "when", "who", "are", "we", "from"}


def rows(path):
    return list(csv.DictReader(path.open(encoding="utf-8")))


def upsert(path, new, key="n"):
    old = rows(path)
    fields = list(old[0].keys())
    keep = [r for r in old if int(r[key]) < FIRST]
    out = keep + [{f: r.get(f, "") for f in fields} for r in new]
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(out)
    print(f"{path.relative_to(ROOT)}: {len(keep)} kept + {len(new)} update rows")


def learning_g(c):
    llm, rl = c["p_llm"] == "1", c["p_rl"] == "1"
    if c["opt_mechanism"] == "param":
        if llm and rl and c["id"] == "s56":
            return "SFT + RL"
        return "Reinforcement learning" if rl else ("Supervised fine-tuning" if llm else "Classical ML / DL")
    if c["opt_mechanism"] == "nonpar":
        return "Self-evolving"
    return "Prompting only" if llm else "Classical ML / DL"


def origin(rid):
    """Search that retrieved the record: c-ids come from the December core re-run on
    Scopus, Web of Science and IEEE Xplore; all other ids from the API update search."""
    return "core re-run (December 2026)" if rid.startswith("c") else "update search (December 2026)"


def ascii_(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


# author names that OpenAlex returns in a non-Latin script (romanised from the report itself)
NAME_FIX = {"贾双玉": "Jia, Shuangyu", "Tirth Lakhani Lakhani": "Lakhani, Tirth"}


def bib_name(display):
    if display in NAME_FIX:
        return NAME_FIX[display]
    parts = display.split()
    return display if len(parts) < 2 else f"{parts[-1]}, {' '.join(parts[:-1])}"


# readable keys where the first title word is generic; 305 is distinct from tau-Rec (record 14), same authors
KEY_OVERRIDE = {
    302: "wang2026agentcom", 303: "chen2026covemem", 305: "narasimhan2026taurecbooks", 307: "cong2026mmeacr",
    308: "shi2026ctv", 309: "hong2026markets", 310: "lakhani2026fiveagent", 311: "liao2026symbolicarf",
    312: "xu2026shapeyourfeed", 313: "fadurudeen2026dining", 324: "xia2026oear", 326: "yang2026agentr",
    328: "nguyen2026agas", 329: "zhang2026steps", 335: "abdollahpouri2026agenticweb",
    336: "neremzoiu2026explanations", 337: "liu2026acrs", 338: "yang2026sragent", 339: "yang2026prta",
    340: "bulychev2026hybridgraphrag", 341: "hu2026connacf", 342: "castro2026memorycrs", 343: "cheng2026llmagents",
    346: "yang2026qmix", 348: "nguyen2026ctu", 349: "patel2026eduagentrl", 350: "gupta2026tripplanner",
    352: "shi2026papo", 353: "gao2026longhorizon", 354: "bi2026haegeo", 355: "li2026icgagls",
    357: "he2026tgrevodag",
}
# OpenAlex author records corrected against the title page of the full text
AUTHORS_OVERRIDE = {
    338: ["Hanchen Yang", "Kaiwen Yang", "Junpeng Zhuang", "Yang He", "Keting Cen", "Bochao Liu", "Zhongbo Sun",
          "An Liu", "Zhongteng Han", "Chenyi Lei"],
}


def bib_key(m, title, used):
    last = re.sub(r"[^a-z]", "", ascii_(m["authors"][0]["name"].split()[-1]).lower()) or "anon"
    word = next((w for w in re.findall(r"[a-z0-9]+", ascii_(title).lower()) if w not in STOP), "x")
    k = f"{last}{m['year']}{word}"
    while k in used:
        k += "b"
    used.add(k)
    return k


def tex(s):
    s = s.replace("$τ$", r"$\tau$").replace("τ", r"$\tau$")
    return s.replace("&", r"\&").replace("%", r"\%").replace("_", r"\_")


def bib_entry(n, stratum, src, m, title, key):
    authors = " and ".join(tex(bib_name(a["name"])) for a in m["authors"]) or "{Anonymous}"
    b, doi = m["biblio"] or {}, m["doi"]
    pages = "--".join(p for p in (b.get("first_page"), b.get("last_page")) if p)
    head = f"% record {n} [{stratum}] -- {origin(src)}, {src}"
    f = [("author", authors), ("title", "{" + tex(title) + "}")]
    t = TYPE.get(m["type"], "preprint")
    if t == "preprint":
        ax = re.search(r"arxiv\.(\d{4}\.\d{4,5})", doi or "")
        kind = "misc"
        f += [("howpublished", f"arXiv preprint arXiv:{ax.group(1)}" if ax else "Preprint"), ("year", m["year"])]
        if ax:
            f += [("eprint", ax.group(1)), ("archivePrefix", "arXiv")]
    elif t == "ARTICLE":
        kind = "article"
        f += [("journal", tex(m["venue"])), ("volume", b.get("volume")), ("number", b.get("issue")),
              ("pages", pages), ("year", m["year"])]
    else:
        kind = "inproceedings"
        f += [("booktitle", tex(m["venue"] or "Findings of the Association for Computational Linguistics: AACL")),
              ("pages", pages), ("year", m["year"]), ("publisher", tex(m["publisher"] or ""))]
    f.append(("doi", doi))
    body = ",\n".join(f"  {k:<13} = {{{v}}}" if not str(v).startswith("{") else f"  {k:<13} = {v}"
                      for k, v in f if v)
    return f"{head}\n@{kind}{{{key},\n{body}\n}}\n"


def main():
    code = {r["id"]: r for r in rows(UPD / "coding.csv")}
    num = rows(UPD / "update_numbering.csv")
    meta = json.loads((UPD / "metadata_openalex.json").read_text(encoding="utf-8"))
    bib_path = ROOT / "refs.bib"
    bib = bib_path.read_text(encoding="utf-8")
    bib = re.split(r"\n% record 3\d\d \[", bib)[0].rstrip() + "\n"
    used = set(re.findall(r"@\w+\{([^,]+),", bib))

    land, qa, tax, s6, prof, entries = [], [], [], [], [], []
    for r in num:
        n, c, m = int(r["n"]), code[r["id"]], meta[r["n"]]
        if n in AUTHORS_OVERRIDE:
            m["authors"] = [{"name": a} for a in AUTHORS_OVERRIDE[n]]
        if r["title"].isupper():   # some indexes return titles in capitals
            r["title"] = m["oa_title"]
        r["title"] = r["title"].replace("$τ$", "τ")
        stratum = c["stratum"]
        typ = TYPE.get(m["type"], "preprint")
        venue = f"{m['venue'] or 'Findings of the Association for Computational Linguistics: AACL'} — {KIND[typ]}"
        companion = n in COMPANION_OF
        land.append({
            "n": n, "title": r["title"], "year": m["year"], "venue": venue, "type": typ,
            "category": stratum, "quality_score": c["quality_score"], "methodology": c["quality_note"],
            "evidence_type": "none (secondary)" if stratum == "S" else
                             f"{c['protocol']}; {DEPLOY.get(c['deployment'], c['deployment'])}",
            "uses_llm": c["substrate_llm"], "dataset": c["datasets"], "affiliation": "",
            "doi": m["doi"], "code": c["code"], "status": "reviewed", "extraction_depth": "targeted",
            "scope_decision": f"second report of study {COMPANION_OF[n]} (same system); counted once at study level"
                              if companion else ""})
        if stratum == "P":
            qa.append({"n": n, **{k: c[k] for k in ("QA2_evaluation", "QA3_dataset", "QA4_metrics", "QA5_code")},
                       "note": f"{c['short']} ({m['venue'] or 'Findings of AACL'}): {c['quality_note']}. "
                               f"{origin(r['id']).capitalize()}."})
        else:
            qa.append({"n": n, "QA2_evaluation": 0, "QA3_dataset": 0, "QA4_metrics": 0, "QA5_code": 0,
                       "note": f"{c['short']}: secondary study ({c['quality_note']}). {origin(r['id']).capitalize()}."})
        key = KEY_OVERRIDE.get(n) or bib_key(m, r["title"], used)
        used.add(key)
        entries.append(bib_entry(n, stratum, r["id"], m, r["title"], key))
        if stratum != "P" or companion:
            continue
        mem = c["memory_g"] or "None"
        control = c["control"]
        # role agents trained together with no fixed execution order or coordinator at run time
        if r["id"] in ("s18", "s46"):
            control = "Other / composite"
        tax.append({
            "n": n, "category": "P", "classified": "True", "agent_role": c["agent_role"],
            "topology": f"{control} / {c['instantiation']}", "memory": mem.lower(),
            "learning": learning_g(c), "evidence": f"{c['short']}: {c['flags']}. {origin(r['id']).capitalize()}, {r['id']}.",
            "Year": m["year"], "Type": typ, "control": control, "instantiation": c["instantiation"],
            "memory_g": mem, "learning_g": learning_g(c), "llm": c["substrate_llm"]})
        s6.append({"n": n, **{k: c[k] for k in ("deployment", "task", "pref_representation", "pref_elicitation",
                                                  "pref_update", "explanation")},
                   "flag": "", "rationale": c["flags"]})
        dom = ";".join(DOMAIN.get(d, d) for d in c["domain"].split(";"))
        prof.append({"n": n, "architecture": "Single-agent" if c["coord"] == "Single agent" else "Multi-agent",
                     **{k: c[f"p_{k}"] for k in ("llm", "rl", "rag", "reasoning", "planning", "tool_use",
                                                   "memory", "multi_turn", "explainability")},
                     "domain": dom})

    # core-pool records recovered by the singular/plural screen that did not enter the corpus
    land += [{"n": 359, "title": "ImpReSS: Designing and Evaluating a Lightweight Implicit Recommender System in Conversational Support Agents", "category": "EXCLUDE", "doi": "10.1145/3742413.3789151",
              "status": "reviewed", "extraction_depth": "exclusion note",
              "scope_decision": "EXCLUDED at full text (update integration, Dec 2026). Operative ground: AGENCY "
                                "condition (EC2); a single LLM pipeline with no agentic component."},
             {"n": 360, "title": "Integrating implicit desire fusion for proactive conversational recommendation "
                                 "systems with LLMs", "category": "NOT_RETRIEVED", "doi": "10.1016/j.inffus.2026.104373",
              "status": "reports not retrieved — PRISMA full-text stage", "extraction_depth": ""}]
    upsert(ROOT / "Data/synthesis/landscape.csv", land)
    upsert(ROOT / "Data/quality/manual/scores.csv", qa)
    upsert(ROOT / "Data/synthesis/_taxonomy_coded.csv", tax)
    upsert(ROOT / "Data/extraction/stage6_coding.csv", s6)
    upsert(ROOT / "Data/extraction/paper1_fulltext_profile.csv", prof)
    bib_path.write_text(bib + "\n" + "\n".join(entries), encoding="utf-8")
    print(f"refs.bib: {len(entries)} update entries")



if __name__ == "__main__":
    main()
