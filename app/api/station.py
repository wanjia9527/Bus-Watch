# app/api/station.py
import json
from fastapi import APIRouter, HTTPException, Body
from app.models.schemas import ApiResponse
from app.core.scraper import scraper
from app.core.cache import CacheManager
from datetime import datetime
from typing import List, Dict

router = APIRouter(prefix="/api/station", tags=["station"])
cache = CacheManager()


@router.post("/realtime")
async def get_station_realtime(line_info: List[Dict] = Body(..., description="线路信息列表")):
    """获取站点线路实时信息"""
    cache_key = f"station_realtime:{json.dumps(line_info, sort_keys=True)}"

    # 尝试获取缓存（较短TTL）
    cached = cache.get(cache_key)
    if cached:
        return ApiResponse(
            success=True,
            data=json.loads(cached),
            timestamp=datetime.now()
        )

    # 从API获取
    try:
        realtime_data = scraper.get_station_line_realtime(line_info)
        if realtime_data:
            cache.set(cache_key, json.dumps(realtime_data, ensure_ascii=False), ttl=10)
            return ApiResponse(
                success=True,
                data=realtime_data,
                timestamp=datetime.now()
            )
        else:
            return ApiResponse(
                success=True,
                data={"station_line_real_time_info": []},
                timestamp=datetime.now()
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
