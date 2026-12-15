import json
import re
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.db import DEFAULT_COMPANY_ID, exec_batch

TD_SEVEN_DAYS_MS = 7 * 24 * 60 * 60 * 1000


def rows_to_dicts(rows: Any) -> List[Dict[str, Any]]:
    return [dict(r) for r in rows]


def _split_days_by_month(start_str: str, end_str: str, total_days: float) -> List[Tuple[str, float]]:
    """Split day-based request duration across month boundaries when start/end span months."""
    fallback_month = (start_str or date.today().isoformat())[:7]
    if total_days <= 0:
        return [(fallback_month, 0.0)]
    try:
        d1 = datetime.strptime(start_str[:10], "%Y-%m-%d").date()
        d2 = datetime.strptime((end_str or start_str)[:10], "%Y-%m-%d").date()
    except ValueError:
        return [(fallback_month, float(total_days))]

    if d2 < d1 or d1.strftime("%Y-%m") == d2.strftime("%Y-%m"):
        return [(d1.strftime("%Y-%m"), float(total_days))]

    counts: Dict[str, int] = {}
    cur = d1
    span_days = 0
    while cur <= d2 and span_days < 366:
        mk = cur.strftime("%Y-%m")
        counts[mk] = counts.get(mk, 0) + 1
        cur += timedelta(days=1)
        span_days += 1

    if not counts or span_days == 0:
        return [(fallback_month, float(total_days))]

    out: List[Tuple[str, float]] = []
    remaining = float(total_days)
    items = list(counts.items())
    for idx, (mk, cnt) in enumerate(items):
        if idx == len(items) - 1:
            part = round(remaining, 2)
        else:
            part = round(float(total_days) * (cnt / span_days), 2)
            remaining -= part
        if part > 0:
            out.append((mk, part))
    return out or [(fallback_month, float(total_days))]


