# tests/test_bus_query.py
import pytest
import json
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

MOCK_LINE_INFO = {
    "line_id": "2路",
    "line_name": "2路",
    "direction": 0,
    "direction_name": "上行",
    "begin_station": "火车站城北公交总站",
    "end_station": "中医大德阳医院",
}

MOCK_STATION_INFO = {
    "line_id": "2路",
    "direction": 0,
    "station_sort": 8,
    "station_id": "1234",
    "station_name": "署前街口",
}

MOCK_REALTIME_DATA = {
    "bus_position": [
        {"bus_id": "506", "station_sort": 21.5, "lon": 104.404, "lat": 31.122, "angle": 174, "left_station": 0},
        {"bus_id": "507", "station_sort": 15.0, "lon": 104.401, "lat": 31.125, "angle": 90, "left_station": 0},
        {"bus_id": "508", "station_sort": 5.0, "lon": 104.395, "lat": 31.130, "angle": 45, "left_station": 0},
    ],
    "select_bus": {
        "id": "508",
        "station_sort": 5.0,
        "left_station": 3,
        "arrive_time": 300,
        "distance": 1500,
    },
    "next_time": 1777791600,
}


def _mock_cache():
    """Create a mock cache that always returns None (no cached data)"""
    cache = MagicMock()
    cache.get.return_value = None
    return cache


@patch("app.api.bus.cache")
@patch("app.api.bus.scraper")
@patch("app.api.bus.bus_db")
def test_query_success(mock_db, mock_scraper, mock_cache):
    """成功查询 - mock scraper 返回 3 辆公交车"""
    mock_db.get_line.return_value = MOCK_LINE_INFO
    mock_db.get_station.return_value = MOCK_STATION_INFO
    mock_scraper.get_line_realtime.return_value = MOCK_REALTIME_DATA
    mock_cache.get.return_value = None

    response = client.get("/api/bus/query?line_id=2路&direction=0&station_sort=8")
    assert response.status_code == 200

    data = response.json()
    assert data["success"] is True

    bus_data = data["data"]
    assert bus_data["line_id"] == "2路"
    assert bus_data["direction"] == 0
    assert bus_data["direction_text"] == "上行"
    assert bus_data["station_sort"] == 8
    assert bus_data["station_name"] == "署前街口"

    # Nearest bus
    nearest = bus_data["nearest_bus"]
    assert nearest["bus_id"] == "508"
    assert nearest["left_station"] == 3
    assert nearest["distance"] == 1500
    assert nearest["arrive_time"] == 300

    assert bus_data["bus_count"] == 3
    assert bus_data["next_time"] == 1777791600

    # Verify upstream was called exactly once
    mock_scraper.get_line_realtime.assert_called_once_with("2路", 0, 8)

    # Verify cache was set
    mock_cache.set.assert_called_once()


def test_query_missing_station_sort():
    """缺少必选参数 station_sort -> 422"""
    response = client.get("/api/bus/query?line_id=2路&direction=0")
    assert response.status_code == 422


@patch("app.api.bus.cache")
@patch("app.api.bus.bus_db")
def test_query_line_not_in_db(mock_db, mock_cache):
    """线路不在数据库中 -> 400"""
    mock_db.get_line.return_value = None
    mock_cache.get.return_value = None

    response = client.get("/api/bus/query?line_id=999路&direction=0&station_sort=1")
    assert response.status_code == 400
    assert "不存在或方向无效" in response.json()["detail"]


@patch("app.api.bus.cache")
@patch("app.api.bus.bus_db")
def test_query_station_not_in_db(mock_db, mock_cache):
    """站点不在数据库中 -> 400"""
    mock_db.get_line.return_value = MOCK_LINE_INFO
    mock_db.get_station.return_value = None
    mock_cache.get.return_value = None

    response = client.get("/api/bus/query?line_id=2路&direction=0&station_sort=9999")
    assert response.status_code == 400
    assert "不存在" in response.json()["detail"]


@patch("app.api.bus.cache")
@patch("app.api.bus.scraper")
@patch("app.api.bus.bus_db")
def test_query_no_buses(mock_db, mock_scraper, mock_cache):
    """无运行车辆 -> 404"""
    mock_db.get_line.return_value = MOCK_LINE_INFO
    mock_db.get_station.return_value = MOCK_STATION_INFO
    mock_scraper.get_line_realtime.return_value = {
        "bus_position": [],
        "select_bus": None,
        "next_time": None,
    }
    mock_cache.get.return_value = None

    response = client.get("/api/bus/query?line_id=2路&direction=0&station_sort=8")
    assert response.status_code == 404
    assert "无运行车辆" in response.json()["detail"]


@patch("app.api.bus.cache")
@patch("app.api.bus.scraper")
@patch("app.api.bus.bus_db")
def test_query_upstream_error(mock_db, mock_scraper, mock_cache):
    """上游服务异常 -> 502"""
    mock_db.get_line.return_value = MOCK_LINE_INFO
    mock_db.get_station.return_value = MOCK_STATION_INFO
    mock_scraper.get_line_realtime.side_effect = Exception("connection timeout")
    mock_cache.get.return_value = None

    response = client.get("/api/bus/query?line_id=2路&direction=0&station_sort=8")
    assert response.status_code == 502
    assert "上游服务不可用" in response.json()["detail"]
