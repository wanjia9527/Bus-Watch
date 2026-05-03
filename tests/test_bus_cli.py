# tests/test_bus_cli.py
import pytest
from scripts.bus_cli import fuzzy_match


def test_fuzzy_match_exact():
    """精确匹配"""
    candidates = ["1路", "2路", "10路", "12路"]
    result = fuzzy_match("1路", candidates)
    assert result == ["1路"]


def test_fuzzy_match_partial():
    """部分匹配"""
    candidates = ["1路", "2路", "10路", "12路"]
    result = fuzzy_match("1", candidates)
    assert "1路" in result
    assert "10路" in result
    assert "12路" in result


def test_fuzzy_match_chinese():
    """中文模糊匹配"""
    candidates = ["火车站城北公交总站", "火车站", "汽车南站", "汽车北站"]
    result = fuzzy_match("火车", candidates)
    assert "火车站城北公交总站" in result
    assert "火车站" in result
    assert len(result) == 2


def test_fuzzy_match_no_result():
    """无匹配结果"""
    candidates = ["1路", "2路"]
    result = fuzzy_match("XYZ", candidates)
    assert result == []


def test_fuzzy_match_empty_candidates():
    """空候选列表"""
    result = fuzzy_match("1", [])
    assert result == []
