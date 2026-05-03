# tests/test_scraper.py
import pytest
from unittest.mock import Mock, patch
from app.core.scraper import DeyangBusScraper


@pytest.fixture
def scraper():
    return DeyangBusScraper()


def test_scraper_initialization(scraper):
    """测试采集器初始化"""
    assert scraper is not None
    assert "deyang.bus.shanfupai.com" in scraper.base_url


def test_scraper_headers(scraper):
    """测试请求头"""
    assert "cityid" in scraper.session.headers
    assert scraper.session.headers["cityid"] == "510600"


def test_get_line_info(scraper):
    """测试获取线路信息"""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "code": 1,
        "data": {
            "id": "test_id",
            "name": "1路",
            "station": []
        }
    }
    mock_response.raise_for_status = Mock()

    with patch.object(scraper.session, 'request', return_value=mock_response):
        result = scraper.get_line_info("test_id")
        assert result is not None
        assert result.line_name == "1路"


def test_get_line_realtime(scraper):
    """测试获取线路实时信息"""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "code": 1,
        "data": {
            "bus_position": [],
            "next_time": None
        }
    }
    mock_response.raise_for_status = Mock()

    with patch.object(scraper.session, 'request', return_value=mock_response):
        result = scraper.get_line_realtime("test_id", 0, 16)
        assert result is not None
        assert "bus_position" in result


def test_get_station_line_realtime(scraper):
    """测试获取站点线路实时信息"""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "code": 1,
        "data": {
            "station_line_real_time_info": []
        }
    }
    mock_response.raise_for_status = Mock()

    with patch.object(scraper.session, 'request', return_value=mock_response):
        result = scraper.get_station_line_realtime([{"line_id": "test", "select_station_sort": 16, "direction": 0}])
        assert result is not None
        assert "station_line_real_time_info" in result


def test_get_line_route(scraper):
    """测试获取线路路线坐标"""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "code": 1,
        "data": [[31.18, 104.39], [31.17, 104.38]]
    }
    mock_response.raise_for_status = Mock()

    with patch.object(scraper.session, 'request', return_value=mock_response):
        result = scraper.get_line_route("test_id", 0)
        assert result is not None
        assert len(result) == 2


def test_get_realtime_arrival(scraper):
    """测试获取实时到站信息"""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "code": 1,
        "data": {
            "bus_position": [{"bus_id": "001", "station_sort": 10}],
            "next_time": "3分钟"
        }
    }
    mock_response.raise_for_status = Mock()

    with patch.object(scraper.session, 'request', return_value=mock_response):
        result = scraper.get_realtime_arrival("test_id", 16, 0)
        assert result is not None
        assert result.raw_data is not None


def test_get_all_lines(scraper):
    """测试获取所有线路列表"""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "code": 1,
        "data": [
            {"id": "1路", "name": "1路", "up_begin_station": "火车站", "up_end_station": "汽车南站"},
            {"id": "2路", "name": "2路", "up_begin_station": "火车站", "up_end_station": "中医大德阳医院"}
        ]
    }
    mock_response.raise_for_status = Mock()

    with patch.object(scraper.session, 'request', return_value=mock_response):
        result = scraper.get_all_lines()
        assert result is not None
        assert len(result) == 2
        assert result[0]["id"] == "1路"


def test_get_all_lines_failure(scraper):
    """测试获取线路列表失败"""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"code": 0, "msg": "error"}
    mock_response.raise_for_status = Mock()

    with patch.object(scraper.session, 'request', return_value=mock_response):
        result = scraper.get_all_lines()
        assert result is None
