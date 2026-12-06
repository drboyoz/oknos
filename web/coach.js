// The Koç screen (?coach): everything the learner's coach (their agent) can do for them, how to start it, how
// it is going, and what came of it. One confirm sheet serves this screen, the home suggestion, the writing and
// exam screens and the chat's run cards: nothing runs without a tap on its Start button (src/oknos/actions.py).

const POLL_MS = 4000;
const GROUPS = ["feedback", "practice", "exam", "listen", "talk"];
const ICON_OF = { checkin: "chat", mark: "pen", prep: "calendar", capture: "upload", plan: "target", mock: "clipboard", "level-test": "clipboard",
                  dates: "calendar", podcast: "headphones", "podcast-render": "headphones", speech: "mic", talk: "chat",
                  "tutor-save": "cards" };
const COST_ICON = { plan: "key", online: "search", credits: "voice", download: "down", computer: "clock" };
const ACCEPT = "image/*,.pdf,.docx,.xlsx,.pptx,.txt,.md,.csv,.tsv,.json,.html,.htm";
const live = { running: null, timer: null, last: null, O: null, sheet: null };

// ---------- small helpers ----------

function title(O, id) { return O.t(`act_${id}_title`); }

function minutesLine(O, row) {
  const [lo, hi] = row.minutes || [];
  const typical = row.last?.minutes ? ` · ${O.t("co_last_typ", { n: row.last.minutes })}` : "";
  return (lo ? O.t("co_minutes", { lo, hi }) : "") + typical;
}

function costText(O, c, agent) {
  return O.t(c === "plan" && agent === "Antigravity" ? "cost_plan_agy" : `cost_${c}`, { agent: agent || "Claude Code" });
}

function elapsed(O, since) {
  if (!since) return "";
  const s = Math.max(0, Math.round((Date.now() - new Date(since).getTime()) / 1000));
  return O.t("co_elapsed", { min: Math.floor(s / 60), sec: String(s % 60).padStart(2, "0") });
}

function errorText(O, job, agent) {
  const kind = job.error || "failed";
  return O.t(`co_err_${kind}`, { agent: agent || job.agent || "Claude Code", files: (job.outside || []).slice(0, 5).join(", ") });
}

function pct(O, q) {
  if (!q || typeof q.left !== "number") return "?";
  const n = Math.round(q.left * 100);
  return O.state.lang === "tr" ? `%${n}` : `${n}%`;
}

function quotaLine(O, before, after) {
  // Antigravity's weekly Gemini quota, read before and after a run (agy -p /usage): what this run took.
  if (!before && !after) return null;
  return O.h("p", { class: "small muted co-quota" }, after
    ? O.t("co_quota_run", { before: pct(O, before), after: pct(O, after) })
    : O.t("co_quota_now", { left: pct(O, before) }));
}

function resultButtons(O, job) {
  const out = [];
  for (const l of job.links || []) {
    const label = l.screen === "lesson" || l.screen === "stage" ? O.t("chat_open_lesson", { what: l.arg || "" }) : O.t(`chat_open_${l.screen}`);
    out.push(O.h("button", { class: "secondary small-btn", type: "button", onclick: () => O.go(l.screen, l.arg || null) }, label, " →"));
  }
  if (!out.length && job.state === "ok") {
    const shows = { checkin: "home", mark: "writing", prep: "home", capture: "practise", plan: "exam", mock: "exam", "level-test": "exam",
                    dates: "home", podcast: "podcast", "podcast-render": "podcast", speech: "writing", "tutor-save": "practise" }[job.action];
    if (shows) out.push(O.h("button", { class: "secondary small-btn", type: "button", onclick: () => O.go(shows) }, O.t("co_open_result"), " →"));
  }
  if (job.next) {
    out.push(O.h("button", { class: "primary small-btn", type: "button", onclick: () => confirmAction(O, job.next.action, job.next.input) },
      O.t(`act_${job.next.action}_btn`)));
  }
  return out;
}

