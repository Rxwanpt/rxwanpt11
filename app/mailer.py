import html
import json
import os
import re
import smtplib
import urllib.error
import urllib.request
from email.message import EmailMessage
from typing import Any, Dict, Optional, Tuple


def _read_db_email_settings(conn: Any) -> Dict[str, Any]:
    row = conn.execute("SELECT value FROM sync_meta WHERE key='email_settings_json'").fetchone()
    if row and row["value"]:
        try:
            parsed = json.loads(row["value"])
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass
    return {}


def get_email_settings(conn: Any, include_secrets: bool = False) -> Dict[str, Any]:
    db_cfg = _read_db_email_settings(conn)

    smtp_host = (db_cfg.get("smtp_host") or os.environ.get("SMTP_HOST") or "smtp.gmail.com").strip()
    try:
        smtp_port = int(db_cfg.get("smtp_port") or os.environ.get("SMTP_PORT") or 465)
    except (TypeError, ValueError):
        smtp_port = 465
    smtp_user = (db_cfg.get("smtp_user") or os.environ.get("SMTP_USER") or "").strip()
    smtp_password = str(db_cfg.get("smtp_password") or os.environ.get("SMTP_PASSWORD") or "").strip()
    if smtp_host.lower().endswith("gmail.com"):
        smtp_password = re.sub(r"\s+", "", smtp_password)
    smtp_from = (db_cfg.get("smtp_from") or os.environ.get("SMTP_FROM") or smtp_user).strip()
    resend_api_key = (db_cfg.get("resend_api_key") or os.environ.get("RESEND_API_KEY") or "").strip()
    brevo_api_key = (db_cfg.get("brevo_api_key") or os.environ.get("BREVO_API_KEY") or "").strip()
    gmail_webhook_url = (db_cfg.get("gmail_webhook_url") or os.environ.get("GMAIL_WEBHOOK_URL") or "").strip()
    gmail_webhook_secret = str(db_cfg.get("gmail_webhook_secret") or os.environ.get("GMAIL_WEBHOOK_SECRET") or "").strip()
    public_base_url = (db_cfg.get("public_base_url") or os.environ.get("PUBLIC_BASE_URL") or "").strip().rstrip("/")

    # HTTPS providers take precedence over SMTP so Render Free (which blocks SMTP 25/465/587) works cleanly.
    db_provider = str(db_cfg.get("provider") or "").strip()
    if gmail_webhook_url and db_provider in ("", "smtp", "gmail_webhook"):
        provider = "gmail_webhook"
    elif brevo_api_key and db_provider in ("", "smtp", "brevo"):
        provider = "brevo"
    elif resend_api_key and (db_provider == "resend" or not smtp_password):
        provider = "resend"
    else:
        provider = db_provider or "smtp"

    has_https_sender = bool(gmail_webhook_url or brevo_api_key or resend_api_key)
    has_smtp_sender = bool(smtp_user and smtp_password)
    if os.environ.get("EMAIL_ENABLED", "").strip():
        enabled = os.environ.get("EMAIL_ENABLED", "").strip().lower() in ("1", "true", "yes", "on")
    elif "enabled" in db_cfg:
        enabled = bool(db_cfg["enabled"]) or has_https_sender or has_smtp_sender
    else:
        enabled = has_https_sender or has_smtp_sender

    out: Dict[str, Any] = {
        "enabled": enabled,
        "provider": provider,
        "smtp_host": smtp_host,
        "smtp_port": smtp_port,
        "smtp_user": smtp_user,
        "smtp_from": smtp_from,
        "public_base_url": public_base_url,
        "has_smtp_password": bool(smtp_password),
        "has_resend_key": bool(resend_api_key),
        "has_brevo_key": bool(brevo_api_key),
        "has_gmail_webhook": bool(gmail_webhook_url),
    }
    if include_secrets:
        out["smtp_password"] = smtp_password
        out["resend_api_key"] = resend_api_key
        out["brevo_api_key"] = brevo_api_key
        out["gmail_webhook_url"] = gmail_webhook_url
        out["gmail_webhook_secret"] = gmail_webhook_secret
    return out


