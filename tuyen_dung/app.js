"use strict";

/* =====================================================================
   CẤU HÌNH HẰNG SỐ & TRẠNG THÁI ỨNG DỤNG
   ===================================================================== */
const SEVEN_DAYS_MS = 7 * 24 * 60 * 60 * 1000;
const BASE_STORAGE_KEY = "tuyen_dung_cty_data_v2";
const LEGACY_STORAGE_KEY = "tuyen_dung_cty_data_v1";
const BASE_CUSTOM_BANK_KEY = "tuyen_dung_cty_custom_bank_v2";
const LEGACY_CUSTOM_BANK_KEY = "tuyen_dung_cty_custom_bank_v1";
const BASE_DELETED_MAP_KEY = "tuyen_dung_cty_deleted_v2";
const BASE_SNAPSHOTS_KEY = "tuyen_dung_cty_snapshots_v2";
const CLOUD_CFG_KEY = "tuyen_dung_cty_cloud_cfg_v2";
const BASE_LAST_SYNC_TS_KEY = "tuyen_dung_cty_last_sync_ts_v2";
const LEGACY_PIN_HASH_KEY = "tuyen_dung_cty_pin_hash_v2";

let STORAGE_KEY = BASE_STORAGE_KEY;
let CUSTOM_BANK_KEY = BASE_CUSTOM_BANK_KEY;
let DELETED_MAP_KEY = BASE_DELETED_MAP_KEY;
let SNAPSHOTS_KEY = BASE_SNAPSHOTS_KEY;
let LAST_SYNC_TS_KEY = BASE_LAST_SYNC_TS_KEY;

const SCORE_LIMITS = {
    attitude: { max: 30, minPass: 20, label: "Thái độ & Văn hóa" },
    test: { max: 40, label: "Chuyên môn & Bài test" },
    exp: { max: 20, label: "Phối hợp & Xử lý tình huống" },
    fit: { max: 10, label: "Định hướng & Cam kết" },
    total: { max: 100, minPass: 75, label: "Tổng điểm" }
};

let candidatesList = [];
let customRoles = [];
let customQuestions = [];
let customTests = [];
let builtinOverrides = { roles: [], questions: [], tests: [] };
let deletedIds = {};

let activeEvalCandidateId = null;
let cloudSyncTimer = null;
let hasUnsavedCloudChanges = false;
let isSyncInFlight = false;
let serverAuthState = { authenticated: false, username: "", source: "default", company: null };
let nextSyncForceRestore = false;
let hasPrunedCloudOnce = false;
let cachedRestorePoints = [];
let confirmCallback = null;

function getTdCompanyInfo() {
    const c = (serverAuthState && serverAuthState.company) || {};
    return {
        id: c.id || 1,
        slug: c.slug || "auto-dong-nam",
        name: c.name || "Hệ thống Tuyển dụng",
        short_name: c.short_name || c.name || "",
        address: c.address || "",
        hotline: c.hotline || "",
        work_hours: c.work_hours || "Thứ Hai – Thứ Bảy, 08:00 – 17:00"
    };
}

function getTdAccountInitials(username) {
    const raw = String(username || "").trim();
    if (!raw) return "U";
    const base = raw.includes("@") && !raw.includes(" ") ? raw.split("@")[0] : raw;
    const parts = base.split(/[\s._-]+/).filter(Boolean);
    if (parts.length >= 2) return (Array.from(parts[0])[0] + Array.from(parts[parts.length - 1])[0]).toUpperCase();
    return Array.from(base)[0].toUpperCase();
}

function toggleTdAccountMenu(ev) {
    if (ev) ev.stopPropagation();
    const wrap = document.getElementById("td-account-wrap");
    const dd = document.getElementById("td-account-dropdown");
    const btn = document.getElementById("btn-td-account");
    if (!wrap || !dd) return;
    const isOpen = wrap.classList.toggle("open");
    dd.classList.toggle("hidden", !isOpen);
    if (btn) btn.setAttribute("aria-expanded", String(isOpen));
}

function closeTdAccountMenu() {
    const wrap = document.getElementById("td-account-wrap");
    const dd = document.getElementById("td-account-dropdown");
    const btn = document.getElementById("btn-td-account");
    if (wrap) wrap.classList.remove("open");
    if (dd) dd.classList.add("hidden");
    if (btn) btn.setAttribute("aria-expanded", "false");
}

function applyTdCompanyBranding() {
    const comp = serverAuthState && serverAuthState.company;
    const defaults = getSingleCompanyDefaults();
    const label = (comp && (comp.short_name || comp.name)) || defaults.companyName || "";
    const brandEl = document.querySelector(".brand-title");
    if (brandEl) {
        brandEl.textContent = label ? `HỆ THỐNG TUYỂN DỤNG — ${label}` : "HỆ THỐNG TUYỂN DỤNG";
    }
    document.title = label ? `HỆ THỐNG TUYỂN DỤNG — ${label}` : "HỆ THỐNG TUYỂN DỤNG";

    const uname = (serverAuthState && serverAuthState.username) || "admin";
    const initials = getTdAccountInitials(uname);
    const nameEl = document.getElementById("td-account-name");
    const nameFullEl = document.getElementById("td-account-name-full");
    const avEl = document.getElementById("td-account-avatar");
    const avLgEl = document.getElementById("td-account-avatar-lg");
    if (nameEl) nameEl.textContent = uname;
    if (nameFullEl) nameFullEl.textContent = uname;
    if (avEl) avEl.textContent = initials;
    if (avLgEl) avLgEl.textContent = initials;
}

function switchTdAccountModalTab(tab) {
    const active = tab === "password" || tab === "delete" ? tab : "username";
    const tabs = [
        { key: "username", btn: document.getElementById("td-acc-tab-username"), form: document.getElementById("td-rename-form"), danger: false },
        { key: "password", btn: document.getElementById("td-acc-tab-password"), form: document.getElementById("td-chpass-form"), danger: false },
        { key: "delete", btn: document.getElementById("td-acc-tab-delete"), form: document.getElementById("td-delete-form"), danger: true },
    ];
    tabs.forEach(item => {
        const isAct = item.key === active;
        if (item.btn) {
            item.btn.style.background = isAct ? "#fff" : "transparent";
            item.btn.style.color = isAct ? (item.danger ? "#dc2626" : "#0f172a") : (item.danger ? "#dc2626" : "#64748b");
            item.btn.style.boxShadow = isAct ? "0 1px 3px rgba(15,23,42,.08)" : "none";
        }
        if (item.form) item.form.classList.toggle("hidden", !isAct);
    });
    ["td-rename-error", "td-chpass-error", "td-delete-error"].forEach(id => {
        const el = document.getElementById(id);
        if (el) { el.textContent = ""; el.classList.add("hidden"); }
    });
    setTimeout(() => {
        if (active === "username") {
            const inp = document.getElementById("td-new-username");
            if (inp) { inp.focus(); inp.select(); }
        } else if (active === "password") {
            const inp = document.getElementById("td-cur-pass");
            if (inp) inp.focus();
        } else if (active === "delete") {
            const inp = document.getElementById("td-del-pass");
            if (inp) inp.focus();
        }
    }, 30);
}

function openTdAccountModal(defaultTab = "username") {
    closeTdAccountMenu();
    const uname = (serverAuthState && serverAuthState.username) || "";
    const heroName = document.getElementById("td-acc-hero-name");
    const heroAv = document.getElementById("td-acc-hero-avatar");
    const delName = document.getElementById("td-delete-acc-name");
    const newUInp = document.getElementById("td-new-username");
    const pwForm = document.getElementById("td-chpass-form");
    const delForm = document.getElementById("td-delete-form");
    if (heroName) heroName.textContent = uname || "admin";
    if (heroAv) heroAv.textContent = getTdAccountInitials(uname);
    if (delName) delName.textContent = uname || "này";
    if (newUInp) newUInp.value = uname;
    if (pwForm) pwForm.reset();
    if (delForm) delForm.reset();
    openModal("td-account-modal");
    switchTdAccountModalTab(defaultTab);
}

async function handleTdRenameSubmit(e) {
    e.preventDefault();
    const inp = document.getElementById("td-new-username");
    const errEl = document.getElementById("td-rename-error");
    const btn = document.getElementById("btn-td-save-username");
    const new_username = (inp ? inp.value : "").trim();
    if (errEl) { errEl.textContent = ""; errEl.classList.add("hidden"); }
    if (btn) { btn.disabled = true; btn.textContent = "Đang lưu..."; }
    try {
        const res = await fetch("/api/auth/change-username", {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ new_username }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
            if (errEl) { errEl.textContent = data.detail || "Không đổi được tên công ty."; errEl.classList.remove("hidden"); }
            return;
        }
        serverAuthState.username = data.username || new_username;
        if (data.source) serverAuthState.source = data.source;
        if (data.company) serverAuthState.company = data.company;
        applyTdCompanyBranding();
        notifyHrCrossTabSync("auth_changed");
        closeModal("td-account-modal");
        notify(`Đã đổi tên công ty thành "${serverAuthState.username}".`);
    } catch (_) {
        if (errEl) { errEl.textContent = "Không kết nối được máy chủ."; errEl.classList.remove("hidden"); }
    } finally {
        if (btn) { btn.disabled = false; btn.textContent = "Lưu tên công ty"; }
    }
}

async function handleTdChangePassSubmit(e) {
    e.preventDefault();
    const cur = (document.getElementById("td-cur-pass") || {}).value || "";
    const p1 = (document.getElementById("td-new-pass") || {}).value || "";
    const p2 = (document.getElementById("td-new-pass2") || {}).value || "";
    const errEl = document.getElementById("td-chpass-error");
    const btn = document.getElementById("btn-td-save-pass");
    if (errEl) { errEl.textContent = ""; errEl.classList.add("hidden"); }
    if (p1.length < 6) {
        if (errEl) { errEl.textContent = "Mật khẩu mới cần ít nhất 6 ký tự."; errEl.classList.remove("hidden"); }
        return;
    }
    if (p1 !== p2) {
        if (errEl) { errEl.textContent = "Hai lần nhập mật khẩu mới không khớp."; errEl.classList.remove("hidden"); }
        return;
    }
    if (btn) { btn.disabled = true; btn.textContent = "Đang lưu..."; }
    try {
        const res = await fetch("/api/auth/change-password", {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ current_password: cur, new_password: p1 }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
            if (errEl) { errEl.textContent = data.detail || "Không đổi được mật khẩu."; errEl.classList.remove("hidden"); }
            return;
        }
        if (data.source) serverAuthState.source = data.source;
        closeModal("td-account-modal");
        notify("Đã cập nhật mật khẩu thành công.");
    } catch (_) {
        if (errEl) { errEl.textContent = "Không kết nối được máy chủ."; errEl.classList.remove("hidden"); }
    } finally {
        if (btn) { btn.disabled = false; btn.textContent = "Cập nhật mật khẩu"; }
    }
}

async function handleTdDeleteAccountSubmit(e) {
    e.preventDefault();
    const cur = (document.getElementById("td-del-pass") || {}).value || "";
    const errEl = document.getElementById("td-delete-error");
    const btn = document.getElementById("btn-td-confirm-delete");
    const uname = (serverAuthState && serverAuthState.username) || "";
    if (errEl) { errEl.textContent = ""; errEl.classList.add("hidden"); }
    if (!cur) {
        if (errEl) { errEl.textContent = "Vui lòng nhập mật khẩu hiện tại để xác nhận."; errEl.classList.remove("hidden"); }
        return;
    }
    if (!window.confirm(`Bạn chắc chắn muốn xóa vĩnh viễn tài khoản "${uname}" cùng toàn bộ dữ liệu không?`)) {
        return;
    }
    if (btn) { btn.disabled = true; btn.textContent = "Đang xóa..."; }
    try {
        const res = await fetch("/api/auth/delete-account", {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ current_password: cur }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
            if (errEl) { errEl.textContent = data.detail || "Không xóa được tài khoản."; errEl.classList.remove("hidden"); }
            return;
        }
        try {
            [STORAGE_KEY, CUSTOM_BANK_KEY, DELETED_MAP_KEY, SNAPSHOTS_KEY, LAST_SYNC_TS_KEY].forEach(k => {
                if (k) localStorage.removeItem(k);
            });
        } catch (_) {}
        closeModal("td-account-modal");
        serverAuthState = { authenticated: false, username: "", source: "default", company: null };
        clearInMemoryWorkspace();
        applyTdCompanyBranding();
        notifyHrCrossTabSync("auth_changed");
        const loginUserInp = document.getElementById("login-username-input");
        if (loginUserInp) loginUserInp.value = "";
        showTdLoginScreen("login");
        notify(`Đã xóa vĩnh viễn tài khoản "${uname}".`);
    } catch (_) {
        if (errEl) { errEl.textContent = "Không kết nối được máy chủ."; errEl.classList.remove("hidden"); }
    } finally {
        if (btn) { btn.disabled = false; btn.textContent = "Xóa vĩnh viễn tài khoản"; }
    }
}

function clearInMemoryWorkspace() {
    candidatesList = [];
    customRoles = [];
    customQuestions = [];
    customTests = [];
    builtinOverrides = { roles: [], questions: [], tests: [] };
    deletedIds = {};
    activeEvalCandidateId = null;
    hasUnsavedCloudChanges = false;
    cachedRestorePoints = [];
}

function setActiveTenantStorageScope(company) {
    const cid = company && company.id ? Number(company.id) : 0;
    const suffix = cid > 0 ? `__c${cid}` : "";
    STORAGE_KEY = BASE_STORAGE_KEY + suffix;
    CUSTOM_BANK_KEY = BASE_CUSTOM_BANK_KEY + suffix;
    DELETED_MAP_KEY = BASE_DELETED_MAP_KEY + suffix;
    SNAPSHOTS_KEY = BASE_SNAPSHOTS_KEY + suffix;
    LAST_SYNC_TS_KEY = BASE_LAST_SYNC_TS_KEY + suffix;
}

function loadScopedLocalWorkspace(company) {
    clearInMemoryWorkspace();
    setActiveTenantStorageScope(company);
    const isDefaultCompany = !company || Number(company.id) === 1;
    if (isDefaultCompany) {
        migrateLegacyStorageIfNeeded();
    }
    try {
        const customRaw = localStorage.getItem(CUSTOM_BANK_KEY);
        if (customRaw) {
            const parsedBank = JSON.parse(customRaw);
            if (Array.isArray(parsedBank.roles)) customRoles = parsedBank.roles.map(migrateCustomRole);
            if (Array.isArray(parsedBank.questions)) customQuestions = parsedBank.questions.map(migrateCustomEntity);
            if (Array.isArray(parsedBank.tests)) customTests = parsedBank.tests.map(migrateCustomEntity);
            if (parsedBank.overrides && typeof parsedBank.overrides === "object") {
                builtinOverrides = {
                    roles: Array.isArray(parsedBank.overrides.roles) ? parsedBank.overrides.roles : [],
                    questions: Array.isArray(parsedBank.overrides.questions) ? parsedBank.overrides.questions : [],
                    tests: Array.isArray(parsedBank.overrides.tests) ? parsedBank.overrides.tests : []
                };
            }
        }
        const raw = localStorage.getItem(STORAGE_KEY);
        if (raw) {
            const parsed = JSON.parse(raw);
            if (Array.isArray(parsed)) candidatesList = parsed.map(migrateCandidateRecord);
        }
        const delRaw = localStorage.getItem(DELETED_MAP_KEY);
        if (delRaw) deletedIds = SyncPin.pruneDeletedMap(JSON.parse(delRaw), SEVEN_DAYS_MS);

        const snapRaw = localStorage.getItem(SNAPSHOTS_KEY);
        if (snapRaw) localStorage.setItem(SNAPSHOTS_KEY, JSON.stringify(filterWithinSevenDays(JSON.parse(snapRaw))));
    } catch (_) {
        candidatesList = [];
    }
    applyTdCompanyBranding();
}

let tableState = {
    sortBy: "updatedAtTs",
    sortDir: "desc",
    page: 1,
    pageSize: 15
};

/* =====================================================================
   TIỆN ÍCH AN TOÀN & CHUẨN HÓA DỮ LIỆU
   ===================================================================== */
function escapeHtml(value) {
    return String(value == null ? "" : value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

function normalizePhone(phone) {
    let digits = String(phone || "").replace(/\D+/g, "");
    if (digits.startsWith("84") && digits.length >= 10) {
        digits = "0" + digits.slice(2);
    }
    return digits;
}

function mergeBuiltinList(builtins, overridesArr, idField = "id") {
    const ovMap = new Map();
    (Array.isArray(overridesArr) ? overridesArr : []).forEach(ov => {
        if (ov && ov.id) ovMap.set(ov.id, ov);
    });
    return builtins
        .map(item => {
            const key = item[idField];
            const ov = ovMap.get(key);
            if (!ov || ov.isReset) return item;
            if (ov.isHidden) return null;
            const merged = { ...item, ...ov, isEditedBuiltin: true };
            merged[idField] = key;
            return merged;
        })
        .filter(Boolean);
}

function getAllRoleProfiles() {
    return [...mergeBuiltinList(BUILTIN_ROLE_PROFILES, builtinOverrides.roles, "key"), ...customRoles];
}

function getAllInterviewQuestions() {
    return [...mergeBuiltinList(BUILTIN_INTERVIEW_QUESTIONS, builtinOverrides.questions, "id"), ...customQuestions];
}

function getAllPracticalTests() {
    return [...mergeBuiltinList(BUILTIN_PRACTICAL_TESTS, builtinOverrides.tests, "id"), ...customTests];
}

function upsertBuiltinOverride(kind, id, fields) {
    if (!builtinOverrides[kind]) builtinOverrides[kind] = [];
    const nowTs = Date.now();
    const idx = builtinOverrides[kind].findIndex(x => x.id === id);
    const record = { ...fields, id, isReset: false, isHidden: false, updatedAtTs: nowTs };
    if (idx !== -1) builtinOverrides[kind][idx] = record;
    else builtinOverrides[kind].push(record);
}

function resetBuiltinOverride(kind, id) {
    if (!builtinOverrides[kind]) builtinOverrides[kind] = [];
    const nowTs = Date.now();
    const idx = builtinOverrides[kind].findIndex(x => x.id === id);
    const record = { id, isReset: true, isHidden: false, updatedAtTs: nowTs };
    if (idx !== -1) builtinOverrides[kind][idx] = record;
    else builtinOverrides[kind].push(record);
}

function hideBuiltinItem(kind, id) {
    if (!builtinOverrides[kind]) builtinOverrides[kind] = [];
    const nowTs = Date.now();
    const idx = builtinOverrides[kind].findIndex(x => x.id === id);
    const record = { id, isReset: false, isHidden: true, updatedAtTs: nowTs };
    if (idx !== -1) builtinOverrides[kind][idx] = record;
    else builtinOverrides[kind].push(record);
}

function getDeviceShortLabel() {
    const ua = navigator.userAgent || "";
    if (/Mac/i.test(ua)) return "Máy Mac";
    if (/Windows/i.test(ua)) return "Máy Windows";
    if (/iPhone|iPad/i.test(ua)) return "Thiết bị iOS";
    if (/Android/i.test(ua)) return "Thiết bị Android";
    return "Trình duyệt";
}

function formatDateTime(ts) {
    return new Date(ts || Date.now()).toLocaleString("vi-VN");
}

function filterWithinSevenDays(list) {
    const cutoff = Date.now() - SEVEN_DAYS_MS;
    return (Array.isArray(list) ? list : []).filter(item => {
        const ts = Number(item && item.timestamp || 0);
        return ts > 0 && ts >= cutoff;
    });
}

function notify(msg, tone = "normal") {
    const box = document.getElementById("toast-container");
    if (!box) return;
    const el = document.createElement("div");
    let cls = "toast";
    if (tone === "error") cls += " toast-error";
    else if (tone === "warn") cls += " toast-warn";
    el.className = cls;
    el.textContent = msg;
    box.appendChild(el);
    setTimeout(() => {
        el.style.opacity = "0";
        setTimeout(() => el.remove(), 260);
    }, 3000);
}

async function copyTextSafe(text) {
    const str = String(text || "");
    try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
            await navigator.clipboard.writeText(str);
            notify("Đã sao chép nội dung.");
            return;
        }
    } catch (_) {}
    const ta = document.createElement("textarea");
    ta.value = str;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try {
        document.execCommand("copy");
        notify("Đã sao chép nội dung.");
    } catch (_) {
        notify("Không thể tự sao chép trên trình duyệt này.", "error");
    }
    document.body.removeChild(ta);
}

/* =====================================================================
   ÁNH XẠ VỊ TRÍ THÔNG MINH (SỬA LỖI MKT vs KT & FALLBACK RÕ RÀNG)
   ===================================================================== */
function hasWordToken(str, token) {
    const escaped = token.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const re = new RegExp(`(^|[\\s\\-\\/.,_()])${escaped}($|[\\s\\-\\/.,_()])`, "i");
    return re.test(str);
}

function resolvePositionMapping(positionText) {
    const s = (positionText || "").trim().toLowerCase();
    const allProfiles = getAllRoleProfiles();

    const rolesWithKeywords = [
        ...customRoles,
        ...allProfiles.filter(r => !r.isCustom && Array.isArray(r.keywords) && r.keywords.length > 0)
    ];
    for (const cr of rolesWithKeywords) {
        if (cr.isCustom && cr.label && s.includes(cr.label.toLowerCase())) {
            return { roleKey: cr.key, roleLabel: cr.label, matched: true };
        }
        if (Array.isArray(cr.keywords)) {
            for (const kw of cr.keywords) {
                const k = String(kw || "").trim().toLowerCase();
                if (!k) continue;
                const hit = k.length <= 3 ? hasWordToken(s, k) : s.includes(k);
                if (hit) return { roleKey: cr.key, roleLabel: cr.label, matched: true };
            }
        }
    }

    const isLead = s.includes("trưởng") || s.includes("quản lý") || s.includes("leader")
        || s.includes("manager") || s.includes("giám sát") || s.includes("cửa hàng trưởng")
        || hasWordToken(s, "lead") || hasWordToken(s, "head");

    let roleKey = null;
    if (s.includes("hcns") || s.includes("nhân sự") || s.includes("hành chính")
        || s.includes("tuyển dụng") || s.includes("c&b") || hasWordToken(s, "hr")) {
        roleKey = isLead ? "HCNS_LEAD" : "HCNS_STAFF";
    } else if (s.includes("marketing") || hasWordToken(s, "mkt") || s.includes("content")
        || s.includes("tiếp thị") || s.includes("truyền thông") || hasWordToken(s, "seo")
        || hasWordToken(s, "ads") || s.includes("digital")) {
        roleKey = isLead ? "MKT_LEAD" : "MKT_STAFF";
    } else if (s.includes("kế toán") || s.includes("ke toan") || s.includes("tài chính")
        || s.includes("kiểm toán") || hasWordToken(s, "kt")) {
        roleKey = isLead ? "KT_LEAD" : "KT_STAFF";
    } else if (s.includes("sản phẩm") || s.includes("product") || s.includes("r&d") || s.includes("biên tập")) {
        roleKey = isLead ? "PROD_LEAD" : "PROD_STAFF";
    } else if (s.includes("logistics") || s.includes("vận đơn") || s.includes("kho")
        || s.includes("giao nhận") || s.includes("vận chuyển") || s.includes("điều phối")) {
        roleKey = isLead ? "LOG_LEAD" : "LOG_STAFF";
    } else if (s.includes("pha chế") || s.includes("phục vụ") || s.includes("barista")
        || s.includes("cskh") || s.includes("bán hàng") || s.includes("cửa hàng") || s.includes("thu ngân")) {
        roleKey = isLead ? "OPS_LEAD" : "OPS_STAFF";
    }

    if (!roleKey) {
        return { roleKey: "UNMAPPED", roleLabel: "Chưa khớp bộ đề chuẩn", matched: false };
    }
    const profile = allProfiles.find(r => r.key === roleKey);
    return profile
        ? { roleKey: profile.key, roleLabel: profile.label, matched: true }
        : { roleKey: "UNMAPPED", roleLabel: "Chưa khớp bộ đề chuẩn", matched: false };
}

