#!/usr/bin/env python3
"""Export frozen Sandrart corpora to RAG Tutor v3, without ingestion."""
import argparse, json, hashlib
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--output',type=Path,default=Path('output'))
 p.add_argument('--courses-dir',type=Path,required=True)
 p.add_argument('--provider',choices=['ollama','openai-compatible'],default='openai-compatible')
 p.add_argument('--base-url',default='https://openwebui.uni-freiburg.de/api')
 p.add_argument('--model',default='UFR: Standard Coding')
 p.add_argument('--auth-mode',choices=['student','none'],default='student')
 p.add_argument('--top-k',type=int,default=2,choices=range(1,21))
 a=p.parse_args(); settings=dict(mode='direct',provider=a.provider,base_url=a.base_url,model=a.model,auth_mode=a.auth_mode,top_k=a.top_k,temperature=0,max_tokens=1024,history_messages=0)
 variants={'a':'fixed','b':'structural','c1':'historical_c1','c2':'historical_c2'}; pending=[]; common=None
 for v,stem in variants.items():
  raw=(a.output/(stem+'_chunks.json')).read_bytes(); data=json.loads(raw); report=data['report']; signature=(report['scope'],report['source_sha256'],report['source_words'])
  if common is None: common=signature
  if signature!=common or signature[0]!='subject': raise ValueError('Corpus scope/source mismatch: '+v)
  cid='sandrart-'+v; path=a.courses_dir/cid/'course.json'
  if path.parent.exists(): raise FileExistsError(f'Existing course directory: {path.parent}; export to a fresh directory')
  chunks=[]; seen=set()
  for n,c in enumerate(data['chunks'],1):
   if c['id'] in seen or not c['text'].strip() or not isinstance(c['section'],str): raise ValueError('Invalid chunk: '+c['id'])
   seen.add(c['id']); chunks.append({**c,'course':'Sandrart – Iconologia Deorum (1680)','module':'Sandrart','topic':'Iconologia Deorum','title':'Iconologia Deorum (1680)','language':'de','content_type':'prepared','source_file':data['source'],'part':n,'quality_flags':[]})
  if len(chunks)!=report['chunks'] or sum(len(c['text'].split()) for c in chunks)!=report['indexed_words']: raise ValueError('Count mismatch: '+v)
  payload=dict(version=3,id=cid,name='Sandrart – Iconologia Deorum (1680)',description='Experiment '+v.upper(),tutor_role='ein quellengebundener Assistent für Kunstgeschichte',language='de',settings=settings,chunks=chunks)
  pending.append((path,payload,dict(variant=v,course_id=cid,chunks=len(chunks),indexed_words=report['indexed_words'],input_sha256=hashlib.sha256(raw).hexdigest())))
 for path,payload,r in pending:
  path.parent.mkdir(parents=True,exist_ok=False)
  with path.open('x',encoding='utf-8') as f: json.dump(payload,f,ensure_ascii=False,indent=2)
  r['course_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
 result=dict(scope=common[0],source_sha256=common[1],source_words=common[2],settings=settings,courses=[r for _,_,r in pending]); (a.output/'tutor_export_report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
