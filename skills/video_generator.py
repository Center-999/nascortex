# ==========================================
# Skill: Video Generator - Generate video from text prompts
# Uses SiliconFlow or other video generation API
# ==========================================

import os
import json
import logging
import base64
import urllib.parse

import httpx

logger = logging.getLogger("nascortex.skill.video_generator")

SKILL_NAME = "generate_video"

SKILL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "generate_video",
        "description": "Generate a short video from a text description using AI. The video is saved to the workspace. Video generation takes 1-3 minutes.",
        "parameters": {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "Detailed text description of the video to generate. Describe scene, motion, style, and duration."
                },
                "output_path": {
                    "type": "string",
                    "description": "Where to save the video (absolute path). Default: /workspace/00_inbox/generated_video.mp4",
                    "default": "/workspace/00_inbox/generated_video.mp4"
                },
                "duration": {
                    "type": "string",
                    "description": "Video duration. Options: 5s (default). Some APIs may support longer.",
                    "default": "5"
                }
            },
            "required": ["prompt"],
        },
    },
}


def _load_api_config():
    """Load API config for video generation"""
    base_url = os.getenv("LLM_2_BASE_URL", "")
    api_key = os.getenv("LLM_2_API_KEY", "")
    return base_url.rstrip("/"), api_key


def execute(prompt: str, output_path: str = "/workspace/00_inbox/generated_video.mp4", duration: str = "5") -> dict:
    """
    Generate a video from text prompt.
    Currently uses SiliconFlow's video generation API if available.
    Falls back to providing a guided workflow if API not available.
    """
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    if not output_path.lower().endswith((".mp4", ".webm", ".avi")):
        output_path += ".mp4"

    try:
        base_url, api_key = _load_api_config()

        if not api_key:
            return {
                "success": False,
                "error": "No API key configured. Set LLM_2_API_KEY in .env.",
                "suggestion": "Video generation requires a compatible API. SiliconFlow may support video generation models. Check their API docs for available video models.",
                "alternative": "You can use web-based video generation tools like Runway, Pika, or Kling AI and save results to your workspace.",
            }

        # Try SiliconFlow video generation endpoint
        url = f"{base_url}/video/generations"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "wanx-v2.1-t2v-turbo",
            "prompt": prompt,
        }

        with httpx.Client(timeout=300.0, verify=False) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        # Extract video URL or base64 data
        video_url = data.get("data", {}).get("url", "")
        video_b64 = data.get("data", {}).get("b64_json", "")

        if video_url:
            # Download video from URL
            video_resp = httpx.get(video_url, timeout=120.0, verify=False)
            with open(output_path, "wb") as f:
                f.write(video_resp.content)
        elif video_b64:
            with open(output_path, "wb") as f:
                f.write(base64.b64decode(video_b64))
        else:
            return {"success": False, "error": f"Unexpected API response: {json.dumps(data)[:500]}"}

        file_size = os.path.getsize(output_path)

        return {
            "success": True,
            "prompt": prompt,
            "output_path": output_path,
            "file_size": file_size,
            "duration": f"{duration}s",
            "note": "Video generated via API",
        }

    except httpx.TimeoutException:
        return {"success": False, "error": "Video generation timed out (5min). Video generation typically takes 1-3 minutes."}
    except Exception as e:
        logger.exception("Video generator error")
        return {
            "success": False,
            "error": str(e),
            "suggestion": "Video generation APIs are evolving rapidly. Check if your API provider supports video generation models.",
            "alternative": "Try web-based tools: Runway (runwayml.com), Pika (pika.art), Kling (kling.kuaishou.com)",
        }
