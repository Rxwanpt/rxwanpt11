import base64
import csv
import hmac
import io
import json
import mimetypes
import os
import re
import secrets
import threading
import urllib.request
from contextlib import asynccontextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.cv_parser import (
    extract_cv_with_gemini,
    extract_text_from_docx_bytes,
    extract_text_from_pdf_bytes,
    parse_cv_text_heuristics,
)
from app.db import (
    DEFAULT_COMPANY_ID,
    DEFAULT_KPI_BONUSES,
    NAME_ALIASES,
    calculate_payroll_for_month,
    compute_contract_status,
    derive_code_prefix,
    ensure_default_company,
    exec_batch,
    generate_unique_code,
    get_company_by_id,
    get_company_by_slug,
    get_conn,
    init_schema,
    log_audit,
    slugify_company_name,
)
from app.dong_nam_master import import_dong_nam_master
from app.kpi_csv import KPI_CRITERIA, compute_grade, export_kpi_csv_text, parse_kpi_csv_text, parse_kpi_file_bytes
from app.kpi_xlsx import build_kpi_export_xlsx, build_kpi_template_xlsx
from app.mailer import (
    CANDIDATE_NOTIFY_STATUSES,
    build_candidate_status_email,
    build_employee_status_email,
    build_manager_approval_email,
    build_resignation_decision_email,
    get_email_settings,
    save_email_settings,
    send_email_message,
)
from app.normalizer import normalize_employee_fields, strip_accents_key
from app.security import (
    DEFAULT_ADMIN_USER,
    authenticate_user_credentials,
    check_rate_limit,
    get_allowed_cors_origins,
    get_app_auth_config,
    get_authenticated_session,
    get_client_ip,
    get_or_create_token_secret,
    hash_pin_pbkdf2,
    invalidate_auth_cache,
    is_manager_employee,
    is_subordinate_for_manager,
    resolve_manager_employee,
    resolve_manager_label,
    sign_app_session_token,
    sign_manager_magic_token,
    sign_manager_token,
    sign_session_token,
    verify_app_password,
    verify_manager_magic_token,
    verify_manager_token,
    verify_pin_pbkdf2,
)
from app.services import (
    apply_approved_request_to_attendance,
    backfill_hr_candidates_into_workspace,
    delete_hr_candidate_from_workspace,
    read_recruitment_firebase_config,
    rollback_request_from_attendance,
    rows_to_dicts,
    sync_all_employees_to_kpi,
    sync_employee_to_kpi,
    sync_hr_candidate_to_workspace,
    td_insert_snapshot,
    td_merge_lists,
    td_now_ms,
    td_prune_deleted,
    td_read_workspace,
    td_save_workspace,
    upsert_external_candidates,
)

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
_EMBEDDED_RECRUITMENT_DIR = BASE_DIR / "tuyen_dung"
_SIBLING_RECRUITMENT_DIR = BASE_DIR.parent / "he-thong-tuyen-dung"
RECRUITMENT_DIR = _EMBEDDED_RECRUITMENT_DIR if _EMBEDDED_RECRUITMENT_DIR.exists() else _SIBLING_RECRUITMENT_DIR

_TD_SYNC_LOCK = threading.Lock()


def _default_month(month: Optional[str] = None) -> str:
    return (month or "").strip() or date.today().strftime("%Y-%m")


def _auth_ctx(request: Request) -> Dict[str, Any]:
    ctx = getattr(request.state, "auth", None)
    if ctx:
        return ctx
    sess = get_authenticated_session(request, get_conn)
    if not sess:
        raise HTTPException(status_code=401, detail="Vui lòng đăng nhập để tiếp tục")
    request.state.auth = sess
    return sess


def _cid(request: Request) -> int:
    return int(_auth_ctx(request)["company_id"])


def _actor(request: Request) -> str:
    return str(_auth_ctx(request).get("username") or "admin")


def _company(request: Request) -> Dict[str, Any]:
    return dict(_auth_ctx(request).get("company") or {})


def _company_code_prefix(request: Request) -> str:
    comp = _company(request)
    raw = str(comp.get("code_prefix") or "NV-").strip().upper()
    if not raw:
        return "NV-"
    return raw if raw.endswith("-") else f"{raw}-"


def _resolve_public_company(conn: Any, company_slug: str = "") -> Dict[str, Any]:
    slug_clean = (company_slug or "").strip().lower()
    if slug_clean:
        comp = get_company_by_slug(conn, slug_clean)
        if not comp:
            raise HTTPException(status_code=404, detail=f"Không tìm thấy công ty với mã '{slug_clean}'")
        return comp
    return ensure_default_company(conn)


def _assert_emp_in_company(conn: Any, emp_id: int, cid: int) -> Any:
    row = conn.execute("SELECT * FROM employees WHERE id=? AND company_id=?", (emp_id, cid)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
    return row


@asynccontextmanager
async def lifespan(_: FastAPI):
    conn = get_conn()
    try:
        init_schema(conn)
    finally:
        conn.close()
    yield


app = FastAPI(title="Hệ thống Quản trị Nhân sự, KPI & Tuyển dụng (Đa công ty)", lifespan=lifespan)


@app.middleware("http")
async def security_and_auth_middleware(request: Request, call_next):
    path = request.url.path
    is_auth_exempt = (
        path == "/api/health"
        or path.startswith("/api/public/")
        or path.startswith("/api/auth/")
    )
    if path.startswith("/api/") and not is_auth_exempt and request.method != "OPTIONS":
        sess = get_authenticated_session(request, get_conn)
        if not sess:
            return JSONResponse(
                status_code=401,
                content={"detail": "Vui lòng đăng nhập để tiếp tục", "auth_required": True},
            )
        request.state.auth = sess

    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if request.method == "GET":
        is_html_entry = (
            path in ("/", "/nop-don", "/nop-don/", "/quan-ly", "/quan-ly/", "/tuyen-dung", "/tuyen-dung/")
            or path.endswith(".html")
        )
        if is_html_entry:
            resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
            resp.headers["Pragma"] = "no-cache"
        elif path.startswith("/static/") or path.startswith("/tuyen-dung/"):
            if "/vendor/" in path or "v=" in (request.url.query or ""):
                resp.headers.setdefault("Cache-Control", "public, max-age=31536000, immutable")
            else:
                resp.headers.setdefault("Cache-Control", "public, max-age=300")
    return resp


app.add_middleware(GZipMiddleware, minimum_size=500, compresslevel=5)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_cors_origins(),
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Manager-Token", "X-Auth-Token"],
)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
if RECRUITMENT_DIR.exists():
    app.mount("/tuyen-dung", StaticFiles(directory=str(RECRUITMENT_DIR), html=True), name="tuyen-dung")


@app.get("/api/health")
def health_check():
    return {"ok": True, "recruitment_mounted": RECRUITMENT_DIR.exists(), "multi_company": True}


class LoginIn(BaseModel):
    username: str = ""
    password: str


class RegisterCompanyIn(BaseModel):
    company_name: str = ""
    company_slug: str = ""
    short_name: str = ""
    code_prefix: str = ""
    username: str
    password: str
    display_name: str = ""
    address: str = ""
    hotline: str = ""
    director_name: str = ""
    auto_login: bool = True


class CompanyUpdateIn(BaseModel):
    name: str
    short_name: str = ""
    code_prefix: str = ""
    address: str = ""
    hotline: str = ""
    director_name: str = ""
    work_hours: str = "Thứ Hai – Thứ Bảy, 08:00 – 17:00"


class ChangeUsernameIn(BaseModel):
    new_username: str


class ChangePasswordIn(BaseModel):
    current_password: str
    new_username: str = ""
    new_password: str = ""


class DeleteAccountIn(BaseModel):
    current_password: str


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key="hr_session",
        value=token,
        max_age=7 * 86400,
        path="/",
        httponly=True,
        samesite="lax",
    )
    response.delete_cookie(key="hr_pin_session", path="/")


@app.get("/api/auth/status")
def auth_status(request: Request):
    sess = get_authenticated_session(request, get_conn)
    if sess:
        return {
            "authenticated": True,
            "username": sess["username"],
            "source": sess["source"],
            "company": sess["company"],
        }
    auth_cfg = get_app_auth_config(get_conn)
    return {
        "authenticated": False,
        "username": "",
        "source": auth_cfg["source"],
        "company": None,
    }


def _validate_account_username(raw_username: str) -> str:
    uname = re.sub(r"[\r\n\t\x00]+", " ", str(raw_username or "")).strip()
    if not uname:
        raise HTTPException(status_code=400, detail="Vui lòng nhập tên công ty")
    if len(uname) > 100:
        raise HTTPException(status_code=400, detail="Tên công ty tối đa 100 ký tự")
    return uname


def _company_user_username_exists(conn: Any, username: str, exclude_uid: Optional[int] = None) -> bool:
    target_cf = str(username or "").strip().casefold()
    rows = conn.execute("SELECT id, username FROM company_users").fetchall()
    for r in rows:
        if exclude_uid is not None and int(r["id"]) == int(exclude_uid):
            continue
        if str(r["username"] or "").strip().casefold() == target_cf:
            return True
    return False


@app.post("/api/auth/register")
def auth_register(payload: RegisterCompanyIn, request: Request, response: Response):
    check_rate_limit(f"app_register:{get_client_ip(request)}", max_requests=15, window_seconds=300)
    raw_u = (payload.username or "").strip() or (payload.company_name or "").strip()
    username = _validate_account_username(raw_u)
    password = str(payload.password or "")
    if len(password) < 6:
        raise HTTPException(status_code=400, detail="Mật khẩu phải có ít nhất 6 ký tự")

    raw_comp_name = re.sub(r"\s+", " ", (payload.company_name or "")).strip()
    comp_name = raw_comp_name or username
    short_name = re.sub(r"\s+", " ", (payload.short_name or "")).strip() or comp_name
    raw_prefix = re.sub(r"[^A-Za-z0-9-]", "", (payload.code_prefix or "").strip().upper())
    if raw_prefix:
        code_prefix = raw_prefix if raw_prefix.endswith("-") else f"{raw_prefix}-"
    else:
        code_prefix = derive_code_prefix(comp_name)

    explicit_slug = (payload.company_slug or "").strip()
    base_slug = slugify_company_name(explicit_slug or comp_name)
    if len(base_slug) < 2:
        base_slug = slugify_company_name(username) or "cong-ty"

    default_cfg = get_app_auth_config(get_conn)
    if not default_cfg.get("disabled") and username.casefold() == str(default_cfg["username"] or "").strip().casefold():
        raise HTTPException(status_code=400, detail="Tên công ty này đã được đăng ký, vui lòng chọn tên khác")

    conn = get_conn()
    try:
        if _company_user_username_exists(conn, username):
            raise HTTPException(status_code=400, detail="Tên công ty này đã được đăng ký, vui lòng chọn tên khác")

        slug = base_slug
        if explicit_slug:
            if get_company_by_slug(conn, slug):
                raise HTTPException(status_code=400, detail=f"Mã công ty '{slug}' đã được sử dụng, vui lòng chọn mã khác")
        else:
            suffix = 2
            while get_company_by_slug(conn, slug):
                slug = f"{base_slug[:34]}-{suffix}"
                suffix += 1

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur_c = conn.execute(
            """
            INSERT INTO companies (slug, name, short_name, code_prefix, address, hotline, director_name, work_hours, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'Thứ Hai – Thứ Bảy, 08:00 – 17:00', ?)
            """,
            (
                slug,
                comp_name,
                short_name,
                code_prefix,
                (payload.address or "").strip(),
                (payload.hotline or "").strip(),
                (payload.director_name or "").strip(),
                now_str,
            ),
        )
        new_cid = int(cur_c.lastrowid)
        pw_hash = hash_pin_pbkdf2(password)
        cred_ver = secrets.token_hex(6)
        display_name = (payload.display_name or "").strip() or username
        cur_u = conn.execute(
            """
            INSERT INTO company_users (company_id, username, display_name, password_hash, role, cred_ver, created_at)
            VALUES (?, ?, ?, ?, 'admin', ?, ?)
            """,
            (new_cid, username, display_name, pw_hash, cred_ver, now_str),
        )
        new_uid = int(cur_u.lastrowid)
        sec = get_or_create_token_secret(conn)
        log_audit(conn, username, "register_company", "company", new_cid, f"{comp_name} ({slug})", company_id=new_cid)
        conn.commit()
        comp_dict = get_company_by_id(conn, new_cid)
    finally:
        conn.close()

    invalidate_auth_cache()
    tok = ""
    if payload.auto_login:
        tok = sign_session_token(sec, new_cid, new_uid, username, cred_ver)
        _set_session_cookie(response, tok)
    return {
        "ok": True,
        "username": username,
        "source": "account",
        "company": comp_dict,
        "token": tok,
        "auto_logged_in": bool(payload.auto_login),
    }


@app.post("/api/auth/login")
def auth_login(payload: LoginIn, request: Request, response: Response):
    check_rate_limit(f"app_login:{get_client_ip(request)}", max_requests=25, window_seconds=300)
    has_user = bool((payload.username or "").strip())
    sess = authenticate_user_credentials(get_conn, payload.username, payload.password)
    conn = get_conn()
    try:
        if not sess:
            log_audit(conn, get_client_ip(request), "login_failed", "auth", "", f"Đăng nhập thất bại ({payload.username or 'default'})")
            conn.commit()
            err_msg = "Tài khoản hoặc mật khẩu không chính xác" if has_user else "Mật khẩu không chính xác"
            raise HTTPException(status_code=401, detail=err_msg)
        tok = sign_app_session_token(sess)
        _set_session_cookie(response, tok)
        log_audit(
            conn,
            sess["username"],
            "login_success",
            "auth",
            "",
            f"Đăng nhập thành công ({sess['company']['slug']})",
            company_id=sess["company_id"],
        )
        conn.commit()
        return {
            "ok": True,
            "username": sess["username"],
            "source": sess["source"],
            "company": sess["company"],
            "token": tok,
        }
    finally:
        conn.close()


@app.post("/api/auth/logout")
def auth_logout(response: Response):
    response.delete_cookie(key="hr_session", path="/")
    response.delete_cookie(key="hr_pin_session", path="/")
    return {"ok": True}


@app.post("/api/auth/change-username")
def auth_change_username(payload: ChangeUsernameIn, request: Request, response: Response):
    sess = get_authenticated_session(request, get_conn)
    if not sess:
        raise HTTPException(status_code=401, detail="Vui lòng đăng nhập trước khi đổi tên công ty")

    new_user = _validate_account_username(payload.new_username)
    cid = int(sess["company_id"])
    uid = int(sess["user_id"])

    if new_user == str(sess["username"] or ""):
        return {
            "ok": True,
            "username": new_user,
            "source": sess["source"],
            "company": sess["company"],
        }

    # Registered multi-company account
    if uid > 0:
        conn = get_conn()
        try:
            u_row = conn.execute(
                "SELECT * FROM company_users WHERE id=? AND company_id=?",
                (uid, cid),
            ).fetchone()
            if not u_row:
                raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản")
            if new_user.casefold() != str(u_row["username"]).strip().casefold():
                default_cfg = get_app_auth_config(get_conn)
                if not default_cfg.get("disabled") and new_user.casefold() == str(default_cfg["username"] or "").strip().casefold():
                    raise HTTPException(status_code=400, detail="Tên công ty này đã được sử dụng")
                if _company_user_username_exists(conn, new_user, exclude_uid=uid):
                    raise HTTPException(status_code=400, detail="Tên công ty này đã được sử dụng")

            new_ver = secrets.token_hex(6)
            conn.execute(
                "UPDATE company_users SET username=?, display_name=?, cred_ver=? WHERE id=? AND company_id=?",
                (new_user, new_user, new_ver, uid, cid),
            )
            conn.execute(
                "UPDATE companies SET name=?, short_name=? WHERE id=?",
                (new_user, new_user, cid),
            )
            updated_comp = get_company_by_id(conn, cid) or sess["company"]
            sec = get_or_create_token_secret(conn)
            log_audit(conn, new_user, "username_changed", "auth", uid, f"Đổi tên công ty từ {u_row['username']} sang {new_user}", company_id=cid)
            conn.commit()
        finally:
            conn.close()

        invalidate_auth_cache()
        tok = sign_session_token(sec, cid, uid, new_user, new_ver)
        _set_session_cookie(response, tok)
        return {"ok": True, "username": new_user, "source": "account", "company": updated_comp, "token": tok}

    # Company #1 admin (saved in DB, taking precedence over any env/default)
    conn = get_conn()
    try:
        if _company_user_username_exists(conn, new_user):
            raise HTTPException(status_code=400, detail="Tên công ty này đã được sử dụng")

        conn.execute(
            "INSERT INTO sync_meta (company_id, key, value) VALUES (?, 'admin_username', ?) "
            "ON CONFLICT(company_id, key) DO UPDATE SET value=excluded.value",
            (DEFAULT_COMPANY_ID, new_user),
        )
        if new_user.casefold() != DEFAULT_ADMIN_USER.casefold():
            conn.execute(
                "UPDATE companies SET name=?, short_name=? WHERE id=?",
                (new_user, new_user, DEFAULT_COMPANY_ID),
            )
        log_audit(conn, new_user, "username_changed", "auth", "", f"Đổi tên công ty từ {sess['username']} sang {new_user}", company_id=DEFAULT_COMPANY_ID)
        conn.commit()
    finally:
        conn.close()

    invalidate_auth_cache()
    new_cfg = get_app_auth_config(get_conn)
    tok = sign_app_session_token(new_cfg)
    _set_session_cookie(response, tok)
    return {"ok": True, "username": new_cfg["username"], "source": new_cfg["source"], "company": new_cfg["company"], "token": tok}


@app.post("/api/auth/change-password")
def auth_change_password(payload: ChangePasswordIn, request: Request, response: Response):
    sess = get_authenticated_session(request, get_conn)
    if not sess:
        raise HTTPException(status_code=401, detail="Vui lòng đăng nhập trước khi đổi mật khẩu")

    new_pw = str(payload.new_password or "")
    wants_pw_change = bool(new_pw)
    if wants_pw_change and len(new_pw) < 6:
        raise HTTPException(status_code=400, detail="Mật khẩu mới phải có ít nhất 6 ký tự")

    cid = int(sess["company_id"])
    uid = int(sess["user_id"])

    # Registered multi-company account
    if uid > 0:
        conn = get_conn()
        try:
            u_row = conn.execute(
                "SELECT * FROM company_users WHERE id=? AND company_id=?",
                (uid, cid),
            ).fetchone()
            if not u_row or not verify_pin_pbkdf2(payload.current_password, str(u_row["password_hash"] or "")):
                raise HTTPException(status_code=400, detail="Mật khẩu hiện tại không chính xác")

            new_user = _validate_account_username(payload.new_username or u_row["username"])
            wants_user_change = new_user != str(u_row["username"])
            if not wants_pw_change and not wants_user_change:
                raise HTTPException(status_code=400, detail="Vui lòng nhập mật khẩu mới (tối thiểu 6 ký tự) hoặc tên công ty mới")

            if new_user.casefold() != str(u_row["username"]).strip().casefold():
                default_cfg = get_app_auth_config(get_conn)
                if not default_cfg.get("disabled") and new_user.casefold() == str(default_cfg["username"] or "").strip().casefold():
                    raise HTTPException(status_code=400, detail="Tên công ty này đã được sử dụng")
                if _company_user_username_exists(conn, new_user, exclude_uid=uid):
                    raise HTTPException(status_code=400, detail="Tên công ty này đã được sử dụng")

            hashed = hash_pin_pbkdf2(new_pw) if wants_pw_change else str(u_row["password_hash"])
            new_ver = secrets.token_hex(6)
            conn.execute(
                "UPDATE company_users SET username=?, display_name=?, password_hash=?, cred_ver=? WHERE id=? AND company_id=?",
                (new_user, new_user, hashed, new_ver, uid, cid),
            )
            if wants_user_change:
                conn.execute("UPDATE companies SET name=?, short_name=? WHERE id=?", (new_user, new_user, cid))
            updated_comp = get_company_by_id(conn, cid) or sess["company"]
            sec = get_or_create_token_secret(conn)
            log_audit(conn, new_user, "password_changed" if wants_pw_change else "username_changed", "auth", uid, "Cập nhật thông tin tài khoản", company_id=cid)
            conn.commit()
        finally:
            conn.close()

        invalidate_auth_cache()
        tok = sign_session_token(sec, cid, uid, new_user, new_ver)
        _set_session_cookie(response, tok)
        return {"ok": True, "username": new_user, "source": "account", "company": updated_comp, "token": tok}

    # Company #1 admin (DB changes always take precedence over env/default)
    auth_cfg = get_app_auth_config(get_conn)
    if not verify_app_password(auth_cfg, payload.current_password):
        raise HTTPException(status_code=400, detail="Mật khẩu hiện tại không chính xác")

    new_user = _validate_account_username(payload.new_username or auth_cfg["username"])
    wants_user_change = new_user != str(auth_cfg["username"])
    if not wants_pw_change and not wants_user_change:
        raise HTTPException(status_code=400, detail="Vui lòng nhập mật khẩu mới (tối thiểu 6 ký tự) hoặc tên công ty mới")

    conn = get_conn()
    try:
        if wants_user_change and _company_user_username_exists(conn, new_user):
            raise HTTPException(status_code=400, detail="Tên công ty này đã được sử dụng")

        stmts = [
            (
                "INSERT INTO sync_meta (company_id, key, value) VALUES (?, 'admin_username', ?) "
                "ON CONFLICT(company_id, key) DO UPDATE SET value=excluded.value",
                (DEFAULT_COMPANY_ID, new_user),
            ),
        ]
        if wants_user_change and new_user.casefold() != DEFAULT_ADMIN_USER.casefold():
            stmts.append(
                (
                    "UPDATE companies SET name=?, short_name=? WHERE id=?",
                    (new_user, new_user, DEFAULT_COMPANY_ID),
                )
            )
        if wants_pw_change:
            hashed = hash_pin_pbkdf2(new_pw)
            stmts.extend([
                (
                    "INSERT INTO sync_meta (company_id, key, value) VALUES (?, 'admin_password_hash', ?) "
                    "ON CONFLICT(company_id, key) DO UPDATE SET value=excluded.value",
                    (DEFAULT_COMPANY_ID, hashed),
                ),
                ("DELETE FROM sync_meta WHERE company_id=? AND key='admin_pin_hash'", (DEFAULT_COMPANY_ID,)),
            ])
        exec_batch(conn, stmts)
        log_audit(conn, new_user, "password_changed" if wants_pw_change else "username_changed", "auth", "", "Cập nhật thông tin tài khoản hệ thống", company_id=DEFAULT_COMPANY_ID)
        conn.commit()
    finally:
        conn.close()

    invalidate_auth_cache()
    new_cfg = get_app_auth_config(get_conn)
    tok = sign_app_session_token(new_cfg)
    _set_session_cookie(response, tok)
    return {"ok": True, "username": new_cfg["username"], "source": new_cfg["source"], "company": new_cfg["company"], "token": tok}


@app.post("/api/auth/delete-account")
def auth_delete_account(payload: DeleteAccountIn, request: Request, response: Response):
    sess = get_authenticated_session(request, get_conn)
    if not sess:
        raise HTTPException(status_code=401, detail="Vui lòng đăng nhập trước khi xóa tài khoản")

    cid = int(sess["company_id"])
    uid = int(sess["user_id"])

    conn = get_conn()
    try:
        if uid > 0:
            u_row = conn.execute(
                "SELECT * FROM company_users WHERE id=? AND company_id=?",
                (uid, cid),
            ).fetchone()
            if not u_row or not verify_pin_pbkdf2(payload.current_password, str(u_row["password_hash"] or "")):
                raise HTTPException(status_code=400, detail="Mật khẩu hiện tại không chính xác")
        else:
            auth_cfg = get_app_auth_config(get_conn)
            if not verify_app_password(auth_cfg, payload.current_password):
                raise HTTPException(status_code=400, detail="Mật khẩu hiện tại không chính xác")

        stmts = [
            ("DELETE FROM payroll WHERE company_id=?", (cid,)),
            ("DELETE FROM rewards_discipline WHERE company_id=?", (cid,)),
            ("DELETE FROM kpi_evaluations WHERE company_id=?", (cid,)),
            ("DELETE FROM hr_requests WHERE company_id=?", (cid,)),
            ("DELETE FROM attendance WHERE company_id=?", (cid,)),
            ("DELETE FROM social_insurance WHERE company_id=?", (cid,)),
            ("DELETE FROM contracts WHERE company_id=?", (cid,)),
            ("DELETE FROM candidates WHERE company_id=?", (cid,)),
            ("DELETE FROM resignation_documents WHERE company_id=?", (cid,)),
            ("DELETE FROM employees WHERE company_id=?", (cid,)),
            ("DELETE FROM recruitment_candidates WHERE company_id=?", (cid,)),
            ("DELETE FROM recruitment_bank WHERE company_id=?", (cid,)),
            ("DELETE FROM recruitment_deleted WHERE company_id=?", (cid,)),
            ("DELETE FROM recruitment_snapshots WHERE company_id=?", (cid,)),
            ("DELETE FROM recruitment_settings WHERE company_id=?", (cid,)),
            ("DELETE FROM audit_logs WHERE company_id=?", (cid,)),
            ("DELETE FROM sync_meta WHERE company_id=?", (cid,)),
            ("DELETE FROM company_users WHERE company_id=?", (cid,)),
            ("DELETE FROM companies WHERE id=?", (cid,)),
        ]
        if uid == 0:
            stmts.append(
                (
                    "INSERT INTO system_meta (key, value) VALUES ('default_admin_disabled', '1') "
                    "ON CONFLICT(key) DO UPDATE SET value='1'",
                    (),
                )
            )
        exec_batch(conn, stmts)
        conn.commit()
    finally:
        conn.close()

    invalidate_auth_cache()
    response.delete_cookie(key="hr_session", path="/")
    response.delete_cookie(key="hr_pin_session", path="/")
    return {"ok": True, "deleted": True}


