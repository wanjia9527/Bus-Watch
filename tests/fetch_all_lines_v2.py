#!/usr/bin/env python
"""
抓取所有线路的静态信息（包含上下行两个方向）
"""
import requests
import os
import json
import csv
import urllib3
from datetime import datetime
from dotenv import load_dotenv

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
load_dotenv()

base_url = os.getenv('SCRAPER_BASE_URL', 'https://deyang.bus.shanfupai.com:18443')
token = os.getenv('DYANG_BUS_AUTHORIZATION')

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36 MicroMessenger/7.0.20.1781(0x6700143B) NetType/WIFI MiniProgramEnv/Windows WindowsWechat/WMPF WindowsWechat(0x63090a13) UnifiedPCWindowsWechat(0xf254173b) XWEB/19027',
    'Content-Type': 'application/json',
    'cityid': '510600',
    'aid': '510600',
    'authorization': token
}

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


def fetch_line_info(line_id: str, direction: int) -> dict:
    try:
        resp = requests.post(
            f'{base_url}/realtime/api/line/get_line_info',
            headers=HEADERS,
            json={'line_id': line_id, 'direction': direction},
            timeout=10,
            verify=False
        )
        data = resp.json()
        if data.get('code') == 1 and data.get('data'):
            return data['data']
    except Exception as e:
        print(f'  Error: {e}')
    return None


def main():
    print('=' * 70)
    print('抓取所有线路静态信息 (包含上下行)')
    print(f'Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    print('=' * 70)

    all_lines_data = []
    all_stations_data = []
    unique_stations = {}

    for line_id in ALL_LINES:
        print(f'\n{line_id}:')

        for direction in [0, 1]:
            dir_name = '上行' if direction == 0 else '下行'
            print(f'  {dir_name} (direction={direction})...', end=' ')

            info = fetch_line_info(line_id, direction)

            if info:
                stations = info.get('station', [])
                station_count = len(stations)

                # Line summary row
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

                # Station detail rows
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
                    all_stations_data.append(station_row)

                    # Track unique stations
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

                print(f'OK ({station_count} stations)')
            else:
                print('FAILED')

    # Save lines CSV
    os.makedirs('data', exist_ok=True)
    csv_file = 'data/all_lines_v2.csv'
    fieldnames = ['line_id', 'line_name', 'direction', 'direction_name',
                  'begin_station', 'end_station',
                  'up_begin_station', 'up_end_station', 'down_begin_station', 'down_end_station',
                  'up_begin_time', 'up_end_time', 'down_begin_time', 'down_end_time',
                  'loop_line', 'support_realtime', 'station_count',
                  'first_station_id', 'last_station_id']

    with open(csv_file, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in all_lines_data:
            writer.writerow(row)

    print(f'\nSaved {len(all_lines_data)} line records to {csv_file}')

    # Save stations CSV
    stations_csv = 'data/all_stations_v2.csv'
    station_fieldnames = ['line_id', 'line_name', 'direction', 'direction_name',
                          'station_sort', 'station_id', 'station_name', 'longitude', 'latitude']

    with open(stations_csv, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=station_fieldnames)
        writer.writeheader()
        for row in all_stations_data:
            writer.writerow(row)

    print(f'Saved {len(all_stations_data)} station records to {stations_csv}')

    # Save unique stations CSV
    unique_csv = 'data/unique_stations_v2.csv'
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

    print(f'Saved {len(unique_stations)} unique stations to {unique_csv}')

    # Save full JSON
    json_file = 'data/all_lines_full_v2.json'
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump({
            'lines': all_lines_data,
            'stations': all_stations_data,
            'unique_stations': list(unique_stations.values()),
            'meta': {
                'total_lines': len(ALL_LINES),
                'total_line_records': len(all_lines_data),
                'total_station_records': len(all_stations_data),
                'unique_stations': len(unique_stations),
                'fetch_time': datetime.now().isoformat()
            }
        }, f, ensure_ascii=False, indent=2)

    print(f'Saved full data to {json_file}')

    # Print summary
    print('\n' + '=' * 70)
    print('Summary')
    print('=' * 70)
    print(f'Total lines: {len(ALL_LINES)}')
    print(f'Total line records (both directions): {len(all_lines_data)}')
    print(f'Total station records: {len(all_stations_data)}')
    print(f'Unique stations: {len(unique_stations)}')
    print(f'\nLines detail:')
    for row in all_lines_data:
        print(f"  {row['line_name']} ({row['direction_name']}): {row['begin_station']} → {row['end_station']} ({row['station_count']} stations)")


if __name__ == '__main__':
    main()
