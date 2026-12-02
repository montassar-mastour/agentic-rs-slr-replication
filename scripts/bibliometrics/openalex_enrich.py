"""Enrich the included corpus and the screened pool with OpenAlex metadata.

The harmonised export carries no authors, affiliations, citation counts or
reference lists (AU, C1, TC, CR are empty). OpenAlex returns all four by DOI.

Writes one JSON object per matched work:
  Data/openalex/included.jsonl   (67 included reports, from landscape.csv)
  Data/openalex/pool.jsonl       (1,271 screened records)
and prints coverage. Re-running overwrites both files.

Run:  python3 scripts/bibliometrics/openalex_enrich.py
"""
import csv, io, json, os, re, time, urllib.parse, urllib.request

OUT = 'Data/openalex'
FIELDS = ('id,doi,title,publication_year,type,cited_by_count,fwci,'
          'authorships,referenced_works,primary_location')
BATCH = 50


def norm_doi(d):
    d = (d or '').strip().lower()
    for p in ('https://doi.org/', 'http://doi.org/', 'doi:'):
        if d.startswith(p):
            d = d[len(p):]
    return '' if d in ('na', 'nan', 'none stated') else d


def fetch(dois):
    """Return {normalised doi: work} for a list of DOIs."""
    found = {}
    for i in range(0, len(dois), BATCH):
        chunk = dois[i:i + BATCH]
        q = urllib.parse.urlencode({
            'filter': 'doi:' + '|'.join(chunk),
            'per-page': 200,
            'select': FIELDS,
        })
        url = 'https://api.openalex.org/works?' + q
        for attempt in range(3):
            try:
                with urllib.request.urlopen(url, timeout=60) as r:
                    data = json.load(r)
                break
            except Exception as e:  # transient network or rate-limit error
                if attempt == 2:
                    raise
                time.sleep(2 * (attempt + 1))
        for w in data.get('results', []):
            found[norm_doi(w.get('doi'))] = w
        time.sleep(0.2)
    # The batch filter silently misses some DOIs that resolve individually.
    for d in dois:
        if d in found:
            continue
        try:
            url = 'https://api.openalex.org/works/doi:' + urllib.parse.quote(d)
            with urllib.request.urlopen(url + '?select=' + FIELDS, timeout=60) as r:
                found[d] = json.load(r)
        except Exception:
            pass
        time.sleep(0.1)
    return found


def norm_title(t):
    return re.sub(r'[^a-z0-9]', '', (t or '').lower())


def by_title(title):
    """Fallback for a missing or malformed DOI: accept an exact title match only."""
    q = urllib.parse.urlencode({
        'filter': 'title.search:' + re.sub(r'[,:|]', ' ', title),
        'per-page': 10, 'select': FIELDS})
    with urllib.request.urlopen('https://api.openalex.org/works?' + q, timeout=60) as r:
        for w in json.load(r).get('results', []):
            if norm_title(w.get('title')) == norm_title(title):
                return w
    return None


def run(name, keyed, titles=None):
    """keyed: list of (record id, doi); titles: {record id: title} for the fallback."""
    dois = sorted({d for _, d in keyed if d})
    found = fetch(dois)
    n_ok = n_title = 0
    with open(os.path.join(OUT, f'{name}.jsonl'), 'w') as f:
        for rid, d in keyed:
            w = found.get(d)
            if w is None and titles:
                w = by_title(titles[rid])
                n_title += w is not None
                time.sleep(0.2)
            if w is None:
                continue
            n_ok += 1
            f.write(json.dumps({'record': rid, 'doi': d, 'work': w}) + '\n')
    print(f'{name:9} records {len(keyed):5}  with DOI {sum(1 for _, d in keyed if d):5}'
          f'  matched in OpenAlex {n_ok:5}  (by title {n_title})')


def main():
    os.makedirs(OUT, exist_ok=True)
    inc = [r for r in csv.DictReader(open('Data/synthesis/landscape.csv'))
           if r['category'] in ('P', 'S')]
    run('included', [(r['n'], norm_doi(r['doi'])) for r in inc],
        titles={r['n']: r['title'] for r in inc})
    pool = list(csv.DictReader(io.open('Data/synthesis/bibliometrix_pool_1271.csv',
                                       encoding='utf-8', errors='replace')))
    run('pool', [(str(i), norm_doi(r['DI'])) for i, r in enumerate(pool)])


if __name__ == '__main__':
    main()
