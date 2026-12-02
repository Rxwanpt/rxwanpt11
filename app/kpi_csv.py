import csv
import io
import re
from typing import Any, Dict, List, Optional


KPI_CRITERIA = [
    {
        "key": "c1_sales",
        "group": "CHUYÊN MÔN KINH DOANH",
        "group_max": 50,
        "name": "Doanh số - Số HĐ ký mới trong tháng, cọc ít nhất 10 triệu",
        "method": "Mỗi chỉ tiêu không hoàn thành trừ theo tỷ lệ 30 điểm / tổng chỉ tiêu",
        "evaluator": "PKD - Data CRM",
        "max_score": 30,
    },
    {
        "key": "c2_care",
        "group": "CHUYÊN MÔN KINH DOANH",
        "group_max": 50,
        "name": "Chăm sóc KH - Đảm bảo liên hệ chăm sóc KH định kỳ đầy đủ theo định hướng của công ty",
        "method": "KH đừng quên cuối mỗi tuần được đưa về 0, TCN đánh giá mỗi t7 hàng tuần, mỗi tuần còn KH đừng quên - 1 điểm",
        "evaluator": "PKD - Data CRM",
        "max_score": 5,
    },
    {
        "key": "c3_info",
        "group": "CHUYÊN MÔN KINH DOANH",
        "group_max": 50,
        "name": "Khai thác thông tin - Số lượng thông tin KH quan tâm sản phẩm khai thác được trong tháng, 30 thông tin/NVKD",
        "method": "Tính điểm theo số thông tin đưa về/30, tối đa 10 điểm",
        "evaluator": "PKD - Data CRM",
        "max_score": 10,
    },
    {
        "key": "c4_hot",
        "group": "CHUYÊN MÔN KINH DOANH",
        "group_max": 50,
        "name": "Báo cáo KH ấm hot - cập nhật đầy đủ nội dung tình huống trước khi vào giai đoạn chốt",
        "method": "Trưởng CN theo dõi, đánh giá & chịu TN. Mỗi TH ko báo cáo trừ 2 điểm, quá 3 TH trừ về 0",
        "evaluator": "PKD - Data CRM",
        "max_score": 5,
    },
    {
        "key": "c5_mkt_daily",
        "group": "TUÂN THỦ CHÍNH SÁCH MKT",
        "group_max": 30,
        "name": "Báo cáo - Đảm bảo việc báo cáo tình trạng quảng cáo hàng ngày để TCN, BLĐ & BP Marketing nắm được tình hình quảng cáo của NVKD",
        "method": "Báo cáo MKT hàng ngày của NVKD, 1 ngày không báo cáo đúng giờ, chính xác - 1 điểm",
        "evaluator": "Marketing - BC MKT hàng ngày",
        "max_score": 10,
    },
    {
        "key": "c6_mkt_system",
        "group": "TUÂN THỦ CHÍNH SÁCH MKT",
        "group_max": 30,
        "name": "Hoạt động MKT hệ thống - Đảm bảo xây dựng các nền tảng bán hàng facebook, zalo, youtube theo đúng định hướng của công ty",
        "method": "Báo cáo hoạt động MKT của PKD, mỗi kênh bán hàng không đạt tiêu chí - 3 điểm",
        "evaluator": "Marketing - BC hoạt động MKT",
        "max_score": 10,
    },
    {
        "key": "c7_delivery",
        "group": "TUÂN THỦ CHÍNH SÁCH MKT",
        "group_max": 30,
        "name": "Hoạt động giao xe - Thực hiện & báo cáo đầy đủ các hoạt động đối với KH đúng quy trình giao xe của công ty (follow FB, Zalo & Google Maps)",
        "method": "Báo cáo hoạt động giao xe, mỗi xe giao không làm báo cáo - 3 điểm",
        "evaluator": "Marketing - BC giao xe",
        "max_score": 10,
    },
    {
        "key": "c8_late",
        "group": "THỰC HIỆN NỀ NẾP QUY ĐỊNH",
        "group_max": 20,
        "name": "Đi muộn quá 5 phút: Hai lần đầu được nhắc nhở. Từ lần vi phạm thứ 3, mỗi lần vi phạm bị trừ 2 điểm.",
        "method": "Dựa vào thông tin chấm công của HCNS",
        "evaluator": "BP HCNS",
        "max_score": 10,
    },
    {
        "key": "c9_absence",
        "group": "THỰC HIỆN NỀ NẾP QUY ĐỊNH",
        "group_max": 20,
        "name": "Nghỉ quá số ngày quy định (1 lần/1 tháng). Mỗi ngày trừ 2 điểm. Quá 3 ngày trừ 1 hạng xếp loại (trừ BKK được duyệt).",
        "method": "Dựa vào thông tin chấm công của HCNS",
        "evaluator": "BP HCNS",
        "max_score": 5,
    },
    {
        "key": "c10_teamwork",
        "group": "THỰC HIỆN NỀ NẾP QUY ĐỊNH",
        "group_max": 20,
        "name": "Tham gia các công việc tập thể của Công ty",
        "method": "Dựa trên các hoạt động tập thể & hỗ trợ đồng nghiệp trong hệ thống trong công tác kinh doanh",
        "evaluator": "PKD - Đánh giá của TCN",
        "max_score": 5,
    },
]