// ---------- the confirm sheet ----------

function closeSheet() {
  if (!live.sheet) return;
  const { box, scrim, back } = live.sheet;
  live.sheet = null;
  box.remove();
  scrim.remove();
  if (back?.isConnected) back.focus({ preventScroll: true });
}

function sheetFrame(O, heading, body, buttons) {
  closeSheet();
  const back = document.activeElement;
  const scrim = O.h("div", { class: "sheet-scrim co-scrim", onclick: closeSheet });
  const box = O.h("div", { class: "co-sheet", role: "dialog", "aria-modal": "true", "aria-labelledby": "co-sheet-title" },
    O.h("div", { class: "co-sheet-head" }, O.donkey("ready", 34), O.h("h2", { id: "co-sheet-title" }, heading),
      O.h("button", { class: "icon-btn", type: "button", "aria-label": O.t("cf_cancel"), title: O.t("cf_cancel"), onclick: closeSheet }, O.icon("close"))),
    body, O.h("div", { class: "co-sheet-actions" }, buttons));
  box.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.preventDefault(); closeSheet(); } });
  document.body.append(scrim, box);
  live.sheet = { box, scrim, back };
  return box;
}

function fact(O, ic, label, ...content) {
  return O.h("div", { class: "co-fact" }, O.h("span", { class: "co-fact-icon" }, O.icon(ic)),
    O.h("div", {}, O.h("p", { class: "co-fact-label" }, label), ...content));
}

function creditLines(O, ep) {
  const rows = Object.entries(ep.providers || {}).filter(([, v]) => v.chars);
  if (!rows.length) return [O.h("p", { class: "small" }, O.t("cf_credits_none"))];
  return rows.map(([name, v]) => {
    let extra = "";
    if (v.credits_left !== null && v.credits_left !== undefined) extra = ` ${O.t("cf_credits_left", { left: v.credits_left.toLocaleString() })}`;
    else if (v.free) extra = ` ${O.t("cf_credits_free", { used: (v.used_this_month || 0).toLocaleString(), free: v.free.toLocaleString() })}`;
    if (v.requests) extra += ` · ${O.t("cf_requests", { n: v.requests })}`;
    return O.h("p", { class: "small" }, O.h("strong", {}, name), " ", O.t("cf_credits_line", { chars: v.chars.toLocaleString() }), extra);
  });
}

