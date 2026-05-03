# 公交 CLI 交互式查询工具 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现一个终端交互式 CLI 工具，用户输入线路、选择方向、输入站点名，获得格式化的实时到站预测信息。

**Architecture:** 新增 `scripts/bus_cli.py` 作为独立脚本，直接调用 scraper 模块获取数据。需要在 `DeyangBusScraper` 中新增 `get_all_lines()` 方法以支持线路列表获取。使用 `rich` 库做终端美化，无则降级为纯文本。

**Tech Stack:** Python, rich (可选), pytest, unittest.mock

---

### Task 1: 在 scraper 中新增 get_all_lines 方法

**Files:**
- Modify: `app/core/scraper.py`
- Test: `tests/test_scraper.py`

- [ ] **Step 1: 编写 get_all_lines 测试**

在 `tests/test_scraper.py` 末尾追加：

```python
def test_get_all_lines(scraper):
    """测试获取所有线路列表"""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "code": 1,
        "data": [
            {"id": "1路", "name": "1路", "up_begin_station": "火车站", "up_end_station": "汽车南站"},
            {"id": "2路", "name": "2路", "up_begin_station": "火车站", "up_end_station": "中医大德阳医院"}
        ]
    }
    mock_response.raise_for_status = Mock()

    with patch.object(scraper.session, 'request', return_value=mock_response):
        result = scraper.get_all_lines()
        assert result is not None
        assert len(result) == 2
        assert result[0]["id"] == "1路"


def test_get_all_lines_failure(scraper):
    """测试获取线路列表失败"""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"code": 0, "msg": "error"}
    mock_response.raise_for_status = Mock()

    with patch.object(scraper.session, 'request', return_value=mock_response):
        result = scraper.get_all_lines()
        assert result is None
```

- [ ] **Step 2: 运行测试确认失败**

Run: `source venv/Scripts/activate && pytest tests/test_scraper.py::test_get_all_lines -v`
Expected: FAIL — `AttributeError: 'DeyangBusScraper' object has no attribute 'get_all_lines'`

- [ ] **Step 3: 在 scraper.py 中实现 get_all_lines**

在 `app/core/scraper.py` 的 `get_line_route` 方法之后、`get_realtime_arrival` 方法之前添加：

```python
def get_all_lines(self) -> Optional[List[Dict]]:
    """获取所有线路列表"""
    url = f"{self.base_url}/realtime/api/line/get_all_lines"
    result = self._request("GET", url)

    if result and result.get("code") == 1:
        return result.get("data")
    return None
```

- [ ] **Step 4: 运行测试确认通过**

Run: `source venv/Scripts/activate && pytest tests/test_scraper.py -v`
Expected: 全部 PASS

- [ ] **Step 5: 提交**

```bash
git add app/core/scraper.py tests/test_scraper.py
git commit -m "feat: add get_all_lines method to scraper"
```

---

### Task 2: 创建 CLI 核心工具函数

**Files:**
- Create: `scripts/bus_cli.py`
- Test: `tests/test_bus_cli.py`

- [ ] **Step 1: 编写 fuzzy_match 测试**

创建 `tests/test_bus_cli.py`：

```python
# tests/test_bus_cli.py
import pytest
from scripts.bus_cli import fuzzy_match


def test_fuzzy_match_exact():
    """精确匹配"""
    candidates = ["1路", "2路", "10路", "12路"]
    result = fuzzy_match("1路", candidates)
    assert result == ["1路"]


def test_fuzzy_match_partial():
    """部分匹配"""
    candidates = ["1路", "2路", "10路", "12路"]
    result = fuzzy_match("1", candidates)
    assert "1路" in result
    assert "10路" in result
    assert "12路" in result


def test_fuzzy_match_chinese():
    """中文模糊匹配"""
    candidates = ["火车站城北公交总站", "火车站", "汽车南站", "汽车北站"]
    result = fuzzy_match("火车", candidates)
    assert "火车站城北公交总站" in result
    assert "火车站" in result
    assert len(result) == 2


def test_fuzzy_match_no_result():
    """无匹配结果"""
    candidates = ["1路", "2路"]
    result = fuzzy_match("XYZ", candidates)
    assert result == []


def test_fuzzy_match_empty_candidates():
    """空候选列表"""
    result = fuzzy_match("1", [])
    assert result == []
```

