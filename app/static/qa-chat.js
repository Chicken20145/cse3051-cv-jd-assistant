"use strict";

(function initQaChatModule(root) {
  function isNonNegInt(v) { return typeof v === "number" && Number.isInteger(v) && v >= 0; }

  function parseUsage(u) {
    if (!u || typeof u !== "object") return null;
    if (u.source !== "ollama" && u.source !== "estimated" && u.source !== "none") return null;
    if (!isNonNegInt(u.prompt_tokens) || !isNonNegInt(u.completion_tokens) || !isNonNegInt(u.total_tokens)) return null;
    return { prompt_tokens: u.prompt_tokens, completion_tokens: u.completion_tokens, total_tokens: u.total_tokens, source: u.source };
  }

  function formatTurnTokenText(usage) {
    if (!usage) return "Chưa có dữ liệu token";
    if (usage.source === "none") return "Chưa gọi AI · 0 vào · 0 ra · 0 tổng";
    const prefix = usage.source === "estimated" ? "Ước tính" : "Thực tế";
    return `${prefix}: ${usage.total_tokens} tổng (${usage.prompt_tokens} vào · ${usage.completion_tokens} ra)`;
  }

  function summarizeTotals(turns) {
    let actualTotal = 0, estTotal = 0, promptTotal = 0, compTotal = 0;
    let hasActual = false, hasEst = false, hasNone = false, hasMissing = false, completed = 0;
    for (const t of turns) {
      if (t.state !== "done") continue;
      completed += 1;
      const u = t.usage;
      if (!u) { hasMissing = true; continue; }
      if (u.source === "none") { hasNone = true; continue; }
      promptTotal += u.prompt_tokens;
      compTotal += u.completion_tokens;
      if (u.source === "ollama") { hasActual = true; actualTotal += u.total_tokens; }
      else if (u.source === "estimated") { hasEst = true; estTotal += u.total_tokens; }
    }
    if (!completed) return "";
    const sum = actualTotal + estTotal;
    const missNote = hasMissing ? " · Một số lượt chưa có dữ liệu token" : "";
    if (hasActual && hasEst) return `Tổng phiên: ${sum} token (${promptTotal} vào · ${compTotal} ra · Thực tế: ${actualTotal} · Ước tính: ${estTotal})${missNote}`;
    if (hasEst) return `Tổng phiên: ${estTotal} token (${promptTotal} vào · ${compTotal} ra · Ước tính)${missNote}`;
    if (hasActual) return `Tổng phiên: ${actualTotal} token (${promptTotal} vào · ${compTotal} ra · Thực tế)${missNote}`;
    if (hasNone && !hasMissing) return "Tổng phiên: 0 token (Chưa gọi AI)";
    return "Tổng phiên: chưa có đủ dữ liệu token";
  }

  function createQaChat(opts) {
    const doc = opts.document;
    const els = opts.elements || {};
    const askApi = opts.askApi;
    const getSessionGen = opts.getSessionGen || (() => 0);
    const docTitle = opts.docTitle || ((id) => `#${id}`);
    const setStatus = opts.setStatus || (() => {});
    const labels = {
      loading: "Đang tra cứu tài liệu và kiểm chứng câu trả lời…",
      abstained: "Ngoài phạm vi / Chưa đủ căn cứ",
      grounded: "Có căn cứ trích dẫn",
      ...(opts.labels || {}),
    };
    const copyText = opts.copyText || (async (text) => {
      if (typeof navigator === "undefined" || !navigator.clipboard?.writeText) {
        throw new Error("clipboard_unavailable");
      }
      await navigator.clipboard.writeText(text);
    });

    let turns = [], chatGen = 0, inFlight = false, reqAbort = null;

    function mk(tag, text, cls) {
      const n = doc.createElement(tag);
      if (cls) n.className = cls;
      if (text !== undefined && text !== null) n.textContent = text;
      return n;
    }

    function syncControls() {
      const hasTurns = turns.length > 0;
      if (els.clearBtn) els.clearBtn.disabled = !hasTurns;
      if (els.copyBtn) els.copyBtn.disabled = !hasTurns;
      if (els.submitBtn) els.submitBtn.disabled = inFlight;
      if (els.list) inFlight ? els.list.setAttribute("aria-busy", "true") : els.list.removeAttribute("aria-busy");
    }

    function render() {
      if (els.summary) {
        const text = summarizeTotals(turns);
        els.summary.textContent = text;
        els.summary.hidden = !text;
      }
      if (els.list) {
        els.list.replaceChildren();
        if (!turns.length) {
          els.list.append(mk("p", "Chưa có câu hỏi nào trong phiên này. Hãy nhập câu hỏi bên dưới.", "empty-state muted"));
        } else {
          for (const turn of turns) {
            const art = mk("article", null, "qa-turn");
            const qBox = mk("div", null, "qa-question");
            qBox.append(mk("span", "Bạn", "qa-role"), mk("p", turn.question));
            art.append(qBox);

            const aBox = mk("div", null, "qa-answer");
            if (turn.state === "pending") {
              aBox.append(mk("p", labels.loading, "muted"));
            } else if (turn.state === "error") {
              aBox.append(mk("div", turn.error || "Không thể gửi câu hỏi lúc này.", "alert-box"));
              const retryBtn = mk("button", "Thử lại", "btn secondary qa-retry");
              retryBtn.type = "button";
              retryBtn.disabled = inFlight;
              retryBtn.onclick = () => { void runTurn(turn); };
              aBox.append(retryBtn);
            } else {
              const meta = mk("div", null, "job-meta qa-meta");
              meta.append(turn.abstained
                ? mk("span", labels.abstained, "badge warn")
                : mk("span", labels.grounded, "badge ok"));
              meta.append(mk("span", formatTurnTokenText(turn.usage), "muted qa-token-line"));
              aBox.append(meta);
              aBox.append(turn.abstained ? mk("div", turn.answer, "alert-box") : mk("p", turn.answer));
              if (turn.citations && turn.citations.length) {
                const citWrap = mk("div", null, "qa-citations");
                for (const c of turn.citations) {
                  citWrap.append(mk("blockquote", `${docTitle(c.document_id)}: “${c.quote}”`));
                }
                aBox.append(citWrap);
              }
            }
            art.append(aBox);
            els.list.append(art);
          }
        }
      }
      syncControls();
    }

    async function runTurn(turn) {
      if (inFlight) return;
      inFlight = true;
      const myChatGen = chatGen;
      const mySessionGen = getSessionGen();
      turn.state = "pending";
      turn.error = "";
      reqAbort = typeof AbortController !== "undefined" ? new AbortController() : null;
      render();
      try {
        const data = await askApi(turn.question, reqAbort ? reqAbort.signal : undefined, mySessionGen);
        if (myChatGen !== chatGen || mySessionGen !== getSessionGen()) return;
        turn.state = "done";
        turn.answer = String(data?.answer || "");
        turn.abstained = Boolean(data?.abstained);
        turn.citations = Array.isArray(data?.citations) ? data.citations : [];
        turn.usage = parseUsage(data?.token_usage);
      } catch (err) {
        if (err?.stale || err?.name === "AbortError" || myChatGen !== chatGen || mySessionGen !== getSessionGen()) return;
        turn.state = "error";
        turn.error = err?.message || "Không thể gửi câu hỏi lúc này.";
      } finally {
        if (myChatGen === chatGen && mySessionGen === getSessionGen()) {
          inFlight = false;
          reqAbort = null;
          render();
        }
      }
    }

    async function submitQuestion(rawQuestion) {
      const question = String(rawQuestion || "").trim();
      if (!question || inFlight) return;
      const turn = { question, state: "pending", answer: "", abstained: false, citations: [], usage: null, error: "" };
      turns.push(turn);
      if (els.input) els.input.value = "";
      await runTurn(turn);
    }

    function resetInternal(announce) {
      chatGen += 1;
      inFlight = false;
      if (reqAbort) {
        try { reqAbort.abort(); } catch { /* ignore */ }
        reqAbort = null;
      }
      turns = [];
      if (els.input) els.input.value = "";
      render();
      if (announce) setStatus("Đã xóa hội thoại.");
    }

    function formatTranscript() {
      const blocks = [];
      turns.forEach((t, idx) => {
        const lines = [`[${idx + 1}] Bạn: ${t.question}`];
        if (t.state === "pending") {
          lines.push("Trợ lý: (Đang xử lý…)");
        } else if (t.state === "error") {
          lines.push(`Trợ lý (lỗi): ${t.error}`);
        } else {
          lines.push(`Trợ lý: ${t.answer}`);
          for (const c of t.citations || []) {
            lines.push(`Nguồn (${docTitle(c.document_id)}): "${c.quote}"`);
          }
          lines.push(`Token: ${formatTurnTokenText(t.usage)}`);
        }
        blocks.push(lines.join("\n"));
      });
      const summary = summarizeTotals(turns);
      if (summary) blocks.push(summary);
      return blocks.join("\n\n");
    }

    async function copy() {
      if (!turns.length) return;
      const myChatGen = chatGen, mySessionGen = getSessionGen();
      try {
        await copyText(formatTranscript());
        if (myChatGen !== chatGen || mySessionGen !== getSessionGen()) return;
        setStatus("Đã sao chép hội thoại.");
      } catch {
        if (myChatGen !== chatGen || mySessionGen !== getSessionGen()) return;
        setStatus("Không thể sao chép hội thoại. Vui lòng thử lại.");
      }
    }

    if (els.form) els.form.addEventListener("submit", (e) => { e.preventDefault(); void submitQuestion(els.input ? els.input.value : ""); });
    if (els.clearBtn) els.clearBtn.addEventListener("click", () => resetInternal(true));
    if (els.copyBtn) els.copyBtn.addEventListener("click", () => { void copy(); });

    render();
    return { submitQuestion, clear: () => resetInternal(true), reset: () => resetInternal(false), copy, formatTranscript, getState: () => ({ turns: [...turns], inFlight }) };
  }

  const api = { createQaChat, parseUsage, formatTurnTokenText, summarizeTotals };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (root && typeof root === "object") root.CK08QaChat = api;
})(typeof window !== "undefined" ? window : globalThis);
