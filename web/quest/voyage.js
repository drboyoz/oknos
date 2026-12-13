const phone = matchMedia("(max-width: 860px)");
const slim = matchMedia("(max-width: 600px)");
const sheet = el("sheet"), side = el("side");
let base, level, filtered, route, selected, previousBase;
const params = new URLSearchParams(location.search);
history.scrollRestoration = "manual";

function readRoute() {
  const [path,flag] = location.hash.slice(1).split("?");
  const pieces = path.split("/");
  level = pieces[0]==="level" && levels.includes(pieces[1]) ? pieces[1] : null;
  base = level ? "level/"+level : "book";
  filtered = !!level && flag==="left";
  route = pieces.slice(level?2:1);
  const [id,k] = route;
  selected = byId(id);
  const valid = selected ? !k || keys.includes(k) && metric(selected,k).total :
    id==="progress" ? !k || areas.includes(k) :
    id==="test" ? levels.includes(k) && testOf(k) :
    id==="repetitions" && Number.isInteger(+k) && verbs[+k];
  if (!valid) route=[];
  if (!route.length) selected=defaultLesson(level);
}

function topBar() {
  const dark=document.documentElement.dataset.theme==="dark";
  el("bar").innerHTML=`<a class="brand" href="/?progress" aria-label="${t("app")}" title="${t("app")}">
    ${icon("back")}${ropeRing(1,"",42)}Oknos</a><span class="mode">${t("mode")}</span>
    ${link("progress",icon("dash")+t("progress")+" <strong>"+data.totals.percent+"%</strong>","access")}
    <button id="language" class="plain" aria-label="${t("language")}">${lang==="tr"?"EN":"TR"}</button>
    <button id="theme" class="plain" aria-label="${t(dark?"light":"dark")}">${icon(dark?"sun":"moon")}</button>`;
}

function renderMap() {
  const {done,total}=levelTotals();
  el("heading").innerHTML=`<div class="kicker">${level?`<a href="#book">${icon("back")} ${t("book")}</a>`:
    t("greek")+" · "+levels.join("–")}
    <select id="course" aria-label="${t("course")}">${courses.map(c=>`<option value="${esc(c.id)}" ${c.id===course.id?"selected":""}>
      ${tr(c.title).split(":")[0]}${c.active?" · "+t("active"):""}</option>`).join("")}</select></div>
    <div class="line heading"><h1 tabindex="-1">${level?level+" · "+levelName(level):tr(course.title).split(":")[0]}</h1>
    <span>${t("finishedCount",done,total)}</span></div>`;
  el("map").innerHTML=level?levelMap(level,slim.matches):chart()+
    `<div class="ports">${levels.map(l=>`<a href="#level/${l}"><b>${l}</b> ${levelName(l)}
      <small>${data.levels[l].quests.done}/${data.levels[l].quests.total}</small>${icon("next")}</a>`).join("")}</div>`;
}

function cell(s,k) {
  const {status} = metric(s,k);
  const desc = [label(s),t(k),t(status),detail(s,k)].join(" · ");
  const body = `${status==="absent"?"–":mark(status)}<small>${t("cell_"+k)}</small>`;
  return status==="absent" ? `<span class="cell" title="${desc}">${body}</span>` :
    link(s.id+"/"+k,body,"cell",`title="${desc}" aria-label="${desc}"`);
}

function ledger() {
  if (!level) return `<h2>${t("progress")}</h2>
    ${row("progress/quests",t("leftQuests",data.totals.quests.left),t("gaps"),"map")}
    <div class="areas">${areas.slice(1).map(areaRow).join("")}</div>${verbRow()}${testRow(levels.at(-1))}`;
  const list=stages.filter(s=>s.level===level&&(!filtered||!s.finished));
  return `<div class="line"><h2>${t("ledger")}</h2>
    <button class="plain" data-filter role="checkbox" aria-checked="${filtered}"><i>${filtered?icon("check"):""}</i>${t("filter")}</button></div>
    <div class="key">${["done","started","left"].map(st=>`<span>${mark(st)}${t(st)}</span>`).join("")}<span>– ${t("absent")}</span></div>
    <div class="matrix" role="table" aria-label="${t("ledger")}">
    <div class="columns" role="row"><span role="columnheader">${t("column")}</span>${keys.map(k=>`<span role="columnheader" title="${t(k)}">${t("cell_"+k)}</span>`).join("")}</div>
    ${list.map(s=>`<div data-lesson="${esc(s.id)}" class="cells" role="row">
      <div role="rowheader">${link(s.id,`<b>${code(s)}</b><span>${short(s)}</span>${icon("next")}`,"name")}</div>
      ${keys.map(k=>`<div role="cell">${cell(s,k)}</div>`).join("")}</div>`).join("")||note(t("allDone"))}
    </div>${note(t("legend"))}${row("progress",t("progress"),t("gaps"),"dash")}`;
}

