"""Descriptive statistics for section 3, both levels.
Level 1: the 1,271 retrieved records.  Level 2: the 67 included reports.
Counts only -- no figures.
"""
import csv, io, os, re, collections
rows=list(csv.DictReader(io.open('Data/prisma/paper1_cleaned_pool.csv',encoding='utf-8',errors='replace')))
N=len(rows)
print(f"=== LEVEL 1 — retrieved literature (n = {N}) ===\n")
print("Annual production")
yr=collections.Counter((r.get('PY') or '').strip() for r in rows)
for y in sorted(k for k in yr if k.isdigit()):
    print(f"   {y}   {yr[y]:5}  {100*yr[y]/N:5.1f}%")
print("\nSource database contribution (records surviving to the screened pool)")
db=collections.Counter((r.get('SOURCE_DB') or '').strip() for r in rows)
for k,v in db.most_common(): print(f"   {k:24} {v:5}  {100*v/N:5.1f}%")
print("\nDocument type")
dt=collections.Counter((r.get('DT') or '').strip().lower() for r in rows)
for k,v in dt.most_common(8): print(f"   {k[:34]:36} {v:5}  {100*v/N:5.1f}%")
print("\nVenue concentration (Bradford)")
so=collections.Counter((r.get('SO') or '').strip() for r in rows if (r.get('SO') or '').strip())
tot=sum(so.values()); cum=0; zone=1; sizes=[]
for i,(k,v) in enumerate(so.most_common(),1):
    cum+=v
    if cum>=tot*zone/3 and zone<=3:
        sizes.append((zone,i,cum)); zone+=1
print(f"   distinct venues: {len(so)}   records with a venue: {tot}")
for z,i,c in sizes: print(f"   zone {z}: {i:5} venues carry {c:5} records ({100*c/tot:4.1f}%)")
print("   top venues:")
for k,v in so.most_common(8): print(f"      {k[:56]:58} {v}")

print(f"\n\n=== LEVEL 2 — reviewed corpus ===\n")
cat={};q={};yrs={};ven={}
for f in os.listdir('obsidian/papers'):
    m=re.match(r'^(\d+)_',f)
    if not f.endswith('.md') or not m: continue
    t=open('obsidian/papers/'+f,encoding='utf-8',errors='replace').read(4000)
    g=lambda k:(re.search(r'^'+k+r':\s*"?([^"\n]*)"?\s*$',t,re.M) or [None,None])[1]
    n=int(m.group(1)); cat[n]=(g('category') or '').strip()
    s=g('quality_score');  yrs[n]=(g('year') or '').strip(); ven[n]=(g('venue') or '').strip()
    if s and s.strip().isdigit(): q[n]=int(s)
P={n for n,v in cat.items() if v=='P'}; S={n for n,v in cat.items() if v=='S'}; INC=P|S
print(f"included: {len(INC)}  ({len(P)} primary, {len(S)} secondary)\n")
print("Publication year")
cy=collections.Counter(yrs[n] for n in INC if yrs.get(n))
for y in sorted(cy): print(f"   {y}   {cy[y]:3}  {100*cy[y]/len(INC):5.1f}%")
print("\nPeer-review status (from venue string)")
def tier(v):
    v=v.lower()
    # A published version verified after extraction takes precedence over the
    # arXiv version that was screened; a manuscript under submission is not.
    published='published version verified' in v
    if 'not yet published' in v or 'submission 20' in v: return 'Preprint / unrefereed'
    if not published and ('preprint' in v or 'arxiv' in v or 'zenodo' in v or 'preprints.org' in v): return 'Preprint / unrefereed'
    if 'workshop and conference' in v: return 'Conference'
    if 'conference on neural networks' in v: return 'Conference'   # IJCNN proceedings, not the journal Neural Networks
    if 'workshop' in v or 'companion' in v or 'doctoral' in v or 'symposium' in v: return 'Workshop / companion track'
    if any(x in v for x in ['journal','ieee trans','transactions','elsevier','springer','neural networks','machine learning (',
                            'npj ','scientific reports','foundations and trends']) and 'lncs' not in v: return 'Journal'
    if v.strip()=='' : return 'Not recorded'
    return 'Conference'
tv=collections.Counter(tier(ven.get(n,'')) for n in INC)
for k,v in tv.most_common(): print(f"   {k:28} {v:3}  {100*v/len(INC):5.1f}%")
print("\nQuality distribution")
qd=collections.Counter(q[n] for n in INC if n in q)
for k in sorted(qd,reverse=True): print(f"   {k} star   {qd[k]:3}  {100*qd[k]/len(INC):5.1f}%")
