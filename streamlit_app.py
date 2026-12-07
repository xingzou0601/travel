# -*- coding: utf-8 -*-
"""
智能出行规划系统（Streamlit + DeepSeek + 飞常准 Tripmatch MCP 实时航班）

- 前端：Streamlit
- 数据：飞常准 Variflight Tripmatch MCP（工具：searchFlightsByDepArr）
- 生成：DeepSeek 大模型，基于真实航班数据产出空铁联运方案
- 高铁：飞常准无火车工具，由大模型基于常识衔接估算

运行：streamlit run streamlit_app.py
"""
import json
import os
from datetime import date, time, timedelta

import requests
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

# 加载同目录下的 .env（无论从哪个目录启动都能找到）
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

# ------------------------------------------------------------------ 配置
API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com").strip()
MODEL = os.getenv("OPENAI_MODEL", "deepseek-chat").strip()

VARIFLIGHT_API_KEY = os.getenv("VARIFLIGHT_API_KEY", "").strip()
VARIFLIGHT_MCP_URL = os.getenv(
    "VARIFLIGHT_MCP_URL", "https://ai.variflight.com/servers/tripmatch/mcp"
).strip()

AMAP_API_KEY = os.getenv("AMAP_API_KEY", "").strip()

# 航班工具名（飞常准真实工具名，注意大小写）
FLIGHT_TOOL = "searchFlightsByDepArr"

# ------------------------------------------------------------------ 城市名 → IATA 三字码
CITY_IATA = {
    "北京": "BJS", "上海": "SHA", "广州": "CAN", "深圳": "SZX",
    "成都": "CTU", "重庆": "CKG", "杭州": "HGH", "南京": "NKG",
    "武汉": "WUH", "西安": "SIA", "天津": "TSN", "青岛": "TAO",
    "大连": "DLC", "厦门": "XMN", "昆明": "KMG", "长沙": "CSX",
    "郑州": "CGO", "沈阳": "SHE", "哈尔滨": "HRB", "长春": "CGQ",
    "济南": "TNA", "福州": "FOC", "海口": "HAK", "三亚": "SYX",
    "乌鲁木齐": "URC", "兰州": "LHW", "贵阳": "KWE", "南宁": "NNG",
    "南昌": "KHN", "太原": "TYN", "石家庄": "SJW", "呼和浩特": "HET",
    "银川": "INC", "西宁": "XNN", "拉萨": "LXA", "桂林": "KWL",
    "温州": "WNZ", "宁波": "NGB", "无锡": "WUX", "珠海": "ZUH",
    "汕头": "SWA", "徐州": "XUZ", "烟台": "YNT", "威海": "WEH",
    "常州": "CZX", "南通": "NTG", "合肥": "HFE", "洛阳": "LYA",
    "包头": "BAV", "丽江": "LJG", "西双版纳": "JHG", "张家界": "DYG",
    "宜昌": "YIH", "襄阳": "XFN", "绵阳": "MIG", "遵义": "ZYI",
    "喀什": "KHG", "承德": "CDE", "秦皇岛": "BPE", "邯郸": "HDG",
    "大同": "DAT", "运城": "YCU", "赤峰": "CIF", "通辽": "TGO",
    "海拉尔": "HLD", "满洲里": "NZH", "延吉": "YNJ", "丹东": "DDG",
    "张家口": "ZQZ", "延安": "ENY", "榆林": "UYN", "汉中": "HZG",
    "敦煌": "DNH", "嘉峪关": "JGN", "格尔木": "GOQ",
}

# 特殊别名 / 就近映射（找不到机场的小城市就近到附近机场）
CITY_ALIAS = {
    "平泉": "CDE",  # 平泉无机场，就近承德
}

