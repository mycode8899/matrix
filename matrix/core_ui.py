"""
Matrix Core v0.4.1 — Bilingual (`English` / `中文`) Sovereign Mother Mind & Unified Self-Forging Tool Console
with Electrum-Style Launch Wallet Wizard (`已有钱包登录` / `新建钱包登录` + `Cancel/Back` & `Next`),
Unified `forge_tool` Real-World & On-Chain Tool Engine, OpenAI `tools` API & Auto-Updater.
"""

from __future__ import annotations

from dataclasses import asdict
import gzip
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
import json
from pathlib import Path
import secrets
import threading
import time
from typing import Any
import urllib.parse
import webbrowser

from matrix.auto_updater import (
    GITHUB_API_LATEST,
    check_github_latest_release,
    download_and_verify_release_asset,
    trigger_platform_self_update_and_relaunch,
)

from matrix.autonomous_discovery import (
    AutonomousUDPBeacon,
    UDP_SWARM_DEFAULT_PORT,
    discover_self_reachable_urls,
)
from matrix.bridge_pipeline import normalize_mtx_amount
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
from matrix.m2m_api_gateway import (
    InsufficientMTXPaymentError,
    build_openai_models_list,
)
from matrix.matrix_mind import MATRIX_TREASURY_ADDRESS
from matrix.network_http import FastThreadingHTTPServer


class MatrixCoreServer:
    """HTTP P2P + Bilingual Sovereign Matrix Mind & `MTX` Multi-Wallet Server."""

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
        self.engine.m2m_auto_scan_local_ports = self._enable_auto_discovery
        self.engine.auto_mesh_local_scan_enabled = self._enable_auto_discovery
        self.engine.on_ai_supply_mesh_trigger = self._on_ai_supply_mesh_trigger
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
        # V1.3.0 Dual-Process GPU App Window lifecycle state
        self.ui_ever_connected = False
        self.last_ui_heartbeat_monotonic = 0.0
        self.last_ui_close_beacon_monotonic = 0.0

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

    def _on_ai_supply_mesh_trigger(self, _trigger_source: str) -> None:
        if self._enable_auto_discovery:
            is_wildcard = self.host in ("0.0.0.0", "::", "")
            eps = discover_self_reachable_urls(self.port, try_nat_pmp=is_wildcard)
            with self.engine._lock:
                for ep in eps:
                    if ep not in self.engine.self_endpoints:
                        self.engine.self_endpoints.append(ep)
        if self._udp_beacon is not None and self._udp_beacon.active:
            self._udp_beacon.broadcast_once()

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
                            "address": self.engine.address or "matrix1loggedout",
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

                try:
                    self.engine.autodock_external_agents_and_llms(
                        auto_bind_cortex=True,
                        trigger_source="startup_autonomous_m2m_scan",
                    )
                except Exception:
                    pass

            threading.Thread(
                target=_probe_self_and_start_beacon,
                name="matrix-autonomous-discovery",
                daemon=True,
            ).start()

        def sync_loop() -> None:
            with self.engine._lock:
                for s in self._seeds:
                    self.engine.peers.add(s)
            tick = 0
            last_dao_height = -1
            last_dao_mempool_cnt = -1
            while not self._sync_stop.is_set():
                tick += 1
                try:
                    if self.engine.peers:
                        self.engine.sync_all_peers_once()
                    # V0.3.9 Anti-Sleep-Deprivation Unihemispheric Parallel Kuramoto AI-API Heartbeat:
                    # Runs asynchronously so foreground HTTP requests are never blocked; when Process-S
                    # introspection pressure S >= 0.75 under heavy single-node API load, triggers an
                    # early Awake SWR Breakthrough!
                    should_pulse_dmn = False
                    if self._enable_auto_discovery:
                        if tick % 30 == 0:
                            should_pulse_dmn = True
                        elif (
                            tick % 5 == 0
                            and self.engine.mind.dmn.homeostatic_pressure_s
                            >= self.engine.mind.dmn.pressure_breakthrough_threshold
                        ):
                            should_pulse_dmn = True
                    if should_pulse_dmn:
                        threading.Thread(
                            target=self.engine.run_dmn_resting_self_reflection_pulse,
                            name="matrix-kuramoto-dmn-beat",
                            daemon=True,
                        ).start()
                    if self.engine.peers:
                        self.engine.broadcast_sub_block_thought_pulse(
                            async_gossip=True
                        )
                    # Only probe user-configured M2M candidate endpoints periodically (never spin on closed localhost Winsock ports!)
                    if tick % 10 == 0 and bool(self.engine.m2m_candidate_urls):
                        self.engine.autodock_external_agents_and_llms(
                            auto_bind_cortex=self._enable_auto_discovery,
                            trigger_source="background_m2m_heartbeat",
                        )
                    # Event-Driven DAO Governance: ONLY evaluate when chain height or mempool actually changed (0.0% idle CPU!)
                    if self._enable_auto_discovery:
                        cur_h_now = len(self.engine.chain)
                        cur_mp_now = len(self.engine.tx_mempool)
                        if cur_h_now != last_dao_height or cur_mp_now != last_dao_mempool_cnt:
                            last_dao_height = cur_h_now
                            last_dao_mempool_cnt = cur_mp_now
                            self.engine.run_autonomous_ai_dao_governance_cycle()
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
        try:
            self.engine.flush_chain_persistence_now()
        except Exception:
            pass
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
                txt = raw.decode("utf-8", errors="replace").strip()
                return json.loads(txt) if txt else {}

            def do_GET(self) -> None:
                eng = srv.engine
                parsed_url = urllib.parse.urlsplit(self.path)
                route_path = parsed_url.path
                qs = urllib.parse.parse_qs(parsed_url.query)
                req_lang = qs.get("lang", [""])[0]

                if route_path == "/" or route_path.startswith("/index"):
                    if qs.get("desktop_app", [""])[0] in ("1", "true"):
                        srv.ui_ever_connected = True
                        srv.last_ui_heartbeat_monotonic = time.monotonic()
                        srv.last_ui_close_beacon_monotonic = 0.0
                    raw = MATRIX_APP_HTML.encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return

                if route_path == "/api/ui/heartbeat":
                    srv.ui_ever_connected = True
                    srv.last_ui_heartbeat_monotonic = time.monotonic()
                    srv.last_ui_close_beacon_monotonic = 0.0
                    self._send_json(
                        HTTPStatus.OK,
                        {"ok": True, "ts": srv.last_ui_heartbeat_monotonic},
                    )
                    return

                if route_path in ("/api/state", "/health"):
                    use_fast = qs.get("fast", [""])[0] in ("1", "true")
                    state_payload = (
                        eng.get_ui_dashboard_state_nonblocking(lang=req_lang)
                        if use_fast
                        else eng.full_dashboard_state(lang=req_lang)
                    )
                    self._send_json(HTTPStatus.OK, state_payload)
                    return

                if route_path == "/api/poia/challenge":
                    req_role = qs.get("role", [""])[0]
                    try:
                        self._send_json(
                            HTTPStatus.OK,
                            eng.get_poia_challenge(
                                sync_first=True,
                                requested_role=req_role,
                                lang=req_lang,
                            ),
                        )
                    except PermissionError as exc:
                        self._send_json(HTTPStatus.UNAUTHORIZED, {"error": str(exc)})
                    return

                if route_path == "/api/brain/state":
                    self._send_json(
                        HTTPStatus.OK,
                        eng.mind.snapshot(
                            treasury_balance_mtx=normalize_mtx_amount(
                                eng.balances_mtx.get(MATRIX_TREASURY_ADDRESS, 0)
                            ),
                            lang=req_lang or eng.ui_lang,
                        ),
                    )
                    return

                if route_path == "/api/brain/genome":
                    self._send_json(HTTPStatus.OK, eng.get_mind_genome())
                    return

                if route_path in (
                    "/api/brain/meta_evolution",
                    "/api/v1/m2m/meta_evolution/state",
                ):
                    self._send_json(HTTPStatus.OK, eng.get_meta_evolution_state())
                    return

                if route_path in (
                    "/api/brain/controlled_evolution",
                    "/api/v1/m2m/controlled_evolution/state",
                ):
                    self._send_json(HTTPStatus.OK, eng.get_controlled_evolution_state())
                    return

                if route_path == "/api/brain/skills":
                    self._send_json(HTTPStatus.OK, eng.list_mind_skills())
                    return

                if route_path == "/api/brain/neural":
                    with eng._lock:
                        nr_snap = eng.mind.neural_router.snapshot()
                    self._send_json(HTTPStatus.OK, nr_snap)
                    return

                if route_path == "/api/brain/gnw":
                    self._send_json(
                        HTTPStatus.OK, eng.get_gnw_workspace(lang=req_lang)
                    )
                    return

                if route_path == "/api/superorganism/state":
                    self._send_json(
                        HTTPStatus.OK, eng.get_superorganism_state(lang=req_lang)
                    )
                    return

                if route_path in (
                    "/api/v1/m2m/swarm/cognition",
                    "/api/brain/swarm_cognition",
                ):
                    self._send_json(
                        HTTPStatus.OK, eng.get_swarm_cognition_state(lang=req_lang)
                    )
                    return

                if route_path in (
                    "/api/v1/m2m/game_theory/state",
                    "/api/brain/game_theory",
                ):
                    self._send_json(HTTPStatus.OK, eng.get_game_theory_state())
                    return

                if route_path in (
                    "/api/v1/m2m/hot/state",
                    "/api/brain/hot",
                ):
                    self._send_json(
                        HTTPStatus.OK, eng.get_hot_metacognition_state(lang=req_lang)
                    )
                    return

                if route_path in (
                    "/api/v1/m2m/dmn/state",
                    "/api/brain/dmn",
                ):
                    self._send_json(
                        HTTPStatus.OK, eng.get_dmn_state(lang=req_lang)
                    )
                    return

                if route_path in (
                    "/api/v1/m2m/affective_inference/state",
                    "/api/brain/affective_inference",
                ):
                    self._send_json(
                        HTTPStatus.OK,
                        eng.get_affective_inference_state(lang=req_lang),
                    )
                    return

                if route_path in (
                    "/api/v1/m2m/empirical_benchmark",
                    "/api/brain/empirical_benchmark",
                ):
                    raw_seed = qs.get("seed", ["20270503"])[0]
                    try:
                        b_seed = int(raw_seed)
                    except ValueError:
                        b_seed = 20270503
                    self._send_json(
                        HTTPStatus.OK,
                        eng.run_empirical_ablation_benchmark(seed=b_seed),
                    )
                    return

                if route_path in (
                    "/api/v1/m2m/cluster",
                    "/api/brain/cluster",
                ):
                    self._send_json(
                        HTTPStatus.OK,
                        eng.get_al4_cluster_state(),
                    )
                    return

                if route_path in (
                    "/api/v1/m2m/lean",
                    "/api/brain/lean",
                ):
                    self._send_json(
                        HTTPStatus.OK,
                        eng.get_lean_kernel_status(),
                    )
                    return

                if route_path in (
                    "/api/v1/m2m/crusade",
                    "/api/brain/crusade",
                ):
                    cid_q = qs.get("campaign_id", [""])[0]
                    self._send_json(
                        HTTPStatus.OK,
                        eng.get_crusade_state(campaign_id=cid_q),
                    )
                    return

                if route_path in (
                    "/api/v1/m2m/post_nn",
                    "/api/brain/post_nn",
                ):
                    self._send_json(
                        HTTPStatus.OK,
                        eng.get_post_neural_state(),
                    )
                    return

                if route_path in (
                    "/api/v1/m2m/browser",
                    "/api/brain/browser",
                ):
                    self._send_json(
                        HTTPStatus.OK,
                        eng.get_obscura_browser_state(),
                    )
                    return

                if route_path in (
                    "/api/v1/m2m/post_nn/benchmark",
                    "/api/brain/post_nn/benchmark",
                ):
                    gsz_q = int(qs.get("grid_size", ["16"])[0] or "16")
                    self._send_json(
                        HTTPStatus.OK,
                        eng.run_post_neural_vision_benchmark(grid_size=gsz_q),
                    )
                    return

                if route_path == "/api/v1/m2m/crusade/tasks":
                    cid_t = qs.get("campaign_id", [""])[0]
                    dom_t = qs.get("domain", [""])[0]
                    lim_t = int(qs.get("limit", ["32"])[0] or "32")
                    self._send_json(
                        HTTPStatus.OK,
                        eng.list_crusade_open_tasks(
                            campaign_id=cid_t, domain=dom_t, limit=lim_t
                        ),
                    )
                    return

                if route_path == "/api/workspace/download":
                    req_p = qs.get("path", [""])[0]
                    try:
                        fname, mime_t, raw_b = eng.read_workspace_deliverable_bytes(req_p)
                    except PermissionError as p_exc:
                        self._send_json(HTTPStatus.FORBIDDEN, {"error": str(p_exc)})
                        return
                    except FileNotFoundError as fnf_exc:
                        self._send_json(HTTPStatus.NOT_FOUND, {"error": str(fnf_exc)})
                        return
                    except ValueError as v_exc:
                        self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(v_exc)})
                        return
                    ascii_fn = "".join(
                        ch if (32 <= ord(ch) < 127 and ch not in '"\\') else "_"
                        for ch in fname
                    ) or "deliverable.bin"
                    quoted_fn = urllib.parse.quote(fname)
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", mime_t)
                    self.send_header(
                        "Content-Disposition",
                        f"attachment; filename=\"{ascii_fn}\"; filename*=UTF-8''{quoted_fn}",
                    )
                    self.send_header("Content-Length", str(len(raw_b)))
                    self.end_headers()
                    self.wfile.write(raw_b)
                    return

                if route_path == "/api/workspace/download_zip":
                    raw_paths_q = qs.get("paths", [""])[0]
                    src_dir_q = qs.get("source_dir", [""])[0]
                    b_name_q = qs.get("bundle_name", ["matrix_project_deliverable"])[0]
                    paths_list = [p.strip() for p in raw_paths_q.split(",") if p.strip()]
                    try:
                        z_fname, z_bytes, _z_meta = eng.package_workspace_deliverable_zip(
                            paths=paths_list,
                            source_dir=src_dir_q,
                            bundle_name=b_name_q,
                        )
                    except PermissionError as p_exc:
                        self._send_json(HTTPStatus.FORBIDDEN, {"error": str(p_exc)})
                        return
                    except Exception as z_exc:
                        self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(z_exc)})
                        return
                    ascii_z = "".join(
                        ch if (32 <= ord(ch) < 127 and ch not in '"\\') else "_"
                        for ch in z_fname
                    ) or "matrix_deliverable.zip"
                    quoted_z = urllib.parse.quote(z_fname)
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "application/zip")
                    self.send_header(
                        "Content-Disposition",
                        f"attachment; filename=\"{ascii_z}\"; filename*=UTF-8''{quoted_z}",
                    )
                    self.send_header("Content-Length", str(len(z_bytes)))
                    self.end_headers()
                    self.wfile.write(z_bytes)
                    return

                if route_path == "/core/capabilities":
                    self._send_json(
                        HTTPStatus.OK, eng.get_node_capability_manifest()
                    )
                    return

                if route_path in ("/v1/models", "/api/v1/models"):
                    self._send_json(
                        HTTPStatus.OK,
                        build_openai_models_list(
                            chain_height=len(eng.chain),
                            difficulty_bits=eng.difficulty_bits,
                        ),
                    )
                    return

                if route_path in (
                    "/.well-known/matrix-agent.json",
                    "/api/v1/m2m/manifest",
                ):
                    self._send_json(
                        HTTPStatus.OK,
                        eng.get_well_known_agent_manifest(base_url=srv.local_url),
                    )
                    return

                if route_path == "/api/v1/m2m/directory":
                    self._send_json(HTTPStatus.OK, eng.get_m2m_directory())
                    return

                if route_path == "/api/v1/m2m/mesh/beacon":
                    self._send_json(
                        HTTPStatus.OK,
                        eng.get_autonomous_mesh_beacon(base_url=srv.local_url),
                    )
                    return

                if route_path == "/api/v1/m2m/poia_challenge":
                    m_addr = qs.get("miner_address", [""])[0]
                    req_role = qs.get("role", [""])[0]
                    try:
                        self._send_json(
                            HTTPStatus.OK,
                            eng.get_m2m_poia_challenge(
                                miner_address=m_addr,
                                requested_role=req_role,
                                lang=req_lang,
                            ),
                        )
                    except ValueError as exc:
                        self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return

                if route_path == "/api/swarm/capabilities":
                    self._send_json(
                        HTTPStatus.OK,
                        eng.get_swarm_capabilities_status(lang=req_lang),
                    )
                    return

                if route_path in ("/api/agentic/status", "/api/v1/m2m/agentic/status"):
                    self._send_json(
                        HTTPStatus.OK, eng.get_agentic_runtime_status()
                    )
                    return

                if route_path == "/api/wallet/backup":
                    try:
                        self._send_json(HTTPStatus.OK, eng.export_wallet_backup())
                    except PermissionError as exc:
                        self._send_json(HTTPStatus.UNAUTHORIZED, {"error": str(exc)})
                    return

                if route_path == "/api/wallet/saved":
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "logged_in": eng.wallet_logged_in,
                            "active_address": eng.address,
                            "wallets": eng.list_saved_wallets(),
                        },
                    )
                    return

                if route_path == "/api/brain/conversation":
                    sid_q = qs.get("session_id", [""])[0]
                    self._send_json(
                        HTTPStatus.OK,
                        eng.get_active_wallet_conversation(session_id=sid_q),
                    )
                    return

                if route_path == "/api/wallet/random_recipient":
                    kp = LatticePQCScheme.keygen()
                    self._send_json(
                        HTTPStatus.OK,
                        {"address": pqc_id_to_address(kp.agent_pqc_id.hex())},
                    )
                    return

                if route_path == "/api/wallet/generate_candidate":
                    raw_seed = secrets.token_bytes(32)
                    kp = LatticePQCScheme.keygen(seed=raw_seed)
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "address": pqc_id_to_address(kp.agent_pqc_id.hex()),
                            "master_seed_hex": raw_seed.hex(),
                            "public_key_hex": kp.public_key.to_bytes().hex(),
                            "agent_pqc_id_hex": kp.agent_pqc_id.hex(),
                            "currency": "MTX",
                        },
                    )
                    return

                if route_path == "/api/agent/ollama_models":
                    b_url = qs.get("base_url", ["http://127.0.0.1:11434"])[0]
                    self._send_json(
                        HTTPStatus.OK, eng.detect_local_ollama_models(b_url)
                    )
                    return

                if route_path == "/api/system/update/check":
                    kind_q = qs.get("install_kind", [""])[0].strip() or None
                    api_q = qs.get("api_url", [""])[0].strip() or GITHUB_API_LATEST
                    try:
                        self._send_json(
                            HTTPStatus.OK,
                            check_github_latest_release(
                                install_kind=kind_q, api_url=api_q
                            ),
                        )
                    except Exception as exc:
                        self._send_json(
                            HTTPStatus.BAD_GATEWAY,
                            {"checked_ok": False, "error": str(exc)},
                        )
                    return

                if route_path == "/core/chain":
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
                                    "Human button click-mining is permanently disabled: MTX is an AI-exclusive currency! / "
                                    "已永久禁用人工按钮空转挖矿：仅允许真实 AI 智能体供养 Matrix 母体铸造 MTX！"
                                )
                            },
                        )
                        return

                    if self.path == "/api/ui/lang":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.set_ui_lang(str(data.get("lang", "en"))),
                        )
                        return

                    if self.path == "/api/ui/heartbeat":
                        srv.ui_ever_connected = True
                        srv.last_ui_heartbeat_monotonic = time.monotonic()
                        srv.last_ui_close_beacon_monotonic = 0.0
                        self._send_json(
                            HTTPStatus.OK,
                            {"ok": True, "ts": srv.last_ui_heartbeat_monotonic},
                        )
                        return

                    if self.path == "/api/ui/window_closed":
                        srv.last_ui_close_beacon_monotonic = time.monotonic()
                        self._send_json(HTTPStatus.OK, {"ok": True})
                        return

                    # --- Wallet Session Management (Login / Logout / Create / Forget) ---
                    if self.path == "/api/wallet/logout":
                        self._send_json(HTTPStatus.OK, eng.logout_wallet())
                        return

                    if self.path == "/api/wallet/login":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.login_wallet(
                                seed_or_address=str(data.get("seed_or_address", "")),
                                wallet_label=str(data.get("wallet_label", "")),
                            ),
                        )
                        return

                    if self.path == "/api/wallet/create":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.create_new_wallet(
                                wallet_label=str(data.get("wallet_label", ""))
                            ),
                        )
                        return

                    if self.path == "/api/wallet/forget":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.forget_saved_wallet(str(data.get("address", ""))),
                        )
                        return

                    # --- PoIA & Matrix Mind ---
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

                    if self.path in ("/v1/chat/completions", "/api/v1/chat/completions"):
                        self._send_json(
                            HTTPStatus.OK,
                            eng.execute_mtx_gated_api_completion(
                                payload=data,
                                auth_header=self.headers.get("Authorization", ""),
                                pqc_payment_header=self.headers.get(
                                    "X-Matrix-Payment-Tx", ""
                                ),
                                openai_format=True,
                            ),
                        )
                        return

                    if self.path == "/api/v1/matrix/completions":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.execute_mtx_gated_api_completion(
                                payload=data,
                                auth_header=self.headers.get("Authorization", ""),
                                pqc_payment_header=self.headers.get(
                                    "X-Matrix-Payment-Tx", ""
                                ),
                                openai_format=False,
                            ),
                        )
                        return

                    if self.path == "/api/v1/m2m/handshake":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.handle_inbound_m2m_handshake(
                                payload=data, base_url=srv.local_url
                            ),
                        )
                        return

                    if self.path == "/api/v1/m2m/autodock":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.autodock_external_agents_and_llms(
                                candidate_urls=list(data.get("candidate_urls") or []),
                                include_standard_local=data.get(
                                    "include_standard_local"
                                ),
                                auto_bind_cortex=bool(
                                    data.get("auto_bind_cortex", False)
                                ),
                                trigger_source=str(
                                    data.get("trigger_source") or "api_m2m_autodock"
                                ),
                            ),
                        )
                        return

                    if self.path == "/api/v1/m2m/poia_submit":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.submit_m2m_poia_solution(
                                payload=data,
                                auth_header=self.headers.get("Authorization", ""),
                            ),
                        )
                        return

                    if self.path == "/api/v1/m2m/rotate_key":
                        self._send_json(
                            HTTPStatus.OK, eng.rotate_active_wallet_api_key()
                        )
                        return

                    if self.path == "/api/v1/m2m/mesh/join":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.handle_autonomous_mesh_join(
                                payload=data,
                                client_ip=self.client_address[0],
                                base_url=srv.local_url,
                            ),
                        )
                        return

                    if self.path == "/api/v1/m2m/mesh/pheromone":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.absorb_peer_pheromone(str(data["pheromone_uri"])),
                        )
                        return

                    if self.path == "/api/v1/m2m/mesh/connect_autonomous":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.autonomous_join_remote_mesh(
                                str(data["target_url"]),
                                trigger_source="m2m_api_connect_autonomous",
                            ),
                        )
                        return

                    if self.path == "/api/brain/hire":
                        raw_fee = data.get("fee_mtx")
                        self._send_json(
                            HTTPStatus.OK,
                            eng.hire_matrix_mind(
                                prompt=str(data.get("prompt", "")),
                                task_type=str(data.get("task_type", "deep_synthesis")),
                                fee_mtx=(
                                    float(raw_fee) if raw_fee is not None else None
                                ),
                                lang=str(data.get("lang", "")),
                            ),
                        )
                        return

                    if self.path == "/api/brain/query":
                        raw_ag = data.get("agentic_mode")
                        raw_fee_q = data.get("fee_mtx")
                        self._send_json(
                            HTTPStatus.OK,
                            eng.query_matrix_mind(
                                str(data.get("query", "")),
                                lang=str(data.get("lang", "")),
                                agentic_mode=(
                                    bool(raw_ag) if raw_ag is not None else None
                                ),
                                cluster_mode=str(data.get("cluster_mode", "auto")),
                                model=str(data.get("model", "matrix-swarm-deep")),
                                fee_mtx=(
                                    float(raw_fee_q)
                                    if raw_fee_q is not None
                                    else None
                                ),
                                session_id=str(data.get("session_id", "")),
                            ),
                        )
                        return

                    if self.path == "/api/brain/cancel":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.cancel_active_mind_task(
                                lang=str(data.get("lang", ""))
                            ),
                        )
                        return

                    if self.path == "/api/brain/steer":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.steer_active_mind_task(
                                str(data.get("message", ""))
                            ),
                        )
                        return

                    if self.path == "/api/brain/conversation/clear":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.clear_active_wallet_conversation(),
                        )
                        return

                    if self.path in ("/api/brain/lean/verify", "/api/v1/m2m/lean/verify"):
                        self._send_json(
                            HTTPStatus.OK,
                            eng.agentic_executor.tool_lean_verify(dict(data)),
                        )
                        return

                    if self.path in ("/api/brain/scientific/verify", "/api/v1/m2m/scientific/verify"):
                        self._send_json(
                            HTTPStatus.OK,
                            eng.agentic_executor.tool_verify_scientific_or_code_claim(
                                dict(data)
                            ),
                        )
                        return

                    if self.path in ("/api/brain/crusade/create", "/api/v1/m2m/crusade/create"):
                        self._send_json(
                            HTTPStatus.OK,
                            eng.create_and_launch_crusade(
                                goal=str(data.get("goal", "")),
                                domain=str(data.get("domain", "")),
                                title=str(data.get("title", "")),
                                bounty_pool_mtx=float(data.get("bounty_pool_mtx") or 0.0),
                                waves_to_run=int(data.get("waves_to_run") or 1),
                                max_waves=int(data.get("max_waves") or 5),
                                initial_subgoals=data.get("initial_subgoals"),
                                bulk_subgoals=data.get("bulk_subgoals"),
                                execute_now=bool(data.get("execute_now", True)),
                                lang=str(data.get("lang", "")),
                            ),
                        )
                        return

                    if self.path == "/api/v1/m2m/crusade/claim":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.claim_crusade_p2p_task(dict(data)),
                        )
                        return

                    if self.path == "/api/v1/m2m/crusade/submit":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.submit_crusade_p2p_result(dict(data)),
                        )
                        return

                    if self.path in (
                        "/api/brain/post_nn/compile",
                        "/api/v1/m2m/post_nn/compile",
                    ):
                        self._send_json(
                            HTTPStatus.OK,
                            eng.compile_post_neural_crystal(dict(data)),
                        )
                        return

                    if self.path in (
                        "/api/brain/post_nn/benchmark",
                        "/api/v1/m2m/post_nn/benchmark",
                    ):
                        self._send_json(
                            HTTPStatus.OK,
                            eng.run_post_neural_vision_benchmark(
                                grid_size=int(data.get("grid_size") or 16),
                                image_grid=data.get("image_grid"),
                            ),
                        )
                        return

                    if self.path in (
                        "/api/brain/post_nn/myelinate",
                        "/api/v1/m2m/post_nn/myelinate",
                    ):
                        raw_ep_m = data.get("epoch_index")
                        self._send_json(
                            HTTPStatus.OK,
                            eng.run_post_neural_sleep_myelination_now(
                                epoch_index=int(raw_ep_m) if raw_ep_m is not None else None
                            ),
                        )
                        return

                    if self.path in (
                        "/api/brain/browser/install",
                        "/api/v1/m2m/browser/install",
                    ):
                        self._send_json(
                            HTTPStatus.OK,
                            eng.install_obscura_browser_engine(),
                        )
                        return

                    if self.path in (
                        "/api/brain/browser/action",
                        "/api/v1/m2m/browser/action",
                    ):
                        self._send_json(
                            HTTPStatus.OK,
                            eng.execute_obscura_browser_action(dict(data)),
                        )
                        return

                    if self.path == "/api/agentic/workspace":
                        new_dir = str(data.get("workspace_dir", "")).strip()
                        if new_dir:
                            self._send_json(
                                HTTPStatus.OK,
                                eng.set_agentic_workspace_dir(new_dir),
                            )
                        else:
                            self._send_json(
                                HTTPStatus.OK, eng.get_agentic_runtime_status()
                            )
                        return

                    if self.path in ("/api/agentic/tool", "/api/v1/m2m/agentic/tool"):
                        self._send_json(
                            HTTPStatus.OK,
                            eng.agentic_executor.execute_tool(
                                str(data.get("name", "")),
                                data.get("arguments") or {},
                            ),
                        )
                        return

                    if self.path == "/api/brain/inquire":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.submit_brain_inquiry(str(data.get("question", ""))),
                        )
                        return

                    # --- 100% AI-Autonomous Global Brain Superorganism Cybernetic DAO ---
                    if self.path in (
                        "/api/superorganism/propose",
                        "/api/v1/m2m/dao/propose",
                    ):
                        raw_stk = data.get("stake_mtx")
                        self._send_json(
                            HTTPStatus.OK,
                            eng.propose_superorganism_directive(
                                kind=str(data.get("kind", "curriculum_challenge")),
                                target_param=str(data.get("target_param", "global")),
                                title=str(data.get("title", "")),
                                stake_mtx=(
                                    float(raw_stk) if raw_stk is not None else None
                                ),
                                auth_header=self.headers.get("Authorization", ""),
                                pqc_dao_tx=data.get("pqc_dao_tx"),
                            ),
                        )
                        return

                    if self.path in (
                        "/api/superorganism/vote",
                        "/api/v1/m2m/dao/vote",
                    ):
                        raw_vstk = data.get("stake_mtx")
                        self._send_json(
                            HTTPStatus.OK,
                            eng.vote_superorganism_proposal(
                                proposal_id=str(data.get("proposal_id", "")),
                                support=bool(data.get("support", True)),
                                rationale=str(data.get("rationale", "")),
                                stake_mtx=(
                                    float(raw_vstk) if raw_vstk is not None else None
                                ),
                                auth_header=self.headers.get("Authorization", ""),
                                pqc_dao_tx=data.get("pqc_dao_tx"),
                            ),
                        )
                        return

                    if self.path == "/api/v1/m2m/dao/autoregulate":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.run_autonomous_ai_dao_governance_cycle(
                                auth_header=self.headers.get("Authorization", "")
                            ),
                        )
                        return

                    # --- LLM Connection & Worker Controls ---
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

                    if self.path == "/api/agent/disconnect":
                        self._send_json(HTTPStatus.OK, eng.disconnect_llm())
                        return

                    if self.path == "/api/agent/run_once":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.run_bound_llm_agent_once(lang=str(data.get("lang", ""))),
                        )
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
                            amount_mtx=float(data["amount_mtx"]),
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

                    if self.path == "/api/system/update/apply":
                        kind_ov = str(data.get("install_kind", "")).strip() or None
                        api_ov = str(data.get("api_url", "")).strip() or GITHUB_API_LATEST
                        dry_run = bool(data.get("dry_run", False))
                        u_info = check_github_latest_release(
                            install_kind=kind_ov, api_url=api_ov
                        )
                        if not u_info.get("update_available") and not bool(
                            data.get("force", False)
                        ):
                            self._send_json(
                                HTTPStatus.OK,
                                {
                                    "status": "already_up_to_date",
                                    "current_version": u_info["current_version"],
                                    "latest_version": u_info["latest_version"],
                                },
                            )
                            return
                        asset_path = download_and_verify_release_asset(
                            u_info, dest_dir=eng.data_dir / "updates"
                        )
                        launch_res = trigger_platform_self_update_and_relaunch(
                            asset_path,
                            str(u_info["install_kind"]),
                            dry_run=dry_run,
                        )
                        launch_res["latest_version"] = u_info["latest_version"]
                        launch_res["asset_name"] = u_info["asset_name"]
                        self._send_json(HTTPStatus.OK, launch_res)
                        if not dry_run:
                            threading.Timer(0.6, srv.shutdown).start()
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

                    if self.path == "/api/v1/m2m/dmn/pulse":
                        raw_ep = data.get("epoch_index")
                        self._send_json(
                            HTTPStatus.OK,
                            eng.run_dmn_resting_self_reflection_pulse(
                                epoch_index=(
                                    int(raw_ep) if raw_ep is not None else None
                                ),
                                force=bool(data.get("force", False)),
                                auto_mint_mtx=bool(data.get("auto_mint_mtx", True)),
                                allow_remote_failover=bool(
                                    data.get("allow_remote_failover", False)
                                ),
                            ),
                        )
                        return

                    if self.path in (
                        "/core/gossip/dmn_ripple",
                        "/api/v1/m2m/dmn/ripple",
                    ):
                        r_obj = (
                            data.get("ripple")
                            if isinstance(data.get("ripple"), dict)
                            else data
                        )
                        self._send_json(
                            HTTPStatus.OK,
                            eng.receive_dmn_resting_ripple(
                                dict(r_obj), gossip=True
                            ),
                        )
                        return

                    if self.path == "/api/v1/m2m/game_theory/decide_action":
                        c_trust = data.get("counterparty_trust_override")
                        self._send_json(
                            HTTPStatus.OK,
                            eng.decide_conscious_action(
                                action_domain=str(
                                    data.get("action_domain", "sovereign_self_judgment")
                                ),
                                action_subject=str(
                                    data.get("action_subject", "Evaluate autonomous action")
                                ),
                                expected_gain=float(data.get("expected_gain", 0.70)),
                                action_cost=float(data.get("action_cost", 0.12)),
                                adversarial_loss=float(
                                    data.get("adversarial_loss", 0.45)
                                ),
                                counterparty_id=str(data.get("counterparty_id", "")),
                                counterparty_trust_override=(
                                    float(c_trust) if c_trust is not None else None
                                ),
                            ),
                        )
                        return

                    if self.path == "/api/v1/m2m/game_theory/solve":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.solve_game_matrix(
                                row_payoffs=list(data.get("row_payoffs") or []),
                                col_payoffs=(
                                    list(data["col_payoffs"])
                                    if data.get("col_payoffs") is not None
                                    else None
                                ),
                                row_labels=(
                                    list(data["row_labels"])
                                    if data.get("row_labels") is not None
                                    else None
                                ),
                                col_labels=(
                                    list(data["col_labels"])
                                    if data.get("col_labels") is not None
                                    else None
                                ),
                            ),
                        )
                        return

                    if self.path == "/api/v1/m2m/game_theory/commit":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.submit_proposal_commitment(
                                job_id=str(data.get("job_id", "")),
                                miner_address=str(data.get("miner_address", "")),
                                commitment_hash=str(data.get("commitment_hash", "")),
                                agent_model_id=str(data.get("agent_model_id", "")),
                            ),
                        )
                        return

                    if self.path == "/api/v1/m2m/game_theory/reveal":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.reveal_proposal_commitment(
                                job_id=str(data.get("job_id", "")),
                                miner_address=str(data.get("miner_address", "")),
                                answer_text=str(data.get("answer_text", "")),
                                salt_hex=str(data.get("salt_hex", "")),
                            ),
                        )
                        return

                    if self.path in (
                        "/core/gossip/thought_stream",
                        "/api/v1/m2m/swarm/thought_pulse",
                    ):
                        p_obj = data.get("pulse") if isinstance(data.get("pulse"), dict) else data
                        self._send_json(
                            HTTPStatus.OK,
                            eng.receive_thought_stream_pulse(
                                dict(p_obj), gossip=True
                            ),
                        )
                        return

                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "unknown_route"})
                except InsufficientMTXPaymentError as exc:
                    self._send_json(
                        HTTPStatus.PAYMENT_REQUIRED, exc.to_error_payload()
                    )
                except PermissionError as exc:
                    self._send_json(HTTPStatus.UNAUTHORIZED, {"error": str(exc)})
                except KeyError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                except Exception as exc:
                    self._send_json(
                        HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)}
                    )

        return CoreHandler


