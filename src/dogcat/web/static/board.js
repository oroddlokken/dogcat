// The board: folding columns, and opening and closing an issue beside them.

import { cancelOpen, isPlainClick, openIssue, select } from "./list.js";

const columns = document.querySelector(".cols");
const wide = () => innerWidth > 760;

// ---------- Columns ----------

/** @returns {Record<string, boolean>} Column to whether it is folded, as chosen here before. */
function chosenFolds() {
  try {
    return JSON.parse(localStorage.getItem("dcat_cols") ?? "{}") ?? {};
  } catch {
    return {};
  }
}

let folds = chosenFolds();

/** Columns without issues are always folded, by their class "empty". */
function foldColumns() {
  for (const column of document.querySelectorAll(".col:not(.empty)")) {
    const key = column.getAttribute("data-col") ?? "";
    const folded = folds[key] ?? key === "parked";
    column.classList.toggle("thin", folded);
    column.querySelector("h2 button")?.setAttribute("aria-expanded", String(!folded));
  }
}

document.addEventListener("click", ({ target }) => {
  const button = target instanceof Element ? target.closest(".col h2 button") : null;
  const column = button?.closest(".col");
  if (!column) return;
  const key = column.getAttribute("data-col") ?? "";
  folds = { ...chosenFolds(), [key]: !column.classList.contains("thin") };
  try {
    localStorage.setItem("dcat_cols", JSON.stringify(folds));
  } catch {
    // Storage can be turned off. The choice then lasts until the next page.
  }
  foldColumns();
});

/** Reload and Back return to the same place; a phone starts on what is in progress. */
function placeColumns() {
  if (!columns) return;
  const key = `dcat_board ${new URLSearchParams(location.search).get("repo") ?? ""}`;
  const [entry] = performance.getEntriesByType("navigation");
  const opened = entry instanceof PerformanceNavigationTiming && entry.type === "navigate";
  try {
    if (!opened) columns.scrollLeft = Number(sessionStorage.getItem(key));
  } catch {
    // Storage can be turned off.
  }
  if (opened && !wide()) {
    const first = ["doing", "ready"]
      .map((name) => document.querySelector(`.col[data-col=${name}]:not(.empty, .thin)`))
      .find(Boolean);
    first?.scrollIntoView({ block: "nearest", inline: "start" });
  }
  columns.addEventListener(
    "scroll",
    () => {
      try {
        sessionStorage.setItem(key, String(columns.scrollLeft));
      } catch {
        // Storage can be turned off.
      }
    },
    { passive: true },
  );
}

// ---------- The open issue ----------

function closeIssue() {
  const read = document.querySelector(".board > .read");
  if (!read?.childNodes.length) return;
  cancelOpen();
  read.replaceChildren();
  const here = new URL(location.href);
  here.searchParams.delete("open");
  history.replaceState(history.state, "", here);
  document.title = `${columns?.getAttribute("data-title")} · dogcat`;
  const card = document.querySelector(".cards .it[aria-current]");
  select(null);
  const visible = card?.checkVisibility() ? card : columns;
  if (visible instanceof HTMLElement) visible.focus({ preventScroll: true });
}

document.addEventListener("click", (event) => {
  const { target } = event;
  if (!(target instanceof Element)) return;
  const link = target.closest('.board > .read a[href^="/i/"]');
  if (link instanceof HTMLAnchorElement) {
    if (!wide() || !isPlainClick(event)) return;
    event.preventDefault();
    void openIssue(link.href, { address: "push" }).then(() => {
      const read = document.querySelector(".read");
      if (read instanceof HTMLElement) read.focus({ preventScroll: true });
    });
    return;
  }
  const between = target.closest(".board > .mid") && !target.closest("a, button, input, .view");
  if (between || target.closest(".unread")) closeIssue();
});

// In the capture phase, so that this runs before Esc has closed a menu or the repo column.
document.addEventListener(
  "keydown",
  (event) => {
    if (event.key !== "Escape") return;
    if (document.querySelector(".view[open], .railed, dialog[open]")) return;
    if (event.target instanceof Element && event.target.matches("input:not([type=radio])")) return;
    closeIssue();
  },
  true,
);

addEventListener("popstate", () => {
  const open = new URLSearchParams(location.search).get("open");
  if (!open) {
    closeIssue();
    return;
  }
  const slash = open.lastIndexOf("/");
  const repo = open.slice(0, slash).split("/").map(encodeURIComponent).join("/");
  const id = encodeURIComponent(open.slice(slash + 1));
  void openIssue(`/i/${repo}?id=${id}`, { address: "keep" });
});

document.addEventListener("dcat:replaced", foldColumns);
foldColumns();
placeColumns();
