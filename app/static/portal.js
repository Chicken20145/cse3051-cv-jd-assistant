"use strict";

const $ = (id) => document.getElementById(id);
const VIEWS = ["viec-lam", "ho-so", "hoi-dap", "don-ung-tuyen"];
const VND = new Intl.NumberFormat("vi-VN");
const DATE_FMT = new Intl.DateTimeFormat("vi-VN", { dateStyle: "medium" });
const ROLE_LABELS = { student: "Sinh viên", reviewer: "Nhà tuyển dụng", admin: "Quản trị viên" };
const FIELD_LABELS = { skills: "Kỹ năng", experience: "Kinh nghiệm", major: "Ngành học", interest: "Định hướng" };
const MISSING_LABELS = { skills_or_experience: "kỹ năng hoặc kinh nghiệm", major_or_interest: "ngành học hoặc định hướng" };
const APP_STATUS = { submitted: "Đã nhận", reviewing: "Đang xem", shortlisted: "Phù hợp", rejected: "Từ chối" };
const JOB_STATE = {
  pending_screening: "Chờ sàng lọc", held_for_review: "Cần rà soát (M9)",
  pending_approval: "Chờ duyệt đăng", needs_info: "Cần bổ sung",
  approved: "Đã duyệt đăng", rejected: "Đã từ chối",
};
const MESSAGES = {
  AI_UNAVAILABLE: "Chức năng này chưa sẵn sàng. Bạn có thể thử lại sau.",
  INVALID_AI_OUTPUT: "Chưa thể xử lý kết quả. Vui lòng thử lại sau.",
  CLOUD_DISABLED: "Chức năng này chưa được bật.",
  UNAUTHENTICATED: "Bạn cần đăng nhập hoặc phiên đã hết hạn.",
  INVALID_CREDENTIALS: "Tên đăng nhập hoặc mật khẩu không đúng.",
  USERNAME_TAKEN: "Tên đăng nhập đã tồn tại. Vui lòng chọn tên khác.",
  RATE_LIMITED: "Thử quá nhiều lần. Vui lòng đợi vài phút rồi thử lại.",
  CSRF_INVALID: "Phiên làm việc đã hết hạn bảo mật. Vui lòng tải lại trang.",
  PASSWORD_MISMATCH: "Mật khẩu mới và xác nhận mật khẩu không khớp.",
  PASSWORD_UNCHANGED: "Mật khẩu mới phải khác mật khẩu hiện tại.",
  FORBIDDEN: "Tài khoản của bạn không có quyền thực hiện thao tác này.",
  VALIDATION_ERROR: "Thông tin chưa hợp lệ. Hãy kiểm tra lại các mục vừa nhập.",
  CONFIRMATION_REQUIRED: "Bạn cần xem lại và xác nhận đơn trước khi tiếp tục.",
  INVALID_CONFIRMATION: "Lần xác nhận này không còn hiệu lực hoặc phiên bản CV/tin đã đổi. Vui lòng xác nhận lại.",
  DUPLICATE_APPLICATION: "Bạn đã ứng tuyển tin tuyển dụng này rồi.",
  SCREENING_REQUIRED: "Tin chưa qua sàng lọc M9 nên chưa thể duyệt công khai.",
  REASON_REQUIRED: "Vui lòng nhập lý do trước khi thực hiện thao tác này.",
  INVALID_STATE_TRANSITION: "Trạng thái tin hiện tại không cho phép thao tác này.",
  VERSION_CONFLICT: "Phiên bản CV đã thay đổi. Hãy tải lại bản mới nhất trước khi lưu.",
  PDF_NO_TEXT: "Không đọc được chữ trong tệp này. Hãy chọn PDF có lớp chữ hoặc dán nội dung.",
  PDF_TOO_LARGE: "Tệp vượt quá 2 MB. Vui lòng chọn tệp nhỏ hơn.",
  INVALID_PDF: "Tệp PDF bị lỗi hoặc rỗng. Vui lòng chọn tệp khác.",
  UNSUPPORTED_FILE: "Hiện chỉ nhận tệp PDF. Với văn bản, hãy dán vào ô nội dung.",
  UNSUPPORTED_PDF: "Không hỗ trợ PDF có mật khẩu hoặc quá 30 trang.",
  TEXT_TOO_LONG: "Nội dung vượt giới hạn 20.000 ký tự.",
};

let token = "", csrfToken = "", authMode = "", user = null, documents = [], selectedCvId = null;
let pendingConfirm = null, pendingCatalogConfirm = null, pendingUpload = null, activeModalJob = null;
function isAuthed() { return Boolean(user && (token || authMode === "cookie")); }
let statusTimer = null;
let activeView = "viec-lam", jobsState = { items: [], total: 0, limit: 20, offset: 0 }, jobCache = new Map();
let appliedJobs = new Set(), knownLocations = new Set(), searchTimer = null;
let drafts = new Map(), profileOverrides = new Map(), cvPdfUrls = new Map(), reqCtrl = null, sessionGen = 0, selGen = 0, recSeq = 0, cvSeq = 0, jobSeq = 0, authSeq = 0;

function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined && text !== null) node.textContent = text;
  return node;
}

function staleErr() { const e = new Error("stale"); e.stale = true; return e; }
function setStatus(msg) {
  $("status").textContent = msg || "";
  if (statusTimer) clearTimeout(statusTimer);
  if (msg) statusTimer = setTimeout(() => { if ($("status").textContent === msg) $("status").textContent = ""; }, 3000);
}
function setAuthError(msg, elErr = $("auth-error")) { if (!elErr) return; elErr.textContent = msg || ""; elErr.hidden = !msg; }
function syncAuthBoxes() {
  const authed = isAuthed();
  const isStudent = Boolean(authed && user.role === "student");
  if ($("guest-login-box")) $("guest-login-box").hidden = authed;
  if ($("authed-profile-box")) $("authed-profile-box").hidden = !isStudent;
  if ($("open-change-password")) $("open-change-password").hidden = !(authed && authMode === "cookie");
}
function syncRoleVisibility() {
  const role = user?.role || "";
  const nonStudent = Boolean(role && role !== "student");
  if ($("home-profile-panel")) $("home-profile-panel").hidden = nonStudent;
  if ($("home-rec-panel")) $("home-rec-panel").hidden = nonStudent;
  if ($("home-grid")) $("home-grid").classList.toggle("single-col", nonStudent);
  if ($("student-profile-section")) $("student-profile-section").hidden = nonStudent;
  if ($("student-legacy-apply")) $("student-legacy-apply").hidden = nonStudent;
  if ($("apps-grid")) $("apps-grid").classList.toggle("single-col", nonStudent);
  if ($("reviewer-panel")) $("reviewer-panel").hidden = role !== "reviewer";
  if ($("reviewer-source-box")) $("reviewer-source-box").hidden = Boolean(role === "reviewer" && user?.trusted_curator === false);
  if ($("admin-panel")) $("admin-panel").hidden = role !== "admin";
  const navHoSo = document.querySelector('.main-nav a[data-view="ho-so"]');
  if (navHoSo) {
    navHoSo.hidden = role === "admin";
    navHoSo.textContent = role === "reviewer" ? "Quản lý tin & ứng viên" : "Hồ sơ của tôi";
  }
  const navApps = document.querySelector('.main-nav a[data-view="don-ung-tuyen"]');
  if (navApps) {
    navApps.textContent = role === "admin" ? "Quản trị & duyệt tin" : "Đơn ứng tuyển";
  }
}
function refreshRoleWorkspace(sGen = sessionGen) {
  if (!isAuthed()) return;
  if (user.role === "reviewer") {
    if (window.CK08Reviewer?.refresh) window.CK08Reviewer.refresh(sGen);
    else loadManagedJobs(sGen);
  } else if (user.role === "admin") {
    if (window.CK08Admin?.refresh) window.CK08Admin.refresh(sGen);
    else loadManagedJobs(sGen);
  }
}
function navigateTo(view) {
  if (!VIEWS.includes(view)) return;
  const targetHash = "#" + view;
  activeView = view;
  if (location.hash !== targetHash) history.replaceState(null, "", targetHash);
  renderView();
}
function jobKey(id, ver) { return `${String(id)}\0${Number(ver)}`; }
function cacheJobs(items) { for (const j of items || []) jobCache.set(jobKey(j.job_id, j.version), j); }
function abortActive() { if (reqCtrl) reqCtrl.abort(); reqCtrl = new AbortController(); return reqCtrl.signal; }
function clearRec() { recSeq++; $("rec-result").replaceChildren(); }
function compactText(str, max = 140) {
  const clean = String(str || "").replace(/\s+/g, " ").trim();
  return clean.length > max ? clean.slice(0, max - 1) + "…" : clean;
}
function detectExpLevel(text) {
  const m = String(text || "").match(/\b([1-9]\d?\+?\s*(?:năm|year|years|yr|yrs))\b/i);
  return m ? m[1] : "Newbie / Intern";
}
function extractExpTitles(cvText) {
  if (!cvText) return [];
  const EXP_H = /^(?:work experience|experience|selected projects|projects|personal projects|academic projects|kinh nghiệm(?: làm việc)?|dự án(?: tiêu biểu| cá nhân)?)(?:\s*\((?:continued|tiếp theo)\))?$/i;
  const ANY_H = /^[A-ZÀ-Ỹ][A-ZÀ-Ỹ0-9 &/()\-]{2,42}$/;
  const lines = cvText.split("\n").map((l) => l.trim());
  const titles = [];
  let inExp = false, inProj = false, projCount = 0, prevWasBullet = false, prevEnded = true;
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!line) { prevWasBullet = false; prevEnded = true; continue; }
    if (EXP_H.test(line)) {
      inExp = true;
      inProj = /project|dự án/i.test(line);
      prevWasBullet = false; prevEnded = true;
      continue;
    }
    if (ANY_H.test(line)) { inExp = false; inProj = false; continue; }
    if (!inExp) continue;
    if (/^[-*•]\s+/.test(line)) { prevWasBullet = true; prevEnded = /[.!?]$/.test(line); continue; }
    if (prevWasBullet && !prevEnded) { prevEnded = /[.!?]$/.test(line); continue; }
    const next = (lines[i + 1] || "");
    const next2 = (lines[i + 2] || "");
    const looksLikeEntry = line.length <= 85 && !/[.!?]$/.test(line)
      && (/^[-*•]\s+/.test(next) || /^[-*•]\s+/.test(next2));
    if (looksLikeEntry) {
      if (inProj) {
        if (projCount >= 2) continue;
        projCount++;
      }
      const sub = (!/^[-*•]\s+/.test(next) && next && next.length <= 70 && !/[.!?]$/.test(next)) ? next : "";
      titles.push(sub ? `${line} — ${sub}` : line);
      if (sub) i++;
      prevWasBullet = false; prevEnded = true;
    }
  }
  return titles.slice(0, 3);
}

