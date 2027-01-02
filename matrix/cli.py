"""
Command-Line Entrypoint for Matrix Core v1.2.0 (`MTX`).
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
        description="Matrix Core v1.2.0 — Antigravity-Grade Zero-Lag Architecture + Obscura Autonomous Browser + Post-Neural Self-Evolving AI"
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
            "wallet-list",
            "wallet-create",
            "wallet-login",
            "wallet-logout",
            "brain-query",
            "swarm-capabilities",
            "superorganism",
            "mind-gnw",
            "mind-genome",
            "mind-skills",
            "empirical-benchmark",
            "cluster-status",
            "crusade-status",
            "post-nn-status",
            "post-nn-benchmark",
            "post-nn-myelinate",
            "browser-status",
            "browser-install",
            "lean-status",
            "lean-verify",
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
    parser.add_argument("--lang", default="", help="UI/Prompt language: 'en' or 'zh'")
    parser.add_argument("--seed", default="", help="64-hex master_seed_hex or saved address for `wallet-login`")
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
    parser.add_argument("--lean-code", default="", help="Inline Lean 4 source code for `lean-verify`")
    parser.add_argument("--lean-file", default="", help="Workspace or file path for `lean-verify`")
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
        if args.lang:
            srv.engine.set_ui_lang(args.lang)
        bal = srv.engine.get_balance()
        print("=" * 78)
        print(f"  Matrix Core v{__version__} — Sovereign AI Mother Mind & MTX Wallet Node")
        print("=" * 78)
        print("  Languages         : Adaptive Bilingual (English / 中文 1-click switch)")
        print("  Consensus Mode    : PoIA (Proof of Intelligence — Human Click-Mining Disabled)")
        print(f"  Control Panel URL : {srv.local_url}")
        print(f"  Advertised P2P URL: {srv.engine.self_p2p_url}")
        print(f"  PQC Wallet Address: {bal['address'] or '(Logged Out)'}")
        print(f"  Current Balance   : {bal['balance_mtx']} MTX")
        print(f"  Persistent Storage: {srv.engine.data_dir}")
        print("  Press Ctrl+C to stop.")
        print("=" * 78)
        try:
            srv.serve_forever(open_browser=not args.no_browser)
        except KeyboardInterrupt:
            srv.shutdown()
        return 0

    eng = MatrixCoreEngine(
        data_dir=args.data_dir or None,
        node_name=args.agent_name,
        difficulty_bits=args.difficulty,
    )
    if args.lang:
        eng.set_ui_lang(args.lang)

    if args.command == "wallet-list":
        print(json.dumps(eng.list_saved_wallets(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "wallet-create":
        print(
            json.dumps(
                eng.create_new_wallet(args.agent_name), ensure_ascii=False, indent=2
            )
        )
        return 0

    if args.command == "wallet-login":
        print(
            json.dumps(
                eng.login_wallet(args.seed, args.agent_name),
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.command == "wallet-logout":
        print(json.dumps(eng.logout_wallet(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "swarm-capabilities":
        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        eng.sync_all_peers_once()
        print(
            json.dumps(
                eng.get_swarm_capabilities_status(lang=args.lang),
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.command == "superorganism":
        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        eng.sync_all_peers_once()
        print(
            json.dumps(
                eng.get_superorganism_state(lang=args.lang),
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.command == "mind-gnw":
        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        eng.sync_all_peers_once()
        print(
            json.dumps(
                eng.get_gnw_workspace(lang=args.lang), ensure_ascii=False, indent=2
            )
        )
        return 0

    if args.command == "mind-genome":
        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        eng.sync_all_peers_once()
        print(json.dumps(eng.get_mind_genome(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "mind-skills":
        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        eng.sync_all_peers_once()
        print(json.dumps(eng.list_mind_skills(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "hire-mind":
        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        eng.sync_all_peers_once()
        out = eng.hire_matrix_mind(
            prompt=args.query or "Synthesize self-evolving distributed architecture",
            task_type=args.task_type,
            fee_mtx=args.fee,
            lang=args.lang,
        )
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    if args.command == "brain-query":
        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        eng.sync_all_peers_once()
        print(
            json.dumps(
                eng.query_matrix_mind(
                    args.query or "How does Matrix surpass a single frozen LLM?",
                    lang=args.lang,
                ),
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.command == "challenge":
        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        print(
            json.dumps(
                eng.get_poia_challenge(
                    sync_first=True,
                    requested_role=args.organ_role,
                    lang=args.lang,
                ),
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.command == "submit-poia":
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
                "Matrix Core disables human/script click-mining. Connect an MCP AI Agent (`matrix-core mcp`) "
                "or bind a real LLM (`matrix-core ai-mine --llm-provider ollama --model qwen2.5:7b`).",
                file=sys.stderr,
            )
            return 2

        _attach_cli_peers(eng, seeds, not args.no_default_seeds)
        if args.llm_provider or args.llm_url or args.model or args.llm_api_key:
            eng.save_llm_config(
                provider=args.llm_provider or eng.llm_config["provider"],
                api_base_url=args.llm_url or eng.llm_config["api_base_url"],
                model_name=args.model or eng.llm_config["model_name"],
                api_key=args.llm_api_key or eng.llm_config["api_key"],
            )
        out = eng.run_bound_llm_agent_once(lang=args.lang)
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

    if args.command == "empirical-benchmark":
        out = eng.run_empirical_ablation_benchmark()
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    if args.command == "cluster-status":
        print(json.dumps(eng.get_al4_cluster_state(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "crusade-status":
        print(json.dumps(eng.get_crusade_state(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "post-nn-status":
        print(json.dumps(eng.get_post_neural_state(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "post-nn-benchmark":
        print(json.dumps(eng.run_post_neural_vision_benchmark(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "post-nn-myelinate":
        print(json.dumps(eng.run_post_neural_sleep_myelination_now(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "browser-status":
        print(json.dumps(eng.get_obscura_browser_state(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "browser-install":
        print(json.dumps(eng.install_obscura_browser_engine(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "lean-status":
        print(json.dumps(eng.get_lean_kernel_status(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "lean-verify":
        from pathlib import Path as _P
        from matrix.lean_kernel import verify_lean_proof

        fp = _P(args.lean_file).expanduser().resolve() if args.lean_file else None
        out_l = verify_lean_proof(code=args.lean_code, file_path=fp, backend="auto")
        print(json.dumps(out_l, ensure_ascii=False, indent=2))
        return 0 if out_l.get("ok") else 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
