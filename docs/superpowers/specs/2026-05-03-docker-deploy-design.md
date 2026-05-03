# Docker 部署 + 简洁查询端点设计

## 概述

将 Bus-Watch FastAPI 应用容器化部署到服务器，并新增 `/api/bus/query` 端点，提供简洁的公交到站查询接口。

## 目标

1. 创建 Dockerfile，支持单容器部署到服务器
2. 新增 `/api/bus/query` 端点，返回精简的到站信息
3. 通过挂载 `.env` 文件管理 JWT token
4. 保持现有端点不变，向后兼容
5. 将 CSV 线路/站点数据导入 SQLite 数据库，供查询端点使用
6. 通过现有 `fetch_all_lines.py` 脚本每日更新数据

## 新增端点设计

### `GET /api/bus/query`

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `line_id` | string | 是 | 线路ID，如 `"2路"` |
| `direction` | int | 是 | 方向：0=上行，1=下行 |
| `station_sort` | int | 是 | 当前站点序号 |

**响应示例**：

```json
{
  "success": true,
  "data": {
    "line_id": "2路",
    "direction": 0,
    "direction_text": "上行",
    "station_sort": 8,
    "nearest_bus": {
      "bus_id": "506",
      "left_station": 2,
      "distance": 1008,
      "arrive_time": 193
    },
    "bus_count": 3,
    "next_time": 1777791600
  },
  "timestamp": "2026-05-03T17:30:00"
}
```

**字段说明**：

- `direction_text`：中文方向（"上行" / "下行"）
- `nearest_bus`：最近一辆车的精简信息
  - `bus_id`：公交车 ID
  - `left_station`：到用户站点还需经过的站数
  - `distance`：距离用户站点的距离（米）
  - `arrive_time`：预计到站时间（秒）
- `bus_count`：当前线路上运行的公交车总数
- `next_time`：下一班车发车时间（Unix 时间戳）

### 错误响应

| 场景 | HTTP 状态码 | 错误信息 |
|------|------------|---------|
| 当前线路无运行车辆 | 404 | `"当前线路无运行车辆"` |
| 上游 API 超时/网络错误 | 502 | `"上游服务不可用"` |
| 参数校验失败 | 400 | 具体错误信息 |

## 数据流

```
客户端 GET /api/bus/query?line_id=2路&direction=0&station_sort=8
  ↓
① 查 bus_data.db stations 表 → 获取 station_name、station_id、经纬度等
  ↓
② 查 bus_data.db lines 表 → 获取 line_name、direction_name、首末班时间等
  ↓
③ 合并为完整查询参数，仅调用一次上游 get_line_realtime API
  ↓
④ 解析响应：select_bus → 最近车辆信息，bus_count → 运行车辆总数
  ↓
⑤ 返回精简 JSON（含数据库补全的站点名称等附加信息）
```

**关键约束**：整个流程只对上游发起 **一次** HTTP 请求（`get_line_realtime`）。其余信息全部来自本地数据库。

## 数据持久化层：线路/站点数据库

### 目标

将 `data/all_lines_v2.csv` 和 `data/all_stations_v2.csv` 中的静态线路数据导入 SQLite 数据库，供 `/api/bus/query` 端点快速查询站点信息。

### 数据库设计

使用独立的数据库文件 `data/bus_data.db`（与缓存 `data/cache.db` 分离）。

#### 表结构

**lines 表** — 线路信息（62 条记录，31 线路 x 2 方向）

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | INTEGER PRIMARY KEY | 自增 ID |
| `line_id` | TEXT NOT NULL | 线路ID，如 `"2路"` |
| `line_name` | TEXT | 线路名称 |
| `direction` | INTEGER | 方向：0=上行，1=下行 |
| `direction_name` | TEXT | 中文方向 |
| `begin_station` | TEXT | 起点站名 |
| `end_station` | TEXT | 终点站名 |
| `up_begin_station` | TEXT | 上行起点 |
| `up_end_station` | TEXT | 上行终点 |
| `down_begin_station` | TEXT | 下行起点 |
| `down_end_station` | TEXT | 下行终点 |
| `up_begin_time` | TEXT | 上行首班时间 |
| `up_end_time` | TEXT | 上行末班时间 |
| `down_begin_time` | TEXT | 下行首班时间 |
| `down_end_time` | TEXT | 下行末班时间 |
| `loop_line` | INTEGER | 是否环线 |
| `support_realtime` | INTEGER | 是否支持实时 |
| `station_count` | INTEGER | 站点数量 |
| `first_station_id` | TEXT | 首站 ID |
| `last_station_id` | TEXT | 末站 ID |

**stations 表** — 站点明细（~2238 条记录）

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | INTEGER PRIMARY KEY | 自增 ID |
| `line_id` | TEXT NOT NULL | 线路ID |
| `line_name` | TEXT | 线路名称 |
| `direction` | INTEGER | 方向 |
| `direction_name` | TEXT | 中文方向 |
| `station_sort` | INTEGER | 站点序号 |
| `station_id` | TEXT | 上游站点 ID |
| `station_name` | TEXT | 站点名称 |
| `longitude` | REAL | 经度 |
| `latitude` | REAL | 纬度 |

