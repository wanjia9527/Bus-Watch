#!/usr/bin/env python
"""
白天API测试脚本 - 验证所有接口在公交运营时间内正常工作
Usage: python scripts/test_daytime_api.py
"""
import requests
import os
import json
import sys
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv('SCRAPER_BASE_URL', 'https://deyang.bus.shanfupai.com:18443')
TOKEN = os.getenv('DYANG_BUS_AUTHORIZATION')

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36 MicroMessenger/7.0.20.1781(0x6700143B) NetType/WIFI MiniProgramEnv/Windows WindowsWechat/WMPF WindowsWechat(0x63090a13) UnifiedPCWindowsWechat(0xf254173b) XWEB/19027',
    'Content-Type': 'application/json',
    'cityid': '510600',
    'aid': '510600',
    'authorization': TOKEN
}

# 已验证可用的线路列表
VALID_LINES = [
    '1路', '2路', '3路', '5路', '6路', '7路', '8路',
    '10路', '12路', '15路', '20路', '21路', '23路', '26路', '28路'
]


def test_line_info(line_id: str) -> bool:
    """测试获取线路信息"""
    try:
        resp = requests.post(
            f'{BASE_URL}/realtime/api/line/get_line_info',
            headers=HEADERS,
            json={'line_id': line_id, 'direction': 0},
            timeout=10
        )
        data = resp.json()
        if data.get('code') == 1 and data.get('data'):
            info = data['data']
            print(f'  [OK] {line_id}: {info.get("name")} ({len(info.get("station", []))} stations)')
            return True
        else:
            print(f'  [FAIL] {line_id}: {data.get("msg", "unknown error")}')
            return False
    except Exception as e:
        print(f'  [ERROR] {line_id}: {e}')
        return False


def test_line_realtime(line_id: str) -> dict:
    """测试获取线路实时信息"""
    try:
        resp = requests.post(
            f'{BASE_URL}/realtime/api/line/get_line_realtime',
            headers=HEADERS,
            json={'line_id': line_id, 'direction': 0, 'select_station_sort': 0, 'select_bus': None},
            timeout=10
        )
        data = resp.json()
        if data.get('code') == 1:
            rt_data = data.get('data', {})
            buses = rt_data.get('bus_position', [])
            print(f'  [OK] {line_id}: {len(buses)} buses running')
            return rt_data
        else:
            print(f'  [FAIL] {line_id}: {data.get("msg", "unknown error")}')
            return {}
    except Exception as e:
        print(f'  [ERROR] {line_id}: {e}')
        return {}


def test_line_route(line_id: str) -> list:
    """测试获取线路路线"""
    try:
        resp = requests.get(
            f'{BASE_URL}/realtime/api/line/get_line_route',
            headers=HEADERS,
            params={'line_id': line_id, 'direction': 0},
            timeout=10
        )
        data = resp.json()
        if data.get('code') == 1:
            route = data.get('data', [])
            print(f'  [OK] {line_id}: {len(route)} route points')
            return route
        else:
            print(f'  [FAIL] {line_id}: {data.get("msg", "unknown error")}')
            return []
    except Exception as e:
        print(f'  [ERROR] {line_id}: {e}')
        return []


def test_batch_query(line_ids: list) -> dict:
    """测试批量查询"""
    line_info = [
        {'line_id': lid, 'select_station_sort': 0, 'direction': 0}
        for lid in line_ids
    ]
    try:
        resp = requests.post(
            f'{BASE_URL}/realtime/api/line/get_station_line_realtime',
            headers=HEADERS,
            json={'line_info': line_info},
            timeout=10
        )
        data = resp.json()
        if data.get('code') == 1:
            result = data.get('data', {})
            info_count = len(result.get('station_line_real_time_info', []))
            print(f'  [OK] Batch query for {len(line_ids)} lines: {info_count} results')
            return result
        else:
            print(f'  [FAIL] Batch query: {data.get("msg", "unknown error")}')
            return {}
    except Exception as e:
        print(f'  [ERROR] Batch query: {e}')
        return {}


def main():
    print('='*70)
    print('德阳公交API白天测试')
    print(f'Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    print(f'Base URL: {BASE_URL}')
    print('='*70)

    # Check token
    if not TOKEN:
        print('[ERROR] DYANG_BUS_AUTHORIZATION not found in .env')
        sys.exit(1)

    print(f'\n1. Testing line info for {len(VALID_LINES)} lines...')
    print('-'*70)
    success_count = 0
    for line_id in VALID_LINES:
        if test_line_info(line_id):
            success_count += 1
    print(f'\nResult: {success_count}/{len(VALID_LINES)} lines available')

    print(f'\n2. Testing realtime data for first 5 lines...')
    print('-'*70)
    for line_id in VALID_LINES[:5]:
        test_line_realtime(line_id)

    print(f'\n3. Testing route for 1路...')
    print('-'*70)
    test_line_route('1路')

    print(f'\n4. Testing batch query for 3 lines...')
    print('-'*70)
    test_batch_query(['1路', '2路', '3路'])

    print('\n' + '='*70)
    print('Test completed!')
    print('='*70)


if __name__ == '__main__':
    main()
