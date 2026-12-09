"""Recalculate publication table and human agreement without text or API access."""
import pandas as pd
from sklearn.metrics import cohen_kappa_score
from pathlib import Path
p=Path(__file__).resolve().parents[2]
g=pd.read_csv(p/'results/generation_judgments.csv');r=pd.read_csv(p/'results/retrieval/per_question.csv');h=pd.read_csv(p/'validation/human_ratings.csv');keys=['model','variant','question_id'];assert len(g)==2000 and not g.duplicated(keys).any();assert len(h)==60
out=r[r.k==2].groupby('variant')[['hit','mrr','context_words']].mean().join(g.groupby('variant')[['richtigkeit','vollstaendigkeit','halluzination','verweigerung']].mean());print(out.to_string())
x=h.merge(g,on=keys,suffixes=('_h','_j'),validate='one_to_one');assert len(x)==60
for f in ['richtigkeit','vollstaendigkeit','quellenbindung','halluzination','kontext','verweigerung','angemessen']:
 y=x if f!='angemessen' else x[x.verweigerung_h & x.verweigerung_j];a=y[f+'_h'];b=y[f+'_j'];ok=a.notna() & b.notna() & (a!='n/a') & (b!='nicht_zutreffend');a=a[ok];b=b[ok];weights='linear' if f in ['richtigkeit','vollstaendigkeit','quellenbindung'] else None
 print(f,len(a),(a==b).mean(),cohen_kappa_score(a,b,weights=weights) if len(set(a)|set(b))>1 else None)
