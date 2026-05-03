# Bus CLI Interactive Query Tool

**Date**: 2026-05-03
**Status**: Approved
**Author**: Claude

## Summary

A terminal-based interactive CLI tool for querying real-time bus arrival information. Users input a bus line, select direction, enter their station name, and receive formatted arrival predictions including bus ID, arrival time, remaining stops, and distance.

## Motivation

The existing API endpoints (`/api/bus/next`, `/api/bus/realtime`) require the caller to know the exact `line_id`, `direction`, and `station_sort` parameters. This CLI tool provides a guided, interactive flow that helps users discover and select these parameters through fuzzy matching and numbered menus.

## Scope

- Single file: `scripts/bus_cli.py` (~150 lines)
- Directly imports scraper module (no HTTP server required)
- Optional `rich` dependency for terminal formatting, with plain-text fallback
- No changes to existing API code

## Interaction Flow

```
🚀 德阳公交实时查询
─────────────────────
请输入线路名称: 1

📋 匹配到线路: 1路 (上行31站 / 下行36站)
   请选择方向:
   [1] 上行: 火车站城北公交总站 → 汽车南站 (31站)
   [2] 下行: 汽车南站 → 火车站城北公交总站 (36站)
请输入方向编号: 1

📍 请输入您所在的站点名称: 火车
   模糊匹配到以下站点:
   [1] 火车站城北公交总站 (第1站)
   [2] 火车站 (第5站)
   [0] 重新输入
请选择站点编号: 1

🚌 实时到站信息
─────────────────────
线路: 1路 上行
站点: 火车站城北公交总站 (第1站)
最近公交车: 506路
剩余站数: 3站
预计到站: 5分32秒
距离: 1.2公里
```

## Design Details

### 1. Script Structure

```python
scripts/bus_cli.py
├── fuzzy_match(query, candidates) -> list
├── load_all_lines() -> list  # calls scraper.get_all_lines()
├── smart_line_input(all_lines) -> (line_id, line_info_up, line_info_down)
├── direction_select(line_info_up, line_info_down) -> (int, station_list)
├── station_input(stations) -> station_sort
├── display_result(bus_data, station_name, direction_label)
└── main()
```

### 2. Fuzzy Matching Logic

- **Line input**: User enters `1` or `1路`. Auto-append `路` suffix if missing. Search against cached line list. If no exact match, search lines whose name contains the query string. Show all matches as numbered list.
- **Station input**: First attempt exact match against station list for the selected direction. If no match, fuzzy search station names containing the query. Show matches with station sort index. Input `0` to re-enter.
- **Direction**: Fixed 2-option numbered menu (1=上行, 2=下行).

### 3. Data Flow

```
User input line
  → Call upstream GET /realtime/api/line/get_all_lines via scraper (new method needed)
    → Fuzzy match user input against line list
  → Call scraper.get_line_info(line_id, 0) and scraper.get_line_info(line_id, 1)
    → Extract station lists and start/end stations for both directions
    → Display direction menu with start/end station names and站数

User selects direction
  → Use the pre-fetched station list for that direction

User inputs station name
  → Fuzzy match against station list
  → Extract station_sort from matched station

Query realtime
  → scraper.get_line_realtime(line_id, direction, station_sort)
  → Parse select_bus object for arrival prediction
  → Format and display
```

**Note**: A `get_all_lines()` method needs to be added to `DeyangBusScraper` to support line list fetching. This is a thin wrapper around the existing upstream endpoint `GET /realtime/api/line/get_all_lines`.

### 4. Output Formatting

- With `rich`: colored text, tables, panels
- Without `rich`: plain `print` with text separators (─────)
- Colors: titles in blue, bus info in green, warnings in yellow

### 5. Error Handling

- Invalid line input: show available lines list
- No bus running on selected line/direction: show message with next_time if available
- Network errors: catch exceptions, print user-friendly error
- Empty station match: list all stations in the direction for reference

## Dependencies

- `rich` (optional): `pip install rich` for formatted output
- Existing: `app.core.scraper`, `app.core.config`

## Testing

- Unit test `fuzzy_match` function with various inputs
- Unit test `smart_line_input` parsing logic
- Integration test with mocked scraper responses
- Manual test running `python scripts/bus_cli.py`

## Out of Scope

- No changes to existing API endpoints
- No web frontend
- No persistent storage of user preferences
- No multi-line or batch queries
