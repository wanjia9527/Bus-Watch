# Docker 部署 + 查询端点实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 Bus-Watch 容器化部署，新增 `/api/bus/query` 端点，CSV 数据入库并每日自动刷新。

**Architecture:** 新增 `database.py` 管理线路/站点 SQLite 数据库，`scheduler.py` 定时刷新数据，`bus.py` 新增查询端点。Dockerfile 多阶段构建。

**Tech Stack:** FastAPI, SQLite3, APScheduler, Docker

---

## 文件结构

| 文件 | 操作 | 职责 |
|------|------|------|
| `app/core/database.py` | 新增 | 线路/站点数据库管理（建表、查询、导入） |
| `app/core/scheduler.py` | 新增 | APScheduler 每日 3:00 刷新数据 |
| `app/api/bus.py:13-17` | 修改 | 缓存 TTL 30s → 10s |
| `app/api/bus.py` | 修改 | 新增 `/api/bus/query` 端点 |
| `app/main.py` | 修改 | 启动时注册 scheduler |
| `scripts/fetch_all_lines.py` | 修改 | CSV 写入后追加 SQLite 写入 |
| `tests/test_database.py` | 新增 | database 模块测试 |
| `tests/test_bus_query.py` | 新增 | `/api/bus/query` 端点测试 |
| `Dockerfile` | 新增 | 多阶段构建 |
| `.dockerignore` | 新增 | 排除不需要的文件 |

---

## Task 1: 数据库管理模块

**Files:**
- Create: `app/core/database.py`
- Test: `tests/test_database.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_database.py
import pytest
import os
import tempfile
from app.core.database import BusDataDB


@pytest.fixture
def db():
    """创建临时内存数据库"""
    return BusDataDB(":memory:")


def test_init_tables(db):
    """测试建表"""
    cursor = db.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cursor.fetchall()}
    assert "lines" in tables
    assert "stations" in tables
    assert "unique_stations" in tables


def test_import_from_csv(db):
    """测试从 CSV 导入数据"""
    csv_dir = os.path.join(os.path.dirname(__file__), "..", "data")
    lines_csv = os.path.join(csv_dir, "all_lines_v2.csv")
    stations_csv = os.path.join(csv_dir, "all_stations_v2.csv")

    if not os.path.exists(lines_csv):
        pytest.skip("CSV 数据文件不存在")

    db.import_from_csv(csv_dir)

    # 验证 lines 表有数据
    count = db.conn.execute("SELECT COUNT(*) FROM lines").fetchone()[0]
    assert count > 0

    # 验证 stations 表有数据
    count = db.conn.execute("SELECT COUNT(*) FROM stations").fetchone()[0]
    assert count > 0


def test_get_line(db):
    """测试查询线路"""
    db.conn.execute(
        "INSERT INTO lines (line_id, line_name, direction, direction_name) VALUES (?, ?, ?, ?)",
        ("1路", "1路", 0, "上行")
    )
    db.conn.commit()

    result = db.get_line("1路", 0)
    assert result is not None
    assert result["line_id"] == "1路"
    assert result["direction_name"] == "上行"


def test_get_line_not_found(db):
    """测试查询不存在的线路"""
    result = db.get_line("999路", 0)
    assert result is None


def test_get_station(db):
    """测试查询站点"""
    db.conn.execute(
        "INSERT INTO stations (line_id, direction, station_sort, station_id, station_name) VALUES (?, ?, ?, ?, ?)",
        ("1路", 0, 0, "9299", "火车站城北公交总站")
    )
    db.conn.commit()

    result = db.get_station("1路", 0, 0)
    assert result is not None
    assert result["station_name"] == "火车站城北公交总站"


def test_get_station_not_found(db):
    """测试查询不存在的站点"""
    result = db.get_station("1路", 0, 999)
    assert result is None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_database.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.core.database'`

- [ ] **Step 3: Write minimal implementation**

