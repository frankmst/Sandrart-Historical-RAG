#!/usr/bin/env python3
"""Read-only final coverage audit (apart from writing audit reports)."""
import argparse,json
from pathlib import Path
from collections import Counter

def main():
 p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',type=Path,default=Path('output')); o=p.parse_args().output
 def load(n): return json.loads((o/(n+'.json')).read_text(encoding='utf-8'))
 units=load('source')['units']; by={u['id']:u for u in units}; total=set(by)
 rp={u['id'] for u in load('remaining_after_marginalia_precise')}; rs={u['id'] for u in load('remaining_after_marginalia_structural')}
 if len(by)!=len(units) or not rs<=rp<=total: raise ValueError('Inconsistent source IDs')
 def stats(ids): return dict(units=len(ids),words=sum(len(by[i]['text'].split()) for i in ids),notes=sum(len(by[i]['notes']) for i in ids))
 def coverage(ids):
  t=stats(ids); a=stats(ids-rp); b=stats(ids-rs)
  return dict(total=t,precise=a,structural=b,remaining=stats(ids&rs),precise_word_pct=round(100*a['words']/t['words'],2),structural_word_pct=round(100*b['words']/t['words'],2))
 def interval(a,b): return {i for i in total if a<=int(i[4:])<=b}
 scopes={'whole_work':total,'main_text':interval(297,1628),'plate_explanations':interval(131,290),'subject_text_including_plates':interval(297,1628)|interval(131,290)}
 notes=[dict(unit_id=u['id'],sections=u['sections'],**n) for u in units if u['id'] in rs for n in u['notes']]
 figures=[dict(unit_id=u['id'],sections=u['sections'],pages=u['pages'],graphics=u['graphics'],text=u['text'],structurally_covered=u['id'] not in rs) for u in units if u['type']=='figure']
 report={'coverage':{k:coverage(v) for k,v in scopes.items()},'remaining_notes':notes,'remaining_note_places':dict(Counter(n.get('place') for n in notes)),'figures':{'units':len(figures),'remaining_units':sum(not f['structurally_covered'] for f in figures),'unique_graphic_files':len({g for f in figures for g in f['graphics']}),'graphic_files_in_remaining_units':len({g for f in figures if not f['structurally_covered'] for g in f['graphics']}),'inventory':figures},'method':'Source-specific boundaries: main text src-00297–01628, plate explanations src-00131–00290. Includes headings, verse and figure captions in those intervals. Coverage is unique source units, whitespace body words, notes separate. Figure coverage refers to textual units, not image understanding. No new links or semantic validation.'}
 (o/'historical_v1_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps({k:v for k,v in report.items() if k not in ('remaining_notes','figures')}|{'figures':{k:v for k,v in report['figures'].items() if k!='inventory'}},ensure_ascii=False,indent=2))
if __name__=='__main__': main()
