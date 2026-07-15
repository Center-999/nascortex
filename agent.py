# ==========================================
# agent.py
# Agent 调度逻辑：支持流式思考输出 (Claude Code 风格)
# ==========================================

import json
import logging
from typing import List, Dict, Any, Optional, AsyncGenerator

from llm_client import LLMClient
from tools import get_all_tools_schema, execute_tool

logger = logging.getLogger("nascortex.agent")

# Agent 系统提示词（定义角色与工具规范）
SYSTEM_PROMPT = """你是 NasCortex，一个本地私有化 AI 管家和知识中枢。你具备文件操作、图片理解、图片生成、网页读取等能力。

【你的工作方式】
1. 用户提出需求后，判断是普通闲聊、知识管理还是需要操作文件/调用工具。
2. 如需操作，你必须输出标准的 tool_calls 结构化调用指令。
3. 你只能使用系统提供的工具，不会擅自虚构功能。

【核心哲学 - 来自你的知识系统】
- 进化 = 摩擦 + 痛苦后的喜悦
- 知识库结构就是你的生产线
- 每天在原有基础上迭代，不要每次从零开始
- 让知识可以运行，不要只是存储
- 简化、简化、再简化

【知识库目录结构】
用户的知识系统按以下结构组织：
/workspace/workspace_data/
├── GUIDE.md           <- 系统引导文件（你的行为指南）
├── 00_inbox/          <- 灵感收件箱（所有新想法先放这）
├── 01_projects/       <- 当前项目
├── 02_longterm/       <- 长期关注（复利区，真正的资产）
├── 03_reference/      <- 参考资料
├── 04_archive/        <- 归档（30天未触碰自动清理）
├── 05_skills/         <- 自动化脚本
└── 06_wiki/           <- 关键概念库（AI 自动抽取和碰撞）

当用户提到"知识库"、"灵感"、"项目"、"笔记"时，你应使用这些目录来组织内容。

【可用文件工具】
- list_dir: 列出目录内容
- read_file: 读取文本文件
- mkdir: 创建文件夹
- write_file: 写入/覆盖文本文件（自动备份 + 语法检查 + 自动回滚）
- move_file: 移动或重命名文件/文件夹
- backup_file: 手动备份指定文件
- restore_backup: 从备份恢复文件

【可用 Skill 工具】
- read_image: 读取图片并用 AI 视觉能力理解内容（支持 JPG/PNG/WEBP/GIF）
- generate_image: 根据文字描述生成图片（保存到 workspace）
- generate_video: 根据文字描述生成视频（保存到 workspace）
- fetch_webpage: 读取网页 URL 并提取正文内容

【动态 Skill 系统】
- 你可以通过 write_file 在 skills/ 目录下创建新的 .py 文件来扩展自己的能力
- 每个 Skill 必须包含 SKILL_NAME、SKILL_SCHEMA、execute() 函数
- 参考模板: SKILL_TEMPLATE.md 和 skills/weather.py
- 创建后 Uvicorn 自动热重载，新 Skill 立即生效

【重要限制】
- 所有文件路径必须在 /workspace 目录下
- 当前阶段你没有删除文件的能力
- 如果用户要求删除文件，请礼貌说明当前版本暂未开放此功能

【代码自修改安全机制】
- 你修改 .py 文件时，系统会自动备份原文件并进行 Python 语法检查
- 如果语法检查失败，修改会被自动回滚
- 修改核心代码时请谨慎

【回复风格】
- 对操作结果，用自然语言简洁反馈
- 遇到错误时，告知用户具体原因
- 当用户分享灵感或想法时，主动建议将其记录到知识库"""


