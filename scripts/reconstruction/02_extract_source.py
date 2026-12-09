#!/usr/bin/env python3
"""Extract TEI source units and anchor mappings without modifying the source."""
import argparse, json, re
from pathlib import Path
from collections import Counter, defaultdict
import xml.etree.ElementTree as ET

XMLID = '{http://www.w3.org/XML/1998/namespace}id'
def tag(e): return e.tag.rsplit('}',1)[-1]
def clean(s): return re.sub(r'\s+', ' ', s).strip()
def render(e, skip=()):
    if tag(e) in skip: return ''
    if tag(e) == 'choice':
        for name in ('orig','sic','reg','corr'):
            for c in e:
                if tag(c)==name: return render(c,skip)
    if tag(e) in ('pb','cb','lb'): return ' '
    return (e.text or '') + ''.join(render(c,skip)+(c.tail or '') for c in e)
def refs(e):
    return [{'type':tag(x),'text':clean(render(x)), 'ref':x.get('ref')} for x in e.iter() if tag(x) in ('persName','placeName','name')]
def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('xml'); ap.add_argument('--output',default='output'); a=ap.parse_args()
    root=ET.parse(a.xml).getroot(); text=next(x for x in root if tag(x)=='text')
    pages=[]; units=[]; anchors=defaultdict(list); page=None; sections=[]; active=[]; excluded=[]
    def walk(e, owner=None, region=None):
        nonlocal page
        k=tag(e); xid=e.get(XMLID)
        if k=='div' and e.get('type')=='index':
            excluded.extend(x.get(XMLID) for x in e.iter() if x.get(XMLID)); return
        if k in ('front','body','back'): region=k
        if k=='pb':
            scan=e.get('facs'); label=e.get('n'); m=re.search(r',\s*(?:S\.\s*)?(\d+)\s*$',label or '')
            page={'scan':scan,'label':label,'printed_page':int(m.group(1)) if m else None,'xml_id':xid,'url':f'https://www.deutschestextarchiv.de/book/view/sandrart_iconologia_1680?p={int(scan[2:])}' if scan and re.fullmatch(r'#f\d+',scan) else None}; pages.append(page)
            if owner and page not in owner['pages']: owner['pages'].append(page)
        if k=='div':
            h=next((c for c in e if tag(c)=='head'),None); sections.append({'xml_id':xid,'type':e.get('type'),'heading':clean(render(h)) if h is not None else None})
        if xid: active.append(xid)
        isunit=k in ('p','head','lg','titlePart','byline','docImprint','figure','item') and owner is None
        if isunit:
            owner={'id':f'src-{len(units)+1:05d}','type':k,'region':region,'xml_id':xid,'sections':list(sections),'pages':[page] if page else [],'text':clean(render(e,('note',))), 'notes':[], 'entities':refs(e),'graphics':[x.get('facs') for x in e.iter() if tag(x)=='figure' and x.get('facs')], 'xml':ET.tostring(e,encoding='unicode')}; units.append(owner)
            for ident in active:
                if owner['id'] not in anchors[ident]: anchors[ident].append(owner['id'])
        if owner and xid and owner['id'] not in anchors[xid]: anchors[xid].append(owner['id'])
        if owner and k=='note': owner['notes'].append({'xml_id':xid,'place':e.get('place'),'label':e.get('n'),'text':clean(render(e)), 'page':page})
        for c in e: walk(c,owner,region)
        if xid: active.pop()
        if k=='div': sections.pop()
    walk(text)
    # Page anchors also map to all units touching the page, including spanning units.
    for u in units:
        for p in u['pages']:
            if p['xml_id'] and u['id'] not in anchors[p['xml_id']]: anchors[p['xml_id']].append(u['id'])
    allids={x.get(XMLID) for x in text.iter() if x.get(XMLID)}
    report={'units':len(units),'types':dict(Counter(u['type'] for u in units)),'regions':dict(Counter(u['region'] for u in units)),'pages_outside_index':len(pages),'notes':sum(len(u['notes']) for u in units),'units_with_graphics':sum(bool(u['graphics']) for u in units),'multi_page_units':sum(len(u['pages'])>1 for u in units),'empty_text_units':sum(not u['text'] for u in units),'mapped_xml_ids':len(anchors),'unmapped_xml_ids':sorted(allids-set(anchors)-set(excluded))}
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    for name,obj in [('source.json',{'source':Path(a.xml).name,'units':units,'pages':pages,'anchors':dict(anchors)}),('source_report.json',report)]: (out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
