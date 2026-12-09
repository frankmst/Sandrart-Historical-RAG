#!/usr/bin/env python3
"""Group consecutive whole TEI source units without overlap or added index text."""
import argparse, hashlib, json
from pathlib import Path
from statistics import mean

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=Path('output'))
    p.add_argument('--chunk-size',type=int,default=250)
    p.add_argument('--scope',choices=['subject','whole'],default='subject')
    a=p.parse_args()
    if a.chunk_size<1: p.error('chunk-size must be positive')
    raw=(a.output/'source.json').read_bytes(); source=json.loads(raw)
    units=source['units']; assert len({u['id'] for u in units})==len(units)
    selected=[u for u in units if a.scope=='whole' or 131<=int(u['id'][4:])<=290 or 297<=int(u['id'][4:])<=1628]
    chunks=[]; group=[]; count=0; prev=None
    def flush():
        nonlocal group,count
        if count:
            spans=[{'unit_id':u['id'],'start_word':0,'end_word_exclusive':len(u['text'].split())} for u in group if u['text'].split()]
            pages=list({page['scan']:page for u in group for page in u['pages']}.values())
            chunks.append({'id':f'structural-{len(chunks)+1:05d}','section':'','text':'\n\n'.join(u['text'] for u in group if u['text'].split()),'source_units':[s['unit_id'] for s in spans],'source_spans':spans,'pages':pages,'word_count':count,'source_sections':group[0]['sections']})
        group=[]; count=0
    for u in selected:
        n=len(u['text'].split())
        if prev is not None and (int(u['id'][4:])!=int(prev['id'][4:])+1 or u['sections']!=prev['sections'] or u['region']!=prev['region'] or (u['type']=='head' and prev['type']!='head')): flush()
        if count and count+n>a.chunk_size: flush()
        if n: group.append(u); count+=n
        if count>=a.chunk_size: flush()
        prev=u
    flush()
    expected=[(u['id'],len(u['text'].split())) for u in selected if u['text'].split()]
    actual=[(s['unit_id'],s['end_word_exclusive']) for c in chunks for s in c['source_spans']]
    assert actual==expected, 'Source units missing, duplicated or reordered'
    assert [w for c in chunks for w in c['text'].split()]==[w for u in selected for w in u['text'].split()]
    sizes=[c['word_count'] for c in chunks]; total=sum(n for _,n in expected)
    report={'scope':a.scope,'source_sha256':hashlib.sha256(raw).hexdigest(),'source_units':len(selected),'empty_source_units':len(selected)-len(expected),'source_words':total,'covered_words':sum(sizes),'chunks':len(chunks),'chunk_size':a.chunk_size,'overlap':0,'indexed_words':sum(sizes),'min_words':min(sizes,default=0),'max_words':max(sizes,default=0),'mean_words':round(mean(sizes),2) if sizes else 0,'oversize_chunks':sum(n>a.chunk_size for n in sizes),'method':'Whole consecutive TEI units; split on section/region changes, nonconsecutive IDs, new headings or target size. Oversize units intact. Body text only; no added headings or notes; section empty for retrieval; provenance separate.'}
    for name,obj in [('structural_chunks',{'source':source['source'],'chunks':chunks,'report':report}),('structural_chunk_report',report)]:
        (a.output/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