export async function confirmAction(O, id, input = null, { from = "app" } = {}) {
  // Ask the server what this run would do (live numbers), then show it with one Start button.
  const box = sheetFrame(O, title(O, id), O.h("p", { class: "muted" }, O.t("co_loading")), []);
  let f;
  try {
    const res = await fetch(`/api/coach/${encodeURIComponent(id)}/preview`, {
      method: "POST", headers: { "Content-Type": "application/json", "X-Oknos-Lang": O.state.lang }, body: JSON.stringify({ input }) });
    f = await res.json();
    if (!res.ok) throw new Error(f.detail || res.status);
  } catch (e) {
    if (live.sheet?.box !== box) return;
    sheetFrame(O, title(O, id), O.h("p", { class: "warn" }, O.t("co_cannot", { why: String(e.message || e) })),
      [O.h("button", { class: "secondary", type: "button", onclick: closeSheet }, O.t("cf_close"))]);
    return;
  }
  if (live.sheet?.box !== box) return;
  const agent = f.agent;
  const facts = [fact(O, "eye", O.t("cf_what"), O.h("p", {}, O.t(`act_${id}_desc`, { lesson: f.stage || "" })))];
  if (id === "capture" && (f.files?.length || f.input)) {
    facts.push(fact(O, "upload", O.t("cf_brought"),
      f.files?.length ? O.h("p", { class: "small" }, f.files.join(", ")) : null,
      f.input ? O.h("p", { class: "small" }, `“${f.input}”`) : null,
      O.h("p", { class: "small muted" }, O.t("cf_privacy", { agent: agent || "" }))));
  }
  if (id === "mark" && f.count) {
    const n = Object.values(f.count).reduce((a, b) => a + b, 0);
    facts.push(fact(O, "pen", O.t("cf_pieces"), O.h("p", {}, O.t("act_mark_count", { n }))));
  }
  const timeLine = id === "podcast-render" && f.episode ? O.t("cf_minutes_ep", { n: f.episode.minutes }) : minutesLine(O, f);
  facts.push(fact(O, "clock", O.t("cf_time"), O.h("p", {}, timeLine || "–")));
  const costs = [];
  const agy = f.agent_id === "antigravity";
  const plan = agy ? "cf_plan_agy" : f.agent_id === "copilot" ? "cf_plan_copilot"
    : f.agent_id === "opencode" ? (f.free ? "cf_plan_opencode" : "cf_plan_opencode_paid") : "cf_plan";
  if (f.cost.includes("plan")) costs.push(O.h("p", {}, O.t(plan, { agent: agent || "Claude Code", model: f.model || "" }))));
  if (agy) costs.push(O.h("p", { class: "small co-quota" }, f.quota
    ? O.t("cf_quota_left", { left: pct(O, f.quota), reset: f.quota.reset ? O.fmtDate(f.quota.reset) : "?" })
    : O.t("cf_quota_unknown")));
  if (f.online) costs.push(O.h("p", {}, O.t(`cf_online_${id}`)));
  if (id === "podcast-render" && f.episode) {
    costs.push(O.h("p", {}, O.t("cf_credits_intro", { chars: f.episode.chars.toLocaleString(), clips: f.episode.clips })), ...creditLines(O, f.episode));
    if (f.episode.no_service) costs.push(O.h("p", { class: "warn small" }, O.t("cf_no_service", { n: f.episode.no_service })));
  }
  if (id === "speech") costs.push(O.h("p", {}, O.t("cf_download")));
  facts.push(fact(O, "key", O.t("cf_cost"), ...costs));
  if (f.shows) facts.push(fact(O, "arrow", O.t("cf_where"), O.h("p", {}, O.t(`cf_where_${f.shows}`))));
  facts.push(fact(O, "lock", O.t("cf_safe"), agy
    ? O.h("p", { class: "small warn" }, O.t("cf_safe_agy"))
    : O.h("p", { class: "small" }, O.t(f.agent ? "cf_safe_agent" : "cf_safe_program"))));
  const msg = O.h("p", { class: "co-sheet-msg", role: "status" }, f.busy ? O.t("cf_busy") : "");
  const start = O.h("button", { class: "primary", type: "button", disabled: !!f.busy, onclick: async () => {
    start.disabled = true;
    msg.textContent = O.t("co_starting");
    try {
      const res = await fetch(`/api/coach/${encodeURIComponent(id)}/start`, {
        method: "POST", headers: { "Content-Type": "application/json", "X-Oknos-Lang": O.state.lang, "X-Oknos-From": from },
        body: JSON.stringify({ input: f.input ?? input }) });
      const job = await res.json();
      if (!res.ok) throw new Error(job.detail === "busy" ? O.t("cf_busy") : job.detail || res.status);
      closeSheet();
      toast(O, O.t("co_toast_started", { what: title(O, id) }));
      live.running = job;
      schedulePoll(O, 600);
      if (O.state.route?.name === "coach") renderCoach(O);
    } catch (e) {
      msg.textContent = O.t("co_cannot", { why: String(e.message || e) });
      start.disabled = false;
    }
  } }, O.t("cf_start"), id === "podcast-render" ? ` · ${O.t("cost_credits")}` : "");
  sheetFrame(O, title(O, id), O.h("div", { class: "co-facts" }, facts),
    [O.h("button", { class: "secondary", type: "button", onclick: closeSheet }, O.t("cf_cancel")), start]).append(msg);
  start.focus();
}

