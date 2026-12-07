# -*- coding: utf-8 -*-
"""
测试高德地图 Web 服务：青岛胶东国际机场 → 青岛北站 的打车/公交耗时。

运行：python test_amap.py
会打印：地理编码原始返回 → 驾车原始返回 → 公交原始返回 → 解析出的耗时/距离。
"""
import json
import os
import sys

# 控制台强制 UTF-8，避免中文打印报编码错误
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

AMAP_API_KEY = os.getenv("AMAP_API_KEY", "").strip()

GEO_URL = "https://restapi.amap.com/v3/geocode/geo"
DRIVING_URL = "https://restapi.amap.com/v3/direction/driving"
TRANSIT_URL = "https://restapi.amap.com/v3/direction/transit/integrated"

if not AMAP_API_KEY:
    print("错误：.env 里没有 AMAP_API_KEY，请先填写。")
    sys.exit(1)


def amap_get(url: str, params: dict):
    p = dict(params)
    p["key"] = AMAP_API_KEY
    r = requests.get(url, params=p, timeout=15)
    r.raise_for_status()
    return r.json()


def geocode(address: str, city: str = ""):
    params = {"address": address}
    if city:
        params["city"] = city
    return amap_get(GEO_URL, params)


def first_location(data: dict) -> str | None:
    if not isinstance(data, dict) or data.get("status") != "1":
        return None
    geos = data.get("geocodes") or []
    if not geos:
        return None
    return geos[0].get("location")


def main():
    airport = "青岛胶东国际机场"
    station = "青岛北站"
    city = "青岛"

    print("=" * 70)
    print(f"测试：{airport} → {station}")
    print("=" * 70)

    # 1) 地理编码
    g1 = geocode(airport, city)
    g2 = geocode(station, city)
    print("\n[地理编码] 机场 原始返回：")
    print(json.dumps(g1, ensure_ascii=False, indent=2))
    print("\n[地理编码] 高铁站 原始返回：")
    print(json.dumps(g2, ensure_ascii=False, indent=2))

    loc1 = first_location(g1)
    loc2 = first_location(g2)
    print(f"\n坐标：机场={loc1}  高铁站={loc2}")

    if not loc1 or not loc2:
        print("\n❌ 地理编码失败，无法继续（检查 Key 是否开通了「地理编码」服务）。")
        return

    # 2) 驾车路径规划
    dr = amap_get(DRIVING_URL, {"origin": loc1, "destination": loc2, "extensions": "base"})
    print("\n" + "=" * 70)
    print("[驾车] 原始返回：")
    print("=" * 70)
    print(json.dumps(dr, ensure_ascii=False, indent=2))
    paths = (dr.get("route") or {}).get("paths") or []
    if paths:
        p = paths[0]
        print(f"\n>>> 打车结果：{round(int(p.get('duration', 0)) / 60)} 分钟，"
              f"{round(int(p.get('distance', 0)) / 1000, 1)} 公里")

    # 3) 公交路径规划
    tr = amap_get(TRANSIT_URL, {
        "origin": loc1, "destination": loc2, "city": city, "extensions": "base",
    })
    print("\n" + "=" * 70)
    print("[公交] 原始返回：")
    print("=" * 70)
    print(json.dumps(tr, ensure_ascii=False, indent=2))
    transits = (tr.get("route") or {}).get("transits") or []
    if transits:
        t = transits[0]
        print(f"\n>>> 公交结果：{round(int(t.get('duration', 0)) / 60)} 分钟，"
              f"{round(int(t.get('distance', 0)) / 1000, 1)} 公里")


if __name__ == "__main__":
    main()
