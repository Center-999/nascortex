# ==========================================
# database.py
# SQLite 会话持久化存储（支持会话绑定模型）
# ==========================================

import sqlite3
import json
import time
import os
from typing import List, Dict, Optional, Any
from pathlib import Path


class ConversationDB:
    """SQLite 对话历史持久化数据库"""

    def __init__(self, db_path: str):
        self.db_path = db_path
        # 确保目录存在
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """初始化数据表（支持增量迁移）"""
        with self._get_conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    title TEXT DEFAULT '新会话',
                    created_at REAL DEFAULT (unixepoch()),
                    updated_at REAL DEFAULT (unixepoch())
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    tool_calls TEXT,
                    tool_result TEXT,
                    created_at REAL DEFAULT (unixepoch()),
                    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_messages_session
                ON messages(session_id, created_at)
                """
            )
            # ---- 增量迁移：添加 model_id 字段 ----
            try:
                conn.execute("SELECT model_id FROM sessions LIMIT 1")
            except sqlite3.OperationalError:
                conn.execute("ALTER TABLE sessions ADD COLUMN model_id TEXT")

            conn.commit()

    def create_session(self, session_id: str, title: str = "新会话", model_id: str = None) -> None:
        """创建新会话（可选绑定模型）"""
        with self._get_conn() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO sessions (session_id, title, model_id, updated_at) VALUES (?, ?, ?, ?)",
                (session_id, title, model_id, time.time()),
            )
            conn.commit()

    def list_sessions(self, limit: int = 50) -> List[Dict[str, Any]]:
        """列出所有会话（按更新时间倒序）"""
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT session_id, title, model_id, created_at, updated_at FROM sessions ORDER BY updated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """获取单个会话信息"""
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT session_id, title, model_id, created_at, updated_at FROM sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        return dict(row) if row else None

    def get_session_messages(self, session_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        """获取指定会话的消息历史"""
        with self._get_conn() as conn:
            rows = conn.execute(
                """
                SELECT role, content, tool_calls, tool_result, created_at
                FROM messages
                WHERE session_id = ?
                ORDER BY created_at ASC
                LIMIT ?
                """,
                (session_id, limit),
            ).fetchall()
        messages = []
        for row in rows:
            msg = {
                "role": row["role"],
                "content": row["content"],
            }
            if row["tool_calls"]:
                msg["tool_calls"] = json.loads(row["tool_calls"])
            if row["tool_result"]:
                msg["tool_result"] = json.loads(row["tool_result"])
            messages.append(msg)
        return messages

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        tool_calls: Optional[List[Dict]] = None,
        tool_result: Optional[Dict] = None,
    ) -> None:
        """添加单条消息，并更新会话时间戳"""
        with self._get_conn() as conn:
            conn.execute(
                """
                INSERT INTO messages (session_id, role, content, tool_calls, tool_result, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    role,
                    content,
                    json.dumps(tool_calls, ensure_ascii=False) if tool_calls else None,
                    json.dumps(tool_result, ensure_ascii=False) if tool_result else None,
                    time.time(),
                ),
            )
            # 更新会话时间戳
            conn.execute(
                "UPDATE sessions SET updated_at = ? WHERE session_id = ?",
                (time.time(), session_id),
            )
            conn.commit()

    def update_session_title(self, session_id: str, title: str) -> None:
        """更新会话标题"""
        with self._get_conn() as conn:
            conn.execute(
                "UPDATE sessions SET title = ? WHERE session_id = ?",
                (title, session_id),
            )
            conn.commit()

    def update_session_model(self, session_id: str, model_id: str) -> None:
        """更新会话绑定的模型"""
        with self._get_conn() as conn:
            conn.execute(
                "UPDATE sessions SET model_id = ? WHERE session_id = ?",
                (model_id, session_id),
            )
            conn.commit()

    def delete_session(self, session_id: str) -> None:
        """删除会话及其所有消息"""
        with self._get_conn() as conn:
            conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
            conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
            conn.commit()

    def rename_session_auto(self, session_id: str, first_user_message: str) -> None:
        """根据第一条用户消息自动生成会话标题（取前20字）"""
        title = first_user_message.strip()[:20]
        if len(first_user_message.strip()) > 20:
            title += "..."
        if title:
            self.update_session_title(session_id, title)
