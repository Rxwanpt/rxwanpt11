const ICONS = {
  dashboard: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/></svg>`,
  users: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>`,
  target: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>`,
  fileText: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>`,
  shield: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>`,
  clock: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>`,
  inbox: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/></svg>`,
  award: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="6"/><path d="M15.477 12.89 17 22l-5-3-5 3 1.523-9.11"/></svg>`,
  wallet: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/></svg>`,
  scale: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/></svg>`,
  barChart: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="20" x2="12" y2="10"/><line x1="18" y1="20" x2="18" y2="4"/><line x1="6" y1="20" x2="6" y2="16"/></svg>`,
  plus: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>`,
  search: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>`,
  refresh: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/><path d="M16 16h5v5"/></svg>`,
  upload: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>`,
  download: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>`,
  printer: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg>`,
  book: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg>`,
  external: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>`,
  send: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>`,
  trash: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>`,
};

function icon(name) {
  return ICONS[name] || "";
}

const state = {
  tab: "dashboard",
  month: new Date().toISOString().slice(0, 7),
  kpiMonths: [],
  employees: [],
  employeesLoaded: false,
  empPage: 1,
  reqPage: 1,
  candidateMap: {},
  kpiMap: {},
  payrollMap: {},
  rewardMap: {},
  docTemplates: {},
  dashCache: {},
  apiCache: {},
  _inFlight: {},
  _refreshPromise: null,
  renderToken: 0,
  initialDash: null,
  kpiViewMode: "matrix",
  kpiDeptFilter: "",
  kpiGradeFilter: "",
  contractStatusFilter: "",
  candidateStatusFilter: "",
  requestTypeFilter: "",
  requestStatusFilter: "",
  requestViewMode: "table",
  rewardCatFilter: "",
  reportTab: "annual_kpi",
  reportRdFilter: "",
  auth: { authenticated: false, username: "", source: "default" },
  company: null,
};

const BRANCHES = [
  "CN Mê Linh",
  "CN Thanh Trì",
  "CN Chương Mỹ",
  "CN Nam Định",
  "BP Hotline",
  "Phòng HCNS",
  "Ban Giám đốc",
];

const GENERIC_DEPARTMENTS = [
  "Ban Giám đốc",
  "Phòng HCNS",
  "Phòng Kinh doanh",
  "Phòng Kế toán",
  "Phòng Marketing",
  "Phòng Kỹ thuật / Vận hành",
  "BP Hotline",
];

const SUGGESTED_POSITIONS = [
  "Giám đốc",
  "Phó Giám đốc",
  "Quản lý chi nhánh",
  "Trưởng phòng",
  "Phó phòng",
  "Nhân viên Kinh doanh",
  "NV Hotline / CSKH",
  "Kế toán",
  "Hành chính - Nhân sự",
  "Marketing",
];

function getCompanyInfo() {
  const c = state.company || {};
  return {
    id: c.id || 1,
    slug: c.slug || "auto-dong-nam",
    name: c.name || "Hệ thống Quản trị Nhân sự",
    short_name: c.short_name || c.name || "Hệ thống HR",
    code_prefix: c.code_prefix || "NV-",
    address: c.address || "",
    hotline: c.hotline || "",
    director_name: c.director_name || "Tổng Giám đốc",
    work_hours: c.work_hours || "Thứ Hai – Thứ Bảy, 08:00 – 17:00",
  };
}

function isDefaultDongNamCompany() {
  return getCompanyInfo().slug === "auto-dong-nam";
}

function getDefaultDepartment() {
  return isDefaultDongNamCompany() ? "CN Mê Linh" : "Phòng Kinh doanh";
}

function getAllDepartments() {
  const base = isDefaultDongNamCompany()
    ? [...BRANCHES, "Phòng Kế toán", "Phòng Marketing", "Quản lý"]
    : [...GENERIC_DEPARTMENTS];
  const set = new Set(base);
  (state.employees || []).forEach((e) => {
    if (e.department) set.add(e.department);
  });
  return Array.from(set);
}

const REQUEST_TYPES = [
  "Đơn xin nghỉ phép",
  "Đơn xin nghỉ ốm",
  "Đơn xin nghỉ thai sản",
  "Đơn xin nghỉ việc",
  "Đơn xin đi muộn/về sớm",
  "Đơn xin làm thêm giờ",
  "Đơn xin công tác",
  "Đơn giải trình chấm công",
];

const TAB_META = {
  dashboard: ["Tổng quan", "Theo dõi nhân sự, hợp đồng, đơn từ và KPI theo kỳ"],
  employees: ["Hồ sơ nhân sự", "Thông tin cá nhân, CCCD, chức danh, phòng ban & hồ sơ 360°"],
  recruitment: ["Tuyển dụng", "Liên kết trực tiếp Hệ thống Tuyển dụng • Tiếp nhận ứng viên trúng tuyển"],
  contracts: ["Hợp đồng lao động", "Quản lý thời hạn, nhắc hợp đồng sắp hết hạn & gia hạn"],
  bhxh: ["Bảo hiểm xã hội", "Theo dõi tăng giảm, mức đóng & quá trình tham gia"],
  attendance: ["Chấm công", "Ngày công, đi muộn, về sớm, nghỉ phép, OT & đồng bộ KPI"],
  requests: ["Đơn từ nhân sự", "Tiếp nhận và phê duyệt 8 loại đơn từ nhân sự"],
  kpi: ["Đánh giá KPI", "Chuyên môn 50 • MKT 30 • Nề nếp 20 • Xếp loại A/B/C/D"],
  payroll: ["Tiền lương", "Tính lương theo công, phụ cấp, OT, thưởng KPI, phạt & BHXH"],
  rewards: ["Khen thưởng – Kỷ luật", "Quản lý vi phạm, quyết định khen thưởng & mức xử lý"],
  reports: ["Báo cáo tổng hợp", "Phân tích nhân sự, biến động, quỹ lương & xếp loại KPI"],
};

// ---------- Helpers ----------

function esc(val) {
  if (val === null || val === undefined) return "";
  return String(val)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function fmtMoney(n) {
  return new Intl.NumberFormat("vi-VN").format(Math.round(Number(n) || 0)) + " ₫";
}

function fmtMonthLabel(m) {
  if (!m || !m.includes("-")) return m;
  const [y, mo] = m.split("-");
  return `Tháng ${Number(mo)}/${y}`;
}

function fmtScore(v) {
  const num = Number(v || 0);
  return Number.isInteger(num) ? String(num) : num.toFixed(1);
}

function renderEmptyState(iconName, title, desc = "", actionsHtml = "") {
  return `
    <div class="empty-state">
      <div class="empty-icon">${icon(iconName)}</div>
      <div class="empty-title">${esc(title)}</div>
      ${desc ? `<div class="empty-desc">${esc(desc)}</div>` : ""}
      ${actionsHtml ? `<div class="empty-actions">${actionsHtml}</div>` : ""}
    </div>
  `;
}

function invalidateApiCache() {
  state.apiCache = {};
  state.dashCache = {};
}

const _HR_TD_SYNC_CHANNEL_NAME = "hr_td_sync_v1";
const _HR_TD_SYNC_STORAGE_KEY = "__hr_td_sync_ping__";
let _hrTdBroadcast = null;
try {
  if (typeof BroadcastChannel !== "undefined") {
    _hrTdBroadcast = new BroadcastChannel(_HR_TD_SYNC_CHANNEL_NAME);
  }
} catch (_) {}

function notifyCrossTabSync(kind = "candidates_changed") {
  const payload = {
    source: "hr",
    type: kind,
    companyId: (state.company && state.company.id) || 0,
    ts: Date.now(),
  };
  try {
    if (_hrTdBroadcast) _hrTdBroadcast.postMessage(payload);
  } catch (_) {}
  try {
    localStorage.setItem(_HR_TD_SYNC_STORAGE_KEY, JSON.stringify(payload));
  } catch (_) {}
}

let _hrSyncRefreshTimer = null;
function handleExternalSyncSignal(payload) {
  if (!payload || payload.source === "hr") return;
  clearTimeout(_hrSyncRefreshTimer);
  _hrSyncRefreshTimer = setTimeout(async () => {
    try {
      const prevCid = (state.company && state.company.id) || 0;
      const prevUser = state.auth.username || "";
      const st = await refreshHrAuthUi();
      if (!st.authenticated) {
        invalidateApiCache();
        state.employees = [];
        state.employeesLoaded = false;
        state.company = null;
        const content = document.getElementById("content-area");
        if (content) content.innerHTML = "";
        showHrLoginScreen("login");
        return;
      }
      const nextCid = (st.company && st.company.id) || 0;
      if (prevCid && nextCid && prevCid !== nextCid) {
        invalidateApiCache();
        await loadHrInitialData();
        return;
      }
      if (prevUser !== (st.username || "")) {
        applyCompanyBranding();
      }
      if (payload.type === "candidates_changed" || payload.type === "visibility_refresh") {
        invalidateApiCache();
        await refreshGlobalState();
        if (state.tab === "recruitment") {
          await renderRecruitment();
        } else if (state.tab === "dashboard") {
          await renderDashboard();
        }
      }
    } catch (_) {}
  }, 180);
}

async function api(url, options = {}) {
  const method = String(options.method || "GET").toUpperCase();
  const isCacheableGet =
    method === "GET" &&
    !options.noCache &&
    !url.startsWith("/api/auth/") &&
    !url.startsWith("/api/candidates") &&
    !url.startsWith("/api/recruitment") &&
    !url.startsWith("/api/doc-templates") &&
    !url.startsWith("/api/system/") &&
    !url.startsWith("/api/audit-logs");

  if (isCacheableGet) {
    const hit = state.apiCache[url];
    if (hit && Date.now() - hit.ts < 20000) {
      return hit.data;
    }
    if (state._inFlight[url]) {
      return state._inFlight[url];
    }
  }

  const reqPromise = (async () => {
    const res = await fetch(url, { credentials: "same-origin", ...options });
    if (!res.ok) {
      let msg = `Lỗi (${res.status})`;
      let authReq = false;
      try {
        const data = await res.json();
        if (data.detail) msg = data.detail;
        if (data.auth_required) authReq = true;
      } catch (_) {}
      if (res.status === 401 && (authReq || !url.startsWith("/api/auth/login"))) {
        showHrLoginScreen();
      }
      throw new Error(msg);
    }
    const ct = res.headers.get("content-type") || "";
    const out = ct.includes("application/json") ? await res.json() : await res.text();
    if (method !== "GET") {
      invalidateApiCache();
      if (url.startsWith("/api/candidates") || url.startsWith("/api/recruitment") || url.startsWith("/api/system/reset-data")) {
        notifyCrossTabSync("candidates_changed");
      } else if (url.startsWith("/api/auth/")) {
        notifyCrossTabSync("auth_changed");
      }
    } else if (isCacheableGet) {
      state.apiCache[url] = { ts: Date.now(), data: out };
    }
    return out;
  })();

  if (isCacheableGet) {
    state._inFlight[url] = reqPromise;
    try {
      return await reqPromise;
    } finally {
      delete state._inFlight[url];
    }
  }
  return reqPromise;
}

function toast(msg, type = "info") {
  const box = document.getElementById("toast-container");
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = msg;
  box.appendChild(el);
  setTimeout(() => el.remove(), 3400);
}

function openModal(title, html, width = 720) {
  document.getElementById("modal-title").textContent = title;
  document.getElementById("modal-body").innerHTML = html;
  document.getElementById("modal-box").style.maxWidth = `${width}px`;
  document.getElementById("modal-backdrop").classList.remove("hidden");
}

function closeModal() {
  document.body.classList.remove("printing-modal");
  document.getElementById("modal-backdrop").classList.add("hidden");
}

function statusBadge(st) {
  const map = {
    "Đang làm việc": "badge-green",
    "Thử việc": "badge-blue",
    "Tạm nghỉ": "badge-amber",
    "Đã nghỉ việc": "badge-slate",
    "Đang hiệu lực": "badge-green",
    "Sắp hết hạn": "badge-amber",
    "Đã hết hạn": "badge-red",
    "Đã thanh lý": "badge-slate",
    "Đang tham gia": "badge-green",
    "Tăng mới": "badge-blue",
    "Tạm hoãn thai sản": "badge-amber",
    "Giảm hẳn": "badge-red",
    "Chờ duyệt": "badge-amber",
    "Chờ quản lý duyệt": "badge-amber",
    "Quản lý từ chối": "badge-red",
    "Đã duyệt": "badge-green",
    "Từ chối": "badge-red",
    "Mới nộp": "badge-slate",
    "Hẹn phỏng vấn": "badge-blue",
    "Đang đánh giá": "badge-blue",
    "Cân nhắc thêm": "badge-amber",
    "Đạt phỏng vấn": "badge-green",
    "Trúng tuyển": "badge-green",
    "Đã nhận việc": "badge-green",
    "Không đạt": "badge-red",
    "Không đến phỏng vấn": "badge-slate",
    "Từ chối nhận việc": "badge-red",
    "Nháp": "badge-slate",
    "Đã chốt": "badge-blue",
    "Đã chi trả": "badge-green",
    "Khen thưởng": "badge-green",
    "Kỷ luật": "badge-red",
  };
  return `<span class="badge ${map[st] || "badge-slate"}">${esc(st)}</span>`;
}

function gradeBadge(g, unranked = 0) {
  if (unranked) return `<span class="badge badge-slate">Chưa XL (${esc(g)})</span>`;
  return `<span class="grade-badge grade-${esc(g)}">${esc(g)}</span>`;
}

function requireEmployeeOrNotify() {
  if (state.employees.length === 0) {
    toast("Vui lòng thêm ít nhất 1 nhân viên hoặc nhập Excel / CSV KPI trước.", "error");
    return false;
  }
  return true;
}

function applyHrAuthUiState(st) {
  if (!st) return;
  state.auth = {
    authenticated: Boolean(st.authenticated),
    username: st.username || "",
    source: st.source || "default",
  };
  if (st.company) {
    state.company = st.company;
  } else if (!st.authenticated) {
    state.company = null;
  }
  applyCompanyBranding();
}

function getAccountInitials(username) {
  const raw = String(username || "").trim();
  if (!raw) return "U";
  const base = raw.includes("@") && !raw.includes(" ") ? raw.split("@")[0] : raw;
  const parts = base.split(/[\s._-]+/).filter(Boolean);
  if (parts.length >= 2) {
    return (Array.from(parts[0])[0] + Array.from(parts[parts.length - 1])[0]).toUpperCase();
  }
  return Array.from(base)[0].toUpperCase();
}

function toggleHrAccountMenu(ev) {
  if (ev) ev.stopPropagation();
  const wrap = document.getElementById("hr-account-wrap");
  const dd = document.getElementById("hr-account-dropdown");
  const btn = document.getElementById("btn-hr-account");
  if (!wrap || !dd) return;
  const isOpen = wrap.classList.toggle("open");
  dd.classList.toggle("hidden", !isOpen);
  if (btn) btn.setAttribute("aria-expanded", String(isOpen));
}

function closeHrAccountMenu() {
  const wrap = document.getElementById("hr-account-wrap");
  const dd = document.getElementById("hr-account-dropdown");
  const btn = document.getElementById("btn-hr-account");
  if (wrap) wrap.classList.remove("open");
  if (dd) dd.classList.add("hidden");
  if (btn) btn.setAttribute("aria-expanded", "false");
}

function applyCompanyBranding() {
  const comp = state.company;
  const uname = state.auth.username || "";
  const initials = getAccountInitials(uname);
  const nameEl = document.getElementById("hr-account-name");
  const nameFullEl = document.getElementById("hr-account-name-full");
  const avEl = document.getElementById("hr-account-avatar");
  const avLgEl = document.getElementById("hr-account-avatar-lg");
  if (comp && comp.name) {
    const label = comp.short_name || comp.name;
    document.title = `${label} — Quản trị Nhân sự & KPI`;
  } else {
    document.title = "Quản trị Nhân sự, KPI & Tuyển dụng";
  }
  if (nameEl) nameEl.textContent = uname || "admin";
  if (nameFullEl) nameFullEl.textContent = uname || "admin";
  if (avEl) avEl.textContent = initials;
  if (avLgEl) avLgEl.textContent = initials;
}

async function refreshGlobalState() {
  if (state._refreshPromise) return state._refreshPromise;
  state._refreshPromise = (async () => {
    const boot = await api(`/api/bootstrap?month=${encodeURIComponent(state.month)}`, { noCache: true });
    if (boot.company) state.company = boot.company;
    if (boot.doc_templates) state.docTemplates = boot.doc_templates;
    if (boot.auth) applyHrAuthUiState({ ...boot.auth, company: boot.company || state.company });
    const dash = boot.dashboard;
    state.employees = boot.employees || [];
    state.employeesLoaded = true;
    state.kpiMonths = boot.months || dash.available_months || [];
    state.dashCache = { [state.month]: dash };

    const yr = Number(String(state.month || "").slice(0, 4)) || new Date().getFullYear();
    const baseMonths = Array.from({ length: 12 }, (_, idx) => `${yr}-${String(idx + 1).padStart(2, "0")}`);
    const allMonths = Array.from(new Set([...baseMonths, ...state.kpiMonths, state.month])).sort();
    const sel = document.getElementById("global-month");
    sel.innerHTML = allMonths
      .map((m) => `<option value="${esc(m)}" ${m === state.month ? "selected" : ""}>${esc(fmtMonthLabel(m))}</option>`)
      .join("");

    const bReq = document.getElementById("badge-requests");
    if (dash.stats.pending_requests > 0) {
      bReq.textContent = dash.stats.pending_requests;
      bReq.classList.remove("hidden");
    } else {
      bReq.classList.add("hidden");
    }
    const bCon = document.getElementById("badge-contracts");
    if (dash.stats.expiring_contracts > 0) {
      bCon.textContent = dash.stats.expiring_contracts;
      bCon.classList.remove("hidden");
    } else {
      bCon.classList.add("hidden");
    }
    const bHire = document.getElementById("badge-hired-ready");
    if (dash.stats.hired_ready_candidates > 0) {
      bHire.textContent = dash.stats.hired_ready_candidates;
      bHire.classList.remove("hidden");
    } else {
      bHire.classList.add("hidden");
    }
    return dash;
  })();
  try {
    return await state._refreshPromise;
  } finally {
    state._refreshPromise = null;
  }
}

// ---------- SVG Area + Line Chart ----------

function renderTrendSvg(trends) {
  if (!trends.length) {
    return renderEmptyState("barChart", "Chưa có dữ liệu KPI");
  }
  const w = 540;
  const h = 210;
  const padL = 34;
  const padR = 18;
  const padT = 22;
  const padB = 30;
  const innerW = w - padL - padR;
  const innerH = h - padT - padB;
  const maxVal = 100;
  const minVal = 40;

  const pts = trends.map((t, idx) => {
    const x = trends.length === 1 ? padL + innerW / 2 : padL + (idx * innerW) / (trends.length - 1);
    const val = Math.max(minVal, Math.min(maxVal, Number(t.avg_score || 0)));
    const y = padT + innerH - ((val - minVal) / (maxVal - minVal)) * innerH;
    return { x, y, label: fmtMonthLabel(t.month).replace("Tháng ", "T"), val: t.avg_score || 0 };
  });

  const polyline = pts.map((p) => `${p.x},${p.y}`).join(" ");
  const areaPath = `M ${pts[0].x},${padT + innerH} L ${pts.map((p) => `${p.x},${p.y}`).join(" L ")} L ${pts[pts.length - 1].x},${padT + innerH} Z`;

  const gridLines = [40, 60, 75, 85, 100]
    .map((v) => {
      const y = padT + innerH - ((v - minVal) / (maxVal - minVal)) * innerH;
      return `
        <line x1="${padL}" y1="${y}" x2="${w - padR}" y2="${y}" stroke="#f3f4f6" stroke-width="1"/>
        <text x="${padL - 8}" y="${y + 3.5}" text-anchor="end" font-size="10.5" fill="#9ca3af">${v}</text>
      `;
    })
    .join("");

  const nodes = pts
    .map(
      (p) => `
      <circle cx="${p.x}" cy="${p.y}" r="4" fill="#4f46e5" stroke="#fff" stroke-width="2"/>
      <text x="${p.x}" y="${p.y - 10}" text-anchor="middle" font-size="11" font-weight="600" fill="#111827">${p.val}</text>
      <text x="${p.x}" y="${h - 8}" text-anchor="middle" font-size="11" fill="#6b7280">${esc(p.label)}</text>
    `
    )
    .join("");

  return `
    <svg viewBox="0 0 ${w} ${h}" style="width:100%;height:auto;display:block">
      <defs>
        <linearGradient id="kpiAreaGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#4f46e5" stop-opacity="0.16"/>
          <stop offset="100%" stop-color="#4f46e5" stop-opacity="0.0"/>
        </linearGradient>
      </defs>
      ${gridLines}
      <path d="${areaPath}" fill="url(#kpiAreaGrad)" />
      <polyline fill="none" stroke="#4f46e5" stroke-width="2" stroke-linejoin="round" points="${polyline}" />
      ${nodes}
    </svg>
  `;
}

// ---------- Navigation ----------

function switchTab(tab) {
  state.tab = tab;
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  const [title] = TAB_META[tab] || ["Hệ thống HR", ""];
  document.getElementById("page-title").textContent = title;
  const subEl = document.getElementById("page-subtitle");
  if (subEl) subEl.remove();
  document.getElementById("sidebar").classList.remove("open");
  renderCurrentTab();
}

async function renderCurrentTab() {
  const area = document.getElementById("content-area");
  const token = ++state.renderToken;
  const loaderTimer = setTimeout(() => {
    if (state.renderToken === token) {
      area.innerHTML = `<div class="card"><div class="card-body" style="color:var(--text-muted)">Đang tải dữ liệu...</div></div>`;
    }
  }, 140);
  try {
    switch (state.tab) {
      case "dashboard": return await renderDashboard();
      case "employees": return await renderEmployees();
      case "recruitment": return await renderRecruitment();
      case "contracts": return await renderContracts();
      case "bhxh": return await renderBhxh();
      case "attendance": return await renderAttendance();
      case "requests": return await renderRequests();
      case "kpi": return await renderKpi();
      case "payroll": return await renderPayroll();
      case "rewards": return await renderRewards();
      case "reports": return await renderReports();
    }
  } catch (err) {
    if (state.renderToken === token) {
      area.innerHTML = `<div class="card"><div class="card-body" style="color:var(--danger)">Lỗi tải dữ liệu: ${esc(err.message)}</div></div>`;
    }
  } finally {
    clearTimeout(loaderTimer);
  }
}

let _xlsxPromise = null;
function ensureXlsxLoaded() {
  if (typeof XLSX !== "undefined") return Promise.resolve(true);
  if (_xlsxPromise) return _xlsxPromise;
  _xlsxPromise = new Promise((resolve) => {
    const s = document.createElement("script");
    s.src = "/static/vendor/xlsx.full.min.js?v=20261202_7";
    s.async = true;
    s.onload = () => resolve(typeof XLSX !== "undefined");
    s.onerror = () => resolve(false);
    document.head.appendChild(s);
  });
  return _xlsxPromise;
}

// ---------- 1. DASHBOARD ----------

async function renderDashboard() {
  const dash = state.initialDash || state.dashCache[state.month] || (await refreshGlobalState());
  state.initialDash = null;
  const s = dash.stats;
  const area = document.getElementById("content-area");
  const isFresh = s.active_employees === 0 && s.left_employees === 0 && dash.monthly_trends.length === 0;

  area.innerHTML = `
    <div style="display:flex;justify-content:flex-end;gap:8px;flex-wrap:wrap;margin-bottom:14px">
      <button class="btn btn-sm" onclick="openSystemToolsModal()">
        <span class="btn-icon">${icon("book")}</span>
        <span>Hệ thống &amp; Sao lưu</span>
      </button>
    </div>
    <div class="kpi-cards-grid">
      <div class="stat-card stat-card--indigo">
        <div class="stat-label"><span>Nhân sự hoạt động</span><span class="stat-icon-pill stat-pill-indigo">${icon("users")}</span></div>
        <div class="stat-value">${s.active_employees}</div>
        <div class="stat-meta">Đã nghỉ: ${s.left_employees} • Chờ nhận việc: ${s.hired_ready_candidates}</div>
      </div>
      <div class="stat-card stat-card--emerald">
        <div class="stat-label"><span>KPI trung bình (${esc(fmtMonthLabel(state.month))})</span><span class="stat-icon-pill stat-pill-emerald">${icon("award")}</span></div>
        <div class="stat-value">${s.avg_kpi || "—"} <span style="font-size:14px;font-weight:500;color:var(--text-muted)">${s.avg_kpi ? "/ 100" : ""}</span></div>
        <div class="stat-meta">A: ${dash.grade_counts.A} • B: ${dash.grade_counts.B} • C/D: ${dash.grade_counts.C + dash.grade_counts.D}</div>
      </div>
      <div class="stat-card stat-card--amber">
        <div class="stat-label"><span>Đơn từ chờ duyệt</span><span class="stat-icon-pill stat-pill-amber">${icon("inbox")}</span></div>
        <div class="stat-value">${s.pending_requests}</div>
        <div class="stat-meta"><a href="#" onclick="switchTab('requests');return false;" class="link-btn" style="font-weight:500;color:var(--accent)">Mở danh sách đơn từ</a></div>
      </div>
      <div class="stat-card stat-card--rose">
        <div class="stat-label"><span>Hợp đồng cần xử lý</span><span class="stat-icon-pill stat-pill-rose">${icon("fileText")}</span></div>
        <div class="stat-value">${s.expiring_contracts}</div>
        <div class="stat-meta"><a href="#" onclick="switchTab('contracts');return false;" class="link-btn" style="font-weight:500;color:var(--accent)">Quỹ lương: ${fmtMoney(s.payroll_total)}</a></div>
      </div>
    </div>

    ${
      isFresh
        ? `
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Bắt đầu thiết lập dữ liệu</h3>
        </div>
        <div class="card-body">
          <div class="onboard-list">
            <div class="onboard-item">
              <div style="display:flex;align-items:center;gap:12px">
                <span class="onboard-step">1</span>
                <div style="font-weight:600">Tuyển dụng &amp; Tiếp nhận ứng viên</div>
              </div>
              <div style="display:flex;gap:8px;flex-wrap:wrap">
                <a href="/tuyen-dung/" target="_blank" class="btn btn-sm">Mở Web Tuyển dụng</a>
                <button class="btn btn-sm btn-primary" onclick="switchTab('recruitment')">Xem Ứng viên</button>
              </div>
            </div>
            <div class="onboard-item">
              <div style="display:flex;align-items:center;gap:12px">
                <span class="onboard-step">2</span>
                <div style="font-weight:600">Nhập danh sách Nhân viên &amp; Quản lý</div>
              </div>
              <div style="display:flex;gap:8px;flex-wrap:wrap">
                <button class="btn btn-sm" onclick="switchTab('employees');setTimeout(()=>openEmployeeForm(),100)">Thêm nhân viên</button>
                <button class="btn btn-sm btn-primary" onclick="switchTab('employees');setTimeout(()=>openEmployeeImportModal(),100)">Nhập Excel / CSV</button>
              </div>
            </div>
            <div class="onboard-item">
              <div style="display:flex;align-items:center;gap:12px">
                <span class="onboard-step">3</span>
                <div style="font-weight:600">Đơn từ nhân sự &amp; Chấm công</div>
              </div>
              <div style="display:flex;gap:8px;flex-wrap:wrap">
                <button class="btn btn-sm" onclick="copyPublicRequestLink()">Copy link Nộp đơn NV</button>
                <button class="btn btn-sm btn-primary" onclick="switchTab('requests')">Mở Đơn từ</button>
              </div>
            </div>
          </div>
        </div>
      </div>
      `
        : `
      <div class="grid-2">
        <div class="card">
          <div class="card-header"><h3 class="card-title">Xu hướng điểm KPI trung bình</h3></div>
          <div class="card-body">${renderTrendSvg(dash.monthly_trends)}</div>
        </div>

        <div class="card">
          <div class="card-header">
            <h3 class="card-title">Hiệu suất KPI theo Chi nhánh (${esc(fmtMonthLabel(dash.active_month))})</h3>
          </div>
          <div class="card-body">
            ${
              !dash.branch_averages || dash.branch_averages.length === 0
                ? `<div class="stat-meta">Chưa có điểm KPI theo chi nhánh trong kỳ này.</div>`
                : `<div style="display:flex;flex-direction:column;gap:12px">
                    ${dash.branch_averages
                      .map((b) => {
                        const avg = Number(b.avg_score || 0);
                        const color = avg >= 85 ? "#16a34a" : avg >= 75 ? "#4f46e5" : "#d97706";
                        return `
                          <div>
                            <div style="display:flex;justify-content:space-between;font-size:12.5px;margin-bottom:4px">
                              <span style="font-weight:500">${esc(b.department)} <span style="color:var(--text-muted);font-weight:400">(${b.total_staff} NV)</span></span>
                              <span style="font-weight:600;font-variant-numeric:tabular-nums">${avg} đ</span>
                            </div>
                            <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, avg)}%;background:${color}"></div></div>
                          </div>
                        `;
                      })
                      .join("")}
                  </div>`
            }
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-header"><h3 class="card-title">Cần xử lý</h3></div>
        <div class="card-body">
          <div style="font-weight:600;font-size:12px;color:var(--text-muted);margin-bottom:8px">Hợp đồng sắp hết hạn / đã hết hạn</div>
          ${
            dash.expiring_contracts.length === 0
              ? `<div class="stat-meta" style="margin-bottom:14px">Không có hợp đồng sắp hết hạn.</div>`
              : `<div style="display:flex;flex-direction:column;gap:6px;margin-bottom:14px">
                  ${dash.expiring_contracts
                    .map(
                      (c) => `<div class="alert-row warn">
                        <div><a href="#" onclick="openEmployeeProfile(${c.employee_id});return false;" class="link-btn"><strong>${esc(c.full_name)}</strong></a> <span style="color:var(--text-secondary)">(${esc(c.department)}) • ${esc(c.contract_no)}</span></div>
                        <div style="display:flex;align-items:center;gap:8px">${statusBadge(c.status)} <span style="color:var(--text-muted);font-size:12px">${esc(c.end_date)}</span></div>
                      </div>`
                    )
                    .join("")}
                </div>`
          }

          <div style="font-weight:600;font-size:12px;color:var(--text-muted);margin-bottom:8px">Đơn từ chờ phê duyệt</div>
          ${
            dash.pending_requests.length === 0
              ? `<div class="stat-meta">Không có đơn từ nào đang chờ duyệt.</div>`
              : `<div style="display:flex;flex-direction:column;gap:6px">
                  ${dash.pending_requests
                    .map(
                      (r) => `<div class="alert-row">
                        <div><a href="#" onclick="openEmployeeProfile(${r.employee_id});return false;" class="link-btn"><strong>${esc(r.full_name)}</strong></a> <span style="color:var(--text-secondary)">— ${esc(r.request_type)} (${esc(r.start_date)})</span></div>
                        <button class="btn btn-xs" onclick="switchTab('requests')">Xem</button>
                      </div>`
                    )
                    .join("")}
                </div>`
          }
        </div>
      </div>

      ${
        dash.top_performers.length > 0
          ? `<div class="card">
              <div class="card-header">
                <h3 class="card-title">Bảng xếp hạng nhanh (${esc(fmtMonthLabel(dash.active_month))})</h3>
                <button class="btn btn-xs btn-ghost" onclick="switchTab('kpi')">Mở bảng KPI chi tiết</button>
              </div>
              <div class="table-wrap">
                <table>
                  <thead><tr><th class="col-stt">STT</th><th class="col-name">Nhân viên</th><th class="col-dept">Chi nhánh</th><th class="col-num">Chuyên môn</th><th class="col-num">MKT</th><th class="col-num">Nề nếp</th><th class="col-num">Tổng</th><th class="col-tight">Loại</th></tr></thead>
                  <tbody>
                    ${dash.top_performers
                      .map(
                        (r, idx) => `
                        <tr>
                          <td class="col-stt">${idx + 1}</td>
                          <td class="col-name"><a href="#" onclick="openEmployeeProfile(${r.employee_id});return false;" class="link-btn"><strong>${esc(r.employee_name)}</strong></a></td>
                          <td class="col-dept" style="color:var(--text-secondary)">${esc(r.department)}</td>
                          <td class="col-num">${fmtScore(r.business_score)}</td>
                          <td class="col-num">${fmtScore(r.mkt_score)}</td>
                          <td class="col-num">${fmtScore(r.discipline_score)}</td>
                          <td class="col-num"><strong>${fmtScore(r.total_score)}</strong></td>
                          <td class="col-tight">${gradeBadge(r.grade, r.unranked)}</td>
                        </tr>
                      `
                      )
                      .join("")}
                  </tbody>
                </table>
              </div>
            </div>`
          : ""
      }
      `
    }
  `;
}

// ---------- 2. EMPLOYEES ----------

async function renderEmployees() {
  const area = document.getElementById("content-area");
  const deptOpts = getAllDepartments();
  area.innerHTML = `
    <div class="card">
      <div class="card-body">
        <div class="toolbar">
          <div class="toolbar-group">
            <div class="input-with-icon">
              <span class="input-icon">${icon("search")}</span>
              <input type="text" class="text-input" id="emp-search" placeholder="Tìm họ tên, chức vụ, phòng ban, SĐT, email..." style="width:275px" />
            </div>
            <select class="select-input" id="emp-dept">
              <option value="">Tất cả phòng ban / BP</option>
              ${deptOpts.map((b) => `<option value="${esc(b)}">${esc(b)}</option>`).join("")}
            </select>
            <select class="select-input" id="emp-status">
              <option value="">Tất cả trạng thái</option>
              <option value="Đang làm việc">Đang làm việc</option>
              <option value="Thử việc">Thử việc</option>
              <option value="Tạm nghỉ">Tạm nghỉ</option>
              <option value="Đã nghỉ việc">Đã nghỉ việc</option>
            </select>
          </div>
          <div class="toolbar-group">
            <button class="btn" onclick="normalizeEmployeesDb()" title="Tự động chuẩn hóa viết hoa, định dạng ngày tháng, email, SĐT và sửa lỗi chính tả">
              <span class="btn-icon">${icon("refresh")}</span>
              <span>Chuẩn hóa &amp; Sửa chính tả</span>
            </button>
            <button class="btn btn-danger" onclick="clearAllEmployees()">
              <span class="btn-icon">${icon("trash")}</span>
              <span>Xóa danh sách</span>
            </button>
            <button class="btn" onclick="openEmployeeImportModal()">
              <span class="btn-icon">${icon("upload")}</span>
              <span>Nhập Excel / CSV</span>
            </button>
            <button class="btn" onclick="exportEmployeesXlsx()">
              <span class="btn-icon">${icon("download")}</span>
              <span>Xuất Excel</span>
            </button>
            <button class="btn btn-primary" onclick="openEmployeeForm()">
              <span class="btn-icon">${icon("plus")}</span>
              <span>Thêm nhân viên</span>
            </button>
          </div>
        </div>
        <div id="emp-table-wrap"></div>
      </div>
    </div>
  `;

  if (!state.employeesLoaded) {
    state.employees = await api("/api/employees");
    state.employeesLoaded = true;
  }

  const EMP_PAGE_SIZE = 50;
  function loadTable(resetPage = false) {
    if (resetPage) state.empPage = 1;
    const q = document.getElementById("emp-search").value.trim().toLowerCase();
    const d = document.getElementById("emp-dept").value;
    const st = document.getElementById("emp-status").value;
    const rows = (state.employees || []).filter((e) => {
      if (d && e.department !== d) return false;
      if (st && e.status !== st) return false;
      if (q) {
        const hay = `${e.full_name || ""} ${e.code || ""} ${e.cccd || ""} ${e.phone || ""} ${e.email || ""} ${e.contact_other || ""} ${e.position || ""} ${e.department || ""}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
    const wrap = document.getElementById("emp-table-wrap");
    if (rows.length === 0) {
      wrap.innerHTML = renderEmptyState(
        "users",
        "Chưa có hồ sơ nhân sự",
        "",
        `<button class="btn btn-primary" onclick="openEmployeeForm()">Thêm nhân viên</button>
         <button class="btn" onclick="openEmployeeImportModal()">Nhập Excel / CSV</button>`
      );
      return;
    }
    const totalPages = Math.max(1, Math.ceil(rows.length / EMP_PAGE_SIZE));
    if (state.empPage > totalPages) state.empPage = totalPages;
    const startIdx = (state.empPage - 1) * EMP_PAGE_SIZE;
    const pageRows = rows.slice(startIdx, startIdx + EMP_PAGE_SIZE);
    const pagerHtml = totalPages > 1
      ? `<div style="display:flex;justify-content:space-between;align-items:center;padding:10px 14px;border-top:1px solid var(--border);font-size:12.5px;color:var(--text-muted)">
           <span>Hiển thị ${startIdx + 1}–${Math.min(startIdx + EMP_PAGE_SIZE, rows.length)} / ${rows.length} nhân sự</span>
           <div style="display:flex;gap:6px">
             <button class="btn btn-xs" ${state.empPage <= 1 ? "disabled" : ""} onclick="window.__setEmpPage(${state.empPage - 1})">Trước</button>
             <span style="padding:3px 8px">Trang ${state.empPage}/${totalPages}</span>
             <button class="btn btn-xs" ${state.empPage >= totalPages ? "disabled" : ""} onclick="window.__setEmpPage(${state.empPage + 1})">Sau</button>
           </div>
         </div>`
      : "";
    wrap.innerHTML = `
      <div class="table-wrap">
        <table class="emp-table">
          <thead>
            <tr>
              <th class="center col-stt">STT</th><th class="col-name">Họ và tên</th><th class="col-dept">Phòng ban / BP</th>
              <th class="col-pos">Chức vụ</th><th class="col-phone">Số điện thoại</th><th class="col-email">Email</th><th class="col-contact">Liên hệ khi cần / Khác</th><th class="num col-salary">Lương CB</th><th class="col-status">Trạng thái</th><th class="center col-actions">Thao tác</th>
            </tr>
          </thead>
          <tbody>
            ${pageRows
              .map(
                (e, idx) => `
              <tr>
                <td class="center col-stt">${startIdx + idx + 1}</td>
                <td class="col-name"><a href="#" onclick="openEmployeeProfile(${e.id});return false;" class="link-btn">${esc(e.full_name)}</a></td>
                <td class="col-dept">${esc(e.department)}</td>
                <td class="col-pos" style="color:var(--text-secondary)">${esc(e.position)}</td>
                <td class="col-phone">${esc(e.phone || "—")}</td>
                <td class="col-email" style="color:var(--text-secondary)">${esc(e.email || "—")}</td>
                <td class="col-contact" style="color:var(--text-secondary)">${esc(e.contact_other || "—")}</td>
                <td class="num col-salary">${fmtMoney(e.base_salary)}</td>
                <td class="col-status">${statusBadge(e.status)}</td>
                <td class="center col-actions">
                  ${e.status === "Đã nghỉ việc" ? `<button class="btn btn-xs btn-primary" onclick="openPrintResignationByEmpId(${e.id})">QĐ thôi việc</button>` : ""}
                  <button class="btn btn-xs" onclick="openEmployeeProfile(${e.id})">Chi tiết</button>
                  <button class="btn btn-xs" onclick="openEmployeeForm(${e.id})">Sửa</button>
                  <button class="btn btn-xs btn-danger" onclick="deleteEmployeeById(${e.id})">Xóa</button>
                </td>
              </tr>
            `
              )
              .join("")}
          </tbody>
        </table>
      </div>
      ${pagerHtml}
    `;
  }

  window.__setEmpPage = (p) => { state.empPage = p; loadTable(false); };
  let empSearchTimer = null;
  document.getElementById("emp-search").addEventListener("input", () => {
    clearTimeout(empSearchTimer);
    empSearchTimer = setTimeout(() => loadTable(true), 120);
  });
  ["emp-dept", "emp-status"].forEach((id) => {
    document.getElementById(id).addEventListener("change", () => loadTable(true));
  });
  loadTable();
}

async function deleteEmployeeById(id) {
  const emp = (state.employees || []).find((x) => x.id === id);
  return deleteEmployee(id, emp ? emp.full_name : `#${id}`);
}

async function deleteEmployee(id, name) {
  if (!confirm(`Xóa hồ sơ nhân viên "${name}"? Toàn bộ hợp đồng, chấm công, KPI liên quan cũng sẽ bị xóa.`)) return;
  await api(`/api/employees/${id}`, { method: "DELETE" });
  toast("Đã xóa nhân viên", "info");
  await refreshGlobalState();
  renderEmployees();
}

async function clearAllEmployees() {
  const total = (state.employees || []).length;
  if (!confirm(`Bạn chắc chắn muốn XÓA TOÀN BỘ danh sách nhân sự (${total} hồ sơ) cùng hợp đồng, chấm công, KPI, bảng lương và đơn từ liên quan?`)) return;
  const res = await api("/api/employees", { method: "DELETE" });
  toast(`Đã xóa toàn bộ danh sách (${res.deleted || total} nhân sự)`, "info");
  await refreshGlobalState();
  renderEmployees();
}

async function normalizeEmployeesDb() {
  const res = await api("/api/employees/normalize", { method: "POST" });
  await refreshGlobalState();
  renderEmployees();
  if (res.updated > 0) {
    toast(`Đã tự động căn chỉnh & sửa chính tả ${res.updated} hồ sơ nhân sự`, "success");
  } else {
    toast("Toàn bộ hồ sơ nhân sự đã chuẩn, không cần sửa thêm", "info");
  }
}

async function resetAllSystemData() {
  if (!confirm("Bạn chắc chắn muốn XÓA SẠCH TOÀN BỘ DỮ LIỆU trên hệ thống (nhân viên, hợp đồng, chấm công, KPI, đơn từ, bảng lương và tuyển dụng)? Thao tác này không thể hoàn tác.")) return;
  await api("/api/system/reset-data", { method: "DELETE" });
  toast("Đã xóa sạch toàn bộ dữ liệu trên hệ thống", "success");
  await refreshGlobalState();
  renderCurrentTab();
}

async function openAuditLogsModal() {
  const logs = await api("/api/audit-logs?limit=80");
  openModal("Nhật ký thao tác hệ thống", logs.length === 0
    ? '<p style="color:var(--text-muted)">Chưa có nhật ký thao tác nào.</p>'
    : `<div class="table-wrap" style="max-height:420px;overflow:auto">
        <table>
          <thead><tr><th class="center col-stt">STT</th><th>Thời gian</th><th>Người thao tác</th><th>Hành động</th><th>Đối tượng</th><th>Chi tiết</th></tr></thead>
          <tbody>
            ${logs.map((l, idx) => `
              <tr>
                <td class="center col-stt">${idx + 1}</td>
                <td style="white-space:nowrap;font-size:12px">${esc(l.created_at)}</td>
                <td><strong>${esc(l.actor)}</strong></td>
                <td><span class="badge badge-slate">${esc(l.action)}</span></td>
                <td style="font-size:12px">${esc(l.entity_type)}${l.entity_id ? ` #${esc(l.entity_id)}` : ""}</td>
                <td style="font-size:12px;color:var(--text-secondary)">${esc(l.detail)}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>`, 780);
}

async function openSystemToolsModal() {
  let emailHtml = `<div style="font-size:12px;color:var(--text-muted)">Đang kiểm tra cấu hình email...</div>`;
  try {
    const cfg = await api("/api/system/email-settings");
    const provNames = {
      gmail_webhook: "Gmail Webhook (HTTPS)",
      brevo: "Brevo API (HTTPS)",
      resend: "Resend API (HTTPS)",
      smtp: `SMTP (${cfg.smtp_host || "smtp.gmail.com"}:${cfg.smtp_port || 465})`,
    };
    const provLabel = provNames[cfg.provider] || cfg.provider || "smtp";
    const statusText = cfg.enabled
      ? `<span style="color:#15803d;font-weight:600">Đã bật</span> • Kênh: <strong>${esc(provLabel)}</strong>`
      : `<span style="color:#b91c1c;font-weight:600">Chưa cấu hình biến môi trường trên Render</span>`;
    const lastLog = cfg.last_email_log;
    const logLine = lastLog
      ? `<div style="margin-top:4px;font-size:11.5px;color:${lastLog.action === "email_failed" ? "#b91c1c" : "#15803d"}">Gần nhất (${esc(lastLog.created_at)}): ${esc(lastLog.detail)}</div>`
      : "";
    emailHtml = `
      <div style="font-size:12px;color:var(--text-secondary)">${statusText}${logLine}</div>
      <div style="display:flex;gap:8px;margin-top:8px">
        <input type="email" id="sys-test-email-to" class="text-input" style="flex:1" placeholder="Nhập email nhận test..." />
        <button class="btn btn-sm" id="btn-sys-test-email" onclick="sendQuickSystemTestEmail()">Gửi thử</button>
      </div>
      <div id="sys-test-email-msg" style="font-size:12px;margin-top:6px"></div>
    `;
  } catch (e) {
    emailHtml = `<div style="font-size:12px;color:#b91c1c">Không đọc được trạng thái email</div>`;
  }

  const isDongNam = isDefaultDongNamCompany();
  const masterBlock = isDongNam
    ? `
      <div style="display:flex;justify-content:space-between;align-items:center;padding:12px;border:1px solid #c7d2fe;background:#eef2ff;border-radius:10px">
        <div style="font-weight:600;color:#3730a3">Nạp danh sách gốc Auto Đông Nam (DN001–DN067)</div>
        <button class="btn btn-primary btn-sm" id="btn-import-dn-master" onclick="importDongNamMaster()">Nạp ngay</button>
      </div>`
    : "";

  openModal("Hệ thống &amp; Sao lưu", `
    <div style="display:flex;flex-direction:column;gap:12px">
      <div style="padding:12px;border:1px solid var(--border);border-radius:10px;background:#f8fafc">
        <div style="font-weight:600;margin-bottom:4px">Email tự động</div>
        ${emailHtml}
      </div>
      ${masterBlock}
      <div style="display:flex;justify-content:space-between;align-items:center;padding:12px;border:1px solid var(--border);border-radius:10px">
        <div style="font-weight:600">Sao lưu dữ liệu (JSON)</div>
        <a class="btn btn-sm" href="/api/system/backup-json">Tải sao lưu</a>
      </div>
      <div style="display:flex;justify-content:space-between;align-items:center;padding:12px;border:1px solid var(--border);border-radius:10px">
        <div style="font-weight:600">Nhật ký thao tác</div>
        <button class="btn btn-sm" onclick="openAuditLogsModal()">Xem nhật ký</button>
      </div>
      <div style="display:flex;justify-content:space-between;align-items:center;padding:12px;border:1px solid #fecaca;background:#fef2f2;border-radius:10px">
        <div style="font-weight:600;color:#b91c1c">Xóa toàn bộ dữ liệu công ty</div>
        <button class="btn btn-danger btn-sm" onclick="closeModal();resetAllSystemData()">Xóa sạch</button>
      </div>
    </div>
  `, 540);
}

async function sendQuickSystemTestEmail() {
  const inp = document.getElementById("sys-test-email-to");
  const msg = document.getElementById("sys-test-email-msg");
  const btn = document.getElementById("btn-sys-test-email");
  const to = (inp?.value || "").trim();
  if (!to) {
    if (msg) msg.innerHTML = `<span style="color:#b91c1c">Vui lòng nhập email nhận test.</span>`;
    return;
  }
  if (btn) { btn.disabled = true; btn.textContent = "Đang gửi..."; }
  if (msg) msg.textContent = "";
  try {
    const res = await api("/api/system/email-settings/test", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ to_email: to }),
    });
    if (msg) msg.innerHTML = `<span style="color:#15803d;font-weight:600">${esc(res.detail || "Đã gửi thử thành công!")}</span>`;
  } catch (err) {
    if (msg) msg.innerHTML = `<span style="color:#b91c1c">${esc(err.message || "Gửi mail thất bại")}</span>`;
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = "Gửi thử"; }
  }
}

async function importDongNamMaster() {
  const btn = document.getElementById("btn-import-dn-master");
  if (btn) { btn.disabled = true; btn.textContent = "Đang nạp..."; }
  try {
    const res = await api("/api/system/import-dong-nam-master", { method: "POST" });
    toast(`Đã nạp ${res.employees_created} NV mới, ${res.employees_updated} cập nhật, ${res.contracts_created} hợp đồng`, "success");
    closeModal();
    await refreshGlobalState();
    renderCurrentTab();
  } catch (err) {
    toast(err.message || "Không nạp được danh sách gốc", "error");
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = "Nạp ngay"; }
  }
}

async function openEmailSettingsModal() {
  const cfg = await api("/api/system/email-settings");
  openModal("Cài đặt Email Thông Báo", `
    <form id="email-cfg-form">
      <div class="form-grid">
        <div class="form-field full">
          <label style="display:flex;align-items:center;gap:8px;cursor:pointer;font-weight:600">
            <input type="checkbox" name="enabled" ${cfg.enabled ? "checked" : ""}/> Bật gửi Email tự động
          </label>
        </div>

        <div class="form-field smtp-only">
          <label>Gmail gửi thông báo</label>
          <input class="text-input" name="smtp_user" placeholder="VD: nhansu@gmail.com" value="${esc(cfg.smtp_user || "")}"/>
        </div>
        <div class="form-field smtp-only">
          <label>App Password Gmail ${cfg.has_smtp_password ? '<span style="color:var(--success)">(Đã lưu)</span>' : ""} · <a href="https://myaccount.google.com/apppasswords" target="_blank" rel="noopener" style="font-weight:500">Lấy mã</a></label>
          <input type="password" class="text-input" name="smtp_password" placeholder="${cfg.has_smtp_password ? "Để trống để giữ nguyên" : "16 ký tự App Password"}"/>
        </div>

        <div class="form-field resend-only hidden full">
          <label>Resend API Key ${cfg.has_resend_key ? '<span style="color:var(--success)">(Đã lưu)</span>' : ""}</label>
          <input type="password" class="text-input" name="resend_api_key" placeholder="${cfg.has_resend_key ? "Để trống để giữ nguyên key cũ" : "re_xxxxxxxxx"}"/>
        </div>

        <div class="form-field full">
          <details style="border:1px solid var(--border);border-radius:8px;padding:10px 12px;background:#fafafa">
            <summary style="cursor:pointer;font-size:12.5px;font-weight:600;color:var(--text-secondary)">Tùy chọn nâng cao (Mail công ty / Resend / Link web)</summary>
            <div class="form-grid" style="margin-top:10px">
              <div class="form-field">
                <label>Phương thức gửi</label>
                <select class="select-input" name="provider" id="email-provider-sel">
                  <option value="smtp" ${cfg.provider !== "resend" ? "selected" : ""}>SMTP (Gmail / Mail riêng)</option>
                  <option value="resend" ${cfg.provider === "resend" ? "selected" : ""}>Resend API (Nếu Render chặn SMTP)</option>
                </select>
              </div>
              <div class="form-field">
                <label>Link gốc trang Web (tùy chọn)</label>
                <input class="text-input" name="public_base_url" placeholder="Để trống tự động nhận" value="${esc(cfg.public_base_url || "")}"/>
              </div>
              <div class="form-field smtp-only"><label>SMTP Host</label><input class="text-input" name="smtp_host" value="${esc(cfg.smtp_host || "smtp.gmail.com")}"/></div>
              <div class="form-field smtp-only"><label>SMTP Port</label><input type="number" class="text-input" name="smtp_port" value="${cfg.smtp_port || 465}"/></div>
              <div class="form-field full"><label>Email hiển thị người gửi (From)</label><input class="text-input" name="smtp_from" placeholder="Mặc định dùng Gmail gửi ở trên" value="${esc(cfg.smtp_from || "")}"/></div>
            </div>
          </details>
        </div>
      </div>

      <div style="margin-top:14px;padding:12px;background:#f8fafc;border:1px solid var(--border);border-radius:8px">
        <div style="font-size:12.5px;font-weight:600;margin-bottom:6px">Gửi thử để kiểm tra ngay</div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <input type="email" id="email-test-to" class="text-input" style="flex:1;min-width:200px" placeholder="Nhập email nhận test..."/>
          <button type="button" class="btn btn-sm" id="btn-send-test-email">Gửi thử</button>
        </div>
      </div>

      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Đóng</button>
        <button type="submit" class="btn btn-primary">Lưu cài đặt</button>
      </div>
    </form>
  `, 600);

  const provSel = document.getElementById("email-provider-sel");
  function syncProvFields() {
    const isResend = provSel.value === "resend";
    document.querySelectorAll(".smtp-only").forEach((el) => el.classList.toggle("hidden", isResend));
    document.querySelectorAll(".resend-only").forEach((el) => el.classList.toggle("hidden", !isResend));
  }
  provSel.onchange = syncProvFields;
  syncProvFields();

  async function saveCfgFromForm() {
    const fd = new FormData(document.getElementById("email-cfg-form"));
    const body = {
      enabled: Boolean(fd.get("enabled")),
      provider: String(fd.get("provider") || "smtp"),
      smtp_host: String(fd.get("smtp_host") || "smtp.gmail.com").trim(),
      smtp_port: Number(fd.get("smtp_port") || 465),
      smtp_user: String(fd.get("smtp_user") || "").trim(),
      smtp_from: String(fd.get("smtp_from") || "").trim(),
      public_base_url: String(fd.get("public_base_url") || "").trim(),
    };
    const pwd = String(fd.get("smtp_password") || "").trim();
    if (pwd) body.smtp_password = pwd;
    const rk = String(fd.get("resend_api_key") || "").trim();
    if (rk) body.resend_api_key = rk;
    await api("/api/system/email-settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  }

  document.getElementById("email-cfg-form").onsubmit = async (ev) => {
    ev.preventDefault();
    await saveCfgFromForm();
    toast("Đã lưu cấu hình Email thông báo", "success");
    closeModal();
  };

  document.getElementById("btn-send-test-email").onclick = async () => {
    const to = document.getElementById("email-test-to").value.trim();
    if (!to) {
      toast("Vui lòng nhập email nhận để test", "error");
      return;
    }
    const btn = document.getElementById("btn-send-test-email");
    btn.disabled = true;
    btn.textContent = "Đang gửi...";
    try {
      await saveCfgFromForm();
      const res = await api("/api/system/email-settings/test", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ to_email: to }),
      });
      toast(res.detail || "Đã gửi email test thành công!", "success");
    } catch (err) {
      toast(err.message || "Không gửi được email", "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Gửi Email Test";
    }
  };
}

function fmtFileSize(bytes) {
  const b = Number(bytes || 0);
  if (b < 1024) return `${b} B`;
  if (b < 1024 * 1024) return `${(b / 1024).toFixed(1)} KB`;
  return `${(b / (1024 * 1024)).toFixed(2)} MB`;
}

async function deleteResignationDoc(empId, docId, afterDelete) {
  if (!confirm("Xóa bản scan quyết định nghỉ việc này?")) return;
  await api(`/api/employees/${empId}/resignation-documents/${docId}`, { method: "DELETE" });
  toast("Đã xóa bản scan quyết định nghỉ việc", "info");
  if (typeof afterDelete === "function") {
    await afterDelete();
  } else {
    await openEmployeeProfile(empId);
  }
}

async function openEmployeeProfile(empId) {
  const data = await api(`/api/employees/${empId}`);
  const e = data.employee;
  state.contractMap = state.contractMap || {};
  (data.contracts || []).forEach((c) => { state.contractMap[c.id] = c; });
  const resigDocs = data.resignation_documents || [];
  const kpis = data.kpis || [];
  const ks = data.kpi_summary || (() => {
    const ranked = kpis.filter((k) => !k.unranked);
    const n = ranked.length;
    const avg = n ? Math.round((ranked.reduce((s, k) => s + Number(k.total_score || 0), 0) / n) * 10) / 10 : null;
    const avgBiz = n ? Math.round((ranked.reduce((s, k) => s + Number(k.business_score || 0), 0) / n) * 10) / 10 : null;
    const avgMkt = n ? Math.round((ranked.reduce((s, k) => s + Number(k.mkt_score || 0), 0) / n) * 10) / 10 : null;
    const avgDisc = n ? Math.round((ranked.reduce((s, k) => s + Number(k.discipline_score || 0), 0) / n) * 10) / 10 : null;
    const avgGrade = avg === null ? "" : avg >= 85 ? "A" : avg >= 75 ? "B" : avg >= 60 ? "C" : "D";
    return {
      total_months: kpis.length,
      ranked_months: n,
      avg_score: avg,
      avg_business: avgBiz,
      avg_mkt: avgMkt,
      avg_discipline: avgDisc,
      avg_grade: avgGrade,
      year_end_rank: avg === null ? "Chưa xếp hạng" : avg >= 85 ? "Tốt (A)" : avg >= 75 ? "Khá (B)" : avg >= 60 ? "Trung bình (C)" : "Yếu (D)",
      counts: {
        A: ranked.filter((k) => k.grade === "A").length,
        B: ranked.filter((k) => k.grade === "B").length,
        C: ranked.filter((k) => k.grade === "C").length,
        D: ranked.filter((k) => k.grade === "D").length,
      },
    };
  })();

  const kpiAvgInline = ks.ranked_months > 0
    ? `<strong style="font-size:14.5px;color:var(--accent)">${fmtScore(ks.avg_score)}</strong><span style="color:var(--text-muted)">/100</span> ${gradeBadge(ks.avg_grade, 0)} <span style="font-size:11.5px;color:var(--text-muted)">(${ks.ranked_months} tháng)</span>`
    : `<span style="color:var(--text-muted)">Chưa chấm điểm</span>`;

  openModal(
    `Hồ sơ & Hợp đồng — ${e.full_name}`,
    `
      <div class="profile-kv">
        <div><div class="k">Họ và tên / Giới tính</div><div class="v">${esc(e.full_name)} (${esc(e.gender)})</div></div>
        <div><div class="k">Ngày sinh</div><div class="v">${esc(e.dob || "—")}</div></div>
        <div><div class="k">Trạng thái</div><div class="v">${statusBadge(e.status)}</div></div>
        <div><div class="k">Số CCCD</div><div class="v">${esc(e.cccd || "—")} ${e.cccd_date ? `(${esc(e.cccd_date)})` : ""}</div></div>
        <div><div class="k">Chi nhánh / Bộ phận</div><div class="v">${esc(e.department)}</div></div>
        <div><div class="k">Chức vụ / Chức danh</div><div class="v">${esc(e.position)}</div></div>
        <div><div class="k">Quản lý trực tiếp</div><div class="v">${esc(e.manager_name || "Chưa gán")}</div></div>
        <div><div class="k">Số điện thoại</div><div class="v" style="font-variant-numeric:tabular-nums">${esc(e.phone || "—")}</div></div>
        <div><div class="k">Email</div><div class="v">${esc(e.email || "—")}</div></div>
        <div><div class="k">Liên hệ khi cần / Khác</div><div class="v">${esc(e.contact_other || "—")}</div></div>
        <div><div class="k">Địa chỉ</div><div class="v">${esc(e.address || "—")}</div></div>
        <div><div class="k">Lương CB + Phụ cấp</div><div class="v">${fmtMoney(e.base_salary)} + ${fmtMoney(e.allowance)}</div></div>
        <div><div class="k">Ngày vào làm</div><div class="v">${esc(e.join_date || "—")}</div></div>
        <div><div class="k">Tài khoản ngân hàng</div><div class="v">${esc(e.bank_name)} ${e.bank_account ? `— ${esc(e.bank_account)}` : ""}</div></div>
        <div><div class="k">Điểm KPI trung bình</div><div class="v">${kpiAvgInline}</div></div>
      </div>

      <div style="margin:14px 0 4px;display:flex;gap:8px;flex-wrap:wrap;align-items:center;padding:10px 12px;background:#f8fafc;border:1px solid var(--border);border-radius:10px;">
        <span style="font-size:12.5px;font-weight:600;color:var(--text-secondary);margin-right:auto">Biểu mẫu in nhanh (tự điền thông tin NV):</span>
        <button type="button" class="btn btn-xs" onclick="openPrintContractForEmployee(${e.id}, 'hdld')">
          <span class="btn-icon">${icon("fileText")}</span>
          <span>In Hợp đồng LĐ</span>
        </button>
        <button type="button" class="btn btn-xs" onclick="openPrintContractForEmployee(${e.id}, 'thu_viec')">In Thỏa thuận Thử việc</button>
        <button type="button" class="btn btn-xs" onclick="openPrintContractForEmployee(${e.id}, 'dao_tao')">In HĐ Đào tạo nghề</button>
        <button type="button" class="btn btn-xs btn-primary" onclick="openPrintResignationByEmpId(${e.id})">
          <span class="btn-icon">${icon("printer")}</span>
          <span>Quyết định thôi việc</span>
        </button>
      </div>

      <div style="margin:16px 0 8px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
        <h4 style="margin:0;font-size:13.5px;font-weight:700;color:var(--text-primary)">Thông tin Hợp đồng lao động (${(data.contracts || []).length})</h4>
        <button type="button" class="btn btn-xs btn-primary" onclick="openContractForm(${e.id}, () => openEmployeeProfile(${e.id}))">+ Ký hợp đồng mới</button>
      </div>
      ${
        (data.contracts || []).length === 0
          ? `<div style="font-size:12.5px;color:var(--text-muted);background:#f8fafc;border:1px dashed var(--border);border-radius:8px;padding:10px 12px;">Nhân sự này chưa có hợp đồng lao động trên hệ thống.</div>`
          : `<div class="table-wrap" style="border:1px solid var(--border);border-radius:8px;overflow:hidden;">
              <table>
                <thead>
                  <tr>
                    <th class="col-stt">STT</th><th class="col-code">Số HĐ</th><th class="col-dept">Loại hợp đồng</th><th class="col-code">Ngày ký</th><th class="col-code">Hiệu lực → Hết hạn</th><th class="col-num">Lương HĐ</th><th class="col-status">Trạng thái</th><th class="col-actions">Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  ${data.contracts.map((c, idx) => {
                    const daysTxt = c.end_date && c.days_left !== null && c.status !== "Đã thanh lý"
                      ? `<div style="font-size:11px;color:${c.days_left <= 30 ? "var(--danger)" : "var(--text-muted)"}">${c.days_left >= 0 ? `Còn ${c.days_left} ngày` : `Quá hạn ${Math.abs(c.days_left)} ngày`}</div>`
                      : "";
                    return `
                      <tr>
                        <td class="center col-stt">${idx + 1}</td>
                        <td><strong>${esc(c.contract_no)}</strong>${c.notes ? `<div style="font-size:11px;color:var(--text-muted)">${esc(c.notes)}</div>` : ""}</td>
                        <td class="col-dept">${esc(c.contract_type)}</td>
                        <td style="white-space:nowrap">${esc(fmtDocDateVn(c.signed_date))}</td>
                        <td style="white-space:nowrap">${esc(fmtDocDateVn(c.start_date))} → ${c.end_date ? esc(fmtDocDateVn(c.end_date)) : "KTH"}${daysTxt}</td>
                        <td class="num"><strong>${fmtMoney(c.salary)}</strong></td>
                        <td>${statusBadge(c.status)}</td>
                        <td class="center" style="white-space:nowrap">
                          <button type="button" class="btn btn-xs" onclick="openPrintContractById(${c.id})">Xem / In HĐ</button>
                          <button type="button" class="btn btn-xs" onclick="openEditContractById(${c.id}, () => openEmployeeProfile(${e.id}))">Sửa</button>
                          ${c.status === "Sắp hết hạn" || c.status === "Đã hết hạn" ? `<button type="button" class="btn btn-xs btn-primary" onclick="openRenewContractModal(${c.id}, '${esc(e.full_name)}', ${c.salary}, () => openEmployeeProfile(${e.id}))">Gia hạn</button>` : ""}
                        </td>
                      </tr>
                    `;
                  }).join("")}
                </tbody>
              </table>
            </div>`
      }

      <div style="margin:16px 0 8px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
        <h4 style="margin:0;font-size:13.5px;font-weight:700;color:var(--text-primary)">Quyết định nghỉ việc & Bản scan dấu đỏ (${resigDocs.length})</h4>
        <button type="button" class="btn btn-xs" onclick="openPrintResignationByEmpId(${e.id})">Upload scan / Gửi QĐ nghỉ việc</button>
      </div>
      ${
        resigDocs.length === 0
          ? `<div style="font-size:12.5px;color:var(--text-muted);background:#f8fafc;border:1px solid var(--border);border-radius:8px;padding:10px 12px;">Chưa có bản scan quyết định nghỉ việc (PDF / ảnh có dấu đỏ) nào được lưu.</div>`
          : `<div style="display:flex;flex-direction:column;gap:6px;">
              ${resigDocs.map((d) => `
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;padding:8px 12px;background:#f8fafc;border:1px solid var(--border);border-radius:8px;font-size:12.5px;">
                  <div>
                    <strong>${esc(d.filename)}</strong>
                    <span style="color:var(--text-muted)"> (${fmtFileSize(d.file_size)}) • Số QĐ: ${esc(d.doc_no || "—")} • Tải lên: ${esc(d.uploaded_at)}</span>
                    ${d.sent_to_email ? `<div style="font-size:11.5px;color:var(--success)">Đã gửi tới ${esc(d.sent_to_email)} lúc ${esc(d.sent_at)}</div>` : ""}
                  </div>
                  <div style="display:flex;gap:6px;flex-wrap:wrap;">
                    <a class="btn btn-xs" href="/api/employees/${e.id}/resignation-documents/${d.id}" target="_blank">Xem file</a>
                    <a class="btn btn-xs" href="/api/employees/${e.id}/resignation-documents/${d.id}?download=1" download="${esc(d.filename)}">Tải về</a>
                    <button type="button" class="btn btn-xs btn-primary" onclick="openPrintResignationByEmpId(${e.id}, { preselectDocId: ${d.id}, effectiveDate: '${esc(d.effective_date || "")}', reason: '${esc(d.reason || "")}' })">Gửi mail</button>
                    <button type="button" class="btn btn-xs btn-danger" onclick="deleteResignationDoc(${e.id}, ${d.id})">Xóa</button>
                  </div>
                </div>
              `).join("")}
            </div>`
      }

      <h4 style="margin:16px 0 8px;font-size:13px;font-weight:600">BHXH, Đơn từ &amp; Khen thưởng – Kỷ luật</h4>
      <div style="font-size:12.5px;display:flex;flex-direction:column;gap:5px;color:var(--text-secondary)">
        ${data.bhxh.map((b) => `<div>BHXH: <strong>${esc(b.bhxh_code)}</strong> • Mức đóng: ${fmtMoney(b.salary_base)} • ${statusBadge(b.status)}</div>`).join("") || "<span style='color:var(--text-muted)'>Chưa có dữ liệu BHXH</span>"}
        ${data.requests.map((r) => `<div>${esc(r.request_type)} (${esc(r.start_date)}) ${statusBadge(r.status)} — ${esc(r.reason)}</div>`).join("")}
        ${data.rewards.map((rw) => `<div>${statusBadge(rw.category)} <strong>${esc(rw.action_type || "")}</strong> • ${esc(rw.decision_no)} (${fmtMoney(rw.amount)}) — ${esc(rw.reason)}</div>`).join("")}
      </div>

      <div style="margin:16px 0 8px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
        <h4 style="margin:0;font-size:13px;font-weight:600">Điểm KPI trung bình${ks.ranked_months > 0 ? ` (${ks.ranked_months} tháng)` : ""}</h4>
        ${
          ks.ranked_months > 0
            ? `<div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;font-size:12px">
                <span class="badge badge-green">A: ${ks.counts.A || 0}</span>
                <span class="badge badge-blue">B: ${ks.counts.B || 0}</span>
                <span class="badge badge-amber">C: ${ks.counts.C || 0}</span>
                <span class="badge badge-red">D: ${ks.counts.D || 0}</span>
              </div>`
            : ""
        }
      </div>
      ${
        ks.ranked_months > 0
          ? `<div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;padding:10px 12px;background:#f8fafc;border:1px solid var(--border);border-radius:10px;">
              <div>
                <div style="font-size:11px;color:var(--text-muted)">KPI trung bình</div>
                <div style="font-size:16px;font-weight:700;color:var(--accent);margin-top:2px">${fmtScore(ks.avg_score)} <span style="font-size:11.5px;font-weight:500;color:var(--text-muted)">/ 100</span></div>
              </div>
              <div>
                <div style="font-size:11px;color:var(--text-muted)">Chuyên môn TB</div>
                <div style="font-size:14px;font-weight:600;margin-top:3px">${fmtScore(ks.avg_business)} <span style="font-size:11px;color:var(--text-muted)">/ 50</span></div>
              </div>
              <div>
                <div style="font-size:11px;color:var(--text-muted)">MKT TB</div>
                <div style="font-size:14px;font-weight:600;margin-top:3px">${fmtScore(ks.avg_mkt)} <span style="font-size:11px;color:var(--text-muted)">/ 30</span></div>
              </div>
              <div>
                <div style="font-size:11px;color:var(--text-muted)">Nề nếp TB • Xếp loại</div>
                <div style="font-size:14px;font-weight:600;margin-top:3px">${fmtScore(ks.avg_discipline)}<span style="font-size:11px;color:var(--text-muted)">/20</span> ${gradeBadge(ks.avg_grade, 0)}</div>
              </div>
            </div>`
          : `<div class="stat-meta">Chưa có điểm KPI.</div>`
      }

      <h4 style="margin:16px 0 6px;font-size:13px;font-weight:600">Danh mục hồ sơ bản cứng cần lưu (công chứng trong 6 tháng)</h4>
      <div style="font-size:12px;color:var(--text-secondary);background:#f8fafc;border:1px solid var(--border);border-radius:8px;padding:10px 12px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px 12px">
        <div>1. Sơ yếu lý lịch</div>
        <div>2. Chứng minh nhân dân / CCCD</div>
        <div>3. Sổ hộ khẩu / Xác nhận cư trú</div>
        <div>4. Giấy khai sinh</div>
        <div>5. Giấy khám sức khỏe</div>
        <div>6. Giấy xác nhận nhân sự</div>
        <div>7. Bằng cấp liên quan</div>
      </div>

      <div class="form-actions" style="margin-top:16px">
        <button type="button" class="btn btn-sm" onclick="openPrintResignationByEmpId(${e.id})">
          <span class="btn-icon">${icon("printer")}</span>
          <span>Quyết định thôi việc (Tự điền &amp; In)</span>
        </button>
        <button type="button" class="btn btn-primary btn-sm" onclick="closeModal()">Đóng</button>
      </div>
    `,
    900
  );
}

async function openEmployeeForm(empId = null) {
  let emp = {
    full_name: "", gender: "Nam", dob: "", cccd: "", cccd_date: "", cccd_place: "Cục CSQLHC về TTXH",
    phone: "", email: "", contact_other: "", address: "", department: getDefaultDepartment(), position: "Nhân viên Kinh doanh",
    manager_name: "",
    join_date: new Date().toISOString().slice(0, 10), status: "Đang làm việc",
    base_salary: 9000000, allowance: 1800000, bank_account: "", bank_name: "MB Bank", notes: "",
  };
  if (empId) {
    const res = await api(`/api/employees/${empId}`);
    emp = res.employee;
  }

  const deptOpts = getAllDepartments();
  const mgrOpts = (state.employees || []).filter(m => {
    const pos = String(m.position || "").toLowerCase();
    return /quản lý|trưởng|giám đốc|phó|leader|chủ quản/.test(pos);
  });
  openModal(empId ? `Cập nhật — ${emp.full_name}` : "Thêm mới nhân viên / quản lý", `
    <form id="emp-form">
      <div class="form-grid">
        <div class="form-field"><label>Họ và tên *</label><input class="text-input" name="full_name" required value="${esc(emp.full_name)}"/></div>
        <div class="form-field"><label>Giới tính</label>
          <select class="select-input" name="gender">
            <option ${emp.gender === "Nam" ? "selected" : ""}>Nam</option>
            <option ${emp.gender === "Nữ" ? "selected" : ""}>Nữ</option>
          </select>
        </div>
        <div class="form-field"><label>Số CCCD</label><input class="text-input" name="cccd" value="${esc(emp.cccd)}"/></div>
        <div class="form-field"><label>Ngày sinh</label><input type="text" class="text-input" name="dob" placeholder="VD: 1996 hoặc 1996-05-12" value="${esc(emp.dob)}"/></div>
        <div class="form-field"><label>Phòng ban / Chi nhánh *</label>
          <input class="text-input" name="department" list="emp-dept-list" required value="${esc(emp.department)}"/>
          <datalist id="emp-dept-list">
            ${deptOpts.map((b) => `<option value="${esc(b)}">`).join("")}
          </datalist>
        </div>
        <div class="form-field"><label>Chức vụ / Chức danh *</label>
          <input class="text-input" name="position" list="emp-pos-list" required value="${esc(emp.position)}"/>
          <datalist id="emp-pos-list">
            ${SUGGESTED_POSITIONS.map((p) => `<option value="${esc(p)}">`).join("")}
          </datalist>
        </div>
        <div class="form-field full"><label>Quản lý trực tiếp (Trưởng phòng / Quản lý)</label>
          <input class="text-input" name="manager_name" list="emp-mgr-list" placeholder="Chọn hoặc nhập tên quản lý trực tiếp..." value="${esc(emp.manager_name || "")}"/>
          <datalist id="emp-mgr-list">
            ${mgrOpts.map((m) => `<option value="${esc(m.full_name)}">${esc(m.position)} (${esc(m.department)})</option>`).join("")}
          </datalist>
        </div>
        <div class="form-field"><label>Số điện thoại</label><input class="text-input" name="phone" value="${esc(emp.phone)}"/></div>
        <div class="form-field"><label>Email</label><input class="text-input" name="email" value="${esc(emp.email)}"/></div>
        <div class="form-field full"><label>Người liên hệ khi cần / Liên hệ khác (SĐT người thân, Zalo, FB...)</label><input class="text-input" name="contact_other" placeholder="VD: Bố 0983513716 hoặc Zalo 0901234567" value="${esc(emp.contact_other || "")}"/></div>
        <div class="form-field"><label>Ngày vào làm</label><input type="date" class="text-input" name="join_date" value="${esc(emp.join_date)}"/></div>
        <div class="form-field"><label>Trạng thái</label>
          <select class="select-input" name="status">
            ${["Đang làm việc", "Thử việc", "Tạm nghỉ", "Đã nghỉ việc"].map((s) => `<option ${emp.status === s ? "selected" : ""}>${s}</option>`).join("")}
          </select>
        </div>
        <div class="form-field"><label>Lương cơ bản (VNĐ)</label><input type="number" class="text-input" name="base_salary" value="${emp.base_salary}"/></div>
        <div class="form-field"><label>Phụ cấp (VNĐ)</label><input type="number" class="text-input" name="allowance" value="${emp.allowance}"/></div>
        <div class="form-field"><label>Số tài khoản</label><input class="text-input" name="bank_account" value="${esc(emp.bank_account)}"/></div>
        <div class="form-field"><label>Ngân hàng</label><input class="text-input" name="bank_name" value="${esc(emp.bank_name)}"/></div>
        <div class="form-field full"><label>Địa chỉ</label><input class="text-input" name="address" value="${esc(emp.address)}"/></div>
        <div class="form-field full"><label>Ghi chú</label><input class="text-input" name="notes" value="${esc(emp.notes || "")}"/></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="submit" class="btn btn-primary">${empId ? "Lưu thay đổi" : "Tạo hồ sơ"}</button>
      </div>
    </form>
  `);

  document.getElementById("emp-form").onsubmit = async (ev) => {
    ev.preventDefault();
    const body = Object.fromEntries(new FormData(ev.target).entries());
    body.base_salary = Number(body.base_salary || 0);
    body.allowance = Number(body.allowance || 0);
    if (!body.manager_pin) delete body.manager_pin;
    if (empId) {
      await api(`/api/employees/${empId}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      toast("Đã cập nhật hồ sơ nhân sự", "success");
    } else {
      await api("/api/employees", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      toast("Đã thêm nhân viên mới", "success");
    }
    closeModal();
    await refreshGlobalState();
    renderEmployees();
  };
}

function normalizeSpreadsheetHeader(h) {
  return String(h || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
}

function stripAccentsKey(str) {
  return String(str || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
}

function normalizePersonNameVi(raw) {
  const s = String(raw || "").replace(/\s+/g, " ").trim();
  if (!s) return "";
  return s
    .split(" ")
    .map((w) => {
      const low = w.toLowerCase();
      return low.length > 1 ? low[0].toUpperCase() + low.slice(1) : low.toUpperCase();
    })
    .join(" ");
}

function normalizeBranchLabel(raw) {
  const txt = String(raw || "").replace(/\s+/g, " ").trim();
  if (!txt) return "";
  const low = stripAccentsKey(txt);
  if (low.includes("me linh")) return "CN Mê Linh";
  if (low.includes("thanh tri")) return "CN Thanh Trì";
  if (low.includes("chuong my")) return "CN Chương Mỹ";
  if (low.includes("nam dinh")) return "CN Nam Định";
  if (low === "tru so" || low === "tru so chinh") return "Trụ sở chính";
  if (low.includes("hotline")) return "BP Hotline";
  if (low === "hcns" || low.includes("hanh chinh nhan su")) return "Phòng HCNS";
  return txt;
}

function normalizePositionLabelVi(raw) {
  const s = String(raw || "").replace(/\s+/g, " ").trim();
  if (!s) return "";
  const key = stripAccentsKey(s);
  const map = {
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
    "quan ly": "Quản lý",
    "hotline": "NV Hotline / CSKH",
    "cham soc khach hang": "Chăm sóc khách hàng",
    "marketing": "Marketing",
    "phong marketing": "Marketing",
    "dich vu": "Dịch vụ",
    "phong dich vu": "Phòng Dịch vụ",
    "xuong dich vu": "Xưởng dịch vụ",
    "dich vu tram sua chua": "Xưởng dịch vụ",
  };
  return map[key] || normalizePersonNameVi(s);
}

function normalizePhoneText(raw) {
  const s = String(raw || "").trim();
  if (!s) return "";
  const digits = s.replace(/\D+/g, "");
  if (digits.length === 9 && /^[35789]/.test(digits)) return "0" + digits;
  if (digits.length >= 9 && digits.length <= 11) return digits;
  return s;
}

function normalizeEmailText(raw) {
  let s = String(raw || "").trim().toLowerCase().replace(/\s+/g, "");
  if (!s) return "";
  s = s.replace(/đ/g, "d").normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  s = s.replace(/,com$/i, ".com").replace(/,vn$/i, ".vn");
  s = s.replace(/@(gmai|gmial|gmal|igmail|gmil|gmaill)\.com$/i, "@gmail.com");
  s = s.replace(/@gmail\.(con|co|cm|om)$/i, "@gmail.com");
  if (/@gmail$/i.test(s)) s += ".com";
  return s;
}

function normalizeContactOtherText(raw) {
  let s = String(raw || "").replace(/\s+/g, " ").trim();
  if (!s) return "";
  s = s.replace(/(^|\D)(0\d{2,3})[\s.](\d{3})[\s.](\d{3,4})(?!\d)/g, "$1$2$3$4");
  if (s.includes("•") || /(https?:\/\/|fb\.com\/|facebook\.com\/|zalo\.me\/)/i.test(s)) return s;
  s = s.replace(/(?:[\s.,:/-]*(?:sđt|sdt|điện thoại|dien thoai|tel|phone|dt)[\s.:/-]*)+/gi, " ");
  s = s.replace(/\s*\+\s*/g, " - ");
  s = s.replace(/\(\s*(0\d{8,10})\s*\)/g, " - $1");
  s = s.replace(/\s*[:\-]\s*(0\d{8,10})\b/g, " - $1");
  s = s.replace(/\s+(0\d{8,10})\b/g, " - $1");
  s = s.replace(/\s+/g, " ").trim();
  const parts = s.split(/\s+-\s+/).map((p) => p.replace(/^[\s.,\-:]+|[\s.,\-:]+$/g, "")).filter(Boolean);
  if (!parts.length) return s;
  return parts
    .map((p) => {
      if (/^0\d{8,10}$/.test(p)) return p;
      const idx = p.indexOf(":");
      if (idx > 0) {
        return `${normalizePersonNameVi(p.slice(0, idx))}: ${normalizePersonNameVi(p.slice(idx + 1))}`;
      }
      return normalizePersonNameVi(p);
    })
    .join(" - ");
}

function normalizeSpreadsheetDate(raw) {
  const s = String(raw || "").trim();
  if (!s) return "";
  if (/^\d{4,5}(?:\.0+)?$/.test(s)) {
    const num = Math.trunc(Number(s));
    if (num >= 1900 && num <= 2100) return String(num);
    if (num >= 15000 && num <= 70000) {
      const dt = new Date(Date.UTC(1899, 11, 30 + num));
      return dt.toISOString().slice(0, 10);
    }
  }
  const dmy = s.match(/^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})$/);
  if (dmy) return `${dmy[3]}-${dmy[2].padStart(2, "0")}-${dmy[1].padStart(2, "0")}`;
  const my = s.match(/^(?:t|tháng|thang)?\s*(\d{1,2})[-/.\s]+(\d{4})$/i);
  if (my) return `${my[2]}-${my[1].padStart(2, "0")}`;
  const yr = s.match(/^(?:năm|nam)\s*(\d{4})$/i);
  if (yr) return yr[1];
  return s;
}

function mapSpreadsheetRowToEmployee(rawRow) {
  const normMap = {};
  Object.entries(rawRow || {}).forEach(([k, v]) => {
    const nk = normalizeSpreadsheetHeader(k);
    if (nk && v !== undefined && v !== null && String(v).trim() !== "") {
      normMap[nk] = String(v).trim();
    }
  });
  const pick = (exactKeys, containsKeys = []) => {
    for (const k of exactKeys) {
      if (normMap[k] !== undefined) return normMap[k];
    }
    if (containsKeys.length > 0) {
      const allKeys = Object.keys(normMap);
      for (const frag of containsKeys) {
        const hit = allKeys.find((ak) => ak.includes(frag));
        if (hit) return normMap[hit];
      }
    }
    return "";
  };

  const full_name = pick(["ho_va_ten", "ho_ten", "ten", "nhan_vien", "quan_ly", "name", "full_name"]);
  if (!full_name || full_name.replace(/[-_,.\s]/g, "") === "") return null;

  const explicitRole = pick(["chuc_vu_chuc_danh", "chuc_vu", "chuc_danh", "vi_tri", "vai_tro", "position", "role", "title"]);
  const boPhan = pick(["bo_phan"]);
  const chiNhanh = pick(["chi_nhanh", "phong_ban_chi_nhanh", "phong_ban", "khoi", "department", "branch"]);

  let department = "";
  let position = explicitRole;
  if (chiNhanh && boPhan && !explicitRole) {
    // Google Form CSV: "Bộ phận" holds role (HCNS, Quản lý, Nhân viên Kinh doanh, Kế toán...) and "Chi Nhánh" holds branch
    department = normalizeBranchLabel(chiNhanh);
    position = normalizePositionLabelVi(boPhan);
  } else {
    department = normalizeBranchLabel(chiNhanh || boPhan) || "Phòng HCNS";
    position = normalizePositionLabelVi(explicitRole || boPhan || "Nhân viên");
  }

  const birthPlace = pick(["noi_sinh"]);
  const curAddr = pick(["hktt", "dia_chi", "dia_chi_hien_tai", "que_quan", "address"], ["dia_chi_hien_tai", "dia_chi_sau_sap_nhap"]);
  const rawEmail = pick(["email", "mail", "gmail", "dia_chi_email", "dia_chi_emai"], ["email", "emai"]);
  const rawNote = pick(["ghi_chu", "notes", "note"]);
  const notes = [rawNote, birthPlace ? `Nơi sinh: ${birthPlace}` : ""].filter(Boolean).join(" • ");

  return {
    code: pick(["ms", "ma_nv", "ma_nhan_vien", "code"]),
    full_name: normalizePersonNameVi(full_name),
    department,
    position,
    manager_name: normalizePersonNameVi(pick(["quan_ly_truc_tiep", "quan_ly", "truong_phong", "cap_tren", "manager", "manager_name"])),
    gender: pick(["gioi_tinh", "gender"]) || "Nam",
    dob: normalizeSpreadsheetDate(pick(["ngay_sinh", "nam_sinh", "dob"])),
    phone: normalizePhoneText(pick(["so_dien_thoai", "dien_thoai", "sdt", "phone", "mobile", "tel", "hotline"])),
    email: normalizeEmailText(rawEmail),
    contact_other: normalizeContactOtherText(pick(
      ["lien_he_khac_zalo_fb", "phuong_thuc_lien_lac", "lien_he_khac", "lien_he", "lien_lac", "zalo", "facebook", "fb", "contact", "contact_other"],
      ["nguoi_lien_he", "lien_he_khi_can", "lien_lac"]
    )),
    address: curAddr || birthPlace,
    cccd: pick(["cccd", "so_cccd", "cmnd"]),
    cccd_date: normalizeSpreadsheetDate(pick(["ngay_cap", "cccd_date"])),
    cccd_place: pick(["noi_cap", "cccd_place"]),
    join_date: normalizeSpreadsheetDate(pick(["ngay_vao_lam", "ngay_vao", "ngay_nhan_viec", "join_date"])),
    status: pick(["trang_thai", "status"]) || "Đang làm việc",
    base_salary: pick(["luong_co_ban", "luong_cb", "luong", "base_salary", "salary"]),
    allowance: pick(["phu_cap", "allowance"]),
    bank_account: pick(["so_tai_khoan", "stk", "bank_account"]),
    bank_name: pick(["ngan_hang", "bank", "bank_name"]),
    notes,
  };
}

async function downloadEmployeeTemplateXlsx() {
  const ok = await ensureXlsxLoaded();
  if (!ok) {
    toast("Không tải được bộ tạo file Excel", "error");
    return;
  }
  const headers = [
    "Họ và tên",
    "Phòng ban / Chi nhánh",
    "Chức vụ",
    "Quản lý trực tiếp",
    "Giới tính",
    "Ngày sinh",
    "Số điện thoại",
    "Email",
    "Liên hệ khi cần / Khác",
    "Địa chỉ",
    "CCCD",
    "Ngày vào làm",
    "Trạng thái",
    "Lương cơ bản",
    "Phụ cấp",
    "Số tài khoản",
    "Ngân hàng",
    "Ghi chú",
  ];
  const ws = XLSX.utils.aoa_to_sheet([headers]);
  ws["!cols"] = headers.map((h) => ({ wch: Math.max(16, h.length + 4) }));
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, ws, "Danh_Sach_Nhan_Su");
  XLSX.writeFile(wb, "Mau_Danh_Sach_Nhan_Su.xlsx");
}

async function exportEmployeesXlsx() {
  const ok = await ensureXlsxLoaded();
  if (!ok) {
    toast("Không tải được bộ xuất file Excel", "error");
    return;
  }
  const rows = await api("/api/employees");
  if (!rows || rows.length === 0) {
    toast("Chưa có nhân viên nào để xuất Excel", "warn");
    return;
  }
  const data = rows.map((e, idx) => ({
    "STT": idx + 1,
    "Họ và tên": e.full_name || "",
    "Phòng ban / Chi nhánh": e.department || "",
    "Chức vụ": e.position || "",
    "Quản lý trực tiếp": e.manager_name || "",
    "Giới tính": e.gender || "",
    "Ngày sinh": e.dob || "",
    "Số điện thoại": e.phone || "",
    "Email": e.email || "",
    "Liên hệ khi cần / Khác": e.contact_other || "",
    "Địa chỉ": e.address || "",
    "CCCD": e.cccd || "",
    "Ngày vào làm": e.join_date || "",
    "Trạng thái": e.status || "",
    "Lương cơ bản": e.base_salary || 0,
    "Phụ cấp": e.allowance || 0,
    "Số tài khoản": e.bank_account || "",
    "Ngân hàng": e.bank_name || "",
    "Ghi chú": e.notes || "",
  }));
  const ws = XLSX.utils.json_to_sheet(data);
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, ws, "Nhan_Su");
  XLSX.writeFile(wb, `Danh_Sach_Nhan_Su_${new Date().toISOString().slice(0, 10)}.xlsx`);
}

function openEmployeeImportModal() {
  let parsedRows = [];
  ensureXlsxLoaded();

  openModal("Nhập danh sách nhân sự", `
    <div style="display:flex;flex-direction:column;gap:16px">
      <div style="display:flex;justify-content:flex-end">
        <button type="button" class="btn btn-sm" onclick="downloadEmployeeTemplateXlsx()">
          <span class="btn-icon">${icon("download")}</span>
          <span>Tải file mẫu</span>
        </button>
      </div>

      <label class="upload-dropzone" id="emp-dropzone">
        <input type="file" id="emp-import-file" accept=".xlsx,.xls,.xlsm,.ods,.csv" style="display:none" />
        <div class="upload-dropzone-icon">${icon("upload")}</div>
        <div class="upload-dropzone-title" id="emp-dropzone-title">Chọn hoặc kéo thả file nhân sự vào đây</div>
        <div class="upload-dropzone-sub" id="emp-dropzone-sub">Hỗ trợ Excel (.xlsx, .xls) và CSV</div>
      </label>

      <label class="modern-check-row">
        <input type="checkbox" id="emp-import-update" checked />
        <span>Cập nhật tự động nếu trùng Số điện thoại hoặc Họ tên + Phòng ban</span>
      </label>

      <div id="emp-import-preview"></div>

      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="button" class="btn btn-primary" id="btn-confirm-emp-import" disabled>Xác nhận nhập vào hệ thống</button>
      </div>
    </div>
  `, 920);

  const dropzone = document.getElementById("emp-dropzone");
  const dzTitle = document.getElementById("emp-dropzone-title");
  const dzSub = document.getElementById("emp-dropzone-sub");
  const fileInput = document.getElementById("emp-import-file");
  const previewEl = document.getElementById("emp-import-preview");
  const confirmBtn = document.getElementById("btn-confirm-emp-import");

  async function processFile(file) {
    if (!file) return;
    dzTitle.textContent = file.name;
    dzSub.textContent = "Đang đọc dữ liệu...";
    dropzone.classList.add("has-file");

    const ok = await ensureXlsxLoaded();
    if (!ok) {
      dzSub.textContent = "Không tải được bộ đọc Excel";
      toast("Không tải được bộ đọc Excel, hãy tải lại trang", "error");
      return;
    }
    try {
      const buf = await file.arrayBuffer();
      const isCsv = file.name.toLowerCase().endsWith(".csv");
      const wb = isCsv
        ? XLSX.read(new TextDecoder("utf-8").decode(buf), { type: "string" })
        : XLSX.read(buf, { type: "array" });
      const firstSheet = wb.Sheets[wb.SheetNames[0]];
      const rawJson = XLSX.utils.sheet_to_json(firstSheet, { defval: "" });
      parsedRows = rawJson.map(mapSpreadsheetRowToEmployee).filter(Boolean);

      if (parsedRows.length === 0) {
        confirmBtn.disabled = true;
        dzSub.textContent = "Không tìm thấy cột Họ và tên hợp lệ";
        previewEl.innerHTML = `<div style="padding:12px 14px;background:var(--warning-bg);border:1px solid var(--warning-border);border-radius:10px;color:var(--warning)">Không tìm thấy dòng hợp lệ nào (cần ít nhất cột <strong>Họ và tên</strong>).</div>`;
        return;
      }

      dzSub.textContent = `Đã đọc xong • ${parsedRows.length} nhân sự / quản lý`;
      confirmBtn.disabled = false;
      const sample = parsedRows.slice(0, 8);
      previewEl.innerHTML = `
        <div style="font-weight:600;margin-bottom:8px;color:var(--success)">Tìm thấy ${parsedRows.length} hồ sơ sẵn sàng nhập:</div>
        <div class="table-wrap" style="max-height:240px;overflow:auto;border:1px solid var(--border);border-radius:12px">
          <table>
            <thead>
              <tr><th class="col-stt">STT</th><th class="col-name">Họ và tên</th><th class="col-dept">Phòng ban</th><th class="col-dept">Chức vụ</th><th class="col-code">Số điện thoại</th><th>Email</th><th>Liên hệ khi cần / Khác</th></tr>
            </thead>
            <tbody>
              ${sample.map((r, idx) => `
                <tr>
                  <td class="col-stt">${idx + 1}</td>
                  <td class="col-name"><strong>${esc(r.full_name)}</strong></td>
                  <td class="col-dept">${esc(r.department)}</td>
                  <td class="col-dept">${esc(r.position)}</td>
                  <td style="white-space:nowrap">${esc(r.phone || "—")}</td>
                  <td>${esc(r.email || "—")}</td>
                  <td>${esc(r.contact_other || "—")}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
        ${parsedRows.length > 8 ? `<div style="font-size:12.5px;color:var(--text-muted);margin-top:6px">...và ${parsedRows.length - 8} người khác.</div>` : ""}
      `;
    } catch (err) {
      confirmBtn.disabled = true;
      dzSub.textContent = "File lỗi hoặc không đọc được";
      previewEl.innerHTML = `<div style="padding:12px 14px;background:var(--danger-bg);border:1px solid var(--danger-border);border-radius:10px;color:var(--danger)">Không đọc được file: ${esc(err.message)}</div>`;
    }
  }

  fileInput.onchange = (ev) => processFile(ev.target.files && ev.target.files[0]);
  dropzone.addEventListener("dragover", (ev) => {
    ev.preventDefault();
    dropzone.classList.add("is-dragover");
  });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("is-dragover"));
  dropzone.addEventListener("drop", (ev) => {
    ev.preventDefault();
    dropzone.classList.remove("is-dragover");
    const file = ev.dataTransfer && ev.dataTransfer.files && ev.dataTransfer.files[0];
    if (file) processFile(file);
  });

  confirmBtn.onclick = async () => {
    if (parsedRows.length === 0) return;
    confirmBtn.disabled = true;
    try {
      const update_existing = document.getElementById("emp-import-update").checked;
      const res = await api("/api/employees/import", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rows: parsedRows, update_existing }),
      });
      toast(`Đã nhập ${res.created} mới, cập nhật ${res.updated}` + (res.skipped ? `, bỏ qua ${res.skipped}` : ""), "success");
      closeModal();
      await refreshGlobalState();
      renderEmployees();
    } catch (err) {
      confirmBtn.disabled = false;
      toast(`Lỗi nhập danh sách: ${err.message}`, "error");
    }
  };
}

// ---------- 3. RECRUITMENT & BRIDGE ----------

async function renderRecruitment() {
  const [rows, syncInfo] = await Promise.all([
    api(`/api/candidates?status=${encodeURIComponent(state.candidateStatusFilter)}`, { noCache: true }),
    api("/api/recruitment/sync-info", { noCache: true }),
  ]);
  state.candidateMap = {};
  rows.forEach((c) => { state.candidateMap[c.id] = c; });

  document.getElementById("content-area").innerHTML = `
    <div class="sync-banner">
      <div>
        <div style="font-weight:600;font-size:15.5px">Liên kết Hệ thống Tuyển dụng</div>
        <div style="font-size:13.5px;color:var(--text-muted);margin-top:2px">
          <strong>${syncInfo.last_sync ? "Đã đồng bộ" : "Chưa đồng bộ"}</strong>
        </div>
      </div>
      <div class="toolbar-group">
        ${syncInfo.recruitment_mounted ? `<a href="${esc(syncInfo.recruitment_web_url)}" target="_blank" class="btn btn-sm"><span>Mở Web Tuyển dụng</span><span class="btn-icon">${icon("external")}</span></a>` : ""}
        <button class="btn btn-sm btn-primary" onclick="syncRecruitmentCloud()">
          <span class="btn-icon">${icon("refresh")}</span>
          <span>Đồng bộ từ Web Tuyển dụng</span>
        </button>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div class="toolbar-group">
          <h3 class="card-title">Danh sách Ứng viên (${rows.length})</h3>
          <select class="select-input" id="cand-status-filter">
            <option value="">Tất cả giai đoạn</option>
            ${["Hẹn phỏng vấn", "Trúng tuyển", "Đang đánh giá", "Cân nhắc thêm", "Đã nhận việc", "Không đạt", "Từ chối", "Không đến phỏng vấn", "Từ chối nhận việc"].map((s) => `<option ${state.candidateStatusFilter === s ? "selected" : ""}>${s}</option>`).join("")}
          </select>
        </div>
        <button class="btn btn-sm" onclick="openCandidateForm()">
          <span class="btn-icon">${icon("plus")}</span>
          <span>Thêm ứng viên</span>
        </button>
      </div>
      ${
        rows.length === 0
          ? renderEmptyState(
              "target",
              "Chưa có ứng viên nào",
              "Bấm \"Đồng bộ từ Web Tuyển dụng\" để kéo ứng viên từ hệ thống Tuyển dụng, hoặc mở Web Tuyển dụng để nhập & chấm điểm ứng viên.",
              `<button class="btn btn-primary" onclick="syncRecruitmentCloud()">Đồng bộ từ Web Tuyển dụng</button>
               ${syncInfo.recruitment_mounted ? `<a href="${esc(syncInfo.recruitment_web_url)}" target="_blank" class="btn">Mở Web Tuyển dụng</a>` : ""}`
            )
          : `<div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th class="col-stt">STT</th><th class="col-name">Ứng viên</th><th class="col-note">Địa chỉ</th><th class="col-code">Email</th><th class="col-dept">Vị trí / Nguồn</th>
                    <th class="col-tight">Điểm</th><th class="col-status">Trạng thái</th><th class="col-actions">Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  ${rows
                    .map(
                      (c, idx) => `
                    <tr>
                      <td class="col-stt">${idx + 1}</td>
                      <td class="col-name">
                        <strong>${esc(c.full_name)}</strong>
                        <div style="font-size:12px;color:var(--text-muted)">${esc(c.phone || "—")}${c.dob ? ` • ${esc(c.dob)}` : ""}</div>
                      </td>
                      <td class="col-note" style="font-size:12.5px">${esc(c.address || "—")}</td>
                      <td class="col-code" style="font-size:12.5px">${c.email ? `<a href="mailto:${esc(c.email)}">${esc(c.email)}</a>` : "—"}</td>
                      <td class="col-dept">
                        <div>${esc(c.position)}</div>
                        <div style="font-size:12px;color:var(--text-muted)">${esc(c.source || "—")}${c.source_system === "he-thong-tuyen-dung" ? " • Web TD" : ""}</div>
                      </td>
                      <td class="col-tight">${c.score_summary ? `<strong>${esc(c.score_summary)}</strong>` : (c.rating ? `${c.rating}/5` : "—")}</td>
                      <td class="col-status">${statusBadge(c.status)}</td>
                      <td class="center" style="white-space:nowrap">
                        ${
                          (c.status === "Trúng tuyển" || c.status === "Đạt phỏng vấn") && !c.converted_employee_id
                            ? `<button class="btn btn-xs btn-success" onclick="openHireCandidateById(${c.id})">Tiếp nhận → NV</button>`
                            : (c.converted_employee_id ? `<button class="btn btn-xs" onclick="openEmployeeProfile(${c.converted_employee_id})">Xem NV</button>` : "")
                        }
                        <button class="btn btn-xs" onclick="openHrCandidateEmailModal(${c.id})">Gửi Mail</button>
                        <button class="btn btn-xs" onclick="openCandidateForm(${c.id})">Sửa</button>
                        <button class="btn btn-xs btn-danger" onclick="deleteCandidate(${c.id})">Xóa</button>
                      </td>
                    </tr>
                  `
                    )
                    .join("")}
                </tbody>
              </table>
            </div>`
      }
    </div>
  `;

  document.getElementById("cand-status-filter").onchange = (ev) => {
    state.candidateStatusFilter = ev.target.value;
    renderRecruitment();
  };
}

async function syncRecruitmentCloud() {
  try {
    const res = await api("/api/recruitment/sync-workspace", { method: "POST" });
    toast(`Đã đồng bộ ${res.created} mới, ${res.updated} cập nhật từ Web Tuyển dụng`, "success");
    await refreshGlobalState();
    renderRecruitment();
  } catch (err) {
    toast(`Không thể đồng bộ từ Web Tuyển dụng: ${err.message}`, "error");
  }
}

function openImportRecruitmentJsonModal() {
  let selectedFile = null;
  openModal("Nhập sao lưu ứng viên (JSON)", `
    <form id="imp-rec-json-form" style="display:flex;flex-direction:column;gap:16px">
      <label class="upload-dropzone" id="rec-json-dropzone">
        <input type="file" name="file" id="rec-json-file" accept=".json,application/json" style="display:none"/>
        <div class="upload-dropzone-icon">${icon("upload")}</div>
        <div class="upload-dropzone-title" id="rec-json-dz-title">Chọn hoặc kéo thả file JSON vào đây</div>
        <div class="upload-dropzone-sub" id="rec-json-dz-sub">File sao lưu (.json) tải từ Web Tuyển dụng</div>
      </label>

      <div id="rec-json-preview"></div>

      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="submit" class="btn btn-primary" id="btn-confirm-rec-json" disabled>Nhập ứng viên</button>
      </div>
    </form>
  `, 560);

  const dz = document.getElementById("rec-json-dropzone");
  const fileInp = document.getElementById("rec-json-file");
  const dzTitle = document.getElementById("rec-json-dz-title");
  const dzSub = document.getElementById("rec-json-dz-sub");
  const previewEl = document.getElementById("rec-json-preview");
  const submitBtn = document.getElementById("btn-confirm-rec-json");

  async function handleJsonFile(file) {
    if (!file) return;
    selectedFile = file;
    dz.classList.add("has-file");
    dzTitle.textContent = file.name;
    dzSub.textContent = "Đang kiểm tra dữ liệu...";
    try {
      const txt = await file.text();
      const parsed = JSON.parse(txt);
      const list = Array.isArray(parsed) ? parsed : (Array.isArray(parsed.data) ? parsed.data : []);
      if (!list.length) {
        submitBtn.disabled = true;
        dzSub.textContent = "Không tìm thấy ứng viên trong file";
        previewEl.innerHTML = `<div class="kpi-import-alert">File JSON không chứa hồ sơ ứng viên nào.</div>`;
        return;
      }
      dzSub.textContent = `${list.length} ứng viên • ${formatFileSizeBytes(file.size)}`;
      submitBtn.disabled = false;
      submitBtn.textContent = `Nhập ${list.length} ứng viên`;
      previewEl.innerHTML = "";
    } catch (err) {
      submitBtn.disabled = true;
      dzSub.textContent = "File JSON không hợp lệ";
      previewEl.innerHTML = `<div class="kpi-import-alert is-danger">Lỗi đọc JSON: ${esc(err.message)}</div>`;
    }
  }

  fileInp.onchange = (ev) => handleJsonFile(ev.target.files && ev.target.files[0]);
  dz.addEventListener("dragover", (ev) => { ev.preventDefault(); dz.classList.add("is-dragover"); });
  dz.addEventListener("dragleave", () => dz.classList.remove("is-dragover"));
  dz.addEventListener("drop", (ev) => {
    ev.preventDefault();
    dz.classList.remove("is-dragover");
    const f = ev.dataTransfer && ev.dataTransfer.files && ev.dataTransfer.files[0];
    if (f) handleJsonFile(f);
  });

  document.getElementById("imp-rec-json-form").onsubmit = async (ev) => {
    ev.preventDefault();
    if (!selectedFile) return;
    submitBtn.disabled = true;
    const fd = new FormData();
    fd.append("file", selectedFile);
    try {
      const res = await api("/api/recruitment/import-json", { method: "POST", body: fd });
      toast(`Đã nhập ${res.created} mới, ${res.updated} cập nhật`, "success");
      closeModal();
      await refreshGlobalState();
      renderRecruitment();
    } catch (err) {
      submitBtn.disabled = false;
      toast(`Lỗi import JSON: ${err.message}`, "error");
    }
  };
}

function openHireCandidateById(candId) {
  const c = state.candidateMap[candId];
  if (c) openHireCandidateModal(c);
}

function openHireCandidateModal(c) {
  const today = new Date().toISOString().slice(0, 10);
  openModal(`Tiếp nhận nhân viên — ${c.full_name}`, `
    <form id="hire-cand-form">
      <div class="form-grid">
        <div class="form-field"><label>Chi nhánh / Phòng ban *</label>
          <select class="select-input" name="department">${BRANCHES.map((b) => `<option ${c.department === b ? "selected" : ""}>${esc(b)}</option>`).join("")}</select>
        </div>
        <div class="form-field"><label>Chức danh *</label><input class="text-input" name="position" value="${esc(c.position)}" required/></div>
        <div class="form-field"><label>Loại hợp đồng</label>
          <select class="select-input" name="contract_type"><option>Thử việc</option><option>XĐTH 1 năm</option><option>XĐTH 3 năm</option></select>
        </div>
        <div class="form-field"><label>Ngày vào làm</label><input type="date" class="text-input" name="join_date" value="${today}"/></div>
        <div class="form-field"><label>Lương cơ bản (VNĐ)</label><input type="number" class="text-input" name="base_salary" value="${c.expected_salary || 9000000}"/></div>
        <div class="form-field"><label>Phụ cấp (VNĐ)</label><input type="number" class="text-input" name="allowance" value="1500000"/></div>
        <div class="form-field full"><label>Số CCCD (nếu có)</label><input class="text-input" name="cccd" placeholder="Nhập số CCCD nếu đã thu hồ sơ"/></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="submit" class="btn btn-primary">Xác nhận tiếp nhận & Tạo HĐ</button>
      </div>
    </form>
  `, 560);
  document.getElementById("hire-cand-form").onsubmit = async (ev) => {
    ev.preventDefault();
    const body = Object.fromEntries(new FormData(ev.target).entries());
    body.base_salary = Number(body.base_salary || 0);
    body.allowance = Number(body.allowance || 0);
    const res = await api(`/api/candidates/${c.id}/hire`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    toast(`Đã tạo hồ sơ nhân viên mới kèm hợp đồng ${body.contract_type}`, "success");
    closeModal();
    await refreshGlobalState();
    renderRecruitment();
  };
}

function openHrCandidateEmailModal(candId) {
  const c = state.candidateMap[candId];
  if (!c) return;
  const stLower = String(c.status || "").toLowerCase();
  let defaultType = "interview";
  if (stLower.includes("trúng tuyển") || stLower.includes("đạt phỏng vấn") || stLower.includes("đã nhận việc")) {
    defaultType = "offer";
  } else if (stLower.includes("không đến")) {
    defaultType = "no_show";
  } else if (stLower.includes("không đạt") || stLower.includes("từ chối")) {
    defaultType = "reject";
  }

  openModal(`Gửi Email Ứng viên — ${c.full_name}`, `
    <form id="hr-cand-email-form">
      <div class="form-grid">
        <div class="form-field">
          <label>Mẫu email *</label>
          <select class="select-input" name="email_type" id="hr-ce-type">
            <option value="interview" ${defaultType === "interview" ? "selected" : ""}>Thư mời phỏng vấn</option>
            <option value="offer" ${defaultType === "offer" ? "selected" : ""}>Thông báo trúng tuyển</option>
            <option value="reject" ${defaultType === "reject" ? "selected" : ""}>Thư cảm ơn (Không đạt)</option>
            <option value="no_show" ${defaultType === "no_show" ? "selected" : ""}>Nhắc vắng phỏng vấn</option>
          </select>
        </div>
        <div class="form-field">
          <label>Email nhận *</label>
          <input type="email" class="text-input" name="to_email" id="hr-ce-email" required value="${esc(c.email || "")}" placeholder="ungvien@gmail.com" />
        </div>
        <div class="form-field">
          <label>Họ tên ứng viên *</label>
          <input class="text-input" name="full_name" id="hr-ce-name" required value="${esc(c.full_name || "")}" />
        </div>
        <div class="form-field">
          <label>Vị trí / Chức danh *</label>
          <input class="text-input" name="position" id="hr-ce-position" required value="${esc(c.position || "")}" />
        </div>
      </div>

      <div id="hr-ce-interview-box" class="form-grid ${defaultType === "interview" ? "" : "hidden"}" style="margin-top:10px;padding:12px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;">
        <div class="form-field"><label>Thời gian phỏng vấn</label><input class="text-input" name="interview_time" id="hr-ce-int-time" value="${esc(c.interview_date || "")}" placeholder="14h00, ngày 15/09/2026" /></div>
        <div class="form-field"><label>Hạn xác nhận tham dự</label><input class="text-input" name="confirm_deadline" id="hr-ce-deadline" placeholder="13/09/2026" /></div>
        <div class="form-field"><label>Địa điểm phỏng vấn</label><input class="text-input" name="interview_location" id="hr-ce-int-loc" value="${esc(getCompanyInfo().address || "Trụ sở công ty")}" /></div>
        <div class="form-field"><label>Điện thoại HCNS</label><input class="text-input" name="hcns_phone" id="hr-ce-phone" value="${esc(getCompanyInfo().hotline || "")}" /></div>
      </div>

      <div id="hr-ce-offer-box" class="form-grid ${defaultType === "offer" ? "" : "hidden"}" style="margin-top:10px;padding:12px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;">
        <div class="form-field"><label>Phòng ban</label><input class="text-input" name="department" id="hr-ce-dept" value="${esc(c.department || "Tổ chức Hành chính")}" /></div>
        <div class="form-field"><label>Ngày bắt đầu làm việc</label><input class="text-input" name="start_date" id="hr-ce-start" placeholder="25/11/2026" /></div>
        <div class="form-field"><label>Địa điểm làm việc</label><input class="text-input" name="work_location" id="hr-ce-wloc" value="${esc(getCompanyInfo().name)}" /></div>
        <div class="form-field"><label>Thời gian làm việc</label><input class="text-input" name="work_hours" id="hr-ce-whrs" value="${esc(getCompanyInfo().work_hours)}" /></div>
        <div class="form-field"><label>Mức lương chính thức</label><input class="text-input" name="official_salary" id="hr-ce-osal" value="${c.expected_salary ? `${Number(c.expected_salary).toLocaleString("vi-VN")} VNĐ` : ""}" placeholder="Ví dụ: 12.000.000 VNĐ" /></div>
        <div class="form-field"><label>Lương Thử việc</label><input class="text-input" name="probation_salary" id="hr-ce-psal" value="2 tháng" /></div>
      </div>

      <div style="margin-top:12px;padding:12px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;gap:8px;flex-wrap:wrap;">
          <strong style="font-size:12.5px;color:#334155;">Xem trước nội dung email</strong>
          <label style="font-size:12px;color:#475569;display:inline-flex;align-items:center;gap:6px;cursor:pointer;">
            <input type="checkbox" name="update_status" id="hr-ce-upd" checked />
            <span>Tự động cập nhật giai đoạn ứng viên</span>
          </label>
        </div>
        <pre id="hr-ce-preview" style="margin:0;white-space:pre-wrap;font-family:inherit;font-size:12.5px;line-height:1.55;color:#0f172a;max-height:210px;overflow:auto;"></pre>
      </div>

      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="submit" class="btn btn-primary" id="hr-ce-submit">Gửi Email ngay</button>
      </div>
    </form>
  `, 680);

  const renderPreview = () => {
    const comp = getCompanyInfo();
    const t = document.getElementById("hr-ce-type").value;
    document.getElementById("hr-ce-interview-box").classList.toggle("hidden", t !== "interview");
    document.getElementById("hr-ce-offer-box").classList.toggle("hidden", t !== "offer");
    const name = (document.getElementById("hr-ce-name").value || "").trim() || "Anh/Chị";
    const position = (document.getElementById("hr-ce-position").value || "").trim() || "vị trí ứng tuyển";
    const pre = document.getElementById("hr-ce-preview");
    if (t === "interview") {
      const iTime = (document.getElementById("hr-ce-int-time").value || "").trim() || "Theo lịch đã trao đổi với Bộ phận HCNS";
      const iLoc = (document.getElementById("hr-ce-int-loc").value || "").trim() || comp.address || "Trụ sở công ty";
      const deadline = (document.getElementById("hr-ce-deadline").value || "").trim();
      const phone = (document.getElementById("hr-ce-phone").value || "").trim() || comp.hotline || "Bộ phận HCNS";
      const confirmLine = deadline
        ? `Anh/Chị vui lòng phản hồi email này để xác nhận tham dự trước ngày ${deadline}.`
        : "Anh/Chị vui lòng phản hồi email này để xác nhận tham dự buổi phỏng vấn.";
      pre.textContent =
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
    } else if (t === "offer") {
      const dept = (document.getElementById("hr-ce-dept").value || "").trim() || "Tổ chức Hành chính";
      const startD = (document.getElementById("hr-ce-start").value || "").trim() || "Theo trao đổi cụ thể với Bộ phận HCNS";
      const wLoc = (document.getElementById("hr-ce-wloc").value || "").trim() || comp.name;
      const wHrs = (document.getElementById("hr-ce-whrs").value || "").trim() || comp.work_hours;
      const oSal = (document.getElementById("hr-ce-osal").value || "").trim() || "Theo thỏa thuận & quy định Công ty";
      const pSal = (document.getElementById("hr-ce-psal").value || "").trim() || "2 tháng";
      pre.textContent =
`Kính gửi: ${name}
Trước hết, Công ty xin cảm ơn Quý Anh/Chị đã tham gia quá trình tuyển dụng tại công ty chúng tôi.
Sau khi xem xét hồ sơ và kết quả phỏng vấn, chúng tôi vui mừng thông báo rằng Anh/Chị đã được lựa chọn cho vị trí ${position}.
Thông tin công việc như sau:
Chức danh: ${position}
Phòng ban: ${dept}
Ngày bắt đầu làm việc: ${startD}
Địa điểm làm việc: ${wLoc}
Thời gian làm việc: ${wHrs}
Mức lương chính thức: ${oSal}
Lương Thử việc: ${pSal}
Chế độ phúc lợi: Theo quy định của Công ty và pháp luật hiện hành.
Chúng tôi tin rằng với năng lực và kinh nghiệm của mình, Anh/Chị sẽ đóng góp tích cực vào sự phát triển của Công ty.
Trân trọng,`;
    } else if (t === "no_show") {
      pre.textContent = `Xin chào ${name},\n\nPhòng HCNS ${comp.name} ghi nhận bạn chưa tham dự buổi phỏng vấn vị trí ${position}. Nếu cần sắp xếp lại lịch hẹn, vui lòng phản hồi email này hoặc liên hệ trực tiếp với Phòng HCNS.\n\nTrân trọng,`;
    } else {
      pre.textContent = `Xin chào ${name},\n\nCảm ơn bạn đã quan tâm và ứng tuyển vị trí ${position} tại ${comp.name}. Rất tiếc ở đợt tuyển dụng lần này hồ sơ của bạn chưa phù hợp với nhu cầu hiện tại; chúng tôi xin phép lưu thông tin để liên hệ khi có cơ hội phù hợp.\n\nTrân trọng,`;
    }
  };

  renderPreview();
  const form = document.getElementById("hr-cand-email-form");
  form.addEventListener("input", renderPreview);
  document.getElementById("hr-ce-type").addEventListener("change", renderPreview);
  form.onsubmit = async (ev) => {
    ev.preventDefault();
    const btn = document.getElementById("hr-ce-submit");
    btn.disabled = true;
    btn.textContent = "Đang gửi...";
    try {
      const fd = new FormData(form);
      const body = Object.fromEntries(fd.entries());
      body.candidate_id = c.id;
      body.update_status = document.getElementById("hr-ce-upd").checked;
      const res = await api("/api/candidates/send-custom-email", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      toast(res.detail || `Đã gửi email tới ${body.to_email}`, "success");
      closeModal();
      await refreshGlobalState();
      renderRecruitment();
    } catch (err) {
      toast(err.message || "Không gửi được email", "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Gửi Email ngay";
    }
  };
}

async function deleteCandidate(id) {
  if (!confirm("Xóa hồ sơ ứng viên này?")) return;
  await api(`/api/candidates/${id}`, { method: "DELETE" });
  toast("Đã xóa ứng viên", "info");
  await refreshGlobalState();
  renderRecruitment();
}

async function openCandidateForm(candId = null) {
  let c = {
    full_name: "", dob: "", address: "", phone: "", email: "", education: "", experience: "", position: "Nhân viên Kinh doanh",
    department: getDefaultDepartment(), source: "TopCV", interview_date: "", interviewer: "Phòng HCNS",
    status: "Đang đánh giá", rating: 3, expected_salary: 9000000, notes: "",
  };
  if (candId) {
    const all = await api("/api/candidates");
    c = all.find((x) => x.id === candId) || c;
  }
  openModal(candId ? "Cập nhật ứng viên" : "Thêm ứng viên mới", `
    <form id="cand-form">
      <div class="form-grid">
        <div class="form-field"><label>Họ và tên *</label><input class="text-input" name="full_name" required value="${esc(c.full_name)}"/></div>
        <div class="form-field"><label>Số điện thoại</label><input class="text-input" name="phone" value="${esc(c.phone)}"/></div>
        <div class="form-field"><label>Năm sinh / Ngày sinh</label><input class="text-input" name="dob" value="${esc(c.dob || "")}"/></div>
        <div class="form-field"><label>Email</label><input class="text-input" name="email" value="${esc(c.email)}"/></div>
        <div class="form-field"><label>Vị trí ứng tuyển</label><input class="text-input" name="position" value="${esc(c.position)}"/></div>
        <div class="form-field"><label>Chi nhánh tuyển dụng</label>
          <select class="select-input" name="department">${BRANCHES.map((b) => `<option ${c.department === b ? "selected" : ""}>${esc(b)}</option>`).join("")}</select>
        </div>
        <div class="form-field"><label>Kênh / Nguồn</label><input class="text-input" name="source" value="${esc(c.source)}"/></div>
        <div class="form-field"><label>Người phỏng vấn</label><input class="text-input" name="interviewer" value="${esc(c.interviewer)}"/></div>
        <div class="form-field"><label>Giai đoạn / Trạng thái</label>
          <select class="select-input" name="status">${["Đang đánh giá", "Hẹn phỏng vấn", "Cân nhắc thêm", "Trúng tuyển", "Đã nhận việc", "Không đạt", "Từ chối", "Không đến phỏng vấn", "Từ chối nhận việc"].map((s) => `<option ${c.status === s ? "selected" : ""}>${s}</option>`).join("")}</select>
        </div>
        <div class="form-field"><label>Lương kỳ vọng</label><input type="number" class="text-input" name="expected_salary" value="${c.expected_salary}"/></div>
        <div class="form-field full"><label>Địa chỉ</label><input class="text-input" name="address" value="${esc(c.address || "")}"/></div>
        <div class="form-field full"><label>Ghi chú phỏng vấn</label><textarea class="textarea-input" name="notes">${esc(c.notes)}</textarea></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="submit" class="btn btn-primary">Lưu ứng viên</button>
      </div>
    </form>
  `);
  document.getElementById("cand-form").onsubmit = async (ev) => {
    ev.preventDefault();
    const body = Object.fromEntries(new FormData(ev.target).entries());
    body.expected_salary = Number(body.expected_salary || 0);
    let res;
    if (candId) {
      res = await api(`/api/candidates/${candId}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    } else {
      res = await api("/api/candidates", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    }
    toast(res && res.email_queued ? "Đã lưu & tự động gửi email thông báo cho ứng viên" : "Đã lưu thông tin ứng viên", "success");
    closeModal();
    await refreshGlobalState();
    renderRecruitment();
  };
}

// ---------- 4. CONTRACTS & DOCUMENT TEMPLATES ----------

function getDocMeta() {
  const comp = getCompanyInfo();
  const saved = (state.docTemplates && state.docTemplates.doc_meta) || {};
  return {
    company_name: (saved.company_name || comp.name || "Hệ thống Quản trị Nhân sự").trim(),
    company_address: (saved.company_address || comp.address || "").trim(),
    director_name: (saved.director_name || comp.director_name || "Tổng Giám đốc").trim(),
    director_title: (saved.director_title || "Tổng Giám đốc").trim(),
  };
}

function getDefaultDocTemplate(key) {
  if (key === "contract_dao_tao") {
    return {
      label: "Hợp đồng Đào tạo nghề",
      title: "HỢP ĐỒNG ĐÀO TẠO NGHỀ",
      subtitle: "",
      legal_basis: "Căn cứ Bộ luật lao động năm 2019\nCăn cứ vào các văn bản hướng dẫn thi hành của Bộ luật lao động hiện hành;",
      body: [
        "Hai bên thống nhất ký kết Hợp đồng đào tạo nghề với các điều khoản sau đây:",
        "",
        "Điều 1: NGHỀ ĐÀO TẠO VÀ MỤC TIÊU",
        "1.1 Nghề/vị trí đào tạo: {{chuc_danh}}",
        "1.2 Thời gian: Từ ngày {{tu_ngay}} đến ngày {{den_ngay}}",
        "1.3 Địa điểm đào tạo: {{dia_chi_cong_ty}} hoặc địa điểm khác do Bên A bố trí phù hợp với chương trình đào tạo.",
        "1.4 Mục tiêu: Trang bị kiến thức sản phẩm, quy trình làm việc và kỹ năng nghiệp vụ cần thiết để Bên B đáp ứng yêu cầu của vị trí {{chuc_danh}}.",
        "1.5 Nội dung đào tạo gồm:",
        "- Kiến thức về Công ty, cơ cấu tổ chức, quy định nội bộ và quy trình phối hợp công việc;",
        "- Kiến thức chuyên môn, sản phẩm/dịch vụ và chính sách nghiệp vụ;",
        "- Kỹ năng giao tiếp, tư vấn, xử lý tình huống và thực hành theo hướng dẫn của người phụ trách.",
        "1.6 Kế hoạch đào tạo chi tiết và kết quả đánh giá từng giai đoạn được lập thành phụ lục kèm theo hợp đồng.",
        "",
        "Điều 2: KHOẢN HỖ TRỢ VÀ CHI PHÍ ĐÀO TẠO",
        "**2.1. Quyền lợi:**",
        "2.1.1 Bên A hỗ trợ Bên B trong thời gian đào tạo với mức: **{{luong}} VNĐ/Tháng**",
        "2.1.2 Hình thức trả: Trả qua tài khoản Ngân hàng hoặc tiền mặt vào ngày 10 hàng tháng.",
        "**2.2. Quyền và nghĩa vụ của Bên B:**",
        "2.2.1 Tham gia chương trình đào tạo đầy đủ, chủ động học tập và thực hành theo hướng dẫn.",
        "2.2.2 Chấp hành nội quy, quy định an toàn và bảo mật thông tin, dữ liệu khách hàng của Công ty.",
        "2.2.3 Bảo quản và hoàn trả tài sản, thiết bị, tài liệu được giao khi kết thúc đào tạo.",
        "",
        "Điều 3: QUYỀN VÀ NGHĨA VỤ CỦA BÊN A",
        "3.1 Tổ chức đào tạo theo mục tiêu, nội dung và kế hoạch đã thống nhất; bố trí người hướng dẫn phù hợp.",
        "3.2 Cung cấp tài liệu, điều kiện cần thiết và chi trả khoản hỗ trợ đúng thỏa thuận.",
        "3.3 Theo dõi, đánh giá kết quả đào tạo và thông báo cho Bên B.",
        "",
        "Điều 4: CHẤM DỨT HỢP ĐỒNG",
        "4.1 Hợp đồng chấm dứt khi hoàn thành chương trình đào tạo, theo thỏa thuận bằng văn bản hoặc theo quy định pháp luật.",
        "4.2 Khi chấm dứt hợp đồng, hai bên phối hợp đối chiếu các khoản tồn đọng và bàn giao tài sản, tài liệu (nếu có).",
        "",
        "Điều 5: ĐIỀU KHOẢN THI HÀNH",
        "1. Hai bên cam kết thực hiện đúng các nội dung đã thỏa thuận. Mọi sửa đổi, bổ sung phải được lập thành văn bản.",
        "2. Hợp đồng được lập thành 02 bản có giá trị như nhau, mỗi bên giữ 01 bản và có hiệu lực từ ngày ký.",
      ].join("\n"),
      footer: "Hợp đồng này làm tại {{ten_cong_ty}}, vào ngày {{ngay_ky}}",
      signer_title: "NGƯỜI SỬ DỤNG LAO ĐỘNG",
    };
  }
  if (key === "contract_thu_viec") {
    return {
      label: "Thỏa thuận Thử việc",
      title: "THỎA THUẬN THỬ VIỆC",
      subtitle: "",
      legal_basis: "Căn cứ Bộ luật lao động năm 2019\nCăn cứ vào các văn bản hướng dẫn thi hành của Bộ luật lao động hiện hành;",
      body: [
        "Thỏa thuận ký kết Thỏa thuận thử việc và cam kết làm đúng những điều khoản sau đây:",
        "",
        "Điều 1: Thời hạn và công việc thử việc",
        "- Loại hợp đồng: **{{loai_hd}}**",
        "- Từ ngày: **{{tu_ngay}}** đến ngày: **{{den_ngay}}**",
        "- Địa điểm làm việc: {{dia_chi_cong_ty}}",
        "- Chức danh công việc: **{{chuc_danh}}**",
        "- Công việc phải làm: theo sự phân công của Công ty.",
        "",
        "Điều 2: Chế độ làm việc",
        "- Thời giờ làm việc: 48 giờ/tuần (theo lịch điều động của Công ty).",
        "- Sáng làm việc từ: 08h00 đến 12h00; Chiều từ: 13h00 đến 17h00.",
        "- Điều kiện an toàn và vệ sinh lao động tại nơi làm việc theo quy định hiện hành của Nhà nước.",
        "",
        "Điều 3: Nghĩa vụ và quyền lợi của người lao động",
        "**1. Quyền lợi:**",
        "- Mức lương thử việc: **{{luong}} VNĐ/Tháng**",
        "- Hình thức trả lương: Chuyển khoản ngân hàng hoặc tiền mặt vào ngày 10 hàng tháng.",
        "- Được trang bị các dụng cụ cần thiết để làm việc; nghỉ phép, lễ, tết theo quy định của pháp luật và Công ty.",
        "**2. Nghĩa vụ:**",
        "- Hoàn thành tốt công việc được giao, chấp hành nội quy kỷ luật lao động và bảo mật thông tin.",
        "- Chấm dứt thỏa thuận thử việc: Mỗi bên có quyền hủy bỏ thỏa thuận thử việc mà không cần báo trước và không phải bồi thường.",
        "",
        "Điều 4: Nghĩa vụ và quyền hạn của người sử dụng lao động",
        "- Bảo đảm việc làm, thanh toán đầy đủ, đúng thời hạn quyền lợi cho người lao động theo thỏa thuận.",
        "- Điều hành, đánh giá kết quả thử việc và quyết định ký hợp đồng lao động chính thức khi đạt yêu cầu.",
        "",
        "Điều 5: Điều khoản thi hành",
        "- Thỏa thuận thử việc làm thành 02 bản có giá trị ngang nhau, mỗi bên giữ 01 bản và có hiệu lực từ ngày ký kết.",
      ].join("\n"),
      footer: "Thỏa thuận này làm tại {{ten_cong_ty}}, vào ngày {{ngay_ky}}",
      signer_title: "NGƯỜI SỬ DỤNG LAO ĐỘNG",
    };
  }
  if (key === "resignation") {
    return {
      label: "Quyết định thôi việc",
      title: "QUYẾT ĐỊNH/ DECISION",
      subtitle: "V/v: Nghỉ việc của nhân viên\n*Rev: Resignation of employees*",
      legal_basis: "- Căn cứ chức năng nhiệm vụ và quyền hạn của {{chuc_vu_dai_dien}} {{ten_cong_ty}};\n- Căn cứ quy trình nghỉ việc của công ty;\n- Căn cứ vào đơn xin nghỉ việc của nhân viên;",
      body: [
        "Điều 1: Nay quyết định cho Ông/Bà **{{ho_ten}}** (Ngày sinh: {{ngay_sinh}} — CCCD: {{cccd}}), Chức danh: **{{chuc_danh}}**, Bộ phận: **{{phong_ban}}** được nghỉ việc kể từ ngày **{{ngay_nghi}}**.",
        "- Lý do nghỉ việc: **{{ly_do}}**.",
        "",
        "Điều 2: Quyết định này có hiệu lực kể từ ngày ký. Ông/Bà **{{ho_ten}}** có trách nhiệm bàn giao đầy đủ công việc, hồ sơ, tài sản cho bộ phận liên quan trước khi nghỉ việc.",
        "",
        "Điều 3: Các Ông/Bà Phòng Hành chính Nhân sự, Phòng Tài chính Kế toán và Ông/Bà **{{ho_ten}}** căn cứ quyết định thi hành.",
      ].join("\n"),
      footer: "Nơi nhận:\n- Như Điều 3;\n- Lưu VT.",
      signer_title: "TỔNG GIÁM ĐỐC",
    };
  }
  if (key === "reward_discipline") {
    return {
      label: "QĐ Khen thưởng / Kỷ luật",
      title: "QUYẾT ĐỊNH",
      subtitle: "V/v: {{phan_loai}} — {{hinh_thuc}}",
      legal_basis: "- Căn cứ Nội quy lao động và Quy chế khen thưởng – kỷ luật của {{ten_cong_ty}};\n- Căn cứ đề xuất của Quản lý bộ phận và Phòng Hành chính Nhân sự;",
      body: [
        "Điều 1: Nay quyết định áp dụng hình thức **{{phan_loai}} ({{hinh_thuc}})** đối với Ông/Bà **{{ho_ten}}** (Mã NV: {{ma_nv}}), Chức danh: **{{chuc_danh}}**, Bộ phận: **{{phong_ban}}**.",
        "- Lý do: **{{ly_do}}**.",
        "- Mức tiền thưởng/phạt áp dụng vào kỳ lương **{{thang_luong}}**: **{{so_tien}} VNĐ**.",
        "",
        "Điều 2: Quyết định này có hiệu lực kể từ ngày ký.",
        "",
        "Điều 3: Phòng Hành chính Nhân sự, Phòng Kế toán và Ông/Bà **{{ho_ten}}** chịu trách nhiệm thi hành Quyết định này.",
      ].join("\n"),
      footer: "Nơi nhận:\n- Như Điều 3;\n- Lưu hồ sơ nhân sự.",
      signer_title: "BAN GIÁM ĐỐC",
    };
  }
  // Default: contract_hdld or any new custom contract template
  return {
    label: "Hợp đồng Lao động",
    title: "HỢP ĐỒNG LAO ĐỘNG",
    subtitle: "",
    legal_basis: "Căn cứ Bộ luật lao động năm 2019\nCăn cứ vào các văn bản hướng dẫn thi hành của Bộ luật lao động hiện hành;",
    body: [
      "Thỏa thuận ký kết Hợp đồng lao động và cam kết làm đúng những điều khoản sau đây:",
      "",
      "Điều 1: Thời hạn và công việc theo hợp đồng",
      "- Loại hợp đồng lao động: **{{loai_hd}}**",
      "- Từ ngày: **{{tu_ngay}}** {{den_ngay_text}}",
      "- Địa điểm làm việc: {{dia_chi_cong_ty}}",
      "- Chức danh công việc: **{{chuc_danh}}**",
      "- Công việc phải làm: theo sự phân công của Công ty.",
      "",
      "Điều 2: Chế độ làm việc",
      "- Thời giờ làm việc: 48 giờ/tuần (theo lịch điều động của Công ty).",
      "- Sáng làm việc từ: 08h00 đến 12h00; Chiều từ: 13h00 đến 17h00.",
      "- Chiều thứ 7 hàng tuần làm việc từ: 13h00 đến 16h00.",
      "- Điều kiện an toàn và vệ sinh lao động tại nơi làm việc theo quy định hiện hành của Nhà nước.",
      "",
      "Điều 3: Nghĩa vụ và quyền lợi của người lao động",
      "**1. Quyền lợi:**",
      "- Mức lương chính: **{{luong}} VNĐ/Tháng**",
      "- Hình thức trả lương: Trả lương qua tài khoản Ngân hàng hoặc tiền mặt vào ngày 10 hàng tháng.",
      "- Tiền thưởng, chế độ phúc lợi, nâng lương: Theo quy định của Công ty.",
      "- Chế độ nghỉ ngơi, nghỉ hàng tuần, phép năm, lễ, tết: Theo quy định pháp luật lao động và Công ty.",
      "- Bảo hiểm xã hội, bảo hiểm y tế, bảo hiểm thất nghiệp: Theo quy định của Nhà nước.",
      "**2. Nghĩa vụ:**",
      "- Hoàn thành công việc đã cam kết trong hợp đồng; chấp hành nội quy kỷ luật lao động, an toàn lao động.",
      "- Khi đơn phương chấm dứt HĐLĐ, người lao động phải tuân thủ thời hạn báo trước theo quy định của Bộ luật Lao động (30 ngày với HĐ XĐTH, 45 ngày với HĐ KTH).",
      "",
      "Điều 4: Nghĩa vụ và quyền hạn của người sử dụng lao động",
      "- Bảo đảm việc làm và thanh toán đầy đủ, đúng thời hạn các chế độ, quyền lợi cho người lao động.",
      "- Điều hành người lao động hoàn thành công việc; tạm hoãn, chấm dứt HĐLĐ, kỷ luật theo đúng quy định pháp luật và nội quy doanh nghiệp.",
      "",
      "Điều 5: Điều khoản thi hành",
      "- Hợp đồng lao động làm thành 02 bản có giá trị ngang nhau, mỗi bên giữ 01 bản và có hiệu lực từ ngày ký kết.",
      "- Mọi phụ lục hợp đồng ký kết kèm theo có giá trị như nội dung của bản hợp đồng này.",
    ].join("\n"),
    footer: "Hợp đồng này làm tại {{ten_cong_ty}}, vào ngày {{ngay_ky}}",
    signer_title: "NGƯỜI SỬ DỤNG LAO ĐỘNG",
  };
}

function getDocTemplate(key) {
  const base = getDefaultDocTemplate(key);
  const saved = (state.docTemplates && state.docTemplates[key]) || null;
  if (!saved) return { ...base, isCustomSaved: false };
  return {
    label: saved.label || base.label,
    title: saved.title || base.title,
    subtitle: saved.subtitle !== undefined ? saved.subtitle : base.subtitle,
    legal_basis: saved.legal_basis !== undefined ? saved.legal_basis : base.legal_basis,
    body: saved.body !== undefined ? saved.body : base.body,
    footer: saved.footer !== undefined ? saved.footer : base.footer,
    signer_title: saved.signer_title || base.signer_title,
    isCustomSaved: true,
  };
}

function getAllContractTemplateEntries() {
  const entries = [
    { key: "contract_hdld", label: getDocTemplate("contract_hdld").label || "Hợp đồng Lao động", builtin: true },
    { key: "contract_thu_viec", label: getDocTemplate("contract_thu_viec").label || "Thỏa thuận Thử việc", builtin: true },
    { key: "contract_dao_tao", label: getDocTemplate("contract_dao_tao").label || "Hợp đồng Đào tạo nghề", builtin: true },
  ];
  const savedAll = state.docTemplates || {};
  Object.keys(savedAll)
    .filter((k) => k.startsWith("contract_custom_"))
    .sort()
    .forEach((k) => {
      const item = savedAll[k] || {};
      entries.push({ key: k, label: item.label || item.title || "Loại hợp đồng tùy chỉnh", builtin: false });
    });
  return entries;
}

function getContractTypeSuggestions() {
  const set = new Set([
    "Đào tạo nghề",
    "Thử việc",
    "XĐTH 1 năm",
    "XĐTH 2 năm",
    "XĐTH 3 năm",
    "Không xác định thời hạn",
    "Hợp đồng cộng tác viên",
    "Hợp đồng thời vụ",
  ]);
  getAllContractTemplateEntries().forEach((e) => {
    if (!e.builtin && e.label) set.add(e.label);
  });
  Object.values(state.contractMap || {}).forEach((c) => {
    if (c && c.contract_type) set.add(c.contract_type);
  });
  return Array.from(set);
}

function resolveContractTemplateKey(rawType, forcedKind = null) {
  if (forcedKind) {
    if (forcedKind.startsWith("contract_")) return forcedKind;
    if (forcedKind === "dao_tao") return "contract_dao_tao";
    if (forcedKind === "thu_viec") return "contract_thu_viec";
    return "contract_hdld";
  }
  const low = String(rawType || "").trim().toLowerCase();
  const customMatch = getAllContractTemplateEntries().find(
    (e) => !e.builtin && e.label && low && e.label.toLowerCase() === low
  );
  if (customMatch) return customMatch.key;
  if (low.includes("đào tạo")) return "contract_dao_tao";
  if (low.includes("thử việc")) return "contract_thu_viec";
  return "contract_hdld";
}

function formatInlineDocMarkup(escapedText) {
  let out = escapedText.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  out = out.replace(/(^|[^*])\*([^*]+?)\*(?!\*)/g, "$1<em>$2</em>");
  return out;
}

function renderDocTemplateText(rawText, vars, opts = {}) {
  const substituted = String(rawText || "").replace(/\{\{\s*([a-zA-Z0-9_]+)\s*\}\}/g, (_, k) =>
    vars[k] !== undefined && vars[k] !== null ? String(vars[k]) : ""
  );
  const blocks = substituted.split(/\n{2,}/).map((b) => b.trim()).filter(Boolean);
  if (opts.inlineLines) {
    return substituted
      .split("\n")
      .map((line) => formatInlineDocMarkup(esc(line.trim())))
      .filter(Boolean)
      .join("<br/>");
  }
  return blocks
    .map((block) => {
      const lines = block.split("\n").map((ln) => {
        const trimmed = ln.trim();
        const safe = formatInlineDocMarkup(esc(trimmed));
        if (/^(Điều\s+\d+[:.]|Nơi nhận:)/i.test(trimmed) && !safe.startsWith("<strong>")) {
          return `<strong>${safe}</strong>`;
        }
        return safe;
      });
      return `<p>${lines.join("<br/>")}</p>`;
    })
    .join("");
}

async function ensureDocTemplatesLoaded() {
  try {
    const res = await api("/api/doc-templates", { noCache: true });
    if (res && res.templates) state.docTemplates = res.templates;
  } catch (_) {}
}

const DOC_TEMPLATE_VAR_META = {
  ho_ten:           { label: "Họ và tên",         group: "emp", sample: "Nguyễn Văn An" },
  ma_nv:            { label: "Mã nhân viên",      group: "emp", sample: "ADN-001" },
  ngay_sinh:        { label: "Ngày sinh",         group: "emp", sample: "15/08/1996" },
  cccd:             { label: "Số CCCD",           group: "emp", sample: "001096012345" },
  chuc_danh:        { label: "Chức danh",         group: "emp", sample: "Nhân viên Kinh doanh" },
  phong_ban:        { label: "Phòng ban / CN",    group: "emp", sample: "CN Mê Linh" },
  so_hd:            { label: "Số hợp đồng",       group: "doc", sample: "HĐLĐ-2026/001" },
  loai_hd:          { label: "Loại hợp đồng",     group: "doc", sample: "XĐTH 1 năm" },
  tu_ngay:          { label: "Từ ngày",           group: "doc", sample: "01/01/2026" },
  den_ngay:         { label: "Đến ngày",          group: "doc", sample: "31/12/2026" },
  den_ngay_text:    { label: "Thời hạn kết thúc", group: "doc", sample: "đến ngày 31/12/2026" },
  luong:            { label: "Mức lương",         group: "doc", sample: "10.000.000" },
  so_qd:            { label: "Số quyết định",     group: "doc", sample: "01/QĐ-2026" },
  ngay_nghi:        { label: "Ngày nghỉ việc",    group: "doc", sample: "31/12/2026" },
  ly_do:            { label: "Lý do",             group: "doc", sample: "Theo nguyện vọng cá nhân" },
  phan_loai:        { label: "Loại quyết định",   group: "doc", sample: "Khen thưởng" },
  hinh_thuc:        { label: "Hình thức",         group: "doc", sample: "Thưởng nóng doanh số" },
  so_tien:          { label: "Số tiền",           group: "doc", sample: "2.000.000" },
  thang_luong:      { label: "Kỳ lương",          group: "doc", sample: "Tháng 12/2026" },
  ngay_ky:          { label: "Ngày ký",           group: "doc", sample: "16/12/2026" },
  nguoi_duyet:      { label: "Người duyệt",       group: "doc", sample: "Giám đốc Kinh doanh" },
  ten_cong_ty:      { label: "Tên công ty",       group: "org", sample: "Công ty TNHH Auto Đông Nam" },
  dia_chi_cong_ty:  { label: "Địa chỉ công ty",   group: "org", sample: "Km 9 đường Võ Văn Kiệt, Mê Linh, Hà Nội" },
  dai_dien:         { label: "Người đại diện",    group: "org", sample: "Nguyễn Văn Minh" },
  chuc_vu_dai_dien: { label: "Chức vụ đại diện",  group: "org", sample: "Tổng Giám đốc" },
};

function buildDocTokenPillHtml(varKey) {
  const key = String(varKey || "").trim();
  const info = DOC_TEMPLATE_VAR_META[key] || { label: key, group: "emp" };
  return `<span class="doc-token-pill doc-token-pill--${info.group}" contenteditable="false" data-var="${esc(key)}" title="Tự động điền: ${esc(info.label)}"><span class="doc-token-dot"></span>${esc(info.label)}<button type="button" class="doc-token-x" tabindex="-1" aria-label="Xóa">×</button></span>`;
}

function templateMarkupToRichHtml(rawText) {
  const lines = String(rawText || "").replace(/\r\n/g, "\n").split("\n");
  return lines
    .map((line) => {
      let html = esc(line);
      html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
      html = html.replace(/(^|[^*])\*([^*]+?)\*(?!\*)/g, "$1<em>$2</em>");
      html = html.replace(/\{\{\s*([a-zA-Z0-9_]+)\s*\}\}/g, (_, k) => buildDocTokenPillHtml(k));
      return html;
    })
    .join("<br>");
}

function richHtmlToTemplateMarkup(rootEl) {
  if (!rootEl) return "";
  const BLOCK_TAGS = new Set(["DIV", "P", "LI", "H1", "H2", "H3", "H4", "H5", "H6"]);
  function walk(node) {
    if (!node) return "";
    if (node.nodeType === 3) {
      return (node.nodeValue || "").replace(/\u00a0/g, " ").replace(/\u200b/g, "");
    }
    if (node.nodeType !== 1) return "";
    if (node.dataset && node.dataset.var) {
      return `{{${node.dataset.var}}}`;
    }
    const tag = node.tagName;
    if (tag === "BR") return "\n";
    if (tag === "BUTTON") return "";
    let inner = "";
    const children = Array.from(node.childNodes);
    for (let i = 0; i < children.length; i++) {
      const ch = children[i];
      const part = walk(ch);
      if (ch.nodeType === 1 && BLOCK_TAGS.has(ch.tagName)) {
        if (inner.length > 0 && !inner.endsWith("\n")) inner += "\n";
        if (part === "\n") {
          inner += "\n";
        } else {
          inner += part;
          if (i < children.length - 1 && !inner.endsWith("\n")) inner += "\n";
        }
      } else {
        inner += part;
      }
    }
    if (tag === "STRONG" || tag === "B") {
      const trimmed = inner.trim();
      if (!trimmed) return inner;
      const lead = inner.match(/^\s*/)[0];
      const trail = inner.match(/\s*$/)[0];
      return `${lead}**${trimmed}**${trail}`;
    }
    if (tag === "EM" || tag === "I") {
      const trimmed = inner.trim();
      if (!trimmed) return inner;
      const lead = inner.match(/^\s*/)[0];
      const trail = inner.match(/\s*$/)[0];
      return `${lead}*${trimmed}*${trail}`;
    }
    return inner;
  }
  return walk(rootEl)
    .replace(/\r\n/g, "\n")
    .replace(/[ \t]+\n/g, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

async function openDocTemplatesManagerModal(initialKey = "contract_hdld", onAfterSave = null) {
  await ensureDocTemplatesLoaded();
  let activeKey = initialKey || "contract_hdld";
  if (activeKey === "hdld") activeKey = "contract_hdld";
  if (activeKey === "thu_viec") activeKey = "contract_thu_viec";
  if (activeKey === "dao_tao") activeKey = "contract_dao_tao";

  const varKeysFor = (key) => {
    if (key === "resignation") {
      return ["ho_ten", "ngay_sinh", "cccd", "chuc_danh", "phong_ban", "so_qd", "ngay_nghi", "ly_do", "ngay_ky", "ten_cong_ty", "dai_dien", "chuc_vu_dai_dien"];
    }
    if (key === "reward_discipline") {
      return ["ho_ten", "ma_nv", "chuc_danh", "phong_ban", "so_qd", "phan_loai", "hinh_thuc", "so_tien", "thang_luong", "ly_do", "ngay_ky", "ten_cong_ty", "nguoi_duyet"];
    }
    return ["ho_ten", "ma_nv", "chuc_danh", "phong_ban", "so_hd", "loai_hd", "tu_ngay", "den_ngay", "den_ngay_text", "luong", "ngay_ky", "ten_cong_ty", "dia_chi_cong_ty", "dai_dien", "chuc_vu_dai_dien"];
  };

  function renderManagerBody() {
    const meta = getDocMeta();
    const tpl = getDocTemplate(activeKey);
    const isCustomContract = activeKey.startsWith("contract_custom_");
    const contractEntries = getAllContractTemplateEntries();
    const tabs = [
      ...contractEntries.map((e) => ({ key: e.key, label: e.label })),
      { key: "resignation", label: getDocTemplate("resignation").label || "QĐ Thôi việc" },
      { key: "reward_discipline", label: getDocTemplate("reward_discipline").label || "QĐ Khen thưởng / Kỷ luật" },
    ];
    const chipKeys = varKeysFor(activeKey);

    document.getElementById("modal-body").innerHTML = `
      <div class="tpl-tabs-bar">
        ${tabs
          .map(
            (t) => `<button type="button" class="tpl-tab-pill ${t.key === activeKey ? "active" : ""}" data-tpl-tab="${esc(t.key)}">${esc(t.label)}</button>`
          )
          .join("")}
        <button type="button" class="tpl-tab-pill tpl-tab-pill--add" id="btn-add-custom-contract-tpl">+ Thêm loại HĐ mới</button>
      </div>

      <form id="doc-tpl-form" style="display:flex;flex-direction:column;gap:12px;">
        <div style="padding:12px;background:#f8fafc;border:1px solid var(--border);border-radius:10px;">
          <div style="font-size:12px;font-weight:700;color:#334155;margin-bottom:8px;">Thông tin Công ty / Người ký mặc định trên tất cả văn bản</div>
          <div class="form-grid">
            <div class="form-field"><label>Tên công ty trên văn bản</label><input class="text-input" id="tpl-meta-cname" value="${esc(meta.company_name)}"/></div>
            <div class="form-field"><label>Địa chỉ trụ sở</label><input class="text-input" id="tpl-meta-caddr" value="${esc(meta.company_address)}" placeholder="VD: Số 10, đường..., quận..., TP..."/></div>
            <div class="form-field"><label>Người đại diện / Người ký</label><input class="text-input" id="tpl-meta-director" value="${esc(meta.director_name)}" placeholder="Họ tên Giám đốc / Người ký"/></div>
            <div class="form-field"><label>Chức vụ người đại diện</label><input class="text-input" id="tpl-meta-dtitle" value="${esc(meta.director_title)}" placeholder="VD: Giám đốc / Tổng Giám đốc"/></div>
          </div>
        </div>

        <div class="form-grid">
          <div class="form-field">
            <label>Tên loại mẫu hiển thị *</label>
            <input class="text-input" id="tpl-label" required value="${esc(tpl.label)}" placeholder="VD: Hợp đồng Cộng tác viên"/>
          </div>
          <div class="form-field">
            <label>Tiêu đề in lớn trên văn bản *</label>
            <input class="text-input" id="tpl-title" required value="${esc(tpl.title)}" placeholder="VD: HỢP ĐỒNG LAO ĐỘNG"/>
          </div>
          <div class="form-field">
            <label>Dòng phụ / Trích yếu (tùy chọn)</label>
            <div class="doc-rich-wrap">
              <div class="doc-rich-editor doc-rich-editor--sm" id="tpl-subtitle" contenteditable="true" data-rich-tpl="1" data-placeholder="VD: V/v: Nghỉ việc của nhân viên">${templateMarkupToRichHtml(tpl.subtitle || "")}</div>
            </div>
          </div>
          <div class="form-field">
            <label>Chức danh chỗ ký (bên phải)</label>
            <input class="text-input" id="tpl-signer-title" value="${esc(tpl.signer_title || "")}" placeholder="VD: NGƯỜI SỬ DỤNG LAO ĐỘNG / TỔNG GIÁM ĐỐC"/>
          </div>
          <div class="form-field full">
            <label>Căn cứ pháp lý</label>
            <div class="doc-rich-wrap">
              <div class="doc-rich-editor doc-rich-editor--sm" id="tpl-legal" contenteditable="true" data-rich-tpl="1" data-placeholder="Nhập các căn cứ pháp lý...">${templateMarkupToRichHtml(tpl.legal_basis || "")}</div>
            </div>
          </div>
          <div class="form-field full">
            <label>Nội dung điều khoản</label>
            <div class="doc-rich-wrap">
              <div class="doc-rich-toolbar">
                <div class="doc-rich-fmt">
                  <button type="button" class="doc-fmt-btn" id="btn-doc-bold" title="In đậm (Ctrl/Cmd+B)"><strong>B</strong></button>
                  <button type="button" class="doc-fmt-btn" id="btn-doc-italic" title="In nghiêng (Ctrl/Cmd+I)"><em>I</em></button>
                  <span style="width:1px;height:16px;background:var(--border);margin:0 4px;"></span>
                  <span style="font-size:11.5px;color:var(--text-muted);font-weight:500;">Chèn trường tự động điền bên dưới</span>
                </div>
                <div class="segmented">
                  <button type="button" class="seg-btn active" id="btn-doc-mode-edit">Soạn thảo</button>
                  <button type="button" class="seg-btn" id="btn-doc-mode-preview">Xem thử</button>
                </div>
              </div>
              <div class="doc-rich-chips-bar" id="doc-chips-bar">
                <div class="tpl-var-chips">
                  ${chipKeys
                    .map((k) => {
                      const info = DOC_TEMPLATE_VAR_META[k] || { label: k, group: "emp" };
                      return `<button type="button" class="tpl-var-chip tpl-var-chip--${info.group}" data-insert-var="${esc(k)}"><span class="tpl-chip-dot"></span>+ ${esc(info.label)}</button>`;
                    })
                    .join("")}
                </div>
              </div>
              <div class="doc-rich-editor" id="tpl-body" contenteditable="true" data-rich-tpl="1" data-placeholder="Nhập nội dung điều khoản...">${templateMarkupToRichHtml(tpl.body || "")}</div>
              <div class="doc-rich-preview hidden" id="tpl-body-preview"></div>
            </div>
          </div>
          <div class="form-field full">
            <label>Dòng kết / Nơi nhận</label>
            <div class="doc-rich-wrap">
              <div class="doc-rich-editor doc-rich-editor--sm" id="tpl-footer" contenteditable="true" data-rich-tpl="1" data-placeholder="VD: Nơi nhận / địa điểm ký...">${templateMarkupToRichHtml(tpl.footer || "")}</div>
            </div>
          </div>
        </div>

        <div class="form-actions" style="justify-content:space-between;">
          <button type="button" class="btn btn-danger btn-sm" id="btn-reset-or-del-tpl">
            ${isCustomContract ? "Xóa loại hợp đồng này" : "Khôi phục mẫu gốc"}
          </button>
          <div style="display:flex;gap:8px;">
            <button type="button" class="btn" onclick="closeModal()">Đóng</button>
            <button type="submit" class="btn btn-primary" id="btn-save-doc-tpl">Lưu mẫu mặc định</button>
          </div>
        </div>
      </form>
    `;

    document.querySelectorAll("[data-tpl-tab]").forEach((btn) => {
      btn.onclick = () => {
        activeKey = btn.dataset.tplTab;
        renderManagerBody();
      };
    });

    document.getElementById("btn-add-custom-contract-tpl").onclick = async () => {
      const name = window.prompt("Nhập tên loại hợp đồng mới (VD: Hợp đồng Cộng tác viên, Hợp đồng Thời vụ):");
      const cleanName = String(name || "").trim();
      if (!cleanName) return;
      const newKey = `contract_custom_${Date.now().toString(36)}`;
      const base = getDefaultDocTemplate("contract_hdld");
      const newTpl = {
        ...base,
        label: cleanName,
        title: cleanName.toUpperCase(),
      };
      try {
        const res = await api(`/api/doc-templates/${encodeURIComponent(newKey)}`, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(newTpl),
        });
        if (res && res.templates) state.docTemplates = res.templates;
        activeKey = newKey;
        toast(`Đã thêm loại hợp đồng "${cleanName}"`, "success");
        renderManagerBody();
      } catch (err) {
        toast(err.message || "Không thêm được loại hợp đồng mới", "error");
      }
    };

    const bodyEd = document.getElementById("tpl-body");
    const bodyPreview = document.getElementById("tpl-body-preview");
    const chipsBar = document.getElementById("doc-chips-bar");
    const richEditors = Array.from(document.querySelectorAll("[data-rich-tpl='1']"));
    let activeEditor = bodyEd;
    let savedRange = null;

    const saveSelectionFor = (ed) => {
      const sel = window.getSelection();
      if (sel && sel.rangeCount > 0 && ed.contains(sel.anchorNode)) {
        activeEditor = ed;
        savedRange = sel.getRangeAt(0).cloneRange();
      }
    };

    richEditors.forEach((ed) => {
      ed.addEventListener("focus", () => { activeEditor = ed; });
      ed.addEventListener("keyup", () => saveSelectionFor(ed));
      ed.addEventListener("mouseup", () => saveSelectionFor(ed));
      ed.addEventListener("click", (ev) => {
        const xBtn = ev.target.closest(".doc-token-x");
        if (xBtn) {
          ev.preventDefault();
          const pill = xBtn.closest(".doc-token-pill");
          if (pill) pill.remove();
          ed.focus();
        }
      });
      ed.addEventListener("paste", (ev) => {
        ev.preventDefault();
        const plain = (ev.clipboardData || window.clipboardData).getData("text/plain");
        document.execCommand("insertText", false, plain);
      });
    });

    const insertPillIntoEditor = (varKey) => {
      const targetEd = activeEditor && document.body.contains(activeEditor) ? activeEditor : bodyEd;
      if (targetEd === bodyEd && bodyEd.classList.contains("hidden")) {
        document.getElementById("btn-doc-mode-edit").click();
      }
      targetEd.focus();
      const sel = window.getSelection();
      let range = null;
      if (savedRange && targetEd.contains(savedRange.commonAncestorContainer)) {
        range = savedRange.cloneRange();
      } else if (sel && sel.rangeCount > 0 && targetEd.contains(sel.anchorNode)) {
        range = sel.getRangeAt(0).cloneRange();
      } else {
        range = document.createRange();
        range.selectNodeContents(targetEd);
        range.collapse(false);
      }
      range.deleteContents();
      const tmp = document.createElement("span");
      tmp.innerHTML = buildDocTokenPillHtml(varKey);
      const pillNode = tmp.firstElementChild;
      const spacer = document.createTextNode("\u00a0");
      range.insertNode(spacer);
      range.insertNode(pillNode);
      range.setStartAfter(spacer);
      range.collapse(true);
      sel.removeAllRanges();
      sel.addRange(range);
      savedRange = range.cloneRange();
    };

    document.querySelectorAll("[data-insert-var]").forEach((chip) => {
      chip.onmousedown = (ev) => ev.preventDefault();
      chip.onclick = () => insertPillIntoEditor(chip.dataset.insertVar);
    });

    const btnBold = document.getElementById("btn-doc-bold");
    const btnItalic = document.getElementById("btn-doc-italic");
    btnBold.onmousedown = (ev) => ev.preventDefault();
    btnItalic.onmousedown = (ev) => ev.preventDefault();
    btnBold.onclick = () => { (activeEditor || bodyEd).focus(); document.execCommand("bold"); };
    btnItalic.onclick = () => { (activeEditor || bodyEd).focus(); document.execCommand("italic"); };

    const btnEditMode = document.getElementById("btn-doc-mode-edit");
    const btnPreviewMode = document.getElementById("btn-doc-mode-preview");
    btnEditMode.onclick = () => {
      btnEditMode.classList.add("active");
      btnPreviewMode.classList.remove("active");
      bodyEd.classList.remove("hidden");
      bodyPreview.classList.add("hidden");
      chipsBar.classList.remove("hidden");
    };
    btnPreviewMode.onclick = () => {
      btnPreviewMode.classList.add("active");
      btnEditMode.classList.remove("active");
      const sampleVars = {};
      Object.entries(DOC_TEMPLATE_VAR_META).forEach(([k, v]) => { sampleVars[k] = v.sample; });
      const liveCName = document.getElementById("tpl-meta-cname").value.trim();
      const liveCAddr = document.getElementById("tpl-meta-caddr").value.trim();
      const liveDir = document.getElementById("tpl-meta-director").value.trim();
      const liveDTitle = document.getElementById("tpl-meta-dtitle").value.trim();
      if (liveCName) sampleVars.ten_cong_ty = liveCName;
      if (liveCAddr) sampleVars.dia_chi_cong_ty = liveCAddr;
      if (liveDir) sampleVars.dai_dien = liveDir;
      if (liveDTitle) sampleVars.chuc_vu_dai_dien = liveDTitle;
      const rawMarkup = richHtmlToTemplateMarkup(bodyEd);
      bodyPreview.innerHTML = renderDocTemplateText(rawMarkup, sampleVars) || `<span style="color:var(--text-muted)">Chưa có nội dung</span>`;
      bodyEd.classList.add("hidden");
      bodyPreview.classList.remove("hidden");
      chipsBar.classList.add("hidden");
    };

    document.getElementById("btn-reset-or-del-tpl").onclick = async () => {
      const msg = isCustomContract
        ? `Xóa vĩnh viễn loại hợp đồng "${tpl.label}"?`
        : `Khôi phục "${tpl.label}" về mẫu chuẩn ban đầu?`;
      if (!window.confirm(msg)) return;
      try {
        const res = await api(`/api/doc-templates/${encodeURIComponent(activeKey)}`, { method: "DELETE" });
        if (res && res.templates) state.docTemplates = res.templates;
        if (isCustomContract) activeKey = "contract_hdld";
        toast(isCustomContract ? "Đã xóa loại hợp đồng" : "Đã khôi phục mẫu gốc", "info");
        renderManagerBody();
      } catch (err) {
        toast(err.message || "Không thao tác được", "error");
      }
    };

    document.getElementById("doc-tpl-form").onsubmit = async (ev) => {
      ev.preventDefault();
      const btn = document.getElementById("btn-save-doc-tpl");
      if (btn) { btn.disabled = true; btn.textContent = "Đang lưu..."; }
      try {
        const metaPayload = {
          company_name: document.getElementById("tpl-meta-cname").value.trim(),
          company_address: document.getElementById("tpl-meta-caddr").value.trim(),
          director_name: document.getElementById("tpl-meta-director").value.trim(),
          director_title: document.getElementById("tpl-meta-dtitle").value.trim(),
        };
        const tplPayload = {
          label: document.getElementById("tpl-label").value.trim() || tpl.label,
          title: document.getElementById("tpl-title").value.trim() || tpl.title,
          subtitle: richHtmlToTemplateMarkup(document.getElementById("tpl-subtitle")),
          legal_basis: richHtmlToTemplateMarkup(document.getElementById("tpl-legal")),
          body: richHtmlToTemplateMarkup(document.getElementById("tpl-body")),
          footer: richHtmlToTemplateMarkup(document.getElementById("tpl-footer")),
          signer_title: document.getElementById("tpl-signer-title").value.trim(),
        };
        await api("/api/doc-templates/doc_meta", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(metaPayload),
        });
        const res = await api(`/api/doc-templates/${encodeURIComponent(activeKey)}`, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(tplPayload),
        });
        if (res && res.templates) state.docTemplates = res.templates;
        toast(`Đã lưu mẫu "${tplPayload.label}" thành công`, "success");
        if (typeof onAfterSave === "function") {
          await onAfterSave(activeKey);
        } else {
          renderManagerBody();
        }
      } catch (err) {
        toast(err.message || "Không lưu được mẫu văn bản", "error");
      } finally {
        if (btn) { btn.disabled = false; btn.textContent = "Lưu mẫu mặc định"; }
      }
    };
  }

  openModal("Tùy chỉnh Mẫu Hợp đồng & Quyết định", `<div style="padding:20px;text-align:center;color:var(--text-muted)">Đang tải...</div>`, 920);
  renderManagerBody();
}

async function renderContracts() {
  const rows = await api(`/api/contracts?status=${encodeURIComponent(state.contractStatusFilter)}`);
  state.contractMap = {};
  rows.forEach((c) => { state.contractMap[c.id] = c; });
  const warnRows = rows.filter((c) => c.status === "Sắp hết hạn" || c.status === "Đã hết hạn");
  document.getElementById("content-area").innerHTML = `
    ${
      warnRows.length > 0
        ? `<div class="banner-warn">
            <div><strong>Cảnh báo:</strong> Có <strong>${warnRows.length}</strong> hợp đồng sắp hết hạn hoặc đã quá hạn (${warnRows.map((w) => esc(w.full_name)).join(", ")}).</div>
          </div>`
        : ""
    }
    <div class="card">
      <div class="card-header">
        <div class="toolbar-group">
          <h3 class="card-title">Hợp đồng lao động</h3>
          <select class="select-input" id="contract-status-filter">
            <option value="">Tất cả trạng thái</option>
            ${["Đang hiệu lực", "Sắp hết hạn", "Đã hết hạn", "Đã thanh lý"].map((s) => `<option ${state.contractStatusFilter === s ? "selected" : ""}>${s}</option>`).join("")}
          </select>
        </div>
        <div class="toolbar-group">
          <button class="btn btn-sm" onclick="openDocTemplatesManagerModal('contract_hdld')">
            <span class="btn-icon">${icon("book")}</span>
            <span>Sửa mẫu HĐ &amp; QĐ</span>
          </button>
          <button class="btn btn-primary" onclick="openContractForm()">
            <span class="btn-icon">${icon("plus")}</span>
            <span>Ký hợp đồng mới</span>
          </button>
        </div>
      </div>
      ${
        rows.length === 0
          ? renderEmptyState("fileText", "Chưa có hợp đồng lao động", "", `<button class="btn" onclick="openDocTemplatesManagerModal('contract_hdld')">Tùy chỉnh mẫu HĐ &amp; QĐ</button><button class="btn btn-primary" onclick="openContractForm()">Ký hợp đồng mới</button>`)
          : `<div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th class="col-stt">STT</th><th class="col-code">Số HĐ</th><th class="col-name">Nhân viên</th><th class="col-dept">Loại hợp đồng</th>
                    <th class="col-code">Hiệu lực</th><th class="col-code">Ngày hết hạn</th><th class="col-num">Lương HĐ</th>
                    <th class="col-status">Trạng thái</th><th class="col-actions">Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  ${rows
                    .map(
                      (c, idx) => `
                    <tr>
                      <td class="col-stt">${idx + 1}</td>
                      <td class="col-code"><strong>${esc(c.contract_no)}</strong></td>
                      <td class="col-name"><a href="#" onclick="openEmployeeProfile(${c.employee_id});return false;" class="link-btn"><strong>${esc(c.full_name)}</strong></a><div style="font-size:12px;color:var(--text-muted)">${esc(c.department)}</div></td>
                      <td class="col-dept">${esc(c.contract_type)}</td>
                      <td class="col-code">${esc(c.start_date)}</td>
                      <td class="col-code">${c.end_date ? `${esc(c.end_date)} ${c.days_left !== null && c.status !== "Đã thanh lý" ? `<span style="font-size:11.5px;color:${c.days_left <= 30 ? "var(--danger)" : "var(--text-muted)"}">(${c.days_left >= 0 ? `còn ${c.days_left} ngày` : `quá ${Math.abs(c.days_left)} ngày`})</span>` : ""}` : "Không thời hạn"}</td>
                      <td class="col-num">${fmtMoney(c.salary)}</td>
                      <td class="col-status">${statusBadge(c.status)}</td>
                      <td class="center" style="white-space:nowrap">
                        <button class="btn btn-xs" onclick="openPrintContractById(${c.id})">In HĐ</button>
                        <button class="btn btn-xs" onclick="openEditContractById(${c.id})">Sửa</button>
                        ${c.status === "Sắp hết hạn" || c.status === "Đã hết hạn" ? `<button class="btn btn-xs btn-primary" onclick="openRenewContractModal(${c.id}, '${esc(c.full_name)}', ${c.salary})">Gia hạn</button>` : ""}
                        <button class="btn btn-xs btn-danger" onclick="deleteContract(${c.id})">Xóa</button>
                      </td>
                    </tr>
                  `
                    )
                    .join("")}
                </tbody>
              </table>
            </div>`
      }
    </div>
  `;
  document.getElementById("contract-status-filter").onchange = (ev) => {
    state.contractStatusFilter = ev.target.value;
    renderContracts();
  };
}

async function deleteContract(id) {
  if (!confirm("Xóa hợp đồng lao động này?")) return;
  await api(`/api/contracts/${id}`, { method: "DELETE" });
  toast("Đã xóa hợp đồng", "info");
  await refreshGlobalState();
  renderContracts();
}

function openEditContractById(contractId, onSaved = null) {
  const c = (state.contractMap || {})[contractId];
  if (!c) {
    toast("Không tìm thấy hợp đồng", "error");
    return;
  }
  openContractForm(c.employee_id, onSaved, c);
}

function openContractForm(defaultEmpId = null, onSaved = null, existing = null) {
  if (!requireEmployeeOrNotify()) return;
  const isEdit = Boolean(existing && existing.id);
  const empIdVal = isEdit ? Number(existing.employee_id) : Number(defaultEmpId || 0);
  const selEmp = state.employees.find((e) => e.id === empIdVal);
  const today = new Date().toISOString().slice(0, 10);
  const typeList = getContractTypeSuggestions();

  openModal(isEdit ? `Chỉnh sửa Hợp đồng — ${existing.contract_no}` : "Ký Hợp đồng lao động mới", `
    <form id="contract-form">
      <div class="form-grid">
        <div class="form-field"><label>Nhân viên *</label>
          <select class="select-input" name="employee_id">${state.employees.map((e) => `<option value="${e.id}" ${empIdVal === e.id ? "selected" : ""}>${esc(e.full_name)} (${esc(e.department)})</option>`).join("")}</select>
        </div>
        <div class="form-field">
          <label>Số hợp đồng ${isEdit ? "*" : "(bỏ trống để tự sinh)"}</label>
          <input class="text-input" name="contract_no" value="${esc(isEdit ? existing.contract_no : "")}" ${isEdit ? "required" : ""} placeholder="VD: HĐLĐ-2026/001"/>
        </div>
        <div class="form-field">
          <label>Loại hợp đồng * (chọn hoặc tự gõ loại mới)</label>
          <input class="text-input" name="contract_type" list="contract-type-suggestions" required value="${esc(isEdit ? existing.contract_type : "XĐTH 1 năm")}" placeholder="Chọn hoặc nhập tên loại hợp đồng..."/>
          <datalist id="contract-type-suggestions">
            ${typeList.map((t) => `<option value="${esc(t)}"></option>`).join("")}
          </datalist>
        </div>
        <div class="form-field"><label>Mức lương hợp đồng (VNĐ)</label><input type="number" class="text-input" name="salary" value="${isEdit ? Number(existing.salary || 0) : (selEmp ? Number(selEmp.base_salary || 9000000) : 9000000)}"/></div>
        <div class="form-field"><label>Ngày ký</label><input type="date" class="text-input" name="signed_date" value="${esc(isEdit ? existing.signed_date : today)}"/></div>
        <div class="form-field"><label>Ngày hiệu lực</label><input type="date" class="text-input" name="start_date" value="${esc(isEdit ? existing.start_date : today)}"/></div>
        <div class="form-field"><label>Ngày hết hạn (bỏ trống nếu KTH)</label><input type="date" class="text-input" name="end_date" value="${esc(isEdit ? (existing.end_date || "") : "")}"/></div>
        ${isEdit ? `
          <div class="form-field"><label>Trạng thái</label>
            <select class="select-input" name="status">
              ${["Đang hiệu lực", "Sắp hết hạn", "Đã hết hạn", "Đã thanh lý"].map((st) => `<option ${existing.status === st ? "selected" : ""}>${st}</option>`).join("")}
            </select>
          </div>
        ` : ""}
        <div class="form-field full"><label>Ghi chú</label><input class="text-input" name="notes" value="${esc(isEdit ? (existing.notes || "") : "")}"/></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="submit" class="btn btn-primary">${isEdit ? "Lưu thay đổi" : "Lưu hợp đồng"}</button>
      </div>
    </form>
  `);
  document.getElementById("contract-form").onsubmit = async (ev) => {
    ev.preventDefault();
    const body = Object.fromEntries(new FormData(ev.target).entries());
    body.employee_id = Number(body.employee_id);
    body.salary = Number(body.salary || 0);
    if (!body.contract_no) delete body.contract_no;
    try {
      if (isEdit) {
        await api(`/api/contracts/${existing.id}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
        toast("Đã cập nhật hợp đồng", "success");
      } else {
        await api("/api/contracts", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
        toast("Đã ký hợp đồng mới", "success");
      }
      closeModal();
      await refreshGlobalState();
      if (typeof onSaved === "function") {
        await onSaved();
      } else if (state.tab === "contracts") {
        renderContracts();
      }
    } catch (err) {
      toast(err.message || "Không lưu được hợp đồng", "error");
    }
  };
}

function openRenewContractModal(id, name, salary, onSaved = null) {
  const start = new Date().toISOString().slice(0, 10);
  const nextYear = new Date(Date.now() + 365 * 86400000).toISOString().slice(0, 10);
  const typeList = getContractTypeSuggestions();
  openModal(`Gia hạn hợp đồng — ${name}`, `
    <form id="renew-form">
      <div class="form-grid">
        <div class="form-field"><label>Loại hợp đồng mới (chọn hoặc tự gõ)</label>
          <input class="text-input" name="contract_type" list="renew-contract-type-list" value="XĐTH 1 năm" required/>
          <datalist id="renew-contract-type-list">
            ${typeList.map((t) => `<option value="${esc(t)}"></option>`).join("")}
          </datalist>
        </div>
        <div class="form-field"><label>Mức lương mới (VNĐ)</label><input type="number" class="text-input" name="salary" value="${salary}"/></div>
        <div class="form-field"><label>Ngày bắt đầu</label><input type="date" class="text-input" name="start_date" value="${start}"/></div>
        <div class="form-field"><label>Ngày hết hạn mới</label><input type="date" class="text-input" name="end_date" value="${nextYear}"/></div>
        <div class="form-field full"><label>Ghi chú</label><input class="text-input" name="notes" value="Gia hạn hợp đồng theo định kỳ"/></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="submit" class="btn btn-primary">Xác nhận gia hạn</button>
      </div>
    </form>
  `);
  document.getElementById("renew-form").onsubmit = async (ev) => {
    ev.preventDefault();
    const body = Object.fromEntries(new FormData(ev.target).entries());
    body.salary = Number(body.salary);
    await api(`/api/contracts/${id}/renew`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    toast("Đã gia hạn hợp đồng thành công", "success");
    closeModal();
    await refreshGlobalState();
    if (typeof onSaved === "function") {
      await onSaved();
    } else if (state.tab === "contracts") {
      renderContracts();
    }
  };
}

function fmtDocDateVn(iso) {
  const s = String(iso || "").trim();
  const m = s.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (m) return `${m[3]}/${m[2]}/${m[1]}`;
  return s || "...../...../........";
}

function openPrintContractById(contractId) {
  const c = (state.contractMap || {})[contractId];
  if (c) openPrintContractModal(c);
}

async function openPrintContractForEmployee(empId, forcedKind = "hdld") {
  let det = null;
  try {
    det = await api(`/api/employees/${empId}`);
  } catch (err) {
    toast(err.message || "Không tải được thông tin nhân viên", "error");
    return;
  }
  const e = det.employee;
  const contracts = det.contracts || [];
  const matchByKind = (c) => {
    const low = String(c.contract_type || "").toLowerCase();
    if (forcedKind === "dao_tao" || forcedKind === "contract_dao_tao") return low.includes("đào tạo");
    if (forcedKind === "thu_viec" || forcedKind === "contract_thu_viec") return low.includes("thử việc");
    return !low.includes("đào tạo") && !low.includes("thử việc");
  };
  const found = contracts.find(matchByKind) || contracts[0];
  const todayIso = new Date().toISOString().slice(0, 10);
  const startIso = (found && found.start_date) || e.join_date || todayIso;
  let defaultEnd = (found && found.end_date) || "";
  if (!defaultEnd && startIso && forcedKind !== "dao_tao" && forcedKind !== "contract_dao_tao") {
    const d = new Date(startIso);
    if (!Number.isNaN(d.getTime())) {
      if (forcedKind === "thu_viec" || forcedKind === "contract_thu_viec") d.setMonth(d.getMonth() + 2);
      else d.setFullYear(d.getFullYear() + 1);
      d.setDate(d.getDate() - 1);
      defaultEnd = d.toISOString().slice(0, 10);
    }
  }
  const cObj = found
    ? { ...found }
    : {
        contract_no: e.code || "",
        contract_type: (forcedKind === "dao_tao" || forcedKind === "contract_dao_tao") ? "Đào tạo nghề" : ((forcedKind === "thu_viec" || forcedKind === "contract_thu_viec") ? "Thử việc" : "01 năm"),
        signed_date: startIso,
        start_date: startIso,
        end_date: defaultEnd,
        salary: e.base_salary || 4730000,
        full_name: e.full_name || "",
        emp_code: e.code || "",
        department: e.department || "",
        position: e.position || "Nhân viên kinh doanh",
        dob: e.dob || "",
        address: e.address || "",
        cccd: e.cccd || "",
        cccd_date: e.cccd_date || "",
        cccd_place: e.cccd_place || "",
        gender: e.gender || "",
      };
  openPrintContractModal(cObj, forcedKind);
}

function fmtContractTermLabel(rawType) {
  const s = String(rawType || "").trim();
  const low = s.toLowerCase();
  if (!s) return "01 năm";
  if (low === "xđth 1 năm" || low === "1 năm") return "01 năm";
  if (low === "xđth 2 năm" || low === "2 năm") return "02 năm";
  if (low === "xđth 3 năm" || low === "3 năm") return "03 năm";
  return s;
}

async function openPrintContractModal(c, forcedKind = null) {
  await ensureDocTemplatesLoaded();
  const meta = getDocMeta();
  const defaultTplKey = resolveContractTemplateKey(c.contract_type, forcedKind);
  const allContractTpls = getAllContractTemplateEntries();
  const initNo = c.contract_no || c.emp_code || "";
  const initTerm = fmtContractTermLabel(c.contract_type || (defaultTplKey === "contract_thu_viec" ? "Thử việc" : "01 năm"));
  const initPos = c.position || "Nhân viên";
  const initSal = Number(c.salary || 0);
  const initStart = c.start_date || "";
  const initEnd = c.end_date || "";
  const initSign = c.signed_date || c.start_date || new Date().toISOString().slice(0, 10);

  function buildContractHtml(opts) {
    const { tplKey, docNo, termLabel, startIso, endIso, signIso, salaryNum, posName, companyName, companyAddr, directorName, directorTitle } = opts;
    const tpl = getDocTemplate(tplKey);
    const numStr = fmtMoney(salaryNum || 0).replace(" ₫", "");
    const isDaoTao = tplKey === "contract_dao_tao";
    const vars = {
      ho_ten: c.full_name || "",
      ma_nv: c.emp_code || docNo || "",
      ngay_sinh: fmtDocDateVn(c.dob),
      cccd: c.cccd || "......................",
      noi_cap_cccd: c.cccd_place || "....................",
      ngay_cap_cccd: fmtDocDateVn(c.cccd_date),
      dia_chi_nv: c.address || "...........................................................................",
      chuc_danh: posName || "Nhân viên",
      phong_ban: c.department || "",
      so_hd: docNo || "............",
      loai_hd: termLabel || tpl.label,
      tu_ngay: fmtDocDateVn(startIso),
      den_ngay: endIso ? fmtDocDateVn(endIso) : "Không xác định thời hạn",
      den_ngay_text: endIso ? `đến ngày ${fmtDocDateVn(endIso)}` : "(Không xác định thời hạn)",
      luong: numStr,
      ngay_ky: fmtDocDateVn(signIso),
      ten_cong_ty: companyName || meta.company_name,
      dia_chi_cong_ty: companyAddr || "...........................................................................",
      dai_dien: directorName || meta.director_name,
      chuc_vu_dai_dien: directorTitle || meta.director_title,
    };

    const legalHtml = renderDocTemplateText(tpl.legal_basis || "", vars, { inlineLines: true });
    const subtitleHtml = tpl.subtitle ? `<div style="font-size:13px;margin-top:2px">${renderDocTemplateText(tpl.subtitle, vars, { inlineLines: true })}</div>` : "";
    const bodyClauses = renderDocTemplateText(tpl.body || "", vars);
    const footerHtml = renderDocTemplateText(tpl.footer || "", vars, { inlineLines: true });

    return `
      <div class="doc-print-sheet" id="print-area" contenteditable="true" spellcheck="false">
        <div style="text-align:center;margin-bottom:6px">
          <div style="font-weight:700;font-size:14px">CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM</div>
          <div style="font-weight:700;text-decoration:underline;font-size:13.5px">Độc lập – Tự do – Hạnh phúc</div>
          <h2 style="margin:12px 0 4px;font-size:17px;font-weight:700">${esc(tpl.title)}</h2>
          ${subtitleHtml}
          ${legalHtml ? `<div style="font-size:13px;font-style:italic">${legalHtml}</div>` : ""}
          <div style="text-align:right;margin-top:4px;font-size:13.5px">Số: &nbsp;<strong>${esc(vars.so_hd)}</strong></div>
        </div>

        <table class="doc-kv-table">
          <tr>
            <td style="width:130px"><strong>BÊN A</strong></td>
            <td style="width:14px">:</td>
            <td colspan="3"><strong>${esc(vars.ten_cong_ty.toUpperCase())}</strong></td>
          </tr>
          <tr>
            <td>Địa chỉ</td>
            <td>:</td>
            <td colspan="3">${esc(vars.dia_chi_cong_ty)}</td>
          </tr>
          <tr>
            <td>Đại diện</td>
            <td>:</td>
            <td colspan="3"><strong>${esc(vars.dai_dien.toUpperCase())}</strong></td>
          </tr>
          <tr>
            <td>Chức vụ</td>
            <td>:</td>
            <td colspan="3">${esc(vars.chuc_vu_dai_dien)}</td>
          </tr>
          <tr>
            <td><strong>BÊN B</strong></td>
            <td>:</td>
            <td colspan="3">${isDaoTao ? "<strong>NGƯỜI ĐƯỢC ĐÀO TẠO</strong>" : ""}</td>
          </tr>
          <tr>
            <td>Họ và Tên</td>
            <td>:</td>
            <td style="width:45%">ÔNG/BÀ : <strong>${esc(vars.ho_ten)}</strong></td>
            <td colspan="2">Mã nhân viên: <strong>${esc(vars.ma_nv)}</strong></td>
          </tr>
          <tr>
            <td>Sinh ngày</td>
            <td>:</td>
            <td colspan="3">${esc(vars.ngay_sinh)}</td>
          </tr>
          <tr>
            <td>HKTT</td>
            <td>:</td>
            <td colspan="3">${esc(vars.dia_chi_nv)}</td>
          </tr>
          <tr>
            <td>CCCD số</td>
            <td>:</td>
            <td>${esc(vars.cccd)}</td>
            <td>Nơi cấp: ${esc(vars.noi_cap_cccd)}</td>
            <td>Cấp ngày: ${esc(vars.ngay_cap_cccd)}</td>
          </tr>
        </table>

        ${bodyClauses}

        ${footerHtml ? `<p style="margin-top:12px">${footerHtml}</p>` : ""}
        <div class="doc-print-sign">
          <div>
            <strong>${isDaoTao ? "NGƯỜI ĐƯỢC ĐÀO TẠO" : "NGƯỜI LAO ĐỘNG"}</strong><br/>
            <span style="font-size:12.5px">(Ký tên)</span>
            <div style="height:64px"></div>
            <strong>${esc(vars.ho_ten)}</strong>
          </div>
          <div>
            <strong>${esc(tpl.signer_title || "NGƯỜI SỬ DỤNG LAO ĐỘNG")}</strong><br/>
            <span style="font-size:12.5px">(Ký tên, đóng dấu)</span>
            <div style="height:64px"></div>
            <strong>${esc(vars.dai_dien)}</strong>
          </div>
        </div>
      </div>
    `;
  }

  const getOpts = () => ({
    tplKey: document.getElementById("print-contract-kind").value,
    docNo: document.getElementById("pc-no").value.trim(),
    termLabel: document.getElementById("pc-term").value.trim(),
    startIso: document.getElementById("pc-start").value.trim(),
    endIso: document.getElementById("pc-end").value.trim(),
    signIso: document.getElementById("pc-sign").value.trim(),
    salaryNum: Number(document.getElementById("pc-salary").value || 0),
    posName: document.getElementById("pc-pos").value.trim(),
    companyName: document.getElementById("pc-cname").value.trim(),
    companyAddr: document.getElementById("pc-caddr").value.trim(),
    directorName: document.getElementById("pc-director").value.trim(),
    directorTitle: document.getElementById("pc-dtitle").value.trim(),
  });

  openModal(
    `In Hợp đồng — ${c.full_name}`,
    `
      <div class="no-print form-grid" style="margin-bottom:10px;background:#f8fafc;padding:12px;border-radius:10px;border:1px solid var(--border)">
        <div class="form-field">
          <label>Mẫu hợp đồng</label>
          <select id="print-contract-kind" class="select-input">
            ${allContractTpls.map((t) => `<option value="${esc(t.key)}" ${t.key === defaultTplKey ? "selected" : ""}>${esc(t.label)}</option>`).join("")}
          </select>
        </div>
        <div class="form-field"><label>Số HĐ / Mã NV</label><input id="pc-no" class="text-input" value="${esc(initNo)}"/></div>
        <div class="form-field"><label>Loại / Thời hạn HĐ</label><input id="pc-term" class="text-input" value="${esc(initTerm)}" placeholder="01 năm, 02 năm, Không xác định thời hạn"/></div>
        <div class="form-field"><label>Chức danh công việc</label><input id="pc-pos" class="text-input" value="${esc(initPos)}"/></div>
        <div class="form-field"><label>Từ ngày</label><input id="pc-start" type="date" class="text-input" value="${esc(initStart)}"/></div>
        <div class="form-field"><label>Đến ngày (trống nếu KTH)</label><input id="pc-end" type="date" class="text-input" value="${esc(initEnd)}"/></div>
        <div class="form-field"><label>Mức lương / Hỗ trợ (VNĐ)</label><input id="pc-salary" type="number" class="text-input" value="${initSal}"/></div>
        <div class="form-field"><label>Ngày ký hợp đồng</label><input id="pc-sign" type="date" class="text-input" value="${esc(initSign)}"/></div>
        <div class="form-field"><label>Tên công ty (Bên A)</label><input id="pc-cname" class="text-input" value="${esc(meta.company_name)}"/></div>
        <div class="form-field"><label>Địa chỉ Bên A</label><input id="pc-caddr" class="text-input" value="${esc(meta.company_address)}" placeholder="Nhập địa chỉ công ty..."/></div>
        <div class="form-field"><label>Người đại diện ký</label><input id="pc-director" class="text-input" value="${esc(meta.director_name)}"/></div>
        <div class="form-field"><label>Chức vụ đại diện</label><input id="pc-dtitle" class="text-input" value="${esc(meta.director_title)}"/></div>
      </div>

      <div class="no-print doc-edit-tip">
        <span>Bấm trực tiếp vào văn bản bên dưới để sửa</span>
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          <button type="button" class="btn btn-xs" id="btn-edit-contract-tpl">Sửa mẫu mặc định</button>
          <button type="button" class="btn btn-primary btn-xs" onclick="printPayslip()">
            <span class="btn-icon">${icon("printer")}</span>
            <span>In Hợp đồng / Lưu PDF</span>
          </button>
        </div>
      </div>

      <div id="print-contract-preview">${buildContractHtml({
        tplKey: defaultTplKey,
        docNo: initNo,
        termLabel: initTerm,
        startIso: initStart,
        endIso: initEnd,
        signIso: initSign,
        salaryNum: initSal,
        posName: initPos,
        companyName: meta.company_name,
        companyAddr: meta.company_address,
        directorName: meta.director_name,
        directorTitle: meta.director_title,
      })}</div>
      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Đóng</button>
        <button type="button" class="btn btn-primary" onclick="printPayslip()">
          <span class="btn-icon">${icon("printer")}</span>
          <span>In Hợp đồng / Lưu PDF</span>
        </button>
      </div>
    `,
    920
  );

  ["print-contract-kind", "pc-no", "pc-term", "pc-pos", "pc-start", "pc-end", "pc-salary", "pc-sign", "pc-cname", "pc-caddr", "pc-director", "pc-dtitle"].forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener(id === "print-contract-kind" ? "change" : "input", () => {
      document.getElementById("print-contract-preview").innerHTML = buildContractHtml(getOpts());
    });
  });

  const editTplBtn = document.getElementById("btn-edit-contract-tpl");
  if (editTplBtn) {
    editTplBtn.onclick = () => {
      const curKey = document.getElementById("print-contract-kind").value;
      openDocTemplatesManagerModal(curKey, (savedKey) => openPrintContractModal(c, savedKey));
    };
  }
}

async function openPrintResignationByEmpId(empId, opts = {}) {
  let det = null;
  try {
    det = await api(`/api/employees/${empId}`);
  } catch (err) {
    const fallback = (state.employees || []).find((x) => x.id === empId);
    if (!fallback) {
      toast(err.message || "Không tìm thấy thông tin nhân viên", "error");
      return;
    }
    openPrintResignationModal(fallback, opts);
    return;
  }
  const emp = det.employee;
  const resignReq = (det.requests || []).find((r) => String(r.request_type || "").toLowerCase().includes("nghỉ việc"));
  const mergedOpts = {
    ...opts,
    effectiveDate: opts.effectiveDate || (resignReq ? (resignReq.end_date || resignReq.start_date) : ""),
    reason: opts.reason || (resignReq && resignReq.reason ? resignReq.reason : ""),
    savedDocs: det.resignation_documents || [],
  };
  openPrintResignationModal(emp, mergedOpts);
}

function openPrintResignationByRequestId(reqId) {
  const r = (state.requestMap || {})[reqId];
  if (!r) return;
  openPrintResignationByEmpId(r.employee_id, {
    effectiveDate: r.end_date || r.start_date,
    reason: r.reason || "Chấm dứt hợp đồng lao động",
  });
}

async function openPrintResignationModal(emp, opts = {}) {
  await ensureDocTemplatesLoaded();
  const meta = getDocMeta();
  const todayIso = new Date().toISOString().slice(0, 10);
  const effIso = opts.effectiveDate || todayIso;
  const signInitIso = opts.signDate || effIso || todayIso;
  const makeDocNo = (iso) => {
    const m = String(iso || "").match(/^(\d{4})-(\d{2})-(\d{2})$/);
    return m ? `${m[3]}${m[2]}${m[1].slice(2)}/QĐTV` : "010126/QĐTV";
  };
  const defaultNo = makeDocNo(effIso);
  const defaultReason = opts.reason || "Chấm dứt hợp đồng lao động";

  let savedDocs = Array.isArray(opts.savedDocs) ? opts.savedDocs : [];
  if (!Array.isArray(opts.savedDocs)) {
    try {
      const det = await api(`/api/employees/${emp.id}`);
      savedDocs = det.resignation_documents || [];
    } catch (_) {}
  }

  let selectedFile = null;
  let previewObjectUrl = null;
  let selectedSavedDocId = opts.preselectDocId ? Number(opts.preselectDocId) : (savedDocs[0] ? savedDocs[0].id : null);
  let manualDocNo = false;

  function renderDecHtml(fields) {
    const tpl = getDocTemplate("resignation");
    const { docNo, signIso, effDateIso, reasonTxt, fullName, dobVal, cccdVal, posVal, deptVal, companyName, directorName, directorTitle } = fields;
    const sm = String(signIso || todayIso).match(/^(\d{4})-(\d{2})-(\d{2})$/);
    const signLine = sm ? `Ngày ${sm[3]} tháng ${sm[2]} năm ${sm[1]}.` : "Ngày ..... tháng ..... năm .......";
    const vars = {
      ho_ten: fullName || "",
      ngay_sinh: fmtDocDateVn(dobVal),
      cccd: cccdVal || "....................",
      chuc_danh: posVal || "",
      phong_ban: deptVal || "",
      so_qd: docNo || "",
      ngay_nghi: fmtDocDateVn(effDateIso),
      ly_do: reasonTxt || "",
      ngay_ky: fmtDocDateVn(signIso),
      ten_cong_ty: companyName || meta.company_name,
      dai_dien: directorName || meta.director_name,
      chuc_vu_dai_dien: directorTitle || meta.director_title,
    };
    const subHtml = tpl.subtitle ? renderDocTemplateText(tpl.subtitle, vars, { inlineLines: true }) : "";
    const legalHtml = renderDocTemplateText(tpl.legal_basis || "", vars, { inlineLines: true });
    const bodyHtml = renderDocTemplateText(tpl.body || "", vars);
    const footerHtml = renderDocTemplateText(tpl.footer || "", vars, { inlineLines: true });

    return `
      <div class="doc-print-sheet" id="print-area" contenteditable="true" spellcheck="false">
        <div class="doc-print-header">
          <div>
            <strong>${esc(vars.ten_cong_ty.toUpperCase())}</strong><br/>
            <div style="margin-top:18px">Số: &nbsp;<strong>${esc(vars.so_qd)}</strong></div>
          </div>
          <div>
            <strong>CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM</strong><br/>
            <strong>Độc lập - Tự do - Hạnh phúc</strong><br/>
            <span>-------------------------</span><br/>
            <em>${esc(signLine)}</em>
          </div>
        </div>

        <div style="text-align:center;margin:16px 0 14px">
          <h2 style="font-size:17px;font-weight:700">${esc(tpl.title)}</h2>
          ${subHtml ? `<div style="margin-top:3px;font-weight:600">${subHtml}</div>` : ""}
        </div>

        ${legalHtml ? `<p style="margin:6px 0">${legalHtml}</p>` : ""}

        <div style="text-align:center;margin:12px 0;font-weight:700;font-size:14.5px">QUYẾT ĐỊNH</div>

        ${bodyHtml}

        <div class="doc-print-sign" style="margin-top:26px">
          <div style="text-align:left;font-size:12.5px">
            ${footerHtml}
          </div>
          <div>
            <strong>${esc((tpl.signer_title || vars.chuc_vu_dai_dien || "TỔNG GIÁM ĐỐC").toUpperCase())}</strong>
            <div style="height:64px"></div>
            <strong>${esc(vars.dai_dien)}</strong>
          </div>
        </div>
      </div>
    `;
  }

  const initFields = {
    docNo: defaultNo,
    signIso: signInitIso,
    effDateIso: effIso,
    reasonTxt: defaultReason,
    fullName: emp.full_name || "",
    dobVal: emp.dob || "",
    cccdVal: emp.cccd || "",
    posVal: emp.position || "",
    deptVal: emp.department || "",
    companyName: meta.company_name,
    directorName: meta.director_name,
    directorTitle: meta.director_title,
  };

  openModal(
    `Quyết định thôi việc — ${emp.full_name}`,
    `
      <div class="no-print form-grid" style="margin-bottom:10px;background:#f8fafc;padding:12px;border-radius:10px;border:1px solid var(--border)">
        <div class="form-field"><label>Số Quyết định</label><input id="qdtv-no" class="text-input" value="${esc(defaultNo)}"/></div>
        <div class="form-field"><label>Ngày ký</label><input id="qdtv-sign" type="date" class="text-input" value="${esc(signInitIso)}"/></div>
        <div class="form-field"><label>Nghỉ việc từ ngày</label><input id="qdtv-eff" type="date" class="text-input" value="${esc(effIso)}"/></div>
        <div class="form-field"><label>Lý do nghỉ việc</label><input id="qdtv-reason" class="text-input" value="${esc(defaultReason)}"/></div>
        <div class="form-field"><label>Ngày sinh</label><input id="qdtv-dob" class="text-input" value="${esc(emp.dob || "")}" placeholder="VD: 1995-08-12 hoặc 12/08/1995"/></div>
        <div class="form-field"><label>CMTND / CCCD</label><input id="qdtv-cccd" class="text-input" value="${esc(emp.cccd || "")}"/></div>
        <div class="form-field"><label>Chức danh</label><input id="qdtv-pos" class="text-input" value="${esc(emp.position || "")}"/></div>
        <div class="form-field"><label>Bộ phận</label><input id="qdtv-dept" class="text-input" value="${esc(emp.department || "")}"/></div>
        <div class="form-field"><label>Tên công ty</label><input id="qdtv-cname" class="text-input" value="${esc(meta.company_name)}"/></div>
        <div class="form-field"><label>Người ký quyết định</label><input id="qdtv-director" class="text-input" value="${esc(meta.director_name)}"/></div>
        <div class="form-field"><label>Chức danh người ký</label><input id="qdtv-dtitle" class="text-input" value="${esc(meta.director_title)}"/></div>
      </div>

      <div class="no-print doc-edit-tip">
        <span>Bấm trực tiếp vào văn bản bên dưới để sửa</span>
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          <button type="button" class="btn btn-xs" id="btn-edit-resig-tpl">Sửa mẫu QĐ mặc định</button>
          <button type="button" class="btn btn-primary btn-xs" onclick="printPayslip()">
            <span class="btn-icon">${icon("printer")}</span>
            <span>In Quyết định thôi việc</span>
          </button>
        </div>
      </div>

      <div id="qdtv-preview">${renderDecHtml(initFields)}</div>

      <details class="no-print" ${opts.preselectDocId ? "open" : ""} style="margin-top:14px;background:#f8fafc;padding:12px;border-radius:10px;border:1px solid var(--border)">
        <summary style="cursor:pointer;font-weight:700;font-size:13.5px;color:#0f172a">Upload bản Scan &amp; Gửi Email</summary>
        <div class="form-grid" style="margin-top:10px">
          <div class="form-field full"><label>Email nhân viên</label><input id="qdtv-email" type="email" class="text-input" placeholder="Nhập email nhân viên..." value="${esc(emp.email || "")}"/></div>
          <div class="form-field full">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px">
              <label style="margin:0;font-weight:600;color:#0f172a">File Scan (PDF / Ảnh)</label>
            </div>
            <div id="qdtv-dropzone" style="border:1.5px dashed #cbd5e1;border-radius:10px;padding:12px;background:#ffffff;display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">
              <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
                <label for="qdtv-scan-file" class="btn btn-sm" style="cursor:pointer;margin:0">
                  <span class="btn-icon">${icon("upload")}</span>
                  <span>Chọn file PDF / Ảnh scan</span>
                </label>
                <input id="qdtv-scan-file" type="file" accept=".pdf,image/*,.doc,.docx" class="hidden"/>
                <button type="button" id="btn-save-qdtv-scan" class="btn btn-sm hidden">Lưu bản scan</button>
              </div>
              <label style="font-size:12.5px;color:#475569;display:inline-flex;align-items:center;gap:6px;cursor:pointer;margin:0">
                <input type="checkbox" id="qdtv-save-profile" checked/>
                <span>Lưu vào hồ sơ NV</span>
              </label>
            </div>
            <div id="qdtv-scan-preview" style="margin-top:8px"></div>
            <div id="qdtv-saved-wrap" style="margin-top:8px"></div>
            <div style="margin-top:10px;display:flex;justify-content:flex-end">
              <button type="button" class="btn btn-sm" id="btn-send-qdtv-email">
                <span class="btn-icon">${icon("send")}</span>
                <span id="btn-send-qdtv-label">Gửi Email cho NV</span>
              </button>
            </div>
          </div>
        </div>
      </details>

      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Đóng</button>
        <button type="button" class="btn btn-primary" onclick="printPayslip()">
          <span class="btn-icon">${icon("printer")}</span>
          <span>In Quyết định / Lưu PDF</span>
        </button>
      </div>
    `,
    880
  );

  function readResigFields() {
    return {
      docNo: document.getElementById("qdtv-no").value,
      signIso: document.getElementById("qdtv-sign").value,
      effDateIso: document.getElementById("qdtv-eff").value,
      reasonTxt: document.getElementById("qdtv-reason").value,
      fullName: emp.full_name || "",
      dobVal: document.getElementById("qdtv-dob").value,
      cccdVal: document.getElementById("qdtv-cccd").value,
      posVal: document.getElementById("qdtv-pos").value,
      deptVal: document.getElementById("qdtv-dept").value,
      companyName: document.getElementById("qdtv-cname").value,
      directorName: document.getElementById("qdtv-director").value,
      directorTitle: document.getElementById("qdtv-dtitle").value,
    };
  }

  function refreshScanUi() {
    const prevEl = document.getElementById("qdtv-scan-preview");
    const savedEl = document.getElementById("qdtv-saved-wrap");
    const saveOnlyBtn = document.getElementById("btn-save-qdtv-scan");
    const sendLbl = document.getElementById("btn-send-qdtv-label");
    if (previewObjectUrl) {
      URL.revokeObjectURL(previewObjectUrl);
      previewObjectUrl = null;
    }

    if (selectedFile) {
      saveOnlyBtn.classList.remove("hidden");
      const isImg = String(selectedFile.type || "").startsWith("image/");
      previewObjectUrl = URL.createObjectURL(selectedFile);
      prevEl.innerHTML = `
        <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;background:#ecfdf5;border:1px solid #86efac;border-radius:8px;padding:8px 12px;font-size:12.5px">
          <div style="display:flex;align-items:center;gap:10px;min-width:0">
            ${isImg ? `<img src="${previewObjectUrl}" alt="Scan preview" style="width:48px;height:48px;object-fit:cover;border-radius:6px;border:1px solid #cbd5e1"/>` : `<span class="badge badge-green">FILE</span>`}
            <div style="min-width:0">
              <div style="font-weight:600;color:#065f46;word-break:break-all">${esc(selectedFile.name)}</div>
              <div style="font-size:11.5px;color:#047857">${fmtFileSize(selectedFile.size)} • Sẽ đính kèm trực tiếp vào email</div>
            </div>
          </div>
          <div style="display:flex;gap:6px;flex-shrink:0">
            <a class="btn btn-xs" href="${previewObjectUrl}" target="_blank">Xem trước</a>
            <button type="button" class="btn btn-xs" id="btn-clear-qdtv-file">Bỏ chọn</button>
          </div>
        </div>
      `;
      document.getElementById("btn-clear-qdtv-file").onclick = () => {
        selectedFile = null;
        document.getElementById("qdtv-scan-file").value = "";
        refreshScanUi();
      };
      sendLbl.textContent = "Gửi Email + Đính kèm file scan";
    } else {
      saveOnlyBtn.classList.add("hidden");
      prevEl.innerHTML = "";
      sendLbl.textContent = selectedSavedDocId ? "Gửi Email + Đính kèm scan đã lưu" : "Gửi Email cho NV (chưa kèm scan)";
    }

    if (savedDocs.length > 0) {
      savedEl.innerHTML = `
        <div style="font-size:12px;color:var(--text-secondary)">
          <div style="font-weight:600;margin-bottom:4px">File scan đã lưu trong hồ sơ (${savedDocs.length}):</div>
          <div style="display:flex;flex-direction:column;gap:4px">
            ${savedDocs.map((d) => `
              <label style="display:flex;align-items:center;justify-content:space-between;gap:8px;padding:6px 10px;background:#ffffff;border:1px solid ${!selectedFile && selectedSavedDocId === d.id ? "#0f172a" : "var(--border)"};border-radius:7px;cursor:pointer;margin:0">
                <span style="display:inline-flex;align-items:center;gap:6px;min-width:0">
                  <input type="radio" name="qdtv-saved-doc" value="${d.id}" ${!selectedFile && selectedSavedDocId === d.id ? "checked" : ""}/>
                  <span style="font-weight:600;word-break:break-all">${esc(d.filename)}</span>
                  <span style="color:var(--text-muted)">(${fmtFileSize(d.file_size)} • ${esc(d.uploaded_at)})</span>
                </span>
                <span style="display:inline-flex;gap:4px;flex-shrink:0">
                  <a class="btn btn-xs" href="/api/employees/${emp.id}/resignation-documents/${d.id}" target="_blank" onclick="event.stopPropagation()">Xem</a>
                </span>
              </label>
            `).join("")}
            <label style="display:inline-flex;align-items:center;gap:6px;padding:4px 6px;font-size:11.5px;color:var(--text-muted);cursor:pointer;margin:0">
              <input type="radio" name="qdtv-saved-doc" value="" ${!selectedFile && !selectedSavedDocId ? "checked" : ""}/>
              <span>Không đính kèm file đã lưu (chỉ gửi nội dung chữ)</span>
            </label>
          </div>
        </div>
      `;
      savedEl.querySelectorAll('input[name="qdtv-saved-doc"]').forEach((rad) => {
        rad.onchange = () => {
          selectedSavedDocId = rad.value ? Number(rad.value) : null;
          if (selectedSavedDocId && selectedFile) {
            selectedFile = null;
            document.getElementById("qdtv-scan-file").value = "";
          }
          refreshScanUi();
        };
      });
    } else {
      savedEl.innerHTML = "";
    }
  }

  refreshScanUi();

  const fileInput = document.getElementById("qdtv-scan-file");
  const dropzone = document.getElementById("qdtv-dropzone");
  const pickFile = (f) => {
    if (!f) return;
    if (f.size > 8 * 1024 * 1024) {
      toast("File scan vượt quá 8MB, vui lòng nén nhỏ hơn", "error");
      return;
    }
    selectedFile = f;
    selectedSavedDocId = null;
    refreshScanUi();
  };
  fileInput.onchange = (ev) => pickFile(ev.target.files && ev.target.files[0]);
  dropzone.ondragover = (ev) => { ev.preventDefault(); dropzone.style.borderColor = "#0f172a"; };
  dropzone.ondragleave = () => { dropzone.style.borderColor = "#cbd5e1"; };
  dropzone.ondrop = (ev) => {
    ev.preventDefault();
    dropzone.style.borderColor = "#cbd5e1";
    const f = ev.dataTransfer && ev.dataTransfer.files && ev.dataTransfer.files[0];
    if (f) pickFile(f);
  };

  document.getElementById("btn-save-qdtv-scan").onclick = async () => {
    if (!selectedFile) return;
    const btn = document.getElementById("btn-save-qdtv-scan");
    btn.disabled = true;
    btn.textContent = "Đang tải lên...";
    try {
      const fd = new FormData();
      fd.append("file", selectedFile);
      fd.append("doc_no", document.getElementById("qdtv-no").value.trim());
      fd.append("sign_date", document.getElementById("qdtv-sign").value.trim());
      fd.append("effective_date", document.getElementById("qdtv-eff").value.trim());
      fd.append("reason", document.getElementById("qdtv-reason").value.trim());
      const uploaded = await api(`/api/employees/${emp.id}/resignation-documents`, { method: "POST", body: fd });
      savedDocs.unshift(uploaded);
      selectedFile = null;
      fileInput.value = "";
      selectedSavedDocId = uploaded.id;
      refreshScanUi();
      toast(`Đã lưu bản scan ${uploaded.filename} vào hồ sơ nhân viên`, "success");
    } catch (err) {
      toast(err.message || "Không lưu được file scan", "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Chỉ lưu bản scan vào hồ sơ";
    }
  };

  document.getElementById("qdtv-no").addEventListener("input", () => {
    manualDocNo = true;
    document.getElementById("qdtv-preview").innerHTML = renderDecHtml(readResigFields());
  });
  document.getElementById("qdtv-eff").addEventListener("input", () => {
    const effV = document.getElementById("qdtv-eff").value;
    if (!manualDocNo && effV) {
      document.getElementById("qdtv-no").value = makeDocNo(effV);
    }
    document.getElementById("qdtv-preview").innerHTML = renderDecHtml(readResigFields());
  });
  ["qdtv-sign", "qdtv-reason", "qdtv-dob", "qdtv-cccd", "qdtv-pos", "qdtv-dept", "qdtv-cname", "qdtv-director", "qdtv-dtitle"].forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener("input", () => {
      document.getElementById("qdtv-preview").innerHTML = renderDecHtml(readResigFields());
    });
  });

  const editResigBtn = document.getElementById("btn-edit-resig-tpl");
  if (editResigBtn) {
    editResigBtn.onclick = () => {
      openDocTemplatesManagerModal("resignation", () => openPrintResignationModal(emp, opts));
    };
  }

  document.getElementById("btn-send-qdtv-email").onclick = async () => {
    const toEmail = document.getElementById("qdtv-email").value.trim();
    if (!toEmail || !toEmail.includes("@")) {
      toast("Vui lòng nhập email hợp lệ của nhân viên", "error");
      return;
    }
    const btn = document.getElementById("btn-send-qdtv-email");
    btn.disabled = true;
    document.getElementById("btn-send-qdtv-label").textContent = "Đang gửi mail...";
    try {
      const fd = new FormData();
      fd.append("doc_no", document.getElementById("qdtv-no").value.trim());
      fd.append("sign_date", document.getElementById("qdtv-sign").value.trim());
      fd.append("effective_date", document.getElementById("qdtv-eff").value.trim());
      fd.append("reason", document.getElementById("qdtv-reason").value.trim());
      fd.append("to_email", toEmail);
      fd.append("save_to_profile", document.getElementById("qdtv-save-profile").checked ? "true" : "false");
      if (selectedFile) {
        fd.append("file", selectedFile);
      } else if (selectedSavedDocId) {
        fd.append("saved_doc_id", String(selectedSavedDocId));
      }

      const res = await api(`/api/employees/${emp.id}/send-resignation-decision`, {
        method: "POST",
        body: fd,
      });
      toast(res.detail || `Đã gửi Quyết định nghỉ việc tới ${toEmail}`, "success");
      const det = await api(`/api/employees/${emp.id}`);
      savedDocs = det.resignation_documents || [];
      if (res.saved_doc_id) selectedSavedDocId = res.saved_doc_id;
      selectedFile = null;
      fileInput.value = "";
      refreshScanUi();
    } catch (err) {
      toast(err.message || "Không gửi được email quyết định nghỉ việc", "error");
    } finally {
      btn.disabled = false;
      refreshScanUi();
    }
  };
}

// ---------- 5. BHXH ----------

async function renderBhxh() {
  const rows = await api("/api/bhxh");
  const activeRows = rows.filter((r) => r.status === "Đang tham gia" || r.status === "Tăng mới");
  const sumCo = activeRows.reduce((a, r) => a + r.company_amount, 0);
  const sumEmp = activeRows.reduce((a, r) => a + r.employee_amount, 0);
  document.getElementById("content-area").innerHTML = `
    <div class="kpi-cards-grid">
      <div class="stat-card"><div class="stat-label">Đang tham gia BHXH <span class="stat-dot dot-green"></span></div><div class="stat-value">${activeRows.length}</div><div class="stat-meta">Tổng hồ sơ: ${rows.length}</div></div>
      <div class="stat-card"><div class="stat-label">Doanh nghiệp đóng (21.5%)</div><div class="stat-value" style="font-size:20px">${fmtMoney(sumCo)}</div></div>
      <div class="stat-card"><div class="stat-label">Người lao động đóng (10.5%)</div><div class="stat-value" style="font-size:20px">${fmtMoney(sumEmp)}</div></div>
      <div class="stat-card"><div class="stat-label">Tổng quỹ BHXH phải nộp <span class="stat-dot dot-indigo"></span></div><div class="stat-value" style="font-size:20px">${fmtMoney(sumCo + sumEmp)}</div></div>
    </div>
    <div class="card">
      <div class="card-header">
        <h3 class="card-title">Danh sách Tham gia & Biến động BHXH</h3>
        <button class="btn btn-primary" onclick="openBhxhCreate()">
          <span class="btn-icon">${icon("plus")}</span>
          <span>Thêm hồ sơ BHXH</span>
        </button>
      </div>
      ${
        rows.length === 0
          ? renderEmptyState("shield", "Chưa có hồ sơ BHXH", "", `<button class="btn btn-primary" onclick="openBhxhCreate()">Thêm hồ sơ BHXH</button>`)
          : `<div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th class="col-stt">STT</th><th class="col-code">Mã BHXH</th><th class="col-name">Nhân viên</th><th class="col-tight">Tháng TG</th>
                    <th class="col-num">Mức đóng</th><th class="col-num">DN<span class="th-sub">(21.5%)</span></th><th class="col-num">NLĐ<span class="th-sub">(10.5%)</span></th>
                    <th class="col-dept">Biến động</th><th class="col-status">Trạng thái</th><th class="col-actions">Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  ${rows
                    .map(
                      (r, idx) => `
                    <tr>
                      <td class="col-stt">${idx + 1}</td>
                      <td class="col-code"><strong>${esc(r.bhxh_code)}</strong></td>
                      <td class="col-name"><a href="#" onclick="openEmployeeProfile(${r.employee_id});return false;" class="link-btn"><strong>${esc(r.full_name)}</strong></a><div style="font-size:12px;color:var(--text-muted)">${esc(r.department)}</div></td>
                      <td class="col-tight">${esc(r.join_month)}</td>
                      <td class="col-num">${fmtMoney(r.salary_base)}</td>
                      <td class="col-num">${fmtMoney(r.company_amount)}</td>
                      <td class="col-num">${fmtMoney(r.employee_amount)}</td>
                      <td class="col-dept">${esc(r.change_type)} (${esc(r.change_month)})</td>
                      <td class="col-status">${statusBadge(r.status)}</td>
                      <td class="center" style="white-space:nowrap">
                        <button class="btn btn-xs" onclick="openBhxhEdit(${r.id}, ${r.employee_id}, '${esc(r.bhxh_code)}', '${esc(r.join_month)}', ${r.salary_base}, '${esc(r.status)}', '${esc(r.change_type)}', '${esc(r.change_month)}', '${esc(r.notes)}')">Sửa</button>
                        <button class="btn btn-xs btn-danger" onclick="deleteBhxh(${r.id})">Xóa</button>
                      </td>
                    </tr>
                  `
                    )
                    .join("")}
                </tbody>
              </table>
            </div>`
      }
    </div>
  `;
}

async function deleteBhxh(id) {
  if (!confirm("Xóa hồ sơ BHXH này?")) return;
  await api(`/api/bhxh/${id}`, { method: "DELETE" });
  toast("Đã xóa hồ sơ BHXH", "info");
  renderBhxh();
}

function openBhxhCreate() {
  if (!requireEmployeeOrNotify()) return;
  openModal("Thêm hồ sơ BHXH", `
    <form id="bhxh-create-form">
      <div class="form-grid">
        <div class="form-field"><label>Nhân viên *</label>
          <select class="select-input" name="employee_id">${state.employees.map((e) => `<option value="${e.id}">${esc(e.full_name)} (${esc(e.department)})</option>`).join("")}</select>
        </div>
        <div class="form-field"><label>Mã số BHXH *</label><input class="text-input" name="bhxh_code" required placeholder="VD: 0120123456"/></div>
        <div class="form-field"><label>Tháng tham gia</label><input class="text-input" name="join_month" value="${esc(state.month)}"/></div>
        <div class="form-field"><label>Mức lương đóng BHXH (VNĐ)</label><input type="number" class="text-input" name="salary_base" value="5500000"/></div>
        <div class="form-field"><label>Trạng thái</label>
          <select class="select-input" name="status"><option>Đang tham gia</option><option>Tăng mới</option><option>Tạm hoãn thai sản</option><option>Giảm hẳn</option></select>
        </div>
        <div class="form-field"><label>Biến động</label>
          <select class="select-input" name="change_type"><option>Tăng mới</option><option>Ổn định</option><option>Điều chỉnh mức đóng</option><option>Nghỉ thai sản</option><option>Giảm nghỉ việc</option></select>
        </div>
        <div class="form-field full"><label>Ghi chú</label><input class="text-input" name="notes"/></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="submit" class="btn btn-primary">Lưu hồ sơ BHXH</button>
      </div>
    </form>
  `);
  document.getElementById("bhxh-create-form").onsubmit = async (ev) => {
    ev.preventDefault();
    const body = Object.fromEntries(new FormData(ev.target).entries());
    body.employee_id = Number(body.employee_id);
    body.salary_base = Number(body.salary_base);
    body.change_month = body.join_month;
    await api("/api/bhxh", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    toast("Đã thêm hồ sơ BHXH", "success");
    closeModal();
    renderBhxh();
  };
}

function openBhxhEdit(id, empId, code, joinM, salBase, st, cType, cMonth, notes) {
  openModal("Cập nhật BHXH & Biến động", `
    <form id="bhxh-form">
      <div class="form-grid">
        <div class="form-field"><label>Mã số BHXH</label><input class="text-input" name="bhxh_code" value="${esc(code)}"/></div>
        <div class="form-field"><label>Tháng tham gia</label><input class="text-input" name="join_month" value="${esc(joinM)}"/></div>
        <div class="form-field"><label>Mức lương đóng BHXH</label><input type="number" class="text-input" name="salary_base" value="${salBase}"/></div>
        <div class="form-field"><label>Trạng thái</label>
          <select class="select-input" name="status">${["Đang tham gia", "Tăng mới", "Tạm hoãn thai sản", "Giảm hẳn"].map((s) => `<option ${st === s ? "selected" : ""}>${s}</option>`).join("")}</select>
        </div>
        <div class="form-field"><label>Loại biến động</label>
          <select class="select-input" name="change_type">${["Ổn định", "Tăng mới", "Điều chỉnh mức đóng", "Nghỉ thai sản", "Giảm nghỉ việc"].map((s) => `<option ${cType === s ? "selected" : ""}>${s}</option>`).join("")}</select>
        </div>
        <div class="form-field"><label>Tháng biến động</label><input class="text-input" name="change_month" value="${esc(cMonth || state.month)}"/></div>
        <div class="form-field full"><label>Ghi chú</label><input class="text-input" name="notes" value="${esc(notes)}"/></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="submit" class="btn btn-primary">Lưu thay đổi</button>
      </div>
    </form>
  `);
  document.getElementById("bhxh-form").onsubmit = async (ev) => {
    ev.preventDefault();
    const body = Object.fromEntries(new FormData(ev.target).entries());
    body.employee_id = empId;
    body.salary_base = Number(body.salary_base);
    await api(`/api/bhxh/${id}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    toast("Đã cập nhật thông tin BHXH", "success");
    closeModal();
    renderBhxh();
  };
}

// ---------- 6. ATTENDANCE ----------

async function renderAttendance() {
  const rows = await api(`/api/attendance?month=${encodeURIComponent(state.month)}`);
  state.attMap = {};
  rows.forEach((r) => { state.attMap[r.id] = r; });
  document.getElementById("content-area").innerHTML = `
    <div class="card">
      <div class="card-header">
        <h3 class="card-title">Chấm công — ${esc(fmtMonthLabel(state.month))}</h3>
        <div class="toolbar-group">
          <button class="btn btn-sm btn-primary" onclick="initAttendanceMonth()">Khởi tạo công tháng</button>
          <button class="btn btn-sm" onclick="syncAttendanceToKpi()">
            <span class="btn-icon">${icon("refresh")}</span>
            <span>Đồng bộ sang KPI</span>
          </button>
        </div>
      </div>
      ${
        rows.length === 0
          ? renderEmptyState("clock", `Chưa có bảng chấm công ${fmtMonthLabel(state.month)}`, "", `<button class="btn btn-primary" onclick="initAttendanceMonth()">Khởi tạo công tháng</button>`)
          : `<div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th class="col-stt">STT</th><th class="col-name">Nhân viên</th><th class="col-dept">Chi nhánh</th>
                    <th class="col-tight">Công<span class="th-sub">chuẩn</span></th><th class="col-tight">Thực tế</th>
                    <th class="col-tight">Đi muộn</th><th class="col-tight">Nghỉ<span class="th-sub">phép</span></th>
                    <th class="col-tight">Nghỉ<span class="th-sub">vượt QĐ</span></th><th class="col-tight">Giờ OT</th>
                    <th class="col-tight">Điểm<span class="th-sub">đi muộn</span></th><th class="col-tight">Điểm<span class="th-sub">nghỉ</span></th>
                    <th class="col-actions">Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  ${rows
                    .map(
                      (r, idx) => `
                    <tr>
                      <td class="col-stt">${idx + 1}</td>
                      <td class="col-name"><a href="#" onclick="openEmployeeProfile(${r.employee_id});return false;" class="link-btn"><strong>${esc(r.full_name)}</strong></a></td>
                      <td class="col-dept">${esc(r.department)}</td>
                      <td class="col-tight">${r.standard_days}</td>
                      <td class="col-tight"><strong>${r.actual_days}</strong></td>
                      <td class="col-tight">${r.late_count > 2 ? `<span class="badge badge-red">${r.late_count} lần</span>` : r.late_count}</td>
                      <td class="col-tight">${r.paid_leave_days}</td>
                      <td class="col-tight">${r.unpaid_leave_days > 0 ? `<span class="badge badge-amber">${r.unpaid_leave_days} ngày</span>` : "0"}</td>
                      <td class="col-tight">${r.ot_hours}</td>
                      <td class="col-tight"><strong>${r.kpi_late_score}</strong>/10</td>
                      <td class="col-tight"><strong>${r.kpi_absence_score}</strong>/5</td>
                      <td class="col-actions"><button class="btn btn-xs" onclick="openAttendanceEditById(${r.id})">Sửa</button></td>
                    </tr>
                  `
                    )
                    .join("")}
                </tbody>
              </table>
            </div>`
      }
    </div>
  `;
}

async function initAttendanceMonth() {
  if (!requireEmployeeOrNotify()) return;
  const res = await api(`/api/attendance/init-month?month=${encodeURIComponent(state.month)}`, { method: "POST" });
  toast(`Đã khởi tạo công cho ${res.created} nhân viên`, "success");
  renderAttendance();
}

async function syncAttendanceToKpi() {
  const res = await api(`/api/attendance/sync-kpi?month=${encodeURIComponent(state.month)}`, { method: "POST" });
  toast(`Đã đồng bộ chấm công sang ${res.updated} bản ghi KPI`, "success");
}

function openAttendanceEditById(attId) {
  const r = state.attMap && state.attMap[attId];
  if (r) openAttendanceEdit(r);
}

function openAttendanceEdit(r) {
  openModal(`Chấm công — ${r.full_name} (${fmtMonthLabel(r.month)})`, `
    <form id="att-form">
      <div class="form-grid">
        <div class="form-field"><label>Công chuẩn</label><input type="number" step="0.5" class="text-input" name="standard_days" value="${r.standard_days}"/></div>
        <div class="form-field"><label>Công thực tế</label><input type="number" step="0.5" class="text-input" name="actual_days" value="${r.actual_days}"/></div>
        <div class="form-field"><label>Số lần đi muộn (>5 phút)</label><input type="number" class="text-input" name="late_count" value="${r.late_count}"/></div>
        <div class="form-field"><label>Số lần về sớm</label><input type="number" class="text-input" name="early_count" value="${r.early_count}"/></div>
        <div class="form-field"><label>Ngày nghỉ phép (được duyệt)</label><input type="number" step="0.5" class="text-input" name="paid_leave_days" value="${r.paid_leave_days}"/></div>
        <div class="form-field"><label>Ngày nghỉ vượt quy định</label><input type="number" step="0.5" class="text-input" name="unpaid_leave_days" value="${r.unpaid_leave_days}"/></div>
        <div class="form-field"><label>Số giờ làm thêm (OT)</label><input type="number" step="0.5" class="text-input" name="ot_hours" value="${r.ot_hours}"/></div>
        <div class="form-field full"><label>Ghi chú</label><input class="text-input" name="notes" value="${esc(r.notes)}"/></div>
      </div>
      <div style="margin-top:12px;padding:10px 14px;background:var(--accent-soft);border:1px solid #c7d2fe;border-radius:8px;display:flex;justify-content:space-between;align-items:center;font-size:12.5px">
        <span>Quy đổi điểm nề nếp KPI dự kiến:</span>
        <span>Đi muộn: <strong id="att-late-preview">${r.kpi_late_score}/10</strong> • Nghỉ phép: <strong id="att-abs-preview">${r.kpi_absence_score}/5</strong></span>
      </div>
      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="submit" class="btn btn-primary">Lưu chấm công</button>
      </div>
    </form>
  `);
  const attForm = document.getElementById("att-form");
  attForm.addEventListener("input", () => {
    const lc = Number(attForm.late_count.value || 0);
    const ul = Number(attForm.unpaid_leave_days.value || 0);
    const latePts = Math.max(0, 10 - Math.max(0, lc - 2) * 2);
    const absPts = Math.max(0, 5 - Math.max(0, ul) * 2);
    document.getElementById("att-late-preview").textContent = `${latePts}/10`;
    document.getElementById("att-abs-preview").textContent = `${absPts}/5`;
  });
  attForm.onsubmit = async (ev) => {
    ev.preventDefault();
    const fd = Object.fromEntries(new FormData(ev.target).entries());
    const body = {
      employee_id: r.employee_id,
      month: r.month,
      standard_days: Number(fd.standard_days),
      actual_days: Number(fd.actual_days),
      late_count: Number(fd.late_count),
      early_count: Number(fd.early_count),
      paid_leave_days: Number(fd.paid_leave_days),
      unpaid_leave_days: Number(fd.unpaid_leave_days),
      ot_hours: Number(fd.ot_hours),
      notes: fd.notes,
    };
    await api("/api/attendance", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    toast("Đã lưu dữ liệu chấm công", "success");
    closeModal();
    renderAttendance();
  };
}

// ---------- 7. HR REQUESTS ----------

function getCompanyPortalUrl(path) {
  const slug = getCompanyInfo().slug;
  return `${window.location.origin}${path}?c=${encodeURIComponent(slug)}`;
}

function copyPublicRequestLink() {
  const url = getCompanyPortalUrl("/nop-don/");
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(url).then(
      () => toast(`Đã copy link gửi cho nhân viên: ${url}`, "success"),
      () => window.prompt("Copy link gửi cho nhân viên:", url)
    );
  } else {
    window.prompt("Copy link gửi cho nhân viên:", url);
  }
}

function copyManagerPortalLink() {
  const url = getCompanyPortalUrl("/quan-ly/");
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(url).then(
      () => toast(`Đã copy link cho Quản lý trực tiếp: ${url}`, "success"),
      () => window.prompt("Copy link cho Quản lý trực tiếp:", url)
    );
  } else {
    window.prompt("Copy link cho Quản lý trực tiếp:", url);
  }
}

async function renderRequests() {
  const rows = await api(
    `/api/requests?request_type=${encodeURIComponent(state.requestTypeFilter)}&status=${encodeURIComponent(state.requestStatusFilter)}`
  );
  state.requestMap = {};
  rows.forEach((r) => { state.requestMap[r.id] = r; });
  const REQ_PAGE_SIZE = 50;
  const totalReqPages = Math.max(1, Math.ceil(rows.length / REQ_PAGE_SIZE));
  if (state.reqPage > totalReqPages) state.reqPage = totalReqPages;
  const reqStart = (state.reqPage - 1) * REQ_PAGE_SIZE;
  const pagedRows = rows.slice(reqStart, reqStart + REQ_PAGE_SIZE);
  const reqPagerHtml = totalReqPages > 1
    ? `<div style="display:flex;justify-content:space-between;align-items:center;padding:10px 14px;border-top:1px solid var(--border);font-size:12.5px;color:var(--text-muted)">
         <span>Hiển thị ${reqStart + 1}–${Math.min(reqStart + REQ_PAGE_SIZE, rows.length)} / ${rows.length} đơn</span>
         <div style="display:flex;gap:6px">
           <button class="btn btn-xs" ${state.reqPage <= 1 ? "disabled" : ""} onclick="window.__setReqPage(${state.reqPage - 1})">Trước</button>
           <span style="padding:3px 8px">Trang ${state.reqPage}/${totalReqPages}</span>
           <button class="btn btn-xs" ${state.reqPage >= totalReqPages ? "disabled" : ""} onclick="window.__setReqPage(${state.reqPage + 1})">Sau</button>
         </div>
       </div>`
    : "";

  document.getElementById("content-area").innerHTML = `
    <div class="toolbar">
      <div class="toolbar-group">
        <div class="segmented">
          ${["", "Chờ duyệt", "Chờ quản lý duyệt", "Đã duyệt", "Từ chối", "Quản lý từ chối"]
            .map((st) => `<button class="seg-btn ${state.requestStatusFilter === st ? "active" : ""}" onclick="setReqStatusFilter('${st}')">${st === "Chờ duyệt" ? "Chờ HCNS duyệt" : st || "Tất cả"}</button>`)
            .join("")}
        </div>
        <select class="select-input" id="req-type-filter">
          <option value="">Tất cả 8 loại đơn từ</option>
          ${REQUEST_TYPES.map((t) => `<option value="${esc(t)}" ${state.requestTypeFilter === t ? "selected" : ""}>${esc(t)}</option>`).join("")}
        </select>
        <div class="segmented">
          <button class="seg-btn ${state.requestViewMode === "table" ? "active" : ""}" onclick="setReqViewMode('table')">Bảng</button>
          <button class="seg-btn ${state.requestViewMode === "cards" ? "active" : ""}" onclick="setReqViewMode('cards')">Thẻ</button>
        </div>
      </div>
      <div class="toolbar-group">
        <button class="btn" onclick="copyPublicRequestLink()">
          <span class="btn-icon">${icon("external")}</span>
          <span>Copy link NV</span>
        </button>
        <button class="btn" onclick="copyManagerPortalLink()">
          <span class="btn-icon">${icon("external")}</span>
          <span>Copy link Quản lý</span>
        </button>
        <button class="btn btn-primary" onclick="openRequestModal()">
          <span class="btn-icon">${icon("plus")}</span>
          <span>Tạo đơn từ</span>
        </button>
      </div>
    </div>

    ${
      rows.length === 0
        ? `<div class="card">${renderEmptyState("inbox", "Chưa có đơn từ nhân sự", "", `<button class="btn btn-primary" onclick="openRequestModal()">Tạo đơn từ mới</button>`)}</div>`
        : state.requestViewMode === "cards"
        ? `<div class="req-cards-grid">
            ${pagedRows
              .map(
                (r, idx) => `
              <div class="req-card">
                <div>
                  <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;margin-bottom:8px">
                    <div>
                      <div style="font-size:11.5px;color:var(--text-muted)">#${reqStart + idx + 1} • ${esc(r.request_code)} • ${esc(r.created_at)}</div>
                      <div style="font-weight:600;font-size:14px;margin-top:2px">${esc(r.request_type)}</div>
                      ${r.sub_type ? `<div style="font-size:12px;color:var(--accent)">${esc(r.sub_type)}</div>` : ""}
                    </div>
                    ${statusBadge(r.status)}
                  </div>
                  <div style="font-size:13px;margin-bottom:8px"><strong>${esc(r.full_name)}</strong> <span style="color:var(--text-muted)">• ${esc(r.department)}</span></div>
                  <div class="req-card-meta">
                    <div><span style="color:var(--text-muted)">Thời gian:</span> ${esc(r.start_date)}${r.end_date && r.end_date !== r.start_date ? ` → ${esc(r.end_date)}` : ""} ${r.duration_text ? `(${esc(r.duration_text)})` : ""}</div>
                    <div><span style="color:var(--text-muted)">Nội dung:</span> ${esc(r.reason)}</div>
                    ${r.location ? `<div><span style="color:var(--text-muted)">Địa điểm:</span> ${esc(r.location)}</div>` : ""}
                    ${r.attachment_note ? `<div><span style="color:var(--text-muted)">Hồ sơ:</span> ${esc(r.attachment_note)}</div>` : ""}
                    <div><span style="color:var(--text-muted)">Người duyệt:</span> ${esc(r.approver)}${r.manager_approver ? ` • QL trực tiếp: <strong>${esc(r.manager_approver)}</strong>${r.manager_reviewed_at ? ` (${esc(r.manager_reviewed_at)})` : ""}` : ""}</div>
                  </div>
                </div>
                <div style="display:flex;justify-content:flex-end;gap:6px;padding-top:8px;border-top:1px solid var(--border)">
                  ${
                    r.status === "Chờ duyệt"
                      ? `<button class="btn btn-xs btn-success" onclick="reviewRequest(${r.id}, 'Đã duyệt')">Duyệt</button>
                         <button class="btn btn-xs btn-danger" onclick="reviewRequest(${r.id}, 'Từ chối')">Từ chối</button>`
                      : `<button class="btn btn-xs btn-danger" onclick="deleteRequest(${r.id})">Xóa</button>`
                  }
                </div>
              </div>
            `
              )
              .join("")}
          </div>`
        : `<div class="card"><div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th class="col-stt">STT</th><th class="col-code">Mã đơn</th><th class="col-name">Nhân viên</th><th class="col-dept">Loại đơn</th>
                    <th class="col-code">Thời gian</th><th class="col-note">Nội dung</th><th class="col-dept">Người duyệt</th>
                    <th class="col-status">Trạng thái</th><th class="col-actions">Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  ${pagedRows
                    .map(
                      (r, idx) => `
                    <tr>
                      <td class="col-stt">${reqStart + idx + 1}</td>
                      <td class="col-code"><strong>${esc(r.request_code)}</strong><div style="font-size:11.5px;color:var(--text-muted)">${esc(r.created_at)}</div></td>
                      <td class="col-name"><a href="#" onclick="openEmployeeProfile(${r.employee_id});return false;" class="link-btn"><strong>${esc(r.full_name)}</strong></a><div style="font-size:12px;color:var(--text-muted)">${esc(r.department)}</div></td>
                      <td class="col-dept"><strong>${esc(r.request_type)}</strong>${r.sub_type ? `<div style="font-size:12px;color:var(--accent)">${esc(r.sub_type)}</div>` : ""}</td>
                      <td class="col-code">${esc(r.start_date)}${r.end_date && r.end_date !== r.start_date ? ` → ${esc(r.end_date)}` : ""}<div style="font-size:12px;color:var(--text-muted)">${esc(r.duration_text)}</div></td>
                      <td class="col-note">
                        <div>${esc(r.reason)}</div>
                        ${r.location ? `<div style="font-size:11.5px;color:var(--text-muted)">Địa điểm: ${esc(r.location)}</div>` : ""}
                        ${r.attachment_note ? `<div style="font-size:11.5px;color:var(--success)">Hồ sơ: ${esc(r.attachment_note)}</div>` : ""}
                      </td>
                      <td class="col-dept">${esc(r.approver)}${r.manager_approver ? `<div style="font-size:12px;color:var(--accent)">QL: ${esc(r.manager_approver)}${r.manager_reviewed_at ? ` (${esc(r.manager_reviewed_at)})` : ""}</div>` : ""}</td>
                      <td class="col-status">${statusBadge(r.status)}</td>
                      <td class="col-actions">
                        ${r.request_type === "Đơn xin nghỉ việc" ? `<button class="btn btn-xs" onclick="openPrintResignationByRequestId(${r.id})">In QĐ</button>` : ""}
                        ${
                          r.status === "Chờ duyệt"
                            ? `<button class="btn btn-xs btn-success" onclick="reviewRequest(${r.id}, 'Đã duyệt')">Duyệt</button>
                               <button class="btn btn-xs btn-danger" onclick="reviewRequest(${r.id}, 'Từ chối')">Từ chối</button>`
                            : `<button class="btn btn-xs btn-danger" onclick="deleteRequest(${r.id})">Xóa</button>`
                        }
                      </td>
                    </tr>
                  `
                    )
                    .join("")}
                </tbody>
              </table>
            </div>${reqPagerHtml}</div>`
    }
  `;
  window.__setReqPage = (p) => { state.reqPage = p; renderRequests(); };
  document.getElementById("req-type-filter").onchange = (ev) => {
    state.requestTypeFilter = ev.target.value;
    state.reqPage = 1;
    renderRequests();
  };
}

function setReqStatusFilter(st) {
  state.requestStatusFilter = st;
  state.reqPage = 1;
  renderRequests();
}

function setReqViewMode(m) {
  state.requestViewMode = m;
  renderRequests();
}

async function deleteRequest(id) {
  if (!confirm("Xóa đơn từ này?")) return;
  await api(`/api/requests/${id}`, { method: "DELETE" });
  toast("Đã xóa đơn từ", "info");
  await refreshGlobalState();
  renderRequests();
}

let _reviewInFlight = false;
async function reviewRequest(id, status) {
  if (_reviewInFlight) return;
  _reviewInFlight = true;
  try {
    await api(`/api/requests/${id}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status, review_note: status === "Đã duyệt" ? "Đã phê duyệt" : "Từ chối" }),
    });
    toast(`Đã ${status.toLowerCase()} đơn từ`, status === "Đã duyệt" ? "success" : "info");
    await refreshGlobalState();
    if (state.tab === "requests") renderRequests();
  } catch (err) {
    toast(err.message || "Không thể xử lý đơn", "error");
  } finally {
    _reviewInFlight = false;
  }
}

function openRequestModal(defaultType = REQUEST_TYPES[0]) {
  if (!requireEmployeeOrNotify()) return;
  const today = new Date().toISOString().slice(0, 10);
  openModal("Tạo Đơn từ nhân sự", `
    <form id="req-form">
      <div class="form-grid">
        <div class="form-field"><label>Nhân viên đề xuất *</label>
          <select class="select-input" name="employee_id">${state.employees.filter((e) => e.status !== "Đã nghỉ việc").map((e) => `<option value="${e.id}">${esc(e.full_name)} (${esc(e.department)})</option>`).join("")}</select>
        </div>
        <div class="form-field"><label>Loại đơn *</label>
          <select class="select-input" name="request_type" id="req-type-select">
            ${REQUEST_TYPES.map((t) => `<option ${t === defaultType ? "selected" : ""}>${esc(t)}</option>`).join("")}
          </select>
        </div>
        <div class="form-field" id="sub-type-wrap"><label>Phân loại chi tiết</label>
          <select class="select-input" name="sub_type" id="req-sub-type"></select>
        </div>
        <div class="form-field"><label>Người phê duyệt / Xác nhận</label>
          <select class="select-input" name="approver">
            <option>Phòng HCNS</option><option>Trưởng Chi nhánh</option><option>Giám đốc Kinh doanh</option><option>Phó Tổng Giám đốc</option>
          </select>
        </div>
        <div class="form-field"><label>Từ ngày / Ngày áp dụng</label><input type="date" class="text-input" name="start_date" value="${today}"/></div>
        <div class="form-field"><label id="end-label">Đến ngày / Ngày làm việc cuối</label><input type="date" class="text-input" name="end_date" value="${today}"/></div>
        <div class="form-field"><label>Thời lượng hiển thị</label><input class="text-input" name="duration_text" placeholder="VD: 1 ngày / 08:00-09:00"/></div>
        <div class="form-field"><label id="qty-label">Số ngày / Số giờ quy đổi</label><input type="number" step="0.5" class="text-input" name="days_or_hours" value="1"/></div>
        <div class="form-field full hidden" id="location-wrap"><label>Địa điểm công tác</label><input class="text-input" name="location" placeholder="VD: Hải Phòng / Showroom đối tác"/></div>
        <div class="form-field full hidden" id="attach-wrap"><label id="attach-label">Giấy tờ y tế / Hồ sơ chế độ</label><input class="text-input" name="attachment_note" placeholder="VD: Giấy ra viện / Giấy chứng sinh"/></div>
        <div class="form-field full"><label>Lý do / Nội dung *</label><textarea class="textarea-input" name="reason" required placeholder="Nhập lý do chi tiết..."></textarea></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="submit" class="btn btn-primary">Gửi đơn phê duyệt</button>
      </div>
    </form>
  `);

  const typeSel = document.getElementById("req-type-select");
  const subSel = document.getElementById("req-sub-type");
  const locWrap = document.getElementById("location-wrap");
  const attWrap = document.getElementById("attach-wrap");

  function syncDynamicFields() {
    const t = typeSel.value;
    locWrap.classList.add("hidden");
    attWrap.classList.add("hidden");
    let opts = [];
    if (t === "Đơn xin nghỉ phép") opts = ["Nghỉ phép năm", "Nghỉ việc riêng", "Nghỉ không lương"];
    else if (t === "Đơn xin nghỉ ốm") { opts = ["Nghỉ ốm ngắn ngày", "Nghỉ ốm hưởng BHXH"]; attWrap.classList.remove("hidden"); document.getElementById("attach-label").textContent = "Giấy tờ y tế liên quan"; }
    else if (t === "Đơn xin nghỉ thai sản") { opts = ["Chế độ thai sản (6 tháng)", "Khám thai định kỳ"]; attWrap.classList.remove("hidden"); document.getElementById("attach-label").textContent = "Hồ sơ chế độ thai sản"; }
    else if (t === "Đơn xin nghỉ việc") { opts = ["Nghỉ việc theo nguyện vọng", "Thỏa thuận chấm dứt HĐ"]; document.getElementById("end-label").textContent = "Ngày làm việc cuối"; }
    else if (t === "Đơn xin đi muộn/về sớm") opts = ["Đi muộn", "Về sớm"];
    else if (t === "Đơn xin làm thêm giờ") { opts = ["OT ngày thường", "OT cuối tuần / ngày lễ"]; document.getElementById("qty-label").textContent = "Số giờ làm thêm (OT)"; }
    else if (t === "Đơn xin công tác") { opts = ["Công tác tỉnh", "Gặp khách hàng / Đối tác"]; locWrap.classList.remove("hidden"); }
    else if (t === "Đơn giải trình chấm công") opts = ["Bổ sung công", "Điều chỉnh dữ liệu chấm công"];
    subSel.innerHTML = opts.map((o) => `<option>${esc(o)}</option>`).join("");
  }

  typeSel.onchange = syncDynamicFields;
  syncDynamicFields();

  document.getElementById("req-form").onsubmit = async (ev) => {
    ev.preventDefault();
    const body = Object.fromEntries(new FormData(ev.target).entries());
    body.employee_id = Number(body.employee_id);
    body.days_or_hours = Number(body.days_or_hours || 0);
    await api("/api/requests", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    toast("Đã gửi đơn từ thành công", "success");
    closeModal();
    await refreshGlobalState();
    if (state.tab === "requests") renderRequests();
    else if (state.tab === "dashboard") renderDashboard();
  };
}

// ---------- 8. KPI EVALUATION ----------

function getBranchColorClass(deptName, colorMap) {
  const key = String(deptName || "PKD").trim();
  if (!colorMap[key]) {
    const idx = Object.keys(colorMap).length % 6;
    colorMap[key] = `branch-c${idx}`;
  }
  return colorMap[key];
}

function toggleKpiBranchFilter(dept) {
  state.kpiDeptFilter = state.kpiDeptFilter === dept ? "" : dept;
  renderKpi();
}

function selectKpiMonthQuick(m) {
  state.month = m;
  const sel = document.getElementById("global-month");
  if (sel) sel.value = m;
  renderKpi();
}

async function renderKpi() {
  const data = await api(
    `/api/kpi?month=${encodeURIComponent(state.month)}&department=${encodeURIComponent(state.kpiDeptFilter)}&grade=${encodeURIComponent(state.kpiGradeFilter)}`
  );
  const area = document.getElementById("content-area");
  const records = data.records;
  state.kpiMap = {};
  records.forEach((r) => { state.kpiMap[r.id] = r; });

  // Stable distinct color theme per branch
  const branchColorMap = {};
  (data.branch_summary || []).forEach((b) => getBranchColorClass(b.department, branchColorMap));
  records.forEach((r) => getBranchColorClass(r.department, branchColorMap));

  const branchGroups = [];
  records.forEach((r, idx) => {
    const last = branchGroups[branchGroups.length - 1];
    if (last && last.department === r.department) {
      last.items.push(r);
    } else {
      branchGroups.push({
        department: r.department,
        colorCls: getBranchColorClass(r.department, branchColorMap),
        startIdx: idx,
        items: [r],
      });
    }
  });

  // Mark which column index starts a new branch (for bold vertical separators)
  const branchStartIndices = new Set(branchGroups.slice(1).map((bg) => bg.startIdx));
  const colBranchCls = (r, idx) => {
    const c = getBranchColorClass(r.department, branchColorMap);
    return branchStartIndices.has(idx) ? `${c} branch-start-col` : c;
  };

  const kpiMonthsList = [...new Set([...(state.kpiMonths || []), ...(records.length ? [state.month] : [])])].sort();
  const monthStripHtml = kpiMonthsList.length > 1
    ? `
      <div class="kpi-month-strip">
        <span style="font-size:13px;font-weight:600;color:#475569;margin-right:2px">Các kỳ có KPI:</span>
        ${kpiMonthsList.map((m) => `
          <button type="button" class="kpi-month-chip ${m === state.month ? "active" : ""}" onclick="selectKpiMonthQuick('${esc(m)}')">${esc(fmtMonthLabel(m))}</button>
        `).join("")}
      </div>
    `
    : "";

  const branchCardsHtml = data.branch_summary
    .map(
      (b) => {
        const cls = getBranchColorClass(b.department, branchColorMap);
        const isActive = state.kpiDeptFilter === b.department;
        return `
      <div class="branch-pill-card ${cls} ${isActive ? "is-active" : ""}" onclick="toggleKpiBranchFilter('${esc(b.department)}')" title="Nhấn để lọc theo chi nhánh ${esc(b.department)}">
        <div class="b-name"><span class="b-dot"></span><span>${esc(b.department)}</span></div>
        <div class="b-score">${b.avg_score} <span style="font-size:12px;font-weight:500;color:var(--text-muted)">đ TB</span></div>
        <div class="b-grades">A: ${b.A} • B: ${b.B} • C: ${b.C} • D: ${b.D} (${b.count} NV)</div>
      </div>
    `;
      }
    )
    .join("");

  let bodyHtml = "";
  if (records.length === 0) {
    bodyHtml = `
      <div class="card">
        ${renderEmptyState(
          "award",
          `Chưa có dữ liệu KPI ${fmtMonthLabel(state.month)}`,
          "",
          `
            <button class="btn btn-primary" onclick="openKpiImportModal()">Nhập Excel / CSV</button>
            <button class="btn" onclick="initKpiMonth()">Khởi tạo từ danh sách NV</button>
            <button class="btn" onclick="downloadKpiTemplateXlsx('flat')">Tải mẫu Excel</button>
          `
        )}
      </div>
    `;
  } else if (state.kpiViewMode === "matrix") {
    const criteria = data.criteria;
    const renderCriterionRow = (c) => `
      <tr>
        <td class="sticky-col-1" title="${esc(c.method)}"><strong>${esc(c.name.split(" - ")[0])}</strong></td>
        <td class="sticky-col-2" style="font-size:12px;color:var(--text-secondary)">${esc(c.evaluator)}</td>
        <td class="sticky-col-3"><strong>${c.max_score}</strong></td>
        ${records
          .map(
            (r, idx) => `<td class="score-cell ${colBranchCls(r, idx)} ${r.unranked ? "unranked" : ""}" onclick="openKpiEditById(${r.id})">${r.unranked ? "Chưa XL" : fmtScore(r[c.key])}</td>`
          )
          .join("")}
      </tr>
    `;

    bodyHtml = `
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">BẢNG XẾP HẠNG KPI ${esc(fmtMonthLabel(state.month).toUpperCase())} <span style="font-size:13px;font-weight:500;color:var(--text-muted)">(${records.length} nhân sự)</span></h3>
        </div>
        <div class="kpi-matrix-wrap">
          <table class="kpi-matrix">
            <thead>
              <tr>
                <th class="sticky-col-1" rowspan="2">Tiêu chí đánh giá</th>
                <th class="sticky-col-2" rowspan="2">Bộ phận đánh giá</th>
                <th class="sticky-col-3" rowspan="2">Tối đa</th>
                ${branchGroups.map((bg, bi) => `<th class="branch-th ${bg.colorCls} ${bi > 0 ? "branch-start-col" : ""}" colspan="${bg.items.length}"><span class="branch-th-dot"></span>${esc(bg.department)}<span class="branch-th-count">${bg.items.length} NV</span></th>`).join("")}
              </tr>
              <tr>
                ${records
                  .map(
                    (r, idx) => `
                      <th class="emp-th ${colBranchCls(r, idx)}" onclick="openKpiEditById(${r.id})" title="Nhấn để sửa thông tin & chấm điểm ${esc(r.employee_name)} (${esc(r.department)})">
                        <button type="button" class="emp-th-del" title="Xóa ${esc(r.employee_name)} khỏi bảng KPI" onclick="event.stopPropagation();deleteKpiRecord(${r.id})">&times;</button>
                        <span class="emp-th-name">${esc(r.employee_name)}</span>
                        <span class="emp-branch-tag">${esc(r.department)}</span>
                      </th>`
                  )
                  .join("")}
              </tr>
            </thead>
            <tbody>
              <tr class="group-row">
                <td class="sticky-col-1">I. ĐÁNH GIÁ VỀ CHUYÊN MÔN KINH DOANH</td>
                <td class="sticky-col-2">PKD - Data CRM</td>
                <td class="sticky-col-3">50</td>
                ${records.map((r, idx) => `<td class="center ${colBranchCls(r, idx)}">${fmtScore(r.business_score)}</td>`).join("")}
              </tr>
              ${criteria.slice(0, 4).map(renderCriterionRow).join("")}

              <tr class="group-row">
                <td class="sticky-col-1">II. ĐÁNH GIÁ VỀ TUÂN THỦ CHÍNH SÁCH MKT</td>
                <td class="sticky-col-2">Marketing / PKD</td>
                <td class="sticky-col-3">30</td>
                ${records.map((r, idx) => `<td class="center ${colBranchCls(r, idx)}">${fmtScore(r.mkt_score)}</td>`).join("")}
              </tr>
              ${criteria.slice(4, 7).map(renderCriterionRow).join("")}

              <tr class="group-row">
                <td class="sticky-col-1">III. THỰC HIỆN NỀ NẾP QUY ĐỊNH CÔNG TY</td>
                <td class="sticky-col-2">BP HCNS / PKD</td>
                <td class="sticky-col-3">20</td>
                ${records.map((r, idx) => `<td class="center ${colBranchCls(r, idx)}">${fmtScore(r.discipline_score)}</td>`).join("")}
              </tr>
              ${criteria.slice(7, 10).map(renderCriterionRow).join("")}

              <tr class="total-row">
                <td class="sticky-col-1">TỔNG ĐIỂM</td>
                <td class="sticky-col-2"></td>
                <td class="sticky-col-3">100</td>
                ${records.map((r, idx) => `<td class="center ${colBranchCls(r, idx)}">${fmtScore(r.total_score)}</td>`).join("")}
              </tr>
              <tr class="grade-row">
                <td class="sticky-col-1">PHÂN LOẠI</td>
                <td class="sticky-col-2"></td>
                <td class="sticky-col-3">A–D</td>
                ${records.map((r, idx) => `<td class="center ${colBranchCls(r, idx)}">${gradeBadge(r.grade, r.unranked)}</td>`).join("")}
              </tr>
            </tbody>
          </table>
        </div>
        <div class="kpi-legend-box">
          <strong>Quy định xếp loại cuối năm:</strong>
          <span><span class="grade-badge grade-A">A</span> Tốt &ge; 85</span>
          <span><span class="grade-badge grade-B">B</span> Khá &ge; 75</span>
          <span><span class="grade-badge grade-C">C</span> Trung bình &ge; 60</span>
          <span><span class="grade-badge grade-D">D</span> Yếu &lt; 60 (Nghỉ &gt; 3 ngày trừ 1 hạng)</span>
        </div>
        <div class="signoff-grid">
          <div>GIÁM ĐỐC KINH DOANH</div>
          <div>PHÓ TỔNG GIÁM ĐỐC</div>
          <div>PHÒNG HÀNH CHÍNH NHÂN SỰ</div>
        </div>
      </div>
    `;
  } else {
    bodyHtml = `
      <div class="card">
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th class="col-stt">STT</th><th class="col-name">Nhân viên</th><th class="col-dept">Chi nhánh</th>
                <th class="col-num">Chuyên môn<span class="th-sub">(50)</span></th><th class="col-num">MKT<span class="th-sub">(30)</span></th><th class="col-num">Nề nếp<span class="th-sub">(20)</span></th>
                <th class="col-num">Tổng điểm<span class="th-sub">(100)</span></th><th class="col-tight">Loại</th><th class="col-note">Ghi chú</th><th class="col-actions">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              ${records
                .map(
                  (r, idx) => {
                    const bCls = getBranchColorClass(r.department, branchColorMap);
                    return `
                <tr>
                  <td class="col-stt">${idx + 1}</td>
                  <td class="col-name"><a href="#" onclick="openEmployeeProfile(${r.employee_id});return false;" class="link-btn">${esc(r.employee_name)}</a></td>
                  <td class="col-dept"><span class="emp-branch-tag ${bCls}">${esc(r.department)}</span></td>
                  <td class="col-num">${fmtScore(r.business_score)}</td>
                  <td class="col-num">${fmtScore(r.mkt_score)}</td>
                  <td class="col-num">${fmtScore(r.discipline_score)}</td>
                  <td class="col-num"><strong>${fmtScore(r.total_score)}</strong></td>
                  <td class="col-tight">${gradeBadge(r.grade, r.unranked)}</td>
                  <td class="col-note" style="font-size:12.5px;color:var(--text-muted)">${esc(r.comment || "—")}</td>
                  <td class="col-actions">
                    <button class="btn btn-xs" onclick="openKpiEditById(${r.id})">Sửa / Chấm điểm</button>
                    <button class="btn btn-xs btn-danger" style="margin-left:4px" onclick="deleteKpiRecord(${r.id})">Xóa</button>
                  </td>
                </tr>
              `;
                  }
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;
  }

  area.innerHTML = `
    <div class="toolbar">
      <div class="toolbar-group">
        <div class="segmented">
          <button class="seg-btn ${state.kpiViewMode === "matrix" ? "active" : ""}" onclick="setKpiMode('matrix')">Bảng Ma trận</button>
          <button class="seg-btn ${state.kpiViewMode === "list" ? "active" : ""}" onclick="setKpiMode('list')">Danh sách</button>
        </div>
        <select class="select-input" id="kpi-dept-filter">
          <option value="">Tất cả phòng ban / chi nhánh</option>
          ${getAllDepartments().map((b) => `<option value="${esc(b)}" ${state.kpiDeptFilter === b ? "selected" : ""}>${esc(b)}</option>`).join("")}
        </select>
        <select class="select-input" id="kpi-grade-filter">
          <option value="">Tất cả hạng</option>
          ${["A", "B", "C", "D"].map((g) => `<option value="${g}" ${state.kpiGradeFilter === g ? "selected" : ""}>Hạng ${g}</option>`).join("")}
        </select>
      </div>
      <div class="toolbar-group">
        <button class="btn btn-sm" onclick="openKpiGuideModal()">
          <span class="btn-icon">${icon("book")}</span>
          <span>Quy chế KPI</span>
        </button>
        <button class="btn btn-sm" onclick="syncAttendanceToKpi().then(renderKpi)">
          <span class="btn-icon">${icon("refresh")}</span>
          <span>Đồng bộ Nề nếp</span>
        </button>
        <button class="btn btn-sm" onclick="openKpiImportModal()">
          <span class="btn-icon">${icon("upload")}</span>
          <span>Nhập Excel / CSV</span>
        </button>
        ${records.length > 0 ? `<button class="btn btn-sm" onclick="exportKpiXlsx()"><span class="btn-icon">${icon("download")}</span><span>Xuất Excel</span></button>` : ""}
        ${(records.length > 0 || kpiMonthsList.length > 0) ? `<button class="btn btn-sm btn-danger" onclick="openDeleteKpiModal(${records.length})"><span class="btn-icon">${icon("trash")}</span><span>Xóa dữ liệu</span></button>` : ""}
        <button class="btn btn-sm" onclick="openInitKpiPeriodModal()">Tạo kỳ mới</button>
        <button class="btn btn-sm btn-primary" onclick="openAddKpiEmployeeModal()">
          <span class="btn-icon">${icon("plus")}</span>
          <span>Thêm NV</span>
        </button>
      </div>
    </div>

    ${monthStripHtml}
    ${branchCardsHtml ? `<div class="branch-strip">${branchCardsHtml}</div>` : ""}
    ${bodyHtml}
  `;

  document.getElementById("kpi-dept-filter").onchange = (ev) => { state.kpiDeptFilter = ev.target.value; renderKpi(); };
  document.getElementById("kpi-grade-filter").onchange = (ev) => { state.kpiGradeFilter = ev.target.value; renderKpi(); };
}

function setKpiMode(mode) {
  state.kpiViewMode = mode;
  renderKpi();
}

async function initKpiMonth() {
  if (!requireEmployeeOrNotify()) return;
  const res = await api(`/api/kpi/init-month?month=${encodeURIComponent(state.month)}`, { method: "POST" });
  toast(`Đã khởi tạo bảng KPI cho ${res.created} nhân sự`, "success");
  await refreshGlobalState();
  renderKpi();
}

function openInitKpiPeriodModal() {
  if (!requireEmployeeOrNotify()) return;
  openModal("Khởi tạo kỳ đánh giá KPI mới", `
    <form id="init-kpi-period-form">
      <div class="form-field">
        <label>Chọn Tháng / Năm *</label>
        <input type="month" class="text-input" name="month" value="${esc(state.month)}" required/>
      </div>
      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="submit" class="btn btn-primary">Khởi tạo bảng KPI</button>
      </div>
    </form>
  `, 440);
  document.getElementById("init-kpi-period-form").onsubmit = async (ev) => {
    ev.preventDefault();
    const m = new FormData(ev.target).get("month");
    state.month = m;
    const res = await api(`/api/kpi/init-month?month=${encodeURIComponent(m)}`, { method: "POST" });
    toast(`Đã khởi tạo ${fmtMonthLabel(m)} (${res.created} nhân sự)`, "success");
    closeModal();
    await refreshGlobalState();
    renderKpi();
  };
}

function openKpiGuideModal() {
  openModal("Quy chế Đánh giá KPI", `
    <div style="font-size:13px;display:flex;flex-direction:column;gap:14px">
      <div style="padding:12px 14px;background:var(--accent-soft);border:1px solid #c7d2fe;border-radius:8px">
        <strong>Xếp loại xét thưởng cuối năm:</strong>
        <div style="margin-top:6px;display:flex;flex-wrap:wrap;gap:12px">
          <span><span class="grade-badge grade-A">A</span> Tốt: &ge; 85đ</span>
          <span><span class="grade-badge grade-B">B</span> Khá: &ge; 75đ</span>
          <span><span class="grade-badge grade-C">C</span> Trung bình: &ge; 60đ</span>
          <span><span class="grade-badge grade-D">D</span> Yếu: &lt; 60đ</span>
        </div>
        <div style="margin-top:6px;font-size:12px;color:#3730a3">Lưu ý: Nghỉ quá 3 ngày/tháng (không lý do BKK) bị trừ 1 hạng xếp loại.</div>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Tiêu chí đánh giá</th><th class="center">Tối đa</th><th>Cách thức đánh giá</th><th>Bộ phận ĐG</th></tr></thead>
          <tbody>
            <tr><td><strong>1. Doanh số HĐ mới (&ge;10tr)</strong></td><td class="center">30</td><td>Trừ theo tỷ lệ 30đ / tổng chỉ tiêu</td><td>PKD - Data CRM</td></tr>
            <tr><td><strong>2. Chăm sóc KH định kỳ</strong></td><td class="center">5</td><td>Cuối tuần còn KH đừng quên -1đ</td><td>PKD - Data CRM</td></tr>
            <tr><td><strong>3. Khai thác thông tin KH</strong></td><td class="center">10</td><td>Số thông tin / 30 (tối đa 10đ)</td><td>PKD - Data CRM</td></tr>
            <tr><td><strong>4. Báo cáo KH ấm hot</strong></td><td class="center">5</td><td>Mỗi TH không báo cáo -2đ (&gt;3 TH về 0)</td><td>PKD - Data CRM</td></tr>
            <tr><td><strong>5. Báo cáo MKT hàng ngày</strong></td><td class="center">10</td><td>1 ngày không đúng giờ/chính xác -1đ</td><td>Marketing</td></tr>
            <tr><td><strong>6. Hoạt động MKT hệ thống</strong></td><td class="center">10</td><td>Mỗi kênh FB/Zalo/YT không đạt -3đ</td><td>Marketing</td></tr>
            <tr><td><strong>7. Hoạt động giao xe</strong></td><td class="center">10</td><td>Mỗi xe giao không báo cáo -3đ</td><td>Marketing</td></tr>
            <tr><td><strong>8. Đi muộn quá 5 phút</strong></td><td class="center">10</td><td>2 lần đầu nhắc nhở, từ lần 3 trừ 2đ/lần</td><td>BP HCNS</td></tr>
            <tr><td><strong>9. Nghỉ quá quy định (1 lần/tháng)</strong></td><td class="center">5</td><td>Mỗi ngày vượt -2đ; quá 3 ngày hạ 1 hạng</td><td>BP HCNS</td></tr>
            <tr><td><strong>10. Công việc tập thể</strong></td><td class="center">5</td><td>Tham gia hoạt động tập thể &amp; hỗ trợ đồng nghiệp</td><td>PKD - TCN</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  `, 780);
}

function openKpiEditById(kpiId) {
  const r = state.kpiMap[kpiId];
  if (r) openKpiEditModal(r);
}

function openKpiEditModal(r) {
  const kpiFields = [
    ["c1_sales", "1. Doanh số HĐ mới >=10tr (Tối đa 30)", 30],
    ["c2_care", "2. Chăm sóc KH định kỳ (Tối đa 5)", 5],
    ["c3_info", "3. Khai thác thông tin KH (Tối đa 10)", 10],
    ["c4_hot", "4. Báo cáo KH ấm hot (Tối đa 5)", 5],
    ["c5_mkt_daily", "5. Báo cáo MKT hàng ngày (Tối đa 10)", 10],
    ["c6_mkt_system", "6. Hoạt động MKT FB/Zalo/YT (Tối đa 10)", 10],
    ["c7_delivery", "7. Hoạt động giao xe (Tối đa 10)", 10],
    ["c8_late", "8. Đi muộn quá 5 phút (Tối đa 10)", 10],
    ["c9_absence", "9. Nghỉ quá quy định (Tối đa 5)", 5],
    ["c10_teamwork", "10. Công việc tập thể (Tối đa 5)", 5],
  ];
  const deptChoices = [...new Set([...getAllDepartments(), r.department].filter(Boolean))];

  openModal(`Sửa & Chấm điểm KPI — ${fmtMonthLabel(r.month)}`, `
    <form id="kpi-edit-form">
      <div class="form-grid" style="margin-bottom:14px;padding:12px 14px;background:#f8fafc;border:1px solid var(--border);border-radius:10px">
        <div class="form-field">
          <label>Họ và tên nhân viên *</label>
          <input class="text-input" name="employee_name" value="${esc(r.employee_name)}" required/>
        </div>
        <div class="form-field">
          <label>Chi nhánh / Phòng ban *</label>
          <input class="text-input" name="department" list="kpi-edit-dept-list" value="${esc(r.department)}" required/>
          <datalist id="kpi-edit-dept-list">
            ${deptChoices.map((d) => `<option value="${esc(d)}"></option>`).join("")}
          </datalist>
        </div>
        <div class="form-field full" style="flex-direction:row;align-items:center;gap:18px;flex-wrap:wrap;padding-top:2px">
          <label style="display:flex;align-items:center;gap:6px;cursor:pointer;font-weight:500">
            <input type="checkbox" name="sync_employee_profile" checked/> Cập nhật cả Hồ sơ nhân sự
          </label>
          <label style="display:flex;align-items:center;gap:6px;cursor:pointer;font-weight:500">
            <input type="checkbox" name="unranked" ${r.unranked ? "checked" : ""}/> Chưa xếp loại
          </label>
          <label style="display:flex;align-items:center;gap:6px;cursor:pointer;font-weight:500">
            <input type="checkbox" name="over_3_absences" ${r.over_3_absences ? "checked" : ""}/> Nghỉ quá 3 ngày (trừ 1 hạng)
          </label>
        </div>
      </div>

      <div class="form-grid">
        ${kpiFields.map(([k, lbl, max]) => {
          const val = Number(r[k] || 0);
          const pct = Math.round((Math.min(max, Math.max(0, val)) / max) * 1000) / 10;
          return `
          <div class="form-field">
            <label>${esc(lbl)}</label>
            <div class="score-control">
              <input type="range" min="0" max="${max}" step="0.5" value="${val}" data-kpi-range="${k}" class="score-range" style="--pct:${pct}%"/>
              <input type="number" step="any" min="0" max="${max}" class="text-input score-num-input" name="${k}" value="${r[k] ?? 0}"/>
            </div>
          </div>`;
        }).join("")}

        <div class="form-field full"><label>Nhận xét</label><input class="text-input" name="comment" value="${esc(r.comment || "")}"/></div>
      </div>
      <div style="margin-top:14px;padding:10px 14px;background:var(--accent-soft);border:1px solid #c7d2fe;border-radius:8px;display:flex;justify-content:space-between;align-items:center;font-size:14px">
        <div>Tổng điểm dự kiến: <strong id="kpi-preview-total" style="font-size:16px">${fmtScore(r.total_score)}</strong> / 100</div>
        <div>Xếp loại: <strong id="kpi-preview-grade" style="font-size:16px">${esc(r.grade)}</strong></div>
      </div>
      <div class="form-actions" style="justify-content:space-between">
        <button type="button" class="btn btn-danger" onclick="deleteKpiRecord(${r.id}, true)">
          <span class="btn-icon">${icon("trash")}</span>
          <span>Xóa khỏi bảng KPI</span>
        </button>
        <div style="display:flex;gap:10px">
          <button type="button" class="btn" onclick="closeModal()">Hủy</button>
          <button type="submit" class="btn btn-primary">Lưu thay đổi</button>
        </div>
      </div>
    </form>
  `, 780);

  const form = document.getElementById("kpi-edit-form");
  function updatePreview() {
    const fd = new FormData(form);
    if (fd.get("unranked")) {
      document.getElementById("kpi-preview-total").textContent = "0";
      document.getElementById("kpi-preview-grade").textContent = "D (Chưa XL)";
      return;
    }
    const keys = ["c1_sales","c2_care","c3_info","c4_hot","c5_mkt_daily","c6_mkt_system","c7_delivery","c8_late","c9_absence","c10_teamwork"];
    const sum = keys.reduce((acc, k) => acc + Number(fd.get(k) || 0), 0);
    let g = sum >= 85 ? "A" : sum >= 75 ? "B" : sum >= 60 ? "C" : "D";
    if (fd.get("over_3_absences")) g = { A: "B", B: "C", C: "D", D: "D" }[g];
    document.getElementById("kpi-preview-total").textContent = fmtScore(sum);
    document.getElementById("kpi-preview-grade").textContent = g;
  }
  const syncKpiSliderEvent = (ev) => {
    const tgt = ev.target;
    const setPct = (el) => {
      const m = parseFloat(el.max || "100") || 100;
      const v = Math.min(m, Math.max(0, parseFloat(el.value) || 0));
      el.style.setProperty("--pct", `${Math.round((v / m) * 1000) / 10}%`);
    };
    if (tgt.dataset && tgt.dataset.kpiRange) {
      setPct(tgt);
      const numInp = form.querySelector(`input[name="${tgt.dataset.kpiRange}"]`);
      if (numInp) numInp.value = tgt.value;
    } else if (tgt.name && /^c\d+_/.test(tgt.name)) {
      const rangeInp = form.querySelector(`input[data-kpi-range="${tgt.name}"]`);
      if (rangeInp) {
        const v = parseFloat(tgt.value);
        const maxV = parseFloat(rangeInp.max || "100");
        rangeInp.value = Number.isNaN(v) ? 0 : Math.min(maxV, Math.max(0, v));
        setPct(rangeInp);
      }
    }
    updatePreview();
  };
  form.addEventListener("input", syncKpiSliderEvent);
  form.addEventListener("change", syncKpiSliderEvent);

  form.onsubmit = async (ev) => {
    ev.preventDefault();
    const fd = new FormData(form);
    const body = {
      month: r.month,
      employee_id: r.employee_id,
      employee_name: String(fd.get("employee_name") || "").trim(),
      department: String(fd.get("department") || "").trim(),
      sync_employee_profile: !!fd.get("sync_employee_profile"),
      c1_sales: Number(fd.get("c1_sales") || 0),
      c2_care: Number(fd.get("c2_care") || 0),
      c3_info: Number(fd.get("c3_info") || 0),
      c4_hot: Number(fd.get("c4_hot") || 0),
      c5_mkt_daily: Number(fd.get("c5_mkt_daily") || 0),
      c6_mkt_system: Number(fd.get("c6_mkt_system") || 0),
      c7_delivery: Number(fd.get("c7_delivery") || 0),
      c8_late: Number(fd.get("c8_late") || 0),
      c9_absence: Number(fd.get("c9_absence") || 0),
      c10_teamwork: Number(fd.get("c10_teamwork") || 0),
      unranked: fd.get("unranked") ? 1 : 0,
      over_3_absences: fd.get("over_3_absences") ? 1 : 0,
      comment: fd.get("comment") || "",
    };
    const res = await api("/api/kpi", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    toast(`Đã lưu KPI ${res.employee_name}: ${res.total_score} điểm — Hạng ${res.grade}`, "success");
    closeModal();
    await refreshGlobalState();
    renderKpi();
  };
}

async function deleteKpiRecord(kpiId, fromModal = false) {
  const rec = state.kpiMap[kpiId];
  const label = rec ? `${rec.employee_name} (${rec.department}) khỏi kỳ ${fmtMonthLabel(rec.month)}` : `dòng KPI #${kpiId}`;
  if (!confirm(`Xác nhận xóa ${label}?`)) return;
  try {
    await api(`/api/kpi/${kpiId}`, { method: "DELETE" });
    toast("Đã xóa nhân viên khỏi bảng KPI", "success");
    if (fromModal) closeModal();
    await refreshGlobalState();
    renderKpi();
  } catch (err) {
    toast(`Không thể xóa: ${err.message}`, "error");
  }
}

function openDeleteKpiModal(curMonthCount = 0) {
  const monthLabel = fmtMonthLabel(state.month);
  const deptFilter = state.kpiDeptFilter || "";
  openModal("Xóa dữ liệu KPI", `
    <div style="display:flex;flex-direction:column;gap:12px">
      ${deptFilter ? `
        <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:13px 16px;border:1px solid #e2e8f0;border-radius:12px;background:#fff">
          <div style="font-size:15px;font-weight:600;color:#0f172a">Chi nhánh ${esc(deptFilter)} (${esc(monthLabel)})</div>
          <button type="button" class="btn btn-sm btn-danger" id="btn-del-kpi-dept">Xóa</button>
        </div>
      ` : ""}

      <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:13px 16px;border:1px solid #e2e8f0;border-radius:12px;background:#fff">
        <div style="font-size:15px;font-weight:600;color:#0f172a">Toàn bộ ${esc(monthLabel)}</div>
        <button type="button" class="btn btn-sm btn-danger" id="btn-del-kpi-month">Xóa kỳ này</button>
      </div>

      <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:13px 16px;border:1px solid #fecaca;border-radius:12px;background:#fef2f2">
        <div style="font-size:15px;font-weight:600;color:#991b1b">Tất cả các tháng</div>
        <button type="button" class="btn btn-sm btn-danger" id="btn-del-kpi-all">Xóa tất cả</button>
      </div>

      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Đóng</button>
      </div>
    </div>
  `, 520);

  const deptBtn = document.getElementById("btn-del-kpi-dept");
  if (deptBtn) {
    deptBtn.onclick = async () => {
      if (!confirm(`Xác nhận xóa tất cả KPI của ${deptFilter} trong ${monthLabel}?`)) return;
      const res = await api(`/api/kpi?month=${encodeURIComponent(state.month)}&department=${encodeURIComponent(deptFilter)}`, { method: "DELETE" });
      toast(`Đã xóa ${res.deleted} dòng KPI của ${deptFilter}`, "success");
      closeModal();
      await refreshGlobalState();
      renderKpi();
    };
  }
  document.getElementById("btn-del-kpi-month").onclick = async () => {
    if (!confirm(`Xác nhận xóa toàn bộ dữ liệu KPI của ${monthLabel}?`)) return;
    const res = await api(`/api/kpi?month=${encodeURIComponent(state.month)}`, { method: "DELETE" });
    toast(`Đã xóa ${res.deleted} dòng KPI của ${monthLabel}`, "success");
    closeModal();
    await refreshGlobalState();
    renderKpi();
  };
  document.getElementById("btn-del-kpi-all").onclick = async () => {
    if (!confirm("Xác nhận XÓA TOÀN BỘ dữ liệu KPI của tất cả các tháng? Hành động này không thể hoàn tác.")) return;
    const res = await api("/api/kpi?all_months=true", { method: "DELETE" });
    toast(`Đã xóa sạch ${res.deleted} dòng KPI`, "success");
    closeModal();
    await refreshGlobalState();
    renderKpi();
  };
}

function openAddKpiEmployeeModal() {
  const activeEmps = (state.employees || []).filter((e) => e.status !== "Đã nghỉ việc");
  const defaultMode = activeEmps.length > 0 ? "existing" : "new";
  const deptChoices = [...new Set([...getAllDepartments(), ...BRANCHES].filter(Boolean))];

  openModal(`Thêm nhân viên vào KPI ${fmtMonthLabel(state.month)}`, `
    <div style="display:flex;flex-direction:column;gap:14px">
      <div class="auth-tabs" style="margin-bottom:2px">
        <button type="button" class="auth-tab-btn ${defaultMode === "existing" ? "active" : ""}" id="kpi-add-tab-existing">Chọn NV có sẵn (${activeEmps.length})</button>
        <button type="button" class="auth-tab-btn ${defaultMode === "new" ? "active" : ""}" id="kpi-add-tab-new">Tạo nhân viên mới</button>
      </div>

      <form id="add-kpi-existing-form" class="${defaultMode === "existing" ? "" : "hidden"}" style="display:flex;flex-direction:column;gap:12px">
        ${activeEmps.length > 0 ? `
          <div class="form-field">
            <label>Chọn nhân viên *</label>
            <select class="select-input" name="employee_id" id="kpi-add-emp-select">
              ${activeEmps.map((e) => `<option value="${e.id}" data-dept="${esc(e.department)}">${esc(e.full_name)} — ${esc(e.department)}</option>`).join("")}
            </select>
          </div>
          <div class="form-field">
            <label>Chi nhánh / Phòng ban trong bảng KPI</label>
            <input class="text-input" name="department" id="kpi-add-emp-dept" list="kpi-add-dept-list" value="${esc(activeEmps[0].department || "")}" placeholder="Nhập hoặc chọn chi nhánh..."/>
          </div>
        ` : `<div style="padding:12px 14px;background:#f8fafc;border:1px solid var(--border);border-radius:10px;font-size:14px;color:#475569">Chưa có nhân viên nào trong hồ sơ. Chuyển sang tab <strong>Tạo nhân viên mới</strong> để thêm ngay.</div>`}
        <div class="form-actions">
          <button type="button" class="btn" onclick="closeModal()">Hủy</button>
          <button type="submit" class="btn btn-primary" ${activeEmps.length === 0 ? "disabled" : ""}>Thêm vào bảng KPI</button>
        </div>
      </form>

      <form id="add-kpi-new-form" class="${defaultMode === "new" ? "" : "hidden"}" style="display:flex;flex-direction:column;gap:12px">
        <div class="form-field">
          <label>Họ và tên nhân viên *</label>
          <input class="text-input" name="full_name" required placeholder="VD: Nguyễn Văn Minh"/>
        </div>
        <div class="form-field">
          <label>Chi nhánh / Phòng ban *</label>
          <input class="text-input" name="department" list="kpi-add-dept-list" required value="${esc(state.kpiDeptFilter || deptChoices[0] || "Phòng Kinh doanh")}" placeholder="Chọn hoặc nhập tên chi nhánh..."/>
        </div>
        <div class="form-field">
          <label>Chức vụ</label>
          <input class="text-input" name="position" value="Nhân viên Kinh doanh" placeholder="VD: Nhân viên Kinh doanh"/>
        </div>
        <div class="form-actions">
          <button type="button" class="btn" onclick="closeModal()">Hủy</button>
          <button type="submit" class="btn btn-primary">Tạo &amp; Thêm vào KPI</button>
        </div>
      </form>

      <datalist id="kpi-add-dept-list">
        ${deptChoices.map((d) => `<option value="${esc(d)}"></option>`).join("")}
      </datalist>
    </div>
  `, 520);

  const tabEx = document.getElementById("kpi-add-tab-existing");
  const tabNew = document.getElementById("kpi-add-tab-new");
  const formEx = document.getElementById("add-kpi-existing-form");
  const formNew = document.getElementById("add-kpi-new-form");

  tabEx.onclick = () => {
    tabEx.classList.add("active");
    tabNew.classList.remove("active");
    formEx.classList.remove("hidden");
    formNew.classList.add("hidden");
  };
  tabNew.onclick = () => {
    tabNew.classList.add("active");
    tabEx.classList.remove("active");
    formNew.classList.remove("hidden");
    formEx.classList.add("hidden");
  };

  const empSel = document.getElementById("kpi-add-emp-select");
  const deptInp = document.getElementById("kpi-add-emp-dept");
  if (empSel && deptInp) {
    empSel.onchange = () => {
      const opt = empSel.options[empSel.selectedIndex];
      if (opt && opt.dataset.dept) deptInp.value = opt.dataset.dept;
    };
  }

  formEx.onsubmit = async (ev) => {
    ev.preventDefault();
    const fd = new FormData(formEx);
    await api("/api/kpi/add-employee", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        month: state.month,
        employee_id: Number(fd.get("employee_id")),
        department: String(fd.get("department") || "").trim() || null,
      }),
    });
    toast("Đã thêm nhân viên vào bảng KPI", "success");
    closeModal();
    await refreshGlobalState();
    renderKpi();
  };

  formNew.onsubmit = async (ev) => {
    ev.preventDefault();
    const fd = new FormData(formNew);
    const res = await api("/api/kpi/add-employee", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        month: state.month,
        full_name: String(fd.get("full_name") || "").trim(),
        department: String(fd.get("department") || "").trim(),
        position: String(fd.get("position") || "").trim() || "Nhân viên Kinh doanh",
      }),
    });
    toast(`Đã tạo và thêm ${res.employee_name} vào bảng KPI`, "success");
    closeModal();
    await refreshGlobalState();
    renderKpi();
  };
}

function formatFileSizeBytes(bytes) {
  const n = Number(bytes || 0);
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(2)} MB`;
}

const KPI_CRITERIA_META = [
  { key: "c1_sales", short: "1. Doanh số (30đ)", max: 30, name: "Doanh số - Số HĐ ký mới trong tháng, cọc ít nhất 10 triệu", method: "Mỗi chỉ tiêu không hoàn thành trừ theo tỷ lệ 30 điểm / tổng chỉ tiêu", evaluator: "PKD - Data CRM" },
  { key: "c2_care", short: "2. Chăm sóc KH (5đ)", max: 5, name: "Chăm sóc KH - Đảm bảo liên hệ chăm sóc KH định kỳ đầy đủ theo định hướng của công ty", method: "KH đừng quên cuối mỗi tuần được đưa về 0, mỗi tuần còn KH đừng quên - 1 điểm", evaluator: "PKD - Data CRM" },
  { key: "c3_info", short: "3. Khai thác TT (10đ)", max: 10, name: "Khai thác thông tin - Số lượng thông tin KH quan tâm sản phẩm khai thác được trong tháng", method: "Tính điểm theo số thông tin đưa về/30, tối đa 10 điểm", evaluator: "PKD - Data CRM" },
  { key: "c4_hot", short: "4. Báo cáo KH nóng (5đ)", max: 5, name: "Báo cáo KH ấm hot - cập nhật đầy đủ nội dung tình huống trước khi vào giai đoạn chốt", method: "Mỗi TH ko báo cáo trừ 2 điểm, quá 3 TH trừ về 0", evaluator: "PKD - Data CRM" },
  { key: "c5_mkt_daily", short: "5. BC MKT ngày (10đ)", max: 10, name: "Báo cáo - Đảm bảo việc báo cáo tình trạng quảng cáo hàng ngày", method: "1 ngày không báo cáo đúng giờ, chính xác - 1 điểm", evaluator: "Marketing - BC MKT hàng ngày" },
  { key: "c6_mkt_system", short: "6. MKT hệ thống (10đ)", max: 10, name: "Hoạt động MKT hệ thống - Xây dựng các nền tảng bán hàng facebook, zalo, youtube", method: "Mỗi kênh bán hàng không đạt tiêu chí - 3 điểm", evaluator: "Marketing - BC hoạt động MKT" },
  { key: "c7_delivery", short: "7. Giao xe (10đ)", max: 10, name: "Hoạt động giao xe - Thực hiện & báo cáo đầy đủ quy trình giao xe (FB, Zalo, Google Maps)", method: "Mỗi xe giao không làm báo cáo - 3 điểm", evaluator: "Marketing - BC giao xe" },
  { key: "c8_late", short: "8. Đi muộn (10đ)", max: 10, name: "Đi muộn quá 5 phút: Hai lần đầu nhắc nhở. Từ lần 3 mỗi lần trừ 2 điểm.", method: "Dựa vào thông tin chấm công của HCNS", evaluator: "BP HCNS" },
  { key: "c9_absence", short: "9. Nghỉ phép (5đ)", max: 5, name: "Nghỉ quá số ngày quy định (1 lần/1 tháng). Mỗi ngày trừ 2 điểm. Quá 3 ngày trừ 1 hạng.", method: "Dựa vào thông tin chấm công của HCNS", evaluator: "BP HCNS" },
  { key: "c10_teamwork", short: "10. Tập thể (5đ)", max: 5, name: "Tham gia các công việc tập thể của Công ty", method: "Dựa trên các hoạt động tập thể & hỗ trợ đồng nghiệp", evaluator: "PKD - Đánh giá của TCN" },
];

function computeKpiGradeLocal(total, over3 = false) {
  let g = total >= 85 ? "A" : total >= 75 ? "B" : total >= 60 ? "C" : "D";
  if (over3) g = { A: "B", B: "C", C: "D", D: "D" }[g];
  return g;
}

function parseKpiScoreVal(val) {
  if (val === null || val === undefined) return null;
  if (typeof val === "number" && !Number.isNaN(val)) return val;
  const s = String(val).trim();
  if (!s) return null;
  const low = s.toLowerCase();
  if (["chưa xếp loại", "chua xep loai", "chưa xl", "chua xl", "n/a", "-", "—"].includes(low)) return null;
  const cleaned = s.replace(/\s*(?:điểm|diem|đ|d)\s*$/i, "").trim();
  const num = Number(cleaned.replace(",", "."));
  return Number.isNaN(num) ? null : num;
}

function yearFromMonthStr(mStr) {
  const m = String(mStr || "").trim().match(/^(20\d{2})-/);
  return m ? Number(m[1]) : null;
}

function extractKpiMonthFromText(raw, fallbackYear = null) {
  if (raw === null || raw === undefined) return "";
  const s = String(raw).trim();
  if (!s) return "";
  if (/^\d{5}(?:\.0+)?$/.test(s)) {
    const serial = Math.trunc(Number(s));
    if (serial >= 15000 && serial <= 70000) {
      const dt = new Date(Date.UTC(1899, 11, 30 + serial));
      return dt.toISOString().slice(0, 7);
    }
  }
  // "THÁNG 12 NĂM 2026"
  let m = s.match(/TH[AÁ]NG\s*0?(\d{1,2})\s*(?:N[AĂ]M|NAM)\s*(20\d{2})/i);
  if (m) {
    const mo = Number(m[1]);
    if (mo >= 1 && mo <= 12) return `${m[2]}-${String(mo).padStart(2, "0")}`;
  }
  // "THÁNG 12/2026", "T12/2026", "T12.2026", "THANG 12-2026"
  m = s.match(/(?:TH[AÁ]NG|THANG|\bT)\s*0?(\d{1,2})\s*[-/._\s]+\s*(20\d{2})\b/i);
  if (m) {
    const mo = Number(m[1]);
    if (mo >= 1 && mo <= 12) return `${m[2]}-${String(mo).padStart(2, "0")}`;
  }
  // ISO "2026-12", "2026/12", "2026.12"
  m = s.match(/\b(20\d{2})[-/.](0?[1-9]|1[0-2])\b/);
  if (m) return `${m[1]}-${String(Number(m[2])).padStart(2, "0")}`;

  // "12/2026", "12-2026", "12.2026"
  m = s.match(/\b(0?[1-9]|1[0-2])[-/.](20\d{2})\b/);
  if (m) return `${m[2]}-${String(Number(m[1])).padStart(2, "0")}`;

  // 2-digit year "T12/26", "THÁNG 12/26", "T12.26"
  m = s.match(/(?:TH[AÁ]NG|THANG|\bT)\s*0?(\d{1,2})\s*[-/._]\s*(\d{2})\b/i);
  if (m) {
    const mo = Number(m[1]);
    const yr2 = Number(m[2]);
    if (mo >= 1 && mo <= 12 && yr2 >= 20 && yr2 <= 49) return `20${String(yr2).padStart(2, "0")}-${String(mo).padStart(2, "0")}`;
  }

  // Year-less Vietnamese month: "Tháng 10", "Thang 9", "T10", "T09", "KPI T11"
  if (fallbackYear && fallbackYear >= 2000 && fallbackYear <= 2100) {
    m = s.match(/(?:TH[AÁ]NG|THANG)\s*0?(\d{1,2})\b/i);
    if (m) {
      const mo = Number(m[1]);
      if (mo >= 1 && mo <= 12) return `${fallbackYear}-${String(mo).padStart(2, "0")}`;
    }
    m = s.match(/(?:^|[\s_\-/])T\s*0?(\d{1,2})(?:$|[\s_\-/])/i);
    if (m) {
      const mo = Number(m[1]);
      if (mo >= 1 && mo <= 12) return `${fallbackYear}-${String(mo).padStart(2, "0")}`;
    }
  }
  return "";
}

function sheetToAoaWithMerges(ws) {
  const aoa = XLSX.utils.sheet_to_json(ws, { header: 1, defval: "", raw: false });
  const merges = ws["!merges"] || [];
  if (!merges.length || !ws["!ref"]) return aoa;
  const range = XLSX.utils.decode_range(ws["!ref"]);
  const baseR = range.s.r || 0;
  const baseC = range.s.c || 0;
  for (const m of merges) {
    const r1 = m.s.r - baseR;
    const c1 = m.s.c - baseC;
    const r2 = m.e.r - baseR;
    const c2 = m.e.c - baseC;
    if (r1 < 0 || c1 < 0 || r1 >= aoa.length) continue;
    const topVal = String((aoa[r1] && aoa[r1][c1]) ?? "").trim();
    if (!topVal) continue;
    // Skip giant full-width title banner merges starting at col 0..1 spanning >= 6 cols
    if (c1 <= 1 && (c2 - c1) >= 5) continue;
    if (r1 === r2 && c1 >= 2 && c2 > c1) {
      const row = aoa[r1];
      while (row.length <= c2) row.push("");
      for (let cc = c1 + 1; cc <= c2; cc++) {
        if (!String(row[cc] ?? "").trim()) row[cc] = topVal;
      }
    } else if (c1 === c2 && c1 <= 4 && (r2 - r1) <= 3) {
      for (let rr = r1 + 1; rr <= Math.min(r2, aoa.length - 1); rr++) {
        const row = aoa[rr];
        while (row.length <= c1) row.push("");
        if (!String(row[c1] ?? "").trim()) row[c1] = topVal;
      }
    }
  }
  return aoa;
}

const KPI_BLOCK_TITLE_EXCLUDES = [
  "chuyen_mon", "tuan_thu", "thuc_hien_ne_nep", "ne_nep_quy_dinh",
  "tieu_chi", "cach_thuc", "bo_phan_danh_gia", "phan_loai_danh_gia", "can_cu_xet_thuong",
];

function detectKpiBlockTitle(row, fallbackYear = null) {
  if (!Array.isArray(row) || !row.length) return { isTitle: false, month: "" };
  const nonEmpty = row.map((c) => String(c ?? "").trim()).filter(Boolean);
  if (!nonEmpty.length || nonEmpty.length > 4) return { isTitle: false, month: "" };

  for (let k = 0; k < Math.min(row.length, 12); k++) {
    const txt = String(row[k] ?? "").trim();
    if (!txt) continue;
    const norm = normalizeSpreadsheetHeader(txt);
    if (KPI_BLOCK_TITLE_EXCLUDES.some((ex) => norm.includes(ex))) continue;
    const hasKpiWord = norm.includes("kpi") || norm.includes("bang_xep_hang") || norm.includes("bang_danh_gia") || norm.includes("xep_hang_kpi");
    const mStr = extractKpiMonthFromText(txt, fallbackYear);
    if (hasKpiWord) return { isTitle: true, month: mStr };
    if (mStr && nonEmpty.length <= 2 && txt.length <= 45 && /^(?:k[yỳ]\s+)?(?:th[aá]ng|thang|t)\s*\d{1,2}\b/i.test(txt)) {
      return { isTitle: true, month: mStr };
    }
  }
  return { isTitle: false, month: "" };
}

function rowCriterionLabel(row, limit = 4) {
  if (!Array.isArray(row)) return "";
  for (let k = 0; k < Math.min(row.length, Math.max(limit, 2)); k++) {
    const s = String(row[k] ?? "").trim();
    if (!s) continue;
    if (/^(?:\d+(?:\.\d+)*|[ivx]+|[a-z])\.?$/i.test(s)) continue;
    return s;
  }
  return "";
}

function classifyMatrixRow(row, colStart = 4) {
  if (!Array.isArray(row)) return null;
  for (let k = 0; k < Math.min(row.length, Math.max(colStart, 5)); k++) {
    const nk = normalizeSpreadsheetHeader(row[k]);
    if (["tieu_chi_danh_gia", "tieu_chi", "diem_toi_da", "cach_thuc_danh_gia"].includes(nk)) return "_header";
  }
  const label = rowCriterionLabel(row, Math.max(colStart, 3));
  if (!label) return null;
  const nRaw = normalizeSpreadsheetHeader(label);
  const n = nRaw.replace(/^(?:[0-9]+_)+/, "").replace(/^_+|_+$/g, "");

  if (n.includes("chuyen_mon") && (n.includes("danh_gia") || n.includes("kinh_doanh"))) return "_group_biz";
  if ((n.includes("tuan_thu") || n.includes("chinh_sach")) && n.includes("mkt")) return "_group_mkt";
  if ((n.includes("ne_nep") || n.includes("quy_dinh")) && (n.includes("thuc_hien") || n.includes("danh_gia") || n.includes("cong_ty")) && !n.includes("nghi")) return "_group_disc";

  if (n.startsWith("doanh_so") || n.startsWith("doanh_thu") || n.includes("so_hd_ky_moi")) return "c1_sales";
  if (n.startsWith("cham_soc_kh") || n.startsWith("cham_soc_khach") || n === "cskh") return "c2_care";
  if (n.startsWith("khai_thac_thong_tin") || n.startsWith("khai_thac_tt") || n.includes("so_luong_thong_tin")) return "c3_info";
  if (n.startsWith("bao_cao_kh_am") || n.includes("kh_am_hot") || n.includes("kh_nong") || n.includes("khach_nong") || n.includes("bao_cao_kh_nong")) return "c4_hot";
  if (n.startsWith("bao_cao_dam_bao") || n.startsWith("bao_cao_mkt") || n.startsWith("bc_mkt") || n.includes("mkt_hang_ngay") || n.includes("mkt_ngay") || n.includes("tinh_trang_quang_cao")) return "c5_mkt_daily";
  if (n.includes("mkt_he_thong") || n.includes("nen_tang_ban_hang") || n.includes("mkt_fb")) return "c6_mkt_system";
  if (n.includes("giao_xe")) return "c7_delivery";
  if (n.startsWith("di_muon") || n.includes("di_muon_qua")) return "c8_late";
  if ((n.startsWith("nghi_qua") || n.startsWith("nghi_phep") || n.includes("nghi_qua_so_ngay") || n.includes("so_ngay_nghi")) && !n.includes("xep_loai_cuoi")) return "c9_absence";
  if (n.includes("cong_viec_tap_the") || n.includes("hoat_dong_tap_the") || n.startsWith("tap_the")) return "c10_teamwork";

  if (["tong_diem", "tong_kpi", "tong_cong", "tong_so_diem"].includes(n) || n.startsWith("tong_diem")) return "_total";
  if (["phan_loai", "xep_loai", "phan_loai_kpi", "xep_loai_kpi", "hang"].includes(n)) return "_grade";
  if (["nhan_xet", "ghi_chu", "danh_gia_chung"].includes(n) || n.startsWith("nhan_xet")) return "_comment";
  return null;
}

function detectMatrixColStart(headerRows, dataRows) {
  for (const r of headerRows) {
    for (let ci = 0; ci < Math.min(r.length, 9); ci++) {
      const nk = normalizeSpreadsheetHeader(r[ci]);
      if (["diem_toi_da", "toi_da", "max_score", "diem_chuan", "diem_max", "max", "trong_so"].includes(nk) || nk.startsWith("diem_toi_da")) {
        return ci + 1;
      }
    }
  }
  let lastMeta = -1;
  for (const r of headerRows) {
    for (let ci = 0; ci < Math.min(r.length, 8); ci++) {
      const nk = normalizeSpreadsheetHeader(r[ci]);
      if (["stt", "tt", "tieu_chi_danh_gia", "tieu_chi", "cach_thuc_danh_gia", "cach_thuc", "bo_phan_danh_gia", "bo_phan"].includes(nk)) {
        lastMeta = Math.max(lastMeta, ci);
      }
    }
  }
  if (lastMeta >= 0) return lastMeta + 1;
  for (const r of dataRows.slice(0, 4)) {
    const nums = [];
    for (let ci = 1; ci < Math.min(r.length, 10); ci++) {
      if (parseKpiScoreVal(r[ci]) !== null) nums.push(ci);
    }
    if (nums.length >= 2) return nums[1];
  }
  return 4;
}

const NON_EMP_COL_HEADERS = new Set([
  "tong", "tong_cong", "trung_binh", "tb", "diem_tb", "ghi_chu", "note", "notes",
  "avg", "average", "total", "stt", "tt", "tieu_chi", "diem_toi_da", "toi_da",
]);
const ROLE_ROW_KW = new Set(["nvkd", "nhan_vien", "nhan_vien_kinh_doanh", "sale", "sales", "hotline", "truong_nhom", "quan_ly", "tcn", "ql"]);

function matchKpiFlatColumn(normKey) {
  if (!normKey) return null;
  if (["ho_va_ten", "ho_ten", "ten_nhan_vien", "ten_nv", "nhan_vien", "ho_ten_nv", "employee_name", "full_name", "ten"].includes(normKey) || normKey.includes("ho_va_ten") || normKey.includes("ho_ten") || normKey.includes("ten_nhan_vien")) return "employee_name";
  if (["phong_ban", "chi_nhanh", "bo_phan", "phong_ban_chi_nhanh", "chi_nhanh_phong_ban", "department", "branch"].includes(normKey) || normKey.includes("phong_ban") || normKey.includes("chi_nhanh")) return "department";
  if (["thang", "ky", "ky_danh_gia", "thang_danh_gia", "month", "period"].includes(normKey) || normKey.startsWith("thang_") || normKey.startsWith("ky_danh_gia")) return "month";
  if (["c1_sales", "c1", "doanh_so", "doanh_thu"].includes(normKey) || normKey.includes("doanh_so")) return "c1_sales";
  if (["c2_care", "c2", "cskh"].includes(normKey) || normKey.includes("cham_soc")) return "c2_care";
  if (["c3_info", "c3"].includes(normKey) || normKey.includes("khai_thac") || normKey.includes("thong_tin_kh")) return "c3_info";
  if (["c4_hot", "c4"].includes(normKey) || normKey.includes("kh_am") || normKey.includes("kh_hot") || normKey.includes("kh_nong") || normKey.includes("khach_nong") || normKey.includes("bao_cao_kh")) return "c4_hot";
  if (["c5_mkt_daily", "c5"].includes(normKey) || normKey.includes("mkt_ngay") || normKey.includes("mkt_hang_ngay") || normKey.includes("bc_mkt") || normKey.includes("bao_cao_mkt") || normKey.includes("quang_cao")) return "c5_mkt_daily";
  if (["c6_mkt_system", "c6"].includes(normKey) || normKey.includes("mkt_he_thong") || normKey.includes("mkt_fb") || normKey.includes("nen_tang")) return "c6_mkt_system";
  if (["c7_delivery", "c7"].includes(normKey) || normKey.includes("giao_xe")) return "c7_delivery";
  if (["c8_late", "c8"].includes(normKey) || normKey.includes("di_muon")) return "c8_late";
  if (["c9_absence", "c9", "nghi_phep", "ngay_nghi"].includes(normKey) || (normKey.includes("nghi_qua") && !normKey.includes("3")) || normKey.includes("nghi_phep")) return "c9_absence";
  if (["c10_teamwork", "c10"].includes(normKey) || normKey.includes("tap_the") || normKey.includes("teamwork")) return "c10_teamwork";
  if (["chuyen_mon", "chuyen_mon_50", "business_score"].includes(normKey) || normKey.startsWith("chuyen_mon")) return "business_score";
  if (["mkt", "mkt_30", "mkt_score"].includes(normKey)) return "mkt_score";
  if (["ne_nep", "ne_nep_20", "discipline_score"].includes(normKey) || normKey.startsWith("ne_nep")) return "discipline_score";
  if (["tong_diem", "tong_kpi", "diem_kpi", "tong", "total_score", "total"].includes(normKey) || normKey.includes("tong_diem") || normKey.includes("tong_kpi")) return "total_score";
  if (["xep_loai", "phan_loai", "hang", "grade"].includes(normKey) || normKey.includes("xep_loai") || normKey.includes("phan_loai")) return "grade";
  if (["chua_xep_loai", "chua_xl", "unranked"].includes(normKey)) return "unranked";
  if (normKey.includes("nghi_qua_3") || normKey === "over_3_absences") return "over_3_absences";
  if (["nhan_xet", "ghi_chu", "danh_gia", "comment", "notes", "note"].includes(normKey) || normKey.includes("nhan_xet") || normKey.includes("ghi_chu")) return "comment";
  return null;
}

function parseKpiMatrixAoa(rows, defaultMonth, sheetName = "", fallbackYear = null) {
  const records = [];
  const criteriaKeys = KPI_CRITERIA_META.map((c) => c.key);
  let curYear = fallbackYear || yearFromMonthStr(defaultMonth);
  if (!curYear) {
    const ms = extractKpiMonthFromText(sheetName);
    if (ms) curYear = yearFromMonthStr(ms);
  }
  if (!curYear) {
    for (let r = 0; r < Math.min(rows.length, 30) && !curYear; r++) {
      for (let c = 0; c < Math.min((rows[r] || []).length, 6); c++) {
        const mc = extractKpiMonthFromText(rows[r][c]);
        if (mc) { curYear = yearFromMonthStr(mc); break; }
      }
    }
  }
  const sheetMonth = extractKpiMonthFromText(sheetName, curYear);

  let i = 0;
  while (i < rows.length) {
    const row = rows[i] || [];
    const titleInfo = detectKpiBlockTitle(row, curYear);
    let startedFromTableHeader = false;
    let monthStr = "";
    let hdrScanStart = i + 1;

    if (titleInfo.isTitle) {
      if (titleInfo.month) curYear = yearFromMonthStr(titleInfo.month) || curYear;
      monthStr = titleInfo.month || sheetMonth || defaultMonth;
    } else if (classifyMatrixRow(row, 5) === "_header") {
      monthStr = sheetMonth || defaultMonth;
      hdrScanStart = Math.max(0, i - 1);
      startedFromTableHeader = true;
    } else {
      i++;
      continue;
    }

    if (!monthStr) { i++; continue; }

    let firstDataIdx = -1;
    const scanEnd = Math.min(rows.length, i + 11);
    for (let k = i + 1; k < scanEnd; k++) {
      if (detectKpiBlockTitle(rows[k], curYear).isTitle) break;
      const kind = classifyMatrixRow(rows[k], 5);
      if (["_group_biz", "_group_mkt", "_group_disc"].includes(kind) || criteriaKeys.includes(kind)) {
        firstDataIdx = k;
        break;
      }
    }
    if (firstDataIdx < 0) { i++; continue; }

    let hdrStart = hdrScanStart;
    if (startedFromTableHeader && hdrStart < i) {
      const prevKind = classifyMatrixRow(rows[hdrStart], 5);
      if (prevKind !== null || detectKpiBlockTitle(rows[hdrStart], curYear).isTitle) hdrStart = i;
    }

    const headerRows = rows.slice(hdrStart, firstDataIdx);
    const colStart = detectMatrixColStart(headerRows, rows.slice(firstDataIdx, firstDataIdx + 5));

    const candHdrs = headerRows.filter((r) => {
      for (let c = colStart; c < (r || []).length; c++) {
        if (String(r[c] ?? "").trim()) return true;
      }
      return false;
    });
    if (!candHdrs.length) { i = firstDataIdx + 1; continue; }

    let nameRow = candHdrs[candHdrs.length - 1];
    let branchRow = candHdrs.length >= 2 ? candHdrs[candHdrs.length - 2] : [];

    if (candHdrs.length >= 2) {
      const valsLast = [];
      for (let c = colStart; c < nameRow.length; c++) {
        const v = String(nameRow[c] ?? "").trim();
        if (v) valsLast.push(normalizeSpreadsheetHeader(v));
      }
      const roleHits = valsLast.filter((v) => ROLE_ROW_KW.has(v)).length;
      if (valsLast.length && roleHits >= Math.max(2, Math.floor(valsLast.length * 0.6))) {
        nameRow = candHdrs[candHdrs.length - 2];
        branchRow = candHdrs.length >= 3 ? candHdrs[candHdrs.length - 3] : [];
      }
    }

    const empCols = [];
    let currentBranch = "";
    for (let colIdx = colStart; colIdx < nameRow.length; colIdx++) {
      const bVal = String(branchRow[colIdx] ?? "").replace(/\s+/g, " ").trim();
      if (bVal) currentBranch = bVal;
      const empName = String(nameRow[colIdx] ?? "").replace(/\s+/g, " ").trim();
      if (!empName || NON_EMP_COL_HEADERS.has(normalizeSpreadsheetHeader(empName))) continue;
      empCols.push({ colIdx, name: empName, department: currentBranch || "PKD" });
    }

    const matchedRows = {};
    const groupRows = {};
    let totalRow = null;
    let gradeRow = null;
    let commentRow = null;

    let j = firstDataIdx;
    while (j < rows.length) {
      const r = rows[j] || [];
      if (j > firstDataIdx && detectKpiBlockTitle(r, curYear).isTitle) break;
      const kind = classifyMatrixRow(r, colStart);
      if (kind === "_header" && j > firstDataIdx + 1) break;
      if (criteriaKeys.includes(kind) && !matchedRows[kind]) matchedRows[kind] = r;
      else if (["_group_biz", "_group_mkt", "_group_disc"].includes(kind) && !groupRows[kind]) groupRows[kind] = r;
      else if (kind === "_total" && !totalRow) totalRow = r;
      else if (kind === "_grade" && !gradeRow) gradeRow = r;
      else if (kind === "_comment" && !commentRow) commentRow = r;
      j++;
    }

    if (empCols.length && (Object.keys(matchedRows).length > 0 || Object.keys(groupRows).length > 0 || totalRow)) {
      for (const emp of empCols) {
        let unranked = false;
        let emptyCount = 0;
        const scores = {};
        for (const k of criteriaKeys) {
          const rowData = matchedRows[k] || [];
          const raw = String(rowData[emp.colIdx] ?? "").trim();
          const low = raw.toLowerCase();
          if (["chưa xếp loại", "chua xep loai", "chưa xl", "chua xl"].includes(low)) unranked = true;
          if (!raw) emptyCount++;
          const parsed = parseKpiScoreVal(raw);
          scores[k] = parsed === null ? 0 : parsed;
        }

        let biz = Math.round((scores.c1_sales + scores.c2_care + scores.c3_info + scores.c4_hot) * 100) / 100;
        let mkt = Math.round((scores.c5_mkt_daily + scores.c6_mkt_system + scores.c7_delivery) * 100) / 100;
        let disc = Math.round((scores.c8_late + scores.c9_absence + scores.c10_teamwork) * 100) / 100;

        if (biz === 0 && groupRows._group_biz) {
          const gb = parseKpiScoreVal(groupRows._group_biz[emp.colIdx]);
          if (gb !== null) biz = Math.round(gb * 100) / 100;
        }
        if (mkt === 0 && groupRows._group_mkt) {
          const gm = parseKpiScoreVal(groupRows._group_mkt[emp.colIdx]);
          if (gm !== null) mkt = Math.round(gm * 100) / 100;
        }
        if (disc === 0 && groupRows._group_disc) {
          const gd = parseKpiScoreVal(groupRows._group_disc[emp.colIdx]);
          if (gd !== null) disc = Math.round(gd * 100) / 100;
        }

        const calcTotal = Math.round((biz + mkt + disc) * 100) / 100;
        const csvTotal = totalRow ? parseKpiScoreVal(totalRow[emp.colIdx]) : null;
        const csvGrade = gradeRow ? String(gradeRow[emp.colIdx] ?? "").trim().toUpperCase() : "";
        if (csvGrade.includes("CHƯA") || csvGrade.includes("CHUA")) unranked = true;
        const comment = commentRow ? String(commentRow[emp.colIdx] ?? "").trim() : "";

        if (emptyCount === criteriaKeys.length && calcTotal === 0 && (csvTotal === null || csvTotal === 0)) unranked = true;

        const finalTotal = unranked ? 0 : ((csvTotal !== null && (csvTotal > 0 || calcTotal === 0)) ? Math.round(csvTotal * 100) / 100 : calcTotal);

        records.push({
          month: monthStr || defaultMonth,
          employee_name: emp.name,
          department: emp.department,
          ...scores,
          unranked: unranked ? 1 : 0,
          over_3_absences: 0,
          business_score: unranked ? 0 : biz,
          mkt_score: unranked ? 0 : mkt,
          discipline_score: unranked ? 0 : disc,
          total_score: finalTotal,
          grade: unranked ? "D" : (["A", "B", "C", "D"].includes(csvGrade) ? csvGrade : computeKpiGradeLocal(finalTotal)),
          comment,
        });
      }
    }
    i = j;
  }
  return records;
}

function parseKpiFlatAoa(rows, defaultMonth, sheetName = "", fallbackYear = null) {
  if (!Array.isArray(rows) || !rows.length) return [];
  const criteriaKeys = KPI_CRITERIA_META.map((c) => c.key);
  const kpiIndicators = new Set([...criteriaKeys, "total_score", "grade", "business_score", "mkt_score", "discipline_score"]);
  let curYear = fallbackYear || yearFromMonthStr(defaultMonth);

  let headerRowIdx = -1;
  let colMap = {};
  let detectedTitleMonth = extractKpiMonthFromText(sheetName, curYear);
  if (detectedTitleMonth) curYear = yearFromMonthStr(detectedTitleMonth) || curYear;

  const scanLimit = Math.min(rows.length, 20);
  for (let r = 0; r < scanLimit; r++) {
    const row = rows[r] || [];
    const cand = {};
    for (let c = 0; c < row.length; c++) {
      const field = matchKpiFlatColumn(normalizeSpreadsheetHeader(row[c]));
      if (field && cand[field] === undefined) cand[field] = c;
    }
    if (cand.employee_name !== undefined && Object.keys(cand).some((k) => kpiIndicators.has(k))) {
      headerRowIdx = r;
      colMap = cand;
      break;
    }
    if (!detectedTitleMonth) {
      for (let c = 0; c < Math.min(row.length, 6); c++) {
        const mf = extractKpiMonthFromText(row[c], curYear);
        if (mf) { detectedTitleMonth = mf; curYear = yearFromMonthStr(mf) || curYear; break; }
      }
    }
  }
  if (headerRowIdx < 0) return [];

  let activeMonth = detectedTitleMonth || defaultMonth;
  const skipNames = new Set(["tong", "tong_cong", "trung_binh", "ghi_chu", "phan_loai", "xep_loai", "giam_doc", "pho_tong", "ho_va_ten", "ho_ten", "nhan_vien"]);
  const records = [];

  for (let r = headerRowIdx + 1; r < rows.length; r++) {
    const row = rows[r] || [];
    const bInfo = detectKpiBlockTitle(row, curYear);
    if (bInfo.isTitle) {
      if (bInfo.month) { activeMonth = bInfo.month; curYear = yearFromMonthStr(bInfo.month) || curYear; }
      continue;
    }
    const repCand = {};
    for (let c = 0; c < row.length; c++) {
      const field = matchKpiFlatColumn(normalizeSpreadsheetHeader(row[c]));
      if (field && repCand[field] === undefined) repCand[field] = c;
    }
    if (repCand.employee_name !== undefined && Object.keys(repCand).filter((k) => kpiIndicators.has(k)).length >= 2) {
      colMap = repCand;
      continue;
    }

    const empName = String(row[colMap.employee_name] ?? "").replace(/\s+/g, " ").trim();
    if (!empName || skipNames.has(normalizeSpreadsheetHeader(empName))) continue;

    const dept = (colMap.department !== undefined && String(row[colMap.department] ?? "").replace(/\s+/g, " ").trim()) || "Phòng Kinh doanh";
    let rowMonth = activeMonth;
    if (colMap.month !== undefined) {
      const mv = extractKpiMonthFromText(row[colMap.month], curYear);
      if (mv) { rowMonth = mv; curYear = yearFromMonthStr(mv) || curYear; }
    }
    if (!rowMonth) rowMonth = defaultMonth;
    if (!rowMonth) continue;

    let unranked = false;
    if (colMap.unranked !== undefined) {
      const uNorm = normalizeSpreadsheetHeader(row[colMap.unranked]);
      if (["1", "true", "yes", "co", "x", "chua_xep_loai", "chua_xl"].includes(uNorm)) unranked = true;
    }
    let over3 = false;
    if (colMap.over_3_absences !== undefined) {
      const oNorm = normalizeSpreadsheetHeader(row[colMap.over_3_absences]);
      if (["1", "true", "yes", "co", "x"].includes(oNorm)) over3 = true;
    }

    const scores = {};
    let anyCrit = false;
    for (const k of criteriaKeys) {
      if (colMap[k] !== undefined) {
        const raw = String(row[colMap[k]] ?? "").trim();
        const low = raw.toLowerCase();
        if (["chưa xếp loại", "chua xep loai", "chưa xl", "chua xl"].includes(low)) unranked = true;
        const parsed = parseKpiScoreVal(raw);
        if (parsed !== null) anyCrit = true;
        scores[k] = parsed === null ? 0 : parsed;
      } else {
        scores[k] = 0;
      }
    }

    let biz = Math.round((scores.c1_sales + scores.c2_care + scores.c3_info + scores.c4_hot) * 100) / 100;
    let mkt = Math.round((scores.c5_mkt_daily + scores.c6_mkt_system + scores.c7_delivery) * 100) / 100;
    let disc = Math.round((scores.c8_late + scores.c9_absence + scores.c10_teamwork) * 100) / 100;
    if (!anyCrit) {
      if (colMap.business_score !== undefined) { const v = parseKpiScoreVal(row[colMap.business_score]); if (v !== null) { biz = Math.round(v * 100) / 100; anyCrit = true; } }
      if (colMap.mkt_score !== undefined) { const v = parseKpiScoreVal(row[colMap.mkt_score]); if (v !== null) { mkt = Math.round(v * 100) / 100; anyCrit = true; } }
      if (colMap.discipline_score !== undefined) { const v = parseKpiScoreVal(row[colMap.discipline_score]); if (v !== null) { disc = Math.round(v * 100) / 100; anyCrit = true; } }
    }

    let explicitTotal = null;
    if (colMap.total_score !== undefined) {
      const rawTot = String(row[colMap.total_score] ?? "").trim();
      const lowTot = rawTot.toLowerCase();
      if (["chưa xếp loại", "chua xep loai", "chưa xl", "chua xl"].includes(lowTot)) unranked = true;
      explicitTotal = parseKpiScoreVal(rawTot);
    }
    if (!anyCrit && explicitTotal === null) unranked = true;

    const calcTotal = Math.round((biz + mkt + disc) * 100) / 100;
    const finalTotal = unranked ? 0 : ((explicitTotal !== null && (explicitTotal > 0 || calcTotal === 0)) ? Math.round(explicitTotal * 100) / 100 : calcTotal);

    let explicitGrade = "";
    if (colMap.grade !== undefined) {
      const gRaw = String(row[colMap.grade] ?? "").trim().toUpperCase();
      if (["A", "B", "C", "D"].includes(gRaw)) explicitGrade = gRaw;
      else if (gRaw.includes("CHƯA") || gRaw.includes("CHUA")) unranked = true;
    }
    const grade = unranked ? "D" : (explicitGrade || computeKpiGradeLocal(finalTotal, over3));
    const comment = colMap.comment !== undefined ? String(row[colMap.comment] ?? "").trim() : "";

    records.push({
      month: rowMonth,
      employee_name: empName,
      department: dept,
      ...scores,
      unranked: unranked ? 1 : 0,
      over_3_absences: over3 ? 1 : 0,
      business_score: unranked ? 0 : biz,
      mkt_score: unranked ? 0 : mkt,
      discipline_score: unranked ? 0 : disc,
      total_score: unranked ? 0 : finalTotal,
      grade,
      comment,
    });
  }
  return records;
}

function parseKpiSheetAoa(rows, defaultMonth, sheetName = "", fallbackYear = null) {
  const mat = parseKpiMatrixAoa(rows, defaultMonth, sheetName, fallbackYear);
  if (mat.length > 0) return { format: "matrix", records: mat };
  const flat = parseKpiFlatAoa(rows, defaultMonth, sheetName, fallbackYear);
  if (flat.length > 0) return { format: "flat", records: flat };
  return { format: "none", records: [] };
}

async function downloadBinaryFile(url, fallbackName) {
  try {
    const res = await fetch(url, { credentials: "same-origin" });
    if (!res.ok) {
      let msg = `Lỗi tải file (${res.status})`;
      try {
        const j = await res.json();
        if (j && j.detail) msg = j.detail;
      } catch (_) {}
      toast(msg, "error");
      return;
    }
    const blob = await res.blob();
    const cd = res.headers.get("content-disposition") || "";
    const m = cd.match(/filename="([^"]+)"/i);
    const fname = (m && m[1]) || fallbackName;
    const objUrl = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = objUrl;
    a.download = fname;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(objUrl), 2000);
    toast(`Đã tải xuống ${fname}`, "success");
  } catch (err) {
    toast(`Không tải được file: ${err.message}`, "error");
  }
}

async function downloadKpiTemplateXlsx(mode = "flat", monthOverride = "") {
  const m = monthOverride || state.month || "";
  const normMode = mode === "matrix" ? "matrix" : "flat";
  const tag = normMode === "matrix" ? "MaTran" : "Bang";
  await downloadBinaryFile(
    `/api/kpi/template-xlsx?month=${encodeURIComponent(m)}&mode=${encodeURIComponent(normMode)}`,
    `Mau_KPI_${tag}_${m}.xlsx`
  );
}

async function exportKpiXlsx() {
  const m = state.month || "";
  await downloadBinaryFile(
    `/api/kpi/export-xlsx?month=${encodeURIComponent(m)}`,
    `KPI_${m}.xlsx`
  );
}

function openKpiImportModal() {
  let workbookRef = null;
  let currentFile = null;
  let parsedRecords = [];
  let detectedFormats = [];
  ensureXlsxLoaded();

  openModal("Nhập bảng KPI", `
    <div style="display:flex;flex-direction:column;gap:18px">
      <div class="kpi-import-topbar">
        <div class="kpi-month-inline">
          <label for="kpi-import-month">Kỳ KPI</label>
          <input type="month" id="kpi-import-month" value="${esc(state.month)}" class="text-input"/>
        </div>
        <div class="kpi-tpl-group">
          <button type="button" class="btn btn-sm" id="btn-kpi-tpl-flat">
            <span class="btn-icon">${icon("download")}</span>
            <span>Tải mẫu Excel</span>
          </button>
          <button type="button" class="btn btn-sm" id="btn-kpi-tpl-matrix">
            <span>Mẫu ma trận</span>
          </button>
        </div>
      </div>

      <input type="file" id="kpi-import-file" accept=".xlsx,.xls,.xlsm,.ods,.csv,.tsv" style="display:none"/>

      <label class="upload-dropzone" id="kpi-dropzone" for="kpi-import-file">
        <div class="upload-dropzone-icon">${icon("upload")}</div>
        <div class="upload-dropzone-title">Chọn hoặc kéo thả file KPI vào đây</div>
        <div class="upload-dropzone-sub">Hỗ trợ Excel (.xlsx, .xls) và CSV</div>
      </label>

      <div class="upload-file-card hidden" id="kpi-file-card">
        <div class="upload-file-meta">
          <div class="upload-file-badge">${icon("fileText")}</div>
          <div style="min-width:0">
            <div class="upload-file-name" id="kpi-file-name"></div>
            <div class="upload-file-info" id="kpi-file-info"></div>
          </div>
        </div>
        <div class="upload-file-controls">
          <select id="kpi-import-sheet" class="select-input hidden" style="height:38px;font-size:14px;max-width:210px"></select>
          <button type="button" class="btn btn-sm" id="btn-kpi-change-file">Đổi file</button>
        </div>
      </div>

      <div id="kpi-import-preview"></div>

      <div class="form-actions" style="margin-top:4px">
        <button type="button" class="btn" style="height:42px;font-size:15px" onclick="closeModal()">Hủy</button>
        <button type="button" class="btn btn-primary" id="btn-confirm-kpi-import" style="height:42px;font-size:15px;font-weight:600" disabled>Nhập KPI</button>
      </div>
    </div>
  `, 680);

  const modalBox = document.getElementById("modal-box");
  const dropzone = document.getElementById("kpi-dropzone");
  const fileCard = document.getElementById("kpi-file-card");
  const fileNameEl = document.getElementById("kpi-file-name");
  const fileInfoEl = document.getElementById("kpi-file-info");
  const fileInput = document.getElementById("kpi-import-file");
  const monthInput = document.getElementById("kpi-import-month");
  const sheetSelect = document.getElementById("kpi-import-sheet");
  const previewEl = document.getElementById("kpi-import-preview");
  const confirmBtn = document.getElementById("btn-confirm-kpi-import");

  document.getElementById("btn-kpi-tpl-flat").onclick = () => downloadKpiTemplateXlsx("flat", monthInput.value || state.month);
  document.getElementById("btn-kpi-tpl-matrix").onclick = () => downloadKpiTemplateXlsx("matrix", monthInput.value || state.month);
  document.getElementById("btn-kpi-change-file").onclick = () => {
    fileInput.value = "";
    fileInput.click();
  };

  const existingEmpKeys = new Set((state.employees || []).map((e) => stripAccentsKey(e.full_name)));

  let previewMonthFilter = "__ALL__";

  function renderImportPreview() {
    if (parsedRecords.length === 0) return;
    const months = [...new Set(parsedRecords.map((r) => r.month))].sort();
    if (previewMonthFilter !== "__ALL__" && !months.includes(previewMonthFilter)) {
      previewMonthFilter = "__ALL__";
    }
    const shownList = previewMonthFilter === "__ALL__"
      ? parsedRecords
      : parsedRecords.filter((r) => r.month === previewMonthFilter);

    const gradeCount = { A: 0, B: 0, C: 0, D: 0 };
    const newEmpSet = new Set();
    const previewColorMap = {};
    parsedRecords.forEach((r) => {
      getBranchColorClass(r.department, previewColorMap);
      const nk = stripAccentsKey(r.employee_name);
      if (nk && !existingEmpKeys.has(nk)) newEmpSet.add(`${nk}::${stripAccentsKey(r.department)}`);
    });
    shownList.forEach((r) => {
      if (gradeCount[r.grade] !== undefined) gradeCount[r.grade]++;
    });

    const formatLabel = detectedFormats.length > 1
      ? "Dạng bảng & Ma trận"
      : (detectedFormats[0] === "matrix" ? "Ma trận" : "Dạng bảng");

    fileInfoEl.textContent = `${parsedRecords.length} dòng KPI • ${months.length} kỳ (${months.map(fmtMonthLabel).join(", ")}) • ${formatFileSizeBytes(currentFile.size)}`;
    confirmBtn.disabled = false;
    confirmBtn.textContent = `Nhập ${parsedRecords.length} dòng KPI (${months.length} tháng)`;

    const monthPillsHtml = months.length > 1
      ? `
        <div class="kpi-month-strip" style="margin-bottom:10px">
          <button type="button" class="kpi-month-chip ${previewMonthFilter === "__ALL__" ? "active" : ""}" data-pm="__ALL__">Tất cả (${parsedRecords.length})</button>
          ${months.map((m) => {
            const cnt = parsedRecords.filter((r) => r.month === m).length;
            return `<button type="button" class="kpi-month-chip ${previewMonthFilter === m ? "active" : ""}" data-pm="${esc(m)}">${esc(fmtMonthLabel(m))} (${cnt})</button>`;
          }).join("")}
        </div>
      `
      : "";

    const sample = shownList.slice(0, 100);
    previewEl.innerHTML = `
      ${monthPillsHtml}
      <div class="kpi-preview-bar">
        <div class="kpi-preview-title">
          <span>Xem trước (${shownList.length} dòng)</span>
          <span class="kpi-format-badge">${esc(formatLabel)}</span>
          ${newEmpSet.size > 0 ? `<span class="badge badge-amber">+${newEmpSet.size} NV mới</span>` : ""}
        </div>
        <div class="kpi-preview-grades">
          <span class="badge badge-green">A: ${gradeCount.A}</span>
          <span class="badge badge-blue">B: ${gradeCount.B}</span>
          <span class="badge badge-amber">C: ${gradeCount.C}</span>
          <span class="badge badge-red">D: ${gradeCount.D}</span>
        </div>
      </div>
      <div class="kpi-preview-table-wrap">
        <table>
          <thead>
            <tr>
              <th class="col-stt">STT</th>
              <th class="col-name">Nhân viên</th>
              <th class="col-dept">Chi nhánh</th>
              <th class="col-code">Kỳ</th>
              <th class="col-num">Chuyên môn</th>
              <th class="col-num">MKT</th>
              <th class="col-num">Nề nếp</th>
              <th class="col-num">Tổng</th>
              <th class="col-tight">Hạng</th>
            </tr>
          </thead>
          <tbody>
            ${sample.map((r, idx) => {
              const bCls = getBranchColorClass(r.department, previewColorMap);
              return `
              <tr>
                <td class="col-stt">${idx + 1}</td>
                <td class="col-name"><strong>${esc(r.employee_name)}</strong></td>
                <td class="col-dept"><span class="emp-branch-tag ${bCls}">${esc(r.department)}</span></td>
                <td class="col-code">${esc(fmtMonthLabel(r.month))}</td>
                <td class="col-num">${r.unranked ? "—" : fmtScore(r.business_score)}</td>
                <td class="col-num">${r.unranked ? "—" : fmtScore(r.mkt_score)}</td>
                <td class="col-num">${r.unranked ? "—" : fmtScore(r.discipline_score)}</td>
                <td class="col-num"><strong>${r.unranked ? "—" : fmtScore(r.total_score)}</strong></td>
                <td class="col-tight">${gradeBadge(r.grade, r.unranked)}</td>
              </tr>`;
            }).join("")}
          </tbody>
        </table>
      </div>
      ${shownList.length > 100 ? `<div style="font-size:13px;color:#64748b;margin-top:8px">Hiển thị 100 / ${shownList.length} dòng</div>` : ""}
    `;

    previewEl.querySelectorAll("[data-pm]").forEach((btn) => {
      btn.onclick = () => {
        previewMonthFilter = btn.getAttribute("data-pm") || "__ALL__";
        renderImportPreview();
      };
    });
  }

  function parseLoadedWorkbook() {
    if (!workbookRef || !currentFile) return;
    const defaultMonth = monthInput.value || state.month;
    const chosenSheet = sheetSelect.value || "__ALL__";
    const sheetNames = chosenSheet === "__ALL__" ? workbookRef.SheetNames : [chosenSheet];

    // Pre-scan entire workbook for an explicit 4-digit year so year-less tabs ("T10", "Tháng 11") inherit it cleanly
    let wbYear = yearFromMonthStr(defaultMonth);
    for (const sname of workbookRef.SheetNames) {
      const ms = extractKpiMonthFromText(sname);
      if (ms) { wbYear = yearFromMonthStr(ms); break; }
      const ws0 = workbookRef.Sheets[sname];
      if (!ws0) continue;
      const topRows = XLSX.utils.sheet_to_json(ws0, { header: 1, defval: "", raw: false }).slice(0, 6);
      let foundYr = null;
      for (const r of topRows) {
        for (let c = 0; c < Math.min((r || []).length, 6); c++) {
          const mc = extractKpiMonthFromText(r[c]);
          if (mc) { foundYr = yearFromMonthStr(mc); break; }
        }
        if (foundYr) break;
      }
      if (foundYr) { wbYear = foundYr; break; }
    }

    parsedRecords = [];
    detectedFormats = [];
    previewMonthFilter = "__ALL__";
    for (const sname of sheetNames) {
      const ws = workbookRef.Sheets[sname];
      if (!ws) continue;
      const aoa = sheetToAoaWithMerges(ws);
      const res = parseKpiSheetAoa(aoa, defaultMonth, sname, wbYear);
      if (res.records.length > 0) {
        parsedRecords.push(...res.records);
        if (!detectedFormats.includes(res.format)) detectedFormats.push(res.format);
      }
    }

    if (parsedRecords.length === 0) {
      fileCard.classList.add("is-error");
      if (modalBox) modalBox.style.maxWidth = "680px";
      confirmBtn.disabled = true;
      confirmBtn.textContent = "Nhập KPI";
      fileInfoEl.textContent = `${formatFileSizeBytes(currentFile.size)} • Không nhận diện được bảng KPI`;
      previewEl.innerHTML = `
        <div class="kpi-import-alert">
          <div style="font-weight:700;margin-bottom:6px">Không tìm thấy bảng KPI hợp lệ trong file này.</div>
          <div style="margin-bottom:10px">Hãy dùng file mẫu Excel (có cột <strong>Họ và tên</strong> cùng các cột điểm) hoặc bảng Ma trận KPI chuẩn.</div>
          <button type="button" class="btn btn-sm" onclick="downloadKpiTemplateXlsx('flat', document.getElementById('kpi-import-month').value)">Tải mẫu Excel chuẩn</button>
        </div>
      `;
      return;
    }

    fileCard.classList.remove("is-error");
    if (modalBox) modalBox.style.maxWidth = "880px";
    renderImportPreview();
  }

  async function processKpiFile(file) {
    if (!file) return;
    currentFile = file;
    dropzone.classList.add("hidden");
    fileCard.classList.remove("hidden", "is-error");
    fileNameEl.textContent = file.name;
    fileInfoEl.textContent = `Đang đọc file (${formatFileSizeBytes(file.size)})...`;

    const ok = await ensureXlsxLoaded();
    if (!ok) {
      fileCard.classList.add("is-error");
      fileInfoEl.textContent = "Không tải được bộ đọc Excel";
      toast("Không tải được bộ đọc Excel, hãy tải lại trang", "error");
      return;
    }
    try {
      const buf = await file.arrayBuffer();
      const lowerName = file.name.toLowerCase();
      const isTextCsv = lowerName.endsWith(".csv") || lowerName.endsWith(".tsv");
      workbookRef = isTextCsv
        ? XLSX.read(new TextDecoder("utf-8").decode(buf), { type: "string", raw: true })
        : XLSX.read(buf, { type: "array" });

      if (workbookRef.SheetNames.length > 1) {
        sheetSelect.classList.remove("hidden");
        sheetSelect.innerHTML = `<option value="__ALL__">Tất cả sheet (${workbookRef.SheetNames.length})</option>` +
          workbookRef.SheetNames.map((n) => `<option value="${esc(n)}">${esc(n)}</option>`).join("");
      } else {
        sheetSelect.classList.add("hidden");
        sheetSelect.innerHTML = `<option value="__ALL__">Tất cả</option>`;
      }
      parseLoadedWorkbook();
    } catch (err) {
      workbookRef = null;
      parsedRecords = [];
      confirmBtn.disabled = true;
      fileCard.classList.add("is-error");
      fileInfoEl.textContent = "File bị lỗi hoặc sai định dạng";
      previewEl.innerHTML = `<div class="kpi-import-alert is-danger">Không đọc được file: ${esc(err.message)}</div>`;
    }
  }

  fileInput.onchange = (ev) => processKpiFile(ev.target.files && ev.target.files[0]);
  monthInput.onchange = () => parseLoadedWorkbook();
  sheetSelect.onchange = () => parseLoadedWorkbook();

  dropzone.addEventListener("dragover", (ev) => {
    ev.preventDefault();
    dropzone.classList.add("is-dragover");
  });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("is-dragover"));
  dropzone.addEventListener("drop", (ev) => {
    ev.preventDefault();
    dropzone.classList.remove("is-dragover");
    const f = ev.dataTransfer && ev.dataTransfer.files && ev.dataTransfer.files[0];
    if (f) processKpiFile(f);
  });

  confirmBtn.onclick = async () => {
    if (!parsedRecords.length) return;
    confirmBtn.disabled = true;
    const prevText = confirmBtn.textContent;
    confirmBtn.textContent = "Đang nhập...";
    try {
      const res = await api("/api/kpi/import-records", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          records: parsedRecords,
          default_month: monthInput.value || state.month,
        }),
      });
      const extra = res.created_employees ? ` • Tự tạo ${res.created_employees} NV mới` : "";
      toast(`Đã nhập ${res.imported} dòng KPI (${res.months.map(fmtMonthLabel).join(", ")})${extra}`, "success");
      if (res.months && res.months.length) {
        state.month = res.months[res.months.length - 1];
      }
      closeModal();
      await refreshGlobalState();
      renderKpi();
    } catch (err) {
      confirmBtn.disabled = false;
      confirmBtn.textContent = prevText;
      toast(`Lỗi nhập KPI: ${err.message}`, "error");
    }
  };
}

// ---------- 9. PAYROLL ----------

async function renderPayroll() {
  const data = await api(`/api/payroll?month=${encodeURIComponent(state.month)}`);
  const t = data.totals;
  state.payrollMap = {};
  (data.rows || []).forEach((r) => { state.payrollMap[r.id] = r; });

  const allLocked = data.rows.length > 0 && data.rows.every((r) => r.status === "Đã chốt" || r.status === "Đã chi trả");
  const hasPaid = data.rows.some((r) => r.status === "Đã chi trả");

  document.getElementById("content-area").innerHTML = `
    <div class="kpi-cards-grid">
      <div class="stat-card"><div class="stat-label">Nhân sự tính lương</div><div class="stat-value">${t.count}</div><div class="stat-meta">${esc(fmtMonthLabel(state.month))}</div></div>
      <div class="stat-card"><div class="stat-label">Tổng thưởng KPI <span class="stat-dot dot-green"></span></div><div class="stat-value" style="font-size:20px">${fmtMoney(t.total_kpi_bonus)}</div><div class="stat-meta">Khen thưởng khác: ${fmtMoney(t.total_rewards)}</div></div>
      <div class="stat-card"><div class="stat-label">Khấu trừ BHXH & Phạt</div><div class="stat-value" style="font-size:20px">${fmtMoney(t.total_bhxh + t.total_penalties)}</div><div class="stat-meta">BHXH: ${fmtMoney(t.total_bhxh)} • Phạt: ${fmtMoney(t.total_penalties)}</div></div>
      <div class="stat-card"><div class="stat-label">Tổng quỹ thực lĩnh <span class="stat-dot dot-indigo"></span></div><div class="stat-value" style="font-size:20px">${fmtMoney(t.total_net)}</div></div>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">Bảng Lương — ${esc(fmtMonthLabel(state.month))}</h3>
        <div class="toolbar-group">
          <button class="btn btn-sm btn-primary" onclick="openCalcPayrollModal()">Tính bảng lương</button>
          ${
            data.rows.length > 0
              ? `${!allLocked ? `<button class="btn btn-sm" onclick="lockPayroll('Đã chốt')">Chốt lương</button>` : `<button class="btn btn-sm" onclick="lockPayroll('Nháp')">Mở khóa Nháp</button>`}
                 ${!hasPaid ? `<button class="btn btn-sm btn-success" onclick="lockPayroll('Đã chi trả')">Đã chi trả</button>` : ""}
                 <a class="btn btn-sm" href="/api/payroll/export-csv?month=${encodeURIComponent(state.month)}"><span class="btn-icon">${icon("download")}</span><span>Xuất CSV</span></a>`
              : ""
          }
        </div>
      </div>
      ${
        data.rows.length === 0
          ? renderEmptyState("wallet", `Chưa có bảng lương ${fmtMonthLabel(state.month)}`, "", `<button class="btn btn-primary" onclick="openCalcPayrollModal()">Tính bảng lương</button>`)
          : `<div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th class="col-stt">STT</th><th class="col-name">Nhân viên</th><th class="col-dept">Chi nhánh</th><th class="col-tight">Công</th>
                    <th class="col-num">Lương + PC</th><th class="col-tight">KPI</th><th class="col-num">Thưởng<span class="th-sub">KPI</span></th>
                    <th class="col-num">Thưởng /<span class="th-sub">Phạt</span></th><th class="col-num">BHXH</th>
                    <th class="col-num">Thực lĩnh</th><th class="col-status">Trạng thái</th><th class="col-actions">Phiếu lương</th>
                  </tr>
                </thead>
                <tbody>
                  ${data.rows
                    .map(
                      (r, idx) => `
                    <tr>
                      <td class="col-stt">${idx + 1}</td>
                      <td class="col-name"><a href="#" onclick="openEmployeeProfile(${r.employee_id});return false;" class="link-btn"><strong>${esc(r.full_name)}</strong></a></td>
                      <td class="col-dept">${esc(r.department)}</td>
                      <td class="col-tight">${r.actual_days}/${r.standard_days}${r.ot_hours ? `<div style="font-size:11px;color:var(--accent)">+${r.ot_hours}h OT</div>` : ""}</td>
                      <td class="col-num">${fmtMoney(r.base_salary + r.allowance)}</td>
                      <td class="col-tight">${r.kpi_grade ? gradeBadge(r.kpi_grade) : "—"}</td>
                      <td class="col-num" style="color:var(--success);font-weight:500">${fmtMoney(r.kpi_bonus)}</td>
                      <td class="col-num">
                        ${r.reward_amount ? `<div style="color:var(--success)">+${fmtMoney(r.reward_amount)}</div>` : ""}
                        ${r.penalty_amount ? `<div style="color:var(--danger)">-${fmtMoney(r.penalty_amount)}</div>` : ""}
                        ${!r.reward_amount && !r.penalty_amount ? "0 ₫" : ""}
                      </td>
                      <td class="col-num" style="color:var(--text-muted)">-${fmtMoney(r.bhxh_deduction)}</td>
                      <td class="col-num"><strong>${fmtMoney(r.net_salary)}</strong></td>
                      <td class="col-status">${statusBadge(r.status)}</td>
                      <td class="col-actions"><button class="btn btn-xs" onclick="openPayslipById(${r.id})">Phiếu lương</button></td>
                    </tr>
                  `
                    )
                    .join("")}
                </tbody>
              </table>
            </div>`
      }
    </div>
  `;
}

function openCalcPayrollModal() {
  if (!requireEmployeeOrNotify()) return;
  openModal(`Tính bảng lương ${fmtMonthLabel(state.month)}`, `
    <form id="calc-pay-form">
      <div class="form-grid">
        <div class="form-field"><label>Thưởng KPI Hạng A (Tốt)</label><input type="number" class="text-input" name="bonus_a" value="3000000"/></div>
        <div class="form-field"><label>Thưởng KPI Hạng B (Khá)</label><input type="number" class="text-input" name="bonus_b" value="1500000"/></div>
        <div class="form-field"><label>Thưởng KPI Hạng C (TB)</label><input type="number" class="text-input" name="bonus_c" value="500000"/></div>
        <div class="form-field"><label>Thưởng KPI Hạng D (Yếu)</label><input type="number" class="text-input" name="bonus_d" value="0"/></div>
        <div class="form-field full">
          <label style="display:flex;align-items:center;gap:8px;cursor:pointer">
            <input type="checkbox" name="force"/> Tính đè cả các hồ sơ đã chốt / đã chi trả
          </label>
        </div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="submit" class="btn btn-primary">Tính & Cập nhật</button>
      </div>
    </form>
  `, 500);
  document.getElementById("calc-pay-form").onsubmit = async (ev) => {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    const body = {
      month: state.month,
      bonus_a: Number(fd.get("bonus_a")),
      bonus_b: Number(fd.get("bonus_b")),
      bonus_c: Number(fd.get("bonus_c")),
      bonus_d: Number(fd.get("bonus_d")),
      force: Boolean(fd.get("force")),
    };
    const res = await api("/api/payroll/calculate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const parts = [`Đã tính lương cho ${res.calculated} nhân viên`];
    if (res.skipped_locked > 0) parts.push(`bỏ qua ${res.skipped_locked} hồ sơ đã khóa`);
    if (res.missing_attendance > 0) parts.push(`${res.missing_attendance} NV chưa có chấm công (tạm tính 26/26)`);
    toast(parts.join(" • "), res.missing_attendance > 0 || res.skipped_locked > 0 ? "info" : "success");
    closeModal();
    renderPayroll();
  };
}

async function lockPayroll(status) {
  await api("/api/payroll/status", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ month: state.month, status }),
  });
  toast(`Đã cập nhật trạng thái: ${status}`, "success");
  renderPayroll();
}

function openPayslipById(payId) {
  const r = state.payrollMap[payId];
  if (r) openPayslipModal(r);
}

function openPayslipModal(r) {
  const proratedBase = r.standard_days ? Math.round((r.base_salary / r.standard_days) * r.actual_days) : r.base_salary;
  openModal(`Phiếu lương — ${r.full_name} (${fmtMonthLabel(r.month)})`, `
    <div class="payslip-box" id="print-area">
      <div class="payslip-head">
        <div>
          <div style="font-weight:700;font-size:15px;color:var(--text)">PHIẾU LƯƠNG NHÂN SỰ</div>
          <div style="font-size:12px;color:var(--text-muted)">Phiếu thông báo thu nhập cá nhân • ${esc(fmtMonthLabel(r.month))}</div>
        </div>
      </div>
      <div class="payslip-grid">
        <div>Họ và tên: <strong>${esc(r.full_name)}</strong></div>
        <div>Chi nhánh: <strong>${esc(r.department)}</strong></div>
        <div>Chức danh: <strong>${esc(r.position)}</strong></div>
        <div>Ngày công: <strong>${r.actual_days} / ${r.standard_days} ngày</strong></div>
        <div>Ngân hàng: <strong>${esc(r.bank_name || "—")}</strong></div>
        <div>Số tài khoản: <strong>${esc(r.bank_account || "—")}</strong></div>
      </div>
      <div>
        <div class="payslip-row"><span>1. Lương cơ bản theo ngày công (${r.actual_days}/${r.standard_days})</span><strong>${fmtMoney(proratedBase)}</strong></div>
        <div class="payslip-row"><span>2. Phụ cấp cố định</span><strong>${fmtMoney(r.allowance)}</strong></div>
        <div class="payslip-row"><span>3. Tiền làm thêm giờ (${r.ot_hours || 0} giờ OT)</span><strong>${fmtMoney(r.ot_pay)}</strong></div>
        <div class="payslip-row"><span>4. Thưởng KPI (${r.kpi_score || 0}đ — Hạng ${esc(r.kpi_grade || "—")})</span><strong style="color:var(--success)">+${fmtMoney(r.kpi_bonus)}</strong></div>
        <div class="payslip-row"><span>5. Khen thưởng / Kỷ luật khác</span><strong>${r.reward_amount ? `+${fmtMoney(r.reward_amount)}` : ""}${r.penalty_amount ? ` -${fmtMoney(r.penalty_amount)}` : ""}${!r.reward_amount && !r.penalty_amount ? "0 ₫" : ""}</strong></div>
        <div class="payslip-row"><span>6. Khấu trừ BHXH, BHYT, BHTN (10.5%)</span><strong style="color:var(--danger)">-${fmtMoney(r.bhxh_deduction)}</strong></div>
      </div>
      <div class="payslip-total">
        <span style="font-weight:700;color:var(--success)">TỔNG THU NHẬP THỰC LĨNH</span>
        <span style="font-size:20px;font-weight:800;color:var(--success)">${fmtMoney(r.net_salary)}</span>
      </div>
    </div>
    <div class="form-actions">
      <button type="button" class="btn" onclick="closeModal()">Đóng</button>
      <button type="button" class="btn btn-primary" onclick="printPayslip()">
        <span class="btn-icon">${icon("printer")}</span>
        <span>In phiếu lương</span>
      </button>
    </div>
  `, 620);
}

function printPayslip() {
  document.body.classList.add("printing-modal");
  window.print();
  setTimeout(() => document.body.classList.remove("printing-modal"), 400);
}

// ---------- 10. REWARDS & DISCIPLINE ----------

async function renderRewards() {
  const rows = await api(`/api/rewards?category=${encodeURIComponent(state.rewardCatFilter)}`);
  state.rewardMap = {};
  rows.forEach((r) => { state.rewardMap[r.id] = r; });
  document.getElementById("content-area").innerHTML = `
    <div class="card">
      <div class="card-header">
        <div class="toolbar-group">
          <h3 class="card-title">Quyết định Khen thưởng & Kỷ luật</h3>
          <div class="segmented">
            ${["", "Khen thưởng", "Kỷ luật"].map((c) => `<button class="seg-btn ${state.rewardCatFilter === c ? "active" : ""}" onclick="setRewardCatFilter('${c}')">${c || "Tất cả"}</button>`).join("")}
          </div>
        </div>
        <div class="toolbar-group">
          <button class="btn btn-sm" onclick="openDocTemplatesManagerModal('reward_discipline')">
            <span class="btn-icon">${icon("book")}</span>
            <span>Sửa mẫu QĐ</span>
          </button>
          <button class="btn btn-primary" onclick="openRewardModal()">
            <span class="btn-icon">${icon("plus")}</span>
            <span>Lập quyết định</span>
          </button>
        </div>
      </div>
      ${
        rows.length === 0
          ? renderEmptyState("scale", "Chưa có quyết định Khen thưởng / Kỷ luật", "", `<button class="btn" onclick="openDocTemplatesManagerModal('reward_discipline')">Sửa mẫu QĐ</button><button class="btn btn-primary" onclick="openRewardModal()">Lập quyết định</button>`)
          : `<div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th class="col-stt">STT</th><th class="col-code">Số QĐ</th><th class="col-name">Nhân viên</th><th class="col-status">Phân loại</th><th class="col-dept">Hình thức</th>
                    <th class="col-code">Tháng</th><th class="col-num">Mức tiền</th><th class="col-note">Lý do</th><th class="col-actions">Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  ${rows
                    .map(
                      (r, idx) => `
                    <tr>
                      <td class="col-stt">${idx + 1}</td>
                      <td class="col-code"><strong>${esc(r.decision_no)}</strong><div style="font-size:11.5px;color:var(--text-muted)">${esc(r.decision_date)}</div></td>
                      <td class="col-name"><a href="#" onclick="openEmployeeProfile(${r.employee_id});return false;" class="link-btn"><strong>${esc(r.full_name)}</strong></a><div style="font-size:12px;color:var(--text-muted)">${esc(r.department)}</div></td>
                      <td class="col-status">${statusBadge(r.category)}</td>
                      <td class="col-dept">${esc(r.action_type)}</td>
                      <td class="col-code">${esc(fmtMonthLabel(r.month))}</td>
                      <td class="col-num" style="font-weight:600;color:${r.category === "Khen thưởng" ? "var(--success)" : "var(--danger)"}">${r.category === "Khen thưởng" ? "+" : "-"}${fmtMoney(r.amount)}</td>
                      <td class="col-note">${esc(r.reason)}</td>
                      <td class="center" style="white-space:nowrap">
                        <button class="btn btn-xs" onclick="openPrintRewardById(${r.id})">In QĐ</button>
                        <button class="btn btn-xs" onclick="openEditRewardById(${r.id})">Sửa</button>
                        <button class="btn btn-xs btn-danger" onclick="deleteReward(${r.id})">Xóa</button>
                      </td>
                    </tr>
                  `
                    )
                    .join("")}
                </tbody>
              </table>
            </div>`
      }
    </div>
  `;
}

function setRewardCatFilter(c) {
  state.rewardCatFilter = c;
  renderRewards();
}

async function deleteReward(id) {
  if (!confirm("Xóa quyết định này?")) return;
  await api(`/api/rewards/${id}`, { method: "DELETE" });
  toast("Đã xóa quyết định", "info");
  renderRewards();
}

function openEditRewardById(id) {
  const r = (state.rewardMap || {})[id];
  if (!r) {
    toast("Không tìm thấy quyết định", "error");
    return;
  }
  openRewardModal(r);
}

function openPrintRewardById(id) {
  const r = (state.rewardMap || {})[id];
  if (r) openPrintRewardModal(r);
}

async function openPrintRewardModal(r) {
  await ensureDocTemplatesLoaded();
  const meta = getDocMeta();
  const todayIso = new Date().toISOString().slice(0, 10);

  function renderRdHtml(fields) {
    const tpl = getDocTemplate("reward_discipline");
    const sm = String(fields.decisionDate || todayIso).match(/^(\d{4})-(\d{2})-(\d{2})$/);
    const signLine = sm ? `Ngày ${sm[3]} tháng ${sm[2]} năm ${sm[1]}.` : "Ngày ..... tháng ..... năm .......";
    const vars = {
      ho_ten: fields.fullName || "",
      ma_nv: r.emp_code || "",
      chuc_danh: fields.position || "",
      phong_ban: fields.department || "",
      so_qd: fields.decisionNo || "",
      phan_loai: fields.category || "",
      hinh_thuc: fields.actionType || "",
      so_tien: fmtMoney(fields.amount || 0).replace(" ₫", ""),
      thang_luong: fmtMonthLabel(fields.month || ""),
      ly_do: fields.reason || "",
      ngay_ky: fmtDocDateVn(fields.decisionDate),
      ten_cong_ty: fields.companyName || meta.company_name,
      nguoi_duyet: fields.approver || meta.director_name,
    };
    const subHtml = tpl.subtitle ? renderDocTemplateText(tpl.subtitle, vars, { inlineLines: true }) : "";
    const legalHtml = renderDocTemplateText(tpl.legal_basis || "", vars, { inlineLines: true });
    const bodyHtml = renderDocTemplateText(tpl.body || "", vars);
    const footerHtml = renderDocTemplateText(tpl.footer || "", vars, { inlineLines: true });

    return `
      <div class="doc-print-sheet" id="print-area" contenteditable="true" spellcheck="false">
        <div class="doc-print-header">
          <div>
            <strong>${esc(vars.ten_cong_ty.toUpperCase())}</strong><br/>
            <div style="margin-top:18px">Số: &nbsp;<strong>${esc(vars.so_qd)}</strong></div>
          </div>
          <div>
            <strong>CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM</strong><br/>
            <strong>Độc lập - Tự do - Hạnh phúc</strong><br/>
            <span>-------------------------</span><br/>
            <em>${esc(signLine)}</em>
          </div>
        </div>

        <div style="text-align:center;margin:16px 0 14px">
          <h2 style="font-size:17px;font-weight:700">${esc(tpl.title)}</h2>
          ${subHtml ? `<div style="margin-top:3px;font-weight:600">${subHtml}</div>` : ""}
        </div>

        ${legalHtml ? `<p style="margin:6px 0">${legalHtml}</p>` : ""}

        <div style="text-align:center;margin:12px 0;font-weight:700;font-size:14.5px">QUYẾT ĐỊNH</div>

        ${bodyHtml}

        <div class="doc-print-sign" style="margin-top:26px">
          <div style="text-align:left;font-size:12.5px">
            ${footerHtml}
          </div>
          <div>
            <strong>${esc((tpl.signer_title || "BAN GIÁM ĐỐC").toUpperCase())}</strong>
            <div style="height:64px"></div>
            <strong>${esc(vars.nguoi_duyet)}</strong>
          </div>
        </div>
      </div>
    `;
  }

  const initFields = {
    decisionNo: r.decision_no || "",
    decisionDate: r.decision_date || todayIso,
    category: r.category || "Khen thưởng",
    actionType: r.action_type || "",
    amount: Number(r.amount || 0),
    month: r.month || state.month,
    reason: r.reason || "",
    fullName: r.full_name || "",
    position: r.position || "",
    department: r.department || "",
    companyName: meta.company_name,
    approver: r.approver || meta.director_name,
  };

  openModal(
    `In Quyết định — ${r.full_name}`,
    `
      <div class="no-print form-grid" style="margin-bottom:10px;background:#f8fafc;padding:12px;border-radius:10px;border:1px solid var(--border)">
        <div class="form-field"><label>Số Quyết định</label><input id="prd-no" class="text-input" value="${esc(initFields.decisionNo)}"/></div>
        <div class="form-field"><label>Ngày ký</label><input id="prd-date" type="date" class="text-input" value="${esc(initFields.decisionDate)}"/></div>
        <div class="form-field"><label>Phân loại</label><input id="prd-cat" class="text-input" value="${esc(initFields.category)}"/></div>
        <div class="form-field"><label>Hình thức</label><input id="prd-action" class="text-input" value="${esc(initFields.actionType)}"/></div>
        <div class="form-field"><label>Số tiền (VNĐ)</label><input id="prd-amount" type="number" class="text-input" value="${initFields.amount}"/></div>
        <div class="form-field"><label>Người ký</label><input id="prd-approver" class="text-input" value="${esc(initFields.approver)}"/></div>
        <div class="form-field full"><label>Lý do</label><input id="prd-reason" class="text-input" value="${esc(initFields.reason)}"/></div>
      </div>

      <div class="no-print doc-edit-tip">
        <span>Bấm trực tiếp vào văn bản bên dưới để sửa</span>
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          <button type="button" class="btn btn-xs" id="btn-edit-rd-tpl">Sửa mẫu QĐ mặc định</button>
          <button type="button" class="btn btn-primary btn-xs" onclick="printPayslip()">
            <span class="btn-icon">${icon("printer")}</span>
            <span>In Quyết định / Lưu PDF</span>
          </button>
        </div>
      </div>

      <div id="prd-preview">${renderRdHtml(initFields)}</div>
      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Đóng</button>
        <button type="button" class="btn btn-primary" onclick="printPayslip()">
          <span class="btn-icon">${icon("printer")}</span>
          <span>In Quyết định / Lưu PDF</span>
        </button>
      </div>
    `,
    880
  );

  const readPrd = () => ({
    ...initFields,
    decisionNo: document.getElementById("prd-no").value,
    decisionDate: document.getElementById("prd-date").value,
    category: document.getElementById("prd-cat").value,
    actionType: document.getElementById("prd-action").value,
    amount: Number(document.getElementById("prd-amount").value || 0),
    approver: document.getElementById("prd-approver").value,
    reason: document.getElementById("prd-reason").value,
  });

  ["prd-no", "prd-date", "prd-cat", "prd-action", "prd-amount", "prd-approver", "prd-reason"].forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener("input", () => {
      document.getElementById("prd-preview").innerHTML = renderRdHtml(readPrd());
    });
  });

  const editRdBtn = document.getElementById("btn-edit-rd-tpl");
  if (editRdBtn) {
    editRdBtn.onclick = () => openDocTemplatesManagerModal("reward_discipline", () => openPrintRewardModal(r));
  }
}

function openRewardModal(existing = null) {
  if (!requireEmployeeOrNotify()) return;
  const isEdit = Boolean(existing && existing.id);
  const today = new Date().toISOString().slice(0, 10);
  const meta = getDocMeta();
  openModal(isEdit ? `Chỉnh sửa quyết định — ${existing.decision_no}` : "Lập quyết định Khen thưởng / Kỷ luật", `
    <form id="rd-form">
      <div class="form-grid">
        <div class="form-field"><label>Nhân viên *</label>
          <select class="select-input" name="employee_id">${state.employees.map((e) => `<option value="${e.id}" ${isEdit && Number(existing.employee_id) === e.id ? "selected" : ""}>${esc(e.full_name)} (${esc(e.department)})</option>`).join("")}</select>
        </div>
        <div class="form-field"><label>Số quyết định ${isEdit ? "*" : "(bỏ trống để tự sinh)"}</label>
          <input class="text-input" name="decision_no" value="${esc(isEdit ? existing.decision_no : "")}" ${isEdit ? "required" : ""} placeholder="VD: QĐ-KT-2026/01"/>
        </div>
        <div class="form-field"><label>Loại quyết định</label>
          <select class="select-input" name="category">
            <option ${!isEdit || existing.category === "Khen thưởng" ? "selected" : ""}>Khen thưởng</option>
            <option ${isEdit && existing.category === "Kỷ luật" ? "selected" : ""}>Kỷ luật</option>
          </select>
        </div>
        <div class="form-field"><label>Hình thức / Mức xử lý (chọn hoặc tự gõ)</label>
          <input class="text-input" name="action_type" list="reward-action-suggestions" required value="${esc(isEdit ? existing.action_type : "Thưởng nóng")}" placeholder="Chọn hoặc tự nhập hình thức..."/>
          <datalist id="reward-action-suggestions">
            <option value="Thưởng nóng"></option>
            <option value="Thưởng doanh số"></option>
            <option value="Thưởng sáng kiến"></option>
            <option value="Bằng khen"></option>
            <option value="Nhắc nhở"></option>
            <option value="Khiển trách"></option>
            <option value="Phạt vi phạm"></option>
          </datalist>
        </div>
        <div class="form-field"><label>Tháng tính vào lương</label><input class="text-input" name="month" value="${esc(isEdit ? existing.month : state.month)}"/></div>
        <div class="form-field"><label>Ngày quyết định</label><input type="date" class="text-input" name="decision_date" value="${esc(isEdit ? existing.decision_date : today)}"/></div>
        <div class="form-field"><label>Số tiền thưởng / phạt (VNĐ)</label><input type="number" class="text-input" name="amount" value="${isEdit ? Number(existing.amount || 0) : 500000}"/></div>
        <div class="form-field"><label>Người phê duyệt</label><input class="text-input" name="approver" value="${esc(isEdit ? (existing.approver || "") : meta.director_name)}"/></div>
        <div class="form-field full"><label>Nội dung / Lý do *</label><textarea class="textarea-input" name="reason" required>${esc(isEdit ? (existing.reason || "") : "")}</textarea></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="submit" class="btn btn-primary">${isEdit ? "Lưu thay đổi" : "Lưu quyết định"}</button>
      </div>
    </form>
  `);
  document.getElementById("rd-form").onsubmit = async (ev) => {
    ev.preventDefault();
    const body = Object.fromEntries(new FormData(ev.target).entries());
    body.employee_id = Number(body.employee_id);
    body.amount = Number(body.amount || 0);
    if (!body.decision_no) delete body.decision_no;
    try {
      if (isEdit) {
        await api(`/api/rewards/${existing.id}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
        toast("Đã cập nhật quyết định", "success");
      } else {
        await api("/api/rewards", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
        toast("Đã ban hành quyết định", "success");
      }
      closeModal();
      renderRewards();
    } catch (err) {
      toast(err.message || "Không lưu được quyết định", "error");
    }
  };
}

// ---------- 11. REPORTS ----------

async function renderReports() {
  const data = await api("/api/reports/overview");
  const area = document.getElementById("content-area");
  const rdSummary = data.rewards_discipline_summary || [];
  const rdRecords = data.rewards_discipline_records || [];
  const rdTotals = data.rd_totals || {
    total_rewards: 0,
    total_reward_amount: 0,
    total_disciplines: 0,
    total_discipline_amount: 0,
    disciplined_employees: 0,
  };

  const tabsHtml = `
    <div class="toolbar">
      <div class="segmented">
        <button class="seg-btn ${state.reportTab === "annual_kpi" ? "active" : ""}" onclick="setReportTab('annual_kpi')">KPI xét thưởng cuối năm</button>
        <button class="seg-btn ${state.reportTab === "rewards_discipline" ? "active" : ""}" onclick="setReportTab('rewards_discipline')">Khen thưởng &amp; Kỷ luật${rdTotals.total_disciplines ? ` <span class="badge badge-red" style="margin-left:4px">${rdTotals.total_disciplines} KL</span>` : ""}</button>
        <button class="seg-btn ${state.reportTab === "payroll" ? "active" : ""}" onclick="setReportTab('payroll')">Quỹ lương & Chi phí</button>
        <button class="seg-btn ${state.reportTab === "hr" ? "active" : ""}" onclick="setReportTab('hr')">Cơ cấu & Biến động nhân sự</button>
      </div>
      <button class="btn btn-sm" onclick="window.print()">
        <span class="btn-icon">${icon("printer")}</span>
        <span>In báo cáo</span>
      </button>
    </div>
  `;

  let inner = "";
  if (state.reportTab === "annual_kpi") {
    inner = `
      <div class="card">
        <div class="card-header"><h3 class="card-title">Tổng hợp KPI các tháng & Xếp loại xét thưởng cuối năm</h3></div>
        ${
          data.annual_kpi.length === 0
            ? renderEmptyState("barChart", "Chưa có dữ liệu KPI")
            : `<div class="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th class="col-stt">STT</th><th class="col-name">Họ và tên</th><th class="col-dept">Chi nhánh</th><th class="col-status">Trạng thái</th>
                      <th class="col-tight">Số tháng<span class="th-sub">ĐG</span></th><th class="col-num">Điểm<span class="th-sub">TB</span></th>
                      <th class="col-grade-mini">A</th><th class="col-grade-mini">B</th><th class="col-grade-mini">C</th><th class="col-grade-mini">D</th>
                      <th class="col-tight">Kỷ luật</th>
                      <th class="col-dept">Xếp loại</th>
                    </tr>
                  </thead>
                  <tbody>
                    ${data.annual_kpi
                      .map(
                        (r, idx) => `
                      <tr>
                        <td class="col-stt">${idx + 1}</td>
                        <td class="col-name"><a href="#" onclick="openEmployeeProfile(${r.id});return false;" class="link-btn">${esc(r.full_name)}</a></td>
                        <td class="col-dept">${esc(r.department)}</td>
                        <td class="col-status">${statusBadge(r.status)}</td>
                        <td class="col-tight">${r.months_evaluated || 0}</td>
                        <td class="col-num"><strong>${r.avg_score !== null && r.avg_score !== undefined ? r.avg_score : "—"}</strong></td>
                        <td class="col-grade-mini"><span class="badge badge-green">${r.count_a}</span></td>
                        <td class="col-grade-mini"><span class="badge badge-blue">${r.count_b}</span></td>
                        <td class="col-grade-mini"><span class="badge badge-amber">${r.count_c}</span></td>
                        <td class="col-grade-mini"><span class="badge badge-red">${r.count_d}</span></td>
                        <td class="col-tight">${r.discipline_count > 0 ? `<span class="badge badge-red">${r.discipline_count} lần</span>` : `<span style="color:var(--text-muted)">—</span>`}</td>
                        <td class="col-dept"><strong>${esc(r.year_end_rank)}</strong></td>
                      </tr>
                    `
                      )
                      .join("")}
                  </tbody>
                </table>
              </div>`
        }
      </div>
    `;
  } else if (state.reportTab === "rewards_discipline") {
    const filteredRd = state.reportRdFilter
      ? rdRecords.filter((r) => r.category === state.reportRdFilter)
      : rdRecords;
    inner = rdRecords.length === 0
      ? `<div class="card">${renderEmptyState("scale", "Chưa có dữ liệu khen thưởng / kỷ luật")}</div>`
      : `
      <div class="stats-grid" style="margin-bottom:16px">
        <div class="stat-card">
          <div class="stat-label">Tổng lượt kỷ luật <span class="stat-dot dot-red"></span></div>
          <div class="stat-value" style="color:var(--danger)">${rdTotals.total_disciplines}</div>
          <div class="stat-meta">${rdTotals.disciplined_employees} nhân sự bị kỷ luật</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">Tổng phạt / khấu trừ</div>
          <div class="stat-value" style="color:var(--danger)">${fmtMoney(rdTotals.total_discipline_amount)}</div>
          <div class="stat-meta">Quyết định kỷ luật</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">Tổng lượt khen thưởng <span class="stat-dot dot-green"></span></div>
          <div class="stat-value" style="color:var(--success)">${rdTotals.total_rewards}</div>
          <div class="stat-meta">Quyết định khen thưởng</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">Tổng tiền khen thưởng</div>
          <div class="stat-value" style="color:var(--success)">${fmtMoney(rdTotals.total_reward_amount)}</div>
          <div class="stat-meta">Cộng dồn tất cả kỳ</div>
        </div>
      </div>

      <div class="card" style="margin-bottom:16px">
        <div class="card-header"><h3 class="card-title">Tổng hợp Kỷ luật &amp; Khen thưởng theo nhân sự</h3></div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th class="col-stt">STT</th><th class="col-name">Họ và tên</th><th class="col-dept">Chi nhánh</th><th class="col-status">Trạng thái</th>
                <th class="col-tight">Số lần<span class="th-sub">KL</span></th><th class="col-num">Tiền phạt</th>
                <th class="col-tight">Khen<span class="th-sub">thưởng</span></th><th class="col-num">Tiền thưởng</th>
                <th class="col-note">Kỷ luật gần nhất</th>
              </tr>
            </thead>
            <tbody>
              ${rdSummary
                .map(
                  (r, idx) => `<tr>
                  <td class="col-stt">${idx + 1}</td>
                  <td class="col-name"><a href="#" onclick="openEmployeeProfile(${r.employee_id});return false;" class="link-btn">${esc(r.full_name)}</a></td>
                  <td class="col-dept">${esc(r.department)}</td>
                  <td class="col-status">${statusBadge(r.status)}</td>
                  <td class="col-tight">${r.discipline_count > 0 ? `<span class="badge badge-red">${r.discipline_count}</span>` : `<span style="color:var(--text-muted)">0</span>`}</td>
                  <td class="col-num" style="color:${r.discipline_amount > 0 ? "var(--danger)" : "var(--text-muted)"}">${r.discipline_amount > 0 ? fmtMoney(r.discipline_amount) : "—"}</td>
                  <td class="col-tight">${r.reward_count > 0 ? `<span class="badge badge-green">${r.reward_count}</span>` : `<span style="color:var(--text-muted)">0</span>`}</td>
                  <td class="col-num" style="color:${r.reward_amount > 0 ? "var(--success)" : "var(--text-muted)"}">${r.reward_amount > 0 ? fmtMoney(r.reward_amount) : "—"}</td>
                  <td class="col-note" style="font-size:12.5px;color:var(--text-secondary)">${r.latest_discipline_summary ? `${esc(r.latest_discipline_summary)}${r.latest_discipline_date ? ` <span style="color:var(--text-muted)">(${esc(r.latest_discipline_date)})</span>` : ""}` : "—"}</td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <div class="card-header" style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
          <h3 class="card-title">Chi tiết quyết định (${filteredRd.length})</h3>
          <div class="segmented">
            <button class="seg-btn ${state.reportRdFilter === "" ? "active" : ""}" onclick="setReportRdFilter('')">Tất cả</button>
            <button class="seg-btn ${state.reportRdFilter === "Kỷ luật" ? "active" : ""}" onclick="setReportRdFilter('Kỷ luật')">Kỷ luật (${rdTotals.total_disciplines})</button>
            <button class="seg-btn ${state.reportRdFilter === "Khen thưởng" ? "active" : ""}" onclick="setReportRdFilter('Khen thưởng')">Khen thưởng (${rdTotals.total_rewards})</button>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th class="col-stt">STT</th><th class="col-code">Số QĐ</th><th class="col-name">Nhân sự</th><th class="col-dept">Chi nhánh</th><th class="col-status">Phân loại</th>
                <th class="col-dept">Hình thức</th><th class="col-code">Kỳ</th><th class="col-code">Ngày QĐ</th><th class="col-num">Số tiền</th><th class="col-note">Lý do</th>
              </tr>
            </thead>
            <tbody>
              ${
                filteredRd.length === 0
                  ? `<tr><td colspan="10" class="center" style="color:var(--text-muted)">Không có quyết định phù hợp</td></tr>`
                  : filteredRd
                      .map(
                        (r, idx) => `<tr>
                        <td class="col-stt">${idx + 1}</td>
                        <td class="col-code"><strong>${esc(r.decision_no)}</strong></td>
                        <td class="col-name"><a href="#" onclick="openEmployeeProfile(${r.employee_id});return false;" class="link-btn">${esc(r.full_name)}</a></td>
                        <td class="col-dept">${esc(r.department)}</td>
                        <td class="col-status">${statusBadge(r.category)}</td>
                        <td class="col-dept">${esc(r.action_type)}</td>
                        <td class="col-code">${esc(fmtMonthLabel(r.month))}</td>
                        <td class="col-code">${esc(r.decision_date)}</td>
                        <td class="col-num" style="color:${r.category === "Kỷ luật" ? "var(--danger)" : "var(--success)"}"><strong>${r.amount ? fmtMoney(r.amount) : "—"}</strong></td>
                        <td class="col-note" style="font-size:12.5px;color:var(--text-secondary)">${esc(r.reason || "—")}</td>
                      </tr>`
                      )
                      .join("")
              }
            </tbody>
          </table>
        </div>
      </div>
    `;
  } else if (state.reportTab === "payroll") {
    inner = data.payroll_by_month.length === 0
      ? `<div class="card">${renderEmptyState("wallet", "Chưa có dữ liệu quỹ lương")}</div>`
      : `
      <div style="display:flex;flex-direction:column;gap:16px">
        <div class="card">
          <div class="card-header"><h3 class="card-title">Biến động Quỹ lương theo tháng</h3></div>
          <div class="table-wrap">
            <table>
              <thead><tr><th class="col-stt">STT</th><th class="col-code">Tháng</th><th class="col-tight">Số NV</th><th class="col-num">Lương CB + PC</th><th class="col-num">Thưởng KPI</th><th class="col-num">Khen thưởng</th><th class="col-num">Phạt / KL</th><th class="col-num">Tổng Thực lĩnh</th></tr></thead>
              <tbody>
                ${data.payroll_by_month
                  .map(
                    (m, idx) => `<tr>
                    <td class="col-stt">${idx + 1}</td>
                    <td class="col-code"><strong>${esc(fmtMonthLabel(m.month))}</strong></td>
                    <td class="col-tight">${m.headcount}</td>
                    <td class="col-num">${fmtMoney(m.sum_base + m.sum_allowance)}</td>
                    <td class="col-num" style="color:var(--success)">${fmtMoney(m.sum_kpi_bonus)}</td>
                    <td class="col-num" style="color:var(--success)">${fmtMoney(m.sum_rewards || 0)}</td>
                    <td class="col-num" style="color:${(m.sum_penalties || 0) > 0 ? "var(--danger)" : "var(--text-muted)"}">${fmtMoney(m.sum_penalties || 0)}</td>
                    <td class="col-num"><strong>${fmtMoney(m.sum_net)}</strong></td>
                  </tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </div>

        <div class="card">
          <div class="card-header"><h3 class="card-title">Chi phí nhân sự theo Chi nhánh (Tháng gần nhất)</h3></div>
          <div class="table-wrap">
            <table>
              <thead><tr><th class="col-stt">STT</th><th class="col-dept">Chi nhánh</th><th class="col-tight">Nhân sự</th><th class="col-num">Thưởng KPI</th><th class="col-num">Lương TB/NV</th><th class="col-num">Tổng chi phí</th></tr></thead>
              <tbody>
                ${data.payroll_by_dept
                  .map(
                    (d, idx) => `<tr>
                    <td class="col-stt">${idx + 1}</td>
                    <td class="col-dept"><strong>${esc(d.department)}</strong></td>
                    <td class="col-tight">${d.records}</td>
                    <td class="col-num">${fmtMoney(d.total_kpi_bonus)}</td>
                    <td class="col-num">${fmtMoney(d.avg_net)}</td>
                    <td class="col-num"><strong>${fmtMoney(d.total_net)}</strong></td>
                  </tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  } else {
    inner = data.dept_hr.length === 0
      ? `<div class="card">${renderEmptyState("users", "Chưa có dữ liệu nhân sự")}</div>`
      : `
      <div class="grid-2">
        <div class="card">
          <div class="card-header"><h3 class="card-title">Cơ cấu & Biến động nhân sự theo Chi nhánh</h3></div>
          <div class="table-wrap">
            <table>
              <thead><tr><th class="col-stt">STT</th><th class="col-dept">Chi nhánh / BP</th><th class="col-tight">Đang làm</th><th class="col-tight">Đã nghỉ</th><th class="col-tight">Nam</th><th class="col-tight">Nữ</th></tr></thead>
              <tbody>
                ${data.dept_hr
                  .map(
                    (d, idx) => `<tr>
                    <td class="col-stt">${idx + 1}</td>
                    <td class="col-dept"><strong>${esc(d.department)}</strong></td>
                    <td class="col-tight"><span class="badge badge-green">${d.active}</span></td>
                    <td class="col-tight"><span class="badge badge-slate">${d.resigned}</span></td>
                    <td class="col-tight">${d.male}</td>
                    <td class="col-tight">${d.female}</td>
                  </tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </div>
        <div class="card">
          <div class="card-header"><h3 class="card-title">Tổng hợp Bảo hiểm xã hội</h3></div>
          <div class="table-wrap">
            <table>
              <thead><tr><th class="center col-stt">STT</th><th>Trạng thái BHXH</th><th class="center">Số lao động</th><th class="num">Tổng quỹ lương đóng BHXH</th></tr></thead>
              <tbody>
                ${
                  data.bhxh_summary.length === 0
                    ? `<tr><td colspan="4" class="center" style="color:var(--text-muted)">Chưa có hồ sơ BHXH</td></tr>`
                    : data.bhxh_summary
                        .map(
                          (b, idx) => `<tr>
                          <td class="center col-stt">${idx + 1}</td>
                          <td>${statusBadge(b.status)}</td>
                          <td class="center"><strong>${b.count}</strong></td>
                          <td class="num">${fmtMoney(b.total_base)}</td>
                        </tr>`
                        )
                        .join("")
                }
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  }

  area.innerHTML = tabsHtml + inner;
}

function setReportTab(t) {
  state.reportTab = t;
  renderReports();
}

function setReportRdFilter(cat) {
  state.reportRdFilter = cat;
  renderReports();
}

// ---------- Boot & Multi-Company Auth ----------

function switchHrAuthMode(mode, opts = {}) {
  const isReg = mode === "register";
  const loginForm = document.getElementById("hr-login-form");
  const regForm = document.getElementById("hr-register-form");
  const titleEl = document.getElementById("hr-login-title");
  const subEl = document.getElementById("hr-login-subtitle");
  const noticeEl = document.getElementById("hr-login-notice");
  document.querySelectorAll(".auth-tab-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.authMode === (isReg ? "register" : "login"));
  });
  if (loginForm) loginForm.classList.toggle("hidden", isReg);
  if (regForm) regForm.classList.toggle("hidden", !isReg);
  if (titleEl) titleEl.textContent = isReg ? "Đăng ký công ty" : "Đăng nhập";
  if (subEl) {
    subEl.textContent = isReg
      ? "Mỗi công ty có một không gian web & dữ liệu tách biệt hoàn toàn."
      : "Nhập tên công ty và mật khẩu để vào không gian dữ liệu riêng của công ty bạn.";
  }
  if (noticeEl) {
    if (!isReg && opts.notice) {
      noticeEl.textContent = opts.notice;
      noticeEl.classList.remove("hidden");
    } else if (!opts.keepNotice) {
      noticeEl.textContent = "";
      noticeEl.classList.add("hidden");
    }
  }
  const err1 = document.getElementById("hr-login-error");
  const err2 = document.getElementById("hr-reg-error");
  if (err1) { err1.textContent = ""; err1.classList.add("hidden"); }
  if (err2) { err2.textContent = ""; err2.classList.add("hidden"); }
  setTimeout(() => {
    const focusEl = opts.focusPass
      ? document.getElementById("hr-login-pass")
      : document.getElementById(isReg ? "hr-reg-user" : "hr-login-user");
    if (focusEl) focusEl.focus();
  }, 50);
}

function showHrLoginScreen(mode = "login") {
  const scr = document.getElementById("hr-login-screen");
  const passInp = document.getElementById("hr-login-pass");
  if (passInp) passInp.value = "";
  if (scr) scr.classList.remove("hidden");
  switchHrAuthMode(mode);
}

function hideHrLoginScreen() {
  const scr = document.getElementById("hr-login-screen");
  if (scr) scr.classList.add("hidden");
}

async function refreshHrAuthUi() {
  try {
    const st = await api("/api/auth/status");
    applyHrAuthUiState(st);
    return st;
  } catch (_) {
    return { authenticated: false, username: "", source: "default", company: null };
  }
}

async function logoutHrApp() {
  try {
    await fetch("/api/auth/logout", { method: "POST", credentials: "same-origin" });
  } catch (_) {}
  notifyCrossTabSync("auth_changed");
  invalidateApiCache();
  state.employees = [];
  state.employeesLoaded = false;
  state.kpiMonths = [];
  state.initialDash = null;
  state.company = null;
  state.docTemplates = {};
  state.auth = { authenticated: false, username: "", source: "default" };
  applyHrAuthUiState(state.auth);
  const content = document.getElementById("content-area");
  if (content) content.innerHTML = "";
  showHrLoginScreen("login");
  toast("Đã đăng xuất", "info");
}

async function openHrAccountModal(defaultTab = "username") {
  const st = await refreshHrAuthUi();
  const curUser = st.username || "";
  const initials = getAccountInitials(curUser);
  const initialTab = defaultTab === "password" || defaultTab === "delete" ? defaultTab : "username";

  openModal("Quản lý tài khoản", `
    <div class="account-modal-hero">
      <span class="account-avatar account-avatar--lg">${esc(initials)}</span>
      <div style="min-width:0;flex:1;">
        <div class="account-modal-hero-name" id="hr-acc-hero-name">${esc(curUser)}</div>
        <div class="account-modal-hero-sub">Công ty đang đăng nhập</div>
      </div>
    </div>

    <div class="auth-tabs auth-tabs--3" role="tablist" style="margin-bottom:14px;">
      <button type="button" class="auth-tab-btn ${initialTab === "username" ? "active" : ""}" data-acc-tab="username">Đổi tên công ty</button>
      <button type="button" class="auth-tab-btn ${initialTab === "password" ? "active" : ""}" data-acc-tab="password">Đổi mật khẩu</button>
      <button type="button" class="auth-tab-btn auth-tab-btn--danger ${initialTab === "delete" ? "active" : ""}" data-acc-tab="delete">Xóa tài khoản</button>
    </div>

    <form id="hr-username-form" class="${initialTab === "username" ? "" : "hidden"}" style="display:flex;flex-direction:column;gap:12px;">
      <div class="form-field">
        <label>Tên công ty mới *</label>
        <input type="text" id="hr-new-username-inp" name="new_username" class="text-input" autocomplete="username" value="${esc(curUser)}" maxlength="100" required placeholder="Nhập tên công ty mới..." />
      </div>
      <div class="form-actions">
        <button type="button" class="btn" onclick="closeModal()">Hủy</button>
        <button type="submit" class="btn btn-primary" id="btn-save-username">Lưu tên công ty</button>
      </div>
    </form>

    <div id="hr-password-panel" class="${initialTab === "password" ? "" : "hidden"}">
      <form id="hr-password-form" style="display:flex;flex-direction:column;gap:12px;">
        <div class="form-field">
          <label>Mật khẩu hiện tại *</label>
          <input type="password" name="current_password" class="text-input" autocomplete="current-password" placeholder="Nhập mật khẩu đang dùng..." required />
        </div>
        <div class="form-field">
          <label>Mật khẩu mới (tối thiểu 6 ký tự) *</label>
          <input type="password" name="new_password" class="text-input" autocomplete="new-password" placeholder="Nhập mật khẩu mới..." minlength="6" required />
        </div>
        <div class="form-field">
          <label>Nhập lại mật khẩu mới *</label>
          <input type="password" name="confirm_password" class="text-input" autocomplete="new-password" placeholder="Nhập lại để xác nhận..." minlength="6" required />
        </div>
        <div class="form-actions">
          <button type="button" class="btn" onclick="closeModal()">Hủy</button>
          <button type="submit" class="btn btn-primary" id="btn-save-password">Cập nhật mật khẩu</button>
        </div>
      </form>
    </div>

    <div id="hr-delete-panel" class="${initialTab === "delete" ? "" : "hidden"}">
      <div style="padding:10px 12px;border:1px solid #fecaca;background:#fef2f2;border-radius:10px;font-size:13px;color:#991b1b;margin-bottom:12px;">
        Xóa vĩnh viễn tài khoản <strong>${esc(curUser)}</strong> và toàn bộ dữ liệu của công ty này (không thể khôi phục).
      </div>
      <form id="hr-delete-form" style="display:flex;flex-direction:column;gap:12px;">
        <div class="form-field">
          <label>Nhập mật khẩu hiện tại để xác nhận xóa *</label>
          <input type="password" name="current_password" class="text-input" autocomplete="current-password" placeholder="Nhập mật khẩu của tài khoản này..." required />
        </div>
        <div class="form-actions">
          <button type="button" class="btn" onclick="closeModal()">Hủy</button>
          <button type="submit" class="btn btn-danger" id="btn-delete-account">Xóa vĩnh viễn tài khoản</button>
        </div>
      </form>
    </div>
  `, 480);

  const userForm = document.getElementById("hr-username-form");
  const passPanel = document.getElementById("hr-password-panel");
  const passForm = document.getElementById("hr-password-form");
  const delPanel = document.getElementById("hr-delete-panel");
  const delForm = document.getElementById("hr-delete-form");
  const unameInp = document.getElementById("hr-new-username-inp");

  const setAccTab = (tab) => {
    const active = tab === "password" || tab === "delete" ? tab : "username";
    document.querySelectorAll("[data-acc-tab]").forEach((b) => {
      b.classList.toggle("active", b.dataset.accTab === active);
    });
    if (userForm) userForm.classList.toggle("hidden", active !== "username");
    if (passPanel) passPanel.classList.toggle("hidden", active !== "password");
    if (delPanel) delPanel.classList.toggle("hidden", active !== "delete");
    setTimeout(() => {
      if (active === "username" && unameInp) {
        unameInp.focus();
        unameInp.select();
      } else if (active === "password" && passForm) {
        const firstPw = passForm.querySelector('input[name="current_password"]');
        if (firstPw) firstPw.focus();
      } else if (active === "delete" && delForm) {
        const firstDel = delForm.querySelector('input[name="current_password"]');
        if (firstDel) firstDel.focus();
      }
    }, 30);
  };

  document.querySelectorAll("[data-acc-tab]").forEach((b) => {
    b.addEventListener("click", () => setAccTab(b.dataset.accTab));
  });
  setAccTab(initialTab);

  if (userForm) {
    userForm.onsubmit = async (ev) => {
      ev.preventDefault();
      const new_username = String(unameInp ? unameInp.value : "").trim();
      if (!new_username) {
        toast("Vui lòng nhập tên công ty", "error");
        return;
      }
      const btn = document.getElementById("btn-save-username");
      if (btn) { btn.disabled = true; btn.textContent = "Đang lưu..."; }
      try {
        const res = await api("/api/auth/change-username", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ new_username }),
        });
        applyHrAuthUiState({ authenticated: true, username: res.username, source: res.source, company: res.company || state.company });
        closeModal();
        toast(`Đã đổi tên công ty thành "${res.username}"`, "success");
      } catch (err) {
        toast(err.message || "Không đổi được tên công ty", "error");
      } finally {
        if (btn) { btn.disabled = false; btn.textContent = "Lưu tên công ty"; }
      }
    };
  }

  if (passForm) {
    passForm.onsubmit = async (ev) => {
      ev.preventDefault();
      const fd = new FormData(passForm);
      const cur = String(fd.get("current_password") || "");
      const p1 = String(fd.get("new_password") || "");
      const p2 = String(fd.get("confirm_password") || "");
      if (p1.length < 6) {
        toast("Mật khẩu mới cần ít nhất 6 ký tự", "error");
        return;
      }
      if (p1 !== p2) {
        toast("Hai lần nhập mật khẩu mới không khớp", "error");
        return;
      }
      const btn = document.getElementById("btn-save-password");
      if (btn) { btn.disabled = true; btn.textContent = "Đang lưu..."; }
      try {
        const res = await api("/api/auth/change-password", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            current_password: cur,
            new_password: p1,
          }),
        });
        applyHrAuthUiState({ authenticated: true, username: res.username, source: res.source, company: res.company || state.company });
        closeModal();
        toast("Đã cập nhật mật khẩu thành công", "success");
      } catch (err) {
        toast(err.message || "Không đổi được mật khẩu", "error");
      } finally {
        if (btn) { btn.disabled = false; btn.textContent = "Cập nhật mật khẩu"; }
      }
    };
  }

  if (delForm) {
    delForm.onsubmit = async (ev) => {
      ev.preventDefault();
      const fd = new FormData(delForm);
      const cur = String(fd.get("current_password") || "");
      if (!cur) {
        toast("Vui lòng nhập mật khẩu hiện tại để xác nhận", "error");
        return;
      }
      if (!window.confirm(`Bạn chắc chắn muốn xóa vĩnh viễn tài khoản "${curUser}" cùng toàn bộ dữ liệu không?`)) {
        return;
      }
      const btn = document.getElementById("btn-delete-account");
      if (btn) { btn.disabled = true; btn.textContent = "Đang xóa..."; }
      try {
        await api("/api/auth/delete-account", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ current_password: cur }),
        });
        closeModal();
        invalidateApiCache();
        state.employees = [];
        state.employeesLoaded = false;
        state.kpiMonths = [];
        state.initialDash = null;
        state.company = null;
        state.auth = { authenticated: false, username: "", source: "default" };
        applyHrAuthUiState(state.auth);
        const content = document.getElementById("content-area");
        if (content) content.innerHTML = "";
        const loginUserInp = document.getElementById("hr-login-user");
        if (loginUserInp) loginUserInp.value = "";
        showHrLoginScreen("login");
        toast(`Đã xóa vĩnh viễn tài khoản "${curUser}"`, "info");
      } catch (err) {
        toast(err.message || "Không xóa được tài khoản", "error");
      } finally {
        if (btn) { btn.disabled = false; btn.textContent = "Xóa vĩnh viễn tài khoản"; }
      }
    };
  }
}

async function loadHrInitialData() {
  state.initialDash = await refreshGlobalState();
  hideHrLoginScreen();
  switchTab(state.tab || "dashboard");
}

document.addEventListener("DOMContentLoaded", async () => {
  if (_hrTdBroadcast) {
    _hrTdBroadcast.onmessage = (ev) => handleExternalSyncSignal(ev.data);
  }
  window.addEventListener("storage", (ev) => {
    if (ev.key === _HR_TD_SYNC_STORAGE_KEY && ev.newValue) {
      try { handleExternalSyncSignal(JSON.parse(ev.newValue)); } catch (_) {}
    }
  });
  let _lastHrVisRefresh = 0;
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && state.auth.authenticated) {
      const now = Date.now();
      if (now - _lastHrVisRefresh > 1200) {
        _lastHrVisRefresh = now;
        handleExternalSyncSignal({ source: "system", type: "visibility_refresh", ts: now });
      }
    }
  });

  document.addEventListener("click", (e) => {
    const wrap = document.getElementById("hr-account-wrap");
    if (wrap && !wrap.contains(e.target)) closeHrAccountMenu();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeHrAccountMenu();
  });

  document.querySelectorAll("[data-icon]").forEach((el) => {
    el.innerHTML = icon(el.dataset.icon);
  });

  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  document.querySelectorAll(".auth-tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchHrAuthMode(btn.dataset.authMode));
  });

  const gotoRegLink = document.getElementById("link-goto-register");
  if (gotoRegLink) gotoRegLink.addEventListener("click", (ev) => { ev.preventDefault(); switchHrAuthMode("register"); });
  const gotoLoginLink = document.getElementById("link-goto-login");
  if (gotoLoginLink) gotoLoginLink.addEventListener("click", (ev) => { ev.preventDefault(); switchHrAuthMode("login"); });

  const togglePassBtn = document.getElementById("btn-toggle-login-pass");
  if (togglePassBtn) {
    togglePassBtn.addEventListener("click", () => {
      const p = document.getElementById("hr-login-pass");
      if (!p) return;
      const showing = p.type === "text";
      p.type = showing ? "password" : "text";
      togglePassBtn.textContent = showing ? "Hiện" : "Ẩn";
    });
  }

  document.getElementById("global-month").addEventListener("change", (ev) => {
    state.month = ev.target.value;
    renderCurrentTab();
  });

  document.getElementById("menu-toggle").addEventListener("click", () => {
    document.getElementById("sidebar").classList.toggle("open");
  });

  document.getElementById("modal-close").addEventListener("click", closeModal);
  document.getElementById("modal-backdrop").addEventListener("click", (ev) => {
    if (ev.target.id === "modal-backdrop") closeModal();
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") {
      const mb = document.getElementById("modal-backdrop");
      if (mb && !mb.classList.contains("hidden")) closeModal();
    }
  });

  document.getElementById("btn-quick-request").addEventListener("click", () => openRequestModal());

  const loginForm = document.getElementById("hr-login-form");
  if (loginForm) {
    loginForm.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const username = (document.getElementById("hr-login-user")?.value || "").trim();
      const password = document.getElementById("hr-login-pass").value;
      const errEl = document.getElementById("hr-login-error");
      const btn = document.getElementById("btn-hr-login");
      if (errEl) { errEl.textContent = ""; errEl.classList.add("hidden"); }
      if (btn) { btn.disabled = true; btn.textContent = "Đang đăng nhập..."; }
      try {
        const res = await api("/api/auth/login", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ username, password }),
        });
        invalidateApiCache();
        state.employees = [];
        state.employeesLoaded = false;
        state.tab = "dashboard";
        applyHrAuthUiState({ authenticated: true, username: res.username, source: res.source, company: res.company });
        hideHrLoginScreen();
        await loadHrInitialData();
        toast(`Chào mừng đến với ${(res.company && (res.company.short_name || res.company.name)) || res.username}`, "success");
      } catch (err) {
        if (errEl) {
          errEl.textContent = err.message || "Tài khoản hoặc mật khẩu không chính xác";
          errEl.classList.remove("hidden");
        }
      } finally {
        if (btn) { btn.disabled = false; btn.textContent = "Đăng nhập"; }
      }
    });
  }

  const regForm = document.getElementById("hr-register-form");
  if (regForm) {
    regForm.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const companyName = (document.getElementById("hr-reg-user")?.value || "").trim();
      const password = document.getElementById("hr-reg-pass").value;
      const password2 = document.getElementById("hr-reg-pass2").value;
      const errEl = document.getElementById("hr-reg-error");
      const btn = document.getElementById("btn-hr-register");
      if (errEl) { errEl.textContent = ""; errEl.classList.add("hidden"); }

      if (password !== password2) {
        if (errEl) {
          errEl.textContent = "Hai lần nhập mật khẩu không khớp.";
          errEl.classList.remove("hidden");
        }
        return;
      }

      if (btn) { btn.disabled = true; btn.textContent = "Đang đăng ký..."; }
      try {
        const res = await api("/api/auth/register", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ company_name: companyName, username: companyName, password, auto_login: false }),
        });
        regForm.reset();
        const loginUserInp = document.getElementById("hr-login-user");
        const loginPassInp = document.getElementById("hr-login-pass");
        if (loginUserInp) loginUserInp.value = res.username || companyName;
        if (loginPassInp) loginPassInp.value = "";
        switchHrAuthMode("login", {
          notice: `Đăng ký "${res.username || companyName}" thành công! Hãy nhập mật khẩu để đăng nhập vào hệ thống.`,
          focusPass: true,
        });
        toast("Đăng ký thành công! Vui lòng đăng nhập.", "success");
      } catch (err) {
        if (errEl) {
          errEl.textContent = err.message || "Không đăng ký được công ty mới";
          errEl.classList.remove("hidden");
        }
      } finally {
        if (btn) { btn.disabled = false; btn.textContent = "Đăng ký công ty"; }
      }
    });
  }

  try {
    await loadHrInitialData();
  } catch (_) {
    const authSt = await refreshHrAuthUi();
    if (!authSt.authenticated) {
      showHrLoginScreen("login");
    }
  }
});