function splitMajorAndDegree(rawMajor) {
  const cv = currentCv();
  const certRe = /\b(?:IELTS|TOEIC|TOEFL|AWS|Azure|GCP|CCNA|Cisco|JLPT|HSK|TOPIK|PMP|CompTIA|MOS|IC3|Certificate|Certification|Chứng chỉ|Bằng)\b/i;
  const certLines = cv && cv.text
    ? cv.text.split("\n").map((l) => l.replace(/^[-*•]\s*/, "").trim())
        .filter((l) => l && l.length <= 120 && certRe.test(l) && !/^(?:education|certifications?|chứng chỉ|học vấn)/i.test(l))
    : [];
  const lines = String(rawMajor || "").split("\n").map((l) => l.trim()).filter(Boolean);
  const first = lines[0] || "";
  const extra = lines.slice(1);
  let major = first, degParts = [];
  const m = first.match(/^((?:B\.?S\.?c?\.?|B\.?Eng\.?|B\.?A\.?|M\.?S\.?c?\.?|Bachelor(?:'s)?|Master(?:'s)?|Cử nhân|Kỹ sư|Thạc sĩ))\s+(?:of|in|ngành)?\s*(.+)$/i);
  if (m) {
    let deg = m[1].trim();
    major = m[2].trim();
    const prog = major.match(/,\s*(in progress|expected[^,]*|đang theo học.*)$/i);
    if (prog) {
      deg = `${deg} (${prog[1].trim()})`;
      major = major.slice(0, prog.index).trim();
    }
    degParts.push(deg);
  }
  const seen = new Set(degParts.map((s) => s.toLowerCase()));
  for (const item of [...extra, ...certLines]) {
    const key = item.toLowerCase();
    if (!seen.has(key) && key !== major.toLowerCase()) { seen.add(key); degParts.push(item); }
  }
  return { major, degreeList: degParts };
}

function renderOrgList(major, cvText) {
  const items = [];
  if (major) items.push(major);
  if (cvText) {
    const EXP_H = /^(?:work experience|experience|kinh nghiệm(?: làm việc)?)$/i;
    const ANY_H = /^[A-ZÀ-Ỹ][A-ZÀ-Ỹ0-9 &/()\-]{2,42}$/;
    const lines = cvText.split("\n").map((l) => l.trim());
    let inExp = false;
    for (let i = 0; i < lines.length; i++) {
      const l = lines[i];
      if (!l) continue;
      if (EXP_H.test(l)) { inExp = true; continue; }
      if (ANY_H.test(l)) { inExp = false; continue; }
      if (!inExp || /^[-*•]\s+/.test(l)) continue;
      const next = lines[i + 1] || "";
      if (l.length <= 70 && !/[.!?]$/.test(l) && /^[-*•]\s+/.test(next)) {
        if (!items.some((x) => x.toLowerCase() === l.toLowerCase())) items.push(l);
      }
    }
  }
  if (!items.length) return el("p", "Chưa có thông tin", "muted");
  const ul = el("ul", null, "bullet-list");
  for (const it of items) ul.append(el("li", it));
  return ul;
}

function renderDegreeList(items) {
  const ul = el("ul", null, "bullet-list");
  for (const item of items) ul.append(el("li", item));
  return ul;
}

function renderExpContent(val, isOverride) {
  const cv = currentCv();
  if (!isOverride && cv) {
    const titles = extractExpTitles(cv.text);
    if (titles.length) {
      const ul = el("ul", null, "bullet-list");
      for (const t of titles) ul.append(el("li", t));
      return ul;
    }
  }
  return formatFieldContent(val);
}

function renderHomeProfile(profile, note, isOverride = false) {
  const box = $("home-profile-summary");
  box.replaceChildren();
  const cv = currentCv();
  if (!cv && !profile) {
    box.append(el("p", "Chưa có CV nào. Vào mục Hồ sơ của tôi để thêm CV và nhận gợi ý việc làm.", "muted"));
    return;
  }
  if (cv) box.append(el("p", `${cv.title} (v${cv.version})`, "muted"));
  if (profile) {
    const wrap = el("div", null, "profile-cards");
    for (const key of Object.keys(FIELD_LABELS)) {
      if (key === "major") {
        const { major, degreeList } = splitMajorAndDegree(profile.major);
        const card = el("div", null, "profile-field");
        card.append(el("div", "Trường / Đơn vị từng học & làm", "profile-field-label"), renderOrgList(major, cv?.text));
        wrap.append(card);
        if (degreeList.length) {
          const degCard = el("div", null, "profile-field");
          degCard.append(el("div", "Bằng cấp / Chứng chỉ", "profile-field-label"), renderDegreeList(degreeList));
          wrap.append(degCard);
        }
        continue;
      }
      const card = el("div", null, "profile-field");
      const head = el("div", null, "profile-field-head");
      head.append(el("div", FIELD_LABELS[key], "profile-field-label"));
      if (key === "experience") head.append(el("span", detectExpLevel(profile[key]), "badge"));
      card.append(head, key === "experience" ? renderExpContent(profile[key], isOverride) : formatFieldContent(profile[key]));
      wrap.append(card);
    }
    box.append(wrap);
  }
  if (note) box.append(el("p", note, "muted"));
}
function clearProfile() {
  cvSeq++;
  $("live-rec-form").reset();
  $("live-rec-form").hidden = true;
  $("profile-summary").replaceChildren(el("p", "Thêm hoặc chọn một CV để hệ thống tự động điền thông tin từ CV.", "muted"));
  renderHomeProfile(null, "");
}
function invalidateConfirm() { pendingConfirm = null; if ($("confirmation").open) $("confirmation").close(); }
function currentCv() { return documents.find((d) => d.kind === "cv" && d.id === Number(selectedCvId)) || null; }
function draftKey(cv) { return cv ? `${cv.id}:${cv.version}` : ""; }

async function api(path, options = {}, signal, sGen = sessionGen) {
  if (sGen !== sessionGen) throw staleErr();
  if (!token && authMode !== "cookie") throw new Error("Bạn cần đăng nhập trước.");
  const method = String(options.method || "GET").toUpperCase();
  const headers = { ...(options.headers || {}) };
  if (token) headers.Authorization = "Bearer " + token;
  if (authMode === "cookie" && csrfToken && !["GET", "HEAD", "OPTIONS"].includes(method)) {
    headers["X-CSRF-Token"] = csrfToken;
  }
  let res;
  try { res = await fetch("/api/v1" + path, { ...options, headers, credentials: "same-origin", signal }); }
  catch (err) {
    if (err.name === "AbortError" || sGen !== sessionGen) throw staleErr();
    throw new Error("Mất kết nối. Vui lòng thử lại.");
  }
  if (sGen !== sessionGen) throw staleErr();
  const data = await res.json();
  if (sGen !== sessionGen) throw staleErr();
  if (!res.ok) {
    const e = new Error(MESSAGES[data.error?.code] || data.error?.message || "Chưa thực hiện được thao tác này.");
    e.code = data.error?.code;
    throw e;
  }
  return data;
}
function postJson(path, body, signal, sGen = sessionGen) {
  return api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }, signal, sGen);
}

function formatPay(pay) {
  if (!pay || pay.status === "not_stated") return "Chưa nêu mức lương";
  if (pay.status === "negotiable") return "Thỏa thuận";
  const fmt = (n) => (pay.currency === "VND" ? VND.format(n) + " đ" : String(n));
  const unit = pay.period === "month" ? "/tháng" : "";
  if (pay.min_amount != null && pay.max_amount != null) return `${fmt(pay.min_amount)} – ${fmt(pay.max_amount)}${unit}`;
  if (pay.min_amount != null) return `Từ ${fmt(pay.min_amount)}${unit}`;
  if (pay.max_amount != null) return `Đến ${fmt(pay.max_amount)}${unit}`;
  return "Chưa nêu mức lương";
}

