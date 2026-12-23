"""Author, affiliation, citation and reference statistics from the OpenAlex
enrichment (run openalex_enrich.py first). Counts only -- no figures.

Run:  python3 scripts/bibliometrics/openalex_stats.py
"""
import collections, csv, json, statistics, urllib.parse, urllib.request

RETRIEVAL_YEAR = 2026


def load(name):
    return [json.loads(l) for l in open(f'Data/openalex/{name}.jsonl')]


def countries(w):
    return {c for a in w.get('authorships', []) for c in (a.get('countries') or [])}


def sector(w):
    types = {i.get('type') for a in w.get('authorships', [])
             for i in (a.get('institutions') or [])}
    ind = 'company' in types
    aca = bool(types & {'education', 'facility', 'government', 'nonprofit',
                        'healthcare', 'archive', 'funder', 'other'})
    if ind and aca:
        return 'academia-industry'
    if ind:
        return 'industry only'
    if aca:
        return 'academia only'
    return 'unknown'


def show(title, counter, n, k=10):
    print(f'\n{title}  (n = {n})')
    for key, v in counter.most_common(k):
        print(f'  {str(key)[:70]:70} {v:4}  {100 * v / n:5.1f}%')


def titles(ids):
    out = {}
    ids = list(ids)
    for i in range(0, len(ids), 50):
        q = urllib.parse.urlencode({
            'filter': 'openalex:' + '|'.join(x.rsplit('/', 1)[-1] for x in ids[i:i + 50]),
            'per-page': 50, 'select': 'id,title,publication_year,cited_by_count'})
        with urllib.request.urlopen('https://api.openalex.org/works?' + q, timeout=60) as r:
            for w in json.load(r)['results']:
                out[w['id']] = (w['title'], w['publication_year'])
    return out


def main():
    inc = load('included')
    pool = load('screened')       # records screened (openalex_enrich.py screened)
    land = {r['n']: r for r in csv.DictReader(open('Data/synthesis/landscape.csv'))}
    tax = {r['n']: r for r in csv.DictReader(open('Data/synthesis/_taxonomy_coded.csv'))
           if r['classified'] == 'True'}

    # ---------------- included corpus ----------------
    n = len(inc)
    print(f'=== INCLUDED CORPUS: {n} matched reports ===')
    cc = collections.Counter(c for x in inc for c in countries(x['work']))
    show('Reports with >=1 author affiliated in country', cc, n)
    show('Sector of author affiliations', collections.Counter(sector(x['work']) for x in inc), n)
    multi = sum(1 for x in inc if len(countries(x['work'])) > 1)
    print(f'\n  international collaboration (>1 country): {multi}  ({100 * multi / n:.1f}%)')
    inst = collections.Counter(i['display_name'] for x in inc for i in
                               {ii['id']: ii for a in x['work'].get('authorships', [])
                                for ii in (a.get('institutions') or [])}.values())
    show('Institutions (reports)', inst, n, 12)
    auth = collections.Counter(a['author']['display_name'] for x in inc
                               for a in x['work'].get('authorships', []))
    show('Authors (reports)', auth, n, 10)

    cites = [x['work']['cited_by_count'] for x in inc]
    per_year = [x['work']['cited_by_count'] / max(1, RETRIEVAL_YEAR - x['work']['publication_year'] + 1)
                for x in inc]
    fw = [x['work']['fwci'] for x in inc if x['work'].get('fwci') is not None]
    print(f'\nCitations: total {sum(cites)}, median {statistics.median(cites)}, '
          f'max {max(cites)}, uncited {sum(1 for c in cites if c == 0)}')
    print(f'Citations per year since publication: median {statistics.median(per_year):.1f}')
    if fw:
        print(f'FWCI available for {len(fw)}: median {statistics.median(fw):.2f}, '
              f'above 1.0: {sum(1 for f in fw if f > 1)}')
    top = sorted(inc, key=lambda x: -x['work']['cited_by_count'])[:8]
    print('\nMost cited included reports')
    for x in top:
        w = x['work']
        print(f"  [{x['record']:>3}] {w['cited_by_count']:5}  {w['publication_year']}  {w['title'][:70]}")

    # ---------------- internal citation and lineage ----------------
    ids = {x['work']['id']: x['record'] for x in inc}
    lineage = {r: ('LM' if tax[r]['llm'] == 'True' else 'non-LM') for r in tax}
    edges = [(x['record'], ids[ref]) for x in inc for ref in x['work'].get('referenced_works', [])
             if ref in ids]
    print(f'\n=== INTERNAL CITATION: {len(edges)} citations between included reports ===')
    indeg = collections.Counter(t for _, t in edges)
    for r, v in indeg.most_common(8):
        print(f"  [{r:>3}] cited by {v:2} included reports  {land[r]['title'][:65]}")
    cross = collections.Counter((lineage.get(s, '?'), lineage.get(t, '?')) for s, t in edges)
    print('\n  citing -> cited lineage (classified systems only)')
    for k, v in sorted(cross.items()):
        print(f'  {k[0]:7} -> {k[1]:7} {v:4}')
    nonlm = [r for r in lineage if lineage[r] == 'non-LM']
    print(f'\n  non-LM systems: {len(nonlm)}; matched in OpenAlex: '
          f'{sum(1 for x in inc if x["record"] in nonlm)}')
    for r in nonlm:
        cited_by = [s for s, t in edges if t == r]
        print(f"   [{r:>3}] {land[r]['title'][:55]:55} cited by included: {cited_by}")

    # ---------------- shared intellectual base ----------------
    refc = collections.Counter(ref for x in inc for ref in set(x['work'].get('referenced_works', [])))
    with_refs = sum(1 for x in inc if x['work'].get('referenced_works'))
    print(f'\n=== MOST CITED REFERENCES (reports with reference lists: {with_refs}) ===')
    t = titles([r for r, _ in refc.most_common(15)])
    for r, v in refc.most_common(15):
        tt = t.get(r, ('?', '?'))
        print(f'  {v:3}  {tt[1]}  {str(tt[0])[:80]}')

    # ---------------- screened pool ----------------
    m = len(pool)
    print(f'\n=== SCREENED POOL: {m} matched records ===')
    show('Countries', collections.Counter(c for x in pool for c in countries(x['work'])), m, 10)
    sec = collections.Counter(sector(x['work']) for x in pool)
    show('Sector', sec, m)
    # share with a company author, of the works whose affiliations are known
    # (Section 3.1: included reports against screened records)
    inc_ps = [x for x in inc if land.get(x['record'], {}).get('category') in ('P', 'S')]
    for lab, sc in (('screened records', sec),
                    ('included reports', collections.Counter(sector(x['work']) for x in inc_ps))):
        comp = sc['industry only'] + sc['academia-industry']
        known = sum(sc.values()) - sc['unknown']
        print(f'  {lab}: company author in {comp} of {known} with known affiliations ({100 * comp / known:.1f}%)')


if __name__ == '__main__':
    main()
