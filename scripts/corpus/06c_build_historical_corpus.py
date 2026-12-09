#!/usr/bin/env python3
"""Build two historical corpora from frozen mappings, without re-chunking."""
import argparse, hashlib, json
from pathlib import Path
from statistics import mean
from collections import Counter

def main():
 p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',type=Path,default=Path('output')); o=p.parse_args().output
 def load(n): return json.loads((o/(n+'.json')).read_text(encoding='utf-8'))
 def save(n,x): (o/(n+'.json')).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 raw=(o/'source.json').read_bytes(); source=json.loads(raw); by={u['id']:u for u in source['units']}; assert len(by)==len(source['units'])
 scope={i for i in by if 131<=int(i[4:])<=290 or 297<=int(i[4:])<=1628}; entries={e['id']:e for e in load('register')['entries']}; records=[]
 def add(ids,kind,ref,labels):
  if not set(ids)<=by.keys(): raise ValueError('Unknown source unit: '+ref)
  ids=tuple(sorted(set(ids)&scope));
  if ids: records.append((ids,kind,ref,[s for s in labels if s.strip()]))
 def reg(e): return [entries[e]['text']]
 for m in load('refinement_mapping'): add(m['refined_units'],'register',m['id'],reg(m['id']))
 for m in load('recovery_mapping'):
  if m['status']=='approved': add(m['unit_ids'],'recovered',m['case_id'],reg(m['entry_id']))
 for m in load('indirect_mapping'):
  if m['status'] in ('approved','structural_link'): add(m['unit_ids'],'chapter' if m['status']=='structural_link' else 'indirect',m['case_id'],reg(m['entry_id']))
 for m in load('plate_mapping'):
  labels=[m['plate']] if m['folder']=='plates' else [n['text'] for n in by[m['unit_ids'][0]]['notes']]
  add(m['unit_ids'],m['folder'],m['id'],labels)
 for m in load('marginalia_mapping'): add([m['unit_id']],'marginalia',m['unit_id'],[n['text'] for n in m['access_points']])
 audit=load('historical_v1_audit')['coverage']['subject_text_including_plates']; outputs=[]
 for variant,chapters in [('c1',False),('c2',True)]:
  groups={}; covered=set(); counts=Counter()
  for ids,kind,ref,labels in records:
   if kind=='chapter' and not chapters: continue
   covered.update(ids); counts[kind]+=1
   # Empty units carry provenance but do not distinguish identical text spans.
   key=tuple(i for i in ids if by[i]['text'].strip())
   if not key: continue
   g=groups.setdefault(key,{'ids':set(),'labels':set(),'origins':[]}); g['ids'].update(ids); g['labels'].update(labels); g['origins'].append({'kind':kind,'reference':ref,'labels':labels,'source_units':list(ids)})
  chunks=[]
  for key,g in sorted(groups.items()):
   ids=sorted(g['ids']); text='\n\n'.join(by[i]['text'] for i in key); labels=sorted(g['labels']); pages=list({pg['scan']:pg for i in ids for pg in by[i]['pages']}.values()); ident='historical-'+hashlib.sha256('|'.join(key).encode()).hexdigest()[:20]
   chunks.append(dict(id=ident,text=text,section=' | '.join(labels),source_units=ids,source_spans=[dict(unit_id=i,start_word=0,end_word_exclusive=len(by[i]['text'].split())) for i in key],pages=pages,word_count=len(text.split()),access_labels=labels,origins=g['origins']))
  words=sum(len(by[i]['text'].split()) for i in covered); expected=audit['structural' if chapters else 'precise']; assert (len(covered),words)==(expected['units'],expected['words']), (variant,len(covered),words,expected)
  sizes=[c['word_count'] for c in chunks]; total=sum(len(by[i]['text'].split()) for i in scope)
  report=dict(variant=variant,scope='subject',source_sha256=hashlib.sha256(raw).hexdigest(),source_units=len(scope),source_words=total,covered_units=len(covered),covered_words=words,coverage_pct=round(100*words/total,2),chunks=len(chunks),indexed_words=sum(sizes),min_words=min(sizes),max_words=max(sizes),mean_words=round(mean(sizes),2),origin_counts=dict(counts),method='Frozen mappings; identical nonempty source-unit sequences merged; body text only; historical access labels in section; provenance separate; no semantic revalidation.')
  outputs.append((variant,chunks,report))
 for variant,chunks,report in outputs:
  save('historical_'+variant+'_chunks',dict(source=source['source'],chunks=chunks,report=report)); save('historical_'+variant+'_report',report); print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