function renderView() {
  const hash = (location.hash || "").slice(1);
  if (VIEWS.includes(hash)) activeView = hash;
  if (user?.role === "admin" && activeView === "ho-so") {
    activeView = "don-ung-tuyen";
    if (location.hash !== "#don-ung-tuyen") history.replaceState(null, "", "#don-ung-tuyen");
  }
  document.querySelectorAll("[data-view-panel]").forEach((s) => { s.hidden = s.dataset.viewPanel !== activeView; });
  document.querySelectorAll(".main-nav a").forEach((a) => {
    if (a.dataset.view === activeView) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  syncRoleVisibility();
  if (isAuthed() && activeView === "don-ung-tuyen") {
    loadApplications(sessionGen);
    if (user?.role === "student") { loadStudentDrafts(sessionGen); loadStudentSurveys(sessionGen); }
    if (user?.role === "admin" || user?.role === "reviewer") refreshRoleWorkspace(sessionGen);
  } else if (isAuthed() && activeView === "ho-so" && user?.role === "reviewer") {
    refreshRoleWorkspace(sessionGen);
  }
}

function fillSelect(select, rows, keepId) {
  select.replaceChildren();
  for (const r of rows) {
    const opt = el("option", `#${r.id} · ${r.title} (v${r.version})`);
    opt.value = String(r.id);
    select.append(opt);
  }
  if (keepId && rows.some((r) => r.id === Number(keepId))) select.value = String(keepId);
}

function renderCvTextInto(sheet, text) {
  sheet.replaceChildren();
  if (!text) return;
  const lines = String(text).split("\n");
  let ul = null;
  const flushUl = () => { if (ul) { sheet.append(ul); ul = null; } };
  lines.forEach((raw, idx) => {
    const line = raw.trim();
    if (!line) { flushUl(); return; }
    if (idx === 0) { flushUl(); sheet.append(el("div", line, "cv-sheet-title")); return; }
    const isHeading = line.length <= 42 && (line === line.toUpperCase() && /[A-ZÀ-Ỹ]/.test(line));
    if (isHeading) { flushUl(); sheet.append(el("div", line, "cv-sheet-heading")); return; }
    if (/^[-*•]\s+/.test(line)) {
      if (!ul) ul = el("ul", null, "bullet-list");
      ul.append(el("li", line.replace(/^[-*•]\s+/, "")));
      return;
    }
    if (ul && ul.lastChild) {
      ul.lastChild.textContent += " " + line;
      return;
    }
    flushUl();
    sheet.append(el("p", line));
  });
  flushUl();
}

function renderCvSheet(cv) {
  const frame = $("pdf-viewer"), sheet = $("cv-sheet");
  const pdfUrl = cv ? cvPdfUrls.get(draftKey(cv)) : null;
  if (pdfUrl) {
    frame.src = pdfUrl; frame.hidden = false; sheet.hidden = true; sheet.replaceChildren(); return;
  }
  frame.hidden = true; frame.removeAttribute("src");
  if (!cv || !cv.text) { sheet.hidden = true; sheet.replaceChildren(); return; }
  sheet.hidden = false;
  renderCvTextInto(sheet, cv.text);
}

function syncCvEditors() {
  const cv = currentCv();
  $("reanalyze-btn").hidden = !cv;
  $("conflict-banner").hidden = true;
  if ($("add-cv-box")) $("add-cv-box").open = !cv;
  if (!cv) {
    $("cv-version-meta").textContent = isAuthed() ? "Chưa có CV" : "";
    $("cv-version-meta").hidden = !isAuthed();
    $("preview").textContent = "";
    renderCvSheet(null);
    $("edit-cv-title").value = ""; $("edit-cv-text").value = ""; $("replace-cv-title").value = "";
    return;
  }
  const saved = drafts.get(draftKey(cv));
  $("cv-version-meta").textContent = `CV #${cv.id} · Phiên bản ${cv.version}`;
  $("cv-version-meta").hidden = false;
  $("preview").textContent = cv.text;
  renderCvSheet(cv);
  $("edit-cv-title").value = saved ? saved.title : cv.title;
  $("edit-cv-text").value = saved ? saved.text : cv.text;
  $("replace-cv-title").value = cv.title;
}

function isEditorDirty() {
  const cv = currentCv();
  return Boolean(cv && ($("edit-cv-title").value !== cv.title || $("edit-cv-text").value !== cv.text));
}

function appendJobDetails(box, job, includeMeta = false) {
  const body = el("div", null, "job-detail-body");
  if (includeMeta) {
    const meta = el("div", null, "job-meta");
    meta.append(el("span", job.location || "Chưa nêu địa điểm"),
      el("span", job.job_type === "internship" ? "Thực tập" : job.job_type, "badge"), el("span", formatPay(job.salary)));
    body.append(meta);
  }
  if (job.description) {
    const b = el("div", null, "job-detail-block");
    b.append(el("div", "Mô tả công việc", "job-detail-label"), el("p", job.description));
    body.append(b);
  }
  if (job.requirements) {
    const b = el("div", null, "job-detail-block");
    b.append(el("div", "Yêu cầu ứng viên", "job-detail-label"), el("p", job.requirements));
    body.append(b);
  }
  if (job.expires_at) {
    const foot = el("div", null, "job-detail-foot");
    foot.append(el("span", "Hạn nộp: " + DATE_FMT.format(new Date(job.expires_at))));
    body.append(foot);
  }
  box.append(body);
}

async function findCatalogJob(jobId, version, sGen) {
  const key = jobKey(jobId, version);
  if (jobCache.has(key)) return jobCache.get(key);
  if (!isAuthed()) return null;
  const limit = 50;
  for (let offset = 0; ; offset += limit) {
    const data = await api(`/jobs?limit=${limit}&offset=${offset}`, {}, undefined, sGen);
    if (sGen !== sessionGen) throw staleErr();
    cacheJobs(data.items);
    if (jobCache.has(key)) return jobCache.get(key);
    if (!data.items.length || offset + data.items.length >= data.total) return null;
  }
}

function selectedModalCv() {
  const id = Number($("job-modal-cv")?.value || selectedCvId);
  return documents.find((d) => d.kind === "cv" && d.id === id) || currentCv();
}

function syncJobModalApplyBtn() {
  const btn = $("job-apply-trigger");
  const draftBtn = $("job-save-draft");
  const isManager = Boolean(user && user.role !== "student");
  btn.hidden = isManager;
  if (draftBtn) draftBtn.hidden = !(isAuthed() && user?.role === "student");
  if (isManager) return;
  const already = activeModalJob && appliedJobs.has(jobKey(activeModalJob.job_id, activeModalJob.version));
  if (already) {
    btn.disabled = true;
    btn.textContent = "Đã ứng tuyển ✓";
    if (draftBtn) draftBtn.hidden = true;
    return;
  }
  btn.disabled = false;
  const cv = selectedModalCv();
  btn.textContent = !isAuthed() ? "Đăng nhập để ứng tuyển" : (cv ? `Ứng tuyển bằng CV: ${cv.title} (v${cv.version})` : "Vào Hồ sơ để thêm CV trước");
}

function openJobModal(job) {
  activeModalJob = job;
  $("job-modal-title").textContent = job.title;
  $("job-modal-employer").textContent = job.employer;
  $("job-modal-confirm").hidden = true;
  $("job-modal-feedback").textContent = "";
  const body = $("job-modal-body");
  body.replaceChildren();
  const grid = el("div", null, "job-meta-grid");
  const addMeta = (label, val) => {
    const box = el("div", null, "job-meta-item");
    box.append(el("strong", label), el("span", val));
    grid.append(box);
  };
  addMeta("Địa điểm", job.location || "Chưa nêu");
  addMeta("Hình thức", `${job.job_type === "internship" ? "Thực tập" : job.job_type}${job.work_mode ? " · " + job.work_mode : ""}`);
  addMeta("Mức lương", formatPay(job.salary));
  addMeta("Hạn nộp", job.expires_at ? DATE_FMT.format(new Date(job.expires_at)) : "Chưa nêu");
  if (job.allowance && job.allowance.status !== "not_stated") addMeta("Phụ cấp", formatPay(job.allowance));
  if (job.fee) addMeta("Phí ứng tuyển", job.fee.status === "no" ? "Không thu phí" : (job.fee.note || "Cần xác minh"));
  body.append(grid);
  if (job.description) {
    const b = el("div", null, "job-detail-block");
    b.append(el("div", "Mô tả công việc", "job-detail-label"), el("p", job.description));
    body.append(b);
  }
  if (job.requirements) {
    const b = el("div", null, "job-detail-block");
    b.append(el("div", "Yêu cầu ứng viên", "job-detail-label"), el("p", job.requirements));
    body.append(b);
  }
  const cvs = documents.filter((d) => d.kind === "cv");
  const wrap = $("job-modal-cv-wrap");
  if (isAuthed() && user?.role === "student" && cvs.length) {
    fillSelect($("job-modal-cv"), cvs, selectedCvId);
    wrap.hidden = false;
  } else {
    $("job-modal-cv").replaceChildren();
    wrap.hidden = true;
  }
  pendingCatalogConfirm = null;
  syncJobModalApplyBtn();
  $("job-detail-dialog").showModal();
}

function showRec(data) {
  const box = $("rec-result");
  const sGen = sessionGen, myRec = recSeq, mySel = selGen;
  box.replaceChildren();
  if (!data || typeof data !== "object" || data.status === "embedding_unavailable") {
    box.append(el("p", "Tạm thời chưa tải được gợi ý. Bạn vui lòng thử lại sau.")); return;
  }
  if (data.status === "profile_incomplete") {
    const miss = (data.missing || []).map((k) => MISSING_LABELS[k]).filter(Boolean);
    box.append(el("p", miss.length ? `Vui lòng bổ sung ${miss.join(" và ")} để nhận gợi ý.` : "Vui lòng bổ sung thông tin hồ sơ để nhận gợi ý."));
    $("live-rec-form").hidden = false; return;
  }
  if (data.status === "no_match" || data.status === "no_eligible_jobs" || !Array.isArray(data.results) || !data.results.length) {
    box.append(el("p", "Chưa có vị trí phù hợp với hồ sơ hiện tại.")); return;
  }
  for (const item of data.results) {
    const card = el("article", null, "job-card");
    const head = el("div", null, "job-card-head");
    const titleWrap = el("div");
    titleWrap.append(el("h3", `Hạng ${item.rank} · ${item.title}`), el("p", item.employer, "muted"));
    if (appliedJobs.has(jobKey(item.job_id, item.version))) titleWrap.append(el("span", "Đã ứng tuyển ✓", "badge"));
    const detailBtn = el("button", "Xem chi tiết & ứng tuyển", "btn secondary");
    detailBtn.type = "button";
    detailBtn.onclick = async () => {
      detailBtn.disabled = true;
      try {
        const job = await findCatalogJob(item.job_id, item.version, sGen);
        if (sGen !== sessionGen || myRec !== recSeq || mySel !== selGen) return;
        if (job) openJobModal(job);
        else setStatus("Tin tuyển dụng này hiện không còn trong danh mục đã duyệt hoặc đã hết hạn.");
      } catch (err) {
        if (!err.stale) setStatus(err.message);
      } finally { detailBtn.disabled = false; }
    };
    head.append(titleWrap, detailBtn);
    card.append(head);
    // A-05: Render honest text similarity & grounded/insufficient/unavailable explanation status
    const scoreLine = el("div", null, "job-meta");
    if (typeof item.similarity === "number") {
      scoreLine.append(el("span", `Độ tương đồng văn bản: ${item.similarity.toFixed(3)} (không phải xác suất trúng tuyển)`, "muted"));
    }
    const expSt = item.explanation_status || "unavailable";
    const statusBadge = expSt === "grounded"
      ? el("span", "Có căn cứ trích dẫn", "badge ok")
      : expSt === "insufficient_evidence"
        ? el("span", "Chưa đủ căn cứ giải thích", "badge warn")
        : el("span", "Lý do chưa sẵn sàng", "badge");
    scoreLine.append(statusBadge);
    card.append(scoreLine);
    const reasonBox = el("div", null, "reason-box");
    if (expSt === "grounded" && item.reason) {
      reasonBox.append(el("p", item.reason));
      const profEx = item.evidence?.profile?.excerpt;
      const jobEx = item.evidence?.job?.excerpt;
      if (profEx || jobEx) {
        reasonBox.append(el("small", `Trích đoạn — Hồ sơ: “${profEx || "—"}” · Tin: “${jobEx || "—"}”`, "muted"));
      }
    } else if (expSt === "insufficient_evidence") {
      reasonBox.append(el("p", item.reason || "Chưa đủ căn cứ trích dẫn trực tiếp để giải thích gợi ý này.", "muted"));
    } else {
      reasonBox.append(el("p", item.reason || "Lý do gợi ý tạm chưa sẵn sàng.", "muted"));
    }
    card.append(reasonBox);
    const det = el("details");
    det.append(el("summary", "Xem yêu cầu"));
    const body = el("div", null, "rec-details");
    det.append(body);
    det.addEventListener("toggle", async () => {
      if (!det.open || det.dataset.loaded) return;
      det.dataset.loaded = "loading";
      body.replaceChildren(el("p", "Đang tải yêu cầu tuyển dụng…", "muted"));
      try {
        const job = await findCatalogJob(item.job_id, item.version, sGen);
        if (sGen !== sessionGen || myRec !== recSeq || mySel !== selGen) return;
        body.replaceChildren();
        if (job && String(job.job_id) === String(item.job_id) && Number(job.version) === Number(item.version)) {
          appendJobDetails(body, job, true);
        } else {
          body.append(el("p", "Tin tuyển dụng này hiện không còn trong danh mục đã duyệt hoặc đã hết hạn.", "muted"));
        }
        det.dataset.loaded = "done";
      } catch (err) {
        if (err.stale || sGen !== sessionGen || myRec !== recSeq || mySel !== selGen) return;
        delete det.dataset.loaded;
        body.replaceChildren(el("p", err.message, "muted"));
      }
    });
    card.append(det);
    box.append(card);
  }
}

async function runRecommendations(profile, signal, sGen = sessionGen, mySel = selGen) {
  const seq = ++recSeq;
  $("rec-result").replaceChildren(el("p", "Đang tìm gợi ý việc làm…", "muted"));
  try {
    const data = await postJson("/recommendations", profile, signal, sGen);
    if (sGen !== sessionGen || mySel !== selGen || seq !== recSeq) return;
    showRec(data);
  } catch (err) {
    if (err.stale || err.name === "AbortError" || sGen !== sessionGen || mySel !== selGen || seq !== recSeq) return;
    $("rec-result").replaceChildren(el("p", "Tạm thời chưa tải được gợi ý. Bạn vui lòng thử lại sau."));
  }
}

function formatFieldContent(val) {
  if (!val) return el("p", "Chưa có thông tin", "muted");
  const normalized = String(val).replace(/\s*\n\s*/g, " ").trim();
  const parts = normalized.split(/\s*•\s*/).map((s) => s.trim()).filter(Boolean);
  if (parts.length >= 2) {
    const ul = el("ul", null, "bullet-list");
    for (const part of parts) ul.append(el("li", part));
    return ul;
  }
  return el("p", normalized);
}

function openProfileFieldEditor(fieldKey) {
  $("live-rec-form").hidden = false;
  const input = $(fieldKey);
  if (input) { input.focus(); input.scrollIntoView({ behavior: "smooth", block: "center" }); }
}

function renderProfileSummary(data, isOverride = false) {
  const box = $("profile-summary");
  box.replaceChildren();
  const excerpts = [];
  for (const key of Object.keys(FIELD_LABELS)) {
    const val = data.profile?.[key] || "";
    $(key).value = val;
    if (key === "major") {
      const { major, degreeList } = splitMajorAndDegree(val);
      const card = el("div", null, "profile-field");
      const head = el("div", null, "profile-field-head");
      const editBtn = el("button", val ? "Sửa" : "Bổ sung", "field-edit-btn");
      editBtn.type = "button";
      editBtn.onclick = () => openProfileFieldEditor(key);
      head.append(el("div", "Trường / Đơn vị từng học & làm", "profile-field-label"), editBtn);
      card.append(head, renderOrgList(major, currentCv()?.text));
      box.append(card);
      if (degreeList.length) {
        const degCard = el("div", null, "profile-field");
        degCard.append(el("div", "Bằng cấp / Chứng chỉ", "profile-field-label"), renderDegreeList(degreeList));
        box.append(degCard);
      }
      if (val && data.evidence?.[key]) excerpts.push(`${FIELD_LABELS[key]} (v${data.cv_version}): “${data.evidence[key]}”`);
      continue;
    }
    const card = el("div", null, "profile-field");
    const head = el("div", null, "profile-field-head");
    const leftHead = el("div", null, "actions");
    leftHead.append(el("div", FIELD_LABELS[key], "profile-field-label"));
    if (key === "experience") leftHead.append(el("span", detectExpLevel(val), "badge"));
    const editBtn = el("button", val ? "Sửa" : "Bổ sung", "field-edit-btn");
    editBtn.type = "button";
    editBtn.onclick = () => openProfileFieldEditor(key);
    head.append(leftHead, editBtn);
    card.append(head, key === "experience" ? renderExpContent(val, isOverride) : formatFieldContent(val));
    box.append(card);
    if (val && data.evidence?.[key]) excerpts.push(`${FIELD_LABELS[key]} (v${data.cv_version}): “${data.evidence[key]}”`);
  }
  if (excerpts.length) {
    const det = el("details", null, "evidence-box");
    det.append(el("summary", "Xem trích đoạn từ CV"));
    for (const line of excerpts) det.append(el("p", line));
    box.append(det);
  }
  let note = "";
  if (isOverride) {
    note = "Đang áp dụng thông tin bạn vừa chỉnh sửa cho phiên tìm việc này (không thay đổi CV đã lưu).";
    $("live-rec-form").hidden = true;
  } else if (data.status === "needs_information") {
    const miss = (data.missing || []).map((k) => MISSING_LABELS[k]).filter(Boolean);
    note = miss.length ? `Cần bổ sung ${miss.join(" và ")} để gợi ý việc làm.` : "Một số mục cần chỉnh gọn trước khi tìm gợi ý.";
    $("live-rec-form").hidden = false;
  } else if (data.status === "analysis_unavailable") {
    note = "Chưa thể đọc tự động toàn bộ CV này (dịch vụ tạm bận hoặc nội dung vượt giới hạn). Bạn có thể thử đọc lại hoặc bổ sung các mục còn thiếu.";
    $("live-rec-form").hidden = false;
  } else {
    $("live-rec-form").hidden = true;
  }
  if (note) box.append(el("p", note, "muted"));
  renderHomeProfile(data.profile, note, isOverride);
}

async function analyzeAndRecommend(cvId, sGen = sessionGen, mySel = selGen) {
  if (sGen !== sessionGen || mySel !== selGen || Number(cvId) !== Number(selectedCvId)) return;
  const seq = ++cvSeq;
  const signal = abortActive();
  clearRec();
  $("profile-summary").replaceChildren(el("p", "Đang đọc CV…", "muted"));
  renderHomeProfile(null, "Đang đọc CV…");
  try {
    const data = await postJson("/profiles/from-cv", { cv_id: Number(cvId) }, signal, sGen);
    if (sGen !== sessionGen || mySel !== selGen || seq !== cvSeq) return;
    renderProfileSummary(data);
    if (data.status === "ready") await runRecommendations(data.profile, signal, sGen, mySel);
  } catch (err) {
    if (err.stale || err.name === "AbortError" || sGen !== sessionGen || mySel !== selGen || seq !== cvSeq) return;
    $("profile-summary").replaceChildren(el("p", err.message));
    renderHomeProfile(null, err.message);
  }
}

function renderCatalog() {
  const items = jobsState.items || [];
  const start = jobsState.total ? jobsState.offset + 1 : 0;
  const end = jobsState.offset + items.length;
  $("catalog-count").textContent = jobsState.total
    ? `Hiển thị ${start}–${end} / ${jobsState.total} tin đang mở.`
    : "Không có tin tuyển dụng phù hợp bộ lọc hiện tại.";
  $("jobs-prev").disabled = jobsState.offset <= 0;
  $("jobs-next").disabled = jobsState.offset + jobsState.limit >= jobsState.total;
  $("jobs-page-info").textContent = jobsState.total ? `Trang ${Math.floor(jobsState.offset / jobsState.limit) + 1}` : "";
  const list = $("catalog-list");
  list.replaceChildren();
  if (!items.length) { list.append(el("p", "Không có tin tuyển dụng phù hợp bộ lọc hiện tại.", "muted")); return; }
  for (const job of items) {
    const card = el("article", null, "job-card");
    const head = el("div", null, "job-card-head");
    const titleBox = el("div");
    titleBox.append(el("h3", job.title));
    if (appliedJobs.has(jobKey(job.job_id, job.version))) titleBox.append(el("span", "Đã ứng tuyển ✓", "badge"));
    head.append(titleBox);
    const openBtn = el("button", user && user.role !== "student" ? "Xem chi tiết" : "Xem chi tiết & ứng tuyển", "btn secondary");
    openBtn.type = "button";
    openBtn.onclick = () => openJobModal(job);
    head.append(openBtn);
    card.append(head);
    const meta = el("div", null, "job-meta");
    meta.append(el("span", job.employer), el("span", job.location || "Chưa nêu địa điểm"),
      el("span", job.job_type === "internship" ? "Thực tập" : job.job_type, "badge"), el("span", formatPay(job.salary)));
    card.append(meta);
    const det = el("details");
    det.append(el("summary", "Xem yêu cầu"));
    appendJobDetails(det, job, false);
    card.append(det);
    list.append(card);
  }
}

async function publicGet(path, signal, sGen = sessionGen) {
  if (sGen !== sessionGen) throw staleErr();
  let res;
  try { res = await fetch("/api/v1" + path, { signal }); }
  catch (err) {
    if (err.name === "AbortError" || sGen !== sessionGen) throw staleErr();
    throw new Error("Mất kết nối. Vui lòng thử lại.");
  }
  if (sGen !== sessionGen) throw staleErr();
  const data = await res.json();
  if (sGen !== sessionGen) throw staleErr();
  if (!res.ok) throw new Error(MESSAGES[data.error?.code] || "Chưa tải được dữ liệu.");
  return data;
}

async function refreshAppliedJobs(sGen = sessionGen) {
  if (!isAuthed() || user?.role !== "student") return;
  try {
    const data = await api("/job-applications?limit=100", {}, undefined, sGen);
    if (sGen !== sessionGen) return;
    appliedJobs = new Set((data.items || []).map((a) => jobKey(a.job_id, a.job_version)));
    renderCatalog();
  } catch { /* ignore background badge refresh error */ }
}

async function loadStudentDrafts(sGen = sessionGen) {
  const wrap = $("student-drafts-wrap"), list = $("student-drafts-list");
  if (!wrap || !list) return;
  if (!isAuthed() || user?.role !== "student") { wrap.hidden = true; list.replaceChildren(); return; }
  try {
    const data = await api("/application-drafts?limit=50", {}, undefined, sGen);
    if (sGen !== sessionGen) return;
    const items = (data.items || []).filter((d) => d.status === "draft");
    list.replaceChildren();
    wrap.hidden = items.length === 0;
    for (const d of items) {
      const card = el("article", null, "job-card");
      const head = el("div", null, "job-card-head");
      const info = el("div");
      info.append(el("h3", `Nháp đơn · ${d.job_id} (v${d.job_version})`),
        el("p", `CV #${d.cv_id}${d.note ? " · " + d.note : ""}`, "muted"));
      head.append(info, el("span", "Bản nháp (chưa gửi)", "badge warn"));
      card.append(head);
      const actions = el("div", null, "actions");
      const openBtn = el("button", "Mở tin để xác nhận gửi", "btn primary");
      openBtn.type = "button";
      openBtn.onclick = async () => {
        const job = await findCatalogJob(d.job_id, d.job_version, sessionGen);
        if (job) { selectedCvId = d.cv_id; openJobModal(job); }
        else setStatus("Tin tuyển dụng này hiện không còn mở.");
      };
      const delBtn = el("button", "Xóa nháp", "btn secondary");
      delBtn.type = "button";
      delBtn.onclick = (ev) => withBusy(ev.currentTarget, async (sg) => {
        await api(`/application-drafts/${d.id}`, { method: "DELETE" }, undefined, sg);
        if (sg === sessionGen) { setStatus("Đã xóa bản nháp đơn."); await loadStudentDrafts(sg); }
      });
      actions.append(openBtn, delBtn);
      card.append(actions);
      list.append(card);
    }
  } catch { /* ignore */ }
}

async function loadStudentSurveys(sGen = sessionGen) {
  const wrap = $("student-surveys-wrap"), list = $("student-surveys-list");
  if (!wrap || !list) return;
  if (!isAuthed() || user?.role !== "student") { wrap.hidden = true; list.replaceChildren(); return; }
  try {
    const data = await api("/survey-rounds?limit=20", {}, undefined, sGen);
    if (sGen !== sessionGen) return;
    const items = data.items || [];
    list.replaceChildren();
    wrap.hidden = items.length === 0;
    for (const r of items) {
      const card = el("article", null, "job-card");
      card.append(el("h3", `${r.title} (${r.code})`),
        el("p", `Khóa: ${r.cohort} · Mốc: ${r.snapshot_date} · Hạn: ${DATE_FMT.format(new Date(r.deadline_at * 1000))}`, "muted"));
      if (r.my_latest_response) {
        const lbl = { employed: "Có việc", unemployed: "Chưa có việc", unknown: "Chưa rõ" }[r.my_latest_response.employment_status] || r.my_latest_response.employment_status;
        card.append(el("p", `Phản hồi gần nhất (#${r.my_latest_response.receipt_seq}): ${lbl}`, "muted"));
      }
      if (r.status === "open") {
        const row = el("div", null, "actions");
        const sel = el("select", null, "status-select");
        sel.setAttribute("aria-label", `Tình trạng việc làm cho đợt ${r.code}`);
        for (const [val, label] of [["employed", "Có việc"], ["unemployed", "Chưa có việc"], ["unknown", "Chưa rõ"]]) {
          const opt = el("option", label); opt.value = val; sel.append(opt);
        }
        const sendBtn = el("button", "Gửi phản hồi khảo sát", "btn primary");
        sendBtn.type = "button";
        sendBtn.onclick = (ev) => withBusy(ev.currentTarget, async (sg) => {
          const res = await postJson(`/survey-rounds/${r.id}/responses`, { employment_status: sel.value }, undefined, sg);
          if (sg === sessionGen) {
            setStatus(`Đã ghi nhận phản hồi #${res.receipt_seq} cho đợt ${r.code}.`);
            await loadStudentSurveys(sg);
          }
        });
        row.append(sel, sendBtn);
        card.append(row);
      } else {
        card.append(el("span", "Đợt khảo sát đã đóng", "badge"));
      }
      list.append(card);
    }
  } catch { /* ignore */ }
}

const CITY_PATTERNS = [
  ["Hà Nội", /hà nội|ha noi|\bhn\b/i],
  ["TP. Hồ Chí Minh", /hồ chí minh|ho chi minh|tp\.?\s*hcm|\bhcm\b|sài gòn|sai gon/i],
  ["Đà Nẵng", /đà nẵng|da nang/i],
  ["Hải Phòng", /hải phòng|hai phong/i],
  ["Cần Thơ", /cần thơ|can tho/i],
  ["Bình Dương", /bình dương|binh duong/i],
  ["Đồng Nai", /đồng nai|dong nai/i],
  ["Bắc Ninh", /bắc ninh|bac ninh/i],
  ["Hưng Yên", /hưng yên|hung yen/i],
  ["Huế", /thừa thiên huế|\bhuế\b/i],
  ["Khánh Hòa", /khánh hòa|nha trang/i],
  ["Quảng Ninh", /quảng ninh|hạ long/i],
  ["Hải Dương", /hải dương|hai duong/i],
  ["Vĩnh Phúc", /vĩnh phúc|vinh phuc/i],
  ["Thái Nguyên", /thái nguyên|thai nguyen/i],
  ["Bà Rịa - Vũng Tàu", /vũng tàu|bà rịa/i],
  ["Long An", /long an/i],
  ["Bắc Giang", /bắc giang|bac giang/i],
  ["Thanh Hóa", /thanh hóa|thanh hoa/i],
  ["Nghệ An", /nghệ an|\bvinh\b/i],
  ["Toàn quốc", /toàn quốc|toan quoc/i],
];

function extractCities(raw) {
  const text = String(raw || "").trim();
  if (!text) return [];
  const found = CITY_PATTERNS.filter(([, re]) => re.test(text)).map(([name]) => name);
  if (found.length) return found;
  const tail = text.split(",").pop().trim();
  return tail ? [tail] : [text];
}

async function loadJobs(offset = 0, sGen = sessionGen) {
  const seq = ++jobSeq;
  try {
    const params = new URLSearchParams({ limit: String(jobsState.limit), offset: String(offset) });
    const q = $("job-search").value.trim(), loc = $("job-location").value;
    if (q) params.set("q", q);
    if (loc) params.set("location", loc);
    const endpoint = `${isAuthed() ? "/jobs" : "/public/jobs"}?${params.toString()}`;
    const data = isAuthed() ? await api(endpoint, {}, reqCtrl?.signal, sGen) : await publicGet(endpoint, reqCtrl?.signal, sGen);
    if (sGen !== sessionGen || seq !== jobSeq) return;
    jobsState = data;
    cacheJobs(data.items);
    for (const j of data.items) {
      if (j.location) for (const city of extractCities(j.location)) knownLocations.add(city);
    }
    const locs = [...knownLocations].sort((a, b) => a.localeCompare(b, "vi"));
    const prev = $("job-location").value;
    $("job-location").replaceChildren(el("option", "Tất cả địa điểm"));
    $("job-location").firstChild.value = "";
    for (const l of locs) { const o = el("option", l); o.value = l; $("job-location").append(o); }
    if (locs.includes(prev)) $("job-location").value = prev;
    renderCatalog();
  } catch (err) {
    if (err.stale || err.name === "AbortError" || sGen !== sessionGen || seq !== jobSeq) return;
    $("catalog-list").replaceChildren(el("p", err.message, "muted"));
  }
}

async function refreshDocuments(selectId, sGen = sessionGen, mySel = selGen) {
  invalidateConfirm();
  const data = await api("/documents?limit=100", {}, reqCtrl?.signal, sGen);
  if (sGen !== sessionGen || mySel !== selGen) return false;
  documents = data.items;
  const cvs = documents.filter((d) => d.kind === "cv");
  const jds = documents.filter((d) => d.kind === "jd");
  if (selectId && cvs.some((c) => c.id === Number(selectId))) selectedCvId = Number(selectId);
  else if (!cvs.some((c) => c.id === Number(selectedCvId))) selectedCvId = cvs[0]?.id || null;
  fillSelect($("cv-picker"), cvs, selectedCvId);
  fillSelect($("cv"), cvs, selectedCvId);
  fillSelect($("legacy-cv"), cvs, selectedCvId);
  fillSelect($("jd"), jds);
  syncCvEditors();
  return true;
}

function selectCv(cvId, runAuto = true) {
  if (isEditorDirty() && !confirm("Bạn có thay đổi chưa lưu trong trình sửa CV. Tiếp tục chuyển CV?")) {
    $("cv-picker").value = $("cv").value = $("legacy-cv").value = String(selectedCvId || "");
    return;
  }
  const mySel = ++selGen;
  selectedCvId = Number(cvId) || null;
  $("cv-picker").value = $("cv").value = $("legacy-cv").value = String(selectedCvId || "");
  invalidateConfirm();
  syncCvEditors();
  if (selectedCvId && runAuto && user?.role === "student") {
    const cv = currentCv();
    const ov = cv ? profileOverrides.get(draftKey(cv)) : null;
    if (ov) {
      cvSeq++;
      renderProfileSummary({ cv_version: cv.version, status: "ready", profile: ov, evidence: {}, missing: [] }, true);
      runRecommendations(ov, abortActive(), sessionGen, mySel);
    } else {
      analyzeAndRecommend(selectedCvId, sessionGen, mySel);
    }
  } else { clearProfile(); clearRec(); }
}

function resetAllSession() {
  sessionGen++; selGen++; jobSeq++;
  token = ""; csrfToken = ""; authMode = ""; user = null; documents = []; selectedCvId = null;
  pendingUpload = null; pendingCatalogConfirm = null;
  for (const u of cvPdfUrls.values()) URL.revokeObjectURL(u);
  cvPdfUrls.clear();
  drafts.clear(); profileOverrides.clear(); jobCache.clear(); appliedJobs.clear();
  setAuthError(""); setAuthError("", $("home-auth-error")); invalidateConfirm(); abortActive();
  for (const fid of [
    "upload-form", "edit-cv-form", "replace-pdf-form", "document-form", "question-form",
    "job-version-form", "home-login-form", "home-register-form", "home-token-form",
    "modal-login-form", "modal-register-form", "change-password-form",
  ]) if ($(fid)) $(fid).reset();
  if (window.CK08Reviewer?.reset) window.CK08Reviewer.reset();
  else if ($("reviewer-jobs-list")) $("reviewer-jobs-list").replaceChildren();
  if (window.CK08Admin?.reset) window.CK08Admin.reset();
  else if ($("admin-jobs-list")) $("admin-jobs-list").replaceChildren();
  clearProfile(); clearRec();
  if ($("token")) $("token").value = "";
  if ($("home-token")) $("home-token").value = "";
  $("identity").textContent = "Chưa đăng nhập";
  $("open-auth").hidden = false; $("logout").hidden = true;
  if ($("student-drafts-wrap")) $("student-drafts-wrap").hidden = true;
  if ($("student-surveys-wrap")) $("student-surveys-wrap").hidden = true;
  syncAuthBoxes();
  syncRoleVisibility();
  $("chart-wrap").hidden = true;
  $("pending-file-note").hidden = true;
  fillSelect($("cv-picker"), []); fillSelect($("cv"), []); fillSelect($("legacy-cv"), []); fillSelect($("jd"), []);
  $("rec-result").replaceChildren(el("p", "Đăng nhập và chọn CV để xem việc làm phù hợp.", "muted"));
  $("qa-result").replaceChildren(); $("result").replaceChildren(); $("apps-list").replaceChildren(); $("admin-result").replaceChildren();
  syncCvEditors();
}

async function performUpload(file, title, text, sGen = sessionGen) {
  let saved;
  if (file) {
    const form = new FormData();
    form.set("kind", "cv"); form.set("title", title || file.name.replace(/\.pdf$/i, "") || "CV mới"); form.set("file", file);
    saved = await api("/documents/import", { method: "POST", body: form }, reqCtrl?.signal, sGen);
    if (sGen === sessionGen) cvPdfUrls.set(draftKey(saved), URL.createObjectURL(file));
  } else {
    saved = await postJson("/documents", { kind: "cv", title: title || "CV mới", text }, reqCtrl?.signal, sGen);
  }
  if (sGen !== sessionGen) return;
  $("upload-form").reset(); $("pending-file-note").hidden = true; pendingUpload = null;
  const mySel = ++selGen;
  if (!(await refreshDocuments(saved.id, sGen))) return;
  setStatus(`Đã lưu CV #${saved.id}. Đang phân tích hồ sơ…`);
  await analyzeAndRecommend(saved.id, sGen, mySel);
}

async function withBusy(btn, fn) {
  const sGen = sessionGen;
  if (btn) btn.disabled = true;
  try { await fn(sGen); }
  catch (err) { if (!err.stale && err.name !== "AbortError" && sGen === sessionGen) setStatus(err.message); }
  finally { if (btn) btn.disabled = false; }
}

function docTitle(id) { return documents.find((d) => d.id === id)?.title || `#${id}`; }

function switchAuthTab(prefix, mode) {
  const isReg = mode === "register";
  const loginForm = $(`${prefix}-login-form`), regForm = $(`${prefix}-register-form`);
  const tLogin = $(`${prefix}-tab-login`), tReg = $(`${prefix}-tab-register`);
  if (loginForm) loginForm.hidden = isReg;
  if (regForm) regForm.hidden = !isReg;
  if (tLogin) { tLogin.classList.toggle("active", !isReg); tLogin.setAttribute("aria-pressed", String(!isReg)); }
  if (tReg) { tReg.classList.toggle("active", isReg); tReg.setAttribute("aria-pressed", String(isReg)); }
}

if ($("home-tab-login")) $("home-tab-login").onclick = () => { setAuthError("", $("home-auth-error")); switchAuthTab("home", "login"); };
if ($("home-tab-register")) $("home-tab-register").onclick = () => { setAuthError("", $("home-auth-error")); switchAuthTab("home", "register"); };
if ($("modal-tab-login")) $("modal-tab-login").onclick = () => { setAuthError(""); switchAuthTab("modal", "login"); };
if ($("modal-tab-register")) $("modal-tab-register").onclick = () => { setAuthError(""); switchAuthTab("modal", "register"); };

$("open-auth").onclick = () => { setAuthError(""); switchAuthTab("modal", "login"); $("auth-dialog").showModal(); $("modal-username")?.focus(); };
$("close-auth").onclick = () => { setAuthError(""); $("auth-dialog").close(); };
if ($("close-auth-reg")) $("close-auth-reg").onclick = () => { setAuthError(""); $("auth-dialog").close(); };
if ($("open-change-password")) $("open-change-password").onclick = () => {
  setAuthError("", $("chg-pw-error"));
  $("change-password-form")?.reset();
  $("change-password-dialog")?.showModal();
  $("chg-current")?.focus();
};
if ($("close-change-password")) $("close-change-password").onclick = () => $("change-password-dialog")?.close();

$("token").addEventListener("input", () => setAuthError(""));
if ($("home-token")) $("home-token").addEventListener("input", () => setAuthError("", $("home-auth-error")));
$("logout").onclick = async () => {
  if (authMode === "cookie") {
    try { await postJson("/auth/logout", {}); } catch { /* ignore */ }
  }
  resetAllSession();
  loadJobs(0, sessionGen);
  setStatus("Đã đăng xuất.");
};

async function completeLoginSession(me, keepUpload, sGen, navigateByRole = true) {
  user = me;
  if ($("token")) $("token").value = "";
  if ($("home-token")) $("home-token").value = "";
  setAuthError(""); setAuthError("", $("home-auth-error"));
  if ($("auth-dialog").open) $("auth-dialog").close();
  const labelName = user.username ? `${user.username} · ` : `#${user.id} · `;
  $("identity").textContent = `${labelName}${ROLE_LABELS[user.role] || user.role}`;
  $("open-auth").hidden = true; $("logout").hidden = false;
  syncAuthBoxes();
  syncRoleVisibility();
  await Promise.all([refreshDocuments(null, sGen), loadJobs(0, sGen), refreshAppliedJobs(sGen)]);
  if (sGen !== sessionGen) return;
  if (user.role === "reviewer") {
    setStatus("");
    if (navigateByRole) navigateTo("ho-so");
    else refreshRoleWorkspace(sGen);
  } else if (user.role === "admin") {
    setStatus("");
    if (navigateByRole) navigateTo("don-ung-tuyen");
    else refreshRoleWorkspace(sGen);
  } else if (keepUpload && user.role === "student") {
    await performUpload(keepUpload.file, keepUpload.title, keepUpload.text, sGen);
  } else if (selectedCvId && user.role === "student") {
    setStatus("");
    await analyzeAndRecommend(selectedCvId, sGen, selGen);
  } else {
    setStatus("");
  }
}

function handlePasswordAuth(e, endpoint, payloadFn, errorEl) {
  e.preventDefault();
  const btn = e.submitter, myAuth = ++authSeq;
  if (btn) btn.disabled = true;
  setAuthError("", errorEl);
  (async () => {
    const payload = payloadFn();
    const keepUpload = pendingUpload;
    resetAllSession();
    const sGen = sessionGen;
    try {
      const res = await fetch("/api/v1" + endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "same-origin",
        body: JSON.stringify(payload),
      });
      if (sGen !== sessionGen) return;
      const data = await res.json();
      if (!res.ok) throw new Error(MESSAGES[data.error?.code] || data.error?.message || "Đăng nhập thất bại.");
      authMode = "cookie";
      csrfToken = data.csrf_token || "";
      await completeLoginSession(data.user, keepUpload, sGen, true);
    } catch (err) {
      if (sGen !== sessionGen) return;
      resetAllSession();
      loadJobs(0, sessionGen);
      if (!err.stale && err.name !== "AbortError") setAuthError(err.message, errorEl);
    } finally { if (btn && myAuth === authSeq) btn.disabled = false; }
  })();
}

function handleLoginSubmit(e, inputEl, errorEl, isModal) {
  e.preventDefault();
  const btn = e.submitter, myAuth = ++authSeq;
  if (btn) btn.disabled = true;
  setAuthError("", errorEl);
  (async () => {
    const candidate = inputEl.value.trim();
    const keepUpload = pendingUpload;
    resetAllSession();
    const sGen = sessionGen;
    token = candidate;
    authMode = "bearer";
    try {
      const me = await api("/me", {}, reqCtrl?.signal, sGen);
      if (sGen !== sessionGen) return;
      await completeLoginSession(me, keepUpload, sGen, true);
    } catch (err) {
      if (sGen !== sessionGen) return;
      resetAllSession();
      loadJobs(0, sessionGen);
      if (!err.stale && err.name !== "AbortError") {
        setAuthError(err.message, errorEl);
        if (!isModal || $("auth-dialog").open) inputEl.focus();
      }
    } finally { if (btn && myAuth === authSeq) btn.disabled = false; }
  })();
}

async function restoreSessionOnBoot() {
  const sGen = sessionGen;
  try {
    const res = await fetch("/api/v1/auth/session", { credentials: "same-origin" });
    if (!res.ok || sGen !== sessionGen) return false;
    const data = await res.json();
    if (!data?.authenticated || !data.user || sGen !== sessionGen) return false;
    authMode = "cookie";
    csrfToken = data.csrf_token || "";
    await completeLoginSession(data.user, null, sGen, false);
    renderView();
    return true;
  } catch { return false; }
}

$("connect-form").addEventListener("submit", (e) => handleLoginSubmit(e, $("token"), $("auth-error"), true));
if ($("home-token-form")) $("home-token-form").addEventListener("submit", (e) => handleLoginSubmit(e, $("home-token"), $("home-auth-error"), false));
if ($("home-login-form")) $("home-login-form").addEventListener("submit", (e) => handlePasswordAuth(
  e, "/auth/login", () => ({ username: $("home-username").value.trim(), password: $("home-password").value }), $("home-auth-error")
));
if ($("home-register-form")) $("home-register-form").addEventListener("submit", (e) => handlePasswordAuth(
  e, "/auth/register", () => ({ username: $("home-reg-username").value.trim(), password: $("home-reg-password").value, role: $("home-reg-role").value }), $("home-auth-error")
));
if ($("modal-login-form")) $("modal-login-form").addEventListener("submit", (e) => handlePasswordAuth(
  e, "/auth/login", () => ({ username: $("modal-username").value.trim(), password: $("modal-password").value }), $("auth-error")
));
if ($("modal-register-form")) $("modal-register-form").addEventListener("submit", (e) => handlePasswordAuth(
  e, "/auth/register", () => ({ username: $("modal-reg-username").value.trim(), password: $("modal-reg-password").value, role: $("modal-reg-role").value }), $("auth-error")
));
if ($("change-password-form")) $("change-password-form").addEventListener("submit", (e) => {
  e.preventDefault();
  setAuthError("", $("chg-pw-error"));
  withBusy(e.submitter, async (sGen) => {
    try {
      const res = await postJson("/auth/change-password", {
        current_password: $("chg-current").value,
        new_password: $("chg-new").value,
        confirm_password: $("chg-confirm").value,
      }, undefined, sGen);
      if (sGen !== sessionGen) return;
      csrfToken = res.csrf_token || csrfToken;
      $("change-password-form").reset();
      $("change-password-dialog").close();
      setStatus("Đã đổi mật khẩu và đăng xuất các phiên khác.");
    } catch (err) {
      if (!err.stale && sGen === sessionGen) setAuthError(err.message, $("chg-pw-error"));
    }
  });
});

$("upload-pdf").addEventListener("change", () => {
  const f = $("upload-pdf").files[0];
  if (f && !$("upload-title").value.trim()) $("upload-title").value = f.name.replace(/\.pdf$/i, "");
});

$("upload-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const file = $("upload-pdf").files[0] || null;
  const title = $("upload-title").value.trim();
  const text = $("upload-text").value.trim();
  if (!file && !text) { setStatus("Hãy chọn tệp PDF hoặc dán nội dung CV."); return; }
  if (!isAuthed()) {
    pendingUpload = { file, title, text };
    $("pending-file-note").textContent = file ? `Đã giữ tệp "${file.name}" — đăng nhập để tự động tải lên.` : "Đã giữ nội dung CV — đăng nhập để tiếp tục.";
    $("pending-file-note").hidden = false;
    $("auth-dialog").showModal(); $("modal-username")?.focus();
    return;
  }
  withBusy(e.submitter, (sGen) => performUpload(file, title, text, sGen));
});

