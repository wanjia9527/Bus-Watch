# 上行与下行方向数据分析

> 基于 2026-05-03 MCP 抓包分析 (18路)

## 关键发现

### 1. direction 参数的作用

| direction 值 | 含义 | 起点站 | 终点站 |
|-------------|------|--------|--------|
| 0 | 上行 | 城建活力城二区 | 保利翡丽湾 |
| 1 | 下行 | 保利翡丽湾 | 城建活力城二区 |

### 2. 站点数量差异

| 方向 | 站点数 |
|------|--------|
| direction=0 (上行) | 47 站 |
| direction=1 (下行) | 43 站 |

**结论**: 上行比下行多 4 个站点，说明这是一条**非对称线路**。

### 3. 站点 ID 完全不同

这是最重要的发现：**同名站点在不同方向有不同的 ID**

| 站点名称 | direction=0 ID | direction=1 ID |
|----------|----------------|----------------|
| 城建活力城二区 | 10678 | 10679 |
| 沭河路东 | 10680 | 10681 |
| 韶山路北段 | 10682 | 10683 |
| 韶山北路口 | 10684 | 10685 |
| 德阳药检所 | 9966 | 9996 |
| 渤海路中段 | 9998 | 10003 |
| 黄海东路口 | 10812 | 10813 |
| 长白山路 | 10000 | 10001 |
| 特变电工 | 9387 | 9731 |
| ... | ... | ... |

**结论**: 
- 站点 ID 在两个方向是**完全独立**的
- 同一站点名称对应两个不同的 ID
- 两个方向的 ID 集合**没有交集** (Common stations: 0)

### 4. 站点顺序

**Direction 0 (上行)**:
```
sort 0: 城建活力城二区 (起点)
sort 1: 沭河路东
sort 2: 韶山路北段
...
sort 46: 保利翡丽湾 (终点)
```

**Direction 1 (下行)**:
```
sort 0: 保利翡丽湾 (起点)
sort 1: 千岛湖路西
sort 2: 千岛湖路
...
sort 42: 城建活力城二区 (终点)
```

### 5. line_info 字段不变

无论 direction=0 还是 direction=1，以下字段**保持不变**:
- `up_begin_station`: 城建活力城二区
- `up_end_station`: 保利翡丽湾
- `down_begin_station`: 保利翡丽湾
- `down_end_station`: 城建活力城二区
- `up_begin_time`: 23400 (06:30)
- `up_end_time`: 78900 (21:55)
- `down_begin_time`: 23400 (06:30)
- `down_end_time`: 78900 (21:55)

**只有 `station` 数组会根据 direction 变化**

## 对代码的影响

### 1. 站点查询需要同时考虑两个方向

```python
# 错误: 只查询一个方向
station_id = "10678"  # 城建活力城二区 (direction=0)

# 正确: 需要根据方向选择正确的站点ID
if direction == 0:
    station_id = "10678"  # 城建活力城二区
else:
    station_id = "10679"  # 城建活力城二区 (direction=1)
```

### 2. 缓存键需要包含 direction

```python
# 错误: 可能返回错误方向的数据
cache_key = f"line_info:{line_id}"

# 正确: 区分方向
cache_key = f"line_info:{line_id}:{direction}"
```

### 3. 实时查询需要正确的 station_sort

```python
# 查询实时信息时，station_sort 必须是当前方向的站点序号
# direction=0 时，station_sort 范围是 0-46
# direction=1 时，station_sort 范围是 0-42
```

## 数据结构建议

### 方案 A: 为每个方向存储独立的站点列表

```python
line_data = {
    "line_id": "18路",
    "directions": {
        0: {
            "stations": [...],  # 47 stations
            "begin_station": "城建活力城二区",
            "end_station": "保利翡丽湾"
        },
        1: {
            "stations": [...],  # 43 stations
            "begin_station": "保利翡丽湾",
            "end_station": "城建活力城二区"
        }
    }
}
```

### 方案 B: 存储所有站点，用 direction 过滤

```python
line_data = {
    "line_id": "18路",
    "all_stations": {
        "10678": {"name": "城建活力城二区", "direction": 0, "sort": 0},
        "10679": {"name": "城建活力城二区", "direction": 1, "sort": 42},
        ...
    }
}
```

## 待验证

1. 其他线路是否也有同样的非对称情况？
2. 站点 ID 的命名规则是什么？
3. 是否存在单向线路？
