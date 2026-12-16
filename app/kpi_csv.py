import csv
import io
import re
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional, Tuple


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


def _parse_score(val: Any) -> Optional[float]:
    if val is None:
        return None
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return float(val)
    s = str(val).strip()
    if not s or s.lower() in ("chưa xếp loại", "chua xep loai", "n/a", "-", "—"):
        return None
    try:
        return float(s.replace(",", "."))
    except ValueError:
        return None


def _norm_header(val: Any) -> str:
    s = str(val or "").strip().replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")
    return s


def _extract_month_from_text(text: str) -> Optional[str]:
    if not text:
        return None
    s = str(text).strip()
    # Explicit "THÁNG 12/2026", "T12/2026", "THANG 12-2026"
    m = re.search(r"(?:TH[AÁ]NG|T)\s*(\d{1,2})\s*[-/._]\s*(\d{4})", s, re.IGNORECASE)
    if m:
        mo, yr = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12 and 2000 <= yr <= 2100:
            return f"{yr:04d}-{mo:02d}"
    # ISO "2026-12" or "2026/12"
    m = re.search(r"\b(20\d{2})[-/](\d{1,2})\b", s)
    if m:
        yr, mo = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12:
            return f"{yr:04d}-{mo:02d}"
    # Plain "12/2026" or "12-2026"
    m = re.search(r"\b(\d{1,2})[-/](20\d{2})\b", s)
    if m:
        mo, yr = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12:
            return f"{yr:04d}-{mo:02d}"
    return None


def _col_letters_to_idx(letters: str) -> int:
    idx = 0
    for ch in letters.upper():
        if "A" <= ch <= "Z":
            idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return max(0, idx - 1)