$("reanalyze-btn").onclick = (e) => withBusy(e.currentTarget, (sGen) => {
  const cv = currentCv();
  if (cv) profileOverrides.delete(draftKey(cv));
  return selectedCvId && analyzeAndRecommend(selectedCvId, sGen, selGen);
});
$("cv-picker").onchange = (e) => selectCv(e.target.value, true);
$("cv").onchange = (e) => selectCv(e.target.value, true);
$("legacy-cv").onchange = (e) => selectCv(e.target.value, true);
$("toggle-profile-edit").onclick = () => { $("live-rec-form").hidden = !$("live-rec-form").hidden; };
$("cancel-profile-edit").onclick = () => { $("live-rec-form").hidden = true; };

$("live-rec-form").addEventListener("input", clearRec);
$("live-rec-form").addEventListener("input", () => { selGen++; cvSeq++; });
$("live-rec-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const profile = { skills: $("skills").value.trim(), experience: $("experience").value.trim(),
    major: $("major").value.trim(), interest: $("interest").value.trim() };
  const cv = currentCv();
  cvSeq++;
  if (cv) profileOverrides.set(draftKey(cv), profile);
  renderProfileSummary({ cv_version: cv?.version || 1, status: "ready", profile, evidence: {}, missing: [] }, true);
  withBusy(e.submitter || $("load-live-rec"), (sGen) => runRecommendations(profile, abortActive(), sGen, selGen));
});

