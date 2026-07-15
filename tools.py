# ==========================================
# tools.py
# NAS 文件操作工具集 + 强制路径安全校验 + 自动备份 + 语法检查 + 回滚
# ==========================================

import os
import shutil
import subprocess
import logging
import glob
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime

logger = logging.getLogger("nascortex.tools")

# ---- 安全边界配置 ----
WORKSPACE_ROOT = os.getenv("WORKSPACE_ROOT", "/workspace")


class PathSecurityError(Exception):
    """路径安全校验失败异常"""
    pass


def _resolve_safe_path(user_path: str) -> Path:
    """
    安全路径解析：
    1. 拦截 ../ 路径逃逸
    2. 限制在 WORKSPACE_ROOT 范围内
    3. 返回绝对 Path 对象
    """
    # 统一替换反斜杠，去除空字符
    cleaned = user_path.replace("\\", "/").replace("\x00", "")

    # 直接拦截包含 .. 的路径片段
    parts = cleaned.split("/")
    if ".." in parts:
        raise PathSecurityError(f"非法路径（包含 .. 逃逸）: {user_path}")

    # 基于 WORKSPACE_ROOT 解析绝对路径
    base = Path(WORKSPACE_ROOT).resolve()
    target = (base / cleaned).resolve()

    # 二次确认 target 在 base 之下
    try:
        target.relative_to(base)
    except ValueError:
        raise PathSecurityError(f"路径超出允许范围: {user_path}")

    return target


def _ensure_backup_dir() -> Path:
    """确保备份目录存在"""
    backup_dir = Path(WORKSPACE_ROOT) / ".backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    return backup_dir


def _relative_path(full_path: Path) -> str:
    """返回相对于 WORKSPACE_ROOT 的路径字符串"""
    return str(full_path.relative_to(Path(WORKSPACE_ROOT).resolve()))


# ==========================================
# 工具函数实现
# ==========================================