- [ ] **Step 2: 运行测试确认失败**

Run: `source venv/Scripts/activate && pytest tests/test_bus_cli.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.bus_cli'`

- [ ] **Step 3: 创建 scripts/bus_cli.py 并实现 fuzzy_match**

创建 `scripts/bus_cli.py`：

```python
#!/usr/bin/env python
# scripts/bus_cli.py
"""德阳公交实时查询 CLI 工具"""
import sys
import os

# 将项目根目录加入 sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from typing import List, Tuple, Optional, Dict


def fuzzy_match(query: str, candidates: List[str]) -> List[str]:
    """模糊匹配：先精确匹配，无结果则搜索包含关键词的项"""
    if not candidates:
        return []

    # 精确匹配
    if query in candidates:
        return [query]

    # 模糊匹配：包含关键词
    return [c for c in candidates if query in c]
```

- [ ] **Step 4: 运行测试确认通过**

Run: `source venv/Scripts/activate && pytest tests/test_bus_cli.py -v`
Expected: 全部 PASS

- [ ] **Step 5: 提交**

```bash
git add scripts/bus_cli.py tests/test_bus_cli.py
git commit -m "feat: add bus CLI script with fuzzy_match function"
```

---

### Task 3: 实现 load_all_lines 和 smart_line_input

**Files:**
- Modify: `scripts/bus_cli.py`
- Modify: `tests/test_bus_cli.py`

- [ ] **Step 1: 编写 load_all_lines 和 smart_line_input 测试**

在 `tests/test_bus_cli.py` 末尾追加：

```python
from unittest.mock import patch, MagicMock


def test_load_all_lines():
    """测试加载所有线路"""
    mock_lines = [
        {"id": "1路", "name": "1路", "up_begin_station": "火车站", "up_end_station": "汽车南站"},
        {"id": "2路", "name": "2路", "up_begin_station": "火车站", "up_end_station": "中医大"}
    ]
    with patch("scripts.bus_cli.scraper") as mock_scraper:
        mock_scraper.get_all_lines.return_value = mock_lines
        from scripts.bus_cli import load_all_lines
        result = load_all_lines()
        assert len(result) == 2
        assert result[0]["id"] == "1路"


def test_load_all_lines_failure():
    """测试加载线路失败"""
    with patch("scripts.bus_cli.scraper") as mock_scraper:
        mock_scraper.get_all_lines.return_value = None
        from scripts.bus_cli import load_all_lines
        result = load_all_lines()
        assert result == []


def test_smart_line_input_exact_match():
    """测试智能线路输入 - 精确匹配"""
    all_lines = [
        {"id": "1路", "name": "1路"},
        {"id": "2路", "name": "2路"},
        {"id": "10路", "name": "10路"}
    ]
    with patch("scripts.bus_cli.input", return_value="1路"):
        from scripts.bus_cli import smart_line_input
        line_id, matched = smart_line_input(all_lines)
        assert line_id == "1路"
        assert matched == ["1路"]


def test_smart_line_input_auto_suffix():
    """测试智能线路输入 - 自动补全路字"""
    all_lines = [
        {"id": "1路", "name": "1路"},
        {"id": "2路", "name": "2路"}
    ]
    with patch("scripts.bus_cli.input", return_value="1"):
        from scripts.bus_cli import smart_line_input
        line_id, matched = smart_line_input(all_lines)
        assert line_id == "1路"


def test_smart_line_input_fuzzy():
    """测试智能线路输入 - 模糊匹配多条线路"""
    all_lines = [
        {"id": "1路", "name": "1路"},
        {"id": "10路", "name": "10路"},
        {"id": "12路", "name": "12路"},
        {"id": "2路", "name": "2路"}
    ]
    # 输入 "1" 匹配到多条，选择第2个 (10路)
    with patch("scripts.bus_cli.input", side_effect=["1", "2"]):
        from scripts.bus_cli import smart_line_input
        line_id, matched = smart_line_input(all_lines)
        assert line_id == "10路"
        assert len(matched) == 3
```

- [ ] **Step 2: 运行测试确认失败**

