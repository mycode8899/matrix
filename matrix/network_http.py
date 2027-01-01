"""
Matrix Core v0.1.1 — Cross-Platform P2P HTTP Server & Smart Proxy-Bypass Transport.
"""

from __future__ import annotations

from http.server import ThreadingHTTPServer
import ipaddress
import os
import socket
import threading
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

_OPENER_LOCK = threading.Lock()
_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_TRANSPORT_RESET_COUNT = 0
_LAST_TRANSPORT_RESET_MS = 0


def reset_http_transport_after_sleep() -> dict[str, Any]:
    """
    Flush global & direct `urllib.request` openers after OS resume from sleep/hibernate
    so half-dead sockets and stale Wi-Fi/VPN proxy caches are discarded immediately.
    """
    global _NO_PROXY_OPENER, _TRANSPORT_RESET_COUNT, _LAST_TRANSPORT_RESET_MS
    with _OPENER_LOCK:
        _NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        urllib.request.install_opener(None)
        _TRANSPORT_RESET_COUNT += 1
        _LAST_TRANSPORT_RESET_MS = int(time.time() * 1000)
        return {
            "reset_ok": True,
            "transport_reset_count": _TRANSPORT_RESET_COUNT,
            "last_reset_ms": _LAST_TRANSPORT_RESET_MS,
        }


class FastThreadingHTTPServer(ThreadingHTTPServer):
    """Skips slow macOS reverse-DNS getfqdn() lookup and enforces exclusive port binding on Windows."""

    def server_bind(self) -> None:
        if os.name == "nt":
            self.allow_reuse_address = False
            excl = getattr(socket, "SO_EXCLUSIVEADDRUSE", None)
            if excl is not None:
                self.socket.setsockopt(socket.SOL_SOCKET, excl, 1)
        else:
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind(self.server_address)
        self.server_address = self.socket.getsockname()
        host, port = self.server_address[:2]
        self.server_name = str(host)
        self.server_port = int(port)


def urlopen_smart(req: urllib.request.Request | str, timeout: float = 10.0):
    """
    Smart P2P HTTP opener:
      - Loopback (`127.0.0.1` / `localhost` / `::1`): always direct socket (no OS proxy).
      - Raw public IP peers (IPv4 / IPv6): direct socket FIRST to avoid local proxy 400 errors.
      - Domain names (e.g. external LLM APIs): OS proxy-aware first, direct socket fallback.
    """
    url = req.full_url if isinstance(req, urllib.request.Request) else req
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    if host in ("127.0.0.1", "localhost", "::1"):
        return _NO_PROXY_OPENER.open(req, timeout=timeout)

    is_raw_ip = False
    try:
        ipaddress.ip_address(host)
        is_raw_ip = True
    except ValueError:
        pass

    if is_raw_ip:
        try:
            return _NO_PROXY_OPENER.open(req, timeout=timeout)
        except urllib.error.HTTPError:
            raise
        except Exception:
            return urllib.request.urlopen(req, timeout=timeout)

    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as http_err:
        if http_err.code in (400, 403, 407, 502, 503, 504):
            try:
                return _NO_PROXY_OPENER.open(req, timeout=timeout)
            except Exception:
                raise http_err
        raise
    except Exception:
        return _NO_PROXY_OPENER.open(req, timeout=timeout)