# 城市 → (主要机场名, 主要高铁站名)，用于高德「机场↔高铁站」换乘时间推演
CITY_HUBS = {
    "北京": ("北京首都国际机场", "北京南站"),
    "上海": ("上海虹桥国际机场", "上海虹桥站"),
    "广州": ("广州白云国际机场", "广州南站"),
    "深圳": ("深圳宝安国际机场", "深圳北站"),
    "成都": ("成都天府国际机场", "成都东站"),
    "重庆": ("重庆江北国际机场", "重庆北站"),
    "杭州": ("杭州萧山国际机场", "杭州东站"),
    "南京": ("南京禄口国际机场", "南京南站"),
    "武汉": ("武汉天河国际机场", "武汉站"),
    "西安": ("西安咸阳国际机场", "西安北站"),
    "青岛": ("青岛胶东国际机场", "青岛北站"),
    "天津": ("天津滨海国际机场", "天津站"),
    "长沙": ("长沙黄花国际机场", "长沙南站"),
    "郑州": ("郑州新郑国际机场", "郑州东站"),
    "昆明": ("昆明长水国际机场", "昆明南站"),
    "厦门": ("厦门高崎国际机场", "厦门北站"),
    "大连": ("大连周水子国际机场", "大连北站"),
    "沈阳": ("沈阳桃仙国际机场", "沈阳站"),
    "哈尔滨": ("哈尔滨太平国际机场", "哈尔滨站"),
    "济南": ("济南遥墙国际机场", "济南西站"),
    "福州": ("福州长乐国际机场", "福州站"),
    "海口": ("海口美兰国际机场", "海口东站"),
    "三亚": ("三亚凤凰国际机场", "三亚站"),
    "贵阳": ("贵阳龙洞堡国际机场", "贵阳北站"),
    "南宁": ("南宁吴圩国际机场", "南宁东站"),
    "南昌": ("南昌昌北国际机场", "南昌西站"),
    "太原": ("太原武宿国际机场", "太原南站"),
    "石家庄": ("石家庄正定国际机场", "石家庄站"),
    "合肥": ("合肥新桥国际机场", "合肥南站"),
    "兰州": ("兰州中川国际机场", "兰州西站"),
    "乌鲁木齐": ("乌鲁木齐地窝堡国际机场", "乌鲁木齐站"),
    "长春": ("长春龙嘉国际机场", "长春站"),
    "承德": ("承德普宁机场", "承德南站"),
}


def _to_iata(city: str) -> str:
    """中文城市名 → IATA 三字码；找不到时返回原中文（碰运气）。"""
    name = (city or "").strip()
    for suffix in ("市", "省", "县", "区", "自治州", "地区", "盟", "旗"):
        if name.endswith(suffix) and len(name) > len(suffix):
            name = name[: -len(suffix)]
    if name in CITY_ALIAS:
        return CITY_ALIAS[name]
    if name in CITY_IATA:
        return CITY_IATA[name]
    # 子串匹配（例如“上海虹桥” → SHA）
    for key, code in CITY_IATA.items():
        if key in name or name in key:
            return code
    return city.strip()


def _normalize_city(city: str) -> str:
    name = (city or "").strip()
    for suffix in ("市", "省", "县", "区", "自治州", "地区", "盟", "旗"):
        if name.endswith(suffix) and len(name) > len(suffix):
            name = name[: -len(suffix)]
    return name


# ------------------------------------------------------------------ 高德地图 Web 服务（换乘时间推演）
AMAP_GEO_URL = "https://restapi.amap.com/v3/geocode/geo"
AMAP_DRIVING_URL = "https://restapi.amap.com/v3/direction/driving"
AMAP_TRANSIT_URL = "https://restapi.amap.com/v3/direction/transit/integrated"


def _amap_get(url: str, params: dict):
    p = dict(params)
    p["key"] = AMAP_API_KEY
    r = requests.get(url, params=p, timeout=10)
    r.raise_for_status()
    return r.json()


def _geocode(address: str, city: str = "") -> str | None:
    """地点名 → 'lng,lat'；失败返回 None。"""
    params = {"address": address}
    if city:
        params["city"] = city
    try:
        data = _amap_get(AMAP_GEO_URL, params)
        geos = (data or {}).get("geocodes") or []
        if data.get("status") == "1" and geos:
            return geos[0].get("location")
    except Exception:
        pass
    return None


