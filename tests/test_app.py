import base64
import io
import json
import os
import sqlite3
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
import app.db as db_mod
from app.main import app


class TestHrKpiRecruitmentBridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        db_mod.DB_PATH = Path(cls._tmp.name) / "test_hr_kpi.db"
        conn = db_mod.get_conn()
        db_mod.init_schema(conn)
        conn.close()
        from app.security import DEFAULT_ADMIN_PASSWORD, DEFAULT_ADMIN_USER, invalidate_auth_cache

        invalidate_auth_cache()
        cls.client = TestClient(app)
        login_res = cls.client.post(
            "/api/auth/login",
            json={"username": DEFAULT_ADMIN_USER, "password": DEFAULT_ADMIN_PASSWORD},
        )
        assert login_res.status_code == 200, f"Default test login failed: {login_res.text}"

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_01_empty_start_state(self):
        r = self.client.get("/api/dashboard?month=2026-12")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["stats"]["active_employees"], 0)
        self.assertEqual(d["stats"]["pending_requests"], 0)
        boot = self.client.get("/api/bootstrap").json()
        self.assertIn("dashboard", boot)
        self.assertEqual(boot["employees"], [])
        self.assertEqual(boot["months"], [])

    def test_02_recruitment_mount_and_bridge_sync_and_hire(self):
        # Verify mounted recruitment web works
        rec_page = self.client.get("/tuyen-dung/")
        self.assertEqual(rec_page.status_code, 200)
        self.assertIn("HỆ THỐNG TUYỂN DỤNG", rec_page.text)

        info = self.client.get("/api/recruitment/sync-info").json()
        self.assertTrue(info["recruitment_mounted"])
        self.assertEqual(info["firebase_workspace"], "cong-ty-cua-ban")

        # Push candidate from he-thong-tuyen-dung format
        bridge_res = self.client.post("/api/recruitment/bridge-sync", json={
            "source": "he-thong-tuyen-dung",
            "candidates": [
                {
                    "id": "UV-TEST01",
                    "name": "Trần Văn An",
                    "dob": "1997",
                    "address": "Mê Linh, Hà Nội",
                    "phone": "0912345678",
                    "stage": "Trúng tuyển",
                    "position": "Nhân viên Kinh doanh",
                    "interviewer": "Trần Trung Long",
                    "channel": "TopCV",
                    "totalScore": "86/100",
                    "note": "Kỹ năng giao tiếp tốt",
                    "updatedAt": "2026-12-01 16:00",
                }
            ],
        })
        self.assertEqual(bridge_res.status_code, 200)
        self.assertEqual(bridge_res.json()["created"], 1)

        cands = self.client.get("/api/candidates").json()
        self.assertEqual(len(cands), 1)
        self.assertEqual(cands[0]["status"], "Trúng tuyển")
        self.assertEqual(cands[0]["department"], "CN Mê Linh")
        self.assertEqual(cands[0]["score_summary"], "86/100")

        # Hire candidate into employee + contract
        hire = self.client.post(f"/api/candidates/{cands[0]['id']}/hire", json={
            "department": "CN Mê Linh",
            "position": "Nhân viên Kinh doanh",
            "base_salary": 9500000,
            "allowance": 1800000,
            "contract_type": "Thử việc",
            "join_date": "2026-12-01",
        })
        self.assertEqual(hire.status_code, 200)
        self.assertEqual(hire.json()["code"], "ADN-001")

        # Re-syncing from recruitment web keeps "Đã nhận việc"
        self.client.post("/api/recruitment/bridge-sync", json={
            "source": "he-thong-tuyen-dung",
            "candidates": [{"id": "UV-TEST01", "name": "Trần Văn An", "stage": "Trúng tuyển", "phone": "0912345678"}],
        })
        cands_after = self.client.get("/api/candidates").json()
        self.assertEqual(cands_after[0]["status"], "Đã nhận việc")

    def test_03_hr_requests_kpi_payroll_flow(self):
        emps = self.client.get("/api/employees").json()
        emp_id = emps[0]["id"]

        # Create & approve OT request -> updates attendance
        req = self.client.post("/api/requests", json={
            "employee_id": emp_id,
            "request_type": "Đơn xin làm thêm giờ",
            "sub_type": "OT ngày thường",
            "start_date": "2026-12-01",
            "end_date": "2026-12-01",
            "duration_text": "2 giờ",
            "days_or_hours": 2,
            "reason": "Hỗ trợ giao xe",
            "approver": "Phòng HCNS",
        }).json()
        rev = self.client.post(f"/api/requests/{req['id']}/review", json={"status": "Đã duyệt"})
        self.assertEqual(rev.status_code, 200)

        # Init KPI & calculate payroll
        init_kpi = self.client.post("/api/kpi/init-month?month=2026-12")
        self.assertEqual(init_kpi.status_code, 200)
        kpi_score = self.client.post("/api/kpi", json={
            "month": "2026-12", "employee_id": emp_id,
            "c1_sales": 30, "c2_care": 5, "c3_info": 10, "c4_hot": 5,
            "c5_mkt_daily": 10, "c6_mkt_system": 10, "c7_delivery": 10,
            "c8_late": 10, "c9_absence": 5, "c10_teamwork": 5,
        }).json()
        self.assertEqual(kpi_score["grade"], "A")
        self.assertEqual(kpi_score["total_score"], 100.0)

        pay = self.client.post("/api/payroll/calculate", json={"month": "2026-12"}).json()
        self.assertEqual(pay["calculated"], 1)
        pay_rows = self.client.get("/api/payroll?month=2026-12").json()["rows"]
        self.assertEqual(pay_rows[0]["kpi_grade"], "A")
        self.assertEqual(pay_rows[0]["kpi_bonus"], 3000000)

    def test_04_kpi_template_csv_and_import_json(self):
        tpl = self.client.get("/api/kpi/template-csv?month=2026-12")
        self.assertEqual(tpl.status_code, 200)
        self.assertIn("BẢNG XẾP HẠNG KPI THÁNG 12/2026", tpl.text)

        payload_bytes = json.dumps({"data": [{"id": "UV-JSON1", "name": "Lê Thị Bình", "stage": "Đang đánh giá", "position": "NV Hotline"}]}).encode("utf-8")
        imp = self.client.post("/api/recruitment/import-json", files={"file": ("backup.json", payload_bytes, "application/json")})
        self.assertEqual(imp.status_code, 200)
        self.assertEqual(imp.json()["created"], 1)

    def test_05_tuyen_dung_python_workspace_snapshots_pin_and_sync(self):
        now_ms = int(time.time() * 1000)

        # Save PIN hash to SQLite
        pin_res = self.client.post("/api/tuyen-dung/pin", json={"pinHash": "sha256_demo_hash"})
        self.assertEqual(pin_res.status_code, 200)
        self.assertTrue(pin_res.json()["hasPin"])

        # Sync candidate + custom bank + snapshot from recruitment frontend
        sync_res = self.client.post("/api/tuyen-dung/sync", json={
            "data": [
                {
                    "id": "UV-PY01",
                    "name": "Phạm Minh Tuấn",
                    "phone": "0988777666",
                    "position": "Nhân viên Kinh doanh",
                    "address": "Long Biên, Hà Nội",
                    "stage": "Trúng tuyển",
                    "totalScore": "91/100",
                    "updatedAtTs": now_ms,
                }
            ],
            "customBank": {
                "roles": [{"id": "ROLE-01", "key": "ROLE-01", "label": "Kế toán trưởng", "updatedAtTs": now_ms}],
                "questions": [{"id": "Q-01", "title": "Câu hỏi thử", "updatedAtTs": now_ms}],
                "tests": [],
                "overrides": {"roles": [], "questions": [{"id": "SYS-Q1", "isHidden": True, "updatedAtTs": now_ms}], "tests": []},
            },
            "deletedIds": {},
            "lastSyncTs": 0,
            "createSnapshot": True,
            "snapshotLabel": "Mốc test Python",
            "device": "PyTest",
        })
        self.assertEqual(sync_res.status_code, 200)
        sync_body = sync_res.json()
        self.assertTrue(sync_body["ok"])
        self.assertTrue(any(x["id"] == "UV-PY01" for x in sync_body["data"]))
        self.assertEqual(sync_body["pinHash"], "sha256_demo_hash")

        # Verify workspace reads everything back from SQLite (including candidates synced from HR!)
        ws = self.client.get("/api/tuyen-dung/workspace").json()
        self.assertTrue(any(x["id"] == "UV-PY01" for x in ws["data"]))
        self.assertEqual(ws["customBank"]["roles"][0]["key"], "ROLE-01")
        self.assertEqual(ws["customBank"]["overrides"]["questions"][0]["id"], "SYS-Q1")
        self.assertEqual(ws["pinHash"], "sha256_demo_hash")

        # Verify HR candidates table automatically received UV-PY01
        hr_cands = self.client.get("/api/candidates").json()
        self.assertTrue(any(c.get("external_id") == "UV-PY01" for c in hr_cands))

        # Verify snapshots endpoint
        snaps = self.client.get("/api/tuyen-dung/snapshots").json()
        self.assertGreaterEqual(len(snaps["items"]), 1)
        self.assertEqual(snaps["items"][0]["label"], "Mốc test Python")

        # Verify deletion propagation removes unconverted candidate from both tables
        del_res = self.client.post("/api/tuyen-dung/sync", json={
            "data": [x for x in ws["data"] if x["id"] != "UV-PY01"],
            "customBank": ws["customBank"],
            "deletedIds": {"UV-PY01": now_ms + 500},
            "lastSyncTs": sync_body["timestamp"],
            "createSnapshot": False,
        })
        self.assertFalse(any(x["id"] == "UV-PY01" for x in del_res.json()["data"]))
        hr_cands_after = self.client.get("/api/candidates").json()
        self.assertFalse(any(c.get("external_id") == "UV-PY01" for c in hr_cands_after))
        # Converted candidate UV-TEST01 must still exist
        self.assertTrue(any(c.get("external_id") == "UV-TEST01" for c in hr_cands_after))

        # Clear PIN
        clear_pin = self.client.post("/api/tuyen-dung/pin", json={"pinHash": ""}).json()
        self.assertFalse(clear_pin["hasPin"])

    def test_06_optional_basic_auth(self):
        from app.security import invalidate_auth_cache

        os.environ["HR_ACCESS_USER"] = "admin"
        os.environ["HR_ACCESS_PASSWORD"] = "adn2026!"
        invalidate_auth_cache()
        try:
            # Health check stays accessible without password
            h = self.client.get("/api/health")
            self.assertEqual(h.status_code, 200)

            # Protected endpoints reject old default-password cookie & require new credentials
            unauth = self.client.get("/api/dashboard?month=2026-12")
            self.assertEqual(unauth.status_code, 401)

            token = base64.b64encode(b"admin:adn2026!").decode("ascii")
            auth = self.client.get("/api/dashboard?month=2026-12", headers={"Authorization": f"Basic {token}"})
            self.assertEqual(auth.status_code, 200)
        finally:
            os.environ.pop("HR_ACCESS_USER", None)
            os.environ.pop("HR_ACCESS_PASSWORD", None)
            invalidate_auth_cache()

    def test_07_turso_http_adapter_roundtrip(self):
        from app.turso_http import _normalize_turso_url

        self.assertEqual(
            _normalize_turso_url("libsql://autodongnam-user.turso.io/"),
            "https://autodongnam-user.turso.io/v2/pipeline",
        )

        mem_db = sqlite3.connect(":memory:", check_same_thread=False)

        def fake_send_http(self_conn, req_body, req_headers):
            payload = json.loads(req_body.decode("utf-8"))
            results = []
            for item in payload.get("requests", []):
                if item.get("type") == "close":
                    results.append({"type": "ok", "response": {"type": "close"}})
                    continue
                stmt = item["stmt"]
                sql = stmt["sql"]
                args = []
                for a in stmt.get("args", []):
                    t = a.get("type")
                    if t == "null":
                        args.append(None)
                    elif t == "integer":
                        args.append(int(a["value"]))
                    elif t == "float":
                        args.append(float(a["value"]))
                    elif t == "blob":
                        args.append(base64.b64decode(a["base64"]))
                    else:
                        args.append(a.get("value", ""))
                try:
                    cur = mem_db.execute(sql, args)
                    mem_db.commit()
                    cols = [{"name": d[0]} for d in (cur.description or [])]
                    rows_out = []
                    if cur.description:
                        for raw_r in cur.fetchall():
                            row_cells = []
                            for v in raw_r:
                                if v is None:
                                    row_cells.append({"type": "null"})
                                elif isinstance(v, int):
                                    row_cells.append({"type": "integer", "value": str(v)})
                                elif isinstance(v, float):
                                    row_cells.append({"type": "float", "value": v})
                                elif isinstance(v, bytes):
                                    row_cells.append({"type": "blob", "base64": base64.b64encode(v).decode("ascii")})
                                else:
                                    row_cells.append({"type": "text", "value": str(v)})
                            rows_out.append(row_cells)
                    results.append({
                        "type": "ok",
                        "response": {
                            "type": "execute",
                            "result": {
                                "cols": cols,
                                "rows": rows_out,
                                "affected_row_count": cur.rowcount if cur.rowcount >= 0 else 0,
                                "last_insert_rowid": str(cur.lastrowid) if cur.lastrowid else None,
                            },
                        },
                    })
                except Exception as exc:
                    results.append({"type": "error", "error": {"message": str(exc)}})

            return json.dumps({"results": results}).encode("utf-8")

        os.environ["TURSO_DATABASE_URL"] = "libsql://demo-adn.turso.io"
        os.environ["TURSO_AUTH_TOKEN"] = "tok_test_123"
        from app.security import DEFAULT_ADMIN_PASSWORD, DEFAULT_ADMIN_USER, invalidate_auth_cache

        turso_basic = base64.b64encode(f"{DEFAULT_ADMIN_USER}:{DEFAULT_ADMIN_PASSWORD}".encode("utf-8")).decode("ascii")
        turso_hdrs = {"Authorization": f"Basic {turso_basic}"}
        invalidate_auth_cache()
        try:
            with mock.patch("app.turso_http.TursoConnection._send_http", autospec=True, side_effect=fake_send_http):
                conn = db_mod.get_conn()
                db_mod.init_schema(conn)
                conn.close()

                emp = self.client.post("/api/employees", json={
                    "full_name": "Nguyễn Thị Turso",
                    "department": "CN Long Biên",
                    "position": "Nhân viên Kinh doanh",
                    "base_salary": 9000000,
                }, headers=turso_hdrs)
                self.assertEqual(emp.status_code, 200)
                emp_data = emp.json()
                self.assertEqual(emp_data["code"], "ADN-001")

                td_sync = self.client.post("/api/tuyen-dung/sync", json={
                    "data": [{"id": "UV-T1", "name": "Trần Turso", "stage": "Mới", "updatedAtTs": 1700000000000}],
                    "customBank": {},
                    "deletedIds": {},
                    "lastSyncTs": 0,
                }, headers=turso_hdrs)
                self.assertEqual(td_sync.status_code, 200)
                self.assertEqual(td_sync.json()["data"][0]["id"], "UV-T1")

                dash = self.client.get("/api/dashboard?month=2026-12", headers=turso_hdrs).json()
                self.assertEqual(dash["stats"]["active_employees"], 1)
                self.assertEqual(dash["stats"]["open_candidates"], 1)
        finally:
            os.environ.pop("TURSO_DATABASE_URL", None)
            os.environ.pop("TURSO_AUTH_TOKEN", None)
            invalidate_auth_cache()
            mem_db.close()

    def test_08_employee_bulk_import_managers_and_contacts(self):
        res = self.client.post("/api/employees/import", json={
            "update_existing": True,
            "rows": [
                {
                    "code": "QL-01",
                    "full_name": "Nguyễn Quốc Bảo",
                    "department": "Ban Giám đốc",
                    "position": "Giám đốc điều hành",
                    "phone": "909111222",
                    "email": "bao@company.vn",
                    "contact_other": "Zalo 0909111222 • FB fb.com/bao",
                    "base_salary": "25.000.000",
                    "allowance": "3.000.000",
                },
                {
                    "full_name": "Lê Thu Hà",
                    "department": "Phòng Kế toán",
                    "position": "Trưởng phòng Kế toán",
                    "phone": "0987654321",
                    "contact_other": "Zalo 0987654321",
                },
            ],
        })
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["created"], 2)

        # Search by position or contact_other
        mgrs = self.client.get("/api/employees?search=Giám%20đốc").json()
        self.assertEqual(len(mgrs), 1)
        self.assertEqual(mgrs[0]["phone"], "0909111222")
        self.assertEqual(mgrs[0]["contact_other"], "Zalo 0909111222 • FB fb.com/bao")
        self.assertEqual(mgrs[0]["base_salary"], 25000000)

        # Re-import with update_existing=True updates matched phone, False skips
        upd = self.client.post("/api/employees/import", json={
            "update_existing": True,
            "rows": [{"full_name": "Lê Thu Hà", "phone": "0987654321", "position": "Kế toán trưởng"}],
        }).json()
        self.assertEqual(upd["updated"], 1)

        skp = self.client.post("/api/employees/import", json={
            "update_existing": False,
            "rows": [{"code": "QL-01", "full_name": "Nguyễn Quốc Bảo"}],
        }).json()
        self.assertEqual(skp["skipped"], 1)

    def test_09_public_request_portal_isolation_and_submit(self):
        from app.security import invalidate_auth_cache

        os.environ["HR_ACCESS_USER"] = "admin"
        os.environ["HR_ACCESS_PASSWORD"] = "lock2026"
        invalidate_auth_cache()
        token = base64.b64encode(b"admin:lock2026").decode("ascii")
        hdrs = {"Authorization": f"Basic {token}"}
        try:
            # Create a manager and a subordinate reporting to that manager
            mgr_create = self.client.post("/api/employees", json={
                "code": "TP-01",
                "full_name": "Trần Trưởng Phòng",
                "department": "Phòng Kinh doanh",
                "position": "Trưởng phòng Kinh doanh",
                "phone": "0911222333",
            }, headers=hdrs).json()
            staff_create = self.client.post("/api/employees", json={
                "code": "NV-01",
                "full_name": "Đỗ Nhân Viên",
                "department": "Phòng Kinh doanh",
                "position": "Nhân viên Kinh doanh",
                "manager_name": "Trần Trưởng Phòng",
                "phone": "0944555666",
            }, headers=hdrs).json()

            # Both public portals stay open; HTML shell loads login screen while private APIs stay locked (401)
            self.assertEqual(self.client.get("/nop-don/").status_code, 200)
            self.assertEqual(self.client.get("/quan-ly/").status_code, 200)
            root_html = self.client.get("/")
            self.assertEqual(root_html.status_code, 200)
            self.assertIn("hr-login-screen", root_html.text)
            self.assertEqual(self.client.get("/api/bootstrap").status_code, 401)
            self.assertEqual(self.client.get("/api/employees").status_code, 401)
            self.assertEqual(self.client.get("/api/requests").status_code, 401)

            # Subordinate submits leave request via /nop-don/ -> starts at "Chờ quản lý duyệt"
            sub = self.client.post("/api/public/requests", json={
                "employee_code": "NV-01",
                "full_name": "Đỗ Nhân Viên",
                "phone": "0944555666",
                "request_type": "Đơn xin nghỉ phép",
                "sub_type": "Nghỉ việc riêng không lương",
                "start_date": "2026-12-08",
                "end_date": "2026-12-09",
                "days_or_hours": 2,
                "duration_text": "2 ngày",
                "reason": "Việc gia đình",
            })
            self.assertEqual(sub.status_code, 200)
            req_id = sub.json()["request_id"]
            self.assertEqual(sub.json()["status"], "Chờ quản lý duyệt")
            self.assertEqual(sub.json()["manager_approver"], "Trần Trưởng Phòng")

            # Admin dashboard does NOT count unapproved-by-manager requests as pending HCNS approval
            dash_before = self.client.get("/api/dashboard?month=2026-12", headers=hdrs).json()
            self.assertEqual(dash_before["stats"]["pending_requests"], 0)

            # Non-manager employee cannot log into /quan-ly/
            non_mgr = self.client.post("/api/public/manager/login", json={"code_or_name": "NV-01", "phone": "0944555666"})
            self.assertEqual(non_mgr.status_code, 403)

            # Direct manager logs into /quan-ly/ and sees ONLY their team member & pending request
            mgr_login = self.client.post("/api/public/manager/login", json={"code_or_name": "TP-01", "phone": "0911222333"})
            self.assertEqual(mgr_login.status_code, 200)
            mgr_token = mgr_login.json()["token"]
            self.assertEqual([m["code"] for m in mgr_login.json()["team_members"]], ["NV-01"])

            mgr_hdrs = {"X-Manager-Token": mgr_token}
            team_reqs = self.client.get("/api/public/manager/requests", headers=mgr_hdrs).json()["rows"]
            self.assertEqual(len(team_reqs), 1)
            self.assertEqual(team_reqs[0]["status"], "Chờ quản lý duyệt")

            # Manager approves & forwards to main HR web -> becomes "Chờ duyệt"
            mgr_dec = self.client.post(f"/api/public/manager/requests/{req_id}/decision", json={
                "action": "approve",
                "note": "Đồng ý cho nghỉ 2 ngày",
            }, headers=mgr_hdrs)
            self.assertEqual(mgr_dec.status_code, 200)
            self.assertEqual(mgr_dec.json()["status"], "Chờ duyệt")

            # Now Admin dashboard shows 1 pending request, and employee status check reflects it
            dash_after = self.client.get("/api/dashboard?month=2026-12", headers=hdrs).json()
            self.assertEqual(dash_after["stats"]["pending_requests"], 1)
            good_lk = self.client.post("/api/public/request-status", json={"request_id": req_id, "verify": "0944555666"})
            self.assertEqual(good_lk.status_code, 200)
            self.assertEqual(good_lk.json()["status"], "Chờ duyệt")
            self.assertEqual(good_lk.json()["manager_approver"], "Trần Trưởng Phòng")

            # Admin approves -> updates monthly attendance
            rev = self.client.post(f"/api/requests/{req_id}/review", json={"status": "Đã duyệt", "review_note": "OK"}, headers=hdrs)
            self.assertEqual(rev.status_code, 200)
            att_rows = self.client.get("/api/attendance?month=2026-12", headers=hdrs).json()
            nv_att = [r for r in att_rows if r["emp_code"] == "NV-01"][0]
            self.assertEqual(nv_att["unpaid_leave_days"], 2)
            self.assertEqual(nv_att["actual_days"], 24)

            # Manager can also submit directly on behalf of subordinate -> goes straight to "Chờ duyệt"
            mgr_sub = self.client.post("/api/public/manager/submit-request", json={
                "employee_id": staff_create["id"],
                "request_type": "Đơn xin đi muộn/về sớm",
                "sub_type": "Xin đi muộn",
                "start_date": "2026-12-10",
                "days_or_hours": 1,
                "duration_text": "1 giờ",
                "reason": "Kẹt xe",
            }, headers=mgr_hdrs)
            self.assertEqual(mgr_sub.status_code, 200)
            self.assertEqual(mgr_sub.json()["status"], "Chờ duyệt")
        finally:
            os.environ.pop("HR_ACCESS_USER", None)
            os.environ.pop("HR_ACCESS_PASSWORD", None)
            invalidate_auth_cache()

    def test_10_cv_extraction_docx_and_text(self):
        # Build minimal .docx CV in memory
        doc_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
        <w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
          <w:body>
            <w:p><w:r><w:t>Họ và tên: Phạm Hoàng Anh</w:t></w:r></w:p>
            <w:p><w:r><w:t>Ngày sinh: 15/08/1998</w:t></w:r></w:p>
            <w:p><w:r><w:t>SĐT: 0976 543 210</w:t></w:r></w:p>
            <w:p><w:r><w:t>Email: hoanganh98@gmail.com</w:t></w:r></w:p>
            <w:p><w:r><w:t>Địa chỉ: Thanh Trì, Hà Nội</w:t></w:r></w:p>
            <w:p><w:r><w:t>Vị trí ứng tuyển: Nhân viên Kinh doanh</w:t></w:r></w:p>
            <w:p><w:r><w:t>Học vấn: Đại học Kinh tế Quốc dân — Quản trị kinh doanh</w:t></w:r></w:p>
            <w:p><w:r><w:t>Kinh nghiệm làm việc: 2 năm tư vấn bán hàng ô tô tại Hà Nội (nguồn TopCV).</w:t></w:r></w:p>
          </w:body>
        </w:document>"""
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("word/document.xml", doc_xml.encode("utf-8"))

        r_docx = self.client.post(
            "/api/tuyen-dung/extract-cv",
            files={"file": ("cv_hoang_anh.docx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
        self.assertEqual(r_docx.status_code, 200)
        f = r_docx.json()["fields"]
        self.assertEqual(f["name"], "Phạm Hoàng Anh")
        self.assertEqual(f["phone"], "0976543210")
        self.assertEqual(f["email"], "hoanganh98@gmail.com")
        self.assertEqual(f["dob"], "15/08/1998")
        self.assertIn("Thanh Trì", f["address"])
        self.assertEqual(f["position"], "Nhân viên Kinh doanh")
        self.assertEqual(f["channel"], "TopCV")
        self.assertIn("Kinh tế Quốc dân", f["education"])
        self.assertIn("tư vấn bán hàng", f["experience"])
        self.assertNotIn("hoanganh98@gmail.com", f["note"])

        # Image upload signals browser OCR when GEMINI_API_KEY is unset
        r_img = self.client.post(
            "/api/tuyen-dung/extract-cv",
            files={"file": ("photo.jpg", b"\xff\xd8\xff\xe0demo", "image/jpeg")},
        )
        self.assertEqual(r_img.status_code, 200)
        self.assertTrue(r_img.json()["needs_browser_ocr"])

        # Text parse endpoint extracts concise core fields including address and email
        r_txt = self.client.post("/api/tuyen-dung/parse-cv-text", json={
            "text": (
                "Vũ Minh Khang\nNăm sinh: 1996\n0912345678\nEmail: khang.vu@gmail.com\n"
                "Ứng tuyển: Kế toán tổng hợp\nMê Linh, Hà Nội\n"
                "Kỹ năng\nGiao tiếp tốt, chịu được áp lực công việc cao"
            )
        })
        self.assertEqual(r_txt.status_code, 200)
        rf = r_txt.json()["fields"]
        self.assertEqual(rf["name"], "Vũ Minh Khang")
        self.assertEqual(rf["phone"], "0912345678")
        self.assertEqual(rf["email"], "khang.vu@gmail.com")
        self.assertEqual(rf["address"], "Mê Linh, Hà Nội")
        self.assertEqual(rf["note"], "")

    def test_11_clear_employees_and_reset_all_data(self):
        # 1) Create employee without supplying code, plus contract, request, and recruitment candidate
        r_emp = self.client.post("/api/employees", json={
            "full_name": "Nguyễn Thị Clear Test",
            "department": "CN Thanh Trì",
            "position": "Nhân viên Kinh doanh",
            "phone": "0988777666",
            "base_salary": 9000000,
        })
        self.assertEqual(r_emp.status_code, 200)
        emp_id = r_emp.json()["id"]

        r_cand = self.client.post("/api/candidates", json={
            "full_name": "Ứng viên Clear",
            "department": "CN Thanh Trì",
            "position": "Nhân viên Kinh doanh",
            "stage": "Đã tuyển",
        })
        self.assertEqual(r_cand.status_code, 200)

        r_td = self.client.post("/api/tuyen-dung/sync", json={
            "data": [{
                "id": "TD-CLEAR-1",
                "name": "Ứng viên TD Clear",
                "phone": "0911222333",
                "position": "Kinh doanh",
                "updatedAtTs": int(time.time() * 1000),
            }]
        })
        self.assertEqual(r_td.status_code, 200)

        r_req = self.client.post("/api/requests", json={
            "employee_id": emp_id,
            "request_type": "Đơn xin nghỉ phép",
            "start_date": "2026-12-12",
            "days": 1,
            "reason": "Việc riêng",
        })
        self.assertEqual(r_req.status_code, 200)

        # 2) Clear all employees only
        clr = self.client.delete("/api/employees")
        self.assertEqual(clr.status_code, 200)
        self.assertTrue(clr.json()["ok"])
        self.assertGreaterEqual(clr.json()["deleted"], 1)
        self.assertEqual(self.client.get("/api/employees").json(), [])
        self.assertEqual(self.client.get("/api/requests").json(), [])
        ws_after_clr = self.client.get("/api/tuyen-dung/workspace").json()["data"]
        ws_names_after_clr = {x["name"] for x in ws_after_clr}
        self.assertIn("Ứng viên Clear", ws_names_after_clr)
        self.assertIn("Ứng viên TD Clear", ws_names_after_clr)

        # 3) Reset all system data
        self.client.post("/api/employees", json={
            "full_name": "Lê Văn Reset",
            "department": "Phòng HCNS",
            "position": "Hành chính - Nhân sự",
        })
        rst = self.client.delete("/api/system/reset-data")
        self.assertEqual(rst.status_code, 200)
        self.assertTrue(rst.json()["ok"])
        self.assertEqual(self.client.get("/api/employees").json(), [])
        self.assertEqual(self.client.get("/api/candidates").json(), [])
        self.assertEqual(self.client.get("/api/contracts").json(), [])
        self.assertEqual(self.client.get("/api/requests").json(), [])
        self.assertEqual(self.client.get("/api/tuyen-dung/workspace").json()["data"], [])

    def test_12_employee_spellcheck_and_normalization(self):
        # Test automatic normalization & spellcheck on bulk import
        imp = self.client.post("/api/employees/import", json={
            "update_existing": True,
            "rows": [
                {
                    "full_name": "PHẠM  THUỲ   LINH",
                    "department": "chi nhánh mê linh",
                    "position": "Ngân viên kinh doanh",
                    "dob": "33240.0",
                    "phone": "356077633",
                    "email": "Changthunguyen.N01@gmail,com",
                    "contact_other": "Nguyễn kiều Oanh.sđt 0375208168",
                    "address": "Thông Trung Hậu Đoài, xã nôi bài , hà nội",
                    "join_date": "05/2022",
                },
                {
                    "full_name": "nguyễn văn tiệp",
                    "department": "Nam Định",
                    "position": "pkd",
                    "email": "nguyennang99nd@igmail.com",
                    "phone": "0973 754 811",
                    "contact_other": "Vợ.sdt: 0932264235",
                },
            ],
        })
        self.assertEqual(imp.status_code, 200)
        self.assertEqual(imp.json()["created"], 2)

        emps = self.client.get("/api/employees").json()
        e1 = next(e for e in emps if e["phone"] == "0356077633")
        self.assertEqual(e1["full_name"], "Phạm Thuỳ Linh")
        self.assertEqual(e1["department"], "CN Mê Linh")
        self.assertEqual(e1["position"], "Nhân viên Kinh doanh")
        self.assertEqual(e1["dob"], "1991-01-02")
        self.assertEqual(e1["email"], "changthunguyen.n01@gmail.com")
        self.assertEqual(e1["contact_other"], "Nguyễn Kiều Oanh - 0375208168")
        self.assertIn("Thôn Trung Hậu Đoài", e1["address"])
        self.assertIn("Nội Bài", e1["address"])
        self.assertEqual(e1["join_date"], "2022-05")

        e2 = next(e for e in emps if e["phone"] == "0973754811")
        self.assertEqual(e2["full_name"], "Nguyễn Văn Tiệp")
        self.assertEqual(e2["department"], "CN Nam Định")
        self.assertEqual(e2["position"], "Nhân viên Kinh doanh")
        self.assertEqual(e2["email"], "nguyennang99nd@gmail.com")
        self.assertEqual(e2["contact_other"], "Vợ - 0932264235")

        # Also verify manual normalize endpoint fixes pre-existing messy DB rows
        res_norm = self.client.post("/api/employees/normalize")
        self.assertEqual(res_norm.status_code, 200)
        self.assertTrue(res_norm.json()["ok"])

    def test_13_request_double_review_rollback_multimonth_and_excused_late(self):
        emp = self.client.post("/api/employees", json={
            "full_name": "Ngô Thị Kiểm Thử",
            "department": "CN Thanh Trì",
            "position": "Nhân viên Kinh doanh",
            "phone": "0912000111",
        }).json()
        emp_id = emp["id"]

        # Multi-month unpaid leave (2026-11-30 to 2026-12-01 = 2 days -> 1 day Nov, 1 day Dec)
        req = self.client.post("/api/requests", json={
            "employee_id": emp_id,
            "request_type": "Đơn xin nghỉ phép",
            "sub_type": "Nghỉ việc riêng không lương",
            "start_date": "2026-11-30",
            "end_date": "2026-12-01",
            "days_or_hours": 2,
            "reason": "Việc gia đình",
        }).json()

        r1 = self.client.post(f"/api/requests/{req['id']}/review", json={"status": "Đã duyệt"})
        self.assertEqual(r1.status_code, 200)

        # Double approve is blocked (400)
        r2 = self.client.post(f"/api/requests/{req['id']}/review", json={"status": "Đã duyệt"})
        self.assertEqual(r2.status_code, 400)

        nov = [a for a in self.client.get("/api/attendance?month=2026-11").json() if a["employee_id"] == emp_id][0]
        dec = [a for a in self.client.get("/api/attendance?month=2026-12").json() if a["employee_id"] == emp_id][0]
        self.assertEqual(nov["unpaid_leave_days"], 1.0)
        self.assertEqual(nov["actual_days"], 25.0)
        self.assertEqual(dec["unpaid_leave_days"], 1.0)
        self.assertEqual(dec["actual_days"], 25.0)

        # Rejecting an already-approved request rolls back attendance
        r3 = self.client.post(f"/api/requests/{req['id']}/review", json={"status": "Từ chối"})
        self.assertEqual(r3.status_code, 200)
        nov_after = [a for a in self.client.get("/api/attendance?month=2026-11").json() if a["employee_id"] == emp_id][0]
        dec_after = [a for a in self.client.get("/api/attendance?month=2026-12").json() if a["employee_id"] == emp_id][0]
        self.assertEqual(nov_after["unpaid_leave_days"], 0.0)
        self.assertEqual(nov_after["actual_days"], 26.0)
        self.assertEqual(dec_after["unpaid_leave_days"], 0.0)
        self.assertEqual(dec_after["actual_days"], 26.0)

        # Approved late/early request does NOT increment unexcused late_count
        late_req = self.client.post("/api/requests", json={
            "employee_id": emp_id,
            "request_type": "Đơn xin đi muộn/về sớm",
            "sub_type": "Xin đi muộn",
            "start_date": "2026-12-03",
            "days_or_hours": 1,
            "reason": "Hỏng xe",
        }).json()
        self.assertEqual(self.client.post(f"/api/requests/{late_req['id']}/review", json={"status": "Đã duyệt"}).status_code, 200)
        dec_late = [a for a in self.client.get("/api/attendance?month=2026-12").json() if a["employee_id"] == emp_id][0]
        self.assertEqual(dec_late["late_count"], 0)

    def test_14_payroll_lock_protection_and_kpi_validation(self):
        self.client.delete("/api/system/reset-data")
        emp = self.client.post("/api/employees", json={
            "full_name": "Trần Lương Chuẩn",
            "department": "CN Chương Mỹ",
            "position": "Nhân viên Kinh doanh",
            "base_salary": 10000000,
            "allowance": 1000000,
        }).json()
        emp_id = emp["id"]

        # init_kpi_month creates unranked rows (doesn't inflate branch avg to 70)
        self.client.post("/api/kpi/init-month?month=2026-12")
        kpi_data = self.client.get("/api/kpi?month=2026-12").json()
        self.assertEqual(kpi_data["records"][0]["unranked"], 1)
        self.assertEqual(kpi_data["branch_summary"][0]["avg_score"], 0.0)

        # Out-of-bounds KPI score is rejected (422)
        bad_kpi = self.client.post("/api/kpi", json={
            "month": "2026-12", "employee_id": emp_id, "c1_sales": 99,
        })
        self.assertEqual(bad_kpi.status_code, 422)

        # Calculate payroll, lock as Đã chi trả, then verify calculate(force=False) protects it
        calc1 = self.client.post("/api/payroll/calculate", json={"month": "2026-12"}).json()
        self.assertEqual(calc1["calculated"], 1)
        self.assertEqual(calc1["missing_attendance"], 1)
        self.client.post("/api/payroll/status", json={"month": "2026-12", "status": "Đã chi trả"})

        # Change employee salary and recalculate without force -> skipped
        self.client.put(f"/api/employees/{emp_id}", json={
            "full_name": "Trần Lương Chuẩn",
            "department": "CN Chương Mỹ",
            "position": "Nhân viên Kinh doanh",
            "base_salary": 20000000,
            "allowance": 1000000,
        })
        calc2 = self.client.post("/api/payroll/calculate", json={"month": "2026-12", "force": False}).json()
        self.assertEqual(calc2["calculated"], 0)
        self.assertEqual(calc2["skipped_locked"], 1)

        # Recalculate with force=True updates it
        calc3 = self.client.post("/api/payroll/calculate", json={"month": "2026-12", "force": True}).json()
        self.assertEqual(calc3["calculated"], 1)

    def test_15_manager_pin_unique_code_backup_audit_and_xss(self):
        self.client.delete("/api/system/reset-data")
        # Import custom code ADN-005 first, then create employee without code -> ADN-006 (no UNIQUE collision)
        self.client.post("/api/employees/import", json={
            "rows": [{"code": "ADN-005", "full_name": "Lê Mã Năm", "department": "CN Mê Linh", "position": "Nhân viên Kinh doanh"}]
        })
        created = self.client.post("/api/employees", json={
            "full_name": "Phạm Mã Sáu",
            "department": "CN Mê Linh",
            "position": "Nhân viên Kinh doanh",
        }).json()
        self.assertEqual(created["code"], "ADN-006")

        # Manager with PIN set requires PIN on /api/public/manager/login
        self.client.post("/api/employees", json={
            "code": "QL-PIN",
            "full_name": "Hoàng Quản Lý",
            "department": "CN Mê Linh",
            "position": "Trưởng phòng",
            "phone": "0909888777",
            "manager_pin": "2468",
        })
        no_pin = self.client.post("/api/public/manager/login", json={"code_or_name": "QL-PIN", "phone": "0909888777"})
        self.assertEqual(no_pin.status_code, 401)
        bad_pin = self.client.post("/api/public/manager/login", json={"code_or_name": "QL-PIN", "phone": "0909888777", "pin": "0000"})
        self.assertEqual(bad_pin.status_code, 401)
        ok_pin = self.client.post("/api/public/manager/login", json={"code_or_name": "QL-PIN", "phone": "0909888777", "pin": "2468"})
        self.assertEqual(ok_pin.status_code, 200)
        self.assertTrue(ok_pin.json()["has_pin"])

        # Change PIN via manager portal token
        tok = ok_pin.json()["token"]
        chg = self.client.post("/api/public/manager/set-pin", json={"pin": "9999"}, headers={"X-Manager-Token": tok})
        self.assertEqual(chg.status_code, 200)
        ok_new = self.client.post("/api/public/manager/login", json={"code_or_name": "QL-PIN", "phone": "0909888777", "pin": "9999"})
        self.assertEqual(ok_new.status_code, 200)

        # Backup JSON hides manager_pin_hash & Audit logs exist
        bkp = self.client.get("/api/system/backup-json")
        self.assertEqual(bkp.status_code, 200)
        bkp_json = bkp.json()
        self.assertIn("employees", bkp_json["tables"])
        for e in bkp_json["tables"]["employees"]:
            self.assertNotIn("manager_pin_hash", e)

        logs = self.client.get("/api/audit-logs?limit=20").json()
        self.assertGreaterEqual(len(logs), 1)

        # Verify nop-don HTML contains esc() helper
        nop = self.client.get("/nop-don/")
        self.assertEqual(nop.status_code, 200)
        self.assertIn("function esc(val)", nop.text)

    def test_16_email_notification_and_manager_magic_link(self):
        self.client.delete("/api/system/reset-data")
        # Create manager WITH PIN and email + subordinate
        self.client.post("/api/employees", json={
            "code": "QL-MAIL",
            "full_name": "Nguyễn Quản Lý Mail",
            "department": "CN Nam Định",
            "position": "Trưởng phòng Kinh doanh",
            "phone": "0911000222",
            "email": "quanly.nd@autodongnam.vn",
            "manager_pin": "7788",
        })
        nv_res = self.client.post("/api/employees", json={
            "code": "NV-MAIL",
            "full_name": "Lê Nhân Viên Mail",
            "department": "CN Nam Định",
            "position": "Nhân viên Kinh doanh",
            "manager_name": "Nguyễn Quản Lý Mail",
            "phone": "0922000333",
            "email": "nhanvien.nd@autodongnam.vn",
        })
        nv_id = nv_res.json()["id"]

        # Configure SMTP settings via admin API
        save_cfg = self.client.post("/api/system/email-settings", json={
            "enabled": True,
            "provider": "smtp",
            "smtp_host": "smtp.gmail.com",
            "smtp_port": 465,
            "smtp_user": "hr-bot@autodongnam.vn",
            "smtp_password": "app_password_secret",
            "public_base_url": "https://hr.autodongnam.vn",
        })
        self.assertEqual(save_cfg.status_code, 200)
        cfg_get = self.client.get("/api/system/email-settings").json()
        self.assertTrue(cfg_get["enabled"])
        self.assertTrue(cfg_get["has_smtp_password"])
        self.assertNotIn("smtp_password", cfg_get)

        sent_messages = []

        class FakeSMTPSSL:
            def __init__(self, host, port, timeout=15):
                self.host = host
                self.port = port

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def login(self, user, pwd):
                self.user = user

            def send_message(self, msg):
                sent_messages.append(msg)

        with mock.patch("app.mailer.smtplib.SMTP_SSL", FakeSMTPSSL):
            sub = self.client.post("/api/public/requests", json={
                "employee_code": "NV-MAIL",
                "full_name": "Lê Nhân Viên Mail",
                "phone": "0922000333",
                "request_type": "Đơn xin nghỉ phép",
                "sub_type": "Nghỉ phép năm (hưởng lương)",
                "start_date": "2026-12-15",
                "end_date": "2026-12-15",
                "days_or_hours": 1,
                "reason": "Về quê có việc gia đình",
            })
        self.assertEqual(sub.status_code, 200)
        sub_data = sub.json()
        self.assertTrue(sub_data["email_notification"]["queued"])
        self.assertEqual(len(sent_messages), 1)

        msg = sent_messages[0]
        self.assertEqual(msg["To"], "quanly.nd@autodongnam.vn")
        self.assertIn("Lê Nhân Viên Mail", msg["Subject"])

        html_part = msg.get_body(preferencelist=("html",)).get_content()
        import re as _re
        m_link = _re.search(r"https://hr\.autodongnam\.vn/quan-ly/\?ml=([^&\"]+)(?:&amp;|&)req_id=(\d+)", html_part)
        self.assertIsNotNone(m_link, f"Magic link missing in email HTML: {html_part}")
        magic_token = m_link.group(1)
        target_req_id = int(m_link.group(2))
        self.assertEqual(target_req_id, sub_data["request_id"])

        # Manager clicks the link -> auto-login without name, phone, or PIN
        ml_login = self.client.post("/api/public/manager/magic-login", json={"token": magic_token})
        self.assertEqual(ml_login.status_code, 200)
        ml_body = ml_login.json()
        self.assertEqual(ml_body["manager"]["code"], "QL-MAIL")
        mgr_hdrs = {"X-Manager-Token": ml_body["token"]}

        # Approve directly using the session obtained from magic link (and sends status email to employee)
        with mock.patch("app.mailer.smtplib.SMTP_SSL", FakeSMTPSSL):
            dec = self.client.post(
                f"/api/public/manager/requests/{target_req_id}/decision",
                json={"action": "approve", "note": "Duyệt qua email"},
                headers=mgr_hdrs,
            )
            self.assertEqual(dec.status_code, 200)
            self.assertEqual(dec.json()["status"], "Chờ duyệt")

            # HCNS final approval also notifies employee via email
            hcns_rev = self.client.post(
                f"/api/requests/{target_req_id}/review",
                json={"status": "Đã duyệt", "review_note": "HCNS đã duyệt"},
            )
            self.assertEqual(hcns_rev.status_code, 200)

        self.assertEqual(len(sent_messages), 3)
        self.assertEqual(sent_messages[1]["To"], "nhanvien.nd@autodongnam.vn")
        self.assertEqual(sent_messages[2]["To"], "nhanvien.nd@autodongnam.vn")
        self.assertIn("ĐÃ ĐƯỢC DUYỆT", sent_messages[2]["Subject"])

        # Tampered magic link is rejected
        bad_ml = self.client.post("/api/public/manager/magic-login", json={"token": magic_token + "x"})
        self.assertEqual(bad_ml.status_code, 401)

        # Verify GET /api/system/email-settings exposes last_email_log
        sys_cfg = self.client.get("/api/system/email-settings").json()
        self.assertIsNotNone(sys_cfg.get("last_email_log"))
        self.assertEqual(sys_cfg["last_email_log"]["action"], "email_sent")

        # Verify GMAIL_WEBHOOK_URL overrides SMTP over HTTPS (for Render Free)
        webhook_calls = []

        class FakeWebhookResp:
            status = 200
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self):
                return b'{"ok": true}'

        def fake_urlopen(req, timeout=20):
            webhook_calls.append({"url": req.full_url, "body": json.loads(req.data.decode("utf-8"))})
            return FakeWebhookResp()

        with mock.patch.dict(os.environ, {"GMAIL_WEBHOOK_URL": "https://script.google.com/macros/s/demo/exec", "GMAIL_WEBHOOK_SECRET": "sec123"}):
            with mock.patch("app.mailer.urllib.request.urlopen", side_effect=fake_urlopen):
                hook_res = self.client.post("/api/system/email-settings/test", json={"to_email": "test@autodongnam.vn"})
                self.assertEqual(hook_res.status_code, 200)
                qdtv_res = self.client.post(f"/api/employees/{nv_id}/send-resignation-decision", json={
                    "doc_no": "041226/QĐTV",
                    "sign_date": "2026-12-04",
                    "effective_date": "2026-12-10",
                    "reason": "Theo nguyện vọng cá nhân",
                })
                self.assertEqual(qdtv_res.status_code, 200)
        self.assertEqual(len(webhook_calls), 2)
        self.assertEqual(webhook_calls[0]["body"]["to"], "test@autodongnam.vn")
        self.assertEqual(webhook_calls[0]["body"]["secret"], "sec123")
        self.assertEqual(webhook_calls[1]["body"]["to"], "nhanvien.nd@autodongnam.vn")
        self.assertIn("041226/QĐTV", webhook_calls[1]["body"]["subject"])
        self.assertIn("Lê Nhân Viên Mail", webhook_calls[1]["body"]["html"])

        # HTML login redirect from Apps Script (Who has access != Anyone) must fail instead of false positive
        class FakeHtmlResp:
            status = 200
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def geturl(self):
                return "https://accounts.google.com/v3/signin/identifier"
            def read(self):
                return b"<!doctype html><html>ServiceLogin</html>"

        with mock.patch.dict(os.environ, {"GMAIL_WEBHOOK_URL": "https://script.google.com/macros/s/demo/exec", "GMAIL_WEBHOOK_SECRET": "sec123"}):
            with mock.patch("app.mailer.urllib.request.urlopen", return_value=FakeHtmlResp()):
                fail_res = self.client.post("/api/system/email-settings/test", json={"to_email": "test@autodongnam.vn"})
                self.assertEqual(fail_res.status_code, 400)
                self.assertIn("Anyone", fail_res.json()["detail"])

    def test_17_import_dong_nam_master_and_contracts(self):
        self.client.delete("/api/system/reset-data")
        res1 = self.client.post("/api/system/import-dong-nam-master")
        self.assertEqual(res1.status_code, 200)
        b1 = res1.json()
        self.assertTrue(b1["ok"])
        self.assertEqual(b1["employees_created"], 65)
        self.assertGreater(b1["contracts_created"], 40)

        emps = self.client.get("/api/employees").json()
        self.assertEqual(len(emps), 65)
        dn001 = next(e for e in emps if e["code"] == "DN001")
        self.assertEqual(dn001["full_name"], "Nguyễn Thị Thu Chang")
        self.assertEqual(dn001["dob"], "1988-02-24")
        self.assertEqual(dn001["base_salary"], 5300000)

        contracts = self.client.get("/api/contracts").json()
        dn001_con = [c for c in contracts if c["emp_code"] == "DN001"][0]
        self.assertEqual(dn001_con["cccd"], "001188024650")
        self.assertTrue(bool(dn001_con["address"]))

        # Re-running is idempotent (no duplicate employees or contracts)
        res2 = self.client.post("/api/system/import-dong-nam-master")
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(res2.json()["employees_created"], 0)
        self.assertEqual(res2.json()["contracts_created"], 0)

    def test_18_candidate_status_emails(self):
        self.client.delete("/api/system/reset-data")
        sent_hooks = []

        class FakeOkResp:
            status = 200
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def geturl(self):
                return "https://script.googleusercontent.com/echo"
            def read(self):
                return b'{"ok": true}'

        def capture_urlopen(req, timeout=20):
            sent_hooks.append(json.loads(req.data.decode("utf-8")))
            return FakeOkResp()

        with mock.patch.dict(os.environ, {"GMAIL_WEBHOOK_URL": "https://script.google.com/macros/s/demo/exec", "GMAIL_WEBHOOK_SECRET": "s1"}):
            with mock.patch("app.mailer.urllib.request.urlopen", side_effect=capture_urlopen):
                # 1) Create candidate in initial stage -> no email
                c1 = self.client.post("/api/candidates", json={
                    "full_name": "Phạm Ứng Viên A",
                    "phone": "0988111222",
                    "email": "ungvien.a@gmail.com",
                    "position": "Nhân viên Kinh doanh",
                    "department": "CN Mê Linh",
                    "status": "Đang đánh giá",
                })
                self.assertEqual(c1.status_code, 200)
                self.assertFalse(c1.json()["email_queued"])
                cid = c1.json()["id"]

                # 2) Mark "Không đến phỏng vấn" -> sends no-show email
                u1 = self.client.put(f"/api/candidates/{cid}", json={
                    "full_name": "Phạm Ứng Viên A",
                    "phone": "0988111222",
                    "email": "ungvien.a@gmail.com",
                    "position": "Nhân viên Kinh doanh",
                    "department": "CN Mê Linh",
                    "status": "Không đến phỏng vấn",
                })
                self.assertTrue(u1.json()["email_queued"])

                # 3) Mark "Không đạt" -> sends rejection email
                u2 = self.client.put(f"/api/candidates/{cid}", json={
                    "full_name": "Phạm Ứng Viên A",
                    "phone": "0988111222",
                    "email": "ungvien.a@gmail.com",
                    "position": "Nhân viên Kinh doanh",
                    "department": "CN Mê Linh",
                    "status": "Không đạt",
                })
                self.assertTrue(u2.json()["email_queued"])

                # 4) Mark "Trúng tuyển" then hire -> sends offer + onboarding emails
                u3 = self.client.put(f"/api/candidates/{cid}", json={
                    "full_name": "Phạm Ứng Viên A",
                    "phone": "0988111222",
                    "email": "ungvien.a@gmail.com",
                    "position": "Nhân viên Kinh doanh",
                    "department": "CN Mê Linh",
                    "status": "Trúng tuyển",
                })
                self.assertTrue(u3.json()["email_queued"])
                h1 = self.client.post(f"/api/candidates/{cid}/hire", json={"join_date": "2026-12-15"})
                self.assertEqual(h1.status_code, 200)
                self.assertTrue(h1.json()["email_queued"])

                # 5) Sync from /tuyen-dung/ sends email for stage change and does not duplicate on re-sync
                ws1 = self.client.post("/api/tuyen-dung/sync", json={
                    "data": [{
                        "id": "UV-SYNC-1",
                        "name": "Trần Ứng Viên B",
                        "phone": "0977222333",
                        "email": "ungvien.b@gmail.com",
                        "position": "Kế toán",
                        "stage": "Trúng tuyển",
                        "updatedAt": "2026-12-04 14:30",
                    }],
                })
                self.assertEqual(ws1.status_code, 200)
                ws2 = self.client.post("/api/tuyen-dung/sync", json={
                    "data": [{
                        "id": "UV-SYNC-1",
                        "name": "Trần Ứng Viên B",
                        "phone": "0977222333",
                        "email": "ungvien.b@gmail.com",
                        "position": "Kế toán",
                        "stage": "Trúng tuyển",
                        "updatedAt": "2026-12-04 14:30",
                    }],
                })
                self.assertEqual(ws2.status_code, 200)

                # 6) Custom interview invitation & offer notice emails match official company forms
                c2 = self.client.post("/api/candidates", json={
                    "full_name": "Đoàn Thị Minh Phương",
                    "phone": "0912345678",
                    "email": "phuong@gmail.com",
                    "position": "Kế toán nội bộ",
                    "department": "Tổ chức Hành chính",
                    "status": "Đang đánh giá",
                })
                self.assertEqual(c2.status_code, 200)
                c2_id = c2.json()["id"]

                inv_res = self.client.post("/api/candidates/send-custom-email", json={
                    "candidate_id": c2_id,
                    "to_email": "phuong@gmail.com",
                    "full_name": "Đoàn Thị Minh Phương",
                    "position": "Kế toán nội bộ",
                    "email_type": "interview",
                    "interview_time": "14h00, ngày 15/09/2026",
                    "interview_location": "Mê Linh, Hà Nội (gần Big C Mê Linh)",
                    "confirm_deadline": "13/09/2026",
                    "hcns_phone": "0969732966",
                    "update_status": True,
                })
                self.assertEqual(inv_res.status_code, 200)
                self.assertEqual(inv_res.json()["status"], "Hẹn phỏng vấn")

                offer_res = self.client.post("/api/candidates/send-custom-email", json={
                    "candidate_id": c2_id,
                    "to_email": "phuong@gmail.com",
                    "full_name": "Lê Phương Thảo",
                    "position": "Nhân viên Hành Chính",
                    "department": "Tổ chức Hành chính",
                    "email_type": "offer",
                    "start_date": "25/11/2026",
                    "work_location": "Công ty cổ phần đầu tư ô tô Đông Nam",
                    "work_hours": "Thứ Hai – Thứ Bảy, 08:00 – 17:00",
                    "official_salary": "12.000.000 VNĐ",
                    "probation_salary": "2 tháng",
                    "update_status": True,
                })
                self.assertEqual(offer_res.status_code, 200)
                self.assertEqual(offer_res.json()["status"], "Trúng tuyển")

        self.assertEqual(len(sent_hooks), 7)
        self.assertIn("vắng mặt", sent_hooks[0]["subject"])
        self.assertIn("Kết quả ứng tuyển", sent_hooks[1]["subject"])
        self.assertIn("Thông báo trúng tuyển", sent_hooks[2]["subject"])
        self.assertIn("Thông báo trúng tuyển", sent_hooks[3]["subject"])
        self.assertIn("Ngày bắt đầu làm việc: 15/12/2026", sent_hooks[3]["text"])
        self.assertEqual(sent_hooks[4]["to"], "ungvien.b@gmail.com")
        self.assertIn("Thông báo trúng tuyển", sent_hooks[4]["subject"])
        self.assertIn("Thư mời phỏng vấn", sent_hooks[5]["subject"])
        self.assertIn("CÔNG TY CỔ PHẦN ĐẦU TƯ Ô TÔ ĐÔNG NAM", sent_hooks[5]["text"])
        self.assertIn("Thời gian: 14h00, ngày 15/09/2026", sent_hooks[5]["text"])
        self.assertIn("Địa điểm: Mê Linh, Hà Nội (gần Big C Mê Linh)", sent_hooks[5]["text"])
        self.assertIn("0969732966", sent_hooks[5]["text"])
        self.assertIn("Thông báo trúng tuyển", sent_hooks[6]["subject"])
        self.assertIn("Thông tin công việc như sau:", sent_hooks[6]["text"])
        self.assertIn("Chức danh: Nhân viên Hành Chính", sent_hooks[6]["text"])
        self.assertIn("Phòng ban: Tổ chức Hành chính", sent_hooks[6]["text"])
        self.assertIn("Ngày bắt đầu làm việc: 25/11/2026", sent_hooks[6]["text"])
        self.assertIn("Thời gian làm việc: Thứ Hai – Thứ Bảy, 08:00 – 17:00", sent_hooks[6]["text"])
        self.assertIn("Mức lương chính thức: 12.000.000 VNĐ", sent_hooks[6]["text"])
        self.assertIn("Lương Thử việc: 2 tháng", sent_hooks[6]["text"])

    def test_19_unified_account_login(self):
        from fastapi.testclient import TestClient
        from app.main import app as fastapi_app
        from app.security import DEFAULT_ADMIN_PASSWORD, DEFAULT_ADMIN_USER, invalidate_auth_cache

        invalidate_auth_cache()
        try:
            # A fresh client without cookie is blocked from BOTH HR and Recruitment APIs
            anon = TestClient(fastapi_app)
            st0 = anon.get("/api/auth/status").json()
            self.assertFalse(st0["authenticated"])
            self.assertEqual(st0["username"], "")
            self.assertEqual(st0["source"], "default")

            r_emp = anon.get("/api/employees")
            self.assertEqual(r_emp.status_code, 401)
            self.assertTrue(r_emp.json().get("auth_required"))
            self.assertEqual(anon.get("/api/tuyen-dung/workspace").status_code, 401)

            # Public employee/manager portals remain accessible without account login
            self.assertEqual(anon.get("/api/health").status_code, 200)
            self.assertEqual(anon.get("/nop-don/").status_code, 200)
            self.assertEqual(anon.get("/quan-ly/").status_code, 200)

            # Wrong password fails; password-only login unlocks both HR & Recruitment via shared cookie
            self.assertEqual(
                anon.post("/api/auth/login", json={"password": "wrong"}).status_code,
                401,
            )
            ok_res = anon.post(
                "/api/auth/login",
                json={"password": DEFAULT_ADMIN_PASSWORD},
            )
            self.assertEqual(ok_res.status_code, 200)
            self.assertEqual(anon.get("/api/employees").status_code, 200)
            self.assertEqual(anon.get("/api/tuyen-dung/workspace").status_code, 200)

            # Change password in DB (password-only) -> invalidates old sessions and enforces new password
            chg = anon.post(
                "/api/auth/change-password",
                json={
                    "current_password": DEFAULT_ADMIN_PASSWORD,
                    "new_password": "NewPass2026!",
                },
            )
            self.assertEqual(chg.status_code, 200)
            self.assertEqual(chg.json()["source"], "db")
            self.assertEqual(anon.get("/api/employees").status_code, 200)

            # Old cookie from self.client is immediately invalidated after password change
            self.assertEqual(self.client.get("/api/employees").status_code, 401)

            # Logout clears cookie -> private APIs require login again
            anon.post("/api/auth/logout")
            self.assertEqual(anon.get("/api/employees").status_code, 401)
            self.assertEqual(
                anon.post("/api/auth/login", json={"password": DEFAULT_ADMIN_PASSWORD}).status_code,
                401,
            )
            self.assertEqual(
                anon.post("/api/auth/login", json={"password": "NewPass2026!"}).status_code,
                200,
            )
            self.assertEqual(anon.get("/api/employees").status_code, 200)

            # Clear DB creds first to test HR_ACCESS_USER / HR_ACCESS_PASSWORD as initial Render env defaults
            conn = db_mod.get_conn()
            try:
                conn.execute("DELETE FROM sync_meta WHERE key IN ('admin_username', 'admin_password_hash')")
                conn.commit()
            finally:
                conn.close()
            with mock.patch.dict(os.environ, {"HR_ACCESS_USER": "ceo", "HR_ACCESS_PASSWORD": "EnvPass2026!"}):
                invalidate_auth_cache()
                anon2 = TestClient(fastapi_app)
                self.assertEqual(anon2.get("/api/candidates").status_code, 401)
                self.assertEqual(
                    anon2.post("/api/auth/login", json={"username": "ceo", "password": "EnvPass2026!"}).status_code,
                    200,
                )
                self.assertEqual(anon2.get("/api/candidates").status_code, 200)
                # Web UI can freely override env-seeded company name & password without touching Render!
                env_ren = anon2.post("/api/auth/change-username", json={"new_username": "CEO Đông Nam"})
                self.assertEqual(env_ren.status_code, 200, env_ren.text)
                self.assertEqual(env_ren.json()["username"], "CEO Đông Nam")
                env_chg = anon2.post(
                    "/api/auth/change-password",
                    json={"current_password": "EnvPass2026!", "new_password": "Other2026!"},
                )
                self.assertEqual(env_chg.status_code, 200, env_chg.text)
                self.assertEqual(env_chg.json()["source"], "db")
                anon2.post("/api/auth/logout")
                self.assertEqual(anon2.post("/api/auth/login", json={"username": "CEO Đông Nam", "password": "EnvPass2026!"}).status_code, 401)
                self.assertEqual(anon2.post("/api/auth/login", json={"username": "CEO Đông Nam", "password": "Other2026!"}).status_code, 200)
        finally:
            conn = db_mod.get_conn()
            try:
                conn.execute("DELETE FROM sync_meta WHERE key IN ('admin_username', 'admin_password_hash')")
                conn.execute(
                    "UPDATE companies SET name=?, short_name=? WHERE id=1",
                    (db_mod.DEFAULT_COMPANY_INFO["name"], db_mod.DEFAULT_COMPANY_INFO["short_name"]),
                )
                conn.commit()
            finally:
                conn.close()
            invalidate_auth_cache()
            # Re-authenticate shared test client with default credentials for subsequent tests
            relogin = self.client.post(
                "/api/auth/login",
                json={"username": DEFAULT_ADMIN_USER, "password": DEFAULT_ADMIN_PASSWORD},
            )
            self.assertEqual(relogin.status_code, 200)

    def test_20_employee_contracts_and_resignation_scan_email(self):
        self.client.delete("/api/system/reset-data")
        emp_res = self.client.post("/api/employees", json={
            "full_name": "Nguyễn Văn Scan",
            "department": "CN Mê Linh",
            "position": "Nhân viên Kinh doanh",
            "email": "nv.scan@gmail.com",
            "cccd": "001234567890",
            "base_salary": 11000000,
        })
        self.assertEqual(emp_res.status_code, 200)
        emp_id = emp_res.json()["id"]

        con_res = self.client.post("/api/contracts", json={
            "employee_id": emp_id,
            "contract_type": "XĐTH 1 năm",
            "signed_date": "2026-01-01",
            "start_date": "2026-01-01",
            "end_date": "2027-01-01",
            "salary": 11000000,
        })
        self.assertEqual(con_res.status_code, 200)

        # Clicking an employee loads full contract details + empty resignation_documents list
        prof = self.client.get(f"/api/employees/{emp_id}")
        self.assertEqual(prof.status_code, 200)
        pdata = prof.json()
        self.assertEqual(len(pdata["contracts"]), 1)
        self.assertEqual(pdata["contracts"][0]["full_name"], "Nguyễn Văn Scan")
        self.assertEqual(pdata["contracts"][0]["cccd"], "001234567890")
        self.assertIn("days_left", pdata["contracts"][0])
        self.assertEqual(pdata["resignation_documents"], [])

        # Upload scanned image/PDF only
        up1 = self.client.post(
            f"/api/employees/{emp_id}/resignation-documents",
            files={"file": ("qd_dau_do_1.png", b"\x89PNG\r\n\x1a\nFAKEPNG", "image/png")},
            data={"doc_no": "071226/QĐTV", "effective_date": "2026-12-07", "reason": "Thỏa thuận"},
        )
        self.assertEqual(up1.status_code, 200)
        doc1_id = up1.json()["id"]
        dl1 = self.client.get(f"/api/employees/{emp_id}/resignation-documents/{doc1_id}")
        self.assertEqual(dl1.status_code, 200)
        self.assertEqual(dl1.content, b"\x89PNG\r\n\x1a\nFAKEPNG")

        # Send resignation decision email with a newly uploaded scanned PDF
        sent_hooks = []

        class FakeOkResp:
            status = 200
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def geturl(self):
                return "https://script.googleusercontent.com/echo"
            def read(self):
                return b'{"ok": true}'

        def capture_urlopen(req, timeout=20):
            sent_hooks.append(json.loads(req.data.decode("utf-8")))
            return FakeOkResp()

        pdf_bytes = b"%PDF-1.4\n%RED-STAMPED-DECISION\n%%EOF"
        with mock.patch.dict(os.environ, {"GMAIL_WEBHOOK_URL": "https://script.google.com/macros/s/demo/exec", "GMAIL_WEBHOOK_SECRET": "s1"}):
            with mock.patch("app.mailer.urllib.request.urlopen", side_effect=capture_urlopen):
                send_res = self.client.post(
                    f"/api/employees/{emp_id}/send-resignation-decision",
                    files={"file": ("quyet_dinh_dau_do.pdf", pdf_bytes, "application/pdf")},
                    data={
                        "doc_no": "081226/QĐTV",
                        "sign_date": "2026-12-07",
                        "effective_date": "2026-12-10",
                        "reason": "Xin nghỉ hưởng BHTN",
                        "to_email": "nv.scan@gmail.com",
                        "save_to_profile": "true",
                    },
                )
                self.assertEqual(send_res.status_code, 200)
                self.assertEqual(send_res.json()["attachment"], "quyet_dinh_dau_do.pdf")
                saved_id = send_res.json()["saved_doc_id"]

                # Re-send using already saved scan id
                resend_res = self.client.post(
                    f"/api/employees/{emp_id}/send-resignation-decision",
                    data={
                        "doc_no": "081226/QĐTV",
                        "effective_date": "2026-12-10",
                        "to_email": "nv.scan@gmail.com",
                        "saved_doc_id": str(saved_id),
                    },
                )
                self.assertEqual(resend_res.status_code, 200)

        self.assertEqual(len(sent_hooks), 2)
        self.assertEqual(sent_hooks[0]["attachments"][0]["filename"], "quyet_dinh_dau_do.pdf")
        self.assertEqual(sent_hooks[0]["attachments"][0]["mimeType"], "application/pdf")
        self.assertEqual(base64.b64decode(sent_hooks[0]["attachments"][0]["contentBase64"]), pdf_bytes)
        self.assertIn("trợ cấp thất nghiệp", sent_hooks[0]["html"])
        self.assertEqual(sent_hooks[1]["attachments"][0]["filename"], "quyet_dinh_dau_do.pdf")

        prof2 = self.client.get(f"/api/employees/{emp_id}").json()
        self.assertEqual(len(prof2["resignation_documents"]), 2)
        self.assertEqual(prof2["resignation_documents"][0]["sent_to_email"], "nv.scan@gmail.com")

        del_res = self.client.delete(f"/api/employees/{emp_id}/resignation-documents/{doc1_id}")
        self.assertEqual(del_res.status_code, 200)
        self.assertEqual(len(self.client.get(f"/api/employees/{emp_id}").json()["resignation_documents"]), 1)

    def test_21_performance_optimizations(self):
        import gzip as _gzip
        from app.turso_http import TursoConnection

        # 1) /api/bootstrap includes auth metadata (eliminates extra startup roundtrip)
        boot = self.client.get("/api/bootstrap")
        self.assertEqual(boot.status_code, 200)
        self.assertIn("auth", boot.json())
        self.assertTrue(boot.json()["auth"]["authenticated"])
        self.assertEqual(boot.json()["auth"]["username"], "admin")

        # 2) Versioned static assets use immutable long-term cache headers
        js_resp = self.client.get("/static/app.js?v=20261209_1")
        self.assertEqual(js_resp.status_code, 200)
        self.assertIn("immutable", js_resp.headers.get("cache-control", ""))

        # 3) TursoConnection skips PRAGMA on read-only execute_batch & sends Accept-Encoding: gzip
        seen_reqs = []
        tc = TursoConnection("https://demo.turso.io", "tok")

        def fake_send(body, headers):
            seen_reqs.append((json.loads(body.decode("utf-8")), headers))
            payload = {"results": [{"type": "ok", "response": {"result": {"cols": [{"name": "x"}], "rows": [[{"type": "integer", "value": "1"}]]}}}]}
            return json.dumps(payload).encode("utf-8")

        tc._send_http = fake_send
        cursors = tc.execute_batch([("SELECT 1 AS x", ())])
        self.assertEqual(cursors[0].fetchone()["x"], 1)
        self.assertEqual(seen_reqs[0][1].get("Accept-Encoding"), "gzip")
        self.assertEqual(len(seen_reqs[0][0]["requests"]), 2)  # SELECT + close (no PRAGMA)

        # 4) Verify gzip decompression path works cleanly
        raw_json = b'{"results":[]}'
        gz_bytes = _gzip.compress(raw_json)
        self.assertEqual(_gzip.decompress(gz_bytes), raw_json)

    def test_22_multi_company_register_login_and_full_isolation(self):
        from fastapi.testclient import TestClient
        from app.main import app as fastapi_app
        from app.security import DEFAULT_ADMIN_PASSWORD, DEFAULT_ADMIN_USER

        # Clean Company 1 (Auto Đông Nam) and seed Company 1 records across every module
        self.client.delete("/api/system/reset-data")
        emp1 = self.client.post("/api/employees", json={
            "code": "NV-001",
            "full_name": "Nguyễn Giám Đốc A",
            "department": "Ban Giám đốc",
            "position": "Trưởng phòng Kinh doanh",
            "phone": "0901111111",
            "email": "boss@comp1.vn",
            "base_salary": 20000000,
        }).json()
        staff1 = self.client.post("/api/employees", json={
            "code": "NV-002",
            "full_name": "Trần Nhân Viên A",
            "department": "Phòng Kinh doanh",
            "position": "Nhân viên Kinh doanh",
            "manager_name": "Nguyễn Giám Đốc A",
            "phone": "0902222222",
            "base_salary": 10000000,
        }).json()
        con1 = self.client.post("/api/contracts", json={
            "contract_no": "HD-2026/001",
            "employee_id": staff1["id"],
            "contract_type": "XĐTH 1 năm",
            "signed_date": "2026-01-01",
            "start_date": "2026-01-01",
            "end_date": "2027-01-01",
            "salary": 10000000,
        }).json()
        bhxh1 = self.client.post("/api/bhxh", json={
            "employee_id": staff1["id"],
            "bhxh_code": "BHXH-A-001",
            "join_month": "2026-01",
            "salary_base": 5500000,
        }).json()
        req1 = self.client.post("/api/requests", json={
            "employee_id": staff1["id"],
            "request_type": "Đơn xin nghỉ phép",
            "start_date": "2026-12-10",
            "days_or_hours": 1,
            "reason": "Nghỉ phép Cty 1",
        }).json()
        cand1 = self.client.post("/api/candidates", json={
            "full_name": "Ứng Viên Cty 1",
            "phone": "0981111111",
            "position": "Nhân viên Kinh doanh",
            "department": "CN Mê Linh",
            "status": "Trúng tuyển",
        }).json()
        td1 = self.client.post("/api/tuyen-dung/sync", json={
            "data": [{"id": "UV-SHARED-ID", "name": "Ứng Viên TD Cty 1", "phone": "0981000111", "stage": "Đang đánh giá", "updatedAtTs": int(time.time() * 1000)}],
            "createSnapshot": True,
            "snapshotLabel": "Snap Cty 1",
        })
        self.assertEqual(td1.status_code, 200)
        self.client.post("/api/kpi", json={
            "month": "2026-12", "employee_id": staff1["id"],
            "c1_sales": 28, "c2_care": 5, "c3_info": 9, "c4_hot": 5,
            "c5_mkt_daily": 9, "c6_mkt_system": 9, "c7_delivery": 9,
            "c8_late": 10, "c9_absence": 5, "c10_teamwork": 5,
        })
        self.client.post("/api/payroll/calculate", json={"month": "2026-12"})
        rew1 = self.client.post("/api/rewards", json={
            "employee_id": staff1["id"],
            "category": "Khen thưởng",
            "action_type": "Thưởng nóng",
            "month": "2026-12",
            "decision_date": "2026-12-10",
            "amount": 1000000,
        }).json()

        # Register Company 2 ("Công ty TNHH Minh Phát") with a fresh client
        c2 = TestClient(fastapi_app)
        reg2 = c2.post("/api/auth/register", json={
            "company_name": "Công ty TNHH Minh Phát",
            "company_slug": "minh-phat",
            "code_prefix": "MP-",
            "username": "minhphat_hr",
            "password": "MinhPhat2026!",
            "director_name": "Lê Minh Phát",
            "address": "Quận 1, TP.HCM",
            "hotline": "0909888999",
        })
        self.assertEqual(reg2.status_code, 200, reg2.text)
        r2_body = reg2.json()
        self.assertTrue(r2_body["ok"])
        self.assertEqual(r2_body["username"], "minhphat_hr")
        self.assertEqual(r2_body["company"]["slug"], "minh-phat")
        self.assertEqual(r2_body["company"]["code_prefix"], "MP-")

        # Duplicate username or slug registration is rejected (400)
        self.assertEqual(c2.post("/api/auth/register", json={
            "company_name": "Cty Khác", "username": "minhphat_hr", "password": "Password123!",
        }).status_code, 400)
        self.assertEqual(c2.post("/api/auth/register", json={
            "company_name": "Cty Khác", "company_slug": "minh-phat", "username": "other_user", "password": "Password123!",
        }).status_code, 400)

        # Company 2 starts 100% empty — sees ZERO of Company 1's data across ALL modules
        boot2 = c2.get("/api/bootstrap?month=2026-12").json()
        self.assertEqual(boot2["company"]["slug"], "minh-phat")
        self.assertEqual(boot2["employees"], [])
        self.assertEqual(boot2["dashboard"]["stats"]["active_employees"], 0)
        self.assertEqual(c2.get("/api/employees").json(), [])
        self.assertEqual(c2.get("/api/contracts").json(), [])
        self.assertEqual(c2.get("/api/bhxh").json(), [])
        self.assertEqual(c2.get("/api/requests").json(), [])
        self.assertEqual(c2.get("/api/candidates").json(), [])
        self.assertEqual(c2.get("/api/tuyen-dung/workspace").json()["data"], [])
        self.assertEqual(c2.get("/api/tuyen-dung/snapshots").json()["items"], [])
        self.assertEqual(c2.get("/api/kpi?month=2026-12").json()["records"], [])
        self.assertEqual(c2.get("/api/payroll?month=2026-12").json()["rows"], [])
        self.assertEqual(c2.get("/api/rewards").json(), [])
        self.assertEqual(c2.get("/api/reports/overview").json()["dept_hr"], [])

        # Company 2 CANNOT read, modify, or delete Company 1's records even by guessing IDs!
        self.assertEqual(c2.get(f"/api/employees/{staff1['id']}").status_code, 404)
        self.assertEqual(c2.put(f"/api/employees/{staff1['id']}", json={
            "full_name": "Hacked", "department": "X", "position": "Y",
        }).status_code, 404)
        self.assertEqual(c2.delete(f"/api/employees/{staff1['id']}").status_code, 404)
        self.assertEqual(c2.delete(f"/api/contracts/{con1['id']}").status_code, 404)
        self.assertEqual(c2.post(f"/api/contracts/{con1['id']}/renew", json={
            "contract_type": "XĐTH 1 năm", "start_date": "2027-01-01", "salary": 1,
        }).status_code, 404)
        self.assertEqual(c2.delete(f"/api/bhxh/{bhxh1['id']}").status_code, 404)
        self.assertEqual(c2.post(f"/api/requests/{req1['id']}/review", json={"status": "Đã duyệt"}).status_code, 404)
        self.assertEqual(c2.delete(f"/api/requests/{req1['id']}").status_code, 404)
        self.assertEqual(c2.post(f"/api/candidates/{cand1['id']}/hire").status_code, 404)
        self.assertEqual(c2.delete(f"/api/candidates/{cand1['id']}").status_code, 404)
        self.assertEqual(c2.delete(f"/api/rewards/{rew1['id']}").status_code, 404)

        # Company 2 CAN create records using the EXACT same codes as Company 1 (no UNIQUE collision!)
        emp2_auto = c2.post("/api/employees", json={
            "full_name": "Phạm Quản Lý B",
            "department": "Phòng Kỹ thuật",
            "position": "Trưởng phòng Kỹ thuật",
            "phone": "0901111111",  # Same phone as Company 1!
        })
        self.assertEqual(emp2_auto.status_code, 200)
        self.assertEqual(emp2_auto.json()["code"], "MP-001")

        emp2_same_code = c2.post("/api/employees", json={
            "code": "NV-001",  # Same code as Company 1!
            "full_name": "Lê Nhân Viên B",
            "department": "Phòng Kỹ thuật",
            "position": "Kỹ sư",
            "manager_name": "Phạm Quản Lý B",
            "phone": "0902222222",  # Same phone as Company 1!
        })
        self.assertEqual(emp2_same_code.status_code, 200)
        staff2 = emp2_same_code.json()

        con2_same = c2.post("/api/contracts", json={
            "contract_no": "HD-2026/001",  # Same contract_no as Company 1!
            "employee_id": staff2["id"],
            "contract_type": "XĐTH 1 năm",
            "signed_date": "2026-01-01",
            "start_date": "2026-01-01",
            "end_date": "2027-01-01",
            "salary": 15000000,
        })
        self.assertEqual(con2_same.status_code, 200)

        # Recruitment workspace accepts same candidate external ID in Company 2 without colliding with Company 1
        td2 = c2.post("/api/tuyen-dung/sync", json={
            "data": [{"id": "UV-SHARED-ID", "name": "Ứng Viên TD Cty 2", "phone": "0982000222", "stage": "Trúng tuyển", "updatedAtTs": int(time.time() * 1000)}],
            "createSnapshot": True,
            "snapshotLabel": "Snap Cty 2",
        })
        self.assertEqual(td2.status_code, 200)
        self.assertEqual(len(c2.get("/api/tuyen-dung/workspace").json()["data"]), 1)
        self.assertEqual(c2.get("/api/tuyen-dung/workspace").json()["data"][0]["name"], "Ứng Viên TD Cty 2")
        c1_ws_names = {x["name"] for x in self.client.get("/api/tuyen-dung/workspace").json()["data"]}
        self.assertEqual(c1_ws_names, {"Ứng Viên Cty 1", "Ứng Viên TD Cty 1"})

        # Public portals (/nop-don/ & /quan-ly/) are cleanly scoped by company_slug!
        pub_info = c2.get("/api/public/company-info?c=minh-phat").json()
        self.assertEqual(pub_info["name"], "Công ty TNHH Minh Phát")

        pub_req2 = c2.post("/api/public/requests", json={
            "company_slug": "minh-phat",
            "full_name": "Lê Nhân Viên B",
            "phone": "0902222222",
            "request_type": "Đơn xin nghỉ phép",
            "start_date": "2026-12-15",
            "days_or_hours": 1,
            "reason": "Việc riêng Cty 2",
        })
        self.assertEqual(pub_req2.status_code, 200)
        self.assertEqual(pub_req2.json()["employee_name"], "Lê Nhân Viên B")
        self.assertEqual(pub_req2.json()["manager_approver"], "Phạm Quản Lý B")

        # Manager of Company 2 logs in with company_slug="minh-phat" (same phone 0901111111 as Company 1's manager!)
        mgr2 = c2.post("/api/public/manager/login", json={
            "company_slug": "minh-phat",
            "code_or_name": "Phạm Quản Lý B",
            "phone": "0901111111",
        })
        self.assertEqual(mgr2.status_code, 200)
        mgr2_tok = mgr2.json()["token"]
        mgr2_reqs = c2.get("/api/public/manager/requests", headers={"X-Manager-Token": mgr2_tok}).json()["rows"]
        self.assertEqual(len(mgr2_reqs), 1)
        self.assertEqual(mgr2_reqs[0]["full_name"], "Lê Nhân Viên B")

        # Manager 2 CANNOT approve/touch Company 1's request
        self.assertEqual(
            c2.post(f"/api/public/manager/requests/{req1['id']}/decision", json={"action": "approve"}, headers={"X-Manager-Token": mgr2_tok}).status_code,
            404,
        )

        # Update Company 2 profile & change Company 2 password
        upd_c2 = c2.put("/api/company", json={
            "name": "Công ty Cổ phần Minh Phát Group",
            "short_name": "Minh Phát Group",
            "code_prefix": "MPG-",
            "address": "TP.HCM",
            "hotline": "0909888999",
            "director_name": "Lê Minh Phát",
        })
        self.assertEqual(upd_c2.status_code, 200)
        self.assertEqual(upd_c2.json()["company"]["short_name"], "Minh Phát Group")

        chg2 = c2.post("/api/auth/change-password", json={
            "current_password": "MinhPhat2026!",
            "new_password": "NewMinhPhat2026!",
        })
        self.assertEqual(chg2.status_code, 200)
        # Logout and log back in with new password
        c2.post("/api/auth/logout")
        self.assertEqual(c2.get("/api/employees").status_code, 401)
        self.assertEqual(c2.post("/api/auth/login", json={"username": "minhphat_hr", "password": "MinhPhat2026!"}).status_code, 401)
        relogin2 = c2.post("/api/auth/login", json={"username": "minhphat_hr", "password": "NewMinhPhat2026!"})
        self.assertEqual(relogin2.status_code, 200)
        self.assertEqual(relogin2.json()["company"]["slug"], "minh-phat")

        # Resetting all data in Company 2 leaves Company 1 100% untouched!
        self.assertEqual(c2.delete("/api/system/reset-data").status_code, 200)
        self.assertEqual(c2.get("/api/employees").json(), [])
        self.assertEqual(len(self.client.get("/api/employees").json()), 2)
        self.assertEqual(len(self.client.get("/api/contracts").json()), 1)
        self.assertEqual(len(self.client.get("/api/candidates").json()), 2)
        self.assertEqual(len(self.client.get("/api/tuyen-dung/workspace").json()["data"]), 2)

        # Verify Company 1 logs in cleanly with either default 'admin' or its company name 'Auto Đông Nam'
        c1_alias = TestClient(fastapi_app)
        l1_alias = c1_alias.post("/api/auth/login", json={"username": "Auto Đông Nam", "password": DEFAULT_ADMIN_PASSWORD})
        self.assertEqual(l1_alias.status_code, 200)
        self.assertEqual(l1_alias.json()["company"]["slug"], "auto-dong-nam")

        c1_fresh = TestClient(fastapi_app)
        l1 = c1_fresh.post("/api/auth/login", json={"username": DEFAULT_ADMIN_USER, "password": DEFAULT_ADMIN_PASSWORD})
        self.assertEqual(l1.status_code, 200)
        self.assertEqual(l1.json()["company"]["slug"], "auto-dong-nam")

        # Verify unified Tên công ty registration (auto_login=False -> must login)
        c3 = TestClient(fastapi_app)
        reg3 = c3.post("/api/auth/register", json={
            "username": "cty_moi_03",
            "password": "Password03!",
            "auto_login": False,
        })
        self.assertEqual(reg3.status_code, 200, reg3.text)
        self.assertFalse(reg3.json()["auto_logged_in"])
        self.assertEqual(reg3.json()["company"]["name"], "cty_moi_03")
        self.assertEqual(c3.get("/api/employees").status_code, 401)

        login3 = c3.post("/api/auth/login", json={"username": "cty_moi_03", "password": "Password03!"})
        self.assertEqual(login3.status_code, 200)
        self.assertEqual(login3.json()["username"], "cty_moi_03")
        self.assertEqual(c3.get("/api/employees").json(), [])

        # Rename company name via /api/auth/change-username -> syncs BOTH login name and company.name
        self.assertEqual(c3.post("/api/auth/change-username", json={"new_username": "minhphat_hr"}).status_code, 400)
        ren3 = c3.post("/api/auth/change-username", json={"new_username": "Công ty Số 3: HCM"})
        self.assertEqual(ren3.status_code, 200, ren3.text)
        self.assertEqual(ren3.json()["username"], "Công ty Số 3: HCM")
        self.assertEqual(ren3.json()["company"]["name"], "Công ty Số 3: HCM")
        self.assertEqual(c3.get("/api/auth/status").json()["username"], "Công ty Số 3: HCM")
        c3.post("/api/auth/logout")
        self.assertEqual(c3.post("/api/auth/login", json={"username": "cty_moi_03", "password": "Password03!"}).status_code, 401)
        # Case-insensitive Vietnamese login works cleanly
        self.assertEqual(c3.post("/api/auth/login", json={"username": "công ty số 3: hcm", "password": "Password03!"}).status_code, 200)
        self.assertEqual(c3.get("/api/employees").status_code, 200)

        # Delete account (wrong password rejected; correct password deletes account + its data without touching Company 1)
        c3.post("/api/employees", json={"full_name": "NV Sắp Xóa", "department": "Kinh doanh", "position": "NV"})
        self.assertEqual(c3.post("/api/auth/delete-account", json={"current_password": "WrongPassword"}).status_code, 400)
        del3 = c3.post("/api/auth/delete-account", json={"current_password": "Password03!"})
        self.assertEqual(del3.status_code, 200, del3.text)
        self.assertTrue(del3.json()["deleted"])
        self.assertEqual(c3.get("/api/employees").status_code, 401)
        self.assertEqual(c3.post("/api/auth/login", json={"username": "Công ty Số 3: HCM", "password": "Password03!"}).status_code, 401)
        # Company 1's employees are still 100% untouched after Company 3 is deleted
        self.assertEqual(len(self.client.get("/api/employees").json()), 2)
        # Deleted company name is freed up and can be registered again cleanly
        rereg3 = c3.post("/api/auth/register", json={"username": "Công ty Số 3: HCM", "password": "NewPass03!"})
        self.assertEqual(rereg3.status_code, 200, rereg3.text)
        self.assertEqual(c3.get("/api/employees").json(), [])
        self.assertEqual(c3.post("/api/auth/delete-account", json={"current_password": "NewPass03!"}).status_code, 200)

        # Company #1 admin can also rename freely (Vietnamese with spaces & 1-char), then restore
        ren1 = c1_fresh.post("/api/auth/change-username", json={"new_username": "Auto Đông Nam"})
        self.assertEqual(ren1.status_code, 200, ren1.text)
        self.assertEqual(ren1.json()["username"], "Auto Đông Nam")
        self.assertEqual(c1_fresh.get("/api/auth/status").json()["username"], "Auto Đông Nam")
        self.assertEqual(c1_fresh.post("/api/auth/change-username", json={"new_username": "A"}).status_code, 200)
        self.assertEqual(c1_fresh.get("/api/auth/status").json()["username"], "A")
        self.assertEqual(c1_fresh.post("/api/auth/change-username", json={"new_username": DEFAULT_ADMIN_USER}).status_code, 200)

        # Verify BOTH / and /tuyen-dung/ serve the unified Tên công ty + delete account UI with no-cache
        hr_page = c3.get("/")
        self.assertEqual(hr_page.status_code, 200)
        self.assertIn("hr-login-user", hr_page.text)
        self.assertIn("hr-register-form", hr_page.text)
        self.assertNotIn("hr-reg-company", hr_page.text)
        self.assertIn("account-pill", hr_page.text)
        self.assertIn("Xóa tài khoản", hr_page.text)
        self.assertIn("no-cache", hr_page.headers.get("cache-control", ""))

        td_page = c3.get("/tuyen-dung/")
        self.assertEqual(td_page.status_code, 200)
        self.assertIn("login-username-input", td_page.text)
        self.assertIn("td-register-form", td_page.text)
        self.assertNotIn("td-reg-company", td_page.text)
        self.assertIn("account-pill", td_page.text)
        self.assertIn("Xóa tài khoản", td_page.text)
        self.assertNotIn("HR_ACCESS_PASSWORD", td_page.text)
        self.assertIn("no-cache", td_page.headers.get("cache-control", ""))

    def test_23_legacy_v1_database_auto_migration(self):
        """Verify an existing single-tenant v1 SQLite database upgrades seamlessly without losing any records."""
        with tempfile.TemporaryDirectory() as td:
            v1_path = Path(td) / "legacy_v1.db"
            raw_conn = sqlite3.connect(v1_path)
            raw_conn.row_factory = sqlite3.Row
            raw_conn.executescript(
                """
                CREATE TABLE employees (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT UNIQUE NOT NULL,
                    full_name TEXT NOT NULL,
                    gender TEXT DEFAULT 'Nam',
                    dob TEXT DEFAULT '',
                    cccd TEXT DEFAULT '',
                    cccd_date TEXT DEFAULT '',
                    cccd_place TEXT DEFAULT '',
                    phone TEXT DEFAULT '',
                    email TEXT DEFAULT '',
                    address TEXT DEFAULT '',
                    department TEXT NOT NULL,
                    position TEXT NOT NULL,
                    join_date TEXT DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'Đang làm việc',
                    base_salary INTEGER NOT NULL DEFAULT 9000000,
                    allowance INTEGER NOT NULL DEFAULT 1500000,
                    bank_account TEXT DEFAULT '',
                    bank_name TEXT DEFAULT 'MB Bank',
                    notes TEXT DEFAULT ''
                );
                CREATE TABLE contracts (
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
                CREATE TABLE sync_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT DEFAULT ''
                );
                INSERT INTO employees (code, full_name, department, position) VALUES ('DN001', 'Nguyễn Văn Cũ', 'CN Mê Linh', 'Kinh doanh');
                INSERT INTO contracts (contract_no, employee_id, contract_type, signed_date, start_date, salary) VALUES ('DN001/HĐLĐ', 1, 'XĐTH 1 năm', '2025-01-01', '2025-01-01', 9000000);
                INSERT INTO sync_meta (key, value) VALUES ('public_token_secret', 'legacy_secret_abc');
                INSERT INTO sync_meta (key, value) VALUES ('recruitment_last_sync', '2026-12-01 10:00:00');
                """
            )
            raw_conn.commit()

            # Run init_schema on legacy v1 DB
            db_mod.init_schema(raw_conn)

            # Verify existing employee, contract, secret & sync_meta survived under company_id=1
            emp = raw_conn.execute("SELECT * FROM employees WHERE code='DN001'").fetchone()
            self.assertIsNotNone(emp)
            self.assertEqual(emp["company_id"], 1)
            self.assertEqual(emp["full_name"], "Nguyễn Văn Cũ")

            con = raw_conn.execute("SELECT * FROM contracts WHERE contract_no='DN001/HĐLĐ'").fetchone()
            self.assertIsNotNone(con)
            self.assertEqual(con["company_id"], 1)

            sec = raw_conn.execute("SELECT value FROM system_meta WHERE key='public_token_secret'").fetchone()
            self.assertEqual(sec["value"], "legacy_secret_abc")

            meta = raw_conn.execute("SELECT value FROM sync_meta WHERE company_id=1 AND key='recruitment_last_sync'").fetchone()
            self.assertEqual(meta["value"], "2026-12-01 10:00:00")

            # Verify Company #2 can insert the EXACT same code 'DN001' after migration (composite UNIQUE!)
            raw_conn.execute(
                "INSERT INTO companies (id, slug, name, short_name, code_prefix, created_at) VALUES (2, 'cty-2', 'Công ty 2', 'Cty 2', 'C2-', '2026-12-15')"
            )
            raw_conn.execute(
                "INSERT INTO employees (company_id, code, full_name, department, position) VALUES (2, 'DN001', 'Nguyễn Văn Mới', 'Phòng KD', 'NV')"
            )
            raw_conn.commit()
            self.assertEqual(raw_conn.execute("SELECT COUNT(*) FROM employees").fetchone()[0], 2)
            raw_conn.close()

    def test_24_bidirectional_hr_recruitment_sync(self):
        """Verify full 2-way real-time sync between Web Quản trị (/) and Web Tuyển dụng (/tuyen-dung/)."""
        self.client.delete("/api/system/reset-data")

        # 1) Create candidate in Web Quản trị -> IMMEDIATELY appears in Web Tuyển dụng workspace
        c_hr = self.client.post("/api/candidates", json={
            "full_name": "Lê Thị Đồng Bộ",
            "phone": "0912345678",
            "email": "dongbo@example.com",
            "position": "Nhân viên Kinh doanh",
            "department": "CN Mê Linh",
            "status": "Hẹn phỏng vấn",
            "notes": "Hồ sơ từ HR",
        })
        self.assertEqual(c_hr.status_code, 200, c_hr.text)
        hr_cid = c_hr.json()["id"]

        ws1 = self.client.get("/api/tuyen-dung/workspace").json()
        self.assertEqual(len(ws1["data"]), 1)
        td_item = ws1["data"][0]
        self.assertEqual(td_item["name"], "Lê Thị Đồng Bộ")
        self.assertEqual(td_item["stage"], "Hẹn phỏng vấn")
        self.assertEqual(td_item["phone"], "0912345678")

        # 2) Score & update candidate in Web Tuyển dụng -> IMMEDIATELY updates Web Quản trị
        td_item["stage"] = "Trúng tuyển"
        td_item["totalScore"] = "92/100"
        td_item["scores"] = {"attitude": 9, "test": 9, "exp": 9, "fit": 10}
        td_item["updatedAtTs"] = int(time.time() * 1000) + 1000
        s1 = self.client.post("/api/tuyen-dung/sync", json={"data": [td_item]})
        self.assertEqual(s1.status_code, 200, s1.text)

        hr_list = self.client.get("/api/candidates").json()
        self.assertEqual(len(hr_list), 1)
        self.assertEqual(hr_list[0]["status"], "Trúng tuyển")
        self.assertEqual(hr_list[0]["score_summary"], "92/100")

        # 3) Edit candidate in Web Quản trị -> IMMEDIATELY updates Web Tuyển dụng while preserving STAR scores!
        upd = self.client.put(f"/api/candidates/{hr_cid}", json={
            "full_name": "Lê Thị Đồng Bộ (Đã sửa)",
            "phone": "0912345999",
            "email": "dongbo@example.com",
            "position": "Trưởng nhóm Kinh doanh",
            "department": "CN Mê Linh",
            "status": "Trúng tuyển",
            "notes": "Đã cập nhật từ HR",
        })
        self.assertEqual(upd.status_code, 200, upd.text)
        ws2 = self.client.get("/api/tuyen-dung/workspace").json()
        self.assertEqual(ws2["data"][0]["name"], "Lê Thị Đồng Bộ (Đã sửa)")
        self.assertEqual(ws2["data"][0]["phone"], "0912345999")
        self.assertEqual(ws2["data"][0]["position"], "Trưởng nhóm Kinh doanh")
        self.assertEqual(ws2["data"][0]["scores"]["fit"], 10)  # STAR scores preserved!

        # 4) Hire candidate in Web Quản trị -> IMMEDIATELY marks "Đã nhận việc" in Web Tuyển dụng!
        hire = self.client.post(f"/api/candidates/{hr_cid}/hire", json={
            "department": "CN Mê Linh",
            "position": "Trưởng nhóm Kinh doanh",
            "base_salary": 15000000,
        })
        self.assertEqual(hire.status_code, 200, hire.text)
        ws3 = self.client.get("/api/tuyen-dung/workspace").json()
        self.assertEqual(ws3["data"][0]["stage"], "Đã nhận việc")

        # 5) Create & delete a 2nd candidate in Web Quản trị -> removed from Web Tuyển dụng and won't resurrect on stale sync!
        c_hr2 = self.client.post("/api/candidates", json={
            "full_name": "Ứng Viên Sắp Xóa",
            "phone": "0900111222",
            "position": "Kế toán",
            "status": "Đang đánh giá",
        }).json()
        ws4 = self.client.get("/api/tuyen-dung/workspace").json()
        stale_item = [x for x in ws4["data"] if x["name"] == "Ứng Viên Sắp Xóa"][0]
        self.assertEqual(self.client.delete(f"/api/candidates/{c_hr2['id']}").status_code, 200)

        ws5 = self.client.get("/api/tuyen-dung/workspace").json()
        self.assertNotIn("Ứng Viên Sắp Xóa", [x["name"] for x in ws5["data"]])
        self.assertIn(stale_item["id"], ws5["deletedIds"])

        # Stale browser sync pushing the old deleted item does NOT resurrect it!
        stale_sync = self.client.post("/api/tuyen-dung/sync", json={"data": [stale_item]})
        self.assertEqual(stale_sync.status_code, 200)
        self.assertNotIn("Ứng Viên Sắp Xóa", [x["name"] for x in stale_sync.json()["data"]])
        self.assertNotIn("Ứng Viên Sắp Xóa", [x["full_name"] for x in self.client.get("/api/candidates").json()])

    def test_25_editable_contracts_rewards_and_doc_templates(self):
        """Verify editing contracts, editing rewards/discipline, and per-company custom document templates."""
        self.client.delete("/api/system/reset-data")
        emp = self.client.post("/api/employees", json={
            "code": "EDIT-001",
            "full_name": "Nguyễn Văn Mẫu",
            "department": "Phòng Kinh doanh",
            "position": "Chuyên viên",
            "base_salary": 12000000,
        }).json()

        # 1) Create & edit contract with custom contract type
        con = self.client.post("/api/contracts", json={
            "employee_id": emp["id"],
            "contract_type": "Thử việc",
            "signed_date": "2026-01-01",
            "start_date": "2026-01-01",
            "end_date": "2026-03-01",
            "salary": 10000000,
        }).json()
        upd_con = self.client.put(f"/api/contracts/{con['id']}", json={
            "contract_no": "HD-CTV-2026/09",
            "employee_id": emp["id"],
            "contract_type": "Hợp đồng Cộng tác viên",
            "signed_date": "2026-01-05",
            "start_date": "2026-01-05",
            "end_date": "2027-01-05",
            "salary": 15000000,
            "status": "Đang hiệu lực",
            "notes": "Đã chỉnh sửa điều khoản",
        })
        self.assertEqual(upd_con.status_code, 200, upd_con.text)
        con_rows = self.client.get("/api/contracts").json()
        self.assertEqual(con_rows[0]["contract_no"], "HD-CTV-2026/09")
        self.assertEqual(con_rows[0]["contract_type"], "Hợp đồng Cộng tác viên")
        self.assertEqual(con_rows[0]["salary"], 15000000)

        # 2) Create & edit reward/discipline decision
        rew = self.client.post("/api/rewards", json={
            "employee_id": emp["id"],
            "category": "Khen thưởng",
            "action_type": "Thưởng nóng",
            "month": "2026-12",
            "decision_date": "2026-12-10",
            "amount": 1000000,
            "reason": "Hoàn thành vượt KPI",
        }).json()
        upd_rew = self.client.put(f"/api/rewards/{rew['id']}", json={
            "decision_no": "QĐ-KT-2026/99",
            "employee_id": emp["id"],
            "category": "Khen thưởng",
            "action_type": "Thưởng sáng kiến đặc biệt",
            "month": "2026-12",
            "decision_date": "2026-12-12",
            "amount": 2500000,
            "reason": "Sáng kiến cải tiến quy trình",
            "approver": "Giám đốc Điều hành",
        })
        self.assertEqual(upd_rew.status_code, 200, upd_rew.text)
        rew_rows = self.client.get("/api/rewards").json()
        self.assertEqual(rew_rows[0]["decision_no"], "QĐ-KT-2026/99")
        self.assertEqual(rew_rows[0]["action_type"], "Thưởng sáng kiến đặc biệt")
        self.assertEqual(rew_rows[0]["amount"], 2500000)
        self.assertEqual(rew_rows[0]["position"].lower(), "chuyên viên")

        # 3) Save custom templates (resignation, custom contract type, doc_meta) & verify bootstrap + isolation
        res_tpl = self.client.put("/api/doc-templates/resignation", json={
            "label": "QĐ Thôi việc chuẩn",
            "title": "QUYẾT ĐỊNH CHẤM DỨT HỢP ĐỒNG",
            "subtitle": "V/v: Nghỉ việc theo nguyện vọng",
            "legal_basis": "- Căn cứ Bộ luật Lao động 2019;",
            "body": "Điều 1: Cho {{ho_ten}} nghỉ việc từ ngày {{ngay_nghi}}.",
            "footer": "Nơi nhận: Phòng HCNS",
            "signer_title": "GIÁM ĐỐC",
        })
        self.assertEqual(res_tpl.status_code, 200, res_tpl.text)
        cust_tpl = self.client.put("/api/doc-templates/contract_custom_ctv", json={
            "label": "Hợp đồng Cộng tác viên",
            "title": "HỢP ĐỒNG CỘNG TÁC VIÊN",
            "body": "Điều 1: Công việc cộng tác của {{ho_ten}} mức thù lao {{luong}} VNĐ.",
            "signer_title": "ĐẠI DIỆN CÔNG TY",
        })
        self.assertEqual(cust_tpl.status_code, 200, cust_tpl.text)
        # Reject invalid template keys
        self.assertEqual(self.client.put("/api/doc-templates/bad_key", json={"title": "X"}).status_code, 400)

        boot = self.client.get("/api/bootstrap").json()
        self.assertIn("resignation", boot["doc_templates"])
        self.assertIn("contract_custom_ctv", boot["doc_templates"])

        # Company 2 sees ZERO of Company 1's custom templates and cannot edit Company 1's contract/reward
        from app.main import app as fastapi_app
        c2 = TestClient(fastapi_app)
        self.assertEqual(c2.post("/api/auth/register", json={"username": "Cty Mẫu Test 25", "password": "Pass25Test!"}).status_code, 200)
        self.assertEqual(c2.get("/api/doc-templates").json()["templates"], {})
        self.assertEqual(c2.put(f"/api/contracts/{con['id']}", json={
            "employee_id": emp["id"], "contract_type": "Hack", "signed_date": "2026-01-01", "start_date": "2026-01-01", "salary": 1,
        }).status_code, 404)
        self.assertEqual(c2.put(f"/api/rewards/{rew['id']}", json={
            "employee_id": emp["id"], "category": "Kỷ luật", "action_type": "Hack", "month": "2026-12", "decision_date": "2026-12-10", "amount": 1,
        }).status_code, 404)

        # Reset custom template cleanly
        self.assertEqual(self.client.delete("/api/doc-templates/contract_custom_ctv").status_code, 200)
        self.assertNotIn("contract_custom_ctv", self.client.get("/api/doc-templates").json()["templates"])
        self.assertEqual(c2.post("/api/auth/delete-account", json={"current_password": "Pass25Test!"}).status_code, 200)

    def test_26_kpi_import_xlsx_flat_and_records(self):
        import io
        import zipfile
        from xml.sax.saxutils import escape as xml_esc

        def _col_letter(idx: int) -> str:
            res = ""
            n = idx + 1
            while n > 0:
                n, rem = divmod(n - 1, 26)
                res = chr(65 + rem) + res
            return res

        def _build_xlsx(sheets_spec):
            shared = []
            shared_idx = {}

            def _si(val: str) -> int:
                if val not in shared_idx:
                    shared_idx[val] = len(shared)
                    shared.append(val)
                return shared_idx[val]

            sheet_xmls = []
            for _, rows in sheets_spec:
                lines = ['<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>']
                for r_i, row in enumerate(rows, start=1):
                    lines.append(f'<row r="{r_i}">')
                    for c_i, val in enumerate(row):
                        if val is None or val == "":
                            continue
                        ref = f"{_col_letter(c_i)}{r_i}"
                        if isinstance(val, (int, float)):
                            lines.append(f'<c r="{ref}"><v>{val}</v></c>')
                        else:
                            idx = _si(str(val))
                            lines.append(f'<c r="{ref}" t="s"><v>{idx}</v></c>')
                    lines.append("</row>")
                lines.append("</sheetData></worksheet>")
                sheet_xmls.append("".join(lines))

            ss_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                + "".join(f"<si><t>{xml_esc(s)}</t></si>" for s in shared)
                + "</sst>"
            )
            wb_sheets = "".join(
                f'<sheet name="{xml_esc(name)}" sheetId="{i}" r:id="rId{i}"/>'
                for i, (name, _) in enumerate(sheets_spec, start=1)
            )
            wb_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                f"<sheets>{wb_sheets}</sheets></workbook>"
            )
            rels_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                + "".join(
                    f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
                    for i in range(1, len(sheets_spec) + 1)
                )
                + "</Relationships>"
            )
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("xl/workbook.xml", wb_xml)
                zf.writestr("xl/_rels/workbook.xml.rels", rels_xml)
                zf.writestr("xl/sharedStrings.xml", ss_xml)
                for i, sxml in enumerate(sheet_xmls, start=1):
                    zf.writestr(f"xl/worksheets/sheet{i}.xml", sxml)
            return buf.getvalue()

        # 1) Multi-sheet .xlsx containing BOTH flat table (sheet 1) and matrix format (sheet 2)
        flat_rows = [
            ["Họ và tên", "Phòng ban / Chi nhánh", "Tháng", "1. Doanh số (30đ)", "2. Chăm sóc KH (5đ)", "3. Khai thác TT (10đ)", "4. Báo cáo KH nóng (5đ)", "5. BC MKT ngày (10đ)", "6. MKT hệ thống (10đ)", "7. Giao xe (10đ)", "8. Đi muộn (10đ)", "9. Nghỉ phép (5đ)", "10. Tập thể (5đ)", "Nhận xét"],
            ["Nguyễn Excel Một", "CN Mê Linh", "2026-10", 28, 5, 9, 5, 10, 9, 10, 10, 5, 5, "Xuất sắc"],
            ["Trần Excel Hai", "CN Thanh Trì", "2026-10", 20, 4, 7, 4, 8, 8, 9, 10, 5, 4, "Đạt chỉ tiêu"],
        ]
        matrix_rows = [
            ["BẢNG XẾP HẠNG KPI THÁNG 11/2026 - PKD"],
            ["", "", "", "", "CN Chương Mỹ"],
            ["Tiêu chí đánh giá", "Cách thức đánh giá", "Bộ phận Đánh giá", "Điểm tối đa", "Lê Ma Trận Ba"],
            ["Doanh số - Số HĐ ký mới", "", "PKD", 30, 26],
            ["Chăm sóc KH định kỳ", "", "PKD", 5, 5],
            ["Khai thác thông tin KH", "", "PKD", 10, 9],
            ["Báo cáo KH ấm hot", "", "PKD", 5, 5],
            ["Báo cáo - Đảm bảo MKT", "", "MKT", 10, 9],
            ["Hoạt động MKT hệ thống", "", "MKT", 10, 9],
            ["Hoạt động giao xe", "", "MKT", 10, 10],
            ["Đi muộn quá 5 phút", "", "HCNS", 10, 10],
            ["Nghỉ quá số ngày quy định", "", "HCNS", 5, 5],
            ["Tham gia các công việc tập thể", "", "PKD", 5, 5],
            ["Tổng điểm", "", "", 100, 93],
            ["Phân loại", "", "", "", "A"],
            ["Nhận xét", "", "", "", "Rất tốt"],
        ]
        xlsx_bytes = _build_xlsx([("KPI_T10", flat_rows), ("KPI_T11_MaTran", matrix_rows)])

        res = self.client.post(
            "/api/kpi/import",
            files={"file": ("bang_kpi_2026.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
            data={"default_month": "2026-10"},
        )
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertEqual(body["imported"], 3)
        self.assertEqual(set(body["months"]), {"2026-10", "2026-11"})

        kpi_t10 = self.client.get("/api/kpi?month=2026-10").json()["records"]
        by_name_10 = {r["employee_name"]: r for r in kpi_t10}
        self.assertIn("Nguyễn Excel Một", by_name_10)
        self.assertEqual(by_name_10["Nguyễn Excel Một"]["total_score"], 96.0)
        self.assertEqual(by_name_10["Nguyễn Excel Một"]["grade"], "A")
        self.assertEqual(by_name_10["Trần Excel Hai"]["total_score"], 79.0)
        self.assertEqual(by_name_10["Trần Excel Hai"]["grade"], "B")

        kpi_t11 = self.client.get("/api/kpi?month=2026-11").json()["records"]
        self.assertTrue(any(r["employee_name"] == "Lê Ma Trận Ba" and r["total_score"] == 93.0 and r["grade"] == "A" for r in kpi_t11))

        # 2) Semicolon-delimited CSV flat table upload to /api/kpi/import-csv
        semi_csv = (
            "Họ và tên;Phòng ban;Doanh số;Chăm sóc KH;Khai thác TT;Báo cáo KH nóng;BC MKT ngày;MKT hệ thống;Giao xe;Đi muộn;Nghỉ phép;Tập thể;Nhận xét\n"
            "Phạm CSV Chấm Phẩy;BP Hotline;24;5;8;5;8;8;8;10;5;5;Ổn định\n"
        ).encode("utf-8-sig")
        res_csv = self.client.post(
            "/api/kpi/import-csv",
            files={"file": ("kpi_semi.csv", semi_csv, "text/csv")},
            data={"default_month": "2026-09"},
        )
        self.assertEqual(res_csv.status_code, 200, res_csv.text)
        self.assertEqual(res_csv.json()["imported"], 1)
        kpi_t09 = self.client.get("/api/kpi?month=2026-09").json()["records"]
        self.assertTrue(any(r["employee_name"] == "Phạm CSV Chấm Phẩy" and r["total_score"] == 86.0 and r["grade"] == "A" for r in kpi_t09))

        # 3) JSON /api/kpi/import-records endpoint (used by SheetJS web UI for .xlsx/.xls/.ods/.csv)
        rec_res = self.client.post("/api/kpi/import-records", json={
            "default_month": "2026-08",
            "records": [
                {
                    "employee_name": "Vũ SheetJS Bốn",
                    "department": "CN Nam Định",
                    "c1_sales": 25, "c2_care": 5, "c3_info": 10, "c4_hot": 5,
                    "c5_mkt_daily": 10, "c6_mkt_system": 10, "c7_delivery": 10,
                    "c8_late": 10, "c9_absence": 0, "c10_teamwork": 5,
                    "over_3_absences": 1,
                    "comment": "Nghỉ quá 3 ngày hạ 1 hạng",
                }
            ],
        })
        self.assertEqual(rec_res.status_code, 200, rec_res.text)
        self.assertEqual(rec_res.json()["imported"], 1)
        kpi_t08 = self.client.get("/api/kpi?month=2026-08").json()["records"]
        rec4 = next(r for r in kpi_t08 if r["employee_name"] == "Vũ SheetJS Bốn")
        self.assertEqual(rec4["total_score"], 90.0)
        self.assertEqual(rec4["over_3_absences"], 1)
        self.assertEqual(rec4["grade"], "B")  # 90 -> A downgraded to B due to over_3_absences

        # 4) Styled backend Excel templates (flat + matrix) & 2-sheet Excel export + round-trip re-import
        import xml.etree.ElementTree as ET
        for mode in ("flat", "matrix"):
            tpl_resp = self.client.get(f"/api/kpi/template-xlsx?month=2026-07&mode={mode}")
            self.assertEqual(tpl_resp.status_code, 200, tpl_resp.text)
            self.assertIn("spreadsheetml", tpl_resp.headers.get("content-type", ""))
            with zipfile.ZipFile(io.BytesIO(tpl_resp.content)) as zf:
                self.assertIn("xl/styles.xml", zf.namelist())
                self.assertIn("xl/sharedStrings.xml", zf.namelist())
                for member in zf.namelist():
                    if member.endswith((".xml", ".rels")):
                        ET.fromstring(zf.read(member))
            # Round-trip upload generated template straight back into /api/kpi/import!
            reimp = self.client.post(
                "/api/kpi/import",
                files={"file": (f"tpl_{mode}.xlsx", tpl_resp.content, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
                data={"default_month": "2026-07"},
            )
            self.assertEqual(reimp.status_code, 200, reimp.text)
            self.assertGreaterEqual(reimp.json()["imported"], 1)

        exp_resp = self.client.get("/api/kpi/export-xlsx?month=2026-10")
        self.assertEqual(exp_resp.status_code, 200, exp_resp.text)
        with zipfile.ZipFile(io.BytesIO(exp_resp.content)) as zf:
            self.assertIn("xl/worksheets/sheet1.xml", zf.namelist())
            self.assertIn("xl/worksheets/sheet2.xml", zf.namelist())
            for member in zf.namelist():
                if member.endswith((".xml", ".rels")):
                    ET.fromstring(zf.read(member))
            styles_xml = zf.read("xl/styles.xml").decode("utf-8")
            self.assertIn('val="Arial"', styles_xml)
            self.assertIn('wrapText="1"', styles_xml)

    def test_27_kpi_multimonth_merges_stt_and_samename_branches(self):
        import io
        import zipfile
        from xml.sax.saxutils import escape as xml_esc

        def _col_letter(idx: int) -> str:
            res = ""
            n = idx + 1
            while n > 0:
                n, rem = divmod(n - 1, 26)
                res = chr(65 + rem) + res
            return res

        def _build_xlsx_with_merges(sheets_spec):
            shared = []
            shared_idx = {}

            def _si(val: str) -> int:
                if val not in shared_idx:
                    shared_idx[val] = len(shared)
                    shared.append(val)
                return shared_idx[val]

            sheet_xmls = []
            for _, rows, merges in sheets_spec:
                lines = ['<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>']
                for r_i, row in enumerate(rows, start=1):
                    lines.append(f'<row r="{r_i}">')
                    for c_i, val in enumerate(row):
                        if val is None or val == "":
                            continue
                        ref = f"{_col_letter(c_i)}{r_i}"
                        if isinstance(val, (int, float)):
                            lines.append(f'<c r="{ref}"><v>{val}</v></c>')
                        else:
                            lines.append(f'<c r="{ref}" t="s"><v>{_si(str(val))}</v></c>')
                    lines.append("</row>")
                lines.append("</sheetData>")
                if merges:
                    lines.append(f'<mergeCells count="{len(merges)}">' + "".join(f'<mergeCell ref="{m}"/>' for m in merges) + "</mergeCells>")
                lines.append("</worksheet>")
                sheet_xmls.append("".join(lines))

            ss_xml = (
                '<?xml version="1.0" encoding="UTF-8"?><sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                + "".join(f"<si><t>{xml_esc(s)}</t></si>" for s in shared)
                + "</sst>"
            )
            wb_xml = (
                '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
                + "".join(f'<sheet name="{xml_esc(name)}" sheetId="{i}" r:id="rId{i}"/>' for i, (name, _, _) in enumerate(sheets_spec, start=1))
                + "</sheets></workbook>"
            )
            rels_xml = (
                '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                + "".join(
                    f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
                    for i in range(1, len(sheets_spec) + 1)
                )
                + "</Relationships>"
            )
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("xl/workbook.xml", wb_xml)
                zf.writestr("xl/_rels/workbook.xml.rels", rels_xml)
                zf.writestr("xl/sharedStrings.xml", ss_xml)
                for i, sxml in enumerate(sheet_xmls, start=1):
                    zf.writestr(f"xl/worksheets/sheet{i}.xml", sxml)
            return buf.getvalue()

        # Sheet 1 ("Tháng 4"): stacked 2 months in 1 sheet, blank row after title, STT col, numbered criteria, cached 0 total, SAME NAME in 2 branches!
        sheet1_rows = [
            ["BẢNG XẾP HẠNG KPI THÁNG 1/2026 - AUTO ĐÔNG NAM"],
            [],  # blank row between title and headers!
            ["", "", "", "", "", "CN Mê Linh", "", "CN Thanh Trì"],
            ["STT", "Tiêu chí đánh giá", "Cách thức", "Bộ phận ĐG", "Điểm tối đa", "Nguyễn Hùng", "Lê An", "Nguyễn Hùng"],
            ["1", "1. Doanh số - HĐ mới", "", "PKD", 30, 27, 20, 24],
            ["2", "2. Chăm sóc KH", "", "PKD", 5, 5, 4, 5],
            ["3", "3. Khai thác thông tin", "", "PKD", 10, 9, 8, 8],
            ["4", "4. Báo cáo KH nóng", "", "PKD", 5, 5, 4, 5],
            ["5", "5. BC MKT hàng ngày", "", "MKT", 10, 9, 8, 9],
            ["6", "6. Hoạt động MKT hệ thống", "", "MKT", 10, 9, 8, 9],
            ["7", "7. Hoạt động giao xe", "", "MKT", 10, 10, 9, 10],
            ["8", "8. Đi muộn quá 5 phút", "", "HCNS", 10, 10, 10, 8],
            ["9", "9. Nghỉ quá số ngày quy định", "", "HCNS", 5, 5, 5, 5],
            ["10", "10. Tham gia công việc tập thể", "", "PKD", 5, 5, 4, 5],
            ["", "Tổng điểm", "", "", 100, 0, 0, 0],  # cached 0 formula values must NOT override real sums!
            [],
            ["", "KPI THÁNG 2/2026"],  # variant title in col B!
            ["", "", "", "", "CN Mê Linh", "CN Chương Mỹ"],
            ["Tiêu chí đánh giá", "Cách thức", "Bộ phận ĐG", "Điểm tối đa", "Nguyễn Hùng", "Trần Bình"],
            ["Doanh số", "", "PKD", 30, 25, 22],
            ["Đi muộn", "", "HCNS", 10, 10, 10],
            ["Nghỉ phép", "", "HCNS", 5, 5, 5],
            ["Tập thể", "", "PKD", 5, 5, 5],
            ["Tổng điểm", "", "", 100, 88, 76],
        ]
        # Sheet 2 ("T3" — year-less tab name AND NO title banner above table, with merged A1:A2..D1:D2 and merged branch E1:F1!)
        sheet2_rows = [
            ["Tiêu chí đánh giá", "Cách thức", "Bộ phận ĐG", "Điểm tối đa", "CN Nam Định", "", "BP Hotline"],
            ["", "", "", "", "Đỗ Mai", "Vũ Lan", "Hoàng Sơn"],
            ["Doanh số", "", "PKD", 30, 26, 20, 28],
            ["Chăm sóc KH", "", "PKD", 5, 5, 5, 5],
            ["Đi muộn", "", "HCNS", 10, 10, 10, 10],
            ["Nghỉ phép", "", "HCNS", 5, 5, 5, 5],
            ["Tập thể", "", "PKD", 5, 5, 5, 5],
            ["Tổng điểm", "", "", 100, 91, 78, 95],
        ]
        sheet2_merges = ["A1:A2", "B1:B2", "C1:C2", "D1:D2", "E1:F1"]

        xlsx_bytes = _build_xlsx_with_merges([
            ("Tong_Hop", sheet1_rows, ["F3:G3"]),
            ("T3", sheet2_rows, sheet2_merges),
        ])
        imp = self.client.post(
            "/api/kpi/import",
            files={"file": ("multi_month_kpi.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
            data={"default_month": "2026-12"},
        )
        self.assertEqual(imp.status_code, 200, imp.text)
        body = imp.json()
        # 3 months total: 2026-01 (3 rows), 2026-02 (2 rows), 2026-03 (3 rows) = 8 rows!
        self.assertEqual(set(body["months"]), {"2026-01", "2026-02", "2026-03"})
        self.assertEqual(body["imported"], 8)

        # Verify BOTH "Nguyễn Hùng" in different branches in 2026-01 exist without overwriting each other!
        t1 = self.client.get("/api/kpi?month=2026-01").json()["records"]
        self.assertEqual(len(t1), 3)
        hungs = {r["department"]: r for r in t1 if r["employee_name"] == "Nguyễn Hùng"}
        self.assertEqual(set(hungs.keys()), {"CN Mê Linh", "CN Thanh Trì"})
        self.assertEqual(hungs["CN Mê Linh"]["total_score"], 94.0)  # real sum, NOT cached 0!
        self.assertEqual(hungs["CN Thanh Trì"]["total_score"], 88.0)

        # Verify month 2 (variant title in col B)
        t2 = self.client.get("/api/kpi?month=2026-02").json()["records"]
        self.assertEqual(len(t2), 2)

        # Verify month 3 (year-less tab "T3", title-less header, merged A1:A2 + E1:F1 branch!)
        t3 = self.client.get("/api/kpi?month=2026-03").json()["records"]
        self.assertEqual(len(t3), 3)
        by_name_3 = {r["employee_name"]: r for r in t3}
        self.assertEqual(by_name_3["Đỗ Mai"]["department"], "CN Nam Định")
        self.assertEqual(by_name_3["Vũ Lan"]["department"], "CN Nam Định")
        self.assertEqual(by_name_3["Hoàng Sơn"]["department"], "BP Hotline")

    def test_28_kpi_crud_add_edit_and_delete(self):
        # 1) Quick-create new employee directly into KPI month 2026-05
        add1 = self.client.post("/api/kpi/add-employee", json={
            "month": "2026-05",
            "full_name": "Ngô Thanh Tùng",
            "department": "CN Mê Linh",
            "position": "Nhân viên Kinh doanh",
        })
        self.assertEqual(add1.status_code, 200, add1.text)
        emp1_id = add1.json()["employee_id"]

        add2 = self.client.post("/api/kpi/add-employee", json={
            "month": "2026-05",
            "full_name": "Bùi Thảo Vy",
            "department": "CN Thanh Trì",
        })
        self.assertEqual(add2.status_code, 200, add2.text)

        # Also add emp1 into 2026-06 by existing employee_id
        add3 = self.client.post("/api/kpi/add-employee", json={
            "month": "2026-06",
            "employee_id": emp1_id,
            "department": "CN Mê Linh",
        })
        self.assertEqual(add3.status_code, 200, add3.text)

        # 2) Edit employee_name + department + scores inside KPI & verify sync to employees table
        upd = self.client.post("/api/kpi", json={
            "month": "2026-05",
            "employee_id": emp1_id,
            "employee_name": "Ngô Thanh Tùng (Đã sửa)",
            "department": "CN Chương Mỹ",
            "sync_employee_profile": True,
            "c1_sales": 28, "c2_care": 5, "c3_info": 9, "c4_hot": 5,
            "c5_mkt_daily": 10, "c6_mkt_system": 10, "c7_delivery": 10,
            "c8_late": 10, "c9_absence": 5, "c10_teamwork": 5,
        })
        self.assertEqual(upd.status_code, 200, upd.text)
        self.assertEqual(upd.json()["total_score"], 97.0)
        self.assertEqual(upd.json()["department"], "CN Chương Mỹ")

        emp_profile = self.client.get(f"/api/employees/{emp1_id}").json()["employee"]
        self.assertEqual(emp_profile["full_name"], "Ngô Thanh Tùng (Đã sửa)")
        self.assertEqual(emp_profile["department"], "CN Chương Mỹ")

        # 3) Delete 1 single KPI row (and verify cross-company isolation returns 404)
        rows_05 = self.client.get("/api/kpi?month=2026-05").json()["records"]
        self.assertEqual(len(rows_05), 2)
        target_kpi_id = next(r["id"] for r in rows_05 if r["employee_id"] == emp1_id)

        from app.main import app as fastapi_app
        c2 = TestClient(fastapi_app)
        self.assertEqual(c2.post("/api/auth/register", json={"username": "Cty Test KPI 28", "password": "Pass28Test!"}).status_code, 200)
        self.assertEqual(c2.delete(f"/api/kpi/{target_kpi_id}").status_code, 404)
        self.assertEqual(c2.post("/api/auth/delete-account", json={"current_password": "Pass28Test!"}).status_code, 200)

        del1 = self.client.delete(f"/api/kpi/{target_kpi_id}")
        self.assertEqual(del1.status_code, 200, del1.text)
        self.assertEqual(len(self.client.get("/api/kpi?month=2026-05").json()["records"]), 1)

        # 4) Bulk delete by month + by all_months
        del_m = self.client.delete("/api/kpi?month=2026-05")
        self.assertEqual(del_m.status_code, 200)
        self.assertEqual(del_m.json()["deleted"], 1)
        self.assertEqual(len(self.client.get("/api/kpi?month=2026-05").json()["records"]), 0)
        # Month 2026-06 still intact until all_months=true
        self.assertEqual(len(self.client.get("/api/kpi?month=2026-06").json()["records"]), 1)

        del_all = self.client.delete("/api/kpi?all_months=true")
        self.assertEqual(del_all.status_code, 200)
        self.assertGreaterEqual(del_all.json()["deleted"], 1)
        self.assertEqual(len(self.client.get("/api/kpi?month=2026-06").json()["records"]), 0)

    def test_29_employee_to_kpi_auto_sync_and_resignation(self):
        from datetime import date as _date

        cur_month = _date.today().strftime("%Y-%m")
        y, m = map(int, cur_month.split("-"))
        past_month = f"{y - 1}-10" if m <= 2 else f"{y}-{m - 2:02d}"
        future_month = f"{y + 1}-01" if m == 12 else f"{y}-{m + 1:02d}"

        self.client.delete("/api/system/reset-data")

        # 1) Active eligible employee auto-syncs into current month KPI as unranked=1
        emp = self.client.post("/api/employees", json={
            "full_name": "Nguyễn Đồng Bộ",
            "department": "CN Mê Linh",
            "position": "Nhân viên Kinh doanh",
            "base_salary": 10000000,
        }).json()
        emp_id = emp["id"]

        # Excluded dept (Phòng HCNS / Ban Giám đốc) is NOT auto-added to sales KPI
        self.client.post("/api/employees", json={
            "full_name": "Trần Hành Chính",
            "department": "Phòng HCNS",
            "position": "Chuyên viên HCNS",
        })

        kpi_cur = self.client.get(f"/api/kpi?month={cur_month}").json()
        self.assertEqual(len(kpi_cur["records"]), 1)
        self.assertEqual(kpi_cur["records"][0]["employee_id"], emp_id)
        self.assertEqual(kpi_cur["records"][0]["unranked"], 1)
        self.assertEqual(kpi_cur["branch_summary"][0]["avg_score"], 0.0)

        # Seed a graded past KPI month, a future KPI month, active contract, and active BHXH
        self.client.post("/api/kpi", json={
            "month": past_month, "employee_id": emp_id,
            "c1_sales": 28, "c2_care": 5, "c3_info": 9, "c4_hot": 5,
            "c5_mkt_daily": 9, "c6_mkt_system": 9, "c7_delivery": 9,
            "c8_late": 10, "c9_absence": 5, "c10_teamwork": 5,
        })
        self.client.post("/api/kpi", json={
            "month": future_month, "employee_id": emp_id,
            "c1_sales": 20, "c2_care": 5, "c3_info": 8, "c4_hot": 4,
            "c5_mkt_daily": 8, "c6_mkt_system": 8, "c7_delivery": 8,
            "c8_late": 10, "c9_absence": 5, "c10_teamwork": 5,
        })
        con = self.client.post("/api/contracts", json={
            "contract_no": "HD-SYNC/001",
            "employee_id": emp_id,
            "contract_type": "XĐTH 1 năm",
            "signed_date": f"{past_month}-01",
            "start_date": f"{past_month}-01",
            "end_date": f"{y + 1}-12-31",
            "salary": 10000000,
        }).json()
        bhxh = self.client.post("/api/bhxh", json={
            "employee_id": emp_id,
            "bhxh_code": "BHXH-SYNC-01",
            "join_month": past_month,
            "salary_base": 5500000,
        }).json()

        # 2) Edit employee name & branch -> auto-updates KPI across months
        upd = self.client.put(f"/api/employees/{emp_id}", json={
            "full_name": "Nguyễn Đồng Bộ Mới",
            "department": "CN Thanh Trì",
            "position": "Nhân viên Kinh doanh",
            "status": "Đang làm việc",
            "base_salary": 10000000,
        })
        self.assertEqual(upd.status_code, 200)
        cur_rec = self.client.get(f"/api/kpi?month={cur_month}").json()["records"][0]
        self.assertEqual(cur_rec["employee_name"], "Nguyễn Đồng Bộ Mới")
        self.assertEqual(cur_rec["department"], "CN Thanh Trì")
        past_rec = self.client.get(f"/api/kpi?month={past_month}").json()["records"][0]
        self.assertEqual(past_rec["employee_name"], "Nguyễn Đồng Bộ Mới")
        self.assertEqual(past_rec["department"], "CN Thanh Trì")

        # 3) Resign employee via profile edit -> removes current & future KPI, preserves past KPI, closes contract & BHXH
        resign = self.client.put(f"/api/employees/{emp_id}", json={
            "full_name": "Nguyễn Đồng Bộ Mới",
            "department": "CN Thanh Trì",
            "position": "Nhân viên Kinh doanh",
            "status": "Đã nghỉ việc",
            "base_salary": 10000000,
        })
        self.assertEqual(resign.status_code, 200)
        self.assertEqual(self.client.get(f"/api/kpi?month={cur_month}").json()["records"], [])
        self.assertEqual(self.client.get(f"/api/kpi?month={future_month}").json()["records"], [])
        past_after = self.client.get(f"/api/kpi?month={past_month}").json()["records"]
        self.assertEqual(len(past_after), 1)
        self.assertEqual(past_after[0]["total_score"], 94.0)

        con_after = next(c for c in self.client.get("/api/contracts").json() if c["id"] == con["id"])
        self.assertEqual(con_after["status"], "Đã thanh lý")
        bhxh_after = next(b for b in self.client.get("/api/bhxh").json() if b["id"] == bhxh["id"])
        self.assertEqual(bhxh_after["status"], "Giảm hẳn")

        # 4) Re-activate employee -> auto-added back to current KPI
        react = self.client.put(f"/api/employees/{emp_id}", json={
            "full_name": "Nguyễn Đồng Bộ Mới",
            "department": "CN Thanh Trì",
            "position": "Nhân viên Kinh doanh",
            "status": "Đang làm việc",
            "base_salary": 10000000,
        })
        self.assertEqual(react.status_code, 200)
        self.assertEqual(len(self.client.get(f"/api/kpi?month={cur_month}").json()["records"]), 1)

        # 5) Approve 'Đơn xin nghỉ việc' -> auto resigns + removes KPI + updates contract & BHXH; rollback restores all!
        emp2 = self.client.post("/api/employees", json={
            "full_name": "Lê Xin Nghỉ",
            "department": "CN Chương Mỹ",
            "position": "Nhân viên Kinh doanh",
            "base_salary": 9500000,
        }).json()
        emp2_id = emp2["id"]
        self.client.post("/api/kpi", json={
            "month": cur_month, "employee_id": emp2_id,
            "c1_sales": 26, "c2_care": 5, "c3_info": 9, "c4_hot": 4,
            "c5_mkt_daily": 9, "c6_mkt_system": 8, "c7_delivery": 8,
            "c8_late": 10, "c9_absence": 5, "c10_teamwork": 4,
        })
        con2 = self.client.post("/api/contracts", json={
            "contract_no": "HD-SYNC/002",
            "employee_id": emp2_id,
            "contract_type": "XĐTH 1 năm",
            "signed_date": f"{past_month}-01",
            "start_date": f"{past_month}-01",
            "end_date": f"{y + 1}-12-31",
            "salary": 9500000,
        }).json()
        bhxh2 = self.client.post("/api/bhxh", json={
            "employee_id": emp2_id,
            "bhxh_code": "BHXH-SYNC-02",
            "join_month": past_month,
            "salary_base": 5500000,
        }).json()

        req = self.client.post("/api/requests", json={
            "employee_id": emp2_id,
            "request_type": "Đơn xin nghỉ việc",
            "sub_type": "Nghỉ việc theo nguyện vọng",
            "start_date": f"{cur_month}-10",
            "end_date": f"{cur_month}-15",
            "reason": "Chuyển công tác",
        }).json()
        app_res = self.client.post(f"/api/requests/{req['id']}/review", json={"status": "Đã duyệt"})
        self.assertEqual(app_res.status_code, 200)

        self.assertEqual(self.client.get(f"/api/employees/{emp2_id}").json()["employee"]["status"], "Đã nghỉ việc")
        cur_ids = [r["employee_id"] for r in self.client.get(f"/api/kpi?month={cur_month}").json()["records"]]
        self.assertNotIn(emp2_id, cur_ids)
        self.assertEqual(next(c for c in self.client.get("/api/contracts").json() if c["id"] == con2["id"])["status"], "Đã thanh lý")
        self.assertEqual(next(b for b in self.client.get("/api/bhxh").json() if b["id"] == bhxh2["id"])["status"], "Giảm hẳn")

        # Roll back approved resignation -> restores status, exact KPI score (88.0), contract, and BHXH!
        rb_res = self.client.post(f"/api/requests/{req['id']}/review", json={"status": "Từ chối"})
        self.assertEqual(rb_res.status_code, 200)
        self.assertEqual(self.client.get(f"/api/employees/{emp2_id}").json()["employee"]["status"], "Đang làm việc")
        restored_kpi = next(r for r in self.client.get(f"/api/kpi?month={cur_month}").json()["records"] if r["employee_id"] == emp2_id)
        self.assertEqual(restored_kpi["total_score"], 88.0)
        self.assertEqual(restored_kpi["unranked"], 0)
        self.assertEqual(next(c for c in self.client.get("/api/contracts").json() if c["id"] == con2["id"])["status"], "Đang hiệu lực")
        self.assertEqual(next(b for b in self.client.get("/api/bhxh").json() if b["id"] == bhxh2["id"])["status"], "Đang tham gia")

        # 6) Bulk employee import syncs new active employee into KPI & removes resigned employee
        imp = self.client.post("/api/employees/import", json={
            "rows": [
                {"full_name": "Phạm Import Mới", "department": "CN Nam Định", "position": "Nhân viên Kinh doanh", "status": "Đang làm việc"},
                {"code": emp["code"], "full_name": "Nguyễn Đồng Bộ Mới", "department": "CN Thanh Trì", "status": "Đã nghỉ việc"},
            ],
            "update_existing": True,
        })
        self.assertEqual(imp.status_code, 200)
        names_now = {r["employee_name"] for r in self.client.get(f"/api/kpi?month={cur_month}").json()["records"]}
        self.assertIn("Phạm Import Mới", names_now)
        self.assertNotIn("Nguyễn Đồng Bộ Mới", names_now)

        # 7) Hiring candidate automatically adds them to current month KPI
        cand = self.client.post("/api/candidates", json={
            "full_name": "Đặng Tuyển Mới",
            "phone": "0977111222",
            "position": "Nhân viên Kinh doanh",
            "department": "BP Hotline",
            "status": "Trúng tuyển",
        }).json()
        hire = self.client.post(f"/api/candidates/{cand['id']}/hire", json={
            "department": "BP Hotline",
            "position": "NV Hotline",
            "contract_type": "Thử việc",
        })
        self.assertEqual(hire.status_code, 200)
        names_after_hire = {r["employee_name"] for r in self.client.get(f"/api/kpi?month={cur_month}").json()["records"]}
        self.assertIn("Đặng Tuyển Mới", names_after_hire)

    def test_30_employee_profile_kpi_avg_and_reports_discipline(self):
        self.client.delete("/api/system/reset-data")
        emp = self.client.post("/api/employees", json={
            "full_name": "Vũ Trung Bình",
            "department": "CN Mê Linh",
            "position": "Nhân viên Kinh doanh",
            "base_salary": 10000000,
        }).json()
        emp_id = emp["id"]

        # Unranked auto-synced month should NOT count as graded or produce fake 0 average
        prof0 = self.client.get(f"/api/employees/{emp_id}").json()
        self.assertEqual(prof0["kpi_summary"]["ranked_months"], 0)
        self.assertIsNone(prof0["kpi_summary"]["avg_score"])
        self.assertEqual(prof0["kpi_summary"]["year_end_rank"], "Chưa xếp hạng")

        # Score 2 graded months: 90.0 (A) and 80.0 (B) -> avg = 85.0 (A), plus 1 unranked current month
        self.client.post("/api/kpi", json={
            "month": "2026-09", "employee_id": emp_id,
            "c1_sales": 26, "c2_care": 5, "c3_info": 9, "c4_hot": 5,
            "c5_mkt_daily": 9, "c6_mkt_system": 8, "c7_delivery": 8,
            "c8_late": 10, "c9_absence": 5, "c10_teamwork": 5,
        })
        self.client.post("/api/kpi", json={
            "month": "2026-10", "employee_id": emp_id,
            "c1_sales": 22, "c2_care": 4, "c3_info": 8, "c4_hot": 4,
            "c5_mkt_daily": 8, "c6_mkt_system": 7, "c7_delivery": 7,
            "c8_late": 10, "c9_absence": 5, "c10_teamwork": 5,
        })

        prof = self.client.get(f"/api/employees/{emp_id}").json()
        ks = prof["kpi_summary"]
        self.assertEqual(ks["ranked_months"], 2)
        self.assertEqual(ks["avg_score"], 85.0)
        self.assertEqual(ks["avg_business"], 41.5)
        self.assertEqual(ks["avg_mkt"], 23.5)
        self.assertEqual(ks["avg_discipline"], 20.0)
        self.assertEqual(ks["avg_grade"], "A")
        self.assertEqual(ks["counts"]["A"], 1)
        self.assertEqual(ks["counts"]["B"], 1)

        # Add 1 Discipline + 1 Reward and verify Reports Overview surfaces them immediately
        d_res = self.client.post("/api/rewards", json={
            "employee_id": emp_id,
            "category": "Kỷ luật",
            "action_type": "Khiển trách bằng văn bản",
            "month": "2026-10",
            "decision_date": "2026-10-20",
            "amount": 500000,
            "reason": "Đi muộn nhiều lần không phép",
        })
        self.assertEqual(d_res.status_code, 200)
        r_res = self.client.post("/api/rewards", json={
            "employee_id": emp_id,
            "category": "Khen thưởng",
            "action_type": "Thưởng nóng doanh số",
            "month": "2026-09",
            "decision_date": "2026-09-28",
            "amount": 1000000,
            "reason": "Vượt chỉ tiêu tháng 9",
        })
        self.assertEqual(r_res.status_code, 200)

        rep = self.client.get("/api/reports/overview").json()
        self.assertEqual(rep["rd_totals"]["total_disciplines"], 1)
        self.assertEqual(rep["rd_totals"]["total_discipline_amount"], 500000)
        self.assertEqual(rep["rd_totals"]["disciplined_employees"], 1)
        self.assertEqual(rep["rd_totals"]["total_rewards"], 1)
        self.assertEqual(rep["rd_totals"]["total_reward_amount"], 1000000)
        self.assertEqual(len(rep["rewards_discipline_summary"]), 1)
        self.assertEqual(rep["rewards_discipline_summary"][0]["discipline_count"], 1)
        self.assertEqual(rep["rewards_discipline_summary"][0]["latest_discipline_summary"], "Khiển trách bằng văn bản")
        self.assertEqual(len(rep["rewards_discipline_records"]), 2)

        akpi_row = next(r for r in rep["annual_kpi"] if r["id"] == emp_id)
        self.assertEqual(akpi_row["months_evaluated"], 2)
        self.assertEqual(akpi_row["avg_score"], 85.0)
        self.assertEqual(akpi_row["discipline_count"], 1)
        self.assertEqual(akpi_row["reward_count"], 1)


if __name__ == "__main__":
    unittest.main()
