# ==========================================
# skill_loader.py
# 动态 Skill 加载器
# 自动扫描 skills/ 目录，加载用户自定义工具
# ==========================================

import os
import sys
import importlib
import importlib.util
import logging
from typing import Dict, Any, List
from pathlib import Path

logger = logging.getLogger("nascortex.skills")

SKILLS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skills")


def load_skill_from_file(filepath: str) -> Dict[str, Any]:
    """从单个 .py 文件加载 Skill"""
    spec = importlib.util.spec_from_file_location("skill_module", filepath)
    if not spec or not spec.loader:
        return {}

    module = importlib.util.module_from_spec(spec)
    sys.modules["skill_module"] = module
    spec.loader.exec_module(module)

    # 检查必需的属性
    if not hasattr(module, "SKILL_NAME"):
        logger.warning(f"[SkillLoader] {filepath} 缺少 SKILL_NAME，跳过")
        return {}
    if not hasattr(module, "SKILL_SCHEMA"):
        logger.warning(f"[SkillLoader] {filepath} 缺少 SKILL_SCHEMA，跳过")
        return {}
    if not hasattr(module, "execute"):
        logger.warning(f"[SkillLoader] {filepath} 缺少 execute() 函数，跳过")
        return {}

    return {
        "name": getattr(module, "SKILL_NAME"),
        "schema": getattr(module, "SKILL_SCHEMA"),
        "execute": getattr(module, "execute"),
        "source_file": os.path.basename(filepath),
    }


def load_all_skills() -> Dict[str, Dict[str, Any]]:
    """
    扫描 skills/ 目录，加载所有有效的 Skill。
    返回: {skill_name: {name, schema, execute, source_file}}
    """
    skills = {}
    if not os.path.exists(SKILLS_DIR):
        os.makedirs(SKILLS_DIR, exist_ok=True)
        return skills

    for filename in sorted(os.listdir(SKILLS_DIR)):
        if not filename.endswith(".py") or filename.startswith("_"):
            continue

        filepath = os.path.join(SKILLS_DIR, filename)
        try:
            skill = load_skill_from_file(filepath)
            if skill:
                skills[skill["name"]] = skill
                logger.info(f"[SkillLoader] 已加载 Skill: {skill['name']} ({filename})")
        except Exception as e:
            logger.error(f"[SkillLoader] 加载 {filename} 失败: {e}")

    return skills


def get_skill_schemas(skills: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """提取所有 Skill 的 OpenAI schema 列表"""
    return [skill["schema"] for skill in skills.values()]


def execute_skill(skills: Dict[str, Dict[str, Any]], skill_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """执行指定 Skill"""
    if skill_name not in skills:
        return {"success": False, "error": f"未知 Skill: {skill_name}"}

    skill = skills[skill_name]
    try:
        return skill["execute"](**arguments)
    except Exception as e:
        logger.exception(f"Skill {skill_name} 执行异常")
        return {"success": False, "error": f"Skill 执行异常: {e}"}


def get_skill_list(skills: Dict[str, Dict[str, Any]]) -> List[Dict[str, str]]:
    """返回 Skill 列表（不含 execute 函数，用于前端展示）"""
    return [
        {
            "name": s["name"],
            "source_file": s["source_file"],
            "description": s["schema"].get("function", {}).get("description", ""),
        }
        for s in skills.values()
    ]
