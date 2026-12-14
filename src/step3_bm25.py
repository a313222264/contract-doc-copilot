import json
import logging
import sys
from pathlib import Path

import jieba
from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parents[1]
CHUNKS = ROOT / "data" / "chunks.json"
DEFAULT_QUERY = "投标保证金"
TOP_K = 3

jieba.setLogLevel(logging.WARNING)


def tokenize(text):
    words = []
    for word in jieba.lcut(text):
        word = word.strip()
        if word and word[0].isalnum():
            words.append(word.lower())
    return words


def main():
    if not CHUNKS.exists():
        print(f"找不到 {CHUNKS}")
        print("先运行：py src/step2_chunk.py")
        return

    chunks = json.loads(CHUNKS.read_text(encoding="utf-8"))
    corpus = [tokenize(c["text"]) for c in chunks]
    bm25 = BM25Okapi(corpus)

    query = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_QUERY
    scores = bm25.get_scores(tokenize(query))
    top = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:TOP_K]

    print(f"问题：{query}")
    if scores[top[0]] <= 0:
        print("没有匹配到关键词：top-k 分数为 0，后面应拒答。")
        return

    for rank, index in enumerate(top, start=1):
        chunk = chunks[index]
        body = chunk["text"].replace("\n", " ")[:200]
        print(f"[S{rank}] {chunk['doc']} 第 {chunk['page']} 页  score={scores[index]:.2f}")
        print(body)


if __name__ == "__main__":
    main()
