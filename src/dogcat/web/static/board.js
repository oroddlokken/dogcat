// The board: folding and sorting columns. The board and the graph: opening and closing an issue
// beside the cards.

import {
  cancelOpen,
  fetchPage,
  isPlainClick,
  listAddress,
  openIssue,
  select,
  watchEnd,
} from "./list.js";
import { morphList, undisturbed } from "./morph.js";

const columns = document.querySelector("#cards"); // or the graph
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
let foldedAlone = false; // not remembered, so that no board opens without a card

/** Whether the open issues are all in the first column. It is then open. */
const parkedAlone = () =>
  !document.querySelector(".col:not(.empty, [data-col=parked], [data-col=closed])");

/** Columns without issues are always folded, by their class "empty". */
function foldColumns() {
  for (const column of document.querySelectorAll(".col:not(.empty)")) {
    const key = column.getAttribute("data-col") ?? "";
    const alone = key === "parked" && parkedAlone();
    const folded = alone ? foldedAlone : (folds[key] ?? key === "parked");
    column.classList.toggle("thin", folded);
    column.querySelector("h2 button")?.setAttribute("aria-expanded", String(!folded));
  }
}

document.addEventListener("click", ({ target }) => {
  const button = target instanceof Element ? target.closest(".col h2 button") : null;
  const column = button?.closest(".col");
  if (!column) return;
  const key = column.getAttribute("data-col") ?? "";
  const fold = !column.classList.contains("thin");
  if (key === "parked" && parkedAlone()) {
    foldedAlone = fold;
    foldColumns();
    return;
  }
  folds = { ...chosenFolds(), [key]: fold };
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
  const page = columns.matches(".graph") ? "graph" : "board";
  const key = `dcat_${page} ${new URLSearchParams(location.search).get("repo") ?? ""}`;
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

// ---------- The order of the cards ----------

let sorting = 0; // a newer choice makes the answer to an older one void

/** @param {HTMLButtonElement} button */
async function sortCards(button) {
  const mine = ++sorting;
  const order = button.value;
  document.cookie = `dcat_sort=${order}; path=/; max-age=31536000; samesite=strict`;
  // Another click reverses it, also before the answer is here.
  button.value = order.startsWith("-") ? order.slice(1) : `-${order}`;
  const page = await fetchPage(listAddress());
  if (mine !== sorting) return;
  undisturbed(() => morphList(page));
  for (const cards of document.querySelectorAll(".col:not([data-col=closed]) .cards")) {
    cards.scrollTop = 0;
  }
  watchEnd();
}

document.addEventListener("click", ({ target }) => {
  const button = target instanceof Element ? target.closest(".sort button") : null;
  if (button instanceof HTMLButtonElement) void sortCards(button);
});

// ---------- The open issue ----------

function closeIssue() {
  const read = document.querySelector(".board > .read");
  const card = document.querySelector(".cards .it[aria-current]");
  // While the first issue loads, its card is selected and there is nothing beside the columns.
  if (!read?.childNodes.length && !card) return;
  cancelOpen();
  read?.replaceChildren();
  const here = new URL(location.href);
  here.searchParams.delete("open");
  history.replaceState(history.state, "", here);
  document.title = `${columns?.getAttribute("data-title")} · dogcat`;
  select(null);
  const visible = card?.checkVisibility() ? card : columns;
  if (visible instanceof HTMLElement) visible.focus({ preventScroll: true });
}

// A click on the open card closes its issue only when that is chosen under Display.
// In the capture phase, so that this runs before list.js opens the issue of the card.
document.addEventListener(
  "click",
  (event) => {
    const card = event.target instanceof Element ? event.target.closest(".cards .it") : null;
    if (!card || !wide() || !isPlainClick(event)) return;
    const again = event.detail > 1; // the second click of a double-click does nothing
    if (!again && !card.hasAttribute("aria-current")) return;
    event.preventDefault();
    if (!again && document.documentElement.classList.contains("reclick")) closeIssue();
  },
  true,
);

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
