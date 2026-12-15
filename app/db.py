import os
import re
import sqlite3
import unicodedata
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, Optional

from app.turso_http import TursoConnection

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = Path(os.environ.get("HR_DB_PATH", str(DATA_DIR / "hr_kpi.db")))

DEFAULT_COMPANY_ID = 1
DEFAULT_COMPANY_SLUG = "auto-dong-nam"
DEFAULT_COMPANY_INFO = {
    "id": DEFAULT_COMPANY_ID,
    "slug": DEFAULT_COMPANY_SLUG,
    "name": "Công ty Cổ phần Đầu tư Ô tô Đông Nam",
    "short_name": "Auto Đông Nam",
    "code_prefix": "ADN-",
    "address": "Km 9, Đường Võ Văn Kiệt, KCN Quang Minh, Thị Trấn Quang Minh, Huyện Mê Linh, TP Hà Nội",
    "hotline": "0969732966",
    "director_name": "Nguyễn Quang Trung",
    "work_hours": "Thứ Hai – Thứ Bảy, 08:00 – 17:00",
}

NAME_ALIASES = {
    "Nguyễn Hữu Trọng": "Trần Hữu Trọng",
}

DEFAULT_KPI_BONUSES = {
    "A": 3_000_000,
    "B": 1_500_000,
    "C": 500_000,
    "D": 0,
}


def get_conn() -> Any:
    turso_url = os.environ.get("TURSO_DATABASE_URL", "").strip()
    turso_token = os.environ.get("TURSO_AUTH_TOKEN", "").strip()
    if turso_url and turso_token:
        return TursoConnection(turso_url, turso_token)

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA temp_store = MEMORY")
    return conn


def exec_batch(conn: Any, statements: Any) -> list:
    if hasattr(conn, "execute_batch"):
        return conn.execute_batch(statements)
    return [conn.execute(sql, params) for sql, params in statements]


def slugify_company_name(raw: str) -> str:
    txt = str(raw or "").strip().lower()
    txt = txt.replace("đ", "d").replace("Đ", "d")
    txt = unicodedata.normalize("NFD", txt)
    txt = "".join(ch for ch in txt if unicodedata.category(ch) != "Mn")
    txt = re.sub(r"[^a-z0-9]+", "-", txt).strip("-")
    txt = re.sub(r"-{2,}", "-", txt)
    return txt[:40] or "cong-ty"


def derive_code_prefix(company_name: str) -> str:
    txt = str(company_name or "").strip().lower()
    txt = txt.replace("đ", "d").replace("Đ", "d")
    txt = unicodedata.normalize("NFD", txt)
    txt = "".join(ch for ch in txt if unicodedata.category(ch) != "Mn")
    stop = {"cong", "ty", "cty", "tnhh", "co", "phan", "cp", "mtv", "tap", "doan", "thuong", "mai", "dich", "vu", "dau", "tu", "va", "ltd", "inc", "jsc"}
    words = [w for w in re.findall(r"[a-z0-9]+", txt) if w not in stop]
    if not words:
        words = re.findall(r"[a-z0-9]+", txt)
    if len(words) >= 2:
        letters = "".join(w[0] for w in words[:4]).upper()
    elif len(words) == 1:
        letters = words[0][:3].upper()
    else:
        letters = "NV"
    letters = re.sub(r"[^A-Z0-9]", "", letters)[:5] or "NV"
    return f"{letters}-"


def _table_columns(conn: Any, table_name: str) -> set:
    try:
        rows = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
        return {str(r[1]) for r in rows}
    except Exception:
        return set()


