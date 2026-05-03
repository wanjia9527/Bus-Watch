"""
从 SunnyNet 抓包结果中自动提取微信小程序 JWT token 并更新 .env 文件。

使用方法：
    1. 运行: python scripts/refresh_token.py
    2. 按提示打开微信小程序
    3. 脚本自动完成：启动SunnyNet → 开启代理 → 等待抓包 → 提取token
"""

import ctypes
import json
import os
import subprocess
import sys
import time
import urllib.request

MCP_URL = "http://localhost:29999/mcp"
ENV_PATH = os.path.join(os.path.dirname(__file__), "..", ".env")
SUNNYNET_PATH = r"E:\Compressed\SunnyNet-Windows-x64\SunnyNet.exe"
MCP_SERVER_PATH = r"E:\Compressed\SunnyNet-Windows-x64\sunnynet-mcp.exe"


def mcp_call(tool_name: str, arguments: dict, timeout: int = 10) -> dict:
    payload = json.dumps({
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
        "id": 1,
    }).encode()
    req = urllib.request.Request(
        MCP_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            result = json.loads(resp.read())
        return json.loads(result["result"]["content"][0]["text"])
    except (urllib.error.URLError, ConnectionError, OSError):
        raise ConnectionError("MCP 服务器连接失败")


def is_mcp_running() -> bool:
    try:
        payload = json.dumps({
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {"name": "proxy_get_status", "arguments": {}},
            "id": 1,
        }).encode()
        req = urllib.request.Request(
            MCP_URL,
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(req, timeout=3)
        return True
    except Exception:
        return False


def start_sunnynet():
    """启动 SunnyNet GUI 和 MCP 服务"""
    print("正在启动 SunnyNet (需要管理员权限)...")
    ctypes.windll.shell32.ShellExecuteW(
        None, "runas", SUNNYNET_PATH, None,
        os.path.dirname(SUNNYNET_PATH), 1
    )
    time.sleep(3)

    print("正在启动 MCP 服务...")
    subprocess.Popen(
        [MCP_SERVER_PATH, "-port", "29999"],
        cwd=os.path.dirname(MCP_SERVER_PATH),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )

    for i in range(15):
        if is_mcp_running():
            print("SunnyNet 已就绪")
            return True
        time.sleep(1)

    print("SunnyNet 启动超时，请手动启动")
    return False


def setup_proxy() -> int:
    """开启代理和捕获，返回清空前的请求计数"""
    print("正在设置系统代理...")
    mcp_call("proxy_set_ie", {})

    stats = mcp_call("request_stats", {})
    old_count = stats.get("total", 0)

    print("正在清空旧请求...")
    mcp_call("request_clear", {})

    print("正在启动捕获...")
    mcp_call("proxy_resume_capture", {})

    return old_count


def find_jwt_request(after_id: int = 0, timeout: int = 120) -> dict | None:
    """在清空后新捕获的请求中查找 JWT"""
    print(f"等待微信小程序请求 (最长 {timeout} 秒)...")
    print("请现在打开微信小程序")

    start_time = time.time()
    while time.time() - start_time < timeout:
        result = mcp_call("request_search", {"url": "wxAppUserJwt", "method": "POST", "limit": 5})
        requests = result.get("requests") or []
        if requests:
            latest = requests[-1]
            if latest.get("theology", 0) > after_id:
                detail = mcp_call("request_get", {"theology": latest["theology"]})
                body = detail.get("response", {}).get("body", "")
                if body:
                    return detail

        result = mcp_call("request_search", {"url": "deyang.bus.shanfupai.com", "limit": 20})
        requests = result.get("requests") or []
        for req in requests:
            if req.get("theology", 0) <= after_id:
                continue
            detail = mcp_call("request_get", {"theology": req["theology"]})
            auth = detail.get("request", {}).get("headers", {}).get("Authorization", [])
            if auth and auth[0].startswith("Bearer "):
                return detail

        time.sleep(2)

    return None


def extract_jwt(detail: dict) -> str | None:
    """从请求详情中提取 JWT token"""
    body = detail.get("response", {}).get("body", "")
    if body:
        try:
            data = json.loads(body)
            jwt = data.get("jwt")
            if jwt:
                return jwt
        except json.JSONDecodeError:
            pass

    auth = detail.get("request", {}).get("headers", {}).get("Authorization", [])
    if auth and auth[0].startswith("Bearer "):
        return auth[0][7:]

    return None


def update_env(new_token: str):
    with open(ENV_PATH, "r", encoding="utf-8") as f:
        lines = f.readlines()

    updated = False
    for i, line in enumerate(lines):
        if line.startswith("DYANG_BUS_AUTHORIZATION="):
            lines[i] = f"DYANG_BUS_AUTHORIZATION=Bearer {new_token}\n"
            updated = True
            break

    if not updated:
        lines.append(f"\nDYANG_BUS_AUTHORIZATION=Bearer {new_token}\n")

    with open(ENV_PATH, "w", encoding="utf-8") as f:
        f.writelines(lines)


def ensure_mcp_running():
    """确保 MCP 服务器正在运行"""
    for attempt in range(3):
        if is_mcp_running():
            return True
        print(f"MCP 未运行，尝试启动 (第 {attempt + 1} 次)...")
        if start_sunnynet():
            return True
    return False


def main():
    if not ensure_mcp_running():
        print("无法启动 SunnyNet MCP 服务器")
        sys.exit(1)

    print("SunnyNet 已就绪")

    old_count = setup_proxy()

    detail = find_jwt_request(after_id=old_count)
    if not detail:
        print("未捕获到有效请求，请确认已打开微信小程序")
        sys.exit(1)

    jwt = extract_jwt(detail)
    if not jwt:
        print("无法提取 token")
        sys.exit(1)

    update_env(jwt)
    print(f"Token 已更新!")
    print(f"  前 20 字符: {jwt[:20]}...")


if __name__ == "__main__":
    main()
