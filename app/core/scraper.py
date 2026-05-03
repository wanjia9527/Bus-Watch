# app/core/scraper.py
import os
import requests
import time
from typing import Optional, Dict, Any, List
from app.core.config import settings
from app.models.schemas import BusInfo, LineInfo, StationInfo

ENV_PATH = os.path.join(os.path.dirname(__file__), "..", "..", ".env")


def _read_token_from_env() -> str:
    """从 .env 文件读取最新 token"""
    try:
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("DYANG_BUS_AUTHORIZATION="):
                    return line.split("=", 1)[1].strip()
    except FileNotFoundError:
        pass
    return ""


class DeyangBusScraper:
    def __init__(self):
        self.base_url = settings.SCRAPER_BASE_URL or "https://deyang.bus.shanfupai.com:18443"
        self.timeout = settings.SCRAPER_TIMEOUT
        self.retry_count = settings.SCRAPER_RETRY_COUNT
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36 MicroMessenger/7.0.20.1781(0x6700143B) NetType/WIFI MiniProgramEnv/Windows WindowsWechat/WMPF WindowsWechat(0x63090a13) UnifiedPCWindowsWechat(0xf254173b) XWEB/19027",
            "Content-Type": "application/json",
            "cityid": "510600",
            "aid": "510600",
            "xweb_xhr": "1",
            "Referer": "https://servicewechat.com/wxc820c5bcbe5f1a85/19/page-frame.html"
        })
        self.authorization = settings.DYANG_BUS_AUTHORIZATION or ""

    def _request(self, method: str, url: str, **kwargs) -> Optional[Dict[str, Any]]:
        """发送请求，每次请求前从 .env 重新读取 token 以支持热重载"""
        self.authorization = _read_token_from_env() or self.authorization
        for attempt in range(self.retry_count):
            try:
                headers = kwargs.pop("headers", {})
                if self.authorization:
                    headers["authorization"] = self.authorization

                response = self.session.request(
                    method,
                    url,
                    timeout=self.timeout,
                    headers=headers,
                    **kwargs
                )
                response.raise_for_status()
                return response.json()
            except requests.RequestException as e:
                if attempt == self.retry_count - 1:
                    raise
                time.sleep(1)

    def get_line_info(self, line_id: str, direction: int = 0) -> Optional[LineInfo]:
        """获取线路信息"""
        url = f"{self.base_url}/realtime/api/line/get_line_info"
        data = {"line_id": line_id, "direction": direction}
        result = self._request("POST", url, json=data)

        if result and result.get("code") == 1:
            line_data = result.get("data", {})
            return LineInfo(
                raw_data=line_data,
                line_name=line_data.get("name")
            )
        return None

    def get_line_realtime(self, line_id: str, direction: int = 0, station_sort: int = 0) -> Optional[Dict]:
        """获取线路实时信息"""
        url = f"{self.base_url}/realtime/api/line/get_line_realtime"
        data = {
            "line_id": line_id,
            "direction": direction,
            "select_station_sort": station_sort,
            "select_bus": None
        }
        result = self._request("POST", url, json=data)

        if result and result.get("code") == 1:
            return result.get("data")
        return None

    def get_station_line_realtime(self, line_info: List[Dict]) -> Optional[Dict]:
        """获取站点线路实时信息"""
        url = f"{self.base_url}/realtime/api/line/get_station_line_realtime"
        data = {"line_info": line_info}
        result = self._request("POST", url, json=data)

        if result and result.get("code") == 1:
            return result.get("data")
        return None

    def get_line_route(self, line_id: str, direction: int = 0) -> Optional[List]:
        """获取线路路线坐标"""
        url = f"{self.base_url}/realtime/api/line/get_line_route"
        params = {"line_id": line_id, "direction": direction}
        result = self._request("GET", url, params=params)

        if result and result.get("code") == 1:
            return result.get("data")
        return None

    def get_all_lines(self) -> Optional[List[Dict]]:
        """获取所有线路列表"""
        url = f"{self.base_url}/realtime/api/line/get_all_lines"
        result = self._request("GET", url)

        if result and result.get("code") == 1:
            return result.get("data")
        return None

    def get_realtime_arrival(self, line_id: str, station_sort: int, direction: int = 0) -> Optional[BusInfo]:
        """获取实时到站信息"""
        realtime_data = self.get_line_realtime(line_id, direction, station_sort)

        if realtime_data:
            return BusInfo(
                raw_data=realtime_data,
                line_name=None,
                station_name=None
            )
        return None


# 全局采集器实例
scraper = DeyangBusScraper()
