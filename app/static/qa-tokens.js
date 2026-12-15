"use strict";

(function initQaTokensModule(root) {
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

  const api = { parseUsage, formatTurnTokenText, summarizeTotals };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (root && typeof root === "object") root.CK08QaTokens = api;
})(typeof window !== "undefined" ? window : globalThis);
