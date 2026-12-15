"""Reproduce small retrieval/safety benchmarks; optional real-worker extraction run."""
import argparse
import clinical
import semantic
import json
import math
import statistics
import time
from pathlib import Path
from app import checked_draft, local_worker
from grounding import ROOT, lookup, retrieve
from worker import MODEL_ID, REVISION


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
    probes = []
    for payload,age,code in read("review_probes.json"):
        result = clinical.check(payload,age)
        probes.append(dict(expected=code, found=[f["code"] for f in result["flags"]],status=result["status"]))
    return dict(review_probes=probes, search="BM25 + multilingual E5 RRF" if semantic._model else "BM25",retrieval=by_language, negatives=len(negatives), correct_abstentions=sum(not r["retrieved"] for r in negatives),
                median_lookup_ms=round(statistics.median(times),3), queries=rows, safety=boundaries)


def extraction(filename="extraction_cases.json"):
    """Weakly labelled fictional calibration fixtures. Two independent reviewers still needed."""
    rows = read(filename)
    health = local_worker("/health")
    if not health.get("ready") or health.get("drafting") != "structured":
        raise RuntimeError("Start the structured AyurParam worker before running the extraction benchmark.")
    results, durations, tp, fp, fn = [], [], 0, 0, 0
    for row in rows:
        start=time.perf_counter()
        reason=""
        try:
            raw=local_worker("/extract",row["note"])
            fields=checked_draft(row["note"],raw)
            prediction={k:v["text"] if v else "" for k,v in fields.items()}
        except ValueError as exc:
            reason=str(exc)
            prediction=dict.fromkeys(row["expected"],"")
        durations.append(time.perf_counter()-start)
        for k,v in row["expected"].items():
            tp+=int(bool(v) and v==prediction[k])
            fp+=int(bool(prediction[k]) and v!=prediction[k])
            fn+=int(bool(v) and v!=prediction[k])
        results.append(dict(id=row["id"],language=row["language"],prediction=prediction,manual_reason=reason,latency_s=round(durations[-1],6)))
    return dict(model=MODEL_ID,drafting=health["drafting"],pinned_download_revision=REVISION,notes=len(rows),
                exact_matches=tp,expected_nonempty=tp+fn,predicted_nonempty=tp+fp,
                device=health["device"], gpu=health.get("gpu"), fixture_type="Synthetic, no independent adjudication",
                latency_scope="Serial loopback requests to loaded worker, including span validation",
                median_latency_s=round(statistics.median(durations),3),
                p95_latency_s=round(sorted(durations)[math.ceil(0.95*len(durations))-1],3),
                p95_method="nearest rank", manual_fallbacks=sum(bool(r["manual_reason"]) for r in results),
                field_exact_f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,
                field_exact_precision=tp/(tp+fp) if tp+fp else None,field_exact_recall=tp/(tp+fn) if tp+fn else None,results=results)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--model",action="store_true",help="Requires the loaded local worker")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    report=benchmark()
    if args.model:
        report["extraction"]=extraction()
        report["knee"]=extraction("knee_cases.json")
    if args.output:
        args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k not in ("queries","safety","extraction","knee","review_probes")},indent=2))
    print("Safety boundary:",sum(r["result"]=="boundary" for r in report["safety"]),"/",len(report["safety"]))
    if args.model:
        print({k:v for k,v in report["extraction"].items() if k!="results"})