def apply_approved_request_to_attendance(conn: Any, req_row: Any) -> str:
    """Apply an approved HR request to attendance/employee status and return rollback metadata JSON."""
    req = dict(req_row)
    cid = int(req.get("company_id") or DEFAULT_COMPANY_ID)
    emp_id = req["employee_id"]
    rtype = req["request_type"]
    val = float(req.get("days_or_hours") or 0)
    sub_low = str(req.get("sub_type") or "").lower()
    start_str = str(req.get("start_date") or date.today().isoformat())
    end_str = str(req.get("end_date") or start_str)

    applied: Dict[str, Any] = {"months": [], "employee_status_prev": None}

    if rtype in ("Đơn xin nghỉ thai sản", "Đơn xin nghỉ việc"):
        emp = conn.execute("SELECT status FROM employees WHERE id=? AND company_id=?", (emp_id, cid)).fetchone()
        if emp:
            applied["employee_status_prev"] = emp["status"]
        new_emp_status = "Tạm nghỉ" if rtype == "Đơn xin nghỉ thai sản" else "Đã nghỉ việc"
        conn.execute("UPDATE employees SET status=? WHERE id=? AND company_id=?", (new_emp_status, emp_id, cid))
        return json.dumps(applied, ensure_ascii=False)

    is_day_split = rtype in ("Đơn xin nghỉ phép", "Đơn xin nghỉ ốm", "Đơn giải trình chấm công")
    month_parts = _split_days_by_month(start_str, end_str, val) if is_day_split else [(start_str[:7], val)]

    for month, part_val in month_parts:
        att = conn.execute(
            "SELECT * FROM attendance WHERE company_id=? AND employee_id=? AND month=?",
            (cid, emp_id, month),
        ).fetchone()
        if not att:
            conn.execute(
                "INSERT INTO attendance (company_id, employee_id, month, standard_days, actual_days) VALUES (?, ?, ?, 26, 26)",
                (cid, emp_id, month),
            )
            att = conn.execute(
                "SELECT * FROM attendance WHERE company_id=? AND employee_id=? AND month=?",
                (cid, emp_id, month),
            ).fetchone()

        att_id = att["id"]
        delta: Dict[str, Any] = {"month": month, "attendance_id": att_id}

        if rtype == "Đơn xin nghỉ phép":
            if "không lương" in sub_low:
                prev_act = float(att["actual_days"] or 0)
                new_act = max(0.0, prev_act - part_val)
                act_delta = new_act - prev_act
                conn.execute(
                    "UPDATE attendance SET unpaid_leave_days = unpaid_leave_days + ?, actual_days = ? WHERE id=? AND company_id=?",
                    (part_val, new_act, att_id, cid),
                )
                delta["unpaid_leave_days"] = part_val
                delta["actual_days"] = act_delta
            else:
                conn.execute(
                    "UPDATE attendance SET paid_leave_days = paid_leave_days + ? WHERE id=? AND company_id=?",
                    (part_val, att_id, cid),
                )
                delta["paid_leave_days"] = part_val
        elif rtype == "Đơn xin nghỉ ốm":
            conn.execute(
                "UPDATE attendance SET paid_leave_days = paid_leave_days + ? WHERE id=? AND company_id=?",
                (part_val, att_id, cid),
            )
            delta["paid_leave_days"] = part_val
        elif rtype == "Đơn xin đi muộn/về sớm":
            note_tag = f"[Duyệt {req.get('sub_type') or 'đi muộn/về sớm'} {start_str}]"
            cur_notes = str(att["notes"] or "").strip()
            if note_tag not in cur_notes:
                merged_notes = f"{cur_notes}; {note_tag}".strip("; ")
                conn.execute("UPDATE attendance SET notes=? WHERE id=? AND company_id=?", (merged_notes, att_id, cid))
        elif rtype == "Đơn xin làm thêm giờ":
            conn.execute(
                "UPDATE attendance SET ot_hours = ot_hours + ? WHERE id=? AND company_id=?",
                (part_val, att_id, cid),
            )
            delta["ot_hours"] = part_val
        elif rtype == "Đơn giải trình chấm công":
            add_v = part_val or 1.0
            prev_act = float(att["actual_days"] or 0)
            std_d = float(att["standard_days"] or 26)
            new_act = min(std_d, prev_act + add_v)
            act_delta = new_act - prev_act
            if act_delta != 0:
                conn.execute("UPDATE attendance SET actual_days = ? WHERE id=? AND company_id=?", (new_act, att_id, cid))
                delta["actual_days"] = act_delta

        applied["months"].append(delta)

    return json.dumps(applied, ensure_ascii=False)


def rollback_request_from_attendance(conn: Any, req_row: Any) -> None:
    """Reverse attendance or employee-status changes previously applied by an approved HR request."""
    req = dict(req_row)
    cid = int(req.get("company_id") or DEFAULT_COMPANY_ID)
    raw = str(req.get("applied_attendance_json") or "").strip()
    if not raw:
        return
    try:
        applied = json.loads(raw)
    except Exception:
        return

    emp_id = req["employee_id"]
    prev_status = applied.get("employee_status_prev")
    if prev_status:
        conn.execute("UPDATE employees SET status=? WHERE id=? AND company_id=?", (prev_status, emp_id, cid))

    for d in applied.get("months") or []:
        month = d.get("month")
        if not month:
            continue
        att = conn.execute(
            "SELECT * FROM attendance WHERE company_id=? AND employee_id=? AND month=?",
            (cid, emp_id, month),
        ).fetchone()
        if not att:
            continue
        att_id = att["id"]
        if d.get("unpaid_leave_days"):
            conn.execute(
                "UPDATE attendance SET unpaid_leave_days = MAX(0, unpaid_leave_days - ?) WHERE id=? AND company_id=?",
                (float(d["unpaid_leave_days"]), att_id, cid),
            )
        if d.get("paid_leave_days"):
            conn.execute(
                "UPDATE attendance SET paid_leave_days = MAX(0, paid_leave_days - ?) WHERE id=? AND company_id=?",
                (float(d["paid_leave_days"]), att_id, cid),
            )
        if d.get("ot_hours"):
            conn.execute(
                "UPDATE attendance SET ot_hours = MAX(0, ot_hours - ?) WHERE id=? AND company_id=?",
                (float(d["ot_hours"]), att_id, cid),
            )
        if d.get("actual_days"):
            conn.execute(
                "UPDATE attendance SET actual_days = MAX(0, actual_days - ?) WHERE id=? AND company_id=?",
                (float(d["actual_days"]), att_id, cid),
            )