function normalizeStageValue(rawStage) {
    const s = (rawStage || "").toLowerCase().trim();
    if (!s) return "Đang đánh giá";
    if (s.includes("đã nhận việc")) return "Đã nhận việc";
    if (s.includes("hẹn phỏng vấn") || s.includes("mời phỏng vấn")) return "Hẹn phỏng vấn";
    if (s.includes("trúng tuyển") || s === "đạt") return "Trúng tuyển";
    if (s.includes("từ chối")) return "Từ chối nhận việc";
    if (s.includes("không đến")) return "Không đến phỏng vấn";
    if (s.includes("không đạt") || s.includes("loại")) return "Không đạt";
    if (s.includes("cân nhắc")) return "Cân nhắc thêm";
    return "Đang đánh giá";
}

/* =====================================================================
   TỰ ĐỘNG SAO LƯU & ĐỒNG BỘ CLOUD (1 CÔNG TY DUY NHẤT)
   ===================================================================== */
function getSingleCompanyDefaults() {
    const cfg = typeof APP_CONFIG !== "undefined" && APP_CONFIG ? APP_CONFIG : {};
    return {
        companyName: String(cfg.companyName || "").trim(),
        usePythonBackend: cfg.usePythonBackend !== false,
        hrEndpoint: String(cfg.hrEndpoint || "http://127.0.0.1:8090").trim().replace(/\/+$/, ""),
        endpoint: String(cfg.cloudEndpoint || "").trim().replace(/\/+$/, ""),
        workspace: String(cfg.workspaceId || "cong-ty-cua-ban").trim().replace(/[^a-zA-Z0-9_-]/g, "_") || "cong-ty-cua-ban"
    };
}

function getPythonApiBase() {
    const defaults = getSingleCompanyDefaults();
    if (!defaults.usePythonBackend) return "";
    if (window.location.origin && window.location.origin.startsWith("http") && window.location.pathname.startsWith("/tuyen-dung")) {
        return "";
    }
    return defaults.hrEndpoint;
}

const _TD_SYNC_CHANNEL_NAME = "hr_td_sync_v1";
const _TD_SYNC_STORAGE_KEY = "__hr_td_sync_ping__";
let _tdBroadcast = null;
let pendingCloudSync = null;
try {
    if (typeof BroadcastChannel !== "undefined") {
        _tdBroadcast = new BroadcastChannel(_TD_SYNC_CHANNEL_NAME);
    }
} catch (_) {}

function notifyHrCrossTabSync(kind = "candidates_changed") {
    const payload = {
        source: "td",
        type: kind,
        companyId: (serverAuthState && serverAuthState.company && serverAuthState.company.id) || 0,
        ts: Date.now(),
    };
    try {
        if (_tdBroadcast) _tdBroadcast.postMessage(payload);
    } catch (_) {}
    try {
        localStorage.setItem(_TD_SYNC_STORAGE_KEY, JSON.stringify(payload));
    } catch (_) {}
}

let _tdExtSyncTimer = null;
function handleExternalTdSyncSignal(payload) {
    if (!payload || payload.source === "td") return;
    clearTimeout(_tdExtSyncTimer);
    _tdExtSyncTimer = setTimeout(async () => {
        try {
            const prevCid = (serverAuthState && serverAuthState.company && serverAuthState.company.id) || 0;
            const prevUser = (serverAuthState && serverAuthState.username) || "";
            const prevAuth = Boolean(serverAuthState && serverAuthState.authenticated);
            await checkServerAuthStatus();
            if (!serverAuthState.authenticated) {
                if (prevAuth) {
                    clearInMemoryWorkspace();
                    applyTdCompanyBranding();
                    refreshAllViewsAfterSync();
                    showTdLoginScreen("login");
                }
                return;
            }
            const nextCid = (serverAuthState.company && serverAuthState.company.id) || 0;
            if (!prevAuth || (prevCid && nextCid && prevCid !== nextCid)) {
                loadScopedLocalWorkspace(serverAuthState.company);
                hideTdLoginScreen();
            } else if (prevUser !== (serverAuthState.username || "")) {
                applyTdCompanyBranding();
            }
            if (hasRemoteSync(getCloudConfig())) {
                await syncWithCloud({ pushLocal: false });
            }
        } catch (_) {}
    }, 180);
}

function getCloudConfig() {
    const defaults = getSingleCompanyDefaults();
    // Always prioritize Python backend when hosted with Web Quản trị so both apps share one database per company
    if (defaults.usePythonBackend) {
        return { mode: "python", endpoint: getPythonApiBase(), workspace: defaults.workspace };
    }
    let savedEndpoint = "";
    try {
        const saved = JSON.parse(localStorage.getItem(CLOUD_CFG_KEY) || "{}");
        if (saved && typeof saved.endpoint === "string") {
            savedEndpoint = saved.endpoint.trim().replace(/\/+$/, "");
        }
    } catch (_) {}

    if (savedEndpoint) {
        return { mode: "firebase", endpoint: savedEndpoint, workspace: defaults.workspace };
    }
    if (defaults.endpoint) {
        return { mode: "firebase", endpoint: defaults.endpoint, workspace: defaults.workspace };
    }
    return { mode: "local", endpoint: "", workspace: defaults.workspace };
}

function hasRemoteSync(cfg) {
    if (!cfg) return false;
    return cfg.mode === "python" || (cfg.mode === "firebase" && Boolean(cfg.endpoint));
}

function saveCloudConfig(cfg) {
    localStorage.setItem(CLOUD_CFG_KEY, JSON.stringify({ endpoint: String((cfg && cfg.endpoint) || "").trim() }));
}

function setSyncStatus(state, text) {
    const dot = document.getElementById("sync-dot");
    const lbl = document.getElementById("sync-status-text");
    if (!dot || !lbl) return;
    dot.className = "sync-dot" + (state ? " " + state : "");
    lbl.textContent = text;
}

function buildFirebaseUrl(cfg, pathSuffix) {
    return `${cfg.endpoint}/tuyen_dung_backups/${encodeURIComponent(cfg.workspace)}/${pathSuffix}`;
}

function getLocalWorkspaceState() {
    return {
        data: JSON.parse(JSON.stringify(candidatesList)),
        customBank: {
            roles: JSON.parse(JSON.stringify(customRoles)),
            questions: JSON.parse(JSON.stringify(customQuestions)),
            tests: JSON.parse(JSON.stringify(customTests)),
            overrides: JSON.parse(JSON.stringify(builtinOverrides))
        },
        deletedIds: SyncPin.pruneDeletedMap(deletedIds, SEVEN_DAYS_MS)
    };
}

function applyMergedWorkspaceState(merged) {
    customRoles = ((merged.customBank && merged.customBank.roles) || []).map(migrateCustomRole);
    customQuestions = ((merged.customBank && merged.customBank.questions) || []).map(migrateCustomEntity);
    customTests = ((merged.customBank && merged.customBank.tests) || []).map(migrateCustomEntity);
    const ov = (merged.customBank && merged.customBank.overrides) || {};
    builtinOverrides = {
        roles: Array.isArray(ov.roles) ? ov.roles : [],
        questions: Array.isArray(ov.questions) ? ov.questions : [],
        tests: Array.isArray(ov.tests) ? ov.tests : []
    };
    candidatesList = (merged.data || []).map(migrateCandidateRecord);
    deletedIds = merged.deletedIds || {};
    saveAllLocalOnly();
}

async function pruneOldCloudSnapshots(cfg) {
    if (hasPrunedCloudOnce || cfg.mode !== "firebase") return;
    hasPrunedCloudOnce = true;
    try {
        const res = await fetch(buildFirebaseUrl(cfg, "snapshots.json"));
        if (!res.ok) return;
        const allSnaps = await res.json();
        if (!allSnaps || typeof allSnaps !== "object") return;
        const cutoff = Date.now() - SEVEN_DAYS_MS;
        for (const [key, val] of Object.entries(allSnaps)) {
            const ts = Number((val && val.timestamp) || key.replace("snap_", "") || 0);
            if (ts > 0 && ts < cutoff) {
                fetch(buildFirebaseUrl(cfg, `snapshots/${key}.json`), { method: "DELETE" }).catch(() => {});
            }
        }
    } catch (_) {}
}

async function syncWithPythonBackend({ pushLocal = true, createCloudSnapshot = false, snapshotLabel = "Tự động sao lưu" } = {}, cfg) {
    const base = cfg.endpoint;
    const lastSyncTs = Number(localStorage.getItem(LAST_SYNC_TS_KEY) || 0);
    const localState = getLocalWorkspaceState();
    const useForceRestore = nextSyncForceRestore;

    if (!pushLocal && !useForceRestore) {
        const res = await fetch(`${base}/api/tuyen-dung/workspace`, {
            credentials: "same-origin",
            cache: "no-store",
        });
        if (!res.ok) {
            if (res.status === 401) {
                serverAuthState.authenticated = false;
                showTdLoginScreen();
            }
            setSyncStatus("err", `Lỗi SQLite Python (${res.status})`);
            return { ok: false, reason: `Backend Python báo lỗi HTTP ${res.status}.` };
        }
        const remotePlain = await res.json();
        const remoteState = {
            data: Array.isArray(remotePlain.data) ? remotePlain.data : [],
            customBank: remotePlain.customBank || {},
            deletedIds: remotePlain.deletedIds || {}
        };

        let conflicts = 0;
        if (hasUnsavedCloudChanges) {
            const mergedRes = SyncPin.mergeWorkspaces(localState, remoteState, lastSyncTs, SEVEN_DAYS_MS);
            applyMergedWorkspaceState(mergedRes);
            conflicts = mergedRes.conflicts || 0;
            return syncWithPythonBackend({ pushLocal: true, createCloudSnapshot: false, snapshotLabel: "Đồng bộ dữ liệu cục bộ" }, cfg);
        } else {
            // Authoritative pull from shared Python DB so edits/deletions/resets from Web Quản trị sync cleanly
            applyMergedWorkspaceState(remoteState);
        }

        const nowTs = Number(remotePlain.timestamp || Date.now());
        hasUnsavedCloudChanges = false;
        localStorage.setItem(LAST_SYNC_TS_KEY, String(nowTs));
        const timeLabel = new Date().toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
        setSyncStatus("ok", `Đã đồng bộ ${timeLabel}`);
        refreshAllViewsAfterSync();
        if (conflicts > 0) {
            notify(`Đã gộp dữ liệu (${conflicts} hồ sơ trùng sửa, giữ bản mới nhất).`, "warn");
        }
        return { ok: true };
    }

    const res = await fetch(`${base}/api/tuyen-dung/sync`, {
        method: "POST",
        credentials: "same-origin",
        cache: "no-store",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            ...localState,
            lastSyncTs,
            createSnapshot: Boolean(createCloudSnapshot),
            snapshotLabel: snapshotLabel || "Tự động sao lưu",
            device: getDeviceShortLabel(),
            forceRestore: Boolean(useForceRestore)
        })
    });
    if (!res.ok) {
        if (res.status === 401) {
            serverAuthState.authenticated = false;
            showTdLoginScreen();
        }
        setSyncStatus("err", "Không ghi được SQLite");
        return { ok: false, reason: `Backend Python từ chối ghi dữ liệu (HTTP ${res.status}).` };
    }
    const result = await res.json();
    nextSyncForceRestore = false;
    applyMergedWorkspaceState({
        data: result.data || [],
        customBank: result.customBank || {},
        deletedIds: result.deletedIds || {}
    });

    const nowTs = Number(result.timestamp || Date.now());
    hasUnsavedCloudChanges = false;
    localStorage.setItem(LAST_SYNC_TS_KEY, String(nowTs));
    const timeLabel = new Date().toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
    setSyncStatus("ok", `Đã đồng bộ ${timeLabel}`);
    refreshAllViewsAfterSync();
    notifyHrCrossTabSync("candidates_changed");

    if (result.conflicts > 0) {
        notify(`Đã gộp dữ liệu (${result.conflicts} hồ sơ trùng sửa, giữ bản mới nhất).`, "warn");
    }
    return { ok: true };
}

async function syncWithCloud({ pushLocal = true, createCloudSnapshot = false, snapshotLabel = "Tự động sao lưu" } = {}) {
    const cfg = getCloudConfig();
    if (!hasRemoteSync(cfg)) {
        setSyncStatus("", "Lưu cục bộ");
        return { ok: false, reason: "Chưa cấu hình kho đồng bộ" };
    }
    if (isSyncInFlight) {
        if (pushLocal) {
            pendingCloudSync = {
                pushLocal: true,
                createCloudSnapshot: Boolean(createCloudSnapshot || (pendingCloudSync && pendingCloudSync.createCloudSnapshot)),
                snapshotLabel: snapshotLabel || (pendingCloudSync && pendingCloudSync.snapshotLabel) || "Tự động sao lưu",
            };
        } else if (!pendingCloudSync) {
            pendingCloudSync = { pushLocal: false, createCloudSnapshot: false, snapshotLabel };
        }
        return { ok: true, queued: true };
    }

    isSyncInFlight = true;
    setSyncStatus("warn", cfg.mode === "python" ? "Đang đồng bộ..." : "Đang sao lưu...");

    try {
        if (cfg.mode === "python") {
            return await syncWithPythonBackend({ pushLocal, createCloudSnapshot, snapshotLabel }, cfg);
        }

        const latestUrl = buildFirebaseUrl(cfg, "latest.json");
        const res = await fetch(latestUrl);
        if (!res.ok) {
            setSyncStatus("err", "Lỗi kết nối Cloud");
            return { ok: false, reason: `Cloud từ chối truy cập (HTTP ${res.status})` };
        }

        const remotePlain = await res.json();
        const lastSyncTs = Number(localStorage.getItem(LAST_SYNC_TS_KEY) || 0);
        let merged = getLocalWorkspaceState();
        let conflicts = 0;

        if (!nextSyncForceRestore && remotePlain && Array.isArray(remotePlain.data)) {
            const fallbackTs = Number(remotePlain.timestamp || 0);
            const normalizedRemote = {
                ...remotePlain,
                data: remotePlain.data.map(x => ({ ...x, updatedAtTs: Number(x.updatedAtTs || fallbackTs) })),
                customBank: {
                    roles: ((remotePlain.customBank && remotePlain.customBank.roles) || []).map(x => ({ ...x, id: x.id || x.key, updatedAtTs: Number(x.updatedAtTs || fallbackTs) })),
                    questions: ((remotePlain.customBank && remotePlain.customBank.questions) || []).map(x => ({ ...x, updatedAtTs: Number(x.updatedAtTs || fallbackTs) })),
                    tests: ((remotePlain.customBank && remotePlain.customBank.tests) || []).map(x => ({ ...x, updatedAtTs: Number(x.updatedAtTs || fallbackTs) })),
                    overrides: (remotePlain.customBank && remotePlain.customBank.overrides) || {}
                }
            };
            const mergeRes = SyncPin.mergeWorkspaces(merged, normalizedRemote, lastSyncTs, SEVEN_DAYS_MS);
            merged = {
                data: mergeRes.data,
                customBank: mergeRes.customBank,
                deletedIds: mergeRes.deletedIds
            };
            conflicts = mergeRes.conflicts;
            if (conflicts > 0) saveLocalSnapshot("Dự phòng trước khi gộp xung đột");
        }

        applyMergedWorkspaceState(merged);

        if (pushLocal) {
            const nowTs = Date.now();
            const payload = {
                timestamp: nowTs,
                savedAt: formatDateTime(nowTs),
                device: getDeviceShortLabel(),
                label: snapshotLabel,
                count: candidatesList.length,
                ...merged
            };

            const putRes = await fetch(latestUrl, {
                method: "PUT",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            });
            if (!putRes.ok) {
                setSyncStatus("err", "Không ghi được Cloud");
                return { ok: false, reason: "Kho lưu trữ từ chối ghi dữ liệu." };
            }
            nextSyncForceRestore = false;

            if (createCloudSnapshot) {
                fetch(buildFirebaseUrl(cfg, `snapshots/snap_${nowTs}.json`), {
                    method: "PUT",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                }).catch(() => {});
                pruneOldCloudSnapshots(cfg);
            }

            hasUnsavedCloudChanges = false;
            localStorage.setItem(LAST_SYNC_TS_KEY, String(nowTs));
        }

        const timeLabel = new Date().toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
        setSyncStatus("ok", `Tự động sao lưu ${timeLabel}`);
        refreshAllViewsAfterSync();

        if (conflicts > 0) {
            notify(`Đã gộp dữ liệu (${conflicts} hồ sơ trùng sửa, giữ bản mới nhất).`, "warn");
        }
        return { ok: true };
    } catch (err) {
        setSyncStatus("warn", "Lưu cục bộ (Offline)");
        return { ok: false, reason: cfg.mode === "python" ? "Chưa kết nối được Backend Python (hãy chạy run.sh / uvicorn)." : "Không có mạng hoặc không kết nối được tới kho sao lưu." };
    } finally {
        isSyncInFlight = false;
        if (pendingCloudSync) {
            const nextOpts = pendingCloudSync;
            pendingCloudSync = null;
            setTimeout(() => syncWithCloud(nextOpts), 50);
        }
    }
}

function flushCloudKeepaliveIfDirty() {
    if (!hasUnsavedCloudChanges) return;
    const cfg = getCloudConfig();
    if (!hasRemoteSync(cfg)) return;
    const nowTs = Date.now();
    const localState = getLocalWorkspaceState();
    try {
        if (cfg.mode === "python") {
            fetch(`${cfg.endpoint}/api/tuyen-dung/sync`, {
                method: "POST",
                credentials: "same-origin",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    ...localState,
                    lastSyncTs: Number(localStorage.getItem(LAST_SYNC_TS_KEY) || 0),
                    createSnapshot: false,
                    snapshotLabel: "Tự động sao lưu khi rời trang",
                    device: getDeviceShortLabel(),
                    forceRestore: Boolean(nextSyncForceRestore)
                }),
                keepalive: true
            }).catch(() => {});
            notifyHrCrossTabSync("candidates_changed");
        } else {
            const payload = {
                timestamp: nowTs,
                savedAt: formatDateTime(nowTs),
                device: getDeviceShortLabel(),
                label: "Tự động sao lưu khi rời trang",
                count: candidatesList.length,
                ...localState
            };
            fetch(buildFirebaseUrl(cfg, "latest.json"), {
                method: "PUT",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
                keepalive: true
            }).catch(() => {});
        }
        hasUnsavedCloudChanges = false;
    } catch (_) {}
}

async function fetchCloudSnapshots() {
    const cfg = getCloudConfig();
    if (!hasRemoteSync(cfg)) {
        return { ok: false, items: [], reason: "Chưa cấu hình kho sao lưu." };
    }
    try {
        if (cfg.mode === "python") {
            const res = await fetch(`${cfg.endpoint}/api/tuyen-dung/snapshots`, { credentials: "same-origin", cache: "no-store" });
            if (!res.ok) {
                return { ok: false, items: [], reason: `Backend Python báo lỗi HTTP ${res.status}.` };
            }
            const json = await res.json();
            const valid = filterWithinSevenDays(Array.isArray(json.items) ? json.items : [])
                .sort((a, b) => Number(b.timestamp) - Number(a.timestamp));
            return { ok: true, items: valid, mode: "python", reason: "" };
        }

        const res = await fetch(buildFirebaseUrl(cfg, "snapshots.json"));
        if (!res.ok) {
            return { ok: false, items: [], reason: `Kho lưu trữ từ chối truy cập (HTTP ${res.status}).` };
        }
        const rawObj = await res.json();
        if (!rawObj || typeof rawObj !== "object") {
            return { ok: true, items: [], mode: "firebase", reason: "" };
        }
        const valid = filterWithinSevenDays(Object.values(rawObj))
            .sort((a, b) => Number(b.timestamp) - Number(a.timestamp));
        return { ok: true, items: valid, mode: "firebase", reason: "" };
    } catch (_) {
        return { ok: false, items: [], reason: "Đang ngoại tuyến — hiển thị các bản lưu cục bộ." };
    }
}

/* =====================================================================
   LƯU TRỮ CỤC BỘ & SAO LƯU 7 NGÀY
   ===================================================================== */
function migrateCustomRole(r) {
    const now = Date.now();
    return { ...r, id: r.id || r.key, updatedAtTs: Number(r.updatedAtTs || now), isCustom: true };
}

function migrateCustomEntity(item) {
    return { ...item, updatedAtTs: Number(item.updatedAtTs || Date.now()), isCustom: true };
}

function migrateCandidateRecord(c) {
    const allProfiles = getAllRoleProfiles();
    let roleKey = c.roleKey;
    if (!roleKey || (roleKey !== "UNMAPPED" && !allProfiles.some(r => r.key === roleKey))) {
        roleKey = resolvePositionMapping(c.position).roleKey;
    }
    return {
        ...c,
        roleKey,
        scores: c.scores || { attitude: "", test: "", exp: "", fit: "" },
        totalScore: c.totalScore ?? "",
        testEvaluations: c.testEvaluations || {},
        questionNotes: c.questionNotes || {},
        rjpDone: Boolean(c.rjpDone),
        refSummary: c.refSummary || "",
        reason: c.reason || "",
        updatedAtTs: Number(c.updatedAtTs || Date.now()),
        updatedAt: c.updatedAt || formatDateTime(c.updatedAtTs)
    };
}

function saveAllLocalOnly() {
    try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(candidatesList));
        localStorage.setItem(CUSTOM_BANK_KEY, JSON.stringify({
            roles: customRoles,
            questions: customQuestions,
            tests: customTests,
            overrides: builtinOverrides
        }));
        localStorage.setItem(DELETED_MAP_KEY, JSON.stringify(
            SyncPin.pruneDeletedMap(deletedIds, SEVEN_DAYS_MS)
        ));
    } catch (_) {
        notify("Bộ nhớ trình duyệt gần đầy, hãy xóa bớt dữ liệu cũ hoặc đồng bộ lên Cloud.", "warn");
    }
    refreshCandidateCounter();
    schedulePushCandidatesToHrBridge();
}

let hrBridgeTimer = null;
function schedulePushCandidatesToHrBridge() {
    if (getCloudConfig().mode === "python") return;
    clearTimeout(hrBridgeTimer);
    hrBridgeTimer = setTimeout(() => {
        try {
            const cfg = typeof APP_CONFIG !== "undefined" && APP_CONFIG ? APP_CONFIG : {};
            const base = (window.location.pathname.startsWith("/tuyen-dung") && window.location.origin.startsWith("http"))
                ? ""
                : String(cfg.hrEndpoint || "http://127.0.0.1:8090").replace(/\/+$/, "");
            if (!base && !window.location.origin.startsWith("http")) return;
            fetch(`${base}/api/recruitment/bridge-sync`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ candidates: candidatesList, source: "he-thong-tuyen-dung" })
            }).catch(() => {});
        } catch (_) {}
    }, 450);
}

function saveLocalSnapshot(label = "Tự động sao lưu") {
    const nowTs = Date.now();
    const snap = {
        timestamp: nowTs,
        savedAt: formatDateTime(nowTs),
        device: getDeviceShortLabel(),
        label,
        count: candidatesList.length,
        ...getLocalWorkspaceState()
    };
    try {
        const raw = localStorage.getItem(SNAPSHOTS_KEY);
        const existing = filterWithinSevenDays(raw ? JSON.parse(raw) : []);
        existing.unshift(snap);
        if (existing.length > 30) existing.length = 30;
        localStorage.setItem(SNAPSHOTS_KEY, JSON.stringify(existing));
    } catch (_) {}
}

function persistData(recordSnapshot = true, snapshotLabel = "Tự động sao lưu") {
    saveAllLocalOnly();
    hasUnsavedCloudChanges = true;
    const cfg = getCloudConfig();
    const remoteEnabled = hasRemoteSync(cfg);

    if (recordSnapshot) {
        saveLocalSnapshot(snapshotLabel);
        if (remoteEnabled) {
            clearTimeout(cloudSyncTimer);
            cloudSyncTimer = setTimeout(() => {
                syncWithCloud({ pushLocal: true, createCloudSnapshot: true, snapshotLabel });
            }, 450);
        } else {
            const t = new Date().toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
            setSyncStatus("ok", `Đã lưu cục bộ ${t}`);
        }
    } else if (remoteEnabled) {
        clearTimeout(cloudSyncTimer);
        cloudSyncTimer = setTimeout(() => {
            syncWithCloud({ pushLocal: true, createCloudSnapshot: false, snapshotLabel: "Tự động lưu nháp" });
        }, 1200);
    } else {
        setSyncStatus("", "Đã lưu nháp cục bộ");
    }
}

