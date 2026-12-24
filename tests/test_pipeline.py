# tests/test_pipeline.py — 5 个不连网、不花钱、0.2 秒跑完的单元测试
import sys
from pathlib import Path

# 把 src/ 目录加入 Python 查找路径，方便直接导入 step2/step3/step4 里的函数
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from step2_chunk import clean
from step3_bm25 import tokenize
from step4_answer import check_answer


# 模拟 2 张从检索器挑出来的合法小抄（不依赖真实 PDF，不花 API 钱）
MOCK_RESULTS = [
    {"id": "S1", "doc": "doc2.pdf", "page": 19, "score": 5.8, "text": "投标报价规定"},
    {"id": "S2", "doc": "doc2.pdf", "page": 20, "score": 5.7, "text": "投标保证金5个工作日内退还"},
]


def test_clean_removes_blank_lines():
    """测试 1：清洗函数能否去掉多余空行和前后空格"""
    raw = "  第一行  \n\n   \n  第二行  \n"
    assert clean(raw) == "第一行\n第二行"


def test_tokenize_splits_chinese():
    """测试 2：jieba 分词能否把中文句子拆成关键词列表"""
    words = tokenize("投标保证金什么时候退？")
    assert "保证金" in words
    assert "？" not in words  # 标点符号应该被过滤掉


def test_check_answer_allows_valid_citation():
    """测试 3：AI 引用合法编号 [S2] 时，安检门应正常放行"""
    data = {"refused": False, "answer": "5个工作日内退还 [S2]", "citations": ["S2"]}
    answer, citations, refused = check_answer(data, MOCK_RESULTS)
    assert refused is False
    assert citations == ["S2"]
    assert "[S2]" in answer


def test_check_answer_blocks_fake_citation():
    """测试 4：AI 瞎编不存在的编号 [S9] 时，安检门必须自动跳闸拒答"""
    data = {"refused": False, "answer": "见第99页 [S9]", "citations": ["S9"]}
    answer, citations, refused = check_answer(data, MOCK_RESULTS)
    assert refused is True
    assert citations == []
    assert "资料中未提及" in answer


def test_check_answer_refuses_when_model_refuses():
    """测试 5：AI 自己标记 refused=True 时，必须强制拒答并清空引用"""
    data = {"refused": True, "answer": "资料中未提及", "citations": ["S1"]}
    answer, citations, refused = check_answer(data, MOCK_RESULTS)
    assert refused is True
    assert citations == []
