# Bus-Watch 德阳公交追踪器

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

实时查询德阳市公交到站信息的 RESTful API 服务。通过逆向工程德阳公交微信小程序后端 API，将实时公交数据通过自有接口暴露。

## 功能特性

- **实时公交查询** — 查询公交车到站时间、距离、剩余站数
- **线路信息** — 获取公交线路详情、站点列表、运营时间
- **路线坐标** — 获取线路经纬度坐标，支持地图展示
- **批量查询** — 支持多线路多站点同时查询
- **智能缓存** — SQLite 缓存，实时数据 10s TTL，静态数据 24h TTL
- **定时刷新** — APScheduler 每日 03:00 自动更新本地数据
- **Token 热重载** — 无需重启服务即可更新 API Token
- **Docker 部署** — 多阶段构建，支持一键部署

## 快速开始

### 方式一：本地运行

```bash
# 克隆项目
git clone https://github.com/your-username/Bus-Watch.git
cd Bus-Watch

# 创建虚拟环境
python -m venv venv
source venv/Scripts/activate  # Windows
# source venv/bin/activate    # Linux/Mac

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 填写你的 Token

# 启动服务
uvicorn app.main:app --reload
```

### 方式二：Docker 部署

```bash
# 构建镜像
docker build -t bus-watch .

# 运行容器
docker run -d \
  --name bus-watch \
  -p 8000:8000 \
  --env-file .env \
  bus-watch
```

启动后访问 http://127.0.0.1:8000/docs 查看交互式 API 文档。

## API 接口

### 查询公交到站（推荐）

```http
GET /api/bus/query?line_id=2路&direction=0&station_sort=8
```

返回指定站点的最近公交车信息：

```json
{
  "success": true,
  "data": {
    "line_id": "2路",
    "direction": 0,
    "direction_text": "上行",
    "station_sort": 8,
    "station_name": "德阳大酒店",
    "nearest_bus": {
      "bus_id": "506",
      "left_station": 2,
      "distance": 1008,
      "arrive_time": 193
    },
    "bus_count": 3,
    "next_time": 1777791600
  },
  "timestamp": "2026-05-04T10:30:00"
}
```

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `line_id` | string | 是 | 线路ID，格式如 `2路`、`10路` |
| `direction` | int | 否 | 方向：0=上行（默认），1=下行 |
| `station_sort` | int | 是 | 站点序号（从 0 开始） |

### 其他接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/bus/next` | 查询最近公交车 |
| GET | `/api/bus/info` | 获取线路信息 |
| GET | `/api/bus/realtime` | 获取线路实时信息 |
| GET | `/api/bus/route` | 获取路线坐标 |
| POST | `/api/station/realtime` | 批量查询站点实时信息 |
| POST | `/api/bus/token` | 更新 API Token |

详细接口文档请访问 http://127.0.0.1:8000/docs

## 支持的线路

共 31 条线路，覆盖德阳市区主要公交网络：

| 线路 | 上行起点 | 上行终点 |
|------|----------|----------|
| 1路 | 火车站城北公交总站 | 汽车南站 |
| 2路 | 火车站城北公交总站 | 中医大德阳医院 |
| 3路 | 火车站城北公交总站 | 柏隆镇 |
| 4路 | 太湖路东段 | 汽车南站 |
| 5路 | 三元社区 | 荣华家园 |
| ... | ... | ... |

完整线路列表见 `data/all_lines_v2.csv`

## 项目结构

```
Bus-Watch/
├── app/
│   ├── api/                # API 路由
│   │   ├── bus.py          # 公交相关接口
│   │   └── station.py      # 站点相关接口
│   ├── core/               # 核心模块
│   │   ├── config.py       # 配置管理
│   │   ├── scraper.py      # 上游 API 抓取
│   │   ├── cache.py        # SQLite 缓存
│   │   ├── database.py     # 本地数据查询
│   │   └── scheduler.py    # 定时任务
│   ├── models/
│   │   └── schemas.py      # Pydantic 数据模型
│   ├── utils/
│   │   └── helpers.py      # 工具函数
│   └── main.py             # FastAPI 入口
├── config/
│   └── config.yaml         # 应用配置
├── data/                   # 数据文件（CSV、SQLite）
├── scripts/                # 工具脚本
│   └── refresh_token.py    # Token 刷新工具
├── tests/                  # 测试文件
├── docs/                   # 项目文档
├── Dockerfile              # Docker 构建文件
├── docker-compose.yml      # Docker Compose 配置
├── requirements.txt        # Python 依赖
└── .env.example            # 环境变量示例
```

## 配置说明

### 环境变量

在 `.env` 文件中配置：

```env
# 必填：微信小程序 Bearer Token（约2天过期）
DYANG_BUS_AUTHORIZATION=Bearer <your-jwt-token>

# 可选：API 基础地址
SCRAPER_BASE_URL=https://deyang.bus.shanfupai.com:18443
```

### Token 刷新

Token 有效期约 2 天，可通过以下方式刷新：

```bash
# 方式一：使用脚本自动抓包（需要 SunnyNet）
python scripts/refresh_token.py

# 方式二：手动更新
curl -X POST http://localhost:8000/api/bus/token \
  -H "Content-Type: application/json" \
  -d '{"token": "your-new-token"}'
```

## 开发

### 运行测试

```bash
# 运行所有测试
pytest

# 运行单个测试文件
pytest tests/test_cache.py -v

# 运行单个测试函数
pytest tests/test_api.py::test_health -v
```

### 技术栈

- **Web 框架**: FastAPI
- **数据校验**: Pydantic
- **数据库**: SQLite（缓存 + 本地数据）
- **HTTP 客户端**: Requests
- **定时任务**: APScheduler
- **容器化**: Docker

## 文档

- [API 完整指南](docs/api_complete_guide.md)
- [方向分析说明](docs/direction_analysis.md)
- [API 流量分析](docs/api_analysis.md)

## 许可证

[MIT](LICENSE)
