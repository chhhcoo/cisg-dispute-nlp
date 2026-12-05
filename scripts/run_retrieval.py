"""B four-configuration runs and schema-compatible annotation pool."""
import argparse,csv,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.retrieval.search_service import get_service

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--queries",required=True,type=Path)
    p.add_argument("--config",type=Path,default=ROOT/"config/retrieval.yaml")
    p.add_argument("--modes",nargs="+",choices=["M0","M1","M2","M3"],default=["M0","M1"])
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--split",choices=["smoke","dev","test"],required=True)
    a=p.parse_args()
    queries=[json.loads(s) for s in a.queries.read_text(encoding="utf-8-sig").splitlines() if s.strip()]
    if not queries or len({q["query_id"] for q in queries})!=len(queries):p.error("Empty queries or duplicate query_id")
    if a.split!="smoke" and any(not q.get("dispute_id") for q in queries):p.error("dev/test queries require checked dispute_id")
    service=get_service(a.config,bool(set(a.modes)&{"M2","M3"}))
    records,pool=[],set()
    for q in queries:
        for mode in a.modes:
            result=service.explain({"text":q["text"],"mode":mode,"top_k":5})
            result["query_id"]=q["query_id"];records.append(result)
            pool.update((q["query_id"],row["case_id"]) for row in result["results"])
    a.output.mkdir(parents=True,exist_ok=True)
    (a.output/"rankings.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in records),encoding="utf-8")
    with (a.output/"retrieval_labels.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f);w.writerow(["query_id","case_id","relevance","annotator","note"])
        for key in sorted(pool):w.writerow([*key,"","",""])
    def digest(path):
        h=hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
        return h.hexdigest()
    provenance={"split":a.split,"modes":a.modes,"config":service.config,"query_sha256":digest(a.queries),
                "index_sha256":digest(ROOT/service.config["index"]["path"])}
    if set(a.modes)&{"M2","M3"}:provenance["model_sha256"]=digest(ROOT/service.config["query_expansion"]["model_path"])
    (a.output/"config.json").write_text(json.dumps(provenance,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"{len(records)} runs; {len(pool)} judgments required")
if __name__=="__main__":main()
