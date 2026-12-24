// On a phone the list and the issue are separate pages: Back returns to the same place in the
// list, and Back and the title of the issue stay at the top.

import { isPlainClick, listAddress } from "./list.js";

const KEY = "dcat_phone";
const phone = () => innerWidth <= 760;
const here = () => location.pathname + location.search;

/** @type {(selector: string) => HTMLElement[]} */
const all = (selector) =>
  [...document.querySelectorAll(selector)].filter((x) => x instanceof HTMLElement);

/**
 * The list that was left.
 * @typedef {object} Left
 * @property {string} from Its address.
 * @property {string[]} rows The addresses of its issues.
 * @property {Place} [place] Missing once it has been used.
 * @property {boolean} [back] Whether the link Back leads to the list as a new page.
 */

/**
 * @typedef {object} Place
 * @property {number} y How far down the page was.
 * @property {number} x How far to the right the board was.
 * @property {number[]} columns How far down each column of the board was.
 * @property {boolean[]} open Which groups were open.
 */

/** @returns {Left | null} */
function recall() {
  try {
    return JSON.parse(sessionStorage.getItem(KEY) ?? "null");
  } catch {
    return null;
  }
}

/** @param {Left} left */
function remember(left) {
  try {
    sessionStorage.setItem(KEY, JSON.stringify(left));
  } catch {
    // Storage can be turned off. Back then leads to the start of the repo's list.
  }
}

const groups = () => all(".mid details:not(.view)").filter((x) => x instanceof HTMLDetailsElement);

/** @returns {Place} */
const placeNow = () => ({
  y: scrollY,
  x: document.querySelector(".cols")?.scrollLeft ?? 0,
  columns: all(".cards").map((column) => column.scrollTop),
  open: groups().map((group) => group.open),
});

/**
 * @param {Place} place
 * @param {{ sideways?: boolean }} [options] sideways: also return to the column of the board.
 */
function goTo(place, { sideways = true } = {}) {
  groups().forEach((group, number) => {
    group.open = place.open[number] ?? group.open;
  });
  const scroll = () => {
    const board = document.querySelector(".cols");
    if (board && sideways) board.scrollLeft = place.x;
    all(".cards").forEach((column, number) => {
      column.scrollTop = place.columns[number] ?? 0;
    });
    scrollTo(0, place.y);
  };
  scroll();
  addEventListener("load", scroll, { once: true });
}

// In the capture phase, so that the address is changed before the browser leaves the page.
document.addEventListener(
  "click",
  ({ target }) => {
    if (!phone() || !(target instanceof Element) || !target.closest(".mid .it")) return;
    // The address gets the number of loaded rows, or the page would be shorter on return.
    history.replaceState(history.state, "", listAddress());
    remember({
      from: here(),
      rows: all(".mid .it").map((row) => row.getAttribute("href") ?? ""),
      place: placeNow(),
    });
  },
  true,
);

/** Returns to the place in the list, when this is the list that was left. */
function restore() {
  const left = recall();
  if (!left?.place || left.from !== here()) return;
  const [entry] = performance.getEntriesByType("navigation");
  const returned = entry instanceof PerformanceNavigationTiming && entry.type === "back_forward";
  const { place, back } = left;
  remember({ from: left.from, rows: left.rows });
  if (!phone() || !(returned || back)) return;
  goTo(place);
}

const TABS_KEY = "dcat_tabs";
/**
 * Where each tab was left, by the path of its link, and the one that was tapped last.
 * @typedef {{ left: Record<string, { address: string, place: Place }>, tapped?: string }} Tabs
 */

/** @returns {Tabs} */
function recallTabs() {
  try {
    return JSON.parse(sessionStorage.getItem(TABS_KEY) ?? "null") ?? { left: {} };
  } catch {
    return { left: {} };
  }
}

/** @param {Tabs} tabs */
function rememberTabs(tabs) {
  try {
    sessionStorage.setItem(TABS_KEY, JSON.stringify(tabs));
  } catch {
    // Storage can be turned off. Each tab then starts at the top.
  }
}

const tabs = () => all(".top nav a").filter((x) => x instanceof HTMLAnchorElement);

/**
 * Marks one tab, or none.
 * @param {HTMLElement | undefined} tab
 * @param {string} current "page", or "true" for the tab that the open issue belongs to.
 */
