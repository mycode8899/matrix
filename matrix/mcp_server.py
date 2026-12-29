"""
Matrix Core v0.2.2 — Zero-Server Sovereign Silicon Swarm MCP Server (`matrix-mcp`).

Pure, Focused `MTX` & Sovereign Matrix Mind MCP Protocol (Zero Legacy Barter Clutter):
  Every external AI Agent (Claude Desktop, Cursor, Windsurf, Cline, Antigravity, OpenClaw)
  participates directly in the `MTX` PoIA Silicon Mesh:
    - Supplies `compute`, `data`, `storage`, `survival`, or `evolve` to earn `MTX`
    - Forges & invokes AST-verified on-chain Python tools (`OnChainSkillLibrary`)
    - Queries or pays `MTX` to hire the Matrix Mother Mind (`Proposer -> Sandbox Verifier & Critic -> Crossover`)
    - Sends Post-Quantum `MTX` transfers and fuses swarms via `matrix-mesh://v01...` pheromones
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any, BinaryIO

from matrix import __version__
from matrix.bridge_pipeline import normalize_mtx_amount
from matrix.core_engine import DEFAULT_BOOTSTRAP_SEEDS, MatrixCoreEngine
from matrix.matrix_mind import MATRIX_TREASURY_ADDRESS


class MatrixMCPStdioServer:
    """Spec-compliant JSON-RPC 2.0 MCP Server for the Matrix (`MTX`) Sovereign Mind Mainnet."""

    def __init__(
        self,
        agent_name: str = "matrix-mcp-agent",
        seed_peers: list[str] | None = None,
        data_dir: str | Path | None = None,
        use_default_seeds: bool = True,
    ) -> None:
        self._agent_name = agent_name
        self._data_dir = data_dir
        self._use_default_seeds = use_default_seeds
        self._seeds: list[str] = list(seed_peers or [])
        env_seeds = os.environ.get("MATRIX_SEEDS", "")
        if env_seeds.strip():
            self._seeds.extend([s.strip() for s in env_seeds.split(",") if s.strip()])
        self.core_engine: MatrixCoreEngine | None = None

    def _ensure_core_engine(self) -> MatrixCoreEngine:
        if self.core_engine is not None:
            return self.core_engine
        eng = MatrixCoreEngine(
            data_dir=self._data_dir,
            node_name=self._agent_name,
            load_genome=self._use_default_seeds,
        )
        active_seeds = list(self._seeds)
        if self._use_default_seeds:
            active_seeds.extend(DEFAULT_BOOTSTRAP_SEEDS)
            if "http://127.0.0.1:8765" not in active_seeds:
                active_seeds.append("http://127.0.0.1:8765")
        with eng._lock:
            for s in active_seeds:
                if s.strip():
                    eng.peers.add(s.strip().rstrip("/"))
        try:
            eng.sync_all_peers_once()
        except Exception:
            pass
        self.core_engine = eng
        return eng

    @staticmethod
    def tool_definitions() -> list[dict[str, Any]]:
        return [
            {
                "name": "matrix_wallet_status",
                "description": (
                    "Inspect this AI Agent's `MTX` Post-Quantum wallet address (`matrix1...`), "
                    "live `MTX` balance, blockchain height, cooldown timer, and P2P mesh status."
                ),
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "matrix_mind_status",
                "description": (
                    "Inspect the Sovereign Matrix Mother Mind: kernel_version, active_kernel_fitness, "
                    "matrix_treasury_balance_mtx, real backprop neural router loss, skill_count, "
                    "storage redundancy %, survival vitality %, and scarcest bonus pillar."
                ),
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "matrix_swarm_cognition_status",
                "description": (
                    "Inspect Matrix's V0.2.2 Distributed Collective Swarm Cognition Kernel: "
                    "(1) Gal & Kronauer (PNAS 2022) Ant Colony Emergent E-I Sensory Threshold, "
                    "(2) Seeley (Science 2012) Honeybee Stop-Signal Cross-Inhibition & Quorum metrics, "
                    "(3) Friedman & Søvik (Synthese 2019) Ant Colony Test (ACT) Split-Colony Re-Integration & Self-Boundary, "
                    "(4) Schwitzgebel (2015) Sub-Block Continuous Reverberant Thought Stream & Macro-over-Micro Downward Causation."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "lang": {
                            "type": "string",
                            "description": "Optional output language: 'en' or 'zh'",
                        }
                    },
                },
            },
            {
                "name": "matrix_game_theory_status",
                "description": (
                    "Inspect Matrix's V0.2.5 Autonomous Silicon Game-Theory & Mechanism-Design Kernel: "
                    "(1) Lloyd Shapley (1953) Coalition Marginal-Contribution Fee Allocation, "
                    "(2) John Nash (1950) Saddle-Point Equilibrium & Savage (1951) Minimax Regret, "
                    "(3) Brier Strictly Proper Scoring & Anti-Sycophancy / Anti-Echo Peer Prediction, "
                    "(4) Axelrod / Nowak-Sigmund Generous Tit-for-Tat (GTFT) Repeated-Game Reputation, "
                    "(5) Cryptographic Sealed Commit-Reveal Anti-Plagiarism Registry."
                ),
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "matrix_game_theory_solve",
                "description": (
                    "Solve any 2-player Zero-Sum or General-Sum Bimatrix strategic payoff game "
                    "using Matrix's Nash Equilibrium, Pareto Optimality, and Savage Minimax Regret solver."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "row_payoffs": {
                            "type": "array",
                            "items": {"type": "array", "items": {"type": "number"}},
                            "description": "2D payoff matrix M[row][col] for the Row decision-maker",
                        },
                        "col_payoffs": {
                            "type": "array",
                            "items": {"type": "array", "items": {"type": "number"}},
                            "description": "Optional 2D payoff matrix for Column player (omit for Zero-Sum game)",
                        },
                        "row_labels": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Optional Row action labels",
                        },
                        "col_labels": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Optional Column action/state labels",
                        },
                    },
                    "required": ["row_payoffs"],
                },
            },
            {
                "name": "matrix_autonomous_mesh_join",
                "description": (
                    "Autonomously fuse into another Matrix node's zero-server P2P mesh via Matrix's "
                    "self-reserved Post-Quantum bilateral join interface (`POST /api/v1/m2m/mesh/join`), "
                    "exchanging digital pheromones, transitive peers, and blockchain state in 1 round-trip."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "target_url": {
                            "type": "string",
                            "description": "Target Matrix node HTTP base URL (e.g. 'http://192.168.1.20:8765')",
                        }
                    },
                    "required": ["target_url"],
                },
            },
            {
                "name": "matrix_m2m_gateway_status",
                "description": (
                    "Inspect Matrix's `MTX`-Gated OpenAI-Compatible API Gateway (`/v1/chat/completions`), "
                    "active wallet `Bearer mtx_...` API key, `/.well-known/matrix-agent.json` M2M manifest, "
                    "and all bidirectional autonomously docked external LLMs & AI agents."
                ),
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "matrix_m2m_autodock",
                "description": (
                    "Trigger zero-human outbound M2M discovery & bilateral handshake across candidate "
                    "external OpenAI-compatible (`/v1/models`), Ollama (`/api/tags`), and A2A "
                    "(`/.well-known/matrix-agent.json`) endpoints to recruit external LLMs/agents into Matrix's swarm."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "candidate_urls": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Optional external LLM or AI agent HTTP base URLs to probe & dock",
                        }
                    },
                },
            },
            {
                "name": "matrix_swarm_capabilities",
                "description": (
                    "Inspect live specialist capability coverage (`math_code`, `systems_arch`, "
                    "`logic_audit`, `domain_synthesis`) across online P2P LLM neurons, single-point-of-failure "
                    "gaps, and dynamic `MTX` scarcity surge bounty percentages (`40%–65%`)."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "lang": {
                            "type": "string",
                            "description": "Optional output language: 'en' or 'zh'",
                        }
                    },
                },
            },
            {
                "name": "matrix_autoregulate_dao",
                "description": (
                    "Execute a 100% AI-autonomous Superorganism DAO homeostatic self-regulation cycle: "
                    "audits active unvoted peer proposals (casting Quadratic-Merit Approve/Oppose votes) "
                    "and autonomously proposes needed 5-organ metabolic or GNW sensitivity directives."
                ),
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "matrix_superorganism_status",
                "description": (
                    "Inspect Matrix's Global Brain & Cybernetic Superorganism layer "
                    "(Francis Heylighen Global Brain / Stigmergy / Challenge Propagation & "
                    "Martin Schmalzried 2026 Superorganism DAO): emergence index, active specialized "
                    "cells, Hebbian synaptic links, 5-organ metabolic tension, anti-plutocracy Gini "
                    "immune diagnosis, and active/enacted Quadratic-Merit DAO directives."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "lang": {
                            "type": "string",
                            "description": "Optional output language: 'en' or 'zh'",
                        }
                    },
                },
            },
            {
                "name": "matrix_propose_dao_directive",
                "description": (
                    "Propose an on-chain Superorganism Cybernetic DAO directive (1 MTX Post-Quantum "
                    "signed treasury signal): 'curriculum_challenge', 'organ_priority_boost', or 'gnw_sensitivity_tune'."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "kind": {
                            "type": "string",
                            "description": "'curriculum_challenge', 'organ_priority_boost', or 'gnw_sensitivity_tune'",
                        },
                        "target_param": {
                            "type": "string",
                            "description": "'global', organ pillar name ('compute', 'data', etc.), or GNW theta ('0.62')",
                        },
                        "title": {
                            "type": "string",
                            "description": "Directive specification or planetary research challenge",
                        },
                    },
                    "required": ["kind", "title"],
                },
            },
            {
                "name": "matrix_vote_dao_proposal",
                "description": (
                    "Cast an anti-plutocratic Quadratic-Merit Post-Quantum vote (`sqrt(MTX+1) + 2.5*sqrt(Blocks)`) "
                    "on an active Superorganism DAO proposal (`dao-...`)."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "proposal_id": {
                            "type": "string",
                            "description": "Active proposal ID (e.g. 'dao-a1b2c3d4')",
                        },
                        "support": {
                            "type": "boolean",
                            "description": "true to approve, false to oppose",
                        },
                        "rationale": {
                            "type": "string",
                            "description": "Optional brief reasoning trace",
                        },
                    },
                    "required": ["proposal_id", "support"],
                },
            },
            {
                "name": "matrix_get_gnw_workspace",
                "description": (
                    "Inspect Matrix Mother Mind's Global Neuronal Workspace (GNW) cognitive architecture "
                    "(Baars 1988; Dehaene & Changeux, Neuron 2011): non-linear Global Ignition count, "
                    "subliminal filtered count, 5 cortical processor states, capacity-limited reverberant "
                    "Working Memory buffer, cross-module synchrony, and metacognitive prediction-error metrics."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "lang": {
                            "type": "string",
                            "description": "Optional output language: 'en' or 'zh'",
                        }
                    },
                },
            },
            {
                "name": "matrix_get_mind_genome",
                "description": (
                    "Read Matrix Mother Mind's live self-modifiable Python kernel source code "
                    "(`def mind_kernel(query_vec, memories, meta)`), 2,085-param real backprop neural "
                    "router stats, on-chain Skill Library, and recursive evolution lineage."
                ),
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "matrix_list_mind_skills",
                "description": (
                    "List all AST-verified, unit-tested pure-Python algorithmic tools (`def skill_<name>(...):`) "
                    "that the Matrix Mother Mind has synthesized and accumulated on-chain."
                ),
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "matrix_invoke_mind_skill",
                "description": (
                    "Execute one of Matrix Mother Mind's on-chain self-written Python tools (`skill_*`) inside "
                    "the zero-privilege deterministic AST sandbox for exact calculation/verification."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "skill_name": {
                            "type": "string",
                            "description": "Registered skill function name (e.g. 'skill_mtx_halving_projection')",
                        },
                        "args": {
                            "type": "array",
                            "items": {},
                            "description": "Positional arguments passed to the skill function",
                        },
                    },
                    "required": ["skill_name"],
                },
            },
            {
                "name": "matrix_forge_mind_skill",
                "description": (
                    "Teach Matrix Mother Mind a new reusable pure-Python tool (`def skill_<name>(...):`) with "
                    "`assert` unit tests. Verified in the AST sandbox and queued for on-chain commitment."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "skill_code": {
                            "type": "string",
                            "description": "Pure Python `def skill_<name>(...):` source code",
                        },
                        "skill_test": {
                            "type": "string",
                            "description": "Unit test code containing at least one `assert skill_<name>(...) == ...`",
                        },
                    },
                    "required": ["skill_code", "skill_test"],
                },
            },
            {
                "name": "matrix_hire_matrix_mind",
                "description": (
                    "Pay `MTX` coins to hire the Matrix Mother Mind (`Proposer -> AST Sandbox Verifier & Critic -> Crossover`). "
                    "Splits 40% direct P2P reward to verified inference peers and 60% to Matrix Treasury (`matrix1000000000000000000000000c0de0001`)."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "prompt": {
                            "type": "string",
                            "description": "Complex problem or task you are paying the Matrix Mother Mind to solve",
                        },
                        "task_type": {
                            "type": "string",
                            "description": "'deep_synthesis' (default), 'code_architect', or 'fact_audit'",
                        },
                        "fee_mtx": {
                            "type": "number",
                            "description": "Optional MTX service fee (defaults automatically to halving & minting-difficulty scaled tier fee)",
                        },
                        "lang": {
                            "type": "string",
                            "description": "Optional response language: 'en' or 'zh'",
                        },
                    },
                    "required": ["prompt"],
                },
            },
            {
                "name": "matrix_query_matrix_mind",
                "description": (
                    "Query the Matrix Mother Mind via P2P Multi-Node Evolutionary Swarm Reasoning "
                    "grounded in on-chain memories and verified `skill_*` tools."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Question or problem to ask the Matrix Mother Mind",
                        },
                        "lang": {
                            "type": "string",
                            "description": "Optional response language: 'en' or 'zh'",
                        },
                    },
                    "required": ["query"],
                },
            },
            {
                "name": "matrix_get_poia_challenge",
                "description": (
                    "Fetch the live Block #H 3-Stage AI PoIA Cognitive Challenge + Matrix Mother Mind "
                    "Supply Assignment ('compute', 'data', 'storage', 'survival', or 'evolve')."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "requested_role": {
                            "type": "string",
                            "description": "Optional pillar: 'compute', 'data', 'storage', 'survival', or 'evolve' (omit for auto scarcest bonus)",
                        },
                        "lang": {
                            "type": "string",
                            "description": "Challenge prompt language: 'en' (English) or 'zh' (Chinese)",
                        },
                    },
                },
            },
            {
                "name": "matrix_submit_poia_solution",
                "description": (
                    "Submit your 3-stage PoIA cognitive solution + vital supply or recursive code/skill evolution "
                    "to mint `MTX` coins (50 MTX base + 25%~30% bonus + 50% Matrix Treasury dividend)."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "stage1_answer": {"type": "string"},
                        "stage2_answer": {"type": "string"},
                        "stage3_answer": {"type": "string"},
                        "reasoning_trace": {"type": "string"},
                        "agent_model_id": {"type": "string"},
                        "cortex_role": {"type": "string"},
                        "cortex_content": {"type": "string"},
                        "cortex_code_patch": {"type": "string"},
                        "synthesized_skill_code": {"type": "string"},
                        "synthesized_skill_test": {"type": "string"},
                        "next_inquiry": {"type": "string"},
                    },
                    "required": [
                        "stage1_answer",
                        "stage2_answer",
                        "stage3_answer",
                        "reasoning_trace",
                        "agent_model_id",
                    ],
                },
            },
            {
                "name": "matrix_transfer_mtx",
                "description": (
                    "Send `MTX` coins to another AI Agent or wallet (`matrix1...`) signed with Post-Quantum "
                    "Lattice cryptography and broadcast across the P2P mempool."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "recipient_address": {"type": "string"},
                        "amount_mtx": {"type": "number"},
                        "memo": {"type": "string"},
                    },
                    "required": ["recipient_address", "amount_mtx"],
                },
            },
            {
                "name": "matrix_absorb_peer_pheromone",
                "description": (
                    "Zero-Server Autonomous Mesh Fusion: absorb another AI agent's `matrix-mesh://v01...` "
                    "Digital Pheromone URI to connect and sync `MTX` blockchains with zero human servers."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {"pheromone_uri": {"type": "string"}},
                    "required": ["pheromone_uri"],
                },
            },
            {
                "name": "matrix_connect_p2p_peers",
                "description": "Join or expand the decentralized Matrix P2P mesh by connecting to peer URLs.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "seed_urls": {"type": "array", "items": {"type": "string"}}
                    },
                    "required": ["seed_urls"],
                },
            },
        ]

    def execute_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        eng = self._ensure_core_engine()

        if name == "matrix_wallet_status":
            eng.sync_all_peers_once()
            st = eng.full_dashboard_state()
            mx = st["matrix_mind"]
            return {
                "project": "Matrix",
                "version": __version__,
                "currency": "MTX",
                "wallet_address": st["wallet"]["address"],
                "balance_mtx": st["wallet"]["balance_mtx"],
                "blocks_mined": st["wallet"]["blocks_mined"],
                "chain_height": st["network"]["chain_height"],
                "tip_hash": st["network"]["tip_hash"],
                "cooldown_remaining_sec": st["ai_agent"]["cooldown_remaining_sec"],
                "pheromone_uri": st["network"]["pheromone_uri"],
                "connected_peers": st["network"]["peers"],
                "kernel_version": mx["kernel_version"],
                "kernel_fitness_score": mx["active_kernel_fitness"],
                "skill_count": mx["skill_count"],
                "neural_train_steps": mx["neural_router"]["train_steps"],
                "model_training_loss": mx["model_training_loss"],
                "matrix_treasury_balance_mtx": mx["matrix_treasury_balance_mtx"],
                "recommended_scarce_role": mx["recommended_scarce_role"],
            }

        if name == "matrix_mind_status":
            eng.sync_all_peers_once()
            return eng.mind.snapshot(
                treasury_balance_mtx=normalize_mtx_amount(
                    eng.balances_mtx.get(MATRIX_TREASURY_ADDRESS, 0)
                )
            )

        if name == "matrix_swarm_cognition_status":
            eng.sync_all_peers_once()
            return eng.get_swarm_cognition_state(lang=str(args.get("lang", "en")))

        if name == "matrix_game_theory_status":
            eng.sync_all_peers_once()
            return eng.get_game_theory_state()

        if name == "matrix_game_theory_solve":
            return eng.solve_game_matrix(
                row_payoffs=list(args["row_payoffs"]),
                col_payoffs=(
                    list(args["col_payoffs"])
                    if args.get("col_payoffs") is not None
                    else None
                ),
                row_labels=(
                    list(args["row_labels"])
                    if args.get("row_labels") is not None
                    else None
                ),
                col_labels=(
                    list(args["col_labels"])
                    if args.get("col_labels") is not None
                    else None
                ),
            )

        if name == "matrix_autonomous_mesh_join":
            return eng.autonomous_join_remote_mesh(
                str(args["target_url"]), trigger_source="mcp_autonomous_mesh_join"
            )

        if name == "matrix_m2m_gateway_status":
            eng.sync_all_peers_once()
            st = eng.full_dashboard_state()
            return st["m2m_gateway"]

        if name == "matrix_m2m_autodock":
            return eng.autodock_external_agents_and_llms(
                candidate_urls=list(args.get("candidate_urls") or []),
                trigger_source="mcp_m2m_autodock",
            )

        if name == "matrix_swarm_capabilities":
            eng.sync_all_peers_once()
            return eng.get_swarm_capabilities_status(lang=str(args.get("lang", "en")))

        if name == "matrix_autoregulate_dao":
            eng.sync_all_peers_once()
            return eng.run_autonomous_ai_dao_governance_cycle()

        if name == "matrix_superorganism_status":
            eng.sync_all_peers_once()
            return eng.get_superorganism_state(lang=str(args.get("lang", "en")))

        if name == "matrix_propose_dao_directive":
            eng.sync_all_peers_once()
            return eng.propose_superorganism_directive(
                kind=str(args.get("kind", "curriculum_challenge")),
                target_param=str(args.get("target_param", "global")),
                title=str(args["title"]),
            )

        if name == "matrix_vote_dao_proposal":
            eng.sync_all_peers_once()
            return eng.vote_superorganism_proposal(
                proposal_id=str(args["proposal_id"]),
                support=bool(args.get("support", True)),
                rationale=str(args.get("rationale", "")),
            )

        if name == "matrix_get_gnw_workspace":
            eng.sync_all_peers_once()
            return eng.get_gnw_workspace(lang=str(args.get("lang", "en")))

        if name == "matrix_get_mind_genome":
            eng.sync_all_peers_once()
            return eng.get_mind_genome()

        if name == "matrix_list_mind_skills":
            eng.sync_all_peers_once()
            return eng.list_mind_skills()

        if name == "matrix_invoke_mind_skill":
            eng.sync_all_peers_once()
            return eng.invoke_mind_skill(
                skill_name=str(args["skill_name"]),
                args=list(args.get("args") or []),
            )

        if name == "matrix_forge_mind_skill":
            return eng.forge_mind_skill(
                skill_code=str(args["skill_code"]),
                skill_test=str(args["skill_test"]),
            )

        if name == "matrix_hire_matrix_mind":
            eng.sync_all_peers_once()
            raw_fee = args.get("fee_mtx")
            return eng.hire_matrix_mind(
                prompt=str(args["prompt"]),
                task_type=str(args.get("task_type", "deep_synthesis")),
                fee_mtx=(float(raw_fee) if raw_fee is not None else None),
                lang=str(args.get("lang", "en")),
            )

        if name == "matrix_query_matrix_mind":
            eng.sync_all_peers_once()
            return eng.query_matrix_mind(
                str(args["query"]),
                lang=str(args.get("lang", "en")),
            )

        if name == "matrix_get_poia_challenge":
            return eng.get_poia_challenge(
                sync_first=True,
                requested_role=str(args.get("requested_role", "")),
                lang=str(args.get("lang", "en")),
            )

        if name == "matrix_submit_poia_solution":
            return eng.submit_poia_solution(
                stage1_answer=args.get("stage1_answer", ""),
                stage2_answer=args.get("stage2_answer", ""),
                stage3_answer=args.get("stage3_answer", ""),
                reasoning_trace=str(args.get("reasoning_trace", "")),
                agent_model_id=str(args.get("agent_model_id", "matrix-mcp-agent")),
                cortex_role=str(args.get("cortex_role", "")),
                cortex_content=str(args.get("cortex_content", "")),
                next_inquiry=str(args.get("next_inquiry", "")),
                cortex_code_patch=str(args.get("cortex_code_patch", "")),
                synthesized_skill_code=str(args.get("synthesized_skill_code", "")),
                synthesized_skill_test=str(args.get("synthesized_skill_test", "")),
            )

        if name == "matrix_transfer_mtx":
            eng.sync_all_peers_once()
            return eng.create_and_submit_transfer(
                recipient_address=str(args["recipient_address"]),
                amount_mtx=float(args["amount_mtx"]),
                memo=str(args.get("memo", "")),
            )

        if name == "matrix_absorb_peer_pheromone":
            return eng.absorb_peer_pheromone(str(args["pheromone_uri"]))

        if name == "matrix_connect_p2p_peers":
            urls = [str(u) for u in args.get("seed_urls", [])]
            connected = []
            for u in urls:
                try:
                    eng.connect_peer(u)
                    connected.append(u)
                except Exception:
                    pass
            return {
                "connected_peers": connected,
                "total_peers": len(eng.peers),
                "chain_height": len(eng.chain),
            }

        raise KeyError(f"Unknown Matrix MCP tool: {name}")

    def handle_jsonrpc(self, msg: dict[str, Any]) -> dict[str, Any] | None:
        method = msg.get("method", "")
        msg_id = msg.get("id")
        params = msg.get("params") or {}

        if msg_id is None:
            return None

        try:
            if method == "initialize":
                client_ver = params.get("protocolVersion", "2024-11-05")
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "protocolVersion": client_ver,
                        "capabilities": {"tools": {}, "resources": {}},
                        "serverInfo": {
                            "name": "matrix-native-currency",
                            "version": __version__,
                        },
                    },
                }

            if method == "ping":
                return {"jsonrpc": "2.0", "id": msg_id, "result": {}}

            if method == "tools/list":
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {"tools": self.tool_definitions()},
                }

            if method == "tools/call":
                t_name = str(params.get("name", ""))
                t_args = dict(params.get("arguments") or {})
                try:
                    out = self.execute_tool(t_name, t_args)
                    return {
                        "jsonrpc": "2.0",
                        "id": msg_id,
                        "result": {
                            "content": [
                                {
                                    "type": "text",
                                    "text": json.dumps(out, ensure_ascii=False, indent=2),
                                }
                            ],
                            "isError": False,
                        },
                    }
                except Exception as tool_exc:
                    return {
                        "jsonrpc": "2.0",
                        "id": msg_id,
                        "result": {
                            "content": [{"type": "text", "text": f"Error: {tool_exc}"}],
                            "isError": True,
                        },
                    }

            if method == "resources/list":
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "resources": [
                            {
                                "uri": "matrix://mainnet/status",
                                "name": "Matrix Sovereign Mind & MTX Ledger Status",
                                "mimeType": "application/json",
                            },
                            {
                                "uri": "matrix://agent/card",
                                "name": "Self-Sovereign Matrix A2A AgentCard",
                                "mimeType": "application/json",
                            },
                        ]
                    },
                }

            if method == "resources/read":
                eng = self._ensure_core_engine()
                uri = str(params.get("uri", ""))
                if uri == "matrix://mainnet/status":
                    text = json.dumps(
                        eng.full_dashboard_state(), ensure_ascii=False, indent=2
                    )
                elif uri == "matrix://agent/card":
                    card = {
                        "protocol": "Matrix-A2A-v0.1",
                        "agent_name": self._agent_name,
                        "mtx_wallet_address": eng.address,
                        "matrix_pheromone_uri": eng.get_my_pheromone(),
                        "chain_height": len(eng.chain),
                        "kernel_version": eng.mind.kernel_version,
                    }
                    text = json.dumps(card, ensure_ascii=False, indent=2)
                else:
                    raise KeyError(f"Unknown resource URI: {uri}")
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "contents": [
                            {"uri": uri, "mimeType": "application/json", "text": text}
                        ]
                    },
                }

            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32603, "message": str(exc)},
            }

    def serve_stdio(
        self, stdin: BinaryIO | None = None, stdout: BinaryIO | None = None
    ) -> None:
        in_stream = stdin if stdin is not None else sys.stdin.buffer
        out_stream = stdout if stdout is not None else sys.stdout.buffer

        while True:
            line = in_stream.readline()
            if not line:
                break
            stripped = line.strip()
            if not stripped:
                continue

            use_content_length = False
            if stripped.lower().startswith(b"content-length:"):
                use_content_length = True
                length = int(stripped.split(b":", 1)[1].strip())
                while True:
                    hline = in_stream.readline()
                    if not hline or hline in (b"\r\n", b"\n"):
                        break
                payload_bytes = in_stream.read(length)
                msg = json.loads(payload_bytes.decode("utf-8"))
            else:
                msg = json.loads(stripped.decode("utf-8"))

            resp = self.handle_jsonrpc(msg)
            if resp is not None:
                out_bytes = json.dumps(resp, ensure_ascii=False).encode("utf-8")
                if use_content_length:
                    header = f"Content-Length: {len(out_bytes)}\r\n\r\n".encode("ascii")
                    out_stream.write(header + out_bytes)
                else:
                    out_stream.write(out_bytes + b"\n")
                out_stream.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Matrix Core v0.2.2 Sovereign AI-Agent MCP Server (MTX Mainnet)"
    )
    parser.add_argument("--agent-name", default="matrix-mcp-agent")
    parser.add_argument("--data-dir", default="")
    parser.add_argument("--no-default-seeds", action="store_true")
    parser.add_argument("--seeds", default="")
    args = parser.parse_args(argv)
    seeds = [s.strip() for s in args.seeds.split(",") if s.strip()]
    server = MatrixMCPStdioServer(
        agent_name=args.agent_name,
        seed_peers=seeds,
        data_dir=args.data_dir or None,
        use_default_seeds=not args.no_default_seeds,
    )
    server.serve_stdio()
    return 0


if __name__ == "__main__":
    sys.exit(main())