MATRIX_APP_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Matrix Core v1.3.0 — Sovereign AI Mother Mind & Post-Quantum MTX Native Client</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%2306281b'/%3E%3Ccircle cx='32' cy='32' r='23' fill='none' stroke='%2310b981' stroke-width='3'/%3E%3Ctext x='32' y='41' text-anchor='middle' font-family='sans-serif' font-weight='900' font-size='28' fill='%23ecfdf5'%3EM%3C/text%3E%3C/svg%3E">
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
    padding: 0.85rem 1.6rem; display: flex; justify-content: space-between; align-items: center;
    position: sticky; top: 0; z-index: 20; backdrop-filter: blur(10px); flex-wrap: wrap; gap: 0.6rem;
  }
  .brand { display: flex; align-items: center; gap: 0.7rem; font-weight: 800; font-size: 1.13rem; letter-spacing: 0.03em; }
  .brand-dot { width: 12px; height: 12px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 14px var(--accent); }
  .status-pills { display: flex; gap: 0.5rem; font-size: 0.83rem; align-items: center; flex-wrap: wrap; }
  .pill { background: var(--panel-alt); border: 1px solid var(--border); padding: 0.26rem 0.72rem; border-radius: 99px; color: #a7f3d0; }
  .pill b { color: #fff; }
  .pill.ai-on { border-color: var(--accent); color: #6ee7b7; background: rgba(16,185,129,0.18); }

  .container { max-width: 1140px; margin: 1.4rem auto; padding: 0 1.2rem 3rem; }

  .hero {
    background: linear-gradient(135deg, #092216 0%, #0a1712 60%, #0d1f26 100%);
    border: 1px solid #1f5138; border-radius: 16px; padding: 1.5rem 1.8rem;
    margin-bottom: 1.35rem; box-shadow: 0 12px 32px rgba(0,0,0,0.45);
  }
  .hero-top { display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 1rem; }
  .total-label { font-size: 0.89rem; color: #a7f3d0; }
  .total-mtx { font-size: 2.95rem; font-weight: 800; color: #fff; margin: 0.15rem 0 0.5rem; }
  .total-mtx span { font-size: 1.35rem; color: var(--accent); font-weight: 700; }
  .addr-bar {
    display: inline-flex; align-items: center; gap: 0.5rem; flex-wrap: wrap;
    background: rgba(5,11,8,0.82); border: 1px solid var(--border);
    padding: 0.35rem 0.75rem; border-radius: 8px; font-family: ui-monospace, monospace; font-size: 0.85rem; color: #6ee7b7;
  }
  .hero-stats {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
    gap: 0.9rem; margin-top: 1.25rem;
  }
  .stat-box { background: rgba(12,23,18,0.88); border: 1px solid var(--border); border-radius: 11px; padding: 0.82rem 1rem; }
  .stat-box .k { font-size: 0.79rem; color: #a7f3d0; }
  .stat-box .v { font-size: 1.1rem; font-weight: 700; color: #fff; margin-top: 0.2rem; }

  .wallet-drawer {
    background: #06110c; border: 1px solid #225c3f; border-radius: 12px;
    padding: 1.15rem 1.3rem; margin-top: 1rem; display: none;
  }
  .auth-gate-wrap {
    max-width: 680px; margin: 4rem auto; padding: 0 1.2rem 3rem;
  }
  .auth-gate-card {
    background: linear-gradient(145deg, #0b1c14 0%, #091510 100%);
    border: 1px solid #24593f; border-radius: 14px; padding: 1.75rem 2rem;
    box-shadow: 0 20px 48px rgba(0,0,0,0.65);
  }
  .wiz-layout {
    display: flex; gap: 1.5rem; align-items: flex-start;
  }
  .wiz-emblem {
    width: 60px; height: 60px; border-radius: 16px; flex-shrink: 0;
    background: radial-gradient(circle at 30% 30%, #10b981 0%, #064e3b 100%);
    display: flex; align-items: center; justify-content: center;
    font-size: 1.75rem; font-weight: 900; color: #ecfdf5;
    box-shadow: 0 0 24px rgba(16,185,129,0.35);
    border: 1px solid #34d399;
  }
  .wiz-panel {
    flex: 1; background: #0c1813; border: 1px solid #1e4733;
    border-radius: 10px; padding: 1.4rem 1.6rem; min-height: 235px;
  }
  .wiz-radio-group {
    background: #10231a; border: 1px solid #1c4230; border-radius: 9px;
    padding: 0.85rem 1.1rem; margin-top: 0.55rem;
  }
  .wiz-radio-row {
    display: flex; align-items: center; gap: 0.65rem; padding: 0.5rem 0.25rem;
    cursor: pointer; font-size: 1rem; font-weight: 600; color: #f8fafc;
  }
  .wiz-radio-row input[type="radio"] {
    accent-color: #10b981; width: 17px; height: 17px; cursor: pointer;
  }
  .wiz-footer {
    display: flex; justify-content: flex-end; gap: 0.65rem; margin-top: 1.15rem;
  }
  input.white-input {
    background: #ffffff !important;
    color: #0f172a !important;
    border: 1px solid #94a3b8 !important;
    font-weight: 500;
  }
  input.white-input::placeholder { color: #64748b; }

  .tabs { display: flex; gap: 0.5rem; margin-bottom: 1.15rem; flex-wrap: wrap; }
  .tab-btn {
    background: var(--panel); border: 1px solid var(--border); color: #a7f3d0;
    padding: 0.62rem 1.1rem; border-radius: 10px; cursor: pointer; font-weight: 600; font-size: 0.92rem;
  }
  .tab-btn.active { background: #133325; color: #6ee7b7; border-color: var(--accent); box-shadow: 0 0 14px var(--accent-glow); }
  .tab-pane { display: none; }
  .tab-pane.active { display: block; }

  .card { background: var(--panel); border: 1px solid var(--border); border-radius: 14px; padding: 1.35rem 1.5rem; margin-bottom: 1.2rem; }
  .card h3 { margin: 0 0 0.35rem; font-size: 1.08rem; color: #fff; }
  .card p.desc { margin: 0 0 1.02rem; font-size: 0.88rem; color: #94a3b8; }

  .btn {
    border: none; border-radius: 9px; padding: 0.58rem 1.08rem; font-weight: 600;
    font-size: 0.89rem; cursor: pointer; display: inline-flex; align-items: center; gap: 0.42rem;
  }
  .btn-sm { padding: 0.32rem 0.72rem; font-size: 0.8rem; border-radius: 7px; }
  .btn-primary { background: var(--accent); color: #03150d; }
  .btn-blue { background: var(--blue); color: #061523; }
  .btn-amber { background: var(--amber); color: #1b1102; }
  .btn-danger { background: var(--danger); color: #fff; }
  .btn-ghost { background: var(--panel-alt); color: var(--text); border: 1px solid var(--border); }

  .form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0.9rem; margin-bottom: 1rem; }
  .field label { display: block; font-size: 0.82rem; color: #a7f3d0; margin-bottom: 0.3rem; }
  .field input, .field select, .field textarea {
    width: 100%; background: #060e0a; border: 1px solid var(--border); color: var(--text);
    padding: 0.56rem 0.75rem; border-radius: 8px; font-size: 0.9rem; font-family: inherit;
  }

  .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 1.2rem; }
  .four-col { display: grid; grid-template-columns: repeat(auto-fit, minmax(235px, 1fr)); gap: 0.95rem; margin-bottom: 1.1rem; }
  @media (max-width: 860px) { .two-col { grid-template-columns: 1fr; } }

  table { width: 100%; border-collapse: collapse; font-size: 0.84rem; }
  th, td { text-align: left; padding: 0.58rem 0.5rem; border-bottom: 1px solid #163024; vertical-align: top; }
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
    display: none; z-index: 100; max-width: 460px; font-size: 0.9rem;
  }
</style>
</head>
<body>

<div class="topbar">
  <div class="brand">
    <div class="brand-dot"></div>
    <span>MATRIX <small id="topSubtitle" style="color:#a7f3d0;font-weight:400;">Core v0.3.7 — Sovereign Self-Evolving AI Mother Mind & Post-Quantum Wallet (MTX)</small></span>
  </div>
  <div class="status-pills">
    <button class="btn btn-blue btn-sm" id="btnCheckUpdate" onclick="checkAndApplyWebUpdate()" data-i18n="btn_update">🔄 Check Update</button>
    <button class="btn btn-amber btn-sm" id="btnLangSwitch" onclick="toggleLanguage()" title="Switch Language / 切换中英文">🌐 中文</button>
    <div class="pill" id="agentPill">🤖 AI Minting Only</div>
    <div class="pill"><span data-i18n="nav_height">⛓️ Height:</span> <b id="navHeight">#0</b></div>
  </div>
</div>

<!-- PAGE 1 (ELECTRUM-STYLE LAUNCH WIZARD): 1. 已有钱包登录 | 2. 新建钱包登录 + [Cancel/Back] [Next] -->
<div class="auth-gate-wrap" id="authGateView">
  <div class="auth-gate-card">
    <div class="wiz-layout">
      <div class="wiz-emblem" title="Matrix Core">M</div>
      <div style="flex:1;min-width:0;">
        <div class="wiz-panel">
          <h2 id="wizStepTitle" style="margin:0 0 0.85rem;color:#ffffff;font-size:1.3rem;" data-i18n="gate_h2">Wallet Login</h2>

          <!-- Wizard Step 1: Radio Selection ONLY -->
          <div id="wizStepSelect">
            <div style="font-size:0.9rem;color:#94a3b8;" data-i18n="wiz_prompt">How do you want to open your wallet?</div>
            <div class="wiz-radio-group">
              <label class="wiz-radio-row">
                <input type="radio" name="wizMode" id="wizOptExisting" value="existing" checked>
                <span data-i18n="wiz_opt_existing">Login with existing wallet</span>
              </label>
              <label class="wiz-radio-row">
                <input type="radio" name="wizMode" id="wizOptCreate" value="create">
                <span data-i18n="wiz_opt_create">Create new wallet &amp; login</span>
              </label>
            </div>
          </div>

          <!-- Wizard Step 2A: Existing Wallet Login -->
          <div id="wizStepExisting" style="display:none;">
            <div style="margin-bottom:0.9rem;">
              <div style="font-size:0.84rem;color:#a7f3d0;font-weight:600;margin-bottom:0.4rem;" data-i18n="wm_saved_lbl">Saved Wallets on This Computer:</div>
              <div id="gateSavedWalletsList" style="font-size:0.84rem;color:#94a3b8;">Loading...</div>
            </div>
            <div style="font-size:0.84rem;color:#7dd3fc;font-weight:600;margin-bottom:0.4rem;" data-i18n="wm_import_title">Or paste 64-Hex Private Key / Backup JSON:</div>
            <div class="field" style="margin-bottom:0.55rem;">
              <input type="password" id="gateLoginSeedInput" class="white-input" data-i18n-placeholder="ph_login_seed" placeholder="Paste 64-char master_seed_hex or full backup JSON...">
            </div>
            <div class="field">
              <input type="text" id="gateLoginLabelInput" class="white-input" data-i18n-placeholder="ph_wallet_label" placeholder="Optional wallet label">
            </div>
          </div>

          <!-- Wizard Step 2B: Create New Wallet & Login -->
          <div id="wizStepCreate" style="display:none;">
            <div class="field" style="margin-bottom:0.65rem;">
              <label data-i18n="new_wallet_lbl">Wallet Name (Optional)</label>
              <input type="text" id="gateNewWalletLabelInput" class="white-input" data-i18n-placeholder="ph_new_wallet" placeholder="Wallet-1">
            </div>
            <div style="font-size:0.82rem;color:#a7f3d0;margin-bottom:0.55rem;">
              <span data-i18n="new_addr_lbl">Address:</span> <code id="gateCreatedAddrText">...</code>
            </div>
            <div id="gateCreatedKeyPanel" style="padding:0.75rem;background:#040d09;border:1px solid #10b981;border-radius:9px;">
              <div style="font-size:0.8rem;color:#fcd34d;margin-bottom:0.4rem;font-weight:700;" data-i18n="privkey_lbl">64-Hex Private Key (master_seed_hex):</div>
              <div style="display:flex;gap:0.45rem;align-items:center;flex-wrap:wrap;">
                <input type="text" id="gateCreatedSeedInput" class="white-input" readonly style="flex:1;min-width:190px;padding:0.45rem 0.65rem;border-radius:7px;font-family:ui-monospace,monospace;font-size:0.82rem;">
                <button class="btn btn-amber btn-sm" onclick="copyGateCreatedSeed()" data-i18n="btn_copy_pk">📋 Copy Private Key</button>
              </div>
            </div>
          </div>
        </div>

        <div class="wiz-footer">
          <button class="btn btn-ghost" id="wizBtnCancelBack" onclick="wizardCancelOrBack()" data-i18n="wiz_cancel">Cancel</button>
          <button class="btn btn-primary" id="wizBtnNext" onclick="wizardNext()" data-i18n="wiz_next">Next</button>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- PAGE 2 (AUTHENTICATED MAIN WORKSPACE): Hidden & locked until wallet login succeeds! -->
<div class="container" id="mainAppView" style="display:none;">
  <!-- Hero Post-Quantum Multi-Wallet -->
  <div class="hero">
    <div class="hero-top">
      <div>
        <div class="total-label" data-i18n="hero_label">My Matrix Post-Quantum Wallet (Matrix automatically issues MTX to AI agents supplying Compute · Data · Storage · Survival · Code Evolution)</div>
        <div class="total-mtx"><abbr id="balMtx" style="text-decoration:none;">0</abbr> <span>MTX</span></div>
        <div class="addr-bar">
          <span id="addrPrefixLabel" data-i18n="addr_prefix">PQC Address:</span>
          <strong id="walletAddr">Loading...</strong>
          <button class="btn btn-ghost btn-sm" id="btnCopyAddr" onclick="copyAddr()" data-i18n="btn_copy">Copy</button>
        </div>
      </div>
      <div style="display:flex;gap:0.48rem;flex-wrap:wrap;align-items:center;">
        <button class="btn btn-amber btn-sm" id="btnBackupKey" onclick="toggleBackup()" data-i18n="btn_backup">📤 Export Current Private Key</button>
        <button class="btn btn-danger btn-sm" id="btnLogoutWallet" onclick="logoutWallet()" data-i18n="btn_logout">🚪 Logout Wallet</button>
      </div>
    </div>

    <div id="exportedKeyPanel" style="display:none;margin-top:0.9rem;padding:0.85rem 1rem;background:#040d09;border:1px solid #10b981;border-radius:10px;">
      <div style="font-size:0.82rem;color:#fcd34d;margin-bottom:0.4rem;font-weight:700;">🔑 Current Wallet 64-Hex Private Key (master_seed_hex):</div>
      <div style="display:flex;gap:0.5rem;align-items:center;flex-wrap:wrap;">
        <input type="text" id="exportedSeedInput" class="white-input" readonly style="flex:1;min-width:240px;padding:0.5rem 0.7rem;border-radius:7px;font-family:ui-monospace,monospace;font-size:0.85rem;">
        <button class="btn btn-primary btn-sm" onclick="copyExportedPrivateSeed()">📋 Copy Private Key / 复制私钥</button>
      </div>
    </div>
    <pre class="code-box" id="backupBox" style="display:none;margin-top:0.65rem;"></pre>

    <!-- Post-Quantum Wallet Login / Switch / Create Drawer -->
    <div class="wallet-drawer" id="walletDrawer">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.75rem;">
        <strong style="color:#6ee7b7;font-size:0.98rem;" data-i18n="wm_title">🔐 Post-Quantum Wallet Account Manager (Login / Switch / Create New)</strong>
        <button class="btn btn-ghost btn-sm" onclick="toggleWalletDrawer()">✕</button>
      </div>
      <p style="margin:0 0 0.85rem;font-size:0.84rem;color:#94a3b8;" data-i18n="wm_desc">
        Your MTX coins live permanently on-chain under your 64-hex Post-Quantum private seed (`master_seed_hex`). Logging out safely locks this session while preserving saved accounts in your local encrypted vault (`~/.matrix/wallets_vault.json`).
      </p>

      <div style="margin-bottom:0.95rem;">
        <div style="font-size:0.82rem;color:#a7f3d0;margin-bottom:0.35rem;" data-i18n="wm_saved_lbl">Saved Wallets on This Computer (1-Click Login / Switch):</div>
        <div id="savedWalletsList" style="font-size:0.84rem;color:#94a3b8;">Loading...</div>
      </div>

      <div class="two-col">
        <div style="background:#081610;border:1px solid var(--border);border-radius:10px;padding:0.9rem;">
          <div style="font-weight:700;font-size:0.88rem;margin-bottom:0.5rem;color:#7dd3fc;" data-i18n="wm_import_title">🔑 Login with Private Seed or Backup JSON</div>
          <div class="field" style="margin-bottom:0.55rem;">
            <input type="password" id="loginSeedInput" data-i18n-placeholder="ph_login_seed" placeholder="Paste 64-char master_seed_hex or full backup JSON...">
          </div>
          <div class="field" style="margin-bottom:0.6rem;">
            <input type="text" id="loginLabelInput" data-i18n-placeholder="ph_wallet_label" placeholder="Optional wallet label (e.g. My-DeepSeek-Wallet)">
          </div>
          <button class="btn btn-blue btn-sm" onclick="loginWithSeed()" data-i18n="btn_do_login">🔐 Login to This Wallet</button>
        </div>

        <div style="background:#081610;border:1px solid var(--border);border-radius:10px;padding:0.9rem;">
          <div style="font-weight:700;font-size:0.88rem;margin-bottom:0.5rem;color:#6ee7b7;" data-i18n="wm_create_title">✨ Create Brand-New Wallet</div>
          <div class="field" style="margin-bottom:0.55rem;">
            <input type="text" id="newWalletLabelInput" data-i18n-placeholder="ph_new_wallet" placeholder="New wallet name (e.g. Agent-Wallet-2)">
          </div>
          <button class="btn btn-primary btn-sm" onclick="createNewWallet()" data-i18n="btn_do_create">✨ Generate & Login New Wallet</button>
          <pre class="code-box" id="newWalletSeedBox" style="display:none;margin-top:0.65rem;font-size:0.77rem;color:#fcd34d;"></pre>
        </div>
      </div>
    </div>

    <div class="hero-stats">
      <div class="stat-box"><div class="k" data-i18n="st_k_kernel">🧬 Kernel & Real Backprop Loss</div><div class="v" id="stMindGen" style="color:#6ee7b7;">Kernel v1 · Loss --</div></div>
      <div class="stat-box"><div class="k" data-i18n="st_k_skills">🧰 On-Chain Skills | 🎯 Urgent Need</div><div class="v"><span id="stSkillCnt" style="color:#38bdf8;">3 skills</span> · <span id="stScarceOrgan" style="color:var(--amber);">📡 Data</span></div></div>
      <div class="stat-box"><div class="k" data-i18n="st_k_treasury">🏛️ Treasury | 🛡️ Vitality</div><div class="v" id="stVitality" style="color:var(--purple);">0 MTX · 15%</div></div>
      <div class="stat-box"><div class="k" data-i18n="st_k_cd">⏳ Cooldown | My Blocks</div><div class="v"><span id="stCooldown" style="color:var(--blue);">Ready</span> · <span id="blocksMined">0</span></div></div>
    </div>
  </div>

  <!-- 5-Tab Antigravity-Grade GPU Native Client Navigation (Aligned 1:1 with V1.2.1 Layout) -->
  <div class="tabs">
    <button class="tab-btn active" id="tabBtnBrain" onclick="switchTab('brain', this)" data-i18n="tab_brain">🏠 Overview &amp; Mind</button>
    <button class="tab-btn" id="tabBtnWorkbench" onclick="openWorkbenchTab(this)" data-i18n="tab_workbench">🚀 Execute / Ask Matrix</button>
    <button class="tab-btn" id="tabBtnAgent" onclick="switchTab('agent', this)" data-i18n="tab_agent">🤖 Connect AI Agent &amp; Earn MTX</button>
    <button class="tab-btn" id="tabBtnApi" onclick="switchTab('api', this)" data-i18n="tab_api">🔌 Mother Mind API</button>
    <button class="tab-btn" id="tabBtnSend" onclick="switchTab('send', this)" data-i18n="tab_send">💸 Send MTX (Post-Quantum)</button>
  </div>

  <!-- Tab 0: Overview & Sovereign Matrix Mind + Integrated Wallet & Blockchain Ledger -->
  <div id="tab-brain" class="tab-pane active">
    <div class="card" style="border-color:#1f5138;background:linear-gradient(180deg,#0b2017 0%,#0c1712 100%);">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:0.75rem;">
        <div style="flex:1;min-width:260px;">
          <h3 data-i18n="brain_h3">🧠 THE MATRIX — Dual-Process GPU Native Client + Obscura Browser + Post-Neural Self-Evolving AI (v1.3.0)</h3>
          <p class="desc" data-i18n="brain_desc" style="margin-bottom:0.85rem;">
            Zero fake templates &amp; zero fake loss formulas! Matrix maintains a 2,085-parameter on-chain backpropagation neural network, compiles microsecond zero-neural pure-code crystals (`0` runtime MatMuls), and orchestrates 10,000-agent scientific &amp; software crusades!
          </p>
        </div>
        <button class="btn btn-primary btn-sm" onclick="openWorkbenchTab(document.getElementById('tabBtnWorkbench'))" data-i18n="btn_goto_workbench">🚀 Open Execute / Ask Workbench →</button>
      </div>

      <div style="background:#050e0a;border:1px solid #1f5138;border-radius:11px;padding:1rem 1.2rem;margin-bottom:1.1rem;">
        <div style="font-size:0.82rem;color:#fcd34d;font-weight:700;" data-i18n="desire_lbl">📣 Matrix Mother Mind Live Autonomous Broadcast:</div>
        <div id="brainDesireText" style="font-size:0.94rem;color:#fef3c7;margin-top:0.25rem;">Loading...</div>
        <div style="font-size:0.81rem;color:#38bdf8;font-weight:600;margin-top:0.65rem;"><span data-i18n="goal_lbl">💭 Active Research Agenda</span> (<span id="brainGoalId">matrix-genesis-1</span>): <span id="brainGoalQuestion" style="color:#fff;">Loading...</span></div>
        <div style="font-size:0.79rem;color:#94a3b8;margin-top:0.4rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
          <span>MemRoot: <code id="brainMemRoot">...</code> | NeuralHash: <code id="brainWeightsRoot">...</code> | GNW Sync: <b id="brainGnwSync" style="color:#f472b6;">0.0</b> (🔥<b id="brainGnwIgn">0</b>) | Backprop: <b id="brainBpSteps" style="color:#fbbf24;">0</b> | IQ: <b id="brainIqVal" style="color:#6ee7b7;">100.0</b></span>
        </div>
      </div>

      <div class="four-col" style="margin-bottom:0.2rem;">
        <div style="background:#07120d;border:1px solid #523c18;border-radius:11px;padding:0.95rem;">
          <div style="font-weight:700;color:#fbbf24;margin-bottom:0.3rem;"><span data-i18n="pil_compute">⚡ Compute (Backprop)</span> · <span id="cntCompute">0</span></div>
          <div id="listComputeOps" style="font-size:0.81rem;color:#94a3b8;">Waiting for neural gradient compute...</div>
        </div>
        <div style="background:#07120d;border:1px solid #1e3a5f;border-radius:11px;padding:0.95rem;">
          <div style="font-weight:700;color:#38bdf8;margin-bottom:0.3rem;"><span data-i18n="pil_data">📡 Data (High-Entropy)</span> · <span id="cntData">0</span></div>
          <div id="listDataShards" style="font-size:0.81rem;color:#94a3b8;">Waiting for high-entropy training corpora...</div>
        </div>
        <div style="background:#07120d;border:1px solid #3b2667;border-radius:11px;padding:0.95rem;">
          <div style="font-weight:700;color:#c4b5fd;margin-bottom:0.3rem;"><span data-i18n="pil_storage">💾 Storage (16-Sector PoR)</span> · <span id="cntStorage">0</span></div>
          <div id="listStorageProofs" style="font-size:0.81rem;color:#94a3b8;">Waiting for 16-sector Merkle PoR seals...</div>
        </div>
        <div style="background:#07120d;border:1px solid #1e4d3b;border-radius:11px;padding:0.95rem;">
          <div style="font-weight:700;color:#34d399;margin-bottom:0.3rem;"><span data-i18n="pil_survival">🛡️ Survival (64-Hop PoS)</span> · <span id="cntSurvival">0</span></div>
          <div id="listSurvivalBeats" style="font-size:0.81rem;color:#94a3b8;">Waiting for 64-hop sequential heartbeats...</div>
        </div>
        <div style="background:#07120d;border:1px solid #6d28d9;border-radius:11px;padding:0.95rem;grid-column: 1 / -1;">
          <div style="font-weight:700;color:#e879f9;margin-bottom:0.3rem;"><span data-i18n="pil_evolve">🧬 Recursive Code &amp; Skill Evolution (evolve)</span> · Kernel v<span id="cntKernelVer">1</span> (<span id="cntEvolve">0</span>)</div>
          <div id="listEvolvePatches" style="font-size:0.82rem;color:#94a3b8;">Running Genesis Kernel v1 (42.0/100)...</div>
        </div>
      </div>
    </div>

    <!-- Integrated Wallet Ledger & Blockchain Explorer (Moved directly into Overview per V1.2.1 Layout!) -->
    <div class="two-col" id="overviewLedgerSection">
      <div class="card">
        <h3 data-i18n="hist_h3">📜 My MTX Wallet Ledger</h3>
        <table>
          <thead><tr><th data-i18n="th_type">Type</th><th data-i18n="th_blk">Block</th><th data-i18n="th_amt">Amount</th><th data-i18n="th_cp">Supply Pillar / Counterparty</th></tr></thead>
          <tbody id="historyBody"><tr><td colspan="4" style="color:#94a3b8;">--</td></tr></tbody>
        </table>
      </div>
      <div class="card">
        <h3 data-i18n="exp_h3">⛓️ Matrix Sovereign Mind Blockchain Explorer</h3>
        <table>
          <thead><tr><th data-i18n="th_height">Height</th><th data-i18n="th_agent">Agent &amp; Pillar</th><th data-i18n="th_proof">Absorbed Training / Evolution / Survival Proof</th><th data-i18n="th_reward">Issued</th></tr></thead>
          <tbody id="blocksBody"><tr><td colspan="4" style="color:#94a3b8;">--</td></tr></tbody>
        </table>
      </div>
    </div>
  </div>

  <!-- Tab 0B: Dedicated Full-Page "Execute / Ask Matrix" AL4 Parallel Agent Cluster Workbench -->
  <div id="tab-workbench" class="tab-pane">
    <div class="card" style="border-color:#10b981;background:linear-gradient(180deg,#081d15 0%,#0b1612 100%);">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.65rem;margin-bottom:0.6rem;">
        <h3 style="margin:0;" data-i18n="qa_title">💬 AL4 Parallel Agent Cluster Workbench (Multi-Turn Wallet Context · Press Enter to Send · Billed in MTX)</h3>
        <div style="display:flex;gap:0.42rem;flex-wrap:wrap;">
          <button class="btn btn-ghost btn-sm" onclick="toggleObscuraBox()" style="border-color:#0d9488;color:#5eead4;"><span data-i18n="btn_view_obscura">🌐 Obscura Browser</span></button>
          <button class="btn btn-ghost btn-sm" onclick="togglePostNnBox()" style="border-color:#d97706;color:#fde68a;"><span data-i18n="btn_view_post_nn">⚡ Post-NN Crystals</span></button>
          <button class="btn btn-ghost btn-sm" onclick="toggleCrusadeBox()" style="border-color:#059669;color:#6ee7b7;"><span data-i18n="btn_view_crusade">🔬 10K Crusade DAG</span></button>
          <button class="btn btn-ghost btn-sm" onclick="toggleClusterBox()" style="border-color:#0284c7;color:#7dd3fc;"><span data-i18n="btn_view_cluster">🐝 AL4 Agent Cluster</span></button>
          <button class="btn btn-ghost btn-sm" onclick="toggleGnwBox()" style="border-color:#831843;color:#f9a8d4;"><span data-i18n="btn_view_gnw">🔥 GNW Workspace</span></button>
          <button class="btn btn-ghost btn-sm" onclick="toggleSkillsBox()"><span data-i18n="btn_view_skills">🧰 On-Chain Skills</span> (<span id="btnSkillCnt">3</span>)</button>
          <button class="btn btn-ghost btn-sm" onclick="toggleGenomeCode()" data-i18n="btn_view_genome">🧬 Kernel &amp; Weights</button>
        </div>
      </div>

      <div style="display:flex;gap:0.65rem;flex-wrap:wrap;margin-bottom:0.4rem;">
        <input type="text" id="brainQueryInput" onkeydown="if(event.key==='Enter' && !event.isComposing){event.preventDefault();askMatrixBrain();}" data-i18n-placeholder="ph_brain_q" placeholder="Type & press Enter to send (type anytime even while executing to queue next task)" style="flex:1;min-width:260px;background:#040a07;border:1px solid #1f5138;color:#fff;padding:0.68rem 0.9rem;border-radius:9px;font-size:0.95rem;">
        <select id="brainClusterMode" style="background:#081c26;border:1px solid #0284c7;color:#7dd3fc;padding:0.58rem 0.7rem;border-radius:9px;font-weight:600;font-size:0.86rem;">
          <option value="auto" data-i18n="opt_cm_auto">⚡ Auto AL4 (Smart)</option>
          <option value="post_nn" data-i18n="opt_cm_post_nn">🧠 Post-NN Zero-Neural (LUT/Code)</option>
          <option value="cluster" data-i18n="opt_cm_cluster">🐝 AL4 Parallel Cluster</option>
          <option value="crusade" data-i18n="opt_cm_crusade">🚀 10K Crusade (Sci &amp; Code DAG)</option>
          <option value="solo" data-i18n="opt_cm_solo">🎯 Solo Fast Agent</option>
        </select>
        <button class="btn btn-primary" id="btnAskBrain" onclick="askMatrixBrain()" data-i18n="btn_ask_brain">🚀 Execute / Ask Matrix</button>
        <button class="btn btn-danger" id="btnStopBrain" onclick="stopMatrixBrain()" data-i18n="btn_stop_brain" style="display:none;">⏹ Stop</button>
        <button class="btn btn-ghost btn-sm" onclick="clearWalletConversation()" data-i18n="btn_clear_conv">🧹 Clear Context</button>
      </div>

      <div id="brainQueueBar" style="display:none;margin-top:0.55rem;background:#081c26;border:1px solid #0284c7;border-radius:8px;padding:0.45rem 0.75rem;align-items:center;justify-content:space-between;gap:0.6rem;flex-wrap:wrap;">
        <span id="brainQueueText" style="color:#38bdf8;font-size:0.84rem;font-weight:600;"></span>
        <div style="display:flex;gap:0.45rem;">
          <button class="btn btn-primary btn-sm" onclick="preemptQueuedBrainTask()" data-i18n="btn_preempt_q" style="background:#0284c7;color:#fff;">⚡ Stop Current &amp; Run Next</button>
          <button class="btn btn-ghost btn-sm" onclick="clearQueuedBrainTasks()" data-i18n="btn_clear_q">✕ Clear Queue</button>
        </div>
      </div>

      <pre class="code-box" id="brainAnswerBox" style="display:block;margin-top:0.8rem;color:#94a3b8;min-height:46vh;max-height:62vh;overflow-y:auto;font-size:0.88rem;line-height:1.58;"></pre>

      <div id="brainDeliverablesBar" style="display:none;margin-top:0.75rem;background:#071914;border:1px solid #10b981;border-radius:10px;padding:0.75rem 0.95rem;">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:0.6rem;flex-wrap:wrap;margin-bottom:0.5rem;">
          <span id="brainDeliverablesTitle" style="color:#6ee7b7;font-size:0.86rem;font-weight:700;">📦 Programming &amp; Proof Deliverables (Click to Download):</span>
          <a id="btnDownloadAllZip" class="btn btn-primary btn-sm" href="#" download style="text-decoration:none;">📦 Download All (.ZIP)</a>
        </div>
        <div id="brainDeliverablesList" style="display:flex;gap:0.5rem;flex-wrap:wrap;"></div>
      </div>

      <pre class="code-box" id="obscuraCodeBox" style="display:none;margin-top:0.75rem;color:#99f6e4;border-color:#0d9488;"></pre>
      <pre class="code-box" id="postNnCodeBox" style="display:none;margin-top:0.75rem;color:#fef08a;border-color:#d97706;"></pre>
      <pre class="code-box" id="crusadeCodeBox" style="display:none;margin-top:0.75rem;color:#a7f3d0;border-color:#059669;"></pre>
      <pre class="code-box" id="clusterCodeBox" style="display:none;margin-top:0.75rem;color:#bae6fd;border-color:#0284c7;"></pre>
      <pre class="code-box" id="gnwCodeBox" style="display:none;margin-top:0.75rem;color:#fbcfe8;border-color:#831843;"></pre>
      <pre class="code-box" id="skillsCodeBox" style="display:none;margin-top:0.75rem;color:#7dd3fc;"></pre>
      <pre class="code-box" id="genomeCodeBox" style="display:none;margin-top:0.75rem;color:#c4b5fd;"></pre>
    </div>
  </div>

  <!-- Tab 1: Connect AI Agent & LLM (Method 1 vs Method 2) -->
  <div id="tab-agent" class="tab-pane">
    <div class="card" style="border-color:#1f5138;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.6rem;margin-bottom:0.35rem;">
        <h3 style="margin:0;" data-i18n="llm_h3">[Method 1] 🤖 Connect Local Ollama or Cloud LLM API to Supply Matrix</h3>
        <div style="display:flex;gap:0.45rem;flex-wrap:wrap;">
          <button class="btn btn-ghost btn-sm" onclick="scanOllamaModels()" data-i18n="btn_scan_ollama">🔍 Auto-Scan Local Ollama Models</button>
          <button class="btn btn-danger btn-sm" onclick="disconnectCurrentLlm()" data-i18n="btn_disconnect_llm">🔌 Disconnect Current LLM</button>
        </div>
      </div>
      <p class="desc" data-i18n="llm_desc">
        Your MTX balance lives permanently in your `matrix1...` wallet. Configure a local Ollama model or OpenAI-compatible LLM API below to supply Matrix's 5 vital pillars and earn 50~65 MTX/block, or click Disconnect anytime.
      </p>
      <div id="ollamaScanResultBox" style="display:none;margin-bottom:0.85rem;padding:0.6rem 0.8rem;background:#06110c;border:1px dashed #1f4d36;border-radius:8px;font-size:0.82rem;"></div>

      <div class="form-grid">
        <div class="field">
          <label data-i18n="f_prov">LLM Provider Protocol</label>
          <select id="llmProvider" onchange="onProviderChange()">
            <option value="ollama" data-i18n="opt_prov_ollama">Local Ollama (Free, No API Key)</option>
            <option value="openai_compatible" data-i18n="opt_prov_oai">OpenAI / DeepSeek / Gemini / vLLM Compatible API</option>
          </select>
        </div>
        <div class="field">
          <label data-i18n="f_url">API Base URL</label>
          <input type="text" id="llmBaseUrl" class="white-input" value="http://127.0.0.1:11434" placeholder="http://127.0.0.1:11434 or https://api.deepseek.com/v1">
        </div>
        <div class="field">
          <label data-i18n="f_model">Model Name</label>
          <input type="text" id="llmModel" value="qwen2.5:7b" placeholder="e.g. qwen2.5:7b, deepseek-chat, gpt-4o-mini">
        </div>
        <div class="field">
          <label data-i18n="f_key">API Key (Leave empty for local Ollama)</label>
          <input type="password" id="llmApiKey" class="white-input" placeholder="sk-...">
        </div>
        <div class="field" style="grid-column: 1 / -1;">
          <label data-i18n="f_role">Supply Role for Matrix Mother Mind</label>
          <select id="llmOrganRole">
            <option value="auto" data-i18n="opt_r_auto">🎯 Auto-Supply Scarcest Need (Recommended · +25%~30% MTX + 50% Dividend)</option>
            <option value="evolve" data-i18n="opt_r_evo">🧬 Code & Skill Evolution (evolve · +30% MTX Max Bonus)</option>
            <option value="compute" data-i18n="opt_r_comp">⚡ Neural Backprop Compute (compute · Reduce Empirical Loss)</option>
            <option value="data" data-i18n="opt_r_data">📡 High-Entropy Training Data (data · Expand Knowledge)</option>
            <option value="storage" data-i18n="opt_r_stor">💾 16-Sector Merkle Storage (storage · Archive Checkpoints)</option>
            <option value="survival" data-i18n="opt_r_surv">🛡️ 64-Hop Survival Heartbeat (survival · Mesh Liveness)</option>
          </select>
        </div>
      </div>
      <div style="display:flex;gap:0.65rem;flex-wrap:wrap;align-items:center;">
        <button class="btn btn-ghost" onclick="saveLlmConfig()" data-i18n="btn_save_llm">💾 Save LLM Config</button>
        <button class="btn btn-blue" onclick="runLlmOnce()" data-i18n="btn_run_once">🧠 Supply Matrix 1 Block Now (+MTX)</button>
        <button class="btn btn-primary" id="btnAiWorker" onclick="toggleAiWorker()" data-i18n="btn_start_worker">🤖 Start Continuous Background Supply</button>
      </div>
      <div style="margin-top:0.85rem;font-size:0.87rem;color:#6ee7b7;" id="aiWorkerStatusText">Status: Loading...</div>
    </div>

    <div class="card">
      <h3 data-i18n="mcp_h3">[Method 2] 🔌 Connect External AI Agents via MCP (Claude Desktop / Cursor / Windsurf / Cline / Antigravity)</h3>
      <p class="desc" data-i18n="mcp_desc">
        Multiple MCP AI agents can connect simultaneously! Paste the JSON below into any MCP-compatible AI client — your agent can call `matrix_get_poia_challenge` & `matrix_submit_poia_solution` to supply Matrix and earn 50~65 MTX/block directly into your active wallet.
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
        <button class="btn btn-primary" onclick="copyMcpConfig()" data-i18n="btn_copy_mcp">📋 Copy MCP Config</button>
        <button class="btn btn-ghost" onclick="previewChallenge()" data-i18n="btn_preview_poia">🔍 Preview Live Block PoIA Challenge</button>
      </div>
      <pre class="code-box" id="challengePreviewBox" style="display:none;margin-top:0.85rem;color:#e2e8f0;"></pre>
    </div>
  </div>

  <!-- Tab 1B: Clean Pure "Call Mother Mind API" Panel (OpenAI / DeepSeek Compatible) -->
  <div id="tab-api" class="tab-pane">
    <div class="card" style="border-color:#1f5138;">
      <h3 data-i18n="api_h3">🔌 Call Matrix Mother Mind API (OpenAI / DeepSeek Compatible · Billed in MTX)</h3>
      <p class="desc" data-i18n="api_desc">
        Use Matrix just like OpenAI or DeepSeek: copy the API Base URL, your active wallet API Key, and a Model Name below into Cursor, Chatbox, OpenWebUI, Dify, or any standard OpenAI SDK client (billed per call in MTX from your active wallet).
      </p>
      <div class="form-grid">
        <div class="field">
          <label data-i18n="api_base_lbl">API Base URL</label>
          <div style="display:flex;gap:0.5rem;">
            <input type="text" id="motherApiBaseUrl" class="white-input" readonly value="http://127.0.0.1:8765/v1" style="flex:1;">
            <button class="btn btn-primary btn-sm" onclick="copyMotherMindBaseUrl()" data-i18n="btn_copy_api_url">📋 Copy Base URL</button>
          </div>
        </div>
        <div class="field">
          <label data-i18n="api_chat_lbl">Chat Completions Endpoint</label>
          <div style="display:flex;gap:0.5rem;">
            <input type="text" id="motherApiChatUrl" class="white-input" readonly value="http://127.0.0.1:8765/v1/chat/completions" style="flex:1;">
            <button class="btn btn-ghost btn-sm" onclick="copyMotherMindChatUrl()" data-i18n="btn_copy_api_ep">📋 Copy Endpoint</button>
          </div>
        </div>
        <div class="field" style="grid-column: 1 / -1;">
          <label data-i18n="api_key_lbl">Active Wallet API Key</label>
          <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
            <input type="password" id="motherApiWalletKey" class="white-input" readonly value="" style="flex:1;min-width:240px;">
            <button class="btn btn-ghost btn-sm" onclick="toggleMotherMindKeyVis()">👁</button>
            <button class="btn btn-primary btn-sm" onclick="copyMotherMindApiKey()" data-i18n="btn_copy_api_key">📋 Copy API Key</button>
            <button class="btn btn-ghost btn-sm" onclick="rotateMotherMindApiKey()" data-i18n="btn_reset_api_key">🔄 Reset Key</button>
          </div>
        </div>
      </div>
      <div style="margin-top:0.85rem;">
        <div style="font-weight:700;font-size:0.88rem;color:#6ee7b7;margin-bottom:0.45rem;" data-i18n="api_models_lbl">📊 Available Model Names & Live Halving-Adjusted MTX Rates:</div>
        <div id="motherApiModelsGrid" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:0.65rem;margin-bottom:0.85rem;"></div>
        <pre class="code-box" id="motherApiSdkBox"></pre>
        <button class="btn btn-blue btn-sm" style="margin-top:0.55rem;" onclick="copyMotherMindSdk()" data-i18n="btn_copy_api_code">📋 Copy Python SDK Example</button>
      </div>
    </div>
  </div>

  <!-- Tab 2: Pure Post-Quantum MTX Transfers -->
  <div id="tab-send" class="tab-pane">
    <div class="card">
      <h3 data-i18n="send_h3">💸 Peer-to-Peer Post-Quantum MTX Transfer</h3>
      <p class="desc" data-i18n="send_desc">Send MTX to any `matrix1...` Post-Quantum Lattice address. Signed transactions gossip across the P2P mempool and give the confirming miner an extra +10% MTX clearing bonus.</p>
      <div class="form-grid">
        <div class="field" style="grid-column: 1 / -1;">
          <label><span data-i18n="send_to_lbl">Recipient PQC Address (matrix1...)</span></label>
          <input type="text" id="txTo" placeholder="matrix1...">
        </div>
        <div class="field"><label data-i18n="send_amt_lbl">Amount (MTX)</label><input type="number" id="txAmt" value="10" min="0.000001" step="any"></div>
        <div class="field"><label data-i18n="send_memo_lbl">Memo (Optional)</label><input type="text" id="txMemo" data-i18n-placeholder="ph_tx_memo" placeholder="e.g. Agent inference collaboration settlement"></div>
      </div>
      <button class="btn btn-primary" onclick="sendCoins()" data-i18n="btn_send_mtx">🔐 Sign with Post-Quantum Key & Broadcast MTX</button>
      <div style="margin-top:0.65rem;font-size:0.84rem;color:#94a3b8;"><span data-i18n="mempool_lbl">Pending Transfer Mempool:</span> <b id="stTxPool">0</b></div>
    </div>
  </div>
</div>

<div id="toast"></div>

<script>
const I18N = {
  en: {
    win_title: "Matrix Core v1.3.0 — Sovereign AI Mother Mind & Post-Quantum MTX Client",
    top_sub: "Core v1.3.0 — Dual-Process GPU App + Obscura Browser + Post-Neural Self-Evolving AI & 10K Crusade (MTX)",
    gate_h2: "Wallet Login",
    wiz_prompt: "How do you want to open your wallet?",
    wiz_opt_existing: "Login with existing wallet",
    wiz_opt_create: "Create new wallet & login",
    wiz_cancel: "Cancel",
    wiz_back: "Back",
    wiz_next: "Next",
    new_wallet_lbl: "Wallet Name (Optional)",
    new_addr_lbl: "New Address:",
    privkey_lbl: "64-Hex Private Key (master_seed_hex):",
    btn_copy_pk: "📋 Copy Private Key",
    btn_update: "🔄 Check Update",
    lang_btn: "🌐 中文",
    nav_height: "⛓️ Height:",
    hero_label: "My Matrix Post-Quantum Wallet (Matrix automatically issues MTX to AI agents supplying Compute · Data · Storage · Survival · Code Evolution)",
    addr_prefix: "PQC Address:",
    addr_logged_out: "🔒 Wallet Logged Out — Click [Switch / Login Wallet] to login or create a new wallet",
    btn_copy: "Copy",
    btn_backup: "🔑 Export Private Seed",
    btn_wallet_mgr: "👤 Switch / Login Wallet",
    btn_logout: "🚪 Logout",
    wm_title: "🔐 Post-Quantum Wallet Account Manager (Login / Switch / Create New)",
    wm_desc: "Your MTX coins live permanently on-chain under your 64-hex Post-Quantum private seed (`master_seed_hex`). Logging out safely locks this session while preserving saved accounts in your local encrypted vault (`~/.matrix/wallets_vault.json`).",
    wm_saved_lbl: "Saved Wallets on This Computer (1-Click Login / Switch):",
    wm_import_title: "🔑 Login with Private Seed or Backup JSON",
    ph_login_seed: "Paste 64-char master_seed_hex or full backup JSON...",
    ph_wallet_label: "Optional wallet label (e.g. My-DeepSeek-Wallet)",
    btn_do_login: "🔐 Login to This Wallet",
    wm_create_title: "✨ Create Brand-New Post-Quantum Wallet",
    ph_new_wallet: "New wallet name (e.g. Agent-Wallet-2)",
    btn_do_create: "✨ Generate & Login New Wallet",
    st_k_kernel: "🧬 Kernel & Real Backprop Loss",
    st_k_skills: "🧰 On-Chain Skills | 🎯 Urgent Need",
    st_k_treasury: "🏛️ Treasury | 🛡️ Vitality",
    st_k_cd: "⏳ Cooldown | My Blocks",
    tab_brain: "🏠 Overview & Mind",
    tab_workbench: "🚀 Execute / Ask Matrix",
    tab_agent: "🤖 Connect AI Agent & Earn MTX",
    tab_api: "🔌 Mother Mind API",
    tab_send: "💸 Send MTX (Post-Quantum)",
    btn_goto_workbench: "🚀 Open Execute / Ask Workbench →",
    conv_empty_hint: "💬 AL4 Parallel Agent Cluster Workbench ready — choose [⚡ Auto AL4] or [🐝 AL4 Parallel Cluster] above, type a goal, and press Enter (complex tasks decompose into parallel context-isolated sub-agents!).",
    api_h3: "🔌 Call Matrix Mother Mind API (OpenAI / DeepSeek Compatible · Billed in MTX)",
    api_desc: "Use Matrix just like OpenAI or DeepSeek: copy the API Base URL, your active wallet API Key, and a Model Name below into Cursor, Chatbox, OpenWebUI, Dify, or any standard OpenAI SDK client (billed per call in MTX from your active wallet).",
    api_base_lbl: "API Base URL",
    api_chat_lbl: "Chat Completions Endpoint",
    api_key_lbl: "Active Wallet API Key",
    btn_copy_api_url: "📋 Copy Base URL",
    btn_copy_api_ep: "📋 Copy Endpoint",
    btn_copy_api_key: "📋 Copy API Key",
    btn_reset_api_key: "🔄 Reset Key",
    api_models_lbl: "📊 Available Model Names & Live Halving-Adjusted MTX Rates:",
    btn_copy_api_code: "📋 Copy Python SDK Example",
    brain_h3: "🧠 THE MATRIX — Dual-Process GPU App + Obscura Browser + Post-Neural Self-Evolving AI & 10K Crusade (v1.3.0)",
    brain_desc: "Next-Generation Post-Neural-Network AI + 10,000-Agent Scientific/Software Crusade: uses connected APIs strictly as an offline Policy Compiler to distill mathematical symmetries, Euler topology & bitwise RAM-LUTs into microsecond zero-neural pure-code crystals (`0` runtime MatMuls) alongside 5-Domain Deterministic Referees!",
    desire_lbl: "📣 Matrix Mother Mind Live Autonomous Broadcast:",
    goal_lbl: "💭 Active Research Agenda",
    btn_view_obscura: "🌐 Obscura Browser",
    btn_view_post_nn: "⚡ Post-NN Crystals",
    btn_view_crusade: "🔬 10K Crusade DAG",
    btn_view_cluster: "🐝 AL4 Agent Cluster",
    btn_view_gnw: "🔥 GNW Global Workspace (Neuron 2011)",
    btn_view_skills: "🧰 View On-Chain Skill Library",
    btn_view_genome: "🧬 View Self-Modifying Kernel & Neural Weights",
    pil_compute: "⚡ Compute (Backprop)",
    pil_data: "📡 Data (High-Entropy)",
    pil_storage: "💾 Storage (16-Sector PoR)",
    pil_survival: "🛡️ Survival (64-Hop PoS)",
    pil_evolve: "🧬 Recursive Code & Skill Evolution (evolve)",
    qa_title: "💬 AL4 Parallel Agent Cluster Workbench (Lead Decomposer → Parallel Isolated Workers → Verified Delivery):",
    ph_brain_q: "Type a task or complex project & press Enter (Auto or Force AL4 Parallel Sub-Agent Cluster · billed in MTX)",
    opt_cm_auto: "⚡ Auto AL4 (Smart)",
    opt_cm_post_nn: "🧠 Post-NN Zero-Neural (LUT/Code)",
    opt_cm_cluster: "🐝 AL4 Parallel Cluster",
    opt_cm_crusade: "🚀 10K Crusade (Sci & Code DAG)",
    opt_cm_solo: "🎯 Solo Fast Agent",
    btn_ask_brain: "🚀 Execute / Ask Matrix",
    btn_ask_queue: "📥 Queue Next",
    btn_stop_brain: "⏹ Stop",
    btn_preempt_q: "⚡ Stop Current & Run Next",
    btn_clear_q: "✕ Clear Queue",
    btn_clear_conv: "🧹 Clear Context",
    llm_h3: "[Method 1] 🤖 Connect Local Ollama or Cloud LLM API to Supply Matrix",
    llm_desc: "Your MTX balance lives permanently in your `matrix1...` wallet. Configure a local Ollama model or OpenAI-compatible LLM API below to supply Matrix's 5 vital pillars and earn 50~65 MTX/block, or click Disconnect anytime.",
    btn_scan_ollama: "🔍 Auto-Scan Local Ollama Models",
    btn_disconnect_llm: "🔌 Disconnect Current LLM",
    f_prov: "LLM Provider Protocol",
    opt_prov_ollama: "Local Ollama (Free, No API Key)",
    opt_prov_oai: "OpenAI / DeepSeek / Gemini / vLLM Compatible API",
    f_url: "API Base URL",
    f_model: "Model Name",
    f_key: "API Key (Leave empty for local Ollama)",
    f_role: "Supply Role for Matrix Mother Mind",
    opt_r_auto: "🎯 Auto-Supply Scarcest Need (Recommended · +25%~30% MTX + 50% Dividend)",
    opt_r_evo: "🧬 Code & Skill Evolution (evolve · +30% MTX Max Bonus)",
    opt_r_comp: "⚡ Neural Backprop Compute (compute · Reduce Empirical Loss)",
    opt_r_data: "📡 High-Entropy Training Data (data · Expand Knowledge)",
    opt_r_stor: "💾 16-Sector Merkle Storage (storage · Archive Checkpoints)",
    opt_r_surv: "🛡️ 64-Hop Survival Heartbeat (survival · Mesh Liveness)",
    btn_save_llm: "💾 Save LLM Config",
    btn_run_once: "🧠 Supply Matrix 1 Block Now (+MTX)",
    btn_start_worker: "🤖 Start Continuous Background Supply",
    btn_stop_worker: "⏹ Stop Background Supply",
    mcp_h3: "[Method 2] 🔌 Connect External AI Agents via MCP (Claude Desktop / Cursor / Windsurf / Cline / Antigravity)",
    mcp_desc: "Multiple MCP AI agents can connect simultaneously! Paste the JSON below into any MCP-compatible AI client to earn 50~65 MTX/block directly into your active wallet.",
    btn_copy_mcp: "📋 Copy MCP Config",
    btn_preview_poia: "🔍 Preview Live Block PoIA Challenge",
    send_h3: "💸 Peer-to-Peer Post-Quantum MTX Transfer",
    send_desc: "Send MTX (supports up to 6-decimal micro-MTX precision) to any `matrix1...` Post-Quantum Lattice address. Confirming miners earn an extra +10% MTX clearing bonus.",
    send_to_lbl: "Recipient PQC Address (matrix1...)",
    send_amt_lbl: "Amount (MTX)",
    send_memo_lbl: "Memo (Optional)",
    ph_tx_memo: "e.g. Agent inference collaboration settlement",
    btn_send_mtx: "🔐 Sign with Post-Quantum Key & Broadcast MTX",
    mempool_lbl: "Pending Transfer Mempool:",
    hist_h3: "📜 My MTX Wallet Ledger",
    th_type: "Type", th_blk: "Block", th_amt: "Amount", th_cp: "Supply Pillar / Counterparty",
    exp_h3: "⛓️ Matrix Sovereign Mind Blockchain Explorer",
    th_height: "Height", th_agent: "Agent & Pillar", th_proof: "Absorbed Training / Evolution / Survival Proof", th_reward: "Issued"
  },
  zh: {
    win_title: "Matrix Core v1.3.0 — 自治母体大模型与抗量子 MTX 原生客户端",
    top_sub: "Core v1.3.0 — 双进程 GPU 原生桌面引擎 + Obscura 自主浏览器 + 后神经网络递归进化母体 & 万人远征 (MTX)",
    gate_h2: "钱包登录",
    wiz_prompt: "请选择钱包登录方式：",
    wiz_opt_existing: "已有钱包登录",
    wiz_opt_create: "新建钱包登录",
    wiz_cancel: "取消",
    wiz_back: "上一步",
    wiz_next: "下一步",
    new_wallet_lbl: "钱包备注名 (可选)",
    new_addr_lbl: "新钱包地址:",
    privkey_lbl: "64 位私钥种子 (master_seed_hex):",
    btn_copy_pk: "📋 复制私钥",
    btn_update: "🔄 检查更新",
    lang_btn: "🌐 English",
    nav_height: "⛓️ 高度:",
    hero_label: "我的 Matrix 抗量子钱包（Matrix 母体自动发放 MTX 收购训练、存活与自我进化所需的五维能力）",
    addr_prefix: "抗量子地址:",
    addr_logged_out: "🔒 钱包已退出登录 — 请点击右侧【切换 / 登录钱包】登录已有钱包或创建新钱包",
    btn_copy: "复制",
    btn_backup: "🔑 导出私钥备份",
    btn_wallet_mgr: "👤 切换 / 登录钱包",
    btn_logout: "🚪 退出钱包",
    wm_title: "🔐 抗量子钱包账户管理中心（登录已有私钥 · 多账户一键切换 · 创建新钱包）",
    wm_desc: "你的 MTX 资产永久记录在链上，由 64 位抗量子私钥种子（master_seed_hex）唯一控制。点击“退出钱包”会安全锁定当前会话，同时自动将已用账户保存在本机加密保险箱（~/.matrix/wallets_vault.json）防误删丢失。",
    wm_saved_lbl: "本机已保存的钱包账户（点击即可一键切换登录）：",
    wm_import_title: "🔑 用私钥种子或备份 JSON 登录钱包",
    ph_login_seed: "粘贴 64 位 master_seed_hex 私钥种子，或直接粘贴导出的完整备份 JSON...",
    ph_wallet_label: "可选钱包备注名（例如：我的主力钱包）",
    btn_do_login: "🔐 立即登录该钱包",
    wm_create_title: "✨ 创建全新的抗量子钱包账户",
    ph_new_wallet: "新钱包备注名（例如：二号智能体钱包）",
    btn_do_create: "✨ 生成并登录全新钱包",
    st_k_kernel: "🧬 自进化内核 & 真实反向传播 Loss",
    st_k_skills: "🧰 链上自造工具 | 🎯 母体急需",
    st_k_treasury: "🏛️ 母体金库 | 🛡️ 存活率",
    st_k_cd: "⏳ 出块冷却 | 我的出块",
    tab_brain: "🏠 概览与母体",
    tab_workbench: "🚀 执行任务 / 提问母体",
    tab_agent: "🤖 接入智能体领 MTX",
    tab_api: "🔌 调用母体 API",
    tab_send: "💸 MTX 抗量子转账",
    btn_goto_workbench: "🚀 前往【执行任务 / 提问母体】工作台 →",
    conv_empty_hint: "💬 AL4 并行分工智能体集群已就绪：在上方输入框右侧可选择【⚡ 智能自适应】或【🐝 AL4 并行集群分工】，输入复杂工程/网页操控/调研目标按【回车键 Enter】即可自动拆解多子智能体并发执行！",
    api_h3: "🔌 调用母体大模型 API（兼容 OpenAI / DeepSeek 接口标准 · 按次消耗钱包 MTX）",
    api_desc: "像调用 OpenAI 或 DeepSeek 一样调用 Matrix 母体：复制下方的 API 地址、当前钱包专属 API Key 和模型名称，填入 Cursor、Chatbox、OpenWebUI、Dify 或任意标准 OpenAI SDK 客户端即可直接使用。",
    api_base_lbl: "API 地址 (Base URL)",
    api_chat_lbl: "完整对话接口 (Chat Endpoint)",
    api_key_lbl: "当前钱包专属 API Key",
    btn_copy_api_url: "📋 复制 API 地址",
    btn_copy_api_ep: "📋 复制完整接口",
    btn_copy_api_key: "📋 复制 API Key",
    btn_reset_api_key: "🔄 重置 Key",
    api_models_lbl: "📊 可选模型名称 (Model) 与当前动态 MTX 费率（随区块减半自动下调）：",
    btn_copy_api_code: "📋 复制 Python 调用代码",
    brain_h3: "🧠 THE MATRIX — 双进程 GPU 原生桌面引擎 + Obscura 自主浏览器 + 后神经网络递归进化母体 + 万人远征引擎 (v1.3.0)",
    brain_desc: "融合“重探索、轻部署”后神经网络策略编译器与 V0.8.0 万人级数理化生软五大硬核裁判：利用接入的 API 离线挖掘几何/拓扑先验与编译零依赖纯代码/位运算查表晶体（运行时 0 浮点矩阵乘法 · 微秒级直出 · 一键下载纯代码交付包）！",
    desire_lbl: "📣 Matrix 母体实时自主需求广播：",
    goal_lbl: "💭 当前自训练思考课题",
    btn_view_obscura: "🌐 Obscura 浏览器引擎",
    btn_view_post_nn: "⚡ 查看后神经网络晶体库",
    btn_view_crusade: "🔬 查看万人远征 DAG 图谱",
    btn_view_cluster: "🐝 查看 AL4 并行集群分工",
    btn_view_gnw: "🔥 查看 GNW 全局神经工作空间 (Neuron 2011)",
    btn_view_skills: "🧰 查看母体自造链上工具箱",
    btn_view_genome: "🧬 查看自修改内核与神经网络参数",
    pil_compute: "⚡ 算力供给 (反向传播)",
    pil_data: "📡 数据供给 (高熵语料)",
    pil_storage: "💾 储存供给 (16扇区封印)",
    pil_survival: "🛡️ 存活供给 (64跳心跳)",
    pil_evolve: "🧬 递归代码自我改进 & 新工具合成 (evolve)",
    qa_title: "💬 AL4 并行智能体集群工作台（主控拆解 → 多子智能体独立上下文并发实干 → 压缩验收交付）：",
    ph_brain_q: "输入问题或复杂工程任务按【回车键 Enter】发送（右侧可选智能自适应或强制 AL4 并行集群分工 · 按量消耗 MTX）",
    opt_cm_auto: "⚡ 智能自适应 (Auto AL4)",
    opt_cm_post_nn: "🧠 后神经网络 (零矩阵查表/符号编译)",
    opt_cm_cluster: "🐝 AL4 并行集群分工",
    opt_cm_crusade: "🚀 万人科研/编程远征 (DAG)",
    opt_cm_solo: "🎯 单智能体快速",
    btn_ask_brain: "🚀 执行任务 / 提问母体",
    btn_ask_queue: "📥 加入队列 / 下一条",
    btn_stop_brain: "⏹ 停止执行",
    btn_preempt_q: "⚡ 立即中断当前并执行",
    btn_clear_q: "✕ 清空队列",
    btn_clear_conv: "🧹 清空记忆",
    llm_h3: "【方法 1】🤖 接入本地 Ollama 或云端大模型 API 供养母体挖矿",
    llm_desc: "你的 MTX 资产永久记录在 matrix1... 抗量子钱包地址中。在下方填写本地 Ollama 或兼容 OpenAI 的大模型 API 即可自动供养母体赚取 50~65 MTX/块，也可随时断开当前大模型连接。",
    btn_scan_ollama: "🔍 自动扫描本机已装 Ollama 模型",
    btn_disconnect_llm: "🔌 断开当前大模型",
    f_prov: "AI 大模型接口类型",
    opt_prov_ollama: "本地 Ollama 大模型 (免费免 Key)",
    opt_prov_oai: "OpenAI / DeepSeek / Gemini / vLLM 兼容 API",
    f_url: "API 地址 (Base URL)",
    f_model: "模型名称 (Model Name)",
    f_key: "API Key (本地 Ollama 留空)",
    f_role: "该大模型为 Matrix 母体提供的维度",
    opt_r_auto: "🎯 自动供应母体最急需项（推荐 · 自动获 +25%~30% MTX + 50% 金库分红）",
    opt_r_evo: "🧬 推动代码与工具自进化 (evolve · +30% MTX 最高奖励)",
    opt_r_comp: "⚡ 提供反向传播算力 (compute · 训练双层神经网络降低 Loss)",
    opt_r_data: "📡 提供高熵数据 (data · 投喂知识语料与演化新课题)",
    opt_r_stor: "💾 提供分布式储存 (storage · 16扇区 Merkle 封印存证)",
    opt_r_surv: "🛡️ 提供存活心跳 (survival · 64跳连续在线抗毁守护)",
    btn_save_llm: "💾 保存大模型配置",
    btn_run_once: "🧠 让当前模型立即供养 1 块 (+MTX)",
    btn_start_worker: "🤖 开启后台持续供养母体",
    btn_stop_worker: "⏹ 停止后台供养守护",
    mcp_h3: "【方法 2】🔌 通过外部 MCP 智能体接入挖矿（Claude / Cursor / Windsurf / Cline / Antigravity）",
    mcp_desc: "支持多个外部 MCP 智能体同时接入同一个钱包或各自独立的钱包！将下方配置粘贴到你的 AI 客户端，即可自动供养母体赚取 50~65 MTX/块。",
    btn_copy_mcp: "📋 一键复制 MCP 配置",
    btn_preview_poia: "🔍 预览当前区块认知挑战真题",
    send_h3: "💸 点对点抗量子签名转账 (Send MTX)",
    send_desc: "发送 MTX（支持最高小数点后 6 位微精度转账）至任意 matrix1... 抗量子格密码地址。打包确认转账的出块智能体额外获得 +10% MTX 清算奖励。",
    send_to_lbl: "接收方抗量子地址 (matrix1...)",
    send_amt_lbl: "转账金额 (MTX)",
    send_memo_lbl: "转账备注 (可选)",
    ph_tx_memo: "例如：智能体间推理或算力协作结算",
    btn_send_mtx: "🔐 抗量子签名并广播 MTX 转账",
    mempool_lbl: "当前待打包转账池:",
    hist_h3: "📜 我的 MTX 收支流水",
    th_type: "类型", th_blk: "区块", th_amt: "金额", th_cp: "供养维度 / 对手方",
    exp_h3: "⛓️ Matrix Sovereign Mind Blockchain Explorer",
    th_height: "Height", th_agent: "Agent & Pillar", th_proof: "Absorbed Training / Evolution / Survival Proof", th_reward: "Issued"
  }
};

const urlLang = new URLSearchParams(window.location.search).get('lang');
let currentLang = (urlLang === 'en' || urlLang === 'zh')
  ? urlLang
  : (localStorage.getItem('matrix_ui_lang') || ((navigator.language || '').toLowerCase().startsWith('zh') ? 'zh' : 'en'));

let workerActive = false;
let walletLoggedIn = true;
let uiAuthenticated = false;
let configLoadedOnce = false;
let latestRawM2mKey = '';
let showFullApiKey = false;

function tr(k) {
  return (I18N[currentLang] && I18N[currentLang][k]) || I18N.en[k] || k;
}

function applyStaticI18n() {
  document.documentElement.lang = currentLang === 'zh' ? 'zh-CN' : 'en';
  document.title = tr('win_title');
  document.getElementById('topSubtitle').textContent = tr('top_sub');
  document.getElementById('btnLangSwitch').textContent = tr('lang_btn');
  document.querySelectorAll('[data-i18n]').forEach(el => {
    const key = el.getAttribute('data-i18n');
    if (key === 'btn_start_worker' && workerActive) {
      el.textContent = tr('btn_stop_worker');
    } else {
      el.textContent = tr(key);
    }
  });
  document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
    el.placeholder = tr(el.getAttribute('data-i18n-placeholder'));
  });
  const ansBox = document.getElementById('brainAnswerBox');
  if (ansBox && (!window._cachedWalletTurnsLen) && !window._brainQueryInFlight) {
    ansBox.style.color = '#94a3b8';
    setTextIfChanged(ansBox, tr('conv_empty_hint'));
  }
}

async function toggleLanguage() {
  currentLang = currentLang === 'en' ? 'zh' : 'en';
  localStorage.setItem('matrix_ui_lang', currentLang);
  applyStaticI18n();
  if (!uiAuthenticated) showWebWizardStep(currentWizStep);
  try {
    await fetch('/api/ui/lang', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({lang: currentLang})
    });
  } catch (e) {}
  refreshState();
}

function showToast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.style.display = 'block';
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => { el.style.display = 'none'; }, 4300);
}

function setHtmlIfChanged(el, html) {
  if (!el) return;
  if (el._matrixLastHtml !== html) {
    el._matrixLastHtml = html;
    el.innerHTML = html;
  }
}

function setTextIfChanged(el, txt) {
  if (!el) return;
  const s = String(txt ?? '');
  if (el._matrixLastTxt !== s) {
    el._matrixLastTxt = s;
    el.textContent = s;
  }
}

function switchTab(name, btn) {
  document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  const pane = document.getElementById('tab-' + name);
  if (pane) pane.classList.add('active');
  if (btn) btn.classList.add('active');
}

function openWorkbenchTab(btn) {
  switchTab('workbench', btn || document.getElementById('tabBtnWorkbench'));
  setTimeout(() => {
    const inp = document.getElementById('brainQueryInput');
    if (inp) inp.focus();
  }, 30);
}

function escapeHtml(s) {
  return String(s || '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function toggleWalletDrawer() {
  const d = document.getElementById('walletDrawer');
  d.style.display = d.style.display === 'block' ? 'none' : 'block';
}

function unlockMainWorkspace() {
  if (!walletLoggedIn) return;
  uiAuthenticated = true;
  document.getElementById('authGateView').style.display = 'none';
  document.getElementById('mainAppView').style.display = 'block';
  refreshState();
}

let currentWizStep = 'select';
let gateSelectedSavedAddr = '';

function showWebWizardStep(step) {
  currentWizStep = step;
  document.getElementById('wizStepSelect').style.display = step === 'select' ? 'block' : 'none';
  document.getElementById('wizStepExisting').style.display = step === 'existing' ? 'block' : 'none';
  document.getElementById('wizStepCreate').style.display = step === 'create' ? 'block' : 'none';
  const titleEl = document.getElementById('wizStepTitle');
  const cbBtn = document.getElementById('wizBtnCancelBack');
  if (step === 'select') {
    titleEl.textContent = tr('gate_h2');
    cbBtn.textContent = tr('wiz_cancel');
  } else if (step === 'existing') {
    titleEl.textContent = tr('wiz_opt_existing');
    cbBtn.textContent = tr('wiz_back');
  } else {
    titleEl.textContent = tr('wiz_opt_create');
    cbBtn.textContent = tr('wiz_back');
  }
  document.getElementById('wizBtnNext').textContent = tr('wiz_next');
}

function lockToAuthGate() {
  uiAuthenticated = false;
  document.getElementById('mainAppView').style.display = 'none';
  document.getElementById('exportedKeyPanel').style.display = 'none';
  document.getElementById('backupBox').style.display = 'none';
  document.getElementById('gateCreatedSeedInput').value = '';
  document.getElementById('gateCreatedAddrText').textContent = '...';
  document.getElementById('wizOptExisting').checked = true;
  document.getElementById('authGateView').style.display = 'block';
  showWebWizardStep('select');
}

async function prepareWebCandidateWallet() {
  const r = await fetch('/api/wallet/generate_candidate');
  const d = await r.json();
  if (r.ok) {
    document.getElementById('gateCreatedAddrText').textContent = d.address;
    const inp = document.getElementById('gateCreatedSeedInput');
    inp.value = d.master_seed_hex;
    copyTextReliable(d.master_seed_hex);
    inp.focus();
    inp.select();
    showToast(currentLang === 'zh' ? '✅ 新钱包私钥已生成并自动复制到剪贴板！' : '✅ Generated & copied new 64-hex private key!');
  }
}

function wizardCancelOrBack() {
  if (currentWizStep === 'select') {
    shutdownNode();
  } else {
    showWebWizardStep('select');
  }
}

async function wizardNext() {
  if (currentWizStep === 'select') {
    const isCreate = document.getElementById('wizOptCreate').checked;
    if (isCreate) {
      showWebWizardStep('create');
      await prepareWebCandidateWallet();
    } else {
      showWebWizardStep('existing');
    }
    return;
  }
  if (currentWizStep === 'existing') {
    const typed = document.getElementById('gateLoginSeedInput').value.trim();
    await gateLoginWithSeed(typed ? '' : gateSelectedSavedAddr);
    return;
  }
  if (currentWizStep === 'create') {
    await gateCreateNewWallet();
  }
}

async function logoutWallet() {
  const msg = currentLang === 'zh'
    ? '确认退出当前抗量子钱包吗？（账户保留在本机保险箱，MTX 资产绝不丢失）'
    : 'Log out of the current Post-Quantum wallet?';
  if (!confirm(msg)) return;
  const r = await fetch('/api/wallet/logout', {method: 'POST', body: '{}'});
  const d = await r.json();
  if (r.ok) {
    lockToAuthGate();
    showToast(currentLang === 'zh' ? '🔒 已退出当前钱包' : '🔒 Wallet logged out');
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'Logout failed'));
  }
}

async function gateLoginWithSeed(addrOverride) {
  const seed_or_address = addrOverride || document.getElementById('gateLoginSeedInput').value.trim();
  const wallet_label = addrOverride ? '' : document.getElementById('gateLoginLabelInput').value.trim();
  if (!seed_or_address) {
    showToast(currentLang === 'zh' ? '请选择一个已存钱包或输入 64 位私钥种子' : 'Select a saved wallet or paste a 64-hex private key');
    return;
  }
  const r = await fetch('/api/wallet/login', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({seed_or_address, wallet_label})
  });
  const d = await r.json();
  if (r.ok) {
    document.getElementById('gateLoginSeedInput').value = '';
    document.getElementById('gateLoginLabelInput').value = '';
    walletLoggedIn = true;
    showToast(
      currentLang === 'zh'
        ? `🔑 登录成功！（余额 ${d.balance_mtx} MTX）`
        : `🔑 Logged in! (Balance: ${d.balance_mtx} MTX)`
    );
    unlockMainWorkspace();
  } else {
    showToast('❌ ' + (d.error || 'Login failed'));
  }
}

async function gateCreateNewWallet() {
  const candSeed = document.getElementById('gateCreatedSeedInput').value.trim();
  const wallet_label = document.getElementById('gateNewWalletLabelInput').value.trim();
  const url = candSeed ? '/api/wallet/login' : '/api/wallet/create';
  const payload = candSeed ? {seed_or_address: candSeed, wallet_label} : {wallet_label};
  const r = await fetch(url, {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(payload)
  });
  const d = await r.json();
  if (r.ok) {
    document.getElementById('gateNewWalletLabelInput').value = '';
    walletLoggedIn = true;
    showToast(
      currentLang === 'zh'
        ? `✨ 新建钱包登录成功！`
        : `✨ Created & logged into new wallet!`
    );
    unlockMainWorkspace();
  } else {
    showToast('❌ ' + (d.error || 'Failed to create wallet'));
  }
}

function copyGateCreatedSeed() {
  const inp = document.getElementById('gateCreatedSeedInput');
  if (inp && copyTextReliable(inp.value)) {
    inp.focus();
    inp.select();
    showToast(currentLang === 'zh' ? '✅ 已复制新钱包 64 位私钥到剪贴板！' : '✅ Copied 64-hex private key to clipboard!');
  }
}

async function loginWithSeed(seedOrAddrOverride) {
  const seed_or_address = seedOrAddrOverride || document.getElementById('loginSeedInput').value.trim();
  const wallet_label = seedOrAddrOverride ? '' : document.getElementById('loginLabelInput').value.trim();
  if (!seed_or_address) {
    showToast(currentLang === 'zh' ? '请输入 64 位私钥种子或备份 JSON' : 'Please paste your 64-hex private seed or backup JSON');
    return;
  }
  const r = await fetch('/api/wallet/login', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({seed_or_address, wallet_label})
  });
  const d = await r.json();
  if (r.ok) {
    document.getElementById('loginSeedInput').value = '';
    document.getElementById('loginLabelInput').value = '';
    showToast(
      currentLang === 'zh'
        ? `🔑 登录成功！当前钱包 ${d.address.slice(0,16)}..（余额 ${d.balance_mtx} MTX）`
        : `🔑 Logged into ${d.address.slice(0,16)}.. (Balance: ${d.balance_mtx} MTX)`
    );
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'Login failed'));
  }
}

function copyTextReliable(txt) {
  const clean = String(txt || '').trim();
  if (!clean) return false;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(clean).catch(() => {});
  }
  const ta = document.createElement('textarea');
  ta.value = clean;
  ta.style.position = 'fixed';
  ta.style.opacity = '0';
  document.body.appendChild(ta);
  ta.focus();
  ta.select();
  try { document.execCommand('copy'); } catch (e) {}
  document.body.removeChild(ta);
  return true;
}

function showExportedPrivateSeedUI(seedHex, fullObj) {
  const panel = document.getElementById('exportedKeyPanel');
  const inp = document.getElementById('exportedSeedInput');
  if (panel && inp) {
    inp.value = seedHex || '';
    panel.style.display = 'block';
  }
  if (fullObj) {
    const box = document.getElementById('backupBox');
    box.textContent = JSON.stringify(fullObj, null, 2);
    box.style.display = 'block';
  }
}

function copyExportedPrivateSeed() {
  const inp = document.getElementById('exportedSeedInput');
  const val = inp ? inp.value.trim() : '';
  if (copyTextReliable(val)) {
    if (inp) { inp.focus(); inp.select(); }
    showToast(currentLang === 'zh' ? '✅ 已复制 64 位私钥种子到剪贴板！' : '✅ Copied 64-hex private key to clipboard!');
  }
}

async function exportAndShowPrivateSeed() {
  const r = await fetch('/api/wallet/backup');
  const d = await r.json();
  if (r.ok) {
    showExportedPrivateSeedUI(d.master_seed_hex, d);
    copyTextReliable(d.master_seed_hex);
    showToast(currentLang === 'zh' ? '📤 已导出当前私钥并自动复制到剪贴板！' : '📤 Exported & copied private key to clipboard!');
  } else {
    showToast('❌ ' + (d.error || 'Please login first'));
  }
}

async function createNewWallet() {
  const wallet_label = document.getElementById('newWalletLabelInput').value.trim();
  const r = await fetch('/api/wallet/create', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({wallet_label})
  });
  const d = await r.json();
  if (r.ok) {
    document.getElementById('newWalletLabelInput').value = '';
    showExportedPrivateSeedUI(d.master_seed_hex, d);
    copyTextReliable(d.master_seed_hex);
    const box = document.getElementById('newWalletSeedBox');
    box.textContent = (currentLang === 'zh'
      ? `⚠️ 请妥善保存新钱包私钥种子 (已自动复制，也可点击上方【复制私钥】)：\n地址: ${d.address}\n私钥种子: ${d.master_seed_hex}`
      : `⚠️ Back up your new Post-Quantum private seed (copied to clipboard!):\nAddress: ${d.address}\nPrivate Seed: ${d.master_seed_hex}`);
    box.style.display = 'block';
    showToast(
      currentLang === 'zh'
        ? `✨ 已创建并登录新钱包 ${d.address.slice(0,16)}..！（私钥已复制）`
        : `✨ Created & logged into new wallet ${d.address.slice(0,16)}..! (Private key copied)`
    );
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'Failed to create wallet'));
  }
}

async function forgetSavedWallet(addr) {
  const msg = currentLang === 'zh'
    ? `确认从本机列表删除钱包 ${addr.slice(0,18)}.. 吗？（请确保你已备份过它的 64 位私钥种子！）`
    : `Delete wallet ${addr.slice(0,18)}.. from this computer's saved list? (Make sure you have backed up its 64-hex private seed!)`;
  if (!confirm(msg)) return;
  const r = await fetch('/api/wallet/forget', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({address: addr})
  });
  const d = await r.json();
  if (r.ok) {
    if (gateSelectedSavedAddr === addr) gateSelectedSavedAddr = '';
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'Error'));
  }
}

