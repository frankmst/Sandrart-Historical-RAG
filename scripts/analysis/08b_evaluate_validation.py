import csv,json,tarfile,math
from pathlib import Path
from collections import Counter
from openpyxl import load_workbook
from sklearn.metrics import cohen_kappa_score
p=Path(__file__).resolve().parent
j={}
for name in ['judge_evaluation','judge_gemma12b_evaluation','judge_gemma_suite_evaluation','judge_transfer_evaluation']:
 with tarfile.open(p/(name+'.tar.gz')) as t:
  for m in t:
   if m.name.endswith('.json') and '_smoke/' not in m.name:
    d=json.load(t.extractfile(m))
    if isinstance(d,dict) and 'richtigkeit' in d:
     k=tuple(d[x] for x in ('model','variant','question_id'));assert k not in j;j[k]=d
mapping={r['ID']:tuple(r[x] for x in ('model','variant','question_id')) for r in csv.DictReader(open(p/'08b_mapping_PRIVATE.csv'))}
rows=list(load_workbook(p/'08b_menschliche_validierung_sf.xlsx',data_only=True)['Bewertung'].values)[1:];assert len(rows)==len(mapping)==60
out={}
for col,field in enumerate(['richtigkeit','vollstaendigkeit','quellenbindung','halluzination','kontext','verweigerung','angemessen'],1):
 pairs=[]
 for r in rows:
  d=j[mapping[r[0]]]; h=r[col]; v=d[field]
  if field in ('halluzination','verweigerung'): h=h=='ja'
  if field=='angemessen':
   if r[6]!='ja' or not d['verweigerung']:continue
  if h is None or v is None or h=='n/a' or v=='nicht_zutreffend':continue
  pairs.append((h,v))
 a,b=zip(*pairs); n=len(a); weights='linear' if col<=3 else None
 out[field]={'n':n,'agreement':sum(x==y for x,y in pairs)/n,'kappa':float(cohen_kappa_score(a,b,weights=weights)) if len(set(a+b))>1 else None,'human_counts':dict(Counter(map(str,a))),'judge_counts':dict(Counter(map(str,b))),'pairs':{str(k):v for k,v in Counter(pairs).items()}}
print(json.dumps(out,indent=2));(p/'08b_validation_report.json').write_text(json.dumps(out,indent=2))
