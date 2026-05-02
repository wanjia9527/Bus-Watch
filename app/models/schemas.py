# app/models/schemas.py
from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class BusInfo(BaseModel):
    """公交车实时信息 - 具体字段待抓包分析后确定"""
    # 以下为占位字段，待分析后替换
    raw_data: Any  # 存储原始API返回数据
    line_name: Optional[str] = None
    station_name: Optional[str] = None


class LineInfo(BaseModel):
    """线路信息 - 具体字段待抓包分析后确定"""
    raw_data: Any
    line_name: Optional[str] = None


class StationInfo(BaseModel):
    """站点信息 - 具体字段待抓包分析后确定"""
    raw_data: Any
    station_name: Optional[str] = None


class ApiResponse(BaseModel):
    """API响应格式"""
    success: bool
    data: Any = None
    error: Optional[dict] = None
    timestamp: datetime = datetime.now()
