"""SQLite 저장소: 작업계획서, 첨부, 검토이력, 관리자."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
UPLOAD_DIR = ROOT / "uploads"
PDF_DIR = ROOT / "pdfs"
DB_PATH = DATA_DIR / "plans.db"

for _d in (DATA_DIR, UPLOAD_DIR, PDF_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _hash_pw(password: str, salt: str) -> str:
    return hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()


def _get_admin_credentials() -> tuple[str | None, str | None]:
    """환경변수 또는 Streamlit Secrets(.streamlit/secrets.toml)에서 관리자 계정을 읽습니다."""
    env_user = os.environ.get("ADMIN_USERNAME", "").strip()
    env_pw = os.environ.get("ADMIN_PASSWORD", "")
    if env_user and env_pw:
        return env_user, env_pw

    # Streamlit 실행 환경(클라우드 Secrets 포함)
    try:
        import streamlit as st

        if "admin" in st.secrets:
            u = str(st.secrets["admin"].get("username", "")).strip()
            p = str(st.secrets["admin"].get("password", ""))
            if u and p:
                return u, p
    except Exception:
        pass

    # 로컬 CLI 실행 시 .streamlit/secrets.toml 직접 읽기
    secrets_file = ROOT / ".streamlit" / "secrets.toml"
    if secrets_file.exists():
        try:
            import tomllib

            parsed = tomllib.loads(secrets_file.read_text(encoding="utf-8"))
            admin_cfg = parsed.get("admin", {})
            u = str(admin_cfg.get("username", "")).strip()
            p = str(admin_cfg.get("password", ""))
            if u and p:
                return u, p
        except Exception:
            pass

    return None, None


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            salt TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS contractors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            access_code_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_no TEXT UNIQUE NOT NULL,
            version INTEGER NOT NULL DEFAULT 1,
            parent_id INTEGER,
            status TEXT NOT NULL,
            payload TEXT NOT NULL,
            duplicate_key TEXT NOT NULL,
            pdf_path TEXT,
            contractor_name TEXT NOT NULL,
            site_name TEXT NOT NULL,
            work_date TEXT NOT NULL,
            created_at TEXT NOT NULL,
            submitted_at TEXT,
            FOREIGN KEY(parent_id) REFERENCES plans(id)
        );

        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id INTEGER NOT NULL,
            admin_username TEXT NOT NULL,
            action TEXT NOT NULL,
            comment TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES plans(id)
        );

        CREATE TABLE IF NOT EXISTS attachments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id INTEGER NOT NULL,
            kind TEXT NOT NULL,
            original_name TEXT,
            path TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES plans(id)
        );

        CREATE TABLE IF NOT EXISTS checklist_config (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            checklist_json TEXT NOT NULL,
            risks_json TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            updated_by TEXT
        );
        """
    )
    now = datetime.now().isoformat(timespec="seconds")
    # 관리자 계정은 소스코드에 저장하지 않고 Secrets 또는 환경변수에서 읽어 반영합니다.
    cur.execute("DELETE FROM admins WHERE username = ?", ("admin",))
    admin_user, admin_pw = _get_admin_credentials()
    if admin_user and admin_pw:
        row = cur.execute(
            "SELECT id, salt, password_hash FROM admins WHERE username = ?", (admin_user,)
        ).fetchone()
        if not row:
            salt = os.urandom(8).hex()
            cur.execute(
                "INSERT INTO admins (username, salt, password_hash, created_at) VALUES (?,?,?,?)",
                (admin_user, salt, _hash_pw(admin_pw, salt), now),
            )
        elif _hash_pw(admin_pw, row["salt"]) != row["password_hash"]:
            salt = os.urandom(8).hex()
            cur.execute(
                "UPDATE admins SET salt = ?, password_hash = ? WHERE id = ?",
                (salt, _hash_pw(admin_pw, salt), row["id"]),
            )
    cfg = cur.execute("SELECT id FROM checklist_config WHERE id = 1").fetchone()
    if not cfg:
        checklist = (ROOT / "config" / "checklist.json").read_text(encoding="utf-8")
        risks = (ROOT / "config" / "risks.json").read_text(encoding="utf-8")
        cur.execute(
            "INSERT INTO checklist_config (id, checklist_json, risks_json, updated_at, updated_by) VALUES (1,?,?,?,?)",
            (checklist, risks, now, "system"),
        )
    conn.commit()
    conn.close()