@app.get("/api/company")
def get_current_company(request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        comp = get_company_by_id(conn, cid) or ensure_default_company(conn)
        return {"ok": True, "company": comp}
    finally:
        conn.close()


@app.put("/api/company")
def update_current_company(payload: CompanyUpdateIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    name = re.sub(r"\s+", " ", (payload.name or "")).strip()
    if len(name) < 2:
        raise HTTPException(status_code=400, detail="Tên công ty cần tối thiểu 2 ký tự")
    short_name = re.sub(r"\s+", " ", (payload.short_name or "")).strip() or name
    raw_prefix = re.sub(r"[^A-Za-z0-9-]", "", (payload.code_prefix or "").strip().upper())
    code_prefix = (raw_prefix if raw_prefix.endswith("-") else f"{raw_prefix}-") if raw_prefix else ""

    conn = get_conn()
    try:
        cur_comp = get_company_by_id(conn, cid) or ensure_default_company(conn)
        final_prefix = code_prefix or cur_comp.get("code_prefix") or "NV-"
        conn.execute(
            """
            UPDATE companies SET
                name=?, short_name=?, code_prefix=?, address=?, hotline=?, director_name=?, work_hours=?
            WHERE id=?
            """,
            (
                name,
                short_name,
                final_prefix,
                (payload.address or "").strip(),
                (payload.hotline or "").strip(),
                (payload.director_name or "").strip(),
                (payload.work_hours or "").strip() or "Thứ Hai – Thứ Bảy, 08:00 – 17:00",
                cid,
            ),
        )
        log_audit(conn, actor, "update_company", "company", cid, name, company_id=cid)
        conn.commit()
        updated = get_company_by_id(conn, cid)
    finally:
        conn.close()

    invalidate_auth_cache()
    return {"ok": True, "company": updated}


@app.get("/api/public/company-info")
def public_company_info(c: str = ""):
    conn = get_conn()
    try:
        comp = _resolve_public_company(conn, c)
        return {
            "ok": True,
            "slug": comp["slug"],
            "name": comp["name"],
            "short_name": comp["short_name"] or comp["name"],
        }
    finally:
        conn.close()


# ---------- Pydantic Models ----------

class EmployeeIn(BaseModel):
    code: Optional[str] = None
    full_name: str
    gender: str = "Nam"
    dob: str = ""
    cccd: str = ""
    cccd_date: str = ""
    cccd_place: str = "Cục CSQLHC về TTXH"
    phone: str = ""
    email: str = ""
    contact_other: str = ""
    address: str = ""
    department: str
    position: str
    manager_name: str = ""
    manager_pin: Optional[str] = None
    join_date: str = ""
    status: str = "Đang làm việc"
    base_salary: int = 9000000
    allowance: int = 1500000
    bank_account: str = ""
    bank_name: str = "MB Bank"
    notes: str = ""


class EmployeeImportIn(BaseModel):
    rows: List[Dict[str, Any]] = Field(default_factory=list)
    update_existing: bool = True


class DocTemplateIn(BaseModel):
    label: str = ""
    title: str = ""
    subtitle: str = ""
    legal_basis: str = ""
    body: str = ""
    footer: str = ""
    signer_title: str = ""
    company_name: str = ""
    company_address: str = ""
    director_name: str = ""
    director_title: str = ""


class ContractIn(BaseModel):
    contract_no: Optional[str] = None
    employee_id: int
    contract_type: str
    signed_date: str
    start_date: str
    end_date: str = ""
    salary: int
    status: str = "Đang hiệu lực"
    notes: str = ""


class ContractRenewIn(BaseModel):
    contract_type: str
    start_date: str
    end_date: str = ""
    salary: int
    notes: str = ""


class BhxhIn(BaseModel):
    employee_id: int
    bhxh_code: str
    join_month: str
    salary_base: int
    company_rate: float = 21.5
    employee_rate: float = 10.5
    status: str = "Đang tham gia"
    change_type: str = "Ổn định"
    change_month: str = ""
    notes: str = ""


class CandidateIn(BaseModel):
    full_name: str
    dob: str = ""
    address: str = ""
    phone: str = ""
    email: str = ""
    education: str = ""
    experience: str = ""
    position: str
    department: str = "CN Mê Linh"
    source: str = "TopCV"
    interview_date: str = ""
    interviewer: str = ""
    status: str = "Đang đánh giá"
    rating: int = 0
    expected_salary: int = 9000000
    notes: str = ""


class CandidateHireIn(BaseModel):
    department: Optional[str] = None
    position: Optional[str] = None
    base_salary: Optional[int] = None
    allowance: int = 1500000
    contract_type: str = "Thử việc"
    join_date: Optional[str] = None
    cccd: str = ""


class CandidateCustomEmailIn(BaseModel):
    to_email: str
    full_name: str
    position: str = ""
    department: str = ""
    email_type: str = "interview"  # "interview" | "offer" | "reject" | "no_show"
    interview_time: str = ""
    interview_location: str = "Mê Linh, Hà Nội (gần Big C Mê Linh)"
    confirm_deadline: str = ""
    hcns_phone: str = "0969732966"
    start_date: str = ""
    work_location: str = "Công ty cổ phần đầu tư ô tô Đông Nam"
    work_hours: str = "Thứ Hai – Thứ Bảy, 08:00 – 17:00"
    official_salary: str = ""
    probation_salary: str = "2 tháng"
    candidate_id: Optional[int] = None
    external_id: str = ""
    update_status: bool = True


class BridgeSyncIn(BaseModel):
    candidates: List[Dict[str, Any]]
    source: str = "he-thong-tuyen-dung"


class AttendanceIn(BaseModel):
    employee_id: int
    month: str
    standard_days: float = 26
    actual_days: float = 26
    late_count: int = 0
    early_count: int = 0
    paid_leave_days: float = 0
    unpaid_leave_days: float = 0
    ot_hours: float = 0
    notes: str = ""


class HrRequestIn(BaseModel):
    employee_id: int
    request_type: str
    sub_type: str = ""
    start_date: str
    end_date: str = ""
    duration_text: str = ""
    days_or_hours: float = Field(default=0, ge=0)
    location: str = ""
    attachment_note: str = ""
    reason: str = ""
    approver: str = "Phòng HCNS"


class HrRequestReviewIn(BaseModel):
    status: str
    review_note: str = ""


class KpiScoreIn(BaseModel):
    month: str
    employee_id: int
    employee_name: Optional[str] = None
    department: Optional[str] = None
    sync_employee_profile: bool = True
    c1_sales: float = Field(default=0, ge=0, le=30)
    c2_care: float = Field(default=0, ge=0, le=5)
    c3_info: float = Field(default=0, ge=0, le=10)
    c4_hot: float = Field(default=0, ge=0, le=5)
    c5_mkt_daily: float = Field(default=0, ge=0, le=10)
    c6_mkt_system: float = Field(default=0, ge=0, le=10)
    c7_delivery: float = Field(default=0, ge=0, le=10)
    c8_late: float = Field(default=10, ge=0, le=10)
    c9_absence: float = Field(default=5, ge=0, le=5)
    c10_teamwork: float = Field(default=5, ge=0, le=5)
    unranked: int = 0
    over_3_absences: int = 0
    comment: str = ""


class KpiQuickAddEmployeeIn(BaseModel):
    month: str
    employee_id: Optional[int] = None
    full_name: Optional[str] = None
    department: Optional[str] = None
    position: Optional[str] = "Nhân viên Kinh doanh"


class RewardDisciplineIn(BaseModel):
    decision_no: Optional[str] = None
    employee_id: int
    category: str
    action_type: str
    month: str
    decision_date: str
    amount: int = Field(default=0, ge=0)
    reason: str = ""
    approver: str = "Giám đốc Kinh doanh"


class PayrollCalcIn(BaseModel):
    month: str
    bonus_a: int = Field(default=DEFAULT_KPI_BONUSES["A"], ge=0)
    bonus_b: int = Field(default=DEFAULT_KPI_BONUSES["B"], ge=0)
    bonus_c: int = Field(default=DEFAULT_KPI_BONUSES["C"], ge=0)
    bonus_d: int = Field(default=DEFAULT_KPI_BONUSES["D"], ge=0)
    force: bool = False


class PayrollStatusIn(BaseModel):
    month: str
    status: str


class PublicRequestIn(BaseModel):
    company_slug: str = ""
    employee_code: str = ""
    full_name: str = ""
    phone: str = ""
    manager_name: str = ""
    request_type: str
    sub_type: str = ""
    start_date: str
    end_date: str = ""
    duration_text: str = ""
    days_or_hours: float = Field(default=1, ge=0)
    reason: str


class PublicRequestLookupIn(BaseModel):
    company_slug: str = ""
    request_id: int
    verify: str


class ManagerLoginIn(BaseModel):
    company_slug: str = ""
    code_or_name: str
    phone: str
    pin: str = ""


class ManagerMagicLoginIn(BaseModel):
    token: str


class EmailSettingsIn(BaseModel):
    enabled: bool = True
    provider: str = "smtp"
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 465
    smtp_user: str = ""
    smtp_password: Optional[str] = None
    smtp_from: str = ""
    resend_api_key: Optional[str] = None
    public_base_url: str = ""
    clear_smtp_password: bool = False
    clear_resend_key: bool = False


class EmailTestIn(BaseModel):
    to_email: str


class ResignationDecisionEmailIn(BaseModel):
    doc_no: str = ""
    sign_date: str = ""
    effective_date: str = ""
    reason: str = ""
    to_email: str = ""


class ManagerSetPinIn(BaseModel):
    pin: str


class ManagerDecisionIn(BaseModel):
    action: str
    note: str = ""


class ManagerSubmitRequestIn(BaseModel):
    employee_id: int
    request_type: str
    sub_type: str = ""
    start_date: str
    end_date: str = ""
    duration_text: str = ""
    days_or_hours: float = Field(default=1, ge=0)
    reason: str


class RecruitmentWorkspaceSyncIn(BaseModel):
    data: List[Dict[str, Any]] = Field(default_factory=list)
    customBank: Dict[str, Any] = Field(default_factory=dict)
    deletedIds: Dict[str, Any] = Field(default_factory=dict)
    lastSyncTs: int = 0
    createSnapshot: bool = False
    snapshotLabel: str = "Tự động sao lưu"
    device: str = "Trình duyệt"
    forceRestore: bool = False


class RecruitmentSnapshotIn(BaseModel):
    timestamp: Optional[int] = None
    savedAt: str = ""
    device: str = "Trình duyệt"
    label: str = "Sao lưu thủ công"
    count: Optional[int] = None
    data: List[Dict[str, Any]] = Field(default_factory=list)
    customBank: Dict[str, Any] = Field(default_factory=dict)
    deletedIds: Dict[str, Any] = Field(default_factory=dict)


class RecruitmentPinIn(BaseModel):
    pinHash: str = ""


class ParseCvTextIn(BaseModel):
    text: str


# ---------- Root & Public Portals ----------

@app.get("/")
def serve_index():
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/nop-don")
@app.get("/nop-don/")
def serve_public_request_portal():
    return FileResponse(str(STATIC_DIR / "nop-don.html"))


@app.get("/quan-ly")
@app.get("/quan-ly/")
def serve_manager_portal():
    return FileResponse(str(STATIC_DIR / "quan-ly.html"))


def _resolve_public_base_url(request: Request, configured_url: str = "") -> str:
    cfg = (configured_url or "").strip().rstrip("/")
    if cfg:
        return cfg
    proto = (request.headers.get("X-Forwarded-Proto") or request.url.scheme or "http").split(",")[0].strip()
    host = (request.headers.get("X-Forwarded-Host") or request.headers.get("Host") or "").split(",")[0].strip()
    if host:
        return f"{proto}://{host}"
    return str(request.base_url).rstrip("/")


def _mask_email(email: str) -> str:
    if "@" not in (email or ""):
        return ""
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        return f"{local[0]}*@{domain}"
    return f"{local[:2]}***@{domain}"


def _send_email_and_audit(
    settings: Dict[str, Any],
    to_email: str,
    subject: str,
    html_body: str,
    text_body: str,
    entity_id: Any,
    entity_type: str = "hr_request",
    company_id: int = DEFAULT_COMPANY_ID,
    company: Optional[Dict[str, Any]] = None,
) -> None:
    ok, detail = send_email_message(settings, to_email, subject, html_body, text_body, company=company)
    conn = get_conn()
    try:
        log_audit(
            conn,
            "mailer",
            "email_sent" if ok else "email_failed",
            entity_type,
            entity_id,
            f"to={to_email}; {detail}",
            company_id=company_id,
        )
        conn.commit()
    finally:
        conn.close()


def _queue_candidate_status_email(
    conn: Any,
    background_tasks: BackgroundTasks,
    cand_data: Dict[str, Any],
    new_status: str,
    old_status: str = "",
    join_date: str = "",
    extra: Optional[Dict[str, Any]] = None,
    company_id: int = DEFAULT_COMPANY_ID,
    company: Optional[Dict[str, Any]] = None,
) -> bool:
    st_clean = str(new_status or "").strip()
    if st_clean not in CANDIDATE_NOTIFY_STATUSES or st_clean == str(old_status or "").strip():
        return False
    cand_email = str(cand_data.get("email") or "").strip()
    if not cand_email or "@" not in cand_email:
        return False
    cfg = get_email_settings(conn, include_secrets=True, company_id=company_id)
    if not cfg.get("enabled"):
        return False
    comp = company or get_company_by_id(conn, company_id)
    subj, html_body, text_body = build_candidate_status_email(
        cand_data, st_clean, join_date=join_date, extra=extra, company=comp
    )
    cand_ref = cand_data.get("id") or cand_data.get("candidate_id") or cand_data.get("full_name") or ""
    background_tasks.add_task(
        _send_email_and_audit, cfg, cand_email, subj, html_body, text_body, cand_ref, "candidate", company_id, comp
    )
    return True


@app.post("/api/public/requests")
def submit_public_hr_request(payload: PublicRequestIn, request: Request, background_tasks: BackgroundTasks):
    check_rate_limit(f"pub_req:{get_client_ip(request)}", max_requests=25, window_seconds=300)
    code_q = (payload.employee_code or "").strip()
    name_q = re.sub(r"\s+", " ", (payload.full_name or "")).strip()
    phone_q = re.sub(r"\D+", "", payload.phone or "")
    if not code_q and not name_q:
        raise HTTPException(status_code=400, detail="Vui lòng nhập Mã nhân viên hoặc Họ và tên")
    if not (payload.reason or "").strip():
        raise HTTPException(status_code=400, detail="Vui lòng nhập lý do chi tiết")
    end_date = (payload.end_date or "").strip() or payload.start_date.strip()
    if payload.start_date.strip() and end_date and end_date < payload.start_date.strip():
        raise HTTPException(status_code=400, detail="Ngày kết thúc không được nhỏ hơn ngày bắt đầu")

    conn = get_conn()
    try:
        comp = _resolve_public_company(conn, payload.company_slug)
        cid = int(comp["id"])

        emp = None
        if code_q:
            emp = conn.execute(
                "SELECT * FROM employees WHERE company_id=? AND LOWER(code)=LOWER(?)",
                (cid, code_q),
            ).fetchone()
        if not emp and phone_q:
            for r in conn.execute("SELECT * FROM employees WHERE company_id=? AND phone != ''", (cid,)).fetchall():
                if re.sub(r"\D+", "", str(r["phone"] or "")) == phone_q:
                    r_name = re.sub(r"\s+", " ", str(r["full_name"] or "")).strip()
                    if not name_q or name_q.lower() == r_name.lower():
                        emp = r
                        break
        if not emp and name_q and not phone_q:
            matches = conn.execute(
                "SELECT * FROM employees WHERE company_id=? AND LOWER(TRIM(full_name))=LOWER(?)",
                (cid, name_q),
            ).fetchall()
            if len(matches) == 1:
                emp = matches[0]
            elif len(matches) > 1:
                raise HTTPException(status_code=400, detail="Có nhiều nhân sự trùng tên, vui lòng nhập thêm Mã NV hoặc SĐT")

        if not emp:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy hồ sơ nhân sự khớp chính xác Họ tên / SĐT / Mã NV. Vui lòng kiểm tra lại với HCNS.",
            )

        now_str = date.today().isoformat()
        rcode = generate_unique_code(conn, "hr_requests", "request_code", f"DN-{date.today().year}-", width=3, company_id=cid)
        mgr_emp = resolve_manager_employee(conn, emp, payload.manager_name)
        mgr_label = (mgr_emp["full_name"] if mgr_emp else "") or resolve_manager_label(conn, emp, payload.manager_name)
        duration_text = (payload.duration_text or f"{payload.days_or_hours:g} ngày").strip()
        cur = conn.execute(
            """
            INSERT INTO hr_requests (
                company_id, request_code, employee_id, request_type, sub_type, start_date, end_date,
                duration_text, days_or_hours, reason, status, approver,
                manager_approver, manager_reviewed_at, manager_note, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Chờ quản lý duyệt', 'Phòng HCNS', ?, '', '', ?)
            """,
            (
                cid,
                rcode,
                emp["id"],
                payload.request_type.strip(),
                (payload.sub_type or "").strip(),
                payload.start_date.strip(),
                end_date,
                duration_text,
                float(payload.days_or_hours or 1),
                payload.reason.strip(),
                mgr_label,
                now_str,
            ),
        )
        req_id = cur.lastrowid
        log_audit(conn, emp["full_name"], "public_submit", "hr_request", req_id, f"{rcode} ({payload.request_type})", company_id=cid)

        email_status: Dict[str, Any] = {"queued": False, "to": "", "reason": ""}
        email_cfg = get_email_settings(conn, include_secrets=True, company_id=cid)
        mgr_email = str((mgr_emp or {}).get("email") or "").strip()
        if not email_cfg.get("enabled"):
            email_status["reason"] = "Chưa bật cấu hình gửi email"
        elif not mgr_emp:
            email_status["reason"] = "Chưa xác định được quản lý trực tiếp"
        elif not mgr_email or "@" not in mgr_email:
            email_status["reason"] = f"Quản lý {mgr_label} chưa có email trong hồ sơ"
        else:
            ml_token = sign_manager_magic_token(conn, mgr_emp["id"], company_id=cid)
            base_url = _resolve_public_base_url(request, email_cfg.get("public_base_url", ""))
            magic_link = f"{base_url}/quan-ly/?ml={ml_token}&req_id={req_id}"
            req_dict = {
                "id": req_id,
                "request_code": rcode,
                "request_type": payload.request_type.strip(),
                "sub_type": (payload.sub_type or "").strip(),
                "start_date": payload.start_date.strip(),
                "end_date": end_date,
                "duration_text": duration_text,
                "reason": payload.reason.strip(),
            }
            subj, html_body, text_body = build_manager_approval_email(req_dict, dict(emp), mgr_emp, magic_link, company=comp)
            background_tasks.add_task(_send_email_and_audit, email_cfg, mgr_email, subj, html_body, text_body, req_id, "hr_request", cid, comp)
            email_status = {"queued": True, "to": _mask_email(mgr_email), "reason": "Đang gửi email tới quản lý"}

        conn.commit()
        return {
            "ok": True,
            "request_id": req_id,
            "request_code": rcode,
            "employee_name": emp["full_name"],
            "department": emp["department"],
            "manager_approver": mgr_label,
            "status": "Chờ quản lý duyệt",
            "created_at": now_str,
            "email_notification": email_status,
        }
    finally:
        conn.close()


@app.post("/api/public/request-status")
def check_public_request_status(payload: PublicRequestLookupIn, request: Request):
    check_rate_limit(f"pub_lookup:{get_client_ip(request)}", max_requests=30, window_seconds=300)
    verify_raw = (payload.verify or "").strip()
    verify_digits = re.sub(r"\D+", "", verify_raw)
    if not verify_raw:
        raise HTTPException(status_code=400, detail="Vui lòng nhập SĐT hoặc Mã NV để xác minh")

    conn = get_conn()
    try:
        comp = _resolve_public_company(conn, payload.company_slug) if (payload.company_slug or "").strip() else None
        if comp:
            row = conn.execute(
                """
                SELECT r.id, r.request_code, r.request_type, r.sub_type, r.start_date, r.end_date,
                       r.duration_text, r.status, r.review_note, r.manager_approver, r.manager_reviewed_at,
                       r.manager_note, r.created_at,
                       e.code as emp_code, e.phone as emp_phone
                FROM hr_requests r
                JOIN employees e ON r.employee_id = e.id
                WHERE r.id = ? AND r.company_id = ?
                """,
                (payload.request_id, int(comp["id"])),
            ).fetchone()
        else:
            row = conn.execute(
                """
                SELECT r.id, r.request_code, r.request_type, r.sub_type, r.start_date, r.end_date,
                       r.duration_text, r.status, r.review_note, r.manager_approver, r.manager_reviewed_at,
                       r.manager_note, r.created_at,
                       e.code as emp_code, e.phone as emp_phone
                FROM hr_requests r
                JOIN employees e ON r.employee_id = e.id
                WHERE r.id = ?
                """,
                (payload.request_id,),
            ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy mã đơn này")

        emp_code = str(row["emp_code"] or "").strip()
        emp_phone_digits = re.sub(r"\D+", "", str(row["emp_phone"] or ""))
        code_ok = bool(emp_code and hmac.compare_digest(verify_raw.lower(), emp_code.lower()))
        phone_ok = bool(verify_digits and emp_phone_digits and hmac.compare_digest(verify_digits, emp_phone_digits))
        if not (code_ok or phone_ok):
            raise HTTPException(status_code=403, detail="Mã NV hoặc SĐT xác minh không khớp với đơn này")

        return {
            "ok": True,
            "id": row["id"],
            "request_code": row["request_code"],
            "request_type": row["request_type"],
            "sub_type": row["sub_type"],
            "start_date": row["start_date"],
            "end_date": row["end_date"],
            "duration_text": row["duration_text"],
            "status": row["status"],
            "manager_approver": row["manager_approver"] if "manager_approver" in row.keys() else "",
            "manager_reviewed_at": row["manager_reviewed_at"] if "manager_reviewed_at" in row.keys() else "",
            "manager_note": row["manager_note"] if "manager_note" in row.keys() else "",
            "review_note": row["review_note"],
            "created_at": row["created_at"],
        }
    finally:
        conn.close()


def _build_manager_session_payload(conn: Any, mgr_dict: Dict[str, Any]) -> Dict[str, Any]:
    cid = int(mgr_dict.get("company_id") or DEFAULT_COMPANY_ID)
    comp = get_company_by_id(conn, cid) or ensure_default_company(conn)
    stored_pin_hash = str(mgr_dict.get("manager_pin_hash") or "")
    all_emps = rows_to_dicts(
        conn.execute(
            "SELECT id, company_id, code, full_name, department, position, manager_name, status "
            "FROM employees WHERE company_id=? AND status != 'Đã nghỉ việc' ORDER BY id ASC",
            (cid,),
        ).fetchall()
    )
    team_members = [
        {k: e[k] for k in ("id", "code", "full_name", "department", "position")}
        for e in all_emps
        if is_subordinate_for_manager(mgr_dict, e)
    ]
    token = sign_manager_token(conn, mgr_dict["id"], company_id=cid)
    return {
        "ok": True,
        "token": token,
        "has_pin": bool(stored_pin_hash),
        "company": {
            "slug": comp["slug"],
            "name": comp["name"],
            "short_name": comp["short_name"] or comp["name"],
        },
        "manager": {
            "id": mgr_dict["id"],
            "code": mgr_dict["code"],
            "full_name": mgr_dict["full_name"],
            "department": mgr_dict["department"],
            "position": mgr_dict["position"],
        },
        "team_members": team_members,
    }


@app.post("/api/public/manager/login")
def manager_portal_login(payload: ManagerLoginIn, request: Request):
    ip = get_client_ip(request)
    ident = re.sub(r"\s+", " ", (payload.code_or_name or "")).strip()
    phone_q = re.sub(r"\D+", "", payload.phone or "")
    check_rate_limit(f"mgr_login:{ip}", max_requests=15, window_seconds=300)
    if not ident or not phone_q:
        raise HTTPException(status_code=400, detail="Vui lòng nhập Mã NV / Họ tên và Số điện thoại")

    conn = get_conn()
    try:
        comp = _resolve_public_company(conn, payload.company_slug)
        cid = int(comp["id"])
        candidates = conn.execute(
            "SELECT * FROM employees WHERE company_id=? AND (LOWER(code)=LOWER(?) OR LOWER(TRIM(full_name))=LOWER(?))",
            (cid, ident, ident),
        ).fetchall()
        if not candidates:
            raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ quản lý")

        phone_matches = [
            c for c in candidates
            if re.sub(r"\D+", "", str(c["phone"] or "")) == phone_q and phone_q
        ]
        if not phone_matches:
            raise HTTPException(status_code=401, detail="Số điện thoại xác minh không khớp")
        if len(phone_matches) > 1:
            raise HTTPException(status_code=400, detail="Có nhiều hồ sơ trùng tên và SĐT, vui lòng đăng nhập bằng Mã NV")

        mgr = phone_matches[0]
        if not is_manager_employee(conn, mgr):
            raise HTTPException(status_code=403, detail="Tài khoản này chưa được phân quyền chức danh Quản lý / Trưởng phòng")

        stored_pin_hash = str(mgr["manager_pin_hash"] or "") if "manager_pin_hash" in mgr.keys() else ""
        if stored_pin_hash:
            if not (payload.pin or "").strip():
                raise HTTPException(status_code=401, detail="Tài khoản này đã bật mã PIN bảo vệ, vui lòng nhập mã PIN")
            if not verify_pin_pbkdf2(payload.pin.strip(), stored_pin_hash):
                raise HTTPException(status_code=401, detail="Mã PIN quản lý không chính xác")

        return _build_manager_session_payload(conn, dict(mgr))
    finally:
        conn.close()


@app.post("/api/public/manager/magic-login")
def manager_portal_magic_login(payload: ManagerMagicLoginIn, request: Request):
    check_rate_limit(f"mgr_magic:{get_client_ip(request)}", max_requests=30, window_seconds=300)
    conn = get_conn()
    try:
        mgr_dict = verify_manager_magic_token(conn, payload.token)
        if not mgr_dict:
            raise HTTPException(status_code=401, detail="Liên kết duyệt nhanh đã hết hạn hoặc không hợp lệ")
        cid = int(mgr_dict.get("company_id") or DEFAULT_COMPANY_ID)
        log_audit(conn, mgr_dict["full_name"], "magic_login", "employee", mgr_dict["id"], "Đăng nhập từ link email", company_id=cid)
        conn.commit()
        return _build_manager_session_payload(conn, mgr_dict)
    finally:
        conn.close()


@app.post("/api/public/manager/set-pin")
def manager_set_pin(payload: ManagerSetPinIn, request: Request):
    token = request.headers.get("X-Manager-Token", "")
    pin = (payload.pin or "").strip()
    if pin and len(pin) < 4:
        raise HTTPException(status_code=400, detail="Mã PIN cần tối thiểu 4 ký tự")
    conn = get_conn()
    try:
        mgr = verify_manager_token(conn, token)
        if not mgr:
            raise HTTPException(status_code=401, detail="Phiên đăng nhập quản lý hết hạn hoặc không hợp lệ")
        cid = int(mgr.get("company_id") or DEFAULT_COMPANY_ID)
        pin_hash = hash_pin_pbkdf2(pin) if pin else ""
        conn.execute("UPDATE employees SET manager_pin_hash=? WHERE id=? AND company_id=?", (pin_hash, mgr["id"], cid))
        log_audit(conn, mgr["full_name"], "set_manager_pin", "employee", mgr["id"], "Bật/đổi PIN" if pin else "Tắt PIN", company_id=cid)
        conn.commit()
        return {"ok": True, "has_pin": bool(pin_hash)}
    finally:
        conn.close()


@app.get("/api/public/manager/requests")
def manager_list_team_requests(request: Request, status: str = ""):
    token = request.headers.get("X-Manager-Token", "")
    conn = get_conn()
    try:
        mgr = verify_manager_token(conn, token)
        if not mgr:
            raise HTTPException(status_code=401, detail="Phiên đăng nhập quản lý hết hạn hoặc không hợp lệ")
        cid = int(mgr.get("company_id") or DEFAULT_COMPANY_ID)

        rows = rows_to_dicts(
            conn.execute(
                """
                SELECT r.*, e.code as emp_code, e.full_name, e.department, e.position, e.manager_name
                FROM hr_requests r
                JOIN employees e ON r.employee_id = e.id
                WHERE r.company_id = ? AND e.company_id = ?
                ORDER BY r.id DESC
                """,
                (cid, cid),
            ).fetchall()
        )
        filtered = []
        for r in rows:
            emp_stub = {
                "id": r["employee_id"],
                "company_id": cid,
                "department": r["department"],
                "manager_name": r.get("manager_name", ""),
            }
            if is_subordinate_for_manager(mgr, emp_stub, r):
                if status and r["status"] != status:
                    continue
                filtered.append({
                    "id": r["id"],
                    "request_code": r["request_code"],
                    "employee_id": r["employee_id"],
                    "emp_code": r["emp_code"],
                    "full_name": r["full_name"],
                    "department": r["department"],
                    "position": r["position"],
                    "request_type": r["request_type"],
                    "sub_type": r["sub_type"],
                    "start_date": r["start_date"],
                    "end_date": r["end_date"],
                    "duration_text": r["duration_text"],
                    "days_or_hours": r["days_or_hours"],
                    "reason": r["reason"],
                    "status": r["status"],
                    "manager_approver": r.get("manager_approver", ""),
                    "manager_reviewed_at": r.get("manager_reviewed_at", ""),
                    "manager_note": r.get("manager_note", ""),
                    "review_note": r.get("review_note", ""),
                    "created_at": r["created_at"],
                })
        return {"ok": True, "rows": filtered}
    finally:
        conn.close()


@app.post("/api/public/manager/requests/{req_id}/decision")
def manager_decide_request(req_id: int, payload: ManagerDecisionIn, request: Request, background_tasks: BackgroundTasks):
    token = request.headers.get("X-Manager-Token", "")
    if payload.action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="Hành động không hợp lệ")
    conn = get_conn()
    try:
        mgr = verify_manager_token(conn, token)
        if not mgr:
            raise HTTPException(status_code=401, detail="Phiên đăng nhập quản lý hết hạn hoặc không hợp lệ")
        cid = int(mgr.get("company_id") or DEFAULT_COMPANY_ID)
        comp = get_company_by_id(conn, cid) or ensure_default_company(conn)

        row = conn.execute(
            """
            SELECT r.*, e.department, e.manager_name, e.full_name as emp_full_name, e.email as emp_email
            FROM hr_requests r JOIN employees e ON r.employee_id = e.id
            WHERE r.id = ? AND r.company_id = ? AND e.company_id = ?
            """,
            (req_id, cid, cid),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy đơn từ")
        row_d = dict(row)
        emp_stub = {
            "id": row_d["employee_id"],
            "company_id": cid,
            "department": row_d["department"],
            "manager_name": row_d.get("manager_name", ""),
        }
        if not is_subordinate_for_manager(mgr, emp_stub, row_d):
            raise HTTPException(status_code=403, detail="Bạn không quản lý nhân sự của đơn này")
        if row_d["status"] != "Chờ quản lý duyệt":
            raise HTTPException(status_code=400, detail="Đơn này đã được xử lý trước đó")

        new_status = "Chờ duyệt" if payload.action == "approve" else "Quản lý từ chối"
        today_str = date.today().isoformat()
        note_clean = (payload.note or "").strip()
        conn.execute(
            """
            UPDATE hr_requests SET
                status=?, manager_approver=?, manager_reviewed_at=?, manager_note=?
            WHERE id=? AND company_id=?
            """,
            (new_status, mgr["full_name"], today_str, note_clean, req_id, cid),
        )
        log_audit(conn, mgr["full_name"], f"manager_{payload.action}", "hr_request", req_id, new_status, company_id=cid)

        email_cfg = get_email_settings(conn, include_secrets=True, company_id=cid)
        emp_email = str(row_d.get("emp_email") or "").strip()
        if email_cfg.get("enabled") and emp_email and "@" in emp_email:
            base_url = _resolve_public_base_url(request, email_cfg.get("public_base_url", ""))
            portal_link = f"{base_url}/nop-don/?c={comp['slug']}" if cid != DEFAULT_COMPANY_ID else f"{base_url}/nop-don/"
            subj, html_body, text_body = build_employee_status_email(
                row_d,
                {"full_name": row_d.get("emp_full_name", "")},
                new_status,
                f"Quản lý ({mgr['full_name']})",
                note_clean,
                portal_link,
                company=comp,
            )
            background_tasks.add_task(_send_email_and_audit, email_cfg, emp_email, subj, html_body, text_body, req_id, "hr_request", cid, comp)

        conn.commit()
        return {"ok": True, "status": new_status, "manager_approver": mgr["full_name"], "manager_reviewed_at": today_str}
    finally:
        conn.close()


@app.post("/api/public/manager/submit-request")
def manager_submit_for_employee(payload: ManagerSubmitRequestIn, request: Request):
    token = request.headers.get("X-Manager-Token", "")
    if not (payload.reason or "").strip():
        raise HTTPException(status_code=400, detail="Vui lòng nhập lý do chi tiết")
    conn = get_conn()
    try:
        mgr = verify_manager_token(conn, token)
        if not mgr:
            raise HTTPException(status_code=401, detail="Phiên đăng nhập quản lý hết hạn hoặc không hợp lệ")
        cid = int(mgr.get("company_id") or DEFAULT_COMPANY_ID)

        emp = conn.execute("SELECT * FROM employees WHERE id=? AND company_id=?", (payload.employee_id, cid)).fetchone()
        if not emp:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        emp_d = dict(emp)
        if not is_subordinate_for_manager(mgr, emp_d):
            raise HTTPException(status_code=403, detail="Bạn không quản lý nhân sự này")

        now_str = date.today().isoformat()
        end_date = (payload.end_date or "").strip() or payload.start_date.strip()
        if end_date < payload.start_date.strip():
            raise HTTPException(status_code=400, detail="Ngày kết thúc không được nhỏ hơn ngày bắt đầu")
        rcode = generate_unique_code(conn, "hr_requests", "request_code", f"DN-{date.today().year}-", width=3, company_id=cid)
        cur = conn.execute(
            """
            INSERT INTO hr_requests (
                company_id, request_code, employee_id, request_type, sub_type, start_date, end_date,
                duration_text, days_or_hours, reason, status, approver,
                manager_approver, manager_reviewed_at, manager_note, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Chờ duyệt', 'Phòng HCNS', ?, ?, 'Quản lý trực tiếp lập & gửi lên', ?)
            """,
            (
                cid, rcode, emp_d["id"], payload.request_type.strip(), (payload.sub_type or "").strip(),
                payload.start_date.strip(), end_date,
                (payload.duration_text or f"{payload.days_or_hours:g} ngày").strip(),
                float(payload.days_or_hours or 1), payload.reason.strip(),
                mgr["full_name"], now_str, now_str,
            ),
        )
        log_audit(conn, mgr["full_name"], "manager_submit", "hr_request", cur.lastrowid, f"{rcode} cho {emp_d['full_name']}", company_id=cid)
        conn.commit()
        return {"ok": True, "request_id": cur.lastrowid, "request_code": rcode, "status": "Chờ duyệt"}
    finally:
        conn.close()


# ---------- Dashboard & Bootstrap ----------

def _build_dashboard_data(
    conn,
    month: Optional[str] = None,
    include_employees: bool = False,
    company_id: int = DEFAULT_COMPANY_ID,
) -> Dict[str, Any]:
    cid = int(company_id)
    active_month = _default_month(month)
    queries = [
        ("SELECT DISTINCT month FROM kpi_evaluations WHERE company_id=? ORDER BY month", (cid,)),
        ("SELECT COUNT(*) FROM employees WHERE company_id=? AND status IN ('Đang làm việc', 'Thử việc')", (cid,)),
        ("SELECT COUNT(*) FROM employees WHERE company_id=? AND status = 'Đã nghỉ việc'", (cid,)),
        (
            """
            SELECT c.*, e.full_name, e.code, e.department
            FROM contracts c JOIN employees e ON c.employee_id = e.id
            WHERE c.company_id = ? AND e.company_id = ?
            ORDER BY c.end_date ASC
            """,
            (cid, cid),
        ),
        (
            """
            SELECT r.*, e.full_name, e.code, e.department
            FROM hr_requests r JOIN employees e ON r.employee_id = e.id
            WHERE r.company_id = ? AND e.company_id = ? AND r.status = 'Chờ duyệt'
            ORDER BY r.created_at DESC
            """,
            (cid, cid),
        ),
        (
            """
            SELECT department, COUNT(*) as count
            FROM employees
            WHERE company_id = ? AND status IN ('Đang làm việc', 'Thử việc')
            GROUP BY department
            ORDER BY count DESC
            """,
            (cid,),
        ),
        ("SELECT * FROM kpi_evaluations WHERE company_id=? AND month=? ORDER BY total_score DESC", (cid, active_month)),
        (
            """
            SELECT month,
                   ROUND(AVG(CASE WHEN unranked=0 THEN total_score END), 1) as avg_score,
                   SUM(CASE WHEN grade='A' THEN 1 ELSE 0 END) as grade_a,
                   SUM(CASE WHEN grade='B' THEN 1 ELSE 0 END) as grade_b,
                   SUM(CASE WHEN grade='C' THEN 1 ELSE 0 END) as grade_c,
                   SUM(CASE WHEN grade='D' THEN 1 ELSE 0 END) as grade_d,
                   COUNT(*) as total_staff
            FROM kpi_evaluations
            WHERE company_id = ?
            GROUP BY month
            ORDER BY month
            """,
            (cid,),
        ),
        ("SELECT COALESCE(SUM(net_salary), 0) FROM payroll WHERE company_id=? AND month=?", (cid, active_month)),
        (
            "SELECT COUNT(*) FROM candidates WHERE company_id=? AND status IN ('Mới nộp', 'Hẹn phỏng vấn', 'Đang đánh giá', 'Cân nhắc thêm', 'Đạt phỏng vấn', 'Trúng tuyển')",
            (cid,),
        ),
        (
            "SELECT COUNT(*) FROM candidates WHERE company_id=? AND status IN ('Trúng tuyển', 'Đạt phỏng vấn') AND converted_employee_id IS NULL",
            (cid,),
        ),
        (
            """
            SELECT department,
                   COUNT(*) as total_staff,
                   ROUND(AVG(CASE WHEN unranked=0 THEN total_score END), 1) as avg_score
            FROM kpi_evaluations
            WHERE company_id = ? AND month = ?
            GROUP BY department
            ORDER BY avg_score DESC
            """,
            (cid, active_month),
        ),
    ]
    if include_employees:
        queries.append(("SELECT * FROM employees WHERE company_id=? ORDER BY id ASC", (cid,)))

    batch_cursors = exec_batch(conn, queries)

    months = [r[0] for r in batch_cursors[0].fetchall()]
    if not month and months and months[-1] != active_month:
        active_month = months[-1]
        c_kpi, c_pay, c_br = exec_batch(
            conn,
            [
                ("SELECT * FROM kpi_evaluations WHERE company_id=? AND month=? ORDER BY total_score DESC", (cid, active_month)),
                ("SELECT COALESCE(SUM(net_salary), 0) FROM payroll WHERE company_id=? AND month=?", (cid, active_month)),
                (
                    """
                    SELECT department,
                           COUNT(*) as total_staff,
                           ROUND(AVG(CASE WHEN unranked=0 THEN total_score END), 1) as avg_score
                    FROM kpi_evaluations
                    WHERE company_id = ? AND month = ?
                    GROUP BY department
                    ORDER BY avg_score DESC
                    """,
                    (cid, active_month),
                ),
            ],
        )
        kpi_rows = rows_to_dicts(c_kpi.fetchall())
        payroll_sum = c_pay.fetchone()[0]
        branch_averages = rows_to_dicts(c_br.fetchall())
    else:
        kpi_rows = rows_to_dicts(batch_cursors[6].fetchall())
        payroll_sum = batch_cursors[8].fetchone()[0]
        branch_averages = rows_to_dicts(batch_cursors[11].fetchall())

    total_active = batch_cursors[1].fetchone()[0]
    total_left = batch_cursors[2].fetchone()[0]
    all_contracts = rows_to_dicts(batch_cursors[3].fetchall())
    pending_requests = rows_to_dicts(batch_cursors[4].fetchall())
    dept_counts = rows_to_dicts(batch_cursors[5].fetchall())
    monthly_trends = rows_to_dicts(batch_cursors[7].fetchall())
    open_candidates = batch_cursors[9].fetchone()[0]
    hired_ready_candidates = batch_cursors[10].fetchone()[0]
    employees_list = rows_to_dicts(batch_cursors[12].fetchall()) if include_employees else None

    expiring_contracts = []
    for c in all_contracts:
        c["status"] = compute_contract_status(c["end_date"], c["status"])
        if c["status"] in ("Sắp hết hạn", "Đã hết hạn"):
            expiring_contracts.append(c)

    ranked_kpis = [r for r in kpi_rows if not r["unranked"]]
    avg_kpi = round(sum(r["total_score"] for r in ranked_kpis) / len(ranked_kpis), 1) if ranked_kpis else 0
    grade_counts = {"A": 0, "B": 0, "C": 0, "D": 0}
    for r in kpi_rows:
        if r["grade"] in grade_counts:
            grade_counts[r["grade"]] += 1

    dash = {
        "active_month": active_month,
        "available_months": months,
        "stats": {
            "active_employees": total_active,
            "left_employees": total_left,
            "expiring_contracts": len(expiring_contracts),
            "pending_requests": len(pending_requests),
            "avg_kpi": avg_kpi,
            "payroll_total": payroll_sum,
            "open_candidates": open_candidates,
            "hired_ready_candidates": hired_ready_candidates,
        },
        "grade_counts": grade_counts,
        "dept_counts": dept_counts,
        "branch_averages": branch_averages,
        "monthly_trends": monthly_trends,
        "top_performers": kpi_rows[:6],
        "expiring_contracts": expiring_contracts,
        "pending_requests": pending_requests,
    }
    if include_employees:
        sanitized_emps = []
        for e in (employees_list or []):
            e.pop("manager_pin_hash", None)
            sanitized_emps.append(e)
        return {"dashboard": dash, "employees": sanitized_emps, "months": months}
    return dash


@app.get("/api/bootstrap")
def get_bootstrap(request: Request, month: Optional[str] = None):
    ctx = _auth_ctx(request)
    cid = int(ctx["company_id"])
    conn = get_conn()
    try:
        out = _build_dashboard_data(conn, month=month, include_employees=True, company_id=cid)
        out["auth"] = {
            "authenticated": True,
            "username": ctx["username"],
            "source": ctx["source"],
        }
        out["company"] = ctx["company"]
        out["doc_templates"] = _read_company_doc_templates(conn, cid)
        return out
    finally:
        conn.close()


@app.get("/api/dashboard")
def get_dashboard(request: Request, month: Optional[str] = None):
    cid = _cid(request)
    conn = get_conn()
    try:
        return _build_dashboard_data(conn, month=month, include_employees=False, company_id=cid)
    finally:
        conn.close()


# ---------- Employees ----------

@app.get("/api/employees")
def list_employees(request: Request, search: str = "", department: str = "", status: str = ""):
    cid = _cid(request)
    conn = get_conn()
    try:
        sql = "SELECT * FROM employees WHERE company_id = ?"
        params: List[Any] = [cid]
        if search:
            sql += (
                " AND (LOWER(full_name) LIKE ? OR LOWER(code) LIKE ? OR cccd LIKE ? "
                "OR phone LIKE ? OR LOWER(email) LIKE ? OR LOWER(contact_other) LIKE ? "
                "OR LOWER(position) LIKE ? OR LOWER(department) LIKE ?)"
            )
            q = f"%{search.lower()}%"
            params.extend([q, q, q, q, q, q, q, q])
        if department:
            sql += " AND department = ?"
            params.append(department)
        if status:
            sql += " AND status = ?"
            params.append(status)
        sql += " ORDER BY id ASC"
        out = rows_to_dicts(conn.execute(sql, params).fetchall())
        for e in out:
            e["has_manager_pin"] = bool(e.pop("manager_pin_hash", ""))
        return out
    finally:
        conn.close()


@app.get("/api/employees/{emp_id}")
def get_employee_detail(emp_id: int, request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        c_emp, c_con, c_bhxh, c_kpi, c_req, c_rew, c_resig = exec_batch(
            conn,
            [
                ("SELECT * FROM employees WHERE id=? AND company_id=?", (emp_id, cid)),
                ("SELECT * FROM contracts WHERE employee_id=? AND company_id=? ORDER BY start_date DESC", (emp_id, cid)),
                ("SELECT * FROM social_insurance WHERE employee_id=? AND company_id=?", (emp_id, cid)),
                ("SELECT * FROM kpi_evaluations WHERE employee_id=? AND company_id=? ORDER BY month ASC", (emp_id, cid)),
                ("SELECT * FROM hr_requests WHERE employee_id=? AND company_id=? ORDER BY created_at DESC", (emp_id, cid)),
                ("SELECT * FROM rewards_discipline WHERE employee_id=? AND company_id=? ORDER BY decision_date DESC", (emp_id, cid)),
                (
                    "SELECT id, employee_id, doc_no, sign_date, effective_date, reason, filename, mime_type, file_size, uploaded_at, sent_to_email, sent_at "
                    "FROM resignation_documents WHERE employee_id=? AND company_id=? ORDER BY id DESC",
                    (emp_id, cid),
                ),
            ],
        )
        emp = c_emp.fetchone()
        if not emp:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        emp_dict = dict(emp)
        emp_dict["has_manager_pin"] = bool(emp_dict.pop("manager_pin_hash", ""))

        contracts_out = []
        for c in rows_to_dicts(c_con.fetchall()):
            c["status"] = compute_contract_status(c.get("end_date") or "", c.get("status") or "")
            if c.get("end_date"):
                try:
                    c["days_left"] = (datetime.strptime(c["end_date"], "%Y-%m-%d").date() - date.today()).days
                except ValueError:
                    c["days_left"] = None
            else:
                c["days_left"] = None
            for k_src, k_dst in (
                ("full_name", "full_name"),
                ("code", "emp_code"),
                ("department", "department"),
                ("position", "position"),
                ("dob", "dob"),
                ("address", "address"),
                ("cccd", "cccd"),
                ("cccd_date", "cccd_date"),
                ("cccd_place", "cccd_place"),
                ("gender", "gender"),
            ):
                c.setdefault(k_dst, emp_dict.get(k_src, ""))
            contracts_out.append(c)

        kpis_out = rows_to_dicts(c_kpi.fetchall())
        ranked_kpis = [k for k in kpis_out if not k.get("unranked")]
        ranked_cnt = len(ranked_kpis)
        if ranked_cnt:
            avg_score = round(sum(float(k.get("total_score") or 0) for k in ranked_kpis) / ranked_cnt, 1)
            avg_biz = round(sum(float(k.get("business_score") or 0) for k in ranked_kpis) / ranked_cnt, 1)
            avg_mkt = round(sum(float(k.get("mkt_score") or 0) for k in ranked_kpis) / ranked_cnt, 1)
            avg_disc = round(sum(float(k.get("discipline_score") or 0) for k in ranked_kpis) / ranked_cnt, 1)
            avg_grade = compute_grade(avg_score, False)
            if avg_score >= 85:
                avg_rank = "Tốt (A)"
            elif avg_score >= 75:
                avg_rank = "Khá (B)"
            elif avg_score >= 60:
                avg_rank = "Trung bình (C)"
            else:
                avg_rank = "Yếu (D)"
        else:
            avg_score = None
            avg_biz = None
            avg_mkt = None
            avg_disc = None
            avg_grade = ""
            avg_rank = "Chưa xếp hạng"
        kpi_summary = {
            "total_months": len(kpis_out),
            "ranked_months": ranked_cnt,
            "avg_score": avg_score,
            "avg_business": avg_biz,
            "avg_mkt": avg_mkt,
            "avg_discipline": avg_disc,
            "avg_grade": avg_grade,
            "year_end_rank": avg_rank,
            "counts": {g: sum(1 for k in ranked_kpis if k.get("grade") == g) for g in ("A", "B", "C", "D")},
        }

        return {
            "employee": emp_dict,
            "contracts": contracts_out,
            "bhxh": rows_to_dicts(c_bhxh.fetchall()),
            "kpis": kpis_out,
            "kpi_summary": kpi_summary,
            "requests": rows_to_dicts(c_req.fetchall()),
            "rewards": rows_to_dicts(c_rew.fetchall()),
            "resignation_documents": rows_to_dicts(c_resig.fetchall()),
        }
    finally:
        conn.close()


@app.post("/api/employees")
def create_employee(payload: EmployeeIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    prefix = _company_code_prefix(request)
    conn = get_conn()
    try:
        clean = normalize_employee_fields(payload.model_dump())
        code = (clean.get("code") or payload.code or "").strip()
        if not code:
            code = generate_unique_code(conn, "employees", "code", prefix, width=3, company_id=cid)
        pin_hash = hash_pin_pbkdf2(payload.manager_pin.strip()) if (payload.manager_pin or "").strip() else ""
        cur = conn.execute(
            """
            INSERT INTO employees (
                company_id, code, full_name, gender, dob, cccd, cccd_date, cccd_place,
                phone, email, contact_other, address, department, position, manager_name, manager_pin_hash, join_date, status,
                base_salary, allowance, bank_account, bank_name, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cid, code, clean["full_name"], clean["gender"], clean["dob"], clean["cccd"],
                clean["cccd_date"], clean["cccd_place"], clean["phone"], clean["email"],
                clean["contact_other"], clean["address"], clean["department"], clean["position"],
                clean["manager_name"], pin_hash,
                clean["join_date"] or date.today().isoformat(), payload.status,
                payload.base_salary, payload.allowance, payload.bank_account,
                payload.bank_name, clean["notes"],
            ),
        )
        new_emp_id = cur.lastrowid
        sync_employee_to_kpi(conn, cid, new_emp_id)
        log_audit(conn, actor, "create", "employee", new_emp_id, f"{code} - {clean['full_name']}", company_id=cid)
        conn.commit()
        emp_dict = dict(conn.execute("SELECT * FROM employees WHERE id=? AND company_id=?", (new_emp_id, cid)).fetchone())
        emp_dict["has_manager_pin"] = bool(emp_dict.pop("manager_pin_hash", ""))
        return emp_dict
    finally:
        conn.close()


@app.post("/api/employees/import")
def import_employees_bulk(payload: EmployeeImportIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    prefix = _company_code_prefix(request)
    conn = get_conn()
    try:
        created = 0
        updated = 0
        skipped = 0

        existing_rows = conn.execute("SELECT * FROM employees WHERE company_id=?", (cid,)).fetchall()
        used_codes = {str(r["code"]).strip().upper() for r in existing_rows if r["code"]}
        max_num = 0
        prefix_pat = re.compile(rf"^{re.escape(prefix)}(\d+)$", re.IGNORECASE)
        for r in existing_rows:
            m = prefix_pat.match(str(r["code"] or "").strip())
            if m:
                max_num = max(max_num, int(m.group(1)))
            max_num = max(max_num, len(existing_rows))
        next_num = max_num + 1

        by_code: Dict[str, Dict[str, Any]] = {}
        by_phone: Dict[str, Dict[str, Any]] = {}
        by_name_dept: Dict[tuple, Dict[str, Any]] = {}
        for r in existing_rows:
            rd = dict(r)
            if rd.get("code"):
                by_code[str(rd["code"]).strip().lower()] = rd
            pdigits = re.sub(r"\D+", "", str(rd.get("phone") or ""))
            if pdigits:
                by_phone[pdigits] = rd
            by_name_dept[(str(rd.get("full_name") or "").strip().lower(), str(rd.get("department") or "").strip().lower())] = rd

        def _next_emp_code() -> str:
            nonlocal next_num
            while True:
                cand = f"{prefix}{next_num:03d}"
                next_num += 1
                if cand.upper() not in used_codes:
                    used_codes.add(cand.upper())
                    return cand

        def _norm_phone(val: Any) -> str:
            raw = str(val or "").strip()
            digits = re.sub(r"\D+", "", raw)
            if len(digits) == 9 and digits[0] in "35789":
                return "0" + digits
            return raw

        def _parse_money(val: Any, default: Optional[int] = None) -> Optional[int]:
            if val is None or str(val).strip() == "":
                return default
            digits = re.sub(r"[^\d-]", "", str(val))
            if not digits or digits == "-":
                return default
            try:
                return int(digits)
            except ValueError:
                return default

        stmts: List[tuple] = []
        for item in payload.rows:
            if not isinstance(item, dict):
                skipped += 1
                continue
            supplied = {k: v for k, v in item.items() if v not in (None, "") and str(v).strip() != ""}
            norm = normalize_employee_fields(supplied)
            full_name = str(norm.get("full_name") or "").strip()
            if not full_name:
                skipped += 1
                continue

            code = str(item.get("code") or "").strip()
            phone = str(norm.get("phone") or _norm_phone(item.get("phone")) or "").strip()
            phone_digits = re.sub(r"\D+", "", phone)
            email = str(norm.get("email") or "").strip()
            contact_other = str(norm.get("contact_other") or "").strip()
            dept_supplied = str(norm.get("department") or "").strip()
            pos_supplied = str(norm.get("position") or "").strip()
            department = dept_supplied or "Phòng HCNS"
            position = pos_supplied or "Nhân viên"
            manager_name = str(norm.get("manager_name") or "").strip()
            gender = str(norm.get("gender") or "").strip() or "Nam"
            dob = str(norm.get("dob") or "").strip()
            cccd = str(item.get("cccd") or "").strip()
            cccd_date = str(norm.get("cccd_date") or "").strip()
            cccd_place = str(norm.get("cccd_place") or "").strip()
            address = str(norm.get("address") or "").strip()
            join_supplied = str(norm.get("join_date") or "").strip()
            join_date = join_supplied or date.today().isoformat()
            status = str(item.get("status") or "").strip() or "Đang làm việc"
            base_salary = _parse_money(item.get("base_salary"), None)
            allowance = _parse_money(item.get("allowance"), None)
            bank_account = str(item.get("bank_account") or "").strip()
            bank_name = str(item.get("bank_name") or "").strip()
            notes = str(norm.get("notes") or "").strip()

            existing = by_code.get(code.lower()) if code else None
            if not existing and phone_digits:
                existing = by_phone.get(phone_digits)
            if not existing:
                existing = by_name_dept.get((full_name.lower(), department.lower()))

            if existing:
                if not payload.update_existing or not existing.get("id"):
                    skipped += 1
                    continue
                stmts.append((
                    """
                    UPDATE employees SET
                        full_name=?, gender=?, dob=?, cccd=?, cccd_date=?, cccd_place=?, phone=?, email=?, contact_other=?,
                        address=?, department=?, position=?, manager_name=?, join_date=?, status=?,
                        base_salary=?, allowance=?, bank_account=?, bank_name=?, notes=?
                    WHERE id=? AND company_id=?
                    """,
                    (
                        full_name,
                        gender if item.get("gender") else existing["gender"],
                        dob or existing["dob"],
                        cccd or existing["cccd"],
                        cccd_date or existing["cccd_date"],
                        cccd_place or existing["cccd_place"],
                        phone or existing["phone"],
                        email or existing["email"],
                        contact_other or (existing.get("contact_other") or ""),
                        address or existing["address"],
                        dept_supplied or existing["department"],
                        pos_supplied or existing["position"],
                        manager_name or (existing.get("manager_name") or ""),
                        join_supplied or existing["join_date"],
                        str(item.get("status") or "").strip() or existing["status"],
                        base_salary if base_salary is not None else existing["base_salary"],
                        allowance if allowance is not None else existing["allowance"],
                        bank_account or existing["bank_account"],
                        bank_name or existing["bank_name"],
                        notes or existing["notes"],
                        existing["id"],
                        cid,
                    ),
                ))
                updated += 1
            else:
                final_code = code if (code and code.upper() not in used_codes) else _next_emp_code()
                used_codes.add(final_code.upper())
                stmts.append((
                    """
                    INSERT INTO employees (
                        company_id, code, full_name, gender, dob, cccd, cccd_date, cccd_place,
                        phone, email, contact_other, address, department, position, manager_name, join_date, status,
                        base_salary, allowance, bank_account, bank_name, notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cid, final_code, full_name, gender, dob, cccd, cccd_date, cccd_place or "Cục CSQLHC về TTXH",
                        phone, email, contact_other, address, department, position, manager_name, join_date, status,
                        base_salary if base_salary is not None else 9000000,
                        allowance if allowance is not None else 1500000,
                        bank_account, bank_name or "MB Bank", notes,
                    ),
                ))
                placeholder = {
                    "id": None, "code": final_code, "full_name": full_name, "department": department,
                    "phone": phone, "gender": gender, "dob": dob, "cccd": cccd, "cccd_date": cccd_date,
                    "cccd_place": cccd_place, "email": email, "contact_other": contact_other, "address": address,
                    "position": position, "manager_name": manager_name, "join_date": join_date, "status": status,
                    "base_salary": base_salary if base_salary is not None else 9000000,
                    "allowance": allowance if allowance is not None else 1500000,
                    "bank_account": bank_account, "bank_name": bank_name or "MB Bank", "notes": notes,
                }
                by_code[final_code.lower()] = placeholder
                if phone_digits:
                    by_phone[phone_digits] = placeholder
                by_name_dept[(full_name.lower(), department.lower())] = placeholder
                created += 1

        if stmts:
            exec_batch(conn, stmts)
        kpi_sync = sync_all_employees_to_kpi(conn, cid)
        log_audit(conn, actor, "bulk_import", "employee", "", f"created={created}, updated={updated}, skipped={skipped}", company_id=cid)
        conn.commit()
        return {"ok": True, "created": created, "updated": updated, "skipped": skipped, "total": created + updated, "kpi_synced": kpi_sync["synced"], "kpi_removed": kpi_sync["removed"]}
    finally:
        conn.close()


@app.put("/api/employees/{emp_id}")
def update_employee(emp_id: int, payload: EmployeeIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        exists = conn.execute("SELECT id FROM employees WHERE id=? AND company_id=?", (emp_id, cid)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        clean = normalize_employee_fields(payload.model_dump())
        if payload.manager_pin is not None:
            pin_val = payload.manager_pin.strip()
            pin_hash = hash_pin_pbkdf2(pin_val) if pin_val else ""
            conn.execute(
                """
                UPDATE employees SET
                    full_name=?, gender=?, dob=?, cccd=?, cccd_date=?, cccd_place=?,
                    phone=?, email=?, contact_other=?, address=?, department=?, position=?, manager_name=?, manager_pin_hash=?, join_date=?,
                    status=?, base_salary=?, allowance=?, bank_account=?, bank_name=?, notes=?
                WHERE id=? AND company_id=?
                """,
                (
                    clean["full_name"], clean["gender"], clean["dob"], clean["cccd"],
                    clean["cccd_date"], clean["cccd_place"], clean["phone"], clean["email"],
                    clean["contact_other"], clean["address"], clean["department"], clean["position"],
                    clean["manager_name"], pin_hash, clean["join_date"],
                    payload.status, payload.base_salary, payload.allowance, payload.bank_account,
                    payload.bank_name, clean["notes"], emp_id, cid,
                ),
            )
        else:
            conn.execute(
                """
                UPDATE employees SET
                    full_name=?, gender=?, dob=?, cccd=?, cccd_date=?, cccd_place=?,
                    phone=?, email=?, contact_other=?, address=?, department=?, position=?, manager_name=?, join_date=?,
                    status=?, base_salary=?, allowance=?, bank_account=?, bank_name=?, notes=?
                WHERE id=? AND company_id=?
                """,
                (
                    clean["full_name"], clean["gender"], clean["dob"], clean["cccd"],
                    clean["cccd_date"], clean["cccd_place"], clean["phone"], clean["email"],
                    clean["contact_other"], clean["address"], clean["department"], clean["position"],
                    clean["manager_name"], clean["join_date"],
                    payload.status, payload.base_salary, payload.allowance, payload.bank_account,
                    payload.bank_name, clean["notes"], emp_id, cid,
                ),
            )
        sync_employee_to_kpi(conn, cid, emp_id)
        log_audit(conn, actor, "update", "employee", emp_id, clean["full_name"], company_id=cid)
        conn.commit()
        emp_dict = dict(conn.execute("SELECT * FROM employees WHERE id=? AND company_id=?", (emp_id, cid)).fetchone())
        emp_dict["has_manager_pin"] = bool(emp_dict.pop("manager_pin_hash", ""))
        return emp_dict
    finally:
        conn.close()


@app.post("/api/employees/normalize")
def normalize_existing_employees(request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        rows = conn.execute("SELECT * FROM employees WHERE company_id=?", (cid,)).fetchall()
        stmts: List[tuple] = []
        fields = (
            "full_name", "gender", "dob", "cccd_date", "cccd_place",
            "phone", "email", "contact_other", "address", "department",
            "position", "manager_name", "join_date", "notes",
        )
        for r in rows:
            rd = dict(r)
            norm = normalize_employee_fields(rd)
            if any(str(norm.get(f) or "") != str(rd.get(f) or "") for f in fields):
                stmts.append((
                    """
                    UPDATE employees SET
                        full_name=?, gender=?, dob=?, cccd_date=?, cccd_place=?,
                        phone=?, email=?, contact_other=?, address=?, department=?,
                        position=?, manager_name=?, join_date=?, notes=?
                    WHERE id=? AND company_id=?
                    """,
                    tuple(norm.get(f) or "" for f in fields) + (rd["id"], cid),
                ))
        if stmts:
            exec_batch(conn, stmts)
        sync_all_employees_to_kpi(conn, cid)
        conn.commit()
        return {"ok": True, "updated": len(stmts), "total": len(rows)}
    finally:
        conn.close()


@app.delete("/api/employees")
def clear_all_employees(request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        cnt = conn.execute("SELECT COUNT(*) FROM employees WHERE company_id=?", (cid,)).fetchone()[0]
        exec_batch(
            conn,
            [
                ("UPDATE candidates SET converted_employee_id = NULL WHERE company_id=? AND converted_employee_id IS NOT NULL", (cid,)),
                ("DELETE FROM kpi_evaluations WHERE company_id=?", (cid,)),
                ("DELETE FROM employees WHERE company_id=?", (cid,)),
            ],
        )
        log_audit(conn, actor, "clear_all", "employee", "", f"deleted={cnt}", company_id=cid)
        conn.commit()
        return {"ok": True, "deleted": cnt}
    finally:
        conn.close()


@app.delete("/api/system/reset-data")
def reset_all_system_data(request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        exec_batch(
            conn,
            [
                ("DELETE FROM payroll WHERE company_id=?", (cid,)),
                ("DELETE FROM rewards_discipline WHERE company_id=?", (cid,)),
                ("DELETE FROM kpi_evaluations WHERE company_id=?", (cid,)),
                ("DELETE FROM hr_requests WHERE company_id=?", (cid,)),
                ("DELETE FROM attendance WHERE company_id=?", (cid,)),
                ("DELETE FROM social_insurance WHERE company_id=?", (cid,)),
                ("DELETE FROM contracts WHERE company_id=?", (cid,)),
                ("DELETE FROM candidates WHERE company_id=?", (cid,)),
                ("DELETE FROM resignation_documents WHERE company_id=?", (cid,)),
                ("DELETE FROM employees WHERE company_id=?", (cid,)),
                ("DELETE FROM recruitment_candidates WHERE company_id=?", (cid,)),
                ("DELETE FROM recruitment_bank WHERE company_id=?", (cid,)),
                ("DELETE FROM recruitment_deleted WHERE company_id=?", (cid,)),
                ("DELETE FROM recruitment_snapshots WHERE company_id=?", (cid,)),
                ("DELETE FROM recruitment_settings WHERE company_id=?", (cid,)),
                ("DELETE FROM sync_meta WHERE company_id=? AND key NOT IN ('admin_username', 'admin_password_hash')", (cid,)),
            ],
        )
        invalidate_auth_cache()
        log_audit(conn, actor, "system_reset", "system", "", "Xóa sạch toàn bộ dữ liệu công ty", company_id=cid)
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.delete("/api/employees/{emp_id}")
def delete_employee(emp_id: int, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        emp = conn.execute("SELECT code, full_name FROM employees WHERE id=? AND company_id=?", (emp_id, cid)).fetchone()
        if not emp:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        exec_batch(
            conn,
            [
                ("DELETE FROM kpi_evaluations WHERE company_id=? AND employee_id=?", (cid, emp_id)),
                ("DELETE FROM employees WHERE id=? AND company_id=?", (emp_id, cid)),
            ],
        )
        log_audit(conn, actor, "delete", "employee", emp_id, f"{emp['code']} - {emp['full_name']}", company_id=cid)
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


_MAX_RESIG_SCAN_BYTES = 8 * 1024 * 1024
_ALLOWED_RESIG_EXTS = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".heic": "image/heic",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


async def _read_resignation_scan_upload(upload: UploadFile) -> Tuple[str, str, int, str]:
    raw = await upload.read()
    if not raw:
        raise HTTPException(status_code=400, detail="File scan tải lên đang trống")
    if len(raw) > _MAX_RESIG_SCAN_BYTES:
        raise HTTPException(status_code=400, detail="File scan vượt quá giới hạn 8MB")

    orig_name = Path(upload.filename or "quyet-dinh-nghi-viec.pdf").name
    safe_name = re.sub(r"[^\w.\-() ]+", "_", orig_name).strip() or "quyet-dinh-nghi-viec.pdf"
    ext = Path(safe_name).suffix.lower()
    mime = (upload.content_type or "").split(";")[0].strip().lower()
    if ext not in _ALLOWED_RESIG_EXTS and not mime.startswith("image/") and mime != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Chỉ hỗ trợ file PDF, ảnh chụp/scan (.png, .jpg, .jpeg, .webp, .heic) hoặc Word (.doc, .docx)",
        )
    if not mime or mime == "application/octet-stream":
        mime = _ALLOWED_RESIG_EXTS.get(ext) or mimetypes.guess_type(safe_name)[0] or "application/octet-stream"
    b64 = base64.b64encode(raw).decode("ascii")
    return safe_name, mime, len(raw), b64


@app.post("/api/employees/{emp_id}/resignation-documents")
async def upload_resignation_document(
    emp_id: int,
    request: Request,
    file: UploadFile = File(...),
    doc_no: str = Form(""),
    sign_date: str = Form(""),
    effective_date: str = Form(""),
    reason: str = Form(""),
):
    cid = _cid(request)
    actor = _actor(request)
    safe_name, mime, fsize, b64 = await _read_resignation_scan_upload(file)
    conn = get_conn()
    try:
        emp = conn.execute("SELECT id, full_name FROM employees WHERE id=? AND company_id=?", (emp_id, cid)).fetchone()
        if not emp:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        cur = conn.execute(
            """
            INSERT INTO resignation_documents (
                company_id, employee_id, doc_no, sign_date, effective_date, reason,
                filename, mime_type, file_size, file_base64, uploaded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cid,
                emp_id,
                doc_no.strip(),
                sign_date.strip(),
                effective_date.strip(),
                reason.strip(),
                safe_name,
                mime,
                fsize,
                b64,
                now_str,
            ),
        )
        log_audit(conn, actor, "upload_scan", "resignation_document", cur.lastrowid, f"emp={emp_id}; file={safe_name}", company_id=cid)
        conn.commit()
        return {
            "ok": True,
            "id": cur.lastrowid,
            "employee_id": emp_id,
            "doc_no": doc_no.strip(),
            "sign_date": sign_date.strip(),
            "effective_date": effective_date.strip(),
            "reason": reason.strip(),
            "filename": safe_name,
            "mime_type": mime,
            "file_size": fsize,
            "uploaded_at": now_str,
        }
    finally:
        conn.close()


@app.get("/api/employees/{emp_id}/resignation-documents/{doc_id}")
def get_resignation_document_file(emp_id: int, doc_id: int, request: Request, download: int = 0):
    cid = _cid(request)
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT filename, mime_type, file_base64 FROM resignation_documents WHERE id=? AND employee_id=? AND company_id=?",
            (doc_id, emp_id, cid),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy bản scan quyết định nghỉ việc")
        raw = base64.b64decode(row["file_base64"])
        disp = "attachment" if download else "inline"
        fname = str(row["filename"] or "quyet-dinh-nghi-viec").replace('"', "")
        return Response(
            content=raw,
            media_type=row["mime_type"] or "application/octet-stream",
            headers={"Content-Disposition": f'{disp}; filename="{fname}"'},
        )
    finally:
        conn.close()


@app.delete("/api/employees/{emp_id}/resignation-documents/{doc_id}")
def delete_resignation_document(emp_id: int, doc_id: int, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT filename FROM resignation_documents WHERE id=? AND employee_id=? AND company_id=?",
            (doc_id, emp_id, cid),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy bản scan")
        conn.execute("DELETE FROM resignation_documents WHERE id=? AND employee_id=? AND company_id=?", (doc_id, emp_id, cid))
        log_audit(conn, actor, "delete", "resignation_document", doc_id, f"emp={emp_id}; file={row['filename']}", company_id=cid)
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.post("/api/employees/{emp_id}/send-resignation-decision")
async def send_resignation_decision_email(emp_id: int, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    comp = _company(request)
    ctype = (request.headers.get("content-type") or "").lower()
    doc_no = ""
    sign_date = ""
    effective_date = ""
    reason = ""
    to_email_in = ""
    save_to_profile = True
    saved_doc_id: Optional[int] = None
    uploaded_att: Optional[Dict[str, Any]] = None

    if "multipart/form-data" in ctype or "application/x-www-form-urlencoded" in ctype:
        form = await request.form()
        doc_no = str(form.get("doc_no") or "")
        sign_date = str(form.get("sign_date") or "")
        effective_date = str(form.get("effective_date") or "")
        reason = str(form.get("reason") or "")
        to_email_in = str(form.get("to_email") or "")
        save_to_profile = str(form.get("save_to_profile") or "true").lower() not in ("0", "false", "no")
        s_doc_raw = str(form.get("saved_doc_id") or "").strip()
        if s_doc_raw.isdigit():
            saved_doc_id = int(s_doc_raw)
        up = form.get("file")
        if up is not None and hasattr(up, "read") and getattr(up, "filename", ""):
            safe_name, mime, fsize, b64 = await _read_resignation_scan_upload(up)
            uploaded_att = {
                "filename": safe_name,
                "mime_type": mime,
                "file_size": fsize,
                "content_base64": b64,
            }
    else:
        raw_body = await request.json()
        parsed = ResignationDecisionEmailIn(**(raw_body if isinstance(raw_body, dict) else {}))
        doc_no = parsed.doc_no
        sign_date = parsed.sign_date
        effective_date = parsed.effective_date
        reason = parsed.reason
        to_email_in = parsed.to_email

    conn = get_conn()
    try:
        emp = conn.execute("SELECT * FROM employees WHERE id=? AND company_id=?", (emp_id, cid)).fetchone()
        if not emp:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        emp_d = dict(emp)
        to_email = (to_email_in or emp_d.get("email") or "").strip()
        if not to_email or "@" not in to_email:
            raise HTTPException(status_code=400, detail="Nhân viên chưa có địa chỉ Email hợp lệ")

        today_iso = date.today().isoformat()
        eff_iso = (effective_date or today_iso).strip()
        sign_iso = (sign_date or today_iso).strip()
        doc_clean = (doc_no or "").strip() or f"{eff_iso[8:10]}{eff_iso[5:7]}{eff_iso[2:4]}/QĐTV"
        reason_clean = (reason or "").strip() or "Chấm dứt hợp đồng lao động"

        attachments: List[Dict[str, Any]] = []
        active_doc_id: Optional[int] = None
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

        if uploaded_att:
            attachments.append(uploaded_att)
            if save_to_profile:
                cur_doc = conn.execute(
                    """
                    INSERT INTO resignation_documents (
                        company_id, employee_id, doc_no, sign_date, effective_date, reason,
                        filename, mime_type, file_size, file_base64, uploaded_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cid,
                        emp_id,
                        doc_clean,
                        sign_iso,
                        eff_iso,
                        reason_clean,
                        uploaded_att["filename"],
                        uploaded_att["mime_type"],
                        uploaded_att["file_size"],
                        uploaded_att["content_base64"],
                        now_str,
                    ),
                )
                active_doc_id = cur_doc.lastrowid
        elif saved_doc_id:
            saved_row = conn.execute(
                "SELECT id, filename, mime_type, file_base64 FROM resignation_documents WHERE id=? AND employee_id=? AND company_id=?",
                (saved_doc_id, emp_id, cid),
            ).fetchone()
            if not saved_row:
                raise HTTPException(status_code=404, detail="Không tìm thấy file scan đã lưu được chọn")
            attachments.append({
                "filename": saved_row["filename"],
                "mime_type": saved_row["mime_type"],
                "content_base64": saved_row["file_base64"],
            })
            active_doc_id = saved_row["id"]

        cfg = get_email_settings(conn, include_secrets=True, company_id=cid)
        subj, html_body, text_body = build_resignation_decision_email(
            emp_d,
            doc_clean,
            sign_iso,
            eff_iso,
            reason_clean,
            has_attachment=bool(attachments),
            attachment_name=attachments[0]["filename"] if attachments else "",
            company=comp,
        )
        ok, detail = send_email_message(cfg, to_email, subj, html_body, text_body, attachments=attachments or None, company=comp)
        if ok and active_doc_id:
            conn.execute(
                "UPDATE resignation_documents SET sent_to_email=?, sent_at=? WHERE id=? AND company_id=?",
                (to_email, now_str, active_doc_id, cid),
            )
        log_audit(
            conn,
            actor,
            "email_sent" if ok else "email_failed",
            "employee",
            emp_id,
            f"qdtv={doc_clean}; to={to_email}; att={attachments[0]['filename'] if attachments else 'none'}; {detail}",
            company_id=cid,
        )
        conn.commit()
        if not ok:
            raise HTTPException(status_code=400, detail=detail)
        return {
            "ok": True,
            "detail": detail,
            "to_email": to_email,
            "doc_no": doc_clean,
            "attachment": attachments[0]["filename"] if attachments else "",
            "saved_doc_id": active_doc_id,
        }
    finally:
        conn.close()


# ---------- Contracts ----------

@app.get("/api/contracts")
def list_contracts(request: Request, status: str = "", department: str = ""):
    cid = _cid(request)
    conn = get_conn()
    try:
        rows = conn.execute(
            """
            SELECT c.*, e.full_name, e.code as emp_code, e.department, e.position,
                   e.dob, e.address, e.cccd, e.cccd_date, e.cccd_place, e.gender
            FROM contracts c JOIN employees e ON c.employee_id = e.id
            WHERE c.company_id = ? AND e.company_id = ?
            ORDER BY c.id DESC
            """,
            (cid, cid),
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["status"] = compute_contract_status(d["end_date"], d["status"])
            if status and d["status"] != status:
                continue
            if department and d["department"] != department:
                continue
            if d["end_date"]:
                try:
                    d["days_left"] = (datetime.strptime(d["end_date"], "%Y-%m-%d").date() - date.today()).days
                except ValueError:
                    d["days_left"] = None
            else:
                d["days_left"] = None
            out.append(d)
        return out
    finally:
        conn.close()


@app.post("/api/contracts")
def create_contract(payload: ContractIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        _assert_emp_in_company(conn, payload.employee_id, cid)
        cno = (payload.contract_no or "").strip()
        if not cno:
            cno = generate_unique_code(conn, "contracts", "contract_no", f"HĐLĐ-{date.today().year}/", width=3, company_id=cid)
        st = compute_contract_status(payload.end_date, payload.status)
        cur = conn.execute(
            """
            INSERT INTO contracts (company_id, contract_no, employee_id, contract_type, signed_date, start_date, end_date, salary, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (cid, cno, payload.employee_id, payload.contract_type, payload.signed_date, payload.start_date, payload.end_date, payload.salary, st, payload.notes),
        )
        log_audit(conn, actor, "create", "contract", cur.lastrowid, f"{cno} (NV #{payload.employee_id})", company_id=cid)
        conn.commit()
        return {"id": cur.lastrowid, "contract_no": cno, "status": st}
    finally:
        conn.close()


@app.put("/api/contracts/{contract_id}")
def update_contract(contract_id: int, payload: ContractIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        existing = conn.execute("SELECT * FROM contracts WHERE id=? AND company_id=?", (contract_id, cid)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Không tìm thấy hợp đồng")
        _assert_emp_in_company(conn, payload.employee_id, cid)
        cno = (payload.contract_no or "").strip() or str(existing["contract_no"])
        dup = conn.execute(
            "SELECT id FROM contracts WHERE company_id=? AND contract_no=? AND id != ?",
            (cid, cno, contract_id),
        ).fetchone()
        if dup:
            raise HTTPException(status_code=400, detail=f"Số hợp đồng '{cno}' đã tồn tại")
        st = compute_contract_status(payload.end_date, payload.status)
        conn.execute(
            """
            UPDATE contracts SET
                contract_no=?, employee_id=?, contract_type=?, signed_date=?, start_date=?,
                end_date=?, salary=?, status=?, notes=?
            WHERE id=? AND company_id=?
            """,
            (
                cno, payload.employee_id, payload.contract_type, payload.signed_date, payload.start_date,
                payload.end_date, payload.salary, st, payload.notes, contract_id, cid,
            ),
        )
        log_audit(conn, actor, "update", "contract", contract_id, f"{cno} ({payload.contract_type})", company_id=cid)
        conn.commit()
        return {"ok": True, "id": contract_id, "contract_no": cno, "status": st}
    finally:
        conn.close()


_BUILTIN_DOC_TEMPLATE_KEYS = {
    "contract_hdld",
    "contract_thu_viec",
    "contract_dao_tao",
    "resignation",
    "reward_discipline",
    "doc_meta",
}


def _is_valid_doc_template_key(doc_key: str) -> bool:
    if doc_key in _BUILTIN_DOC_TEMPLATE_KEYS:
        return True
    return bool(re.match(r"^contract_custom_[a-zA-Z0-9_-]{2,48}$", doc_key or ""))


def _read_company_doc_templates(conn: Any, cid: int) -> Dict[str, Any]:
    row = conn.execute(
        "SELECT value FROM sync_meta WHERE company_id=? AND key='doc_templates_json'",
        (cid,),
    ).fetchone()
    if not row or not row["value"]:
        return {}
    try:
        parsed = json.loads(row["value"])
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


@app.get("/api/doc-templates")
def get_doc_templates(request: Request, response: Response):
    cid = _cid(request)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    conn = get_conn()
    try:
        return {"ok": True, "templates": _read_company_doc_templates(conn, cid)}
    finally:
        conn.close()


@app.put("/api/doc-templates/{doc_key}")
def save_doc_template(doc_key: str, payload: DocTemplateIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    clean_key = (doc_key or "").strip()
    if not _is_valid_doc_template_key(clean_key):
        raise HTTPException(status_code=400, detail="Mã mẫu văn bản không hợp lệ")
    conn = get_conn()
    try:
        templates = _read_company_doc_templates(conn, cid)
        data = {k: str(v or "") for k, v in payload.model_dump().items()}
        data["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        templates[clean_key] = data
        if clean_key == "doc_meta":
            addr = data.get("company_address", "").strip()
            director = data.get("director_name", "").strip()
            if addr or director:
                cur_c = get_company_by_id(conn, cid)
                if cur_c:
                    conn.execute(
                        "UPDATE companies SET address=?, director_name=? WHERE id=?",
                        (addr or cur_c.get("address", ""), director or cur_c.get("director_name", ""), cid),
                    )
                    invalidate_auth_cache()
        conn.execute(
            "INSERT INTO sync_meta (company_id, key, value) VALUES (?, 'doc_templates_json', ?) "
            "ON CONFLICT(company_id, key) DO UPDATE SET value=excluded.value",
            (cid, json.dumps(templates, ensure_ascii=False)),
        )
        log_audit(conn, actor, "update", "doc_template", clean_key, f"Cập nhật mẫu văn bản {clean_key}", company_id=cid)
        conn.commit()
        return {"ok": True, "key": clean_key, "templates": templates}
    finally:
        conn.close()


@app.delete("/api/doc-templates/{doc_key}")
def delete_doc_template(doc_key: str, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    clean_key = (doc_key or "").strip()
    if not _is_valid_doc_template_key(clean_key):
        raise HTTPException(status_code=400, detail="Mã mẫu văn bản không hợp lệ")
    conn = get_conn()
    try:
        templates = _read_company_doc_templates(conn, cid)
        templates.pop(clean_key, None)
        conn.execute(
            "INSERT INTO sync_meta (company_id, key, value) VALUES (?, 'doc_templates_json', ?) "
            "ON CONFLICT(company_id, key) DO UPDATE SET value=excluded.value",
            (cid, json.dumps(templates, ensure_ascii=False)),
        )
        log_audit(conn, actor, "reset", "doc_template", clean_key, f"Khôi phục/xóa mẫu văn bản {clean_key}", company_id=cid)
        conn.commit()
        return {"ok": True, "key": clean_key, "templates": templates}
    finally:
        conn.close()


@app.post("/api/contracts/{contract_id}/renew")
def renew_contract(contract_id: int, payload: ContractRenewIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        old = conn.execute("SELECT * FROM contracts WHERE id=? AND company_id=?", (contract_id, cid)).fetchone()
        if not old:
            raise HTTPException(status_code=404, detail="Không tìm thấy hợp đồng")
        cno = generate_unique_code(conn, "contracts", "contract_no", f"HĐLĐ-{date.today().year}/", width=3, company_id=cid)
        st = compute_contract_status(payload.end_date, "Đang hiệu lực")
        exec_batch(
            conn,
            [
                ("UPDATE contracts SET status='Đã thanh lý' WHERE id=? AND company_id=?", (contract_id, cid)),
                (
                    """
                    INSERT INTO contracts (company_id, contract_no, employee_id, contract_type, signed_date, start_date, end_date, salary, status, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cid,
                        cno,
                        old["employee_id"],
                        payload.contract_type,
                        date.today().isoformat(),
                        payload.start_date,
                        payload.end_date,
                        payload.salary,
                        st,
                        payload.notes or f"Gia hạn từ {old['contract_no']}",
                    ),
                ),
                ("UPDATE employees SET base_salary=? WHERE id=? AND company_id=?", (payload.salary, old["employee_id"], cid)),
            ],
        )
        log_audit(conn, actor, "renew", "contract", contract_id, f"{old['contract_no']} -> {cno}", company_id=cid)
        conn.commit()
        new_row = conn.execute("SELECT id FROM contracts WHERE company_id=? AND contract_no=?", (cid, cno)).fetchone()
        return {"id": new_row["id"] if new_row else None, "contract_no": cno, "status": st}
    finally:
        conn.close()


@app.delete("/api/contracts/{contract_id}")
def delete_contract(contract_id: int, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        row = conn.execute("SELECT id FROM contracts WHERE id=? AND company_id=?", (contract_id, cid)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy hợp đồng")
        conn.execute("DELETE FROM contracts WHERE id=? AND company_id=?", (contract_id, cid))
        log_audit(conn, actor, "delete", "contract", contract_id, company_id=cid)
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- BHXH ----------

@app.get("/api/bhxh")
def list_bhxh(request: Request, status: str = "", department: str = ""):
    cid = _cid(request)
    conn = get_conn()
    try:
        sql = """
            SELECT s.*, e.full_name, e.code as emp_code, e.department, e.position, e.status as emp_status
            FROM social_insurance s JOIN employees e ON s.employee_id = e.id
            WHERE s.company_id = ? AND e.company_id = ?
        """
        params: List[Any] = [cid, cid]
        if status:
            sql += " AND s.status = ?"
            params.append(status)
        if department:
            sql += " AND e.department = ?"
            params.append(department)
        sql += " ORDER BY s.id ASC"
        rows = rows_to_dicts(conn.execute(sql, params).fetchall())
        for r in rows:
            r["company_amount"] = round(r["salary_base"] * r["company_rate"] / 100.0)
            r["employee_amount"] = round(r["salary_base"] * r["employee_rate"] / 100.0)
            r["total_amount"] = r["company_amount"] + r["employee_amount"]
        return rows
    finally:
        conn.close()


@app.post("/api/bhxh")
def create_bhxh(payload: BhxhIn, request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        _assert_emp_in_company(conn, payload.employee_id, cid)
        cur = conn.execute(
            """
            INSERT INTO social_insurance (company_id, employee_id, bhxh_code, join_month, salary_base, company_rate, employee_rate, status, change_type, change_month, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cid, payload.employee_id, payload.bhxh_code, payload.join_month, payload.salary_base,
                payload.company_rate, payload.employee_rate, payload.status, payload.change_type,
                payload.change_month or payload.join_month, payload.notes,
            ),
        )
        conn.commit()
        return {"id": cur.lastrowid}
    finally:
        conn.close()


@app.put("/api/bhxh/{bhxh_id}")
def update_bhxh(bhxh_id: int, payload: BhxhIn, request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        exists = conn.execute("SELECT id FROM social_insurance WHERE id=? AND company_id=?", (bhxh_id, cid)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ BHXH")
        conn.execute(
            """
            UPDATE social_insurance SET
                bhxh_code=?, join_month=?, salary_base=?, company_rate=?, employee_rate=?,
                status=?, change_type=?, change_month=?, notes=?
            WHERE id=? AND company_id=?
            """,
            (
                payload.bhxh_code, payload.join_month, payload.salary_base, payload.company_rate,
                payload.employee_rate, payload.status, payload.change_type, payload.change_month,
                payload.notes, bhxh_id, cid,
            ),
        )
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.delete("/api/bhxh/{bhxh_id}")
def delete_bhxh(bhxh_id: int, request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        row = conn.execute("SELECT id FROM social_insurance WHERE id=? AND company_id=?", (bhxh_id, cid)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ BHXH")
        conn.execute("DELETE FROM social_insurance WHERE id=? AND company_id=?", (bhxh_id, cid))
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- Recruitment & Bridge with he-thong-tuyen-dung ----------

@app.get("/api/recruitment/sync-info")
def get_recruitment_sync_info(request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        cfg = read_recruitment_firebase_config(RECRUITMENT_DIR)
        row = conn.execute(
            "SELECT value FROM sync_meta WHERE company_id=? AND key='recruitment_last_sync'",
            (cid,),
        ).fetchone()
        firebase_url = f"{cfg['endpoint']}/tuyen_dung_backups/{cfg['workspace']}/latest.json" if cfg["endpoint"] else ""
        return {
            "recruitment_mounted": RECRUITMENT_DIR.exists(),
            "recruitment_web_url": "/tuyen-dung/" if RECRUITMENT_DIR.exists() else "",
            "firebase_endpoint": cfg["endpoint"],
            "firebase_workspace": cfg["workspace"],
            "firebase_latest_url": firebase_url,
            "last_sync": row["value"] if row else "",
        }
    finally:
        conn.close()


@app.post("/api/recruitment/bridge-sync")
def bridge_sync_candidates(payload: BridgeSyncIn, request: Request, background_tasks: BackgroundTasks):
    cid = _cid(request)
    comp = _company(request)
    conn = get_conn()
    try:
        email_events: List[Dict[str, Any]] = []
        res = upsert_external_candidates(
            conn, payload.candidates, source_system=payload.source, email_events_out=email_events, company_id=cid
        )
        backfill_hr_candidates_into_workspace(conn, company_id=cid)
        conn.commit()
        for ev in email_events:
            _queue_candidate_status_email(conn, background_tasks, ev, ev["status"], company_id=cid, company=comp)
        return res
    finally:
        conn.close()


@app.post("/api/recruitment/sync-workspace")
def sync_candidates_from_python_workspace(request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        mirrored_to_td = backfill_hr_candidates_into_workspace(conn, company_id=cid)
        ws = td_read_workspace(conn, company_id=cid)
        items = ws.get("data") or []
        res = upsert_external_candidates(conn, items, source_system="he-thong-tuyen-dung", company_id=cid)
        res["total_in_workspace"] = len(items)
        res["mirrored_to_recruitment"] = mirrored_to_td
        return res
    finally:
        conn.close()


@app.post("/api/recruitment/sync-firebase")
def sync_candidates_from_firebase(request: Request):
    cid = _cid(request)
    cfg = read_recruitment_firebase_config(RECRUITMENT_DIR)
    if not cfg["endpoint"]:
        raise HTTPException(status_code=400, detail="Chưa cấu hình Firebase endpoint trong config.js")
    url = f"{cfg['endpoint']}/tuyen_dung_backups/{cfg['workspace']}/latest.json"
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode("utf-8")
        data = json.loads(raw)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Không kết nối được Firebase ({exc})")

    items = data.get("data", []) if isinstance(data, dict) else []
    conn = get_conn()
    try:
        res = upsert_external_candidates(conn, items, source_system="he-thong-tuyen-dung", company_id=cid)
        backfill_hr_candidates_into_workspace(conn, company_id=cid)
        conn.commit()
        res["total_in_cloud"] = len(items)
        return res
    finally:
        conn.close()


@app.post("/api/recruitment/import-json")
async def import_recruitment_json(request: Request, file: UploadFile = File(...)):
    cid = _cid(request)
    raw = await file.read()
    try:
        parsed = json.loads(raw.decode("utf-8-sig"))
    except Exception:
        raise HTTPException(status_code=400, detail="File JSON không hợp lệ")

    if isinstance(parsed, dict):
        items = parsed.get("data") or parsed.get("candidates") or []
    elif isinstance(parsed, list):
        items = parsed
    else:
        items = []

    conn = get_conn()
    try:
        res = upsert_external_candidates(conn, items, source_system="he-thong-tuyen-dung", company_id=cid)
        backfill_hr_candidates_into_workspace(conn, company_id=cid)
        conn.commit()
        return res
    finally:
        conn.close()


# ---------- Python-backed Recruitment Workspace (/api/tuyen-dung/*) ----------

@app.get("/api/tuyen-dung/workspace")
def get_tuyen_dung_workspace(request: Request, response: Response):
    cid = _cid(request)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    conn = get_conn()
    try:
        now_ms = td_now_ms()
        backfill_hr_candidates_into_workspace(conn, company_id=cid)
        ws = td_read_workspace(conn, now_ms=now_ms, company_id=cid)
        conn.commit()
        return {"ok": True, "timestamp": now_ms, "company": _company(request), **ws}
    finally:
        conn.close()


@app.post("/api/tuyen-dung/sync")
def sync_tuyen_dung_workspace(payload: RecruitmentWorkspaceSyncIn, request: Request, background_tasks: BackgroundTasks):
    cid = _cid(request)
    comp = _company(request)
    with _TD_SYNC_LOCK:
        conn = get_conn()
        try:
            now_ms = td_now_ms()
            if payload.forceRestore:
                merged_deleted = td_prune_deleted(payload.deletedIds, now_ms)
                client_bank = payload.customBank or {}
                client_ov = client_bank.get("overrides") or {}
                merged_state = {
                    "data": payload.data or [],
                    "customBank": {
                        "roles": client_bank.get("roles") or [],
                        "questions": client_bank.get("questions") or [],
                        "tests": client_bank.get("tests") or [],
                        "overrides": {
                            "roles": client_ov.get("roles") or [],
                            "questions": client_ov.get("questions") or [],
                            "tests": client_ov.get("tests") or [],
                        },
                    },
                    "deletedIds": merged_deleted,
                }
                conflicts = 0
                pin_hash = None
                conn.execute(
                    "DELETE FROM candidates WHERE company_id=? AND source_system='he-thong-tuyen-dung' AND converted_employee_id IS NULL",
                    (cid,),
                )
            else:
                backfill_hr_candidates_into_workspace(conn, company_id=cid)
                server_ws = td_read_workspace(conn, now_ms=now_ms, company_id=cid)
                pin_hash = server_ws.get("pinHash", "")
                merged_deleted = td_prune_deleted(
                    {**(server_ws.get("deletedIds") or {}), **(payload.deletedIds or {})},
                    now_ms,
                )
                for k in list(merged_deleted.keys()):
                    s_del = int((server_ws.get("deletedIds") or {}).get(k, 0))
                    c_del = int((payload.deletedIds or {}).get(k, 0))
                    merged_deleted[k] = max(s_del, c_del)

                c_bank = payload.customBank or {}
                s_bank = server_ws.get("customBank") or {}
                c_ov = c_bank.get("overrides") or {}
                s_ov = s_bank.get("overrides") or {}

                m_data = td_merge_lists(server_ws.get("data") or [], payload.data or [], merged_deleted, payload.lastSyncTs)
                m_roles = td_merge_lists(s_bank.get("roles") or [], c_bank.get("roles") or [], merged_deleted, payload.lastSyncTs)
                m_q = td_merge_lists(s_bank.get("questions") or [], c_bank.get("questions") or [], merged_deleted, payload.lastSyncTs)
                m_tests = td_merge_lists(s_bank.get("tests") or [], c_bank.get("tests") or [], merged_deleted, payload.lastSyncTs)
                m_ov_roles = td_merge_lists(s_ov.get("roles") or [], c_ov.get("roles") or [], merged_deleted, payload.lastSyncTs)
                m_ov_q = td_merge_lists(s_ov.get("questions") or [], c_ov.get("questions") or [], merged_deleted, payload.lastSyncTs)
                m_ov_t = td_merge_lists(s_ov.get("tests") or [], c_ov.get("tests") or [], merged_deleted, payload.lastSyncTs)

                merged_state = {
                    "data": m_data["items"],
                    "customBank": {
                        "roles": m_roles["items"],
                        "questions": m_q["items"],
                        "tests": m_tests["items"],
                        "overrides": {
                            "roles": m_ov_roles["items"],
                            "questions": m_ov_q["items"],
                            "tests": m_ov_t["items"],
                        },
                    },
                    "deletedIds": merged_deleted,
                }
                conflicts = m_data["conflicts"]

            td_save_workspace(conn, merged_state, now_ms, company_id=cid)

            del_stmts = [
                ("DELETE FROM candidates WHERE company_id=? AND external_id=? AND converted_employee_id IS NULL", (cid, del_id))
                for del_id in merged_state["deletedIds"].keys()
            ]
            if del_stmts:
                exec_batch(conn, del_stmts)

            if payload.createSnapshot:
                td_insert_snapshot(
                    conn,
                    merged_state,
                    now_ms,
                    label=payload.snapshotLabel or "Tự động sao lưu",
                    device=payload.device or "Trình duyệt",
                    company_id=cid,
                )

            email_events: List[Dict[str, Any]] = []
            bridge_stats = upsert_external_candidates(
                conn, merged_state["data"], source_system="he-thong-tuyen-dung", email_events_out=email_events, company_id=cid
            )
            for ev in email_events:
                _queue_candidate_status_email(conn, background_tasks, ev, ev["status"], company_id=cid, company=comp)
            if pin_hash is None:
                pin_row = conn.execute(
                    "SELECT value FROM recruitment_settings WHERE company_id=? AND key='pin_hash'",
                    (cid,),
                ).fetchone()
                pin_hash = pin_row["value"] if pin_row and pin_row["value"] else ""

            return {
                "ok": True,
                "timestamp": now_ms,
                "conflicts": conflicts,
                "bridge": bridge_stats,
                "pinHash": pin_hash,
                **merged_state,
            }
        finally:
            conn.close()


@app.get("/api/tuyen-dung/snapshots")
def list_tuyen_dung_snapshots(request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        cutoff = td_now_ms() - 7 * 24 * 60 * 60 * 1000
        _, c_rows = exec_batch(
            conn,
            [
                ("DELETE FROM recruitment_snapshots WHERE company_id=? AND ts < ?", (cid, cutoff)),
                ("SELECT payload_json FROM recruitment_snapshots WHERE company_id=? ORDER BY ts DESC", (cid,)),
            ],
        )
        conn.commit()
        rows = c_rows.fetchall()
        items = []
        for r in rows:
            try:
                items.append(json.loads(r["payload_json"]))
            except Exception:
                continue
        return {"ok": True, "items": items}
    finally:
        conn.close()


@app.post("/api/tuyen-dung/snapshots")
def create_tuyen_dung_snapshot(payload: RecruitmentSnapshotIn, request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        ts_ms = int(payload.timestamp or td_now_ms())
        state = {
            "data": payload.data or [],
            "customBank": payload.customBank or {},
            "deletedIds": payload.deletedIds or {},
        }
        snap = td_insert_snapshot(
            conn,
            state,
            ts_ms,
            label=payload.label or "Sao lưu thủ công",
            device=payload.device or "Trình duyệt",
            saved_at=payload.savedAt or "",
            company_id=cid,
        )
        conn.commit()
        return {"ok": True, "item": snap}
    finally:
        conn.close()


@app.post("/api/tuyen-dung/pin")
def update_tuyen_dung_pin(payload: RecruitmentPinIn, request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        pin_hash = str(payload.pinHash or "").strip()
        if pin_hash:
            conn.execute(
                "INSERT INTO recruitment_settings (company_id, key, value) VALUES (?, 'pin_hash', ?) "
                "ON CONFLICT(company_id, key) DO UPDATE SET value=excluded.value",
                (cid, pin_hash),
            )
        else:
            conn.execute("DELETE FROM recruitment_settings WHERE company_id=? AND key='pin_hash'", (cid,))
        conn.commit()
        return {"ok": True, "hasPin": bool(pin_hash)}
    finally:
        conn.close()


@app.post("/api/tuyen-dung/parse-cv-text")
def parse_tuyen_dung_cv_text(payload: ParseCvTextIn):
    fields = parse_cv_text_heuristics(payload.text or "")
    return {"ok": True, "fields": fields, "text_preview": (payload.text or "")[:1200]}


@app.post("/api/tuyen-dung/extract-cv")
async def extract_tuyen_dung_cv(file: UploadFile = File(...)):
    raw = await file.read()
    filename = (file.filename or "").lower()
    content_type = (file.content_type or "").lower()
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()

    is_image = content_type.startswith("image/") or filename.endswith((".jpg", ".jpeg", ".png", ".webp", ".heic"))
    is_pdf = "pdf" in content_type or filename.endswith(".pdf")
    is_docx = filename.endswith(".docx") or "wordprocessingml" in content_type

    if gemini_key and (is_image or is_pdf):
        mime = content_type or ("application/pdf" if is_pdf else "image/jpeg")
        ai_fields = extract_cv_with_gemini(raw, mime, gemini_key)
        if ai_fields:
            return {"ok": True, "method": "gemini", "needs_browser_ocr": False, "fields": ai_fields, "text_preview": ""}

    if is_image:
        return {
            "ok": True,
            "method": "browser_ocr",
            "needs_browser_ocr": True,
            "mime_type": content_type or "image/jpeg",
        }

    text = ""
    if is_pdf:
        text = extract_text_from_pdf_bytes(raw)
        if not text:
            return {
                "ok": True,
                "method": "browser_ocr_or_scan",
                "needs_browser_ocr": True,
                "is_scanned_pdf": True,
                "message": "PDF này là bản scan dạng ảnh. Hãy chụp ảnh hoặc dán nội dung, hoặc cấu hình GEMINI_API_KEY.",
            }
    elif is_docx:
        try:
            text = extract_text_from_docx_bytes(raw)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Không đọc được file DOCX: {exc}")
    else:
        text = raw.decode("utf-8", errors="ignore")

    fields = parse_cv_text_heuristics(text)
    return {
        "ok": True,
        "method": "server_text",
        "needs_browser_ocr": False,
        "fields": fields,
        "text_preview": text[:1500],
    }


@app.get("/api/candidates")
def list_candidates(request: Request, response: Response, status: str = ""):
    cid = _cid(request)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    conn = get_conn()
    try:
        sql = "SELECT * FROM candidates WHERE company_id = ?"
        params: List[Any] = [cid]
        if status:
            sql += " AND status = ?"
            params.append(status)
        sql += " ORDER BY CASE WHEN status IN ('Trúng tuyển', 'Đạt phỏng vấn') AND converted_employee_id IS NULL THEN 0 ELSE 1 END, id DESC"
        return rows_to_dicts(conn.execute(sql, params).fetchall())
    finally:
        conn.close()


@app.post("/api/candidates")
def create_candidate(payload: CandidateIn, request: Request, background_tasks: BackgroundTasks):
    cid = _cid(request)
    comp = _company(request)
    conn = get_conn()
    try:
        cur = conn.execute(
            """
            INSERT INTO candidates (company_id, full_name, dob, address, phone, email, education, experience, position, department, source, interview_date, interviewer, status, rating, expected_salary, notes, source_system, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'manual', ?)
            """,
            (
                cid, payload.full_name, payload.dob, payload.address, payload.phone, payload.email,
                payload.education, payload.experience,
                payload.position, payload.department, payload.source, payload.interview_date,
                payload.interviewer, payload.status, payload.rating, payload.expected_salary,
                payload.notes, datetime.now().strftime("%Y-%m-%d %H:%M"),
            ),
        )
        new_id = cur.lastrowid
        new_row = conn.execute("SELECT * FROM candidates WHERE id=? AND company_id=?", (new_id, cid)).fetchone()
        if new_row:
            sync_hr_candidate_to_workspace(conn, new_row, company_id=cid)
        emailed = _queue_candidate_status_email(
            conn,
            background_tasks,
            {"id": new_id, "full_name": payload.full_name, "email": payload.email, "position": payload.position, "department": payload.department},
            payload.status,
            company_id=cid,
            company=comp,
        )
        conn.commit()
        return {"id": new_id, "email_queued": emailed}
    finally:
        conn.close()


@app.put("/api/candidates/{cand_id}")
def update_candidate(cand_id: int, payload: CandidateIn, request: Request, background_tasks: BackgroundTasks):
    cid = _cid(request)
    comp = _company(request)
    conn = get_conn()
    try:
        prev = conn.execute("SELECT status FROM candidates WHERE id=? AND company_id=?", (cand_id, cid)).fetchone()
        if not prev:
            raise HTTPException(status_code=404, detail="Không tìm thấy ứng viên")
        old_status = str(prev["status"] or "")
        conn.execute(
            """
            UPDATE candidates SET
                full_name=?, dob=?, address=?, phone=?, email=?, education=?, experience=?, position=?, department=?, source=?,
                interview_date=?, interviewer=?, status=?, rating=?, expected_salary=?, notes=?, updated_at=?
            WHERE id=? AND company_id=?
            """,
            (
                payload.full_name, payload.dob, payload.address, payload.phone, payload.email,
                payload.education, payload.experience,
                payload.position, payload.department, payload.source, payload.interview_date,
                payload.interviewer, payload.status, payload.rating, payload.expected_salary,
                payload.notes, datetime.now().strftime("%Y-%m-%d %H:%M"), cand_id, cid,
            ),
        )
        updated_row = conn.execute("SELECT * FROM candidates WHERE id=? AND company_id=?", (cand_id, cid)).fetchone()
        if updated_row:
            sync_hr_candidate_to_workspace(conn, updated_row, company_id=cid)
        emailed = _queue_candidate_status_email(
            conn,
            background_tasks,
            {"id": cand_id, "full_name": payload.full_name, "email": payload.email, "position": payload.position, "department": payload.department},
            payload.status,
            old_status=old_status,
            company_id=cid,
            company=comp,
        )
        conn.commit()
        return {"ok": True, "email_queued": emailed}
    finally:
        conn.close()


@app.post("/api/candidates/{cand_id}/hire")
def hire_candidate(cand_id: int, request: Request, background_tasks: BackgroundTasks, payload: Optional[CandidateHireIn] = None):
    cid = _cid(request)
    actor = _actor(request)
    comp = _company(request)
    prefix = _company_code_prefix(request)
    conn = get_conn()
    try:
        cand = conn.execute("SELECT * FROM candidates WHERE id=? AND company_id=?", (cand_id, cid)).fetchone()
        if not cand:
            raise HTTPException(status_code=404, detail="Không tìm thấy ứng viên")
        if cand["converted_employee_id"]:
            raise HTTPException(status_code=400, detail="Ứng viên đã được chuyển thành nhân viên")

        default_dept = "CN Mê Linh" if cid == DEFAULT_COMPANY_ID else "Phòng chuyên môn"
        dept = (payload.department if payload and payload.department else None) or cand["department"] or default_dept
        pos = (payload.position if payload and payload.position else None) or cand["position"]
        base_sal = (payload.base_salary if payload and payload.base_salary is not None else None) or cand["expected_salary"] or 9000000
        allowance = payload.allowance if payload else 1500000
        c_type = payload.contract_type if payload else "Thử việc"
        join_d = (payload.join_date if payload and payload.join_date else None) or date.today().isoformat()
        cccd = payload.cccd if payload else ""

        code = generate_unique_code(conn, "employees", "code", prefix, width=3, company_id=cid)
        cno = generate_unique_code(conn, "contracts", "contract_no", f"HĐLĐ-{date.today().year}/", width=3, company_id=cid)
        emp_status = "Thử việc" if c_type == "Thử việc" else "Đang làm việc"
        cur = conn.execute(
            """
            INSERT INTO employees (company_id, code, full_name, dob, cccd, phone, email, address, department, position, join_date, status, base_salary, allowance, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cid, code, cand["full_name"], cand["dob"], cccd, cand["phone"], cand["email"],
                cand["address"], dept, pos, join_d, emp_status, base_sal, allowance,
                f"Tiếp nhận từ {cand['source_system']} ({cand['source']})",
            ),
        )
        new_emp_id = cur.lastrowid

        end_expr = "date(?, '+60 days')" if c_type == "Thử việc" else ("date(?, '+365 days')" if c_type == "XĐTH 1 năm" else "''")
        exec_batch(
            conn,
            [
                (
                    f"""
                    INSERT INTO contracts (company_id, contract_no, employee_id, contract_type, signed_date, start_date, end_date, salary, status, notes)
                    VALUES (?, ?, ?, ?, ?, ?, {end_expr}, ?, 'Đang hiệu lực', 'Tạo tự động khi tiếp nhận từ Tuyển dụng')
                    """,
                    (cid, cno, new_emp_id, c_type, join_d, join_d) + (() if end_expr == "''" else (join_d,)) + (base_sal,),
                ),
                ("UPDATE candidates SET status='Đã nhận việc', converted_employee_id=? WHERE id=? AND company_id=?", (new_emp_id, cand_id, cid)),
            ],
        )
        log_audit(conn, actor, "hire", "candidate", cand_id, f"{cand['full_name']} -> {code}", company_id=cid)
        sync_employee_to_kpi(conn, cid, new_emp_id)
        hired_row = conn.execute("SELECT * FROM candidates WHERE id=? AND company_id=?", (cand_id, cid)).fetchone()
        if hired_row:
            sync_hr_candidate_to_workspace(conn, hired_row, company_id=cid)
        salary_fmt = f"{int(base_sal):,}".replace(",", ".") + " VNĐ/tháng"
        emailed = _queue_candidate_status_email(
            conn,
            background_tasks,
            {"id": cand_id, "full_name": cand["full_name"], "email": cand["email"], "position": pos, "department": dept},
            "Đã nhận việc",
            old_status=str(cand["status"] or ""),
            join_date=join_d,
            extra={
                "start_date": join_d,
                "official_salary": salary_fmt,
                "probation_salary": "2 tháng" if c_type == "Thử việc" else "Không thử việc",
            },
            company_id=cid,
            company=comp,
        )
        conn.commit()
        return {"employee_id": new_emp_id, "code": code, "email_queued": emailed}
    finally:
        conn.close()


@app.post("/api/candidates/send-custom-email")
def send_candidate_custom_email(payload: CandidateCustomEmailIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    comp = _company(request)
    to_email = (payload.to_email or "").strip()
    if not to_email or "@" not in to_email:
        raise HTTPException(status_code=400, detail="Email ứng viên không hợp lệ")

    type_to_status = {
        "interview": "Hẹn phỏng vấn",
        "offer": "Trúng tuyển",
        "reject": "Không đạt",
        "no_show": "Không đến phỏng vấn",
    }
    target_status = type_to_status.get(payload.email_type, "Hẹn phỏng vấn")
    cand_dict = {
        "full_name": payload.full_name,
        "position": payload.position,
        "department": payload.department,
        "email": to_email,
    }
    extra = {
        "interview_time": payload.interview_time,
        "interview_location": payload.interview_location,
        "confirm_deadline": payload.confirm_deadline,
        "hcns_phone": payload.hcns_phone,
        "start_date": payload.start_date,
        "work_location": payload.work_location,
        "work_hours": payload.work_hours,
        "official_salary": payload.official_salary,
        "probation_salary": payload.probation_salary,
    }

    conn = get_conn()
    try:
        cfg = get_email_settings(conn, include_secrets=True, company_id=cid)
        subj, html_body, text_body = build_candidate_status_email(
            cand_dict, target_status, join_date=payload.start_date, extra=extra, company=comp
        )
        ok, detail = send_email_message(cfg, to_email, subj, html_body, text_body, company=comp)
        ref_id = payload.candidate_id or payload.external_id or payload.full_name
        log_audit(
            conn,
            actor,
            "email_sent" if ok else "email_failed",
            "candidate",
            ref_id,
            f"type={payload.email_type}; to={to_email}; {detail}",
            company_id=cid,
        )
        if ok and payload.update_status:
            synced_row = None
            if payload.candidate_id:
                conn.execute(
                    "UPDATE candidates SET status=?, interview_date=CASE WHEN ? != '' THEN ? ELSE interview_date END WHERE id=? AND company_id=?",
                    (target_status, payload.interview_time, payload.interview_time, payload.candidate_id, cid),
                )
                synced_row = conn.execute("SELECT * FROM candidates WHERE id=? AND company_id=?", (payload.candidate_id, cid)).fetchone()
            elif payload.external_id:
                conn.execute(
                    "UPDATE candidates SET status=?, interview_date=CASE WHEN ? != '' THEN ? ELSE interview_date END WHERE external_id=? AND company_id=?",
                    (target_status, payload.interview_time, payload.interview_time, payload.external_id, cid),
                )
                synced_row = conn.execute("SELECT * FROM candidates WHERE external_id=? AND company_id=?", (payload.external_id, cid)).fetchone()
            if synced_row:
                sync_hr_candidate_to_workspace(conn, synced_row, company_id=cid)
        conn.commit()
        if not ok:
            raise HTTPException(status_code=400, detail=detail)
        return {"ok": True, "detail": detail, "status": target_status}
    finally:
        conn.close()


@app.delete("/api/candidates/{cand_id}")
def delete_candidate(cand_id: int, request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        row = conn.execute("SELECT id, external_id FROM candidates WHERE id=? AND company_id=?", (cand_id, cid)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy ứng viên")
        ext_id = str(row["external_id"] or f"HR-{cand_id}")
        conn.execute("DELETE FROM candidates WHERE id=? AND company_id=?", (cand_id, cid))
        delete_hr_candidate_from_workspace(conn, ext_id, company_id=cid)
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- Attendance ----------

@app.get("/api/attendance")
def list_attendance(request: Request, month: Optional[str] = None, department: str = ""):
    cid = _cid(request)
    active_month = _default_month(month)
    conn = get_conn()
    try:
        sql = """
            SELECT a.*, e.full_name, e.code as emp_code, e.department, e.position
            FROM attendance a JOIN employees e ON a.employee_id = e.id
            WHERE a.company_id = ? AND e.company_id = ? AND a.month = ?
        """
        params: List[Any] = [cid, cid, active_month]
        if department:
            sql += " AND e.department = ?"
            params.append(department)
        sql += " ORDER BY e.department, e.id"
        rows = rows_to_dicts(conn.execute(sql, params).fetchall())
        for r in rows:
            late_pen = max(0, r["late_count"] - 2) * 2
            r["kpi_late_score"] = max(0, 10 - late_pen)
            abs_pen = max(0, int(r["unpaid_leave_days"])) * 2
            r["kpi_absence_score"] = max(0, 5 - abs_pen)
            r["over_3_absences"] = 1 if r["unpaid_leave_days"] > 3 else 0
        return rows
    finally:
        conn.close()


@app.post("/api/attendance")
def upsert_attendance(payload: AttendanceIn, request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        _assert_emp_in_company(conn, payload.employee_id, cid)
        conn.execute(
            """
            INSERT INTO attendance (company_id, employee_id, month, standard_days, actual_days, late_count, early_count, paid_leave_days, unpaid_leave_days, ot_hours, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(employee_id, month) DO UPDATE SET
                standard_days=excluded.standard_days,
                actual_days=excluded.actual_days,
                late_count=excluded.late_count,
                early_count=excluded.early_count,
                paid_leave_days=excluded.paid_leave_days,
                unpaid_leave_days=excluded.unpaid_leave_days,
                ot_hours=excluded.ot_hours,
                notes=excluded.notes
            """,
            (
                cid, payload.employee_id, payload.month, payload.standard_days, payload.actual_days,
                payload.late_count, payload.early_count, payload.paid_leave_days,
                payload.unpaid_leave_days, payload.ot_hours, payload.notes,
            ),
        )
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.post("/api/attendance/init-month")
def init_attendance_month(request: Request, month: str = Query(...)):
    cid = _cid(request)
    conn = get_conn()
    try:
        c_emps, c_att = exec_batch(
            conn,
            [
                ("SELECT id FROM employees WHERE company_id=? AND status IN ('Đang làm việc', 'Thử việc')", (cid,)),
                ("SELECT employee_id FROM attendance WHERE company_id=? AND month=?", (cid, month)),
            ],
        )
        existing_ids = {r[0] for r in c_att.fetchall()}
        stmts = [
            ("INSERT INTO attendance (company_id, employee_id, month, standard_days, actual_days) VALUES (?, ?, ?, 26, 26)", (cid, e["id"], month))
            for e in c_emps.fetchall()
            if e["id"] not in existing_ids
        ]
        if stmts:
            exec_batch(conn, stmts)
        conn.commit()
        return {"created": len(stmts)}
    finally:
        conn.close()


@app.post("/api/attendance/sync-kpi")
def sync_attendance_to_kpi(request: Request, month: str = Query(...)):
    cid = _cid(request)
    conn = get_conn()
    try:
        c_att, c_kpi = exec_batch(
            conn,
            [
                ("SELECT * FROM attendance WHERE company_id=? AND month=?", (cid, month)),
                ("SELECT * FROM kpi_evaluations WHERE company_id=? AND month=?", (cid, month)),
            ],
        )
        kpi_by_emp = {r["employee_id"]: r for r in c_kpi.fetchall()}
        stmts = []
        for a in c_att.fetchall():
            kpi = kpi_by_emp.get(a["employee_id"])
            if not kpi:
                continue
            c8 = max(0.0, 10.0 - max(0, a["late_count"] - 2) * 2.0)
            c9 = max(0.0, 5.0 - max(0.0, a["unpaid_leave_days"]) * 2.0)
            over3 = 1 if a["unpaid_leave_days"] > 3 else 0
            disc = round(c8 + c9 + kpi["c10_teamwork"], 2)
            total = round(kpi["business_score"] + kpi["mkt_score"] + disc, 2)
            grade = compute_grade(total, bool(over3))
            stmts.append((
                """
                UPDATE kpi_evaluations SET
                    c8_late=?, c9_absence=?, over_3_absences=?, discipline_score=?, total_score=?, grade=?
                WHERE id=? AND company_id=?
                """,
                (c8, c9, over3, disc, total, grade, kpi["id"], cid),
            ))
        if stmts:
            exec_batch(conn, stmts)
        conn.commit()
        return {"updated": len(stmts)}
    finally:
        conn.close()


# ---------- HR Requests ----------

@app.get("/api/requests")
def list_requests(request: Request, request_type: str = "", status: str = "", employee_id: Optional[int] = None):
    cid = _cid(request)
    conn = get_conn()
    try:
        sql = """
            SELECT r.*, e.full_name, e.code as emp_code, e.department, e.position
            FROM hr_requests r JOIN employees e ON r.employee_id = e.id
            WHERE r.company_id = ? AND e.company_id = ?
        """
        params: List[Any] = [cid, cid]
        if request_type:
            sql += " AND r.request_type = ?"
            params.append(request_type)
        if status:
            sql += " AND r.status = ?"
            params.append(status)
        if employee_id:
            sql += " AND r.employee_id = ?"
            params.append(employee_id)
        sql += " ORDER BY r.id DESC"
        return rows_to_dicts(conn.execute(sql, params).fetchall())
    finally:
        conn.close()


@app.post("/api/requests")
def create_request(payload: HrRequestIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    end_date = (payload.end_date or "").strip() or payload.start_date.strip()
    if payload.start_date.strip() and end_date and end_date < payload.start_date.strip():
        raise HTTPException(status_code=400, detail="Ngày kết thúc không được nhỏ hơn ngày bắt đầu")
    conn = get_conn()
    try:
        _assert_emp_in_company(conn, payload.employee_id, cid)
        rcode = generate_unique_code(conn, "hr_requests", "request_code", f"DN-{date.today().year}-", width=3, company_id=cid)
        cur = conn.execute(
            """
            INSERT INTO hr_requests (
                company_id, request_code, employee_id, request_type, sub_type, start_date, end_date,
                duration_text, days_or_hours, location, attachment_note, reason,
                approver, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Chờ duyệt', ?)
            """,
            (
                cid, rcode, payload.employee_id, payload.request_type, payload.sub_type,
                payload.start_date, end_date,
                payload.duration_text, payload.days_or_hours, payload.location,
                payload.attachment_note, payload.reason, payload.approver,
                date.today().isoformat(),
            ),
        )
        log_audit(conn, actor, "create", "hr_request", cur.lastrowid, f"{rcode} ({payload.request_type})", company_id=cid)
        conn.commit()
        return {"id": cur.lastrowid, "request_code": rcode}
    finally:
        conn.close()


@app.post("/api/requests/{req_id}/review")
def review_request(req_id: int, payload: HrRequestReviewIn, request: Request, background_tasks: BackgroundTasks):
    cid = _cid(request)
    actor = _actor(request)
    comp = _company(request)
    conn = get_conn()
    try:
        req = conn.execute("SELECT * FROM hr_requests WHERE id=? AND company_id=?", (req_id, cid)).fetchone()
        if not req:
            raise HTTPException(status_code=404, detail="Không tìm thấy đơn từ")
        if payload.status not in ("Đã duyệt", "Từ chối"):
            raise HTTPException(status_code=400, detail="Trạng thái duyệt không hợp lệ")
        if req["status"] == payload.status:
            raise HTTPException(status_code=400, detail=f"Đơn này đã ở trạng thái '{payload.status}' trước đó")

        applied_json = req["applied_attendance_json"] if "applied_attendance_json" in req.keys() else ""
        if req["status"] == "Đã duyệt" and payload.status == "Từ chối":
            rollback_request_from_attendance(conn, req)
            applied_json = ""

        if payload.status == "Đã duyệt":
            applied_json = apply_approved_request_to_attendance(conn, req)

        conn.execute(
            "UPDATE hr_requests SET status=?, reviewed_at=?, review_note=?, applied_attendance_json=? WHERE id=? AND company_id=?",
            (payload.status, date.today().isoformat(), payload.review_note, applied_json, req_id, cid),
        )
        log_audit(conn, actor, "review", "hr_request", req_id, f"{req['request_code']} -> {payload.status}", company_id=cid)

        emp_row = conn.execute("SELECT full_name, email FROM employees WHERE id=? AND company_id=?", (req["employee_id"], cid)).fetchone()
        email_cfg = get_email_settings(conn, include_secrets=True, company_id=cid)
        emp_email = str((emp_row["email"] if emp_row else "") or "").strip()
        if email_cfg.get("enabled") and emp_email and "@" in emp_email:
            base_url = _resolve_public_base_url(request, email_cfg.get("public_base_url", ""))
            portal_link = f"{base_url}/nop-don/?c={comp.get('slug', '')}" if cid != DEFAULT_COMPANY_ID else f"{base_url}/nop-don/"
            subj, html_body, text_body = build_employee_status_email(
                dict(req),
                dict(emp_row),
                payload.status,
                "Phòng HCNS",
                (payload.review_note or "").strip(),
                portal_link,
                company=comp,
            )
            background_tasks.add_task(_send_email_and_audit, email_cfg, emp_email, subj, html_body, text_body, req_id, "hr_request", cid, comp)

        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.delete("/api/requests/{req_id}")
def delete_request(req_id: int, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        req = conn.execute("SELECT * FROM hr_requests WHERE id=? AND company_id=?", (req_id, cid)).fetchone()
        if not req:
            raise HTTPException(status_code=404, detail="Không tìm thấy đơn từ")
        if req["status"] == "Đã duyệt":
            rollback_request_from_attendance(conn, req)
        conn.execute("DELETE FROM hr_requests WHERE id=? AND company_id=?", (req_id, cid))
        log_audit(conn, actor, "delete", "hr_request", req_id, req["request_code"], company_id=cid)
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- KPI Evaluations ----------

@app.get("/api/kpi/months")
def list_kpi_months(request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        months = [r[0] for r in conn.execute("SELECT DISTINCT month FROM kpi_evaluations WHERE company_id=? ORDER BY month", (cid,)).fetchall()]
        return {"months": months, "criteria": KPI_CRITERIA}
    finally:
        conn.close()


@app.get("/api/kpi")
def get_kpi_month(request: Request, month: Optional[str] = None, department: str = "", grade: str = ""):
    cid = _cid(request)
    active_month = _default_month(month)
    conn = get_conn()
    try:
        sql = """
            SELECT k.*, e.code as emp_code, e.position
            FROM kpi_evaluations k
            JOIN employees e ON k.employee_id = e.id
            WHERE k.company_id = ? AND e.company_id = ? AND k.month = ?
        """
        params: List[Any] = [cid, cid, active_month]
        if department:
            sql += " AND k.department = ?"
            params.append(department)
        if grade:
            sql += " AND k.grade = ?"
            params.append(grade)
        sql += """
            ORDER BY
                CASE k.department
                    WHEN 'CN Mê Linh' THEN 1
                    WHEN 'CN Thanh Trì' THEN 2
                    WHEN 'CN Chương Mỹ' THEN 3
                    WHEN 'CN Nam Định' THEN 4
                    WHEN 'BP Hotline' THEN 5
                    ELSE 6
                END,
                k.department ASC,
                k.id ASC
        """
        records = rows_to_dicts(conn.execute(sql, params).fetchall())

        branches: Dict[str, Dict[str, Any]] = {}
        for r in records:
            b = r["department"]
            slot = branches.setdefault(b, {"department": b, "count": 0, "ranked": 0, "sum_score": 0.0, "A": 0, "B": 0, "C": 0, "D": 0})
            slot["count"] += 1
            if not r["unranked"]:
                slot["ranked"] += 1
                slot["sum_score"] += r["total_score"]
            if r["grade"] in ("A", "B", "C", "D") and not r["unranked"]:
                slot[r["grade"]] += 1

        branch_summary = []
        for b in branches.values():
            b["avg_score"] = round(b["sum_score"] / b["ranked"], 1) if b["ranked"] else 0.0
            branch_summary.append(b)

        return {
            "month": active_month,
            "criteria": KPI_CRITERIA,
            "records": records,
            "branch_summary": branch_summary,
        }
    finally:
        conn.close()


@app.post("/api/kpi")
def upsert_kpi_score(payload: KpiScoreIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        emp = conn.execute("SELECT * FROM employees WHERE id=? AND company_id=?", (payload.employee_id, cid)).fetchone()
        if not emp:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")

        eff_name = (payload.employee_name or "").strip() or str(emp["full_name"])
        eff_dept = (payload.department or "").strip() or str(emp["department"])

        if payload.sync_employee_profile and (eff_name != emp["full_name"] or eff_dept != emp["department"]):
            conn.execute(
                "UPDATE employees SET full_name=?, department=? WHERE id=? AND company_id=?",
                (eff_name, eff_dept, emp["id"], cid),
            )
            conn.execute(
                "UPDATE kpi_evaluations SET employee_name=?, department=? WHERE company_id=? AND employee_id=?",
                (eff_name, eff_dept, cid, emp["id"]),
            )

        if payload.unranked:
            biz = mkt = disc = total = 0.0
            grade = "D"
        else:
            biz = round(payload.c1_sales + payload.c2_care + payload.c3_info + payload.c4_hot, 2)
            mkt = round(payload.c5_mkt_daily + payload.c6_mkt_system + payload.c7_delivery, 2)
            disc = round(payload.c8_late + payload.c9_absence + payload.c10_teamwork, 2)
            total = round(biz + mkt + disc, 2)
            grade = compute_grade(total, bool(payload.over_3_absences))

        conn.execute(
            """
            INSERT INTO kpi_evaluations (
                company_id, month, employee_id, employee_name, department,
                c1_sales, c2_care, c3_info, c4_hot,
                c5_mkt_daily, c6_mkt_system, c7_delivery,
                c8_late, c9_absence, c10_teamwork,
                unranked, over_3_absences, business_score, mkt_score, discipline_score,
                total_score, grade, comment
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(month, employee_id) DO UPDATE SET
                employee_name=excluded.employee_name,
                department=excluded.department,
                c1_sales=excluded.c1_sales,
                c2_care=excluded.c2_care,
                c3_info=excluded.c3_info,
                c4_hot=excluded.c4_hot,
                c5_mkt_daily=excluded.c5_mkt_daily,
                c6_mkt_system=excluded.c6_mkt_system,
                c7_delivery=excluded.c7_delivery,
                c8_late=excluded.c8_late,
                c9_absence=excluded.c9_absence,
                c10_teamwork=excluded.c10_teamwork,
                unranked=excluded.unranked,
                over_3_absences=excluded.over_3_absences,
                business_score=excluded.business_score,
                mkt_score=excluded.mkt_score,
                discipline_score=excluded.discipline_score,
                total_score=excluded.total_score,
                grade=excluded.grade,
                comment=excluded.comment
            """,
            (
                cid, payload.month, emp["id"], eff_name, eff_dept,
                payload.c1_sales, payload.c2_care, payload.c3_info, payload.c4_hot,
                payload.c5_mkt_daily, payload.c6_mkt_system, payload.c7_delivery,
                payload.c8_late, payload.c9_absence, payload.c10_teamwork,
                payload.unranked, payload.over_3_absences, biz, mkt, disc,
                total, grade, payload.comment,
            ),
        )
        log_audit(conn, actor, "upsert_kpi", "kpi", f"{payload.month}:{emp['id']}", f"{eff_name} ({eff_dept}) total={total}", company_id=cid)
        conn.commit()
        return {"ok": True, "total_score": total, "grade": grade, "employee_name": eff_name, "department": eff_dept}
    finally:
        conn.close()


@app.post("/api/kpi/add-employee")
def add_employee_to_kpi(payload: KpiQuickAddEmployeeIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    prefix = _company_code_prefix(request)
    month = _default_month(payload.month)
    conn = get_conn()
    try:
        emp_id = payload.employee_id
        if emp_id:
            emp = conn.execute("SELECT * FROM employees WHERE id=? AND company_id=?", (emp_id, cid)).fetchone()
            if not emp:
                raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
            emp_name = str(emp["full_name"])
            emp_dept = (payload.department or "").strip() or str(emp["department"])
        else:
            emp_name = (payload.full_name or "").strip()
            if not emp_name:
                raise HTTPException(status_code=400, detail="Vui lòng nhập họ tên nhân viên hoặc chọn nhân viên có sẵn")
            emp_dept = (payload.department or "").strip() or "Phòng Kinh doanh"
            emp_pos = (payload.position or "").strip() or "Nhân viên Kinh doanh"
            new_code = generate_unique_code(conn, "employees", "code", prefix, width=3, company_id=cid)
            cur = conn.execute(
                """
                INSERT INTO employees (company_id, code, full_name, department, position, join_date, status, base_salary, allowance)
                VALUES (?, ?, ?, ?, ?, ?, 'Đang làm việc', 9000000, 1800000)
                """,
                (cid, new_code, emp_name, emp_dept, emp_pos, f"{month}-01"),
            )
            emp_id = cur.lastrowid

        conn.execute(
            """
            INSERT INTO kpi_evaluations (
                company_id, month, employee_id, employee_name, department,
                c1_sales, c2_care, c3_info, c4_hot,
                c5_mkt_daily, c6_mkt_system, c7_delivery,
                c8_late, c9_absence, c10_teamwork,
                unranked, over_3_absences, business_score, mkt_score, discipline_score,
                total_score, grade, comment
            ) VALUES (?, ?, ?, ?, ?, 0, 0, 0, 0, 0, 0, 0, 10, 5, 5, 0, 0, 0, 0, 20, 20, 'D', '')
            ON CONFLICT(month, employee_id) DO UPDATE SET
                employee_name=excluded.employee_name,
                department=excluded.department
            """,
            (cid, month, emp_id, emp_name, emp_dept),
        )
        log_audit(conn, actor, "add_kpi_employee", "kpi", f"{month}:{emp_id}", f"{emp_name} ({emp_dept})", company_id=cid)
        conn.commit()
        return {"ok": True, "employee_id": emp_id, "employee_name": emp_name, "department": emp_dept, "month": month}
    finally:
        conn.close()


@app.delete("/api/kpi/{kpi_id}")
def delete_kpi_record(kpi_id: int, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT id, month, employee_name, department FROM kpi_evaluations WHERE id=? AND company_id=?",
            (kpi_id, cid),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy dòng KPI cần xóa")
        conn.execute("DELETE FROM kpi_evaluations WHERE id=? AND company_id=?", (kpi_id, cid))
        log_audit(conn, actor, "delete_kpi", "kpi", str(kpi_id), f"{row['month']} {row['employee_name']} ({row['department']})", company_id=cid)
        conn.commit()
        return {"ok": True, "deleted_id": kpi_id, "month": row["month"]}
    finally:
        conn.close()


@app.delete("/api/kpi")
def delete_kpi_bulk(
    request: Request,
    month: Optional[str] = None,
    department: Optional[str] = None,
    all_months: bool = False,
):
    cid = _cid(request)
    actor = _actor(request)
    if not all_months and not (month or "").strip():
        raise HTTPException(status_code=400, detail="Vui lòng chọn tháng cần xóa hoặc bật xóa toàn bộ")
    conn = get_conn()
    try:
        if all_months:
            cur = conn.execute("DELETE FROM kpi_evaluations WHERE company_id=?", (cid,))
            scope = "ALL"
        else:
            m = (month or "").strip()
            dept = (department or "").strip()
            if dept:
                cur = conn.execute(
                    "DELETE FROM kpi_evaluations WHERE company_id=? AND month=? AND department=?",
                    (cid, m, dept),
                )
                scope = f"{m}:{dept}"
            else:
                cur = conn.execute(
                    "DELETE FROM kpi_evaluations WHERE company_id=? AND month=?",
                    (cid, m),
                )
                scope = m
        deleted_cnt = cur.rowcount if cur.rowcount is not None and cur.rowcount >= 0 else 0
        log_audit(conn, actor, "delete_kpi_bulk", "kpi", scope, f"deleted={deleted_cnt}", company_id=cid)
        conn.commit()
        return {"ok": True, "deleted": deleted_cnt, "scope": scope}
    finally:
        conn.close()


@app.post("/api/kpi/init-month")
def init_kpi_month(request: Request, month: str = Query(...)):
    cid = _cid(request)
    conn = get_conn()
    try:
        c_emps, c_kpi = exec_batch(
            conn,
            [
                (
                    """
                    SELECT * FROM employees
                    WHERE company_id = ?
                      AND status IN ('Đang làm việc', 'Thử việc')
                      AND department NOT IN ('Ban Giám đốc', 'Phòng HCNS')
                    ORDER BY department, id
                    """,
                    (cid,),
                ),
                ("SELECT employee_id FROM kpi_evaluations WHERE company_id=? AND month=?", (cid, month)),
            ],
        )
        existing_ids = {r[0] for r in c_kpi.fetchall()}
        stmts = [
            (
                """
                INSERT INTO kpi_evaluations (
                    company_id, month, employee_id, employee_name, department,
                    c1_sales, c2_care, c3_info, c4_hot,
                    c5_mkt_daily, c6_mkt_system, c7_delivery,
                    c8_late, c9_absence, c10_teamwork,
                    unranked, over_3_absences, business_score, mkt_score, discipline_score,
                    total_score, grade, comment
                ) VALUES (?, ?, ?, ?, ?, 0, 0, 0, 0, 0, 0, 0, 10, 5, 5, 1, 0, 0, 0, 0, 0, 'D', '')
                """,
                (cid, month, e["id"], e["full_name"], e["department"]),
            )
            for e in c_emps.fetchall()
            if e["id"] not in existing_ids
        ]
        if stmts:
            exec_batch(conn, stmts)
        if month >= date.today().strftime("%Y-%m"):
            sync_all_employees_to_kpi(conn, cid, target_month=month)
        conn.commit()
        return {"created": len(stmts), "month": month}
    finally:
        conn.close()


def _upsert_kpi_blocks(
    conn,
    cid: int,
    actor: str,
    prefix: str,
    blocks: List[Dict[str, Any]],
    audit_action: str = "import_csv",
) -> Dict[str, Any]:
    existing_emps = conn.execute(
        "SELECT id, code, full_name, department FROM employees WHERE company_id=?",
        (cid,),
    ).fetchall()

    def _index_emps(rows):
        by_exact: Dict[str, int] = {}
        by_norm_dept: Dict[tuple, int] = {}
        by_norm_only: Dict[str, List[int]] = {}
        used_c = set()
        max_num = 0
        pat = re.compile(rf"^{re.escape(prefix)}(\d+)$", re.IGNORECASE)
        for r in rows:
            if r["code"]:
                c_up = str(r["code"]).strip().upper()
                used_c.add(c_up)
                m = pat.match(c_up)
                if m:
                    max_num = max(max_num, int(m.group(1)))
            max_num = max(max_num, len(rows))
            fn = str(r["full_name"] or "").strip()
            dept = str(r["department"] or "").strip()
            by_exact[fn] = r["id"]
            nk = strip_accents_key(fn)
            dk = strip_accents_key(dept)
            by_norm_dept[(nk, dk)] = r["id"]
            by_norm_only.setdefault(nk, []).append(r["id"])
        return by_exact, by_norm_dept, by_norm_only, used_c, max_num

    by_exact, by_norm_dept, by_norm_only, used_codes, max_num = _index_emps(existing_emps)
    next_num = max_num + 1

    # Detect names that appear in multiple different departments inside this import batch
    batch_name_depts: Dict[str, set] = {}
    for b in blocks:
        for r in b["records"]:
            canon = NAME_ALIASES.get(r["employee_name"], r["employee_name"])
            nk = strip_accents_key(canon)
            dk = strip_accents_key(r["department"])
            if nk:
                batch_name_depts.setdefault(nk, set()).add(dk)
    multi_dept_names = {nk for nk, dset in batch_name_depts.items() if len(dset) > 1}

    def _resolve_emp_id(raw_name: str, dept: str) -> Optional[int]:
        canon = NAME_ALIASES.get(raw_name, raw_name)
        nk = strip_accents_key(canon)
        dk = strip_accents_key(dept)
        # 1. Always prefer exact (name + department) match first so same-name staff in different branches stay distinct
        if (nk, dk) in by_norm_dept:
            return by_norm_dept[(nk, dk)]
        # 2. Only fall back to name-only matching when the name is unique across both DB and this import batch
        if nk not in multi_dept_names:
            cands = by_norm_only.get(nk) or []
            if len(cands) == 1:
                return cands[0]
            if canon in by_exact and len(cands) <= 1:
                return by_exact[canon]
        return None

    new_emp_stmts: List[tuple] = []
    pending_new_keys: set = set()
    for b in blocks:
        m = b["month"]
        for r in b["records"]:
            canon = NAME_ALIASES.get(r["employee_name"], r["employee_name"])
            nk_dept = (strip_accents_key(canon), strip_accents_key(r["department"]))
            if _resolve_emp_id(r["employee_name"], r["department"]) is None and nk_dept not in pending_new_keys:
                while f"{prefix}{next_num:03d}".upper() in used_codes:
                    next_num += 1
                new_code = f"{prefix}{next_num:03d}"
                next_num += 1
                used_codes.add(new_code.upper())
                new_emp_stmts.append((
                    """
                    INSERT INTO employees (company_id, code, full_name, department, position, join_date, status, base_salary, allowance)
                    VALUES (?, ?, ?, ?, 'Nhân viên Kinh doanh', ?, 'Đang làm việc', 9000000, 1800000)
                    """,
                    (cid, new_code, canon, r["department"], f"{m}-01"),
                ))
                pending_new_keys.add(nk_dept)

    if new_emp_stmts:
        exec_batch(conn, new_emp_stmts)
        by_exact, by_norm_dept, by_norm_only, used_codes, _ = _index_emps(
            conn.execute("SELECT id, code, full_name, department FROM employees WHERE company_id=?", (cid,)).fetchall()
        )

    kpi_upsert_sql = """
        INSERT INTO kpi_evaluations (
            company_id, month, employee_id, employee_name, department,
            c1_sales, c2_care, c3_info, c4_hot,
            c5_mkt_daily, c6_mkt_system, c7_delivery,
            c8_late, c9_absence, c10_teamwork,
            unranked, over_3_absences, business_score, mkt_score, discipline_score,
            total_score, grade, comment
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(month, employee_id) DO UPDATE SET
            employee_name=excluded.employee_name,
            department=excluded.department,
            c1_sales=excluded.c1_sales,
            c2_care=excluded.c2_care,
            c3_info=excluded.c3_info,
            c4_hot=excluded.c4_hot,
            c5_mkt_daily=excluded.c5_mkt_daily,
            c6_mkt_system=excluded.c6_mkt_system,
            c7_delivery=excluded.c7_delivery,
            c8_late=excluded.c8_late,
            c9_absence=excluded.c9_absence,
            c10_teamwork=excluded.c10_teamwork,
            unranked=excluded.unranked,
            over_3_absences=excluded.over_3_absences,
            business_score=excluded.business_score,
            mkt_score=excluded.mkt_score,
            discipline_score=excluded.discipline_score,
            total_score=excluded.total_score,
            grade=excluded.grade,
            comment=excluded.comment
    """

    months_imported: List[str] = []
    kpi_stmts: List[tuple] = []
    for b in blocks:
        m = b["month"]
        if m not in months_imported:
            months_imported.append(m)
        for r in b["records"]:
            emp_id = _resolve_emp_id(r["employee_name"], r["department"])
            if emp_id is None:
                continue
            kpi_stmts.append((
                kpi_upsert_sql,
                (
                    cid, m, emp_id, r["employee_name"], r["department"],
                    r["c1_sales"], r["c2_care"], r["c3_info"], r["c4_hot"],
                    r["c5_mkt_daily"], r["c6_mkt_system"], r["c7_delivery"],
                    r["c8_late"], r["c9_absence"], r["c10_teamwork"],
                    int(bool(r.get("unranked", 0))), int(bool(r.get("over_3_absences", 0))),
                    r["business_score"], r["mkt_score"], r["discipline_score"],
                    r["total_score"], r["grade"], r.get("comment") or "",
                ),
            ))

    if kpi_stmts:
        exec_batch(conn, kpi_stmts)
    log_audit(conn, actor, audit_action, "kpi", ",".join(months_imported), f"imported={len(kpi_stmts)}", company_id=cid)
    conn.commit()
    return {
        "imported": len(kpi_stmts),
        "months": months_imported,
        "created_employees": len(new_emp_stmts),
    }


class KpiImportRecordsIn(BaseModel):
    records: List[Dict[str, Any]]
    default_month: Optional[str] = None


@app.post("/api/kpi/import-records")
def import_kpi_records(payload: KpiImportRecordsIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    prefix = _company_code_prefix(request)
    fallback_month = _default_month(payload.default_month)

    if not payload.records:
        raise HTTPException(status_code=400, detail="Danh sách bản ghi KPI trống")

    criteria_keys = [
        "c1_sales", "c2_care", "c3_info", "c4_hot",
        "c5_mkt_daily", "c6_mkt_system", "c7_delivery",
        "c8_late", "c9_absence", "c10_teamwork",
    ]
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    month_order: List[str] = []

    for raw in payload.records:
        emp_name = str(raw.get("employee_name") or "").strip()
        if not emp_name:
            continue
        dept = str(raw.get("department") or "").strip() or "Phòng Kinh doanh"
        m = str(raw.get("month") or "").strip()
        if not re.match(r"^\d{4}-\d{2}$", m):
            m = fallback_month

        unranked = 1 if raw.get("unranked") else 0
        over_3 = 1 if raw.get("over_3_absences") else 0

        scores: Dict[str, float] = {}
        for k in criteria_keys:
            try:
                scores[k] = round(float(raw.get(k) or 0), 2)
            except (TypeError, ValueError):
                scores[k] = 0.0

        biz = round(scores["c1_sales"] + scores["c2_care"] + scores["c3_info"] + scores["c4_hot"], 2)
        mkt = round(scores["c5_mkt_daily"] + scores["c6_mkt_system"] + scores["c7_delivery"], 2)
        disc = round(scores["c8_late"] + scores["c9_absence"] + scores["c10_teamwork"], 2)
        calc_total = round(biz + mkt + disc, 2)

        raw_total = raw.get("total_score")
        try:
            explicit_total = round(float(raw_total), 2) if raw_total is not None and str(raw_total).strip() != "" else None
        except (TypeError, ValueError):
            explicit_total = None

        if unranked:
            final_total = 0.0
        elif explicit_total is not None and (explicit_total > 0 or calc_total == 0):
            final_total = explicit_total
        else:
            final_total = calc_total
        raw_grade = str(raw.get("grade") or "").strip().upper()
        grade = "D" if unranked else (raw_grade if raw_grade in ("A", "B", "C", "D") else compute_grade(final_total, over_3_absences=bool(over_3)))

        # Preserve fallback group scores if sub-criteria are all 0 but group scores were supplied
        raw_biz = raw.get("business_score")
        raw_mkt = raw.get("mkt_score")
        raw_disc = raw.get("discipline_score")
        if biz == 0 and raw_biz is not None:
            try:
                biz = round(float(raw_biz), 2)
            except (TypeError, ValueError):
                pass
        if mkt == 0 and raw_mkt is not None:
            try:
                mkt = round(float(raw_mkt), 2)
            except (TypeError, ValueError):
                pass
        if disc == 0 and raw_disc is not None:
            try:
                disc = round(float(raw_disc), 2)
            except (TypeError, ValueError):
                pass

        rec = {
            "month": m,
            "employee_name": emp_name,
            "department": dept,
            **scores,
            "unranked": unranked,
            "over_3_absences": over_3,
            "business_score": 0.0 if unranked else biz,
            "mkt_score": 0.0 if unranked else mkt,
            "discipline_score": 0.0 if unranked else disc,
            "total_score": final_total,
            "grade": grade,
            "comment": str(raw.get("comment") or "").strip(),
        }
        if m not in grouped:
            grouped[m] = []
            month_order.append(m)
        grouped[m].append(rec)

    blocks = [{"month": m, "records": grouped[m]} for m in month_order if grouped[m]]
    if not blocks:
        raise HTTPException(status_code=400, detail="Không có dòng KPI hợp lệ để nhập")

    conn = get_conn()
    try:
        return _upsert_kpi_blocks(conn, cid, actor, prefix, blocks, audit_action="import_kpi")
    finally:
        conn.close()


@app.post("/api/kpi/import-csv")
@app.post("/api/kpi/import")
async def import_kpi_csv(request: Request, file: UploadFile = File(...), default_month: Optional[str] = Form(None)):
    cid = _cid(request)
    actor = _actor(request)
    prefix = _company_code_prefix(request)
    raw_bytes = await file.read()
    try:
        blocks = parse_kpi_file_bytes(raw_bytes, filename=file.filename or "", default_month=default_month)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not blocks:
        raise HTTPException(status_code=400, detail="Không nhận diện được định dạng bảng KPI trong file Excel/CSV")

    conn = get_conn()
    try:
        return _upsert_kpi_blocks(conn, cid, actor, prefix, blocks, audit_action="import_csv")
    finally:
        conn.close()


@app.get("/api/kpi/export-csv")
def export_kpi_csv(request: Request, month: Optional[str] = None):
    cid = _cid(request)
    comp = _company(request)
    active_month = _default_month(month)
    conn = get_conn()
    try:
        rows = rows_to_dicts(
            conn.execute("SELECT * FROM kpi_evaluations WHERE company_id=? AND month=? ORDER BY id ASC", (cid, active_month)).fetchall()
        )
        if not rows:
            raise HTTPException(status_code=404, detail="Không có dữ liệu KPI cho tháng này")
        csv_text = export_kpi_csv_text(active_month, rows)
        slug_tag = re.sub(r"[^A-Za-z0-9_-]", "_", comp.get("slug") or "HR")
        return PlainTextResponse(
            content="\ufeff" + csv_text,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="KPI_{active_month}_{slug_tag}.csv"'},
        )
    finally:
        conn.close()


@app.get("/api/kpi/template-csv")
def export_kpi_template_csv(request: Request, month: Optional[str] = None):
    cid = _cid(request)
    comp = _company(request)
    active_month = _default_month(month)
    default_dept = "CN Mê Linh" if cid == DEFAULT_COMPANY_ID else "Phòng Kinh doanh"
    sample_cols = [
        {"employee_name": "Nhân viên 1", "department": default_dept, "c1_sales": 0, "c2_care": 0, "c3_info": 0, "c4_hot": 0, "c5_mkt_daily": 0, "c6_mkt_system": 0, "c7_delivery": 0, "c8_late": 10, "c9_absence": 5, "c10_teamwork": 5, "business_score": 0, "mkt_score": 0, "discipline_score": 20, "total_score": 20, "grade": "D", "unranked": 0, "comment": ""},
    ]
    csv_text = export_kpi_csv_text(active_month, sample_cols)
    slug_tag = re.sub(r"[^A-Za-z0-9_-]", "_", comp.get("slug") or "HR")
    return PlainTextResponse(
        content="\ufeff" + csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="Mau_KPI_{active_month}_{slug_tag}.csv"'},
    )


@app.get("/api/kpi/template-xlsx")
def export_kpi_template_xlsx(request: Request, month: Optional[str] = None, mode: str = "flat"):
    cid = _cid(request)
    comp = _company(request)
    active_month = _default_month(month)
    norm_mode = "matrix" if (mode or "").strip().lower() == "matrix" else "flat"

    conn = get_conn()
    try:
        emps = conn.execute(
            "SELECT full_name, department FROM employees WHERE company_id=? AND status != 'Đã nghỉ việc' ORDER BY department ASC, full_name ASC LIMIT 12",
            (cid,),
        ).fetchall()
    finally:
        conn.close()

    if emps:
        sample_records = [
            {
                "employee_name": e["full_name"],
                "department": e["department"] or "Phòng Kinh doanh",
                "month": active_month,
                "c1_sales": 25, "c2_care": 5, "c3_info": 8, "c4_hot": 5,
                "c5_mkt_daily": 9, "c6_mkt_system": 10, "c7_delivery": 10,
                "c8_late": 10, "c9_absence": 5, "c10_teamwork": 5,
                "business_score": 43, "mkt_score": 29, "discipline_score": 20,
                "total_score": 92, "grade": "A", "unranked": 0, "comment": "",
            }
            for e in emps
        ]
    else:
        default_dept = "CN Mê Linh" if cid == DEFAULT_COMPANY_ID else "Phòng Kinh doanh"
        sample_records = [
            {
                "employee_name": "Nguyễn Văn A", "department": default_dept, "month": active_month,
                "c1_sales": 26, "c2_care": 5, "c3_info": 9, "c4_hot": 5,
                "c5_mkt_daily": 9, "c6_mkt_system": 10, "c7_delivery": 10,
                "c8_late": 10, "c9_absence": 5, "c10_teamwork": 5,
                "business_score": 45, "mkt_score": 29, "discipline_score": 20,
                "total_score": 94, "grade": "A", "unranked": 0, "comment": "Hoàn thành tốt",
            },
            {
                "employee_name": "Trần Thị B", "department": default_dept, "month": active_month,
                "c1_sales": 20, "c2_care": 4, "c3_info": 7, "c4_hot": 4,
                "c5_mkt_daily": 8, "c6_mkt_system": 8, "c7_delivery": 10,
                "c8_late": 10, "c9_absence": 5, "c10_teamwork": 4,
                "business_score": 35, "mkt_score": 26, "discipline_score": 19,
                "total_score": 80, "grade": "B", "unranked": 0, "comment": "",
            },
        ]

    xlsx_bytes = build_kpi_template_xlsx(
        active_month,
        sample_records,
        company_name=comp.get("name") or "",
        mode=norm_mode,
    )
    tag = "MaTran" if norm_mode == "matrix" else "Bang"
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="Mau_KPI_{tag}_{active_month}.xlsx"'},
    )


@app.get("/api/kpi/export-xlsx")
def export_kpi_xlsx_endpoint(request: Request, month: Optional[str] = None):
    cid = _cid(request)
    comp = _company(request)
    active_month = _default_month(month)
    conn = get_conn()
    try:
        rows = rows_to_dicts(
            conn.execute(
                "SELECT * FROM kpi_evaluations WHERE company_id=? AND month=? ORDER BY department ASC, id ASC",
                (cid, active_month),
            ).fetchall()
        )
        if not rows:
            raise HTTPException(status_code=404, detail="Không có dữ liệu KPI cho tháng này")
        xlsx_bytes = build_kpi_export_xlsx(active_month, rows, company_name=comp.get("name") or "")
        return Response(
            content=xlsx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="KPI_{active_month}.xlsx"'},
        )
    finally:
        conn.close()


# ---------- Rewards & Discipline ----------

@app.get("/api/rewards")
def list_rewards(request: Request, category: str = "", month: str = ""):
    cid = _cid(request)
    conn = get_conn()
    try:
        sql = """
            SELECT r.*, e.full_name, e.code as emp_code, e.department, e.position, e.dob, e.cccd
            FROM rewards_discipline r JOIN employees e ON r.employee_id = e.id
            WHERE r.company_id = ? AND e.company_id = ?
        """
        params: List[Any] = [cid, cid]
        if category:
            sql += " AND r.category = ?"
            params.append(category)
        if month:
            sql += " AND r.month = ?"
            params.append(month)
        sql += " ORDER BY r.id DESC"
        return rows_to_dicts(conn.execute(sql, params).fetchall())
    finally:
        conn.close()


@app.post("/api/rewards")
def create_reward(payload: RewardDisciplineIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        _assert_emp_in_company(conn, payload.employee_id, cid)
        dno = (payload.decision_no or "").strip()
        if not dno:
            prefix = "KT" if payload.category == "Khen thưởng" else "KL"
            dno = generate_unique_code(conn, "rewards_discipline", "decision_no", f"QĐ-{prefix}-{date.today().year}/", width=2, company_id=cid)
        cur = conn.execute(
            """
            INSERT INTO rewards_discipline (company_id, decision_no, employee_id, category, action_type, month, decision_date, amount, reason, approver)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (cid, dno, payload.employee_id, payload.category, payload.action_type, payload.month, payload.decision_date, payload.amount, payload.reason, payload.approver),
        )
        log_audit(conn, actor, "create", "reward_discipline", cur.lastrowid, f"{dno} ({payload.category}: {payload.amount})", company_id=cid)
        conn.commit()
        return {"id": cur.lastrowid, "decision_no": dno}
    finally:
        conn.close()


@app.put("/api/rewards/{rd_id}")
def update_reward(rd_id: int, payload: RewardDisciplineIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        existing = conn.execute("SELECT * FROM rewards_discipline WHERE id=? AND company_id=?", (rd_id, cid)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Không tìm thấy quyết định")
        _assert_emp_in_company(conn, payload.employee_id, cid)
        dno = (payload.decision_no or "").strip() or str(existing["decision_no"])
        dup = conn.execute(
            "SELECT id FROM rewards_discipline WHERE company_id=? AND decision_no=? AND id != ?",
            (cid, dno, rd_id),
        ).fetchone()
        if dup:
            raise HTTPException(status_code=400, detail=f"Số quyết định '{dno}' đã tồn tại")
        conn.execute(
            """
            UPDATE rewards_discipline SET
                decision_no=?, employee_id=?, category=?, action_type=?, month=?,
                decision_date=?, amount=?, reason=?, approver=?
            WHERE id=? AND company_id=?
            """,
            (
                dno, payload.employee_id, payload.category, payload.action_type, payload.month,
                payload.decision_date, payload.amount, payload.reason, payload.approver, rd_id, cid,
            ),
        )
        log_audit(conn, actor, "update", "reward_discipline", rd_id, f"{dno} ({payload.category}: {payload.amount})", company_id=cid)
        conn.commit()
        return {"ok": True, "id": rd_id, "decision_no": dno}
    finally:
        conn.close()


@app.delete("/api/rewards/{rd_id}")
def delete_reward(rd_id: int, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        row = conn.execute("SELECT id FROM rewards_discipline WHERE id=? AND company_id=?", (rd_id, cid)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy quyết định")
        conn.execute("DELETE FROM rewards_discipline WHERE id=? AND company_id=?", (rd_id, cid))
        log_audit(conn, actor, "delete", "reward_discipline", rd_id, company_id=cid)
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- Payroll ----------

@app.get("/api/payroll")
def get_payroll(request: Request, month: Optional[str] = None, department: str = ""):
    cid = _cid(request)
    active_month = _default_month(month)
    conn = get_conn()
    try:
        sql = """
            SELECT p.*, e.full_name, e.code as emp_code, e.department, e.position, e.bank_account, e.bank_name
            FROM payroll p JOIN employees e ON p.employee_id = e.id
            WHERE p.company_id = ? AND e.company_id = ? AND p.month = ?
        """
        params: List[Any] = [cid, cid, active_month]
        if department:
            sql += " AND e.department = ?"
            params.append(department)
        sql += " ORDER BY e.department, p.net_salary DESC"
        rows = rows_to_dicts(conn.execute(sql, params).fetchall())
        totals = {
            "count": len(rows),
            "total_base": sum(r["base_salary"] for r in rows),
            "total_allowance": sum(r["allowance"] for r in rows),
            "total_kpi_bonus": sum(r["kpi_bonus"] for r in rows),
            "total_rewards": sum(r["reward_amount"] for r in rows),
            "total_penalties": sum(r["penalty_amount"] for r in rows),
            "total_bhxh": sum(r["bhxh_deduction"] for r in rows),
            "total_net": sum(r["net_salary"] for r in rows),
        }
        return {"month": active_month, "rows": rows, "totals": totals}
    finally:
        conn.close()


@app.post("/api/payroll/calculate")
def recalc_payroll(payload: PayrollCalcIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        bmap = {"A": payload.bonus_a, "B": payload.bonus_b, "C": payload.bonus_c, "D": payload.bonus_d}
        res = calculate_payroll_for_month(conn, payload.month, bmap, force=payload.force, company_id=cid)
        log_audit(
            conn,
            actor,
            "calculate_payroll",
            "payroll",
            payload.month,
            f"calculated={res['calculated']}, skipped_locked={res['skipped_locked']}, force={payload.force}",
            company_id=cid,
        )
        conn.commit()
        return {
            "calculated": res["calculated"],
            "skipped_locked": res["skipped_locked"],
            "missing_attendance": res["missing_attendance"],
            "month": payload.month,
        }
    finally:
        conn.close()


@app.post("/api/payroll/status")
def set_payroll_status(payload: PayrollStatusIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    if payload.status not in ("Nháp", "Đã chốt", "Đã chi trả"):
        raise HTTPException(status_code=400, detail="Trạng thái bảng lương không hợp lệ")
    conn = get_conn()
    try:
        conn.execute("UPDATE payroll SET status=? WHERE company_id=? AND month=?", (payload.status, cid, payload.month))
        log_audit(conn, actor, "status_payroll", "payroll", payload.month, payload.status, company_id=cid)
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.get("/api/payroll/export-csv")
def export_payroll_csv(request: Request, month: Optional[str] = None):
    cid = _cid(request)
    active_month = _default_month(month)
    conn = get_conn()
    try:
        rows = rows_to_dicts(conn.execute(
            """
            SELECT e.code, e.full_name, e.department, e.position, p.base_salary, p.allowance,
                   p.standard_days, p.actual_days, p.ot_hours, p.ot_pay, p.kpi_grade, p.kpi_score,
                   p.kpi_bonus, p.reward_amount, p.penalty_amount, p.bhxh_deduction, p.net_salary, p.status
            FROM payroll p JOIN employees e ON p.employee_id = e.id
            WHERE p.company_id = ? AND e.company_id = ? AND p.month = ?
            ORDER BY e.department, e.id
            """,
            (cid, cid, active_month),
        ).fetchall())
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["Mã NV", "Họ tên", "Chi nhánh/BP", "Chức danh", "Lương cơ bản", "Phụ cấp", "Công chuẩn", "Công thực tế", "Giờ OT", "Tiền OT", "Hạng KPI", "Điểm KPI", "Thưởng KPI", "Khen thưởng", "Kỷ luật/Phạt", "Trừ BHXH (10.5%)", "Thực lĩnh", "Trạng thái"])
        for r in rows:
            w.writerow([r["code"], r["full_name"], r["department"], r["position"], r["base_salary"], r["allowance"], r["standard_days"], r["actual_days"], r["ot_hours"], r["ot_pay"], r["kpi_grade"], r["kpi_score"], r["kpi_bonus"], r["reward_amount"], r["penalty_amount"], r["bhxh_deduction"], r["net_salary"], r["status"]])
        return PlainTextResponse(
            content="\ufeff" + buf.getvalue(),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="Bang_Luong_{active_month}.csv"'},
        )
    finally:
        conn.close()


# ---------- Reports, Audit Logs & System Backup ----------

@app.get("/api/audit-logs")
def list_audit_logs(request: Request, limit: int = Query(default=100, ge=1, le=500)):
    cid = _cid(request)
    conn = get_conn()
    try:
        return rows_to_dicts(
            conn.execute("SELECT * FROM audit_logs WHERE company_id=? ORDER BY id DESC LIMIT ?", (cid, limit)).fetchall()
        )
    finally:
        conn.close()


@app.get("/api/system/email-settings")
def get_system_email_settings(request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        cfg = get_email_settings(conn, include_secrets=False, company_id=cid)
        last_log = conn.execute(
            "SELECT created_at, action, detail FROM audit_logs WHERE company_id=? AND action IN ('email_sent', 'email_failed') ORDER BY id DESC LIMIT 1",
            (cid,),
        ).fetchone()
        cfg["last_email_log"] = dict(last_log) if last_log else None
        return cfg
    finally:
        conn.close()


@app.post("/api/system/email-settings")
def update_system_email_settings(payload: EmailSettingsIn, request: Request):
    cid = _cid(request)
    actor = _actor(request)
    conn = get_conn()
    try:
        saved = save_email_settings(conn, payload.model_dump(), company_id=cid)
        log_audit(conn, actor, "update_email_settings", "system", "", f"enabled={saved['enabled']}, provider={saved['provider']}", company_id=cid)
        conn.commit()
        return {"ok": True, "settings": saved}
    finally:
        conn.close()


@app.post("/api/system/email-settings/test")
def test_system_email_settings(payload: EmailTestIn, request: Request):
    cid = _cid(request)
    comp = _company(request)
    short_name = comp.get("short_name") or comp.get("name") or "HR"
    conn = get_conn()
    try:
        cfg = get_email_settings(conn, include_secrets=True, company_id=cid)
        base_url = _resolve_public_base_url(request, cfg.get("public_base_url", ""))
        sample_link = f"{base_url}/quan-ly/?c={comp.get('slug', '')}" if cid != DEFAULT_COMPANY_ID else f"{base_url}/quan-ly/"
        subj = f"[{short_name}] Email kiểm tra cấu hình thông báo duyệt đơn"
        text_body = f"Đây là email kiểm tra từ Hệ thống Nhân sự {short_name}.\nLink Cổng Quản lý: {sample_link}"
        html_body = (
            f"<div style='font-family:Arial,sans-serif;padding:16px'>"
            f"<h3>Kết nối Email thành công!</h3>"
            f"<p>Hệ thống <strong>{short_name}</strong> đã sẵn sàng gửi thông báo duyệt đơn tự động kèm link đăng nhập nhanh.</p>"
            f"<p><a href='{sample_link}'>Mở Cổng Quản lý</a></p></div>"
        )
        ok, detail = send_email_message(cfg, payload.to_email, subj, html_body, text_body, company=comp)
        if not ok:
            raise HTTPException(status_code=400, detail=detail)
        return {"ok": True, "detail": detail}
    finally:
        conn.close()


@app.post("/api/system/import-dong-nam-master")
def run_import_dong_nam_master(request: Request, update_existing: bool = True):
    cid = _cid(request)
    conn = get_conn()
    try:
        res = import_dong_nam_master(conn, update_existing=update_existing, company_id=cid)
        kpi_sync = sync_all_employees_to_kpi(conn, cid)
        conn.commit()
        return {"ok": True, **res, "kpi_synced": kpi_sync["synced"], "kpi_removed": kpi_sync["removed"]}
    finally:
        conn.close()


@app.get("/api/system/backup-json")
def export_system_backup_json(request: Request):
    cid = _cid(request)
    comp = _company(request)
    conn = get_conn()
    try:
        tables = (
            "employees", "contracts", "social_insurance", "candidates",
            "attendance", "hr_requests", "kpi_evaluations", "rewards_discipline", "payroll",
        )
        cursors = exec_batch(conn, [(f"SELECT * FROM {t} WHERE company_id=?", (cid,)) for t in tables])
        payload: Dict[str, Any] = {
            "exported_at": datetime.now().isoformat(timespec="seconds"),
            "version": 2,
            "company": comp,
            "tables": {},
        }
        for t, cur in zip(tables, cursors):
            rows = rows_to_dicts(cur.fetchall())
            if t == "employees":
                for r in rows:
                    r.pop("manager_pin_hash", None)
            payload["tables"][t] = rows
        slug_tag = re.sub(r"[^A-Za-z0-9_-]", "_", comp.get("slug") or "HR")
        fname = f"{slug_tag}_Backup_{date.today().isoformat()}.json"
        return Response(
            content=json.dumps(payload, ensure_ascii=False, indent=2),
            media_type="application/json; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{fname}"'},
        )
    finally:
        conn.close()


@app.get("/api/reports/overview")
def get_reports_overview(request: Request):
    cid = _cid(request)
    conn = get_conn()
    try:
        c_dept, c_pbm, c_pbd, c_akpi, c_bhxh, c_rd_emp, c_rd_list = exec_batch(
            conn,
            [
                (
                    """
                    SELECT department,
                           COUNT(*) as total,
                           SUM(CASE WHEN status IN ('Đang làm việc', 'Thử việc') THEN 1 ELSE 0 END) as active,
                           SUM(CASE WHEN status = 'Đã nghỉ việc' THEN 1 ELSE 0 END) as resigned,
                           SUM(CASE WHEN gender = 'Nam' AND status != 'Đã nghỉ việc' THEN 1 ELSE 0 END) as male,
                           SUM(CASE WHEN gender = 'Nữ' AND status != 'Đã nghỉ việc' THEN 1 ELSE 0 END) as female
                    FROM employees
                    WHERE company_id = ?
                    GROUP BY department
                    ORDER BY active DESC
                    """,
                    (cid,),
                ),
                (
                    """
                    SELECT month,
                           COUNT(*) as headcount,
                           SUM(base_salary) as sum_base,
                           SUM(allowance) as sum_allowance,
                           SUM(kpi_bonus) as sum_kpi_bonus,
                           SUM(reward_amount) as sum_rewards,
                           SUM(penalty_amount) as sum_penalties,
                           SUM(bhxh_deduction) as sum_bhxh_emp,
                           SUM(net_salary) as sum_net
                    FROM payroll
                    WHERE company_id = ?
                    GROUP BY month
                    ORDER BY month
                    """,
                    (cid,),
                ),
                (
                    """
                    SELECT e.department,
                           COUNT(*) as records,
                           SUM(p.net_salary) as total_net,
                           ROUND(AVG(p.net_salary)) as avg_net,
                           SUM(p.kpi_bonus) as total_kpi_bonus
                    FROM payroll p JOIN employees e ON p.employee_id = e.id
                    WHERE p.company_id = ? AND e.company_id = ?
                      AND p.month = (SELECT MAX(month) FROM payroll WHERE company_id = ?)
                    GROUP BY e.department
                    ORDER BY total_net DESC
                    """,
                    (cid, cid, cid),
                ),
                (
                    """
                    SELECT e.id, e.code, e.full_name, e.department, e.status,
                           SUM(CASE WHEN k.unranked=0 THEN 1 ELSE 0 END) as months_evaluated,
                           COUNT(k.id) as total_kpi_rows,
                           ROUND(AVG(CASE WHEN k.unranked=0 THEN k.total_score END), 1) as avg_score,
                           SUM(CASE WHEN k.grade='A' AND k.unranked=0 THEN 1 ELSE 0 END) as count_a,
                           SUM(CASE WHEN k.grade='B' AND k.unranked=0 THEN 1 ELSE 0 END) as count_b,
                           SUM(CASE WHEN k.grade='C' AND k.unranked=0 THEN 1 ELSE 0 END) as count_c,
                           SUM(CASE WHEN k.grade='D' AND k.unranked=0 THEN 1 ELSE 0 END) as count_d
                    FROM employees e
                    JOIN kpi_evaluations k ON e.id = k.employee_id
                    WHERE e.company_id = ? AND k.company_id = ?
                    GROUP BY e.id
                    ORDER BY CASE WHEN avg_score IS NULL THEN 1 ELSE 0 END, avg_score DESC
                    """,
                    (cid, cid),
                ),
                (
                    """
                    SELECT status, COUNT(*) as count, SUM(salary_base) as total_base
                    FROM social_insurance
                    WHERE company_id = ?
                    GROUP BY status
                    """,
                    (cid,),
                ),
                (
                    """
                    SELECT e.id as employee_id, e.code, e.full_name, e.department, e.status,
                           SUM(CASE WHEN r.category='Khen thưởng' THEN 1 ELSE 0 END) as reward_count,
                           SUM(CASE WHEN r.category='Khen thưởng' THEN r.amount ELSE 0 END) as reward_amount,
                           SUM(CASE WHEN r.category='Kỷ luật' THEN 1 ELSE 0 END) as discipline_count,
                           SUM(CASE WHEN r.category='Kỷ luật' THEN r.amount ELSE 0 END) as discipline_amount,
                           MAX(CASE WHEN r.category='Kỷ luật' THEN r.decision_date ELSE '' END) as latest_discipline_date
                    FROM rewards_discipline r
                    JOIN employees e ON r.employee_id = e.id
                    WHERE r.company_id = ? AND e.company_id = ?
                    GROUP BY e.id
                    ORDER BY discipline_count DESC, discipline_amount DESC, reward_count DESC
                    """,
                    (cid, cid),
                ),
                (
                    """
                    SELECT r.id, r.decision_no, r.employee_id, e.code as emp_code, e.full_name, e.department,
                           r.category, r.action_type, r.month, r.decision_date, r.amount, r.reason, r.approver
                    FROM rewards_discipline r
                    JOIN employees e ON r.employee_id = e.id
                    WHERE r.company_id = ? AND e.company_id = ?
                    ORDER BY r.decision_date DESC, r.id DESC
                    """,
                    (cid, cid),
                ),
            ],
        )
        dept_hr = rows_to_dicts(c_dept.fetchall())
        payroll_by_month = rows_to_dicts(c_pbm.fetchall())
        payroll_by_dept = rows_to_dicts(c_pbd.fetchall())
        annual_kpi = rows_to_dicts(c_akpi.fetchall())
        bhxh_summary = rows_to_dicts(c_bhxh.fetchall())
        rd_summary = rows_to_dicts(c_rd_emp.fetchall())
        rd_records = rows_to_dicts(c_rd_list.fetchall())

        rd_by_emp = {r["employee_id"]: r for r in rd_summary}
        latest_disc_reason: Dict[int, str] = {}
        for rec in rd_records:
            if rec.get("category") == "Kỷ luật" and rec["employee_id"] not in latest_disc_reason:
                latest_disc_reason[rec["employee_id"]] = rec.get("action_type") or rec.get("reason") or ""
        for r in rd_summary:
            r["latest_discipline_summary"] = latest_disc_reason.get(r["employee_id"], "")

        for row in annual_kpi:
            ranked_m = int(row.get("months_evaluated") or 0)
            avg = row["avg_score"]
            if ranked_m == 0 or avg is None:
                row["year_end_rank"] = "Chưa xếp hạng"
            elif avg >= 85:
                row["year_end_rank"] = "Tốt (A)"
            elif avg >= 75:
                row["year_end_rank"] = "Khá (B)"
            elif avg >= 60:
                row["year_end_rank"] = "Trung bình (C)"
            else:
                row["year_end_rank"] = "Yếu (D)"
            emp_rd = rd_by_emp.get(row["id"]) or {}
            row["discipline_count"] = int(emp_rd.get("discipline_count") or 0)
            row["discipline_amount"] = int(emp_rd.get("discipline_amount") or 0)
            row["reward_count"] = int(emp_rd.get("reward_count") or 0)
            row["reward_amount"] = int(emp_rd.get("reward_amount") or 0)

        rd_totals = {
            "total_rewards": sum(1 for r in rd_records if r.get("category") == "Khen thưởng"),
            "total_reward_amount": sum(int(r.get("amount") or 0) for r in rd_records if r.get("category") == "Khen thưởng"),
            "total_disciplines": sum(1 for r in rd_records if r.get("category") == "Kỷ luật"),
            "total_discipline_amount": sum(int(r.get("amount") or 0) for r in rd_records if r.get("category") == "Kỷ luật"),
            "disciplined_employees": sum(1 for r in rd_summary if int(r.get("discipline_count") or 0) > 0),
        }

        return {
            "dept_hr": dept_hr,
            "payroll_by_month": payroll_by_month,
            "payroll_by_dept": payroll_by_dept,
            "annual_kpi": annual_kpi,
            "bhxh_summary": bhxh_summary,
            "rewards_discipline_summary": rd_summary,
            "rewards_discipline_records": rd_records,
            "rd_totals": rd_totals,
        }
    finally:
        conn.close()
