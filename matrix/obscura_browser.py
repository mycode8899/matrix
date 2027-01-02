"""
Matrix Core v1.1.0 — Antigravity-Style `[ref=eN]` Autonomous Browser Engine Powered by Obscura
(`matrix/obscura_browser.py`).

Integrates GitHub's open-source Rust + V8 AI-Agent Headless Browser **Obscura**
(`https://github.com/h4ckf0r0day/obscura`, `obscura serve --port <PORT> --stealth`) with
Antigravity's structured `[OBSCURA_BROWSER_HUD]` interactive `[ref=e1]` element perception and
multi-step action workflow—requiring ZERO third-party Python dependencies (`0` pip packages):

  1. **Zero-Dependency RFC-6455 Pure-Python CDP WebSocket Driver (`PurePythonCDPClient`)**:
     Communicates directly with Obscura's Chrome DevTools Protocol (`CDP`) endpoint over raw
     Python `socket` (`Page.navigate`, `Runtime.evaluate`, `Page.captureScreenshot`, DOM `[ref=eN]`
     tagging, React/Vue-compatible input events, clicks, selects, key presses, and scrolling).
  2. **Three-Tier Self-Provisioning Browser Cascade**:
     - **Tier 1 (`obscura_rust_v8_cdp`)**: Launches or attaches to `obscura serve --stealth`
       (`~/.matrix/bin/obscura` or system `PATH`), with built-in 1-click/auto GitHub Release
       binary provisioning (`install_obscura_binary()`) from `h4ckf0r0day/obscura`!
     - **Tier 2 (`system_chromium_cdp`)**: If `obscura` binary is not yet downloaded, seamlessly
       drives local headless Edge / Chrome / Brave / Chromium via the exact same CDP WebSocket
       protocol (100% real V8 JS rendering out-of-the-box on Windows 10/11, macOS & Linux!).
     - **Tier 3 (`builtin_dom_hud_emulator`)**: Stateful `CookieJar` + HTML5 interactive DOM &
       form-submission engine guaranteeing full `[ref=e1]` navigation, link clicking, and form
       filling even in minimal air-gapped environments without any browser binary!
  3. **Antigravity `[ref=eN]` Interactive HUD & Screenshot Evidence**:
     Assigns stable per-snapshot `[ref=e1]`, `[ref=e2]`, ... handles to visible links, buttons,
     inputs, textareas, and selects so Matrix operates live web apps cleanly without brittle XPaths,
     while enforcing SSRF protection and anti-CAPTCHA human-handoff boundaries.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
import hashlib
import html
from html.parser import HTMLParser
import http.cookiejar
import json
import os
from pathlib import Path
import platform
import re
import secrets
import shutil
import socket
import struct
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request
import zipfile

from matrix.network_http import urlopen_smart

OBSCURA_GITHUB_REPO = "h4ckf0r0day/obscura"
OBSCURA_RELEASES_API = f"https://api.github.com/repos/{OBSCURA_GITHUB_REPO}/releases/latest"

_CAPTCHA_KEYWORDS: tuple[str, ...] = (
    "g-recaptcha",
    "h-captcha",
    "cf-turnstile",
    "challenges.cloudflare.com/turnstile",
    "verify you are human",
)


def check_browser_url_safety(url: str, *, allow_loopback: bool = False) -> str | None:
    """Block dangerous schemes, cloud metadata SSRF, and local Matrix wallet/system admin routes."""
    raw = str(url or "").strip()
    if not raw:
        return "Empty URL"
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme not in ("http", "https"):
        return f"Unsupported URL scheme `{parsed.scheme}` (only http:// and https:// are permitted)"
    host = (parsed.hostname or "").lower().strip()
    if not host:
        return "Missing hostname in URL"
    if host in ("169.254.169.254", "metadata.google.internal", "100.100.100.200"):
        return f"Blocked cloud metadata host `{host}`"
    is_loop = host in ("127.0.0.1", "localhost", "::1", "0.0.0.0") or host.startswith("127.")
    if is_loop and not allow_loopback:
        return (
            f"Loopback host `{host}` is blocked by default for security "
            "(pass `allow_loopback=True` for local dev web apps)."
        )
    if is_loop and any(
        seg in (parsed.path or "").lower()
        for seg in ("/api/wallet", "/api/system", "/api/agent")
    ):
        return "Browser access to local Matrix wallet/system admin routes is forbidden"
    return None


# ============================================================================
# 1. Zero-Dependency Pure-Python RFC-6455 WebSocket CDP Client
# ============================================================================


class PurePythonCDPClient:
    """
    Minimal, dependency-free RFC-6455 WebSocket client tailored for Obscura & Chromium
    Chrome DevTools Protocol (`ws://127.0.0.1:<port>/devtools/page/<id>`).
    """

    def __init__(self, ws_url: str, timeout: float = 15.0) -> None:
        self.ws_url = ws_url
        self.timeout = timeout
        self._sock: socket.socket | None = None
        self._rx_buf = bytearray()
        self._next_id = 1
        self._lock = threading.Lock()
        self._connect()

    def _connect(self) -> None:
        parsed = urllib.parse.urlparse(self.ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = int(parsed.port or 9222)
        path = parsed.path or "/"
        if parsed.query:
            path = f"{path}?{parsed.query}"

        sock = socket.create_connection((host, port), timeout=self.timeout)
        sock.settimeout(self.timeout)
        ws_key = base64.b64encode(secrets.token_bytes(16)).decode("ascii")
        handshake = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {ws_key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        ).encode("ascii")
        sock.sendall(handshake)

        header_buf = bytearray()
        while b"\r\n\r\n" not in header_buf:
            chunk = sock.recv(4096)
            if not chunk:
                sock.close()
                raise ConnectionError("CDP WebSocket handshake closed prematurely")
            header_buf.extend(chunk)

        sep_idx = header_buf.index(b"\r\n\r\n")
        status_line = header_buf[:sep_idx].decode("latin-1", errors="replace").splitlines()[0]
        if "101" not in status_line:
            sock.close()
            raise ConnectionError(f"CDP WebSocket upgrade rejected: {status_line}")

        self._rx_buf = bytearray(header_buf[sep_idx + 4 :])
        self._sock = sock

    def _recv_exact(self, n: int) -> bytes:
        assert self._sock is not None
        while len(self._rx_buf) < n:
            chunk = self._sock.recv(65536)
            if not chunk:
                raise ConnectionError("CDP WebSocket socket EOF")
            self._rx_buf.extend(chunk)
        out = bytes(self._rx_buf[:n])
        del self._rx_buf[:n]
        return out

    def _send_frame(self, payload: bytes, opcode: int = 0x1) -> None:
        assert self._sock is not None
        mask_key = secrets.token_bytes(4)
        header = bytearray([0x80 | (opcode & 0x0F)])
        ln = len(payload)
        if ln < 126:
            header.append(0x80 | ln)
        elif ln < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", ln))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", ln))
        header.extend(mask_key)
        masked = bytes(b ^ mask_key[i & 3] for i, b in enumerate(payload))
        self._sock.sendall(bytes(header) + masked)

    def _read_message(self) -> str:
        fragments: list[bytes] = []
        while True:
            b0, b1 = self._recv_exact(2)
            fin = bool(b0 & 0x80)
            opcode = b0 & 0x0F
            masked = bool(b1 & 0x80)
            ln = b1 & 0x7F
            if ln == 126:
                ln = struct.unpack("!H", self._recv_exact(2))[0]
            elif ln == 127:
                ln = struct.unpack("!Q", self._recv_exact(8))[0]
            mask_key = self._recv_exact(4) if masked else b""
            data = self._recv_exact(ln)
            if masked:
                data = bytes(b ^ mask_key[i & 3] for i, b in enumerate(data))

            if opcode == 0x8:  # Close
                raise ConnectionError("CDP WebSocket closed by browser target")
            if opcode == 0x9:  # Ping -> Pong
                self._send_frame(data, opcode=0xA)
                continue
            if opcode == 0xA:  # Pong
                continue
            if opcode in (0x0, 0x1, 0x2):
                fragments.append(data)
                if fin:
                    return b"".join(fragments).decode("utf-8", errors="replace")

    def call(self, method: str, params: dict[str, Any] | None = None, timeout: float | None = None) -> dict[str, Any]:
        with self._lock:
            if self._sock is None:
                raise ConnectionError("CDP WebSocket is not connected")
            if timeout is not None:
                self._sock.settimeout(timeout)
            req_id = self._next_id
            self._next_id += 1
            msg = json.dumps({"id": req_id, "method": method, "params": params or {}}, ensure_ascii=False)
            self._send_frame(msg.encode("utf-8"), opcode=0x1)

            deadline = time.time() + (timeout or self.timeout)
            while time.time() < deadline:
                raw = self._read_message()
                obj = json.loads(raw)
                if isinstance(obj, dict) and obj.get("id") == req_id:
                    if "error" in obj:
                        raise RuntimeError(f"CDP `{method}` error: {obj['error']}")
                    return dict(obj.get("result") or {})
            raise TimeoutError(f"CDP `{method}` timed out")

    def close(self) -> None:
        if self._sock is not None:
            try:
                self._send_frame(b"", opcode=0x8)
            except Exception:
                pass
            try:
                self._sock.close()
            except Exception:
                pass
            self._sock = None


# ============================================================================
# 2. Antigravity-Style `[ref=eN]` DOM Perception Injection Script (for V8/CDP)
# ============================================================================

_ANTIGRAVITY_HUD_JS = r"""
(() => {
  const MAX_REFS = 75;
  const old = document.querySelectorAll('[data-matrix-ref]');
  old.forEach(el => el.removeAttribute('data-matrix-ref'));

  const rawHtml = (document.documentElement ? document.documentElement.innerHTML : '').toLowerCase();
  const hasCaptcha = (
    rawHtml.includes('g-recaptcha') ||
    rawHtml.includes('h-captcha') ||
    rawHtml.includes('cf-turnstile') ||
    rawHtml.includes('challenges.cloudflare.com/turnstile')
  );

  const candidates = Array.from(document.querySelectorAll(
    'a[href], button, input, textarea, select, [role="button"], [role="link"], [onclick], summary'
  ));
  const elements = [];
  let idx = 1;
  for (const el of candidates) {
    if (idx > MAX_REFS) break;
    const rect = el.getBoundingClientRect();
    const style = window.getComputedStyle(el);
    if (style.display === 'none' || style.visibility === 'hidden' || (rect.width === 0 && rect.height === 0)) {
      continue;
    }
    const refId = 'e' + idx++;
    el.setAttribute('data-matrix-ref', refId);
    const tag = el.tagName.toLowerCase();
    const type = (el.getAttribute('type') || '').toLowerCase();
    const role = tag === 'a' ? 'link' : (tag === 'input' ? `input[${type || 'text'}]` : tag);
    const label = (
      el.innerText ||
      el.getAttribute('aria-label') ||
      el.getAttribute('placeholder') ||
      el.getAttribute('title') ||
      el.getAttribute('name') ||
      el.value ||
      ''
    ).replace(/\s+/g, ' ').trim().slice(0, 90);
    const href = tag === 'a' ? (el.href || '') : '';
    const val = ('value' in el && tag !== 'button') ? String(el.value || '').slice(0, 80) : '';
    elements.push({ ref: refId, role, tag, label, href: href.slice(0, 140), value: val });
  }

  const bodyText = (document.body ? document.body.innerText : '')
    .replace(/\r/g, '')
    .split('\n')
    .map(l => l.replace(/[ \t]+/g, ' ').trim())
    .filter(Boolean)
    .join('\n')
    .slice(0, 5000);

  return {
    url: String(location.href),
    title: String(document.title || ''),
    has_captcha: hasCaptcha,
    interactive_count: elements.length,
    elements,
    text_excerpt: bodyText
  };
})()
"""


# ============================================================================
# 3. Pure-Python Stateful DOM & Form Fallback Browser (Zero Binary Required)
# ============================================================================


@dataclass
class _EmulatedElement:
    ref: str
    role: str
    tag: str
    label: str = ""
    href: str = ""
    name: str = ""
    value: str = ""
    form_idx: int = -1
    input_type: str = "text"


@dataclass
class _EmulatedForm:
    action: str = ""
    method: str = "GET"
    fields: dict[str, str] = field(default_factory=dict)


class _InteractiveHTMLHUDParser(HTMLParser):
    def __init__(self, base_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.title = ""
        self._in_title = False
        self._skip_depth = 0
        self._cur_form_idx = -1
        self.forms: list[_EmulatedForm] = []
        self.elements: list[_EmulatedElement] = []
        self._open_clickable: tuple[str, dict[str, str], list[str], int] | None = None
        self._open_select_name: str = ""
        self._text_chunks: list[str] = []

    def _next_ref(self) -> str:
        return f"e{len(self.elements) + 1}"

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        ad = {k.lower(): (v or "") for k, v in attrs}
        if t in ("script", "style", "noscript", "svg"):
            self._skip_depth += 1
            return
        if t == "title":
            self._in_title = True
            return
        if t == "form":
            act = urllib.parse.urljoin(self.base_url, ad.get("action") or self.base_url)
            meth = (ad.get("method") or "GET").upper()
            self.forms.append(_EmulatedForm(action=act, method=meth))
            self._cur_form_idx = len(self.forms) - 1
            return
        if len(self.elements) >= 75:
            return

        if t == "input":
            itype = (ad.get("type") or "text").lower()
            nm = ad.get("name") or ad.get("id") or ""
            val = ad.get("value") or ""
            if self._cur_form_idx >= 0 and nm and itype not in ("submit", "button", "reset"):
                self.forms[self._cur_form_idx].fields.setdefault(nm, val)
            if itype == "hidden":
                return
            lbl = ad.get("placeholder") or ad.get("aria-label") or val or nm or itype
            role = "button" if itype in ("submit", "button") else f"input[{itype}]"
            self.elements.append(
                _EmulatedElement(
                    ref=self._next_ref(),
                    role=role,
                    tag="input",
                    label=lbl[:90],
                    name=nm,
                    value=val[:80],
                    form_idx=self._cur_form_idx,
                    input_type=itype,
                )
            )
        elif t == "textarea":
            nm = ad.get("name") or ad.get("id") or ""
            if self._cur_form_idx >= 0 and nm:
                self.forms[self._cur_form_idx].fields.setdefault(nm, "")
            self.elements.append(
                _EmulatedElement(
                    ref=self._next_ref(),
                    role="textarea",
                    tag="textarea",
                    label=(ad.get("placeholder") or ad.get("aria-label") or nm)[:90],
                    name=nm,
                    form_idx=self._cur_form_idx,
                )
            )
        elif t == "select":
            nm = ad.get("name") or ad.get("id") or ""
            self._open_select_name = nm
            self.elements.append(
                _EmulatedElement(
                    ref=self._next_ref(),
                    role="select",
                    tag="select",
                    label=(ad.get("aria-label") or nm or "select")[:90],
                    name=nm,
                    form_idx=self._cur_form_idx,
                )
            )
        elif t == "option" and self._open_select_name and self._cur_form_idx >= 0:
            if "selected" in ad or self._open_select_name not in self.forms[self._cur_form_idx].fields:
                self.forms[self._cur_form_idx].fields[self._open_select_name] = ad.get("value") or ""
        elif t in ("a", "button"):
            self._open_clickable = (t, ad, [], self._cur_form_idx)
        elif t in ("br", "p", "div", "li", "tr", "h1", "h2", "h3", "h4"):
            self._text_chunks.append("\n")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("script", "style", "noscript", "svg") and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if t == "title":
            self._in_title = False
            return
        if t == "form":
            self._cur_form_idx = -1
            return
        if t == "select":
            self._open_select_name = ""
            return
        if self._open_clickable and t == self._open_clickable[0]:
            ctag, ad, txts, f_idx = self._open_clickable
            self._open_clickable = None
            if len(self.elements) >= 75:
                return
            lbl = " ".join("".join(txts).split()) or ad.get("aria-label") or ad.get("title") or ctag
            if ctag == "a":
                raw_href = ad.get("href") or ""
                if not raw_href or raw_href.startswith("javascript:"):
                    return
                full_href = urllib.parse.urljoin(self.base_url, raw_href)
                self.elements.append(
                    _EmulatedElement(
                        ref=self._next_ref(),
                        role="link",
                        tag="a",
                        label=lbl[:90],
                        href=full_href[:240],
                    )
                )
            else:
                self.elements.append(
                    _EmulatedElement(
                        ref=self._next_ref(),
                        role="button",
                        tag="button",
                        label=lbl[:90],
                        name=ad.get("name") or "",
                        value=ad.get("value") or "",
                        form_idx=f_idx,
                        input_type=(ad.get("type") or "submit").lower(),
                    )
                )

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if self._in_title:
            self.title += data
            return
        if self._open_clickable is not None:
            self._open_clickable[2].append(data)
        cleaned = re.sub(r"[ \t]+", " ", data)
        if cleaned.strip():
            self._text_chunks.append(cleaned)

    def clean_text(self) -> str:
        raw = "".join(self._text_chunks)
        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        return "\n".join(lines)[:5000]


# ============================================================================
# 4. Obscura Binary Discovery, 1-Click Installer & Unified Browser Manager
# ============================================================================


def find_obscura_binary(bin_dir: Path) -> Path | None:
    """Locate `obscura` (`h4ckf0r0day/obscura`) in `~/.matrix/bin/` or system `PATH`."""
    exe_name = "obscura.exe" if sys.platform.startswith("win") else "obscura"
    local_cand = bin_dir / exe_name
    if local_cand.exists() and local_cand.is_file():
        return local_cand
    env_p = os.environ.get("OBSCURA_BIN", "").strip()
    if env_p and Path(env_p).exists():
        return Path(env_p)
    which_p = shutil.which("obscura")
    return Path(which_p) if which_p else None


def find_system_chromium_binary() -> Path | None:
    """Locate pre-installed Edge / Chrome / Brave / Chromium for local V8 CDP fallback."""
    if sys.platform.startswith("win"):
        prog_roots = [
            os.environ.get("ProgramFiles", r"C:\Program Files"),
            os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
            os.environ.get("LOCALAPPDATA", ""),
        ]
        rel_cands = (
            r"Microsoft\Edge\Application\msedge.exe",
            r"Google\Chrome\Application\chrome.exe",
            r"BraveSoftware\Brave-Browser\Application\brave.exe",
        )
        for root in prog_roots:
            if not root:
                continue
            for rel in rel_cands:
                p = Path(root) / rel
                if p.exists():
                    return p
    elif sys.platform == "darwin":
        for mac_p in (
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ):
            if Path(mac_p).exists():
                return Path(mac_p)
    else:
        for cmd in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "microsoft-edge"):
            w = shutil.which(cmd)
            if w:
                return Path(w)
    return None


def _pick_free_local_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class ObscuraBrowserEngine:
    """
    Matrix Core V1.1.0 Antigravity + Obscura Autonomous Browser Controller.

    Supports:
      - `action="status"`: Inspect active engine backend (`obscura_rust_v8_cdp`, `system_chromium_cdp`,
        or `builtin_dom_hud_emulator`), stealth status, current tab URL, and Obscura binary path.
      - `action="install_obscura"`: Automatically download & install the official `h4ckf0r0day/obscura`
        Rust+V8 stealth browser binary from GitHub Releases into `~/.matrix/bin/`!
      - `action="goto"` (`url`): Navigate to URL and return Antigravity `[OBSCURA_BROWSER_HUD]` with `[ref=eN]`.
      - `action="snapshot"`: Re-extract live `[OBSCURA_BROWSER_HUD]` (`[ref=e1..eN]`) and visible text.
      - `action="click"` (`ref` or `selector`): Click interactive `[ref=eN]` link/button (or submit form).
      - `action="fill"` (`ref` or `selector`, `text`, optional `submit=True`): Type into input/textarea.
      - `action="select"` (`ref`, `value`): Choose `<select>` dropdown option.
      - `action="press_key"` (`key`, e.g. `"Enter"`): Dispatch keyboard press.
      - `action="scroll"` (`direction="down"|"up"`, `amount=600`): Scroll viewport and refresh HUD.
      - `action="eval_js"` (`script`): Execute JavaScript in V8 page context via CDP `Runtime.evaluate`.
      - `action="screenshot"` (`filename`): Capture PNG viewport screenshot into workspace deliverables!
      - `action="back"`: Navigate back in session history.
    """

    def __init__(self, data_dir: Path, workspace_root_getter: Any = None, *, cdp_port: int = 0) -> None:
        self.data_dir = Path(data_dir).expanduser().resolve()
        self.bin_dir = self.data_dir / "bin"
        self.storage_dir = self.data_dir / "obscura_storage"
        self.bin_dir.mkdir(parents=True, exist_ok=True)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self._workspace_root_getter = workspace_root_getter
        self._lock = threading.RLock()

        self._daemon_proc: subprocess.Popen[Any] | None = None
        self._cdp_port: int = int(cdp_port or os.environ.get("OBSCURA_CDP_PORT") or 0)
        self._cdp_client: PurePythonCDPClient | None = None
        self._active_backend: str = "uninitialized"
        self._stealth_enabled: bool = True

        # Pure-Python Stateful DOM Fallback state (always available!)
        self._cookie_jar = http.cookiejar.CookieJar()
        self._http_opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            urllib.request.HTTPCookieProcessor(self._cookie_jar),
        )
        self._emu_url: str = "about:blank"
        self._emu_html: str = ""
        self._emu_history: list[tuple[str, str]] = []
        self._emu_parser: _InteractiveHTMLHUDParser | None = None

        self.total_actions_executed: int = 0
        self.screenshots_captured: int = 0
        self.recent_steps: list[dict[str, Any]] = []

    def _workspace_root(self) -> Path:
        if callable(self._workspace_root_getter):
            return Path(self._workspace_root_getter()).resolve()
        p = self.data_dir / "workspace"
        p.mkdir(parents=True, exist_ok=True)
        return p

    # -----------------------------------------------------------------------
    # Obscura GitHub Release Auto-Installer (`h4ckf0r0day/obscura`)
    # -----------------------------------------------------------------------

    def install_obscura_binary(self) -> dict[str, Any]:
        """Download & extract the official `h4ckf0r0day/obscura` Rust+V8 binary into `~/.matrix/bin/`."""
        existing = find_obscura_binary(self.bin_dir)
        if existing is not None:
            return {
                "ok": True,
                "already_installed": True,
                "binary_path": str(existing),
                "repo": OBSCURA_GITHUB_REPO,
            }

        plat = sys.platform
        mach = platform.machine().lower()
        is_arm = mach in ("arm64", "aarch64")

        req = urllib.request.Request(
            OBSCURA_RELEASES_API,
            headers={
                "User-Agent": "Matrix-Core-Obscura-Installer/1.1.0",
                "Accept": "application/vnd.github+json",
            },
            method="GET",
        )
        with urlopen_smart(req, timeout=15.0) as resp:
            rel = json.loads(resp.read().decode("utf-8"))

        assets = list(rel.get("assets") or [])
        chosen_url = ""
        chosen_name = ""

        def _score_asset(name_low: str) -> int:
            if not name_low.endswith((".zip", ".tar.gz", ".tgz")):
                return -1
            if "no-render" in name_low:
                return -1
            sc = 10
            if "stealth" in name_low:
                sc += 5
            if plat.startswith("win") and ("windows" in name_low or "pc-windows" in name_low):
                return sc + (10 if "x86_64" in name_low or "amd64" in name_low else 2)
            if plat == "darwin" and ("macos" in name_low or "darwin" in name_low or "apple" in name_low):
                if is_arm and ("aarch64" in name_low or "arm64" in name_low):
                    return sc + 15
                if (not is_arm) and "x86_64" in name_low:
                    return sc + 15
                return sc + 4
            if plat.startswith("linux") and "linux" in name_low:
                if is_arm and ("aarch64" in name_low or "arm64" in name_low):
                    return sc + 15
                if (not is_arm) and ("x86_64" in name_low or "amd64" in name_low):
                    return sc + 15
            return -1

        ranked = sorted(
            ((_score_asset(str(a.get("name") or "").lower()), a) for a in assets),
            key=lambda x: x[0],
            reverse=True,
        )
        if ranked and ranked[0][0] > 0:
            chosen_name = str(ranked[0][1]["name"])
            chosen_url = str(ranked[0][1]["browser_download_url"])
        else:
            # Fallback direct latest download convention
            if plat.startswith("win"):
                chosen_name = "obscura-x86_64-windows.zip"
            elif plat == "darwin":
                chosen_name = "obscura-aarch64-macos.tar.gz" if is_arm else "obscura-x86_64-macos.tar.gz"
            else:
                chosen_name = "obscura-x86_64-linux.tar.gz"
            chosen_url = f"https://github.com/{OBSCURA_GITHUB_REPO}/releases/latest/download/{chosen_name}"

        dl_req = urllib.request.Request(
            chosen_url,
            headers={"User-Agent": "Matrix-Core-Obscura-Installer/1.1.0"},
            method="GET",
        )
        with tempfile.TemporaryDirectory() as td:
            arc_path = Path(td) / chosen_name
            with urlopen_smart(dl_req, timeout=60.0) as dl_resp:
                arc_path.write_bytes(dl_resp.read())

            ext_dir = Path(td) / "extracted"
            ext_dir.mkdir()
            if chosen_name.lower().endswith(".zip"):
                with zipfile.ZipFile(arc_path, "r") as zf:
                    zf.extractall(ext_dir)
            else:
                with tarfile.open(arc_path, "r:*") as tf:
                    tf.extractall(ext_dir)

            target_exe = "obscura.exe" if plat.startswith("win") else "obscura"
            found_bin = next(
                (p for p in ext_dir.rglob("*") if p.is_file() and p.name.lower() == target_exe.lower()),
                None,
            )
            if found_bin is None:
                raise RuntimeError(f"Downloaded `{chosen_name}` did not contain `{target_exe}`")

            dest_bin = self.bin_dir / target_exe
            shutil.copy2(found_bin, dest_bin)
            if not plat.startswith("win"):
                dest_bin.chmod(0o755)

        # Reset active CDP session so the next browser step upgrades straight to Obscura Rust+V8!
        self.close_session()
        return {
            "ok": True,
            "installed": True,
            "asset_downloaded": chosen_name,
            "release_tag": str(rel.get("tag_name") or "latest"),
            "binary_path": str(dest_bin),
            "repo": OBSCURA_GITHUB_REPO,
        }

    # -----------------------------------------------------------------------
    # CDP Connection & Daemon Lifecycle (`Obscura` Tier-1 -> `Chromium` Tier-2)
    # -----------------------------------------------------------------------

    def _discover_cdp_page_ws(self, port: int) -> str:
        """Query `http://127.0.0.1:<port>/json/list` (or `/json/new`) for an active page WebSocket URL."""
        base = f"http://127.0.0.1:{port}"
        try:
            with urlopen_smart(f"{base}/json/list", timeout=2.5) as resp:
                targets = json.loads(resp.read().decode("utf-8"))
            if isinstance(targets, list):
                for t in targets:
                    if isinstance(t, dict) and t.get("webSocketDebuggerUrl") and t.get("type", "page") == "page":
                        return str(t["webSocketDebuggerUrl"])
                for t in targets:
                    if isinstance(t, dict) and t.get("webSocketDebuggerUrl"):
                        return str(t["webSocketDebuggerUrl"])
        except Exception:
            pass

        for method in ("PUT", "GET"):
            try:
                req = urllib.request.Request(f"{base}/json/new?about:blank", method=method)
                with urlopen_smart(req, timeout=2.5) as resp:
                    t_new = json.loads(resp.read().decode("utf-8"))
                if isinstance(t_new, dict) and t_new.get("webSocketDebuggerUrl"):
                    return str(t_new["webSocketDebuggerUrl"])
            except Exception:
                continue

        with urlopen_smart(f"{base}/json/version", timeout=2.5) as resp:
            v_info = json.loads(resp.read().decode("utf-8"))
        if isinstance(v_info, dict) and v_info.get("webSocketDebuggerUrl"):
            return str(v_info["webSocketDebuggerUrl"])
        raise ConnectionError(f"No debuggable CDP WebSocket page found on port {port}")

    def _ensure_cdp_connected_locked(self, *, allow_loopback: bool = False) -> PurePythonCDPClient | None:
        if self._cdp_client is not None:
            try:
                self._cdp_client.call("Runtime.evaluate", {"expression": "1+1"}, timeout=2.0)
                return self._cdp_client
            except Exception:
                self._cdp_client.close()
                self._cdp_client = None

        c_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform.startswith("win") else 0

        # 0. Check if external Obscura CDP server is already running on configured port or 9222
        probe_ports = ([self._cdp_port] if self._cdp_port > 0 else []) + [9222]
        for p_try in probe_ports:
            try:
                ws_u = self._discover_cdp_page_ws(p_try)
                cli = PurePythonCDPClient(ws_u, timeout=12.0)
                cli.call("Page.enable")
                cli.call("Runtime.enable")
                self._cdp_client = cli
                self._cdp_port = p_try
                self._active_backend = "obscura_rust_v8_cdp"
                return cli
            except Exception:
                continue

        # 1. Tier-1: Launch local `obscura` binary (`obscura serve --port <port> --stealth`)
        obs_bin = find_obscura_binary(self.bin_dir)
        if obs_bin is not None:
            port = _pick_free_local_port()
            cmd = [
                str(obs_bin),
                "serve",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--stealth",
                "--storage-dir",
                str(self.storage_dir),
            ]
            if allow_loopback:
                cmd.append("--allow-private-network")
            try:
                self._daemon_proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=c_flags,
                )
                deadline = time.time() + 6.0
                while time.time() < deadline:
                    try:
                        ws_u = self._discover_cdp_page_ws(port)
                        cli = PurePythonCDPClient(ws_u, timeout=12.0)
                        cli.call("Page.enable")
                        cli.call("Runtime.enable")
                        self._cdp_client = cli
                        self._cdp_port = port
                        self._active_backend = "obscura_rust_v8_cdp"
                        return cli
                    except Exception:
                        time.sleep(0.12)
            except Exception:
                pass

        # 2. Tier-2: Launch local system Edge/Chrome/Chromium headless over CDP!
        if os.environ.get("MATRIX_DISABLE_SYSTEM_BROWSER_CDP") != "1":
            chr_bin = find_system_chromium_binary()
            if chr_bin is not None:
                port = _pick_free_local_port()
                prof_dir = self.data_dir / "chromium_cdp_profile"
                prof_dir.mkdir(parents=True, exist_ok=True)
                cmd_c = [
                    str(chr_bin),
                    "--headless=new",
                    f"--remote-debugging-port={port}",
                    "--remote-allow-origins=*",
                    f"--user-data-dir={prof_dir}",
                    "--disable-gpu",
                    "--no-first-run",
                    "--no-default-browser-check",
                    "--window-size=1280,840",
                    "about:blank",
                ]
                try:
                    self._daemon_proc = subprocess.Popen(
                        cmd_c,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        creationflags=c_flags,
                    )
                    deadline = time.time() + 6.5
                    while time.time() < deadline:
                        try:
                            ws_u = self._discover_cdp_page_ws(port)
                            cli = PurePythonCDPClient(ws_u, timeout=12.0)
                            cli.call("Page.enable")
                            cli.call("Runtime.enable")
                            # Apply Obscura-style stealth webdriver mask
                            cli.call(
                                "Page.addScriptToEvaluateOnNewDocument",
                                {
                                    "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
                                },
                            )
                            self._cdp_client = cli
                            self._cdp_port = port
                            self._active_backend = "system_chromium_cdp"
                            return cli
                        except Exception:
                            time.sleep(0.15)
                except Exception:
                    pass

        self._active_backend = "builtin_dom_hud_emulator"
        return None

    # -----------------------------------------------------------------------
    # Antigravity HUD Formatting & Execution Actions
    # -----------------------------------------------------------------------

    @staticmethod
    def _format_antigravity_hud(backend: str, snap: dict[str, Any]) -> str:
        lines = [
            f"[OBSCURA_BROWSER_HUD · backend={backend} · stealth=ON]",
            f"URL: {snap.get('url', '')}",
            f"Title: {snap.get('title', '')}",
        ]
        if snap.get("has_captcha"):
            lines.append(
                "⚠️ CAPTCHA_OR_HUMAN_VERIFICATION_DETECTED: Stop automated interaction on this gate and ask the user to complete verification or use an authorized API."
            )
        elems = list(snap.get("elements") or [])
        lines.append(f"InteractiveNodes ({len(elems)}):")
        for el in elems[:50]:
            ref = el.get("ref", "")
            role = el.get("role", "")
            lbl = el.get("label", "")
            val = el.get("value", "")
            href = el.get("href", "")
            extra = f' value="{val}"' if val else (f" -> {href}" if href else "")
            lines.append(f'  - [ref={ref}] {role} "{lbl}"{extra}')
        excerpt = str(snap.get("text_excerpt") or "").strip()
        if excerpt:
            lines.append("\n[Visible Page Text]:")
            lines.append(excerpt[:3200])
        return "\n".join(lines)

    def _cdp_extract_hud_locked(self, cli: PurePythonCDPClient) -> dict[str, Any]:
        ev = cli.call(
            "Runtime.evaluate",
            {"expression": _ANTIGRAVITY_HUD_JS, "returnByValue": True, "awaitPromise": True},
        )
        val = ((ev.get("result") or {}).get("value")) or {}
        if not isinstance(val, dict):
            val = {"url": "", "title": "", "elements": [], "text_excerpt": str(val)}
        val["hud_text"] = self._format_antigravity_hud(self._active_backend, val)
        return val

    def _emu_load_request_locked(
        self,
        url: str,
        *,
        method: str = "GET",
        form_data: dict[str, str] | None = None,
        allow_loopback: bool = False,
        push_history: bool = True,
    ) -> dict[str, Any]:
        err = check_browser_url_safety(url, allow_loopback=allow_loopback)
        if err:
            return {"ok": False, "error": err}

        data_bytes: bytes | None = None
        eff_url = url
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Obscura/1.1 MatrixAgent/1.1.0",
            "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        }
        if form_data is not None:
            encoded = urllib.parse.urlencode(form_data)
            if method.upper() == "POST":
                data_bytes = encoded.encode("utf-8")
                headers["Content-Type"] = "application/x-www-form-urlencoded"
            else:
                sep = "&" if "?" in eff_url else "?"
                eff_url = f"{eff_url}{sep}{encoded}"

        req = urllib.request.Request(eff_url, data=data_bytes, headers=headers, method=method.upper())
        try:
            with self._http_opener.open(req, timeout=14.0) as resp:
                final_url = str(resp.geturl() or eff_url)
                final_err = check_browser_url_safety(final_url, allow_loopback=allow_loopback)
                if final_err:
                    return {"ok": False, "error": f"Redirect blocked: {final_err}"}
                raw_body = resp.read(450_000).decode("utf-8", errors="replace")
        except Exception as exc:
            return {"ok": False, "error": f"HTTP navigation error for `{eff_url}`: {exc}"}

        if push_history and self._emu_url != "about:blank":
            self._emu_history.append((self._emu_url, self._emu_html))
            self._emu_history = self._emu_history[-20:]
        self._emu_url = final_url
        self._emu_html = raw_body
        return self._emu_extract_hud_locked()

    def _emu_extract_hud_locked(self) -> dict[str, Any]:
        parser = _InteractiveHTMLHUDParser(self._emu_url)
        parser.feed(self._emu_html)
        self._emu_parser = parser
        low_html = self._emu_html.lower()
        has_cap = any(k in low_html for k in _CAPTCHA_KEYWORDS)
        elems = [
            {
                "ref": e.ref,
                "role": e.role,
                "tag": e.tag,
                "label": e.label,
                "href": e.href,
                "value": e.value,
            }
            for e in parser.elements
        ]
        snap = {
            "ok": True,
            "backend": "builtin_dom_hud_emulator",
            "url": self._emu_url,
            "title": " ".join(parser.title.split())[:180],
            "has_captcha": has_cap,
            "interactive_count": len(elems),
            "elements": elems,
            "text_excerpt": parser.clean_text(),
        }
        snap["hud_text"] = self._format_antigravity_hud("builtin_dom_hud_emulator", snap)
        return snap

    @staticmethod
    def _extract_ref(args: dict[str, Any]) -> str:
        raw = str(args.get("ref") or args.get("element_ref") or "").strip()
        return raw.lstrip("[").rstrip("]").replace("ref=", "").strip()

    def execute(self, **kwargs: Any) -> dict[str, Any]:
        """Keyword convenience wrapper around `execute_action(...)`."""
        return self.execute_action(dict(kwargs))

    def execute_action(self, args: dict[str, Any]) -> dict[str, Any]:
        """Unified Antigravity + Obscura Browser Action Dispatcher."""
        action = str(args.get("action") or "snapshot").strip().lower()
        allow_loop = bool(args.get("allow_loopback", False))

        if action == "status":
            return {"ok": True, **self.snapshot()}
        if action in ("install", "install_obscura"):
            return self.install_obscura_binary()
        if action == "close":
            self.close_session()
            return {"ok": True, "status": "browser_session_closed"}

        with self._lock:
            self.total_actions_executed += 1
            cli = self._ensure_cdp_connected_locked(allow_loopback=allow_loop)
            res = (
                self._execute_cdp_action_locked(cli, action, args, allow_loopback=allow_loop)
                if cli is not None
                else self._execute_emu_action_locked(action, args, allow_loopback=allow_loop)
            )
            self.recent_steps.append(
                {
                    "ts_ms": int(time.time() * 1000),
                    "action": action,
                    "backend": self._active_backend,
                    "url": str(res.get("url") or ""),
                    "title": str(res.get("title") or "")[:100],
                    "ok": bool(res.get("ok")),
                }
            )
            self.recent_steps = self.recent_steps[-25:]
            return res

    def _execute_cdp_action_locked(
        self,
        cli: PurePythonCDPClient,
        action: str,
        args: dict[str, Any],
        *,
        allow_loopback: bool = False,
    ) -> dict[str, Any]:
        if action in ("goto", "navigate", "open"):
            url = str(args.get("url") or "").strip()
            if url and not url.startswith(("http://", "https://")):
                url = f"https://{url}"
            err = check_browser_url_safety(url, allow_loopback=allow_loopback)
            if err:
                return {"ok": False, "error": err}
            cli.call("Page.navigate", {"url": url})
            deadline = time.time() + float(args.get("wait_sec") or 4.5)
            time.sleep(0.35)
            while time.time() < deadline:
                st = cli.call("Runtime.evaluate", {"expression": "document.readyState", "returnByValue": True})
                if ((st.get("result") or {}).get("value")) == "complete":
                    break
                time.sleep(0.18)
            hud = self._cdp_extract_hud_locked(cli)
            return {"ok": True, "backend": self._active_backend, **hud}

        if action == "snapshot":
            hud = self._cdp_extract_hud_locked(cli)
            return {"ok": True, "backend": self._active_backend, **hud}

        if action == "click":
            ref = self._extract_ref(args)
            sel = str(args.get("selector") or "").strip()
            target_js = (
                f"document.querySelector('[data-matrix-ref={json.dumps(ref)}]')"
                if ref
                else f"document.querySelector({json.dumps(sel)})"
            )
            js = (
                f"(() => {{ const el = {target_js}; if (!el) return {{ok:false, error:'Element not found'}}; "
                "el.scrollIntoView({block:'center'}); el.focus && el.focus(); el.click(); "
                "return {ok:true, tag:el.tagName}; })()"
            )
            ev = cli.call("Runtime.evaluate", {"expression": js, "returnByValue": True})
            r_val = (ev.get("result") or {}).get("value") or {}
            if not r_val.get("ok"):
                return {"ok": False, "error": r_val.get("error") or f"Target `{ref or sel}` not found"}
            time.sleep(0.45)
            hud = self._cdp_extract_hud_locked(cli)
            # Re-verify post-click URL against SSRF rules
            post_err = check_browser_url_safety(hud.get("url", ""), allow_loopback=allow_loopback)
            if post_err and str(hud.get("url", "")).startswith("http"):
                cli.call("Page.navigate", {"url": "about:blank"})
                return {"ok": False, "error": f"Navigation blocked: {post_err}"}
            return {"ok": True, "backend": self._active_backend, "clicked": ref or sel, **hud}

        if action in ("fill", "type"):
            ref = self._extract_ref(args)
            sel = str(args.get("selector") or "").strip()
            txt = str(args.get("text") if args.get("text") is not None else (args.get("value") or ""))
            submit = bool(args.get("submit", False))
            target_js = (
                f"document.querySelector('[data-matrix-ref={json.dumps(ref)}]')"
                if ref
                else f"document.querySelector({json.dumps(sel)})"
            )
            js = (
                f"(() => {{ const el = {target_js}; if (!el) return {{ok:false, error:'Input element not found'}}; "
                "el.scrollIntoView({block:'center'}); el.focus(); "
                "const proto = el.tagName === 'TEXTAREA' ? window.HTMLTextAreaElement.prototype : window.HTMLInputElement.prototype; "
                "const setter = Object.getOwnPropertyDescriptor(proto, 'value')?.set; "
                f"if (setter) setter.call(el, {json.dumps(txt)}); else el.value = {json.dumps(txt)}; "
                "el.dispatchEvent(new Event('input', {bubbles:true})); "
                "el.dispatchEvent(new Event('change', {bubbles:true})); "
                f"if ({'true' if submit else 'false'}) {{ if (el.form) el.form.requestSubmit ? el.form.requestSubmit() : el.form.submit(); }} "
                "return {ok:true}; })()"
            )
            ev = cli.call("Runtime.evaluate", {"expression": js, "returnByValue": True})
            r_val = (ev.get("result") or {}).get("value") or {}
            if not r_val.get("ok"):
                return {"ok": False, "error": r_val.get("error") or f"Input `{ref or sel}` not found"}
            if submit:
                time.sleep(0.45)
            hud = self._cdp_extract_hud_locked(cli)
            return {"ok": True, "backend": self._active_backend, "filled": ref or sel, **hud}

        if action == "select":
            ref = self._extract_ref(args)
            val = str(args.get("value") or args.get("text") or "")
            js = (
                f"(() => {{ const el = document.querySelector('[data-matrix-ref={json.dumps(ref)}]'); "
                "if (!el) return {ok:false, error:'Select element not found'}; "
                f"el.value = {json.dumps(val)}; el.dispatchEvent(new Event('change', {{bubbles:true}})); "
                "return {ok:true, value: el.value}; })()"
            )
            ev = cli.call("Runtime.evaluate", {"expression": js, "returnByValue": True})
            r_val = (ev.get("result") or {}).get("value") or {}
            if not r_val.get("ok"):
                return {"ok": False, "error": r_val.get("error") or f"Select `{ref}` not found"}
            hud = self._cdp_extract_hud_locked(cli)
            return {"ok": True, "backend": self._active_backend, **hud}

        if action == "press_key":
            key = str(args.get("key") or "Enter")
            js = (
                f"(() => {{ const el = document.activeElement || document.body; "
                f"el.dispatchEvent(new KeyboardEvent('keydown', {{key:{json.dumps(key)}, bubbles:true}})); "
                f"el.dispatchEvent(new KeyboardEvent('keyup', {{key:{json.dumps(key)}, bubbles:true}})); "
                f"if ({json.dumps(key)} === 'Enter' && el.form) {{ el.form.requestSubmit ? el.form.requestSubmit() : el.form.submit(); }} "
                "return {ok:true}; })()"
            )
            cli.call("Runtime.evaluate", {"expression": js, "returnByValue": True})
            time.sleep(0.35)
            hud = self._cdp_extract_hud_locked(cli)
            return {"ok": True, "backend": self._active_backend, "key_pressed": key, **hud}

        if action == "scroll":
            direction = str(args.get("direction") or "down").lower()
            amt = abs(int(args.get("amount") or 600))
            dy = -amt if direction == "up" else amt
            cli.call("Runtime.evaluate", {"expression": f"window.scrollBy(0, {dy}); true;"})
            time.sleep(0.2)
            hud = self._cdp_extract_hud_locked(cli)
            return {"ok": True, "backend": self._active_backend, "scrolled_px": dy, **hud}

        if action == "back":
            cli.call("Runtime.evaluate", {"expression": "history.back(); true;"})
            time.sleep(0.35)
            hud = self._cdp_extract_hud_locked(cli)
            return {"ok": True, "backend": self._active_backend, **hud}

        if action == "eval_js":
            script = str(args.get("script") or args.get("code") or "document.title")
            ev = cli.call(
                "Runtime.evaluate",
                {"expression": script, "returnByValue": True, "awaitPromise": True},
            )
            hud = self._cdp_extract_hud_locked(cli)
            return {
                "ok": True,
                "backend": self._active_backend,
                "js_result": (ev.get("result") or {}).get("value"),
                **hud,
            }

        if action == "screenshot":
            shot = cli.call("Page.captureScreenshot", {"format": "png"}, timeout=15.0)
            b64_data = str(shot.get("data") or "")
            if not b64_data:
                return {"ok": False, "error": "CDP captureScreenshot returned empty image"}
            ws_root = self._workspace_root()
            out_dir = ws_root / "browser_screenshots"
            out_dir.mkdir(parents=True, exist_ok=True)
            raw_fn = re.sub(r"[^a-zA-Z0-9_.-]", "_", str(args.get("filename") or f"obscura_shot_{int(time.time())}.png"))
            if not raw_fn.lower().endswith(".png"):
                raw_fn += ".png"
            out_fp = out_dir / raw_fn
            out_fp.write_bytes(base64.b64decode(b64_data))
            self.screenshots_captured += 1
            rel_p = str(out_fp.relative_to(ws_root)).replace("\\", "/")
            hud = self._cdp_extract_hud_locked(cli)
            return {
                "ok": True,
                "backend": self._active_backend,
                "screenshot_path": rel_p,
                "absolute_screenshot_path": str(out_fp),
                "workspace_artifacts": [rel_p],
                **hud,
            }

        return {"ok": False, "error": f"Unknown obscura_browser action `{action}`"}

    def _execute_emu_action_locked(
        self,
        action: str,
        args: dict[str, Any],
        *,
        allow_loopback: bool = False,
    ) -> dict[str, Any]:
        if action in ("goto", "navigate", "open"):
            url = str(args.get("url") or "").strip()
            if url and not url.startswith(("http://", "https://")):
                url = f"https://{url}"
            return self._emu_load_request_locked(url, allow_loopback=allow_loopback)

        if action in ("snapshot", "scroll"):
            if self._emu_url == "about:blank":
                return {"ok": True, "backend": "builtin_dom_hud_emulator", "url": "about:blank", "title": "", "elements": [], "hud_text": "[OBSCURA_BROWSER_HUD · about:blank]"}
            return self._emu_extract_hud_locked()

        if action == "back":
            if not self._emu_history:
                return {"ok": False, "error": "No previous page in browser history"}
            prev_u, prev_h = self._emu_history.pop()
            self._emu_url, self._emu_html = prev_u, prev_h
            return self._emu_extract_hud_locked()

        parser = self._emu_parser
        if parser is None:
            return {"ok": False, "error": "No active page loaded — call `action='goto'` with a `url` first"}

        ref = self._extract_ref(args)
        target_el = next((e for e in parser.elements if e.ref == ref), None) if ref else None

        if action in ("fill", "type", "select"):
            if target_el is None:
                return {"ok": False, "error": f"Interactive ref `{ref}` not found in current HUD"}
            txt = str(args.get("text") if args.get("text") is not None else (args.get("value") or ""))
            target_el.value = txt
            if 0 <= target_el.form_idx < len(parser.forms) and target_el.name:
                parser.forms[target_el.form_idx].fields[target_el.name] = txt
            if bool(args.get("submit", False)) and 0 <= target_el.form_idx < len(parser.forms):
                fm = parser.forms[target_el.form_idx]
                return self._emu_load_request_locked(
                    fm.action, method=fm.method, form_data=dict(fm.fields), allow_loopback=allow_loopback
                )
            snap = {
                "ok": True,
                "backend": "builtin_dom_hud_emulator",
                "filled": ref,
                "url": self._emu_url,
                "title": " ".join(parser.title.split())[:180],
                "elements": [
                    {"ref": e.ref, "role": e.role, "tag": e.tag, "label": e.label, "href": e.href, "value": e.value}
                    for e in parser.elements
                ],
                "text_excerpt": parser.clean_text(),
            }
            snap["hud_text"] = self._format_antigravity_hud("builtin_dom_hud_emulator", snap)
            return snap

        if action in ("click", "press_key"):
            if action == "press_key" and parser.forms:
                fm0 = parser.forms[0]
                return self._emu_load_request_locked(
                    fm0.action, method=fm0.method, form_data=dict(fm0.fields), allow_loopback=allow_loopback
                )
            if target_el is None:
                return {"ok": False, "error": f"Interactive ref `{ref}` not found in current HUD"}
            if target_el.tag == "a" and target_el.href:
                return self._emu_load_request_locked(target_el.href, allow_loopback=allow_loopback)
            if 0 <= target_el.form_idx < len(parser.forms):
                fm = parser.forms[target_el.form_idx]
                fields = dict(fm.fields)
                if target_el.name:
                    fields[target_el.name] = target_el.value
                return self._emu_load_request_locked(
                    fm.action, method=fm.method, form_data=fields, allow_loopback=allow_loopback
                )
            return self._emu_extract_hud_locked()

        if action == "screenshot":
            # Save clean HTML/Markdown DOM snapshot artifact when running in pure-Python headless mode
            ws_root = self._workspace_root()
            out_dir = ws_root / "browser_screenshots"
            out_dir.mkdir(parents=True, exist_ok=True)
            hud_now = self._emu_extract_hud_locked()
            out_fp = out_dir / f"obscura_hud_snapshot_{int(time.time())}.md"
            out_fp.write_text(str(hud_now["hud_text"]) + "\n", encoding="utf-8")
            rel_p = str(out_fp.relative_to(ws_root)).replace("\\", "/")
            return {**hud_now, "screenshot_path": rel_p, "workspace_artifacts": [rel_p]}

        if action == "eval_js":
            return {
                "ok": False,
                "error": "V8 JS evaluation requires Obscura (`action='install_obscura'`) or a local Chromium/Edge binary.",
            }

        return {"ok": False, "error": f"Unknown obscura_browser action `{action}`"}

    def close_session(self) -> None:
        with self._lock:
            if self._cdp_client is not None:
                self._cdp_client.close()
                self._cdp_client = None
            if self._daemon_proc is not None:
                try:
                    self._daemon_proc.terminate()
                    self._daemon_proc.wait(timeout=1.5)
                except Exception:
                    try:
                        self._daemon_proc.kill()
                    except Exception:
                        pass
                self._daemon_proc = None

    def close(self) -> None:
        self.close_session()

    def snapshot(self) -> dict[str, Any]:
        obs_bin = find_obscura_binary(self.bin_dir)
        chr_bin = find_system_chromium_binary()
        return {
            "version": "matrix-obscura-browser/1.2.0",
            "upstream_engine_repo": f"https://github.com/{OBSCURA_GITHUB_REPO}",
            "paradigm": "Antigravity [ref=eN] Interactive HUD + Obscura Rust/V8 Stealth CDP Engine",
            "obscura_binary_installed": obs_bin is not None,
            "obscura_binary_path": str(obs_bin) if obs_bin else "",
            "system_chromium_fallback_available": chr_bin is not None,
            "system_chromium_path": str(chr_bin) if chr_bin else "",
            "active_backend": self._active_backend,
            "cdp_port": self._cdp_port,
            "stealth_mode": self._stealth_enabled,
            "current_url": self._emu_url if self._active_backend == "builtin_dom_hud_emulator" else (
                self.recent_steps[-1]["url"] if self.recent_steps else "about:blank"
            ),
            "last_title": self.recent_steps[-1]["title"] if self.recent_steps else "",
            "total_actions_executed": self.total_actions_executed,
            "screenshots_captured": self.screenshots_captured,
            "recent_steps": list(reversed(self.recent_steps[-10:])),
        }
