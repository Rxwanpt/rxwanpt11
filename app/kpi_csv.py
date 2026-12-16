import csv
import io
import re
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from datetime import date, timedelta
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
    if not s or s.lower() in ("chưa xếp loại", "chua xep loai", "chưa xl", "chua xl", "n/a", "-", "—"):
        return None
    s_clean = re.sub(r"\s*(?:điểm|diem|đ|d)\s*$", "", s, flags=re.IGNORECASE).strip()
    try:
        return float(s_clean.replace(",", "."))
    except ValueError:
        return None


def _norm_header(val: Any) -> str:
    s = str(val or "").strip().replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")
    return s


def _year_from_month(month_str: Optional[str]) -> Optional[int]:
    if not month_str:
        return None
    m = re.match(r"^(20\d{2})-", str(month_str).strip())
    return int(m.group(1)) if m else None


def _extract_month_from_text(text: Any, fallback_year: Optional[int] = None) -> Optional[str]:
    if text is None:
        return None
    s = str(text).strip()
    if not s:
        return None

    # Excel date serial number (e.g. 46357 -> 2026-12-01)
    if re.match(r"^\d{5}(?:\.0+)?$", s):
        serial = int(float(s))
        if 15000 <= serial <= 70000:
            dt = date(1899, 12, 30) + timedelta(days=serial)
            return f"{dt.year:04d}-{dt.month:02d}"

    # "THÁNG 12 NĂM 2026" / "THANG 12 NAM 2026"
    m = re.search(r"TH[AÁ]NG\s*0?(\d{1,2})\s*(?:N[AĂ]M|NAM)\s*(20\d{2})", s, re.IGNORECASE)
    if m:
        mo, yr = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12:
            return f"{yr:04d}-{mo:02d}"

    # Explicit "THÁNG 12/2026", "T12/2026", "THANG 12-2026", "T12.2026"
    m = re.search(r"(?:TH[AÁ]NG|THANG|\bT)\s*0?(\d{1,2})\s*[-/._\s]+\s*(20\d{2})\b", s, re.IGNORECASE)
    if m:
        mo, yr = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12:
            return f"{yr:04d}-{mo:02d}"

    # ISO "2026-12", "2026/12", "2026.12"
    m = re.search(r"\b(20\d{2})[-/.](0?[1-9]|1[0-2])\b", s)
    if m:
        yr, mo = int(m.group(1)), int(m.group(2))
        return f"{yr:04d}-{mo:02d}"

    # Plain "12/2026", "12-2026", "12.2026"
    m = re.search(r"\b(0?[1-9]|1[0-2])[-/.](20\d{2})\b", s)
    if m:
        mo, yr = int(m.group(1)), int(m.group(2))
        return f"{yr:04d}-{mo:02d}"

    # 2-digit year: "THÁNG 12/26", "T12.26", "12/26"
    m = re.search(r"(?:TH[AÁ]NG|THANG|\bT)\s*0?(\d{1,2})\s*[-/._]\s*(\d{2})\b", s, re.IGNORECASE)
    if m:
        mo, yr2 = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12 and 20 <= yr2 <= 49:
            return f"20{yr2:02d}-{mo:02d}"

    # Year-less Vietnamese month: "Tháng 10", "Thang 9", "T10", "T09", "KPI T11"
    if fallback_year and 2000 <= fallback_year <= 2100:
        m = re.search(r"(?:TH[AÁ]NG|THANG)\s*0?(\d{1,2})\b", s, re.IGNORECASE)
        if m:
            mo = int(m.group(1))
            if 1 <= mo <= 12:
                return f"{fallback_year:04d}-{mo:02d}"
        m = re.search(r"(?:^|[\s_\-/])T\s*0?(\d{1,2})(?:$|[\s_\-/])", s, re.IGNORECASE)
        if m:
            mo = int(m.group(1))
            if 1 <= mo <= 12:
                return f"{fallback_year:04d}-{mo:02d}"

    return None


def _col_letters_to_idx(letters: str) -> int:
    idx = 0
    for ch in letters.upper():
        if "A" <= ch <= "Z":
            idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return max(0, idx - 1)