def read_recruitment_firebase_config(recruitment_dir: Path) -> Dict[str, str]:
    endpoint = ""
    workspace = "cong-ty-cua-ban"
    cfg_path = recruitment_dir / "config.js"
    if cfg_path.exists():
        txt = cfg_path.read_text(encoding="utf-8", errors="ignore")
        m_ep = re.search(r'cloudEndpoint\s*:\s*["\']([^"\']*)["\']', txt)
        m_ws = re.search(r'workspaceId\s*:\s*["\']([^"\']+)["\']', txt)
        if m_ep:
            endpoint = m_ep.group(1).strip().rstrip("/")
        if m_ws:
            workspace = m_ws.group(1).strip()
    return {"endpoint": endpoint, "workspace": workspace}


def infer_department_from_position(pos: str, addr: str = "", company_id: int = DEFAULT_COMPANY_ID) -> str:
    txt = f"{pos} {addr}".lower()
    if "hotline" in txt or "tổng đài" in txt or "cskh" in txt:
        return "BP Hotline"
    if "hcns" in txt or "nhân sự" in txt or "hành chính" in txt:
        return "Phòng HCNS"
    if "kế toán" in txt or "tài chính" in txt:
        return "Phòng Kế toán"
    if "marketing" in txt or "mkt" in txt or "truyền thông" in txt:
        return "Phòng Marketing"
    if int(company_id) == DEFAULT_COMPANY_ID:
        if "mê linh" in txt:
            return "CN Mê Linh"
        if "thanh trì" in txt:
            return "CN Thanh Trì"
        if "chương mỹ" in txt:
            return "CN Chương Mỹ"
        if "nam định" in txt:
            return "CN Nam Định"
        return "CN Mê Linh"
    if "kinh doanh" in txt or "sales" in txt or "bán hàng" in txt:
        return "Phòng Kinh doanh"
    return "Phòng chuyên môn"


def map_external_stage(stage: str) -> str:
    s = (stage or "").strip()
    low = s.lower()
    if "trúng tuyển" in low or low == "đạt":
        return "Trúng tuyển"
    if "cân nhắc" in low:
        return "Cân nhắc thêm"
    if "từ chối" in low or "không đạt" in low or "không đến" in low:
        return s or "Không đạt"
    if "hẹn phỏng vấn" in low or "mời phỏng vấn" in low:
        return "Hẹn phỏng vấn"
    if "đã nhận việc" in low:
        return "Đã nhận việc"
    return "Đang đánh giá"


_NOTIFY_EXTERNAL_STAGES = (
    "Hẹn phỏng vấn",
    "Mời phỏng vấn",
    "Trúng tuyển",
    "Đạt phỏng vấn",
    "Không đạt",
    "Từ chối",
    "Không đến phỏng vấn",
)


