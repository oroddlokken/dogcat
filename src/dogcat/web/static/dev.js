// Served only with --reload: loads the page again when the code changes. A changed store does not,
// since live.js shows the change in the page.

// The part of the version after the hyphen is about the code. "broken-" has a number there.
/** @param {string} version */
const codePart = (version) => version.split("-").slice(1).join("-");

let code = codePart(document.documentElement.dataset.version ?? "");
setInterval(async () => {
  try {
    const answer = await fetch("/version", { cache: "no-store" });
    const next = codePart(await answer.text());
    if (code && next !== code) location.reload();
    code = next;
  } catch {
    // The server is restarting.
  }
}, 1000);
