#!/usr/bin/env python3

"""Show variants of a page one at a time, with the 1-9 keys to switch panels, to choose between designs by eye.

Each variant is the real page from a running server, served through a reverse
proxy on its own port. The first panel, current, is the page without a variant.
Files in FOLDER that share a name are one variant:

  <name>.css   a stylesheet, added after the page's own
  <name>.js    a module script, added at the end of the body
  <name>.toml  optional keys: caption, upstream (another server for this panel)
               and a [query] table (parameters added to every page request)

The caption is the one in the TOML file, or else the first comment in the CSS or
JS file. Reload the index page to see edited, added and removed files.

Example: a folder with B-dense.css, for the page /list of an app on port 5000:

  python3 compare_pages.py /tmp/list-variants --page /list --upstream http://127.0.0.1:5000

--check opens every panel in Chromium instead, saves screenshots and reports
problems. It needs Playwright; everything else needs only Python 3.11 or newer.
"""

from __future__ import annotations

import argparse
import importlib.metadata
import ipaddress
import json
import re
import sys
import threading
import tomllib
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import parse_qs, parse_qsl, urlencode, urlsplit

if TYPE_CHECKING:
    from collections.abc import Collection, Mapping

DEFAULT_UPSTREAM = "http://127.0.0.1:8765"
DEFAULT_PORT = 8766
DEFAULT_HOST = "127.0.0.1"
# The widths with a button in the index, in CSS pixels: a phone and a tablet.
WIDTHS = (390, 820)
# The widths --check uses without --width: a phone, a tablet and a desktop window.
CHECK_WIDTHS = (390, 820, 1440)
CSS_PATH = "/__variant.css"
JS_PATH = "/__variant.js"
BASELINE_CSS_PATH = "/__baseline.css"
BASELINE_JS_PATH = "/__baseline.js"
HELPER_PATH = "/__helper.js"

# Added to every proxied page as a file, because a Content-Security-Policy with
# `script-src 'self'` blocks an inline script. It forwards the digit keys to the index
# page (so they switch panels even while a panel has focus), reports the position of
# each part of the page that is scrolled, the window or an element, and scrolls them to
# the positions the index sends when a panel is shown.
HELPER = """(() => {
if (window.parent === window) return;
addEventListener("keydown", (e) => {
  const t = e.target;
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
  if (/^[1-9]$/.test(e.key)) { e.preventDefault(); parent.postMessage({compare: "key", key: e.key}, "*"); }
}, true);
const page = document.scrollingElement;
const selector = (el) => el.id ? "#" + CSS.escape(el.id)
  : el.classList.length ? "." + CSS.escape(el.classList[0]) : el.localName;
addEventListener("scroll", ({target}) => {
  const el = target === document ? page : target;
  const name = el === page ? "" : selector(el);
  const at = name ? [...document.querySelectorAll(name)].indexOf(el) : 0;
  parent.postMessage({compare: "scroll", name, at, x: el.scrollLeft, y: el.scrollTop}, "*");
}, {capture: true, passive: true});
addEventListener("message", ({data, source}) => {
  if (source !== parent || !data || data.compare !== "scrollTo") return;
  for (const {name, at, x, y} of data.places) {
    const el = name ? document.querySelectorAll(name)[at] : page;
    if (el) el.scrollTo({left: x, top: y, behavior: "instant"});
  }
});
parent.postMessage({compare: "loaded"}, "*");
})();
"""

# Hop-by-hop headers, `Content-Length`, which this proxy recomputes after rewriting a
# body, and `Content-Encoding`, which it drops because it requests `identity`.
_DROPPED_HEADERS = {
    "connection",
    "content-encoding",
    "content-length",
    "keep-alive",
    "transfer-encoding",
}
# Dropped from responses only. It has no value that allows a frame on another port;
# `allow_index_frame` writes the `frame-ancestors` that replaces it.
_FRAME_OPTIONS = "x-frame-options"
_COMMENT = re.compile(r"\A\s*(?:/\*(?P<block>.*?)\*/|//(?P<line>[^\n]*))", re.DOTALL)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Pass redirects on to the browser, so /wire becomes /wire/ there and relative links resolve."""

    def redirect_request(self, *args: object) -> None:  # pyright: ignore[reportIncompatibleMethodOverride]
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


class VariantError(Exception):
    """A variant's TOML file is invalid; the message names the file."""


class PortError(Exception):
    """A server cannot listen on its port; the message names the port."""


