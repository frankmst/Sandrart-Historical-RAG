"""Restore locally licensed quotations from the exact source.json."""
import argparse, hashlib, json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=Path('output/source.json'));p.add_argument('--output',type=Path,default=Path('benchmark_questions.json'));a=p.parse_args()
q=json.loads(Path('benchmark/questions_without_quotes.json').read_text()); expected=q.pop('original_benchmark_sha256')
assert hashlib.sha256(a.source.read_bytes()).hexdigest()==q['source_sha256'], 'Source revision mismatch'
u={x['id']:x['text'] for x in json.loads(a.source.read_text())['units']}
for x in q['questions']:
 for r in x['references']:
  r['quote']=u[r['unit_id']][r['start_char']:r['end_char_exclusive']]
  # Restore original field order.
  order=['unit_id','quote','start_char','end_char_exclusive','start_word','end_word_exclusive','pages']; ordered={k:r[k] for k in order};r.clear();r.update(ordered)
b=(json.dumps(q,ensure_ascii=False,indent=2)+'\n').encode();assert hashlib.sha256(b).hexdigest()==expected,'Benchmark byte hash mismatch';a.output.write_bytes(b)