```python
# app/core/database.py
import sqlite3
import csv
import os
from typing import Optional, Dict, Any, List


class BusDataDB:
    def __init__(self, db_path: str = "data/bus_data.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_tables()

    def _init_tables(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS lines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                line_id TEXT NOT NULL,
                line_name TEXT,
                direction INTEGER,
                direction_name TEXT,
                begin_station TEXT,
                end_station TEXT,
                up_begin_station TEXT,
                up_end_station TEXT,
                down_begin_station TEXT,
                down_end_station TEXT,
                up_begin_time TEXT,
                up_end_time TEXT,
                down_begin_time TEXT,
                down_end_time TEXT,
                loop_line INTEGER,
                support_realtime INTEGER,
                station_count INTEGER,
                first_station_id TEXT,
                last_station_id TEXT
            );

            CREATE TABLE IF NOT EXISTS stations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                line_id TEXT NOT NULL,
                line_name TEXT,
                direction INTEGER,
                direction_name TEXT,
                station_sort INTEGER,
                station_id TEXT,
                station_name TEXT,
                longitude REAL,
                latitude REAL
            );

            CREATE TABLE IF NOT EXISTS unique_stations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                station_id TEXT UNIQUE,
                station_name TEXT,
                longitude REAL,
                latitude REAL,
                lines TEXT
            );
        """)
        self.conn.commit()

    def import_from_csv(self, csv_dir: str):
        lines_csv = os.path.join(csv_dir, "all_lines_v2.csv")
        stations_csv = os.path.join(csv_dir, "all_stations_v2.csv")

        # 清空表
        self.conn.execute("DELETE FROM lines")
        self.conn.execute("DELETE FROM stations")
        self.conn.execute("DELETE FROM unique_stations")

        # 导入 lines
        if os.path.exists(lines_csv):
            with open(lines_csv, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                rows = [(
                    row["line_id"], row["line_name"], int(row["direction"]),
                    row["direction_name"], row.get("begin_station", ""),
                    row.get("end_station", ""), row.get("up_begin_station", ""),
                    row.get("up_end_station", ""), row.get("down_begin_station", ""),
                    row.get("down_end_station", ""), row.get("up_begin_time", ""),
                    row.get("up_end_time", ""), row.get("down_begin_time", ""),
                    row.get("down_end_time", ""), int(row.get("loop_line", 0)),
                    int(row.get("support_realtime", 0)), int(row.get("station_count", 0)),
                    row.get("first_station_id", ""), row.get("last_station_id", "")
                ) for row in reader]
                self.conn.executemany(
                    "INSERT INTO lines (line_id,line_name,direction,direction_name,"
                    "begin_station,end_station,up_begin_station,up_end_station,"
                    "down_begin_station,down_end_station,up_begin_time,up_end_time,"
                    "down_begin_time,down_end_time,loop_line,support_realtime,"
                    "station_count,first_station_id,last_station_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    rows
                )

        # 导入 stations
        if os.path.exists(stations_csv):
            with open(stations_csv, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                rows = [(
                    row["line_id"], row["line_name"], int(row["direction"]),
                    row["direction_name"], int(row["station_sort"]),
                    row["station_id"], row["station_name"],
                    float(row["longitude"]), float(row["latitude"])
                ) for row in reader]
                self.conn.executemany(
                    "INSERT INTO stations (line_id,line_name,direction,direction_name,"
                    "station_sort,station_id,station_name,longitude,latitude) VALUES (?,?,?,?,?,?,?,?,?)",
                    rows
                )

        self.conn.commit()

    def get_line(self, line_id: str, direction: int) -> Optional[Dict[str, Any]]:
        cursor = self.conn.execute(
            "SELECT * FROM lines WHERE line_id = ? AND direction = ?",
            (line_id, direction)
        )
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_station(self, line_id: str, direction: int, station_sort: int) -> Optional[Dict[str, Any]]:
        cursor = self.conn.execute(
            "SELECT * FROM stations WHERE line_id = ? AND direction = ? AND station_sort = ?",
            (line_id, direction, station_sort)
        )
        row = cursor.fetchone()
        return dict(row) if row else None

    def close(self):
        if self.conn:
            self.conn.close()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_database.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/core/database.py tests/test_database.py
git commit -m "feat: add BusDataDB module for lines/stations persistence"
```

---

## Task 2: 修改 fetch_all_lines.py 增加 SQLite 写入

**Files:**
- Modify: `scripts/fetch_all_lines.py`

- [ ] **Step 1: Read current file to confirm location**

确认 `scripts/fetch_all_lines.py` 中 CSV 写入位置（约 117-185 行）。

- [ ] **Step 2: Add SQLite import and write logic at end of main()**