def load_configs() -> tuple[dict, dict]:
    conn = get_conn()
    row = conn.execute("SELECT checklist_json, risks_json FROM checklist_config WHERE id = 1").fetchone()
    conn.close()
    return json.loads(row["checklist_json"]), json.loads(row["risks_json"])


def save_configs(checklist: dict, risks: dict, updated_by: str) -> None:
    conn = get_conn()
    conn.execute(
        "UPDATE checklist_config SET checklist_json=?, risks_json=?, updated_at=?, updated_by=? WHERE id=1",
        (
            json.dumps(checklist, ensure_ascii=False, indent=2),
            json.dumps(risks, ensure_ascii=False, indent=2),
            datetime.now().isoformat(timespec="seconds"),
            updated_by,
        ),
    )
    conn.commit()
    conn.close()


def verify_admin(username: str, password: str) -> bool:
    conn = get_conn()
    row = conn.execute("SELECT salt, password_hash FROM admins WHERE username = ?", (username,)).fetchone()
    conn.close()
    if not row:
        return False
    return _hash_pw(password, row["salt"]) == row["password_hash"]


def register_or_check_contractor(name: str, access_code: str) -> tuple[bool, str]:
    """업체 비밀번호 등록 또는 확인. (True, 메시지) / (False, 오류)."""
    name = name.strip()
    if not name or not access_code:
        return False, "업체명과 비밀번호를 입력하세요."
    conn = get_conn()
    row = conn.execute("SELECT salt, access_code_hash FROM contractors WHERE name = ?", (name,)).fetchone()
    now = datetime.now().isoformat(timespec="seconds")
    if not row:
        salt = os.urandom(8).hex()
        conn.execute(
            "INSERT INTO contractors (name, access_code_hash, salt, created_at) VALUES (?,?,?,?)",
            (name, _hash_pw(access_code, salt), salt, now),
        )
        conn.commit()
        conn.close()
        return True, "업체가 등록되었습니다."
    ok = _hash_pw(access_code, row["salt"]) == row["access_code_hash"]
    conn.close()
    if ok:
        return True, "확인되었습니다."
    return False, "비밀번호가 일치하지 않습니다."


def next_doc_no() -> str:
    today = datetime.now().strftime("%Y%m%d")
    conn = get_conn()
    row = conn.execute(
        "SELECT COUNT(*) AS n FROM plans WHERE doc_no LIKE ?",
        (f"AWP-{today}-%",),
    ).fetchone()
    conn.close()
    return f"AWP-{today}-{int(row['n']) + 1:04d}"


def find_duplicate(duplicate_key: str, exclude_id: int | None = None) -> sqlite3.Row | None:
    conn = get_conn()
    if exclude_id:
        row = conn.execute(
            """
            SELECT * FROM plans
            WHERE duplicate_key = ? AND id != ? AND status IN ('검토대기','보완요청')
            ORDER BY id DESC LIMIT 1
            """,
            (duplicate_key, exclude_id),
        ).fetchone()
    else:
        row = conn.execute(
            """
            SELECT * FROM plans
            WHERE duplicate_key = ? AND status IN ('검토대기','보완요청')
            ORDER BY id DESC LIMIT 1
            """,
            (duplicate_key,),
        ).fetchone()
    conn.close()
    return row