def compute_grade(total_score: float, over_3_absences: bool = False) -> str:
    if total_score >= 85:
        grade = "A"
    elif total_score >= 75:
        grade = "B"
    elif total_score >= 60:
        grade = "C"
    else:
        grade = "D"

    if over_3_absences:
        downgrade = {"A": "B", "B": "C", "C": "D", "D": "D"}
        grade = downgrade[grade]
    return grade


def _parse_score(val: str) -> Optional[float]:
    val = (val or "").strip()
    if not val or val.lower() == "chưa xếp loại":
        return None
    try:
        return float(val.replace(",", "."))
    except ValueError:
        return None


def parse_kpi_csv_text(csv_text: str, default_month: Optional[str] = None) -> List[Dict[str, Any]]:
    """Parse one or more monthly KPI blocks formatted like PKD Auto Đông Nam CSV."""
    rows = list(csv.reader(io.StringIO(csv_text)))
    blocks: List[Dict[str, Any]] = []

    i = 0
    while i < len(rows):
        row = rows[i]
        first_cell = (row[0] if row else "").strip()
        m = re.search(r"THÁNG\s+(\d{1,2})/(\d{4})", first_cell.upper())
        if not m and first_cell.startswith("BẢNG XẾP HẠNG KPI") and default_month:
            month_str = default_month
            is_header = True
        elif m:
            month_str = f"{int(m.group(2)):04d}-{int(m.group(1)):02d}"
            is_header = True
        else:
            is_header = False
            month_str = ""

        if not is_header:
            i += 1
            continue

        if i + 2 >= len(rows):
            break
        branch_row = rows[i + 1]
        name_row = rows[i + 2]

        emp_cols = []
        current_branch = ""
        for col_idx in range(4, len(name_row)):
            b_val = (branch_row[col_idx] if col_idx < len(branch_row) else "").strip()
            if b_val:
                current_branch = b_val
            emp_name = (name_row[col_idx] or "").strip()
            if emp_name:
                emp_cols.append({
                    "col_idx": col_idx,
                    "name": emp_name,
                    "department": current_branch or "PKD",
                    "scores": {},
                    "unranked": False,
                    "csv_total": None,
                    "csv_grade": None,
                    "comment": "",
                })

        j = i + 3
        criteria_keys = [
            "c1_sales", "c2_care", "c3_info", "c4_hot",
            "c5_mkt_daily", "c6_mkt_system", "c7_delivery",
            "c8_late", "c9_absence", "c10_teamwork",
        ]
        matched_rows: Dict[str, List[str]] = {}
        total_row: Optional[List[str]] = None
        grade_row: Optional[List[str]] = None
        comment_row: Optional[List[str]] = None

        while j < len(rows):
            r = rows[j]
            c0 = (r[0] if r else "").strip()
            if c0.startswith("BẢNG XẾP HẠNG KPI"):
                break
            c0_low = c0.lower()
            if c0_low.startswith("doanh số"):
                matched_rows["c1_sales"] = r
            elif c0_low.startswith("chăm sóc kh"):
                matched_rows["c2_care"] = r
            elif c0_low.startswith("khai thác thông tin"):
                matched_rows["c3_info"] = r
            elif c0_low.startswith("báo cáo kh ấm hot"):
                matched_rows["c4_hot"] = r
            elif c0_low.startswith("báo cáo - đảm bảo"):
                matched_rows["c5_mkt_daily"] = r
            elif c0_low.startswith("hoạt động mkt hệ thống"):
                matched_rows["c6_mkt_system"] = r
            elif c0_low.startswith("hoạt động giao xe"):
                matched_rows["c7_delivery"] = r
            elif c0_low.startswith("đi muộn quá 5 phút"):
                matched_rows["c8_late"] = r
            elif c0_low.startswith("nghỉ quá số ngày quy định"):
                matched_rows["c9_absence"] = r
            elif c0_low.startswith("tham gia các công việc tập thể"):
                matched_rows["c10_teamwork"] = r
            elif c0_low == "tổng điểm":
                total_row = r
            elif c0_low == "phân loại":
                grade_row = r
            elif c0_low == "nhận xét":
                comment_row = r
            j += 1

        records = []
        for emp in emp_cols:
            idx = emp["col_idx"]
            unranked = False
            empty_count = 0
            for k in criteria_keys:
                row_data = matched_rows.get(k, [])
                raw = (row_data[idx] if idx < len(row_data) else "").strip()
                if raw.lower() == "chưa xếp loại":
                    unranked = True
                if not raw:
                    empty_count += 1
                parsed = _parse_score(raw)
                emp["scores"][k] = 0.0 if parsed is None else parsed

            if empty_count == len(criteria_keys):
                unranked = True

            s = emp["scores"]
            biz = round(s["c1_sales"] + s["c2_care"] + s["c3_info"] + s["c4_hot"], 2)
            mkt = round(s["c5_mkt_daily"] + s["c6_mkt_system"] + s["c7_delivery"], 2)
            disc = round(s["c8_late"] + s["c9_absence"] + s["c10_teamwork"], 2)
            total = round(biz + mkt + disc, 2)

            csv_total = _parse_score(total_row[idx]) if total_row and idx < len(total_row) else None
            csv_grade = (grade_row[idx] if grade_row and idx < len(grade_row) else "").strip()
            comment = (comment_row[idx] if comment_row and idx < len(comment_row) else "").strip()

            records.append({
                "month": month_str,
                "employee_name": emp["name"],
                "department": emp["department"],
                **s,
                "unranked": 1 if unranked else 0,
                "business_score": biz,
                "mkt_score": mkt,
                "discipline_score": disc,
                "total_score": csv_total if csv_total is not None else total,
                "grade": csv_grade if csv_grade in ("A", "B", "C", "D") else compute_grade(total),
                "comment": comment,
            })

        blocks.append({"month": month_str, "records": records})
        i = j

    return blocks


