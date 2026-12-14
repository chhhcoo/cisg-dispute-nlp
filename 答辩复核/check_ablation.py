"""Read-only retrieval checks, for the local CISG course demonstration.
Run with the project's Python. Does not change the application or write human labels.
"""
import argparse
import csv
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import platform
import sys
from unittest.mock import patch

MODES = ["M0", "M1", "direct", "aligned"]
FIELDS = ["task", "query_id", "query", "targets", "method", "top5", "first_hit", "hit5",
          "query_topics", "related_topics", "hits_in_target", "associations_in_target"]


def dump_rows(path, fields, data):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer=csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(data)


def run(root, out):
    sys.path.insert(0, str(root))
    from src.retrieval import aligned
    from src.case_library.reading import HEADINGS
    from src.retrieval.search_service import get_service
    raw = get_service()
    bi = aligned.get_aligned_service()
    cases = sorted(bi.lexical.cases,key=lambda c:c["case_id"])
    def payload(collection):
        return {r["case_id"]:(r["facts"],r["issues"]) for r in collection}
    assert payload(raw.index.cases) == payload(cases), "Rebuild original word index before comparison"
    assert (raw.index.k1,raw.index.b)==(bi.index.k1,bi.index.b)
    index_ids={c["case_id"] for c in bi.index.cases}
    grouped=defaultdict(list)
    for case in cases:
        if case["dispute_id"]:
            grouped[case["dispute_id"]].append(case["case_id"])
    by_id={c["case_id"]:c for c in cases}
    queries=[]
    for case in cases:
        cid=case["case_id"]
        if case.get("language")=="en" and HEADINGS.get(cid):
            queries.append(("ZH_title_to_EN",cid,HEADINGS[cid],{cid},None))
        others=set(grouped.get(case.get("dispute_id"),[]))-{cid}
        if others and case.get("language")=="en" and all(by_id[i]["language"]=="en" for i in others):
            text = "\n".join(case["facts"]+case["issues"])
            queries.append(("EN_dispute_sibling",cid,text,others,cid))

    out.mkdir(exist_ok=True, parents=True)
    all_rows=[]
    for task,cid,q,targets,exclude in queries:
        n=6 if exclude else 5
        for mode in MODES:
            if mode in ("M0","M1"):
                res=raw.explain({"text":q,"mode":mode,"top_k":n})
            elif mode=="direct":
                # Temporarily remove only the mapping to related concepts.
                # Direct concept recognition, BM25, fallback and tie-breaking remain identical.
                with patch.dict(aligned.RELATED,{},clear=True):
                    res=bi.explain(q,top_k=n)
                assert not res["related"]
            else:
                res=bi.explain(q,top_k=n)
            top=[r for r in res["results"] if r["case_id"]!=exclude][:5]
            hit=next((i for i,r in enumerate(top,1) if r["case_id"] in targets),None)
            target=top[hit-1] if hit else {}
            ids=" ".join(r["case_id"] for r in top)
            all_rows.append(dict(task=task,query_id=cid,query=q,targets=" ".join(sorted(targets)),method=mode,
                    top5=ids,first_hit=hit,hit5=int(hit is not None),
                    query_topics=" ".join(res.get("query_topics",[])),
                    related_topics=" ".join(res.get("related",[])),
                    hits_in_target=" ".join(target.get("matched_terms",[])),
                    associations_in_target=" ".join(target.get("matched_expansion_terms",[]))))
    summary=[]
    comparison={}
    for task in sorted({q[0] for q in queries}):
        compare=defaultdict(dict)
        for mode in MODES:
            rows=[row for row in all_rows if row["task"]==task and row["method"]==mode]
            for r in rows:
                compare[r["query_id"]][mode]=r
            n=len(rows)
            count=sum(r["hit5"] for r in rows)
            summary.append(dict(task=task,method=mode,n=n,hits=count,hit_at_5=round(count/n,6),
                            no_results=sum(not r["top5"] for r in rows),
                            mrr_at_5=round(sum(1/r["first_hit"] for r in rows if r["hit5"])/n,6)))
        assert all(len(v)==len(MODES) for v in compare.values())
        comparison[task]={}
        for a,b in [("M0","M1"),("M0","aligned"),("direct","aligned")]:
            diff={k:[c for c,v in compare.items() if v[b]["hit5"]-v[a]["hit5"]==sign] for k,sign in (("gain",1),("loss",-1))}
            diff["top5_changed"]=sum(v[a]["top5"]!=v[b]["top5"] for v in compare.values())
            comparison[task][a+"_vs_"+b]=diff
    files=["data/processed/cases.jsonl","data/interim/extracted_text/bm25_index.json",
           "src/case_library/reading.py","src/extraction/terms.py","src/extraction/case_features.py",
           "src/retrieval/tokenizer.py","src/retrieval/bm25_search.py","src/retrieval/search_service.py",
           "src/retrieval/aligned.py","config/retrieval.yaml"]
    settings=dict(python=platform.python_version(),top_k=5,k1=bi.index.k1,b=bi.index.b,related_weight=.3,
                  raw_index=len(cases),concept_index=len(index_ids),ranking_is_deterministic=True,
                  title_targets_not_in_concept_index=[cid for t,cid,*_ in queries if t=="ZH_title_to_EN" and cid not in index_ids],
                  multi_record_english_groups=len({by_id[cid]["dispute_id"] for t,cid,*_ in queries if t=="EN_dispute_sibling"}),
                  sha256={name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in files})
    # No raw English excerpts in the shareable file. The script rebuilds each from the local record.
    for r in all_rows:
        if r["task"]=="EN_dispute_sibling":
            r["query"]="facts + issues of "+r["query_id"]
    dump_rows(out/"rankings.csv",FIELDS,all_rows)
    dump_rows(out/"summary.csv",list(summary[0]),summary)
    for file,content in [("paired_changes.json",comparison),("settings.json",settings)]:
        (out/file).write_text(json.dumps(content,ensure_ascii=False,indent=2),encoding="utf-8")
    for r in summary:print(r)
    for task in comparison:
        print(task,"extension:",comparison[task]["direct_vs_aligned"])
    print("Number of groups",settings["multi_record_english_groups"],"ZH targets outside concept index",len(settings["title_targets_not_in_concept_index"]))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project",type=Path,default=Path.cwd(),help="Project root containing src/ and data/")
    parser.add_argument("--out",type=Path,default=Path(__file__).resolve().parent/"rerun")
    args=parser.parse_args()
    run(args.project.resolve(),args.out.resolve())