def tool_list_dir(directory: str = ".") -> Dict[str, Any]:
    """列出指定目录的内容"""
    try:
        target = _resolve_safe_path(directory)
        if not target.exists():
            return {"success": False, "error": f"目录不存在: {directory}"}
        if not target.is_dir():
            return {"success": False, "error": f"不是目录: {directory}"}

        items: List[Dict[str, Any]] = []
        for entry in sorted(target.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
            stat = entry.stat()
            items.append({
                "name": entry.name,
                "type": "directory" if entry.is_dir() else "file",
                "size": stat.st_size if entry.is_file() else None,
                "modified": stat.st_mtime,
            })

        return {"success": True, "path": _relative_path(target), "items": items}
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("list_dir 失败")
        return {"success": False, "error": f"内部错误: {e}"}


def tool_read_file(file_path: str) -> Dict[str, Any]:
    """读取文本文件内容"""
    try:
        target = _resolve_safe_path(file_path)
        if not target.exists():
            return {"success": False, "error": f"文件不存在: {file_path}"}
        if not target.is_file():
            return {"success": False, "error": f"不是文件: {file_path}"}

        # 限制读取大小：最大 1MB
        max_size = 1 * 1024 * 1024
        size = target.stat().st_size
        if size > max_size:
            return {"success": False, "error": f"文件过大 ({size} bytes)，超过 1MB 限制"}

        content = target.read_text(encoding="utf-8", errors="replace")
        return {"success": True, "path": _relative_path(target), "content": content, "size": size}
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("read_file 失败")
        return {"success": False, "error": f"内部错误: {e}"}


def tool_mkdir(directory: str) -> Dict[str, Any]:
    """创建文件夹（支持多级）"""
    try:
        target = _resolve_safe_path(directory)
        if target.exists():
            return {"success": False, "error": f"目录已存在: {directory}"}

        target.mkdir(parents=True, exist_ok=False)
        return {"success": True, "path": _relative_path(target)}
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("mkdir 失败")
        return {"success": False, "error": f"内部错误: {e}"}


def tool_write_file(file_path: str, content: str) -> Dict[str, Any]:
    """写入/覆盖文本文件（自动备份 + Python语法检查 + 失败自动回滚）"""
    try:
        target = _resolve_safe_path(file_path)
        backup_info = None

        # ---- 自动备份（如果文件已存在）----
        if target.exists() and target.is_file():
            backup_dir = _ensure_backup_dir()
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"{target.name}.{timestamp}"
            backup_path = backup_dir / backup_name
            shutil.copy2(str(target), str(backup_path))
            backup_info = _relative_path(backup_path)
            logger.info(f"[AutoBackup] {file_path} -> {backup_info}")

        # 确保父目录存在
        target.parent.mkdir(parents=True, exist_ok=True)

        # ---- 写入内容 ----
        target.write_text(content, encoding="utf-8")
        logger.info(f"[WriteFile] 已写入: {file_path}")

        # ---- Python 文件语法检查 ----
        if target.suffix == ".py":
            logger.info(f"[SyntaxCheck] 正在检查: {file_path}")
            try:
                result = subprocess.run(
                    ["python", "-m", "py_compile", str(target)],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                if result.returncode != 0:
                    # 语法错误，自动回滚
                    logger.error(f"[SyntaxCheck] 语法错误，自动回滚: {file_path}")
                    if backup_info:
                        backup_full = Path(WORKSPACE_ROOT) / backup_info
                        shutil.copy2(str(backup_full), str(target))
                        return {
                            "success": False,
                            "error": f"Python 语法错误，已自动回滚到备份。错误详情:\n{result.stderr}",
                            "backup": backup_info,
                            "rolled_back": True,
                        }
                    else:
                        return {
                            "success": False,
                            "error": f"Python 语法错误（无备份可回滚）。错误详情:\n{result.stderr}",
                        }
                else:
                    logger.info(f"[SyntaxCheck] 通过: {file_path}")
            except Exception as e:
                return {
                    "success": False,
                    "error": f"语法检查执行失败: {e}",
                }

        return {
            "success": True,
            "path": _relative_path(target),
            "bytes_written": len(content.encode("utf-8")),
            "backup": backup_info,
        }
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("write_file 失败")
        return {"success": False, "error": f"内部错误: {e}"}


def tool_move_file(source: str, destination: str) -> Dict[str, Any]:
    """移动或重命名文件/文件夹"""
    try:
        src = _resolve_safe_path(source)
        dst = _resolve_safe_path(destination)

        if not src.exists():
            return {"success": False, "error": f"源文件不存在: {source}"}

        # 如果目标父目录不存在，自动创建
        dst.parent.mkdir(parents=True, exist_ok=True)

        shutil.move(str(src), str(dst))
        return {
            "success": True,
            "source": _relative_path(src),
            "destination": _relative_path(dst),
        }
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("move_file 失败")
        return {"success": False, "error": f"内部错误: {e}"}


def tool_backup_file(file_path: str) -> Dict[str, Any]:
    """手动备份指定文件"""
    try:
        target = _resolve_safe_path(file_path)
        if not target.exists():
            return {"success": False, "error": f"文件不存在: {file_path}"}
        if not target.is_file():
            return {"success": False, "error": f"不是文件: {file_path}"}

        backup_dir = _ensure_backup_dir()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{target.name}.{timestamp}"
        backup_path = backup_dir / backup_name

        shutil.copy2(str(target), str(backup_path))
        return {
            "success": True,
            "original": _relative_path(target),
            "backup": _relative_path(backup_path),
            "timestamp": timestamp,
        }
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("backup_file 失败")
        return {"success": False, "error": f"内部错误: {e}"}


def tool_restore_backup(file_path: str, backup_timestamp: Optional[str] = None) -> Dict[str, Any]:
    """从备份恢复文件。不传 backup_timestamp 则恢复最近的一个备份"""
    try:
        target = _resolve_safe_path(file_path)
        backup_dir = _ensure_backup_dir()

        if backup_timestamp:
            backup_name = f"{target.name}.{backup_timestamp}"
            backup_path = backup_dir / backup_name
            if not backup_path.exists():
                return {"success": False, "error": f"指定备份不存在: {backup_name}"}
        else:
            # 查找最近的一个备份
            pattern = str(backup_dir / f"{target.name}.*")
            backups = sorted(glob.glob(pattern), key=os.path.getmtime, reverse=True)
            if not backups:
                return {"success": False, "error": f"没有找到 {target.name} 的备份"}
            backup_path = Path(backups[0])

        shutil.copy2(str(backup_path), str(target))
        return {
            "success": True,
            "restored_from": _relative_path(backup_path),
            "target": _relative_path(target),
        }
    except PathSecurityError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("restore_backup 失败")
        return {"success": False, "error": f"内部错误: {e}"}


# ==========================================
# 工具注册表与 schema 定义
# ==========================================

TOOLS_REGISTRY = {
    "list_dir": tool_list_dir,
    "read_file": tool_read_file,
    "mkdir": tool_mkdir,
    "write_file": tool_write_file,
    "move_file": tool_move_file,
    "backup_file": tool_backup_file,
    "restore_backup": tool_restore_backup,
}

# OpenAI 格式的 tools schema（用于传入 LLM）
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "list_dir",
            "description": "列出指定目录下的文件和子目录",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "目录路径，相对于 /workspace，例如 \"docs\" 或 \"projects/myapp\""
                    }
                },
                "required": ["directory"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取文本文件的内容",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "文件路径，相对于 /workspace，例如 \"notes.txt\""
                    }
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mkdir",
            "description": "创建新文件夹（支持多级创建）",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "要创建的目录路径，相对于 /workspace"
                    }
                },
                "required": ["directory"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "写入或覆盖文本文件内容。对于已存在的文件会自动备份；如果是 .py 文件，写入后会自动进行 Python 语法检查，语法错误会自动回滚到备份",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "文件路径，相对于 /workspace"
                    },
                    "content": {
                        "type": "string",
                        "description": "要写入的文本内容"
                    }
                },
                "required": ["file_path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "move_file",
            "description": "移动或重命名文件/文件夹",
            "parameters": {
                "type": "object",
                "properties": {
                    "source": {
                        "type": "string",
                        "description": "源文件/目录路径"
                    },
                    "destination": {
                        "type": "string",
                        "description": "目标路径"
                    }
                },
                "required": ["source", "destination"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "backup_file",
            "description": "手动备份一个文件到 /workspace/.backups/ 目录",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "要备份的文件路径，相对于 /workspace"
                    }
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "restore_backup",
            "description": "从备份恢复文件。如果不指定 backup_timestamp，则恢复最近的一个备份",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "要恢复的文件路径，相对于 /workspace"
                    },
                    "backup_timestamp": {
                        "type": "string",
                        "description": "备份时间戳，格式为 YYYYMMDD_HHMMSS。不填则恢复最近备份"
                    }
                },
                "required": ["file_path"],
            },
        },
    },
]


