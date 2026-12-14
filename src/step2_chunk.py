import json
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data" / "public_docs" / "sample.pdf"
OUT = ROOT / "data" / "chunks.json"


def clean(text):
    lines = []
    for line in text.splitlines():
        line = line.strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def main():
    if not PDF.exists():
        print(f"找不到文件：{PDF}")
        return

    doc = pymupdf.open(PDF)
    chunks = []

    for page_number, page in enumerate(doc, start=1):
        text = clean(page.get_text())
        if not text:
            continue
        chunks.append({
            "doc": PDF.name,
            "page": page_number,
            "text": text,
        })

    OUT.write_text(
        json.dumps(chunks, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"共 {len(chunks)} 块")
    print(f"第一块：{chunks[0]['doc']} 第 {chunks[0]['page']} 页")
    print(chunks[0]["text"][:300])


if __name__ == "__main__":
    main()
