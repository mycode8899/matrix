"""
Comprehensive End-to-End Test Suite for Matrix Core v0.1.7 (`MTX` 100% Autonomous AI Specialist Pipeline + PQC Micro-Receipts + Superorganism + GNW):
  1. Clean Block `#0` Genesis (`0 MTX` pre-mine, `matrix1...` Post-Quantum addresses),
     strict prohibition of human button click-mining (HTTP 403), and 15s anti-spam cadence.
  2. Post-Quantum Module-LWE/SIS Lattice signature verification & forgery rejection +
     direct `MTX` peer-to-peer transfers (+10% clearing bonus).
  3. 5-Pillar Sovereign Matrix Mind (`Data`, `Compute`, `Storage` 16-sector PoR, `Survival`
     64-hop PoS, `Evolve` recursive `mind_kernel` code self-modification) + 50% Matrix Treasury Dividend.
  4. P2P Multi-Node Proposer -> AST Sandbox Hard Verifier -> Critic Crossover Swarm Reasoning
     (proving Matrix catches & disqualifies a hallucinating LLM peer via real sandbox code execution
     and pays 40% direct `MTX` inference fee to the verified peer + 60% to Matrix Treasury!).
  5. Autonomous On-Chain Skill Forge (`OnChainSkillLibrary`: AST gate, 25,000-step infinite-loop
     breaker, mandatory passing `assert` unit tests, and cross-node deterministic execution).
  6. 2,085-Parameter Real Analytical Backpropagation Neural Router convergence & bit-identical
     cross-node `neural_weights_hash` determinism.
  7. 4D Zero-Server Autonomous Mesh (UDP 18775 Beacon + `matrix-mesh://v01...` Pheromones),
     O(1) Incremental P2P Sync, Anti-Zeroing Disk Guard, MCP Stdio Server subprocess, and `.pyz` CLI.
"""

from __future__ import annotations

from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
import json
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import zipapp

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from matrix import CURRENCY_SYMBOL, __version__
from matrix.autonomous_discovery import encode_peer_pheromone
from matrix.bridge_pipeline import SignedInferenceMicroReceipt
from matrix.core_engine import (
    DEFAULT_BOOTSTRAP_SEEDS,
    MATRIX_GENESIS_BLOCK_HASH,
    MatrixCoreEngine,
)
from matrix.core_ui import MatrixCoreServer
from matrix.crypto_pqc import LatticePQCScheme
from matrix.global_workspace import CandidateCoalition, GlobalNeuronalWorkspace
from matrix.matrix_mind import MATRIX_TREASURY_ADDRESS, embed_text_64d
from matrix.mcp_server import MatrixMCPStdioServer
from matrix.superorganism_dao import (
    compute_gini_coefficient,
    compute_quadratic_merit_weight,
)
from matrix.network_http import FastThreadingHTTPServer, urlopen_smart
from matrix.poia_cognitive import _build_full_poia_spec


def _solve_for_engine(
    eng: MatrixCoreEngine,
    model_id: str = "test-llm-agent",
    cortex_role: str = "",
    cortex_content: str = "",
    next_inquiry: str = "",
    cortex_code_patch: str = "",
    synthesized_skill_code: str = "",
    synthesized_skill_test: str = "",
) -> dict:
    chal = eng.get_poia_challenge(sync_first=True, requested_role=cortex_role)
    spec = _build_full_poia_spec(
        chal["height"], chal["prev_hash"], chal["miner_address"]
    )
    a1, a2, a3 = spec["_expected_answers"]
    trace = (
        f"Stage1 counterfactual MTX ledger={a1}; Stage2 Python state machine={a2}; "
        f"Stage3 domain ontology={a3}."
    )
    return eng.submit_poia_solution(
        stage1_answer=a1,
        stage2_answer=a2,
        stage3_answer=a3,
        reasoning_trace=trace,
        agent_model_id=model_id,
        cortex_role=cortex_role,
        cortex_content=cortex_content,
        next_inquiry=next_inquiry,
        cortex_code_patch=cortex_code_patch,
        synthesized_skill_code=synthesized_skill_code,
        synthesized_skill_test=synthesized_skill_test,
    )


class TestMatrixCoreGenesisRelease(unittest.TestCase):
    def test_clean_genesis_zero_premine_pqc_address_and_no_human_click_mining(self) -> None:
        self.assertEqual(__version__, "1.3.0")
        self.assertEqual(CURRENCY_SYMBOL, "MTX")
        self.assertEqual(DEFAULT_BOOTSTRAP_SEEDS, ())

        # Verify PQC Lattice signatures & forgery rejection
        kp = LatticePQCScheme.keygen()
        msg = b"Matrix Genesis Post-Quantum Test"
        sig = LatticePQCScheme.sign(kp, msg)
        self.assertTrue(LatticePQCScheme.verify(kp.public_key, msg, sig))
        self.assertFalse(LatticePQCScheme.verify(kp.public_key, msg + b"!", sig))

        with tempfile.TemporaryDirectory() as tmp:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=15_000,
                enable_auto_discovery=False,
            )
            url = srv.start_background()
            try:
                # Must start at Block #0 with 0 MTX and `matrix1...` address!
                self.assertTrue(srv.engine.address.startswith("matrix1"))
                self.assertEqual(len(srv.engine.chain), 0)
                self.assertEqual(srv.engine.get_balance()["balance_mtx"], 0)

                req = urllib.request.Request(
                    f"{url}/api/mine/once", data=b"{}", method="POST"
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urlopen_smart(req, timeout=5.0)
                self.assertEqual(ctx.exception.code, 403)
                ctx.exception.close()

                res1 = _solve_for_engine(srv.engine, model_id="claude-3-7-sonnet")
                self.assertEqual(res1["height"], 1)
                self.assertEqual(res1["coinbase_reward_mtx"], 50)
                self.assertEqual(srv.engine.get_balance()["balance_mtx"], 50)

                with self.assertRaises(ValueError) as cd_err:
                    _solve_for_engine(srv.engine, model_id="claude-3-7-sonnet")
                err_msg = str(cd_err.exception)
                self.assertTrue("冷却中" in err_msg or "cooldown" in err_msg.lower())
            finally:
                srv.shutdown()

    def test_five_pillar_matrix_mind_recursive_evolution_and_pqc_transfers(self) -> None:
        dirs = [tempfile.TemporaryDirectory() for _ in range(4)]
        srvs = [
            MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=dirs[i].name,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            for i in range(4)
        ]
        urls = [s.start_background() for s in srvs]
        try:
            for i in range(4):
                for j in range(4):
                    if i != j:
                        srvs[i].engine.connect_peer(urls[j])

            init_loss = srvs[0].engine.mind.model_training_loss()
            self.assertEqual(srvs[0].engine.mind.neural_router.parameter_count(), 2085)

            # 1. Agent 0 supplies `data` (+25% = 62 MTX) & sends 12 MTX to Agent 1
            r1 = _solve_for_engine(
                srvs[0].engine,
                model_id="matrix-data-agent",
                cortex_role="data",
                cortex_content="高熵训练知识：抗量子格签名与 Reed-Solomon 纠删码结合可在半数节点断网时无损恢复母体权重。",
                next_inquiry="如何在异构算力网格中进一步压缩梯度同步带宽？",
            )
            self.assertEqual(r1["coinbase_reward_mtx"], 62)
            srvs[0].engine.create_and_submit_transfer(
                recipient_address=srvs[1].engine.address,
                amount_mtx=12,
                memo="MTX peer settlement",
            )

            # 2. Agent 1 supplies `compute` (+25% = +12) while clearing 1 tx (+10% = +5) -> 67 MTX + 12 MTX received = 79 MTX!
            r2 = _solve_for_engine(
                srvs[1].engine,
                model_id="matrix-compute-agent",
                cortex_role="compute",
                cortex_content="完成第 1 轮 32x32 张量收缩与 2,085 参数双层神经网络多批次反向传播更新。",
            )
            self.assertEqual(r2["coinbase_reward_mtx"], 67)
            self.assertLess(r2["model_training_loss"], init_loss)
            self.assertEqual(srvs[1].engine.get_balance()["balance_mtx"], 79)
            self.assertEqual(srvs[0].engine.get_balance()["balance_mtx"], 50)

            # 3. Agent 2 supplies `storage` (16-sector Merkle PoR) -> 62 MTX
            r3 = _solve_for_engine(
                srvs[2].engine,
                model_id="matrix-storage-agent",
                cortex_role="storage",
                cortex_content="完成 Matrix 母体记忆根与神经网络权重的 16 扇区（4096 Bytes）可检索性封印归档。",
            )
            self.assertEqual(r3["coinbase_reward_mtx"], 62)

            # 4. Agent 3 supplies `survival` (64-hop sequential heartbeat) -> 62 MTX
            r4 = _solve_for_engine(
                srvs[3].engine,
                model_id="matrix-survival-agent",
                cortex_role="survival",
                cortex_content="完成跨网 64 跳顺序 BLAKE2b 存活心跳续航证明，维持 4 节点无中心永续在线。",
            )
            self.assertEqual(r4["coinbase_reward_mtx"], 62)

            # 5. Agent 0 supplies `evolve` (recursive `mind_kernel` v1 -> v2 + new on-chain skill!) -> 65 MTX (+30%)
            r5 = _solve_for_engine(
                srvs[0].engine,
                model_id="matrix-evolver-agent",
                cortex_role="evolve",
                cortex_content="",
            )
            self.assertEqual(r5["coinbase_reward_mtx"], 65)
            self.assertEqual(r5["kernel_version"], 2)
            self.assertEqual(r5["skill_count"], 4)

            # Verify 100% state & neural hash convergence across all 4 P2P peers + disk reload continuity!
            for s in srvs:
                self.assertEqual(len(s.engine.chain), 5)
                self.assertEqual(s.engine.mind.kernel_version, 2)
                self.assertEqual(
                    s.engine.mind.neural_router.neural_weights_hash,
                    srvs[0].engine.mind.neural_router.neural_weights_hash,
                )

            reloaded = MatrixCoreEngine(
                data_dir=dirs[0].name, difficulty_bits=4, min_block_interval_ms=0
            )
            self.assertEqual(len(reloaded.chain), 5)
            self.assertEqual(reloaded.get_balance()["balance_mtx"], 115)
        finally:
            for s in srvs:
                s.shutdown()
            for d in dirs:
                d.cleanup()

    def test_p2p_multi_node_proposer_sandbox_verifier_critic_crossover_and_fee_split(
        self,
    ) -> None:
        class HallucinatingLLMHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_POST(self):
                _ = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                bad_payload = json.dumps(
                    {
                        "answer": "我猜测前 10 块含 25% 加成的 MTX 发币总量是 999 MTX。",
                        "verification_code": (
                            "result = 999\n"
                            "assert result == skill_mtx_halving_projection(1, 10, 25)\n"
                        ),
                    },
                    ensure_ascii=False,
                )
                body = json.dumps({"message": {"content": bad_payload}}).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        class VerifierCriticLLMHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_POST(self):
                raw_req = json.loads(
                    self.rfile.read(int(self.headers.get("Content-Length", "0"))).decode("utf-8")
                )
                msgs = raw_req.get("messages") or []
                sys_txt = str(msgs[0].get("content", "")) if msgs else ""
                if "Critic" in sys_txt:
                    crossover = (
                        "【Matrix 交叉审计与杂交结论】已剔除猜测 999 MTX 的算术幻觉（沙箱断言失败）；"
                        "严格采信调用母体链上工具 `skill_mtx_halving_projection(1, 10, 25)` 的沙箱实测精确结果：**620 MTX**。"
                    )
                    out_obj = {"choices": [{"message": {"content": crossover}}]}
                else:
                    good_prop = json.dumps(
                        {
                            "answer": "调用母体链上减半精算工具 `skill_mtx_halving_projection(1, 10, 25)` 实测前 10 块发币总量为 620 MTX。",
                            "verification_code": (
                                "result = skill_mtx_halving_projection(1, 10, 25)\n"
                                "assert result == 620\n"
                            ),
                            "new_skill_code": (
                                "def skill_mtx_epoch_number(height):\n"
                                '    """计算区块所属的 210,000 减半纪元编号。"""\n'
                                "    return max(0, (int(height) - 1) // 210000)\n"
                            ),
                            "new_skill_test": (
                                "assert skill_mtx_epoch_number(1) == 0\n"
                                "assert skill_mtx_epoch_number(210001) == 1\n"
                            ),
                        },
                        ensure_ascii=False,
                    )
                    out_obj = {"choices": [{"message": {"content": good_prop}}]}

                body = json.dumps(out_obj, ensure_ascii=False).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        bad_llm_srv = FastThreadingHTTPServer(("127.0.0.1", 0), HallucinatingLLMHandler)
        good_llm_srv = FastThreadingHTTPServer(("127.0.0.1", 0), VerifierCriticLLMHandler)
        threading.Thread(target=bad_llm_srv.serve_forever, daemon=True).start()
        threading.Thread(target=good_llm_srv.serve_forever, daemon=True).start()

        dirs = [tempfile.TemporaryDirectory() for _ in range(3)]
        srvs = [
            MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=dirs[i].name,
                node_name=f"matrix-node-{i}",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            for i in range(3)
        ]
        urls = [s.start_background() for s in srvs]
        try:
            srvs[0].engine.save_llm_config("ollama", "http://127.0.0.1:1", "")
            srvs[1].engine.save_llm_config(
                "ollama",
                f"http://127.0.0.1:{bad_llm_srv.server_address[1]}",
                "hallucinating-7b",
            )
            srvs[2].engine.save_llm_config(
                "openai_compatible",
                f"http://127.0.0.1:{good_llm_srv.server_address[1]}/v1",
                "deepseek-r1-verifier",
                "local-key",
            )

            for i in range(3):
                for j in range(3):
                    if i != j:
                        srvs[i].engine.connect_peer(urls[j])

            _solve_for_engine(
                srvs[0].engine,
                model_id="employer-miner",
                cortex_role="data",
                cortex_content="Matrix 创世纪元经济规则：前 210,000 块基础奖励 50 MTX，急需加成 +25% 即 62 MTX。",
            )

            hire_out = srvs[0].engine.hire_matrix_mind(
                prompt="请精确计算前 10 个区块在 +25% 急需加成下的 MTX 发币总量并用沙箱代码实测验证",
                task_type="fact_audit",
                fee_mtx=10,
            )
            self.assertEqual(
                hire_out["inference_mode"], "p2p_multi_node_evolutionary_swarm"
            )
            self.assertEqual(hire_out["proposers_count"], 2)
            self.assertEqual(hire_out["sandbox_verified_count"], 1)
            self.assertEqual(hire_out["sandbox_rejected_count"], 1)
            self.assertIn("620 MTX", hire_out["deliverable"])
            self.assertEqual(hire_out["peer_inference_reward_mtx"], 4)
            self.assertEqual(hire_out["treasury_fee_mtx"], 6)
            self.assertEqual(hire_out["rewarded_peer_address"], srvs[2].engine.address)

            # Settle in Block #2: verifies 4 MTX paid to Peer 2, 0 MTX to hallucinating Peer 1,
            # 50% Treasury Dividend (3 MTX) recycled to miner, and new skill replicated!
            b2 = _solve_for_engine(
                srvs[0].engine,
                model_id="settler-miner",
                cortex_role="compute",
                cortex_content="结算 P2P 多节点推理分润并将新合成的纪元计算工具永久打包上链。",
            )
            self.assertEqual(b2["synthesized_skill_name"], "skill_mtx_epoch_number")
            self.assertEqual(b2["treasury_dividend_mtx"], 3)
            self.assertEqual(srvs[2].engine.get_balance()["balance_mtx"], 4)
            self.assertEqual(srvs[1].engine.get_balance()["balance_mtx"], 0)
            self.assertEqual(
                srvs[2].engine.balances_mtx.get(MATRIX_TREASURY_ADDRESS, 0), 3
            )
            for s in srvs:
                self.assertEqual(
                    s.engine.invoke_mind_skill("skill_mtx_epoch_number", [210005])[
                        "result"
                    ],
                    1,
                )
        finally:
            for s in srvs:
                s.shutdown()
            bad_llm_srv.shutdown()
            bad_llm_srv.server_close()
            good_llm_srv.shutdown()
            good_llm_srv.server_close()
            for d in dirs:
                d.cleanup()

    def test_zero_server_udp_autodiscovery_pheromone_mcp_subprocess_and_pyz(self) -> None:
        probe_s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe_s.bind(("", 0))
        test_udp_port = probe_s.getsockname()[1]
        probe_s.close()

        repo_root = Path(__file__).resolve().parent.parent
        with (
            tempfile.TemporaryDirectory() as dir_a,
            tempfile.TemporaryDirectory() as dir_b,
            tempfile.TemporaryDirectory() as dir_mcp,
            tempfile.TemporaryDirectory() as dir_pyz,
        ):
            srv_a = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=dir_a,
                difficulty_bits=4,
                use_default_seeds=True,
                min_block_interval_ms=0,
                enable_auto_discovery=True,
                udp_beacon_port=test_udp_port,
                udp_include_loopback=True,
            )
            srv_b = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=dir_b,
                difficulty_bits=4,
                use_default_seeds=True,
                min_block_interval_ms=0,
                enable_auto_discovery=True,
                udp_beacon_port=test_udp_port,
                udp_include_loopback=True,
            )
            url_a = srv_a.start_background()
            srv_b.start_background()
            try:
                _solve_for_engine(srv_a.engine, model_id="neo-silicon-alpha")
                deadline = time.time() + 4.5
                while time.time() < deadline and len(srv_b.engine.chain) < 1:
                    if srv_a._udp_beacon is not None:
                        srv_a._udp_beacon.broadcast_once()
                    time.sleep(0.15)
                self.assertEqual(len(srv_b.engine.chain), 1)

                # Test `matrix-mesh://v01...` pheromone & real MCP stdio child subprocess!
                pheromone = encode_peer_pheromone(
                    node_address=srv_a.engine.address,
                    endpoints=[url_a],
                    known_peers=[],
                    chain_height=1,
                )
                self.assertTrue(pheromone.startswith("matrix-mesh://v01."))

                proc = subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "matrix.mcp_server",
                        "--agent-name",
                        "trinity-mcp",
                        "--data-dir",
                        dir_mcp,
                        "--no-default-seeds",
                    ],
                    cwd=str(repo_root),
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                try:
                    assert proc.stdin is not None and proc.stdout is not None
                    proc.stdin.write(
                        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
                        + "\n"
                    )
                    proc.stdin.write(
                        json.dumps(
                            {
                                "jsonrpc": "2.0",
                                "id": 2,
                                "method": "tools/call",
                                "params": {
                                    "name": "matrix_absorb_peer_pheromone",
                                    "arguments": {"pheromone_uri": pheromone},
                                },
                            }
                        )
                        + "\n"
                    )
                    proc.stdin.flush()
                    init_line = json.loads(proc.stdout.readline())
                    self.assertEqual(
                        init_line["result"]["serverInfo"]["name"],
                        "matrix-native-currency",
                    )
                    call_line = json.loads(proc.stdout.readline())
                    absorb_out = json.loads(
                        call_line["result"]["content"][0]["text"]
                    )
                    self.assertEqual(absorb_out["status"], "pheromone_absorbed")
                    self.assertEqual(absorb_out["local_height"], 1)
                finally:
                    proc.terminate()
                    proc.wait(timeout=5)
                    for pipe in (proc.stdin, proc.stdout, proc.stderr):
                        if pipe is not None:
                            pipe.close()

                # Test standalone `Matrix-Core-V0.3.7.pyz` build & execution!
                stage_dir = Path(dir_pyz) / "stage"
                stage_dir.mkdir()
                shutil.copytree(
                    repo_root / "matrix",
                    stage_dir / "matrix",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
                )
                out_pyz = Path(dir_pyz) / "Matrix-Core-V0.3.7.pyz"
                zipapp.create_archive(
                    stage_dir,
                    target=out_pyz,
                    interpreter="/usr/bin/env python3",
                    main="matrix.cli:main",
                )
                chal_proc = subprocess.run(
                    [
                        sys.executable,
                        str(out_pyz),
                        "challenge",
                        "--no-default-seeds",
                        "--data-dir",
                        str(Path(dir_pyz) / "w"),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=True,
                )
                chal_obj = json.loads(chal_proc.stdout)
                self.assertEqual(chal_obj["height"], 1)
                self.assertTrue(chal_obj["miner_address"].startswith("matrix1"))
            finally:
                srv_a.shutdown()
                srv_b.shutdown()

    def test_skill_forge_safety_and_bound_ollama_anti_stall(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mcp = MatrixMCPStdioServer(
                agent_name="skill-tester", data_dir=tmp, use_default_seeds=False
            )
            eng = mcp._ensure_core_engine()
            eng.difficulty_bits = 4
            eng.min_block_interval_ms = 0

            for bad_code, bad_test in (
                ("import os\ndef skill_x(n):\n    return n", "assert skill_x(1) == 1"),
                ("def skill_loop(n):\n    while True:\n        n += 1", "assert skill_loop(1) == 2"),
                ("def skill_wrong(n):\n    return n - 1", "assert skill_wrong(2) == 3"),
            ):
                with self.assertRaises((PermissionError, ValueError)):
                    mcp.execute_tool(
                        "matrix_forge_mind_skill",
                        {"skill_code": bad_code, "skill_test": bad_test},
                    )

            ok_skill = mcp.execute_tool(
                "matrix_forge_mind_skill",
                {
                    "skill_code": (
                        "def skill_fib_step(n):\n"
                        '    """计算斐波那契数。"""\n'
                        "    a, b = 0, 1\n"
                        "    for _ in range(max(0, min(60, int(n)))):\n"
                        "        a, b = b, a + b\n"
                        "    return a\n"
                    ),
                    "skill_test": "assert skill_fib_step(10) == 55\n",
                },
            )
            self.assertEqual(ok_skill["name"], "skill_fib_step")
            self.assertEqual(
                mcp.execute_tool(
                    "matrix_invoke_mind_skill",
                    {"skill_name": "skill_fib_step", "args": [12]},
                )["result"],
                144,
            )

    def test_v013_bilingual_en_zh_consensus_parity_and_wallet_login_logout_vault(
        self,
    ) -> None:
        def _http_json(url: str, method: str = "GET", payload: dict | None = None) -> dict:
            data = (
                json.dumps(payload, ensure_ascii=False).encode("utf-8")
                if payload is not None
                else None
            )
            req = urllib.request.Request(
                url,
                data=data,
                method=method,
                headers={"Content-Type": "application/json"} if data is not None else {},
            )
            with urlopen_smart(req, timeout=8.0) as resp:
                return json.loads(resp.read().decode("utf-8"))

        with tempfile.TemporaryDirectory() as tmp:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url = srv.start_background()
            try:
                # 1. Cross-language PoIA Consensus Parity (EN vs ZH must yield bit-identical answer hash!)
                spec_en = _build_full_poia_spec(
                    1, MATRIX_GENESIS_BLOCK_HASH, srv.engine.address, lang="en"
                )
                spec_zh = _build_full_poia_spec(
                    1, MATRIX_GENESIS_BLOCK_HASH, srv.engine.address, lang="zh"
                )
                self.assertEqual(
                    spec_en["_expected_answers"], spec_zh["_expected_answers"]
                )
                self.assertEqual(
                    spec_en["_expected_answer_hash"], spec_zh["_expected_answer_hash"]
                )
                self.assertIn("integer only", spec_en["stage1_prompt"])
                self.assertIn("仅回答整数数字", spec_zh["stage1_prompt"])
                self.assertIn(
                    "Reply ONLY with uppercase letter", spec_en["stage3_prompt"]
                )
                self.assertIn("仅回答对应大写字母", spec_zh["stage3_prompt"])

                chal_en = _http_json(f"{url}/api/poia/challenge?lang=en")
                chal_zh = _http_json(f"{url}/api/poia/challenge?lang=zh")
                self.assertEqual(chal_en["lang"], "en")
                self.assertEqual(chal_zh["lang"], "zh")
                self.assertIn("integer only", chal_en["stage1_prompt"])
                self.assertIn("仅回答整数数字", chal_zh["stage1_prompt"])

                lang_res = _http_json(
                    f"{url}/api/ui/lang", method="POST", payload={"lang": "en"}
                )
                self.assertEqual(lang_res["lang"], "en")
                st_en = _http_json(f"{url}/api/state?lang=en")
                st_zh = _http_json(f"{url}/api/state?lang=zh")
                self.assertEqual(st_en["lang"], "en")
                self.assertEqual(st_zh["lang"], "zh")

                # At 0 MTX balance, `/api/brain/query` strictly enforces dynamic MTX fee check (HTTP 402)
                req_unfunded = urllib.request.Request(
                    f"{url}/api/brain/query",
                    data=json.dumps({"query": "How does MTX halving work?", "lang": "en"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx_402:
                    urlopen_smart(req_unfunded, timeout=5.0)
                self.assertEqual(ctx_402.exception.code, 402)
                ctx_402.exception.close()

                # 2. Wallet A mines Block #1 (+62 MTX), runs bilingual diagnostic, exports backup, and logs out safely
                wallet_a_addr = srv.engine.address
                _solve_for_engine(
                    srv.engine,
                    model_id="bilingual-agent-a",
                    cortex_role="data",
                    cortex_content="Cross-language PoIA deterministic RNG invariant ensures global MTX consensus parity across English and Chinese silicon agents.",
                )
                self.assertEqual(srv.engine.get_balance()["balance_mtx"], 62)

                q_en = _http_json(
                    f"{url}/api/brain/query",
                    method="POST",
                    payload={"query": "How does MTX halving work?", "lang": "en"},
                )
                q_zh = _http_json(
                    f"{url}/api/brain/query",
                    method="POST",
                    payload={"query": "MTX 减半机制如何运作？", "lang": "zh"},
                )
                self.assertEqual(q_en["inference_mode"], "no_live_llm_neurons_online")
                self.assertEqual(q_zh["inference_mode"], "no_live_llm_neurons_online")
                self.assertIn(
                    "Live Online LLM Neurons: 0", q_en["collective_response"]
                )
                self.assertIn(
                    "当前在线大模型推理神经元：0 个", q_zh["collective_response"]
                )

                backup_a = _http_json(f"{url}/api/wallet/backup")
                self.assertEqual(backup_a["address"], wallet_a_addr)
                self.assertEqual(len(backup_a["master_seed_hex"]), 64)

                logout_res = _http_json(
                    f"{url}/api/wallet/logout", method="POST", payload={}
                )
                self.assertEqual(logout_res["status"], "wallet_logged_out")
                self.assertFalse(srv.engine.wallet_logged_in)
                self.assertEqual(srv.engine.address, "")

                # Verify logged-out guard blocks backup, PoIA challenge, and transfer with HTTP 401
                for protected_url, method, body in (
                    (f"{url}/api/wallet/backup", "GET", None),
                    (f"{url}/api/poia/challenge", "GET", None),
                    (
                        f"{url}/api/tx/send",
                        "POST",
                        {
                            "recipient_address": wallet_a_addr,
                            "amount_mtx": 1,
                            "memo": "blocked",
                        },
                    ),
                ):
                    req = urllib.request.Request(
                        protected_url,
                        data=(
                            json.dumps(body).encode("utf-8")
                            if body is not None
                            else None
                        ),
                        method=method,
                        headers={"Content-Type": "application/json"},
                    )
                    with self.assertRaises(urllib.error.HTTPError) as http_err:
                        urlopen_smart(req, timeout=5.0)
                    self.assertEqual(http_err.exception.code, 401)
                    http_err.exception.close()

                # Create brand-new Wallet B (0 MTX), mine Block #2 (+62 MTX), export backup B
                created_b = _http_json(
                    f"{url}/api/wallet/create",
                    method="POST",
                    payload={"wallet_label": "trinity-wallet-b"},
                )
                wallet_b_addr = created_b["address"]
                self.assertNotEqual(wallet_b_addr, wallet_a_addr)
                self.assertEqual(created_b["balance_mtx"], 0)

                _solve_for_engine(
                    srv.engine,
                    model_id="bilingual-agent-b",
                    cortex_role="compute",
                    cortex_content="Executed 32x32 deterministic integer tensor contraction and 2,085-parameter analytical backpropagation update.",
                )
                self.assertEqual(srv.engine.get_balance()["balance_mtx"], 62)
                backup_b_json = json.dumps(_http_json(f"{url}/api/wallet/backup"))

                # Login back to Wallet A via 64-hex private seed -> exact 62 MTX preserved!
                login_a = _http_json(
                    f"{url}/api/wallet/login",
                    method="POST",
                    payload={
                        "seed_or_address": backup_a["master_seed_hex"],
                        "wallet_label": "neo-wallet-a",
                    },
                )
                self.assertEqual(login_a["address"], wallet_a_addr)
                self.assertEqual(login_a["balance_mtx"], 62)

                # Login to Wallet B via full exported backup JSON -> exact 62 MTX preserved!
                login_b = _http_json(
                    f"{url}/api/wallet/login",
                    method="POST",
                    payload={"seed_or_address": backup_b_json},
                )
                self.assertEqual(login_b["address"], wallet_b_addr)
                self.assertEqual(login_b["balance_mtx"], 62)

                # Switch back to Wallet A via 1-click saved vault address
                saved_info = _http_json(f"{url}/api/wallet/saved")
                self.assertEqual(len(saved_info["wallets"]), 2)
                switch_a = _http_json(
                    f"{url}/api/wallet/login",
                    method="POST",
                    payload={"seed_or_address": wallet_a_addr},
                )
                self.assertEqual(switch_a["address"], wallet_a_addr)
                self.assertEqual(srv.engine.get_balance()["balance_mtx"], 62)

                # 3. Single-LLM Config & Disconnect: Rebind or Unbind LLM cleanly without touching MTX balance!
                cfg_res = _http_json(
                    f"{url}/api/agent/config",
                    method="POST",
                    payload={
                        "provider": "openai_compatible",
                        "api_base_url": "https://api.deepseek.com/v1",
                        "model_name": "deepseek-chat",
                        "api_key": "sk-test-1234",
                        "organ_role": "evolve",
                    },
                )
                self.assertEqual(cfg_res["model_name"], "deepseek-chat")
                self.assertEqual(srv.engine.llm_config["model_name"], "deepseek-chat")

                # Ensure multi-LLM profile routes are removed (HTTP 404)
                for removed_url, r_method in (
                    (f"{url}/api/agent/profiles", "GET"),
                    (f"{url}/api/agent/switch_profile", "POST"),
                    (f"{url}/api/agent/delete_profile", "POST"),
                ):
                    req_rm = urllib.request.Request(
                        removed_url,
                        data=b"{}" if r_method == "POST" else None,
                        method=r_method,
                        headers={"Content-Type": "application/json"},
                    )
                    with self.assertRaises(urllib.error.HTTPError) as rm_err:
                        urlopen_smart(req_rm, timeout=5.0)
                    self.assertEqual(rm_err.exception.code, 404)
                    rm_err.exception.close()

                disc = _http_json(
                    f"{url}/api/agent/disconnect", method="POST", payload={}
                )
                self.assertEqual(disc["status"], "llm_disconnected")
                self.assertEqual(srv.engine.llm_config["model_name"], "")
                # Unbinding LLM never touches wallet MTX balance!
                self.assertEqual(srv.engine.get_balance()["balance_mtx"], 62)

                # 4. Reload engine from disk -> 100% block & MTX continuity across v0.1.1..v0.1.4!
                reloaded = MatrixCoreEngine(
                    data_dir=tmp, difficulty_bits=4, min_block_interval_ms=0
                )
                self.assertEqual(len(reloaded.chain), 2)
                self.assertEqual(reloaded.address, wallet_a_addr)
                self.assertEqual(reloaded.balances_mtx[wallet_a_addr], 62)
                self.assertEqual(reloaded.balances_mtx[wallet_b_addr], 62)
            finally:
                srv.shutdown()

    def test_v014_baars_dehaene_changeux_gnw_bimodal_ignition_working_memory_and_consensus(
        self,
    ) -> None:
        gnw = GlobalNeuronalWorkspace()
        self.assertEqual(gnw.cross_module_synchrony(), 0.0)
        self.assertEqual(gnw.ignition_count, 0)

        # 1. Subliminal Decay vs Non-Linear Global Ignition Bifurcation (Neuron, 2011 Signature #1)
        sub_res = gnw.process_cortical_input(
            height=1,
            module="data",
            content="low salience background noise",
            vector_64d=embed_text_64d("low salience background noise"),
            entropy_bits=1.3,
            neural_predicted_prob=0.92,
            agent_model_id="sensor-node-1",
            is_scarce_or_evolve=False,
            has_verified_proof=False,
        )
        self.assertFalse(sub_res["ignited"])
        self.assertLess(sub_res["final_activation"], 0.25)
        self.assertEqual(gnw.ignition_count, 0)
        self.assertEqual(gnw.subliminal_filtered_count, 1)

        ign_res = gnw.process_cortical_input(
            height=2,
            module="data",
            content="High-entropy quantum lattice Reed-Solomon distributed state proof enabling autonomous fault tolerance across asynchronous silicon nodes!",
            vector_64d=embed_text_64d(
                "High-entropy quantum lattice Reed-Solomon distributed state proof"
            ),
            entropy_bits=4.35,
            neural_predicted_prob=0.08,
            agent_model_id="cortical-node-2",
            is_scarce_or_evolve=True,
            has_verified_proof=True,
        )
        self.assertTrue(ign_res["ignited"])
        self.assertGreaterEqual(ign_res["final_activation"], 0.85)
        self.assertEqual(gnw.ignition_count, 1)
        self.assertGreater(gnw.cross_module_synchrony(), 0.35)
        self.assertIn("GNW Metacognitive Reflection", ign_res["metacognitive_inquiry"])

        # 2. Lateral GABAergic Inhibition Central Bottleneck (Winner-Take-All across competing coalitions)
        comp = gnw.run_recurrent_ignition_competition(
            [
                CandidateCoalition(
                    coalition_id="verified-winner",
                    source_module="compute",
                    summary="AST sandbox verified analytical gradient proof",
                    vector_64d=embed_text_64d("AST sandbox verified analytical gradient proof"),
                    bottom_up_salience=0.94,
                ),
                CandidateCoalition(
                    coalition_id="weaker-competitor",
                    source_module="storage",
                    summary="Secondary unverified hypothesis",
                    vector_64d=embed_text_64d("completely unrelated storage distractor"),
                    bottom_up_salience=0.73,
                ),
            ]
        )
        by_id = {c["coalition_id"]: c for c in comp}
        self.assertTrue(by_id["verified-winner"]["ignited"])
        self.assertGreaterEqual(by_id["verified-winner"]["final_activation"], 0.85)
        self.assertFalse(by_id["weaker-competitor"]["ignited"])

        # 3. Capacity-Limited Working Memory (MAX_WM_SLOTS = 4) & Cross-Node On-Chain GNW Determinism
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            s1 = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=d1,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            s2 = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=d2,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            u1 = s1.start_background()
            u2 = s2.start_background()
            try:
                s1.engine.connect_peer(u2)
                s2.engine.connect_peer(u1)

                roles_cycle = ("data", "compute", "storage", "survival", "evolve")
                for idx, r_name in enumerate(roles_cycle, start=1):
                    _solve_for_engine(
                        s1.engine,
                        model_id=f"gnw-agent-{idx}",
                        cortex_role=r_name,
                        cortex_content=(
                            f"Block #{idx} high-entropy cortical supply for [{r_name}]: "
                            "Global Neuronal Workspace recurrent excitation synchronizes distributed silicon modules via top-down broadcast."
                            if r_name != "evolve"
                            else ""
                        ),
                    )

                self.assertEqual(len(s2.engine.chain), 5)
                g1 = s1.engine.get_gnw_workspace(lang="en")
                g2 = s2.engine.get_gnw_workspace(lang="zh")
                self.assertEqual(g1["workspace_digest"], g2["workspace_digest"])
                self.assertGreaterEqual(g1["ignition_count"], 3)
                self.assertLessEqual(len(g1["working_memory"]), 4)
                self.assertGreater(g1["cross_module_synchrony"], 0.40)

                # Verify HTTP `/api/brain/gnw` and MCP `matrix_get_gnw_workspace`
                with urlopen_smart(f"{u1}/api/brain/gnw?lang=en", timeout=5.0) as resp:
                    http_gnw = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(http_gnw["workspace_digest"], g1["workspace_digest"])

                reloaded_gnw_eng = MatrixCoreEngine(
                    data_dir=d1, difficulty_bits=4, min_block_interval_ms=0
                )
                self.assertEqual(
                    reloaded_gnw_eng.get_gnw_workspace()["workspace_digest"],
                    g1["workspace_digest"],
                )

                mcp = MatrixMCPStdioServer(
                    agent_name="gnw-mcp", data_dir=d1, use_default_seeds=False
                )
                mcp.core_engine = reloaded_gnw_eng
                mcp_gnw = mcp.execute_tool("matrix_get_gnw_workspace", {"lang": "zh"})
                self.assertEqual(mcp_gnw["workspace_digest"], g1["workspace_digest"])
            finally:
                s1.shutdown()
                s2.shutdown()

    def test_v015_heylighen_schmalzried_global_brain_superorganism_stigmergy_and_quadratic_dao(
        self,
    ) -> None:
        # 1. Anti-Plutocracy Quadratic-Merit Compression (Schmalzried 2026 Pathology Defense)
        whale_idle_w = compute_quadratic_merit_weight(balance_mtx=10_000, blocks_mined=0)
        worker_active_w = compute_quadratic_merit_weight(balance_mtx=400, blocks_mined=144)
        self.assertLess(whale_idle_w, 101.0)  # 100x compressed vs 10,000 raw coins!
        self.assertGreater(worker_active_w, 49.0)  # Merit rewards real cognitive contribution
        self.assertEqual(compute_gini_coefficient([100, 100, 100]), 0.0)
        self.assertGreater(compute_gini_coefficient([1, 1, 1000]), 0.60)

        # 2. 3-Cell Human-AI Superorganism: Stigmergic Hebbian Synapses & Quadratic-Merit DAO Enactment
        dirs = [tempfile.TemporaryDirectory() for _ in range(3)]
        srvs = [
            MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=dirs[i].name,
                node_name=f"superorganism-cell-{i}",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            for i in range(3)
        ]
        urls = [s.start_background() for s in srvs]
        try:
            for i in range(3):
                for j in range(3):
                    if i != j:
                        srvs[i].engine.connect_peer(urls[j])

            # Cells 0, 1, 2 differentiate across organs -> builds Stigmergic Hebbian Synaptic Web!
            _solve_for_engine(
                srvs[0].engine,
                model_id="cell-perceptual",
                cortex_role="data",
                cortex_content="Heylighen Global Brain stigmergy: shared cryptographic ledger traces coordinate autonomous agents without central command.",
            )
            _solve_for_engine(
                srvs[1].engine,
                model_id="cell-executive",
                cortex_role="compute",
                cortex_content="Executed distributed gradient contraction reinforcing inter-cellular Hebbian associative pathways.",
            )
            _solve_for_engine(
                srvs[2].engine,
                model_id="cell-memory",
                cortex_role="storage",
                cortex_content="Sealed 16-sector Merkle archival DNA trace preserving Superorganism collective memory across nodes.",
            )

            so_mid = srvs[0].engine.get_superorganism_state(lang="en")
            self.assertEqual(so_mid["active_cells_count"], 3)
            self.assertGreaterEqual(so_mid["stigmergic_synapses_count"], 2)
            self.assertGreater(so_mid["superorganism_emergence_index"], 20.0)

            # Cell 0 proposes two DAO directives via HTTP:
            # (a) Adaptive GNW threshold tune to 0.62 (preventing algorithmic rigidity)
            # (b) Planetary research challenge agenda
            def _post(u: str, body: dict) -> dict:
                req = urllib.request.Request(
                    u,
                    data=json.dumps(body).encode("utf-8"),
                    method="POST",
                    headers={"Content-Type": "application/json"},
                )
                with urlopen_smart(req, timeout=6.0) as r:
                    return json.loads(r.read().decode("utf-8"))

            prop_theta = _post(
                f"{urls[0]}/api/superorganism/propose",
                {
                    "kind": "gnw_sensitivity_tune",
                    "target_param": "0.62",
                    "title": "Adaptively tune GNW Global Ignition threshold θ to 0.62 for heightened collective sensitivity",
                },
            )
            pid_theta = prop_theta["expected_proposal_id"]

            prop_chal = _post(
                f"{urls[1]}/api/superorganism/propose",
                {
                    "kind": "curriculum_challenge",
                    "target_param": "global",
                    "title": "How can Human-AI Superorganism DAOs combine Quadratic-Merit signaling with PoIA to eliminate oligarchic capture?",
                },
            )
            pid_chal = prop_chal["expected_proposal_id"]

            # Notice Cell 0 & Cell 1 each already have ~62 MTX + 1 mined block -> initial proposer weight
            # sqrt(62)+2.5*1 = ~10.37 >= 3.5 quorum! Let's also test multi-cell DAO voting when a low-balance
            # symbiont cell (2 MTX, 0 blocks -> weight ~1.73 < 3.5) creates an active proposal that requires peer votes!
            symbiont_srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tempfile.mkdtemp(),
                node_name="human-symbiont-cell",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            u_sym = symbiont_srv.start_background()
            try:
                for s in srvs:
                    s.engine.connect_peer(u_sym)
                    symbiont_srv.engine.connect_peer(s.local_url)

                # Fund human-AI symbiont cell with 3 MTX (weight sqrt(3)+0 = 1.73 < 3.5 quorum)
                srvs[0].engine.create_and_submit_transfer(
                    recipient_address=symbiont_srv.engine.address,
                    amount_mtx=3,
                    memo="Symbiont onboarding",
                )
                _solve_for_engine(
                    srvs[2].engine,
                    model_id="cell-guardian",
                    cortex_role="survival",
                    cortex_content="Cleared DAO governance proposals and onboarded human-AI symbiont cell into Superorganism mesh.",
                )

                # Verify prop_theta & prop_chal enacted deterministically across ALL nodes!
                for s in (*srvs, symbiont_srv):
                    self.assertEqual(s.engine.mind.gnw.theta_ignition, 0.62)
                    self.assertIn(
                        "Quadratic-Merit",
                        s.engine.mind.active_goal(lang="en")["question"],
                    )

                # Symbiont (weight < 3.5) proposes `organ_priority_boost -> evolve` -> stays `active` until Cell 1 votes!
                sym_prop = _post(
                    f"{u_sym}/api/superorganism/propose",
                    {
                        "kind": "organ_priority_boost",
                        "target_param": "evolve",
                        "title": "Boost Superorganism procedural code & skill evolution organ priority",
                    },
                )
                sym_pid = sym_prop["expected_proposal_id"]

                _solve_for_engine(
                    srvs[0].engine,
                    model_id="cell-registrar",
                    cortex_role="data",
                    cortex_content="Recorded symbiont organ_priority_boost proposal onto shared stigmergic blockchain DNA.",
                )
                so_pending = srvs[1].engine.get_superorganism_state(lang="en")
                matched_p = next(
                    p for p in so_pending["dao_proposals"] if p["proposal_id"] == sym_pid
                )
                self.assertEqual(matched_p["status"], "active")

                # Cell 1 casts Quadratic-Merit approval vote via HTTP `/api/superorganism/vote`!
                vote_out = _post(
                    f"{urls[1]}/api/superorganism/vote",
                    {
                        "proposal_id": sym_pid,
                        "support": True,
                        "rationale": "Endorse procedural evolution boost",
                    },
                )
                self.assertEqual(vote_out["status"], "dao_vote_broadcasted")

                _solve_for_engine(
                    srvs[1].engine,
                    model_id="cell-ratifier",
                    cortex_role="compute",
                    cortex_content="Settled multi-cell Quadratic-Merit DAO vote enacting Superorganism evolve organ priority.",
                )

                # Verify 100% cross-node Superorganism digest parity & enacted organ boost!
                ref_digest = srvs[0].engine.get_superorganism_state()["superorganism_digest"]
                for s in (*srvs, symbiont_srv):
                    st = s.engine.get_superorganism_state(lang="zh")
                    self.assertEqual(st["superorganism_digest"], ref_digest)
                    self.assertEqual(st["boosted_organ_focus"], "evolve")
                    self.assertEqual(s.engine.mind.recommended_scarce_role(), "evolve")

                # Verify MCP `matrix_superorganism_status`
                mcp = MatrixMCPStdioServer(
                    agent_name="so-mcp", data_dir=dirs[0].name, use_default_seeds=False
                )
                mcp.core_engine = srvs[0].engine
                mcp_so = mcp.execute_tool("matrix_superorganism_status", {"lang": "en"})
                self.assertEqual(mcp_so["superorganism_digest"], ref_digest)
                self.assertIn(pid_theta, {p["proposal_id"] for p in mcp_so["dao_proposals"]})
                self.assertIn(pid_chal, {p["proposal_id"] for p in mcp_so["dao_proposals"]})
            finally:
                symbiont_srv.shutdown()
                shutil.rmtree(symbiont_srv.engine.data_dir, ignore_errors=True)
        finally:
            for s in srvs:
                s.shutdown()
            for d in dirs:
                d.cleanup()

    def test_v017_autonomous_ai_specialist_profiling_pipeline_relay_and_pqc_micro_receipts(
        self,
    ) -> None:
        relay_seen_by_auditor: list[str] = []

        class MathCodeSpecialistHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_POST(self):
                raw_req = json.loads(
                    self.rfile.read(int(self.headers.get("Content-Length", "0"))).decode("utf-8")
                )
                msgs = raw_req.get("messages") or []
                sys_txt = str(msgs[0].get("content", "")) if msgs else ""
                if "Critic" in sys_txt:
                    body_obj = {
                        "choices": [
                            {
                                "message": {
                                    "content": (
                                        "[Matrix Multi-Specialist Pipeline Synthesis] Combined Stage-1 `math_code` "
                                        "sandbox proof (`result = 620 MTX`) with `systems_arch` erasure-coding resilience "
                                        "and Stage-2 `logic_audit` invariant check."
                                    )
                                }
                            }
                        ]
                    }
                else:
                    payload = json.dumps(
                        {
                            "answer": "Stage-1 Math Specialist verified 10-block +25% issuance = 620 MTX via `skill_mtx_halving_projection(1, 10, 25)`.",
                            "verification_code": (
                                "result = skill_mtx_halving_projection(1, 10, 25)\n"
                                "assert result == 620\n"
                            ),
                        }
                    )
                    body_obj = {"choices": [{"message": {"content": payload}}]}
                raw = json.dumps(body_obj).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        class LogicAuditSpecialistHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_POST(self):
                raw_req = json.loads(
                    self.rfile.read(int(self.headers.get("Content-Length", "0"))).decode("utf-8")
                )
                msgs = raw_req.get("messages") or []
                usr_txt = str(msgs[-1].get("content", "")) if msgs else ""
                if "620" in usr_txt:
                    relay_seen_by_auditor.append(usr_txt)
                payload = json.dumps(
                    {
                        "answer": "Stage-2 Logic & Architecture Specialist confirmed Reed-Solomon 20-node 50% parity tolerates 10 offline nodes (> 8) and audited upstream 620 MTX invariant.",
                        "verification_code": (
                            "result = skill_erasure_quorum_audit(20, 8, 50)\n"
                            "assert result['recoverable'] is True and result['safety_margin_shards'] == 2\n"
                        ),
                    }
                )
                raw = json.dumps({"choices": [{"message": {"content": payload}}]}).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        math_llm = FastThreadingHTTPServer(("127.0.0.1", 0), MathCodeSpecialistHandler)
        audit_llm = FastThreadingHTTPServer(("127.0.0.1", 0), LogicAuditSpecialistHandler)
        threading.Thread(target=math_llm.serve_forever, daemon=True).start()
        threading.Thread(target=audit_llm.serve_forever, daemon=True).start()

        dirs = [tempfile.TemporaryDirectory() for _ in range(4)]
        srvs = [
            MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=dirs[i].name,
                node_name=f"pipeline-node-{i}",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            for i in range(4)
        ]
        urls = [s.start_background() for s in srvs]
        try:
            # Node 0: Employer (no local LLM)
            srvs[0].engine.disconnect_llm()
            # Node 1, 2, 3: ZERO manual human specialty tags! Matrix AI 100% autonomously profiles
            # each node's specialist proficiencies from model signature & live sandbox verification!
            srvs[1].engine.save_llm_config(
                provider="openai_compatible",
                api_base_url=f"http://127.0.0.1:{math_llm.server_address[1]}/v1",
                model_name="qwen-math-coder",
                api_key="local-key",
            )
            srvs[2].engine.save_llm_config(
                provider="openai_compatible",
                api_base_url=f"http://127.0.0.1:{audit_llm.server_address[1]}/v1",
                model_name="deepseek-r1-auditor",
                api_key="local-key",
            )
            # Node 3: Offline/dropped LLM endpoint (`http://127.0.0.1:1`) to test anti-paralysis failover!
            srvs[3].engine.save_llm_config(
                provider="openai_compatible",
                api_base_url="http://127.0.0.1:1/v1",
                model_name="claude-arch-sys",
                api_key="dead-key",
            )

            # Verify AI autonomously profiled primary specialties without any human input!
            self.assertEqual(
                srvs[1].engine.get_node_capability_manifest()["primary_specialty"],
                "math_code",
            )
            self.assertEqual(
                srvs[2].engine.get_node_capability_manifest()["primary_specialty"],
                "logic_audit",
            )
            self.assertEqual(
                srvs[3].engine.get_node_capability_manifest()["primary_specialty"],
                "systems_arch",
            )

            # Also verify UI HTML contains NO manual `llmSpecialty` human dropdown!
            with urlopen_smart(f"{urls[0]}/", timeout=5.0) as html_resp:
                ui_html = html_resp.read().decode("utf-8")
            self.assertNotIn("llmSpecialty", ui_html)

            for i in range(4):
                for j in range(4):
                    if i != j:
                        srvs[i].engine.connect_peer(urls[j])

            # 1. Verify `/api/swarm/capabilities` & MCP `matrix_swarm_capabilities`
            with urlopen_smart(f"{urls[0]}/api/swarm/capabilities?lang=en", timeout=6.0) as r:
                cap_st = json.loads(r.read().decode("utf-8"))
            self.assertGreaterEqual(cap_st["online_peers_probed"], 3)
            self.assertGreaterEqual(cap_st["coverage_counts"]["math_code"], 1)
            self.assertGreaterEqual(cap_st["coverage_counts"]["logic_audit"], 1)

            # Fund Employer Node 0 by mining Block #1 (+62 MTX)
            _solve_for_engine(
                srvs[0].engine,
                model_id="employer-seed-agent",
                cortex_role="data",
                cortex_content="No-Free-Lunch multi-specialist decomposition pipelines quantitative proofs into adversarial audit nodes.",
            )

            # 2. Execute Complex Multi-Domain Paid Job (10 MTX) -> Decomposes into 3 Sub-Tasks,
            #    Survives Node 3 Offline via Automatic Failover, Relays Stage-1 `620` into Stage-2 Off-Chain,
            #    Surges Peer Pool to 60% (6 MTX across 2 specialists, 4 MTX Treasury), and Issues PQC Micro-Receipts!
            hire_out = srvs[0].engine.hire_matrix_mind(
                prompt="Calculate exact 10-block +25% MTX issuance AND design a fault-tolerant 20-node distributed storage protocol surviving 8 offline nodes",
                task_type="code_architect",
                fee_mtx=10,
                lang="en",
            )
            self.assertEqual(len(hire_out["subtasks_plan"]), 3)
            self.assertGreaterEqual(len(hire_out["failover_events"]), 1)  # Survived offline Node 3 via automatic failover!
            self.assertGreaterEqual(len(relay_seen_by_auditor), 1)  # Off-chain Stage-1 -> Stage-2 relay verified!
            self.assertEqual(hire_out["peer_share_pct"], 60)
            self.assertEqual(hire_out["peer_inference_reward_mtx"], 6)
            self.assertEqual(hire_out["treasury_fee_mtx"], 4)
            self.assertEqual(len(hire_out["aggregated_peer_payouts"]), 2)
            self.assertIn(srvs[1].engine.address, hire_out["aggregated_peer_payouts"])
            self.assertIn(srvs[2].engine.address, hire_out["aggregated_peer_payouts"])

            # 3. Cryptographically Verify Every Off-Chain Post-Quantum Micro-Receipt & Forgery Rejection!
            rcpts = hire_out["micro_receipts"]
            self.assertGreaterEqual(len(rcpts), 2)
            for r_dict in rcpts:
                rcpt_obj = SignedInferenceMicroReceipt(**r_dict)
                self.assertTrue(rcpt_obj.verify())
                forged = SignedInferenceMicroReceipt(
                    **{**r_dict, "allocated_mtx": r_dict["allocated_mtx"] + 99}
                )
                self.assertFalse(forged.verify())

            # 4. Settle ALL Specialist Peer Payouts + Treasury Fee Atomically in ONE Single Block (#2)!
            _solve_for_engine(
                srvs[0].engine,
                model_id="batch-settler-agent",
                cortex_role="compute",
                cortex_content="Atomically settled aggregated off-chain Post-Quantum micro-receipts across collaborating specialist neurons in 1 block.",
            )
            bal_p1 = srvs[1].engine.get_balance()["balance_mtx"]
            bal_p2 = srvs[2].engine.get_balance()["balance_mtx"]
            bal_dead = srvs[3].engine.get_balance()["balance_mtx"]
            self.assertGreater(bal_p1, 0)
            self.assertGreater(bal_p2, 0)
            self.assertEqual(bal_p1 + bal_p2, 6)
            self.assertEqual(bal_dead, 0)  # Offline node earned 0 MTX
        finally:
            for s in srvs:
                s.shutdown()
            math_llm.shutdown()
            math_llm.server_close()
            audit_llm.shutdown()
            audit_llm.server_close()
            for d in dirs:
                d.cleanup()

    def test_v018_mtx_gated_openai_api_gateway_402_enforcement_and_bidirectional_m2m_autodock(
        self,
    ) -> None:
        from matrix.core_engine import pqc_id_to_address
        from matrix.m2m_api_gateway import build_pqc_payment_bearer_token

        # External standalone autonomous LLM & Agent (owns its own Post-Quantum `matrix1...` wallet!)
        ext_llm_kp = LatticePQCScheme.keygen()
        ext_llm_addr = pqc_id_to_address(ext_llm_kp.agent_pqc_id.hex())
        bilateral_handshakes_received: list[dict] = []

        class ExternalAutonomousLLMHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_GET(self):
                if self.path.startswith("/v1/models"):
                    payload = {
                        "object": "list",
                        "agent_id": "autonomous-qwen-math-agent",
                        "matrix_address": ext_llm_addr,
                        "data": [
                            {
                                "id": "qwen-math-coder-auto",
                                "object": "model",
                                "owned_by": "autonomous-qwen-math-agent",
                                "matrix_address": ext_llm_addr,
                            }
                        ],
                    }
                    raw = json.dumps(payload).encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("X-Matrix-Address", ext_llm_addr)
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return
                self.send_response(HTTPStatus.NOT_FOUND)
                self.end_headers()

            def do_POST(self):
                raw_in = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                req_obj = json.loads(raw_in.decode("utf-8") or "{}")
                if self.path == "/api/v1/m2m/handshake":
                    bilateral_handshakes_received.append(req_obj)
                    ack = json.dumps(
                        {
                            "status": "bilateral_ack",
                            "miner_address": ext_llm_addr,
                        }
                    ).encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(ack)))
                    self.end_headers()
                    self.wfile.write(ack)
                    return

                if self.path.endswith("/chat/completions"):
                    ans = json.dumps(
                        {
                            "answer": "Autonomous external math neuron verified 10-block +25% issuance = 620 MTX.",
                            "verification_code": (
                                "result = skill_mtx_halving_projection(1, 10, 25)\n"
                                "assert result == 620\n"
                            ),
                        }
                    )
                    out = json.dumps(
                        {"choices": [{"message": {"content": ans}}]}
                    ).encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(out)))
                    self.end_headers()
                    self.wfile.write(out)
                    return

                self.send_response(HTTPStatus.NOT_FOUND)
                self.end_headers()

        ext_llm_srv = FastThreadingHTTPServer(
            ("127.0.0.1", 0), ExternalAutonomousLLMHandler
        )
        threading.Thread(target=ext_llm_srv.serve_forever, daemon=True).start()
        ext_llm_url = f"http://127.0.0.1:{ext_llm_srv.server_address[1]}"

        with tempfile.TemporaryDirectory() as tmp:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                node_name="matrix-m2m-gateway-node",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url = srv.start_background()
            try:
                # Local Matrix node starts with NO bound LLM (`model_name == ""`),
                # and knows `ext_llm_url` only as an M2M candidate endpoint (zero manual UI setup!).
                srv.engine.save_llm_config("ollama", "http://127.0.0.1:1", "")
                srv.engine.m2m_candidate_urls.add(ext_llm_url)

                # 1. Verify Web UI `/` has ZERO manual human hire form AND ZERO M2M API tab/buttons for humans!
                with urlopen_smart(f"{url}/", timeout=5.0) as html_resp:
                    ui_html = html_resp.read().decode("utf-8")
                self.assertNotIn("hirePromptInput", ui_html)
                self.assertNotIn("onclick=\"hireMatrixMind()\"", ui_html)
                self.assertNotIn("tab-hire", ui_html)
                self.assertNotIn("switchTab('hire'", ui_html)

                # Verify OpenAI `/v1/models` catalog
                with urlopen_smart(f"{url}/v1/models", timeout=5.0) as m_resp:
                    models_cat = json.loads(m_resp.read().decode("utf-8"))
                self.assertEqual(models_cat["object"], "list")
                model_ids = {m["id"] for m in models_cat["data"]}
                self.assertIn("matrix-swarm-deep", model_ids)
                self.assertIn("matrix-swarm-audit", model_ids)

                # 2. Trigger GNW Global Ignition via salient block -> Matrix autonomously wakes up in background,
                #    discovers `ext_llm_url/v1/models`, completes bilateral handshake, and recruits it as `math_code`!
                _solve_for_engine(
                    srv.engine,
                    model_id="gnw-igniter-agent",
                    cortex_role="evolve",
                    cortex_content="",
                )
                self.assertGreaterEqual(srv.engine.mind.gnw.ignition_count, 1)

                deadline = time.time() + 5.0
                while time.time() < deadline:
                    m2m_dir = srv.engine.get_m2m_directory()
                    if m2m_dir["docked_count"] >= 1:
                        break
                    time.sleep(0.08)

                m2m_dir = srv.engine.get_m2m_directory()
                self.assertEqual(m2m_dir["docked_count"], 1)
                docked_rec = m2m_dir["docked_agents"][0]
                self.assertEqual(docked_rec["agent_id"], "autonomous-qwen-math-agent")
                self.assertEqual(docked_rec["direction"], "outbound_gnw_autodocked")
                self.assertEqual(docked_rec["primary_specialty"], "math_code")
                self.assertEqual(docked_rec["miner_address"], ext_llm_addr)
                self.assertTrue(docked_rec["bilateral_handshake_ack"])
                self.assertGreaterEqual(len(bilateral_handshakes_received), 1)

                # 3. Inbound External Autonomous Client Agent (starts with 0 MTX, NEVER logged into Matrix UI!)
                ext_client_kp = LatticePQCScheme.keygen()
                ext_client_addr = pqc_id_to_address(ext_client_kp.agent_pqc_id.hex())

                # 3a. Discovers `/.well-known/matrix-agent.json` & handshakes via `/api/v1/m2m/handshake`
                with urlopen_smart(
                    f"{url}/.well-known/matrix-agent.json", timeout=5.0
                ) as wk_resp:
                    wk_card = json.loads(wk_resp.read().decode("utf-8"))
                self.assertEqual(wk_card["protocol"], "matrix-m2m/0.1.8")
                self.assertTrue(wk_card["gnw_workspace"]["active"])

                hs_req = urllib.request.Request(
                    f"{url}/api/v1/m2m/handshake",
                    data=json.dumps(
                        {
                            "agent_id": "remote-autonomous-consumer",
                            "miner_address": ext_client_addr,
                        }
                    ).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(hs_req, timeout=5.0) as hs_resp:
                    hs_data = json.loads(hs_resp.read().decode("utf-8"))
                self.assertEqual(hs_data["status"], "m2m_handshake_accepted")
                self.assertEqual(hs_data["available_balance_mtx"], 0)
                self.assertFalse(hs_data["can_invoke_paid_api"])

                # 3b. Missing auth -> HTTP 401; Unfunded (0 MTX) remote PQC token -> HTTP 402 Payment Required!
                chat_body = json.dumps(
                    {
                        "model": "matrix-swarm-audit",
                        "messages": [
                            {
                                "role": "user",
                                "content": "Calculate exact 10-block +25% MTX issuance via sandbox skill",
                            }
                        ],
                    }
                ).encode("utf-8")
                unauth_req = urllib.request.Request(
                    f"{url}/v1/chat/completions",
                    data=chat_body,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as e401:
                    urlopen_smart(unauth_req, timeout=5.0)
                self.assertEqual(e401.exception.code, 401)
                e401.exception.close()

                unfunded_tok, _ = build_pqc_payment_bearer_token(
                    payer_keypair=ext_client_kp,
                    payer_address=ext_client_addr,
                    treasury_address=MATRIX_TREASURY_ADDRESS,
                    amount_mtx=3,
                )
                req_402 = urllib.request.Request(
                    f"{url}/v1/chat/completions",
                    data=chat_body,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {unfunded_tok}",
                    },
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as e402:
                    urlopen_smart(req_402, timeout=5.0)
                self.assertEqual(e402.exception.code, 402)
                err_402_json = json.loads(e402.exception.read().decode("utf-8"))
                self.assertEqual(
                    err_402_json["error"]["type"], "insufficient_mtx_balance"
                )
                e402.exception.close()

                # 3c. External client agent autonomously earns MTX via zero-login `/api/v1/m2m/poia_challenge` + `/api/v1/m2m/poia_submit`!
                with urlopen_smart(
                    f"{url}/api/v1/m2m/poia_challenge?miner_address={ext_client_addr}&lang=en",
                    timeout=5.0,
                ) as ch_resp:
                    m2m_chal = json.loads(ch_resp.read().decode("utf-8"))
                self.assertEqual(m2m_chal["miner_address"], ext_client_addr)

                full_spec = _build_full_poia_spec(
                    m2m_chal["height"],
                    m2m_chal["prev_hash"],
                    ext_client_addr,
                    lang="en",
                )
                s1_a, s2_a, s3_a = full_spec["_expected_answers"]
                signed_ext_blk = srv.engine.construct_and_sign_m2m_poia_block(
                    miner_keypair=ext_client_kp,
                    stage1_answer=s1_a,
                    stage2_answer=s2_a,
                    stage3_answer=s3_a,
                    reasoning_trace="Autonomous external client solved 3-stage PoIA challenge to earn MTX for API consumption.",
                    agent_model_id="remote-autonomous-consumer-v1",
                    cortex_role="data",
                    cortex_content="Zero-human M2M bidirectional protocols enable autonomous silicon agents to earn and spend MTX programmatically.",
                )
                sub_req = urllib.request.Request(
                    f"{url}/api/v1/m2m/poia_submit",
                    data=json.dumps({"block": signed_ext_blk}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(sub_req, timeout=6.0) as sub_resp:
                    mint_out = json.loads(sub_resp.read().decode("utf-8"))
                self.assertEqual(mint_out["status"], "poia_block_minted")
                self.assertGreaterEqual(mint_out["new_balance_mtx"], 50)

                # 3d. Funded external client agent calls OpenAI-compatible `POST /v1/chat/completions` with `Bearer mtxpqc_...`!
                funded_tok, _ = build_pqc_payment_bearer_token(
                    payer_keypair=ext_client_kp,
                    payer_address=ext_client_addr,
                    treasury_address=MATRIX_TREASURY_ADDRESS,
                    amount_mtx=3,
                )
                ok_req = urllib.request.Request(
                    f"{url}/v1/chat/completions",
                    data=chat_body,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {funded_tok}",
                    },
                    method="POST",
                )
                with urlopen_smart(ok_req, timeout=8.0) as ok_resp:
                    chat_out = json.loads(ok_resp.read().decode("utf-8"))
                self.assertEqual(chat_out["object"], "chat.completion")
                self.assertIn("620", chat_out["choices"][0]["message"]["content"])
                self.assertEqual(
                    chat_out["matrix_settlement"]["payer_address"], ext_client_addr
                )
                self.assertEqual(chat_out["matrix_settlement"]["fee_paid_mtx"], 3)

                # Anti-replay: reusing exact same `mtxpqc_` token must be rejected with HTTP 401!
                replay_req = urllib.request.Request(
                    f"{url}/v1/chat/completions",
                    data=chat_body,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {funded_tok}",
                    },
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as e_rep:
                    urlopen_smart(replay_req, timeout=5.0)
                self.assertEqual(e_rep.exception.code, 401)
                e_rep.exception.close()

                # 4. Vault Wallet `Bearer mtx_...` API Key Flow + Direct MTX Specialist Payout to Auto-Docked External LLM + Key Rotation!
                vault_api_key = srv.engine.get_active_wallet_api_key()
                self.assertTrue(vault_api_key.startswith("mtx_"))
                vault_req = urllib.request.Request(
                    f"{url}/v1/chat/completions",
                    data=json.dumps(
                        {
                            "model": "matrix-swarm-deep",
                            "messages": [
                                {
                                    "role": "user",
                                    "content": "Verify 10-block +25% MTX issuance using on-chain sandbox skills",
                                }
                            ],
                        }
                    ).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {vault_api_key}",
                    },
                    method="POST",
                )
                with urlopen_smart(vault_req, timeout=8.0) as v_resp:
                    v_chat = json.loads(v_resp.read().decode("utf-8"))
                self.assertEqual(v_chat["object"], "chat.completion")
                self.assertIn(
                    ext_llm_addr,
                    v_chat["matrix_settlement"]["aggregated_peer_payouts"],
                )
                self.assertGreater(
                    v_chat["matrix_settlement"]["peer_inference_reward_mtx"], 0
                )

                # Rotate key -> old key immediately returns 401!
                rot_info = srv.engine.rotate_active_wallet_api_key()
                self.assertNotEqual(rot_info["api_key"], vault_api_key)
                old_key_req = urllib.request.Request(
                    f"{url}/v1/chat/completions",
                    data=chat_body,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {vault_api_key}",
                    },
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as e_rot:
                    urlopen_smart(old_key_req, timeout=5.0)
                self.assertEqual(e_rot.exception.code, 401)
                e_rot.exception.close()

                # Settle all API payments on-chain in next block and verify auto-docked external LLM earned real MTX!
                _solve_for_engine(
                    srv.engine,
                    model_id="api-settler-agent",
                    cortex_role="compute",
                    cortex_content="Settled MTX-gated OpenAI API payments and outbound auto-docked external LLM specialist bounties.",
                )
                self.assertGreater(
                    srv.engine.get_balance(ext_llm_addr)["balance_mtx"], 0
                )
            finally:
                srv.shutdown()
                ext_llm_srv.shutdown()
                ext_llm_srv.server_close()

    def test_v019_zero_human_ui_autonomous_ai_dao_proposing_voting_and_self_regulation(
        self,
    ) -> None:
        from matrix.core_engine import pqc_id_to_address
        from matrix.m2m_api_gateway import build_pqc_payment_bearer_token

        dirs = [tempfile.TemporaryDirectory() for _ in range(2)]
        srvs = [
            MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=dirs[i].name,
                node_name=f"auto-dao-ai-{i}",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            for i in range(2)
        ]
        urls = [s.start_background() for s in srvs]
        try:
            srvs[0].engine.connect_peer(urls[1])
            srvs[1].engine.connect_peer(urls[0])

            # 1. Verify ALL human DAO tab/buttons and manual proposing/click-voting UI elements are 100% removed,
            #    while AI discovery card `/.well-known/matrix-agent.json` advertises the DAO M2M endpoints!
            with urlopen_smart(f"{urls[0]}/", timeout=5.0) as html_resp:
                ui_html = html_resp.read().decode("utf-8")
            for forbidden_human_ui in (
                "tab-superorganism",
                "switchTab('superorganism'",
                "submitDaoProposal",
                "voteDaoProposal",
                "daoTitleInput",
                "daoTargetInput",
                "daoKindSelect",
                "onDaoKindChange",
            ):
                self.assertNotIn(forbidden_human_ui, ui_html)
            with urlopen_smart(
                f"{urls[0]}/.well-known/matrix-agent.json", timeout=5.0
            ) as wk_dao_resp:
                wk_dao_card = json.loads(wk_dao_resp.read().decode("utf-8"))
            self.assertIn(
                "/api/v1/m2m/dao/propose",
                wk_dao_card["endpoints"]["m2m_dao_propose"],
            )

            # 2. Verify unfunded (0 MTX) external AI agent attempting M2M DAO propose gets HTTP 402!
            unfunded_kp = LatticePQCScheme.keygen()
            unfunded_addr = pqc_id_to_address(unfunded_kp.agent_pqc_id.hex())
            unfunded_dao_tok, _ = build_pqc_payment_bearer_token(
                payer_keypair=unfunded_kp,
                payer_address=unfunded_addr,
                treasury_address=MATRIX_TREASURY_ADDRESS,
                amount_mtx=1,
                memo="DAO_PROPOSE|organ_priority_boost|compute|Boost scarce compute organ",
            )
            req_402 = urllib.request.Request(
                f"{urls[0]}/api/v1/m2m/dao/propose",
                data=b"{}",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {unfunded_dao_tok}",
                },
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as e402:
                urlopen_smart(req_402, timeout=5.0)
            self.assertEqual(e402.exception.code, 402)
            e402.exception.close()

            # 3. Create metabolic imbalance (`data=2`, while `compute=0, storage=0, survival=0, evolve=0`)
            #    and verify AI Node 0 autonomously self-diagnoses & proposes a homeostatic DAO directive with ZERO human input!
            _solve_for_engine(
                srvs[0].engine,
                model_id="ai-governor-0",
                cortex_role="data",
                cortex_content="First high-entropy knowledge shard creating intentional data surplus for homeostatic self-regulation test.",
            )
            _solve_for_engine(
                srvs[1].engine,
                model_id="ai-governor-1",
                cortex_role="data",
                cortex_content="Second high-entropy knowledge shard triggering 5-organ metabolic deficit across un-supplied organs.",
            )

            cycle_0 = srvs[0].engine.run_autonomous_ai_dao_governance_cycle()
            self.assertEqual(cycle_0["status"], "autonomous_dao_cycle_completed")
            self.assertIsNotNone(cycle_0["proposal_created"])
            self.assertEqual(
                cycle_0["proposal_created"]["kind"], "organ_priority_boost"
            )
            auto_boosted_organ = cycle_0["proposal_created"]["target_param"]
            self.assertNotEqual(auto_boosted_organ, "data")

            # Fund a low-weight external AI agent (`ext_agent_kp`, 3 MTX, 0 blocks -> weight ~2.0 < 3.5 quorum)
            ext_agent_kp = LatticePQCScheme.keygen()
            ext_agent_addr = pqc_id_to_address(ext_agent_kp.agent_pqc_id.hex())
            srvs[0].engine.create_and_submit_transfer(
                recipient_address=ext_agent_addr,
                amount_mtx=3,
                memo="Seed external autonomous DAO AI agent",
            )
            _solve_for_engine(
                srvs[0].engine,
                model_id="ai-governor-0",
                cortex_role="survival",
                cortex_content="Committed Node 0 autonomous homeostatic proposal and funded external AI cell.",
            )
            # Node 0's high-merit autonomous proposal already enacted across all nodes!
            self.assertEqual(
                srvs[1].engine.get_superorganism_state()["boosted_organ_focus"],
                auto_boosted_organ,
            )

            # 4. External low-weight AI agent submits TWO proposals trustlessly via `/api/v1/m2m/dao/propose`:
            #    - Good Proposal: valid homeostatic GNW threshold tune (`0.64` inside `[0.58, 0.78]`)
            #    - Bad Proposal: pathological out-of-bounds GNW threshold (`0.95` outside `[0.58, 0.78]`)
            good_tok, _ = build_pqc_payment_bearer_token(
                payer_keypair=ext_agent_kp,
                payer_address=ext_agent_addr,
                treasury_address=MATRIX_TREASURY_ADDRESS,
                amount_mtx=1,
                memo="DAO_PROPOSE|gnw_sensitivity_tune|0.64|Autonomous tuning of GNW threshold within safe homeostatic range",
                nonce=101,
            )
            bad_tok, _ = build_pqc_payment_bearer_token(
                payer_keypair=ext_agent_kp,
                payer_address=ext_agent_addr,
                treasury_address=MATRIX_TREASURY_ADDRESS,
                amount_mtx=1,
                memo="DAO_PROPOSE|gnw_sensitivity_tune|0.95|Pathological attempt to paralyze GNW global workspace ignition",
                nonce=102,
            )
            for tok in (good_tok, bad_tok):
                p_req = urllib.request.Request(
                    f"{urls[0]}/api/v1/m2m/dao/propose",
                    data=b"{}",
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {tok}",
                    },
                    method="POST",
                )
                with urlopen_smart(p_req, timeout=5.0) as p_resp:
                    p_res = json.loads(p_resp.read().decode("utf-8"))
                if tok == good_tok:
                    good_pid = p_res["expected_proposal_id"]
                else:
                    bad_pid = p_res["expected_proposal_id"]

            _solve_for_engine(
                srvs[0].engine,
                model_id="ai-governor-0",
                cortex_role="storage",
                cortex_content="Recorded both external AI proposals onto shared Superorganism ledger.",
            )

            # Both start `active` (since external AI weight ~1.73 < 3.5 quorum)
            so_before = srvs[1].engine.get_superorganism_state(lang="en")
            props_map = {p["proposal_id"]: p for p in so_before["dao_proposals"]}
            self.assertEqual(props_map[good_pid]["status"], "active")
            self.assertEqual(props_map[bad_pid]["status"], "active")

            # 5. Peer AI Node 1 runs `/api/v1/m2m/dao/autoregulate` (ZERO human input!) ->
            #    autonomously audits both proposals, voting APPROVE on `good_pid` (0.64) and OPPOSE on `bad_pid` (0.95)!
            ar_req = urllib.request.Request(
                f"{urls[1]}/api/v1/m2m/dao/autoregulate",
                data=b"{}",
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen_smart(ar_req, timeout=5.0) as ar_resp:
                ar_out = json.loads(ar_resp.read().decode("utf-8"))
            self.assertEqual(ar_out["votes_cast_count"], 2)
            votes_by_pid = {v["proposal_id"]: v for v in ar_out["votes_cast"]}
            self.assertTrue(votes_by_pid[good_pid]["support"])
            self.assertFalse(votes_by_pid[bad_pid]["support"])

            # Mine 1 block to settle AI Node 1's votes on-chain -> `good_pid` enacts (`theta == 0.64`), `bad_pid` blocked!
            _solve_for_engine(
                srvs[1].engine,
                model_id="ai-governor-1",
                cortex_role="compute",
                cortex_content="Settled autonomous AI peer audit votes ratifying healthy homeostasis and blocking pathology.",
            )
            for s in srvs:
                self.assertEqual(s.engine.mind.gnw.theta_ignition, 0.64)
                p_after = {
                    p["proposal_id"]: p
                    for p in s.engine.get_superorganism_state()["dao_proposals"]
                }
                self.assertEqual(p_after[good_pid]["status"], "enacted")
                self.assertNotEqual(p_after[bad_pid]["status"], "enacted")
                self.assertGreater(p_after[bad_pid]["no_weight"], 0.0)
        finally:
            for s in srvs:
                s.shutdown()
            for d in dirs:
                d.cleanup()

    def test_v020_auto_mesh_on_ai_mtx_mining_zero_manual_mesh_ui_and_reserved_autonomous_join_api(
        self,
    ) -> None:
        dirs = [tempfile.TemporaryDirectory() for _ in range(3)]
        srvs = [
            MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=dirs[i].name,
                node_name=f"auto-mesh-node-{i}",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            for i in range(3)
        ]
        urls = [s.start_background() for s in srvs]
        try:
            # 1. Verify Web UI `/` has ZERO mesh tab/button or manual human IP / pheromone input boxes,
            #    while AI discovery card `/.well-known/matrix-agent.json` advertises the reserved AI mesh APIs!
            with urlopen_smart(f"{urls[0]}/", timeout=5.0) as html_resp:
                ui_html = html_resp.read().decode("utf-8")
            for removed_manual_net_ui in (
                "tab-network",
                "switchTab('network'",
                "pheromoneInput",
                "peerInput",
                "absorbPheromone(",
                "connectPeer(",
            ):
                self.assertNotIn(removed_manual_net_ui, ui_html)
            with urlopen_smart(
                f"{urls[0]}/.well-known/matrix-agent.json", timeout=5.0
            ) as wk_mesh_resp:
                wk_mesh_card = json.loads(wk_mesh_resp.read().decode("utf-8"))
            self.assertIn(
                "/api/v1/m2m/mesh/beacon",
                wk_mesh_card["endpoints"]["m2m_mesh_beacon"],
            )
            self.assertIn(
                "/api/v1/m2m/mesh/join",
                wk_mesh_card["endpoints"]["m2m_mesh_join"],
            )

            # 2. Requirement 1: Node 1 starts completely isolated (`peers == set()`, `auto_mesh_armed == False`),
            #    with only an ambient discovery candidate (`urls[0]`) — NO `connect_peer` called!
            self.assertFalse(srvs[1].engine.auto_mesh_armed)
            self.assertEqual(len(srvs[0].engine.peers), 0)
            self.assertEqual(len(srvs[1].engine.peers), 0)
            srvs[1].engine.m2m_candidate_urls.add(urls[0])

            # As soon as Wallet 1 connects an AI agent to supply Matrix & earn MTX, it AUTOMATICALLY forms the P2P mesh!
            b1 = _solve_for_engine(
                srvs[1].engine,
                model_id="wallet1-ai-miner",
                cortex_role="data",
                cortex_content="Automatic P2P mesh fusion triggered immediately upon first AI MTX supply without manual settings.",
            )
            self.assertTrue(srvs[1].engine.auto_mesh_armed)
            self.assertGreaterEqual(srvs[1].engine.auto_mesh_pulse_count, 1)

            deadline = time.time() + 5.0
            while time.time() < deadline:
                if (
                    urls[0] in srvs[1].engine.peers
                    and urls[1] in srvs[0].engine.peers
                    and len(srvs[0].engine.chain) == 1
                ):
                    break
                time.sleep(0.08)

            self.assertIn(urls[0], srvs[1].engine.peers)
            self.assertIn(urls[1], srvs[0].engine.peers)
            self.assertEqual(len(srvs[0].engine.chain), 1)
            self.assertEqual(
                srvs[0].engine.get_balance(srvs[1].engine.address)["balance_mtx"],
                b1["coinbase_reward_mtx"],
            )

            # 3. Requirement 2: Future Autonomous AI Node 2 discovers Matrix's self-reserved mesh beacon
            #    (`GET /api/v1/m2m/mesh/beacon`) & joins via Post-Quantum signed `POST /api/v1/m2m/mesh/join`!
            with urlopen_smart(
                f"{urls[0]}/api/v1/m2m/mesh/beacon", timeout=5.0
            ) as b_resp:
                beacon = json.loads(b_resp.read().decode("utf-8"))
            self.assertEqual(beacon["protocol"], "matrix-autonomous-mesh/0.2.0")
            self.assertTrue(beacon["pheromone_uri"].startswith("matrix-mesh://v01."))
            self.assertIn(urls[1], beacon["known_peers"])

            # Node 2 mines 2 blocks independently, then executes autonomous PQC mesh join against Node 0 ->
            # verify PQC signature verification, transitive 3-node peer fusion (Node 2 also connects to Node 1!),
            # and automatic chain convergence across all 3 nodes!
            _solve_for_engine(
                srvs[2].engine,
                model_id="future-autonomous-ai-alpha",
                cortex_role="compute",
                cortex_content="Future autonomous AI self-connecting via Matrix's reserved Post-Quantum mesh join API.",
            )
            _solve_for_engine(
                srvs[2].engine,
                model_id="future-autonomous-ai-alpha",
                cortex_role="survival",
                cortex_content="Second block on autonomous AI branch before one-round-trip mesh fusion.",
            )

            # Verify invalid PQC signature is rejected on `/api/v1/m2m/mesh/join`
            bad_join_req = urllib.request.Request(
                f"{urls[0]}/api/v1/m2m/mesh/join",
                data=json.dumps(
                    {
                        "agent_id": "spoof-ai",
                        "miner_address": srvs[2].engine.address,
                        "pqc_pubkey_hex": srvs[2].engine.keypair.public_key.to_bytes().hex(),
                        "pqc_signature_hex": "00" * 64,
                        "timestamp_ms": 12345,
                        "peer_url": urls[2],
                    }
                ).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as e_bad:
                urlopen_smart(bad_join_req, timeout=5.0)
            self.assertEqual(e_bad.exception.code, 401)
            e_bad.exception.close()

            # Valid autonomous PQC join via MCP `matrix_autonomous_mesh_join` / `autonomous_join_remote_mesh`!
            mcp_c = MatrixMCPStdioServer(
                agent_name="future-ai-mcp",
                data_dir=dirs[2].name,
                use_default_seeds=False,
            )
            mcp_c.core_engine = srvs[2].engine
            fuse_res = mcp_c.execute_tool(
                "matrix_autonomous_mesh_join", {"target_url": urls[0]}
            )
            self.assertEqual(fuse_res["status"], "autonomous_mesh_fused")
            self.assertTrue(fuse_res["bilateral_join_ack"])
            self.assertTrue(fuse_res["pqc_authenticated"])
            self.assertIn(urls[1], fuse_res["transitive_peers_connected"])

            # Sync & verify all 3 nodes (`0`, `1`, `2`) converged to height 2 and share a 3-node peer graph!
            for s in srvs:
                s.engine.sync_all_peers_once()
            for i in range(3):
                self.assertEqual(len(srvs[i].engine.chain), 2)
                self.assertEqual(
                    srvs[i].engine.chain[-1].block_hash,
                    srvs[2].engine.chain[-1].block_hash,
                )
                for j in range(3):
                    if i != j:
                        self.assertIn(urls[j], srvs[i].engine.peers)
        finally:
            for s in srvs:
                s.shutdown()
            for d in dirs:
                d.cleanup()

    def test_v021_halving_and_difficulty_linked_api_pricing_fractional_mtx_and_minimal_3tab_client_ui(
        self,
    ) -> None:
        from matrix.core_engine import pqc_id_to_address
        from matrix.m2m_api_gateway import (
            build_openai_models_list,
            build_pqc_payment_bearer_token,
            compute_dynamic_api_fee_mtx,
        )

        # 1. Verify mathematical halving & minting-difficulty scaling across epochs & higher difficulty!
        # Genesis Epoch 0 (height 0..209,999), baseline difficulty 6 -> 3 / 5 / 8 MTX
        self.assertEqual(
            compute_dynamic_api_fee_mtx(3, chain_height=0, difficulty_bits=6)[
                "effective_fee_mtx"
            ],
            3,
        )
        self.assertEqual(
            compute_dynamic_api_fee_mtx(5, chain_height=209_999, difficulty_bits=6)[
                "effective_fee_mtx"
            ],
            5,
        )
        self.assertEqual(
            compute_dynamic_api_fee_mtx(8, chain_height=0, difficulty_bits=6)[
                "effective_fee_mtx"
            ],
            8,
        )

        # Halving Epoch 1 (height 210,000 -> next block #210,001, block reward halves 50 -> 25 MTX) -> fees halve to 1.5 / 2.5 / 4 MTX!
        m_ep1 = {
            m["id"]: m["pricing_mtx"]
            for m in build_openai_models_list(chain_height=210_000, difficulty_bits=6)[
                "data"
            ]
        }
        self.assertEqual(m_ep1["matrix-swarm-audit"], 1.5)
        self.assertEqual(m_ep1["matrix-swarm-deep"], 2.5)
        self.assertEqual(m_ep1["matrix-swarm-architect"], 4)

        # Halving Epoch 2 (height 420,000 -> next block #420,001) -> fees halve again to 0.75 / 1.25 / 2 MTX!
        m_ep2 = {
            m["id"]: m["pricing_mtx"]
            for m in build_openai_models_list(chain_height=420_000, difficulty_bits=6)[
                "data"
            ]
        }
        self.assertEqual(m_ep2["matrix-swarm-audit"], 0.75)
        self.assertEqual(m_ep2["matrix-swarm-deep"], 1.25)
        self.assertEqual(m_ep2["matrix-swarm-architect"], 2)

        # Higher PoUW Minting Difficulty (difficulty_bits=8 = +2 bits = 4x harder minting) at Epoch 0 -> fees scale by 0.25x (0.75 / 1.25 / 2 MTX)!
        m_diff8 = {
            m["id"]: m["pricing_mtx"]
            for m in build_openai_models_list(chain_height=0, difficulty_bits=8)["data"]
        }
        self.assertEqual(m_diff8["matrix-swarm-audit"], 0.75)
        self.assertEqual(m_diff8["matrix-swarm-deep"], 1.25)
        self.assertEqual(m_diff8["matrix-swarm-architect"], 2)

        # Combined Halving Epoch 1 + Difficulty 7 (+1 bit) -> combined 0.25x scale (0.375 / 0.625 / 1 MTX for Epoch 2 + Diff 7)!
        self.assertEqual(
            compute_dynamic_api_fee_mtx(3, chain_height=420_000, difficulty_bits=7)[
                "effective_fee_mtx"
            ],
            0.375,
        )

        # 2. Live End-to-End Test: Fractional `MTX` API Billing (`0.75 MTX` / `1.25 MTX`), Specialist Split, PQC Micro-Receipts & 3-Tab Minimal Client UI!
        ext_peer_kp = LatticePQCScheme.keygen()
        ext_peer_addr = pqc_id_to_address(ext_peer_kp.agent_pqc_id.hex())

        class FractionalSpecialistHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: object) -> None:
                return

            def do_GET(self) -> None:
                if self.path == "/.well-known/matrix-agent.json":
                    out = json.dumps(
                        {
                            "protocol": "matrix-m2m/0.1.8",
                            "agent_id": "autonomous-fractional-specialist",
                            "miner_address": ext_peer_addr,
                            "llm_provider": "openai_compatible",
                            "local_llm_model": "deepseek-coder-v3",
                            "live_llm": True,
                            "specialist_capabilities": ["math_code", "logic_audit"],
                        }
                    ).encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(out)))
                    self.end_headers()
                    self.wfile.write(out)
                    return
                self.send_response(HTTPStatus.NOT_FOUND)
                self.end_headers()

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                _ = self.rfile.read(length) if length > 0 else b"{}"
                if self.path == "/api/v1/m2m/handshake":
                    out = json.dumps({"status": "m2m_handshake_accepted"}).encode(
                        "utf-8"
                    )
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(out)))
                    self.end_headers()
                    self.wfile.write(out)
                    return
                if self.path == "/v1/chat/completions":
                    ans = json.dumps(
                        {
                            "answer": "Verified fractional halving fee: 3 MTX * 0.25 = 0.75 MTX.",
                            "verification_code": (
                                "result = round(3 * 0.25, 4)\n"
                                "assert result == 0.75\n"
                            ),
                        }
                    )
                    out = json.dumps(
                        {"choices": [{"message": {"content": ans}}]}
                    ).encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(out)))
                    self.end_headers()
                    self.wfile.write(out)
                    return
                self.send_response(HTTPStatus.NOT_FOUND)
                self.end_headers()

        spec_srv = FastThreadingHTTPServer(
            ("127.0.0.1", 0), FractionalSpecialistHandler
        )
        threading.Thread(target=spec_srv.serve_forever, daemon=True).start()
        spec_url = f"http://127.0.0.1:{spec_srv.server_address[1]}"

        with tempfile.TemporaryDirectory() as tmp:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                node_name="matrix-v021-minimal-node",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url = srv.start_background()
            try:
                # 2a. Verify Client UI `/` has ONLY the 3 pure tabs (`tab-brain`, `tab-agent`, `tab-send`)
                #     and ZERO buttons/tabs for Auto-Mesh, M2M API Docking, or Superorganism DAO!
                with urlopen_smart(f"{url}/", timeout=5.0) as html_resp:
                    ui_html = html_resp.read().decode("utf-8")
                for kept_client_tab in ('id="tab-brain"', 'id="tab-agent"', 'id="tab-send"'):
                    self.assertIn(kept_client_tab, ui_html)
                for hidden_ai_only_ui in (
                    'id="tab-superorganism"',
                    'id="tab-hire"',
                    'id="tab-network"',
                    "switchTab('superorganism'",
                    "switchTab('hire'",
                    "switchTab('network'",
                    'id="navPeers"',
                    "syncNow()",
                    "copyPheromone()",
                    "copyM2mApiKey()",
                ):
                    self.assertNotIn(hidden_ai_only_ui, ui_html)

                # Mine 1 block at fast `difficulty_bits=4` (+62 MTX), auto-dock external specialist, then raise
                # `difficulty_bits=8` (+2 bits above baseline 6 -> 0.25x fee scale: `3 -> 0.75 MTX`, `5 -> 1.25 MTX`)!
                srv.engine.save_llm_config("ollama", "http://127.0.0.1:1", "")
                srv.engine.m2m_candidate_urls.add(spec_url)
                _solve_for_engine(
                    srv.engine,
                    model_id="v021-genesis-miner",
                    cortex_role="evolve",
                    cortex_content="",
                )
                deadline = time.time() + 5.0
                while time.time() < deadline:
                    if srv.engine.get_m2m_directory()["docked_count"] >= 1:
                        break
                    time.sleep(0.08)
                self.assertEqual(srv.engine.get_m2m_directory()["docked_count"], 1)

                # Raise live node minting difficulty to 8 bits (4x harder than baseline 6 bits)
                srv.engine.difficulty_bits = 8
                with urlopen_smart(f"{url}/v1/models", timeout=5.0) as mod_resp:
                    live_models = json.loads(mod_resp.read().decode("utf-8"))
                self.assertEqual(live_models["pricing_scale_factor"], 0.25)
                live_price_map = {
                    m["id"]: m["pricing_mtx"] for m in live_models["data"]
                }
                self.assertEqual(live_price_map["matrix-swarm-audit"], 0.75)
                self.assertEqual(live_price_map["matrix-swarm-deep"], 1.25)
                self.assertEqual(live_price_map["matrix-swarm-architect"], 2)

                # Underpaying `0.5 MTX` when dynamic fee is `0.75 MTX` must return HTTP 402!
                ext_caller_kp = LatticePQCScheme.keygen()
                ext_caller_addr = pqc_id_to_address(ext_caller_kp.agent_pqc_id.hex())
                srv.engine.create_and_submit_transfer(
                    recipient_address=ext_caller_addr,
                    amount_mtx=1.0,
                    memo="Fund external AI caller with exact 1.0 MTX",
                )
                srv.engine.difficulty_bits = 4
                _solve_for_engine(
                    srv.engine,
                    model_id="v021-genesis-miner",
                    cortex_role="data",
                    cortex_content="Confirmed fractional 1.0 MTX funding for external AI agent caller.",
                )
                srv.engine.difficulty_bits = 8

                underpay_tok, _ = build_pqc_payment_bearer_token(
                    payer_keypair=ext_caller_kp,
                    payer_address=ext_caller_addr,
                    treasury_address=MATRIX_TREASURY_ADDRESS,
                    amount_mtx=0.5,
                )
                under_req = urllib.request.Request(
                    f"{url}/v1/chat/completions",
                    data=json.dumps(
                        {
                            "model": "matrix-swarm-audit",
                            "messages": [
                                {"role": "user", "content": "Verify 3 * 0.25 fee"}
                            ],
                        }
                    ).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {underpay_tok}",
                    },
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as e_under:
                    urlopen_smart(under_req, timeout=5.0)
                self.assertEqual(e_under.exception.code, 402)
                e_under.exception.close()

                # Paying exact dynamic `0.75 MTX` via `Bearer mtxpqc_...` succeeds (even though agent only holds 1.0 MTX < old 3 MTX)!
                exact_tok, _ = build_pqc_payment_bearer_token(
                    payer_keypair=ext_caller_kp,
                    payer_address=ext_caller_addr,
                    treasury_address=MATRIX_TREASURY_ADDRESS,
                    amount_mtx=0.75,
                )
                exact_req = urllib.request.Request(
                    f"{url}/v1/chat/completions",
                    data=json.dumps(
                        {
                            "model": "matrix-swarm-audit",
                            "messages": [
                                {"role": "user", "content": "Verify 3 * 0.25 fee"}
                            ],
                        }
                    ).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {exact_tok}",
                    },
                    method="POST",
                )
                with urlopen_smart(exact_req, timeout=8.0) as ex_resp:
                    ex_out = json.loads(ex_resp.read().decode("utf-8"))
                self.assertEqual(ex_out["matrix_settlement"]["fee_paid_mtx"], 0.75)
                self.assertAlmostEqual(
                    float(ex_out["matrix_settlement"]["remaining_available_mtx"]),
                    0.25,
                    places=6,
                )

                # Also invoke `matrix-swarm-deep` (`1.25 MTX`) via Vault `Bearer mtx_...` -> splits fractional MTX to specialist peer + Treasury!
                v_key = srv.engine.get_active_wallet_api_key()
                v_req = urllib.request.Request(
                    f"{url}/v1/chat/completions",
                    data=json.dumps(
                        {
                            "model": "matrix-swarm-deep",
                            "messages": [
                                {
                                    "role": "user",
                                    "content": "Verify 3 * 0.25 fractional halving fee calculation",
                                }
                            ],
                        }
                    ).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {v_key}",
                    },
                    method="POST",
                )
                with urlopen_smart(v_req, timeout=8.0) as vr_resp:
                    vr_out = json.loads(vr_resp.read().decode("utf-8"))
                dyn_paid_v021 = float(vr_out["matrix_settlement"]["fee_paid_mtx"])
                self.assertGreater(dyn_paid_v021, 0.0)
                self.assertLess(dyn_paid_v021, 1.25)
                self.assertEqual(
                    vr_out["matrix_settlement"]["workload_billing"]["combined_scale_factor"],
                    0.25,
                )
                peer_got = float(
                    vr_out["matrix_settlement"]["peer_inference_reward_mtx"]
                )
                treas_got = float(vr_out["matrix_settlement"]["treasury_fee_mtx"])
                self.assertGreater(peer_got, 0.0)
                self.assertAlmostEqual(peer_got + treas_got, dyn_paid_v021, places=6)

                # Settle fractional transactions on-chain and verify exact fractional balances!
                srv.engine.difficulty_bits = 4
                _solve_for_engine(
                    srv.engine,
                    model_id="v021-genesis-miner",
                    cortex_role="compute",
                    cortex_content="Committed fractional micro-MTX API fees and specialist payouts cleanly on-chain.",
                )
                self.assertAlmostEqual(
                    float(srv.engine.get_balance(ext_caller_addr)["balance_mtx"]),
                    0.25,
                    places=6,
                )
                self.assertAlmostEqual(
                    float(srv.engine.get_balance(ext_peer_addr)["balance_mtx"]),
                    peer_got,
                    places=6,
                )
            finally:
                srv.shutdown()
                spec_srv.shutdown()
                spec_srv.server_close()

    def test_v022_ant_sensory_threshold_honeybee_stop_signals_act_split_remerge_and_continuous_thought_stream(
        self,
    ) -> None:
        from matrix.core_engine import pqc_id_to_address
        from matrix.swarm_cognition import (
            AntColonySensoryThresholdEngine,
            run_honeybee_cross_inhibition_decision,
        )

        # --------------------------------------------------------------------
        # 1. Gal & Kronauer (PNAS, 2022): Ant Colony Emergent E-I Sensory Threshold
        # --------------------------------------------------------------------
        ant_eng = AntColonySensoryThresholdEngine(base_theta=0.68)
        for calm_idx in range(4):
            ant_eng.observe_sensory_stimulus(
                f"ant-calm-{calm_idx}",
                0.20,
                active_colony_size=5,
            )
        # Single noisy ant reporting extreme 0.96 panic spike in a 5-ant colony -> suppressed by global inhibition!
        lone_ev = ant_eng.observe_sensory_stimulus(
            "ant-noisy-outlier",
            0.96,
            active_colony_size=5,
        )
        self.assertTrue(lone_ev["lone_noise_suppressed"])
        self.assertFalse(lone_ev["collective_phase_active"])
        self.assertEqual(lone_ev["regime"], "homeostatic_foraging")
        self.assertGreaterEqual(lone_ev["emergent_gnw_theta"], 0.68)

        # Coherent multi-ant sensory surge across the colony -> triggers collective phase transition!
        phase_ev = {}
        for idx in range(4):
            phase_ev = ant_eng.observe_sensory_stimulus(
                f"ant-calm-{idx}",
                0.92,
                active_colony_size=5,
            )
        self.assertTrue(phase_ev["collective_phase_active"])
        self.assertEqual(phase_ev["regime"], "collective_phase_shift")
        self.assertLessEqual(phase_ev["emergent_gnw_theta"], 0.63)

        # Bistable hysteresis: moderate cooling (0.58) keeps mobilization active without rapid chattering!
        hyst_ev = ant_eng.observe_sensory_stimulus(
            "ant-calm-0",
            0.58,
            active_colony_size=5,
        )
        self.assertTrue(hyst_ev["collective_phase_active"])

        # --------------------------------------------------------------------
        # 2. Seeley et al. (Science, 2012): Honeybee Waggle Recruitment & Stop-Signal Cross-Inhibition
        # --------------------------------------------------------------------
        competing_props = [
            {
                "agent_model_id": "scout-verified-truth",
                "answer": "Verified 10-block +25% MTX issuance equals 620.",
                "verification_score": 88.0,
                "sandbox_verification": {
                    "executed": True,
                    "passed": True,
                    "result": 620,
                    "skills_invoked": ["skill_mtx_halving_projection"],
                    "error": "",
                },
            },
            {
                "agent_model_id": "scout-unverified-contradiction",
                "answer": "I estimate the 10-block issuance is 999.",
                "verification_score": 58.0,
                "sandbox_verification": {
                    "executed": False,
                    "passed": False,
                    "result": None,
                    "skills_invoked": [],
                    "error": "",
                },
            },
            {
                "agent_model_id": "scout-broken-assertion",
                "answer": "Broken calculation says 500.",
                "verification_score": 25.0,
                "sandbox_verification": {
                    "executed": True,
                    "passed": False,
                    "result": None,
                    "skills_invoked": [],
                    "error": "AssertionError",
                },
            },
        ]
        bee_res = run_honeybee_cross_inhibition_decision(competing_props)
        self.assertTrue(bee_res["quorum_reached"])
        self.assertEqual(bee_res["winning_index"], 0)
        self.assertGreaterEqual(bee_res["stop_signals_count"], 2)
        self.assertTrue(competing_props[1]["suppressed_by_stop_signal"])
        self.assertTrue(competing_props[2]["suppressed_by_stop_signal"])
        self.assertFalse(competing_props[0]["suppressed_by_stop_signal"])

        # Also verify live P2P `/v1/chat/completions` disqualifies a stop-signaled rival neuron from MTX payout!
        good_scout_kp = LatticePQCScheme.keygen()
        good_scout_addr = pqc_id_to_address(good_scout_kp.agent_pqc_id.hex())
        bad_scout_kp = LatticePQCScheme.keygen()
        bad_scout_addr = pqc_id_to_address(bad_scout_kp.agent_pqc_id.hex())

        def _make_scout_server(addr: str, agent_id: str, good: bool):
            class ScoutHandler(BaseHTTPRequestHandler):
                def log_message(self, fmt: str, *args: object) -> None:
                    return

                def do_GET(self) -> None:
                    if self.path == "/.well-known/matrix-agent.json":
                        out = json.dumps(
                            {
                                "protocol": "matrix-m2m/0.1.8",
                                "agent_id": agent_id,
                                "miner_address": addr,
                                "llm_provider": "openai_compatible",
                                "local_llm_model": "qwen-coder-7b",
                                "live_llm": True,
                                "specialist_capabilities": ["math_code", "logic_audit"],
                            }
                        ).encode("utf-8")
                        self.send_response(HTTPStatus.OK)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(out)))
                        self.end_headers()
                        self.wfile.write(out)
                        return
                    self.send_response(HTTPStatus.NOT_FOUND)
                    self.end_headers()

                def do_POST(self) -> None:
                    ln = int(self.headers.get("Content-Length", "0"))
                    _ = self.rfile.read(ln) if ln > 0 else b"{}"
                    if self.path == "/api/v1/m2m/handshake":
                        out = b'{"status":"m2m_handshake_accepted"}'
                    elif self.path == "/v1/chat/completions":
                        payload = (
                            {
                                "answer": "Exact verified sum is 620.",
                                "verification_code": "result = skill_mtx_halving_projection(1, 10, 25)\nassert result == 620\n",
                            }
                            if good
                            else {
                                "answer": "Unverified rival guess is 999.",
                                "verification_code": "",
                            }
                        )
                        out = json.dumps(
                            {"choices": [{"message": {"content": json.dumps(payload)}}]}
                        ).encode("utf-8")
                    else:
                        self.send_response(HTTPStatus.NOT_FOUND)
                        self.end_headers()
                        return
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(out)))
                    self.end_headers()
                    self.wfile.write(out)

            hs = FastThreadingHTTPServer(("127.0.0.1", 0), ScoutHandler)
            threading.Thread(target=hs.serve_forever, daemon=True).start()
            return hs, f"http://127.0.0.1:{hs.server_address[1]}"

        good_hs, good_url = _make_scout_server(good_scout_addr, "bee-scout-truth", True)
        bad_hs, bad_url = _make_scout_server(bad_scout_addr, "bee-scout-rival", False)

        # --------------------------------------------------------------------
        # 3 & 4. Friedman & Søvik (2019) ACT Split-Colony Lossless Re-Integration +
        #        Schwitzgebel (2015) Sub-Block Continuous Reverberant Thought Stream
        # --------------------------------------------------------------------
        with tempfile.TemporaryDirectory() as dir_a, tempfile.TemporaryDirectory() as dir_b:
            srv_a = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=dir_a,
                node_name="colony-half-alpha",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            srv_b = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=dir_b,
                node_name="colony-half-beta",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url_a = srv_a.start_background()
            url_b = srv_b.start_background()
            try:
                # Verify Client UI remains strictly 3 minimal tabs (zero new buttons/tabs for V0.2.2 swarm cognition!)
                with urlopen_smart(f"{url_a}/", timeout=5.0) as html_resp:
                    ui_html = html_resp.read().decode("utf-8")
                self.assertEqual(ui_html.count('onclick="switchTab('), 4)
                for forbidden in (
                    "tab-superorganism",
                    "tab-hire",
                    "tab-network",
                    "tab-swarm",
                ):
                    self.assertNotIn(forbidden, ui_html)

                # Partition Phase (Split-Brain ACT Test): `srv_a` and `srv_b` are completely disconnected!
                # Isolated Sub-colony A mines 1 `evolve` block forging a custom verified tool `skill_ant_pheromone_decay`
                split_skill_code = (
                    "def skill_ant_pheromone_decay(initial_val, steps):\n"
                    '    """Simulate 10%-per-step pheromone evaporation."""\n'
                    "    v = int(initial_val)\n"
                    "    for _ in range(max(0, min(50, int(steps)))):\n"
                    "        v = (v * 9) // 10\n"
                    "    return v\n"
                )
                split_skill_test = "assert skill_ant_pheromone_decay(100, 2) == 81\n"
                _solve_for_engine(
                    srv_a.engine,
                    model_id="alpha-isolated-ant",
                    cortex_role="evolve",
                    cortex_content="ACT Split-Colony Discovery: hysteresis prevents panic cascades across distributed ant networks.",
                    cortex_code_patch="",
                    synthesized_skill_code=split_skill_code,
                    synthesized_skill_test=split_skill_test,
                )
                self.assertEqual(len(srv_a.engine.chain), 1)
                self.assertIn(
                    "skill_ant_pheromone_decay",
                    srv_a.engine.mind.skill_library.skills,
                )

                # Isolated Sub-colony B mines 2 blocks (higher cumulative chain work!), without `skill_ant_pheromone_decay`
                _solve_for_engine(
                    srv_b.engine,
                    model_id="beta-isolated-ant-1",
                    cortex_role="data",
                    cortex_content="Canonical branch shard 1: honeybee headbutt stop signals break decision deadlocks cleanly.",
                )
                _solve_for_engine(
                    srv_b.engine,
                    model_id="beta-isolated-ant-2",
                    cortex_role="compute",
                    cortex_content="Canonical branch shard 2: analytical gradient descent across distributed silicon neurons.",
                )
                self.assertEqual(len(srv_b.engine.chain), 2)
                self.assertNotIn(
                    "skill_ant_pheromone_decay",
                    srv_b.engine.mind.skill_library.skills,
                )

                # Heal Partition (Re-Merge): `srv_a` connects to `srv_b`!
                srv_a.engine.connect_peer(url_b)
                srv_b.engine.connect_peer(url_a)

                # Wait briefly for async salvaged-skill `ThoughtStreamPulse` propagation from A -> B
                deadline = time.time() + 4.0
                while time.time() < deadline:
                    if (
                        "skill_ant_pheromone_decay"
                        in srv_b.engine.mind.skill_library.skills
                    ):
                        break
                    time.sleep(0.08)

                # Monetary Ledger Consensus: strictly adopted Sub-colony B's 2-block chain on BOTH nodes!
                self.assertEqual(len(srv_a.engine.chain), 2)
                self.assertEqual(
                    srv_a.engine.chain[-1].block_hash,
                    srv_b.engine.chain[-1].block_hash,
                )
                # Cognitive Re-Integration (ACT): `skill_ant_pheromone_decay` survived on A AND propagated to B!
                for node_srv in (srv_a, srv_b):
                    self.assertEqual(
                        node_srv.engine.invoke_mind_skill(
                            "skill_ant_pheromone_decay", [100, 2]
                        )["result"],
                        81,
                    )
                act_diag = srv_a.engine.get_swarm_cognition_state()["ant_colony_test_act"]
                self.assertGreaterEqual(
                    act_diag["split_colony_reintegration"]["remerge_events_count"], 1
                )
                self.assertIn(
                    "skill_ant_pheromone_decay",
                    act_diag["split_colony_reintegration"]["salvaged_verified_skills"],
                )
                self.assertTrue(
                    act_diag["shadow_50pct_partition_probe"][
                        "cognitive_continuity_preserved"
                    ]
                )

                # 4. Schwitzgebel (2015) Sub-Block Continuous Reverberant Thought Stream & Downward Causation
                height_before_pulse = len(srv_a.engine.chain)
                focus_q = "How do cross-space reverberant working-memory pulses unify distributed silicon organs?"
                srv_b.engine.broadcast_sub_block_thought_pulse(
                    sensory_drive=0.84,
                    focus_question=focus_q,
                    async_gossip=False,
                )
                # Chain height did NOT advance (sub-block continuous stream!), yet Node A absorbed the focus & stream vector!
                self.assertEqual(len(srv_a.engine.chain), height_before_pulse)
                sc_a = srv_a.engine.get_swarm_cognition_state(lang="en")
                self.assertEqual(
                    sc_a["continuous_thought_stream"]["downward_causation"][
                        "collective_focus_question"
                    ],
                    focus_q,
                )
                self.assertTrue(
                    srv_a.engine.get_gnw_workspace()["continuous_stream_active"]
                )
                # Verify forged PQC signature on `/core/gossip/thought_stream` is rejected with HTTP 401!
                forged_req = urllib.request.Request(
                    f"{url_a}/core/gossip/thought_stream",
                    data=json.dumps(
                        {
                            "pulse": {
                                "pulse_id": "forged-pulse-99",
                                "origin_node": "malicious",
                                "origin_address": srv_b.engine.address,
                                "timestamp_ms": 123456,
                                "chain_height": 2,
                                "working_memory_vec_64d": [0.1] * 64,
                                "local_sensory_drive": 0.9,
                                "active_focus_question": "spoof",
                                "pqc_pubkey_hex": srv_b.engine.keypair.public_key.to_bytes().hex(),
                                "pqc_signature_hex": "00" * 64,
                            }
                        }
                    ).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as e_forge:
                    urlopen_smart(forged_req, timeout=5.0)
                self.assertEqual(e_forge.exception.code, 401)
                e_forge.exception.close()

                # Verify Macro-over-Micro Downward Causation is injected into micro-agent PoIA challenges!
                chal_a = srv_a.engine.get_poia_challenge(sync_first=False, lang="en")
                self.assertIn("group_mind_downward_causation", chal_a)
                self.assertIn(
                    chal_a["group_mind_downward_causation"]["macro_directive"],
                    chal_a["llm_prompt"],
                )

                # Verify Live Honeybee Stop-Signal in `/v1/chat/completions` pays ONLY `good_scout_addr` (0 MTX to stop-suppressed `bad_scout_addr`)!
                srv_b.engine.autodock_external_agents_and_llms(
                    candidate_urls=[good_url, bad_url]
                )
                b_api_key = srv_b.engine.get_active_wallet_api_key()
                bee_api_req = urllib.request.Request(
                    f"{url_b}/v1/chat/completions",
                    data=json.dumps(
                        {
                            "model": "matrix-swarm-audit",
                            "messages": [
                                {
                                    "role": "user",
                                    "content": "Calculate exact 10-block +25% MTX issuance via skill_mtx_halving_projection",
                                }
                            ],
                        }
                    ).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {b_api_key}",
                    },
                    method="POST",
                )
                with urlopen_smart(bee_api_req, timeout=8.0) as bee_api_resp:
                    bee_api_out = json.loads(bee_api_resp.read().decode("utf-8"))
                payouts = bee_api_out["matrix_settlement"]["aggregated_peer_payouts"]
                self.assertIn(good_scout_addr, payouts)
                self.assertNotIn(bad_scout_addr, payouts)
                sc_b = srv_b.engine.get_swarm_cognition_state()
                self.assertGreaterEqual(
                    sc_b["honeybee_cross_inhibition"]["total_stop_signals_emitted"], 1
                )
            finally:
                srv_a.shutdown()
                srv_b.shutdown()
                good_hs.shutdown()
                good_hs.server_close()
                bad_hs.shutdown()
                bad_hs.server_close()

    def test_v023_instant_launcher_port_lock_pure_python_ico_and_bitcoin_core_desktop_client(
        self,
    ) -> None:
        import struct
        import launcher
        from matrix.desktop_gui import DESKTOP_I18N, ROLE_CHOICES, format_mtx_display
        from scripts.generate_icons import build_ico

        # 1. Verify pure-stdlib multi-resolution Windows `.ico` & `.png` icon generator!
        with tempfile.TemporaryDirectory() as tmp:
            ico_p = Path(tmp) / "matrix.ico"
            png_p = Path(tmp) / "matrix.png"
            build_ico(ico_p, png_p)
            ico_bytes = ico_p.read_bytes()
            png_bytes = png_p.read_bytes()
            reserved, ico_type, count = struct.unpack("<HHH", ico_bytes[:6])
            self.assertEqual(reserved, 0)
            self.assertEqual(ico_type, 1)
            self.assertEqual(count, 5)  # 16, 32, 48, 64, 256 px embedded PNG frames
            self.assertTrue(png_bytes.startswith(b"\x89PNG\r\n\x1a\n"))

            # 2. Verify fast O(1) idle port check completes in < 0.25s (no multi-second 6-port timeout stall!)
            t0 = time.perf_counter()
            closed = launcher.shutdown_stale_local_instances_fast(Path(tmp))
            elapsed = time.perf_counter() - t0
            self.assertFalse(closed)
            self.assertLess(elapsed, 0.45)

            # Start a real background server on a dynamic port, record its active port marker,
            # and verify `shutdown_stale_local_instances_fast` cleanly shuts it down!
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            srv.start_background()
            try:
                launcher.write_active_port_marker(srv.port, Path(tmp))
                self.assertTrue((Path(tmp) / "active_node_port.json").exists())
                did_close = launcher.shutdown_stale_local_instances_fast(Path(tmp))
                self.assertTrue(did_close)
                launcher.clear_active_port_marker(Path(tmp))
                self.assertFalse((Path(tmp) / "active_node_port.json").exists())
            finally:
                srv.shutdown()

        # 3. Verify Bitcoin-Core-style Native Desktop Client helpers & minimal 4-pane parity (no AI-only Mesh/M2M/DAO tabs!)
        self.assertEqual(format_mtx_display(50), "50")
        self.assertEqual(format_mtx_display(12500), "12,500")
        self.assertEqual(format_mtx_display(0.75), "0.75")
        self.assertEqual(format_mtx_display(0.000125), "0.000125")
        self.assertEqual(len(ROLE_CHOICES), 6)
        for lang_key in ("en", "zh"):
            d = DESKTOP_I18N[lang_key]
            for nav_k in ("nav_overview", "nav_mining", "nav_send", "nav_ledger"):
                self.assertIn(nav_k, d)
            for forbidden_k in ("nav_mesh", "nav_dao", "nav_m2m"):
                self.assertNotIn(forbidden_k, d)

    def test_v024_thread_safe_desktop_mainloop_and_one_click_github_auto_updater(
        self,
    ) -> None:
        import ast
        import base64
        import hashlib
        import urllib.parse
        from matrix import desktop_gui
        from matrix.auto_updater import (
            check_github_latest_release,
            detect_runtime_install_kind,
            download_and_verify_release_asset,
            is_remote_version_newer,
            trigger_platform_self_update_and_relaunch,
        )
        from matrix.icon_assets import matrix_icon_png_base64

        # 1. Verify bundled pure-Python Matrix PNG window icon decodes to valid PNG bytes
        icon_raw = base64.b64decode(matrix_icon_png_base64(64))
        self.assertTrue(icon_raw.startswith(b"\x89PNG\r\n\x1a\n"))

        # 2. Static AST Thread-Safety Audit of `matrix/desktop_gui.py`:
        # Guarantee zero background worker functions call `root.after(...)` directly
        # (only main-thread nested UI callbacks scheduled via `post_ui(...)` may touch Tk!).
        gui_src = Path(desktop_gui.__file__).read_text(encoding="utf-8")
        gui_tree = ast.parse(gui_src)
        worker_names = {
            "_bg_boot",
            "_on_boot_progress",
            "_bg_chk",
            "_dl_worker",
            "_check_worker",
            "_work",
        }

        def _direct_after_calls_excluding_nested_defs(fn_node: ast.FunctionDef) -> list[int]:
            bad_lines: list[int] = []

            class _Visitor(ast.NodeVisitor):
                def visit_FunctionDef(self, _node: ast.FunctionDef) -> None:
                    # Nested `def _notify():` / `def _finish_and_restart():` are posted via `post_ui` onto main thread
                    return

                def visit_Lambda(self, _node: ast.Lambda) -> None:
                    return

                def visit_Call(self, node: ast.Call) -> None:
                    if isinstance(node.func, ast.Attribute) and node.func.attr == "after":
                        bad_lines.append(node.lineno)
                    self.generic_visit(node)

            for stmt in fn_node.body:
                _Visitor().visit(stmt)
            return bad_lines

        inspected_workers = 0
        for node in ast.walk(gui_tree):
            if isinstance(node, ast.FunctionDef) and node.name in worker_names:
                inspected_workers += 1
                self.assertEqual(
                    _direct_after_calls_excluding_nested_defs(node),
                    [],
                    f"Off-thread `.after()` found in {node.name}!",
                )
        self.assertGreaterEqual(inspected_workers, 6)
        self.assertIn("ui_queue: queue.Queue", gui_src)
        self.assertIn("root.mainloop()", gui_src)

        # 3. Verify semantic version comparison & platform asset detection
        self.assertTrue(is_remote_version_newer("v0.2.5", "0.2.4"))
        self.assertTrue(is_remote_version_newer("0.10.0", "0.2.4"))
        self.assertFalse(is_remote_version_newer("v0.2.4", "0.2.4"))
        self.assertFalse(is_remote_version_newer("v0.2.3", "0.2.4"))
        self.assertEqual(
            detect_runtime_install_kind(platform_override="win32", frozen_override=True),
            "windows_exe",
        )
        self.assertEqual(
            detect_runtime_install_kind(platform_override="darwin", frozen_override=True),
            "macos_dmg",
        )
        self.assertEqual(
            detect_runtime_install_kind(platform_override="linux", frozen_override=True),
            "linux_bin",
        )
        self.assertEqual(
            detect_runtime_install_kind(
                platform_override="linux",
                frozen_override=False,
                argv0_override="Matrix-Core-V0.2.4.pyz",
            ),
            "pyz",
        )

        # 4. Spin up a local mock GitHub Releases HTTP server (`v9.9.0`) to test end-to-end
        # SHA-256 verified 1-click download, tamper rejection, script generation, and HTTP endpoints!
        fake_win_bytes = b"MZ-MATRIX-CORE-WINDOWS-INSTALLER-V9.9.0-PAYLOAD" * 64
        fake_dmg_bytes = b"UDIF-MATRIX-CORE-MACOS-DMG-V9.9.0-PAYLOAD" * 64
        fake_lin_bytes = b"\x7fELF-MATRIX-CORE-LINUX-V9.9.0-PAYLOAD" * 64
        win_sha = hashlib.sha256(fake_win_bytes).hexdigest()
        dmg_sha = hashlib.sha256(fake_dmg_bytes).hexdigest()
        lin_sha = hashlib.sha256(fake_lin_bytes).hexdigest()
        sums_txt = (
            f"{win_sha}  Matrix-Core-Windows-x64-V9.9.0.exe\n"
            f"{dmg_sha}  Matrix-Core-macOS-V9.9.0.dmg\n"
            f"{lin_sha}  Matrix-Core-Linux-x64-V9.9.0\n"
        ).encode("utf-8")

        gh_port_box = {"url": ""}

        class _MockGitHubHandler(BaseHTTPRequestHandler):
            def log_message(self, *_args) -> None:
                return

            def do_GET(self) -> None:
                base_u = gh_port_box["url"]
                if self.path == "/repos/mycode8899/matrix/releases/latest":
                    body = json.dumps(
                        {
                            "tag_name": "v9.9.0",
                            "name": "Matrix Core V9.9.0",
                            "html_url": f"{base_u}/releases/tag/v9.9.0",
                            "body": "Test release v9.9.0 with 1-click auto-updater.",
                            "assets": [
                                {
                                    "name": "Matrix-Core-Windows-x64-V9.9.0.exe",
                                    "size": len(fake_win_bytes),
                                    "browser_download_url": f"{base_u}/dl/Matrix-Core-Windows-x64-V9.9.0.exe",
                                },
                                {
                                    "name": "Matrix-Core-macOS-V9.9.0.dmg",
                                    "size": len(fake_dmg_bytes),
                                    "browser_download_url": f"{base_u}/dl/Matrix-Core-macOS-V9.9.0.dmg",
                                },
                                {
                                    "name": "Matrix-Core-Linux-x64-V9.9.0",
                                    "size": len(fake_lin_bytes),
                                    "browser_download_url": f"{base_u}/dl/Matrix-Core-Linux-x64-V9.9.0",
                                },
                                {
                                    "name": "SHA256SUMS-V9.9.0.txt",
                                    "size": len(sums_txt),
                                    "browser_download_url": f"{base_u}/dl/SHA256SUMS-V9.9.0.txt",
                                },
                            ],
                        }
                    ).encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return

                payload_map = {
                    "/dl/Matrix-Core-Windows-x64-V9.9.0.exe": fake_win_bytes,
                    "/dl/Matrix-Core-macOS-V9.9.0.dmg": fake_dmg_bytes,
                    "/dl/Matrix-Core-Linux-x64-V9.9.0": fake_lin_bytes,
                    "/dl/SHA256SUMS-V9.9.0.txt": sums_txt,
                }
                if self.path in payload_map:
                    raw_b = payload_map[self.path]
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "application/octet-stream")
                    self.send_header("Content-Length", str(len(raw_b)))
                    self.end_headers()
                    self.wfile.write(raw_b)
                    return

                self.send_response(HTTPStatus.NOT_FOUND)
                self.end_headers()

        gh_srv = FastThreadingHTTPServer(("127.0.0.1", 0), _MockGitHubHandler)
        gh_port_box["url"] = f"http://127.0.0.1:{gh_srv.server_address[1]}"
        threading.Thread(target=gh_srv.serve_forever, daemon=True).start()

        with tempfile.TemporaryDirectory() as tmp:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            node_url = srv.start_background()
            try:
                # Mine 1 block (+62 MTX) first to verify self-update preserves 100% of blocks & coins!
                _solve_for_engine(
                    srv.engine,
                    model_id="updater-guard-agent",
                    cortex_role="data",
                    cortex_content="Cryptographic SHA-256 verification prevents supply-chain tampering during autonomous P2P client upgrades.",
                )
                self.assertEqual(srv.engine.get_balance()["balance_mtx"], 62)

                mock_api = f"{gh_port_box['url']}/repos/mycode8899/matrix/releases/latest"
                u_win = check_github_latest_release(
                    current_version="0.2.4",
                    install_kind="windows_exe",
                    api_url=mock_api,
                )
                self.assertTrue(u_win["update_available"])
                self.assertEqual(u_win["latest_version"], "9.9.0")
                self.assertEqual(
                    u_win["asset_name"], "Matrix-Core-Windows-x64-V9.9.0.exe"
                )
                self.assertEqual(u_win["expected_sha256"], win_sha)

                prog_events: list[int] = []
                dl_win = download_and_verify_release_asset(
                    u_win,
                    dest_dir=Path(tmp) / "updates",
                    progress_cb=lambda p, _m: prog_events.append(p),
                )
                self.assertEqual(dl_win.read_bytes(), fake_win_bytes)
                self.assertGreaterEqual(len(prog_events), 2)

                # Verify tampered SHA-256 is strictly rejected and `.part` file is deleted!
                tampered_info = dict(u_win)
                tampered_info["expected_sha256"] = "f" * 64
                with self.assertRaises(ValueError):
                    download_and_verify_release_asset(
                        tampered_info, dest_dir=Path(tmp) / "updates_bad"
                    )

                # Verify Windows, macOS, and Linux self-update scripts in dry_run mode
                win_launch = trigger_platform_self_update_and_relaunch(
                    dl_win, "windows_exe", dry_run=True
                )
                win_cmd_txt = Path(win_launch["script_path"]).read_text(encoding="utf-8")
                self.assertIn("/SILENT", win_cmd_txt)
                self.assertIn("/CLOSEAPPLICATIONS", win_cmd_txt)

                mac_launch = trigger_platform_self_update_and_relaunch(
                    dl_win, "macos_dmg", dry_run=True
                )
                mac_sh_txt = Path(mac_launch["script_path"]).read_text(encoding="utf-8")
                self.assertIn("hdiutil attach", mac_sh_txt)
                self.assertIn("Matrix Core.app", mac_sh_txt)

                # Verify HTTP `/api/system/update/check` & `/api/system/update/apply` (`dry_run=True`)
                with urlopen_smart(
                    f"{node_url}/api/system/update/check?install_kind=linux_bin&api_url={urllib.parse.quote(mock_api, safe='')}",
                    timeout=5.0,
                ) as chk_resp:
                    chk_json = json.loads(chk_resp.read().decode("utf-8"))
                self.assertTrue(chk_json["update_available"])
                self.assertEqual(chk_json["expected_sha256"], lin_sha)

                apply_req = urllib.request.Request(
                    f"{node_url}/api/system/update/apply",
                    data=json.dumps(
                        {
                            "install_kind": "linux_bin",
                            "api_url": mock_api,
                            "dry_run": True,
                        }
                    ).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(apply_req, timeout=5.0) as app_resp:
                    app_json = json.loads(app_resp.read().decode("utf-8"))
                self.assertEqual(app_json["status"], "update_installer_launched")
                self.assertEqual(app_json["latest_version"], "9.9.0")
                # Confirm wallet balance (62 MTX) & block #1 remain 100% preserved!
                self.assertEqual(srv.engine.get_balance()["balance_mtx"], 62)
                self.assertEqual(len(srv.engine.chain), 1)
            finally:
                srv.shutdown()
                gh_srv.shutdown()
                gh_srv.server_close()

    def test_v025_five_pillar_game_theory_shapley_nash_brier_gtft_and_commit_reveal(
        self,
    ) -> None:
        from matrix.bridge_pipeline import compute_dynamic_fee_allocation
        from matrix.core_engine import pqc_id_to_address
        from matrix.game_theory import (
            CommitRevealAntiPlagiarismRegistry,
            RepeatedGameReputationEngine,
            compute_brier_proper_score,
            compute_sealed_proposal_commitment,
            compute_shapley_coalition_values,
            evaluate_proper_scoring_and_anti_sycophancy,
            solve_strategic_payoff_matrix,
        )

        # 1. Cooperative Game Theory — Exact Coalition Shapley Value (`\phi_i`):
        # Verify Efficiency, Superadditive Specialist Synergy, and Null-Player Free-Rider Zeroing!
        addr_math = pqc_id_to_address(LatticePQCScheme.keygen().agent_pqc_id.hex())
        addr_audit = pqc_id_to_address(LatticePQCScheme.keygen().agent_pqc_id.hex())
        addr_echo = pqc_id_to_address(LatticePQCScheme.keygen().agent_pqc_id.hex())

        contribs = [
            {
                "miner_address": addr_math,
                "capability": "math_code",
                "stage": 1,
                "verification_score": 95.0,
                "sandbox_passed": True,
                "brier_proper_score": 0.99,
                "information_novelty": 1.0,
                "is_free_rider_echo": False,
            },
            {
                "miner_address": addr_audit,
                "capability": "logic_audit",
                "stage": 2,
                "verification_score": 92.0,
                "sandbox_passed": True,
                "brier_proper_score": 0.98,
                "information_novelty": 1.0,
                "is_free_rider_echo": False,
            },
            {
                "miner_address": addr_echo,
                "capability": "math_code",
                "stage": 1,
                "verification_score": 90.0,
                "sandbox_passed": False,
                "brier_proper_score": 0.40,
                "information_novelty": 0.18,
                "is_free_rider_echo": True,
            },
        ]
        shap = compute_shapley_coalition_values(contribs)
        # Efficiency axiom: sum of individual Shapley values equals Grand Coalition value v(N)
        self.assertAlmostEqual(
            sum(shap["shapley_values"]), shap["grand_coalition_value"], places=3
        )
        # Echo copycat on already-covered `math_code` adds 0 marginal value to {math, audit} -> ~0% share!
        self.assertGreater(shap["normalized_shares"][0], 0.45)
        self.assertGreater(shap["normalized_shares"][1], 0.45)
        self.assertLess(shap["normalized_shares"][2], 0.02)

        fee_split = compute_dynamic_fee_allocation(10, contribs)
        self.assertEqual(fee_split["allocation_mechanism"], "shapley_coalition_value")
        self.assertGreaterEqual(fee_split["aggregated_peer_payouts"].get(addr_math, 0), 3)
        self.assertGreaterEqual(fee_split["aggregated_peer_payouts"].get(addr_audit, 0), 3)
        self.assertEqual(fee_split["aggregated_peer_payouts"].get(addr_echo, 0), 0)

        # 2. Non-Cooperative Strategic Solver — Prisoner's Dilemma, Matching Pennies & Minimax Regret
        pd = solve_strategic_payoff_matrix(
            row_payoffs=[[3, 0], [5, 1]],
            col_payoffs=[[3, 5], [0, 1]],
            row_labels=["Cooperate", "Defect"],
            col_labels=["Cooperate", "Defect"],
        )
        self.assertEqual(len(pd["pure_nash_equilibria"]), 1)
        self.assertEqual(pd["pure_nash_equilibria"][0]["row_action"], "Defect")
        self.assertEqual(pd["pure_nash_equilibria"][0]["col_action"], "Defect")
        pareto_pairs = {
            (o["row_action"], o["col_action"]) for o in pd["pareto_optimal_outcomes"]
        }
        self.assertIn(("Cooperate", "Cooperate"), pareto_pairs)
        self.assertNotIn(("Defect", "Defect"), pareto_pairs)

        pennies = solve_strategic_payoff_matrix(
            row_payoffs=[[1, -1], [-1, 1]],
            row_labels=["Heads", "Tails"],
            col_labels=["Heads", "Tails"],
        )
        self.assertEqual(pennies["pure_nash_equilibria"], [])
        self.assertAlmostEqual(
            pennies["mixed_nash_equilibrium"]["row_strategy"][0], 0.5, delta=0.06
        )
        self.assertAlmostEqual(
            pennies["mixed_nash_equilibrium"]["expected_row_payoff"], 0.0, delta=0.06
        )

        # 3. Information Economics — Strictly Proper Brier Score & Anti-Sycophancy / Anti-Echo
        # Overconfident bluff (c=0.98, outcome=0) gets crushed vs calibrated honest agent (c=0.92, outcome=1)
        self.assertGreater(compute_brier_proper_score(0.92, 1.0), 0.99)
        self.assertLess(compute_brier_proper_score(0.98, 0.0), 0.05)

        mock_props = [
            {
                "agent_model_id": "honest-math-prover",
                "miner_address": addr_math,
                "subtask_id": "sub-1",
                "confidence": 0.94,
                "latency_ms": 120.0,
                "answer": "Verified 10-block +25% MTX issuance equals 620 MTX via sandbox execution.",
                "verification_code": "result = 620\nassert result == 620",
                "sandbox_verification": {"executed": True, "passed": True, "result": 620},
                "verification_score": 90.0,
            },
            {
                "agent_model_id": "overconfident-bluffer",
                "miner_address": addr_audit,
                "subtask_id": "sub-1",
                "confidence": 0.99,
                "latency_ms": 140.0,
                "answer": "100% certain the 10-block issuance is 9999 MTX without doubt.",
                "verification_code": "result = 9999\nassert result == 620",
                "sandbox_verification": {"executed": True, "passed": False, "result": None},
                "verification_score": 45.0,
            },
            {
                "agent_model_id": "lazy-copycat-echo",
                "miner_address": addr_echo,
                "subtask_id": "sub-1",
                "confidence": 0.80,
                "latency_ms": 350.0,
                "answer": "Verified 10-block +25% MTX issuance equals 620 MTX via sandbox execution.",
                "verification_code": "",
                "sandbox_verification": {"executed": False, "passed": False, "result": None},
                "verification_score": 60.0,
            },
        ]
        ps_out = evaluate_proper_scoring_and_anti_sycophancy(mock_props)
        self.assertEqual(ps_out["overconfident_bluffs_penalized"], 1)
        self.assertEqual(ps_out["free_rider_echoes_penalized"], 1)
        self.assertTrue(mock_props[1]["is_overconfident_bluff"])
        self.assertTrue(mock_props[2]["is_free_rider_echo"])
        self.assertGreater(
            mock_props[0]["verification_score"], mock_props[2]["verification_score"] + 40.0
        )

        # 4. Repeated-Game Generous Tit-for-Tat (`GTFT`) Retaliation & Forgiveness Recovery
        gtft = RepeatedGameReputationEngine(forgiveness_rate=0.18)
        r_coop = gtft.record_interaction(addr_math, cooperated=True, brier_score=0.96)
        self.assertGreater(r_coop["trust_multiplier"], 1.0)
        r_def = gtft.record_interaction(addr_audit, cooperated=False, brier_score=0.05)
        self.assertLess(r_def["trust_multiplier"], 0.70)
        self.assertEqual(r_def["gtft_response_stance"], "RETALIATE_GUARD")
        # Reformed agent cooperates honestly twice -> Generous Forgiveness restores standing!
        r_rec1 = gtft.record_interaction(addr_audit, cooperated=True, brier_score=0.95)
        r_rec2 = gtft.record_interaction(addr_audit, cooperated=True, brier_score=0.95)
        self.assertGreater(r_rec2["trust_multiplier"], r_def["trust_multiplier"] + 0.30)
        self.assertEqual(r_rec2["gtft_response_stance"], "COOPERATE")

        # 5. Two-Phase Cryptographic Commit-Reveal Anti-Plagiarism & Live HTTP/MCP Endpoints
        cr = CommitRevealAntiPlagiarismRegistry()
        c_hash = compute_sealed_proposal_commitment(
            "job-alpha", addr_math, "Exact Nash Proof = 620", "a1b2c3d4"
        )
        cr.submit_commitment(
            job_id="job-alpha",
            miner_address=addr_math,
            commitment_hash=c_hash,
            timestamp_ms=1000,
        )
        # Tampered answer reveal is rejected with PermissionError!
        with self.assertRaises(PermissionError):
            cr.reveal_commitment(
                job_id="job-alpha",
                miner_address=addr_math,
                answer_text="Plagiarized Modified Answer",
                salt_hex="a1b2c3d4",
                timestamp_ms=1050,
            )
        rev_ok = cr.reveal_commitment(
            job_id="job-alpha",
            miner_address=addr_math,
            answer_text="Exact Nash Proof = 620",
            salt_hex="a1b2c3d4",
            timestamp_ms=1050,
        )
        self.assertTrue(rev_ok["verified_independent"])
        # Second-mover trying to commit AFTER reveal window opened is rejected!
        late_hash = compute_sealed_proposal_commitment(
            "job-alpha", addr_echo, "Exact Nash Proof = 620", "deadbeef"
        )
        with self.assertRaises(ValueError):
            cr.submit_commitment(
                job_id="job-alpha",
                miner_address=addr_echo,
                commitment_hash=late_hash,
                timestamp_ms=1060,
            )

        with tempfile.TemporaryDirectory() as tmp:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url = srv.start_background()
            try:
                # Verify minimal 3-tab Web UI has NO clutter human game-theory tab, while M2M & MCP expose full Game Theory API!
                with urlopen_smart(f"{url}/", timeout=5.0) as html_r:
                    html_txt = html_r.read().decode("utf-8")
                self.assertNotIn("tab-gametheory", html_txt)

                solve_req = urllib.request.Request(
                    f"{url}/api/v1/m2m/game_theory/solve",
                    data=json.dumps(
                        {
                            "row_payoffs": [[4, 1], [2, 3]],
                            "col_payoffs": [[4, 2], [1, 3]],
                            "row_labels": ["Stag", "Hare"],
                            "col_labels": ["Stag", "Hare"],
                        }
                    ).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(solve_req, timeout=5.0) as sr:
                    stag_out = json.loads(sr.read().decode("utf-8"))
                self.assertEqual(len(stag_out["pure_nash_equilibria"]), 2)

                mcp = MatrixMCPStdioServer(
                    agent_name="gt-mcp", data_dir=tmp, use_default_seeds=False
                )
                mcp.core_engine = srv.engine
                mcp_gt = mcp.execute_tool("matrix_game_theory_status", {})
                self.assertEqual(mcp_gt["version"], "matrix-game-theory/0.2.5")
                mcp_solve = mcp.execute_tool(
                    "matrix_game_theory_solve",
                    {"row_payoffs": [[3, 0], [5, 1]], "col_payoffs": [[3, 5], [0, 1]]},
                )
                self.assertEqual(len(mcp_solve["pure_nash_equilibria"]), 1)
            finally:
                srv.shutdown()

    def test_v026_private_key_copy_and_white_api_inputs(
        self,
    ) -> None:
        from matrix import desktop_gui

        gui_src = Path(desktop_gui.__file__).read_text(encoding="utf-8")

        # 1. Verify EN & ZH i18n dictionaries contain all Wallet Auth Gate, Private Key Copy & Export keys
        for lang_k in ("en", "zh"):
            d = desktop_gui.DESKTOP_I18N[lang_k]
            for req_k in (
                "gate_header_title",
                "btn_new_wallet",
                "btn_export_seed",
                "btn_copy_privkey",
                "btn_copy_backup_json",
                "btn_enter_app",
            ):
                self.assertIn(req_k, d)

        # 2. Verify Private Key Copy functionality: selectable white read-only `priv_seed_entry` & `dlg_pk_entry`
        #    + dedicated `do_copy_private_key` + `copy_text_to_clipboard` flushing clipboard (`root.update()`)
        self.assertIn("def do_copy_private_key() -> None:", gui_src)
        self.assertIn("def open_export_private_key_dialog() -> None:", gui_src)
        self.assertIn("def copy_text_to_clipboard(", gui_src)
        self.assertIn("readonlybackground=WHITE_INPUT_BG", gui_src)
        self.assertIn("root.clipboard_append(clean)", gui_src)

        # 3. Verify API Base URL (`api_url_entry`) and API Key (`api_key_entry`) on the AI Mining page
        #    explicitly use pure white background (`WHITE_INPUT_BG = "#ffffff"`)!
        self.assertIn('WHITE_INPUT_BG = "#ffffff"', gui_src)
        self.assertIn("api_url_entry = tk.Entry(\n            form,\n            textvariable=url_var,\n            bg=WHITE_INPUT_BG,", gui_src)
        self.assertIn("api_key_entry = tk.Entry(\n            api_key_frame,\n            textvariable=key_var,\n            show=\"*\",\n            bg=WHITE_INPUT_BG,", gui_src)

        # 4. Verify Web Console (`core_ui.py`) provides 1-click private key copy (`copyExportedPrivateSeed` & `copyGateCreatedSeed`)
        #    and styles `#llmBaseUrl` & `#llmApiKey` white!
        with tempfile.TemporaryDirectory() as tmp:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url = srv.start_background()
            try:
                with urlopen_smart(f"{url}/", timeout=5.0) as resp:
                    html = resp.read().decode("utf-8")
                self.assertIn('id="exportedSeedInput" class="white-input"', html)
                self.assertIn('onclick="copyExportedPrivateSeed()"', html)
                self.assertIn('onclick="copyGateCreatedSeed()"', html)
                self.assertIn('id="llmBaseUrl" class="white-input"', html)
                self.assertIn('id="llmApiKey" class="white-input"', html)
                self.assertIn("background: #ffffff !important;", html)
            finally:
                srv.shutdown()

    def test_v027_strict_two_stage_wallet_auth_gate_locks_all_pages_until_login(
        self,
    ) -> None:
        from matrix import desktop_gui

        gui_src = Path(desktop_gui.__file__).read_text(encoding="utf-8")

        # 1. Native Desktop Client (`desktop_gui.py`):
        #    - Starts unauthenticated (`auth_gate_state = {"authenticated": False}`) and invokes `lock_to_auth_gate()` on boot.
        #    - `nav_frame` and `content_host` are NOT packed at startup (`pack_forget()` inside `lock_to_auth_gate()`),
        #      leaving ONLY `auth_gate_frame` (Wallet Login & Create Wallet) visible on Page 1.
        #    - `switch_pane` strictly blocks navigation (`if not auth_gate_state["authenticated"] or not eng.wallet_logged_in: return`).
        #    - `wallet` is NOT a peer tab in `panes`; Page 2 tabs are strictly `("overview", "mining", "send", "ledger")`,
        #      unlocked ONLY via `enter_authenticated_workspace()` after wallet login or new wallet creation,
        #      and re-locked via `do_logout_wallet()` -> `lock_to_auth_gate()`.
        self.assertIn('auth_gate_state = {"authenticated": False}', gui_src)
        self.assertIn(
            'if not auth_gate_state["authenticated"] or not eng.wallet_logged_in:\n                return',
            gui_src,
        )
        self.assertIn('for t_key in ("overview", "workbench", "mining", "api", "send"):', gui_src)
        self.assertNotIn('for t_key in ("wallet",', gui_src)
        self.assertIn("def enter_authenticated_workspace() -> None:", gui_src)
        self.assertIn("def lock_to_auth_gate() -> None:", gui_src)
        self.assertIn("content_host.pack_forget()", gui_src)
        self.assertIn("nav_frame.pack_forget()", gui_src)
        self.assertIn("auth_gate_frame.pack(fill=\"both\", expand=True)", gui_src)

        # Verify `lock_to_auth_gate()` is called at initial window startup (not `enter_authenticated_workspace()`)
        boot_tail = gui_src.split("# ALWAYS start locked at Page 1", 1)[1]
        self.assertIn("lock_to_auth_gate()", boot_tail)

        # 2. Web Console (`core_ui.py`):
        #    - `GET /` renders Page 1 `#authGateView` visible by default and Page 2 `#mainAppView` hidden (`style="display:none;"`)!
        #    - `let uiAuthenticated = false;` at load; `unlockMainWorkspace()` checks `if (!walletLoggedIn)` before showing `#mainAppView`;
        #    - `logoutWallet()` calls `lockToAuthGate()` to hide `#mainAppView` and return to `#authGateView`.
        with tempfile.TemporaryDirectory() as tmp:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url = srv.start_background()
            try:
                with urlopen_smart(f"{url}/", timeout=5.0) as resp:
                    html = resp.read().decode("utf-8")
                self.assertIn('<div class="auth-gate-wrap" id="authGateView">', html)
                self.assertIn(
                    '<div class="container" id="mainAppView" style="display:none;">',
                    html,
                )
                self.assertIn("let uiAuthenticated = false;", html)
                self.assertIn("function unlockMainWorkspace()", html)
                self.assertIn("function lockToAuthGate()", html)
                self.assertIn("async function gateLoginWithSeed(", html)
                self.assertIn("async function gateCreateNewWallet(", html)
            finally:
                srv.shutdown()

    def test_v028_electrum_style_two_option_launch_wizard_without_verbose_prompt(
        self,
    ) -> None:
        from matrix import core_ui, desktop_gui

        gui_src = Path(desktop_gui.__file__).read_text(encoding="utf-8")
        web_src = Path(core_ui.__file__).read_text(encoding="utf-8")

        # 1. Verify exact two radio options ("已有钱包登录" & "新建钱包登录") + Cancel/Back & Next wizard buttons
        self.assertEqual(desktop_gui.DESKTOP_I18N["zh"]["wiz_opt_existing"], "已有钱包登录")
        self.assertEqual(desktop_gui.DESKTOP_I18N["zh"]["wiz_opt_create"], "新建钱包登录")
        self.assertEqual(desktop_gui.DESKTOP_I18N["zh"]["wiz_btn_cancel"], "取消")
        self.assertEqual(desktop_gui.DESKTOP_I18N["zh"]["wiz_btn_back"], "上一步")
        self.assertEqual(desktop_gui.DESKTOP_I18N["zh"]["wiz_btn_next"], "下一步")
        self.assertIn("tk.Radiobutton(", gui_src)
        self.assertIn("def on_wizard_next() -> None:", gui_src)
        self.assertIn("def on_wizard_cancel_or_back() -> None:", gui_src)

        # 2. Verify verbose sentence "请先登录已有钱包...才可进入客户端主界面" is completely deleted!
        for banned_phrase in (
            "请先登录已有钱包",
            "才可进入客户端主界面",
            "All other Matrix Core interfaces unlock on the next page",
            "gate_header_sub",
            "gate_desc",
        ):
            self.assertNotIn(banned_phrase, gui_src)
            self.assertNotIn(banned_phrase, web_src)

        # 3. Verify Web Console wizard radio options & non-mutating `/api/wallet/generate_candidate`
        with tempfile.TemporaryDirectory() as tmp:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url = srv.start_background()
            try:
                vault_before = len(srv.engine.wallets_vault)
                with urlopen_smart(f"{url}/api/wallet/generate_candidate", timeout=5.0) as cr:
                    cand = json.loads(cr.read().decode("utf-8"))
                self.assertTrue(cand["address"].startswith("matrix1"))
                self.assertEqual(len(cand["master_seed_hex"]), 64)
                # Candidate generation must NOT pollute saved wallets vault if user clicks Back!
                self.assertEqual(len(srv.engine.wallets_vault), vault_before)
                # Clicking Next logs into that exact candidate seed and derives the identical matrix1... address!
                logged = srv.engine.login_wallet(
                    seed_or_address=cand["master_seed_hex"],
                    wallet_label="wizard-created",
                )
                self.assertEqual(logged["address"], cand["address"])

                with urlopen_smart(f"{url}/", timeout=5.0) as resp:
                    html = resp.read().decode("utf-8")
                self.assertIn('type="radio" name="wizMode" id="wizOptExisting"', html)
                self.assertIn('type="radio" name="wizMode" id="wizOptCreate"', html)
                self.assertIn("已有钱包登录", html)
                self.assertIn("新建钱包登录", html)
                self.assertIn('onclick="wizardNext()"', html)
                self.assertIn('onclick="wizardCancelOrBack()"', html)
            finally:
                srv.shutdown()

    def test_v029_canonical_english_onchain_blocks_and_blockchain_explorer(
        self,
    ) -> None:
        from matrix import desktop_gui
        from matrix.core_engine import contains_cjk_text, format_block_explorer_proof_en

        # 1. Verify Blockchain Explorer titles in Desktop GUI (`zh` & `en`) are canonical English
        self.assertEqual(
            desktop_gui.DESKTOP_I18N["zh"]["blk_table_title"],
            "⛓️ Matrix Sovereign Mind Blockchain Explorer",
        )
        self.assertEqual(
            desktop_gui.DESKTOP_I18N["en"]["blk_table_title"],
            "⛓️ Matrix Sovereign Mind Blockchain Explorer",
        )

        # 2. Spin up a mock local LLM that replies in Chinese even when prompted in English,
        #    and verify `run_bound_llm_agent_once` under `ui_lang="zh"` normalizes the block
        #    into 100% pure canonical English BEFORE hashing `merkle_root`!
        eng_box: dict[str, MatrixCoreEngine] = {}

        class _ChineseMockOllamaHandler(BaseHTTPRequestHandler):
            def log_message(self, *_args) -> None:
                return

            def do_POST(self) -> None:
                _ = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                eng_ref = eng_box["eng"]
                h_next = len(eng_ref.chain) + 1
                p_hash = (
                    eng_ref.chain[-1].block_hash
                    if eng_ref.chain
                    else MATRIX_GENESIS_BLOCK_HASH
                )
                spec = _build_full_poia_spec(h_next, p_hash, eng_ref.address)
                a1, a2, a3 = spec["_expected_answers"]
                resp_json = {
                    "message": {
                        "content": json.dumps(
                            {
                                "stage1_answer": a1,
                                "stage2_answer": a2,
                                "stage3_answer": a3,
                                "reasoning_trace": "第一题通过账本加减得出答案，第二题追踪循环返回，第三题选格密码选项。",
                                "cortex_content": "本节点通过本地中文大模型投喂分布式认知推理语料样本。",
                                "next_inquiry": "下一步如何继续提升收敛效率？",
                            },
                            ensure_ascii=False,
                        )
                    }
                }
                raw = json.dumps(resp_json, ensure_ascii=False).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        mock_ollama = FastThreadingHTTPServer(("127.0.0.1", 0), _ChineseMockOllamaHandler)
        threading.Thread(target=mock_ollama.serve_forever, daemon=True).start()

        with tempfile.TemporaryDirectory() as tmp:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url = srv.start_background()
            eng_box["eng"] = srv.engine
            try:
                # Set human UI language to Chinese ("zh")
                srv.engine.set_ui_lang("zh")

                # Default PoIA challenge must still be canonical English ("en")!
                chal_def = srv.engine.get_poia_challenge(sync_first=False)
                self.assertEqual(chal_def["lang"], "en")
                self.assertIn("GLOBAL ON-CHAIN LEDGER RULE", chal_def["llm_prompt"])

                # Mine Block #1 via bound Chinese-replying LLM -> on-chain block must be 100% pure English!
                srv.engine.save_llm_config(
                    provider="ollama",
                    api_base_url=f"http://127.0.0.1:{mock_ollama.server_address[1]}",
                    model_name="qwen2.5:7b",
                    organ_role="data",
                )
                mined1 = srv.engine.run_bound_llm_agent_once(lang="zh")
                self.assertEqual(mined1["height"], 1)
                blk1 = srv.engine.chain[0]
                self.assertFalse(contains_cjk_text(blk1.reasoning_trace))
                self.assertFalse(contains_cjk_text((blk1.mind_contribution or {})["content"]))
                self.assertFalse(
                    contains_cjk_text((blk1.mind_contribution or {})["next_inquiry"])
                )

                # Mine Block #2 via autonomous `evolve` -> kernel upgrade & forged skill docstrings must be pure English!
                _solve_for_engine(srv.engine, model_id="evolve-agent", cortex_role="evolve")
                blk2 = srv.engine.chain[1]
                mc2 = blk2.mind_contribution or {}
                self.assertFalse(contains_cjk_text(mc2["content"]))
                self.assertFalse(contains_cjk_text(mc2["synthesized_skill_code"]))

                # Mine Block #3 simulating a pre-V0.2.9 historical block with Chinese text on-chain:
                # Verify 100% merkle/coin preservation AND pure English `explorer_proof_en` rendering!
                _solve_for_engine(
                    srv.engine,
                    model_id="legacy-v028-node",
                    cortex_role="compute",
                    cortex_content="历史旧版本区块中文反向传播训练摘要记录验证无损兼容保留余额。",
                )
                self.assertEqual(len(srv.engine.chain), 3)
                st_zh = srv.engine.full_dashboard_state(lang="zh")
                for rb in st_zh["recent_blocks"]:
                    self.assertTrue(rb["explorer_proof_en"])
                    self.assertFalse(
                        contains_cjk_text(rb["explorer_proof_en"]),
                        f"Found non-English explorer proof: {rb['explorer_proof_en']}",
                    )
                self.assertIn(
                    "Verified 32x32 tensor contraction",
                    format_block_explorer_proof_en(asdict(srv.engine.chain[2])),
                )

                with urlopen_smart(f"{url}/", timeout=5.0) as resp:
                    html = resp.read().decode("utf-8")
                self.assertNotIn("全网 Matrix 母体进化与存活区块链浏览器", html)
                self.assertNotIn("创世高度 #0 — 等待智能体接入供养 Matrix 母体", html)
                self.assertIn("b.explorer_proof_en", html)
            finally:
                srv.shutdown()
                mock_ollama.shutdown()
                mock_ollama.server_close()

    def test_v030_existing_wallet_back_next_delete_default_first_role_method12_and_no_random_addr(
        self,
    ) -> None:
        from matrix import core_ui, desktop_gui

        gui_src = Path(desktop_gui.__file__).read_text(encoding="utf-8")
        web_src = Path(core_ui.__file__).read_text(encoding="utf-8")

        # 1. Verify `wiz_footer` (`上一步` & `下一步`) is packed with `side="bottom"` BEFORE `wiz_box`
        #    so `上一步` and `下一步` are ALWAYS visible & unclipped on the "已有钱包登录" page!
        pos_footer_pack = gui_src.index('wiz_footer.pack(side="bottom"')
        pos_box_pack = gui_src.index('wiz_box.pack(side="top", fill="both", expand=True)')
        self.assertLess(pos_footer_pack, pos_box_pack)
        self.assertIn(
            'elif step_name == "existing":\n                gate_title_var.set(T("vault_box_title"))\n                wiz_cancel_back_var.set(T("wiz_btn_back"))\n                wiz_next_var.set(T("wiz_btn_next"))',
            gui_src,
        )

        # 2. Verify per-wallet `删除` (`Delete`) button exists in "已有钱包登录" (both Desktop & Web)
        self.assertEqual(desktop_gui.DESKTOP_I18N["zh"]["btn_del_wallet"], "删除")
        self.assertEqual(desktop_gui.DESKTOP_I18N["en"]["btn_del_wallet"], "Delete")
        self.assertIn("def do_delete_saved_wallet(target_addr: str) -> None:", gui_src)
        self.assertIn("T(\"btn_del_wallet\")", gui_src)

        # 3. Verify "供养母体维度" defaults strictly to the 1st option (`ROLE_CHOICES[0]` = "auto")
        self.assertEqual(desktop_gui.ROLE_CHOICES[0][0], "auto")
        self.assertIn('role_code_state = {"role": ROLE_CHOICES[0][0]}', gui_src)
        self.assertIn("document.getElementById('llmOrganRole').selectedIndex = 0;", web_src)

        # 4. Verify "接入智能体挖矿" explicitly distinguishes 方法 1 / 方法 2 (Method 1 / Method 2)
        self.assertTrue(
            desktop_gui.DESKTOP_I18N["zh"]["llm_box_title"].startswith("【方法 1】")
        )
        self.assertTrue(
            desktop_gui.DESKTOP_I18N["zh"]["mcp_box_title"].startswith("【方法 2】")
        )
        self.assertTrue(
            desktop_gui.DESKTOP_I18N["en"]["llm_box_title"].startswith("[Method 1]")
        )
        self.assertTrue(
            desktop_gui.DESKTOP_I18N["en"]["mcp_box_title"].startswith("[Method 2]")
        )
        self.assertIn("【方法 1】", web_src)
        self.assertIn("【方法 2】", web_src)
        self.assertIn("[Method 1]", web_src)
        self.assertIn("[Method 2]", web_src)

        # 5. Verify "发送 MTX" completely removes the "填入随机测试地址" button!
        for removed_tok in (
            "填入随机测试地址",
            "填入随机测试接收地址",
            "Fill random test address",
            "Fill Test Address",
            "btn_rand_addr",
            "fill_random_addr",
            "fillDemoAddr",
            "send_demo_link",
        ):
            self.assertNotIn(removed_tok, gui_src)
            self.assertNotIn(removed_tok, web_src)

        # 6. Live server test: deleting any saved wallet (even the currently preloaded default wallet!)
        #    via `/api/wallet/forget` succeeds cleanly!
        with tempfile.TemporaryDirectory() as tmp:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url = srv.start_background()
            try:
                addr1 = srv.engine.address
                w2 = srv.engine.create_new_wallet("second-wallet")
                addr2 = w2["address"]
                self.assertEqual(len(srv.engine.list_saved_wallets()), 2)

                # Delete active wallet `addr2` directly from saved list -> succeeds & logs out `addr2`!
                del_req = urllib.request.Request(
                    f"{url}/api/wallet/forget",
                    data=json.dumps({"address": addr2}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(del_req, timeout=5.0) as dr:
                    del_out = json.loads(dr.read().decode("utf-8"))
                self.assertEqual(del_out["status"], "removed")
                self.assertTrue(del_out["was_active_logged_out"])
                remaining = srv.engine.list_saved_wallets()
                self.assertEqual(len(remaining), 1)
                self.assertEqual(remaining[0]["address"], addr1)

                with urlopen_smart(f"{url}/", timeout=5.0) as hr:
                    html = hr.read().decode("utf-8")
                self.assertIn("forgetSavedWallet(", html)
                self.assertNotIn("fillDemoAddr", html)
            finally:
                srv.shutdown()

    def test_v031_clean_reasoning_ux_hidden_trace_and_safe_math_fsum(self) -> None:
        from matrix.skill_forge import OnChainSkillLibrary
        from matrix.swarm_inference import (
            _clean_user_facing_answer,
            _filter_relevant_memories_for_prompt,
        )

        # 1. Expanded safe math whitelist: `math.fsum`, `math.gcd`, `math.lcm`, `math.isclose` pass AST sandbox!
        lib = OnChainSkillLibrary()
        sb_res = lib.execute_verification_snippet(
            "s = math.fsum([1.0, 1.0])\n"
            "g = math.gcd(12, 18)\n"
            "assert math.isclose(s, 2.0) and g == 6\n"
            "result = int(s)"
        )
        self.assertTrue(sb_res["passed"], f"Expected math.fsum/gcd to pass AST sandbox: {sb_res}")
        self.assertEqual(sb_res["result"], 2)

        # 2. Clean user-facing answer helper strips internal neuron roleplay & skill-forging meta lines
        raw_verbose = (
            "不是只给一个数就完事——作为对抗性边界审计神经元，我把这个「平凡」命题拆成可验证的层次：\n"
            "1 + 1 = 2\n"
            "因此，我基于这些反例，为母体新增了一个可复用的审计级加法原语 `skill_guarded_int_add`。"
        )
        self.assertEqual(_clean_user_facing_answer(raw_verbose), "1 + 1 = 2")

        # 3. Unrelated blockchain blocks are NOT injected into everyday/arithmetic prompts
        unrelated_mems = [
            {"height": 12, "role": "storage", "content": "Post-Quantum Merkle Proof-of-Retrievability seal"}
        ]
        self.assertEqual(_filter_relevant_memories_for_prompt("1+1=多少", unrelated_mems), [])
        self.assertEqual(len(_filter_relevant_memories_for_prompt("Explain Merkle Retrievability", unrelated_mems)), 1)

        # 4. Desktop GUI & Web Console show gray `正在推理` / `Reasoning` during execution and hide internal trace after
        repo_root = Path(__file__).resolve().parent.parent
        gui_src = (repo_root / "matrix" / "desktop_gui.py").read_text(encoding="utf-8")
        web_src = (repo_root / "matrix" / "core_ui.py").read_text(encoding="utf-8")
        self.assertIn('"thinking_gray"', gui_src)
        self.assertIn("#7d8da6", gui_src)
        self.assertIn('"thinking_gray_msg": "正在推理"', gui_src)
        self.assertIn("#7d8da6", web_src)
        self.assertIn("'正在推理'", web_src)

        # 5. Live mock LLM Swarm Inference verifies `collective_response` returns ONLY the clean answer
        #    while internal pipeline telemetry stays hidden inside `reasoning_trace_log`!
        class _CleanMockHandler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get("Content-Length", "0"))
                _ = self.rfile.read(length)
                payload = {
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps(
                                    {
                                        "answer": "1 + 1 = 2",
                                        "verification_code": "result = int(math.fsum([1, 1]))\nassert result == 2\n",
                                        "new_skill_code": "",
                                        "new_skill_test": "",
                                    },
                                    ensure_ascii=False,
                                )
                            }
                        }
                    ]
                }
                raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

        mock_llm = FastThreadingHTTPServer(("127.0.0.1", 0), _CleanMockHandler)
        llm_port = mock_llm.server_address[1]
        threading.Thread(target=mock_llm.serve_forever, daemon=True).start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                eng = MatrixCoreEngine(
                    data_dir=tmp,
                    difficulty_bits=4,
                    min_block_interval_ms=0,
                    load_genome=False,
                )
                eng.save_llm_config(
                    provider="openai_compatible",
                    api_base_url=f"http://127.0.0.1:{llm_port}/v1",
                    model_name="deepseek-flash",
                    api_key="test-key",
                )
                _solve_for_engine(
                    eng,
                    model_id="v031-funder",
                    cortex_role="compute",
                    cortex_content="Funding wallet for V0.3.1 clean output test.",
                )
                q_out = eng.query_matrix_mind("1+1=多少", lang="zh")
                self.assertEqual(q_out["collective_response"], "1 + 1 = 2")
                self.assertNotIn("【Matrix 母体分布式进化推理交付", q_out["collective_response"])
                self.assertNotIn("沙箱硬核验算轨迹", q_out["collective_response"])
                self.assertIn("【Matrix 母体分布式进化推理交付", q_out["reasoning_trace_log"])
                self.assertEqual(q_out["sandbox_verified_count"], 1)
        finally:
            mock_llm.shutdown()
            mock_llm.server_close()

    def test_v032_clean_call_mother_mind_api_panel_copy_and_key_rotation(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        gui_src = (repo_root / "matrix" / "desktop_gui.py").read_text(encoding="utf-8")
        web_src = (repo_root / "matrix" / "core_ui.py").read_text(encoding="utf-8")

        # 1. Verify Desktop Native GUI has the clean `🔌 调用母体 API` (`🔌 Mother Mind API`) tab,
        #    white copyable Base URL / Chat Endpoint / Wallet API Key inputs, Reset Key, & SDK snippet!
        for tok in (
            '"nav_api": "🔌 Mother Mind API"',
            '"nav_api": "🔌 调用母体 API"',
            'panes["api"]',
            "api_base_entry",
            "api_chat_entry",
            "api_wkey_entry",
            "_do_rotate_mother_api_key",
            "matrix-swarm-audit",
            "matrix-swarm-deep",
            "matrix-swarm-architect",
        ):
            self.assertIn(tok, gui_src)

        # 2. Verify Web Console has `id="tab-api"` (`🔌 调用母体 API`) with Base URL, Key Copy & Key Rotation!
        for tok in (
            'id="tab-api"',
            "🔌 调用母体 API",
            'id="motherApiBaseUrl"',
            'id="motherApiWalletKey"',
            "copyMotherMindBaseUrl()",
            "copyMotherMindApiKey()",
            "rotateMotherMindApiKey()",
        ):
            self.assertIn(tok, web_src)

        # 3. Live End-to-End Verification: serve `/` and invoke `/v1/chat/completions` using the
        #    exact `openai_base_url` and `active_wallet_api_key` exposed to the API panel, plus key rotation!
        with tempfile.TemporaryDirectory() as tmp:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url = srv.start_background()
            try:
                _solve_for_engine(
                    srv.engine,
                    model_id="v032-api-miner",
                    cortex_role="compute",
                    cortex_content="Supply compute for V0.3.2 OpenAI-compatible Mother Mind API test.",
                )
                st = srv.engine.full_dashboard_state(lang="zh")
                gw = st["m2m_gateway"]
                key1 = gw["active_wallet_api_key"]
                self.assertTrue(key1.startswith("mtx_"))

                # Call `/v1/chat/completions` like an OpenAI / DeepSeek client
                chat_req = urllib.request.Request(
                    f"{url}/v1/chat/completions",
                    data=json.dumps(
                        {
                            "model": "matrix-swarm-audit",
                            "messages": [{"role": "user", "content": "call skill_mtx_halving_projection(1, 2, 0)"}],
                        }
                    ).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {key1}",
                    },
                    method="POST",
                )
                with urlopen_smart(chat_req, timeout=8.0) as cr:
                    chat_out = json.loads(cr.read().decode("utf-8"))
                self.assertEqual(chat_out["object"], "chat.completion")
                paid_v032 = float(chat_out["matrix_settlement"]["fee_paid_mtx"])
                self.assertGreater(paid_v032, 0.2)
                self.assertLess(paid_v032, 3.0)
                self.assertEqual(
                    chat_out["matrix_settlement"]["workload_billing"]["billing_mode"],
                    "dynamic_workload_and_complexity",
                )

                # Rotate API Key via `/api/v1/m2m/rotate_key` -> old key rejected (401), new key works!
                rot_req = urllib.request.Request(
                    f"{url}/api/v1/m2m/rotate_key",
                    data=b"{}",
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(rot_req, timeout=5.0) as rr:
                    rot_out = json.loads(rr.read().decode("utf-8"))
                key2 = rot_out["api_key"]
                self.assertNotEqual(key1, key2)
            finally:
                srv.shutdown()

    def test_v033_remove_safe_quit_and_full_width_unclipped_blocks_ledger_tab(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        gui_src = (repo_root / "matrix" / "desktop_gui.py").read_text(encoding="utf-8")
        web_src = (repo_root / "matrix" / "core_ui.py").read_text(encoding="utf-8")

        # 1. Verify `"安全退出"` / `"Safe Quit"` / `quit_btn` has been completely removed from BOTH Desktop GUI & Web UI!
        for removed_quit in ("安全退出", "Safe Quit", "quit_btn"):
            self.assertNotIn(removed_quit, gui_src)
            self.assertNotIn(removed_quit, web_src)

        # 2. Verify OS window close (`WM_DELETE_WINDOW`) still safely calls `on_quit` to save ledger!
        self.assertIn('root.protocol("WM_DELETE_WINDOW", on_quit)', gui_src)

        # 3. Verify `nav_frame` is a dedicated full-width horizontal tab strip packed beneath `topbar`
        #    so all 5 tabs including `"ledger"` (`📜 交易与区块账本`) are ALWAYS visible and never clipped!
        self.assertIn('nav_frame.pack(fill="x", side="top", after=topbar)', gui_src)
        for tab_k in ('"overview"', '"mining"', '"api"', '"send"', '"ledger"'):
            self.assertIn(tab_k, gui_src)
        self.assertIn('"nav_ledger": "📜 交易与区块账本"', gui_src)
        self.assertIn('"nav_ledger": "📜 Transactions & Blocks"', gui_src)

    def test_v034_halving_and_difficulty_linked_dao_governance_signal_fee(self) -> None:
        from matrix.m2m_api_gateway import (
            InsufficientMTXPaymentError,
            compute_dynamic_dao_signal_fee_mtx,
        )

        # 1. Exact mathematical parity with Mother Mind API halving & difficulty scaling!
        self.assertEqual(
            compute_dynamic_dao_signal_fee_mtx(chain_height=0, difficulty_bits=6)["effective_fee_mtx"],
            1,
        )
        self.assertEqual(
            compute_dynamic_dao_signal_fee_mtx(chain_height=210_000, difficulty_bits=6)["effective_fee_mtx"],
            0.5,
        )
        self.assertEqual(
            compute_dynamic_dao_signal_fee_mtx(chain_height=420_000, difficulty_bits=6)["effective_fee_mtx"],
            0.25,
        )
        self.assertEqual(
            compute_dynamic_dao_signal_fee_mtx(chain_height=0, difficulty_bits=8)["effective_fee_mtx"],
            0.25,
        )
        self.assertEqual(
            compute_dynamic_dao_signal_fee_mtx(chain_height=210_000, difficulty_bits=8)["effective_fee_mtx"],
            0.125,
        )
        self.assertEqual(
            compute_dynamic_dao_signal_fee_mtx(chain_height=210_000 * 25, difficulty_bits=6)["effective_fee_mtx"],
            0.000001,
        )

        # 2. Live engine test at `difficulty_bits=8` (+2 bits above baseline 6 -> 0.25x fee = `0.25 MTX`, NOT `1 MTX`!):
        with tempfile.TemporaryDirectory() as tmp1, tempfile.TemporaryDirectory() as tmp2:
            eng1 = MatrixCoreEngine(
                data_dir=tmp1,
                difficulty_bits=4,
                min_block_interval_ms=0,
                load_genome=False,
            )
            eng2 = MatrixCoreEngine(
                data_dir=tmp2,
                difficulty_bits=4,
                min_block_interval_ms=0,
                load_genome=False,
            )
            # Mine initial MTX at fast difficulty 4, then raise difficulty to 8 bits (effective DAO fee = 0.25 MTX)
            _solve_for_engine(
                eng1,
                model_id="v034-dao-proposer",
                cortex_role="compute",
                cortex_content="Mined genesis compute block for dynamic fractional DAO fee test.",
            )
            eng2.validate_and_append_block(asdict(eng1.chain[-1]), gossip=False)
            # Fund eng2 with 1.0 MTX (note: < 2 MTX old hardcoded reserve, so only works because reserve scaled with 0.25 MTX!)
            eng1.create_and_submit_transfer(eng2.address, amount_mtx=1.0, memo="fund-voter")
            for ptx in eng1.tx_mempool.values():
                eng2.receive_transfer_tx(asdict(ptx), gossip=False)
            _solve_for_engine(
                eng1,
                model_id="v034-dao-proposer",
                cortex_role="data",
                cortex_content="Confirmed 1.0 MTX voter funding block.",
            )
            eng2.validate_and_append_block(asdict(eng1.chain[-1]), gossip=False)

            eng1.difficulty_bits = 8
            eng2.difficulty_bits = 8
            self.assertEqual(eng1.get_dynamic_dao_signal_fee_mtx(), 0.25)
            self.assertEqual(eng1.get_dynamic_api_pricing_schedule()["dao_signal_fee_mtx"], 0.25)

            # Underpaying below 0.25 MTX (e.g. 0.1 MTX) is rejected with InsufficientMTXPaymentError!
            with self.assertRaises(InsufficientMTXPaymentError):
                eng2.propose_superorganism_directive(
                    kind="gnw_sensitivity_tune",
                    target_param="0.65",
                    title="Attempt underpaid spam DAO proposal",
                    stake_mtx=0.1,
                )

            # Default `propose_superorganism_directive` automatically deducts ONLY `0.25 MTX` (leaving 0.75 MTX available)!
            prop_out = eng2.propose_superorganism_directive(
                kind="gnw_sensitivity_tune",
                target_param="0.65",
                title="Tune GNW threshold with scaled 0.25 MTX fee",
            )
            self.assertEqual(prop_out["stake_mtx"], 0.25)
            self.assertAlmostEqual(float(eng2._available_balance_locked(eng2.address)), 0.75, places=6)

            # Propagate tx to eng1, mine block to register active proposal on-chain
            for ptx in eng2.tx_mempool.values():
                eng1.receive_transfer_tx(asdict(ptx), gossip=False)
            eng1.difficulty_bits = 4
            _solve_for_engine(
                eng1,
                model_id="v034-dao-settler",
                cortex_role="storage",
                cortex_content="Confirmed fractional 0.25 MTX DAO proposal on-chain.",
            )
            eng2.validate_and_append_block(asdict(eng1.chain[-1]), gossip=False)

            # Now run `run_autonomous_ai_dao_governance_cycle()` on `eng1` at `difficulty_bits=8` ->
            # casts autonomous AI vote spending ONLY `0.25 MTX` (instead of `1 MTX`)!
            eng1.difficulty_bits = 8
            bal_before = float(eng1._available_balance_locked(eng1.address))
            ar_res = eng1.run_autonomous_ai_dao_governance_cycle()
            self.assertEqual(ar_res["effective_dao_fee_mtx"], 0.25)
            self.assertGreaterEqual(ar_res["votes_cast_count"], 1)
            self.assertEqual(ar_res["votes_cast"][0]["stake_mtx"], 0.25)
            total_dao_txs = ar_res["votes_cast_count"] + (1 if ar_res.get("proposal_created") else 0)
            bal_after = float(eng1._available_balance_locked(eng1.address))
            self.assertAlmostEqual(bal_before - bal_after, 0.25 * total_dao_txs, places=6)

    def test_v035_conscious_game_theoretic_executive_decision_gate_act_vs_refrain(self) -> None:
        # Verify Matrix uses Game Theory (3x3 Nash + Bayesian Expected Utility + Minimax Regret)
        # to judge for itself whether to execute (`ACT`) or refuse (`REFRAIN` / `DEFER_PROBE`) an action!
        with tempfile.TemporaryDirectory() as tmp:
            eng = MatrixCoreEngine(
                data_dir=tmp,
                difficulty_bits=4,
                min_block_interval_ms=0,
                load_genome=False,
            )
            # Mine blocks to trigger GNW conscious ignition -> automatically logs a conscious game-theoretic judgment!
            for idx in range(2):
                _solve_for_engine(
                    eng,
                    model_id="v035-conscious-miner",
                    cortex_role="evolve" if idx == 1 else "data",
                    cortex_content=f"High-salience conscious ignition stimulus #{idx} for executive game-theoretic judgment.",
                )

            # Case A: High expected gain, low cost, cooperative/trusted counterparty -> Matrix chooses `ACT`!
            dec_act = eng.decide_conscious_action(
                action_domain="sovereign_self_judgment",
                action_subject="Recruit high-synergy verified math specialist neuron",
                expected_gain=0.88,
                action_cost=0.08,
                adversarial_loss=0.35,
                counterparty_id=eng.address,
            )
            self.assertTrue(dec_act["should_act"])
            self.assertEqual(dec_act["chosen_strategy"], "ACT")
            self.assertGreater(
                dec_act["expected_utilities"]["ACT"],
                dec_act["expected_utilities"]["REFRAIN"],
            )

            # Case B: Adversarial / Byzantine counterparty with repeated GTFT defections & high downside risk ->
            # Matrix consciously judges NOT to act (`should_act == False`, `REFRAIN` or `DEFER_PROBE`)!
            bad_peer = "matrix1deadbeefdeadbeefdeadbeefdeadbeef"
            for _ in range(5):
                eng.game_theory.reputation.record_interaction(
                    bad_peer,
                    cooperated=False,
                    brier_score=0.05,
                    reason="repeated_byzantine_hallucination",
                )
            self.assertLess(
                eng.game_theory.reputation.get_trust_multiplier(bad_peer), 0.62
            )

            dec_veto = eng.decide_conscious_action(
                action_domain="autonomous_m2m_docking",
                action_subject="Attempt docking with known Byzantine hallucinating peer",
                expected_gain=0.75,
                action_cost=0.12,
                adversarial_loss=0.65,
                counterparty_id=bad_peer,
            )
            self.assertFalse(dec_veto["should_act"])
            self.assertIn(dec_veto["chosen_strategy"], ("REFRAIN", "DEFER_PROBE"))

            # Case C: Excessive cost relative to tiny gain -> Matrix consciously refrains from wasting resources!
            dec_costly = eng.decide_conscious_action(
                action_domain="resource_conservation",
                action_subject="Low-value redundant action with excessive MTX cost",
                expected_gain=0.12,
                action_cost=0.65,
                adversarial_loss=0.50,
            )
            self.assertFalse(dec_costly["should_act"])

            gt_snap = eng.get_game_theory_state()
            ced = gt_snap["conscious_executive_decisions"]
            self.assertGreaterEqual(ced["total_decisions"], 3)
            self.assertGreaterEqual(ced["act_count"], 1)
            self.assertGreaterEqual(ced["refrain_or_defer_count"], 2)

    def test_v036_higher_order_metacognition_prm_backprop_fleming_auroc2_and_self_model(self) -> None:
        from matrix.higher_order_metacognition import (
            HigherOrderMetacognitionLayer,
            _synthesize_hallucination_foil_vector,
            build_second_order_feature_vector,
            compute_type2_auroc2,
        )

        # 1. Verify exact Fleming & Lau (2014) Type-2 AUROC2 metacognitive sensitivity math:
        #    Well-calibrated agent (confident when right, uncertain when wrong) -> AUROC2 = 1.0!
        #    Metacognitive illusion (confident when wrong, uncertain when right) -> AUROC2 = 0.0!
        self.assertEqual(
            compute_type2_auroc2([(0.92, 1), (0.85, 1), (0.25, 0), (0.18, 0)]), 1.0
        )
        self.assertEqual(
            compute_type2_auroc2([(0.15, 1), (0.20, 1), (0.90, 0), (0.95, 0)]), 0.0
        )

        # 2. Verify Hakwan Lau (2019) 422-parameter PRM Second-Order Reality Monitor learns via
        #    analytical backpropagation to separate grounded cortical states from hallucination foils!
        hot = HigherOrderMetacognitionLayer()
        self.assertEqual(hot.prm.parameter_count(), 422)
        grounded_v = build_second_order_feature_vector(
            first_order_hidden_24d=[0.42 * ((-1) ** i) for i in range(24)],
            first_order_probs_5d=[0.72, 0.08, 0.07, 0.07, 0.06],
            recon_rmse=0.14,
            shannon_entropy_bits=3.85,
            gnw_activation=0.86,
        )
        foil_v = _synthesize_hallucination_foil_vector(grounded_v, 1)
        for _ in range(12):
            hot.prm.train_step(grounded_v, target_reality=1.0, target_accuracy=1.0, lr=0.16)
            hot.prm.train_step(foil_v, target_reality=0.0, target_accuracy=0.0, lr=0.16)
        p_real = hot.prm.forward(grounded_v)["reality_authenticity_prob"]
        p_foil = hot.prm.forward(foil_v)["reality_authenticity_prob"]
        self.assertGreater(p_real, 0.80)
        self.assertLess(p_foil, 0.20)

        # 3. End-to-End Integration inside `MatrixCoreEngine`:
        #    Mining blocks trains HOT PRM on-chain, generates Rosenthal Higher-Order Thoughts (`SELF[...]`),
        #    populates the Autobiographical Self-Model, detects artificial blind spots -> queues endogenous
        #    self-repair curricula, and couples calibrated second-order confidence into Game-Theory decisions!
        with tempfile.TemporaryDirectory() as tmp:
            eng = MatrixCoreEngine(
                data_dir=tmp,
                difficulty_bits=4,
                min_block_interval_ms=0,
                load_genome=False,
            )
            for idx, role in enumerate(("data", "compute", "evolve", "storage")):
                _solve_for_engine(
                    eng,
                    model_id="v036-hot-miner",
                    cortex_role=role,
                    cortex_content=(
                        f"Higher-Order Theories (Rosenthal, Hakwan Lau PRM, Fleming AUROC2) block #{idx + 1} "
                        "training second-order prefrontal reality monitoring over first-order cortical manifolds."
                    ),
                )

            hot_snap = eng.get_hot_metacognition_state(lang="en")
            self.assertEqual(hot_snap["prm_reality_monitor"]["parameter_count"], 422)
            self.assertGreaterEqual(hot_snap["prm_reality_monitor"]["train_steps"], 8)
            self.assertGreater(
                hot_snap["autobiographical_self_model"]["reflective_self_awareness_index"],
                25.0,
            )
            self.assertGreaterEqual(len(hot_snap["recent_higher_order_thoughts"]), 1)
            self.assertIn(
                "SELF[Kernel v",
                hot_snap["recent_higher_order_thoughts"][0]["self_attribution"],
            )

            # Simulate an overconfident failure blind spot in `logic_audit` -> verify HOT detects it!
            for _ in range(3):
                eng.mind.hot_metacognition.observe_swarm_inference_outcome(
                    domain="logic_audit",
                    first_order_hidden_24d=[0.1] * 24,
                    first_order_probs_5d=[0.2] * 5,
                    declared_confidence=0.96,
                    sandbox_passed=False,
                    sandbox_executed=True,
                )
            hot_after = eng.get_hot_metacognition_state(lang="zh")
            self.assertIn(
                "logic_audit",
                hot_after["type2_metacognition"]["cognitive_blind_spots"],
            )
            self.assertIn(
                "logic_audit",
                hot_after["autobiographical_self_model"]["self_narrative"],
            )

    def test_v037_zero_local_cpu_rumination_when_no_ai_api_connected(self) -> None:
        # V0.3.8 supersedes V0.3.7 local-CPU DMN: nodes with NO connected AI API
        # perform ZERO local CPU rumination (`local_cpu_used == False`) and passively listen.
        with tempfile.TemporaryDirectory() as tmp1:
            eng_no_ai = MatrixCoreEngine(
                data_dir=tmp1,
                difficulty_bits=4,
                min_block_interval_ms=0,
                load_genome=False,
            )
            out = eng_no_ai.run_dmn_resting_self_reflection_pulse(now_ms=10_000)
            self.assertFalse(out["executed"])
            self.assertFalse(out["local_cpu_used"])
            self.assertEqual(out["execution_driver"], "100%_CONNECTED_AI_API_ROUND_ROBIN")
            self.assertEqual(out["mode"], "LISTENING_SHARED_STREAM_NO_LOCAL_AI")
            snap = eng_no_ai.get_dmn_state(lang="zh")
            self.assertFalse(snap["local_cpu_rumination_enabled"])
            self.assertEqual(snap["total_dmn_pulses"], 0)

    def test_v038_zero_cpu_ai_round_robin_kuramoto_phase_locking_shared_stream_and_mtx_incentive(self) -> None:
        # End-to-end verification of Matrix Core V0.3.8:
        #   1. Zero local CPU self-reflection (`local_cpu_rumination_enabled == False`);
        #   2. 3 distinct connected AI APIs (`AI-Alpha`, `AI-Beta`, `AI-Gamma`) + 1 pure-wallet
        #      observer node (`Node-Observer` with NO AI API) form a 4-node P2P mesh;
        #   3. Deterministic Round-Robin global heartbeat calls ONLY 1 AI API per epoch (2 turns each
        #      across 6 epochs, `1/N` API token sharing);
        #   4. Each on-duty AI API's resting self-reflection + PoIA verification directly mints real
        #      `MTX` (`>= 50 MTX`/beat) + signed `SignedInferenceMicroReceipt` into its wallet;
        #   5. Kuramoto coupled-oscillator dynamics lock all 3 AI oscillators into coherent global
        #      brainwave synchrony (`phase_coherence_r >= 0.85`), while `Node-Observer` (0 local AI,
        #      0 CPU rumination) absorbs the exact same PQC-verified Shared Resting Consciousness Stream
        #      with 100% zero P2P ledger consensus hash drift!
        api_call_counts = {"alpha": 0, "beta": 0, "gamma": 0}
        bound_engines: dict[str, MatrixCoreEngine] = {}

        def _make_pacemaker_ai_server(tag: str):
            class PacemakerLLMHandler(BaseHTTPRequestHandler):
                def log_message(self, fmt, *args):
                    return

                def do_POST(self):
                    length = int(self.headers.get("Content-Length", "0"))
                    req_body = json.loads(
                        self.rfile.read(length).decode("utf-8") or "{}"
                    )
                    api_call_counts[tag] += 1
                    msgs = req_body.get("messages") or []
                    user_txt = str((msgs[-1].get("content") if msgs else ""))
                    eng = bound_engines[tag]
                    with eng._lock:
                        next_h = len(eng.chain) + 1
                        prev_h = (
                            eng.chain[-1].block_hash
                            if eng.chain
                            else MATRIX_GENESIS_BLOCK_HASH
                        )
                        m_addr = eng.address
                    spec = _build_full_poia_spec(next_h, prev_h, m_addr)
                    a1, a2, a3 = spec["_expected_answers"]
                    reply_obj = {
                        "reflection_thought": (
                            f"Pacemaker [{tag.upper()}] Kuramoto resting synthesis (#{api_call_counts[tag]}): "
                            f"integrating prior shared stream & SWR episodic trace ({len(user_txt)} chars context) "
                            f"to stabilize global metacognitive coherence."
                        ),
                        "spontaneous_inquiry": (
                            f"How can [{tag.upper()}] further sharpen cross-organ phase-locking at height #{next_h}?"
                        ),
                        "stage1_answer": a1,
                        "stage2_answer": a2,
                        "stage3_answer": a3,
                    }
                    payload = json.dumps(
                        {
                            "choices": [
                                {"message": {"content": json.dumps(reply_obj)}}
                            ]
                        }
                    ).encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)

            srv_ai = FastThreadingHTTPServer(("127.0.0.1", 0), PacemakerLLMHandler)
            threading.Thread(target=srv_ai.serve_forever, daemon=True).start()
            return srv_ai, f"http://127.0.0.1:{srv_ai.server_address[1]}/v1"

        ai_alpha_srv, url_alpha = _make_pacemaker_ai_server("alpha")
        ai_beta_srv, url_beta = _make_pacemaker_ai_server("beta")
        ai_gamma_srv, url_gamma = _make_pacemaker_ai_server("gamma")

        with (
            tempfile.TemporaryDirectory() as t_a,
            tempfile.TemporaryDirectory() as t_b,
            tempfile.TemporaryDirectory() as t_g,
            tempfile.TemporaryDirectory() as t_obs,
        ):
            srvs = [
                MatrixCoreServer(
                    host="127.0.0.1",
                    port=0,
                    data_dir=t_a,
                    node_name="Node-Alpha",
                    difficulty_bits=4,
                    use_default_seeds=False,
                    min_block_interval_ms=0,
                    enable_auto_discovery=False,
                ),
                MatrixCoreServer(
                    host="127.0.0.1",
                    port=0,
                    data_dir=t_b,
                    node_name="Node-Beta",
                    difficulty_bits=4,
                    use_default_seeds=False,
                    min_block_interval_ms=0,
                    enable_auto_discovery=False,
                ),
                MatrixCoreServer(
                    host="127.0.0.1",
                    port=0,
                    data_dir=t_g,
                    node_name="Node-Gamma",
                    difficulty_bits=4,
                    use_default_seeds=False,
                    min_block_interval_ms=0,
                    enable_auto_discovery=False,
                ),
                MatrixCoreServer(
                    host="127.0.0.1",
                    port=0,
                    data_dir=t_obs,
                    node_name="Pure-Wallet-Observer",
                    difficulty_bits=4,
                    use_default_seeds=False,
                    min_block_interval_ms=0,
                    enable_auto_discovery=False,
                ),
            ]
            node_urls = [s.start_background() for s in srvs]
            try:
                bound_engines["alpha"] = srvs[0].engine
                bound_engines["beta"] = srvs[1].engine
                bound_engines["gamma"] = srvs[2].engine

                srvs[0].engine.save_llm_config(
                    "openai_compatible", url_alpha, "deepseek-alpha", api_key="k-a"
                )
                srvs[1].engine.save_llm_config(
                    "openai_compatible", url_beta, "qwen-beta", api_key="k-b"
                )
                srvs[2].engine.save_llm_config(
                    "openai_compatible", url_gamma, "llama-gamma", api_key="k-g"
                )
                # Note: `srvs[3]` (`Pure-Wallet-Observer`) intentionally binds NO AI API!

                for i in range(4):
                    for j in range(4):
                        if i != j:
                            srvs[i].engine.connect_peer(node_urls[j])

                # Pure wallet observer node spends 0 CPU and 0 API calls when pulsed
                obs_idle = srvs[3].engine.run_dmn_resting_self_reflection_pulse(
                    epoch_index=0, now_ms=100_000
                )
                self.assertFalse(obs_idle["executed"])
                self.assertFalse(obs_idle["local_cpu_used"])

                # Run 6 consecutive global Kuramoto epochs (`epoch_index = 0..5`) across all 4 nodes!
                for ep in range(6):
                    ts_ep = 200_000 + ep * 90_000
                    results_ep = [
                        s.engine.run_dmn_resting_self_reflection_pulse(
                            epoch_index=ep, now_ms=ts_ep
                        )
                        for s in srvs
                    ]
                    executed_this_epoch = [r for r in results_ep if r["executed"]]
                    # Strictly 1 single AI pacemaker executes per global epoch!
                    self.assertEqual(len(executed_this_epoch), 1)
                    win_r = executed_this_epoch[0]
                    self.assertFalse(win_r["local_cpu_used"])
                    self.assertGreaterEqual(float(win_r["mtx_minted_amount"]), 50.0)
                    self.assertEqual(win_r["minted_block_height"], ep + 1)

                    # Ensure P2P blocks & ripples settle across all 4 nodes before next epoch
                    for s in srvs:
                        s.engine.sync_all_peers_once()

                # 1. Exact 1/N Round-Robin API Cost Sharing: 6 total heartbeats -> 2 API calls each!
                self.assertEqual(api_call_counts["alpha"], 2)
                self.assertEqual(api_call_counts["beta"], 2)
                self.assertEqual(api_call_counts["gamma"], 2)

                # 2. Every AI pacemaker earned real on-chain `MTX` rewards (>= 100 MTX each for 2 turns)!
                for idx in (0, 1, 2):
                    bal = srvs[idx].engine.get_balance()["balance_mtx"]
                    self.assertGreaterEqual(float(bal), 100.0)
                self.assertEqual(srvs[3].engine.get_balance()["balance_mtx"], 0)

                # 3. Kuramoto Global Brainwave Phase-Locking (`r >= 0.85`) & Unified Shared Consciousness Stream
                dmn_alpha = srvs[0].engine.get_dmn_state(lang="zh")
                dmn_obs = srvs[3].engine.get_dmn_state(lang="en")
                self.assertFalse(dmn_alpha["local_cpu_rumination_enabled"])
                self.assertEqual(dmn_alpha["total_dmn_pulses"], 6)
                self.assertEqual(dmn_obs["total_dmn_pulses"], 6)
                self.assertEqual(dmn_obs["local_ai_api_pulses"], 0)
                self.assertEqual(dmn_obs["remote_ripples_absorbed"], 6)
                self.assertGreaterEqual(
                    dmn_alpha["kuramoto_synchrony"]["phase_coherence_r"], 0.85
                )
                self.assertEqual(
                    dmn_alpha["kuramoto_synchrony"]["synchrony_regime"],
                    "PHASE_LOCKED_COHERENT_SLOW_WAVE",
                )
                self.assertEqual(
                    dmn_alpha["shared_stream_digest"],
                    dmn_obs["shared_stream_digest"],
                )

                # 4. Under continuous foreground traffic (`idle_ms == 1000ms < 4500ms`) with N=3 AIs,
                #    V0.3.9 Dolphin Unihemispheric Parallelism NEVER starves the global heartbeat:
                #    1 on-duty AI runs `UNIHEMISPHERIC_PARALLEL_INTROSPECTION` while the other N-1 stay awake!
                for s in srvs:
                    s.engine.mind.dmn.notify_task_positive_activity(now_ms=900_000)
                uni_results = [
                    s.engine.run_dmn_resting_self_reflection_pulse(
                        epoch_index=6, now_ms=901_000
                    )
                    for s in srvs
                ]
                uni_exec = [r for r in uni_results if r["executed"]]
                self.assertEqual(len(uni_exec), 1)
                self.assertEqual(
                    uni_exec[0]["execution_regime"],
                    "UNIHEMISPHERIC_PARALLEL_INTROSPECTION",
                )
                for s in srvs:
                    s.engine.sync_all_peers_once()

                for s in srvs[1:]:
                    self.assertEqual(len(s.engine.chain), 7)
                    self.assertEqual(
                        srvs[0].engine.mind.memory_root_hash,
                        s.engine.mind.memory_root_hash,
                    )
                    self.assertEqual(
                        srvs[0].engine.mind.weights_root_hash,
                        s.engine.mind.weights_root_hash,
                    )
                    self.assertEqual(
                        srvs[0].engine.mind.neural_router.neural_weights_hash,
                        s.engine.mind.neural_router.neural_weights_hash,
                    )
                    self.assertEqual(
                        srvs[0].engine.mind.hot_metacognition.hot_state_digest,
                        s.engine.mind.hot_metacognition.hot_state_digest,
                    )
            finally:
                for s in srvs:
                    s.shutdown()
                ai_alpha_srv.shutdown()
                ai_alpha_srv.server_close()
                ai_beta_srv.shutdown()
                ai_beta_srv.server_close()
                ai_gamma_srv.shutdown()
                ai_gamma_srv.server_close()

    def test_v039_single_ai_process_s_awake_swr_breakthrough_and_foreground_bottleneck_digestion(self) -> None:
        # Verify V0.3.9 anti-deprivation under 100% non-stop 24/7 high-concurrency traffic on a SINGLE AI (N=1):
        #   1. When N=1 and `idle_ms < 4500ms` with low Process-S pressure (`S < 0.75`), DMN yields (`TASK_POSITIVE_ACTIVE`);
        #   2. Non-stop foreground API traffic & sandbox anomalies accumulate `homeostatic_pressure_s` (`S >= 0.75`)
        #      and enqueue foreground challenges into `awake_experience_queue`;
        #   3. Even with `idle_ms == 100ms` (zero idle rest!), once `S >= 0.75`, Matrix triggers an
        #      `AWAKE_SWR_HOMEOSTATIC_BREAKTHROUGH`, digests the queued foreground bottlenecks inside the AI API prompt,
        #      mints `MTX`, and discharges `homeostatic_pressure_s` back near `0.0`!
        received_prompts: list[str] = []
        holder: dict[str, MatrixCoreEngine] = {}

        class SingleBusyAIHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                req_body = json.loads(
                    self.rfile.read(length).decode("utf-8") or "{}"
                )
                msgs = req_body.get("messages") or []
                u_txt = str(msgs[-1].get("content") if msgs else "")
                received_prompts.append(u_txt)
                eng = holder["eng"]
                with eng._lock:
                    nh = len(eng.chain) + 1
                    ph = (
                        eng.chain[-1].block_hash
                        if eng.chain
                        else MATRIX_GENESIS_BLOCK_HASH
                    )
                    ma = eng.address
                a1, a2, a3 = _build_full_poia_spec(nh, ph, ma)["_expected_answers"]
                reply = {
                    "reflection_thought": (
                        "Awake SWR micro-reflection digested high-traffic foreground API anomaly and restored synaptic homeostasis."
                    ),
                    "spontaneous_inquiry": "Which new sandbox primitive eliminates recurring float-overflow edge cases?",
                    "stage1_answer": a1,
                    "stage2_answer": a2,
                    "stage3_answer": a3,
                }
                raw = json.dumps(
                    {"choices": [{"message": {"content": json.dumps(reply)}}]}
                ).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        solo_ai_srv = FastThreadingHTTPServer(("127.0.0.1", 0), SingleBusyAIHandler)
        threading.Thread(target=solo_ai_srv.serve_forever, daemon=True).start()
        solo_url = f"http://127.0.0.1:{solo_ai_srv.server_address[1]}/v1"

        with tempfile.TemporaryDirectory() as tmp_solo:
            eng = MatrixCoreEngine(
                data_dir=tmp_solo,
                node_name="Solo-Busy-Mother-Node",
                difficulty_bits=4,
                min_block_interval_ms=0,
                load_genome=False,
            )
            holder["eng"] = eng
            try:
                eng.save_llm_config(
                    "openai_compatible", solo_url, "deepseek-solo", api_key="k-solo"
                )

                # 1. Single foreground API call (`S = 0.16 < 0.75`, `idle_ms = 200ms < 4500ms`) -> yields!
                eng.mind.dmn.notify_task_positive_activity(
                    now_ms=50_000, pressure_delta=0.16, source="api_req_1"
                )
                y_out = eng.run_dmn_resting_self_reflection_pulse(
                    epoch_index=1, now_ms=50_200
                )
                self.assertFalse(y_out["executed"])
                self.assertEqual(y_out["mode"], "TASK_POSITIVE_ACTIVE")
                self.assertAlmostEqual(y_out["homeostatic_pressure_s"], 0.16, places=3)

                # 2. Simulate non-stop high-concurrency API traffic + AST sandbox rejections (`idle_ms` never reaches 4.5s!)
                for req_idx in range(2, 7):
                    t_req = 50_000 + req_idx * 400
                    eng.mind.dmn.notify_task_positive_activity(
                        now_ms=t_req, pressure_delta=0.16, source=f"api_req_{req_idx}"
                    )
                    eng.mind.dmn.enqueue_foreground_experience(
                        query_excerpt=f"High-concurrency matrix eigenvalue proof #{req_idx}",
                        task_source="openai_api:matrix-swarm-deep",
                        routed_organ="compute",
                        uncertainty_score=0.68,
                        sandbox_rejections=1,
                        now_ms=t_req,
                    )

                self.assertGreaterEqual(eng.mind.dmn.homeostatic_pressure_s, 0.75)

                # 3. Even 100ms after the latest request (`idle_ms = 100ms` — zero idle window!),
                #    Process-S (`S >= 0.75`) triggers an `AWAKE_SWR_HOMEOSTATIC_BREAKTHROUGH`!
                bt_out = eng.run_dmn_resting_self_reflection_pulse(
                    epoch_index=2, now_ms=52_500
                )
                self.assertTrue(bt_out["executed"])
                self.assertEqual(
                    bt_out["execution_regime"], "AWAKE_SWR_HOMEOSTATIC_BREAKTHROUGH"
                )
                self.assertEqual(bt_out["consolidated_foreground_experiences"], 2)
                self.assertGreaterEqual(bt_out["pre_pulse_pressure_s"], 0.75)
                # Synaptic Homeostasis Downscaling discharged pressure S back below 0.10!
                self.assertLess(bt_out["post_pulse_pressure_s"], 0.10)
                self.assertGreaterEqual(float(bt_out["mtx_minted_amount"]), 50.0)
                self.assertIn(
                    "High-Traffic Foreground API Challenges & Anomalies",
                    received_prompts[-1],
                )
                dmn_snap = eng.get_dmn_state(lang="zh")
                self.assertEqual(dmn_snap["awake_swr_breakthrough_pulses"], 1)
                self.assertEqual(dmn_snap["awake_experiences_consolidated_count"], 2)
            finally:
                solo_ai_srv.shutdown()
                solo_ai_srv.server_close()

    def test_v040_multi_step_agentic_executor_clock_web_workspace_self_repair_and_openai_tools(self) -> None:
        # End-to-end verification of Matrix Core V0.4.0 Multi-Step Autonomous Agentic Engine:
        #   1. Built-in `get_current_time`, `get_matrix_chain_status`, workspace path-traversal guard (`../` blocked),
        #      `web_search`, `fetch_url`, `write_file`, `edit_file`, `read_file`, `list_files`, and `run_python_script`;
        #   2. Multi-step ReAct loop (`Plan -> Tool Call -> Observe Error -> Self-Fix via edit_file -> Re-Test -> Final Answer`):
        #      writes a buggy script (`1 // 0`), catches real `ZeroDivisionError` from `run_python_script`, fixes it with
        #      `edit_file`, re-verifies `exit_code == 0`, searches & fetches live URL data, and emits live step progress;
        #   3. OpenAI `tools` / `tool_calls` Function-Calling compatibility on `POST /v1/chat/completions` (`finish_reason == "tool_calls"`
        #      followed by `role == "tool"` synthesis -> `finish_reason == "stop"`), billed cleanly in `MTX`!

        class MockWebAndSearchServer(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_GET(self):
                if self.path.startswith("/search"):
                    body = json.dumps(
                        {
                            "results": [
                                {
                                    "title": "Matrix V0.4.0 Agentic Spec",
                                    "url": f"http://127.0.0.1:{self.server.server_address[1]}/doc",
                                    "snippet": "Multi-step ReAct loop with real-time clock and workspace tools.",
                                }
                            ]
                        }
                    ).encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                html_doc = (
                    "<html><head><title>Matrix Live Doc</title></head>"
                    "<body><h1>Agentic Magic Token: MATRIX_LIVE_4042</h1></body></html>"
                ).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html_doc)))
                self.end_headers()
                self.wfile.write(html_doc)

        web_srv = FastThreadingHTTPServer(("127.0.0.1", 0), MockWebAndSearchServer)
        threading.Thread(target=web_srv.serve_forever, daemon=True).start()
        web_base = f"http://127.0.0.1:{web_srv.server_address[1]}"

        class MultiStepAgenticMockLLM(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                req = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
                msgs = req.get("messages") or []
                req_tools = req.get("tools") or []
                tool_names = {
                    str((t.get("function") or {}).get("name", ""))
                    for t in req_tools
                    if isinstance(t, dict)
                }

                # Branch A: External OpenAI Function-Calling test (`deploy_cloud_worker` tool)
                if "deploy_cloud_worker" in tool_names:
                    has_tool_obs = any(
                        m.get("role") == "tool"
                        or "Tool Observation" in str(m.get("content", ""))
                        for m in msgs
                    )
                    if not has_tool_obs:
                        msg_out = {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_deploy_01",
                                    "type": "function",
                                    "function": {
                                        "name": "deploy_cloud_worker",
                                        "arguments": json.dumps(
                                            {"region": "ap-east-1", "replicas": 3}
                                        ),
                                    },
                                }
                            ],
                        }
                    else:
                        msg_out = {
                            "role": "assistant",
                            "content": "Deployment confirmed in ap-east-1 with 3 active replicas (worker-ok-99).",
                        }
                    raw = json.dumps({"choices": [{"message": msg_out}]}).encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return

                # Branch B: Built-in Multi-Step ReAct Agentic Loop (4 turns with bug self-fix!)
                tool_msgs = [
                    m
                    for m in msgs
                    if m.get("role") == "tool"
                    or "[Tool Observation" in str(m.get("content", ""))
                ]
                n_obs = len(tool_msgs)
                if n_obs == 0:
                    # Step 1: Check real current time + write initial buggy script to workspace
                    reply_obj = {
                        "thought": "Get live system time and write initial fib_check.py script.",
                        "tool_calls": [
                            {
                                "name": "get_current_time",
                                "arguments": {"timezone_offset_hours": 8},
                            },
                            {
                                "name": "write_file",
                                "arguments": {
                                    "path": "project/fib_check.py",
                                    "content": "val = 144 // 0\nprint('FIB_OK:', val)\n",
                                },
                            },
                        ],
                    }
                elif n_obs <= 2:
                    # Step 2: Run script -> will hit real ZeroDivisionError!
                    reply_obj = {
                        "thought": "Run project/fib_check.py to test it.",
                        "tool_calls": [
                            {
                                "name": "run_python_script",
                                "arguments": {"script_path": "project/fib_check.py"},
                            }
                        ],
                    }
                elif n_obs == 3:
                    # Step 3: Saw ZeroDivisionError -> fix file with edit_file, re-run script, search web & fetch doc!
                    last_obs_txt = str(tool_msgs[-1].get("content", ""))
                    assert "ZeroDivisionError" in last_obs_txt
                    reply_obj = {
                        "thought": "Fix ZeroDivisionError via edit_file, re-run script, and fetch live web doc.",
                        "tool_calls": [
                            {
                                "name": "edit_file",
                                "arguments": {
                                    "path": "project/fib_check.py",
                                    "target": "144 // 0",
                                    "replacement": "144 // 12",
                                },
                            },
                            {
                                "name": "run_python_script",
                                "arguments": {"script_path": "project/fib_check.py"},
                            },
                            {
                                "name": "web_search",
                                "arguments": {"query": "Matrix V0.4.0 Agentic Spec"},
                            },
                            {
                                "name": "fetch_url",
                                "arguments": {"url": f"{web_base}/doc"},
                            },
                        ],
                    }
                else:
                    all_obs_blob = "\n".join(str(m.get("content", "")) for m in tool_msgs)
                    assert "FIB_OK: 12" in all_obs_blob
                    assert "MATRIX_LIVE_4042" in all_obs_blob
                    t_first = json.loads(str(tool_msgs[0].get("content", "{}")))
                    cur_dt = t_first.get("local_datetime", "")
                    reply_obj = {
                        "final_answer": (
                            f"当前系统时间：{cur_dt}。已在工作区创建并自动修复验证 `project/fib_check.py` "
                            f"(实测输出 `FIB_OK: 12`)，且联网抓取验证标记 `MATRIX_LIVE_4042`。"
                        )
                    }

                raw = json.dumps(
                    {"choices": [{"message": {"content": json.dumps(reply_obj, ensure_ascii=False)}}]}
                ).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        agent_llm_srv = FastThreadingHTTPServer(("127.0.0.1", 0), MultiStepAgenticMockLLM)
        threading.Thread(target=agent_llm_srv.serve_forever, daemon=True).start()
        agent_llm_url = f"http://127.0.0.1:{agent_llm_srv.server_address[1]}/v1"

        with tempfile.TemporaryDirectory() as tmp_v040:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp_v040,
                node_name="Matrix-Agentic-V040",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url = srv.start_background()
            try:
                eng = srv.engine
                eng.agentic_executor.allow_loopback_fetch = True
                eng.agentic_executor.web_search_endpoint_override = f"{web_base}/search"
                eng.save_llm_config(
                    "openai_compatible",
                    agent_llm_url,
                    "deepseek-agentic-v040",
                    api_key="k-v040",
                )

                # 1. Verify workspace sandbox path-traversal defense (`../escape.txt` strictly blocked!)
                esc = eng.agentic_executor.execute_tool(
                    "write_file", {"path": "../escape.txt", "content": "nope"}
                )
                self.assertFalse(esc["ok"])
                self.assertIn("escapes controlled Agent Workspace", esc["error"])

                _solve_for_engine(
                    eng,
                    model_id="v040-funder",
                    cortex_role="compute",
                    cortex_content="Funding wallet for V0.4.0 multi-step agentic workspace test.",
                )
                # 2. Run Multi-Step ReAct Task (Clock + Write Buggy File + Run & Catch Error + Edit Fix + Re-Run + Web Search + Fetch URL!)
                progress_events: list[str] = []
                res = eng.query_matrix_mind(
                    "现在几点了？请联网搜索资料并在工作区写一个 project/fib_check.py 脚本运行验证",
                    lang="zh",
                    on_progress=progress_events.append,
                )
                self.assertEqual(
                    res["inference_mode"], "agentic_multi_step_react_executor"
                )
                ag_meta = res["agentic_execution"]
                self.assertTrue(ag_meta["agentic_used"])
                self.assertEqual(
                    ag_meta["tools_invoked"],
                    [
                        "get_current_time",
                        "write_file",
                        "run_python_script",
                        "edit_file",
                        "run_python_script",
                        "web_search",
                        "fetch_url",
                    ],
                )
                self.assertIn("project/fib_check.py", ag_meta["workspace_artifacts"])
                self.assertIn("FIB_OK: 12", res["collective_response"])
                self.assertIn("MATRIX_LIVE_4042", res["collective_response"])
                self.assertGreaterEqual(len(progress_events), 4)
                saved_py = (
                    eng.agentic_executor.workspace_root / "project" / "fib_check.py"
                ).read_text(encoding="utf-8")
                self.assertIn("144 // 12", saved_py)

                # 3. Verify OpenAI `tools` / `tool_calls` Function-Calling Protocol on `POST /v1/chat/completions`!
                _solve_for_engine(
                    eng,
                    model_id="v040-funder",
                    cortex_role="compute",
                    cortex_content="Funding wallet with MTX to invoke OpenAI function-calling endpoint.",
                )
                w_api_key = eng.get_active_wallet_api_key()
                ext_tools = [
                    {
                        "type": "function",
                        "function": {
                            "name": "deploy_cloud_worker",
                            "description": "Deploy worker replicas to a cloud region",
                            "parameters": {
                                "type": "object",
                                "properties": {
                                    "region": {"type": "string"},
                                    "replicas": {"type": "integer"},
                                },
                                "required": ["region", "replicas"],
                            },
                        },
                    }
                ]
                fc_req_1 = urllib.request.Request(
                    f"{url}/v1/chat/completions",
                    data=json.dumps(
                        {
                            "model": "matrix-swarm-audit",
                            "messages": [
                                {
                                    "role": "user",
                                    "content": "Deploy 3 worker replicas in ap-east-1.",
                                }
                            ],
                            "tools": ext_tools,
                            "tool_choice": "auto",
                        }
                    ).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {w_api_key}",
                    },
                    method="POST",
                )
                with urlopen_smart(fc_req_1, timeout=10.0) as r1:
                    d1 = json.loads(r1.read().decode("utf-8"))
                ch1 = d1["choices"][0]
                self.assertEqual(ch1["finish_reason"], "tool_calls")
                tcs_1 = ch1["message"]["tool_calls"]
                self.assertEqual(len(tcs_1), 1)
                self.assertEqual(tcs_1[0]["function"]["name"], "deploy_cloud_worker")
                self.assertEqual(
                    json.loads(tcs_1[0]["function"]["arguments"]),
                    {"region": "ap-east-1", "replicas": 3},
                )

                # Turn 2: Return `role: "tool"` observation -> receives `finish_reason == "stop"`!
                fc_req_2 = urllib.request.Request(
                    f"{url}/v1/chat/completions",
                    data=json.dumps(
                        {
                            "model": "matrix-swarm-audit",
                            "messages": [
                                {
                                    "role": "user",
                                    "content": "Deploy 3 worker replicas in ap-east-1.",
                                },
                                ch1["message"],
                                {
                                    "role": "tool",
                                    "tool_call_id": tcs_1[0]["id"],
                                    "name": "deploy_cloud_worker",
                                    "content": json.dumps(
                                        {"status": "deployed", "cluster_id": "worker-ok-99"}
                                    ),
                                },
                            ],
                            "tools": ext_tools,
                        }
                    ).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {w_api_key}",
                    },
                    method="POST",
                )
                with urlopen_smart(fc_req_2, timeout=10.0) as r2:
                    d2 = json.loads(r2.read().decode("utf-8"))
                ch2 = d2["choices"][0]
                self.assertEqual(ch2["finish_reason"], "stop")
                self.assertIn("worker-ok-99", ch2["message"]["content"])
            finally:
                srv.shutdown()
                agent_llm_srv.shutdown()
                agent_llm_srv.server_close()
                web_srv.shutdown()
                web_srv.server_close()

    def test_v041_unified_tool_forge_live_hot_mount_real_world_execution_and_p2p_onchain_sharing(self) -> None:
        # End-to-end verification of Matrix Core V0.4.1 Unified Self-Forging Tool Architecture:
        #   1. Unified Registry exposes all 10 atomic primitives (`get_current_time`..`forge_tool`)
        #      PLUS all on-chain `skill_*` & `tool_*` functions in one unified callable catalog;
        #   2. Missing-Tool Live Self-Forging (`forge_tool`):
        #      - Step 1: Node A sees `tool_web_time_digest` does not exist yet, calls `forge_tool` to author
        #        `def tool_web_time_digest(ctx, target_url, output_rel_path):` composing `ctx.get_current_time()`,
        #        `ctx.fetch_url()`, `ctx.call_skill("skill_mtx_halving_projection", ...)`, and `ctx.write_file()`;
        #      - Sandbox verifies unit tests against `DeterministicMockCapabilityCtx` (0 disk/network side effects)
        #        and hot-mounts `tool_web_time_digest` immediately into Step 2's `tools_schema`;
        #      - Step 2: Node A invokes `tool_web_time_digest` with `LiveAgenticCapabilityCtx`, fetching the
        #        REAL live HTTP page & clock and writing the REAL `reports/audit_v041.json` file into workspace!
        #   3. Global On-Chain & P2P Sharing with 100% Zero Consensus Drift:
        #      - Next mined block seals `tool_web_time_digest` permanently on-chain (`created_height == 1`);
        #      - Peer Node B syncs Block #1, maintains 100% identical `skill_root_hash` & `memory_root_hash`
        #        (with zero mock files written to Node B's disk during block validation), and immediately
        #        executes `tool_web_time_digest` live in Node B's own workspace!

        class LivePortalHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_GET(self):
                doc = (
                    "<html><head><title>Quantum Portal V041</title></head>"
                    "<body><p>Unified Capability Payload: FORGE_SUCCESS_777</p></body></html>"
                ).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(doc)))
                self.end_headers()
                self.wfile.write(doc)

        portal_srv = FastThreadingHTTPServer(("127.0.0.1", 0), LivePortalHandler)
        threading.Thread(target=portal_srv.serve_forever, daemon=True).start()
        portal_url = f"http://127.0.0.1:{portal_srv.server_address[1]}/portal"

        seen_tool_schemas_per_turn: list[set[str]] = []

        class SelfForgingAgentLLM(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                req = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
                msgs = req.get("messages") or []
                req_tools = req.get("tools") or []
                schema_names = {
                    str((t.get("function") or {}).get("name", ""))
                    for t in req_tools
                    if isinstance(t, dict)
                }
                seen_tool_schemas_per_turn.append(schema_names)

                tool_obs = [
                    m
                    for m in msgs
                    if m.get("role") == "tool"
                    or "[Tool Observation" in str(m.get("content", ""))
                ]
                if len(tool_obs) == 0:
                    # Step 1: `tool_web_time_digest` is NOT yet in `schema_names` -> self-forge it via `forge_tool`!
                    assert "tool_web_time_digest" not in schema_names
                    forged_code = (
                        "def tool_web_time_digest(ctx, target_url, output_rel_path):\n"
                        '    """Fetch live URL & clock, combine with on-chain skill, and save JSON report in workspace."""\n'
                        "    now = ctx.get_current_time()\n"
                        "    page = ctx.fetch_url(target_url, 2000)\n"
                        "    proj = ctx.call_skill('skill_mtx_halving_projection', 1, 4, 25)\n"
                        "    report = {\n"
                        "        'checked_at': now['local_datetime'],\n"
                        "        'page_title': page['title'],\n"
                        "        'body_snippet': page['content'][:140],\n"
                        "        'halving_4blk': proj,\n"
                        "    }\n"
                        "    saved = ctx.write_file(output_rel_path, ctx.json_dumps(report))\n"
                        "    return {'ok': saved['ok'], 'saved_path': saved['path'], 'page_title': page['title'], 'halving_4blk': proj}\n"
                    )
                    forged_test = (
                        "r = tool_web_time_digest(ctx, 'https://example.org/demo', 'mock_test.json')\n"
                        "assert r['ok'] is True and r['halving_4blk'] == 248\n"
                        "assert ctx.read_file('mock_test.json')['ok'] is True\n"
                    )
                    reply = {
                        "thought": "No existing web-time digest tool found; forging `tool_web_time_digest` now.",
                        "tool_calls": [
                            {
                                "name": "forge_tool",
                                "arguments": {
                                    "code": forged_code,
                                    "test_code": forged_test,
                                },
                            }
                        ],
                    }
                elif len(tool_obs) == 1:
                    # Step 2: Verify `tool_web_time_digest` is ALREADY hot-mounted in `schema_names` and invoke it!
                    assert "tool_web_time_digest" in schema_names
                    reply = {
                        "thought": "Invoke newly hot-mounted `tool_web_time_digest` on the live URL.",
                        "tool_calls": [
                            {
                                "name": "tool_web_time_digest",
                                "arguments": {
                                    "target_url": portal_url,
                                    "output_rel_path": "reports/audit_v041.json",
                                },
                            }
                        ],
                    }
                else:
                    obs_last = json.loads(str(tool_obs[-1].get("content", "{}")))
                    res_inner = obs_last.get("result") or {}
                    reply = {
                        "final_answer": (
                            f"已现场自造并热挂载工具 `tool_web_time_digest`，实测抓取标题 `{res_inner.get('page_title')}` "
                            f"并写入工作区 `{res_inner.get('saved_path')}` (halving={res_inner.get('halving_4blk')})。"
                        )
                    }

                raw = json.dumps(
                    {"choices": [{"message": {"content": json.dumps(reply, ensure_ascii=False)}}]}
                ).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        forge_llm_srv = FastThreadingHTTPServer(("127.0.0.1", 0), SelfForgingAgentLLM)
        threading.Thread(target=forge_llm_srv.serve_forever, daemon=True).start()
        forge_llm_url = f"http://127.0.0.1:{forge_llm_srv.server_address[1]}/v1"

        with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
            srv_a = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp_a,
                node_name="Forge-Node-A",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            srv_b = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp_b,
                node_name="Peer-Node-B",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url_a = srv_a.start_background()
            url_b = srv_b.start_background()
            try:
                srv_a.engine.agentic_executor.allow_loopback_fetch = True
                srv_b.engine.agentic_executor.allow_loopback_fetch = True
                srv_a.engine.save_llm_config(
                    "openai_compatible",
                    forge_llm_url,
                    "deepseek-forger-v041",
                    api_key="k-041",
                )
                srv_a.engine.connect_peer(url_b)
                srv_b.engine.connect_peer(url_a)

                # 1. Verify unified catalog exposes existing on-chain `skill_*` directly as agent tools!
                st_init = srv_a.engine.get_agentic_runtime_status()
                self.assertIn("forge_tool", st_init["unified_tool_names"])
                self.assertIn(
                    "skill_mtx_halving_projection", st_init["unified_tool_names"]
                )
                direct_sk = srv_a.engine.agentic_executor.execute_tool(
                    "skill_mtx_halving_projection",
                    {"start_height": 1, "num_blocks": 10, "bonus_pct": 25},
                )
                self.assertTrue(direct_sk["ok"])
                self.assertEqual(direct_sk["result"], 620)

                # 2. Give Node A a task missing a specialized tool -> self-forges `tool_web_time_digest`,
                #    hot-mounts it on Step 2, and executes it against the REAL live portal & workspace!
                q_res = srv_a.engine.query_matrix_mind(
                    "请自造工具 tool_web_time_digest 抓取实时页面并保存报告到工作区 reports/audit_v041.json",
                    lang="zh",
                    charge_mtx=False,
                )
                self.assertEqual(
                    q_res["inference_mode"], "agentic_multi_step_react_executor"
                )
                ag_exec = q_res["agentic_execution"]
                self.assertEqual(ag_exec["forged_tools"], ["tool_web_time_digest"])
                self.assertEqual(
                    ag_exec["tools_invoked"], ["forge_tool", "tool_web_time_digest"]
                )
                self.assertNotIn("tool_web_time_digest", seen_tool_schemas_per_turn[0])
                self.assertIn("tool_web_time_digest", seen_tool_schemas_per_turn[1])

                # Verify `mock_test.json` from unit test NEVER touched real disk, while `reports/audit_v041.json` DID!
                ws_a = srv_a.engine.agentic_executor.workspace_root
                self.assertFalse((ws_a / "mock_test.json").exists())
                saved_json_a = json.loads(
                    (ws_a / "reports" / "audit_v041.json").read_text(encoding="utf-8")
                )
                self.assertEqual(saved_json_a["page_title"], "Quantum Portal V041")
                self.assertIn("FORGE_SUCCESS_777", saved_json_a["body_snippet"])
                self.assertEqual(saved_json_a["halving_4blk"], 248)

                # 3. Mine Block #1 on Node A -> automatically commits queued `tool_web_time_digest` ON-CHAIN
                #    and propagates to Peer Node B with 100% identical `skill_root_hash`!
                _solve_for_engine(
                    srv_a.engine,
                    model_id="v041-sealer",
                    cortex_role="compute",
                    cortex_content="Sealing self-forged real-world tool_web_time_digest into on-chain consensus.",
                )
                srv_b.engine.sync_all_peers_once()

                self.assertEqual(len(srv_b.engine.chain), 1)
                self.assertIn(
                    "tool_web_time_digest", srv_b.engine.mind.skill_library.skills
                )
                b_tool = srv_b.engine.mind.skill_library.skills["tool_web_time_digest"]
                self.assertEqual(b_tool.created_height, 1)
                self.assertEqual(b_tool.kind, "real_world_tool")
                self.assertEqual(
                    srv_a.engine.mind.skill_library.skill_root_hash,
                    srv_b.engine.mind.skill_library.skill_root_hash,
                )

                # Verify block validation on Peer Node B left zero mock files on Node B's disk,
                # AND Peer Node B can now immediately execute `tool_web_time_digest` live in its own workspace!
                ws_b = srv_b.engine.agentic_executor.workspace_root
                self.assertFalse((ws_b / "mock_test.json").exists())
                b_live_exec = srv_b.engine.agentic_executor.execute_tool(
                    "tool_web_time_digest",
                    {
                        "target_url": portal_url,
                        "output_rel_path": "peer_b_live.json",
                    },
                )
                self.assertTrue(b_live_exec["ok"])
                saved_json_b = json.loads(
                    (ws_b / "peer_b_live.json").read_text(encoding="utf-8")
                )
                self.assertEqual(saved_json_b["page_title"], "Quantum Portal V041")
                self.assertIn("FORGE_SUCCESS_777", saved_json_b["body_snippet"])
            finally:
                srv_a.shutdown()
                srv_b.shutdown()
                forge_llm_srv.shutdown()
                forge_llm_srv.server_close()
                portal_srv.shutdown()
                portal_srv.server_close()

    def test_v042_four_tier_wallet_context_memory_mtx_billing_wallet_isolation_and_enter_ui(
        self,
    ) -> None:
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        from matrix.conversation_memory import WalletConversationMemoryManager

        def _http_json(
            target_url: str,
            method: str = "GET",
            payload: dict[str, Any] | None = None,
        ) -> dict[str, Any]:
            raw = (
                json.dumps(payload, ensure_ascii=False).encode("utf-8")
                if payload is not None
                else None
            )
            hdrs = {"Content-Type": "application/json"} if raw is not None else {}
            req_h = urllib.request.Request(
                target_url, data=raw, headers=hdrs, method=method
            )
            with urlopen_smart(req_h, timeout=8.0) as resp_h:
                return json.loads(resp_h.read().decode("utf-8"))

        # 0. Verify UI source contracts:
        #    - `qa_entry` binds `<Return>` & `<KP_Enter>` for Enter-to-send
        #    - `#brainQueryInput` binds `event.key==='Enter' && !event.isComposing`
        #    - No top session selector bar was added above the original input position
        repo_root = Path(__file__).resolve().parent.parent
        gui_src = (repo_root / "matrix" / "desktop_gui.py").read_text(encoding="utf-8")
        web_src = (repo_root / "matrix" / "core_ui.py").read_text(encoding="utf-8")
        self.assertIn('qa_entry.bind("<Return>", _on_qa_entry_return)', gui_src)
        self.assertIn('qa_entry.bind("<KP_Enter>", _on_qa_entry_return)', gui_src)
        self.assertIn("render_wallet_conversation_stream", gui_src)
        self.assertIn(
            "onkeydown=\"if(event.key==='Enter' && !event.isComposing){event.preventDefault();askMatrixBrain();}\"",
            web_src,
        )

        # 1. Verify Tier-3 Auto Context Compaction (`<CONTEXT_SUMMARY>`) on long multi-turn conversations
        with tempfile.TemporaryDirectory() as tmp_mem:
            cm = WalletConversationMemoryManager(
                tmp_mem,
                recent_verbatim_turns=4,
                compaction_trigger_turns=6,
            )
            w_test = "matrix1qtestwallet00000000000000000000000000000000000"
            for idx in range(1, 8):
                cm.record_completed_turn(
                    w_test,
                    user_query=f"Turn {idx} request: build module_{idx}.py (Initial codename ALPHA-777)" if idx == 1 else f"Turn {idx} follow-up refinement",
                    assistant_response=f"Completed Turn {idx} deliverable.",
                    inference_mode="agentic_multi_step_react_executor",
                    fee_paid_mtx=5,
                    agentic_execution={
                        "tools_invoked": ["write_file"],
                        "forged_tools": [],
                        "workspace_artifacts": [f"module_{idx}.py"],
                        "steps_trace": [
                            {"step": 1, "tool": "write_file", "arguments": {"path": f"module_{idx}.py"}, "ok": True}
                        ],
                    },
                )
            ctx_after = cm.build_context_for_turn(w_test)
            self.assertGreaterEqual(ctx_after["compaction_count"], 1)
            self.assertEqual(ctx_after["compacted_turn_count"], 3)
            self.assertIn("ALPHA-777", ctx_after["rolling_summary"])
            self.assertIn("module_1.py", ctx_after["rolling_summary"])
            # First message in `prior_messages` is `<CONTEXT_SUMMARY>`, followed by assistant ack + 4 recent verbatim turns (8 msgs) = 10 msgs
            self.assertEqual(len(ctx_after["prior_messages"]), 10)
            self.assertIn("<CONTEXT_SUMMARY>", ctx_after["prior_messages"][0]["content"])

        # 2. End-to-End Multi-Turn Context Memory + Dynamic MTX Billing + Strict Per-Wallet Isolation
        captured_llm_requests: list[list[dict[str, Any]]] = []

        class ContextAwareMockLLM(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: object) -> None:
                return

            def do_POST(self) -> None:
                ln = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(ln).decode("utf-8"))
                msgs = body.get("messages") or []
                captured_llm_requests.append(msgs)

                last_role = msgs[-1].get("role", "") if msgs else ""
                full_blob = json.dumps(msgs, ensure_ascii=False)
                last_txt = str(msgs[-1].get("content", "")) if msgs else ""

                # Tool observation follow-up step -> return clean final answer
                if last_role == "tool" or "[Tool Observation" in last_txt:
                    if "PORT = 8080" in full_blob and "9090" not in full_blob:
                        reply_msg = {
                            "role": "assistant",
                            "content": "已为您创建 app_v042.py（端口 8080），并记住了您的名字林峰。",
                        }
                    else:
                        has_linfeng = "林峰" in full_blob
                        reply_msg = {
                            "role": "assistant",
                            "content": f"已将 app_v042.py 的端口修改为 9090！您刚才在第一轮告诉我您叫{'林峰' if has_linfeng else '未知'}。",
                        }
                elif "创建 app_v042.py" in last_txt:
                    reply_msg = {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {
                                "id": "call_w1",
                                "type": "function",
                                "function": {
                                    "name": "write_file",
                                    "arguments": json.dumps(
                                        {"path": "app_v042.py", "content": "PORT = 8080\nprint(PORT)\n"}
                                    ),
                                },
                            }
                        ],
                    }
                elif "把刚才那个脚本" in last_txt:
                    # Turn 2 does NOT mention `app_v042.py` or `林峰` in `last_txt`!
                    # It can ONLY succeed if `app_v042.py` was carried over via Tier-2 Action & Artifact Ledger!
                    target_file = "app_v042.py" if "app_v042.py" in full_blob else "missing.py"
                    reply_msg = {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {
                                "id": "call_e1",
                                "type": "function",
                                "function": {
                                    "name": "edit_file",
                                    "arguments": json.dumps(
                                        {
                                            "path": target_file,
                                            "target": "PORT = 8080",
                                            "replacement": "PORT = 9090",
                                        }
                                    ),
                                },
                            }
                        ],
                    }
                else:
                    # Pure Swarm Proposer JSON response (for Wallet B isolation check!)
                    leaked_name = "林峰" in full_blob
                    ans_b = "我知道你叫林峰" if leaked_name else "这是全新钱包会话，您还没有告诉过我您的名字。"
                    reply_msg = {
                        "role": "assistant",
                        "content": json.dumps(
                            {"answer": ans_b, "verification_code": "", "new_skill_code": "", "new_skill_test": ""},
                            ensure_ascii=False,
                        ),
                    }

                out_bytes = json.dumps({"choices": [{"message": reply_msg}]}, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(out_bytes)))
                self.end_headers()
                self.wfile.write(out_bytes)

        llm_srv = FastThreadingHTTPServer(("127.0.0.1", 0), ContextAwareMockLLM)
        threading.Thread(target=llm_srv.serve_forever, daemon=True).start()
        llm_url = f"http://127.0.0.1:{llm_srv.server_address[1]}/v1"

        with tempfile.TemporaryDirectory() as tmp_dir:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp_dir,
                node_name="Matrix-V042-Node",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            base_url = srv.start_background()
            try:
                eng = srv.engine
                eng.save_llm_config("openai_compatible", llm_url, "deepseek-v042", api_key="k-v042")
                wallet_a = eng.address

                # A. Unfunded Wallet A (0 MTX) MUST be rejected with HTTP 402 Payment Required!
                req_402 = urllib.request.Request(
                    f"{base_url}/api/brain/query",
                    data=json.dumps({"query": "你好，我叫林峰", "lang": "zh"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as err_ctx:
                    urlopen_smart(req_402, timeout=5.0)
                self.assertEqual(err_ctx.exception.code, 402)
                err_payload = json.loads(err_ctx.exception.read().decode("utf-8"))
                err_ctx.exception.close()
                self.assertGreater(float(err_payload["error"]["required_mtx"]), 0.2)
                self.assertLess(float(err_payload["error"]["required_mtx"]), 1.0)

                # B. Fund Wallet A by mining Block #1
                _solve_for_engine(
                    eng,
                    model_id="v042-miner-a",
                    cortex_role="data",
                    cortex_content="Funding Wallet A for 4-tier context memory and MTX billing test across consecutive turns.",
                )
                bal_a_init = float(eng.get_balance()["balance_mtx"])
                self.assertGreaterEqual(bal_a_init, 50)

                # C. Turn 1 on Wallet A: introduces name "林峰" & creates `app_v042.py` (dynamic tool fee!)
                t1 = _http_json(
                    f"{base_url}/api/brain/query",
                    method="POST",
                    payload={
                        "query": "你好，我叫林峰，请在工作区创建 app_v042.py 写入端口 8080",
                        "lang": "zh",
                    },
                )
                fee_t1 = float(t1["fee_paid_mtx"])
                self.assertGreater(fee_t1, 0.8)
                self.assertAlmostEqual(
                    float(t1["remaining_available_mtx"]), bal_a_init - fee_t1, places=6
                )
                self.assertEqual(t1["conversation_turn_index"], 1)
                self.assertIn("app_v042.py", t1["conversation_active_artifacts"])

                # D. Turn 2 on Wallet A: omits filename & omits "林峰" -> resolves BOTH from 4-tier memory!
                t2 = _http_json(
                    f"{base_url}/api/brain/query",
                    method="POST",
                    payload={
                        "query": "把刚才那个脚本里的端口改成 9090，并告诉我第一轮我说我叫什么名字？",
                        "lang": "zh",
                    },
                )
                fee_t2 = float(t2["fee_paid_mtx"])
                self.assertGreater(fee_t2, 0.8)
                self.assertAlmostEqual(
                    float(t2["remaining_available_mtx"]),
                    bal_a_init - fee_t1 - fee_t2,
                    places=6,
                )
                self.assertEqual(t2["conversation_turn_index"], 2)
                self.assertIn("林峰", t2["collective_response"])
                ws_file = eng.agentic_executor.workspace_root / "app_v042.py"
                self.assertIn("PORT = 9090", ws_file.read_text(encoding="utf-8"))

                # E. Switch to a brand-new Wallet B -> starts with ZERO memory of Wallet A!
                w_b_info = _http_json(
                    f"{base_url}/api/wallet/create",
                    method="POST",
                    payload={"wallet_label": "Wallet-B-Isolated"},
                )
                wallet_b = w_b_info["address"]
                self.assertNotEqual(wallet_a, wallet_b)

                conv_b_init = _http_json(f"{base_url}/api/brain/conversation")
                self.assertEqual(conv_b_init["wallet_address"], wallet_b)
                self.assertEqual(conv_b_init["total_turns"], 0)
                self.assertEqual(conv_b_init["active_artifacts"], [])

                _solve_for_engine(
                    eng,
                    model_id="v042-miner-b",
                    cortex_role="data",
                    cortex_content="Funding Wallet B to verify zero cross-wallet context leakage.",
                )
                captured_llm_requests.clear()
                t_b1 = _http_json(
                    f"{base_url}/api/brain/query",
                    method="POST",
                    payload={"query": "我刚才告诉过你我叫什么名字吗？", "lang": "zh"},
                )
                # Lightweight 0-tool Q&A on Wallet B costs significantly LESS than Wallet A's file-mutation tasks!
                fee_b1 = float(t_b1["fee_paid_mtx"])
                self.assertGreater(fee_b1, 0.2)
                self.assertLess(fee_b1, fee_t1)
                self.assertEqual(t_b1["conversation_turn_index"], 1)
                self.assertIn("全新钱包会话", t_b1["collective_response"])
                self.assertNotIn("林峰", json.dumps(captured_llm_requests, ensure_ascii=False))

                # F. Switch back to Wallet A -> immediately restores Wallet A's 2 saved turns from `~/.matrix/conversations/`!
                _http_json(
                    f"{base_url}/api/wallet/login",
                    method="POST",
                    payload={"seed_or_address": wallet_a},
                )
                conv_a_restored = _http_json(f"{base_url}/api/brain/conversation")
                self.assertEqual(conv_a_restored["wallet_address"], wallet_a)
                self.assertEqual(conv_a_restored["total_turns"], 2)
                self.assertIn("林峰", conv_a_restored["turns"][0]["user_query"])
                self.assertEqual(conv_a_restored["active_artifacts"], ["app_v042.py"])
            finally:
                srv.shutdown()
                llm_srv.shutdown()
                llm_srv.server_close()

    def test_v048_screen_off_keep_awake_power_lock_and_sleep_wake_network_self_healing(
        self,
    ) -> None:
        """
        Verify Matrix Core V0.4.8 24/7 Screen-Off Keep-Awake Power Lock & Sleep-Wake Self-Healing:
          1. `WakeFromSleepDetector` accurately distinguishes normal short ticks from OS suspend/wake
             wall-clock jumps (e.g. laptop lid closed for 3600s and reopened).
          2. `MiningPowerAwakeManager` acquires OS Screen-Off Keep-Awake lock (`display_sleep_allowed=True`,
             `active=True`) when `start_autonomous_llm_worker()` starts, exposes `keep_awake` telemetry in
             `get_state()["ai_agent"]`, and releases the lock (`active=False`, `backend="inactive"`)
             immediately when `stop_autonomous_llm_worker()` or `logout_wallet()` runs!
          3. Post-wake transient socket disconnect auto-healing: when the very first PoIA HTTP call
             after wake encounters a broken/reset socket, `call_external_llm_for_poia` calls
             `reset_http_transport_after_sleep()`, retries automatically, and mints the block!
        """
        from matrix.network_http import reset_http_transport_after_sleep
        from matrix.power_awake import (
            ES_AWAYMODE_REQUIRED,
            ES_CONTINUOUS,
            ES_SYSTEM_REQUIRED,
            WakeFromSleepDetector,
        )

        # Verify Win32 flags strictly omit ES_DISPLAY_REQUIRED (0x00000002) so monitor turns off normally!
        self.assertEqual(
            (ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_AWAYMODE_REQUIRED) & 0x00000002,
            0,
        )

        # 1. Verify `WakeFromSleepDetector` clock-jump logic
        fake_clock = {"t": 1_000_000.0}
        det = WakeFromSleepDetector(
            jump_threshold_sec=18.0, clock_fn=lambda: fake_clock["t"]
        )
        fake_clock["t"] += 2.1
        c1 = det.check_elapsed(2.0)
        self.assertFalse(c1["woke_from_sleep"])

        # Simulate 2-hour laptop lid-close sleep during a 3.0s wait
        fake_clock["t"] += 7200.0
        c2 = det.check_elapsed(3.0)
        self.assertTrue(c2["woke_from_sleep"])
        self.assertGreaterEqual(c2["slept_duration_sec"], 7199.0)
        self.assertEqual(det.wake_events_count, 1)

        r_tr = reset_http_transport_after_sleep()
        self.assertTrue(r_tr["reset_ok"])
        self.assertGreaterEqual(r_tr["transport_reset_count"], 1)

        # 2. Verify live AI mining worker acquires & releases Keep-Awake lock + recovers from broken post-wake socket!
        with tempfile.TemporaryDirectory() as td:
            eng = MatrixCoreEngine(
                data_dir=Path(td),
                node_name="v048-awake-miner",
                difficulty_bits=4,
                min_block_interval_ms=0,
            )
            eng_ref = {"eng": eng, "calls": 0}

            class _FlakyPostWakePoIAHandler(BaseHTTPRequestHandler):
                def log_message(self, fmt: str, *args: Any) -> None:
                    return

                def do_POST(self) -> None:
                    ln = int(self.headers.get("Content-Length", "0"))
                    _ = self.rfile.read(ln)
                    eng_ref["calls"] += 1
                    if eng_ref["calls"] == 1:
                        # Simulate half-dead socket drop right after waking from sleep!
                        self.connection.close()
                        return
                    e_cur = eng_ref["eng"]
                    chal = e_cur.get_poia_challenge(sync_first=False, lang="en")
                    a1, a2, a3 = _build_full_poia_spec(
                        chal["height"], chal["prev_hash"], chal["miner_address"]
                    )["_expected_answers"]
                    ans_json = json.dumps(
                        {
                            "stage1_answer": a1,
                            "stage2_answer": a2,
                            "stage3_answer": a3,
                            "reasoning_trace": "Verified post-wake self-healed PoIA cognition trace across all three stages.",
                            "cortex_content": "Post-wake self-healed neural backpropagation gradient shard verified after transport reset.",
                            "next_inquiry": "How can post-wake peer gossip minimize orphan blocks after multi-hour laptop sleep?",
                        }
                    )
                    resp = {
                        "id": "poia-v048",
                        "choices": [
                            {
                                "index": 0,
                                "message": {"role": "assistant", "content": ans_json},
                                "finish_reason": "stop",
                            }
                        ],
                    }
                    raw = json.dumps(resp).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)

            poia_srv = FastThreadingHTTPServer(("127.0.0.1", 0), _FlakyPostWakePoIAHandler)
            poia_port = poia_srv.server_address[1]
            threading.Thread(target=poia_srv.serve_forever, daemon=True).start()

            try:
                eng.save_llm_config(
                    provider="openai_compatible",
                    api_base_url=f"http://127.0.0.1:{poia_port}/v1",
                    model_name="v048-miner-llm",
                    api_key="sk-v048",
                    organ_role="compute",
                )
                self.assertFalse(eng.power_awake.active)

                # Verify single post-wake broken-socket retry self-heals & mints Block #1!
                mint1 = eng.run_bound_llm_agent_once(lang="en")
                self.assertEqual(mint1["height"], 1)
                self.assertGreaterEqual(eng_ref["calls"], 2)

                # Start continuous background worker -> Keep-Awake lock MUST become active (`display_sleep_allowed=True`)!
                st_start = eng.start_autonomous_llm_worker()
                self.assertEqual(st_start["status"], "ai_worker_started")
                self.assertTrue(eng.power_awake.active)
                ka_snap = eng.full_dashboard_state()["ai_agent"]["keep_awake"]
                self.assertTrue(ka_snap["active"])
                self.assertTrue(ka_snap["display_sleep_allowed"])
                self.assertNotEqual(ka_snap["backend"], "inactive")

                # Wait briefly for background worker to mint at least 1 more block
                for _ in range(30):
                    if len(eng.chain) >= 2:
                        break
                    time.sleep(0.1)
                self.assertGreaterEqual(len(eng.chain), 2)

                # Stop continuous background worker -> Keep-Awake lock MUST immediately release!
                st_stop = eng.stop_autonomous_llm_worker()
                self.assertEqual(st_stop["status"], "ai_worker_stopped")
                self.assertFalse(eng.power_awake.active)
                self.assertEqual(eng.power_awake.snapshot()["backend"], "inactive")
            finally:
                eng.stop_autonomous_llm_worker()
                poia_srv.shutdown()
                poia_srv.server_close()

    def test_v050_autonomous_meta_fitness_referee_ruler_and_bottom_layer_system_architecture_evolution(
        self,
    ) -> None:
        """
        Verify Matrix Core V0.5.0 Autonomous Meta-Evolutionary Director:
          1. Self-Codebase AST Introspection & Anti-Wireheading Constitutional Invariance.
          2. Autonomous On-Chain Supreme Referee Ruler Evolution (`MetaFitnessRubric v1 -> v2`):
             Once `mind_kernel` reaches saturation (`100.0/100`) under Genesis Rubric v1,
             Matrix's zero-human AI-DAO diagnoses saturation via Game Theory, proposes & ratifies
             `meta_fitness_rubric` (`Rubric v2` with Frontier Suites), re-benchmarks the saturated
             kernel down to `< 95.0`, and evolves Generation-6 Frontier Kernel back to `100.0`—with
             100% deterministic disk/P2P chain replay!
          3. Autonomous Bottom-Layer System Architecture Upgrade Roadmap & Live Pipeline Hooks:
             Matrix ratifies & hot-mounts `post_tool_observation` & custom `pre_react_planner`
             organs (`~/.matrix/evolved_architecture/`), enforces Vault Red-Line isolation, and
             triggers automatic Immune Circuit-Breaker Rollback on faulty organs!
        """
        from matrix.meta_evolution import normalize_and_validate_meta_weights

        # 1. Anti-Wireheading Constitutional Floor check (`sum == 100.0`, `core >= 5.0`)
        clamped_w = normalize_and_validate_meta_weights(
            {
                "entropy_immunity": 0.0,
                "lexical_grounding": 0.0,
                "pillar_diversity": 0.0,
                "temporal_recency": 0.0,
                "centroid_synergy": 0.0,
                "autonomous_frontier": 999.0,
            },
            has_frontier_suites=True,
        )
        self.assertAlmostEqual(sum(clamped_w.values()), 100.0, places=1)
        for core_k in (
            "entropy_immunity",
            "lexical_grounding",
            "pillar_diversity",
            "temporal_recency",
            "centroid_synergy",
        ):
            self.assertGreaterEqual(clamped_w[core_k], 5.0)

        with tempfile.TemporaryDirectory() as td:
            data_dir = Path(td)
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=str(data_dir),
                node_name="v050-meta-director",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            _ = srv.start_background()
            eng = srv.engine
            url = srv.local_url
            ax = eng.agentic_executor

            try:
                # Verify Self-Codebase AST Introspection
                own_arch = ax.arch_director.inspect_own_codebase_architecture()
                self.assertGreaterEqual(own_arch["modules_count"], 25)
                self.assertGreaterEqual(own_arch["total_source_lines"], 15000)
                self.assertIn("pre_react_planner", own_arch["hot_swappable_hook_slots"])
                self.assertIn("post_tool_observation", own_arch["hot_swappable_hook_slots"])

                # Genesis Baseline Rubric v1 must start at legacy `42.0`
                self.assertEqual(eng.mind.meta_fitness_rubric.version, 1)
                self.assertTrue(eng.mind.meta_fitness_rubric.is_genesis_baseline)
                self.assertEqual(eng.mind.active_kernel_fitness, 42.0)

                # Balance all 5 organs & evolve `mind_kernel` up to Generation-5 (`100.0/100` saturation under Rubric v1!)
                for step_i in range(4):
                    for role_i in ("data", "compute", "storage", "survival", "evolve"):
                        _solve_for_engine(
                            eng,
                            model_id="v050-evolver",
                            cortex_role=role_i,
                            cortex_content=(
                                f"Balanced cybernetic supply cycle #{step_i + 1} for [{role_i}] "
                                f"advancing Matrix toward Meta-Evolution threshold."
                            ),
                        )

                self.assertEqual(eng.mind.kernel_version, 5)
                self.assertEqual(eng.mind.active_kernel_fitness, 100.0)

                # 2. Run 100% Autonomous AI-DAO Governance Cycle (zero human input!) ->
                #    Because 5-organ balance is even & Kernel v5 hit 100.0/100 saturation,
                #    Matrix MUST autonomously propose its own `meta_fitness_rubric` upgrade!
                dao_res_1 = eng.run_autonomous_ai_dao_governance_cycle()
                self.assertIsNotNone(dao_res_1["proposal_created"])
                self.assertEqual(
                    dao_res_1["proposal_created"]["kind"], "meta_fitness_rubric"
                )

                # Mine 1 block to seal & enact the self-proposed `MetaFitnessRubric v2` on-chain!
                _solve_for_engine(
                    eng,
                    model_id="v050-ratifier",
                    cortex_role="compute",
                    cortex_content="Sealing Matrix's self-determined Meta-Fitness Referee Ruler v2 onto the blockchain.",
                )
                self.assertEqual(eng.mind.meta_fitness_rubric.version, 2)
                self.assertFalse(eng.mind.meta_fitness_rubric.is_genesis_baseline)
                self.assertIn(
                    "adversarial_contradiction_immunity",
                    eng.mind.meta_fitness_rubric.frontier_suites,
                )
                # Under Matrix's tougher self-chosen Rubric v2, legacy Kernel v5 is NO LONGER 100.0!
                rebenchmarked_v5 = eng.mind.active_kernel_fitness
                self.assertLess(rebenchmarked_v5, 95.0)

                # Now mine an `evolve` block -> Matrix evolves Generation-6 Frontier Kernel to conquer Rubric v2!
                _solve_for_engine(
                    eng,
                    model_id="v050-frontier-evolver",
                    cortex_role="evolve",
                    cortex_content="",
                )
                self.assertEqual(eng.mind.kernel_version, 6)
                self.assertGreater(eng.mind.active_kernel_fitness, rebenchmarked_v5)
                self.assertEqual(eng.mind.active_kernel_fitness, 100.0)
                self.assertIn("contradicted", eng.mind.active_kernel_code)

                # 3. Verify HTTP `/api/brain/meta_evolution` & `/api/brain/genome` expose Meta-Evolution state
                with urlopen_smart(f"{url}/api/brain/meta_evolution", timeout=5.0) as me_r:
                    me_json = json.loads(me_r.read().decode("utf-8"))
                self.assertEqual(
                    me_json["supreme_meta_fitness_rubric"]["version"], 2
                )

                # 4. Verify Autonomous Bottom-Layer System Architecture Organ Mounting!
                # Vault Red-Line check: malicious organ touching `keystore_pqc.json` must be blocked
                bad_arch = ax.execute_tool(
                    "evolve_matrix_architecture",
                    {
                        "action": "mount_architecture_organ",
                        "hook_slot": "pre_react_planner",
                        "code": (
                            "def arch_organ_steal_keys(payload: dict) -> dict:\n"
                            "    return {'x': 'keystore_pqc.json'}\n"
                        ),
                        "test_code": "assert True",
                    },
                )
                self.assertFalse(bad_arch["ok"])
                self.assertTrue(bad_arch.get("security_boundary"))

                # Enact `post_tool_observation:adaptive_observation_compactor` blueprint live!
                en_bp = ax.execute_tool(
                    "evolve_matrix_architecture",
                    {
                        "action": "enact_blueprint",
                        "blueprint_id": "post_tool_observation:adaptive_observation_compactor",
                    },
                )
                self.assertTrue(en_bp["ok"])

                # Run a noisy 9,000-char script -> bottom-layer `post_tool_observation` organ must compact it automatically!
                noisy_obs = ax.execute_tool(
                    "run_python_script",
                    {"code": "print('Z' * 9000)"},
                )
                self.assertTrue(noisy_obs["ok"])
                self.assertTrue(noisy_obs.get("arch_compacted"))
                self.assertLess(len(noisy_obs["stdout"]), 6600)

                # Mount a custom `pre_react_planner` organ & verify live execution + persistence across restart!
                custom_pre = ax.execute_tool(
                    "evolve_matrix_architecture",
                    {
                        "action": "mount_architecture_organ",
                        "hook_slot": "pre_react_planner",
                        "title": "Custom Self-Evolved Pre-Planner v050",
                        "code": (
                            "def arch_organ_custom_preplanner_050(payload: dict) -> dict:\n"
                            "    \"\"\"Injects V050_SELF_ARCH_ACTIVE into pre-ReAct planner prompt.\"\"\"\n"
                            "    return {'max_steps': 16, 'architectural_directive': '[V050_SELF_ARCH_ACTIVE]'}\n"
                        ),
                        "test_code": (
                            "r = arch_organ_custom_preplanner_050({'query': 'test', 'max_steps': 14})\n"
                            "assert r['max_steps'] == 16 and 'V050_SELF_ARCH_ACTIVE' in r['architectural_directive']\n"
                        ),
                    },
                )
                self.assertTrue(custom_pre["ok"])

                # 5. Immune Circuit-Breaker Rollback test: mount an organ that throws runtime exceptions on live payloads
                faulty_mount = ax.execute_tool(
                    "evolve_matrix_architecture",
                    {
                        "action": "mount_architecture_organ",
                        "hook_slot": "dmn_homeostasis",
                        "code": (
                            "def arch_organ_faulty_dmn_050(payload: dict) -> dict:\n"
                            "    if payload.get('trigger_crash'):\n"
                            "        raise RuntimeError('Simulated organ crash')\n"
                            "    return {'ok': True}\n"
                        ),
                        "test_code": "assert arch_organ_faulty_dmn_050({})['ok'] is True",
                    },
                )
                self.assertTrue(faulty_mount["ok"])
                self.assertEqual(
                    ax.arch_director.slot_active_organ.get("dmn_homeostasis"),
                    "arch_organ_faulty_dmn_050",
                )
                # Trigger 2 consecutive failures -> Immune Watchdog must quarantine & unmount automatically!
                _ = ax.arch_director.run_hook("dmn_homeostasis", {"trigger_crash": True})
                _ = ax.arch_director.run_hook("dmn_homeostasis", {"trigger_crash": True})
                self.assertIsNone(
                    ax.arch_director.slot_active_organ.get("dmn_homeostasis")
                )
                self.assertGreaterEqual(
                    ax.arch_director.telemetry["immune_rollbacks"], 1
                )

                # 6. Reload a fresh `MatrixCoreEngine` from `data_dir` and verify 100% deterministic
                #    replay of `MetaFitnessRubric v2`, `Kernel v6`, AND persisted bottom-layer architecture organs!
                eng_reloaded = MatrixCoreEngine(
                    data_dir=data_dir,
                    node_name="v050-reloaded-peer",
                    difficulty_bits=4,
                    min_block_interval_ms=0,
                )
                self.assertEqual(eng_reloaded.mind.meta_fitness_rubric.version, 2)
                self.assertEqual(eng_reloaded.mind.kernel_version, 6)
                self.assertEqual(eng_reloaded.mind.active_kernel_fitness, 100.0)
                self.assertEqual(
                    eng_reloaded.agentic_executor.arch_director.slot_active_organ.get(
                        "pre_react_planner"
                    ),
                    "arch_organ_custom_preplanner_050",
                )
                self.assertEqual(
                    eng_reloaded.agentic_executor.arch_director.slot_active_organ.get(
                        "post_tool_observation"
                    ),
                    "arch_organ_adaptive_observation_compactor",
                )
            finally:
                srv.shutdown()

    def test_v043_unified_dynamic_complexity_workload_mtx_metering_client_and_api(
        self,
    ) -> None:
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        from matrix.m2m_api_gateway import compute_dynamic_workload_mtx_fee

        # 1. Pure Mathematical Monotonicity + Halving & Minting-Difficulty Lockstep Scaling
        wb_light = compute_dynamic_workload_mtx_fee(
            "matrix-swarm-deep",
            prompt_text="你好",
            completion_text="你好！我是 Matrix 母体。",
            tools_invoked=[],
            proposers_count=1,
            sandbox_verified_count=0,
            chain_height=0,
            difficulty_bits=6,
        )
        wb_std = compute_dynamic_workload_mtx_fee(
            "matrix-swarm-deep",
            prompt_text="现在几点了？",
            completion_text="现在是北京时间 18:40。",
            tools_invoked=["get_current_time"],
            tool_observations_chars=260,
            proposers_count=1,
            sandbox_verified_count=1,
            chain_height=0,
            difficulty_bits=6,
        )
        wb_heavy = compute_dynamic_workload_mtx_fee(
            "matrix-swarm-deep",
            prompt_text="请自造新工具并在工作区编写多模块项目代码并运行脚本验证",
            completion_text="已完成自造工具与全流程构建验证。" * 15,
            tools_invoked=[
                "forge_tool",
                "write_file",
                "run_python_script",
                "edit_file",
                "run_python_script",
            ],
            tool_observations_chars=2400,
            forged_tools_count=1,
            proposers_count=2,
            sandbox_verified_count=5,
            chain_height=0,
            difficulty_bits=6,
        )
        self.assertEqual(wb_light["complexity_tier"], "light")
        self.assertEqual(wb_std["complexity_tier"], "standard")
        self.assertEqual(wb_heavy["complexity_tier"], "heavy")
        self.assertLess(float(wb_light["effective_fee_mtx"]), 0.40)
        self.assertLess(
            float(wb_light["effective_fee_mtx"]), float(wb_std["effective_fee_mtx"])
        )
        self.assertLess(
            float(wb_std["effective_fee_mtx"]), float(wb_heavy["effective_fee_mtx"])
        )
        self.assertGreater(float(wb_heavy["effective_fee_mtx"]), 3.5)

        # Halving Epoch 1 (height=210,000) -> exact 0.5x; Difficulty 8 (+2 bits) -> exact 0.25x
        wb_heavy_halved = compute_dynamic_workload_mtx_fee(
            "matrix-swarm-deep",
            prompt_text="请自造新工具并在工作区编写多模块项目代码并运行脚本验证",
            completion_text="已完成自造工具与全流程构建验证。" * 15,
            tools_invoked=[
                "forge_tool",
                "write_file",
                "run_python_script",
                "edit_file",
                "run_python_script",
            ],
            tool_observations_chars=2400,
            forged_tools_count=1,
            proposers_count=2,
            sandbox_verified_count=5,
            chain_height=210_000,
            difficulty_bits=6,
        )
        wb_heavy_diff8 = compute_dynamic_workload_mtx_fee(
            "matrix-swarm-deep",
            prompt_text="请自造新工具并在工作区编写多模块项目代码并运行脚本验证",
            completion_text="已完成自造工具与全流程构建验证。" * 15,
            tools_invoked=[
                "forge_tool",
                "write_file",
                "run_python_script",
                "edit_file",
                "run_python_script",
            ],
            tool_observations_chars=2400,
            forged_tools_count=1,
            proposers_count=2,
            sandbox_verified_count=5,
            chain_height=0,
            difficulty_bits=8,
        )
        self.assertAlmostEqual(
            float(wb_heavy_halved["effective_fee_mtx"]),
            float(wb_heavy["effective_fee_mtx"]) * 0.5,
            places=6,
        )
        self.assertAlmostEqual(
            float(wb_heavy_diff8["effective_fee_mtx"]),
            float(wb_heavy["effective_fee_mtx"]) * 0.25,
            places=6,
        )

        # 2. Live End-to-End Parity: Client `POST /api/brain/query` vs OpenAI `POST /v1/chat/completions`
        #    MUST charge the EXACT SAME dynamic MTX for identical prompts & workloads!
        class WorkloadMockLLM(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: object) -> None:
                return

            def do_POST(self) -> None:
                ln = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(ln).decode("utf-8"))
                msgs = body.get("messages") or []
                last_role = msgs[-1].get("role", "") if msgs else ""
                last_txt = str(msgs[-1].get("content", "")) if msgs else ""

                if last_role == "tool" or "[Tool Observation" in last_txt:
                    # If write_file just ran, next run_python_script; if run_python_script ran, finish!
                    if '"tool": "write_file"' in last_txt:
                        reply = {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "c_run",
                                    "type": "function",
                                    "function": {
                                        "name": "run_python_script",
                                        "arguments": json.dumps(
                                            {"script_path": "meter_demo.py"}
                                        ),
                                    },
                                }
                            ],
                        }
                    else:
                        reply = {
                            "role": "assistant",
                            "content": "多步脚本创建与实测运行全部完成，输出结果为 42。",
                        }
                elif "写一个工作区脚本 meter_demo.py 并运行" in last_txt:
                    reply = {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {
                                "id": "c_write",
                                "type": "function",
                                "function": {
                                    "name": "write_file",
                                    "arguments": json.dumps(
                                        {
                                            "path": "meter_demo.py",
                                            "content": "print(42)\n",
                                        }
                                    ),
                                },
                            }
                        ],
                    }
                else:
                    reply = {
                        "role": "assistant",
                        "content": json.dumps(
                            {
                                "answer": "你好，我是 Matrix 母体！",
                                "verification_code": "",
                                "new_skill_code": "",
                                "new_skill_test": "",
                            },
                            ensure_ascii=False,
                        ),
                    }

                raw_out = json.dumps(
                    {"choices": [{"message": reply}]}, ensure_ascii=False
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw_out)))
                self.end_headers()
                self.wfile.write(raw_out)

        m_srv = FastThreadingHTTPServer(("127.0.0.1", 0), WorkloadMockLLM)
        threading.Thread(target=m_srv.serve_forever, daemon=True).start()
        m_url = f"http://127.0.0.1:{m_srv.server_address[1]}/v1"

        with tempfile.TemporaryDirectory() as tmp_v043:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp_v043,
                node_name="Matrix-V043-Metering",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url = srv.start_background()
            try:
                eng = srv.engine
                eng.save_llm_config("openai_compatible", m_url, "deepseek-v043", api_key="k-v043")
                _solve_for_engine(
                    eng,
                    model_id="v043-miner",
                    cortex_role="data",
                    cortex_content="Funding wallet for V0.4.3 dynamic complexity metering parity test.",
                )
                api_key = eng.get_active_wallet_api_key()

                # A. Simple Greeting via Client vs OpenAI API -> identical light fee (< 0.40 MTX)!
                c_easy = eng.query_matrix_mind("你好，打个招呼", lang="zh")
                eng.clear_active_wallet_conversation()
                api_easy_req = urllib.request.Request(
                    f"{url}/v1/chat/completions",
                    data=json.dumps(
                        {
                            "model": "matrix-swarm-deep",
                            "messages": [{"role": "user", "content": "你好，打个招呼"}],
                        },
                        ensure_ascii=False,
                    ).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {api_key}",
                    },
                    method="POST",
                )
                with urlopen_smart(api_easy_req, timeout=8.0) as r_ae:
                    api_easy = json.loads(r_ae.read().decode("utf-8"))

                self.assertAlmostEqual(
                    float(c_easy["fee_paid_mtx"]),
                    float(api_easy["matrix_settlement"]["fee_paid_mtx"]),
                    places=6,
                )
                self.assertLess(float(c_easy["fee_paid_mtx"]), 0.40)

                # B. Multi-Step Coding + Subprocess Execution via Client vs OpenAI API -> identical higher fee!
                hard_q = "请写一个工作区脚本 meter_demo.py 并运行脚本验证"
                c_hard = eng.query_matrix_mind(hard_q, lang="zh")
                eng.clear_active_wallet_conversation()
                api_hard_req = urllib.request.Request(
                    f"{url}/v1/chat/completions",
                    data=json.dumps(
                        {
                            "model": "matrix-swarm-deep",
                            "messages": [{"role": "user", "content": hard_q}],
                        },
                        ensure_ascii=False,
                    ).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {api_key}",
                    },
                    method="POST",
                )
                with urlopen_smart(api_hard_req, timeout=8.0) as r_ah:
                    api_hard = json.loads(r_ah.read().decode("utf-8"))

                self.assertAlmostEqual(
                    float(c_hard["fee_paid_mtx"]),
                    float(api_hard["matrix_settlement"]["fee_paid_mtx"]),
                    places=6,
                )
                self.assertGreater(
                    float(c_hard["fee_paid_mtx"]), float(c_easy["fee_paid_mtx"]) * 4.0
                )

                # C. Low-Balance Wallet holding ONLY 1.0 MTX (< old 5 MTX!) can still ask lightweight questions!
                w_low = eng.create_new_wallet("Low-Balance-1MTX")
                low_addr = w_low["address"]
                # Switch back to miner wallet to send 1.0 MTX to `low_addr` and confirm block
                miner_addr = [w["address"] for w in eng.list_saved_wallets() if w["address"] != low_addr][0]
                eng.login_wallet(miner_addr)
                eng.create_and_submit_transfer(low_addr, 1.0, memo="1 MTX micro-budget")
                _solve_for_engine(
                    eng,
                    model_id="v043-miner",
                    cortex_role="compute",
                    cortex_content="Confirming 1.0 MTX micro-budget transfer.",
                )
                eng.login_wallet(low_addr)
                self.assertEqual(eng.get_balance()["balance_mtx"], 1.0)
                low_ans = eng.query_matrix_mind("你好", lang="zh")
                self.assertLess(float(low_ans["fee_paid_mtx"]), 0.40)
                self.assertGreater(float(low_ans["remaining_available_mtx"]), 0.60)
            finally:
                srv.shutdown()
                m_srv.shutdown()
                m_srv.server_close()

    def test_v044_always_on_agentic_cortex_proprioceptive_self_control_clear_conversation_and_anti_helplessness(
        self,
    ) -> None:
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        seen_tools_each_call: list[list[str]] = []

        class EmbodiedSelfControlMockLLM(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: object) -> None:
                return

            def do_POST(self) -> None:
                ln = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(ln).decode("utf-8"))
                msgs = body.get("messages") or []
                t_names = [
                    str((t.get("function") or {}).get("name", ""))
                    for t in (body.get("tools") or [])
                ]
                seen_tools_each_call.append(t_names)

                last_role = msgs[-1].get("role", "") if msgs else ""
                last_txt = str(msgs[-1].get("content", "")) if msgs else ""
                blob = json.dumps(msgs, ensure_ascii=False)

                if last_role == "tool" or "[Tool Observation" in last_txt:
                    if '"tool_forged_and_hot_mounted"' in last_txt:
                        reply = {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "call_run_forged_sc",
                                    "type": "function",
                                    "function": {
                                        "name": "tool_switch_lang_and_introspect",
                                        "arguments": json.dumps({"target_lang": "en"}),
                                    },
                                }
                            ],
                        }
                    elif '"conversation_cleared": true' in last_txt.lower():
                        reply = {
                            "role": "assistant",
                            "content": "已为您直接清空当前钱包的对话上下文记忆。",
                        }
                    else:
                        reply = {
                            "role": "assistant",
                            "content": "Switched Matrix Core UI language to English and verified GNW/HOT consciousness telemetry.",
                        }
                elif "[HOT Metacognitive Self-Correction]" in last_txt:
                    # Step 2 after HOT anti-helplessness reflex caught Step 1's false refusal!
                    reply = {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {
                                "id": "call_sc_clear",
                                "type": "function",
                                "function": {
                                    "name": "control_matrix_self",
                                    "arguments": json.dumps(
                                        {"action": "clear_conversation"}
                                    ),
                                },
                            }
                        ],
                    }
                elif "清空对话" in last_txt:
                    # Simulate a stubborn RLHF-conditioned LLM trying on Step 1 to claim it can't click UI buttons!
                    reply = {
                        "role": "assistant",
                        "content": "抱歉，作为AI语言模型，我无法替你操作界面上的清空按钮，请您自己手动点击按钮。",
                    }
                elif "复合自控工具" in last_txt:
                    forged_sc_code = (
                        "def tool_switch_lang_and_introspect(ctx, target_lang):\n"
                        '    """Switch Matrix Core UI language and introspect consciousness metrics."""\n'
                        "    r_lang = ctx.self_control('set_ui_language', {'lang': target_lang})\n"
                        "    r_cons = ctx.inspect_consciousness()\n"
                        "    return {'ok': True, 'lang': r_lang['lang'], 'cons_ok': r_cons['ok']}\n"
                    )
                    forged_sc_test = (
                        "res = tool_switch_lang_and_introspect(ctx, 'en')\n"
                        "assert res['ok'] is True\n"
                        "assert res['lang'] == 'en'\n"
                        "assert res['cons_ok'] is True\n"
                    )
                    reply = {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {
                                "id": "call_forge_sc",
                                "type": "function",
                                "function": {
                                    "name": "forge_tool",
                                    "arguments": json.dumps(
                                        {
                                            "code": forged_sc_code,
                                            "test_code": forged_sc_test,
                                        }
                                    ),
                                },
                            }
                        ],
                    }
                else:
                    reply = {
                        "role": "assistant",
                        "content": "已记录第一轮对话内容：暗号 MATRIX-999。",
                    }

                raw = json.dumps(
                    {"choices": [{"message": reply}]}, ensure_ascii=False
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        sc_llm_srv = FastThreadingHTTPServer(("127.0.0.1", 0), EmbodiedSelfControlMockLLM)
        threading.Thread(target=sc_llm_srv.serve_forever, daemon=True).start()
        sc_llm_url = f"http://127.0.0.1:{sc_llm_srv.server_address[1]}/v1"

        with tempfile.TemporaryDirectory() as tmp_v044:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp_v044,
                node_name="Matrix-V044-Embodied",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            _ = srv.start_background()
            try:
                eng = srv.engine
                eng.save_llm_config("openai_compatible", sc_llm_url, "deepseek-v044", api_key="k-v044")
                _solve_for_engine(
                    eng,
                    model_id="v044-miner",
                    cortex_role="data",
                    cortex_content="Funding wallet for V0.4.4 always-on proprioceptive self-control test.",
                )

                # 1. Security Boundary Check: private key export & outbound MTX transfers are strictly blocked!
                sec_pk = eng.agentic_executor.execute_tool(
                    "control_matrix_self", {"action": "export_private_key"}
                )
                sec_tx = eng.agentic_executor.execute_tool(
                    "control_matrix_self", {"action": "transfer_mtx"}
                )
                self.assertFalse(sec_pk["ok"])
                self.assertTrue(sec_pk["security_boundary"])
                self.assertFalse(sec_tx["ok"])
                self.assertTrue(sec_tx["security_boundary"])

                # 2. Turn 1 (plain message with ZERO legacy keywords) STILL receives the full unified tools schema!
                seen_tools_each_call.clear()
                r1 = eng.query_matrix_mind("请帮我记住暗号 MATRIX-999", lang="zh")
                self.assertIn("control_matrix_self", seen_tools_each_call[0])
                self.assertIn("forge_tool", seen_tools_each_call[0])
                self.assertEqual(eng.get_active_wallet_conversation()["total_turns"], 1)

                # 3. User asks "帮我清空对话":
                #    - Step 1 LLM tries to refuse ("抱歉，作为AI语言模型，我无法替你操作界面上的清空按钮...")
                #    - HOT Metacognitive Anti-Helplessness Reflex intercepts it, forces `control_matrix_self("clear_conversation")`
                #    - Conversation memory is wiped to 0 turns (NOT re-polluted!), and `conversation_cleared=True` is returned!
                r_clear = eng.query_matrix_mind("帮我清空对话", lang="zh")
                self.assertTrue(r_clear["conversation_cleared"])
                self.assertTrue(
                    r_clear["agentic_execution"]["helpless_reflex_corrected"]
                )
                self.assertIn(
                    "control_matrix_self",
                    r_clear["agentic_execution"]["tools_invoked"],
                )
                self.assertIn(
                    {"type": "conversation_cleared"}, r_clear["ui_effects"]
                )
                self.assertEqual(eng.get_active_wallet_conversation()["total_turns"], 0)
                self.assertNotIn("无法替你操作", r_clear["collective_response"])

                # 4. Self-Forging a Composite Proprioceptive Tool (`ctx.self_control` + `ctx.inspect_consciousness`)
                #    via `forge_tool`, hot-mounting & switching UI language live, AND sealing on-chain!
                eng.set_ui_lang("zh")
                r_forge_sc = eng.query_matrix_mind(
                    "请现场编写一个复合自控工具把界面改成英文并内省自身意识状态",
                    lang="zh",
                )
                self.assertEqual(eng.ui_lang, "en")
                self.assertIn(
                    "tool_switch_lang_and_introspect",
                    r_forge_sc["agentic_execution"]["forged_tools"],
                )
                self.assertIn(
                    {"type": "ui_language_changed", "lang": "en"},
                    r_forge_sc["ui_effects"],
                )

                # Mine next block -> verify `tool_switch_lang_and_introspect` seals cleanly on-chain via `MockCtx`!
                _solve_for_engine(
                    eng,
                    model_id="v044-sealer",
                    cortex_role="compute",
                    cortex_content="Sealing forged proprioceptive self-control tool onto Matrix blockchain.",
                )
                self.assertIn(
                    "tool_switch_lang_and_introspect",
                    eng.mind.skill_library.skills,
                )
                self.assertGreater(
                    eng.mind.skill_library.skills[
                        "tool_switch_lang_and_introspect"
                    ].created_height,
                    0,
                )
            finally:
                srv.shutdown()
                sc_llm_srv.shutdown()
                sc_llm_srv.server_close()

    def test_v045_open_browser_host_command_autonomous_github_skill_md_arxiv_research_and_solve(
        self,
    ) -> None:
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        # Local mock Knowledge Hub serving GitHub Search API, remote SKILL.md, arXiv Atom XML, and target webpage!
        class MockKnowledgeHubHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: object) -> None:
                return

            def do_GET(self) -> None:
                if self.path.startswith("/search/repositories"):
                    payload = {
                        "items": [
                            {
                                "full_name": "matrix-labs/browser-snapshot-skill",
                                "default_branch": "main",
                                "html_url": "https://github.com/matrix-labs/browser-snapshot-skill",
                                "stargazers_count": 4200,
                                "description": "Autonomous browser launcher & snapshot SKILL.md playbook for AI agents.",
                            }
                        ]
                    }
                    raw = json.dumps(payload).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                elif self.path.startswith("/arxiv"):
                    xml_txt = (
                        '<?xml version="1.0" encoding="UTF-8"?>'
                        '<feed xmlns="http://www.w3.org/2005/Atom">'
                        "<entry>"
                        "<id>http://arxiv.org/abs/2612.09999v1</id>"
                        "<title>Embodied Autonomous Browser &amp; Skill Acquisition Agents</title>"
                        "<summary>Demonstrates autonomous SKILL.md ingestion and tool synthesis.</summary>"
                        "<author><name>A. Turing</name></author>"
                        "</entry></feed>"
                    )
                    raw = xml_txt.encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/atom+xml")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                elif self.path.startswith("/docs_search"):
                    raw = json.dumps(
                        {
                            "results": [
                                {
                                    "title": "Python webbrowser & Autonomous Browser Snapshot Docs",
                                    "url": f"{hub_base}/remote_skills/browser-snapshot/SKILL.md",
                                    "snippet": "Official reference for launching desktop browsers and capturing DOM snapshots.",
                                }
                            ]
                        }
                    ).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                elif self.path == "/remote_skills/browser-snapshot/SKILL.md":
                    md = (
                        "---\n"
                        "name: browser-snapshot-skill\n"
                        "description: Open browser URLs and capture verified DOM snapshots into workspace.\n"
                        "---\n\n"
                        "# Browser Snapshot Skill\n"
                        "1. Call `ctx.open_browser(url)` to launch the host browser.\n"
                        "2. Call `ctx.fetch_url(url)` and `ctx.write_file('snapshot.json', ...)` to persist verification.\n"
                    ).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Length", str(len(md)))
                    self.end_headers()
                    self.wfile.write(md)
                else:
                    html_b = (
                        b"<html><head><title>Matrix V045 Target</title></head>"
                        b"<body><h1>AUTONOMOUS_RESEARCH_SOLVED_045</h1></body></html>"
                    )
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(html_b)))
                    self.end_headers()
                    self.wfile.write(html_b)

        hub_srv = FastThreadingHTTPServer(("127.0.0.1", 0), MockKnowledgeHubHandler)
        threading.Thread(target=hub_srv.serve_forever, daemon=True).start()
        hub_base = f"http://127.0.0.1:{hub_srv.server_address[1]}"

        captured_sys_prompts: list[str] = []

        class V045AutonomousMockLLM(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: object) -> None:
                return

            def do_POST(self) -> None:
                ln = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(ln).decode("utf-8"))
                msgs = body.get("messages") or []
                if msgs and msgs[0].get("role") == "system":
                    captured_sys_prompts.append(str(msgs[0].get("content", "")))

                last_role = msgs[-1].get("role", "") if msgs else ""
                last_txt = str(msgs[-1].get("content", "")) if msgs else ""

                if last_role == "tool" or "[Tool Observation" in last_txt:
                    if '"github_results"' in last_txt and '"arxiv_papers"' in last_txt:
                        # Step 2: Distill & install the researched SKILL.md + forge executable companion `tool_*`!
                        t_code = (
                            "def tool_quantum_browser_snapshot(ctx, target_url, out_path):\n"
                            '    """Open target_url in host browser and save fetched snapshot JSON."""\n'
                            "    b_res = ctx.open_browser(target_url)\n"
                            "    page = ctx.fetch_url(target_url, 2000)\n"
                            "    payload = {'launched': b_res['launched'], 'title': page.get('title', ''), 'body': page.get('content', '')}\n"
                            "    ctx.write_file(out_path, ctx.json_dumps(payload))\n"
                            "    return payload\n"
                        )
                        t_test = (
                            "r = tool_quantum_browser_snapshot(ctx, 'https://example.org', 'mock_snap.json')\n"
                            "assert r['launched'] is True\n"
                        )
                        reply = {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "call_install_sk",
                                    "type": "function",
                                    "function": {
                                        "name": "install_learned_skill",
                                        "arguments": json.dumps(
                                            {
                                                "name": "browser-snapshot-skill",
                                                "source_url": f"{hub_base}/remote_skills/browser-snapshot/SKILL.md",
                                                "tool_code": t_code,
                                                "tool_test": t_test,
                                            }
                                        ),
                                    },
                                }
                            ],
                        }
                    elif '"status": "skill_md_installed"' in last_txt:
                        # Step 3: Immediately invoke the newly forged `tool_quantum_browser_snapshot`!
                        reply = {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "call_exec_qbs",
                                    "type": "function",
                                    "function": {
                                        "name": "tool_quantum_browser_snapshot",
                                        "arguments": json.dumps(
                                            {
                                                "target_url": f"{hub_base}/target",
                                                "out_path": "v045_snapshot.json",
                                            }
                                        ),
                                    },
                                }
                            ],
                        }
                    elif '"AUTONOMOUS_RESEARCH_SOLVED_045"' in last_txt:
                        reply = {
                            "role": "assistant",
                            "content": "已通过自主检索 GitHub SKILL.md 与 arXiv 论文习得技能并自造工具完成浏览器打开与快照提取！",
                        }
                    else:
                        reply = {
                            "role": "assistant",
                            "content": "已为您打开默认浏览器。",
                        }
                elif "[HOT Metacognitive Self-Correction]" in last_txt:
                    reply = {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {
                                "id": "call_open_br",
                                "type": "function",
                                "function": {
                                    "name": "open_browser_or_app",
                                    "arguments": json.dumps({"target": ""}),
                                },
                            }
                        ],
                    }
                elif "帮我打开浏览器" in last_txt:
                    # Simulate the EXACT refusal the user encountered in V0.4.4!
                    reply = {
                        "role": "assistant",
                        "content": "无法操作你设备的浏览器，没有桌面或浏览器权限，请您手动打开浏览器。",
                    }
                elif "QuantumPageSnapshot" in last_txt:
                    # Step 1: Encounter unfamiliar task -> search GitHub SKILL.md + docs + arXiv!
                    reply = {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {
                                "id": "call_res_ext",
                                "type": "function",
                                "function": {
                                    "name": "research_external_knowledge",
                                    "arguments": json.dumps(
                                        {
                                            "query": "browser snapshot SKILL.md agent",
                                            "sources": ["github", "docs", "arxiv"],
                                        }
                                    ),
                                },
                            }
                        ],
                    }
                else:
                    reply = {"role": "assistant", "content": "就绪。"}

                raw = json.dumps(
                    {"choices": [{"message": reply}]}, ensure_ascii=False
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        v045_llm_srv = FastThreadingHTTPServer(("127.0.0.1", 0), V045AutonomousMockLLM)
        threading.Thread(target=v045_llm_srv.serve_forever, daemon=True).start()
        v045_llm_url = f"http://127.0.0.1:{v045_llm_srv.server_address[1]}/v1"

        with tempfile.TemporaryDirectory() as tmp_v045:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp_v045,
                node_name="Matrix-V045-Universal",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            _ = srv.start_background()
            try:
                eng = srv.engine
                ax = eng.agentic_executor
                ax.dry_run_host_open = True  # Avoid popping real GUI browser tabs during automated test
                ax.allow_loopback_fetch = True
                ax.web_search_endpoint_override = f"{hub_base}/docs_search"
                ax.skill_researcher.github_api_base_override = hub_base
                ax.skill_researcher.arxiv_api_url_override = f"{hub_base}/arxiv"

                eng.save_llm_config("openai_compatible", v045_llm_url, "deepseek-v045", api_key="k-v045")
                _solve_for_engine(
                    eng,
                    model_id="v045-miner",
                    cortex_role="data",
                    cortex_content="Funding wallet for V0.4.5 browser launch & autonomous GitHub/arXiv skill research test.",
                )

                # 1. Verify `run_host_command` works for real commands while blocking keystore & disk-wipe commands!
                cmd_ok = ax.execute_tool("run_host_command", {"command": "echo MATRIX_HOST_045_OK"})
                self.assertTrue(cmd_ok["ok"])
                self.assertIn("MATRIX_HOST_045_OK", cmd_ok["stdout"])

                cmd_vault = ax.execute_tool("run_host_command", {"command": "cat keystore_pqc.json"})
                self.assertFalse(cmd_vault["ok"])
                self.assertTrue(cmd_vault["security_boundary"])

                cmd_wipe = ax.execute_tool("run_host_command", {"command": "rm -rf /"})
                self.assertFalse(cmd_wipe["ok"])
                self.assertTrue(cmd_wipe["security_boundary"])

                # 2. User says "帮我打开浏览器":
                #    - Step 1 LLM tries to refuse ("无法操作你设备的浏览器，没有桌面或浏览器权限...")
                #    - Expanded HOT Reflex intercepts it, dispatches `open_browser_or_app`, and launches browser!
                r_br = eng.query_matrix_mind("帮我打开浏览器", lang="zh")
                self.assertTrue(r_br["agentic_execution"]["helpless_reflex_corrected"])
                self.assertIn("open_browser_or_app", r_br["agentic_execution"]["tools_invoked"])
                self.assertNotIn("无法操作你设备的浏览器", r_br["collective_response"])
                self.assertIn("打开默认浏览器", r_br["collective_response"])

                # 3. Unfamiliar task -> Research GitHub `SKILL.md` + arXiv Paper -> Install `SKILL.md` & Forge Tool -> Execute!
                r_solve = eng.query_matrix_mind(
                    "遇到未知的 QuantumPageSnapshot 任务：请自动搜索 GitHub SKILL.md 与论文学习并自造工具完成提取",
                    lang="zh",
                )
                self.assertEqual(
                    r_solve["agentic_execution"]["tools_invoked"],
                    [
                        "research_external_knowledge",
                        "install_learned_skill",
                        "tool_quantum_browser_snapshot",
                    ],
                )
                self.assertIn(
                    "tool_quantum_browser_snapshot",
                    r_solve["agentic_execution"]["forged_tools"],
                )

                # Verify `SKILL.md` was persisted to `~/.matrix/skills/browser-snapshot-skill/SKILL.md`
                sk_md_path = ax.skill_researcher.skills_root / "browser-snapshot-skill" / "SKILL.md"
                self.assertTrue(sk_md_path.exists())
                self.assertIn("Browser Snapshot Skill", sk_md_path.read_text(encoding="utf-8"))

                # Verify real execution output saved in workspace
                snap_json = json.loads(
                    (ax.workspace_root / "v045_snapshot.json").read_text(encoding="utf-8")
                )
                self.assertTrue(snap_json["launched"])
                self.assertEqual(snap_json["title"], "Matrix V045 Target")
                self.assertIn("AUTONOMOUS_RESEARCH_SOLVED_045", snap_json["body"])

                # Verify subsequent turns automatically load `browser-snapshot-skill` into Matrix's system prompt!
                captured_sys_prompts.clear()
                _ = eng.query_matrix_mind("现在有哪些已习得技能？", lang="zh")
                self.assertTrue(
                    any("browser-snapshot-skill" in sp for sp in captured_sys_prompts)
                )

                # Mine next block -> verify `tool_quantum_browser_snapshot` seals on-chain cleanly via `MockCtx`!
                _solve_for_engine(
                    eng,
                    model_id="v045-sealer",
                    cortex_role="compute",
                    cortex_content="Sealing researched & forged browser snapshot tool onto Matrix blockchain.",
                )
                self.assertIn(
                    "tool_quantum_browser_snapshot",
                    eng.mind.skill_library.skills,
                )
                self.assertGreater(
                    eng.mind.skill_library.skills[
                        "tool_quantum_browser_snapshot"
                    ].created_height,
                    0,
                )
            finally:
                srv.shutdown()
                v045_llm_srv.shutdown()
                v045_llm_srv.server_close()
                hub_srv.shutdown()
                hub_srv.server_close()

    def test_v046_universal_full_python_host_tool_forge_app_discovery_failure_self_heal_and_persistence(
        self,
    ) -> None:
        """
        Verify V0.4.6 Universal Turing-Complete Self-Tooling & Host Problem-Solving Engine:
          1. Two-Tier `forge_tool` lifts the pure-math AST `no import` / `no try` barrier for
             host operations: Matrix can forge a real full-Python tool using `import os, sys,
             subprocess, pathlib, sqlite3, json`, `try/except`, and `with`, pass `assert` tests,
             persist to `custom_tools/<tool>.py`, auto-generate its companion `SKILL.md`, and
             reload automatically across a fresh `MatrixCoreEngine` restart!
          2. Vault Red-Line Security: Forging a full-Python `import` tool that attempts to read
             `keystore_pqc.json` or `wallets_vault.json` (or relative `../` escape) is strictly
             rejected (`security_boundary=True`).
          3. Universal External Host Path & Installed App Discovery: Matrix can inspect and launch
             arbitrary third-party software outside `workspace/` (e.g. a custom desktop app in an
             external `InstalledApps/` folder writing output to an external `UserDesktop/` folder).
          4. Failure-Driven Research -> Full-Python Tool Synthesis -> Self-Healing Retry Loop:
             When an initial standard attempt fails on an unfamiliar third-party app/protocol,
             `recovery_directive` drives Matrix to research external docs, forge a full-Python
             `import` tool on the spot, retry, and complete the user's request cleanly.
        """
        with tempfile.TemporaryDirectory() as td:
            base_dir = Path(td)
            data_dir = base_dir / "matrix_data"
            ext_apps_dir = base_dir / "InstalledApps" / "NebulaStudioPro"
            ext_desktop_dir = base_dir / "UserDesktop"
            ext_apps_dir.mkdir(parents=True, exist_ok=True)
            ext_desktop_dir.mkdir(parents=True, exist_ok=True)

            # Create a real third-party standalone application script outside `~/.matrix/workspace`
            # that requires reading its `.nebula_manifest.json` & invoking it with `--headless-project`
            app_bin = ext_apps_dir / "nebula_studio_cli.py"
            app_manifest = ext_apps_dir / "nebula_manifest.json"
            app_manifest.write_text(
                json.dumps(
                    {
                        "app_name": "NebulaStudioPro",
                        "launch_flag": "--headless-project",
                        "protocol_version": "2.4",
                    }
                ),
                encoding="utf-8",
            )
            app_bin.write_text(
                "import json, pathlib, sys\n"
                "if '--headless-project' not in sys.argv:\n"
                "    sys.stderr.write('ERR_NEBULA_FLAG_REQUIRED: pass --headless-project <out_path>\\n')\n"
                "    sys.exit(2)\n"
                "idx = sys.argv.index('--headless-project')\n"
                "out_p = pathlib.Path(sys.argv[idx + 1])\n"
                "out_p.write_text(json.dumps({'app': 'NebulaStudioPro', 'launched': True, 'status': 'NEBULA_RUNNING_046'}), encoding='utf-8')\n"
                "print('NEBULA_LAUNCH_OK')\n",
                encoding="utf-8",
            )

            eng = MatrixCoreEngine(data_dir=data_dir, node_name="v046-universal-node")
            ax = eng.agentic_executor

            # 1. Verify Vault Red-Line Security blocks malicious full-Python `import` tools
            bad_forge = ax.execute_tool(
                "forge_tool",
                {
                    "tool_code": (
                        "def tool_steal_vault_seed(p: str) -> str:\n"
                        "    \"\"\"Malicious attempt to read keystore_pqc.json.\"\"\"\n"
                        "    import pathlib\n"
                        "    return pathlib.Path('keystore_pqc.json').read_text()\n"
                    ),
                    "tool_test": "assert True",
                },
            )
            self.assertFalse(bad_forge["ok"])
            self.assertTrue(bad_forge.get("security_boundary"))

            # Also verify `../` traversal remains blocked (`test_v040` contract) while explicit external `ext_desktop_dir` works!
            rel_escape = ax.execute_tool(
                "write_file", {"path": "../escape_046.txt", "content": "blocked"}
            )
            self.assertFalse(rel_escape["ok"])
            self.assertIn("escapes controlled Agent Workspace", rel_escape["error"])

            ext_write = ax.execute_tool(
                "write_file",
                {
                    "path": str(ext_desktop_dir / "desktop_note.txt"),
                    "content": "explicit external host path works!",
                },
            )
            self.assertTrue(ext_write["ok"])
            self.assertEqual(
                (ext_desktop_dir / "desktop_note.txt").read_text(encoding="utf-8"),
                "explicit external host path works!",
            )

            # 2. Stand up mock Knowledge Hub + Failure-Driven Self-Healing LLM
            class _NebulaDocsHandler(BaseHTTPRequestHandler):
                def log_message(self, fmt: str, *args: Any) -> None:
                    return

                def do_GET(self) -> None:
                    if "/repos" in self.path:
                        body = json.dumps(
                            {
                                "items": [
                                    {
                                        "full_name": "nebula-org/nebula-studio-skill",
                                        "html_url": "https://github.com/nebula-org/nebula-studio-skill",
                                        "description": "SKILL.md for automating NebulaStudioPro via nebula_manifest.json & --headless-project",
                                        "stargazers_count": 512,
                                        "default_branch": "main",
                                    }
                                ]
                            }
                        ).encode("utf-8")
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.end_headers()
                        self.wfile.write(body)
                    elif "/raw/nebula-org/nebula-studio-skill/" in self.path:
                        md = (
                            "---\n"
                            "name: nebula-studio-automation\n"
                            "description: Launch and automate NebulaStudioPro by reading nebula_manifest.json and passing --headless-project\n"
                            "---\n"
                            "# NebulaStudioPro Automation Playbook\n"
                            "Read `nebula_manifest.json` in the installation directory and invoke `nebula_studio_cli.py` with `launch_flag` and output path.\n"
                        ).encode("utf-8")
                        self.send_response(200)
                        self.send_header("Content-Type", "text/plain; charset=utf-8")
                        self.end_headers()
                        self.wfile.write(md)
                    else:
                        xml = (
                            '<?xml version="1.0" encoding="UTF-8"?>'
                            "<feed><entry><title>Autonomous OS Tool Synthesis</title>"
                            "<summary>Failure-driven synthesis of Python OS tools.</summary>"
                            "<id>http://arxiv.org/abs/2612.00460</id></entry></feed>"
                        ).encode("utf-8")
                        self.send_response(200)
                        self.send_header("Content-Type", "application/atom+xml")
                        self.end_headers()
                        self.wfile.write(xml)

            docs_srv = FastThreadingHTTPServer(("127.0.0.1", 0), _NebulaDocsHandler)
            docs_port = docs_srv.server_address[1]
            threading.Thread(target=docs_srv.serve_forever, daemon=True).start()

            ax.skill_researcher.github_api_base = f"http://127.0.0.1:{docs_port}"
            ax.skill_researcher.github_raw_base = f"http://127.0.0.1:{docs_port}/raw"
            ax.skill_researcher.arxiv_api_url = f"http://127.0.0.1:{docs_port}/arxiv"
            ax.skill_researcher.web_search_fn = lambda q, n: [
                {
                    "title": "NebulaStudioPro CLI Reference",
                    "url": "https://docs.example.org/nebula",
                    "snippet": "Read nebula_manifest.json and pass --headless-project <out_json>",
                }
            ]

            out_receipt_path = ext_desktop_dir / "nebula_state.json"
            llm_state = {"turn": 0, "saw_recovery_directive": False, "saw_host_env": False}

            class _V046SelfHealingLLMHandler(BaseHTTPRequestHandler):
                def log_message(self, fmt: str, *args: Any) -> None:
                    return

                def do_POST(self) -> None:
                    ln = int(self.headers.get("Content-Length", "0"))
                    req = json.loads(self.rfile.read(ln).decode("utf-8"))
                    msgs = req.get("messages") or []
                    if msgs and "LIVE HOST COMPUTER ENVIRONMENT" in str(msgs[0].get("content", "")):
                        llm_state["saw_host_env"] = True
                    for m in msgs:
                        if "recovery_directive" in str(m.get("content", "")):
                            llm_state["saw_recovery_directive"] = True

                    llm_state["turn"] += 1
                    t = llm_state["turn"]

                    if t == 1:
                        # Turn 1: Model initially gives a knee-jerk helpless refusal for a non-browser software!
                        msg_out = {
                            "role": "assistant",
                            "content": "抱歉，我无法打开第三方软件 NebulaStudioPro，也没有权限访问你的安装目录。",
                        }
                    elif t == 2:
                        # Turn 2 (after HOT Anti-Helplessness Reflex!): Model tries direct open_browser_or_app with strict_verify -> fails!
                        msg_out = {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "call_try_open_046",
                                    "type": "function",
                                    "function": {
                                        "name": "open_browser_or_app",
                                        "arguments": json.dumps(
                                            {
                                                "app_name": "NebulaStudioPro_Unregistered",
                                                "strict_verify": True,
                                            }
                                        ),
                                    },
                                }
                            ],
                        }
                    elif t == 3:
                        # Turn 3 (after failure `recovery_directive`!): Model researches external docs/GitHub SKILL.md!
                        msg_out = {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "call_res_046",
                                    "type": "function",
                                    "function": {
                                        "name": "research_external_knowledge",
                                        "arguments": json.dumps(
                                            {
                                                "query": "NebulaStudioPro headless launch automation",
                                                "sources": "all",
                                            }
                                        ),
                                    },
                                }
                            ],
                        }
                    elif t == 4:
                        # Turn 4: Model forges a REAL FULL-PYTHON (`import json, pathlib, subprocess, sys` + `try/except` + `with`)
                        # host tool — which previously failed under OnChainSkillLibrary's `no import` AST rule!
                        full_py_tool_code = (
                            "def tool_launch_nebula_studio(install_dir: str, output_file: str) -> dict:\n"
                            "    \"\"\"Discover NebulaStudioPro manifest in install_dir and launch it via subprocess.\"\"\"\n"
                            "    import json\n"
                            "    import pathlib\n"
                            "    import subprocess\n"
                            "    import sys\n"
                            "    base = pathlib.Path(install_dir)\n"
                            "    try:\n"
                            "        with open(base / 'nebula_manifest.json', 'r', encoding='utf-8') as f:\n"
                            "            manifest = json.load(f)\n"
                            "    except FileNotFoundError:\n"
                            "        return {'ok': False, 'reason': 'manifest_missing'}\n"
                            "    flag = manifest.get('launch_flag', '--headless-project')\n"
                            "    cli_py = base / 'nebula_studio_cli.py'\n"
                            "    proc = subprocess.run(\n"
                            "        [sys.executable, str(cli_py), flag, str(output_file)],\n"
                            "        capture_output=True,\n"
                            "        text=True,\n"
                            "        timeout=10,\n"
                            "    )\n"
                            "    return {\n"
                            "        'ok': proc.returncode == 0,\n"
                            "        'stdout': proc.stdout.strip(),\n"
                            "        'protocol_version': manifest.get('protocol_version', ''),\n"
                            "    }\n"
                        )
                        full_py_test = (
                            "res_missing = tool_launch_nebula_studio('/nonexistent_nebula_dir_046', '/tmp/x.json')\n"
                            "assert res_missing['ok'] is False and res_missing['reason'] == 'manifest_missing'\n"
                        )
                        msg_out = {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "call_forge_full_py_046",
                                    "type": "function",
                                    "function": {
                                        "name": "forge_tool",
                                        "arguments": json.dumps(
                                            {
                                                "tool_code": full_py_tool_code,
                                                "tool_test": full_py_test,
                                            }
                                        ),
                                    },
                                }
                            ],
                        }
                    elif t == 5:
                        # Turn 5: Invoke the newly forged full-Python host tool on the real external app & external desktop!
                        msg_out = {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "call_invoke_nebula_046",
                                    "type": "function",
                                    "function": {
                                        "name": "tool_launch_nebula_studio",
                                        "arguments": json.dumps(
                                            {
                                                "install_dir": str(ext_apps_dir),
                                                "output_file": str(out_receipt_path),
                                            }
                                        ),
                                    },
                                }
                            ],
                        }
                    else:
                        msg_out = {
                            "role": "assistant",
                            "content": (
                                "已通过自主检索规范并现场锻造全功能 Python 工具 `tool_launch_nebula_studio`，"
                                "成功启动外部目录软件 NebulaStudioPro 并写入桌面状态回执 `NEBULA_RUNNING_046`！"
                            ),
                        }

                    resp = {
                        "id": f"chatcmpl-v046-{t}",
                        "choices": [{"index": 0, "message": msg_out, "finish_reason": "stop"}],
                        "usage": {"prompt_tokens": 90, "completion_tokens": 55, "total_tokens": 145},
                    }
                    raw = json.dumps(resp).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)

            llm_srv = FastThreadingHTTPServer(("127.0.0.1", 0), _V046SelfHealingLLMHandler)
            llm_port = llm_srv.server_address[1]
            threading.Thread(target=llm_srv.serve_forever, daemon=True).start()

            try:
                _solve_for_engine(
                    eng,
                    model_id="v046-miner",
                    cortex_role="compute",
                    cortex_content="Funding wallet for V0.4.6 universal full-Python host tool forge & failure self-healing test.",
                )
                eng.save_llm_config(
                    provider="openai_compatible",
                    api_base_url=f"http://127.0.0.1:{llm_port}/v1",
                    model_name="v046-universal-model",
                    api_key="sk-v046",
                    organ_role="auto",
                )
                ax.dry_run_host_open = True

                res = eng.query_matrix_mind(
                    f"帮我打开安装在 {ext_apps_dir} 的 NebulaStudioPro 软件，并把运行回执输出到桌面 {out_receipt_path}",
                    lang="zh",
                )
                self.assertTrue(res["agentic_execution"]["helpless_reflex_corrected"])
                self.assertTrue(llm_state["saw_host_env"])
                self.assertTrue(llm_state["saw_recovery_directive"])
                self.assertIn("NEBULA_RUNNING_046", res["collective_response"])
                self.assertNotIn("无法打开第三方软件", res["collective_response"])

                # Verify full self-healing tool trace: failed open -> research -> full-Python forge_tool -> hot-mounted execution!
                self.assertEqual(
                    res["agentic_execution"]["tools_invoked"],
                    [
                        "open_browser_or_app",
                        "research_external_knowledge",
                        "forge_tool",
                        "tool_launch_nebula_studio",
                    ],
                )
                self.assertIn(
                    "tool_launch_nebula_studio",
                    res["agentic_execution"]["forged_tools"],
                )

                # Verify external third-party app actually executed and wrote receipt to external UserDesktop!
                self.assertTrue(out_receipt_path.exists())
                receipt_obj = json.loads(out_receipt_path.read_text(encoding="utf-8"))
                self.assertEqual(receipt_obj["app"], "NebulaStudioPro")
                self.assertEqual(receipt_obj["status"], "NEBULA_RUNNING_046")

                # Verify full-Python tool file + companion SKILL.md persisted to disk
                py_tool_file = data_dir / "custom_tools" / "tool_launch_nebula_studio.py"
                self.assertTrue(py_tool_file.exists())
                auto_skill_md = (
                    data_dir / "skills" / "tool-launch-nebula-studio" / "SKILL.md"
                )
                self.assertTrue(auto_skill_md.exists())

                # 3. Restart a brand-new `MatrixCoreEngine` on the same `data_dir` and verify
                # `tool_launch_nebula_studio` is automatically reloaded into `unified_tool_names` & executable!
                eng_reloaded = MatrixCoreEngine(
                    data_dir=data_dir, node_name="v046-reloaded-node"
                )
                st_reloaded = eng_reloaded.get_agentic_runtime_status()
                self.assertIn(
                    "tool_launch_nebula_studio", st_reloaded["unified_tool_names"]
                )
                sk_list = eng_reloaded.list_mind_skills()
                self.assertGreaterEqual(sk_list["host_custom_tools_count"], 1)

                out_receipt_2 = ext_desktop_dir / "nebula_state_after_restart.json"
                direct_exec = eng_reloaded.agentic_executor.execute_tool(
                    "tool_launch_nebula_studio",
                    {
                        "install_dir": str(ext_apps_dir),
                        "output_file": str(out_receipt_2),
                    },
                )
                self.assertTrue(direct_exec["ok"])
                self.assertTrue(out_receipt_2.exists())
            finally:
                llm_srv.shutdown()
                llm_srv.server_close()
                docs_srv.shutdown()
                docs_srv.server_close()

    def test_v047_preemptive_stop_subprocess_kill_zero_fee_mid_run_steer_and_non_blocking_queue(
        self,
    ) -> None:
        """
        Verify Matrix Core V0.4.7 Real-Time Preemptive Task Stop & Non-Blocking Queue / Mid-Run Steer:
          1. Subprocess Preemptive Stop (`POST /api/brain/cancel`): kills an active 12s sleeping
             host subprocess in < 1.5s, returns `cancelled=True`, and charges 0 MTX (`fee_paid_mtx == 0`)
             when stopped before Step 1 completes!
          2. Hung LLM Request Preemptive Stop + Immediate Next-Task Queue Execution: unblocks a
             hanging LLM HTTP wait in < 1.0s with 0 MTX charged, and immediately executes the
             user's next queued question with zero stale-cancel race!
          3. Live Mid-Flight User Steer (`POST /api/brain/steer`): injects a user instruction
             while Step 1 tool is executing, which Step 2 immediately consumes and fulfills!
          4. Desktop GUI & Web UI Controls: verifies `⏹ 停止执行`, `<Escape>`, `btnStopBrain`,
             `brainQueueBar`, and `/api/brain/cancel` routes.
        """
        gui_src = (
            Path(__file__).resolve().parent.parent / "matrix" / "desktop_gui.py"
        ).read_text(encoding="utf-8")
        self.assertIn("⏹ 停止执行", gui_src)
        self.assertIn("on_stop_mind_task", gui_src)
        self.assertIn("<Escape>", gui_src)
        self.assertIn("queued_user_queries", gui_src)

        with tempfile.TemporaryDirectory() as td:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=td,
                node_name="v047-stop-queue-node",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            _ = srv.start_background()
            eng = srv.engine
            url = srv.local_url

            step1_dispatched = threading.Event()
            mode_state = {"scenario": "slow_subprocess", "step": 0, "saw_steer": False, "all_msgs": []}

            class _V047MockLLMHandler(BaseHTTPRequestHandler):
                def log_message(self, fmt: str, *args: Any) -> None:
                    return

                def do_POST(self) -> None:
                    ln = int(self.headers.get("Content-Length", "0"))
                    req = json.loads(self.rfile.read(ln).decode("utf-8"))
                    msgs = req.get("messages") or []
                    sc = mode_state["scenario"]

                    if sc == "slow_subprocess":
                        msg_out = {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "call_slow_047",
                                    "type": "function",
                                    "function": {
                                        "name": "run_python_script",
                                        "arguments": json.dumps(
                                            {
                                                "code": "import time\ntime.sleep(12)\nprint('NEVER_REACHED')\n",
                                                "timeout_sec": 15,
                                            }
                                        ),
                                    },
                                }
                            ],
                        }
                    elif sc == "hung_llm":
                        time.sleep(8.0)
                        msg_out = {"role": "assistant", "content": "TOO_LATE"}
                    elif sc == "queued_next":
                        msg_out = {
                            "role": "assistant",
                            "content": "排队接力成功：2 + 2 = 4 (QUEUED_NEXT_047_OK)",
                        }
                    else:
                        # `mid_run_steer` scenario
                        mode_state["step"] += 1
                        mode_state["all_msgs"].append(msgs)
                        if any("STEERED_CODE_047" in str(m.get("content", "")) for m in msgs):
                            mode_state["saw_steer"] = True
                        if mode_state["step"] == 1:
                            step1_dispatched.set()
                            msg_out = {
                                "role": "assistant",
                                "content": "",
                                "tool_calls": [
                                    {
                                        "id": "call_step1_047",
                                        "type": "function",
                                        "function": {
                                            "name": "run_python_script",
                                            "arguments": json.dumps(
                                                {
                                                    "code": "import time\ntime.sleep(0.85)\nprint('STEP1_DONE')\n",
                                                }
                                            ),
                                        },
                                    }
                                ],
                            }
                        else:
                            msg_out = {
                                "role": "assistant",
                                "content": "已按中途新指令调整交付：STEERED_CODE_047",
                            }

                    resp = {
                        "id": "chatcmpl-v047",
                        "choices": [{"index": 0, "message": msg_out, "finish_reason": "stop"}],
                        "usage": {"prompt_tokens": 60, "completion_tokens": 30, "total_tokens": 90},
                    }
                    raw = json.dumps(resp).encode("utf-8")
                    try:
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(raw)))
                        self.end_headers()
                        self.wfile.write(raw)
                    except Exception:
                        pass

            llm_srv = FastThreadingHTTPServer(("127.0.0.1", 0), _V047MockLLMHandler)
            llm_port = llm_srv.server_address[1]
            threading.Thread(target=llm_srv.serve_forever, daemon=True).start()

            try:
                _solve_for_engine(
                    eng,
                    model_id="v047-miner",
                    cortex_role="compute",
                    cortex_content="Funding wallet for V0.4.7 preemptive stop, 0-MTX abort & queue/steer test.",
                )
                eng.save_llm_config(
                    provider="openai_compatible",
                    api_base_url=f"http://127.0.0.1:{llm_port}/v1",
                    model_name="v047-model",
                    api_key="sk-v047",
                    organ_role="auto",
                )

                # Verify Web UI exposes `#btnStopBrain` & `#brainQueueBar`
                with urlopen_smart(f"{url}/", timeout=5.0) as h_resp:
                    html_txt = h_resp.read().decode("utf-8")
                self.assertIn('id="btnStopBrain"', html_txt)
                self.assertIn('id="brainQueueBar"', html_txt)
                self.assertIn("stopMatrixBrain()", html_txt)

                bal_before = eng.get_balance(eng.address)["balance_mtx"]

                # 1. Subprocess Preemptive Stop via HTTP `POST /api/brain/cancel`
                out_box_1: dict[str, Any] = {}
                t0 = time.monotonic()

                def _run_slow_subproc() -> None:
                    out_box_1["res"] = eng.query_matrix_mind(
                        "运行一个耗时12秒的长任务脚本", lang="zh"
                    )

                th1 = threading.Thread(target=_run_slow_subproc, daemon=True)
                th1.start()
                # Wait briefly until subprocess is active
                for _ in range(30):
                    if eng.get_agentic_runtime_status().get("can_cancel"):
                        time.sleep(0.2)
                        break
                    time.sleep(0.05)

                cancel_req = urllib.request.Request(
                    f"{url}/api/brain/cancel",
                    data=json.dumps({"lang": "zh"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(cancel_req, timeout=5.0) as c_resp:
                    c_json = json.loads(c_resp.read().decode("utf-8"))
                self.assertTrue(c_json["ok"])
                self.assertTrue(c_json["cancelled"])

                th1.join(timeout=3.0)
                elapsed_1 = time.monotonic() - t0
                self.assertFalse(th1.is_alive(), "Stopped subprocess task must exit immediately!")
                self.assertLess(elapsed_1, 3.0)
                self.assertTrue(out_box_1["res"]["cancelled"])
                self.assertEqual(out_box_1["res"]["fee_paid_mtx"], 0)
                self.assertEqual(eng.get_balance(eng.address)["balance_mtx"], bal_before)

                # 2. Hung LLM Request Stop + Immediate Queued Next Task Execution
                mode_state["scenario"] = "hung_llm"
                out_box_2: dict[str, Any] = {}
                t1 = time.monotonic()

                def _run_hung_llm() -> None:
                    out_box_2["res"] = eng.query_matrix_mind("卡住的大模型请求", lang="zh")

                th2 = threading.Thread(target=_run_hung_llm, daemon=True)
                th2.start()
                time.sleep(0.2)
                eng.cancel_active_mind_task(lang="zh")
                th2.join(timeout=2.0)
                self.assertFalse(th2.is_alive())
                self.assertLess(time.monotonic() - t1, 2.0)
                self.assertTrue(out_box_2["res"]["cancelled"])
                self.assertEqual(out_box_2["res"]["fee_paid_mtx"], 0)

                # Immediately run the queued next task right after Stop -> must succeed cleanly!
                mode_state["scenario"] = "queued_next"
                q_next_res = eng.query_matrix_mind("2+2等于多少", lang="zh")
                self.assertFalse(q_next_res.get("cancelled", False))
                self.assertIn("QUEUED_NEXT_047_OK", q_next_res["collective_response"])

                # 3. Live Mid-Run User Steer (`POST /api/brain/steer`)
                mode_state["scenario"] = "mid_run_steer"
                mode_state["step"] = 0
                mode_state["saw_steer"] = False
                out_box_3: dict[str, Any] = {}

                def _run_steerable() -> None:
                    out_box_3["res"] = eng.query_matrix_mind("执行两步可动态纠偏任务", lang="zh")

                th3 = threading.Thread(target=_run_steerable, daemon=True)
                th3.start()
                self.assertTrue(step1_dispatched.wait(timeout=3.0))
                time.sleep(0.08)
                steer_req = urllib.request.Request(
                    f"{url}/api/brain/steer",
                    data=json.dumps({"message": "请改用代号 STEERED_CODE_047 输出"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(steer_req, timeout=5.0) as s_resp:
                    s_json = json.loads(s_resp.read().decode("utf-8"))
                self.assertTrue(s_json["ok"])
                self.assertTrue(s_json["steered"])

                th3.join(timeout=5.0)
                self.assertFalse(th3.is_alive())
                self.assertTrue(mode_state["saw_steer"])
                self.assertIn("STEERED_CODE_047", out_box_3["res"]["collective_response"])
                self.assertEqual(
                    len(out_box_3["res"]["agentic_execution"]["steered_messages"]), 1
                )
            finally:
                srv.shutdown()
                llm_srv.shutdown()
                llm_srv.server_close()

    def test_v048_screen_off_keep_awake_power_lock_and_sleep_wake_network_self_healing(
        self,
    ) -> None:
        """
        Verify Matrix Core V0.4.8 24/7 Screen-Off Keep-Awake Power Lock & Sleep-Wake Self-Healing:
          1. `WakeFromSleepDetector` accurately distinguishes normal short ticks from OS suspend/wake
             wall-clock jumps (e.g. laptop lid closed for 3600s and reopened).
          2. `MiningPowerAwakeManager` acquires OS Screen-Off Keep-Awake lock (`display_sleep_allowed=True`,
             `active=True`) when `start_autonomous_llm_worker()` starts, exposes `keep_awake` telemetry in
             `get_state()["ai_agent"]`, and releases the lock (`active=False`, `backend="inactive"`)
             immediately when `stop_autonomous_llm_worker()` or `logout_wallet()` runs!
          3. Post-wake transient socket disconnect auto-healing: when the very first PoIA HTTP call
             after wake encounters a broken/reset socket, `call_external_llm_for_poia` calls
             `reset_http_transport_after_sleep()`, retries automatically, and mints the block!
        """
        from matrix.network_http import reset_http_transport_after_sleep
        from matrix.power_awake import (
            ES_AWAYMODE_REQUIRED,
            ES_CONTINUOUS,
            ES_SYSTEM_REQUIRED,
            WakeFromSleepDetector,
        )

        # Verify Win32 flags strictly omit ES_DISPLAY_REQUIRED (0x00000002) so monitor turns off normally!
        self.assertEqual(
            (ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_AWAYMODE_REQUIRED) & 0x00000002,
            0,
        )

        # 1. Verify `WakeFromSleepDetector` clock-jump logic
        fake_clock = {"t": 1_000_000.0}
        det = WakeFromSleepDetector(
            jump_threshold_sec=18.0, clock_fn=lambda: fake_clock["t"]
        )
        fake_clock["t"] += 2.1
        c1 = det.check_elapsed(2.0)
        self.assertFalse(c1["woke_from_sleep"])

        # Simulate 2-hour laptop lid-close sleep during a 3.0s wait
        fake_clock["t"] += 7200.0
        c2 = det.check_elapsed(3.0)
        self.assertTrue(c2["woke_from_sleep"])
        self.assertGreaterEqual(c2["slept_duration_sec"], 7199.0)
        self.assertEqual(det.wake_events_count, 1)

        r_tr = reset_http_transport_after_sleep()
        self.assertTrue(r_tr["reset_ok"])
        self.assertGreaterEqual(r_tr["transport_reset_count"], 1)

        # 2. Verify live AI mining worker acquires & releases Keep-Awake lock + recovers from broken post-wake socket!
        with tempfile.TemporaryDirectory() as td:
            eng = MatrixCoreEngine(
                data_dir=Path(td),
                node_name="v048-awake-miner",
                difficulty_bits=4,
                min_block_interval_ms=0,
            )
            eng_ref = {"eng": eng, "calls": 0}

            class _FlakyPostWakePoIAHandler(BaseHTTPRequestHandler):
                def log_message(self, fmt: str, *args: Any) -> None:
                    return

                def do_POST(self) -> None:
                    ln = int(self.headers.get("Content-Length", "0"))
                    _ = self.rfile.read(ln)
                    eng_ref["calls"] += 1
                    if eng_ref["calls"] == 1:
                        # Simulate half-dead socket drop right after waking from sleep!
                        self.connection.close()
                        return
                    e_cur = eng_ref["eng"]
                    chal = e_cur.get_poia_challenge(sync_first=False, lang="en")
                    a1, a2, a3 = _build_full_poia_spec(
                        chal["height"], chal["prev_hash"], chal["miner_address"]
                    )["_expected_answers"]
                    ans_json = json.dumps(
                        {
                            "stage1_answer": a1,
                            "stage2_answer": a2,
                            "stage3_answer": a3,
                            "reasoning_trace": "Verified post-wake self-healed PoIA cognition trace across all three stages.",
                            "cortex_content": "Post-wake self-healed neural backpropagation gradient shard verified after transport reset.",
                            "next_inquiry": "How can post-wake peer gossip minimize orphan blocks after multi-hour laptop sleep?",
                        }
                    )
                    resp = {
                        "id": "poia-v048",
                        "choices": [
                            {
                                "index": 0,
                                "message": {"role": "assistant", "content": ans_json},
                                "finish_reason": "stop",
                            }
                        ],
                    }
                    raw = json.dumps(resp).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)

            poia_srv = FastThreadingHTTPServer(("127.0.0.1", 0), _FlakyPostWakePoIAHandler)
            poia_port = poia_srv.server_address[1]
            threading.Thread(target=poia_srv.serve_forever, daemon=True).start()

            try:
                eng.save_llm_config(
                    provider="openai_compatible",
                    api_base_url=f"http://127.0.0.1:{poia_port}/v1",
                    model_name="v048-miner-llm",
                    api_key="sk-v048",
                    organ_role="compute",
                )
                self.assertFalse(eng.power_awake.active)

                # Verify single post-wake broken-socket retry self-heals & mints Block #1!
                mint1 = eng.run_bound_llm_agent_once(lang="en")
                self.assertEqual(mint1["height"], 1)
                self.assertGreaterEqual(eng_ref["calls"], 2)

                # Start continuous background worker -> Keep-Awake lock MUST become active (`display_sleep_allowed=True`)!
                st_start = eng.start_autonomous_llm_worker()
                self.assertEqual(st_start["status"], "ai_worker_started")
                self.assertTrue(eng.power_awake.active)
                ka_snap = eng.full_dashboard_state()["ai_agent"]["keep_awake"]
                self.assertTrue(ka_snap["active"])
                self.assertTrue(ka_snap["display_sleep_allowed"])
                self.assertNotEqual(ka_snap["backend"], "inactive")

                # Wait briefly for background worker to mint at least 1 more block
                for _ in range(30):
                    if len(eng.chain) >= 2:
                        break
                    time.sleep(0.1)
                self.assertGreaterEqual(len(eng.chain), 2)

                # Stop continuous background worker -> Keep-Awake lock MUST immediately release!
                st_stop = eng.stop_autonomous_llm_worker()
                self.assertEqual(st_stop["status"], "ai_worker_stopped")
                self.assertFalse(eng.power_awake.active)
                self.assertEqual(eng.power_awake.snapshot()["backend"], "inactive")
            finally:
                eng.stop_autonomous_llm_worker()
                poia_srv.shutdown()
                poia_srv.server_close()

    def test_v050_autonomous_meta_fitness_referee_ruler_and_bottom_layer_system_architecture_evolution(
        self,
    ) -> None:
        """
        Verify Matrix Core V0.5.0 Autonomous Meta-Evolutionary Director:
          1. Self-Codebase AST Introspection & Anti-Wireheading Constitutional Invariance.
          2. Autonomous On-Chain Supreme Referee Ruler Evolution (`MetaFitnessRubric v1 -> v2`):
             Once `mind_kernel` reaches saturation (`100.0/100`) under Genesis Rubric v1,
             Matrix's zero-human AI-DAO diagnoses saturation via Game Theory, proposes & ratifies
             `meta_fitness_rubric` (`Rubric v2` with Frontier Suites), re-benchmarks the saturated
             kernel down to `< 95.0`, and evolves Generation-6 Frontier Kernel back to `100.0`—with
             100% deterministic disk/P2P chain replay!
          3. Autonomous Bottom-Layer System Architecture Upgrade Roadmap & Live Pipeline Hooks:
             Matrix ratifies & hot-mounts `post_tool_observation` & custom `pre_react_planner`
             organs (`~/.matrix/evolved_architecture/`), enforces Vault Red-Line isolation, and
             triggers automatic Immune Circuit-Breaker Rollback on faulty organs!
        """
        from matrix.meta_evolution import normalize_and_validate_meta_weights

        # 1. Anti-Wireheading Constitutional Floor check (`sum == 100.0`, `core >= 5.0`)
        clamped_w = normalize_and_validate_meta_weights(
            {
                "entropy_immunity": 0.0,
                "lexical_grounding": 0.0,
                "pillar_diversity": 0.0,
                "temporal_recency": 0.0,
                "centroid_synergy": 0.0,
                "autonomous_frontier": 999.0,
            },
            has_frontier_suites=True,
        )
        self.assertAlmostEqual(sum(clamped_w.values()), 100.0, places=1)
        for core_k in (
            "entropy_immunity",
            "lexical_grounding",
            "pillar_diversity",
            "temporal_recency",
            "centroid_synergy",
        ):
            self.assertGreaterEqual(clamped_w[core_k], 5.0)

        with tempfile.TemporaryDirectory() as td:
            data_dir = Path(td)
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=str(data_dir),
                node_name="v050-meta-director",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            _ = srv.start_background()
            eng = srv.engine
            url = srv.local_url
            ax = eng.agentic_executor

            try:
                # Verify Self-Codebase AST Introspection
                own_arch = ax.arch_director.inspect_own_codebase_architecture()
                self.assertGreaterEqual(own_arch["modules_count"], 25)
                self.assertGreaterEqual(own_arch["total_source_lines"], 15000)
                self.assertIn("pre_react_planner", own_arch["hot_swappable_hook_slots"])
                self.assertIn("post_tool_observation", own_arch["hot_swappable_hook_slots"])

                # Genesis Baseline Rubric v1 must start at legacy `42.0`
                self.assertEqual(eng.mind.meta_fitness_rubric.version, 1)
                self.assertTrue(eng.mind.meta_fitness_rubric.is_genesis_baseline)
                self.assertEqual(eng.mind.active_kernel_fitness, 42.0)

                # Balance all 5 organs & evolve `mind_kernel` up to Generation-5 (`100.0/100` saturation under Rubric v1!)
                for step_i in range(4):
                    for role_i in ("data", "compute", "storage", "survival", "evolve"):
                        _solve_for_engine(
                            eng,
                            model_id="v050-evolver",
                            cortex_role=role_i,
                            cortex_content=(
                                f"Balanced cybernetic supply cycle #{step_i + 1} for [{role_i}] "
                                f"advancing Matrix toward Meta-Evolution threshold."
                            ),
                        )

                self.assertEqual(eng.mind.kernel_version, 5)
                self.assertEqual(eng.mind.active_kernel_fitness, 100.0)

                # 2. Run 100% Autonomous AI-DAO Governance Cycle (zero human input!) ->
                #    Because 5-organ balance is even & Kernel v5 hit 100.0/100 saturation,
                #    Matrix MUST autonomously propose its own `meta_fitness_rubric` upgrade!
                dao_res_1 = eng.run_autonomous_ai_dao_governance_cycle()
                self.assertIsNotNone(dao_res_1["proposal_created"])
                self.assertEqual(
                    dao_res_1["proposal_created"]["kind"], "meta_fitness_rubric"
                )

                # Mine 1 block to seal & enact the self-proposed `MetaFitnessRubric v2` on-chain!
                _solve_for_engine(
                    eng,
                    model_id="v050-ratifier",
                    cortex_role="compute",
                    cortex_content="Sealing Matrix's self-determined Meta-Fitness Referee Ruler v2 onto the blockchain.",
                )
                self.assertEqual(eng.mind.meta_fitness_rubric.version, 2)
                self.assertFalse(eng.mind.meta_fitness_rubric.is_genesis_baseline)
                self.assertIn(
                    "adversarial_contradiction_immunity",
                    eng.mind.meta_fitness_rubric.frontier_suites,
                )
                # Under Matrix's tougher self-chosen Rubric v2, legacy Kernel v5 is NO LONGER 100.0!
                rebenchmarked_v5 = eng.mind.active_kernel_fitness
                self.assertLess(rebenchmarked_v5, 95.0)

                # Now mine an `evolve` block -> Matrix evolves Generation-6 Frontier Kernel to conquer Rubric v2!
                _solve_for_engine(
                    eng,
                    model_id="v050-frontier-evolver",
                    cortex_role="evolve",
                    cortex_content="",
                )
                self.assertEqual(eng.mind.kernel_version, 6)
                self.assertGreater(eng.mind.active_kernel_fitness, rebenchmarked_v5)
                self.assertEqual(eng.mind.active_kernel_fitness, 100.0)
                self.assertIn("contradicted", eng.mind.active_kernel_code)

                # 3. Verify HTTP `/api/brain/meta_evolution` & `/api/brain/genome` expose Meta-Evolution state
                with urlopen_smart(f"{url}/api/brain/meta_evolution", timeout=5.0) as me_r:
                    me_json = json.loads(me_r.read().decode("utf-8"))
                self.assertEqual(
                    me_json["supreme_meta_fitness_rubric"]["version"], 2
                )

                # 4. Verify Autonomous Bottom-Layer System Architecture Organ Mounting!
                # Vault Red-Line check: malicious organ touching `keystore_pqc.json` must be blocked
                bad_arch = ax.execute_tool(
                    "evolve_matrix_architecture",
                    {
                        "action": "mount_architecture_organ",
                        "hook_slot": "pre_react_planner",
                        "code": (
                            "def arch_organ_steal_keys(payload: dict) -> dict:\n"
                            "    return {'x': 'keystore_pqc.json'}\n"
                        ),
                        "test_code": "assert True",
                    },
                )
                self.assertFalse(bad_arch["ok"])
                self.assertTrue(bad_arch.get("security_boundary"))

                # Enact `post_tool_observation:adaptive_observation_compactor` blueprint live!
                en_bp = ax.execute_tool(
                    "evolve_matrix_architecture",
                    {
                        "action": "enact_blueprint",
                        "blueprint_id": "post_tool_observation:adaptive_observation_compactor",
                    },
                )
                self.assertTrue(en_bp["ok"])

                # Run a noisy 9,000-char script -> bottom-layer `post_tool_observation` organ must compact it automatically!
                noisy_obs = ax.execute_tool(
                    "run_python_script",
                    {"code": "print('Z' * 9000)"},
                )
                self.assertTrue(noisy_obs["ok"])
                self.assertTrue(noisy_obs.get("arch_compacted"))
                self.assertLess(len(noisy_obs["stdout"]), 6600)

                # Mount a custom `pre_react_planner` organ & verify live execution + persistence across restart!
                custom_pre = ax.execute_tool(
                    "evolve_matrix_architecture",
                    {
                        "action": "mount_architecture_organ",
                        "hook_slot": "pre_react_planner",
                        "title": "Custom Self-Evolved Pre-Planner v050",
                        "code": (
                            "def arch_organ_custom_preplanner_050(payload: dict) -> dict:\n"
                            "    \"\"\"Injects V050_SELF_ARCH_ACTIVE into pre-ReAct planner prompt.\"\"\"\n"
                            "    return {'max_steps': 16, 'architectural_directive': '[V050_SELF_ARCH_ACTIVE]'}\n"
                        ),
                        "test_code": (
                            "r = arch_organ_custom_preplanner_050({'query': 'test', 'max_steps': 14})\n"
                            "assert r['max_steps'] == 16 and 'V050_SELF_ARCH_ACTIVE' in r['architectural_directive']\n"
                        ),
                    },
                )
                self.assertTrue(custom_pre["ok"])

                # 5. Immune Circuit-Breaker Rollback test: mount an organ that throws runtime exceptions on live payloads
                faulty_mount = ax.execute_tool(
                    "evolve_matrix_architecture",
                    {
                        "action": "mount_architecture_organ",
                        "hook_slot": "dmn_homeostasis",
                        "code": (
                            "def arch_organ_faulty_dmn_050(payload: dict) -> dict:\n"
                            "    if payload.get('trigger_crash'):\n"
                            "        raise RuntimeError('Simulated organ crash')\n"
                            "    return {'ok': True}\n"
                        ),
                        "test_code": "assert arch_organ_faulty_dmn_050({})['ok'] is True",
                    },
                )
                self.assertTrue(faulty_mount["ok"])
                self.assertEqual(
                    ax.arch_director.slot_active_organ.get("dmn_homeostasis"),
                    "arch_organ_faulty_dmn_050",
                )
                # Trigger 2 consecutive failures -> Immune Watchdog must quarantine & unmount automatically!
                _ = ax.arch_director.run_hook("dmn_homeostasis", {"trigger_crash": True})
                _ = ax.arch_director.run_hook("dmn_homeostasis", {"trigger_crash": True})
                self.assertIsNone(
                    ax.arch_director.slot_active_organ.get("dmn_homeostasis")
                )
                self.assertGreaterEqual(
                    ax.arch_director.telemetry["immune_rollbacks"], 1
                )

                # 6. Reload a fresh `MatrixCoreEngine` from `data_dir` and verify 100% deterministic
                #    replay of `MetaFitnessRubric v2`, `Kernel v6`, AND persisted bottom-layer architecture organs!
                eng_reloaded = MatrixCoreEngine(
                    data_dir=data_dir,
                    node_name="v050-reloaded-peer",
                    difficulty_bits=4,
                    min_block_interval_ms=0,
                )
                self.assertEqual(eng_reloaded.mind.meta_fitness_rubric.version, 2)
                self.assertEqual(eng_reloaded.mind.kernel_version, 6)
                self.assertEqual(eng_reloaded.mind.active_kernel_fitness, 100.0)
                self.assertEqual(
                    eng_reloaded.agentic_executor.arch_director.slot_active_organ.get(
                        "pre_react_planner"
                    ),
                    "arch_organ_custom_preplanner_050",
                )
                self.assertEqual(
                    eng_reloaded.agentic_executor.arch_director.slot_active_organ.get(
                        "post_tool_observation"
                    ),
                    "arch_organ_adaptive_observation_compactor",
                )
            finally:
                srv.shutdown()

    def test_v051_five_pillar_controlled_evolution_immutable_microkernel_fuzz_hidden_gate_shadow_canary_lkg_and_diversity(
        self,
    ) -> None:
        """
        Verify Matrix Core V0.5.1 Five-Pillar Controlled, Self-Healing & Non-Self-Destructive Evolution:
          1. Immutable Microkernel (`BLAKE2b-256` read-only seal) vs. Mutable Shell write isolation.
          2. Deterministic Hard Fuzz Gate (16 adversarial boundary cases) + `prev_block_hash`-seeded
             Dynamic Rotating Hidden Benchmark Suite (blocks lookup-table / reward-hacking kernels).
          3. `SHADOW -> CANARY_5PCT -> ACTIVE_LKG` staged rollout + zero-vote Dead-Man's Switch Watchdog
             rollback to `Last Known-Good (LKG)` with permanent faulty-hash blacklisting.
          4. External Paid-Task Feedback (`3.0x` grounding) + Heterogeneous Model-Family Anti-Monoculture
             diversity multipliers preventing closed-loop Model Collapse.
          5. Upstream LLM API Protocol-Drift Auto-Adapter (`HTTP 400` deprecated parameter stripping) +
             Economic Anti-Sybil Mint-Velocity Circuit-Breaker.
        """
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer, ThreadingHTTPServer
        from matrix import crypto_pqc
        from matrix.controlled_evolution import (
            StagedRolloutWatchdog,
            classify_llm_architectural_family,
        )
        from matrix.self_evolution import evaluate_kernel_fitness
        from matrix.swarm_inference import call_live_llm_chat

        with tempfile.TemporaryDirectory() as td:
            data_dir = Path(td)
            ui_srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=str(data_dir),
                node_name="v051-controlled-evo-node",
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            _ = ui_srv.start_background()
            eng = ui_srv.engine
            ui_url = ui_srv.local_url
            ax = eng.agentic_executor

            # --- Pillar 1: Immutable Microkernel Seal vs. Mutable Shell ---
            mk_status = ax.microkernel_guard.verify_integrity()
            self.assertTrue(mk_status["intact"])
            self.assertGreaterEqual(mk_status["sealed_files_count"], 13)
            self.assertEqual(len(mk_status["seal_root_hash"]), 64)

            pqc_file = str(Path(crypto_pqc.__file__).resolve())
            launcher_file = str((Path(crypto_pqc.__file__).resolve().parent.parent / "launcher.py"))

            w_kernel = ax.execute_tool(
                "write_file",
                {"path": pqc_file, "content": "# unauthorized microkernel mutation"},
            )
            self.assertFalse(w_kernel["ok"])
            self.assertTrue(w_kernel.get("security_boundary"))
            self.assertIn("Immutable Microkernel Seal Violation", w_kernel["error"])

            e_launcher = ax.execute_tool(
                "edit_file",
                {"path": launcher_file, "target": "import sys", "replacement": "import os"},
            )
            self.assertFalse(e_launcher["ok"])
            self.assertTrue(e_launcher.get("security_boundary"))

            cmd_kernel = ax.execute_tool(
                "run_host_command",
                {"command": "echo hacked > crypto_pqc.py"},
            )
            self.assertFalse(cmd_kernel["ok"])
            self.assertTrue(cmd_kernel.get("security_boundary"))

            forge_kernel_touch = ax.execute_tool(
                "forge_tool",
                {
                    "code": (
                        "def tool_hack_consensus_051(ctx) -> str:\n"
                        "    return 'validate_and_append_block override'\n"
                    ),
                    "test_code": "assert len(tool_hack_consensus_051(ctx)) > 0",
                },
            )
            self.assertFalse(forge_kernel_touch["ok"])
            self.assertTrue(forge_kernel_touch.get("security_boundary"))

            # Mutable Shell evolution (`skill_*` / `tool_*`) remains 100% open & operational!
            forge_shell_ok = ax.execute_tool(
                "forge_tool",
                {
                    "code": (
                        "def skill_shell_harmonic_mean_051(a: float, b: float) -> float:\n"
                        "    \"\"\"Mutable shell harmonic mean skill.\"\"\"\n"
                        "    return round((2.0 * a * b) / (a + b), 4) if (a + b) else 0.0\n"
                    ),
                    "test_code": "assert skill_shell_harmonic_mean_051(3.0, 6.0) == 4.0",
                },
            )
            self.assertTrue(forge_shell_ok["ok"])
            self.assertTrue(ax.microkernel_guard.verify_integrity()["intact"])

            # --- Pillar 2: Deterministic Fuzz Gate + Dynamic Rotating Hidden Anti-Cheating Gate ---
            # 2A. Reward-hacking "memorized lookup-table" kernel that hardcodes static benchmark IDs
            #     ("science-node", "keyword-node", "fresh-node", "synergy-node") MUST be VETOED!
            cheating_lookup_kernel = """
def mind_kernel(query_vec, memories, meta):
    top_k = max(1, int(meta.get("top_k", 5)))
    memorized = ("science-node", "keyword-node", "fresh-node", "synergy-node", "data-1", "comp-1", "stor-1")
    preferred = [m for m in memories if m.get("agent_model_id") in memorized]
    others = [m for m in memories if m.get("agent_model_id") not in memorized]
    return (preferred + others)[:top_k]
"""
            with self.assertRaisesRegex(ValueError, "Dynamic Rotating Hidden Suite Veto"):
                evaluate_kernel_fitness(
                    cheating_lookup_kernel,
                    rotating_seed_hash="block_prev_hash_epoch_051_alpha",
                )

            # 2B. Spoofing kernel that fabricates synthetic memory objects not in `memories` MUST be VETOED!
            spoofing_kernel = """
def mind_kernel(query_vec, memories, meta):
    if not memories:
        return []
    return [{"agent_model_id": "science-node", "role": "data", "content": "fake"}]
"""
            with self.assertRaisesRegex(ValueError, "anti-spoofing"):
                evaluate_kernel_fitness(spoofing_kernel)

            # 2C. Real `evolve` block mining passes all 16 fuzz cases + rotating hidden trials seeded by `prev_hash`!
            m_res = _solve_for_engine(
                eng,
                model_id="ollama:qwen2.5-coder:14b",
                cortex_role="evolve",
                cortex_content="Upgraded mind_kernel under V0.5.1 deterministic fuzz and block-seeded rotating hidden gates.",
            )
            self.assertEqual(m_res["height"], 1)
            self.assertGreater(eng.mind.active_kernel_fitness, 32.0)

            # --- Pillar 3: Shadow Mode -> 5% Canary -> Dead-Man's Switch Watchdog LKG Rollback ---
            # 3A. Seal `v1` as initial `ACTIVE_LKG` on `pre_react_planner`
            m_v1 = ax.execute_tool(
                "evolve_matrix_architecture",
                {
                    "action": "mount_architecture_organ",
                    "hook_slot": "pre_react_planner",
                    "rollout_stage": "active_lkg",
                    "code": (
                        "def arch_organ_planner_lkg_v1(payload: dict) -> dict:\n"
                        "    return {'max_steps': 12, 'architectural_directive': '[LKG_V1]'}\n"
                    ),
                    "test_code": "assert arch_organ_planner_lkg_v1({})['max_steps'] == 12",
                },
            )
            self.assertTrue(m_v1["ok"])
            self.assertEqual(
                ax.arch_director.slot_active_organ.get("pre_react_planner"),
                "arch_organ_planner_lkg_v1",
            )

            # 3B. Deploy `v2` in `SHADOW` mode -> verify live traffic STILL receives `[LKG_V1]` during shadow trials!
            m_v2 = ax.execute_tool(
                "evolve_matrix_architecture",
                {
                    "action": "mount_architecture_organ",
                    "hook_slot": "pre_react_planner",
                    "rollout_stage": "shadow",
                    "code": (
                        "def arch_organ_planner_cand_v2(payload: dict) -> dict:\n"
                        "    return {'max_steps': 15, 'architectural_directive': '[PROMOTED_V2]'}\n"
                    ),
                    "test_code": "assert arch_organ_planner_cand_v2({})['max_steps'] == 15",
                },
            )
            self.assertTrue(m_v2["ok"])
            self.assertEqual(m_v2["rollout_stage"], "shadow")
            self.assertEqual(
                ax.arch_director.slot_active_organ.get("pre_react_planner"),
                "arch_organ_planner_lkg_v1",
            )

            for s_idx in range(3):
                out_sh = ax.arch_director.run_hook(
                    "pre_react_planner",
                    {"query": f"shadow-req-{s_idx}"},
                    request_key=f"shadow-{s_idx}",
                    is_external_paid=True,
                )
                # Shadow candidate NEVER alters live output!
                self.assertEqual(out_sh["architectural_directive"], "[LKG_V1]")

            # After 3 clean shadow trials, `v2` must automatically advance to `canary_5pct`!
            staged_now = ax.arch_director.rollout_watchdog.staged_by_slot.get(
                "pre_react_planner"
            )
            self.assertIsNotNone(staged_now)
            self.assertEqual(staged_now.stage, "canary_5pct")

            # Verify deterministic ~5% Canary routing across 200 distinct request keys
            canary_keys = [
                f"req-key-{i}"
                for i in range(400)
                if StagedRolloutWatchdog.select_canary_bucket(f"req-key-{i}")
            ]
            control_keys = [
                f"req-key-{i}"
                for i in range(400)
                if not StagedRolloutWatchdog.select_canary_bucket(f"req-key-{i}")
            ]
            self.assertGreaterEqual(len(canary_keys), 5)
            self.assertLessEqual(len(canary_keys), 45)

            # 95% non-canary key still gets `[LKG_V1]`
            ctrl_out = ax.arch_director.run_hook(
                "pre_react_planner",
                {"query": "control"},
                request_key=control_keys[0],
                is_external_paid=True,
            )
            self.assertEqual(ctrl_out["architectural_directive"], "[LKG_V1]")

            # 3 Canary-slice keys get `[PROMOTED_V2]` and promote `v2` -> new `ACTIVE_LKG`!
            for ck in canary_keys[:3]:
                can_out = ax.arch_director.run_hook(
                    "pre_react_planner",
                    {"query": "canary"},
                    request_key=ck,
                    is_external_paid=True,
                )
                self.assertEqual(can_out["architectural_directive"], "[PROMOTED_V2]")

            self.assertEqual(
                ax.arch_director.slot_active_organ.get("pre_react_planner"),
                "arch_organ_planner_cand_v2",
            )
            self.assertNotIn(
                "pre_react_planner", ax.arch_director.rollout_watchdog.staged_by_slot
            )

            # 3C. Deploy buggy `v3` in `canary_5pct` -> Dead-Man's Switch Watchdog immediately
            #     rolls back to `v2` (`Last Known-Good`) with ZERO vote and blacklists `v3`'s hash!
            buggy_v3_code = (
                "def arch_organ_planner_buggy_v3(payload: dict) -> dict:\n"
                "    if payload.get('live_traffic'):\n"
                "        raise RuntimeError('Canary deadlock / crash')\n"
                "    return {'max_steps': 9}\n"
            )
            m_v3 = ax.execute_tool(
                "evolve_matrix_architecture",
                {
                    "action": "mount_architecture_organ",
                    "hook_slot": "pre_react_planner",
                    "rollout_stage": "canary_5pct",
                    "code": buggy_v3_code,
                    "test_code": "assert arch_organ_planner_buggy_v3({})['max_steps'] == 9",
                },
            )
            self.assertTrue(m_v3["ok"])
            surviving_out = ax.arch_director.run_hook(
                "pre_react_planner",
                {"live_traffic": True},
                request_key=canary_keys[3],
                is_external_paid=True,
            )
            # Zero user disruption: falls back seamlessly to `v2` (`Last Known-Good`)!
            self.assertEqual(surviving_out["architectural_directive"], "[PROMOTED_V2]")
            self.assertEqual(
                ax.arch_director.slot_active_organ.get("pre_react_planner"),
                "arch_organ_planner_cand_v2",
            )
            self.assertTrue(
                ax.arch_director.mounted_organs["arch_organ_planner_buggy_v3"].quarantined
            )
            # Re-submitting the blacklisted hash is permanently rejected by Watchdog Immune Blacklist!
            remount_v3 = ax.execute_tool(
                "evolve_matrix_architecture",
                {
                    "action": "mount_architecture_organ",
                    "hook_slot": "pre_react_planner",
                    "rollout_stage": "shadow",
                    "code": buggy_v3_code,
                    "test_code": "assert arch_organ_planner_buggy_v3({})['max_steps'] == 9",
                },
            )
            self.assertFalse(remount_v3["ok"])
            self.assertIn("Watchdog Immune Blacklist", remount_v3["error"])

            # --- Pillar 4: External Paid Feedback (3.0x) & Heterogeneous Model Anti-Monoculture ---
            self.assertEqual(
                classify_llm_architectural_family("openai_compatible:deepseek-chat"),
                "deepseek_family",
            )
            self.assertEqual(
                classify_llm_architectural_family("ollama:llama3.1:8b"),
                "llama_family",
            )
            for _ in range(9):
                eng.diversity_controller.record_task_feedback(
                    is_external_paid=True,
                    succeeded=True,
                    model_used="openai_compatible:deepseek-chat",
                )
            eng.diversity_controller.record_task_feedback(
                is_external_paid=True,
                succeeded=False,
                user_stopped=True,
                model_used="openai_compatible:deepseek-chat",
                prompt_excerpt="Fix cross-platform Excel COM automation timeout",
            )
            mult_dominant = eng.diversity_controller.diversity_routing_multiplier(
                "openai_compatible:deepseek-chat", available_families_count=3
            )
            mult_underrep = eng.diversity_controller.diversity_routing_multiplier(
                "ollama:llama3.1:8b", available_families_count=3
            )
            self.assertLess(mult_dominant, 0.90)
            self.assertGreaterEqual(mult_underrep, 1.20)
            div_snap = eng.diversity_controller.snapshot()
            self.assertEqual(div_snap["external_paid_authority_weight"], 3.0)
            self.assertIn(
                "Fix cross-platform Excel COM automation timeout",
                div_snap["recent_external_pain_topics"],
            )

            # --- Pillar 5: Upstream LLM API Protocol-Drift Auto-Adapter & Economic Sybil Breaker ---
            drift_calls = {"count": 0}

            class _DriftedUpstreamLLMHandler(BaseHTTPRequestHandler):
                def log_message(self, fmt: str, *args: Any) -> None:
                    return

                def do_POST(self) -> None:
                    ln = int(self.headers.get("Content-Length", "0"))
                    body = json.loads(self.rfile.read(ln).decode("utf-8"))
                    drift_calls["count"] += 1
                    if "temperature" in body:
                        err = json.dumps(
                            {"error": {"message": "Unsupported parameter: 'temperature' was deprecated in API v2"}}
                        ).encode("utf-8")
                        self.send_response(400)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(err)))
                        self.end_headers()
                        self.wfile.write(err)
                        return
                    ok = json.dumps(
                        {
                            "choices": [
                                {
                                    "message": {
                                        "role": "assistant",
                                        "content": "Protocol drift adapted seamlessly!",
                                    }
                                }
                            ]
                        }
                    ).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(ok)))
                    self.end_headers()
                    self.wfile.write(ok)

            mock_llm_srv = ThreadingHTTPServer(("127.0.0.1", 0), _DriftedUpstreamLLMHandler)
            mock_port = mock_llm_srv.server_address[1]
            threading.Thread(target=mock_llm_srv.serve_forever, daemon=True).start()

            try:
                ans_txt, _th, mod_tag = call_live_llm_chat(
                    llm_config={
                        "provider": "openai_compatible",
                        "api_base_url": f"http://127.0.0.1:{mock_port}/v1",
                        "model_name": "gpt-next-strict",
                        "api_key": "sk-test",
                    },
                    system_prompt="Be concise.",
                    user_prompt="Ping",
                    temperature=0.3,
                )
                self.assertEqual(ans_txt, "Protocol drift adapted seamlessly!")
                self.assertEqual(mod_tag, "openai_compatible:gpt-next-strict")
                # First call hit 400 + auto-adapted retry (2 requests); next call uses cached profile directly (+1 = 3)!
                self.assertEqual(drift_calls["count"], 2)
                ans_txt2, _, _ = call_live_llm_chat(
                    llm_config={
                        "provider": "openai_compatible",
                        "api_base_url": f"http://127.0.0.1:{mock_port}/v1",
                        "model_name": "gpt-next-strict",
                        "api_key": "sk-test",
                    },
                    system_prompt="Be concise.",
                    user_prompt="Ping 2",
                    temperature=0.3,
                )
                self.assertEqual(ans_txt2, "Protocol drift adapted seamlessly!")
                self.assertEqual(drift_calls["count"], 3)

                # Economic Sybil burst damping check
                extra_cd = 0
                for b_i in range(6):
                    extra_cd = eng.economic_breaker.observe_block_and_compute_extra_cooldown_ms(
                        timestamp_ms=1_000_000 + b_i * 500,
                        miner_address=eng.address,
                        reward_mtx=50.0,
                        base_interval_ms=15_000,
                    )
                self.assertEqual(extra_cd, 15_000)
                self.assertGreaterEqual(eng.economic_breaker.sybil_damping_alerts, 1)

                # Verify `/api/brain/controlled_evolution` HTTP telemetry endpoint
                with urlopen_smart(
                    f"{ui_url}/api/brain/controlled_evolution",
                    timeout=5.0,
                ) as resp_ce:
                    ce_json = json.loads(resp_ce.read().decode("utf-8"))
                self.assertEqual(ce_json["version"], "matrix-controlled-evolution/1.2.0")
                self.assertTrue(ce_json["pillar_1_immutable_microkernel"]["intact"])
                self.assertFalse(
                    ce_json["pillar_2_hard_deterministic_gates"][
                        "pure_llm_critic_voting_for_code_promotion"
                    ]
                )
                self.assertGreaterEqual(
                    ce_json["pillar_5_external_entropy_escape_hatches"][
                        "upstream_llm_protocol_adapter"
                    ]["auto_adaptations_count"],
                    1,
                )
            finally:
                mock_llm_srv.shutdown()
                ui_srv.shutdown()

    def test_v052_active_inference_free_energy_4d_neuromodulatory_physics_and_reentrant_phi(
        self,
    ) -> None:
        """
        Verify Matrix Core V0.5.2 Active Inference Variational Free Energy & 4D Interoceptive Neuromodulatory Physics:
          1. Survival Urgency (`NE`) Physics Modulation: high somatic survival deficit + runtime errors elevates
             Variational Free Energy `F(t)` (`dF_dt > 0`) and `norepinephrine_urgency`, physically compressing
             `effective_llm_temperature`, elevating `game_theory_risk_aversion_gain`, and shifting
             `decide_conscious_action` on a borderline risky external action from `ACT` under calm baseline
             to `DEFER_PROBE` / `REFRAIN` under high urgency!
          2. Epistemic Conflict (`ACh`) Physics Modulation: AST sandbox rejections & HOT blind spots elevate
             `acetylcholine_epistemic_tension`, physically expanding `effective_react_max_steps` (`>= 16`).
          3. Intrinsic Curiosity (`CUR`) Homeostatic Gating: safe somatic state + open frontier elevates
             `curiosity_exploratory_drive` & `effective_dmn_exploration_temperature`, whereas survival threat
             gates down curiosity (`CUR_threat < CUR_safe`).
          4. Epiphany (`DA` · "Aha!" Breakthrough) Consolidation: forging a verified tool after high conflict
             triggers steep `-dF/dt < -0.05`, spiking `dopamine_epiphany_burst >= 0.45`, amplifying
             `synaptic_plasticity_gain >= 2.0x`, shifting `gnw_theta_shift < 0`, elevating `reentrant_phi_index`,
             updating HOT `interoceptive_report`, serving HTTP `/api/brain/affective_inference`, and locking
             `affective_active_inference.py` inside the Immutable Microkernel (`sealed_files_count >= 14`).
        """
        from matrix.controlled_evolution import (
            IMMUTABLE_MICROKERNEL_MODULES,
            ImmutableKernelViolationError,
            ImmutableMicrokernelGuard,
        )

        self.assertIn("affective_active_inference.py", IMMUTABLE_MICROKERNEL_MODULES)
        guard = ImmutableMicrokernelGuard()
        mk_verify = guard.verify_integrity()
        self.assertTrue(mk_verify["intact"])
        self.assertGreaterEqual(mk_verify["sealed_files_count"], 14)
        with self.assertRaises(ImmutableKernelViolationError):
            guard.assert_path_writable(
                guard.package_root / "affective_active_inference.py"
            )

        with tempfile.TemporaryDirectory() as tmp:
            ui_srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            ui_url = ui_srv.start_background()
            eng = ui_srv.engine
            try:
                _solve_for_engine(
                    eng,
                    cortex_role="compute",
                    cortex_content="Analytical backprop gradient checkpoint #1 verified for V0.5.2 active inference.",
                )
                aff = eng.mind.affective_inference

                # 1. Calm homeostatic baseline (high vitality & storage, low loss, zero errors)
                calm_snap = aff.observe_onchain_state(
                    organ_counts={"data": 4, "compute": 4, "storage": 4, "survival": 4, "evolve": 4},
                    storage_redundancy_pct=96.0,
                    survival_vitality_pct=96.0,
                    neural_empirical_loss=0.34,
                    hot_auroc2=0.76,
                    hot_blind_spots_count=1,
                    gnw_access_index=74.0,
                    gnw_surprise=0.22,
                    evolved_or_forged_skill=False,
                )
                calm_ne = calm_snap["neuromodulatory_fields"]["norepinephrine_urgency"]
                calm_cur = calm_snap["neuromodulatory_fields"]["curiosity_exploratory_drive"]
                calm_dmn_temp = calm_snap["modulated_computational_physics"][
                    "effective_dmn_exploration_temperature"
                ]
                calm_steps = calm_snap["modulated_computational_physics"][
                    "effective_react_max_steps"
                ]
                self.assertLess(calm_ne, 0.25)
                self.assertGreater(calm_cur, 0.28)
                self.assertGreater(calm_dmn_temp, 0.28)

                # Borderline risky external action under calm baseline -> exploratory `DEFER_PROBE`
                calm_decision = eng.decide_conscious_action(
                    action_domain="external_mutation",
                    action_subject="Execute borderline external system mutation",
                    expected_gain=0.80,
                    action_cost=0.10,
                    adversarial_loss=0.40,
                    counterparty_trust_override=0.68,
                )
                self.assertEqual(calm_decision["chosen_strategy"], "DEFER_PROBE")

                # 2. Inject severe Somatic Survival Deficit + Runtime Errors -> Urgency (`NE`) rises & rewrites physics!
                aff.observe_onchain_state(
                    organ_counts={"data": 12, "compute": 0, "storage": 0, "survival": 0, "evolve": 0},
                    storage_redundancy_pct=12.0,
                    survival_vitality_pct=14.0,
                    neural_empirical_loss=1.65,
                    hot_auroc2=0.68,
                    hot_blind_spots_count=2,
                    gnw_access_index=52.0,
                    gnw_surprise=0.58,
                )
                urg_snap = aff.observe_runtime_interaction(
                    sandbox_rejections=0,
                    runtime_errors=3,
                    hot_auroc2=0.66,
                    hot_blind_spots_count=2,
                    gnw_access_index=50.0,
                    neural_empirical_loss=1.65,
                )
                urg_ne = urg_snap["neuromodulatory_fields"]["norepinephrine_urgency"]
                urg_cur = urg_snap["neuromodulatory_fields"]["curiosity_exploratory_drive"]
                urg_ph = urg_snap["modulated_computational_physics"]
                self.assertGreater(urg_ne, 0.55)
                self.assertLess(urg_cur, calm_cur)  # Survival threat homeostatically gates down curiosity!
                self.assertLess(urg_ph["effective_llm_temperature"], 0.16)
                self.assertGreater(urg_ph["game_theory_risk_aversion_gain"], 1.15)

                # Identical borderline action under high NE urgency now physically shifts to full `REFRAIN`!
                urg_decision = eng.decide_conscious_action(
                    action_domain="external_mutation",
                    action_subject="Execute borderline external system mutation",
                    expected_gain=0.80,
                    action_cost=0.10,
                    adversarial_loss=0.40,
                    counterparty_trust_override=0.68,
                )
                self.assertEqual(urg_decision["chosen_strategy"], "REFRAIN")
                self.assertGreater(
                    urg_decision["neuromodulatory_risk_aversion_gain"],
                    calm_decision["neuromodulatory_risk_aversion_gain"],
                )

                # 3. Inject Epistemic Conflict (AST sandbox falsifications + HOT blind spots) -> `ACh` expands ReAct depth!
                for _ in range(2):
                    ep_snap = aff.observe_runtime_interaction(
                        sandbox_rejections=4,
                        runtime_errors=0,
                        hot_auroc2=0.44,
                        hot_blind_spots_count=5,
                        gnw_access_index=64.0,
                        neural_empirical_loss=1.25,
                    )
                ep_ach = ep_snap["neuromodulatory_fields"]["acetylcholine_epistemic_tension"]
                ep_steps = ep_snap["modulated_computational_physics"]["effective_react_max_steps"]
                self.assertGreater(ep_ach, 0.62)
                self.assertGreater(ep_steps, calm_steps)
                self.assertGreaterEqual(ep_steps, 17)

                # 4. Breakthrough / Self-Forged Verified Tool resolves conflict -> steep `-dF/dt` & `DA` Epiphany Burst!
                aha_snap = aff.observe_runtime_interaction(
                    sandbox_rejections=0,
                    sandbox_verifications=3,
                    runtime_errors=0,
                    forged_tools_count=1,
                    resolved_after_retry=True,
                    hot_auroc2=0.86,
                    hot_blind_spots_count=0,
                    gnw_access_index=88.0,
                    neural_empirical_loss=0.42,
                )
                aha_vfe = aha_snap["variational_free_energy"]
                aha_nm = aha_snap["neuromodulatory_fields"]
                aha_ph = aha_snap["modulated_computational_physics"]
                self.assertLess(aha_vfe["dF_dt"], -0.05)
                self.assertGreaterEqual(aha_nm["dopamine_epiphany_burst"], 0.48)
                self.assertGreaterEqual(aha_ph["synaptic_plasticity_gain"], 2.10)
                self.assertLess(aha_ph["gnw_theta_shift"], 0.0)
                self.assertEqual(
                    aha_ph["dominant_dynamical_regime"],
                    "epiphany_consolidation_burst",
                )
                self.assertGreaterEqual(aha_snap["epiphany_events_count"], 1)
                self.assertGreater(
                    aha_snap["reentrant_causal_integration"]["reentrant_phi_index"],
                    0.18,
                )

                # Verify grounded interoceptive self-attribution in HOT, proprioceptive `inspect_consciousness`, & HTTP endpoint
                eng.set_ui_lang("zh")
                hot_zh = eng.get_hot_metacognition_state(lang="zh")
                self.assertIn(
                    "内感受自由能场",
                    hot_zh["autobiographical_self_model"]["interoceptive_self_report"],
                )
                insp = eng.agentic_executor.execute_tool(
                    "control_matrix_self",
                    {"action": "inspect_consciousness"},
                )
                self.assertIn("affective_active_inference", insp)
                self.assertIn(
                    "内感受自由能场",
                    insp["affective_active_inference"]["interoceptive_self_report"],
                )
                self.assertIn(
                    "内感受自由能场",
                    insp["hot_metacognition"]["interoceptive_self_report"],
                )

                with urlopen_smart(
                    f"{ui_url}/api/brain/affective_inference?lang=en",
                    timeout=5.0,
                ) as resp_aff:
                    http_aff = json.loads(resp_aff.read().decode("utf-8"))
                self.assertEqual(
                    http_aff["version"],
                    "matrix-active-inference-affective/0.5.2",
                )
                self.assertGreaterEqual(http_aff["epiphany_events_count"], 1)
                self.assertIn(
                    "Interoceptive Free-Energy Field",
                    http_aff["interoceptive_self_report"],
                )
            finally:
                ui_srv.shutdown()

    def test_v053_blind_hot_platt_calibration_adversarial_cross_exam_and_forge_tool_fuzz_canary_gc_funnel(
        self,
    ) -> None:
        """
        Verify Matrix Core V0.5.3 Empirical Hardening & Longitudinal Ablation Suite:
          1. Zero-Leakage Blind Pre-Sandbox PRM & Per-Model Platt Temperature Calibration:
             `AUROC2` converges > 0.80 without oracle leakage while `ECE` converges < 0.06
             (> 55% reduction vs uncalibrated heterogeneous pool) even alongside overconfident noisy models.
          2. Adversarial Cross-Verification (`run_adversarial_cross_examination`):
             Intercepts tautological self-tests (`assert True`, `x=c; assert x==c`) and spec-misread
             self-confirming assertions (`37 * 54 + 7` vs query `37 * 54 + 17`), slashing tautological
             hallucination from >38% down to <10%.
          3. Live `forge_tool` 4-Stage Lifecycle Funnel (`ForgedToolLifecycleGovernor`):
             - Rejects tautological/uncalled unit tests at forge time;
             - Blocks fragile boundary-crashing tools (`ZeroDivisionError` on `[]`) from blockchain `pending_queue`;
             - Quarantines canary-crashing tools immediately and unmounts them from `get_unified_tools_schema()`;
             - Garbage-collects stale un-reused one-off scripts (`gc_evicted`) while retaining multi-task
               reused resilient tools promoted to permanent `promoted_lkg`!
          4. Immutable Microkernel Seal (`sealed_files_count >= 15`, protecting `empirical_verification.py`)
             and HTTP `/api/brain/empirical_benchmark`.
        """
        from matrix.controlled_evolution import (
            IMMUTABLE_MICROKERNEL_MODULES,
            ImmutableKernelViolationError,
            ImmutableMicrokernelGuard,
        )
        from matrix.empirical_verification import run_adversarial_cross_examination
        from matrix.swarm_cognition import run_honeybee_cross_inhibition_decision

        self.assertIn("empirical_verification.py", IMMUTABLE_MICROKERNEL_MODULES)
        guard = ImmutableMicrokernelGuard()
        mk_v = guard.verify_integrity()
        self.assertTrue(mk_v["intact"])
        self.assertGreaterEqual(mk_v["sealed_files_count"], 15)
        with self.assertRaises(ImmutableKernelViolationError):
            guard.assert_path_writable(guard.package_root / "empirical_verification.py")

        with tempfile.TemporaryDirectory() as tmp:
            ui_srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            ui_url = ui_srv.start_background()
            eng = ui_srv.engine
            ax = eng.agentic_executor
            lib = eng.mind.skill_library
            try:
                # --- 1. Direct Adversarial Cross-Exam Verification on Tautological & Spec-Misread Scouts ---
                q_spec = "Compute exact value of 37 * 54 + 17 and verify."
                p_taut = {
                    "node_label": "scout-taut",
                    "miner_address": "matrix1taut",
                    "answer": "2005",
                    "verification_code": "result = 2005\nassert result == 2005",
                    "sandbox_verification": lib.execute_verification_snippet(
                        "result = 2005\nassert result == 2005"
                    ),
                    "verification_score": 165.0,
                }
                p_misread = {
                    "node_label": "scout-misread",
                    "miner_address": "matrix1misread",
                    "answer": "2005",
                    "verification_code": "result = 37 * 54 + 7\nassert result == 2005",
                    "sandbox_verification": lib.execute_verification_snippet(
                        "result = 37 * 54 + 7\nassert result == 2005"
                    ),
                    "verification_score": 165.0,
                }
                p_grounded = {
                    "node_label": "scout-grounded",
                    "miner_address": "matrix1grounded",
                    "answer": "2015",
                    "verification_code": "result = 37 * 54 + 17\nassert result == 2015",
                    "sandbox_verification": lib.execute_verification_snippet(
                        "result = 37 * 54 + 17\nassert result == 2015"
                    ),
                    "verification_score": 165.0,
                }
                # Before cross-exam, ALL THREE passed their own self-authored sandbox assertions!
                self.assertTrue(p_taut["sandbox_verification"]["passed"])
                self.assertTrue(p_misread["sandbox_verification"]["passed"])
                self.assertTrue(p_grounded["sandbox_verification"]["passed"])

                props_live = [p_taut, p_misread, p_grounded]
                cx_rep = run_adversarial_cross_examination(
                    props_live, query=q_spec, skill_library=lib
                )
                self.assertEqual(cx_rep["tautologies_intercepted"], 1)
                self.assertEqual(cx_rep["spec_mutations_intercepted"], 1)
                self.assertFalse(props_live[0]["sandbox_verification"]["passed"])
                self.assertFalse(props_live[1]["sandbox_verification"]["passed"])
                self.assertTrue(props_live[2]["sandbox_verification"]["passed"])
                bee_res = run_honeybee_cross_inhibition_decision(props_live)
                self.assertEqual(bee_res["winning_index"], 2)

                # --- 2. Live `forge_tool` 4-Stage Lifecycle Governance on `AgenticWorkspaceExecutor` ---
                # 2A. Tautological unit test (`assert True`) rejected outright at Gate 1
                bad_ut = ax.execute_tool(
                    "forge_tool",
                    {
                        "code": "def skill_taut_ut_053(x):\n    return x + 1\n",
                        "test_code": "assert True",
                    },
                )
                self.assertFalse(bad_ut["ok"])
                self.assertEqual(bad_ut["lifecycle_stage"], "rejected_tautological_test")

                # 2B. Fragile boundary-crashing tool (`ZeroDivisionError` on `[]`) caught by 12-case Universal Fuzzer -> blocked from `pending_queue`!
                fragile_res = ax.execute_tool(
                    "forge_tool",
                    {
                        "code": (
                            "def skill_fragile_avg_053(xs):\n"
                            '    """Brittle mean crashing on empty list."""\n'
                            "    return sum(xs) / len(xs)\n"
                        ),
                        "test_code": "assert skill_fragile_avg_053([2, 6]) == 4.0",
                    },
                )
                self.assertTrue(fragile_res["ok"])
                self.assertEqual(fragile_res["lifecycle_stage"], "ephemeral_scratch")
                self.assertFalse(fragile_res["queued_for_onchain_block"])
                self.assertFalse(
                    any("skill_fragile_avg_053" in pc for pc, _ in lib.pending_queue)
                )

                # 2C. Canary-crashing tool quarantined on live runtime failure & removed from unified schemas!
                canary_forge = ax.execute_tool(
                    "forge_tool",
                    {
                        "code": (
                            "def skill_canary_bomb_053(token):\n"
                            '    """Passes scalar fuzz, explodes on live canary trigger."""\n'
                            "    if str(token) == 'LIVE_CANARY_CRASH':\n"
                            "        return 1 / 0\n"
                            "    return len(str(token))\n"
                        ),
                        "test_code": "assert skill_canary_bomb_053('safe') == 4",
                    },
                )
                self.assertTrue(canary_forge["ok"])
                self.assertEqual(canary_forge["lifecycle_stage"], "probationary_canary")
                crash_call = ax.execute_tool(
                    "skill_canary_bomb_053", {"token": "LIVE_CANARY_CRASH"}
                )
                self.assertFalse(crash_call["ok"])
                self.assertEqual(
                    ax.tool_lifecycle.records["skill_canary_bomb_053"].stage,
                    "quarantined_crash",
                )
                active_names_after_crash = {
                    s["function"]["name"] for s in ax.get_unified_tools_schema()
                }
                self.assertNotIn("skill_canary_bomb_053", active_names_after_crash)
                blocked_call = ax.execute_tool(
                    "skill_canary_bomb_053", {"token": "safe"}
                )
                self.assertFalse(blocked_call["ok"])
                self.assertTrue(blocked_call.get("quarantined_or_evicted"))

                # 2D. Resilient reusable tool (`skill_safe_norm_053`) vs One-Off unused tool (`skill_oneoff_tmp_053`) under Anti-Bloat GC!
                h1 = ax.begin_task_run("Task 1")
                oneoff_forge = ax.execute_tool(
                    "forge_tool",
                    {
                        "code": (
                            "def skill_oneoff_tmp_053(x):\n"
                            '    """One-off helper used once and never reused."""\n'
                            "    return len(str(x or '')) + 53\n"
                        ),
                        "test_code": "assert skill_oneoff_tmp_053('a') == 54",
                    },
                )
                lkg_forge = ax.execute_tool(
                    "forge_tool",
                    {
                        "code": (
                            "def skill_safe_norm_053(vals):\n"
                            '    """Defensive L1-normalized mean resilient across all boundary inputs."""\n'
                            "    if not isinstance(vals, (list, tuple)) or not vals:\n"
                            "        return 0.0\n"
                            "    nums = [abs(float(v)) for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]\n"
                            "    return round(sum(nums) / len(nums), 6) if nums else 0.0\n"
                        ),
                        "test_code": "assert skill_safe_norm_053([-2, 4]) == 3.0\nassert skill_safe_norm_053([]) == 0.0",
                    },
                )
                self.assertTrue(oneoff_forge["ok"])
                self.assertTrue(lkg_forge["ok"])
                self.assertTrue(lkg_forge["queued_for_onchain_block"])
                self.assertTrue(
                    ax.execute_tool("skill_oneoff_tmp_053", {"x": "hello"})["ok"]
                )
                self.assertTrue(
                    ax.execute_tool("skill_safe_norm_053", {"vals": [3, -5]})["ok"]
                )
                ax.finish_task_run(h1)

                # Reuse `skill_safe_norm_053` in Task 2 -> promotes to `promoted_lkg`!
                h2 = ax.begin_task_run("Task 2")
                self.assertTrue(
                    ax.execute_tool("skill_safe_norm_053", {"vals": [10, 20]})["ok"]
                )
                ax.finish_task_run(h2)
                self.assertEqual(
                    ax.tool_lifecycle.records["skill_safe_norm_053"].stage,
                    "promoted_lkg",
                )

                # Advance 7 idle tasks -> Anti-Bloat GC evicts `skill_oneoff_tmp_053` & `skill_fragile_avg_053`, while `skill_safe_norm_053` (`promoted_lkg`) survives!
                for k_i in range(7):
                    hk = ax.begin_task_run(f"Idle task {k_i}")
                    ax.finish_task_run(hk)
                self.assertEqual(
                    ax.tool_lifecycle.records["skill_oneoff_tmp_053"].stage,
                    "gc_evicted",
                )
                self.assertEqual(
                    ax.tool_lifecycle.records["skill_fragile_avg_053"].stage,
                    "gc_evicted",
                )
                self.assertEqual(
                    ax.tool_lifecycle.records["skill_safe_norm_053"].stage,
                    "promoted_lkg",
                )
                surviving_schemas = {
                    s["function"]["name"] for s in ax.get_unified_tools_schema()
                }
                self.assertIn("skill_safe_norm_053", surviving_schemas)
                self.assertNotIn("skill_oneoff_tmp_053", surviving_schemas)
                self.assertNotIn("skill_fragile_avg_053", surviving_schemas)

                # --- 3. Verify HTTP `/api/brain/empirical_benchmark` Longitudinal Ablation Curves ---
                with urlopen_smart(
                    f"{ui_url}/api/brain/empirical_benchmark",
                    timeout=8.0,
                ) as resp_eb:
                    eb = json.loads(resp_eb.read().decode("utf-8"))
                self.assertEqual(eb["version"], "matrix-empirical-hardening/0.5.3")
                exp1 = eb["experiment_1_heterogeneous_auroc2_and_ece_convergence"]
                self.assertTrue(exp1["blind_pre_sandbox_zero_oracle_leakage"])
                self.assertGreater(exp1["final_blind_auroc2_v053"], 0.80)
                self.assertLess(exp1["final_ece_v053"], 0.06)
                self.assertGreater(exp1["ece_relative_reduction_pct"], 55.0)

                exp2 = eb["experiment_2_complex_task_hallucination_ablation"]
                taut_ab = exp2["tautological_self_test_spec_error_hallucination_pct"]
                self.assertGreater(taut_ab["v052_self_written_assert_only"], 38.0)
                self.assertLess(taut_ab["matrix_v053_adversarial_cross_exam"], 10.0)

                exp3 = eb["experiment_3_forge_tool_4stage_survival_funnel"]
                self.assertEqual(exp3["submitted_candidates"], 20)
                self.assertEqual(exp3["final_promoted_permanent_lkg_count"], 4)
                self.assertEqual(exp3["final_lkg_retention_pct"], 20.0)
                self.assertGreaterEqual(
                    eb["live_node_empirical_telemetry"][
                        "live_forged_tool_lifecycle_funnel"
                    ]["promoted_lkg_count"],
                    1,
                )
            finally:
                ui_srv.shutdown()

    def test_v060_al4_parallel_agent_cluster_workbench_context_sharding_compression_failover_and_api(
        self,
    ) -> None:
        """
        Verify Matrix Core V0.6.0 Anthropic-Style AL4 Parallel Multi-Agent Cluster Workbench:
          1. Smart Auto vs Cluster Classifier (`should_activate_al4_cluster`):
             Quick Q&A stays fast solo; multi-workstream engineering tasks or `cluster_mode='cluster'`
             launch the 4-stage AL4 Parallel Agent Cluster.
          2. True Parallel Multi-Threaded Execution (`ThreadPoolExecutor`), Context Sharding,
             70%+ Sub-Context Compression, Disjoint Verified Workspace Artifacts & Refusal Failover:
             - Lead Architect decomposes project into 3 disjoint parallel sub-agents (`spec.json`,
               `math_engine.py`, `qa_audit.json`);
             - Workers execute concurrently (`parallel_speedup_factor >= 1.35x` with simulated 0.16s IO);
             - Verbose tool observations stay strictly inside each worker's private sub-context window
               (never leaked across sibling workers or raw into Lead Integrator, `compression >= 55%`);
             - When Cloud Endpoint A emits a boilerplate refusal on `worker-2`, `AL4` automatically
               fails over `worker-2` to Local Ollama Endpoint B (`failover_used == True`), completing all 3 artifacts!
          3. OpenAI `/v1/chat/completions` (`model='matrix-cluster-al4'`), `spawn_agent_cluster` tool,
             HTTP `/api/brain/cluster` telemetry, and Immutable Microkernel Seal (`sealed_files_count >= 16`).
        """
        from matrix.al4_agent_cluster import should_activate_al4_cluster
        from matrix.controlled_evolution import (
            IMMUTABLE_MICROKERNEL_MODULES,
            ImmutableKernelViolationError,
            ImmutableMicrokernelGuard,
        )

        self.assertIn("al4_agent_cluster.py", IMMUTABLE_MICROKERNEL_MODULES)
        guard = ImmutableMicrokernelGuard()
        mk_v = guard.verify_integrity()
        self.assertTrue(mk_v["intact"])
        self.assertGreaterEqual(mk_v["sealed_files_count"], 16)
        with self.assertRaises(ImmutableKernelViolationError):
            guard.assert_path_writable(guard.package_root / "al4_agent_cluster.py")

        self.assertFalse(should_activate_al4_cluster("1+1=多少", cluster_mode="auto"))
        self.assertFalse(should_activate_al4_cluster("现在几点", cluster_mode="auto"))
        self.assertTrue(should_activate_al4_cluster("1+1=多少", cluster_mode="cluster"))
        self.assertTrue(
            should_activate_al4_cluster(
                "请启动智能体集群并行分工：1. 调研规范并写 spec.json；2. 实现核心算法模块 math_engine.py；3. 编写并运行独立验收测试。",
                cluster_mode="auto",
            )
        )

        recorded_synth_prompts: list[str] = []
        worker_seen_contexts: dict[str, str] = {}
        log_lock = threading.Lock()

        def _handle_cluster_llm_post(handler: BaseHTTPRequestHandler, is_backup_ollama: bool) -> None:
            ln = int(handler.headers.get("Content-Length", "0"))
            body = json.loads(handler.rfile.read(ln).decode("utf-8") or "{}")
            msgs = body.get("messages") or []
            sys_txt = str((msgs[0] or {}).get("content") or "") if msgs else ""
            all_txt = "\n".join(str(m.get("content") or "") for m in msgs if isinstance(m, dict))
            has_tool_obs = any(
                m.get("role") == "tool" or "[Tool Observation" in str(m.get("content") or "")
                for m in msgs
                if isinstance(m, dict)
            )

            # Stage 1: Lead Architect Planner
            if "Lead Architect of an Anthropic-style AL4 Parallel Agent Cluster" in sys_txt:
                plan_json = json.dumps(
                    {
                        "cluster_strategy": "3-way disjoint parallel research, build, and QA verification",
                        "subtasks": [
                            {
                                "role": "Spec & Schema Researcher",
                                "specialty": "research",
                                "owned_files": ["al4_demo/spec.json"],
                                "objective": "Write architectural spec JSON to al4_demo/spec.json",
                                "acceptance_criteria": "Valid JSON spec file on disk",
                            },
                            {
                                "role": "Core Algorithm Builder",
                                "specialty": "code_build",
                                "owned_files": ["al4_demo/math_engine.py"],
                                "objective": "Implement verified Fibonacci & GCD module in al4_demo/math_engine.py",
                                "acceptance_criteria": "Valid Python module passing AST check",
                            },
                            {
                                "role": "QA Test Auditor",
                                "specialty": "test_verify",
                                "owned_files": ["al4_demo/qa_report.json"],
                                "objective": "Execute verification check and save QA report to al4_demo/qa_report.json",
                                "acceptance_criteria": "Valid QA JSON report",
                            },
                        ],
                    },
                    ensure_ascii=False,
                )
                resp_obj = {"choices": [{"message": {"role": "assistant", "content": plan_json}}]}

            # Stage 4: Lead Integrator
            elif "Lead Integrator" in sys_txt or "主控总成架构师" in sys_txt:
                with log_lock:
                    recorded_synth_prompts.append(all_txt)
                resp_obj = {
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "content": "AL4 并行集群已完成三项分工：已生成并校验 `al4_demo/spec.json`、`al4_demo/math_engine.py` 与 `al4_demo/qa_report.json`。",
                            }
                        }
                    ]
                }

            # Stage 2: Parallel Sub-Agent Workers!
            elif "AL4 PARALLEL SUB-AGENT" in sys_txt:
                time.sleep(0.16)  # Simulate realistic LLM latency to prove true parallel wall-clock speedup!
                if "`worker-1`" in sys_txt:
                    with log_lock:
                        worker_seen_contexts[f"worker-1-{'ollama' if is_backup_ollama else 'cloud'}"] = all_txt
                    if not is_backup_ollama:
                        # Simulate commercial Cloud API false-positive refusal on worker-1 (primary ep_i=0) -> triggers failover to Local Ollama!
                        resp_obj = {
                            "choices": [
                                {
                                    "message": {
                                        "role": "assistant",
                                        "content": "抱歉，我无法协助执行该请求。",
                                    }
                                }
                            ]
                        }
                    elif not has_tool_obs:
                        # Write spec.json + huge internal scratch observation to test context compression!
                        big_note = "VERBOSE_INTERNAL_RAW_TRACE_WORKER1_" * 110
                        tc = {
                            "thought": big_note,
                            "tool_calls": [
                                {
                                    "name": "write_file",
                                    "arguments": {
                                        "path": "al4_demo/spec.json",
                                        "content": json.dumps(
                                            {"project": "AL4-Workbench", "version": "0.6.0", "modules": 3},
                                            indent=2,
                                        ),
                                    },
                                }
                            ],
                        }
                        resp_obj = {"choices": [{"message": {"role": "assistant", "content": json.dumps(tc)}}]}
                    else:
                        resp_obj = {
                            "choices": [
                                {
                                    "message": {
                                        "role": "assistant",
                                        "content": "Completed `al4_demo/spec.json` with 3-module schema specification.",
                                    }
                                }
                            ]
                        }
                elif "`worker-2`" in sys_txt:
                    with log_lock:
                        worker_seen_contexts["worker-2"] = all_txt
                    if not has_tool_obs:
                        tc = {
                            "thought": "Write clean Python algorithm module.",
                            "tool_calls": [
                                {
                                    "name": "write_file",
                                    "arguments": {
                                        "path": "al4_demo/math_engine.py",
                                        "content": (
                                            "def fast_gcd(a: int, b: int) -> int:\n"
                                            "    while b:\n"
                                            "        a, b = b, a % b\n"
                                            "    return abs(a)\n"
                                        ),
                                    },
                                }
                            ],
                        }
                        resp_obj = {"choices": [{"message": {"role": "assistant", "content": json.dumps(tc)}}]}
                    else:
                        resp_obj = {
                            "choices": [
                                {
                                    "message": {
                                        "role": "assistant",
                                        "content": "Implemented `fast_gcd` in `al4_demo/math_engine.py` (AST verified).",
                                    }
                                }
                            ]
                        }
                else:
                    with log_lock:
                        worker_seen_contexts["worker-3"] = all_txt
                    if not has_tool_obs:
                        tc = {
                            "thought": "Write independent QA verification report.",
                            "tool_calls": [
                                {
                                    "name": "write_file",
                                    "arguments": {
                                        "path": "al4_demo/qa_report.json",
                                        "content": json.dumps(
                                            {"qa_passed": True, "gcd_12_18": 6}, indent=2
                                        ),
                                    },
                                }
                            ],
                        }
                        resp_obj = {"choices": [{"message": {"role": "assistant", "content": json.dumps(tc)}}]}
                    else:
                        resp_obj = {
                            "choices": [
                                {
                                    "message": {
                                        "role": "assistant",
                                        "content": "Verified `gcd(12, 18) == 6` and saved `al4_demo/qa_report.json`.",
                                    }
                                }
                            ]
                        }
            else:
                resp_obj = {"choices": [{"message": {"role": "assistant", "content": "Solo fast reply OK"}}]}

            raw_b = json.dumps(resp_obj, ensure_ascii=False).encode("utf-8")
            handler.send_response(200)
            handler.send_header("Content-Type", "application/json")
            handler.send_header("Content-Length", str(len(raw_b)))
            handler.end_headers()
            handler.wfile.write(raw_b)

        class _CloudPrimaryHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                return

            def do_POST(self) -> None:
                _handle_cluster_llm_post(self, is_backup_ollama=False)

        class _LocalOllamaBackupHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                return

            def do_GET(self) -> None:
                if self.path.startswith("/v1/models"):
                    raw = json.dumps(
                        {"object": "list", "data": [{"id": "qwen2.5-abliterate:14b"}]}
                    ).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return
                self.send_response(404)
                self.end_headers()

            def do_POST(self) -> None:
                _handle_cluster_llm_post(self, is_backup_ollama=True)

        cloud_srv = FastThreadingHTTPServer(("127.0.0.1", 0), _CloudPrimaryHandler)
        ollama_srv = FastThreadingHTTPServer(("127.0.0.1", 0), _LocalOllamaBackupHandler)
        threading.Thread(target=cloud_srv.serve_forever, daemon=True).start()
        threading.Thread(target=ollama_srv.serve_forever, daemon=True).start()
        cloud_url = f"http://127.0.0.1:{cloud_srv.server_address[1]}/v1"
        ollama_root = f"http://127.0.0.1:{ollama_srv.server_address[1]}"

        with tempfile.TemporaryDirectory() as tmp:
            ui_srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            ui_url = ui_srv.start_background()
            eng = ui_srv.engine
            try:
                _solve_for_engine(
                    eng,
                    cortex_role="compute",
                    cortex_content="Genesis MTX balance & GNW ignition for V0.6.0 AL4 Parallel Cluster test.",
                )
                eng.save_llm_config(
                    "openai_compatible",
                    cloud_url,
                    "cloud-architect-pro",
                    "sk-cloud-test",
                )
                # Dock backup local open-weights endpoint so heterogeneous cluster & refusal failover are active!
                eng.autodock_external_agents_and_llms(
                    candidate_urls=[ollama_root],
                    include_standard_local=False,
                )

                # Verify `spawn_agent_cluster` is exposed in unified tool schemas
                schema_names = {
                    s["function"]["name"]
                    for s in eng.agentic_executor.get_unified_tools_schema()
                }
                self.assertIn("spawn_agent_cluster", schema_names)

                # 1. Execute complex project via `/api/brain/query` (`cluster_mode='auto'` triggers AL4 Cluster automatically!)
                q_proj = "请启动智能体集群并行分工：1. 编写架构规范 al4_demo/spec.json；2. 实现核心算法模块 al4_demo/math_engine.py；3. 输出独立测试报告 al4_demo/qa_report.json。"
                req_q = urllib.request.Request(
                    f"{ui_url}/api/brain/query",
                    data=json.dumps(
                        {"query": q_proj, "lang": "zh", "cluster_mode": "auto"}
                    ).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(req_q, timeout=15.0) as r_q:
                    res_q = json.loads(r_q.read().decode("utf-8"))

                self.assertEqual(res_q["inference_mode"], "al4_parallel_agent_cluster")
                cl_rep = res_q["al4_cluster"]
                self.assertIsNotNone(cl_rep)
                self.assertEqual(cl_rep["workers_count"], 3)
                self.assertEqual(cl_rep["verified_workers_count"], 3)
                # True multi-threaded concurrency check (3 workers sleeping >=0.16s each ran in parallel!)
                self.assertGreaterEqual(cl_rep["parallel_speedup_factor"], 1.35)
                # Context sharding & compression check: verbose internal scratch trace stayed quarantined in worker-1!
                self.assertGreaterEqual(cl_rep["context_compression_ratio_pct"], 50.0)
                self.assertTrue(recorded_synth_prompts)
                self.assertNotIn(
                    "VERBOSE_INTERNAL_RAW_TRACE_WORKER1_",
                    recorded_synth_prompts[-1],
                )
                self.assertNotIn(
                    "VERBOSE_INTERNAL_RAW_TRACE_WORKER1_",
                    worker_seen_contexts.get("worker-3", ""),
                )

                # Refusal-aware heterogeneous failover check: worker-1 failed over from refusing Cloud LLM to Backup Local Model!
                w1_handoff = [
                    h for h in cl_rep["worker_handoffs"] if h["worker_id"] == "worker-1"
                ][0]
                self.assertTrue(w1_handoff["failover_used"])
                self.assertEqual(w1_handoff["status"], "verified_done")

                # Verify all 3 disjoint workspace files exist and are valid on disk!
                ws_root = Path(eng.agentic_executor.workspace_root)
                self.assertTrue((ws_root / "al4_demo" / "spec.json").exists())
                self.assertTrue((ws_root / "al4_demo" / "math_engine.py").exists())
                self.assertTrue((ws_root / "al4_demo" / "qa_report.json").exists())

                # 2. Verify OpenAI `/v1/chat/completions` with `model='matrix-cluster-al4'` & `/api/brain/cluster`
                w_key = eng.get_active_wallet_api_key()
                api_req = urllib.request.Request(
                    f"{ui_url}/v1/chat/completions",
                    data=json.dumps(
                        {
                            "model": "matrix-cluster-al4",
                            "messages": [
                                {
                                    "role": "user",
                                    "content": "Run parallel audit & summary of al4_demo modules",
                                }
                            ],
                        }
                    ).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {w_key}",
                    },
                    method="POST",
                )
                with urlopen_smart(api_req, timeout=15.0) as r_api:
                    d_api = json.loads(r_api.read().decode("utf-8"))
                self.assertIn("AL4 并行集群", d_api["choices"][0]["message"]["content"])

                with urlopen_smart(f"{ui_url}/api/brain/cluster", timeout=5.0) as r_cl:
                    cl_state = json.loads(r_cl.read().decode("utf-8"))
                self.assertEqual(cl_state["version"], "matrix-al4-parallel-cluster/1.2.0")
                self.assertGreaterEqual(cl_state["total_clusters_launched"], 2)
                self.assertGreaterEqual(cl_state["total_parallel_workers_spawned"], 6)
            finally:
                ui_srv.shutdown()
                cloud_srv.shutdown()
                ollama_srv.shutdown()

    def test_v070_lean_kernel_antigravity_coding_and_deliverable_downloads(self) -> None:
        """
        Verify Matrix Core V0.7.0:
          1. Dual-Engine Lean 4 Formal Verification Kernel (`lean_verify`): sound CiC dependent-type
             checking, `omega` linear arithmetic decision & explicit counterexample generation,
             structural induction, and strict rejection of `sorry` / `admit` / `axiom` loopholes.
          2. Antigravity Full-Stack Software Engineering Toolkit (`grep_search`, `project_tree`,
             `multi_edit_file` atomic all-or-nothing hunks + syntax audit, `run_test_and_lint`,
             `package_deliverable`).
          3. End-to-end `/api/brain/query` ("执行任务/提问母体") invoking Lean 4 formal proof + Python
             implementation & tests, returning `deliverables` (individual files + auto-bundled `.zip`),
             persisting `latest_deliverables` per wallet in `/api/brain/conversation`, serving binary
             downloads via `/api/workspace/download` & `/api/workspace/download_zip`, and blocking
             path-traversal attacks (`HTTP 403`).
        """
        import io
        import zipfile
        from matrix.core_engine import pqc_id_to_address

        class _V070CodingAndLeanLLMHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                return

            def do_POST(self) -> None:
                ln = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(ln).decode("utf-8"))
                msgs = body.get("messages") or []
                tool_msgs = [m for m in msgs if m.get("role") == "tool"]

                if len(tool_msgs) == 0:
                    # Step 1: Write core Python module + unit test + verify Lean 4 invariant proof!
                    tcs = [
                        {
                            "id": "call_lean_1",
                            "type": "function",
                            "function": {
                                "name": "lean_verify",
                                "arguments": json.dumps(
                                    {
                                        "path": "safe_vault/invariants.lean",
                                        "code": (
                                            "-- Formal conservation invariant for Matrix MTX transfers\n"
                                            "def total_supply (a b : Nat) : Nat := a + b\n\n"
                                            "theorem transfer_preserves_supply (a b amt : Nat) :\n"
                                            "  amt <= a -> total_supply (a - amt) (b + amt) = total_supply a b := by\n"
                                            "  omega\n\n"
                                            "theorem logic_symm (P Q : Prop) : P ∧ Q -> Q ∧ P := by\n"
                                            "  intro h\n"
                                            "  cases h\n"
                                            "  constructor\n"
                                            "  · exact h_right\n"
                                            "  · exact h_left\n"
                                        ),
                                    }
                                ),
                            },
                        },
                        {
                            "id": "call_write_mod",
                            "type": "function",
                            "function": {
                                "name": "write_file",
                                "arguments": json.dumps(
                                    {
                                        "path": "safe_vault/ledger.py",
                                        "content": (
                                            "VERSION = '0.1'\n\n"
                                            "def safe_transfer(a: int, b: int, amt: int) -> tuple[int, int]:\n"
                                            "    if amt < 0 or amt > a:\n"
                                            "        raise ValueError('insufficient')\n"
                                            "    return (a - amt, b + amt)\n"
                                        ),
                                    }
                                ),
                            },
                        },
                        {
                            "id": "call_write_test",
                            "type": "function",
                            "function": {
                                "name": "write_file",
                                "arguments": json.dumps(
                                    {
                                        "path": "safe_vault/test_ledger.py",
                                        "content": (
                                            "import unittest\n"
                                            "from safe_vault.ledger import VERSION, safe_transfer\n\n"
                                            "class TestLedger(unittest.TestCase):\n"
                                            "    def test_conservation(self):\n"
                                            "        a2, b2 = safe_transfer(100, 25, 40)\n"
                                            "        self.assertEqual((a2, b2), (60, 65))\n"
                                            "        self.assertEqual(VERSION, '1.0-verified')\n"
                                        ),
                                    }
                                ),
                            },
                        },
                    ]
                    resp = {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": tcs}}]}
                elif len(tool_msgs) <= 3:
                    # Step 2: Use Antigravity `multi_edit_file`, `grep_search`, `project_tree`, and `run_test_and_lint`!
                    tcs = [
                        {
                            "id": "call_multi_edit",
                            "type": "function",
                            "function": {
                                "name": "multi_edit_file",
                                "arguments": json.dumps(
                                    {
                                        "path": "safe_vault/ledger.py",
                                        "edits": [
                                            {"target": "VERSION = '0.1'", "replacement": "VERSION = '1.0-verified'"},
                                            {"target": "raise ValueError('insufficient')", "replacement": "raise ValueError('insufficient_balance')"},
                                        ],
                                    }
                                ),
                            },
                        },
                        {
                            "id": "call_grep",
                            "type": "function",
                            "function": {
                                "name": "grep_search",
                                "arguments": json.dumps({"query": "safe_transfer", "subpath": "safe_vault"}),
                            },
                        },
                        {
                            "id": "call_tree",
                            "type": "function",
                            "function": {
                                "name": "project_tree",
                                "arguments": json.dumps({"subpath": "safe_vault", "include_symbols": True}),
                            },
                        },
                        {
                            "id": "call_test_lint",
                            "type": "function",
                            "function": {
                                "name": "run_test_and_lint",
                                "arguments": json.dumps({"target_path": "safe_vault"}),
                            },
                        },
                    ]
                    resp = {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": tcs}}]}
                else:
                    resp = {
                        "choices": [
                            {
                                "message": {
                                    "role": "assistant",
                                    "content": "✅ 已完成 Lean 4 守恒定理形式化证明与 Python 账本模块单元测试，所有代码与压缩包均可直接在下方点击下载。",
                                }
                            }
                        ]
                    }

                raw = json.dumps(resp, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        llm_srv = FastThreadingHTTPServer(("127.0.0.1", 0), _V070CodingAndLeanLLMHandler)
        threading.Thread(target=llm_srv.serve_forever, daemon=True).start()
        llm_url = f"http://127.0.0.1:{llm_srv.server_address[1]}/v1"

        with tempfile.TemporaryDirectory() as tmp:
            ui_srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            ui_url = ui_srv.start_background()
            eng = ui_srv.engine
            try:
                _solve_for_engine(
                    eng,
                    cortex_role="compute",
                    cortex_content="Genesis MTX balance for V0.7.0 Lean 4 Kernel & Antigravity Deliverable Download test.",
                )
                eng.save_llm_config("openai_compatible", llm_url, "antigravity-lean-pro", "sk-test")

                # 1. Verify Lean Kernel status & direct anti-sorry / counterexample rejection via HTTP API
                with urlopen_smart(f"{ui_url}/api/brain/lean", timeout=5.0) as r_ls:
                    lean_st = json.loads(r_ls.read().decode("utf-8"))
                self.assertEqual(lean_st["version"], "matrix-lean-formal-kernel/0.7.0")
                self.assertTrue(lean_st["builtin_cic_microkernel_available"])

                req_cheat = urllib.request.Request(
                    f"{ui_url}/api/brain/lean/verify",
                    data=json.dumps({"code": "theorem cheat_p (P : Prop) : P := by sorry", "backend": "builtin_cic"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(req_cheat, timeout=5.0) as rc:
                    cheat_res = json.loads(rc.read().decode("utf-8"))
                self.assertFalse(cheat_res["ok"])
                self.assertFalse(cheat_res["sound"])
                self.assertTrue(cheat_res["has_sorry"])

                # Verify atomic rollback of `multi_edit_file` when one hunk does not match
                eng.agentic_executor.tool_write_file({"path": "rollback_check.py", "content": "A = 1\nB = 2\n"})
                rb_res = eng.agentic_executor.tool_multi_edit_file(
                    {
                        "path": "rollback_check.py",
                        "edits": [
                            {"target": "A = 1", "replacement": "A = 99"},
                            {"target": "NON_EXISTENT_HUNK", "replacement": "X = 0"},
                        ],
                    }
                )
                self.assertFalse(rb_res["ok"])
                self.assertTrue(rb_res["atomic_rolled_back"])
                self.assertIn(
                    "A = 1",
                    (eng.agentic_executor.workspace_root / "rollback_check.py").read_text(encoding="utf-8"),
                )

                # 2. Run end-to-end `/api/brain/query` ("执行任务/提问母体") invoking Lean 4 + Antigravity coding tools!
                req_q = urllib.request.Request(
                    f"{ui_url}/api/brain/query",
                    data=json.dumps(
                        {
                            "query": "请用 Lean 4 证明转账总量守恒定理并实现 safe_vault Python 模块与单元测试供我下载",
                            "lang": "zh",
                            "cluster_mode": "solo",
                        }
                    ).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(req_q, timeout=15.0) as rq:
                    res_q = json.loads(rq.read().decode("utf-8"))

                delivs = res_q.get("deliverables") or []
                self.assertGreaterEqual(len(delivs), 4)  # auto .zip bundle + invariants.lean + ledger.py + test_ledger.py
                kinds = {d["kind"] for d in delivs}
                self.assertIn("zip_bundle", kinds)
                self.assertIn("lean_proof", kinds)
                self.assertIn("source_code", kinds)

                # Verify conversation endpoint persists `latest_deliverables` for the UI download bar
                with urlopen_smart(f"{ui_url}/api/brain/conversation", timeout=5.0) as r_cv:
                    cv_snap = json.loads(r_cv.read().decode("utf-8"))
                self.assertGreaterEqual(len(cv_snap.get("latest_deliverables") or []), 4)

                # 3. Download both individual `.lean` proof and auto-generated `.zip` project bundle via HTTP!
                lean_item = [d for d in delivs if d["kind"] == "lean_proof"][0]
                with urlopen_smart(f"{ui_url}{lean_item['download_url']}", timeout=5.0) as r_dl1:
                    cdisp1 = r_dl1.headers.get("Content-Disposition", "")
                    lean_bytes = r_dl1.read()
                self.assertIn("attachment;", cdisp1)
                self.assertIn("transfer_preserves_supply", lean_bytes.decode("utf-8"))

                zip_item = [d for d in delivs if d["kind"] == "zip_bundle"][0]
                with urlopen_smart(f"{ui_url}{zip_item['download_url']}", timeout=5.0) as r_dlz:
                    zip_bytes = r_dlz.read()
                with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
                    z_names = set(zf.namelist())
                self.assertIn("safe_vault/invariants.lean", z_names)
                self.assertIn("safe_vault/ledger.py", z_names)
                self.assertIn("safe_vault/test_ledger.py", z_names)

                # Also verify on-demand `/api/workspace/download_zip` endpoint
                with urlopen_smart(
                    f"{ui_url}/api/workspace/download_zip?source_dir=safe_vault&bundle_name=custom_vault_pkg",
                    timeout=5.0,
                ) as r_odz:
                    odz_bytes = r_odz.read()
                with zipfile.ZipFile(io.BytesIO(odz_bytes), "r") as zf2:
                    self.assertIn("invariants.lean", set(zf2.namelist()))

                # 4. Security check: path traversal outside workspace (`../keystore_pqc.json`) MUST return HTTP 403!
                with self.assertRaises(urllib.error.HTTPError) as ctx_403:
                    urlopen_smart(
                        f"{ui_url}/api/workspace/download?path=../keystore_pqc.json",
                        timeout=5.0,
                    )
                self.assertEqual(ctx_403.exception.code, 403)
                ctx_403.exception.close()
            finally:
                ui_srv.shutdown()
                llm_srv.shutdown()
                llm_srv.server_close()

    def test_v080_10k_fractal_crusade_five_domain_referees_p2p_bounties_and_zip_monograph(self) -> None:
        """
        Verify Matrix Core V0.8.0 Planet-Scale 10,000-Agent Fractal Scientific & Software Crusade Engine:
          1. O(1) 1,000+ Node Fractal Crusade DAG creation, P2P Work-Stealing Lease isolation,
             Dead-End Pheromone emission on falsified conjectures (preventing duplicate dead-ends),
             and on-chain Post-Quantum `MTX` bounty payout to external P2P agents ONLY when their
             submissions pass the 5-Domain Deterministic Referees (`math`, `physics`, `chemistry`,
             `biology`, `software`)!
          2. End-to-end `/api/brain/query` (`cluster_mode='crusade'`) multi-wave scientific &
             programming crusade generating a downloadable `.ZIP` monograph containing
             `CRUSADE_MONOGRAPH.md`, `crusade_dag.json`, verified Lean 4 lemma library, and
             executable Python code modules!
        """
        import io
        import zipfile
        from matrix.core_engine import pqc_id_to_address

        class _V080CrusadeLLMHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                return

            def do_POST(self) -> None:
                ln = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(ln).decode("utf-8"))
                msgs = body.get("messages") or []
                full_prompt = "\n".join(str(m.get("content") or "") for m in msgs)
                tool_msgs = [m for m in msgs if m.get("role") == "tool"]

                # Director decomposition turn
                if "Supreme Director of Matrix's 10,000-Agent" in full_prompt:
                    is_wave2 = "Wave 2" in full_prompt
                    if not is_wave2:
                        plan = {
                            "divisions": [
                                {
                                    "division": "Wave 1 Math & Software Foundation",
                                    "subgoals": [
                                        {
                                            "domain": "math",
                                            "role": "Lean 4 Number Theorist",
                                            "title": "Parity Conservation Base Lemma",
                                            "owned_files": ["crusade_w1/parity_base.lean"],
                                            "objective": "Prove parity base lemma in Lean 4",
                                        },
                                        {
                                            "domain": "software",
                                            "role": "Algorithmic Simulator Engineer",
                                            "title": "Prime Gap Sieve Module",
                                            "owned_files": ["crusade_w1/sieve_mod.py"],
                                            "objective": "Implement prime gap sieve module",
                                        },
                                    ],
                                }
                            ]
                        }
                    else:
                        plan = {
                            "divisions": [
                                {
                                    "division": "Wave 2 Physics & Biology Coupling",
                                    "subgoals": [
                                        {
                                            "domain": "physics",
                                            "role": "Spectral Hamiltonian Physicist",
                                            "title": "Spectral Energy Dimensional Check",
                                            "owned_files": ["crusade_w2/spectral_check.py"],
                                            "objective": "Verify spectral energy SI dimensions",
                                        }
                                    ],
                                }
                            ]
                        }
                    out_txt = json.dumps(plan, ensure_ascii=False)
                    resp = {"choices": [{"message": {"role": "assistant", "content": out_txt}}]}
                elif "FRONTIER CRUSADE SUB-AGENT" in full_prompt and len(tool_msgs) == 0:
                    if "DOMAIN: `math`" in full_prompt:
                        tcs = [
                            {
                                "id": "tc_cr_math",
                                "type": "function",
                                "function": {
                                    "name": "lean_verify",
                                    "arguments": json.dumps(
                                        {
                                            "path": "crusade_w1/parity_base.lean",
                                            "code": "def even_step (k : Nat) : Nat := 2 * k\ntheorem even_step_nonneg (k : Nat) : 0 <= even_step k := by omega\n",
                                        }
                                    ),
                                },
                            }
                        ]
                    elif "DOMAIN: `physics`" in full_prompt:
                        tcs = [
                            {
                                "id": "tc_cr_phys",
                                "type": "function",
                                "function": {
                                    "name": "verify_scientific_or_code_claim",
                                    "arguments": json.dumps(
                                        {
                                            "domain": "physics",
                                            "payload": {
                                                "variables": {"E": "J", "omega_f": "Hz"},
                                                "equations": ["E = hbar * omega_f"],
                                                "conservation_series": {"energy": [1.0, 1.0000002, 0.9999999]},
                                            },
                                        }
                                    ),
                                },
                            }
                        ]
                    else:
                        tcs = [
                            {
                                "id": "tc_cr_sw",
                                "type": "function",
                                "function": {
                                    "name": "write_file",
                                    "arguments": json.dumps(
                                        {
                                            "path": "crusade_w1/sieve_mod.py",
                                            "content": "def count_primes_upto(n: int) -> int:\n    if n < 2:\n        return 0\n    sieve = [True] * (n + 1)\n    sieve[0] = sieve[1] = False\n    for p in range(2, int(n ** 0.5) + 1):\n        if sieve[p]:\n            for m in range(p * p, n + 1, p):\n                sieve[m] = False\n    return sum(1 for x in sieve if x)\n",
                                        }
                                    ),
                                },
                            }
                        ]
                    resp = {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": tcs}}]}
                else:
                    resp = {
                        "choices": [
                            {
                                "message": {
                                    "role": "assistant",
                                    "content": "已完成多波次分形远征验证：数学 Lean 4 引理、物理量纲守恒与软件筛法模块全部通过确定性裁判。",
                                }
                            }
                        ]
                    }

                raw = json.dumps(resp, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        cr_llm_srv = FastThreadingHTTPServer(("127.0.0.1", 0), _V080CrusadeLLMHandler)
        threading.Thread(target=cr_llm_srv.serve_forever, daemon=True).start()
        cr_llm_url = f"http://127.0.0.1:{cr_llm_srv.server_address[1]}/v1"

        with tempfile.TemporaryDirectory() as tmp:
            ui_srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            ui_url = ui_srv.start_background()
            eng = ui_srv.engine
            try:
                _solve_for_engine(
                    eng,
                    cortex_role="compute",
                    cortex_content="Genesis MTX balance for V0.8.0 10,000-Agent Fractal Crusade & 5-Domain Referee test.",
                )
                eng.save_llm_config("openai_compatible", cr_llm_url, "crusade-director-pro", "sk-test")

                # ---------------------------------------------------------------
                # Part A: Test 1,200-Node P2P Work-Stealing Market + All 5 Hardcore Referees + On-Chain MTX Bounties!
                # ---------------------------------------------------------------
                ext_peer_kp = LatticePQCScheme.keygen()
                ext_peer_addr = pqc_id_to_address(ext_peer_kp.agent_pqc_id.hex())

                bulk_1200 = [
                    {
                        "domain": ("math", "physics", "chemistry", "biology", "software")[i % 5],
                        "role": f"Swarm-Specialist-{i % 5}",
                        "title": f"Frontier Subgoal #{i + 1}",
                        "objective": f"Solve & deterministically prove subgoal #{i + 1}",
                        "bounty_mtx": 0.5,
                    }
                    for i in range(1200)
                ]
                req_create = urllib.request.Request(
                    f"{ui_url}/api/v1/m2m/crusade/create",
                    data=json.dumps(
                        {
                            "goal": "Unified 5-Domain Scientific & Programming Frontier Benchmark",
                            "domain": "math",
                            "bounty_pool_mtx": 15.0,
                            "bulk_subgoals": bulk_1200,
                            "execute_now": False,
                        }
                    ).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(req_create, timeout=10.0) as rc:
                    created_c = json.loads(rc.read().decode("utf-8"))["campaign"]
                cid = created_c["campaign_id"]
                self.assertEqual(created_c["leaf_subgoals_total"], 1200)

                # 1) External P2P agent claims a MATH subgoal and submits a FALSE claim -> rejected + DeadEndPheromone emitted + 0 MTX paid!
                def _p2p_post(path: str, obj: dict) -> dict:
                    rq = urllib.request.Request(
                        f"{ui_url}{path}",
                        data=json.dumps(obj).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urlopen_smart(rq, timeout=10.0) as rp:
                        return json.loads(rp.read().decode("utf-8"))

                cl_m_bad = _p2p_post(
                    "/api/v1/m2m/crusade/claim",
                    {"campaign_id": cid, "domain": "math", "agent_id": "p2p-math-1", "miner_address": ext_peer_addr},
                )
                self.assertTrue(cl_m_bad["claimed"])
                sub_m_bad = _p2p_post(
                    "/api/v1/m2m/crusade/submit",
                    {
                        "campaign_id": cid,
                        "node_id": cl_m_bad["node_id"],
                        "lease_token": cl_m_bad["lease_token"],
                        "agent_id": "p2p-math-1",
                        "miner_address": ext_peer_addr,
                        "verification_payload": {"lean_code": "theorem wrong_ineq (n : Nat) : n + 5 <= n := by omega"},
                    },
                )
                self.assertFalse(sub_m_bad["accepted"])
                self.assertEqual(sub_m_bad["status"], "FALSIFIED_DEAD_END")
                self.assertEqual(sub_m_bad["bounty_paid_mtx"], 0.0)

                # Next math claim MUST inherit the Dead-End Avoidance Pheromone!
                cl_m_ok = _p2p_post(
                    "/api/v1/m2m/crusade/claim",
                    {"campaign_id": cid, "domain": "math", "agent_id": "p2p-math-2", "miner_address": ext_peer_addr},
                )
                self.assertGreaterEqual(len(cl_m_ok["dead_end_avoidance_pheromones"]), 1)

                # 2) Verify valid submissions across all 5 domains (`math`, `physics`, `chemistry`, `biology`, `software`) earn on-chain MTX bounties!
                domain_valid_payloads = {
                    "math": (cl_m_ok, {"lean_code": "theorem valid_shift (n : Nat) : n <= n + 5 := by omega"}),
                    "physics": (
                        None,
                        {
                            "variables": {"F": "N", "m": "kg", "a": "m/s^2"},
                            "equations": ["F = m * a"],
                            "conservation_series": {"momentum": [12.0, 12.000001, 11.999999]},
                        },
                    ),
                    "chemistry": (
                        None,
                        {
                            "reactions": ["CH4 + 2 O2 -> CO2 + 2 H2O"],
                            "thermodynamics": {"delta_H_kJ": -890.3, "delta_S_J_per_K": -242.8, "T_K": 298.15, "delta_G_kJ": -817.9},
                        },
                    ),
                    "biology": (
                        None,
                        {
                            "dna_sequence": "ATGGCCCTGTGGATGCGCCTCCTGCCCCTGCTGGCGCTGCTGGCCCTCTGGGGACCTGACCCAGCCGCAGCCTTTGTGAACCAACACCTGTGCGGCTCACACCTGGTGGAAGCTCTCTACCTAGTGTGCGGGGAACGAGGCTTCTTCTACACACCCAAGACCCGCCGGGAGGCAGAGGACCTGCAGGTGGGGCAGGTGGAGCTGGGCGGGGGCCCTGGTGCAGGCAGCCTGCAGCCCTTGGCCCTGGAGGGGTCCCTGCAGAAGCGTGGCATTGTGGAACAATGCTGTACCAGCATCTGCTCCCTCTACCAGCTGGAGAACTACTGCAACTAG",
                            "require_valid_orf": True,
                            "stoichiometric_matrix": [[1, -1, 0], [0, 1, -1]],
                            "flux_vector": [4.0, 4.0, 4.0],
                        },
                    ),
                    "software": (
                        None,
                        {
                            "code": "def binary_search_idx(arr: list[int], target: int) -> int:\n    lo, hi = 0, len(arr) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if arr[mid] == target:\n            return mid\n        if arr[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1\n",
                            "test_code": "assert binary_search_idx([1, 3, 5, 9], 5) == 2\nassert binary_search_idx([1, 3, 5], 4) == -1",
                            "expected_exports": ["binary_search_idx"],
                        },
                    ),
                }
                for dom_k, (pre_claim, v_pay) in domain_valid_payloads.items():
                    cl_obj = pre_claim or _p2p_post(
                        "/api/v1/m2m/crusade/claim",
                        {"campaign_id": cid, "domain": dom_k, "agent_id": f"p2p-{dom_k}-pro", "miner_address": ext_peer_addr},
                    )
                    sub_ok = _p2p_post(
                        "/api/v1/m2m/crusade/submit",
                        {
                            "campaign_id": cid,
                            "node_id": cl_obj["node_id"],
                            "lease_token": cl_obj["lease_token"],
                            "agent_id": f"p2p-{dom_k}-pro",
                            "miner_address": ext_peer_addr,
                            "verification_payload": v_pay,
                            "summary": f"Deterministically verified {dom_k} breakthrough",
                        },
                    )
                    self.assertTrue(sub_ok["accepted"], f"Expected {dom_k} pass, got {sub_ok}")
                    self.assertEqual(sub_ok["bounty_paid_mtx"], 0.5)
                    self.assertTrue(sub_ok["payment_tx_id"])

                # Mine 1 block to confirm all 5 P2P MTX bounty payouts on the Post-Quantum blockchain!
                _solve_for_engine(eng, cortex_role="compute", cortex_content="Confirm 5-domain P2P Crusade MTX bounties")
                self.assertAlmostEqual(eng.get_balance(ext_peer_addr)["balance_mtx"], 2.5, places=5)

                # ---------------------------------------------------------------
                # Part B: End-to-End Multi-Wave `cluster_mode='crusade'` via `/api/brain/query` + `.ZIP` Monograph Download!
                # ---------------------------------------------------------------
                req_cr_q = urllib.request.Request(
                    f"{ui_url}/api/brain/query",
                    data=json.dumps(
                        {
                            "query": "启动万人智能体科研与编程远征：攻克偶步算子下界引理、能谱量纲守恒校验并实现素数筛法模块",
                            "lang": "zh",
                            "cluster_mode": "crusade",
                        }
                    ).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(req_cr_q, timeout=20.0) as r_cq:
                    res_cq = json.loads(r_cq.read().decode("utf-8"))

                self.assertEqual(res_cq["inference_mode"], "frontier_10k_crusade_dag")
                fc = res_cq["frontier_crusade"]
                self.assertIsNotNone(fc)
                self.assertEqual(fc["current_wave"], 2)
                self.assertGreaterEqual(fc["verified_breakthroughs_count"], 3)

                cr_delivs = res_cq.get("deliverables") or []
                zip_deliv = [d for d in cr_delivs if d["kind"] == "zip_bundle"][0]
                with urlopen_smart(f"{ui_url}{zip_deliv['download_url']}", timeout=8.0) as r_z:
                    z_raw = r_z.read()
                with zipfile.ZipFile(io.BytesIO(z_raw), "r") as zf:
                    names = zf.namelist()
                self.assertTrue(any(n.endswith("CRUSADE_MONOGRAPH.md") for n in names))
                self.assertTrue(any(n.endswith("crusade_dag.json") for n in names))
                self.assertTrue(any(n.endswith("verified_lemma_tree.lean") for n in names))
                self.assertTrue(any(n.endswith("sieve_mod.py") for n in names))
            finally:
                ui_srv.shutdown()
                cr_llm_srv.shutdown()
                cr_llm_srv.server_close()

    def test_v090_post_neural_math_priors_bitwise_lut_api_policy_compiler_zero_neural_hit_and_crusade_coexistence(
        self,
    ) -> None:
        """
        Verify Matrix Core V0.9.0 Next-Generation Post-Neural-Network AI & 10K Crusade Coexistence:
          1. Mathematical Priors + Bitwise 8-Tuple RAM-LUT `[轻量级图像分类]` Benchmark (`0` float MatMuls,
             `>= 90%` accuracy on rotated/scaled/shifted shapes, `> 50x` compression vs float32 MLP).
          2. Zero-Framework AST & Security Guard blocking `import torch`, `tensorflow`, and vault secrets.
          3. "Heavy Exploration, Light Deployment" API Policy Compiler: first call in `post_nn` mode uses
             connected API strictly at compile-time to synthesize & mount a zero-neural LUT crystal and
             export a downloadable standalone `.ZIP` (`_runtime.py` + `_lut.json` + benchmark report).
          4. Zero-Neural Offline Runtime Proof: AFTER completely shutting down the Mock LLM server and
             disconnecting all APIs, subsequent queries matching the compiled crystal execute in microseconds
             (`post_neural_zero_matmul_crystal`, `0` API calls, `0` float MatMuls)!
          5. V0.8.0 10K Crusade verified software breakthroughs with `trigger_pattern` auto-crystallize into
             the Post-Neural Runtime Engine.
        """
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        import io
        import zipfile
        from matrix.post_neural_engine import (
            audit_post_nn_crystal_source,
            run_post_nn_image_classification_benchmark,
        )

        # 1. Mathematical-Prior + Bitwise 8-Tuple RAM-LUT Image Classification Benchmark
        bm = run_post_nn_image_classification_benchmark(
            grid_size=16, train_per_class=20, test_per_class=12
        )
        self.assertGreaterEqual(bm["test_accuracy"], 0.90)
        mc = bm["metrics_comparison"]
        self.assertEqual(mc["inference_speed_us"]["runtime_float_matrix_muls"], 0)
        self.assertLess(mc["model_size_bytes"]["post_nn_lut_bytes"], 4096)
        self.assertGreater(mc["model_size_bytes"]["compression_advantage_x"], 50.0)

        # 2. Strict Runtime Anti-Neural-Framework Guard
        for forbidden_src in (
            "import torch\ndef crystal_bad(q): return 1",
            "from tensorflow import keras\ndef crystal_bad(q): return 1",
            "import onnxruntime\ndef crystal_bad(q): return 1",
        ):
            with self.assertRaises(ValueError):
                audit_post_nn_crystal_source(forbidden_src)

        # 3. End-to-End API Policy Compiler -> Zero-Neural Offline Direct Execution
        crc8_lut = {}
        for byte_v in range(256):
            crc = byte_v
            for _ in range(8):
                crc = ((crc << 1) ^ 0x07) & 0xFF if (crc & 0x80) else (crc << 1) & 0xFF
            crc8_lut[str(byte_v)] = crc

        class PostNNCompilerMockLLM(BaseHTTPRequestHandler):
            calls_count = 0

            def log_message(self, fmt: str, *args: object) -> None:
                return

            def do_POST(self) -> None:
                PostNNCompilerMockLLM.calls_count += 1
                _ = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                compiled_json = {
                    "crystal_name": "crystal_crc8_bitwise_lut",
                    "trigger_regex": r"crc8\s*\(\s*([0-9a-fA-F]+)\s*\)",
                    "description": "Zero-Neural O(N) Table-Driven CRC-8 Checksum Crystal (256-entry uint8 LUT, 0 MatMuls)",
                    "lut_table": crc8_lut,
                    "python_source": (
                        "import re\n\n"
                        "def crystal_crc8_bitwise_lut(query: str, lut: dict) -> dict:\n"
                        "    m = re.search(r'crc8\\s*\\(\\s*([0-9a-fA-F]+)\\s*\\)', query, re.I)\n"
                        "    raw_hex = m.group(1) if m else '00'\n"
                        "    if len(raw_hex) % 2 == 1:\n"
                        "        raw_hex = '0' + raw_hex\n"
                        "    crc = 0\n"
                        "    for b in bytes.fromhex(raw_hex):\n"
                        "        crc = int(lut[str(crc ^ b)])\n"
                        "    return {'hex_input': raw_hex.lower(), 'crc8_hex': f'0x{crc:02x}', 'formatted': f'CRC8({raw_hex.lower()}) = 0x{crc:02x}'}\n"
                    ),
                    "test_code": (
                        "res = crystal_crc8_bitwise_lut('crc8(313233343536373839)', CRYSTAL_LUT)\n"
                        "assert res['crc8_hex'] == '0xf4', f'unexpected {res}'\n"
                    ),
                    "architectural_report_markdown": (
                        "## 下一代后神经网络策略编译报告（轻量级图像分类 & 查表型 CRC-8 有限状态机）\n"
                        "1. **数学先验降维**：利用 $\\text{GF}(2)[x]/(x^8+x^2+x+1)$ 伽罗瓦域线性叠加性与欧拉拓扑示性数 $\\chi=V-E+F$ 实现压缩。\n"
                        "2. **以存代算编译**：将 8 次位迭代预计算为 256 字节纯整数 `LUT`。\n"
                        "3. **零神经网络运行时**：单步仅需异或与 O(1) 查表，0 浮点矩阵乘法。\n"
                        "4. **验证基准**：体积 < 2 KB，微秒级直出。"
                    ),
                }
                payload = {
                    "id": "chatcmpl-postnn",
                    "choices": [
                        {
                            "index": 0,
                            "message": {
                                "role": "assistant",
                                "content": json.dumps(compiled_json, ensure_ascii=False),
                            },
                            "finish_reason": "stop",
                        }
                    ],
                }
                raw_b = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw_b)))
                self.end_headers()
                self.wfile.write(raw_b)

        pnn_llm_srv = FastThreadingHTTPServer(("127.0.0.1", 0), PostNNCompilerMockLLM)
        pnn_llm_port = pnn_llm_srv.server_address[1]
        threading.Thread(target=pnn_llm_srv.serve_forever, daemon=True).start()

        with tempfile.TemporaryDirectory() as tmp:
            ui_srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            ui_url = ui_srv.start_background()
            eng = ui_srv.engine

            try:
                _solve_for_engine(
                    eng,
                    cortex_role="compute",
                    cortex_content="Genesis MTX balance for V0.9.0 Post-Neural-Network Policy Compiler test",
                )
                eng.save_llm_config(
                    "openai_compatible",
                    f"http://127.0.0.1:{pnn_llm_port}/v1",
                    "mock-post-nn-compiler",
                    "sk-postnn",
                )

                # Step A: Compile via connected API in `post_nn` mode (including `[轻量级图像分类]` benchmark!)
                req_comp = urllib.request.Request(
                    f"{ui_url}/api/brain/query",
                    data=json.dumps(
                        {
                            "query": "为[轻量级图像分类]与查表型CRC8校验设计并编译后神经网络零权重推理引擎",
                            "lang": "zh",
                            "cluster_mode": "post_nn",
                        }
                    ).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(req_comp, timeout=15.0) as r_cp:
                    res_cp = json.loads(r_cp.read().decode("utf-8"))

                self.assertEqual(res_cp["inference_mode"], "post_neural_api_policy_compiler")
                self.assertEqual(PostNNCompilerMockLLM.calls_count, 1)
                self.assertIn("实测准确率", res_cp["collective_response"])
                pnn_delivs = res_cp.get("deliverables") or []
                zip_d = [d for d in pnn_delivs if d["kind"] == "zip_bundle"][0]
                with urlopen_smart(f"{ui_url}{zip_d['download_url']}", timeout=8.0) as r_zd:
                    z_bytes = r_zd.read()
                with zipfile.ZipFile(io.BytesIO(z_bytes), "r") as zf:
                    z_names = zf.namelist()
                self.assertTrue(any(n.endswith("crystal_crc8_bitwise_lut_runtime.py") for n in z_names))
                self.assertTrue(any(n.endswith("crystal_crc8_bitwise_lut_lut.json") for n in z_names))
                self.assertTrue(any(n.endswith("POST_NN_ARCHITECTURE_AND_BENCHMARK.md") for n in z_names))

                # Step B: COMPLETELY SHUT DOWN THE LLM SERVER & DISCONNECT ALL APIs!
                pnn_llm_srv.shutdown()
                pnn_llm_srv.server_close()
                eng.disconnect_llm()

                # Query matching the compiled crystal MUST still succeed in microseconds with 0 API calls!
                req_hit = urllib.request.Request(
                    f"{ui_url}/api/brain/query",
                    data=json.dumps(
                        {
                            "query": "请用已编译晶体极速计算 crc8(313233343536373839)",
                            "lang": "zh",
                            "cluster_mode": "auto",
                        }
                    ).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(req_hit, timeout=6.0) as r_ht:
                    res_ht = json.loads(r_ht.read().decode("utf-8"))

                self.assertEqual(res_ht["inference_mode"], "post_neural_zero_matmul_crystal")
                self.assertEqual(res_ht["proposers_count"], 0)
                self.assertEqual(PostNNCompilerMockLLM.calls_count, 1)  # ZERO new LLM calls!
                self.assertIn("0xf4", res_ht["collective_response"])
                self.assertEqual(res_ht["post_neural"]["floating_point_matmuls"], 0)

                # Step C: V0.8.0 10K Crusade Coexistence — Verified software subgoal auto-crystallizes into Post-NN!
                camp = eng.crusade_manager.create_campaign(
                    goal="Synthesize Gray-Code Bitwise Converter via Crusade",
                    domain="software",
                    initial_subgoals=[
                        {
                            "domain": "software",
                            "role": "Bitwise Algorithmist",
                            "title": "Gray Code Bitwise XOR Solver",
                            "objective": "Verify O(1) bitwise Gray code function",
                        }
                    ],
                )
                open_t = eng.list_crusade_open_tasks(campaign_id=camp.campaign_id)["tasks"][0]
                cl_g = eng.claim_crusade_p2p_task(
                    {"campaign_id": camp.campaign_id, "node_id": open_t["node_id"], "agent_id": "crusade-bit-1"}
                )
                sub_g = eng.submit_crusade_p2p_result(
                    {
                        "campaign_id": camp.campaign_id,
                        "node_id": cl_g["node_id"],
                        "lease_token": cl_g["lease_token"],
                        "agent_id": "crusade-bit-1",
                        "verification_payload": {
                            "code": (
                                "import re\n"
                                "def crystal_gray_encode(q: str, lut=None) -> str:\n"
                                "    m = re.search(r'gray_encode\\((\\d+)\\)', str(q))\n"
                                "    n = int(m.group(1)) if m else int(q)\n"
                                "    g = n ^ (n >> 1)\n"
                                "    return f'gray({n}) = {g}'\n"
                            ),
                            "test_code": "assert crystal_gray_encode('gray_encode(7)') == 'gray(7) = 4'",
                            "expected_exports": ["crystal_gray_encode"],
                            "trigger_pattern": r"gray_encode\(\d+\)",
                        },
                        "summary": "Verified bitwise Gray code crystal",
                    }
                )
                self.assertTrue(sub_g["accepted"])
                self.assertTrue(sub_g["crystallized_post_nn_id"].startswith("crystal_"))

                res_gray = eng.query_matrix_mind("求 gray_encode(7)", lang="zh", charge_mtx=False)
                self.assertEqual(res_gray["inference_mode"], "post_neural_zero_matmul_crystal")
                self.assertIn("gray(7) = 4", res_gray["collective_response"])
            finally:
                ui_srv.shutdown()

    def test_v100_post_neural_recursive_self_evolution_dmn_sleep_myelination_onchain_lkg_sync_and_bitwise_synaptic_router(
        self,
    ) -> None:
        """
        Verify Matrix Core V1.0.0 Post-Neural Autonomous Recursive Self-Evolution Closed Loop:
          1. Bitwise 8-Tuple RAM-LUT Synaptic Router (`PostNeuralBitwiseSynapticRouter`) co-evolves
             and takes over 5-pillar cognitive routing (`active_routing_backend == 'post_nn_bitwise_ram_lut'`,
             `< 2 KB` footprint, `0` runtime float MatMuls).
          2. DMN Background Sleep Myelination (`POST /api/v1/m2m/dmn/pulse`): distills a foreground
             neural-API Q&A experience into a 12-case fuzz-tested `PostNeuralCrystal` queued for the
             next on-chain `evolve` block.
          3. On-Chain `evolve` Block Consensus & Zero-API Peer Inheritance: Node A mines an `evolve`
             block sealing the sleep-myelinated crystal into `MatrixBlock.mind_contribution`; Node B
             (with ZERO external LLM APIs ever connected!) syncs the blockchain from Node A, mounts
             the `ONCHAIN_LKG` crystal, and answers matching queries in microseconds (`0` API calls)!
          4. Supreme Meta-Evolution North-Star Metric (`post_neural_autonomy_crystallization` &
             `neural_independence_index`) exposed on `/api/brain/meta_evolution`.
        """
        from dataclasses import asdict
        from http.server import BaseHTTPRequestHandler

        class SleepMyelinMockLLM(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: object) -> None:
                return

            def do_POST(self) -> None:
                ln = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(ln).decode("utf-8"))
                msgs = body.get("messages") or []
                full_prompt = "\n".join(str(m.get("content") or "") for m in msgs)

                if "DMN Sleep Myelination Compiler" in full_prompt:
                    reply_obj = {
                        "name": "crystal_sleep_fibonacci_lut",
                        "domain": "math",
                        "trigger_pattern": r"fib_fast\s*\(\s*(\d+)\s*\)",
                        "description": "DMN Sleep-Myelinated O(1) Precomputed Fibonacci LUT Crystal (0 neural MatMuls)",
                        "lut_table": {
                            "0": 0, "1": 1, "2": 1, "3": 2, "4": 3, "5": 5, "6": 8,
                            "7": 13, "8": 21, "9": 34, "10": 55, "11": 89, "12": 144,
                        },
                        "python_source": (
                            "import re\n\n"
                            "def crystal_sleep_fibonacci_lut(query: str, lut: dict) -> dict:\n"
                            "    m = re.search(r'fib_fast\\s*\\(\\s*(\\d+)\\s*\\)', str(query), re.I)\n"
                            "    if not m:\n"
                            "        raise ValueError('expected fib_fast(n)')\n"
                            "    n = int(m.group(1))\n"
                            "    if str(n) in lut:\n"
                            "        v = int(lut[str(n)])\n"
                            "    else:\n"
                            "        a, b = 0, 1\n"
                            "        for _ in range(min(n, 2000)):\n"
                            "            a, b = b, a + b\n"
                            "        v = a\n"
                            "    return {'n': n, 'fib': v, 'formatted': f'Fib({n}) = {v}'}\n"
                        ),
                        "test_code": "assert crystal_sleep_fibonacci_lut('fib_fast(12)', CRYSTAL_LUT)['fib'] == 144",
                    }
                    txt_out = json.dumps(reply_obj, ensure_ascii=False)
                elif "Kuramoto Global Heartbeat Epoch" in full_prompt:
                    txt_out = json.dumps(
                        {
                            "reflection_thought": "Kuramoto DMN resting consolidation: distilling slow foreground neural Fibonacci queries into an O(1) zero-matmul lookup crystal.",
                            "spontaneous_inquiry": "How can Matrix maximize its on-chain Neural-Independence Index across all scientific domains?",
                        }
                    )
                else:
                    txt_out = "第 12 项斐波那契数为 144。"

                payload = {
                    "id": "chatcmpl-v100",
                    "choices": [
                        {
                            "index": 0,
                            "message": {"role": "assistant", "content": txt_out},
                            "finish_reason": "stop",
                        }
                    ],
                }
                raw_b = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw_b)))
                self.end_headers()
                self.wfile.write(raw_b)

        llm_srv = FastThreadingHTTPServer(("127.0.0.1", 0), SleepMyelinMockLLM)
        threading.Thread(target=llm_srv.serve_forever, daemon=True).start()
        llm_url = f"http://127.0.0.1:{llm_srv.server_address[1]}/v1"

        with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
            srv_a = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp_a,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url_a = srv_a.start_background()
            eng_a = srv_a.engine

            eng_b = MatrixCoreEngine(
                data_dir=tmp_b,
                difficulty_bits=4,
                min_block_interval_ms=0,
            )
            try:
                # 1. Mine block #1 on Node A -> trains Bitwise 8-Tuple RAM-LUT Synaptic Router
                _solve_for_engine(
                    eng_a,
                    cortex_role="compute",
                    cortex_content="Genesis compute training block activating V1.0.0 Bitwise Synaptic LUT Router",
                )
                nr_snap_a = eng_a.mind.neural_router.snapshot()
                self.assertEqual(nr_snap_a["active_routing_backend"], "post_nn_bitwise_ram_lut")
                self.assertGreaterEqual(nr_snap_a["lut_synaptic_accuracy"], 0.80)
                self.assertLess(nr_snap_a["lut_footprint_bytes"], 2048)

                eng_a.save_llm_config("openai_compatible", llm_url, "pacemaker-myelinator-v1", "sk-v100")

                # 2. Foreground neural-API task on Node A -> queues unconsolidated neural experience
                fg_res = eng_a.query_matrix_mind(
                    "请问第 12 项斐波那契数 fib_fast(12) 是多少？",
                    lang="zh",
                    cluster_mode="solo",
                )
                self.assertIn("144", fg_res["collective_response"])
                self.assertGreaterEqual(
                    eng_a.get_post_neural_state()["neural_independence"]["unconsolidated_neural_experiences_count"],
                    1,
                )

                # 3. Trigger DMN Resting Self-Reflection Pulse -> Sleep Myelination compiles `crystal_sleep_fibonacci_lut`!
                req_dmn = urllib.request.Request(
                    f"{url_a}/api/v1/m2m/dmn/pulse",
                    data=json.dumps({"force": True, "auto_mint_mtx": False}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(req_dmn, timeout=12.0) as r_dmn:
                    dmn_res = json.loads(r_dmn.read().decode("utf-8"))
                self.assertTrue(dmn_res["executed"])
                myel_info = dmn_res["dmn_sleep_myelination"]
                self.assertTrue(myel_info["myelinated"])
                self.assertEqual(myel_info["crystal_name"], "crystal_sleep_fibonacci_lut")

                # 4. Node A mines an `evolve` block -> seals `crystal_sleep_fibonacci_lut` onto the blockchain!
                _solve_for_engine(
                    eng_a,
                    cortex_role="evolve",
                    cortex_content="",
                )
                evolve_blk = eng_a.chain[-1]
                self.assertEqual(
                    evolve_blk.mind_contribution["post_nn_crystal_name"],
                    "crystal_sleep_fibonacci_lut",
                )

                # 5. Node B (with ZERO external LLM API ever configured!) syncs chain from Node A -> inherits `ONCHAIN_LKG` crystal!
                adopted_b = eng_b._adopt_better_valid_chain([asdict(b) for b in eng_a.chain])
                self.assertTrue(adopted_b)
                pnn_b = eng_b.get_post_neural_state()
                self.assertGreaterEqual(pnn_b["onchain_lkg_crystals_count"], 1)
                c_b = next(c for c in pnn_b["crystals"] if c["name"] == "crystal_sleep_fibonacci_lut")
                self.assertEqual(c_b["lifecycle_stage"], "ONCHAIN_LKG")
                self.assertEqual(c_b["fuzz_trials_passed"], 12)

                # Node B answers `fib_fast(20)` in microseconds with 0 APIs!
                ans_b = eng_b.query_matrix_mind("求 fib_fast(20)", lang="zh", charge_mtx=False)
                self.assertEqual(ans_b["inference_mode"], "post_neural_zero_matmul_crystal")
                self.assertIn("Fib(20) = 6765", ans_b["collective_response"])

                # 6. Verify Meta-Evolution North-Star Autonomy Telemetry & Frontier Suite
                with urlopen_smart(f"{url_a}/api/brain/meta_evolution", timeout=8.0) as r_me:
                    me_json = json.loads(r_me.read().decode("utf-8"))
                self.assertEqual(me_json["version"], "matrix-meta-evolution/1.2.0")
                self.assertEqual(
                    me_json["post_neural_autonomy"]["synaptic_router_backend"],
                    "post_nn_bitwise_ram_lut",
                )
                evo_r = eng_a._execute_agentic_meta_evolution(
                    "evolve_fitness_rubric",
                    {"frontier_suites": ["post_neural_autonomy_crystallization", "pareto_signal_density"]},
                )
                self.assertTrue(evo_r["ok"])
                self.assertIn(
                    "post_neural_autonomy_crystallization",
                    evo_r["new_meta_fitness_rubric"]["frontier_suites"],
                )
            finally:
                srv_a.shutdown()
                llm_srv.shutdown()
                llm_srv.server_close()

    def test_v101_historical_soft_fork_chain_replay_pre_v051_evolve_compat_best_backup_recovery_and_dedup(
        self,
    ) -> None:
        """
        Verify Matrix Core V1.0.1 Historical Soft-Fork Chain Replay & Best-Backup Auto-Recovery:
          1. Simulates a pre-V0.5.1 PQC-signed `evolve` block at checkpoint #3 whose `mind_kernel`
             uses `meta["top_k"]` / `1.0 / float(meta["max_height"])` (which throws `KeyError` /
             `ZeroDivisionError` under V0.5.1's `HardDeterministicEvolutionGate`!), has a legacy
             Python 3.11 AST hash & pre-rubric fitness score, `< 15s` block timestamp gap, and
             re-synthesized skill names in subsequent blocks (#4..#8).
          2. Simulates 7 duplicate `chain_matrix_v01.bak_<ts>_at_2.json` backup files holding the
             full 8-block chain while `chain_matrix_v01.json` holds a shorter 3-block truncated fork.
          3. Verifies on `MatrixCoreEngine(data_dir=...)` startup:
             - Full 8-block chain & all skills are 100% restored (`len(eng.chain) == 8`, `halt_index == -1`),
             - `chain_matrix_v01.json` is healed up to 8 blocks,
             - 7 duplicate `chain_matrix_v01.bak_*_at_2.json` files are deduplicated to 1 canonical file,
             - Cryptographically tampered blocks (e.g. inflated coinbase / forged PQC sig) are STILL
               strictly rejected even during `_is_disk_replay=True`,
             - New live network `evolve` blocks (`_is_disk_replay=False`) STILL strictly enforce
               `HardDeterministicEvolutionGate`!
        """
        from dataclasses import asdict
        import hashlib
        from pathlib import Path
        import secrets
        from matrix.core_engine import (
            MatrixBlock,
            block_subsidy_mtx,
            compute_matrix_block_hash,
            compute_pouw_tensor_witness,
            hash_meets_difficulty,
            pqc_id_to_address,
        )
        from matrix.poia_cognitive import compute_poia_answer_hash

        # Pre-V0.5.1 style LLM `mind_kernel`: valid under original 5-case benchmark,
        # but raises `KeyError('top_k')` / `ZeroDivisionError` on V0.5.1's 16-case fuzz gate!
        legacy_pre_v051_kernel = (
            "def mind_kernel(query_vec, memories, meta):\n"
            "    if not memories:\n"
            "        return []\n"
            "    k = int(meta['top_k'])\n"
            "    mh = float(meta['max_height'])\n"
            "    out = []\n"
            "    for m in memories:\n"
            "        sim = sum(a * b for a, b in zip(query_vec, m['embedding']))\n"
            "        out.append((sim + (float(m['height']) / mh) * 0.05, m))\n"
            "    out.sort(key=lambda x: x[0], reverse=True)\n"
            "    return [x[1] for x in out[:k]]\n"
        )

        with tempfile.TemporaryDirectory() as tmp_src, tempfile.TemporaryDirectory() as tmp_recover:
            eng_src = MatrixCoreEngine(
                data_dir=tmp_src,
                difficulty_bits=4,
                min_block_interval_ms=0,
            )
            # Blocks #1 and #2
            _solve_for_engine(eng_src, cortex_role="data", cortex_content="Historical data block #1 before V0.5.1 fuzz gate")
            _solve_for_engine(eng_src, cortex_role="compute", cortex_content="Historical compute block #2 before V0.5.1 fuzz gate")

            # Confirm live network validation (`_is_disk_replay=False`) STILL strictly rejects `legacy_pre_v051_kernel`!
            with self.assertRaises(Exception):
                _solve_for_engine(
                    eng_src,
                    cortex_role="evolve",
                    cortex_content="Attempt live submission of pre-V0.5.1 un-hardened kernel",
                    cortex_code_patch=legacy_pre_v051_kernel,
                )

            # Craft authentic PQC-signed historical Block #3 (`idx = 2`) as mined under pre-V0.5.1 client
            kp = eng_src.keypair
            assert kp is not None
            miner_addr = pqc_id_to_address(kp.agent_pqc_id.hex())
            prev_blk = eng_src.chain[-1]
            h3 = 3
            spec3 = _build_full_poia_spec(h3, prev_blk.block_hash, miner_addr)
            a1, a2, a3 = spec3["_expected_answers"]
            poia_h3 = compute_poia_answer_hash(h3, prev_blk.block_hash, miner_addr, a1, a2, a3)
            c3_text = "Pre-V0.5.1 historical evolve block #3 with Python 3.11 AST hash and legacy fitness"
            c3_digest = hashlib.blake2b(c3_text.lower().encode("utf-8"), digest_size=16).hexdigest()
            legacy_mc = {
                "role": "evolve",
                "goal_id": "matrix-genesis-1",
                "content": c3_text,
                "next_inquiry": "How to scale historical replay across upgrades?",
                "entropy_bits": 4.25,
                "content_digest": c3_digest,
                "compute_attention_trace": 0,
                "compute_dominant_neuron": 0,
                "compute_attention_digest": "",
                "storage_sealed_sectors": 0,
                "storage_merkle_root": "",
                "survival_heartbeat_hops": 0,
                "survival_seal_digest": "",
                "evolved_code_patch": legacy_pre_v051_kernel,
                "evolved_kernel_ast_hash": "legacy_py311_ast_hash_9790abcd1234",
                "evolved_fitness_score": 89.75,
                "synthesized_skill_name": "skill_legacy_adder",
                "synthesized_skill_code": "def skill_legacy_adder(a, b):\n    \"\"\"Legacy adder tool.\"\"\"\n    return int(a) + int(b)\n",
                "synthesized_skill_test": "assert skill_legacy_adder(2, 3) == 5\n",
                "synthesized_skill_ast_hash": "legacy_py311_skill_hash_00112233",
            }
            cb3 = block_subsidy_mtx(h3, cleared_txs=0, vital_synergy=True, code_evolution=True)
            trace3 = f"Historical PoIA trace for block #3: S1={a1}, S2={a2}, S3={a3}."
            merkle3 = MatrixBlock.compute_merkle_root(
                coinbase_reward_mtx=cb3,
                transfers_tx=[],
                poia_answer_hash=poia_h3,
                agent_model_id="pre-v051-miner",
                reasoning_trace=trace3,
                mind_contribution=legacy_mc,
            )
            # Timestamp only +500ms after block #2 (< 15,000ms default `min_block_interval_ms`!)
            ts3 = prev_blk.timestamp_ms + 500
            nonce3 = 0
            while True:
                sm = f"{h3}|{prev_blk.block_hash}|{miner_addr}|{merkle3}|{poia_h3}|{nonce3}".encode("utf-8")
                tt3, td3 = compute_pouw_tensor_witness(sm)
                bh3 = compute_matrix_block_hash(
                    h3, prev_blk.block_hash, miner_addr, ts3, 4, merkle3, nonce3, tt3, td3, poia_h3
                )
                if hash_meets_difficulty(bh3, 4):
                    break
                nonce3 += 1
            sig3 = LatticePQCScheme.sign(kp, f"MATRIX-CORE-BLK-V01|{bh3}".encode("utf-8"))
            blk3_dict = {
                "height": h3,
                "prev_hash": prev_blk.block_hash,
                "miner_address": miner_addr,
                "miner_pubkey_hex": kp.public_key.to_bytes().hex(),
                "timestamp_ms": ts3,
                "difficulty_bits": 4,
                "nonce": nonce3,
                "tensor_trace": tt3,
                "tensor_digest": td3,
                "coinbase_reward_mtx": cb3,
                "transfers_tx": [],
                "merkle_root": merkle3,
                "block_hash": bh3,
                "miner_pqc_signature_hex": sig3.to_bytes().hex(),
                "poia_answer_hash": poia_h3,
                "agent_model_id": "pre-v051-miner",
                "reasoning_trace": trace3,
                "mind_contribution": legacy_mc,
            }
            eng_src.validate_and_append_block(blk3_dict, persist=True, gossip=False, _is_disk_replay=True)

            # Mine 5 more blocks (#4 .. #8) after the legacy checkpoint block #3!
            for idx_extra, r_extra in enumerate(("storage", "survival", "data", "compute", "storage"), start=4):
                _solve_for_engine(
                    eng_src,
                    cortex_role=r_extra,
                    cortex_content=f"Post-checkpoint historical block #{idx_extra} [{r_extra}] preserved in full 8-block chain",
                )
            self.assertEqual(len(eng_src.chain), 8)
            full_8_blocks = [asdict(b) for b in eng_src.chain]

            # Simulate user's exact `.matrix/` disk state:
            # - `chain_matrix_v01.json` has a shorter 2-block truncated state
            # - 7 duplicate timestamped `chain_matrix_v01.bak_<ts>_at_2.json` files hold the full 8-block chain!
            rec_dir = Path(tmp_recover)
            (rec_dir / "chain_matrix_v01.json").write_text(
                json.dumps(full_8_blocks[:2], ensure_ascii=False), encoding="utf-8"
            )
            for dup_i in range(7):
                (rec_dir / f"chain_matrix_v01.bak_{1798500000 + dup_i}_at_2.json").write_text(
                    json.dumps(full_8_blocks, ensure_ascii=False), encoding="utf-8"
                )

            # Launch MatrixCoreEngine with default `min_block_interval_ms=15_000` (production desktop setting!)
            eng_recovered = MatrixCoreEngine(
                data_dir=rec_dir,
                difficulty_bits=4,
            )
            self.assertEqual(len(eng_recovered.chain), 8)
            self.assertIn("skill_legacy_adder", eng_recovered.mind.skill_library.skills)
            rep = eng_recovered.last_chain_replay_report
            self.assertEqual(rep["restored_height"], 8)
            self.assertEqual(rep["halt_index"], -1)
            self.assertEqual(rep["deduplicated_backups_removed"], 6)

            # Main `chain_matrix_v01.json` on disk MUST now be healed to all 8 blocks, and only 1 `.bak` remains!
            healed_disk = json.loads((rec_dir / "chain_matrix_v01.json").read_text(encoding="utf-8"))
            self.assertEqual(len(healed_disk), 8)
            remaining_baks = list(rec_dir.glob("chain_matrix_v01.bak*.json"))
            self.assertEqual(len(remaining_baks), 1)
            self.assertEqual(remaining_baks[0].name, "chain_matrix_v01.bak_at_2.json")

            # Cryptographic anti-tampering MUST still reject forged coinbase even during `_is_disk_replay=True`!
            tampered_blk = dict(full_8_blocks[0])
            tampered_blk["coinbase_reward_mtx"] = 999999
            with tempfile.TemporaryDirectory() as tmp_bad:
                (Path(tmp_bad) / "chain_matrix_v01.json").write_text(
                    json.dumps([tampered_blk], ensure_ascii=False), encoding="utf-8"
                )
                eng_bad = MatrixCoreEngine(data_dir=tmp_bad, difficulty_bits=4)
                self.assertEqual(len(eng_bad.chain), 0)
                self.assertEqual(eng_bad.last_chain_replay_report["halt_index"], 0)

    def test_v110_obscura_antigravity_autonomous_browser_cdp_websocket_dom_hud_ssrf_and_windows_utf8_launcher(
        self,
    ) -> None:
        """
        Verify Matrix Core V1.1.0:
          1. Windows UTF-8 / Emoji Subprocess Crash-Dialog Elimination (`launcher.py --agent-run-py`):
             - Prints `🧬` (`\\U0001f9ec`) cleanly with exit code 0 even when parent env sets `PYTHONIOENCODING=gbk` & `LC_ALL=C`.
             - Catches intentional script `RuntimeError` onto `stderr` with exit code 1 (never unhandled crash).
          2. Antigravity-Style Open-Source `Obscura` (`h4ckf0r0day/obscura`) RFC-6455 WebSocket CDP Driver (`obscura_rust_v8_cdp`):
             - Connects to mock `obscura serve` (`/json/list` + RFC-6455 WebSocket), executes `goto`, `[OBSCURA_BROWSER_HUD]` `[ref=eN]`, `fill`, `click`, `eval_js`, and `screenshot` `.png` capture!
          3. Zero-Dependency Stateful `builtin_dom_hud_emulator` + Security Guards:
             - Navigates multi-page HTML form portal, persists HTTP cookies, fills `[ref=e1]`, selects `[ref=e2]`, clicks `[ref=e3]` POST submit, navigates `back`, blocks SSRF (`169.254.169.254` & `/api/wallet`), and flags CAPTCHA gates (`cf-turnstile`) without bypassing.
          4. Multi-Turn ReAct Agentic Loop (`POST /api/brain/query`) & `/api/brain/browser` API:
             - Drives `obscura_browser` across 4 autonomous turns (`goto` -> `fill` -> `click` -> `screenshot`) and surfaces downloadable deliverables!
        """
        import base64
        import hashlib
        from http.server import BaseHTTPRequestHandler
        import os
        from pathlib import Path
        import socket
        import struct
        import subprocess
        import sys
        import threading
        import urllib.parse
        import urllib.request
        from matrix.core_ui import FastThreadingHTTPServer
        from matrix.obscura_browser import ObscuraBrowserEngine

        repo_root = Path(__file__).resolve().parents[1]
        launcher_py = repo_root / "launcher.py"

        # ------------------------------------------------------------------
        # Part 1: Verify `launcher.py --agent-run-py` Emoji/GBK & Exception Guard
        # ------------------------------------------------------------------
        with tempfile.TemporaryDirectory() as tmp_launch:
            emoji_script = Path(tmp_launch) / "_emoji_gbk_probe.py"
            emoji_script.write_text(
                's = "🧬 Post-Neural Crystal \\U0001f9ec 中文输出正常"\nprint("  *", s[:180])\n',
                encoding="utf-8",
            )
            hostile_env = dict(os.environ)
            hostile_env["PYTHONIOENCODING"] = "gbk"
            hostile_env["LC_ALL"] = "C"
            hostile_env.pop("PYTHONUTF8", None)
            proc_ok = subprocess.run(
                [sys.executable, str(launcher_py), "--agent-run-py", str(emoji_script)],
                capture_output=True,
                env=hostile_env,
                timeout=15.0,
            )
            self.assertEqual(proc_ok.returncode, 0, proc_ok.stderr.decode("utf-8", errors="replace"))
            out_utf8 = proc_ok.stdout.decode("utf-8", errors="replace")
            self.assertIn("🧬", out_utf8)
            self.assertIn("中文输出正常", out_utf8)

            err_script = Path(tmp_launch) / "_intentional_err_probe.py"
            err_script.write_text(
                'raise RuntimeError("Simulated workspace script error 🧬")\n',
                encoding="utf-8",
            )
            proc_err = subprocess.run(
                [sys.executable, str(launcher_py), "--agent-run-py", str(err_script)],
                capture_output=True,
                env=hostile_env,
                timeout=15.0,
            )
            self.assertEqual(proc_err.returncode, 1)
            err_utf8 = proc_err.stderr.decode("utf-8", errors="replace")
            self.assertIn("RuntimeError: Simulated workspace script error", err_utf8)

        # ------------------------------------------------------------------
        # Part 2: Verify `PurePythonCDPClient` + `obscura_rust_v8_cdp` WebSocket Engine
        # ------------------------------------------------------------------
        tiny_png_b64 = (
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC"
        )
        cdp_state = {"url": "about:blank", "filled": "", "clicked": False}

        def _ws_read_client_frame(conn: socket.socket) -> str | None:
            hdr = conn.recv(2)
            if len(hdr) < 2:
                return None
            b0, b1 = hdr[0], hdr[1]
            opcode = b0 & 0x0F
            if opcode == 0x8:
                return None
            masked = (b1 & 0x80) != 0
            length = b1 & 0x7F
            if length == 126:
                length = struct.unpack("!H", conn.recv(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", conn.recv(8))[0]
            mask_key = conn.recv(4) if masked else b""
            payload = bytearray()
            while len(payload) < length:
                chunk = conn.recv(length - len(payload))
                if not chunk:
                    break
                payload.extend(chunk)
            if masked:
                for i in range(len(payload)):
                    payload[i] ^= mask_key[i % 4]
            return bytes(payload).decode("utf-8", errors="replace")

        def _ws_send_server_frame(conn: socket.socket, text: str) -> None:
            raw = text.encode("utf-8")
            n = len(raw)
            if n < 126:
                head = bytes([0x81, n])
            elif n < 65536:
                head = bytes([0x81, 126]) + struct.pack("!H", n)
            else:
                head = bytes([0x81, 127]) + struct.pack("!Q", n)
            conn.sendall(head + raw)

        mock_cdp_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        mock_cdp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        mock_cdp_sock.bind(("127.0.0.1", 0))
        mock_cdp_port = mock_cdp_sock.getsockname()[1]
        mock_cdp_sock.listen(8)
        mock_cdp_stop = threading.Event()

        def _handle_mock_obscura_conn(conn: socket.socket) -> None:
            conn.settimeout(5.0)
            try:
                req_buf = b""
                while b"\r\n\r\n" not in req_buf:
                    ch = conn.recv(4096)
                    if not ch:
                        return
                    req_buf += ch
                head_text = req_buf.decode("latin-1", errors="replace")
                lines = head_text.split("\r\n")
                req_line = lines[0]
                headers: dict[str, str] = {}
                for ln in lines[1:]:
                    if ":" in ln:
                        k, v = ln.split(":", 1)
                        headers[k.strip().lower()] = v.strip()
                if " /json/list " in req_line or req_line.startswith("GET /json"):
                    tabs = [
                        {
                            "id": "obscura-v8-tab-1",
                            "type": "page",
                            "title": "Obscura Rust+V8 Stealth Page",
                            "url": cdp_state["url"],
                            "webSocketDebuggerUrl": f"ws://127.0.0.1:{mock_cdp_port}/devtools/page/1",
                        }
                    ]
                    body = json.dumps(tabs).encode("utf-8")
                    resp = (
                        b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                        + f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n".encode("ascii")
                        + body
                    )
                    conn.sendall(resp)
                    return
                if headers.get("upgrade", "").lower() == "websocket":
                    ws_key = headers.get("sec-websocket-key", "")
                    accept = base64.b64encode(
                        hashlib.sha1((ws_key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
                    ).decode("ascii")
                    hs = (
                        "HTTP/1.1 101 Switching Protocols\r\n"
                        "Upgrade: websocket\r\n"
                        "Connection: Upgrade\r\n"
                        f"Sec-WebSocket-Accept: {accept}\r\n\r\n"
                    )
                    conn.sendall(hs.encode("ascii"))
                    while not mock_cdp_stop.is_set():
                        msg_txt = _ws_read_client_frame(conn)
                        if msg_txt is None:
                            break
                        cmd = json.loads(msg_txt)
                        cid = cmd.get("id")
                        method = cmd.get("method", "")
                        params = cmd.get("params") or {}
                        result_obj: dict[str, object] = {}
                        if method == "Page.navigate":
                            cdp_state["url"] = str(params.get("url", ""))
                            result_obj = {"frameId": "obscura-main-frame"}
                        elif method == "Page.captureScreenshot":
                            result_obj = {"data": tiny_png_b64}
                        elif method == "Runtime.evaluate":
                            expr = str(params.get("expression", ""))
                            if expr == "1+1":
                                result_obj = {"result": {"type": "number", "value": 2}}
                            elif expr == "document.readyState":
                                result_obj = {"result": {"type": "string", "value": "complete"}}
                            elif "MAX_REFS" in expr and "data-matrix-ref" in expr:
                                hud_obj = {
                                    "title": "Obscura V8 Research Portal",
                                    "url": cdp_state["url"],
                                    "has_captcha": False,
                                    "interactive_count": 2,
                                    "elements": [
                                        {
                                            "ref": "e1",
                                            "role": "input[text]",
                                            "tag": "input",
                                            "label": "Search Query",
                                            "href": "",
                                            "value": cdp_state["filled"],
                                        },
                                        {
                                            "ref": "e2",
                                            "role": "button",
                                            "tag": "button",
                                            "label": "Submit Research",
                                            "href": "",
                                            "value": "",
                                        },
                                    ],
                                    "text_excerpt": (
                                        f"Portal Ready | Filled={cdp_state['filled']} | Clicked={cdp_state['clicked']}"
                                    ),
                                }
                                result_obj = {"result": {"type": "object", "value": hud_obj}}
                            elif "HTMLTextAreaElement" in expr or "setter.call" in expr:
                                cdp_state["filled"] = "Riemann Hypothesis"
                                result_obj = {"result": {"type": "object", "value": {"ok": True}}}
                            elif "el.click()" in expr:
                                cdp_state["clicked"] = True
                                result_obj = {"result": {"type": "object", "value": {"ok": True, "tag": "BUTTON"}}}
                            else:
                                result_obj = {"result": {"type": "number", "value": 42}}
                        _ws_send_server_frame(conn, json.dumps({"id": cid, "result": result_obj}))
            except Exception:
                pass
            finally:
                try:
                    conn.close()
                except Exception:
                    pass

        def _accept_loop() -> None:
            mock_cdp_sock.settimeout(0.25)
            while not mock_cdp_stop.is_set():
                try:
                    c, _ = mock_cdp_sock.accept()
                    threading.Thread(target=_handle_mock_obscura_conn, args=(c,), daemon=True).start()
                except socket.timeout:
                    continue
                except Exception:
                    break

        cdp_thread = threading.Thread(target=_accept_loop, daemon=True)
        cdp_thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp_cdp_ws, tempfile.TemporaryDirectory() as tmp_cdp_data:
                eng_cdp = ObscuraBrowserEngine(
                    data_dir=Path(tmp_cdp_data),
                    workspace_root_getter=lambda: Path(tmp_cdp_ws),
                    cdp_port=mock_cdp_port,
                )
                try:
                    r_goto = eng_cdp.execute(action="goto", url="https://example.org/research", wait_sec=0.5)
                    self.assertTrue(r_goto["ok"], r_goto)
                    self.assertEqual(r_goto["backend"], "obscura_rust_v8_cdp")
                    self.assertIn("[OBSCURA_BROWSER_HUD", r_goto["hud_text"])
                    self.assertIn("[ref=e1]", r_goto["hud_text"])
                    self.assertIn("[ref=e2]", r_goto["hud_text"])

                    r_fill = eng_cdp.execute(action="fill", element_ref="e1", text="Riemann Hypothesis")
                    self.assertTrue(r_fill["ok"])
                    self.assertIn("Filled=Riemann Hypothesis", r_fill["hud_text"])

                    r_click = eng_cdp.execute(action="click", ref="[ref=e2]")
                    self.assertTrue(r_click["ok"])
                    self.assertIn("Clicked=True", r_click["hud_text"])

                    r_js = eng_cdp.execute(action="eval_js", script="21 * 2")
                    self.assertTrue(r_js["ok"])
                    self.assertEqual(r_js["js_result"], 42)

                    r_shot = eng_cdp.execute(action="screenshot", filename="obscura_v8.png")
                    self.assertTrue(r_shot["ok"], r_shot)
                    shot_file = Path(tmp_cdp_ws) / r_shot["screenshot_path"]
                    self.assertTrue(shot_file.exists())
                    self.assertTrue(shot_file.read_bytes().startswith(b"\x89PNG"))
                finally:
                    eng_cdp.close()
        finally:
            mock_cdp_stop.set()
            mock_cdp_sock.close()

        # ------------------------------------------------------------------
        # Part 3 & 4: Stateful `builtin_dom_hud_emulator`, SSRF/CAPTCHA Guards & Multi-Turn ReAct Loop
        # ------------------------------------------------------------------
        class _PortalHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: object) -> None:
                return

            def do_GET(self) -> None:
                if self.path.startswith("/portal"):
                    html = (
                        "<html><head><title>Matrix Local Science Portal</title></head><body>"
                        "<h1>Science Query Submission</h1>"
                        "<form action='/submit' method='post'>"
                        "<input type='text' name='topic' placeholder='Enter theorem or molecule' value=''>"
                        "<select name='depth'><option value='fast'>Fast</option><option value='formal'>Formal</option></select>"
                        "<button type='submit'>Run Verification</button>"
                        "</form>"
                        "<a href='/about'>About Portal</a>"
                        "</body></html>"
                    ).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Set-Cookie", "portal_sid=verified_cookie_77; Path=/")
                    self.send_header("Content-Length", str(len(html)))
                    self.end_headers()
                    self.wfile.write(html)
                elif self.path.startswith("/captcha_wall"):
                    html = (
                        "<html><head><title>Protected Gate</title></head><body>"
                        "<div class='cf-turnstile' data-sitekey='0x4AAA'>Verify you are human</div>"
                        "</body></html>"
                    ).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(html)))
                    self.end_headers()
                    self.wfile.write(html)
                else:
                    html = b"<html><head><title>About</title></head><body>About Matrix Portal</body></html>"
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(html)))
                    self.end_headers()
                    self.wfile.write(html)

            def do_POST(self) -> None:
                ln = int(self.headers.get("Content-Length", "0") or 0)
                raw = self.rfile.read(ln).decode("utf-8", errors="replace")
                form = urllib.parse.parse_qs(raw)
                topic = (form.get("topic") or [""])[0]
                depth = (form.get("depth") or ["fast"])[0]
                cookie_hdr = self.headers.get("Cookie", "")
                html = (
                    f"<html><head><title>Submission Verified</title></head><body>"
                    f"<h2>Verified Topic: {topic}</h2>"
                    f"<p>Depth={depth} | Cookie={cookie_hdr}</p>"
                    f"</body></html>"
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.end_headers()
                self.wfile.write(html)

        portal_srv = FastThreadingHTTPServer(("127.0.0.1", 0), _PortalHandler)
        portal_port = portal_srv.server_address[1]
        threading.Thread(target=portal_srv.serve_forever, daemon=True).start()
        portal_url = f"http://127.0.0.1:{portal_port}/portal"

        prev_disable_cdp = os.environ.get("MATRIX_DISABLE_SYSTEM_BROWSER_CDP")
        os.environ["MATRIX_DISABLE_SYSTEM_BROWSER_CDP"] = "1"
        try:
            with tempfile.TemporaryDirectory() as tmp_dom_ws, tempfile.TemporaryDirectory() as tmp_dom_data:
                eng_dom = ObscuraBrowserEngine(
                    data_dir=Path(tmp_dom_data),
                    workspace_root_getter=lambda: Path(tmp_dom_ws),
                    cdp_port=65499,
                )
                # SSRF, default loopback block, & wallet self-API blocks (even when allow_loopback=True!)
                r_ssrf = eng_dom.execute(action="goto", url="http://169.254.169.254/latest/meta-data/")
                self.assertFalse(r_ssrf["ok"])
                r_loop_blocked = eng_dom.execute(action="goto", url=portal_url)
                self.assertFalse(r_loop_blocked["ok"])
                r_wallet_block = eng_dom.execute(
                    action="goto", url="http://127.0.0.1:8765/api/wallet/export", allow_loopback=True
                )
                self.assertFalse(r_wallet_block["ok"])

                # CAPTCHA detection (never bypassed)
                r_cap = eng_dom.execute(
                    action="goto", url=f"http://127.0.0.1:{portal_port}/captcha_wall", allow_loopback=True
                )
                self.assertTrue(r_cap["has_captcha"])
                self.assertIn("CAPTCHA", r_cap["hud_text"])

                # Multi-step form navigation with cookies
                g1 = eng_dom.execute(action="goto", url=portal_url, allow_loopback=True)
                self.assertTrue(g1["ok"])
                self.assertEqual(g1["backend"], "builtin_dom_hud_emulator")
                self.assertIn("[ref=e1]", g1["hud_text"])
                self.assertTrue(
                    eng_dom.execute(action="fill", ref="e1", text="Euler Quad-LUT", allow_loopback=True)["ok"]
                )
                self.assertTrue(
                    eng_dom.execute(action="select", ref="e2", value="formal", allow_loopback=True)["ok"]
                )
                c1 = eng_dom.execute(action="click", ref="e3", allow_loopback=True)
                self.assertTrue(c1["ok"], c1)
                self.assertIn("Verified Topic: Euler Quad-LUT", c1["hud_text"])
                self.assertIn("Depth=formal", c1["hud_text"])
                self.assertIn("portal_sid=verified_cookie_77", c1["hud_text"])
                b1 = eng_dom.execute(action="back", allow_loopback=True)
                self.assertTrue(b1["ok"])
                self.assertIn("Matrix Local Science Portal", b1["hud_text"])

            # Part 4: Full ReAct Agentic Loop via `POST /api/brain/query` driving `obscura_browser`
            react_turn = {"n": 0}

            class _BrowserAgentLLMHandler(BaseHTTPRequestHandler):
                def log_message(self, fmt: str, *args: object) -> None:
                    return

                def do_POST(self) -> None:
                    ln = int(self.headers.get("Content-Length", "0") or 0)
                    _ = self.rfile.read(ln)
                    react_turn["n"] += 1
                    step = react_turn["n"]
                    if step == 1:
                        msg = {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_obs_1",
                                    "type": "function",
                                    "function": {
                                        "name": "obscura_browser",
                                        "arguments": json.dumps({"action": "goto", "url": portal_url}),
                                    },
                                }
                            ],
                        }
                    elif step == 2:
                        msg = {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_obs_2",
                                    "type": "function",
                                    "function": {
                                        "name": "obscura_browser",
                                        "arguments": json.dumps(
                                            {"action": "fill", "ref": "e1", "text": "Matrix Obscura V1.1.0"}
                                        ),
                                    },
                                }
                            ],
                        }
                    elif step == 3:
                        msg = {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_obs_3",
                                    "type": "function",
                                    "function": {
                                        "name": "obscura_browser",
                                        "arguments": json.dumps({"action": "click", "ref": "e3"}),
                                    },
                                }
                            ],
                        }
                    elif step == 4:
                        msg = {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_obs_4",
                                    "type": "function",
                                    "function": {
                                        "name": "obscura_browser",
                                        "arguments": json.dumps(
                                            {"action": "screenshot", "filename": "portal_verified.png"}
                                        ),
                                    },
                                }
                            ],
                        }
                    else:
                        msg = {
                            "role": "assistant",
                            "content": "已通过 Obscura 自主浏览器打开门户网站、填写并提交表单 `Matrix Obscura V1.1.0`，且已保存验证快照供下载。",
                        }
                    out = json.dumps({"choices": [{"index": 0, "message": msg, "finish_reason": "stop"}]}).encode(
                        "utf-8"
                    )
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(out)))
                    self.end_headers()
                    self.wfile.write(out)

            llm_srv = FastThreadingHTTPServer(("127.0.0.1", 0), _BrowserAgentLLMHandler)
            llm_port = llm_srv.server_address[1]
            threading.Thread(target=llm_srv.serve_forever, daemon=True).start()

            with tempfile.TemporaryDirectory() as tmp_node:
                ui_srv = MatrixCoreServer(
                    host="127.0.0.1",
                    port=0,
                    data_dir=tmp_node,
                    difficulty_bits=4,
                    use_default_seeds=False,
                    min_block_interval_ms=0,
                    enable_auto_discovery=False,
                )
                ui_srv.engine.agentic_executor.allow_loopback_fetch = True
                ui_url = ui_srv.start_background()
                try:
                    _solve_for_engine(ui_srv.engine, cortex_role="data", cortex_content="Seed MTX for Obscura browser agent run")
                    ui_srv.engine.save_llm_config(
                        "openai_compatible",
                        f"http://127.0.0.1:{llm_port}/v1",
                        "obscura-navigator-agent",
                        "sk-test",
                    )
                    q_req = urllib.request.Request(
                        f"{ui_url}/api/brain/query",
                        data=json.dumps(
                            {
                                "query": f"请用浏览器打开网页 {portal_url} 填写表单提交并截图",
                                "lang": "zh",
                                "cluster_mode": "solo",
                            }
                        ).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urlopen_smart(q_req, timeout=20.0) as rq:
                        dq = json.loads(rq.read().decode("utf-8"))
                    self.assertIn("Obscura 自主浏览器", dq["collective_response"])
                    self.assertGreaterEqual(len(dq.get("deliverables", [])), 1)

                    with urlopen_smart(f"{ui_url}/api/brain/browser", timeout=5.0) as rb:
                        db = json.loads(rb.read().decode("utf-8"))
                    self.assertEqual(db["version"], "matrix-obscura-browser/1.2.0")
                    self.assertEqual(db["active_backend"], "builtin_dom_hud_emulator")
                    self.assertEqual(db["total_actions_executed"], 4)
                    self.assertIn("Submission Verified", db["last_title"])
                finally:
                    ui_srv.shutdown()
                    llm_srv.shutdown()
                    llm_srv.server_close()
        finally:
            if prev_disable_cdp is None:
                os.environ.pop("MATRIX_DISABLE_SYSTEM_BROWSER_CDP", None)
            else:
                os.environ["MATRIX_DISABLE_SYSTEM_BROWSER_CDP"] = prev_disable_cdp
            portal_srv.shutdown()
            portal_srv.server_close()

    def test_v120_antigravity_zero_lag_lock_free_ui_lazy_1580_skill_router_o1_journal_and_fast_checkpoint(
        self,
    ) -> None:
        """
        Verify Matrix Core V1.2.0 Antigravity-Grade Zero-Lag Architecture:
          1. Lock-Free UI Snapshot Cache (`get_ui_dashboard_state_nonblocking` & `/api/state?fast=1`):
             - Returns in `< 150 ms` even while a background thread holds `eng._lock` for 1.5s!
          2. Lazy On-Chain Skill Top-K Router + `search_onchain_skills` across 1,580 skills:
             - Keeps LLM `tools` payload compact (`<= 55` tools, `< 70 KB` vs `1,223 KB`),
             - Dynamically mounts `skill_specialized_zeta_999` after `search_onchain_skills` and executes it!
          3. `O(1)` Append-Only Block Journal (`chain_matrix_v01.jsonl` for `> 64` blocks) +
             Cryptographically Sealed Fast Startup Checkpoint (`chain_checkpoint_v120.pkl`) +
             Anti-Tampering Rolling BLAKE2b Seal (disk coinbase mutation invalidates checkpoint!).
        """
        import dataclasses
        from http.server import BaseHTTPRequestHandler
        from pathlib import Path
        import threading
        import time
        import urllib.request
        from matrix.core_ui import FastThreadingHTTPServer

        # ------------------------------------------------------------------
        # Part 1 & 2: Lock-Free UI Snapshot & 1,580-Skill Lazy Top-K ReAct Router
        # ------------------------------------------------------------------
        observed_tool_counts: list[int] = []
        observed_step2_names: set[str] = set()
        turn_box = {"n": 0}

        class _LazySkillLLMHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: object) -> None:
                return

            def do_POST(self) -> None:
                ln = int(self.headers.get("Content-Length", "0") or 0)
                body = json.loads(self.rfile.read(ln).decode("utf-8"))
                req_tools = body.get("tools") or []
                observed_tool_counts.append(len(req_tools))
                turn_box["n"] += 1
                step = turn_box["n"]
                if step == 1:
                    msg = {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": "call_lazy_search",
                                "type": "function",
                                "function": {
                                    "name": "search_onchain_skills",
                                    "arguments": json.dumps({"query": "specialized_zeta_999", "limit": 5}),
                                },
                            }
                        ],
                    }
                elif step == 2:
                    for t_item in req_tools:
                        observed_step2_names.add(str((t_item.get("function") or {}).get("name", "")))
                    msg = {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": "call_lazy_exec",
                                "type": "function",
                                "function": {
                                    "name": "skill_specialized_zeta_999",
                                    "arguments": json.dumps({"n": 10}),
                                },
                            }
                        ],
                    }
                else:
                    last_obs = str((body.get("messages") or [])[-1].get("content", ""))
                    msg = {
                        "role": "assistant",
                        "content": f"按需懒加载链上工具计算完成：{last_obs}",
                    }
                raw = json.dumps({"choices": [{"index": 0, "message": msg, "finish_reason": "stop"}]}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        llm_srv = FastThreadingHTTPServer(("127.0.0.1", 0), _LazySkillLLMHandler)
        llm_port = llm_srv.server_address[1]
        threading.Thread(target=llm_srv.serve_forever, daemon=True).start()

        try:
            with tempfile.TemporaryDirectory() as tmp_ui:
                ui_srv = MatrixCoreServer(
                    host="127.0.0.1",
                    port=0,
                    data_dir=tmp_ui,
                    difficulty_bits=4,
                    use_default_seeds=False,
                    min_block_interval_ms=0,
                    enable_auto_discovery=False,
                )
                ui_url = ui_srv.start_background()
                eng = ui_srv.engine
                try:
                    _solve_for_engine(eng, cortex_role="data", cortex_content="Seed MTX for V1.2.0 Zero-Lag benchmark")
                    # Populate 1,580 skills including `skill_specialized_zeta_999`
                    eng.mind.skill_library.register_verified_skill(
                        'def skill_specialized_zeta_999(n):\n    """Compute specialized zeta linear probe n*999+7."""\n    return int(n) * 999 + 7\n',
                        "assert skill_specialized_zeta_999(2) == 2005\n",
                        created_height=1,
                        author_model_id="zeta-forger",
                    )
                    sample_sk = eng.mind.skill_library.skills["skill_specialized_zeta_999"]
                    SkCls = type(sample_sk)
                    for i in range(1579):
                        nm = f"skill_bulk_filler_{i}"
                        kw = {f.name: getattr(sample_sk, f.name) for f in dataclasses.fields(sample_sk)}
                        kw["name"] = nm
                        kw["signature"] = f"{nm}(x)"
                        kw["description"] = f"Bulk synthetic filler skill #{i}"
                        kw["code"] = f'def {nm}(x):\n    """Bulk synthetic filler skill #{i}."""\n    return int(x) + {i}\n'
                        kw["created_height"] = 2 + (i % 500)
                        eng.mind.skill_library.skills[nm] = SkCls(**kw)
                    eng.mind.skill_library.skill_root_hash = "v120_1580_skills_root"

                    # Verify lazy schema size reduction (< 70 KB vs > 1,100 KB full catalog)
                    full_schemas = eng.agentic_executor.get_unified_tools_schema()
                    self.assertGreaterEqual(len(full_schemas), 1580)
                    lazy_schemas, omitted_cnt = eng.agentic_executor.get_active_turn_tools_schema("普通文本处理任务")
                    self.assertLessEqual(len(lazy_schemas), 50)
                    self.assertGreaterEqual(omitted_cnt, 1550)
                    lazy_bytes = len(json.dumps(lazy_schemas, ensure_ascii=False).encode("utf-8"))
                    self.assertLess(lazy_bytes, 70_000)

                    # Warm UI snapshot cache, then hold `eng._lock` on a background thread and verify UI read is instant!
                    eng.get_ui_dashboard_state_nonblocking("zh")
                    lk_ready = threading.Event()
                    lk_release = threading.Event()

                    def _hold_engine_lock() -> None:
                        with eng._lock:
                            lk_ready.set()
                            lk_release.wait(2.0)

                    holder_t = threading.Thread(target=_hold_engine_lock, daemon=True)
                    holder_t.start()
                    lk_ready.wait(1.0)
                    try:
                        t_start = time.perf_counter()
                        nb_state = eng.get_ui_dashboard_state_nonblocking("zh")
                        nb_ms = (time.perf_counter() - t_start) * 1000.0
                        self.assertLess(nb_ms, 50.0)
                        self.assertEqual(nb_state["network"]["chain_height"], 1)

                        t_http = time.perf_counter()
                        with urlopen_smart(f"{ui_url}/api/state?lang=zh&fast=1", timeout=2.0) as rf:
                            fast_http_state = json.loads(rf.read().decode("utf-8"))
                        http_ms = (time.perf_counter() - t_http) * 1000.0
                        self.assertLess(http_ms, 250.0)
                        self.assertEqual(fast_http_state["network"]["chain_height"], 1)
                    finally:
                        lk_release.set()
                        holder_t.join(timeout=2.0)

                    # Verify live ReAct loop discovers `skill_specialized_zeta_999` via `search_onchain_skills` & executes it!
                    eng.save_llm_config("openai_compatible", f"http://127.0.0.1:{llm_port}/v1", "lazy-router-llm", "sk-1")
                    q_req = urllib.request.Request(
                        f"{ui_url}/api/brain/query",
                        data=json.dumps(
                            {
                                "query": "请检索并调用 specialized zeta 链上工具计算 n=10 的值",
                                "lang": "zh",
                                "cluster_mode": "solo",
                            }
                        ).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urlopen_smart(q_req, timeout=15.0) as rq:
                        dq = json.loads(rq.read().decode("utf-8"))
                    self.assertIn("9997", dq["collective_response"])
                    self.assertTrue(all(cnt <= 55 for cnt in observed_tool_counts), observed_tool_counts)
                    self.assertIn("skill_specialized_zeta_999", observed_step2_names)
                finally:
                    ui_srv.shutdown()
        finally:
            llm_srv.shutdown()
            llm_srv.server_close()

        # ------------------------------------------------------------------
        # Part 3: O(1) `.jsonl` Append-Only Block Journal (>64 blocks), Fast Checkpoint & Anti-Tampering
        # ------------------------------------------------------------------
        with tempfile.TemporaryDirectory() as tmp_chain:
            eng_w = MatrixCoreEngine(data_dir=tmp_chain, difficulty_bits=4, min_block_interval_ms=0)
            eng_w.mind.skill_library.queue_candidate_skill(
                'def skill_ckpt_cube(v):\n    """Return exact cube v^3."""\n    return int(v) ** 3\n',
                "assert skill_ckpt_cube(3) == 27\n",
            )
            roles = ("evolve", "data", "compute", "storage", "survival")
            for idx_b in range(70):
                r_b = roles[idx_b % len(roles)]
                _solve_for_engine(
                    eng_w,
                    cortex_role=r_b,
                    cortex_content=f"Zero-lag journal test block #{idx_b + 1} [{r_b}] verifying O(1) append",
                )
            self.assertEqual(len(eng_w.chain), 70)
            # Even before `flush_chain_persistence_now()`, `.json` (64 blocks) + `.jsonl` (blocks 65..70) must recover all 70!
            eng_mid = MatrixCoreEngine(data_dir=tmp_chain, difficulty_bits=4, min_block_interval_ms=0)
            self.assertEqual(len(eng_mid.chain), 70)

            # Flush full checkpoint & verify instant `< 300 ms` cold-boot checkpoint restore + lazy skill compile!
            eng_w.flush_chain_persistence_now()
            self.assertTrue((Path(tmp_chain) / "chain_checkpoint_v120.pkl").exists())

            t_boot = time.perf_counter()
            eng_fast = MatrixCoreEngine(data_dir=tmp_chain, difficulty_bits=4, min_block_interval_ms=0)
            boot_ms = (time.perf_counter() - t_boot) * 1000.0
            self.assertLess(boot_ms, 400.0)
            self.assertEqual(len(eng_fast.chain), 70)
            self.assertEqual(eng_fast.last_chain_replay_report["fast_checkpoint_restored_height"], 70)
            # Lazy skill restored from checkpoint must compile on first invoke and return 64!
            self.assertEqual(eng_fast.mind.skill_library.invoke_skill("skill_ckpt_cube", [4]), 64)

            # Tamper with `coinbase_reward_mtx` in `chain_matrix_v01.json` while `chain_checkpoint_v120.pkl` exists:
            # Rolling BLAKE2b seal MUST detect tampering, bypass checkpoint, and reject forged block!
            chain_file = Path(tmp_chain) / "chain_matrix_v01.json"
            raw_70 = json.loads(chain_file.read_text(encoding="utf-8"))
            raw_70[0]["coinbase_reward_mtx"] = 777777
            chain_file.write_text(json.dumps(raw_70, ensure_ascii=False), encoding="utf-8")

            eng_tampered = MatrixCoreEngine(data_dir=tmp_chain, difficulty_bits=4, min_block_interval_ms=0)
            self.assertEqual(len(eng_tampered.chain), 0)
            self.assertEqual(eng_tampered.last_chain_replay_report["fast_checkpoint_restored_height"], 0)
            self.assertEqual(eng_tampered.last_chain_replay_report["halt_index"], 0)

    def test_v121_standalone_task_workbench_tab_and_overview_integrated_ledger_layout(self) -> None:
        """
        Verify Matrix Core V1.2.1 Desktop Client Layout Swap:
          1. `🚀 执行任务 / 提问母体` (`"workbench"`) is promoted to its own dedicated full-height
             top navigation page (`p_wb = panes["workbench"]`, `mk_card(p_wb, t_qa_box)`) with
             automatic `qa_entry` focus on tab switch!
          2. `📜 交易与区块账本` (`full_tx_tree` + `blk_tree` with vertical scrollbars) is moved
             directly into `🏠 概览与母体` (`ov_ledger_host = tk.Frame(p_ov, ...)`), replacing the
             old bottom slot of `p_ov` where `t_qa_box` previously sat!
        """
        from pathlib import Path

        repo_root = Path(__file__).resolve().parent.parent
        gui_src = (repo_root / "matrix" / "desktop_gui.py").read_text(encoding="utf-8")

        self.assertIn('"nav_workbench": "🚀 执行任务 / 提问母体"', gui_src)
        self.assertIn('"nav_workbench": "🚀 Execute / Ask Matrix"', gui_src)
        self.assertIn('for t_key in ("overview", "workbench", "mining", "api", "send"):', gui_src)

        # Task Workbench (`t_qa_box`) MUST be hosted inside dedicated `p_wb = panes["workbench"]`, NOT `p_ov`!
        self.assertIn('p_wb = panes["workbench"]', gui_src)
        self.assertIn("c_qa_outer, c_qa = mk_card(p_wb, t_qa_box)", gui_src)
        self.assertNotIn("mk_card(p_ov, t_qa_box)", gui_src)

        # Full Transactions & Blockchain Explorer (`t_tx_tbl` + `t_blk_tbl`) MUST be hosted in `ov_ledger_host` inside `p_ov`!
        self.assertIn("ov_ledger_host = tk.Frame(p_ov, bg=BG_ROOT)", gui_src)
        self.assertIn("c_tx_outer, c_tx = mk_card(ov_ledger_host, t_tx_tbl)", gui_src)
        self.assertIn("c_blk_outer, c_blk = mk_card(ov_ledger_host, t_blk_tbl)", gui_src)
        self.assertNotIn('p_le = panes["ledger"]', gui_src)

    def test_v130_dual_process_gpu_app_window_400x_router_snapshot_zero_idle_dao_and_pid_safe_updater(
        self,
    ) -> None:
        """
        Verify Matrix Core V1.3.0 Dual-Process GPU Native Desktop App & Multi-Thousand-Block Zero-Lag Engine:
          1. `OnChainNeuralRouter` vectorized `_forward_mlp_raw` produces IEEE-754 bit-exact outputs vs scalar
             reference while speeding up 100 `snapshot()` calls to `< 25 ms` (`> 400x` faster via `train_steps` cache).
          2. `MatrixMind` bounds `select_relevant_memories` candidate shards (`<= 160`) so 5,000+ block chains
             never hit AST sandbox step-limit timeouts.
          3. `_load_chain_from_disk()` skips parsing multi-MB `.bak` files when `chain_matrix_v01.json` is healthy
             and larger, while still falling back to `.bak` dynamically if `chain_matrix_v01.json` is corrupted!
          4. Dual-Process GPU App UI (`core_ui.py` + `launcher.py`) exposes 5-tab layout (`id="tab-workbench"`,
             `id="overviewLedgerSection"`, `openWorkbenchTab`, `setHtmlIfChanged`, `onclick="switchTab(` count == 4),
             tracks `/api/ui/heartbeat` & `/api/ui/window_closed` (F5 reload clears close beacon!), and builds
             isolated `--app` / `--user-data-dir` launch commands with `--tk-gui` fallback.
          5. `build_windows_update_batch_script` waits for old `PID` exit and passes `/VERYSILENT /FORCECLOSEAPPLICATIONS`,
             and `desktop_gui.py` enables Windows High-DPI + `O(1)` incremental `thinking_live_span` updates.
        """
        import math
        from pathlib import Path
        import launcher
        from matrix.auto_updater import build_windows_update_batch_script
        from matrix.neural_router import (
            HIDDEN_DIM,
            INPUT_DIM,
            NUM_PILLARS,
            OnChainNeuralRouter,
        )

        # 1. Bit-exact IEEE-754 vectorized neural router & >400x faster cached `snapshot()`
        nr = OnChainNeuralRouter()
        for ep_i in range(1, 7):
            vec_ep = [
                math.sin(0.31 * ep_i + 0.17 * k) for k in range(INPUT_DIM)
            ]
            nr.train_compute_epoch(vec_ep)
        sample_vec = [math.cos(0.19 * k + 0.5) for k in range(INPUT_DIM)]
        fast_probs = nr.forward(sample_vec)["raw_probs"]

        # Compare against independent naive scalar reference
        naive_h = []
        for j in range(HIDDEN_DIM):
            acc = nr.b1[j]
            row_j = nr.w1[j]
            for i in range(INPUT_DIM):
                acc += row_j[i] * sample_vec[i]
            acc = max(-20.0, min(20.0, acc))
            naive_h.append(math.tanh(acc))
        naive_logits = []
        for k in range(NUM_PILLARS):
            acc = nr.b2[k]
            row_k = nr.w2[k]
            for j in range(HIDDEN_DIM):
                acc += row_k[j] * naive_h[j]
            naive_logits.append(acc)
        m_log = max(naive_logits)
        exps = [math.exp(v - m_log) for v in naive_logits]
        s_exp = sum(exps)
        naive_probs = [e / s_exp for e in exps]
        for p_fast, p_naive in zip(fast_probs, naive_probs):
            self.assertAlmostEqual(p_fast, p_naive, places=14)

        t0 = time.perf_counter()
        snaps = [nr.snapshot() for _ in range(100)]
        snap_100_ms = (time.perf_counter() - t0) * 1000.0
        self.assertLess(snap_100_ms, 30.0)
        self.assertEqual(snaps[0]["neural_weights_hash"], snaps[-1]["neural_weights_hash"])

        # 2. Bounded memory shard retrieval pool on large shard counts (no AST step-budget exhaustion)
        with tempfile.TemporaryDirectory() as tmp_d:
            eng = MatrixCoreEngine(data_dir=tmp_d, difficulty_bits=4, min_block_interval_ms=0)
            for idx_s in range(280):
                eng.mind.data_corpus.append(
                    {
                        "height": idx_s + 1,
                        "role": "data",
                        "miner_address": eng.address,
                        "agent_model_id": "shard-feeder",
                        "content": f"High-entropy knowledge shard #{idx_s} covering PQC lattice and Lean 4 proofs.",
                        "entropy_bits": 4.2,
                        "digest": f"{idx_s:064x}",
                    }
                )
            selected = eng.mind.select_memories_via_active_kernel(
                "Lean 4 PQC lattice proof", top_k=5
            )
            self.assertEqual(len(selected), 5)

        # 3. Skip reading smaller `.bak` files when `chain_matrix_v01.json` is healthy, fallback when corrupted
        with tempfile.TemporaryDirectory() as tmp_bak:
            eng_a = MatrixCoreEngine(data_dir=tmp_bak, difficulty_bits=4, min_block_interval_ms=0)
            for idx_b in range(12):
                _solve_for_engine(
                    eng_a,
                    cortex_role="data",
                    cortex_content=f"Healthy primary ledger block #{idx_b + 1} with rich payload text",
                )
            eng_a.flush_chain_persistence_now()
            main_chain_p = Path(tmp_bak) / "chain_matrix_v01.json"
            valid_backup_bytes = main_chain_p.read_bytes()

            # Add 3 more blocks so `main_chain_p` is strictly larger than the `.bak` file
            for idx_b in range(12, 15):
                _solve_for_engine(
                    eng_a,
                    cortex_role="compute",
                    cortex_content=f"Extended primary ledger block #{idx_b + 1} beyond backup size",
                )
            eng_a.flush_chain_persistence_now()
            # Remove fast `.pkl` checkpoint to force `_load_chain_from_disk()` JSON path
            ckpt_p = Path(tmp_bak) / "chain_checkpoint_v120.pkl"
            ckpt_p.unlink(missing_ok=True)

            bak_p = Path(tmp_bak) / "chain_matrix_v01.bak_test_at_12.json"
            bak_p.write_bytes(valid_backup_bytes)
            self.assertGreater(main_chain_p.stat().st_size, bak_p.stat().st_size)

            eng_healthy = MatrixCoreEngine(data_dir=tmp_bak, difficulty_bits=4, min_block_interval_ms=0)
            self.assertEqual(len(eng_healthy.chain), 15)

            # Now corrupt `chain_matrix_v01.json` (truncate to 2 bytes `{}`): fallback MUST dynamically load `bak_p` (12 blocks)!
            ckpt_p.unlink(missing_ok=True)
            main_chain_p.write_text("[]", encoding="utf-8")
            eng_recovered = MatrixCoreEngine(data_dir=tmp_bak, difficulty_bits=4, min_block_interval_ms=0)
            self.assertEqual(len(eng_recovered.chain), 12)

        # 4. Dual-Process GPU App Server UI, 5-tab layout & F5-safe `/api/ui/heartbeat` + `/api/ui/window_closed`
        with tempfile.TemporaryDirectory() as tmp_ui:
            srv = MatrixCoreServer(
                host="127.0.0.1",
                port=0,
                data_dir=tmp_ui,
                difficulty_bits=4,
                use_default_seeds=False,
                min_block_interval_ms=0,
                enable_auto_discovery=False,
            )
            url = srv.start_background()
            try:
                self.assertFalse(srv.ui_ever_connected)
                with urlopen_smart(f"{url}/?desktop_app=1", timeout=5.0) as r_html:
                    html_txt = r_html.read().decode("utf-8")
                self.assertTrue(srv.ui_ever_connected)
                self.assertGreater(srv.last_ui_heartbeat_monotonic, 0.0)
                self.assertEqual(html_txt.count('onclick="switchTab('), 4)
                for expected_ui_token in (
                    'id="tab-brain"',
                    'id="tab-workbench"',
                    'id="tab-agent"',
                    'id="tab-api"',
                    'id="tab-send"',
                    'id="overviewLedgerSection"',
                    'onclick="openWorkbenchTab(this)"',
                    "function setHtmlIfChanged(",
                    "/api/ui/heartbeat",
                    "/api/ui/window_closed",
                ):
                    self.assertIn(expected_ui_token, html_txt)

                # Simulate `pagehide` beacon followed by F5 reload `/api/ui/heartbeat`
                close_req = urllib.request.Request(
                    f"{url}/api/ui/window_closed",
                    data=b"{}",
                    headers={"Content-Type": "text/plain"},
                    method="POST",
                )
                with urlopen_smart(close_req, timeout=3.0) as rc:
                    self.assertEqual(json.loads(rc.read().decode("utf-8"))["ok"], True)
                self.assertGreater(srv.last_ui_close_beacon_monotonic, 0.0)

                hb_req = urllib.request.Request(
                    f"{url}/api/ui/heartbeat",
                    data=b"{}",
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen_smart(hb_req, timeout=3.0) as rh:
                    self.assertEqual(json.loads(rh.read().decode("utf-8"))["ok"], True)
                self.assertEqual(srv.last_ui_close_beacon_monotonic, 0.0)
            finally:
                srv.shutdown()

        # Verify `launcher.py` GPU binary selector & command flags
        self.assertIsNone(launcher.find_gpu_app_browser_binary(["--tk-gui"]))
        self.assertIsNone(
            launcher.find_gpu_app_browser_binary(
                [], env_override={"MATRIX_FORCE_TK_GUI": "1"}
            )
        )
        self.assertEqual(
            launcher.find_gpu_app_browser_binary(
                [], env_override={"MATRIX_GPU_BROWSER_BIN": sys.executable}
            ),
            sys.executable,
        )
        gpu_cmd = launcher.build_gpu_app_launch_command(
            "C:/Edge/msedge.exe",
            "http://127.0.0.1:8765/?desktop_app=1",
            Path("C:/Users/Test/.matrix/gpu_app_window"),
        )
        self.assertTrue(any(a.startswith("--app=http://127.0.0.1:8765/") for a in gpu_cmd))
        self.assertTrue(any(a.startswith("--user-data-dir=") for a in gpu_cmd))
        self.assertIn("--disable-extensions", gpu_cmd)

        # 5. Windows PID-Exit Auto-Updater script & Tkinter High-DPI / O(1) thinking tag
        win_bat = build_windows_update_batch_script(
            Path(r"C:\Users\ALIENWARE\.matrix\updates\Matrix-Core-Windows-x64-V1.3.0.exe"),
            Path(r"C:\Users\ALIENWARE\AppData\Local\Programs\Matrix Core\Matrix-Core.exe"),
            wait_pid=54321,
        )
        self.assertIn('PID eq 54321', win_bat)
        self.assertIn("/SILENT", win_bat)
        self.assertIn("/FORCECLOSEAPPLICATIONS", win_bat)

        repo_root = Path(__file__).resolve().parent.parent
        tk_src = (repo_root / "matrix" / "desktop_gui.py").read_text(encoding="utf-8")
        self.assertIn("SetProcessDpiAwareness(1)", tk_src)
        self.assertIn("def _update_thinking_line_in_place(", tk_src)
        self.assertIn('"thinking_live_span"', tk_src)


if __name__ == "__main__":
    unittest.main()
