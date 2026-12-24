// Changing the open issue: its title, the menus for status, priority and type, and the close reason.

import { say } from "./issue.js";
import { refresh } from "./live.js";

/** A write waits up to 30 seconds for another process to finish its own. */
const TIMEOUT = 40_000;
/** Long enough to read why a change was refused. */
const ERROR_SHOWN = 8000;

/** @param {Element | null | undefined} element */
const menuOf = (element) => {
  const menu = element?.closest(".ed");
  return menu instanceof HTMLDetailsElement ? menu : null;
};

/**
 * Sends one change. After a refusal the reason is shown, and the page has what is saved.
 * @param {HTMLElement} from The menu or form, which is marked as busy meanwhile.
 * @param {{ field: string, value: string | number, reason?: string }} change
 * @returns {Promise<boolean>} Whether it is saved.
 */
async function send(from, change) {
  const address = from.closest(".read")?.getAttribute("data-url");
  if (!address || from.hasAttribute("aria-busy")) return false;
  from.setAttribute("aria-busy", "true");
  let problem = "";
  try {
    const answer = await fetch(address.replace(/^\/i\//, "/edit/"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(change),
      signal: AbortSignal.timeout(TIMEOUT),
    });
    if (!answer.ok) {
      const { error } = await answer.json().catch(() => ({}));
      problem = error ?? `Not saved: status ${answer.status}`;
    }
  } catch {
    problem = "dcat web does not answer, so the change may not be saved";
  }
  from.removeAttribute("aria-busy");
  if (problem) say(problem, ERROR_SHOWN);
  return !problem;
}

/**
 * The page gets the new issue from the server, like after a change by another process. When this
 * fails or is not finished, live.js does it again within a second.
 */
const update = () => refresh().catch(() => false);

/**
 * Saves a choice in a menu. After a refusal the menu stays open, with a reason that was written.
 * @param {HTMLDetailsElement} menu
 * @param {Parameters<typeof send>[1]} change
 */
async function save(menu, change) {
  if (!(await send(menu, change))) return;
  const focused = menu.contains(document.activeElement) || document.activeElement === document.body;
  menu.open = false;
  if (focused) menu.querySelector("summary")?.focus({ preventScroll: true });
  await update();
}

document.addEventListener("click", ({ target }) => {
  const button = target instanceof Element ? target.closest(".ed button") : null;
  const menu = menuOf(button);
  if (!menu || !(button instanceof HTMLButtonElement)) return;
  if (button.matches(".pick-ed")) {
    const { name: field, value } = button;
    if (button.getAttribute("aria-pressed") === "true") {
      menu.open = false;
      menu.querySelector("summary")?.focus({ preventScroll: true });
    } else {
      void save(menu, { field, value: field === "priority" ? Number(value) : value });
    }
  } else if (button.matches(".ask")) {
    const shown = menu.querySelector(".reason")?.classList.toggle("on") ?? false;
    button.setAttribute("aria-expanded", String(shown));
    if (shown) menu.querySelector("input")?.focus();
  }
});

document.addEventListener("submit", (event) => {
  const menu = event.target instanceof Element ? menuOf(event.target) : null;
  if (!menu) return;
  event.preventDefault();
  const reason = menu.querySelector("input")?.value ?? "";
  void save(menu, { field: "status", value: "closed", reason });
});

// A menu that is closed forgets a reason that was not sent.
document.addEventListener(
  "toggle",
  ({ target }) => {
    const menu = target instanceof HTMLDetailsElement && target.matches(".ed") ? target : null;
    if (!menu || menu.open) return;
    menu.querySelector(".reason")?.classList.remove("on");
    menu.querySelector(".ask")?.setAttribute("aria-expanded", "false");
    const field = menu.querySelector("input");
    if (field) field.value = "";
  },
  true,
);

// The title. The form is always on the page, and has the class "on" while it is shown.

/** The form of the open issue, with its text field and the title it is for. */
function titleForm() {
  const form = document.querySelector(".read > .title-ed");
  const field = form?.querySelector("textarea");
  const title = document.querySelector(".read > h1");
  return form instanceof HTMLElement && field && title ? { form, field, title } : null;
}

/** Makes the field as high as its text. */
function fit() {
  const field = titleForm()?.field;
  if (!field) return;
  field.style.height = "auto";
  const borders = field.offsetHeight - field.clientHeight;
  field.style.height = `${field.scrollHeight + borders}px`;
}

function openTitle() {
  const found = titleForm();
  if (!found) return;
  const { form, field, title } = found;
  field.value = title.textContent ?? "";
  form.classList.add("on");
  fit();
  field.focus();
  field.setSelectionRange(field.value.length, field.value.length);
}

/** Hides the form. The button has the focus then, so that the keyboard can go on from the title. */
function closeTitle() {
  titleForm()?.form.classList.remove("on");
  const button = document.querySelector(".read > .retitle");
  if (button instanceof HTMLElement) button.focus({ preventScroll: true });
}

async function saveTitle() {
  const found = titleForm();
  if (!found) return;
  const { form, field, title } = found;
  if (field.value !== title.textContent) {
    if (!(await send(form, { field: "title", value: field.value }))) return;
    await update();
    if (!form.isConnected) return; // another issue was opened meanwhile
  }
  closeTitle();
}

document.addEventListener("click", ({ target }) => {
  if (!(target instanceof Element)) return;
  // Selecting a part of the title ends with a click too.
  const onTitle = target.closest(".read > h1") && getSelection()?.isCollapsed !== false;
  if (onTitle || target.closest(".retitle")) openTitle();
  else if (target.closest(".title-ed .undo")) closeTitle();
});
document.addEventListener("submit", (event) => {
  if (!(event.target instanceof Element) || !event.target.matches(".title-ed")) return;
  event.preventDefault();
  void saveTitle();
});
document.addEventListener("input", ({ target }) => {
  if (target instanceof Element && target.matches(".title-ed textarea")) fit();
});
document.addEventListener("keydown", (event) => {
  if (!(event.target instanceof Element) || !event.target.matches(".title-ed textarea")) return;
  // Enter also ends a word that is written with an input method, such as Japanese.
  if (event.key === "Enter" && !event.isComposing) {
    event.preventDefault();
    void saveTitle();
  } else if (event.key === "Escape") closeTitle();
});
