"use strict";

(() => {
  const JOB_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$/;
  const JOB_TYPE_LABELS = { internship: "Thực tập", fulltime: "Toàn thời gian", parttime: "Bán thời gian" };
  const WORK_MODE_LABELS = { onsite: "Tại văn phòng", hybrid: "Hybrid", remote: "Từ xa" };
  const JOB_TABS = [
    ["", "Tất cả"],
    ["approved", "Đã duyệt đăng"],
    ["pending_approval", "Chờ duyệt đăng"],
    ["held_for_review", "Cần rà soát (M9)"],
    ["rejected", "Đã từ chối"],
  ];
  const APP_TABS = [
    ["", "Tất cả"],
    ["submitted", "Đã nhận"],
    ["reviewing", "Đang xem"],
    ["shortlisted", "Phù hợp"],
    ["rejected", "Từ chối"],
  ];

  let bridge = null;
  let mounted = false;
  let jobsSeq = 0;
  let appsSeq = 0;
  let searchTimer = null;
  let jobStateFilter = "";
  let jobQuery = "";
  let appStatusFilter = "";
  let appJobFilter = "";
  const knownJobTitles = new Map();

  let formBanner = null;
  let jobTabBar = null;
  let jobSearchInput = null;
  let jobsCountBadge = null;
  let appTabBar = null;
  let appJobSelect = null;
  let appsCountBadge = null;
  let appsList = null;

  function isStale(sGen) {
    return !bridge || sGen !== bridge.getSession().sessionGen;
  }

  function isReviewer() {
    const sess = bridge?.getSession();
    return Boolean(sess && sess.token && sess.user?.role === "reviewer");
  }

  function stateBadgeClass(state) {
    if (state === "approved") return "badge ok";
    if (state === "rejected") return "badge danger";
    if (state === "held_for_review") return "badge warn";
    return "badge";
  }

  function appBadgeClass(status) {
    if (status === "shortlisted") return "badge ok";
    if (status === "rejected") return "badge danger";
    if (status === "reviewing") return "badge warn";
    return "badge";
  }

  function formatDate(val) {
    if (val === null || val === undefined || val === "") return "Chưa nêu";
    const d = typeof val === "number" ? new Date(val * 1000) : new Date(val);
    return Number.isNaN(d.getTime()) ? "Chưa nêu" : bridge.DATE_FMT.format(d);
  }

  function setFormBanner(text, variant = "") {
    if (!formBanner) return;
    formBanner.replaceChildren();
    if (!text) {
      formBanner.hidden = true;
      return;
    }
    formBanner.className = variant === "warn" ? "alert-box" : "reason-box";
    formBanner.append(bridge.el("p", text));
    formBanner.hidden = false;
  }

  function syncTabBar(bar, activeVal) {
    if (!bar) return;
    bar.querySelectorAll(".tab-btn").forEach((btn) => {
      const on = btn.dataset.filterValue === activeVal;
      btn.classList.toggle("active", on);
      btn.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function createTabBar(tabs, initialVal, ariaLabel, onPick) {
    const bar = bridge.el("div", null, "tab-bar");
    bar.setAttribute("role", "group");
    bar.setAttribute("aria-label", ariaLabel);
    for (const [val, label] of tabs) {
      const btn = bridge.el("button", label, val === initialVal ? "tab-btn active" : "tab-btn");
      btn.type = "button";
      btn.dataset.filterValue = val;
      btn.setAttribute("aria-pressed", val === initialVal ? "true" : "false");
      btn.onclick = () => {
        syncTabBar(bar, val);
        onPick(val);
      };
      bar.append(btn);
    }
    return bar;
  }

  function syncAppJobOptions() {
    if (!appJobSelect) return;
    const prev = appJobFilter;
    appJobSelect.replaceChildren();
    const allOpt = bridge.el("option", "Tất cả tin tuyển dụng");
    allOpt.value = "";
    appJobSelect.append(allOpt);
    const ids = [...knownJobTitles.keys()].sort();
    for (const id of ids) {
      const title = knownJobTitles.get(id);
      const opt = bridge.el("option", title ? `${id} · ${title}` : id);
      opt.value = id;
      appJobSelect.append(opt);
    }
    appJobSelect.value = ids.includes(prev) ? prev : "";
  }

  function setSelectIfPresent(select, value) {
    if (!select || !value) return;
    for (const opt of select.options) {
      if (opt.value === value) {
        select.value = value;
        return;
      }
    }
  }

  function prefillNewVersion(job) {
    const $ = bridge.$;
    const d = job.data || {};
    if ($("jv-id")) $("jv-id").value = job.job_id || "";
    if ($("jv-title")) $("jv-title").value = d.title || "";
    if ($("jv-employer")) $("jv-employer").value = d.employer || "";
    if ($("jv-location")) $("jv-location").value = d.location || "";
    setSelectIfPresent($("jv-type"), d.job_type);
    setSelectIfPresent($("jv-work-mode"), d.work_mode);
    const sal = d.salary;
    if ($("jv-salary-min")) {
      $("jv-salary-min").value = sal?.status === "specified" && sal.min_amount != null ? String(sal.min_amount) : "";
    }
    if ($("jv-salary-max")) {
      $("jv-salary-max").value = sal?.status === "specified" && sal.max_amount != null ? String(sal.max_amount) : "";
    }
    if ($("jv-description")) $("jv-description").value = d.description || "";
    if ($("jv-requirements")) $("jv-requirements").value = d.requirements || "";

    const nextVer = Number(job.version || 0) + 1;
    const msg = `Đang soạn phiên bản mới (v${nextVer}) cho tin ${job.job_id}. Chỉnh sửa thông tin cần thiết rồi gửi đăng tin.`;
    setFormBanner(msg);
    bridge.setStatus(msg);
    const form = $("job-version-form");
    if (form) form.scrollIntoView({ behavior: "smooth", block: "start" });
    if ($("jv-title")) $("jv-title").focus();
  }

  function renderJobCard(j) {
    const el = bridge.el;
    const d = j.data || {};
    const card = el("article", null, "job-card");
    const head = el("div", null, "job-card-head");
    const titleWrap = el("div");
    titleWrap.append(
      el("h3", d.title || j.job_id),
      el("p", `${j.job_id} v${j.version} · ${d.employer || ""}`, "muted"),
    );
    const stateLabel = bridge.JOB_STATE[j.state] || j.state;
    head.append(titleWrap, el("span", stateLabel, stateBadgeClass(j.state)));
    card.append(head);

    const meta = el("div", null, "job-meta");
    meta.append(
      el("span", d.location || "Chưa nêu địa điểm"),
      el("span", JOB_TYPE_LABELS[d.job_type] || d.job_type || "Thực tập", "badge"),
    );
    if (d.work_mode) meta.append(el("span", WORK_MODE_LABELS[d.work_mode] || d.work_mode));
    meta.append(
      el("span", bridge.formatPay(d.salary)),
      el("span", `Hạn nộp: ${formatDate(d.expires_at || j.expires_at)}`),
    );
    card.append(meta);

    if (j.screening && typeof j.screening.risk_score === "number") {
      const thresh = typeof j.screening.threshold === "number" ? j.screening.threshold.toFixed(3) : "—";
      card.append(el("p", `Điểm sàng lọc M9: ${j.screening.risk_score.toFixed(3)} (ngưỡng ${thresh})`, "muted"));
    }

    const dec = j.screening?.admin_decision;
    if (dec && (dec.reason || dec.decision)) {
      const decLabel = dec.decision === "approved" ? "Đã duyệt đăng" : (dec.decision === "rejected" ? "Đã từ chối" : dec.decision);
      const reasonText = dec.reason
        ? `Phản hồi quản trị viên (${decLabel}): ${dec.reason}`
        : `Quyết định quản trị viên: ${decLabel}${dec.decided_at ? " · " + formatDate(dec.decided_at) : ""}`;
      card.append(el("div", reasonText, dec.reason ? "reason-box" : "muted"));
    }

    const det = el("details");
    det.append(el("summary", "Xem chi tiết tin tuyển dụng"));
    const body = el("div", null, "job-detail-body");
    if (d.description) {
      const block = el("div", null, "job-detail-block");
      block.append(el("div", "Mô tả công việc", "job-detail-label"), el("p", d.description));
      body.append(block);
    }
    if (d.requirements) {
      const block = el("div", null, "job-detail-block");
      block.append(el("div", "Yêu cầu ứng viên", "job-detail-label"), el("p", d.requirements));
      body.append(block);
    }
    det.append(body);
    card.append(det);

    const actions = el("div", null, "actions");
    const newVerBtn = el("button", "Tạo phiên bản mới", "btn secondary");
    newVerBtn.type = "button";
    newVerBtn.onclick = () => prefillNewVersion(j);
    actions.append(newVerBtn);
    card.append(actions);

    return card;
  }

  async function loadSubmittedJobs(sGen) {
    if (!isReviewer()) return;
    const activeGen = sGen ?? bridge.getSession().sessionGen;
    if (isStale(activeGen)) return;
    const seq = ++jobsSeq;
    const list = bridge.$("reviewer-jobs-list");
    if (!list) return;

    const params = new URLSearchParams({ limit: "100" });
    if (jobStateFilter) params.set("state", jobStateFilter);
    if (jobQuery) params.set("q", jobQuery);

    try {
      const data = await bridge.api(`/job-versions?${params.toString()}`, {}, undefined, activeGen);
      if (isStale(activeGen) || seq !== jobsSeq) return;
      const items = data.items || [];
      for (const j of items) {
        if (j.job_id && !knownJobTitles.has(j.job_id)) knownJobTitles.set(j.job_id, j.data?.title || "");
      }
      syncAppJobOptions();

      if (jobsCountBadge) {
        jobsCountBadge.textContent = `${data.total ?? items.length} tin`;
      }
      list.replaceChildren();
      if (!items.length) {
        const msg = (jobStateFilter || jobQuery)
          ? "Không có tin tuyển dụng phù hợp bộ lọc hiện tại."
          : "Chưa có tin tuyển dụng nào được nộp.";
        list.append(bridge.el("p", msg, "empty-state muted"));
        return;
      }
      for (const j of items) list.append(renderJobCard(j));
    } catch (err) {
      if (!err.stale && !isStale(activeGen) && seq === jobsSeq) bridge.setStatus(err.message);
    }
  }

  function renderApplicationCard(a, activeGen) {
    const el = bridge.el;
    const card = el("article", null, "job-card");
    const head = el("div", null, "job-card-head");
    const info = el("div");
    info.append(
      el("h3", `${a.job_title} (${a.job_id} v${a.job_version})`),
      el("p", `CV: ${a.cv_title} (v${a.cv_version}) · Ứng viên #${a.user_id} · Nộp ngày ${formatDate(a.created_at)}`, "muted"),
    );
    const badge = el("span", bridge.APP_STATUS[a.status] || a.status, appBadgeClass(a.status));
    head.append(info, badge);
    card.append(head);

    if (a.cv_text_snapshot) {
      const det = el("details", null, "secondary-box");
      det.append(el("summary", "Xem CV ứng viên đã nộp"));
      const sheet = el("div", null, "cv-sheet");
      bridge.renderCvTextInto(sheet, a.cv_text_snapshot);
      det.append(sheet);
      card.append(det);
    } else {
      card.append(el("p", "Không có bản sao nội dung CV kèm theo.", "muted"));
    }

    const row = el("div", null, "actions");
    const sel = el("select", null, "status-select");
    sel.setAttribute("aria-label", `Trạng thái đơn #${a.id}`);
    for (const [k, label] of Object.entries(bridge.APP_STATUS)) {
      const opt = el("option", label);
      opt.value = k;
      sel.append(opt);
    }
    sel.value = a.status || "submitted";

    const saveBtn = el("button", "Lưu trạng thái", "btn secondary");
    saveBtn.type = "button";
    saveBtn.onclick = (ev) => bridge.withBusy(ev.currentTarget, async (sg) => {
      if (isStale(sg)) return;
      const upd = await bridge.api(`/job-applications/${a.id}/status`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: sel.value }),
      }, undefined, sg);
      if (isStale(sg)) return;
      badge.textContent = bridge.APP_STATUS[upd.status] || upd.status;
      badge.className = appBadgeClass(upd.status);
      bridge.setStatus(`Đã cập nhật trạng thái đơn #${a.id} thành "${bridge.APP_STATUS[upd.status] || upd.status}".`);
      if (appStatusFilter && upd.status !== appStatusFilter) {
        await loadReviewerApplications(sg);
      }
    });
    row.append(sel, saveBtn);
    card.append(row);

    return card;
  }

  async function loadReviewerApplications(sGen) {
    if (!isReviewer()) return;
    const activeGen = sGen ?? bridge.getSession().sessionGen;
    if (isStale(activeGen)) return;
    const seq = ++appsSeq;
    if (!appsList) return;

    const params = new URLSearchParams({ limit: "100" });
    if (appStatusFilter) params.set("status", appStatusFilter);
    if (appJobFilter) params.set("job_id", appJobFilter);

    try {
      const data = await bridge.api(`/job-applications?${params.toString()}`, {}, undefined, activeGen);
      if (isStale(activeGen) || seq !== appsSeq) return;
      const items = data.items || [];
      for (const a of items) {
        if (a.job_id && !knownJobTitles.has(a.job_id)) knownJobTitles.set(a.job_id, a.job_title || "");
      }
      syncAppJobOptions();

      if (appsCountBadge) appsCountBadge.textContent = `${items.length} đơn`;
      appsList.replaceChildren();
      if (!items.length) {
        const msg = (appStatusFilter || appJobFilter)
          ? "Không có đơn ứng tuyển phù hợp bộ lọc hiện tại."
          : "Chưa có đơn ứng tuyển nào gửi tới các tin của bạn.";
        appsList.append(bridge.el("p", msg, "empty-state muted"));
        return;
      }
      for (const a of items) appsList.append(renderApplicationCard(a, activeGen));
    } catch (err) {
      if (!err.stale && !isStale(activeGen) && seq === appsSeq) bridge.setStatus(err.message);
    }
  }

  function parseOptionalInt(raw, fieldLabel) {
    const trimmed = String(raw ?? "").trim();
    if (!trimmed) return null;
    const n = Number(trimmed);
    if (!Number.isInteger(n) || n < 0) {
      throw new Error(`${fieldLabel} phải là số nguyên không âm.`);
    }
    return n;
  }

  function handleJobSubmit(e) {
    e.preventDefault();
    if (!isReviewer()) {
      bridge.setStatus("Chỉ tài khoản nhà tuyển dụng mới có thể đăng tin.");
      return;
    }
    const $ = bridge.$;
    const jobId = ($("jv-id")?.value || "").trim();
    const title = ($("jv-title")?.value || "").trim();
    const employer = ($("jv-employer")?.value || "").trim();
    const location = ($("jv-location")?.value || "").trim();
    const jobType = $("jv-type")?.value || "internship";
    const workMode = $("jv-work-mode")?.value || "onsite";
    const description = ($("jv-description")?.value || "").trim();
    const requirements = ($("jv-requirements")?.value || "").trim();

    if (!JOB_ID_RE.test(jobId)) {
      bridge.setStatus("Mã tin chỉ gồm chữ, số, dấu chấm, gạch ngang hoặc gạch dưới (tối đa 80 ký tự).");
      $("jv-id")?.focus();
      return;
    }
    if (!title || !employer || !location || !description || !requirements) {
      bridge.setStatus("Vui lòng điền đầy đủ tiêu đề, doanh nghiệp, địa điểm, mô tả và yêu cầu.");
      return;
    }
    if (description.length > 600 || requirements.length > 600) {
      bridge.setStatus("Mô tả công việc và yêu cầu ứng viên không vượt quá 600 ký tự.");
      return;
    }
    if (new TextEncoder().encode(requirements).length > 2000) {
      bridge.setStatus("Yêu cầu ứng viên vượt quá giới hạn 2.000 byte UTF-8.");
      return;
    }

    let sMin = null;
    let sMax = null;
    try {
      sMin = parseOptionalInt($("jv-salary-min")?.value, "Lương tối thiểu");
      sMax = parseOptionalInt($("jv-salary-max")?.value, "Lương tối đa");
    } catch (err) {
      bridge.setStatus(err.message);
      return;
    }
    if (sMin !== null && sMax !== null && sMin > sMax) {
      bridge.setStatus("Lương tối thiểu không được lớn hơn lương tối đa.");
      $("jv-salary-min")?.focus();
      return;
    }

    const salary = (sMin !== null || sMax !== null)
      ? { status: "specified", min_amount: sMin, max_amount: sMax, currency: "VND", period: "month" }
      : { status: "negotiable" };

    const body = {
      title,
      employer,
      job_type: jobType,
      location,
      work_mode: workMode,
      description,
      requirements,
      expires_at: new Date(Date.now() + 30 * 86400 * 1000).toISOString(),
      apply_channel: "internal",
      fee: { status: "no" },
      salary,
      allowance: { status: "not_stated" },
      experience: { status: "not_stated" },
    };

    bridge.withBusy(e.submitter, async (sGen) => {
      const res = await bridge.postJson(`/job-versions/${encodeURIComponent(jobId)}`, body, undefined, sGen);
      if (isStale(sGen)) return;
      $("job-version-form")?.reset();
      knownJobTitles.set(res.job_id, title);
      if (jobStateFilter || jobQuery) {
        jobStateFilter = "";
        jobQuery = "";
        if (jobSearchInput) jobSearchInput.value = "";
        syncTabBar(jobTabBar, "");
      }
      const stateLabel = bridge.JOB_STATE[res.state] || res.state;
      const detail = res.state === "held_for_review"
        ? "Tin được đánh dấu cần quản trị viên rà soát."
        : res.state === "pending_approval"
          ? "Tin đạt sàng lọc M9 và đang chờ quản trị viên duyệt đăng."
          : "Tin đã lưu và đang chờ sàng lọc.";
      const msg = `Đã nộp tin ${res.job_id} (v${res.version}) · Trạng thái: ${stateLabel}. ${detail}`;
      setFormBanner(msg, res.state === "held_for_review" ? "warn" : "");
      bridge.setStatus(msg);
      await loadSubmittedJobs(sGen);
    });
  }

  function buildJobsToolbar() {
    const $ = bridge.$;
    const el = bridge.el;
    const jobsList = $("reviewer-jobs-list");
    if (!jobsList || !jobsList.parentNode) return;

    const head = el("div", null, "panel-head secondary-box");
    const left = el("div", null, "actions");
    left.append(el("h3", "Tin tuyển dụng đã nộp"));
    jobsCountBadge = el("span", "0 tin", "badge");
    left.append(jobsCountBadge);
    head.append(left);

    const toolbar = el("div", null, "split-toolbar");
    jobTabBar = createTabBar(JOB_TABS, jobStateFilter, "Lọc tin tuyển dụng theo trạng thái", (val) => {
      jobStateFilter = val;
      loadSubmittedJobs(bridge.getSession().sessionGen);
    });
    jobSearchInput = el("input");
    jobSearchInput.id = "reviewer-job-search";
    jobSearchInput.type = "search";
    jobSearchInput.placeholder = "Tìm theo mã tin, tiêu đề, doanh nghiệp...";
    jobSearchInput.setAttribute("aria-label", "Tìm tin tuyển dụng đã nộp");
    jobSearchInput.addEventListener("input", () => {
      if (searchTimer) clearTimeout(searchTimer);
      searchTimer = setTimeout(() => {
        jobQuery = jobSearchInput.value.trim();
        loadSubmittedJobs(bridge.getSession().sessionGen);
      }, 250);
    });
    toolbar.append(jobTabBar, jobSearchInput);

    jobsList.parentNode.insertBefore(head, jobsList);
    jobsList.parentNode.insertBefore(toolbar, jobsList);
  }

  function buildApplicationsSection() {
    const $ = bridge.$;
    const el = bridge.el;
    const host = $("reviewer-workspace") || $("reviewer-panel");
    if (!host) return;

    const section = el("div", null, "secondary-box stack");
    const head = el("div", null, "panel-head");
    const titleGroup = el("div", null, "actions");
    titleGroup.append(el("h3", "Đơn ứng tuyển cho tin của bạn"));
    appsCountBadge = el("span", "0 đơn", "badge");
    titleGroup.append(appsCountBadge);
    const reloadAppsBtn = el("button", "Tải lại đơn ứng tuyển", "btn secondary");
    reloadAppsBtn.id = "reload-reviewer-apps";
    reloadAppsBtn.type = "button";
    reloadAppsBtn.onclick = (ev) => bridge.withBusy(ev.currentTarget, (sGen) => loadReviewerApplications(sGen));
    head.append(titleGroup, reloadAppsBtn);

    const toolbar = el("div", null, "split-toolbar");
    appTabBar = createTabBar(APP_TABS, appStatusFilter, "Lọc đơn ứng tuyển theo trạng thái", (val) => {
      appStatusFilter = val;
      loadReviewerApplications(bridge.getSession().sessionGen);
    });
    appJobSelect = el("select");
    appJobSelect.id = "reviewer-app-job-filter";
    appJobSelect.setAttribute("aria-label", "Lọc đơn theo mã tin tuyển dụng");
    appJobSelect.addEventListener("change", () => {
      appJobFilter = appJobSelect.value;
      loadReviewerApplications(bridge.getSession().sessionGen);
    });
    syncAppJobOptions();
    toolbar.append(appTabBar, appJobSelect);

    appsList = el("div", null, "card-list");
    appsList.id = "reviewer-apps-list";
    appsList.setAttribute("aria-live", "polite");

    section.append(head, toolbar, appsList);
    host.append(section);
  }

  function mount(b) {
    bridge = b;
    if (mounted || !bridge) return;
    mounted = true;

    const $ = bridge.$;
    const form = $("job-version-form");
    if (form) {
      form.addEventListener("submit", handleJobSubmit);
      formBanner = bridge.el("div", null, "reason-box");
      formBanner.id = "reviewer-form-result";
      formBanner.style.marginTop = "12px";
      formBanner.setAttribute("role", "status");
      formBanner.setAttribute("aria-live", "polite");
      formBanner.hidden = true;
      if (form.parentNode) form.parentNode.insertBefore(formBanner, form.nextSibling);
    }

    const reloadBtn = $("reload-reviewer-jobs");
    if (reloadBtn) {
      reloadBtn.onclick = (ev) => bridge.withBusy(ev.currentTarget, (sGen) => loadSubmittedJobs(sGen));
    }

    buildJobsToolbar();
    buildApplicationsSection();
  }

  function refresh(sGen) {
    if (!mounted || !isReviewer()) return;
    const activeGen = sGen ?? bridge.getSession().sessionGen;
    if (isStale(activeGen)) return;
    return Promise.all([loadSubmittedJobs(activeGen), loadReviewerApplications(activeGen)]);
  }

  function reset() {
    jobsSeq++;
    appsSeq++;
    if (searchTimer) {
      clearTimeout(searchTimer);
      searchTimer = null;
    }
    jobStateFilter = "";
    jobQuery = "";
    appStatusFilter = "";
    appJobFilter = "";
    knownJobTitles.clear();

    if (jobSearchInput) jobSearchInput.value = "";
    syncTabBar(jobTabBar, "");
    syncTabBar(appTabBar, "");
    syncAppJobOptions();
    setFormBanner("");

    if (jobsCountBadge) jobsCountBadge.textContent = "0 tin";
    if (appsCountBadge) appsCountBadge.textContent = "0 đơn";
    if (bridge?.$("reviewer-jobs-list")) bridge.$("reviewer-jobs-list").replaceChildren();
    if (appsList) appsList.replaceChildren();
    if (bridge?.$("job-version-form")) bridge.$("job-version-form").reset();
  }

  window.CK08Reviewer = { mount, refresh, reset };
})();
