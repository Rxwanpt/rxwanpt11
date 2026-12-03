import base64
import csv
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import time
import urllib.request
from contextlib import asynccontextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, Response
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
    get_conn,
    init_schema,
)
from app.kpi_csv import KPI_CRITERIA, compute_grade, export_kpi_csv_text, parse_kpi_csv_text
from app.normalizer import normalize_employee_fields

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
_SIBLING_RECRUITMENT_DIR = BASE_DIR.parent / "he-thong-tuyen-dung"
_EMBEDDED_RECRUITMENT_DIR = BASE_DIR / "tuyen_dung"
RECRUITMENT_DIR = _SIBLING_RECRUITMENT_DIR if _SIBLING_RECRUITMENT_DIR.exists() else _EMBEDDED_RECRUITMENT_DIR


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
async def optional_basic_auth_middleware(request: Request, call_next):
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
    resp = await call_next(request)
    if request.method == "GET" and (path.startswith("/static/") or path.startswith("/tuyen-dung/")):
        if path.endswith(".html") or path.endswith("/"):
            resp.headers.setdefault("Cache-Control", "no-cache")
        elif "/vendor/" in path or "v=" in (request.url.query or ""):
            resp.headers.setdefault("Cache-Control", "public, max-age=86400")
        else:
            resp.headers.setdefault("Cache-Control", "public, max-age=300")
    return resp


app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
if RECRUITMENT_DIR.exists():
    app.mount("/tuyen-dung", StaticFiles(directory=str(RECRUITMENT_DIR), html=True), name="tuyen-dung")


@app.get("/api/health")
def health_check():
    return {"ok": True, "recruitment_mounted": RECRUITMENT_DIR.exists()}


def _rows_to_dicts(rows) -> List[Dict[str, Any]]:
    return [dict(r) for r in rows]


def _read_recruitment_firebase_config() -> Dict[str, str]:
    endpoint = "https://henry-f9534-default-rtdb.firebaseio.com"
    workspace = "cong-ty-cua-ban"
    cfg_path = RECRUITMENT_DIR / "config.js"
    if cfg_path.exists():
        txt = cfg_path.read_text(encoding="utf-8", errors="ignore")
        m_ep = re.search(r'cloudEndpoint\s*:\s*["\']([^"\']+)["\']', txt)
        m_ws = re.search(r'workspaceId\s*:\s*["\']([^"\']+)["\']', txt)
        if m_ep:
            endpoint = m_ep.group(1).strip().rstrip("/")
        if m_ws:
            workspace = m_ws.group(1).strip()
    return {"endpoint": endpoint, "workspace": workspace}


def _infer_department_from_position(pos: str, addr: str = "") -> str:
    txt = f"{pos} {addr}".lower()
    if "hotline" in txt or "tổng đài" in txt or "cskh" in txt:
        return "BP Hotline"
    if "mê linh" in txt:
        return "CN Mê Linh"
    if "thanh trì" in txt:
        return "CN Thanh Trì"
    if "chương mỹ" in txt:
        return "CN Chương Mỹ"
    if "nam định" in txt:
        return "CN Nam Định"
    if "hcns" in txt or "nhân sự" in txt or "hành chính" in txt:
        return "Phòng HCNS"
    return "CN Mê Linh"


def _map_external_stage(stage: str) -> str:
    s = (stage or "").strip()
    low = s.lower()
    if "trúng tuyển" in low or low == "đạt":
        return "Trúng tuyển"
    if "cân nhắc" in low:
        return "Cân nhắc thêm"
    if "từ chối" in low or "không đạt" in low or "không đến" in low:
        return s or "Không đạt"
    if "đã nhận việc" in low:
        return "Đã nhận việc"
    return "Đang đánh giá"


def _upsert_external_candidates(conn, items: List[Dict[str, Any]], source_system: str = "he-thong-tuyen-dung") -> Dict[str, int]:
    created = 0
    updated = 0
    cand_rows = conn.execute("SELECT id, external_id, phone, full_name, converted_employee_id FROM candidates").fetchall()
    by_ext_id: Dict[str, Any] = {}
    by_phone_name: Dict[tuple, Any] = {}
    for cr in cand_rows:
        if cr["external_id"]:
            by_ext_id[str(cr["external_id"])] = cr
        if cr["phone"] and cr["full_name"]:
            by_phone_name[(str(cr["phone"]), str(cr["full_name"]).lower())] = cr

    stmts: List[tuple] = []
    for item in items:
        ext_id = str(item.get("id") or "").strip()
        name = str(item.get("name") or item.get("full_name") or "").strip()
        if not name:
            continue
        dob = str(item.get("dob") or "").strip()
        address = str(item.get("address") or "").strip()
        phone = str(item.get("phone") or "").strip()
        position = str(item.get("position") or "Nhân viên Kinh doanh").strip()
        interviewer = str(item.get("interviewer") or "").strip()
        channel = str(item.get("channel") or item.get("source") or "Web Tuyển dụng").strip()
        stage = _map_external_stage(str(item.get("stage") or item.get("status") or ""))
        note_parts = [str(item.get("note") or "").strip(), str(item.get("reason") or "").strip()]
        notes = " | ".join([p for p in note_parts if p])
        total_score = str(item.get("totalScore") or "").strip()
        rating_val = 0
        try:
            num_score = float(str(total_score).split("/")[0])
            rating_val = min(5, max(0, round(num_score / 20))) if num_score > 5 else min(5, max(0, round(num_score)))
        except (ValueError, IndexError):
            rating_val = 0
        updated_at = str(item.get("updatedAt") or datetime.now().strftime("%Y-%m-%d %H:%M")).strip()
        dept = _infer_department_from_position(position, address)

        existing = by_ext_id.get(ext_id) if ext_id else None
        if not existing and phone:
            existing = by_phone_name.get((phone, name.lower()))

        if existing:
            final_status = "Đã nhận việc" if existing["converted_employee_id"] else stage
            stmts.append((
                """
                UPDATE candidates SET
                    external_id=COALESCE(external_id, ?),
                    full_name=?, dob=?, address=?, phone=?, position=?,
                    source=?, interviewer=?, status=?, rating=?, score_summary=?,
                    notes=?, source_system=?, updated_at=?
                WHERE id=?
                """,
                (
                    ext_id or None, name, dob, address, phone, position,
                    channel, interviewer, final_status, rating_val, total_score,
                    notes, source_system, updated_at, existing["id"],
                ),
            ))
            updated += 1
        else:
            stmts.append((
                """
                INSERT INTO candidates (
                    external_id, full_name, dob, address, phone, email, position,
                    department, source, interview_date, interviewer, status,
                    rating, score_summary, expected_salary, notes, source_system, updated_at
                ) VALUES (?, ?, ?, ?, ?, '', ?, ?, ?, '', ?, ?, ?, ?, 9000000, ?, ?, ?)
                """,
                (
                    ext_id or None, name, dob, address, phone, position,
                    dept, channel, interviewer, stage, rating_val, total_score,
                    notes, source_system, updated_at,
                ),
            ))
            created += 1

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    stmts.append((
        "INSERT INTO sync_meta (key, value) VALUES ('recruitment_last_sync', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (now_str,),
    ))
    exec_batch(conn, stmts)
    conn.commit()
    return {"created": created, "updated": updated, "synced_at": now_str}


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
    days_or_hours: float = 0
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
    c1_sales: float = 0
    c2_care: float = 0
    c3_info: float = 0
    c4_hot: float = 0
    c5_mkt_daily: float = 0
    c6_mkt_system: float = 0
    c7_delivery: float = 0
    c8_late: float = 10
    c9_absence: float = 5
    c10_teamwork: float = 5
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
    amount: int = 0
    reason: str = ""
    approver: str = "Giám đốc Kinh doanh"