在 `main()` 函数末尾（汇总打印之后）添加 SQLite 写入：

```python
    # 在文件顶部 import 区域添加
    from app.core.database import BusDataDB

    # 在 main() 函数最后（汇总打印之后）添加
    # 写入 SQLite 数据库
    db_path = os.path.join(DATA_DIR, "bus_data.db")
    db = BusDataDB(db_path)
    db.import_from_csv(DATA_DIR)
    db.close()
    print(f"\n已同步到数据库: {db_path}")
```

- [ ] **Step 3: Run script to verify it works**

Run: `python scripts/fetch_all_lines.py`
Expected: 完成后 `data/bus_data.db` 文件存在

- [ ] **Step 4: Verify database content**

Run: `python -c "from app.core.database import BusDataDB; db=BusDataDB('data/bus_data.db'); print('lines:', db.conn.execute('SELECT COUNT(*) FROM lines').fetchone()[0]); print('stations:', db.conn.execute('SELECT COUNT(*) FROM stations').fetchone()[0]); db.close()"`
Expected: lines: 62, stations: 2238

- [ ] **Step 5: Commit**

```bash
git add scripts/fetch_all_lines.py
git commit -m "feat: add SQLite write to fetch_all_lines.py"
```

---

## Task 3: 修改缓存 TTL 为 10 秒

**Files:**
- Modify: `app/api/bus.py:35,106`

- [ ] **Step 1: Update cache TTL in bus.py**

将 `app/api/bus.py` 中两处 `ttl=30` 改为 `ttl=10`：

第 35 行：`cache.set(cache_key, json.dumps(bus_info.raw_data, ensure_ascii=False), ttl=10)`
第 106 行：`cache.set(cache_key, json.dumps(realtime_data, ensure_ascii=False), ttl=10)`

- [ ] **Step 2: Run existing tests to verify no regression**

Run: `pytest tests/test_api.py -v`
Expected: PASS

- [ ] **Step 3: Commit**

```bash
git add app/api/bus.py
git commit -m "chore: reduce realtime cache TTL from 30s to 10s"
```

---

## Task 4: 新增 /api/bus/query 端点

**Files:**
- Modify: `app/api/bus.py`
- Test: `tests/test_bus_query.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_bus_query.py
import pytest
from unittest.mock import patch, Mock, MagicMock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.fixture
def mock_db():
    with patch('app.api.bus.bus_db') as db:
        db.get_line.return_value = {
            "line_id": "2路",
            "line_name": "2路",
            "direction": 0,
            "direction_name": "上行",
        }
        db.get_station.return_value = {
            "line_id": "2路",
            "direction": 0,
            "station_sort": 8,
            "station_id": "9374",
            "station_name": "署前街口",
        }
        yield db


@patch('app.api.bus.scraper')
def test_query_success(mock_scraper, mock_db):
    """测试查询成功"""
    mock_scraper.get_line_realtime.return_value = {
        "bus_position": [
            {"bus_id": "506", "station_sort": 6.5, "left_station": 0},
            {"bus_id": "507", "station_sort": 3.0, "left_station": 0},
            {"bus_id": "508", "station_sort": 10.0, "left_station": 0},
        ],
        "select_bus": {
            "id": "506",
            "left_station": 2,
            "distance": 1008,
            "arrive_time": 193,
        },
        "next_time": 1777791600,
    }

    response = client.get("/api/bus/query?line_id=2路&direction=0&station_sort=8")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["line_id"] == "2路"
    assert data["data"]["direction_text"] == "上行"
    assert data["data"]["station_sort"] == 8
    assert data["data"]["nearest_bus"]["bus_id"] == "506"
    assert data["data"]["nearest_bus"]["left_station"] == 2
    assert data["data"]["bus_count"] == 3


def test_query_missing_station_sort():
    """测试缺少 station_sort 参数"""
    response = client.get("/api/bus/query?line_id=2路&direction=0")
    assert response.status_code == 422


@patch('app.api.bus.scraper')
def test_query_line_not_in_db(mock_scraper):
    """测试数据库中不存在的线路"""
    with patch('app.api.bus.bus_db') as db:
        db.get_line.return_value = None
        response = client.get("/api/bus/query?line_id=999路&direction=0&station_sort=0")
        assert response.status_code == 400


@patch('app.api.bus.scraper')
def test_query_station_not_in_db(mock_scraper):
    """测试数据库中不存在的站点"""
    with patch('app.api.bus.bus_db') as db:
        db.get_line.return_value = {"line_id": "2路", "direction_name": "上行"}
        db.get_station.return_value = None
        response = client.get("/api/bus/query?line_id=2路&direction=0&station_sort=999")
        assert response.status_code == 400


@patch('app.api.bus.scraper')
def test_query_no_buses(mock_scraper, mock_db):
    """测试当前线路无运行车辆"""
    mock_scraper.get_line_realtime.return_value = {
        "bus_position": [],
        "select_bus": None,
        "next_time": None,
    }

    response = client.get("/api/bus/query?line_id=2路&direction=0&station_sort=8")
    assert response.status_code == 404
    assert "无运行车辆" in response.json()["detail"]


@patch('app.api.bus.scraper')
def test_query_upstream_error(mock_scraper, mock_db):
    """测试上游 API 错误"""
    mock_scraper.get_line_realtime.side_effect = Exception("connection timeout")

    response = client.get("/api/bus/query?line_id=2路&direction=0&station_sort=8")
    assert response.status_code == 502
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_bus_query.py -v`
Expected: FAIL with `ModuleNotFoundError` or `404`（端点不存在）

