import base64
import io
import json
import os
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
import zlib
from typing import Any, Dict, List, Optional


def _clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.split("\n")]
    return "\n".join([ln for ln in lines if ln])


def extract_text_from_docx_bytes(raw: bytes) -> str:
    """Extract readable text from a .docx archive using stdlib zipfile + XML."""
    parts: List[str] = []
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        targets = [n for n in zf.namelist() if n in ("word/document.xml",) or n.startswith("word/header") or n.startswith("word/footer")]
        for name in sorted(targets):
            xml_bytes = zf.read(name)
            root = ET.fromstring(xml_bytes)
            for p in root.iter():
                if p.tag.endswith("}p"):
                    texts = [t.text for t in p.iter() if t.tag.endswith("}t") and t.text]
                    if texts:
                        parts.append("".join(texts))
    return _clean_text("\n".join(parts))


def extract_text_from_pdf_bytes(raw: bytes) -> str:
    """Extract text from PDF via pypdf if installed, with stdlib zlib stream fallback."""
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(io.BytesIO(raw))
        pages = [(page.extract_text() or "") for page in reader.pages]
        joined = _clean_text("\n".join(pages))
        if joined:
            return joined
    except Exception:
        pass

    # Lightweight stdlib fallback for uncompressed or FlateDecode text streams
    chunks: List[str] = []
    for m in re.finditer(rb"stream[\r\n]+(.*?)[\r\n]+endstream", raw, flags=re.DOTALL):
        stream_bytes = m.group(1)
        decoded = stream_bytes
        try:
            decoded = zlib.decompress(stream_bytes)
        except Exception:
            pass
        for tm in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)\s*Tj", decoded):
            frag = tm.group(1).replace(rb"\(", b"(").replace(rb"\)", b")").replace(rb"\\", b"\\")
            try:
                chunks.append(frag.decode("utf-8", errors="ignore"))
            except Exception:
                pass
    return _clean_text(" ".join(chunks))


def _normalize_vn_phone(raw_phone: str) -> str:
    digits = re.sub(r"\D+", "", raw_phone or "")
    if digits.startswith("84") and len(digits) in (11, 12):
        digits = "0" + digits[2:]
    if len(digits) == 10 and digits.startswith("0"):
        return digits
    return raw_phone.strip()


def _infer_position_from_text(text: str) -> str:
    low = text.lower()
    patterns = [
        (r"(?:trưởng\s*phòng|quản\s*lý|giám\s*đốc)", "Quản lý / Trưởng bộ phận"),
        (r"(?:nhân\s*viên\s*kinh\s*doanh|tư\s*vấn\s*bán\s*hàng|sales|b2b|b2c)", "Nhân viên Kinh doanh"),
        (r"(?:hotline|tổng\s*đài|cskh|chăm\s*sóc\s*khách\s*hàng)", "NV Hotline / CSKH"),
        (r"(?:kế\s*toán|thu\s*ngân|tài\s*chính)", "Kế toán"),
        (r"(?:marketing|content|digital|tiktok|facebook\s*ads)", "Marketing"),
        (r"(?:hành\s*chính|nhân\s*sự|hcns|tuyển\s*dụng)", "Hành chính - Nhân sự (HCNS)"),
        (r"(?:vận\s*đơn|logistics|kho|điều\s*phối|giao\s*nhận)", "Vận đơn / Logistics"),
        (r"(?:pha\s*chế|phục\s*vụ|barista|bếp|thu\s*ngân\s*quầy)", "Pha chế / Phục vụ"),
    ]
    for pat, label in patterns:
        if re.search(pat, low):
            return label
    return ""


def _clip_clean(text: str, limit: int) -> str:
    txt = re.sub(r"\s+", " ", (text or "")).strip(" :-•|;,.")
    if len(txt) <= limit:
        return txt
    cut = txt[:limit].rsplit(" ", 1)[0].strip(" :-•|;,.")
    return (cut or txt[:limit]).strip() + "…"


def _extract_cv_section_lines(lines: List[str], header_re: re.Pattern, stop_re: re.Pattern, max_lines: int = 12) -> List[str]:
    """Capture non-empty lines belonging to a CV section heading until the next section."""
    collected: List[str] = []
    capturing = False
    for ln in lines:
        if capturing:
            if stop_re.match(ln):
                break
            clean_ln = re.sub(r"^[\-\*•\+►▪]+\s*", "", ln).strip()
            if clean_ln:
                collected.append(clean_ln)
            if len(collected) >= max_lines:
                break
            continue
        m = header_re.match(ln)
        if m:
            capturing = True
            rest = re.sub(r"^[\-\*•\+►▪:\-\s|]+", "", ln[m.end():]).strip()
            if rest:
                collected.append(rest)
    return collected