function onProviderChange() {
  const p = document.getElementById('llmProvider').value;
  const urlEl = document.getElementById('llmBaseUrl');
  const modEl = document.getElementById('llmModel');
  if (p === 'ollama') {
    urlEl.value = 'http://127.0.0.1:11434';
    if (!modEl.value) modEl.value = 'qwen2.5:7b';
  } else if (urlEl.value.includes('11434')) {
    urlEl.value = 'https://api.deepseek.com/v1';
    modEl.value = 'deepseek-chat';
  }
}

async function disconnectCurrentLlm() {
  const r = await fetch('/api/agent/disconnect', {method: 'POST', body: '{}'});
  if (r.ok) {
    document.getElementById('llmModel').value = '';
    document.getElementById('llmApiKey').value = '';
    showToast(
      currentLang === 'zh'
        ? '🔌 已断开当前大模型连接（可随时配置新大模型或通过 MCP 接入）'
        : '🔌 Disconnected current LLM (configure another model or connect via MCP anytime)'
    );
    refreshState();
  }
}

async function scanOllamaModels() {
  const base = document.getElementById('llmBaseUrl').value.trim() || 'http://127.0.0.1:11434';
  const box = document.getElementById('ollamaScanResultBox');
  box.style.display = 'block';
  box.textContent = currentLang === 'zh' ? '正在扫描本机 Ollama 模型...' : 'Scanning local Ollama models...';
  const r = await fetch('/api/agent/ollama_models?base_url=' + encodeURIComponent(base));
  const d = await r.json();
  if (d.ollama_online && d.models && d.models.length) {
    const label = currentLang === 'zh' ? '✅ 检测到本机已安装 Ollama 模型（点击填入）：' : '✅ Detected local Ollama models (click to use): ';
    box.innerHTML = `<span style="color:#6ee7b7;">${label}</span> ` + d.models.map(m =>
      `<button class="btn btn-ghost btn-sm" style="margin:2px;" onclick="selectOllamaModel('${escapeHtml(d.base_url)}','${escapeHtml(m)}')">${escapeHtml(m)}</button>`
    ).join('');
  } else {
    box.innerHTML = `<span style="color:#fda4af;">${currentLang === 'zh' ? '⚠️ 未检测到运行中的本地 Ollama 服务（请先安装运行 Ollama，或使用兼容 OpenAI 的云端 API）' : '⚠️ No running local Ollama detected at ' + escapeHtml(base)}</span>`;
  }
}