@dataclass(frozen=True)
class Variant:
    """One panel: a name, the override files injected into its pages, and the settings from its TOML file."""

    name: str
    css: Path | None = None
    js: Path | None = None
    caption: str = ""
    query: tuple[tuple[str, str], ...] = ()
    upstream: str | None = None

    @property
    def note(self) -> str:
        """The caption, or else the first line of the override's leading comment, CSS before JS."""
        if self.caption:
            return self.caption
        for path in (self.css, self.js):
            if path is None:
                continue
            try:
                source = path.read_text(encoding="utf-8")
            except FileNotFoundError:  # removed after the folder was read
                continue
            match = _COMMENT.match(source)
            if match:
                text = (match.group("block") or match.group("line") or "").strip()
                if text:
                    return text.splitlines()[0].strip()
        return ""


def _query_values(path: Path, name: str, value: object) -> list[tuple[str, str]]:
    """The parameters for one key of the `query` table; a list repeats the parameter."""
    pairs: list[tuple[str, str]] = []
    for item in value if isinstance(value, list) else [value]:
        if isinstance(item, bool):
            pairs.append((name, "true" if item else "false"))
        elif isinstance(item, (str, int, float)):
            pairs.append((name, str(item)))
        else:
            msg = f"{path}: query parameter {name!r} must be a string, a number, a boolean or a list of these"
            raise VariantError(msg)
    return pairs


