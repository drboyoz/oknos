// The Koç screen (?coach): everything the learner's coach (their agent) can do for them, how to start it, how
// it is going, and what came of it. One confirm sheet serves this screen, the home suggestion, the writing and
// exam screens and the chat's run cards: nothing runs without a tap on its Start button (src/oknos/actions.py).

const POLL_MS = 4000;
const GROUPS = ["feedback", "practice", "exam", "listen", "talk"];
const ICON_OF = { checkin: "chat", mark: "pen", prep: "calendar", capture: "upload", plan: "target", mock: "clipboard",
                  dates: "calendar", podcast: "headphones", "podcast-render": "headphones", speech: "mic", talk: "chat",
                  "tutor-save": "cards" };
const ACCEPT = "image/*,.pdf,.docx,.xlsx,.pptx,.txt,.md,.csv,.tsv,.json,.html,.htm";
const live = { running: null, timer: null, last: null, O: null, sheet: null };

// ---------- small helpers ----------

function title(O, id) { return O.t(`act_${id}_title`); }

function minutesLine(O, row) {
  const [lo, hi] = row.minutes || [];
  const typical = row.last?.minutes ? ` · ${O.t("co_last_typ", { n: row.last.minutes })}` : "";
  return (lo ? O.t("co_minutes", { lo, hi }) : "") + typical;
}

