"""Normalise the uncontrolled `concepts:` vocabulary, recording every decision.

The tag vocabulary grew per-note and was never controlled: 345 distinct tags
over 607 instances, with case variants, plurals and synonyms sitting beside each
other. Counting before normalising produces confident wrong numbers.

Normalisation is an interpretive act, so it is written down rather than applied
in a one-off substitution. Three rules fire automatically (case, plural,
explicit synonym) and each is recorded per tag with its reason. A fourth
category is recorded but deliberately *not* applied: pairs that look like
spelling variants but name different ideas. Those near-collisions are the first
evidence for the polysemy the concept map exists to document, and collapsing
them would erase distinctions the review's argument depends on.

Output: Data/synthesis/concept_vocab_map.csv
"""
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LANDSCAPE = ROOT / "Data/synthesis/landscape.csv"
OUT = ROOT / "Data/synthesis/concept_vocab_map.csv"

# Rule 3 --- synonyms judged to name the same idea. Each is a judgement, not a
# typo correction, so each carries its reason.
SYNONYMS = {
    "multi_agent_systems": ("multi_agent",
        "same idea, different phrasing; the RL variant multi_agent_rl is NOT folded in"),
    "evaluation_metrics": ("evaluation",
        "a metric tag and an evaluation tag were used interchangeably across notes"),
    "coordination": ("agent_coordination",
        "bare form used where the qualified form was meant; no non-agent coordination in corpus"),
    "deployed_system": ("industrial_deployment",
        "both tag the same six deployment papers"),
    "tool_integration": ("tool_use",
        "judgement call: no note uses them contrastively"),
}

# Rule 4 --- near-collisions kept apart. Not applied; recorded as findings.
REFUSALS = {
    "user_agency": ("user_agent",
        "DIFFERENT IDEA: human control over the system, not an agent representing a user"),
    "multi_agent_rl": ("multi_agent",
        "DIFFERENT LINEAGE: folding it would erase the two-traditions distinction in section 4"),
    "agent_recommendation": ("agentic_recommendation",
        "DIFFERENT TASK: recommending agents as items, the boundary case section 4 sets aside"),
    "tool_recommendation": ("tool_use",
        "DIFFERENT TASK: tools as the recommended item, not tools used by the agent"),
    "prompt_optimization": ("prompt_engineering",
        "DIFFERENT METHOD: automated search over prompts, not hand authoring"),
    "multimodal_llm": ("multimodal",
        "DIFFERENT OBJECT: a model class, not a property of the data"),
    "security": ("safety",
        "DIFFERENT CONCERN: adversarial resistance, not harm avoidance"),
}


def raw_tags():
    tags = Counter()
    per_note = {}
    for r in csv.DictReader(LANDSCAPE.open(encoding="utf-8")):
        got = []
        for t in r["concepts_raw"].split(";"):
            t = t.strip().strip("'\"")
            if t:
                tags[t] += 1
                got.append(t)
        per_note[int(r["n"])] = got
    return tags, per_note


def normalise(tags):
    """Return raw -> (normalised, rule, reason) for every tag in the vocabulary."""
    lowered = {t: t.lower() for t in tags}
    vocab = set(lowered.values())
    out = {}

    for t in tags:
        low = lowered[t]
        if low != t and low in vocab:
            out[t] = (low, "case", f"case variant of {low}")
            continue

        if t in SYNONYMS:
            tgt, why = SYNONYMS[t]
            out[t] = (tgt, "synonym", why)
            continue

        # plural only where the singular is itself attested; a blanket rule
        # would invent targets that no note ever used
        if low.endswith("s") and low[:-1] in vocab and low[:-1] not in SYNONYMS:
            out[t] = (low[:-1], "plural", f"plural of attested tag {low[:-1]}")
            continue
        if low.endswith("ies") and low[:-3] + "y" in vocab:
            out[t] = (low[:-3] + "y", "plural", f"plural of attested tag {low[:-3]}y")
            continue

        if t in REFUSALS:
            near, why = REFUSALS[t]
            out[t] = (low, "kept-apart", f"near-collision with '{near}' -- {why}")
            continue

        out[t] = (low, "identity", "")
    return out


def main():
    tags, per_note = raw_tags()
    mapping = normalise(tags)

    norm_counts = Counter()
    for t, n in tags.items():
        norm_counts[mapping[t][0]] += n

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["raw_tag", "raw_n", "normalised", "rule", "reason"])
        for t, n in sorted(tags.items(), key=lambda kv: (-kv[1], kv[0])):
            norm, rule, why = mapping[t]
            w.writerow([t, n, norm, rule, why])

    changed = {t: v for t, v in mapping.items() if v[0] != t}
    print(f"wrote {OUT.relative_to(ROOT)}")
    print(f"  raw tags {len(tags)} over {sum(tags.values())} instances")
    print(f"  normalised vocabulary {len(norm_counts)}  "
          f"({len(changed)} tags rewritten)")

    print("\nrewrites")
    for t, (norm, rule, why) in sorted(changed.items(), key=lambda kv: kv[1][1]):
        print(f"  [{rule:8s}] {t:26s} -> {norm}")

    print("\nkept apart (recorded, not merged)")
    for t in sorted(REFUSALS):
        if t in mapping:
            near, why = REFUSALS[t]
            print(f"  {t:22s} vs {near:24s} {tags[t]:2d}x  {why.split(':')[0]}")

    print("\ntop normalised concepts")
    for v, n in norm_counts.most_common(20):
        print(f"  {n:3d}  {v}")

    singletons = sum(1 for v in norm_counts.values() if v == 1)
    print(f"\nlong tail: {singletons} of {len(norm_counts)} normalised concepts "
          f"appear once ({100*singletons/len(norm_counts):.0f}%)")


if __name__ == "__main__":
    main()
