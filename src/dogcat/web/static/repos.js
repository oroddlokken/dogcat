// Choose repos: a repo without a check mark is left out of the lists and the counts. The server
// reads the cookie. ui.js opens and closes the checkboxes.

import { fetchPage, listAddress, watchEnd } from "./list.js";
import { FRAME_PARTS } from "./live.js";
import { morph, morphList, undisturbed } from "./morph.js";

/** The left column and the Repos tab of a phone each have the checkboxes. */
const boxes = () =>
  [...document.querySelectorAll(".choose input")].filter((x) => x instanceof HTMLInputElement);

/** The names in the cookie, also those of repos that only another server has. */
function hiddenNames() {
  const value = document.cookie.match(/(?:^|; )dcat_hidden=([^;]*)/)?.[1] ?? "";
  return new Set(value.split("|").filter(Boolean).map(decodeURIComponent));
}

/** The browser can fill in old check marks after Back or Reload. */
function showChecks() {
  const hidden = hiddenNames();
  for (const x of boxes()) x.checked = !hidden.has(x.value);
}

let turn = 0; // a newer choice makes the answer to an older one void

async function update() {
  const mine = ++turn;
  try {
    const page = await fetchPage(listAddress());
    if (mine !== turn) return;
    undisturbed(() => {
      for (const part of FRAME_PARTS) {
        const old = document.querySelector(part);
        const next = page.querySelector(part);
        if (old && next) morph(old, next);
      }
      morphList(page);
    });
    watchEnd();
  } catch {
    if (mine === turn) location.reload();
  }
}

document.addEventListener("change", ({ target }) => {
  if (!(target instanceof HTMLInputElement) || !target.matches(".choose input")) return;
  const hidden = hiddenNames();
  if (target.checked) hidden.delete(target.value);
  else hidden.add(target.value);
  const value = [...hidden].map(encodeURIComponent).join("|");
  document.cookie = `dcat_hidden=${value}; path=/; max-age=31536000; samesite=strict`;
  showChecks();
  void update();
});

addEventListener("pageshow", showChecks);
document.addEventListener("dcat:replaced", showChecks);
