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

/** @param {Element} row */
const identity = (row) =>
  [row.getAttribute("href"), row.closest("[data-col]")?.getAttribute("data-col"), words(row)].join(
    "|",
  );

const rows = () => [...document.querySelectorAll(".mid .it")];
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
  if (issue && next?.getAttribute("data-url") !== issue) {
    // Without an answer the issue is not in the store any more. What is shown then stays.
    next = await fetchPage(issue).then(
      (x) => x.querySelector(".read"),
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
  watchEnd();
  mark(rows().filter((row) => !oldRows.has(identity(row))));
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
