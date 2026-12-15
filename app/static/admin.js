"use strict";

(() => {
  const PENDING_STATES = new Set(["held_for_review", "pending_approval", "pending_screening", "needs_info"]);
  const PENDING_ORDER = { held_for_review: 0, pending_approval: 1, needs_info: 2, pending_screening: 3 };
  const TABS = [
    { key: "pending", label: "Cần xử lý" },
    { key: "all", label: "Tất cả" },
    { key: "approved", label: "Đã duyệt đăng" },
    { key: "needs_info", label: "Cần bổ sung" },
    { key: "rejected", label: "Đã từ chối" },
  ];
  const JOB_TYPE_LABELS = {
    internship: "Thực tập",
    fulltime: "Toàn thời gian",
    parttime: "Bán thời gian",
  };
  const WORK_MODE_LABELS = {
    onsite: "Tại văn phòng",
    hybrid: "Hybrid",
    remote: "Từ xa",
  };
  const SIGNAL_LABELS = {
    positive_candidate_fee: "Có khoản phí ứng viên",
    declared_candidate_fee: "Khai báo có thu phí",
    informal_contact_channel: "Liên hệ kênh ngoài cổng (Zalo/Telegram/...)",
    wide_salary_interval: "Khoảng lương rộng bất thường",
    salary_unpaid_or_wide_mismatch: "Lương mâu thuẫn mô tả",
    schedule_or_role_mismatch: "Mâu thuẫn ca làm / vị trí",
  };

  let bridge = null;
  let mounted = false;
  let activeTab = "pending";
  let searchQuery = "";
  let searchTimer = null;
  let auditFilter = "all";
  let auditCache = null;

  let overviewSeq = 0;
  let jobsSeq = 0;
  let auditSeq = 0;
  let metricsSeq = 0;

  let kpiContainer = null;
  let tabButtons = new Map();
  let searchInput = null;

  function isCurrentAdmin(sGen) {
    if (!bridge) return false;
    const sess = bridge.getSession();
    return Boolean(sess && (sess.isAuthed || sess.token) && sess.user && sess.user.role === "admin" && sGen === sess.sessionGen);
  }

  function formatDeadline(job) {
    let dt = null;
    if (job.data && job.data.expires_at) {
      dt = new Date(job.data.expires_at);
    } else if (typeof job.expires_at === "number") {
      dt = new Date(job.expires_at * 1000);
    }
    if (!dt || Number.isNaN(dt.getTime())) return "Chưa nêu hạn nộp";
    return "Hạn nộp: " + bridge.DATE_FMT.format(dt);
  }

  function stateBadgeClass(state) {
    if (state === "approved") return "badge ok";
    if (state === "held_for_review" || state === "needs_info") return "badge warn";
    if (state === "rejected") return "badge danger";
    if (state === "pending_approval" || state === "pending_screening") return "badge info";
    return "badge";
  }

  function updateTabState() {
    for (const [key, btn] of tabButtons.entries()) {
      const isActive = key === activeTab;
      btn.className = isActive ? "tab-btn active" : "tab-btn";
      btn.setAttribute("aria-pressed", isActive ? "true" : "false");
    }
  }

  function ensureWorkspace() {
    if (!bridge) return false;
    const ws = bridge.$("admin-workspace");
    if (!ws) return false;
    if (kpiContainer && ws.contains(kpiContainer)) return true;

    ws.replaceChildren();
    tabButtons.clear();

    kpiContainer = bridge.el("div", null, "kpi-grid");
    kpiContainer.id = "admin-kpi-grid";
    kpiContainer.setAttribute("aria-live", "polite");

    const toolbar = bridge.el("div", null, "split-toolbar");
    const tabBar = bridge.el("div", null, "tab-bar");
    tabBar.setAttribute("role", "group");
    tabBar.setAttribute("aria-label", "Lọc tin tuyển dụng theo trạng thái");

    for (const tab of TABS) {
      const btn = bridge.el("button", tab.label, tab.key === activeTab ? "tab-btn active" : "tab-btn");
      btn.type = "button";
      btn.dataset.adminTab = tab.key;
      btn.setAttribute("aria-pressed", tab.key === activeTab ? "true" : "false");
      btn.addEventListener("click", () => {
        if (activeTab === tab.key) return;
        activeTab = tab.key;
        updateTabState();
        const sess = bridge.getSession();
        if (sess && (sess.isAuthed || sess.token) && sess.user && sess.user.role === "admin") {
          loadAdminJobs(sess.sessionGen);
        }
      });
      tabButtons.set(tab.key, btn);
      tabBar.append(btn);
    }

    const searchLabel = bridge.el("label", "Tìm kiếm tin tuyển dụng", "sr-only");
    searchLabel.htmlFor = "admin-job-search";
    searchInput = bridge.el("input");
    searchInput.id = "admin-job-search";
    searchInput.type = "search";
    searchInput.placeholder = "Tìm theo mã tin, tiêu đề, doanh nghiệp...";
    searchInput.value = searchQuery;
    searchInput.addEventListener("input", () => {
      searchQuery = searchInput.value.trim();
      if (searchTimer) clearTimeout(searchTimer);
      searchTimer = setTimeout(() => {
        searchTimer = null;
        const sess = bridge.getSession();
        if (sess && (sess.isAuthed || sess.token) && sess.user && sess.user.role === "admin") {
          loadAdminJobs(sess.sessionGen);
        }
      }, 250);
    });

    toolbar.append(tabBar, searchLabel, searchInput);
    ws.append(kpiContainer, toolbar);
    return true;
  }

  function makeKpiCard(label, value, detail) {
    const card = bridge.el("div", null, "kpi-card");
    card.append(
      bridge.el("div", label, "kpi-label"),
      bridge.el("div", String(value), "kpi-value")
    );
    if (detail) card.append(bridge.el("div", detail, "muted"));
    return card;
  }

  function renderOverview(data) {
    if (!ensureWorkspace() || !kpiContainer) return;
    kpiContainer.replaceChildren();

    const jobs = data.jobs_by_state || {};
    const apps = data.applications_by_status || {};
    const users = data.users_by_role || {};

    const held = Number(jobs.held_for_review || 0);
    const pendingApproval = Number(jobs.pending_approval || 0);
    const pendingScreening = Number(jobs.pending_screening || 0);
    const pendingTotal = held + pendingApproval + pendingScreening;
    const pendingParts = [`Cần rà soát: ${held}`, `Chờ duyệt: ${pendingApproval}`];
    if (pendingScreening > 0) pendingParts.push(`Chờ sàng lọc: ${pendingScreening}`);

    const approvedCount = Number(jobs.approved || 0);
    const rejectedCount = Number(jobs.rejected || 0);

    const totalApps = Number(data.total_applications || 0);
    const appBreakdown = Object.entries(bridge.APP_STATUS || {
      submitted: "Đã nhận",
      reviewing: "Đang xem",
      shortlisted: "Phù hợp",
      rejected: "Từ chối",
    }).map(([k, lbl]) => `${lbl}: ${Number(apps[k] || 0)}`).join(" · ");

    const cvCount = Number(data.cv_count || 0);
    const jdCount = Number(data.jd_doc_count || 0);
    const srcCount = Number(data.source_doc_count || 0);
    const totalDocs = cvCount + jdCount + srcCount;

    const auditCount = Number(data.audit_count || 0);
    const userParts = [];
    if (users.student != null) userParts.push(`SV: ${users.student}`);
    if (users.reviewer != null) userParts.push(`NTD: ${users.reviewer}`);
    if (users.admin != null) userParts.push(`QTV: ${users.admin}`);

    kpiContainer.append(
      makeKpiCard("Tin chờ duyệt / cần rà soát", pendingTotal, pendingParts.join(" · ")),
      makeKpiCard("Tin đang mở (đã duyệt)", approvedCount, `Đã từ chối: ${rejectedCount}`),
      makeKpiCard("Tổng đơn ứng tuyển", totalApps, appBreakdown),
      makeKpiCard("Tổng CV / tài liệu", totalDocs, `CV: ${cvCount} · JD: ${jdCount} · Nguồn: ${srcCount}`),
      makeKpiCard("Tổng nhật ký hoạt động", auditCount, userParts.length ? `Tài khoản — ${userParts.join(" · ")}` : "Bản ghi hệ thống")
    );
  }

  async function loadOverview(sGen) {
    if (!isCurrentAdmin(sGen)) return;
    ensureWorkspace();
    const seq = ++overviewSeq;
    try {
      const data = await bridge.api("/admin/overview", {}, undefined, sGen);
      if (!isCurrentAdmin(sGen) || seq !== overviewSeq) return;
      renderOverview(data);
    } catch (err) {
      if (err.stale || err.name === "AbortError" || !isCurrentAdmin(sGen) || seq !== overviewSeq) return;
      if (kpiContainer) {
        kpiContainer.replaceChildren(bridge.el("p", err.message || "Không thể tải số liệu tổng quan.", "muted"));
      }
    }
  }

  function renderJobCard(j) {
    const data = j.data || {};
    const card = bridge.el("article", null, "job-card");

    const head = bridge.el("div", null, "job-card-head");
    const titleWrap = bridge.el("div");
    titleWrap.append(
      bridge.el("h3", `${data.title || j.job_id} (${j.job_id} v${j.version})`),
      bridge.el("p", data.employer || "Chưa nêu doanh nghiệp", "muted")
    );
    const stLabel = (bridge.JOB_STATE && bridge.JOB_STATE[j.state]) || j.state;
    head.append(titleWrap, bridge.el("span", stLabel, stateBadgeClass(j.state)));
    card.append(head);

    const meta = bridge.el("div", null, "job-meta");
    meta.append(
      bridge.el("span", data.location || "Chưa nêu địa điểm"),
      bridge.el("span", bridge.formatPay(data.salary)),
      bridge.el("span", formatDeadline(j))
    );
    if (data.job_type) {
      meta.append(bridge.el("span", JOB_TYPE_LABELS[data.job_type] || data.job_type, "badge"));
    }
    card.append(meta);

    if (j.screening && typeof j.screening.risk_score === "number") {
      const scoreRow = bridge.el("div", null, "job-meta");
      const thresholdText = typeof j.screening.threshold === "number"
        ? ` / ngưỡng ${j.screening.threshold.toFixed(3)}`
        : "";
      const scoreText = `Điểm rủi ro M9: ${j.screening.risk_score.toFixed(3)}${thresholdText}`;
      const scoreBadge = bridge.el("span", scoreText, j.state === "held_for_review" ? "badge warn" : "badge");
      scoreRow.append(scoreBadge);
      card.append(scoreRow);
    }

    if (j.screening && j.screening.admin_decision && j.screening.admin_decision.reason) {
      card.append(bridge.el("div", `Ghi chú duyệt trước đó: ${j.screening.admin_decision.reason}`, "reason-box"));
    }

    const det = bridge.el("details");
    det.append(bridge.el("summary", "Xem chi tiết mô tả & yêu cầu"));
    const body = bridge.el("div", null, "job-detail-body");

    if (data.work_mode || data.fee) {
      const extraMeta = bridge.el("div", null, "job-meta");
      if (data.work_mode) {
        extraMeta.append(bridge.el("span", `Hình thức: ${WORK_MODE_LABELS[data.work_mode] || data.work_mode}`));
      }
      if (data.fee) {
        const feeText = data.fee.status === "no"
          ? "Không thu phí"
          : (data.fee.note ? `Phí: ${data.fee.note}` : "Phí: cần xác minh");
        extraMeta.append(bridge.el("span", feeText));
      }
      body.append(extraMeta);
    }

    if (data.description) {
      const descBlock = bridge.el("div", null, "job-detail-block");
      descBlock.append(bridge.el("div", "Mô tả công việc", "job-detail-label"), bridge.el("p", data.description));
      body.append(descBlock);
    }

    if (data.requirements) {
      const reqBlock = bridge.el("div", null, "job-detail-block");
      reqBlock.append(bridge.el("div", "Yêu cầu ứng viên", "job-detail-label"), bridge.el("p", data.requirements));
      body.append(reqBlock);
    }

    if (j.screening && j.screening.signal_points && typeof j.screening.signal_points === "object") {
      const signals = Object.entries(j.screening.signal_points).filter(([, pts]) => Number(pts) > 0);
      if (signals.length) {
        const sigBlock = bridge.el("div", null, "job-detail-block");
        sigBlock.append(
          bridge.el("div", "Dấu hiệu cần xem lại", "job-detail-label"),
          bridge.el("p", signals.map(([k, v]) => `${SIGNAL_LABELS[k] || k}: +${v}`).join(" · "))
        );
        body.append(sigBlock);
      }
    }

    if (Array.isArray(j.screening?.review_flags) && j.screening.review_flags.length) {
      const labels = {
        positive_candidate_fee: "Có yêu cầu đóng phí", declared_candidate_fee: "Tin có khai báo thu phí",
        wide_salary_interval: "Khoảng lương cần kiểm tra", informal_contact_channel: "Kênh liên hệ cần xác minh",
        salary_unpaid_or_wide_mismatch: "Thông tin thu nhập chưa nhất quán",
        schedule_or_role_mismatch: "Công việc hoặc lịch làm cần kiểm tra"
      };
      const details = j.screening.review_flags.map(f => labels[f.code]).filter(Boolean);
      if (details.length) {
        const note = bridge.el("div", null, "job-detail-block");
        note.append(bridge.el("div", "Dấu hiệu cần xem lại", "job-detail-label"), bridge.el("p", details.join(". ")));
        body.append(note);
      }
    }
    det.append(body);
    card.append(det);

    const decisionRow = bridge.el("div", null, "inline-row");
    const noteField = bridge.el("div", null, "field");
    const noteInputId = `admin-note-${j.job_id}-${j.version}`;
    const noteLabel = bridge.el("label", "Lý do / ghi chú duyệt", "sr-only");
    noteLabel.htmlFor = noteInputId;
    const noteInput = bridge.el("input");
    noteInput.id = noteInputId;
    noteInput.type = "text";
    noteInput.maxLength = 300;
    noteInput.placeholder = j.state === "held_for_review"
      ? "Bắt buộc nhập lý do nếu duyệt (hoặc ghi chú từ chối)..."
      : "Lý do / ghi chú duyệt (tùy chọn)";
    noteInput.setAttribute("aria-label", `Lý do / ghi chú duyệt cho ${j.job_id} phiên bản ${j.version}`);
    noteField.append(noteLabel, noteInput);

    const actionWrap = bridge.el("div", null, "actions");

    const submitDecision = (decision, ev) => {
      bridge.withBusy(ev.currentTarget, async (sg) => {
        if (!isCurrentAdmin(sg)) return;
        const reason = noteInput.value.trim();
        const payload = reason ? { decision, reason } : { decision };
        await bridge.postJson(
          `/job-versions/${encodeURIComponent(j.job_id)}/${j.version}/decision`,
          payload,
          undefined,
          sg
        );
        if (!isCurrentAdmin(sg)) return;
        if (decision === "approved") {
          bridge.setStatus(`Đã duyệt đăng tin ${j.job_id} (v${j.version}).`);
        } else if (j.state === "approved") {
          bridge.setStatus(`Đã gỡ tin ${j.job_id} (v${j.version}) khỏi danh mục công khai.`);
        } else {
          bridge.setStatus(`Đã từ chối tin ${j.job_id} (v${j.version}).`);
        }
        await Promise.all([loadOverview(sg), loadAdminJobs(sg), bridge.loadJobs(0, sg)]);
      });
    };

    if (j.state !== "approved") {
      const approveBtn = bridge.el("button", "Duyệt đăng", "btn primary");
      approveBtn.type = "button";
      if (j.state === "pending_screening" || j.state === "rejected" || j.state === "needs_info") {
        approveBtn.disabled = true;
        approveBtn.title = j.state === "pending_screening"
          ? "Tin chưa qua sàng lọc M9"
          : "Cần nhà tuyển dụng nộp phiên bản mới";
      }
      approveBtn.addEventListener("click", (ev) => {
        if (j.state === "held_for_review" && !noteInput.value.trim()) {
          bridge.setStatus("Tin bị M9 giữ rà soát cần ghi rõ lý do xác nhận báo nhầm trước khi duyệt.");
          noteInput.focus();
          return;
        }
        submitDecision("approved", ev);
      });

      const infoBtn = bridge.el("button", "Yêu cầu bổ sung", "btn secondary");
      infoBtn.type = "button";
      if (j.state === "rejected") infoBtn.disabled = true;
      infoBtn.addEventListener("click", (ev) => {
        if (!noteInput.value.trim()) {
          bridge.setStatus("Vui lòng nhập nội dung yêu cầu nhà tuyển dụng bổ sung.");
          noteInput.focus();
          return;
        }
        submitDecision("needs_info", ev);
      });

      const rejectBtn = bridge.el("button", "Từ chối", "btn secondary");
      rejectBtn.type = "button";
      rejectBtn.addEventListener("click", (ev) => submitDecision("rejected", ev));

      actionWrap.append(approveBtn, infoBtn, rejectBtn);
    } else {
      const takedownBtn = bridge.el("button", "Gỡ / Từ chối", "btn secondary");
      takedownBtn.type = "button";
      takedownBtn.addEventListener("click", (ev) => submitDecision("rejected", ev));

      actionWrap.append(takedownBtn);
    }

    decisionRow.append(noteField, actionWrap);
    card.append(decisionRow);
    return card;
  }

  async function loadAdminJobs(sGen) {
    if (!isCurrentAdmin(sGen)) return;
    ensureWorkspace();
    const list = bridge.$("admin-jobs-list");
    if (!list) return;

    const seq = ++jobsSeq;
    const params = new URLSearchParams({ limit: "100" });
    if (activeTab === "pending") {
      params.set("state", "held_for_review,pending_approval,pending_screening,needs_info");
    } else if (activeTab === "approved" || activeTab === "rejected" || activeTab === "needs_info") {
      params.set("state", activeTab);
    }
    if (searchQuery) {
      params.set("q", searchQuery);
    }

    try {
      const data = await bridge.api(`/job-versions?${params.toString()}`, {}, undefined, sGen);
      if (!isCurrentAdmin(sGen) || seq !== jobsSeq) return;

      let items = Array.isArray(data.items) ? data.items.slice() : [];
      if (activeTab === "pending") {
        items = items
          .filter((j) => PENDING_STATES.has(j.state))
          .sort((a, b) => (PENDING_ORDER[a.state] ?? 9) - (PENDING_ORDER[b.state] ?? 9));
      }

      list.replaceChildren();
      if (!items.length) {
        const emptyMsg = activeTab === "pending"
          ? "Không có tin tuyển dụng nào đang chờ duyệt hoặc cần rà soát."
          : "Không tìm thấy tin tuyển dụng phù hợp bộ lọc hiện tại.";
        list.append(bridge.el("p", emptyMsg, "empty-state"));
        return;
      }

      for (const j of items) {
        list.append(renderJobCard(j));
      }
    } catch (err) {
      if (err.stale || err.name === "AbortError" || !isCurrentAdmin(sGen) || seq !== jobsSeq) return;
      list.replaceChildren(bridge.el("p", err.message || "Không thể tải danh sách tin tuyển dụng.", "muted"));
    }
  }

  function renderAuditResult() {
    if (!bridge || !auditCache) return;
    const box = bridge.$("admin-result");
    if (!box) return;

    const allItems = auditCache.items || [];
    const filtered = auditFilter === "errors"
      ? allItems.filter((row) => Number(row.status) >= 400)
      : allItems;

    box.replaceChildren();
    const wrap = bridge.el("div", null, "stack");

    const toolbar = bridge.el("div", null, "split-toolbar");
    const toggleBar = bridge.el("div", null, "tab-bar");
    toggleBar.setAttribute("role", "group");
    toggleBar.setAttribute("aria-label", "Lọc nhật ký hoạt động");

    const opts = [
      { key: "all", label: "Tất cả" },
      { key: "errors", label: "Chỉ lỗi ≥400" },
    ];
    for (const opt of opts) {
      const btn = bridge.el("button", opt.label, opt.key === auditFilter ? "tab-btn active" : "tab-btn");
      btn.type = "button";
      btn.setAttribute("aria-pressed", opt.key === auditFilter ? "true" : "false");
      btn.addEventListener("click", () => {
        if (auditFilter === opt.key) return;
        auditFilter = opt.key;
        renderAuditResult();
      });
      toggleBar.append(btn);
    }

    const summary = bridge.el(
      "span",
      `Hiển thị ${filtered.length} / ${allItems.length} bản ghi gần nhất (tổng ${auditCache.total})`,
      "muted"
    );
    toolbar.append(toggleBar, summary);
    wrap.append(toolbar);

    if (!filtered.length) {
      wrap.append(bridge.el("p", "Không có bản ghi nhật ký phù hợp bộ lọc hiện tại.", "empty-state"));
      box.append(wrap);
      return;
    }

    const list = bridge.el("div", null, "card-list");
    for (const row of filtered) {
      const item = bridge.el("div", null, "job-card");
      const meta = bridge.el("div", null, "job-meta");
      const isErr = Number(row.status) >= 400;
      const statusText = isErr ? `Lỗi ${row.status}` : `Thành công ${row.status}`;
      meta.append(
        bridge.el("span", new Date(row.created_at * 1000).toLocaleString("vi-VN")),
        bridge.el("span", statusText, isErr ? "badge danger" : "badge ok"),
        bridge.el("span", row.action || "")
      );
      if (row.user_id != null) {
        meta.append(bridge.el("span", `Người dùng #${row.user_id}`));
      }
      item.append(meta);
      list.append(item);
    }
    wrap.append(list);
    box.append(wrap);
  }

  async function loadAudit(sGen) {
    if (!isCurrentAdmin(sGen)) return;
    const seq = ++auditSeq;
    const chartWrap = bridge.$("chart-wrap");
    if (chartWrap) chartWrap.hidden = true;
    const data = await bridge.api("/audit-events?limit=50", {}, undefined, sGen);
    if (!isCurrentAdmin(sGen) || seq !== auditSeq) return;
    auditCache = { items: data.items || [], total: Number(data.total || (data.items ? data.items.length : 0)) };
    renderAuditResult();
    bridge.$("admin-result")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  async function loadMetrics(sGen) {
    if (!isCurrentAdmin(sGen)) return;
    const seq = ++metricsSeq;
    const m = await bridge.api("/metrics", {}, undefined, sGen);
    if (!isCurrentAdmin(sGen) || seq !== metricsSeq) return;

    auditCache = null;
    const box = bridge.$("admin-result");
    if (box) {
      box.replaceChildren(
        bridge.el("p", `Hiện có ${m.cv_count} CV, ${m.jd_count} JD và ${m.application_count} đơn ứng tuyển.`)
      );
    }
    const chart = bridge.$("chart");
    if (chart) {
      const values = [m.cv_count, m.jd_count, m.application_count];
      const max = Math.max(1, ...values);
      chart.replaceChildren();
      for (const v of values) {
        const bar = bridge.el("div", null, "bar");
        bar.style.height = (v / max * 120) + "px";
        bar.append(bridge.el("span", String(v)));
        chart.append(bar);
      }
    }
    const chartWrap = bridge.$("chart-wrap");
    if (chartWrap) {
      chartWrap.hidden = false;
      chartWrap.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }

  function mount(b) {
    bridge = b;
    if (mounted || !bridge) return;
    mounted = true;

    const reloadBtn = bridge.$("reload-admin-jobs");
    if (reloadBtn) {
      reloadBtn.onclick = (ev) => bridge.withBusy(ev.currentTarget, (sGen) => refresh(sGen));
    }

    const auditBtn = bridge.$("audit");
    if (auditBtn) {
      auditBtn.onclick = (ev) => bridge.withBusy(ev.currentTarget, (sGen) => loadAudit(sGen));
    }

    const metricsBtn = bridge.$("metrics");
    if (metricsBtn) {
      metricsBtn.onclick = (ev) => bridge.withBusy(ev.currentTarget, (sGen) => loadMetrics(sGen));
    }
  }

  async function loadSurveys(sGen) {
    if (!isCurrentAdmin(sGen)) return;
    const host = bridge.$("admin-surveys-section");
    if (!host) return;
    try {
      const data = await bridge.api("/survey-rounds?limit=20", {}, undefined, sGen);
      if (!isCurrentAdmin(sGen)) return;
      host.replaceChildren();
      host.append(bridge.el("h3", "Khảo sát tình hình việc làm"));

      const form = bridge.el("form", null, "stack");
      const mkField = (id, labelText, ph, val = "") => {
        const wrap = bridge.el("div", null, "field");
        const lbl = bridge.el("label", labelText);
        lbl.htmlFor = id;
        const inp = bridge.el("input");
        inp.id = id; inp.placeholder = ph; inp.value = val;
        wrap.append(lbl, inp);
        return { wrap, inp };
      };
      const fCodeWrap = mkField("sr-code", "Mã đợt khảo sát", "vd: KS-2026-Q4");
      const fTitleWrap = mkField("sr-title", "Tên đợt khảo sát", "vd: Khảo sát việc làm K2026");
      const fCohortWrap = mkField("sr-cohort", "Khóa sinh viên", "vd: K2026");
      const fIdsWrap = mkField("sr-student-ids", "ID sinh viên (cách nhau dấu phẩy)", "vd: 1,2");
      const fCode = fCodeWrap.inp, fTitle = fTitleWrap.inp, fCohort = fCohortWrap.inp, fIds = fIdsWrap.inp;
      const gridRow = bridge.el("div", null, "two-col");
      gridRow.append(fCodeWrap.wrap, fTitleWrap.wrap, fCohortWrap.wrap, fIdsWrap.wrap);
      const createBtn = bridge.el("button", "Tạo đợt khảo sát", "btn primary");
      createBtn.type = "submit";
      const btnRow = bridge.el("div", null, "actions");
      btnRow.append(createBtn);
      form.append(gridRow, btnRow);
      form.addEventListener("submit", (ev) => {
        ev.preventDefault();
        const code = fCode.value.trim().replace(/\s*-\s*/g, "-").replace(/\s+/g, "-");
        const title = fTitle.value.trim();
        if (!/^[A-Za-z0-9][A-Za-z0-9._-]{1,63}$/.test(code)) {
          bridge.setStatus("Mã đợt cần 2–64 ký tự chữ không dấu, số, dấu chấm/gạch ngang (vd: BEO-99-88).");
          return;
        }
        if (!title) { bridge.setStatus("Vui lòng nhập tên đợt khảo sát."); return; }
        const ids = fIds.value.split(",").map((x) => Number(x.trim())).filter((n) => Number.isInteger(n) && n > 0);
        bridge.withBusy(createBtn, async (sg) => {
          await bridge.postJson("/survey-rounds", {
            code, title, cohort: fCohort.value.trim() || "K2026",
            snapshot_date: new Date().toISOString().slice(0, 10),
            deadline_at: Math.floor(Date.now() / 1000) + 14 * 86400,
            timezone: "Asia/Ho_Chi_Minh", student_ids: ids,
          }, undefined, sg);
          if (!isCurrentAdmin(sg)) return;
          bridge.setStatus(`Đã tạo đợt khảo sát ${code}.`);
          await loadSurveys(sg);
        });
      });
      host.append(form);

      const list = bridge.el("div", null, "card-list");
      const items = data.items || [];
      if (!items.length) {
        list.append(bridge.el("p", "Chưa có đợt khảo sát việc làm nào.", "muted"));
      }
      for (const r of items) {
        const card = bridge.el("article", null, "job-card");
        const head = bridge.el("div", null, "job-card-head");
        const info = bridge.el("div");
        info.append(
          bridge.el("h3", `${r.title} (${r.code})`),
          bridge.el("p", `Khóa: ${r.cohort} · Mốc: ${r.snapshot_date}`, "muted"),
        );
        head.append(info, bridge.el("span", r.status === "open" ? "Đang mở" : "Đã đóng", r.status === "open" ? "badge ok" : "badge muted"));
        card.append(head);

        const repBox = bridge.el("div", null, "stack");
        const actions = bridge.el("div", null, "actions");
        const viewBtn = bridge.el("button", "Xem báo cáo", "btn secondary");
        viewBtn.type = "button";
        viewBtn.onclick = (ev) => bridge.withBusy(ev.currentTarget, async (sg) => {
          const rep = await bridge.api(`/survey-rounds/${r.id}/report`, {}, undefined, sg);
          if (!isCurrentAdmin(sg)) return;
          repBox.replaceChildren();
          const grid = bridge.el("div", null, "kpi-grid");
          const empSplit = typeof rep.employment_rate === "number"
            ? `${rep.employment_rate.toFixed(2)}% / ${(100 - rep.employment_rate).toFixed(2)}%`
            : rep.employment_rate_display;
          grid.append(
            makeKpiCard("Tỷ lệ có / không có việc làm", empSplit, `Có việc: ${rep.employed_count} / Không có việc: ${rep.unemployed_count}`),
            makeKpiCard("Tỷ lệ phản hồi hợp lệ", rep.valid_response_rate_display, `Xác định: ${rep.valid_determined_count} / Đối tượng: ${rep.eligible_count}`),
            makeKpiCard("Chưa rõ / Chưa phản hồi", `${rep.unknown_count} / ${rep.non_responder_count}`, `Chỉ gửi muộn: ${rep.late_only_count}`),
          );
          repBox.append(grid);
        });
        actions.append(viewBtn);
        const csvBtn = bridge.el("button", "Tải CSV ẩn danh", "btn secondary");
        csvBtn.type = "button";
        csvBtn.onclick = (ev) => bridge.withBusy(ev.currentTarget, async (sg) => {
          const sess = bridge.getSession();
          const headers = sess.token ? { Authorization: "Bearer " + sess.token } : {};
          const res = await fetch(`/api/v1/survey-rounds/${r.id}/report.csv`, { credentials: "same-origin", headers });
          if (!res.ok || !isCurrentAdmin(sg)) return;
          const blob = await res.blob();
          const url = URL.createObjectURL(blob);
          const a = bridge.el("a");
          a.href = url; a.download = `${r.code}-bao-cao.csv`; a.click();
          setTimeout(() => URL.revokeObjectURL(url), 1000);
        });
        actions.append(csvBtn);
        if (r.status === "open") {
          const closeBtn = bridge.el("button", "Đóng đợt", "btn secondary");
          closeBtn.type = "button";
          closeBtn.onclick = (ev) => bridge.withBusy(ev.currentTarget, async (sg) => {
            await bridge.postJson(`/survey-rounds/${r.id}/close`, {}, undefined, sg);
            if (isCurrentAdmin(sg)) await loadSurveys(sg);
          });
          actions.append(closeBtn);
        }
        card.append(actions, repBox);
        list.append(card);
      }
      host.append(list);
    } catch { /* ignore */ }
  }

  async function refresh(sGen) {
    if (!bridge) return;
    const gen = sGen === undefined ? bridge.getSession().sessionGen : sGen;
    if (!isCurrentAdmin(gen)) return;
    ensureWorkspace();
    await Promise.all([loadOverview(gen), loadAdminJobs(gen), loadSurveys(gen)]);
  }

  function reset() {
    overviewSeq++;
    jobsSeq++;
    auditSeq++;
    metricsSeq++;
    if (searchTimer) {
      clearTimeout(searchTimer);
      searchTimer = null;
    }
    activeTab = "pending";
    searchQuery = "";
    auditFilter = "all";
    auditCache = null;
    kpiContainer = null;
    searchInput = null;
    tabButtons.clear();

    if (!bridge) return;
    const ws = bridge.$("admin-workspace");
    if (ws) ws.replaceChildren();
    const surv = bridge.$("admin-surveys-section");
    if (surv) surv.replaceChildren();
    const list = bridge.$("admin-jobs-list");
    if (list) list.replaceChildren();
    const res = bridge.$("admin-result");
    if (res) res.replaceChildren();
    const chartWrap = bridge.$("chart-wrap");
    if (chartWrap) chartWrap.hidden = true;
  }

  window.CK08Admin = { mount, refresh, reset };
})();
