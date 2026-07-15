# NasCortex 🔵

> 本地私有化 AI 管家 —— 部署在你的 NAS 或旧电脑上，数据不出家门。

<p align="center">
  <img src="NasCortex_mascot.jpg" alt="NasCortex 桌面宠物" width="240">
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> •
  <a href="#功能特性">功能特性</a> •
  <a href="#截图">截图</a> •
  <a href="#技术栈">技术栈</a> •
  <a href="#配置">配置</a> •
  <a href="#许可证">许可证</a>
</p>

---

## 📖 简介

NasCortex 是一个面向家庭用户的**本地私有化 AI 中枢**。它不依赖云端大模型存储你的对话数据，而是将 AI 能力部署在你自己的 NAS 或旧电脑上，实现文件管理、智能对话、自动化 Skill 扩展的一站式体验。

**核心理念：** 你的数据，永远属于你。

---

## ✨ 功能特性

| 功能 | 说明 |
|------|------|
| 🔒 **完全本地部署** | 所有对话记录、配置文件保存在本地 SQLite，数据不出家门 |
| 🐱 **桌面宠物 AI 管家** | 蓝色球形宠物常驻桌面右下角，AI 思考时发光、出错时变红、回复时弹跳，还会自动眨眼 |
| 🧠 **动态 Skill 系统** | AI 可以自己编写 Python 扩展能力（如天气查询、翻译等），保存到 `skills/` 目录即时生效 |
| 🛡️ **代码安全机制** | AI 修改 `.py` 文件时自动备份 + 语法检查 + 错误自动回滚，不怕改坏系统 |
| 💬 **实时 Thinking 面板** | Claude Code 风格三栏布局，左侧 Thinking 面板实时展示 AI 的推理过程 |
| 🔄 **会话绑定模型** | 每个会话独立绑定 AI 模型，切换会话时模型自动跟随切换 |
| 🌐 **多 LLM 支持** | 同时接入多个 AI 提供商（如 Agnes AI、硅基流动等），随时切换 |
| ⚡ **热加载** | 新增 Skill 或修改代码后，Uvicorn 自动热重载，无需重启 |
| 📱 **手机端（规划中）** | 即将推出 Android 悬浮窗版本，让 AI 管家跟着你走 |

---

## 📸 截图

> 请将产品截图放入 `docs/` 目录并更新下方链接

<p align="center">
  <img src="docs/screenshot-chat.png" alt="对话界面" width="600">
  <br>
  <sub>主界面：三栏布局（会话列表 | Thinking 面板 | 对话区）</sub>
</p>

<p align="center">
  <img src="docs/screenshot-pet.png" alt="桌面宠物" width="200">
  <br>
  <sub>桌面宠物：会根据 AI 状态变换表情和动画</sub>
</p>

---

## 🚀 快速开始

### 环境要求

- Python 3.11+
- 一个 AI API 密钥（支持 Agnes AI、硅基流动、OpenAI 兼容接口等）

### 方式一：Windows 一键启动

```bash
# 1. 解压后进入目录
cd NasCortex

# 2. 复制环境配置模板
copy .env.example .env

# 3. 编辑 .env，填入你的 API 密钥

# 4. 双击运行
一键启动.bat
```

### 方式二：手动安装

```bash
# 1. 克隆仓库
git clone https://github.com/你的用户名/nascortex.git
cd nascortex

# 2. 创建虚拟环境（推荐）
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env 填入你的 API 密钥

# 5. 启动服务
python main.py
```

浏览器访问：**http://localhost:8000**

---

## ⚙️ 配置

复制 `.env.example` 为 `.env`，按需修改：