def _fallback_transit(origin: str, destination: str, mode: str) -> dict:
    """高德失败时的兜底估算（明确标注 source=fallback_estimate）。"""
    minutes = 45 if mode in ("driving", "打车", "驾车", "taxi") else 60
    return {
        "origin": origin,
        "destination": destination,
        "mode": mode,
        "duration_min": minutes,
        "distance_km": None,
        "source": "fallback_estimate",
    }


def get_transit_time(origin: str, destination: str, mode: str = "driving", city: str = "") -> dict:
    """调用高德路径规划，返回 {duration_min, distance_km, mode, source}。

    mode：'driving'/'打车'（驾车）或其它（公交）。任何失败都返回兜底估算，绝不抛异常。
    """
    if not AMAP_API_KEY:
        return _fallback_transit(origin, destination, mode)

    is_driving = mode in ("driving", "驾车", "打车", "taxi")
    try:
        o = _geocode(origin, city)
        d = _geocode(destination, city)
        if not o or not d:
            return _fallback_transit(origin, destination, mode)

        if is_driving:
            data = _amap_get(AMAP_DRIVING_URL, {
                "origin": o, "destination": d, "extensions": "base",
            })
            paths = (data or {}).get("route", {}).get("paths") or []
            if not paths:
                return _fallback_transit(origin, destination, mode)
            p = paths[0]
            return {
                "origin": origin, "destination": destination, "mode": "driving",
                "duration_min": round(int(p.get("duration", 0)) / 60),
                "distance_km": round(int(p.get("distance", 0)) / 1000, 1),
                "source": "amap",
            }
        else:
            data = _amap_get(AMAP_TRANSIT_URL, {
                "origin": o, "destination": d, "city": city, "extensions": "base",
            })
            transits = (data or {}).get("route", {}).get("transits") or []
            if not transits:
                return _fallback_transit(origin, destination, mode)
            t = transits[0]
            return {
                "origin": origin, "destination": destination, "mode": "transit",
                "duration_min": round(int(t.get("duration", 0)) / 60),
                "distance_km": round(int(t.get("distance", 0)) / 1000, 1),
                "source": "amap",
            }
    except Exception:
        return _fallback_transit(origin, destination, mode)


def get_transfer_times(destination_city: str) -> dict | None:
    """计算目的地城市「机场 → 高铁站」的打车 + 公共交通耗时（高德）。"""
    hub = CITY_HUBS.get(_normalize_city(destination_city))
    if not hub:
        return None
    airport, station = hub
    city = _normalize_city(destination_city)
    driving = get_transit_time(airport, station, "driving", city=city)
    transit = get_transit_time(airport, station, "transit", city=city)
    return {"airport": airport, "station": station, "driving": driving, "transit": transit}


# ------------------------------------------------------------------ 飞常准 MCP 客户端
_MCP_HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream",
    "X-API-Key": VARIFLIGHT_API_KEY,
}


def _parse_mcp_response(resp: requests.Response):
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