function costBadges(O, cost, agent) {
  return O.h("span", { class: "co-costs" }, cost.map(c => O.h("span", { class: `co-cost ${c === "plan" ? "plan" : c}` },
    O.icon({ plan: "key", online: "search", credits: "voice", download: "down", computer: "clock" }[c] || "check"),
    O.t(c === "plan" && agent === "Antigravity" ? "cost_plan_agy" : `cost_${c}`, { agent: agent || "Claude Code" }))));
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
    const shows = { checkin: "home", mark: "writing", prep: "home", capture: "practise", plan: "exam", mock: "exam",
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
  if (f.cost.includes("plan")) costs.push(O.h("p", {}, O.t(agy ? "cf_plan_agy" : "cf_plan", { agent: agent || "Claude Code" })));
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
  const what = job.action ? title(O, job.action) : O.t("co_scheduled_run", { skill: job.skill || "" });
  const stop = job.id ? O.h("button", { class: "secondary small-btn", type: "button", onclick: async (e) => {
    e.currentTarget.disabled = true;
    await fetch(`/api/jobs/${job.id}/stop`, { method: "POST" }).catch(() => null);
    toast(O, O.t("co_stopped"));
    live.running = null;
    renderCoach(O);
  } }, O.icon("stop"), O.t("co_stop")) : null;
  return O.h("article", { class: "co-run running" },
    O.h("div", { class: "co-run-head" }, O.donkey("ready", 40),
      O.h("div", {}, O.h("p", { class: "eyebrow" }, O.t("co_now")), O.h("h3", {}, `${what}…`),
        O.h("p", { class: "small muted" }, elapsed(O, job.started || job.created),
          job.origin === "schedule" ? ` · ${O.t("co_from_schedule")}` : ""))),
    O.h("div", { class: "co-rope", "aria-hidden": "true" }, O.ropeBar(1, 1, "thin")),
    job.activity ? O.h("p", { class: "small muted co-activity" }, job.activity) : null,
    O.h("div", { class: "tile-actions" }, stop));
}

function jobCard(O, job, agent) {
  const ok = job.state === "ok";
  const head = O.h("div", { class: "co-run-head" },
    O.h("span", { class: `co-state ${job.state}` }, O.icon(ok ? "check" : job.state === "stopped" ? "stop" : "close")),
    O.h("div", {}, O.h("h3", {}, title(O, job.action)),
      O.h("p", { class: "small muted" }, O.fmtDate(job.finished || job.created),
        job.minutes ? ` · ${O.t("co_took", { n: Math.max(1, Math.round(job.minutes)) })}` : "",
        job.origin === "schedule" ? ` · ${O.t("co_from_schedule")}` : job.origin === "chat" ? ` · ${O.t("co_from_chat")}` : "")));
  const body = [];
  if (job.summary) body.push(O.h("p", { class: "co-summary" }, job.summary));
  if (!ok && job.state === "failed") body.push(O.h("p", { class: "warn small" }, errorText(O, job, agent)));
  if (job.state === "stopped") body.push(O.h("p", { class: "small muted" }, O.t("co_stopped")));
  if (job.denied) body.push(O.h("p", { class: "small muted" }, O.t(job.denied === 1 ? "co_denied_one" : "co_denied", { n: job.denied })));
  if (job.outside?.length && ok) body.push(O.h("p", { class: "warn small" }, O.t("co_err_outside", { files: job.outside.slice(0, 5).join(", ") })));
  const q = quotaLine(O, job.quota_before, job.quota_after);
  if (q) body.push(q);
  const buttons = resultButtons(O, job);
  return O.h("article", { class: `co-run ${job.state}` }, head, ...body, buttons.length ? O.h("div", { class: "tile-actions" }, buttons) : null);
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
  const drop = O.h("label", { class: "co-drop", for: "co-file" }, O.icon("upload"),
    O.h("span", {}, O.h("strong", {}, O.t("co_drop")), O.h("span", { class: "small muted" }, O.t("co_drop_help"))));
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
  return { box: O.h("div", { class: "co-inbox" }, picker, drop, data.inbox.length ? list : null, msg,
    O.h("label", { class: "small co-note-label" }, O.t("co_note_label"), note)), note };
}

function actionCard(O, row, data) {
  const agent = data.agent?.name;
  const desc = O.t(`act_${row.id}_desc`, { lesson: row.stage_title ? (row.stage_title[O.state.lang] || row.stage_title.en) : "" });
  const meta = [minutesLine(O, row)];
  if (row.last) meta.push(O.t(row.last.ok ? "co_last_ok" : "co_last_failed", { date: O.fmtDate(row.last.ts) }));
  if (row.checked) meta.push(O.t("act_dates_checked", { date: O.fmtDate(row.checked) }));
  if (row.made) meta.push(O.t("act_plan_made", { date: O.fmtDate(row.made) }));
  const notes = [];
  if (row.note) notes.push(O.h("p", { class: "small co-note-line" }, O.t(`co_note_${row.note}`)));
  for (const m of row.missing) notes.push(O.h("p", { class: "small warn-text" }, O.t(`co_missing_${m}`)));
  let extra = null;
  let input = () => (row.input === "stage" ? row.stage : null);
  if (row.id === "capture") {
    const ib = inboxBox(O, data, (ms) => setTimeout(() => renderCoach(O), ms || 0));
    extra = ib.box;
    input = () => ib.note.value.trim() || null;
  }
  const blocked = !row.ready || row.missing.length > 0 || !!data.running;
  let button;
  if (row.kind === "chat") {
    button = O.h("button", { class: "primary small-btn", type: "button", disabled: !!data.demo,
      onclick: () => O.openChat ? O.openChat(O.t("act_talk_starter")) : null }, O.icon("chat"), O.t("act_talk_btn"));
  } else {
    button = O.h("button", { class: row.id === data.suggest?.action ? "primary small-btn" : "secondary small-btn", type: "button",
      disabled: blocked,
      onclick: () => confirmAction(O, row.id, input()) }, O.t(`act_${row.id}_btn`));
  }
  if (row.id === "mark" && row.count) meta.unshift(O.t("act_mark_count", { n: row.count }));
  if (row.id === "speech") return null;
  return O.h("article", { class: `co-card${row.id === data.suggest?.action ? " suggested" : ""}`, id: `act-${row.id}` },
    O.h("div", { class: "co-card-head" }, O.h("span", { class: "co-card-icon" }, O.icon(ICON_OF[row.id] || "check")),
      O.h("div", {}, O.h("h3", {}, title(O, row.id)), costBadges(O, row.cost, agent))),
    O.h("p", { class: "co-desc" }, desc), extra, ...notes,
    O.h("div", { class: "co-card-foot" }, O.h("span", { class: "small muted" }, meta.filter(Boolean).join(" · ")), button));
}

function schedulesBlock(O, data) {
  const rows = Object.entries(data.schedules).map(([skill, row]) => {
    const at = O.h("input", { type: "time", value: row.at, class: "co-time", "aria-label": O.t("sch_at"), disabled: row.on || !!data.demo,
      onchange: (e) => { row.at = e.target.value || row.at; } });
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
      O.h("div", { class: "co-sched-text" }, O.h("strong", {}, O.t(`sch_${skill}`)),
        O.h("span", { class: "small muted" }, row.on ? (skill === "watch" ? O.t("sch_when_week", { day: dayName(O, row.day), at: row.at }) : O.t("sch_when_day", { at: row.at })) : O.t("sch_off"),
          " · ", last)),
      O.h("div", { class: "co-sched-tools" }, day, at, toggle), test);
  });
  return O.h("section", { class: "co-section" },
    O.h("h2", {}, O.t("co_auto")), O.h("p", { class: "small muted" }, O.t("co_auto_lede")), O.h("div", { class: "co-scheds" }, rows));
}

