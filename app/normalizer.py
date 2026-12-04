import re
import unicodedata
from datetime import date, timedelta
from typing import Any, Dict, Optional

_EXCEL_EPOCH = date(1899, 12, 30)

_SMALL_VI_WORDS = {"của", "và", "về", "tại", "trong", "cho", "theo", "với"}

_POSITION_EXACT_MAP = {
    "ngan vien kinh doanh": "Nhân viên Kinh doanh",
    "nhan vien kinh doanh": "Nhân viên Kinh doanh",
    "phong kinh doanh": "Nhân viên Kinh doanh",
    "kinh doanh": "Nhân viên Kinh doanh",
    "pkd": "Nhân viên Kinh doanh",
    "kd": "Nhân viên Kinh doanh",
    "phong kinh doanh foton": "Nhân viên Kinh doanh Foton",
    "kinh doanh foton": "Nhân viên Kinh doanh Foton",
    "nhan vien kinh doanh foton": "Nhân viên Kinh doanh Foton",
    "hanh chinh ke toan": "Hành chính - Kế toán",
    "hanh chinh ban hang": "Hành chính bán hàng",
    "hcns": "Hành chính - Nhân sự",
    "hanh chinh nhan su": "Hành chính - Nhân sự",
    "ke toan": "Kế toán",
    "ke toan tong hop": "Kế toán tổng hợp",
    "quan ly": "Quản lý",
    "quan ly chi nhanh": "Quản lý chi nhánh",
    "truong phong": "Trưởng phòng",
    "pho phong": "Phó phòng",
    "giam doc": "Giám đốc",
    "pho giam doc": "Phó Giám đốc",
    "hotline": "NV Hotline / CSKH",
    "nv hotline": "NV Hotline / CSKH",
    "cham soc khach hang": "Chăm sóc khách hàng",
    "cskh": "Chăm sóc khách hàng",
    "marketing": "Marketing",
    "phong marketing": "Marketing",
    "dich vu": "Dịch vụ",
    "phong dich vu": "Phòng Dịch vụ",
    "xuong dich vu": "Xưởng dịch vụ",
    "dich vu tram sua chua": "Xưởng dịch vụ",
}

_DEPT_EXACT_MAP = {
    "me linh": "CN Mê Linh",
    "cn me linh": "CN Mê Linh",
    "chi nhanh me linh": "CN Mê Linh",
    "tru so me linh": "CN Mê Linh",
    "thanh tri": "CN Thanh Trì",
    "cn thanh tri": "CN Thanh Trì",
    "chi nhanh thanh tri": "CN Thanh Trì",
    "chuong my": "CN Chương Mỹ",
    "cn chuong my": "CN Chương Mỹ",
    "chi nhanh chuong my": "CN Chương Mỹ",
    "nam dinh": "CN Nam Định",
    "cn nam dinh": "CN Nam Định",
    "chi nhanh nam dinh": "CN Nam Định",
    "tru so": "Trụ sở chính",
    "tru so chinh": "Trụ sở chính",
    "hotline": "BP Hotline",
    "bp hotline": "BP Hotline",
    "hcns": "Phòng HCNS",
    "phong hcns": "Phòng HCNS",
    "ban giam doc": "Ban Giám đốc",
    "ke toan": "Phòng Kế toán",
    "phong ke toan": "Phòng Kế toán",
    "marketing": "Phòng Marketing",
    "phong marketing": "Phòng Marketing",
}

