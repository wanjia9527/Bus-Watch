# tests/test_database.py
import pytest
import os
import sqlite3
from app.core.database import BusDataDB


@pytest.fixture
def db():
    """创建内存数据库用于测试"""
    return BusDataDB(":memory:")


@pytest.fixture
def data_dir():
    """返回项目数据目录的绝对路径"""
    return os.path.join(os.path.dirname(__file__), "..", "data")


def test_init_tables(db):
    """验证三张表已创建"""
    cursor = db.conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
    tables = {row[0] for row in cursor.fetchall()}
    assert "lines" in tables
    assert "stations" in tables
    assert "unique_stations" in tables


def test_import_from_csv(db, data_dir):
    """从真实 CSV 文件导入数据，验证记录数"""
    lines_path = os.path.join(data_dir, "all_lines_v2.csv")
    stations_path = os.path.join(data_dir, "all_stations_v2.csv")

    db.import_from_csv(lines_path, stations_path)

    # 验证 lines 表记录数 (62 rows)
    cursor = db.conn.execute("SELECT COUNT(*) FROM lines")
    assert cursor.fetchone()[0] == 62

    # 验证 stations 表记录数 (2238 rows)
    cursor = db.conn.execute("SELECT COUNT(*) FROM stations")
    assert cursor.fetchone()[0] == 2238

    # 验证 unique_stations 表记录数 (1109 unique stations)
    cursor = db.conn.execute("SELECT COUNT(*) FROM unique_stations")
    assert cursor.fetchone()[0] == 1109


def test_get_line(db, data_dir):
    """查询指定线路信息"""
    db.import_from_csv(
        os.path.join(data_dir, "all_lines_v2.csv"),
        os.path.join(data_dir, "all_stations_v2.csv"),
    )
    result = db.get_line("1路", 0)
    assert result is not None
    assert result["line_id"] == "1路"
    assert result["direction"] == 0
    assert result["line_name"] == "1路"
    assert result["begin_station"] == "火车站城北公交总站"


def test_get_line_not_found(db):
    """查询不存在的线路返回 None"""
    result = db.get_line("999路", 0)
    assert result is None


def test_get_station(db, data_dir):
    """查询指定站点信息"""
    db.import_from_csv(
        os.path.join(data_dir, "all_lines_v2.csv"),
        os.path.join(data_dir, "all_stations_v2.csv"),
    )
    result = db.get_station("1路", 0, 0)
    assert result is not None
    assert result["line_id"] == "1路"
    assert result["direction"] == 0
    assert result["station_sort"] == 0
    assert result["station_id"] == "9299"
    assert result["station_name"] == "火车站城北公交总站"
    assert result["longitude"] == pytest.approx(104.38908003, rel=1e-6)
    assert result["latitude"] == pytest.approx(31.16892516, rel=1e-6)


def test_get_station_not_found(db):
    """查询不存在的站点返回 None"""
    result = db.get_station("1路", 0, 99999)
    assert result is None


def test_import_idempotent(db, data_dir):
    """重复导入不会产生重复数据"""
    lines_path = os.path.join(data_dir, "all_lines_v2.csv")
    stations_path = os.path.join(data_dir, "all_stations_v2.csv")

    db.import_from_csv(lines_path, stations_path)
    db.import_from_csv(lines_path, stations_path)

    cursor = db.conn.execute("SELECT COUNT(*) FROM lines")
    assert cursor.fetchone()[0] == 62

    cursor = db.conn.execute("SELECT COUNT(*) FROM stations")
    assert cursor.fetchone()[0] == 2238

    cursor = db.conn.execute("SELECT COUNT(*) FROM unique_stations")
    assert cursor.fetchone()[0] == 1109


def test_close(db):
    """close() 正常关闭连接"""
    db.close()
    with pytest.raises(sqlite3.ProgrammingError):
        db.conn.execute("SELECT 1")
