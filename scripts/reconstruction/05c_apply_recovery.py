#!/usr/bin/env python3
"""Apply approved recovery decisions as separate documents; count unique source units."""
import argparse,json
from pathlib import Path
from collections import Counter

def main():
 p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',type=Path,default=Path('output')); p.add_argument('--validation',type=Path); a=p.parse_args(); o=a.output
 def load(n): return json.loads((o/(n+'.json')).read_text(encoding='utf-8'))
 def save(n,d): (o/(n+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 v=json.loads((a.validation or o/'recovery_validation_091.json').read_text(encoding='utf-8')); c=load('recovery_candidates'); units=load('source')['units']; u={x['id']:x for x in units}; entries={x['id']:x for x in load('register')['entries']}; cases={x['case_id']:x for x in c}
 def require(ok,msg):
  if not ok: raise ValueError(msg)
 require(len(cases)==len(c)==len(v)==len({x['case_id'] for x in v}) and set(cases)=={x['case_id'] for x in v},'Case IDs differ or duplicate')
 base={i for m in load('refinement_mapping') for i in m['refined_units']}; plates={i for m in load('plate_mapping') for i in m['unit_ids']}; before=base|plates; require(before<=u.keys(),'Unknown baseline unit')
 mapping=[]; docs={}; recovered=set(); counts=Counter()
 for x in v:
  y=cases[x['case_id']]; status=x['status']; counts[status]+=1
  require(status in {'approved','partial','ambiguous','rejected','unresolved'},'Invalid status')
  require(all(x[k]==y[k] for k in ('entry_id','original_target')),x['case_id']+' identity mismatch')
  ranks={z['unit_id']:i for i,z in enumerate(y['candidates'],1)}; selected=x['selected_units']; ids=[z['unit_id'] for z in selected]
  require(len(ids)==len(set(ids)) and all(i in u for i in ids),x['case_id']+' invalid units')
  require(all(z['original_rank']==ranks.get(z['unit_id']) for z in selected),x['case_id']+' rank mismatch')
  if status!='approved': continue
  require(bool(ids) and bool(x['reason'].strip()),x['case_id']+' empty approval')
  ids=sorted(ids); recovered.update(ids); e=entries[x['entry_id']]; name=x['case_id']+'.md'; lines=['# '+e['text'],'','Joachim von Sandrart: Iconologia Deorum (1680). Digitale Transkription: Deutsches Textarchiv (CC BY-NC 3.0).','','Register-ID: '+e['id'],'Rekonstruktion: '+x['case_id'],'Originalreferenz: '+str(x['original_target'] or 'fehlend'),'Zuordnung: inhaltlich freigegeben; ursprünglicher XML-Anker nicht wiederhergestellt.','']
  if e['parent_id']: lines+=['Übergeordneter Registereintrag (nach Einrückung): '+entries[e['parent_id']]['text'],'']
  for i in ids:
   t=u[i]; lines+=['## '+i,'',t['text'],'']; lines += ['Randbemerkung: '+n['text'] for n in t['notes']]; lines += ['Abbildungsreferenz: '+str(g) for g in t['graphics']]; lines += ['Quelle: ['+str(pg['label'])+']('+pg['url']+')' for pg in t['pages']]; lines+=['']
  docs[name]='\n'.join(lines)+'\n'; mapping.append({**x,'unit_ids':ids,'new_unit_ids':sorted(set(ids)-before),'document':'documents_recovered/'+name})
 def stats(ids):
  return {'units':len(ids),'words':sum(len(u[i]['text'].split()) for i in ids),'notes':sum(len(u[i]['notes']) for i in ids)}
 total=stats(set(u)); after=before|recovered; report={'decisions':dict(counts),'documents':len(docs),'total':total,'before':stats(before),'recovered':stats(recovered),'additional':stats(recovered-before),'after':stats(after),'remaining':stats(set(u)-after),'before_word_pct':round(100*stats(before)['words']/total['words'],2),'after_word_pct':round(100*stats(after)['words']/total['words'],2),'method':'Unique source units; whitespace-separated body words; notes counted separately. Approved decisions imported, not independently revalidated.'}
 folder=o/'documents_recovered'; folder.mkdir(exist_ok=True)
 for name,body in docs.items(): (folder/name).write_text(body,encoding='utf-8')
 for old in folder.glob('rec-*.md'):
  if old.name not in docs: old.unlink()
 save('recovery_mapping',mapping); save('recovery_apply_report',report); save('remaining_after_recovery',[x for x in units if x['id'] not in after]); print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
