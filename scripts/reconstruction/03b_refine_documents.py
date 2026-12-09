#!/usr/bin/env python3
"""Conservative structural expansion; preserves phase 3 baseline."""
import argparse, json, re, xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',type=Path,default=Path('output')); root=p.parse_args().output
    def load(n): return json.loads((root/(n+'.json')).read_text(encoding='utf-8'))
    units=load('source')['units']; mapping=load('document_mapping'); byid={u['id']:u for u in units}; pos={u['id']:i for i,u in enumerate(units)}
    headline={u['id'] for u in units if u['type']=='p' and ET.fromstring(u['xml']).get('rend')=='headline'}
    def same(a,b): return a['region']==b['region'] and a['sections']==b['sections']
    def verse(i):
        a=units[i]; j=i+1; out=[]
        if a['type']=='p' and a['text'].rstrip().endswith(':'):
            while j<len(units) and same(a,units[j]) and units[j]['type']=='lg': out.append(units[j]['id']); j+=1
            if out and j+1<len(units) and same(a,units[j]) and same(a,units[j+1]) and units[j]['type']=='p' and re.fullmatch(r'(?:Das ist|Zu Teutsch|Auf Teutsch)\s*:',units[j]['text'],re.I) and units[j+1]['type']=='lg':
                out.append(units[j]['id']); j+=1
                while j<len(units) and same(a,units[j]) and units[j]['type']=='lg': out.append(units[j]['id']); j+=1
        return out
    def render(u):
        lines=['## '+u['id'],'']
        for page in u['pages']: lines.append('- ['+str(page['label'] or page['scan'])+']('+page['url']+')')
        lines+=['',u['text'],'']
        for n in u['notes']: lines.append('- Notiz ('+str(n['place'])+', '+str(n['xml_id'] or 'ohne ID')+'): '+n['text'])
        for g in u['graphics']: lines.append('- Abbildungsreferenz: '+str(g))
        return '\n'.join(lines)+'\n'
    dest=root/'documents_refined'; dest.mkdir(exist_ok=True); rows=[]; counts=Counter(); before=set(); after=set(); combinations=Counter()
    for m in mapping:
        direct=set(m['direct_units']); added={}; flags=[]; before.update(direct)
        for uid in sorted(direct):
            i=pos[uid]; u=units[i]; seeds=[i]
            if uid in headline:
                j=i+1
                if j<len(units) and same(u,units[j]) and units[j]['type']=='p' and units[j]['id'] not in headline:
                    added.setdefault(units[j]['id'],[]).append({'rule':'headline_next_paragraph','anchor':uid}); seeds.append(j)
                    if j+1<len(units) and same(u,units[j+1]) and units[j+1]['type']=='p' and units[j+1]['id'] not in headline: flags.append({'anchor':uid,'reason':'possible_additional_paragraph'})
                else: flags.append({'anchor':uid,'reason':'headline_without_immediate_paragraph'})
            for k in seeds:
                for v in verse(k): added.setdefault(v,[]).append({'rule':'colon_followed_by_verse','anchor':units[k]['id']})
        added={k:v for k,v in added.items() if k not in direct}; final=direct|added.keys(); after.update(final)
        if direct:
            combinations[tuple(sorted(final))]+=1
            baseline=(root/'documents'/(m['id']+'.md')).read_text(encoding='utf-8'); header=baseline.split('\n## ',1)[0].rstrip()
            refs={t['target'].removeprefix('#') for t in m['direct_targets'] if t['element']=='note'}
            chunks=[]
            for uid in sorted(final,key=pos.get):
                chunk=render(byid[uid]); matched=[n for n in byid[uid]['notes'] if n['xml_id'] in refs]
                if matched: chunk=chunk.replace('\n\n','\n\nRegisterbezogene Randbemerkung(en): '+ '; '.join(n['text'] for n in matched)+'\n\n',1)
                if uid in added: chunk=chunk.replace('\n\n','\n\nStrukturell ergänzter Kontext (ungeprüft).\n\n',1)
                chunks.append(chunk)
            (dest/(m['id']+'.md')).write_text(header+'\n\n'+ '\n'.join(chunks),encoding='utf-8')
            counts['documents']+=1
            if added: counts['expanded_documents']+=1
            for rule in {r['rule'] for v in added.values() for r in v}: counts[rule]+=1
        if flags: counts['documents_with_review_flags']+=1
        rows.append({'id':m['id'],'direct_units':sorted(direct),'added_units':added,'refined_units':sorted(final),'review_flags':flags})
    report={**counts,'baseline_units':len(before),'refined_units':len(after),'new_unique_units':len(after-before),'total_units':len(units),'headline_units_in_source':len(headline),'distinct_refined_combinations':len(combinations),'duplicate_documents_beyond_first':sum(n-1 for n in combinations.values())}
    for name,data in [('refinement_mapping',rows),('refinement_report',report)]: (root/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
