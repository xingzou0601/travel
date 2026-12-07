# -*- coding: utf-8 -*-
"""
测试飞常准 Tripmatch MCP：列出所有工具名称与入参。

运行：python test_mcp.py
作用：把 tools/list 的完整返回打印出来，方便确认真实的工具名和字段。
"""
import json
import os
import sys

# 控制台强制 UTF-8，避免 Windows 下打印中文/emoji 报编码错误
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

API_KEY = os.getenv("VARIFLIGHT_API_KEY", "").strip()
URL = os.getenv(
    "VARIFLIGHT_MCP_URL", "https://ai.variflight.com/servers/tripmatch/mcp"
).strip()

if not API_KEY:
    print("错误：.env 里没有 VARIFLIGHT_API_KEY，请先填写。")
    sys.exit(1)

HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream",
    "X-API-Key": API_KEY,
}


def parse_response(resp: requests.Response):
    """MCP 可能返回 JSON 或 SSE，这里统一解析。"""
    ctype = resp.headers.get("Content-Type", "")
    if "text/event-stream" in ctype:
        for line in resp.text.splitlines():
            line = line.strip()
            if line.startswith("data:"):
                payload = line[len("data:"):].strip()
                if payload and payload != "[DONE]":
                    return json.loads(payload)
        return None
    return resp.json()


def rpc(method: str, params: dict | None = None, rid: int = 1):
    r = requests.post(
        URL,
        json={"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}},
        headers=HEADERS,
        timeout=60,
    )
    r.raise_for_status()
    return parse_response(r)


def main():
    print("=" * 70)
    print(f"连接：{URL}")
    print(f"API Key：{API_KEY[:8]}...（已读取）")
    print("=" * 70)

    # 1) 握手（失败不阻断，直接尝试 tools/list）
    try:
        init = rpc(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "test-mcp", "version": "1.0"},
            },
            rid=0,
        )
        print("\n[initialize] 响应：")
        print(json.dumps(init, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"\n[initialize] 失败（继续尝试 tools/list）：{e}")

    # 2) tools/list
    resp = rpc("tools/list", {}, rid=1)

    print("\n" + "=" * 70)
    print("[tools/list] 完整原始响应：")
    print("=" * 70)
    print(json.dumps(resp, ensure_ascii=False, indent=2))

    tools = []
    if isinstance(resp, dict):
        tools = (resp.get("result") or {}).get("tools") or []

    print("\n" + "=" * 70)
    print(f"共发现 {len(tools)} 个工具")
    print("=" * 70)
    for i, t in enumerate(tools, 1):
        print(f"\n----- 工具 {i} -----")
        print("name:", t.get("name"))
        print("description:", t.get("description"))
        print("inputSchema:")
        print(json.dumps(t.get("inputSchema") or {}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
