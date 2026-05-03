# 德阳公交小程序 API 完整使用指南

> 基于 2026-05-03 MCP 抓包分析

## 基础信息

- **Base URL**: `https://deyang.bus.shanfupai.com:18443`
- **鉴权方式**: Bearer Token (JWT)
- **城市ID**: `510600`
- **Content-Type**: `application/json`

## 请求头格式

```json
{
  "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36 MicroMessenger/7.0.20.1781(0x6700143B) NetType/WIFI MiniProgramEnv/Windows WindowsWechat/WMPF WindowsWechat(0x63090a13) UnifiedPCWindowsWechat(0xf254173b) XWEB/19027",
  "Content-Type": "application/json",
  "cityId": "510600",
  "aId": "510600",
  "xweb_xhr": "1",
  "Referer": "https://servicewechat.com/wxc820c5bcbe5f1a85/19/page-frame.html",
  "Authorization": "Bearer <your_token>"
}
```

## API 端点详解

### 1. 获取所有线路列表

**端点**: `POST /realtime/api/line/get_all_lines` (推测)

**请求体**: 无 (GET 请求或空 POST)

**响应示例**:
```json
{
  "data": [
    {
      "line_id": "18路",
      "line_name": "18路",
      "up_begin_time": 23400,
      "up_end_time": 78900,
      "down_begin_time": 23400,
      "down_end_time": 78900,
      "up_begin_time_2": 0,
      "up_end_time_2": 0,
      "down_begin_time_2": 0,
      "down_end_time_2": 0,
      "up_begin_station": "城建活力城二区",
      "up_end_station": "保利翡丽湾",
      "down_begin_station": "保利翡丽湾",
      "down_end_station": "城建活力城二区",
      "loop_line": 0,
      "switch_way": -1,
      "support_qrcode": 1,
      "support_realtime": 1,
      "line_desc": ""
    },
    {
      "line_id": "2路",
      "line_name": "2路",
      "up_begin_time": 23400,
      "up_end_time": 77760,
      "down_begin_time": 23400,
      "down_end_time": 78000,
      "up_begin_time_2": 0,
      "up_end_time_2": 0,
      "down_begin_time_2": 0,
      "down_end_time_2": 0,
      "up_begin_station": "火车站城北公交总站",
      "up_end_station": "中医大德阳医院",
      "down_begin_station": "中医大德阳医院",
      "down_end_station": "汽车北站",
      "loop_line": 0,
      "switch_way": -1,
      "support_qrcode": 1,
      "support_realtime": 1,
      "line_desc": ""
    }
  ],
  "code": 1,
  "msg": null
}
```

**字段说明**:
- `line_id`: 线路ID，格式为 "X路" (如 "1路", "2路", "18路")
- `up_begin_time` / `up_end_time`: 上行运营时间 (秒数，从0点开始)
  - 23400秒 = 6:30 AM
  - 77760秒 = 21:36 PM
- `loop_line`: 是否环线 (0=否, 1=是)
- `support_realtime`: 是否支持实时查询 (1=支持)

---

### 2. 获取单条线路详细信息

**端点**: `POST /realtime/api/line/get_line_info`

**请求体**:
```json
{
  "line_id": "2路",
  "direction": 0
}
```

**参数说明**:
- `line_id`: 线路ID，格式 "X路"
- `direction`: 方向 (0=上行, 1=下行)

**响应示例**:
```json
{
  "data": {
    "id": "2路",
    "name": "2路",
    "up_begin_time": 23400,
    "up_end_time": 77760,
    "down_begin_time": 23400,
    "down_end_time": 78000,
    "up_begin_time_2": 0,
    "up_end_time_2": 0,
    "down_begin_time_2": 0,
    "down_end_time_2": 0,
    "up_begin_station": "火车站城北公交总站",
    "up_end_station": "中医大德阳医院",
    "down_begin_station": "中医大德阳医院",
    "down_end_station": "汽车北站",
    "loop_line": 0,
    "switch_way": -1,
    "support_qrcode": 1,
    "support_realtime": 1,
    "line_desc": "",
    "station": [
      {
        "id": "9299",
        "name": "火车站城北公交总站",
        "lon": 104.38908003,
        "lat": 31.16892516,
        "sort": 0
      },
      {
        "id": "9312",
        "name": "西一环路口",
        "lon": 104.389963,
        "lat": 31.163265,
        "sort": 1
      }
    ]
  },
  "code": 1,
  "msg": null
}
```

