# ==========================================
# Skill: Web Fetcher - Read and extract content from web pages
# Fetches URL content and extracts clean text
# ==========================================

import re
import logging

import httpx

logger = logging.getLogger("nascortex.skill.web_fetcher")

SKILL_NAME = "fetch_webpage"

SKILL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "fetch_webpage",
        "description": "Fetch a web page URL and extract its main text content. Removes HTML tags, scripts, and navigation elements. Returns clean readable text.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The URL to fetch (must start with http:// or https://)"
                },
                "max_length": {
                    "type": "integer",
                    "description": "Maximum characters to return (default: 5000)",
                    "default": 5000
                }
            },
            "required": ["url"],
        },
    },
}


def _clean_html(html: str) -> str:
    """Remove HTML tags, scripts, styles, and clean up whitespace"""
    # Remove scripts and styles
    text = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE)
    # Remove HTML tags
    text = re.sub(r"<[^>]+>", " ", text)
    # Remove HTML entities
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    text = re.sub(r"&quot;", '"', text)
    text = re.sub(r"&#\d+;", "", text)
    # Clean whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _extract_title(html: str) -> str:
    """Extract page title from HTML"""
    match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    if match:
        return match.group(1).strip()
    return "Unknown"


def execute(url: str, max_length: int = 5000) -> dict:
    """
    Fetch a web page and return its main text content.
    """
    # Validate URL
    if not url.startswith(("http://", "https://")):
        return {"success": False, "error": "URL must start with http:// or https://"}

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }

        with httpx.Client(timeout=30.0, verify=False, follow_redirects=True) as client:
            resp = client.get(url, headers=headers)
            resp.raise_for_status()

        html = resp.text
        title = _extract_title(html)
        text = _clean_html(html)

        # Truncate if needed
        truncated = False
        if len(text) > max_length:
            text = text[:max_length] + "\n\n[... content truncated ...]"
            truncated = True

        return {
            "success": True,
            "url": url,
            "title": title,
            "content": text,
            "length": len(text),
            "truncated": truncated,
            "status_code": resp.status_code,
        }

    except httpx.TimeoutException:
        return {"success": False, "error": "Request timed out (30s). The website may be too slow or blocking requests."}
    except httpx.ConnectError:
        return {"success": False, "error": f"Cannot connect to {url}. Check if the URL is correct and accessible."}
    except Exception as e:
        logger.exception("Web fetcher error")
        return {"success": False, "error": str(e)}