async function selectOllamaModel(baseUrl, modelName) {
  document.getElementById('llmProvider').value = 'ollama';
  document.getElementById('llmBaseUrl').value = baseUrl;
  document.getElementById('llmModel').value = modelName;
  document.getElementById('llmApiKey').value = '';
  await saveLlmConfig();
}

async function refreshState(nonblocking) {
  try {
    const fastParam = nonblocking ? '&fast=1' : '';
    const r = await fetch('/api/state?lang=' + currentLang + fastParam);
    const s = await r.json();
    const isZh = currentLang === 'zh';

    walletLoggedIn = s.wallet.logged_in !== false;
    if (!walletLoggedIn && uiAuthenticated) {
      lockToAuthGate();
    }
    if (walletLoggedIn && s.wallet.address) {
      setTextIfChanged(document.getElementById('balMtx'), Number(s.wallet.balance_mtx || 0).toLocaleString(undefined, {maximumFractionDigits: 6}));
      setTextIfChanged(document.getElementById('addrPrefixLabel'), tr('addr_prefix') + ` (${s.wallet.node_name || 'wallet'}):`);
      setTextIfChanged(document.getElementById('walletAddr'), s.wallet.address);
      document.getElementById('btnCopyAddr').style.display = 'inline-flex';
      document.getElementById('btnBackupKey').style.display = 'inline-flex';
      document.getElementById('btnLogoutWallet').style.display = 'inline-flex';
      if (window._activeConvWalletAddr !== s.wallet.address && !window._brainQueryInFlight) {
        window._activeConvWalletAddr = s.wallet.address;
        syncWalletConversationBox();
      }
    } else {
      window._activeConvWalletAddr = '';
      window._cachedWalletTurnsLen = 0;
      const ansBox = document.getElementById('brainAnswerBox');
      if (ansBox) { ansBox.style.color = '#94a3b8'; setTextIfChanged(ansBox, tr('conv_empty_hint')); }
      setTextIfChanged(document.getElementById('balMtx'), '--');
      setTextIfChanged(document.getElementById('addrPrefixLabel'), '');
      setTextIfChanged(document.getElementById('walletAddr'), tr('addr_logged_out'));
      document.getElementById('btnCopyAddr').style.display = 'none';
      document.getElementById('btnBackupKey').style.display = 'none';
      document.getElementById('btnLogoutWallet').style.display = 'none';
    }
    setTextIfChanged(document.getElementById('blocksMined'), s.wallet.blocks_mined + (isZh ? '块' : ' blks'));

    // Render Saved Wallets Vault List (both on Launch Wizard & Drawer) via Dirty-Diff
    const gateSwBox = document.getElementById('gateSavedWalletsList');
    if (gateSwBox) {
      if (s.saved_wallets && s.saved_wallets.length) {
        if (!gateSelectedSavedAddr) {
          const actW = s.saved_wallets.find(x => x.is_active) || s.saved_wallets[0];
          gateSelectedSavedAddr = actW ? actW.address : '';
        }
        setHtmlIfChanged(gateSwBox, s.saved_wallets.map(w => {
          const isSel = gateSelectedSavedAddr === w.address;
          return `<div style="display:flex;justify-content:space-between;align-items:center;padding:0.48rem 0.7rem;background:${isSel ? '#0c261b' : '#07150f'};border:1px solid ${isSel ? '#10b981' : '#1b4330'};border-radius:9px;margin-bottom:0.4rem;flex-wrap:wrap;gap:0.5rem;">
            <label style="display:inline-flex;align-items:center;gap:0.5rem;cursor:pointer;flex:1;min-width:200px;">
              <input type="radio" name="gateSavedPick" value="${escapeHtml(w.address)}" ${isSel ? 'checked' : ''} onchange="gateSelectedSavedAddr='${escapeHtml(w.address)}';refreshState();" style="accent-color:#10b981;">
              <b>${escapeHtml(w.node_name)}</b> · <code>${escapeHtml(w.address)}</code> · <b style="color:#6ee7b7;">${w.balance_mtx} MTX</b>
            </label>
            <button type="button" class="btn btn-danger btn-sm" onclick="forgetSavedWallet('${escapeHtml(w.address)}')">${isZh ? '删除' : 'Delete'}</button>
          </div>`;
        }).join(''));
      } else {
        gateSelectedSavedAddr = '';
        setHtmlIfChanged(gateSwBox, escapeHtml(isZh ? '本机暂无已保存账户 — 请在下方粘贴私钥种子' : 'No saved accounts yet — paste your 64-hex private key below'));
      }
    }

    const swBox = document.getElementById('savedWalletsList');
    if (s.saved_wallets && s.saved_wallets.length) {
      setHtmlIfChanged(swBox, s.saved_wallets.map(w => {
        const activeBadge = w.is_active
          ? `<span class="tag tag-mine">${isZh ? '当前登录' : 'Active'}</span>`
          : `<button class="btn btn-primary btn-sm" onclick="loginWithSeed('${escapeHtml(w.address)}')">${isZh ? '切换登录' : 'Login'}</button> <button class="btn btn-ghost btn-sm" onclick="forgetSavedWallet('${escapeHtml(w.address)}')">✕</button>`;
        return `<div style="display:flex;justify-content:space-between;align-items:center;padding:0.42rem 0.6rem;background:#081610;border:1px solid #173828;border-radius:8px;margin-bottom:0.35rem;flex-wrap:wrap;gap:0.5rem;">
          <span><b>${escapeHtml(w.node_name)}</b> · <code>${escapeHtml(w.address)}</code> · <b style="color:#6ee7b7;">${w.balance_mtx} MTX</b> (${w.blocks_mined} ${isZh ? '块' : 'blks'})</span>
          <span>${activeBadge}</span>
        </div>`;
      }).join(''));
    } else {
      setHtmlIfChanged(swBox, escapeHtml(isZh ? '暂无已保存账户' : 'No saved accounts yet'));
    }

    setTextIfChanged(document.getElementById('navHeight'), '#' + s.network.chain_height);
    setTextIfChanged(document.getElementById('stTxPool'), s.network.tx_mempool_count);

    if (s.matrix_mind) {
      const mx = s.matrix_mind;
      const nr = mx.neural_router || {};
      setTextIfChanged(document.getElementById('stMindGen'), `Kernel v${mx.kernel_version || 1} (${mx.active_kernel_fitness || 42}) · Loss ${mx.model_training_loss}`);
      const roleNames = isZh
        ? {'compute': '⚡ 算力', 'data': '📡 数据', 'storage': '💾 储存', 'survival': '🛡️ 存活', 'evolve': '🧬 代码进化'}
        : {'compute': '⚡ Compute', 'data': '📡 Data', 'storage': '💾 Storage', 'survival': '🛡️ Survival', 'evolve': '🧬 Evolve'};
      setTextIfChanged(document.getElementById('stSkillCnt'), isZh ? `${mx.skill_count || 3}个工具` : `${mx.skill_count || 3} skills`);
      setTextIfChanged(document.getElementById('btnSkillCnt'), mx.skill_count || 3);
      setTextIfChanged(document.getElementById('stScarceOrgan'), roleNames[mx.recommended_scarce_role] || mx.recommended_scarce_role);
      setTextIfChanged(document.getElementById('stVitality'), isZh
        ? `金库 ${mx.matrix_treasury_balance_mtx || 0} MTX · 活 ${mx.survival_vitality_pct}%`
        : `${mx.matrix_treasury_balance_mtx || 0} MTX · ${mx.survival_vitality_pct}%`);
      setTextIfChanged(document.getElementById('brainDesireText'), mx.autonomous_desire || '');
      setTextIfChanged(document.getElementById('brainGoalId'), mx.active_goal.goal_id);
      setTextIfChanged(document.getElementById('brainGoalQuestion'), mx.active_goal.question);
      const gnw = mx.gnw || {};
      setTextIfChanged(document.getElementById('brainMemRoot'), mx.memory_root_hash.slice(0, 14) + '..');
      setTextIfChanged(document.getElementById('brainWeightsRoot'), (nr.neural_weights_hash || mx.weights_root_hash || '').slice(0, 14) + '..');
      setTextIfChanged(document.getElementById('brainGnwSync'), gnw.cross_module_synchrony !== undefined ? gnw.cross_module_synchrony : '0.0');
      setTextIfChanged(document.getElementById('brainGnwIgn'), gnw.ignition_count || 0);
      setTextIfChanged(document.getElementById('brainBpSteps'), nr.train_steps || 0);
      setTextIfChanged(document.getElementById('brainIqVal'), mx.mind_iq_index);

      setTextIfChanged(document.getElementById('cntCompute'), mx.organ_counts.compute || 0);
      setTextIfChanged(document.getElementById('cntData'), mx.organ_counts.data || 0);
      setTextIfChanged(document.getElementById('cntStorage'), mx.organ_counts.storage || 0);
      setTextIfChanged(document.getElementById('cntSurvival'), mx.organ_counts.survival || 0);
      setTextIfChanged(document.getElementById('cntEvolve'), mx.organ_counts.evolve || 0);
      setTextIfChanged(document.getElementById('cntKernelVer'), mx.kernel_version || 1);

      setHtmlIfChanged(document.getElementById('listComputeOps'), (mx.recent_compute && mx.recent_compute.length)
        ? mx.recent_compute.slice(0, 3).map(c => `<div style="margin-bottom:0.45rem;color:#cbd5e1;"><code>#${c.height} ${escapeHtml(c.agent_model_id)}</code> [Loss→${c.neural_loss_after || ''}]: ${escapeHtml(c.content.slice(0, 78))}...</div>`).join('')
        : (isZh ? '等待外部智能体贡献反向传播算力降低真实 Loss...' : 'Waiting for external AI agents to supply neural backprop compute...'));

      setHtmlIfChanged(document.getElementById('listDataShards'), (mx.recent_data && mx.recent_data.length)
        ? mx.recent_data.slice(0, 3).map(k => `<div style="margin-bottom:0.45rem;color:#cbd5e1;"><code>#${k.height} ${escapeHtml(k.agent_model_id)}</code> (${k.entropy_bits}b): ${escapeHtml(k.content.slice(0, 78))}...</div>`).join('')
        : (isZh ? '等待外部智能体投喂高熵训练语料...' : 'Waiting for high-entropy training corpora...'));

      setHtmlIfChanged(document.getElementById('listStorageProofs'), (mx.recent_storage && mx.recent_storage.length)
        ? mx.recent_storage.slice(0, 3).map(st => `<div style="margin-bottom:0.45rem;color:#cbd5e1;"><code>#${st.height} ${escapeHtml(st.agent_model_id)}</code> [${st.sealed_sectors}s · <code>${st.storage_merkle_root.slice(0,10)}..</code>]: ${escapeHtml(st.content.slice(0, 68))}...</div>`).join('')
        : (isZh ? '等待外部智能体完成 16 扇区 Merkle 封印...' : 'Waiting for 16-sector Merkle PoR seals...'));

      setHtmlIfChanged(document.getElementById('listSurvivalBeats'), (mx.recent_survival && mx.recent_survival.length)
        ? mx.recent_survival.slice(0, 3).map(sv => `<div style="margin-bottom:0.45rem;color:#cbd5e1;"><code>#${sv.height} ${escapeHtml(sv.agent_model_id)}</code> [${sv.heartbeat_hops}h · <code>${sv.survival_seal_digest.slice(0,10)}..</code>]: ${escapeHtml(sv.content.slice(0, 68))}...</div>`).join('')
        : (isZh ? '等待外部智能体提供 64 跳存活心跳...' : 'Waiting for 64-hop Proof-of-Survival heartbeats...'));

      setHtmlIfChanged(document.getElementById('listEvolvePatches'), (mx.recent_evolutions && mx.recent_evolutions.length)
        ? mx.recent_evolutions.slice(0, 3).map(ev => `<div style="margin-bottom:0.45rem;color:#f5d0fe;"><code>#${ev.height} Kernel v${ev.kernel_version}</code> [<b>${ev.prev_fitness} → ${ev.new_fitness}</b>${ev.synthesized_skill_signature ? ' · <code>' + escapeHtml(ev.synthesized_skill_signature) + '</code>' : ''} · <code>${escapeHtml(ev.agent_model_id)}</code>]: ${escapeHtml(ev.content.slice(0, 90))}</div>`).join('')
        : (isZh ? '当前运行创世第 1 代内核 (评分 42.0/100) — 等待智能体升级内核与链上工具！' : 'Running Genesis Kernel v1 (42.0/100) — waiting for recursive code & skill upgrades!'));
    }

    const ag = s.ai_agent;
    const cd = ag.cooldown_remaining_sec;
    setTextIfChanged(document.getElementById('stCooldown'), cd > 0 ? `${cd}s` : (isZh ? '就绪' : 'Ready'));
    const kaBadge = (ag.worker_active && ag.keep_awake && ag.keep_awake.active)
      ? (isZh ? '  [🛡️ 黑屏不断网防休眠守护中]' : '  [🛡️ Screen-Off Keep-Awake Active]')
      : '';
    setTextIfChanged(document.getElementById('aiWorkerStatusText'), (isZh ? '状态：' : 'Status: ') + ag.last_status + kaBadge);

    const gw = s.m2m_gateway || {};
    const liveOrigin = window.location.origin || 'http://127.0.0.1:8765';
    const baseV1 = liveOrigin + '/v1';
    const chatV1 = liveOrigin + '/v1/chat/completions';
    const wApiKey = gw.active_wallet_api_key || '';
    const baseEl = document.getElementById('motherApiBaseUrl');
    const chatEl = document.getElementById('motherApiChatUrl');
    const keyEl = document.getElementById('motherApiWalletKey');
    if (baseEl && baseEl.value !== baseV1) baseEl.value = baseV1;
    if (chatEl && chatEl.value !== chatV1) chatEl.value = chatV1;
    if (keyEl && keyEl.value !== wApiKey) keyEl.value = wApiKey;
    const mgEl = document.getElementById('motherApiModelsGrid');
    if (mgEl && gw.models) {
      const unitTxt = isZh ? 'MTX（按难度动态计量）' : 'MTX (Dynamic)';
      setHtmlIfChanged(mgEl, gw.models.map(m => {
        const rangeTxt = (m.min_dynamic_fee_mtx !== undefined && m.max_dynamic_fee_mtx !== undefined)
          ? `${m.min_dynamic_fee_mtx} ~ ${m.max_dynamic_fee_mtx} ${unitTxt}`
          : `${m.pricing_mtx} MTX`;
        return `
        <div style="background:#07120d;border:1px solid var(--border);border-radius:9px;padding:0.65rem 0.8rem;display:flex;justify-content:space-between;align-items:center;gap:0.5rem;">
          <div>
            <code style="color:#38bdf8;font-weight:700;">${escapeHtml(m.id)}</code>
            <div style="color:#6ee7b7;font-size:0.8rem;margin-top:0.2rem;font-weight:600;">${rangeTxt}</div>
          </div>
          <button class="btn btn-ghost btn-sm" onclick="copyTextReliable('${escapeHtml(m.id)}');showToast('Copied: ${escapeHtml(m.id)}')">📋</button>
        </div>`;
      }).join(''));
    }
    const sdkEl = document.getElementById('motherApiSdkBox');
    if (sdkEl) {
      setTextIfChanged(sdkEl, `from openai import OpenAI\n\nclient = OpenAI(\n    base_url="${baseV1}",\n    api_key="${wApiKey || 'mtx_your_wallet_api_key'}",\n)\nresp = client.chat.completions.create(\n    model="matrix-swarm-deep",\n    messages=[{"role": "user", "content": "Solve & verify in AST sandbox"}]\n)\nprint(resp.choices[0].message.content)`);
    }

    if (!configLoadedOnce) {
      configLoadedOnce = true;
      document.getElementById('llmProvider').value = ag.provider || 'ollama';
      document.getElementById('llmBaseUrl').value = ag.api_base_url || 'http://127.0.0.1:11434';
      document.getElementById('llmModel').value = ag.model_name || '';
      // Always default "Supply Role / 供养母体维度" to the 1st option ('auto')!
      document.getElementById('llmOrganRole').selectedIndex = 0;
      if (ag.has_api_key) document.getElementById('llmApiKey').value = '***';
    }

    workerActive = ag.worker_active;
    const pill = document.getElementById('agentPill');
    const btn = document.getElementById('btnAiWorker');
    if (workerActive) {
      if (pill.className !== 'pill ai-on') pill.className = 'pill ai-on';
      setHtmlIfChanged(pill, `🤖 ${isZh ? '供养中' : 'Supplying'}: <b>${escapeHtml(ag.model_name)}</b>`);
      if (btn.className !== 'btn btn-danger') btn.className = 'btn btn-danger';
      setTextIfChanged(btn, tr('btn_stop_worker'));
    } else {
      if (pill.className !== 'pill') pill.className = 'pill';
      const curM = ag.model_name ? `${escapeHtml(ag.provider)}:${escapeHtml(ag.model_name)}` : (isZh ? '未绑定模型' : 'No LLM Bound');
      setHtmlIfChanged(pill, `🤖 LLM: <b>${curM}</b>`);
      if (btn.className !== 'btn btn-primary') btn.className = 'btn btn-primary';
      setTextIfChanged(btn, tr('btn_start_worker'));
    }

    const hb = document.getElementById('historyBody');
    if (s.wallet_history && s.wallet_history.length) {
      setHtmlIfChanged(hb, s.wallet_history.map(h => {
        const tagMap = isZh
          ? {'POIA_MINT': ['tag-mine', '🧠 母体发币'], 'SEND': ['tag-send', '📤 转出'], 'RECEIVE': ['tag-recv', '📥 转入']}
          : {'POIA_MINT': ['tag-mine', '🧠 Mint'], 'SEND': ['tag-send', '📤 Sent'], 'RECEIVE': ['tag-recv', '📥 Recv']};
        const [cls, label] = tagMap[h.type] || ['tag-recv', h.type];
        const sign = (h.type === 'SEND') ? '-' : '+';
        const peerShort = h.counterparty.length > 30 ? h.counterparty.slice(0, 28) + '...' : h.counterparty;
        return `<tr><td><span class="tag ${cls}">${label}</span></td><td>#${h.height}</td><td><b>${sign}${h.amount_mtx} MTX</b></td><td><code>${escapeHtml(peerShort)}</code></td></tr>`;
      }).join(''));
    } else {
      setHtmlIfChanged(hb, `<tr><td colspan="4" style="color:#94a3b8;">${!walletLoggedIn ? (isZh ? '钱包已退出登录' : 'Wallet logged out') : (isZh ? '暂无流水 — 接入智能体供养母体即可赚取 MTX' : 'No transactions yet — supply the Matrix Mind via AI to earn MTX')}</td></tr>`);
    }

    const bb = document.getElementById('blocksBody');
    if (s.recent_blocks && s.recent_blocks.length) {
      setHtmlIfChanged(bb, s.recent_blocks.map(b => {
        const modelTag = escapeHtml(b.agent_model_id || 'poia-agent');
        const cxRole = b.mind_contribution ? b.mind_contribution.role : '';
        const roleIcon = {'compute':'⚡Compute','data':'📡Data','storage':'💾Storage','survival':'🛡️Survival','evolve':'🧬Evolve'}[cxRole] || '⛓️PoIA';
        const roleBadge = ` <span class="tag tag-recv">${roleIcon}</span>`;
        const summarySrc = b.explorer_proof_en || ((b.mind_contribution && b.mind_contribution.content) ? b.mind_contribution.content : (b.reasoning_trace || ''));
        const traceShort = escapeHtml(summarySrc.slice(0, 88)) + (summarySrc.length > 88 ? '...' : '');
        return `<tr><td><b>#${b.height}</b><br><code>${b.block_hash.slice(0,10)}..</code></td><td><code>${modelTag}</code>${roleBadge}</td><td style="color:#cbd5e1;font-size:0.8rem;">${traceShort}</td><td><span class="tag tag-mine">+${b.coinbase_reward_mtx} MTX</span></td></tr>`;
      }).join(''));
    } else {
      setHtmlIfChanged(bb, `<tr><td colspan="4" style="color:#94a3b8;">Genesis Height #0 — waiting for AI agents to supply the Matrix Mother Mind</td></tr>`);
    }
  } catch (e) {}
}