**station 数组字段**:
- `id`: 站点ID (字符串)
- `name`: 站点名称
- `lon`: 经度
- `lat`: 纬度
- `sort`: 站点序号 (从0开始)

---

### 3. 获取线路实时公交位置

**端点**: `POST /realtime/api/line/get_line_realtime`

**请求体**:
```json
{
  "line_id": "2路",
  "direction": 0,
  "select_station_sort": 8,
  "select_bus": null
}
```

**请求参数说明**:
- `line_id`: 线路ID，格式 "X路"
- `direction`: 方向 (0=上行, 1=下行)
- `select_station_sort`: **用户当前所在站点的序号**（用于计算到站时间）
- `select_bus`: 指定跟踪某辆公交车的ID（null=自动选择最近的公交车）

**响应示例**:
```json
{
  "data": {
    "bus_position": [
      {
        "bus_id": "506",
        "line_detail_id": "18",
        "primary_line": 1,
        "station_sort": 21.5,
        "lon": 104.404495,
        "lat": 31.122105,
        "angle": 174,
        "left_station": 0
      }
    ],
    "next_time": 1777791600,
    "select_bus": {
      "id": "506",
      "station_sort": 21.5,
      "left_station": 2,
      "arrive_time": 193,
      "distance": 1008
    }
  },
  "code": 1,
  "msg": null
}
```

**bus_position 数组字段**（所有运行中的公交车）:
- `bus_id`: 公交车唯一标识
- `line_detail_id`: 线路详情ID
- `primary_line`: 是否主线 (1=是)
- `station_sort`: **公交车当前所在站点序号**（小数表示在两站之间，如 21.5 表示在站点21和22之间）
- `lon`/`lat`: 公交车当前经纬度坐标
- `angle`: 行驶方向角度
- `left_station`: 此字段在 bus_position 中始终为 0，无实际意义
- `station_sort`: 当前所在站点序号 (可以是小数，如 10.5 表示在站点10和11之间)
- `lon` / `lat`: 当前经纬度
- `angle`: 行驶方向角度
- `left_station`: 距离下一站的站数

**select_bus 字段** (选中的公交车到站信息):
- `id`: 最近公交车的ID
- `station_sort`: 该公交车当前所在站点序号
- `left_station`: **公交车到用户站点还需经过的站数**（用户站点序号 - 公交车站点序号，取整数部分）
- `arrive_time`: **预计到站时间**（单位：秒）
- `distance`: **距离用户站点的距离**（单位：米）

**next_time**: 下一辆公交车的出发时间 (Unix 时间戳)

---

### 4. 获取线路路线坐标

**端点**: `GET /realtime/api/line/get_line_route`

**请求参数**:
```
?line_id=1路&direction=0
```

**响应示例**:
```json
{
  "data": [
    [31.17016066, 104.38995104],
    [31.1699538089, 104.3894394135],
    [31.1706333936, 104.3896161907]
  ],
  "code": 1,
  "msg": null
}
```

**数据格式**: 二维数组，每个元素为 `[纬度, 经度]`

---

### 5. 批量查询站点线路实时信息

**端点**: `POST /realtime/api/line/get_station_line_realtime`

**请求体**:
```json
{
  "line_info": [
    {
      "line_id": "1路",
      "select_station_sort": 0,
      "direction": 0
    },
    {
      "line_id": "2路",
      "select_station_sort": 5,
      "direction": 0
    }
  ]
}
```

**响应示例**:
```json
{
  "data": {
    "station_line_real_time_info": []
  },
  "code": 1,
  "msg": null
}
```

**注意**: 此接口返回结果可能为空，需要进一步测试。

---

### 6. 获取当前版本

**端点**: `GET /realtime/api/version/current`

**响应示例**:
```json
{
  "data": "20260422172454438",
  "code": 1,
  "msg": null
}
```

---

## Line ID 格式规范

**正确格式**: `"X路"` (中文"路")

**示例**:
- `"1路"` - 1路公交
- `"2路"` - 2路公交
- `"10路"` - 10路公交
- `"18路"` - 18路公交

