// Reading without the mouse: j, k, / and d, scrolling the issue, and the width of the list.
// Esc is in ui.js, and for an issue on the board in board.js. Cmd+K is in goto.js.

import { openIssue } from "./list.js";

const root = document.documentElement;
const wide = () => innerWidth > 760;

/** @param {EventTarget | null} target */
const typing = (target) =>
  target instanceof Element && target.matches("input:not([type=radio], [type=checkbox]), textarea");

// On the graph, a card that a filter leaves out is dimmed and still visible.
const visibleRows = () =>
  [...document.querySelectorAll(".mid .it:not(.dim, [hidden])")].filter(
    (row) => row instanceof HTMLAnchorElement && row.checkVisibility(),
  );

/** @param {1 | -1} step */
function openNext(step) {
  const rows = visibleRows();
  let at = rows.findIndex((row) => row.hasAttribute("aria-current"));
  // After Esc on the board no row is selected, but the last one still has the focus.
  if (at < 0) at = rows.findIndex((row) => row === document.activeElement);
  const row = at < 0 && step < 0 ? undefined : rows[at + step];
  if (!(row instanceof HTMLAnchorElement)) return;
  row.scrollIntoView({ block: "nearest", inline: "nearest" });
  row.focus({ preventScroll: true });
  void openIssue(row.href, { row });
}

/**
 * Scrolls the open issue while its row is selected, as in a mail program.
 * @param {KeyboardEvent} event
 */
function scrollIssue(event) {
  const read = document.querySelector(".read");
  const focused = document.activeElement;
  const selected = document.querySelector(".mid .it[aria-current]");
  if (!read?.childElementCount || !selected) return;
  if (focused !== document.body && focused !== selected) return;
  event.preventDefault();
  const up = event.key === "PageUp" || (event.key === " " && event.shiftKey);
  read.scrollBy({ top: read.clientHeight * (up ? -0.88 : 0.88) });
}

document.addEventListener("keydown", (event) => {
  if (event.metaKey || event.ctrlKey || event.altKey || typing(event.target)) return;
  if (document.querySelector("dialog[open]")) return;
  if (event.key === "/") {
    const fields = [...document.querySelectorAll("input[type=search]")];
    const field = fields.find((x) => x.checkVisibility());
    if (!(field instanceof HTMLInputElement)) return;
    event.preventDefault();
    field.focus();
  }
  if (!wide()) return;
  if (event.key === "j") openNext(1);
  if (event.key === "k") openNext(-1);
  // The click fires the change event that list.js handles.
  if (event.key === "d") {
    const other = document.querySelector("[name=rows]:not(:checked)");
    if (other instanceof HTMLInputElement) other.click();
  }
  if ([" ", "PageDown", "PageUp"].includes(event.key)) scrollIssue(event);
});

// The line between the list and the issue.

const LEAST = 260;
const grip = document.querySelector(".grip");
const list = document.querySelector(".mid");

if (grip instanceof HTMLElement && list) {
  const width = () => list.getBoundingClientRect().width;
  /** The widest list that leaves room for the other columns. */
  const most = () => {
    const rest = parseInt(getComputedStyle(root).getPropertyValue("--rest"), 10);
    return Math.max(LEAST, Math.floor(Math.min(innerWidth * 0.55, innerWidth - rest)));
  };
  const tell = () => {
    grip.setAttribute("aria-valuenow", String(Math.round(width())));
    grip.setAttribute("aria-valuemax", String(most()));
  };
  /** @param {number | null} wanted The width, or null for the one of the stylesheet. */
  const resize = (wanted) => {
    const next = wanted === null ? null : Math.round(Math.min(Math.max(wanted, LEAST), most()));
    if (next === null) root.style.removeProperty("--list-w");
    else root.style.setProperty("--list-w", `min(${next}px, 55vw, 100vw - var(--rest))`);
    try {
      if (next === null) localStorage.removeItem("dcat_width");
      else localStorage.setItem("dcat_width", String(next));
    } catch {
      // Storage can be turned off. The width then lasts until the next page.
    }
    tell();
  };
  grip.addEventListener("pointerdown", (event) => {
    if (event.button) return;
    event.preventDefault();
    grip.setPointerCapture(event.pointerId);
    const start = width() - event.clientX;
    /** @param {PointerEvent} moved */
    const move = (moved) => resize(start + moved.clientX);
    root.classList.add("dragging");
    grip.addEventListener("pointermove", move);
    grip.addEventListener(
      "lostpointercapture",
      () => {
        root.classList.remove("dragging");
        grip.removeEventListener("pointermove", move);
      },
      { once: true },
    );
  });
  grip.addEventListener("dblclick", () => resize(null));
  grip.addEventListener("keydown", (event) => {
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    if (event.key === "ArrowLeft") resize(width() - 20);
    else if (event.key === "ArrowRight") resize(width() + 20);
    else if (event.key === "Home") resize(null);
    else return;
    event.preventDefault();
  });
  addEventListener("resize", tell);
  tell();
}