def save_email_settings(conn: Any, payload: Dict[str, Any]) -> Dict[str, Any]:
    existing = _read_db_email_settings(conn)
    merged: Dict[str, Any] = {
        "enabled": bool(payload.get("enabled", existing.get("enabled", True))),
        "provider": str(payload.get("provider") or existing.get("provider") or "smtp").strip(),
        "smtp_host": str(payload.get("smtp_host") or existing.get("smtp_host") or "smtp.gmail.com").strip(),
        "smtp_port": int(payload.get("smtp_port") or existing.get("smtp_port") or 465),
        "smtp_user": str(payload.get("smtp_user") if payload.get("smtp_user") is not None else existing.get("smtp_user", "")).strip(),
        "smtp_from": str(payload.get("smtp_from") if payload.get("smtp_from") is not None else existing.get("smtp_from", "")).strip(),
        "public_base_url": str(payload.get("public_base_url") if payload.get("public_base_url") is not None else existing.get("public_base_url", "")).strip().rstrip("/"),
        "smtp_password": existing.get("smtp_password", ""),
        "resend_api_key": existing.get("resend_api_key", ""),
    }
    if payload.get("clear_smtp_password"):
        merged["smtp_password"] = ""
    elif payload.get("smtp_password"):
        merged["smtp_password"] = str(payload["smtp_password"]).strip()

    if payload.get("clear_resend_key"):
        merged["resend_api_key"] = ""
    elif payload.get("resend_api_key"):
        merged["resend_api_key"] = str(payload["resend_api_key"]).strip()

    conn.execute(
        "INSERT INTO sync_meta (key, value) VALUES ('email_settings_json', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (json.dumps(merged, ensure_ascii=False),),
    )
    return get_email_settings(conn, include_secrets=False)


def _post_json_email(
    provider_label: str,
    url: str,
    payload: Dict[str, Any],
    headers: Optional[Dict[str, str]] = None,
    timeout: int = 20,
    check_ok_flag: bool = False,
) -> Tuple[bool, str]:
    merged_headers = {"Content-Type": "application/json"}
    if headers:
        merged_headers.update(headers)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=merged_headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw_resp = resp.read().decode("utf-8", errors="ignore").strip()
            if check_ok_flag and raw_resp.startswith("{"):
                try:
                    parsed = json.loads(raw_resp)
                    if parsed.get("ok") is False:
                        return False, f"Lỗi {provider_label}: {parsed.get('error') or raw_resp[:160]}"
                except Exception:
                    pass
            if 200 <= resp.status < 300:
                return True, f"Đã gửi qua {provider_label}"
            return False, f"{provider_label} HTTP {resp.status}"
    except urllib.error.HTTPError as exc:
        err_detail = exc.read().decode("utf-8", errors="ignore")
        return False, f"Lỗi {provider_label} ({exc.code}): {err_detail[:200]}"
    except Exception as exc:
        return False, f"Lỗi kết nối {provider_label}: {exc}"