def export_kpi_csv_text(month: str, records: List[Dict[str, Any]]) -> str:
    """Export monthly KPI records in the exact PKD Auto Đông Nam CSV matrix format."""
    y, m = month.split("-")
    title = f"BẢNG XẾP HẠNG KPI THÁNG {int(m)}/{y} - PKD AUTO ĐÔNG NAM"

    branch_order = ["CN Mê Linh", "CN Thanh Trì", "CN Chương Mỹ", "CN Nam Định", "BP Hotline"]
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for rec in records:
        dept = rec.get("department") or "PKD"
        grouped.setdefault(dept, []).append(rec)

    ordered_emps: List[Dict[str, Any]] = []
    for b in branch_order:
        if b in grouped:
            ordered_emps.extend(grouped.pop(b))
    for b in sorted(grouped.keys()):
        ordered_emps.extend(grouped[b])

    buf = io.StringIO()
    writer = csv.writer(buf)
    total_cols = 4 + len(ordered_emps)

    def pad(row: List[Any]) -> List[Any]:
        return row + [""] * max(0, total_cols - len(row))

    writer.writerow(pad([title]))

    branch_row = ["", "", "", ""]
    last_branch = None
    for emp in ordered_emps:
        dept = emp.get("department") or ""
        if dept != last_branch:
            branch_row.append(dept)
            last_branch = dept
        else:
            branch_row.append("")
    writer.writerow(branch_row)

    writer.writerow(["Tiêu chí đánh giá", "Cách thức đánh giá", "Bộ phận Đánh giá", "Điểm tối đa"] + [e["employee_name"] for e in ordered_emps])

    def val_cell(e: Dict[str, Any], key: str) -> Any:
        if e.get("unranked"):
            return "Chưa xếp loại"
        v = e.get(key, 0)
        return int(v) if float(v).is_integer() else v

    writer.writerow(["ĐÁNH GIÁ VỀ CHUYÊN MÔN KINH DOANH", "", "", 50] + [int(e["business_score"]) if float(e["business_score"]).is_integer() else e["business_score"] for e in ordered_emps])
    for c in KPI_CRITERIA[0:4]:
        writer.writerow([c["name"], c["method"], c["evaluator"], c["max_score"]] + [val_cell(e, c["key"]) for e in ordered_emps])

    writer.writerow(["ĐÁNH GIÁ VỀ TUÂN THỦ CHÍNH SÁCH MKT", "", "", 30] + [int(e["mkt_score"]) if float(e["mkt_score"]).is_integer() else e["mkt_score"] for e in ordered_emps])
    for c in KPI_CRITERIA[4:7]:
        writer.writerow([c["name"], c["method"], c["evaluator"], c["max_score"]] + [val_cell(e, c["key"]) for e in ordered_emps])

    writer.writerow(["ĐÁNH GIÁ VỀ THỰC HIỆN NỀ NẾP QUY ĐỊNH CỦA CÔNG TY", "", "", 20] + [int(e["discipline_score"]) if float(e["discipline_score"]).is_integer() else e["discipline_score"] for e in ordered_emps])
    for c in KPI_CRITERIA[7:10]:
        writer.writerow([c["name"], c["method"], c["evaluator"], c["max_score"]] + [val_cell(e, c["key"]) for e in ordered_emps])

    writer.writerow(["Tổng điểm", "", "", 100] + [int(e["total_score"]) if float(e["total_score"]).is_integer() else e["total_score"] for e in ordered_emps])
    writer.writerow(["Phân loại", "", "", ""] + [e["grade"] for e in ordered_emps])
    writer.writerow(["Nhận xét", "", "", ""] + [e.get("comment") or "" for e in ordered_emps])
    writer.writerow(pad(["Phân loại đánh giá, căn cứ xét thưởng cuối năm:"]))
    writer.writerow(pad(["Tốt (A)", "", "", ">= 85 điểm"]))
    writer.writerow(pad(["Khá (B)", "", "", ">= 75 điểm"]))
    writer.writerow(pad(["Trung bình (C)", "", "", ">= 60 điểm"]))
    writer.writerow(pad(["Yếu (D)", "", "", "< 60 điểm"]))
    writer.writerow(pad([]))
    writer.writerow(pad(["", "GIÁM ĐỐC KINH DOANH", "", "", "", "PHÓ TỔNG GIÁM ĐỐC", "", "", "", "", "PHÒNG HÀNH CHÍNH NHÂN SỰ"]))

    return buf.getvalue()