function confirmSchedule(O, skill, row, onDone) {
  // Turning a scheduled run on or off changes this computer: its own sheet, the exact thing, how to undo it.
  const on = !row.on;
  const when = skill === "watch" ? O.t("sch_when_week", { day: dayName(O, row.day), at: row.at }) : O.t("sch_when_day", { at: row.at });
  const body = O.h("div", { class: "co-facts" },
    fact(O, "clock", O.t("cf_what"), O.h("p", {}, on ? O.t("cf_computer_on", { skill, when }) : O.t("cf_computer_off", { skill }))),
    on ? fact(O, "key", O.t("cf_cost"), O.h("p", {}, O.t("cf_schedule_cost"))) : null);
  const msg = O.h("p", { class: "co-sheet-msg", role: "status" });
  const go = O.h("button", { class: "primary", type: "button", onclick: async () => {
    go.disabled = true;
    try {
      const res = await fetch(`/api/schedules/${skill}`, { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ on, at: row.at, day: row.day }) });
      const out = await res.json();
      if (!res.ok) throw new Error(out.detail || res.status);
      closeSheet();
      toast(O, on ? O.t("sch_done_on") : O.t("sch_done_off"));
      onDone(on);
    } catch (e) {
      msg.textContent = O.t("co_cannot", { why: String(e.message || e) });
      go.disabled = false;
    }
  } }, on ? O.t("sch_turn_on") : O.t("sch_turn_off"));
  sheetFrame(O, O.t(`sch_${skill}`), body, [O.h("button", { class: "secondary", type: "button", onclick: closeSheet }, O.t("cf_cancel")), go]).append(msg);
  go.focus();
}

function dayName(O, code) {
  const i = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"].indexOf(code || "MON");
  return new Date(2026, 10, 30 + i).toLocaleDateString(O.state.lang === "tr" ? "tr-TR" : "en-GB", { weekday: "long" });
}

// ---------- following a run: polling, a toast, a dot on the nav item ----------

function toast(O, text, button = null) {
  const old = document.querySelector(".co-toast");
  if (old) old.remove();
  const box = O.h("div", { class: "co-toast", role: "status" }, O.donkey("ready", 26), O.h("span", {}, text), button,
    O.h("button", { class: "icon-btn", type: "button", "aria-label": O.t("nav_close"), onclick: () => box.remove() }, O.icon("close")));
  document.body.append(box);
  setTimeout(() => { if (box.isConnected && !button) box.remove(); }, 6000);
}

function schedulePoll(O, ms = POLL_MS) {
  clearTimeout(live.timer);
  live.timer = setTimeout(() => poll(O), ms);
}

async function poll(O) {
  let data;
  try { data = await (await fetch("/api/jobs")).json(); } catch { return schedulePoll(O, POLL_MS * 3); }
  const was = live.running;
  live.running = data.running;
  if (was?.id && (!data.running || data.running.id !== was.id)) {
    const job = (data.jobs || []).find(j => j.id === was.id);
    if (job && job.state !== "stopped") {
      const ok = job.state === "ok";
      toast(O, O.t(ok ? "co_toast_done" : "co_toast_failed", { what: title(O, job.action) }),
        O.h("button", { class: "secondary small-btn", type: "button", onclick: () => { document.querySelector(".co-toast")?.remove(); O.go("coach"); } }, O.t("co_toast_open")));
      document.body.dataset.coachNew = "1";
    }
    if (O.state.route?.name === "coach") renderCoach(O);
    else if (O.state.route?.name === "home" || !O.state.route) O.rerender();
  }
  document.body.dataset.coachBusy = data.running ? "1" : "";
  if (O.state.route?.name === "coach" && data.running) paintRunning(O, data.running);
  if (data.running) schedulePoll(O);
}

export function mountCoach(O) {
  live.O = O;
  O.openAction = (id, input, opts) => confirmAction(O, id, input, opts);
  poll(O);
}

export function watchRun(O) { schedulePoll(O, 600); }

// ---------- the screen ----------

function paintRunning(O, job) {
  const slot = document.getElementById("co-now");
  if (!slot) return;
  slot.replaceChildren(runningCard(O, job));
}

