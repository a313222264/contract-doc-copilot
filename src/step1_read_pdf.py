from pathlib import Path

try:
    import pymupdf
except ImportError:
    print("缺少 pymupdf：先运行 py -m pip install pymupdf")
    raise SystemExit(1)

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data" / "public_docs" / "sample.pdf"


def main():
    if not PDF.exists():
        print(f"找不到文件：{PDF}")
        print("把一份公开 PDF 放到 data/public_docs/，命名为 sample.pdf")
        return

    doc = pymupdf.open(PDF)
    print(f"文件：{PDF.name}")
    print(f"页数：{len(doc)}")

    text = doc[0].get_text()
    print("第 1 页前 500 字：")
    print(text[:500])

    if not text.strip():
        print("没有提取到文字：可能是扫描件，需要 OCR；先换一份有文字层的 PDF。")


if __name__ == "__main__":
    main()
