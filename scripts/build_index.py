"""B index entry point, run from any working directory."""
import argparse
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.retrieval.bm25_search import build_index
from src.retrieval.search_service import read_config


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases",type=Path,default=ROOT/"data/processed/cases.jsonl")
    parser.add_argument("--config",type=Path,default=ROOT/"config/retrieval.yaml")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    config=read_config(args.config)
    if config["index"]["fields"]!=["facts","issues"] or config["index"]["language"]!="en":
        parser.error("Only English facts/issues indexing is supported")
    output=args.output or ROOT/config["index"]["path"]
    print(json.dumps(build_index(args.cases,output,**config["bm25"]),ensure_ascii=False))


if __name__=="__main__":
    main()
