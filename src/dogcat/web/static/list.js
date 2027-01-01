// Lists: opening an issue beside the list, more rows at the end, and how rows look.

import { morphList, undisturbed } from "./morph.js";

const root = document.documentElement;
const wide = () => innerWidth > 760;
/** @type {(selector: string, from?: ParentNode) => HTMLElement[]} */
const all = (selector, from = document) =>
  [...from.querySelectorAll(selector)].filter((x) => x instanceof HTMLElement);

const PAGE_TIMEOUT = 10_000;

/**
 * @param {string | URL} url
 * @returns {Promise<Document>}
 */
export async function fetchPage(url) {
  const answer = await fetch(url, { signal: AbortSignal.timeout(PAGE_TIMEOUT) });
  if (!answer.ok) throw new Error(`Status ${answer.status}`);
  return new DOMParser().parseFromString(await answer.text(), "text/html");
}

let turn = 0; // a newer click makes the answer to an older one void
let opening = 0; // the turn of the click that waits for its answer, or 0

/** Whether an issue has been clicked and is not shown yet. */
export const isOpening = () => opening !== 0;

/** @param {Element | null} row */
export function select(row) {
  for (const other of all(".mid .it[aria-current]")) other.removeAttribute("aria-current");
  row?.setAttribute("aria-current", "true");
}

/**
 * Changes %2F in the query to a slash, which needs no escape there. URLSearchParams adds it.
 * @param {URL} url
 */
export function plain(url) {
  url.search = url.search.replaceAll("%2F", "/");
  return url;
}

/**
 * The address of the page with this issue open, so that Reload and Back return to both.
 * @param {string} link The address of the issue's own page. The issue is already shown.
 */
function addressWith(link) {
  const issue = new URL(link, location.href);
  if (location.pathname.startsWith("/i/")) {
    for (const [key, value] of new URLSearchParams(location.search)) {
      if (key !== "id") issue.searchParams.set(key, value);
    }
    return plain(issue);
  }
  return openAddress(new URL(location.href));
}

/**
 * The address of a list, board or graph with the shown issue open. The server gives the value,
 * since it knows whether the ID needs the name of the repo.
 * @param {URL} page
 */
function openAddress(page) {
  const open = document.querySelector(".read")?.getAttribute("data-open");
  if (open) page.searchParams.set("open", open);
  return plain(page);
}

// List, Board and Graph of a repo keep the open issue. The links get it when they are clicked, since
// a live update makes them like the server's again.
for (const click of ["click", "auxclick"]) {
  document.addEventListener(
    click,
    ({ target }) => {
      const link = target instanceof Element ? target.closest(".sw a") : null;
      if (!(link instanceof HTMLAnchorElement) || !wide()) return;
      const url = new URL(link.href);
      const open = new URLSearchParams(location.search).get("open");
      if (location.pathname.startsWith("/i/")) openAddress(url);
      else if (open) url.searchParams.set("open", open);
      else url.searchParams.delete("open");
      plain(url);
      link.setAttribute("href", url.pathname + url.search);
    },
    true,
  );
}

// The link to the repo in an issue opens the view that the issue is beside, as the repo column does.
for (const click of ["click", "auxclick"]) {
  document.addEventListener(
    click,
    ({ target }) => {
      const link = target instanceof Element ? target.closest(".read .sub a") : null;
      const cards = document.querySelector("#cards");
      if (!link || !cards) return;
      const view = cards.matches(".graph") ? "data-graph" : "data-board";
      link.setAttribute("href", link.getAttribute(view) ?? "");
    },
    true,
  );
}

/** Makes the answer to a click that has none yet void. */
export function cancelOpen() {
  turn += 1;
  opening = 0;
}

/**
 * @param {MouseEvent} event
 * @returns {boolean} Whether the click is not one that opens a tab or a window.
 */
export function isPlainClick(event) {
  return !(event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button);
}

/**
 * Shows an issue beside the list or the board.
 * @param {string} url The address of the issue's own page, or of a page with the issue open.
 * @param {{ row?: Element, address?: "replace" | "push" | "keep" }} [options] The row that was
 *   clicked, and what happens to the address: a new entry in the history with "push".
 */
