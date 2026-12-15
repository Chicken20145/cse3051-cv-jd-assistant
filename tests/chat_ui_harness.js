"use strict";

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

module.exports = { makeNode, makeHarness, deferred };
