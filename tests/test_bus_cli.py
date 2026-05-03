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


from unittest.mock import patch, MagicMock


def test_load_all_lines():
    """测试加载所有线路"""
    mock_lines = [
        {"id": "1路", "name": "1路", "up_begin_station": "火车站", "up_end_station": "汽车南站"},
        {"id": "2路", "name": "2路", "up_begin_station": "火车站", "up_end_station": "中医大"}
    ]
    with patch("scripts.bus_cli.scraper") as mock_scraper:
        mock_scraper.get_all_lines.return_value = mock_lines
        from scripts.bus_cli import load_all_lines
        result = load_all_lines()
        assert len(result) == 2
        assert result[0]["id"] == "1路"


def test_load_all_lines_failure():
    """测试加载线路失败"""
    with patch("scripts.bus_cli.scraper") as mock_scraper:
        mock_scraper.get_all_lines.return_value = None
        from scripts.bus_cli import load_all_lines
        result = load_all_lines()
        assert result == []


def test_smart_line_input_exact_match():
    """测试智能线路输入 - 精确匹配"""
    all_lines = [
        {"id": "1路", "name": "1路"},
        {"id": "2路", "name": "2路"},
        {"id": "10路", "name": "10路"}
    ]
    with patch("builtins.input", return_value="1路"):
        from scripts.bus_cli import smart_line_input
        line_id, matched = smart_line_input(all_lines)
        assert line_id == "1路"
        assert matched == ["1路"]


def test_smart_line_input_auto_suffix():
    """测试智能线路输入 - 自动补全路字"""
    all_lines = [
        {"id": "1路", "name": "1路"},
        {"id": "2路", "name": "2路"}
    ]
    with patch("builtins.input", return_value="1"):
        from scripts.bus_cli import smart_line_input
        line_id, matched = smart_line_input(all_lines)
        assert line_id == "1路"


def test_smart_line_input_fuzzy():
    """测试智能线路输入 - 模糊匹配多条线路"""
    all_lines = [
        {"id": "1路", "name": "1路"},
        {"id": "10路", "name": "10路"},
        {"id": "12路", "name": "12路"},
        {"id": "2路", "name": "2路"}
    ]
    # 输入 "1" 匹配到多条，选择第2个 (10路)
    with patch("builtins.input", side_effect=["1", "2"]):
        from scripts.bus_cli import smart_line_input
        line_id, matched = smart_line_input(all_lines)
        assert line_id == "10路"
        assert len(matched) == 3


def test_direction_select_up():
    """测试方向选择 - 上行"""
    info_up = {
        "raw_data": {"up_begin_station": "火车站", "up_end_station": "汽车南站", "station": [{"id": "1", "name": "站1", "sort": 0}]},
        "line_name": "1路"
    }
    info_down = {
        "raw_data": {"down_begin_station": "汽车南站", "down_end_station": "火车站", "station": [{"id": "2", "name": "站A", "sort": 0}]},
        "line_name": "1路"
    }
    with patch("builtins.input", return_value="1"):
        from scripts.bus_cli import direction_select
        direction, stations = direction_select(info_up, info_down)
        assert direction == 0
        assert stations[0]["name"] == "站1"


def test_direction_select_down():
    """测试方向选择 - 下行"""
    info_up = {
        "raw_data": {"up_begin_station": "火车站", "up_end_station": "汽车南站", "station": []},
        "line_name": "1路"
    }
    info_down = {
        "raw_data": {"down_begin_station": "汽车南站", "down_end_station": "火车站", "station": [{"id": "2", "name": "站A", "sort": 0}]},
        "line_name": "1路"
    }
    with patch("builtins.input", return_value="2"):
        from scripts.bus_cli import direction_select
        direction, stations = direction_select(info_up, info_down)
        assert direction == 1
        assert stations[0]["name"] == "站A"


def test_station_input_exact():
    """测试站点输入 - 精确匹配"""
    stations = [
        {"id": "1", "name": "火车站城北公交总站", "sort": 0.0},
        {"id": "2", "name": "火车站", "sort": 5.0},
        {"id": "3", "name": "汽车南站", "sort": 10.0}
    ]
    with patch("builtins.input", return_value="火车站城北公交总站"):
        from scripts.bus_cli import station_input
        result = station_input(stations)
        assert result == 0.0


def test_station_input_fuzzy_select():
    """测试站点输入 - 模糊匹配后选择"""
    stations = [
        {"id": "1", "name": "火车站城北公交总站", "sort": 0.0},
        {"id": "2", "name": "火车站", "sort": 5.0},
        {"id": "3", "name": "汽车南站", "sort": 10.0}
    ]
    # 输入 "火车" 匹配到2个，选择第2个 (火车站, sort=5.0)
    with patch("builtins.input", side_effect=["火车", "2"]):
        from scripts.bus_cli import station_input
        result = station_input(stations)
        assert result == 5.0


def test_station_input_retry():
    """测试站点输入 - 无效输入后重试"""
    stations = [
        {"id": "1", "name": "火车站", "sort": 0.0},
    ]
    # 第一次输入不存在的站点，第二次输入0重新输入，第三次正确输入
    with patch("builtins.input", side_effect=["不存在的站", "0", "火车站"]):
        from scripts.bus_cli import station_input
        result = station_input(stations)
        assert result == 0.0


def test_display_result_with_bus(capsys):
    """测试结果展示 - 有公交车"""
    bus_data = {
        "select_bus": {
            "id": "506",
            "left_station": 3,
            "arrive_time": 332,
            "distance": 1200
        },
        "bus_position": [{"bus_id": "506"}]
    }
    from scripts.bus_cli import display_result
    display_result(bus_data, "火车站", "1路 上行")
    captured = capsys.readouterr()
    assert "506" in captured.out
    assert "3站" in captured.out


def test_display_result_no_bus(capsys):
    """测试结果展示 - 无公交车"""
    bus_data = {
        "select_bus": None,
        "bus_position": []
    }
    from scripts.bus_cli import display_result
    display_result(bus_data, "火车站", "1路 上行")
    captured = capsys.readouterr()
    assert "暂无" in captured.out or "无" in captured.out


def test_format_time():
    """测试时间格式化"""
    from scripts.bus_cli import format_time
    assert format_time(0) == "0秒"
    assert format_time(30) == "30秒"
    assert format_time(60) == "1分0秒"
    assert format_time(332) == "5分32秒"
    assert format_time(3600) == "60分0秒"


def test_format_distance():
    """测试距离格式化"""
    from scripts.bus_cli import format_distance
    assert format_distance(0) == "0米"
    assert format_distance(500) == "500米"
    assert format_distance(1000) == "1.0公里"
    assert format_distance(1500) == "1.5公里"
