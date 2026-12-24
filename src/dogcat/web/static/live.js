// Changes that agents make while the page is open. They are shown at once, and are yellow for a few
// seconds.

import { fetchPage, isOpening, listAddress, watchEnd } from "./list.js";
import { morph, morphList, undisturbed } from "./morph.js";

const FRESH_SECONDS = 6;
/** Without it, a request that is never answered, for example after sleep, ends the updates. */
const VERSION_TIMEOUT = 5000;
/** Without a change in a store, times such as "2m ago" still change, and a snooze can end. */
const REFRESH_AFTER = 60_000;
/** The parts of an open issue that are marked one by one. */
const ISSUE_PARTS = ".read > h1, .state, .stop, .why, .txt, .cm, .aside .lnk";
/** The parts besides the list and the issue. */
export const FRAME_PARTS = [".dmgs", ".drawer", ".tab-repos", ".tab-agents", ".rail"];

// With --reload the version also has a part about the code after a hyphen, for dev.js.
/** @param {string} version */
const storesPart = (version) => version.split("-")[0] ?? "";

let known = storesPart(document.documentElement.dataset.version ?? "");
let refreshed = Date.now();
let busy = false;

/**
 * What a part says, without times such as "2m ago", which change by themselves, and without what
 * an agent does, which changes at every turn.
 * @param {Element} element
 */
function words(element) {
  const copy = document.importNode(element, true);
  for (const x of copy.querySelectorAll("time, button, .agf")) x.remove();
  return copy.textContent?.replace(/\s+/g, " ").trim() ?? "";
}

/**
 * The column or the group a row is in. Groups of days have none: "Today" changes at midnight.
 * @param {Element} row
 */
function groupOf(row) {
  const column = row.closest("[data-col]");
  if (column) return column.getAttribute("data-col");
  const group = row.closest(".grp");
  if (!group || group.parentElement?.closest("[data-list]")) return "";
  return group.querySelector("h2, summary")?.textContent?.replace(/\(\d+\)\s*$/, "") ?? "";
}

/** @param {Element} row */
const identity = (row) => [row.getAttribute("href"), groupOf(row), words(row)].join("|");

const rows = () => [...document.querySelectorAll(".mid .it")];

/**
 * The rows of a list by issue. Latest can have an issue many times, and its rows are numbered.
 * @param {Element} list
 */
function rowsByIssue(list) {
  /** @type {Map<string, Element>} */
  const found = new Map();
  for (const row of list.querySelectorAll(".it")) {
    let number = 1;
    while (found.has(`${number} ${row.getAttribute("href")}`)) number += 1;
    found.set(`${number} ${row.getAttribute("href")}`, row);
  }
  return found;
}

/** The issues in each list that has more to load. */
function fullLists() {
  const lists = [...document.querySelectorAll(".mid [data-list]")];
  return new Map(
    lists
      .filter((list) => list.querySelector(".older"))
      .map((list) => [list.getAttribute("data-list"), new Set(rowsByIssue(list).keys())]),
  );
}

/**
 * The rows that were next in a list, and moved up when another row left it.
 * @param {ReturnType<typeof fullLists>} before
 */
function movedUp(before) {
  /** @type {Set<Element>} */
  const moved = new Set();
  for (const list of document.querySelectorAll(".mid [data-list]")) {
    const known = before.get(list.getAttribute("data-list"));
    const now = [...rowsByIssue(list)];
    const last = now.findLastIndex(([key]) => known?.has(key));
    if (last >= 0) for (const [, row] of now.slice(last + 1)) moved.add(row);
  }
  return moved;
}

const issueParts = () => [...document.querySelectorAll(ISSUE_PARTS)];

/** @type {WeakMap<Element, number>} */
const timers = new WeakMap();

/** @param {Element[]} changed */
function mark(changed) {
  for (const element of changed) {
    if (changed.some((other) => other !== element && other.contains(element))) continue;
    clearTimeout(timers.get(element));
    for (const animation of element.getAnimations()) animation.currentTime = 0;
    element.classList.add("fresh");
    const done = () => element.classList.remove("fresh");
    timers.set(element, setTimeout(done, FRESH_SECONDS * 1000));
  }
}

/** Fetches the list and the open issue again, and shows what differs. */
async function refresh() {
  const address = listAddress().href;
  const choices = document.cookie;
  const read = document.querySelector(".read");
  const issue = read?.querySelector("h1") ? read.getAttribute("data-url") : null;
  const page = await fetchPage(address);
  let next = page.querySelector(".read");
  let title = page.title;
  if (issue && next?.getAttribute("data-url") !== issue) {
    // Without an answer the issue is not in the store any more. What is shown then stays.
    next = await fetchPage(issue).then(
      (x) => {
        title = x.title;
        return x.querySelector(".read");
      },
      (error) => {
        if (error.name === "TimeoutError") throw error; // this is done again
        return null;
      },
    );
  }
  // More rows were loaded meanwhile, or something was chosen, such as the order of the comments.
  // The version is still the old one, so this is done again.
  if (listAddress().href !== address || document.cookie !== choices) return;
  const oldRows = new Set(rows().map(identity));
  const oldParts = new Set(issueParts().map(words));
  const full = fullLists();
  const same = issue && read?.isConnected && read.querySelector("h1") ? read : null;
  undisturbed(() => {
    for (const part of FRAME_PARTS) {
      const old = document.querySelector(part);
      const newer = page.querySelector(part);
      if (old && newer) morph(old, newer);
    }
    morphList(page);
    if (same && next) morph(same, next);
  });
  if (!issue || (same && next)) document.title = title;
  watchEnd();
  const moved = movedUp(full);
  mark(rows().filter((row) => !oldRows.has(identity(row)) && !moved.has(row)));
  if (same) mark(issueParts().filter((part) => !oldParts.has(words(part))));
  // An issue that was opened meanwhile can be from before the change, so this is done again.
  if (isOpening() || document.querySelector(".read") !== read) return;
  known = storesPart(page.documentElement.dataset.version ?? "");
  refreshed = Date.now();
}

/** @param {boolean} lost */
function showLost(lost) {
  const message = document.querySelector(".lost");
  if (!lost) message?.remove();
  if (!lost || message) return;
  const text = document.createElement("p");
  text.className = "lost";
  text.setAttribute("role", "status");
  text.textContent = "dcat web does not answer";
  document.body.append(text);
}

async function check() {
  if (document.hidden || busy) return;
  busy = true;
  try {
    const signal = AbortSignal.timeout(VERSION_TIMEOUT);
    const answer = await fetch("/version", { cache: "no-store", signal }).catch(() => null);
    showLost(!answer);
    if (!answer?.ok) return;
    const version = storesPart(await answer.text());
    // The parent process of --reload answers "broken-" while the code cannot start.
    const old = version !== known || Date.now() - refreshed > REFRESH_AFTER;
    if (version !== "broken" && old) await refresh();
  } catch {
    // The page could not be fetched. The version is still the old one, so this is tried again.
  } finally {
    busy = false;
  }
}

setInterval(check, 1000);
document.addEventListener("visibilitychange", check);