Run: `source venv/Scripts/activate && pytest tests/test_bus_cli.py -v`
Expected: FAIL — `load_all_lines` / `smart_line_input` 未定义

- [ ] **Step 3: 在 bus_cli.py 中实现 load_all_lines 和 smart_line_input**

在 `scripts/bus_cli.py` 的 `fuzzy_match` 函数之后追加：

```python
from app.core.scraper import scraper


def load_all_lines() -> List[Dict]:
    """从上游 API 获取所有线路列表"""
    lines = scraper.get_all_lines()
    return lines if lines else []


def smart_line_input(all_lines: List[Dict]) -> Tuple[str, List[str]]:
    """智能线路输入：自动补全、模糊匹配、多结果选择

    Returns:
        (line_id, matched_names) — 用户确认的线路ID和匹配到的线路名列表
    """
    line_names = [l["name"] for l in all_lines]
    name_to_id = {l["name"]: l["id"] for l in all_lines}

    while True:
        user_input = input("请输入线路名称: ").strip()
        if not user_input:
            continue

        # 自动补全 "路" 后缀
        if not user_input.endswith("路"):
            user_input += "路"

        matched = fuzzy_match(user_input, line_names)

        if len(matched) == 0:
            print(f"  未找到匹配的线路: {user_input}")
            print(f"  可用线路: {', '.join(line_names[:10])}...")
            continue

        if len(matched) == 1:
            return name_to_id[matched[0]], matched

        # 多条匹配，让用户选择
        print(f"  匹配到 {len(matched)} 条线路:")
        for i, name in enumerate(matched, 1):
            print(f"  [{i}] {name}")
        try:
            choice = int(input("请选择线路编号: ").strip())
            if 1 <= choice <= len(matched):
                return name_to_id[matched[choice - 1]], matched
        except (ValueError, EOFError):
            pass
        print("  无效输入，请重新选择")
```

- [ ] **Step 4: 运行测试确认通过**

Run: `source venv/Scripts/activate && pytest tests/test_bus_cli.py -v`
Expected: 全部 PASS

- [ ] **Step 5: 提交**

```bash
git add scripts/bus_cli.py tests/test_bus_cli.py
git commit -m "feat: add load_all_lines and smart_line_input functions"
```

---

### Task 4: 实现 direction_select

**Files:**
- Modify: `scripts/bus_cli.py`
- Modify: `tests/test_bus_cli.py`

- [ ] **Step 1: 编写 direction_select 测试**

在 `tests/test_bus_cli.py` 末尾追加：

```python
def test_direction_select_up():
    """测试方向选择 - 上行"""
    info_up = {
        "raw_data": {"up_begin_station": "火车站", "up_end_station": "汽车南站", "station": [{"id": "1", "name": "站1", "sort": 0}]},
        "line_name": "1路"
    }
    info_down = {
        "raw_data": {"down_begin_station": "汽车南站", "down_end_station": "火车站", "station": [{"id": "2", "name": "站A", "sort": 0}]},
        "line_name": "1路"
    }
    with patch("scripts.bus_cli.input", return_value="1"):
        from scripts.bus_cli import direction_select
        direction, stations = direction_select(info_up, info_down)
        assert direction == 0
        assert stations[0]["name"] == "站1"


def test_direction_select_down():
    """测试方向选择 - 下行"""
    info_up = {
        "raw_data": {"up_begin_station": "火车站", "up_end_station": "汽车南站", "station": []},
        "line_name": "1路"
    }
    info_down = {
        "raw_data": {"down_begin_station": "汽车南站", "down_end_station": "火车站", "station": [{"id": "2", "name": "站A", "sort": 0}]},
        "line_name": "1路"
    }
    with patch("scripts.bus_cli.input", return_value="2"):
        from scripts.bus_cli import direction_select
        direction, stations = direction_select(info_up, info_down)
        assert direction == 1
        assert stations[0]["name"] == "站A"
```

- [ ] **Step 2: 运行测试确认失败**

Run: `source venv/Scripts/activate && pytest tests/test_bus_cli.py::test_direction_select_up -v`
Expected: FAIL — `direction_select` 未定义

- [ ] **Step 3: 在 bus_cli.py 中实现 direction_select**

在 `smart_line_input` 函数之后追加：