```ini
# === LLM 配置（支持多模型）===
# 模型 1
LLM_1_NAME=Agnes AI
LLM_1_BASE_URL=https://你的API地址/v1
LLM_1_API_KEY=sk-xxxxxxxx
LLM_1_MODEL=默认模型名

# 模型 2
LLM_2_NAME=硅基流动-Qwen
LLM_2_BASE_URL=https://api.siliconflow.cn/v1
LLM_2_API_KEY=sk-xxxxxxxx
LLM_2_MODEL=Qwen/Qwen2.5-7B-Instruct

# 默认使用的模型编号
DEFAULT_LLM=2

# === 可选：本地模型（通过 Ollama）===
# LLM_3_NAME=本地Llama
# LLM_3_BASE_URL=http://localhost:11434/v1
# LLM_3_API_KEY=ollama
# LLM_3_MODEL=llama3
```

---

## 🛠 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | FastAPI + Uvicorn（热重载） |
| 数据库 | SQLite（会话持久化） |
| 流式通信 | SSE（Server-Sent Events） |
| HTTP 客户端 | httpx |
| 前端 | 原生 HTML5 + 纯手写 CSS（零前端框架） |
| 模板引擎 | Jinja2 |
| 数据校验 | Pydantic |

---

## 📁 项目结构

```
NasCortex/
├── main.py              # 入口文件
├── webui.py             # FastAPI 路由 + Web 界面
├── agent.py             # AI Agent 核心调度
├── llm_client.py        # 多 LLM 管理器
├── tools.py             # 内置文件操作工具集
├── database.py          # SQLite 会话存储
├── skill_loader.py      # 动态 Skill 加载器
├── skills/              # AI 自生成的扩展能力目录
│   ├── weather.py       # 示例：天气查询 Skill
│   └── __init__.py
├── templates/
│   └── index.html       # 前端界面（含桌面宠物）
├── static/              # 静态资源
├── .env.example         # 环境变量模板
├── requirements.txt     # Python 依赖
├── Dockerfile           # Docker 部署
├── docker-compose.yml   # Docker Compose 配置
├── run.bat              # Windows 启动脚本
├── 一键启动.bat          # Windows 自动安装+启动
└── SKILL_TEMPLATE.md    # Skill 开发模板文档
```

---

## 🧩 动态 Skill 系统

NasCortex 支持 AI **自己给自己扩展能力**。

### 示例：让 AI 创建一个天气查询 Skill

1. 在对话中输入：
   > "帮我创建一个查询天气的 Skill，输入城市名返回温度和天气状况，保存到 skills/ 目录"

2. AI 会自动生成 `skills/weather.py` 文件：
   ```python
   SKILL_NAME = "weather"

   SKILL_SCHEMA = {
       "type": "function",
       "function": {
           "name": "weather",
           "description": "查询指定城市的天气",
           "parameters": {
               "type": "object",
               "properties": {
                   "city": {"type": "string", "description": "城市名称"}
               },
               "required": ["city"]
           }
       }
   }

   def execute(city: str):
       # 这里接入天气 API
       return {"success": True, "city": city, "weather": "晴朗", "temp": "25°C"}
   ```

3. Uvicorn 自动热重载，新 Skill 立即生效，无需重启服务

> 详细开发规范请参考 `SKILL_TEMPLATE.md`

---

## 🐳 Docker 部署

```bash
# 1. 配置环境变量
cp .env.example .env
# 编辑 .env 填入 API 密钥

# 2. 启动
docker-compose up -d

# 3. 访问
# http://localhost:8000
```

---

## 🤝 参与贡献

欢迎提交 Issue 和 Pull Request！

### 贡献方式

- 🐛 提交 Bug：发现问题请在 Issues 中描述复现步骤
- 💡 功能建议：有好的想法欢迎开 Discussion
- 📝 完善文档：帮助改进 README 或 SKILL_TEMPLATE
- 🔧 提交 Skill：把你写的实用 Skill 分享出来

---

## 📄 许可证

本项目采用 [MIT License](LICENSE) 开源协议。

你可以自由使用、修改、分发，包括商业用途，只需保留原始版权声明。

---

## 🙏 致谢

- 感谢 [Agnes AI](https://你的API地址) 和 [硅基流动](https://siliconflow.cn) 提供的 API 服务
- 灵感来源于瑞星小狮子（桌面宠物交互）和 Claude Code（Thinking 面板设计）

---

<p align="center">
  Made with 💙 by NasCortex Team
</p>
