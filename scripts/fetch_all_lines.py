#!/usr/bin/env python
"""
抓取所有线路的静态信息（包含上下行两个方向），自动更新 CSV 文件。

用法：python scripts/fetch_all_lines.py
"""
import sys
import os
import csv
import json
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.core.scraper import scraper
from app.core.database import BusDataDB

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

# 已验证的线路列表
ALL_LINES = [
    '1路', '2路', '3路', '4路', '5路', '6路', '7路', '8路', '10路',
    '12路', '13路', '14路', '15路', '16路', '18路', '19路', '20路',
    '21路', '22路', '23路', '24路', '25路', '26路', '27路', '28路',
    '29路', '30路', '31路', '32路', '34路', '35路'
]


def seconds_to_time(seconds: int) -> str:
    if seconds == 0:
        return "00:00"
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    return f"{hours:02d}:{minutes:02d}"


def main():
    print("=" * 70)
    print("抓取所有线路静态信息 (包含上下行)")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    all_lines_data = []
    all_stations_data = {}
    unique_stations = {}

    for line_id in ALL_LINES:
        print(f"\n{line_id}:")

        for direction in [0, 1]:
            dir_name = '上行' if direction == 0 else '下行'
            print(f"  {dir_name}...", end=" ")

            result = scraper.get_line_info(line_id, direction)

            if result:
                info = result.raw_data
                stations = info.get('station', [])
                station_count = len(stations)

                # 线路摘要行
                line_row = {
                    'line_id': line_id,
                    'line_name': info.get('name', ''),
                    'direction': direction,
                    'direction_name': dir_name,
                    'begin_station': stations[0]['name'] if stations else '',
                    'end_station': stations[-1]['name'] if stations else '',
                    'up_begin_station': info.get('up_begin_station', ''),
                    'up_end_station': info.get('up_end_station', ''),
                    'down_begin_station': info.get('down_begin_station', ''),
                    'down_end_station': info.get('down_end_station', ''),
                    'up_begin_time': seconds_to_time(info.get('up_begin_time', 0)),
                    'up_end_time': seconds_to_time(info.get('up_end_time', 0)),
                    'down_begin_time': seconds_to_time(info.get('down_begin_time', 0)),
                    'down_end_time': seconds_to_time(info.get('down_end_time', 0)),
                    'loop_line': info.get('loop_line', 0),
                    'support_realtime': info.get('support_realtime', 0),
                    'station_count': station_count,
                    'first_station_id': stations[0]['id'] if stations else '',
                    'last_station_id': stations[-1]['id'] if stations else '',
                }
                all_lines_data.append(line_row)

                # 站点明细
                key = f"{line_id}_{direction}"
                all_stations_data[key] = []
                for station in stations:
                    station_row = {
                        'line_id': line_id,
                        'line_name': info.get('name', ''),
                        'direction': direction,
                        'direction_name': dir_name,
                        'station_sort': station.get('sort', 0),
                        'station_id': station.get('id', ''),
                        'station_name': station.get('name', ''),
                        'longitude': station.get('lon', 0),
                        'latitude': station.get('lat', 0),
                    }
                    all_stations_data[key].append(station_row)

                    # 唯一站点
                    sid = station.get('id', '')
                    if sid not in unique_stations:
                        unique_stations[sid] = {
                            'station_id': sid,
                            'station_name': station.get('name', ''),
                            'longitude': station.get('lon', 0),
                            'latitude': station.get('lat', 0),
                            'lines': [],
                        }
                    unique_stations[sid]['lines'].append(f"{line_id}({dir_name})")

                print(f"OK ({station_count}站)")
            else:
                print("FAILED")

    # 写入 CSV
    os.makedirs(DATA_DIR, exist_ok=True)

    # 线路 CSV
    lines_csv = os.path.join(DATA_DIR, 'all_lines_v2.csv')
    fieldnames = ['line_id', 'line_name', 'direction', 'direction_name',
                  'begin_station', 'end_station',
                  'up_begin_station', 'up_end_station', 'down_begin_station', 'down_end_station',
                  'up_begin_time', 'up_end_time', 'down_begin_time', 'down_end_time',
                  'loop_line', 'support_realtime', 'station_count',
                  'first_station_id', 'last_station_id']

    with open(lines_csv, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in all_lines_data:
            writer.writerow(row)
    print(f"\n已保存 {len(all_lines_data)} 条线路记录到 {lines_csv}")

    # 站点 CSV
    stations_csv = os.path.join(DATA_DIR, 'all_stations_v2.csv')
    station_fieldnames = ['line_id', 'line_name', 'direction', 'direction_name',
                          'station_sort', 'station_id', 'station_name', 'longitude', 'latitude']

    all_stations_flat = []
    for stations in all_stations_data.values():
        all_stations_flat.extend(stations)

    with open(stations_csv, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=station_fieldnames)
        writer.writeheader()
        for row in all_stations_flat:
            writer.writerow(row)
    print(f"已保存 {len(all_stations_flat)} 条站点记录到 {stations_csv}")

    # 唯一站点 CSV
    unique_csv = os.path.join(DATA_DIR, 'unique_stations_v2.csv')
    unique_fieldnames = ['station_id', 'station_name', 'longitude', 'latitude', 'line_count', 'lines']

    with open(unique_csv, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=unique_fieldnames)
        writer.writeheader()
        for sid, info in sorted(unique_stations.items()):
            writer.writerow({
                'station_id': info['station_id'],
                'station_name': info['station_name'],
                'longitude': info['longitude'],
                'latitude': info['latitude'],
                'line_count': len(info['lines']),
                'lines': ', '.join(info['lines'])
            })
    print(f"已保存 {len(unique_stations)} 个唯一站点到 {unique_csv}")

    # JSON 完整数据
    json_file = os.path.join(DATA_DIR, 'all_lines_full_v2.json')
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump({
            'lines': all_lines_data,
            'stations': all_stations_flat,
            'unique_stations': list(unique_stations.values()),
            'meta': {
                'total_lines': len(ALL_LINES),
                'total_line_records': len(all_lines_data),
                'total_station_records': len(all_stations_flat),
                'unique_stations': len(unique_stations),
                'fetch_time': datetime.now().isoformat()
            }
        }, f, ensure_ascii=False, indent=2)
    print(f"已保存完整数据到 {json_file}")

    # 写入 SQLite 数据库
    db_path = os.path.join(DATA_DIR, "bus_data.db")
    db = BusDataDB(db_path)
    db.import_from_csv(lines_csv, stations_csv)
    db.close()
    print(f"\n已同步到数据库: {db_path}")

    # 汇总
    print("\n" + "=" * 70)
    print("汇总")
    print("=" * 70)
    print(f"总线路数: {len(ALL_LINES)}")
    print(f"总记录数 (上下行): {len(all_lines_data)}")
    print(f"总站点记录: {len(all_stations_flat)}")
    print(f"唯一站点: {len(unique_stations)}")


if __name__ == '__main__':
    main()
