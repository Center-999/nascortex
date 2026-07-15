# ==========================================
# Skill: Image Generator - Generate images from text prompts
# Uses SiliconFlow or other image generation API
# ==========================================

import os
import json
import logging
import base64

import httpx

logger = logging.getLogger("nascortex.skill.image_generator")

SKILL_NAME = "generate_image"

SKILL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "generate_image",
        "description": "Generate an image from a text description using AI. The image is saved to the workspace. Supports various styles like photorealistic, illustration, anime, etc.",
        "parameters": {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "Detailed text description of the image to generate. Be specific about style, content, lighting, and composition."
                },
                "output_path": {
                    "type": "string",
                    "description": "Where to save the image (absolute path, e.g. /workspace/01_projects/my_image.png). Default: /workspace/00_inbox/generated_image.png",
                    "default": "/workspace/00_inbox/generated_image.png"
                },
                "size": {
                    "type": "string",
                    "description": "Image size. Options: 512x512, 768x768, 1024x1024. Default: 1024x1024",
                    "default": "1024x1024"
                }
            },
            "required": ["prompt"],
        },
    },
}


def _load_api_config():
    """Load API config for image generation (SiliconFlow)"""
    base_url = os.getenv("LLM_2_BASE_URL", "")
    api_key = os.getenv("LLM_2_API_KEY", "")
    return base_url.rstrip("/"), api_key


def execute(prompt: str, output_path: str = "/workspace/00_inbox/generated_image.png", size: str = "1024x1024") -> dict:
    """
    Generate an image from text prompt.
    Uses SiliconFlow's image generation API (Flux model).
    """
    # Ensure output directory exists
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    # Add file extension if missing
    if not output_path.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        output_path += ".png"

    try:
        base_url, api_key = _load_api_config()

        if not api_key:
            return {"success": False, "error": "No API key configured. Set LLM_2_API_KEY in .env (SiliconFlow recommended)."}

        # SiliconFlow image generation API
        url = f"{base_url}/images/generations"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "stabilityai/stable-diffusion-3-medium",
            "prompt": prompt,
            "image_size": size,
            "batch_size": 1,
            "num_inference_steps": 30,
        }

        with httpx.Client(timeout=120.0, verify=False) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        # Extract image data (base64)
        images = data.get("images", [])
        if not images:
            return {"success": False, "error": "No image returned from API"}

        # Save image
        img_data = base64.b64decode(images[0])
        with open(output_path, "wb") as f:
            f.write(img_data)

        file_size = os.path.getsize(output_path)

        return {
            "success": True,
            "prompt": prompt,
            "output_path": output_path,
            "file_size": file_size,
            "size": size,
            "note": "Image generated using Stable Diffusion 3 Medium via SiliconFlow",
        }

    except httpx.TimeoutException:
        return {"success": False, "error": "Image generation timed out (120s). Try again with a simpler prompt."}
    except Exception as e:
        logger.exception("Image generator error")
        return {"success": False, "error": str(e)}
