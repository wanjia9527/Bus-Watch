# tests/test_error_handling.py
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.utils.helpers import create_error_response, create_success_response

client = TestClient(app)


def test_error_response_format():
    """测试错误响应格式"""
    response = create_error_response(1001, "线路不存在")
    assert response.success is False
    assert response.error["code"] == 1001
    assert response.error["message"] == "线路不存在"


def test_success_response_format():
    """测试成功响应格式"""
    data = {"test": "data"}
    response = create_success_response(data)
    assert response.success is True
    assert response.data == data


def test_bus_next_line_id_required():
    """测试缺少line_id参数"""
    response = client.get("/api/bus/next")
    assert response.status_code == 422


def test_bus_info_line_id_required():
    """测试缺少line_id参数"""
    response = client.get("/api/bus/info")
    assert response.status_code == 422