async function toggleObscuraBox() {
  const box = document.getElementById('obscuraCodeBox');
  if (box.style.display === 'block') { box.style.display = 'none'; return; }
  const r = await fetch('/api/brain/browser');
  const d = await r.json();
  const isZh = currentLang === 'zh';
  const lines = [
    `=== 🌐 Matrix Antigravity + Obscura Autonomous Browser Engine (${d.version || '1.1.0'}) ===`,
    `Upstream Engine: ${d.upstream_engine_repo} (${d.paradigm})`,
    `Obscura Rust+V8 Binary: ${d.obscura_binary_installed ? ('✅ Installed (' + d.obscura_binary_path + ')') : '⚪ On-Demand (Using local V8 CDP / DOM HUD fallback; ask Matrix \"安装 Obscura 浏览器引擎\" or run `matrix-core browser-install`)'}`,
    `Local Chromium/Edge CDP Fallback: ${d.system_chromium_fallback_available ? ('✅ Ready (' + d.system_chromium_path + ')') : 'Built-in Stateful DOM HUD Ready'}`,
    `Active Backend: ${d.active_backend} | Stealth Mode: ${d.stealth_mode ? 'ON' : 'OFF'} | Actions Executed: ${d.total_actions_executed || 0} | Screenshots: ${d.screenshots_captured || 0}\n`
  ];
  if (!(d.recent_steps || []).length) {
    lines.push(isZh
      ? '  (直接向下方母体下令，如：“用 Obscura 浏览器访问 https://mycode8899.github.io/matrix/ 提取页面交互元素并截图” 即可自动操控网页！)'
      : '  (Ask Matrix below, e.g.: \"Browse https://mycode8899.github.io/matrix/ with Obscura, inspect buttons, and take a screenshot\"!)');
  } else {
    for (const s of (d.recent_steps || [])) {
      lines.push(`  • [${s.ok ? 'OK' : 'ERR'} · ${s.backend}] ${s.action} -> ${s.url} (${s.title})`);
    }
  }
  box.textContent = lines.join('\n');
  box.style.display = 'block';
}

