// The menus, the colours, the left column and Esc. Without scripts every tab and row still works as
// a link.

const root = document.documentElement;
/** @type {(selector: string) => HTMLElement | null} */
const $ = (selector) => document.querySelector(selector);
/** @returns {HTMLDetailsElement[]} */
const openMenus = () =>
  [...document.querySelectorAll(".view[open], .span[open]")].filter(
    (x) => x instanceof HTMLDetailsElement,
  );

// Every port on 127.0.0.1 has the same cookies, so their names start with "dcat_".
/** @type {(name: string, value: string) => void} */
const cookie = (name, value) => {
  document.cookie = `dcat_${name}=${value}; path=/; max-age=31536000; samesite=strict`;
};

document.addEventListener("change", ({ target }) => {
  if (!(target instanceof HTMLInputElement) || target.name !== "theme") return;
  cookie("theme", target.value);
  if (target.value) root.dataset.theme = target.value;
  else delete root.dataset.theme;
});

// The left column shows the repos or the filters. The server reads the cookie.
document.addEventListener("click", ({ target }) => {
  const button = target instanceof Element ? target.closest(".halves button") : null;
  if (!(button instanceof HTMLButtonElement)) return;
  cookie("side", button.value);
  $(".rail")?.classList.toggle("filters", button.value === "filters");
  for (const x of document.querySelectorAll(".halves button"))
    x.setAttribute("aria-pressed", String(x === button));
});

/**
 * Shows the checkboxes of Choose repos in place of the repos.
 * @param {boolean} show
 */
function choosing(show) {
  root.classList.toggle("choosing", show);
  const next = [...document.querySelectorAll(show ? ".choose input" : ".pick")];
  const target = next.find((x) => x.checkVisibility());
  if (target instanceof HTMLElement) target.focus();
}

document.addEventListener("click", ({ target }) => {
  const button = target instanceof Element ? target.closest(".pick, .done") : null;
  if (button) choosing(button.matches(".pick"));
});

// On narrow windows the repo column slides in over the list.
/** @param {boolean} show */
function drawer(show) {
  root.classList.toggle("railed", show);
  if (!show) root.classList.remove("choosing");
  $(".drawer")?.setAttribute("aria-expanded", String(show));
  if (show) ($('.rail a[aria-current="page"]') ?? $(".rail a"))?.focus();
}

document.addEventListener("click", ({ target }) => {
  if (!(target instanceof Element)) return;
  for (const menu of openMenus()) if (!menu.contains(target)) menu.open = false;
  const shown = root.classList.contains("railed");
  if (target.closest(".drawer")) drawer(!shown);
  else if (shown && !target.closest(".rail")) drawer(false);
});

// Esc does one thing at a time. The last step, the issue on the board, is in board.js.
document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape" || $("dialog[open]")) return;
  const menus = openMenus();
  for (const menu of menus) {
    menu.open = false;
    menu.querySelector("summary")?.focus();
  }
  if (menus.length) return;
  const field = document.activeElement;
  if (field instanceof HTMLInputElement && !/radio|checkbox/.test(field.type)) {
    event.preventDefault(); // the browser would clear a search field
    field.blur();
    $(".mid .it[aria-current]")?.focus({ preventScroll: true });
  } else if (root.classList.contains("choosing")) {
    choosing(false);
  } else if (root.classList.contains("railed")) {
    drawer(false);
    $(".drawer")?.focus();
  }
});
