// The graph: marks what is before and after the selected issue.

const list = document.querySelector(".mid");

/**
 * Follows the arrows from an issue, in one direction.
 * @param {string} id
 * @param {SVGPathElement[]} arrows
 * @param {"from" | "to"} start The end of an arrow where the issue is.
 * @param {"from" | "to"} end
 */
function follow(id, arrows, start, end) {
  const ids = new Set([id]);
  /** @type {Set<Element>} */
  const passed = new Set();
  // A set also gives the values that are added while it is read.
  for (const at of ids) {
    for (const arrow of arrows) {
      if (arrow.dataset[start] !== at) continue;
      passed.add(arrow);
      ids.add(arrow.dataset[end] ?? "");
    }
  }
  return { ids, passed };
}

function markChain() {
  const graph = document.querySelector(".graph");
  if (!graph) return;
  const selected = graph.querySelector(".it[aria-current]")?.getAttribute("data-id") ?? "";
  /** @type {SVGPathElement[]} */
  const arrows = [...graph.querySelectorAll("path.arrow")].filter(
    (x) => x instanceof SVGPathElement,
  );
  const before = follow(selected, arrows, "to", "from");
  const after = follow(selected, arrows, "from", "to");
  const passed = new Set([...before.passed, ...after.passed]);
  const ids = new Set([...before.ids, ...after.ids]);
  graph.classList.toggle("chain", passed.size > 0);
  for (const arrow of arrows) arrow.classList.toggle("on", passed.has(arrow));
  for (const card of graph.querySelectorAll(".place .it")) {
    card.classList.toggle("on", passed.size > 0 && ids.has(card.getAttribute("data-id") ?? ""));
  }
}

if (list) {
  const options = { subtree: true, childList: true, attributeFilter: ["aria-current"] };
  new MutationObserver(markChain).observe(list, options);
}
document.addEventListener("dcat:replaced", markChain);
markChain();
