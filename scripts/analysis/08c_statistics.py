import runpy, pathlib, tarfile, pandas as pd, numpy as np
from scipy.stats import wilcoxon, binomtest
p=pathlib.Path(__file__).resolve().parent
z=runpy.run_path(str(p/'08a_consolidate.py')); j=z['j']; groups=z['groups']; qs=z['qs']; vs=z['variants']
with tarfile.open(p/'retrieval_evaluation.tar.gz') as t: r=pd.read_csv(t.extractfile('evaluation_retrieval/per_question.csv'))
r=r[r.k==2]; rng=np.random.default_rng(42); ix=rng.integers(0,50,(20000,50)); rows=[]
def add(group,metric,v,base,d,pval):
 d=np.asarray(d); lo,hi=np.quantile(d[ix].mean(axis=1),[.025,.975]); rows.append(dict(group=group,metric=metric,variant=v,baseline=base,difference=d.mean(),ci_low=lo,ci_high=hi,p=pval))
for base in ['a','b']:
 for v in ['c1','c2']:
  for metric in ['hit','context_words']:
   x=r.pivot(index='question_id',columns='variant',values=metric); d=(x[v]-x[base]).to_numpy(); pv=binomtest(sum(d>0),sum(d!=0),.5).pvalue if metric=='hit' and any(d) else wilcoxon(d).pvalue if any(d) else 1; add('retrieval',metric,v,base,d,pv)
  for group,ms in groups.items():
   d=np.array([np.mean([j[m,v,q]['richtigkeit']-j[m,base,q]['richtigkeit'] for m in ms]) for q in qs]); add(group,'correctness',v,base,d,wilcoxon(d).pvalue if any(d) else 1)
f=pd.DataFrame(rows); f['holm_p']=np.nan
for _,g in f.groupby(['group','metric']):
 order=g.sort_values('p').index; f.loc[order,'holm_p']=np.minimum(1,np.maximum.accumulate(f.loc[order,'p'].to_numpy()*np.arange(len(order),0,-1)))
f.to_csv(p/'08c_paired_statistics.csv',index=False); print(f.to_string(index=False))
# Publication table: same top-2 retrieval and generation metrics.
s=pd.read_csv(p/'08a_model_summary.csv'); out=r.groupby('variant')[['hit','mrr','context_words']].mean().join(s.groupby('variant')[['correctness','completeness','hallucination','refusal']].mean()); out.to_csv(p/'08c_publication_table.csv'); print(out)