function runningCard(O, job) {
  // While a run goes it takes the place of the suggestion: the screen's one panel.
  const what = job.action ? title(O, job.action) : O.t("co_scheduled_run", { skill: job.skill || "" });
  const stop = job.id ? O.h("button", { class: "secondary small-btn", type: "button", onclick: async (e) => {
    e.currentTarget.disabled = true;
    await fetch(`/api/jobs/${job.id}/stop`, { method: "POST" }).catch(() => null);
    toast(O, O.t("co_stopped"));
    live.running = null;
    renderCoach(O);
  } }, O.icon("stop"), O.t("co_stop")) : null;
  return O.h("article", { class: "proposal co-run running" },
    O.donkey("ready", 44),
    O.h("div", { class: "proposal-text" }, O.h("p", { class: "eyebrow" }, O.t("co_now")), O.h("h2", {}, `${what}…`),
      O.h("p", { class: "small muted" }, elapsed(O, job.started || job.created),
        job.origin === "schedule" ? ` · ${O.t("co_from_schedule")}` : ""),
      O.h("div", { class: "co-rope", "aria-hidden": "true" }, O.ropeBar(1, 1, "thin")),
      job.activity ? O.h("p", { class: "small muted co-activity" }, job.activity) : null),
    stop);
}

function jobCard(O, job, agent) {
  // A finished run as a row: its state, what it was, when, the agent's summary and where the result is.
  const ok = job.state === "ok";
  const body = [O.h("h3", {}, title(O, job.action)),
    O.h("p", { class: "small muted" }, O.fmtDate(job.finished || job.created),
      job.minutes ? ` · ${O.t("co_took", { n: Math.max(1, Math.round(job.minutes)) })}` : "",
      job.origin === "schedule" ? ` · ${O.t("co_from_schedule")}` : job.origin === "chat" ? ` · ${O.t("co_from_chat")}` : "")];
  if (job.summary) body.push(O.h("p", { class: "co-summary" }, job.summary));
  if (!ok && job.state === "failed") body.push(O.h("p", { class: "warn small" }, errorText(O, job, agent)));
  if (job.state === "stopped") body.push(O.h("p", { class: "small muted" }, O.t("co_stopped")));
  if (job.denied) body.push(O.h("p", { class: "small muted" }, O.t(job.denied === 1 ? "co_denied_one" : "co_denied", { n: job.denied })));
  if (job.outside?.length && ok) body.push(O.h("p", { class: "warn small" }, O.t("co_err_outside", { files: job.outside.slice(0, 5).join(", ") })));
  const q = quotaLine(O, job.quota_before, job.quota_after);
  if (q) body.push(q);
  if (typeof job.credits === "number") body.push(O.h("p", { class: "small muted co-quota" }, O.t("co_credits", { n: job.credits })));
  const buttons = resultButtons(O, job);
  if (buttons.length) body.push(O.h("div", { class: "row-btn" }, buttons));
  return O.h("article", { class: `co-run ${job.state}` },
    O.h("span", { class: `co-state ${job.state}` }, O.icon(ok ? "check" : job.state === "stopped" ? "stop" : "close")),
    O.h("div", {}, body));
}

