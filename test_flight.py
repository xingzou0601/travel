# -*- coding: utf-8 -*-
"""
实测飞常准 searchFlightsByDepArr：北京(BJS) → 青岛(TAO) 明天航班。

运行：python test_flight.py
会打印：工具完整 schema → 构造的参数 → tools/call 的完整返回与报错。
"""
import json
import os
import sys
from datetime import date, timedelta

# 控制台强制 UTF-8，避免中文/emoji 打印报编码错误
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
    travel_date = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")
    print("=" * 70)
    print(f"连接：{URL}")
    print(f"实测：北京(BJS) → 青岛(TAO)，日期 {travel_date}")
    print("=" * 70)

    # 1) 握手
    try:
        init = rpc(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "test-flight", "version": "1.0"},
            },
            rid=0,
        )
        print("\n[initialize] 响应：")
        print(json.dumps(init, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"\n[initialize] 失败（继续）：{e}")

    # 2) tools/list
    resp = rpc("tools/list", {}, rid=1)
    tools = []
    if isinstance(resp, dict):
        tools = (resp.get("result") or {}).get("tools") or []
    print("\n所有工具名：", [t.get("name") for t in tools])

    # 3) 找到 searchFlightsByDepArr
    tool = next((t for t in tools if t.get("name") == "searchFlightsByDepArr"), None)
    if not tool:
        print("\n❌ 未找到 searchFlightsByDepArr 工具！")
        return

    schema = tool.get("inputSchema") or {}
    print("\n" + "=" * 70)
    print("searchFlightsByDepArr 的完整 inputSchema：")
    print("=" * 70)
    print(json.dumps(schema, ensure_ascii=False, indent=2))

    # 4) 构造参数：只传 date / depcity / arrcity 三个字段
    args = {
        "date": travel_date,
        "depcity": "BJS",
        "arrcity": "TAO",
    }

    print("\n" + "=" * 70)
    print("构造的 arguments：")
    print("=" * 70)
    print(json.dumps(args, ensure_ascii=False, indent=2))

    # 5) tools/call
    resp2 = rpc("tools/call", {"name": "searchFlightsByDepArr", "arguments": args}, rid=2)

    print("\n" + "=" * 70)
    print("[tools/call] 完整原始响应：")
    print("=" * 70)
    print(json.dumps(resp2, ensure_ascii=False, indent=2))

    # 6) 若结果藏在 content[].text 里，试着把里面的 JSON 展开打印
    result = resp2.get("result") if isinstance(resp2, dict) else None
    if isinstance(result, dict) and isinstance(result.get("content"), list):
        print("\n" + "=" * 70)
        print("结果文本（content[].text）展开：")
        print("=" * 70)
        for c in result["content"]:
            if isinstance(c, dict) and c.get("type") == "text":
                text = c.get("text", "")
                try:
                    pretty = json.dumps(json.loads(text), ensure_ascii=False, indent=2)
                except Exception:
                    pretty = text
                print(pretty)


if __name__ == "__main__":
    main()
