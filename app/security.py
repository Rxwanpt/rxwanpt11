import hashlib
import hmac
import os
import secrets
import threading
import time
from collections import deque
from typing import Any, Deque, Dict, Optional

from fastapi import HTTPException, Request

MANAGER_POS_KEYWORDS = (
    "quản lý",
    "trưởng phòng",
    "trưởng bộ phận",
    "giám đốc",
    "phó phòng",
    "leader",
    "team lead",
    "giám sát",
    "chủ quản",
    "trưởng nhóm",
)

_RL_LOCK = threading.Lock()
_RL_BUCKETS: Dict[str, Deque[float]] = {}


def get_client_ip(request: Request) -> str:
    fwd = (request.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
    if fwd:
        return fwd
    return request.client.host if request.client else "unknown"


def check_rate_limit(bucket_key: str, max_requests: int = 20, window_seconds: int = 300) -> None:
    """Thread-safe sliding window rate limiter for public endpoints."""
    now = time.monotonic()
    cutoff = now - window_seconds
    with _RL_LOCK:
        dq = _RL_BUCKETS.get(bucket_key)
        if dq is None:
            dq = deque()
            _RL_BUCKETS[bucket_key] = dq
        while dq and dq[0] < cutoff:
            dq.popleft()
        if len(dq) >= max_requests:
            raise HTTPException(
                status_code=429,
                detail="Bạn thao tác quá nhanh, vui lòng thử lại sau ít phút.",
            )
        dq.append(now)


def hash_pin_pbkdf2(pin: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def verify_pin_pbkdf2(pin: str, stored: str) -> bool:
    parts = (stored or "").split("$")
    if len(parts) != 3 or parts[0] != "pbkdf2_sha256":
        return False
    _, salt, expected_hex = parts
    dk = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return hmac.compare_digest(dk.hex(), expected_hex)


def get_or_create_token_secret(conn: Any) -> str:
    row = conn.execute("SELECT value FROM sync_meta WHERE key='public_token_secret'").fetchone()
    if row and row["value"]:
        return str(row["value"])
    sec = secrets.token_hex(32)
    conn.execute(
        "INSERT INTO sync_meta (key, value) VALUES ('public_token_secret', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (sec,),
    )
    conn.commit()
    return sec


def sign_manager_token(conn: Any, emp_id: int) -> str:
    sec = get_or_create_token_secret(conn)
    exp = int(time.time()) + 7 * 86400
    msg = f"{emp_id}:{exp}"
    sig = hmac.new(sec.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{msg}:{sig}"


def is_manager_employee(conn: Any, emp_row: Any) -> bool:
    pos_low = str(emp_row["position"] or "").lower()
    dept_low = str(emp_row["department"] or "").lower()
    if any(k in pos_low for k in MANAGER_POS_KEYWORDS) or "ban giám đốc" in dept_low:
        return True
    code_low = str(emp_row["code"] or "").strip().lower()
    name_low = str(emp_row["full_name"] or "").strip().lower()
    sub = conn.execute(
        "SELECT id FROM employees WHERE LOWER(TRIM(manager_name)) IN (?, ?) LIMIT 1",
        (code_low, name_low),
    ).fetchone()
    return bool(sub)


def verify_manager_token(conn: Any, token: str) -> Optional[Dict[str, Any]]:
    parts = str(token or "").strip().split(":")
    if len(parts) != 3:
        return None
    emp_id_str, exp_str, sig = parts
    try:
        emp_id = int(emp_id_str)
        exp = int(exp_str)
    except ValueError:
        return None
    if exp < int(time.time()):
        return None
    sec = get_or_create_token_secret(conn)
    expected = hmac.new(sec.encode("utf-8"), f"{emp_id}:{exp}".encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    emp = conn.execute("SELECT * FROM employees WHERE id=?", (emp_id,)).fetchone()
    if not emp or not is_manager_employee(conn, emp):
        return None
    return dict(emp)


def is_subordinate_for_manager(
    mgr: Dict[str, Any],
    emp: Dict[str, Any],
    req: Optional[Dict[str, Any]] = None,
) -> bool:
    mgr_code = str(mgr.get("code") or "").strip().lower()
    mgr_name = str(mgr.get("full_name") or "").strip().lower()
    mgr_dept = str(mgr.get("department") or "").strip().lower()
    mgr_pos = str(mgr.get("position") or "").strip().lower()

    emp_mgr = str(emp.get("manager_name") or "").strip().lower()
    emp_dept = str(emp.get("department") or "").strip().lower()
    req_mgr = str((req or {}).get("manager_approver") or "").strip().lower()

    if req_mgr and req_mgr in (mgr_code, mgr_name):
        return True
    if emp_mgr and emp_mgr in (mgr_code, mgr_name):
        return True
    if emp["id"] == mgr["id"]:
        return False
    if not emp_mgr and (not req_mgr) and emp_dept and emp_dept == mgr_dept:
        return True
    if not emp_mgr and ("ban giám đốc" in mgr_dept or "giám đốc" in mgr_pos):
        return True
    return False


def resolve_manager_label(conn: Any, emp_row: Any, hint: str = "") -> str:
    h = (hint or "").strip()
    if h:
        return h
    configured = str(emp_row["manager_name"] or "").strip() if "manager_name" in emp_row.keys() else ""
    if configured:
        return configured
    dept_rows = conn.execute(
        "SELECT id, full_name, position FROM employees WHERE department=? AND id != ?",
        (emp_row["department"], emp_row["id"]),
    ).fetchall()
    for r in dept_rows:
        pos_low = str(r["position"] or "").lower()
        if any(k in pos_low for k in MANAGER_POS_KEYWORDS):
            return str(r["full_name"])
    return ""


def resolve_manager_employee(conn: Any, emp_row: Any, hint: str = "") -> Optional[Dict[str, Any]]:
    """Find the full employee record of the direct manager so email & magic link can be generated."""
    target = (hint or "").strip()
    if not target and "manager_name" in emp_row.keys():
        target = str(emp_row["manager_name"] or "").strip()

    if target:
        row = conn.execute(
            "SELECT * FROM employees WHERE id != ? AND (LOWER(code)=LOWER(?) OR LOWER(TRIM(full_name))=LOWER(?)) LIMIT 1",
            (emp_row["id"], target, target),
        ).fetchone()
        if row:
            return dict(row)

    dept_rows = conn.execute(
        "SELECT * FROM employees WHERE department=? AND id != ? ORDER BY id ASC",
        (emp_row["department"], emp_row["id"]),
    ).fetchall()
    for r in dept_rows:
        pos_low = str(r["position"] or "").lower()
        if any(k in pos_low for k in MANAGER_POS_KEYWORDS):
            return dict(r)
    return None


def sign_manager_magic_token(conn: Any, emp_id: int, ttl_seconds: int = 7 * 86400) -> str:
    sec = get_or_create_token_secret(conn)
    exp = int(time.time()) + ttl_seconds
    msg = f"ml:{emp_id}:{exp}"
    sig = hmac.new(sec.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{msg}:{sig}"


def verify_manager_magic_token(conn: Any, token: str) -> Optional[Dict[str, Any]]:
    parts = str(token or "").strip().split(":")
    if len(parts) != 4 or parts[0] != "ml":
        return None
    _, emp_id_str, exp_str, sig = parts
    try:
        emp_id = int(emp_id_str)
        exp = int(exp_str)
    except ValueError:
        return None
    if exp < int(time.time()):
        return None
    sec = get_or_create_token_secret(conn)
    expected = hmac.new(sec.encode("utf-8"), f"ml:{emp_id}:{exp}".encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    emp = conn.execute("SELECT * FROM employees WHERE id=?", (emp_id,)).fetchone()
    if not emp or not is_manager_employee(conn, emp):
        return None
    return dict(emp)


def get_allowed_cors_origins() -> list[str]:
    raw = os.environ.get("CORS_ORIGINS", "").strip()
    if raw:
        return [o.strip() for o in raw.split(",") if o.strip()]
    return ["http://127.0.0.1:8090", "http://localhost:8090"]


_PIN_CACHE: Dict[str, Any] = {"ts": 0.0, "key": None, "admin_hash": "", "secret": ""}


def invalidate_app_pin_cache() -> None:
    with _RL_LOCK:
        _PIN_CACHE["ts"] = 0.0
        _PIN_CACHE["admin_hash"] = ""
        _PIN_CACHE["secret"] = ""


def get_cached_app_pin_state(conn_factory: Any) -> Dict[str, str]:
    """Read admin_pin_hash & signing secret with a 5s cache keyed by active DB target."""
    import app.db as _db_mod

    db_key = (str(getattr(_db_mod, "DB_PATH", "")), str(getattr(_db_mod, "TURSO_DATABASE_URL", "")))
    now = time.monotonic()
    with _RL_LOCK:
        if _PIN_CACHE["key"] == db_key and (now - float(_PIN_CACHE["ts"])) < 5.0 and _PIN_CACHE["secret"]:
            return {"admin_hash": str(_PIN_CACHE["admin_hash"]), "secret": str(_PIN_CACHE["secret"])}

    conn = conn_factory()
    try:
        rows = conn.execute("SELECT key, value FROM sync_meta WHERE key IN ('admin_pin_hash', 'public_token_secret')").fetchall()
        meta = {str(r["key"]): str(r["value"] or "") for r in rows}
        sec = meta.get("public_token_secret") or get_or_create_token_secret(conn)
        admin_hash = meta.get("admin_pin_hash", "")
    finally:
        conn.close()

    with _RL_LOCK:
        _PIN_CACHE["ts"] = time.monotonic()
        _PIN_CACHE["key"] = db_key
        _PIN_CACHE["admin_hash"] = admin_hash
        _PIN_CACHE["secret"] = sec
    return {"admin_hash": admin_hash, "secret": sec}


def get_app_pin_config(conn_factory: Any) -> Dict[str, Any]:
    env_pin = os.environ.get("HR_ACCESS_PIN", "").strip()
    if env_pin:
        state = get_cached_app_pin_state(conn_factory)
        return {"enabled": True, "source": "env", "secret": state["secret"], "hash": ""}
    state = get_cached_app_pin_state(conn_factory)
    if state["admin_hash"]:
        return {"enabled": True, "source": "db", "secret": state["secret"], "hash": state["admin_hash"]}
    return {"enabled": False, "source": "none", "secret": state["secret"], "hash": ""}


def verify_app_pin_input(conn: Any, pin_input: str) -> bool:
    pin = str(pin_input or "").strip()
    if not pin:
        return False
    env_pin = os.environ.get("HR_ACCESS_PIN", "").strip()
    if env_pin:
        return hmac.compare_digest(pin, env_pin)
    row = conn.execute("SELECT value FROM sync_meta WHERE key='admin_pin_hash'").fetchone()
    if row and row["value"]:
        return verify_pin_pbkdf2(pin, str(row["value"]))
    return False


def sign_app_pin_token(secret: str, ttl_seconds: int = 86400) -> str:
    exp = int(time.time()) + ttl_seconds
    msg = f"apppin:{exp}"
    sig = hmac.new(secret.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{msg}:{sig}"


def verify_app_pin_token(secret: str, token: str) -> bool:
    parts = str(token or "").strip().split(":")
    if len(parts) != 3 or parts[0] != "apppin" or not secret:
        return False
    _, exp_str, sig = parts
    try:
        exp = int(exp_str)
    except ValueError:
        return False
    if exp < int(time.time()):
        return False
    expected = hmac.new(secret.encode("utf-8"), f"apppin:{exp}".encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, expected)
