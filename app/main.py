from fastapi import FastAPI
from app.core.config import settings
from app.api.bus import router as bus_router
from app.api.station import router as station_router

app = FastAPI(
    title="德阳公交实时到站数据服务",
    description="从微信小程序抓取公交实时数据并提供API接口",
    version="0.1.0"
)

app.include_router(bus_router)
app.include_router(station_router)

@app.get("/")
async def root():
    return {"message": "德阳公交实时到站数据服务"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