function migrateLegacyStorageIfNeeded() {
    try {
        if (!localStorage.getItem(STORAGE_KEY)) {
            const prev = localStorage.getItem(BASE_STORAGE_KEY) || localStorage.getItem(LEGACY_STORAGE_KEY);
            if (prev) {
                const parsed = JSON.parse(prev);
                if (Array.isArray(parsed) && parsed.length > 0) localStorage.setItem(STORAGE_KEY, JSON.stringify(parsed));
            }
        }
        if (!localStorage.getItem(CUSTOM_BANK_KEY)) {
            const prevB = localStorage.getItem(BASE_CUSTOM_BANK_KEY) || localStorage.getItem(LEGACY_CUSTOM_BANK_KEY);
            if (prevB) localStorage.setItem(CUSTOM_BANK_KEY, prevB);
        }
    } catch (_) {}
}

/* =====================================================================
   ĐĂNG NHẬP / ĐĂNG KÝ CÔNG TY (DÙNG CHUNG WEB NHÂN SỰ & TUYỂN DỤNG)
   ===================================================================== */
async function checkServerAuthStatus() {
    if (window.location.protocol === "file:") {
        serverAuthState = { authenticated: true, username: "local", source: "local", company: null };
        return serverAuthState;
    }
    try {
        const res = await fetch("/api/auth/status", { credentials: "same-origin" });
        if (res.ok) {
            const data = await res.json();
            serverAuthState = {
                authenticated: Boolean(data.authenticated),
                username: data.username || "",
                source: data.source || "default",
                company: data.company || null,
            };
        } else {
            serverAuthState = { authenticated: false, username: "", source: "default", company: null };
        }
    } catch (_) {
        serverAuthState = { authenticated: false, username: "", source: "default", company: null };
    }
    return serverAuthState;
}

function switchTdAuthTab(mode, opts = {}) {
    const isReg = mode === "register";
    const loginForm = document.getElementById("unlock-form");
    const regForm = document.getElementById("td-register-form");
    const tabLogin = document.getElementById("td-tab-login");
    const tabReg = document.getElementById("td-tab-register");
    const titleEl = document.getElementById("lock-screen-title");
    const subEl = document.getElementById("lock-screen-sub");
    const noticeEl = document.getElementById("td-login-notice");
    if (loginForm) loginForm.classList.toggle("hidden", isReg);
    if (regForm) regForm.classList.toggle("hidden", !isReg);
    if (tabLogin) {
        tabLogin.style.background = isReg ? "transparent" : "#fff";
        tabLogin.style.color = isReg ? "#64748b" : "#0f172a";
        tabLogin.style.boxShadow = isReg ? "none" : "0 1px 3px rgba(15,23,42,.08)";
    }
    if (tabReg) {
        tabReg.style.background = isReg ? "#fff" : "transparent";
        tabReg.style.color = isReg ? "#0f172a" : "#64748b";
        tabReg.style.boxShadow = isReg ? "0 1px 3px rgba(15,23,42,.08)" : "none";
    }
    if (titleEl) titleEl.textContent = isReg ? "Đăng ký công ty" : "Đăng nhập";
    if (subEl) subEl.textContent = isReg
        ? "Mỗi công ty có một kho dữ liệu tuyển dụng & nhân sự riêng biệt hoàn toàn."
        : "Nhập tên công ty và mật khẩu để vào kho tuyển dụng riêng của bạn.";
    if (noticeEl) {
        if (!isReg && opts.notice) {
            noticeEl.textContent = opts.notice;
            noticeEl.classList.remove("hidden");
        } else {
            noticeEl.textContent = "";
            noticeEl.classList.add("hidden");
        }
    }
    setTimeout(() => {
        const inp = opts.focusPass
            ? document.getElementById("login-password-input")
            : document.getElementById(isReg ? "td-reg-user" : "login-username-input");
        if (inp) inp.focus();
    }, 50);
}

function showTdLoginScreen(mode = "login") {
    const scr = document.getElementById("lock-screen");
    const passInp = document.getElementById("login-password-input");
    const errEl = document.getElementById("unlock-error-msg");
    const regErr = document.getElementById("td-reg-error-msg");
    if (errEl) { errEl.textContent = ""; errEl.classList.add("hidden"); }
    if (regErr) { regErr.textContent = ""; regErr.classList.add("hidden"); }
    if (passInp) passInp.value = "";
    if (scr) scr.classList.remove("hidden");
    switchTdAuthTab(mode);
}

function hideTdLoginScreen() {
    const scr = document.getElementById("lock-screen");
    if (scr) scr.classList.add("hidden");
}

async function handleTdLoginSubmit(e) {
    e.preventDefault();
    const userInp = document.getElementById("login-username-input");
    const passInp = document.getElementById("login-password-input");
    const errEl = document.getElementById("unlock-error-msg");
    const btn = document.getElementById("btn-td-login");
    const username = userInp ? userInp.value.trim() : "";
    const password = passInp ? passInp.value : "";
    if (errEl) {
        errEl.textContent = "";
        errEl.classList.add("hidden");
    }
    if (btn) {
        btn.disabled = true;
        btn.textContent = "Đang đăng nhập...";
    }
    try {
        const res = await fetch("/api/auth/login", {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, password }),
        });
        if (!res.ok) {
            const errJson = await res.json().catch(() => ({}));
            if (errEl) {
                errEl.textContent = errJson.detail || "Tài khoản hoặc mật khẩu không chính xác.";
                errEl.classList.remove("hidden");
            }
            return;
        }
        const data = await res.json();
        serverAuthState = {
            authenticated: true,
            username: data.username || "",
            source: data.source || "default",
            company: data.company || null,
        };
        if (passInp) passInp.value = "";
        loadScopedLocalWorkspace(serverAuthState.company);
        hideTdLoginScreen();
        notifyHrCrossTabSync("auth_changed");
        notify(`Đăng nhập thành công (${(data.company && (data.company.short_name || data.company.name)) || data.username}).`);
        if (hasRemoteSync(getCloudConfig())) {
            await syncWithCloud({ pushLocal: false });
        } else {
            refreshAllViewsAfterSync();
        }
    } catch (_) {
        if (errEl) {
            errEl.textContent = "Không kết nối được máy chủ để đăng nhập.";
            errEl.classList.remove("hidden");
        }
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.textContent = "Đăng nhập";
        }
    }
}

async function handleTdRegisterSubmit(e) {
    e.preventDefault();
    const userInp = document.getElementById("td-reg-user");
    const passInp = document.getElementById("td-reg-pass");
    const pass2Inp = document.getElementById("td-reg-pass2");
    const errEl = document.getElementById("td-reg-error-msg");
    const btn = document.getElementById("btn-td-register");

    const companyName = (userInp ? userInp.value : "").trim();
    const password = passInp ? passInp.value : "";
    const password2 = pass2Inp ? pass2Inp.value : "";

    if (errEl) { errEl.textContent = ""; errEl.classList.add("hidden"); }
    if (password !== password2) {
        if (errEl) { errEl.textContent = "Hai lần nhập mật khẩu không khớp."; errEl.classList.remove("hidden"); }
        return;
    }
    if (btn) { btn.disabled = true; btn.textContent = "Đang đăng ký..."; }
    try {
        const res = await fetch("/api/auth/register", {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ company_name: companyName, username: companyName, password, auto_login: false }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
            if (errEl) {
                errEl.textContent = data.detail || "Không đăng ký được công ty mới.";
                errEl.classList.remove("hidden");
            }
            return;
        }
        if (e.target) e.target.reset();
        const loginUserInp = document.getElementById("login-username-input");
        const loginPassInp = document.getElementById("login-password-input");
        if (loginUserInp) loginUserInp.value = data.username || companyName;
        if (loginPassInp) loginPassInp.value = "";
        switchTdAuthTab("login", {
            notice: `Đăng ký "${data.username || companyName}" thành công! Hãy nhập mật khẩu để đăng nhập.`,
            focusPass: true,
        });
        notify("Đăng ký thành công! Vui lòng đăng nhập.");
    } catch (_) {
        if (errEl) {
            errEl.textContent = "Không kết nối được máy chủ.";
            errEl.classList.remove("hidden");
        }
    } finally {
        if (btn) { btn.disabled = false; btn.textContent = "Đăng ký công ty"; }
    }
}

async function handleTdLogout() {
    try {
        await fetch("/api/auth/logout", { method: "POST", credentials: "same-origin" });
    } catch (_) {}
    serverAuthState = { authenticated: false, username: "", source: "default", company: null };
    clearInMemoryWorkspace();
    applyTdCompanyBranding();
    notifyHrCrossTabSync("auth_changed");
    refreshAllViewsAfterSync();
    showTdLoginScreen("login");
    notify("Đã đăng xuất.");
}

/* =====================================================================
   ĐIỀU KHIỂN MODAL & XÁC NHẬN AN TOÀN
   ===================================================================== */
function openModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.remove("hidden");
}

function closeModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.add("hidden");
}

function askConfirm(title, message, onConfirm) {
    document.getElementById("confirm-modal-title").textContent = title;
    document.getElementById("confirm-modal-msg").textContent = message;
    confirmCallback = onConfirm;
    openModal("confirm-modal");
}

/* =====================================================================
   CHUYỂN TAB & RENDER CẨM NANG CHƯƠNG 1-2
   ===================================================================== */
let currentTabId = "tab-process";
const tabDirtyState = { "tab-process": true, "tab-bank": true, "tab-candidates": true, "tab-scoring": true };

function switchTab(tabId) {
    currentTabId = tabId;
    document.querySelectorAll(".tab-panel").forEach(sec => sec.classList.add("hidden"));
    const target = document.getElementById(tabId);
    if (target) target.classList.remove("hidden");
    document.querySelectorAll(".nav-tab").forEach(btn => {
        btn.classList.toggle("active", btn.getAttribute("data-tab") === tabId);
    });
    if (tabId === "tab-process" && tabDirtyState["tab-process"]) {
        renderProcessTab();
        tabDirtyState["tab-process"] = false;
    } else if (tabId === "tab-bank" && tabDirtyState["tab-bank"]) {
        renderQuestionsBank();
        renderTestsBank();
        tabDirtyState["tab-bank"] = false;
    } else if (tabId === "tab-candidates" && tabDirtyState["tab-candidates"]) {
        renderCandidatesList();
        tabDirtyState["tab-candidates"] = false;
    } else if (tabId === "tab-scoring") {
        populateEvalSelector();
        if (activeEvalCandidateId && candidatesList.some(c => c.id === activeEvalCandidateId)) {
            selectCandidateForEvaluation(activeEvalCandidateId);
        } else if (candidatesList.length > 0) {
            selectCandidateForEvaluation(candidatesList[0].id);
        }
        tabDirtyState["tab-scoring"] = false;
    }
}

function updateRoleCountStat() {
    const el = document.getElementById("stat-role-count");
    if (el) el.textContent = `${getAllRoleProfiles().length} Vị trí`;
}

function renderProcessTab() {
    document.getElementById("wrong-hire-list").innerHTML = WRONG_HIRE_LESSONS.map(item => `
        <div class="box-rose stack-xs">
            <div class="text-sm font-bold">${escapeHtml(item.title)}</div>
            <p class="text-xs">${escapeHtml(item.detail)}</p>
        </div>
    `).join("");

    document.getElementById("right-person-list").innerHTML = RIGHT_PERSON_PILLARS.map(item => `
        <div class="box-emerald stack-xs">
            <div class="text-sm font-bold">${escapeHtml(item.title)}</div>
            <p class="text-xs">${escapeHtml(item.detail)}</p>
        </div>
    `).join("");

    document.getElementById("process-steps-list").innerHTML = PROCESS_STEPS.map(s => `
        <div class="subcard stack-xs">
            <div><span class="tag tag-navy">${escapeHtml(s.stepLabel)} • ${escapeHtml(s.tag)}</span></div>
            <h4 class="h4-title">${escapeHtml(s.title)}</h4>
            <p class="text-xs text-muted">${escapeHtml(s.detail)}</p>
        </div>
    `).join("");

    document.getElementById("channels-tbody").innerHTML = RECRUITMENT_CHANNELS.map((c, idx) => `
        <tr>
            <td class="text-muted font-semibold" style="text-align:center;">${idx + 1}</td>
            <td class="font-bold text-navy">${escapeHtml(c.channel)}</td>
            <td>${escapeHtml(c.audience)}</td>
            <td class="text-muted">${escapeHtml(c.tips)}</td>
            <td style="background:var(--bg-page);font-style:italic;">${escapeHtml(c.example)}</td>
        </tr>
    `).join("");

    document.getElementById("three-gold-factors").innerHTML = THREE_GOLD_FACTORS.map(f => `
        <div class="subcard stack-xs text-xs">
            <div class="font-bold text-navy">${escapeHtml(f.label)}: <span style="color:var(--text-primary);font-weight:500;">${escapeHtml(f.method)}</span></div>
            <p class="text-muted">${escapeHtml(f.example)}</p>
        </div>
    `).join("");

    document.getElementById("optimize-steps-list").innerHTML = OPTIMIZE_STEPS.map(o => `
        <div class="subcard stack-xs text-xs">
            <div class="font-bold text-navy">${escapeHtml(o.step)}</div>
            <p class="text-muted">${escapeHtml(o.desc)}</p>
        </div>
    `).join("");

    renderPortraitsTable();
}

function renderPortraitsTable() {
    const dept = document.getElementById("portrait-dept-filter").value;
    const allProfiles = getAllRoleProfiles();
    const list = dept === "ALL" ? allProfiles : allProfiles.filter(r => r.dept === dept);
    const grid = document.getElementById("portraits-grid");

    if (list.length === 0) {
        grid.innerHTML = `<div class="subcard text-xs text-muted" style="grid-column:1 / -1;text-align:center;padding:2rem;">Chưa có vị trí đặc thù nào được thêm. Bấm nút <strong>+ Thêm vị trí đặc thù</strong> để tạo mới.</div>`;
        return;
    }

    grid.innerHTML = list.map(r => `
        <div class="subcard stack-xs text-xs">
            <div class="flex-between">
                <div class="flex-row-wrap">
                    <span class="tag tag-soft">${escapeHtml(r.deptName)}</span>
                    ${r.isCustom ? `<span class="tag tag-emerald">Vị trí tự thêm</span>` : ""}
                    ${r.isEditedBuiltin ? `<span class="tag tag-amber">Đã chỉnh sửa</span>` : ""}
                </div>
                <div class="flex-row-wrap">
                    <button type="button" data-action="edit-role" data-key="${escapeHtml(r.key)}" class="btn btn-white btn-sm">Sửa</button>
                    ${r.isEditedBuiltin ? `<button type="button" data-action="reset-role" data-key="${escapeHtml(r.key)}" class="btn btn-subtle btn-sm">Khôi phục gốc</button>` : ""}
                    ${r.isCustom ? `<button type="button" data-action="delete-role" data-key="${escapeHtml(r.key)}" class="btn btn-danger btn-sm">Xóa</button>` : ""}
                </div>
            </div>
            <h4 class="h4-title">${escapeHtml(r.label)}</h4>
            <div><span class="tag tag-amber">${escapeHtml(r.passRule)}</span></div>
            <p class="text-muted">${escapeHtml(r.summary)}</p>
            <ul>${(r.traits || []).map(t => `<li>${escapeHtml(t)}</li>`).join("")}</ul>
        </div>
    `).join("");
}

/* =====================================================================
   DROPDOWNS & NGÂN HÀNG CÂU HỎI / ĐỀ TEST
   ===================================================================== */
function populateRoleDropdowns() {
    const allProfiles = getAllRoleProfiles();
    const allTests = getAllPracticalTests();

    const qRoleSel = document.getElementById("q-role-select");
    const tRoleSel = document.getElementById("t-role-select");
    const overrideSel = document.getElementById("sheet-role-override");
    const editCandRoleSel = document.getElementById("edit-cand-rolekey");
    const custQRoleSel = document.getElementById("cust-q-role");
    const custTRoleSel = document.getElementById("cust-t-role");
    const posDatalist = document.getElementById("position-suggestions");

    const prevQ = qRoleSel ? qRoleSel.value : "ALL";
    const prevT = tRoleSel ? tRoleSel.value : "ALL";

    if (qRoleSel) qRoleSel.innerHTML = `<option value="ALL">Tất cả ${allProfiles.length} vị trí</option>`;
    if (tRoleSel) tRoleSel.innerHTML = `<option value="ALL">Tất cả vị trí có bài test</option>`;
    if (overrideSel) overrideSel.innerHTML = `<option value="UNMAPPED">-- Chưa khớp bộ đề chuẩn --</option>`;
    if (editCandRoleSel) editCandRoleSel.innerHTML = `<option value="UNMAPPED">-- Chưa khớp bộ đề chuẩn --</option>`;
    if (custQRoleSel) custQRoleSel.innerHTML = "";
    if (custTRoleSel) custTRoleSel.innerHTML = "";
    if (posDatalist) posDatalist.innerHTML = "";

    allProfiles.forEach(r => {
        const fullName = `${r.deptName} — ${r.label}${r.isCustom ? " [Tự thêm]" : ""}`;
        if (qRoleSel) {
            const opt = document.createElement("option");
            opt.value = r.key;
            opt.textContent = fullName;
            qRoleSel.appendChild(opt);
        }
        [overrideSel, editCandRoleSel].forEach(sel => {
            if (!sel) return;
            const opt = document.createElement("option");
            opt.value = r.key;
            opt.textContent = `${r.label} (${r.deptName})`;
            sel.appendChild(opt);
        });
        [custQRoleSel, custTRoleSel].forEach(sel => {
            if (!sel) return;
            const opt = document.createElement("option");
            opt.value = r.key;
            opt.textContent = fullName;
            sel.appendChild(opt);
        });
        if (posDatalist) {
            const opt = document.createElement("option");
            opt.value = r.label;
            posDatalist.appendChild(opt);
        }
        if (tRoleSel && allTests.some(t => t.roleKey === r.key)) {
            const opt = document.createElement("option");
            opt.value = r.key;
            opt.textContent = fullName;
            tRoleSel.appendChild(opt);
        }
    });

    if (qRoleSel && Array.from(qRoleSel.options).some(o => o.value === prevQ)) qRoleSel.value = prevQ;
    if (tRoleSel && Array.from(tRoleSel.options).some(o => o.value === prevT)) tRoleSel.value = prevT;
}

function switchBankSubtab(sub) {
    const isQ = sub === "questions";
    document.getElementById("bank-questions-container").classList.toggle("hidden", !isQ);
    document.getElementById("filter-questions-box").classList.toggle("hidden", !isQ);
    document.getElementById("bank-tests-container").classList.toggle("hidden", isQ);
    document.getElementById("filter-tests-box").classList.toggle("hidden", isQ);
    document.getElementById("subtab-btn-questions").classList.toggle("active", isQ);
    document.getElementById("subtab-btn-tests").classList.toggle("active", !isQ);
}

function renderQuestionsBank() {
    const kw = (document.getElementById("q-search-input").value || "").toLowerCase().trim();
    const roleFilter = document.getElementById("q-role-select").value;
    const roundFilter = document.getElementById("q-round-select").value;

    const allProfiles = getAllRoleProfiles();
    const filtered = getAllInterviewQuestions().filter(item => {
        const matchRole = roleFilter === "ALL" || item.roleKey === roleFilter;
        const matchRound = roundFilter === "ALL" || item.round === roundFilter;
        const matchKw = !kw
            || item.title.toLowerCase().includes(kw)
            || item.q.toLowerCase().includes(kw)
            || item.pass.toLowerCase().includes(kw)
            || item.fail.toLowerCase().includes(kw);
        return matchRole && matchRound && matchKw;
    });

    const container = document.getElementById("bank-questions-container");
    const hiddenQCount = (builtinOverrides.questions || []).filter(x => x && x.isHidden).length;
    const hiddenBanner = hiddenQCount > 0
        ? `<div class="box-amber flex-between text-xs"><span>Đang ẩn ${hiddenQCount} câu hỏi mặc định.</span><button type="button" data-action="unhide-all-q" class="btn btn-white btn-sm">Hiện lại tất cả</button></div>`
        : "";

    if (filtered.length === 0) {
        container.innerHTML = hiddenBanner + `<div class="card text-sm text-muted" style="text-align:center;padding:2rem;">Không có câu hỏi nào khớp với bộ lọc hiện tại.</div>`;
        return;
    }

    const grouped = {};
    filtered.forEach(item => {
        const role = allProfiles.find(r => r.key === item.roleKey);
        const groupName = role ? `${role.deptName} — ${role.label}` : item.roleKey;
        if (!grouped[groupName]) grouped[groupName] = [];
        grouped[groupName].push(item);
    });

    container.innerHTML = hiddenBanner + Object.entries(grouped).map(([groupTitle, list]) => `
        <div class="card stack-sm" style="padding:0;overflow:hidden;">
            <div class="flex-between" style="background:#fafafa;color:var(--text-primary);border-bottom:1px solid var(--border-hairline);padding:0.8rem 1.25rem;">
                <h3 class="text-sm font-bold">${escapeHtml(groupTitle)}</h3>
                <span class="text-xs text-muted">${list.length} câu</span>
            </div>
            <div>
                ${list.map((item, idx) => `
                    <div class="stack-xs" style="padding:1rem 1.25rem;border-top:1px solid var(--border-hairline);">
                        <div class="flex-between" style="align-items:flex-start;">
                            <div class="stack-xs" style="min-width:0;flex:1;">
                                <div class="flex-row-wrap text-xs">
                                    <span class="tag ${item.round === "PHONE" ? "tag-amber" : "tag-soft"}">${item.round === "PHONE" ? "Sơ bộ điện thoại" : "Phỏng vấn 1-1"}</span>
                                    ${item.isCustom ? `<span class="tag tag-emerald">Tự thêm</span>` : ""}
                                    ${item.isEditedBuiltin ? `<span class="tag tag-amber">Đã sửa</span>` : ""}
                                    <span class="font-bold">${idx + 1}. ${escapeHtml(item.title)}</span>
                                </div>
                                <p class="text-sm font-semibold">“${escapeHtml(item.q)}”</p>
                            </div>
                            <div class="flex-row-wrap">
                                <button type="button" data-action="copy-q" data-id="${escapeHtml(item.id)}" class="btn btn-white btn-sm">Sao chép</button>
                                <button type="button" data-action="edit-q" data-id="${escapeHtml(item.id)}" class="btn btn-subtle btn-sm">Sửa</button>
                                ${item.isEditedBuiltin ? `<button type="button" data-action="reset-q" data-id="${escapeHtml(item.id)}" class="btn btn-white btn-sm">Khôi phục gốc</button>` : ""}
                                <button type="button" data-action="delete-q" data-id="${escapeHtml(item.id)}" class="btn btn-danger btn-sm">Xóa</button>
                            </div>
                        </div>
                        <div class="grid grid-cols-1 md-grid-cols-2 text-xs">
                            <div class="box-emerald"><strong>Đạt:</strong> ${escapeHtml(item.pass)}</div>
                            <div class="box-rose"><strong>Không đạt:</strong> ${escapeHtml(item.fail)}</div>
                        </div>
                    </div>
                `).join("")}
            </div>
        </div>
    `).join("");
}

