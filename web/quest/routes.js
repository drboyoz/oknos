// Positions in each illustration's own coordinates. The narrow map is redrawn.
const layout={
 A2:{
   wide:[[79,106],[250,79],[432,117],[625,79],[682,212],[526,247],[320,202],[150,243],[67,370],[214,353],[379,408],[543,365],[691,406]],
   small:[[36,79],[121,53],[218,83],[318,53],[321,161],[231,188],[136,148],[44,181],[39,298],[134,275],[230,304],[316,269],[294,405]],
   detours:[[410,277],[264,427],[341,327]], narrowDetours:[[153,222],[105,365],[203,400]]
 },
 A1:{
   wide:[[66,104],[207,76],[344,128],[500,82],[661,112],[616,235],[482,204],[353,264],[213,197],[86,245],[150,378],[328,373],[503,407],[667,353]],
   small:[[43,58],[139,89],[234,48],[319,79],[310,185],[217,146],[131,200],[42,167],[49,281],[149,307],[230,249],[321,292],[223,399],[80,386]]
 },
 shortA1:{
   wide:[[72,109],[253,92],[458,141],[663,104],[619,310],[421,367],[235,288],[85,391]],
   small:[[46,75],[160,108],[306,69],[288,198],[171,239],[49,205],[89,360],[263,366]]
 },
 shortA2:{
   wide:[[102,111],[342,153],[640,119],[498,335],[167,357]],
   small:[[63,81],[265,74],[186,194],[75,337],[285,377]]
 },
 B1:{wide:[[171,325],[575,209]],small:[[84,320],[258,153]]}
}
function sail(x,y,k){
 return `<g transform="translate(${x} ${y}) scale(${k})" stroke="currentColor" stroke-linejoin="round" stroke-width="2.4">
 <path d="M-50 -9L41 -12 29 1H-34Z M0 -17V-87L-39 -17Z" fill="currentColor"/>
 <path d="M7 -18V-80Q29 -50 36 -20Z" fill="var(--surface)"/>
 <path d="M0 -10V-92L-19 -86 0 -81M-63 7q28 -3 48 0t61 0m-78 7h33m5 1h16m27 -15h16"/></g>`
}
function rocks(x,y,k,ruins=false){
 return `<g transform="translate(${x} ${y}) scale(${k})" stroke="currentColor" stroke-width="2.4">
 <path d="${coast}" transform="scale(1.13) translate(0 6)" opacity=".32"/>
 <path d="${coast}" fill="var(--paper)"/><path d="${coast}" fill="url(#hatch)"/>
 ${ruins?`<g transform="translate(-8 -23)" fill="var(--surface)" stroke-width="3">
 <path d="M-58 0h116v-9H-58zM-53 -9H53v-8H-53z"/>
 ${[-45,-25,-5,15,35].map(a=>`<path d="M${a} -17l2 -44h7l2 44z"/>`).join('')}
 <path d="M-53 -61H53v-9H-53zM-56 -70L0 -93 56 -70z"/><path d="M-29 -75L0 -86 29 -75z" fill="currentColor"/></g>`:''}</g>`
}
function sky(x,y,k=1){
 return `<g transform="translate(${x} ${y}) scale(${k})">${bird}<g transform="translate(24 -13) scale(.8)">${bird}</g><g transform="translate(-16 -21) scale(.65)">${bird}</g></g>`
}
function compass(x,y,k){
 return `<g transform="translate(${x} ${y}) scale(${k})" stroke="currentColor" opacity=".8"><circle r="28"/><circle r="34" stroke-dasharray="1 4"/>
 ${[0,90,180,270].map(r=>`<path transform="rotate(${r})" d="M-6 -6L0 -43 6 -6 0 0z" fill="var(--surface)"/><path transform="rotate(${r})" d="M0 0v-43l6 37z" fill="currentColor"/>`).join('')}
 <text text-anchor="middle" y="-49" stroke="none" fill="currentColor" font-family="Noto Serif" font-size="16">${t('north')}</text></g>`
}
function scenery(l,narrow){
 if(l==='shortA1')return narrow?
  port(67,58,.51,1)+port(280,50,.51,2)+port(249,344,.67,3)+sail(56,306,.54)+sky(218,159,.6):
  port(111,83,.82,1)+port(640,83,.81,2)+port(408,347,.83,6)+sail(316,232,.7)+sky(126,242,.85)+sky(566,402)
 if(l==='shortA2')return narrow?
  port(85,62,.55,2)+port(195,177,.61,6)+port(282,353,.62,3)+sail(55,237,.6)+sky(291,257,.65):
  port(138,84,.81,2)+port(631,91,.94,6)+port(187,331,.94,3)+sail(630,382,.9)+sky(416,236)
 if(l==='B1')return narrow?
  compass(53,66,.77)+port(233,120,1,3)+port(109,299,.83,2)+sail(284,346,.86)+sky(106,191,.8)+rocks(148,411,.35):
  compass(77,88,1.05)+port(558,165,1.42,3)+port(182,282,1.22,2)+sail(528,396,1.3)+sky(289,108,1.1)+rocks(338,415,.43)+sky(681,314)
 if(l==='A1')return narrow?
  port(73,50,.43,1)+port(305,159,.5,2)+port(123,369,.56,3)+sky(182,36,.55)+rocks(354,365,.41)+sail(303,417,.6):
  port(103,88,.78,1)+port(538,72,.72,2)+port(146,218,.7,1)+port(396,360,.79,6)+port(669,333,.86,3)+sail(63,431,.76)+sky(284,57,.8)+sky(550,303,.76)+rocks(707,198,.42)+rocks(292,305,.27)
 return narrow?
  port(61,62,.45,1)+port(235,63,.58,2)+port(58,162,.45,5)+rocks(184,216,.34,true)+port(320,372,.51,3)+sky(276,123,.48)+sail(46,403,.53)+rocks(5,234,.36)+rocks(132,364,.25,true)+rocks(177,391,.25,true):
  port(119,87,.75,1)+port(459,94,.89,2)+port(647,196,.68,4)+port(154,220,.71,5)+port(683,380,.83,3)+rocks(446,263,.42,true)+rocks(236,433,.30,true)+rocks(311,316,.31,true)+sail(69,302,.61)+sky(317,57,.78)+sky(564,155,.67)+sky(474,420,.82)+rocks(744,99,.48)+rocks(3,188,.34)+rocks(150,451,.32)
}
function levelMap(l,narrow){
 const stops=group(l), w=narrow?360:760, h=narrow?450:476
 const plan=stops.length===1?'B1':stops.length===13?'A1':stops.length===12?'A2':'short'+l
 const data=layout[plan]
 const points=narrow?data.small:data.wide
 const branch=narrow?data.narrowDetours:data.detours
 function leg([x,y],[a,b],done=false,side=false){
   const dx=a-x,dy=b-y
   const c=Math.abs(dx)>Math.abs(dy)?`${x+dx*.53} ${y} ${a-dx*.53} ${b}`:
    `${x+Math.sign(dx||1)*20} ${y+dy*.48} ${a} ${b-dy*.48}`
   return `<path d="M${x} ${y}C${c} ${a} ${b}" stroke="currentColor" stroke-width="${side?1.8:3}" stroke-linecap="round" opacity="${done?1:.76}" stroke-dasharray="${done?'none':side?'1 5':'4 8'}"/>`
 }
 function marker([x,y],s){
   const id=s?esc(s.id):'test/'+l, test=testOf(l)
   const state=s?cap(stateName(s)):test?.passed?'Finished':test?.first_taken?'Started':'Ahead'
   const text=s?s.optional?'':strings[course.id][s.order]:t('levelTest')
   const desc=s?tr(s.title):l+' · '+t('levelTest')
   return `<a href="#level/${l}/${id}" data-stop="${id}" class="stop ${state} ${s?.review?'recap':''}" style="left:${100*x/w}%;top:${100*y/h}%" aria-label="${desc} · ${t(state.toLowerCase())}" title="${desc}">
   <b>${s?code(s):icon('exam')}</b>${state==='Finished'?`<i>${icon('check')}</i>`:''}${text?`<span>${text}</span>`:''}</a>`
 }
 return `<div class="chart route"><svg viewBox="0 0 ${w} ${h}" fill="none" aria-hidden="true">
 <defs>
 <pattern id="waves" width="57" height="41" patternUnits="userSpaceOnUse"><path d="M4 10q5 4 10 0t10 0m10 22q4 3 8 0t8 0" stroke="currentColor" opacity=".15"/></pattern>
 <pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(32)"><path d="M1 0v5" stroke="currentColor" opacity=".23" stroke-width="2"/></pattern>
 </defs><rect width="${w}" height="${h}" fill="url(#waves)"/>
 ${scenery(plan,narrow)}
 ${points.slice(1).map((p,i)=>leg(points[i],p,stops[i].order < current.order || stops.every(s=>s.finished))).join('')}
 ${branch?branch.map((p,i)=>leg(points[[6,9,10][i]],p,false,true)).join(''):''}</svg>
 ${points.map((p,i)=>marker(p,stops[i])).join('')}
 ${branch?branch.map((p,i)=>marker(p,stages.filter(s=>s.optional)[i])).join(''):''}</div>
 <div class="legend">
 ${['finished','started','current','ahead'].map(k=>`<span><i class="${cap(k)}">${k==='finished'?icon('check'):''}</i>${t(k)}</span>`).join('')}
 ${stops.some(s=>s.review)?`<span><i class="recap"></i>${t('recap')}</span>`:''}
 ${branch?`<span><i class="Optional">${t('historyCode')}</i>${t('optionalHistory')}</span>`:''}
 </div>`
}
