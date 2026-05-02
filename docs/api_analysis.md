# 德阳公交小程序API分析

## 基础信息
- **Base URL**: `https://deyang.bus.shanfupai.com:18443`
- **鉴权方式**: 需要 `authorization` header
- **城市ID**: `510600`（德阳市）
- **小程序AppID**: `wxc820c5bcbe5f1a85`

## 主要API接口

### 1. 获取线路信息
- **URL**: `/realtime/api/line/get_line_info`
- **Method**: POST
- **请求体**:
```json
{
  "line_id": "线路ID",
  "direction": 0
}
```
- **响应示例**:
```json
{
  "data": {
    "id": "线路ID",
    "name": "线路名称",
    "up_begin_station": "起始站",
    "up_end_station": "终点站",
    "station": [
      {
        "id": "站点ID",
        "name": "站点名称",
        "lon": 104.3977129244,
        "lat": 31.1807755271,
        "sort": 0
      }
    ]
  },
  "code": 1,
  "msg": null
}
```

### 2. 获取线路实时信息
- **URL**: `/realtime/api/line/get_line_realtime`
- **Method**: POST
- **请求体**:
```json
{
  "line_id": "线路ID",
  "direction": 0,
  "select_station_sort": 16,
  "select_bus": null
}
```
- **响应示例**:
```json
{
  "data": {
    "bus_position": [],
    "next_time": null,
    "select_bus": null
  },
  "code": 1,
  "msg": null
}
```

### 3. 获取站点线路实时信息
- **URL**: `/realtime/api/line/get_station_line_realtime`
- **Method**: POST
- **请求体**:
```json
{
  "line_info": [
    {
      "line_id": "线路ID",
      "select_station_sort": 16,
      "direction": 0
    }
  ]
}
```
- **响应示例**:
```json
{
  "data": {
    "station_line_real_time_info": []
  },
  "code": 1,
  "msg": null
}
```

### 4. 获取线路路线坐标
- **URL**: `/realtime/api/line/get_line_route`
- **Method**: GET
- **参数**: `line_id`, `direction`
- **响应**: 坐标点数组

### 5. 根据位置获取站点
- **URL**: `/realtime/api/line/get_station_by_location`
- **Method**: POST

### 6. 获取当前版本
- **URL**: `/realtime/api/version/current`
- **Method**: GET

### 7. 查询收藏
- **URL**: `/realtime/api/favorite/query`
- **Method**: GET
- **参数**: `line_id`

## 请求头信息
```
cityid: 510600
authorization: [鉴权token]
aid: 510600
content-type: application/json
```