def _parse_cell_ref(ref: str) -> Optional[Tuple[int, int]]:
    m = re.match(r"^([A-Za-z]+)(\d+)$", (ref or "").strip())
    if not m:
        return None
    return int(m.group(2)) - 1, _col_letters_to_idx(m.group(1))


def read_xlsx_sheets(raw_bytes: bytes) -> List[Tuple[str, List[List[str]]]]:
    """Pure-stdlib .xlsx/.xlsm reader returning [(sheet_name, rows), ...], expanding branch/header merges."""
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

            # Expand horizontal branch merges (c >= 2, single row) and metadata vertical merges (c <= 4)
            for mc in ws_root.iter():
                if not (mc.tag.endswith("}mergeCell") or mc.tag == "mergeCell"):
                    continue
                mref = mc.attrib.get("ref") or ""
                if ":" not in mref:
                    continue
                p1, p2 = mref.split(":", 1)
                start_rc = _parse_cell_ref(p1)
                end_rc = _parse_cell_ref(p2)
                if not start_rc or not end_rc:
                    continue
                r1, c1 = start_rc
                r2, c2 = end_rc
                top_val = (row_map.get(r1) or {}).get(c1, "")
                if not top_val:
                    continue
                # Skip huge full-width title banner merges starting at col 0..1 spanning >= 6 cols
                if c1 <= 1 and (c2 - c1) >= 5:
                    continue
                if r1 == r2 and c1 >= 2 and c2 > c1:
                    rdict = row_map.setdefault(r1, {})
                    for cc in range(c1 + 1, c2 + 1):
                        if not rdict.get(cc):
                            rdict[cc] = top_val
                    if c2 > max_col:
                        max_col = c2
                elif c1 == c2 and c1 <= 4 and (r2 - r1) <= 3:
                    for rr in range(r1 + 1, r2 + 1):
                        rdict = row_map.setdefault(rr, {})
                        if not rdict.get(c1):
                            rdict[c1] = top_val
                    if r2 > max_row:
                        max_row = r2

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


_BLOCK_TITLE_EXCLUDES = (
    "chuyen_mon",
    "tuan_thu",
    "thuc_hien_ne_nep",
    "ne_nep_quy_dinh",
    "tieu_chi",
    "cach_thuc",
    "bo_phan_danh_gia",
    "phan_loai_danh_gia",
    "can_cu_xet_thuong",
)


def _detect_kpi_block_title(row: List[str], fallback_year: Optional[int] = None) -> Tuple[bool, Optional[str]]:
    """Detect whether a row is a monthly KPI block title banner (e.g. 'BẢNG XẾP HẠNG KPI THÁNG 10/2026')."""
    if not row:
        return False, None
    non_empty_cells = [str(c or "").strip() for c in row if str(c or "").strip()]
    if not non_empty_cells or len(non_empty_cells) > 4:
        return False, None

    for cell in row[:12]:
        txt = str(cell or "").strip()
        if not txt:
            continue
        norm = _norm_header(txt)
        if any(ex in norm for ex in _BLOCK_TITLE_EXCLUDES):
            continue
        has_kpi_word = (
            "kpi" in norm
            or "bang_xep_hang" in norm
            or "bang_danh_gia" in norm
            or "xep_hang_kpi" in norm
        )
        m_str = _extract_month_from_text(txt, fallback_year=fallback_year)
        if has_kpi_word:
            return True, m_str
        # Standalone month banner row like "THÁNG 11/2026" or "KỲ THÁNG 11/2026"
        if m_str and len(non_empty_cells) <= 2 and len(txt) <= 45:
            if re.match(r"^(?:k[yỳ]\s+)?(?:th[aá]ng|thang|t)\s*\d{1,2}\b", txt, re.IGNORECASE):
                return True, m_str
    return False, None


def _row_criterion_label(row: List[str], limit: int = 4) -> str:
    """Return the first meaningful text label in left metadata columns, skipping pure STT numbers."""
    for cell in row[:max(limit, 2)]:
        s = str(cell or "").strip()
        if not s:
            continue
        if re.match(r"^(?:\d+(?:\.\d+)*|[ivx]+|[a-z])\.?$", s, re.IGNORECASE):
            continue
        return s
    return ""


