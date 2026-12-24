// Asks the server for its version every second, but not while the tab is hidden. live.js and dev.js
// use it, and since a module is loaded once, they share the request.

/** Without it, a request that is never answered, for example after sleep, ends the updates. */
const TIMEOUT = 5000;

/**
 * @callback Listener
 * @param {string | null} version null without an answer, and "" for an error of the server.
 * @returns {unknown}
 */
/** @type {Listener[]} */
const listeners = [];
let busy = false;

/**
 * Calls the function with each answer. The next request waits until a promise that it returns is
 * settled. After an error it is called again with the next answer, like the others.
 * @param {Listener} listener
 */
export function onVersion(listener) {
  listeners.push(listener);
}

async function ask() {
  if (document.hidden || busy) return;
  busy = true;
  try {
    const signal = AbortSignal.timeout(TIMEOUT);
    const version = await fetch("/version", { cache: "no-store", signal })
      .then((answer) => (answer.ok ? answer.text() : ""))
      .catch(() => null);
    // One after another, since both change the page.
    for (const listener of listeners) {
      try {
        await listener(version);
      } catch {
        // For example a page that could not be fetched.
      }
    }
  } finally {
    busy = false;
  }
}

setInterval(ask, 1000);
document.addEventListener("visibilitychange", ask);
