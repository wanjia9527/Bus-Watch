#!/usr/bin/env python
# scripts/bus_cli.py
"""德阳公交实时查询 CLI 工具"""
import sys
import os
import csv

# 将项目根目录加入 sys.path
PROJECT_ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, PROJECT_ROOT)

from typing import List, Tuple, Dict


def fuzzy_match(query: str, candidates: List[str]) -> List[str]:
    """模糊匹配：先精确匹配，无结果则搜索包含关键词的项"""
    if not candidates:
        return []

    # 精确匹配
    if query in candidates:
        return [query]

    # 模糊匹配：包含关键词
    return [c for c in candidates if query in c]


def load_all_lines() -> List[Dict]:
    """从本地 CSV 加载所有线路列表"""
    csv_path = os.path.join(PROJECT_ROOT, "data", "all_lines_v2.csv")
    lines = []
    seen = set()
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            line_id = row["line_id"]
            if line_id not in seen:
                seen.add(line_id)
                lines.append({
                    "id": line_id,
                    "name": row["line_name"],
                })
    return lines


def load_line_info(line_id: str) -> Dict:
    """从本地 CSV 加载线路的上下行信息和站点"""
    lines_csv = os.path.join(PROJECT_ROOT, "data", "all_lines_v2.csv")
    stations_csv = os.path.join(PROJECT_ROOT, "data", "all_stations_v2.csv")

    info = {"up": None, "down": None, "up_stations": [], "down_stations": []}
    with open(lines_csv, "r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["line_id"] == line_id:
                if row["direction"] == "0":
                    info["up"] = row
                else:
                    info["down"] = row

    with open(stations_csv, "r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["line_id"] == line_id:
                station = {
                    "id": row["station_id"],
                    "name": row["station_name"],
                    "sort": float(row["station_sort"]),
                    "lon": float(row["longitude"]),
                    "lat": float(row["latitude"]),
                }
                if row["direction"] == "0":
                    info["up_stations"].append(station)
                else:
                    info["down_stations"].append(station)

    return info


from app.core.scraper import scraper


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
    info: Dict,
) -> Tuple[int, List[Dict]]:
    """方向选择菜单

    Args:
        info: load_line_info 返回的线路信息字典

    Returns:
        (direction, stations) — direction: 0=上行 1=下行, stations: 该方向站点列表
    """
    up_row = info.get("up") or {}
    down_row = info.get("down") or {}
    up_stations = info.get("up_stations", [])
    down_stations = info.get("down_stations", [])

    up_begin = up_row.get("up_begin_station", "未知")
    up_end = up_row.get("up_end_station", "未知")
    up_count = len(up_stations)

    down_begin = down_row.get("down_begin_station", "未知")
    down_end = down_row.get("down_end_station", "未知")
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
            print(f"  ✓ 已选择: {user_input} (第{_format_sort(sort_val)}站)")
            return sort_val

        # 模糊匹配
        matched = fuzzy_match(user_input, station_names)
        if not matched:
            print(f"  未找到匹配的站点: {user_input}")
            print(f"  该方向部分站点: {', '.join(station_names[:15])}")
            continue

        if len(matched) == 1:
            sort_val = name_to_sort[matched[0]]
            print(f"  ✓ 已选择: {matched[0]} (第{_format_sort(sort_val)}站)")
            return sort_val

        # 多个匹配
        print(f"  模糊匹配到以下站点:")
        print(f"  [0] 重新输入")
        for i, name in enumerate(matched, 1):
            sort_val = name_to_sort[name]
            print(f"  [{i}] {name} (第{_format_sort(sort_val)}站)")

        try:
            choice = int(input("请选择站点编号: ").strip())
            if choice == 0:
                continue
            if 1 <= choice <= len(matched):
                sort_val = name_to_sort[matched[choice - 1]]
                print(f"  ✓ 已选择: {matched[choice - 1]} (第{_format_sort(sort_val)}站)")
                return sort_val
        except (ValueError, EOFError):
            pass
        print("  无效输入，请重新选择")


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


def _format_sort(sort_val: float) -> str:
    """格式化站点序号：整数去掉小数点"""
    return str(int(sort_val)) if sort_val == int(sort_val) else str(sort_val)


def display_result(bus_data: Dict, station_name: str, direction_label: str):
    """格式化输出到站信息"""
    from datetime import datetime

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
            try:
                time_str = datetime.fromtimestamp(next_time).strftime("%H:%M")
                print(f"下一班发车时间: {time_str}")
            except (ValueError, OSError):
                print(f"下一班发车时间: {next_time}")
    print()


def main():
    """主入口"""
    try:
        print("🚌 德阳公交实时查询")
        print("─" * 30)

        # Step 1: 加载线路列表（本地 CSV）
        all_lines = load_all_lines()
        if not all_lines:
            print("❌ 无法加载线路列表")
            sys.exit(1)

        # Step 2: 智能线路输入
        line_id, matched = smart_line_input(all_lines)
        print(f"\n📋 匹配到线路: {line_id} (共{len(matched)}条匹配)")

        # Step 3: 从本地 CSV 加载线路信息和站点
        info = load_line_info(line_id)
        if not info["up"] and not info["down"]:
            print(f"❌ 未找到 {line_id} 的线路信息")
            sys.exit(1)

        # Step 4: 方向选择
        direction, stations = direction_select(info)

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

        # Step 6: 查询实时数据（调用上游 API）
        print("\n正在查询实时数据...")
        direction_label = f"{line_id} {'上行' if direction == 0 else '下行'}"
        realtime_data = scraper.get_line_realtime(line_id, direction, int(station_sort))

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