def read_xlsx_sheets(raw_bytes: bytes) -> List[Tuple[str, List[List[str]]]]:
    """Pure-stdlib .xlsx/.xlsm reader returning [(sheet_name, rows), ...]."""
    sheets_out: List[Tuple[str, List[List[str]]]] = []
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        names_set = set(zf.namelist())

        # 1. Shared strings table
        shared_strings: List[str] = []
        if "xl/sharedStrings.xml" in names_set:
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in ss_root.iter():
                if si.tag.endswith("}si") or si.tag == "si":
                    parts = []
                    for node in si.iter():
                        if node.tag.endswith("}t") or node.tag == "t":
                            if node.text:
                                parts.append(node.text)
                    shared_strings.append("".join(parts))

        # 2. Discover ordered sheets via workbook.xml + rels
        sheet_entries: List[Tuple[str, str]] = []
        if "xl/workbook.xml" in names_set:
            rels_map: Dict[str, str] = {}
            if "xl/_rels/workbook.xml.rels" in names_set:
                rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
                for rel in rels_root:
                    rid = rel.attrib.get("Id") or ""
                    target = rel.attrib.get("Target") or ""
                    if rid and target:
                        target_clean = target.lstrip("/")
                        if not target_clean.startswith("xl/"):
                            target_clean = f"xl/{target_clean}"
                        rels_map[rid] = target_clean

            wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
            for elem in wb_root.iter():
                if elem.tag.endswith("}sheet") or elem.tag == "sheet":
                    sname = elem.attrib.get("name") or "Sheet"
                    rid = ""
                    for k, v in elem.attrib.items():
                        if k.endswith("}id") or k == "r:id":
                            rid = v
                            break
                    target_path = rels_map.get(rid, "")
                    if target_path and target_path in names_set:
                        sheet_entries.append((sname, target_path))

        if not sheet_entries:
            ws_files = sorted(
                n for n in names_set
                if re.match(r"^xl/worksheets/sheet\d+\.xml$", n, re.IGNORECASE)
            )
            for idx, path in enumerate(ws_files, start=1):
                sheet_entries.append((f"Sheet{idx}", path))

        # 3. Parse each worksheet XML into 2D list of strings
        for sname, path in sheet_entries:
            ws_root = ET.fromstring(zf.read(path))
            row_map: Dict[int, Dict[int, str]] = {}
            max_row = -1
            max_col = -1
            auto_row = 0

            for row_el in ws_root.iter():
                if not (row_el.tag.endswith("}row") or row_el.tag == "row"):
                    continue
                r_attr = row_el.attrib.get("r")
                if r_attr and r_attr.isdigit():
                    r_idx = int(r_attr) - 1
                    auto_row = r_idx + 1
                else:
                    r_idx = auto_row
                    auto_row += 1

                cells: Dict[int, str] = row_map.setdefault(r_idx, {})
                auto_col = 0
                for c_el in row_el:
                    if not (c_el.tag.endswith("}c") or c_el.tag == "c"):
                        continue
                    ref = c_el.attrib.get("r") or ""
                    m_ref = re.match(r"^([A-Za-z]+)", ref)
                    if m_ref:
                        c_idx = _col_letters_to_idx(m_ref.group(1))
                        auto_col = c_idx + 1
                    else:
                        c_idx = auto_col
                        auto_col += 1

                    c_type = c_el.attrib.get("t", "")
                    val_str = ""
                    if c_type == "inlineStr":
                        parts = []
                        for node in c_el.iter():
                            if node.tag.endswith("}t") or node.tag == "t":
                                if node.text:
                                    parts.append(node.text)
                        val_str = "".join(parts)
                    else:
                        v_text = None
                        for child in c_el:
                            if child.tag.endswith("}v") or child.tag == "v":
                                v_text = child.text
                                break
                        if v_text is not None:
                            if c_type == "s":
                                try:
                                    s_idx = int(v_text)
                                    val_str = shared_strings[s_idx] if 0 <= s_idx < len(shared_strings) else ""
                                except ValueError:
                                    val_str = ""
                            elif c_type == "b":
                                val_str = "TRUE" if v_text == "1" else "FALSE"
                            elif c_type == "e":
                                val_str = ""
                            else:
                                val_str = str(v_text)

                    if val_str != "":
                        cells[c_idx] = val_str
                        if r_idx > max_row:
                            max_row = r_idx
                        if c_idx > max_col:
                            max_col = c_idx

            if max_row < 0 or max_col < 0:
                sheets_out.append((sname, []))
                continue

            grid: List[List[str]] = []
            for r_idx in range(max_row + 1):
                cdict = row_map.get(r_idx)
                if not cdict:
                    grid.append([""] * (max_col + 1))
                else:
                    grid.append([cdict.get(c_idx, "") for c_idx in range(max_col + 1)])
            sheets_out.append((sname, grid))

    return sheets_out