function panelBody() {
  const [id,k,a]=route;
  if (id==="progress") return k?areaPanel(k,a==="all"):coverage();
  if (id==="test") return testPanel(k);
  if (id==="repetitions") return repetitionPanel(+k);
  return k?taskPanel(selected,k):lessonPanel(selected);
}

function parentPanel() {
  if (route.length>1 && selected) return selected.id;
  if (route[0]==="progress" && route[1] || route[0]==="repetitions") return "progress";
  return "";
}

function panelHeader() {
  const back=history.state?.parent || (parentPanel()?(selected?label(selected):t("progress")):"");
  return `<div class="tools">${back?`<button class="plain" data-back>${icon("back")} <span>${esc(back)}</span></button>`:
    `<span>${t("details")}</span>`}
    <button class="plain close" data-close aria-label="${t("close")}">${icon("close")}</button></div>`;
}

function inlineCard() {
  const s=defaultLesson(level);
  return `<div class="peek">${ropeRing(s.share,code(s),54)}<div><small>${s.level} · ${label(s)} · ${t(stateName(s))}</small>
    <h2>${short(s)}</h2></div></div>${score(s)}
    ${link(s.id,t("view")+" "+icon("next"),level?"primary":"secondary")}${level?"":explore(s.level)}`;
}

const pane = () => sheet.open?sheet:side;
function focusKey(a) {
  if (!a || a===document.body) return "";
  return (a.closest("[id]")?.id||"")+":"+(a.getAttribute("href")||a.id||a.dataset.play||
    (a.hasAttribute("data-heard")?"heard":a.hasAttribute("data-filter")?"filter":a.textContent));
}
function snapshot() {
  return {y:scrollY,panel:pane().scrollTop,focus:focusKey(document.activeElement)};
}
function save() {
  const state={...history.state,course:course.id,pos:snapshot(),theme:document.documentElement.dataset.theme,lang};
  history.replaceState(state,"");
  return state;
}
function render(pos={},force=false) {
  stopAudio();
  readRoute();
  const changed=base!==previousBase;
  previousBase=base;
  const modal=phone.matches && route.length;
  if (!modal && sheet.open) sheet.close();
  topBar();
  if (changed||force) renderMap();
  el("ledger").innerHTML=ledger();
  const highlight=selected?.id||route.join("/");
  document.querySelectorAll("[data-stop],[data-lesson]").forEach(a=>{
    a.classList.toggle("picked",(a.dataset.stop||a.dataset.lesson)===highlight);
    if (a.dataset.stop) {
      a.setAttribute("aria-current",String(a.classList.contains("picked")));
      a.hash="#"+base+"/"+a.dataset.stop+(filtered?"?left":"");
    }
  });
  const body=(route.length?panelHeader():"")+`<div class="inside">${panelBody()}<p role="status" class="note"></p></div>`;
  side.innerHTML=phone.matches?inlineCard():body;
  side.classList.toggle("compact",phone.matches);
  sheet.innerHTML=modal?body:"";
  if (modal && !sheet.open) sheet.showModal();
  document.body.classList.toggle("covered",!!modal);
  const heading=pane().querySelector("h2");
  heading.tabIndex=-1;
  for (const [id,label] of [["map","mapLabel"],["ledger","progress"],["side","details"],["sheet","details"]])
    el(id).setAttribute("aria-label",t(label));
  document.title=(route.length?heading:document.querySelector("h1")).textContent+" · "+t("mode")+" · Oknos";
  window.scrollTo(0,pos.y||0);
  pane().scrollTop=pos.panel||0;
  let target=pos.focus && Array.from(document.querySelectorAll("a,button,select,h2")).find(a=>focusKey(a)===pos.focus);
  if (!target || modal&&!sheet.contains(target)) target=route.length?heading:document.querySelector("h1");
  if (route.length || pos.focus || (changed && !force)) target.focus({preventScroll:true});
}

