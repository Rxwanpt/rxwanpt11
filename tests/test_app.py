import base64
import io
import json
import os
import sqlite3
import sys
import tempfile
import time
import unittest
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
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_01_empty_start_state(self):
        r = self.client.get("/api/dashboard?month=2026-12")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["stats"]["active_employees"], 0)
        self.assertEqual(d["stats"]["pending_requests"], 0)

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
        self.assertEqual(len(sync_body["data"]), 1)
        self.assertEqual(sync_body["pinHash"], "sha256_demo_hash")

        # Verify workspace reads everything back from SQLite
        ws = self.client.get("/api/tuyen-dung/workspace").json()
        self.assertEqual(ws["data"][0]["id"], "UV-PY01")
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
            "data": [],
            "customBank": ws["customBank"],
            "deletedIds": {"UV-PY01": now_ms + 500},
            "lastSyncTs": sync_body["timestamp"],
            "createSnapshot": False,
        })
        self.assertEqual(len(del_res.json()["data"]), 0)
        hr_cands_after = self.client.get("/api/candidates").json()
        self.assertFalse(any(c.get("external_id") == "UV-PY01" for c in hr_cands_after))
        # Converted candidate UV-TEST01 must still exist
        self.assertTrue(any(c.get("external_id") == "UV-TEST01" for c in hr_cands_after))

        # Clear PIN
        clear_pin = self.client.post("/api/tuyen-dung/pin", json={"pinHash": ""}).json()
        self.assertFalse(clear_pin["hasPin"])

    def test_06_optional_basic_auth(self):
        os.environ["HR_ACCESS_USER"] = "admin"
        os.environ["HR_ACCESS_PASSWORD"] = "adn2026!"
        try:
            # Health check stays accessible without password
            h = self.client.get("/api/health")
            self.assertEqual(h.status_code, 200)

            # Protected endpoints require Basic Auth
            unauth = self.client.get("/api/dashboard?month=2026-12")
            self.assertEqual(unauth.status_code, 401)

            token = base64.b64encode(b"admin:adn2026!").decode("ascii")
            auth = self.client.get("/api/dashboard?month=2026-12", headers={"Authorization": f"Basic {token}"})
            self.assertEqual(auth.status_code, 200)
        finally:
            os.environ.pop("HR_ACCESS_USER", None)
            os.environ.pop("HR_ACCESS_PASSWORD", None)

    def test_07_turso_http_adapter_roundtrip(self):
        from app.turso_http import _normalize_turso_url

        self.assertEqual(
            _normalize_turso_url("libsql://autodongnam-user.turso.io/"),
            "https://autodongnam-user.turso.io/v2/pipeline",
        )

        mem_db = sqlite3.connect(":memory:", check_same_thread=False)

        def fake_urlopen(req, timeout=15.0):
            payload = json.loads(req.data.decode("utf-8"))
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

            resp_bytes = json.dumps({"results": results}).encode("utf-8")

            class _Resp:
                def read(self_inner):
                    return resp_bytes

                def __enter__(self_inner):
                    return self_inner

                def __exit__(self_inner, *args):
                    return False

            return _Resp()

        os.environ["TURSO_DATABASE_URL"] = "libsql://demo-adn.turso.io"
        os.environ["TURSO_AUTH_TOKEN"] = "tok_test_123"
        try:
            with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
                conn = db_mod.get_conn()
                db_mod.init_schema(conn)
                conn.close()

                emp = self.client.post("/api/employees", json={
                    "full_name": "Nguyễn Thị Turso",
                    "department": "CN Long Biên",
                    "position": "Nhân viên Kinh doanh",
                    "base_salary": 9000000,
                })
                self.assertEqual(emp.status_code, 200)
                emp_data = emp.json()
                self.assertEqual(emp_data["code"], "ADN-001")

                td_sync = self.client.post("/api/tuyen-dung/sync", json={
                    "data": [{"id": "UV-T1", "name": "Trần Turso", "stage": "Mới", "updatedAtTs": 1700000000000}],
                    "customBank": {},
                    "deletedIds": {},
                    "lastSyncTs": 0,
                })
                self.assertEqual(td_sync.status_code, 200)
                self.assertEqual(td_sync.json()["data"][0]["id"], "UV-T1")

                dash = self.client.get("/api/dashboard?month=2026-12").json()
                self.assertEqual(dash["stats"]["active_employees"], 1)
                self.assertEqual(dash["stats"]["open_candidates"], 1)
        finally:
            os.environ.pop("TURSO_DATABASE_URL", None)
            os.environ.pop("TURSO_AUTH_TOKEN", None)
            mem_db.close()


if __name__ == "__main__":
    unittest.main()
