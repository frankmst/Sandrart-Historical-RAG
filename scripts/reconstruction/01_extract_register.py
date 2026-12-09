#!/usr/bin/env python3
"""Extract the historical index without modifying the TEI source (stdlib only)."""
import argparse
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import Counter

NS = {'t': 'http://www.tei-c.org/ns/1.0'}
XML_ID = '{http://www.w3.org/XML/1998/namespace}id'
def tag(e):
    return e.tag.rsplit('}', 1)[-1]

def plain(e):
    # Prefer the historical reading; preserve the complete XML separately.
    if tag(e) == 'choice':
        for name in ('orig', 'sic', 'abbr', 'reg', 'corr', 'expan'):
            child = e.find('t:' + name, NS)
            if child is not None:
                return plain(child)
    return (e.text or '') + ''.join((' ' if tag(c) in ('lb','pb','cb') else plain(c)) + (c.tail or '') for c in e)

def clean(s):
    return ' '.join(s.split())

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('--output', type=Path, default=Path('.'))
    args = p.parse_args()
    root = ET.parse(args.source).getroot()
    index = root.find('.//t:div[@type="index"]', NS)
    if index is None:
        p.error('No index division found')
    ids = {e.get(XML_ID): e for e in root.iter() if e.get(XML_ID)}
    entries, issues = [], []
    letter = parent = previous_page = scan = None
    for e in index.iter():
        kind = tag(e)
        if kind == 'pb':
            scan = e.get('facs')
        elif kind == 'head' and re.fullmatch(r'[A-Z]\.', clean(plain(e))):
            letter = clean(plain(e)); parent = None
        elif kind == 'item':
            eid = f'idx-{len(entries)+1:04d}'
            sub = e.get('rend') == 'indented'
            if not sub:
                parent = eid
            raw = clean(plain(e))
            refs = []
            for ref in e.findall('.//t:ref', NS):
                label = clean(plain(ref)); target = ref.get('target')
                page = int(label.rstrip('.')) if re.fullmatch(r'\d+\.?', label) else previous_page if label.lower() in ('ib.', 'ibid.') else None
                previous_page = page
                targets = []
                for t in (target or '').split():
                    node = ids.get(t[1:]) if t.startswith('#') else None
                    targets.append({'target': t, 'resolved': node is not None, 'element': tag(node) if node is not None else None})
                    if node is None:
                        issues.append({'id': eid, 'type': 'unresolved_target', 'target': t})
                if page is None:
                    issues.append({'id': eid, 'type': 'unparsed_page_label', 'label': label})
                refs.append({'label': label, 'page_candidate': page, 'targets': targets})
            if not refs:
                m = re.search(r'(\d+\.?|ibid\.|ib\.)$', raw, re.I)
                candidate = None
                if m:
                    label = m.group(); candidate = int(label.rstrip('.')) if label.rstrip('.').isdigit() else previous_page
                previous_page = candidate
                issues.append({'id': eid, 'type': 'missing_ref', 'page_candidate': candidate})
            else:
                candidate = None
            if sub and parent is None:
                issues.append({'id': eid, 'type': 'orphan_subentry'})
            entities = [{'type': tag(c), 'text': clean(plain(c)), 'references': (c.get('ref') or '').split()} for c in e.iter() if tag(c) in ('persName','placeName','name')]
            entries.append({'id': eid, 'letter': letter, 'level': 'sub' if sub else 'main', 'parent_id': parent if sub else None, 'rend': e.get('rend'), 'register_scan': scan, 'text': raw, 'references': refs, 'unlinked_page_candidate': candidate, 'entities': entities, 'xml': ET.tostring(e, encoding='unicode').strip()})
    counts = Counter(e['level'] for e in entries)
    targets = [t for e in entries for r in e['references'] for t in r['targets']]
    report = {'entries': len(entries), 'levels': dict(counts), 'reference_elements': sum(len(e['references']) for e in entries), 'targets': len(targets), 'resolved_targets': sum(t['resolved'] for t in targets), 'issues_by_type': dict(Counter(i['type'] for i in issues)), 'issues': issues}
    args.output.mkdir(parents=True, exist_ok=True)
    for name, data in [('register.json', {'source': args.source.name, 'entries': entries}), ('register_report.json', report)]:
        (args.output / name).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k != 'issues'}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
