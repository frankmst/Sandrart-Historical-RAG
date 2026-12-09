#!/usr/bin/env python3
"""Descriptive coverage analysis; does not modify existing documents."""
import argparse, csv, json
from pathlib import Path
from collections import Counter, defaultdict

CATEGORIES = ('direct','structural','candidate_only','uncovered')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=Path('output'))
    root=p.parse_args().output
    def load(name): return json.loads((root/(name+'.json')).read_text(encoding='utf-8'))
    def save(name,data): (root/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    units=load('source')['units']; baseline=load('document_mapping'); refined=load('refinement_mapping')
    ids={u['id'] for u in units}
    direct={x for m in baseline for x in m['direct_units']}; final={x for m in refined for x in m['refined_units']}; candidates={x for m in baseline for x in m['candidate_units']}
    if len(ids)!=len(units) or not direct<=final or not (final|candidates)<=ids: raise ValueError('Inconsistent source/mapping IDs')
    if {m['id'] for m in baseline}!={m['id'] for m in refined}: raise ValueError('Mapping entry IDs differ')
    density=Counter(x for m in baseline for x in set(m['direct_units']))
    refined_density=Counter(x for m in refined for x in set(m['refined_units']))
    def category(uid): return 'direct' if uid in direct else 'structural' if uid in final else 'candidate_only' if uid in candidates else 'uncovered'
    def section(u): return u['region']+' / '+ ' / '.join(s.get('heading') or s.get('xml_id') or s.get('type') or '?' for s in u['sections'])
    def stats(items):
        out={c:{'units':0,'words':0,'notes':0} for c in CATEGORIES}
        for u in items:
            a=out[category(u['id'])]; a['units']+=1; a['words']+=len(u['text'].split()); a['notes']+=len(u['notes'])
        totals={k:sum(a[k] for a in out.values()) for k in ('units','words','notes')}
        for a in out.values():
            for k,v in totals.items(): a[k+'_pct']=round(100*a[k]/v,2) if v else None
        return {'total':totals,'categories':out}
    groups={k:defaultdict(list) for k in ('section','page','type','region')}
    for u in units:
        for k,v in [('section',section(u)),('type',u['type']),('region',u['region'])]: groups[k][v].append(u)
        for scan in {str(pg['scan']) for pg in u['pages']} or {'unknown'}: groups['page'][scan].append(u)
    grouped={k:{v:stats(items) for v,items in g.items()} for k,g in groups.items()}
    for k in ('page','section'):
        with (root/('coverage_by_'+k+'.csv')).open('w',encoding='utf-8',newline='') as f:
            w=csv.writer(f); w.writerow([k,'total_units','total_words','total_notes']+[c+'_'+m for c in CATEGORIES for m in ('units','words','notes')]);
            for label,s in grouped[k].items(): w.writerow([label,*s['total'].values(),*[s['categories'][c][m] for c in CATEGORIES for m in ('units','words','notes')]])
    rest=[]; blocks=[]; block=[]
    def flush():
        if block:
            blocks.append({'id':f'block-{len(blocks)+1:04d}','section':section(block[0]),'unit_ids':[u['id'] for u in block],'coverage':stats(block),'pages':list(dict.fromkeys(pg['scan'] for u in block for pg in u['pages']))}); block.clear()
    for u in units:
        if u['id'] in final: flush(); continue
        if block and (block[-1]['region'],block[-1]['sections'])!=(u['region'],u['sections']): flush()
        block.append(u); rest.append({**u,'coverage_category':category(u['id'])})
    flush()
    overall=stats(units)
    report={'overall':overall,'by_group':grouped,'remaining_blocks':len(blocks),'reference_density':[{'id':u['id'],'direct_documents':density[u['id']],'refined_documents':refined_density[u['id']]} for u in units],'method':{'words':'Whitespace-separated source text, excluding separately stored notes','pages':'Whole units counted on each associated scan; page totals are not additive','notes':'Notes associated with covered units, not individually validated','blocks':'Consecutive units outside refined corpus, split at section boundaries'}}
    save('coverage',report); save('uncovered',rest); save('uncovered_blocks',blocks)
    lines=['# Coverage analysis','','| Category | Units | Words | Notes |','|---|---:|---:|---:|']
    for c,a in overall['categories'].items(): lines.append('| '+c+' | '+' | '.join(f"{a[k]} ({a[k+'_pct']}%)" for k in ('units','words','notes'))+' |')
    lines+=['',f'Remaining contiguous blocks: {len(blocks)}','','## Method']+[f'- {k}: {v}' for k,v in report['method'].items()]
    (root/'coverage_report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({'overall':overall,'remaining_blocks':len(blocks)},ensure_ascii=False,indent=2))
if __name__=='__main__': main()