function inboxBox(O, data, refresh) {
  // Bring something from life: files go to learner/inbox/ (text extracted on this computer), plus a note.
  const list = O.h("ul", { class: "co-files" }, data.inbox.map(f => {
    const ex = f.extract;
    const state = !ex ? O.t("co_file_reading") : ex.unsupported ? O.t("co_file_unsupported")
      : ex.needs_vision.length ? O.t("co_file_look", { n: ex.chars.toLocaleString() }) : O.t("co_file_text", { n: ex.chars.toLocaleString() });
    return O.h("li", {}, O.icon("letters"), O.h("span", { class: "co-file-name" }, f.name),
      O.h("span", { class: `pill${ex && !ex.needs_vision.length && !ex.unsupported ? " ok" : ""}` }, state),
      O.h("button", { class: "icon-btn", type: "button", "aria-label": `${O.t("co_file_remove")}: ${f.name}`, title: O.t("co_file_remove"),
        onclick: async () => {
          if (!confirm(O.t("co_file_remove_q", { name: f.name }))) return;
          await fetch(`/api/inbox/${encodeURIComponent(f.name)}`, { method: "DELETE" }).catch(() => null);
          refresh();
        } }, O.icon("trash")));
  }));
  const msg = O.h("p", { class: "small", role: "status" });
  const picker = O.h("input", { type: "file", accept: ACCEPT, multiple: true, class: "co-file-input", id: "co-file",
    onchange: async (e) => {
      const files = [...e.target.files];
      for (const file of files) {
        msg.textContent = O.t("co_uploading", { name: file.name });
        try {
          const res = await fetch(`/api/inbox?name=${encodeURIComponent(file.name)}`, { method: "POST", body: file,
            headers: { "Content-Type": "application/octet-stream" } });
          const out = await res.json();
          if (!res.ok) throw new Error(out.detail || res.status);
        } catch (err) {
          msg.textContent = O.t("co_upload_failed", { why: String(err.message || err) });
          return;
        }
      }
      msg.textContent = "";
      refresh(1500);
    } });
  const drop = O.h("label", { class: "co-drop", for: "co-file", title: O.t("co_drop_help") }, O.icon("upload"),
    O.h("span", {}, O.h("strong", {}, O.t("co_drop")), O.h("span", { class: "sr-only" }, O.t("co_drop_help"))));
  drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("over"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("over"));
  drop.addEventListener("drop", (e) => {
    e.preventDefault();
    drop.classList.remove("over");
    const dt = new DataTransfer();
    [...e.dataTransfer.files].forEach(f => dt.items.add(f));
    picker.files = dt.files;
    picker.dispatchEvent(new Event("change"));
  });
  const note = O.h("textarea", { class: "co-note", rows: "2", maxlength: "1000", placeholder: O.t("co_note_ph"), "aria-label": O.t("co_note_label") });
  // The note folds away, so the capture row stays short.
  return { box: O.h("div", { class: "co-inbox" }, picker, drop, data.inbox.length ? list : null, msg,
    O.h("details", { class: "co-note-box" }, O.h("summary", { class: "small" }, O.t("co_note_label")), note)), note };
}

function metaLine(O, row, agent, facts = []) {
  // How long, what it costs (the confirm sheet spells each cost out before anything starts), and when it last ran.
  const items = [];
  const mins = minutesLine(O, row);
  if (mins) items.push(O.h("span", {}, O.icon("clock"), mins));
  for (const c of row.cost || []) items.push(O.h("span", {}, O.icon(COST_ICON[c] || "check"), costText(O, c, agent)));
  for (const f of facts) items.push(O.h("span", {}, f));
  return items.length ? O.h("p", { class: "meta" }, items) : null;
}