**已验证可用的线路** (2026-05-03):
| 线路 | 上行起止站 | 下行起止站 | 运营时间 |
|------|-----------|-----------|----------|
| 1路 | 火车站城北公交总站 ↔ 汽车南站 | 汽车南站 ↔ 汽车北站 | 6:30-21:30 |
| 2路 | 火车站城北公交总站 ↔ 中医大德阳医院 | 中医大德阳医院 ↔ 汽车北站 | 6:30-21:36 |
| 3路 | - | - | - |
| 4路 | 太湖路东段 ↔ 汽车南站 | 汽车南站 ↔ 太湖路东段 | 6:35-20:02 |
| 5路 | - | - | - |
| 6路 | - | - | - |
| 7路 | - | - | - |
| 8路 | - | - | - |
| 10路 | - | - | - |
| 12路 | - | - | - |
| 15路 | - | - | - |
| 18路 | 城建活力城二区 ↔ 保利翡丽湾 | 保利翡丽湾 ↔ 城建活力城二区 | 6:30-21:55 |
| 20路 | - | - | - |
| 21路 | - | - | - |
| 23路 | - | - | - |
| 26路 | - | - | - |
| 28路 | - | - | - |

---

## 实时查询流程

### 完整的查询流程示例

1. **获取线路列表** (可选)
   ```bash
   POST /realtime/api/line/get_all_lines
   ```

2. **获取线路详情**
   ```bash
   POST /realtime/api/line/get_line_info
   Body: {"line_id": "2路", "direction": 0}
   ```

3. **获取实时公交位置**
   ```bash
   POST /realtime/api/line/get_line_realtime
   Body: {"line_id": "2路", "direction": 0, "select_station_sort": 8, "select_bus": null}
   ```

4. **获取路线坐标** (用于地图显示)
   ```bash
   GET /realtime/api/line/get_line_route?line_id=2路&direction=0
   ```

---

## 运营时间计算

运营时间以秒为单位，从当天 00:00:00 开始计算：

| 时间 | 秒数 |
|------|------|
| 06:00 | 21600 |
| 06:30 | 23400 |
| 07:00 | 25200 |
| 12:00 | 43200 |
| 18:00 | 64800 |
| 21:00 | 75600 |
| 21:30 | 77400 |
| 22:00 | 79200 |

---

## 常见问题

### Q: `bus_position` 中的 `station_sort` 用小数是什么意思？
A: 小数表示公交车在两个站点之间。例如 `21.5` 表示在站点21和22之间。这是**公交车的当前位置**。

### Q: `bus_position` 中的 `left_station` 为什么始终为 0？
A: 这个字段在 `bus_position` 数组中没有实际意义，始终为 0。到站信息请查看 `select_bus` 对象。

### Q: `select_bus` 中的 `left_station` 是什么意思？
A: 表示**公交车到用户站点还需经过的站数**。计算方式：用户站点序号 - 公交车站点序号（取整数部分）。例如用户在站点24，公交车在站点21.5，则 `left_station = 24 - 21 = 2`（还剩2站）。

### Q: `select_bus` 中的 `arrive_time` 是什么意思？
A: **预计到站时间**，单位为秒。例如 `193` 表示约 3.2 分钟后到站。

### Q: `select_bus` 中的 `distance` 是什么意思？
A: **公交车距离用户站点的距离**，单位为米。例如 `1008` 表示距离 1.008 公里。

### Q: `next_time` 是什么意思？
A: 下一辆公交车的**出发时间**（Unix 时间戳）。

### Q: `select_bus` 参数有什么用？
A: 用于指定跟踪某辆公交车。设为 `null` 时自动选择最近的公交车；设为具体 `bus_id` 时返回该公交车的到站信息。

### Q: Token 有效期是多久？
A: JWT Token 通常有效期约 2 天，需要定期刷新。

---

## 错误处理

所有 API 响应格式：
```json
{
  "data": <数据>,
  "code": 1,  // 1=成功, 0=失败
  "msg": null  // 错误信息 (成功时为 null)
}
```

**常见错误**:
- `code: 0, msg: "line not found"` - 线路ID格式错误或线路不存在
- `code: 0, msg: "unauthorized"` - Token 无效或已过期