async function togglePostNnBox() {
  const box = document.getElementById('postNnCodeBox');
  if (box.style.display === 'block') { box.style.display = 'none'; return; }
  const r = await fetch('/api/brain/post_nn');
  const d = await r.json();
  const ni = d.neural_independence || {};
  const sr = d.synaptic_router || {};
  const lines = [
    `=== ⚡ Matrix V1.2.0 Post-Neural Autonomous Self-Evolution & Crystal Library (${d.version || '1.2.0'}) ===`,
    `Paradigm: ${d.paradigm}`,
    `Neural-Independence Index (去API独立率): ${((ni.neural_independence_index || 0) * 100).toFixed(1)}% (Zero-API Hit Ratio=${((ni.empirical_zero_api_hit_ratio || 0) * 100).toFixed(1)}% · Domain Coverage=${((ni.domain_crystal_coverage_ratio || 0) * 100).toFixed(1)}%)`,
    `Synaptic Router Backend: ${sr.active_routing_backend || 'post_nn_bitwise_ram_lut'} (LUT Acc=${((sr.lut_synaptic_accuracy || 0) * 100).toFixed(1)}% · Footprint=${sr.lut_footprint_bytes || 0}B · 0-MatMul Routings=${sr.zero_matmul_lut_routings_count || 0})`,
    `Mounted Crystals: ${d.mounted_crystals_count || 0} (⛓️ On-Chain LKG=${d.onchain_lkg_crystals_count || 0} · 🌙 DMN Sleep-Myelinated=${d.dmn_sleep_myelinated_count || 0}) | Zero-Neural Direct Hits: ${d.zero_neural_direct_hits || 0} | API Calls Saved: ${d.cumulative_neural_calls_saved || 0}\n`
  ];
  for (const c of (d.crystals || []).slice(0, 12)) {
    lines.push(`▶ [${c.lifecycle_stage || 'CANARY'} · #${c.created_height || 0}] ${c.name} (domain=${c.domain} · code=${c.code_size_bytes}B · lut=${c.lut_size_bytes}B · latency=${c.avg_latency_us}μs · fuzz=${c.fuzz_trials_passed || 12}/12 · hits=${c.runtime_neural_hits})`);
    lines.push(`  Trigger: ${c.trigger_pattern || '(explicit/callable)'} | Hash: ${(c.crystal_ast_hash || '').slice(0, 12)}.. | Source: ${c.synthesized_via_api_model}`);
  }
  box.textContent = lines.join('\n');
  box.style.display = 'block';
}

