"""Show variants of a ``dcat web`` page in numbered panels, to choose a design by eye.

Each panel is the real page from a running ``dcat web``, passed on by a proxy on a port
of its own, with the CSS or JavaScript of one variant added. The first panel, current,
is the page without a variant. docs/comparing-designs.md has the method.

    just web-compare scratch/compare/row-density --page /ready
"""

from __future__ import annotations

import argparse
import http.client
import re
import sys
import threading
from dataclasses import dataclass
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qs, urlsplit

from dogcat.web.address import (
    DEFAULT_HOST,
    DEFAULT_PORT,
    REFUSED_HOST,
    exposure_warning,
    format_url,
    is_trusted,
    trusted_hosts,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

DEFAULT_UPSTREAM = format_url(DEFAULT_HOST, DEFAULT_PORT)
DEFAULT_COMPARE_PORT = 48060
# The number keys switch panels, so there is no key for a tenth one.
MAX_PANELS = 9
# One for each layout of dcat web: with the left column, with it as a drawer, a phone.
CHECK_WIDTHS = (1440, 900, 390)
PREFIX = "/__compare/"
JAVASCRIPT = "text/javascript"

# Added to every page. It passes the number keys on to the index page, which has the
# panels, and reports where each part of the page is scrolled to, because dcat web
# scrolls inside its panes and not the window.
HELPER = """\
if (window.parent !== window) {
  const tell = (message) => parent.postMessage(message, "*");
  addEventListener("keydown", (event) => {
    const target = event.target;
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    if (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName))
      return;
    if (!/^[1-9]$/.test(event.key)) return;
    event.preventDefault();
    tell({ compare: "key", key: event.key });
  }, true);
  const page = document.scrollingElement;
  const selector = (element) => "." + CSS.escape(element.classList[0]);
  addEventListener("scroll", ({ target }) => {
    const element = target === document ? page : target;
    if (element !== page && !element.classList.length) return;
    const name = element === page ? "" : selector(element);
    const at = name ? [...document.querySelectorAll(name)].indexOf(element) : 0;
    const { scrollLeft: x, scrollTop: y } = element;
    tell({ compare: "scroll", name, at, x, y });
  }, { capture: true, passive: true });
  addEventListener("message", ({ data, source }) => {
    if (source !== parent || data?.compare !== "scrollTo") return;
    for (const { name, at, x, y } of data.places) {
      const element = name ? document.querySelectorAll(name)[at] : page;
      element?.scrollTo({ left: x, top: y, behavior: "instant" });
    }
  });
  tell({ compare: "loaded" });
}
"""

INDEX_SCRIPT = """\
const frames = [...document.querySelectorAll("iframe")];
const buttons = [...document.querySelectorAll("button[data-n]")];
const note = document.querySelector("#note");
let shown = "1";
let places = new Map();
const frameOf = (n) => frames.find((frame) => frame.dataset.n === n);

function show(n) {
  const frame = frameOf(n);
  if (!frame) return;
  shown = n;
  for (const x of frames) x.classList.toggle("shown", x === frame);
  for (const x of buttons) x.setAttribute("aria-pressed", String(x.dataset.n === n));
  frame.contentWindow.postMessage(
    { compare: "scrollTo", places: [...places.values()] }, "*");
  const link = document.createElement("a");
  link.href = frame.src;
  link.target = "_blank";
  link.textContent = "open alone";
  note.replaceChildren(frame.dataset.note, " ", link);
  frame.focus();
}

for (const x of buttons) x.addEventListener("click", () => show(x.dataset.n));
addEventListener("keydown", (event) => {
  if (event.metaKey || event.ctrlKey || event.altKey) return;
  if (event.target.tagName !== "INPUT" && /^[1-9]$/.test(event.key)) show(event.key);
});
addEventListener("message", ({ data, source }) => {
  const from = frames.find((frame) => frame.contentWindow === source);
  if (!from) return;
  if (data.compare === "key") show(data.key);
  if (from.dataset.n !== shown) return;
  if (data.compare === "loaded") places = new Map();
  if (data.compare === "scroll") places.set(`${data.name} ${data.at}`, data);
});
show("1");
"""

INDEX_STYLE = """\
:root { color-scheme: light dark; font: 14px system-ui, sans-serif; }
html, body { height: 100%; margin: 0; }
body { display: flex; flex-direction: column; gap: 6px; box-sizing: border-box;
  padding: 8px; }
header { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
form { display: flex; gap: 6px; margin-left: auto; }
input { font: inherit; }
button { padding: 3px 10px; border: 1px solid GrayText; border-radius: 6px;
  background: Canvas; color: CanvasText; font: inherit; cursor: pointer; }
button[aria-pressed="true"] { border-color: Highlight; background: Highlight;
  color: HighlightText; }
kbd { font: 12px ui-monospace, monospace; }
main { position: relative; flex: 1; }
iframe { position: absolute; inset: 0; box-sizing: border-box; width: 100%;
  height: 100%; border: 1px solid GrayText; visibility: hidden; }
iframe.shown { visibility: visible; }
"""

# Not passed on: headers of one connection, and those that send() writes itself.
_DROPPED_HEADERS = {"connection", "content-length", "date", "server"}
_COMMENT = re.compile(r"\s*(?:/\*(?P<block>.*?)\*/|//(?P<line>[^\n]*))", re.DOTALL)


@dataclass(frozen=True)
class Variant:
    """The files that are added to the pages of a panel."""

    name: str
    css: Path | None = None
    js: Path | None = None

    @property
    def note(self) -> str:
        """The first line of the comment that starts the CSS or else the JS file."""
        for path in filter(None, (self.css, self.js)):
            match = _COMMENT.match(path.read_text(encoding="utf-8"))
            text = (match["block"] or match["line"] or "").strip() if match else ""
            if text:
                return text.splitlines()[0].strip()
        return ""


def find_variants(folder: Path) -> list[Variant]:
    """Return current, and then one variant per file name in the folder, sorted."""
    files = [x for x in folder.iterdir() if x.is_file() and x.suffix in {".css", ".js"}]
    found = [
        _variant(folder, name)
        for name in sorted({x.stem for x in files} - {"baseline"})
    ]
    return [Variant("current"), *found]


def _variant(folder: Path, name: str) -> Variant:
    css, js = folder / f"{name}.css", folder / f"{name}.js"
    return Variant(name, css if css.is_file() else None, js if js.is_file() else None)


def add_files(html: str, *, baseline: Variant, variant: Variant) -> str:
    """Add the helper, the baseline and the variant to a page, in that order."""
    styles = ""
    scripts = f'<script type="module" src="{PREFIX}helper.js"></script>'
    for kind, files in (("baseline", baseline), ("variant", variant)):
        if files.css:
            styles += f'<link rel="stylesheet" href="{PREFIX}{kind}.css">'
        if files.js:
            scripts += f'<script type="module" src="{PREFIX}{kind}.js"></script>'
    html = html.replace("</head>", f"{styles}</head>", 1)
    return html.replace("</body>", f"{scripts}</body>", 1)


def allow_frames(policy: str, port: int) -> str:
    """Return the Content-Security-Policy with the index page allowed to frame it.

    The rest of the policy stays, so a variant can only do what dcat web can do.
    """
    rules = [x.strip() for x in policy.split(";")]
    kept = [x for x in rules if x and not x.startswith("frame-ancestors")]
    return "; ".join([*kept, f"frame-ancestors http://*:{port}"])


def render_index(variants: Sequence[Variant], host: str, port: int, page: str) -> str:
    """Return the page with every panel in a frame, of which one is shown."""
    buttons = frames = ""
    for number, variant in enumerate(variants, 1):
        name = escape(variant.name)
        note = escape(variant.note or ("the page as it is" if number == 1 else ""))
        url = escape(format_url(host, port + number) + page)
        buttons += f'<button type="button" data-n="{number}"><kbd>{number}</kbd> {name}'
        buttons += "</button>"
        frames += f'<iframe data-n="{number}" data-note="{note}" src="{url}"'
        frames += f' title="{name}"></iframe>'
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:,">
<title>Compare {escape(page)}</title><style>{INDEX_STYLE}</style></head><body>
<header>{buttons}<form><label for="page">Page</label>
<input id="page" name="page" value="{escape(page)}"><button>Show</button></form>
</header>
<div id="note" aria-live="polite"></div><main>{frames}</main>
<script>{INDEX_SCRIPT}</script></body></html>"""


class _Server(ThreadingHTTPServer):
    # With the default of 5, connections are reset when the panels load all their
    # scripts at once.
    request_queue_size = 128
    daemon_threads = True


class _Handler(BaseHTTPRequestHandler):
    """Answers GET and HEAD, and only for the Host headers that dcat web allows."""

    hosts: Sequence[str] | None

    def do_GET(self) -> None:
        # The proxy sends dcat web a Host header that it trusts, so the check against
        # DNS rebinding has to be here.
        if is_trusted(self.headers.get("Host", ""), self.hosts):
            self.answer()
        else:
            self.send(400, f"{REFUSED_HOST}\n".encode(), "text/plain")

    do_HEAD = do_GET  # noqa: N815

    def answer(self) -> None:
        raise NotImplementedError

    def send(
        self,
        status: int,
        body: bytes,
        kind: str = "",
        headers: Sequence[tuple[str, str]] = (),
    ) -> None:
        self.send_response(status)
        for name, value in headers:
            self.send_header(name, value)
        if kind:
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        """Print nothing: every open panel asks for the version each second."""


def index_handler(
    variants: Sequence[Variant], port: int, page: str, hosts: Sequence[str] | None
) -> type[_Handler]:
    """Return the handler of the index page."""

    class Index(_Handler):
        def answer(self) -> None:
            url = urlsplit(self.path)
            if url.path != "/":
                self.send(404, b"not found\n", "text/plain")
                return
            chosen = _with_slash(parse_qs(url.query).get("page", [page])[0])
            # The panels are opened with the host name that the browser used here.
            host = urlsplit(f"//{self.headers.get('Host', '')}").hostname or ""
            html = render_index(variants, host, port, chosen)
            self.send(200, html.encode(), "text/html")

    Index.hosts = hosts
    return Index


def panel_handler(
    upstream: str,
    baseline: Variant,
    variant: Variant,
    port: int,
    hosts: Sequence[str] | None,
) -> type[_Handler]:
    """Return the handler of a panel, which passes requests on to dcat web."""
    address = urlsplit(upstream).netloc
    files = {
        "baseline.css": (baseline.css, "text/css"),
        "baseline.js": (baseline.js, JAVASCRIPT),
        "variant.css": (variant.css, "text/css"),
        "variant.js": (variant.js, JAVASCRIPT),
    }

    class Panel(_Handler):
        def answer(self) -> None:
            path = urlsplit(self.path).path
            if path == f"{PREFIX}helper.js":
                self.send(200, HELPER.encode(), JAVASCRIPT)
            elif path.startswith(PREFIX):
                file, kind = files.get(path[len(PREFIX) :], (None, ""))
                # Read for each request, so a change is shown after a reload.
                if file and file.is_file():
                    self.send(200, file.read_bytes(), kind)
                else:
                    self.send(404, b"not found\n", "text/plain")
            else:
                self.pass_on()

        def pass_on(self) -> None:
            wanted = {
                name: value
                for name in ("Accept", "Cookie", "If-None-Match", "If-Modified-Since")
                if (value := self.headers.get(name))
            }
            connection = http.client.HTTPConnection(address, timeout=60)
            try:
                connection.request(self.command, self.path, headers=wanted)
                response = connection.getresponse()
                body = response.read()
            except (OSError, http.client.HTTPException) as exc:
                text = f"{upstream} does not answer: {exc}\nStart it with: just web\n"
                self.send(502, text.encode(), "text/plain")
                return
            finally:
                connection.close()
            headers: list[tuple[str, str]] = []
            for name, value in response.getheaders():
                if name.lower() == "content-security-policy":
                    headers.append((name, allow_frames(value, port)))
                elif name.lower() == "location":
                    headers.append((name, value.removeprefix(upstream)))
                elif name.lower() not in _DROPPED_HEADERS:
                    headers.append((name, value))
            if response.headers.get_content_type() == "text/html":
                html = body.decode("utf-8")
                body = add_files(html, baseline=baseline, variant=variant).encode()
            self.send(response.status, body, headers=headers)

    Panel.hosts = hosts
    return Panel


def make_servers(
    folder: Path,
    *,
    upstream: str = DEFAULT_UPSTREAM,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_COMPARE_PORT,
    page: str = "/",
    allowed: Sequence[str] = (),
) -> tuple[list[ThreadingHTTPServer], list[Variant]]:
    """Listen on ``port`` for the index page, and on the ports after it for the panels.

    Raises:
        OSError: When one of the ports is in use. None of them is then listened on.
    """
    variants = find_variants(folder)
    baseline = _variant(folder, "baseline")
    hosts = trusted_hosts(host, allowed)
    handlers = [index_handler(variants, port, page, hosts)]
    handlers += [panel_handler(upstream, baseline, x, port, hosts) for x in variants]
    servers: list[ThreadingHTTPServer] = []
    try:
        for number, handler in enumerate(handlers):
            servers.append(_Server((host, port + number), handler))
    except OSError:
        for server in servers:
            server.server_close()
        raise
    return servers, variants


def check(
    address: str, variants: Sequence[Variant], screenshots: Path
) -> tuple[list[str], list[Path]]:
    """Show every panel on the index page at each width.

    The panels are opened in their frames and not alone, because a page that works alone
    can still be blocked in a frame.

    Returns:
        The problems, and the screenshots of the panels.
    """
    from playwright.sync_api import sync_playwright

    problems: dict[str, None] = {}  # a dict and not a set, to keep the order
    saved: list[Path] = []
    screenshots.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for width in CHECK_WIDTHS:
            # The index page has 8 pixels on each side of the frame.
            page = browser.new_page(viewport={"width": width + 16, "height": 900})
            page.on("pageerror", lambda error: problems.setdefault(f"script: {error}"))
            page.on(
                "console",
                lambda message: (
                    problems.setdefault(
                        f"console: {message.text} ({message.location['url']})"
                    )
                    if message.type == "error"
                    else None
                ),
            )
            page.goto(address)
            for number, variant in enumerate(variants, 1):
                where = f"{variant.name} at {width} px"
                page.click(f'button[data-n="{number}"]')
                element = page.locator("iframe.shown").element_handle()
                frame = element.content_frame()
                if not frame or not frame.query_selector(f'script[src^="{PREFIX}"]'):
                    problems.setdefault(f"{where}: the page is not shown")
                    continue
                if frame.evaluate(
                    "document.documentElement.scrollWidth > innerWidth + 1"
                ):
                    problems.setdefault(f"{where}: the page scrolls sideways")
                path = screenshots / f"{variant.name}-{width}.png"
                element.screenshot(path=path)
                saved.append(path)
            page.close()
        browser.close()
    return list(problems), saved


def _with_slash(page: str) -> str:
    return "/" + page.lstrip("/")


def _parse(arguments: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="just web-compare",
        description="Show variants of a page of a running dcat web in numbered panels.",
    )
    parser.add_argument("folder", type=Path, help="has NAME.css and NAME.js files")
    parser.add_argument("--page", default="/", help="the page to show (default: /)")
    parser.add_argument(
        "--upstream",
        default=DEFAULT_UPSTREAM,
        help=f"the address of dcat web (default: {DEFAULT_UPSTREAM})",
    )
    parser.add_argument("--host", default=DEFAULT_HOST, help="the address to listen on")
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_COMPARE_PORT,
        help=f"the panels use the ports after it (default: {DEFAULT_COMPARE_PORT})",
    )
    parser.add_argument(
        "--allow-host",
        action="append",
        default=[],
        help="also answer requests for this host name; can be repeated",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="open every panel in a browser, save screenshots and report problems",
    )
    chosen = parser.parse_args(arguments)
    chosen.upstream = chosen.upstream.rstrip("/")
    if not chosen.folder.is_dir():
        parser.error(f"{chosen.folder} is not a folder")
    if not str(chosen.upstream).startswith("http://"):
        parser.error("--upstream does not start with http://")
    count = len(find_variants(chosen.folder))
    if count == 1:
        parser.error(f"{chosen.folder} has no variants, only .css and .js files count")
    if count > MAX_PANELS:
        parser.error(f"{count - 1} variants, but there is room for {MAX_PANELS - 1}")
    return chosen


def main(arguments: Sequence[str] | None = None) -> int:
    """Run the servers until Ctrl+C, or until the check is done with ``--check``."""
    chosen = _parse(arguments)
    try:
        servers, variants = make_servers(
            chosen.folder,
            upstream=chosen.upstream,
            host=chosen.host,
            port=chosen.port,
            page=_with_slash(chosen.page),
            allowed=chosen.allow_host,
        )
    except OSError as exc:
        last = chosen.port + len(find_variants(chosen.folder))
        print(
            f"Error: cannot listen on {chosen.host}, ports {chosen.port} to {last}:"
            f" {exc.strerror}. Use --port to choose others.",
            file=sys.stderr,
        )
        return 1
    if warning := exposure_warning(chosen.host):
        print(f"Warning: {warning}", file=sys.stderr)
    for server in servers:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    address = format_url(chosen.host, chosen.port)
    try:
        if chosen.check:
            problems, saved = check(address, variants, chosen.folder / "check")
            print("\n".join([*map(str, saved), *(f"Problem: {x}" for x in problems)]))
            return 1 if problems else 0
        for number, variant in enumerate(variants, 1):
            print(f"{number} {variant.name}: {variant.note or 'the page as it is'}")
        print(address, flush=True)
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        for server in servers:
            server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