export async function openIssue(url, { row, address = "replace" } = {}) {
  const mine = ++turn;
  opening = mine;
  if (row) select(row);
  const slow = setTimeout(() => document.querySelector(".read")?.classList.add("slow"), 300);
  try {
    const page = await fetchPage(url);
    const read = page.querySelector(".read");
    if (mine !== turn) return;
    if (!read) throw new Error("No issue");
    document.querySelector(".read")?.replaceWith(document.importNode(read, true));
    document.title = page.title;
    if (address === "push") history.pushState(null, "", addressWith(url));
    if (address === "replace") history.replaceState(history.state, "", addressWith(url));
    const own = read.getAttribute("data-url");
    const same = all(".mid .it").find((x) => x.getAttribute("href") === own);
    if (!row) select(same ?? null);
    // The open issue makes the board narrower, which can move the card out of view.
    const card = document.querySelector(".cards .it[aria-current]");
    if (card?.checkVisibility()) card.scrollIntoView({ block: "nearest", inline: "nearest" });
  } catch {
    if (mine === turn) location.href = url;
  } finally {
    clearTimeout(slow);
    if (opening === mine) opening = 0;
  }
}

document.addEventListener("click", (event) => {
  const row = event.target instanceof Element ? event.target.closest(".mid .it") : null;
  if (!(row instanceof HTMLAnchorElement)) return;
  if (!isPlainClick(event) || event.defaultPrevented) return; // board.js: a click on the open card
  const summary = row.closest("summary"); // an epic: its arrow folds, its title opens
  const arrow =
    summary && event.detail && event.clientX - summary.getBoundingClientRect().left < 28;
  if (arrow && summary.parentElement instanceof HTMLDetailsElement) {
    event.preventDefault();
    summary.parentElement.open = !summary.parentElement.open;
  } else if (wide()) {
    event.preventDefault();
    void openIssue(row.href, { row });
  }
});

/** What the lists that load more are called in the address: "k" in most of them. */
const BATCH_KEYS = ["k", "kt"];
/**
 * How many batches each of them shows.
 * @type {Map<string, number>}
 */
const batches = new Map();
let loading = false;
const end = new IntersectionObserver((seen) => {
  for (const x of seen)
    if (x.isIntersecting && x.target instanceof HTMLElement) void more(x.target);
});

/** The address of this page, with as many batches as it shows now. */
export function listAddress() {
  const url = new URL(location.href);
  for (const [key, count] of batches) url.searchParams.set(key, String(count));
  return plain(url);
}

/**
 * The lists show their first batch again, for example with another filter text. Nothing loads
 * while scrolling until watchEnd is called.
 */
export function forgetBatches() {
  end.disconnect();
  batches.clear();
  const here = new URL(location.href);
  for (const key of BATCH_KEYS) here.searchParams.delete(key);
  history.replaceState(history.state, "", plain(here));
}

// Only the last list loads by itself. A list above it would move the ones below it away.
export function watchEnd() {
  end.disconnect();
  const last = all(".mid .older").at(-1);
  if (last) end.observe(last);
}

/** @param {HTMLElement} button */
async function more(button) {
  const list = button.closest("[data-list]");
  if (loading || !(list instanceof HTMLElement)) return;
  loading = true;
  const key = list.dataset.list ?? "k";
  const url = listAddress();
  const shown = batches.get(key) ?? (Number(url.searchParams.get(key)) || 1);
  url.searchParams.set(key, String(shown + 1));
  try {
    const page = await fetchPage(url);
    const next = page.querySelector(`.mid [data-list="${key}"]`);
    if (!next) throw new Error("No list");
    // The filter text was changed meanwhile, so these are the rows of the old one.
    const text = new URLSearchParams(location.search).get("flt");
    if (url.searchParams.get("flt") !== text) {
      watchEnd();
      return;
    }
    const count = all(".it", list).length;
    const open = document.querySelector(".mid .it[aria-current]")?.getAttribute("href");
    const focused = list.contains(document.activeElement) ? document.activeElement : null;
    const link = focused?.closest(".it")?.getAttribute("href");
    list.replaceChildren(...document.importNode(next, true).childNodes);
    batches.set(key, shown + 1);
    // After Reload and Back the open issue is then still in the list.
    history.replaceState(history.state, "", listAddress());
    const rows = all(".it", list);
    for (const row of rows) {
      if (row.getAttribute("href") === open) row.setAttribute("aria-current", "true");
      else row.removeAttribute("aria-current");
    }
    if (focused) {
      const same = link && rows.find((row) => row.getAttribute("href") === link);
      const target = same || all(".older", list).at(-1) || rows[count];
      target?.focus({ preventScroll: true });
    }
    watchEnd();
  } catch {
    end.disconnect(); // the button stays, and a click tries again
  } finally {
    loading = false;
  }
}

