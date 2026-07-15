# ==========================================
# webui.py
# 轻量化 Web 交互界面（FastAPI 路由层）
# 支持 SSE 流式思考输出 + 会话绑定模型 + Skill 生成器
# ==========================================

import os
import uuid
import json
import logging
from typing import Dict, Any, List

from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.templating import Jinja2Templates

from database import ConversationDB
from llm_client import LLMClient, MultiLLMManager
from agent import CortexAgent

logger = logging.getLogger("nascortex.webui")

router = APIRouter()

# 模板目录（相对当前文件）
TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "templates")
templates = Jinja2Templates(directory=TEMPLATES_DIR)

# 全局实例（由 main.py 注入）
db: ConversationDB = None  # type: ignore
llm_manager: MultiLLMManager = None  # type: ignore
agent: CortexAgent = None  # type: ignore


def init_webui(database: ConversationDB, manager: MultiLLMManager, cortex_agent: CortexAgent):
    """初始化 WebUI 依赖实例"""
    global db, llm_manager, agent
    db = database
    llm_manager = manager
    agent = cortex_agent


# ==========================================
# 页面路由
# ==========================================

@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """主页面"""
    return templates.TemplateResponse("index.html", {"request": request, "app_name": "NasCortex"})


# ==========================================
# API 路由
# ==========================================

@router.get("/api/models")
async def api_list_models():
    """获取可用模型列表"""
    models = llm_manager.get_model_list()
    default = os.getenv("DEFAULT_LLM", "1")
    return {"models": models, "default": default}


@router.get("/api/skills")
async def api_list_skills():
    """获取已加载的动态 Skill 列表"""
    from skill_loader import load_all_skills, get_skill_list
    skills = load_all_skills()
    return {"skills": get_skill_list(skills), "count": len(skills)}


@router.post("/api/chat")
async def api_chat(session_id: str = Form(...), message: str = Form(...), model_id: str = Form("")):
    """非流式聊天接口（兼容旧代码）"""
    if not session_id or not message.strip():
        return JSONResponse({"error": "缺少参数"}, status_code=400)

    # 获取会话信息（包含绑定的模型）
    session_info = db.get_session(session_id)
    if not session_info:
        # 新会话，使用传入的 model_id 或默认模型
        default_model = os.getenv("DEFAULT_LLM", "1")
        db.create_session(session_id, model_id=model_id if model_id else default_model)
    elif model_id and model_id != session_info.get("model_id"):
        # 用户手动切换了模型，更新绑定
        db.update_session_model(session_id, model_id)

    # 如果没有传 model_id，使用会话绑定的模型
    if not model_id:
        session_info = db.get_session(session_id)
        model_id = session_info.get("model_id") if session_info else os.getenv("DEFAULT_LLM", "1")

    history = db.get_session_messages(session_id)

    user_msg_count = sum(1 for m in history if m.get("role") == "user")
    if user_msg_count == 0:
        db.rename_session_auto(session_id, message)

    db.add_message(session_id, "user", message)

    try:
        client = llm_manager.create_client(model_id if model_id else None)
        temp_agent = CortexAgent(client)
        result = await temp_agent.run(history, message)
    except Exception as e:
        logger.exception("Agent 执行失败")
        return JSONResponse({"error": f"AI 处理失败: {e}"}, status_code=500)

    final_reply = result.get("final_reply", "")
    execution_log = result.get("execution_log", [])

    db.add_message(
        session_id,
        "assistant",
        final_reply,
        tool_calls=None,
        tool_result={"execution_log": execution_log} if execution_log else None,
    )

    return {
        "session_id": session_id,
        "reply": final_reply,
        "execution_log": execution_log,
        "model_id": model_id,
    }


@router.post("/api/chat/stream")
async def api_chat_stream(session_id: str = Form(...), message: str = Form(...), model_id: str = Form("")):
    """SSE 流式聊天接口（Claude Code 风格思考面板）"""
    if not session_id or not message.strip():
        return JSONResponse({"error": "缺少参数"}, status_code=400)

    # 获取会话信息（包含绑定的模型）
    session_info = db.get_session(session_id)
    if not session_info:
        default_model = os.getenv("DEFAULT_LLM", "1")
        db.create_session(session_id, model_id=model_id if model_id else default_model)
    elif model_id and model_id != session_info.get("model_id"):
        db.update_session_model(session_id, model_id)

    # 如果没有传 model_id，使用会话绑定的模型
    if not model_id:
        session_info = db.get_session(session_id)
        model_id = session_info.get("model_id") if session_info else os.getenv("DEFAULT_LLM", "1")

    history = db.get_session_messages(session_id)

    user_msg_count = sum(1 for m in history if m.get("role") == "user")
    if user_msg_count == 0:
        db.rename_session_auto(session_id, message)

    db.add_message(session_id, "user", message)

    async def event_generator():
        final_reply = ""
        execution_log = []

        try:
            client = llm_manager.create_client(model_id if model_id else None)
            temp_agent = CortexAgent(client)

            async for event in temp_agent.run_stream(history, message):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

                if event["type"] == "final_reply":
                    final_reply = event["content"]
                    execution_log = event.get("execution_log", [])

            # 保存到数据库
            db.add_message(
                session_id,
                "assistant",
                final_reply,
                tool_calls=None,
                tool_result={"execution_log": execution_log} if execution_log else None,
            )

        except Exception as e:
            logger.exception("Stream error")
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@router.get("/api/sessions")
async def api_list_sessions():
    """获取会话列表"""
    sessions = db.list_sessions(limit=50)
    return {"sessions": sessions}


@router.get("/api/sessions/{session_id}")
async def api_get_session(session_id: str):
    """获取单个会话信息（包含绑定的模型）"""
    session = db.get_session(session_id)
    if not session:
        return JSONResponse({"error": "会话不存在"}, status_code=404)
    return session


@router.get("/api/sessions/{session_id}/messages")
async def api_get_messages(session_id: str):
    """获取指定会话的消息历史"""
    messages = db.get_session_messages(session_id)
    session = db.get_session(session_id)
    return {
        "session_id": session_id,
        "messages": messages,
        "model_id": session.get("model_id") if session else None,
    }


@router.post("/api/sessions/new")
async def api_new_session(model_id: str = Form("")):
    """创建新会话，可选指定模型，返回 session_id"""
    session_id = str(uuid.uuid4())
    default_model = model_id if model_id else os.getenv("DEFAULT_LLM", "1")
    db.create_session(session_id, model_id=default_model)
    return {"session_id": session_id, "model_id": default_model}


@router.post("/api/sessions/{session_id}/model")
async def api_update_session_model(session_id: str, model_id: str = Form(...)):
    """更新会话绑定的模型"""
    db.update_session_model(session_id, model_id)
    return {"success": True, "session_id": session_id, "model_id": model_id}


@router.delete("/api/sessions/{session_id}")
async def api_delete_session(session_id: str):
    """删除会话"""
    db.delete_session(session_id)
    return {"success": True}


@router.get("/health")
async def health_check():
    """健康检查端点"""
    return {"status": "ok", "service": "NasCortex"}
