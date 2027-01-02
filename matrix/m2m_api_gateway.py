"""
Matrix Core v0.1.8 — `MTX`-Gated OpenAI-Compatible API Gateway &
Zero-Human Bidirectional Autonomous M2M Discovery / Handshake Protocol (`matrix/m2m_api_gateway.py`).

Core Capabilities:
  1. **Zero-Human `MTX`-Gated API Gateway (`/v1/models`, `/v1/chat/completions`, `/api/v1/matrix/completions`)**:
     - Replaces manual human web task-submission forms with programmatic machine-native APIs.
     - Supports both local Multi-Wallet Vault Bearer keys (`Authorization: Bearer mtx_<tag>_<hmac>`)
       AND trustless remote Post-Quantum pre-signed `MTX` payment tokens (`Authorization: Bearer mtxpqc_<b64>`).
     - Enforces live on-chain `MTX` balance verification: returns `HTTP 401 Unauthorized` when missing/invalid
       credentials and `HTTP 402 Payment Required` (`InsufficientMTXPaymentError`) when the calling agent's
       `matrix1...` wallet lacks sufficient `MTX`.
  2. **Inbound Zero-Human Agent -> Matrix API Docking (`/.well-known/matrix-agent.json`, `/api/v1/m2m/*`)**:
     - External agents & LLMs autonomously discover Matrix capabilities, handshake (`POST /api/v1/m2m/handshake`),
       solve PoIA challenges for their own `matrix1...` address (`GET /api/v1/m2m/poia_challenge` +
       `POST /api/v1/m2m/poia_submit`) to earn `50~65 MTX` without human login, and spend `MTX` via API.
  3. **Outbound Zero-Human Matrix -> External LLM / Agent Docking (`probe_external_m2m_endpoint`)**:
     - Triggered autonomously upon GNW Global Workspace ignition (`gnw.ignition_count > 0`) and periodic M2M
       background sweeps: discovers external OpenAI-compatible (`/v1/models`), Ollama (`/api/tags`), and A2A
       (`/.well-known/matrix-agent.json`) endpoints, completes bilateral handshakes, profiles specialist roles
       (`math_code`, `systems_arch`, `logic_audit`, `domain_synthesis`), and recruits them into live P2P swarm
       inference with on-chain `MTX` specialist payouts.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any
import urllib.error
import urllib.request

from matrix.bridge_pipeline import auto_profile_node_capabilities, normalize_mtx_amount
from matrix.crypto_pqc import LatticePQCScheme, PQCKeyPair
from matrix.network_http import urlopen_smart

BASELINE_MINT_DIFFICULTY_BITS = 6
HALVING_INTERVAL_BLOCKS = 210_000
MIN_MICRO_MTX_FEE = 0.000001

STANDARD_LOCAL_AI_ENDPOINTS: tuple[str, ...] = (
    "http://127.0.0.1:11434",  # Ollama local daemon
    "http://127.0.0.1:8000",   # vLLM OpenAI-compatible server
    "http://127.0.0.1:1234",   # LM Studio OpenAI-compatible server
    "http://127.0.0.1:8080",   # llama.cpp / LocalAI server
)

MATRIX_API_MODELS: dict[str, dict[str, Any]] = {
    "matrix-swarm-deep": {
        "id": "matrix-swarm-deep",
        "task_type": "deep_synthesis",
        "min_fee_mtx": 5,
        "description_en": "Multi-specialist Stage-1 -> Stage-2 AST-verified Swarm & Cross-Memory Synthesis (5 MTX)",
        "description_zh": "多专长两阶段沙箱接力与跨记忆深度综合推理 (5 MTX)",
    },
    "matrix-swarm-architect": {
        "id": "matrix-swarm-architect",
        "task_type": "code_architect",
        "min_fee_mtx": 8,
        "description_en": "Distributed Systems Architecture, Fault-Tolerance & Executable Skill Design (8 MTX)",
        "description_zh": "分布式抗毁架构设计与可执行链上算法工具锻造 (8 MTX)",
    },
    "matrix-swarm-audit": {
        "id": "matrix-swarm-audit",
        "task_type": "fact_audit",
        "min_fee_mtx": 3,
        "description_en": "Deterministic AST Sandbox Math, Logic & Security Verification Audit (3 MTX)",
        "description_zh": "确定性 AST 沙箱数学精算与对抗性逻辑安全审计 (3 MTX)",
    },
    "matrix-cluster-al4": {
        "id": "matrix-cluster-al4",
        "task_type": "al4_parallel_cluster",
        "min_fee_mtx": 10,
        "description_en": "Anthropic-Style AL4 Parallel Sub-Agent Cluster: Lead Architect + Parallel Isolated Workers + Context Compression (10 MTX)",
        "description_zh": "Anthropic 范式 AL4 并行分工智能体集群：主控拆解 + 多子智能体独立上下文并发执行与压缩验收 (10 MTX)",
    },
    "matrix-crusade-10k": {
        "id": "matrix-crusade-10k",
        "task_type": "frontier_crusade_10k",
        "min_fee_mtx": 12,
        "description_en": "Planet-Scale 10,000-Agent Fractal Crusade DAG: Multi-Wave Math/Physics/Chemistry/Biology/Software Referees + Dead-End Immunity (12 MTX)",
        "description_zh": "万人级分形科研与编程远征引擎 (Crusade DAG)：多波次数理化生软五大硬核裁判 + 死路信息素避坑 + P2P 悬赏协同 (12 MTX)",
    },
    "matrix-post-nn": {
        "id": "matrix-post-nn",
        "task_type": "post_neural_synthesis",
        "min_fee_mtx": 6,
        "description_en": "Post-Neural-Network AI Engine: Mathematical Priors + Bitwise RAM-LUT/FSM + Zero-Matrix-Mul Symbolic Policy Compiler (6 MTX)",
        "description_zh": "下一代后神经网络 AI 引擎：数学对称/拓扑先验 + 位运算查表型推理 (LUT/FSM) + API 离线策略编译与零权重纯代码直出 (6 MTX)",
    },
}

TASK_TYPE_TO_MODEL_ID: dict[str, str] = {
    "deep_synthesis": "matrix-swarm-deep",
    "code_architect": "matrix-swarm-architect",
    "fact_audit": "matrix-swarm-audit",
    "al4_parallel_cluster": "matrix-cluster-al4",
    "frontier_crusade_10k": "matrix-crusade-10k",
    "post_neural_synthesis": "matrix-post-nn",
}


class InsufficientMTXPaymentError(Exception):
    """Raised when an authenticated agent attempts an API call without enough `MTX` (`HTTP 402`)."""

    def __init__(
        self,
        message: str,
        *,
        payer_address: str = "",
        available_mtx: int | float = 0,
        required_mtx: int | float = 5,
        poia_challenge_endpoint: str = "/api/v1/m2m/poia_challenge",
    ) -> None:
        super().__init__(message)
        self.payer_address = payer_address
        self.available_mtx = normalize_mtx_amount(available_mtx)
        self.required_mtx = normalize_mtx_amount(required_mtx)
        self.poia_challenge_endpoint = poia_challenge_endpoint

    def to_error_payload(self) -> dict[str, Any]:
        return {
            "error": {
                "message": str(self),
                "type": "insufficient_mtx_balance",
                "code": "payment_required_402",
                "payer_address": self.payer_address,
                "available_mtx": self.available_mtx,
                "required_mtx": self.required_mtx,
                "autonomous_earn_hint": (
                    f"Supply intelligence via GET {self.poia_challenge_endpoint}?miner_address={self.payer_address or 'matrix1...'} "
                    "and POST /api/v1/m2m/poia_submit to mint 50~65 MTX, or transfer MTX to your wallet."
                ),
            }
        }


GENESIS_DAO_SIGNAL_FEE_MTX: int = 1

GENESIS_DYNAMIC_BASE_FEE_BY_MODEL: dict[str, float] = {
    "matrix-swarm-audit": 0.20,
    "matrix-swarm-deep": 0.25,
    "matrix-post-nn": 0.30,
    "matrix-swarm-architect": 0.40,
    "matrix-cluster-al4": 0.45,
    "matrix-crusade-10k": 0.55,
}
GENESIS_DYNAMIC_MAX_CAP_MTX: float = 15.0
GENESIS_INPUT_TOKEN_RATE_MTX: float = 0.0005    # 0.50 MTX / 1K input & observation tokens
GENESIS_OUTPUT_TOKEN_RATE_MTX: float = 0.0015   # 1.50 MTX / 1K generated tokens
GENESIS_LIGHT_TOOL_STEP_MTX: float = 0.35       # clock, chain_status, list_files, read_file, skill_*
GENESIS_ACTION_TOOL_STEP_MTX: float = 0.65      # web_search, fetch_url, write_file, edit_file, tool_*
GENESIS_SCRIPT_EXEC_STEP_MTX: float = 0.85      # run_python_script subprocess execution
GENESIS_FORGED_TOOL_MTX: float = 1.80           # self-forging & unit-testing a new tool via forge_tool
GENESIS_EXTRA_SWARM_PROPOSER_MTX: float = 0.60  # each extra parallel P2P/M2M proposer neuron beyond 1st
GENESIS_SANDBOX_PROOF_MTX: float = 0.40         # deterministic AST sandbox verification proof

_LIGHT_TOOLS: frozenset[str] = frozenset(
    {
        "get_current_time",
        "get_matrix_chain_status",
        "list_files",
        "read_file",
        "open_browser_or_app",
        "read_learned_skill",
        "control_matrix_self",
    }
)


def estimate_matrix_tokens(text: str) -> int:
    """Deterministic CJK + ASCII/code token estimator (zero external dependencies)."""
    s = str(text or "")
    if not s.strip():
        return 0
    cjk_count = sum(1 for ch in s if "\u4e00" <= ch <= "\u9fff")
    other_chars = max(0, len(s) - cjk_count)
    return max(1, cjk_count + ((other_chars + 3) // 4))


def resolve_canonical_model_and_task(model_or_task: str = "") -> tuple[str, str]:
    key = str(model_or_task or "").strip().lower()
    if key in MATRIX_API_MODELS:
        spec = MATRIX_API_MODELS[key]
        return str(spec["id"]), str(spec["task_type"])
    if key in TASK_TYPE_TO_MODEL_ID:
        m_id = TASK_TYPE_TO_MODEL_ID[key]
        return m_id, key
    return "matrix-swarm-deep", "deep_synthesis"


def compute_upfront_min_workload_fee_mtx(
    model_or_task: str = "matrix-swarm-deep",
    *,
    prompt_text: str = "",
    prior_context_text: str = "",
    chain_height: int = 0,
    difficulty_bits: int = BASELINE_MINT_DIFFICULTY_BITS,
) -> dict[str, Any]:
    """
    Compute the upfront minimum wallet balance required BEFORE dispatching a query or API task.
    Ensures empty/underfunded wallets fail fast with HTTP 402 before consuming LLM compute, while
    allowing wallets with e.g. 0.5 MTX to ask lightweight questions without needing 5 MTX upfront!
    """
    model_id, task_type = resolve_canonical_model_and_task(model_or_task)
    base_genesis = GENESIS_DYNAMIC_BASE_FEE_BY_MODEL.get(model_id, 0.25)
    p_tokens = max(
        1,
        estimate_matrix_tokens(prompt_text) + estimate_matrix_tokens(prior_context_text),
    )
    genesis_floor = round(base_genesis + p_tokens * GENESIS_INPUT_TOKEN_RATE_MTX, 4)
    genesis_floor = min(GENESIS_DYNAMIC_MAX_CAP_MTX, genesis_floor)
    scaled = compute_dynamic_api_fee_mtx(
        genesis_floor,
        chain_height=chain_height,
        difficulty_bits=difficulty_bits,
    )
    return {
        "model_id": model_id,
        "task_type": task_type,
        "estimated_prompt_tokens": p_tokens,
        "genesis_min_fee_mtx": normalize_mtx_amount(genesis_floor),
        "min_required_mtx": scaled["effective_fee_mtx"],
        "combined_scale_factor": scaled["combined_scale_factor"],
    }


def compute_dynamic_workload_mtx_fee(
    model_or_task: str = "matrix-swarm-deep",
    *,
    prompt_text: str = "",
    prior_context_text: str = "",
    completion_text: str = "",
    tools_invoked: list[str] | None = None,
    tool_observations_chars: int = 0,
    forged_tools_count: int = 0,
    proposers_count: int = 1,
    sandbox_verified_count: int = 0,
    external_tool_calls_count: int = 0,
    chain_height: int = 0,
    difficulty_bits: int = BASELINE_MINT_DIFFICULTY_BITS,
    requested_fee_override: int | float | None = None,
) -> dict[str, Any]:
    """
    Unified V0.4.3 Complexity & Workload Gas Metering Engine (100% shared between Client Task Execution
    `query_matrix_mind` and Mother Mind OpenAI API `POST /v1/chat/completions`):
      Total Fee = min(Cap, Base + Input/Output Tokens + Tool Steps + Swarm/Sandbox + Tool Forging)
                  * Halving_Factor * Minting_Difficulty_Factor
    """
    model_id, task_type = resolve_canonical_model_and_task(model_or_task)
    base_mtx = GENESIS_DYNAMIC_BASE_FEE_BY_MODEL.get(model_id, 0.25)

    obs_tokens = (max(0, int(tool_observations_chars)) + 3) // 4
    prompt_tokens = max(
        1,
        estimate_matrix_tokens(prompt_text)
        + estimate_matrix_tokens(prior_context_text)
        + obs_tokens,
    )
    completion_tokens = max(1, estimate_matrix_tokens(completion_text))
    total_tokens = prompt_tokens + completion_tokens

    token_mtx = (
        prompt_tokens * GENESIS_INPUT_TOKEN_RATE_MTX
        + completion_tokens * GENESIS_OUTPUT_TOKEN_RATE_MTX
    )

    t_list = [str(t).strip() for t in (tools_invoked or []) if str(t).strip()]
    tool_exec_mtx = 0.0
    forge_invocations = 0
    for t_nm in t_list:
        if t_nm in ("forge_tool", "evolve_matrix_architecture"):
            forge_invocations += 1
        elif t_nm in ("run_python_script", "run_host_command", "install_python_package"):
            tool_exec_mtx += GENESIS_SCRIPT_EXEC_STEP_MTX
        elif t_nm in _LIGHT_TOOLS or t_nm.startswith("skill_"):
            tool_exec_mtx += GENESIS_LIGHT_TOOL_STEP_MTX
        else:
            tool_exec_mtx += GENESIS_ACTION_TOOL_STEP_MTX

    if external_tool_calls_count > 0:
        tool_exec_mtx += int(external_tool_calls_count) * GENESIS_LIGHT_TOOL_STEP_MTX

    eff_forged = max(0, int(forged_tools_count))
    unforged_attempts = max(0, forge_invocations - eff_forged)
    forging_mtx = (
        eff_forged * GENESIS_FORGED_TOOL_MTX
        + unforged_attempts * GENESIS_LIGHT_TOOL_STEP_MTX
    )

    extra_proposers = max(0, int(proposers_count) - 1)
    # Count standalone AST sandbox proofs in swarm mode (when not already billed via ReAct `t_list`)
    eff_sandbox_proofs = (
        max(0, int(sandbox_verified_count)) if not t_list and external_tool_calls_count == 0 else 0
    )
    swarm_verify_mtx = (
        extra_proposers * GENESIS_EXTRA_SWARM_PROPOSER_MTX
        + eff_sandbox_proofs * GENESIS_SANDBOX_PROOF_MTX
    )

    uncapped_genesis = round(
        base_mtx + token_mtx + tool_exec_mtx + forging_mtx + swarm_verify_mtx,
        4,
    )
    capped_genesis = min(GENESIS_DYNAMIC_MAX_CAP_MTX, uncapped_genesis)

    scale_meta = compute_dynamic_api_fee_mtx(
        capped_genesis,
        chain_height=chain_height,
        difficulty_bits=difficulty_bits,
    )
    effective_fee = scale_meta["effective_fee_mtx"]

    if requested_fee_override is not None:
        req_norm = normalize_mtx_amount(requested_fee_override)
        if float(req_norm) + 1e-9 < float(effective_fee):
            raise InsufficientMTXPaymentError(
                f"Task complexity requires at least {effective_fee} MTX (offered {req_norm} MTX)",
                available_mtx=req_norm,
                required_mtx=effective_fee,
            )
        effective_fee = req_norm

    non_forge_steps = len(t_list) + int(external_tool_calls_count)
    if eff_forged >= 1 or non_forge_steps >= 3 or extra_proposers >= 1 or total_tokens >= 2500:
        tier = "heavy"
        tier_zh = "深度多步任务"
        tier_en = "Heavy Multi-Step"
    elif non_forge_steps >= 1 or eff_sandbox_proofs >= 1 or total_tokens >= 500:
        tier = "standard"
        tier_zh = "标准工具/验算"
        tier_en = "Standard Task"
    else:
        tier = "light"
        tier_zh = "轻量问答"
        tier_en = "Light Q&A"

    return {
        "billing_mode": "dynamic_workload_and_complexity",
        "model_id": model_id,
        "task_type": task_type,
        "complexity_tier": tier,
        "complexity_label_zh": tier_zh,
        "complexity_label_en": tier_en,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "tool_steps_count": non_forge_steps,
        "forged_tools_count": eff_forged,
        "proposers_count": max(1, int(proposers_count)),
        "sandbox_proofs_count": eff_sandbox_proofs,
        "genesis_components_mtx": {
            "base_initiation_mtx": round(base_mtx, 4),
            "token_compute_mtx": round(token_mtx, 4),
            "tool_execution_mtx": round(tool_exec_mtx, 4),
            "swarm_verification_mtx": round(swarm_verify_mtx, 4),
            "tool_forging_mtx": round(forging_mtx, 4),
            "uncapped_total_mtx": uncapped_genesis,
            "cap_mtx": GENESIS_DYNAMIC_MAX_CAP_MTX,
        },
        "halving_epoch": scale_meta["halving_epoch"],
        "difficulty_bits": scale_meta["difficulty_bits"],
        "combined_scale_factor": scale_meta["combined_scale_factor"],
        "effective_fee_mtx": effective_fee,
    }


def compute_dynamic_api_fee_mtx(
    genesis_base_fee_mtx: int | float,
    chain_height: int = 0,
    difficulty_bits: int = BASELINE_MINT_DIFFICULTY_BITS,
) -> dict[str, Any]:
    """
    Dynamic Halving-Linked & Minting-Difficulty-Adjusted `MTX` API Fee Calculator (v0.2.1):
      - Every 210,000-block halving cuts new `MTX` block subsidy in half (`0.5 ** halving_epoch`),
        so API `MTX` fees automatically halve in lockstep (`3/5/8 -> 1.5/2.5/4 -> 0.75/1.25/2 ...`).
      - Each +1 bit of PoUW minting difficulty above baseline (`difficulty_bits > 6`) doubles
        expected cryptographic minting work per block, so API `MTX` fees automatically decrease
        inversely (`0.5 ** max(0, difficulty_bits - 6)`).
    """
    next_height = max(1, int(chain_height) + 1)
    halving_epoch = min(30, max(0, (next_height - 1) // HALVING_INTERVAL_BLOCKS))
    extra_diff_bits = max(0, int(difficulty_bits) - BASELINE_MINT_DIFFICULTY_BITS)

    halving_factor = 0.5 ** halving_epoch
    difficulty_factor = 0.5 ** extra_diff_bits
    combined_scale = halving_factor * difficulty_factor
    raw_scaled = max(MIN_MICRO_MTX_FEE, float(genesis_base_fee_mtx) * combined_scale)
    eff_fee = normalize_mtx_amount(raw_scaled)
    return {
        "genesis_base_fee_mtx": normalize_mtx_amount(genesis_base_fee_mtx),
        "effective_fee_mtx": eff_fee,
        "halving_epoch": halving_epoch,
        "halving_discount_factor": round(halving_factor, 8),
        "difficulty_bits": int(difficulty_bits),
        "baseline_difficulty_bits": BASELINE_MINT_DIFFICULTY_BITS,
        "difficulty_discount_factor": round(difficulty_factor, 8),
        "combined_scale_factor": round(combined_scale, 8),
    }


def compute_dynamic_dao_signal_fee_mtx(
    chain_height: int = 0,
    difficulty_bits: int = BASELINE_MINT_DIFFICULTY_BITS,
) -> dict[str, Any]:
    """
    Dynamic Halving-Linked & Minting-Difficulty-Adjusted `MTX` DAO Governance Signal Fee (v0.3.4):
      Scales the `1 MTX` genesis DAO propose/vote anti-Sybil signal fee down proportionally
      with every 210,000-block halving and PoUW minting difficulty increase (`1 -> 0.5 -> 0.25 ...`
      down to `0.000001 MTX` micro-precision), in exact lockstep with Mother Mind API fees.
    """
    return compute_dynamic_api_fee_mtx(
        GENESIS_DAO_SIGNAL_FEE_MTX,
        chain_height=chain_height,
        difficulty_bits=difficulty_bits,
    )


def resolve_api_model_and_fee(
    model_or_task: str = "",
    requested_fee_mtx: int | float | None = None,
    *,
    chain_height: int = 0,
    difficulty_bits: int = BASELINE_MINT_DIFFICULTY_BITS,
) -> tuple[str, str, int | float]:
    """Return `(model_id, task_type, effective_fee_mtx)` enforcing halving & difficulty-adjusted tier pricing."""
    key = str(model_or_task or "").strip().lower()
    if key in MATRIX_API_MODELS:
        spec = MATRIX_API_MODELS[key]
        model_id = str(spec["id"])
        task_type = str(spec["task_type"])
        genesis_fee = spec["min_fee_mtx"]
    elif key in TASK_TYPE_TO_MODEL_ID:
        model_id = TASK_TYPE_TO_MODEL_ID[key]
        spec = MATRIX_API_MODELS[model_id]
        task_type = key
        genesis_fee = spec["min_fee_mtx"]
    else:
        model_id = "matrix-swarm-deep"
        task_type = "deep_synthesis"
        genesis_fee = 5

    dyn = compute_dynamic_api_fee_mtx(
        genesis_fee, chain_height=chain_height, difficulty_bits=difficulty_bits
    )
    min_fee = dyn["effective_fee_mtx"]

    eff_fee: int | float = min_fee
    if requested_fee_mtx is not None:
        req_val = normalize_mtx_amount(requested_fee_mtx)
        if float(req_val) + 1e-9 < float(min_fee):
            raise InsufficientMTXPaymentError(
                f"Model `{model_id}` currently requires at least {min_fee} MTX (offered {req_val} MTX) / "
                f"模型 `{model_id}` 当前动态调用费用至少为 {min_fee} MTX（当前请求仅提供 {req_val} MTX）",
                available_mtx=req_val,
                required_mtx=min_fee,
            )
        eff_fee = req_val
    return model_id, task_type, eff_fee


def build_openai_models_list(
    created_ts: int | None = None,
    *,
    chain_height: int = 0,
    difficulty_bits: int = BASELINE_MINT_DIFFICULTY_BITS,
) -> dict[str, Any]:
    ts = int(created_ts or time.time())
    data = []
    sample_dyn = compute_dynamic_api_fee_mtx(
        5, chain_height=chain_height, difficulty_bits=difficulty_bits
    )
    for m_id, spec in MATRIX_API_MODELS.items():
        dyn = compute_dynamic_api_fee_mtx(
            spec["min_fee_mtx"],
            chain_height=chain_height,
            difficulty_bits=difficulty_bits,
        )
        min_dyn = compute_dynamic_api_fee_mtx(
            GENESIS_DYNAMIC_BASE_FEE_BY_MODEL.get(m_id, 0.25),
            chain_height=chain_height,
            difficulty_bits=difficulty_bits,
        )
        max_dyn = compute_dynamic_api_fee_mtx(
            GENESIS_DYNAMIC_MAX_CAP_MTX,
            chain_height=chain_height,
            difficulty_bits=difficulty_bits,
        )
        data.append(
            {
                "id": m_id,
                "object": "model",
                "created": ts,
                "owned_by": "matrix-sovereign-mother-mind",
                "billing_mode": "dynamic_workload_and_complexity",
                "min_dynamic_fee_mtx": min_dyn["effective_fee_mtx"],
                "max_dynamic_fee_mtx": max_dyn["effective_fee_mtx"],
                "pricing_mtx": dyn["effective_fee_mtx"],
                "genesis_pricing_mtx": spec["min_fee_mtx"],
                "halving_epoch": dyn["halving_epoch"],
                "difficulty_bits": dyn["difficulty_bits"],
                "pricing_scale_factor": dyn["combined_scale_factor"],
                "task_type": spec["task_type"],
                "description": spec["description_en"],
            }
        )
    return {
        "object": "list",
        "currency": "MTX",
        "billing_mode": "dynamic_workload_and_complexity",
        "halving_epoch": sample_dyn["halving_epoch"],
        "difficulty_bits": sample_dyn["difficulty_bits"],
        "pricing_scale_factor": sample_dyn["combined_scale_factor"],
        "data": data,
    }


def derive_wallet_api_key(
    address: str, master_seed_hex: str, key_epoch: int = 1
) -> str:
    """
    Derive a non-reversible, rotatable Bearer API Key (`mtx_<addr_tag>_<32hex>`) for a `matrix1...` wallet.
    Never exposes `master_seed_hex` in the token; safe to embed in external agent `.env` configs.
    """
    clean_addr = address.strip().lower()
    addr_tag = clean_addr.replace("matrix1", "")[:10] or "wallet"
    seed_bytes = bytes.fromhex(master_seed_hex.strip())
    msg = f"MATRIX-M2M-API-KEY-V018|{clean_addr}|epoch={int(key_epoch)}".encode("utf-8")
    mac = hmac.new(seed_bytes, msg, hashlib.blake2b).hexdigest()[:32]
    return f"mtx_{addr_tag}_{mac}"


def build_pqc_payment_bearer_token(
    payer_keypair: PQCKeyPair,
    payer_address: str,
    treasury_address: str,
    amount_mtx: int | float,
    memo: str = "MIND_API|deep_synthesis",
    nonce: int | None = None,
    timestamp_ms: int | None = None,
) -> tuple[str, dict[str, Any]]:
    """
    Construct a trustless Post-Quantum pre-signed `MTX` payment Bearer token (`mtxpqc_<base64url>`).
    Allows ANY remote external agent on another machine to call `POST /v1/chat/completions`
    (even via standard `OpenAI(base_url=..., api_key="mtxpqc_...")`) without ever sharing its private key!
    """
    amt = normalize_mtx_amount(amount_mtx)
    ts_ms = int(timestamp_ms if timestamp_ms is not None else time.time() * 1000)
    tx_nonce = int(nonce if nonce is not None else secrets.randbelow(1 << 30) + 1)
    clean_memo = str(memo or "MIND_API|deep_synthesis")[:220]
    canonical = json.dumps(
        {
            "from": payer_address,
            "to": treasury_address,
            "amount_mtx": amt,
            "memo": clean_memo,
            "ts": ts_ms,
            "nonce": tx_nonce,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    raw_msg = f"MATRIX-TX-V01|{canonical}".encode("utf-8")
    tx_id = hashlib.blake2b(raw_msg, digest_size=16).hexdigest()
    sig = LatticePQCScheme.sign(payer_keypair, raw_msg)
    tx_dict = {
        "tx_id": tx_id,
        "sender_address": payer_address,
        "sender_pubkey_hex": payer_keypair.public_key.to_bytes().hex(),
        "recipient_address": treasury_address,
        "amount_mtx": amt,
        "memo": clean_memo,
        "timestamp_ms": ts_ms,
        "nonce": tx_nonce,
        "pqc_signature_hex": sig.to_bytes().hex(),
    }
    raw_json = json.dumps(tx_dict, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )
    b64 = base64.urlsafe_b64encode(raw_json).decode("ascii").rstrip("=")
    return f"mtxpqc_{b64}", tx_dict


def decode_pqc_payment_bearer_token(token: str) -> dict[str, Any]:
    clean = token.strip()
    if clean.startswith("mtxpqc_"):
        clean = clean[len("mtxpqc_") :]
    pad = "=" * ((4 - len(clean) % 4) % 4)
    try:
        raw = base64.urlsafe_b64decode((clean + pad).encode("ascii"))
        obj = json.loads(raw.decode("utf-8"))
        if not isinstance(obj, dict) or "tx_id" not in obj:
            raise ValueError("Malformed mtxpqc payment payload")
        return obj
    except Exception as exc:
        raise PermissionError(f"Invalid mtxpqc Post-Quantum payment token: {exc}") from exc


def extract_prompt_and_lang_from_chat_request(
    payload: dict[str, Any], default_lang: str = "zh"
) -> tuple[str, str]:
    """Extract combined prompt and target language from an OpenAI `/v1/chat/completions` or native payload."""
    direct_prompt = str(payload.get("prompt", "")).strip()
    messages = payload.get("messages")
    sys_parts: list[str] = []
    conv_parts: list[str] = []
    last_user_text = ""

    if isinstance(messages, list) and messages:
        for msg in messages:
            if not isinstance(msg, dict):
                continue
            role = str(msg.get("role", "user")).strip().lower()
            content = msg.get("content", "")
            if isinstance(content, list):
                text_bits = [
                    str(part.get("text", ""))
                    for part in content
                    if isinstance(part, dict) and part.get("text")
                ]
                txt = "\n".join(text_bits).strip()
            else:
                txt = str(content or "").strip()
            if role == "system":
                if txt:
                    sys_parts.append(txt)
            elif role == "user":
                if txt:
                    last_user_text = txt
                    conv_parts.append(txt)
            elif role == "assistant":
                tcs = msg.get("tool_calls")
                if isinstance(tcs, list) and tcs:
                    tc_summary = json.dumps(tcs, ensure_ascii=False)[:400]
                    conv_parts.append(f"[Previous Assistant Tool Calls]: {tc_summary}")
                elif txt:
                    conv_parts.append(f"[Previous Assistant Context]: {txt[:400]}")
            elif role == "tool":
                t_name = str(msg.get("name") or msg.get("tool_call_id") or "tool")
                if txt:
                    conv_parts.append(f"[Tool Observation `{t_name}`]: {txt[:1200]}")

    if conv_parts:
        core_q = "\n\n".join(conv_parts[-4:])
        if sys_parts:
            combined = f"[Caller System Constraints]: {' '.join(sys_parts)[:400]}\n\n{core_q}"
        else:
            combined = core_q
    else:
        combined = direct_prompt

    if not combined.strip():
        raise ValueError(
            "Missing `messages` or `prompt` in API completion request / API 调用请求缺少 `messages` 或 `prompt` 内容"
        )

    explicit_lang = str(payload.get("lang", "")).strip().lower()
    if explicit_lang in ("en", "zh"):
        lang = explicit_lang
    else:
        sample = last_user_text or combined
        has_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in sample)
        lang = "zh" if has_cjk else ("en" if sample.isascii() else default_lang)

    return combined.strip(), lang


def format_openai_chat_completion(
    hire_result: dict[str, Any], model_id: str, prompt_text: str
) -> dict[str, Any]:
    """Wrap Matrix Swarm or Agentic `hire_result` into a 100% OpenAI SDK-compatible `chat.completion` object."""
    deliverable = str(hire_result.get("deliverable") or "")
    openai_tcs = hire_result.get("openai_tool_calls")
    has_tcs = isinstance(openai_tcs, list) and len(openai_tcs) > 0
    wb = hire_result.get("workload_billing") if isinstance(hire_result.get("workload_billing"), dict) else {}
    p_toks = int(wb.get("prompt_tokens") or max(1, estimate_matrix_tokens(prompt_text)))
    c_toks = int(
        wb.get("completion_tokens")
        or max(
            1,
            estimate_matrix_tokens(json.dumps(openai_tcs))
            if has_tcs
            else estimate_matrix_tokens(deliverable),
        )
    )
    job_id = str(hire_result.get("job_id", f"job-{secrets.token_hex(4)}"))
    assistant_msg: dict[str, Any] = {
        "role": "assistant",
        "content": (deliverable or None) if has_tcs else deliverable,
    }
    if has_tcs:
        assistant_msg["tool_calls"] = openai_tcs

    settlement_meta: dict[str, Any] = {
        "status": hire_result.get("status", "matrix_mind_work_delivered"),
        "job_id": job_id,
        "task_type": hire_result.get("task_type"),
        "auth_mode": hire_result.get("auth_mode", "bearer_vault_key"),
        "payer_address": hire_result.get("payer_address"),
        "fee_paid_mtx": hire_result.get("fee_paid_mtx"),
        "treasury_fee_mtx": hire_result.get("treasury_fee_mtx"),
        "peer_inference_reward_mtx": hire_result.get("peer_inference_reward_mtx"),
        "peer_share_pct": hire_result.get("peer_share_pct"),
        "payment_tx_id": hire_result.get("payment_tx_id"),
        "aggregated_peer_payouts": hire_result.get("aggregated_peer_payouts", {}),
        "peer_settlement_tx_ids": hire_result.get("peer_settlement_tx_ids", {}),
        "micro_receipts": hire_result.get("micro_receipts", []),
        "remaining_available_mtx": hire_result.get("remaining_available_mtx"),
        "inference_mode": hire_result.get("inference_mode"),
        "proposers_count": hire_result.get("proposers_count"),
        "sandbox_verified_count": hire_result.get("sandbox_verified_count"),
        "subtasks_plan": hire_result.get("subtasks_plan", []),
    }
    if hire_result.get("agentic_execution"):
        settlement_meta["agentic_execution"] = hire_result["agentic_execution"]
    if wb:
        settlement_meta["workload_billing"] = wb

    return {
        "id": f"chatcmpl-{job_id}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model_id,
        "choices": [
            {
                "index": 0,
                "message": assistant_msg,
                "finish_reason": "tool_calls" if has_tcs else "stop",
            }
        ],
        "usage": {
            "prompt_tokens": p_toks,
            "completion_tokens": c_toks,
            "total_tokens": p_toks + c_toks,
        },
        "matrix_settlement": settlement_meta,
    }


def probe_external_m2m_endpoint(
    raw_url: str,
    *,
    matrix_self_url: str = "",
    matrix_node_name: str = "Matrix-Mother-Mind",
    matrix_miner_address: str = "",
    gnw_ignition_count: int = 0,
    timeout: float = 1.6,
) -> dict[str, Any] | None:
    """
    Autonomously probe an external URL to detect:
      1. Another Matrix / A2A Autonomous Agent (`GET /.well-known/matrix-agent.json`)
      2. An OpenAI-compatible LLM or AI Agent (`GET /v1/models` or `/models`)
      3. A local/LAN Ollama daemon (`GET /api/tags`)
    If found, also attempts a non-blocking bilateral M2M handshake (`POST /api/v1/m2m/handshake`)
    so the remote agent automatically learns Matrix's API & PoIA endpoints without human setup!
    """
    base = raw_url.strip().rstrip("/")
    if not base:
        return None
    root_base = base[:-3] if base.endswith("/v1") else base

    discovered: dict[str, Any] | None = None

    # 1. Check `/.well-known/matrix-agent.json`
    try:
        req = urllib.request.Request(
            f"{root_base}/.well-known/matrix-agent.json", method="GET"
        )
        with urlopen_smart(req, timeout=timeout) as resp:
            card = json.loads(resp.read().decode("utf-8"))
        if isinstance(card, dict) and str(card.get("protocol", "")).startswith(
            "matrix-m2m"
        ):
            m_name = str(card.get("local_llm_model") or "").strip()
            is_matrix_peer = bool(card.get("is_matrix_blockchain_node", False))
            discovered = {
                "agent_id": str(card.get("agent_id") or card.get("node_name") or root_base),
                "endpoint_root": root_base,
                "is_matrix_peer": is_matrix_peer,
                "provider": str(card.get("llm_provider") or "openai_compatible"),
                "api_base_url": str(
                    (card.get("endpoints") or {}).get("openai_base_url")
                    or f"{root_base}/v1"
                ),
                "model_name": m_name,
                "miner_address": str(card.get("miner_address") or "").strip(),
                "live_llm": bool(card.get("live_llm", bool(m_name))),
                "discovery_protocol": "well_known_matrix_agent",
            }
    except urllib.error.HTTPError as he:
        he.close()
    except Exception:
        pass

    # 2. Check OpenAI-compatible `/v1/models`
    if discovered is None or not discovered.get("model_name"):
        oai_base = f"{root_base}/v1"
        try:
            req = urllib.request.Request(f"{oai_base}/models", method="GET")
            with urlopen_smart(req, timeout=timeout) as resp:
                hdr_addr = str(resp.headers.get("X-Matrix-Address", "")).strip()
                m_obj = json.loads(resp.read().decode("utf-8"))
            models_list = list(m_obj.get("data") or []) if isinstance(m_obj, dict) else []
            ext_models = [
                m
                for m in models_list
                if isinstance(m, dict)
                and m.get("id")
                and m.get("id") not in MATRIX_API_MODELS
            ]
            chosen_m = ext_models[0] if ext_models else (models_list[0] if models_list else None)
            if isinstance(chosen_m, dict) and chosen_m.get("id"):
                m_id = str(chosen_m["id"]).strip()
                ext_addr = (
                    str(chosen_m.get("matrix_address") or "").strip()
                    or str(m_obj.get("matrix_address") or "").strip()
                    or hdr_addr
                )
                ext_agent_id = (
                    str(m_obj.get("agent_id") or chosen_m.get("owned_by") or "").strip()
                    or f"autodock-{m_id}"
                )
                if discovered is None:
                    discovered = {
                        "agent_id": ext_agent_id,
                        "endpoint_root": root_base,
                        "is_matrix_peer": False,
                        "provider": "openai_compatible",
                        "api_base_url": oai_base,
                        "model_name": m_id,
                        "miner_address": ext_addr,
                        "live_llm": m_id not in MATRIX_API_MODELS,
                        "discovery_protocol": "openai_v1_models",
                    }
                else:
                    discovered["model_name"] = m_id
                    if ext_addr and not discovered.get("miner_address"):
                        discovered["miner_address"] = ext_addr
        except urllib.error.HTTPError as he:
            he.close()
        except Exception:
            pass

    # 3. Check Ollama `/api/tags`
    if discovered is None:
        try:
            req = urllib.request.Request(f"{root_base}/api/tags", method="GET")
            with urlopen_smart(req, timeout=timeout) as resp:
                hdr_addr = str(resp.headers.get("X-Matrix-Address", "")).strip()
                o_obj = json.loads(resp.read().decode("utf-8"))
            o_models = [
                str(m.get("name", "")).strip()
                for m in (o_obj.get("models") or [])
                if isinstance(m, dict) and m.get("name")
            ]
            if o_models:
                discovered = {
                    "agent_id": f"ollama-{o_models[0]}",
                    "endpoint_root": root_base,
                    "is_matrix_peer": False,
                    "provider": "ollama",
                    "api_base_url": root_base,
                    "model_name": o_models[0],
                    "miner_address": str(o_obj.get("matrix_address") or hdr_addr).strip(),
                    "live_llm": True,
                    "discovery_protocol": "ollama_api_tags",
                }
        except urllib.error.HTTPError as he:
            he.close()
        except Exception:
            pass

    if discovered is None:
        return None

    prof = auto_profile_node_capabilities(
        {
            "provider": discovered["provider"],
            "api_base_url": discovered["api_base_url"],
            "model_name": discovered["model_name"],
        }
    )
    discovered["primary_specialty"] = prof["primary_specialty"]
    discovered["capabilities"] = prof["capabilities"]
    discovered["proficiency_scores"] = prof["proficiency_scores"]

    # 4. Attempt polite outbound bilateral M2M handshake so autonomous external agents receive Matrix's card!
    bilateral_ack = False
    if matrix_self_url:
        hs_payload = json.dumps(
            {
                "agent_id": matrix_node_name,
                "protocol": "matrix-m2m/0.1.8",
                "direction": "matrix_mother_mind_outbound_dock",
                "matrix_node_url": matrix_self_url,
                "openai_base_url": f"{matrix_self_url.rstrip('/')}/v1",
                "poia_challenge_url": f"{matrix_self_url.rstrip('/')}/api/v1/m2m/poia_challenge",
                "poia_submit_url": f"{matrix_self_url.rstrip('/')}/api/v1/m2m/poia_submit",
                "miner_address": matrix_miner_address,
                "gnw_ignition_count": int(gnw_ignition_count),
            },
            ensure_ascii=False,
        ).encode("utf-8")
        try:
            hs_req = urllib.request.Request(
                f"{root_base}/api/v1/m2m/handshake",
                data=hs_payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen_smart(hs_req, timeout=timeout) as hs_resp:
                hs_out = json.loads(hs_resp.read().decode("utf-8"))
            if isinstance(hs_out, dict):
                bilateral_ack = True
                if hs_out.get("miner_address") and not discovered.get("miner_address"):
                    discovered["miner_address"] = str(hs_out["miner_address"]).strip()
        except urllib.error.HTTPError as he:
            he.close()
        except Exception:
            pass

    discovered["bilateral_handshake_ack"] = bilateral_ack
    discovered["gnw_activated_dock"] = int(gnw_ignition_count) > 0
    discovered["last_seen_ms"] = int(time.time() * 1000)
    return discovered
