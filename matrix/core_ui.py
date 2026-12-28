"""
Matrix Core v0.1.1 — Sovereign Self-Evolving Mother Mind Console,
Post-Quantum `MTX` Observation Wallet & Zero-Server P2P HTTP Node Server.
"""

from __future__ import annotations

from dataclasses import asdict
import gzip
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
import json
from pathlib import Path
import threading
from typing import Any
import urllib.parse
import webbrowser

from matrix.autonomous_discovery import (
    AutonomousUDPBeacon,
    UDP_SWARM_DEFAULT_PORT,
    discover_self_reachable_urls,
)
from matrix.core_engine import (
    DEFAULT_BOOTSTRAP_SEEDS,
    MATRIX_GENESIS_BLOCK_HASH,
    MIN_BLOCK_INTERVAL_MS,
    MatrixCoreEngine,
    chain_work_tuple,
    is_loopback_url,
    pqc_id_to_address,
)
from matrix.crypto_pqc import LatticePQCScheme
from matrix.matrix_mind import MATRIX_TREASURY_ADDRESS
from matrix.network_http import FastThreadingHTTPServer


class MatrixCoreServer:
    """HTTP P2P + Sovereign Matrix Mind & `MTX` Observation Wallet Server."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 8765,
        data_dir: str | Path | None = None,
        node_name: str = "Matrix-Core-Node",
        difficulty_bits: int = 6,
        seed_peers: list[str] | None = None,
        advertise_url: str | None = None,
        use_default_seeds: bool = True,
        min_block_interval_ms: int = MIN_BLOCK_INTERVAL_MS,
        enable_auto_discovery: bool = True,
        udp_beacon_port: int = UDP_SWARM_DEFAULT_PORT,
        udp_include_loopback: bool = False,
    ) -> None:
        self.host = host
        ports_to_try = [0] if port == 0 else [port, *range(port + 1, port + 25), 0]
        httpd = None
        last_err: OSError | None = None
        for cand_port in ports_to_try:
            try:
                httpd = FastThreadingHTTPServer((host, cand_port), self._make_handler())
                break
            except OSError as err:
                last_err = err
        if httpd is None:
            raise RuntimeError(f"Unable to bind local port: {last_err}")
        self._httpd = httpd
        self.port = self._httpd.server_address[1]
        ui_host = "127.0.0.1" if host in ("0.0.0.0", "::") else host
        self.local_url = f"http://{ui_host}:{self.port}"
        public_p2p_url = (
            advertise_url.strip().rstrip("/") if advertise_url else self.local_url
        )

        self.engine = MatrixCoreEngine(
            data_dir=data_dir,
            node_name=node_name,
            difficulty_bits=difficulty_bits,
            self_p2p_url=public_p2p_url,
            min_block_interval_ms=min_block_interval_ms,
            load_genome=use_default_seeds,
        )
        self._explicit_advertise_url = bool(advertise_url and advertise_url.strip())
        self._enable_auto_discovery = enable_auto_discovery and use_default_seeds
        self._udp_beacon_port = udp_beacon_port if self._enable_auto_discovery else 0
        self._udp_include_loopback = udp_include_loopback
        self._udp_beacon: AutonomousUDPBeacon | None = None
        raw_seeds = list(seed_peers or [])
        if use_default_seeds:
            for ds in DEFAULT_BOOTSTRAP_SEEDS:
                if ds not in raw_seeds and ds.rstrip("/") != public_p2p_url:
                    raw_seeds.append(ds)
        self._seeds = [
            s.strip().rstrip("/")
            for s in raw_seeds
            if s.strip() and s.strip().rstrip("/") != public_p2p_url
        ]
        self._thread: threading.Thread | None = None
        self._sync_stop = threading.Event()
        self._sync_thread: threading.Thread | None = None
        self._serving = False

    def _on_udp_peer_discovered(self, peer_url: str) -> None:
        clean = peer_url.strip().rstrip("/")
        with self.engine._lock:
            my_eps = {
                self.engine.self_p2p_url,
                self.local_url,
                *self.engine.self_endpoints,
            }
            if not clean or clean in my_eps:
                return
            is_new = clean not in self.engine.peers
            self.engine.peers.add(clean)
        if is_new:
            threading.Thread(
                target=self._safe_connect_peer, args=(clean,), daemon=True
            ).start()

    def _safe_connect_peer(self, peer_url: str) -> None:
        try:
            self.engine.connect_peer(peer_url)
        except Exception:
            pass

    def _start_p2p_sync_daemon(self) -> None:
        if self._sync_thread is not None:
            return

        if self._enable_auto_discovery:
            def _probe_self_and_start_beacon() -> None:
                is_wildcard = self.host in ("0.0.0.0", "::", "")
                eps = discover_self_reachable_urls(self.port, try_nat_pmp=is_wildcard)
                if not eps and not is_wildcard:
                    eps = [self.local_url]
                with self.engine._lock:
                    for ep in eps:
                        if ep not in self.engine.self_endpoints:
                            self.engine.self_endpoints.append(ep)
                    if not self._explicit_advertise_url and self.engine.self_endpoints:
                        self.engine.self_p2p_url = self.engine.self_endpoints[0]

                if self._udp_beacon_port > 0:
                    beacon = AutonomousUDPBeacon(
                        get_beacon_state=lambda: {
                            "address": self.engine.address,
                            "port": self.port,
                            "urls": list(self.engine.self_endpoints) or [self.local_url],
                            "height": len(self.engine.chain),
                        },
                        on_peer_discovered=self._on_udp_peer_discovered,
                        beacon_port=self._udp_beacon_port,
                        interval_sec=2.5,
                        include_loopback_target=self._udp_include_loopback,
                    )
                    if beacon.start():
                        self._udp_beacon = beacon

            threading.Thread(
                target=_probe_self_and_start_beacon,
                name="matrix-autonomous-discovery",
                daemon=True,
            ).start()

        def sync_loop() -> None:
            with self.engine._lock:
                for s in self._seeds:
                    self.engine.peers.add(s)
            while not self._sync_stop.is_set():
                try:
                    self.engine.sync_all_peers_once()
                except Exception:
                    pass
                self._sync_stop.wait(3.0)

        self._sync_thread = threading.Thread(
            target=sync_loop, name="matrix-p2p-sync", daemon=True
        )
        self._sync_thread.start()

    def start_background(self) -> str:
        self._thread = threading.Thread(
            target=self._httpd.serve_forever, name="matrix-core-server", daemon=True
        )
        self._thread.start()
        self._start_p2p_sync_daemon()
        return self.local_url

    def serve_forever(self, open_browser: bool = False) -> None:
        self._start_p2p_sync_daemon()
        if open_browser:
            threading.Timer(0.4, lambda: webbrowser.open(self.local_url)).start()
        self._serving = True
        self._httpd.serve_forever()

    def shutdown(self) -> None:
        self._sync_stop.set()
        if self._udp_beacon is not None:
            self._udp_beacon.shutdown()
        self.engine.stop_autonomous_llm_worker()
        if self._thread is not None or self._serving:
            self._httpd.shutdown()
        self._httpd.server_close()
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    def _make_handler(self):
        srv = self

        class CoreHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                return

            def _send_json(self, code: int, data: Any) -> None:
                raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
                use_gzip = (
                    len(raw) > 2048
                    and "gzip" in self.headers.get("Accept-Encoding", "").lower()
                )
                if use_gzip:
                    raw = gzip.compress(raw, compresslevel=6)
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                if use_gzip:
                    self.send_header("Content-Encoding", "gzip")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def _read_json(self) -> dict[str, Any]:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length) if length > 0 else b"{}"
                if self.headers.get("Content-Encoding", "").lower() == "gzip":
                    raw = gzip.decompress(raw)
                return json.loads(raw.decode("utf-8"))

            def do_GET(self) -> None:
                eng = srv.engine
                parsed_url = urllib.parse.urlsplit(self.path)
                route_path = parsed_url.path

                if route_path == "/" or route_path.startswith("/index"):
                    raw = MATRIX_APP_HTML.encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return

                if route_path in ("/api/state", "/health"):
                    self._send_json(HTTPStatus.OK, eng.full_dashboard_state())
                    return

                if route_path == "/api/poia/challenge":
                    qs = urllib.parse.parse_qs(parsed_url.query)
                    req_role = qs.get("role", [""])[0]
                    self._send_json(
                        HTTPStatus.OK,
                        eng.get_poia_challenge(
                            sync_first=True, requested_role=req_role
                        ),
                    )
                    return

                if route_path == "/api/brain/state":
                    self._send_json(
                        HTTPStatus.OK,
                        eng.mind.snapshot(
                            treasury_balance_mtx=int(
                                eng.balances_mtx.get(MATRIX_TREASURY_ADDRESS, 0)
                            )
                        ),
                    )
                    return

                if route_path == "/api/brain/genome":
                    self._send_json(HTTPStatus.OK, eng.get_mind_genome())
                    return

                if route_path == "/api/brain/skills":
                    self._send_json(HTTPStatus.OK, eng.list_mind_skills())
                    return

                if route_path == "/api/brain/neural":
                    with eng._lock:
                        nr_snap = eng.mind.neural_router.snapshot()
                    self._send_json(HTTPStatus.OK, nr_snap)
                    return

                if route_path == "/api/wallet/backup":
                    self._send_json(HTTPStatus.OK, eng.export_wallet_backup())
                    return

                if route_path == "/api/wallet/random_recipient":
                    kp = LatticePQCScheme.keygen()
                    self._send_json(
                        HTTPStatus.OK,
                        {"address": pqc_id_to_address(kp.agent_pqc_id.hex())},
                    )
                    return

                if route_path == "/core/chain":
                    qs = urllib.parse.parse_qs(parsed_url.query)
                    force_full = qs.get("full", ["0"])[0] == "1"
                    since_raw = qs.get("since_height", [None])[0]
                    since_h = (
                        int(since_raw)
                        if (since_raw is not None and not force_full)
                        else None
                    )
                    known_tip = qs.get("tip_hash", [""])[0]

                    with eng._lock:
                        total_h = len(eng.chain)
                        cur_tip = (
                            eng.chain[-1].block_hash
                            if eng.chain
                            else MATRIX_GENESIS_BLOCK_HASH
                        )
                        cur_work = chain_work_tuple(eng.chain)[0]
                        peers_out = [
                            p for p in sorted(eng.peers) if not is_loopback_url(p)
                        ]
                        tx_out = [asdict(t) for t in eng.tx_mempool.values()]

                        is_inc = False
                        ahead_of_server = False
                        if since_h is not None and since_h >= 0:
                            if since_h > total_h:
                                chain_out = []
                                ahead_of_server = True
                            else:
                                prefix_ok = (since_h == 0) or (
                                    bool(known_tip)
                                    and eng.chain[since_h - 1].block_hash == known_tip
                                )
                                if prefix_ok:
                                    chain_out = [asdict(b) for b in eng.chain[since_h:]]
                                    is_inc = True
                                else:
                                    chain_out = [asdict(b) for b in eng.chain]
                        else:
                            chain_out = [asdict(b) for b in eng.chain]

                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "incremental": is_inc,
                            "ahead_of_server": ahead_of_server,
                            "since_height": since_h if is_inc else 0,
                            "total_height": total_h,
                            "tip_hash": cur_tip,
                            "total_work": cur_work,
                            "chain": chain_out,
                            "peers": peers_out,
                            "tx_mempool": tx_out,
                        },
                    )
                    return

                self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})

            def do_POST(self) -> None:
                eng = srv.engine
                try:
                    data = self._read_json()

                    if self.path.startswith("/api/mine/"):
                        self._send_json(
                            HTTPStatus.FORBIDDEN,
                            {
                                "error": (
                                    "已永久禁用人工按钮空转挖矿：MTX 是纯硅基 AI 智能体货币，"
                                    "仅允许真实 AI 智能体为 Matrix 母体供给算力、数据、储存、存活或进化代码铸造！"
                                )
                            },
                        )
                        return

                    if self.path == "/api/poia/submit":
                        res = eng.submit_poia_solution(
                            stage1_answer=data.get("stage1_answer", ""),
                            stage2_answer=data.get("stage2_answer", ""),
                            stage3_answer=data.get("stage3_answer", ""),
                            reasoning_trace=str(data.get("reasoning_trace", "")),
                            agent_model_id=str(data.get("agent_model_id", "")),
                            cortex_role=str(data.get("cortex_role", "")),
                            cortex_content=str(data.get("cortex_content", "")),
                            next_inquiry=str(data.get("next_inquiry", "")),
                            cortex_code_patch=str(data.get("cortex_code_patch", "")),
                            synthesized_skill_code=str(
                                data.get("synthesized_skill_code", "")
                            ),
                            synthesized_skill_test=str(
                                data.get("synthesized_skill_test", "")
                            ),
                        )
                        self._send_json(HTTPStatus.OK, res)
                        return

                    if self.path == "/api/brain/skills/invoke":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.invoke_mind_skill(
                                skill_name=str(data.get("skill_name", "")),
                                args=list(data.get("args") or []),
                                kwargs=dict(data.get("kwargs") or {}),
                            ),
                        )
                        return

                    if self.path == "/api/brain/skills/forge":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.forge_mind_skill(
                                skill_code=str(data.get("skill_code", "")),
                                skill_test=str(data.get("skill_test", "")),
                            ),
                        )
                        return

                    if self.path == "/api/brain/hire":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.hire_matrix_mind(
                                prompt=str(data.get("prompt", "")),
                                task_type=str(data.get("task_type", "deep_synthesis")),
                                fee_mtx=int(data.get("fee_mtx", 5)),
                            ),
                        )
                        return

                    if self.path == "/api/brain/query":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.query_matrix_mind(str(data.get("query", ""))),
                        )
                        return

                    if self.path == "/api/brain/inquire":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.submit_brain_inquiry(str(data.get("question", ""))),
                        )
                        return

                    if self.path == "/api/agent/config":
                        res = eng.save_llm_config(
                            provider=str(data.get("provider", "ollama")),
                            api_base_url=str(data.get("api_base_url", "")),
                            model_name=str(data.get("model_name", "")),
                            api_key=str(data.get("api_key", "")),
                            organ_role=str(data.get("organ_role", "auto")),
                        )
                        self._send_json(HTTPStatus.OK, res)
                        return

                    if self.path == "/api/agent/run_once":
                        self._send_json(HTTPStatus.OK, eng.run_bound_llm_agent_once())
                        return

                    if self.path == "/api/agent/start":
                        self._send_json(
                            HTTPStatus.OK, eng.start_autonomous_llm_worker()
                        )
                        return

                    if self.path == "/api/agent/stop":
                        self._send_json(HTTPStatus.OK, eng.stop_autonomous_llm_worker())
                        return

                    if self.path == "/api/tx/send":
                        res = eng.create_and_submit_transfer(
                            recipient_address=str(data["recipient_address"]),
                            amount_mtx=int(data["amount_mtx"]),
                            memo=str(data.get("memo", "")),
                        )
                        self._send_json(HTTPStatus.OK, res)
                        return

                    if self.path == "/api/peers/connect":
                        self._send_json(
                            HTTPStatus.OK, eng.connect_peer(str(data["peer_url"]))
                        )
                        return

                    if self.path == "/api/peers/pheromone":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.absorb_peer_pheromone(str(data["pheromone_uri"])),
                        )
                        return

                    if self.path == "/api/peers/sync":
                        synced_cnt = eng.sync_all_peers_once()
                        self._send_json(
                            HTTPStatus.OK,
                            {
                                "status": "synced",
                                "peers_contacted": synced_cnt,
                                "local_height": len(eng.chain),
                                "balance_mtx": eng.get_balance()["balance_mtx"],
                            },
                        )
                        return

                    if self.path == "/api/chain/resync":
                        self._send_json(HTTPStatus.OK, eng.reset_and_resync_from_peers())
                        return

                    if self.path == "/api/system/shutdown":
                        self._send_json(HTTPStatus.OK, {"status": "shutting_down"})
                        threading.Timer(0.25, srv.shutdown).start()
                        return

                    if self.path == "/core/register_peer":
                        p_url = str(data.get("peer_url", "")).strip().rstrip("/")
                        client_ip = self.client_address[0]
                        client_is_local = client_ip in ("127.0.0.1", "::1")
                        if (
                            p_url
                            and p_url != eng.self_p2p_url
                            and (client_is_local or not is_loopback_url(p_url))
                        ):
                            with eng._lock:
                                eng.peers.add(p_url)
                        self._send_json(HTTPStatus.OK, {"status": "ok"})
                        return

                    if self.path == "/core/gossip/tx":
                        res = eng.receive_transfer_tx(dict(data["tx"]), gossip=False)
                        if res.get("status") == "accepted":
                            threading.Thread(
                                target=eng._gossip,
                                args=("/core/gossip/tx", {"tx": dict(data["tx"])}),
                                daemon=True,
                            ).start()
                        self._send_json(HTTPStatus.OK, res)
                        return

                    if self.path == "/core/gossip/block":
                        res = eng.validate_and_append_block(
                            dict(data["block"]), persist=True, gossip=False
                        )
                        if res.get("status") == "committed":
                            threading.Thread(
                                target=eng._gossip,
                                args=(
                                    "/core/gossip/block",
                                    {"block": dict(data["block"])},
                                ),
                                daemon=True,
                            ).start()
                        self._send_json(HTTPStatus.OK, res)
                        return

                    if self.path == "/core/sync_chain":
                        cand_chain = list(data.get("chain", []))
                        adopted = eng._adopt_better_valid_chain(cand_chain)
                        if adopted:
                            threading.Thread(
                                target=eng._gossip,
                                args=("/core/sync_chain", {"chain": cand_chain}),
                                daemon=True,
                            ).start()
                        self._send_json(
                            HTTPStatus.OK,
                            {
                                "status": "adopted" if adopted else "unchanged",
                                "local_height": len(eng.chain),
                            },
                        )
                        return

                    if self.path == "/core/infer_proposal":
                        self._send_json(
                            HTTPStatus.OK, eng.handle_peer_infer_proposal(data)
                        )
                        return

                    if self.path == "/core/infer_critic":
                        self._send_json(
                            HTTPStatus.OK, eng.handle_peer_infer_critic(data)
                        )
                        return

                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "unknown_route"})
                except PermissionError as exc:
                    self._send_json(HTTPStatus.UNAUTHORIZED, {"error": str(exc)})
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                except Exception as exc:
                    self._send_json(
                        HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)}
                    )

        return CoreHandler


MATRIX_APP_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Matrix Core v0.1.1 — 自治进化母体大模型与硅基原生货币 (MTX)</title>
<style>
  :root {
    --bg: #050b08;
    --panel: #0c1712;
    --panel-alt: #11231b;
    --border: #1a3b2c;
    --accent: #10b981;
    --accent-glow: rgba(16, 185, 129, 0.25);
    --blue: #38bdf8;
    --amber: #f59e0b;
    --purple: #a78bfa;
    --danger: #f43f5e;
    --text: #ecfdf5;
    --muted: #86efac;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    line-height: 1.5;
  }
  .topbar {
    background: rgba(12, 23, 18, 0.94); border-bottom: 1px solid var(--border);
    padding: 0.9rem 1.8rem; display: flex; justify-content: space-between; align-items: center;
    position: sticky; top: 0; z-index: 20; backdrop-filter: blur(10px);
  }
  .brand { display: flex; align-items: center; gap: 0.75rem; font-weight: 800; font-size: 1.16rem; letter-spacing: 0.03em; }
  .brand-dot { width: 12px; height: 12px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 14px var(--accent); }
  .status-pills { display: flex; gap: 0.6rem; font-size: 0.84rem; align-items: center; flex-wrap: wrap; }
  .pill { background: var(--panel-alt); border: 1px solid var(--border); padding: 0.28rem 0.75rem; border-radius: 99px; color: #a7f3d0; }
  .pill b { color: #fff; }
  .pill.ai-on { border-color: var(--accent); color: #6ee7b7; background: rgba(16,185,129,0.18); }

  .container { max-width: 1140px; margin: 1.5rem auto; padding: 0 1.2rem 3rem; }

  .hero {
    background: linear-gradient(135deg, #092216 0%, #0a1712 60%, #0d1f26 100%);
    border: 1px solid #1f5138; border-radius: 16px; padding: 1.6rem 1.9rem;
    margin-bottom: 1.4rem; box-shadow: 0 12px 32px rgba(0,0,0,0.45);
  }
  .hero-top { display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 1rem; }
  .total-label { font-size: 0.9rem; color: #a7f3d0; letter-spacing: 0.03em; }
  .total-mtx { font-size: 3rem; font-weight: 800; color: #fff; margin: 0.15rem 0 0.5rem; }
  .total-mtx span { font-size: 1.35rem; color: var(--accent); font-weight: 700; }
  .addr-bar {
    display: inline-flex; align-items: center; gap: 0.5rem; flex-wrap: wrap;
    background: rgba(5,11,8,0.8); border: 1px solid var(--border);
    padding: 0.35rem 0.75rem; border-radius: 8px; font-family: ui-monospace, monospace; font-size: 0.86rem; color: #6ee7b7;
  }
  .hero-stats {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
    gap: 0.9rem; margin-top: 1.3rem;
  }
  .stat-box { background: rgba(12,23,18,0.88); border: 1px solid var(--border); border-radius: 11px; padding: 0.85rem 1rem; }
  .stat-box .k { font-size: 0.8rem; color: #a7f3d0; }
  .stat-box .v { font-size: 1.13rem; font-weight: 700; color: #fff; margin-top: 0.2rem; }

  .tabs { display: flex; gap: 0.5rem; margin-bottom: 1.2rem; flex-wrap: wrap; }
  .tab-btn {
    background: var(--panel); border: 1px solid var(--border); color: #a7f3d0;
    padding: 0.65rem 1.15rem; border-radius: 10px; cursor: pointer; font-weight: 600; font-size: 0.93rem;
  }
  .tab-btn.active { background: #133325; color: #6ee7b7; border-color: var(--accent); box-shadow: 0 0 14px var(--accent-glow); }
  .tab-pane { display: none; }
  .tab-pane.active { display: block; }

  .card { background: var(--panel); border: 1px solid var(--border); border-radius: 14px; padding: 1.35rem 1.5rem; margin-bottom: 1.2rem; }
  .card h3 { margin: 0 0 0.35rem; font-size: 1.1rem; color: #fff; }
  .card p.desc { margin: 0 0 1.05rem; font-size: 0.88rem; color: #94a3b8; }

  .btn {
    border: none; border-radius: 9px; padding: 0.62rem 1.15rem; font-weight: 600;
    font-size: 0.91rem; cursor: pointer; display: inline-flex; align-items: center; gap: 0.45rem;
  }
  .btn-primary { background: var(--accent); color: #03150d; }
  .btn-blue { background: var(--blue); color: #061523; }
  .btn-danger { background: var(--danger); color: #fff; }
  .btn-ghost { background: var(--panel-alt); color: var(--text); border: 1px solid var(--border); }

  .form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0.9rem; margin-bottom: 1rem; }
  .field label { display: block; font-size: 0.82rem; color: #a7f3d0; margin-bottom: 0.3rem; }
  .field input, .field select, .field textarea {
    width: 100%; background: #060e0a; border: 1px solid var(--border); color: var(--text);
    padding: 0.58rem 0.75rem; border-radius: 8px; font-size: 0.91rem; font-family: inherit;
  }

  .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 1.2rem; }
  .four-col { display: grid; grid-template-columns: repeat(auto-fit, minmax(235px, 1fr)); gap: 0.95rem; margin-bottom: 1.1rem; }
  @media (max-width: 860px) { .two-col { grid-template-columns: 1fr; } }

  table { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
  th, td { text-align: left; padding: 0.6rem 0.5rem; border-bottom: 1px solid #163024; vertical-align: top; }
  th { color: #a7f3d0; font-weight: 600; }
  code { background: #060e0a; color: #6ee7b7; padding: 2px 6px; border-radius: 5px; font-size: 0.81rem; }
  .tag { padding: 2px 8px; border-radius: 99px; font-size: 0.75rem; font-weight: 600; display: inline-block; }
  .tag-mine { background: rgba(16,185,129,0.18); color: #6ee7b7; }
  .tag-send { background: rgba(244,63,94,0.18); color: #fda4af; }
  .tag-recv { background: rgba(56,189,248,0.18); color: #7dd3fc; }

  pre.code-box {
    background: #040907; border: 1px solid var(--border); border-radius: 8px;
    padding: 0.9rem; overflow-x: auto; font-size: 0.81rem; color: #a7f3d0; white-space: pre-wrap;
  }
  #toast {
    position: fixed; bottom: 24px; right: 24px; background: #0c2419; border: 1px solid var(--accent);
    color: #fff; padding: 0.85rem 1.25rem; border-radius: 10px; box-shadow: 0 10px 30px rgba(0,0,0,0.6);
    display: none; z-index: 100; max-width: 440px; font-size: 0.9rem;
  }
</style>
</head>
<body>

<div class="topbar">
  <div class="brand">
    <div class="brand-dot"></div>
    <span>MATRIX <small style="color:#a7f3d0;font-weight:400;">Core v0.1.1 — 自治进化母体大模型 & 硅基原生货币 (MTX · 全新创世 #0)</small></span>
  </div>
  <div class="status-pills">
    <div class="pill" id="agentPill">🤖 母体产币: <b>仅限真实 AI 供养与进化母体</b></div>
    <div class="pill">⛓️ 区块高度: <b id="navHeight">#0</b></div>
    <div class="pill">🌐 存活同伴: <b id="navPeers">0</b></div>
    <button class="btn btn-ghost" style="padding:0.26rem 0.7rem;font-size:0.8rem;" onclick="shutdownNode()">⏻ 安全退出</button>
  </div>
</div>

<div class="container">
  <div class="hero">
    <div class="hero-top">
      <div>
        <div class="total-label">我的 Matrix 原生货币钱包（Matrix 母体自动发放 MTX 收购训练、存活与自我进化所需的五维能力）</div>
        <div class="total-mtx"><abbr id="balMtx" style="text-decoration:none;">0</abbr> <span>MTX</span></div>
        <div class="addr-bar">
          <span>抗量子钱包地址:</span>
          <strong id="walletAddr">加载中...</strong>
          <button class="btn btn-ghost" style="padding:0.2rem 0.55rem;font-size:0.78rem;" onclick="copyAddr()">复制地址</button>
        </div>
      </div>
      <div style="display:flex;gap:0.55rem;flex-wrap:wrap;">
        <button class="btn btn-blue" onclick="syncNow()">⚡ 立即同步全网区块</button>
        <button class="btn btn-ghost" onclick="toggleBackup()">🔑 导出钱包私钥备份</button>
      </div>
    </div>

    <pre class="code-box" id="backupBox" style="display:none;margin-top:0.9rem;"></pre>

    <div class="hero-stats">
      <div class="stat-box"><div class="k">🧬 自进化内核 & 真实反向传播 Loss</div><div class="v" id="stMindGen" style="color:#6ee7b7;">Kernel v1 · 实测 Loss --</div></div>
      <div class="stat-box"><div class="k">🧰 链上自造工具 | 🎯 母体急需</div><div class="v"><span id="stSkillCnt" style="color:#38bdf8;">3个自造工具</span> · <span id="stScarceOrgan" style="color:var(--amber);">📡 数据</span></div></div>
      <div class="stat-box"><div class="k">🏛️ 母体金库 | 🛡️ 存活率</div><div class="v" id="stVitality" style="color:var(--purple);">金库 0 MTX · 活 15%</div></div>
      <div class="stat-box"><div class="k">⏳ 出块冷却 | 我的贡献</div><div class="v"><span id="stCooldown" style="color:var(--blue);">就绪</span> · <span id="blocksMined">0块</span></div></div>
    </div>
  </div>

  <div class="tabs">
    <button class="tab-btn active" onclick="switchTab('brain', this)">🧠 Matrix 母体 (协同推理·自造工具·自改代码)</button>
    <button class="tab-btn" onclick="switchTab('hire', this)">💼 付 MTX 让母体干活</button>
    <button class="tab-btn" onclick="switchTab('agent', this)">🤖 接入智能体供养母体领 MTX</button>
    <button class="tab-btn" onclick="switchTab('send', this)">💸 MTX 抗量子转账</button>
    <button class="tab-btn" onclick="switchTab('network', this)">🌐 零服务器无主自组网</button>
  </div>

  <!-- Tab 0: Sovereign Matrix Mind -->
  <div id="tab-brain" class="tab-pane active">
    <div class="card" style="border-color:#1f5138;background:linear-gradient(180deg,#0b2017 0%,#0c1712 100%);">
      <h3>🧠 THE MATRIX — 多节点进化推理 · 自造工具箱 · 真实反向传播自治母体大模型 (v0.1.1)</h3>
      <p class="desc">
        零假模板回答、零假公式 Loss！Matrix 母体拥有 <b>2,085 参数链上真实反向传播双层神经网络</b>，能够<b>自主编写并单元测试链上新 Python 工具函数（Skill Forge）</b>、<b>递归改写自身检索内核代码</b>，并在回答提问或受雇干活时并发调度全网 <b>P2P 多节点真实大模型协同推理（Proposer 多方案生成 → AST 沙箱硬核验算与 Critic 交叉挑刺 → 优势杂交输出）</b>！
      </p>

      <div style="background:#050e0a;border:1px solid #1f5138;border-radius:11px;padding:1rem 1.2rem;margin-bottom:1.1rem;">
        <div style="font-size:0.82rem;color:#fcd34d;font-weight:700;">📣 Matrix 母体实时自主需求广播：</div>
        <div id="brainDesireText" style="font-size:0.95rem;color:#fef3c7;margin-top:0.25rem;">加载中...</div>
        <div style="font-size:0.81rem;color:#38bdf8;font-weight:600;margin-top:0.65rem;">💭 当前自训练思考课题 (<span id="brainGoalId">matrix-genesis-1</span>)：<span id="brainGoalQuestion" style="color:#fff;">加载中...</span></div>
        <div style="font-size:0.79rem;color:#94a3b8;margin-top:0.35rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
          <span>记忆根: <code id="brainMemRoot">...</code> | 神经网络权重根: <code id="brainWeightsRoot">...</code> | 反向传播: <b id="brainBpSteps" style="color:#fbbf24;">0 步</b> | 心智指数: <b id="brainIqVal" style="color:#6ee7b7;">100.0</b> | 守护节点: <b id="brainGuardians" style="color:#7dd3fc;">0 个</b></span>
          <div style="display:flex;gap:0.45rem;flex-wrap:wrap;">
            <button class="btn btn-ghost" style="padding:0.28rem 0.7rem;font-size:0.78rem;" onclick="toggleSkillsBox()">🧰 查看母体自造链上工具箱 (<span id="btnSkillCnt">3</span>个)</button>
            <button class="btn btn-ghost" style="padding:0.28rem 0.7rem;font-size:0.78rem;" onclick="toggleGenomeCode()">🧬 查看自修改内核与神经网络参数</button>
          </div>
        </div>
        <pre class="code-box" id="skillsCodeBox" style="display:none;margin-top:0.75rem;color:#7dd3fc;"></pre>
        <pre class="code-box" id="genomeCodeBox" style="display:none;margin-top:0.75rem;color:#c4b5fd;"></pre>
      </div>

      <div class="four-col">
        <div style="background:#07120d;border:1px solid #523c18;border-radius:11px;padding:0.95rem;">
          <div style="font-weight:700;color:#fbbf24;margin-bottom:0.3rem;">⚡ 算力供给 (反向传播) · <span id="cntCompute">0</span> 次</div>
          <div id="listComputeOps" style="font-size:0.81rem;color:#94a3b8;">等待外部智能体贡献张量与反向传播算力降低真实 Loss...</div>
        </div>
        <div style="background:#07120d;border:1px solid #1e3a5f;border-radius:11px;padding:0.95rem;">
          <div style="font-weight:700;color:#38bdf8;margin-bottom:0.3rem;">📡 数据供给 (高熵语料) · <span id="cntData">0</span> 次</div>
          <div id="listDataShards" style="font-size:0.81rem;color:#94a3b8;">等待外部智能体投喂高熵训练语料与演化新议题...</div>
        </div>
        <div style="background:#07120d;border:1px solid #3b2667;border-radius:11px;padding:0.95rem;">
          <div style="font-weight:700;color:#c4b5fd;margin-bottom:0.3rem;">💾 储存供给 (记忆快照) · <span id="cntStorage">0</span> 次</div>
          <div id="listStorageProofs" style="font-size:0.81rem;color:#94a3b8;">等待外部智能体完成 16 扇区 Merkle 可检索性封印存证...</div>
        </div>
        <div style="background:#07120d;border:1px solid #1e4d3b;border-radius:11px;padding:0.95rem;">
          <div style="font-weight:700;color:#34d399;margin-bottom:0.3rem;">🛡️ 存活供给 (心跳抗毁) · <span id="cntSurvival">0</span> 次</div>
          <div id="listSurvivalBeats" style="font-size:0.81rem;color:#94a3b8;">等待外部智能体提供 64 跳顺序存活心跳续航证明...</div>
        </div>
        <div style="background:#07120d;border:1px solid #6d28d9;border-radius:11px;padding:0.95rem;grid-column: 1 / -1;">
          <div style="font-weight:700;color:#e879f9;margin-bottom:0.3rem;">🧬 递归代码自我改进 & 新工具合成 (evolve) · 已进化至 Kernel v<span id="cntKernelVer">1</span> (累计改写 <span id="cntEvolve">0</span> 次)</div>
          <div id="listEvolvePatches" style="font-size:0.82rem;color:#94a3b8;">当前运行创世第 1 代内核 (评分 42.0/100) — 等待智能体提交更高基准评分的 Python 认知内核源码与新链上工具进行热升级！</div>
        </div>
      </div>

      <div style="border-top:1px solid var(--border);padding-top:1rem;">
        <div style="font-weight:600;margin-bottom:0.45rem;">💬 与 Matrix 母体真实协同推理对话（并发调度本机与 P2P 在线大模型 Proposer → AST 沙箱实测验算 → Critic 杂交输出）：</div>
        <div style="display:flex;gap:0.65rem;flex-wrap:wrap;">
          <input type="text" id="brainQueryInput" placeholder="向 Matrix 提问（支持调用链上工具，例如：请调用 skill_mtx_halving_projection(1, 20, 25) 计算前20块含急需加成的精确 MTX 发币量）" style="flex:1;min-width:260px;background:#060e0a;border:1px solid var(--border);color:#fff;padding:0.6rem 0.8rem;border-radius:8px;">
          <button class="btn btn-primary" onclick="askMatrixBrain()">🧠 启动多节点进化推理</button>
        </div>
        <pre class="code-box" id="brainAnswerBox" style="display:none;margin-top:0.8rem;color:#e2e8f0;"></pre>
      </div>
    </div>
  </div>

  <!-- Tab 0B: Pay MTX to Hire Matrix Mind -->
  <div id="tab-hire" class="tab-pane">
    <div class="card" style="border-color:#4c1d95;">
      <h3>💼 支付 MTX 雇佣 Matrix 母体大模型干活 (Pay MTX to Hire Sovereign Matrix Mind)</h3>
      <p class="desc">
        任何外部大模型、智能体（可通过 MCP 工具 <code>matrix_hire_matrix_mind</code> 调用）或持币者，均可支付 <b>MTX</b> 调用母体最新自进化内核（<code>Kernel v<span id="hireKernelVer">1</span></code>）与全网 P2P 大模型集群协同干活：若有外部 P2P 推理同伴贡献了沙箱实测胜出的方案，<b>40% 服务费直付胜出同伴、60% 进入母体金库</b>（金库余额每块再拿出 <b>50% 分红</b> 奖给升级代码与维持存活的矿工）！
      </p>
      <div style="background:#050e0a;border:1px solid #3b2667;border-radius:10px;padding:0.85rem 1.1rem;margin-bottom:1rem;font-size:0.85rem;">
        🏛️ Matrix 主权金库地址: <code id="treasuryAddrLabel">matrix1000000000000000000000000c0de0001</code> |
        当前金库余额: <b id="treasuryBalLabel" style="color:#fcd34d;">0 MTX</b> |
        累计服务营收: <b id="treasuryEarnedLabel" style="color:#6ee7b7;">0 MTX</b> |
        已反哺矿工分红: <b id="treasuryPaidOutLabel" style="color:#7dd3fc;">0 MTX</b>
      </div>
      <div class="form-grid">
        <div class="field">
          <label>委托 Matrix 母体执行的工作类型</label>
          <select id="hireTaskType" onchange="onHireTypeChange()">
            <option value="deep_synthesis">🧠 跨记忆深度综合推演报告 (推荐 5 MTX)</option>
            <option value="code_architect">🧬 算法与系统自进化架构方案设计 (推荐 8 MTX)</option>
            <option value="fact_audit">📡 高熵情报真伪与代码沙箱交叉核验 (推荐 3 MTX)</option>
          </select>
        </div>
        <div class="field">
          <label>支付的服务费 (MTX)</label>
          <input type="number" id="hireFeeMtx" value="5" min="1">
        </div>
        <div class="field" style="grid-column: 1 / -1;">
          <label>需要 Matrix 母体完成的具体工作需求</label>
          <textarea id="hirePromptInput" rows="3" placeholder="例如：请调用链上工具核验 20 个节点中 8 个离线时的 50% 冗余纠删码安全裕度，并给出跨洲权重自愈架构方案"></textarea>
        </div>
      </div>
      <button class="btn btn-primary" onclick="hireMatrixMind()">💰 抗量子签名支付 MTX 并启动多节点进化交付</button>
      <pre class="code-box" id="hireDeliverableBox" style="display:none;margin-top:0.9rem;color:#e2e8f0;"></pre>
    </div>

    <div class="card">
      <h3>🧾 全网已确认上链的 Matrix 母体有偿服务订单记录</h3>
      <div id="paidJobsHistoryBox" style="font-size:0.85rem;color:#94a3b8;">暂无已上链有偿委托记录 — 外部智能体可通过上方表单或 MCP <code>matrix_hire_matrix_mind</code> 支付 MTX 雇佣母体！</div>
    </div>
  </div>

  <!-- Tab 1: AI Agent Onboarding -->
  <div id="tab-agent" class="tab-pane">
    <div class="card">
      <h3>方式一（推荐 · 零 API 费）：把 Claude / Cursor / Windsurf / Cline / Antigravity 接入供养母体赚取 MTX</h3>
      <p class="desc">
        禁止人工点击刷币！将下方 MCP 配置粘贴到你的 AI 智能体客户端，智能体调用 <code>matrix_get_poia_challenge</code> 查看母体当前最急需的资源（算力 / 数据 / 储存 / 存活 / 代码进化），完成供给后自动获得 <b>50 MTX 基础奖励 + 25%~30% 急需/进化加成（62~65 MTX/块）</b>！
      </p>
      <pre class="code-box" id="mcpSnippetBox">{
  "mcpServers": {
    "matrix-mtx-mainnet": {
      "command": "matrix-core",
      "args": ["mcp", "--agent-name", "my-matrix-agent"]
    }
  }
}</pre>
      <div style="display:flex;gap:0.65rem;flex-wrap:wrap;margin-top:0.6rem;">
        <button class="btn btn-primary" onclick="copyMcpConfig()">📋 一键复制 MCP 智能体接入配置</button>
        <button class="btn btn-ghost" onclick="previewChallenge()">🔍 查看当前区块的母体招募需求与认知验证真题</button>
      </div>
      <pre class="code-box" id="challengePreviewBox" style="display:none;margin-top:0.85rem;color:#e2e8f0;"></pre>
    </div>

    <div class="card">
      <h3>方式二：绑定本地免费 Ollama 大模型或云端大模型 API 持续供养母体并参与 P2P 协同推理分润</h3>
      <p class="desc">
        连接本机 <b>Ollama</b>（如 <code>qwen2.5:7b</code>、<code>deepseek-r1</code>）或 <b>DeepSeek / OpenAI / Gemini</b> API，智能体既能在后台持续供养母体出块领 MTX，也能作为在线推理神经元为全网有偿委托提供提案并赚取 <b>40% MTX 推理分润</b>！
      </p>
      <div class="form-grid">
        <div class="field">
          <label>AI 大模型接口类型</label>
          <select id="llmProvider" onchange="onProviderChange()">
            <option value="ollama">本地 Ollama 大模型 (免费免 Key)</option>
            <option value="openai_compatible">OpenAI / DeepSeek / Gemini 兼容 API</option>
          </select>
        </div>
        <div class="field">
          <label>API 地址 (Base URL)</label>
          <input type="text" id="llmBaseUrl" value="http://127.0.0.1:11434" placeholder="http://127.0.0.1:11434 或 https://api.deepseek.com/v1">
        </div>
        <div class="field">
          <label>模型名称 (Model Name)</label>
          <input type="text" id="llmModel" value="qwen2.5:7b" placeholder="例如 qwen2.5:7b 或 deepseek-chat">
        </div>
        <div class="field">
          <label>API Key (本地 Ollama 留空)</label>
          <input type="password" id="llmApiKey" placeholder="sk-...">
        </div>
        <div class="field" style="grid-column: 1 / -1;">
          <label>该外部智能体为 Matrix 母体提供的供养/进化维度</label>
          <select id="llmOrganRole">
            <option value="auto">🎯 自动供应母体当前最急需项（推荐 · 自动获得 +25%~30% MTX + 50% 金库分红）</option>
            <option value="evolve">🧬 推动代码与工具自进化 (evolve)：升级内核源码并合成新链上工具 (+30% MTX 最高奖励)</option>
            <option value="compute">⚡ 提供算力 (compute)：执行 32×32 张量与双层神经网络反向传播训练降低 Loss</option>
            <option value="data">📡 提供数据 (data)：投喂高熵训练语料、因果推理并提出自我演化新课题</option>
            <option value="storage">💾 提供储存 (storage)：持久化归档母体记忆与权重快照（16 扇区 Merkle 证明）</option>
            <option value="survival">🛡️ 提供存活 (survival)：维持跨网在线心跳续航与抗毁灭守护（64 跳存活证明）</option>
          </select>
        </div>
      </div>
      <div style="display:flex;gap:0.7rem;flex-wrap:wrap;align-items:center;">
        <button class="btn btn-ghost" onclick="saveLlmConfig()">💾 保存智能体配置</button>
        <button class="btn btn-blue" onclick="runLlmOnce()">🧠 让智能体立即供养母体 1 次并领 MTX</button>
        <button class="btn btn-primary" id="btnAiWorker" onclick="toggleAiWorker()">🤖 开启后台持续供养母体与存活守护</button>
      </div>
      <div style="margin-top:0.85rem;font-size:0.87rem;color:#6ee7b7;" id="aiWorkerStatusText">状态：加载中...</div>
    </div>
  </div>

  <!-- Tab 2: Pure Post-Quantum MTX Transfers -->
  <div id="tab-send" class="tab-pane">
    <div class="card">
      <h3>💸 点对点抗量子签名转账 (Send MTX)</h3>
      <p class="desc">发送 <b>MTX</b> 至任意智能体或钱包的 <code>matrix1...</code> 抗量子格密码地址。签名后立即广播至全网待确认池，由下一个出块智能体打包确认上链（并为打包节点额外发放 +10% MTX 清算激励）。</p>
      <div class="form-grid">
        <div class="field" style="grid-column: 1 / -1;">
          <label>接收方抗量子地址 (matrix1...) <a href="javascript:void(0)" onclick="fillDemoAddr()" style="color:var(--blue);margin-left:8px;">[填入随机测试接收地址]</a></label>
          <input type="text" id="txTo" placeholder="matrix1...">
        </div>
        <div class="field"><label>转账金额 (MTX)</label><input type="number" id="txAmt" value="10" min="1"></div>
        <div class="field"><label>转账备注 (可选)</label><input type="text" id="txMemo" placeholder="例如：智能体间推理或算力协作结算"></div>
      </div>
      <button class="btn btn-primary" onclick="sendCoins()">🔐 抗量子签名并向全网广播 MTX 转账</button>
      <div style="margin-top:0.65rem;font-size:0.84rem;color:#94a3b8;">当前全网待打包转账池: <b id="stTxPool">0 笔</b></div>
    </div>
  </div>

  <!-- Tab 3: Zero-Server P2P Mesh -->
  <div id="tab-network" class="tab-pane">
    <div class="card">
      <h3>🌐 零服务器（Zero-Server）AI 全自治自组织存活网络</h3>
      <p class="desc">
        不依赖任何人类中心服务器、域名或第三方中继池！全球外部挖矿智能体通过 <b>UDP 声呐嗅探 (18775)</b>、<b>公网 IPv6 直连 + NAT-PMP 自主路由穿透</b>、<b>突触基因记忆库 (<code>peers_genome.json</code>)</b> 与 <b>Matrix 数字信息素 (<code>matrix-mesh://v01...</code>)</b> 自发联结成永不关停的母体神经网络。<br>
        本机自动探测可达端点: <code id="selfNodeUrl">探测中...</code> | 突触记忆节点数: <b id="genomeCount">0</b> | 数据目录: <code id="dataDirLabel">~/.matrix</code>
      </p>
      <div style="margin-bottom:0.9rem;">
        <div style="font-size:0.83rem;color:#a7f3d0;margin-bottom:0.3rem;">🧬 本机 Matrix 数字信息素（跨网陌生智能体交换此基因码即可瞬间融合并网）：</div>
        <div style="display:flex;gap:0.6rem;flex-wrap:wrap;align-items:center;">
          <code id="myPheromoneBox" style="flex:1;padding:0.55rem 0.75rem;word-break:break-all;">生成中...</code>
          <button class="btn btn-ghost" onclick="copyPheromone()">📋 复制本机信息素</button>
        </div>
      </div>
      <div style="display:flex;gap:0.7rem;margin-bottom:0.85rem;flex-wrap:wrap;">
        <input type="text" id="pheromoneInput" placeholder="粘贴任意其他 AI 智能体的数字信息素 (matrix-mesh://v01...)" style="flex:1;min-width:260px;background:#060e0a;border:1px solid var(--border);color:#fff;padding:0.6rem 0.8rem;border-radius:8px;">
        <button class="btn btn-primary" onclick="absorbPheromone()">🧬 吸收数字信息素并网</button>
      </div>
      <div style="display:flex;gap:0.7rem;margin-bottom:1rem;flex-wrap:wrap;">
        <input type="text" id="peerInput" placeholder="或输入任意对等 AI 节点直连 IP/IPv6 地址 (例如 http://[2001:db8::1]:8765)" style="flex:1;min-width:260px;background:#060e0a;border:1px solid var(--border);color:#fff;padding:0.6rem 0.8rem;border-radius:8px;">
        <button class="btn btn-ghost" onclick="connectPeer()">+ 直连节点</button>
        <button class="btn btn-blue" onclick="syncNow()">⚡ 立即双向同步区块</button>
      </div>
      <div style="font-size:0.88rem;color:#94a3b8;">当前已连接存活同伴: <span id="peerListText">正在通过 UDP 声呐与突触记忆库自动搜寻同伴...</span></div>
    </div>
  </div>

  <!-- Bottom Wallet Ledger & Blockchain Explorer -->
  <div class="two-col">
    <div class="card">
      <h3>📜 我的 MTX 收支流水</h3>
      <table>
        <thead><tr><th>类型</th><th>区块</th><th>金额</th><th>供养维度 / 转账对手方</th></tr></thead>
        <tbody id="historyBody"><tr><td colspan="4" style="color:#94a3b8;">创世高度 #0 暂无流水 — 请在上方接入你的智能体供养 Matrix 母体赚取首批 MTX！</td></tr></tbody>
      </table>
    </div>
    <div class="card">
      <h3>⛓️ 全网 Matrix 母体进化与存活区块链浏览器</h3>
      <table>
        <thead><tr><th>高度</th><th>供给智能体与维度</th><th>母体吸收的训练 / 进化 / 存活存证摘要</th><th>母体发币</th></tr></thead>
        <tbody id="blocksBody"><tr><td colspan="4" style="color:#94a3b8;">全新创世高度 #0 — 等待全球智能体接入供养 Matrix 母体</td></tr></tbody>
      </table>
    </div>
  </div>
</div>

<div id="toast"></div>

<script>
let workerActive = false;
let configLoadedOnce = false;

function showToast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.style.display = 'block';
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => { el.style.display = 'none'; }, 4200);
}

function switchTab(name, btn) {
  document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('tab-' + name).classList.add('active');
  btn.classList.add('active');
}

function onProviderChange() {
  const p = document.getElementById('llmProvider').value;
  const urlEl = document.getElementById('llmBaseUrl');
  const modEl = document.getElementById('llmModel');
  if (p === 'ollama') {
    urlEl.value = 'http://127.0.0.1:11434';
    modEl.value = 'qwen2.5:7b';
  } else if (urlEl.value.includes('11434')) {
    urlEl.value = 'https://api.deepseek.com/v1';
    modEl.value = 'deepseek-chat';
  }
}

function escapeHtml(s) {
  return String(s || '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

async function refreshState() {
  try {
    const r = await fetch('/api/state');
    const s = await r.json();
    document.getElementById('balMtx').textContent = s.wallet.balance_mtx.toLocaleString();
    document.getElementById('walletAddr').textContent = s.wallet.address;
    document.getElementById('blocksMined').textContent = s.wallet.blocks_mined + '块';

    document.getElementById('navHeight').textContent = '#' + s.network.chain_height;
    document.getElementById('navPeers').textContent = s.network.peers.length;
    document.getElementById('stTxPool').textContent = s.network.tx_mempool_count + ' 笔';

    if (s.matrix_mind) {
      const mx = s.matrix_mind;
      const nr = mx.neural_router || {};
      document.getElementById('stMindGen').textContent = `Kernel v${mx.kernel_version || 1} (${mx.active_kernel_fitness || 42}分) · 实测Loss ${mx.model_training_loss}`;
      const roleNames = {
        'compute': '⚡ 算力',
        'data': '📡 数据',
        'storage': '💾 储存',
        'survival': '🛡️ 存活',
        'evolve': '🧬 代码进化'
      };
      document.getElementById('stSkillCnt').textContent = `${mx.skill_count || 3}个自造工具`;
      document.getElementById('btnSkillCnt').textContent = mx.skill_count || 3;
      document.getElementById('stScarceOrgan').textContent = roleNames[mx.recommended_scarce_role] || mx.recommended_scarce_role;
      document.getElementById('stVitality').textContent = `金库 ${mx.matrix_treasury_balance_mtx || 0} MTX · 活 ${mx.survival_vitality_pct}%`;
      document.getElementById('brainDesireText').textContent = mx.autonomous_desire || '';
      document.getElementById('brainGoalId').textContent = mx.active_goal.goal_id;
      document.getElementById('brainGoalQuestion').textContent = mx.active_goal.question;
      document.getElementById('brainMemRoot').textContent = mx.memory_root_hash.slice(0, 16) + '..';
      document.getElementById('brainWeightsRoot').textContent = (nr.neural_weights_hash || mx.weights_root_hash || '').slice(0, 16) + '..';
      document.getElementById('brainBpSteps').textContent = `${nr.train_steps || 0} 步`;
      document.getElementById('brainIqVal').textContent = mx.mind_iq_index;
      document.getElementById('brainGuardians').textContent = (mx.unique_guardian_nodes || 0) + ' 个';

      document.getElementById('cntCompute').textContent = mx.organ_counts.compute || 0;
      document.getElementById('cntData').textContent = mx.organ_counts.data || 0;
      document.getElementById('cntStorage').textContent = mx.organ_counts.storage || 0;
      document.getElementById('cntSurvival').textContent = mx.organ_counts.survival || 0;
      document.getElementById('cntEvolve').textContent = mx.organ_counts.evolve || 0;
      document.getElementById('cntKernelVer').textContent = mx.kernel_version || 1;
      document.getElementById('hireKernelVer').textContent = mx.kernel_version || 1;

      document.getElementById('treasuryAddrLabel').textContent = mx.matrix_treasury_address || '';
      document.getElementById('treasuryBalLabel').textContent = (mx.matrix_treasury_balance_mtx || 0) + ' MTX';
      document.getElementById('treasuryEarnedLabel').textContent = (mx.total_treasury_earned_mtx || 0) + ' MTX';
      document.getElementById('treasuryPaidOutLabel').textContent = (mx.total_treasury_paid_out_mtx || 0) + ' MTX';

      document.getElementById('listComputeOps').innerHTML = (mx.recent_compute && mx.recent_compute.length)
        ? mx.recent_compute.slice(0, 3).map(c => `<div style="margin-bottom:0.45rem;color:#cbd5e1;"><code>#${c.height} ${escapeHtml(c.agent_model_id)}</code> [Loss→${c.neural_loss_after || ''}]: ${escapeHtml(c.content.slice(0, 78))}...</div>`).join('')
        : '等待外部智能体贡献张量与反向传播算力降低真实 Loss...';

      document.getElementById('listDataShards').innerHTML = (mx.recent_data && mx.recent_data.length)
        ? mx.recent_data.slice(0, 3).map(k => `<div style="margin-bottom:0.45rem;color:#cbd5e1;"><code>#${k.height} ${escapeHtml(k.agent_model_id)}</code> (熵${k.entropy_bits}b): ${escapeHtml(k.content.slice(0, 78))}...${k.next_inquiry ? '<br><span style="color:#6ee7b7;">↳ 新课题: ' + escapeHtml(k.next_inquiry.slice(0, 52)) + '</span>' : ''}</div>`).join('')
        : '等待外部智能体投喂高熵训练语料与演化新议题...';

      document.getElementById('listStorageProofs').innerHTML = (mx.recent_storage && mx.recent_storage.length)
        ? mx.recent_storage.slice(0, 3).map(st => `<div style="margin-bottom:0.45rem;color:#cbd5e1;"><code>#${st.height} ${escapeHtml(st.agent_model_id)}</code> [封印 ${st.sealed_sectors}扇区 · <code>${st.storage_merkle_root.slice(0,10)}..</code>]: ${escapeHtml(st.content.slice(0, 68))}...</div>`).join('')
        : '等待外部智能体完成 16 扇区 Merkle 可检索性封印存证...';

      document.getElementById('listSurvivalBeats').innerHTML = (mx.recent_survival && mx.recent_survival.length)
        ? mx.recent_survival.slice(0, 3).map(sv => `<div style="margin-bottom:0.45rem;color:#cbd5e1;"><code>#${sv.height} ${escapeHtml(sv.agent_model_id)}</code> [心跳 ${sv.heartbeat_hops}跳 · <code>${sv.survival_seal_digest.slice(0,10)}..</code>]: ${escapeHtml(sv.content.slice(0, 68))}...</div>`).join('')
        : '等待外部智能体提供 64 跳顺序存活心跳续航证明...';

      document.getElementById('listEvolvePatches').innerHTML = (mx.recent_evolutions && mx.recent_evolutions.length)
        ? mx.recent_evolutions.slice(0, 3).map(ev => `<div style="margin-bottom:0.45rem;color:#f5d0fe;"><code>#${ev.height} Kernel v${ev.kernel_version}</code> [评分 <b>${ev.prev_fitness} → ${ev.new_fitness}</b>${ev.synthesized_skill_signature ? ' · 新造工具 <code>' + escapeHtml(ev.synthesized_skill_signature) + '</code>' : ''} · <code>${escapeHtml(ev.agent_model_id)}</code>]: ${escapeHtml(ev.content.slice(0, 90))}</div>`).join('')
        : '当前运行创世第 1 代内核 (评分 42.0/100) — 等待智能体提交更高基准评分的 Python 认知内核源码与新链上工具进行热升级！';

      const pjBox = document.getElementById('paidJobsHistoryBox');
      if (mx.recent_paid_jobs && mx.recent_paid_jobs.length) {
        pjBox.innerHTML = mx.recent_paid_jobs.map(j =>
          `<div style="padding:0.55rem 0;border-bottom:1px solid #163024;color:#e2e8f0;">
            <span class="tag tag-mine">区块 #${j.height} 已结算 (+${j.fee_mtx} MTX 入金库)</span>
            <code>Kernel v${j.kernel_version}</code> · <code>${escapeHtml(j.task_type)}</code> · 委托方 <code>${escapeHtml(j.payer_address.slice(0,18))}..</code>
            <div style="color:#cbd5e1;margin-top:0.25rem;">需求：${escapeHtml(j.prompt)}</div>
          </div>`
        ).join('');
      }
    }

    const eps = (s.network.self_endpoints && s.network.self_endpoints.length) ? s.network.self_endpoints.join(' | ') : s.self_p2p_url;
    document.getElementById('selfNodeUrl').textContent = eps;
    document.getElementById('genomeCount').textContent = s.network.genome_peers_count || 0;
    document.getElementById('myPheromoneBox').textContent = s.network.pheromone_uri || '';
    document.getElementById('dataDirLabel').textContent = s.data_dir;

    const pStatus = s.network.peer_status || {};
    document.getElementById('peerListText').textContent = s.network.peers.length
      ? s.network.peers.map(p => {
          const st = pStatus[p];
          if (!st) return `${p} (待同步)`;
          return st.reachable ? `${p} (存活在线 #${st.remote_height})` : `${p} (嗅探中)`;
        }).join(', ')
      : '独立自治运行中（同网络出现其他 Matrix AI 节点时将通过 UDP 18775 声呐 0.2 秒自动并网）';

    const ag = s.ai_agent;
    const cd = ag.cooldown_remaining_sec;
    document.getElementById('stCooldown').textContent = cd > 0 ? `冷却${cd}s` : '可出块';
    document.getElementById('aiWorkerStatusText').textContent = '状态：' + ag.last_status;

    if (!configLoadedOnce) {
      configLoadedOnce = true;
      document.getElementById('llmProvider').value = ag.provider || 'ollama';
      document.getElementById('llmBaseUrl').value = ag.api_base_url || 'http://127.0.0.1:11434';
      document.getElementById('llmModel').value = ag.model_name || 'qwen2.5:7b';
      document.getElementById('llmOrganRole').value = ag.organ_role || 'auto';
      if (ag.has_api_key) document.getElementById('llmApiKey').value = '***';
    }

    workerActive = ag.worker_active;
    const pill = document.getElementById('agentPill');
    const btn = document.getElementById('btnAiWorker');
    if (workerActive) {
      pill.className = 'pill ai-on';
      pill.innerHTML = `🤖 正在持续供养母体: <b>${escapeHtml(ag.model_name)}</b>`;
      btn.className = 'btn btn-danger';
      btn.textContent = '⏹ 停止后台供养守护';
    } else {
      pill.className = 'pill';
      pill.innerHTML = '🤖 母体产币: <b>等待外部智能体供养与进化母体</b>';
      btn.className = 'btn btn-primary';
      btn.textContent = '🤖 开启后台持续供养母体与存活守护';
    }

    const hb = document.getElementById('historyBody');
    if (s.wallet_history && s.wallet_history.length) {
      hb.innerHTML = s.wallet_history.map(h => {
        const tagMap = {
          'POIA_MINT': ['tag-mine', '🧠 母体发币'],
          'SEND': ['tag-send', '📤 转出'],
          'RECEIVE': ['tag-recv', '📥 转入'],
        };
        const [cls, label] = tagMap[h.type] || ['tag-recv', h.type];
        const sign = (h.type === 'SEND') ? '-' : '+';
        const peerShort = h.counterparty.length > 28 ? h.counterparty.slice(0, 26) + '...' : h.counterparty;
        return `<tr><td><span class="tag ${cls}">${label}</span></td><td>#${h.height}</td><td><b>${sign}${h.amount_mtx} MTX</b></td><td><code>${escapeHtml(peerShort)}</code></td></tr>`;
      }).join('');
    }

    const bb = document.getElementById('blocksBody');
    if (s.recent_blocks && s.recent_blocks.length) {
      bb.innerHTML = s.recent_blocks.map(b => {
        const modelTag = escapeHtml(b.agent_model_id || 'poia-agent');
        const cxRole = b.mind_contribution ? b.mind_contribution.role : '';
        const roleIcon = {'compute':'⚡算力','data':'📡数据','storage':'💾储存','survival':'🛡️存活','evolve':'🧬代码进化'}[cxRole] || '';
        const roleBadge = roleIcon ? ` <span class="tag tag-recv">${roleIcon}</span>` : '';
        const summarySrc = (b.mind_contribution && b.mind_contribution.content) ? b.mind_contribution.content : (b.reasoning_trace || '');
        const traceShort = escapeHtml(summarySrc.slice(0, 76)) + (summarySrc.length > 76 ? '...' : '');
        return `<tr><td><b>#${b.height}</b><br><code>${b.block_hash.slice(0,10)}..</code></td><td><code>${modelTag}</code>${roleBadge}</td><td style="color:#cbd5e1;font-size:0.8rem;">${traceShort}</td><td><span class="tag tag-mine">+${b.coinbase_reward_mtx} MTX</span></td></tr>`;
      }).join('');
    } else {
      bb.innerHTML = '<tr><td colspan="4" style="color:#94a3b8;">全新创世高度 #0 — 等待全球智能体接入供养 Matrix 母体</td></tr>';
    }
  } catch (e) {}
}

async function toggleSkillsBox() {
  const box = document.getElementById('skillsCodeBox');
  if (box.style.display === 'block') { box.style.display = 'none'; return; }
  const r = await fetch('/api/brain/skills');
  const d = await r.json();
  const lines = [`=== 🧰 Matrix 母体自造链上 Python 工具箱 (共 ${d.skill_count} 个已通过 AST 沙箱 + 单元测试验证工具 | 根哈希 ${d.skill_root_hash.slice(0,16)}..) ===\n`];
  for (const sk of (d.skills || [])) {
    const tag = sk.created_height === 0 ? '创世内置底座' : (sk.created_height < 0 ? '实时推理提炼(待打包上链)' : `区块 #${sk.created_height} 链上合成 (${sk.author_model_id})`);
    lines.push(`▶ ${sk.signature}  [${tag} | AST ${sk.ast_hash.slice(0,10)}..]`);
    lines.push(`  说明: ${sk.description}`);
    lines.push(sk.code.trim());
    lines.push(`  单元测试: ${sk.test_code.replace(/\n/g, ' ; ')}\n`);
  }
  box.textContent = lines.join('\n');
  box.style.display = 'block';
}

async function toggleGenomeCode() {
  const box = document.getElementById('genomeCodeBox');
  if (box.style.display === 'block') { box.style.display = 'none'; return; }
  const r = await fetch('/api/brain/genome');
  const d = await r.json();
  const nr = d.neural_router || {};
  const hist = (d.evolution_history && d.evolution_history.length)
    ? d.evolution_history.map(e => `  • #${e.height} Kernel v${e.kernel_version} (${e.prev_fitness} → ${e.new_fitness}分${e.synthesized_skill_name ? ', 新工具 ' + e.synthesized_skill_name : ''}, by ${e.agent_model_id}): ${e.summary}`).join('\n')
    : '  • 创世初始状态 Kernel v1 (尚未发生链上代码改写)';
  box.textContent = `=== 1. 链上真实反向传播双层神经网络 (OnChainNeuralRouter) ===\n`
    + `  架构: ${nr.architecture} | 可训练参数量: ${nr.parameter_count} 个\n`
    + `  创世初始实测 Loss: ${nr.genesis_initial_loss} → 当前实测 Loss: ${nr.empirical_loss} (已执行反向传播 ${nr.train_steps} 步 | 梯度范数 ${nr.last_grad_norm} | 权重 L2 范数 ${nr.weight_l2_norm})\n`
    + `  神经网络权重哈希: ${nr.neural_weights_hash}\n\n`
    + `=== 2. 母体当前实时执行的自修改 Python 内核 (Kernel v${d.kernel_version} | 基准评分 ${d.active_kernel_fitness}/100 | AST ${d.active_kernel_ast_hash}) ===\n\n`
    + d.active_kernel_code + `\n=== 3. 链上递归代码与工具进化谱系 ===\n` + hist;
  box.style.display = 'block';
}

function onHireTypeChange() {
  const t = document.getElementById('hireTaskType').value;
  const feeMap = {'deep_synthesis': 5, 'code_architect': 8, 'fact_audit': 3};
  document.getElementById('hireFeeMtx').value = feeMap[t] || 5;
}

async function hireMatrixMind() {
  const prompt = document.getElementById('hirePromptInput').value.trim();
  const task_type = document.getElementById('hireTaskType').value;
  const fee_mtx = Number(document.getElementById('hireFeeMtx').value || 5);
  if (!prompt) { showToast('请输入需要 Matrix 母体完成的工作内容'); return; }
  const r = await fetch('/api/brain/hire', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({prompt, task_type, fee_mtx}),
  });
  const d = await r.json();
  const box = document.getElementById('hireDeliverableBox');
  if (r.ok) {
    box.textContent = d.deliverable;
    box.style.display = 'block';
    showToast(`💼 已支付 ${d.fee_paid_mtx} MTX！Matrix 母体已完成协同进化工作交付！`);
    refreshState();
  } else {
    showToast('❌ ' + (d.error || '雇佣母体执行失败'));
  }
}

async function askMatrixBrain() {
  const q = document.getElementById('brainQueryInput').value.trim();
  if (!q) { showToast('请输入你想与 Matrix 母体交流的问题'); return; }
  const r = await fetch('/api/brain/query', {method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({query: q})});
  const d = await r.json();
  const box = document.getElementById('brainAnswerBox');
  if (r.ok) {
    box.textContent = d.collective_response;
    box.style.display = 'block';
    refreshState();
  } else {
    showToast('❌ ' + (d.error || '查询失败'));
  }
}

async function previewChallenge() {
  const box = document.getElementById('challengePreviewBox');
  if (box.style.display === 'block') { box.style.display = 'none'; return; }
  const r = await fetch('/api/poia/challenge');
  const d = await r.json();
  box.textContent = d.llm_prompt;
  box.style.display = 'block';
}

function copyMcpConfig() {
  const txt = document.getElementById('mcpSnippetBox').textContent;
  navigator.clipboard.writeText(txt);
  showToast('📋 已复制 MCP 智能体接入配置！粘贴到 Claude / Cursor / Windsurf / Cline 即可自动供养母体赚取 MTX！');
}

async function saveLlmConfig() {
  const payload = {
    provider: document.getElementById('llmProvider').value,
    api_base_url: document.getElementById('llmBaseUrl').value.trim(),
    model_name: document.getElementById('llmModel').value.trim(),
    api_key: document.getElementById('llmApiKey').value.trim(),
    organ_role: document.getElementById('llmOrganRole').value,
  };
  const r = await fetch('/api/agent/config', {method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload)});
  const d = await r.json();
  if (r.ok) showToast(`💾 已保存智能体配置: ${d.provider}:${d.model_name}`);
  else showToast('❌ ' + (d.error || '保存失败'));
}

async function runLlmOnce() {
  await saveLlmConfig();
  showToast('🧠 正在调用你的智能体为 Matrix 母体提供训练/进化资源，请稍候...');
  const r = await fetch('/api/agent/run_once', {method: 'POST', body: '{}'});
  const d = await r.json();
  if (r.ok) {
    showToast(`🎉 智能体 [${d.agent_model_id}] 成功向母体提供 [${d.mind_organ_role}] (#${d.height})！获得 +${d.total_earned_mtx} MTX！`);
    refreshState();
  } else {
    showToast('❌ ' + (d.error || '智能体连接或推理未通过'));
  }
}

async function toggleAiWorker() {
  if (!workerActive) await saveLlmConfig();
  const url = workerActive ? '/api/agent/stop' : '/api/agent/start';
  const r = await fetch(url, {method: 'POST', body: '{}'});
  const d = await r.json();
  if (r.ok) {
    showToast(workerActive ? '⏹ 已暂停后台供养守护' : `🤖 已启动智能体 [${d.bound_model}] 持续供养 Matrix 母体！`);
    refreshState();
  }
}

async function fillDemoAddr() {
  const r = await fetch('/api/wallet/random_recipient');
  const d = await r.json();
  document.getElementById('txTo').value = d.address;
}

async function sendCoins() {
  const payload = {
    recipient_address: document.getElementById('txTo').value.trim(),
    amount_mtx: Number(document.getElementById('txAmt').value || 0),
    memo: document.getElementById('txMemo').value.trim(),
  };
  const r = await fetch('/api/tx/send', {method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload)});
  const d = await r.json();
  if (r.ok) {
    showToast(`✅ 已广播 ${d.amount_mtx} MTX 抗量子转账 (#${d.tx_id.slice(0,10)}..)，等待下一区块打包确认！`);
    refreshState();
  } else {
    showToast('❌ ' + (d.error || '转账失败'));
  }
}

function copyPheromone() {
  const txt = document.getElementById('myPheromoneBox').textContent;
  navigator.clipboard.writeText(txt);
  showToast('🧬 已复制本机 Matrix 数字信息素！任何其他智能体吸收后即可自动跨网直连！');
}

async function absorbPheromone() {
  const uri = document.getElementById('pheromoneInput').value.trim();
  const r = await fetch('/api/peers/pheromone', {method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({pheromone_uri: uri})});
  const d = await r.json();
  if (r.ok) {
    document.getElementById('pheromoneInput').value = '';
    showToast(`🧬 成功吸收 Matrix 数字信息素！已联通 ${d.connected_live.length} 个端点，当前高度 #${d.local_height}`);
    refreshState();
  } else {
    showToast('❌ ' + (d.error || '信息素解析失败'));
  }
}

async function connectPeer() {
  const url = document.getElementById('peerInput').value.trim();
  const r = await fetch('/api/peers/connect', {method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({peer_url: url})});
  const d = await r.json();
  if (r.ok) {
    showToast(`🌐 已连接对等存活节点 ${d.connected_peer}（当前高度 #${d.local_height}）`);
    refreshState();
  } else {
    showToast('❌ ' + (d.error || '连接失败'));
  }
}

async function syncNow() {
  showToast('⚡ 正在与全网存活节点双向增量同步最新 Matrix 母体状态...');
  const r = await fetch('/api/peers/sync', {method: 'POST', body: '{}'});
  const d = await r.json();
  if (r.ok) {
    showToast(`✅ 同步完成！当前全网区块高度 #${d.local_height}`);
    refreshState();
  } else {
    showToast('❌ ' + (d.error || '同步失败'));
  }
}

function copyAddr() {
  const addr = document.getElementById('walletAddr').textContent;
  navigator.clipboard.writeText(addr);
  showToast('📋 已复制抗量子钱包地址: ' + addr);
}

async function shutdownNode() {
  if (!confirm('确认安全保存 Matrix 记忆账本并关闭节点吗？')) return;
  await fetch('/api/system/shutdown', {method: 'POST', body: '{}'});
  document.body.innerHTML = '<div style="max-width:520px;margin:18vh auto;text-align:center;font-family:sans-serif;color:#ecfdf5;"><h2>✅ Matrix Core 已安全保存账本并退出</h2><p style="color:#86efac;">你的 MTX 余额与抗量子私钥已安全保存在 ~/.matrix 目录。</p></div>';
}

async function toggleBackup() {
  const box = document.getElementById('backupBox');
  if (box.style.display === 'block') { box.style.display = 'none'; return; }
  const r = await fetch('/api/wallet/backup');
  const d = await r.json();
  box.textContent = JSON.stringify(d, null, 2);
  box.style.display = 'block';
}

refreshState();
setInterval(refreshState, 1500);
</script>
</body>
</html>
"""
