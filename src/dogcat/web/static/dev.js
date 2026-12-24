// Loaded only with --reload: shows an edit of the CSS or of a template in the open page, and loads
// the page again after an edit of other code. live.js shows a changed store.

import { onVersion } from "./version.js";

/** @typedef {{ code?: string, styles?: string, templates?: string }} Edits */

/**
 * The parts of the version after the first hyphen, see app.py. "broken-" has a number as the code.
 * @param {string} version
 * @returns {Edits}
 */
function editsOf(version) {
  const [, code, styles, templates] = version.split("-");
  return { code, styles, templates };
}

/** The page with a traceback has no version, and is loaded again after every edit. */
const usual = document.documentElement.dataset.version;
/** @type {Edits | null} */
let shown = usual === undefined ? null : editsOf(usual);

/**
 * Loads the stylesheets of static/ again. The old one is removed once the new one is there. The
 * folder in the address stays the same, so that the font is not loaded again.
 * @param {string} version
 */
async function showStyles(version) {
  for (const old of document.querySelectorAll('link[rel=stylesheet][href^="/static/"]')) {
    const next = document.importNode(old);
    next.setAttribute("href", `${old.getAttribute("href")?.split("?")[0]}?${version}`);
    try {
      await new Promise((loaded, failed) => {
        next.addEventListener("load", loaded);
        next.addEventListener("error", failed);
        old.after(next);
      });
    } catch (error) {
      next.remove();
      throw error;
    }
    old.remove();
  }
}

/**
 * What is in the head, without the title and the versions of the files.
 * @param {Document} page
 */
const headOf = (page) =>
  [...page.head.children]
    .filter((x) => !x.matches("title"))
    .map((x) => x.outerHTML.replace(/\/static\/[^/"]+\/([^"?]+)(\?[^"]*)?/, "/static/$1"))
    .join("\n");

/** @returns {Promise<boolean>} Whether it is done, and not to be done again. */
async function showTemplates() {
  // Not at the top: the page with a traceback has none of what these modules work on.
  const [{ listAddress }, { refresh }] = await Promise.all([
    import("./list.js"),
    import("./live.js"),
  ]);
  const answer = await fetch(listAddress(), { signal: AbortSignal.timeout(10_000) });
  const page = new DOMParser().parseFromString(await answer.text(), "text/html");
  if (!answer.ok || headOf(page) !== headOf(document)) {
    location.reload();
    return true;
  }
  return refresh({ everything: true });
}

onVersion(async (version) => {
  if (!version) return; // the server is restarting
  const next = editsOf(version);
  const before = shown ?? next;
  const { code, styles, templates } = before;
  const edited = next.styles !== styles || next.templates !== templates;
  if (next.code !== code || (usual === undefined && edited)) {
    location.reload();
    return;
  }
  // Each part is noted when it is shown, so that one that fails is tried again.
  shown = before;
  if (next.styles !== styles) {
    await showStyles(next.styles ?? "");
    shown = { ...shown, styles: next.styles };
  }
  if (next.templates !== templates && (await showTemplates())) {
    shown = { ...shown, templates: next.templates };
  }
  // keys.js then measures the list again.
  if (edited) dispatchEvent(new Event("resize"));
});
