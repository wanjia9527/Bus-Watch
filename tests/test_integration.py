# tests/test_integration.py
import pytest
from unittest.mock import patch, Mock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_full_workflow():
    """测试完整工作流"""
    # 1. 健康检查
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

    # 2. 根路径
    response = client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()


@patch('app.api.bus.scraper')
def test_bus_workflow(mock_scraper):
    """测试公交查询工作流"""
    # 模拟返回数据
    mock_scraper.get_line_info.return_value = Mock(
        raw_data={"id": "test", "name": "1路", "station": []}
    )
    mock_scraper.get_realtime_arrival.return_value = Mock(
        raw_data={"bus_position": [], "next_time": "3分钟"}
    )
    mock_scraper.get_line_realtime.return_value = {
        "bus_position": [],
        "next_time": "3分钟"
    }
    mock_scraper.get_line_route.return_value = [[31.18, 104.39]]

    # 1. 查询线路信息
    response = client.get("/api/bus/info?line_id=test&direction=0")
    assert response.status_code == 200
    assert response.json()["success"] is True

    # 2. 查询实时信息
    response = client.get("/api/bus/realtime?line_id=test&station_sort=16&direction=0")
    assert response.status_code == 200
    assert response.json()["success"] is True

    # 3. 查询路线
    response = client.get("/api/bus/route?line_id=test&direction=0")
    assert response.status_code == 200
    assert response.json()["success"] is True


@patch('app.api.station.scraper')
def test_station_workflow(mock_scraper):
    """测试站点查询工作流"""
    mock_scraper.get_station_line_realtime.return_value = {
        "station_line_real_time_info": []
    }

    # 查询站点实时信息
    response = client.post(
        "/api/station/realtime",
        json=[{"line_id": "test", "select_station_sort": 16, "direction": 0}]
    )
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_api_docs():
    """测试API文档可访问"""
    response = client.get("/docs")
    assert response.status_code == 200
