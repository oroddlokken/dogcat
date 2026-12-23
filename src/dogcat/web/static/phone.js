// On a phone the list and the issue are separate pages: Back returns to the same place in the
// list, and the title of the issue stays at the top.

import { listAddress } from "./list.js";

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
      place: {
        y: scrollY,
        x: document.querySelector(".cols")?.scrollLeft ?? 0,
        columns: all(".cards").map((column) => column.scrollTop),
        open: groups().map((group) => group.open),
      },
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
  groups().forEach((group, number) => {
    group.open = place.open[number] ?? group.open;
  });
  const scroll = () => {
    const board = document.querySelector(".cols");
    if (board) board.scrollLeft = place.x;
    all(".cards").forEach((column, number) => {
      column.scrollTop = place.columns[number] ?? 0;
    });
    scrollTo(0, place.y);
  };
  scroll();
  addEventListener("load", scroll, { once: true });
}

/** The link Back leads to the list that this issue, or one that links to it, was opened from. */
function aimBack() {
  const link = document.querySelector(".back");
  const left = recall();
  if (!(link instanceof HTMLAnchorElement) || !left) return;
  const linked = document.referrer.startsWith(`${location.origin}/i/`);
  if (linked || left.rows.includes(here())) link.href = left.from;
}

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

function showTitle() {
  const title = document.querySelector(".read > h1");
  const gone = phone() && !!title && title.getBoundingClientRect().bottom < 0;
  document.querySelector(".bar")?.classList.toggle("on", gone);
}
addEventListener("scroll", showTitle, { passive: true });
addEventListener("resize", showTitle);

// Display is in the top bar, and on a phone in the list. Both show the same choices.
document.addEventListener("change", ({ target }) => {
  if (!(target instanceof HTMLInputElement) || target.type !== "radio") return;
  for (const other of all(`.view [name=${target.name}]`)) {
    if (other instanceof HTMLInputElement) other.checked = other.value === target.value;
  }
});

restore();
aimBack();
showTitle();
