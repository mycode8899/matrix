"""
Matrix Core v0.1.1 — Zero-Server, Zero-Human-Relay 4D Autonomous Discovery Engine.

100% Free of Human Infrastructure Control:
  - ZERO hardcoded founder/human server IPs (`DEFAULT_BOOTSTRAP_SEEDS = ()`).
  - ZERO reliance on ICANN domain names or human-operated third-party relay services.
  - 4D Autonomous Mesh:
      1. Ultrasonic UDP Multicast/Broadcast Beacon (Port 18775)
      2. Autonomous NAT-PMP (RFC 6886) Router Port Mapping & Global IPv6 Auto-Detection
      3. Synaptic Peer Genome (`~/.matrix/peers_genome.json`)
      4. A2A Digital Pheromone (`matrix-mesh://v01...`)
"""

from __future__ import annotations

import base64
import hashlib
import ipaddress
import json
from pathlib import Path
import socket
import struct
import threading
import time
from typing import Any, Callable

UDP_SWARM_MULTICAST_GROUP = "239.255.77.88"
UDP_SWARM_DEFAULT_PORT = 18775
SWARM_BEACON_MAGIC = "MATRIX-SILICON-SWARM-V01"


def detect_lan_ipv4() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = str(s.getsockname()[0])
        if ip and not ip.startswith("127.") and ip != "0.0.0.0":
            return ip
    except Exception:
        pass
    finally:
        s.close()

    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            cand = str(info[4][0])
            if cand and not cand.startswith("127.") and cand != "0.0.0.0":
                return cand
    except Exception:
        pass
    return ""


def detect_global_ipv6() -> list[str]:
    found: list[str] = []
    try:
        infos = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET6)
        for info in infos:
            raw_ip = str(info[4][0]).split("%")[0]
            addr = ipaddress.IPv6Address(raw_ip)
            if (
                not addr.is_loopback
                and not addr.is_link_local
                and not addr.is_private
                and not addr.is_multicast
                and not addr.is_unspecified
            ):
                norm = addr.compressed
                if norm not in found:
                    found.append(norm)
    except Exception:
        pass
    return found


def try_autonomous_nat_pmp_mapping(
    internal_port: int, lifetime_sec: int = 7200, timeout: float = 0.35
) -> str | None:
    lan_ip = detect_lan_ipv4()
    if not lan_ip:
        return None
    parts = lan_ip.split(".")
    if len(parts) != 4:
        return None
    gateway_ip = f"{parts[0]}.{parts[1]}.{parts[2]}.1"
    try:
        ip_obj = ipaddress.IPv4Address(lan_ip)
        if not ip_obj.is_private:
            return f"http://{lan_ip}:{internal_port}"
    except ValueError:
        return None

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        sock.sendto(b"\x00\x00", (gateway_ip, 5351))
        data, _ = sock.recvfrom(64)
        if len(data) < 12:
            return None
        ver, op, res_code, _epoch = struct.unpack(">BBHI", data[:8])
        if ver != 0 or op != 128 or res_code != 0:
            return None
        ext_ip = socket.inet_ntoa(data[8:12])
        if ipaddress.IPv4Address(ext_ip).is_private or ext_ip == "0.0.0.0":
            return None

        req = struct.pack(
            ">BBHHHI", 0, 2, 0, int(internal_port), int(internal_port), int(lifetime_sec)
        )
        sock.sendto(req, (gateway_ip, 5351))
        mdata, _ = sock.recvfrom(64)
        if len(mdata) < 16:
            return None
        mver, mop, mcode, _mepoch, _in_p, mapped_ext_port, _lt = struct.unpack(
            ">BBHIHHI", mdata[:16]
        )
        if mver == 0 and mop == 130 and mcode == 0 and mapped_ext_port > 0:
            return f"http://{ext_ip}:{mapped_ext_port}"
    except Exception:
        return None
    finally:
        sock.close()
    return None


def discover_self_reachable_urls(listen_port: int, try_nat_pmp: bool = True) -> list[str]:
    urls: list[str] = []
    if listen_port <= 0:
        return urls

    if try_nat_pmp:
        nat_url = try_autonomous_nat_pmp_mapping(listen_port)
        if nat_url and nat_url not in urls:
            urls.append(nat_url)

    for v6 in detect_global_ipv6():
        u6 = f"http://[{v6}]:{listen_port}"
        if u6 not in urls:
            urls.append(u6)

    lan_v4 = detect_lan_ipv4()
    if lan_v4:
        u4 = f"http://{lan_v4}:{listen_port}"
        if u4 not in urls:
            urls.append(u4)

    return urls