class PayrollCalcIn(BaseModel):
    month: str
    bonus_a: int = DEFAULT_KPI_BONUSES["A"]
    bonus_b: int = DEFAULT_KPI_BONUSES["B"]
    bonus_c: int = DEFAULT_KPI_BONUSES["C"]
    bonus_d: int = DEFAULT_KPI_BONUSES["D"]


class PayrollStatusIn(BaseModel):
    month: str
    status: str


# ---------- Root ----------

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


_MANAGER_POS_KEYWORDS = ("quản lý", "trưởng phòng", "trưởng bộ phận", "giám đốc", "phó phòng", "leader", "team lead", "giám sát", "chủ quản", "trưởng nhóm")


def _get_or_create_token_secret(conn) -> str:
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


def _sign_manager_token(conn, emp_id: int) -> str:
    sec = _get_or_create_token_secret(conn)
    exp = int(time.time()) + 7 * 86400
    msg = f"{emp_id}:{exp}"
    sig = hmac.new(sec.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{msg}:{sig}"


def _verify_manager_token(conn, token: str) -> Optional[Dict[str, Any]]:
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
    sec = _get_or_create_token_secret(conn)
    expected = hmac.new(sec.encode("utf-8"), f"{emp_id}:{exp}".encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    emp = conn.execute("SELECT * FROM employees WHERE id=?", (emp_id,)).fetchone()
    if not emp:
        return None
    if not _is_manager_employee(conn, emp):
        return None
    return dict(emp)


def _is_manager_employee(conn, emp_row) -> bool:
    pos_low = str(emp_row["position"] or "").lower()
    dept_low = str(emp_row["department"] or "").lower()
    if any(k in pos_low for k in _MANAGER_POS_KEYWORDS) or "ban giám đốc" in dept_low:
        return True
    code_low = str(emp_row["code"] or "").strip().lower()
    name_low = str(emp_row["full_name"] or "").strip().lower()
    sub = conn.execute(
        "SELECT id FROM employees WHERE LOWER(TRIM(manager_name)) IN (?, ?) LIMIT 1",
        (code_low, name_low),
    ).fetchone()
    return bool(sub)


def _is_subordinate_for_manager(mgr: Dict[str, Any], emp: Dict[str, Any], req: Optional[Dict[str, Any]] = None) -> bool:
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


def _resolve_manager_label(conn, emp_row, hint: str = "") -> str:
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
        if any(k in pos_low for k in _MANAGER_POS_KEYWORDS):
            return str(r["full_name"])
    return ""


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
    days_or_hours: float = 1
    reason: str


class PublicRequestLookupIn(BaseModel):
    request_id: int
    verify: str


class ManagerLoginIn(BaseModel):
    code_or_name: str
    phone: str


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
    days_or_hours: float = 1
    reason: str


@app.post("/api/public/requests")
def submit_public_hr_request(payload: PublicRequestIn):
    code_q = (payload.employee_code or "").strip()
    name_q = (payload.full_name or "").strip()
    phone_q = re.sub(r"\D+", "", payload.phone or "")
    if not code_q and not name_q:
        raise HTTPException(status_code=400, detail="Vui lòng nhập Mã nhân viên hoặc Họ và tên")
    if not (payload.reason or "").strip():
        raise HTTPException(status_code=400, detail="Vui lòng nhập lý do chi tiết")

    conn = get_conn()
    try:
        emp = None
        if code_q:
            emp = conn.execute("SELECT * FROM employees WHERE LOWER(code)=LOWER(?)", (code_q,)).fetchone()
        if not emp and phone_q:
            for r in conn.execute("SELECT * FROM employees WHERE phone != ''").fetchall():
                if re.sub(r"\D+", "", str(r["phone"] or "")) == phone_q:
                    if not name_q or name_q.lower() in str(r["full_name"] or "").lower() or str(r["full_name"] or "").lower() in name_q.lower():
                        emp = r
                        break
        if not emp and name_q:
            matches = conn.execute("SELECT * FROM employees WHERE LOWER(TRIM(full_name))=LOWER(?)", (name_q,)).fetchall()
            if len(matches) == 1:
                emp = matches[0]
            elif len(matches) > 1:
                raise HTTPException(status_code=400, detail="Có nhiều nhân sự trùng tên, vui lòng nhập thêm Mã NV hoặc SĐT")

        if not emp:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy hồ sơ nhân sự khớp với Họ tên / SĐT / Mã NV. Vui lòng kiểm tra lại với HCNS.",
            )

        now_str = date.today().isoformat()
        end_date = (payload.end_date or "").strip() or payload.start_date
        nxt = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM hr_requests").fetchone()[0]
        rcode = f"DN-{date.today().year}-{nxt:03d}"
        mgr_label = _resolve_manager_label(conn, emp, payload.manager_name)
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
                (payload.duration_text or f"{payload.days_or_hours:g} ngày").strip(),
                float(payload.days_or_hours or 1),
                payload.reason.strip(),
                mgr_label,
                now_str,
            ),
        )
        conn.commit()
        return {
            "ok": True,
            "request_id": cur.lastrowid,
            "request_code": rcode,
            "employee_name": emp["full_name"],
            "department": emp["department"],
            "manager_approver": mgr_label,
            "status": "Chờ quản lý duyệt",
            "created_at": now_str,
        }
    finally:
        conn.close()


@app.post("/api/public/request-status")
def check_public_request_status(payload: PublicRequestLookupIn):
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
        code_ok = bool(emp_code and verify_raw.lower() == emp_code.lower())
        phone_ok = bool(verify_digits and emp_phone_digits and verify_digits == emp_phone_digits)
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


@app.post("/api/public/manager/login")
def manager_portal_login(payload: ManagerLoginIn):
    ident = (payload.code_or_name or "").strip()
    phone_q = re.sub(r"\D+", "", payload.phone or "")
    if not ident or not phone_q:
        raise HTTPException(status_code=400, detail="Vui lòng nhập Mã NV / Họ tên và Số điện thoại")

    conn = get_conn()
    try:
        mgr = conn.execute(
            "SELECT * FROM employees WHERE LOWER(code)=LOWER(?) OR LOWER(TRIM(full_name))=LOWER(?)",
            (ident, ident),
        ).fetchone()
        if not mgr:
            raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ quản lý")
        mgr_phone = re.sub(r"\D+", "", str(mgr["phone"] or ""))
        if not mgr_phone or mgr_phone != phone_q:
            raise HTTPException(status_code=401, detail="Số điện thoại xác minh không khớp")
        if not _is_manager_employee(conn, mgr):
            raise HTTPException(status_code=403, detail="Tài khoản này chưa được phân quyền chức danh Quản lý / Trưởng phòng")

        mgr_dict = dict(mgr)
        all_emps = _rows_to_dicts(conn.execute("SELECT id, code, full_name, department, position, manager_name, status FROM employees WHERE status != 'Đã nghỉ việc' ORDER BY id ASC").fetchall())
        team_members = [
            {k: e[k] for k in ("id", "code", "full_name", "department", "position")}
            for e in all_emps
            if _is_subordinate_for_manager(mgr_dict, e)
        ]
        token = _sign_manager_token(conn, mgr_dict["id"])
        return {
            "ok": True,
            "token": token,
            "manager": {
                "id": mgr_dict["id"],
                "code": mgr_dict["code"],
                "full_name": mgr_dict["full_name"],
                "department": mgr_dict["department"],
                "position": mgr_dict["position"],
            },
            "team_members": team_members,
        }
    finally:
        conn.close()


