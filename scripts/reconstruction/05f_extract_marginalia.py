#!/usr/bin/env python3
"""Extract historical right-margin notes as retrieval access points."""
import argparse,json
from pathlib import Path
from collections import Counter

def main():
 p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',type=Path,default=Path('output')); a=p.parse_args(); o=a.output
 def load(n): return json.loads((o/(n+'.json')).read_text(encoding='utf-8'))
 def save(n,x): (o/(n+'.json')).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 units=load('source')['units']; by={u['id']:u for u in units}; total=set(by)
 if len(by)!=len(units): raise ValueError('Duplicate source IDs')
 rp={u['id'] for u in load('remaining_after_indirect_precise')}; rs={u['id'] for u in load('remaining_after_indirect_structural')}
 if not rs<=rp<=total: raise ValueError('Inconsistent coverage baseline')
 folder=o/'documents_marginalia'; folder.mkdir(exist_ok=True)
 mapping=[]; counts=Counter(); excluded=[]
 for u in units:
  notes=[]
  for i,n in enumerate(u['notes'],1):
   counts[n.get('place') or 'unspecified']+=1
   if n.get('place')!='right' or not n['text'].strip():
    excluded.append({'unit_id':u['id'],'note_index':i,**n}); continue
   notes.append({'access_id':f"{u['id']}-note-{i:03d}",'note_index':i,**n})
  if not notes: continue
  name=u['id']+'.md'; lines=['# '+' | '.join(n['text'] for n in notes),'','Joachim von Sandrart: Iconologia Deorum (1680). Digitale Transkription: Deutsches Textarchiv (CC BY-NC 3.0).','','Erschließung: marginalia','Texteinheit: '+u['id'],'','## Historische Randbemerkungen','']
  for n in notes:
   pg=n.get('page') or {}; lines.append('- '+n['text']+(' ([Quelle]('+pg['url']+'))' if pg.get('url') else ''))
  lines+=['','## Originaltext','',u['text'],'']
  for n in u['notes']:
   if n.get('place')!='right': lines.append('Anmerkung: '+n['text'])
  for pg in u['pages']: lines.append('Quelle: ['+str(pg['label'])+']('+pg['url']+')')
  (folder/name).write_text('\n'.join(lines)+'\n',encoding='utf-8')
  mapping.append({'unit_id':u['id'],'origin':'marginalia','document':'documents_marginalia/'+name,'access_points':notes,'new_precise':u['id'] in rp,'new_structural':u['id'] in rs,'sections':u['sections'],'pages':u['pages']})
 ids={m['unit_id'] for m in mapping}
 def stats(s): return {'units':len(s),'words':sum(len(by[i]['text'].split()) for i in s),'notes':sum(len(by[i]['notes']) for i in s)}
 report={'note_places':dict(counts),'access_points':sum(len(m['access_points']) for m in mapping),'documents':len(mapping),'excluded_notes':len(excluded),'total':stats(total),'marginalia_units':stats(ids),'before_precise':stats(total-rp),'before_structural':stats(total-rs),'additional_precise':stats(ids&rp),'additional_structural':stats(ids&rs),'after_precise':stats(total-(rp-ids)),'after_structural':stats(total-(rs-ids)),'remaining_precise':stats(rp-ids),'remaining_structural':stats(rs-ids),'method':'Right-margin notes selected structurally, not semantically validated. One document per source unit, one access point per note. Unique source units; whitespace body words; all notes counted separately.'}
 for k in ('before_precise','before_structural','after_precise','after_structural'): report[k+'_word_pct']=round(100*report[k]['words']/report['total']['words'],2)
 save('marginalia_mapping',mapping); save('marginalia_excluded',excluded); save('marginalia_report',report)
 for k,r in [('precise',rp),('structural',rs)]: save('remaining_after_marginalia_'+k,[u for u in units if u['id'] in r-ids])
 print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