def _migrate_v1_to_v2_multitenant(conn: Any) -> None:
    """Rebuild legacy single-tenant tables into multi-tenant schema, moving existing data to company_id=1."""
    # Ensure optional legacy columns exist before SELECTing from them
    emp_cols = _table_columns(conn, "employees")
    if emp_cols:
        for col_name in ("contact_other", "manager_name", "manager_pin_hash"):
            if col_name not in emp_cols:
                conn.execute(f"ALTER TABLE employees ADD COLUMN {col_name} TEXT DEFAULT ''")
    req_cols = _table_columns(conn, "hr_requests")
    if req_cols:
        for col_name in ("manager_approver", "manager_reviewed_at", "manager_note", "applied_attendance_json"):
            if col_name not in req_cols:
                conn.execute(f"ALTER TABLE hr_requests ADD COLUMN {col_name} TEXT DEFAULT ''")
    cand_cols = _table_columns(conn, "candidates")
    if cand_cols:
        for col_name in ("education", "experience"):
            if col_name not in cand_cols:
                conn.execute(f"ALTER TABLE candidates ADD COLUMN {col_name} TEXT DEFAULT ''")
    conn.commit()

    # Copy global signing secret from legacy sync_meta to system_meta before rebuilding sync_meta
    sync_cols = _table_columns(conn, "sync_meta")
    if sync_cols and "company_id" not in sync_cols:
        sec_row = conn.execute("SELECT value FROM sync_meta WHERE key='public_token_secret'").fetchone()
        if sec_row and sec_row["value"]:
            conn.execute(
                "INSERT INTO system_meta (key, value) VALUES ('public_token_secret', ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (sec_row["value"],),
            )
            conn.commit()

    stmts = ["PRAGMA foreign_keys = OFF;"]

    def _rebuild(name: str, create_sql: str, select_sql: str) -> None:
        cols = _table_columns(conn, name)
        if not cols or "company_id" in cols:
            return
        stmts.append(f"DROP TABLE IF EXISTS {name}__v2;")
        stmts.append(create_sql.replace(f"CREATE TABLE {name}", f"CREATE TABLE {name}__v2", 1))
        stmts.append(f"INSERT INTO {name}__v2 {select_sql};")
        stmts.append(f"DROP TABLE {name};")
        stmts.append(f"ALTER TABLE {name}__v2 RENAME TO {name};")

    _rebuild(
        "employees",
        """
        CREATE TABLE employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            code TEXT NOT NULL,
            full_name TEXT NOT NULL,
            gender TEXT DEFAULT 'Nam',
            dob TEXT DEFAULT '',
            cccd TEXT DEFAULT '',
            cccd_date TEXT DEFAULT '',
            cccd_place TEXT DEFAULT 'Cục CSQLHC về TTXH',
            phone TEXT DEFAULT '',
            email TEXT DEFAULT '',
            contact_other TEXT DEFAULT '',
            address TEXT DEFAULT '',
            department TEXT NOT NULL,
            position TEXT NOT NULL,
            manager_name TEXT DEFAULT '',
            manager_pin_hash TEXT DEFAULT '',
            join_date TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Đang làm việc',
            base_salary INTEGER NOT NULL DEFAULT 9000000,
            allowance INTEGER NOT NULL DEFAULT 1500000,
            bank_account TEXT DEFAULT '',
            bank_name TEXT DEFAULT 'MB Bank',
            notes TEXT DEFAULT '',
            UNIQUE(company_id, code)
        );
        """,
        """
        (id, company_id, code, full_name, gender, dob, cccd, cccd_date, cccd_place,
         phone, email, contact_other, address, department, position, manager_name, manager_pin_hash,
         join_date, status, base_salary, allowance, bank_account, bank_name, notes)
        SELECT id, 1, code, full_name, gender, dob, cccd, cccd_date, cccd_place,
               phone, email, COALESCE(contact_other, ''), address, department, position,
               COALESCE(manager_name, ''), COALESCE(manager_pin_hash, ''),
               join_date, status, base_salary, allowance, bank_account, bank_name, notes
        FROM employees
        """,
    )

    _rebuild(
        "contracts",
        """
        CREATE TABLE contracts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            contract_no TEXT NOT NULL,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            contract_type TEXT NOT NULL,
            signed_date TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT DEFAULT '',
            salary INTEGER NOT NULL DEFAULT 9000000,
            status TEXT NOT NULL DEFAULT 'Đang hiệu lực',
            notes TEXT DEFAULT '',
            UNIQUE(company_id, contract_no)
        );
        """,
        """
        (id, company_id, contract_no, employee_id, contract_type, signed_date, start_date, end_date, salary, status, notes)
        SELECT id, 1, contract_no, employee_id, contract_type, signed_date, start_date, end_date, salary, status, notes
        FROM contracts
        """,
    )

    _rebuild(
        "social_insurance",
        """
        CREATE TABLE social_insurance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            bhxh_code TEXT NOT NULL,
            join_month TEXT NOT NULL,
            salary_base INTEGER NOT NULL DEFAULT 5500000,
            company_rate REAL NOT NULL DEFAULT 21.5,
            employee_rate REAL NOT NULL DEFAULT 10.5,
            status TEXT NOT NULL DEFAULT 'Đang tham gia',
            change_type TEXT NOT NULL DEFAULT 'Ổn định',
            change_month TEXT DEFAULT '',
            notes TEXT DEFAULT ''
        );
        """,
        """
        (id, company_id, employee_id, bhxh_code, join_month, salary_base, company_rate, employee_rate, status, change_type, change_month, notes)
        SELECT id, 1, employee_id, bhxh_code, join_month, salary_base, company_rate, employee_rate, status, change_type, change_month, notes
        FROM social_insurance
        """,
    )

    _rebuild(
        "candidates",
        """
        CREATE TABLE candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            external_id TEXT DEFAULT NULL,
            full_name TEXT NOT NULL,
            dob TEXT DEFAULT '',
            address TEXT DEFAULT '',
            phone TEXT DEFAULT '',
            email TEXT DEFAULT '',
            position TEXT NOT NULL,
            department TEXT NOT NULL DEFAULT 'Chưa phân chi nhánh',
            source TEXT DEFAULT 'Web Tuyển dụng',
            interview_date TEXT DEFAULT '',
            interviewer TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Đang đánh giá',
            rating INTEGER DEFAULT 0,
            score_summary TEXT DEFAULT '',
            expected_salary INTEGER DEFAULT 9000000,
            education TEXT DEFAULT '',
            experience TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            source_system TEXT DEFAULT 'manual',
            updated_at TEXT DEFAULT '',
            converted_employee_id INTEGER DEFAULT NULL,
            UNIQUE(company_id, external_id)
        );
        """,
        """
        (id, company_id, external_id, full_name, dob, address, phone, email, position,
         department, source, interview_date, interviewer, status, rating, score_summary,
         expected_salary, education, experience, notes, source_system, updated_at, converted_employee_id)
        SELECT id, 1, external_id, full_name, dob, address, phone, email, position,
               department, source, interview_date, interviewer, status, rating, score_summary,
               expected_salary, COALESCE(education, ''), COALESCE(experience, ''),
               notes, source_system, updated_at, converted_employee_id
        FROM candidates
        """,
    )

    _rebuild(
        "sync_meta",
        """
        CREATE TABLE sync_meta (
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            key TEXT NOT NULL,
            value TEXT DEFAULT '',
            PRIMARY KEY (company_id, key)
        );
        """,
        """
        (company_id, key, value)
        SELECT 1, key, value FROM sync_meta WHERE key != 'public_token_secret'
        """,
    )

    _rebuild(
        "attendance",
        """
        CREATE TABLE attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            month TEXT NOT NULL,
            standard_days REAL NOT NULL DEFAULT 26,
            actual_days REAL NOT NULL DEFAULT 26,
            late_count INTEGER NOT NULL DEFAULT 0,
            early_count INTEGER NOT NULL DEFAULT 0,
            paid_leave_days REAL NOT NULL DEFAULT 0,
            unpaid_leave_days REAL NOT NULL DEFAULT 0,
            ot_hours REAL NOT NULL DEFAULT 0,
            notes TEXT DEFAULT '',
            UNIQUE(employee_id, month)
        );
        """,
        """
        (id, company_id, employee_id, month, standard_days, actual_days, late_count, early_count, paid_leave_days, unpaid_leave_days, ot_hours, notes)
        SELECT id, 1, employee_id, month, standard_days, actual_days, late_count, early_count, paid_leave_days, unpaid_leave_days, ot_hours, notes
        FROM attendance
        """,
    )

    _rebuild(
        "hr_requests",
        """
        CREATE TABLE hr_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            request_code TEXT NOT NULL,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            request_type TEXT NOT NULL,
            sub_type TEXT DEFAULT '',
            start_date TEXT NOT NULL,
            end_date TEXT DEFAULT '',
            duration_text TEXT DEFAULT '',
            days_or_hours REAL NOT NULL DEFAULT 0,
            location TEXT DEFAULT '',
            attachment_note TEXT DEFAULT '',
            reason TEXT DEFAULT '',
            approver TEXT DEFAULT 'Phòng HCNS',
            status TEXT NOT NULL DEFAULT 'Chờ duyệt',
            manager_approver TEXT DEFAULT '',
            manager_reviewed_at TEXT DEFAULT '',
            manager_note TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            reviewed_at TEXT DEFAULT '',
            review_note TEXT DEFAULT '',
            applied_attendance_json TEXT DEFAULT '',
            UNIQUE(company_id, request_code)
        );
        """,
        """
        (id, company_id, request_code, employee_id, request_type, sub_type, start_date, end_date,
         duration_text, days_or_hours, location, attachment_note, reason, approver, status,
         manager_approver, manager_reviewed_at, manager_note, created_at, reviewed_at, review_note, applied_attendance_json)
        SELECT id, 1, request_code, employee_id, request_type, sub_type, start_date, end_date,
               duration_text, days_or_hours, location, attachment_note, reason, approver, status,
               COALESCE(manager_approver, ''), COALESCE(manager_reviewed_at, ''), COALESCE(manager_note, ''),
               created_at, reviewed_at, review_note, COALESCE(applied_attendance_json, '')
        FROM hr_requests
        """,
    )

    _rebuild(
        "kpi_evaluations",
        """
        CREATE TABLE kpi_evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            month TEXT NOT NULL,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            employee_name TEXT NOT NULL,
            department TEXT NOT NULL,
            c1_sales REAL NOT NULL DEFAULT 0,
            c2_care REAL NOT NULL DEFAULT 0,
            c3_info REAL NOT NULL DEFAULT 0,
            c4_hot REAL NOT NULL DEFAULT 0,
            c5_mkt_daily REAL NOT NULL DEFAULT 0,
            c6_mkt_system REAL NOT NULL DEFAULT 0,
            c7_delivery REAL NOT NULL DEFAULT 0,
            c8_late REAL NOT NULL DEFAULT 10,
            c9_absence REAL NOT NULL DEFAULT 5,
            c10_teamwork REAL NOT NULL DEFAULT 5,
            unranked INTEGER NOT NULL DEFAULT 0,
            over_3_absences INTEGER NOT NULL DEFAULT 0,
            business_score REAL NOT NULL DEFAULT 0,
            mkt_score REAL NOT NULL DEFAULT 0,
            discipline_score REAL NOT NULL DEFAULT 0,
            total_score REAL NOT NULL DEFAULT 0,
            grade TEXT NOT NULL DEFAULT 'C',
            comment TEXT DEFAULT '',
            UNIQUE(month, employee_id)
        );
        """,
        """
        (id, company_id, month, employee_id, employee_name, department,
         c1_sales, c2_care, c3_info, c4_hot, c5_mkt_daily, c6_mkt_system, c7_delivery,
         c8_late, c9_absence, c10_teamwork, unranked, over_3_absences,
         business_score, mkt_score, discipline_score, total_score, grade, comment)
        SELECT id, 1, month, employee_id, employee_name, department,
               c1_sales, c2_care, c3_info, c4_hot, c5_mkt_daily, c6_mkt_system, c7_delivery,
               c8_late, c9_absence, c10_teamwork, unranked, over_3_absences,
               business_score, mkt_score, discipline_score, total_score, grade, comment
        FROM kpi_evaluations
        """,
    )

    _rebuild(
        "rewards_discipline",
        """
        CREATE TABLE rewards_discipline (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            decision_no TEXT NOT NULL,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            category TEXT NOT NULL,
            action_type TEXT NOT NULL,
            month TEXT NOT NULL,
            decision_date TEXT NOT NULL,
            amount INTEGER NOT NULL DEFAULT 0,
            reason TEXT DEFAULT '',
            approver TEXT DEFAULT 'Giám đốc Kinh doanh',
            UNIQUE(company_id, decision_no)
        );
        """,
        """
        (id, company_id, decision_no, employee_id, category, action_type, month, decision_date, amount, reason, approver)
        SELECT id, 1, decision_no, employee_id, category, action_type, month, decision_date, amount, reason, approver
        FROM rewards_discipline
        """,
    )

    _rebuild(
        "payroll",
        """
        CREATE TABLE payroll (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            month TEXT NOT NULL,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            base_salary INTEGER NOT NULL DEFAULT 0,
            allowance INTEGER NOT NULL DEFAULT 0,
            standard_days REAL NOT NULL DEFAULT 26,
            actual_days REAL NOT NULL DEFAULT 26,
            ot_hours REAL NOT NULL DEFAULT 0,
            ot_pay INTEGER NOT NULL DEFAULT 0,
            kpi_grade TEXT DEFAULT '',
            kpi_score REAL DEFAULT 0,
            kpi_bonus INTEGER NOT NULL DEFAULT 0,
            reward_amount INTEGER NOT NULL DEFAULT 0,
            penalty_amount INTEGER NOT NULL DEFAULT 0,
            bhxh_deduction INTEGER NOT NULL DEFAULT 0,
            net_salary INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'Nháp',
            notes TEXT DEFAULT '',
            UNIQUE(month, employee_id)
        );
        """,
        """
        (id, company_id, month, employee_id, base_salary, allowance, standard_days, actual_days,
         ot_hours, ot_pay, kpi_grade, kpi_score, kpi_bonus, reward_amount, penalty_amount,
         bhxh_deduction, net_salary, status, notes)
        SELECT id, 1, month, employee_id, base_salary, allowance, standard_days, actual_days,
               ot_hours, ot_pay, kpi_grade, kpi_score, kpi_bonus, reward_amount, penalty_amount,
               bhxh_deduction, net_salary, status, notes
        FROM payroll
        """,
    )

    _rebuild(
        "recruitment_candidates",
        """
        CREATE TABLE recruitment_candidates (
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            id TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            updated_at_ts INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (company_id, id)
        );
        """,
        " (company_id, id, payload_json, updated_at_ts) SELECT 1, id, payload_json, updated_at_ts FROM recruitment_candidates",
    )

    _rebuild(
        "recruitment_bank",
        """
        CREATE TABLE recruitment_bank (
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            key TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            updated_at_ts INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (company_id, key)
        );
        """,
        " (company_id, key, payload_json, updated_at_ts) SELECT 1, key, payload_json, updated_at_ts FROM recruitment_bank",
    )

    _rebuild(
        "recruitment_deleted",
        """
        CREATE TABLE recruitment_deleted (
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            id TEXT NOT NULL,
            deleted_ts INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (company_id, id)
        );
        """,
        " (company_id, id, deleted_ts) SELECT 1, id, deleted_ts FROM recruitment_deleted",
    )

    _rebuild(
        "recruitment_snapshots",
        """
        CREATE TABLE recruitment_snapshots (
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            id TEXT NOT NULL,
            ts INTEGER NOT NULL,
            label TEXT DEFAULT '',
            device TEXT DEFAULT '',
            count INTEGER NOT NULL DEFAULT 0,
            payload_json TEXT NOT NULL,
            PRIMARY KEY (company_id, id)
        );
        """,
        " (company_id, id, ts, label, device, count, payload_json) SELECT 1, id, ts, label, device, count, payload_json FROM recruitment_snapshots",
    )

    _rebuild(
        "recruitment_settings",
        """
        CREATE TABLE recruitment_settings (
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            key TEXT NOT NULL,
            value TEXT DEFAULT '',
            PRIMARY KEY (company_id, key)
        );
        """,
        " (company_id, key, value) SELECT 1, key, value FROM recruitment_settings",
    )

    _rebuild(
        "audit_logs",
        """
        CREATE TABLE audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL,
            actor TEXT NOT NULL DEFAULT 'system',
            action TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_id TEXT DEFAULT '',
            detail TEXT DEFAULT ''
        );
        """,
        " (id, company_id, created_at, actor, action, entity_type, entity_id, detail) SELECT id, 1, created_at, actor, action, entity_type, entity_id, detail FROM audit_logs",
    )

    _rebuild(
        "resignation_documents",
        """
        CREATE TABLE resignation_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            doc_no TEXT DEFAULT '',
            sign_date TEXT DEFAULT '',
            effective_date TEXT DEFAULT '',
            reason TEXT DEFAULT '',
            filename TEXT NOT NULL,
            mime_type TEXT DEFAULT 'application/octet-stream',
            file_size INTEGER NOT NULL DEFAULT 0,
            file_base64 TEXT NOT NULL,
            uploaded_at TEXT NOT NULL,
            sent_to_email TEXT DEFAULT '',
            sent_at TEXT DEFAULT ''
        );
        """,
        """
        (id, company_id, employee_id, doc_no, sign_date, effective_date, reason,
         filename, mime_type, file_size, file_base64, uploaded_at, sent_to_email, sent_at)
        SELECT id, 1, employee_id, doc_no, sign_date, effective_date, reason,
               filename, mime_type, file_size, file_base64, uploaded_at, sent_to_email, sent_at
        FROM resignation_documents
        """,
    )

    stmts.append("PRAGMA foreign_keys = ON;")
    if len(stmts) > 2:
        conn.executescript("\n".join(stmts))
        conn.commit()


