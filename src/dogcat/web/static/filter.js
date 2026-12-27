// The filter field: hides rows that do not match, and asks the server for those not loaded yet.

import { fetchPage, forgetBatches, listAddress, plain, watchEnd } from "./list.js";

/** @type {(selector: string, from?: ParentNode) => HTMLElement[]} */
const all = (selector, from = document) =>
  [...from.querySelectorAll(selector)].filter((x) => x instanceof HTMLElement);

const field = () => {
  const found = document.querySelector(".mid .flt");
  return found instanceof HTMLInputElement ? found : null;
};

let waiting = false; // the server has not answered for the rows that load in batches
let question = 0; // a newer text makes the answer to an older one void
/** Group to whether it was open before the filter opened it. @type {Map<string, boolean>} */
const folds = new Map();

/**
 * The same name after the rows have been replaced.
 * @param {HTMLElement} group
 */
const nameOf = (group) =>
  group.querySelector("summary .it")?.getAttribute("href") ??
  group.querySelector("summary")?.textContent?.replace(/\(\d+\)/, "") ??
  "";

/**
 * Puts a number in the heading of a group or a column.
 * @param {HTMLElement} group
 * @param {string} number
 */
function setCount(group, number) {
  const heading = group.querySelector(":scope > h2, :scope > summary");
  const walk = heading && document.createTreeWalker(heading, NodeFilter.SHOW_TEXT);
  while (walk?.nextNode()) {
    const { currentNode: text } = walk;
    const next = text.nodeValue?.replace(/\(\d+\)/, `(${number})`) ?? "";
    if (next !== text.nodeValue) text.nodeValue = next;
  }
}

/** Applies the text in the field to the rows. Call it after rows have been replaced. */
export function sift() {
  const words = (field()?.value ?? "").toLowerCase().split(/\s+/).filter(Boolean);
  if (!field()) return;
  for (const row of all(".mid .it")) {
    row.hidden = !words.every((word) => row.dataset.f?.includes(word));
  }
  for (const group of all(".mid :is(.grp, .epic)")) {
    group.hidden = words.length > 0 && !group.querySelector(".it:not([hidden])");
    if (!(group instanceof HTMLDetailsElement)) continue;
    const name = nameOf(group);
    if (words.length) {
      if (!folds.has(name)) folds.set(name, group.open);
      group.open = true;
    } else if (folds.has(name)) {
      group.open = folds.get(name) ?? false;
    }
  }
  if (!words.length) folds.clear();
  for (const group of all(".mid [data-count]")) {
    const { count = "", hits } = group.dataset;
    if (words.length && hits !== undefined && waiting) continue;
    const shown = group.querySelectorAll(".it:not([hidden])").length;
    setCount(group, words.length ? (hits ?? String(shown)) : count);
  }
  for (const text of all(".mid .nohit")) {
    text.hidden = !words.length || waiting || !!document.querySelector(".mid .it:not([hidden])");
  }
}

/** The links to other views and filters, and to the Markdown of Ready, keep the text. */
function keepText() {
  const text = field()?.value.trim() ?? "";
  for (const link of all("a[data-keep]")) {
    const url = new URL(link.getAttribute("href") ?? "", location.href);
    if (text) url.searchParams.set("flt", text);
    else url.searchParams.delete("flt");
    plain(url);
    link.setAttribute("href", url.pathname + url.search);
  }
}

/** @param {Element | null} part */
const listIn = (part) =>
  part?.matches("[data-list]") ? part : part?.querySelector('[data-list="k"]');

async function filter() {
  const mine = ++question;
  const text = field()?.value.trim() ?? "";
  const here = new URL(location.href);
  if (text) here.searchParams.set("flt", text);
  else here.searchParams.delete("flt");
  history.replaceState(history.state, "", plain(here));
  keepText();
  // The closed issues of a repo or of the board, or the whole list on Latest and Closed.
  const loads = () => document.querySelector(".mid [data-hits]");
  waiting = !!loads();
  sift();
  if (!waiting) return;
  forgetBatches();
  await new Promise((done) => setTimeout(done, 150));
  if (mine !== question) return;
  try {
    const page = await fetchPage(listAddress());
    if (mine !== question) return;
    const next = page.querySelector(".mid [data-hits]");
    const rows = listIn(next);
    const list = listIn(loads());
    const open = document.querySelector(".mid .it[aria-current]")?.getAttribute("href");
    loads()?.setAttribute("data-hits", next?.getAttribute("data-hits") ?? "0");
    list?.replaceChildren(...(rows ? document.importNode(rows, true).childNodes : []));
    for (const row of list ? all(".it", list) : []) {
      if (row.getAttribute("href") === open) row.setAttribute("aria-current", "true");
      else row.removeAttribute("aria-current");
    }
  } catch {
    return; // without an answer, the page does not say that nothing matches
  }
  waiting = false;
  sift();
  watchEnd();
}

document.addEventListener("input", ({ target }) => {
  if (target instanceof Element && target.matches(".mid .flt")) void filter();
});

// The browser can put an older text back in the field. The rows are those of the address.
addEventListener("pageshow", () => {
  const input = field();
  if (!input) return;
  input.value = new URLSearchParams(location.search).get("flt") ?? "";
  keepText();
  sift();
});

// Rows that another script adds, for example when a list loads more.
document.addEventListener("dcat:replaced", sift); // undisturbed() in morph.js, before anything is drawn
const list = document.querySelector(".mid");
if (list) new MutationObserver(sift).observe(list, { childList: true, subtree: true });
