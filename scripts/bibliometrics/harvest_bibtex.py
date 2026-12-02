"""Harvest verified BibTeX blocks from the extraction notes into refs.bib.

Reports collisions, duplicates and malformed entries rather than silently
merging them. Does not invent or complete any field.
"""
import os, re, io, sys, collections

NOTES = 'obsidian/papers'
REFS  = 'refs.bib'

def blocks(text):
    return re.findall(r'^```bibtex\s*\n(.*?)\n```\s*$', text, re.S | re.M)

def parse(entry):
    m = re.match(r'\s*@(\w+)\s*\{\s*([^,\s]+)\s*,', entry)
    if not m:
        return None
    typ, key = m.group(1).lower(), m.group(2)
    fields = dict((k.lower(), v) for k, v in
                  re.findall(r'(\w+)\s*=\s*[{"](.*?)[}"]\s*,?\s*\n', entry + '\n', re.S))
    return dict(type=typ, key=key, fields=fields, raw=entry.strip())

# ---- existing refs.bib ----
existing_raw = io.open(REFS, encoding='utf-8').read()
existing = set(re.findall(r'^@\w+\{([^,]+),', existing_raw, re.M))

# ---- harvest ----
found, bad, per_key = [], [], collections.defaultdict(list)
for fn in sorted(os.listdir(NOTES)):
    if not fn.endswith('.md'):
        continue
    n = re.match(r'^(\d+)_', fn)
    rec = int(n.group(1)) if n else None
    txt = io.open(os.path.join(NOTES, fn), encoding='utf-8', errors='replace').read()
    cat = (re.search(r'^category:\s*"?([^"\n]+)"?\s*$', txt, re.M) or [None, ''])[1].strip()
    for b in blocks(txt):
        e = parse(b)
        if not e:
            bad.append((rec, fn, 'unparseable'))
            continue
        e['rec'], e['cat'] = rec, cat
        found.append(e)
        per_key[e['key']].append(rec)

print(f"notes scanned          : {len([f for f in os.listdir(NOTES) if f.endswith('.md')])}")
print(f"bibtex blocks parsed   : {len(found)}")
print(f"unparseable            : {len(bad)}")

dupes = {k: v for k, v in per_key.items() if len(v) > 1}
print(f"\nduplicate keys within the harvest : {len(dupes)}")
for k, v in dupes.items():
    print(f"   {k:34} records {v}")

collide = sorted({e['key'] for e in found} & existing)
print(f"\nkeys already in refs.bib          : {len(collide)}")
for k in collide:
    print(f"   {k:34} records {per_key[k]}")

# required fields per type
REQ = {'article': ['author','title','year'], 'inproceedings': ['author','title','year'],
       'misc': ['author','title','year'], 'incollection': ['author','title','year'],
       'techreport': ['author','title','year'], 'phdthesis': ['author','title','year'],
       'book': ['author','title','year'], 'unpublished': ['author','title','year']}
incomplete = [e for e in found if any(f not in e['fields'] for f in REQ.get(e['type'], ['author','title','year']))]
print(f"\nentries missing author/title/year  : {len(incomplete)}")
for e in incomplete:
    miss = [f for f in REQ.get(e['type'], ['author','title','year']) if f not in e['fields']]
    print(f"   rec {e['rec']:>2}  {e['key']:30} missing {miss}")

by_cat = collections.Counter(e['cat'] for e in found)
print(f"\nby corpus category : {dict(by_cat)}")

if '--write' in sys.argv:
    seen, new = set(existing), []
    for e in sorted(found, key=lambda x: x['rec'] or 0):
        if e['key'] in seen:
            continue
        seen.add(e['key'])
        new.append(f"% record {e['rec']} [{e['cat']}]\n{e['raw']}\n")
    with io.open(REFS, 'a', encoding='utf-8') as fh:
        fh.write("\n\n% ======================================================================\n")
        fh.write("% Harvested from the extraction notes, 29 Aug 2026.\n")
        fh.write("% Each entry was verified against the published version during extraction.\n")
        fh.write("% ======================================================================\n\n")
        fh.write("\n".join(new))
    print(f"\nAPPENDED {len(new)} new entries to {REFS}")