function renderTestsBank() {
    const kw = (document.getElementById("t-search-input").value || "").toLowerCase().trim();
    const roleFilter = document.getElementById("t-role-select").value;
    const allProfiles = getAllRoleProfiles();

    const list = getAllPracticalTests().filter(t => {
        const matchRole = roleFilter === "ALL" || t.roleKey === roleFilter;
        const matchKw = !kw || t.title.toLowerCase().includes(kw)
            || t.code.toLowerCase().includes(kw)
            || (t.data || []).join(" ").toLowerCase().includes(kw);
        return matchRole && matchKw;
    });

    const container = document.getElementById("bank-tests-container");
    const hiddenTCount = (builtinOverrides.tests || []).filter(x => x && x.isHidden).length;
    const hiddenTBanner = hiddenTCount > 0
        ? `<div class="box-amber flex-between text-xs" style="grid-column:1 / -1;"><span>Đang ẩn ${hiddenTCount} bài test mặc định.</span><button type="button" data-action="unhide-all-test" class="btn btn-white btn-sm">Hiện lại tất cả</button></div>`
        : "";

    if (list.length === 0) {
        container.innerHTML = hiddenTBanner + `<div class="card text-sm text-muted" style="grid-column:1 / -1;text-align:center;padding:2rem;">Không có bài kiểm tra năng lực nào khớp với bộ lọc hiện tại.</div>`;
        return;
    }

    container.innerHTML = hiddenTBanner + list.map(t => {
        const roleObj = allProfiles.find(r => r.key === t.roleKey);
        return `
            <div class="card stack-sm">
                <div class="flex-between" style="align-items:flex-start;">
                    <div>
                        <div class="flex-row-wrap" style="margin-bottom:0.35rem;">
                            <span class="tag tag-soft">${escapeHtml(t.code)}</span>
                            ${roleObj ? `<span class="tag tag-outline">${escapeHtml(roleObj.label)}</span>` : ""}
                            ${t.isCustom ? `<span class="tag tag-emerald">Tự thêm</span>` : ""}
                            ${t.isEditedBuiltin ? `<span class="tag tag-amber">Đã sửa</span>` : ""}
                        </div>
                        <h4 class="h4-title">${escapeHtml(t.title)}</h4>
                    </div>
                    <div class="flex-row-wrap">
                        <button type="button" data-action="copy-test" data-id="${escapeHtml(t.id)}" class="btn btn-primary btn-sm">Sao chép đề</button>
                        <button type="button" data-action="edit-test" data-id="${escapeHtml(t.id)}" class="btn btn-subtle btn-sm">Sửa</button>
                        ${t.isEditedBuiltin ? `<button type="button" data-action="reset-test" data-id="${escapeHtml(t.id)}" class="btn btn-white btn-sm">Khôi phục gốc</button>` : ""}
                        <button type="button" data-action="delete-test" data-id="${escapeHtml(t.id)}" class="btn btn-danger btn-sm">Xóa</button>
                    </div>
                </div>
                <div class="flex-row-wrap text-xs">
                    <span class="tag tag-amber">Thời gian: ${escapeHtml(t.duration)}</span>
                    <span class="tag tag-outline">Hình thức: ${escapeHtml(t.mode)}</span>
                </div>
                <div class="subcard text-xs stack-xs">
                    <div class="font-bold">Tình huống / Dữ liệu cung cấp</div>
                    <ul class="text-muted">${(t.data || []).map(d => `<li>${escapeHtml(d)}</li>`).join("")}</ul>
                </div>
                <div class="subcard text-xs stack-xs">
                    <div class="font-bold">Yêu cầu thực hiện</div>
                    <ul class="text-muted">${(t.tasks || []).map(tk => `<li>${escapeHtml(tk)}</li>`).join("")}</ul>
                </div>
                <div class="box-amber text-xs stack-xs">
                    <div class="font-bold">Tiêu chí chấm điểm &amp; Đánh giá</div>
                    <ul>${(t.evaluation || []).map(ev => `<li>${escapeHtml(ev)}</li>`).join("")}</ul>
                </div>
            </div>
        `;
    }).join("");
}

/* =====================================================================
   THÊM / CHỈNH SỬA VỊ TRÍ, CÂU HỎI, BÀI TEST
   ===================================================================== */
function switchBuilderMode(mode) {
    ["ROLE", "QUESTION", "TEST"].forEach(m => {
        document.getElementById(`builder-tab-${m}`).classList.toggle("active", m === mode);
        document.getElementById(`builder-form-${m}`).classList.toggle("hidden", m !== mode);
    });
}

function openCustomBuilderModal(mode = "QUESTION", preselectRoleKey = null, editItem = null) {
    populateRoleDropdowns();
    document.getElementById("builder-form-ROLE").reset();
    document.getElementById("builder-form-QUESTION").reset();
    document.getElementById("builder-form-TEST").reset();
    document.getElementById("cust-role-edit-key").value = "";
    document.getElementById("cust-q-edit-id").value = "";
    document.getElementById("cust-t-edit-id").value = "";

    document.getElementById("btn-submit-role").textContent = "Lưu vị trí";
    document.getElementById("btn-submit-question").textContent = "Lưu câu hỏi";
    document.getElementById("btn-submit-test").textContent = "Lưu bài test";

    switchBuilderMode(mode);

    if (editItem) {
        if (mode === "ROLE") {
            document.getElementById("cust-role-edit-key").value = editItem.key;
            document.getElementById("cust-role-label").value = editItem.label || "";
            document.getElementById("cust-role-dept").value = editItem.deptName || "";
            document.getElementById("cust-role-keywords").value = (editItem.keywords || []).join(", ");
            document.getElementById("cust-role-passrule").value = editItem.passRule || "";
            document.getElementById("cust-role-summary").value = editItem.summary || "";
            document.getElementById("cust-role-traits").value = (editItem.traits || []).join("\n");
            document.getElementById("btn-submit-role").textContent = "Cập nhật vị trí";
        } else if (mode === "QUESTION") {
            document.getElementById("cust-q-edit-id").value = editItem.id;
            document.getElementById("cust-q-role").value = editItem.roleKey;
            document.getElementById("cust-q-round").value = editItem.round || "DIRECT";
            document.getElementById("cust-q-title").value = editItem.title || "";
            document.getElementById("cust-q-text").value = editItem.q || "";
            document.getElementById("cust-q-pass").value = editItem.pass || "";
            document.getElementById("cust-q-fail").value = editItem.fail || "";
            document.getElementById("btn-submit-question").textContent = "Cập nhật câu hỏi";
        } else if (mode === "TEST") {
            document.getElementById("cust-t-edit-id").value = editItem.id;
            document.getElementById("cust-t-role").value = editItem.roleKey;
            document.getElementById("cust-t-code").value = editItem.code || "";
            document.getElementById("cust-t-title").value = editItem.title || "";
            document.getElementById("cust-t-duration").value = editItem.duration || "";
            document.getElementById("cust-t-mode").value = editItem.mode || "";
            document.getElementById("cust-t-data").value = (editItem.data || []).join("\n");
            document.getElementById("cust-t-tasks").value = (editItem.tasks || []).join("\n");
            document.getElementById("cust-t-eval").value = (editItem.evaluation || []).join("\n");
            document.getElementById("btn-submit-test").textContent = "Cập nhật bài test";
        }
    } else if (preselectRoleKey && preselectRoleKey !== "UNMAPPED") {
        const qSel = document.getElementById("cust-q-role");
        const tSel = document.getElementById("cust-t-role");
        if (qSel && Array.from(qSel.options).some(o => o.value === preselectRoleKey)) qSel.value = preselectRoleKey;
        if (tSel && Array.from(tSel.options).some(o => o.value === preselectRoleKey)) tSel.value = preselectRoleKey;
    }

    openModal("custom-builder-modal");
}

function handleSaveCustomRole(e) {
    e.preventDefault();
    const editKey = document.getElementById("cust-role-edit-key").value;
    const label = document.getElementById("cust-role-label").value.trim();
    const deptName = document.getElementById("cust-role-dept").value.trim() || "Vị trí đặc thù";
    const keywordsRaw = document.getElementById("cust-role-keywords").value.trim();
    const passRule = document.getElementById("cust-role-passrule").value.trim() || "Đạt tối thiểu 7/10 tiêu chí đánh giá";
    const summary = document.getElementById("cust-role-summary").value.trim() || `Tiêu chuẩn đánh giá dành cho vị trí ${label}.`;
    const traitsRaw = document.getElementById("cust-role-traits").value.trim();

    const traits = traitsRaw ? traitsRaw.split("\n").map(x => x.trim()).filter(Boolean) : [
        "Nắm vững quy trình và nghiệp vụ thực tế của vị trí.",
        "Thái độ chủ động, trung thực và chịu trách nhiệm với kết quả.",
        "Phối hợp hiệu quả với các bộ phận liên quan."
    ];
    const keywords = keywordsRaw ? keywordsRaw.split(",").map(k => k.trim()).filter(Boolean) : [];

    const nowTs = Date.now();
    if (editKey) {
        const idx = customRoles.findIndex(r => r.key === editKey);
        if (idx !== -1) {
            customRoles[idx] = {
                ...customRoles[idx],
                deptName, label, passRule, summary, traits,
                keywords: keywords.length ? keywords : [label.toLowerCase()],
                updatedAtTs: nowTs
            };
            persistData(true, `Cập nhật vị trí: ${label}`);
            refreshAllViewsAfterSync();
            closeModal("custom-builder-modal");
            notify(`Đã cập nhật vị trí "${label}".`);
            return;
        }
        if (BUILTIN_ROLE_PROFILES.some(r => r.key === editKey)) {
            upsertBuiltinOverride("roles", editKey, { deptName, label, passRule, summary, traits, keywords });
            persistData(true, `Sửa vị trí chuẩn: ${label}`);
            refreshAllViewsAfterSync();
            closeModal("custom-builder-modal");
            notify(`Đã cập nhật bộ đề vị trí "${label}".`);
            return;
        }
    }

    const key = "CUSTOM_ROLE_" + nowTs.toString(36).toUpperCase();
    customRoles.push({
        id: key, key, dept: "CUSTOM", deptName, label, passRule, summary, traits,
        keywords: keywords.length ? keywords : [label.toLowerCase()],
        testIds: [], isCustom: true, updatedAtTs: nowTs
    });

    persistData(true, `Thêm vị trí đặc thù: ${label}`);
    refreshAllViewsAfterSync();
    document.getElementById("builder-form-ROLE").reset();
    switchBuilderMode("QUESTION");
    document.getElementById("cust-q-role").value = key;
    document.getElementById("cust-t-role").value = key;
    notify(`Đã thêm vị trí "${label}". Bạn có thể thêm ngay câu hỏi hoặc bài test.`);
}

function handleSaveCustomQuestion(e) {
    e.preventDefault();
    const editId = document.getElementById("cust-q-edit-id").value;
    const roleKey = document.getElementById("cust-q-role").value;
    const round = document.getElementById("cust-q-round").value;
    const title = document.getElementById("cust-q-title").value.trim();
    const q = document.getElementById("cust-q-text").value.trim();
    const pass = document.getElementById("cust-q-pass").value.trim();
    const fail = document.getElementById("cust-q-fail").value.trim();
    const nowTs = Date.now();

    if (editId) {
        const idx = customQuestions.findIndex(item => item.id === editId);
        if (idx !== -1) {
            customQuestions[idx] = { ...customQuestions[idx], roleKey, round, title, q, pass, fail, updatedAtTs: nowTs };
            persistData(true, `Cập nhật câu hỏi: ${title}`);
            refreshAllViewsAfterSync();
            closeModal("custom-builder-modal");
            notify("Đã cập nhật câu hỏi phỏng vấn.");
            return;
        }
        if (BUILTIN_INTERVIEW_QUESTIONS.some(item => item.id === editId)) {
            upsertBuiltinOverride("questions", editId, { roleKey, round, title, q, pass, fail });
            persistData(true, `Sửa câu hỏi chuẩn: ${title}`);
            refreshAllViewsAfterSync();
            closeModal("custom-builder-modal");
            notify("Đã cập nhật câu hỏi phỏng vấn.");
            return;
        }
    }

    customQuestions.push({
        id: "CUST-Q-" + nowTs.toString(36).toUpperCase(),
        roleKey, round, title, q, pass, fail, isCustom: true, updatedAtTs: nowTs
    });
    persistData(true, `Thêm câu hỏi mới: ${title}`);
    refreshAllViewsAfterSync();
    closeModal("custom-builder-modal");
    notify("Đã thêm câu hỏi phỏng vấn mới.");
}

function handleSaveCustomTest(e) {
    e.preventDefault();
    const editId = document.getElementById("cust-t-edit-id").value;
    const roleKey = document.getElementById("cust-t-role").value;
    const code = document.getElementById("cust-t-code").value.trim() || ("Đề ĐT-" + (customTests.length + 1));
    const title = document.getElementById("cust-t-title").value.trim();
    const duration = document.getElementById("cust-t-duration").value.trim() || "30–45 phút";
    const mode = document.getElementById("cust-t-mode").value.trim() || "Thực hành trực tiếp / Nộp bài";
    const data = document.getElementById("cust-t-data").value.split("\n").map(x => x.trim()).filter(Boolean);
    const tasks = document.getElementById("cust-t-tasks").value.split("\n").map(x => x.trim()).filter(Boolean);
    const evalRaw = document.getElementById("cust-t-eval").value.split("\n").map(x => x.trim()).filter(Boolean);
    const evaluation = evalRaw.length > 0 ? evalRaw : [
        "9–10 điểm: Giải quyết xuất sắc, đề xuất khả thi và đúng trọng tâm.",
        "7–8 điểm: Đạt yêu cầu chuyên môn và tư duy xử lý hợp lý.",
        "Dưới 6 điểm: Thiếu giải pháp thực tế hoặc chưa nắm yêu cầu."
    ];
    const nowTs = Date.now();

    if (editId) {
        const idx = customTests.findIndex(item => item.id === editId);
        if (idx !== -1) {
            customTests[idx] = { ...customTests[idx], roleKey, code, title, duration, mode, data, tasks, evaluation, updatedAtTs: nowTs };
            persistData(true, `Cập nhật bài test: ${title}`);
            refreshAllViewsAfterSync();
            closeModal("custom-builder-modal");
            notify("Đã cập nhật bài kiểm tra năng lực.");
            return;
        }
        if (BUILTIN_PRACTICAL_TESTS.some(item => item.id === editId)) {
            upsertBuiltinOverride("tests", editId, { roleKey, code, title, duration, mode, data, tasks, evaluation });
            persistData(true, `Sửa bài test chuẩn: ${title}`);
            refreshAllViewsAfterSync();
            closeModal("custom-builder-modal");
            notify("Đã cập nhật bài kiểm tra năng lực.");
            return;
        }
    }

    customTests.push({
        id: "CUST-T-" + nowTs.toString(36).toUpperCase(),
        roleKey, code, title, duration, mode, data, tasks, evaluation, isCustom: true, updatedAtTs: nowTs
    });
    persistData(true, `Thêm bài test mới: ${title}`);
    refreshAllViewsAfterSync();
    closeModal("custom-builder-modal");
    notify("Đã thêm bài kiểm tra năng lực mới.");
}

/* =====================================================================
   THỐNG KÊ PHỄU TUYỂN DỤNG & DANH SÁCH ỨNG VIÊN
   ===================================================================== */
