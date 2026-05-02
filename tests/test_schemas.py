# tests/test_schemas.py
import pytest
from app.models.schemas import BusInfo, LineInfo, StationInfo, ApiResponse


def test_bus_info_placeholder():
    """测试公交信息模型占位"""
    bus = BusInfo(raw_data={"test": "data"}, line_name="1路", station_name="人民公园")
    assert bus.line_name == "1路"
    assert bus.station_name == "人民公园"


def test_line_info_placeholder():
    """测试线路信息模型占位"""
    line = LineInfo(raw_data={"test": "data"}, line_name="1路")
    assert line.line_name == "1路"


def test_station_info_placeholder():
    """测试站点信息模型占位"""
    station = StationInfo(raw_data={"test": "data"}, station_name="人民公园")
    assert station.station_name == "人民公园"


def test_api_response():
    """测试API响应格式"""
    response = ApiResponse(success=True, data={"test": "data"})
    assert response.success is True
    assert response.data == {"test": "data"}