function go(hash,preserve=false) {
  if (hash===location.hash) return;
  const old=save();
  const same=hash.split("?")[0].split("/").slice(0,level?2:1).join("/")==="#"+base;
  const parent=same && route.length ? pane().querySelector("h2").textContent : null;
  // A new map or ledger click replaces the opener. Nested details keep the original opener.
  const nested=route.length && pane().contains(document.activeElement);
  const origin=same?(nested && old.origin || old.pos):null;
  history.pushState({course:course.id,parent,origin,theme:old.theme,lang},"",hash);
  render(same?(preserve?old.pos:{y:old.pos.y}):{});
}

function closePanel() {
  const pos=save().origin || {y:scrollY};
  history.pushState({course:course.id,lang,theme:document.documentElement.dataset.theme,pos},"","#"+base+(filtered?"?left":""));
  render(pos);
}
function message(text) {
  const p=pane().querySelector('[role="status"]');
  if (p) {
    p.textContent=text;
    p.scrollIntoView({block:"nearest"});
  }
}
async function record(event,block_id) {
  const url=`/api/quest/${enc(course.id)}/${enc(selected.id)}/dialogues`;
  try {
    await api(url,{event,block_id});
    await loadCourse();
    render(snapshot(),true);
    message(t("saved"));
  } catch { message(t("error")); }
}
async function leave(button) {
  save();
  const content=button.innerHTML;
  button.disabled=true;
  button.textContent=t("loading");
  try {
    if (button.hasAttribute("data-switch")) await api("/api/settings",{changes:{curriculum:course.id}});
    location.assign("/"+button.dataset.dest);
  } catch {
    button.disabled=false;
    button.innerHTML=content;
    message(t("error"));
  }
}
document.addEventListener("click",e=>{
  if (e.target===sheet) {
    const b=sheet.getBoundingClientRect();
    if (e.clientY<b.top||e.clientY>b.bottom||e.clientX<b.left||e.clientX>b.right) closePanel();
  }
  const a=e.target.closest("a,button");
  if (!a || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
  if (a.tagName==="A"&&!a.hash) { save(); return; }
  e.preventDefault();
  if (a.id==="theme") {
    document.documentElement.dataset.theme=document.documentElement.dataset.theme==="dark"?"light":"dark";
    topBar();
    el("theme").focus({preventScroll:true});
    save();
  } else if (a.id==="language") {
    const state=save();
    history.replaceState({...state,lang:lang==="tr"?"en":"tr"},"");
    location.reload();
  } else if (a.hasAttribute("data-filter")) go(location.hash.split("?")[0]+(filtered?"":"?left"),true);
  else if (a.hash) go(a.hash);
  else if (a.hasAttribute("data-back")) {
    if (history.state?.parent) history.back();
    else go("#"+base+"/"+parentPanel()+(filtered?"?left":""));
  } else if (a.hasAttribute("data-close")) closePanel();
  else if (a.dataset.heard) record(a.dataset.heard);
  else if (a.hasAttribute("data-play")) playDialogue(a);
  else if (a.dataset.dest) leave(a);
});
document.addEventListener("change",e=>{
  if (e.target.id==="verb") go("#"+base+"/repetitions/"+e.target.value+(filtered?"?left":""),true);
  if (e.target.id==="course") {
    const state=save();
    location.assign("?course="+enc(e.target.value)+"&lang="+lang+"&theme="+state.theme+"#book");
  }
});
sheet.addEventListener("cancel",e=>{ e.preventDefault(); closePanel(); });
document.addEventListener("keydown",e=>{
  if (e.key==="Escape"&&!sheet.open&&route?.length) { e.preventDefault(); closePanel(); }
});
for (const media of [phone,slim]) media.addEventListener("change",()=>{ if (data) render(snapshot(),true); });
addEventListener("popstate",e=>{ if (data) render(e.state?.pos); });
addEventListener("pagehide",stopAudio);
addEventListener("pageshow",e=>{ if (e.persisted) boot(); });

async function boot() {
  const saved=history.state;
  let theme=saved?.theme || params.get("theme");
  lang=saved?.lang || params.get("lang");
  if (!["tr","en"].includes(lang)) lang=null;
  try {
    theme ||= localStorage.getItem("gc-theme");
  } catch {}
  document.documentElement.dataset.theme=["dark","light"].includes(theme)?theme:
    matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";
  try {
    await loadCourse();
    await document.fonts.load('500 24px "Noto Serif"');
    render(saved?.pos,true);
    save();
  } catch (error) {
    console.error(error);
    strings ||= await api((lang||"en")+".json");
    el("heading").innerHTML=`<a href="/?progress">← ${t("app")}</a><p>${t("error")}</p><button class="secondary">${t("retry")}</button>`;
    el("heading").querySelector("button").onclick=()=>location.reload();
  }
}
boot();
