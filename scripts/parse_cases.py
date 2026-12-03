"""批量解析 PDF 为全文。负责人：A

用法（仓库根目录）：python scripts/parse_cases.py

输入：data/raw/pdfs/ 下的 135 个案例 PDF
输出：data/interim/extracted_text/<文件名 stem>.txt（UTF-8）

实现说明：
- 优先用 PyMuPDF（fitz），未安装时自动回退到 pypdf；至少装一个即可。
- 按页提取文本，用 --- PAGE n --- 标记页码，便于后续 page_ref 定位。
- 保留原始文本，不做清洗（清洗由 src/document/preprocessing.py 负责）。
- 解析失败的文件写入解析日志，不中断批处理。
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "data/raw/pdfs"
OUT_DIR = ROOT / "data/interim/extracted_text"
LOG_PATH = ROOT / "data/interim/parse_log.txt"


def _reader():
    """返回 (后端名, callable)，callable 接收 path 返回按页文本列表。"""
    try:
        import fitz  # PyMuPDF

        def read(path):
            doc = fitz.open(str(path))
            pages = [page.get_text() for page in doc]
            doc.close()
            return pages

        return "PyMuPDF", read
    except ImportError:
        pass
    try:
        from pypdf import PdfReader

        def read(path):
            reader = PdfReader(str(path))
            return [(page.extract_text() or "") for page in reader.pages]

        return "pypdf", read
    except ImportError:
        sys.exit("需要安装 PyMuPDF 或 pypdf 之一：pip install pypdf")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    backend, read = _reader()
    pdfs = sorted(PDF_DIR.glob("*.pdf"))
    print("解析后端：%s；待解析 PDF：%d 个" % (backend, len(pdfs)))

    ok, failed = 0, []
    for path in pdfs:
        try:
            pages = read(path)
            body = "\n".join(
                "--- PAGE %d ---\n%s" % (i + 1, text) for i, text in enumerate(pages)
            )
            (OUT_DIR / (path.stem + ".txt")).write_text(body, encoding="utf-8")
            ok += 1
        except Exception as exc:  # 单个文件失败不中断
            failed.append((path.name, str(exc)))

    LOG_PATH.write_text(
        "\n".join("%s\t%s" % item for item in failed) or "(无失败)", encoding="utf-8"
    )
    print("成功 %d 个，失败 %d 个；文本目录：%s" % (ok, len(failed), OUT_DIR.relative_to(ROOT)))
    if failed:
        print("失败清单：%s" % LOG_PATH.relative_to(ROOT))


if __name__ == "__main__":
    main()