function markTab(tab, current) {
  for (const other of tabs()) other.removeAttribute("aria-current");
  tab?.setAttribute("aria-current", current);
}

/**
 * Whether two addresses are the same list, whatever number of rows is loaded.
 * @param {string} one
 * @param {string} other
 */
function sameList(one, other) {
  const [a, b] = [one, other].map((address) => {
    const url = new URL(address, location.href);
    for (const key of ["k", "kt"]) url.searchParams.delete(key);
    url.searchParams.sort();
    return url.pathname + url.search;
  });
  return a === b;
}

document.addEventListener("click", (event) => {
  const tab = event.target instanceof Element ? event.target.closest(".top nav a") : null;
  if (!(tab instanceof HTMLAnchorElement) || !phone() || !isPlainClick(event)) return;
  if (sameList(tab.href, here())) {
    event.preventDefault();
    for (const column of all(".cards")) column.scrollTop = 0;
    scrollTo(0, 0);
    return;
  }
  markTab(tab, "page"); // the answer of the server can take a while
  const { left } = recallTabs();
  const last = left[tab.pathname];
  if (!last || !sameList(tab.href, last.address)) return;
  tab.setAttribute("href", last.address);
  rememberTabs({ left, tapped: last.address });
});

addEventListener("pagehide", () => {
  if (!phone() || !tabs().some((tab) => tab.pathname === location.pathname)) return;
  const { left, tapped } = recallTabs();
  const address = listAddress();
  left[location.pathname] = { address: address.pathname + address.search, place: placeNow() };
  rememberTabs({ left, tapped });
});

/** Returns to the place in this tab, when the page was opened with it. */
function restoreTab() {
  const { left, tapped } = recallTabs();
  if (!tapped) return;
  rememberTabs({ left });
  const last = left[location.pathname];
  // The board starts on what is in progress, as docs/web-ui.md says.
  if (phone() && last && tapped === here()) goTo(last.place, { sideways: false });
}

/** The links Back lead to the list that this issue, or one that links to it, was opened from. */
function aimBack() {
  const links = all(".back").filter((x) => x instanceof HTMLAnchorElement);
  const left = recall();
  if (!links.length || !left) return;
  const linked = document.referrer.startsWith(`${location.origin}/i/`);
  if (!linked && !left.rows.includes(here())) return;
  for (const link of links) link.setAttribute("href", left.from);
  if (!phone()) return;
  const { pathname } = new URL(left.from, location.href);
  const tab = tabs().find((x) => x.pathname === pathname);
  markTab(tab, "true");
}
document.addEventListener("dcat:replaced", aimBack); // a live update has the server's links

document.addEventListener("click", (event) => {
  const link = event.target instanceof Element ? event.target.closest(".back") : null;
  if (!(link instanceof HTMLAnchorElement)) return;
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  if (document.referrer === link.href && history.length > 1) {
    event.preventDefault();
    history.back();
    return;
  }
  const left = recall();
  if (left && new URL(left.from, location.href).href === link.href) {
    remember({ ...left, back: true });
  }
});

/**
 * Back is in the bar as soon as the link above the title is out of view, and the title joins it when
 * that is out of view too.
 */
function showBar() {
  /** @param {string} selector */
  const gone = (selector) => {
    const element = document.querySelector(selector);
    return phone() && !!element && element.getBoundingClientRect().bottom <= 0;
  };
  const bar = document.querySelector(".bar");
  bar?.classList.toggle("on", gone(".read > .back"));
  bar?.classList.toggle("titled", gone(".read > h1"));
}
addEventListener("scroll", showBar, { passive: true });
addEventListener("resize", showBar);

// Display is in the top bar, and on a phone in the list. Both show the same choices.
document.addEventListener("change", ({ target }) => {
  if (!(target instanceof HTMLInputElement) || target.type !== "radio") return;
  for (const other of all(`.view [name=${target.name}]`)) {
    if (other instanceof HTMLInputElement) other.checked = other.value === target.value;
  }
});

// Safari on iOS applies :active only on a page that listens for touches.
document.addEventListener("touchstart", () => {}, { passive: true });

restore();
restoreTab();
aimBack();
const marked = tabs().find((tab) => tab.hasAttribute("aria-current"));
const current = marked?.getAttribute("aria-current") ?? "page";
// Back can show this page as it was left, with the tapped tab marked.
addEventListener("pageshow", ({ persisted }) => {
  if (persisted) markTab(marked, current);
});
showBar();
