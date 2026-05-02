import os
from pathlib import Path
from dotenv import load_dotenv
import yaml

# Load environment variables
load_dotenv()

# Project base directory
BASE_DIR = Path(__file__).resolve().parent.parent.parent


def load_config():
    """Load configuration from config.yaml"""
    config_path = BASE_DIR / "config" / "config.yaml"
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {}


_config = load_config()


class Settings:
    # App settings
    APP_HOST: str = _config.get("app", {}).get("host", "0.0.0.0")
    APP_PORT: int = _config.get("app", {}).get("port", 8000)
    DEBUG: bool = _config.get("app", {}).get("debug", True)

    # Scraper settings
    SCRAPER_BASE_URL: str = os.getenv("SCRAPER_BASE_URL", "") or _config.get("scraper", {}).get("base_url", "") or "https://deyang.bus.shanfupai.com:18443"
    SCRAPER_TIMEOUT: int = _config.get("scraper", {}).get("timeout", 10)
    SCRAPER_RETRY_COUNT: int = _config.get("scraper", {}).get("retry_count", 3)
    SCRAPER_REQUEST_INTERVAL: int = _config.get("scraper", {}).get("request_interval", 1)

    # Cache settings
    CACHE_REALTIME_TTL: int = _config.get("cache", {}).get("realtime_ttl", 30)
    CACHE_INFO_TTL: int = _config.get("cache", {}).get("info_ttl", 86400)

    # Database settings
    DATABASE_PATH: str = str(BASE_DIR / _config.get("database", {}).get("path", "data/bus.db"))

    # Environment variables
    DEYANG_BUS_API_KEY: str = os.getenv("DEYANG_BUS_API_KEY", "")
    DEYANG_BUS_SECRET: str = os.getenv("DEYANG_BUS_SECRET", "")
    DYANG_BUS_AUTHORIZATION: str = os.getenv("DYANG_BUS_AUTHORIZATION", "")


settings = Settings()
