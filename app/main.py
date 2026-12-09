import base64
import csv
import hmac
import io
import json
import mimetypes
import os
import re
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
    DEFAULT_KPI_BONUSES,
    NAME_ALIASES,
    calculate_payroll_for_month,
    compute_contract_status,
    exec_batch,
    generate_unique_code,
    get_conn,
    init_schema,
    log_audit,
)
from app.dong_nam_master import import_dong_nam_master
from app.kpi_csv import KPI_CRITERIA, compute_grade, export_kpi_csv_text, parse_kpi_csv_text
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
    check_rate_limit,
    get_allowed_cors_origins,
    get_app_pin_config,
    get_client_ip,
    hash_pin_pbkdf2,
    invalidate_app_pin_cache,
    is_manager_employee,
    is_subordinate_for_manager,
    resolve_manager_employee,
    resolve_manager_label,
    sign_app_pin_token,
    sign_manager_magic_token,
    sign_manager_token,
    verify_app_pin_input,
    verify_app_pin_token,
    verify_manager_magic_token,
    verify_manager_token,
    verify_pin_pbkdf2,
)
from app.services import (
    apply_approved_request_to_attendance,
    read_recruitment_firebase_config,
    rollback_request_from_attendance,
    rows_to_dicts,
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
_SIBLING_RECRUITMENT_DIR = BASE_DIR.parent / "he-thong-tuyen-dung"
_EMBEDDED_RECRUITMENT_DIR = BASE_DIR / "tuyen_dung"
RECRUITMENT_DIR = _SIBLING_RECRUITMENT_DIR if _SIBLING_RECRUITMENT_DIR.exists() else _EMBEDDED_RECRUITMENT_DIR

_TD_SYNC_LOCK = threading.Lock()


def _default_month(month: Optional[str] = None) -> str:
    return (month or "").strip() or date.today().strftime("%Y-%m")


@asynccontextmanager
async def lifespan(_: FastAPI):
    conn = get_conn()
    try:
        init_schema(conn)
    finally:
        conn.close()
    yield


app = FastAPI(title="Auto Đông Nam — HR, KPI & Recruitment Bridge", lifespan=lifespan)


@app.middleware("http")
async def security_and_auth_middleware(request: Request, call_next):
    access_password = os.environ.get("HR_ACCESS_PASSWORD", "")
    path = request.url.path
    is_public_path = (
        path == "/api/health"
        or path in ("/nop-don", "/nop-don/", "/quan-ly", "/quan-ly/")
        or path.startswith("/api/public/")
    )
    if access_password and not is_public_path and request.method != "OPTIONS":
        expected_user = os.environ.get("HR_ACCESS_USER", "admin")
        auth_header = request.headers.get("Authorization", "")
        authorized = False
        if auth_header.startswith("Basic "):
            try:
                decoded = base64.b64decode(auth_header[6:].strip()).decode("utf-8")
                user_part, sep, pass_part = decoded.partition(":")
                if sep and hmac.compare_digest(user_part, expected_user) and hmac.compare_digest(pass_part, access_password):
                    authorized = True
            except Exception:
                authorized = False
        if not authorized:
            return Response(
                content="Vui lòng đăng nhập để truy cập hệ thống Auto Đông Nam.",
                status_code=401,
                headers={"WWW-Authenticate": 'Basic realm="Auto Dong Nam"'},
            )

    is_pin_exempt = (
        path == "/api/health"
        or path.startswith("/api/public/")
        or path.startswith("/api/auth/")
    )
    if path.startswith("/api/") and not is_pin_exempt and request.method != "OPTIONS":
        pin_cfg = get_app_pin_config(get_conn)
        if pin_cfg["enabled"]:
            pin_tok = request.cookies.get("hr_pin_session", "") or request.headers.get("X-Pin-Token", "")
            if not verify_app_pin_token(pin_cfg["secret"], pin_tok):
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Vui lòng nhập mã PIN để mở khóa hệ thống", "pin_required": True},
                )
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if request.method == "GET" and (path.startswith("/static/") or path.startswith("/tuyen-dung/")):
        if path.endswith(".html") or path.endswith("/"):
            resp.headers.setdefault("Cache-Control", "no-cache")
        elif "/vendor/" in path or "v=" in (request.url.query or ""):
            resp.headers.setdefault("Cache-Control", "public, max-age=31536000, immutable")
        else:
            resp.headers.setdefault("Cache-Control", "public, max-age=300")
    return resp


app.add_middleware(GZipMiddleware, minimum_size=500, compresslevel=5)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_cors_origins(),
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Manager-Token", "X-Pin-Token"],
)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
if RECRUITMENT_DIR.exists():
    app.mount("/tuyen-dung", StaticFiles(directory=str(RECRUITMENT_DIR), html=True), name="tuyen-dung")


@app.get("/api/health")
def health_check():
    return {"ok": True, "recruitment_mounted": RECRUITMENT_DIR.exists()}


class PinUnlockIn(BaseModel):
    pin: str


class PinSetIn(BaseModel):
    pin: str = ""
    current_pin: str = ""


def _set_pin_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key="hr_pin_session",
        value=token,
        max_age=86400,
        path="/",
        httponly=True,
        samesite="lax",
    )


@app.get("/api/auth/status")
def auth_pin_status(request: Request):
    pin_cfg = get_app_pin_config(get_conn)
    if not pin_cfg["enabled"]:
        return {"pin_enabled": False, "unlocked": True, "source": "none"}
    pin_tok = request.cookies.get("hr_pin_session", "") or request.headers.get("X-Pin-Token", "")
    unlocked = verify_app_pin_token(pin_cfg["secret"], pin_tok)
    return {"pin_enabled": True, "unlocked": unlocked, "source": pin_cfg["source"]}


@app.post("/api/auth/unlock")
def auth_pin_unlock(payload: PinUnlockIn, request: Request, response: Response):
    check_rate_limit(f"app_pin_unlock:{get_client_ip(request)}", max_requests=15, window_seconds=300)
    pin_cfg = get_app_pin_config(get_conn)
    if not pin_cfg["enabled"]:
        return {"ok": True, "pin_enabled": False}
    conn = get_conn()
    try:
        if not verify_app_pin_input(conn, payload.pin):
            log_audit(conn, get_client_ip(request), "pin_unlock_failed", "auth", "", "Sai mã PIN truy cập")
            conn.commit()
            raise HTTPException(status_code=401, detail="Mã PIN không chính xác")
        tok = sign_app_pin_token(pin_cfg["secret"])
        _set_pin_cookie(response, tok)
        log_audit(conn, "admin", "pin_unlock", "auth", "", "Mở khóa hệ thống bằng mã PIN")
        conn.commit()
        return {"ok": True, "token": tok}
    finally:
        conn.close()


@app.post("/api/auth/lock")
def auth_pin_lock(response: Response):
    response.delete_cookie(key="hr_pin_session", path="/")
    return {"ok": True}


@app.post("/api/auth/set-pin")
def auth_pin_set(payload: PinSetIn, request: Request, response: Response):
    pin_cfg = get_app_pin_config(get_conn)
    if pin_cfg["source"] == "env":
        raise HTTPException(
            status_code=400,
            detail="Mã PIN đang được cố định qua biến môi trường HR_ACCESS_PIN trên Render — hãy đổi trực tiếp trên Render Environment.",
        )
    conn = get_conn()
    try:
        if pin_cfg["enabled"]:
            pin_tok = request.cookies.get("hr_pin_session", "") or request.headers.get("X-Pin-Token", "")
            tok_ok = verify_app_pin_token(pin_cfg["secret"], pin_tok)
            cur_ok = bool(payload.current_pin.strip()) and verify_app_pin_input(conn, payload.current_pin)
            if not (tok_ok or cur_ok):
                raise HTTPException(status_code=401, detail="Vui lòng mở khóa hoặc nhập mã PIN hiện tại trước khi thay đổi")

        new_pin = (payload.pin or "").strip()
        if not new_pin:
            conn.execute("DELETE FROM sync_meta WHERE key='admin_pin_hash'")
            invalidate_app_pin_cache()
            response.delete_cookie(key="hr_pin_session", path="/")
            log_audit(conn, "admin", "pin_disabled", "auth", "", "Đã tắt khóa mã PIN")
            conn.commit()
            return {"ok": True, "pin_enabled": False}

        if len(new_pin) < 4:
            raise HTTPException(status_code=400, detail="Mã PIN phải có ít nhất 4 ký tự")
        hashed = hash_pin_pbkdf2(new_pin)
        conn.execute(
            "INSERT INTO sync_meta (key, value) VALUES ('admin_pin_hash', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (hashed,),
        )
        invalidate_app_pin_cache()
        tok = sign_app_pin_token(pin_cfg["secret"])
        _set_pin_cookie(response, tok)
        log_audit(conn, "admin", "pin_updated", "auth", "", "Đã cập nhật mã PIN bảo vệ hệ thống")
        conn.commit()
        return {"ok": True, "pin_enabled": True, "token": tok}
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
    request_id: int
    verify: str