function actionCard(O, row, data) {
  // One shape for every action, a row of the list: its icon, what it does, what it costs, one button.
  if (row.id === "speech") return null;
  const agent = data.agent?.name;
  const suggested = row.id === data.suggest?.action;
  const desc = O.t(`act_${row.id}_desc`, { lesson: row.stage_title ? (row.stage_title[O.state.lang] || row.stage_title.en) : "" });
  const facts = [];
  if (row.id === "mark" && row.count) facts.push(O.t("act_mark_count", { n: row.count }));
  if (row.last) facts.push(O.t(row.last.ok ? "co_last_ok" : "co_last_failed", { date: O.fmtDate(row.last.ts) }));
  if (row.checked) facts.push(O.t("act_dates_checked", { date: O.fmtDate(row.checked) }));
  if (row.made) facts.push(O.t("act_plan_made", { date: O.fmtDate(row.made) }));
  const notes = [];
  if (row.note) notes.push(O.h("p", { class: "note" }, O.t(`co_note_${row.note}`)));
  for (const m of row.missing) notes.push(O.h("p", { class: "small warn-text" }, O.t(`co_missing_${m}`)));
  let extra = null;
  let input = () => (row.input === "stage" ? row.stage : null);
  if (row.id === "capture") {
    const ib = inboxBox(O, data, (ms) => setTimeout(() => renderCoach(O), ms || 0));
    extra = ib.box;
    input = () => ib.note.value.trim() || null;
  }
  const blocked = !row.ready || row.missing.length > 0 || !!data.running;
  const cls = `${suggested ? "primary" : "secondary"} small-btn`;
  const button = row.kind === "chat"
    ? O.h("button", { class: cls, type: "button", disabled: !!data.demo,
      onclick: () => O.openChat ? O.openChat(O.t("act_talk_starter")) : null }, O.icon("chat"), O.t("act_talk_btn"))
    : O.h("button", { class: cls, type: "button", disabled: blocked,
      onclick: () => confirmAction(O, row.id, input()) }, O.t(`act_${row.id}_btn`));
  return O.h("article", { class: `act${suggested ? " suggested" : ""}`, id: `act-${row.id}` },
    O.h("span", { class: "act-icon" }, O.icon(ICON_OF[row.id] || "check")),
    O.h("div", { class: "act-body" },
      O.h("h3", {}, title(O, row.id), suggested ? O.h("span", { class: "tag" }, O.t("co_suggested")) : null),
      O.h("p", { class: "desc" }, desc), extra, ...notes, metaLine(O, row, agent, facts)),
    O.h("div", { class: "act-btn" }, button));
}

function suggestionTile(O, data) {
  // The one thing worth doing now, as the screen's one panel: what, why, how long, one button.
  const sg = data.suggest;
  const row = sg && data.actions.find(a => a.id === sg.action);
  if (!row || data.running) return null;
  return O.h("article", { class: "proposal co-suggest" },
    O.donkey("ready", 44),
    O.h("div", { class: "proposal-text" },
      O.h("p", { class: "eyebrow" }, O.t("co_suggested")),
      O.h("h2", {}, title(O, row.id)),
      O.h("p", { class: "muted" }, O.t(`home_suggest_${sg.action}`, { n: sg.count || 0 })),
      metaLine(O, row, data.agent?.name)),
    O.h("button", { class: "primary", type: "button", disabled: !row.ready || row.missing.length > 0,
      onclick: () => row.id === "capture" ? document.getElementById("act-capture")?.scrollIntoView({ block: "center", behavior: "smooth" })
        : confirmAction(O, row.id, row.input === "stage" ? row.stage : null) }, O.t(`act_${row.id}_btn`)));
}

