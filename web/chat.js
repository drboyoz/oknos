// The chat beside the app: the learner talks to their own agent (Claude Code or Codex) on this computer,
// without leaving the exercise or the chapter. Each message carries what is on screen when it is sent
// (app.js chatContext), so "why is this wrong?" needs no copying. The server side is src/oknos/chat.py.
//
// The agent only answers. What it can do in the app comes as actions at the end of a reply (a quick try,
// the report form for the item on screen, a screen to open, follow-up questions), and only a tap acts.

const KEEP = { thread: "oknos-chat-thread", draft: "oknos-chat-draft", size: "oknos-chat-size", open: "oknos-chat-open" };
const SIZES = ["compact", "wide", "full"];

function kept(key, fallback = null) {
  try { return localStorage.getItem(key) ?? fallback; } catch { return fallback; }
}
function keep(key, value) {
  try { if (value === null || value === "") localStorage.removeItem(key); else localStorage.setItem(key, value); } catch { /* not kept */ }
}

export async function mountChat(O) {
  const { state, t, h, icon, donkey } = O;
  let info;
  try { info = await (await fetch("/api/chat/status")).json(); } catch { return; }
  if (info.demo) return;  // the public demo has no agent behind it

  const ui = { thread: kept(KEEP.thread), busy: false, size: SIZES.includes(kept(KEEP.size)) ? kept(KEEP.size) : "compact",
               attach: true, messages: [], abort: null, loaded: false };

  // ---------- the parts ----------
  const launcher = h("button", { class: "chat-launcher", type: "button", "aria-haspopup": "dialog", "aria-expanded": "false" },
    icon("chat"), h("span", {}, t("chat_open")));
  const sub = h("span", { class: "chat-sub" });
  const btn = (name, label, onclick) => {
    const b = h("button", { class: "chat-icon-btn", type: "button", title: label, "aria-label": label, onclick }, icon(name));
    return b;
  };
  const historyBtn = btn("history", t("chat_history"), () => toggleHistory());
  const newBtn = btn("plus", t("chat_new"), () => startNew());
  const sizeBtn = btn("expand", t("chat_wider"), () => cycleSize());
  sizeBtn.classList.add("chat-size");
  const closeBtn = btn("close", t("chat_close"), () => setOpen(false));
  const head = h("header", { class: "chat-head" },
    h("div", { class: "chat-avatar" }, donkey("ready", 30)),
    h("div", { class: "chat-who" }, h("strong", { id: "chat-title" }, t("chat_title")), sub),
    historyBtn, newBtn, sizeBtn, closeBtn);
  const historyBox = h("div", { class: "chat-history", hidden: true });
  const log = h("div", { class: "chat-log", "aria-live": "polite" });
  const chips = h("div", { class: "chat-chips" });
  const ctxText = h("span", { class: "chat-ctx-text" });
  const ctxToggle = h("button", { type: "button", class: "chat-ctx", "aria-pressed": "true", title: t("chat_ctx_title"),
    onclick: () => { ui.attach = !ui.attach; ctxToggle.setAttribute("aria-pressed", String(ui.attach)); refreshContext(); } },
    icon("eye"), ctxText);
  const input = h("textarea", { class: "chat-input", rows: "1", placeholder: t("chat_placeholder"), "aria-label": t("chat_placeholder"),
    maxlength: "4000" });
  input.value = kept(KEEP.draft, "");
  const sendBtn = h("button", { class: "chat-send", type: "submit", title: t("chat_send"), "aria-label": t("chat_send") }, icon("send"));
  const status = h("p", { class: "chat-status", role: "status" });
  const form = h("form", { class: "chat-compose" },
    ctxToggle, h("div", { class: "chat-row" }, input, sendBtn), status);
  const panel = h("section", { class: `chat-panel size-${ui.size}`, role: "dialog", "aria-labelledby": "chat-title", hidden: true },
    head, historyBox, log, chips, form);
  document.body.append(launcher, panel);

  sub.textContent = info.available ? t("chat_via", { agent: info.name }) : t("chat_unavailable_short");

  // ---------- open, close, size ----------
  function setOpen(open) {
    if (open && state.mock) return;  // a timed mock exam is the exam's own
    panel.hidden = !open;
    launcher.hidden = open;
    launcher.setAttribute("aria-expanded", String(open));
    keep(KEEP.open, open ? "1" : null);
    if (open) {
      refreshContext();
      if (!ui.loaded) ui.loading = loadThread();
      setTimeout(() => { autosize(); (info.available ? input : closeBtn).focus({ preventScroll: true }); });
      scrollDown();
    } else {
      historyBox.hidden = true;
      launcher.focus({ preventScroll: true });
    }
  }
  function cycleSize() {
    ui.size = SIZES[(SIZES.indexOf(ui.size) + 1) % SIZES.length];
    panel.className = `chat-panel size-${ui.size}`;
    keep(KEEP.size, ui.size);
    const label = ui.size === "full" ? t("chat_smaller") : t("chat_wider");
    sizeBtn.replaceChildren(icon(ui.size === "full" ? "shrink" : "expand"));
    sizeBtn.title = label; sizeBtn.setAttribute("aria-label", label);
  }
  if (ui.size !== "compact") { const s = ui.size; ui.size = SIZES[(SIZES.indexOf(s) + 2) % 3]; cycleSize(); }
  launcher.addEventListener("click", () => setOpen(true));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !panel.hidden && !e.defaultPrevented && !document.querySelector(".popover")) {
      if (!historyBox.hidden) { historyBox.hidden = true; return; }
      setOpen(false);
    }
  });

  // ---------- what it sees ----------
  function context() { return O.chatContext(); }
  function refreshContext() {
    if (panel.hidden) return;
    const c = context();
    ctxText.textContent = ui.attach ? t("chat_sees", { what: c.label }) : t("chat_sees_nothing");
    ctxToggle.classList.toggle("off", !ui.attach);
    if (!ui.busy) suggest(c);
  }
  document.addEventListener("oknos:screen", () => {
    launcher.hidden = !panel.hidden || !!state.mock;
    if (state.mock && !panel.hidden) setOpen(false);
    refreshContext();
  });
  document.addEventListener("selectionchange", () => { if (!panel.hidden && !ui.busy) refreshContext(); });
  window.addEventListener("scroll", () => { if (!panel.hidden && state.chapter) refreshContext(); }, { passive: true });

  function suggest(c, asks = null) {
    let list = asks;
    if (!list) {
      if (!info.available) list = [];
      else if (c.answer) list = c.answer.correct ? [t("chat_s_explain"), t("chat_s_similar")] : [t("chat_s_why"), t("chat_s_mine"), t("chat_s_similar")];
      else if (c.item_key) list = [t("chat_s_hint"), t("chat_s_meaning")];
      else if (c.line) list = [t("chat_s_line"), t("chat_s_grammar")];
      else if (c.stage) list = [t("chat_s_summary"), t("chat_s_quiz")];
      else list = [t("chat_s_today"), t("chat_s_roleplay")];
    }
    chips.replaceChildren(...list.slice(0, 3).map(text => h("button", { type: "button", class: "chat-chip",
      onclick: () => { input.value = text; send(); } }, text)));
  }

  // ---------- the conversation ----------
  function scrollDown() { requestAnimationFrame(() => { log.scrollTop = log.scrollHeight; }); }

  function intro() {
    const lines = info.available
      ? [h("p", {}, t("chat_intro")), h("p", { class: "chat-privacy" }, t("chat_privacy", { agent: info.name }))]
      : [h("p", {}, t("chat_unavailable")), h("p", { class: "chat-privacy" }, t("chat_unavailable_how"))];
    return h("div", { class: "chat-intro" }, donkey(info.available ? "ready" : "resting", 64), ...lines);
  }

  async function loadThread() {
    ui.loaded = true;
    ui.messages = [];
    log.replaceChildren();
    if (ui.thread) {
      try {
        const res = await fetch(`/api/chat/threads/${ui.thread}`);
        if (res.ok) ui.messages = (await res.json()).messages || [];
        else { ui.thread = null; keep(KEEP.thread, null); }
      } catch { /* shown empty */ }
    }
    if (!ui.messages.length) log.append(intro());
    for (const m of ui.messages) log.append(m.role === "user" ? userMsg(m.text, m.context) : agentMsg(m.text, m.actions || [], m.target || null));
    if (!info.available) { input.disabled = true; sendBtn.disabled = true; }
    refreshContext();
    scrollDown();
  }

  function startNew() {
    if (ui.busy) return;
    ui.thread = null;
    keep(KEEP.thread, null);
    ui.messages = [];
    historyBox.hidden = true;
    log.replaceChildren(intro());
    refreshContext();
    input.focus();
  }

  async function toggleHistory() {
    if (!historyBox.hidden) { historyBox.hidden = true; return; }
    historyBox.replaceChildren(h("p", { class: "muted small" }, t("loading")));
    historyBox.hidden = false;
    let list = [];
    try { list = (await (await fetch("/api/chat/threads")).json()).threads || []; } catch { /* none */ }
    if (!list.length) { historyBox.replaceChildren(h("p", { class: "muted small" }, t("chat_history_none"))); return; }
    historyBox.replaceChildren(h("p", { class: "chat-history-title" }, t("chat_history")),
      ...list.map(th => {
        const row = h("div", { class: `chat-thread${th.id === ui.thread ? " on" : ""}` },
          h("button", { type: "button", class: "chat-thread-open", onclick: () => {
            ui.thread = th.id; keep(KEEP.thread, th.id); historyBox.hidden = true; ui.loading = loadThread();
          } }, h("span", {}, th.title || "…"), h("span", { class: "muted small" }, when(th.updated))),
          th.session ? h("button", { type: "button", class: "chat-icon-btn", title: t("chat_resume_title"), "aria-label": t("chat_resume_title"),
            onclick: (e) => copyResume(e.currentTarget, th.session) }, icon("lines")) : null,
          h("button", { type: "button", class: "chat-icon-btn", title: t("chat_delete"), "aria-label": t("chat_delete"),
            onclick: async () => {
              try { await fetch(`/api/chat/threads/${th.id}`, { method: "DELETE" }); } catch { return; }
              if (th.id === ui.thread) startNew();
              row.remove();
            } }, icon("trash")));
        return row;
      }));
  }

  async function copyResume(button, session) {
    const cmd = `claude --resume ${session}`;
    try { await navigator.clipboard.writeText(cmd); button.title = t("chat_resume_copied", { cmd }); }
    catch { window.prompt(t("chat_resume_title"), cmd); }
    status.textContent = t("chat_resume_copied", { cmd });
  }

  function when(ts) {
    if (!ts) return "";
    const d = new Date(ts.replace(" ", "T"));
    return isNaN(d) ? ts : d.toLocaleString(state.lang === "tr" ? "tr-TR" : "en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  }

  function userMsg(text, label) {
    return h("div", { class: "chat-msg user" },
      label ? h("span", { class: "chat-msg-ctx" }, icon("eye"), label) : null,
      h("div", { class: "chat-bubble" }, text));
  }

  function agentMsg(text, actions, target) {
    const body = h("div", { class: "chat-body" });
    renderText(body, text);
    const box = h("div", { class: "chat-msg agent" }, body);
    const asks = [];
    for (const a of actions) {
      if (a.do === "ask") asks.push(a.text);
      else { const card = actionCard(a, target); if (card) box.append(card); }
    }
    box._asks = asks;
    return box;
  }

  // A small, safe markdown: paragraphs, **bold**, *italic*, lists. Greek words stay tappable.
  function renderText(el, text) {
    el.replaceChildren();
    let list = null;
    for (const raw of String(text).split("\n")) {
      const line = raw.trimEnd();
      const item = line.match(/^\s*(?:[-•*]|\d+[.)])\s+(.*)$/);
      if (item) {
        if (!list) { list = h(/^\s*\d/.test(line) ? "ol" : "ul", {}); el.append(list); }
        list.append(inline(h("li", {}), item[1]));
      } else if (line.trim()) {
        list = null;
        el.append(inline(h("p", {}), line));
      } else {
        list = null;
      }
    }
  }
  function inline(el, text) {
    for (const part of text.split(/(\*\*[^*]+\*\*|\*[^*\s][^*]*\*)/)) {
      if (!part) continue;
      if (part.startsWith("**") && part.endsWith("**") && part.length > 4) el.append(greekAware(h("strong", {}), part.slice(2, -2)));
      else if (part.startsWith("*") && part.endsWith("*") && part.length > 2) el.append(greekAware(h("em", {}), part.slice(1, -1)));
      else greekAware(el, part);
    }
    return el;
  }
  function greekAware(el, text) {
    // Greek runs go through the app's own tappable-word rendering; the rest is plain text.
    for (const part of text.split(/([Ͱ-Ͽἀ-῿]+(?:[\s,.;:!’'-]+[Ͱ-Ͽἀ-῿]+)*)/u)) {
      if (!part) continue;
      if (/[Ͱ-Ͽἀ-῿]/u.test(part)) el.append(O.greekText(part, { cls: "el" }));
      else el.append(document.createTextNode(part));
    }
    return el;
  }

  function actionCard(a, target) {
    if (a.do === "practice") return practiceCard(a);
    if (a.do === "open") {
      const label = a.screen === "lesson" || a.screen === "stage" ? t("chat_open_lesson", { what: a.arg || "" }) : t(`chat_open_${a.screen}`);
      return h("div", { class: "chat-action" }, h("button", { type: "button", class: "secondary chat-go",
        onclick: () => { if (ui.size === "full") setOpen(false); O.go(a.screen, a.arg || null); } }, `${label} →`));
    }
    if (a.do === "run") {
      // The agent offers a run of the coach (it writes files): the same confirm sheet as the Koç screen.
      return h("div", { class: "chat-action chat-run" },
        h("p", { class: "small" }, icon("coach"), " ", t("chat_run_offer")),
        h("p", {}, h("strong", {}, t(`act_${a.action}_title`))),
        h("button", { type: "button", class: "secondary", onclick: () => {
          if (ui.size === "full") setOpen(false);
          O.openAction?.(a.action, a.input || null, { from: "chat" });
        } }, t("chat_run_open")));
    }
    if (a.do === "report") {
      const where = target?.item_key ? target : target?.stage && target.section !== null && target.section !== undefined ? target : null;
      if (!where) return null;
      const slot = h("div", { class: "chat-action chat-report" },
        h("p", { class: "small" }, icon("flag"), " ", t("chat_report_offer")),
        a.note ? h("p", { class: "chat-report-note" }, a.note) : null,
        h("button", { type: "button", class: "secondary", onclick: (e) => {
          O.openReport(e.currentTarget, where, { reason: a.reason, note: a.note, into: slot });
        } }, t("chat_report_open")));
      return slot;
    }
    return null;
  }

  function practiceCard(a) {
    const out = h("p", { class: "chat-try-out", role: "status" });
    const options = a.options.map(o => h("button", { type: "button", class: "option el chat-try-opt", lang: "el", onclick: (e) => {
      const right = o === a.answer;
      e.currentTarget.classList.add(right ? "right" : "wrong");
      out.replaceChildren(h("strong", {}, right ? t("chat_try_right") : t("chat_try_again")), " ");
      if (a.explanation) inline(out, a.explanation);
      if (right) options.forEach(b => { b.disabled = true; });
    } }, o));
    return h("div", { class: "chat-action chat-try" },
      h("p", { class: "chat-try-label small" }, t("chat_try")),
      a.instruction ? h("p", { class: "small" }, a.instruction) : null,
      O.greekText(a.sentence, { tag: "p", cls: "el chat-try-q" }),
      h("div", { class: "chat-try-opts" }, options), out,
      h("p", { class: "muted small" }, t("chat_try_note")));
  }

  // ---------- sending ----------
  function setBusy(busy) {
    ui.busy = busy;
    input.readOnly = busy;
    sendBtn.replaceChildren(icon(busy ? "stop" : "send"));
    sendBtn.title = busy ? t("chat_stop") : t("chat_send");
    sendBtn.setAttribute("aria-label", sendBtn.title);
    sendBtn.classList.toggle("stop", busy);
    newBtn.disabled = busy;
    historyBtn.disabled = busy;
  }

  async function stop() {
    if (!ui.thread) { ui.abort?.abort(); return; }
    try { await fetch("/api/chat/stop", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ thread_id: ui.thread }) }); }
    catch { ui.abort?.abort(); }
  }

  async function send() {
    if (ui.busy) return stop();
    const message = input.value.trim();
    if (!message || !info.available) return;
    await ui.loading;  // the earlier conversation is on screen before a new message goes under it
    const c = ui.attach ? context() : { screen: "none", label: "" };
    const target = c.item_key ? { item_key: c.item_key } : c.stage ? { stage: c.stage, section: c.section } : null;
    log.querySelector(".chat-intro")?.remove();
    chips.replaceChildren();
    log.append(userMsg(message, c.label));
    input.value = "";
    keep(KEEP.draft, null);
    autosize();
    const body = h("div", { class: "chat-body streaming" }, h("span", { class: "chat-dots", "aria-label": t("chat_thinking") }, h("i"), h("i"), h("i")));
    const tool = h("p", { class: "chat-tool", hidden: true });
    const reply = h("div", { class: "chat-msg agent" }, tool, body);
    log.append(reply);
    scrollDown();
    setBusy(true);
    status.textContent = "";
    let text = "";
    let finished = false;
    ui.abort = new AbortController();
    try {
      const res = await fetch("/api/chat", {
        method: "POST", signal: ui.abort.signal,
        headers: { "Content-Type": "application/json", "X-Oknos-Lang": state.lang },
        body: JSON.stringify({ message, thread_id: ui.thread, context: c }),
      });
      if (!res.ok || !res.body) throw new Error(String(res.status));
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        let nl;
        while ((nl = buf.indexOf("\n")) >= 0) {
          const line = buf.slice(0, nl).trim();
          buf = buf.slice(nl + 1);
          if (!line) continue;
          let ev;
          try { ev = JSON.parse(line); } catch { continue; }
          if (ev.type === "start") {
            ui.thread = ev.thread; keep(KEEP.thread, ev.thread);
          } else if (ev.type === "text") {
            text += ev.text;
            const shown = text.replace(/<<\s*oknos[\s\S]*$/, "");  // the action lines are not prose
            if (shown.trim()) { body.classList.remove("streaming"); renderText(body, shown); tool.hidden = true; }
            scrollDown();
          } else if (ev.type === "tool") {
            text = "";  // what it said before looking something up was thinking aloud
            tool.hidden = false;
            tool.replaceChildren(icon("search"), " ", t("chat_looking", { what: ev.text || "" }));
            body.replaceChildren(h("span", { class: "chat-dots" }, h("i"), h("i"), h("i")));
            body.classList.add("streaming");
          } else if (ev.type === "done") {
            finished = true;
            const final = agentMsg(ev.text, ev.actions || [], target);
            reply.replaceWith(final);
            suggest(c, final._asks.length ? final._asks : null);
          } else if (ev.type === "error" || ev.type === "stopped") {
            finished = true;
            reply.replaceWith(h("div", { class: `chat-msg agent ${ev.type === "error" ? "chat-error" : "chat-stopped"}` }, h("p", {}, ev.text)));
            if (ev.type === "error") { input.value = message; autosize(); }
          }
          scrollDown();
        }
      }
      if (!finished) throw new Error("cut");
    } catch (e) {
      if (!finished) {
        reply.replaceWith(h("div", { class: "chat-msg agent chat-error" },
          h("p", {}, e.name === "AbortError" ? t("chat_stopped") : t("chat_failed"))));
        if (e.name !== "AbortError") { input.value = message; autosize(); }
      }
    } finally {
      ui.abort = null;
      setBusy(false);
      scrollDown();
      if (!panel.hidden) input.focus({ preventScroll: true });
    }
  }

  function autosize() {
    input.style.height = "auto";
    const max = ui.size === "compact" ? 140 : 260;
    input.style.height = `${Math.min(input.scrollHeight, max)}px`;
    input.style.overflowY = input.scrollHeight > max ? "auto" : "hidden";
  }
  input.addEventListener("input", () => { keep(KEEP.draft, input.value); autosize(); });
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); }
  });
  form.addEventListener("submit", (e) => { e.preventDefault(); send(); });

  if (kept(KEEP.open) === "1" && !state.mock) setOpen(true);
  // The Koç screen's "talk" card opens the chat with a first line ready to send (the learner sends it).
  O.openChat = (text = "") => {
    setOpen(true);
    if (text && !input.value.trim()) { input.value = text; keep(KEEP.draft, text); }
    setTimeout(() => { autosize(); input.focus(); });
  };
}
