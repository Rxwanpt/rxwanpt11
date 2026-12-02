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
        r"(?:địa\s*chỉ|chỗ\s*ở(?:\s*hiện\s*tại)?|nơi\s*ở|quê\s*quán|hộ\s*khẩu|address)\s*[:\-]\s*([^\n]{4,100})",
        cleaned,
        flags=re.IGNORECASE,
    )
    if addr_labeled:
        address = addr_labeled.group(1).strip(" :-.")
    else:
        for ln in lines[:18]:
            if re.search(r"(?:quận|huyện|phường|xã|thị\s*trấn|tp\.?\s*hcm|hà\s*nội|đà\s*nẵng|mê\s*linh|thanh\s*trì|chương\s*mỹ|nam\s*định|bình\s*dương)", ln, flags=re.IGNORECASE):
                if len(ln) <= 95:
                    address = ln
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

    # 8. Concise Note summary
    note_bits: List[str] = []
    if email:
        note_bits.append(f"Email: {email}")
    exp_matches = re.findall(r"(?:kinh\s*nghiệm|từng\s*làm|công\s*ty|đại\s*học|cao\s*đẳng|bằng\s*cấp)[^\n]{0,90}", cleaned, flags=re.IGNORECASE)
    for ex in exp_matches[:2]:
        ex_clean = re.sub(r"\s+", " ", ex).strip(" :-.")
        if ex_clean and ex_clean not in note_bits:
            note_bits.append(ex_clean)
    if not note_bits and lines:
        preview = " | ".join([ln for ln in lines[:4] if ln != name])[:240]
        if preview:
            note_bits.append(preview)

    return {
        "name": name,
        "dob": dob,
        "address": address,
        "phone": phone,
        "email": email,
        "position": position,
        "channel": channel,
        "note": " • ".join(note_bits)[:360],
    }


def extract_cv_with_gemini(raw: bytes, mime_type: str, api_key: str) -> Optional[Dict[str, Any]]:
    """Optional Gemini Vision extraction when GEMINI_API_KEY env var is configured."""
    if not api_key:
        return None
    prompt = (
        "Trích xuất thông tin ứng viên từ ảnh/CV này và trả về đúng 1 JSON object hợp lệ "
        "với các khóa: name, dob, address, phone, email, position, channel, note. "
        "Số điện thoại chuẩn 10 số Việt Nam nếu có; note tóm tắt ngắn kinh nghiệm/học vấn (tối đa 250 ký tự). "
        "Khóa nào không có thì để chuỗi rỗng."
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
                "name": str(parsed.get("name") or "").strip(),
                "dob": str(parsed.get("dob") or "").strip(),
                "address": str(parsed.get("address") or "").strip(),
                "phone": _normalize_vn_phone(str(parsed.get("phone") or "")),
                "email": str(parsed.get("email") or "").strip(),
                "position": str(parsed.get("position") or "").strip(),
                "channel": str(parsed.get("channel") or "Tải từ CV / Ảnh").strip(),
                "note": str(parsed.get("note") or "").strip()[:360],
            }
    except (urllib.error.URLError, KeyError, IndexError, ValueError):
        return None
    return None
