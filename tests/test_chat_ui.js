"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { createQaChat } = require("../app/static/qa-chat.js");

function makeNode(tag) {
  const attrs = new Map();
  const listeners = new Map();
  const node = {
    tagName: tag.toUpperCase(), className: "", children: [], disabled: false, hidden: false, value: "", type: "", _text: "",
    get textContent() { return this.children.length ? this.children.map((c) => c.textContent).join(" ") : this._text; },
    set textContent(v) { this._text = String(v ?? ""); this.children = []; },
    get innerHTML() { throw new Error("innerHTML read is forbidden"); },
    set innerHTML(_v) { throw new Error("innerHTML write is forbidden; use textContent"); },
    setAttribute(k, v) { attrs.set(k, String(v)); },
    getAttribute(k) { return attrs.get(k) ?? null; },
    removeAttribute(k) { attrs.delete(k); },
    append(...nodes) { this.children.push(...nodes); },
    replaceChildren(...nodes) { this._text = ""; this.children = [...nodes]; },
    addEventListener(ev, fn) { (listeners.get(ev) || listeners.set(ev, []).get(ev)).push(fn); },
    click() {
      if (this.disabled) return;
      if (typeof this.onclick === "function") this.onclick({ currentTarget: this });
      for (const fn of listeners.get("click") || []) fn({ currentTarget: this });
    },
    dispatchSubmit() { for (const fn of listeners.get("submit") || []) fn({ preventDefault() {}, submitter: null }); },
    findAll(pred) {
      const out = pred(this) ? [this] : [];
      for (const c of this.children) out.push(...c.findAll(pred));
      return out;
    },
  };
  return node;
}

function makeHarness(askApi, copyText) {
  const document = { createElement: (tag) => makeNode(tag) };
  const elements = { form: makeNode("form"), input: makeNode("input"), submitBtn: makeNode("button"), list: makeNode("div"), summary: makeNode("div"), clearBtn: makeNode("button"), copyBtn: makeNode("button") };
  let sessionGen = 1;
  const statuses = [];
  const chat = createQaChat({ document, elements, askApi, getSessionGen: () => sessionGen, docTitle: (id) => `Tài liệu #${id}`, setStatus: (msg) => statuses.push(msg), copyText });
  return { chat, elements, statuses, bumpSession: () => { sessionGen += 1; chat.reset(); }, submit: (q) => { elements.input.value = q; elements.form.dispatchSubmit(); } };
}

function deferred() {
  let resolve, reject;
  const promise = new Promise((res, rej) => { resolve = res; reject = rej; });
  return { promise, resolve, reject };
}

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