document.addEventListener("click", ({ target }) => {
  if (target instanceof HTMLElement && target.matches(".mid .older")) void more(target);
});
watchEnd();

/**
 * The radio buttons or checkboxes with a name.
 * @param {string} name
 */
const inputs = (name) => all(`[name=${name}]`).filter((x) => x instanceof HTMLInputElement);

function showChoices() {
  const chosen = root.classList.contains("one") ? "one" : "two";
  for (const x of inputs("rows")) x.checked = x.value === chosen;
  for (const x of inputs("reclick")) x.checked = root.classList.contains("reclick");
}

/**
 * Sets a choice that is a class of the page. early.js sets it again on the next page.
 * @param {string} name
 * @param {boolean} on
 */
function remember(name, on) {
  root.classList.toggle(name, on);
  try {
    if (on) localStorage.setItem(`dcat_${name}`, "1");
    else localStorage.removeItem(`dcat_${name}`);
  } catch {
    // Storage can be turned off. The choice then lasts until the next page.
  }
}

async function regroup() {
  const page = await fetchPage(listAddress());
  undisturbed(() => morphList(page, { folds: true }));
  watchEnd();
}

// Latest leaves out the closed issues on the server, since its rows load in batches.
document.addEventListener("click", ({ target }) => {
  if (!(target instanceof HTMLButtonElement) || !target.matches(".shut-too")) return;
  document.cookie = `dcat_closed=${target.value}; path=/; max-age=31536000; samesite=strict`;
  void regroup();
});

let search = 0; // a newer choice makes the answer to an older one void

/**
 * Searches again with the chosen checkboxes. The address keeps them for Reload and Back.
 * @param {HTMLInputElement} box
 */
async function include(box) {
  const mine = ++search;
  const chosen = inputs("inc")
    .filter((x) => x.checked)
    .map((x) => x.value)
    .join(".");
  document.cookie = `dcat_inc=${chosen}; path=/; max-age=31536000; samesite=strict`;
  const url = new URL(location.href);
  url.searchParams.set("inc", chosen);
  for (const key of BATCH_KEYS) url.searchParams.delete(key);
  try {
    const page = await fetchPage(url);
    if (mine !== search) return;
    const next = page.querySelector(".mid");
    if (!next) throw new Error("No results");
    batches.clear();
    history.replaceState(history.state, "", plain(url));
    document.querySelector(".mid")?.replaceChildren(...document.importNode(next, true).childNodes);
    const read = page.querySelector(".read");
    if (read && !url.searchParams.has("open")) {
      document.querySelector(".read")?.replaceWith(document.importNode(read, true));
      document.title = page.title;
    }
    inputs("inc")
      .find((x) => x.value === box.value)
      ?.focus({ preventScroll: true });
    watchEnd();
  } catch {
    if (mine === search) location.href = url.href;
  }
}

document.addEventListener("change", ({ target }) => {
  if (!(target instanceof HTMLInputElement)) return;
  if (target.name === "inc") void include(target);
  if (target.name === "rows") {
    remember("one", target.value === "one");
  } else if (target.name === "reclick") {
    remember("reclick", target.checked);
  } else if (target.name === "list") {
    document.cookie = `dcat_list=${target.value}; path=/; max-age=31536000; samesite=strict`;
    // The board is grouped by state.
    if (!document.querySelector(".panes.board")) void regroup();
  } else if (target.name === "pairs") {
    document.cookie = `dcat_pairs=${target.value}; path=/; max-age=31536000; samesite=strict`;
    void regroup();
  }
});
addEventListener("pageshow", showChoices);

