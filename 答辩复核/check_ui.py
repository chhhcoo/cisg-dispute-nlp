"""在项目根目录启动 Streamlit 的 AppTest，测试内置示例，不点击保存审核。"""
from pathlib import Path
import sys
from streamlit.testing.v1 import AppTest
sys.path.insert(0,str(Path.cwd()))
def check(at):
    assert not list(at.exception),[e.message for e in at.exception]
    assert not list(at.error),[e.value for e in at.error]
a=AppTest.from_file(str(Path("src/app/app.py").resolve()),default_timeout=50).run()
check(a)
print([b.label for b in a.button])
for n in (0,2):
    a.button(key="sample_"+str(n)).click().run()
    check(a)
    a.button(key="analyze").click().run()
    check(a)
    r=a.session_state['analysis']
    print(n, r["results"][0]["case_id"],len(r["results"]),len(r["candidates"]),[v["status"] for v in r["candidates"]])
    assert (r["results"][0]["case_id"],len(r["candidates"]))==[("CISG-4973",4),("CISG-1405",0)][n//2]
b=AppTest.from_string("from src.app.components.document_page import render_document_page\nrender_document_page()",default_timeout=50).run()
check(b)
next(button for button in b.button if "试读示例文档" in button.label).click().run()
check(b)
print("document", [o.label for o in b.button], [o.label for o in b.get('segmented_control')])
r=b.session_state["document_result"]
assert r["summary"] and r["keywords"]
print('document OK, keywords',len(r['keywords']))
print("Passed")
