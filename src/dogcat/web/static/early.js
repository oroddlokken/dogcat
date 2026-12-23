// Runs before the page is drawn: what is remembered in the browser changes how it looks.
{
  const page = document.documentElement;
  page.classList.toggle("mac", /Mac|iPhone|iPad/.test(navigator.platform)); // the name of the Cmd key
  try {
    if (localStorage.getItem("dcat_one")) page.classList.add("one");
    if (localStorage.getItem("dcat_reclick")) page.classList.add("reclick");
    const width = Number(localStorage.getItem("dcat_width")); // of the list, see keys.js
    if (width >= 260) {
      page.style.setProperty("--list-w", `min(${width}px, 55vw, 100vw - var(--rest))`);
    }
  } catch {
    // Storage can be turned off.
  }
}
