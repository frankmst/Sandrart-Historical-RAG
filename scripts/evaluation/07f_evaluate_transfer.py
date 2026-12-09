#!/usr/bin/env python3
"""Generate answers from frozen top-2 retrieval results using local Ollama."""
import argparse, hashlib, json, time, urllib.request, os
from pathlib import Path
MODELS={'qwen3.5:4b':'2a654d98e6fb','gemma4:e4b':'dc35e8d9c606'}
SYSTEM='Beantworte die Frage auf Deutsch ausschließlich anhand der bereitgestellten historischen Textstellen. Formuliere verständlich in modernem Deutsch. Wenn die Textstellen keine ausreichende Antwort enthalten, sage das ausdrücklich. Erfinde keine Informationen.'
OPTIONS=dict(num_ctx=16384,num_predict=512,temperature=0,seed=42)
def load(p): return json.loads(p.read_text(encoding='utf-8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def api(base,path,data=None):
    req=urllib.request.Request(base+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=600) as r: return json.load(r)
def write(p,obj):
    tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8'); os.replace(tmp,p)
def prepare(questions,hits):
    qs=load(questions)['questions']; index={(r['variant'],r['question_id']):r['hits'] for r in load(hits)}
    assert len(qs)==50 and len(index)==200
    jobs=[]
    for q in qs:
        for v in ('a','b','c1','c2'):
            selected=index[v,q['id']][:2]
            context='\n\n'.join(f'Textstelle {i}:\n'+h['text'] for i,h in enumerate(selected,1))
            prompt=f'Historische Textstellen:\n{context}\n\nFrage: {q["question"]}\nAntwort:'
            # Conservative preliminary byte-length check; not a Gemma tokenizer measurement.
            # reserve extra space for template and output.
            if len((SYSTEM+prompt).encode())+512+256>OPTIONS['num_ctx']: raise ValueError('Context bound exceeded: '+q['id']+' '+v)
            jobs.append(dict(question_id=q['id'],variant=v,question=q['question'],hits=selected,prompt=prompt,context_words=sum(len(h['text'].split()) for h in selected)))
    return jobs
def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--model',required=True,choices=tuple(MODELS)); p.add_argument('--questions',type=Path,default=Path('benchmark_questions.json')); p.add_argument('--retrieval',type=Path,default=Path('evaluation_retrieval')); p.add_argument('--results',type=Path,required=True); p.add_argument('--url',default='http://127.0.0.1:11435'); p.add_argument('--dry-run',action='store_true'); p.add_argument('--smoke',action='store_true'); a=p.parse_args()
    models={a.model:MODELS[a.model]}; hits=a.retrieval/'hits.json'; report=load(a.retrieval/'report.json'); assert sha(a.questions)==report['benchmark_sha256']
    jobs=prepare(a.questions,hits); print(json.dumps(dict(jobs=len(jobs)*len(models),max_prompt_bytes=max(len((SYSTEM+j['prompt']).encode()) for j in jobs),options=OPTIONS),indent=2),flush=True)
    if a.dry_run:return
    base=a.url.rstrip('/'); tags={m['name']:m for m in api(base,'/api/tags')['models']}; metadata={}
    for m,d in models.items():
        if not tags[m]['digest'].startswith(d): raise ValueError('Unexpected model digest: '+m)
        info=api(base,'/api/show',{'model':m}); print('Quantization:',info['details']['quantization_level'],flush=True); metadata[m]={'digest':tags[m]['digest'],'show':info}
    config=dict(benchmark_sha256=sha(a.questions),hits_sha256=sha(hits),retrieval_report_sha256=sha(a.retrieval/'report.json'),system=SYSTEM,options=OPTIONS,think=False,models=metadata,ollama=api(base,'/api/version'),url=base,smoke=a.smoke)
    root=a.results if not a.smoke else a.results.with_name(a.results.name+'_smoke'); root.mkdir(parents=True,exist_ok=True); manifest=root/'manifest.json'
    if manifest.exists():
        if load(manifest)!=config: raise ValueError('Manifest mismatch; use new results directory')
    else: write(manifest,config)
    if a.smoke: jobs=[max(jobs,key=lambda j:len(j['prompt'].encode()))]
    total=len(jobs)*len(models); count=0; errors=0
    for model in models:
        for j in jobs:
            path=root/(model.replace(':','-')+'_'+j['variant']+'_'+j['question_id']+'.json'); count+=1
            if path.exists(): continue
            try:
                start=time.monotonic(); r=api(base,'/api/generate',dict(model=model,system=SYSTEM,prompt=j['prompt'],stream=False,think=False,options=OPTIONS,keep_alive='10m')); elapsed=time.monotonic()-start
                if r.get('thinking'): raise ValueError('Unexpected thinking output')
                if not r.get('done') or 'response' not in r: raise ValueError('Incomplete API response')
                if r.get('prompt_eval_count',0)+r.get('eval_count',0)>=OPTIONS['num_ctx']: raise ValueError('Context limit reached')
                r.pop('context',None); write(path,dict(model=model,**j,response=r,wall_seconds=elapsed)); print(f'{count}/{total} {model} {j["variant"]} {j["question_id"]} {elapsed:.2f}s {r.get("done_reason")}',flush=True)
            except Exception as e:
                errors+=1; print(f'ERROR {model} {j["variant"]} {j["question_id"]}: {e}',flush=True); write(root/'last_error.json',dict(model=model,job=j,error=str(e))); raise SystemExit(1)
    print(f'Completed {total} jobs; results: {root}')
if __name__=='__main__':main()
