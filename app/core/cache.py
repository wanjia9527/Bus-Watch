# app/core/cache.py
import sqlite3
import json
import time
from typing import Optional
from pathlib import Path


class CacheManager:
    def __init__(self, db_path: str = "data/cache.db"):
        self.db_path = db_path
        self.init_db()

    def init_db(self):
        """初始化数据库"""
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS cache (
                key TEXT PRIMARY KEY,
                value TEXT,
                expire_at REAL
            )
        """)
        self.conn.commit()

    def get(self, key: str) -> Optional[str]:
        """获取缓存"""
        cursor = self.conn.execute(
            "SELECT value, expire_at FROM cache WHERE key = ?",
            (key,)
        )
        row = cursor.fetchone()

        if row is None:
            return None

        value, expire_at = row
        if expire_at and time.time() > expire_at:
            self.delete(key)
            return None

        return value

    def set(self, key: str, value: str, ttl: int = 30):
        """设置缓存"""
        expire_at = time.time() + ttl if ttl > 0 else None
        self.conn.execute(
            "INSERT OR REPLACE INTO cache (key, value, expire_at) VALUES (?, ?, ?)",
            (key, value, expire_at)
        )
        self.conn.commit()

    def delete(self, key: str):
        """删除缓存"""
        self.conn.execute("DELETE FROM cache WHERE key = ?", (key,))
        self.conn.commit()

    def clear(self):
        """清空缓存"""
        self.conn.execute("DELETE FROM cache")
        self.conn.commit()

    def __del__(self):
        """关闭数据库连接"""
        if hasattr(self, 'conn'):
            self.conn.close()
