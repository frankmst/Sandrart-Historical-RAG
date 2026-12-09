#!/usr/bin/env python3
import argparse,json,re,xml.etree.ElementTree as ET
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=Path('output'));o=p.parse_args().output
 s=json.loads((o/'source.json').read_text()); units=[u for u in s['units'] if any((v.get('heading') or '').startswith('Kurtze Erklärung Aller zu diesem Werke') for v in u['sections'])]; assert units,'Section not found'
 groups=[]
 for u in units:
  root=ET.fromstring(u['xml']); t=u['text']; refs=[r.get('target') for r in root.iter() if r.tag.endswith('}ref') and (r.get('target') or '').startswith('#figure-')]
  if root.get('rend')=='headline' and (refs or re.fullmatch(r'(?:Platte\s+)?[A-Z]{1,2}\.',t)):
   groups.append({'title':t,'refs':refs,'units':[]})
  if not groups: groups.append({'title':'Einleitung und Chaos','refs':[],'units':[]})
  groups[-1]['units'].append(u)
 mapping=[]
 def emit(folder,id,title,g,us):
  d=o/folder;d.mkdir(exist_ok=True); lines=['# '+title,'','Joachim von Sandrart: Iconologia Deorum (1680). Digitalisat und Transkription: Deutsches Textarchiv (CC BY-NC 3.0).','','Erschließung: Kupfersticherklärung','', 'Platte: '+g['title'],'','Bildverweise: '+(', '.join(g['refs']) or 'nicht explizit zugeordnet'),'']
  for u in us:
   lines += ['## '+u['id'],'',u['text'],'']
   for n in u['notes']: lines += ['Randbemerkung: '+n['text'],'']
   for pg in u['pages']: lines += ['Quelle: '+str(pg.get('label'))+' – '+str(pg.get('url')),'']
  (d/(id+'.md')).write_text('\n'.join(lines),encoding='utf-8');mapping.append({'id':id,'folder':folder,'unit_ids':[u['id'] for u in us],'figure_refs':g['refs'],'plate':g['title']})
 for i,g in enumerate(groups,1):
  ident=f'plate-{i:02d}';emit('plates',ident,g['title'],g,g['units']); blocks=[]
  for u in g['units']:
   if u['notes'] and u['type']=='p': blocks.append([u])
   elif blocks: blocks[-1].append(u)
  for j,b in enumerate(blocks,1): emit('plate_descriptions',f'{ident}-{j:02d}',' / '.join(n['text'] for n in b[0]['notes']),g,b)
 report={'units':len(units),'words':sum(len(u['text'].split()) for u in units),'plate_documents':len(groups),'description_documents':sum(m['folder']=='plate_descriptions' for m in mapping),'groups_without_explicit_figure_ref':[g['title'] for g in groups if not g['refs']]}
 for name,data in [('plate_mapping',mapping),('plate_report',report)]: (o/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
