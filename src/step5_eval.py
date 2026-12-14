# step5_eval.py — 5 道题的基线评测：引用页码对不对、该拒答时有没有拒答
from datetime import datetime
from pathlib import Path

from step4_answer import LLMError, ask_llm, check_answer, retrieve

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "eval_5.md"

CASES = [
    {"question": "投标保证金什么时候退", "expect": "answer", "page": 20},
    {"question": "中标人的投标保证金什么时候退", "expect": "answer", "page": 20},
    {"question": "未中标人的投标保证金什么时候退", "expect": "answer", "page": 20},
    {"question": "项目什么时候开工", "expect": "refuse", "page": None},
    {"question": "项目经理是谁", "expect": "refuse", "page": None},
]


def run_case(case):
    question = case["question"]
    results = retrieve(question)
    data = ask_llm(question, results)
    answer, citations, refused = check_answer(data, results)

    by_id = {item["id"]: item for item in results}
    cited_pages = [by_id[cid]["page"] for cid in citations]

    if case["expect"] == "refuse":
        ok = refused and not citations
        got = "拒答" if refused else "作答"
    else:
        ok = (not refused) and case["page"] in cited_pages
        got = "拒答" if refused else "作答"

    return {
        "question": question,
        "expect": "回答" if case["expect"] == "answer" else "拒答",
        "expect_page": case["page"],
        "got": got,
        "refused": refused,
        "answer": answer,
        "citations": citations,
        "cited_pages": cited_pages,
        "top_pages": [item["page"] for item in results],
        "ok": ok,
    }


def md_escape(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def main():
    rows = []
    for case in CASES:
        print(f"问题：{case['question']}")
        try:
            row = run_case(case)
        except (LLMError, FileNotFoundError) as exc:
            print("调用失败：" + str(exc))
            row = {
                "question": case["question"],
                "expect": "回答" if case["expect"] == "answer" else "拒答",
                "expect_page": case["page"],
                "got": "调用失败",
                "refused": None,
                "answer": "调用失败：" + str(exc),
                "citations": [],
                "cited_pages": [],
                "top_pages": [],
                "ok": False,
            }
        rows.append(row)
        print(f"  预期：{row['expect']}；实际：{row['got']}；引用页：{row['cited_pages']}；结果：{'[PASS]' if row['ok'] else '[FAIL]'}")
        print("  回答：" + row["answer"][:160].replace("\n", " "))
        print()

    total = len(rows)
    passed = sum(1 for row in rows if row["ok"])
    answer_cases = [row for row in rows if row["expect"] == "回答"]
    refuse_cases = [row for row in rows if row["expect"] == "拒答"]
    answer_ok = sum(1 for row in answer_cases if row["ok"])
    refuse_ok = sum(1 for row in refuse_cases if row["ok"])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# 5 题基线评测",
        "",
        f"- 时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "- 文件：sample.pdf",
        "- 规则：回答题必须给出预期页码的引用；拒答题必须 refused=true 且无引用。",
        "",
        "## 结果",
        "",
        "| # | 问题 | 预期 | 实际 | 引用页 | 结果 |",
        "|---|---|---|---|---|---|",
    ]
    for index, row in enumerate(rows, start=1):
        mark = "✅" if row["ok"] else "❌"
        lines.append(
            f"| {index} | {md_escape(row['question'])} | {row['expect']} | {row['got']} | {row['cited_pages']} | {mark} |"
        )
    lines += [
        "",
        f"- 回答题引用命中：{answer_ok}/{len(answer_cases)}",
        f"- 拒答题正确：{refuse_ok}/{len(refuse_cases)}",
        f"- 合计：{passed}/{total}",
        "",
        "## 逐题回答",
        "",
    ]
    for index, row in enumerate(rows, start=1):
        lines += [
            f"### {index}. {row['question']}",
            "",
            f"- 预期：{row['expect']}" + (f"，第 {row['expect_page']} 页" if row["expect_page"] else ""),
            f"- 检索 top3 页：{row['top_pages']}",
            f"- 实际：{row['got']}；引用页：{row['cited_pages']}；结果：{'✅' if row['ok'] else '❌'}",
            f"- 回答：{md_escape(row['answer'])}",
            "",
        ]
    OUT.write_text("\n".join(lines), encoding="utf-8")

    print(f"完成：{passed}/{total} 通过")
    print(f"报告已生成：{OUT}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