const rail = document.querySelector(".rail");
/** The repos and the filters have a place each, since the column shows one of them. */
const railKey = () => `dcat_rail ${rail?.classList.contains("filters") ? "filters" : "repos"}`;

/** The group "No open issues", which the server unfolds only when the current repo is in it. */
const idle = document.querySelector(".rail > details:last-of-type");
const IDLE_KEY = "dcat_rail idle";

/** A click in the left column loads a page. The link stays under the mouse on the new one. */
function placeRail() {
  let place = null;
  try {
    place = sessionStorage.getItem(railKey());
    // Before the links are measured, since a folded group makes the column shorter.
    if (sessionStorage.getItem(IDLE_KEY)) idle?.setAttribute("open", "");
  } catch {
    // Storage can be turned off.
  }
  // "All" is always at the top of the column.
  const link = all(".rail a[aria-current]:not(.every)").find((x) => x.checkVisibility());
  if (!rail || place === null) {
    link?.scrollIntoView({ block: "center" });
    return;
  }
  rail.scrollTop = Number(place);
  if (!link) return;
  const box = link.getBoundingClientRect();
  const column = rail.getBoundingClientRect();
  // The rows that stay at the top cover the links below them, with a margin of 6 pixels.
  const covered = all(".halves, .every", rail).map((x) => x.getBoundingClientRect().bottom + 6);
  const top = Math.max(column.top, ...covered);
  if (box.top < top) rail.scrollTop -= Math.ceil(top - box.top);
  else if (box.bottom > column.bottom) rail.scrollTop += Math.ceil(box.bottom - column.bottom);
}

if (wide()) {
  for (const x of all(".mid .it[aria-current]")) x.scrollIntoView({ block: "center" });
  placeRail();
}
addEventListener("pagehide", () => {
  if (!rail?.checkVisibility()) return;
  try {
    sessionStorage.setItem(railKey(), String(rail.scrollTop));
    if (idle) sessionStorage.setItem(IDLE_KEY, idle.hasAttribute("open") ? "1" : "");
  } catch {
    // Storage can be turned off.
  }
});

const FOCUS_KEY = "dcat_focus";
/** The links that load a page with the same links on it. */
const PAGE_LINKS = [".top nav a", ".rail a", ".sw a", ".fm nav a"];

/**
 * What a link says, without the number of issues after it.
 * @param {Element} link
 */
const labelOf = (link) => (link.querySelector("span") ?? link).textContent?.trim() ?? "";

// Only for the keyboard: after a click with the mouse, Space scrolls the open issue.
// On the window, so that a click that shows something in this page has been handled.
addEventListener("click", (event) => {
  const { target, detail, defaultPrevented } = event;
  if (!(target instanceof Element) || detail || defaultPrevented || !isPlainClick(event)) return;
  const link = target.closest("a");
  const area = PAGE_LINKS.find((selector) => link?.matches(selector));
  if (!link || !area) return;
  const label = labelOf(link);
  const same = all(area).filter((x) => labelOf(x) === label);
  try {
    const left = { area, label, number: same.findIndex((x) => x === link) };
    sessionStorage.setItem(FOCUS_KEY, JSON.stringify(left));
  } catch {
    // Storage can be turned off. The next page then starts without a focus.
  }
});

/** The link that was followed with the keyboard has the focus on the new page too. */
function restoreFocus() {
  let left = null;
  try {
    left = JSON.parse(sessionStorage.getItem(FOCUS_KEY) ?? "null");
    sessionStorage.removeItem(FOCUS_KEY);
  } catch {
    // Storage can be turned off.
  }
  if (!left) return;
  const same = all(left.area).filter((link) => labelOf(link) === left.label);
  // A type and a label can have the same name.
  const link = same.find((x) => x.hasAttribute("aria-current")) ?? same[left.number] ?? same[0];
  // In a narrow window the link can be in a menu, which is closed on the new page.
  const menu = link?.closest(".fm")?.querySelector("summary");
  const drawer = link?.closest(".rail") ? document.querySelector(".drawer") : null;
  const row = document.querySelector(".mid .it[aria-current]");
  const target = [link, menu, drawer, row].find((x) =>
    x?.checkVisibility({ visibilityProperty: true }),
  );
  if (target instanceof HTMLElement) target.focus({ preventScroll: true });
}
restoreFocus();
