#!/usr/bin/env python3
"""Apply validated indirect references; keep chapter links separate from precise coverage."""
import argparse,json
from pathlib import Path
from collections import Counter

def main():
 p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',type=Path,default=Path('output')); p.add_argument('--validation',type=Path); a=p.parse_args(); o=a.output
 def load(n): return json.loads((o/(n+'.json')).read_text(encoding='utf-8'))
 def save(n,d): (o/(n+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 def require(ok,msg):
  if not ok: raise ValueError(msg)
 v=json.loads((a.validation or o/'indirect_validation_038.json').read_text(encoding='utf-8')); c=load('indirect_candidates'); units=load('source')['units']; u={x['id']:x for x in units}; entries={x['id']:x for x in load('register')['entries']}
 cases={x['case_id']:x for x in c if x['classification']=='specific_reference'}; chapters=[x for x in c if x['classification']=='chapter_link']
 require(len(c)==len(cases)+len(chapters)==len({x['case_id'] for x in c}),'Invalid case classification or duplicate')
 require(len(v)==len(cases)==len({x['case_id'] for x in v}) and set(cases)=={x['case_id'] for x in v},'Validation case IDs differ')
 before={i for m in load('refinement_mapping') for i in m['refined_units']}|{i for m in load('plate_mapping') for i in m['unit_ids']}|{i for m in load('recovery_mapping') for i in m['unit_ids']}
 require(before<=u.keys(),'Unknown baseline unit')
 mapping=[]; docs={}; precise=set(); structural=set(); counts=Counter()
 def document(x,ids,kind):
  e=entries[x['entry_id']]; name=x['case_id']+'.md'; folder='documents_indirect' if kind=='specific_reference' else 'chapters_indirect'; lines=['# '+e['text'],'','Joachim von Sandrart: Iconologia Deorum (1680). Digitale Transkription: Deutsches Textarchiv (CC BY-NC 3.0).','','Register-ID: '+e['id'],'Originalreferenz: '+x['original_target'],'Zuordnung: '+kind,'']
  for i in ids:
   t=u[i]; lines+=['## '+i,'',t['text'],'']; lines+=['Randbemerkung: '+n['text'] for n in t['notes']]; lines+=['Abbildungsreferenz: '+str(g) for g in t['graphics']]; lines+=['Quelle: ['+str(pg['label'])+']('+pg['url']+')' for pg in t['pages']]; lines+=['']
  path=folder+'/'+name; docs[path]='\n'.join(lines)+'\n'; return path
 for x in v:
  y=cases[x['case_id']]; status=x['status']; counts[status]+=1
  require(status in {'approved','partial','ambiguous','rejected','unresolved'},'Invalid status')
  require(all(x[k]==y[k] for k in ('entry_id','original_target')),x['case_id']+' identity mismatch')
  ranks={z['unit_id']:i for i,z in enumerate(y['candidates'],1)}; selected=x['selected_units']; ids=[z['unit_id'] for z in selected]
  require(len(ids)==len(set(ids)) and set(ids)<=u.keys(),x['case_id']+' invalid units')
  require(all(z['original_rank']==ranks.get(z['unit_id']) for z in selected),x['case_id']+' rank mismatch')
  if status!='approved': continue
  require(ids and x['reason'].strip(),x['case_id']+' empty approval'); ids=sorted(ids); precise.update(ids); mapping.append({**x,'classification':'specific_reference','unit_ids':ids,'new_unit_ids':sorted(set(ids)-before),'document':document(x,ids,'specific_reference')})
 after=before|precise
 for x in chapters:
  ids=list(dict.fromkeys(x['target_units'])); require(ids and set(ids)<=u.keys(),x['case_id']+' invalid chapter units'); structural.update(ids); mapping.append({k:x[k] for k in ('case_id','entry_id','original_target','classification')}|{'status':'structural_link','unit_ids':ids,'new_unit_ids':sorted(set(ids)-after),'document':document(x,ids,'chapter_link')})
 def stats(ids): return {'units':len(ids),'words':sum(len(u[i]['text'].split()) for i in ids),'notes':sum(len(u[i]['notes']) for i in ids)}
 total=stats(set(u)); combined=after|structural
 report={'decisions':dict(counts),'specific_documents':counts['approved'],'chapter_documents':len(chapters),'total':total,'before':stats(before),'specific':stats(precise),'additional_precise':stats(precise-before),'after_precise':stats(after),'chapter_units':stats(structural),'additional_structural':stats(structural-after),'after_structural':stats(combined),'remaining_precise':stats(set(u)-after),'remaining_structural':stats(set(u)-combined),'method':'Unique source units; body words split on whitespace; notes separate. Imported decisions and chapter classification not semantically revalidated.'}
 for k,ids in [('before',before),('precise',after),('structural',combined)]: report[k+'_word_pct']=round(100*stats(ids)['words']/total['words'],2)
 for folder in ('documents_indirect','chapters_indirect'): (o/folder).mkdir(exist_ok=True)
 for path,body in docs.items(): (o/path).write_text(body,encoding='utf-8')
 for folder in ('documents_indirect','chapters_indirect'):
  for old in (o/folder).glob('ind-*.md'):
   if folder+'/'+old.name not in docs: old.unlink()
 save('indirect_mapping',mapping); save('indirect_apply_report',report); save('remaining_after_indirect_precise',[x for x in units if x['id'] not in after]); save('remaining_after_indirect_structural',[x for x in units if x['id'] not in combined]); print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
