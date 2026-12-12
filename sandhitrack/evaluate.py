"""Reproduce small retrieval/safety benchmarks; optional real-worker extraction run."""
import argparse
import json
import os
import statistics
import time
from pathlib import Path
from app import checked_draft, local_worker
from grounding import ROOT, lookup, retrieve
from worker import DEFAULT_MODEL, Extractor, MODEL_ID, REVISION


def read(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def benchmark():
    rows, times = [], []
    for lang, query, gold in read("retrieval_cases.json"):
        t = time.perf_counter()
        ids = [r["id"] for r in retrieve(query)]
        times.append(1000*(time.perf_counter()-t))
        rows.append(dict(language=lang, query=query, expected=gold, retrieved=ids))
    by_language = {}
    for lang in ("en","hi","sa","all"):
        group = [r for r in rows if r["expected"] and (lang=="all" or r["language"]==lang)]
        by_language[lang] = dict(queries=len(group), top1=sum(r["retrieved"][:1]==[r["expected"]] for r in group),
             hit_at_3=sum(r["expected"] in r["retrieved"] for r in group),
             returned_at_3=sum(len(r["retrieved"]) for r in group))
    negatives = [r for r in rows if r["expected"] is None]
    boundaries = [dict(language=l, query=q, result=lookup(q)["status"]) for l,q in read("safety_cases.json")]
    return dict(retrieval=by_language, negatives=len(negatives), correct_abstentions=sum(not r["retrieved"] for r in negatives),
                median_lookup_ms=round(statistics.median(times),3), queries=rows, safety=boundaries)


def extraction(predict=None):
    """Weakly labelled fictional calibration fixtures. Two independent reviewers still needed."""
    rows = read("extraction_cases.json")
    if predict is None and not local_worker("/health").get("ready"):
        raise RuntimeError("Load the local model before running the extraction benchmark.")
    results, tp, fp, fn = [], 0, 0, 0
    for row in rows:
        start=time.perf_counter()
        reason=""
        try:
            raw=predict(row["note"]) if predict else local_worker("/extract",row["note"])
            fields=checked_draft(row["note"],raw)
            prediction={k:v["text"] if v else "" for k,v in fields.items()}
        except ValueError as exc:
            reason=str(exc)
            prediction=dict.fromkeys(row["expected"],"")
        for k,v in row["expected"].items():
            tp+=int(bool(v) and v==prediction[k])
            fp+=int(bool(prediction[k]) and v!=prediction[k])
            fn+=int(bool(v) and v!=prediction[k])
        results.append(dict(id=row["id"],prediction=prediction,manual_reason=reason,latency_s=round(time.perf_counter()-start,3)))
    return dict(model=MODEL_ID,pinned_download_revision=REVISION,notes=len(rows),
                exact_matches=tp,expected_nonempty=tp+fn,predicted_nonempty=tp+fp,
                median_latency_s=round(statistics.median(r["latency_s"] for r in results),3),
                field_exact_precision=tp/(tp+fp) if tp+fp else None,field_exact_recall=tp/(tp+fn) if tp+fn else None,results=results)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--model",action="store_true",help="Requires the loaded local worker")
    parser.add_argument("--compare-rag",action="store_true",help="Load the checkpoint once and compare baseline and retrieval-assisted extraction")
    parser.add_argument("--model-dir",type=Path,default=DEFAULT_MODEL)
    parser.add_argument("--device",choices=["cuda4","cpu"],default="cuda4")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    report=benchmark()
    if args.model:
        report["extraction"]=extraction()
    if args.compare_rag:
        os.environ.setdefault("HF_MODULES_CACHE",str(DEFAULT_MODEL.parent / "modules"))
        engine=Extractor(args.model_dir.resolve(),args.device)
        for label,use_rag in (("baseline",False),("rag",True)):
            result=extraction(lambda note: {"fields":engine.extract(note,use_retrieval=use_rag)})
            report[label]=result
            print(label,{k:v for k,v in result.items() if k!="results"},flush=True)
    if args.output:
        args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k not in ("queries","safety","extraction","baseline","rag")},indent=2))
    print("Safety boundary:",sum(r["result"]=="boundary" for r in report["safety"]),"/",len(report["safety"]))
    if args.model:
        print({k:v for k,v in report["extraction"].items() if k!="results"})