```python
def direction_select(
    info_up: Optional[Dict],
    info_down: Optional[Dict]
) -> Tuple[int, List[Dict]]:
    """方向选择菜单

    Returns:
        (direction, stations) — direction: 0=上行 1=下行, stations: 该方向站点列表
    """
    up_data = info_up["raw_data"] if info_up else {}
    down_data = info_down["raw_data"] if info_down else {}

    up_begin = up_data.get("up_begin_station", "未知")
    up_end = up_data.get("up_end_station", "未知")
    up_stations = up_data.get("station", [])
    up_count = len(up_stations)

    down_begin = down_data.get("down_begin_station", "未知")
    down_end = down_data.get("down_end_station", "未知")
    down_stations = down_data.get("station", [])
    down_count = len(down_stations)

    print(f"\n  请选择方向:")
    print(f"  [1] 上行: {up_begin} → {up_end} ({up_count}站)")
    print(f"  [2] 下行: {down_begin} → {down_end} ({down_count}站)")

    while True:
        try:
            choice = int(input("请输入方向编号: ").strip())
            if choice == 1:
                return 0, up_stations
            elif choice == 2:
                return 1, down_stations
        except (ValueError, EOFError):
            pass
        print("  无效输入，请输入 1 或 2")
```

- [ ] **Step 4: 运行测试确认通过**

Run: `source venv/Scripts/activate && pytest tests/test_bus_cli.py -v`
Expected: 全部 PASS

- [ ] **Step 5: 提交**

```bash
git add scripts/bus_cli.py tests/test_bus_cli.py
git commit -m "feat: add direction_select function to bus CLI"
```

---

### Task 5: 实现 station_input

**Files:**
- Modify: `scripts/bus_cli.py`
- Modify: `tests/test_bus_cli.py`

- [ ] **Step 1: 编写 station_input 测试**

在 `tests/test_bus_cli.py` 末尾追加：

```python
def test_station_input_exact():
    """测试站点输入 - 精确匹配"""
    stations = [
        {"id": "1", "name": "火车站城北公交总站", "sort": 0.0},
        {"id": "2", "name": "火车站", "sort": 5.0},
        {"id": "3", "name": "汽车南站", "sort": 10.0}
    ]
    with patch("scripts.bus_cli.input", return_value="火车站城北公交总站"):
        from scripts.bus_cli import station_input
        result = station_input(stations)
        assert result == 0.0


def test_station_input_fuzzy_select():
    """测试站点输入 - 模糊匹配后选择"""
    stations = [
        {"id": "1", "name": "火车站城北公交总站", "sort": 0.0},
        {"id": "2", "name": "火车站", "sort": 5.0},
        {"id": "3", "name": "汽车南站", "sort": 10.0}
    ]
    # 输入 "火车" 匹配到2个，选择第2个 (火车站, sort=5.0)
    with patch("scripts.bus_cli.input", side_effect=["火车", "2"]):
        from scripts.bus_cli import station_input
        result = station_input(stations)
        assert result == 5.0


def test_station_input_retry():
    """测试站点输入 - 无效输入后重试"""
    stations = [
        {"id": "1", "name": "火车站", "sort": 0.0},
    ]
    # 第一次输入不存在的站点，第二次输入0重新输入，第三次正确输入
    with patch("scripts.bus_cli.input", side_effect=["不存在的站", "0", "火车站"]):
        from scripts.bus_cli import station_input
        result = station_input(stations)
        assert result == 0.0
```

- [ ] **Step 2: 运行测试确认失败**

Run: `source venv/Scripts/activate && pytest tests/test_bus_cli.py::test_station_input_exact -v`
Expected: FAIL — `station_input` 未定义

- [ ] **Step 3: 在 bus_cli.py 中实现 station_input**

在 `direction_select` 函数之后追加：