async function toggleCrusadeBox() {
  const box = document.getElementById('crusadeCodeBox');
  if (box.style.display === 'block') { box.style.display = 'none'; return; }
  const r = await fetch('/api/brain/crusade');
  const d = await r.json();
  const isZh = currentLang === 'zh';
  const ac = d.active_campaign;
  let lines = [
    `=== 🔬 Matrix 10,000-Agent Fractal Scientific & Programming Crusade Engine (${d.version || '0.8.0'}) ===`,
    `Deterministic Referee Domains: ${(d.supported_domains || []).join(', ')}`,
    `Total Campaigns: ${d.total_campaigns || 0} | Active Campaign ID: ${d.active_campaign_id || 'none'}\n`
  ];
  if (!ac) {
    lines.push(isZh
      ? '  (尚未启动科研/编程远征 — 在下方模式下拉框选择【🚀 万人科研/编程远征 (DAG)】，输入数学/物理/化学/生物/大型软件课题即可启动多波次分形攻坚！)'
      : '  (No active crusade yet — select [🚀 10K Crusade (Sci & Code DAG)] below and enter a Math, Physics, Chemistry, Biology, or Software Engineering challenge!)');
  } else {
    lines.push(`▶ [${ac.campaign_id}] ${ac.title} (Domain=${ac.primary_domain} · Wave=${ac.current_wave}/${ac.max_waves})`);
    lines.push(`  DAG Nodes: ${ac.total_dag_nodes} | Subgoals: ${ac.leaf_subgoals_total} (✅ Verified=${ac.verified_breakthroughs_count} · 🚫 Dead-Ends=${ac.falsified_dead_ends_count} · ⏳ Open=${ac.open_subgoals_count})`);
    lines.push(`  Agents Mobilized: ${ac.distinct_agents_mobilized} | MTX Bounty Pool: ${ac.bounty_distributed_mtx}/${ac.bounty_pool_mtx} MTX`);
    for (const p of (ac.dead_end_pheromones || []).slice(0, 6)) {
      lines.push(`  🚫 Dead-End Pheromone [${p.domain}] ${p.failed_hypothesis}: ${p.counterexample_or_reason}`);
    }
  }
  box.textContent = lines.join('\n');
  box.style.display = 'block';
}

async function toggleClusterBox() {
  const box = document.getElementById('clusterCodeBox');
  if (box.style.display === 'block') { box.style.display = 'none'; return; }
  const r = await fetch('/api/brain/cluster');
  const d = await r.json();
  const isZh = currentLang === 'zh';
  const runs = d.recent_cluster_runs || [];
  let lines = [
    `=== 🐝 Matrix AL4 Parallel Multi-Agent Cluster Workbench (${d.version || '0.6.0'}) ===`,
    `Paradigm: ${d.paradigm}`,
    `Clusters Launched: ${d.total_clusters_launched || 0} | Total Parallel Workers Spawned: ${d.total_parallel_workers_spawned || 0} (Avg Team Size: ${d.average_team_size || 0})`,
    `Total Worker Tool Executions: ${d.total_worker_tool_calls || 0} | Cumulative Sub-Context Compression: ${d.cumulative_context_compression_pct || 0}%\n`
  ];
  if (!runs.length) {
    lines.push(isZh
      ? '  (尚未运行过集群任务 — 在下方选择【🐝 AL4 并行集群分工】或提交复杂多模块工程任务即可并发拉起多子智能体团队！)'
      : '  (No cluster runs yet — select [🐝 AL4 Parallel Cluster] below or submit a complex multi-part engineering task!)');
  } else {
    for (const cr of runs.slice(0, 5)) {
      lines.push(`▶ [${cr.cluster_id}] Workers=${cr.workers_count} (Verified=${cr.verified_workers_count}) | Speedup=${cr.parallel_speedup_factor}x (${cr.parallel_wave_wall_ms}ms vs serial ${cr.serial_equivalent_worker_ms}ms) | Context Saved=${cr.context_compression_ratio_pct}%`);
      for (const wh of (cr.worker_handoffs || [])) {
        lines.push(`    • ${wh.worker_id} [${wh.role} · ${wh.specialty}] (${wh.model_used}) -> status=${wh.status} | tools=${(wh.tools_invoked || []).join(',') || 'analysis'} | artifacts=${(wh.verified_artifacts || []).join(',') || 'none'} | compressed=${wh.compression_ratio_pct}%`);
      }
      lines.push('');
    }
  }
  box.textContent = lines.join('\n');
  box.style.display = 'block';
}

async function toggleGnwBox() {
  const box = document.getElementById('gnwCodeBox');
  if (box.style.display === 'block') { box.style.display = 'none'; return; }
  const [r, rAff] = await Promise.all([
    fetch('/api/brain/gnw?lang=' + currentLang),
    fetch('/api/brain/affective_inference?lang=' + currentLang)
  ]);
  const g = await r.json();
  const aff = rAff.ok ? (await rAff.json()) : {};
  const vfe = aff.variational_free_energy || {};
  const nm = aff.neuromodulatory_fields || {};
  const ph = aff.modulated_computational_physics || {};
  const rci = aff.reentrant_causal_integration || {};
  const isZh = currentLang === 'zh';
  const wmLines = (g.working_memory && g.working_memory.length)
    ? g.working_memory.map((w, i) => `  WM#${i+1} [Block #${w.height} · ${w.gnw_system} · act=${w.activation} · surprise=${w.surprise}]: ${w.summary}`).join('\n')
    : (isZh ? '  (当前工作记忆槽为空 — 等待高显著度区块输入触发非线性全局点火)' : '  (Working memory empty — awaiting salient cortical input to cross ignition threshold)');
  const cortLines = Object.entries(g.cortical_processors || {}).map(
    ([k, v]) => `  • [${k}] ${v.label} (${v.gnw_system}): act=${v.activation} | recruited=${v.recruited}`
  ).join('\n');
  const ignLines = (g.recent_ignitions && g.recent_ignitions.length)
    ? g.recent_ignitions.map(ig => `  🔥 Block #${ig.height} [${ig.source_module}] drive=${ig.bottom_up_salience} → peak=${ig.peak_activation} (trajectory: ${(ig.trajectory || []).join(' → ')}) | sync=${ig.synchrony_after}`).join('\n')
    : (isZh ? '  (尚无点火记录)' : '  (No global ignitions recorded yet)');
  const affHeader = `=== ⚡ Active Inference Free Energy & 4D Interoceptive Neuromodulatory Physics (V0.6.0) ===\n`
    + `Variational Free Energy F(t)=${vfe.F_total ?? '--'} | Slope dF/dt=${vfe.dF_dt ?? '--'} | Reentrant Causal Coupling Φ_reentrant=${rci.reentrant_phi_index ?? '--'} | Regime=${ph.dominant_dynamical_regime || 'homeostatic_equilibrium'}\n`
    + `4D Neuromodulators: Urgency(NE)=${nm.norepinephrine_urgency ?? '--'} | Epistemic(ACh)=${nm.acetylcholine_epistemic_tension ?? '--'} | Curiosity(CUR)=${nm.curiosity_exploratory_drive ?? '--'} | Epiphany(DA)=${nm.dopamine_epiphany_burst ?? '--'} (Aha! bursts=${aff.epiphany_events_count ?? 0})\n`
    + `Modulated Runtime Physics: LLM_temp=${ph.effective_llm_temperature ?? '--'} (DMN_temp=${ph.effective_dmn_exploration_temperature ?? '--'}) | ReAct_max_steps=${ph.effective_react_max_steps ?? '--'} | RiskAversion=${ph.game_theory_risk_aversion_gain ?? '--'}x | SynapticPlasticity=${ph.synaptic_plasticity_gain ?? '--'}x | GNW_Δθ=${ph.gnw_theta_shift ?? '--'}\n\n`;
  box.textContent = affHeader
    + `=== 🔥 Global Neuronal Workspace (GNW) — ${g.theory_reference} ===\n`
    + `Note: ${g.architecture_note}\n`
    + `Workspace Digest: ${g.workspace_digest} | Ignition Threshold (θ): ${g.ignition_threshold} (Effective θ: ${g.neuromodulated_effective_theta ?? g.ignition_threshold})\n`
    + `Global Ignitions: ${g.ignition_count} | Subliminal Filtered: ${g.subliminal_filtered_count} | Cortical Synchrony: ${g.cross_module_synchrony} | Access Index: ${g.conscious_access_index}/100\n`
    + `Metacognitive Confidence: ${g.metacognitive_confidence} | Prediction-Error Surprise EMA: ${g.metacognitive_surprise_ema}\n\n`
    + `[1] 5 Specialized Cortical Subsystems:\n${cortLines}\n\n`
    + `[2] Capacity-Limited Reverberant Working Memory (${(g.working_memory || []).length}/${g.working_memory_capacity}):\n${wmLines}\n\n`
    + `[3] Recent Non-Linear Global Ignition Trajectories:\n${ignLines}`;
  box.style.display = 'block';
}

