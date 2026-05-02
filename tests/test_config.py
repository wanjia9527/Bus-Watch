# tests/test_config.py
import pytest
from app.core.config import settings

def test_settings_load():
    """测试配置加载"""
    assert settings.APP_HOST == "0.0.0.0"
    assert settings.APP_PORT == 8000

def test_scraper_settings():
    """测试爬虫配置"""
    assert settings.SCRAPER_TIMEOUT == 10
    assert settings.SCRAPER_RETRY_COUNT == 3

def test_cache_settings():
    """测试缓存配置"""
    assert settings.CACHE_REALTIME_TTL == 30
    assert settings.CACHE_INFO_TTL == 86400
