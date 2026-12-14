"""Supplement to slide 5. Run from project root; inference only. No app writes."""
from pathlib import Path
import csv, hashlib, json, argparse, sys, os
from collections import defaultdict
from copy import deepcopy
os.environ['OPENBLAS_NUM_THREADS']='1'
HERE = Path(__file__).resolve().parent
THRESHOLDS=(0.60,0.55,0.65) # Tie preference: original project threshold, then lower, then higher.
SOURCE='https://github.com/RaRe-Technologies/gensim-data/releases/download/glove-wiki-gigaword-50/glove-wiki-gigaword-50.gz'
MODELSUM="c289bc5d7f2f02c6dc9f2f9b67641813"

def save(rows, name):
    with name.open('w',encoding='utf-8-sig',newline='') as stream:
        wr=csv.DictWriter(stream,fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)

def dump(x,f):
    f.write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True),'utf-8')

class Neighbors:
    """Freeze model queries, allowing an offline rerun with exact same 20 nearest neighbors."""
    def __init__(self,weights):
        self.table={}
        self.model=None
        if weights is not None:
            from src.retrieval.query_expansion import load_vectors
            if hashlib.md5(weights.read_bytes()).hexdigest()!=MODELSUM:
                raise ValueError("Wrong model checksum, use the original Gensim gzip file")
            self.model=load_vectors(weights,"word2vec-text")
            assert self.model.vector_size==50 and len(self.model.key_to_index)==400000
        else:
            self.table=json.loads((HERE/'vector'/'neighbors.json').read_text('utf-8'))
    def most_similar(self,seed,topn):
        assert topn==20
        if seed not in self.table:
            if self.model is None:raise ValueError(f'New seed {seed}. Rerun with --weights.')
            try:self.table[seed]=[[w,float(s)] for w,s in self.model.most_similar(seed,topn=topn)]
            except KeyError:self.table[seed]=None
        if self.table[seed] is None:raise KeyError(seed)
        return self.table[seed]

def run(args):
    sys.path.insert(0,str(args.project.resolve()))
    from src.retrieval.search_service import SearchService,get_service
    base=get_service()
    vec=Neighbors(args.weights)
    byid={r['case_id']:r for r in base.index.cases}
    groups=defaultdict(list)
    for cid,r in byid.items():
        if r.get('dispute_id'):groups[r['dispute_id']].append(cid)
    eligible={d:sorted(cids) for d,cids in groups.items() if len(cids)>1 and all(byid[i].get('language')=='en' for i in cids)}
    assert len(eligible)==11 and sum(map(len,eligible.values()))==25
    cache={}
    for threshold in THRESHOLDS:
        cfg=deepcopy(base.config)
        cfg["query_expansion"]["similarity_threshold"]=threshold
        service=SearchService(base.index,vec,cfg)
        for group,ids in sorted(eligible.items()):
            for cid in ids:
                row=byid[cid]
                q='\n'.join(row["facts"]+row["issues"])
                targets=set(ids)-{cid}
                for mode in ("M0","M1","M2","M3"):
                    res=service.explain(dict(text=q,mode=mode,top_k=6))
                    ranked=[r["case_id"] for r in res["results"] if r["case_id"]!=cid][:5]
                    pos=next((i for i,x in enumerate(ranked,1) if x in targets),0)
                    accepted=[e['source']+'->'+e['term'] for e in res["expansion_audit"] if e['accepted']]
                    cache[cid,mode,threshold]=dict(dispute=group,query=cid,targets=' '.join(sorted(targets)),method=mode,
                      threshold=threshold if mode in ("M2","M3") else "",top5=" ".join(ranked),first_hit=pos or '',
                      hit=int(pos>0),added_terms=' '.join(accepted),keywords=' '.join(res["features"].get("keywords",[])),
                      matched_expansions=' | '.join(r['case_id']+' '+','.join(r['matched_expansion_terms']) for r in res['results'] if r['case_id'] in ranked and r['matched_expansion_terms']))
    scores=[]
    heldout=[]
    fixed=[]
    for test_group in sorted(eligible):
        validation=[i for group,ids in eligible.items() if group!=test_group for i in ids]
        tst=eligible[test_group]
        assert not (set(tst)&set(validation))
        counts={t:sum(cache[i,"M2",t]['hit'] for i in validation) for t in THRESHOLDS}
        chosen=max(THRESHOLDS,key=lambda x:counts[x])
        scores.append(dict(test_group=test_group,test_ids=' '.join(tst),validation_count=len(validation),
                  val_hits_055=counts[.55],val_hits_060=counts[.6],val_hits_065=counts[.65],chosen=chosen))
        for cid in tst:
            for mode in ("M0","M1","M2","M3"):
                heldout.append(cache[cid,mode,chosen])
                fixed.append(cache[cid,mode,.60])
    report=[]
    for name,rows in [('grouped',heldout),('fixed_060',fixed)]:
        for method in ['M0','M1','M2','M3']:
            part=[r for r in rows if r['method']==method]
            hits=sum(r['hit'] for r in part)
            report.append(dict(experiment=name,method=method,n=len(part),hits=hits,hit_at_5=round(hits/len(part),4),
                     mrr_at_5=round(sum(1/r["first_hit"] for r in part if r["first_hit"])/len(part),6),
                     queries_with_expansion=sum(bool(r['added_terms']) for r in part)))
    dest=args.out
    dest.mkdir(parents=True,exist_ok=True)
    save(scores,dest/'folds.csv')
    save(heldout,dest/'rankings.csv')
    save(report,dest/'summary.csv')
    save(list(cache.values()),dest/'threshold_runs.csv')
    dump(vec.table,dest/'neighbors.json')
    dump(dict(source=SOURCE,md5=MODELSUM,vector='GloVe 50d, fixed',sim_grid=THRESHOLDS,validation_metric='M2 Hit@5',folds=len(scores),
         model_input='pretrained vectors' if args.weights else 'saved neighbors',top_k=3,expansion_weight=.3,
         sha256={p:hashlib.sha256((args.project/p).read_bytes()).hexdigest() for p in
            ['src/retrieval/query_expansion.py','src/retrieval/hybrid_ranker.py','src/extraction/domain_dictionary.py','src/retrieval/search_service.py','config/retrieval.yaml','data/processed/cases.jsonl']}),
         dest/'settings.json')
    print('seeds',len(vec.table))
    for r in report:print(r)
    print('thresholds',[r['chosen'] for r in scores])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path,default=Path.cwd())
    parser.add_argument('--weights',type=Path,default=None)
    parser.add_argument('--out',type=Path,default=HERE/'rerun_vector')
    run(parser.parse_args())
