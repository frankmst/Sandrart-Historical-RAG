#!/usr/bin/env python3
"""Deterministic fixed whitespace-token baseline; no model tokenizer required."""
import argparse, hashlib, json
from pathlib import Path
from statistics import mean

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=Path('output'))
    p.add_argument('--chunk-size',type=int,default=250)
    p.add_argument('--overlap',type=int,default=25)
    p.add_argument('--scope',choices=['subject','whole'],default='subject')
    a=p.parse_args()
    if not 0<=a.overlap<a.chunk_size: p.error('Require 0 <= overlap < chunk-size')
    raw=(a.output/'source.json').read_bytes(); source=json.loads(raw)
    units=source['units']; by={u['id']:u for u in units}
    if len(by)!=len(units): raise ValueError('Duplicate source IDs')
    selected=[u for u in units if a.scope=='whole' or 131<=int(u['id'][4:])<=290 or 297<=int(u['id'][4:])<=1628]
    chunks=[]; covered=set(); total=0
    # Keep the two non-contiguous source intervals separate.
    groups=[]
    for u in selected:
        if not groups or int(u['id'][4:])!=int(groups[-1][-1]['id'][4:])+1: groups.append([])
        groups[-1].append(u)
    for group in groups:
        stream=[(w,u['id'],i) for u in group for i,w in enumerate(u['text'].split())]; total+=len(stream)
        for start in range(0,len(stream),a.chunk_size-a.overlap):
            window=stream[start:start+a.chunk_size]; ids=list(dict.fromkeys(t[1] for t in window)); spans=[]
            for uid in ids:
                offsets=[t[2] for t in window if t[1]==uid]; spans.append({'unit_id':uid,'start_word':offsets[0],'end_word_exclusive':offsets[-1]+1})
            pages=list({page['scan']:page for uid in ids for page in by[uid]['pages']}.values())
            chunks.append({'id':f'fixed-{len(chunks)+1:05d}','section':'','text':' '.join(t[0] for t in window),'source_units':ids,'source_spans':spans,'pages':pages,'word_count':len(window)})
            covered.update((t[1],t[2]) for t in window)
            if start+a.chunk_size>=len(stream): break
    assert len(covered)==total
    sizes=[c['word_count'] for c in chunks]
    report={'scope':a.scope,'source_sha256':hashlib.sha256(raw).hexdigest(),'source_units':len(selected),'source_words':total,'covered_words':len(covered),'chunks':len(chunks),'chunk_size':a.chunk_size,'overlap':a.overlap,'indexed_words':sum(sizes),'min_words':min(sizes,default=0),'max_words':max(sizes,default=0),'mean_words':round(mean(sizes),2) if sizes else 0,'method':'Whitespace tokens, original spelling, body text only; no headings added, no notes added, no crossing excluded intervals. Pages are unit-level provenance.'}
    for name,obj in [('fixed_chunks',{'source':source['source'],'chunks':chunks,'report':report}),('fixed_chunk_report',report)]:
        (a.output/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
