# API文档

## 基础信息

- **Base URL**: http://127.0.0.1:8000
- **数据格式**: JSON

## 接口列表

### 1. 健康检查

```
GET /health
```

**响应：**
```json
{
  "status": "healthy"
}
```

### 2. 查询线路信息

```
GET /api/bus/info
```

**参数：**
| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| line_id | string | 是 | 线路ID |
| direction | int | 否 | 方向，默认0 |

**响应：**
```json
{
  "success": true,
  "data": {
    "id": "线路ID",
    "name": "线路名称",
    "station": [...]
  },
  "timestamp": "2026-05-03T02:00:00"
}
```

### 3. 查询实时信息

```
GET /api/bus/realtime
```

**参数：**
| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| line_id | string | 是 | 线路ID |
| station_sort | int | 否 | 站点序号，默认0 |
| direction | int | 否 | 方向，默认0 |

**响应：**
```json
{
  "success": true,
  "data": {
    "bus_position": [...],
    "next_time": "3分钟"
  },
  "timestamp": "2026-05-03T02:00:00"
}
```

### 4. 查询最近公交车

```
GET /api/bus/next
```

**参数：**
| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| line_id | string | 是 | 线路ID |
| station_sort | int | 否 | 站点序号，默认0 |
| direction | int | 否 | 方向，默认0 |

**响应：**
```json
{
  "success": true,
  "data": {
    "bus_position": [...],
    "next_time": "3分钟"
  },
  "timestamp": "2026-05-03T02:00:00"
}
```

### 5. 查询路线坐标

```
GET /api/bus/route
```

**参数：**
| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| line_id | string | 是 | 线路ID |
| direction | int | 否 | 方向，默认0 |

**响应：**
```json
{
  "success": true,
  "data": [[31.18, 104.39], [31.17, 104.38]],
  "timestamp": "2026-05-03T02:00:00"
}
```

### 6. 查询站点实时信息

```
POST /api/station/realtime
```

**请求体：**
```json
[
  {
    "line_id": "线路ID",
    "select_station_sort": 16,
    "direction": 0
  }
]
```

**响应：**
```json
{
  "success": true,
  "data": {
    "station_line_real_time_info": []
  },
  "timestamp": "2026-05-03T02:00:00"
}
```

## 错误响应

```json
{
  "success": false,
  "error": {
    "code": 1001,
    "message": "错误信息"
  }
}
```
