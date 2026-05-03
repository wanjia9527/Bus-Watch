#!/usr/bin/env python
"""
通过MCP服务器捕获和分析微信小程序API流量
"""
import json
import time
import urllib.request
from datetime import datetime

MCP_URL = "http://localhost:29999/mcp"


def mcp_call(tool_name: str, arguments: dict = None, timeout: int = 30) -> dict:
    """调用MCP工具"""
    payload = json.dumps({
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments or {}},
        "id": 1,
    }).encode()
    req = urllib.request.Request(
        MCP_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        result = json.loads(resp.read())
    return json.loads(result["result"]["content"][0]["text"])


def check_mcp_connection() -> bool:
    """检查MCP服务器连接"""
    try:
        status = mcp_call("proxy_get_status")
        print(f"MCP服务器连接成功")
        print(f"代理状态: {json.dumps(status, indent=2, ensure_ascii=False)}")
        return True
    except Exception as e:
        print(f"MCP服务器连接失败: {e}")
        return False


def setup_capture():
    """设置捕获环境"""
    print("\n=== 设置捕获环境 ===")

    # 设置系统代理
    print("设置系统代理...")
    mcp_call("proxy_set_ie", {})
    print("系统代理已设置")

    # 获取当前统计
    stats = mcp_call("request_stats")
    old_count = stats.get("total", 0)
    print(f"当前请求数: {old_count}")

    # 清空旧请求
    print("清空旧请求...")
    mcp_call("request_clear")
    print("旧请求已清空")

    # 开始捕获
    print("开始捕获...")
    mcp_call("proxy_resume_capture")
    print("捕获已启动")

    return old_count


def capture_traffic(duration: int = 60):
    """捕获指定时间内的流量"""
    print(f"\n=== 开始捕获流量 ({duration}秒) ===")
    print("请现在操作微信小程序...")

    start_time = time.time()
    captured_requests = []

    while time.time() - start_time < duration:
        # 搜索德阳公交相关请求
        try:
            result = mcp_call("request_search", {
                "url": "deyang.bus.shanfupai.com",
                "limit": 50
            })
            requests_list = result.get("requests", [])

            for req in requests_list:
                theology = req.get("theology", 0)
                if theology not in [r.get("theology") for r in captured_requests]:
                    captured_requests.append(req)

            # 搜索JWT相关请求
            jwt_result = mcp_call("request_search", {
                "url": "wxAppUserJwt",
                "limit": 10
            })
            jwt_requests = jwt_result.get("requests", [])
            for req in jwt_requests:
                theology = req.get("theology", 0)
                if theology not in [r.get("theology") for r in captured_requests]:
                    captured_requests.append(req)

        except Exception as e:
            print(f"搜索请求时出错: {e}")

        time.sleep(2)
        elapsed = int(time.time() - start_time)
        if elapsed % 10 == 0:
            print(f"  已捕获 {len(captured_requests)} 个请求 ({elapsed}秒)")

    return captured_requests


def analyze_request(theology: int) -> dict:
    """分析单个请求的详细信息"""
    try:
        detail = mcp_call("request_get", {"theology": theology})

        analysis = {
            "id": theology,
            "url": detail.get("request", {}).get("url", ""),
            "method": detail.get("request", {}).get("method", ""),
            "headers": {},
            "request_body": None,
            "response_status": detail.get("response", {}).get("statusCode", 0),
            "response_body": None,
            "api_type": "unknown",
            "line_id": None,
            "parameters": {}
        }

        # 分析请求头
        req_headers = detail.get("request", {}).get("headers", {})
        for key, value in req_headers.items():
            if isinstance(value, list):
                analysis["headers"][key] = value[0] if value else ""
            else:
                analysis["headers"][key] = value

        # 分析请求体
        req_body = detail.get("request", {}).get("body", "")
        if req_body:
            try:
                body_data = json.loads(req_body)
                analysis["request_body"] = body_data
                analysis["parameters"] = body_data
            except json.JSONDecodeError:
                analysis["request_body"] = req_body

        # 分析响应体
        resp_body = detail.get("response", {}).get("body", "")
        if resp_body:
            try:
                analysis["response_body"] = json.loads(resp_body)
            except json.JSONDecodeError:
                analysis["response_body"] = resp_body

        # 识别API类型
        url = analysis["url"]
        if "get_line_info" in url:
            analysis["api_type"] = "get_line_info"
            analysis["line_id"] = analysis["parameters"].get("line_id")
        elif "get_line_realtime" in url:
            analysis["api_type"] = "get_line_realtime"
            analysis["line_id"] = analysis["parameters"].get("line_id")
        elif "get_station_line_realtime" in url:
            analysis["api_type"] = "get_station_line_realtime"
        elif "get_line_route" in url:
            analysis["api_type"] = "get_line_route"
            analysis["line_id"] = analysis["parameters"].get("line_id")
        elif "wxAppUserJwt" in url:
            analysis["api_type"] = "jwt_token"
        elif "get_station_by_location" in url:
            analysis["api_type"] = "get_station_by_location"

        return analysis

    except Exception as e:
        return {"id": theology, "error": str(e)}


def generate_report(analyses: list):
    """生成分析报告"""
    print("\n" + "=" * 80)
    print("API流量分析报告")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)

    # 按API类型分组
    api_groups = {}
    for analysis in analyses:
        api_type = analysis.get("api_type", "unknown")
        if api_type not in api_groups:
            api_groups[api_type] = []
        api_groups[api_type].append(analysis)

    # 生成各API类型的报告
    for api_type, requests in api_groups.items():
        print(f"\n{'=' * 60}")
        print(f"API类型: {api_type} ({len(requests)} 个请求)")
        print("=" * 60)

        if api_type == "jwt_token":
            for req in requests[:3]:  # 只显示前3个
                print(f"\n请求 #{req['id']}:")
                print(f"  URL: {req['url']}")
                print(f"  状态: {req['response_status']}")
                if req.get("response_body"):
                    body = req["response_body"]
                    if isinstance(body, dict):
                        print(f"  JWT: {body.get('jwt', 'N/A')[:50]}...")

        elif api_type in ["get_line_info", "get_line_realtime", "get_line_route"]:
            for req in requests[:5]:  # 只显示前5个
                print(f"\n请求 #{req['id']}:")
                print(f"  URL: {req['url']}")
                print(f"  Line ID: {req.get('line_id')}")
                print(f"  参数: {json.dumps(req.get('parameters', {}), ensure_ascii=False)}")
                print(f"  状态: {req['response_status']}")
                if req.get("response_body"):
                    resp = req["response_body"]
                    if isinstance(resp, dict):
                        print(f"  响应码: {resp.get('code')}")
                        if resp.get("data"):
                            data = resp["data"]
                            if api_type == "get_line_info":
                                print(f"  线路名: {data.get('name')}")
                                print(f"  站点数: {len(data.get('station', []))}")
                            elif api_type == "get_line_realtime":
                                buses = data.get("bus_position", [])
                                print(f"  公交车数: {len(buses)}")
                            elif api_type == "get_line_route":
                                print(f"  路线点数: {len(data) if isinstance(data, list) else 'N/A'}")

        elif api_type == "get_station_line_realtime":
            for req in requests[:3]:
                print(f"\n请求 #{req['id']}:")
                print(f"  URL: {req['url']}")
                print(f"  参数: {json.dumps(req.get('parameters', {}), ensure_ascii=False)}")
                print(f"  状态: {req['response_status']}")
                if req.get("response_body"):
                    resp = req["response_body"]
                    if isinstance(resp, dict):
                        print(f"  响应码: {resp.get('code')}")
                        data = resp.get("data", {})
                        info = data.get("station_line_real_time_info", [])
                        print(f"  结果数: {len(info)}")

        else:
            for req in requests[:3]:
                print(f"\n请求 #{req['id']}:")
                print(f"  URL: {req['url']}")
                print(f"  方法: {req['method']}")
                print(f"  状态: {req['response_status']}")

    # 生成总结
    print("\n" + "=" * 80)
    print("总结")
    print("=" * 80)
    print(f"总请求数: {len(analyses)}")
    print(f"API类型分布:")
    for api_type, requests in api_groups.items():
        print(f"  {api_type}: {len(requests)} 个请求")

    # 提取关键发现
    print("\n关键发现:")
    line_ids = set()
    for req in analyses:
        if req.get("line_id"):
            line_ids.add(req["line_id"])
    if line_ids:
        print(f"  发现的Line ID: {', '.join(sorted(line_ids))}")


def main(duration: int = 60):
    print("=" * 80)
    print("微信小程序API流量捕获工具")
    print("=" * 80)

    # 检查MCP连接
    if not check_mcp_connection():
        print("请先启动SunnyNet MCP服务器")
        return

    # 设置捕获
    old_count = setup_capture()

    # 捕获流量
    print(f"\n捕获时间: {duration}秒")
    captured = capture_traffic(duration)

    print(f"\n捕获到 {len(captured)} 个请求")

    # 分析请求
    print("\n=== 分析请求 ===")
    analyses = []
    for req in captured:
        theology = req.get("theology", 0)
        print(f"分析请求 #{theology}...")
        analysis = analyze_request(theology)
        analyses.append(analysis)

    # 生成报告
    generate_report(analyses)

    # 保存详细结果
    output_file = f"api_capture_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(analyses, f, ensure_ascii=False, indent=2)
    print(f"\n详细结果已保存到: {output_file}")


if __name__ == "__main__":
    import sys
    duration = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    main(duration)