export async function renderCoach(O) {
  const { h, t } = O;
  O.closePopover?.();
  let data;
  try { data = await O.api("/api/coach"); } catch { return O.showError(); }
  delete document.body.dataset.coachNew;
  live.running = data.running;
  const agent = data.agent?.name;
  const byGroup = Object.fromEntries(GROUPS.map(g => [g, data.actions.filter(a => a.group === g && a.catalogue)]));
  const now = h("div", { id: "co-now" }, data.running ? runningCard(O, data.running) : null);
  const recent = data.jobs.filter(j => !["starting", "running"].includes(j.state));
  const latest = recent.slice(0, 2);
  const groups = GROUPS.map(g => byGroup[g].length ? h("section", { class: "co-section" },
    h("h2", {}, t(`co_group_${g}`)),
    h("div", { class: "co-grid" }, byGroup[g].map(row => actionCard(O, row, data)).filter(Boolean))) : null);
  const history = recent.length > 2 ? h("details", { class: "co-history" },
    h("summary", {}, t("co_history"), ` (${recent.length})`), h("div", { class: "co-runs" }, recent.slice(2).map(j => jobCard(O, j, agent)))) : null;
  const explain = h("section", { class: "co-section co-explain" },
    h("h2", {}, t("co_explain")), h("p", { class: "small muted" }, t("co_explain_lede")),
    h("ul", {}, data.explain.map(k => h("li", {}, h("strong", {}, t(`ex_${k}`)), " ", h("span", { class: "muted" }, t(`ex_${k}_say`))))));
  O.app.replaceChildren(...[...O.appBar("coach"),
    h("section", { class: "co-head" },
      h("div", {}, h("p", { class: "eyebrow" }, t("nav_coach")), h("h1", {}, t("co_title")),
        h("p", { class: "lede" }, data.demo ? t("co_lede_demo") : agent ? t("co_lede", { agent }) : t("co_lede_none")),
        data.agent?.experimental && !data.demo ? h("p", { class: "small warn" }, t("co_agy_note")) : null,
        h("p", { class: "small muted" }, t("co_rule"))),
      O.donkey(data.running ? "ready" : "resting", 72)),
    now,
    latest.length ? h("section", { class: "co-section" }, h("h2", {}, t("co_latest")), h("div", { class: "co-runs" }, latest.map(j => jobCard(O, j, agent)))) : null,
    ...groups.filter(Boolean),
    data.demo ? null : schedulesBlock(O, data),
    history, explain].filter(Boolean));
  if (data.running) schedulePoll(O);
  const want = new URLSearchParams(location.search).get("coach");
  if (want) document.getElementById(`act-${want}`)?.scrollIntoView({ block: "center" });
}
