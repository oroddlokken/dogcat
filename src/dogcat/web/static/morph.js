// Makes a part of the page like a newer one, and changes only what differs. Focus, folds, selected
// text and scroll positions are lost with the element they belong to, so elements are kept.

/** Classes that the scripts set, which are not in the server's HTML. */
const OWN_CLASSES = ["all", "on", "titled", "slow", "fresh"];
/** Attributes that belong to the person or to a script once the element is there. */
const OWN_ATTRIBUTES = ["class", "open", "aria-expanded", "data-fresh"];
/** What a place in a scrolled part is measured by. */
const PLACES = ".it, .rp, .older, .read > *, .aside > *, .cm, .lnk, .md > *, .hist li, .rail a";

/** @param {Element} element */
function heading(element) {
  const title = element.matches("h2, summary")
    ? element
    : element.querySelector(":scope > :is(h2, summary)");
  if (!title) return "";
  const row = title.querySelector(":scope > .it");
  if (row) return row.getAttribute("href") ?? "";
  // Counts change. They are in brackets, or first as in "6 closed".
  const text = [...title.childNodes].find((x) => x.textContent?.trim())?.textContent ?? "";
  return text.replace(/\(.*|^\s*\d+/g, "").trim();
}

/**
 * Two nodes with the same key are the same part of the page.
 * @param {Node} node
 * @param {boolean} prose Whether it is in the text of an issue, which has nothing but its words.
 */
function keyOf(node, prose) {
  if (!(node instanceof Element)) return node.nodeName;
  const name = node.nodeName;
  if (prose || name === "LI") return `${name} ${node.textContent}`;
  if (node.hasAttribute("href")) return `${name} ${node.getAttribute("href")}`;
  for (const mark of ["data-col", "data-list", "data-repo"]) {
    if (node.hasAttribute(mark)) return `${mark} ${node.getAttribute(mark)}`;
  }
  if (node.matches(".cm")) {
    const by = node.querySelector(".by");
    return `comment ${by?.firstChild?.textContent} ${by?.querySelector("time")?.title}`;
  }
  return `${name} ${node.classList.item(0) ?? ""} ${heading(node)}`;
}

/**
 * The child nodes, without the line breaks between the elements of a template.
 * @param {Element} parent
 * @param {boolean} prose
 */
const parts = (parent, prose) =>
  [...parent.childNodes].filter(
    (x) => prose || x instanceof Element || x.textContent?.trim() || !x.textContent?.includes("\n"),
  );

/**
 * The longest run of numbers that rises. Those nodes stay where they are, and the others move.
 * @param {number[]} places The old place of each new node, -1 for one that is new.
 * @returns {Set<number>}
 */
function rising(places) {
  /** @type {number[]} */
  const ends = []; // the index of the lowest number that ends a run of each length
  const before = places.map(() => -1);
  places.forEach((place, i) => {
    if (place < 0) return;
    const found = ends.findIndex((end) => (places[end] ?? 0) >= place);
    const length = found < 0 ? ends.length : found;
    before[i] = ends[length - 1] ?? -1;
    ends[length] = i;
  });
  /** @type {Set<number>} */
  const kept = new Set();
  for (let i = ends.at(-1) ?? -1; i >= 0; i = before[i] ?? -1) kept.add(i);
  return kept;
}

/**
 * @param {Element} old
 * @param {Element} next
 * @param {boolean} folds
 */
function morphAttributes(old, next, folds) {
  const kept = OWN_CLASSES.filter((x) => old.classList.contains(x));
  // It is no longer the newest comment, which is never folded, but the reader has it open.
  if (old.matches(".cm > .md:not(.cut)") && next.matches(".cut")) kept.push("all");
  const classes = [...new Set([...next.classList, ...kept])].join(" ");
  if (classes !== [...old.classList].join(" ")) old.setAttribute("class", classes);
  // A copy, since the list changes while it is read.
  for (const { name } of Array.from(old.attributes)) {
    if (!next.hasAttribute(name) && !OWN_ATTRIBUTES.includes(name)) old.removeAttribute(name);
  }
  for (const { name, value } of next.attributes) {
    if (OWN_ATTRIBUTES.includes(name)) continue;
    if (old.getAttribute(name) !== value) old.setAttribute(name, value);
  }
  if (folds && old instanceof HTMLDetailsElement) old.open = next.hasAttribute("open");
}

/**
 * Makes one element like another. What a person typed or chose in a field is never changed, and an
 * element with data-untouched is left alone.
 * @param {Element} old
 * @param {Element} next
 * @param {{ folds?: boolean }} [options] folds: also fold and unfold as in the newer one.
 */
export function morph(old, next, { folds = false } = {}) {
  if (old.isEqualNode(next) || old.matches("input, textarea, select, [data-untouched]")) return;
  morphAttributes(old, next, folds);
  const prose = old.closest(".md") !== null;
  const before = parts(old, prose);
  const after = parts(next, prose);
  /** @type {Map<string, number[]>} */
  const known = new Map();
  before.forEach((node, i) => {
    const key = keyOf(node, prose);
    known.set(key, [...(known.get(key) ?? []), i]);
  });
  const places = after.map((node) => known.get(keyOf(node, prose))?.shift() ?? -1);
  const used = new Set(places.map((place) => before[place]));
  for (const node of Array.from(old.childNodes)) if (!used.has(node)) node.remove();
  const still = rising(places);
  /** @type {Node | null} */
  let following = null;
  for (let i = after.length - 1; i >= 0; i -= 1) {
    const wanted = after[i];
    if (!wanted) continue;
    let node = before[places[i] ?? -1];
    if (!node) {
      node = document.importNode(wanted, true);
      // The closed subtasks were shown until there were too many of them.
      if (node instanceof HTMLDetailsElement && node.matches(".shut")) node.open = true;
    } else if (node instanceof Element && wanted instanceof Element) {
      morph(node, wanted, { folds });
    } else if (node.nodeValue !== wanted.nodeValue) {
      node.nodeValue = wanted.nodeValue;
    }
    if (!still.has(i)) old.insertBefore(node, following);
    following = node;
  }
}

/** Remembers what is at the top of each scrolled part, and returns how to go back there. */
function rememberPlaces() {
  const page = document.scrollingElement;
  const saved = [...document.querySelectorAll(".mid, .read, .rail, .cards"), page]
    .filter((x) => x !== null)
    .filter((x) => x.scrollTop > 5)
    .map((scroller) => {
      const top = scroller === page ? 0 : scroller.getBoundingClientRect().top;
      const seen = [...scroller.querySelectorAll(PLACES)]
        .map((element) => ({ element, box: element.getBoundingClientRect() }))
        // Not a whole text that begins far above: a change above it would not move its top.
        .filter(({ box }) => box.height > 0 && box.bottom > top && box.top > top - 200)
        .slice(0, 60)
        .map(({ element, box }) => ({ element, y: box.top }));
      return { scroller, seen, scrollTop: scroller.scrollTop };
    });
  return () => {
    for (const { scroller, seen, scrollTop } of saved) {
      if (scroller.scrollTop !== scrollTop) scroller.scrollTop = scrollTop;
      const place = seen.find(({ element }) => element.isConnected && element.checkVisibility());
      const moved = place ? place.element.getBoundingClientRect().top - place.y : 0;
      // An assignment ends a smooth scroll, also when the value is the same.
      if (moved) scroller.scrollTop += moved;
    }
  };
}

/** Remembers the element with the focus, and returns how to give the focus back. */
function rememberFocus() {
  const focused = document.activeElement;
  const area = focused?.closest(".mid, .read, .rail, .dmgs");
  const link = focused?.getAttribute("href");
  return () => {
    if (!area || !(focused instanceof HTMLElement)) return;
    const visible = focused.isConnected && focused.checkVisibility();
    if (visible && document.activeElement === focused) return;
    // A row or card that has moved to another group is a new element.
    const same = [...area.querySelectorAll("a[href]")].find(
      (x) => link && x.getAttribute("href") === link && x.checkVisibility(),
    );
    const target = visible ? focused : (same ?? area.querySelector("#cards"));
    if (target instanceof HTMLElement) target.focus({ preventScroll: true });
  };
}

/**
 * Changes parts of the page without disturbing the person who reads it. The event "dcat:replaced"
 * then lets other scripts set again what is not in the server's HTML, before anything is drawn.
 * @param {() => void} change
 */
export function undisturbed(change) {
  const backToPlaces = rememberPlaces();
  const backToFocus = rememberFocus();
  change();
  document.dispatchEvent(new Event("dcat:replaced"));
  backToFocus();
  backToPlaces();
}

/**
 * Makes the list or the board like the one of a newer page, with the same row selected.
 * @param {Document} page
 * @param {{ folds?: boolean }} [options]
 */
export function morphList(page, options) {
  const list = document.querySelector(".mid");
  const next = page.querySelector(".mid");
  if (!list || !next) return;
  const open = list.querySelector(".it[aria-current]")?.getAttribute("href");
  for (const row of next.querySelectorAll(".it")) {
    if (open && row.getAttribute("href") === open) row.setAttribute("aria-current", "true");
    else row.removeAttribute("aria-current");
  }
  morph(list, next, options);
}
