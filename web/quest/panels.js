// Panel routes are relative to the map, even for book-wide information.
const link = (path, body, cls="", attrs="") =>
  `<a href="#${base}/${esc(path)}${filtered?"?left":""}" class="${cls}" ${attrs}>${body}</a>`;
const row = (path, title, meta="", ic="") => link(path,
  `${ic?icon(ic):""}<div><strong>${title}</strong>${meta?`<small>${meta}</small>`:""}</div>${icon("next")}`,"row");
const section = text => `<h3>${text}</h3>`;
const note = text => `<p class="note">${text}</p>`;
const bar = (n,d) => `<div class="track"><div style="width:${d?100*Math.min(n/d,1):0}%"></div></div>`;
const metricLine = (a,b) => `<div class="line"><strong>${a}</strong><span>${b}</span></div>`;
const mark = st => `<i class="mark ${cap(st)}" aria-hidden="true">${st==="done"?icon("check"):""}</i>`;
const explore = l => `<a class="primary" href="#level/${l}">${t("explore",l)} ${icon("arrow")}</a>`;
const score = s => {
  return metricLine(t("tasks",s.quest.done,s.quest.total),t("learned",s.learned,s.core))+ropeBar(s.learned,s.core);
};

// Only these explicit buttons can launch a study screen. Inactive courses need a visible choice.
function start(text, dest, needsCourse=true, secondary=false) {
  const change = needsCourse && !course.active;
  if (change && demo) return note(t("demo"));
  return (change && !secondary ? note(t("switchNote",tr(course.title))) : "") +
    `<button class="${secondary?"secondary wide":"primary"}" data-dest="${esc(dest)}" ${change?"data-switch":""}>
      ${change?t("switch")+" · ":""}${text} ${icon("arrow")}</button>`;
}

function taskRow(s,k) {
  const {status} = metric(s,k);
  if (status==="absent") return "";
  return link(s.id+"/"+k,`${icon(symbols[k])}<strong>${t(k)}</strong><span>${detail(s,k)}</span>${mark(status)}${icon("next")}`,
    "task "+(k===s.missing[0]?"next-up":""),`aria-label="${t(k)} · ${t(status)} · ${detail(s,k)}"`);
}

function lessonPanel(s) {
  const aim = tr(s.can_do[0] || s.theme);
  const optional = ["check","review"].map(k=>taskRow(s,k)).join("");
  return `<div class="lesson-head">${ropeRing(s.share,code(s),64)}
    <div><small>${s.level} · ${label(s)} · ${t(stateName(s))}</small><h2>${short(s)}</h2></div></div>
    ${aim?`<p class="aim">${clean(aim)}</p>`:""}
    ${!level?explore(s.level):""}
    <div class="score">${score(s)}</div>
    ${coreKeys.map(k=>taskRow(s,k)).join("")}
    ${s.words+s.forms?section(t("recall")):""}
    ${s.review?note(t("reviewNote")):""}
    ${taskRow(s,"words")}${taskRow(s,"verbs")}
    ${optional?section(t("optional"))+optional:""}`;
}

function examples(cards) {
  return `<div class="samples">${cards.map(c => c.el ?
    `<div><span lang="el">${esc(c.el)}</span><small>${esc(c.meaning)}</small></div>` :
    `<div lang="el">${esc(c.text).replace(/\{(\d+)\}/g,(_,n)=>`<strong>${esc(c.answers[n])}</strong>`)}</div>`
  ).join("")}</div>`;
}

function dialoguePanel(s) {
  const {done,total,left} = metric(s,"dialogues");
  const self = s.dialogs.some(b=>b.source==="self");
  return metricLine(t("heard",done,total),t("remaining",left))+bar(done,total)+
    s.dialogs.map((b,i)=>`<div class="excerpt">
      <strong>${i+1} · ${clean(tr(b.setting))} ${b.source?"✓":""}</strong>
      ${b.picture?`<img class="scene" alt="" src="${esc(b.picture)}">`:""}
      <div lang="el">${esc(b.lines[0].el)}</div><small>${tr(b.lines[0])}</small>
      <button class="plain" data-play="${i}">${icon("play")} ${t("play")}</button></div>`).join("")+
    (left||self ? `<button class="secondary wide" data-heard="${self?"undo":"self"}">${t(self?"undo":"self")}</button>`+
      note(t("selfNote")) : note(t("allHeard")))+
    start(t("openDialogues"),"?lesson="+enc(s.id)+"#quest/dialogues");
}