function renderFunnelStats() {
    const total = candidatesList.length;
    const countBy = st => candidatesList.filter(c => c.stage === st).length;
    const reviewing = countBy("Đang đánh giá") + countBy("Hẹn phỏng vấn");
    const passed = countBy("Trúng tuyển");
    const hold = countBy("Cân nhắc thêm");
    const failed = countBy("Không đạt") + countBy("Từ chối nhận việc") + countBy("Không đến phỏng vấn");
    const passRate = total > 0 ? Math.round((passed / total) * 100) : 0;

    const scored = candidatesList.map(c => parseFloat(c.totalScore)).filter(n => !Number.isNaN(n));
    const avgScore = scored.length > 0 ? (scored.reduce((a, b) => a + b, 0) / scored.length).toFixed(1) : "—";
    document.getElementById("avg-score-badge").textContent = `Điểm TB: ${avgScore}${scored.length > 0 ? "/100" : ""}`;

    document.getElementById("funnel-summary-grid").innerHTML = `
        <div class="stat-card"><div class="stat-val">${total}</div><div class="stat-lbl">Tổng hồ sơ</div></div>
        <div class="stat-card"><div class="stat-val">${reviewing}</div><div class="stat-lbl">Đang đánh giá</div></div>
        <div class="stat-card" style="background:var(--emerald-bg);border-color:var(--emerald-border);">
            <div class="stat-val" style="color:var(--emerald-text);">${passed} <span class="text-xs">(${passRate}%)</span></div>
            <div class="stat-lbl" style="color:var(--emerald-text);">Trúng tuyển</div>
        </div>
        <div class="stat-card"><div class="stat-val">${hold}</div><div class="stat-lbl">Cân nhắc thêm</div></div>
        <div class="stat-card" style="background:var(--rose-bg);border-color:var(--rose-border);">
            <div class="stat-val" style="color:var(--rose-text);">${failed}</div>
            <div class="stat-lbl" style="color:var(--rose-text);">Không đạt / Hủy / Vắng</div>
        </div>
    `;

    const byChannel = {};
    const byRole = {};
    const allProfiles = getAllRoleProfiles();

    candidatesList.forEach(c => {
        const ch = (c.channel || "").trim() || "Chưa ghi kênh";
        if (!byChannel[ch]) byChannel[ch] = { total: 0, passed: 0 };
        byChannel[ch].total++;
        if (c.stage === "Trúng tuyển") byChannel[ch].passed++;

        const p = allProfiles.find(r => r.key === c.roleKey);
        const rName = p ? p.label : "Chưa khớp bộ đề";
        if (!byRole[rName]) byRole[rName] = { total: 0, passed: 0 };
        byRole[rName].total++;
        if (c.stage === "Trúng tuyển") byRole[rName].passed++;
    });

    const renderGroupTable = (obj, colLabel) => {
        const rows = Object.entries(obj).sort((a, b) => b[1].total - a[1].total);
        if (rows.length === 0) return `<div class="text-xs text-muted" style="padding:0.75rem;">Chưa có dữ liệu.</div>`;
        return `
            <table class="data-table">
                <thead><tr><th style="width:44px;text-align:center;">STT</th><th>${escapeHtml(colLabel)}</th><th>Hồ sơ</th><th>Trúng tuyển</th><th>Tỷ lệ</th></tr></thead>
                <tbody>
                    ${rows.map(([k, v], idx) => `
                        <tr>
                            <td class="text-muted font-semibold" style="text-align:center;">${idx + 1}</td>
                            <td class="font-semibold">${escapeHtml(k)}</td>
                            <td>${v.total}</td>
                            <td class="font-bold" style="color:var(--emerald-text);">${v.passed}</td>
                            <td>${Math.round((v.passed / v.total) * 100)}%</td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>
        `;
    };

    document.getElementById("analytics-channel-table").innerHTML = renderGroupTable(byChannel, "Kênh");
    document.getElementById("analytics-role-table").innerHTML = renderGroupTable(byRole, "Bộ đề vị trí");
}

function getStageSelectClass(stage) {
    switch (stage) {
        case "Trúng tuyển":
        case "Đã nhận việc": return "stage-select stage-pass";
        case "Không đạt": return "stage-select stage-fail";
        case "Từ chối nhận việc":
        case "Không đến phỏng vấn": return "stage-select stage-warn";
        default: return "stage-select stage-neutral";
    }
}

function renderCandidatesList() {
    renderFunnelStats();
    const kw = (document.getElementById("cand-filter-text").value || "").toLowerCase().trim();
    const stageFilter = document.getElementById("cand-filter-stage").value;
    document.getElementById("btn-clear-all").classList.toggle("hidden", candidatesList.length === 0);

    let filtered = candidatesList.filter(c => {
        const matchStage = stageFilter === "ALL" || c.stage === stageFilter;
        const matchKw = !kw
            || (c.name || "").toLowerCase().includes(kw)
            || (c.phone || "").toLowerCase().includes(kw)
            || (c.email || "").toLowerCase().includes(kw)
            || (c.education || "").toLowerCase().includes(kw)
            || (c.experience || "").toLowerCase().includes(kw)
            || (c.position || "").toLowerCase().includes(kw)
            || (c.address || "").toLowerCase().includes(kw);
        return matchStage && matchKw;
    });

    const { sortBy, sortDir } = tableState;
    const mul = sortDir === "asc" ? 1 : -1;
    filtered.sort((a, b) => {
        if (sortBy === "totalScore") {
            const sa = a.totalScore === "" ? -1 : Number(a.totalScore);
            const sb = b.totalScore === "" ? -1 : Number(b.totalScore);
            return (sa - sb) * mul;
        }
        if (sortBy === "updatedAtTs") return ((Number(a.updatedAtTs) || 0) - (Number(b.updatedAtTs) || 0)) * mul;
        return String(a[sortBy] || "").localeCompare(String(b[sortBy] || ""), "vi") * mul;
    });

    const pageSizeVal = document.getElementById("cand-page-size").value;
    const pageSize = pageSizeVal === "ALL" ? Math.max(filtered.length, 1) : Number(pageSizeVal);
    const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
    if (tableState.page > totalPages) tableState.page = totalPages;
    const startIdx = (tableState.page - 1) * pageSize;
    const pageItems = filtered.slice(startIdx, startIdx + pageSize);

    const wrapper = document.getElementById("candidates-table-wrapper");
    const pagBar = document.getElementById("candidates-pagination");

    if (filtered.length === 0) {
        wrapper.innerHTML = `<div style="padding:2.5rem;text-align:center;" class="stack-xs"><p class="text-sm font-semibold">Chưa có ứng viên nào khớp điều kiện</p><p class="text-xs text-muted">Hãy bấm <strong>Nhập tệp Excel</strong> ở trên hoặc thêm ứng viên bằng biểu mẫu bên trái.</p></div>`;
        pagBar.innerHTML = "";
        return;
    }

    const sortIcon = col => tableState.sortBy === col ? (tableState.sortDir === "asc" ? " ▲" : " ▼") : "";

    wrapper.innerHTML = `
        <table class="data-table" style="min-width:1020px;">
            <thead>
                <tr>
                    <th style="width:44px;">STT</th>
                    <th class="sortable" data-sort="name">Họ tên${sortIcon("name")}</th>
                    <th>Năm sinh</th>
                    <th>Địa chỉ</th>
                    <th>SĐT</th>
                    <th>Email</th>
                    <th class="sortable" data-sort="position">Vị trí${sortIcon("position")}</th>
                    <th class="sortable" data-sort="stage">Giai đoạn${sortIcon("stage")}</th>
                    <th class="sortable" data-sort="totalScore">Điểm${sortIcon("totalScore")}</th>
                    <th style="text-align:right;width:215px;">Thao tác</th>
                </tr>
            </thead>
            <tbody>
                ${pageItems.map((c, idx) => `
                    <tr>
                        <td class="text-muted font-semibold">${startIdx + idx + 1}</td>
                        <td style="min-width:150px;">
                            <button type="button" data-action="open-eval" data-id="${escapeHtml(c.id)}" class="cand-name-btn">
                                ${escapeHtml(c.name)}
                            </button>
                            ${c.note ? `<div class="text-xxs text-muted">${escapeHtml(c.note)}</div>` : ""}
                        </td>
                        <td style="white-space:nowrap;">${escapeHtml(c.dob || "—")}</td>
                        <td style="min-width:165px;font-size:13px;color:var(--text-secondary);">${escapeHtml(c.address || "—")}</td>
                        <td style="white-space:nowrap;font-variant-numeric:tabular-nums;">${escapeHtml(c.phone || "—")}</td>
                        <td style="white-space:nowrap;font-size:13px;">${c.email ? `<a href="mailto:${escapeHtml(c.email)}" style="color:var(--text-secondary);text-decoration:none;">${escapeHtml(c.email)}</a>` : `<span class="text-muted">—</span>`}</td>
                        <td style="white-space:nowrap;">
                            <span class="font-semibold">${escapeHtml(c.position)}</span>
                            ${c.roleKey === "UNMAPPED" ? `<div class="text-xxs" style="color:#B45309;">Chưa khớp bộ đề</div>` : ""}
                        </td>
                        <td style="white-space:nowrap;">
                            <select data-action="stage-inline" data-id="${escapeHtml(c.id)}" class="${getStageSelectClass(c.stage)}" aria-label="Giai đoạn của ${escapeHtml(c.name)}">
                                ${["Đang đánh giá", "Hẹn phỏng vấn", "Trúng tuyển", "Đã nhận việc", "Cân nhắc thêm", "Không đạt", "Từ chối nhận việc", "Không đến phỏng vấn"].map(st =>
                                    `<option value="${escapeHtml(st)}" ${c.stage === st ? "selected" : ""}>${escapeHtml(st)}</option>`
                                ).join("")}
                            </select>
                        </td>
                        <td class="font-bold" style="white-space:nowrap;font-variant-numeric:tabular-nums;color:#0f172a;">${c.totalScore !== "" ? escapeHtml(c.totalScore) : "—"}</td>
                        <td style="text-align:right;white-space:nowrap;">
                            <div class="table-actions">
                                <button type="button" data-action="open-eval" data-id="${escapeHtml(c.id)}" class="btn btn-primary btn-xs">Chấm</button>
                                <button type="button" data-action="email-cand" data-id="${escapeHtml(c.id)}" class="btn btn-subtle btn-xs">Mail</button>
                                <button type="button" data-action="edit-cand" data-id="${escapeHtml(c.id)}" class="btn btn-subtle btn-xs">Sửa</button>
                                <button type="button" data-action="delete-cand" data-id="${escapeHtml(c.id)}" class="btn btn-danger btn-xs">Xóa</button>
                            </div>
                        </td>
                    </tr>
                `).join("")}
            </tbody>
        </table>
    `;

    pagBar.innerHTML = `
        <span>Hiển thị ${startIdx + 1}–${Math.min(startIdx + pageSize, filtered.length)} trên tổng ${filtered.length} hồ sơ</span>
        <div class="flex-row-wrap">
            <button type="button" id="btn-page-prev" class="btn btn-white btn-sm" ${tableState.page <= 1 ? "disabled" : ""}>Trước</button>
            <span class="font-semibold">Trang ${tableState.page} / ${totalPages}</span>
            <button type="button" id="btn-page-next" class="btn btn-white btn-sm" ${tableState.page >= totalPages ? "disabled" : ""}>Sau</button>
        </div>
    `;
}

function refreshCandidateCounter() {
    document.getElementById("candidate-count").textContent = candidatesList.length;
}

function findDuplicateCandidate(name, phone, excludeId = null) {
    const normPhone = normalizePhone(phone);
    const normName = (name || "").trim().toLowerCase();
    return candidatesList.find(c => {
        if (excludeId && c.id === excludeId) return false;
        const cPhone = normalizePhone(c.phone);
        if (normPhone && cPhone && normPhone === cPhone) return true;
        if (!normPhone && normName && (c.name || "").trim().toLowerCase() === normName) return true;
        return false;
    });
}

function createCandidateRecord({ name, dob, address, phone, email, education, experience, stage, position, interviewer, channel, note }) {
    const nowTs = Date.now();
    const mapping = resolvePositionMapping(position);
    return {
        id: "UV-" + nowTs.toString(36).toUpperCase() + Math.floor(Math.random() * 899 + 100),
        name: (name || "").trim(),
        dob: (dob || "").trim(),
        address: (address || "").trim(),
        phone: (phone || "").trim(),
        email: (email || "").trim(),
        education: (education || "").trim(),
        experience: (experience || "").trim(),
        stage: normalizeStageValue(stage),
        position: (position || "").trim() || "Chưa phân vị trí",
        interviewer: (interviewer || "").trim(),
        channel: (channel || "").trim(),
        note: (note || "").trim(),
        roleKey: mapping.roleKey,
        scores: { attitude: "", test: "", exp: "", fit: "" },
        totalScore: "",
        testEvaluations: {},
        questionNotes: {},
        rjpDone: false,
        refSummary: "",
        reason: "",
        updatedAtTs: nowTs,
        updatedAt: formatDateTime(nowTs)
    };
}

function handleCreateCandidate(e) {
    e.preventDefault();
    const emailEl = document.getElementById("inp-cand-email");
    const eduEl = document.getElementById("inp-cand-edu");
    const expEl = document.getElementById("inp-cand-exp");
    const payload = {
        name: document.getElementById("inp-cand-name").value,
        dob: document.getElementById("inp-cand-dob").value,
        address: document.getElementById("inp-cand-address").value,
        phone: document.getElementById("inp-cand-phone").value,
        email: emailEl ? emailEl.value : "",
        education: eduEl ? eduEl.value : "",
        experience: expEl ? expEl.value : "",
        stage: document.getElementById("inp-cand-stage").value,
        position: document.getElementById("inp-cand-position").value,
        interviewer: document.getElementById("inp-cand-interviewer").value,
        channel: document.getElementById("inp-cand-channel").value,
        note: document.getElementById("inp-cand-note").value
    };

    const insertCand = () => {
        const cand = createCandidateRecord(payload);
        candidatesList.unshift(cand);
        persistData(true, `Thêm ứng viên ${cand.name}`);
        renderCandidatesList();
        populateEvalSelector();
        document.getElementById("candidate-form").reset();
        notify(`Đã thêm ứng viên ${cand.name}.`);
    };

    const dup = findDuplicateCandidate(payload.name, payload.phone);
    if (dup) {
        askConfirm(
            "Phát hiện ứng viên trùng SĐT / Họ tên",
            `Ứng viên "${dup.name}" (SĐT: ${dup.phone || "trống"}) đã có trong danh sách. Bạn vẫn muốn thêm mới?`,
            insertCand
        );
        return;
    }
    insertCand();
}

let _tesseractPromise = null;
function ensureTesseractLoaded() {
    if (window.Tesseract) return Promise.resolve(true);
    if (_tesseractPromise) return _tesseractPromise;
    _tesseractPromise = new Promise(resolve => {
        const s = document.createElement("script");
        s.src = "https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js";
        s.async = true;
        s.onload = () => resolve(Boolean(window.Tesseract));
        s.onerror = () => resolve(false);
        document.head.appendChild(s);
    });
    return _tesseractPromise;
}

function _clipCleanLocal(txt, limit) {
    const clean = String(txt || "").replace(/\s+/g, " ").replace(/^[\s:\-•|;,.]+|[\s:\-•|;,.]+$/g, "");
    if (clean.length <= limit) return clean;
    const cut = clean.slice(0, limit).replace(/\s+\S*$/, "").replace(/[\s:\-•|;,.]+$/, "");
    return (cut || clean.slice(0, limit)).trim() + "…";
}

function parseCvTextLocalFallback(text) {
    const cleaned = String(text || "").replace(/\r\n/g, "\n").trim();
    const lines = cleaned.split("\n").map(x => x.trim()).filter(Boolean);
    const phoneMatch = cleaned.match(/(?:\+?84|0)[\s.\-]*(?:3|5|7|8|9)(?:[\s.\-]*\d){8}\b/);
    let phone = phoneMatch ? phoneMatch[0].replace(/\D+/g, "") : "";
    if (phone.startsWith("84") && phone.length >= 11) phone = "0" + phone.slice(2);
    const emailMatch = cleaned.match(/[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}/);
    const dobMatch = cleaned.match(/\b(\d{1,2}[\/\-]\d{1,2}[\/\-](?:19[6-9]\d|200[0-8]))\b/);
    const nameMatch = cleaned.match(/(?:họ\s*(?:và\s*)?tên|ứng\s*viên)\s*[:\-]\s*([^\n,|]{2,60})/i);
    const name = nameMatch ? nameMatch[1].trim() : (lines.find(ln => ln.split(/\s+/).length >= 2 && ln.split(/\s+/).length <= 5 && !ln.includes("@") && !/\d{4,}/.test(ln)) || "");
    const posMatch = cleaned.match(/(?:vị\s*trí(?:\s*ứng\s*tuyển)?|chức\s*danh)\s*[:\-]\s*([^\n,|]{2,60})/i);
    const addrMatch = cleaned.match(/(?:địa\s*chỉ(?:\s*hiện\s*tại)?|chỗ\s*ở|nơi\s*ở|quê\s*quán|address)\s*[:\-]\s*([^\n]{4,90})/i);
    let address = addrMatch ? addrMatch[1].trim() : "";
    if (!address) {
        const locRe = /(?:quận|huyện|phường|xã|thị\s*trấn|thôn|xóm|tỉnh|tp\.?\s*hcm|hà\s*nội|đà\s*nẵng|mê\s*linh|thanh\s*trì|chương\s*mỹ|đông\s*anh|sóc\s*sơn|nam\s*định|bình\s*dương|hải\s*phòng|hải\s*dương|hưng\s*yên|bắc\s*ninh|bắc\s*giang|vĩnh\s*phúc|phú\s*thọ)/i;
        const found = lines.slice(0, 22).find(ln => locRe.test(ln) && !ln.includes("@") && ln.length <= 95);
        if (found) address = found.replace(/^[^A-Za-zÀ-ỹ0-9]+/, "").trim();
    }
    const certMatch = cleaned.match(/(?:bằng\s*lái(?:\s*xe)?\s*(?:hạng\s*)?[b-f]\d?|ielts\s*\d(?:\.\d)?|toeic\s*\d{3})/i);
    return {
        name: _clipCleanLocal(name, 55),
        dob: dobMatch ? dobMatch[1] : "",
        address: _clipCleanLocal(address, 70),
        phone,
        email: emailMatch ? emailMatch[0] : "",
        position: posMatch ? _clipCleanLocal(posMatch[1], 55) : "",
        channel: "Tải từ CV / Ảnh",
        note: certMatch ? certMatch[0].trim() : ""
    };
}

function openCvScanModal() {
    document.getElementById("cv-result-form").reset();
    document.getElementById("cv-res-channel").value = "Tải từ CV / Ảnh";
    document.getElementById("cv-scan-status").classList.add("hidden");
    document.getElementById("cv-raw-preview-wrap").classList.add("hidden");
    document.getElementById("cv-raw-preview").textContent = "";
    const dz = document.getElementById("cv-dropzone");
    dz.classList.remove("has-file", "is-dragover");
    document.getElementById("cv-dropzone-title").textContent = "Chọn file CV (.pdf, .docx) hoặc ảnh chụp hồ sơ";
    document.getElementById("cv-dropzone-sub").textContent = "Kéo thả vào đây hoặc nhấn để chọn từ máy tính / điện thoại";
    openModal("cv-scan-modal");
}

function populateCvExtractedFields(fields, rawText = "") {
    if (!fields) return;
    document.getElementById("cv-res-name").value = fields.name || "";
    document.getElementById("cv-res-phone").value = fields.phone || "";
    const emailEl = document.getElementById("cv-res-email");
    if (emailEl) emailEl.value = fields.email || "";
    document.getElementById("cv-res-dob").value = fields.dob || "";
    document.getElementById("cv-res-position").value = fields.position || "";
    document.getElementById("cv-res-address").value = fields.address || "";
    document.getElementById("cv-res-channel").value = fields.channel || "Tải từ CV / Ảnh";
    const eduEl = document.getElementById("cv-res-edu");
    if (eduEl) eduEl.value = fields.education || "";
    const expEl = document.getElementById("cv-res-exp");
    if (expEl) expEl.value = fields.experience || "";
    document.getElementById("cv-res-note").value = fields.note || "";
    if (rawText) {
        document.getElementById("cv-raw-preview").textContent = rawText;
        document.getElementById("cv-raw-preview-wrap").classList.remove("hidden");
    }
}

function setCvScanStatus(msg, isError = false) {
    const el = document.getElementById("cv-scan-status");
    el.textContent = msg;
    el.className = isError ? "box-rose text-xs font-semibold" : "box-navy text-xs font-semibold";
    el.classList.remove("hidden");
}

async function handleCvTextParse(rawText) {
    const text = String(rawText || "").trim();
    if (!text) {
        setCvScanStatus("Chưa có nội dung chữ để phân tích.", true);
        return;
    }
    setCvScanStatus("Đang tổng hợp thông tin ứng viên...");
    const cfg = getCloudConfig();
    try {
        if (cfg.mode === "python") {
            const res = await fetch(`${cfg.endpoint}/api/tuyen-dung/parse-cv-text`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text })
            });
            if (res.ok) {
                const json = await res.json();
                populateCvExtractedFields(json.fields, json.text_preview || text);
                setCvScanStatus("Đã tự động tổng hợp xong! Hãy kiểm tra lại rồi bấm Lưu.");
                return;
            }
        }
    } catch (_) {}
    populateCvExtractedFields(parseCvTextLocalFallback(text), text);
    setCvScanStatus("Đã tổng hợp thông tin từ nội dung văn bản.");
}

async function handleCvFileSelected(file) {
    if (!file) return;
    const dz = document.getElementById("cv-dropzone");
    dz.classList.add("has-file");
    document.getElementById("cv-dropzone-title").textContent = file.name;
    document.getElementById("cv-dropzone-sub").textContent = "Đang xử lý...";

    const isImage = (file.type && file.type.startsWith("image/")) || /\.(png|jpe?g|webp|bmp|gif)$/i.test(file.name);
    const cfg = getCloudConfig();
    let needsBrowserOcr = isImage;

    if (cfg.mode === "python") {
        setCvScanStatus("Đang đọc và phân tích tệp...");
        try {
            const fd = new FormData();
            fd.append("file", file);
            const res = await fetch(`${cfg.endpoint}/api/tuyen-dung/extract-cv`, { method: "POST", body: fd });
            if (res.ok) {
                const json = await res.json();
                if (!json.needs_browser_ocr && json.fields) {
                    populateCvExtractedFields(json.fields, json.text_preview || "");
                    document.getElementById("cv-dropzone-sub").textContent = "Đọc file hoàn tất";
                    setCvScanStatus(json.method === "gemini" ? "Đã trích xuất bằng AI! Hãy kiểm tra lại rồi bấm Lưu." : "Đã trích xuất tự động từ file CV! Hãy kiểm tra lại rồi bấm Lưu.");
                    return;
                }
                if (json.is_scanned_pdf) {
                    document.getElementById("cv-dropzone-sub").textContent = "PDF dạng ảnh scan";
                    setCvScanStatus(json.message || "PDF dạng ảnh scan — hãy chụp ảnh màn hình CV để nhận diện OCR.", true);
                    return;
                }
                needsBrowserOcr = Boolean(json.needs_browser_ocr);
            }
        } catch (_) {}
    }

    if (!needsBrowserOcr) {
        try {
            const txt = await file.text();
            await handleCvTextParse(txt);
            document.getElementById("cv-dropzone-sub").textContent = "Đọc file hoàn tất";
        } catch (err) {
            setCvScanStatus(`Không đọc được file: ${err.message}`, true);
        }
        return;
    }

    setCvScanStatus("Đang tải bộ nhận diện chữ Tiếng Việt (OCR)...");
    const ok = await ensureTesseractLoaded();
    if (!ok || !window.Tesseract) {
        setCvScanStatus("Không tải được bộ nhận diện ảnh OCR (kiểm tra lại mạng).", true);
        return;
    }

    try {
        const result = await window.Tesseract.recognize(file, "vie+eng", {
            logger: m => {
                if (m && m.status === "recognizing text" && typeof m.progress === "number") {
                    setCvScanStatus(`Đang đọc chữ từ ảnh... ${Math.round(m.progress * 100)}%`);
                }
            }
        });
        const ocrText = (result && result.data && result.data.text) ? result.data.text : "";
        document.getElementById("cv-dropzone-sub").textContent = "Đã quét xong ảnh";
        await handleCvTextParse(ocrText);
    } catch (err) {
        document.getElementById("cv-dropzone-sub").textContent = "Quét ảnh thất bại";
        setCvScanStatus(`Lỗi nhận diện ảnh: ${err.message}`, true);
    }
}

function handleCvResultSave(e) {
    e.preventDefault();
    const emailEl = document.getElementById("cv-res-email");
    const eduEl = document.getElementById("cv-res-edu");
    const expEl = document.getElementById("cv-res-exp");
    const payload = {
        name: document.getElementById("cv-res-name").value,
        dob: document.getElementById("cv-res-dob").value,
        address: document.getElementById("cv-res-address").value,
        phone: document.getElementById("cv-res-phone").value,
        email: emailEl ? emailEl.value : "",
        education: eduEl ? eduEl.value : "",
        experience: expEl ? expEl.value : "",
        stage: "Đang đánh giá",
        position: document.getElementById("cv-res-position").value,
        interviewer: "",
        channel: document.getElementById("cv-res-channel").value,
        note: document.getElementById("cv-res-note").value
    };

    const insertCand = () => {
        const cand = createCandidateRecord(payload);
        candidatesList.unshift(cand);
        persistData(true, `Quét CV ứng viên ${cand.name}`);
        renderCandidatesList();
        populateEvalSelector();
        closeModal("cv-scan-modal");
        notify(`Đã thêm ứng viên ${cand.name} vào danh sách.`);
    };

    const dup = findDuplicateCandidate(payload.name, payload.phone);
    if (dup) {
        askConfirm(
            "Phát hiện ứng viên trùng SĐT / Họ tên",
            `Ứng viên "${dup.name}" (SĐT: ${dup.phone || "trống"}) đã có trong danh sách. Bạn vẫn muốn thêm mới?`,
            insertCand
        );
        return;
    }
    insertCand();
}

function openEditCandidateModal(candId) {
    const c = candidatesList.find(x => x.id === candId);
    if (!c) return;
    populateRoleDropdowns();
    document.getElementById("edit-cand-id").value = c.id;
    document.getElementById("edit-cand-name").value = c.name || "";
    document.getElementById("edit-cand-phone").value = c.phone || "";
    const editEmailEl = document.getElementById("edit-cand-email");
    if (editEmailEl) editEmailEl.value = c.email || "";
    const editEduEl = document.getElementById("edit-cand-edu");
    if (editEduEl) editEduEl.value = c.education || "";
    const editExpEl = document.getElementById("edit-cand-exp");
    if (editExpEl) editExpEl.value = c.experience || "";
    document.getElementById("edit-cand-dob").value = c.dob || "";
    document.getElementById("edit-cand-address").value = c.address || "";
    document.getElementById("edit-cand-position").value = c.position || "";
    document.getElementById("edit-cand-rolekey").value = c.roleKey || "UNMAPPED";
    document.getElementById("edit-cand-stage").value = c.stage || "Đang đánh giá";
    document.getElementById("edit-cand-interviewer").value = c.interviewer || "";
    document.getElementById("edit-cand-channel").value = c.channel || "";
    document.getElementById("edit-cand-note").value = c.note || "";
    openModal("edit-candidate-modal");
}

function handleEditCandidateSubmit(e) {
    e.preventDefault();
    const id = document.getElementById("edit-cand-id").value;
    const cand = candidatesList.find(x => x.id === id);
    if (!cand) return;

    const nowTs = Date.now();
    cand.name = document.getElementById("edit-cand-name").value.trim();
    cand.phone = document.getElementById("edit-cand-phone").value.trim();
    const editEmailEl = document.getElementById("edit-cand-email");
    if (editEmailEl) cand.email = editEmailEl.value.trim();
    const editEduEl = document.getElementById("edit-cand-edu");
    if (editEduEl) cand.education = editEduEl.value.trim();
    const editExpEl = document.getElementById("edit-cand-exp");
    if (editExpEl) cand.experience = editExpEl.value.trim();
    cand.dob = document.getElementById("edit-cand-dob").value.trim();
    cand.address = document.getElementById("edit-cand-address").value.trim();
    cand.position = document.getElementById("edit-cand-position").value.trim();
    cand.roleKey = document.getElementById("edit-cand-rolekey").value;
    cand.stage = document.getElementById("edit-cand-stage").value;
    cand.interviewer = document.getElementById("edit-cand-interviewer").value.trim();
    cand.channel = document.getElementById("edit-cand-channel").value.trim();
    cand.note = document.getElementById("edit-cand-note").value.trim();
    cand.updatedAtTs = nowTs;
    cand.updatedAt = formatDateTime(nowTs);

    persistData(true, `Cập nhật hồ sơ ${cand.name}`);
    renderCandidatesList();
    populateEvalSelector();
    if (activeEvalCandidateId === cand.id) selectCandidateForEvaluation(cand.id);
    closeModal("edit-candidate-modal");
    notify(`Đã cập nhật thông tin ứng viên ${cand.name}.`);
}

function syncCandidateEmailFieldsVisibility() {
    const typeEl = document.getElementById("ce-type");
    if (!typeEl) return;
    const t = typeEl.value;
    const intBox = document.getElementById("ce-fields-interview");
    const offerBox = document.getElementById("ce-fields-offer");
    if (intBox) intBox.classList.toggle("hidden", t !== "interview");
    if (offerBox) offerBox.classList.toggle("hidden", t !== "offer");
}

function renderCandidateEmailPreview() {
    const previewEl = document.getElementById("ce-preview-text");
    if (!previewEl) return;
    const comp = getTdCompanyInfo();
    const t = document.getElementById("ce-type").value;
    const name = (document.getElementById("ce-name").value || "").trim() || "Anh/Chị";
    const position = (document.getElementById("ce-position").value || "").trim() || "vị trí ứng tuyển";
    if (t === "interview") {
        const iTime = (document.getElementById("ce-int-time").value || "").trim() || "Theo lịch đã trao đổi với Bộ phận HCNS";
        const iLoc = (document.getElementById("ce-int-location").value || "").trim() || comp.address || "Trụ sở công ty";
        const iDeadline = (document.getElementById("ce-int-deadline").value || "").trim();
        const phone = (document.getElementById("ce-hcns-phone").value || "").trim() || comp.hotline || "Bộ phận HCNS";
        const confirmLine = iDeadline
            ? `Anh/Chị vui lòng phản hồi email này để xác nhận tham dự trước ngày ${iDeadline}.`
            : "Anh/Chị vui lòng phản hồi email này để xác nhận tham dự buổi phỏng vấn.";
        previewEl.textContent =
`Kính gửi ${name},
${comp.name.toUpperCase()} xin chân thành cảm ơn BẠN đã quan tâm và ứng tuyển vào vị trí ${position.toUpperCase()} tại công ty chúng tôi.
Sau khi xem xét hồ sơ, chúng tôi trân trọng mời BẠN tham gia buổi phỏng vấn với thông tin chi tiết như sau:
Thời gian: ${iTime}
Địa điểm: ${iLoc}
${confirmLine}
Nếu cần thêm thông tin, xin vui lòng liên hệ bộ phận HCNS:
Điện thoại: ${phone}
Rất mong được gặp BẠN để trao đổi chi tiết hơn về cơ hội hợp tác.
Trân trọng,`;
        return;
    }
    if (t === "offer") {
        const dept = (document.getElementById("ce-dept").value || "").trim() || "Tổ chức Hành chính";
        const startDate = (document.getElementById("ce-start-date").value || "").trim() || "Theo trao đổi cụ thể với Bộ phận HCNS";
        const workLoc = (document.getElementById("ce-work-location").value || "").trim() || comp.name;
        const workHrs = (document.getElementById("ce-work-hours").value || "").trim() || comp.work_hours;
        const offSal = (document.getElementById("ce-official-salary").value || "").trim() || "Theo thỏa thuận & quy định Công ty";
        const probSal = (document.getElementById("ce-probation-salary").value || "").trim() || "2 tháng";
        previewEl.textContent =
`Kính gửi: ${name}
Trước hết, Công ty xin cảm ơn Quý Anh/Chị đã tham gia quá trình tuyển dụng tại công ty chúng tôi.
Sau khi xem xét hồ sơ và kết quả phỏng vấn, chúng tôi vui mừng thông báo rằng Anh/Chị đã được lựa chọn cho vị trí ${position}.
Thông tin công việc như sau:
Chức danh: ${position}
Phòng ban: ${dept}
Ngày bắt đầu làm việc: ${startDate}
Địa điểm làm việc: ${workLoc}
Thời gian làm việc: ${workHrs}
Mức lương chính thức: ${offSal}
Lương Thử việc: ${probSal}
Chế độ phúc lợi: Theo quy định của Công ty và pháp luật hiện hành.
Chúng tôi tin rằng với năng lực và kinh nghiệm của mình, Anh/Chị sẽ đóng góp tích cực vào sự phát triển của Công ty.
Trân trọng,`;
        return;
    }
    if (t === "no_show") {
        previewEl.textContent =
`Xin chào ${name},

Phòng HCNS ${comp.name} ghi nhận bạn chưa tham dự buổi phỏng vấn vị trí ${position}. Nếu cần sắp xếp lại lịch hẹn, vui lòng phản hồi email này hoặc liên hệ trực tiếp với Phòng HCNS.

Trân trọng,`;
        return;
    }
    previewEl.textContent =
`Xin chào ${name},

Cảm ơn bạn đã quan tâm và ứng tuyển vị trí ${position} tại ${comp.name}. Rất tiếc ở đợt tuyển dụng lần này hồ sơ của bạn chưa phù hợp với nhu cầu hiện tại; chúng tôi xin phép lưu thông tin để liên hệ khi có cơ hội phù hợp.

Trân trọng,`;
}

function openCandidateEmailModal(candId) {
    const c = candidatesList.find(x => x.id === candId);
    if (!c) return;
    document.getElementById("ce-cand-id").value = c.id;
    document.getElementById("ce-name").value = c.name || "";
    document.getElementById("ce-email").value = c.email || "";
    document.getElementById("ce-position").value = c.position || "";

    const st = (c.stage || "").toLowerCase();
    let defaultType = "interview";
    if (st.includes("trúng tuyển")) defaultType = "offer";
    else if (st.includes("không đến")) defaultType = "no_show";
    else if (st.includes("không đạt") || st.includes("từ chối")) defaultType = "reject";
    document.getElementById("ce-type").value = defaultType;

    const comp = getTdCompanyInfo();
    document.getElementById("ce-int-location").value = comp.address || "Trụ sở công ty";
    document.getElementById("ce-hcns-phone").value = comp.hotline || "";
    document.getElementById("ce-work-location").value = comp.name;
    if (document.getElementById("ce-work-hours")) {
        document.getElementById("ce-work-hours").value = comp.work_hours;
    }
    syncCandidateEmailFieldsVisibility();
    renderCandidateEmailPreview();
    openModal("cand-email-modal");
}

async function handleCandidateEmailSubmit(e) {
    e.preventDefault();
    const candId = document.getElementById("ce-cand-id").value;
    const cand = candidatesList.find(x => x.id === candId);
    const toEmail = document.getElementById("ce-email").value.trim();
    if (!toEmail) {
        notify("Vui lòng nhập email ứng viên.");
        return;
    }
    const emailType = document.getElementById("ce-type").value;
    const updateStatus = document.getElementById("ce-update-status").checked;
    const payload = {
        to_email: toEmail,
        full_name: document.getElementById("ce-name").value.trim(),
        position: document.getElementById("ce-position").value.trim(),
        department: document.getElementById("ce-dept").value.trim(),
        email_type: emailType,
        interview_time: document.getElementById("ce-int-time").value.trim(),
        interview_location: document.getElementById("ce-int-location").value.trim(),
        confirm_deadline: document.getElementById("ce-int-deadline").value.trim(),
        hcns_phone: document.getElementById("ce-hcns-phone").value.trim(),
        start_date: document.getElementById("ce-start-date").value.trim(),
        work_location: document.getElementById("ce-work-location").value.trim(),
        work_hours: document.getElementById("ce-work-hours").value.trim(),
        official_salary: document.getElementById("ce-official-salary").value.trim(),
        probation_salary: document.getElementById("ce-probation-salary").value.trim(),
        external_id: candId,
        update_status: updateStatus
    };

    const btn = document.getElementById("btn-ce-submit");
    btn.disabled = true;
    btn.textContent = "Đang gửi...";
    try {
        const cfg = getCloudConfig();
        const base = (cfg && cfg.endpoint ? cfg.endpoint : "").replace(/\/+$/, "");
        const url = base ? `${base}/api/candidates/send-custom-email` : "/api/candidates/send-custom-email";
        const res = await fetch(url, {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
            throw new Error(data.detail || `HTTP ${res.status}`);
        }
        if (cand) {
            const nowTs = Date.now();
            if (!cand.email) cand.email = toEmail;
            if (updateStatus && data.status) {
                cand.stage = data.status;
            }
            cand.updatedAtTs = nowTs;
            cand.updatedAt = formatDateTime(nowTs);
            persistData(true, `Gửi email (${emailType}) tới ${cand.name}`);
            renderCandidatesList();
            populateEvalSelector();
            if (activeEvalCandidateId === cand.id) selectCandidateForEvaluation(cand.id);
        }
        closeModal("cand-email-modal");
        notify(data.detail || `Đã gửi email tới ${toEmail}.`);
    } catch (err) {
        notify(`Không gửi được email: ${err.message}`);
    } finally {
        btn.disabled = false;
        btn.textContent = "Gửi Email ngay";
    }
}

/* =====================================================================
   NHẬP / XUẤT EXCEL & JSON ĐẦY ĐỦ
   ===================================================================== */
function parseCsvSimple(text) {
    const rows = [];
    let row = [];
    let cur = "";
    let inQuotes = false;
    for (let i = 0; i < text.length; i++) {
        const ch = text[i];
        const next = text[i + 1];
        if (inQuotes) {
            if (ch === '"' && next === '"') { cur += '"'; i++; }
            else if (ch === '"') inQuotes = false;
            else cur += ch;
        } else {
            if (ch === '"') inQuotes = true;
            else if (ch === ",") { row.push(cur); cur = ""; }
            else if (ch === "\n" || ch === "\r") {
                if (ch === "\r" && next === "\n") i++;
                row.push(cur);
                rows.push(row);
                row = [];
                cur = "";
            } else cur += ch;
        }
    }
    if (cur.length > 0 || row.length > 0) {
        row.push(cur);
        rows.push(row);
    }
    return rows;
}

let tdXlsxPromise = null;
function ensureTdXlsxLoaded() {
    if (typeof XLSX !== "undefined") return Promise.resolve(true);
    if (tdXlsxPromise) return tdXlsxPromise;
    tdXlsxPromise = new Promise(resolve => {
        const s = document.createElement("script");
        s.src = "vendor/xlsx.full.min.js?v=20261202_8";
        s.async = true;
        s.onload = () => resolve(typeof XLSX !== "undefined");
        s.onerror = () => resolve(false);
        document.head.appendChild(s);
    });
    return tdXlsxPromise;
}

async function handleExcelImport(event) {
    const file = event.target.files[0];
    if (!file) return;

    const processRows = rows => {
        let headerRowIdx = -1;
        let colMap = { name: 1, dob: 2, address: 3, phone: 4, stage: 5, position: 6, interviewer: 7, channel: 8, note: 9 };

        for (let i = 0; i < Math.min(rows.length, 10); i++) {
            const row = (rows[i] || []).map(cell => String(cell || "").toLowerCase().trim());
            const nameCol = row.findIndex(c => c.includes("họ tên") || c.includes("họ và tên"));
            if (nameCol !== -1) {
                headerRowIdx = i;
                colMap.name = nameCol;
                const findIdx = pred => row.findIndex(pred);
                const dobIdx = findIdx(c => c.includes("năm sinh") || c.includes("ngày sinh"));
                const addrIdx = findIdx(c => c.includes("địa chỉ"));
                const phoneIdx = findIdx(c => c.includes("điện thoại") || c.includes("sđt"));
                const emailIdx = findIdx(c => c.includes("email"));
                const eduIdx = findIdx(c => c.includes("học vấn") || c.includes("trình độ"));
                const expIdx = findIdx(c => c.includes("kinh nghiệm"));
                const stageIdx = findIdx(c => c.includes("giai đoạn") || c.includes("trạng thái"));
                const posIdx = findIdx(c => c.includes("vị trí") || c.includes("chức danh"));
                const intIdx = findIdx(c => c.includes("người phỏng vấn"));
                const chanIdx = findIdx(c => c.includes("kênh"));
                const noteIdx = findIdx(c => c.includes("ghi chú"));

                if (dobIdx !== -1) colMap.dob = dobIdx;
                if (addrIdx !== -1) colMap.address = addrIdx;
                if (phoneIdx !== -1) colMap.phone = phoneIdx;
                if (emailIdx !== -1) colMap.email = emailIdx;
                if (eduIdx !== -1) colMap.education = eduIdx;
                if (expIdx !== -1) colMap.experience = expIdx;
                if (stageIdx !== -1) colMap.stage = stageIdx;
                if (posIdx !== -1) colMap.position = posIdx;
                if (intIdx !== -1) colMap.interviewer = intIdx;
                if (chanIdx !== -1) colMap.channel = chanIdx;
                if (noteIdx !== -1) colMap.note = noteIdx;
                break;
            }
        }

        const startRow = headerRowIdx !== -1 ? headerRowIdx + 1 : 0;
        let addedCount = 0;
        let skippedDuplicates = 0;

        for (let r = startRow; r < rows.length; r++) {
            const row = rows[r];
            if (!row || row.length === 0) continue;
            const nameVal = String(row[colMap.name] || "").trim();
            if (!nameVal || nameVal.toLowerCase() === "họ tên") continue;

            const phoneVal = String(row[colMap.phone] || "").trim();
            if (findDuplicateCandidate(nameVal, phoneVal)) {
                skippedDuplicates++;
                continue;
            }

            candidatesList.push(createCandidateRecord({
                name: nameVal,
                dob: row[colMap.dob],
                address: row[colMap.address],
                phone: phoneVal,
                email: colMap.email !== undefined ? row[colMap.email] : "",
                education: colMap.education !== undefined ? row[colMap.education] : "",
                experience: colMap.experience !== undefined ? row[colMap.experience] : "",
                stage: row[colMap.stage],
                position: row[colMap.position],
                interviewer: row[colMap.interviewer],
                channel: row[colMap.channel],
                note: row[colMap.note]
            }));
            addedCount++;
        }

        if (addedCount > 0) {
            persistData(true, `Nhập Excel (${addedCount} ứng viên)`);
            renderCandidatesList();
            populateEvalSelector();
            notify(`Đã nhập ${addedCount} ứng viên mới${skippedDuplicates ? ` (bỏ qua ${skippedDuplicates} hồ sơ trùng)` : ""}.`);
        } else if (skippedDuplicates > 0) {
            notify(`Tất cả ${skippedDuplicates} ứng viên trong tệp đã tồn tại.`, "warn");
        } else {
            notify("Không tìm thấy dòng dữ liệu ứng viên hợp lệ trong tệp.", "error");
        }
    };

    const isCsv = file.name.toLowerCase().endsWith(".csv");
    if (!isCsv && typeof XLSX === "undefined") {
        notify("Đang tải bộ đọc Excel...");
        await ensureTdXlsxLoaded();
    }
    if (typeof XLSX === "undefined") {
        if (!isCsv) {
            notify("Thư viện đọc .xlsx chưa sẵn sàng. Bạn có thể dùng tệp .csv.", "error");
            event.target.value = "";
            return;
        }
        const reader = new FileReader();
        reader.onload = e => {
            processRows(parseCsvSimple(String(e.target.result || "")));
            event.target.value = "";
        };
        reader.readAsText(file, "UTF-8");
        return;
    }

    const reader = new FileReader();
    reader.onload = e => {
        try {
            const data = new Uint8Array(e.target.result);
            const workbook = XLSX.read(data, { type: "array" });
            const firstSheet = workbook.Sheets[workbook.SheetNames[0]];
            const rows = XLSX.utils.sheet_to_json(firstSheet, { header: 1, raw: false, defval: "" });
            processRows(rows);
        } catch (_) {
            notify("Không thể đọc tệp Excel. Vui lòng kiểm tra định dạng tệp.", "error");
        }
        event.target.value = "";
    };
    reader.readAsArrayBuffer(file);
}

async function downloadSampleExcel() {
    const sampleRows = [
        ["STT", "Họ tên", "Năm sinh", "Địa chỉ", "Số điện thoại", "Giai đoạn", "Vị trí", "Người phỏng vấn", "Kênh tuyển dụng", "Ghi chú"],
        [1, "Nguyễn Thị Minh Anh", "1998", "Hà Nội", "0912345678", "Đang đánh giá", "Nhân viên HCNS", "Xuyến", "TopCV", "Hồ sơ mẫu"],
        [2, "Trần Văn Bình", "1996", "TP.HCM", "0987654321", "Đang đánh giá", "Kế toán NB", "Sơn", "Giới thiệu nội bộ", ""],
        [3, "Lê Hoàng Nam", "1999", "Đà Nẵng", "0901122334", "Đang đánh giá", "Content MKT", "Hùng", "Facebook cá nhân", ""]
    ];
    await ensureTdXlsxLoaded();
    if (typeof XLSX === "undefined") {
        const csv = sampleRows.map(r => r.map(x => `"${String(x).replace(/"/g, '""')}"`).join(",")).join("\n");
        downloadBlob(new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" }), "Bieu_Mau_Ung_Vien_10_Cot.csv");
        return;
    }
    const ws = XLSX.utils.aoa_to_sheet(sampleRows);
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, "Ung_vien_tuyen_dung");
    XLSX.writeFile(wb, "Bieu_Mau_Ung_Vien_10_Cot.xlsx");
}

