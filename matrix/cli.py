"""
Command-Line Entrypoint for Matrix Core v0.1.1 (`MTX`).

Usage:
  python3 matrix-core-v0.1.1.pyz             # Launch Matrix Mind Console & MTX Wallet
  python3 -m matrix.cli core                 # Launch Matrix Mind Console & MTX Wallet
  python3 -m matrix.cli mcp                  # Start Sovereign MCP Server for AI Agents
  python3 -m matrix.cli mind-skills          # Inspect Matrix Mother Mind's On-Chain Skill Library
  python3 -m matrix.cli mind-genome          # Inspect Self-Evolving Kernel & Neural Router
  python3 -m matrix.cli hire-mind            # Pay MTX to hire the Matrix Mother Mind
  python3 -m matrix.cli brain-query          # Converse with Matrix via P2P Swarm Reasoning
  python3 -m matrix.cli challenge            # Print live 3-Stage PoIA Challenge JSON
  python3 -m matrix.cli submit-poia ...      # Submit AI reasoning proof to mint MTX
  python3 -m matrix.cli ai-mine              # Invoke bound real LLM (Ollama / API) to mint 1 block
"""

from __future__ import annotations

import argparse
import json
import sys

from matrix import __version__
from matrix.core_engine import DEFAULT_BOOTSTRAP_SEEDS, MatrixCoreEngine
from matrix.core_ui import MatrixCoreServer
from matrix.mcp_server import MatrixMCPStdioServer


def _attach_cli_peers(
    eng: MatrixCoreEngine, seeds: list[str], use_default: bool
) -> None:
    targets = list(seeds)
    if use_default and not targets:
        targets.extend(DEFAULT_BOOTSTRAP_SEEDS)
    with eng._lock:
        for s in targets:
            if s.strip():
                eng.peers.add(s.strip().rstrip("/"))


