import argparse,json,itertools
from pathlib import Path
from collections import Counter

def category(u):
    n=int(u['id'][4:])
    if n<=129 or 291<=n<=296 or n>=1629: return 'paratext'
    if u['type']=='figure': return 'figure'
    if 1346<=n<1629: return 'symbolism'
    return 'main_text'

def stats(units):
    return dict(units=len(units),words=sum(len(u['text'].split()) for u in units),notes=sum(len(u['notes']) for u in units))

def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=Path('output')); a=p.parse_args(); out=a.output
    units=json.loads((out/'remaining_after_indirect_structural.json').read_text(encoding='utf-8'))
    units.sort(key=lambda u:int(u['id'][4:])); assert len({u['id'] for u in units})==len(units)
    blocks=[]
    for u in units:
        k=category(u); n=int(u['id'][4:]); prev=blocks[-1] if blocks else None
        if not prev or n!=int(prev['units'][-1]['id'][4:])+1 or k!=prev['category'] or u['sections']!=prev['units'][-1]['sections']:
            blocks.append(dict(id=f'rest-{len(blocks)+1:03d}',category=k,units=[]))
        blocks[-1]['units'].append(u)
    report={'total':stats(units),'categories':{k:stats([u for u in units if category(u)==k]) for k in ('paratext','figure','symbolism','main_text')},'types':dict(Counter(u['type'] for u in units)),'blocks':len(blocks),'method':'Provisional classification by source IDs and TEI types, specific to this source extraction; contiguous blocks split by category and sections; no coverage changes.'}
    for b in blocks:b['stats']=stats(b['units'])
    for name,obj in [('remaining_analysis.json',report),('remaining_blocks.json',blocks)]: (out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
    lines=['# Remaining structural coverage: review','',report['method'],'']
    for b in blocks:
        lines.extend([f"## {b['id']} – {b['category']} – {b['stats']['words']} words",''])
        for u in b['units']:
            lines.extend([f"### {u['id']} ({u['type']})",'',u['text'],''])
            for note in u['notes']:lines.extend(['Marginal note: '+(note.get('text','') if isinstance(note,dict) else str(note)),''])
    (out/'remaining_review.md').write_text('\n'.join(lines),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