def _summarize_education(sec_lines: List[str], cleaned: str) -> str:
    """Keep only school + degree/major (1-2 concise items, skip GPA/activity fluff)."""
    noise_re = re.compile(r"^(?:gpa|điểm\s*trung\s*bình|xếp\s*loại|thành\s*tích|học\s*bổng|hoạt\s*động|môn\s*học)", re.IGNORECASE)
    school_re = re.compile(r"(?:đại\s*học|cao\s*đẳng|trung\s*cấp|học\s*viện|thạc\s*sĩ|cử\s*nhân|kỹ\s*sư|chuyên\s*ngành|tốt\s*nghiệp|bằng|ptth|thpt)", re.IGNORECASE)
    kept: List[str] = []
    for ln in sec_lines:
        if noise_re.match(ln) or len(ln) < 4:
            continue
        if school_re.search(ln) or len(kept) == 0:
            short_ln = _clip_clean(ln, 75)
            if short_ln and short_ln not in kept:
                kept.append(short_ln)
        if len(kept) >= 2:
            break
    if not kept:
        for h in re.findall(r"(?:đại\s*học|cao\s*đẳng|trung\s*cấp|học\s*viện|cử\s*nhân|kỹ\s*sư)[^\n]{0,75}", cleaned, flags=re.IGNORECASE):
            hc = _clip_clean(h, 75)
            if hc and hc not in kept:
                kept.append(hc)
            if len(kept) >= 2:
                break
    return _clip_clean(" | ".join(kept), 120)


def _summarize_experience(sec_lines: List[str], cleaned: str, position: str, address: str) -> str:
    """Keep only company/role/duration headlines, stripping verbose bullet-point job duties."""
    duty_verb_re = re.compile(
        r"^(?:thực\s*hiện|phụ\s*trách|hỗ\s*trợ|tìm\s*kiếm|tư\s*vấn|gọi\s*điện|chăm\s*sóc|lập\s*báo\s*cáo|theo\s*dõi|kiểm\s*tra|tham\s*gia|đảm\s*bảo|phối\s*hợp|xây\s*dựng|quản\s*lý\s+danh|tiếp\s*nhận|xử\s*lý|soạn\s*thảo|đạt\s*kpi|giao\s*tiếp|làm\s*việc)",
        re.IGNORECASE,
    )
    anchor_re = re.compile(
        r"(?:công\s*ty|ctcp|tnhh|tập\s*đoàn|showroom|chi\s*nhánh|\b\d{4}\b|\d+\s*(?:năm|tháng)|trưởng\s*phòng|nhân\s*viên|chuyên\s*viên|kế\s*toán|quản\s*lý|sales|hcns)",
        re.IGNORECASE,
    )
    kept: List[str] = []
    for ln in sec_lines:
        if ln == position or ln == address or len(ln) < 5:
            continue
        has_anchor = bool(anchor_re.search(ln))
        if duty_verb_re.match(ln) and not re.search(r"(?:công\s*ty|ctcp|tnhh|\b\d{4}\b)", ln, flags=re.IGNORECASE):
            continue
        if has_anchor or (len(kept) == 0 and len(ln) <= 65):
            short_ln = _clip_clean(ln, 75)
            if short_ln and short_ln not in kept:
                kept.append(short_ln)
        if len(kept) >= 2:
            break
    if not kept:
        for ex in re.findall(
            r"(?:\b\d+\s*năm\s+kinh\s*nghiệm[^\n]{0,60}|(?:công\s*ty|ctcp|tnhh)[^\n]{0,65}|\b\d{4}\s*[-–→]\s*(?:\d{4}|nay|hiện\s*tại)[^\n]{0,60})",
            cleaned,
            flags=re.IGNORECASE,
        ):
            ec = _clip_clean(ex, 75)
            if ec and ec not in kept and ec != position and ec != address:
                kept.append(ec)
            if len(kept) >= 2:
                break
    return _clip_clean("; ".join(kept), 150)