def _strip_leading_num(norm_key: str) -> str:
    return re.sub(r"^(?:[0-9]+_)+", "", norm_key).strip("_")


def _classify_matrix_row(row: List[str], col_start: int = 4) -> Optional[str]:
    """Classify a KPI matrix row into group, criterion key, total, grade, comment, or header."""
    # Check left metadata cells for table header row
    for cell in row[:max(col_start, 5)]:
        nk = _norm_header(cell)
        if nk in ("tieu_chi_danh_gia", "tieu_chi", "diem_toi_da", "cach_thuc_danh_gia"):
            return "_header"

    label = _row_criterion_label(row, limit=max(col_start, 3))
    if not label:
        return None
    n_raw = _norm_header(label)
    n = _strip_leading_num(n_raw)

    # Group summary rows
    if "chuyen_mon" in n and ("danh_gia" in n or "kinh_doanh" in n):
        return "_group_biz"
    if ("tuan_thu" in n or "chinh_sach" in n) and "mkt" in n:
        return "_group_mkt"
    if ("ne_nep" in n or "quy_dinh" in n) and ("thuc_hien" in n or "danh_gia" in n or "cong_ty" in n) and "nghi" not in n:
        return "_group_disc"

    # 10 Criteria
    if n.startswith("doanh_so") or n.startswith("doanh_thu") or "so_hd_ky_moi" in n:
        return "c1_sales"
    if n.startswith("cham_soc_kh") or n.startswith("cham_soc_khach") or n == "cskh":
        return "c2_care"
    if n.startswith("khai_thac_thong_tin") or n.startswith("khai_thac_tt") or "so_luong_thong_tin" in n:
        return "c3_info"
    if n.startswith("bao_cao_kh_am") or "kh_am_hot" in n or "kh_nong" in n or "khach_nong" in n or "bao_cao_kh_nong" in n:
        return "c4_hot"
    if n.startswith("bao_cao_dam_bao") or n.startswith("bao_cao_mkt") or n.startswith("bc_mkt") or "mkt_hang_ngay" in n or "mkt_ngay" in n or "tinh_trang_quang_cao" in n:
        return "c5_mkt_daily"
    if "mkt_he_thong" in n or "nen_tang_ban_hang" in n or "mkt_fb" in n:
        return "c6_mkt_system"
    if "giao_xe" in n:
        return "c7_delivery"
    if n.startswith("di_muon") or "di_muon_qua" in n:
        return "c8_late"
    if (n.startswith("nghi_qua") or n.startswith("nghi_phep") or "nghi_qua_so_ngay" in n or "so_ngay_nghi" in n) and "xep_loai_cuoi" not in n:
        return "c9_absence"
    if "cong_viec_tap_the" in n or "hoat_dong_tap_the" in n or n.startswith("tap_the"):
        return "c10_teamwork"

    # Summary rows
    if n in ("tong_diem", "tong_kpi", "tong_cong", "tong_so_diem") or n.startswith("tong_diem"):
        return "_total"
    if n in ("phan_loai", "xep_loai", "phan_loai_kpi", "xep_loai_kpi", "hang"):
        return "_grade"
    if n in ("nhan_xet", "ghi_chu", "danh_gia_chung") or n.startswith("nhan_xet"):
        return "_comment"
    return None


def _detect_matrix_col_start(header_rows: List[List[str]], data_rows: List[List[str]]) -> int:
    for r in header_rows:
        for ci, cell in enumerate(r[:9]):
            nk = _norm_header(cell)
            if nk in ("diem_toi_da", "toi_da", "max_score", "diem_chuan", "diem_max", "max", "trong_so") or nk.startswith("diem_toi_da"):
                return ci + 1
    last_meta = -1
    for r in header_rows:
        for ci, cell in enumerate(r[:8]):
            nk = _norm_header(cell)
            if nk in ("stt", "tt", "tieu_chi_danh_gia", "tieu_chi", "cach_thuc_danh_gia", "cach_thuc", "bo_phan_danh_gia", "bo_phan"):
                last_meta = max(last_meta, ci)
    if last_meta >= 0:
        return last_meta + 1
    # Infer from numeric scores on data rows (skip max_score col)
    for r in data_rows[:4]:
        nums = [ci for ci in range(1, min(len(r), 10)) if _parse_score(r[ci]) is not None]
        if len(nums) >= 2:
            return nums[1]
    return 4