async function exportCandidatesExcel() {
    if (candidatesList.length === 0) {
        notify("Danh sách ứng viên đang trống.", "error");
        return;
    }
    await ensureTdXlsxLoaded();
    const allProfiles = getAllRoleProfiles();
    const allQuestions = getAllInterviewQuestions();
    const allTests = getAllPracticalTests();

    const summaryRows = [[
        "STT", "Họ tên", "Năm sinh", "Địa chỉ", "Số điện thoại", "Email",
        "Giai đoạn", "Vị trí ứng tuyển", "Bộ đề ghép", "Người phỏng vấn", "Kênh tuyển dụng", "Ghi chú hồ sơ",
        "Thái độ (30đ)", "Chuyên môn (40đ)", "Phối hợp (20đ)", "Định hướng (10đ)", "Tổng điểm (100đ)",
        "Trao đổi thực tế (RJP)", "Thẩm định tham chiếu", "Lý do đánh giá", "Cập nhật lần cuối"
    ]];

    const detailRows = [[
        "Họ tên", "Số điện thoại", "Vị trí", "Loại mục", "Mã / Chủ đề", "Điểm chi tiết", "Nhận xét / Ghi chú STAR"
    ]];

    candidatesList.forEach((c, idx) => {
        const p = allProfiles.find(r => r.key === c.roleKey);
        const sc = c.scores || {};
        summaryRows.push([
            idx + 1, c.name, c.dob, c.address, c.phone, c.email || "",
            c.stage, c.position, p ? p.label : "Chưa khớp bộ đề", c.interviewer, c.channel, c.note,
            sc.attitude ?? "", sc.test ?? "", sc.exp ?? "", sc.fit ?? "", c.totalScore ?? "",
            c.rjpDone ? "Đã trao đổi" : "Chưa", c.refSummary || "", c.reason || "", c.updatedAt || ""
        ]);

        Object.entries(c.testEvaluations || {}).forEach(([tid, val]) => {
            if (val && (val.score !== "" || val.note)) {
                const t = allTests.find(x => x.id === tid);
                detailRows.push([c.name, c.phone, c.position, "Bài test", t ? t.title : tid, val.score ?? "", val.note || ""]);
            }
        });
        Object.entries(c.questionNotes || {}).forEach(([qid, val]) => {
            if (val && (val.score !== "" || val.note)) {
                const q = allQuestions.find(x => x.id === qid);
                detailRows.push([c.name, c.phone, c.position, "Câu hỏi PV", q ? q.title : qid, val.score ?? "", val.note || ""]);
            }
        });
    });

    if (typeof XLSX === "undefined") {
        const csv = summaryRows.map(r => r.map(x => `"${String(x).replace(/"/g, '""')}"`).join(",")).join("\n");
        downloadBlob(new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" }), `Danh_Sach_Ung_Vien_${new Date().toISOString().slice(0, 10)}.csv`);
        notify("Đã xuất danh sách ra tệp CSV.");
        return;
    }

    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, XLSX.utils.aoa_to_sheet(summaryRows), "Tong_Hop_Ung_Vien");
    XLSX.utils.book_append_sheet(wb, XLSX.utils.aoa_to_sheet(detailRows), "Chi_Tiet_Cham_Diem");
    XLSX.writeFile(wb, `Danh_Sach_Ung_Vien_Day_Du_${new Date().toISOString().slice(0, 10)}.xlsx`);
    notify("Đã xuất đầy đủ danh sách & chi tiết chấm điểm ra Excel.");
}

function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

/* =====================================================================
   THẺ 4: BỘ ĐỀ & PHIẾU CHẤM ĐIỂM
   ===================================================================== */
function buildKitForCandidate(cand) {
    const allProfiles = getAllRoleProfiles();
    const allQuestions = getAllInterviewQuestions();
    const allTests = getAllPracticalTests();

    const profile = allProfiles.find(r => r.key === cand.roleKey);
    if (!profile) {
        return {
            profile: {
                key: "UNMAPPED",
                dept: "UNMAPPED",
                deptName: "Chưa khớp bộ đề chuẩn",
                label: cand.position || "Chưa phân loại",
                passRule: "Hãy chọn bộ đề tương ứng hoặc thêm vị trí đặc thù",
                summary: "Vị trí ứng tuyển chưa khớp tự động với 12 vị trí chuẩn.",
                traits: ["Chọn bộ đề tương ứng ở mục 'Bộ đề ghép theo vị trí' hoặc bấm '+ Thêm vị trí đặc thù'."],
                isUnmapped: true
            },
            questions: [],
            tests: []
        };
    }

    const questions = allQuestions.filter(q => q.roleKey === profile.key);
    const defaultTests = (profile.testIds || [])
        .map(id => allTests.find(t => t.id === id && t.roleKey === profile.key))
        .filter(Boolean);
    const extraTests = allTests.filter(t => t.roleKey === profile.key && !defaultTests.some(dt => dt.id === t.id));
    return { profile, questions, tests: [...defaultTests, ...extraTests] };
}

function populateEvalSelector() {
    const sel = document.getElementById("scoring-candidate-select");
    const hasAny = candidatesList.length > 0;
    document.getElementById("eval-empty-state").classList.toggle("hidden", hasAny);
    document.getElementById("print-sheet-area").classList.toggle("hidden", !hasAny);
    if (!hasAny) return;

    if (!activeEvalCandidateId || !candidatesList.some(c => c.id === activeEvalCandidateId)) {
        activeEvalCandidateId = candidatesList[0].id;
    }

    sel.innerHTML = candidatesList.map(c =>
        `<option value="${escapeHtml(c.id)}" ${c.id === activeEvalCandidateId ? "selected" : ""}>${escapeHtml(c.name)} — Vị trí: ${escapeHtml(c.position)} (${escapeHtml(c.stage)})</option>`
    ).join("");
}

function updateLiveEvaluationFeedback(cand) {
    const kit = buildKitForCandidate(cand);

    const testScores = [];
    kit.tests.forEach(t => {
        const el = document.getElementById(`test-score-${t.id}`);
        const v = el ? parseFloat(el.value) : NaN;
        if (!Number.isNaN(v) && v >= 0 && v <= 10) testScores.push(v);
    });

    const testsSumEl = document.getElementById("eval-tests-summary");
    const sugRow = document.getElementById("suggested-test-score-row");
    const sugBtn = document.getElementById("btn-apply-suggested-test");
    if (kit.tests.length === 0) {
        testsSumEl.textContent = "Chưa có bài test";
        sugRow.classList.add("hidden");
    } else if (testScores.length > 0) {
        const avg10 = testScores.reduce((a, b) => a + b, 0) / testScores.length;
        const scaled40 = Math.round(avg10 * 4 * 2) / 2;
        testsSumEl.textContent = `Đã chấm ${testScores.length}/${kit.tests.length} bài (TB ${avg10.toFixed(1)}/10)`;
        sugBtn.textContent = `Áp dụng điểm test quy đổi (${scaled40}/40đ) vào mục 2`;
        sugBtn.dataset.suggestedVal = String(scaled40);
        sugRow.classList.remove("hidden");
    } else {
        testsSumEl.textContent = `0/${kit.tests.length} bài đã chấm`;
        sugRow.classList.add("hidden");
    }

    let qScored = 0;
    let qPass = 0;
    kit.questions.forEach(q => {
        const el = document.getElementById(`q-score-${q.id}`);
        const v = el ? parseFloat(el.value) : NaN;
        if (!Number.isNaN(v)) {
            qScored++;
            if (v >= 7) qPass++;
        }
    });
    document.getElementById("eval-questions-summary").textContent =
        kit.questions.length > 0 ? `Chấm ${qScored}/${kit.questions.length} • ≥7đ: ${qPass} câu` : "0 câu";

    const fields = [
        { id: "eval-score-attitude", max: SCORE_LIMITS.attitude.max, label: SCORE_LIMITS.attitude.label },
        { id: "eval-score-test", max: SCORE_LIMITS.test.max, label: SCORE_LIMITS.test.label },
        { id: "eval-score-exp", max: SCORE_LIMITS.exp.max, label: SCORE_LIMITS.exp.label },
        { id: "eval-score-fit", max: SCORE_LIMITS.fit.max, label: SCORE_LIMITS.fit.label },
        { id: "eval-total-score", max: SCORE_LIMITS.total.max, label: SCORE_LIMITS.total.label }
    ];

    const errors = [];
    fields.forEach(f => {
        const el = document.getElementById(f.id);
        const raw = el.value.trim();
        let bad = false;
        if (raw !== "") {
            const num = parseFloat(raw);
            if (Number.isNaN(num) || num < 0 || num > f.max) {
                bad = true;
                errors.push(`${f.label} phải nằm trong khoảng 0 – ${f.max}đ.`);
            }
        }
        el.classList.toggle("input-invalid", bad);
    });

    const errBox = document.getElementById("score-validation-msg");
    if (errors.length > 0) {
        errBox.textContent = errors.join(" ");
        errBox.classList.remove("hidden");
    } else {
        errBox.classList.add("hidden");
    }

    const attRaw = document.getElementById("eval-score-attitude").value.trim();
    const totRaw = document.getElementById("eval-total-score").value.trim();
    const badgeEl = document.getElementById("eval-threshold-badge");
    const msgs = [];

    if (attRaw !== "" && parseFloat(attRaw) < SCORE_LIMITS.attitude.minPass) {
        msgs.push(`<span class="tag tag-amber">Cảnh báo: Thái độ &lt; ${SCORE_LIMITS.attitude.minPass}đ (không đạt mốc tối thiểu)</span>`);
    }
    if (totRaw !== "") {
        const tot = parseFloat(totRaw);
        const attOk = attRaw === "" || parseFloat(attRaw) >= SCORE_LIMITS.attitude.minPass;
        if (tot >= SCORE_LIMITS.total.minPass && attOk) {
            msgs.push(`<span class="tag tag-emerald">Đạt chuẩn tuyển dụng (≥ 75đ)</span>`);
        } else {
            msgs.push(`<span class="tag" style="background:var(--rose-bg);color:var(--rose-text);border:1px solid var(--rose-border);">Chưa đạt chuẩn (cần ≥ 75đ &amp; Thái độ ≥ 20đ)</span>`);
        }
    }
    badgeEl.innerHTML = msgs.join(" ");
}

