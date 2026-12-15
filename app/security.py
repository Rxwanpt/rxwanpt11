import base64
import hashlib
import hmac
import os
import secrets
import threading
import time
from collections import deque
from typing import Any, Deque, Dict, Optional

from fastapi import HTTPException, Request

from app.db import DEFAULT_COMPANY_ID, DEFAULT_COMPANY_INFO, ensure_default_company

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
    row = conn.execute("SELECT value FROM system_meta WHERE key='public_token_secret'").fetchone()
    if row and row["value"]:
        return str(row["value"])
    sec = secrets.token_hex(32)
    conn.execute(
        "INSERT INTO system_meta (key, value) VALUES ('public_token_secret', ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (sec,),
    )
    conn.commit()
    return sec


def _emp_company_id(emp_row: Any) -> int:
    try:
        if "company_id" in emp_row.keys():
            return int(emp_row["company_id"] or DEFAULT_COMPANY_ID)
    except Exception:
        pass
    if isinstance(emp_row, dict):
        return int(emp_row.get("company_id") or DEFAULT_COMPANY_ID)
    return DEFAULT_COMPANY_ID


def sign_manager_token(conn: Any, emp_id: int, company_id: int = DEFAULT_COMPANY_ID) -> str:
    sec = get_or_create_token_secret(conn)
    exp = int(time.time()) + 7 * 86400
    msg = f"{emp_id}:{int(company_id)}:{exp}"
    sig = hmac.new(sec.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{msg}:{sig}"


def is_manager_employee(conn: Any, emp_row: Any) -> bool:
    pos_low = str(emp_row["position"] or "").lower()
    dept_low = str(emp_row["department"] or "").lower()
    if any(k in pos_low for k in MANAGER_POS_KEYWORDS) or "ban giám đốc" in dept_low:
        return True
    cid = _emp_company_id(emp_row)
    code_low = str(emp_row["code"] or "").strip().lower()
    name_low = str(emp_row["full_name"] or "").strip().lower()
    sub = conn.execute(
        "SELECT id FROM employees WHERE company_id=? AND LOWER(TRIM(manager_name)) IN (?, ?) LIMIT 1",
        (cid, code_low, name_low),
    ).fetchone()
    return bool(sub)


def verify_manager_token(conn: Any, token: str) -> Optional[Dict[str, Any]]:
    parts = str(token or "").strip().split(":")
    if len(parts) == 4:
        emp_id_str, cid_str, exp_str, sig = parts
        try:
            emp_id = int(emp_id_str)
            company_id = int(cid_str)
            exp = int(exp_str)
        except ValueError:
            return None
        msg = f"{emp_id}:{company_id}:{exp}"
    elif len(parts) == 3:
        emp_id_str, exp_str, sig = parts
        try:
            emp_id = int(emp_id_str)
            exp = int(exp_str)
        except ValueError:
            return None
        company_id = None
        msg = f"{emp_id}:{exp}"
    else:
        return None

    if exp < int(time.time()):
        return None
    sec = get_or_create_token_secret(conn)
    expected = hmac.new(sec.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    if company_id is not None:
        emp = conn.execute("SELECT * FROM employees WHERE id=? AND company_id=?", (emp_id, company_id)).fetchone()
    else:
        emp = conn.execute("SELECT * FROM employees WHERE id=?", (emp_id,)).fetchone()
    if not emp or not is_manager_employee(conn, emp):
        return None
    return dict(emp)


def is_subordinate_for_manager(
    mgr: Dict[str, Any],
    emp: Dict[str, Any],
    req: Optional[Dict[str, Any]] = None,
) -> bool:
    if mgr.get("company_id") and emp.get("company_id") and int(mgr["company_id"]) != int(emp["company_id"]):
        return False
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
    cid = _emp_company_id(emp_row)
    dept_rows = conn.execute(
        "SELECT id, full_name, position FROM employees WHERE company_id=? AND department=? AND id != ?",
        (cid, emp_row["department"], emp_row["id"]),
    ).fetchall()
    for r in dept_rows:
        pos_low = str(r["position"] or "").lower()
        if any(k in pos_low for k in MANAGER_POS_KEYWORDS):
            return str(r["full_name"])
    return ""


def resolve_manager_employee(conn: Any, emp_row: Any, hint: str = "") -> Optional[Dict[str, Any]]:
    """Find the full employee record of the direct manager within the same company."""
    cid = _emp_company_id(emp_row)
    target = (hint or "").strip()
    if not target and "manager_name" in emp_row.keys():
        target = str(emp_row["manager_name"] or "").strip()

    if target:
        row = conn.execute(
            "SELECT * FROM employees WHERE company_id=? AND id != ? AND (LOWER(code)=LOWER(?) OR LOWER(TRIM(full_name))=LOWER(?)) LIMIT 1",
            (cid, emp_row["id"], target, target),
        ).fetchone()
        if row:
            return dict(row)

    dept_rows = conn.execute(
        "SELECT * FROM employees WHERE company_id=? AND department=? AND id != ? ORDER BY id ASC",
        (cid, emp_row["department"], emp_row["id"]),
    ).fetchall()
    for r in dept_rows:
        pos_low = str(r["position"] or "").lower()
        if any(k in pos_low for k in MANAGER_POS_KEYWORDS):
            return dict(r)
    return None


def sign_manager_magic_token(
    conn: Any,
    emp_id: int,
    company_id: int = DEFAULT_COMPANY_ID,
    ttl_seconds: int = 7 * 86400,
) -> str:
    sec = get_or_create_token_secret(conn)
    exp = int(time.time()) + ttl_seconds
    msg = f"ml:{emp_id}:{int(company_id)}:{exp}"
    sig = hmac.new(sec.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{msg}:{sig}"


def verify_manager_magic_token(conn: Any, token: str) -> Optional[Dict[str, Any]]:
    parts = str(token or "").strip().split(":")
    if len(parts) == 5 and parts[0] == "ml":
        _, emp_id_str, cid_str, exp_str, sig = parts
        try:
            emp_id = int(emp_id_str)
            company_id = int(cid_str)
            exp = int(exp_str)
        except ValueError:
            return None
        msg = f"ml:{emp_id}:{company_id}:{exp}"
    elif len(parts) == 4 and parts[0] == "ml":
        _, emp_id_str, exp_str, sig = parts
        try:
            emp_id = int(emp_id_str)
            exp = int(exp_str)
        except ValueError:
            return None
        company_id = None
        msg = f"ml:{emp_id}:{exp}"
    else:
        return None

    if exp < int(time.time()):
        return None
    sec = get_or_create_token_secret(conn)
    expected = hmac.new(sec.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    if company_id is not None:
        emp = conn.execute("SELECT * FROM employees WHERE id=? AND company_id=?", (emp_id, company_id)).fetchone()
    else:
        emp = conn.execute("SELECT * FROM employees WHERE id=?", (emp_id,)).fetchone()
    if not emp or not is_manager_employee(conn, emp):
        return None
    return dict(emp)


def get_allowed_cors_origins() -> list[str]:
    raw = os.environ.get("CORS_ORIGINS", "").strip()
    if raw:
        return [o.strip() for o in raw.split(",") if o.strip()]
    return ["http://127.0.0.1:8090", "http://localhost:8090"]


DEFAULT_ADMIN_USER = "admin"
DEFAULT_ADMIN_PASSWORD = "autodongnam2026"

_AUTH_CACHE: Dict[str, Any] = {
    "ts": 0.0,
    "key": None,
    "db_user": "",
    "db_pass_hash": "",
    "default_disabled": False,
    "secret": "",
    "default_company": None,
    "users": {},
}


def _active_db_key() -> tuple:
    import app.db as _db_mod

    return (
        str(getattr(_db_mod, "DB_PATH", "")),
        os.environ.get("TURSO_DATABASE_URL", "").strip(),
    )


def invalidate_auth_cache() -> None:
    with _RL_LOCK:
        _AUTH_CACHE["ts"] = 0.0
        _AUTH_CACHE["db_user"] = ""
        _AUTH_CACHE["db_pass_hash"] = ""
        _AUTH_CACHE["default_disabled"] = False
        _AUTH_CACHE["secret"] = ""
        _AUTH_CACHE["default_company"] = None
        _AUTH_CACHE["users"] = {}


def _serialize_company(row: Any) -> Dict[str, Any]:
    if not row:
        return dict(DEFAULT_COMPANY_INFO)
    d = dict(row)
    return {
        "id": int(d.get("id") or DEFAULT_COMPANY_ID),
        "slug": str(d.get("slug") or DEFAULT_COMPANY_INFO["slug"]),
        "name": str(d.get("name") or DEFAULT_COMPANY_INFO["name"]),
        "short_name": str(d.get("short_name") or d.get("name") or DEFAULT_COMPANY_INFO["short_name"]),
        "code_prefix": str(d.get("code_prefix") or "NV-"),
        "address": str(d.get("address") or ""),
        "hotline": str(d.get("hotline") or ""),
        "director_name": str(d.get("director_name") or ""),
        "work_hours": str(d.get("work_hours") or "Thứ Hai – Thứ Bảy, 08:00 – 17:00"),
    }


def _get_cached_auth_db_state(conn_factory: Any) -> Dict[str, Any]:
    """Read default company admin_username, admin_password_hash, company profile & signing secret with a 5s cache."""
    db_key = _active_db_key()
    now = time.monotonic()
    with _RL_LOCK:
        if (
            _AUTH_CACHE["key"] == db_key
            and (now - float(_AUTH_CACHE["ts"])) < 5.0
            and _AUTH_CACHE["secret"]
            and _AUTH_CACHE["default_company"]
        ):
            return {
                "db_user": str(_AUTH_CACHE["db_user"]),
                "db_pass_hash": str(_AUTH_CACHE["db_pass_hash"]),
                "default_disabled": bool(_AUTH_CACHE["default_disabled"]),
                "secret": str(_AUTH_CACHE["secret"]),
                "default_company": dict(_AUTH_CACHE["default_company"]),
            }

    conn = conn_factory()
    try:
        rows = conn.execute(
            "SELECT key, value FROM sync_meta WHERE company_id=? AND key IN ('admin_username', 'admin_password_hash')",
            (DEFAULT_COMPANY_ID,),
        ).fetchall()
        meta = {str(r["key"]): str(r["value"] or "") for r in rows}
        dis_row = conn.execute(
            "SELECT value FROM system_meta WHERE key='default_admin_disabled'"
        ).fetchone()
        default_disabled = bool(dis_row and str(dis_row["value"] or "").strip() == "1")
        sec = get_or_create_token_secret(conn)
        comp = _serialize_company(ensure_default_company(conn))
        db_user = meta.get("admin_username", "").strip()
        db_pass_hash = meta.get("admin_password_hash", "").strip()
    finally:
        conn.close()

    with _RL_LOCK:
        if _AUTH_CACHE["key"] != db_key:
            _AUTH_CACHE["users"] = {}
        _AUTH_CACHE["ts"] = time.monotonic()
        _AUTH_CACHE["key"] = db_key
        _AUTH_CACHE["db_user"] = db_user
        _AUTH_CACHE["db_pass_hash"] = db_pass_hash
        _AUTH_CACHE["default_disabled"] = default_disabled
        _AUTH_CACHE["secret"] = sec
        _AUTH_CACHE["default_company"] = comp
    return {
        "db_user": db_user,
        "db_pass_hash": db_pass_hash,
        "default_disabled": default_disabled,
        "secret": sec,
        "default_company": dict(comp),
    }


def get_app_auth_config(conn_factory: Any) -> Dict[str, Any]:
    """Resolve Company #1 admin credentials (DB > env > default) plus global signing secret."""
    state = _get_cached_auth_db_state(conn_factory)
    env_pass = os.environ.get("HR_ACCESS_PASSWORD", "").strip()
    env_user = os.environ.get("HR_ACCESS_USER", "").strip()
    uname = state["db_user"] or env_user or DEFAULT_ADMIN_USER
    disabled = bool(state["default_disabled"])

    if state["db_pass_hash"]:
        cred_ver = hashlib.sha256(f"db:{uname.casefold()}:{state['db_pass_hash']}".encode("utf-8")).hexdigest()[:12]
        return {
            "company_id": DEFAULT_COMPANY_ID,
            "user_id": 0,
            "username": uname,
            "source": "db",
            "disabled": disabled,
            "secret": state["secret"],
            "cred_ver": cred_ver,
            "password_plain": "",
            "password_hash": state["db_pass_hash"],
            "company": state["default_company"],
        }
    if env_pass:
        cred_ver = hashlib.sha256(f"env:{uname.casefold()}:{env_pass}".encode("utf-8")).hexdigest()[:12]
        return {
            "company_id": DEFAULT_COMPANY_ID,
            "user_id": 0,
            "username": uname,
            "source": "env",
            "disabled": disabled,
            "secret": state["secret"],
            "cred_ver": cred_ver,
            "password_plain": env_pass,
            "password_hash": "",
            "company": state["default_company"],
        }
    cred_ver = hashlib.sha256(f"default:{uname.casefold()}:{DEFAULT_ADMIN_PASSWORD}".encode("utf-8")).hexdigest()[:12]
    return {
        "company_id": DEFAULT_COMPANY_ID,
        "user_id": 0,
        "username": uname,
        "source": "default",
        "disabled": disabled,
        "secret": state["secret"],
        "cred_ver": cred_ver,
        "password_plain": DEFAULT_ADMIN_PASSWORD,
        "password_hash": "",
        "company": state["default_company"],
    }


def verify_app_password(cfg: Dict[str, Any], password_input: str) -> bool:
    p = str(password_input or "")
    if not p:
        return False
    if cfg.get("source") == "db":
        return verify_pin_pbkdf2(p, cfg.get("password_hash", ""))
    return hmac.compare_digest(p.encode("utf-8"), str(cfg.get("password_plain", "")).encode("utf-8"))


def verify_app_credentials(cfg: Dict[str, Any], username_input: str, password_input: str) -> bool:
    u = str(username_input or "").strip().casefold()
    pass_ok = verify_app_password(cfg, password_input)
    if not u:
        return pass_ok
    expected_u = str(cfg.get("username") or "").strip().casefold()
    if not expected_u:
        return False
    user_ok = hmac.compare_digest(u.encode("utf-8"), expected_u.encode("utf-8"))
    return bool(user_ok and pass_ok)


def _get_cached_company_user(conn_factory: Any, user_id: int) -> Optional[Dict[str, Any]]:
    db_key = _active_db_key()
    now = time.monotonic()
    with _RL_LOCK:
        if _AUTH_CACHE["key"] == db_key:
            cached = (_AUTH_CACHE.get("users") or {}).get(user_id)
            if cached and (now - float(cached["ts"])) < 5.0:
                return dict(cached["data"])

    conn = conn_factory()
    try:
        row = conn.execute(
            """
            SELECT u.id as user_id, u.company_id, u.username, u.display_name, u.role, u.cred_ver,
                   c.slug, c.name, c.short_name, c.code_prefix, c.address, c.hotline, c.director_name, c.work_hours
            FROM company_users u
            JOIN companies c ON u.company_id = c.id
            WHERE u.id = ?
            """,
            (int(user_id),),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        return None

    rd = dict(row)
    data = {
        "authenticated": True,
        "company_id": int(rd["company_id"]),
        "user_id": int(rd["user_id"]),
        "username": str(rd["username"]),
        "display_name": str(rd.get("display_name") or rd["username"]),
        "role": str(rd.get("role") or "admin"),
        "source": "account",
        "cred_ver": str(rd.get("cred_ver") or ""),
        "company": _serialize_company({
            "id": rd["company_id"],
            "slug": rd["slug"],
            "name": rd["name"],
            "short_name": rd["short_name"],
            "code_prefix": rd["code_prefix"],
            "address": rd["address"],
            "hotline": rd["hotline"],
            "director_name": rd["director_name"],
            "work_hours": rd["work_hours"],
        }),
    }
    with _RL_LOCK:
        if _AUTH_CACHE["key"] != db_key:
            _AUTH_CACHE["users"] = {}
            _AUTH_CACHE["key"] = db_key
        _AUTH_CACHE["users"][user_id] = {"ts": time.monotonic(), "data": data}
    return dict(data)


def authenticate_user_credentials(
    conn_factory: Any,
    username_input: str,
    password_input: str,
) -> Optional[Dict[str, Any]]:
    """Authenticate either Company #1 admin (default/db/env) or any registered company account."""
    cfg = get_app_auth_config(conn_factory)
    u_raw = str(username_input or "").strip()
    pw = str(password_input or "")
    if not pw:
        return None

    # 1. Password-only login (backward compatibility for Company #1)
    if not u_raw:
        if not cfg.get("disabled") and verify_app_password(cfg, pw):
            return {
                "authenticated": True,
                "company_id": DEFAULT_COMPANY_ID,
                "user_id": 0,
                "username": cfg["username"],
                "display_name": cfg["username"],
                "role": "admin",
                "source": cfg["source"],
                "cred_ver": cfg["cred_ver"],
                "secret": cfg["secret"],
                "company": dict(cfg["company"]),
            }
        return None

    # 2. Check Company #1 default/env/db admin first (accepts username, and when default 'admin' also accepts company name/short_name)
    if not cfg.get("disabled"):
        c1_candidates = {str(cfg["username"] or "").strip().casefold()}
        if str(cfg["username"] or "").strip().casefold() == DEFAULT_ADMIN_USER.casefold():
            c1_comp = cfg.get("company") or {}
            if c1_comp.get("short_name"):
                c1_candidates.add(str(c1_comp["short_name"]).strip().casefold())
            if c1_comp.get("name"):
                c1_candidates.add(str(c1_comp["name"]).strip().casefold())
        u_cf_bytes = u_raw.casefold().encode("utf-8")
        if any(cand and hmac.compare_digest(u_cf_bytes, cand.encode("utf-8")) for cand in c1_candidates):
            if verify_app_password(cfg, pw):
                return {
                    "authenticated": True,
                    "company_id": DEFAULT_COMPANY_ID,
                    "user_id": 0,
                    "username": cfg["username"],
                    "display_name": cfg["username"],
                    "role": "admin",
                    "source": cfg["source"],
                    "cred_ver": cfg["cred_ver"],
                    "secret": cfg["secret"],
                    "company": dict(cfg["company"]),
                }

    # 3. Check registered company_users accounts (Unicode case-insensitive)
    conn = conn_factory()
    try:
        row = conn.execute(
            """
            SELECT u.id as user_id, u.company_id, u.username, u.display_name, u.password_hash, u.role, u.cred_ver,
                   c.slug, c.name, c.short_name, c.code_prefix, c.address, c.hotline, c.director_name, c.work_hours
            FROM company_users u
            JOIN companies c ON u.company_id = c.id
            WHERE LOWER(u.username) = LOWER(?)
            LIMIT 1
            """,
            (u_raw,),
        ).fetchone()
        if not row:
            target_cf = u_raw.casefold()
            all_rows = conn.execute(
                """
                SELECT u.id as user_id, u.company_id, u.username, u.display_name, u.password_hash, u.role, u.cred_ver,
                       c.slug, c.name, c.short_name, c.code_prefix, c.address, c.hotline, c.director_name, c.work_hours
                FROM company_users u
                JOIN companies c ON u.company_id = c.id
                """
            ).fetchall()
            for r in all_rows:
                if str(r["username"] or "").strip().casefold() == target_cf:
                    row = r
                    break
    finally:
        conn.close()

    if not row:
        return None
    rd = dict(row)
    if not verify_pin_pbkdf2(pw, str(rd.get("password_hash") or "")):
        return None

    return {
        "authenticated": True,
        "company_id": int(rd["company_id"]),
        "user_id": int(rd["user_id"]),
        "username": str(rd["username"]),
        "display_name": str(rd.get("display_name") or rd["username"]),
        "role": str(rd.get("role") or "admin"),
        "source": "account",
        "cred_ver": str(rd.get("cred_ver") or ""),
        "secret": cfg["secret"],
        "company": _serialize_company({
            "id": rd["company_id"],
            "slug": rd["slug"],
            "name": rd["name"],
            "short_name": rd["short_name"],
            "code_prefix": rd["code_prefix"],
            "address": rd["address"],
            "hotline": rd["hotline"],
            "director_name": rd["director_name"],
            "work_hours": rd["work_hours"],
        }),
    }


def sign_session_token(
    secret: str,
    company_id: int,
    user_id: int,
    username: str,
    cred_ver: str,
    ttl_seconds: int = 7 * 86400,
) -> str:
    exp = int(time.time()) + ttl_seconds
    # Base64url-encode username so cookies stay pure ASCII regardless of spaces, colons, or Unicode accents
    u_b64 = base64.urlsafe_b64encode(str(username).encode("utf-8")).decode("ascii").rstrip("=")
    msg = f"appsess3:{int(company_id)}:{int(user_id)}:{u_b64}:{cred_ver}:{exp}"
    sig = hmac.new(secret.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{msg}:{sig}"


def sign_app_session_token(cfg: Dict[str, Any], ttl_seconds: int = 7 * 86400) -> str:
    return sign_session_token(
        secret=str(cfg["secret"]),
        company_id=int(cfg.get("company_id") or DEFAULT_COMPANY_ID),
        user_id=int(cfg.get("user_id") or 0),
        username=str(cfg["username"]),
        cred_ver=str(cfg["cred_ver"]),
        ttl_seconds=ttl_seconds,
    )


def verify_session_token(conn_factory: Any, token: str) -> Optional[Dict[str, Any]]:
    raw = str(token or "").strip()
    if not raw:
        return None
    parts = raw.split(":")
    cfg = get_app_auth_config(conn_factory)
    secret = str(cfg.get("secret") or "")
    if not secret:
        return None

    # v3 (base64url username) & v2 (raw ASCII username) multi-company tokens
    if len(parts) == 7 and parts[0] in ("appsess3", "appsess2"):
        prefix, cid_str, uid_str, uname_part, cred_ver, exp_str, sig = parts
        try:
            company_id = int(cid_str)
            user_id = int(uid_str)
            exp = int(exp_str)
        except ValueError:
            return None
        if exp < int(time.time()):
            return None
        msg = f"{prefix}:{company_id}:{user_id}:{uname_part}:{cred_ver}:{exp}"
        expected = hmac.new(secret.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None

        if user_id == 0:
            if company_id != DEFAULT_COMPANY_ID or cfg.get("disabled"):
                return None
            if not hmac.compare_digest(cred_ver, str(cfg.get("cred_ver") or "")):
                return None
            return {
                "authenticated": True,
                "company_id": DEFAULT_COMPANY_ID,
                "user_id": 0,
                "username": cfg["username"],
                "display_name": cfg["username"],
                "role": "admin",
                "source": cfg["source"],
                "cred_ver": cfg["cred_ver"],
                "company": dict(cfg["company"]),
            }

        user_ctx = _get_cached_company_user(conn_factory, user_id)
        if not user_ctx or int(user_ctx["company_id"]) != company_id:
            return None
        if not hmac.compare_digest(cred_ver, str(user_ctx.get("cred_ver") or "")):
            return None
        return user_ctx

    return None


def verify_app_session_token(cfg: Dict[str, Any], token: str) -> Optional[str]:
    """Legacy single-company check helper kept for backward compatibility."""
    parts = str(token or "").strip().split(":")
    if len(parts) == 5 and parts[0] == "appsess" and cfg.get("secret"):
        _, uname, cred_ver, exp_str, sig = parts
        try:
            exp = int(exp_str)
        except ValueError:
            return None
        if exp < int(time.time()) or not hmac.compare_digest(cred_ver, str(cfg.get("cred_ver") or "")):
            return None
        msg = f"appsess:{uname}:{cred_ver}:{exp}"
        expected = hmac.new(str(cfg["secret"]).encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()
        if hmac.compare_digest(sig, expected):
            return uname
    return None


def verify_basic_auth_session(conn_factory: Any, auth_header: str) -> Optional[Dict[str, Any]]:
    if not auth_header or not auth_header.startswith("Basic "):
        return None
    try:
        decoded = base64.b64decode(auth_header[6:].strip()).decode("utf-8")
        user_part, sep, pass_part = decoded.partition(":")
        if sep:
            return authenticate_user_credentials(conn_factory, user_part, pass_part)
    except Exception:
        return None
    return None


def get_authenticated_session(request: Request, conn_factory: Any) -> Optional[Dict[str, Any]]:
    tok = request.cookies.get("hr_session", "") or request.headers.get("X-Auth-Token", "")
    if tok:
        sess = verify_session_token(conn_factory, tok)
        if sess:
            return sess
    return verify_basic_auth_session(conn_factory, request.headers.get("Authorization", ""))


def get_authenticated_app_user(request: Request, cfg: Dict[str, Any]) -> Optional[str]:
    import app.db as _db_mod

    sess = get_authenticated_session(request, _db_mod.get_conn)
    return sess["username"] if sess else None
