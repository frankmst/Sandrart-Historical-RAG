#!/usr/bin/env python3
"""Rank indirect register targets separately; preserve general chapter references."""
import argparse, json, math, runpy
from pathlib import Path
from collections import Counter

# Explicitly reviewed specific section references; all other section links are
# preserved as structural links, not automatically approved text passages.
SPECIFIC = {'idx-0361', 'idx-1084'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=Path('output'))
    a=p.parse_args(); o=a.output
    helpers=runpy.run_path(str(Path(__file__).with_name('05c_recover_references.py')))
    terms,sim=helpers['terms'],helpers['sim']
    def load(n): return json.loads((o/n).read_text(encoding='utf-8'))
    reg={e['id']:e for e in load('register.json')['entries']}
    src=load('source.json'); units={u['id']:u for u in src['units']}
    vocab={k:(terms(u['text']),terms(' '.join(n['text'] for n in u['notes']))) for k,u in units.items()}
    df=Counter(w for b,n in vocab.values() for w in b|n)
    cases=[]; lines=['# Indirekte Registerverweise','Kapitelverweise bleiben strukturelle Links. Alle Sachverweise sind ungeprüft.','']
    for m in load('document_mapping.json'):
        e=reg[m['id']]; parent=reg.get(e.get('parent_id'),{}); q=terms(e['text']); pq=terms(parent.get('text',''))-q
        for t in m['candidate_targets']:
            ids=sorted(set(src['anchors'][t['target'].lstrip('#')]) & units.keys())
            general=t['element']=='div' and e['id'] not in SPECIFIC
            ranked=[]
            if not general:
                for uid in ids:
                    b,n=vocab[uid]; score=denom=0
                    for w,f in [(w,1) for w in sorted(q)]+[(w,.25) for w in sorted(pq)]:
                        weight=f*(1+math.log((len(units)+1)/(df[w]+1))); denom+=weight
                        score+=weight*max((sim(w,v) for v in b|n),default=0)
                    u=units[uid]; ranked.append(dict(unit_id=uid,score=round(score/denom,4) if denom else 0,text=u['text'],notes=[n['text'] for n in u['notes']],pages=u['pages']))
                ranked.sort(key=lambda x:(-x['score'],x['unit_id']))
                for i,x in enumerate(ranked,1): x['rank']=i
            c=dict(case_id=f'ind-{len(cases)+1:03d}',entry_id=e['id'],register_text=e['text'],parent_text=parent.get('text'),original_target=t['target'],target_type=t['element'],classification='chapter_link' if general else 'specific_reference',status='structural_link' if general else 'pending_review',target_units=ids,selected_units=[],candidates=ranked)
            cases.append(c); lines += [f"## {c['case_id']} – {e['text']}",f"Ziel: {t['target']} | {c['classification']} | {len(ids)} Einheiten",f"Übergeordnet: {parent.get('text','–')}",'']
            if general: lines += [units[ids[0]]['text'],'']
            else:
                for x in ranked[:5]: lines += [f"### {x['rank']}. {x['unit_id']} – {x['score']}",x['text'],'Randbemerkungen: '+'; '.join(x['notes']),'Quellen: '+', '.join(p['url'] for p in x['pages']),'']
    report=dict(cases=len(cases),target_types=dict(Counter(c['target_type'] for c in cases)),chapter_links=sum(c['classification']=='chapter_link' for c in cases),specific_references=sum(c['classification']=='specific_reference' for c in cases),positive_matches=sum(any(x['score']>0 for x in c['candidates']) for c in cases),approved=0)
    for name,data in [('indirect_candidates.json',cases),('indirect_report.json',report)]: (o/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (o/'indirect_review.md').write_text('\n'.join(lines),encoding='utf-8'); print(json.dumps(report,indent=2))
if __name__=='__main__': main()
