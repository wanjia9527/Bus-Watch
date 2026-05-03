# app/api/bus.py
import json
from fastapi import APIRouter, HTTPException, Query
from app.models.schemas import ApiResponse
from app.core.scraper import scraper
from app.core.cache import CacheManager
from datetime import datetime

router = APIRouter(prefix="/api/bus", tags=["bus"])
cache = CacheManager()


@router.get("/next")
async def get_next_bus(
    line_id: str = Query(..., description="线路ID"),
    station_sort: int = Query(0, description="站点序号"),
    direction: int = Query(0, description="方向")
):
    """查询最近公交车"""
    cache_key = f"bus_next:{line_id}:{station_sort}:{direction}"

    # 尝试获取缓存
    cached = cache.get(cache_key)
    if cached:
        return ApiResponse(
            success=True,
            data=json.loads(cached),
            timestamp=datetime.now()
        )

    # 从API获取
    try:
        bus_info = scraper.get_realtime_arrival(line_id, station_sort, direction)
        if bus_info:
            cache.set(cache_key, json.dumps(bus_info.raw_data, ensure_ascii=False), ttl=10)
            return ApiResponse(
                success=True,
                data=bus_info.raw_data,
                timestamp=datetime.now()
            )
        else:
            raise HTTPException(status_code=404, detail="未找到公交车信息")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/info")
async def get_line_info(
    line_id: str = Query(..., description="线路ID"),
    direction: int = Query(0, description="方向")
):
    """获取线路信息"""
    cache_key = f"line_info:{line_id}:{direction}"

    # 尝试获取缓存
    cached = cache.get(cache_key)
    if cached:
        return ApiResponse(
            success=True,
            data=json.loads(cached),
            timestamp=datetime.now()
        )

    # 从API获取
    try:
        line_info = scraper.get_line_info(line_id, direction)
        if line_info:
            cache.set(cache_key, json.dumps(line_info.raw_data, ensure_ascii=False), ttl=86400)
            return ApiResponse(
                success=True,
                data=line_info.raw_data,
                timestamp=datetime.now()
            )
        else:
            raise HTTPException(status_code=404, detail="未找到线路信息")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/realtime")
async def get_line_realtime(
    line_id: str = Query(..., description="线路ID"),
    station_sort: int = Query(0, description="站点序号"),
    direction: int = Query(0, description="方向")
):
    """获取线路实时信息"""
    cache_key = f"line_realtime:{line_id}:{direction}"

    # 尝试获取缓存
    cached = cache.get(cache_key)
    if cached:
        return ApiResponse(
            success=True,
            data=json.loads(cached),
            timestamp=datetime.now()
        )

    # 从API获取
    try:
        realtime_data = scraper.get_line_realtime(line_id, direction, station_sort)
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
                data={"bus_position": [], "next_time": None},
                timestamp=datetime.now()
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/route")
async def get_line_route(
    line_id: str = Query(..., description="线路ID"),
    direction: int = Query(0, description="方向")
):
    """获取线路路线坐标"""
    cache_key = f"line_route:{line_id}:{direction}"

    # 尝试获取缓存
    cached = cache.get(cache_key)
    if cached:
        return ApiResponse(
            success=True,
            data=json.loads(cached),
            timestamp=datetime.now()
        )

    # 从API获取
    try:
        route_data = scraper.get_line_route(line_id, direction)
        if route_data:
            cache.set(cache_key, json.dumps(route_data), ttl=86400)
            return ApiResponse(
                success=True,
                data=route_data,
                timestamp=datetime.now()
            )
        else:
            raise HTTPException(status_code=404, detail="未找到路线信息")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
