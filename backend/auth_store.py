"""SQLite persistence for accounts, sessions, and active quizzes."""

from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
import time
from pathlib import Path
from typing import Any

from backend.config import DATA_DIR


AUTH_DB = DATA_DIR / "studypilot_auth.sqlite3"
SESSION_KEY_FILE = DATA_DIR / "studypilot_session.key"
SESSION_TTL_SECONDS = 60 * 60 * 24 * 7
QUIZ_TTL_SECONDS = 60 * 60 * 12
LOGIN_FAILURE_LIMIT = 5
LOGIN_WINDOW_SECONDS = 60 * 15
LOGIN_BLOCK_SECONDS = 60 * 15


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(AUTH_DB, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_auth_store() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = _connect()
    try:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS auth_sessions (
                session_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                expires_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS auth_sessions_expiry ON auth_sessions(expires_at);
            CREATE TABLE IF NOT EXISTS quizzes (
                quiz_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                topic TEXT NOT NULL,
                questions_json TEXT NOT NULL,
                result_json TEXT,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS quizzes_user ON quizzes(user_id, created_at);
            CREATE TABLE IF NOT EXISTS login_attempts (
                client_hash TEXT PRIMARY KEY,
                attempts INTEGER NOT NULL,
                window_started_at INTEGER NOT NULL,
                blocked_until INTEGER NOT NULL
            );
            """
        )
        connection.execute("DELETE FROM auth_sessions WHERE expires_at <= ?", (int(time.time()),))
        connection.execute("DELETE FROM quizzes WHERE expires_at <= ?", (int(time.time()),))
        connection.commit()
    finally:
        connection.close()

    if not SESSION_KEY_FILE.exists():
        key = secrets.token_bytes(32)
        try:
            with SESSION_KEY_FILE.open("xb") as session_file:
                session_file.write(key)
        except FileExistsError:
            pass
        try:
            SESSION_KEY_FILE.chmod(0o600)
        except OSError:
            pass


def get_session_key() -> bytes:
    if not SESSION_KEY_FILE.exists():
        initialize_auth_store()
    return SESSION_KEY_FILE.read_bytes()


def create_user(email: str, password_hash: str, password_salt: str) -> dict[str, str]:
    user_id = secrets.token_hex(16)
    connection = _connect()
    try:
        connection.execute(
            "INSERT INTO users(user_id,email,password_hash,password_salt,created_at) VALUES(?,?,?,?,?)",
            (user_id, email, password_hash, password_salt, int(time.time())),
        )
        connection.commit()
    finally:
        connection.close()
    return {"user_id": user_id, "email": email}


def find_user_by_email(email: str) -> sqlite3.Row | None:
    connection = _connect()
    try:
        return connection.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    finally:
        connection.close()


def create_session(user_id: str) -> tuple[str, int]:
    raw_session = secrets.token_urlsafe(32)
    expires_at = int(time.time()) + SESSION_TTL_SECONDS
    session_hash = hashlib.sha256(raw_session.encode("utf-8")).hexdigest()
    connection = _connect()
    try:
        connection.execute(
            "INSERT INTO auth_sessions(session_hash,user_id,expires_at) VALUES(?,?,?)",
            (session_hash, user_id, expires_at),
        )
        connection.commit()
    finally:
        connection.close()
    return raw_session, expires_at


def get_user_for_session(raw_session: str) -> dict[str, str] | None:
    session_hash = hashlib.sha256(raw_session.encode("utf-8")).hexdigest()
    connection = _connect()
    try:
        row = connection.execute(
            """SELECT users.user_id, users.email
               FROM auth_sessions JOIN users USING(user_id)
               WHERE auth_sessions.session_hash = ? AND auth_sessions.expires_at > ?""",
            (session_hash, int(time.time())),
        ).fetchone()
        return dict(row) if row else None
    finally:
        connection.close()


def delete_session(raw_session: str) -> None:
    session_hash = hashlib.sha256(raw_session.encode("utf-8")).hexdigest()
    connection = _connect()
    try:
        connection.execute("DELETE FROM auth_sessions WHERE session_hash = ?", (session_hash,))
        connection.commit()
    finally:
        connection.close()


def login_block_seconds(client_hash: str) -> int:
    now = int(time.time())
    connection = _connect()
    try:
        row = connection.execute(
            "SELECT blocked_until,window_started_at FROM login_attempts WHERE client_hash = ?",
            (client_hash,),
        ).fetchone()
        if not row:
            return 0
        if row["blocked_until"] > now:
            return row["blocked_until"] - now
        if now - row["window_started_at"] >= LOGIN_WINDOW_SECONDS:
            connection.execute("DELETE FROM login_attempts WHERE client_hash = ?", (client_hash,))
            connection.commit()
        return 0
    finally:
        connection.close()


def record_failed_login(client_hash: str) -> int:
    now = int(time.time())
    connection = _connect()
    try:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT attempts,window_started_at,blocked_until FROM login_attempts WHERE client_hash = ?",
            (client_hash,),
        ).fetchone()
        if row and row["blocked_until"] > now:
            connection.commit()
            return row["blocked_until"] - now
        if row and now - row["window_started_at"] < LOGIN_WINDOW_SECONDS:
            attempts = row["attempts"] + 1
            window_started_at = row["window_started_at"]
        else:
            attempts = 1
            window_started_at = now
        blocked_until = now + LOGIN_BLOCK_SECONDS if attempts >= LOGIN_FAILURE_LIMIT else 0
        connection.execute(
            """INSERT INTO login_attempts(client_hash,attempts,window_started_at,blocked_until)
               VALUES(?,?,?,?)
               ON CONFLICT(client_hash) DO UPDATE SET attempts=excluded.attempts,
                 window_started_at=excluded.window_started_at,blocked_until=excluded.blocked_until""",
            (client_hash, attempts, window_started_at, blocked_until),
        )
        connection.commit()
        return max(0, blocked_until - now)
    finally:
        connection.close()


def clear_login_attempts(client_hash: str) -> None:
    connection = _connect()
    try:
        connection.execute("DELETE FROM login_attempts WHERE client_hash = ?", (client_hash,))
        connection.commit()
    finally:
        connection.close()


def save_quiz(user_id: str, topic: str, questions: list[dict[str, Any]]) -> tuple[str, int]:
    quiz_id = secrets.token_urlsafe(18)
    created_at = int(time.time())
    expires_at = created_at + QUIZ_TTL_SECONDS
    connection = _connect()
    try:
        connection.execute(
            "INSERT INTO quizzes(quiz_id,user_id,topic,questions_json,created_at,expires_at) VALUES(?,?,?,?,?,?)",
            (quiz_id, user_id, topic, json.dumps(questions), created_at, expires_at),
        )
        connection.commit()
    finally:
        connection.close()
    return quiz_id, expires_at


def get_quiz(user_id: str, quiz_id: str) -> dict[str, Any] | None:
    connection = _connect()
    try:
        row = connection.execute(
            "SELECT * FROM quizzes WHERE quiz_id = ? AND user_id = ? AND expires_at > ?",
            (quiz_id, user_id, int(time.time())),
        ).fetchone()
        if not row:
            return None
        return {
            "quiz_id": row["quiz_id"],
            "topic": row["topic"],
            "questions": json.loads(row["questions_json"]),
            "result": json.loads(row["result_json"]) if row["result_json"] else None,
            "expires_at": row["expires_at"],
        }
    finally:
        connection.close()


def save_quiz_result(user_id: str, quiz_id: str, result: dict[str, Any]) -> bool:
    connection = _connect()
    try:
        cursor = connection.execute(
            "UPDATE quizzes SET result_json = ? WHERE quiz_id = ? AND user_id = ? AND expires_at > ? AND result_json IS NULL",
            (json.dumps(result), quiz_id, user_id, int(time.time())),
        )
        connection.commit()
        return cursor.rowcount == 1
    finally:
        connection.close()