function selectCandidateForEvaluation(candId) {
    activeEvalCandidateId = candId;
    const cand = candidatesList.find(c => c.id === candId);
    if (!cand) return;

    const kit = buildKitForCandidate(cand);
    document.getElementById("sheet-cand-name").textContent = `${cand.name} — Vị trí ứng tuyển: ${cand.position}`;
    document.getElementById("sheet-role-override").value = kit.profile.isUnmapped ? "UNMAPPED" : kit.profile.key;
    document.getElementById("eval-pass-rule").textContent = kit.profile.passRule;

    const warnBox = document.getElementById("sheet-role-unmapped-warn");
    if (kit.profile.isUnmapped) {
        warnBox.innerHTML = `<strong>Lưu ý:</strong> Chức danh <em>“${escapeHtml(cand.position)}”</em> chưa khớp bộ đề chuẩn nào. Hãy chọn bộ đề phù hợp ở mục <strong>Bộ đề ghép theo vị trí</strong> phía trên hoặc thêm vị trí đặc thù mới.`;
        warnBox.classList.remove("hidden");
    } else {
        warnBox.classList.add("hidden");
    }

    document.getElementById("sheet-cand-meta").innerHTML = `
        <div class="subcard"><div class="text-muted">Năm sinh / Điện thoại</div><div class="font-semibold">${escapeHtml(cand.dob || "—")} • ${escapeHtml(cand.phone || "—")}</div></div>
        <div class="subcard"><div class="text-muted">Địa chỉ</div><div class="font-semibold">${escapeHtml(cand.address || "—")}</div></div>
        <div class="subcard"><div class="text-muted">Người phỏng vấn / Kênh</div><div class="font-semibold">${escapeHtml(cand.interviewer || "—")} • ${escapeHtml(cand.channel || "—")}</div></div>
        <div class="subcard"><div class="text-muted">Ghi chú hồ sơ</div><div class="font-semibold">${escapeHtml(cand.note || "Không có")}</div></div>
    `;

    document.getElementById("sheet-role-portrait").innerHTML = `
        <div class="flex-between">
            <div class="font-bold text-navy">Chân dung chuẩn (${escapeHtml(kit.profile.deptName)} — ${escapeHtml(kit.profile.label)}):</div>
            ${!kit.profile.isUnmapped ? `<button type="button" data-action="edit-role" data-key="${escapeHtml(kit.profile.key)}" class="btn btn-white btn-sm no-print">Sửa bộ đề vị trí</button>` : ""}
        </div>
        <ul class="text-muted">${(kit.profile.traits || []).map(tr => `<li>${escapeHtml(tr)}</li>`).join("")}</ul>
    `;

    document.getElementById("eval-score-attitude").value = cand.scores.attitude ?? "";
    document.getElementById("eval-score-test").value = cand.scores.test ?? "";
    document.getElementById("eval-score-exp").value = cand.scores.exp ?? "";
    document.getElementById("eval-score-fit").value = cand.scores.fit ?? "";
    document.getElementById("eval-total-score").value = cand.totalScore ?? "";
    syncAllEvalRanges();

    document.getElementById("eval-rjp-done").checked = Boolean(cand.rjpDone);
    document.getElementById("eval-ref-summary").value = cand.refSummary || "";
    document.getElementById("eval-stage").value = cand.stage || "Đang đánh giá";
    document.getElementById("eval-reason").value = cand.reason || "";
    document.getElementById("eval-reason-print").textContent = cand.reason || "—";
    document.getElementById("eval-reviewer").value = cand.reviewer || cand.interviewer || "";

    const testContainer = document.getElementById("eval-tests-list");
    if (kit.tests.length === 0) {
        testContainer.innerHTML = `<div class="subcard text-xs text-muted">Vị trí này hiện chưa có bài kiểm tra viết. Bấm <strong>+ Thêm bài test</strong> nếu cần bổ sung.</div>`;
    } else {
        testContainer.innerHTML = kit.tests.map(t => {
            const tEval = (cand.testEvaluations && cand.testEvaluations[t.id]) || { score: "", note: "" };
            const tNum = parseFloat(tEval.score);
            const tSafeScore = Number.isFinite(tNum) ? Math.min(10, Math.max(0, tNum)) : 0;
            const tRawScore = Number.isFinite(tNum) ? tEval.score : "";
            return `
                <div class="subcard stack-sm text-xs">
                    <div class="flex-between">
                        <div>
                            <div class="flex-row-wrap">
                                <span class="font-bold text-navy">${escapeHtml(t.code)}</span>
                                ${t.isCustom ? `<span class="tag tag-emerald">Tự thêm</span>` : ""}
                                ${t.isEditedBuiltin ? `<span class="tag tag-amber">Đã sửa</span>` : ""}
                            </div>
                            <h4 class="h4-title">${escapeHtml(t.title)}</h4>
                        </div>
                        <div class="flex-row-wrap">
                            <span class="font-semibold">Điểm (0–10):</span>
                            <div class="score-control" style="width:210px;max-width:100%;">
                                <input type="range" id="test-range-${escapeHtml(t.id)}" data-sync-num="test-score-${escapeHtml(t.id)}" min="0" max="10" step="0.5" value="${tSafeScore}" class="score-range eval-live-input no-print" aria-label="Kéo điểm bài test">
                                <input type="number" id="test-score-${escapeHtml(t.id)}" data-sync-range="test-range-${escapeHtml(t.id)}" min="0" max="10" step="any" value="${escapeHtml(tRawScore)}" placeholder="0–10" class="input input-white score-num-input eval-live-input">
                            </div>
                            <button type="button" data-action="edit-test" data-id="${escapeHtml(t.id)}" class="btn btn-white btn-sm no-print">Sửa đề</button>
                        </div>
                    </div>
                    <div class="flex-row-wrap">
                        <span class="tag tag-amber">Thời gian: ${escapeHtml(t.duration)}</span>
                        <span class="tag tag-outline">Hình thức: ${escapeHtml(t.mode)}</span>
                    </div>
                    <div class="grid grid-cols-1 md-grid-cols-2">
                        <div class="card" style="padding:0.75rem;">
                            <div class="font-bold" style="margin-bottom:0.25rem;">Tình huống / Dữ liệu cung cấp</div>
                            <ul class="text-muted">${(t.data || []).map(x => `<li>${escapeHtml(x)}</li>`).join("")}</ul>
                        </div>
                        <div class="card" style="padding:0.75rem;">
                            <div class="font-bold" style="margin-bottom:0.25rem;">Yêu cầu &amp; Tiêu chí chấm điểm</div>
                            <ul class="text-muted">
                                ${(t.tasks || []).map(x => `<li>${escapeHtml(x)}</li>`).join("")}
                                ${(t.evaluation || []).map(x => `<li style="color:var(--amber-text);font-weight:600;">${escapeHtml(x)}</li>`).join("")}
                            </ul>
                        </div>
                    </div>
                    <textarea id="test-note-${escapeHtml(t.id)}" rows="2" placeholder="Nhận xét chất lượng bài làm thực tế..." class="textarea input-white eval-live-input print-hide-input">${escapeHtml(tEval.note)}</textarea>
                    <div id="test-note-print-${escapeHtml(t.id)}" class="print-mirror">${escapeHtml(tEval.note || "—")}</div>
                </div>
            `;
        }).join("");
    }

    const qContainer = document.getElementById("eval-questions-list");
    if (kit.questions.length === 0) {
        qContainer.innerHTML = `<div class="subcard text-xs text-muted">Chưa có câu hỏi phỏng vấn cho bộ đề này. Bấm <strong>+ Thêm câu hỏi</strong> để tạo mới.</div>`;
    } else {
        qContainer.innerHTML = kit.questions.map((q, idx) => {
            const qEntry = (cand.questionNotes && cand.questionNotes[q.id]) || { score: "", note: "" };
            const qNum = parseFloat(qEntry.score);
            const qSafeScore = Number.isFinite(qNum) ? Math.min(10, Math.max(0, qNum)) : 0;
            const qRawScore = Number.isFinite(qNum) ? qEntry.score : "";
            return `
                <div class="subcard stack-xs">
                    <div class="flex-between">
                        <div class="flex-row-wrap text-xs">
                            <span class="tag ${q.round === "PHONE" ? "tag-amber" : "tag-soft"}">${q.round === "PHONE" ? "Sơ bộ điện thoại" : "Phỏng vấn 1-1"}</span>
                            ${q.isCustom ? `<span class="tag tag-emerald">Tự thêm</span>` : ""}
                            ${q.isEditedBuiltin ? `<span class="tag tag-amber">Đã sửa</span>` : ""}
                            <span class="font-bold">Câu ${idx + 1}: ${escapeHtml(q.title)}</span>
                        </div>
                        <div class="flex-row-wrap">
                            <span class="text-xs font-semibold">Điểm (0–10):</span>
                            <div class="score-control" style="width:210px;max-width:100%;">
                                <input type="range" id="q-range-${escapeHtml(q.id)}" data-sync-num="q-score-${escapeHtml(q.id)}" min="0" max="10" step="0.5" value="${qSafeScore}" class="score-range eval-live-input no-print" aria-label="Kéo điểm câu hỏi">
                                <input type="number" id="q-score-${escapeHtml(q.id)}" data-sync-range="q-range-${escapeHtml(q.id)}" min="0" max="10" step="any" value="${escapeHtml(qRawScore)}" placeholder="0–10" class="input input-white score-num-input eval-live-input">
                            </div>
                            <button type="button" data-action="edit-q" data-id="${escapeHtml(q.id)}" class="btn btn-white btn-sm no-print">Sửa câu hỏi</button>
                        </div>
                    </div>
                    <div class="text-sm font-semibold">“${escapeHtml(q.q)}”</div>
                    <div class="grid grid-cols-1 md-grid-cols-2 text-xxs">
                        <div class="box-emerald"><strong>Đạt:</strong> ${escapeHtml(q.pass)}</div>
                        <div class="box-rose"><strong>Không đạt:</strong> ${escapeHtml(q.fail)}</div>
                    </div>
                    <textarea id="q-note-${escapeHtml(q.id)}" rows="2" placeholder="Ghi chú câu trả lời thực tế của ứng viên theo STAR..." class="textarea input-white eval-live-input print-hide-input">${escapeHtml(qEntry.note)}</textarea>
                    <div id="q-note-print-${escapeHtml(q.id)}" class="print-mirror">${escapeHtml(qEntry.note || "—")}</div>
                </div>
            `;
        }).join("");
    }

    updateLiveEvaluationFeedback(cand);
    document.querySelectorAll("#print-sheet-area input.score-range").forEach(paintScoreRange);
}

function collectCurrentFormIntoCandidate(cand) {
    const nowTs = Date.now();
    cand.scores = {
        attitude: document.getElementById("eval-score-attitude").value,
        test: document.getElementById("eval-score-test").value,
        exp: document.getElementById("eval-score-exp").value,
        fit: document.getElementById("eval-score-fit").value
    };
    cand.totalScore = document.getElementById("eval-total-score").value;
    cand.rjpDone = document.getElementById("eval-rjp-done").checked;
    cand.refSummary = document.getElementById("eval-ref-summary").value.trim();
    cand.stage = document.getElementById("eval-stage").value;
    cand.reason = document.getElementById("eval-reason").value.trim();
    cand.reviewer = document.getElementById("eval-reviewer").value.trim();
    if (cand.reviewer) cand.interviewer = cand.reviewer;
    cand.updatedAtTs = nowTs;
    cand.updatedAt = formatDateTime(nowTs);

    const mirrorReason = document.getElementById("eval-reason-print");
    if (mirrorReason) mirrorReason.textContent = cand.reason || "—";

    const kit = buildKitForCandidate(cand);
    if (!cand.testEvaluations) cand.testEvaluations = {};
    kit.tests.forEach(t => {
        const scEl = document.getElementById(`test-score-${t.id}`);
        const ntEl = document.getElementById(`test-note-${t.id}`);
        const noteVal = ntEl ? ntEl.value.trim() : "";
        cand.testEvaluations[t.id] = { score: scEl ? scEl.value : "", note: noteVal };
        const m = document.getElementById(`test-note-print-${t.id}`);
        if (m) m.textContent = noteVal || "—";
    });

    if (!cand.questionNotes) cand.questionNotes = {};
    kit.questions.forEach(q => {
        const scEl = document.getElementById(`q-score-${q.id}`);
        const ntEl = document.getElementById(`q-note-${q.id}`);
        const noteVal = ntEl ? ntEl.value.trim() : "";
        cand.questionNotes[q.id] = { score: scEl ? scEl.value : "", note: noteVal };
        const m = document.getElementById(`q-note-print-${q.id}`);
        if (m) m.textContent = noteVal || "—";
    });
}

function paintScoreRange(rangeEl) {
    if (!rangeEl) return;
    const maxV = parseFloat(rangeEl.max || "100") || 100;
    const val = Math.min(maxV, Math.max(0, parseFloat(rangeEl.value) || 0));
    const pct = Math.round((val / maxV) * 1000) / 10;
    rangeEl.style.setProperty("--pct", `${pct}%`);
}

function syncRangeFromNumEl(numEl) {
    if (!numEl || !numEl.dataset.syncRange) return;
    const rangeEl = document.getElementById(numEl.dataset.syncRange);
    if (!rangeEl) return;
    const v = parseFloat(numEl.value);
    const maxV = parseFloat(rangeEl.max || "100");
    rangeEl.value = Number.isNaN(v) ? 0 : Math.min(maxV, Math.max(0, v));
    paintScoreRange(rangeEl);
}

function syncAllEvalRanges(skipRangeId = "") {
    ["eval-score-attitude", "eval-score-test", "eval-score-exp", "eval-score-fit", "eval-total-score"].forEach(id => {
        const numEl = document.getElementById(id);
        if (!numEl) return;
        if (skipRangeId && numEl.dataset.syncRange === skipRangeId) {
            paintScoreRange(document.getElementById(skipRangeId));
            return;
        }
        syncRangeFromNumEl(numEl);
    });
}

function handleFourScoreChange(skipRangeId = "", immediateSave = false) {
    const aRaw = document.getElementById("eval-score-attitude").value;
    const tRaw = document.getElementById("eval-score-test").value;
    const eRaw = document.getElementById("eval-score-exp").value;
    const fRaw = document.getElementById("eval-score-fit").value;
    const hasAny = aRaw !== "" || tRaw !== "" || eRaw !== "" || fRaw !== "";
    const sum = Math.round(((parseFloat(aRaw) || 0) + (parseFloat(tRaw) || 0) + (parseFloat(eRaw) || 0) + (parseFloat(fRaw) || 0)) * 10) / 10;
    document.getElementById("eval-total-score").value = hasAny ? sum : "";
    syncAllEvalRanges(skipRangeId);
    autoSaveDraft(immediateSave);
}

let draftPersistTimer = null;

function autoSaveDraft(immediate = false) {
    const cand = candidatesList.find(c => c.id === activeEvalCandidateId);
    if (!cand) return;
    collectCurrentFormIntoCandidate(cand);
    updateLiveEvaluationFeedback(cand);
    if (immediate) {
        if (draftPersistTimer) {
            clearTimeout(draftPersistTimer);
            draftPersistTimer = null;
        }
        persistData(false);
    } else {
        if (draftPersistTimer) clearTimeout(draftPersistTimer);
        draftPersistTimer = setTimeout(() => {
            draftPersistTimer = null;
            persistData(false);
        }, 200);
    }
}

function saveCandidateEvaluation() {
    const cand = candidatesList.find(c => c.id === activeEvalCandidateId);
    if (!cand) return;
    if (!document.getElementById("score-validation-msg").classList.contains("hidden")) {
        notify("Có điểm nhập vượt ngưỡng cho phép, vui lòng kiểm tra lại trước khi lưu.", "error");
        return;
    }
    collectCurrentFormIntoCandidate(cand);
    persistData(true, `Lưu phiếu chấm điểm: ${cand.name}`);
    renderCandidatesList();
    populateEvalSelector();
    notify(`Đã lưu phiếu chấm điểm của ứng viên ${cand.name}.`);
}

/* =====================================================================
   MODAL KHÔI PHỤC 7 NGÀY & TỰ ĐỘNG SAO LƯU
   ===================================================================== */
async function openRestoreModal() {
    const cfg = getCloudConfig();
    document.getElementById("cloud-endpoint-input").value = cfg.mode === "firebase" ? cfg.endpoint : "";

    const listEl = document.getElementById("restore-modal-list");
    const noteEl = document.getElementById("cloud-status-note");
    openModal("restore-modal");
    listEl.innerHTML = `<div class="subcard text-xs text-muted" style="text-align:center;">Đang tải các mốc sao lưu trong 7 ngày...</div>`;

    let localPoints = [];
    try {
        const snapRaw = localStorage.getItem(SNAPSHOTS_KEY);
        localPoints = filterWithinSevenDays(snapRaw ? JSON.parse(snapRaw) : []).map(item => ({
            ...item,
            sourceLabel: "Trình duyệt này"
        }));
    } catch (_) {}

    let cloudPoints = [];
    const cloudResult = await fetchCloudSnapshots();
    if (cloudResult.ok) {
        noteEl.textContent = cloudResult.mode === "python"
            ? "Đang đồng bộ trực tiếp vào SQLite Python & lưu dự phòng 7 ngày."
            : "Đã bật tự động sao lưu lên Cloud & trình duyệt (giữ trong 7 ngày).";
        const srcTag = cloudResult.mode === "python" ? "CSDL Python (SQLite)" : "Kho Cloud công ty";
        cloudPoints = cloudResult.items.map(item => ({ ...item, sourceLabel: srcTag }));
    } else {
        noteEl.textContent = cloudResult.reason;
    }

    const mergedMap = new Map();
    [...cloudPoints, ...localPoints].forEach(pt => {
        if (pt && pt.timestamp && !mergedMap.has(pt.timestamp)) {
            mergedMap.set(pt.timestamp, pt);
        }
    });

    cachedRestorePoints = filterWithinSevenDays(Array.from(mergedMap.values()))
        .sort((a, b) => Number(b.timestamp) - Number(a.timestamp));

    if (cachedRestorePoints.length === 0) {
        listEl.innerHTML = `<div class="box-amber text-xs" style="text-align:center;">Chưa có bản sao lưu nào trong 7 ngày gần nhất.</div>`;
        return;
    }

    listEl.innerHTML = cachedRestorePoints.map((pt, idx) => `
        <div class="subcard flex-between">
            <div>
                <div class="flex-row-wrap">
                    <span class="text-xs font-bold">${escapeHtml(pt.label)}</span>
                    <span class="tag tag-soft">${escapeHtml(pt.sourceLabel)} • ${escapeHtml(pt.device || "Thiết bị")}</span>
                </div>
                <div class="text-xxs text-muted">${escapeHtml(pt.savedAt)} • ${Number(pt.count || 0)} ứng viên</div>
            </div>
            <button type="button" data-action="apply-restore" data-idx="${idx}" class="btn btn-primary btn-sm">Khôi phục</button>
        </div>
    `).join("");
}

function applyRestorePoint(index) {
    const chosen = cachedRestorePoints[index];
    if (!chosen || !Array.isArray(chosen.data)) return;

    askConfirm(
        "Khôi phục mốc sao lưu",
        `Khôi phục dữ liệu mốc ${chosen.savedAt} (${chosen.count || chosen.data.length} ứng viên)? Hệ thống sẽ lưu dự phòng trạng thái hiện tại trước khi khôi phục.`,
        () => {
            saveLocalSnapshot("Dự phòng trước khi khôi phục");
            if (chosen.customBank) {
                customRoles = (chosen.customBank.roles || []).map(migrateCustomRole);
                customQuestions = (chosen.customBank.questions || []).map(migrateCustomEntity);
                customTests = (chosen.customBank.tests || []).map(migrateCustomEntity);
                const ov = chosen.customBank.overrides || {};
                builtinOverrides = {
                    roles: Array.isArray(ov.roles) ? ov.roles : [],
                    questions: Array.isArray(ov.questions) ? ov.questions : [],
                    tests: Array.isArray(ov.tests) ? ov.tests : []
                };
            }
            candidatesList = JSON.parse(JSON.stringify(chosen.data)).map(migrateCandidateRecord);
            deletedIds = chosen.deletedIds || {};
            nextSyncForceRestore = true;
            persistData(true, `Khôi phục mốc ${chosen.savedAt}`);
            refreshAllViewsAfterSync();
            closeModal("restore-modal");
            notify(`Đã khôi phục dữ liệu mốc ${chosen.savedAt}.`);
        }
    );
}

/* =====================================================================
   LÀM MỚI GIAO DIỆN & KHỞI TẠO SỰ KIỆN
   ===================================================================== */
function refreshAllViewsAfterSync() {
    updateRoleCountStat();
    populateRoleDropdowns();
    refreshCandidateCounter();
    tabDirtyState["tab-process"] = true;
    tabDirtyState["tab-bank"] = true;
    tabDirtyState["tab-candidates"] = true;
    tabDirtyState["tab-scoring"] = true;
    if (currentTabId === "tab-process") {
        renderPortraitsTable();
        tabDirtyState["tab-process"] = false;
    } else if (currentTabId === "tab-bank") {
        renderQuestionsBank();
        renderTestsBank();
        tabDirtyState["tab-bank"] = false;
    } else if (currentTabId === "tab-candidates") {
        renderCandidatesList();
        tabDirtyState["tab-candidates"] = false;
    } else if (currentTabId === "tab-scoring") {
        populateEvalSelector();
        if (activeEvalCandidateId && candidatesList.some(c => c.id === activeEvalCandidateId)) {
            selectCandidateForEvaluation(activeEvalCandidateId);
        } else if (candidatesList.length > 0) {
            selectCandidateForEvaluation(candidatesList[0].id);
        }
        tabDirtyState["tab-scoring"] = false;
    }
}