_CCCD_PLACE_MAP = {
    "bo cong an": "Bộ Công an",
    "cuc canh sat": "Cục Cảnh sát QLHC về TTXH",
    "cuc truong cuc canh sat": "Cục Cảnh sát QLHC về TTXH",
    "cuc cs": "Cục Cảnh sát QLHC về TTXH",
    "cuc csql": "Cục Cảnh sát QLHC về TTXH",
    "cuc cs dkql": "Cục Cảnh sát ĐKQL cư trú và DLQG về dân cư",
    "cuc cs qlhc": "Cục Cảnh sát QLHC về TTXH",
    "c06": "Cục Cảnh sát QLHC về TTXH (C06)",
    "ctccsqlhcvttxh": "Cục Cảnh sát QLHC về TTXH",
    "cuc cs qlhc ve ttxh": "Cục Cảnh sát QLHC về TTXH",
    "cuc truong cuc cs qlhc ve ttxh": "Cục Cảnh sát QLHC về TTXH",
    "cuc canh sat qlhc ve ttxh": "Cục Cảnh sát QLHC về TTXH",
    "cuc canh sat quan ly hanh chinh ve trat tu xa hoi": "Cục Cảnh sát QLHC về TTXH",
    "cuc truong cuc canh sat quan ly hanh chinh ve trat tu xa hoi": "Cục Cảnh sát QLHC về TTXH",
    "cuc truong cuc canh sat quan ly hanh chinh ve trat tu an toan xa hoi": "Cục Cảnh sát QLHC về TTXH",
    "cuc quan ly hanh chinh ve trat tu xa hoi": "Cục Cảnh sát QLHC về TTXH",
    "cuc canh sat quan ly trat tu va xa hoi c06": "Cục Cảnh sát QLHC về TTXH (C06)",
    "cuc quan ly hanh chinh ha noi": "Công an TP Hà Nội",
    "ca ha noi": "Công an TP Hà Nội",
    "ha noi": "Công an TP Hà Nội",
}


def strip_accents_key(text: str) -> str:
    s = unicodedata.normalize("NFD", (text or "").replace("đ", "d").replace("Đ", "D"))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"[^a-zA-Z0-9]+", " ", s.lower()).strip()
    return s


def clean_spaces(text: Any) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def smart_title_vi(text: str) -> str:
    s = clean_spaces(text)
    if not s:
        return ""
    tokens = s.split(" ")
    out = []
    for idx, tok in enumerate(tokens):
        low = tok.lower()
        if idx > 0 and low in _SMALL_VI_WORDS:
            out.append(low)
        elif low in ("tp", "tp.", "hà", "qlhc", "ttxh", "cs", "cn", "bp", "hcns", "cskh"):
            if low in ("tp", "tp."):
                out.append("TP")
            elif low in ("qlhc", "ttxh", "cs", "cn", "bp", "hcns", "cskh"):
                out.append(low.upper())
            else:
                out.append("Hà")
        elif re.match(r"^[0-9]+[a-zA-Z]?$", tok):
            out.append(tok.upper() if len(tok) <= 4 else tok)
        elif re.match(r"^tdp$", low) or re.match(r"^sn$", low) or re.match(r"^hh[0-9a-z]+$", low):
            out.append(tok.upper())
        else:
            out.append(low[0].upper() + low[1:] if len(low) > 1 else low.upper())
    return " ".join(out)


def normalize_employee_name(raw: Any) -> str:
    s = clean_spaces(raw)
    if not s:
        return ""
    words = s.split(" ")
    fixed = []
    for w in words:
        low = w.lower()
        fixed.append(low[0].upper() + low[1:] if len(low) > 1 else low.upper())
    return " ".join(fixed)


def normalize_department(raw: Any) -> str:
    s = clean_spaces(raw)
    if not s:
        return "Phòng HCNS"
    key = strip_accents_key(s)
    if key in _DEPT_EXACT_MAP:
        return _DEPT_EXACT_MAP[key]
    for frag, mapped in (
        ("me linh", "CN Mê Linh"),
        ("thanh tri", "CN Thanh Trì"),
        ("chuong my", "CN Chương Mỹ"),
        ("nam dinh", "CN Nam Định"),
        ("hotline", "BP Hotline"),
    ):
        if frag in key:
            return mapped
    return smart_title_vi(s)


def normalize_position(raw: Any) -> str:
    s = clean_spaces(raw)
    if not s:
        return "Nhân viên"
    key = strip_accents_key(s)
    if key in _POSITION_EXACT_MAP:
        return _POSITION_EXACT_MAP[key]
    return smart_title_vi(s)


def normalize_phone(raw: Any) -> str:
    s = clean_spaces(raw)
    if not s:
        return ""
    digits = re.sub(r"\D+", "", s)
    if len(digits) == 9 and digits[0] in "35789":
        return "0" + digits
    if 9 <= len(digits) <= 11:
        return digits
    return s