@app.get("/api/public/manager/requests")
def manager_list_team_requests(request: Request, status: str = ""):
    token = request.headers.get("X-Manager-Token", "")
    conn = get_conn()
    try:
        mgr = _verify_manager_token(conn, token)
        if not mgr:
            raise HTTPException(status_code=401, detail="Phiên đăng nhập quản lý hết hạn hoặc không hợp lệ")

        rows = _rows_to_dicts(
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
            if _is_subordinate_for_manager(mgr, emp_stub, r):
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
def manager_decide_request(req_id: int, payload: ManagerDecisionIn, request: Request):
    token = request.headers.get("X-Manager-Token", "")
    if payload.action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="Hành động không hợp lệ")
    conn = get_conn()
    try:
        mgr = _verify_manager_token(conn, token)
        if not mgr:
            raise HTTPException(status_code=401, detail="Phiên đăng nhập quản lý hết hạn hoặc không hợp lệ")

        row = conn.execute(
            """
            SELECT r.*, e.department, e.manager_name
            FROM hr_requests r JOIN employees e ON r.employee_id = e.id
            WHERE r.id = ?
            """,
            (req_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy đơn từ")
        row_d = dict(row)
        emp_stub = {"id": row_d["employee_id"], "department": row_d["department"], "manager_name": row_d.get("manager_name", "")}
        if not _is_subordinate_for_manager(mgr, emp_stub, row_d):
            raise HTTPException(status_code=403, detail="Bạn không quản lý nhân sự của đơn này")
        if row_d["status"] != "Chờ quản lý duyệt":
            raise HTTPException(status_code=400, detail="Đơn này đã được xử lý trước đó")

        new_status = "Chờ duyệt" if payload.action == "approve" else "Quản lý từ chối"
        today_str = date.today().isoformat()
        conn.execute(
            """
            UPDATE hr_requests SET
                status=?, manager_approver=?, manager_reviewed_at=?, manager_note=?
            WHERE id=?
            """,
            (new_status, mgr["full_name"], today_str, (payload.note or "").strip(), req_id),
        )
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
        mgr = _verify_manager_token(conn, token)
        if not mgr:
            raise HTTPException(status_code=401, detail="Phiên đăng nhập quản lý hết hạn hoặc không hợp lệ")

        emp = conn.execute("SELECT * FROM employees WHERE id=?", (payload.employee_id,)).fetchone()
        if not emp:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        emp_d = dict(emp)
        if not _is_subordinate_for_manager(mgr, emp_d):
            raise HTTPException(status_code=403, detail="Bạn không quản lý nhân sự này")

        now_str = date.today().isoformat()
        end_date = (payload.end_date or "").strip() or payload.start_date
        nxt = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM hr_requests").fetchone()[0]
        rcode = f"DN-{date.today().year}-{nxt:03d}"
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
        conn.commit()
        return {"ok": True, "request_id": cur.lastrowid, "request_code": rcode, "status": "Chờ duyệt"}
    finally:
        conn.close()


# ---------- Dashboard & Bootstrap ----------

def _build_dashboard_data(conn, month: Optional[str] = None, include_employees: bool = False) -> Dict[str, Any]:
    active_month = month or date.today().strftime("%Y-%m")
    queries = [
        ("SELECT DISTINCT month FROM kpi_evaluations ORDER BY month", ()),
        ("SELECT COUNT(*) FROM employees WHERE status IN ('Đang làm việc', 'Thử việc')", ()),
        ("SELECT COUNT(*) FROM employees WHERE status = 'Đã nghỉ việc'", ()),
        ("SELECT id, end_date, status FROM contracts", ()),
        (
            """
            SELECT c.*, e.full_name, e.code, e.department
            FROM contracts c JOIN employees e ON c.employee_id = e.id
            WHERE c.status IN ('Sắp hết hạn', 'Đã hết hạn')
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
        kpi_rows = _rows_to_dicts(c_kpi.fetchall())
        payroll_sum = c_pay.fetchone()[0]
        branch_averages = _rows_to_dicts(c_br.fetchall())
    else:
        kpi_rows = _rows_to_dicts(batch_cursors[7].fetchall())
        payroll_sum = batch_cursors[9].fetchone()[0]
        branch_averages = _rows_to_dicts(batch_cursors[12].fetchall())

    total_active = batch_cursors[1].fetchone()[0]
    total_left = batch_cursors[2].fetchone()[0]
    all_contracts = batch_cursors[3].fetchall()
    expiring_contracts = _rows_to_dicts(batch_cursors[4].fetchall())
    pending_requests = _rows_to_dicts(batch_cursors[5].fetchall())
    dept_counts = _rows_to_dicts(batch_cursors[6].fetchall())
    monthly_trends = _rows_to_dicts(batch_cursors[8].fetchall())
    open_candidates = batch_cursors[10].fetchone()[0]
    hired_ready_candidates = batch_cursors[11].fetchone()[0]
    employees_list = _rows_to_dicts(batch_cursors[13].fetchall()) if include_employees else None

    contract_updates = []
    for c in all_contracts:
        new_st = compute_contract_status(c["end_date"], c["status"])
        if new_st != c["status"]:
            contract_updates.append(("UPDATE contracts SET status=? WHERE id=?", (new_st, c["id"])))
    if contract_updates:
        exec_batch(conn, contract_updates)
        conn.commit()
        expiring_contracts = _rows_to_dicts(conn.execute(
            """
            SELECT c.*, e.full_name, e.code, e.department
            FROM contracts c JOIN employees e ON c.employee_id = e.id
            WHERE c.status IN ('Sắp hết hạn', 'Đã hết hạn')
            ORDER BY c.end_date ASC
            """
        ).fetchall())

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
        return {"dashboard": dash, "employees": employees_list or [], "months": months}
    return dash


@app.get("/api/bootstrap")
def get_bootstrap(month: Optional[str] = None):
    conn = get_conn()
    try:
        return _build_dashboard_data(conn, month=month, include_employees=True)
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
        return _rows_to_dicts(conn.execute(sql, params).fetchall())
    finally:
        conn.close()


@app.get("/api/employees/{emp_id}")
def get_employee_detail(emp_id: int):
    conn = get_conn()
    try:
        c_emp, c_con, c_bhxh, c_kpi, c_req, c_rew = exec_batch(
            conn,
            [
                ("SELECT * FROM employees WHERE id=?", (emp_id,)),
                ("SELECT * FROM contracts WHERE employee_id=? ORDER BY start_date DESC", (emp_id,)),
                ("SELECT * FROM social_insurance WHERE employee_id=?", (emp_id,)),
                ("SELECT * FROM kpi_evaluations WHERE employee_id=? ORDER BY month ASC", (emp_id,)),
                ("SELECT * FROM hr_requests WHERE employee_id=? ORDER BY created_at DESC", (emp_id,)),
                ("SELECT * FROM rewards_discipline WHERE employee_id=? ORDER BY decision_date DESC", (emp_id,)),
            ],
        )
        emp = c_emp.fetchone()
        if not emp:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        return {
            "employee": dict(emp),
            "contracts": _rows_to_dicts(c_con.fetchall()),
            "bhxh": _rows_to_dicts(c_bhxh.fetchall()),
            "kpis": _rows_to_dicts(c_kpi.fetchall()),
            "requests": _rows_to_dicts(c_req.fetchall()),
            "rewards": _rows_to_dicts(c_rew.fetchall()),
        }
    finally:
        conn.close()


@app.post("/api/employees")
def create_employee(payload: EmployeeIn):
    conn = get_conn()
    try:
        clean = normalize_employee_fields(payload.model_dump())
        code = clean.get("code") or payload.code
        if not code:
            nxt = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM employees").fetchone()[0]
            code = f"ADN-{nxt:03d}"
        cur = conn.execute(
            """
            INSERT INTO employees (
                code, full_name, gender, dob, cccd, cccd_date, cccd_place,
                phone, email, contact_other, address, department, position, manager_name, join_date, status,
                base_salary, allowance, bank_account, bank_name, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                code, clean["full_name"], clean["gender"], clean["dob"], clean["cccd"],
                clean["cccd_date"], clean["cccd_place"], clean["phone"], clean["email"],
                clean["contact_other"], clean["address"], clean["department"], clean["position"],
                clean["manager_name"],
                clean["join_date"] or date.today().isoformat(), payload.status,
                payload.base_salary, payload.allowance, payload.bank_account,
                payload.bank_name, clean["notes"],
            ),
        )
        conn.commit()
        return dict(conn.execute("SELECT * FROM employees WHERE id=?", (cur.lastrowid,)).fetchone())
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
        next_num = max((int(r["id"]) for r in existing_rows), default=0) + 1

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
        conn.commit()
        return dict(conn.execute("SELECT * FROM employees WHERE id=?", (emp_id,)).fetchone())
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
                ("DELETE FROM employees", ()),
                ("DELETE FROM recruitment_candidates", ()),
                ("DELETE FROM recruitment_bank", ()),
                ("DELETE FROM recruitment_deleted", ()),
                ("DELETE FROM recruitment_snapshots", ()),
                ("DELETE FROM recruitment_settings", ()),
                ("DELETE FROM sync_meta WHERE key != 'public_token_secret'", ()),
            ],
        )
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.delete("/api/employees/{emp_id}")
def delete_employee(emp_id: int):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM employees WHERE id=?", (emp_id,))
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- Contracts ----------

@app.get("/api/contracts")
def list_contracts(status: str = "", department: str = ""):
    conn = get_conn()
    try:
        rows = conn.execute(
            """
            SELECT c.*, e.full_name, e.code as emp_code, e.department, e.position
            FROM contracts c JOIN employees e ON c.employee_id = e.id
            ORDER BY c.id DESC
            """
        ).fetchall()
        out = []
        updates = []
        for r in rows:
            d = dict(r)
            new_st = compute_contract_status(d["end_date"], d["status"])
            if new_st != d["status"]:
                updates.append(("UPDATE contracts SET status=? WHERE id=?", (new_st, d["id"])))
                d["status"] = new_st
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
        if updates:
            exec_batch(conn, updates)
            conn.commit()
        return out
    finally:
        conn.close()


@app.post("/api/contracts")
def create_contract(payload: ContractIn):
    conn = get_conn()
    try:
        cno = payload.contract_no
        if not cno:
            nxt = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM contracts").fetchone()[0]
            cno = f"HĐLĐ-{date.today().year}/{nxt:03d}"
        st = compute_contract_status(payload.end_date, payload.status)
        cur = conn.execute(
            """
            INSERT INTO contracts (contract_no, employee_id, contract_type, signed_date, start_date, end_date, salary, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (cno, payload.employee_id, payload.contract_type, payload.signed_date, payload.start_date, payload.end_date, payload.salary, st, payload.notes),
        )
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
        conn.execute("UPDATE contracts SET status='Đã thanh lý' WHERE id=?", (contract_id,))
        nxt = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM contracts").fetchone()[0]
        cno = f"HĐLĐ-{date.today().year}/{nxt:03d}"
        st = compute_contract_status(payload.end_date, "Đang hiệu lực")
        cur = conn.execute(
            """
            INSERT INTO contracts (contract_no, employee_id, contract_type, signed_date, start_date, end_date, salary, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (cno, old["employee_id"], payload.contract_type, date.today().isoformat(), payload.start_date, payload.end_date, payload.salary, st, payload.notes or f"Gia hạn từ {old['contract_no']}"),
        )
        conn.execute("UPDATE employees SET base_salary=? WHERE id=?", (payload.salary, old["employee_id"]))
        conn.commit()
        return {"id": cur.lastrowid, "contract_no": cno, "status": st}
    finally:
        conn.close()


@app.delete("/api/contracts/{contract_id}")
def delete_contract(contract_id: int):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM contracts WHERE id=?", (contract_id,))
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
        rows = _rows_to_dicts(conn.execute(sql, params).fetchall())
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
        cfg = _read_recruitment_firebase_config()
        row = conn.execute("SELECT value FROM sync_meta WHERE key='recruitment_last_sync'").fetchone()
        firebase_url = f"{cfg['endpoint']}/tuyen_dung_backups/{cfg['workspace']}/latest.json"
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
def bridge_sync_candidates(payload: BridgeSyncIn):
    conn = get_conn()
    try:
        return _upsert_external_candidates(conn, payload.candidates, source_system=payload.source)
    finally:
        conn.close()


@app.post("/api/recruitment/sync-workspace")
def sync_candidates_from_python_workspace():
    conn = get_conn()
    try:
        ws = _td_read_workspace(conn)
        items = ws.get("data") or []
        res = _upsert_external_candidates(conn, items, source_system="he-thong-tuyen-dung")
        res["total_in_workspace"] = len(items)
        return res
    finally:
        conn.close()


@app.post("/api/recruitment/sync-firebase")
def sync_candidates_from_firebase():
    cfg = _read_recruitment_firebase_config()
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
        res = _upsert_external_candidates(conn, items, source_system="he-thong-tuyen-dung")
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
        return _upsert_external_candidates(conn, items, source_system="he-thong-tuyen-dung")
    finally:
        conn.close()


# ---------- Python-backed Recruitment Workspace (/api/tuyen-dung/*) ----------

TD_SEVEN_DAYS_MS = 7 * 24 * 60 * 60 * 1000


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


def _td_now_ms() -> int:
    return int(time.time() * 1000)


def _td_prune_deleted(deleted_map: Dict[str, Any], now_ms: int) -> Dict[str, int]:
    cutoff = now_ms - TD_SEVEN_DAYS_MS
    cleaned: Dict[str, int] = {}
    for k, v in (deleted_map or {}).items():
        try:
            ts = int(v or 0)
        except (TypeError, ValueError):
            ts = 0
        if k and ts >= cutoff and ts > 0:
            cleaned[str(k)] = ts
    return cleaned


def _td_rec_id(item: Dict[str, Any]) -> str:
    return str(item.get("id") or item.get("key") or "").strip()


def _td_read_workspace(conn, now_ms: Optional[int] = None) -> Dict[str, Any]:
    ts_now = now_ms or _td_now_ms()
    cutoff = ts_now - TD_SEVEN_DAYS_MS
    _, c_del, c_cand, c_bank, c_pin = exec_batch(
        conn,
        [
            ("DELETE FROM recruitment_deleted WHERE deleted_ts < ?", (cutoff,)),
            ("SELECT id, deleted_ts FROM recruitment_deleted", ()),
            ("SELECT id, payload_json, updated_at_ts FROM recruitment_candidates ORDER BY rowid ASC", ()),
            ("SELECT key, payload_json, updated_at_ts FROM recruitment_bank ORDER BY rowid ASC", ()),
            ("SELECT value FROM recruitment_settings WHERE key='pin_hash'", ()),
        ],
    )

    deleted_rows = c_del.fetchall()
    deleted_ids = {r["id"]: int(r["deleted_ts"] or 0) for r in deleted_rows}

    cand_rows = c_cand.fetchall()
    data: List[Dict[str, Any]] = []
    for r in cand_rows:
        try:
            obj = json.loads(r["payload_json"])
        except Exception:
            continue
        rid = _td_rec_id(obj) or r["id"]
        upd = int(obj.get("updatedAtTs") or r["updated_at_ts"] or 0)
        if deleted_ids.get(rid, 0) > upd:
            continue
        data.append(obj)

    custom_bank: Dict[str, Any] = {
        "roles": [],
        "questions": [],
        "tests": [],
        "overrides": {"roles": [], "questions": [], "tests": []},
    }
    bank_rows = c_bank.fetchall()
    prefix_targets = {
        "role:": custom_bank["roles"],
        "question:": custom_bank["questions"],
        "test:": custom_bank["tests"],
        "ov_role:": custom_bank["overrides"]["roles"],
        "ov_question:": custom_bank["overrides"]["questions"],
        "ov_test:": custom_bank["overrides"]["tests"],
    }
    for r in bank_rows:
        raw_key = r["key"]
        try:
            obj = json.loads(r["payload_json"])
        except Exception:
            continue
        upd = int(obj.get("updatedAtTs") or r["updated_at_ts"] or 0)
        rid = _td_rec_id(obj) or raw_key.split(":", 1)[-1]
        if deleted_ids.get(rid, 0) > upd:
            continue
        for prefix, target in prefix_targets.items():
            if raw_key.startswith(prefix):
                target.append(obj)
                break

    pin_row = c_pin.fetchone()
    pin_hash = pin_row["value"] if pin_row and pin_row["value"] else ""

    return {
        "data": data,
        "customBank": custom_bank,
        "deletedIds": deleted_ids,
        "pinHash": pin_hash,
    }


def _td_merge_lists(
    server_list: List[Dict[str, Any]],
    client_list: List[Dict[str, Any]],
    merged_deleted: Dict[str, int],
    last_sync_ts: int,
) -> Dict[str, Any]:
    s_map = {_td_rec_id(x): x for x in server_list if isinstance(x, dict) and _td_rec_id(x)}
    c_map = {_td_rec_id(x): x for x in client_list if isinstance(x, dict) and _td_rec_id(x)}
    ordered_ids: List[str] = list(s_map.keys())
    for cid in c_map.keys():
        if cid not in s_map:
            ordered_ids.append(cid)

    merged: List[Dict[str, Any]] = []
    conflicts = 0
    for rid in ordered_ids:
        s_item = s_map.get(rid)
        c_item = c_map.get(rid)
        s_ts = int((s_item or {}).get("updatedAtTs") or 0)
        c_ts = int((c_item or {}).get("updatedAtTs") or 0)
        del_ts = int(merged_deleted.get(rid, 0))

        if s_item and c_item:
            if last_sync_ts > 0 and s_ts > last_sync_ts and c_ts > last_sync_ts:
                if json.dumps(s_item, sort_keys=True, ensure_ascii=False) != json.dumps(c_item, sort_keys=True, ensure_ascii=False):
                    conflicts += 1
            chosen = c_item if c_ts >= s_ts else s_item
        else:
            chosen = c_item or s_item

        if not chosen:
            continue
        chosen_ts = int(chosen.get("updatedAtTs") or 0)
        if del_ts > chosen_ts:
            continue
        if del_ts and chosen_ts >= del_ts:
            merged_deleted.pop(rid, None)
        merged.append(chosen)

    return {"items": merged, "conflicts": conflicts}


def _td_save_workspace(conn, state: Dict[str, Any], now_ms: int) -> None:
    stmts: List[tuple] = [("DELETE FROM recruitment_candidates", ())]
    for item in state.get("data") or []:
        rid = _td_rec_id(item)
        if not rid:
            continue
        upd = int(item.get("updatedAtTs") or now_ms)
        stmts.append((
            "INSERT OR REPLACE INTO recruitment_candidates (id, payload_json, updated_at_ts) VALUES (?, ?, ?)",
            (rid, json.dumps(item, ensure_ascii=False), upd),
        ))

    stmts.append(("DELETE FROM recruitment_bank", ()))
    bank = state.get("customBank") or {}
    overrides = bank.get("overrides") or {}
    sections = [
        ("role:", bank.get("roles") or []),
        ("question:", bank.get("questions") or []),
        ("test:", bank.get("tests") or []),
        ("ov_role:", overrides.get("roles") or []),
        ("ov_question:", overrides.get("questions") or []),
        ("ov_test:", overrides.get("tests") or []),
    ]
    for prefix, items in sections:
        for item in items:
            if not isinstance(item, dict):
                continue
            rid = _td_rec_id(item)
            if not rid:
                continue
            upd = int(item.get("updatedAtTs") or now_ms)
            stmts.append((
                "INSERT OR REPLACE INTO recruitment_bank (key, payload_json, updated_at_ts) VALUES (?, ?, ?)",
                (f"{prefix}{rid}", json.dumps(item, ensure_ascii=False), upd),
            ))

    stmts.append(("DELETE FROM recruitment_deleted", ()))
    for del_id, del_ts in (state.get("deletedIds") or {}).items():
        stmts.append((
            "INSERT OR REPLACE INTO recruitment_deleted (id, deleted_ts) VALUES (?, ?)",
            (str(del_id), int(del_ts or 0)),
        ))

    exec_batch(conn, stmts)


def _td_insert_snapshot(
    conn,
    state: Dict[str, Any],
    ts_ms: int,
    label: str = "Tự động sao lưu",
    device: str = "Trình duyệt",
    saved_at: str = "",
) -> Dict[str, Any]:
    cutoff = ts_ms - TD_SEVEN_DAYS_MS
    conn.execute("DELETE FROM recruitment_snapshots WHERE ts < ?", (cutoff,))
    snap_id = f"snap_{ts_ms}"
    saved_str = saved_at or datetime.fromtimestamp(ts_ms / 1000).strftime("%d/%m/%Y %H:%M")
    data = state.get("data") or []
    snap_payload = {
        "id": snap_id,
        "timestamp": ts_ms,
        "savedAt": saved_str,
        "device": device or "Trình duyệt",
        "label": label or "Tự động sao lưu",
        "count": len(data),
        "data": data,
        "customBank": state.get("customBank") or {},
        "deletedIds": state.get("deletedIds") or {},
    }
    conn.execute(
        """
        INSERT OR REPLACE INTO recruitment_snapshots (id, ts, label, device, count, payload_json)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (snap_id, ts_ms, snap_payload["label"], snap_payload["device"], len(data), json.dumps(snap_payload, ensure_ascii=False)),
    )
    conn.execute(
        """
        DELETE FROM recruitment_snapshots
        WHERE id NOT IN (SELECT id FROM recruitment_snapshots ORDER BY ts DESC LIMIT 60)
        """
    )
    return snap_payload


@app.get("/api/tuyen-dung/workspace")
def get_tuyen_dung_workspace():
    conn = get_conn()
    try:
        now_ms = _td_now_ms()
        ws = _td_read_workspace(conn, now_ms=now_ms)
        conn.commit()
        return {"ok": True, "timestamp": now_ms, **ws}
    finally:
        conn.close()


@app.post("/api/tuyen-dung/sync")
def sync_tuyen_dung_workspace(payload: RecruitmentWorkspaceSyncIn):
    conn = get_conn()
    try:
        now_ms = _td_now_ms()
        if payload.forceRestore:
            merged_deleted = _td_prune_deleted(payload.deletedIds, now_ms)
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
            conn.execute("DELETE FROM candidates WHERE source_system='he-thong-tuyen-dung' AND converted_employee_id IS NULL")
        else:
            server_ws = _td_read_workspace(conn, now_ms=now_ms)
            merged_deleted = _td_prune_deleted(
                {**(server_ws.get("deletedIds") or {}), **(payload.deletedIds or {})},
                now_ms,
            )
            # Keep newest timestamp for overlapping deleted IDs
            for k in list(merged_deleted.keys()):
                s_del = int((server_ws.get("deletedIds") or {}).get(k, 0))
                c_del = int((payload.deletedIds or {}).get(k, 0))
                merged_deleted[k] = max(s_del, c_del)

            c_bank = payload.customBank or {}
            s_bank = server_ws.get("customBank") or {}
            c_ov = c_bank.get("overrides") or {}
            s_ov = s_bank.get("overrides") or {}

            m_data = _td_merge_lists(server_ws.get("data") or [], payload.data or [], merged_deleted, payload.lastSyncTs)
            m_roles = _td_merge_lists(s_bank.get("roles") or [], c_bank.get("roles") or [], merged_deleted, payload.lastSyncTs)
            m_q = _td_merge_lists(s_bank.get("questions") or [], c_bank.get("questions") or [], merged_deleted, payload.lastSyncTs)
            m_tests = _td_merge_lists(s_bank.get("tests") or [], c_bank.get("tests") or [], merged_deleted, payload.lastSyncTs)
            m_ov_roles = _td_merge_lists(s_ov.get("roles") or [], c_ov.get("roles") or [], merged_deleted, payload.lastSyncTs)
            m_ov_q = _td_merge_lists(s_ov.get("questions") or [], c_ov.get("questions") or [], merged_deleted, payload.lastSyncTs)
            m_ov_t = _td_merge_lists(s_ov.get("tests") or [], c_ov.get("tests") or [], merged_deleted, payload.lastSyncTs)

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

        _td_save_workspace(conn, merged_state, now_ms)

        # Clean HR candidates deleted in recruitment (never delete converted employees)
        del_stmts = [
            ("DELETE FROM candidates WHERE external_id=? AND converted_employee_id IS NULL", (del_id,))
            for del_id in merged_state["deletedIds"].keys()
        ]
        if del_stmts:
            exec_batch(conn, del_stmts)

        if payload.createSnapshot:
            _td_insert_snapshot(
                conn,
                merged_state,
                now_ms,
                label=payload.snapshotLabel or "Tự động sao lưu",
                device=payload.device or "Trình duyệt",
            )

        bridge_stats = _upsert_external_candidates(conn, merged_state["data"], source_system="he-thong-tuyen-dung")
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
        cutoff = _td_now_ms() - TD_SEVEN_DAYS_MS
        conn.execute("DELETE FROM recruitment_snapshots WHERE ts < ?", (cutoff,))
        conn.commit()
        rows = conn.execute("SELECT payload_json FROM recruitment_snapshots ORDER BY ts DESC").fetchall()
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
        ts_ms = int(payload.timestamp or _td_now_ms())
        state = {
            "data": payload.data or [],
            "customBank": payload.customBank or {},
            "deletedIds": payload.deletedIds or {},
        }
        snap = _td_insert_snapshot(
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


class ParseCvTextIn(BaseModel):
    text: str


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
        return _rows_to_dicts(conn.execute(sql, params).fetchall())
    finally:
        conn.close()


@app.post("/api/candidates")
def create_candidate(payload: CandidateIn):
    conn = get_conn()
    try:
        cur = conn.execute(
            """
            INSERT INTO candidates (full_name, dob, address, phone, email, position, department, source, interview_date, interviewer, status, rating, expected_salary, notes, source_system, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'manual', ?)
            """,
            (
                payload.full_name, payload.dob, payload.address, payload.phone, payload.email,
                payload.position, payload.department, payload.source, payload.interview_date,
                payload.interviewer, payload.status, payload.rating, payload.expected_salary,
                payload.notes, datetime.now().strftime("%Y-%m-%d %H:%M"),
            ),
        )
        conn.commit()
        return {"id": cur.lastrowid}
    finally:
        conn.close()


@app.put("/api/candidates/{cand_id}")
def update_candidate(cand_id: int, payload: CandidateIn):
    conn = get_conn()
    try:
        conn.execute(
            """
            UPDATE candidates SET
                full_name=?, dob=?, address=?, phone=?, email=?, position=?, department=?, source=?,
                interview_date=?, interviewer=?, status=?, rating=?, expected_salary=?, notes=?, updated_at=?
            WHERE id=?
            """,
            (
                payload.full_name, payload.dob, payload.address, payload.phone, payload.email,
                payload.position, payload.department, payload.source, payload.interview_date,
                payload.interviewer, payload.status, payload.rating, payload.expected_salary,
                payload.notes, datetime.now().strftime("%Y-%m-%d %H:%M"), cand_id,
            ),
        )
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.post("/api/candidates/{cand_id}/hire")
def hire_candidate(cand_id: int, payload: Optional[CandidateHireIn] = None):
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

        nxt = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM employees").fetchone()[0]
        code = f"ADN-{nxt:03d}"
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

        c_nxt = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM contracts").fetchone()[0]
        end_expr = "date(?, '+60 days')" if c_type == "Thử việc" else ("date(?, '+365 days')" if c_type == "XĐTH 1 năm" else "''")
        conn.execute(
            f"""
            INSERT INTO contracts (contract_no, employee_id, contract_type, signed_date, start_date, end_date, salary, status, notes)
            VALUES (?, ?, ?, ?, ?, {end_expr}, ?, 'Đang hiệu lực', 'Tạo tự động khi tiếp nhận từ Tuyển dụng')
            """,
            (f"HĐLĐ-{date.today().year}/{c_nxt:03d}", new_emp_id, c_type, join_d, join_d) + (() if end_expr == "''" else (join_d,)) + (base_sal,),
        )
        conn.execute("UPDATE candidates SET status='Đã nhận việc', converted_employee_id=? WHERE id=?", (new_emp_id, cand_id))
        conn.commit()
        return {"employee_id": new_emp_id, "code": code}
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
def list_attendance(month: str = "2026-12", department: str = ""):
    conn = get_conn()
    try:
        sql = """
            SELECT a.*, e.full_name, e.code as emp_code, e.department, e.position
            FROM attendance a JOIN employees e ON a.employee_id = e.id
            WHERE a.month = ?
        """
        params: List[Any] = [month]
        if department:
            sql += " AND e.department = ?"
            params.append(department)
        sql += " ORDER BY e.department, e.id"
        rows = _rows_to_dicts(conn.execute(sql, params).fetchall())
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
        return _rows_to_dicts(conn.execute(sql, params).fetchall())
    finally:
        conn.close()


@app.post("/api/requests")
def create_request(payload: HrRequestIn):
    conn = get_conn()
    try:
        nxt = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM hr_requests").fetchone()[0]
        rcode = f"DN-{date.today().year}-{nxt:03d}"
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
                payload.start_date, payload.end_date or payload.start_date,
                payload.duration_text, payload.days_or_hours, payload.location,
                payload.attachment_note, payload.reason, payload.approver,
                date.today().isoformat(),
            ),
        )
        conn.commit()
        return {"id": cur.lastrowid, "request_code": rcode}
    finally:
        conn.close()


@app.post("/api/requests/{req_id}/review")
def review_request(req_id: int, payload: HrRequestReviewIn):
    conn = get_conn()
    try:
        req = conn.execute("SELECT * FROM hr_requests WHERE id=?", (req_id,)).fetchone()
        if not req:
            raise HTTPException(status_code=404, detail="Không tìm thấy đơn từ")
        if payload.status not in ("Đã duyệt", "Từ chối"):
            raise HTTPException(status_code=400, detail="Trạng thái duyệt không hợp lệ")

        conn.execute(
            "UPDATE hr_requests SET status=?, reviewed_at=?, review_note=? WHERE id=?",
            (payload.status, date.today().isoformat(), payload.review_note, req_id),
        )

        if payload.status == "Đã duyệt":
            month = (req["start_date"] or date.today().isoformat())[:7]
            emp_id = req["employee_id"]
            att = conn.execute("SELECT * FROM attendance WHERE employee_id=? AND month=?", (emp_id, month)).fetchone()
            if not att:
                conn.execute("INSERT INTO attendance (employee_id, month, standard_days, actual_days) VALUES (?, ?, 26, 26)", (emp_id, month))
                att = conn.execute("SELECT * FROM attendance WHERE employee_id=? AND month=?", (emp_id, month)).fetchone()

            rtype = req["request_type"]
            val = req["days_or_hours"] or 0
            sub_low = (req["sub_type"] or "").lower()
            if rtype == "Đơn xin nghỉ phép":
                if "không lương" in sub_low:
                    conn.execute("UPDATE attendance SET unpaid_leave_days = unpaid_leave_days + ?, actual_days = MAX(0, actual_days - ?) WHERE id=?", (val, val, att["id"]))
                else:
                    conn.execute("UPDATE attendance SET paid_leave_days = paid_leave_days + ? WHERE id=?", (val, att["id"]))
            elif rtype == "Đơn xin nghỉ ốm":
                conn.execute("UPDATE attendance SET paid_leave_days = paid_leave_days + ? WHERE id=?", (val, att["id"]))
            elif rtype == "Đơn xin đi muộn/về sớm":
                conn.execute("UPDATE attendance SET late_count = late_count + 1 WHERE id=?", (att["id"],))
            elif rtype == "Đơn xin làm thêm giờ":
                conn.execute("UPDATE attendance SET ot_hours = ot_hours + ? WHERE id=?", (val, att["id"]))
            elif rtype == "Đơn giải trình chấm công":
                conn.execute("UPDATE attendance SET actual_days = MIN(standard_days, actual_days + ?) WHERE id=?", (val or 1, att["id"]))
            elif rtype == "Đơn xin nghỉ thai sản":
                conn.execute("UPDATE employees SET status='Tạm nghỉ' WHERE id=?", (emp_id,))
            elif rtype == "Đơn xin nghỉ việc":
                conn.execute("UPDATE employees SET status='Đã nghỉ việc' WHERE id=?", (emp_id,))

        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.delete("/api/requests/{req_id}")
def delete_request(req_id: int):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM hr_requests WHERE id=?", (req_id,))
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
def get_kpi_month(month: str = "2026-12", department: str = "", grade: str = ""):
    conn = get_conn()
    try:
        sql = """
            SELECT k.*, e.code as emp_code, e.position
            FROM kpi_evaluations k
            JOIN employees e ON k.employee_id = e.id
            WHERE k.month = ?
        """
        params: List[Any] = [month]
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
        records = _rows_to_dicts(conn.execute(sql, params).fetchall())

        branches: Dict[str, Dict[str, Any]] = {}
        for r in records:
            b = r["department"]
            slot = branches.setdefault(b, {"department": b, "count": 0, "ranked": 0, "sum_score": 0.0, "A": 0, "B": 0, "C": 0, "D": 0})
            slot["count"] += 1
            if not r["unranked"]:
                slot["ranked"] += 1
                slot["sum_score"] += r["total_score"]
            if r["grade"] in ("A", "B", "C", "D"):
                slot[r["grade"]] += 1

        branch_summary = []
        for b in branches.values():
            b["avg_score"] = round(b["sum_score"] / b["ranked"], 1) if b["ranked"] else 0.0
            branch_summary.append(b)

        return {
            "month": month,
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
                ) VALUES (?, ?, ?, ?, 0, 5, 10, 5, 10, 10, 10, 10, 5, 5, 0, 0, 20, 30, 20, 70, 'C', '')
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
        existing_emps = conn.execute("SELECT id, code, full_name FROM employees").fetchall()
        emp_id_by_name = {r["full_name"]: r["id"] for r in existing_emps}
        used_codes = {str(r["code"]).strip().upper() for r in existing_emps if r["code"]}
        next_num = max((int(r["id"]) for r in existing_emps), default=0) + 1

        new_emp_stmts: List[tuple] = []
        pending_new_names: set = set()
        for b in blocks:
            m = b["month"]
            for r in b["records"]:
                canon = NAME_ALIASES.get(r["employee_name"], r["employee_name"])
                if canon not in emp_id_by_name and canon not in pending_new_names:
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
                    pending_new_names.add(canon)

        if new_emp_stmts:
            exec_batch(conn, new_emp_stmts)
            emp_id_by_name = {
                r["full_name"]: r["id"]
                for r in conn.execute("SELECT id, full_name FROM employees").fetchall()
            }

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
                canon = NAME_ALIASES.get(r["employee_name"], r["employee_name"])
                emp_id = emp_id_by_name[canon]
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
        conn.commit()
        return {"imported": len(kpi_stmts), "months": months_imported}
    finally:
        conn.close()


@app.get("/api/kpi/export-csv")
def export_kpi_csv(month: str = "2026-12"):
    conn = get_conn()
    try:
        rows = _rows_to_dicts(conn.execute("SELECT * FROM kpi_evaluations WHERE month=? ORDER BY id ASC", (month,)).fetchall())
        if not rows:
            raise HTTPException(status_code=404, detail="Không có dữ liệu KPI cho tháng này")
        csv_text = export_kpi_csv_text(month, rows)
        return PlainTextResponse(
            content="\ufeff" + csv_text,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="KPI_{month}_PKD_Auto_Dong_Nam.csv"'},
        )
    finally:
        conn.close()


@app.get("/api/kpi/template-csv")
def export_kpi_template_csv(month: str = "2026-12"):
    sample_cols = [
        {"employee_name": "Nhân viên 1", "department": "CN Mê Linh", "c1_sales": 0, "c2_care": 0, "c3_info": 0, "c4_hot": 0, "c5_mkt_daily": 0, "c6_mkt_system": 0, "c7_delivery": 0, "c8_late": 10, "c9_absence": 5, "c10_teamwork": 5, "business_score": 0, "mkt_score": 0, "discipline_score": 20, "total_score": 20, "grade": "D", "unranked": 0, "comment": ""},
    ]
    csv_text = export_kpi_csv_text(month, sample_cols)
    return PlainTextResponse(
        content="\ufeff" + csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="Mau_KPI_{month}_PKD_Auto_Dong_Nam.csv"'},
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
        return _rows_to_dicts(conn.execute(sql, params).fetchall())
    finally:
        conn.close()


@app.post("/api/rewards")
def create_reward(payload: RewardDisciplineIn):
    conn = get_conn()
    try:
        dno = payload.decision_no
        if not dno:
            nxt = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM rewards_discipline").fetchone()[0]
            prefix = "KT" if payload.category == "Khen thưởng" else "KL"
            dno = f"QĐ-{prefix}-{date.today().year}/{nxt:02d}"
        cur = conn.execute(
            """
            INSERT INTO rewards_discipline (decision_no, employee_id, category, action_type, month, decision_date, amount, reason, approver)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (dno, payload.employee_id, payload.category, payload.action_type, payload.month, payload.decision_date, payload.amount, payload.reason, payload.approver),
        )
        conn.commit()
        return {"id": cur.lastrowid, "decision_no": dno}
    finally:
        conn.close()


@app.delete("/api/rewards/{rd_id}")
def delete_reward(rd_id: int):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM rewards_discipline WHERE id=?", (rd_id,))
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- Payroll ----------

@app.get("/api/payroll")
def get_payroll(month: str = "2026-12", department: str = ""):
    conn = get_conn()
    try:
        sql = """
            SELECT p.*, e.full_name, e.code as emp_code, e.department, e.position, e.bank_account, e.bank_name
            FROM payroll p JOIN employees e ON p.employee_id = e.id
            WHERE p.month = ?
        """
        params: List[Any] = [month]
        if department:
            sql += " AND e.department = ?"
            params.append(department)
        sql += " ORDER BY e.department, p.net_salary DESC"
        rows = _rows_to_dicts(conn.execute(sql, params).fetchall())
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
        return {"month": month, "rows": rows, "totals": totals}
    finally:
        conn.close()


@app.post("/api/payroll/calculate")
def recalc_payroll(payload: PayrollCalcIn):
    conn = get_conn()
    try:
        bmap = {"A": payload.bonus_a, "B": payload.bonus_b, "C": payload.bonus_c, "D": payload.bonus_d}
        cnt = calculate_payroll_for_month(conn, payload.month, bmap)
        return {"calculated": cnt, "month": payload.month}
    finally:
        conn.close()


@app.post("/api/payroll/status")
def set_payroll_status(payload: PayrollStatusIn):
    conn = get_conn()
    try:
        conn.execute("UPDATE payroll SET status=? WHERE month=?", (payload.status, payload.month))
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.get("/api/payroll/export-csv")
def export_payroll_csv(month: str = "2026-12"):
    conn = get_conn()
    try:
        rows = _rows_to_dicts(conn.execute(
            """
            SELECT e.code, e.full_name, e.department, e.position, p.base_salary, p.allowance,
                   p.standard_days, p.actual_days, p.ot_hours, p.ot_pay, p.kpi_grade, p.kpi_score,
                   p.kpi_bonus, p.reward_amount, p.penalty_amount, p.bhxh_deduction, p.net_salary, p.status
            FROM payroll p JOIN employees e ON p.employee_id = e.id
            WHERE p.month = ?
            ORDER BY e.department, e.id
            """,
            (month,),
        ).fetchall())
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["Mã NV", "Họ tên", "Chi nhánh/BP", "Chức danh", "Lương cơ bản", "Phụ cấp", "Công chuẩn", "Công thực tế", "Giờ OT", "Tiền OT", "Hạng KPI", "Điểm KPI", "Thưởng KPI", "Khen thưởng", "Kỷ luật/Phạt", "Trừ BHXH (10.5%)", "Thực lĩnh", "Trạng thái"])
        for r in rows:
            w.writerow([r["code"], r["full_name"], r["department"], r["position"], r["base_salary"], r["allowance"], r["standard_days"], r["actual_days"], r["ot_hours"], r["ot_pay"], r["kpi_grade"], r["kpi_score"], r["kpi_bonus"], r["reward_amount"], r["penalty_amount"], r["bhxh_deduction"], r["net_salary"], r["status"]])
        return PlainTextResponse(
            content="\ufeff" + buf.getvalue(),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="Bang_Luong_{month}.csv"'},
        )
    finally:
        conn.close()


# ---------- Reports ----------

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
                           SUM(CASE WHEN k.grade='A' THEN 1 ELSE 0 END) as count_a,
                           SUM(CASE WHEN k.grade='B' THEN 1 ELSE 0 END) as count_b,
                           SUM(CASE WHEN k.grade='C' THEN 1 ELSE 0 END) as count_c,
                           SUM(CASE WHEN k.grade='D' THEN 1 ELSE 0 END) as count_d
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
        dept_hr = _rows_to_dicts(c_dept.fetchall())
        payroll_by_month = _rows_to_dicts(c_pbm.fetchall())
        payroll_by_dept = _rows_to_dicts(c_pbd.fetchall())
        annual_kpi = _rows_to_dicts(c_akpi.fetchall())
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
        bhxh_summary = _rows_to_dicts(c_bhxh.fetchall())

        return {
            "dept_hr": dept_hr,
            "payroll_by_month": payroll_by_month,
            "payroll_by_dept": payroll_by_dept,
            "annual_kpi": annual_kpi,
            "bhxh_summary": bhxh_summary,
        }
    finally:
        conn.close()
