import tarfile,json,csv,statistics as s
from pathlib import Path
from collections import Counter
from scipy.stats import wilcoxon
root=Path(__file__).resolve().parent
pairs=['','gemma12b_','gemma_suite_','transfer_']
a={};j={}
def key(d):return d['model'],d['variant'],d['question_id']
for p in pairs:
 for typ,store in [('answer' if not p else p.rstrip('_'),a),('judge_'+p.rstrip('_') if p else 'judge',j)]:
  with tarfile.open(root/(typ+'_evaluation.tar.gz')) as t:
   for m in t:
    if not m.name.endswith('.json') or '_smoke/' in m.name:continue
    d=json.load(t.extractfile(m))
    if not isinstance(d,dict) or not all(k in d for k in ('model','variant','question_id')):continue
    k=key(d);assert k not in store,k;store[k]=d
assert a.keys()==j.keys();assert len(a)==2000
models=sorted({k[0] for k in a}); variants=['a','b','c1','c2']; qs=[f'q{i:03}' for i in range(1,51)]
assert set(a)=={(m,v,q) for m in models for v in variants for q in qs}
def mean(x):return s.mean(x) if x else None
def summary(keys):
 ds=[j[k] for k in keys]; aa=[a[k] for k in keys]
 return dict(n=len(ds),correctness=mean([d['richtigkeit'] for d in ds]),completeness=mean([d['vollstaendigkeit'] for d in ds]),grounding=mean([d['quellenbindung'] for d in ds if d['quellenbindung'] is not None]),grounding_n=sum(d['quellenbindung'] is not None for d in ds),hallucination=mean([d['halluzination'] for d in ds]),refusal=mean([d['verweigerung'] for d in ds]),context_words=mean([d['context_words'] for d in aa]),output_tokens=mean([d['response']['eval_count'] for d in aa]),length=sum(d['response']['done_reason']=='length' for d in aa),cost=sum(d['cost_usd'] for d in ds))
rows=[dict(model=m,variant=v,**summary([(m,v,q) for q in qs])) for m in models for v in variants]
for r in rows:print(r['model'],r['variant'],r['correctness'],r['hallucination'])
with open(root/'08a_model_summary.csv','w') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
groups={'main':[m for m in models if m not in ['qwen3.5:4b','gemma4:e4b']],'transfer':['qwen3.5:4b','gemma4:e4b'],'all':models}
report={}
for name,ms in groups.items():
 report[name]={'variants':{v:summary([(m,v,q) for m in ms for q in qs]) for v in variants},'categories':{str(i+1):{v:summary([(m,v,q) for m in ms for q in qs[i*10:(i+1)*10]]) for v in variants} for i in range(5)},'paired':{}}
 for v in ['b','c1','c2']:
  diff=[mean([j[m,v,q]['richtigkeit']-j[m,'a',q]['richtigkeit'] for m in ms]) for q in qs];report[name]['paired'][v]={'mean_difference':mean(diff),'wilcoxon_p':float(wilcoxon(diff).pvalue)}
 print(name,[(v,report[name]['variants'][v]['correctness']) for v in variants],report[name]['paired'])
with open(root/'08a_consolidated.json','w') as f:json.dump(report,f,indent=2)
print('cost',sum(d['cost_usd'] for d in j.values()),'length',Counter(d['response']['done_reason'] for d in a.values()))