def normalize_email(raw: Any) -> str:
    s = clean_spaces(raw).lower()
    if not s:
        return ""
    # Strip spaces inside email and remove accidental Vietnamese accents
    s = s.replace(" ", "")
    s = "".join(
        ch for ch in unicodedata.normalize("NFD", s.replace("đ", "d"))
        if unicodedata.category(ch) != "Mn"
    )
    s = s.replace(",com", ".com").replace(",vn", ".vn")
    s = re.sub(r"@(gmai|gmial|gmal|igmail|gmil|gmaill)\.com$", "@gmail.com", s)
    s = re.sub(r"@gmail\.(con|co|cm|om)$", "@gmail.com", s)
    if re.search(r"@gmail$", s):
        s = s + ".com"
    return s


def normalize_contact_other(raw: Any) -> str:
    s = clean_spaces(raw)
    if not s:
        return ""
    # Normalize spaced Vietnamese phone numbers inside text (e.g. "0913 833 668" -> "0913833668")
    s = re.sub(r"(?<!\d)(0\d{2,3})[\s.](\d{3})[\s.](\d{3,4})(?!\d)", r"\1\2\3", s)
    s = re.sub(r"(?<!\d)(\d{9})(?!\d)", lambda m: ("0" + m.group(1)) if m.group(1)[0] in "35789" else m.group(1), s)
    # Preserve structured multi-channel contacts or URLs (e.g., "Zalo 0909111222 • FB fb.com/bao")
    if "•" in s or re.search(r"(?i)(https?://|fb\.com/|facebook\.com/|zalo\.me/)", s):
        return clean_spaces(s)
    # Remove noisy filler tokens like ".sdt", "sđt:", "sdt:", "điện thoại"
    s = re.sub(r"(?i)(?:[\s.,:/-]*(?:sđt|sdt|điện thoại|dien thoai|tel|phone|dt)[\s.:/-]*)+", " ", s)
    # Replace "+" or ":" separators before a phone number with " - "
    s = re.sub(r"\s*\+\s*", " - ", s)
    s = re.sub(r"\(\s*(0\d{8,10})\s*\)", r" - \1", s)
    s = re.sub(r"\s*[:\-]\s*(0\d{8,10})\b", r" - \1", s)
    s = re.sub(r"\s+(0\d{8,10})\b", r" - \1", s)
    s = clean_spaces(s)
    parts = [p.strip(" .,-:") for p in re.split(r"\s+-\s+", s) if p.strip(" .,-:")]
    if not parts:
        return s
    cleaned_parts = []
    for p in parts:
        if re.fullmatch(r"0\d{8,10}", p):
            cleaned_parts.append(p)
        else:
            p = re.sub(r"\s*:\s*", ": ", p)
            sub_chunks = [c.strip() for c in p.split(":", 1)]
            if len(sub_chunks) == 2:
                cleaned_parts.append(f"{smart_title_vi(sub_chunks[0])}: {normalize_employee_name(sub_chunks[1])}")
            else:
                cleaned_parts.append(normalize_employee_name(p))
    return " - ".join(cleaned_parts)


def normalize_date_value(raw: Any) -> str:
    s = clean_spaces(raw).lstrip("'").strip()
    if not s:
        return ""
    # Excel serial date (e.g., "33240.0" or "46125")
    if re.fullmatch(r"\d{4,5}(?:\.0+)?", s):
        num = int(float(s))
        if 1900 <= num <= 2100:
            return str(num)
        if 15000 <= num <= 70000:
            return (_EXCEL_EPOCH + timedelta(days=num)).isoformat()
    # YYYY-MM-DD already
    m_iso = re.fullmatch(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", s)
    if m_iso:
        y, mo, d = int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3))
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    # DD/MM/YYYY or D-M-YYYY or DD.MM.YYYY
    m_dmy = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", s)
    if m_dmy:
        d, mo, y = int(m_dmy.group(1)), int(m_dmy.group(2)), int(m_dmy.group(3))
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    # Month / Year like "05/2022", "1/2021", "T7 2024", "tháng 10/2024"
    m_my = re.fullmatch(r"(?i)(?:t|tháng|thang)?\s*(\d{1,2})[-/.\s]+(\d{4})", s)
    if m_my:
        mo, y = int(m_my.group(1)), int(m_my.group(2))
        if 1 <= mo <= 12:
            return f"{y:04d}-{mo:02d}"
    # "Năm 2018" -> "2018"
    m_yr = re.fullmatch(r"(?i)(?:năm|nam)\s*(\d{4})", s)
    if m_yr:
        return m_yr.group(1)
    return s