def _parse_matrix_rows(
    rows: List[List[str]],
    default_month: Optional[str] = None,
    sheet_name: str = "",
) -> List[Dict[str, Any]]:
    """Parse one or more monthly KPI matrix blocks formatted like PKD Auto Đông Nam."""
    blocks: List[Dict[str, Any]] = []
    sheet_month = _extract_month_from_text(sheet_name)

    def _first_nonempty(row: List[str], limit: int = 4) -> str:
        for cell in row[:limit]:
            s = str(cell or "").strip()
            if s:
                return s
        return ""

    i = 0
    while i < len(rows):
        row = rows[i]
        first_cell = _first_nonempty(row, 4)
        first_up = first_cell.upper()
        m = re.search(r"THÁNG\s+(\d{1,2})/(\d{4})", first_up)
        if not m:
            extracted = _extract_month_from_text(first_cell)
        else:
            extracted = f"{int(m.group(2)):04d}-{int(m.group(1)):02d}"

        is_kpi_title = (
            "BẢNG XẾP HẠNG KPI" in first_up
            or "BANG XEP HANG KPI" in _norm_header(first_cell).replace("_", " ").upper()
            or "BẢNG ĐÁNH GIÁ KPI" in first_up
            or "BANG DANH GIA KPI" in _norm_header(first_cell).replace("_", " ").upper()
        )
        if extracted and (is_kpi_title or m is not None):
            month_str = extracted
            is_header = True
        elif is_kpi_title and (default_month or sheet_month):
            month_str = default_month or sheet_month or ""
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

        # Auto-detect where employee columns start (normally index 4, right after "Điểm tối đa")
        col_start = 4
        for ci, cell in enumerate(name_row[:8]):
            nk = _norm_header(cell)
            if nk in ("diem_toi_da", "toi_da", "max_score"):
                col_start = ci + 1
                break

        emp_cols = []
        current_branch = ""
        for col_idx in range(col_start, len(name_row)):
            b_val = str(branch_row[col_idx] if col_idx < len(branch_row) else "").strip()
            if b_val:
                current_branch = b_val
            emp_name = str(name_row[col_idx] or "").strip()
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
            c0 = _first_nonempty(r, 2)
            if c0.upper().startswith("BẢNG XẾP HẠNG KPI") or c0.upper().startswith("BẢNG ĐÁNH GIÁ KPI"):
                break
            c0_low = c0.lower()
            c0_norm = _norm_header(c0)
            if c0_low.startswith("doanh số") or c0_norm.startswith("doanh_so"):
                matched_rows["c1_sales"] = r
            elif c0_low.startswith("chăm sóc kh") or c0_norm.startswith("cham_soc_kh"):
                matched_rows["c2_care"] = r
            elif c0_low.startswith("khai thác thông tin") or c0_norm.startswith("khai_thac_thong_tin"):
                matched_rows["c3_info"] = r
            elif c0_low.startswith("báo cáo kh ấm hot") or c0_norm.startswith("bao_cao_kh_am"):
                matched_rows["c4_hot"] = r
            elif c0_low.startswith("báo cáo - đảm bảo") or c0_norm.startswith("bao_cao_dam_bao") or c0_norm.startswith("bao_cao_mkt"):
                matched_rows["c5_mkt_daily"] = r
            elif c0_low.startswith("hoạt động mkt hệ thống") or c0_norm.startswith("hoat_dong_mkt_he_thong"):
                matched_rows["c6_mkt_system"] = r
            elif c0_low.startswith("hoạt động giao xe") or c0_norm.startswith("hoat_dong_giao_xe"):
                matched_rows["c7_delivery"] = r
            elif c0_low.startswith("đi muộn quá 5 phút") or c0_norm.startswith("di_muon"):
                matched_rows["c8_late"] = r
            elif c0_low.startswith("nghỉ quá số ngày quy định") or c0_norm.startswith("nghi_qua_so_ngay"):
                matched_rows["c9_absence"] = r
            elif c0_low.startswith("tham gia các công việc tập thể") or c0_norm.startswith("tham_gia_cac_cong_viec_tap_the"):
                matched_rows["c10_teamwork"] = r
            elif c0_low == "tổng điểm" or c0_norm == "tong_diem":
                total_row = r
            elif c0_low in ("phân loại", "xếp loại") or c0_norm in ("phan_loai", "xep_loai"):
                grade_row = r
            elif c0_low in ("nhận xét", "ghi chú") or c0_norm in ("nhan_xet", "ghi_chu"):
                comment_row = r
            j += 1

        if emp_cols and (matched_rows or total_row):
            records = []
            for emp in emp_cols:
                idx = emp["col_idx"]
                unranked = False
                empty_count = 0
                for k in criteria_keys:
                    row_data = matched_rows.get(k, [])
                    raw = str(row_data[idx] if idx < len(row_data) else "").strip()
                    if raw.lower() in ("chưa xếp loại", "chua xep loai"):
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
                csv_grade = str(grade_row[idx] if grade_row and idx < len(grade_row) else "").strip().upper()
                comment = str(comment_row[idx] if comment_row and idx < len(comment_row) else "").strip()

                records.append({
                    "month": month_str,
                    "employee_name": emp["name"],
                    "department": emp["department"],
                    **s,
                    "unranked": 1 if unranked else 0,
                    "over_3_absences": 0,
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


def _match_flat_column(norm_key: str) -> Optional[str]:
    if not norm_key:
        return None
    if norm_key in ("ho_va_ten", "ho_ten", "ten_nhan_vien", "ten_nv", "nhan_vien", "ho_ten_nv", "employee_name", "full_name", "ten") or "ho_va_ten" in norm_key or "ho_ten" in norm_key or "ten_nhan_vien" in norm_key:
        return "employee_name"
    if norm_key in ("phong_ban", "chi_nhanh", "bo_phan", "phong_ban_chi_nhanh", "chi_nhanh_phong_ban", "department", "branch") or "phong_ban" in norm_key or "chi_nhanh" in norm_key:
        return "department"
    if norm_key in ("thang", "ky", "ky_danh_gia", "thang_danh_gia", "month", "period") or norm_key.startswith("thang_") or norm_key.startswith("ky_danh_gia"):
        return "month"
    if norm_key in ("c1_sales", "c1", "doanh_so", "doanh_thu") or "doanh_so" in norm_key or norm_key.startswith("1_doanh_so"):
        return "c1_sales"
    if norm_key in ("c2_care", "c2", "cskh") or "cham_soc" in norm_key:
        return "c2_care"
    if norm_key in ("c3_info", "c3") or "khai_thac" in norm_key or "thong_tin_kh" in norm_key:
        return "c3_info"
    if norm_key in ("c4_hot", "c4") or "kh_am" in norm_key or "kh_hot" in norm_key or "kh_nong" in norm_key or "khach_nong" in norm_key or "bao_cao_kh" in norm_key:
        return "c4_hot"
    if norm_key in ("c5_mkt_daily", "c5") or "mkt_ngay" in norm_key or "mkt_hang_ngay" in norm_key or "bc_mkt" in norm_key or "bao_cao_mkt" in norm_key or "quang_cao" in norm_key:
        return "c5_mkt_daily"
    if norm_key in ("c6_mkt_system", "c6") or "mkt_he_thong" in norm_key or "mkt_fb" in norm_key or "nen_tang" in norm_key:
        return "c6_mkt_system"
    if norm_key in ("c7_delivery", "c7") or "giao_xe" in norm_key:
        return "c7_delivery"
    if norm_key in ("c8_late", "c8") or "di_muon" in norm_key:
        return "c8_late"
    if norm_key in ("c9_absence", "c9") or ("nghi_qua" in norm_key and "3" not in norm_key) or norm_key in ("nghi_phep", "ngay_nghi") or "nghi_phep" in norm_key:
        return "c9_absence"
    if norm_key in ("c10_teamwork", "c10") or "tap_the" in norm_key or "teamwork" in norm_key:
        return "c10_teamwork"
    if norm_key in ("tong_diem", "tong_kpi", "diem_kpi", "tong", "total_score", "total") or "tong_diem" in norm_key or "tong_kpi" in norm_key:
        return "total_score"
    if norm_key in ("xep_loai", "phan_loai", "hang", "grade") or "xep_loai" in norm_key or "phan_loai" in norm_key:
        return "grade"
    if norm_key in ("chua_xep_loai", "chua_xl", "unranked"):
        return "unranked"
    if "nghi_qua_3" in norm_key or norm_key == "over_3_absences":
        return "over_3_absences"
    if norm_key in ("nhan_xet", "ghi_chu", "danh_gia", "comment", "notes", "note") or "nhan_xet" in norm_key or "ghi_chu" in norm_key:
        return "comment"
    return None


def _parse_flat_kpi_rows(
    rows: List[List[str]],
    default_month: Optional[str] = None,
    sheet_name: str = "",
) -> List[Dict[str, Any]]:
    """Parse a flat row-per-employee KPI table (Excel/CSV)."""
    if not rows:
        return []

    criteria_keys = [
        "c1_sales", "c2_care", "c3_info", "c4_hot",
        "c5_mkt_daily", "c6_mkt_system", "c7_delivery",
        "c8_late", "c9_absence", "c10_teamwork",
    ]
    kpi_indicator_fields = set(criteria_keys) | {"total_score", "grade"}

    header_row_idx = -1
    col_map: Dict[str, int] = {}
    detected_title_month = _extract_month_from_text(sheet_name)

    scan_limit = min(len(rows), 15)
    for r_idx in range(scan_limit):
        row = rows[r_idx]
        candidate: Dict[str, int] = {}
        for c_idx, cell in enumerate(row):
            nk = _norm_header(cell)
            field = _match_flat_column(nk)
            if field and field not in candidate:
                candidate[field] = c_idx
        if "employee_name" in candidate and any(k in candidate for k in kpi_indicator_fields):
            header_row_idx = r_idx
            col_map = candidate
            break
        if not detected_title_month:
            for cell in row[:4]:
                m_found = _extract_month_from_text(str(cell or ""))
                if m_found:
                    detected_title_month = m_found
                    break

    if header_row_idx < 0:
        return []

    fallback_month = detected_title_month or default_month or ""
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    month_order: List[str] = []

    skip_names = {"tong", "tong_cong", "trung_binh", "ghi_chu", "phan_loai", "xep_loai", "giam_doc", "pho_tong"}

    for r_idx in range(header_row_idx + 1, len(rows)):
        row = rows[r_idx]
        name_idx = col_map["employee_name"]
        emp_name = str(row[name_idx] if name_idx < len(row) else "").strip()
        if not emp_name or _norm_header(emp_name) in skip_names:
            continue

        dept = "Phòng Kinh doanh"
        if "department" in col_map and col_map["department"] < len(row):
            d_val = str(row[col_map["department"]] or "").strip()
            if d_val:
                dept = d_val

        row_month = fallback_month
        if "month" in col_map and col_map["month"] < len(row):
            m_val = _extract_month_from_text(str(row[col_map["month"]] or ""))
            if m_val:
                row_month = m_val
        if not row_month:
            row_month = default_month or ""
        if not row_month:
            continue

        unranked = False
        if "unranked" in col_map and col_map["unranked"] < len(row):
            u_raw = _norm_header(row[col_map["unranked"]])
            if u_raw in ("1", "true", "yes", "co", "x", "chua_xep_loai", "chua_xl"):
                unranked = True

        over_3 = False
        if "over_3_absences" in col_map and col_map["over_3_absences"] < len(row):
            o_raw = _norm_header(row[col_map["over_3_absences"]])
            if o_raw in ("1", "true", "yes", "co", "x"):
                over_3 = True

        scores: Dict[str, float] = {}
        any_crit_present = False
        for k in criteria_keys:
            if k in col_map and col_map[k] < len(row):
                raw = str(row[col_map[k]] or "").strip()
                if raw.lower() in ("chưa xếp loại", "chua xep loai"):
                    unranked = True
                parsed = _parse_score(raw)
                if parsed is not None:
                    any_crit_present = True
                scores[k] = 0.0 if parsed is None else parsed
            else:
                scores[k] = 0.0

        explicit_total = None
        if "total_score" in col_map and col_map["total_score"] < len(row):
            raw_tot = str(row[col_map["total_score"]] or "").strip()
            if raw_tot.lower() in ("chưa xếp loại", "chua xep loai"):
                unranked = True
            explicit_total = _parse_score(raw_tot)

        if not any_crit_present and explicit_total is None:
            unranked = True

        biz = round(scores["c1_sales"] + scores["c2_care"] + scores["c3_info"] + scores["c4_hot"], 2)
        mkt = round(scores["c5_mkt_daily"] + scores["c6_mkt_system"] + scores["c7_delivery"], 2)
        disc = round(scores["c8_late"] + scores["c9_absence"] + scores["c10_teamwork"], 2)
        calc_total = round(biz + mkt + disc, 2)
        final_total = 0.0 if unranked else (explicit_total if (explicit_total is not None and not any_crit_present) else (explicit_total if explicit_total is not None else calc_total))

        explicit_grade = ""
        if "grade" in col_map and col_map["grade"] < len(row):
            g_raw = str(row[col_map["grade"]] or "").strip().upper()
            if g_raw in ("A", "B", "C", "D"):
                explicit_grade = g_raw
            elif "CHƯA" in g_raw or "CHUA" in g_raw:
                unranked = True

        grade = "D" if unranked else (explicit_grade or compute_grade(final_total, over_3_absences=over_3))

        comment = ""
        if "comment" in col_map and col_map["comment"] < len(row):
            comment = str(row[col_map["comment"]] or "").strip()

        rec = {
            "month": row_month,
            "employee_name": emp_name,
            "department": dept,
            **scores,
            "unranked": 1 if unranked else 0,
            "over_3_absences": 1 if over_3 else 0,
            "business_score": 0.0 if unranked else biz,
            "mkt_score": 0.0 if unranked else mkt,
            "discipline_score": 0.0 if unranked else disc,
            "total_score": 0.0 if unranked else final_total,
            "grade": grade,
            "comment": comment,
        }
        if row_month not in grouped:
            grouped[row_month] = []
            month_order.append(row_month)
        grouped[row_month].append(rec)

    return [{"month": m, "records": grouped[m]} for m in month_order if grouped[m]]


def parse_kpi_rows(
    rows: List[List[str]],
    default_month: Optional[str] = None,
    sheet_name: str = "",
) -> List[Dict[str, Any]]:
    """Parse KPI records from a 2D spreadsheet grid (supports both Matrix and Flat Table)."""
    blocks = _parse_matrix_rows(rows, default_month=default_month, sheet_name=sheet_name)
    if blocks:
        return blocks
    return _parse_flat_kpi_rows(rows, default_month=default_month, sheet_name=sheet_name)


def parse_kpi_csv_text(csv_text: str, default_month: Optional[str] = None) -> List[Dict[str, Any]]:
    """Parse one or more monthly KPI blocks from CSV/TSV text (matrix or flat table)."""
    sample = "\n".join(csv_text.splitlines()[:10])
    delimiter = ","
    if sample.count(";") > sample.count(",") * 2 and sample.count(";") >= 3:
        delimiter = ";"
    elif sample.count("\t") > sample.count(",") * 2 and sample.count("\t") >= 3:
        delimiter = "\t"
    rows = list(csv.reader(io.StringIO(csv_text), delimiter=delimiter))
    return parse_kpi_rows(rows, default_month=default_month)


def parse_kpi_file_bytes(
    raw_bytes: bytes,
    filename: str = "",
    default_month: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Parse KPI blocks from an uploaded .xlsx, .xlsm, or .csv/.tsv file."""
    fname = (filename or "").lower()
    is_xlsx = raw_bytes[:2] == b"PK" or fname.endswith((".xlsx", ".xlsm"))
    if is_xlsx:
        try:
            sheets = read_xlsx_sheets(raw_bytes)
        except (zipfile.BadZipFile, ET.ParseError, KeyError) as exc:
            raise ValueError(f"File Excel không hợp lệ hoặc bị hỏng: {exc}") from exc
        merged: Dict[str, List[Dict[str, Any]]] = {}
        month_order: List[str] = []
        for sname, grid in sheets:
            if not grid:
                continue
            for b in parse_kpi_rows(grid, default_month=default_month, sheet_name=sname):
                m = b["month"]
                if m not in merged:
                    merged[m] = []
                    month_order.append(m)
                merged[m].extend(b["records"])
        return [{"month": m, "records": merged[m]} for m in month_order if merged[m]]

    # Decode CSV / TSV text safely
    if raw_bytes.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw_bytes.decode("utf-16", errors="replace")
    else:
        try:
            text = raw_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw_bytes.decode("cp1258", errors="replace")
    return parse_kpi_csv_text(text, default_month=default_month)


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