$("job-search").addEventListener("input", () => {
  if (searchTimer) clearTimeout(searchTimer);
  searchTimer = setTimeout(() => loadJobs(0, sessionGen), 250);
});
$("job-location").addEventListener("change", () => loadJobs(0, sessionGen));
$("reload-jobs").onclick = (e) => withBusy(e.currentTarget, (sGen) => loadJobs(jobsState.offset, sGen));
$("jobs-prev").onclick = (e) => withBusy(e.currentTarget, (sGen) => loadJobs(Math.max(0, jobsState.offset - jobsState.limit), sGen));
$("jobs-next").onclick = (e) => withBusy(e.currentTarget, (sGen) => loadJobs(jobsState.offset + jobsState.limit, sGen));
$("refresh").onclick = (e) => withBusy(e.currentTarget, async (sGen) => {
  if (await refreshDocuments(selectedCvId, sGen)) setStatus("Đã cập nhật danh sách CV.");
});

for (const id of ["edit-cv-title", "edit-cv-text"]) {
  $(id).addEventListener("input", () => {
    const cv = currentCv();
    if (cv) drafts.set(draftKey(cv), { title: $("edit-cv-title").value, text: $("edit-cv-text").value });
  });
}

$("cancel-cv-edit").onclick = () => {
  if (isEditorDirty() && !confirm("Hủy các thay đổi chưa lưu?")) return;
  const cv = currentCv();
  if (cv) drafts.delete(draftKey(cv));
  syncCvEditors();
};