def normalize_address_text(raw: Any) -> str:
    s = clean_spaces(raw)
    if not s:
        return ""
    # Fix comma and hyphen spacing
    s = re.sub(r"\s*,\s*", ", ", s)
    s = re.sub(r"\s*-\s*", ", ", s)
    s = clean_spaces(s).strip(" ,")
    # Common Vietnamese administrative typos
    replacements = [
        (r"(?i)\bthông\b(?=\s+[A-ZÀ-Ỵa-zà-ỵ])", "Thôn"),
        (r"(?i)\bsô\s+(\d+)", r"Số \1"),
        (r"(?i)\bxã\s+nôi\s+bài\b", "Xã Nội Bài"),
        (r"(?i)\bnôi\s+bài\b", "Nội Bài"),
        (r"(?i)\bđông\s+anh\b", "Đông Anh"),
        (r"(?i)\bthạch\s+lỗi\b", "Thạch Lỗi"),
        (r"(?i)\bhà\s+nội\b", "Hà Nội"),
        (r"(?i)\bninh\s+bình\b", "Ninh Bình"),
        (r"(?i)\bnam\s+định\b", "Nam Định"),
        (r"(?i)\bthanh\s+hóa\b", "Thanh Hóa"),
        (r"(?i)\bhồ\s+chí\s+minh\b", "Hồ Chí Minh"),
        (r"(?i)\btp\.?\s+", "TP "),
        (r"(?i)\b(xã|phường|thị trấn|huyện|quận|tỉnh|thôn|xóm)\b", lambda m: m.group(1).capitalize()),
    ]
    for pat, rep in replacements:
        s = re.sub(pat, rep, s)
    parts = [smart_title_vi(p) for p in s.split(",") if p.strip()]
    return ", ".join(parts)


def normalize_cccd_place(raw: Any) -> str:
    s = clean_spaces(raw)
    if not s:
        return ""
    key = strip_accents_key(s)
    if key in _CCCD_PLACE_MAP:
        return _CCCD_PLACE_MAP[key]
    return smart_title_vi(s)


def normalize_employee_fields(data: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(data)
    if "full_name" in out:
        out["full_name"] = normalize_employee_name(out.get("full_name"))
    if "department" in out:
        out["department"] = normalize_department(out.get("department"))
    if "position" in out:
        out["position"] = normalize_position(out.get("position"))
    if "manager_name" in out and out.get("manager_name"):
        out["manager_name"] = normalize_employee_name(out.get("manager_name"))
    if "phone" in out:
        out["phone"] = normalize_phone(out.get("phone"))
    if "email" in out:
        out["email"] = normalize_email(out.get("email"))
    if "contact_other" in out:
        out["contact_other"] = normalize_contact_other(out.get("contact_other"))
    if "dob" in out:
        out["dob"] = normalize_date_value(out.get("dob"))
    if "cccd_date" in out:
        out["cccd_date"] = normalize_date_value(out.get("cccd_date"))
    if "cccd_place" in out and out.get("cccd_place"):
        out["cccd_place"] = normalize_cccd_place(out.get("cccd_place"))
    if "join_date" in out:
        out["join_date"] = normalize_date_value(out.get("join_date"))
    if "address" in out:
        out["address"] = normalize_address_text(out.get("address"))
    if "notes" in out and out.get("notes"):
        note = clean_spaces(out.get("notes"))
        if note.startswith("Nơi sinh:"):
            note = "Nơi sinh: " + normalize_address_text(note[len("Nơi sinh:"):])
        out["notes"] = note
    if "gender" in out and out.get("gender"):
        g_low = strip_accents_key(str(out.get("gender")))
        out["gender"] = "Nữ" if g_low == "nu" else "Nam"
    return out