def ensure_default_company(conn: Any) -> Dict[str, Any]:
    row = conn.execute("SELECT * FROM companies WHERE id=?", (DEFAULT_COMPANY_ID,)).fetchone()
    if row:
        return dict(row)
    disabled_row = conn.execute(
        "SELECT value FROM system_meta WHERE key='default_admin_disabled'"
    ).fetchone()
    if disabled_row and str(disabled_row["value"] or "").strip() == "1":
        return dict(DEFAULT_COMPANY_INFO)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        """
        INSERT OR IGNORE INTO companies (
            id, slug, name, short_name, code_prefix, address, hotline, director_name, work_hours, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            DEFAULT_COMPANY_ID,
            DEFAULT_COMPANY_INFO["slug"],
            DEFAULT_COMPANY_INFO["name"],
            DEFAULT_COMPANY_INFO["short_name"],
            DEFAULT_COMPANY_INFO["code_prefix"],
            DEFAULT_COMPANY_INFO["address"],
            DEFAULT_COMPANY_INFO["hotline"],
            DEFAULT_COMPANY_INFO["director_name"],
            DEFAULT_COMPANY_INFO["work_hours"],
            now_str,
        ),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM companies WHERE id=?", (DEFAULT_COMPANY_ID,)).fetchone()
    return dict(row) if row else dict(DEFAULT_COMPANY_INFO)


def get_company_by_id(conn: Any, company_id: int) -> Optional[Dict[str, Any]]:
    row = conn.execute("SELECT * FROM companies WHERE id=?", (int(company_id),)).fetchone()
    return dict(row) if row else None


def get_company_by_slug(conn: Any, slug: str) -> Optional[Dict[str, Any]]:
    clean = str(slug or "").strip().lower()
    if not clean:
        return None
    row = conn.execute("SELECT * FROM companies WHERE LOWER(slug)=LOWER(?)", (clean,)).fetchone()
    return dict(row) if row else None


def init_schema(conn: Any) -> None:
    if isinstance(conn, sqlite3.Connection):
        conn.execute("PRAGMA journal_mode = WAL")

    # 1. Core global & tenant registry tables
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS system_meta (
            key TEXT PRIMARY KEY,
            value TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            short_name TEXT DEFAULT '',
            code_prefix TEXT NOT NULL DEFAULT 'NV-',
            address TEXT DEFAULT '',
            hotline TEXT DEFAULT '',
            director_name TEXT DEFAULT '',
            work_hours TEXT DEFAULT 'Thứ Hai – Thứ Bảy, 08:00 – 17:00',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS company_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
            username TEXT UNIQUE NOT NULL,
            display_name TEXT DEFAULT '',
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'admin',
            cred_ver TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_company_users_company ON company_users(company_id);
        """
    )
    ensure_default_company(conn)

    # 2. If upgrading an existing legacy single-tenant DB, migrate tables in place first
    emp_cols = _table_columns(conn, "employees")
    if emp_cols and "company_id" not in emp_cols:
        _migrate_v1_to_v2_multitenant(conn)

    # 3. Create any missing tenant tables with native multi-tenant schema
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            code TEXT NOT NULL,
            full_name TEXT NOT NULL,
            gender TEXT DEFAULT 'Nam',
            dob TEXT DEFAULT '',
            cccd TEXT DEFAULT '',
            cccd_date TEXT DEFAULT '',
            cccd_place TEXT DEFAULT 'Cục CSQLHC về TTXH',
            phone TEXT DEFAULT '',
            email TEXT DEFAULT '',
            contact_other TEXT DEFAULT '',
            address TEXT DEFAULT '',
            department TEXT NOT NULL,
            position TEXT NOT NULL,
            manager_name TEXT DEFAULT '',
            manager_pin_hash TEXT DEFAULT '',
            join_date TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Đang làm việc',
            base_salary INTEGER NOT NULL DEFAULT 9000000,
            allowance INTEGER NOT NULL DEFAULT 1500000,
            bank_account TEXT DEFAULT '',
            bank_name TEXT DEFAULT 'MB Bank',
            notes TEXT DEFAULT '',
            UNIQUE(company_id, code)
        );

        CREATE TABLE IF NOT EXISTS contracts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            contract_no TEXT NOT NULL,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            contract_type TEXT NOT NULL,
            signed_date TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT DEFAULT '',
            salary INTEGER NOT NULL DEFAULT 9000000,
            status TEXT NOT NULL DEFAULT 'Đang hiệu lực',
            notes TEXT DEFAULT '',
            UNIQUE(company_id, contract_no)
        );

        CREATE TABLE IF NOT EXISTS social_insurance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            bhxh_code TEXT NOT NULL,
            join_month TEXT NOT NULL,
            salary_base INTEGER NOT NULL DEFAULT 5500000,
            company_rate REAL NOT NULL DEFAULT 21.5,
            employee_rate REAL NOT NULL DEFAULT 10.5,
            status TEXT NOT NULL DEFAULT 'Đang tham gia',
            change_type TEXT NOT NULL DEFAULT 'Ổn định',
            change_month TEXT DEFAULT '',
            notes TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            external_id TEXT DEFAULT NULL,
            full_name TEXT NOT NULL,
            dob TEXT DEFAULT '',
            address TEXT DEFAULT '',
            phone TEXT DEFAULT '',
            email TEXT DEFAULT '',
            position TEXT NOT NULL,
            department TEXT NOT NULL DEFAULT 'Chưa phân chi nhánh',
            source TEXT DEFAULT 'Web Tuyển dụng',
            interview_date TEXT DEFAULT '',
            interviewer TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Đang đánh giá',
            rating INTEGER DEFAULT 0,
            score_summary TEXT DEFAULT '',
            expected_salary INTEGER DEFAULT 9000000,
            education TEXT DEFAULT '',
            experience TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            source_system TEXT DEFAULT 'manual',
            updated_at TEXT DEFAULT '',
            converted_employee_id INTEGER DEFAULT NULL,
            UNIQUE(company_id, external_id)
        );

        CREATE TABLE IF NOT EXISTS sync_meta (
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            key TEXT NOT NULL,
            value TEXT DEFAULT '',
            PRIMARY KEY (company_id, key)
        );

        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            month TEXT NOT NULL,
            standard_days REAL NOT NULL DEFAULT 26,
            actual_days REAL NOT NULL DEFAULT 26,
            late_count INTEGER NOT NULL DEFAULT 0,
            early_count INTEGER NOT NULL DEFAULT 0,
            paid_leave_days REAL NOT NULL DEFAULT 0,
            unpaid_leave_days REAL NOT NULL DEFAULT 0,
            ot_hours REAL NOT NULL DEFAULT 0,
            notes TEXT DEFAULT '',
            UNIQUE(employee_id, month)
        );

        CREATE TABLE IF NOT EXISTS hr_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            request_code TEXT NOT NULL,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            request_type TEXT NOT NULL,
            sub_type TEXT DEFAULT '',
            start_date TEXT NOT NULL,
            end_date TEXT DEFAULT '',
            duration_text TEXT DEFAULT '',
            days_or_hours REAL NOT NULL DEFAULT 0,
            location TEXT DEFAULT '',
            attachment_note TEXT DEFAULT '',
            reason TEXT DEFAULT '',
            approver TEXT DEFAULT 'Phòng HCNS',
            status TEXT NOT NULL DEFAULT 'Chờ duyệt',
            manager_approver TEXT DEFAULT '',
            manager_reviewed_at TEXT DEFAULT '',
            manager_note TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            reviewed_at TEXT DEFAULT '',
            review_note TEXT DEFAULT '',
            applied_attendance_json TEXT DEFAULT '',
            UNIQUE(company_id, request_code)
        );

        CREATE TABLE IF NOT EXISTS kpi_evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            month TEXT NOT NULL,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            employee_name TEXT NOT NULL,
            department TEXT NOT NULL,
            c1_sales REAL NOT NULL DEFAULT 0,
            c2_care REAL NOT NULL DEFAULT 0,
            c3_info REAL NOT NULL DEFAULT 0,
            c4_hot REAL NOT NULL DEFAULT 0,
            c5_mkt_daily REAL NOT NULL DEFAULT 0,
            c6_mkt_system REAL NOT NULL DEFAULT 0,
            c7_delivery REAL NOT NULL DEFAULT 0,
            c8_late REAL NOT NULL DEFAULT 10,
            c9_absence REAL NOT NULL DEFAULT 5,
            c10_teamwork REAL NOT NULL DEFAULT 5,
            unranked INTEGER NOT NULL DEFAULT 0,
            over_3_absences INTEGER NOT NULL DEFAULT 0,
            business_score REAL NOT NULL DEFAULT 0,
            mkt_score REAL NOT NULL DEFAULT 0,
            discipline_score REAL NOT NULL DEFAULT 0,
            total_score REAL NOT NULL DEFAULT 0,
            grade TEXT NOT NULL DEFAULT 'C',
            comment TEXT DEFAULT '',
            UNIQUE(month, employee_id)
        );

        CREATE TABLE IF NOT EXISTS rewards_discipline (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            decision_no TEXT NOT NULL,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            category TEXT NOT NULL,
            action_type TEXT NOT NULL,
            month TEXT NOT NULL,
            decision_date TEXT NOT NULL,
            amount INTEGER NOT NULL DEFAULT 0,
            reason TEXT DEFAULT '',
            approver TEXT DEFAULT 'Giám đốc Kinh doanh',
            UNIQUE(company_id, decision_no)
        );

        CREATE TABLE IF NOT EXISTS payroll (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            month TEXT NOT NULL,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            base_salary INTEGER NOT NULL DEFAULT 0,
            allowance INTEGER NOT NULL DEFAULT 0,
            standard_days REAL NOT NULL DEFAULT 26,
            actual_days REAL NOT NULL DEFAULT 26,
            ot_hours REAL NOT NULL DEFAULT 0,
            ot_pay INTEGER NOT NULL DEFAULT 0,
            kpi_grade TEXT DEFAULT '',
            kpi_score REAL DEFAULT 0,
            kpi_bonus INTEGER NOT NULL DEFAULT 0,
            reward_amount INTEGER NOT NULL DEFAULT 0,
            penalty_amount INTEGER NOT NULL DEFAULT 0,
            bhxh_deduction INTEGER NOT NULL DEFAULT 0,
            net_salary INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'Nháp',
            notes TEXT DEFAULT '',
            UNIQUE(month, employee_id)
        );

        CREATE TABLE IF NOT EXISTS recruitment_candidates (
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            id TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            updated_at_ts INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (company_id, id)
        );

        CREATE TABLE IF NOT EXISTS recruitment_bank (
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            key TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            updated_at_ts INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (company_id, key)
        );

        CREATE TABLE IF NOT EXISTS recruitment_deleted (
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            id TEXT NOT NULL,
            deleted_ts INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (company_id, id)
        );

        CREATE TABLE IF NOT EXISTS recruitment_snapshots (
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            id TEXT NOT NULL,
            ts INTEGER NOT NULL,
            label TEXT DEFAULT '',
            device TEXT DEFAULT '',
            count INTEGER NOT NULL DEFAULT 0,
            payload_json TEXT NOT NULL,
            PRIMARY KEY (company_id, id)
        );

        CREATE TABLE IF NOT EXISTS recruitment_settings (
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            key TEXT NOT NULL,
            value TEXT DEFAULT '',
            PRIMARY KEY (company_id, key)
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL,
            actor TEXT NOT NULL DEFAULT 'system',
            action TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_id TEXT DEFAULT '',
            detail TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS resignation_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL DEFAULT 1 REFERENCES companies(id) ON DELETE CASCADE,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            doc_no TEXT DEFAULT '',
            sign_date TEXT DEFAULT '',
            effective_date TEXT DEFAULT '',
            reason TEXT DEFAULT '',
            filename TEXT NOT NULL,
            mime_type TEXT DEFAULT 'application/octet-stream',
            file_size INTEGER NOT NULL DEFAULT 0,
            file_base64 TEXT NOT NULL,
            uploaded_at TEXT NOT NULL,
            sent_to_email TEXT DEFAULT '',
            sent_at TEXT DEFAULT ''
        );

        CREATE INDEX IF NOT EXISTS idx_employees_company_dept_status ON employees(company_id, department, status);
        CREATE INDEX IF NOT EXISTS idx_contracts_company_emp_status ON contracts(company_id, employee_id, status);
        CREATE INDEX IF NOT EXISTS idx_contracts_company_status_end ON contracts(company_id, status, end_date);
        CREATE INDEX IF NOT EXISTS idx_social_insurance_company_emp ON social_insurance(company_id, employee_id);
        CREATE INDEX IF NOT EXISTS idx_rewards_company_month_emp ON rewards_discipline(company_id, month, employee_id);
        CREATE INDEX IF NOT EXISTS idx_candidates_company_ext_id ON candidates(company_id, external_id);
        CREATE INDEX IF NOT EXISTS idx_resig_docs_company_emp ON resignation_documents(company_id, employee_id, id DESC);
        CREATE INDEX IF NOT EXISTS idx_attendance_company_month_emp ON attendance(company_id, month, employee_id);
        CREATE INDEX IF NOT EXISTS idx_kpi_company_month_emp ON kpi_evaluations(company_id, month, employee_id);
        CREATE INDEX IF NOT EXISTS idx_hr_requests_company_status_emp ON hr_requests(company_id, status, employee_id);
        CREATE INDEX IF NOT EXISTS idx_payroll_company_month_emp ON payroll(company_id, month, employee_id);
        CREATE INDEX IF NOT EXISTS idx_candidates_company_status_conv ON candidates(company_id, status, converted_employee_id);
        CREATE INDEX IF NOT EXISTS idx_audit_logs_company_created ON audit_logs(company_id, id DESC);
        CREATE INDEX IF NOT EXISTS idx_rec_snap_company_ts ON recruitment_snapshots(company_id, ts DESC);
        """
    )

    conn.execute(
        "INSERT INTO system_meta (key, value) VALUES ('schema_version', '2') "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value"
    )
    conn.commit()


def generate_unique_code(
    conn: Any,
    table: str,
    column: str,
    prefix: str,
    width: int = 3,
    company_id: int = DEFAULT_COMPANY_ID,
) -> str:
    """Generate the next unused sequential code within a company safely against deletions and custom codes."""
    rows = conn.execute(
        f"SELECT {column} FROM {table} WHERE company_id=? AND {column} LIKE ?",
        (int(company_id), f"{prefix}%"),
    ).fetchall()
    max_num = 0
    used = set()
    pat = re.compile(rf"^{re.escape(prefix)}(\d+)$", re.IGNORECASE)
    for r in rows:
        val = str(r[0] or "").strip()
        if not val:
            continue
        used.add(val.upper())
        m = pat.match(val)
        if m:
            max_num = max(max_num, int(m.group(1)))
    nxt = max_num + 1
    while f"{prefix}{nxt:0{width}d}".upper() in used:
        nxt += 1
    return f"{prefix}{nxt:0{width}d}"


def log_audit(
    conn: Any,
    actor: str,
    action: str,
    entity_type: str,
    entity_id: Any = "",
    detail: str = "",
    company_id: int = DEFAULT_COMPANY_ID,
) -> None:
    """Record an operational audit entry scoped to a company without failing the primary transaction."""
    try:
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.execute(
            """
            INSERT INTO audit_logs (company_id, created_at, actor, action, entity_type, entity_id, detail)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(company_id),
                now_str,
                (actor or "system")[:80],
                action[:80],
                entity_type[:60],
                str(entity_id or "")[:60],
                (detail or "")[:400],
            ),
        )
    except Exception:
        pass


