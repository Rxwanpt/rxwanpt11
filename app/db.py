import os
import re
import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, Optional

from app.turso_http import TursoConnection

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = Path(os.environ.get("HR_DB_PATH", str(DATA_DIR / "hr_kpi.db")))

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


def init_schema(conn: Any) -> None:
    if isinstance(conn, sqlite3.Connection):
        conn.execute("PRAGMA journal_mode = WAL")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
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
            join_date TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Đang làm việc',
            base_salary INTEGER NOT NULL DEFAULT 9000000,
            allowance INTEGER NOT NULL DEFAULT 1500000,
            bank_account TEXT DEFAULT '',
            bank_name TEXT DEFAULT 'MB Bank',
            notes TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS contracts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_no TEXT UNIQUE NOT NULL,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            contract_type TEXT NOT NULL,
            signed_date TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT DEFAULT '',
            salary INTEGER NOT NULL DEFAULT 9000000,
            status TEXT NOT NULL DEFAULT 'Đang hiệu lực',
            notes TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS social_insurance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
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
            external_id TEXT UNIQUE DEFAULT NULL,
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
            converted_employee_id INTEGER DEFAULT NULL
        );

        CREATE TABLE IF NOT EXISTS sync_meta (
            key TEXT PRIMARY KEY,
            value TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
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
            request_code TEXT UNIQUE NOT NULL,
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
            review_note TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS kpi_evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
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
            decision_no TEXT UNIQUE NOT NULL,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            category TEXT NOT NULL,
            action_type TEXT NOT NULL,
            month TEXT NOT NULL,
            decision_date TEXT NOT NULL,
            amount INTEGER NOT NULL DEFAULT 0,
            reason TEXT DEFAULT '',
            approver TEXT DEFAULT 'Giám đốc Kinh doanh'
        );

        CREATE TABLE IF NOT EXISTS payroll (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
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
            id TEXT PRIMARY KEY,
            payload_json TEXT NOT NULL,
            updated_at_ts INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS recruitment_bank (
            key TEXT PRIMARY KEY,
            payload_json TEXT NOT NULL,
            updated_at_ts INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS recruitment_deleted (
            id TEXT PRIMARY KEY,
            deleted_ts INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS recruitment_snapshots (
            id TEXT PRIMARY KEY,
            ts INTEGER NOT NULL,
            label TEXT DEFAULT '',
            device TEXT DEFAULT '',
            count INTEGER NOT NULL DEFAULT 0,
            payload_json TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS recruitment_settings (
            key TEXT PRIMARY KEY,
            value TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            actor TEXT NOT NULL DEFAULT 'system',
            action TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_id TEXT DEFAULT '',
            detail TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS resignation_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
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

        CREATE INDEX IF NOT EXISTS idx_employees_dept_status ON employees(department, status);
        CREATE INDEX IF NOT EXISTS idx_contracts_emp_status ON contracts(employee_id, status);
        CREATE INDEX IF NOT EXISTS idx_contracts_status_end ON contracts(status, end_date);
        CREATE INDEX IF NOT EXISTS idx_social_insurance_emp ON social_insurance(employee_id);
        CREATE INDEX IF NOT EXISTS idx_rewards_month_emp ON rewards_discipline(month, employee_id);
        CREATE INDEX IF NOT EXISTS idx_candidates_ext_id ON candidates(external_id);
        CREATE INDEX IF NOT EXISTS idx_resig_docs_emp ON resignation_documents(employee_id, id DESC);
        CREATE INDEX IF NOT EXISTS idx_attendance_month_emp ON attendance(month, employee_id);
        CREATE INDEX IF NOT EXISTS idx_kpi_month_emp ON kpi_evaluations(month, employee_id);
        CREATE INDEX IF NOT EXISTS idx_hr_requests_status_emp ON hr_requests(status, employee_id);
        CREATE INDEX IF NOT EXISTS idx_payroll_month_emp ON payroll(month, employee_id);
        CREATE INDEX IF NOT EXISTS idx_candidates_status_conv ON candidates(status, converted_employee_id);
        CREATE INDEX IF NOT EXISTS idx_audit_logs_created ON audit_logs(id DESC);
        """
    )
    emp_cols = {r[1] for r in conn.execute("PRAGMA table_info(employees)").fetchall()}
    if "contact_other" not in emp_cols:
        conn.execute("ALTER TABLE employees ADD COLUMN contact_other TEXT DEFAULT ''")
    if "manager_name" not in emp_cols:
        conn.execute("ALTER TABLE employees ADD COLUMN manager_name TEXT DEFAULT ''")
    if "manager_pin_hash" not in emp_cols:
        conn.execute("ALTER TABLE employees ADD COLUMN manager_pin_hash TEXT DEFAULT ''")
    req_cols = {r[1] for r in conn.execute("PRAGMA table_info(hr_requests)").fetchall()}
    for col_name in ("manager_approver", "manager_reviewed_at", "manager_note", "applied_attendance_json"):
        if col_name not in req_cols:
            conn.execute(f"ALTER TABLE hr_requests ADD COLUMN {col_name} TEXT DEFAULT ''")
    cand_cols = {r[1] for r in conn.execute("PRAGMA table_info(candidates)").fetchall()}
    for col_name in ("education", "experience"):
        if col_name not in cand_cols:
            conn.execute(f"ALTER TABLE candidates ADD COLUMN {col_name} TEXT DEFAULT ''")
    conn.commit()


def generate_unique_code(
    conn: Any,
    table: str,
    column: str,
    prefix: str,
    width: int = 3,
) -> str:
    """Generate the next unused sequential code safely against deletions and custom codes."""
    rows = conn.execute(f"SELECT {column} FROM {table} WHERE {column} LIKE ?", (f"{prefix}%",)).fetchall()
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
) -> None:
    """Record an operational audit entry without failing the primary transaction."""
    try:
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.execute(
            """
            INSERT INTO audit_logs (created_at, actor, action, entity_type, entity_id, detail)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (now_str, (actor or "system")[:80], action[:80], entity_type[:60], str(entity_id or "")[:60], (detail or "")[:400]),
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
) -> Dict[str, Any]:
    bmap = bonus_map or DEFAULT_KPI_BONUSES
    c_emp, c_kpi, c_att, c_rd, c_bhxh, c_pay = exec_batch(
        conn,
        [
            ("SELECT * FROM employees", ()),
            ("SELECT * FROM kpi_evaluations WHERE month=?", (month,)),
            ("SELECT * FROM attendance WHERE month=?", (month,)),
            ("SELECT employee_id, category, amount FROM rewards_discipline WHERE month=?", (month,)),
            ("SELECT employee_id, salary_base, employee_rate, status FROM social_insurance", ()),
            ("SELECT employee_id, id, status FROM payroll WHERE month=?", (month,)),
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
            month, employee_id, base_salary, allowance, standard_days, actual_days,
            ot_hours, ot_pay, kpi_grade, kpi_score, kpi_bonus,
            reward_amount, penalty_amount, bhxh_deduction, net_salary, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                month, emp_id, base_salary, allowance, std_days, act_days,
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