$("reload-conflict-cv").onclick = (e) => withBusy(e.currentTarget, async (sGen) => {
  const cv = currentCv();
  if (cv) drafts.delete(draftKey(cv));
  if (await refreshDocuments(selectedCvId, sGen)) setStatus("Đã tải phiên bản CV mới nhất.");
});

$("edit-cv-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const cv = currentCv();
  if (!cv) { setStatus("Hãy chọn một CV trước."); return; }
  const snap = { id: cv.id, version: cv.version }, mySel = ++selGen;
  clearProfile(); clearRec();
  withBusy(e.submitter, async (sGen) => {
    try {
      const updated = await api(`/cvs/${snap.id}`, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: $("edit-cv-title").value, text: $("edit-cv-text").value, expected_version: snap.version }),
      }, reqCtrl?.signal, sGen);
      if (sGen !== sessionGen) return;
      drafts.delete(draftKey(snap));
      profileOverrides.delete(draftKey(snap));
      if (mySel !== selGen) { await refreshDocuments(selectedCvId, sGen); return; }
      if (!(await refreshDocuments(updated.id, sGen))) return;
      setStatus(`Đã cập nhật CV #${updated.id} lên phiên bản ${updated.version}.`);
      await analyzeAndRecommend(updated.id, sGen, mySel);
    } catch (err) {
      if (err.code === "VERSION_CONFLICT" && sGen === sessionGen && mySel === selGen) $("conflict-banner").hidden = false;
      throw err;
    }
  });
});

