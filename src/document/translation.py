"""Per-document opt-in translation of extracted sentences. No disk cache."""
from html import unescape
import requests
import threading
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import os
import re
from concurrent.futures import ThreadPoolExecutor


EXAMPLE = {
    "The seller disputed the inspection report.": "卖方对检验报告提出异议。",
    "The buyer requested replacement and damages under the sales contract.":
        "买方依据买卖合同要求更换货物并赔偿损失。",
    "The parties disagreed about whether the buyer gave notice within a reasonable time.":
        "双方对买方是否在合理期限内发出通知存在争议。",
}
LOCAL = os.environ.get("CISG_LOCAL_TRANSLATOR", "")
if LOCAL not in ("http://127.0.0.1:5000/translate", "http://localhost:5000/translate"):
    LOCAL = ""


def parts(s, limit=420):
    while len(s) > limit:
        cut = max(s.rfind(x, 0, limit) for x in (" ", "。", ",", "，", "、", "\n"))
        cut = cut + 1 if cut > limit//2 else limit
        yield s[:cut]
        s = s[cut:]
    if s:
        yield s


_per_thread = threading.local()


def session():
    if not hasattr(_per_thread, "http"):
        http = requests.Session()
        retry = Retry(total=2, backoff_factor=0.15, status_forcelist=(502,503,504),
                      respect_retry_after_header=False)
        http.mount("https://", HTTPAdapter(max_retries=retry))
        _per_thread.http = http
    return _per_thread.http


SOURCES = {"英语":"en", "法语":"fr", "德语":"de", "西班牙语":"es", "意大利语":"it",
           "葡萄牙语":"pt", "日语":"ja", "韩语":"ko", "俄语":"ru", "阿拉伯语":"ar",
           "荷兰语":"nl", "波兰语":"pl", "土耳其语":"tr", "越南语":"vi", "泰语":"th"}


def translate(sentence, source="auto"):

    if len(sentence)>6000:
        raise ValueError("excerpt too long")
    output = []
    for piece in parts(sentence, 120 if source!="auto" else 420):
        if not any(ch.isalpha() for ch in piece):
            output.append(piece)
            continue
        if LOCAL:
            response = session().post(LOCAL, json=dict(q=piece,source="auto",target="zh",format="text"),
                                      timeout=8, allow_redirects=False)
        elif source in SOURCES.values():
            response = session().get("https://api.mymemory.translated.net/get",
                                     params={"langpair":source+"|zh-CN","q":piece},
                                     timeout=(3,6),allow_redirects=False)
        else:
            params = dict(client="gtx",sl="auto",tl="zh-CN",dt="t",q=piece)
            response = session().get("https://translate.googleapis.com/translate_a/single",
                                     params=params,timeout=(3,6),allow_redirects=False)
        response.raise_for_status()
        payload = response.json()
        if LOCAL:
            text = payload["translatedText"]
        elif source in SOURCES.values():
            if str(payload.get("responseStatus")) != "200" or payload.get("quotaFinished"):
                raise ValueError("translation service unavailable")
            # Translation memories can rank a different, shorter sentence above
            # the machine translation. Only accept the submitted source verbatim.
            exact = [r for r in payload.get("matches", [])
                     if unescape(r.get("segment") or "").strip() == piece.strip()
                     and r.get("translation")]
            if exact:
                text = unescape(exact[0]["translation"])
            elif float(payload["responseData"].get("match", 0)) == 1:
                text = unescape(payload["responseData"]["translatedText"])
            else:
                raise ValueError("only approximate matches")

        else:
            text = "".join(row[0] for row in payload[0] if row and row[0])
        if not text.strip():
            raise ValueError("empty response")
        output.append(text.strip())
    value = "".join(output)
    if value.strip() == sentence.strip() or not re.search(r"[\u3400-\u9fff]", value):
        raise ValueError("no Chinese translation")
    return value


def fill_translations(items, cache, source="auto"):
    todo = list(dict.fromkeys(i["sentence"] for i in items
                              if i["language"]!="中文" and i["sentence"] not in cache))
    def one(s):
        try:
            return translate(s,source)
        except (OSError, ValueError, TypeError, IndexError, KeyError, AttributeError):
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        for s, translated in zip(todo, pool.map(one,todo[:12])):
            if translated:
                cache[s] = translated
    return sum(s not in cache for s in todo[:12])
