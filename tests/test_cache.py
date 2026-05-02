# tests/test_cache.py
import pytest
import time
from app.core.cache import CacheManager


@pytest.fixture
def cache_manager():
    """创建内存缓存管理器"""
    return CacheManager(":memory:")


def test_cache_set_get(cache_manager):
    """测试缓存设置和获取"""
    cache_manager.set("test_key", "test_value", ttl=60)
    result = cache_manager.get("test_key")
    assert result == "test_value"


def test_cache_expiry(cache_manager):
    """测试缓存过期"""
    cache_manager.set("expire_key", "expire_value", ttl=1)
    result = cache_manager.get("expire_key")
    assert result == "expire_value"

    # 等待过期
    time.sleep(1.1)
    result = cache_manager.get("expire_key")
    assert result is None


def test_cache_delete(cache_manager):
    """测试缓存删除"""
    cache_manager.set("delete_key", "delete_value", ttl=60)
    cache_manager.delete("delete_key")
    result = cache_manager.get("delete_key")
    assert result is None


def test_cache_clear(cache_manager):
    """测试清空缓存"""
    cache_manager.set("key1", "value1", ttl=60)
    cache_manager.set("key2", "value2", ttl=60)
    cache_manager.clear()
    assert cache_manager.get("key1") is None
    assert cache_manager.get("key2") is None


def test_cache_overwrite(cache_manager):
    """测试缓存覆盖"""
    cache_manager.set("overwrite_key", "value1", ttl=60)
    cache_manager.set("overwrite_key", "value2", ttl=60)
    result = cache_manager.get("overwrite_key")
    assert result == "value2"
