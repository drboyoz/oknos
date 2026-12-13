// Original illustrated itinerary. The ports are book chapters, not geographic locations.

 const coast='M-121 17 Q-113 8 -92 6 L-73 -8 -57 -9 Q-40 -41 -23 -40 L-6 -54 8 -52 35 -66 Q57 -64 69 -48 L97 -44 101 -32 123 -20 111 -12 119 -4 96 4 87 13 61 12 43 23 14 20 -4 27 -26 22 -41 26 -68 17 -78 19 -101 15Z'
 function port(x,y,k,kind){
 const house=(x,y,w,h)=>`<g transform="translate(${x} ${y})"><path fill="var(--surface)" d="M0 0v-${h}h${w}v${h}z"/><path fill="var(--paper)" d="M${w} 0l6 -3v-${h}l-6 3z"/><path fill="var(--surface)" d="M0 -${h}l6 -3h${w}l-6 3z"/><path fill="currentColor" d="M3 0v-8h4v8M${w-6} -6v-4h3v4z"/></g>`
 const tree=(x,y,h)=>`<path d="M${x} ${y}v-6c-9 0 -2 -${h} 0 -${h}s9 ${h} 0 ${h}" fill="var(--good)" stroke="var(--good)"/>`
 const mill=`<g transform="translate(22 -44)"><path d="M-13 0l4 -34h18l4 34z" fill="var(--surface)"/><path d="M-11 -34l11 -11 11 11zM-2 0v-9h4v9" fill="currentColor"/>${Array.from({length:8},(_,i)=>`<path transform="translate(0 -31) rotate(${45*i})" d="M0 0v-26l-6 9z" fill="var(--surface)"/>`).join('')}<circle cy="-31" r="2" fill="currentColor"/></g>`
 const dome=`<g transform="translate(14 -31)"><path d="M-15 0v-38h30v38z" fill="var(--surface)"/><path d="M-13 -38a13 13 0 0 1 26 0zM-3 -22v-8h5v8z" fill="currentColor"/><path d="M0 -51v-10m-4 4h8"/></g>`
 const light=`<g transform="translate(36 -33)"><path d="M-11 0l5 -42h12l5 42zM-6 -42v-11h12v11z" fill="var(--surface)"/><path fill="currentColor" d="M-9 -53l9 -9 9 9zM-9 -42h18v3h-18zM-8 -25h16v6h-16z"/><path d="M-12 -49l-25 -5m25 8l-25 6m49 -9l25 -5m-25 8l25 6"/></g>`
 const cinema=`<g transform="translate(22 -28)" stroke-width="2">
 <path d="M-39 0v-58h78V0z" fill="var(--surface)"/><path d="M-33 -52h66v36h-66z" fill="var(--accent-soft)"/>
 <path d="M-32 -17l21 -20 9 9 7 -6 22 17zM-35 -3h70" fill="currentColor"/><circle cx="18" cy="-41" r="5" fill="var(--surface)"/>
 <path d="M-39 -58q39 21 78 0" stroke-dasharray="1 9" stroke-linecap="round" stroke-width="4"/></g>`
 const bank=`<g transform="translate(21 -13)" stroke-width="2" fill="var(--surface)">
 <path d="M-42 0h84v-10h-84zM-37 -10v-42h74v42z" fill="var(--accent-soft)"/>
 ${[-35,-16,3,22].map(a=>`<path d="M${a} -10v-40h12v40zM${a+4} -12v-36"/>`).join('')}
 <path d="M-43 -50h86v-8h-86zM-47 -58L0 -80 47 -58z"/><path d="M-23 -62L0 -73 23 -62z" fill="currentColor"/></g>`
 const market=`<g transform="translate(18 -28)" stroke-width="2" fill="var(--surface)">
 <path d="M-40 0v-39h80V0z"/><path d="M-44 -9h88v14h-88z" fill="var(--paper)"/>
 ${[-33,-21,-9,3,15,27].map((a,i)=>`<path d="M${a} -9q-8 -15 5 -10q8 -3 4 10z" fill="var(--good)"/><path d="M${a-3} -54h12l${i*3-6} 20q-6 10 -15 0z" fill="${i%2?'currentColor':'var(--surface)'}"/>`).join('')}</g>`
 return `<g transform="translate(${x} ${y}) scale(${k})" stroke="currentColor" stroke-width="1.45" stroke-linejoin="round" fill="none">
 ${[1.16,1.08,1.04].map(n=>`<path d="${coast}" transform="scale(${n}) translate(0 ${(n-1)*35})" opacity=".23"/>`).join('')}
 <path d="${coast}" fill="var(--paper)"/><path d="${coast}" fill="url(#hatch)"/>
 <path d="M-86 7q16 -12 38 -12l54 -34 39 -5 39 15 21 22 -32 12 -46 8 -20 -6 -37 6z" fill="var(--bg)" stroke="none"/>
 <path d="M-84 6q28 -8 47 -22t54 -23M-68 12q26 -7 33 -14M19 11l20 4 25 -11 19 1 14 -6M61 -37l25 7 11 8" opacity=".64"/>
 ${tree(-18,-28,34)}${tree(-28,-26,24)}${tree(72,-20,31)}${tree(81,-17,23)}
 ${[null,mill,dome,light,cinema,bank,market][kind]}
 ${kind===5||kind===6?house(59,-12,16,17):house(-9,-16,18,22)+house(25,-22,19,17)+house(47,-23,19,14)+house(9,-6,21,21)+house(33,-7,16,14)+house(56,-8,15,12)}
 <path d="M-6 0h8M17 4h24m8 -3h14m-96 6h21" opacity=".55"/></g>`
 }
 const bird='<path d="M-10 -2Q-4 -4 0 2Q3 -3 10 -4" stroke="currentColor" stroke-width="1.7" fill="none"/>'
