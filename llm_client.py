# ==========================================
# llm_client.py
# LLM 接口封装：支持多模型动态切换
# ==========================================

import os
import json
import logging
from typing import List, Dict, Any, Optional
import httpx

logger = logging.getLogger("nascortex.llm")


class LLMClient:
    """基于 HTTP 的 LLM 客户端，支持标准 OpenAI ChatCompletion 接口"""

    def __init__(
        self,
        api_url: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout: float = 300.0,
    ):
        self.api_url = api_url or os.getenv("LLM_API_URL", "https://api.openai.com/v1/chat/completions")
        self.api_key = api_key or os.getenv("LLM_API_KEY", "")
        self.model = model or os.getenv("LLM_MODEL", "gpt-4o-mini")
        self.timeout = timeout

    def _sync_chat(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.7,
    ) -> Dict[str, Any]:
        """同步方式发送聊天请求（Windows 兼容性更好）"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }

        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        logger.info(f"[LLM Request] url={self.api_url}, model={self.model}, messages={len(messages)}")

        try:
            with httpx.Client(timeout=self.timeout, verify=False) as client:
                resp = client.post(self.api_url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"LLM API HTTP error: {e.response.status_code} - {e.response.text}")
            raise
        except httpx.RequestError as e:
            logger.error(f"LLM API request failed: {e}")
            raise

        logger.info(f"[LLM Response] usage={data.get('usage')}")
        return data

    async def chat(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.7,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """异步接口，底层用同步客户端保证兼容性"""
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._sync_chat, messages, tools, temperature
        )

    def extract_message(self, response_data: Dict[str, Any]) -> Dict[str, Any]:
        """从 API 响应中提取 assistant 消息对象"""
        choices = response_data.get("choices", [])
        if not choices:
            return {"role": "assistant", "content": "(LLM returned empty choices)"}
        return choices[0].get("message", {})

    def has_tool_calls(self, message: Dict[str, Any]) -> bool:
        """判断 assistant 消息是否包含 tool_calls"""
        return bool(message.get("tool_calls"))

    def extract_tool_calls(self, message: Dict[str, Any]) -> List[Dict[str, Any]]:
        """提取结构化 tool_calls 列表"""
        return message.get("tool_calls", [])


class MultiLLMManager:
    """多 LLM 管理器：从环境变量加载多个模型配置，支持动态切换"""

    def __init__(self):
        self.models: Dict[str, Dict[str, str]] = {}
        self._load_from_env()

    def _load_from_env(self):
        """从环境变量加载所有 LLM_ 前缀的配置"""
        idx = 1
        while True:
            name = os.getenv(f"LLM_{idx}_NAME")
            url = os.getenv(f"LLM_{idx}_URL")
            key = os.getenv(f"LLM_{idx}_KEY")
            model = os.getenv(f"LLM_{idx}_MODEL")
            if not all([name, url, key, model]):
                break
            self.models[str(idx)] = {
                "id": str(idx),
                "name": name,
                "url": url,
                "key": key,
                "model": model,
            }
            idx += 1

        if not self.models:
            # 兼容旧版单模型配置
            url = os.getenv("LLM_API_URL")
            key = os.getenv("LLM_API_KEY")
            model = os.getenv("LLM_MODEL")
            if url and key and model:
                self.models["1"] = {
                    "id": "1",
                    "name": "Default",
                    "url": url,
                    "key": key,
                    "model": model,
                }

        logger.info(f"[MultiLLM] Loaded {len(self.models)} models: {list(self.models.keys())}")

    def get_model_list(self) -> List[Dict[str, str]]:
        """返回模型列表（不含密钥）"""
        return [
            {"id": m["id"], "name": m["name"], "model": m["model"]}
            for m in self.models.values()
        ]

    def create_client(self, model_id: Optional[str] = None) -> LLMClient:
        """根据模型 ID 创建 LLMClient，不传则使用默认模型"""
        if not model_id:
            model_id = os.getenv("DEFAULT_LLM", "1")

        if model_id not in self.models:
            available = list(self.models.keys())
            raise ValueError(f"Model {model_id} not found. Available: {available}")

        config = self.models[model_id]
        return LLMClient(
            api_url=config["url"],
            api_key=config["key"],
            model=config["model"],
        )