def _is_http_url(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parts = urlsplit(value)
        _ = parts.port  # raises ValueError for a port that is not a number
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and bool(parts.hostname)


def _read_variant(name: str, files: dict[str, Path]) -> Variant:
    """Build the variant for *files*, by suffix; raise VariantError if its TOML file is invalid."""
    css, js, path = files.get(".css"), files.get(".js"), files.get(".toml")
    if path is None:
        return Variant(name, css, js)
    try:
        settings = tomllib.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:  # invalid TOML or invalid UTF-8
        msg = f"{path}: {error}"
        raise VariantError(msg) from error
    unknown = sorted(settings.keys() - {"caption", "query", "upstream"})
    if unknown:
        msg = f"{path}: unknown key {unknown[0]!r}; the keys are caption, query and upstream"
        raise VariantError(msg)
    caption = settings.get("caption", "")
    if not isinstance(caption, str):
        msg = f"{path}: caption must be a string"
        raise VariantError(msg)
    table = settings.get("query", {})
    if not isinstance(table, dict):
        msg = f"{path}: query must be a table"
        raise VariantError(msg)
    query = [pair for key, value in table.items() for pair in _query_values(path, key, value)]
    upstream = settings.get("upstream")
    if upstream is not None:
        if not _is_http_url(upstream):
            msg = f"{path}: upstream must be an http or https URL, not {upstream!r}"
            raise VariantError(msg)
        upstream = upstream.rstrip("/")
    return Variant(name, css, js, caption, tuple(query), upstream)


def discover_variants(folder: Path) -> list[Variant]:
    """List current, the page without a variant, then one variant per file stem in *folder*, by name."""
    stems: dict[str, dict[str, Path]] = {}
    for path in sorted(folder.iterdir()):
        if path.is_file() and path.suffix in (".css", ".js", ".toml"):
            stems.setdefault(path.stem, {})[path.suffix] = path
    return [Variant("current"), *(_read_variant(stem, files) for stem, files in sorted(stems.items()))]


def is_page_request(method: str, headers: Mapping[str, str]) -> bool:
    """Whether a request is for a page, so the variant's query parameters are added to it.

    A browser sends Sec-Fetch-Dest only to https and loopback addresses, and sends
    "empty" for fetch(). In both cases a page is a request that accepts text/html.
    """
    if method not in ("GET", "HEAD"):
        return False
    destination = headers.get("Sec-Fetch-Dest", "empty").lower()
    if destination in ("document", "iframe", "frame"):
        return True
    return destination == "empty" and "text/html" in headers.get("Accept", "").lower()


def add_query(target: str, query: tuple[tuple[str, str], ...]) -> str:
    """Add *query* to the request target, except the parameters that the target already has."""
    path, _, existing = target.partition("?")
    present = {name for name, _ in parse_qsl(existing, keep_blank_values=True)}
    added = urlencode([(name, value) for name, value in query if name not in present])
    if not added:
        return target
    return f"{path}?{existing}&{added}" if existing else f"{path}?{added}"


def load_baseline(folder: Path) -> Variant:
    """The baseline in *folder*: its baseline.css and baseline.js, either of which may be missing."""
    css, js = folder / "baseline.css", folder / "baseline.js"
    return Variant("baseline", css if css.is_file() else None, js if js.is_file() else None)


def add_helper(html: str) -> str:
    """Add the key and scroll helper at the end of the body."""
    tag = f'<script src="{HELPER_PATH}"></script>'
    return html.replace("</body>", f"{tag}</body>", 1) if "</body>" in html else html + tag


def allow_index_frame(header: str, index_port: int) -> str:
    """Return a Content-Security-Policy header value that lets the index page frame the panel.

    Only `frame-ancestors` changes, so a variant is still limited by the rest of the
    app's policy. The host is a wildcard because the index page can be opened under
    another name than `--host`, such as localhost. A header value can contain several
    policies, separated by commas, and the browser applies all of them.
    """
    policies: list[str] = []
    for policy in header.split(","):
        directives = [directive.strip() for directive in policy.split(";")]
        kept = [d for d in directives if d and d.split()[0].lower() != "frame-ancestors"]
        policies.append("; ".join([*kept, f"frame-ancestors http://*:{index_port}"]))
    return ", ".join(policies)


def inject(html: str, variant: Variant, baseline: Variant | None = None) -> str:
    """Add the baseline, then the variant: stylesheets after every other one, scripts at the end of the body.

    The baseline is added first, so a variant's rules and script are applied after it.
    """
    if baseline is not None:
        html = _add(html, baseline, BASELINE_CSS_PATH, BASELINE_JS_PATH)
    return _add(html, variant, CSS_PATH, JS_PATH)


def _add(html: str, variant: Variant, css_path: str, js_path: str) -> str:
    if variant.css is not None:
        tag = f'<link rel="stylesheet" href="{css_path}">'
        html = html.replace("</head>", f"{tag}</head>", 1) if "</head>" in html else tag + html
    if variant.js is not None:
        tag = f'<script type="module" src="{js_path}"></script>'
        html = html.replace("</body>", f"{tag}</body>", 1) if "</body>" in html else html + tag
    return html


def _frame_width(width: int | None) -> str:
    """The iframe's CSS width for a viewport of *width*: 2px more, for the border on each side."""
    return "100%" if width is None else f"{width + 2}px"


def render_index(  # noqa: PLR0913 (each is a separate part of the page)
    panels: list[tuple[Variant, int]],
    page: str,
    host: str = DEFAULT_HOST,
    width: int | None = None,
    errors: list[str] | None = None,
) -> str:
    """Render the index: every panel, a variant and its port, loaded in its own frame, one shown at a time.

    Keys 1-9 and the numbered buttons switch panels; the panel shown is scrolled to
    the positions of the one before, so the same part of the page stays in view. All
    panels are *width* pixels wide, or as wide as the window if it is None.
    """
    buttons: list[str] = []
    frames: list[str] = []
    notes: dict[str, str] = {}
    urls: dict[str, str] = {}
    for number, (variant, port) in enumerate(panels, start=1):
        url = f"http://{host}:{port}{page}"
        notes[str(number)] = variant.note or ("page without a variant" if number == 1 else "")
        urls[str(number)] = url
        buttons.append(
            f'<button type="button" data-n="{number}"><kbd>{number}</kbd> {escape(variant.name)}</button>'
        )
        frames.append(f'<iframe data-n="{number}" src="{escape(url)}" title="{escape(variant.name)}"></iframe>')
    width_value = "" if width is None else str(width)
    width_buttons = "".join(
        f'<button type="button" data-width="{value}" aria-pressed="{str(value == width_value).lower()}">{label}</button>'
        for value, label in [*((str(w), str(w)) for w in WIDTHS), ("", "Full")]
    )
    alerts = "".join(f'<p role="alert">{escape(error)}</p>' for error in errors or [])
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Compare {escape(page)}</title>
<style>
:root {{ color-scheme: light dark; font: 14px system-ui, sans-serif; }}
html, body {{ height: 100%; margin: 0; }}
body {{ display: flex; flex-direction: column; gap: 6px; box-sizing: border-box; padding: 8px 30px 8px 12px; }}
header {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
header form {{ display: flex; gap: 6px; margin-left: auto; }}
header input {{ font: inherit; }}
#page {{ width: 34ch; }}
#widths {{ display: flex; gap: 6px; align-items: center; margin-left: 12px; }}
#width {{ width: 8ch; }}
[role="alert"] {{ margin: 0; font-weight: bold; }}
header button {{ padding: 3px 10px; border: 1px solid GrayText; border-radius: 6px;
  background: Canvas; color: CanvasText; font: inherit; cursor: pointer; }}
header button[aria-pressed="true"] {{ border-color: Highlight; background: Highlight; color: HighlightText; }}
kbd {{ font: 12px ui-monospace, monospace; opacity: 0.8; }}
#note {{ min-height: 1.3em; opacity: 0.85; }}
#note a {{ margin-left: 8px; }}
main {{ position: relative; flex: 1; overflow-x: auto; overflow-y: hidden; }}
iframe {{ position: absolute; inset: 0; margin-inline: auto; box-sizing: border-box;
  width: var(--frame-width); height: 100%; border: 1px solid GrayText; visibility: hidden; }}
iframe.shown {{ visibility: visible; }}
</style></head><body>
<header>{"".join(buttons)}
<div id="widths" role="group" aria-label="Panel width">{width_buttons}
<label for="width">Width</label><input id="width" name="width" form="load" type="number" min="1" step="1"
  placeholder="full" value="{width_value}"></div>
<form id="load"><label for="page">Page</label><input id="page" name="page" value="{escape(page)}"><button>Show</button></form>
</header>
{alerts}
<div id="note" aria-live="polite"></div>
<main style="--frame-width: {_frame_width(width)}">{"".join(frames)}</main>
<script>
const NOTES = {_json_for_script(notes)};
const URLS = {_json_for_script(urls)};
const frames = [...document.querySelectorAll("iframe")];
const buttons = [...document.querySelectorAll("header button[data-n]")];
let shown = "1";
// The scroll positions of the shown panel, by element.
let places = new Map();
function show(n) {{
  if (!(n in URLS)) return;
  shown = n;
  for (const f of frames) f.classList.toggle("shown", f.dataset.n === n);
  for (const b of buttons) b.setAttribute("aria-pressed", String(b.dataset.n === n));
  const frame = frames.find((f) => f.dataset.n === n);
  frame.contentWindow.postMessage({{compare: "scrollTo", places: [...places.values()]}}, "*");
  const note = document.getElementById("note");
  note.textContent = NOTES[n];
  const link = document.createElement("a");
  link.href = URLS[n];
  link.target = "_blank";
  link.textContent = "open alone";
  note.append(link);
  frame.focus();
}}
for (const b of buttons) b.addEventListener("click", () => show(b.dataset.n));
const widthField = document.getElementById("width");
const widthButtons = [...document.querySelectorAll("button[data-width]")];
// The width is also written to the URL, so a reload keeps it.
function applyWidth() {{
  if (!widthField.reportValidity()) return;
  const value = widthField.value;
  document.querySelector("main").style.setProperty("--frame-width", value ? `${{Number(value) + 2}}px` : "100%");
  for (const b of widthButtons) b.setAttribute("aria-pressed", String(b.dataset.width === value));
  const url = new URL(location.href);
  url.searchParams.set("width", value);
  history.replaceState(null, "", url);
}}
for (const b of widthButtons) b.addEventListener("click", () => {{ widthField.value = b.dataset.width; applyWidth(); }});
widthField.addEventListener("change", applyWidth);
// Enter would submit the form, which loads every panel again.
widthField.addEventListener("keydown", (e) => {{
  if (e.key === "Enter") {{ e.preventDefault(); applyWidth(); }}
}});
addEventListener("keydown", (e) => {{
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.target.tagName !== "INPUT" && /^[1-9]$/.test(e.key)) show(e.key);
}});
addEventListener("message", (e) => {{
  const data = e.data || {{}};
  if (data.compare === "key") show(data.key);
  const from = frames.find((f) => f.contentWindow === e.source);
  if (!from || from.dataset.n !== shown) return;
  if (data.compare === "loaded") places = new Map();
  if (data.compare === "scroll") places.set(`${{data.name}} ${{data.at}}`, data);
}});
show("1");
</script>
</body></html>"""


def _json_for_script(value: dict[str, str]) -> str:
    """*value* as JSON that is safe inside a <script> element."""
    return json.dumps(value).replace("<", "\\u003c")


def _normalise_page(value: str) -> str:
    return value if value.startswith("/") else "/" + value


def _requested_width(query: dict[str, list[str]], default: int | None) -> int | None:
    """The width in the index URL: empty is the full width; missing or not a positive number is *default*."""
    value = query.get("width", [None])[0]
    if value is None:
        return default
    if value == "":
        return None
    try:
        return _positive_int(value)
    except ValueError:
        return default


def _positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        msg = f"{value} is less than 1"
        raise ValueError(msg)
    return number


def _host_name(header: str) -> str:
    """The name in a Host header, in lower case and without the port, or "" if it is invalid."""
    try:
        return urlsplit(f"//{header}").hostname or ""
    except ValueError:
        return ""


def is_allowed_host(header: str, allowed: Collection[str]) -> bool:
    """Whether a request with this Host header is answered.

    Another website can reach these servers through DNS rebinding, and the app's own
    check does not stop it, because the proxy sends the app a Host header that it
    accepts. Such a request has the website's domain name, so any IP address is allowed.
    """
    name = _host_name(header)
    if name == "localhost" or name in allowed:
        return True
    try:
        ipaddress.ip_address(name)
    except ValueError:
        return False
    return True


class _Handler(BaseHTTPRequestHandler):
    """Refuses requests for a host name that is not allowed, and prints no request log."""

    allowed_hosts: Collection[str] = ()
    read_only = False

    def refused(self) -> bool:
        """Answer 400 and return True if the host name is not allowed."""
        if is_allowed_host(self.headers.get("Host", ""), self.allowed_hosts):
            return False
        # The request body is not read, so the connection cannot be used again.
        self.close_connection = True
        _send(self, 400, [("Content-Type", "text/plain")], b"this host name is not allowed; see --allow-host\n")
        return True

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002  # pyright: ignore[reportUnusedParameter]
        """Print no request log: every proxied asset would print a line."""


@dataclass
class Panel:
    """A variant and the port it is served on. The variant is replaced when its files change; the port is not."""

    variant: Variant
    port: int


@dataclass
class Comparison:
    """The running panels, and what is needed to start one for a variant that is added later."""

    folder: Path
    upstream: str
    base_port: int
    page: str
    host: str = DEFAULT_HOST
    baseline: Variant | None = None
    width: int | None = None
    allowed_hosts: tuple[str, ...] = ()
    read_only: bool = False
    servers: list[ThreadingHTTPServer] = field(default_factory=list)
    # By variant name; None is current, because a file can also be named current.css.
    # Contains the panels of removed variants too, because their pages can still be open.
    _panels: dict[str | None, Panel] = field(default_factory=dict)
    _shown: list[Panel] = field(default_factory=list)
    _next_port: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def start(self) -> list[Variant]:
        """Start the index and one panel per variant.

        Raises VariantError before any server is started, and PortError, after the
        started ones are closed, when a port cannot be used.
        """
        variants = discover_variants(self.folder)
        self._next_port = self.base_port + 1
        try:
            self._serve(self.base_port, make_index_handler(self))
            for position, variant in enumerate(variants):
                self._shown.append(self._start_panel(variant.name if position else None, variant))
        except PortError:
            for server in self.servers:
                server.shutdown()
                server.server_close()
            raise
        return variants

    def refresh(self) -> tuple[list[tuple[Variant, int]], list[str]]:
        """Read the folder again; return the panels to show, in name order, and what went wrong.

        If the folder or a TOML file cannot be read, the panels stay as they were.
        """
        with self._lock:
            try:
                variants = discover_variants(self.folder)
            except (VariantError, OSError) as error:
                message = f"{error}. The panels are unchanged."
                print(message, file=sys.stderr, flush=True)
                return [(p.variant, p.port) for p in self._shown], [message]
            errors: list[str] = []
            shown: list[Panel] = []
            started: list[Panel] = []
            names: set[str | None] = set()
            for position, variant in enumerate(variants):
                name = variant.name if position else None
                names.add(name)
                panel = self._panels.get(name)
                if panel is None:
                    port = self._next_port
                    try:
                        panel = self._start_panel(name, variant)
                    except PortError as error:
                        message = f"{variant.name} is not shown: {error}. Reload to try port {port + 1}."
                        print(message, file=sys.stderr, flush=True)
                        errors.append(message)
                        continue
                    started.append(panel)
                panel.variant = variant
                shown.append(panel)
            for name, panel in self._panels.items():
                if name not in names:
                    panel.variant = Variant(panel.variant.name)
            self._shown = shown
            for number, panel in enumerate(shown, start=1):
                if panel in started:
                    print(self.describe(number, panel.variant, panel.port), flush=True)
            return [(p.variant, p.port) for p in shown], errors

    def describe(self, number: int, variant: Variant, port: int) -> str:
        """The line printed for a panel when it is started."""
        return f"  {number} {variant.name}: http://{self.host}:{port}{self.page}"

    def _start_panel(self, name: str | None, variant: Variant) -> Panel:
        port = self._next_port
        # Also after a failure, so that the next attempt uses another port.
        self._next_port += 1
        panel = Panel(variant, port)
        self._serve(port, make_variant_handler(self.upstream, panel, self.base_port, self.baseline))
        self._panels[name] = panel
        return panel

    def _serve(self, port: int, handler: type[_Handler]) -> None:
        handler.allowed_hosts = {name.lower() for name in (self.host, *self.allowed_hosts)}
        handler.read_only = self.read_only
        try:
            server = _Server((self.host, port), handler)
        except (OSError, OverflowError) as error:  # OverflowError: above 65535
            msg = f"port {port} failed: {error}"
            raise PortError(msg) from error
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.servers.append(server)


def make_index_handler(comparison: Comparison) -> type[_Handler]:
    """Build a handler that serves the index page on the base port."""

    class IndexHandler(_Handler):
        def do_GET(self) -> None:
            if self.refused():
                return
            url = urlsplit(self.path)
            if url.path != "/":  # /favicon.ico, for example
                _send(self, 404, [("Content-Type", "text/plain")], b"the index page is at /")
                return
            query = parse_qs(url.query, keep_blank_values=True)
            page = _normalise_page(query.get("page", [comparison.page])[0])
            width = _requested_width(query, comparison.width)
            panels, errors = comparison.refresh()
            # The panels get the name the index was opened with. With another name the
            # browser would not send the app's SameSite cookies in the frames.
            host = _host_name(self.headers["Host"])
            _send(
                self,
                200,
                [("Content-Type", "text/html; charset=utf-8"), ("Cache-Control", "no-store")],
                render_index(panels, page, host, width, errors).encode(),
            )

    return IndexHandler


def make_variant_handler(
    default_upstream: str, panel: Panel, index_port: int, baseline: Variant | None = None
) -> type[_Handler]:
    """Build a handler that proxies the panel's upstream and injects the baseline, its variant and the helper into HTML.

    The upstream is the variant's own, or else *default_upstream*. `panel.variant` is
    read once per request, because the index page replaces it when the files change.
    """

    class VariantHandler(_Handler):
        def do_GET(self) -> None:
            self._handle()

        def do_HEAD(self) -> None:
            self._handle()

        def do_POST(self) -> None:
            if self.read_only and not self.refused():
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                headers = [("Content-Type", "text/plain"), ("Allow", "GET, HEAD")]
                _send(self, 405, headers, b"this comparison is read-only\n")
            elif not self.read_only:
                self._handle()

        def _handle(self) -> None:
            if self.refused():
                return
            variant = panel.variant
            served = {CSS_PATH: (variant.css, "text/css"), JS_PATH: (variant.js, "text/javascript")}
            if baseline is not None:
                served[BASELINE_CSS_PATH] = (baseline.css, "text/css")
                served[BASELINE_JS_PATH] = (baseline.js, "text/javascript")
            path = urlsplit(self.path).path
            if path == HELPER_PATH:
                _send_file(self, "text/javascript", HELPER.encode())
                return
            override = served.get(path)
            if override is not None:
                file, kind = override
                try:
                    # Read on every request, so an edited override shows on reload.
                    body = file.read_bytes() if file is not None else None
                except FileNotFoundError:  # removed after the page was loaded
                    body = None
                if body is None:
                    _send(self, 404, [("Content-Type", "text/plain")], b"no override of this kind")
                else:
                    _send_file(self, kind, body)
                return
            self._proxy(variant)

        def _proxy(self, variant: Variant) -> None:
            upstream = variant.upstream or default_upstream
            target = add_query(self.path, variant.query) if is_page_request(self.command, self.headers) else self.path
            length = int(self.headers.get("Content-Length") or 0)
            data = self.rfile.read(length) if length else None
            headers = {k: v for k, v in self.headers.items() if k.lower() not in _DROPPED_HEADERS | {"host"}}
            headers["Accept-Encoding"] = "identity"
            request = urllib.request.Request(  # noqa: S310 (upstream is a URL the user gave)
                upstream + target, data=data, headers=headers, method=self.command
            )
            try:
                with _OPENER.open(request, timeout=60) as response:  # noqa: S310 (local upstream)
                    status, reply_headers, body = response.status, response.headers, response.read()
            except urllib.error.HTTPError as error:
                status, reply_headers, body = error.code, error.headers, error.read()
            except (urllib.error.URLError, OSError) as error:
                setting = f"change upstream in {variant.name}.toml" if variant.upstream else "pass --upstream"
                message = f"{upstream} did not answer: {error}. Start that server, or {setting}.\n"
                _send(self, 502, [("Content-Type", "text/plain; charset=utf-8")], message.encode())
                return
            is_html = reply_headers.get_content_type() == "text/html"
            # A list, because a response can have several Set-Cookie headers.
            out: list[tuple[str, str]] = []
            for key, value in reply_headers.items():
                name = key.lower()
                if name in _DROPPED_HEADERS or name == _FRAME_OPTIONS or (is_html and name == "cache-control"):
                    continue
                if name == "content-security-policy":
                    out.append((key, allow_index_frame(value, index_port)))
                elif name == "location" and value.startswith(upstream + "/"):
                    out.append((key, value[len(upstream) :]))
                else:
                    out.append((key, value))
            if is_html:
                charset = reply_headers.get_content_charset() or "utf-8"
                body = add_helper(inject(body.decode(charset), variant, baseline)).encode(charset)
                out.append(("Cache-Control", "no-store"))
            _send(self, status, out, body)

    return VariantHandler


def _send_file(handler: BaseHTTPRequestHandler, kind: str, body: bytes) -> None:
    _send(handler, 200, [("Content-Type", f"{kind}; charset=utf-8"), ("Cache-Control", "no-store")], body)


def _send(handler: BaseHTTPRequestHandler, status: int, headers: list[tuple[str, str]], body: bytes) -> None:
    handler.send_response(status)
    for key, value in headers:
        handler.send_header(key, value)
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    if handler.command != "HEAD":
        handler.wfile.write(body)


class _Server(ThreadingHTTPServer):
    # The default listen backlog of 5 resets connections when a browser opens a page's
    # many module requests at once, which leaves a panel stuck on "Loading...".
    request_queue_size = 128


def start_servers(  # noqa: PLR0913 (each is a separate command-line option)
    folder: Path,
    upstream: str,
    base_port: int,
    page: str,
    host: str = DEFAULT_HOST,
    baseline: Path | None = None,
    width: int | None = None,
    allowed_hosts: tuple[str, ...] = (),
    *,
    read_only: bool = False,
) -> tuple[list[ThreadingHTTPServer], list[Variant]]:
    """Start the index on *base_port* and each panel on the ports after it, on *host*, in daemon threads.

    A panel for a variant that is added later is appended to the returned list of servers.
    """
    base = load_baseline(baseline) if baseline is not None else None
    comparison = Comparison(folder, upstream.rstrip("/"), base_port, page, host, base, width, allowed_hosts, read_only)
    return comparison.servers, comparison.start()


def check(address: str, names: list[str], folder: Path, widths: tuple[int, ...]) -> tuple[list[str], list[Path]]:
    """Show every panel of the index page at each width; return the problems and the screenshots.

    The panels are opened in their frames, because a page that works alone can still be
    blocked in a frame. Raises ModuleNotFoundError without Playwright.
    """
    from playwright.sync_api import Error, sync_playwright

    problems: dict[str, None] = {}  # a dict and not a set, to keep the order
    saved: list[Path] = []
    folder.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for width in widths:
            # Wider than the frame, so that the index page shows all of it.
            page = browser.new_page(viewport={"width": width + 60, "height": 1000})
            page.on("pageerror", lambda error: problems.setdefault(f"script error: {error.message}{_script_url(error.stack)}"))
            page.on(
                "console",
                lambda message: (
                    problems.setdefault(f"console: {message.text} ({message.location['url']})")
                    if message.type == "error"
                    else None
                ),
            )
            try:
                page.goto(f"{address}?width={width}")
            except Error as error:
                problems.setdefault(f"at {width} px: the index page did not load: {error.message}")
                page.close()
                continue
            for number, name in enumerate(names, start=1):
                where = f"{number} {name} at {width} px"
                page.click(f'button[data-n="{number}"]')
                element = page.locator("iframe.shown").element_handle()
                frame = element.content_frame()
                path = folder / f"{number}-{name}-{width}.png"
                element.screenshot(path=path)
                saved.append(path)
                # Only a page from the proxy has the helper; a blocked frame or a 502 has not.
                if frame is None or frame.query_selector(f'script[src="{HELPER_PATH}"]') is None:
                    problems.setdefault(f"{where}: the page is not shown")
                elif frame.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1"):
                    problems.setdefault(f"{where}: the page scrolls sideways")
            page.close()
        browser.close()
    return list(problems), saved


def _script_url(stack: str | None) -> str:
    """The first script address in an error's stack, in parentheses, or ""."""
    match = re.search(r"https?://[^\s)]+", stack or "")
    return f" ({match.group()})" if match else ""


def _run_check(address: str, names: list[str], folder: Path, widths: tuple[int, ...]) -> int:
    """Run the check and print the result; return 1 if there are problems, 2 if it could not run."""
    try:
        problems, saved = check(address, names, folder, widths)
    except ModuleNotFoundError:
        print("--check needs Playwright in the Python environment, for example: uv run --with playwright python ...", file=sys.stderr)
        return 2
    except Exception as error:
        if "Executable doesn't exist" not in str(error):
            raise
        version = importlib.metadata.version("playwright")
        print(f"--check needs Chromium. Run: uvx playwright@{version} install chromium", file=sys.stderr)
        return 2
    for path in saved:
        print(path)
    for problem in problems:
        print(f"Problem: {problem}")
    print(f"{len(saved)} screenshots, {len(problems)} problems")
    return 1 if problems else 0


def _wait_forever() -> None:
    threading.Event().wait()


def main(argv: list[str] | None = None) -> int:
    """Start the comparison servers and wait for Ctrl-C."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, help="folder of <name>.css / <name>.js / <name>.toml files, one variant per name")
    parser.add_argument("--page", default="/", help="page path to open in every panel (default /)")
    parser.add_argument("--upstream", default=DEFAULT_UPSTREAM, help=f"running server that has the page (default {DEFAULT_UPSTREAM})")
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"index port; panels use the next ports (default {DEFAULT_PORT})",
    )
    parser.add_argument(
        "--host",
        default=DEFAULT_HOST,
        help=f"address to listen on and to put in the panel links, e.g. this machine's LAN address (default {DEFAULT_HOST})",
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        help="folder whose baseline.css / baseline.js go into every panel, current included: overrides for choices already made",
    )
    parser.add_argument(
        "--width",
        type=_positive_int,
        metavar="N",
        help="width of the panels in pixels at the start (default: as wide as the window)",
    )
    parser.add_argument(
        "--allow-host",
        action="append",
        default=[],
        metavar="NAME",
        help="also answer requests for this host name, such as this machine's name; can be repeated. IP addresses, localhost and --host are always answered",
    )
    parser.add_argument(
        "--read-only",
        action="store_true",
        help="pass on only GET and HEAD requests, so that nothing can be changed through a panel. Use it with --host for an app without a login: the app sees every request as coming from this machine",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help=f"open every panel in Chromium at --width, or else at {', '.join(map(str, CHECK_WIDTHS))} px, save screenshots in FOLDER/check, print problems and exit",
    )
    args = parser.parse_args(argv)
    if not args.folder.is_dir():
        parser.error(f"{args.folder} is not a folder")
    if args.baseline is not None and not args.baseline.is_dir():
        parser.error(f"{args.baseline} is not a folder")
    page = _normalise_page(args.page)
    try:
        servers, variants = start_servers(
            args.folder,
            args.upstream,
            args.port,
            page,
            args.host,
            args.baseline,
            args.width,
            tuple(args.allow_host),
            read_only=args.read_only,
        )
    except VariantError as error:
        parser.error(str(error))
    except PortError as error:
        print(f"{error}. Use --port to choose other ports.", file=sys.stderr)
        return 1
    if len(variants) == 1:
        print(f"note: {args.folder} has no .css, .js or .toml files, so only current, the page without a variant, is shown", file=sys.stderr)
    if args.check:
        try:
            widths = CHECK_WIDTHS if args.width is None else (args.width,)
            return _run_check(
                f"http://{args.host}:{args.port}/", [v.name for v in variants], args.folder / "check", widths
            )
        finally:
            for server in servers:
                server.shutdown()
    for number, variant in enumerate(variants, start=1):
        print(f"  {number} {variant.name}: http://{args.host}:{args.port + number}{page}")
    print(f"Open http://{args.host}:{args.port}/ in your browser; keys 1-9 switch panels. Ctrl-C stops.")
    try:
        _wait_forever()
    except KeyboardInterrupt:
        pass
    finally:
        for server in servers:
            server.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
