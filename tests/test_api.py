# tests/test_api.py
import pytest
from unittest.mock import patch, Mock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root():
    """测试根路径"""
    response = client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()


def test_health():
    """测试健康检查"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_bus_next_missing_line_id():
    """测试缺少line_id参数"""
    response = client.get("/api/bus/next")
    assert response.status_code == 422


def test_bus_info_missing_line_id():
    """测试缺少line_id参数"""
    response = client.get("/api/bus/info")
    assert response.status_code == 422


def test_bus_realtime_missing_line_id():
    """测试缺少line_id参数"""
    response = client.get("/api/bus/realtime")
    assert response.status_code == 422


def test_bus_route_missing_line_id():
    """测试缺少line_id参数"""
    response = client.get("/api/bus/route")
    assert response.status_code == 422


@patch('app.api.bus.scraper')
def test_bus_next_with_mock(mock_scraper):
    """测试查询最近公交车（mock）"""
    mock_scraper.get_realtime_arrival.return_value = Mock(
        raw_data={"bus_position": [], "next_time": "3分钟"}
    )
    response = client.get("/api/bus/next?line_id=test&station_sort=16&direction=0")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True


@patch('app.api.bus.scraper')
def test_bus_info_with_mock(mock_scraper):
    """测试获取线路信息（mock）"""
    mock_scraper.get_line_info.return_value = Mock(
        raw_data={"id": "test", "name": "1路", "station": []}
    )
    response = client.get("/api/bus/info?line_id=test&direction=0")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True


@patch('app.api.station.scraper')
def test_station_realtime_with_mock(mock_scraper):
    """测试获取站点实时信息（mock）"""
    mock_scraper.get_station_line_realtime.return_value = {
        "station_line_real_time_info": []
    }
    response = client.post(
        "/api/station/realtime",
        json=[{"line_id": "test", "select_station_sort": 16, "direction": 0}]
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