function chart(){
 const solo = levels.length === 1
 const here = levels.indexOf(current.level)
 return `<div class="chart"><svg aria-hidden="true" viewBox="0 0 720 448" fill="none">
 <defs>
 <pattern id="waves" width="72" height="51" patternUnits="userSpaceOnUse"><path d="M6 9q5 4 10 0t10 0m20 23q4 3 8 0t8 0" stroke="currentColor" opacity=".18"/></pattern>
 <pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(32)"><path d="M1 0v5" stroke="currentColor" opacity=".21" stroke-width="2"/></pattern>
 </defs><rect width="720" height="448" fill="url(#waves)"/>
 <g transform="translate(77 77)" stroke="currentColor" opacity=".8"><circle r="28"/><circle r="32" stroke-dasharray="1 4"/>
 ${[0,90,180,270].map(r=>`<path transform="rotate(${r})" d="M-6 -6L0 -43 6 -6 0 0z" fill="var(--surface)"/><path transform="rotate(${r})" d="M0 0v-43l6 37z" fill="currentColor"/>`).join('')}
 <text text-anchor="middle" y="-49" stroke="none" fill="currentColor" font-family="Noto Serif" font-size="15">${t('north')}</text></g>
 ${solo ? port(373,215,1.42,3) : `<path d="M97 319C190 375 305 358 319 207" stroke-dasharray="${here>0?"none":"3 10"}" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>
 <path d="M318 208C399 331 605 257 573 129" stroke="currentColor" stroke-width="3" stroke-dasharray="${here>1?"none":"3 10"}" stroke-linecap="round" opacity=".65"/>
 ${port(135,313,.9,1)}${port(360,196,1.04,2)}${port(601,120,.78,3)}`}
 <g transform="translate(507 363)" stroke="currentColor" stroke-width="2" stroke-linejoin="round">
 <path d="M-49 -7l90 -5 -12 14h-61zM0 -17v-70l-38 70z" fill="currentColor"/><path d="M6 -18v-62q13 17 30 59z" fill="var(--surface)"/>
 <path d="M1 -10v-82l-16 5 15 4M-64 8q28 -3 48 0t61 0m-78 7h33m5 1h16m27 -15h16"/></g>
 ${[[210,133],[234,117],[190,110],[623,295],[644,282],[511,52]].map(([x,y])=>`<g transform="translate(${x} ${y})">${bird}</g>`).join('')}
 <g transform="translate(380 386) scale(.24)" stroke="currentColor" stroke-width="4" fill="var(--paper)"><path d="${coast}"/><path d="${coast}" transform="translate(-124 62) scale(.54)"/></g>
 </svg>${levels.map((l,i)=>`<a href="#level/${l}" class="port p${solo?1:i} ${i===here?'here':''} ${data.levels[l].quests.left?'':'complete'}"
 aria-label="${l} · ${levelName(l)} · ${t('finishedCount',data.levels[l].quests.done,data.levels[l].quests.total)}"><b>${l}</b><span>${levelName(l)}</span></a>`).join('')}</div>`
}