function episodePanel(ep,personal) {
  const pos = ep.position, done = ep.status==="listened";
  return `<p class="episode">${tr(ep.title)}</p>`+
    metricLine(clock(pos)+" / "+clock(ep.seconds),done?t("listened"):t("remaining",clock(Math.max(0,ep.seconds-pos))))+
    bar(done?ep.seconds:pos,ep.seconds)+note([esc(ep.lang?.toUpperCase()),t("parts",ep.parts),
      personal&&t("personal"),ep.earlier&&t("earlier")].filter(Boolean).join(" · "))+
    start(done?t("replay"):pos?t("resume",clock(pos)):t("listen"),"?podcast="+enc(ep.id),false);
}

function taskPanel(s,k) {
  const c=s.chapter, {done,total,left,status}=metric(s,k);
  const heading=`<small>${s.level} · ${label(s)} · ${t(status)}</small><h2>${t(k)}</h2><p>${short(s)}</p>`;
  const blocked = !s.taught ? note(t("readFirst"))+row(s.id+"/chapter",t("preview"),t("minutes",c.minutes),"read")
    : s.order>current.order ? note(t("locked"))+row(current.id,label(current),short(current),"map") : "";
  let body="";
  switch(k) {
    case "chapter":
      body=metricLine(t("sections",c.sections_seen,c.sections),t("minutes",c.minutes))+bar(c.sections_seen,c.sections)+
        `<p>${clean(esc(s.intro))}</p>`+note(t(c.read?"revisit":"finish"))+
        start(t("openChapter"),"?lesson="+enc(s.id))+
        (course.active?"":start(t("previewCourse"),"?lesson="+enc(course.id+"/"+s.id),false,true));
      break;
    case "dialogues": body=dialoguePanel(s); break;
    case "practice": {
      const review=s.practice_keys.review;
      body=metricLine(t("rightOnce",s.answered,s.core),done?t("passed"):t("remaining",s.goal-s.answered))+
        bar(s.answered,s.core)+note(s.core?t("goal",s.goal):t("emptyCore"))+(s.review?note(t("reviewNote")):"")+
        (s.examples.length?section(t("examples"))+examples(s.examples):"")+
        (blocked || (review?.length&&!done?start(t("practiceReview",review.length),"?practice="+enc(review.join(","))):"")+
          start(t(done?"repeatPractice":"startPractice"),"?practise#quest/stage/"+enc(s.id)))+
        (s.check_size?row(s.id+"/check",t("check"),t("alternative"),"exam"):"");
      break;
    }
    case "podcast": body=episodePanel(s.podcast,false); break;
    case "review": body=s.reviews.map(ep=>episodePanel(ep,true)).join(""); break;
    case "words":
    case "verbs": {
      const words=k==="words", cards=s.practice_keys[k], v=s.verb;
      const browse=words?start(t("openWords"),"?words#quest/stage/"+enc(s.id),true,true)
        :v?start(t("openVerbs",esc(v.lemma)),"?verbs="+enc(v.lemma)+"#quest/tense/"+enc(v.tense),true,true):"";
      body=metricLine(t("learned",done,total),t("remaining",left))+bar(done,total)+note(t("learnNote"))+
        section(t(words?"wordExamples":"formExamples"))+examples(s.samples[k])+
        (blocked || start(t("drill_"+k,cards.length),"?practice="+enc(cards.join(",")))+browse)+
        (words?"":(v?"":note(t("noLemma")))+verbRow(v?.lemma));
      break;
    }
    case "check":
      body=metricLine(t("items",s.check_size),t("passCount",Math.ceil(s.check_size*data.check_pass)))+
        (s.check_score!=null?note(t("lastScore",Math.round(s.check_score*100))):"")+note(t("checkNote"))+
        examples([...s.samples.words,...s.samples.verbs].slice(0,3))+
        (s.check_available?start(t("startCheck"),"?stage="+enc(s.id)+"#quest/check"):note(t("checkLocked")));
  }
  return heading+body;
}