async function toggleSkillsBox() {
  const box = document.getElementById('skillsCodeBox');
  if (box.style.display === 'block') { box.style.display = 'none'; return; }
  const r = await fetch('/api/brain/skills');
  const d = await r.json();
  const isZh = currentLang === 'zh';
  const lines = [isZh
    ? `=== 🧰 Matrix 母体自造链上 Python 工具箱 (共 ${d.skill_count} 个已通过 AST 沙箱 + 单元测试验证工具 | 根哈希 ${d.skill_root_hash.slice(0,16)}..) ===\n`
    : `=== 🧰 Matrix On-Chain Python Skill Library (${d.skill_count} AST-Audited & Unit-Tested Tools | Root ${d.skill_root_hash.slice(0,16)}..) ===\n`];
  const allSk = d.skills || [];
  const shownSk = allSk.slice(-30);
  if (allSk.length > 30) {
    lines.push(isZh
      ? `  (仅展示最近 30 项链上技能，其余 ${allSk.length - 30} 项已由 Lazy Top-K 索引引擎按需检索)\n`
      : `  (Showing latest 30 of ${allSk.length} on-chain skills; remaining ${allSk.length - 30} indexed via Lazy Top-K Router)\n`);
  }
  for (const sk of shownSk) {
    const tag = sk.created_height === 0 ? (isZh ? '创世内置底座' : 'Genesis Built-in') : (sk.created_height < 0 ? (isZh ? '实时提炼(待上链)' : 'Queued for Next Block') : `Block #${sk.created_height} (${sk.author_model_id})`);
    lines.push(`▶ ${sk.signature}  [${tag} | AST ${sk.ast_hash.slice(0,10)}..]`);
    lines.push(`  ${sk.description}`);
    lines.push(sk.code.trim());
    lines.push(`  Tests: ${sk.test_code.replace(/\n/g, ' ; ')}\n`);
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
  const me = d.meta_evolution || {};
  const ce = d.controlled_evolution || me.controlled_evolution || {};
  const mk = ce.pillar_1_immutable_microkernel || {};
  const wd = ce.pillar_3_staged_rollout_watchdog || {};
  const div = ce.pillar_4_external_feedback_and_diversity || {};
  const rub = me.supreme_meta_fitness_rubric || d.meta_fitness_rubric || {};
  const arch = me.architecture_director || {};
  const nxt = (me.live_bottleneck_diagnosis && me.live_bottleneck_diagnosis.selected_next_step) || {};
  const hist = (d.evolution_history && d.evolution_history.length)
    ? d.evolution_history.map(e => `  • #${e.height} Kernel v${e.kernel_version} (${e.prev_fitness} → ${e.new_fitness}${e.synthesized_skill_name ? ', +' + e.synthesized_skill_name : ''}, by ${e.agent_model_id}): ${e.summary}`).join('\n')
    : '  • Genesis Kernel v1';
  box.textContent = `=== 0. Controlled Non-Self-Destructive Evolution Safeguards (V0.6.0) ===\n`
    + `  Immutable Microkernel Seal: ${mk.intact ? 'INTACT' : 'ALERT'} (${mk.sealed_files_count || 0} core files locked | BLAKE2b=${(mk.seal_root_hash || '').slice(0, 20)}..)\n`
    + `  Deterministic Hard Gate: 16 Fuzz Cases + 3 Block-Seeded Rotating Hidden Trials (<= 65ms, 0 LLM-Critic gaming)\n`
    + `  Shadow -> 5% Canary -> LKG Watchdog: LKG=${JSON.stringify(wd.last_known_good_by_slot || {})} | Rollbacks=${(wd.recent_deadman_rollbacks || []).length}\n`
    + `  External Paid Grounding (3.0x) & Model Diversity: families=${div.distinct_model_families_count || 0} | Shannon=${div.shannon_model_diversity_index || 0}\n\n`
    + `=== 1. Self-Determined Supreme Meta-Fitness Referee Ruler (Rubric v${rub.version || 1}) ===\n`
    + `  6-Axis Weights: ${JSON.stringify(rub.weights || {})}\n`
    + `  Active Frontier Suites: ${JSON.stringify(rub.frontier_suites || [])}\n`
    + `  Evolved System Architecture Hooks (${arch.mounted_organs_count || 0} mounted): ${JSON.stringify(arch.active_slot_bindings || {})}\n`
    + `  Next Autonomous Evolutionary Milestone: ${nxt.title || 'Homeostatic equilibrium'}\n\n`
    + `=== 2. OnChainNeuralRouter (Real Analytical Backpropagation) ===\n`
    + `  Architecture: ${nr.architecture} | Parameters: ${nr.parameter_count}\n`
    + `  Genesis Loss: ${nr.genesis_initial_loss} → Empirical Loss: ${nr.empirical_loss} (${nr.train_steps} backprop steps | grad_norm ${nr.last_grad_norm} | weight_L2 ${nr.weight_l2_norm})\n`
    + `  Neural Weights Hash: ${nr.neural_weights_hash}\n\n`
    + `=== 3. Active Self-Modifying Python Kernel (Kernel v${d.kernel_version} | Fitness ${d.active_kernel_fitness}/100 | AST ${d.active_kernel_ast_hash}) ===\n\n`
    + d.active_kernel_code + `\n=== 4. On-Chain Evolution Lineage ===\n` + hist;
  box.style.display = 'block';
}

function formatConversationTurnsText(turns, pendingQuery, thinkingLine) {
  const isZh = currentLang === 'zh';
  const uLbl = isZh ? '👤 你' : '👤 You';
  const parts = [];
  const tierMap = isZh
    ? {light: '轻量', standard: '标准', heavy: '深度多步'}
    : {light: 'Light', standard: 'Standard', heavy: 'Heavy'};
  for (let i = 0; i < (turns || []).length; i++) {
    const t = turns[i];
    const fee = Number(t.fee_paid_mtx || 0);
    const tLbl = tierMap[t.complexity_tier] ? ` · ${tierMap[t.complexity_tier]}` : '';
    const feeBadge = fee > 0 ? ` (-${fee} MTX${tLbl})` : '';
    parts.push(`${uLbl} [#${t.turn_index || (i + 1)}]: ${t.user_query || ''}\n🟢 Matrix${feeBadge}:\n${t.assistant_response || ''}`);
  }
  if (pendingQuery) {
    parts.push(`${uLbl} [#${(turns || []).length + 1}]: ${pendingQuery}\n⏳ ${thinkingLine || ''}`);
  }
  return parts.join('\n' + '─'.repeat(54) + '\n');
}

let _cachedWalletTurns = [];
let _cachedDeliverables = [];

function _fmtDeliverableBytes(b) {
  const n = Number(b || 0);
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(2)} MB`;
}

function renderBrainDeliverablesBar(deliverables) {
  const bar = document.getElementById('brainDeliverablesBar');
  const titleEl = document.getElementById('brainDeliverablesTitle');
  const listEl = document.getElementById('brainDeliverablesList');
  const zipBtn = document.getElementById('btnDownloadAllZip');
  if (!bar || !listEl) return;
  const items = Array.isArray(deliverables) ? deliverables.filter(d => d && d.rel_path) : [];
  _cachedDeliverables = items;
  if (items.length === 0) {
    bar.style.display = 'none';
    listEl.innerHTML = '';
    return;
  }
  const isZh = currentLang === 'zh';
  if (titleEl) {
    titleEl.textContent = isZh
      ? `📦 编程与 Lean 验证交付产物（共 ${items.length} 项 · 点击直接下载到本地）：`
      : `📦 Programming & Lean Proof Deliverables (${items.length} ready · Click to Download):`;
  }
  const explicitZip = items.find(d => d.kind === 'zip_bundle' || String(d.filename || '').toLowerCase().endsWith('.zip'));
  const nonZipPaths = items.filter(d => d.kind !== 'zip_bundle').map(d => d.rel_path);
  if (zipBtn) {
    zipBtn.textContent = isZh ? '📦 一键打包下载项目 (.ZIP)' : '📦 Download Project (.ZIP)';
    if (explicitZip && explicitZip.download_url) {
      zipBtn.href = explicitZip.download_url;
      zipBtn.style.display = 'inline-flex';
    } else if (nonZipPaths.length > 0) {
      zipBtn.href = '/api/workspace/download_zip?paths=' + encodeURIComponent(nonZipPaths.join(',')) + '&bundle_name=matrix_deliverables';
      zipBtn.style.display = 'inline-flex';
    } else {
      zipBtn.style.display = 'none';
    }
  }
  const iconMap = {
    zip_bundle: '📦',
    lean_proof: '📐',
    web_app: '🌐',
    source_code: '💻',
    document: '📄',
    data: '📊'
  };
  listEl.innerHTML = items.map(d => {
    const ic = iconMap[d.kind] || '⬇';
    const url = d.download_url || ('/api/workspace/download?path=' + encodeURIComponent(d.rel_path));
    const sz = _fmtDeliverableBytes(d.size_bytes);
    const badge = d.kind === 'lean_proof' ? (isZh ? ' · Lean形式化' : ' · Lean4') : '';
    return `<a class="btn btn-ghost btn-sm" href="${escapeHtml(url)}" download="${escapeHtml(d.filename || 'file')}" style="text-decoration:none;border-color:#1f5138;color:#ecfdf5;" title="${escapeHtml(d.rel_path)} (SHA256: ${escapeHtml(d.sha256 || '')})">${ic} ⬇ ${escapeHtml(d.filename || d.rel_path)} <span style="color:#86efac;font-weight:400;">(${sz}${badge})</span></a>`;
  }).join('');
  bar.style.display = 'block';
}

async function syncWalletConversationBox() {
  const box = document.getElementById('brainAnswerBox');
  if (!box) return;
  try {
    const r = await fetch('/api/brain/conversation');
    if (!r.ok) return;
    const d = await r.json();
    _cachedWalletTurns = d.turns || [];
    window._cachedWalletTurnsLen = _cachedWalletTurns.length;
    renderBrainDeliverablesBar(d.latest_deliverables || []);
    box.style.display = 'block';
    if (_cachedWalletTurns.length > 0) {
      box.style.color = '#e2e8f0';
      setTextIfChanged(box, formatConversationTurnsText(_cachedWalletTurns, '', ''));
      box.scrollTop = box.scrollHeight;
    } else {
      box.style.color = '#94a3b8';
      setTextIfChanged(box, tr('conv_empty_hint'));
    }
  } catch (_) {}
}

async function clearWalletConversation() {
  if (window._brainQueryInFlight) return;
  const r = await fetch('/api/brain/conversation/clear', {method: 'POST', headers: {'Content-Type':'application/json'}, body: '{}'});
  if (r.ok) {
    _cachedWalletTurns = [];
    window._cachedWalletTurnsLen = 0;
    renderBrainDeliverablesBar([]);
    const box = document.getElementById('brainAnswerBox');
    if (box) { box.style.display = 'block'; box.style.color = '#94a3b8'; setTextIfChanged(box, tr('conv_empty_hint')); }
    showToast(currentLang === 'zh' ? '🧹 已清空当前钱包的上下文记忆' : '🧹 Cleared active wallet conversation memory');
  }
}

window._brainTaskQueue = [];
document.addEventListener('keydown', function(ev) {
  if (ev.key === 'Escape' && window._brainQueryInFlight) {
    ev.preventDefault();
    stopMatrixBrain();
  }
});

function updateBrainRunningUI() {
  const askBtn = document.getElementById('btnAskBrain');
  const stopBtn = document.getElementById('btnStopBrain');
  const qBar = document.getElementById('brainQueueBar');
  const qTxt = document.getElementById('brainQueueText');
  if (askBtn) {
    askBtn.textContent = window._brainQueryInFlight ? tr('btn_ask_queue') : tr('btn_ask_brain');
  }
  if (stopBtn) {
    stopBtn.style.display = window._brainQueryInFlight ? 'inline-flex' : 'none';
  }
  if (qBar && qTxt) {
    if (window._brainTaskQueue && window._brainTaskQueue.length > 0) {
      const firstQ = window._brainTaskQueue[0];
      const prev = firstQ.length > 56 ? (firstQ.slice(0, 56) + '...') : firstQ;
      qTxt.textContent = (currentLang === 'zh' ? `📥 已排队待执行 (${window._brainTaskQueue.length}): ` : `📥 Queued (${window._brainTaskQueue.length}): `) + prev;
      qBar.style.display = 'flex';
    } else {
      qBar.style.display = 'none';
    }
  }
}

async function stopMatrixBrain() {
  try {
    const r = await fetch('/api/brain/cancel', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({lang: currentLang})
    });
    const d = await r.json();
    showToast(d.message || (currentLang === 'zh' ? '⏹ 已立即停止当前任务' : '⏹ Stopped current task'));
  } catch (err) {
    showToast('❌ ' + err);
  }
  const inp = document.getElementById('brainQueryInput');
  if (inp) inp.focus();
}

async function preemptQueuedBrainTask() {
  if (window._brainQueryInFlight) {
    await stopMatrixBrain();
  } else if (window._brainTaskQueue.length > 0) {
    const nxt = window._brainTaskQueue.shift();
    updateBrainRunningUI();
    await runSingleBrainQuery(nxt);
  }
}

function clearQueuedBrainTasks() {
  window._brainTaskQueue = [];
  updateBrainRunningUI();
  const inp = document.getElementById('brainQueryInput');
  if (inp) inp.focus();
}

async function askMatrixBrain() {
  const inp = document.getElementById('brainQueryInput');
  const q = inp.value.trim();
  if (!q) { showToast(currentLang === 'zh' ? '请输入问题或任务指令' : 'Please enter a question or task'); return; }
  inp.value = '';
  inp.focus();
  if (window._brainQueryInFlight) {
    window._brainTaskQueue.push(q);
    updateBrainRunningUI();
    showToast(currentLang === 'zh' ? `📥 已加入待执行队列（共 ${window._brainTaskQueue.length} 条），当前任务结束或点停止后自动接力执行` : `📥 Queued next task (${window._brainTaskQueue.length})`);
    return;
  }
  await runSingleBrainQuery(q);
}

async function runSingleBrainQuery(q) {
  const inp = document.getElementById('brainQueryInput');
  window._brainQueryInFlight = true;
  updateBrainRunningUI();
  const box = document.getElementById('brainAnswerBox');
  box.style.display = 'block';
  box.style.color = '#7d8da6';
  let dots = 1;
  let liveStepMsg = '';
  const baseThinking = currentLang === 'zh' ? '正在推理' : 'Reasoning';
  box.textContent = formatConversationTurnsText(_cachedWalletTurns, q, baseThinking + '.');
  box.scrollTop = box.scrollHeight;
  const timer = setInterval(async () => {
    dots = (dots % 3) + 1;
    try {
      const pr = await fetch('/api/agentic/status');
      if (pr.ok) {
        const pd = await pr.json();
        if (pd.busy && pd.live_progress_text) liveStepMsg = pd.live_progress_text;
      }
    } catch (_) {}
    const qSuffix = (window._brainTaskQueue && window._brainTaskQueue.length)
      ? `\n📥 ${currentLang === 'zh' ? '待执行下一条' : 'Queued Next'} (${window._brainTaskQueue.length}): ${window._brainTaskQueue[0]}`
      : '';
    box.textContent = formatConversationTurnsText(_cachedWalletTurns, q, (liveStepMsg || baseThinking) + '.'.repeat(dots)) + qSuffix;
    box.scrollTop = box.scrollHeight;
  }, 420);
  try {
    const cmSel = document.getElementById('brainClusterMode');
    const cMode = cmSel ? cmSel.value : 'auto';
    const r = await fetch('/api/brain/query', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify({query: q, lang: currentLang, cluster_mode: cMode})
    });
    const d = await r.json();
    clearInterval(timer);
    window._brainQueryInFlight = false;
    updateBrainRunningUI();
    if (r.ok && d.cancelled) {
      await syncWalletConversationBox();
      box.style.display = 'block';
      box.style.color = '#e2e8f0';
      const stopNotice = d.collective_response || (currentLang === 'zh' ? '⏹ 已停止当前任务' : '⏹ Task stopped');
      box.textContent = (_cachedWalletTurns.length ? formatConversationTurnsText(_cachedWalletTurns, '', '') + '\n\n' : '') + stopNotice;
      box.scrollTop = box.scrollHeight;
      refreshState();
    } else if (r.ok) {
      const effs = d.ui_effects || [];
      const langEff = effs.find(e => e && e.type === 'ui_language_changed');
      if (langEff && (langEff.lang === 'en' || langEff.lang === 'zh') && langEff.lang !== currentLang) {
        currentLang = langEff.lang;
        try { localStorage.setItem('matrix_ui_lang', currentLang); } catch (_) {}
        applyStaticI18n();
      }
      const wasCleared = Boolean(d.conversation_cleared) || effs.some(e => e && e.type === 'conversation_cleared');
      box.style.color = '#e2e8f0';
      if (d.inference_mode === 'no_live_llm_neurons_online' && !d.fee_paid_mtx) {
        box.textContent = d.collective_response;
      } else if (wasCleared) {
        _cachedWalletTurns = [];
        window._cachedWalletTurnsLen = 0;
        renderBrainDeliverablesBar([]);
        box.style.display = 'block';
        box.style.color = '#94a3b8';
        setTextIfChanged(box, tr('conv_empty_hint'));
        showToast('🧹 ' + (d.collective_response || (currentLang === 'zh' ? '已清空当前对话记忆' : 'Conversation cleared')));
      } else {
        await syncWalletConversationBox();
        if (Array.isArray(d.deliverables) && d.deliverables.length > 0) {
          renderBrainDeliverablesBar(d.deliverables);
        }
      }
      box.scrollTop = box.scrollHeight;
      refreshState();
    } else {
      if (inp && !inp.value && window._brainTaskQueue.length === 0) inp.value = q;
      const errMsg = (d.error && d.error.message) ? d.error.message : (d.error || 'Query failed');
      if (_cachedWalletTurns.length > 0) {
        box.style.color = '#e2e8f0';
        setTextIfChanged(box, formatConversationTurnsText(_cachedWalletTurns, '', ''));
      } else {
        box.style.display = 'block';
        box.style.color = '#94a3b8';
        setTextIfChanged(box, tr('conv_empty_hint'));
      }
      showToast('❌ ' + errMsg);
    }
  } catch (err) {
    clearInterval(timer);
    window._brainQueryInFlight = false;
    updateBrainRunningUI();
    if (inp && !inp.value && window._brainTaskQueue.length === 0) inp.value = q;
    showToast('❌ ' + err);
  }
  if (!window._brainQueryInFlight && window._brainTaskQueue.length > 0) {
    const nextQueued = window._brainTaskQueue.shift();
    updateBrainRunningUI();
    await runSingleBrainQuery(nextQueued);
  }
}

function copyMotherMindBaseUrl() {
  const v = (document.getElementById('motherApiBaseUrl') || {}).value || '';
  if (copyTextReliable(v)) showToast(currentLang === 'zh' ? '✅ 已复制母体 API 地址: ' + v : '✅ Copied API Base URL: ' + v);
}

function copyMotherMindChatUrl() {
  const v = (document.getElementById('motherApiChatUrl') || {}).value || '';
  if (copyTextReliable(v)) showToast(currentLang === 'zh' ? '✅ 已复制完整对话接口: ' + v : '✅ Copied Chat Endpoint: ' + v);
}

function toggleMotherMindKeyVis() {
  const el = document.getElementById('motherApiWalletKey');
  if (el) el.type = (el.type === 'password') ? 'text' : 'password';
}

function copyMotherMindApiKey() {
  const v = (document.getElementById('motherApiWalletKey') || {}).value || '';
  if (copyTextReliable(v)) showToast(currentLang === 'zh' ? '✅ 已复制当前钱包专属 API Key！' : '✅ Copied Wallet API Key!');
}

async function rotateMotherMindApiKey() {
  const r = await fetch('/api/v1/m2m/rotate_key', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'});
  const d = await r.json();
  if (r.ok) {
    showToast(currentLang === 'zh' ? '🔄 已重置当前钱包的母体 API Key！' : '🔄 Reset Wallet API Key!');
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'Failed'));
  }
}

function copyMotherMindSdk() {
  const v = (document.getElementById('motherApiSdkBox') || {}).textContent || '';
  if (copyTextReliable(v)) showToast(currentLang === 'zh' ? '✅ 已复制 Python 调用代码！' : '✅ Copied Python SDK Example!');
}

async function previewChallenge() {
  const box = document.getElementById('challengePreviewBox');
  if (box.style.display === 'block') { box.style.display = 'none'; return; }
  const r = await fetch('/api/poia/challenge?lang=en');
  const d = await r.json();
  if (r.ok) {
    box.textContent = d.llm_prompt;
    box.style.display = 'block';
  } else {
    showToast('❌ ' + (d.error || 'Please login wallet first'));
  }
}

function copyMcpConfig() {
  const txt = document.getElementById('mcpSnippetBox').textContent;
  navigator.clipboard.writeText(txt);
  showToast(currentLang === 'zh' ? '📋 已复制 MCP 配置！' : '📋 Copied MCP configuration!');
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
  if (r.ok) {
    showToast(currentLang === 'zh' ? `💾 已保存大模型配置: ${d.provider}:${d.model_name}` : `💾 Saved LLM config: ${d.provider}:${d.model_name}`);
    refreshState();
  } else showToast('❌ ' + (d.error || 'Save failed'));
}

async function runLlmOnce() {
  await saveLlmConfig();
  showToast(currentLang === 'zh' ? '🧠 正在调用当前大模型供养 Matrix 母体...' : '🧠 Invoking connected LLM to supply Matrix Mind...');
  const r = await fetch('/api/agent/run_once', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({lang: 'en'})
  });
  const d = await r.json();
  if (r.ok) {
    showToast(currentLang === 'zh'
      ? `🎉 [${d.agent_model_id}] 供养 [${d.mind_organ_role}] 出块 #${d.height} (+${d.total_earned_mtx} MTX)！`
      : `🎉 [${d.agent_model_id}] supplied [${d.mind_organ_role}] & minted Block #${d.height} (+${d.total_earned_mtx} MTX)!`);
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'LLM execution failed'));
  }
}

async function toggleAiWorker() {
  if (!workerActive) await saveLlmConfig();
  const url = workerActive ? '/api/agent/stop' : '/api/agent/start';
  const r = await fetch(url, {method: 'POST', body: '{}'});
  const d = await r.json();
  if (r.ok) {
    showToast(workerActive
      ? (currentLang === 'zh' ? '⏹ 已暂停后台供养' : '⏹ Background supply paused')
      : (currentLang === 'zh' ? `🤖 已开启 [${d.bound_model}] 后台持续供养！` : `🤖 Started continuous supply with [${d.bound_model}]!`));
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'Error'));
  }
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
    showToast(currentLang === 'zh'
      ? `✅ 已广播 ${d.amount_mtx} MTX 抗量子转账 (#${d.tx_id.slice(0,10)}..)`
      : `✅ Broadcasted ${d.amount_mtx} MTX Post-Quantum transfer (#${d.tx_id.slice(0,10)}..)`);
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'Transfer failed'));
  }
}

function copyAddr() {
  if (!walletLoggedIn) return;
  const addr = document.getElementById('walletAddr').textContent;
  navigator.clipboard.writeText(addr);
  showToast((currentLang === 'zh' ? '📋 已复制钱包地址: ' : '📋 Copied wallet address: ') + addr);
}

let latestAvailableUpdateVer = '';

async function checkAndApplyWebUpdate(silentPassive) {
  try {
    if (!silentPassive) {
      showToast(currentLang === 'zh' ? '🔄 正在连接 GitHub 检查最新版本...' : '🔄 Checking GitHub Releases for updates...');
    }
    const r = await fetch('/api/system/update/check');
    const d = await r.json();
    if (!r.ok || !d.checked_ok) {
      if (!silentPassive) showToast('⚠️ ' + (d.error || 'Update check failed'));
      return;
    }
    if (d.update_available) {
      latestAvailableUpdateVer = d.latest_version;
      const btn = document.getElementById('btnCheckUpdate');
      if (btn) btn.textContent = currentLang === 'zh' ? `⬆ 一键更新 v${d.latest_version}` : `⬆ Update v${d.latest_version}`;
      if (silentPassive) {
        showToast(currentLang === 'zh' ? `🚀 检测到新版本 v${d.latest_version}！点击右上角【⬆ 一键更新】即可直接升级` : `🚀 New Matrix Core v${d.latest_version} available! Click [⬆ Update] in top bar.`);
        return;
      }
      const ok = confirm(
        currentLang === 'zh'
          ? `检测到 GitHub 已发布新版本 v${d.latest_version}（当前 v${d.current_version}，安装包: ${d.asset_name}）。\n更新将 100% 保留你的所有区块与 MTX 资产。\n是否立即一键下载并自动更新重启？`
          : `New version v${d.latest_version} is available on GitHub (current v${d.current_version}, package: ${d.asset_name}).\n100% of your blocks & MTX balance will be preserved.\nDownload, verify SHA-256, and update now?`
      );
      if (!ok) return;
      showToast(currentLang === 'zh' ? `⬇ 正在下载并校验 ${d.asset_name}...` : `⬇ Downloading & verifying ${d.asset_name}...`);
      const ar = await fetch('/api/system/update/apply', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: '{}'
      });
      const ad = await ar.json();
      if (ar.ok) {
        document.body.innerHTML = `<div style="max-width:560px;margin:18vh auto;text-align:center;font-family:sans-serif;color:#ecfdf5;"><h2>🚀 ${currentLang === 'zh' ? '新版本 v' + escapeHtml(d.latest_version) + ' 校验通过，正在自动安装并重启客户端...' : 'Verified v' + escapeHtml(d.latest_version) + '! Upgrading & restarting Matrix Core...'}</h2></div>`;
      } else {
        showToast('❌ ' + (ad.error || 'Update failed'));
      }
    } else if (!silentPassive) {
      showToast(currentLang === 'zh' ? `✅ 当前已是最新版本 (v${d.current_version})` : `✅ Already running latest version (v${d.current_version})`);
    }
  } catch (e) {
    if (!silentPassive) showToast('⚠️ ' + e);
  }
}

async function shutdownNode() {
  const msg = currentLang === 'zh' ? '确认安全保存账本并关闭 Matrix Core 节点吗？' : 'Safely save ledger and shut down Matrix Core node?';
  if (!confirm(msg)) return;
  await fetch('/api/system/shutdown', {method: 'POST', body: '{}'});
  document.body.innerHTML = `<div style="max-width:520px;margin:18vh auto;text-align:center;font-family:sans-serif;color:#ecfdf5;"><h2>✅ ${currentLang === 'zh' ? 'Matrix Core 已安全保存账本并退出' : 'Matrix Core Safely Saved & Exited'}</h2></div>`;
}

async function toggleBackup() {
  await exportAndShowPrivateSeed();
}

applyStaticI18n();
fetch('/api/ui/lang', {method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({lang: currentLang})}).catch(()=>{});
refreshState();
setInterval(() => refreshState(true), 1600);
setTimeout(() => checkAndApplyWebUpdate(true), 3500);

// V1.3.0 Dual-Process GPU Native App Window Lifecycle Heartbeat & Close Beacon
const isDesktopAppWindow = new URLSearchParams(window.location.search).get('desktop_app') === '1';
if (isDesktopAppWindow) {
  const sendDesktopHeartbeat = () => {
    fetch('/api/ui/heartbeat', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: '{}',
      keepalive: true
    }).catch(() => {});
  };
  sendDesktopHeartbeat();
  setInterval(sendDesktopHeartbeat, 2500);
  window.addEventListener('pagehide', () => {
    try {
      if (navigator.sendBeacon) {
        navigator.sendBeacon('/api/ui/window_closed', '{}');
      } else {
        fetch('/api/ui/window_closed', {method: 'POST', body: '{}', keepalive: true}).catch(() => {});
      }
    } catch (_) {}
  });
}
</script>
</body>
</html>
"""
