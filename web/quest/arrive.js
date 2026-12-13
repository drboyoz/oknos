// The app consumes the fragment at boot. Its normal URLs, history and default choices stay intact.
export async function arrive(fragment, route, app) {
  const [action, value] = fragment.split("/").map(decodeURIComponent);
  if (route.name === "practise" && action === "stage") return app.renderPractise(value);
  if (route.name === "words" && action === "stage") return app.renderWords(value);
  if (route.name === "verbs" && action === "tense") return app.renderVerbs(route.arg, value);
  if (route.name === "stage" && action === "check") return app.startCheck(route.arg);
  await app.rerender();
  const target = action === "dialogues" ? document.querySelector(".ch-dialogue") :
    Array.from(document.querySelectorAll(".lv-col")).find(el => el.dataset.level === value);
  if (target) {
    target.tabIndex = -1;
    target.focus({preventScroll: true});
    target.scrollIntoView({block: "center"});
  }
}
