# ==========================================
# main.py
# NasCortex 后端入口
# ==========================================

import os

# ---- 自动加载 .env 文件（Windows 裸跑环境需要）----
_env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
if os.path.exists(_env_path):
    with open(_env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())

import logging
import uvicorn
from fastapi import FastAPI

from database import ConversationDB
from llm_client import LLMClient, MultiLLMManager
from agent import CortexAgent
from webui import router as webui_router, init_webui

# ---- 日志配置 ----
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("nascortex.main")

# ---- 环境变量读取 ----
APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = int(os.getenv("APP_PORT", "8000"))
DATABASE_PATH = os.getenv("DATABASE_PATH", "/workspace/data/conversations.db")

# ---- 初始化核心组件 ----
logger.info("Initializing NasCortex...")

# 数据库
db = ConversationDB(DATABASE_PATH)

# 多 LLM 管理器
llm_manager = MultiLLMManager()

# 默认 LLM 客户端
llm_client = llm_manager.create_client()

# Agent 调度器
agent = CortexAgent(llm_client)

# 注入 WebUI 依赖
init_webui(db, llm_manager, agent)

# ---- FastAPI 应用 ----
app = FastAPI(
    title="NasCortex",
    description="个人AI中枢外壳 - 飞牛NAS本地AI管家",
    version="1.0.0",
)

# 注册路由（包含 /health）
app.include_router(webui_router)

logger.info(f"NasCortex initialized. Database: {DATABASE_PATH}")


if __name__ == "__main__":
    logger.info(f"Starting server at http://{APP_HOST}:{APP_PORT}")
    uvicorn.run("main:app", host=APP_HOST, port=APP_PORT, log_level=LOG_LEVEL.lower(), reload=True)
