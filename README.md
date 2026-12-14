# 合同/招标文档智能问答助手

B 方向主项目：用公开合同/招标 PDF，做“有引用、没依据会拒答”的文档问答。

## 目标

- 输入：10-20 份公开合同/招标 PDF（政府采购、合同示范文本）
- 输出：答案 + 文件名 + 页码/条款号；找不到依据就拒答
- 技术：Python + PyMuPDF + jieba + rank_bm25 + DeepSeek API + Streamlit + pytest
- 评测：20 道题，统计命中率、引用准确率、拒答准确率、编造条款数

## 现在能做什么

- [x] 项目目录骨架
- [x] step1：读取 PDF 第一页文字（已用 sample.pdf 验证，99 页）
- [x] step2：清洗 + 按页分块（已用 sample.pdf 验证，99 块）
- [x] step3：BM25 检索（已用“投标保证金”验证，top3 为第 19 / 20 / 27 页）
- [x] step4：带引用的问答 + 拒答（已用“投标保证金什么时候退”验证，引用第 20 页；“项目什么时候开工”正确拒答）
- [x] step5：5 题基线评测（引用 3/3、拒答 2/2，5/5 通过；报告在 reports/eval_5.md）
- [ ] 20 题评测 + Streamlit 页面

## 运行

1. 安装依赖：

    py -m pip install -r requirements.txt

2. 把一份公开 PDF 放到 data/public_docs/，命名为 sample.pdf

3. 运行：

    py src\step1_read_pdf.py

如果输出“没有提取到文字”，说明是扫描件；先换一份有文字层的 PDF，不做 OCR。

4. 清洗并分块：

    py src/step2_chunk.py

输出 `data/chunks.json`：每块带 `doc` / `page` / `text`。空白页会跳过，所以块数可能少于总页数。

5. BM25 检索：

    py src\step3_bm25.py "投标保证金"

默认查“投标保证金”，输出 top3 的文件名、页码、分数；换查询词直接在命令后加参数。

6. 带引用问答 + 拒答：

    py src\step4_answer.py "投标保证金什么时候退"

只把 top3 片段交给 DeepSeek；答案必须带 [S2] 这类引用，引用只能来自检索片段。问“项目什么时候开工”这类没有依据的问题，应输出“资料中未提及”。

7. 5 题基线评测：

    py src\step5_eval.py

覆盖 3 道可回答题 + 2 道无依据题；结果写到 `reports/eval_5.md`，同时打印通过数。

## 数据规则

- 只用公开的合同/招标文件；
- 绝不放公司合同、客户文件、带个人信息的文件；
- PDF 不提交到 Git，只提交下载来源和说明。

## 目录

    src/                代码
    data/public_docs/   本地公开 PDF（不提交）
    docs/               项目范围、架构
    reports/            评测结果和报告

## 下一步

- 11/30：跑通 step1，能打印页数和第一页前 500 字；
- 12/01：清洗 + 按页分块（已完成，99 块）；
- 12/02：BM25 检索（已完成，top3 = 第 19 / 20 / 27 页）；
- 12/03：答案 + 引用 + 拒答（已完成，step4 跑通）；
- 12/07：5 题基线评测（已完成，5/5 通过；报告 reports/eval_5.md）；
- 下一步：README + 第一次 commit；然后 Streamlit 页面 + 20 题评测。