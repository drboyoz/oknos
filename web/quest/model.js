// Everything shown here belongs to the selected course. Browsing does not switch the active course.
let lang, strings, courses, course, data, stages, levels, current, verbs, demo;
const el = id => document.getElementById(id);
const enc = encodeURIComponent;
const esc = value => String(value ?? "").replaceAll("&", "&amp;").replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;").replaceAll('"', "&quot;");
const tr = obj => esc(typeof obj === "string" ? obj : obj?.[lang] || obj?.en || obj?.tr);
const t = (id, ...args) => strings[id].replace(/\{(\d+)\}/g, (_, i) => args[i]);
const clean = str => str.replace(/\[\[|\]\]|\*/g, "");
const clock = n => Math.floor(Math.round(n)/60) + ":" + String(Math.round(n)%60).padStart(2, "0");
const coreKeys = ["chapter", "dialogues", "practice", "podcast"];
const keys = [...coreKeys, "words", "verbs", "check", "review"];
const areas = ["quests", ...coreKeys, "words", "verbs"];
const symbols = {chapter:"read", dialogues:"audio", practice:"gate", podcast:"pod", words:"words",
                 verbs:"forms", check:"exam", review:"review"};
const byId = id => stages.find(s => s.id === id);
const group = l => stages.filter(s => !s.optional && s.level === l);
const short = s => tr(s.title).split(" · ").at(-1);
const defaultLesson = l => !l || l === current.level ? current : group(l).find(s => !s.finished) || group(l)[0];
const code = s => s.optional ? t("historyCode") + Number(s.id.slice(-2)) :
  s.id === "intro" ? t("introCode") : s.id === "b1-bridge" ? "B1" :
  course.id === "open-a1-b1" ? s.order + 1 : Number(s.id.slice(-2)) || s.order + 1;
const label = s => s.optional ? t("history", Number(s.id.slice(-2))) :
  s.id === "intro" ? t("intro") : s.id === "b1-bridge" ? t("bridge") : t("lesson", code(s));
const levelName = l => levels.length === 1 ? t("level"+l+"Solo") : t("level"+l);
const testOf = l => data.tests.find(x => x.level === l);
const testState = x => x.passed ? "passed" : x.running_run ? "started" :
  x.passed === false ? "below" : x.first_taken ? "taken" : "notTaken";
const stateName = s => s.finished ? "finished" : s === current ? "current" : s.optional ? "optional" :
  keys.some(k => ["started","done"].includes(s.activities[k].status)) ? "started" : "ahead";
const cap = str => str[0].toUpperCase()+str.slice(1);
const metric = (s,k) => s.activities[k];
const levelTotals = () => (level ? data.levels[level] : data.totals).quests;

function detail(s,k) {
  const {done:n, total:d} = metric(s,k);
  if (!d) return t("absent");
  switch (k) {
    case "chapter": return n ? t("read") : t("minutes",s.chapter.minutes);
    case "dialogues": return t("heard",n,d);
    case "practice": return n ? t("passed") : t("right",s.answered,s.goal);
    case "podcast": return n ? t("listened") : clock(s.podcast.position)+" / "+clock(s.podcast.seconds);
    case "check": return n ? t("passed") : t("items",s.check_size);
    case "review": return t("episodes",s.reviews.length);
    default: return t("learned",n,d);
  }
}

async function api(url, body) {
  let preferred = lang;
  try { preferred ||= localStorage.getItem("oknos-lang"); } catch {}
  // Back can reuse stale subresources even after a course switch or a study session.
  const opts = {cache:"no-store", headers: {"X-Oknos-Lang":preferred==="tr"?"tr":"en"}};
  if (body) {
    opts.method = "POST";
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(url, opts);
  if (!res.ok) throw new Error(String(res.status));
  return res.json();
}

async function loadCourse() {
  const cat = await api("/api/courses");
  courses = cat.courses.sort((a,b) => Number(b.active)-Number(a.active));
  const requested = new URLSearchParams(location.search).get("course") || history.state?.course;
  course = courses.find(c => c.id === requested) || courses[0];
  data = await api("/api/quest/"+enc(course.id)+(lang ? "?lang="+lang : ""));
  demo = data.demo;
  lang = data.lang;
  document.documentElement.lang = lang;
  strings = await api(lang+".json");
  stages = data.stages;
  levels = Object.keys(data.levels);
  current = byId(data.current);
  verbs = data.verbs;
}
