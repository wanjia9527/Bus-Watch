# app/utils/helpers.py
from typing import Any, Optional
from app.models.schemas import ApiResponse


def create_error_response(code: int, message: str) -> ApiResponse:
    """创建错误响应"""
    return ApiResponse(
        success=False,
        error={"code": code, "message": message}
    )


def create_success_response(data: Any) -> ApiResponse:
    """创建成功响应"""
    return ApiResponse(success=True, data=data)
