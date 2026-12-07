<div align="center">

# 🚄✈️ 智能出行规划 Agent

**基于大模型 + 高德地图 + 飞常准 的多模态空铁联运出行规划系统**

*真实航班数据 · 换乘时间推演 · 流式输出 · 一键生成三套可执行方案*

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.36+-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![DeepSeek](https://img.shields.io/badge/LLM-DeepSeek-4D6BFE?style=flat-square)](https://www.deepseek.com/)
[![License](https://img.shields.io/badge/License-MIT-4D6BFE?style=flat-square)](LICENSE)

</div>

---

## 📖 项目简介

这是一个**多模态出行规划 Agent**，面向「高铁 + 飞机」的空铁联运场景。用户只需输入**出发地、目的地、出发日期与期望出行时段**，系统便会：

1. 通过**飞常准 Variflight Tripmatch MCP** 拉取**真实航班数据**（航班号 / 起降机场 / 时刻 / 价格）；
2. 通过**高德地图 Web 服务**推演目的地**机场 ↔ 高铁站**的真实换乘耗时（打车 & 公共交通）；
3. 将真实数据组装进精心设计的提示词，交由**大模型（DeepSeek，OpenAI 兼容接口）**生成三套可直接执行的行程方案；
4. 结果以 **Markdown 流式输出**，逐字渲染到前端，体验接近聊天式生成。

> 系统内置 70+ 城市的中文名 → IATA 三字码映射，以及主要城市的「机场 ↔ 高铁站」枢纽表，自动完成城市转码与换乘推演。

---

## ✨ 核心亮点

### 🔍 真实航班查询（飞常准 Variflight Tripmatch MCP）
不是「拍脑袋编航班」。系统通过 MCP 协议（`searchFlightsByDepArr` 工具）实时拉取飞常准航班数据，包含真实航班号、起降机场、时刻与价格，供大模型据此规划，杜绝凭空捏造航班。

### 🗺️ 高德换乘推演（机场 ↔ 高铁站）
空铁联运最大的痛点是「飞机落地后怎么去高铁站」。系统调用高德**地理编码 + 驾车路径规划 + 公共交通规划**三个接口，实测目的地「机场 → 高铁站」的打车与公交耗时，并作为**硬性数据**注入提示词，禁止大模型自行改写。任何失败都会自动降级为兜底估算并明确标注来源，绝不中断流程。

### ⚡ 流式输出 UI（Streamlit）
基于 OpenAI SDK 的 `stream=True`，大模型每生成一段内容就立即通过 `st.markdown` 增量渲染到页面，用户无需等待完整结果即可逐段阅读，交互流畅。

### 🧭 三套方案 + 精细化约束
每次规划强制产出**三套方案**并给出明确换乘时间线：
- **方案 A**：纯火车（全程高铁/动车）
- **方案 B**：空铁联运（飞抵枢纽机场 + 高铁/城际接驳）
- **方案 C**：飞机 + 大巴 / 自驾

同时内置七大类硬性约束：具体到「几点几分做什么」的时间线、强制等待时长评估、真实数据与估算严格区分、期望出行时段内的最优出发时刻建议等。

---

## 🏗️ 系统架构

```
┌────────────────────────┐
│        用户输入          │  出发地 / 目的地 / 日期 / 期望时段
└───────────┬────────────┘
            │
            ▼
┌────────────────────────┐
│     Streamlit 前端      │  表单校验 → 触发规划 → 流式渲染
└─────┬──────────┬───────┘
      │          │
      ▼          ▼
┌────────────┐ ┌──────────────────────┐
│ 飞常准 MCP  │ │    高德 Web 服务       │
│ 实时航班    │ │ 机场↔高铁站换乘推演    │
│searchFlights│ │ geocode/driving/transit│
└─────┬──────┘ └──────────┬───────────┘
      │                   │
      ▼                   ▼
┌─────────────────────────────────────┐
│  组装 Prompt → DeepSeek 大模型        │
│  （stream=True 流式生成）             │
└───────────────────┬─────────────────┘
                    ▼
┌─────────────────────────────────────┐
│  流式渲染 Markdown（三套方案）        │
│  纯火车 / 空铁联运 / 飞机+大巴·自驾    │
└─────────────────────────────────────┘
```

---

## 📁 目录结构

```
travel/
├── streamlit_app.py      # 主程序：前端 + 数据获取 + 大模型调用
├── requirements.txt      # Python 依赖
├── .env.example          # 环境变量模板（可安全提交）
├── .env                  # 本地真实密钥（已被 .gitignore 忽略）
├── test_flight.py        # 飞常准 MCP 航班查询测试脚本
├── test_amap.py          # 高德换乘推演测试脚本
├── test_mcp.py           # MCP 协议调用测试脚本
├── 启动智能规划.bat        # Windows 一键启动脚本
└── README.md
```

---

## 🚀 快速开始

### 1. 环境要求

| 依赖 | 版本 |
|------|------|
| Python | **3.10+**（使用了 `str \| None` 等新语法） |
| pip | 最新版即可 |

### 2. 克隆与安装

```bash
# 克隆仓库
git clone https://github.com/<你的用户名>/<仓库名>.git
cd <仓库名>

# （推荐）创建并激活虚拟环境
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
# Windows
copy .env.example .env
# macOS / Linux
cp .env.example .env
```

然后编辑 `.env`，填入真实密钥（详见下方「配置指南」）。

### 4. 启动

```bash
streamlit run streamlit_app.py
```

浏览器会自动打开 **http://localhost:8501**。

> 💡 **Windows 用户**：也可以直接双击 `启动智能规划.bat` 一键启动（已内置 UTF-8 编码处理）。

---

## 🔑 `.env` 配置指南

所有配置集中在项目根目录的 `.env` 文件中，由 `python-dotenv` 加载。

| 变量名 | 是否必填 | 默认值 | 说明 |
|--------|:--------:|--------|------|
| `OPENAI_API_KEY` | ✅ 必填 | — | 大模型 API Key（DeepSeek 或任意 OpenAI 兼容服务） |
| `OPENAI_BASE_URL` | ⬜ 可选 | `https://api.deepseek.com` | 大模型接口地址，换其他服务时改这里 |
| `OPENAI_MODEL` | ⬜ 可选 | `deepseek-chat` | 模型名（注意：`deepseek-reasoner` 不支持 function calling，请用 `deepseek-chat`） |
| `VARIFLIGHT_API_KEY` | ⬜ 可选 | — | 飞常准实时航班 API Key，不填则退化为纯大模型参考方案 |
| `VARIFLIGHT_MCP_URL` | ⬜ 可选 | `https://ai.variflight.com/servers/tripmatch/mcp` | 飞常准 MCP 服务地址，一般无需改动 |
| `AMAP_API_KEY` | ⬜ 可选 | — | 高德地图 Web 服务 Key，用于换乘时间推演，不填则使用兜底估算 |

### 各 Key 的获取方式

<details>
<summary><b>🔵 DeepSeek（大模型）</b></summary>

1. 前往 [platform.deepseek.com](https://platform.deepseek.com/) 注册并充值；
2. 在「API Keys」页面创建密钥；
3. 填入 `OPENAI_API_KEY`。

> 兼容任意 **OpenAI 兼容接口**（通义千问 / GLM / Moonshot 等）：只需修改 `OPENAI_BASE_URL` 与 `OPENAI_MODEL`。
</details>

<details>
<summary><b>🟢 飞常准 Variflight（真实航班数据）</b></summary>

1. 前往飞常准开放平台控制台注册并申请 **Tripmatch MCP** 的 API Key；
2. 填入 `VARIFLIGHT_API_KEY`；
3. 若服务地址有变，同步更新 `VARIFLIGHT_MCP_URL`。
</details>

<details>
<summary><b>🟡 高德地图（换乘时间推演）</b></summary>

1. 前往 [console.amap.com](https://console.amap.com/) 注册开发者账号；
2. 创建「**Web 服务**」类型的 Key；
3. 填入 `AMAP_API_KEY`。
</details>

---

## 🧭 使用说明

1. 启动后在页面填写**出发地**与**目的地**（支持中文城市名，如「北京」「青岛」）；
2. 选择**出发日期**（默认明天，不允许选择过去）；
3. 设置**期望出行时段**（从 X 点到 Y 点），系统会在此窗口内给出最优出发时刻建议；
4. 点击 **开始规划**，稍候即可流式查看三套方案。

---

## 🛠️ 技术栈

| 层 | 技术 |
|----|------|
| 前端 | [Streamlit](https://streamlit.io/) |
| 大模型 | [DeepSeek](https://www.deepseek.com/)（OpenAI 兼容 API，可替换） |
| 航班数据 | 飞常准 Variflight Tripmatch MCP（`searchFlightsByDepArr`） |
| 换乘推演 | 高德地图 Web 服务（地理编码 / 驾车 / 公交） |
| 配置管理 | `python-dotenv` |
| HTTP 请求 | `requests` |

---

## ❓ 常见问题

**Q：不配置飞常准和高德 Key 能用吗？**
可以。系统会退化为「纯大模型参考方案」，航班/换乘部分由大模型基于常识估算并明确标注为「估算」。

**Q：为什么提示「未获取到航班数据」？**
多为飞常准 Key 无效、额度耗尽，或 MCP 服务地址变动。可用 `test_flight.py` 单独排查。

**Q：换乘时间显示「兜底估算」？**
说明高德 Key 未配置或接口调用失败，系统已自动降级为固定时长估算，不影响整体规划。

**Q：能否换成 GPT / 通义 / GLM 等模型？**
可以。只要兼容 OpenAI 接口，改 `OPENAI_BASE_URL` 与 `OPENAI_MODEL` 即可。

---

## ⚠️ 免责声明

1. **第三方 API 额度与费用**：本项目依赖 DeepSeek、飞常准 Variflight、高德地图等**第三方服务**。调用可能产生**费用或受额度限制**，相关计费规则与配额以各平台官方为准，与本项目无关。请自行关注账户余额与调用量，由此产生的任何费用由使用者自行承担。

2. **数据准确性**：航班数据来自飞常准，高铁 / 大巴 / 打车 / 租车等无实时数据部分**由大模型估算**，可能与实际情况存在偏差。所有行程信息**请务必以 12306、航司官网或官方 App 的实时结果为准**。

3. **不构成出行承诺**：本系统输出的方案仅供参考，**不构成任何形式的出行、票务或时间承诺**。因误机、误车、延误、改签、价格变动等因素造成的损失，本项目及开发者不承担任何责任。

4. **密钥安全**：API Key 属敏感信息，请妥善保管、勿提交至公开仓库，并定期轮换。因密钥泄露造成的损失由使用者自行承担。

---

## 📄 License

[MIT](LICENSE)