def send_email_message(
    settings: Dict[str, Any],
    to_email: str,
    subject: str,
    html_body: str,
    text_body: str,
) -> Tuple[bool, str]:
    to_clean = (to_email or "").strip()
    if not to_clean or "@" not in to_clean:
        return False, "Email người nhận không hợp lệ"
    if not settings.get("enabled"):
        return False, "Tính năng gửi email chưa được bật"

    provider = settings.get("provider") or "smtp"

    gmail_webhook_url = str(settings.get("gmail_webhook_url") or "").strip()
    if provider == "gmail_webhook" and gmail_webhook_url:
        ok, detail = _post_json_email(
            "Gmail Webhook",
            gmail_webhook_url,
            {
                "secret": str(settings.get("gmail_webhook_secret") or ""),
                "to": to_clean,
                "subject": subject,
                "html": html_body,
                "text": text_body,
            },
            timeout=20,
            check_ok_flag=True,
        )
        return ok, f"{detail} tới {to_clean}" if ok else detail

    brevo_key = str(settings.get("brevo_api_key") or "").strip()
    if provider == "brevo" and brevo_key:
        sender_email = str(settings.get("smtp_from") or settings.get("smtp_user") or "").strip()
        if "<" in sender_email and ">" in sender_email:
            sender_email = sender_email.split("<", 1)[1].split(">", 1)[0].strip()
        if not sender_email or "@" not in sender_email:
            return False, "Thiếu SMTP_USER / SMTP_FROM làm email người gửi cho Brevo"
        ok, detail = _post_json_email(
            "Brevo",
            "https://api.brevo.com/v3/smtp/email",
            {
                "sender": {"name": "Auto Đông Nam HR", "email": sender_email},
                "to": [{"email": to_clean}],
                "subject": subject,
                "htmlContent": html_body,
                "textContent": text_body,
            },
            headers={"api-key": brevo_key},
            timeout=15,
        )
        return ok, f"{detail} tới {to_clean}" if ok else detail

    resend_key = str(settings.get("resend_api_key") or "").strip()
    if provider == "resend" and resend_key:
        from_addr = settings.get("smtp_from") or "Auto Dong Nam HR <onboarding@resend.dev>"
        return _post_json_email(
            "Resend",
            "https://api.resend.com/emails",
            {
                "from": from_addr,
                "to": [to_clean],
                "subject": subject,
                "html": html_body,
                "text": text_body,
            },
            headers={"Authorization": f"Bearer {resend_key}"},
            timeout=15,
        )

    host = str(settings.get("smtp_host") or "").strip()
    port = int(settings.get("smtp_port") or 465)
    user = str(settings.get("smtp_user") or "").strip()
    password = str(settings.get("smtp_password") or "")
    sender = str(settings.get("smtp_from") or user).strip()

    if not host or not user or not password:
        return False, "Thiếu thông tin gửi mail (GMAIL_WEBHOOK_URL hoặc SMTP_USER + SMTP_PASSWORD)"

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"Auto Đông Nam HR <{sender}>" if "<" not in sender else sender
    msg["To"] = to_clean
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    try:
        if port == 465:
            with smtplib.SMTP_SSL(host, port, timeout=15) as server:
                server.login(user, password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(user, password)
                server.send_message(msg)
        return True, f"Đã gửi tới {to_clean}"
    except Exception as exc:
        err_msg = str(exc)
        if "timed out" in err_msg.lower() or "timeout" in err_msg.lower() or "network is unreachable" in err_msg.lower():
            return False, f"Lỗi SMTP (Render Free chặn cổng 465/587 — hãy dùng GMAIL_WEBHOOK_URL qua HTTPS): {err_msg}"
        return False, f"Lỗi SMTP: {err_msg}"


def build_manager_approval_email(
    req_data: Dict[str, Any],
    emp_data: Dict[str, Any],
    mgr_data: Dict[str, Any],
    magic_link: str,
) -> Tuple[str, str, str]:
    emp_name = str(emp_data.get("full_name") or "")
    emp_dept = str(emp_data.get("department") or "")
    emp_code = str(emp_data.get("code") or "")
    mgr_name = str(mgr_data.get("full_name") or "Quản lý")
    req_code = str(req_data.get("request_code") or "")
    req_type = str(req_data.get("request_type") or "")
    sub_type = str(req_data.get("sub_type") or "")
    start_date = str(req_data.get("start_date") or "")
    end_date = str(req_data.get("end_date") or "")
    duration_text = str(req_data.get("duration_text") or "")
    reason = str(req_data.get("reason") or "")

    date_span = start_date if (not end_date or end_date == start_date) else f"{start_date} → {end_date}"
    subject = f"[Auto Đông Nam] Đơn mới cần duyệt: {emp_name} — {req_type}"

    text_body = (
        f"Xin chào {mgr_name},\n\n"
        f"Nhân sự {emp_name} ({emp_code} - {emp_dept}) vừa gửi một đơn từ mới cần bạn xác nhận:\n"
        f"- Mã đơn: {req_code}\n"
        f"- Loại đơn: {req_type}" + (f" ({sub_type})" if sub_type else "") + "\n"
        f"- Thời gian: {date_span} ({duration_text})\n"
        f"- Lý do: {reason}\n\n"
        f"Bấm vào link sau để vào thẳng trang Quản lý và duyệt ngay (không cần đăng nhập lại):\n"
        f"{magic_link}\n\n"
        f"Lưu ý: Liên kết này chỉ dành riêng cho bạn, không chia sẻ cho người khác."
    )

    e = html.escape
    html_body = f"""
    <div style="font-family:Arial,Helvetica,sans-serif;background:#f6f7fb;padding:24px 16px;color:#0f172a;">
      <div style="max-width:580px;margin:0 auto;background:#ffffff;border:1px solid #e2e8f0;border-radius:14px;padding:24px;">
        <div style="display:inline-block;padding:4px 12px;border-radius:999px;background:#eef2ff;color:#4f46e5;font-size:12px;font-weight:700;margin-bottom:10px;">
          THÔNG BÁO DUYỆT ĐƠN NHÂN SỰ
        </div>
        <h2 style="margin:0 0 8px;font-size:19px;color:#0f172a;">Xin chào {e(mgr_name)},</h2>
        <p style="margin:0 0 16px;font-size:14.5px;line-height:1.5;color:#475569;">
          Nhân sự <strong>{e(emp_name)}</strong> ({e(emp_code)} • {e(emp_dept)}) vừa gửi đơn mới chờ bạn phê duyệt:
        </p>
        <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:14px 16px;font-size:14px;line-height:1.65;margin-bottom:20px;">
          <div><strong>Mã đơn:</strong> {e(req_code)}</div>
          <div><strong>Loại đơn:</strong> {e(req_type)}{f" — {e(sub_type)}" if sub_type else ""}</div>
          <div><strong>Thời gian:</strong> {e(date_span)} ({e(duration_text)})</div>
          <div><strong>Lý do:</strong> {e(reason)}</div>
        </div>
        <div style="text-align:center;margin:22px 0;">
          <a href="{e(magic_link)}" style="display:inline-block;background:#4f46e5;color:#ffffff;text-decoration:none;font-weight:700;font-size:15px;padding:12px 24px;border-radius:10px;">
            Mở trang Quản lý &amp; Duyệt ngay
          </a>
        </div>
        <p style="margin:14px 0 0;font-size:12px;color:#64748b;line-height:1.5;">
          Bấm nút trên để vào thẳng giao diện duyệt đơn mà không cần nhập lại tên, SĐT hay mã PIN.
          Liên kết có hiệu lực trong 7 ngày — vui lòng không chuyển tiếp email này cho người khác.
        </p>
      </div>
    </div>
    """
    return subject, html_body, text_body


def build_employee_status_email(
    req_data: Dict[str, Any],
    emp_data: Dict[str, Any],
    new_status: str,
    reviewer_label: str,
    note: str = "",
    portal_url: str = "",
) -> Tuple[str, str, str]:
    emp_name = str(emp_data.get("full_name") or "")
    req_code = str(req_data.get("request_code") or "")
    req_type = str(req_data.get("request_type") or "")
    start_date = str(req_data.get("start_date") or "")
    end_date = str(req_data.get("end_date") or "")
    duration_text = str(req_data.get("duration_text") or "")
    date_span = start_date if (not end_date or end_date == start_date) else f"{start_date} → {end_date}"

    if new_status == "Đã duyệt":
        status_label = "ĐÃ ĐƯỢC DUYỆT"
        badge_bg, badge_fg = "#dcfce7", "#15803d"
    elif new_status == "Chờ duyệt":
        status_label = "QUẢN LÝ ĐÃ DUYỆT (CHỜ HCNS TỔNG HỢP)"
        badge_bg, badge_fg = "#eef2ff", "#4f46e5"
    else:
        status_label = "KHÔNG ĐƯỢC DUYỆT" if "từ chối" in new_status.lower() else new_status.upper()
        badge_bg, badge_fg = "#fee2e2", "#b91c1c"

    subject = f"[Auto Đông Nam] Kết quả đơn {req_code}: {status_label}"
    text_body = (
        f"Xin chào {emp_name},\n\n"
        f"Đơn {req_code} ({req_type}, {date_span} - {duration_text}) của bạn vừa được cập nhật trạng thái:\n"
        f"- Trạng thái: {status_label}\n"
        f"- Người xử lý: {reviewer_label}\n"
        + (f"- Ghi chú: {note}\n" if note else "")
        + (f"\nTra cứu chi tiết tại: {portal_url}\n" if portal_url else "")
    )

    e = html.escape
    html_body = f"""
    <div style="font-family:Arial,Helvetica,sans-serif;background:#f6f7fb;padding:24px 16px;color:#0f172a;">
      <div style="max-width:560px;margin:0 auto;background:#ffffff;border:1px solid #e2e8f0;border-radius:14px;padding:24px;">
        <div style="display:inline-block;padding:4px 12px;border-radius:999px;background:{badge_bg};color:{badge_fg};font-size:12px;font-weight:700;margin-bottom:10px;">
          {e(status_label)}
        </div>
        <h2 style="margin:0 0 8px;font-size:18px;color:#0f172a;">Xin chào {e(emp_name)},</h2>
        <p style="margin:0 0 14px;font-size:14.5px;color:#475569;">
          Đơn từ của bạn vừa có cập nhật mới từ <strong>{e(reviewer_label)}</strong>:
        </p>
        <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:14px 16px;font-size:14px;line-height:1.65;">
          <div><strong>Mã đơn:</strong> {e(req_code)}</div>
          <div><strong>Loại đơn:</strong> {e(req_type)}</div>
          <div><strong>Thời gian:</strong> {e(date_span)} ({e(duration_text)})</div>
          <div><strong>Trạng thái:</strong> <strong>{e(new_status)}</strong></div>
          {f"<div><strong>Ghi chú:</strong> {e(note)}</div>" if note else ""}
        </div>
        {f'<p style="margin:16px 0 0;font-size:13px;"><a href="{e(portal_url)}" style="color:#4f46e5;font-weight:600;text-decoration:none;">Mở cổng tra cứu đơn →</a></p>' if portal_url else ""}
      </div>
    </div>
    """
    return subject, html_body, text_body