# ==========================================
# 动态 Skill 集成
# ==========================================

# 延迟导入，避免循环依赖
_dynamic_skills = None
_dynamic_schemas = None


def _load_dynamic_skills():
    """加载 skills/ 目录下的动态 Skill"""
    global _dynamic_skills, _dynamic_schemas
    if _dynamic_skills is not None:
        return _dynamic_skills, _dynamic_schemas

    try:
        from skill_loader import load_all_skills, get_skill_schemas, execute_skill
        skills = load_all_skills()
        schemas = get_skill_schemas(skills)
        _dynamic_skills = skills
        _dynamic_schemas = schemas
        return skills, schemas
    except Exception as e:
        logger.error(f"[Skill] 加载动态 Skill 失败: {e}")
        _dynamic_skills = {}
        _dynamic_schemas = []
        return {}, []


def get_all_tools_schema() -> List[Dict[str, Any]]:
    """获取所有工具 schema（内置 + 动态 Skill）"""
    _, dynamic_schemas = _load_dynamic_skills()
    return TOOLS_SCHEMA + dynamic_schemas


def execute_tool(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """根据工具名和参数执行对应函数（内置工具 或 动态 Skill）"""
    # 先尝试内置工具
    if tool_name in TOOLS_REGISTRY:
        func = TOOLS_REGISTRY[tool_name]
        try:
            return func(**arguments)
        except Exception as e:
            logger.exception(f"工具 {tool_name} 执行异常")
            return {"success": False, "error": f"工具执行异常: {e}"}

    # 再尝试动态 Skill
    dynamic_skills, _ = _load_dynamic_skills()
    if tool_name in dynamic_skills:
        from skill_loader import execute_skill
        return execute_skill(dynamic_skills, tool_name, arguments)

    return {"success": False, "error": f"未知工具/Skill: {tool_name}"}