function areaRow(k) {
  const {done,total}=data.totals[k];
  if (!total) return "";
  return link("progress/"+k,`<div>${metricLine(t("area_"+k),done+" / "+total)}${bar(done,total)}</div>${icon("next")}`,"row area");
}
const verbRow = lemma => verbs.length ? row("repetitions/"+Math.max(0,verbs.findIndex(v=>v.lemma===lemma)),
  t("repetitions"),t("byLevel"),"forms") : "";
const testRow = l => row("test/"+l,l+" · "+t(l===levels.at(-1)?"final":"levelTest"),
  t(testState(testOf(l)))+" · "+t("minutes",testOf(l).minutes),"exam");

function coverage() {
  return `<small>${t("allLevels")} · ${levels.join(" · ")}</small><h2>${t("progress")}</h2>`+
    row("progress/quests",t("leftQuests",data.totals.quests.left),t("gaps"),"map")+
    section(t("required"))+coreKeys.map(areaRow).join("")+section(t("recall"))+
    areaRow("words")+areaRow("verbs")+verbRow()+section(t("tests"))+levels.map(testRow).join("");
}

function areaPanel(k,all) {
  const {done,total,left}=data.totals[k], quests=k==="quests";
  const list=stages.filter(s=>!s.optional&&(quests||metric(s,k).total));
  const pending=list.filter(s=>quests?!s.finished:metric(s,k).left);
  const text=quests?t("rule",total):t(["words","verbs"].includes(k)?"once":"chooseLesson");
  return `<small>${t("progress")} · ${t("allLevels")}</small><h2>${t("area_"+k)}</h2>
    ${metricLine(done+" / "+total,t("remaining",left))}${bar(done,total)}${note(text)}
    ${k==="verbs"?verbRow():""}
    <div class="line switches">${[false,true].map(a=>link("progress/"+k+(a?"/all":""),
      t(a?"all":"unfinished")+" ("+(a?list:pending).length+")",a===all?"selected":"",`aria-current="${a===all}"`)).join("")}</div>
    ${(all?list:pending).map(s=>row(s.id+(quests?"":"/"+k),tr(s.title),
      s.level+" · "+(quests?s.missing.map(key=>t(key)).join(", ")||t("finished"):detail(s,k)))).join("")}`;
}

function repetitionPanel(i) {
  const v=verbs[i], first=stages[v.first_stage], goal=data.target;
  return `<small>${t("progress")} · ${t("verbs")} · ${verbs.length}</small><h2>${t("repetitions")}</h2>
    <label for="verb">${t("chooseVerb")}</label>
    <select id="verb" lang="el">${verbs.map((a,j)=>`<option value="${j}" ${j===i?"selected":""}>${esc(a.lemma)}</option>`).join("")}</select>
    ${note(t("verbGoal",label(first),goal.value))}
    ${[...new Set([...levels,...Object.keys(v.answers)])].sort().map(l=>{
      const n=v.answers[l]||0, introduced=n||levels.indexOf(first.level)<=levels.indexOf(l);
      return `<div class="rep">${metricLine(l,introduced?t("answers",n)+" · "+
        (n>=goal.value?t("goalMet"):t("remaining",goal.value-n)):t("before"))}${introduced?bar(n,goal.value):""}</div>`;
    }).join("")}
    ${note(goal.source==="median"?t("median",goal.sample):t("default",goal.minimum,goal.sample))}
    <p lang="el">${v.forms.map(esc).join(" · ")}</p>
    ${first.taught&&first.order<=current.order?start(t("openVerbs",esc(v.lemma)),"?verbs="+enc(v.lemma)):
      row(first.id,label(first),short(first),"read")}`;
}

function testPanel(l) {
  const x=testOf(l);
  return `<small>${t("optional")} · ${t(testState(x))}</small><h2>${tr(x.title)}</h2>
    <p>${t("after",label(group(l).at(-1)))} · ${t("minutes",x.minutes)} · ${t("forms",x.forms.length)}</p>
    ${x.parts.map(p=>`<div class="rep">${metricLine(tr(p.title),t("minutes",p.minutes))}
      <small>${t("points",p.line,p.out_of)} · ${p.points==null?t(p.state==="waiting"?"waiting":"notTaken"):p.points+"/"+p.out_of}</small></div>`).join("")}
    ${note(t("testNote"))}${start(t("exam",l),"?exam#quest/level/"+l)}`;
}