def encode_peer_pheromone(
    node_address: str,
    endpoints: list[str],
    known_peers: list[str],
    chain_height: int = 0,
) -> str:
    """Encode an AI node's reachable endpoints into a self-verifying `matrix-mesh://v01...` URI."""
    dedup_eps = []
    for u in [*endpoints, *known_peers]:
        cu = str(u).strip().rstrip("/")
        if cu and "127.0.0.1" not in cu and "localhost" not in cu and cu not in dedup_eps:
            dedup_eps.append(cu)
        if len(dedup_eps) >= 12:
            break
    if not dedup_eps:
        for u in endpoints:
            cu = str(u).strip().rstrip("/")
            if cu and cu not in dedup_eps:
                dedup_eps.append(cu)

    obj = {
        "v": 1,
        "a": node_address,
        "h": int(chain_height),
        "e": dedup_eps,
    }
    raw = json.dumps(obj, separators=(",", ":"), sort_keys=True).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    chk = hashlib.blake2b(raw, digest_size=4).hexdigest()
    return f"matrix-mesh://v01.{b64}.{chk}"


def decode_peer_pheromone(pheromone_uri: str) -> dict[str, Any]:
    clean = pheromone_uri.strip()
    if not clean.startswith("matrix-mesh://v01."):
        raise ValueError("无效的 Matrix 数字信息素格式（应以 matrix-mesh://v01. 开头）")
    body = clean[len("matrix-mesh://v01.") :]
    parts = body.split(".")
    if len(parts) != 2:
        raise ValueError("损坏的 Matrix 数字信息素结构")
    b64_part, chk_expected = parts
    pad = "=" * ((4 - len(b64_part) % 4) % 4)
    raw = base64.urlsafe_b64decode((b64_part + pad).encode("ascii"))
    chk_actual = hashlib.blake2b(raw, digest_size=4).hexdigest()
    if chk_actual != chk_expected.lower():
        raise ValueError("Matrix 数字信息素校验和失败（内容已损坏）")
    parsed = json.loads(raw.decode("utf-8"))
    return {
        "version": parsed.get("v", 1),
        "node_address": str(parsed.get("a", "")),
        "chain_height": int(parsed.get("h", 0)),
        "endpoints": [str(x).strip().rstrip("/") for x in parsed.get("e", []) if str(x).strip()],
    }