class ManagerLoginIn(BaseModel):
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
) -> None:
    ok, detail = send_email_message(settings, to_email, subject, html_body, text_body)
    conn = get_conn()
    try:
        log_audit(
            conn,
            "mailer",
            "email_sent" if ok else "email_failed",
            entity_type,
            entity_id,
            f"to={to_email}; {detail}",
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
) -> bool:
    st_clean = str(new_status or "").strip()
    if st_clean not in CANDIDATE_NOTIFY_STATUSES or st_clean == str(old_status or "").strip():
        return False
    cand_email = str(cand_data.get("email") or "").strip()
    if not cand_email or "@" not in cand_email:
        return False
    cfg = get_email_settings(conn, include_secrets=True)
    if not cfg.get("enabled"):
        return False
    subj, html_body, text_body = build_candidate_status_email(cand_data, st_clean, join_date=join_date, extra=extra)
    cand_ref = cand_data.get("id") or cand_data.get("candidate_id") or cand_data.get("full_name") or ""
    background_tasks.add_task(
        _send_email_and_audit, cfg, cand_email, subj, html_body, text_body, cand_ref, "candidate"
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
        emp = None
        if code_q:
            emp = conn.execute("SELECT * FROM employees WHERE LOWER(code)=LOWER(?)", (code_q,)).fetchone()
        if not emp and phone_q:
            for r in conn.execute("SELECT * FROM employees WHERE phone != ''").fetchall():
                if re.sub(r"\D+", "", str(r["phone"] or "")) == phone_q:
                    r_name = re.sub(r"\s+", " ", str(r["full_name"] or "")).strip()
                    if not name_q or name_q.lower() == r_name.lower():
                        emp = r
                        break
        if not emp and name_q and not phone_q:
            matches = conn.execute("SELECT * FROM employees WHERE LOWER(TRIM(full_name))=LOWER(?)", (name_q,)).fetchall()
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
        rcode = generate_unique_code(conn, "hr_requests", "request_code", f"DN-{date.today().year}-", width=3)
        mgr_emp = resolve_manager_employee(conn, emp, payload.manager_name)
        mgr_label = (mgr_emp["full_name"] if mgr_emp else "") or resolve_manager_label(conn, emp, payload.manager_name)
        duration_text = (payload.duration_text or f"{payload.days_or_hours:g} ngày").strip()
        cur = conn.execute(
            """
            INSERT INTO hr_requests (
                request_code, employee_id, request_type, sub_type, start_date, end_date,
                duration_text, days_or_hours, reason, status, approver,
                manager_approver, manager_reviewed_at, manager_note, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Chờ quản lý duyệt', 'Phòng HCNS', ?, '', '', ?)
            """,
            (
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
        log_audit(conn, emp["full_name"], "public_submit", "hr_request", req_id, f"{rcode} ({payload.request_type})")

        email_status: Dict[str, Any] = {"queued": False, "to": "", "reason": ""}
        email_cfg = get_email_settings(conn, include_secrets=True)
        mgr_email = str((mgr_emp or {}).get("email") or "").strip()
        if not email_cfg.get("enabled"):
            email_status["reason"] = "Chưa bật cấu hình gửi email"
        elif not mgr_emp:
            email_status["reason"] = "Chưa xác định được quản lý trực tiếp"
        elif not mgr_email or "@" not in mgr_email:
            email_status["reason"] = f"Quản lý {mgr_label} chưa có email trong hồ sơ"
        else:
            ml_token = sign_manager_magic_token(conn, mgr_emp["id"])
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
            subj, html_body, text_body = build_manager_approval_email(req_dict, dict(emp), mgr_emp, magic_link)
            background_tasks.add_task(_send_email_and_audit, email_cfg, mgr_email, subj, html_body, text_body, req_id)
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
    stored_pin_hash = str(mgr_dict.get("manager_pin_hash") or "")
    all_emps = rows_to_dicts(
        conn.execute(
            "SELECT id, code, full_name, department, position, manager_name, status FROM employees WHERE status != 'Đã nghỉ việc' ORDER BY id ASC"
        ).fetchall()
    )
    team_members = [
        {k: e[k] for k in ("id", "code", "full_name", "department", "position")}
        for e in all_emps
        if is_subordinate_for_manager(mgr_dict, e)
    ]
    token = sign_manager_token(conn, mgr_dict["id"])
    return {
        "ok": True,
        "token": token,
        "has_pin": bool(stored_pin_hash),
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
        candidates = conn.execute(
            "SELECT * FROM employees WHERE LOWER(code)=LOWER(?) OR LOWER(TRIM(full_name))=LOWER(?)",
            (ident, ident),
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
        log_audit(conn, mgr_dict["full_name"], "magic_login", "employee", mgr_dict["id"], "Đăng nhập từ link email")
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
        pin_hash = hash_pin_pbkdf2(pin) if pin else ""
        conn.execute("UPDATE employees SET manager_pin_hash=? WHERE id=?", (pin_hash, mgr["id"]))
        log_audit(conn, mgr["full_name"], "set_manager_pin", "employee", mgr["id"], "Bật/đổi PIN" if pin else "Tắt PIN")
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

        rows = rows_to_dicts(
            conn.execute(
                """
                SELECT r.*, e.code as emp_code, e.full_name, e.department, e.position, e.manager_name
                FROM hr_requests r
                JOIN employees e ON r.employee_id = e.id
                ORDER BY r.id DESC
                """
            ).fetchall()
        )
        filtered = []
        for r in rows:
            emp_stub = {"id": r["employee_id"], "department": r["department"], "manager_name": r.get("manager_name", "")}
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

        row = conn.execute(
            """
            SELECT r.*, e.department, e.manager_name, e.full_name as emp_full_name, e.email as emp_email
            FROM hr_requests r JOIN employees e ON r.employee_id = e.id
            WHERE r.id = ?
            """,
            (req_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy đơn từ")
        row_d = dict(row)
        emp_stub = {"id": row_d["employee_id"], "department": row_d["department"], "manager_name": row_d.get("manager_name", "")}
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
            WHERE id=?
            """,
            (new_status, mgr["full_name"], today_str, note_clean, req_id),
        )
        log_audit(conn, mgr["full_name"], f"manager_{payload.action}", "hr_request", req_id, new_status)

        email_cfg = get_email_settings(conn, include_secrets=True)
        emp_email = str(row_d.get("emp_email") or "").strip()
        if email_cfg.get("enabled") and emp_email and "@" in emp_email:
            base_url = _resolve_public_base_url(request, email_cfg.get("public_base_url", ""))
            subj, html_body, text_body = build_employee_status_email(
                row_d,
                {"full_name": row_d.get("emp_full_name", "")},
                new_status,
                f"Quản lý ({mgr['full_name']})",
                note_clean,
                f"{base_url}/nop-don/",
            )
            background_tasks.add_task(_send_email_and_audit, email_cfg, emp_email, subj, html_body, text_body, req_id)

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

        emp = conn.execute("SELECT * FROM employees WHERE id=?", (payload.employee_id,)).fetchone()
        if not emp:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        emp_d = dict(emp)
        if not is_subordinate_for_manager(mgr, emp_d):
            raise HTTPException(status_code=403, detail="Bạn không quản lý nhân sự này")

        now_str = date.today().isoformat()
        end_date = (payload.end_date or "").strip() or payload.start_date.strip()
        if end_date < payload.start_date.strip():
            raise HTTPException(status_code=400, detail="Ngày kết thúc không được nhỏ hơn ngày bắt đầu")
        rcode = generate_unique_code(conn, "hr_requests", "request_code", f"DN-{date.today().year}-", width=3)
        cur = conn.execute(
            """
            INSERT INTO hr_requests (
                request_code, employee_id, request_type, sub_type, start_date, end_date,
                duration_text, days_or_hours, reason, status, approver,
                manager_approver, manager_reviewed_at, manager_note, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Chờ duyệt', 'Phòng HCNS', ?, ?, 'Quản lý trực tiếp lập & gửi lên', ?)
            """,
            (
                rcode, emp_d["id"], payload.request_type.strip(), (payload.sub_type or "").strip(),
                payload.start_date.strip(), end_date,
                (payload.duration_text or f"{payload.days_or_hours:g} ngày").strip(),
                float(payload.days_or_hours or 1), payload.reason.strip(),
                mgr["full_name"], now_str, now_str,
            ),
        )
        log_audit(conn, mgr["full_name"], "manager_submit", "hr_request", cur.lastrowid, f"{rcode} cho {emp_d['full_name']}")
        conn.commit()
        return {"ok": True, "request_id": cur.lastrowid, "request_code": rcode, "status": "Chờ duyệt"}
    finally:
        conn.close()


# ---------- Dashboard & Bootstrap ----------

def _build_dashboard_data(conn, month: Optional[str] = None, include_employees: bool = False) -> Dict[str, Any]:
    active_month = _default_month(month)
    queries = [
        ("SELECT DISTINCT month FROM kpi_evaluations ORDER BY month", ()),
        ("SELECT COUNT(*) FROM employees WHERE status IN ('Đang làm việc', 'Thử việc')", ()),
        ("SELECT COUNT(*) FROM employees WHERE status = 'Đã nghỉ việc'", ()),
        (
            """
            SELECT c.*, e.full_name, e.code, e.department
            FROM contracts c JOIN employees e ON c.employee_id = e.id
            ORDER BY c.end_date ASC
            """,
            (),
        ),
        (
            """
            SELECT r.*, e.full_name, e.code, e.department
            FROM hr_requests r JOIN employees e ON r.employee_id = e.id
            WHERE r.status = 'Chờ duyệt'
            ORDER BY r.created_at DESC
            """,
            (),
        ),
        (
            """
            SELECT department, COUNT(*) as count
            FROM employees
            WHERE status IN ('Đang làm việc', 'Thử việc')
            GROUP BY department
            ORDER BY count DESC
            """,
            (),
        ),
        ("SELECT * FROM kpi_evaluations WHERE month=? ORDER BY total_score DESC", (active_month,)),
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
            GROUP BY month
            ORDER BY month
            """,
            (),
        ),
        ("SELECT COALESCE(SUM(net_salary), 0) FROM payroll WHERE month=?", (active_month,)),
        (
            "SELECT COUNT(*) FROM candidates WHERE status IN ('Mới nộp', 'Hẹn phỏng vấn', 'Đang đánh giá', 'Cân nhắc thêm', 'Đạt phỏng vấn', 'Trúng tuyển')",
            (),
        ),
        (
            "SELECT COUNT(*) FROM candidates WHERE status IN ('Trúng tuyển', 'Đạt phỏng vấn') AND converted_employee_id IS NULL",
            (),
        ),
        (
            """
            SELECT department,
                   COUNT(*) as total_staff,
                   ROUND(AVG(CASE WHEN unranked=0 THEN total_score END), 1) as avg_score
            FROM kpi_evaluations
            WHERE month=?
            GROUP BY department
            ORDER BY avg_score DESC
            """,
            (active_month,),
        ),
    ]
    if include_employees:
        queries.append(("SELECT * FROM employees ORDER BY id ASC", ()))

    batch_cursors = exec_batch(conn, queries)

    months = [r[0] for r in batch_cursors[0].fetchall()]
    if not month and months and months[-1] != active_month:
        active_month = months[-1]
        c_kpi, c_pay, c_br = exec_batch(
            conn,
            [
                ("SELECT * FROM kpi_evaluations WHERE month=? ORDER BY total_score DESC", (active_month,)),
                ("SELECT COALESCE(SUM(net_salary), 0) FROM payroll WHERE month=?", (active_month,)),
                (
                    """
                    SELECT department,
                           COUNT(*) as total_staff,
                           ROUND(AVG(CASE WHEN unranked=0 THEN total_score END), 1) as avg_score
                    FROM kpi_evaluations
                    WHERE month=?
                    GROUP BY department
                    ORDER BY avg_score DESC
                    """,
                    (active_month,),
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

    # Compute contract status purely in memory on GET (no write-on-GET)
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
        # Strip manager_pin_hash from employee payload
        sanitized_emps = []
        for e in (employees_list or []):
            e.pop("manager_pin_hash", None)
            sanitized_emps.append(e)
        return {"dashboard": dash, "employees": sanitized_emps, "months": months}
    return dash


@app.get("/api/bootstrap")
def get_bootstrap(month: Optional[str] = None):
    conn = get_conn()
    try:
        out = _build_dashboard_data(conn, month=month, include_employees=True)
        pin_cfg = get_app_pin_config(get_conn)
        out["auth"] = {
            "pin_enabled": pin_cfg["enabled"],
            "unlocked": True,
            "source": pin_cfg["source"],
        }
        return out
    finally:
        conn.close()


@app.get("/api/dashboard")
def get_dashboard(month: Optional[str] = None):
    conn = get_conn()
    try:
        return _build_dashboard_data(conn, month=month, include_employees=False)
    finally:
        conn.close()


# ---------- Employees ----------

@app.get("/api/employees")
def list_employees(search: str = "", department: str = "", status: str = ""):
    conn = get_conn()
    try:
        sql = "SELECT * FROM employees WHERE 1=1"
        params: List[Any] = []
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
def get_employee_detail(emp_id: int):
    conn = get_conn()
    try:
        c_emp, c_con, c_bhxh, c_kpi, c_req, c_rew, c_resig = exec_batch(
            conn,
            [
                ("SELECT * FROM employees WHERE id=?", (emp_id,)),
                ("SELECT * FROM contracts WHERE employee_id=? ORDER BY start_date DESC", (emp_id,)),
                ("SELECT * FROM social_insurance WHERE employee_id=?", (emp_id,)),
                ("SELECT * FROM kpi_evaluations WHERE employee_id=? ORDER BY month ASC", (emp_id,)),
                ("SELECT * FROM hr_requests WHERE employee_id=? ORDER BY created_at DESC", (emp_id,)),
                ("SELECT * FROM rewards_discipline WHERE employee_id=? ORDER BY decision_date DESC", (emp_id,)),
                (
                    "SELECT id, employee_id, doc_no, sign_date, effective_date, reason, filename, mime_type, file_size, uploaded_at, sent_to_email, sent_at "
                    "FROM resignation_documents WHERE employee_id=? ORDER BY id DESC",
                    (emp_id,),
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

        return {
            "employee": emp_dict,
            "contracts": contracts_out,
            "bhxh": rows_to_dicts(c_bhxh.fetchall()),
            "kpis": rows_to_dicts(c_kpi.fetchall()),
            "requests": rows_to_dicts(c_req.fetchall()),
            "rewards": rows_to_dicts(c_rew.fetchall()),
            "resignation_documents": rows_to_dicts(c_resig.fetchall()),
        }
    finally:
        conn.close()


@app.post("/api/employees")
def create_employee(payload: EmployeeIn):
    conn = get_conn()
    try:
        clean = normalize_employee_fields(payload.model_dump())
        code = (clean.get("code") or payload.code or "").strip()
        if not code:
            code = generate_unique_code(conn, "employees", "code", "ADN-", width=3)
        pin_hash = hash_pin_pbkdf2(payload.manager_pin.strip()) if (payload.manager_pin or "").strip() else ""
        cur = conn.execute(
            """
            INSERT INTO employees (
                code, full_name, gender, dob, cccd, cccd_date, cccd_place,
                phone, email, contact_other, address, department, position, manager_name, manager_pin_hash, join_date, status,
                base_salary, allowance, bank_account, bank_name, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                code, clean["full_name"], clean["gender"], clean["dob"], clean["cccd"],
                clean["cccd_date"], clean["cccd_place"], clean["phone"], clean["email"],
                clean["contact_other"], clean["address"], clean["department"], clean["position"],
                clean["manager_name"], pin_hash,
                clean["join_date"] or date.today().isoformat(), payload.status,
                payload.base_salary, payload.allowance, payload.bank_account,
                payload.bank_name, clean["notes"],
            ),
        )
        log_audit(conn, "admin", "create", "employee", cur.lastrowid, f"{code} - {clean['full_name']}")
        conn.commit()
        emp_dict = dict(conn.execute("SELECT * FROM employees WHERE id=?", (cur.lastrowid,)).fetchone())
        emp_dict["has_manager_pin"] = bool(emp_dict.pop("manager_pin_hash", ""))
        return emp_dict
    finally:
        conn.close()


@app.post("/api/employees/import")
def import_employees_bulk(payload: EmployeeImportIn):
    conn = get_conn()
    try:
        created = 0
        updated = 0
        skipped = 0

        existing_rows = conn.execute("SELECT * FROM employees").fetchall()
        used_codes = {str(r["code"]).strip().upper() for r in existing_rows if r["code"]}
        max_num = 0
        for r in existing_rows:
            m = re.match(r"^ADN-(\d+)$", str(r["code"] or "").strip(), re.IGNORECASE)
            if m:
                max_num = max(max_num, int(m.group(1)))
            max_num = max(max_num, int(r["id"]))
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
                cand = f"ADN-{next_num:03d}"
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
                    WHERE id=?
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
                    ),
                ))
                updated += 1
            else:
                final_code = code if (code and code.upper() not in used_codes) else _next_emp_code()
                used_codes.add(final_code.upper())
                stmts.append((
                    """
                    INSERT INTO employees (
                        code, full_name, gender, dob, cccd, cccd_date, cccd_place,
                        phone, email, contact_other, address, department, position, manager_name, join_date, status,
                        base_salary, allowance, bank_account, bank_name, notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        final_code, full_name, gender, dob, cccd, cccd_date, cccd_place or "Cục CSQLHC về TTXH",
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
        log_audit(conn, "admin", "bulk_import", "employee", "", f"created={created}, updated={updated}, skipped={skipped}")
        conn.commit()
        return {"ok": True, "created": created, "updated": updated, "skipped": skipped, "total": created + updated}
    finally:
        conn.close()


@app.put("/api/employees/{emp_id}")
def update_employee(emp_id: int, payload: EmployeeIn):
    conn = get_conn()
    try:
        exists = conn.execute("SELECT id FROM employees WHERE id=?", (emp_id,)).fetchone()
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
                WHERE id=?
                """,
                (
                    clean["full_name"], clean["gender"], clean["dob"], clean["cccd"],
                    clean["cccd_date"], clean["cccd_place"], clean["phone"], clean["email"],
                    clean["contact_other"], clean["address"], clean["department"], clean["position"],
                    clean["manager_name"], pin_hash, clean["join_date"],
                    payload.status, payload.base_salary, payload.allowance, payload.bank_account,
                    payload.bank_name, clean["notes"], emp_id,
                ),
            )
        else:
            conn.execute(
                """
                UPDATE employees SET
                    full_name=?, gender=?, dob=?, cccd=?, cccd_date=?, cccd_place=?,
                    phone=?, email=?, contact_other=?, address=?, department=?, position=?, manager_name=?, join_date=?,
                    status=?, base_salary=?, allowance=?, bank_account=?, bank_name=?, notes=?
                WHERE id=?
                """,
                (
                    clean["full_name"], clean["gender"], clean["dob"], clean["cccd"],
                    clean["cccd_date"], clean["cccd_place"], clean["phone"], clean["email"],
                    clean["contact_other"], clean["address"], clean["department"], clean["position"],
                    clean["manager_name"], clean["join_date"],
                    payload.status, payload.base_salary, payload.allowance, payload.bank_account,
                    payload.bank_name, clean["notes"], emp_id,
                ),
            )
        log_audit(conn, "admin", "update", "employee", emp_id, clean["full_name"])
        conn.commit()
        emp_dict = dict(conn.execute("SELECT * FROM employees WHERE id=?", (emp_id,)).fetchone())
        emp_dict["has_manager_pin"] = bool(emp_dict.pop("manager_pin_hash", ""))
        return emp_dict
    finally:
        conn.close()


@app.post("/api/employees/normalize")
def normalize_existing_employees():
    conn = get_conn()
    try:
        rows = conn.execute("SELECT * FROM employees").fetchall()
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
                    WHERE id=?
                    """,
                    tuple(norm.get(f) or "" for f in fields) + (rd["id"],),
                ))
        if stmts:
            exec_batch(conn, stmts)
        conn.commit()
        return {"ok": True, "updated": len(stmts), "total": len(rows)}
    finally:
        conn.close()


@app.delete("/api/employees")
def clear_all_employees():
    conn = get_conn()
    try:
        cnt = conn.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
        exec_batch(
            conn,
            [
                ("UPDATE candidates SET converted_employee_id = NULL WHERE converted_employee_id IS NOT NULL", ()),
                ("DELETE FROM employees", ()),
            ],
        )
        log_audit(conn, "admin", "clear_all", "employee", "", f"deleted={cnt}")
        conn.commit()
        return {"ok": True, "deleted": cnt}
    finally:
        conn.close()


@app.delete("/api/system/reset-data")
def reset_all_system_data():
    conn = get_conn()
    try:
        exec_batch(
            conn,
            [
                ("DELETE FROM payroll", ()),
                ("DELETE FROM rewards_discipline", ()),
                ("DELETE FROM kpi_evaluations", ()),
                ("DELETE FROM hr_requests", ()),
                ("DELETE FROM attendance", ()),
                ("DELETE FROM social_insurance", ()),
                ("DELETE FROM contracts", ()),
                ("DELETE FROM candidates", ()),
                ("DELETE FROM resignation_documents", ()),
                ("DELETE FROM employees", ()),
                ("DELETE FROM recruitment_candidates", ()),
                ("DELETE FROM recruitment_bank", ()),
                ("DELETE FROM recruitment_deleted", ()),
                ("DELETE FROM recruitment_snapshots", ()),
                ("DELETE FROM recruitment_settings", ()),
                ("DELETE FROM sync_meta WHERE key NOT IN ('public_token_secret', 'admin_pin_hash')", ()),
            ],
        )
        invalidate_app_pin_cache()
        log_audit(conn, "admin", "system_reset", "system", "", "Xóa sạch toàn bộ dữ liệu hệ thống")
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.delete("/api/employees/{emp_id}")
def delete_employee(emp_id: int):
    conn = get_conn()
    try:
        emp = conn.execute("SELECT code, full_name FROM employees WHERE id=?", (emp_id,)).fetchone()
        conn.execute("DELETE FROM employees WHERE id=?", (emp_id,))
        if emp:
            log_audit(conn, "admin", "delete", "employee", emp_id, f"{emp['code']} - {emp['full_name']}")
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
    file: UploadFile = File(...),
    doc_no: str = Form(""),
    sign_date: str = Form(""),
    effective_date: str = Form(""),
    reason: str = Form(""),
):
    safe_name, mime, fsize, b64 = await _read_resignation_scan_upload(file)
    conn = get_conn()
    try:
        emp = conn.execute("SELECT id, full_name FROM employees WHERE id=?", (emp_id,)).fetchone()
        if not emp:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        cur = conn.execute(
            """
            INSERT INTO resignation_documents (
                employee_id, doc_no, sign_date, effective_date, reason,
                filename, mime_type, file_size, file_base64, uploaded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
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
        log_audit(conn, "admin", "upload_scan", "resignation_document", cur.lastrowid, f"emp={emp_id}; file={safe_name}")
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
def get_resignation_document_file(emp_id: int, doc_id: int, download: int = 0):
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT filename, mime_type, file_base64 FROM resignation_documents WHERE id=? AND employee_id=?",
            (doc_id, emp_id),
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
def delete_resignation_document(emp_id: int, doc_id: int):
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT filename FROM resignation_documents WHERE id=? AND employee_id=?",
            (doc_id, emp_id),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy bản scan")
        conn.execute("DELETE FROM resignation_documents WHERE id=? AND employee_id=?", (doc_id, emp_id))
        log_audit(conn, "admin", "delete", "resignation_document", doc_id, f"emp={emp_id}; file={row['filename']}")
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.post("/api/employees/{emp_id}/send-resignation-decision")
async def send_resignation_decision_email(emp_id: int, request: Request):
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
        emp = conn.execute("SELECT * FROM employees WHERE id=?", (emp_id,)).fetchone()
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
                        employee_id, doc_no, sign_date, effective_date, reason,
                        filename, mime_type, file_size, file_base64, uploaded_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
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
                "SELECT id, filename, mime_type, file_base64 FROM resignation_documents WHERE id=? AND employee_id=?",
                (saved_doc_id, emp_id),
            ).fetchone()
            if not saved_row:
                raise HTTPException(status_code=404, detail="Không tìm thấy file scan đã lưu được chọn")
            attachments.append({
                "filename": saved_row["filename"],
                "mime_type": saved_row["mime_type"],
                "content_base64": saved_row["file_base64"],
            })
            active_doc_id = saved_row["id"]

        cfg = get_email_settings(conn, include_secrets=True)
        subj, html_body, text_body = build_resignation_decision_email(
            emp_d,
            doc_clean,
            sign_iso,
            eff_iso,
            reason_clean,
            has_attachment=bool(attachments),
            attachment_name=attachments[0]["filename"] if attachments else "",
        )
        ok, detail = send_email_message(cfg, to_email, subj, html_body, text_body, attachments=attachments or None)
        if ok and active_doc_id:
            conn.execute(
                "UPDATE resignation_documents SET sent_to_email=?, sent_at=? WHERE id=?",
                (to_email, now_str, active_doc_id),
            )
        log_audit(
            conn,
            "admin",
            "email_sent" if ok else "email_failed",
            "employee",
            emp_id,
            f"qdtv={doc_clean}; to={to_email}; att={attachments[0]['filename'] if attachments else 'none'}; {detail}",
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
def list_contracts(status: str = "", department: str = ""):
    conn = get_conn()
    try:
        rows = conn.execute(
            """
            SELECT c.*, e.full_name, e.code as emp_code, e.department, e.position,
                   e.dob, e.address, e.cccd, e.cccd_date, e.cccd_place, e.gender
            FROM contracts c JOIN employees e ON c.employee_id = e.id
            ORDER BY c.id DESC
            """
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
def create_contract(payload: ContractIn):
    conn = get_conn()
    try:
        cno = (payload.contract_no or "").strip()
        if not cno:
            cno = generate_unique_code(conn, "contracts", "contract_no", f"HĐLĐ-{date.today().year}/", width=3)
        st = compute_contract_status(payload.end_date, payload.status)
        cur = conn.execute(
            """
            INSERT INTO contracts (contract_no, employee_id, contract_type, signed_date, start_date, end_date, salary, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (cno, payload.employee_id, payload.contract_type, payload.signed_date, payload.start_date, payload.end_date, payload.salary, st, payload.notes),
        )
        log_audit(conn, "admin", "create", "contract", cur.lastrowid, f"{cno} (NV #{payload.employee_id})")
        conn.commit()
        return {"id": cur.lastrowid, "contract_no": cno, "status": st}
    finally:
        conn.close()


@app.post("/api/contracts/{contract_id}/renew")
def renew_contract(contract_id: int, payload: ContractRenewIn):
    conn = get_conn()
    try:
        old = conn.execute("SELECT * FROM contracts WHERE id=?", (contract_id,)).fetchone()
        if not old:
            raise HTTPException(status_code=404, detail="Không tìm thấy hợp đồng")
        cno = generate_unique_code(conn, "contracts", "contract_no", f"HĐLĐ-{date.today().year}/", width=3)
        st = compute_contract_status(payload.end_date, "Đang hiệu lực")
        exec_batch(
            conn,
            [
                ("UPDATE contracts SET status='Đã thanh lý' WHERE id=?", (contract_id,)),
                (
                    """
                    INSERT INTO contracts (contract_no, employee_id, contract_type, signed_date, start_date, end_date, salary, status, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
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
                ("UPDATE employees SET base_salary=? WHERE id=?", (payload.salary, old["employee_id"])),
            ],
        )
        log_audit(conn, "admin", "renew", "contract", contract_id, f"{old['contract_no']} -> {cno}")
        conn.commit()
        new_row = conn.execute("SELECT id FROM contracts WHERE contract_no=?", (cno,)).fetchone()
        return {"id": new_row["id"] if new_row else None, "contract_no": cno, "status": st}
    finally:
        conn.close()


@app.delete("/api/contracts/{contract_id}")
def delete_contract(contract_id: int):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM contracts WHERE id=?", (contract_id,))
        log_audit(conn, "admin", "delete", "contract", contract_id)
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- BHXH ----------

@app.get("/api/bhxh")
def list_bhxh(status: str = "", department: str = ""):
    conn = get_conn()
    try:
        sql = """
            SELECT s.*, e.full_name, e.code as emp_code, e.department, e.position, e.status as emp_status
            FROM social_insurance s JOIN employees e ON s.employee_id = e.id
            WHERE 1=1
        """
        params: List[Any] = []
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
def create_bhxh(payload: BhxhIn):
    conn = get_conn()
    try:
        cur = conn.execute(
            """
            INSERT INTO social_insurance (employee_id, bhxh_code, join_month, salary_base, company_rate, employee_rate, status, change_type, change_month, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.employee_id, payload.bhxh_code, payload.join_month, payload.salary_base,
                payload.company_rate, payload.employee_rate, payload.status, payload.change_type,
                payload.change_month or payload.join_month, payload.notes,
            ),
        )
        conn.commit()
        return {"id": cur.lastrowid}
    finally:
        conn.close()


@app.put("/api/bhxh/{bhxh_id}")
def update_bhxh(bhxh_id: int, payload: BhxhIn):
    conn = get_conn()
    try:
        conn.execute(
            """
            UPDATE social_insurance SET
                bhxh_code=?, join_month=?, salary_base=?, company_rate=?, employee_rate=?,
                status=?, change_type=?, change_month=?, notes=?
            WHERE id=?
            """,
            (
                payload.bhxh_code, payload.join_month, payload.salary_base, payload.company_rate,
                payload.employee_rate, payload.status, payload.change_type, payload.change_month,
                payload.notes, bhxh_id,
            ),
        )
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.delete("/api/bhxh/{bhxh_id}")
def delete_bhxh(bhxh_id: int):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM social_insurance WHERE id=?", (bhxh_id,))
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- Recruitment & Bridge with he-thong-tuyen-dung ----------

@app.get("/api/recruitment/sync-info")
def get_recruitment_sync_info():
    conn = get_conn()
    try:
        cfg = read_recruitment_firebase_config(RECRUITMENT_DIR)
        row = conn.execute("SELECT value FROM sync_meta WHERE key='recruitment_last_sync'").fetchone()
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
def bridge_sync_candidates(payload: BridgeSyncIn, background_tasks: BackgroundTasks):
    conn = get_conn()
    try:
        email_events: List[Dict[str, Any]] = []
        res = upsert_external_candidates(conn, payload.candidates, source_system=payload.source, email_events_out=email_events)
        for ev in email_events:
            _queue_candidate_status_email(conn, background_tasks, ev, ev["status"])
        return res
    finally:
        conn.close()


@app.post("/api/recruitment/sync-workspace")
def sync_candidates_from_python_workspace():
    conn = get_conn()
    try:
        ws = td_read_workspace(conn)
        items = ws.get("data") or []
        res = upsert_external_candidates(conn, items, source_system="he-thong-tuyen-dung")
        res["total_in_workspace"] = len(items)
        return res
    finally:
        conn.close()


@app.post("/api/recruitment/sync-firebase")
def sync_candidates_from_firebase():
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
        res = upsert_external_candidates(conn, items, source_system="he-thong-tuyen-dung")
        res["total_in_cloud"] = len(items)
        return res
    finally:
        conn.close()


@app.post("/api/recruitment/import-json")
async def import_recruitment_json(file: UploadFile = File(...)):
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
        return upsert_external_candidates(conn, items, source_system="he-thong-tuyen-dung")
    finally:
        conn.close()


# ---------- Python-backed Recruitment Workspace (/api/tuyen-dung/*) ----------

@app.get("/api/tuyen-dung/workspace")
def get_tuyen_dung_workspace():
    conn = get_conn()
    try:
        now_ms = td_now_ms()
        ws = td_read_workspace(conn, now_ms=now_ms)
        conn.commit()
        return {"ok": True, "timestamp": now_ms, **ws}
    finally:
        conn.close()


@app.post("/api/tuyen-dung/sync")
def sync_tuyen_dung_workspace(payload: RecruitmentWorkspaceSyncIn, background_tasks: BackgroundTasks):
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
                conn.execute("DELETE FROM candidates WHERE source_system='he-thong-tuyen-dung' AND converted_employee_id IS NULL")
            else:
                server_ws = td_read_workspace(conn, now_ms=now_ms)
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

            td_save_workspace(conn, merged_state, now_ms)

            del_stmts = [
                ("DELETE FROM candidates WHERE external_id=? AND converted_employee_id IS NULL", (del_id,))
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
                )

            email_events: List[Dict[str, Any]] = []
            bridge_stats = upsert_external_candidates(
                conn, merged_state["data"], source_system="he-thong-tuyen-dung", email_events_out=email_events
            )
            for ev in email_events:
                _queue_candidate_status_email(conn, background_tasks, ev, ev["status"])
            if pin_hash is None:
                pin_row = conn.execute("SELECT value FROM recruitment_settings WHERE key='pin_hash'").fetchone()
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
def list_tuyen_dung_snapshots():
    conn = get_conn()
    try:
        cutoff = td_now_ms() - 7 * 24 * 60 * 60 * 1000
        _, c_rows = exec_batch(
            conn,
            [
                ("DELETE FROM recruitment_snapshots WHERE ts < ?", (cutoff,)),
                ("SELECT payload_json FROM recruitment_snapshots ORDER BY ts DESC", ()),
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
def create_tuyen_dung_snapshot(payload: RecruitmentSnapshotIn):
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
        )
        conn.commit()
        return {"ok": True, "item": snap}
    finally:
        conn.close()


@app.post("/api/tuyen-dung/pin")
def update_tuyen_dung_pin(payload: RecruitmentPinIn):
    conn = get_conn()
    try:
        pin_hash = str(payload.pinHash or "").strip()
        if pin_hash:
            conn.execute(
                "INSERT INTO recruitment_settings (key, value) VALUES ('pin_hash', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (pin_hash,),
            )
        else:
            conn.execute("DELETE FROM recruitment_settings WHERE key='pin_hash'")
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
def list_candidates(status: str = ""):
    conn = get_conn()
    try:
        sql = "SELECT * FROM candidates"
        params: List[Any] = []
        if status:
            sql += " WHERE status = ?"
            params.append(status)
        sql += " ORDER BY CASE WHEN status IN ('Trúng tuyển', 'Đạt phỏng vấn') AND converted_employee_id IS NULL THEN 0 ELSE 1 END, id DESC"
        return rows_to_dicts(conn.execute(sql, params).fetchall())
    finally:
        conn.close()


@app.post("/api/candidates")
def create_candidate(payload: CandidateIn, background_tasks: BackgroundTasks):
    conn = get_conn()
    try:
        cur = conn.execute(
            """
            INSERT INTO candidates (full_name, dob, address, phone, email, education, experience, position, department, source, interview_date, interviewer, status, rating, expected_salary, notes, source_system, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'manual', ?)
            """,
            (
                payload.full_name, payload.dob, payload.address, payload.phone, payload.email,
                payload.education, payload.experience,
                payload.position, payload.department, payload.source, payload.interview_date,
                payload.interviewer, payload.status, payload.rating, payload.expected_salary,
                payload.notes, datetime.now().strftime("%Y-%m-%d %H:%M"),
            ),
        )
        new_id = cur.lastrowid
        emailed = _queue_candidate_status_email(
            conn,
            background_tasks,
            {"id": new_id, "full_name": payload.full_name, "email": payload.email, "position": payload.position, "department": payload.department},
            payload.status,
        )
        conn.commit()
        return {"id": new_id, "email_queued": emailed}
    finally:
        conn.close()


@app.put("/api/candidates/{cand_id}")
def update_candidate(cand_id: int, payload: CandidateIn, background_tasks: BackgroundTasks):
    conn = get_conn()
    try:
        prev = conn.execute("SELECT status FROM candidates WHERE id=?", (cand_id,)).fetchone()
        old_status = str(prev["status"] or "") if prev else ""
        conn.execute(
            """
            UPDATE candidates SET
                full_name=?, dob=?, address=?, phone=?, email=?, education=?, experience=?, position=?, department=?, source=?,
                interview_date=?, interviewer=?, status=?, rating=?, expected_salary=?, notes=?, updated_at=?
            WHERE id=?
            """,
            (
                payload.full_name, payload.dob, payload.address, payload.phone, payload.email,
                payload.education, payload.experience,
                payload.position, payload.department, payload.source, payload.interview_date,
                payload.interviewer, payload.status, payload.rating, payload.expected_salary,
                payload.notes, datetime.now().strftime("%Y-%m-%d %H:%M"), cand_id,
            ),
        )
        emailed = _queue_candidate_status_email(
            conn,
            background_tasks,
            {"id": cand_id, "full_name": payload.full_name, "email": payload.email, "position": payload.position, "department": payload.department},
            payload.status,
            old_status=old_status,
        )
        conn.commit()
        return {"ok": True, "email_queued": emailed}
    finally:
        conn.close()


@app.post("/api/candidates/{cand_id}/hire")
def hire_candidate(cand_id: int, background_tasks: BackgroundTasks, payload: Optional[CandidateHireIn] = None):
    conn = get_conn()
    try:
        cand = conn.execute("SELECT * FROM candidates WHERE id=?", (cand_id,)).fetchone()
        if not cand:
            raise HTTPException(status_code=404, detail="Không tìm thấy ứng viên")
        if cand["converted_employee_id"]:
            raise HTTPException(status_code=400, detail="Ứng viên đã được chuyển thành nhân viên")

        dept = (payload.department if payload and payload.department else None) or cand["department"] or "CN Mê Linh"
        pos = (payload.position if payload and payload.position else None) or cand["position"]
        base_sal = (payload.base_salary if payload and payload.base_salary is not None else None) or cand["expected_salary"] or 9000000
        allowance = payload.allowance if payload else 1500000
        c_type = payload.contract_type if payload else "Thử việc"
        join_d = (payload.join_date if payload and payload.join_date else None) or date.today().isoformat()
        cccd = payload.cccd if payload else ""

        code = generate_unique_code(conn, "employees", "code", "ADN-", width=3)
        cno = generate_unique_code(conn, "contracts", "contract_no", f"HĐLĐ-{date.today().year}/", width=3)
        emp_status = "Thử việc" if c_type == "Thử việc" else "Đang làm việc"
        cur = conn.execute(
            """
            INSERT INTO employees (code, full_name, dob, cccd, phone, email, address, department, position, join_date, status, base_salary, allowance, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                code, cand["full_name"], cand["dob"], cccd, cand["phone"], cand["email"],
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
                    INSERT INTO contracts (contract_no, employee_id, contract_type, signed_date, start_date, end_date, salary, status, notes)
                    VALUES (?, ?, ?, ?, ?, {end_expr}, ?, 'Đang hiệu lực', 'Tạo tự động khi tiếp nhận từ Tuyển dụng')
                    """,
                    (cno, new_emp_id, c_type, join_d, join_d) + (() if end_expr == "''" else (join_d,)) + (base_sal,),
                ),
                ("UPDATE candidates SET status='Đã nhận việc', converted_employee_id=? WHERE id=?", (new_emp_id, cand_id)),
            ],
        )
        log_audit(conn, "admin", "hire", "candidate", cand_id, f"{cand['full_name']} -> {code}")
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
        )
        conn.commit()
        return {"employee_id": new_emp_id, "code": code, "email_queued": emailed}
    finally:
        conn.close()


@app.post("/api/candidates/send-custom-email")
def send_candidate_custom_email(payload: CandidateCustomEmailIn):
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
        cfg = get_email_settings(conn, include_secrets=True)
        subj, html_body, text_body = build_candidate_status_email(cand_dict, target_status, join_date=payload.start_date, extra=extra)
        ok, detail = send_email_message(cfg, to_email, subj, html_body, text_body)
        ref_id = payload.candidate_id or payload.external_id or payload.full_name
        log_audit(
            conn,
            "admin",
            "email_sent" if ok else "email_failed",
            "candidate",
            ref_id,
            f"type={payload.email_type}; to={to_email}; {detail}",
        )
        if ok and payload.update_status:
            if payload.candidate_id:
                conn.execute(
                    "UPDATE candidates SET status=?, interview_date=CASE WHEN ? != '' THEN ? ELSE interview_date END WHERE id=?",
                    (target_status, payload.interview_time, payload.interview_time, payload.candidate_id),
                )
            elif payload.external_id:
                conn.execute(
                    "UPDATE candidates SET status=?, interview_date=CASE WHEN ? != '' THEN ? ELSE interview_date END WHERE external_id=?",
                    (target_status, payload.interview_time, payload.interview_time, payload.external_id),
                )
        conn.commit()
        if not ok:
            raise HTTPException(status_code=400, detail=detail)
        return {"ok": True, "detail": detail, "status": target_status}
    finally:
        conn.close()


@app.delete("/api/candidates/{cand_id}")
def delete_candidate(cand_id: int):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM candidates WHERE id=?", (cand_id,))
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- Attendance ----------

@app.get("/api/attendance")
def list_attendance(month: Optional[str] = None, department: str = ""):
    active_month = _default_month(month)
    conn = get_conn()
    try:
        sql = """
            SELECT a.*, e.full_name, e.code as emp_code, e.department, e.position
            FROM attendance a JOIN employees e ON a.employee_id = e.id
            WHERE a.month = ?
        """
        params: List[Any] = [active_month]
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
def upsert_attendance(payload: AttendanceIn):
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT INTO attendance (employee_id, month, standard_days, actual_days, late_count, early_count, paid_leave_days, unpaid_leave_days, ot_hours, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                payload.employee_id, payload.month, payload.standard_days, payload.actual_days,
                payload.late_count, payload.early_count, payload.paid_leave_days,
                payload.unpaid_leave_days, payload.ot_hours, payload.notes,
            ),
        )
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.post("/api/attendance/init-month")
def init_attendance_month(month: str = Query(...)):
    conn = get_conn()
    try:
        c_emps, c_att = exec_batch(
            conn,
            [
                ("SELECT id FROM employees WHERE status IN ('Đang làm việc', 'Thử việc')", ()),
                ("SELECT employee_id FROM attendance WHERE month=?", (month,)),
            ],
        )
        existing_ids = {r[0] for r in c_att.fetchall()}
        stmts = [
            ("INSERT INTO attendance (employee_id, month, standard_days, actual_days) VALUES (?, ?, 26, 26)", (e["id"], month))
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
def sync_attendance_to_kpi(month: str = Query(...)):
    conn = get_conn()
    try:
        c_att, c_kpi = exec_batch(
            conn,
            [
                ("SELECT * FROM attendance WHERE month=?", (month,)),
                ("SELECT * FROM kpi_evaluations WHERE month=?", (month,)),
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
                WHERE id=?
                """,
                (c8, c9, over3, disc, total, grade, kpi["id"]),
            ))
        if stmts:
            exec_batch(conn, stmts)
        conn.commit()
        return {"updated": len(stmts)}
    finally:
        conn.close()


# ---------- HR Requests ----------

@app.get("/api/requests")
def list_requests(request_type: str = "", status: str = "", employee_id: Optional[int] = None):
    conn = get_conn()
    try:
        sql = """
            SELECT r.*, e.full_name, e.code as emp_code, e.department, e.position
            FROM hr_requests r JOIN employees e ON r.employee_id = e.id
            WHERE 1=1
        """
        params: List[Any] = []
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
def create_request(payload: HrRequestIn):
    end_date = (payload.end_date or "").strip() or payload.start_date.strip()
    if payload.start_date.strip() and end_date and end_date < payload.start_date.strip():
        raise HTTPException(status_code=400, detail="Ngày kết thúc không được nhỏ hơn ngày bắt đầu")
    conn = get_conn()
    try:
        rcode = generate_unique_code(conn, "hr_requests", "request_code", f"DN-{date.today().year}-", width=3)
        cur = conn.execute(
            """
            INSERT INTO hr_requests (
                request_code, employee_id, request_type, sub_type, start_date, end_date,
                duration_text, days_or_hours, location, attachment_note, reason,
                approver, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Chờ duyệt', ?)
            """,
            (
                rcode, payload.employee_id, payload.request_type, payload.sub_type,
                payload.start_date, end_date,
                payload.duration_text, payload.days_or_hours, payload.location,
                payload.attachment_note, payload.reason, payload.approver,
                date.today().isoformat(),
            ),
        )
        log_audit(conn, "admin", "create", "hr_request", cur.lastrowid, f"{rcode} ({payload.request_type})")
        conn.commit()
        return {"id": cur.lastrowid, "request_code": rcode}
    finally:
        conn.close()


@app.post("/api/requests/{req_id}/review")
def review_request(req_id: int, payload: HrRequestReviewIn, request: Request, background_tasks: BackgroundTasks):
    conn = get_conn()
    try:
        req = conn.execute("SELECT * FROM hr_requests WHERE id=?", (req_id,)).fetchone()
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
            "UPDATE hr_requests SET status=?, reviewed_at=?, review_note=?, applied_attendance_json=? WHERE id=?",
            (payload.status, date.today().isoformat(), payload.review_note, applied_json, req_id),
        )
        log_audit(conn, "admin", "review", "hr_request", req_id, f"{req['request_code']} -> {payload.status}")

        emp_row = conn.execute("SELECT full_name, email FROM employees WHERE id=?", (req["employee_id"],)).fetchone()
        email_cfg = get_email_settings(conn, include_secrets=True)
        emp_email = str((emp_row["email"] if emp_row else "") or "").strip()
        if email_cfg.get("enabled") and emp_email and "@" in emp_email:
            base_url = _resolve_public_base_url(request, email_cfg.get("public_base_url", ""))
            subj, html_body, text_body = build_employee_status_email(
                dict(req),
                dict(emp_row),
                payload.status,
                "Phòng HCNS",
                (payload.review_note or "").strip(),
                f"{base_url}/nop-don/",
            )
            background_tasks.add_task(_send_email_and_audit, email_cfg, emp_email, subj, html_body, text_body, req_id)

        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.delete("/api/requests/{req_id}")
def delete_request(req_id: int):
    conn = get_conn()
    try:
        req = conn.execute("SELECT * FROM hr_requests WHERE id=?", (req_id,)).fetchone()
        if req and req["status"] == "Đã duyệt":
            rollback_request_from_attendance(conn, req)
        conn.execute("DELETE FROM hr_requests WHERE id=?", (req_id,))
        if req:
            log_audit(conn, "admin", "delete", "hr_request", req_id, req["request_code"])
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- KPI Evaluations ----------

@app.get("/api/kpi/months")
def list_kpi_months():
    conn = get_conn()
    try:
        months = [r[0] for r in conn.execute("SELECT DISTINCT month FROM kpi_evaluations ORDER BY month").fetchall()]
        return {"months": months, "criteria": KPI_CRITERIA}
    finally:
        conn.close()


@app.get("/api/kpi")
def get_kpi_month(month: Optional[str] = None, department: str = "", grade: str = ""):
    active_month = _default_month(month)
    conn = get_conn()
    try:
        sql = """
            SELECT k.*, e.code as emp_code, e.position
            FROM kpi_evaluations k
            JOIN employees e ON k.employee_id = e.id
            WHERE k.month = ?
        """
        params: List[Any] = [active_month]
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
def upsert_kpi_score(payload: KpiScoreIn):
    conn = get_conn()
    try:
        emp = conn.execute("SELECT * FROM employees WHERE id=?", (payload.employee_id,)).fetchone()
        if not emp:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")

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
                month, employee_id, employee_name, department,
                c1_sales, c2_care, c3_info, c4_hot,
                c5_mkt_daily, c6_mkt_system, c7_delivery,
                c8_late, c9_absence, c10_teamwork,
                unranked, over_3_absences, business_score, mkt_score, discipline_score,
                total_score, grade, comment
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(month, employee_id) DO UPDATE SET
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
                payload.month, emp["id"], emp["full_name"], emp["department"],
                payload.c1_sales, payload.c2_care, payload.c3_info, payload.c4_hot,
                payload.c5_mkt_daily, payload.c6_mkt_system, payload.c7_delivery,
                payload.c8_late, payload.c9_absence, payload.c10_teamwork,
                payload.unranked, payload.over_3_absences, biz, mkt, disc,
                total, grade, payload.comment,
            ),
        )
        conn.commit()
        return {"ok": True, "total_score": total, "grade": grade}
    finally:
        conn.close()


@app.post("/api/kpi/init-month")
def init_kpi_month(month: str = Query(...)):
    conn = get_conn()
    try:
        c_emps, c_kpi = exec_batch(
            conn,
            [
                (
                    """
                    SELECT * FROM employees
                    WHERE status IN ('Đang làm việc', 'Thử việc')
                      AND department NOT IN ('Ban Giám đốc', 'Phòng HCNS')
                    ORDER BY department, id
                    """,
                    (),
                ),
                ("SELECT employee_id FROM kpi_evaluations WHERE month=?", (month,)),
            ],
        )
        existing_ids = {r[0] for r in c_kpi.fetchall()}
        # Initialize as unranked (0 pts) so ungraded staff do not skew monthly/branch averages
        stmts = [
            (
                """
                INSERT INTO kpi_evaluations (
                    month, employee_id, employee_name, department,
                    c1_sales, c2_care, c3_info, c4_hot,
                    c5_mkt_daily, c6_mkt_system, c7_delivery,
                    c8_late, c9_absence, c10_teamwork,
                    unranked, over_3_absences, business_score, mkt_score, discipline_score,
                    total_score, grade, comment
                ) VALUES (?, ?, ?, ?, 0, 0, 0, 0, 0, 0, 0, 10, 5, 5, 1, 0, 0, 0, 0, 0, 'D', '')
                """,
                (month, e["id"], e["full_name"], e["department"]),
            )
            for e in c_emps.fetchall()
            if e["id"] not in existing_ids
        ]
        if stmts:
            exec_batch(conn, stmts)
        conn.commit()
        return {"created": len(stmts), "month": month}
    finally:
        conn.close()


@app.post("/api/kpi/import-csv")
async def import_kpi_csv(file: UploadFile = File(...), default_month: Optional[str] = Form(None)):
    raw_bytes = await file.read()
    text = raw_bytes.decode("utf-8-sig", errors="replace")
    blocks = parse_kpi_csv_text(text, default_month=default_month)
    if not blocks:
        raise HTTPException(status_code=400, detail="Không nhận diện được định dạng bảng KPI PKD Auto Đông Nam trong file CSV")

    conn = get_conn()
    try:
        existing_emps = conn.execute("SELECT id, code, full_name, department FROM employees").fetchall()

        def _index_emps(rows):
            by_exact: Dict[str, int] = {}
            by_norm_dept: Dict[tuple, int] = {}
            by_norm_only: Dict[str, List[int]] = {}
            used_c = set()
            max_id = 0
            for r in rows:
                max_id = max(max_id, int(r["id"]))
                if r["code"]:
                    used_c.add(str(r["code"]).strip().upper())
                fn = str(r["full_name"] or "").strip()
                dept = str(r["department"] or "").strip()
                by_exact[fn] = r["id"]
                nk = strip_accents_key(fn)
                dk = strip_accents_key(dept)
                by_norm_dept[(nk, dk)] = r["id"]
                by_norm_only.setdefault(nk, []).append(r["id"])
            return by_exact, by_norm_dept, by_norm_only, used_c, max_id

        by_exact, by_norm_dept, by_norm_only, used_codes, max_id = _index_emps(existing_emps)
        next_num = max_id + 1

        def _resolve_emp_id(raw_name: str, dept: str) -> Optional[int]:
            canon = NAME_ALIASES.get(raw_name, raw_name)
            if canon in by_exact:
                return by_exact[canon]
            nk = strip_accents_key(canon)
            dk = strip_accents_key(dept)
            if (nk, dk) in by_norm_dept:
                return by_norm_dept[(nk, dk)]
            cands = by_norm_only.get(nk) or []
            if len(cands) == 1:
                return cands[0]
            return None

        new_emp_stmts: List[tuple] = []
        pending_new_keys: set = set()
        for b in blocks:
            m = b["month"]
            for r in b["records"]:
                canon = NAME_ALIASES.get(r["employee_name"], r["employee_name"])
                nk_dept = (strip_accents_key(canon), strip_accents_key(r["department"]))
                if _resolve_emp_id(r["employee_name"], r["department"]) is None and nk_dept not in pending_new_keys:
                    while f"ADN-{next_num:03d}".upper() in used_codes:
                        next_num += 1
                    new_code = f"ADN-{next_num:03d}"
                    next_num += 1
                    used_codes.add(new_code.upper())
                    new_emp_stmts.append((
                        """
                        INSERT INTO employees (code, full_name, department, position, join_date, status, base_salary, allowance)
                        VALUES (?, ?, ?, 'Nhân viên Kinh doanh', ?, 'Đang làm việc', 9000000, 1800000)
                        """,
                        (new_code, canon, r["department"], f"{m}-01"),
                    ))
                    pending_new_keys.add(nk_dept)

        if new_emp_stmts:
            exec_batch(conn, new_emp_stmts)
            by_exact, by_norm_dept, by_norm_only, used_codes, _ = _index_emps(
                conn.execute("SELECT id, code, full_name, department FROM employees").fetchall()
            )

        kpi_upsert_sql = """
            INSERT INTO kpi_evaluations (
                month, employee_id, employee_name, department,
                c1_sales, c2_care, c3_info, c4_hot,
                c5_mkt_daily, c6_mkt_system, c7_delivery,
                c8_late, c9_absence, c10_teamwork,
                unranked, over_3_absences, business_score, mkt_score, discipline_score,
                total_score, grade, comment
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?)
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
                business_score=excluded.business_score,
                mkt_score=excluded.mkt_score,
                discipline_score=excluded.discipline_score,
                total_score=excluded.total_score,
                grade=excluded.grade,
                comment=excluded.comment
        """

        months_imported = []
        kpi_stmts: List[tuple] = []
        for b in blocks:
            m = b["month"]
            months_imported.append(m)
            for r in b["records"]:
                emp_id = _resolve_emp_id(r["employee_name"], r["department"])
                if emp_id is None:
                    continue
                kpi_stmts.append((
                    kpi_upsert_sql,
                    (
                        m, emp_id, r["employee_name"], r["department"],
                        r["c1_sales"], r["c2_care"], r["c3_info"], r["c4_hot"],
                        r["c5_mkt_daily"], r["c6_mkt_system"], r["c7_delivery"],
                        r["c8_late"], r["c9_absence"], r["c10_teamwork"],
                        r["unranked"], r["business_score"], r["mkt_score"], r["discipline_score"],
                        r["total_score"], r["grade"], r["comment"],
                    ),
                ))

        if kpi_stmts:
            exec_batch(conn, kpi_stmts)
        log_audit(conn, "admin", "import_csv", "kpi", ",".join(months_imported), f"imported={len(kpi_stmts)}")
        conn.commit()
        return {"imported": len(kpi_stmts), "months": months_imported}
    finally:
        conn.close()


@app.get("/api/kpi/export-csv")
def export_kpi_csv(month: Optional[str] = None):
    active_month = _default_month(month)
    conn = get_conn()
    try:
        rows = rows_to_dicts(conn.execute("SELECT * FROM kpi_evaluations WHERE month=? ORDER BY id ASC", (active_month,)).fetchall())
        if not rows:
            raise HTTPException(status_code=404, detail="Không có dữ liệu KPI cho tháng này")
        csv_text = export_kpi_csv_text(active_month, rows)
        return PlainTextResponse(
            content="\ufeff" + csv_text,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="KPI_{active_month}_PKD_Auto_Dong_Nam.csv"'},
        )
    finally:
        conn.close()


@app.get("/api/kpi/template-csv")
def export_kpi_template_csv(month: Optional[str] = None):
    active_month = _default_month(month)
    sample_cols = [
        {"employee_name": "Nhân viên 1", "department": "CN Mê Linh", "c1_sales": 0, "c2_care": 0, "c3_info": 0, "c4_hot": 0, "c5_mkt_daily": 0, "c6_mkt_system": 0, "c7_delivery": 0, "c8_late": 10, "c9_absence": 5, "c10_teamwork": 5, "business_score": 0, "mkt_score": 0, "discipline_score": 20, "total_score": 20, "grade": "D", "unranked": 0, "comment": ""},
    ]
    csv_text = export_kpi_csv_text(active_month, sample_cols)
    return PlainTextResponse(
        content="\ufeff" + csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="Mau_KPI_{active_month}_PKD_Auto_Dong_Nam.csv"'},
    )


# ---------- Rewards & Discipline ----------

@app.get("/api/rewards")
def list_rewards(category: str = "", month: str = ""):
    conn = get_conn()
    try:
        sql = """
            SELECT r.*, e.full_name, e.code as emp_code, e.department
            FROM rewards_discipline r JOIN employees e ON r.employee_id = e.id
            WHERE 1=1
        """
        params: List[Any] = []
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
def create_reward(payload: RewardDisciplineIn):
    conn = get_conn()
    try:
        dno = (payload.decision_no or "").strip()
        if not dno:
            prefix = "KT" if payload.category == "Khen thưởng" else "KL"
            dno = generate_unique_code(conn, "rewards_discipline", "decision_no", f"QĐ-{prefix}-{date.today().year}/", width=2)
        cur = conn.execute(
            """
            INSERT INTO rewards_discipline (decision_no, employee_id, category, action_type, month, decision_date, amount, reason, approver)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (dno, payload.employee_id, payload.category, payload.action_type, payload.month, payload.decision_date, payload.amount, payload.reason, payload.approver),
        )
        log_audit(conn, "admin", "create", "reward_discipline", cur.lastrowid, f"{dno} ({payload.category}: {payload.amount})")
        conn.commit()
        return {"id": cur.lastrowid, "decision_no": dno}
    finally:
        conn.close()


@app.delete("/api/rewards/{rd_id}")
def delete_reward(rd_id: int):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM rewards_discipline WHERE id=?", (rd_id,))
        log_audit(conn, "admin", "delete", "reward_discipline", rd_id)
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- Payroll ----------

@app.get("/api/payroll")
def get_payroll(month: Optional[str] = None, department: str = ""):
    active_month = _default_month(month)
    conn = get_conn()
    try:
        sql = """
            SELECT p.*, e.full_name, e.code as emp_code, e.department, e.position, e.bank_account, e.bank_name
            FROM payroll p JOIN employees e ON p.employee_id = e.id
            WHERE p.month = ?
        """
        params: List[Any] = [active_month]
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
def recalc_payroll(payload: PayrollCalcIn):
    conn = get_conn()
    try:
        bmap = {"A": payload.bonus_a, "B": payload.bonus_b, "C": payload.bonus_c, "D": payload.bonus_d}
        res = calculate_payroll_for_month(conn, payload.month, bmap, force=payload.force)
        log_audit(
            conn,
            "admin",
            "calculate_payroll",
            "payroll",
            payload.month,
            f"calculated={res['calculated']}, skipped_locked={res['skipped_locked']}, force={payload.force}",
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
def set_payroll_status(payload: PayrollStatusIn):
    if payload.status not in ("Nháp", "Đã chốt", "Đã chi trả"):
        raise HTTPException(status_code=400, detail="Trạng thái bảng lương không hợp lệ")
    conn = get_conn()
    try:
        conn.execute("UPDATE payroll SET status=? WHERE month=?", (payload.status, payload.month))
        log_audit(conn, "admin", "status_payroll", "payroll", payload.month, payload.status)
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.get("/api/payroll/export-csv")
def export_payroll_csv(month: Optional[str] = None):
    active_month = _default_month(month)
    conn = get_conn()
    try:
        rows = rows_to_dicts(conn.execute(
            """
            SELECT e.code, e.full_name, e.department, e.position, p.base_salary, p.allowance,
                   p.standard_days, p.actual_days, p.ot_hours, p.ot_pay, p.kpi_grade, p.kpi_score,
                   p.kpi_bonus, p.reward_amount, p.penalty_amount, p.bhxh_deduction, p.net_salary, p.status
            FROM payroll p JOIN employees e ON p.employee_id = e.id
            WHERE p.month = ?
            ORDER BY e.department, e.id
            """,
            (active_month,),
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
def list_audit_logs(limit: int = Query(default=100, ge=1, le=500)):
    conn = get_conn()
    try:
        return rows_to_dicts(conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (limit,)).fetchall())
    finally:
        conn.close()


@app.get("/api/system/email-settings")
def get_system_email_settings():
    conn = get_conn()
    try:
        cfg = get_email_settings(conn, include_secrets=False)
        last_log = conn.execute(
            "SELECT created_at, action, detail FROM audit_logs WHERE action IN ('email_sent', 'email_failed') ORDER BY id DESC LIMIT 1"
        ).fetchone()
        cfg["last_email_log"] = dict(last_log) if last_log else None
        return cfg
    finally:
        conn.close()


@app.post("/api/system/email-settings")
def update_system_email_settings(payload: EmailSettingsIn):
    conn = get_conn()
    try:
        saved = save_email_settings(conn, payload.model_dump())
        log_audit(conn, "admin", "update_email_settings", "system", "", f"enabled={saved['enabled']}, provider={saved['provider']}")
        conn.commit()
        return {"ok": True, "settings": saved}
    finally:
        conn.close()


@app.post("/api/system/email-settings/test")
def test_system_email_settings(payload: EmailTestIn, request: Request):
    conn = get_conn()
    try:
        cfg = get_email_settings(conn, include_secrets=True)
        base_url = _resolve_public_base_url(request, cfg.get("public_base_url", ""))
        sample_link = f"{base_url}/quan-ly/"
        subj = "[Auto Đông Nam] Email kiểm tra cấu hình thông báo duyệt đơn"
        text_body = f"Đây là email kiểm tra từ Hệ thống Nhân sự Auto Đông Nam.\nLink Cổng Quản lý: {sample_link}"
        html_body = (
            f"<div style='font-family:Arial,sans-serif;padding:16px'>"
            f"<h3>Kết nối Email thành công!</h3>"
            f"<p>Hệ thống Auto Đông Nam đã sẵn sàng gửi thông báo duyệt đơn tự động kèm link đăng nhập nhanh.</p>"
            f"<p><a href='{sample_link}'>Mở Cổng Quản lý</a></p></div>"
        )
        ok, detail = send_email_message(cfg, payload.to_email, subj, html_body, text_body)
        if not ok:
            raise HTTPException(status_code=400, detail=detail)
        return {"ok": True, "detail": detail}
    finally:
        conn.close()


@app.post("/api/system/import-dong-nam-master")
def run_import_dong_nam_master(update_existing: bool = True):
    conn = get_conn()
    try:
        res = import_dong_nam_master(conn, update_existing=update_existing)
        return {"ok": True, **res}
    finally:
        conn.close()


@app.get("/api/system/backup-json")
def export_system_backup_json():
    conn = get_conn()
    try:
        tables = (
            "employees", "contracts", "social_insurance", "candidates",
            "attendance", "hr_requests", "kpi_evaluations", "rewards_discipline", "payroll",
        )
        cursors = exec_batch(conn, [(f"SELECT * FROM {t}", ()) for t in tables])
        payload: Dict[str, Any] = {
            "exported_at": datetime.now().isoformat(timespec="seconds"),
            "version": 1,
            "tables": {},
        }
        for t, cur in zip(tables, cursors):
            rows = rows_to_dicts(cur.fetchall())
            if t == "employees":
                for r in rows:
                    r.pop("manager_pin_hash", None)
            payload["tables"][t] = rows
        fname = f"AutoDongNam_Backup_{date.today().isoformat()}.json"
        return Response(
            content=json.dumps(payload, ensure_ascii=False, indent=2),
            media_type="application/json; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{fname}"'},
        )
    finally:
        conn.close()


@app.get("/api/reports/overview")
def get_reports_overview():
    conn = get_conn()
    try:
        c_dept, c_pbm, c_pbd, c_akpi, c_bhxh = exec_batch(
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
                    GROUP BY department
                    ORDER BY active DESC
                    """,
                    (),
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
                    GROUP BY month
                    ORDER BY month
                    """,
                    (),
                ),
                (
                    """
                    SELECT e.department,
                           COUNT(*) as records,
                           SUM(p.net_salary) as total_net,
                           ROUND(AVG(p.net_salary)) as avg_net,
                           SUM(p.kpi_bonus) as total_kpi_bonus
                    FROM payroll p JOIN employees e ON p.employee_id = e.id
                    WHERE p.month = (SELECT MAX(month) FROM payroll)
                    GROUP BY e.department
                    ORDER BY total_net DESC
                    """,
                    (),
                ),
                (
                    """
                    SELECT e.id, e.code, e.full_name, e.department, e.status,
                           COUNT(k.id) as months_evaluated,
                           ROUND(AVG(CASE WHEN k.unranked=0 THEN k.total_score END), 1) as avg_score,
                           SUM(CASE WHEN k.grade='A' AND k.unranked=0 THEN 1 ELSE 0 END) as count_a,
                           SUM(CASE WHEN k.grade='B' AND k.unranked=0 THEN 1 ELSE 0 END) as count_b,
                           SUM(CASE WHEN k.grade='C' AND k.unranked=0 THEN 1 ELSE 0 END) as count_c,
                           SUM(CASE WHEN k.grade='D' AND k.unranked=0 THEN 1 ELSE 0 END) as count_d
                    FROM employees e
                    JOIN kpi_evaluations k ON e.id = k.employee_id
                    GROUP BY e.id
                    ORDER BY avg_score DESC
                    """,
                    (),
                ),
                (
                    """
                    SELECT status, COUNT(*) as count, SUM(salary_base) as total_base
                    FROM social_insurance
                    GROUP BY status
                    """,
                    (),
                ),
            ],
        )
        dept_hr = rows_to_dicts(c_dept.fetchall())
        payroll_by_month = rows_to_dicts(c_pbm.fetchall())
        payroll_by_dept = rows_to_dicts(c_pbd.fetchall())
        annual_kpi = rows_to_dicts(c_akpi.fetchall())
        for row in annual_kpi:
            avg = row["avg_score"] or 0
            if avg >= 85:
                row["year_end_rank"] = "Tốt (A)"
            elif avg >= 75:
                row["year_end_rank"] = "Khá (B)"
            elif avg >= 60:
                row["year_end_rank"] = "Trung bình (C)"
            else:
                row["year_end_rank"] = "Yếu (D)"
        bhxh_summary = rows_to_dicts(c_bhxh.fetchall())

        return {
            "dept_hr": dept_hr,
            "payroll_by_month": payroll_by_month,
            "payroll_by_dept": payroll_by_dept,
            "annual_kpi": annual_kpi,
            "bhxh_summary": bhxh_summary,
        }
    finally:
        conn.close()