$("replace-pdf-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const cv = currentCv();
  const file = $("replace-cv-file").files[0];
  if (!cv || !file) { setStatus("Hãy chọn CV và tệp PDF mới."); return; }
  const snap = { id: cv.id, version: cv.version }, mySel = ++selGen;
  clearProfile(); clearRec();
  withBusy(e.submitter, async (sGen) => {
    try {
      const form = new FormData();
      form.set("title", $("replace-cv-title").value.trim()); form.set("expected_version", String(snap.version)); form.set("file", file);
      const updated = await api(`/cvs/${snap.id}/replace`, { method: "POST", body: form }, reqCtrl?.signal, sGen);
      if (sGen !== sessionGen) return;
      cvPdfUrls.set(draftKey(updated), URL.createObjectURL(file));
      $("replace-pdf-form").reset();
      drafts.delete(draftKey(snap));
      profileOverrides.delete(draftKey(snap));
      if (mySel !== selGen) { await refreshDocuments(selectedCvId, sGen); return; }
      if (!(await refreshDocuments(updated.id, sGen))) return;
      setStatus(`Đã thay PDF cho CV #${updated.id} (phiên bản ${updated.version}).`);
      await analyzeAndRecommend(updated.id, sGen, mySel);
    } catch (err) {
      if (err.code === "VERSION_CONFLICT" && sGen === sessionGen && mySel === selGen) $("conflict-banner").hidden = false;
      throw err;
    }
  });
});

$("document-form").addEventListener("submit", (e) => {
  e.preventDefault();
  withBusy(e.submitter, async (sGen) => {
    const file = $("pdf").files[0];
    let saved;
    if (file) {
      const form = new FormData();
      form.set("kind", $("kind").value); form.set("title", $("title").value); form.set("file", file);
      saved = await api("/documents/import", { method: "POST", body: form }, reqCtrl?.signal, sGen);
    if (sGen === sessionGen) cvPdfUrls.set(draftKey(saved), URL.createObjectURL(file));
    } else {
      saved = await postJson("/documents", { kind: $("kind").value, title: $("title").value, text: $("text").value }, reqCtrl?.signal, sGen);
    }
    if (sGen !== sessionGen) return;
    $("document-form").reset();
    if (await refreshDocuments(null, sGen)) setStatus(`Đã lưu tài liệu #${saved.id}.`);
  });
});

$("question-form").addEventListener("submit", (e) => {
  e.preventDefault();
  withBusy(e.submitter, async (sGen) => {
    const data = await postJson("/answers", { question: $("question").value }, reqCtrl?.signal, sGen);
    if (sGen !== sessionGen) return;
    const box = $("qa-result");
    box.replaceChildren(el("p", data.answer));
    for (const c of data.citations || []) box.append(el("blockquote", `${docTitle(c.document_id)}: “${c.quote}”`));
  });
});

function legacyPair() {
  const cv_id = Number($("legacy-cv").value), jd_id = Number($("jd").value);
  if (!cv_id || !jd_id) throw new Error("Hãy chọn một CV và một tài liệu JD trước.");
  return { cv_id, jd_id };
}

$("evaluate").onclick = (e) => withBusy(e.currentTarget, async (sGen) => {
  const data = await postJson("/evaluations", legacyPair(), reqCtrl?.signal, sGen);
  if (sGen !== sessionGen) return;
  const box = $("result");
  box.replaceChildren(el("h3", `Mức độ phù hợp: ${data.result.score}/100`));
  for (const c of data.result.criteria) {
    box.append(el("h3", c.criterion), el("p", c.explanation));
    if (c.cv_evidence) box.append(el("blockquote", c.cv_evidence));
  }
  setStatus("Đã hoàn tất kiểm tra hồ sơ.");
});

$("prepare").onclick = (e) => withBusy(e.currentTarget, async (sGen) => {
  const data = await postJson("/confirmations", legacyPair(), reqCtrl?.signal, sGen);
  if (sGen !== sessionGen) return;
  pendingConfirm = data;
  const p = pendingConfirm.parameters;
  $("confirm-summary").textContent = `CV #${p.cv_id}: ${docTitle(p.cv_id)}\nJD #${p.jd_id}: ${docTitle(p.jd_id)}`;
  $("confirmation").showModal();
});
$("cancel").onclick = invalidateConfirm;
$("confirmation").addEventListener("cancel", () => { pendingConfirm = null; });
$("confirm-write").onclick = (e) => withBusy(e.currentTarget, async (sGen) => {
  if (!pendingConfirm) throw new Error("Vui lòng mở lại bước xác nhận.");
  const req = { ...pendingConfirm.parameters, confirmation_token: pendingConfirm.confirmation_token };
  invalidateConfirm();
  const app = await postJson("/applications", req, reqCtrl?.signal, sGen);
  if (sGen !== sessionGen) return;
  $("result").replaceChildren(el("p", `Đã lưu đơn ứng tuyển #${app.id}: ${docTitle(app.cv_id)} → ${docTitle(app.jd_id)}.`));
  setStatus("Đã lưu đơn ứng tuyển.");
});