_NON_EMPLOYEE_COL_HEADERS = {
    "tong", "tong_cong", "trung_binh", "tb", "diem_tb", "ghi_chu", "note", "notes",
    "avg", "average", "total", "stt", "tt", "tieu_chi", "diem_toi_da", "toi_da",
}
_ROLE_ROW_KEYWORDS = {"nvkd", "nhan_vien", "nhan_vien_kinh_doanh", "sale", "sales", "hotline", "truong_nhom", "quan_ly", "tcn", "ql"}


def _parse_matrix_rows(
    rows: List[List[str]],
    default_month: Optional[str] = None,
    sheet_name: str = "",
    fallback_year: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Parse one or more monthly KPI matrix blocks from a sheet (handles blank rows, merged headers, STT col, title-less tabs)."""
    blocks: List[Dict[str, Any]] = []
    cur_year = fallback_year or _year_from_month(default_month)
    # Pre-scan for any explicit 4-digit year in sheet name or rows
    if not cur_year:
        m_sn = _extract_month_from_text(sheet_name)
        if m_sn:
            cur_year = _year_from_month(m_sn)
    if not cur_year:
        for r in rows[:30]:
            for c in r[:6]:
                m_c = _extract_month_from_text(c)
                if m_c:
                    cur_year = _year_from_month(m_c)
                    break
            if cur_year:
                break

    sheet_month = _extract_month_from_text(sheet_name, fallback_year=cur_year)
    criteria_keys = [c["key"] for c in KPI_CRITERIA]

    i = 0
    while i < len(rows):
        row = rows[i]
        is_title, title_month = _detect_kpi_block_title(row, fallback_year=cur_year)
        started_from_table_header = False

        if is_title:
            if title_month:
                cur_year = _year_from_month(title_month) or cur_year
            month_str = title_month or sheet_month or default_month or ""
            header_scan_start = i + 1
        elif _classify_matrix_row(row, 5) == "_header":
            # Support tabs without a title banner above the table header
            month_str = sheet_month or default_month or ""
            header_scan_start = max(0, i - 1)
            started_from_table_header = True
        else:
            i += 1
            continue

        if not month_str:
            i += 1
            continue

        # Locate first data row (group row or criterion row) within next 10 rows
        first_data_idx = -1
        scan_end = min(len(rows), (i + 1 if started_from_table_header else i + 1) + 10)
        for k in range(i + 1, scan_end):
            if _detect_kpi_block_title(rows[k], fallback_year=cur_year)[0]:
                break
            kind = _classify_matrix_row(rows[k], 5)
            if kind in ("_group_biz", "_group_mkt", "_group_disc") or kind in criteria_keys:
                first_data_idx = k
                break

        if first_data_idx < 0:
            i += 1
            continue

        hdr_start = header_scan_start if not started_from_table_header else max(0, i - 1)
        # Do not bleed into a previous block's rows if started_from_table_header
        if started_from_table_header and hdr_start < i:
            prev_kind = _classify_matrix_row(rows[hdr_start], 5)
            if prev_kind is not None or _detect_kpi_block_title(rows[hdr_start], fallback_year=cur_year)[0]:
                hdr_start = i

        header_rows = rows[hdr_start:first_data_idx]
        col_start = _detect_matrix_col_start(header_rows, rows[first_data_idx:first_data_idx + 5])

        # Identify which header rows contain employee columns (>= col_start)
        candidate_hdrs = [
            r for r in header_rows
            if any(str(r[c] or "").strip() for c in range(col_start, len(r)))
        ]
        if not candidate_hdrs:
            i = first_data_idx + 1
            continue

        name_row = candidate_hdrs[-1]
        branch_row: List[str] = candidate_hdrs[-2] if len(candidate_hdrs) >= 2 else []

        # Guard if bottom row is purely repeated role titles (e.g. NVKD, NVKD...)
        if len(candidate_hdrs) >= 2:
            vals_last = [_norm_header(name_row[c]) for c in range(col_start, len(name_row)) if str(name_row[c] or "").strip()]
            if vals_last and sum(1 for v in vals_last if v in _ROLE_ROW_KEYWORDS) >= max(2, int(len(vals_last) * 0.6)):
                name_row = candidate_hdrs[-2]
                branch_row = candidate_hdrs[-3] if len(candidate_hdrs) >= 3 else []

        emp_cols = []
        current_branch = ""
        for col_idx in range(col_start, len(name_row)):
            b_val = re.sub(r"\s+", " ", str(branch_row[col_idx] if col_idx < len(branch_row) else "")).strip()
            if b_val:
                current_branch = b_val
            emp_name = re.sub(r"\s+", " ", str(name_row[col_idx] or "")).strip()
            if not emp_name or _norm_header(emp_name) in _NON_EMPLOYEE_COL_HEADERS:
                continue
            emp_cols.append({
                "col_idx": col_idx,
                "name": emp_name,
                "department": current_branch or "PKD",
                "scores": {},
            })

        matched_rows: Dict[str, List[str]] = {}
        group_rows: Dict[str, List[str]] = {}
        total_row: Optional[List[str]] = None
        grade_row: Optional[List[str]] = None
        comment_row: Optional[List[str]] = None

        j = first_data_idx
        while j < len(rows):
            r = rows[j]
            if j > first_data_idx and _detect_kpi_block_title(r, fallback_year=cur_year)[0]:
                break
            kind = _classify_matrix_row(r, col_start)
            if kind == "_header" and j > first_data_idx + 1:
                break
            if kind in criteria_keys and kind not in matched_rows:
                matched_rows[kind] = r
            elif kind in ("_group_biz", "_group_mkt", "_group_disc") and kind not in group_rows:
                group_rows[kind] = r
            elif kind == "_total" and total_row is None:
                total_row = r
            elif kind == "_grade" and grade_row is None:
                grade_row = r
            elif kind == "_comment" and comment_row is None:
                comment_row = r
            j += 1

        if emp_cols and (matched_rows or group_rows or total_row):
            records = []
            for emp in emp_cols:
                idx = emp["col_idx"]
                unranked = False
                empty_count = 0
                for k in criteria_keys:
                    row_data = matched_rows.get(k, [])
                    raw = str(row_data[idx] if idx < len(row_data) else "").strip()
                    low = raw.lower()
                    if low in ("chưa xếp loại", "chua xep loai", "chưa xl", "chua xl"):
                        unranked = True
                    if not raw:
                        empty_count += 1
                    parsed = _parse_score(raw)
                    emp["scores"][k] = 0.0 if parsed is None else parsed

                s = emp["scores"]
                biz = round(s["c1_sales"] + s["c2_care"] + s["c3_info"] + s["c4_hot"], 2)
                mkt = round(s["c5_mkt_daily"] + s["c6_mkt_system"] + s["c7_delivery"], 2)
                disc = round(s["c8_late"] + s["c9_absence"] + s["c10_teamwork"], 2)

                # Fallback to group summary rows if sub-criteria weren't matched
                if biz == 0 and "_group_biz" in group_rows and idx < len(group_rows["_group_biz"]):
                    gb = _parse_score(group_rows["_group_biz"][idx])
                    if gb is not None:
                        biz = round(gb, 2)
                if mkt == 0 and "_group_mkt" in group_rows and idx < len(group_rows["_group_mkt"]):
                    gm = _parse_score(group_rows["_group_mkt"][idx])
                    if gm is not None:
                        mkt = round(gm, 2)
                if disc == 0 and "_group_disc" in group_rows and idx < len(group_rows["_group_disc"]):
                    gd = _parse_score(group_rows["_group_disc"][idx])
                    if gd is not None:
                        disc = round(gd, 2)

                calc_total = round(biz + mkt + disc, 2)
                csv_total = _parse_score(total_row[idx]) if total_row and idx < len(total_row) else None
                csv_grade = str(grade_row[idx] if grade_row and idx < len(grade_row) else "").strip().upper()
                if "CHƯA" in csv_grade or "CHUA" in csv_grade:
                    unranked = True
                comment = str(comment_row[idx] if comment_row and idx < len(comment_row) else "").strip()

                if empty_count == len(criteria_keys) and calc_total == 0 and (csv_total is None or csv_total == 0):
                    unranked = True

                # Never let cached formula 0 override real non-zero criteria sum
                if unranked:
                    final_total = 0.0
                elif csv_total is not None and (csv_total > 0 or calc_total == 0):
                    final_total = round(csv_total, 2)
                else:
                    final_total = calc_total

                records.append({
                    "month": month_str,
                    "employee_name": emp["name"],
                    "department": emp["department"],
                    **s,
                    "unranked": 1 if unranked else 0,
                    "over_3_absences": 0,
                    "business_score": 0.0 if unranked else biz,
                    "mkt_score": 0.0 if unranked else mkt,
                    "discipline_score": 0.0 if unranked else disc,
                    "total_score": final_total,
                    "grade": "D" if unranked else (csv_grade if csv_grade in ("A", "B", "C", "D") else compute_grade(final_total)),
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
    if norm_key in ("chuyen_mon", "chuyen_mon_50", "business_score") or norm_key.startswith("chuyen_mon"):
        return "business_score"
    if norm_key in ("mkt", "mkt_30", "mkt_score"):
        return "mkt_score"
    if norm_key in ("ne_nep", "ne_nep_20", "discipline_score") or norm_key.startswith("ne_nep"):
        return "discipline_score"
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
    fallback_year: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Parse one or more flat row-per-employee KPI tables (Excel/CSV)."""
    if not rows:
        return []

    criteria_keys = [c["key"] for c in KPI_CRITERIA]
    kpi_indicator_fields = set(criteria_keys) | {"total_score", "grade", "business_score", "mkt_score", "discipline_score"}
    cur_year = fallback_year or _year_from_month(default_month)

    header_row_idx = -1
    col_map: Dict[str, int] = {}
    detected_title_month = _extract_month_from_text(sheet_name, fallback_year=cur_year)
    if detected_title_month:
        cur_year = _year_from_month(detected_title_month) or cur_year

    scan_limit = min(len(rows), 20)
    for r_idx in range(scan_limit):
        row = rows[r_idx]
        candidate: Dict[str, int] = {}
        for c_idx, cell in enumerate(row):
            field = _match_flat_column(_norm_header(cell))
            if field and field not in candidate:
                candidate[field] = c_idx
        if "employee_name" in candidate and any(k in candidate for k in kpi_indicator_fields):
            header_row_idx = r_idx
            col_map = candidate
            break
        if not detected_title_month:
            for cell in row[:6]:
                m_found = _extract_month_from_text(cell, fallback_year=cur_year)
                if m_found:
                    detected_title_month = m_found
                    cur_year = _year_from_month(m_found) or cur_year
                    break

    if header_row_idx < 0:
        return []

    active_month = detected_title_month or default_month or ""
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    month_order: List[str] = []

    skip_names = {"tong", "tong_cong", "trung_binh", "ghi_chu", "phan_loai", "xep_loai", "giam_doc", "pho_tong", "ho_va_ten", "ho_ten", "nhan_vien"}

    for r_idx in range(header_row_idx + 1, len(rows)):
        row = rows[r_idx]
        # Detect stacked monthly banner or repeated header inside flat sheet
        is_banner, banner_m = _detect_kpi_block_title(row, fallback_year=cur_year)
        if is_banner:
            if banner_m:
                active_month = banner_m
                cur_year = _year_from_month(banner_m) or cur_year
            continue

        # Check if row is a repeated table header
        rep_cand: Dict[str, int] = {}
        for c_idx, cell in enumerate(row):
            field = _match_flat_column(_norm_header(cell))
            if field and field not in rep_cand:
                rep_cand[field] = c_idx
        if "employee_name" in rep_cand and sum(1 for k in rep_cand if k in kpi_indicator_fields) >= 2:
            col_map = rep_cand
            continue

        name_idx = col_map["employee_name"]
        emp_name = re.sub(r"\s+", " ", str(row[name_idx] if name_idx < len(row) else "")).strip()
        if not emp_name or _norm_header(emp_name) in skip_names:
            continue

        dept = "Phòng Kinh doanh"
        if "department" in col_map and col_map["department"] < len(row):
            d_val = re.sub(r"\s+", " ", str(row[col_map["department"]] or "")).strip()
            if d_val:
                dept = d_val

        row_month = active_month
        if "month" in col_map and col_map["month"] < len(row):
            m_val = _extract_month_from_text(row[col_map["month"]], fallback_year=cur_year)
            if m_val:
                row_month = m_val
                cur_year = _year_from_month(m_val) or cur_year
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
                if raw.lower() in ("chưa xếp loại", "chua xep loai", "chưa xl", "chua xl"):
                    unranked = True
                parsed = _parse_score(raw)
                if parsed is not None:
                    any_crit_present = True
                scores[k] = 0.0 if parsed is None else parsed
            else:
                scores[k] = 0.0

        biz = round(scores["c1_sales"] + scores["c2_care"] + scores["c3_info"] + scores["c4_hot"], 2)
        mkt = round(scores["c5_mkt_daily"] + scores["c6_mkt_system"] + scores["c7_delivery"], 2)
        disc = round(scores["c8_late"] + scores["c9_absence"] + scores["c10_teamwork"], 2)

        if not any_crit_present:
            if "business_score" in col_map and col_map["business_score"] < len(row):
                v = _parse_score(row[col_map["business_score"]])
                if v is not None:
                    biz = round(v, 2)
                    any_crit_present = True
            if "mkt_score" in col_map and col_map["mkt_score"] < len(row):
                v = _parse_score(row[col_map["mkt_score"]])
                if v is not None:
                    mkt = round(v, 2)
                    any_crit_present = True
            if "discipline_score" in col_map and col_map["discipline_score"] < len(row):
                v = _parse_score(row[col_map["discipline_score"]])
                if v is not None:
                    disc = round(v, 2)
                    any_crit_present = True

        explicit_total = None
        if "total_score" in col_map and col_map["total_score"] < len(row):
            raw_tot = str(row[col_map["total_score"]] or "").strip()
            if raw_tot.lower() in ("chưa xếp loại", "chua xep loai", "chưa xl", "chua xl"):
                unranked = True
            explicit_total = _parse_score(raw_tot)

        if not any_crit_present and explicit_total is None:
            unranked = True

        calc_total = round(biz + mkt + disc, 2)
        if unranked:
            final_total = 0.0
        elif explicit_total is not None and (explicit_total > 0 or calc_total == 0):
            final_total = round(explicit_total, 2)
        else:
            final_total = calc_total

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
    fallback_year: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Parse KPI records from a 2D spreadsheet grid (supports both Matrix and Flat Table)."""
    blocks = _parse_matrix_rows(rows, default_month=default_month, sheet_name=sheet_name, fallback_year=fallback_year)
    if blocks:
        return blocks
    return _parse_flat_kpi_rows(rows, default_month=default_month, sheet_name=sheet_name, fallback_year=fallback_year)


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
    """Parse KPI blocks from an uploaded .xlsx, .xlsm, or .csv/.tsv file across ALL sheets."""
    fname = (filename or "").lower()
    is_xlsx = raw_bytes[:2] == b"PK" or fname.endswith((".xlsx", ".xlsm"))
    if is_xlsx:
        try:
            sheets = read_xlsx_sheets(raw_bytes)
        except (zipfile.BadZipFile, ET.ParseError, KeyError) as exc:
            raise ValueError(f"File Excel không hợp lệ hoặc bị hỏng: {exc}") from exc

        # Detect workbook year across all sheet names and top cells first
        wb_year = _year_from_month(default_month)
        for sname, grid in sheets:
            m_s = _extract_month_from_text(sname)
            if m_s:
                wb_year = _year_from_month(m_s)
                break
            for r in grid[:5]:
                for c in r[:6]:
                    m_c = _extract_month_from_text(c)
                    if m_c:
                        wb_year = _year_from_month(m_c)
                        break
                if wb_year:
                    break
            if wb_year:
                break

        merged: Dict[str, List[Dict[str, Any]]] = {}
        month_order: List[str] = []
        for sname, grid in sheets:
            if not grid:
                continue
            for b in parse_kpi_rows(grid, default_month=default_month, sheet_name=sname, fallback_year=wb_year):
                m = b["month"]
                if not wb_year:
                    wb_year = _year_from_month(m)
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
