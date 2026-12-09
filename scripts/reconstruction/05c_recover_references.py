#!/usr/bin/env python3
"""Suggest repairs to unresolved register references; never modify source data."""
import argparse, json, re, unicodedata, math
from pathlib import Path
from collections import Counter, defaultdict
from difflib import SequenceMatcher

def tokens(s):
    s=unicodedata.normalize('NFKD',s.casefold().replace('ſ','s'))
    s=''.join(c for c in s if not unicodedata.combining(c))
    s=s.replace('th','t').replace('ey','ei').replace('ck','k')
    return re.findall(r'[a-z]+',s)
STOP=set(tokens('der die das den dem des ein eine einer eines und oder von zu zum zur in im auf aus mit bey bei ist sind seyn war wird werden wurde hat haben er sie es ihm ihme ihr ihnen sein seine seiner wie warum warumb welcher welche welches auch als so sich nicht noch nur blatt blat ibid ib bedeutet genennet genannt'))
def terms(s): return set(w for w in tokens(s) if len(w)>=3 and w not in STOP)
def sim(a,b):
    if a==b:return 1.0
    if min(len(a),len(b))>=4 and (a.startswith(b) or b.startswith(a)) and abs(len(a)-len(b))<=3:return .9
    if min(len(a),len(b))>=5:
        x=SequenceMatcher(None,a,b).ratio()
        if x>=.85:return x*.85
    return 0

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=Path('output'));a=p.parse_args();o=a.output
    r=json.loads((o/'register.json').read_text());s=json.loads((o/'source.json').read_text()); entries={e['id']:e for e in r['entries']}; units=s['units']; pages=s['pages']; byid={p['xml_id']:p for p in pages if p['xml_id']}; bynum=defaultdict(list); byscan=defaultdict(list)
    for p in pages:
        if p['printed_page'] is not None:bynum[p['printed_page']].append(p)
    for u in units:
        for p in u['pages']:byscan[p['scan']].append(u)
    vocab={u['id']:(terms(u['text']),terms(' '.join(n['text'] for n in u['notes']))) for u in units}; df=Counter(w for t,n in vocab.values() for w in t|n)
    cases=[]
    for e in entries.values():
        refs=[(ref,t) for ref in e['references'] for t in ref['targets'] if not t['resolved']]
        if not e['references']:refs=[({'page_candidate':e.get('unlinked_page_candidate'),'label':None},{'target':None})]
        for ref,t in refs:
            target=t['target']; num=ref.get('page_candidate'); m=re.fullmatch(r'#?(?:a|hi|n|p|pb-)(\d+)(?:\.\d+)?',target or ''); inferred=byid.get('pb-'+m[1]) if m else None
            exact=s['anchors'].get((target or '').lstrip('#'),[]) if target else []
            selected={}; reason='no_page'
            if inferred and num is not None and inferred['printed_page']==num:
                selected[inferred['scan']]=inferred;reason='id_and_page_agree'
            else:
                for pg in bynum.get(num,[]):selected[pg['scan']]=pg
                if inferred:selected[inferred['scan']]=inferred
                if selected:reason='page_conflict' if inferred and num is not None else 'id_only' if inferred else 'printed_page_only'
            parent=entries.get(e.get('parent_id'),{}); q=terms(e['text']); parent_terms=terms(parent.get('text',''))-q
            pool={u['id']:u for scan in selected for u in byscan[scan]}; pool.update({u['id']:u for u in units if u['id'] in exact})
            ranked=[]
            for uid,u in pool.items():
                body,notes=vocab[uid]; matches=[];score=0; denom=0
                for word,weight in [(w,1) for w in sorted(q)]+[(w,.25) for w in sorted(parent_terms)]:
                    weight*=1+math.log((len(units)+1)/(df[word]+1));denom+=weight
                    b=max((sim(word,v) for v in body),default=0);n=max((sim(word,v) for v in notes),default=0); val=max(b,n)
                    score+=weight*val
                    if val:matches.append({'term':word,'body':round(b,3),'note':round(n,3)})
                ranked.append({'unit_id':uid,'score':round(score/denom,4) if denom else 0,'exact_anchor':uid in exact,'matches':matches,'text':u['text'],'notes':[n['text'] for n in u['notes']],'pages':u['pages']})
            ranked.sort(key=lambda x:(-x['exact_anchor'],-x['score'],x['unit_id']))
            cases.append({'case_id':f'rec-{len(cases)+1:03d}','entry_id':e['id'],'register_text':e['text'],'parent_text':parent.get('text'),'original_target':target,'printed_page':num,'page_reason':reason,'inferred_page':inferred,'search_pages':list(selected.values()),'candidate_count':len(ranked),'candidates':ranked,'status':'pending_review','approved_unit_ids':[]})
    report={'cases':len(cases),'invalid_targets':sum(c['original_target'] is not None for c in cases),'missing_reference':sum(c['original_target'] is None for c in cases),'page_reasons':dict(Counter(c['page_reason'] for c in cases)),'cases_with_candidates':sum(bool(c['candidates']) for c in cases),'cases_with_positive_match':sum(any(x['score']>0 for x in c['candidates']) for c in cases),'approved':0}
    for name,data in [('recovery_candidates.json',cases),('recovery_report.json',report)]: (o/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    lines=['# Referenzrekonstruktion – manuelle Prüfung','Alle Vorschläge sind ungeprüft. Scores sind lexikalische Rangwerte, keine Wahrscheinlichkeiten.','']
    for c in cases:
        lines += [f"## {c['case_id']} – {c['entry_id']}",c['register_text'],f"Ziel: {c['original_target']} | Seite: {c['printed_page']} | {c['page_reason']} | Kandidaten: {c['candidate_count']}",'']
        for x in c['candidates'][:3]:
            lines += [f"### {x['unit_id']} – Score {x['score']}",x['text'],'Randbemerkungen: '+'; '.join(x['notes']),'Seiten: '+', '.join(p['url'] for p in x['pages']),'']
        lines += ['Entscheidung: offen','']
    (o/'recovery_review.md').write_text('\n'.join(lines));print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
