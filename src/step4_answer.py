# step4_answer.py — 检索 top-k，交给 DeepSeek；只允许引用检索片段
import json
import logging
import os
import sys
from pathlib import Path

import jieba
import requests
from dotenv import load_dotenv
from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parents[1]
CHUNKS = ROOT / "data" / "chunks.json"
load_dotenv(ROOT / ".env")

API_URL = os.getenv("DEEPSEEK_API_URL", "https://api.deepseek.com/chat/completions")
MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
TOP_K = 3
DEFAULT_QUESTION = "投标保证金什么时候退"

jieba.setLogLevel(logging.WARNING)


class LLMError(RuntimeError):
    """调用模型失败时抛出，让上层打印人话，而不是堆栈。"""


def tokenize(text):
    words = []
    for word in jieba.lcut(text):
        word = word.strip()
        if word and word[0].isalnum():
            words.append(word.lower())
    return words


def retrieve(question):
    if not CHUNKS.exists():
        raise FileNotFoundError(f"找不到 {CHUNKS}，先运行 py src/step2_chunk.py")

    chunks = json.loads(CHUNKS.read_text(encoding="utf-8"))
    corpus = [tokenize(c["text"]) for c in chunks]
    bm25 = BM25Okapi(corpus)
    scores = bm25.get_scores(tokenize(question))
    top = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:TOP_K]

    results = []
    for rank, index in enumerate(top, start=1):
        chunk = chunks[index]
        results.append({
            "id": f"S{rank}",
            "doc": chunk["doc"],
            "page": chunk["page"],
            "score": float(scores[index]),
            "text": chunk["text"],
        })
    return results


def build_context(results):
    blocks = []
    for item in results:
        blocks.append(f"[{item['id']}] {item['doc']} 第 {item['page']} 页\n{item['text']}")
    return "\n\n".join(blocks)


def ask_llm(question, results):
    if not results or results[0]["score"] <= 0:
        return {"refused": True, "answer": "资料中未提及，无法回答。", "citations": []}

    context = build_context(results)
    system = "你是严谨的合同/招标文件问答助手，只使用给定的检索片段回答。"
    prompt = f"""问题：{question}

检索片段：
{context}

请只根据上面的片段回答，并输出 JSON：
{{"refused": false, "answer": "中文答案，句末带引用编号，如 [S2]", "citations": ["S2"]}}

规则：
1. 只能引用片段里出现的 [S1] 到 [S3]，citations 只能从这些编号里选。
2. 片段没有明确答案时：refused=true，answer="资料中未提及，无法回答。"，citations=[]。
3. 禁止补充片段外的条款号、金额、日期或常识。
4. 答案先给结论，再给依据，至少包含一个引用编号。
"""

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
    }

    key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    if not key:
        raise LLMError("没有找到 DEEPSEEK_API_KEY，请在 .env 写一行：DEEPSEEK_API_KEY=你的key")

    try:
        response = requests.post(
            API_URL,
            headers={
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=60,
        )
    except requests.RequestException as exc:
        raise LLMError("网络请求失败：" + str(exc)) from exc

    if response.status_code != 200:
        raise LLMError("DeepSeek 返回 HTTP " + str(response.status_code) + "：" + response.text[:300])

    try:
        content = response.json()["choices"][0]["message"]["content"]
        return json.loads(content)
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise LLMError("模型返回格式不对：" + str(exc)) from exc


def check_answer(data, results):
    by_id = {item["id"]: item for item in results}
    answer = str(data.get("answer") or "").strip()
    citations = data.get("citations") or []
    if not isinstance(citations, list):
        citations = []
    citations = [c for c in citations if isinstance(c, str) and c in by_id]
    refused = bool(data.get("refused"))

    if refused or not citations or "资料中未提及" in answer or "无法回答" in answer:
        return "资料中未提及，无法从这份文件回答。", [], True

    if not any(f"[{cid}]" in answer for cid in citations):
        answer = answer + "（依据：" + "、".join(f"[{cid}]" for cid in citations) + "）"
    return answer, citations, False


def main():
    question = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_QUESTION
    print(f"问题：{question}")

    try:
        results = retrieve(question)
    except FileNotFoundError as exc:
        print(str(exc))
        return 1

    print("检索：")
    for item in results:
        print(f"[{item['id']}] {item['doc']} 第 {item['page']} 页 score={item['score']:.2f}")

    try:
        data = ask_llm(question, results)
    except LLMError as exc:
        print("调用失败：" + str(exc))
        return 2

    answer, citations, refused = check_answer(data, results)
    if refused:
        print("回答：资料中未提及，无法从这份文件回答。")
        print("引用：无")
    else:
        print("回答：" + answer)
        print("引用：")
        by_id = {item["id"]: item for item in results}
        for cid in citations:
            item = by_id[cid]
            print(f"[{cid}] {item['doc']} 第 {item['page']} 页")
    return 0


if __name__ == "__main__":
    sys.exit(main())
