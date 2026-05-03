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

        # 先用原始输入匹配
        matched = fuzzy_match(user_input, line_names)

        # 无结果时尝试自动补全 "路" 后缀
        if not matched and not user_input.endswith("路"):
            matched = fuzzy_match(user_input + "路", line_names)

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
