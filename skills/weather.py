# ==========================================
# Skill 示例: 查询天气
# 这是一个示例 Skill，展示如何编写自定义工具
# AI 可以参考这个模板创建新的 Skill
# ==========================================

import random

SKILL_NAME = "query_weather"

SKILL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "query_weather",
        "description": "查询指定城市的天气情况（这是一个示例 Skill）",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "城市名称，例如 \"北京\"、\"上海\""
                }
            },
            "required": ["city"],
        },
    },
}


def execute(city: str) -> dict:
    """
    查询城市天气。
    实际应用中，这里应该调用真实的天气 API（如和风天气、OpenWeatherMap 等）。
    示例中返回模拟数据。
    """
    # 模拟天气数据
    conditions = ["晴", "多云", "阴", "小雨", "中雨"]
    temp = random.randint(15, 35)
    condition = random.choice(conditions)

    return {
        "success": True,
        "city": city,
        "temperature": temp,
        "condition": condition,
        "humidity": random.randint(30, 90),
        "wind": f"{random.randint(1, 5)}级",
        "note": "这是示例数据，实际使用请接入真实天气 API",
    }
