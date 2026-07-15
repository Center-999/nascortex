# ==========================================
# Skill: Image Reader - Read and understand image content
# Uses LLM vision capability (multimodal) via API
# Requires: LLM that supports image input (vision model)
# ==========================================

import os
import json
import base64
import logging

import httpx

logger = logging.getLogger("nascortex.skill.image_reader")

SKILL_NAME = "read_image"

SKILL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "read_image",
        "description": "Read an image file and understand its content using AI vision. Supports JPG, PNG, GIF, WEBP formats. Returns detailed description of what is in the image.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Path to the image file (absolute path under /workspace)"
                },
                "question": {
                    "type": "string",
                    "description": "Optional question about the image. Default: describe the image content in detail.",
                    "default": "Please describe this image in detail, including all text, objects, people, and context."
                }
            },
            "required": ["file_path"],
        },
    },
}


def _load_api_config():
    """Load LLM API config from environment variables"""
    base_url = os.getenv("LLM_1_BASE_URL", os.getenv("LLM_2_BASE_URL", ""))
    api_key = os.getenv("LLM_1_API_KEY", os.getenv("LLM_2_API_KEY", ""))
    model = os.getenv("LLM_1_MODEL", os.getenv("LLM_2_MODEL", ""))
    return base_url.rstrip("/"), api_key, model


def _encode_image(file_path: str) -> str:
    """Encode image file to base64"""
    with open(file_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def _get_mime_type(file_path: str) -> str:
    """Get MIME type based on file extension"""
    ext = file_path.lower().split(".")[-1]
    mime_map = {
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "png": "image/png",
        "gif": "image/gif",
        "webp": "image/webp",
        "bmp": "image/bmp",
    }
    return mime_map.get(ext, "image/jpeg")


def execute(file_path: str, question: str = None) -> dict:
    """
    Read an image file and use AI vision to understand its content.
    """
    if not question:
        question = "Please describe this image in detail, including all text, objects, people, and context."

    # Validate file exists
    if not os.path.isfile(file_path):
        return {"success": False, "error": f"File not found: {file_path}"}

    try:
        # Encode image
        b64_data = _encode_image(file_path)
        mime_type = _get_mime_type(file_path)

        # Load API config
        base_url, api_key, model = _load_api_config()

        if not api_key:
            return {"success": False, "error": "No API key configured. Please set LLM_1_API_KEY or LLM_2_API_KEY in .env"}

        # Call vision API
        url = f"{base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{b64_data}"
                            }
                        },
                        {
                            "type": "text",
                            "text": question
                        }
                    ]
                }
            ],
            "max_tokens": 2000,
        }

        with httpx.Client(timeout=60.0, verify=False) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        # Extract description
        content = data["choices"][0]["message"]["content"]

        return {
            "success": True,
            "file": file_path,
            "description": content,
            "model": model,
        }

    except Exception as e:
        logger.exception("Image reader error")
        return {"success": False, "error": str(e)}