**unique_stations 表** — 唯一站点（~1109 条记录）

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | INTEGER PRIMARY KEY | 自增 ID |
| `station_id` | TEXT UNIQUE | 上游站点 ID |
| `station_name` | TEXT | 站点名称 |
| `longitude` | REAL | 经度 |
| `latitude` | REAL | 纬度 |
| `lines` | TEXT | 经过该站的线路列表 |

### 数据导入流程

```
scripts/fetch_all_lines.py
  → 调用上游 API 获取线路数据
  → 写入 CSV 文件（现有逻辑）
  → 新增：写入 SQLite 数据库（data/bus_data.db）
```

修改 `fetch_all_lines.py`，在 CSV 写入之后追加 SQLite 写入逻辑：
- 使用 `sqlite3` 标准库
- 写入前清空表（`DELETE FROM lines/stations/unique_stations`），保证数据一致性
- 批量插入，使用 `executemany` 提高性能

### 每日更新

容器内通过 APScheduler（已在依赖中）定时执行 `fetch_all_lines.py`，每日凌晨 3:00 刷新数据。

```python
# app/core/scheduler.py
from apscheduler.schedulers.background import BackgroundScheduler
import subprocess

scheduler = BackgroundScheduler()

@scheduler.scheduled_job('cron', hour=3, minute=0)
def daily_data_refresh():
    subprocess.run(['python', 'scripts/fetch_all_lines.py'])
```

在 `app/main.py` 启动时注册 scheduler。

### 查询端点如何使用数据库

`/api/bus/query` 端点的执行流程：

1. **数据库先行**：从 `bus_data.db` 查询 `stations` 和 `lines` 表，获取站点名称、线路名称、方向名称等
2. **参数校验**：验证 line_id + direction + station_sort 在数据库中存在，不存在则返回 400
3. **单次上游请求**：仅调用一次 `scraper.get_line_realtime()` 获取实时数据
4. **合并响应**：将数据库信息与实时数据合并，返回精简 JSON

```python
# 伪代码
station = db.query("SELECT * FROM stations WHERE line_id=? AND direction=? AND station_sort=?", ...)
line = db.query("SELECT * FROM lines WHERE line_id=? AND direction=?", ...)
realtime = scraper.get_line_realtime(line_id, direction, station_sort)
# 合并返回
```

## 缓存

复用现有 `CacheManager`（`data/cache.db`）：

| 数据类型 | TTL | 说明 |
|---------|-----|------|
| 实时到站数据 | **10 秒** | `/api/bus/query` 使用 |
| 线路信息 | 24 小时 | 静态数据 |

缓存 key 格式：`bus_query:{line_id}:{direction}:{station_sort}`。

修改点：`app/api/bus.py` 中实时数据缓存 TTL 从 30s 改为 10s。

## Docker 配置

### Dockerfile

多阶段构建：

- **构建阶段**：`python:3.12-slim`，安装依赖
- **运行阶段**：`python:3.12-slim`，仅复制应用代码和依赖，非 root 用户运行

### .dockerignore

排除：`venv/`、`tests/`、`.git/`、`data/`、`__pycache__/`、`.env`、`*.pyc`

### 运行方式

```bash
# 构建镜像
docker build -t bus-watch .

# 运行容器
docker run -d -p 8000:8000 --env-file .env --name bus-watch bus-watch
```

### Token 管理

通过 `--env-file .env` 挂载环境变量。Token 过期后更新 `.env` 文件并重启容器。Scraper 支持热重载，但从环境变量读取的 token 需要重启生效。

### 数据持久化

SQLite 缓存文件 `data/cache.db` 可选通过 volume 挂载：
```bash
docker run -d -p 8000:8000 --env-file .env -v bus-watch-data:/app/data bus-watch
```

非必须——重启后缓存自动重建。

## 测试

- 使用 APIPost 或 curl 测试新端点
- 验证响应格式符合设计
- 验证错误场景（无效线路、无车辆运行）
- Docker 容器启动正常，健康检查通过

## 文件变更清单

| 文件 | 操作 | 说明 |
|------|------|------|
| `Dockerfile` | 新增 | 多阶段构建配置 |
| `.dockerignore` | 新增 | 排除不需要的文件 |
| `app/api/bus.py` | 修改 | 新增 `/api/bus/query` 端点 |
| `app/core/scraper.py` | 修改 | 可能需要微调返回格式解析 |
| `app/core/database.py` | 新增 | 数据库管理模块（lines/stations 表） |
| `app/core/scheduler.py` | 新增 | APScheduler 定时任务（每日刷新） |
| `app/main.py` | 修改 | 启动时注册 scheduler |
| `scripts/fetch_all_lines.py` | 修改 | 增加 SQLite 写入逻辑 |