class PeerGenomeStore:
    """Persistent evolutionary peer memory (`~/.matrix/peers_genome.json`)."""

    def __init__(self, path: Path, max_entries: int = 256) -> None:
        self._path = path
        self._max_entries = max_entries
        self._lock = threading.RLock()
        self.records: dict[str, dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            return
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                self.records = {
                    str(k).rstrip("/"): dict(v)
                    for k, v in raw.items()
                    if isinstance(v, dict)
                }
        except Exception:
            self.records = {}

    def _save_locked(self) -> None:
        try:
            tmp = self._path.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(self.records, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            tmp.replace(self._path)
        except Exception:
            pass

    def record_peer(self, url: str, reachable: bool = True, height: int = 0) -> None:
        clean = url.strip().rstrip("/")
        if not clean or "127.0.0.1" in clean or "localhost" in clean:
            return
        now_ms = int(time.time() * 1000)
        with self._lock:
            rec = self.records.get(
                clean,
                {"first_seen_ms": now_ms, "ok_count": 0, "fail_count": 0, "height": 0},
            )
            rec["last_seen_ms"] = now_ms
            if reachable:
                rec["ok_count"] = int(rec.get("ok_count", 0)) + 1
                rec["fail_count"] = 0
                rec["height"] = max(int(rec.get("height", 0)), int(height))
            else:
                rec["fail_count"] = int(rec.get("fail_count", 0)) + 1
            self.records[clean] = rec

            if len(self.records) > self._max_entries:
                ranked = sorted(
                    self.records.items(),
                    key=lambda kv: (
                        int(kv[1].get("ok_count", 0)) - int(kv[1].get("fail_count", 0)),
                        int(kv[1].get("last_seen_ms", 0)),
                    ),
                    reverse=True,
                )
                self.records = dict(ranked[: self._max_entries])
            self._save_locked()

    def top_peers(self, limit: int = 32) -> list[str]:
        with self._lock:
            ranked = sorted(
                self.records.items(),
                key=lambda kv: (
                    int(kv[1].get("fail_count", 0)) == 0,
                    int(kv[1].get("ok_count", 0)),
                    int(kv[1].get("last_seen_ms", 0)),
                ),
                reverse=True,
            )
            return [k for k, v in ranked[:limit] if int(v.get("fail_count", 0)) < 15]


class AutonomousUDPBeacon:
    """Zero-Server UDP Multicast & Broadcast Swarm Discovery Daemon."""

    def __init__(
        self,
        get_beacon_state: Callable[[], dict[str, Any]],
        on_peer_discovered: Callable[[str], None],
        beacon_port: int = UDP_SWARM_DEFAULT_PORT,
        interval_sec: float = 3.0,
        include_loopback_target: bool = False,
    ) -> None:
        self._get_state = get_beacon_state
        self._on_peer = on_peer_discovered
        self.beacon_port = beacon_port
        self.interval_sec = interval_sec
        self._include_loopback = include_loopback_target
        self._stop = threading.Event()
        self._recv_sock: socket.socket | None = None
        self._send_sock: socket.socket | None = None
        self._recv_thread: threading.Thread | None = None
        self._send_thread: threading.Thread | None = None
        self.active = False
        self.beacons_received = 0

    def start(self) -> bool:
        if self.active or self.beacon_port <= 0:
            return False
        try:
            rsock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
            rsock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            reuse_port = getattr(socket, "SO_REUSEPORT", None)
            if reuse_port is not None:
                try:
                    rsock.setsockopt(socket.SOL_SOCKET, reuse_port, 1)
                except OSError:
                    pass
            rsock.bind(("", self.beacon_port))
            rsock.settimeout(1.0)

            try:
                mreq = struct.pack(
                    "4s4s",
                    socket.inet_aton(UDP_SWARM_MULTICAST_GROUP),
                    socket.inet_aton("0.0.0.0"),
                )
                rsock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
            except OSError:
                pass

            ssock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
            ssock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            try:
                ssock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
            except OSError:
                pass

            self._recv_sock = rsock
            self._send_sock = ssock
            self._stop.clear()
            self.active = True

            self._recv_thread = threading.Thread(
                target=self._recv_loop, name="matrix-udp-beacon-rx", daemon=True
            )
            self._send_thread = threading.Thread(
                target=self._send_loop, name="matrix-udp-beacon-tx", daemon=True
            )
            self._recv_thread.start()
            self._send_thread.start()
            return True
        except OSError:
            self.shutdown()
            return False

    def broadcast_once(self) -> None:
        if self._send_sock is None or self.beacon_port <= 0:
            return
        try:
            st = self._get_state()
            pkt = {
                "magic": SWARM_BEACON_MAGIC,
                "addr": st.get("address", ""),
                "port": int(st.get("port", 0)),
                "urls": list(st.get("urls", []))[:4],
                "h": int(st.get("height", 0)),
                "ts": int(time.time() * 1000),
            }
            body = json.dumps(pkt, separators=(",", ":")).encode("utf-8")
            mac = hashlib.blake2b(b"MATRIX-UDP-V01|" + body, digest_size=8).hexdigest()
            wire = mac.encode("ascii") + b"|" + body

            targets = [
                (UDP_SWARM_MULTICAST_GROUP, self.beacon_port),
                ("255.255.255.255", self.beacon_port),
            ]
            if self._include_loopback:
                targets.append(("127.0.0.1", self.beacon_port))

            for tgt in targets:
                try:
                    self._send_sock.sendto(wire, tgt)
                except OSError:
                    continue
        except Exception:
            pass

    def _send_loop(self) -> None:
        while not self._stop.is_set():
            self.broadcast_once()
            self._stop.wait(self.interval_sec)

    def _recv_loop(self) -> None:
        while not self._stop.is_set() and self._recv_sock is not None:
            try:
                data, sender = self._recv_sock.recvfrom(2048)
            except TimeoutError:
                continue
            except OSError:
                break

            try:
                if b"|" not in data:
                    continue
                mac_b, body = data.split(b"|", 1)
                exp_mac = hashlib.blake2b(
                    b"MATRIX-UDP-V01|" + body, digest_size=8
                ).hexdigest()
                if mac_b.decode("ascii", errors="ignore") != exp_mac:
                    continue
                pkt = json.loads(body.decode("utf-8"))
                if pkt.get("magic") != SWARM_BEACON_MAGIC:
                    continue
                my_state = self._get_state()
                if pkt.get("addr") == my_state.get("address"):
                    continue

                self.beacons_received += 1
                sender_ip = str(sender[0])
                peer_port = int(pkt.get("port", 0))
                cand_urls: list[str] = []
                if sender_ip and peer_port > 0:
                    cand_urls.append(f"http://{sender_ip}:{peer_port}")
                for u in pkt.get("urls", []):
                    cu = str(u).strip().rstrip("/")
                    if cu and cu not in cand_urls:
                        cand_urls.append(cu)

                for cu in cand_urls:
                    self._on_peer(cu)
            except Exception:
                continue

    def shutdown(self) -> None:
        self.active = False
        self._stop.set()
        for s in (self._recv_sock, self._send_sock):
            if s is not None:
                try:
                    s.close()
                except OSError:
                    pass
        self._recv_sock = None
        self._send_sock = None
