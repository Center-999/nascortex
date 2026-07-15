# NasCortex Skill 开发规范

## 什么是 Skill？

Skill 是 NasCortex 的动态扩展工具。每个 Skill 是一个独立的 Python 文件，放在 `skills/` 目录下，系统启动时会自动加载。

## Skill 文件结构

每个 Skill 文件必须包含以下三个要素：

```python
# 1. Skill 名称（唯一标识）
SKILL_NAME = "skill_name"

# 2. OpenAI 格式的工具描述（告诉 LLM 这个 Skill 是做什么的）
SKILL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "skill_name",
        "description": "这个 Skill 的功能描述",
        "parameters": {
            "type": "object",
            "properties": {
                "param1": {
                    "type": "string",
                    "description": "参数1的说明"
                },
                "param2": {
                    "type": "integer",
                    "description": "参数2的说明"
                }
            },
            "required": ["param1"],
        },
    },
}

# 3. 执行函数（Skill 的核心逻辑）
def execute(param1: str, param2: int = 0) -> dict:
    """
    执行 Skill。
    返回值必须是 dict，且包含 "success" 字段。
    """
    try:
        # 你的业务逻辑
        result = do_something(param1, param2)
        return {
            "success": True,
            "result": result,
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
        }
```

## 重要规则

1. **文件名**：以 `.py` 结尾，不要以 `_` 开头
2. **SKILL_NAME**：全局唯一，不能跟现有工具重名
3. **返回值**：必须是 `dict`，且包含 `"success": True/False`
4. **错误处理**：所有异常都要捕获，返回 `{"success": False, "error": "..."}`
5. **路径安全**：如果 Skill 涉及文件操作，使用 `tools.py` 中的 `_resolve_safe_path`
6. **不要导入循环依赖**：Skill 文件不要导入 `main.py`、`agent.py`

## AI 自写 Skill 的方法

AI 可以通过以下步骤创建新 Skill：

1. 读取本模板文件：`read_file("SKILL_TEMPLATE.md")`
2. 在 `skills/` 目录下创建新文件：`write_file("skills/xxx.py", "...")`
3. 系统会自动加载（Uvicorn 热重载后生效）

## 示例 Skill

参考 `skills/weather.py`（查询天气示例）。
