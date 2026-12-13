"""B -> C contract: search(query) returns a ranked list, or {ok:false,error:...}."""
import json
from pathlib import Path
from src.extraction.case_features import extract_case_features
from src.retrieval.bm25_search import load_index
from src.retrieval.hybrid_ranker import rerank
from src.retrieval.query_expansion import expand_query, load_vectors
from src.retrieval.tokenizer import tokenize, bilingual_terms

ROOT = Path(__file__).resolve().parents[2]
_CACHE = {}


def read_config(path):
    import yaml
    with Path(path).open(encoding="utf-8-sig") as handle:
        return yaml.safe_load(handle)


class SearchService:
    def __init__(self,index,model=None,config=None):
        self.index, self.model = index, model
        self.config = config or {}

    def explain(self,query):
        if not isinstance(query,dict):
            raise ValueError("query must be dict")
        mode=query.get("mode","M1")
        top_k=query.get("top_k",5)
        if mode not in {"M0","M1","M2","M3"} or not isinstance(top_k,int) or top_k<1:
            raise ValueError("Invalid mode or top_k")
        text=query.get("text")
        features=extract_case_features(text) if text else query
        if features.get("ok") is False:
            raise ValueError(features["error"])
        if mode=="M0":
            if not text:
                raise ValueError("M0 requires original text")
            tokens=tokenize(text)
        else:
            keywords=features.get("keywords",[])
            facts=features.get("facts",[])
            if not isinstance(keywords,list) or not isinstance(facts,list) or any(not isinstance(x,str) for x in keywords+facts):
                raise ValueError("keywords and facts must be list[str]")
            # Keywords have priority. Avoid restoring all removed function words from facts.
            tokens=tokenize(" ".join(keywords)) if keywords else tokenize(" ".join(facts))
            if not tokens:
                raise ValueError("No query terms")
        # 跨语言桥接：案例库以英文为主，中文术语按领域词典映射为英文词后并入查询。
        # 英文输入映射为空，行为不变；该字段写入审计，便于区分"桥接"与"扩展"。
        cross_terms = bilingual_terms(tokens) if query.get("bilingual", True) else []
        if cross_terms:
            tokens = tokens + cross_terms
        settings=self.config.get("query_expansion",{})
        audit=[]
        if mode in {"M2","M3"}:
            audit=expand_query(tokens,settings.get("top_k",3),settings.get("similarity_threshold",0.6),
                               model=self.model,domain_filter=mode=="M3",groups=settings.get("groups"))
        expansions=[a["term"] for a in audit if a["accepted"]]
        base=self.index.scores(tokens)
        extra=self.index.scores(expansions)
        rows=[]
        for case,(bs,bt),(es,et) in zip(self.index.cases,base,extra):
            rows.append({"case_id":case["case_id"],"base_score":bs,"expansion_score":es,
                         "matched_terms":bt,"expansion_terms":expansions,
                         "matched_expansion_terms":et,"source_url":case.get("source_url"),
                         "page_ref":case.get("page_ref"),"case_name":case.get("case_name")})
        result=rerank(rows,{"expansion_weight":settings.get("expansion_weight",0.3)})[:top_k]
        # 展示关键词 = 实际命中案例的检索词反查回的中文术语；
        # 没有命中词可反查时，前端回退到文本抽取的 top_keywords。
        from src.extraction.case_features import keywords_from_matches
        from src.reasoning.zh_localize import localize_display_keywords
        matched_keywords = keywords_from_matches(features, result)
        if matched_keywords:
            features["top_keywords"] = matched_keywords
        # 面向中文用户：英文案情的展示关键词也翻成中文术语（不影响检索词 tokens）
        features["top_keywords"] = localize_display_keywords(features.get("top_keywords"))
        return {"mode":mode,"features":features,"expansion_audit":audit,
                "cross_lingual_terms":cross_terms,"results":result}

    def search(self,query):
        try:
            return self.explain(query)["results"]
        except (ValueError,TypeError,KeyError) as exc:
            return {"ok":False,"error":str(exc)}


def get_service(config_path=None, need_model=False):
    path=Path(config_path or ROOT/"config/retrieval.yaml").resolve()
    config=read_config(path)
    root=ROOT
    index_path=root/config["index"]["path"]
    settings=config.get("query_expansion",{})
    model_path=root/settings.get("model_path","")
    key=(str(path),path.stat().st_mtime_ns,str(index_path),index_path.stat().st_mtime_ns,
         str(model_path),model_path.stat().st_mtime_ns if need_model and model_path.is_file() else None,need_model)
    if key not in _CACHE:
        # 缺词向量文件时降级为领域词典近义词扩展，保证 M2/M3 开箱即用。
        # 若显式配置了可用文件，则优先用预训练词向量（实验口径更严格）。
        use_model = need_model and model_path.is_file()
        model = load_vectors(model_path, settings.get("model_format", "word2vec-text")) if use_model else None
        _CACHE[key] = SearchService(load_index(index_path), model, config)
    return _CACHE[key]


def search(query):
    try:
        return get_service(need_model=isinstance(query,dict) and query.get("mode") in {"M2","M3"}).search(query)
    except (ValueError,KeyError,OSError,ImportError,TypeError) as exc:
        return {"ok":False,"error":str(exc)}
