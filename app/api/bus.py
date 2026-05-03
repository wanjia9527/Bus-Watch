# app/api/bus.py
import os
import json
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException, Query
from app.models.schemas import ApiResponse
from app.core.scraper import scraper, ENV_PATH
from app.core.cache import CacheManager
from app.core.database import BusDataDB
from datetime import datetime

router = APIRouter(prefix="/api/bus", tags=["bus"])
cache = CacheManager()
bus_db = BusDataDB()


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


@router.get("/query")
async def query_bus(
    line_id: str = Query(..., description="线路ID (如 '2路')"),
    direction: int = Query(0, description="方向 (0=上行, 1=下行)"),
    station_sort: int = Query(..., description="站点序号"),
):
    """查询公交到站信息 - 先验证本地数据，再调用上游API"""
    # 1. Validate line exists in DB
    line_info = bus_db.get_line(line_id, direction)
    if not line_info:
        raise HTTPException(
            status_code=400,
            detail=f"线路 {line_id} 不存在或方向无效"
        )

    # 2. Validate station exists in DB
    station_info = bus_db.get_station(line_id, direction, station_sort)
    if not station_info:
        direction_name = "上行" if direction == 0 else "下行"
        raise HTTPException(
            status_code=400,
            detail=f"站点 {station_sort} 在 {line_id} {direction_name} 中不存在"
        )

    # 3. Check cache
    cache_key = f"bus_query:{line_id}:{direction}:{station_sort}"
    cached = cache.get(cache_key)
    if cached:
        return json.loads(cached)

    # 4. Call upstream API (single request)
    try:
        realtime_data = scraper.get_line_realtime(line_id, direction, station_sort)
    except Exception as e:
        raise HTTPException(status_code=502, detail="上游服务不可用")

    if realtime_data is None:
        raise HTTPException(status_code=502, detail="上游服务不可用")

    # 5. Parse response
    bus_positions = realtime_data.get("bus_position", [])
    select_bus = realtime_data.get("select_bus")
    next_time = realtime_data.get("next_time")

    if not bus_positions and not select_bus:
        raise HTTPException(status_code=404, detail="当前线路无运行车辆")

    # Build nearest_bus from select_bus
    nearest_bus = None
    if select_bus and select_bus.get("id"):
        nearest_bus = {
            "bus_id": select_bus["id"],
            "left_station": select_bus.get("left_station", 0),
            "distance": select_bus.get("distance", 0),
            "arrive_time": select_bus.get("arrive_time", 0),
        }

    direction_name = "上行" if direction == 0 else "下行"

    result = {
        "success": True,
        "data": {
            "line_id": line_id,
            "direction": direction,
            "direction_text": direction_name,
            "station_sort": station_sort,
            "station_name": station_info["station_name"],
            "nearest_bus": nearest_bus,
            "bus_count": len(bus_positions),
            "next_time": next_time,
        },
        "timestamp": datetime.now().isoformat(),
    }

    # 6. Cache for 10 seconds
    cache.set(cache_key, json.dumps(result, ensure_ascii=False), ttl=10)

    return result


class TokenUpdate(BaseModel):
    token: str


@router.post("/token")
async def update_token(body: TokenUpdate):
    """更新 Bearer Token（热重载，无需重启服务）"""
    token = body.token.strip()
    if not token:
        raise HTTPException(status_code=400, detail="token 不能为空")

    # 确保 token 带 Bearer 前缀
    if not token.startswith("Bearer "):
        token = f"Bearer {token}"

    # 写入 .env 文件
    env_path = ENV_PATH
    lines = []
    found = False

    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("DYANG_BUS_AUTHORIZATION="):
                    lines.append(f"DYANG_BUS_AUTHORIZATION={token}\n")
                    found = True
                else:
                    lines.append(line)

    if not found:
        lines.append(f"\nDYANG_BUS_AUTHORIZATION={token}\n")

    with open(env_path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    return ApiResponse(
        success=True,
        data={"message": "Token 已更新，下次请求生效"},
        timestamp=datetime.now()
    )
