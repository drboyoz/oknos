// The same two local sources as the reader. A failed, cancelled or superseded run earns no credit.
let playing;
function stopAudio() {
  if (!playing) return;
  const {audio, button, cancel} = playing;
  playing = null;
  audio.pause();
  window.speechSynthesis?.cancel();
  cancel?.(false);
  button.innerHTML = icon("play")+" "+t("play");
  button.removeAttribute("aria-pressed");
}

async function playLine(run, line) {
  const audio = run.audio;
  audio.src = "/voice?r="+(line.role==="m"?"m":"f")+"&t="+enc(line.el);
  audio.playbackRate = 0.85/0.9;
  const ok = await new Promise(resolve => {
    run.cancel = resolve;
    audio.onended = () => resolve(true);
    audio.onerror = () => resolve(false);
    audio.play().catch(()=>resolve(false));
  });
  if (ok || playing!==run) return ok;
  const voice = window.speechSynthesis?.getVoices().find(v=>v.localService && v.lang.toLowerCase().startsWith("el"));
  if (!voice) return false;
  return new Promise(resolve => {
    run.cancel = resolve;
    const u = new SpeechSynthesisUtterance(line.el);
    u.voice=voice;
    u.lang=voice.lang;
    u.rate=0.85;
    u.onend=()=>resolve(true);
    u.onerror=()=>resolve(false);
    speechSynthesis.speak(u);
  });
}

async function playDialogue(button) {
  const same = playing?.button===button;
  stopAudio();
  if (same) return;
  const block = selected.dialogs[Number(button.dataset.play)];
  const run = playing = {button, audio:new Audio()};
  button.innerHTML = t("stop");
  button.setAttribute("aria-pressed","true");
  for (const line of block.lines) {
    const ok = await playLine(run,line);
    if (playing!==run) return;
    if (!ok) {
      stopAudio();
      message(t("unavailable"));
      return;
    }
  }
  stopAudio();
  await record("play",block.id);
}