function bindEvents() {
    const backHrBtn = document.getElementById("btn-back-hr");
    if (backHrBtn && !window.location.origin.startsWith("http")) {
        const cfg = typeof APP_CONFIG !== "undefined" && APP_CONFIG ? APP_CONFIG : {};
        backHrBtn.href = String(cfg.hrEndpoint || "http://127.0.0.1:8090") + "/";
    }

    document.querySelectorAll(".nav-tab[data-tab]").forEach(btn => {
        btn.addEventListener("click", () => switchTab(btn.getAttribute("data-tab")));
    });

    document.getElementById("btn-open-restore").addEventListener("click", openRestoreModal);
    const accBtn = document.getElementById("btn-td-account");
    if (accBtn) accBtn.addEventListener("click", toggleTdAccountMenu);
    const renameMenuBtn = document.getElementById("btn-td-rename");
    if (renameMenuBtn) renameMenuBtn.addEventListener("click", () => openTdAccountModal("username"));
    const chpassMenuBtn = document.getElementById("btn-td-chpass");
    if (chpassMenuBtn) chpassMenuBtn.addEventListener("click", () => openTdAccountModal("password"));
    const deleteMenuBtn = document.getElementById("btn-td-delete-acc");
    if (deleteMenuBtn) deleteMenuBtn.addEventListener("click", () => openTdAccountModal("delete"));
    const logoutBtn = document.getElementById("btn-td-logout");
    if (logoutBtn) logoutBtn.addEventListener("click", () => { closeTdAccountMenu(); handleTdLogout(); });
    document.querySelectorAll("[data-td-acc-tab]").forEach(btn => {
        btn.addEventListener("click", () => switchTdAccountModalTab(btn.getAttribute("data-td-acc-tab")));
    });
    const tdRenameForm = document.getElementById("td-rename-form");
    if (tdRenameForm) tdRenameForm.addEventListener("submit", handleTdRenameSubmit);
    const tdChpassForm = document.getElementById("td-chpass-form");
    if (tdChpassForm) tdChpassForm.addEventListener("submit", handleTdChangePassSubmit);
    const tdDeleteForm = document.getElementById("td-delete-form");
    if (tdDeleteForm) tdDeleteForm.addEventListener("submit", handleTdDeleteAccountSubmit);
    document.addEventListener("click", e => {
        const wrap = document.getElementById("td-account-wrap");
        if (wrap && !wrap.contains(e.target)) closeTdAccountMenu();
    });
    document.addEventListener("keydown", e => {
        if (e.key === "Escape") closeTdAccountMenu();
    });

    document.getElementById("unlock-form").addEventListener("submit", handleTdLoginSubmit);
    const tdRegForm = document.getElementById("td-register-form");
    if (tdRegForm) tdRegForm.addEventListener("submit", handleTdRegisterSubmit);
    document.querySelectorAll("[data-td-auth]").forEach(btn => {
        btn.addEventListener("click", () => switchTdAuthTab(btn.getAttribute("data-td-auth")));
    });

    document.querySelectorAll("[data-open-builder]").forEach(btn => {
        btn.addEventListener("click", () => openCustomBuilderModal(btn.getAttribute("data-open-builder")));
    });

    document.querySelectorAll("[data-builder-mode]").forEach(btn => {
        btn.addEventListener("click", () => switchBuilderMode(btn.getAttribute("data-builder-mode")));
    });
    document.querySelectorAll("[data-close-modal]").forEach(btn => {
        btn.addEventListener("click", () => closeModal(btn.getAttribute("data-close-modal")));
    });
    document.querySelectorAll(".modal-backdrop").forEach(backdrop => {
        backdrop.addEventListener("click", e => {
            if (e.target === backdrop) backdrop.classList.add("hidden");
        });
    });
    document.addEventListener("keydown", e => {
        if (e.key === "Escape") {
            document.querySelectorAll(".modal-backdrop").forEach(m => m.classList.add("hidden"));
        }
    });

    document.getElementById("confirm-modal-cancel").addEventListener("click", () => {
        confirmCallback = null;
        closeModal("confirm-modal");
    });
    document.getElementById("confirm-modal-ok").addEventListener("click", () => {
        const fn = confirmCallback;
        confirmCallback = null;
        closeModal("confirm-modal");
        if (typeof fn === "function") fn();
    });

    document.getElementById("portrait-dept-filter").addEventListener("change", renderPortraitsTable);
    document.getElementById("subtab-btn-questions").addEventListener("click", () => switchBankSubtab("questions"));
    document.getElementById("subtab-btn-tests").addEventListener("click", () => switchBankSubtab("tests"));
    const debounceFn = (fn, ms = 120) => {
        let timer = null;
        return (...args) => {
            if (timer) clearTimeout(timer);
            timer = setTimeout(() => fn(...args), ms);
        };
    };
    document.getElementById("q-search-input").addEventListener("input", debounceFn(renderQuestionsBank, 120));
    document.getElementById("q-role-select").addEventListener("change", renderQuestionsBank);
    document.getElementById("q-round-select").addEventListener("change", renderQuestionsBank);
    document.getElementById("t-search-input").addEventListener("input", debounceFn(renderTestsBank, 120));
    document.getElementById("t-role-select").addEventListener("change", renderTestsBank);

    document.getElementById("builder-form-ROLE").addEventListener("submit", handleSaveCustomRole);
    document.getElementById("builder-form-QUESTION").addEventListener("submit", handleSaveCustomQuestion);
    document.getElementById("builder-form-TEST").addEventListener("submit", handleSaveCustomTest);

    document.getElementById("excel-file-input").addEventListener("change", handleExcelImport);
    document.getElementById("btn-open-cv-scan").addEventListener("click", openCvScanModal);
    document.getElementById("btn-fill-from-cv").addEventListener("click", openCvScanModal);
    document.getElementById("cv-file-input").addEventListener("change", e => handleCvFileSelected(e.target.files && e.target.files[0]));
    document.getElementById("cv-camera-input").addEventListener("change", e => handleCvFileSelected(e.target.files && e.target.files[0]));
    const cvDropzone = document.getElementById("cv-dropzone");
    cvDropzone.addEventListener("dragover", e => { e.preventDefault(); cvDropzone.classList.add("is-dragover"); });
    cvDropzone.addEventListener("dragleave", () => cvDropzone.classList.remove("is-dragover"));
    cvDropzone.addEventListener("drop", e => {
        e.preventDefault();
        cvDropzone.classList.remove("is-dragover");
        const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
        if (f) handleCvFileSelected(f);
    });
    document.getElementById("btn-parse-pasted-cv").addEventListener("click", () => {
        handleCvTextParse(document.getElementById("cv-paste-text").value);
    });
    document.getElementById("btn-cv-fill-form").addEventListener("click", () => {
        document.getElementById("inp-cand-name").value = document.getElementById("cv-res-name").value;
        document.getElementById("inp-cand-phone").value = document.getElementById("cv-res-phone").value;
        const emailVal = document.getElementById("cv-res-email") ? document.getElementById("cv-res-email").value : "";
        const eduVal = document.getElementById("cv-res-edu") ? document.getElementById("cv-res-edu").value : "";
        const expVal = document.getElementById("cv-res-exp") ? document.getElementById("cv-res-exp").value : "";
        if (document.getElementById("inp-cand-email")) document.getElementById("inp-cand-email").value = emailVal;
        if (document.getElementById("inp-cand-edu")) document.getElementById("inp-cand-edu").value = eduVal;
        if (document.getElementById("inp-cand-exp")) document.getElementById("inp-cand-exp").value = expVal;
        document.getElementById("inp-cand-dob").value = document.getElementById("cv-res-dob").value;
        document.getElementById("inp-cand-address").value = document.getElementById("cv-res-address").value;
        document.getElementById("inp-cand-position").value = document.getElementById("cv-res-position").value;
        document.getElementById("inp-cand-channel").value = document.getElementById("cv-res-channel").value;
        document.getElementById("inp-cand-note").value = document.getElementById("cv-res-note").value;
        closeModal("cv-scan-modal");
        notify("Đã điền đầy đủ thông tin sang form — hãy kiểm tra và bấm Thêm vào danh sách.");
    });
    document.getElementById("cv-result-form").addEventListener("submit", handleCvResultSave);
    document.getElementById("btn-download-sample").addEventListener("click", downloadSampleExcel);
    document.getElementById("btn-export-excel").addEventListener("click", exportCandidatesExcel);
    document.getElementById("candidate-form").addEventListener("submit", handleCreateCandidate);
    document.getElementById("edit-candidate-form").addEventListener("submit", handleEditCandidateSubmit);
    const ceForm = document.getElementById("cand-email-form");
    if (ceForm) {
        ceForm.addEventListener("submit", handleCandidateEmailSubmit);
        ceForm.addEventListener("input", renderCandidateEmailPreview);
        const ceType = document.getElementById("ce-type");
        if (ceType) {
            ceType.addEventListener("change", () => {
                syncCandidateEmailFieldsVisibility();
                renderCandidateEmailPreview();
            });
        }
    }

    document.getElementById("btn-toggle-analytics").addEventListener("click", () => {
        const box = document.getElementById("analytics-breakdown");
        const isHidden = box.classList.toggle("hidden");
        document.getElementById("btn-toggle-analytics").textContent = isHidden
            ? "Xem chi tiết theo kênh & vị trí"
            : "Ẩn chi tiết phân tích";
    });

    let candFilterTimer = null;
    document.getElementById("cand-filter-text").addEventListener("input", () => {
        if (candFilterTimer) clearTimeout(candFilterTimer);
        candFilterTimer = setTimeout(() => { tableState.page = 1; renderCandidatesList(); }, 120);
    });
    document.addEventListener("keydown", e => {
        if (e.key === "Escape") {
            const modals = Array.from(document.querySelectorAll(".modal-backdrop:not(.hidden)"));
            if (modals.length > 0) closeModal(modals[modals.length - 1].id);
        }
    });
    document.getElementById("cand-filter-stage").addEventListener("change", () => { tableState.page = 1; renderCandidatesList(); });
    document.getElementById("cand-page-size").addEventListener("change", () => { tableState.page = 1; renderCandidatesList(); });
    document.getElementById("btn-clear-all").addEventListener("click", () => {
        askConfirm(
            "Xóa toàn bộ danh sách ứng viên",
            `Bạn chắc chắn muốn xóa toàn bộ ${candidatesList.length} ứng viên hiện tại? (Có thể khôi phục trong 7 ngày)`,
            () => {
                saveLocalSnapshot("Trước khi xóa toàn bộ danh sách");
                const nowTs = Date.now();
                candidatesList.forEach(c => { deletedIds[c.id] = nowTs; });
                candidatesList = [];
                activeEvalCandidateId = null;
                persistData(true, "Xóa toàn bộ danh sách");
                renderCandidatesList();
                populateEvalSelector();
                notify("Đã xóa toàn bộ danh sách ứng viên.");
            }
        );
    });

    document.getElementById("candidates-pagination").addEventListener("click", e => {
        if (e.target.id === "btn-page-prev" && tableState.page > 1) {
            tableState.page--;
            renderCandidatesList();
        } else if (e.target.id === "btn-page-next") {
            tableState.page++;
            renderCandidatesList();
        }
    });

    const candTableWrap = document.getElementById("candidates-table-wrapper");
    candTableWrap.addEventListener("click", e => {
        const th = e.target.closest("th.sortable");
        if (th) {
            const col = th.getAttribute("data-sort");
            if (tableState.sortBy === col) tableState.sortDir = tableState.sortDir === "asc" ? "desc" : "asc";
            else { tableState.sortBy = col; tableState.sortDir = col === "name" ? "asc" : "desc"; }
            renderCandidatesList();
            return;
        }
        const btn = e.target.closest("[data-action]");
        if (!btn) return;
        const action = btn.getAttribute("data-action");
        const id = btn.getAttribute("data-id");
        if (action === "open-eval") {
            activeEvalCandidateId = id;
            switchTab("tab-scoring");
        } else if (action === "email-cand") {
            openCandidateEmailModal(id);
        } else if (action === "edit-cand") {
            openEditCandidateModal(id);
        } else if (action === "delete-cand") {
            const target = candidatesList.find(c => c.id === id);
            askConfirm(
                "Xóa hồ sơ ứng viên",
                `Xác nhận xóa ứng viên "${target ? target.name : id}" khỏi danh sách?`,
                () => {
                    deletedIds[id] = Date.now();
                    candidatesList = candidatesList.filter(c => c.id !== id);
                    if (activeEvalCandidateId === id) {
                        activeEvalCandidateId = candidatesList.length > 0 ? candidatesList[0].id : null;
                    }
                    persistData(true, target ? `Xóa ứng viên ${target.name}` : "Xóa ứng viên");
                    renderCandidatesList();
                    populateEvalSelector();
                    notify("Đã xóa ứng viên.");
                }
            );
        }
    });
    candTableWrap.addEventListener("change", e => {
        const sel = e.target.closest("[data-action='stage-inline']");
        if (!sel) return;
        const id = sel.getAttribute("data-id");
        const cand = candidatesList.find(c => c.id === id);
        if (!cand) return;
        const nowTs = Date.now();
        cand.stage = sel.value;
        cand.updatedAtTs = nowTs;
        cand.updatedAt = formatDateTime(nowTs);
        persistData(true, `Đổi giai đoạn ${cand.name}: ${cand.stage}`);
        renderCandidatesList();
    });

    document.getElementById("portraits-grid").addEventListener("click", e => {
        const btn = e.target.closest("[data-action]");
        if (!btn) return;
        const action = btn.getAttribute("data-action");
        const key = btn.getAttribute("data-key");
        const role = getAllRoleProfiles().find(r => r.key === key);
        if (!role) return;
        if (action === "edit-role") {
            openCustomBuilderModal("ROLE", null, role);
        } else if (action === "reset-role") {
            askConfirm("Khôi phục vị trí mặc định", `Khôi phục nội dung gốc cho vị trí "${role.label}"?`, () => {
                resetBuiltinOverride("roles", key);
                persistData(true, `Khôi phục gốc vị trí: ${role.label}`);
                refreshAllViewsAfterSync();
                notify(`Đã khôi phục nội dung mặc định cho "${role.label}".`);
            });
        } else if (action === "delete-role" && role.isCustom) {
            askConfirm(
                "Xóa vị trí đặc thù",
                `Xóa vị trí "${role.label}" cùng các câu hỏi và bài test gắn với vị trí này?`,
                () => {
                    const nowTs = Date.now();
                    deletedIds[role.key] = nowTs;
                    customQuestions.filter(q => q.roleKey === key).forEach(q => { deletedIds[q.id] = nowTs; });
                    customTests.filter(t => t.roleKey === key).forEach(t => { deletedIds[t.id] = nowTs; });
                    customRoles = customRoles.filter(r => r.key !== key);
                    customQuestions = customQuestions.filter(q => q.roleKey !== key);
                    customTests = customTests.filter(t => t.roleKey !== key);
                    persistData(true, `Xóa vị trí đặc thù: ${role.label}`);
                    refreshAllViewsAfterSync();
                    notify(`Đã xóa vị trí "${role.label}".`);
                }
            );
        }
    });

    document.getElementById("bank-questions-container").addEventListener("click", e => {
        const btn = e.target.closest("[data-action]");
        if (!btn) return;
        const action = btn.getAttribute("data-action");
        if (action === "unhide-all-q") {
            (builtinOverrides.questions || []).forEach(ov => {
                if (ov && ov.isHidden) { ov.isHidden = false; ov.updatedAtTs = Date.now(); }
            });
            persistData(true, "Hiện lại câu hỏi mặc định");
            refreshAllViewsAfterSync();
            notify("Đã hiện lại các câu hỏi mặc định đã ẩn.");
            return;
        }
        const id = btn.getAttribute("data-id");
        const q = getAllInterviewQuestions().find(x => x.id === id);
        if (!q) return;
        if (action === "copy-q") copyTextSafe(`${q.title}: ${q.q}`);
        else if (action === "edit-q") openCustomBuilderModal("QUESTION", null, q);
        else if (action === "reset-q") {
            askConfirm("Khôi phục câu hỏi gốc", `Khôi phục câu hỏi "${q.title}" về nội dung mặc định?`, () => {
                resetBuiltinOverride("questions", id);
                persistData(true, `Khôi phục gốc câu hỏi: ${q.title}`);
                refreshAllViewsAfterSync();
                notify("Đã khôi phục câu hỏi về mặc định.");
            });
        } else if (action === "delete-q") {
            const msg = q.isCustom
                ? `Xác nhận xóa câu hỏi "${q.title}"?`
                : `Ẩn câu hỏi mặc định "${q.title}" khỏi ngân hàng và phiếu chấm?`;
            askConfirm(q.isCustom ? "Xóa câu hỏi" : "Ẩn câu hỏi mặc định", msg, () => {
                if (q.isCustom) { deletedIds[id] = Date.now(); customQuestions = customQuestions.filter(x => x.id !== id); }
                else hideBuiltinItem("questions", id);
                persistData(true, `Xóa câu hỏi: ${q.title}`);
                refreshAllViewsAfterSync();
                notify(q.isCustom ? "Đã xóa câu hỏi." : "Đã ẩn câu hỏi khỏi bộ đề.");
            });
        }
    });

    document.getElementById("bank-tests-container").addEventListener("click", e => {
        const btn = e.target.closest("[data-action]");
        if (!btn) return;
        const action = btn.getAttribute("data-action");
        if (action === "unhide-all-test") {
            (builtinOverrides.tests || []).forEach(ov => {
                if (ov && ov.isHidden) { ov.isHidden = false; ov.updatedAtTs = Date.now(); }
            });
            persistData(true, "Hiện lại bài test mặc định");
            refreshAllViewsAfterSync();
            notify("Đã hiện lại các bài test mặc định đã ẩn.");
            return;
        }
        const id = btn.getAttribute("data-id");
        const t = getAllPracticalTests().find(x => x.id === id);
        if (!t) return;
        if (action === "copy-test") {
            const txt = `${t.title}\nThời gian: ${t.duration}\nHình thức: ${t.mode}\n\nTình huống:\n${t.data.map(x => "- " + x).join("\n")}\n\nYêu cầu:\n${t.tasks.map(x => "- " + x).join("\n")}\n\nTiêu chí chấm điểm:\n${t.evaluation.map(x => "- " + x).join("\n")}`;
            copyTextSafe(txt);
        } else if (action === "edit-test") {
            openCustomBuilderModal("TEST", null, t);
        } else if (action === "reset-test") {
            askConfirm("Khôi phục bài test gốc", `Khôi phục bài test "${t.title}" về nội dung mặc định?`, () => {
                resetBuiltinOverride("tests", id);
                persistData(true, `Khôi phục gốc bài test: ${t.title}`);
                refreshAllViewsAfterSync();
                notify("Đã khôi phục bài test về mặc định.");
            });
        } else if (action === "delete-test") {
            const msg = t.isCustom
                ? `Xác nhận xóa bài kiểm tra "${t.title}"?`
                : `Ẩn bài kiểm tra mặc định "${t.title}" khỏi ngân hàng và phiếu chấm?`;
            askConfirm(t.isCustom ? "Xóa bài test" : "Ẩn bài test mặc định", msg, () => {
                if (t.isCustom) { deletedIds[id] = Date.now(); customTests = customTests.filter(x => x.id !== id); }
                else hideBuiltinItem("tests", id);
                persistData(true, `Xóa bài test: ${t.title}`);
                refreshAllViewsAfterSync();
                notify(t.isCustom ? "Đã xóa bài test." : "Đã ẩn bài test khỏi bộ đề.");
            });
        }
    });

    document.getElementById("print-sheet-area").addEventListener("click", e => {
        const btn = e.target.closest("[data-action]");
        if (!btn) return;
        const cand = candidatesList.find(c => c.id === activeEvalCandidateId);
        if (cand) collectCurrentFormIntoCandidate(cand);
        const action = btn.getAttribute("data-action");
        if (action === "edit-role") {
            const role = getAllRoleProfiles().find(r => r.key === btn.getAttribute("data-key"));
            if (role) openCustomBuilderModal("ROLE", null, role);
        } else if (action === "edit-test") {
            const t = getAllPracticalTests().find(x => x.id === btn.getAttribute("data-id"));
            if (t) openCustomBuilderModal("TEST", null, t);
        } else if (action === "edit-q") {
            const q = getAllInterviewQuestions().find(x => x.id === btn.getAttribute("data-id"));
            if (q) openCustomBuilderModal("QUESTION", null, q);
        }
    });

    document.getElementById("scoring-candidate-select").addEventListener("change", e => selectCandidateForEvaluation(e.target.value));
    document.getElementById("btn-back-to-list").addEventListener("click", () => switchTab("tab-candidates"));
    document.getElementById("btn-go-candidates").addEventListener("click", () => switchTab("tab-candidates"));
    document.getElementById("btn-edit-active-cand").addEventListener("click", () => {
        if (activeEvalCandidateId) openEditCandidateModal(activeEvalCandidateId);
    });
    document.getElementById("btn-print-sheet").addEventListener("click", () => {
        const cand = candidatesList.find(c => c.id === activeEvalCandidateId);
        if (cand) collectCurrentFormIntoCandidate(cand);
        window.print();
    });
    document.getElementById("btn-save-eval-top").addEventListener("click", saveCandidateEvaluation);
    document.getElementById("btn-save-eval-bottom").addEventListener("click", saveCandidateEvaluation);
    document.getElementById("sheet-role-override").addEventListener("change", e => {
        const cand = candidatesList.find(c => c.id === activeEvalCandidateId);
        if (!cand) return;
        const nowTs = Date.now();
        cand.roleKey = e.target.value;
        cand.updatedAtTs = nowTs;
        cand.updatedAt = formatDateTime(nowTs);
        persistData(false);
        selectCandidateForEvaluation(cand.id);
    });
    document.getElementById("btn-add-test-active").addEventListener("click", () => {
        const cand = candidatesList.find(c => c.id === activeEvalCandidateId);
        openCustomBuilderModal("TEST", cand ? cand.roleKey : null);
    });
    document.getElementById("btn-add-q-active").addEventListener("click", () => {
        const cand = candidatesList.find(c => c.id === activeEvalCandidateId);
        openCustomBuilderModal("QUESTION", cand ? cand.roleKey : null);
    });
    document.getElementById("btn-apply-suggested-test").addEventListener("click", e => {
        const val = e.currentTarget.dataset.suggestedVal;
        if (!val) return;
        document.getElementById("eval-score-test").value = val;
        handleFourScoreChange();
        notify(`Đã điền ${val}đ vào mục Chuyên môn & Bài test.`);
    });

    const fourScoreIds = new Set(["eval-score-attitude", "eval-score-test", "eval-score-exp", "eval-score-fit"]);
    const fourRangeIds = new Set(["eval-range-attitude", "eval-range-test", "eval-range-exp", "eval-range-fit"]);
    const handlePrintSheetEvent = (e, immediateSave) => {
        const tgt = e.target;
        if (!tgt) return;
        if (tgt.dataset && tgt.dataset.syncNum) {
            paintScoreRange(tgt);
            const numEl = document.getElementById(tgt.dataset.syncNum);
            if (numEl) numEl.value = tgt.value;
            if (fourRangeIds.has(tgt.id)) {
                handleFourScoreChange(tgt.id, immediateSave);
                return;
            }
            if (tgt.id === "eval-range-total" || tgt.classList.contains("eval-live-input")) {
                autoSaveDraft(immediateSave);
            }
            return;
        }
        if (tgt.dataset && tgt.dataset.syncRange) {
            syncRangeFromNumEl(tgt);
            if (fourScoreIds.has(tgt.id)) {
                handleFourScoreChange("", immediateSave);
                return;
            }
            if (tgt.id === "eval-total-score" || tgt.classList.contains("eval-live-input")) {
                autoSaveDraft(immediateSave);
            }
            return;
        }
        if (["eval-ref-summary", "eval-reason", "eval-reviewer"].includes(tgt.id) || tgt.classList.contains("eval-live-input")) {
            autoSaveDraft(immediateSave);
        } else if (tgt.id === "eval-rjp-done" || tgt.id === "eval-stage") {
            autoSaveDraft(true);
        }
    };
    const printSheetArea = document.getElementById("print-sheet-area");
    printSheetArea.addEventListener("input", e => handlePrintSheetEvent(e, false));
    printSheetArea.addEventListener("change", e => handlePrintSheetEvent(e, true));

    document.getElementById("btn-save-cloud-cfg").addEventListener("click", async () => {
        const endpoint = document.getElementById("cloud-endpoint-input").value.trim().replace(/\/+$/, "");
        saveCloudConfig({ endpoint, workspace: getSingleCompanyDefaults().workspace });
        const nextCfg = getCloudConfig();
        if (hasRemoteSync(nextCfg)) {
            const res = await syncWithCloud({ pushLocal: true, createCloudSnapshot: false });
            await openRestoreModal();
            const okMsg = nextCfg.mode === "python"
                ? "Đã chuyển về lưu trực tiếp trên SQLite Python và đồng bộ thành công."
                : "Đã lưu link Firebase và đồng bộ thành công.";
            notify(res.ok ? okMsg : (res.reason || "Không đồng bộ được."), res.ok ? "normal" : "error");
        } else {
            setSyncStatus("", "Lưu cục bộ");
            await openRestoreModal();
            notify("Đã chuyển sang chế độ chỉ lưu cục bộ.");
        }
    });

    document.getElementById("btn-sync-now").addEventListener("click", async () => {
        const res = await syncWithCloud({ pushLocal: true, createCloudSnapshot: true, snapshotLabel: "Đồng bộ thủ công" });
        await openRestoreModal();
        notify(res.ok ? "Đồng bộ & sao lưu thành công." : (res.reason || "Đồng bộ thất bại."), res.ok ? "normal" : "error");
    });

    document.getElementById("btn-manual-snapshot").addEventListener("click", async () => {
        saveLocalSnapshot("Sao lưu thủ công");
        if (hasRemoteSync(getCloudConfig())) {
            await syncWithCloud({ pushLocal: true, createCloudSnapshot: true, snapshotLabel: "Sao lưu thủ công" });
        }
        await openRestoreModal();
        notify("Đã tạo mốc sao lưu mới.");
    });

    document.getElementById("restore-modal-list").addEventListener("click", e => {
        const btn = e.target.closest("[data-action='apply-restore']");
        if (!btn) return;
        applyRestorePoint(Number(btn.getAttribute("data-idx")));
    });
}

/* =====================================================================
   KHỞI ĐỘNG ỨNG DỤNG
   ===================================================================== */
async function initApp() {
    window.addEventListener("beforeunload", flushCloudKeepaliveIfDirty);
    if (_tdBroadcast) {
        _tdBroadcast.onmessage = (ev) => handleExternalTdSyncSignal(ev.data);
    }
    window.addEventListener("storage", (ev) => {
        if (ev.key === _TD_SYNC_STORAGE_KEY && ev.newValue) {
            try { handleExternalTdSyncSignal(JSON.parse(ev.newValue)); } catch (_) {}
        }
    });
    let _lastTdVisRefresh = 0;
    document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "hidden") {
            flushCloudKeepaliveIfDirty();
        } else if (document.visibilityState === "visible") {
            const now = Date.now();
            if (now - _lastTdVisRefresh > 1200) {
                _lastTdVisRefresh = now;
                handleExternalTdSyncSignal({ source: "system", type: "visibility_refresh", ts: now });
            }
        }
    });

    try {
        localStorage.removeItem(LEGACY_PIN_HASH_KEY);
    } catch (_) {}

    bindEvents();
    await checkServerAuthStatus();
    if (serverAuthState.authenticated) {
        loadScopedLocalWorkspace(serverAuthState.company);
        hideTdLoginScreen();
    } else {
        clearInMemoryWorkspace();
        applyTdCompanyBranding();
        showTdLoginScreen("login");
    }

    updateRoleCountStat();
    populateRoleDropdowns();
    renderProcessTab();
    tabDirtyState["tab-process"] = false;
    refreshCandidateCounter();
    populateEvalSelector();

    if (hasRemoteSync(getCloudConfig())) {
        if (serverAuthState.authenticated) {
            await syncWithCloud({ pushLocal: false });
        }
        setInterval(() => {
            if (hasUnsavedCloudChanges && serverAuthState.authenticated) {
                syncWithCloud({ pushLocal: true, createCloudSnapshot: false, snapshotLabel: "Tự động sao lưu định kỳ" });
            }
        }, 5 * 60 * 1000);
    } else {
        setSyncStatus("", "Lưu cục bộ");
    }
}

window.addEventListener("DOMContentLoaded", initApp);
