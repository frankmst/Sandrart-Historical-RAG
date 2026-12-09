#!/usr/bin/env python3
import argparse, json
from pathlib import Path
from collections import Counter

def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=Path('output')); a=p.parse_args(); root=a.output
    reg=json.loads((root/'register.json').read_text()); src=json.loads((root/'source.json').read_text())
    units={u['id']:u for u in src['units']}; entries={e['id']:e for e in reg['entries']}; anchors=src['anchors']
    mapping=[]; unresolved=[]; counts=Counter(); covered=set(); candidate_covered=set()
    for folder in ('documents','candidates'):
        (root/folder).mkdir(exist_ok=True)
    def render(e, ids, refs, quality):
        lines=['# '+e['text'],'', 'Quelle: Joachim von Sandrart, Iconologia Deorum, Nürnberg 1680. Digitale Transkription: Deutsches Textarchiv (CC BY-NC 3.0).', '', 'Register-ID: '+e['id'], 'Zuordnung: '+quality]
        if e['parent_id']: lines += ['Übergeordneter Registereintrag (nach Einrückung): '+entries[e['parent_id']]['text']]
        lines += ['','Registerverweise: '+ '; '.join(r['target'] for r in refs),'']
        for uid in sorted(ids):
            u=units[uid]; lines += ['## '+uid,'']
            for page in u['pages']: lines += ['- ['+str(page['label'] or page['scan'])+']('+page['url']+')']
            lines += ['',u['text'],'']
            for n in u['notes']: lines += ['- Notiz ('+str(n['place'])+', '+str(n['xml_id'] or 'ohne ID')+'): '+n['text']]
            for g in u['graphics']: lines += ['- Abbildungsreferenz: '+str(g)]
            lines += ['']
        return '\n'.join(lines)+'\n'
    for e in entries.values():
        direct=set(); indirect=set(); dr=[]; ir=[]; issues=[]
        for r in e['references']:
            for t in r['targets']:
                target=t['target']; ids=set(anchors.get(target.removeprefix('#'),[])) & units.keys(); kind=t['element']
                if ids and kind in ('note','p','lg','l'):
                    direct.update(ids); dr.append(t); counts['direct_targets']+=1
                elif ids and kind in ('pb','div'):
                    indirect.update(ids); ir.append(t); counts['indirect_targets']+=1
                else:
                    issues.append({'target':target,'label':r['label'],'page_candidate':r['page_candidate'],'reason':'no_supported_anchor'}); counts['unresolved_targets']+=1
        if not e['references']: issues.append({'reason':'missing_ref','page_candidate':e['unlinked_page_candidate']})
        for folder,ids,refs,q in [('documents',direct,dr,'A – direkt, semantisch ungeprüft'),('candidates',indirect,ir,'B – indirekt, nicht freigegeben')]:
            path=root/folder/(e['id']+'.md')
            if ids: path.write_text(render(e,ids,refs,q),encoding='utf-8'); counts[folder]+=1
            elif path.exists(): path.unlink()
        covered.update(direct); candidate_covered.update(indirect)
        mapping.append({'id':e['id'],'direct_units':sorted(direct),'candidate_units':sorted(indirect),'direct_targets':dr,'candidate_targets':ir,'issues':issues})
        if issues: unresolved.append({'id':e['id'],'text':e['text'],'issues':issues})
    report={'entries':len(entries),**counts,'entries_with_issues':len(unresolved),'entries_without_direct_document':len(entries)-counts['documents'],'direct_units':len(covered),'candidate_units':len(candidate_covered),'candidate_only_units':len(candidate_covered-covered),'total_units':len(units)}
    for name,data in [('document_mapping',mapping),('unresolved',unresolved),('document_report',report)]: (root/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