def _mcp_request(method: str, params: dict | None = None, rid: int = 1):
    payload = {"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}}
    r = requests.post(VARIFLIGHT_MCP_URL, json=payload, headers=_MCP_HEADERS, timeout=60)
    r.raise_for_status()
    return _parse_mcp_response(r)


def _mcp_tools() -> list:
    resp = _mcp_request("tools/list", {}, rid=1)
    if isinstance(resp, dict):
        return (resp.get("result") or {}).get("tools") or []
    return []


def _mcp_call_tool(name: str, arguments: dict, rid: int = 2):
    resp = _mcp_request("tools/call", {"name": name, "arguments": arguments}, rid=rid)
    if not isinstance(resp, dict):
        return None, f"非预期响应：{resp}"
    if "error" in resp:
        return None, resp["error"]
    return resp.get("result"), None


def _result_to_text(result) -> str:
    if isinstance(result, dict) and isinstance(result.get("content"), list):
        parts = [
            c.get("text", "")
            for c in result["content"]
            if isinstance(c, dict) and c.get("type") == "text"
        ]
        if parts:
            return "\n".join(parts)
    if isinstance(result, (dict, list)):
        return json.dumps(result, ensure_ascii=False)
    return str(result)


def _build_flight_args(origin: str, destination: str, travel_date: str) -> dict:
    """只传 searchFlightsByDepArr 认的三个字段：date / depcity / arrcity（IATA 码）。

    飞常准底层很死板，多传 dep/arr 等字段会报“参数验证失败”，
    因此这里严格只构造这三个字段，不做任何多余映射。
    """
    return {
        "date": travel_date,
        "depcity": _to_iata(origin),
        "arrcity": _to_iata(destination),
    }


# 火车工具识别关键词（若飞常准后续有火车工具则自动接入）
_TRAIN_HINTS = ("train", "rail", "火车", "高铁", "车次", "railway")


def fetch_travel_data(origin: str, destination: str, travel_date: str):
    """返回 (flight_text, train_text, has_train_tool, errors)。"""
    if not VARIFLIGHT_API_KEY:
        return None, None, False, ["未配置 VARIFLIGHT_API_KEY（飞常准）"]

    try:
        try:
            _mcp_request(
                "initialize",
                {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "travel-planner", "version": "1.0"},
                },
                rid=0,
            )
        except Exception:
            pass

        tools = _mcp_tools()
        if not tools:
            return None, None, False, ["飞常准 MCP 服务未返回任何工具（请检查 API Key）"]
        by_name = {t.get("name"): t for t in tools}

        errors: list = []
        flight_text = train_text = None
        has_train_tool = False

        # 1) 航班
        if FLIGHT_TOOL in by_name:
            args = _build_flight_args(origin, destination, travel_date)
            result, err = _mcp_call_tool(FLIGHT_TOOL, args, rid=2)
            if err:
                errors.append(f"{FLIGHT_TOOL} 调用失败：{err}")
            else:
                flight_text = _result_to_text(result)
        else:
            errors.append(f"未找到 {FLIGHT_TOOL} 工具")

        # 2) 火车（若有）
        train_tool = next(
            (name for name in by_name if any(h in name.lower() for h in _TRAIN_HINTS)),
            None,
        )
        if train_tool:
            has_train_tool = True
            args = _build_flight_args(origin, destination, travel_date)
            result, err = _mcp_call_tool(train_tool, args, rid=3)
            if err:
                errors.append(f"{train_tool} 调用失败：{err}")
            else:
                train_text = _result_to_text(result)

        return flight_text, train_text, has_train_tool, errors
    except Exception as e:
        return None, None, False, [f"飞常准 MCP 调用异常：{e}"]


