# 德阳公交实时到站数据服务

从德阳公交微信小程序抓取实时到站数据，提供API接口供外部系统查询。

## 功能特性

- 从微信小程序抓取实时公交数据
- 提供RESTful API查询接口
- 支持按线路和站点查询
- 内置缓存机制

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置

复制 `.env.example` 为 `.env` 并填写配置：

```bash
cp .env.example .env
```

需要配置的环境变量：
- `DYANG_BUS_AUTHORIZATION`: 微信小程序的authorization token

### 启动服务

```bash
uvicorn app.main:app --reload
```

访问 http://127.0.0.1:8000/docs 查看API文档。

## API接口

### 1. 查询线路信息

```
GET /api/bus/info?line_id={线路ID}&direction={方向}
```

### 2. 查询实时信息

```
GET /api/bus/realtime?line_id={线路ID}&station_sort={站点序号}&direction={方向}
```

### 3. 查询最近公交车

```
GET /api/bus/next?line_id={线路ID}&station_sort={站点序号}&direction={方向}
```

### 4. 查询路线坐标

```
GET /api/bus/route?line_id={线路ID}&direction={方向}
```

### 5. 查询站点实时信息

```
POST /api/station/realtime
Content-Type: application/json

[
  {
    "line_id": "线路ID",
    "select_station_sort": 站点序号,
    "direction": 方向
  }
]
```

## 项目结构

```
deyang-bus-tracker/
├── app/
│   ├── api/                 # API路由
│   ├── core/                # 核心模块
│   ├── models/              # 数据模型
│   └── utils/               # 工具函数
├── config/                  # 配置文件
├── docs/                    # 文档
├── tests/                   # 测试
└── requirements.txt         # 依赖
```

## 开发说明

1. 先进行抓包分析（参考 `docs/api_analysis.md`）
2. 根据分析结果完善数据采集模块
3. 运行测试：`pytest`

## 技术栈

- Python 3.10+
- FastAPI
- SQLite
- Pydantic

## 许可证

MIT