```python
def station_input(stations: List[Dict]) -> float:
    """站点输入：精确匹配 + 模糊搜索

    Returns:
        station_sort — 匹配站点的序号（float，如 21.5 表示第21和22站之间）
    """
    station_names = [s["name"] for s in stations]
    name_to_sort = {s["name"]: s["sort"] for s in stations}

    while True:
        user_input = input("\n📍 请输入您所在的站点名称: ").strip()
        if not user_input:
            continue

        # 精确匹配
        if user_input in name_to_sort:
            sort_val = name_to_sort[user_input]
            idx = station_names.index(user_input) + 1
            print(f"  ✓ 已选择: {user_input} (第{sort_val}站)")
            return sort_val

        # 模糊匹配
        matched = fuzzy_match(user_input, station_names)
        if not matched:
            print(f"  未找到匹配的站点: {user_input}")
            print(f"  该方向部分站点: {', '.join(station_names[:8])}")
            continue

        if len(matched) == 1:
            sort_val = name_to_sort[matched[0]]
            print(f"  ✓ 已选择: {matched[0]} (第{sort_val}站)")
            return sort_val

        # 多个匹配
        print(f"  模糊匹配到以下站点:")
        print(f"  [0] 重新输入")
        for i, name in enumerate(matched, 1):
            sort_val = name_to_sort[name]
            print(f"  [{i}] {name} (第{sort_val}站)")

        try:
            choice = int(input("请选择站点编号: ").strip())
            if choice == 0:
                continue
            if 1 <= choice <= len(matched):
                sort_val = name_to_sort[matched[choice - 1]]
                print(f"  ✓ 已选择: {matched[choice - 1]} (第{sort_val}站)")
                return sort_val
        except (ValueError, EOFError):
            pass
        print("  无效输入，请重新选择")
```

- [ ] **Step 4: 运行测试确认通过**

Run: `source venv/Scripts/activate && pytest tests/test_bus_cli.py -v`
Expected: 全部 PASS

- [ ] **Step 5: 提交**

```bash
git add scripts/bus_cli.py tests/test_bus_cli.py
git commit -m "feat: add station_input function to bus CLI"
```

---

### Task 6: 实现 display_result 和 main 入口

**Files:**
- Modify: `scripts/bus_cli.py`
- Modify: `tests/test_bus_cli.py`

- [ ] **Step 1: 编写 display_result 测试**

在 `tests/test_bus_cli.py` 末尾追加：

```python
def test_display_result_with_bus(capsys):
    """测试结果展示 - 有公交车"""
    bus_data = {
        "select_bus": {
            "id": "506",
            "left_station": 3,
            "arrive_time": 332,
            "distance": 1200
        },
        "bus_position": [{"bus_id": "506"}]
    }
    from scripts.bus_cli import display_result
    display_result(bus_data, "火车站", "1路 上行")
    captured = capsys.readouterr()
    assert "506" in captured.out
    assert "3站" in captured.out


def test_display_result_no_bus(capsys):
    """测试结果展示 - 无公交车"""
    bus_data = {
        "select_bus": None,
        "bus_position": []
    }
    from scripts.bus_cli import display_result
    display_result(bus_data, "火车站", "1路 上行")
    captured = capsys.readouterr()
    assert "暂无" in captured.out or "无" in captured.out


def test_format_time():
    """测试时间格式化"""
    from scripts.bus_cli import format_time
    assert format_time(0) == "0秒"
    assert format_time(30) == "30秒"
    assert format_time(60) == "1分0秒"
    assert format_time(332) == "5分32秒"
    assert format_time(3600) == "60分0秒"


def test_format_distance():
    """测试距离格式化"""
    from scripts.bus_cli import format_distance
    assert format_distance(0) == "0米"
    assert format_distance(500) == "500米"
    assert format_distance(1000) == "1.0公里"
    assert format_distance(1500) == "1.5公里"
```

- [ ] **Step 2: 运行测试确认失败**

Run: `source venv/Scripts/activate && pytest tests/test_bus_cli.py::test_format_time -v`
Expected: FAIL — `format_time` 未定义

- [ ] **Step 3: 在 bus_cli.py 中实现 format_time、format_distance、display_result、main**

在 `station_input` 函数之后追加：