def parse_cv_text_heuristics(text: str) -> Dict[str, Any]:
    """Extract structured candidate fields from raw CV or OCR text."""
    cleaned = _clean_text(text or "")
    lines = [ln.strip() for ln in cleaned.split("\n") if ln.strip()]
    joined_low = cleaned.lower()

    # 1. Phone
    phone = ""
    pm = re.search(r"(?:\+?84|0)[\s.\-]*(?:3|5|7|8|9)(?:[\s.\-]*\d){8}\b", cleaned)
    if pm:
        phone = _normalize_vn_phone(pm.group(0))

    # 2. Email
    email = ""
    em = re.search(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", cleaned)
    if em:
        email = em.group(0).strip()

    # 3. DOB / Birth year
    dob = ""
    dob_labeled = re.search(
        r"(?:ngày\s*sinh|năm\s*sinh|sinh\s*ngày|dob|date\s*of\s*birth)\s*[:\-]?\s*(\d{1,2}[\/\.\-]\d{1,2}[\/\.\-]\d{4}|\b(?:19[6-9]\d|200[0-8])\b)",
        joined_low,
    )
    if dob_labeled:
        dob = dob_labeled.group(1)
    else:
        dm = re.search(r"\b(\d{1,2}[\/\-]\d{1,2}[\/\-](?:19[6-9]\d|200[0-8]))\b", cleaned)
        if dm:
            dob = dm.group(1)

    # 4. Name
    name = ""
    name_labeled = re.search(
        r"(?:họ\s*(?:và\s*)?tên|tên\s*ứng\s*viên|ứng\s*viên|full\s*name)\s*[:\-]\s*([^\n,|]{2,60})",
        cleaned,
        flags=re.IGNORECASE,
    )
    if name_labeled:
        name = re.sub(r"\s+", " ", name_labeled.group(1)).strip(" :-.")
    if not name:
        noise_re = re.compile(
            r"^(?:curriculum\s*vitae|resume|cv|sơ\s*yếu\s*lý\s*lịch|đơn\s*xin\s*việc|thông\s*tin\s*cá\s*nhân|hồ\s*sơ|mục\s*tiêu|kinh\s*nghiệm|học\s*vấn|kỹ\s*năng)$",
            re.IGNORECASE,
        )
        for ln in lines[:8]:
            cand_ln = re.sub(r"[^A-Za-zÀ-ỹ\s]", " ", ln).strip()
            words = [w for w in cand_ln.split() if len(w) >= 1]
            if 2 <= len(words) <= 5 and not noise_re.match(ln) and "@" not in ln and not re.search(r"\d{4,}", ln):
                if len(ln) <= 45:
                    name = ln.strip()
                    break

    # 5. Address
    address = ""
    addr_labeled = re.search(
        r"(?:địa\s*chỉ(?:\s*hiện\s*tại)?|chỗ\s*ở(?:\s*hiện\s*tại)?|nơi\s*ở|quê\s*quán|hộ\s*khẩu|address)\s*[:\-]\s*([^\n]{4,100})",
        cleaned,
        flags=re.IGNORECASE,
    )
    if addr_labeled:
        address = addr_labeled.group(1).strip(" :-.")
    else:
        addr_loc_re = re.compile(
            r"(?:quận|huyện|phường|xã|thị\s*trấn|thôn|xóm|tỉnh|tp\.?\s*hcm|hà\s*nội|đà\s*nẵng|mê\s*linh|thanh\s*trì|chương\s*mỹ|đông\s*anh|sóc\s*sơn|nam\s*định|bình\s*dương|hải\s*phòng|hải\s*dương|hưng\s*yên|bắc\s*ninh|bắc\s*giang|vĩnh\s*phúc|phú\s*thọ|thanh\s*hóa|thái\s*nguyên|ninh\s*bình|hà\s*nam)",
            re.IGNORECASE,
        )
        for ln in lines[:22]:
            if addr_loc_re.search(ln) and "@" not in ln and len(ln) <= 95:
                address = re.sub(r"^[^A-Za-zÀ-ỹ0-9]+", "", ln).strip()
                break

    # 6. Position
    position = ""
    pos_labeled = re.search(
        r"(?:vị\s*trí(?:\s*ứng\s*tuyển)?|chức\s*danh|nguyện\s*vọng|position|apply\s*for)\s*[:\-]\s*([^\n,|]{2,70})",
        cleaned,
        flags=re.IGNORECASE,
    )
    if pos_labeled:
        position = pos_labeled.group(1).strip(" :-.")
    if not position:
        position = _infer_position_from_text(cleaned)

    # 7. Channel
    channel = "Tải từ CV / Ảnh"
    for ch in ("TopCV", "VietnamWorks", "LinkedIn", "Facebook", "Zalo", "CareerBuilder", "Vieclam24h"):
        if ch.lower() in joined_low:
            channel = ch
            break

    # 8. Education (Học vấn — tóm gọn trường/ngành)
    all_section_re = re.compile(
        r"^(?:học\s*vấn|trình\s*độ(?:\s*học\s*vấn)?|bằng\s*cấp|education|academic|kinh\s*nghiệm(?:\s*làm\s*việc)?|quá\s*trình\s*công\s*tác|work\s*experience|experience|kỹ\s*năng|skills|mục\s*tiêu|objective|chứng\s*chỉ|certificates?|sở\s*thích|người\s*tham\s*chiếu|hoạt\s*động|thông\s*tin\s*(?:cá\s*nhân|liên\s*hệ))\b",
        re.IGNORECASE,
    )
    edu_head_re = re.compile(r"^(?:học\s*vấn|trình\s*độ(?:\s*học\s*vấn)?|bằng\s*cấp|education|academic)\b", re.IGNORECASE)
    edu_lines = _extract_cv_section_lines(lines, edu_head_re, all_section_re, max_lines=8)
    education = _summarize_education(edu_lines, cleaned)

    # 9. Work Experience (Kinh nghiệm — tóm gọn 1-2 mốc công ty/vị trí/thời gian, bỏ mô tả chi tiết)
    exp_head_re = re.compile(r"^(?:kinh\s*nghiệm(?:\s*làm\s*việc)?|quá\s*trình\s*công\s*tác|lịch\s*sử\s*làm\s*việc|work\s*experience|experience)\b", re.IGNORECASE)
    exp_lines = _extract_cv_section_lines(lines, exp_head_re, all_section_re, max_lines=14)
    experience = _summarize_experience(exp_lines, cleaned, position, address)

    # 10. Note: keep empty unless a concise special credential (driver license / cert) exists
    note = ""
    cert_m = re.search(r"(?:bằng\s*lái(?:\s*xe)?\s*(?:hạng\s*)?[b-f]\d?|ielts\s*\d(?:\.\d)?|toeic\s*\d{3})", cleaned, flags=re.IGNORECASE)
    if cert_m:
        note = cert_m.group(0).strip()

    return {
        "name": _clip_clean(name, 55),
        "dob": dob.strip(),
        "address": _clip_clean(address, 70),
        "phone": phone,
        "email": email,
        "position": _clip_clean(position, 55),
        "channel": channel,
        "education": education,
        "experience": experience,
        "note": note,
    }


def extract_cv_with_gemini(raw: bytes, mime_type: str, api_key: str) -> Optional[Dict[str, Any]]:
    """Optional Gemini Vision extraction when GEMINI_API_KEY env var is configured."""
    if not api_key:
        return None
    prompt = (
        "Trích xuất thông tin CỐT LÕI từ ảnh/CV này và trả về đúng 1 JSON object hợp lệ "
        "với các khóa: name, dob, address, phone, email, position, channel, education, experience, note. "
        "YÊU CẦU TÓM TẮT CỰC NGẮN GỌN ĐÚNG CÁI CẦN, TUYỆT ĐỐI KHÔNG chép nguyên văn đoạn dài hay liệt kê gạch đầu dòng mô tả công việc: "
        "- address: chỉ Quận/Huyện, Tỉnh/TP (tối đa 50 ký tự). "
        "- education: chỉ ghi Tên trường + Bằng cấp/Ngành (VD: 'ĐH Kinh tế Quốc dân - QTKD', tối đa 90 ký tự). "
        "- experience: chỉ tóm tắt tối đa 2 mốc Công ty/Vị trí + Thời gian (VD: '2 năm NV Kinh doanh - Công ty A; 1 năm CSKH', tối đa 140 ký tự). "
        "- note: để chuỗi rỗng '' (chỉ ghi nếu có điểm đặc biệt ngắn như 'Bằng lái B2'). "
        "- phone: chuẩn 10 số Việt Nam. Khóa nào không có thì để ''."
    )
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": mime_type or "image/jpeg",
                            "data": base64.b64encode(raw).decode("ascii"),
                        }
                    },
                ]
            }
        ],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        text_out = body["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text_out)
        if isinstance(parsed, dict):
            return {
                "name": _clip_clean(str(parsed.get("name") or ""), 55),
                "dob": str(parsed.get("dob") or "").strip(),
                "address": _clip_clean(str(parsed.get("address") or ""), 70),
                "phone": _normalize_vn_phone(str(parsed.get("phone") or "")),
                "email": str(parsed.get("email") or "").strip(),
                "position": _clip_clean(str(parsed.get("position") or ""), 55),
                "channel": str(parsed.get("channel") or "Tải từ CV / Ảnh").strip(),
                "education": _clip_clean(str(parsed.get("education") or ""), 120),
                "experience": _clip_clean(str(parsed.get("experience") or ""), 150),
                "note": _clip_clean(str(parsed.get("note") or ""), 100),
            }
    except (urllib.error.URLError, KeyError, IndexError, ValueError):
        return None
    return None