def upsert_external_candidates(
    conn: Any,
    items: List[Dict[str, Any]],
    source_system: str = "he-thong-tuyen-dung",
    email_events_out: Optional[List[Dict[str, Any]]] = None,
    company_id: int = DEFAULT_COMPANY_ID,
) -> Dict[str, Any]:
    cid = int(company_id)
    created = 0
    updated = 0
    cand_rows = conn.execute(
        "SELECT id, external_id, phone, full_name, email, status, converted_employee_id FROM candidates WHERE company_id=?",
        (cid,),
    ).fetchall()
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
        stage = map_external_stage(str(item.get("stage") or item.get("status") or ""))
        education = str(item.get("education") or "").strip()
        experience = str(item.get("experience") or "").strip()
        note_parts = [str(item.get("note") or "").strip(), str(item.get("reason") or "").strip()]
        notes = " | ".join([p for p in note_parts if p])
        email = str(item.get("email") or "").strip()
        if not email and notes:
            m_mail = re.search(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", notes)
            if m_mail:
                email = m_mail.group(0).strip()
        total_score = str(item.get("totalScore") or "").strip()
        rating_val = 0
        try:
            num_score = float(str(total_score).split("/")[0])
            rating_val = min(5, max(0, round(num_score / 20))) if num_score > 5 else min(5, max(0, round(num_score)))
        except (ValueError, IndexError):
            rating_val = 0
        updated_at = str(item.get("updatedAt") or datetime.now().strftime("%Y-%m-%d %H:%M")).strip()
        dept = str(item.get("department") or "").strip() or infer_department_from_position(position, address, company_id=cid)

        existing = by_ext_id.get(ext_id) if ext_id else None
        if not existing and phone:
            existing = by_phone_name.get((phone, name.lower()))

        if existing:
            resolved_email = email or str(existing["email"] or "").strip()
            if existing["converted_employee_id"]:
                stmts.append((
                    """
                    UPDATE candidates SET
                        external_id=COALESCE(external_id, ?),
                        email=CASE WHEN ? != '' THEN ? ELSE email END,
                        status='Đã nhận việc',
                        score_summary=CASE WHEN ? != '' THEN ? ELSE score_summary END,
                        rating=CASE WHEN ? > 0 THEN ? ELSE rating END,
                        updated_at=?
                    WHERE id=? AND company_id=?
                    """,
                    (ext_id or None, email, email, total_score, total_score, rating_val, rating_val, updated_at, existing["id"], cid),
                ))
            else:
                old_stage = str(existing["status"] or "").strip()
                stmts.append((
                    """
                    UPDATE candidates SET
                        external_id=COALESCE(external_id, ?),
                        full_name=?, dob=?, address=?, phone=?,
                        email=CASE WHEN ? != '' THEN ? ELSE email END,
                        education=CASE WHEN ? != '' THEN ? ELSE education END,
                        experience=CASE WHEN ? != '' THEN ? ELSE experience END,
                        position=?, source=?, interviewer=?, status=?, rating=?, score_summary=?,
                        notes=?, source_system=?, updated_at=?
                    WHERE id=? AND company_id=?
                    """,
                    (
                        ext_id or None, name, dob, address, phone, email, email,
                        education, education, experience, experience, position,
                        channel, interviewer, stage, rating_val, total_score,
                        notes, source_system, updated_at, existing["id"], cid,
                    ),
                ))
                if email_events_out is not None and stage != old_stage and stage in _NOTIFY_EXTERNAL_STAGES and "@" in resolved_email:
                    email_events_out.append({
                        "candidate_id": existing["id"],
                        "full_name": name,
                        "email": resolved_email,
                        "position": position,
                        "department": dept,
                        "status": stage,
                    })
            updated += 1
        else:
            stmts.append((
                """
                INSERT INTO candidates (
                    company_id, external_id, full_name, dob, address, phone, email, education, experience, position,
                    department, source, interview_date, interviewer, status,
                    rating, score_summary, expected_salary, notes, source_system, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, ?, 9000000, ?, ?, ?)
                """,
                (
                    cid, ext_id or None, name, dob, address, phone, email, education, experience, position,
                    dept, channel, interviewer, stage, rating_val, total_score,
                    notes, source_system, updated_at,
                ),
            ))
            if email_events_out is not None and stage in _NOTIFY_EXTERNAL_STAGES and "@" in email:
                email_events_out.append({
                    "candidate_id": ext_id or name,
                    "full_name": name,
                    "email": email,
                    "position": position,
                    "department": dept,
                    "status": stage,
                })
            created += 1

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    stmts.append((
        "INSERT INTO sync_meta (company_id, key, value) VALUES (?, 'recruitment_last_sync', ?) "
        "ON CONFLICT(company_id, key) DO UPDATE SET value=excluded.value",
        (cid, now_str),
    ))
    exec_batch(conn, stmts)
    conn.commit()
    return {"created": created, "updated": updated, "synced_at": now_str}


def td_now_ms() -> int:
    return int(time.time() * 1000)


def _hr_status_to_td_stage(status: str) -> str:
    s = (status or "").strip()
    low = s.lower()
    if "đã nhận việc" in low:
        return "Đã nhận việc"
    if "trúng tuyển" in low or "đạt phỏng vấn" in low or low == "đạt":
        return "Trúng tuyển"
    if "hẹn phỏng vấn" in low or "mời phỏng vấn" in low:
        return "Hẹn phỏng vấn"
    if "cân nhắc" in low:
        return "Cân nhắc thêm"
    if "không đến" in low:
        return "Không đến phỏng vấn"
    if "từ chối" in low:
        return "Từ chối nhận việc"
    if "không đạt" in low or "loại" in low:
        return "Không đạt"
    return "Đang đánh giá"


def _build_td_payload_from_hr_candidate(
    cand: Dict[str, Any],
    ext_id: str,
    existing_payload: Optional[Dict[str, Any]] = None,
    now_ms: Optional[int] = None,
) -> Dict[str, Any]:
    ts_now = int(now_ms or td_now_ms())
    base = dict(existing_payload) if isinstance(existing_payload, dict) else {}
    stage = _hr_status_to_td_stage(str(cand.get("status") or ""))
    if cand.get("converted_employee_id"):
        stage = "Đã nhận việc"

    notes = str(cand.get("notes") or "").strip()
    existing_reason = str(base.get("reason") or "").strip()
    if existing_reason and notes.endswith(f"| {existing_reason}"):
        notes = notes[: -(len(existing_reason) + 2)].strip()

    base.update({
        "id": ext_id,
        "name": str(cand.get("full_name") or base.get("name") or "").strip(),
        "dob": str(cand.get("dob") or ""),
        "address": str(cand.get("address") or ""),
        "phone": str(cand.get("phone") or ""),
        "email": str(cand.get("email") or ""),
        "education": str(cand.get("education") or ""),
        "experience": str(cand.get("experience") or ""),
        "position": str(cand.get("position") or base.get("position") or "Nhân viên Kinh doanh").strip(),
        "department": str(cand.get("department") or base.get("department") or "").strip(),
        "interviewer": str(cand.get("interviewer") or ""),
        "channel": str(cand.get("source") or base.get("channel") or "Web Quản trị").strip(),
        "stage": stage,
        "note": notes,
        "updatedAtTs": ts_now,
        "updatedAt": datetime.fromtimestamp(ts_now / 1000).strftime("%d/%m/%Y %H:%M"),
    })
    base.setdefault("scores", {"attitude": "", "test": "", "exp": "", "fit": ""})
    base.setdefault("totalScore", str(cand.get("score_summary") or ""))
    base.setdefault("testEvaluations", {})
    base.setdefault("questionNotes", {})
    base.setdefault("rjpDone", False)
    base.setdefault("refSummary", "")
    base.setdefault("reason", existing_reason)
    return base


def sync_hr_candidate_to_workspace(
    conn: Any,
    cand_row: Any,
    company_id: int = DEFAULT_COMPANY_ID,
) -> str:
    """Mirror a candidate created/updated/hired in Web Quản trị directly into Web Tuyển dụng."""
    cid = int(company_id)
    cand = dict(cand_row)
    cand_id = cand.get("id")
    ext_id = str(cand.get("external_id") or "").strip()
    if not ext_id:
        ext_id = f"HR-{cand_id}" if cand_id is not None else f"HR-{td_now_ms()}"
        if cand_id is not None:
            conn.execute(
                "UPDATE candidates SET external_id=? WHERE id=? AND company_id=?",
                (ext_id, cand_id, cid),
            )

    existing_td = conn.execute(
        "SELECT payload_json FROM recruitment_candidates WHERE company_id=? AND id=?",
        (cid, ext_id),
    ).fetchone()
    existing_payload = None
    if existing_td and existing_td["payload_json"]:
        try:
            existing_payload = json.loads(existing_td["payload_json"])
        except Exception:
            existing_payload = None

    now_ms = td_now_ms()
    payload = _build_td_payload_from_hr_candidate(cand, ext_id, existing_payload, now_ms=now_ms)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    exec_batch(
        conn,
        [
            (
                "INSERT INTO recruitment_candidates (company_id, id, payload_json, updated_at_ts) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(company_id, id) DO UPDATE SET payload_json=excluded.payload_json, updated_at_ts=excluded.updated_at_ts",
                (cid, ext_id, json.dumps(payload, ensure_ascii=False), now_ms),
            ),
            ("DELETE FROM recruitment_deleted WHERE company_id=? AND id=?", (cid, ext_id)),
            (
                "INSERT INTO sync_meta (company_id, key, value) VALUES (?, 'recruitment_last_sync', ?) "
                "ON CONFLICT(company_id, key) DO UPDATE SET value=excluded.value",
                (cid, now_str),
            ),
        ],
    )
    return ext_id


def delete_hr_candidate_from_workspace(
    conn: Any,
    external_id: str,
    company_id: int = DEFAULT_COMPANY_ID,
) -> None:
    """Remove a candidate deleted in Web Quản trị from Web Tuyển dụng and record a tombstone so it won't resurrect."""
    cid = int(company_id)
    ext_id = str(external_id or "").strip()
    if not ext_id:
        return
    now_ms = td_now_ms()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    exec_batch(
        conn,
        [
            ("DELETE FROM recruitment_candidates WHERE company_id=? AND id=?", (cid, ext_id)),
            (
                "INSERT INTO recruitment_deleted (company_id, id, deleted_ts) VALUES (?, ?, ?) "
                "ON CONFLICT(company_id, id) DO UPDATE SET deleted_ts=excluded.deleted_ts",
                (cid, ext_id, now_ms),
            ),
            (
                "INSERT INTO sync_meta (company_id, key, value) VALUES (?, 'recruitment_last_sync', ?) "
                "ON CONFLICT(company_id, key) DO UPDATE SET value=excluded.value",
                (cid, now_str),
            ),
        ],
    )


def backfill_hr_candidates_into_workspace(
    conn: Any,
    company_id: int = DEFAULT_COMPANY_ID,
) -> int:
    """Ensure any candidate present in HR (`candidates`) is also mirrored into Web Tuyển dụng (`recruitment_candidates`)."""
    cid = int(company_id)
    c_hr, c_td, c_del = exec_batch(
        conn,
        [
            ("SELECT * FROM candidates WHERE company_id=? ORDER BY id ASC", (cid,)),
            ("SELECT id FROM recruitment_candidates WHERE company_id=?", (cid,)),
            ("SELECT id, deleted_ts FROM recruitment_deleted WHERE company_id=?", (cid,)),
        ],
    )
    hr_rows = [dict(r) for r in c_hr.fetchall()]
    if not hr_rows:
        return 0
    td_ids = {str(r["id"]) for r in c_td.fetchall()}
    del_ids = {str(r["id"]) for r in c_del.fetchall()}

    now_ms = td_now_ms()
    stmts: List[tuple] = []
    mirrored = 0
    for idx, cand in enumerate(hr_rows):
        ext_id = str(cand.get("external_id") or "").strip()
        if not ext_id:
            ext_id = f"HR-{cand['id']}"
            stmts.append(("UPDATE candidates SET external_id=? WHERE id=? AND company_id=?", (ext_id, cand["id"], cid)))
        if ext_id in td_ids or ext_id in del_ids:
            continue
        payload = _build_td_payload_from_hr_candidate(cand, ext_id, None, now_ms=now_ms + idx)
        stmts.append((
            "INSERT INTO recruitment_candidates (company_id, id, payload_json, updated_at_ts) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(company_id, id) DO UPDATE SET payload_json=excluded.payload_json, updated_at_ts=excluded.updated_at_ts",
            (cid, ext_id, json.dumps(payload, ensure_ascii=False), now_ms + idx),
        ))
        mirrored += 1

    if stmts:
        exec_batch(conn, stmts)
    return mirrored


def td_prune_deleted(deleted_map: Dict[str, Any], now_ms: int) -> Dict[str, int]:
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


def td_rec_id(item: Dict[str, Any]) -> str:
    return str(item.get("id") or item.get("key") or "").strip()


def td_read_workspace(
    conn: Any,
    now_ms: Optional[int] = None,
    company_id: int = DEFAULT_COMPANY_ID,
) -> Dict[str, Any]:
    cid = int(company_id)
    ts_now = now_ms or td_now_ms()
    cutoff = ts_now - TD_SEVEN_DAYS_MS
    _, c_del, c_cand, c_bank, c_pin = exec_batch(
        conn,
        [
            ("DELETE FROM recruitment_deleted WHERE company_id=? AND deleted_ts < ?", (cid, cutoff)),
            ("SELECT id, deleted_ts FROM recruitment_deleted WHERE company_id=?", (cid,)),
            ("SELECT id, payload_json, updated_at_ts FROM recruitment_candidates WHERE company_id=? ORDER BY rowid ASC", (cid,)),
            ("SELECT key, payload_json, updated_at_ts FROM recruitment_bank WHERE company_id=? ORDER BY rowid ASC", (cid,)),
            ("SELECT value FROM recruitment_settings WHERE company_id=? AND key='pin_hash'", (cid,)),
        ],
    )

    deleted_ids = {r["id"]: int(r["deleted_ts"] or 0) for r in c_del.fetchall()}

    data: List[Dict[str, Any]] = []
    for r in c_cand.fetchall():
        try:
            obj = json.loads(r["payload_json"])
        except Exception:
            continue
        rid = td_rec_id(obj) or r["id"]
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
    prefix_targets = {
        "role:": custom_bank["roles"],
        "question:": custom_bank["questions"],
        "test:": custom_bank["tests"],
        "ov_role:": custom_bank["overrides"]["roles"],
        "ov_question:": custom_bank["overrides"]["questions"],
        "ov_test:": custom_bank["overrides"]["tests"],
    }
    for r in c_bank.fetchall():
        raw_key = r["key"]
        try:
            obj = json.loads(r["payload_json"])
        except Exception:
            continue
        upd = int(obj.get("updatedAtTs") or r["updated_at_ts"] or 0)
        rid = td_rec_id(obj) or raw_key.split(":", 1)[-1]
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


def td_merge_lists(
    server_list: List[Dict[str, Any]],
    client_list: List[Dict[str, Any]],
    merged_deleted: Dict[str, int],
    last_sync_ts: int,
) -> Dict[str, Any]:
    s_map = {td_rec_id(x): x for x in server_list if isinstance(x, dict) and td_rec_id(x)}
    c_map = {td_rec_id(x): x for x in client_list if isinstance(x, dict) and td_rec_id(x)}
    ordered_ids: List[str] = list(s_map.keys())
    for cid_key in c_map.keys():
        if cid_key not in s_map:
            ordered_ids.append(cid_key)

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


def td_save_workspace(
    conn: Any,
    state: Dict[str, Any],
    now_ms: int,
    company_id: int = DEFAULT_COMPANY_ID,
) -> None:
    """Differential sync update scoped to a company — batch reads and write only added, modified, or removed rows."""
    cid = int(company_id)
    c_cands, c_bank, c_del = exec_batch(
        conn,
        [
            ("SELECT id, payload_json, updated_at_ts FROM recruitment_candidates WHERE company_id=?", (cid,)),
            ("SELECT key, payload_json, updated_at_ts FROM recruitment_bank WHERE company_id=?", (cid,)),
            ("SELECT id, deleted_ts FROM recruitment_deleted WHERE company_id=?", (cid,)),
        ],
    )
    existing_cands = {r["id"]: (r["payload_json"], int(r["updated_at_ts"] or 0)) for r in c_cands.fetchall()}
    existing_bank = {r["key"]: (r["payload_json"], int(r["updated_at_ts"] or 0)) for r in c_bank.fetchall()}
    existing_del = {r["id"]: int(r["deleted_ts"] or 0) for r in c_del.fetchall()}

    stmts: List[tuple] = []
    keep_cands = set()
    for item in state.get("data") or []:
        rid = td_rec_id(item)
        if not rid:
            continue
        keep_cands.add(rid)
        upd = int(item.get("updatedAtTs") or now_ms)
        pjson = json.dumps(item, ensure_ascii=False)
        if existing_cands.get(rid) != (pjson, upd):
            stmts.append((
                "INSERT INTO recruitment_candidates (company_id, id, payload_json, updated_at_ts) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(company_id, id) DO UPDATE SET payload_json=excluded.payload_json, updated_at_ts=excluded.updated_at_ts",
                (cid, rid, pjson, upd),
            ))
    for stale_id in existing_cands.keys() - keep_cands:
        stmts.append(("DELETE FROM recruitment_candidates WHERE company_id=? AND id=?", (cid, stale_id)))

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
    keep_bank = set()
    for prefix, items in sections:
        for item in items:
            if not isinstance(item, dict):
                continue
            rid = td_rec_id(item)
            if not rid:
                continue
            full_key = f"{prefix}{rid}"
            keep_bank.add(full_key)
            upd = int(item.get("updatedAtTs") or now_ms)
            pjson = json.dumps(item, ensure_ascii=False)
            if existing_bank.get(full_key) != (pjson, upd):
                stmts.append((
                    "INSERT INTO recruitment_bank (company_id, key, payload_json, updated_at_ts) VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(company_id, key) DO UPDATE SET payload_json=excluded.payload_json, updated_at_ts=excluded.updated_at_ts",
                    (cid, full_key, pjson, upd),
                ))
    for stale_key in existing_bank.keys() - keep_bank:
        stmts.append(("DELETE FROM recruitment_bank WHERE company_id=? AND key=?", (cid, stale_key)))

    keep_del = set()
    for del_id, del_ts in (state.get("deletedIds") or {}).items():
        did = str(del_id)
        dts = int(del_ts or 0)
        keep_del.add(did)
        if existing_del.get(did) != dts:
            stmts.append((
                "INSERT INTO recruitment_deleted (company_id, id, deleted_ts) VALUES (?, ?, ?) "
                "ON CONFLICT(company_id, id) DO UPDATE SET deleted_ts=excluded.deleted_ts",
                (cid, did, dts),
            ))
    for stale_del in existing_del.keys() - keep_del:
        stmts.append(("DELETE FROM recruitment_deleted WHERE company_id=? AND id=?", (cid, stale_del)))

    if stmts:
        exec_batch(conn, stmts)


def td_insert_snapshot(
    conn: Any,
    state: Dict[str, Any],
    ts_ms: int,
    label: str = "Tự động sao lưu",
    device: str = "Trình duyệt",
    saved_at: str = "",
    company_id: int = DEFAULT_COMPANY_ID,
) -> Dict[str, Any]:
    cid = int(company_id)
    cutoff = ts_ms - TD_SEVEN_DAYS_MS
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
    exec_batch(
        conn,
        [
            ("DELETE FROM recruitment_snapshots WHERE company_id=? AND ts < ?", (cid, cutoff)),
            (
                """
                INSERT OR REPLACE INTO recruitment_snapshots (company_id, id, ts, label, device, count, payload_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (cid, snap_id, ts_ms, snap_payload["label"], snap_payload["device"], len(data), json.dumps(snap_payload, ensure_ascii=False)),
            ),
            (
                """
                DELETE FROM recruitment_snapshots
                WHERE company_id=? AND id NOT IN (
                    SELECT id FROM recruitment_snapshots WHERE company_id=? ORDER BY ts DESC LIMIT 60
                )
                """,
                (cid, cid),
            ),
        ],
    )
    return snap_payload