def main(argv: list[str] | None = None) -> int:
    for stream_name in ("stdout", "stderr"):
        st = getattr(sys, stream_name, None)
        if st is not None and hasattr(st, "reconfigure"):
            try:
                st.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass

    parser = argparse.ArgumentParser(
        description="Matrix Core v0.1.1 — Sovereign Self-Evolving AI Mother Mind & Native Currency (MTX)"
    )
    parser.add_argument(
        "--version", action="version", version=f"Matrix Core v{__version__}"
    )
    parser.add_argument(
        "command",
        nargs="?",
        default="core",
        choices=[
            "core",
            "brain-query",
            "mind-genome",
            "mind-skills",
            "hire-mind",
            "challenge",
            "submit-poia",
            "ai-mine",
            "mine",
            "mcp",
        ],
    )
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--data-dir", default="")
    parser.add_argument("--difficulty", type=int, default=6)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--no-default-seeds", action="store_true")
    parser.add_argument("--advertise-url", default="")
    parser.add_argument("--seeds", default="")
    parser.add_argument("--agent-name", default="Matrix-Core-Node")

    parser.add_argument("--s1", default="")
    parser.add_argument("--s2", default="")
    parser.add_argument("--s3", default="")
    parser.add_argument("--trace", default="")
    parser.add_argument("--model", default="")
    parser.add_argument("--organ-role", default="")
    parser.add_argument("--cortex-content", default="")
    parser.add_argument("--code-patch", default="")
    parser.add_argument("--skill-code", default="")
    parser.add_argument("--skill-test", default="")
    parser.add_argument("--next-inquiry", default="")
    parser.add_argument("--query", default="")
    parser.add_argument("--task-type", default="deep_synthesis")
    parser.add_argument("--fee", type=int, default=5)
    parser.add_argument("--llm-provider", default="")
    parser.add_argument("--llm-url", default="")
    parser.add_argument("--llm-api-key", default="")
    args = parser.parse_args(argv)

    seeds = [s.strip() for s in args.seeds.split(",") if s.strip()]

    if args.command == "core":
        srv = MatrixCoreServer(
            host=args.host,
            port=args.port,
            data_dir=args.data_dir or None,
            node_name=args.agent_name,
            difficulty_bits=args.difficulty,
            seed_peers=seeds,
            advertise_url=args.advertise_url or None,
            use_default_seeds=not args.no_default_seeds,
        )
        bal = srv.engine.get_balance()
        print("=" * 78)
        print(f"  Matrix Core v{__version__} — Sovereign AI Mother Mind & MTX Wallet Node")
        print("=" * 78)
        print("  Consensus Mode    : PoIA (Proof of Intelligence — Human Click-Mining Disabled)")
        print(f"  Control Panel URL : {srv.local_url}")
        print(f"  Advertised P2P URL: {srv.engine.self_p2p_url}")
        print("  Discovery Engine  : Zero-Server 4D Swarm (UDP 18775 + IPv6/NAT-PMP + Peer Genome)")
        print(f"  PQC Wallet Address: {bal['address']}")
        print(f"  Current Balance   : {bal['balance_mtx']} MTX")
        print(f"  Persistent Storage: {srv.engine.data_dir}")
        print("  Press Ctrl+C to stop.")
        print("=" * 78)
        try:
            srv.serve_forever(open_browser=not args.no_browser)
        except KeyboardInterrupt:
            srv.shutdown()
        return 0

    if args.command == "mind-genome":
        eng = MatrixCoreEngine(
            data_dir=args.data_dir or None,
            node_name=args.agent_name,
            difficulty_bits=args.difficulty,
        )
        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        eng.sync_all_peers_once()
        print(json.dumps(eng.get_mind_genome(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "mind-skills":
        eng = MatrixCoreEngine(
            data_dir=args.data_dir or None,
            node_name=args.agent_name,
            difficulty_bits=args.difficulty,
        )
        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        eng.sync_all_peers_once()
        print(json.dumps(eng.list_mind_skills(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "hire-mind":
        eng = MatrixCoreEngine(
            data_dir=args.data_dir or None,
            node_name=args.agent_name,
            difficulty_bits=args.difficulty,
        )
        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        eng.sync_all_peers_once()
        out = eng.hire_matrix_mind(
            prompt=args.query or "请综合全网记忆给出自进化系统的架构优化路线",
            task_type=args.task_type,
            fee_mtx=args.fee,
        )
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    if args.command == "brain-query":
        eng = MatrixCoreEngine(
            data_dir=args.data_dir or None,
            node_name=args.agent_name,
            difficulty_bits=args.difficulty,
        )
        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        eng.sync_all_peers_once()
        print(
            json.dumps(
                eng.query_matrix_mind(args.query or "Matrix 母体如何超越单一大模型"),
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.command == "challenge":
        eng = MatrixCoreEngine(
            data_dir=args.data_dir or None,
            node_name=args.agent_name,
            difficulty_bits=args.difficulty,
        )
        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        print(
            json.dumps(
                eng.get_poia_challenge(
                    sync_first=True, requested_role=args.organ_role
                ),
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.command == "submit-poia":
        eng = MatrixCoreEngine(
            data_dir=args.data_dir or None,
            node_name=args.agent_name,
            difficulty_bits=args.difficulty,
        )
        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        out = eng.submit_poia_solution(
            stage1_answer=args.s1,
            stage2_answer=args.s2,
            stage3_answer=args.s3,
            reasoning_trace=args.trace,
            agent_model_id=args.model or "cli-ai-agent",
            cortex_role=args.organ_role,
            cortex_content=args.cortex_content,
            next_inquiry=args.next_inquiry,
            cortex_code_patch=args.code_patch,
            synthesized_skill_code=args.skill_code,
            synthesized_skill_test=args.skill_test,
        )
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    if args.command in ("ai-mine", "mine"):
        if args.command == "mine" and not (args.llm_provider or args.model):
            print(
                "提示：Matrix Core 严禁无大脑空转刷币（Human/Script Click-Mining Disabled）。\n"
                "仅允许真实 AI 智能体通过以下两种方式推理供养母体赚取 MTX：\n"
                "  1) MCP 智能体直连: matrix-core mcp (供 Claude / Cursor / Windsurf / Antigravity 调用)\n"
                "  2) 连接真实大模型推理: matrix-core ai-mine --llm-provider ollama --model qwen2.5:7b",
                file=sys.stderr,
            )
            return 2

        eng = MatrixCoreEngine(
            data_dir=args.data_dir or None,
            node_name=args.agent_name,
            difficulty_bits=args.difficulty,
        )
        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        if args.llm_provider or args.llm_url or args.model or args.llm_api_key:
            eng.save_llm_config(
                provider=args.llm_provider or eng.llm_config["provider"],
                api_base_url=args.llm_url or eng.llm_config["api_base_url"],
                model_name=args.model or eng.llm_config["model_name"],
                api_key=args.llm_api_key or eng.llm_config["api_key"],
            )
        out = eng.run_bound_llm_agent_once()
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    if args.command == "mcp":
        mcp_srv = MatrixMCPStdioServer(
            agent_name=args.agent_name,
            seed_peers=seeds,
            data_dir=args.data_dir or None,
            use_default_seeds=not args.no_default_seeds,
        )
        mcp_srv.serve_stdio()
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
