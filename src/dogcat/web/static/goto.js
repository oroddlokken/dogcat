// Cmd+K or Ctrl+K: one field for pages, repos and issues.

/** @typedef {{ text: string, note: string, url: string }} Match */

/**
 * @template {keyof HTMLElementTagNameMap} T
 * @param {T} tag
 * @param {Record<string, string>} attributes
 * @param {(Node | string)[]} children
 */
function make(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  node.append(...children);
  return node;
}

/** The name of the repo whose page this is, "" on a page of all repos. */
const currentRepo = () =>
  document.querySelector(
    ".rail > details > [aria-current] > span, .rail > [aria-current]:not(.every) > span",
  )?.textContent ?? "";

function openField() {
  const label = "Page, repo or issue";
  const field = make("input", {
    type: "text",
    role: "combobox",
    "aria-expanded": "true",
    "aria-controls": "golist",
    "aria-autocomplete": "list",
    "aria-label": label,
    placeholder: label,
    autocomplete: "off",
    spellcheck: "false",
  });
  const list = make("ul", { id: "golist", role: "listbox", "aria-label": "Matches" });
  const dialog = make("dialog", { class: "goto", "aria-label": "Go to" }, field, list);
  /** @type {Match[]} */
  let matches = [];
  let at = 0;
  let question = 0; // the answer to an older question is ignored
  let asking = false;
  /** @type {string | null} */
  let answered = null; // the text that the matches are for
  let entered = false; // Enter was pressed before the answer for the text

  /** @param {number} index */
  const pick = (index) => {
    if (!matches.length) {
      field.removeAttribute("aria-activedescendant");
      return;
    }
    at = (index + matches.length) % matches.length;
    [...list.children].forEach((row, n) => row.setAttribute("aria-selected", String(n === at)));
    list.children[at].scrollIntoView({ block: "nearest" });
    field.setAttribute("aria-activedescendant", list.children[at].id);
  };
  /** @param {number} index */
  const go = (index) => {
    if (matches[index]) location.href = matches[index].url;
  };
  const fill = async () => {
    const mine = ++question;
    const text = field.value;
    asking = true;
    entered = false;
    /** @type {Match[] | null} */
    let found = null;
    try {
      const asked = new URLSearchParams({ repo: currentRepo(), q: text });
      const answer = await fetch(`/go?${asked}`);
      if (answer.ok) found = await answer.json();
    } catch {
      // The server does not answer.
    }
    if (mine !== question || !dialog.open) return;
    asking = false;
    if (!found) {
      entered = false;
      return; // the matches of the last question stay
    }
    matches = found;
    answered = text;
    const rows = matches.map((match, n) =>
      make(
        "li",
        { id: `go${n}`, role: "option" },
        make("span", {}, match.text),
        make("small", {}, match.note),
      ),
    );
    const none = make("li", { class: "nil", role: "option", "aria-disabled": "true" }, "No match");
    list.replaceChildren(...(rows.length ? rows : [none]));
    pick(0);
    if (entered) go(0);
    entered = false;
  };
  const enter = () => {
    if (answered === field.value) {
      go(at);
      return;
    }
    if (!asking) void fill(); // the last request failed
    entered = true;
  };

  dialog.addEventListener("click", ({ target }) => {
    if (target === dialog) dialog.close();
    const row = target instanceof Element ? target.closest("li") : null;
    if (row) go([...list.children].indexOf(row));
  });
  dialog.addEventListener("close", () => dialog.remove());
  field.addEventListener("input", fill);
  field.addEventListener("keydown", (event) => {
    if (event.isComposing) return;
    if (event.key === "ArrowDown") pick(at + 1);
    else if (event.key === "ArrowUp") pick(at - 1);
    else if (event.key === "Enter") enter();
    else return;
    event.preventDefault();
  });
  document.body.append(dialog);
  dialog.showModal(); // it gives the focus back when it closes
  void fill();
}

document.addEventListener("keydown", (event) => {
  if (event.key.toLowerCase() !== "k" || !(event.metaKey || event.ctrlKey)) return;
  if (event.shiftKey || event.altKey) return;
  event.preventDefault();
  const dialog = document.querySelector("dialog.goto");
  if (dialog instanceof HTMLDialogElement) dialog.close();
  else openField();
});
document.addEventListener("click", ({ target }) => {
  if (target instanceof Element && target.closest(".keygo")) openField();
});