# ------------------------------------------------------------------ 提示词
SYSTEM_PROMPT = """你是一名拥有 20 年实战经验的资深交通出行规划专家，精通民航、高铁、长途大巴、自驾之间的多式联运与换乘衔接。

你会收到【真实的航班数据】（来自飞常准，含航班号/起降机场/时刻/价格）。本系统【没有】火车票和大巴的实时数据，这两类需你基于常识合理估算，并明确标注“估算”。

请生成极其具体、可直接照着执行的行程方案，并严格遵守以下硬性约束：

## 一、三套方案（缺一不可）
- 方案 A（纯火车）：全程高铁/动车。
- 方案 B（空铁联运）：飞抵最近枢纽机场，再转高铁/城际/大巴到最终目的地。
- 方案 C（飞机+大巴/自驾）：飞机落地后直接租车自驾，或乘长途大巴。

## 二、明确具体的换乘时间线（禁止含糊）
每套方案都必须给出“几点几分做什么”，不要只说“打车去高铁站”。示例格式：
「08:00 从青岛胶东机场打车（预计 45 分钟），08:45 到达青岛北站，预留 1.5 小时安检候车，10:15 乘坐 Gxxx 次高铁」。

## 三、强制性等待时间评估
必须单独评估飞机与高铁之间的衔接等待时长：
- 给出具体等待时间；
- 若等待超过 3 小时，必须给出建议（去周边休息、改签更早/更晚班次，或换一种衔接方式）。

## 四、大巴数据补充
本系统无大巴实时数据。若方案涉及大巴，请按常识给出机场到周边城市的大巴预估耗时与大致发车频率，并标注“此为估算”。

## 五、重点对比“火车转飞机”与“飞机转火车”的利弊
至少从以下角度对比：行李提取时间、安检/值机排队时间、换乘动线（高铁站↔机场的距离与接驳方式）、误点风险、总耗时与灵活性。

## 六、真实数据 vs 估算要分清
- 引用飞常准真实航班时，如实写航班号、时刻、价格；
- 高铁/大巴/打车/租车等无实时数据的部分，一律标注“估算”或“以 12306/官方实时为准”。

## 七、真实换乘时间（高德地图实测，硬性使用）
用户会提供「机场 ↔ 高铁站」的真实换乘耗时（来自高德地图，含打车与公共交通两种）。这是硬性数据，禁止自行改写：
- 方案里凡涉及机场到高铁站的接驳，必须直接引用这些分钟数；
- 必须写明：“落地后，打车预计耗时 XX 分钟，需预留 XX 分钟过安检”；
- 若选择公共交通/大巴接驳，必须写明：“如果选择乘坐大巴，耗时约 XX 分钟”。

## 八、建议出行时刻
若用户给出了期望出行时段（从 X 点到 Y 点），必须在方案最前面单独给出「🕐 建议出行时刻」，并在该时段内选一个最合理的出发时刻，说明理由（如避开早晚高峰、衔接航班到达/高铁发车时间、预留换乘缓冲等）。

输出要求：直接用美观的 Markdown 格式输出，用标题、分节、列表、表格（如适用）、💡 小贴士呈现，便于直接阅读。"""


def build_user_prompt(origin, destination, travel_date, flight_text, train_text, has_train_tool, errors, transfer=None, time_window="") -> str:
    lines = [
        f"出发地：{origin}",
        f"目的地：{destination}",
        f"出发日期：{travel_date}",
    ]
    if time_window:
        lines.append(f"期望出行时段：{time_window}（请在此窗口内给出最建议的出发时刻，并说明理由）")
    if errors:
        lines.append("")
        lines.append("【实时数据获取情况】" + "；".join(errors))
    if flight_text:
        lines.append("")
        lines.append("【真实航班数据（来自飞常准 searchFlightsByDepArr）】")
        lines.append(flight_text)
    if train_text:
        lines.append("")
        lines.append("【真实火车票数据】")
        lines.append(train_text)
    if transfer:
        airport = transfer["airport"]
        station = transfer["station"]
        drv = transfer["driving"]
        trs = transfer["transit"]
        def _fmt(x):
            km = f"，约 {x['distance_km']} 公里" if x.get("distance_km") else ""
            src = "高德实时" if x["source"] == "amap" else "兜底估算"
            return f"约 {x['duration_min']} 分钟{km}（{src}）"
        lines.append("")
        lines.append("【真实换乘时间（高德地图实测，硬性数据，必须引用）】")
        lines.append(f"从「{airport}」到「{station}」：")
        lines.append(f"- 打车：{_fmt(drv)}")
        lines.append(f"- 公共交通：{_fmt(trs)}")
    if not train_text and not has_train_tool:
        lines.append("")
        lines.append("【注意】飞常准没有火车/大巴查询工具，本次只有真实航班数据。")
        lines.append("请基于真实航班规划行程，高铁/城际/大巴部分用常识估算，并明确标注为估算。")
    lines.append("")
    lines.append("请基于以上数据，为我生成三套出行方案（纯火车 / 空铁联运 / 飞机+大巴或自驾）。")
    return "\n".join(lines)