- [ ] **Step 3: Implement /api/bus/query endpoint**

在 `app/api/bus.py` 顶部添加 database 导入和实例：

```python
from app.core.database import BusDataDB
bus_db = BusDataDB()
```

在文件末尾添加新端点：

```python
@router.get("/query")
async def query_bus(
    line_id: str = Query(..., description="线路ID"),
    direction: int = Query(..., description="方向"),
    station_sort: int = Query(..., description="当前站点序号")
):
    """简洁公交到站查询"""
    # 1. 数据库校验
    line = bus_db.get_line(line_id, direction)
    if not line:
        raise HTTPException(status_code=400, detail=f"线路 {line_id} 不存在或方向无效")

    station = bus_db.get_station(line_id, direction, station_sort)
    if not station:
        raise HTTPException(status_code=400, detail=f"站点 {station_sort} 在 {line_id} {line['direction_name']} 中不存在")

    # 2. 查询实时数据（单次上游请求）
    cache_key = f"bus_query:{line_id}:{direction}:{station_sort}"
    cached = cache.get(cache_key)

    if cached:
        realtime_data = json.loads(cached)
    else:
        try:
            realtime_data = scraper.get_line_realtime(line_id, direction, station_sort)
        except Exception:
            raise HTTPException(status_code=502, detail="上游服务不可用")
        if realtime_data:
            cache.set(cache_key, json.dumps(realtime_data, ensure_ascii=False), ttl=10)
            realtime_data = json.loads(cache.get(cache_key))
        else:
            realtime_data = None

    # 3. 解析结果
    if not realtime_data or not realtime_data.get("select_bus"):
        raise HTTPException(status_code=404, detail="当前线路无运行车辆")

    select_bus = realtime_data["select_bus"]
    bus_position = realtime_data.get("bus_position", [])

    return ApiResponse(
        success=True,
        data={
            "line_id": line_id,
            "direction": direction,
            "direction_text": line["direction_name"],
            "station_sort": station_sort,
            "station_name": station["station_name"],
            "nearest_bus": {
                "bus_id": select_bus["id"],
                "left_station": select_bus["left_station"],
                "distance": select_bus["distance"],
                "arrive_time": select_bus["arrive_time"],
            },
            "bus_count": len(bus_position),
            "next_time": realtime_data.get("next_time"),
        },
        timestamp=datetime.now()
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_bus_query.py -v`
Expected: PASS

- [ ] **Step 5: Run all tests to verify no regression**

Run: `pytest tests/test_api.py tests/test_bus_query.py tests/test_cache.py -v`
Expected: ALL PASS

- [ ] **Step 6: Commit**

```bash
git add app/api/bus.py tests/test_bus_query.py
git commit -m "feat: add /api/bus/query endpoint with database validation"
```

---

## Task 5: APScheduler 每日刷新

**Files:**
- Create: `app/core/scheduler.py`
- Modify: `app/main.py`

