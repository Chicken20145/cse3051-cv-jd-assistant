"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { makeHarness, deferred } = require("./chat_ui_harness.js");

test("clear during pending erases UI immediately and ignores late response", async () => {
  const d = deferred();
  const h = makeHarness(async () => d.promise, async () => {});

  const p = h.chat.submitQuestion("Đang chờ");
  assert.equal(h.elements.clearBtn.disabled, false);
  h.elements.clearBtn.click();

  assert.equal(h.elements.list.findAll((n) => n.className.includes("qa-turn")).length, 0);
  assert.equal(h.elements.clearBtn.disabled, true);
  assert.equal(h.elements.submitBtn.disabled, false);

  d.resolve({
    answer: "Phản hồi muộn", abstained: false,
    citations: [{ document_id: 1, version: 1, section: "document", quote: "Trích." }],
    token_usage: { prompt_tokens: 50, completion_tokens: 10, total_tokens: 60, source: "ollama" },
  });
  await p;
  assert.equal(h.elements.list.findAll((n) => n.className.includes("qa-turn")).length, 0);
});

test("session reset during pending erases UI and ignores late error", async () => {
  const d = deferred();
  const h = makeHarness(async () => d.promise, async () => {});

  const p = h.chat.submitQuestion("Trước đăng xuất");
  h.bumpSession();
  assert.equal(h.elements.list.findAll((n) => n.className.includes("qa-turn")).length, 0);

  d.reject(new Error("Lỗi đến muộn"));
  await p;
  assert.equal(h.elements.list.findAll((n) => n.className.includes("qa-turn")).length, 0);
  assert.equal(h.statuses.some((s) => s.includes("Lỗi đến muộn")), false);
});

test("copy exports readable transcript, handles clipboard failure, and keeps untrusted text safe", async () => {
  let copied = "";
  let failCopy = false;
  const xss = '<img src=x onerror="alert(1)">';
  const h = makeHarness(async () => ({
    answer: `Trả lời an toàn ${xss}`,
    abstained: false,
    citations: [{ document_id: 3, version: 1, section: "document", quote: `Trích ${xss}` }],
    token_usage: { prompt_tokens: 30, completion_tokens: 10, total_tokens: 40, source: "ollama" },
  }), async (txt) => {
    if (failCopy) throw new Error("denied");
    copied = txt;
  });

  await h.chat.submitQuestion(`Hỏi ${xss}`);
  assert.match(h.elements.list.textContent, /<img src=x onerror="alert\(1\)">/);

  await h.chat.copy();
  assert.match(copied, /Hỏi <img src=x onerror="alert\(1\)">/);
  assert.match(copied, /Trả lời an toàn/);
  assert.match(copied, /Tài liệu #3/);
  assert.match(copied, /40/);
  assert.match(h.statuses.at(-1), /Đã sao chép/);

  failCopy = true;
  await h.chat.copy();
  assert.match(h.statuses.at(-1), /Không thể sao chép/);
});

test("deferred copy ignores late success and error status after reset", async () => {
  const d1 = deferred(), d2 = deferred();
  let n = 0;
  const h = makeHarness(async () => ({
    answer: "OK", abstained: false, citations: [{ document_id: 1, version: 1, section: "document", quote: "Q" }],
    token_usage: { prompt_tokens: 5, completion_tokens: 5, total_tokens: 10, source: "ollama" },
  }), async () => (++n === 1 ? d1.promise : d2.promise));

  await h.chat.submitQuestion("Q1");
  const p1 = h.chat.copy();
  h.bumpSession();
  d1.resolve();
  await p1;
  assert.equal(h.statuses.length, 0);

  await h.chat.submitQuestion("Q2");
  const p2 = h.chat.copy();
  h.bumpSession();
  d2.reject(new Error("late fail"));
  await p2;
  assert.equal(h.statuses.length, 0);
});

test("summarizeTotals distinguishes measured zero and estimated zero from missing metadata", async () => {
  const h1 = makeHarness(async () => ({
    answer: "OK", abstained: false, citations: [{ document_id: 1, version: 1, section: "document", quote: "Q" }],
    token_usage: { prompt_tokens: 0, completion_tokens: 0, total_tokens: 0, source: "ollama" },
  }), async () => {});
  await h1.chat.submitQuestion("Zero measured");
  assert.match(h1.elements.summary.textContent, /Tổng phiên: 0 token.*Thực tế/);

  const h2 = makeHarness(async () => ({
    answer: "OK", abstained: false, citations: [{ document_id: 1, version: 1, section: "document", quote: "Q" }],
    token_usage: { prompt_tokens: 0, completion_tokens: 0, total_tokens: 0, source: "estimated" },
  }), async () => {});
  await h2.chat.submitQuestion("Zero estimated");
  assert.match(h2.elements.summary.textContent, /Tổng phiên: 0 token.*Ước tính/);
});