function schedulesBlock(O, data) {
  const rows = Object.entries(data.schedules).map(([skill, row]) => {
    // A list of times, so the clock reads 18:30 in both languages (a time input follows the system: "06:30 PM").
    const times = [...new Set([...Array.from({ length: 48 }, (_, i) => `${String(Math.floor(i / 2)).padStart(2, "0")}:${i % 2 ? "30" : "00"}`), row.at])].sort();
    const at = O.h("select", { class: "co-time", "aria-label": O.t("sch_at"), disabled: row.on || !!data.demo,
      onchange: (e) => { row.at = e.target.value || row.at; } }, times.map(v => O.h("option", { value: v, selected: v === row.at ? "" : null }, v)));
    const day = skill === "watch" ? O.h("select", { class: "co-day", "aria-label": O.t("sch_day"), disabled: row.on || !!data.demo,
      onchange: (e) => { row.day = e.target.value; } },
      ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"].map(d => O.h("option", { value: d, selected: d === row.day ? "" : null }, dayName(O, d)))) : null;
    const toggle = O.h("button", { class: `co-switch${row.on ? " on" : ""}`, type: "button", role: "switch", "aria-checked": String(row.on),
      disabled: !!data.demo || (!data.agent?.id && !row.on), "aria-label": O.t(`sch_${skill}`),
      onclick: () => confirmSchedule(O, skill, row, () => renderCoach(O)) }, O.h("span", {}));
    const last = row.last ? O.t(row.last.ok ? "co_last_ok" : "co_last_failed", { date: O.fmtDate(row.last.ts) }) : O.t("sch_never");
    const test = row.on ? O.h("button", { class: "link-button", type: "button", disabled: !!data.running,
      onclick: () => confirmAction(O, skill === "watch" ? "dates" : "prep") }, O.t("sch_test")) : null;
    return O.h("div", { class: "co-sched" },
      O.h("div", { class: "co-sched-text" }, O.h("h3", {}, O.t(`sch_${skill}`)),
        O.h("p", { class: "small muted" }, row.on ? (skill === "watch" ? O.t("sch_when_week", { day: dayName(O, row.day), at: row.at }) : O.t("sch_when_day", { at: row.at })) : O.t("sch_off"),
          " · ", last), test),
      O.h("div", { class: "co-sched-tools" }, day, at, toggle));
  });
  return O.h("section", { class: "co-group" },
    O.h("h2", {}, O.t("co_auto")), O.h("p", { class: "sub small muted" }, O.t("co_auto_lede")), rows);
}

export async function renderCoach(O) {
  const { h, t } = O;
  O.closePopover?.();
  let data;
  try { data = await O.api("/api/coach"); } catch { return O.showError(); }
  delete document.body.dataset.coachNew;
  live.running = data.running;
  const agent = data.agent?.name;
  // A list, kind by kind: what the coach can do, each a row with its one button (the "Defter" look, 2026-12-02).
  const byGroup = Object.fromEntries(GROUPS.map(g => [g, data.actions.filter(a => a.group === g && a.catalogue && a.id !== "speech")]));
  const suggestion = suggestionTile(O, data);
  const now = h("div", { id: "co-now" }, data.running ? runningCard(O, data.running) : null);
  const recent = data.jobs.filter(j => !["starting", "running"].includes(j.state));
  const runs = recent.length ? h("section", { class: "co-group" }, h("h2", {}, t("co_latest")), jobCard(O, recent[0], agent),
    recent.length > 1 ? h("details", { class: "co-history" }, h("summary", {}, t("co_history"), ` (${recent.length - 1})`),
      recent.slice(1).map(j => jobCard(O, j, agent))) : null) : null;
  const groups = GROUPS.map(g => byGroup[g].length ? h("section", { class: "co-group" },
    h("h2", {}, t(`co_group_${g}`)), byGroup[g].map(row => actionCard(O, row, data)).filter(Boolean)) : null);
  const explain = h("section", { class: "co-group co-explain" },
    h("h2", {}, t("co_explain")), h("p", { class: "sub small muted" }, t("co_explain_lede")),
    h("dl", { class: "say" }, data.explain.flatMap(k => [h("dt", {}, t(`ex_${k}`)),
      h("dd", {}, t(`ex_${k}_say`).replace(/^[“"]|[”"]$/g, ""))])));
  O.app.replaceChildren(...[...O.appBar("coach"),
    h("header", { class: "page-head co-head" },
      h("div", {}, h("p", { class: "eyebrow" }, t("nav_coach")), h("h1", {}, t("co_title")),
        h("p", { class: "lede" }, data.demo ? t("co_lede_demo") : agent ? t("co_lede", { agent }) : t("co_lede_none")),
        data.agent?.experimental && !data.demo ? h("p", { class: "small warn" }, t("co_agy_note")) : null,
        h("p", { class: "small muted" }, t("co_rule"))),
      suggestion || data.running ? null : O.donkey("resting", 72)),
    h("div", { class: "co-list" }, now, suggestion, runs, ...groups.filter(Boolean), data.demo ? null : schedulesBlock(O, data), explain)].filter(Boolean));
  if (data.running) schedulePoll(O);
  const want = new URLSearchParams(location.search).get("coach");
  if (want) document.getElementById(`act-${want}`)?.scrollIntoView({ block: "center" });
}