```python
def format_time(seconds: int) -> str:
    """将秒数格式化为 X分X秒"""
    if seconds < 60:
        return f"{seconds}秒"
    minutes = seconds // 60
    secs = seconds % 60
    return f"{minutes}分{secs}秒"


def format_distance(meters: int) -> str:
    """将米数格式化为可读距离"""
    if meters < 1000:
        return f"{meters}米"
    return f"{meters / 1000:.1f}公里"


def display_result(bus_data: Dict, station_name: str, direction_label: str):
    """格式化输出到站信息"""
    select_bus = bus_data.get("select_bus")
    bus_positions = bus_data.get("bus_position", [])

    print(f"\n🚌 实时到站信息")
    print("─" * 30)
    print(f"线路: {direction_label}")
    print(f"站点: {station_name}")

    if select_bus and select_bus.get("id"):
        bus_id = select_bus["id"]
        left = select_bus.get("left_station", 0)
        arrive = select_bus.get("arrive_time", 0)
        dist = select_bus.get("distance", 0)
        print(f"最近公交车: {bus_id}")
        print(f"剩余站数: {left}站")
        print(f"预计到站: {format_time(arrive)}")
        print(f"距离: {format_distance(dist)}")
    elif bus_positions:
        print(f"当前有 {len(bus_positions)} 辆车在运行，但无法计算到站时间")
        print("（可能您选择的站点不在公交车运行方向上）")
    else:
        print("暂无公交车运行信息")
        next_time = bus_data.get("next_time")
        if next_time:
            print(f"下一班发车时间: {next_time}")
    print()


def main():
    """主入口"""
    try:
        print("🚌 德阳公交实时查询")
        print("─" * 30)

        # Step 1: 加载线路列表
        print("正在加载线路列表...")
        all_lines = load_all_lines()
        if not all_lines:
            print("❌ 无法获取线路列表，请检查网络连接和 Token 是否有效")
            sys.exit(1)

        # Step 2: 智能线路输入
        line_id, matched = smart_line_input(all_lines)
        print(f"\n📋 匹配到线路: {line_id} (共{len(matched)}条匹配)")

        # Step 3: 获取线路详细信息（两个方向）
        result_up = scraper.get_line_info(line_id, 0)
        result_down = scraper.get_line_info(line_id, 1)

        # 将 LineInfo 对象转为 dict 供 direction_select 使用
        info_up = {"raw_data": result_up.raw_data, "line_name": result_up.line_name} if result_up else None
        info_down = {"raw_data": result_down.raw_data, "line_name": result_down.line_name} if result_down else None

        if not info_up and not info_down:
            print(f"❌ 无法获取 {line_id} 的线路信息")
            sys.exit(1)

        # Step 4: 方向选择
        direction, stations = direction_select(info_up, info_down)

        if not stations:
            print("❌ 该方向暂无站点信息")
            sys.exit(1)

        # Step 5: 站点输入
        station_sort = station_input(stations)
        station_name = ""
        for s in stations:
            if s["sort"] == station_sort:
                station_name = s["name"]
                break

        # Step 6: 查询实时数据
        print("\n正在查询实时数据...")
        direction_label = f"{line_id} {'上行' if direction == 0 else '下行'}"
        realtime_data = scraper.get_line_realtime(line_id, direction, station_sort)

        if realtime_data:
            display_result(realtime_data, station_name, direction_label)
        else:
            print(f"\n❌ 无法获取 {direction_label} 的实时数据")
            print("请稍后重试，或检查该线路是否在运营时间内")

    except KeyboardInterrupt:
        print("\n\n👋 已退出查询")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: 运行测试确认通过**

Run: `source venv/Scripts/activate && pytest tests/test_bus_cli.py -v`
Expected: 全部 PASS

- [ ] **Step 5: 提交**

```bash
git add scripts/bus_cli.py tests/test_bus_cli.py
git commit -m "feat: complete bus CLI with display_result and main entry"
```

---

### Task 7: 端到端验证

**Files:**
- Modify: `scripts/bus_cli.py`（如需修复）

- [ ] **Step 1: 运行全部测试**

Run: `source venv/Scripts/activate && pytest tests/test_bus_cli.py -v`
Expected: 全部 PASS

- [ ] **Step 2: 手动运行 CLI 验证交互流程**

Run: `source venv/Scripts/activate && python scripts/bus_cli.py`
手动测试：
1. 输入 `1` — 应自动匹配 `1路`
2. 选择方向 `1` — 应显示上行站点信息
3. 输入 `火车` — 应模糊匹配到火车站相关站点
4. 选择站点 — 应显示实时到站信息

- [ ] **Step 3: 最终提交**

```bash
git add -A
git commit -m "feat: bus CLI interactive query tool complete"
```
