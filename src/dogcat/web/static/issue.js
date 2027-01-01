// The open issue: copying its ID, and folding the comments and reversing their order.

/** @type {number | undefined} */
let hide;

/**
 * Shows a short message, which screen readers read too.
 * @param {string} text
 * @param {number} [time] How long it is shown, in milliseconds.
 */
export function say(text, time = 1800) {
  let message = document.querySelector(".said");
  if (!message) {
    message = document.createElement("p");
    message.className = "said";
    message.setAttribute("role", "status");
    document.body.append(message);
  }
  message.textContent = text;
  message.classList.add("on");
  clearTimeout(hide);
  hide = setTimeout(() => message.classList.remove("on"), time);
}

/**
 * @param {string} text
 * @returns {Promise<boolean>}
 */
async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    // The clipboard needs https or localhost. On another address a selected field is copied.
    const field = document.createElement("textarea");
    field.value = text;
    field.className = "vh";
    document.body.append(field);
    field.select();
    const done = document.execCommand("copy");
    field.remove();
    return done;
  }
}

/** Gives each button the name of what it does next. */
function nameFolds() {
  for (const button of document.querySelectorAll(".read .more")) {
    const open = button.previousElementSibling?.classList.contains("all");
    button.textContent = open ? "Show less" : "Show all";
  }
  const every = document.querySelector(".read .every");
  const folded = document.querySelector(".read .cut:not(.all)");
  if (every) every.textContent = folded ? "Show all" : "Show less";
}

document.addEventListener("dcat:replaced", nameFolds);

/** @param {Element} button */
function turnComments(button) {
  const order = button.getAttribute("value");
  if (button.getAttribute("aria-pressed") === "true") return;
  document.cookie = `dcat_order=${order}; path=/; max-age=31536000; samesite=strict`;
  for (const other of button.parentElement?.children ?? []) {
    other.setAttribute("aria-pressed", String(other === button));
  }
  const comments = document.querySelector(".read .cms");
  comments?.append(...[...comments.children].reverse());
}

document.addEventListener("click", async ({ target }) => {
  const button = target instanceof Element ? target.closest(".read button") : null;
  if (!(button instanceof HTMLElement)) return;
  if (button.matches(".id")) {
    const id = button.getAttribute("value") ?? "";
    const done = await copy(id);
    button.focus({ preventScroll: true });
    say(done ? `Copied ${id}` : "The ID could not be copied");
  } else if (button.matches(".more")) {
    button.previousElementSibling?.classList.toggle("all");
    nameFolds();
  } else if (button.matches(".every")) {
    const open = button.textContent === "Show all";
    for (const text of document.querySelectorAll(".read .cut")) {
      text.classList.toggle("all", open);
    }
    nameFolds();
  } else if (button.matches(".ord button")) {
    turnComments(button);
  }
});
