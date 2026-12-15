"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { makeHarness, deferred } = require("./chat_ui_harness.js");

test("renders three successive turns in order with accurate token labels and totals", async () => {
  const replies = [
    {
      answer: "Tối thiểu 8 tuần.",
      abstained: false,
      citations: [{ document_id: 7, version: 1, section: "document", quote: "Thời gian thực tập tối thiểu 8 tuần." }],
      token_usage: { prompt_tokens: 100, completion_tokens: 20, total_tokens: 120, source: "ollama" },
    },
    {
      answer: "Nộp báo cáo định dạng PDF.",
      abstained: false,
      citations: [{ document_id: 8, version: 1, section: "document", quote: "Hồ sơ nộp bản PDF." }],
      token_usage: { prompt_tokens: 40, completion_tokens: 10, total_tokens: 50, source: "estimated" },
    },
    {
      answer: "Yêu cầu không hợp lệ.",
      abstained: true,
      citations: [],
      token_usage: { prompt_tokens: 0, completion_tokens: 0, total_tokens: 0, source: "none" },
    },
  ];
  let idx = 0;
  const h = makeHarness(async () => replies[idx++], async () => {});

  assert.equal(h.elements.clearBtn.disabled, true);
  assert.equal(h.elements.copyBtn.disabled, true);

  await h.chat.submitQuestion("Câu hỏi 1?");
  await h.chat.submitQuestion("Câu hỏi 2?");
  await h.chat.submitQuestion("Câu hỏi 3?");

  const turns = h.elements.list.findAll((n) => n.className.includes("qa-turn"));
  assert.equal(turns.length, 3);
  assert.match(turns[0].textContent, /Câu hỏi 1\?/);
  assert.match(turns[0].textContent, /Tối thiểu 8 tuần\./);
  assert.match(turns[0].textContent, /Tài liệu #7/);
  assert.match(turns[0].textContent, /120/);
  assert.match(turns[1].textContent, /Ước tính/);
  assert.match(turns[2].textContent, /Chưa gọi AI/);
  assert.match(h.elements.summary.textContent, /170/);
  assert.match(h.elements.summary.textContent, /120/);
  assert.match(h.elements.summary.textContent, /50/);
  assert.equal(h.elements.clearBtn.disabled, false);
  assert.equal(h.elements.copyBtn.disabled, false);
});

test("missing token metadata does not display measured zero", async () => {
  const h = makeHarness(async () => ({
    answer: "Có trả lời.",
    abstained: false,
    citations: [{ document_id: 1, version: 1, section: "document", quote: "Trích dẫn." }],
  }), async () => {});
  await h.chat.submitQuestion("Hỏi không có metadata?");
  assert.doesNotMatch(h.elements.list.textContent, /Thực tế:\s*0/);
  assert.match(h.elements.list.textContent, /Chưa có dữ liệu token/);
});

test("preserves earlier turns on error, blocks duplicate concurrent submit, and supports retry", async () => {
  const d = deferred();
  let calls = 0;
  const h = makeHarness(async (q) => {
    calls += 1;
    if (calls === 1) {
      return {
        answer: "Đáp án 1.", abstained: false,
        citations: [{ document_id: 1, version: 1, section: "document", quote: "Nguồn 1." }],
        token_usage: { prompt_tokens: 10, completion_tokens: 5, total_tokens: 15, source: "ollama" },
      };
    }
    if (calls === 2) return d.promise;
    return {
      answer: `Đáp án lại cho: ${q}`, abstained: false,
      citations: [{ document_id: 2, version: 1, section: "document", quote: "Nguồn 2." }],
      token_usage: { prompt_tokens: 12, completion_tokens: 8, total_tokens: 20, source: "ollama" },
    };
  }, async () => {});

  await h.chat.submitQuestion("Lượt đầu");
  const p2 = h.chat.submitQuestion("Lượt lỗi");
  assert.equal(h.elements.submitBtn.disabled, true);
  await h.chat.submitQuestion("Bị chặn trùng");
  assert.equal(calls, 2);

  d.reject(new Error("Mất kết nối."));
  await p2;

  const turnsAfterErr = h.elements.list.findAll((n) => n.className.includes("qa-turn"));
  assert.equal(turnsAfterErr.length, 2);
  assert.match(turnsAfterErr[0].textContent, /Đáp án 1\./);
  assert.match(turnsAfterErr[1].textContent, /Mất kết nối\./);

  const retryBtn = turnsAfterErr[1].findAll((n) => n.tagName === "BUTTON" && n.textContent.includes("Thử lại"))[0];
  assert.ok(retryBtn);
  retryBtn.click();
  await new Promise((r) => setTimeout(r, 0));

  const turnsAfterRetry = h.elements.list.findAll((n) => n.className.includes("qa-turn"));
  assert.equal(turnsAfterRetry.length, 2);
  assert.match(turnsAfterRetry[1].textContent, /Đáp án lại cho: Lượt lỗi/);
});