def compute_contract_status(end_date_str: str, current_status: str = "Đang hiệu lực") -> str:
    if current_status == "Đã thanh lý":
        return "Đã thanh lý"
    if not end_date_str:
        return "Đang hiệu lực"
    try:
        ed = datetime.strptime(end_date_str, "%Y-%m-%d").date()
    except ValueError:
        return current_status
    today = date.today()
    days_left = (ed - today).days
    if days_left < 0:
        return "Đã hết hạn"
    if days_left <= 30:
        return "Sắp hết hạn"
    return "Đang hiệu lực"


def calculate_payroll_for_month(
    conn: Any,
    month: str,
    bonus_map: Optional[Dict[str, int]] = None,
    status: Optional[str] = None,
    force: bool = False,
    company_id: int = DEFAULT_COMPANY_ID,
) -> Dict[str, Any]:
    cid = int(company_id)
    bmap = bonus_map or DEFAULT_KPI_BONUSES
    c_emp, c_kpi, c_att, c_rd, c_bhxh, c_pay = exec_batch(
        conn,
        [
            ("SELECT * FROM employees WHERE company_id=?", (cid,)),
            ("SELECT * FROM kpi_evaluations WHERE company_id=? AND month=?", (cid, month)),
            ("SELECT * FROM attendance WHERE company_id=? AND month=?", (cid, month)),
            ("SELECT employee_id, category, amount FROM rewards_discipline WHERE company_id=? AND month=?", (cid, month)),
            ("SELECT employee_id, salary_base, employee_rate, status FROM social_insurance WHERE company_id=?", (cid,)),
            ("SELECT employee_id, id, status FROM payroll WHERE company_id=? AND month=?", (cid, month)),
        ],
    )
    emps = c_emp.fetchall()
    kpi_map = {r["employee_id"]: r for r in c_kpi.fetchall()}
    att_map = {r["employee_id"]: r for r in c_att.fetchall()}
    rd_map: Dict[int, list] = {}
    for r in c_rd.fetchall():
        rd_map.setdefault(r["employee_id"], []).append(r)
    bhxh_map = {r["employee_id"]: r for r in c_bhxh.fetchall()}
    pay_map = {r["employee_id"]: r for r in c_pay.fetchall()}

    upsert_sql = """
        INSERT INTO payroll (
            company_id, month, employee_id, base_salary, allowance, standard_days, actual_days,
            ot_hours, ot_pay, kpi_grade, kpi_score, kpi_bonus,
            reward_amount, penalty_amount, bhxh_deduction, net_salary, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(month, employee_id) DO UPDATE SET
            base_salary=excluded.base_salary,
            allowance=excluded.allowance,
            standard_days=excluded.standard_days,
            actual_days=excluded.actual_days,
            ot_hours=excluded.ot_hours,
            ot_pay=excluded.ot_pay,
            kpi_grade=excluded.kpi_grade,
            kpi_score=excluded.kpi_score,
            kpi_bonus=excluded.kpi_bonus,
            reward_amount=excluded.reward_amount,
            penalty_amount=excluded.penalty_amount,
            bhxh_deduction=excluded.bhxh_deduction,
            net_salary=excluded.net_salary,
            status=excluded.status
    """

    stmts = []
    skipped_locked = 0
    missing_attendance = 0
    for emp in emps:
        emp_id = emp["id"]
        kpi = kpi_map.get(emp_id)
        att = att_map.get(emp_id)

        if emp["status"] == "Đã nghỉ việc" and not kpi and not att:
            continue

        existing = pay_map.get(emp_id)
        if existing and existing["status"] in ("Đã chốt", "Đã chi trả") and not force:
            skipped_locked += 1
            continue

        if not att:
            missing_attendance += 1

        base_salary = emp["base_salary"]
        allowance = emp["allowance"]
        std_days = att["standard_days"] if att else 26.0
        act_days = att["actual_days"] if att else 26.0
        ot_hours = att["ot_hours"] if att else 0.0

        day_rate = base_salary / std_days if std_days else 0
        hour_rate = day_rate / 8.0
        prorated_base = round(day_rate * act_days)
        ot_pay = round(ot_hours * hour_rate * 1.5)

        kpi_grade = kpi["grade"] if kpi else ""
        kpi_score = kpi["total_score"] if kpi else 0.0
        kpi_bonus = bmap.get(kpi_grade, 0) if (kpi and not kpi["unranked"]) else 0

        rd_rows = rd_map.get(emp_id, ())
        reward_amt = sum(r["amount"] for r in rd_rows if r["category"] == "Khen thưởng")
        penalty_amt = sum(r["amount"] for r in rd_rows if r["category"] == "Kỷ luật")

        bhxh = bhxh_map.get(emp_id)
        if bhxh and bhxh["status"] in ("Đang tham gia", "Tăng mới"):
            bhxh_ded = round(bhxh["salary_base"] * (bhxh["employee_rate"] / 100.0))
        else:
            bhxh_ded = 0

        net = max(0, prorated_base + allowance + ot_pay + kpi_bonus + reward_amt - penalty_amt - bhxh_ded)
        row_status = status or (existing["status"] if existing else "Nháp")

        stmts.append((
            upsert_sql,
            (
                cid, month, emp_id, base_salary, allowance, std_days, act_days,
                ot_hours, ot_pay, kpi_grade, kpi_score, kpi_bonus,
                reward_amt, penalty_amt, bhxh_ded, net, row_status,
            ),
        ))

    if stmts:
        exec_batch(conn, stmts)
    conn.commit()
    return {
        "calculated": len(stmts),
        "skipped_locked": skipped_locked,
        "missing_attendance": missing_attendance,
    }
