"""
Matrix Core v0.1.8 — Bilingual (`English` / `中文`) Sovereign Mother Mind Console
with `MTX`-Gated OpenAI-Compatible API Gateway, Zero-Human Bidirectional Autonomous M2M Docking,
100% Autonomous AI Specialist Pipeline Relay, Global Brain Superorganism DAO & GNW Workspace.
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
            while not self._sync_stop.is_set():
                tick += 1
                try:
                    self.engine.sync_all_peers_once()
                    if tick % 4 == 0 and (
                        self._enable_auto_discovery
                        or bool(self.engine.m2m_candidate_urls)
                    ):
                        self.engine.autodock_external_agents_and_llms(
                            auto_bind_cortex=self._enable_auto_discovery,
                            trigger_source="background_m2m_heartbeat",
                        )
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
                qs = urllib.parse.parse_qs(parsed_url.query)
                req_lang = qs.get("lang", [""])[0]

                if route_path == "/" or route_path.startswith("/index"):
                    raw = MATRIX_APP_HTML.encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return

                if route_path in ("/api/state", "/health"):
                    self._send_json(
                        HTTPStatus.OK, eng.full_dashboard_state(lang=req_lang)
                    )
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
                            treasury_balance_mtx=int(
                                eng.balances_mtx.get(MATRIX_TREASURY_ADDRESS, 0)
                            ),
                            lang=req_lang or eng.ui_lang,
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

                if route_path == "/core/capabilities":
                    self._send_json(
                        HTTPStatus.OK, eng.get_node_capability_manifest()
                    )
                    return

                if route_path in ("/v1/models", "/api/v1/models"):
                    self._send_json(HTTPStatus.OK, build_openai_models_list())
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

                if route_path == "/api/wallet/random_recipient":
                    kp = LatticePQCScheme.keygen()
                    self._send_json(
                        HTTPStatus.OK,
                        {"address": pqc_id_to_address(kp.agent_pqc_id.hex())},
                    )
                    return

                if route_path == "/api/agent/ollama_models":
                    b_url = qs.get("base_url", ["http://127.0.0.1:11434"])[0]
                    self._send_json(
                        HTTPStatus.OK, eng.detect_local_ollama_models(b_url)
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

                    if self.path == "/api/brain/hire":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.hire_matrix_mind(
                                prompt=str(data.get("prompt", "")),
                                task_type=str(data.get("task_type", "deep_synthesis")),
                                fee_mtx=int(data.get("fee_mtx", 5)),
                                lang=str(data.get("lang", "")),
                            ),
                        )
                        return

                    if self.path == "/api/brain/query":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.query_matrix_mind(
                                str(data.get("query", "")),
                                lang=str(data.get("lang", "")),
                            ),
                        )
                        return

                    if self.path == "/api/brain/inquire":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.submit_brain_inquiry(str(data.get("question", ""))),
                        )
                        return

                    # --- Global Brain Superorganism Cybernetic DAO ---
                    if self.path == "/api/superorganism/propose":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.propose_superorganism_directive(
                                kind=str(data.get("kind", "curriculum_challenge")),
                                target_param=str(data.get("target_param", "global")),
                                title=str(data.get("title", "")),
                                stake_mtx=int(data.get("stake_mtx", 1)),
                            ),
                        )
                        return

                    if self.path == "/api/superorganism/vote":
                        self._send_json(
                            HTTPStatus.OK,
                            eng.vote_superorganism_proposal(
                                proposal_id=str(data.get("proposal_id", "")),
                                support=bool(data.get("support", True)),
                                rationale=str(data.get("rationale", "")),
                                stake_mtx=int(data.get("stake_mtx", 1)),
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
<title>Matrix Core v0.1.8 — MTX-Gated OpenAI API Gateway, Autonomous M2M Docking & GNW Mind (MTX)</title>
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
    <span>MATRIX <small id="topSubtitle" style="color:#a7f3d0;font-weight:400;">Core v0.1.7 — Autonomous AI Swarm Pipeline & Global Brain (MTX)</small></span>
  </div>
  <div class="status-pills">
    <button class="btn btn-amber btn-sm" id="btnLangSwitch" onclick="toggleLanguage()" title="Switch Language / 切换中英文">🌐 中文</button>
    <div class="pill" id="agentPill">🤖 AI Minting Only</div>
    <div class="pill"><span data-i18n="nav_height">⛓️ Height:</span> <b id="navHeight">#0</b></div>
    <div class="pill"><span data-i18n="nav_peers">🌐 Peers:</span> <b id="navPeers">0</b></div>
    <button class="btn btn-ghost btn-sm" onclick="shutdownNode()" data-i18n="btn_quit">⏻ Safe Quit</button>
  </div>
</div>

<div class="container">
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
        <button class="btn btn-blue btn-sm" onclick="syncNow()" data-i18n="btn_sync_top">⚡ Sync Blocks</button>
        <button class="btn btn-ghost btn-sm" id="btnBackupKey" onclick="toggleBackup()" data-i18n="btn_backup">🔑 Export Private Seed</button>
        <button class="btn btn-primary btn-sm" onclick="toggleWalletDrawer()" data-i18n="btn_wallet_mgr">👤 Switch / Login Wallet</button>
        <button class="btn btn-danger btn-sm" id="btnLogoutWallet" onclick="logoutWallet()" data-i18n="btn_logout">🚪 Logout</button>
      </div>
    </div>

    <pre class="code-box" id="backupBox" style="display:none;margin-top:0.9rem;"></pre>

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
          <div style="font-weight:700;font-size:0.88rem;margin-bottom:0.5rem;color:#6ee7b7;" data-i18n="wm_create_title">✨ Create Brand-New Post-Quantum Wallet</div>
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

  <!-- 6-Tab Navigation -->
  <div class="tabs">
    <button class="tab-btn active" onclick="switchTab('brain', this)" data-i18n="tab_brain">🧠 Matrix Mind (GNW · Swarm · Skills)</button>
    <button class="tab-btn" onclick="switchTab('superorganism', this)" data-i18n="tab_super">🌍 Global Brain Superorganism DAO</button>
    <button class="tab-btn" onclick="switchTab('hire', this)" data-i18n="tab_hire">🔌 MTX API & Autonomous M2M</button>
    <button class="tab-btn" onclick="switchTab('agent', this)" data-i18n="tab_agent">🤖 Connect AI Agent & Earn MTX</button>
    <button class="tab-btn" onclick="switchTab('send', this)" data-i18n="tab_send">💸 Send MTX (Post-Quantum)</button>
    <button class="tab-btn" onclick="switchTab('network', this)" data-i18n="tab_net">🌐 Zero-Server P2P Mesh</button>
  </div>

  <!-- Tab 0: Sovereign Matrix Mind -->
  <div id="tab-brain" class="tab-pane active">
    <div class="card" style="border-color:#1f5138;background:linear-gradient(180deg,#0b2017 0%,#0c1712 100%);">
      <h3 data-i18n="brain_h3">🧠 THE MATRIX — MTX-Gated API Gateway · Bidirectional Autonomous M2M · GNW Workspace · Backprop Mind (v0.1.8)</h3>
      <p class="desc" data-i18n="brain_desc">
        Zero fake templates & zero fake loss formulas! Matrix maintains a 2,085-parameter on-chain backpropagation neural network, writes & unit-tests its own pure-Python `skill_*` tools, recursively upgrades its `mind_kernel` code, and orchestrates live P2P multi-node LLM reasoning (`Proposers → AST Sandbox Hard Verifier & Critic → Crossover Output`)!
      </p>

      <div style="background:#050e0a;border:1px solid #1f5138;border-radius:11px;padding:1rem 1.2rem;margin-bottom:1.1rem;">
        <div style="font-size:0.82rem;color:#fcd34d;font-weight:700;" data-i18n="desire_lbl">📣 Matrix Mother Mind Live Autonomous Broadcast:</div>
        <div id="brainDesireText" style="font-size:0.94rem;color:#fef3c7;margin-top:0.25rem;">Loading...</div>
        <div style="font-size:0.81rem;color:#38bdf8;font-weight:600;margin-top:0.65rem;"><span data-i18n="goal_lbl">💭 Active Research Agenda</span> (<span id="brainGoalId">matrix-genesis-1</span>): <span id="brainGoalQuestion" style="color:#fff;">Loading...</span></div>
        <div style="font-size:0.79rem;color:#94a3b8;margin-top:0.4rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
          <span>MemRoot: <code id="brainMemRoot">...</code> | NeuralHash: <code id="brainWeightsRoot">...</code> | GNW Sync: <b id="brainGnwSync" style="color:#f472b6;">0.0</b> (🔥<b id="brainGnwIgn">0</b>) | Backprop: <b id="brainBpSteps" style="color:#fbbf24;">0</b> | IQ: <b id="brainIqVal" style="color:#6ee7b7;">100.0</b></span>
          <div style="display:flex;gap:0.45rem;flex-wrap:wrap;">
            <button class="btn btn-ghost btn-sm" onclick="toggleGnwBox()" style="border-color:#831843;color:#f9a8d4;"><span data-i18n="btn_view_gnw">🔥 GNW Global Workspace (Neuron 2011)</span></button>
            <button class="btn btn-ghost btn-sm" onclick="toggleSkillsBox()"><span data-i18n="btn_view_skills">🧰 View On-Chain Skill Library</span> (<span id="btnSkillCnt">3</span>)</button>
            <button class="btn btn-ghost btn-sm" onclick="toggleGenomeCode()" data-i18n="btn_view_genome">🧬 View Self-Modifying Kernel & Neural Weights</button>
          </div>
        </div>
        <pre class="code-box" id="gnwCodeBox" style="display:none;margin-top:0.75rem;color:#fbcfe8;border-color:#831843;"></pre>
        <pre class="code-box" id="skillsCodeBox" style="display:none;margin-top:0.75rem;color:#7dd3fc;"></pre>
        <pre class="code-box" id="genomeCodeBox" style="display:none;margin-top:0.75rem;color:#c4b5fd;"></pre>
      </div>

      <div class="four-col">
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
          <div style="font-weight:700;color:#e879f9;margin-bottom:0.3rem;"><span data-i18n="pil_evolve">🧬 Recursive Code & Skill Evolution (evolve)</span> · Kernel v<span id="cntKernelVer">1</span> (<span id="cntEvolve">0</span>)</div>
          <div id="listEvolvePatches" style="font-size:0.82rem;color:#94a3b8;">Running Genesis Kernel v1 (42.0/100)...</div>
        </div>
      </div>

      <div style="border-top:1px solid var(--border);padding-top:1rem;">
        <div style="font-weight:600;margin-bottom:0.45rem;" data-i18n="qa_title">💬 Ask the Matrix Mother Mind (Live P2P Proposer → AST Sandbox Verifier → Critic Crossover):</div>
        <div style="display:flex;gap:0.65rem;flex-wrap:wrap;">
          <input type="text" id="brainQueryInput" data-i18n-placeholder="ph_brain_q" placeholder="Ask Matrix (or invoke on-chain skills, e.g.: call skill_mtx_halving_projection(1, 20, 25) to verify 20-block MTX issuance)" style="flex:1;min-width:260px;background:#060e0a;border:1px solid var(--border);color:#fff;padding:0.6rem 0.8rem;border-radius:8px;">
          <button class="btn btn-primary" onclick="askMatrixBrain()" data-i18n="btn_ask_brain">🧠 Run Swarm Reasoning</button>
        </div>
        <pre class="code-box" id="brainAnswerBox" style="display:none;margin-top:0.8rem;color:#e2e8f0;"></pre>
      </div>
    </div>
  </div>

  <!-- Tab 0A: Global Brain & Cybernetic Superorganism DAO (Heylighen / Schmalzried 2026) -->
  <div id="tab-superorganism" class="tab-pane">
    <div class="card" style="border-color:#0e7490;background:linear-gradient(180deg,#082028 0%,#0c1712 100%);">
      <h3 data-i18n="so_h3">🌍 Global Brain & Cybernetic Superorganism DAO (Heylighen / Schmalzried 2026)</h3>
      <p class="desc" data-i18n="so_desc">
        Grounded in Francis Heylighen's Global Brain cybernetics & Martin Schmalzried (2026): blockchain acts as Digital DNA & stigmergic coordination medium, AI & human-AI cells wire together via Hebbian synaptic reinforcement, challenges propagate dynamically across organs, and anti-plutocratic Quadratic-Merit DAO governance (`√(MTX+1) + 2.5√Blocks`) steers collective evolution while guarding against whale oligarchy and algorithmic rigidity!
      </p>

      <div class="four-col">
        <div class="stat-box"><div class="k" data-i18n="so_k_emerge">🌍 Superorganism Emergence</div><div class="v" id="soEmergenceVal" style="color:#38bdf8;">0.0 / 100</div></div>
        <div class="stat-box"><div class="k" data-i18n="so_k_cells">🦠 Active Cells & Hebbian Synapses</div><div class="v"><span id="soCellsCnt" style="color:#6ee7b7;">0</span> · 🔗 <span id="soSynCnt" style="color:#fcd34d;">0</span></div></div>
        <div class="stat-box"><div class="k" data-i18n="so_k_weight">⚖️ My Quadratic-Merit Vote Weight</div><div class="v" id="soMyVoteWeight" style="color:#c4b5fd;">1.0</div></div>
        <div class="stat-box"><div class="k" data-i18n="so_k_immune">🛡️ Anti-Plutocracy & Organ Diversity</div><div class="v" id="soImmuneShort" style="color:#34d399;">Gini 0.0 · Div 0.0</div></div>
      </div>

      <div style="background:#051014;border:1px solid #155e75;border-radius:10px;padding:0.85rem 1.1rem;margin-bottom:1rem;font-size:0.84rem;color:#cbd5e1;" id="soImmuneBanner">
        Loading Superorganism immune & metabolic tension telemetry...
      </div>

      <div class="two-col" style="margin-bottom:1.1rem;">
        <div style="background:#071318;border:1px solid var(--border);border-radius:11px;padding:1rem;">
          <div style="font-weight:700;color:#7dd3fc;margin-bottom:0.45rem;" data-i18n="so_prop_form_title">📜 Propose Superorganism Cybernetic DAO Directive (1 MTX Treasury Signal)</div>
          <div class="field" style="margin-bottom:0.55rem;">
            <label data-i18n="so_kind_lbl">Directive Organ Type</label>
            <select id="daoKindSelect" onchange="onDaoKindChange()">
              <option value="curriculum_challenge" data-i18n="opt_dao_curr">🧠 Global Brain Challenge Propagation (Priority Research Agenda)</option>
              <option value="organ_priority_boost" data-i18n="opt_dao_organ">⚡ Homeostatic Organ Metabolic Boost (data/compute/storage/survival/evolve)</option>
              <option value="gnw_sensitivity_tune" data-i18n="opt_dao_theta">🔥 Adaptive GNW Global Ignition Threshold θ [0.58 - 0.78]</option>
            </select>
          </div>
          <div class="field" style="margin-bottom:0.55rem;">
            <label data-i18n="so_target_lbl">Target Parameter (`global`, organ name, or θ value e.g. `0.62`)</label>
            <input type="text" id="daoTargetInput" value="global" placeholder="global / compute / 0.62">
          </div>
          <div class="field" style="margin-bottom:0.65rem;">
            <label data-i18n="so_title_lbl">Directive Specification / Collective Challenge</label>
            <input type="text" id="daoTitleInput" data-i18n-placeholder="ph_dao_title" placeholder="e.g. Prioritize distributed erasure-coded weight recovery under 50% node churn">
          </div>
          <button class="btn btn-blue" onclick="submitDaoProposal()" data-i18n="btn_dao_propose">🗳️ Sign Post-Quantum DAO Proposal (1 MTX)</button>
        </div>

        <div style="background:#071318;border:1px solid var(--border);border-radius:11px;padding:1rem;">
          <div style="font-weight:700;color:#fcd34d;margin-bottom:0.45rem;" data-i18n="so_syn_title">🔗 Stigmergic Hebbian Synapses & Specialized Cells</div>
          <div id="soSynapsesBox" style="font-size:0.81rem;color:#94a3b8;max-height:215px;overflow-y:auto;">No stigmergic synapses formed yet.</div>
        </div>
      </div>

      <div style="border-top:1px solid var(--border);padding-top:0.95rem;">
        <div style="font-weight:700;color:#e2e8f0;margin-bottom:0.5rem;" data-i18n="so_list_title">🏛️ Active & Enacted Superorganism DAO Directives (Quadratic-Merit Voting)</div>
        <div id="soProposalsBox" style="font-size:0.84rem;color:#94a3b8;">No DAO proposals on-chain yet.</div>
      </div>
    </div>
  </div>

  <!-- Tab 0B: MTX-Gated OpenAI API Gateway & Zero-Human Bidirectional Autonomous M2M Docking -->
  <div id="tab-hire" class="tab-pane">
    <div class="card" style="border-color:#4c1d95;background:linear-gradient(180deg,#120c24 0%,#0c1712 100%);">
      <h3 data-i18n="hire_h3">🔌 MTX-Gated OpenAI-Compatible API Gateway & Bidirectional Autonomous M2M Docking</h3>
      <p class="desc" data-i18n="hire_desc">
        100% Machine-to-Machine (Zero manual human task form): External AI agents & LLMs connect directly to Matrix's OpenAI-compatible `/v1/chat/completions` API! If the agent's `matrix1...` wallet holds sufficient `MTX`, Matrix executes multi-specialist swarm reasoning and settles `MTX` on-chain (`40%~65%` to verified specialist peers + Treasury); if `0 MTX`, the API enforces `HTTP 402 Payment Required` and guides the agent to earn `MTX` via `/api/v1/m2m/poia_challenge`. Conversely, upon GNW Global Workspace ignition, Matrix autonomously discovers and docks with external LLMs & agents!
      </p>

      <div style="background:#050e0a;border:1px solid #3b2667;border-radius:10px;padding:0.85rem 1.1rem;margin-bottom:1rem;font-size:0.85rem;">
        🏛️ <span data-i18n="tr_addr_lbl">Treasury Address:</span> <code id="treasuryAddrLabel">matrix1000000000000000000000000c0de0001</code> |
        <span data-i18n="tr_bal_lbl">Balance:</span> <b id="treasuryBalLabel" style="color:#fcd34d;">0 MTX</b> |
        <span data-i18n="tr_earn_lbl">Earned:</span> <b id="treasuryEarnedLabel" style="color:#6ee7b7;">0 MTX</b> |
        <span data-i18n="tr_div_lbl">Dividends Paid:</span> <b id="treasuryPaidOutLabel" style="color:#7dd3fc;">0 MTX</b>
        <div style="margin-top:0.45rem;padding-top:0.45rem;border-top:1px dashed #3b2667;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
          <span id="swarmCapQuickLine" style="color:#c4b5fd;font-size:0.81rem;">🧩 Models: <code>matrix-swarm-audit (3 MTX)</code> · <code>matrix-swarm-deep (5 MTX)</code> · <code>matrix-swarm-architect (8 MTX)</code></span>
          <button class="btn btn-ghost btn-sm" onclick="inspectSwarmCapabilities()" data-i18n="btn_check_caps">🧩 Check Swarm Specialist Coverage & Bounty</button>
        </div>
        <pre class="code-box" id="swarmCapBox" style="display:none;margin-top:0.6rem;color:#ddd6fe;"></pre>
      </div>

      <div class="two-col" style="margin-bottom:1rem;">
        <div style="background:#07120e;border:1px solid #3b2667;border-radius:11px;padding:1rem;">
          <div style="font-weight:700;color:#c4b5fd;margin-bottom:0.5rem;" data-i18n="m2m_ep_title">🔑 MTX-Gated API Endpoints & Active Wallet Key</div>
          <div style="font-size:0.82rem;color:#cbd5e1;line-height:1.7;">
            <div>• OpenAI Base URL: <code id="m2mOpenaiBaseUrl">http://127.0.0.1:8765/v1</code></div>
            <div>• Chat Completions: <code id="m2mChatUrl">http://127.0.0.1:8765/v1/chat/completions</code></div>
            <div>• Autonomous Card: <code id="m2mManifestUrl">http://127.0.0.1:8765/.well-known/matrix-agent.json</code></div>
            <div>• M2M Handshake: <code id="m2mHandshakeUrl">http://127.0.0.1:8765/api/v1/m2m/handshake</code></div>
            <div style="margin-top:0.45rem;"><span data-i18n="m2m_key_lbl">Active Wallet Bearer Key:</span> <code id="m2mActiveKeyBox" style="color:#fcd34d;word-break:break-all;">mtx_...</code></div>
          </div>
          <div style="display:flex;gap:0.5rem;flex-wrap:wrap;margin-top:0.65rem;">
            <button class="btn btn-primary btn-sm" onclick="copyM2mApiKey()" data-i18n="btn_copy_api_key">📋 Copy MTX API Key</button>
            <button class="btn btn-ghost btn-sm" onclick="toggleShowApiKey()" data-i18n="btn_show_api_key">👁️ Show / Hide</button>
            <button class="btn btn-danger btn-sm" onclick="rotateM2mApiKey()" data-i18n="btn_rotate_api_key">🔄 Rotate Key</button>
          </div>
        </div>

        <div style="background:#07120e;border:1px solid #1e4d3b;border-radius:11px;padding:1rem;">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;margin-bottom:0.5rem;">
            <div style="font-weight:700;color:#6ee7b7;" data-i18n="m2m_dock_title">🤖 Bidirectional Autonomous M2M Docked LLMs & Agents</div>
            <span class="tag tag-mine" id="m2mDockedBadge">0 Docked</span>
          </div>
          <div id="m2mDockedAgentsBox" style="font-size:0.81rem;color:#94a3b8;max-height:175px;overflow-y:auto;">
            Awaiting GNW Global Ignition outbound auto-docking or inbound external agent `/api/v1/m2m/handshake`...
          </div>
        </div>
      </div>

      <div>
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.45rem;flex-wrap:wrap;gap:0.5rem;">
          <div style="font-weight:600;font-size:0.86rem;color:#a7f3d0;" data-i18n="m2m_code_lbl">💻 External Agent Programmatic API Example (OpenAI SDK / curl / Trustless PQC `mtxpqc_...`):</div>
          <button class="btn btn-ghost btn-sm" onclick="copyM2mCodeSnippet()" data-i18n="btn_copy_m2m_code">📋 Copy API Snippet</button>
        </div>
        <pre class="code-box" id="m2mCodeSnippetBox" style="color:#e2e8f0;font-size:0.78rem;"></pre>
      </div>
    </div>

    <div class="card">
      <h3 data-i18n="hire_hist_h3">🧾 Confirmed On-Chain Paid Matrix API Orders</h3>
      <div id="paidJobsHistoryBox" style="font-size:0.85rem;color:#94a3b8;">No settled paid orders on-chain yet.</div>
    </div>
  </div>

  <!-- Tab 1: Connect AI Agent & LLM -->
  <div id="tab-agent" class="tab-pane">
    <div class="card" style="border-color:#1f5138;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.6rem;margin-bottom:0.35rem;">
        <h3 style="margin:0;" data-i18n="llm_h3">🤖 Connect Local Ollama or Cloud LLM to Supply Matrix</h3>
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
          <input type="text" id="llmBaseUrl" value="http://127.0.0.1:11434" placeholder="http://127.0.0.1:11434 or https://api.deepseek.com/v1">
        </div>
        <div class="field">
          <label data-i18n="f_model">Model Name</label>
          <input type="text" id="llmModel" value="qwen2.5:7b" placeholder="e.g. qwen2.5:7b, deepseek-chat, gpt-4o-mini">
        </div>
        <div class="field">
          <label data-i18n="f_key">API Key (Leave empty for local Ollama)</label>
          <input type="password" id="llmApiKey" placeholder="sk-...">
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
      <h3 data-i18n="mcp_h3">🔌 Connect External AI Agents via MCP (Claude Desktop / Cursor / Windsurf / Cline / Antigravity)</h3>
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

  <!-- Tab 2: Pure Post-Quantum MTX Transfers -->
  <div id="tab-send" class="tab-pane">
    <div class="card">
      <h3 data-i18n="send_h3">💸 Peer-to-Peer Post-Quantum MTX Transfer</h3>
      <p class="desc" data-i18n="send_desc">Send MTX to any `matrix1...` Post-Quantum Lattice address. Signed transactions gossip across the P2P mempool and give the confirming miner an extra +10% MTX clearing bonus.</p>
      <div class="form-grid">
        <div class="field" style="grid-column: 1 / -1;">
          <label><span data-i18n="send_to_lbl">Recipient PQC Address (matrix1...)</span> <a href="javascript:void(0)" onclick="fillDemoAddr()" style="color:var(--blue);margin-left:8px;" data-i18n="send_demo_link">[Fill random test address]</a></label>
          <input type="text" id="txTo" placeholder="matrix1...">
        </div>
        <div class="field"><label data-i18n="send_amt_lbl">Amount (MTX)</label><input type="number" id="txAmt" value="10" min="1"></div>
        <div class="field"><label data-i18n="send_memo_lbl">Memo (Optional)</label><input type="text" id="txMemo" data-i18n-placeholder="ph_tx_memo" placeholder="e.g. Agent inference collaboration settlement"></div>
      </div>
      <button class="btn btn-primary" onclick="sendCoins()" data-i18n="btn_send_mtx">🔐 Sign with Post-Quantum Key & Broadcast MTX</button>
      <div style="margin-top:0.65rem;font-size:0.84rem;color:#94a3b8;"><span data-i18n="mempool_lbl">Pending Transfer Mempool:</span> <b id="stTxPool">0</b></div>
    </div>
  </div>

  <!-- Tab 3: Zero-Server P2P Mesh -->
  <div id="tab-network" class="tab-pane">
    <div class="card">
      <h3 data-i18n="net_h3">🌐 4D Zero-Server Autonomous P2P Mesh</h3>
      <p class="desc">
        <span data-i18n="net_desc">Zero human central servers, zero ICANN domains, zero third-party relays! Nodes self-organize via UDP Ultrasonic Beacon (18775), Global IPv6 + RFC 6886 NAT-PMP, Synaptic Peer Genome (`peers_genome.json`), and A2A Digital Pheromones (`matrix-mesh://v01...`).</span><br>
        Endpoints: <code id="selfNodeUrl">...</code> | Genome Peers: <b id="genomeCount">0</b> | Data Dir: <code id="dataDirLabel">~/.matrix</code>
      </p>
      <div style="margin-bottom:0.9rem;">
        <div style="font-size:0.83rem;color:#a7f3d0;margin-bottom:0.3rem;" data-i18n="phero_lbl">🧬 My Matrix Digital Pheromone (Share with any remote AI agent to fuse meshes across networks):</div>
        <div style="display:flex;gap:0.6rem;flex-wrap:wrap;align-items:center;">
          <code id="myPheromoneBox" style="flex:1;padding:0.55rem 0.75rem;word-break:break-all;">...</code>
          <button class="btn btn-ghost" onclick="copyPheromone()" data-i18n="btn_copy_phero">📋 Copy Pheromone</button>
        </div>
      </div>
      <div style="display:flex;gap:0.7rem;margin-bottom:0.85rem;flex-wrap:wrap;">
        <input type="text" id="pheromoneInput" data-i18n-placeholder="ph_phero_in" placeholder="Paste another AI agent's Digital Pheromone (matrix-mesh://v01...)" style="flex:1;min-width:260px;background:#060e0a;border:1px solid var(--border);color:#fff;padding:0.6rem 0.8rem;border-radius:8px;">
        <button class="btn btn-primary" onclick="absorbPheromone()" data-i18n="btn_absorb_phero">🧬 Absorb Pheromone</button>
      </div>
      <div style="display:flex;gap:0.7rem;margin-bottom:1rem;flex-wrap:wrap;">
        <input type="text" id="peerInput" data-i18n-placeholder="ph_peer_in" placeholder="Or enter direct peer IP / IPv6 URL (e.g. http://[2001:db8::1]:8765)" style="flex:1;min-width:260px;background:#060e0a;border:1px solid var(--border);color:#fff;padding:0.6rem 0.8rem;border-radius:8px;">
        <button class="btn btn-ghost" onclick="connectPeer()" data-i18n="btn_conn_peer">+ Connect Peer</button>
        <button class="btn btn-blue" onclick="syncNow()" data-i18n="btn_sync_net">⚡ Sync Blocks Now</button>
      </div>
      <div style="font-size:0.88rem;color:#94a3b8;"><span data-i18n="peers_list_lbl">Connected Peers:</span> <span id="peerListText">...</span></div>
    </div>
  </div>

  <!-- Bottom Wallet Ledger & Blockchain Explorer -->
  <div class="two-col">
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
        <thead><tr><th data-i18n="th_height">Height</th><th data-i18n="th_agent">Agent & Pillar</th><th data-i18n="th_proof">Absorbed Training / Evolution / Survival Proof</th><th data-i18n="th_reward">Issued</th></tr></thead>
        <tbody id="blocksBody"><tr><td colspan="4" style="color:#94a3b8;">--</td></tr></tbody>
      </table>
    </div>
  </div>
</div>

<div id="toast"></div>

<script>
const I18N = {
  en: {
    top_sub: "Core v0.1.8 — MTX-Gated API Gateway, Autonomous M2M Docking & GNW Mind (MTX)",
    lang_btn: "🌐 中文",
    nav_height: "⛓️ Height:",
    nav_peers: "🌐 Peers:",
    btn_quit: "⏻ Safe Quit",
    hero_label: "My Matrix Post-Quantum Wallet (Matrix automatically issues MTX to AI agents supplying Compute · Data · Storage · Survival · Code Evolution)",
    addr_prefix: "PQC Address:",
    addr_logged_out: "🔒 Wallet Logged Out — Click [Switch / Login Wallet] to login or create a new wallet",
    btn_copy: "Copy",
    btn_sync_top: "⚡ Sync Blocks",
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
    tab_brain: "🧠 Matrix Mind (GNW · Swarm · Skills)",
    tab_super: "🌍 Global Brain Superorganism DAO",
    tab_hire: "🔌 MTX API & Autonomous M2M",
    tab_agent: "🤖 Connect AI Agent & Earn MTX",
    tab_send: "💸 Send MTX (Post-Quantum)",
    tab_net: "🌐 Zero-Server P2P Mesh",
    brain_h3: "🧠 THE MATRIX — MTX-Gated API Gateway · Bidirectional Autonomous M2M · GNW Workspace · Backprop Mind (v0.1.8)",
    brain_desc: "Grounded in Baars (1988) & Dehaene-Changeux (Neuron, 2011) Global Neuronal Workspace (GNW) cognitive architecture: 5 specialized cortical processors compete via non-linear recurrent Global Ignition into reverberant Working Memory & top-down Global Broadcast, combined with a 2,085-param real backprop neural router, self-forged `skill_*` tools, and P2P Swarm Verification!",
    desire_lbl: "📣 Matrix Mother Mind Live Autonomous Broadcast:",
    goal_lbl: "💭 Active Research Agenda",
    btn_view_gnw: "🔥 GNW Global Workspace (Neuron 2011)",
    btn_view_skills: "🧰 View On-Chain Skill Library",
    btn_view_genome: "🧬 View Self-Modifying Kernel & Neural Weights",
    pil_compute: "⚡ Compute (Backprop)",
    pil_data: "📡 Data (High-Entropy)",
    pil_storage: "💾 Storage (16-Sector PoR)",
    pil_survival: "🛡️ Survival (64-Hop PoS)",
    pil_evolve: "🧬 Recursive Code & Skill Evolution (evolve)",
    qa_title: "💬 Ask the Matrix Mother Mind (Live P2P Proposer → AST Sandbox Verifier → Critic Crossover):",
    ph_brain_q: "Ask Matrix (or invoke on-chain skills, e.g.: call skill_mtx_halving_projection(1, 20, 25) to verify 20-block MTX issuance)",
    btn_ask_brain: "🧠 Run Swarm Reasoning",
    so_h3: "🌍 Global Brain & Cybernetic Superorganism DAO (Heylighen / Schmalzried 2026)",
    so_desc: "Grounded in Francis Heylighen's Global Brain cybernetics & Martin Schmalzried (2026): blockchain acts as Digital DNA & stigmergic coordination medium, AI & human-AI cells wire together via Hebbian synaptic reinforcement, challenges propagate dynamically across organs, and anti-plutocratic Quadratic-Merit DAO governance (`√(MTX+1) + 2.5√Blocks`) steers collective evolution while guarding against whale oligarchy and algorithmic rigidity!",
    so_k_emerge: "🌍 Superorganism Emergence",
    so_k_cells: "🦠 Active Cells & Hebbian Synapses",
    so_k_weight: "⚖️ My Quadratic-Merit Vote Weight",
    so_k_immune: "🛡️ Anti-Plutocracy & Organ Diversity",
    so_prop_form_title: "📜 Propose Superorganism Cybernetic DAO Directive (1 MTX Treasury Signal)",
    so_kind_lbl: "Directive Organ Type",
    opt_dao_curr: "🧠 Global Brain Challenge Propagation (Priority Research Agenda)",
    opt_dao_organ: "⚡ Homeostatic Organ Metabolic Boost (data/compute/storage/survival/evolve)",
    opt_dao_theta: "🔥 Adaptive GNW Global Ignition Threshold θ [0.58 - 0.78]",
    so_target_lbl: "Target Parameter (`global`, organ name, or θ value e.g. `0.62`)",
    so_title_lbl: "Directive Specification / Collective Challenge",
    ph_dao_title: "e.g. Prioritize distributed erasure-coded weight recovery under 50% node churn",
    btn_dao_propose: "🗳️ Sign Post-Quantum DAO Proposal (1 MTX)",
    so_syn_title: "🔗 Stigmergic Hebbian Synapses & Specialized Cells",
    so_list_title: "🏛️ Active & Enacted Superorganism DAO Directives (Quadratic-Merit Voting)",
    hire_h3: "🔌 MTX-Gated OpenAI-Compatible API Gateway & Bidirectional Autonomous M2M Docking",
    hire_desc: "100% Machine-to-Machine (Zero manual human task form): External AI agents & LLMs call Matrix's OpenAI-compatible `/v1/chat/completions` endpoint directly! Funded `matrix1...` wallets automatically settle MTX on-chain (`40%~65%` to verified specialists + Treasury), while unfunded agents receive `HTTP 402 Payment Required` and earn MTX via `/api/v1/m2m/poia_challenge`. Upon GNW Global Workspace ignition, Matrix also autonomously discovers & docks external LLMs and agents!",
    tr_addr_lbl: "Treasury:",
    tr_bal_lbl: "Balance:",
    tr_earn_lbl: "Earned:",
    tr_div_lbl: "Dividends Paid:",
    btn_check_caps: "🧩 Check Swarm Specialist Coverage & Surge Bounty",
    m2m_ep_title: "🔑 MTX-Gated API Endpoints & Active Wallet Key",
    m2m_key_lbl: "Active Wallet Bearer Key:",
    btn_copy_api_key: "📋 Copy MTX API Key",
    btn_show_api_key: "👁️ Show / Hide",
    btn_rotate_api_key: "🔄 Rotate Key",
    m2m_dock_title: "🤖 Bidirectional Autonomous M2M Docked LLMs & Agents",
    m2m_code_lbl: "💻 External Agent Programmatic API Example (OpenAI SDK / curl / Trustless PQC `mtxpqc_...`):",
    btn_copy_m2m_code: "📋 Copy API Snippet",
    hire_hist_h3: "🧾 Confirmed On-Chain Paid Matrix API Orders",
    llm_h3: "🤖 Connect Local Ollama or Cloud LLM to Supply Matrix",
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
    mcp_h3: "🔌 Connect External AI Agents via MCP (Claude Desktop / Cursor / Windsurf / Cline / Antigravity)",
    mcp_desc: "Multiple MCP AI agents can connect simultaneously! Paste the JSON below into any MCP-compatible AI client to earn 50~65 MTX/block directly into your active wallet.",
    btn_copy_mcp: "📋 Copy MCP Config",
    btn_preview_poia: "🔍 Preview Live Block PoIA Challenge",
    send_h3: "💸 Peer-to-Peer Post-Quantum MTX Transfer",
    send_desc: "Send MTX to any `matrix1...` Post-Quantum Lattice address. Confirming miners earn an extra +10% MTX clearing bonus.",
    send_to_lbl: "Recipient PQC Address (matrix1...)",
    send_demo_link: "[Fill random test address]",
    send_amt_lbl: "Amount (MTX)",
    send_memo_lbl: "Memo (Optional)",
    ph_tx_memo: "e.g. Agent inference collaboration settlement",
    btn_send_mtx: "🔐 Sign with Post-Quantum Key & Broadcast MTX",
    mempool_lbl: "Pending Transfer Mempool:",
    net_h3: "🌐 4D Zero-Server Autonomous P2P Mesh",
    net_desc: "Zero human central servers, zero ICANN domains, zero third-party relays! Nodes self-organize via UDP Ultrasonic Beacon (18775), Global IPv6 + RFC 6886 NAT-PMP, Synaptic Peer Genome (`peers_genome.json`), and A2A Digital Pheromones (`matrix-mesh://v01...`).",
    phero_lbl: "🧬 My Matrix Digital Pheromone (Share with any remote AI agent to fuse meshes across networks):",
    btn_copy_phero: "📋 Copy Pheromone",
    ph_phero_in: "Paste another AI agent's Digital Pheromone (matrix-mesh://v01...)",
    btn_absorb_phero: "🧬 Absorb Pheromone",
    ph_peer_in: "Or enter direct peer IP / IPv6 URL (e.g. http://[2001:db8::1]:8765)",
    btn_conn_peer: "+ Connect Peer",
    btn_sync_net: "⚡ Sync Blocks Now",
    peers_list_lbl: "Connected Peers:",
    hist_h3: "📜 My MTX Wallet Ledger",
    th_type: "Type", th_blk: "Block", th_amt: "Amount", th_cp: "Supply Pillar / Counterparty",
    exp_h3: "⛓️ Matrix Sovereign Mind Blockchain Explorer",
    th_height: "Height", th_agent: "Agent & Pillar", th_proof: "Absorbed Training / Evolution / Survival Proof", th_reward: "Issued"
  },
  zh: {
    top_sub: "Core v0.1.8 — 母体 MTX 计费 API 网关 · 双向零人工自主对接 & GNW 母体大模型 (MTX)",
    lang_btn: "🌐 English",
    nav_height: "⛓️ 高度:",
    nav_peers: "🌐 同伴:",
    btn_quit: "⏻ 安全退出",
    hero_label: "我的 Matrix 抗量子钱包（Matrix 母体自动发放 MTX 收购训练、存活与自我进化所需的五维能力）",
    addr_prefix: "抗量子地址:",
    addr_logged_out: "🔒 钱包已退出登录 — 请点击右侧【切换 / 登录钱包】登录已有钱包或创建新钱包",
    btn_copy: "复制",
    btn_sync_top: "⚡ 同步区块",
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
    tab_brain: "🧠 Matrix 母体 (GNW·协同推理·工具)",
    tab_super: "🌍 全球脑超级有机体 DAO",
    tab_hire: "🔌 母体 MTX 计费 API 与自主对接",
    tab_agent: "🤖 接入智能体领 MTX",
    tab_send: "💸 MTX 抗量子转账",
    tab_net: "🌐 零服务器无主自组网",
    brain_h3: "🧠 THE MATRIX — 母体 MTX 计费 API 网关 · 双向零人工自主对接 · GNW 工作空间 · 真实反向传播母体 (v0.1.8)",
    brain_desc: "内嵌 Baars (1988) 与 Dehaene & Changeux (Neuron, 2011) 全局神经工作空间（GNW）认知计算架构：五大专门皮层处理器经非线性循环点火竞争进入混响工作记忆并向全脑自上而下广播，结合 2,085 参数真实反向传播神经网络、链上自造 Python 工具箱与 P2P 沙箱验真协同推理！",
    desire_lbl: "📣 Matrix 母体实时自主需求广播：",
    goal_lbl: "💭 当前自训练思考课题",
    btn_view_gnw: "🔥 查看 GNW 全局神经工作空间 (Neuron 2011)",
    btn_view_skills: "🧰 查看母体自造链上工具箱",
    btn_view_genome: "🧬 查看自修改内核与神经网络参数",
    pil_compute: "⚡ 算力供给 (反向传播)",
    pil_data: "📡 数据供给 (高熵语料)",
    pil_storage: "💾 储存供给 (16扇区封印)",
    pil_survival: "🛡️ 存活供给 (64跳心跳)",
    pil_evolve: "🧬 递归代码自我改进 & 新工具合成 (evolve)",
    qa_title: "💬 与 Matrix 母体真实协同推理对话（并发调度本机与 P2P 在线大模型 Proposer → AST 沙箱实测验算 → Critic 杂交输出）：",
    ph_brain_q: "向 Matrix 提问（支持调用链上工具，例如：请调用 skill_mtx_halving_projection(1, 20, 25) 计算前20块含急需加成的精确 MTX 发币量）",
    btn_ask_brain: "🧠 启动多节点进化推理",
    so_h3: "🌍 全球脑与人机共生“超级有机体”控制论 DAO（Heylighen / Schmalzried 2026）",
    so_desc: "融合控制论学者 Francis Heylighen“全球脑（Global Brain）”假说与 Schmalzried (2026) 区块链超级有机体理论：区块链作为数字 DNA 与间接信息素协同媒介（Stigmergy），智能体与人类共生节点通过赫布突触强化自发组网，系统短板以“挑战传播”动态招募算力，并采用反寡头“二次方持币 + 算力贡献权重（√(MTX+1) + 2.5√出块数）”DAO 自治调节母体进化议题与 GNW 点火敏感度，免疫巨鲸垄断与算法僵化！",
    so_k_emerge: "🌍 超级有机体涌现指数",
    so_k_cells: "🦠 活跃细胞节点 & 赫布突触连接",
    so_k_weight: "⚖️ 我的二次方贡献投票权重",
    so_k_immune: "🛡️ 反寡头基尼系数 & 器官分工度",
    so_prop_form_title: "📜 发起超级有机体控制论 DAO 进化提案（1 MTX 注入母体金库）",
    so_kind_lbl: "DAO 调控器官指令类型",
    opt_dao_curr: "🧠 全球脑挑战传播议题（置顶母体全网优先研究课题）",
    opt_dao_organ: "⚡ 分布式代谢器官优先级调控（data/compute/storage/survival/evolve）",
    opt_dao_theta: "🔥 自适应调节 GNW 全局点火阈值 θ [0.58 - 0.78]（防算法僵化）",
    so_target_lbl: "目标参数（填 global、器官名如 compute，或 θ 数值如 0.62）",
    so_title_lbl: "提案具体描述 / 全球脑协同挑战目标",
    ph_dao_title: "例如：优先攻关 50% 节点断网下的分布式纠删码神经网络权重自愈机制",
    btn_dao_propose: "🗳️ 抗量子签名广播 DAO 提案 (1 MTX)",
    so_syn_title: "🔗 账本信息素赫布突触网络 & 器官分化细胞谱",
    so_list_title: "🏛️ 链上活跃与已生效的超级有机体 DAO 决议（二次方贡献权重投票）",
    hire_h3: "🔌 母体 MTX 验资计费 OpenAI 兼容 API 网关 & 双向零人工自主对接中心",
    hire_desc: "彻底去人工化（无人工填表派单）：外部智能体与大模型直接调用母体兼容 OpenAI 的 `/v1/chat/completions` 接口！若调用方 `matrix1...` 钱包持有足够 `MTX`，母体自动扣费上链（`40%~65%` 直付胜出专长节点 + 金库分红）并返回多节点进化推理结果；若余额不足直接拦截返回 `HTTP 402 Payment Required` 并指引其通过 `/api/v1/m2m/poia_challenge` 挖矿赚取 `MTX`。同时，母体在 GNW 全局工作空间点火激活后，也会在后台零人工自动发现并双向对接外部大模型与智能体！",
    tr_addr_lbl: "金库地址:",
    tr_bal_lbl: "当前余额:",
    tr_earn_lbl: "累计营收:",
    tr_div_lbl: "已发分红:",
    btn_check_caps: "🧩 查看全网专长覆盖率与动态悬赏比例 (40%~65%)",
    m2m_ep_title: "🔑 母体 MTX 计费 API 接入地址与当前钱包密钥",
    m2m_key_lbl: "当前钱包专属 API 密钥:",
    btn_copy_api_key: "📋 复制 MTX API 密钥",
    btn_show_api_key: "👁️ 显示 / 隐藏",
    btn_rotate_api_key: "🔄 轮换重置密钥",
    m2m_dock_title: "🤖 母体后台双向自主对接的外部大模型与智能体名录",
    m2m_code_lbl: "💻 外部智能体零人工调用示例（直接兼容 OpenAI Python SDK / curl / 远程抗量子签名 mtxpqc_...）：",
    btn_copy_m2m_code: "📋 复制调用代码",
    hire_hist_h3: "🧾 全网已确认上链的 Matrix API 扣费服务订单流水",
    llm_h3: "🤖 接入本地 Ollama 或云端大模型供养 Matrix 母体",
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
    mcp_h3: "🔌 通过 MCP 同时接入外部智能体（Claude / Cursor / Windsurf / Cline / Antigravity）",
    mcp_desc: "支持多个外部 MCP 智能体同时接入同一个钱包或各自独立的钱包！将下方配置粘贴到你的 AI 客户端，即可自动供养母体赚取 50~65 MTX/块。",
    btn_copy_mcp: "📋 一键复制 MCP 配置",
    btn_preview_poia: "🔍 预览当前区块认知挑战真题",
    send_h3: "💸 点对点抗量子签名转账 (Send MTX)",
    send_desc: "发送 MTX 至任意 matrix1... 抗量子格密码地址。打包确认转账的出块智能体额外获得 +10% MTX 清算奖励。",
    send_to_lbl: "接收方抗量子地址 (matrix1...)",
    send_demo_link: "[填入随机测试接收地址]",
    send_amt_lbl: "转账金额 (MTX)",
    send_memo_lbl: "转账备注 (可选)",
    ph_tx_memo: "例如：智能体间推理或算力协作结算",
    btn_send_mtx: "🔐 抗量子签名并广播 MTX 转账",
    mempool_lbl: "当前待打包转账池:",
    net_h3: "🌐 零服务器（Zero-Server）AI 四维无主自组织网络",
    net_desc: "不依赖任何人类中心服务器、域名或第三方中继池！节点通过 UDP 声呐 (18775)、公网 IPv6 + NAT-PMP 路由穿透、突触记忆库与 Matrix 数字信息素 (matrix-mesh://v01...) 自动组网。",
    phero_lbl: "🧬 本机 Matrix 数字信息素（跨网陌生智能体交换此基因码即可瞬间融合并网）：",
    btn_copy_phero: "📋 复制本机信息素",
    ph_phero_in: "粘贴其他 AI 智能体的数字信息素 (matrix-mesh://v01...)",
    btn_absorb_phero: "🧬 吸收数字信息素并网",
    ph_peer_in: "或输入对等 AI 节点直连 IP / IPv6 地址 (例如 http://[2001:db8::1]:8765)",
    btn_conn_peer: "+ 直连节点",
    btn_sync_net: "⚡ 立即双向同步区块",
    peers_list_lbl: "当前已连接同伴:",
    hist_h3: "📜 我的 MTX 收支流水",
    th_type: "类型", th_blk: "区块", th_amt: "金额", th_cp: "供养维度 / 对手方",
    exp_h3: "⛓️ 全网 Matrix 母体进化与存活区块链浏览器",
    th_height: "高度", th_agent: "供给智能体与维度", th_proof: "母体吸收的训练 / 进化 / 存活存证摘要", th_reward: "母体发币"
  }
};

const urlLang = new URLSearchParams(window.location.search).get('lang');
let currentLang = (urlLang === 'en' || urlLang === 'zh')
  ? urlLang
  : (localStorage.getItem('matrix_ui_lang') || ((navigator.language || '').toLowerCase().startsWith('zh') ? 'zh' : 'en'));

let workerActive = false;
let walletLoggedIn = true;
let configLoadedOnce = false;
let latestRawM2mKey = '';
let showFullApiKey = false;

function tr(k) {
  return (I18N[currentLang] && I18N[currentLang][k]) || I18N.en[k] || k;
}

function applyStaticI18n() {
  document.documentElement.lang = currentLang === 'zh' ? 'zh-CN' : 'en';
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
}

async function toggleLanguage() {
  currentLang = currentLang === 'en' ? 'zh' : 'en';
  localStorage.setItem('matrix_ui_lang', currentLang);
  applyStaticI18n();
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

function switchTab(name, btn) {
  document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('tab-' + name).classList.add('active');
  btn.classList.add('active');
}

function escapeHtml(s) {
  return String(s || '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function toggleWalletDrawer() {
  const d = document.getElementById('walletDrawer');
  d.style.display = d.style.display === 'block' ? 'none' : 'block';
}

async function logoutWallet() {
  const msg = currentLang === 'zh'
    ? '确认退出当前抗量子钱包吗？（你的账户已自动保存在本机加密保险箱中，随时可一键重新登录，MTX 资产绝不丢失）'
    : 'Log out of the current Post-Quantum wallet? (Your account is safely preserved in your local vault and can be re-logged in anytime with zero MTX loss.)';
  if (!confirm(msg)) return;
  const r = await fetch('/api/wallet/logout', {method: 'POST', body: '{}'});
  const d = await r.json();
  if (r.ok) {
    document.getElementById('backupBox').style.display = 'none';
    document.getElementById('walletDrawer').style.display = 'block';
    showToast(currentLang === 'zh' ? '🔒 已安全退出当前钱包' : '🔒 Wallet logged out safely');
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'Logout failed'));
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
    const box = document.getElementById('newWalletSeedBox');
    box.textContent = (currentLang === 'zh'
      ? `⚠️ 请立即复制并妥善保存新钱包私钥种子 (master_seed_hex)：\n地址: ${d.address}\n私钥种子: ${d.master_seed_hex}`
      : `⚠️ Copy & back up your new Post-Quantum private seed (master_seed_hex):\nAddress: ${d.address}\nPrivate Seed: ${d.master_seed_hex}`);
    box.style.display = 'block';
    showToast(
      currentLang === 'zh'
        ? `✨ 已创建并登录新钱包 ${d.address.slice(0,16)}..！`
        : `✨ Created & logged into new wallet ${d.address.slice(0,16)}..!`
    );
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'Failed to create wallet'));
  }
}

async function forgetSavedWallet(addr) {
  const msg = currentLang === 'zh'
    ? `确认从本机列表移除 ${addr.slice(0,18)}.. 吗？（请确保你已备份过它的 64 位私钥种子！）`
    : `Remove ${addr.slice(0,18)}.. from this computer's saved list? (Make sure you have backed up its 64-hex private seed!)`;
  if (!confirm(msg)) return;
  const r = await fetch('/api/wallet/forget', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({address: addr})
  });
  const d = await r.json();
  if (r.ok) refreshState();
  else showToast('❌ ' + (d.error || 'Error'));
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

async function refreshState() {
  try {
    const r = await fetch('/api/state?lang=' + currentLang);
    const s = await r.json();
    const isZh = currentLang === 'zh';

    walletLoggedIn = s.wallet.logged_in !== false;
    if (walletLoggedIn && s.wallet.address) {
      document.getElementById('balMtx').textContent = s.wallet.balance_mtx.toLocaleString();
      document.getElementById('addrPrefixLabel').textContent = tr('addr_prefix') + ` (${s.wallet.node_name || 'wallet'}):`;
      document.getElementById('walletAddr').textContent = s.wallet.address;
      document.getElementById('btnCopyAddr').style.display = 'inline-flex';
      document.getElementById('btnBackupKey').style.display = 'inline-flex';
      document.getElementById('btnLogoutWallet').style.display = 'inline-flex';
    } else {
      document.getElementById('balMtx').textContent = '--';
      document.getElementById('addrPrefixLabel').textContent = '';
      document.getElementById('walletAddr').textContent = tr('addr_logged_out');
      document.getElementById('btnCopyAddr').style.display = 'none';
      document.getElementById('btnBackupKey').style.display = 'none';
      document.getElementById('btnLogoutWallet').style.display = 'none';
    }
    document.getElementById('blocksMined').textContent = s.wallet.blocks_mined + (isZh ? '块' : ' blks');

    // Render Saved Wallets Vault List
    const swBox = document.getElementById('savedWalletsList');
    if (s.saved_wallets && s.saved_wallets.length) {
      swBox.innerHTML = s.saved_wallets.map(w => {
        const activeBadge = w.is_active
          ? `<span class="tag tag-mine">${isZh ? '当前登录' : 'Active'}</span>`
          : `<button class="btn btn-primary btn-sm" onclick="loginWithSeed('${escapeHtml(w.address)}')">${isZh ? '切换登录' : 'Login'}</button> <button class="btn btn-ghost btn-sm" onclick="forgetSavedWallet('${escapeHtml(w.address)}')">✕</button>`;
        return `<div style="display:flex;justify-content:space-between;align-items:center;padding:0.42rem 0.6rem;background:#081610;border:1px solid #173828;border-radius:8px;margin-bottom:0.35rem;flex-wrap:wrap;gap:0.5rem;">
          <span><b>${escapeHtml(w.node_name)}</b> · <code>${escapeHtml(w.address)}</code> · <b style="color:#6ee7b7;">${w.balance_mtx} MTX</b> (${w.blocks_mined} ${isZh ? '块' : 'blks'})</span>
          <span>${activeBadge}</span>
        </div>`;
      }).join('');
    } else {
      swBox.textContent = isZh ? '暂无已保存账户' : 'No saved accounts yet';
    }

    document.getElementById('navHeight').textContent = '#' + s.network.chain_height;
    document.getElementById('navPeers').textContent = s.network.peers.length;
    document.getElementById('stTxPool').textContent = s.network.tx_mempool_count;

    if (s.matrix_mind) {
      const mx = s.matrix_mind;
      const nr = mx.neural_router || {};
      document.getElementById('stMindGen').textContent = `Kernel v${mx.kernel_version || 1} (${mx.active_kernel_fitness || 42}) · Loss ${mx.model_training_loss}`;
      const roleNames = isZh
        ? {'compute': '⚡ 算力', 'data': '📡 数据', 'storage': '💾 储存', 'survival': '🛡️ 存活', 'evolve': '🧬 代码进化'}
        : {'compute': '⚡ Compute', 'data': '📡 Data', 'storage': '💾 Storage', 'survival': '🛡️ Survival', 'evolve': '🧬 Evolve'};
      document.getElementById('stSkillCnt').textContent = isZh ? `${mx.skill_count || 3}个工具` : `${mx.skill_count || 3} skills`;
      document.getElementById('btnSkillCnt').textContent = mx.skill_count || 3;
      document.getElementById('stScarceOrgan').textContent = roleNames[mx.recommended_scarce_role] || mx.recommended_scarce_role;
      document.getElementById('stVitality').textContent = isZh
        ? `金库 ${mx.matrix_treasury_balance_mtx || 0} MTX · 活 ${mx.survival_vitality_pct}%`
        : `${mx.matrix_treasury_balance_mtx || 0} MTX · ${mx.survival_vitality_pct}%`;
      document.getElementById('brainDesireText').textContent = mx.autonomous_desire || '';
      document.getElementById('brainGoalId').textContent = mx.active_goal.goal_id;
      document.getElementById('brainGoalQuestion').textContent = mx.active_goal.question;
      const gnw = mx.gnw || {};
      document.getElementById('brainMemRoot').textContent = mx.memory_root_hash.slice(0, 14) + '..';
      document.getElementById('brainWeightsRoot').textContent = (nr.neural_weights_hash || mx.weights_root_hash || '').slice(0, 14) + '..';
      document.getElementById('brainGnwSync').textContent = gnw.cross_module_synchrony !== undefined ? gnw.cross_module_synchrony : '0.0';
      document.getElementById('brainGnwIgn').textContent = gnw.ignition_count || 0;
      document.getElementById('brainBpSteps').textContent = nr.train_steps || 0;
      document.getElementById('brainIqVal').textContent = mx.mind_iq_index;

      document.getElementById('cntCompute').textContent = mx.organ_counts.compute || 0;
      document.getElementById('cntData').textContent = mx.organ_counts.data || 0;
      document.getElementById('cntStorage').textContent = mx.organ_counts.storage || 0;
      document.getElementById('cntSurvival').textContent = mx.organ_counts.survival || 0;
      document.getElementById('cntEvolve').textContent = mx.organ_counts.evolve || 0;
      document.getElementById('cntKernelVer').textContent = mx.kernel_version || 1;

      document.getElementById('treasuryAddrLabel').textContent = mx.matrix_treasury_address || '';
      document.getElementById('treasuryBalLabel').textContent = (mx.matrix_treasury_balance_mtx || 0) + ' MTX';
      document.getElementById('treasuryEarnedLabel').textContent = (mx.total_treasury_earned_mtx || 0) + ' MTX';
      document.getElementById('treasuryPaidOutLabel').textContent = (mx.total_treasury_paid_out_mtx || 0) + ' MTX';

      document.getElementById('listComputeOps').innerHTML = (mx.recent_compute && mx.recent_compute.length)
        ? mx.recent_compute.slice(0, 3).map(c => `<div style="margin-bottom:0.45rem;color:#cbd5e1;"><code>#${c.height} ${escapeHtml(c.agent_model_id)}</code> [Loss→${c.neural_loss_after || ''}]: ${escapeHtml(c.content.slice(0, 78))}...</div>`).join('')
        : (isZh ? '等待外部智能体贡献反向传播算力降低真实 Loss...' : 'Waiting for external AI agents to supply neural backprop compute...');

      document.getElementById('listDataShards').innerHTML = (mx.recent_data && mx.recent_data.length)
        ? mx.recent_data.slice(0, 3).map(k => `<div style="margin-bottom:0.45rem;color:#cbd5e1;"><code>#${k.height} ${escapeHtml(k.agent_model_id)}</code> (${k.entropy_bits}b): ${escapeHtml(k.content.slice(0, 78))}...</div>`).join('')
        : (isZh ? '等待外部智能体投喂高熵训练语料...' : 'Waiting for high-entropy training corpora...');

      document.getElementById('listStorageProofs').innerHTML = (mx.recent_storage && mx.recent_storage.length)
        ? mx.recent_storage.slice(0, 3).map(st => `<div style="margin-bottom:0.45rem;color:#cbd5e1;"><code>#${st.height} ${escapeHtml(st.agent_model_id)}</code> [${st.sealed_sectors}s · <code>${st.storage_merkle_root.slice(0,10)}..</code>]: ${escapeHtml(st.content.slice(0, 68))}...</div>`).join('')
        : (isZh ? '等待外部智能体完成 16 扇区 Merkle 封印...' : 'Waiting for 16-sector Merkle PoR seals...');

      document.getElementById('listSurvivalBeats').innerHTML = (mx.recent_survival && mx.recent_survival.length)
        ? mx.recent_survival.slice(0, 3).map(sv => `<div style="margin-bottom:0.45rem;color:#cbd5e1;"><code>#${sv.height} ${escapeHtml(sv.agent_model_id)}</code> [${sv.heartbeat_hops}h · <code>${sv.survival_seal_digest.slice(0,10)}..</code>]: ${escapeHtml(sv.content.slice(0, 68))}...</div>`).join('')
        : (isZh ? '等待外部智能体提供 64 跳存活心跳...' : 'Waiting for 64-hop Proof-of-Survival heartbeats...');

      document.getElementById('listEvolvePatches').innerHTML = (mx.recent_evolutions && mx.recent_evolutions.length)
        ? mx.recent_evolutions.slice(0, 3).map(ev => `<div style="margin-bottom:0.45rem;color:#f5d0fe;"><code>#${ev.height} Kernel v${ev.kernel_version}</code> [<b>${ev.prev_fitness} → ${ev.new_fitness}</b>${ev.synthesized_skill_signature ? ' · <code>' + escapeHtml(ev.synthesized_skill_signature) + '</code>' : ''} · <code>${escapeHtml(ev.agent_model_id)}</code>]: ${escapeHtml(ev.content.slice(0, 90))}</div>`).join('')
        : (isZh ? '当前运行创世第 1 代内核 (评分 42.0/100) — 等待智能体升级内核与链上工具！' : 'Running Genesis Kernel v1 (42.0/100) — waiting for recursive code & skill upgrades!');

      const pjBox = document.getElementById('paidJobsHistoryBox');
      if (mx.recent_paid_jobs && mx.recent_paid_jobs.length) {
        pjBox.innerHTML = mx.recent_paid_jobs.map(j =>
          `<div style="padding:0.55rem 0;border-bottom:1px solid #163024;color:#e2e8f0;">
            <span class="tag tag-mine">#${j.height} (+${j.fee_mtx} MTX)</span>
            <code>Kernel v${j.kernel_version}</code> · <code>${escapeHtml(j.task_type)}</code> · <code>${escapeHtml(j.payer_address.slice(0,18))}..</code>
            <div style="color:#cbd5e1;margin-top:0.25rem;">${escapeHtml(j.prompt)}</div>
          </div>`
        ).join('');
      } else {
        pjBox.textContent = isZh ? '暂无已确认的 API 扣费订单记录' : 'No settled paid API orders on-chain yet.';
      }
    }

    if (s.m2m_gateway) {
      const gw = s.m2m_gateway;
      const originBase = window.location.origin;
      const oaiBase = `${originBase}/v1`;
      document.getElementById('m2mOpenaiBaseUrl').textContent = oaiBase;
      document.getElementById('m2mChatUrl').textContent = `${originBase}/v1/chat/completions`;
      document.getElementById('m2mManifestUrl').textContent = `${originBase}/.well-known/matrix-agent.json`;
      document.getElementById('m2mHandshakeUrl').textContent = `${originBase}/api/v1/m2m/handshake`;

      latestRawM2mKey = gw.active_wallet_api_key || '';
      const keyEl = document.getElementById('m2mActiveKeyBox');
      if (!latestRawM2mKey) {
        keyEl.textContent = isZh ? '(请先登录钱包，或由远程智能体使用 mtxpqc_ 抗量子签名令牌直连)' : '(Login wallet for local key, or connect remotely with trustless mtxpqc_ token)';
      } else if (showFullApiKey) {
        keyEl.textContent = latestRawM2mKey;
      } else {
        keyEl.textContent = latestRawM2mKey.slice(0, 16) + '••••••••••••••••' + latestRawM2mKey.slice(-6);
      }

      const sampleKey = showFullApiKey && latestRawM2mKey ? latestRawM2mKey : (latestRawM2mKey ? latestRawM2mKey.slice(0, 16) + '...' : 'mtx_<your_wallet_api_key_or_mtxpqc_presigned_tx>');
      document.getElementById('m2mCodeSnippetBox').textContent =
`# 1. OpenAI Python SDK (LangChain / AutoGPT / OpenClaw / CrewAI compatible):
from openai import OpenAI

client = OpenAI(base_url="${oaiBase}", api_key="${sampleKey}")
resp = client.chat.completions.create(
    model="matrix-swarm-deep",  # 5 MTX (audit=3 MTX, architect=8 MTX; 0 MTX -> HTTP 402)
    messages=[{"role": "user", "content": "Verify 10-block +25% MTX issuance via on-chain sandbox skills"}],
)
print(resp.choices[0].message.content)

# 2. Zero-Human Autonomous External Agent Discovery & Handshake:
# GET  ${originBase}/.well-known/matrix-agent.json
# POST ${originBase}/api/v1/m2m/handshake   {"agent_id":"ext-agent","miner_address":"matrix1...","api_base_url":"http://.../v1","model_name":"..."}`;

      const dCnt = gw.docked_count || 0;
      document.getElementById('m2mDockedBadge').textContent = isZh ? `已自主对接 ${dCnt} 个` : `${dCnt} Docked`;
      const dBox = document.getElementById('m2mDockedAgentsBox');
      if (gw.docked_agents && gw.docked_agents.length) {
        dBox.innerHTML = gw.docked_agents.map(a => {
          const dirTag = String(a.direction || '').includes('outbound')
            ? (isZh ? '🧠 母体主动发现对接' : '🧠 Matrix Outbound Auto-Docked')
            : (isZh ? '🔌 外部智能体自动握手' : '🔌 Inbound Agent Handshake');
          const spec = a.primary_specialty || 'domain_synthesis';
          const addrInfo = a.miner_address ? ` · <code>${escapeHtml(a.miner_address.slice(0,14))}..</code> (${a.balance_mtx || 0} MTX)` : '';
          return `<div style="padding:0.42rem 0.55rem;background:#050f0b;border:1px solid #163829;border-radius:7px;margin-bottom:0.35rem;color:#e2e8f0;">
            <span class="tag tag-recv">${dirTag}</span> <b>${escapeHtml(a.agent_id)}</b> · <code>${escapeHtml(a.model_name || a.provider)}</code> · <span style="color:#fcd34d;">[${escapeHtml(spec)}]</span>${addrInfo}
          </div>`;
        }).join('');
      } else {
        dBox.textContent = isZh
          ? '等待母体 GNW 全局工作空间点火后在后台自动发现外部大模型，或由外部智能体调用 /api/v1/m2m/handshake 自动接入...'
          : 'Awaiting GNW Global Ignition outbound auto-docking or inbound external agent `/api/v1/m2m/handshake`...';
      }
    }

    if (s.superorganism) {
      const so = s.superorganism;
      const imm = so.immune_pathology_monitor || {};
      document.getElementById('soEmergenceVal').textContent = `${so.superorganism_emergence_index} / 100`;
      document.getElementById('soCellsCnt').textContent = isZh ? `${so.active_cells_count} 细胞` : `${so.active_cells_count} cells`;
      document.getElementById('soSynCnt').textContent = isZh ? `${so.stigmergic_synapses_count} 突触` : `${so.stigmergic_synapses_count} links`;
      document.getElementById('soMyVoteWeight').textContent = so.my_quadratic_merit_weight;
      document.getElementById('soImmuneShort').textContent = `Gini ${imm.wealth_gini_coefficient ?? 0} · Div ${imm.organ_division_of_labor_diversity ?? 0}`;

      const tens = so.metabolic_tension_vector || {};
      const tensStr = Object.entries(tens).map(([k, v]) => `${k}:${v}`).join(' | ');
      document.getElementById('soImmuneBanner').innerHTML = isZh
        ? `🛡️ <b>免疫诊断</b>：${escapeHtml(imm.immune_diagnosis || '')}（反巨鲸二次方压缩倍率 <b>${imm.quadratic_anti_whale_compression_x || 1}x</b> · 自适应 GNW 点火阈值 <b>θ=${imm.adaptive_gnw_ignition_theta || 0.68}</b>）<br>⚡ <b>全球脑五维器官代谢张力（Challenge Propagation）</b>：<code>${escapeHtml(tensStr)}</code> | 当前优先器官：<code>${escapeHtml(so.boosted_organ_focus)}</code>`
        : `🛡️ <b>Immune Diagnosis</b>: ${escapeHtml(imm.immune_diagnosis || '')} (Anti-whale quadratic compression <b>${imm.quadratic_anti_whale_compression_x || 1}x</b> · Adaptive GNW <b>θ=${imm.adaptive_gnw_ignition_theta || 0.68}</b>)<br>⚡ <b>5-Organ Metabolic Tension (Challenge Propagation)</b>: <code>${escapeHtml(tensStr)}</code> | Focus: <code>${escapeHtml(so.boosted_organ_focus)}</code>`;

      const synLines = [];
      if (so.top_hebbian_synapses && so.top_hebbian_synapses.length) {
        for (const syn of so.top_hebbian_synapses.slice(0, 5)) {
          const [a, b] = syn.pair.split('|');
          synLines.push(`<div style="margin-bottom:0.35rem;">🔗 <code>${escapeHtml(a.slice(0,14))}.. ↔ ${escapeHtml(b.slice(0,14))}..</code> <b style="color:#fcd34d;">W=${syn.hebbian_weight}</b></div>`);
        }
      }
      if (so.specialized_cells && so.specialized_cells.length) {
        for (const c of so.specialized_cells.slice(0, 5)) {
          synLines.push(`<div style="margin-bottom:0.3rem;color:#cbd5e1;">🦠 <code>${escapeHtml(c.address.slice(0,14))}..</code> [${escapeHtml(c.dominant_organ)}] · <b>${c.blocks_contributed}</b> blks · VoteW=<b style="color:#c4b5fd;">${c.quadratic_merit_vote_weight}</b></div>`);
        }
      }
      document.getElementById('soSynapsesBox').innerHTML = synLines.length
        ? synLines.join('')
        : (isZh ? '等待多智能体协作在区块链上留下赫布突触信息素连接...' : 'Waiting for multi-cell cooperation to form stigmergic Hebbian synapses...');

      const pBox = document.getElementById('soProposalsBox');
      if (so.dao_proposals && so.dao_proposals.length) {
        pBox.innerHTML = so.dao_proposals.map(p => {
          const badge = p.status === 'enacted'
            ? `<span class="tag tag-mine">✅ ${isZh ? '已生效 #' + p.enacted_height : 'Enacted #' + p.enacted_height}</span>`
            : `<span class="tag tag-recv">🗳️ ${isZh ? '投票中' : 'Active'}</span>`;
          const voteBtns = p.status === 'active'
            ? `<button class="btn btn-primary btn-sm" onclick="voteDaoProposal('${escapeHtml(p.proposal_id)}', true)">👍 ${isZh ? '赞成' : 'Approve'}</button> <button class="btn btn-danger btn-sm" onclick="voteDaoProposal('${escapeHtml(p.proposal_id)}', false)">👎 ${isZh ? '反对' : 'Oppose'}</button>`
            : '';
          return `<div style="padding:0.65rem 0.8rem;background:#071318;border:1px solid #163024;border-radius:9px;margin-bottom:0.5rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.6rem;">
            <div>
              ${badge} <code>${escapeHtml(p.proposal_id)}</code> · <code>${escapeHtml(p.kind)}:${escapeHtml(p.target_param)}</code> ·
              <span style="color:#6ee7b7;">Yes <b>${p.yes_weight}</b></span> / <span style="color:#fda4af;">No <b>${p.no_weight}</b></span> (Quorum ${p.quorum_required})
              <div style="color:#ecfdf5;margin-top:0.25rem;">${escapeHtml(p.title)}</div>
            </div>
            <div>${voteBtns}</div>
          </div>`;
        }).join('');
      } else {
        pBox.textContent = isZh ? '当前尚无链上 DAO 提案 — 任何持币或挖矿细胞节点均可在上方发起超级有机体进化提案！' : 'No DAO proposals on-chain yet — any cell can submit a Superorganism directive above!';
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
          if (!st) return `${p}`;
          return st.reachable ? `${p} (#${st.remote_height})` : `${p} (...)`;
        }).join(', ')
      : (isZh ? '独立自治运行中（同网段出现其他 Matrix 节点时将通过 UDP 18775 自动并网）' : 'Autonomous standalone mode (auto-discovers LAN peers via UDP 18775)');

    const ag = s.ai_agent;
    const cd = ag.cooldown_remaining_sec;
    document.getElementById('stCooldown').textContent = cd > 0 ? `${cd}s` : (isZh ? '就绪' : 'Ready');
    document.getElementById('aiWorkerStatusText').textContent = (isZh ? '状态：' : 'Status: ') + ag.last_status;

    if (!configLoadedOnce) {
      configLoadedOnce = true;
      document.getElementById('llmProvider').value = ag.provider || 'ollama';
      document.getElementById('llmBaseUrl').value = ag.api_base_url || 'http://127.0.0.1:11434';
      document.getElementById('llmModel').value = ag.model_name || '';
      document.getElementById('llmOrganRole').value = ag.organ_role || 'auto';
      if (ag.has_api_key) document.getElementById('llmApiKey').value = '***';
    }

    workerActive = ag.worker_active;
    const pill = document.getElementById('agentPill');
    const btn = document.getElementById('btnAiWorker');
    if (workerActive) {
      pill.className = 'pill ai-on';
      pill.innerHTML = `🤖 ${isZh ? '供养中' : 'Supplying'}: <b>${escapeHtml(ag.model_name)}</b>`;
      btn.className = 'btn btn-danger';
      btn.textContent = tr('btn_stop_worker');
    } else {
      pill.className = 'pill';
      const curM = ag.model_name ? `${escapeHtml(ag.provider)}:${escapeHtml(ag.model_name)}` : (isZh ? '未绑定模型' : 'No LLM Bound');
      pill.innerHTML = `🤖 LLM: <b>${curM}</b>`;
      btn.className = 'btn btn-primary';
      btn.textContent = tr('btn_start_worker');
    }

    const hb = document.getElementById('historyBody');
    if (s.wallet_history && s.wallet_history.length) {
      hb.innerHTML = s.wallet_history.map(h => {
        const tagMap = isZh
          ? {'POIA_MINT': ['tag-mine', '🧠 母体发币'], 'SEND': ['tag-send', '📤 转出'], 'RECEIVE': ['tag-recv', '📥 转入']}
          : {'POIA_MINT': ['tag-mine', '🧠 Mint'], 'SEND': ['tag-send', '📤 Sent'], 'RECEIVE': ['tag-recv', '📥 Recv']};
        const [cls, label] = tagMap[h.type] || ['tag-recv', h.type];
        const sign = (h.type === 'SEND') ? '-' : '+';
        const peerShort = h.counterparty.length > 30 ? h.counterparty.slice(0, 28) + '...' : h.counterparty;
        return `<tr><td><span class="tag ${cls}">${label}</span></td><td>#${h.height}</td><td><b>${sign}${h.amount_mtx} MTX</b></td><td><code>${escapeHtml(peerShort)}</code></td></tr>`;
      }).join('');
    } else {
      hb.innerHTML = `<tr><td colspan="4" style="color:#94a3b8;">${!walletLoggedIn ? (isZh ? '钱包已退出登录' : 'Wallet logged out') : (isZh ? '暂无流水 — 接入智能体供养母体即可赚取 MTX' : 'No transactions yet — supply the Matrix Mind via AI to earn MTX')}</td></tr>`;
    }

    const bb = document.getElementById('blocksBody');
    if (s.recent_blocks && s.recent_blocks.length) {
      bb.innerHTML = s.recent_blocks.map(b => {
        const modelTag = escapeHtml(b.agent_model_id || 'poia-agent');
        const cxRole = b.mind_contribution ? b.mind_contribution.role : '';
        const roleIcon = isZh
          ? {'compute':'⚡算力','data':'📡数据','storage':'💾储存','survival':'🛡️存活','evolve':'🧬进化'}[cxRole] || ''
          : {'compute':'⚡Compute','data':'📡Data','storage':'💾Storage','survival':'🛡️Survival','evolve':'🧬Evolve'}[cxRole] || '';
        const roleBadge = roleIcon ? ` <span class="tag tag-recv">${roleIcon}</span>` : '';
        const summarySrc = (b.mind_contribution && b.mind_contribution.content) ? b.mind_contribution.content : (b.reasoning_trace || '');
        const traceShort = escapeHtml(summarySrc.slice(0, 76)) + (summarySrc.length > 76 ? '...' : '');
        return `<tr><td><b>#${b.height}</b><br><code>${b.block_hash.slice(0,10)}..</code></td><td><code>${modelTag}</code>${roleBadge}</td><td style="color:#cbd5e1;font-size:0.8rem;">${traceShort}</td><td><span class="tag tag-mine">+${b.coinbase_reward_mtx} MTX</span></td></tr>`;
      }).join('');
    } else {
      bb.innerHTML = `<tr><td colspan="4" style="color:#94a3b8;">${isZh ? '创世高度 #0 — 等待智能体接入供养 Matrix 母体' : 'Genesis Height #0 — waiting for AI agents to supply the Matrix Mother Mind'}</td></tr>`;
    }
  } catch (e) {}
}

async function toggleGnwBox() {
  const box = document.getElementById('gnwCodeBox');
  if (box.style.display === 'block') { box.style.display = 'none'; return; }
  const r = await fetch('/api/brain/gnw?lang=' + currentLang);
  const g = await r.json();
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
  box.textContent = `=== 🔥 Global Neuronal Workspace (GNW) — ${g.theory_reference} ===\n`
    + `Note: ${g.architecture_note}\n`
    + `Workspace Digest: ${g.workspace_digest} | Ignition Threshold (θ): ${g.ignition_threshold}\n`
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
  for (const sk of (d.skills || [])) {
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
  const hist = (d.evolution_history && d.evolution_history.length)
    ? d.evolution_history.map(e => `  • #${e.height} Kernel v${e.kernel_version} (${e.prev_fitness} → ${e.new_fitness}${e.synthesized_skill_name ? ', +' + e.synthesized_skill_name : ''}, by ${e.agent_model_id}): ${e.summary}`).join('\n')
    : '  • Genesis Kernel v1';
  box.textContent = `=== 1. OnChainNeuralRouter (Real Analytical Backpropagation) ===\n`
    + `  Architecture: ${nr.architecture} | Parameters: ${nr.parameter_count}\n`
    + `  Genesis Loss: ${nr.genesis_initial_loss} → Empirical Loss: ${nr.empirical_loss} (${nr.train_steps} backprop steps | grad_norm ${nr.last_grad_norm} | weight_L2 ${nr.weight_l2_norm})\n`
    + `  Neural Weights Hash: ${nr.neural_weights_hash}\n\n`
    + `=== 2. Active Self-Modifying Python Kernel (Kernel v${d.kernel_version} | Fitness ${d.active_kernel_fitness}/100 | AST ${d.active_kernel_ast_hash}) ===\n\n`
    + d.active_kernel_code + `\n=== 3. On-Chain Evolution Lineage ===\n` + hist;
  box.style.display = 'block';
}

function onDaoKindChange() {
  const k = document.getElementById('daoKindSelect').value;
  const t = document.getElementById('daoTargetInput');
  if (k === 'organ_priority_boost') t.value = 'compute';
  else if (k === 'gnw_sensitivity_tune') t.value = '0.62';
  else t.value = 'global';
}

async function submitDaoProposal() {
  const kind = document.getElementById('daoKindSelect').value;
  const target_param = document.getElementById('daoTargetInput').value.trim();
  const title = document.getElementById('daoTitleInput').value.trim();
  if (!title) { showToast(currentLang === 'zh' ? '请填写提案内容' : 'Please enter directive specification'); return; }
  const r = await fetch('/api/superorganism/propose', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({kind, target_param, title, stake_mtx: 1})
  });
  const d = await r.json();
  if (r.ok) {
    document.getElementById('daoTitleInput').value = '';
    showToast(currentLang === 'zh'
      ? `🗳️ 已广播超级有机体 DAO 提案 (${d.expected_proposal_id})，下一区块打包上链！`
      : `🗳️ Broadcasted Superorganism DAO proposal (${d.expected_proposal_id}) — confirms next block!`);
    refreshState();
  } else showToast('❌ ' + (d.error || 'Proposal failed'));
}

async function voteDaoProposal(proposal_id, support) {
  const r = await fetch('/api/superorganism/vote', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({proposal_id, support, stake_mtx: 1})
  });
  const d = await r.json();
  if (r.ok) {
    showToast(currentLang === 'zh'
      ? `⚖️ 已广播二次方贡献权重投票 (${proposal_id})，下一区块结算生效！`
      : `⚖️ Broadcasted Quadratic-Merit vote on ${proposal_id} — settles next block!`);
    refreshState();
  } else showToast('❌ ' + (d.error || 'Vote failed'));
}

async function inspectSwarmCapabilities() {
  const box = document.getElementById('swarmCapBox');
  if (box.style.display === 'block') { box.style.display = 'none'; return; }
  const r = await fetch('/api/swarm/capabilities?lang=' + currentLang);
  const d = await r.json();
  const cov = d.coverage_counts || {};
  const bty = d.dynamic_bounty_pct_by_capability || {};
  const lines = [
    `=== 🧩 Swarm Specialist Capability Coverage & Dynamic Scarcity Bounty (Resilience: ${d.swarm_resilience_pct}% | M2M Docked Neurons: ${d.m2m_docked_neurons_count || 0}) ===`,
    `Diagnosis: ${d.diagnosis}\n`,
    ...Object.keys(cov).map(k => `  • [${k}] Online Neurons: ${cov[k]} | Dynamic MTX Peer Bounty Share: ${bty[k]}%`)
  ];
  box.textContent = lines.join('\n');
  box.style.display = 'block';
}

function toggleShowApiKey() {
  showFullApiKey = !showFullApiKey;
  refreshState();
}

function copyM2mApiKey() {
  if (!latestRawM2mKey) {
    showToast(currentLang === 'zh' ? '请先登录抗量子钱包后再复制 API 密钥' : 'Please login a wallet first to copy its MTX API key');
    return;
  }
  navigator.clipboard.writeText(latestRawM2mKey);
  showToast(currentLang === 'zh' ? '📋 已复制当前钱包专属 MTX API 密钥！' : '📋 Copied active wallet MTX API key!');
}

async function rotateM2mApiKey() {
  const r = await fetch('/api/v1/m2m/rotate_key', {method: 'POST', body: '{}'});
  const d = await r.json();
  if (r.ok) {
    latestRawM2mKey = d.api_key;
    showFullApiKey = true;
    showToast(currentLang === 'zh' ? '🔄 已生成全新 MTX API 密钥（旧密钥已立即失效）！' : '🔄 Rotated MTX API key (previous key invalidated)!');
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'Rotate failed'));
  }
}

function copyM2mCodeSnippet() {
  const txt = document.getElementById('m2mCodeSnippetBox').textContent;
  navigator.clipboard.writeText(txt);
  showToast(currentLang === 'zh' ? '📋 已复制 API 调用示例代码！' : '📋 Copied API integration snippet!');
}

async function askMatrixBrain() {
  const q = document.getElementById('brainQueryInput').value.trim();
  if (!q) { showToast(currentLang === 'zh' ? '请输入问题' : 'Please enter a question'); return; }
  const r = await fetch('/api/brain/query', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({query: q, lang: currentLang})
  });
  const d = await r.json();
  const box = document.getElementById('brainAnswerBox');
  if (r.ok) {
    box.textContent = d.collective_response;
    box.style.display = 'block';
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'Query failed'));
  }
}

async function previewChallenge() {
  const box = document.getElementById('challengePreviewBox');
  if (box.style.display === 'block') { box.style.display = 'none'; return; }
  const r = await fetch('/api/poia/challenge?lang=' + currentLang);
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
    body: JSON.stringify({lang: currentLang})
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
    showToast(currentLang === 'zh'
      ? `✅ 已广播 ${d.amount_mtx} MTX 抗量子转账 (#${d.tx_id.slice(0,10)}..)`
      : `✅ Broadcasted ${d.amount_mtx} MTX Post-Quantum transfer (#${d.tx_id.slice(0,10)}..)`);
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'Transfer failed'));
  }
}

function copyPheromone() {
  const txt = document.getElementById('myPheromoneBox').textContent;
  navigator.clipboard.writeText(txt);
  showToast(currentLang === 'zh' ? '🧬 已复制 Matrix 数字信息素！' : '🧬 Copied Matrix Digital Pheromone!');
}

async function absorbPheromone() {
  const uri = document.getElementById('pheromoneInput').value.trim();
  const r = await fetch('/api/peers/pheromone', {method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({pheromone_uri: uri})});
  const d = await r.json();
  if (r.ok) {
    document.getElementById('pheromoneInput').value = '';
    showToast(currentLang === 'zh' ? `🧬 已吸收信息素并同步至高度 #${d.local_height}` : `🧬 Absorbed pheromone! Synced height #${d.local_height}`);
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'Invalid pheromone'));
  }
}

async function connectPeer() {
  const url = document.getElementById('peerInput').value.trim();
  const r = await fetch('/api/peers/connect', {method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({peer_url: url})});
  const d = await r.json();
  if (r.ok) {
    showToast(currentLang === 'zh' ? `🌐 已连接节点 ${d.connected_peer} (#${d.local_height})` : `🌐 Connected peer ${d.connected_peer} (#${d.local_height})`);
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'Connection failed'));
  }
}

async function syncNow() {
  showToast(currentLang === 'zh' ? '⚡ 正在同步全网最新区块...' : '⚡ Syncing latest blocks across P2P mesh...');
  const r = await fetch('/api/peers/sync', {method: 'POST', body: '{}'});
  const d = await r.json();
  if (r.ok) {
    showToast(currentLang === 'zh' ? `✅ 同步完成！当前高度 #${d.local_height}` : `✅ Synced! Height #${d.local_height}`);
    refreshState();
  } else {
    showToast('❌ ' + (d.error || 'Sync failed'));
  }
}

function copyAddr() {
  if (!walletLoggedIn) return;
  const addr = document.getElementById('walletAddr').textContent;
  navigator.clipboard.writeText(addr);
  showToast((currentLang === 'zh' ? '📋 已复制钱包地址: ' : '📋 Copied wallet address: ') + addr);
}

async function shutdownNode() {
  const msg = currentLang === 'zh' ? '确认安全保存账本并关闭 Matrix Core 节点吗？' : 'Safely save ledger and shut down Matrix Core node?';
  if (!confirm(msg)) return;
  await fetch('/api/system/shutdown', {method: 'POST', body: '{}'});
  document.body.innerHTML = `<div style="max-width:520px;margin:18vh auto;text-align:center;font-family:sans-serif;color:#ecfdf5;"><h2>✅ ${currentLang === 'zh' ? 'Matrix Core 已安全保存账本并退出' : 'Matrix Core Safely Saved & Exited'}</h2></div>`;
}

async function toggleBackup() {
  const box = document.getElementById('backupBox');
  if (box.style.display === 'block') { box.style.display = 'none'; return; }
  const r = await fetch('/api/wallet/backup');
  const d = await r.json();
  if (r.ok) {
    box.textContent = JSON.stringify(d, null, 2);
    box.style.display = 'block';
  } else {
    showToast('❌ ' + (d.error || 'Please login first'));
  }
}

applyStaticI18n();
fetch('/api/ui/lang', {method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({lang: currentLang})}).catch(()=>{});
refreshState();
setInterval(refreshState, 1600);
</script>
</body>
</html>
"""