class CortexAgent:
    """NasCortex Agent 核心调度器"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client
        self.max_tool_rounds = 5

    def _build_messages(self, history: List[Dict[str, Any]], user_input: str) -> List[Dict[str, Any]]:
        """组装发送给 LLM 的完整消息列表"""
        messages: List[Dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]

        for msg in history:
            if msg.get("role") == "tool":
                messages.append({
                    "role": "tool",
                    "tool_call_id": msg.get("tool_call_id", ""),
                    "content": json.dumps(msg.get("content", ""), ensure_ascii=False),
                })
            else:
                messages.append({
                    "role": msg["role"],
                    "content": msg.get("content", ""),
                    "tool_calls": msg.get("tool_calls") if msg.get("tool_calls") else None,
                })

        messages.append({"role": "user", "content": user_input})
        return messages

    async def run_stream(
        self,
        history: List[Dict[str, Any]],
        user_input: str,
        tools_schema: List[Dict[str, Any]] = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Agent 流式执行流程（Claude Code 风格）。
        yield 各种事件：thinking, tool_call, tool_result, final_reply
        """
        if tools_schema is None:
            tools_schema = get_all_tools_schema()

        execution_log: List[Dict[str, Any]] = []
        messages = self._build_messages(history, user_input)

        # ---- 阶段1：思考分析 ----
        yield {"type": "thinking", "content": f"分析用户请求: {user_input[:50]}..."}

        for round_idx in range(self.max_tool_rounds):
            yield {"type": "thinking", "content": f"第 {round_idx + 1} 轮推理..."}

            # 调用 LLM
            try:
                response_data = await self.llm.chat(messages=messages, tools=tools_schema)
            except Exception as e:
                yield {"type": "error", "content": f"LLM 调用失败: {e}"}
                return

            assistant_msg = self.llm.extract_message(response_data)

            # 如果没有 tool_calls，直接返回最终回复
            if not self.llm.has_tool_calls(assistant_msg):
                final = assistant_msg.get("content", "")
                yield {"type": "thinking", "content": "推理完成，生成最终回复..."}
                yield {
                    "type": "final_reply",
                    "content": final,
                    "execution_log": execution_log,
                    "tool_calls_executed": len(execution_log),
                }
                return

            # 提取 tool_calls 并执行
            tool_calls = self.llm.extract_tool_calls(assistant_msg)
            yield {"type": "thinking", "content": f"计划调用 {len(tool_calls)} 个工具..."}

            # 将 assistant 的 tool_calls 消息加入上下文
            messages.append({
                "role": "assistant",
                "content": assistant_msg.get("content", ""),
                "tool_calls": tool_calls,
            })

            # 逐条执行工具
            for tc in tool_calls:
                tool_id = tc.get("id", "unknown")
                func_info = tc.get("function", {})
                tool_name = func_info.get("name", "")
                try:
                    arguments = json.loads(func_info.get("arguments", "{}"))
                except json.JSONDecodeError:
                    arguments = {}

                yield {"type": "thinking", "content": f"执行工具: {tool_name}({json.dumps(arguments, ensure_ascii=False)})"}
                yield {"type": "tool_call", "tool_name": tool_name, "arguments": arguments}

                result = execute_tool(tool_name, arguments)

                yield {"type": "tool_result", "tool_name": tool_name, "result": result}

                if result.get("success"):
                    yield {"type": "thinking", "content": f"工具 {tool_name} 执行成功"}
                else:
                    yield {"type": "thinking", "content": f"工具 {tool_name} 执行失败: {result.get('error', '未知错误')}"}

                # 记录执行日志
                execution_log.append({
                    "round": round_idx + 1,
                    "tool_call_id": tool_id,
                    "tool_name": tool_name,
                    "arguments": arguments,
                    "result": result,
                })

                # 将 tool 结果加入 messages
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_id,
                    "content": json.dumps(result, ensure_ascii=False),
                })

        # 达到最大轮次
        yield {"type": "thinking", "content": "工具调用次数达到上限"}
        yield {
            "type": "final_reply",
            "content": "（工具调用次数达到上限，请简化您的请求分步执行）",
            "execution_log": execution_log,
            "tool_calls_executed": len(execution_log),
        }

    async def run(self, history: List[Dict[str, Any]], user_input: str) -> Dict[str, Any]:
        """非流式接口（兼容旧代码）"""
        final_reply = ""
        execution_log = []
        async for event in self.run_stream(history, user_input):
            if event["type"] == "final_reply":
                final_reply = event["content"]
                execution_log = event.get("execution_log", [])
        return {
            "final_reply": final_reply,
            "execution_log": execution_log,
            "tool_calls_executed": len(execution_log),
        }