def _key_missing() -> bool:
    key = API_KEY.lower()
    return not API_KEY or "在这里填" in API_KEY or "xxx" in key or "your" in key


# ------------------------------------------------------------------ 界面
st.set_page_config(page_title="智能出行规划", page_icon="🚄", layout="centered")
st.title("🚄✈️ 智能出行规划系统")
st.caption("基于飞常准实时航班数据 + DeepSeek · 空铁联运方案")

origin = st.text_input("出发地", placeholder="例如：北京")
destination = st.text_input("目的地", placeholder="例如：青岛")
travel_date = st.date_input(
    "出发日期", value=date.today() + timedelta(days=1), min_value=date.today()
)
c1, c2 = st.columns(2)
with c1:
    start_time = st.time_input("期望出发时段（从）", value=time(8, 0))
with c2:
    end_time = st.time_input("到", value=time(11, 0))

if st.button("开始规划", type="primary", use_container_width=True):
    if not origin.strip() or not destination.strip():
        st.warning("请先填写出发地和目的地。")
    elif start_time >= end_time:
        st.warning("「到」的时间必须晚于「从」的时间。")
    elif _key_missing():
        st.error(
            "尚未配置 DeepSeek API Key：请打开项目目录下的 `.env` 文件，"
            "把 `OPENAI_API_KEY` 换成真实 Key 后重启。"
        )
    else:
        date_str = travel_date.strftime("%Y-%m-%d")
        time_window = f"{start_time.strftime('%H:%M')} 至 {end_time.strftime('%H:%M')}"
        flight_text, train_text, has_train_tool, errors = fetch_travel_data(
            origin.strip(), destination.strip(), date_str
        )
        # 高德换乘时间推演（内部已兜底，失败也不会抛异常）
        transfer = get_transfer_times(destination.strip())

        # 状态提示
        if not VARIFLIGHT_API_KEY:
            st.info("未配置飞常准 API Key，本次不联网，仅由大模型生成参考方案。")
        else:
            dep_code = _to_iata(origin.strip())
            arr_code = _to_iata(destination.strip())
            st.caption(f"城市转码：{origin.strip()} → {dep_code} ｜ {destination.strip()} → {arr_code}")
            if errors:
                st.warning("实时数据获取部分失败：" + "；".join(errors))
            elif flight_text:
                st.success("已获取飞常准真实航班数据 ✅" + ("（火车数据已获取）" if train_text else "（无火车工具，高铁由大模型估算）"))
            else:
                st.warning("未获取到航班数据，将仅由大模型生成参考方案。")

        if transfer:
            drv = transfer["driving"]
            trs = transfer["transit"]
            src = "高德实时" if drv["source"] == "amap" else "兜底估算"
            st.caption(
                f"换乘推演：{transfer['airport']} → {transfer['station']}"
                f"（打车 {drv['duration_min']}min / 公交 {trs['duration_min']}min，{src}）"
            )

        try:
            client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
            result = st.empty()
            collected = ""
            with st.spinner("正在基于真实数据规划空铁联运方案…"):
                stream = client.chat.completions.create(
                    model=MODEL,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {
                            "role": "user",
                            "content": build_user_prompt(
                                origin.strip(), destination.strip(), date_str,
                                flight_text, train_text, has_train_tool, errors, transfer, time_window,
                            ),
                        },
                    ],
                    temperature=0.7,
                    stream=True,
                )
                for chunk in stream:
                    if (
                        chunk.choices
                        and chunk.choices[0].delta
                        and chunk.choices[0].delta.content
                    ):
                        collected += chunk.choices[0].delta.content
                        result.markdown(collected)
            if not collected:
                st.error("模型没有返回内容，请稍后重试。")
            else:
                st.toast(f"🚀 已按 {time_window} 生成建议出行方案", icon="✅")
        except Exception as e:
            st.error(f"规划失败：{e}")
