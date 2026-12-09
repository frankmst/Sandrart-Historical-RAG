#!/usr/bin/env python3
"""Evaluate frozen reference spans with the unmodified Tutor BM25 retriever."""
import argparse, csv, hashlib, json, sys, time
from pathlib import Path
from statistics import mean
from collections import defaultdict

def load(p): return json.loads(p.read_text(encoding='utf-8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def spans(chunks):
    out=defaultdict(list)
    for c in chunks:
        for s in c['source_spans']: out[s['unit_id']].append((s['start_word'],s['end_word_exclusive']))
    return out

def covered(ref, index):
    pos=ref['start_word']; end=ref['end_word_exclusive']
    for a,b in sorted(index.get(ref['unit_id'], [])):
        if a>pos: break
        pos=max(pos,b)
        if pos>=end: return True
    return False

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tutor',type=Path,required=True); p.add_argument('--output',type=Path,default=Path('output')); p.add_argument('--questions',type=Path,default=Path('benchmark_questions.json')); p.add_argument('--results',type=Path,default=Path('evaluation_retrieval')); a=p.parse_args()
    sys.path.insert(0,str(a.tutor.resolve())); from backend.retrieval import CourseRetriever
    bench=load(a.questions); export=load(a.output/'tutor_export_report.json'); source_path=a.output/'source.json'; source=load(source_path)
    if not sha(source_path)==bench['source_sha256']==export['source_sha256']: raise ValueError('Source hash mismatch')
    units={u['id']:u['text'] for u in source['units']}; qs=bench['questions']; assert len(qs)==50 and len({q['id'] for q in qs})==50
    for q in qs:
        assert q['references']
        for r in q['references']:
            t=units[r['unit_id']]; assert t[r['start_char']:r['end_char_exclusive']]==r['quote']; assert 0<=r['start_word']<r['end_word_exclusive']<=len(t.split())
    rows=[]; details=[]; timings=[]; ks=(1,2,3,5,10)
    for entry in export['courses']:
        v=entry['variant']; path=a.tutor/'data/courses'/entry['course_id']/'course.json'
        if sha(path)!=entry['course_sha256']: raise ValueError('Course hash mismatch: '+v)
        retr=CourseRetriever(path); assert len(retr.chunks)==entry['chunks']; corpus=spans(retr.chunks)
        for q in qs:
            refs=q['references']; available=sum(covered(r,corpus) for r in refs)
            start=time.perf_counter(); hits=retr.lexical_search(q['question'],max(ks)); elapsed=(time.perf_counter()-start)*1000
            timings.append(dict(variant=v,question_id=q['id'],search_top10_ms=elapsed))
            details.append(dict(variant=v,question_id=q['id'],hits=[dict(id=h['id'],score=h['score'],section=h['section'],text=h['text'],source_spans=h['source_spans']) for h in hits]))
            for k in ks:
                selected=hits[:k]; found=sum(covered(r,spans(selected)) for r in refs)
                rank=next((i for i in range(1,len(selected)+1) if any(covered(r,spans(selected[:i])) for r in refs)),None)
                rows.append(dict(variant=v,question_id=q['id'],category=q['category'],k=k,reference_count=len(refs),available_references=available,found_references=found,hit=int(found>0),recall_absolute=found/len(refs),recall_corpus=found/available if available else None,mrr=1/rank if rank else 0,context_words=sum(len(h['text'].split()) for h in selected),returned=len(selected)))
    summary=[]
    for v in [e['variant'] for e in export['courses']]:
        for k in ks:
            for category in ['all']+sorted({q['category'] for q in qs}):
                group=[r for r in rows if r['variant']==v and r['k']==k and (category=='all' or r['category']==category)]
                valid=[r['recall_corpus'] for r in group if r['recall_corpus'] is not None]
                summary.append(dict(variant=v,k=k,category=category,questions=len(group),questions_without_reference=sum(r['available_references']==0 for r in group),hit_rate=mean(r['hit'] for r in group),recall_absolute=mean(r['recall_absolute'] for r in group),recall_corpus=mean(valid) if valid else None,mrr=mean(r['mrr'] for r in group),mean_context_words=mean(r['context_words'] for r in group)))
    a.results.mkdir(parents=True,exist_ok=False)
    for name,data in [('per_question',rows),('summary',summary),('timings',timings)]:
        with (a.results/(name+'.csv')).open('w',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(data[0])); w.writeheader(); w.writerows(data)
    (a.results/'hits.json').write_text(json.dumps(details,ensure_ascii=False,indent=2),encoding='utf-8')
    report=dict(questions=len(qs),configurations=len(rows),searches=len(timings),benchmark_sha256=sha(a.questions),retriever_sha256=sha(a.tutor/'backend/retrieval.py'),source_sha256=sha(source_path),method='Full reference word span covered by union of retrieved spans; reciprocal rank of first prefix completing any reference; macro averages; undefined corpus recall excluded; timings for top10 only; initial non-exhaustive references.',summary=[r for r in summary if r['category']=='all'])
    (a.results/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