$("close-job-modal").onclick = () => { pendingCatalogConfirm = null; $("job-detail-dialog").close(); };
$("job-confirm-cancel").onclick = () => { pendingCatalogConfirm = null; $("job-modal-confirm").hidden = true; };
$("job-modal-cv").onchange = () => {
  pendingCatalogConfirm = null;
  $("job-modal-confirm").hidden = true;
  $("job-modal-feedback").textContent = "";
  syncJobModalApplyBtn();
};
$("job-apply-trigger").onclick = (e) => {
  if (!isAuthed()) { $("job-detail-dialog").close(); $("auth-dialog").showModal(); $("modal-username")?.focus(); return; }
  const cv = selectedModalCv();
  if (!cv) { $("job-detail-dialog").close(); location.hash = "#ho-so"; return; }
  if (!activeModalJob) return;
  withBusy(e.currentTarget, async (sGen) => {
    const prep = await postJson(`/jobs/${encodeURIComponent(activeModalJob.job_id)}/confirmations`,
      { cv_id: cv.id, job_version: activeModalJob.version }, reqCtrl?.signal, sGen);
    if (sGen !== sessionGen) return;
    pendingCatalogConfirm = prep;
    const p = prep.parameters;
    $("job-modal-confirm-text").textContent = `Xác nhận gửi CV "${p.cv_title}" (v${p.cv_version}) cho vị trí "${p.job_title}" (v${p.job_version}) tại ${p.employer}? (Hiệu lực 5 phút, dùng một lần)`;
    $("job-modal-confirm").hidden = false;
    $("job-confirm-send").focus();
  });
};
$("job-confirm-send").onclick = (e) => withBusy(e.currentTarget, async (sGen) => {
  if (!pendingCatalogConfirm || !activeModalJob) { $("job-modal-feedback").textContent = "Vui lòng nhấn Ứng tuyển để tạo mã xác nhận mới."; return; }
  const p = pendingCatalogConfirm.parameters;
  try {
    const saved = await postJson(`/jobs/${encodeURIComponent(p.job_id)}/apply`, {
      cv_id: p.cv_id, job_version: p.job_version, confirmation_token: pendingCatalogConfirm.confirmation_token,
    }, reqCtrl?.signal, sGen);
    if (sGen !== sessionGen) return;
    pendingCatalogConfirm = null;
    $("job-modal-confirm").hidden = true;
    appliedJobs.add(jobKey(saved.job_id, saved.job_version));
    $("job-apply-trigger").disabled = true;
    $("job-apply-trigger").textContent = "Đã ứng tuyển ✓";
    $("job-modal-feedback").textContent = `Đã gửi CV "${saved.cv_title}" (v${saved.cv_version}) tới ${saved.employer}.`;
    renderCatalog();
    loadStudentDrafts(sGen);
  } catch (err) {
    if (sGen === sessionGen && !err.stale) {
      pendingCatalogConfirm = null;
      $("job-modal-confirm").hidden = true;
      $("job-modal-feedback").textContent = err.message;
    }
    throw err;
  }
});
if ($("job-save-draft")) $("job-save-draft").onclick = (e) => withBusy(e.currentTarget, async (sGen) => {
  const cv = selectedModalCv();
  if (!cv || !activeModalJob) { setStatus("Hãy chọn CV trước khi lưu nháp."); return; }
  await postJson("/application-drafts", {
    job_id: activeModalJob.job_id, job_version: activeModalJob.version, cv_id: cv.id, note: "",
  }, undefined, sGen);
  if (sGen !== sessionGen) return;
  $("job-modal-feedback").textContent = `Đã lưu bản nháp đơn cho "${activeModalJob.title}" (chưa gửi tới nhà tuyển dụng).`;
  loadStudentDrafts(sGen);
});

async function loadApplications(sGen = sessionGen) {
  if (!isAuthed()) return;
  try {
    const [legacy, catalog] = await Promise.all([
      api("/applications", {}, undefined, sGen),
      api("/job-applications?limit=100", {}, undefined, sGen),
    ]);
    if (sGen !== sessionGen) return;
    const box = $("apps-list");
    box.replaceChildren();
    const total = (catalog.items?.length || 0) + (legacy.items?.length || 0);
    if (!total) { box.append(el("p", "Chưa có đơn ứng tuyển.", "muted")); return; }
    for (const a of catalog.items || []) {
      const card = el("article", null, "job-card");
      const head = el("div", null, "job-card-head");
      const titleBox = el("div");
      titleBox.append(el("h3", `${a.job_title} · ${a.employer}`),
        el("p", `CV: ${a.cv_title} (v${a.cv_version}) · ${DATE_FMT.format(new Date(a.created_at * 1000))}`, "muted"));
      const badge = el("span", APP_STATUS[a.status] || a.status, a.status === "rejected" ? "badge warn" : "badge");
      head.append(titleBox, badge);
      card.append(head);
      if (user && (user.role === "reviewer" || user.role === "admin")) {
        if (a.cv_text_snapshot) {
          const det = el("details", null, "secondary-box");
          det.append(el("summary", "Xem CV ứng viên đã nộp"));
          const sheet = el("div", null, "cv-sheet");
          renderCvTextInto(sheet, a.cv_text_snapshot);
          det.append(sheet);
          card.append(det);
        }
        const row = el("div", null, "actions");
        const sel = el("select", null, "status-select");
        sel.setAttribute("aria-label", "Trạng thái đơn ứng tuyển");
        for (const [k, label] of Object.entries(APP_STATUS)) {
          const opt = el("option", label); opt.value = k; sel.append(opt);
        }
        sel.value = a.status || "submitted";
        const saveBtn = el("button", "Lưu trạng thái", "btn secondary");
        saveBtn.type = "button";
        saveBtn.onclick = (ev) => withBusy(ev.currentTarget, async (sg) => {
          const upd = await api(`/job-applications/${a.id}/status`, {
            method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status: sel.value }),
          }, undefined, sg);
          if (sg !== sessionGen) return;
          badge.textContent = APP_STATUS[upd.status] || upd.status;
          badge.className = upd.status === "rejected" ? "badge warn" : "badge";
          setStatus("Đã cập nhật trạng thái đơn ứng tuyển.");
        });
        row.append(sel, saveBtn);
        card.append(row);
      }
      box.append(card);
    }
    for (const row of legacy.items || []) {
      const card = el("article", null, "job-card");
      card.append(el("h3", `${docTitle(row.cv_id)} → ${docTitle(row.jd_id)}`),
        el("p", `Đơn #${row.id} · ${DATE_FMT.format(new Date(row.created_at * 1000))}`, "muted"));
      box.append(card);
    }
  } catch (err) {
    if (!err.stale && sGen === sessionGen) setStatus(err.message);
  }
}

async function loadManagedJobs(sGen = sessionGen) {
  if (!isAuthed() || !user || (user.role !== "reviewer" && user.role !== "admin")) return;
  try {
    const data = await api("/job-versions?limit=100", {}, undefined, sGen);
    if (sGen !== sessionGen) return;
    const target = user.role === "admin" ? $("admin-jobs-list") : $("reviewer-jobs-list");
    if (!target) return;
    target.replaceChildren();
    if (!data.items?.length) { target.append(el("p", "Chưa có tin tuyển dụng nào.", "muted")); return; }
    for (const j of data.items) {
      const card = el("article", null, "job-card");
      const head = el("div", null, "job-card-head");
      const info = el("div");
      info.append(el("h3", `${j.data.title} (${j.job_id} v${j.version})`),
        el("p", `${j.data.employer} · ${j.data.location || ""}`, "muted"));
      const stCls = (j.state === "held_for_review" || j.state === "rejected") ? "badge warn" : "badge";
      head.append(info, el("span", JOB_STATE[j.state] || j.state, stCls));
      card.append(head);
      if (j.screening && typeof j.screening.risk_score === "number") {
        card.append(el("p", `Điểm sàng lọc M9: ${j.screening.risk_score.toFixed(3)} (ngưỡng ${j.screening.threshold.toFixed(3)})`, "muted"));
      }
      target.append(card);
    }
  } catch (err) {
    if (!err.stale && sGen === sessionGen) setStatus(err.message);
  }
}

$("applications").onclick = (e) => withBusy(e.currentTarget, (sGen) => loadApplications(sGen));

$("audit").onclick = (e) => withBusy(e.currentTarget, async (sGen) => {
  const data = await api("/audit-events", {}, reqCtrl?.signal, sGen);
  if (sGen !== sessionGen) return;
  const box = $("admin-result");
  box.replaceChildren();
  for (const row of data.items) {
    box.append(el("p", `${new Date(row.created_at * 1000).toLocaleString("vi-VN")} · ${row.status < 400 ? "Thành công" : "Bị từ chối"} · ${row.action}`));
  }
});

$("metrics").onclick = (e) => withBusy(e.currentTarget, async (sGen) => {
  const m = await api("/metrics", {}, reqCtrl?.signal, sGen);
  if (sGen !== sessionGen) return;
  $("admin-result").replaceChildren(el("p", `Hiện có ${m.cv_count} CV, ${m.jd_count} JD và ${m.application_count} đơn ứng tuyển.`));
  const values = [m.cv_count, m.jd_count, m.application_count], max = Math.max(1, ...values);
  $("chart").replaceChildren();
  for (const v of values) {
    const bar = el("div", null, "bar");
    bar.style.height = (v / max * 120) + "px";
    bar.append(el("span", String(v)));
    $("chart").append(bar);
  }
  $("chart-wrap").hidden = false;
});

window.CK08Bridge = {
  $,
  el,
  api,
  postJson,
  setStatus,
  withBusy,
  DATE_FMT,
  formatPay,
  renderCvTextInto,
  loadJobs,
  getSession: () => ({ token, csrfToken, authMode, user, sessionGen, isAuthed: isAuthed() }),
  APP_STATUS,
  JOB_STATE,
};

if (window.CK08Reviewer?.mount) {
  window.CK08Reviewer.mount(window.CK08Bridge);
} else {
  if ($("job-version-form")) {
    $("job-version-form").addEventListener("submit", (e) => {
      e.preventDefault();
      withBusy(e.submitter, async (sGen) => {
        const jobId = $("jv-id").value.trim();
        const sMin = $("jv-salary-min").value ? Number($("jv-salary-min").value) : null;
        const sMax = $("jv-salary-max").value ? Number($("jv-salary-max").value) : null;
        const salary = (sMin !== null || sMax !== null)
          ? { status: "specified", min_amount: sMin, max_amount: sMax, currency: "VND", period: "month" }
          : { status: "negotiable" };
        const expiresAt = new Date(Date.now() + 30 * 86400 * 1000).toISOString();
        const body = {
          title: $("jv-title").value.trim(), employer: $("jv-employer").value.trim(),
          job_type: $("jv-type").value, location: $("jv-location").value.trim(),
          work_mode: $("jv-work-mode").value, description: $("jv-description").value.trim(),
          requirements: $("jv-requirements").value.trim(), expires_at: expiresAt,
          apply_channel: "internal", fee: { status: "no" }, salary,
          allowance: { status: "not_stated" }, experience: { status: "not_stated" },
        };
        const res = await postJson(`/job-versions/${encodeURIComponent(jobId)}`, body, undefined, sGen);
        if (sGen !== sessionGen) return;
        $("job-version-form").reset();
        setStatus(`Đã nộp tin ${res.job_id} (v${res.version}) · Trạng thái: ${JOB_STATE[res.state] || res.state}.`);
        await loadManagedJobs(sGen);
      });
    });
  }
  if ($("reload-reviewer-jobs")) $("reload-reviewer-jobs").onclick = (e) => withBusy(e.currentTarget, (sGen) => loadManagedJobs(sGen));
}

if (window.CK08Admin?.mount) {
  window.CK08Admin.mount(window.CK08Bridge);
} else if ($("reload-admin-jobs")) {
  $("reload-admin-jobs").onclick = (e) => withBusy(e.currentTarget, (sGen) => loadManagedJobs(sGen));
}

document.querySelector(".skip-link").addEventListener("click", (e) => {
  e.preventDefault();
  $("main-content").focus();
});
window.addEventListener("beforeunload", (e) => {
  if (!isEditorDirty()) return;
  e.preventDefault();
  e.returnValue = "";
});
window.addEventListener("hashchange", renderView);
renderView();
syncAuthBoxes();
restoreSessionOnBoot().then((restored) => { if (!restored) loadJobs(0, sessionGen); });
