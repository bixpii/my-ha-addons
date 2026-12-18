"""SQLite persistence, password hashing, and session management for VinaDDNS."""

import hashlib
import hmac
import secrets
import sqlite3
import threading
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple


def hash_password(password: str, salt: Optional[str] = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000
    ).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    if "$" not in stored:
        return False
    salt, expected = stored.split("$", 1)
    actual = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000
    ).hex()
    return hmac.compare_digest(actual, expected)


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Database:
    """Thread-safe SQLite store for users, sessions, DDNS hosts, and audit logs."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self.lock = threading.Lock()
        self._init_schema()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_schema(self) -> None:
        with self.lock, self._conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT NOT NULL DEFAULT '',
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'user',
                    is_active INTEGER NOT NULL DEFAULT 1,
                    max_hosts INTEGER NOT NULL DEFAULT 5,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    token TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    expires_at TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS hosts (
                    hostname TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    router_username TEXT NOT NULL,
                    router_pass_hash TEXT NOT NULL,
                    ip TEXT NOT NULL DEFAULT '',
                    last_updated TEXT DEFAULT '',
                    update_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    hostname TEXT DEFAULT '',
                    action TEXT NOT NULL,
                    ip TEXT DEFAULT '',
                    detail TEXT DEFAULT '',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                INSERT OR IGNORE INTO settings (key, value) VALUES ('allow_registration', '1');
                INSERT OR IGNORE INTO settings (key, value) VALUES ('default_max_hosts', '5');
                """
            )
            cols = {r["name"] for r in conn.execute("PRAGMA table_info(hosts)").fetchall()}
            if "router_pass_plain" not in cols:
                conn.execute("ALTER TABLE hosts ADD COLUMN router_pass_plain TEXT NOT NULL DEFAULT ''")

    def ensure_admin(self, username: str, password: str) -> None:
        with self.lock, self._conn() as conn:
            row = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
            if not row:
                conn.execute(
                    """
                    INSERT INTO users (username, email, password_hash, role, is_active, max_hosts, created_at)
                    VALUES (?, '', ?, 'admin', 1, 100, ?)
                    """,
                    (username, hash_password(password), now_str()),
                )

    def get_setting(self, key: str, default: str = "") -> str:
        with self.lock, self._conn() as conn:
            row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
            return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self.lock, self._conn() as conn:
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, value),
            )

    def create_user(self, username: str, email: str, password: str, role: str = "user") -> Tuple[bool, str]:
        uname = username.strip().lower()
        if len(uname) < 3 or not uname.replace("_", "").replace("-", "").isalnum():
            return False, "Username phải từ 3 ký tự (chữ, số, _ hoặc -)."
        if len(password) < 6:
            return False, "Mật khẩu phải có ít nhất 6 ký tự."
        max_hosts = int(self.get_setting("default_max_hosts", "5"))
        with self.lock, self._conn() as conn:
            exists = conn.execute("SELECT id FROM users WHERE username = ?", (uname,)).fetchone()
            if exists:
                return False, "Username đã tồn tại."
            conn.execute(
                """
                INSERT INTO users (username, email, password_hash, role, is_active, max_hosts, created_at)
                VALUES (?, ?, ?, ?, 1, ?, ?)
                """,
                (uname, email.strip(), hash_password(password), role, max_hosts, now_str()),
            )
            return True, "Đăng ký thành công."

    def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        uname = username.strip().lower()
        with self.lock, self._conn() as conn:
            row = conn.execute("SELECT * FROM users WHERE username = ?", (uname,)).fetchone()
            if not row or not row["is_active"]:
                return None
            if not verify_password(password, row["password_hash"]):
                return None
            return dict(row)

    def create_session(self, user_id: int, days: int = 7) -> str:
        token = secrets.token_urlsafe(32)
        exp = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        with self.lock, self._conn() as conn:
            conn.execute(
                "INSERT INTO sessions (token, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
                (token, user_id, exp, now_str()),
            )
        return token

    def get_user_by_session(self, token: str) -> Optional[Dict[str, Any]]:
        if not token:
            return None
        with self.lock, self._conn() as conn:
            row = conn.execute(
                """
                SELECT u.id, u.username, u.email, u.role, u.is_active, u.max_hosts, s.expires_at
                FROM sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.token = ?
                """,
                (token,),
            ).fetchone()
            if not row or not row["is_active"]:
                return None
            if row["expires_at"] < now_str():
                conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
                return None
            return dict(row)

    def delete_session(self, token: str) -> None:
        with self.lock, self._conn() as conn:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))

    def list_users(self) -> List[Dict[str, Any]]:
        with self.lock, self._conn() as conn:
            rows = conn.execute(
                """
                SELECT u.id, u.username, u.email, u.role, u.is_active, u.max_hosts, u.created_at,
                       COUNT(h.hostname) AS host_count
                FROM users u
                LEFT JOIN hosts h ON h.user_id = u.id
                GROUP BY u.id
                ORDER BY u.id ASC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def update_user_admin(self, user_id: int, is_active: int, max_hosts: int) -> None:
        with self.lock, self._conn() as conn:
            conn.execute(
                "UPDATE users SET is_active = ?, max_hosts = ? WHERE id = ?",
                (1 if is_active else 0, max(1, max_hosts), user_id),
            )

    def delete_user(self, user_id: int) -> None:
        with self.lock, self._conn() as conn:
            conn.execute("DELETE FROM users WHERE id = ? AND role != 'admin'", (user_id,))

    def create_or_update_host(
        self,
        user_id: int,
        hostname: str,
        router_username: str,
        router_password: str,
        is_admin: bool = False,
        max_hosts: int = 5,
    ) -> Tuple[bool, str]:
        host = hostname.strip().lower().rstrip(".")
        if not host or "." not in host:
            return False, "Hostname không hợp lệ."
        if not router_username.strip() or not router_password:
            return False, "Thiếu username hoặc password cho router."
        with self.lock, self._conn() as conn:
            existing = conn.execute("SELECT user_id FROM hosts WHERE hostname = ?", (host,)).fetchone()
            if existing:
                if existing["user_id"] != user_id and not is_admin:
                    return False, "Hostname này đã thuộc về người dùng khác."
                conn.execute(
                    "UPDATE hosts SET router_username = ?, router_pass_hash = ?, router_pass_plain = ? WHERE hostname = ?",
                    (router_username.strip(), hash_password(router_password), router_password, host),
                )
                return True, "Đã cập nhật thông tin router cho hostname."

            count = conn.execute("SELECT COUNT(*) FROM hosts WHERE user_id = ?", (user_id,)).fetchone()[0]
            if not is_admin and count >= max_hosts:
                return False, f"Bạn đã đạt giới hạn tối đa {max_hosts} hostname."
            conn.execute(
                """
                INSERT INTO hosts (hostname, user_id, router_username, router_pass_hash, router_pass_plain, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (host, user_id, router_username.strip(), hash_password(router_password), router_password, now_str()),
            )
            return True, "Đã tạo hostname mới."

    def delete_host(self, hostname: str, user_id: int, is_admin: bool = False) -> bool:
        host = hostname.strip().lower().rstrip(".")
        with self.lock, self._conn() as conn:
            if is_admin:
                cur = conn.execute("DELETE FROM hosts WHERE hostname = ?", (host,))
            else:
                cur = conn.execute("DELETE FROM hosts WHERE hostname = ? AND user_id = ?", (host, user_id))
            return cur.rowcount > 0

    def list_hosts(self, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        with self.lock, self._conn() as conn:
            if user_id is None:
                rows = conn.execute(
                    """
                    SELECT h.hostname, h.router_username, h.router_pass_plain, h.ip,
                           h.last_updated, h.update_count, h.created_at, u.username AS owner
                    FROM hosts h
                    JOIN users u ON u.id = h.user_id
                    ORDER BY h.hostname ASC
                    """
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT h.hostname, h.router_username, h.router_pass_plain, h.ip,
                           h.last_updated, h.update_count, h.created_at, u.username AS owner
                    FROM hosts h
                    JOIN users u ON u.id = h.user_id
                    WHERE h.user_id = ?
                    ORDER BY h.hostname ASC
                    """,
                    (user_id,),
                ).fetchall()
            return [dict(r) for r in rows]

    def get_ip(self, hostname: str) -> Optional[str]:
        host = hostname.strip().lower().rstrip(".")
        with self.lock, self._conn() as conn:
            row = conn.execute("SELECT ip FROM hosts WHERE hostname = ?", (host,)).fetchone()
            return row["ip"] if row and row["ip"] else None

    def update_ip(self, hostname: str, router_username: str, router_password: str, new_ip: str) -> str:
        host = hostname.strip().lower().rstrip(".")
        ts = now_str()
        with self.lock, self._conn() as conn:
            row = conn.execute(
                """
                SELECT h.*, u.is_active AS owner_active
                FROM hosts h JOIN users u ON u.id = h.user_id
                WHERE h.hostname = ?
                """,
                (host,),
            ).fetchone()
            if not row:
                conn.execute(
                    "INSERT INTO audit_logs (user_id, hostname, action, ip, detail, created_at) VALUES (NULL, ?, 'ddns_update', ?, 'nohost', ?)",
                    (host, new_ip, ts),
                )
                return "nohost"
            if not row["owner_active"] or row["router_username"] != router_username or not verify_password(router_password, row["router_pass_hash"]):
                conn.execute(
                    "INSERT INTO audit_logs (user_id, hostname, action, ip, detail, created_at) VALUES (?, ?, 'ddns_update', ?, 'badauth', ?)",
                    (row["user_id"], host, new_ip, ts),
                )
                return "badauth"
            status = f"nochg {new_ip}" if row["ip"] == new_ip else f"good {new_ip}"
            conn.execute(
                "UPDATE hosts SET ip = ?, last_updated = ?, update_count = update_count + 1 WHERE hostname = ?",
                (new_ip, ts, host),
            )
            conn.execute(
                "INSERT INTO audit_logs (user_id, hostname, action, ip, detail, created_at) VALUES (?, ?, 'ddns_update', ?, ?, ?)",
                (row["user_id"], host, new_ip, status, ts),
            )
            return status

    def add_audit(self, user_id: Optional[int], hostname: str, action: str, ip: str, detail: str) -> None:
        with self.lock, self._conn() as conn:
            conn.execute(
                "INSERT INTO audit_logs (user_id, hostname, action, ip, detail, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, hostname, action, ip, detail, now_str()),
            )

    def list_audit_logs(self, user_id: Optional[int] = None, limit: int = 50) -> List[Dict[str, Any]]:
        with self.lock, self._conn() as conn:
            if user_id is None:
                rows = conn.execute(
                    "SELECT hostname, action, ip, detail, created_at FROM audit_logs ORDER BY id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT hostname, action, ip, detail, created_at FROM audit_logs WHERE user_id = ? ORDER BY id DESC LIMIT ?",
                    (user_id, limit),
                ).fetchall()
            return [dict(r) for r in rows]