- [ ] **Step 1: Create scheduler module**

```python
# app/core/scheduler.py
import subprocess
import sys
import os
import logging
from apscheduler.schedulers.background import BackgroundScheduler

logger = logging.getLogger(__name__)
scheduler = BackgroundScheduler()


def daily_data_refresh():
    """每日凌晨 3:00 刷新线路/站点数据"""
    logger.info("开始每日数据刷新...")
    script_path = os.path.join(os.path.dirname(__file__), "..", "..", "scripts", "fetch_all_lines.py")
    try:
        result = subprocess.run(
            [sys.executable, script_path],
            capture_output=True, text=True, timeout=300
        )
        if result.returncode == 0:
            logger.info("数据刷新完成")
        else:
            logger.error(f"数据刷新失败: {result.stderr}")
    except Exception as e:
        logger.error(f"数据刷新异常: {e}")


def start_scheduler():
    scheduler.add_job(daily_data_refresh, 'cron', hour=3, minute=0, id='daily_refresh')
    scheduler.start()
    logger.info("调度器已启动，每日 03:00 刷新数据")


def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown()
```

- [ ] **Step 2: Register scheduler in main.py**

修改 `app/main.py`：

```python
from contextlib import asynccontextmanager
from app.core.scheduler import start_scheduler, stop_scheduler

@asynccontextmanager
async def lifespan(app):
    # Startup
    start_scheduler()
    yield
    # Shutdown
    stop_scheduler()

app = FastAPI(
    title="德阳公交实时到站数据服务",
    description="从微信小程序抓取公交实时数据并提供API接口",
    version="0.1.0",
    lifespan=lifespan
)
```

- [ ] **Step 3: Run tests to verify no regression**

Run: `pytest tests/test_api.py -v`
Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add app/core/scheduler.py app/main.py
git commit -m "feat: add APScheduler for daily data refresh at 03:00"
```

---

## Task 6: Docker 配置

**Files:**
- Create: `Dockerfile`
- Create: `.dockerignore`

- [ ] **Step 1: Create .dockerignore**

```
venv/
tests/
.git/
.gitignore
__pycache__/
*.pyc
*.pyo
.env
data/cache.db
data/bus_data.db
.claude/
docs/
*.md
```

- [ ] **Step 2: Create Dockerfile**

```dockerfile
# Build stage
FROM python:3.12-slim AS builder

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Runtime stage
FROM python:3.12-slim

RUN groupadd -r appuser && useradd -r -g appuser appuser

WORKDIR /app

COPY --from=builder /install /usr/local
COPY app/ ./app/
COPY config/ ./config/
COPY scripts/ ./scripts/
COPY data/ ./data/

RUN chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 3: Build Docker image locally to verify**

Run: `docker build -t bus-watch .`
Expected: Build 成功，无报错

- [ ] **Step 4: Run container to verify**

Run: `docker run -d -p 8000:8000 --env-file .env --name bus-watch bus-watch`
Expected: 容器启动，http://localhost:8000/health 返回 `{"status":"healthy"}`

- [ ] **Step 5: Clean up**

Run: `docker stop bus-watch && docker rm bus-watch`

- [ ] **Step 6: Commit**

```bash
git add Dockerfile .dockerignore
git commit -m "feat: add multi-stage Dockerfile for server deployment"
```

---

## Task 7: 端到端验证

**Files:** 无新文件

- [ ] **Step 1: 启动本地服务**

Run: `uvicorn app.main:app --reload`

- [ ] **Step 2: 测试 /api/bus/query 端点**

Run: `curl "http://127.0.0.1:8000/api/bus/query?line_id=2路&direction=0&station_sort=8"`
Expected: 返回包含 `nearest_bus`、`bus_count` 等字段的 JSON

- [ ] **Step 3: 测试错误场景**

Run: `curl "http://127.0.0.1:8000/api/bus/query?line_id=999路&direction=0&station_sort=0"`
Expected: 400 错误

Run: `curl "http://127.0.0.1:8000/api/bus/query?line_id=2路&direction=0&station_sort=999"`
Expected: 400 错误

- [ ] **Step 4: 运行所有测试**

Run: `pytest`
Expected: ALL PASS

- [ ] **Step 5: Final commit**

```bash
git add -A
git commit -m "chore: final cleanup and verification"
```