def insert_plan(payload: dict, pdf_path: str | None, parent_id: int | None = None) -> int:
    conn = get_conn()
    now = datetime.now().isoformat(timespec="seconds")
    version = 1
    if parent_id:
        parent = conn.execute("SELECT version FROM plans WHERE id = ?", (parent_id,)).fetchone()
        version = int(parent["version"]) + 1 if parent else 1
    cur = conn.execute(
        """
        INSERT INTO plans (
            doc_no, version, parent_id, status, payload, duplicate_key, pdf_path,
            contractor_name, site_name, work_date, created_at, submitted_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            payload["doc_no"],
            version,
            parent_id,
            "검토대기",
            json.dumps(payload, ensure_ascii=False),
            payload["duplicate_key"],
            pdf_path,
            payload["basic"]["contractor"],
            payload["basic"]["site_name"],
            payload["basic"]["work_date"],
            now,
            now,
        ),
    )
    plan_id = cur.lastrowid
    conn.commit()
    conn.close()
    return int(plan_id)


def update_pdf_path(plan_id: int, pdf_path: str) -> None:
    conn = get_conn()
    conn.execute("UPDATE plans SET pdf_path = ? WHERE id = ?", (pdf_path, plan_id))
    conn.commit()
    conn.close()


def add_attachment(plan_id: int, kind: str, original_name: str, path: str) -> None:
    conn = get_conn()
    conn.execute(
        "INSERT INTO attachments (plan_id, kind, original_name, path, created_at) VALUES (?,?,?,?,?)",
        (plan_id, kind, original_name, path, datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    conn.close()


def list_plans(
    contractor: str | None = None,
    site: str | None = None,
    work_date: str | None = None,
    status: str | None = None,
) -> list[sqlite3.Row]:
    sql = "SELECT * FROM plans WHERE 1=1"
    args: list = []
    if contractor:
        sql += " AND contractor_name LIKE ?"
        args.append(f"%{contractor}%")
    if site:
        sql += " AND site_name LIKE ?"
        args.append(f"%{site}%")
    if work_date:
        sql += " AND work_date = ?"
        args.append(work_date)
    if status:
        sql += " AND status = ?"
        args.append(status)
    sql += " ORDER BY id DESC"
    conn = get_conn()
    rows = conn.execute(sql, args).fetchall()
    conn.close()
    return rows


def get_plan(plan_id: int) -> sqlite3.Row | None:
    conn = get_conn()
    row = conn.execute("SELECT * FROM plans WHERE id = ?", (plan_id,)).fetchone()
    conn.close()
    return row


def get_reviews(plan_id: int) -> list[sqlite3.Row]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM reviews WHERE plan_id = ? ORDER BY id ASC", (plan_id,)
    ).fetchall()
    conn.close()
    return rows


def get_attachments(plan_id: int) -> list[sqlite3.Row]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM attachments WHERE plan_id = ? ORDER BY id ASC", (plan_id,)
    ).fetchall()
    conn.close()
    return rows


def set_status(plan_id: int, status: str, admin: str, comment: str) -> None:
    conn = get_conn()
    conn.execute("UPDATE plans SET status = ? WHERE id = ?", (status, plan_id))
    conn.execute(
        "INSERT INTO reviews (plan_id, admin_username, action, comment, created_at) VALUES (?,?,?,?,?)",
        (plan_id, admin, status, comment, datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    conn.close()


def versions_of(plan_id: int) -> list[sqlite3.Row]:
    """원본과 이어진 수정본 목록."""
    conn = get_conn()
    row = conn.execute("SELECT id, parent_id FROM plans WHERE id = ?", (plan_id,)).fetchone()
    if not row:
        conn.close()
        return []
    root = plan_id
    cur = row
    while cur["parent_id"]:
        root = cur["parent_id"]
        cur = conn.execute("SELECT id, parent_id FROM plans WHERE id = ?", (root,)).fetchone()
        if not cur:
            break
    rows = conn.execute(
        "SELECT * FROM plans WHERE id = ? OR parent_id = ? ORDER BY version ASC",
        (root, root),
    ).fetchall()
    # 다단계 parent도 포함
    ids = {r["id"] for r in rows}
    extra = conn.execute("SELECT * FROM plans ORDER BY version ASC").fetchall()
    conn.close()
    chain = []
    for r in extra:
        if r["id"] == root or r["parent_id"] in ids or r["id"] in ids:
            chain.append(r)
            ids.add(r["id"])
    # 단순화: root부터 parent 체인으로 모으기
    conn = get_conn()
    all_rows = conn.execute("SELECT * FROM plans ORDER BY id ASC").fetchall()
    conn.close()
    by_parent: dict[int | None, list] = {}
    for r in all_rows:
        by_parent.setdefault(r["parent_id"], []).append(r)

    def walk(pid: int) -> list:
        out = [x for x in all_rows if x["id"] == pid]
        for child in by_parent.get(pid, []):
            out.extend(walk(child["id"]))
        return out

    return walk(root)
