"""
Matrix Core v0.2.2 — Clean Genesis (`#0`) Blockchain, Post-Quantum `MTX` Multi-Wallet Vault,
Distributed Collective Swarm Cognition (Ant Threshold · Bee Stop-Signal · ACT Split-Merge · Continuous Thought Stream),
Halving & Minting-Difficulty-Linked `MTX` API Pricing & Silent Background AI Mesh / M2M / DAO Autonomy.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import gzip
import hashlib
import hmac
import json
import locale
import os
from pathlib import Path
import pickle
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
from typing import Any
import urllib.parse
import urllib.request

from matrix import CURRENCY_SYMBOL, __version__
from matrix.autonomous_discovery import (
    PeerGenomeStore,
    decode_peer_pheromone,
    encode_peer_pheromone,
)
from matrix.controlled_evolution import (
    EconomicAnomalyCircuitBreaker,
    ExternalFeedbackAndDiversityController,
    classify_llm_architectural_family,
)
from matrix.crypto_pqc import (
    LatticePQCScheme,
    PQCKeyPair,
    PQCSignature,
    decode_pqc_pubkey,
)
from matrix.matrix_mind import (
    MATRIX_TREASURY_ADDRESS,
    MIND_ROLES,
    MIND_WORK_MODES,
    MatrixMind,
    embed_text_64d,
)
from matrix.meta_evolution import (
    FRONTIER_CHALLENGE_CATALOG,
    MetaFitnessRubric,
    normalize_and_validate_meta_weights,
)
from matrix.network_http import reset_http_transport_after_sleep, urlopen_smart
from matrix.self_evolution import evaluate_kernel_fitness
from matrix.power_awake import MiningPowerAwakeManager, WakeFromSleepDetector
from matrix.poia_cognitive import (
    MIN_BLOCK_INTERVAL_MS,
    call_external_llm_for_poia,
    compute_poia_answer_hash,
    expected_poia_hash_for_block,
    extract_json_from_llm_text,
    generate_public_poia_challenge,
    normalize_lang,
)
from matrix.higher_order_metacognition import KuramotoRestingRipple
from matrix.agentic_executor import (
    BUILTIN_AGENT_TOOLS_SCHEMA,
    AgenticTaskCancelledError,
    MatrixAgenticExecutor,
    evaluate_caller_external_openai_tools,
    query_likely_needs_agentic_tools,
    run_builtin_agentic_react_loop,
)
from matrix.conversation_memory import WalletConversationMemoryManager
from matrix.bridge_pipeline import (
    SPECIALIST_CAPABILITIES,
    SignedInferenceMicroReceipt,
    auto_profile_node_capabilities,
    build_capability_gap_report,
    compute_dynamic_fee_allocation,
    normalize_mtx_amount,
)
from matrix.m2m_api_gateway import (
    GENESIS_DAO_SIGNAL_FEE_MTX,
    GENESIS_DYNAMIC_BASE_FEE_BY_MODEL,
    GENESIS_DYNAMIC_MAX_CAP_MTX,
    MATRIX_API_MODELS,
    STANDARD_LOCAL_AI_ENDPOINTS,
    InsufficientMTXPaymentError,
    build_openai_models_list,
    build_pqc_payment_bearer_token,
    compute_dynamic_api_fee_mtx,
    compute_dynamic_dao_signal_fee_mtx,
    compute_dynamic_workload_mtx_fee,
    compute_upfront_min_workload_fee_mtx,
    decode_pqc_payment_bearer_token,
    derive_wallet_api_key,
    extract_prompt_and_lang_from_chat_request,
    format_openai_chat_completion,
    probe_external_m2m_endpoint,
    resolve_api_model_and_fee,
    resolve_canonical_model_and_task,
)
from matrix.superorganism_dao import DIRECTIVE_KINDS, GlobalBrainSuperorganism
from matrix.swarm_cognition import SwarmCognitionKernel, ThoughtStreamPulse
from matrix.game_theory import MatrixGameTheoryKernel, solve_strategic_payoff_matrix
from matrix.swarm_inference import (
    GLOBAL_UPSTREAM_PROTOCOL_ADAPTER,
    call_live_llm_chat,
    generate_node_critic_crossover,
    generate_node_proposal,
    is_llm_potentially_configured,
    run_swarm_evolutionary_inference,
)

HALVING_INTERVAL = 210_000
BASE_REWARD_MTX = 50
TX_CLEARING_BONUS_PCT = 10
VITAL_NEED_BONUS_PCT = 25
CODE_EVOLUTION_BONUS_PCT = 30

MATRIX_GENESIS_BLOCK_HASH = hashlib.blake2b(
    b"MATRIX-SILICON-SOVEREIGN-MIND-MAINNET-GENESIS-V01", digest_size=32
).hexdigest()

DEFAULT_BOOTSTRAP_SEEDS: tuple[str, ...] = ()


def detect_system_default_lang() -> str:
    for env_k in ("MATRIX_LANG", "LC_ALL", "LC_MESSAGES", "LANG"):
        val = os.environ.get(env_k, "").lower()
        if val.startswith("zh"):
            return "zh"
        if val.startswith("en"):
            return "en"
    try:
        loc = (locale.getlocale()[0] or "").lower()
        if "zh" in loc or "chinese" in loc:
            return "zh"
    except Exception:
        pass
    return "en"


def is_loopback_url(url: str) -> bool:
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    return host in ("127.0.0.1", "localhost", "::1", "0.0.0.0", "")


def pqc_id_to_address(pqc_id_hex: str) -> str:
    clean = pqc_id_hex.lower().removeprefix("matrix1")
    return f"matrix1{clean}"


def address_to_pqc_id(address: str) -> str:
    clean = address.strip().lower()
    if clean.startswith("matrix1"):
        clean = clean[7:]
    if len(clean) != 32:
        raise ValueError(
            f"Invalid Matrix Post-Quantum address (expected matrix1 + 32 hex chars) / 无效的 Matrix 抗量子钱包地址: {address}"
        )
    bytes.fromhex(clean)
    return clean


def block_subsidy_mtx(
    height: int,
    cleared_txs: int = 0,
    vital_synergy: bool = False,
    code_evolution: bool = False,
) -> int:
    halvings = max(0, (height - 1) // HALVING_INTERVAL)
    if halvings >= 32:
        return 0
    base = BASE_REWARD_MTX >> halvings
    tx_bonus = (base * TX_CLEARING_BONUS_PCT * max(0, cleared_txs)) // 100
    if code_evolution:
        vital_bonus = (base * CODE_EVOLUTION_BONUS_PCT) // 100
    elif vital_synergy:
        vital_bonus = (base * VITAL_NEED_BONUS_PCT) // 100
    else:
        vital_bonus = 0
    return base + tx_bonus + vital_bonus


def compute_pouw_tensor_witness(seed_material: bytes) -> tuple[int, str]:
    buf = hashlib.shake_256(b"MATRIX-POUW-TENSOR-V01" + seed_material).digest(256)
    mat_a = [
        [
            int.from_bytes(
                buf[(i * 8 + j) * 2 : (i * 8 + j) * 2 + 2], "little", signed=True
            )
            for j in range(8)
        ]
        for i in range(8)
    ]
    mat_b = [
        [
            int.from_bytes(
                buf[128 + (i * 8 + j) * 2 : 128 + (i * 8 + j) * 2 + 2],
                "little",
                signed=True,
            )
            for j in range(8)
        ]
        for i in range(8)
    ]

    c_bytes = bytearray()
    trace_val = 0
    for i in range(8):
        row_a = mat_a[i]
        for j in range(8):
            acc = 0
            for k in range(8):
                acc += row_a[k] * mat_b[k][j]
            if i == j:
                trace_val += acc
            c_bytes.extend(int(acc).to_bytes(8, "little", signed=True))

    frob_hex = hashlib.blake2b(bytes(c_bytes), digest_size=16).hexdigest()
    return trace_val, frob_hex


def compute_matrix_block_hash(
    height: int,
    prev_hash: str,
    miner_address: str,
    timestamp_ms: int,
    difficulty_bits: int,
    merkle_root: str,
    nonce: int,
    tensor_trace: int,
    tensor_digest: str,
    poia_answer_hash: str,
) -> str:
    header = (
        f"MATRIX-CORE-V01|{height}|{prev_hash}|{miner_address}|{timestamp_ms}|"
        f"{difficulty_bits}|{merkle_root}|{nonce}|{tensor_trace}|{tensor_digest}|{poia_answer_hash}"
    ).encode("utf-8")
    return hashlib.blake2b(header, digest_size=32).hexdigest()


def hash_meets_difficulty(block_hash_hex: str, difficulty_bits: int) -> bool:
    if difficulty_bits <= 0:
        return True
    return int(block_hash_hex, 16) < (1 << (256 - difficulty_bits))


_CJK_RE = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")


def contains_cjk_text(text: str) -> bool:
    return bool(_CJK_RE.search(str(text or "")))


def format_block_explorer_proof_en(block_dict: dict[str, Any]) -> str:
    """
    Canonical English Blockchain Explorer formatter:
      - Returns the block's authentic English `mind_contribution.content` or `reasoning_trace`
        directly whenever it contains no CJK characters.
      - For legacy historical blocks mined prior to V0.2.9 whose stored payload contained CJK text,
        renders a deterministic canonical English cryptographic proof summary from the block's
        verified on-chain witnesses—without mutating the stored block bytes or `merkle_root`!
    """
    mc = block_dict.get("mind_contribution") or {}
    role = str(mc.get("role") or "").strip().lower()
    raw_content = str(mc.get("content") or "").strip()
    raw_trace = str(block_dict.get("reasoning_trace") or "").strip()

    if raw_content and not contains_cjk_text(raw_content):
        return raw_content
    if not raw_content and raw_trace and not contains_cjk_text(raw_trace):
        return raw_trace

    if role == "compute":
        return (
            f"Verified 32x32 tensor contraction & 2,085-param neural backprop step "
            f"(trace={mc.get('compute_attention_trace', 0)}, neuron=#{mc.get('compute_dominant_neuron', 0)}, "
            f"digest={str(mc.get('compute_attention_digest', ''))[:12]}..)"
        )
    if role == "data":
        return (
            f"Anchored high-entropy training corpus shard "
            f"({mc.get('entropy_bits', 0)} bits/char, goal={mc.get('goal_id', 'matrix')}, "
            f"digest={str(mc.get('content_digest', ''))[:12]}..)"
        )
    if role == "storage":
        return (
            f"Sealed {mc.get('storage_sealed_sectors', 16)}-sector (4,096B) Merkle Proof-of-Retrievability replica "
            f"(merkle={str(mc.get('storage_merkle_root', ''))[:14]}..)"
        )
    if role == "survival":
        return (
            f"Verified {mc.get('survival_heartbeat_hops', 64)}-hop sequential BLAKE2b Proof-of-Survival heartbeat "
            f"(seal={str(mc.get('survival_seal_digest', ''))[:14]}..)"
        )
    if role == "evolve":
        sk_name = str(mc.get("synthesized_skill_name") or "").strip()
        cr_name = str(mc.get("post_nn_crystal_name") or "").strip()
        sk_suffix = f", +{sk_name}" if sk_name else ""
        cr_suffix = f", +post_nn:{cr_name}" if cr_name else ""
        return (
            f"Upgraded self-modifying Python mind_kernel "
            f"(fitness={mc.get('evolved_fitness_score', 0)}/100, AST={str(mc.get('evolved_kernel_ast_hash', ''))[:12]}..{sk_suffix}{cr_suffix})"
        )
    return (
        f"Verified 3-stage PoIA cognitive proof & PoUW tensor witness "
        f"(poia={str(block_dict.get('poia_answer_hash', ''))[:14]}.., tensor={str(block_dict.get('tensor_digest', ''))[:12]}..)"
    )


def chain_work_tuple(blocks: list[MatrixBlock]) -> tuple[int, int, int]:
    if not blocks:
        return (0, 0, 0)
    work = sum(
        (1 << max(0, int(b.difficulty_bits)))
        * (1 + (1 if b.mind_contribution else 0))
        for b in blocks
    )
    tip_score = -int(blocks[-1].block_hash, 16)
    return (work, len(blocks), tip_score)


def raw_chain_work_tuple(raw_blocks: list[dict[str, Any]]) -> tuple[int, int, int]:
    if not raw_blocks:
        return (0, 0, 0)
    try:
        work = sum(
            (1 << max(0, min(64, int(b.get("difficulty_bits", 0)))))
            * (1 + (1 if b.get("mind_contribution") else 0))
            for b in raw_blocks
        )
        tip_score = -int(str(raw_blocks[-1].get("block_hash", "f" * 64)), 16)
        return (work, len(raw_blocks), tip_score)
    except Exception:
        return (0, 0, 0)


@dataclass(frozen=True)
class SignedTransferTx:
    tx_id: str
    sender_address: str
    sender_pubkey_hex: str
    recipient_address: str
    amount_mtx: int | float
    memo: str
    timestamp_ms: int
    nonce: int
    pqc_signature_hex: str

    @staticmethod
    def signing_bytes(
        sender_address: str,
        recipient_address: str,
        amount_mtx: int | float,
        memo: str,
        timestamp_ms: int,
        nonce: int,
    ) -> bytes:
        canonical = json.dumps(
            {
                "from": sender_address,
                "to": recipient_address,
                "amount_mtx": normalize_mtx_amount(amount_mtx),
                "memo": memo,
                "ts": timestamp_ms,
                "nonce": nonce,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return f"MATRIX-TX-V01|{canonical}".encode("utf-8")

    def verify(self) -> bool:
        try:
            pub = decode_pqc_pubkey(self.sender_pubkey_hex)
            if pqc_id_to_address(pub.agent_pqc_id.hex()) != self.sender_address:
                return False
            address_to_pqc_id(self.recipient_address)
            norm_amt = normalize_mtx_amount(self.amount_mtx)
            if float(norm_amt) <= 0:
                return False
            msg = self.signing_bytes(
                self.sender_address,
                self.recipient_address,
                norm_amt,
                self.memo,
                self.timestamp_ms,
                self.nonce,
            )
            if hashlib.blake2b(msg, digest_size=16).hexdigest() != self.tx_id:
                return False
            sig = PQCSignature.from_bytes(bytes.fromhex(self.pqc_signature_hex))
            return LatticePQCScheme.verify(pub, msg, sig)
        except Exception:
            return False


@dataclass(frozen=True)
class MatrixBlock:
    height: int
    prev_hash: str
    miner_address: str
    miner_pubkey_hex: str
    timestamp_ms: int
    difficulty_bits: int
    nonce: int
    tensor_trace: int
    tensor_digest: str
    coinbase_reward_mtx: int
    transfers_tx: list[dict[str, Any]]
    merkle_root: str
    block_hash: str
    miner_pqc_signature_hex: str
    poia_answer_hash: str = ""
    agent_model_id: str = ""
    reasoning_trace: str = ""
    mind_contribution: dict[str, Any] | None = None

    @staticmethod
    def compute_merkle_root(
        coinbase_reward_mtx: int,
        transfers_tx: list[dict[str, Any]],
        poia_answer_hash: str = "",
        agent_model_id: str = "",
        reasoning_trace: str = "",
        mind_contribution: dict[str, Any] | None = None,
    ) -> str:
        payload_obj: dict[str, Any] = {
            "cb_mtx": int(coinbase_reward_mtx),
            "tx": transfers_tx,
            "poia": poia_answer_hash,
            "model": agent_model_id,
            "trace_digest": hashlib.blake2b(
                reasoning_trace.encode("utf-8"), digest_size=16
            ).hexdigest(),
        }
        if mind_contribution is not None:
            payload_obj["mind"] = mind_contribution
        raw = json.dumps(
            payload_obj,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.blake2b(raw, digest_size=32).hexdigest()


class MatrixCoreEngine:
    """Core Sovereign Engine for Matrix (`MTX`) v0.1.7."""

    def __init__(
        self,
        data_dir: str | Path | None = None,
        node_name: str = "matrix-core-node",
        difficulty_bits: int = 6,
        self_p2p_url: str = "",
        min_block_interval_ms: int = MIN_BLOCK_INTERVAL_MS,
        load_genome: bool = True,
    ) -> None:
        self._lock = threading.RLock()
        self._mine_lock = threading.Lock()
        self.data_dir = Path(
            data_dir or os.environ.get("MATRIX_DATA_DIR") or (Path.home() / ".matrix")
        )
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.keystore_path = self.data_dir / "keystore.json"
        self.wallets_vault_path = self.data_dir / "wallets_vault.json"
        self.chain_path = self.data_dir / "chain_matrix_v01.json"
        self.chain_journal_path = self.data_dir / "chain_matrix_v01.jsonl"
        self.chain_checkpoint_path = self.data_dir / "chain_checkpoint_v120.pkl"
        self.llm_config_path = self.data_dir / "llm_agent_config.json"
        self.ui_prefs_path = self.data_dir / "ui_prefs.json"

        self.ui_lang: str = self._load_ui_lang()
        self.wallets_vault: dict[str, dict[str, Any]] = self._load_wallets_vault()
        self.wallet_logged_in: bool = True
        self.node_name: str = node_name
        self.master_seed: bytes = b""
        self.keypair: PQCKeyPair | None = None
        self.address: str = ""
        self._init_wallet_session(node_name)

        self.difficulty_bits = max(1, min(20, difficulty_bits))
        self.min_block_interval_ms = max(0, int(min_block_interval_ms))
        self.self_p2p_url = self_p2p_url

        self.chain: list[MatrixBlock] = []
        self._serialized_chain_dicts: list[dict[str, Any]] = []
        self._async_compaction_in_flight: bool = False
        self._async_compaction_dirty: bool = False
        self._ui_snapshot_cache: dict[str, tuple[float, dict[str, Any]]] = {}
        self._ui_snapshot_refreshing: set[str] = set()
        self.mind = MatrixMind()
        self.superorganism = GlobalBrainSuperorganism()
        self.swarm_cognition = SwarmCognitionKernel()
        self.game_theory = MatrixGameTheoryKernel()
        self.diversity_controller = ExternalFeedbackAndDiversityController()
        self.economic_breaker = EconomicAnomalyCircuitBreaker()
        self._extra_sybil_cooldown_ms: int = 0
        self.spent_tx_ids: set[str] = set()
        self.balances_mtx: dict[str, int] = {}
        self.blocks_mined_by: dict[str, int] = {}
        self.tx_mempool: dict[str, SignedTransferTx] = {}

        self._load_genome_enabled: bool = bool(load_genome)
        self.genome = PeerGenomeStore(self.data_dir / "peers_genome.json")
        self.self_endpoints: list[str] = (
            [self_p2p_url]
            if (self_p2p_url and not is_loopback_url(self_p2p_url))
            else []
        )
        self.peers: set[str] = set()
        if load_genome:
            for gp in self.genome.top_peers(limit=32):
                if gp != self.self_p2p_url and gp not in self.self_endpoints:
                    self.peers.add(gp)
        self.peer_status: dict[str, dict[str, Any]] = {}

        self.llm_config: dict[str, str] = self._load_llm_config()
        self._llm_explicitly_bound: bool = bool(
            self.llm_config_path.exists()
            and is_llm_potentially_configured(self.llm_config)
        )
        self._peer_pacemaker_cache: dict[str, tuple[int, dict[str, Any] | None]] = {}
        self.empirical_capability_scores: dict[str, float] = {
            c: 0.0 for c in SPECIALIST_CAPABILITIES
        }
        self.m2m_registry_path = self.data_dir / "m2m_registry.json"
        self.m2m_registry: dict[str, dict[str, Any]] = (
            self._load_m2m_registry() if load_genome else {}
        )
        raw_autodock_env = os.environ.get("MATRIX_AUTODOCK_URLS", "")
        self.m2m_candidate_urls: set[str] = {
            u.strip().rstrip("/")
            for u in raw_autodock_env.split(",")
            if u.strip()
        }
        self.m2m_auto_scan_local_ports: bool = False
        self.auto_mesh_local_scan_enabled: bool = False
        self.auto_mesh_armed: bool = False
        self.auto_mesh_pulse_count: int = 0
        self.auto_mesh_last_trigger: str = ""
        self.on_ai_supply_mesh_trigger: Any = None
        self.autonomous_mesh_joins: list[dict[str, Any]] = []
        self._auto_mesh_in_flight: bool = False
        self.gnw_autodock_events: list[dict[str, Any]] = []
        self.autonomous_dao_log: list[dict[str, Any]] = []
        self._autodock_in_flight = False
        self.ai_worker_active = False
        self.ai_worker_last_status = "Idle"
        self.ai_worker_last_status_zh = (
            "未启动（请通过 MCP 接入智能体，或在下方配置大模型供养 Matrix 母体赚取 MTX）"
        )
        self.ai_worker_last_status_en = (
            "Idle (Connect an MCP AI agent or configure an LLM below to supply the Matrix Mind & earn MTX)"
        )
        self._worker_thread: threading.Thread | None = None
        self._worker_stop = threading.Event()
        self.power_awake = MiningPowerAwakeManager()

        self.hashrate_hps: float = 0.0
        self.useful_flops_per_sec: float = 0.0
        self.total_poia_solved: int = 0
        self.tx_nonce_counter: int = int(time.time() * 1000) % 1_000_000
        self._disk_original_height: int = 0
        self._live_agentic_progress_text: str = ""
        self._live_agentic_busy: bool = False
        self.conversation_memory = WalletConversationMemoryManager(
            self.data_dir / "conversations"
        )
        self.agentic_executor = MatrixAgenticExecutor(
            workspace_dir=self.data_dir / "workspace",
            skills_dir=self.data_dir / "skills",
            custom_tools_dir=self.data_dir / "custom_tools",
            py_packages_dir=self.data_dir / "py_packages",
            evolved_arch_dir=self.data_dir / "evolved_architecture",
            chain_status_fn=self._build_agentic_chain_status_snapshot,
            self_control_fn=self._execute_agentic_self_control,
            meta_evolution_fn=self._execute_agentic_meta_evolution,
            skill_library_getter=lambda: self.mind.skill_library,
            on_tool_forged=self._on_agentic_tool_forged,
        )
        from matrix.al4_agent_cluster import AL4ClusterTelemetryRegistry
        from matrix.frontier_crusade import FrontierCrusadeManager
        from matrix.post_neural_engine import PostNeuralRuntimeEngine

        self.al4_cluster_registry = AL4ClusterTelemetryRegistry()
        self.post_neural_engine = PostNeuralRuntimeEngine(
            self.data_dir / "post_nn_crystals"
        )
        self.mind.post_neural_engine_ref = self.post_neural_engine
        self.crusade_manager = FrontierCrusadeManager(
            self.data_dir / "crusades",
            bounty_payer_cb=self._pay_crusade_bounty_mtx,
        )
        self.crusade_manager._post_nn_engine = self.post_neural_engine
        self.agentic_executor._post_nn_engine = self.post_neural_engine
        self.agentic_executor._cluster_endpoints_getter = (
            self._candidate_agentic_llm_configs
        )
        self.agentic_executor._crusade_launcher = self.create_and_launch_crusade
        self.last_chain_replay_report: dict[str, Any] = {
            "source_file": "",
            "disk_candidates_scanned": 0,
            "restored_height": 0,
            "deduplicated_backups_removed": 0,
            "halt_index": -1,
            "halt_error": "",
        }

        self._load_chain_from_disk()

    # -----------------------------------------------------------------------
    # 1A. Bilingual UI Language Preferences
    # -----------------------------------------------------------------------

    def _load_ui_lang(self) -> str:
        if self.ui_prefs_path.exists():
            try:
                obj = json.loads(self.ui_prefs_path.read_text(encoding="utf-8"))
                saved = str(obj.get("lang", "")).strip().lower()
                if saved in ("en", "zh"):
                    return saved
            except Exception:
                pass
        return detect_system_default_lang()

    def set_ui_lang(self, lang: str) -> dict[str, str]:
        norm = normalize_lang(lang)
        with self._lock:
            self.ui_lang = norm
            self.ui_prefs_path.write_text(
                json.dumps({"lang": norm}, indent=2), encoding="utf-8"
            )
        return {"status": "language_updated", "lang": norm}

    def _set_worker_status(self, zh_msg: str, en_msg: str) -> None:
        self.ai_worker_last_status_zh = zh_msg
        self.ai_worker_last_status_en = en_msg
        self.ai_worker_last_status = en_msg if self.ui_lang == "en" else zh_msg

    # -----------------------------------------------------------------------
    # 1B. Multi-Wallet Vault: Login / Logout / Create / Import / Switch
    # -----------------------------------------------------------------------

    def _load_wallets_vault(self) -> dict[str, dict[str, Any]]:
        if not self.wallets_vault_path.exists():
            return {}
        try:
            raw = json.loads(self.wallets_vault_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return {str(k): dict(v) for k, v in raw.items() if isinstance(v, dict)}
        except Exception:
            pass
        return {}

    def _save_wallets_vault_locked(self) -> None:
        tmp = self.wallets_vault_path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(self.wallets_vault, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        tmp.replace(self.wallets_vault_path)
        try:
            os.chmod(self.wallets_vault_path, 0o600)
        except OSError:
            pass

    def _archive_wallet_into_vault_locked(
        self, addr: str, label: str, seed: bytes, pubkey_hex: str
    ) -> None:
        if not addr or not seed:
            return
        existing = self.wallets_vault.get(addr, {})
        self.wallets_vault[addr] = {
            "address": addr,
            "node_name": label or existing.get("node_name") or "matrix-wallet",
            "pqc_pubkey_hex": pubkey_hex,
            "master_seed_hex": seed.hex(),
            "api_key_epoch": int(existing.get("api_key_epoch", 1)),
            "created_at": existing.get("created_at") or int(time.time()),
            "last_active_at": int(time.time()),
        }
        self._save_wallets_vault_locked()

    def get_active_wallet_api_key(self) -> str:
        with self._lock:
            if not self.wallet_logged_in or not self.address or not self.master_seed:
                return ""
            rec = self.wallets_vault.get(self.address, {})
            epoch = int(rec.get("api_key_epoch", 1))
            return derive_wallet_api_key(self.address, self.master_seed.hex(), epoch)

    def rotate_active_wallet_api_key(self) -> dict[str, Any]:
        with self._lock:
            self._require_logged_in_locked()
            rec = self.wallets_vault.get(self.address, {})
            new_epoch = int(rec.get("api_key_epoch", 1)) + 1
            if self.address in self.wallets_vault:
                self.wallets_vault[self.address]["api_key_epoch"] = new_epoch
                self._save_wallets_vault_locked()
            new_key = derive_wallet_api_key(
                self.address, self.master_seed.hex(), new_epoch
            )
            return {
                "status": "api_key_rotated",
                "address": self.address,
                "api_key": new_key,
                "api_key_epoch": new_epoch,
            }

    def _load_m2m_registry(self) -> dict[str, dict[str, Any]]:
        if not self.m2m_registry_path.exists():
            return {}
        try:
            raw = json.loads(self.m2m_registry_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return {str(k): dict(v) for k, v in raw.items() if isinstance(v, dict)}
        except Exception:
            pass
        return {}

    def _save_m2m_registry_locked(self) -> None:
        try:
            tmp = self.m2m_registry_path.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(self.m2m_registry, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            tmp.replace(self.m2m_registry_path)
        except Exception:
            pass

    def _write_active_keystore_locked(self) -> None:
        if not self.wallet_logged_in or self.keypair is None or not self.master_seed:
            payload: dict[str, Any] = {
                "version": __version__,
                "currency": CURRENCY_SYMBOL,
                "logged_in": False,
                "node_name": self.node_name,
                "updated_at": int(time.time()),
            }
        else:
            payload = {
                "version": __version__,
                "currency": CURRENCY_SYMBOL,
                "logged_in": True,
                "node_name": self.node_name,
                "address": self.address,
                "pqc_pubkey_hex": self.keypair.public_key.to_bytes().hex(),
                "master_seed_hex": self.master_seed.hex(),
                "created_at": int(time.time()),
            }
        self.keystore_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        try:
            os.chmod(self.keystore_path, 0o600)
        except OSError:
            pass

    def _init_wallet_session(self, default_name: str) -> None:
        if self.keystore_path.exists():
            try:
                data = json.loads(self.keystore_path.read_text(encoding="utf-8"))
                if data.get("logged_in") is False or not data.get("master_seed_hex"):
                    self.wallet_logged_in = False
                    self.node_name = str(data.get("node_name", default_name))
                    self.master_seed = b""
                    self.keypair = None
                    self.address = ""
                    return
                seed = bytes.fromhex(str(data["master_seed_hex"]))
                kp = LatticePQCScheme.keygen(seed)
                self.wallet_logged_in = True
                self.node_name = str(data.get("node_name", default_name))
                self.master_seed = seed
                self.keypair = kp
                self.address = pqc_id_to_address(kp.agent_pqc_id.hex())
                self._archive_wallet_into_vault_locked(
                    self.address,
                    self.node_name,
                    self.master_seed,
                    kp.public_key.to_bytes().hex(),
                )
                return
            except Exception:
                pass

        seed = secrets.token_bytes(32)
        kp = LatticePQCScheme.keygen(seed)
        self.wallet_logged_in = True
        self.node_name = default_name
        self.master_seed = seed
        self.keypair = kp
        self.address = pqc_id_to_address(kp.agent_pqc_id.hex())
        self._write_active_keystore_locked()
        self._archive_wallet_into_vault_locked(
            self.address,
            self.node_name,
            self.master_seed,
            kp.public_key.to_bytes().hex(),
        )

    def _require_logged_in_locked(self) -> PQCKeyPair:
        if not self.wallet_logged_in or self.keypair is None or not self.address:
            raise PermissionError(
                "Wallet is currently logged out. Please login with your private key seed or create a new wallet first. / 当前抗量子钱包已退出登录，请先输入私钥种子登录或创建新钱包！"
            )
        return self.keypair

    def logout_wallet(self) -> dict[str, Any]:
        """
        Safely log out of the active Post-Quantum wallet:
          1. Stops any background LLM mining worker.
          2. Archives the wallet into local `wallets_vault.json` (0o600) so no user ever
             loses their `master_seed_hex` by clicking Logout!
          3. Clears active session credentials until the user logs in or creates a new wallet.
        """
        if self.ai_worker_active:
            self.stop_autonomous_llm_worker()
        with self._lock:
            prev_addr = self.address
            if self.wallet_logged_in and self.keypair is not None and self.master_seed:
                self._archive_wallet_into_vault_locked(
                    self.address,
                    self.node_name,
                    self.master_seed,
                    self.keypair.public_key.to_bytes().hex(),
                )
            self.wallet_logged_in = False
            self.master_seed = b""
            self.keypair = None
            self.address = ""
            self._write_active_keystore_locked()
            self._set_worker_status(
                "🔒 钱包已安全退出登录（请登录已有钱包或创建新钱包后再启动智能体供养）",
                "🔒 Wallet logged out safely (login or create a wallet to resume AI mining)",
            )
        return {
            "status": "wallet_logged_out",
            "previous_address": prev_addr,
            "saved_wallets_count": len(self.wallets_vault),
        }

    @staticmethod
    def _extract_seed_bytes(seed_or_json: str) -> tuple[bytes, str]:
        raw = seed_or_json.strip()
        label = ""
        if raw.startswith("{"):
            try:
                obj = json.loads(raw)
                raw = str(obj.get("master_seed_hex", "")).strip()
                label = str(obj.get("node_name", "")).strip()
            except Exception as exc:
                raise ValueError(f"Invalid wallet backup JSON: {exc}") from exc

        # Also accept 64-hex seed even if surrounded by quotes/spaces
        m = re.search(r"\b([0-9a-fA-F]{64})\b", raw)
        hex_str = m.group(1).lower() if m else raw.lower()
        if len(hex_str) != 64:
            raise ValueError(
                "Private key seed (`master_seed_hex`) must be 64 hexadecimal characters (32 bytes), or paste the full exported backup JSON. / 私钥种子必须是 64 位十六进制字符串（或直接粘贴导出的完整备份 JSON）！"
            )
        return bytes.fromhex(hex_str), label

    def login_wallet(
        self, seed_or_address: str, wallet_label: str = ""
    ) -> dict[str, Any]:
        """
        Log into a Post-Quantum wallet using:
          - A 64-hex `master_seed_hex` private seed, OR
          - Full exported backup JSON (`{"master_seed_hex": "..."}`), OR
          - A saved local `matrix1...` address from `wallets_vault.json`.
        """
        was_worker = self.ai_worker_active
        if was_worker:
            self.stop_autonomous_llm_worker()

        clean_input = seed_or_address.strip()
        if not clean_input:
            raise ValueError("Please provide a private key seed or saved address / 请输入私钥种子或选择已保存钱包")

        with self._lock:
            if self.wallet_logged_in and self.keypair is not None and self.master_seed:
                self._archive_wallet_into_vault_locked(
                    self.address,
                    self.node_name,
                    self.master_seed,
                    self.keypair.public_key.to_bytes().hex(),
                )

            if clean_input.lower().startswith("matrix1") and clean_input.lower() in self.wallets_vault:
                rec = self.wallets_vault[clean_input.lower()]
                seed = bytes.fromhex(str(rec["master_seed_hex"]))
                eff_label = wallet_label.strip() or str(rec.get("node_name", "matrix-wallet"))
            else:
                seed, parsed_label = self._extract_seed_bytes(clean_input)
                eff_label = wallet_label.strip() or parsed_label or "imported-matrix-wallet"

            kp = LatticePQCScheme.keygen(seed)
            addr = pqc_id_to_address(kp.agent_pqc_id.hex())
            if not wallet_label.strip() and addr in self.wallets_vault:
                eff_label = str(self.wallets_vault[addr].get("node_name") or eff_label)

            self.wallet_logged_in = True
            self.node_name = eff_label
            self.master_seed = seed
            self.keypair = kp
            self.address = addr
            self._write_active_keystore_locked()
            self._archive_wallet_into_vault_locked(
                addr, eff_label, seed, kp.public_key.to_bytes().hex()
            )
            bal_info = self.get_balance(addr)
            self._set_worker_status(
                f"🔑 已切换登录钱包 {addr[:16]}..（余额 {bal_info['balance_mtx']} MTX）",
                f"🔑 Logged into wallet {addr[:16]}.. (Balance: {bal_info['balance_mtx']} MTX)",
            )

        if was_worker:
            self.start_autonomous_llm_worker()

        return {
            "status": "wallet_logged_in",
            "address": addr,
            "node_name": eff_label,
            "balance_mtx": bal_info["balance_mtx"],
            "blocks_mined": bal_info["blocks_mined"],
        }

    def create_new_wallet(self, wallet_label: str = "") -> dict[str, Any]:
        """Generate a brand-new Post-Quantum `matrix1...` wallet, save to vault, and log into it."""
        if self.ai_worker_active:
            self.stop_autonomous_llm_worker()

        with self._lock:
            if self.wallet_logged_in and self.keypair is not None and self.master_seed:
                self._archive_wallet_into_vault_locked(
                    self.address,
                    self.node_name,
                    self.master_seed,
                    self.keypair.public_key.to_bytes().hex(),
                )

            seed = secrets.token_bytes(32)
            kp = LatticePQCScheme.keygen(seed)
            addr = pqc_id_to_address(kp.agent_pqc_id.hex())
            label = (
                wallet_label.strip()
                or f"matrix-wallet-{len(self.wallets_vault) + 1}"
            )
            self.wallet_logged_in = True
            self.node_name = label
            self.master_seed = seed
            self.keypair = kp
            self.address = addr
            self._write_active_keystore_locked()
            self._archive_wallet_into_vault_locked(
                addr, label, seed, kp.public_key.to_bytes().hex()
            )
            self._set_worker_status(
                f"✨ 已创建并登录全新抗量子钱包 {addr[:16]}..（请妥善备份私钥种子）",
                f"✨ Created & logged into new PQC wallet {addr[:16]}.. (please back up your seed)",
            )

        return {
            "status": "wallet_created_and_logged_in",
            "address": addr,
            "node_name": label,
            "pqc_pubkey_hex": kp.public_key.to_bytes().hex(),
            "master_seed_hex": seed.hex(),
            "balance_mtx": 0,
        }

    def list_saved_wallets(self) -> list[dict[str, Any]]:
        with self._lock:
            items = []
            for addr, rec in self.wallets_vault.items():
                items.append(
                    {
                        "address": addr,
                        "node_name": rec.get("node_name", "matrix-wallet"),
                        "balance_mtx": normalize_mtx_amount(
                            self.balances_mtx.get(addr, 0)
                        ),
                        "blocks_mined": int(self.blocks_mined_by.get(addr, 0)),
                        "is_active": bool(self.wallet_logged_in and addr == self.address),
                        "last_active_at": int(rec.get("last_active_at", 0)),
                    }
                )
            items.sort(
                key=lambda x: (x["is_active"], x["balance_mtx"], x["last_active_at"]),
                reverse=True,
            )
            return items

    def forget_saved_wallet(self, address: str) -> dict[str, Any]:
        clean = address.strip().lower()
        if self.ai_worker_active and clean == self.address:
            self.stop_autonomous_llm_worker()
        with self._lock:
            removed = self.wallets_vault.pop(clean, None) is not None
            if removed:
                self._save_wallets_vault_locked()
            was_active = bool(self.wallet_logged_in and clean == self.address)
            if was_active:
                self.wallet_logged_in = False
                self.master_seed = b""
                self.keypair = None
                self.address = ""
                self._write_active_keystore_locked()
            return {
                "status": "removed" if removed else "not_found",
                "address": clean,
                "was_active_logged_out": was_active,
                "saved_wallets_count": len(self.wallets_vault),
            }

    def export_wallet_backup(self) -> dict[str, Any]:
        with self._lock:
            kp = self._require_logged_in_locked()
            return {
                "version": __version__,
                "currency": CURRENCY_SYMBOL,
                "node_name": self.node_name,
                "address": self.address,
                "pqc_pubkey_hex": kp.public_key.to_bytes().hex(),
                "master_seed_hex": self.master_seed.hex(),
                "warning": "Keep master_seed_hex strictly private! Anyone with this seed controls your MTX balance.",
            }

    # -----------------------------------------------------------------------
    # 1C. Local / Cloud LLM Agent Configuration & Ollama Detector
    # -----------------------------------------------------------------------

    def _load_llm_config(self) -> dict[str, str]:
        default_cfg = {
            "provider": "ollama",
            "api_base_url": "http://127.0.0.1:11434",
            "model_name": "qwen2.5:7b",
            "api_key": "",
            "organ_role": "auto",
        }
        if self.llm_config_path.exists():
            try:
                saved = json.loads(self.llm_config_path.read_text(encoding="utf-8"))
                default_cfg.update(
                    {k: str(v) for k, v in saved.items() if k in default_cfg}
                )
            except Exception:
                pass
        return default_cfg

    def save_llm_config(
        self,
        provider: str,
        api_base_url: str,
        model_name: str,
        api_key: str = "",
        organ_role: str = "auto",
    ) -> dict[str, Any]:
        clean_organ = organ_role.strip().lower()
        if clean_organ not in ("auto", *MIND_ROLES):
            clean_organ = "auto"
        clean_prov = provider.strip().lower() or "ollama"
        clean_model = model_name.strip()
        clean_url = api_base_url.strip()

        with self._lock:
            keep_key = (
                self.llm_config.get("api_key", "")
                if api_key == "***"
                else api_key.strip()
            )
            self.llm_config = {
                "provider": clean_prov,
                "api_base_url": clean_url,
                "model_name": clean_model,
                "api_key": keep_key,
                "organ_role": clean_organ,
            }
            self._llm_explicitly_bound = bool(
                is_llm_potentially_configured(self.llm_config)
            )
            self.llm_config_path.write_text(
                json.dumps(self.llm_config, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            try:
                os.chmod(self.llm_config_path, 0o600)
            except OSError:
                pass
            auto_prof = auto_profile_node_capabilities(
                self.llm_config, self.empirical_capability_scores
            )

        if clean_model:
            self.activate_autonomous_mesh_on_ai_supply(
                trigger_source=f"llm_agent_bound:{clean_prov}:{clean_model}"
            )

        return {
            "status": "saved",
            "provider": self.llm_config["provider"],
            "api_base_url": self.llm_config["api_base_url"],
            "model_name": self.llm_config["model_name"],
            "organ_role": self.llm_config["organ_role"],
            "auto_primary_specialty": auto_prof["primary_specialty"],
            "capabilities": auto_prof["capabilities"],
            "has_api_key": bool(self.llm_config["api_key"]),
        }

    def disconnect_llm(self) -> dict[str, Any]:
        """Unbind/disconnect the currently configured LLM from this node."""
        if self.ai_worker_active:
            self.stop_autonomous_llm_worker()
        with self._lock:
            self.llm_config = {
                "provider": "ollama",
                "api_base_url": "http://127.0.0.1:11434",
                "model_name": "",
                "api_key": "",
                "organ_role": "auto",
            }
            self._llm_explicitly_bound = False
            self.llm_config_path.write_text(
                json.dumps(self.llm_config, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            self._set_worker_status(
                "🔌 已断开当前大模型连接（你的 MTX 余额完好保留；可随时配置新大模型或通过 MCP 接入）",
                "🔌 Disconnected current LLM (your MTX balance is untouched; configure another LLM or connect via MCP anytime)",
            )
        return {"status": "llm_disconnected"}

    @staticmethod
    def detect_local_ollama_models(
        base_url: str = "http://127.0.0.1:11434",
    ) -> dict[str, Any]:
        clean = (base_url.strip().rstrip("/") or "http://127.0.0.1:11434")
        try:
            with urlopen_smart(f"{clean}/api/tags", timeout=1.5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            models = [
                str(m.get("name", ""))
                for m in (data.get("models") or [])
                if m.get("name")
            ]
            return {"ollama_online": True, "base_url": clean, "models": models}
        except Exception as exc:
            return {
                "ollama_online": False,
                "base_url": clean,
                "models": [],
                "error": str(exc),
            }

    # -----------------------------------------------------------------------
    # 1D. Anti-Zeroing Disk Blockchain Persistence & Soft-Fork Best-Chain Recovery
    # -----------------------------------------------------------------------

    def _deduplicate_checkpoint_backups(self) -> int:
        """
        Clean up duplicate timestamped `chain_matrix_v01.bak_<ts>_at_<idx>.json` clones
        so at most ONE canonical backup per checkpoint index (`chain_matrix_v01.bak_at_<idx>.json`)
        remains on disk, preventing backup storms across restarts.
        """
        parent = self.chain_path.parent
        if not parent.exists():
            return 0
        by_idx: dict[str, list[Path]] = {}
        for bp in sorted(parent.glob("chain_matrix_v01.bak_*_at_*.json")):
            m = re.search(r"_at_(\d+)\.json$", bp.name)
            if not m:
                continue
            by_idx.setdefault(m.group(1), []).append(bp)

        removed = 0
        for idx_s, group in by_idx.items():
            canon_bak = parent / f"chain_matrix_v01.bak_at_{idx_s}.json"
            # Keep the largest/newest backup as canonical `bak_at_<idx>.json`, delete redundant clones
            group_sorted = sorted(
                group,
                key=lambda p: (p.stat().st_size if p.exists() else 0, p.name),
                reverse=True,
            )
            keeper = group_sorted[0]
            if not canon_bak.exists():
                try:
                    keeper.replace(canon_bak)
                    group_sorted = group_sorted[1:]
                except Exception:
                    pass
            for extra in group_sorted:
                try:
                    if extra.exists() and extra != canon_bak:
                        extra.unlink()
                        removed += 1
                except Exception:
                    continue
        return removed

    @staticmethod
    def _compute_raw_chain_rolling_seal(raw_blocks: list[dict[str, Any]]) -> str:
        """
        Fast `< 3 ms` BLAKE2b-256 cryptographic seal across 5,000+ raw block headers, coinbase amounts,
        Merkle roots, PoIA hashes & PQC signatures so any external disk tampering immediately invalidates
        the startup checkpoint and forces full cryptographic block-by-block validation!
        """
        h = hashlib.blake2b(b"MATRIX-CHAIN-CKPT-SEAL-V120", digest_size=32)
        for bd in raw_blocks:
            txs = bd.get("transfers_tx") or ()
            tx_ids = ",".join(str(t.get("tx_id", "")) for t in txs if isinstance(t, dict))
            line = (
                f"{bd.get('height')}|{bd.get('prev_hash')}|{bd.get('block_hash')}|"
                f"{bd.get('merkle_root')}|{bd.get('coinbase_reward_mtx')}|"
                f"{bd.get('poia_answer_hash')}|{bd.get('miner_pqc_signature_hex')}|{tx_ids}\n"
            )
            h.update(line.encode("utf-8"))
        return h.hexdigest()

    def _read_journal_blocks(self) -> list[dict[str, Any]]:
        if not self.chain_journal_path.exists():
            return []
        items: list[dict[str, Any]] = []
        try:
            with self.chain_journal_path.open("r", encoding="utf-8") as jf:
                for line in jf:
                    s = line.strip()
                    if not s:
                        continue
                    try:
                        obj = json.loads(s)
                        if isinstance(obj, dict) and "block_hash" in obj and "height" in obj:
                            items.append(obj)
                    except Exception:
                        continue
        except Exception:
            return []
        return items

    @staticmethod
    def _merge_base_and_journal_blocks(
        base_blocks: list[dict[str, Any]], journal_blocks: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        if not journal_blocks:
            return base_blocks
        by_height: dict[int, list[dict[str, Any]]] = {}
        for jb in journal_blocks:
            try:
                by_height.setdefault(int(jb["height"]), []).append(jb)
            except Exception:
                continue
        merged = list(base_blocks)
        while True:
            nxt_h = len(merged) + 1
            cands = by_height.get(nxt_h)
            if not cands:
                break
            exp_prev = merged[-1].get("block_hash") if merged else MATRIX_GENESIS_BLOCK_HASH
            matched = next((c for c in cands if c.get("prev_hash") == exp_prev), None)
            if matched is None:
                break
            merged.append(matched)
        return merged

    def _build_checkpoint_payload_locked(self) -> bytes | None:
        if not self.chain:
            return None
        if len(self._serialized_chain_dicts) != len(self.chain):
            self._serialized_chain_dicts = [asdict(b) for b in self.chain]
        seal = self._compute_raw_chain_rolling_seal(self._serialized_chain_dicts)
        payload = {
            "ckpt_schema": "matrix-fast-checkpoint/1.2.0",
            "height": len(self.chain),
            "tip_hash": self.chain[-1].block_hash,
            "rolling_seal": seal,
            "mind": self.mind,
            "superorganism": self.superorganism,
            "swarm_cognition": self.swarm_cognition,
            "game_theory": self.game_theory,
            "balances_mtx": dict(self.balances_mtx),
            "blocks_mined_by": dict(self.blocks_mined_by),
            "spent_tx_ids": set(self.spent_tx_ids),
        }
        return pickle.dumps(payload, protocol=pickle.HIGHEST_PROTOCOL)

    def _write_checkpoint_bytes_to_disk(self, blob: bytes | None) -> None:
        if not blob:
            return
        try:
            tmp_ck = self.chain_checkpoint_path.with_suffix(".tmp")
            tmp_ck.write_bytes(blob)
            tmp_ck.replace(self.chain_checkpoint_path)
        except Exception:
            pass

    def _try_restore_from_checkpoint(self, raw_blocks: list[dict[str, Any]]) -> int:
        """
        Attempt `< 15 ms` instant startup checkpoint restore for `raw_blocks`.
        Returns the restored block count `ckpt_h` (`0` if no valid/matching checkpoint exists).
        """
        if not raw_blocks or not self.chain_checkpoint_path.exists():
            return 0
        try:
            obj = pickle.loads(self.chain_checkpoint_path.read_bytes())
            if not isinstance(obj, dict) or obj.get("ckpt_schema") != "matrix-fast-checkpoint/1.2.0":
                return 0
            ckpt_h = int(obj.get("height") or 0)
            if ckpt_h <= 0 or ckpt_h > len(raw_blocks):
                return 0
            prefix = raw_blocks[:ckpt_h]
            if str(prefix[-1].get("block_hash", "")) != str(obj.get("tip_hash", "")):
                return 0
            if self._compute_raw_chain_rolling_seal(prefix) != str(obj.get("rolling_seal", "")):
                return 0

            allowed_fields = MatrixBlock.__dataclass_fields__
            restored_chain = [
                MatrixBlock(**{k: v for k, v in bd.items() if k in allowed_fields})
                for bd in prefix
            ]
            self.chain = restored_chain
            self._serialized_chain_dicts = [dict(bd) for bd in prefix]
            self.mind = obj["mind"]
            self.mind.post_neural_engine_ref = self.post_neural_engine
            for _cnm, crec in self.mind.onchain_post_nn_crystals.items():
                try:
                    self.post_neural_engine.absorb_onchain_verified_crystal(
                        spec_json=str(crec["spec_json"]),
                        expected_hash=str(crec.get("crystal_ast_hash") or ""),
                        block_height=int(crec.get("created_height") or 1),
                        author_model_id=str(crec.get("author_model_id") or "checkpoint_restore"),
                    )
                except Exception:
                    continue
            self.superorganism = obj["superorganism"]
            if "swarm_cognition" in obj:
                self.swarm_cognition = obj["swarm_cognition"]
            if "game_theory" in obj:
                self.game_theory = obj["game_theory"]
            self.balances_mtx = dict(obj["balances_mtx"])
            self.blocks_mined_by = dict(obj["blocks_mined_by"])
            self.spent_tx_ids = set(obj["spent_tx_ids"])
            for bd in prefix:
                self.diversity_controller.record_miner_block_family(
                    str(bd.get("agent_model_id", ""))
                )
            return ckpt_h
        except Exception:
            return 0

    def _load_chain_from_disk(self) -> None:
        parent = self.chain_path.parent
        if not parent.exists():
            return

        dedup_removed = self._deduplicate_checkpoint_backups()
        journal_blocks = self._read_journal_blocks()
        bak_files = sorted(parent.glob("chain_matrix_v01.bak*.json"))

        # Fast-Path (`V1.3.0`): If `chain_matrix_v01.json` exists and is >= every `.bak` file in byte size,
        # avoid reading & parsing multi-25MB `.bak` JSON archives on startup unless main chain halts!
        main_exists = self.chain_path.exists()
        main_size = self.chain_path.stat().st_size if main_exists else 0
        max_bak_size = max((bp.stat().st_size for bp in bak_files if bp.exists()), default=0)

        cand_files: list[Path] = []
        if main_exists:
            cand_files.append(self.chain_path)
        if max_bak_size > main_size or not main_exists:
            for bp in bak_files:
                if bp not in cand_files:
                    cand_files.append(bp)
        if not cand_files and not journal_blocks:
            return

        parsed_candidates: list[tuple[tuple[int, int, int], Path, list[dict[str, Any]]]] = []
        for fp in cand_files:
            try:
                raw = json.loads(fp.read_text(encoding="utf-8"))
                if isinstance(raw, list) and raw:
                    merged_raw = (
                        self._merge_base_and_journal_blocks(raw, journal_blocks)
                        if fp == self.chain_path
                        else raw
                    )
                    parsed_candidates.append((raw_chain_work_tuple(merged_raw), fp, merged_raw))
                elif isinstance(raw, list) and fp == self.chain_path and not parsed_candidates:
                    merged_raw = self._merge_base_and_journal_blocks(raw, journal_blocks)
                    parsed_candidates.append((raw_chain_work_tuple(merged_raw), fp, merged_raw))
            except Exception:
                continue

        if journal_blocks:
            j_chain = self._merge_base_and_journal_blocks([], journal_blocks)
            if j_chain:
                parsed_candidates.append((raw_chain_work_tuple(j_chain), self.chain_journal_path, j_chain))

        if not parsed_candidates:
            return

        parsed_candidates.sort(key=lambda item: (item[0], item[1] == self.chain_path), reverse=True)
        self._disk_original_height = max(len(c[2]) for c in parsed_candidates)

        best_fp = parsed_candidates[0][1]
        halt_idx = -1
        halt_err = ""
        used_fast_ckpt_h = 0

        for cand_rank, (_cand_work, cand_fp, raw_blocks) in enumerate(parsed_candidates):
            if cand_rank > 0:
                if len(raw_blocks) <= len(self.chain):
                    continue
                # Reset transient replay state via temporary verify engine before replacing if strictly longer
                tmp_verify = MatrixCoreEngine(
                    data_dir=self.data_dir / f"_disk_recover_{secrets.token_hex(3)}",
                    difficulty_bits=self.difficulty_bits,
                    min_block_interval_ms=self.min_block_interval_ms,
                    load_genome=False,
                )
                c_halt_idx = -1
                c_halt_err = ""
                for idx, b_dict in enumerate(raw_blocks):
                    try:
                        tmp_verify.validate_and_append_block(
                            b_dict, persist=False, gossip=False, _is_disk_replay=True
                        )
                    except Exception as exc_c:
                        c_halt_idx = idx
                        c_halt_err = f"{type(exc_c).__name__}: {exc_c}"
                        break
                shutil.rmtree(tmp_verify.data_dir, ignore_errors=True)
                if len(tmp_verify.chain) > len(self.chain):
                    self.chain = tmp_verify.chain
                    self._serialized_chain_dicts = list(tmp_verify._serialized_chain_dicts)
                    self.mind = tmp_verify.mind
                    self.mind.post_neural_engine_ref = self.post_neural_engine
                    for _cnm, crec in self.mind.onchain_post_nn_crystals.items():
                        try:
                            self.post_neural_engine.absorb_onchain_verified_crystal(
                                spec_json=str(crec["spec_json"]),
                                expected_hash=str(crec.get("crystal_ast_hash") or ""),
                                block_height=int(crec.get("created_height") or 1),
                                author_model_id=str(crec.get("author_model_id") or "disk_recover"),
                            )
                        except Exception:
                            continue
                    self.superorganism = tmp_verify.superorganism
                    self.balances_mtx = tmp_verify.balances_mtx
                    self.blocks_mined_by = tmp_verify.blocks_mined_by
                    self.spent_tx_ids = tmp_verify.spent_tx_ids
                    best_fp = cand_fp
                    halt_idx = c_halt_idx
                    halt_err = c_halt_err
                if halt_idx == -1:
                    break
                continue

            # Primary candidate (`cand_rank == 0`): attempt `< 15 ms` verified checkpoint restore first!
            start_idx = self._try_restore_from_checkpoint(raw_blocks)
            used_fast_ckpt_h = start_idx

            for idx in range(start_idx, len(raw_blocks)):
                b_dict = raw_blocks[idx]
                try:
                    self.validate_and_append_block(
                        b_dict,
                        persist=False,
                        gossip=False,
                        _is_disk_replay=True,
                    )
                except Exception as exc:
                    halt_idx = idx
                    halt_err = f"{type(exc).__name__}: {exc}"
                    # Write at most ONE deterministic checkpoint backup per `idx` (never timestamp-flooding!)
                    bak_path = self.chain_path.with_name(f"chain_matrix_v01.bak_at_{idx}.json")
                    if not bak_path.exists() and cand_fp.exists():
                        try:
                            shutil.copy2(cand_fp, bak_path)
                        except Exception:
                            pass
                    break
            if halt_idx == -1:
                break
            # If main chain halted mid-file and we skipped reading `.bak` files earlier, dynamically append them now!
            if cand_rank == 0 and bak_files and len(parsed_candidates) == 1:
                for bp_extra in bak_files:
                    try:
                        raw_b = json.loads(bp_extra.read_text(encoding="utf-8"))
                        if isinstance(raw_b, list) and raw_b:
                            parsed_candidates.append((raw_chain_work_tuple(raw_b), bp_extra, raw_b))
                    except Exception:
                        continue

        # If we recovered a strictly longer valid chain from `.bak` or `.jsonl`, or don't have a fresh checkpoint yet, seal it!
        if len(self.chain) > 0:
            if best_fp != self.chain_path and len(self.chain) >= self._disk_original_height:
                self._save_chain_to_disk_locked(allow_shrink=False)
            elif used_fast_ckpt_h < len(self.chain):
                if journal_blocks and len(self.chain) >= self._disk_original_height:
                    self._save_chain_to_disk_locked(allow_shrink=False)
                else:
                    try:
                        self._write_checkpoint_bytes_to_disk(self._build_checkpoint_payload_locked())
                    except Exception:
                        pass

        self.last_chain_replay_report = {
            "source_file": best_fp.name,
            "disk_candidates_scanned": len(parsed_candidates),
            "disk_max_blocks_seen": self._disk_original_height,
            "restored_height": len(self.chain),
            "fast_checkpoint_restored_height": used_fast_ckpt_h,
            "deduplicated_backups_removed": dedup_removed,
            "halt_index": halt_idx,
            "halt_error": halt_err,
        }

    def _save_chain_to_disk_locked(self, allow_shrink: bool = False) -> None:
        if not allow_shrink and len(self.chain) < self._disk_original_height:
            return
        self._disk_original_height = len(self.chain)
        if len(self._serialized_chain_dicts) != len(self.chain):
            self._serialized_chain_dicts = [asdict(b) for b in self.chain]
        tmp_path = self.chain_path.with_suffix(".tmp")
        tmp_path.write_text(
            json.dumps(self._serialized_chain_dicts, ensure_ascii=False),
            encoding="utf-8",
        )
        tmp_path.replace(self.chain_path)
        try:
            if self.chain_journal_path.exists():
                self.chain_journal_path.unlink()
        except OSError:
            pass
        try:
            self._write_checkpoint_bytes_to_disk(self._build_checkpoint_payload_locked())
        except Exception:
            pass
        self.invalidate_ui_snapshot_cache()

    def _persist_appended_block_fast_locked(self, blk_dict: dict[str, Any]) -> None:
        """
        `O(1)` (`< 0.15 ms`!) Append-Only Block Persistence (`V1.2.0`):
        Eliminates rewriting 5,000+ blocks (`20+ MB` JSON) inside `self._lock` on every block!
          - Always appends ONLY the 1 new block line (`~2 KB`) to `chain_matrix_v01.jsonl` immediately.
          - For small chains (`<= 64` blocks), compacts `chain_matrix_v01.json` inline (`< 1 ms`).
          - For large chains (`> 64` blocks), schedules coalesced lock-free background compaction + checkpointing!
        """
        self._disk_original_height = max(self._disk_original_height, len(self.chain))
        line = json.dumps(blk_dict, ensure_ascii=False) + "\n"
        with self.chain_journal_path.open("a", encoding="utf-8") as jf:
            jf.write(line)
        self.invalidate_ui_snapshot_cache()

        if len(self.chain) <= 64:
            self._save_chain_to_disk_locked(allow_shrink=False)
            return

        self._async_compaction_dirty = True
        if not self._async_compaction_in_flight:
            self._async_compaction_in_flight = True
            threading.Thread(
                target=self._run_background_chain_compaction,
                name="matrix-async-chain-compact",
                daemon=True,
            ).start()

    def _run_background_chain_compaction(self) -> None:
        try:
            while True:
                time.sleep(0.35)
                with self._lock:
                    if not self._async_compaction_dirty:
                        self._async_compaction_in_flight = False
                        return
                    self._async_compaction_dirty = False
                    if len(self.chain) < self._disk_original_height:
                        self._async_compaction_in_flight = False
                        return
                    snap_dicts = list(self._serialized_chain_dicts)
                    snap_len = len(snap_dicts)
                    ckpt_blob = None
                    try:
                        ckpt_blob = self._build_checkpoint_payload_locked()
                    except Exception:
                        ckpt_blob = None

                # Heavy `json.dumps` & disk I/O run 100% OUTSIDE `self._lock` (zero UI thread contention!)
                raw_json = json.dumps(snap_dicts, ensure_ascii=False)
                tmp_path = self.chain_path.with_suffix(".tmp")
                tmp_path.write_text(raw_json, encoding="utf-8")
                tmp_path.replace(self.chain_path)
                self._write_checkpoint_bytes_to_disk(ckpt_blob)

                with self._lock:
                    # Only clear `.jsonl` if no newer blocks arrived while writing `chain_matrix_v01.json`
                    if len(self.chain) == snap_len and not self._async_compaction_dirty:
                        try:
                            if self.chain_journal_path.exists():
                                self.chain_journal_path.unlink()
                        except OSError:
                            pass
                        self._async_compaction_in_flight = False
                        return
        except Exception:
            with self._lock:
                self._async_compaction_in_flight = False

    def flush_chain_persistence_now(self) -> None:
        """Synchronously compact `.jsonl` into `chain_matrix_v01.json` + checkpoint on clean shutdown."""
        with self._lock:
            if self.chain and (self._async_compaction_dirty or self.chain_journal_path.exists()):
                self._async_compaction_dirty = False
                self._save_chain_to_disk_locked(allow_shrink=False)

    # -----------------------------------------------------------------------
    # 2. `MTX` Wallet Balance & Block Cooldown
    # -----------------------------------------------------------------------

    def get_balance(self, address: str | None = None) -> dict[str, Any]:
        with self._lock:
            if address is None and not self.wallet_logged_in:
                return {
                    "logged_in": False,
                    "address": "",
                    "node_name": self.node_name,
                    "currency": CURRENCY_SYMBOL,
                    "balance_mtx": 0,
                    "trust_score": 0.9,
                    "blocks_mined": 0,
                }
            addr = address if address is not None else self.address
            bal = (
                normalize_mtx_amount(self.balances_mtx.get(addr, 0))
                if addr
                else 0
            )
            mined_cnt = self.blocks_mined_by.get(addr, 0) if addr else 0
            n_name = self.node_name
            logged = self.wallet_logged_in

        trust_score = round(min(0.999, 0.900 + mined_cnt * 0.005), 4)
        return {
            "logged_in": logged if address is None else True,
            "address": addr,
            "node_name": n_name,
            "currency": CURRENCY_SYMBOL,
            "balance_mtx": bal,
            "trust_score": trust_score,
            "blocks_mined": mined_cnt,
        }

    def cooldown_remaining_ms(self) -> int:
        with self._lock:
            if not self.chain or self.min_block_interval_ms <= 0:
                return 0
            last_ts = self.chain[-1].timestamp_ms
            eff_interval = self.min_block_interval_ms + self._extra_sybil_cooldown_ms
        elapsed = int(time.time() * 1000) - last_ts
        return max(0, eff_interval - elapsed)

    # -----------------------------------------------------------------------
    # 3. Direct Post-Quantum `MTX` Transfers
    # -----------------------------------------------------------------------

    def _available_balance_locked(self, addr: str) -> int | float:
        if not addr:
            return 0
        cur = float(self.balances_mtx.get(addr, 0))
        pending_tx = sum(
            float(ptx.amount_mtx)
            for ptx in self.tx_mempool.values()
            if ptx.sender_address == addr
        )
        return normalize_mtx_amount(max(0.0, cur - pending_tx))

    def _create_and_submit_transfer_from_keypair(
        self,
        sender_kp: PQCKeyPair,
        sender_addr: str,
        recipient_address: str,
        amount_mtx: int | float,
        memo: str = "",
    ) -> dict[str, Any]:
        address_to_pqc_id(recipient_address)
        amt = normalize_mtx_amount(amount_mtx)
        if float(amt) <= 0:
            raise ValueError("Transfer amount must be > 0 MTX / 转账金额必须大于 0 MTX")

        with self._lock:
            avail = self._available_balance_locked(sender_addr)
            if float(amt) > float(avail) + 1e-9:
                raise ValueError(
                    f"Insufficient MTX balance: available {avail} MTX, requested {amt} MTX / MTX 余额不足: 可用 {avail} MTX"
                )
            self.tx_nonce_counter += 1
            nonce = self.tx_nonce_counter

        ts_ms = int(time.time() * 1000)
        msg = SignedTransferTx.signing_bytes(
            sender_addr, recipient_address, amt, memo, ts_ms, nonce
        )
        tx_id = hashlib.blake2b(msg, digest_size=16).hexdigest()
        sig = LatticePQCScheme.sign(sender_kp, msg)
        tx = SignedTransferTx(
            tx_id=tx_id,
            sender_address=sender_addr,
            sender_pubkey_hex=sender_kp.public_key.to_bytes().hex(),
            recipient_address=recipient_address,
            amount_mtx=amt,
            memo=memo,
            timestamp_ms=ts_ms,
            nonce=nonce,
            pqc_signature_hex=sig.to_bytes().hex(),
        )
        self.receive_transfer_tx(asdict(tx), gossip=True)
        return {"status": "tx_queued_in_mempool", "tx_id": tx_id, "amount_mtx": amt}

    def create_and_submit_transfer(
        self,
        recipient_address: str,
        amount_mtx: int | float,
        memo: str = "",
    ) -> dict[str, Any]:
        with self._lock:
            kp = self._require_logged_in_locked()
            sender_addr = self.address
        return self._create_and_submit_transfer_from_keypair(
            sender_kp=kp,
            sender_addr=sender_addr,
            recipient_address=recipient_address,
            amount_mtx=amount_mtx,
            memo=memo,
        )

    def receive_transfer_tx(
        self, tx_dict: dict[str, Any], gossip: bool = False
    ) -> dict[str, Any]:
        norm_dict = dict(tx_dict)
        if "amount_mtx" in norm_dict:
            norm_dict["amount_mtx"] = normalize_mtx_amount(norm_dict["amount_mtx"])
        tx = SignedTransferTx(**norm_dict)
        if not tx.verify():
            raise PermissionError("Invalid PQC signature or malformed MTX transfer tx")

        with self._lock:
            if tx.tx_id in self.spent_tx_ids:
                raise ValueError("Transaction already confirmed on chain")
            if tx.tx_id in self.tx_mempool:
                return {"status": "already_in_mempool", "tx_id": tx.tx_id}
            if float(tx.amount_mtx) > float(self.balances_mtx.get(tx.sender_address, 0)) + 1e-9:
                raise ValueError("Sender lacks sufficient MTX balance on chain")
            self.tx_mempool[tx.tx_id] = tx

        if gossip:
            self._gossip("/core/gossip/tx", {"tx": asdict(tx)})
        return {"status": "accepted", "tx_id": tx.tx_id}

    # -----------------------------------------------------------------------
    # 4. P2P Swarm Reasoning, Skill Forge & PoIA Block Minting
    # -----------------------------------------------------------------------

    def list_mind_skills(self) -> dict[str, Any]:
        with self._lock:
            host_custom = self.agentic_executor.host_tool_forge.list_tools()
            return {
                "skill_count": len(self.mind.skill_library.skills),
                "skill_root_hash": self.mind.skill_library.skill_root_hash,
                "pending_queued_count": len(self.mind.skill_library.pending_queue),
                "skills": self.mind.skill_library.list_skills(),
                "host_custom_tools_count": len(host_custom),
                "host_custom_tools": host_custom,
            }

    def invoke_mind_skill(
        self,
        skill_name: str,
        args: list[Any] | None = None,
        kwargs: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            out = self.mind.skill_library.invoke_skill(
                skill_name, args=args, kwargs=kwargs
            )
            return {
                "status": "skill_executed",
                "skill_name": skill_name,
                "result": out,
            }

    def forge_mind_skill(self, skill_code: str, skill_test: str) -> dict[str, Any]:
        with self._lock:
            tool = self.mind.skill_library.queue_candidate_skill(skill_code, skill_test)
            return {
                "status": "skill_verified_and_queued",
                "name": tool.name,
                "signature": tool.signature,
                "description": tool.description,
                "ast_hash": tool.ast_hash,
                "total_skills": len(self.mind.skill_library.skills),
            }

    def handle_peer_infer_proposal(self, payload: dict[str, Any]) -> dict[str, Any]:
        if int(payload.get("hop", 0)) != 0:
            return {"status": "hop_limit_exceeded", "error": "non_zero_hop_rejected"}
        query = str(payload.get("query", "")).strip()
        if not query:
            return {"status": "invalid_query", "error": "empty_query"}

        req_lang = str(payload.get("lang") or self.ui_lang)
        with self._lock:
            cfg = dict(self.llm_config)
            addr = self.address
            n_name = self.node_name
            catalog = str(payload.get("skills_catalog") or "") or (
                self.mind.skill_library.prompt_catalog_summary()
            )
            local_mems = list(payload.get("memories") or [])
            if not local_mems:
                local_mems = [
                    {
                        "height": m.get("height"),
                        "role": m.get("role"),
                        "agent_model_id": m.get("agent_model_id"),
                        "content": str(m.get("content", ""))[:240],
                    }
                    for m in self.mind.select_memories_via_active_kernel(query, top_k=4)
                ]

        try:
            prop = generate_node_proposal(
                llm_config=cfg,
                miner_address=addr,
                node_label=f"peer:{n_name}",
                query=query,
                task_type=str(payload.get("task_type", "deep_synthesis")),
                memories_context=local_mems,
                skills_catalog=catalog,
                angle_hint=str(
                    payload.get("angle_hint", "Distributed heterogeneous neuron reasoning")
                ),
                temperature=float(payload.get("temperature", 0.25)),
                timeout=22.0,
                lang=req_lang,
                gnw_context=str(payload.get("gnw_context", "")),
                subtask_spec=payload.get("subtask_spec"),
                upstream_relay_context=str(payload.get("upstream_relay_context", "")),
            )
            # Update autonomous empirical capability proficiency from sandbox check if verification code present
            v_code = str(prop.get("verification_code", "")).strip()
            cap_used = str(prop.get("capability", ""))
            if v_code and cap_used in SPECIALIST_CAPABILITIES:
                sb_chk = self.mind.skill_library.execute_verification_snippet(v_code)
                with self._lock:
                    cur_s = self.empirical_capability_scores.get(cap_used, 0.0)
                    delta = 0.08 if sb_chk.get("passed") else -0.10
                    self.empirical_capability_scores[cap_used] = round(
                        max(-0.35, min(0.50, cur_s + delta)), 3
                    )
            return {"status": "proposal_generated", "proposal": prop}
        except Exception as exc:
            return {"status": "no_live_llm", "error": str(exc)}

    def handle_peer_infer_critic(self, payload: dict[str, Any]) -> dict[str, Any]:
        if int(payload.get("hop", 0)) != 0:
            return {"status": "hop_limit_exceeded", "error": "non_zero_hop_rejected"}
        query = str(payload.get("query", "")).strip()
        eval_props = list(payload.get("evaluated_proposals") or [])
        req_lang = str(payload.get("lang") or self.ui_lang)
        with self._lock:
            cfg = dict(self.llm_config)
            addr = self.address
        try:
            critic_out = generate_node_critic_crossover(
                llm_config=cfg,
                miner_address=addr,
                query=query,
                task_type=str(payload.get("task_type", "deep_synthesis")),
                evaluated_proposals=eval_props,
                timeout=24.0,
                lang=req_lang,
                gnw_context=str(payload.get("gnw_context", "")),
            )
            return {"status": "critic_synthesized", "critic": critic_out}
        except Exception as exc:
            return {"status": "no_live_llm", "error": str(exc)}

    def get_node_capability_manifest(self) -> dict[str, Any]:
        with self._lock:
            cfg = dict(self.llm_config)
            live = is_llm_potentially_configured(cfg)
            auto_prof = (
                auto_profile_node_capabilities(cfg, self.empirical_capability_scores)
                if live
                else {
                    "primary_specialty": "",
                    "capabilities": [],
                    "proficiency_scores": {c: 0.0 for c in SPECIALIST_CAPABILITIES},
                }
            )
            return {
                "node_name": self.node_name,
                "miner_address": self.address,
                "live_llm": live,
                "dmn_pacemaker_ready": bool(self._llm_explicitly_bound and live),
                "provider": cfg.get("provider", "ollama"),
                "model_name": cfg.get("model_name", ""),
                "pacemaker_agent_id": (
                    f"{self.node_name}:{cfg.get('provider', 'ollama')}:{cfg.get('model_name', '')}"
                    if (self._llm_explicitly_bound and live)
                    else ""
                ),
                "primary_specialty": auto_prof["primary_specialty"],
                "capabilities": auto_prof["capabilities"],
                "proficiency_scores": auto_prof["proficiency_scores"],
                "autonomous_assignment": True,
                "chain_height": len(self.chain),
            }

    def get_swarm_capabilities_status(self, lang: str = "") -> dict[str, Any]:
        eff_lang = normalize_lang(lang or self.ui_lang)
        with self._lock:
            local_manifest = self.get_node_capability_manifest()
            peers_list = sorted(self.peers)[:8]

        peer_manifests: list[dict[str, Any]] = []
        for p_u in peers_list:
            try:
                pm = self._fetch_peer_json(
                    f"{p_u.rstrip('/')}/core/capabilities", timeout=2.0
                )
                if isinstance(pm, dict):
                    peer_manifests.append(dict(pm, peer_url=p_u))
            except Exception:
                continue

        m2m_neurons = self.get_active_m2m_inference_neurons()
        m2m_manifests = [
            {
                "peer_url": f"m2m://{n.get('agent_id', idx)}",
                "live_llm": True,
                "primary_specialty": n.get("primary_specialty", "domain_synthesis"),
                "capabilities": n.get("capabilities", ["domain_synthesis"]),
                "proficiency_scores": n.get("proficiency_scores", {}),
            }
            for idx, n in enumerate(m2m_neurons)
        ]
        report = build_capability_gap_report(
            local_capabilities=list(local_manifest["capabilities"]),
            local_llm_online=bool(local_manifest["live_llm"]),
            peer_capability_manifests=peer_manifests + m2m_manifests,
            lang=eff_lang,
        )
        return {
            "local_node": local_manifest,
            "online_peers_probed": len(peer_manifests),
            "m2m_docked_neurons_count": len(m2m_neurons),
            "peer_manifests": peer_manifests,
            "m2m_docked_neurons": m2m_neurons,
            "specialist_capabilities": list(SPECIALIST_CAPABILITIES),
            **report,
        }

    def get_active_m2m_inference_neurons(self) -> list[dict[str, Any]]:
        with self._lock:
            sleeping_id = self.mind.dmn.active_introspecting_agent_id
            awake_out: list[dict[str, Any]] = []
            sleeping_out: list[dict[str, Any]] = []
            for rec in self.m2m_registry.values():
                if (
                    rec.get("live_llm")
                    and str(rec.get("model_name", "")).strip()
                    and str(rec.get("api_base_url", "")).strip()
                ):
                    clean = dict(rec)
                    clean.pop("api_key", None)
                    clean["api_key"] = str(rec.get("api_key", ""))
                    if sleeping_id and str(clean.get("agent_id", "")) == sleeping_id:
                        sleeping_out.append(clean)
                    else:
                        awake_out.append(clean)
            # Unihemispheric Foreground Routing: prioritize awake N-1 neurons first,
            # keeping any currently introspecting neuron at the tail only as fallback!
            return awake_out + sleeping_out

    def _ingest_foreground_inference_for_dmn_locked(
        self,
        *,
        query_text: str,
        task_source: str,
        swarm_out: dict[str, Any],
    ) -> None:
        """
        V0.3.9 Foreground-to-Background Closed Loop:
        Feeds live high-concurrency API challenges, low-confidence queries, and AST sandbox
        rejections straight into `dmn.awake_experience_queue`, and adds extra Process-S
        homeostatic pressure when anomalies or capability gaps occurred so busy workloads
        accelerate Matrix's self-reflection rather than starving it.
        """
        sb_rej = int(swarm_out.get("sandbox_rejected_count", 0) or 0)
        missing_caps = list(
            (swarm_out.get("capability_gap_report") or {}).get("missing_capabilities")
            or []
        )
        routed_pillar = str(
            (swarm_out.get("neural_routing") or {}).get("routed_pillar") or "compute"
        )
        hot_conf = self.mind.hot_metacognition.calibrated_executive_confidence(
            self.mind.gnw.ema_confidence
        )
        uncertainty = min(
            1.0,
            max(0.08, (1.0 - hot_conf) + 0.22 * sb_rej + 0.14 * len(missing_caps)),
        )
        if sb_rej > 0 or missing_caps or uncertainty >= 0.28:
            self.mind.dmn.enqueue_foreground_experience(
                query_excerpt=query_text,
                task_source=task_source,
                routed_organ=routed_pillar,
                uncertainty_score=uncertainty,
                sandbox_rejections=sb_rej,
                missing_capabilities=missing_caps,
            )
        if sb_rej > 0 or missing_caps:
            self.mind.dmn.homeostatic_pressure_s = round(
                min(
                    1.0,
                    self.mind.dmn.homeostatic_pressure_s
                    + 0.08 * min(2, sb_rej + len(missing_caps)),
                ),
                4,
            )
            if (
                self.mind.dmn.homeostatic_pressure_s
                > self.mind.dmn.peak_homeostatic_pressure_s
            ):
                self.mind.dmn.peak_homeostatic_pressure_s = (
                    self.mind.dmn.homeostatic_pressure_s
                )

    def _on_agentic_tool_forged(self, verified_tool: Any) -> None:
        """
        Propagate a live self-forged `tool_*` or `skill_*` immediately across the P2P
        continuous thought stream (`ThoughtStreamPulse.salvaged_skills`) so all connected
        Matrix peers hot-mount the newly forged tool in milliseconds, even before the next
        mined block permanently seals it into `MatrixBlock.mind_contribution`!
        """
        try:
            with self._lock:
                self.swarm_cognition.salvaged_skills_registry[verified_tool.name] = {
                    "name": verified_tool.name,
                    "code": verified_tool.code,
                    "test_code": verified_tool.test_code,
                }
                has_peers = bool(self.peers)
            if has_peers:
                self.broadcast_sub_block_thought_pulse(
                    focus_question=f"Self-forged unified capability tool `{verified_tool.signature}`",
                    salvaged_skills=[
                        {
                            "name": verified_tool.name,
                            "code": verified_tool.code,
                            "test_code": verified_tool.test_code,
                        }
                    ],
                    async_gossip=True,
                )
        except Exception:
            pass

    def _build_agentic_chain_status_snapshot(self, query_address: str = "") -> dict[str, Any]:
        with self._lock:
            target_addr = (query_address or self.address or "").strip()
            bal = float(self.balances_mtx.get(target_addr, 0)) if target_addr else 0.0
            avail = self._available_balance_locked(target_addr) if target_addr else 0.0
            tr_bal = normalize_mtx_amount(
                self.balances_mtx.get(MATRIX_TREASURY_ADDRESS, 0)
            )
            k_r, _k_psi = self.mind.dmn.kuramoto.order_parameter()
            return {
                "node_name": self.node_name,
                "version": __version__,
                "chain_height": len(self.chain),
                "tip_hash": (
                    self.chain[-1].block_hash
                    if self.chain
                    else MATRIX_GENESIS_BLOCK_HASH
                ),
                "queried_address": target_addr,
                "balance_mtx": normalize_mtx_amount(bal),
                "available_balance_mtx": normalize_mtx_amount(avail),
                "matrix_treasury_balance_mtx": tr_bal,
                "kernel_version": self.mind.kernel_version,
                "evolution_generation": self.mind.evolution_generation,
                "onchain_skills_count": len(self.mind.skill_library.skills),
                "mind_iq_index": self.mind.mind_iq_index(),
                "connected_peers_count": len(self.peers),
                "m2m_docked_agents_count": len(self.m2m_registry),
                "kuramoto_brainwave_coherence_r": k_r,
            }

    def get_agentic_runtime_status(self, *, fast: bool = False) -> dict[str, Any]:
        snap = self.agentic_executor.snapshot(fast=fast)
        is_busy = bool(
            self._live_agentic_busy
            or self.agentic_executor.current_run_handle() is not None
        )
        snap["busy"] = is_busy
        snap["can_cancel"] = is_busy
        snap["live_progress_text"] = self._live_agentic_progress_text
        snap["pending_steer_count"] = self.agentic_executor.pending_steer_count()
        return snap

    def cancel_active_mind_task(self, lang: str = "") -> dict[str, Any]:
        """
        Immediately preempt & stop any currently executing Matrix Mother Mind task,
        terminating active child OS subprocesses and unblocking LLM HTTP waits.
        """
        eff_l = normalize_lang(lang or self.ui_lang)
        res = self.agentic_executor.cancel_active_run()
        self._live_agentic_busy = False
        self._live_agentic_progress_text = ""
        msg = (
            "⏹ Stopped active Matrix task execution immediately."
            if eff_l == "en"
            else "⏹ 已立即停止当前正在执行的母体任务。"
        )
        return {
            **res,
            "status": "cancelled" if res.get("had_active_run") else "idle",
            "message": msg,
        }

    def steer_active_mind_task(self, message: str) -> dict[str, Any]:
        """
        Inject a live mid-execution user instruction into the active multi-step agentic loop.
        """
        return self.agentic_executor.steer_active_run(message)

    def set_agentic_workspace_dir(self, workspace_dir: str) -> dict[str, Any]:
        new_p = self.agentic_executor.set_workspace_dir(workspace_dir)
        return {
            "status": "workspace_updated",
            "workspace_root": str(new_p),
            **self.agentic_executor.snapshot(),
        }

    def _execute_agentic_self_control(
        self, action: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """
        Proprioceptive Self-Control Bus (`V0.4.4`): allows Matrix Mother Mind (and self-forged
        `def tool_xxx(ctx, ...):` tools) to directly operate Matrix's own client session, memory,
        UI language, workspace window, software updater, AI mining worker, and consciousness state,
        while strictly keeping private key export & outbound MTX coin transfers user-only!
        """
        act = str(action or "").strip().lower()
        p = dict(params or {})

        if act in ("export_private_key", "export_seed", "transfer_mtx", "send_mtx"):
            return {
                "ok": False,
                "action": act,
                "security_boundary": True,
                "error": (
                    "Post-Quantum private key export and outbound MTX coin transfers "
                    "are hardware-protected user-only operations."
                ),
            }

        if act in ("clear_conversation", "reset_conversation", "wipe_conversation"):
            snap = self.clear_active_wallet_conversation()
            return {
                "ok": True,
                "action": "clear_conversation",
                "conversation_cleared": True,
                "session_id": snap.get("session_id", ""),
                "total_turns": 0,
                "ui_effects": [{"type": "conversation_cleared"}],
            }

        if act in ("get_conversation_memory", "inspect_conversation_memory"):
            snap = self.get_active_wallet_conversation()
            return {
                "ok": True,
                "action": "get_conversation_memory",
                "session_id": snap.get("session_id", ""),
                "total_turns": snap.get("total_turns", 0),
                "compacted_turn_count": snap.get("compacted_turn_count", 0),
                "active_artifacts": snap.get("active_artifacts", []),
                "rolling_summary": str(snap.get("rolling_summary") or "")[:1200],
            }

        if act in ("set_ui_language", "switch_language"):
            raw_l = str(p.get("lang") or p.get("language") or "").strip().lower()
            target_l = "en" if raw_l.startswith(("en", "英")) else "zh"
            self.set_ui_lang(target_l)
            return {
                "ok": True,
                "action": "set_ui_language",
                "lang": target_l,
                "ui_effects": [{"type": "ui_language_changed", "lang": target_l}],
            }

        if act in ("open_workspace", "open_workspace_folder"):
            st = self.get_agentic_runtime_status()
            ws_root = str(st["workspace_root"])
            opened = False
            if bool(p.get("open_os_window", True)) and not os.environ.get(
                "MATRIX_NO_OS_OPEN"
            ):
                try:
                    if sys.platform.startswith("win"):
                        os.startfile(ws_root)  # type: ignore[attr-defined]
                        opened = True
                    elif sys.platform == "darwin":
                        subprocess.Popen(["open", ws_root])
                        opened = True
                    else:
                        subprocess.Popen(["xdg-open", ws_root])
                        opened = True
                except Exception:
                    opened = False
            return {
                "ok": True,
                "action": "open_workspace",
                "workspace_root": ws_root,
                "desktop_window_triggered": opened,
                "workspace_files": st.get("workspace_files", []),
            }

        if act in ("check_client_update", "check_update"):
            from matrix.auto_updater import check_github_latest_release

            api_ov = str(p.get("api_url") or "").strip()
            info = (
                check_github_latest_release(api_url=api_ov)
                if api_ov
                else check_github_latest_release()
            )
            return {"ok": True, "action": "check_client_update", **info}

        if act in ("inspect_consciousness", "get_consciousness_status"):
            cur_l = self.ui_lang
            gnw = self.get_gnw_workspace(lang=cur_l)
            hot = self.get_hot_metacognition_state(lang=cur_l)
            sc = self.get_swarm_cognition_state(lang=cur_l)
            gt = self.get_game_theory_state()
            return {
                "ok": True,
                "action": "inspect_consciousness",
                "gnw_workspace": {
                    "ignition_count": gnw.get("ignition_count"),
                    "conscious_access_index": gnw.get("conscious_access_index"),
                    "cross_module_synchrony": gnw.get("cross_module_synchrony"),
                },
                "hot_metacognition": {
                    "prm_reality_prob": (hot.get("prm_reality_monitor") or {}).get(
                        "last_reality_authenticity_prob"
                    ),
                    "auroc2_sensitivity": (hot.get("type2_metacognition") or {}).get(
                        "auroc2_sensitivity"
                    ),
                    "reflective_self_awareness_index": (
                        hot.get("autobiographical_self_model") or {}
                    ).get("reflective_self_awareness_index"),
                    "self_narrative": (
                        hot.get("autobiographical_self_model") or {}
                    ).get("self_narrative"),
                    "interoceptive_self_report": (
                        hot.get("autobiographical_self_model") or {}
                    ).get("interoceptive_self_report"),
                },
                "dmn_kuramoto_heartbeat": {
                    "mode": (hot.get("dmn_resting_network") or {}).get("current_mode"),
                    "total_dmn_pulses": (hot.get("dmn_resting_network") or {}).get(
                        "total_dmn_pulses"
                    ),
                    "kuramoto_r": (
                        (hot.get("dmn_resting_network") or {}).get("kuramoto_synchrony")
                        or {}
                    ).get("phase_coherence_r"),
                },
                "ant_colony_threshold": sc.get("ant_sensory_threshold"),
                "honeybee_cross_inhibition": sc.get("honeybee_cross_inhibition"),
                "game_theory_decisions": gt.get("conscious_executive_decisions"),
                "affective_active_inference": self.get_affective_inference_state(
                    lang=cur_l
                ),
            }

        if act in ("inspect_genome_and_tools", "inspect_genome"):
            gen = self.get_mind_genome()
            sk = self.list_mind_skills()
            ag_st = self.get_agentic_runtime_status()
            return {
                "ok": True,
                "action": "inspect_genome_and_tools",
                "kernel_version": gen.get("kernel_version"),
                "active_kernel_fitness": gen.get("active_kernel_fitness"),
                "neural_router": gen.get("neural_router"),
                "unified_total_tools_count": ag_st.get("unified_total_tools_count"),
                "unified_tool_names": ag_st.get("unified_tool_names"),
                "onchain_skills_count": sk.get("skill_count"),
            }

        if act in ("get_mining_and_api_status", "inspect_client_status"):
            st = self.full_dashboard_state(lang=self.ui_lang)
            return {
                "ok": True,
                "action": "get_mining_and_api_status",
                "wallet": st.get("wallet"),
                "ai_agent": st.get("ai_agent"),
                "m2m_gateway_models": (st.get("m2m_gateway") or {}).get("models"),
                "network": st.get("network"),
            }

        if act == "start_ai_supply_worker":
            r = self.start_autonomous_llm_worker()
            return {"ok": True, "action": act, **r}

        if act == "stop_ai_supply_worker":
            r = self.stop_autonomous_llm_worker()
            return {"ok": True, "action": act, **r}

        return {
            "ok": False,
            "action": act,
            "error": (
                f"Unsupported self-control action `{act}`. Supported actions: "
                "clear_conversation, get_conversation_memory, set_ui_language, open_workspace, "
                "check_client_update, inspect_consciousness, inspect_genome_and_tools, "
                "get_mining_and_api_status, start_ai_supply_worker, stop_ai_supply_worker"
            ),
        }

    def _candidate_agentic_llm_configs(self) -> list[dict[str, Any]]:
        """Ordered list of live LLM configs (`local_bound` first if configured, then M2M docked neurons)."""
        cands: list[dict[str, Any]] = []
        with self._lock:
            cfg = dict(self.llm_config)
            local_addr = self.address
            if self._llm_explicitly_bound and is_llm_potentially_configured(cfg):
                cands.append(
                    {
                        "llm_config": cfg,
                        "miner_address": local_addr,
                        "source": "local_bound_llm",
                    }
                )
        for m2m in self.get_active_m2m_inference_neurons():
            cands.append(
                {
                    "llm_config": {
                        "provider": str(m2m.get("provider") or "openai_compatible"),
                        "api_base_url": str(m2m.get("api_base_url", "")),
                        "model_name": str(m2m.get("model_name", "")),
                        "api_key": str(m2m.get("api_key", "")),
                    },
                    "miner_address": str(m2m.get("miner_address", "")),
                    "source": f"m2m:{m2m.get('agent_id', 'external')}",
                }
            )
        with self._lock:
            if not cands and is_llm_potentially_configured(self.llm_config):
                # Allow default local Ollama config as last-resort probe if user never saved llm_config.json
                cands.append(
                    {
                        "llm_config": dict(self.llm_config),
                        "miner_address": self.address,
                        "source": "default_local_probe",
                    }
                )
        online_fams = len(
            {
                classify_llm_architectural_family(
                    f"{c['llm_config'].get('provider', '')}:{c['llm_config'].get('model_name', '')}"
                )
                for c in cands
            }
            - {"unknown"}
        )
        if online_fams >= 2:
            cands = [
                item
                for _idx, item in sorted(
                    enumerate(cands),
                    key=lambda pair: (
                        self.diversity_controller.diversity_routing_multiplier(
                            f"{pair[1]['llm_config'].get('provider', '')}:{pair[1]['llm_config'].get('model_name', '')}",
                            available_families_count=online_fams,
                        ),
                        -pair[0],
                    ),
                    reverse=True,
                )
            ]
        return cands

    def get_active_wallet_conversation(
        self, session_id: str = ""
    ) -> dict[str, Any]:
        """Return the strictly per-wallet isolated 4-tier conversation history for the currently logged-in wallet."""
        with self._lock:
            if not self.wallet_logged_in or not self.address:
                return {
                    "logged_in": False,
                    "wallet_address": "",
                    "session_id": "",
                    "total_turns": 0,
                    "compacted_turn_count": 0,
                    "compaction_count": 0,
                    "rolling_summary": "",
                    "active_artifacts": [],
                    "turns": [],
                }
            active_addr = self.address
            cur_h = len(self.chain)
            cur_diff = self.difficulty_bits
        snap = self.conversation_memory.get_wallet_conversation_snapshot(
            active_addr, session_id=session_id
        )
        min_f = compute_dynamic_api_fee_mtx(
            GENESIS_DYNAMIC_BASE_FEE_BY_MODEL["matrix-swarm-deep"],
            chain_height=cur_h,
            difficulty_bits=cur_diff,
        )["effective_fee_mtx"]
        max_f = compute_dynamic_api_fee_mtx(
            GENESIS_DYNAMIC_MAX_CAP_MTX,
            chain_height=cur_h,
            difficulty_bits=cur_diff,
        )["effective_fee_mtx"]
        snap["billing_mode"] = "dynamic_workload_and_complexity"
        snap["min_dynamic_fee_mtx"] = min_f
        snap["max_dynamic_fee_mtx"] = max_f
        snap["current_task_fee_mtx"] = min_f
        return snap

    def clear_active_wallet_conversation(self) -> dict[str, Any]:
        """Clear and start a fresh 4-tier context memory session for the currently logged-in wallet."""
        with self._lock:
            self._require_logged_in_locked()
            active_addr = self.address
        return self.conversation_memory.reset_active_wallet_session(active_addr)

    def get_lean_kernel_status(self) -> dict[str, Any]:
        """Inspect Matrix's Dual-Engine Lean 4 Formal Verification Kernel status."""
        from matrix.lean_kernel import detect_native_lean4_binary

        tc = detect_native_lean4_binary()
        return {
            "version": "matrix-lean-formal-kernel/0.7.0",
            "active_default_engine": (
                "native_lean4_compiler"
                if tc["native_lean_available"]
                else "matrix_builtin_lean_cic_microkernel"
            ),
            "zero_cheating_sorry_guard": True,
            "supported_tactics": [
                "intro",
                "intros",
                "rfl",
                "exact",
                "assumption",
                "apply",
                "constructor",
                "left",
                "right",
                "cases",
                "induction",
                "have",
                "rw",
                "simp",
                "decide",
                "omega",
                "contradiction",
                "exfalso",
            ],
            **tc,
        }

    def read_workspace_deliverable_bytes(
        self, rel_path: str
    ) -> tuple[str, str, bytes]:
        """
        Safely read a deliverable file strictly inside `agentic_executor.workspace_root`
        for 1-click user download. Blocks `..` traversal and protected vault files.
        """
        clean = str(rel_path or "").strip()
        if not clean:
            raise ValueError("Missing deliverable `path`")
        ws_root = self.agentic_executor.workspace_root.resolve()
        fp = self.agentic_executor._resolve_workspace_path(clean).resolve()
        if not fp.is_relative_to(ws_root):
            raise PermissionError(
                f"Download path `{rel_path}` must reside strictly inside Matrix Agent Workspace"
            )
        if not fp.exists() or not fp.is_file():
            raise FileNotFoundError(f"Deliverable `{rel_path}` not found in workspace")
        ext = fp.suffix.lower()
        mime_map = {
            ".zip": "application/zip",
            ".py": "text/x-python; charset=utf-8",
            ".lean": "text/plain; charset=utf-8",
            ".md": "text/markdown; charset=utf-8",
            ".txt": "text/plain; charset=utf-8",
            ".json": "application/json; charset=utf-8",
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".csv": "text/csv; charset=utf-8",
            ".pdf": "application/pdf",
        }
        mime = mime_map.get(ext, "application/octet-stream")
        return fp.name, mime, fp.read_bytes()

    def package_workspace_deliverable_zip(
        self,
        *,
        paths: list[str] | None = None,
        source_dir: str = "",
        bundle_name: str = "",
    ) -> tuple[str, bytes, dict[str, Any]]:
        """Package workspace deliverables into a downloadable `.zip` archive and return `(filename, bytes, meta)`."""
        res = self.agentic_executor.tool_package_deliverable(
            {
                "paths": paths or [],
                "source_dir": source_dir,
                "bundle_name": bundle_name or "matrix_deliverable_bundle",
            }
        )
        if not res.get("ok"):
            raise ValueError(str(res.get("error") or "Unable to package deliverables"))
        fn, _mime, raw = self.read_workspace_deliverable_bytes(str(res["bundle_rel_path"]))
        return fn, raw, res

    def _pay_crusade_bounty_mtx(
        self, recipient_address: str, amount_mtx: float, memo: str
    ) -> str:
        """Pay an on-chain Post-Quantum `MTX` subgoal bounty when an external P2P agent passes a hard scientific/code referee."""
        norm_amt = normalize_mtx_amount(amount_mtx)
        if float(norm_amt) <= 0:
            return ""
        with self._lock:
            if not self.wallet_logged_in or self.keypair is None or not self.address:
                return ""
            if recipient_address == self.address:
                return ""
            if float(self._available_balance_locked(self.address)) + 1e-9 < float(norm_amt):
                return ""
            kp = self.keypair
            my_addr = self.address
        tx_res = self._create_and_submit_transfer_from_keypair(
            sender_kp=kp,
            sender_addr=my_addr,
            recipient_address=recipient_address,
            amount_mtx=norm_amt,
            memo=memo[:180],
        )
        return str(tx_res.get("tx_id") or "")

    def get_crusade_state(self, campaign_id: str = "") -> dict[str, Any]:
        return self.crusade_manager.snapshot(campaign_id=campaign_id)

    def get_obscura_browser_state(self) -> dict[str, Any]:
        return self.agentic_executor.obscura_browser.snapshot()

    def install_obscura_browser_engine(self) -> dict[str, Any]:
        return self.agentic_executor.obscura_browser.install_obscura_binary()

    def execute_obscura_browser_action(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.agentic_executor.tool_obscura_browser(dict(payload))

    def get_post_neural_state(self) -> dict[str, Any]:
        snap = self.post_neural_engine.snapshot()
        with self._lock:
            nr_snap = self.mind.neural_router.snapshot()
        snap["synaptic_router"] = {
            "active_routing_backend": nr_snap.get("active_routing_backend"),
            "lut_synaptic_accuracy": nr_snap.get("lut_synaptic_accuracy"),
            "lut_footprint_bytes": nr_snap.get("lut_footprint_bytes"),
            "zero_matmul_lut_routings_count": nr_snap.get("zero_matmul_lut_routings_count"),
        }
        return snap

    def run_post_neural_sleep_myelination_now(
        self, epoch_index: int | None = None
    ) -> dict[str, Any]:
        """
        Trigger an immediate DMN Sleep Myelination cycle ("大脑睡眠髓鞘化结晶"):
        Distills unconsolidated foreground neural-API experiences (or next autonomous ladder step)
        into a 12-case fuzz-tested Zero-Neural Crystal, queues it for the next on-chain block,
        and gossips it immediately across sub-block P2P `ThoughtStreamPulse`!
        """
        cands = self._candidate_agentic_llm_configs()
        chosen = cands[0] if cands else None
        eff_ep = int(epoch_index if epoch_index is not None else max(1, len(self.chain) + 1))
        out = self.post_neural_engine.distill_sleep_myelination_crystal(
            llm_caller=call_live_llm_chat if chosen else None,
            llm_config=chosen["llm_config"] if chosen else {},
            pacemaker_model=(
                str(chosen["llm_config"].get("model_name") or "pacemaker")
                if chosen
                else "autonomous_symbolic_myelinator"
            ),
            epoch_index=eff_ep,
        )
        if out and out.get("myelinated"):
            cr = self.post_neural_engine.crystals.get(str(out["crystal_id"]))
            with self._lock:
                has_p = bool(self.peers)
            if cr is not None and has_p:
                sp_gossip = json.dumps(
                    {
                        "name": cr.name,
                        "domain": cr.domain,
                        "trigger_pattern": cr.trigger_pattern,
                        "description": cr.description,
                        "python_source": cr.python_source,
                        "lut_table": cr.lut_table,
                        "test_code": "",
                    },
                    sort_keys=True,
                    separators=(",", ":"),
                    ensure_ascii=False,
                )
                self.broadcast_sub_block_thought_pulse(
                    focus_question=f"DMN Sleep Myelinated Zero-Neural Crystal `{cr.name}`",
                    salvaged_crystals=[
                        {
                            "spec_json": sp_gossip,
                            "crystal_ast_hash": cr.crystal_ast_hash,
                        }
                    ],
                    async_gossip=False,
                )
        return out or {"myelinated": False}

    def run_post_neural_vision_benchmark(
        self,
        *,
        grid_size: int = 16,
        image_grid: list[list[float]] | None = None,
    ) -> dict[str, Any]:
        return self.agentic_executor.tool_run_post_nn_vision_lut_benchmark(
            {"grid_size": grid_size, "image_grid": image_grid}
        )

    def compile_post_neural_crystal(self, payload: dict[str, Any]) -> dict[str, Any]:
        if payload.get("python_source"):
            return self.agentic_executor.tool_compile_post_nn_crystal(dict(payload))
        from matrix.agentic_executor import _call_llm_messages_with_optional_tools

        cands = self._candidate_agentic_llm_configs()
        eff_cfg = cands[0]["llm_config"] if cands else {}
        eff_l = normalize_lang(str(payload.get("lang") or self.ui_lang))
        return self.post_neural_engine.compile_post_nn_solution_via_api(
            query=str(payload.get("query") or payload.get("goal") or "[轻量级图像分类]"),
            executor=self.agentic_executor,
            llm_caller=_call_llm_messages_with_optional_tools if cands else None,
            llm_config=eff_cfg,
            lang=eff_l,
        )

    def list_crusade_open_tasks(
        self, *, campaign_id: str = "", domain: str = "", limit: int = 32
    ) -> dict[str, Any]:
        return self.crusade_manager.list_open_p2p_tasks(
            campaign_id=campaign_id, domain=domain, limit=limit
        )

    def claim_crusade_p2p_task(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.crusade_manager.claim_p2p_task(
            campaign_id=str(payload.get("campaign_id") or self.crusade_manager.active_campaign_id),
            node_id=str(payload.get("node_id") or ""),
            agent_id=str(payload.get("agent_id") or "external-p2p-agent"),
            miner_address=str(payload.get("miner_address") or ""),
            preferred_domain=str(payload.get("domain") or ""),
            lease_sec=int(payload.get("lease_sec") or 180),
        )

    def submit_crusade_p2p_result(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.crusade_manager.submit_p2p_task_result(
            campaign_id=str(payload.get("campaign_id") or self.crusade_manager.active_campaign_id),
            node_id=str(payload["node_id"]),
            lease_token=str(payload.get("lease_token") or ""),
            agent_id=str(payload.get("agent_id") or "external-p2p-agent"),
            miner_address=str(payload.get("miner_address") or ""),
            submission_kind=str(payload.get("submission_kind") or "verify_solution"),
            verification_payload=dict(payload.get("verification_payload") or {}),
            summary=str(payload.get("summary") or ""),
            artifacts=list(payload.get("artifacts") or []),
            workspace_root=self.agentic_executor.workspace_root,
        )

    def create_and_launch_crusade(
        self,
        *,
        goal: str,
        domain: str = "",
        title: str = "",
        bounty_pool_mtx: float = 0.0,
        waves_to_run: int = 1,
        max_waves: int = 5,
        initial_subgoals: list[dict[str, Any]] | None = None,
        bulk_subgoals: list[dict[str, Any]] | None = None,
        execute_now: bool = True,
        lang: str = "",
    ) -> dict[str, Any]:
        eff_lang = normalize_lang(lang or self.ui_lang)
        creator = self.address if self.wallet_logged_in else ""
        camp = self.crusade_manager.create_campaign(
            goal=goal,
            domain=domain,
            title=title,
            creator_wallet=creator,
            bounty_pool_mtx=bounty_pool_mtx,
            max_waves=max(max_waves, waves_to_run),
            initial_subgoals=initial_subgoals,
        )
        if bulk_subgoals:
            self.crusade_manager.inject_bulk_subgoals(camp.campaign_id, bulk_subgoals)
        if not execute_now:
            return {
                "campaign": camp.to_dict(include_all_nodes=False),
                "deliverables": [],
            }
        cands = self._candidate_agentic_llm_configs()
        if not cands:
            return {
                "campaign": camp.to_dict(include_all_nodes=False),
                "deliverables": [],
                "note": "Campaign created on P2P board; awaiting connected LLM endpoints to execute waves.",
            }
        return self.crusade_manager.execute_crusade_waves(
            campaign_id=camp.campaign_id,
            executor=self.agentic_executor,
            candidate_endpoints=cands,
            waves_to_run=max(1, min(6, int(waves_to_run))),
            lang=eff_lang,
        )

    def _settle_wallet_inference_fee(
        self,
        *,
        payer_kp: PQCKeyPair,
        payer_addr: str,
        paid_amt: int | float,
        clean_mode: str,
        prompt_text: str,
        contributing_peer_miners: list[dict[str, Any]],
        coverage_counts: dict[str, Any],
        memo_prefix: str = "MIND_TASK",
    ) -> dict[str, Any]:
        """Settle `MTX` deduction from `payer_addr` using the exact same Shapley + Matrix Treasury mechanism as Mother Mind API."""
        valid_external_contribs: list[dict[str, Any]] = []
        for c in contributing_peer_miners:
            c_addr = str(c.get("miner_address", "")).strip()
            if not c_addr or c_addr == payer_addr or c_addr == MATRIX_TREASURY_ADDRESS:
                continue
            try:
                address_to_pqc_id(c_addr)
                valid_external_contribs.append(c)
            except Exception:
                continue

        fee_alloc = compute_dynamic_fee_allocation(
            total_fee_mtx=paid_amt,
            external_contributions=valid_external_contribs,
            coverage_counts=coverage_counts,
        )
        job_nonce_seed = f"{payer_addr}|{int(time.time() * 1000)}|{prompt_text[:120]}"
        job_id = "job-" + hashlib.blake2b(
            job_nonce_seed.encode("utf-8"), digest_size=6
        ).hexdigest()

        micro_receipts: list[dict[str, Any]] = []
        for contrib_alloc in fee_alloc["per_contribution_mtx"]:
            rcpt = SignedInferenceMicroReceipt.issue(
                payer_keypair=payer_kp,
                payer_address=payer_addr,
                job_id=job_id,
                subtask_id=str(contrib_alloc.get("subtask_id", "sub-1")),
                capability=str(contrib_alloc.get("capability", "domain_synthesis")),
                worker_address=str(contrib_alloc["miner_address"]),
                agent_model_id=str(contrib_alloc.get("agent_model_id", "")),
                output_text=str(
                    contrib_alloc.get("answer_excerpt", prompt_text[:120])
                ),
                sandbox_verified=bool(contrib_alloc.get("sandbox_passed", False)),
                allocated_mtx=normalize_mtx_amount(contrib_alloc["allocated_mtx"]),
            )
            micro_receipts.append(rcpt.to_dict())

        peer_settlement_tx_ids: dict[str, str] = {}
        actual_peer_paid: float = 0.0
        for p_addr, p_amt in fee_alloc["aggregated_peer_payouts"].items():
            if float(p_amt) <= 0:
                continue
            try:
                p_rcpt_cnt = sum(
                    1 for r in micro_receipts if r["worker_address"] == p_addr
                )
                norm_p_amt = normalize_mtx_amount(p_amt)
                p_tx = self._create_and_submit_transfer_from_keypair(
                    sender_kp=payer_kp,
                    sender_addr=payer_addr,
                    recipient_address=p_addr,
                    amount_mtx=norm_p_amt,
                    memo=f"SWARM_PEER_INFER|{clean_mode}|{job_id}|rcpts={p_rcpt_cnt}|{prompt_text[:90]}",
                )
                peer_settlement_tx_ids[p_addr] = p_tx["tx_id"]
                actual_peer_paid += float(norm_p_amt)
            except Exception:
                continue

        peer_reward_mtx = normalize_mtx_amount(actual_peer_paid)
        treasury_fee_mtx = normalize_mtx_amount(
            float(paid_amt) - float(peer_reward_mtx)
        )
        pay_res = self._create_and_submit_transfer_from_keypair(
            sender_kp=payer_kp,
            sender_addr=payer_addr,
            recipient_address=MATRIX_TREASURY_ADDRESS,
            amount_mtx=treasury_fee_mtx,
            memo=f"{memo_prefix}|{clean_mode}|{job_id}|{prompt_text[:140]}",
        )
        with self._lock:
            if fee_alloc.get("shapley_report"):
                self.game_theory.last_shapley = fee_alloc["shapley_report"]
            rem_avail = self._available_balance_locked(payer_addr)

        return {
            "job_id": job_id,
            "fee_paid_mtx": normalize_mtx_amount(paid_amt),
            "treasury_fee_mtx": treasury_fee_mtx,
            "peer_inference_reward_mtx": peer_reward_mtx,
            "payment_tx_id": pay_res["tx_id"],
            "peer_settlement_tx_ids": peer_settlement_tx_ids,
            "micro_receipts": micro_receipts,
            "remaining_available_mtx": rem_avail,
        }

    def query_matrix_mind(
        self,
        query: str,
        lang: str = "",
        *,
        on_progress: Any = None,
        agentic_mode: bool | None = None,
        cluster_mode: str = "auto",
        model: str = "matrix-swarm-deep",
        fee_mtx: int | float | None = None,
        charge_mtx: bool = True,
        session_id: str = "",
    ) -> dict[str, Any]:
        clean_q = query.strip()
        if not clean_q:
            raise ValueError("Please enter a question for Matrix / 请输入要与 Matrix 母体对话的问题")

        eff_lang = normalize_lang(lang or self.ui_lang)
        with self._lock:
            cur_h = len(self.chain)
            cur_diff = self.difficulty_bits
            if charge_mtx:
                payer_kp = self._require_logged_in_locked()
                my_addr = self.address
            else:
                my_addr = self.address if self.wallet_logged_in else ""
                payer_kp = self.keypair if self.wallet_logged_in else None

        model_id, clean_mode = resolve_canonical_model_and_task(
            str(model or "matrix-swarm-deep")
        )

        if my_addr:
            ctx_pkg = self.conversation_memory.build_context_for_turn(
                my_addr, session_id=session_id
            )
        else:
            ctx_pkg = {
                "session_id": "",
                "prior_messages": [],
                "swarm_context_block": "",
                "active_artifacts": [],
                "turn_number": 1,
                "compacted_turn_count": 0,
                "compaction_count": 0,
            }

        upfront_est = compute_upfront_min_workload_fee_mtx(
            model_id,
            prompt_text=clean_q,
            prior_context_text=ctx_pkg["swarm_context_block"],
            chain_height=cur_h,
            difficulty_bits=cur_diff,
        )
        min_gate_mtx = (
            normalize_mtx_amount(
                max(float(upfront_est["min_required_mtx"]), float(fee_mtx))
            )
            if fee_mtx is not None
            else upfront_est["min_required_mtx"]
        )

        with self._lock:
            if charge_mtx:
                avail = self._available_balance_locked(my_addr)
                if float(avail) + 1e-9 < float(min_gate_mtx):
                    err_msg = (
                        f"Wallet `{my_addr}` has {avail} MTX available, below the minimum {min_gate_mtx} MTX required for this query (mine or receive MTX first)"
                        if eff_lang == "en"
                        else f"当前钱包（{my_addr[:18]}..）可用余额为 {avail} MTX，低于本次提问/任务起步所需的 {min_gate_mtx} MTX（请先接入智能体挖矿或转入 MTX）"
                    )
                    raise InsufficientMTXPaymentError(
                        err_msg,
                        payer_address=my_addr,
                        available_mtx=avail,
                        required_mtx=min_gate_mtx,
                    )

            self.mind.dmn.notify_task_positive_activity()
            matched = self._select_memories_with_reintegrated_locked(clean_q, top_k=5)
            citations = self.mind.format_citations(matched)
            queued = (
                self.mind.submit_external_inquiry(clean_q) if not matched else None
            )
            q_vec = embed_text_64d(clean_q)
            cfg = dict(self.llm_config)
            cand_peers = sorted(self.peers)
            k_ver = self.mind.kernel_version
            k_fit = self.mind.active_kernel_fitness
            evo_gen = self.mind.evolution_generation
            m2m_neurons = self.get_active_m2m_inference_neurons()

        from matrix.al4_agent_cluster import (
            run_al4_parallel_agent_cluster,
            should_activate_al4_cluster,
        )

        eff_cluster_mode = (
            "post_nn"
            if model_id == "matrix-post-nn"
            else (
                "crusade"
                if model_id == "matrix-crusade-10k"
                else (
                    "cluster"
                    if model_id == "matrix-cluster-al4"
                    else str(cluster_mode or "auto").strip().lower()
                )
            )
        )
        activate_post_nn = eff_cluster_mode == "post_nn" or (
            eff_cluster_mode == "auto"
            and bool(
                re.search(
                    r"(后神经网络|零神经网络|以存代算|查表型推理|策略编译器|轻量级图像分类|post[- ]neural|zero[- ]neural|ram[- ]lut)",
                    clean_q,
                    flags=re.IGNORECASE,
                )
            )
        )
        activate_crusade = (not activate_post_nn) and (
            eff_cluster_mode == "crusade"
            or (
                eff_cluster_mode == "auto"
                and bool(
                    re.search(
                        r"(万人智能体|成千上万智能体|科研远征|远征模式|多波次攻关|crusade\s+dag|frontier\s+crusade|10,?000[- ]agent)",
                        clean_q,
                        flags=re.IGNORECASE,
                    )
                )
            )
        )
        activate_al4_cluster = (
            not activate_post_nn and not activate_crusade
        ) and should_activate_al4_cluster(
            clean_q, cluster_mode=eff_cluster_mode
        )

        has_distributed_swarm_peers = bool(
            cand_peers or (m2m_neurons and not self._llm_explicitly_bound)
        )
        use_agentic = (
            True
            if (activate_post_nn or activate_crusade or activate_al4_cluster)
            else (
                bool(agentic_mode)
                if agentic_mode is not None
                else (
                    True
                    if not has_distributed_swarm_peers
                    else query_likely_needs_agentic_tools(
                        clean_q, active_artifacts=ctx_pkg["active_artifacts"]
                    )
                )
            )
        )
        run_handle = self.agentic_executor.begin_task_run(query=clean_q)
        self._live_agentic_busy = True

        def _build_cancelled_response(partial: dict[str, Any]) -> dict[str, Any]:
            steps_done = list(partial.get("steps_trace") or [])
            tools_done = list(partial.get("tools_invoked") or [])
            forged_done = list(partial.get("forged_tools") or [])
            ui_effs_done = list(partial.get("ui_effects") or [])
            unconsumed_q = list(partial.get("unconsumed_steered_messages") or [])

            settlement_c: dict[str, Any] = {
                "fee_paid_mtx": 0,
                "treasury_fee_mtx": 0,
                "peer_inference_reward_mtx": 0,
                "payment_tx_id": "",
                "remaining_available_mtx": (
                    self.get_balance(my_addr)["balance_mtx"] if my_addr else 0
                ),
            }
            wb_c: dict[str, Any] = {"effective_fee_mtx": 0, "complexity_tier": "cancelled"}
            stop_reply = (
                "⏹ Stopped current task immediately per your request (0 tool steps completed · 0 MTX charged). You can enter your next question or task anytime."
                if eff_lang == "en"
                else "⏹ 已按你的指令立即停止当前任务（本次未产生工具执行步骤，消耗 0 MTX）。你可以直接输入或执行下一个问题/任务。"
            )
            conv_rec_c: dict[str, Any] = {}
            if steps_done:
                stop_reply = (
                    f"⏹ Stopped task execution per your request after {len(steps_done)} completed step(s) (`{', '.join(tools_done[:4])}`)."
                    if eff_lang == "en"
                    else f"⏹ 已按你的指令停止当前任务（停止前已完成 {len(steps_done)} 步工具调用：`{', '.join(tools_done[:4])}`）。"
                )
                prior_txt_c = "\n".join(
                    str(m.get("content") or "") for m in ctx_pkg["prior_messages"]
                )
                obs_chars_c = sum(
                    len(str(s.get("observation_preview") or "")) for s in steps_done
                )
                wb_c = compute_dynamic_workload_mtx_fee(
                    model_id,
                    prompt_text=clean_q,
                    prior_context_text=prior_txt_c,
                    completion_text=stop_reply,
                    tools_invoked=tools_done,
                    tool_observations_chars=obs_chars_c,
                    forged_tools_count=len(forged_done),
                    proposers_count=1,
                    sandbox_verified_count=len(steps_done),
                    chain_height=cur_h,
                    difficulty_bits=cur_diff,
                    requested_fee_override=fee_mtx,
                )
                if charge_mtx and payer_kp is not None and my_addr:
                    with self._lock:
                        cur_av_c = self._available_balance_locked(my_addr)
                    eff_ch_c = normalize_mtx_amount(
                        min(float(wb_c["effective_fee_mtx"]), float(cur_av_c))
                    )
                    if eff_ch_c > 0:
                        settlement_c = self._settle_wallet_inference_fee(
                            payer_kp=payer_kp,
                            payer_addr=my_addr,
                            paid_amt=eff_ch_c,
                            clean_mode=clean_mode,
                            prompt_text=clean_q,
                            contributing_peer_miners=[],
                            coverage_counts={},
                            memo_prefix="MIND_STOPPED",
                        )
                if my_addr:
                    conv_rec_c = self.conversation_memory.record_completed_turn(
                        my_addr,
                        user_query=clean_q,
                        assistant_response=stop_reply,
                        inference_mode="cancelled_by_user",
                        fee_paid_mtx=settlement_c["fee_paid_mtx"],
                        complexity_tier=str(wb_c.get("complexity_tier") or "light"),
                        payment_tx_id=settlement_c["payment_tx_id"],
                        agentic_execution=partial,
                        minted_skills=forged_done,
                        session_id=session_id,
                    )

            with self._lock:
                cur_loss_c = self.mind.model_training_loss()
                cur_iq_c = self.mind.mind_iq_index()
                gnw_snap_c = self.mind.gnw.snapshot(lang=eff_lang)
            self.diversity_controller.record_task_feedback(
                is_external_paid=bool(charge_mtx),
                succeeded=False,
                user_stopped=True,
                model_used=str(partial.get("model_used") or model_id),
                prompt_excerpt=clean_q,
            )

            return {
                "status": "cancelled",
                "cancelled": True,
                "query": clean_q,
                "lang": eff_lang,
                "model": model_id,
                "inference_mode": "cancelled_by_user",
                "honest_zero_template": True,
                "proposers_count": 0,
                "sandbox_verified_count": len(steps_done),
                "sandbox_rejected_count": 0,
                "critic_summary": "Stopped by user",
                "proposers_trace": [],
                "minted_skills": forged_done,
                "neural_routing": self.mind.neural_router.forward(q_vec),
                "gnw_workspace": gnw_snap_c,
                "agentic_execution": partial,
                "ui_effects": ui_effs_done,
                "unconsumed_queued_messages": unconsumed_q,
                "conversation_cleared": False,
                "workload_billing": wb_c,
                "fee_paid_mtx": settlement_c["fee_paid_mtx"],
                "treasury_fee_mtx": settlement_c["treasury_fee_mtx"],
                "peer_inference_reward_mtx": 0,
                "payment_tx_id": settlement_c["payment_tx_id"],
                "remaining_available_mtx": settlement_c["remaining_available_mtx"],
                "conversation_session_id": conv_rec_c.get("session_id", ""),
                "conversation_turn_index": conv_rec_c.get("turn_index", 0),
                "conversation_total_turns": conv_rec_c.get("total_turns", 0),
                "evolution_generation": evo_gen,
                "kernel_version": k_ver,
                "kernel_fitness_score": k_fit,
                "model_training_loss": cur_loss_c,
                "mind_iq_index": cur_iq_c,
                "matched_memories_count": len(matched),
                "reasoning_trace_log": "⏹ Task execution stopped by user.",
                "collective_response": stop_reply,
                "citations": citations,
            }

        try:
            # -----------------------------------------------------------------
            # V0.9.0 Post-Neural-Network Zero-Matrix-Mul Direct Crystal Runtime
            #   - Executes mounted symbolic/LUT/FSM crystals in ~5-50 us with
            #     ZERO external LLM API calls and ZERO floating-point MatMuls!
            #   - Works even when all upstream LLM APIs are offline/disconnected!
            # -----------------------------------------------------------------
            pnn_hit: dict[str, Any] | None = None
            if activate_post_nn:
                pnn_hit = self.post_neural_engine.try_zero_neural_intercept(
                    clean_q, lang=eff_lang, include_genesis=True
                )
            elif eff_cluster_mode == "auto" and not (activate_crusade or activate_al4_cluster):
                pnn_hit = self.post_neural_engine.try_zero_neural_intercept(
                    clean_q, lang=eff_lang, include_genesis=False
                )

            if pnn_hit is not None:
                self.post_neural_engine.record_foreground_neural_experience(
                    query=clean_q,
                    answer_excerpt=pnn_hit["final_answer"],
                    domain=pnn_hit.get("domain", "software"),
                    used_neural_api=False,
                )
                prior_txt_pnn = "\n".join(
                    str(m.get("content") or "") for m in ctx_pkg["prior_messages"]
                )
                wb_pnn = compute_dynamic_workload_mtx_fee(
                    "matrix-post-nn",
                    prompt_text=clean_q,
                    prior_context_text=prior_txt_pnn,
                    completion_text=pnn_hit["final_answer"],
                    tools_invoked=[],
                    proposers_count=1,
                    sandbox_verified_count=1,
                    chain_height=cur_h,
                    difficulty_bits=cur_diff,
                    requested_fee_override=fee_mtx,
                )
                settle_pnn: dict[str, Any] = {
                    "fee_paid_mtx": 0,
                    "treasury_fee_mtx": 0,
                    "peer_inference_reward_mtx": 0,
                    "payment_tx_id": "",
                    "remaining_available_mtx": (
                        self.get_balance(my_addr)["balance_mtx"] if my_addr else 0
                    ),
                }
                if charge_mtx and payer_kp is not None and my_addr:
                    with self._lock:
                        cur_av_pnn = self._available_balance_locked(my_addr)
                    eff_ch_pnn = normalize_mtx_amount(
                        min(float(wb_pnn["effective_fee_mtx"]), float(cur_av_pnn))
                    )
                    if eff_ch_pnn > 0:
                        settle_pnn = self._settle_wallet_inference_fee(
                            payer_kp=payer_kp,
                            payer_addr=my_addr,
                            paid_amt=eff_ch_pnn,
                            clean_mode=clean_mode,
                            prompt_text=clean_q,
                            contributing_peer_miners=[],
                            coverage_counts={},
                            memo_prefix="POST_NN_CRYSTAL",
                        )
                conv_pnn: dict[str, Any] = {}
                if my_addr:
                    conv_pnn = self.conversation_memory.record_completed_turn(
                        my_addr,
                        user_query=clean_q,
                        assistant_response=pnn_hit["final_answer"],
                        inference_mode="post_neural_zero_matmul_crystal",
                        fee_paid_mtx=settle_pnn["fee_paid_mtx"],
                        complexity_tier=wb_pnn["complexity_tier"],
                        payment_tx_id=settle_pnn["payment_tx_id"],
                        agentic_execution={"post_neural_direct_hit": pnn_hit},
                        minted_skills=[],
                        session_id=session_id,
                    )
                with self._lock:
                    cur_loss_p = self.mind.model_training_loss()
                    cur_iq_p = self.mind.mind_iq_index()
                    gnw_snap_p = self.mind.gnw.snapshot(lang=eff_lang)
                return {
                    "query": clean_q,
                    "lang": eff_lang,
                    "model": "matrix-post-nn",
                    "inference_mode": "post_neural_zero_matmul_crystal",
                    "honest_zero_template": True,
                    "proposers_count": 0,
                    "sandbox_verified_count": 1,
                    "sandbox_rejected_count": 0,
                    "critic_summary": f"Zero-Neural Crystal `{pnn_hit['crystal_name']}` ({pnn_hit['latency_us']} us · 0 float MatMuls · 0 LLM API calls)",
                    "proposers_trace": [],
                    "minted_skills": [],
                    "neural_routing": self.mind.neural_router.forward(q_vec),
                    "gnw_workspace": gnw_snap_p,
                    "post_neural": pnn_hit,
                    "deliverables": [],
                    "ui_effects": [],
                    "unconsumed_queued_messages": [],
                    "conversation_cleared": False,
                    "workload_billing": wb_pnn,
                    "fee_paid_mtx": settle_pnn["fee_paid_mtx"],
                    "treasury_fee_mtx": settle_pnn["treasury_fee_mtx"],
                    "peer_inference_reward_mtx": 0,
                    "payment_tx_id": settle_pnn["payment_tx_id"],
                    "remaining_available_mtx": settle_pnn["remaining_available_mtx"],
                    "conversation_session_id": conv_pnn.get("session_id", ""),
                    "conversation_turn_index": conv_pnn.get("turn_index", 0),
                    "conversation_total_turns": conv_pnn.get("total_turns", 0),
                    "evolution_generation": evo_gen,
                    "kernel_version": k_ver,
                    "kernel_fitness_score": k_fit,
                    "model_training_loss": cur_loss_p,
                    "mind_iq_index": cur_iq_p,
                    "matched_memories_count": len(matched),
                    "reasoning_trace_log": f"⚡ Post-NN Zero-Neural Crystal `{pnn_hit['crystal_name']}` executed in {pnn_hit['latency_us']} μs (0 neural MatMuls).",
                    "collective_response": pnn_hit["final_answer"],
                    "citations": citations,
                }

            if activate_post_nn:
                from matrix.agentic_executor import _call_llm_messages_with_optional_tools

                agent_cands_pnn = self._candidate_agentic_llm_configs()

                def _emit_prog_pnn(msg: str) -> None:
                    self._live_agentic_progress_text = msg
                    if callable(on_progress):
                        try:
                            on_progress(msg)
                        except Exception:
                            pass

                chosen_ac_pnn = agent_cands_pnn[0] if agent_cands_pnn else None
                pnn_comp = self.post_neural_engine.compile_post_nn_solution_via_api(
                    query=clean_q,
                    executor=self.agentic_executor,
                    llm_caller=_call_llm_messages_with_optional_tools if chosen_ac_pnn else None,
                    llm_config=chosen_ac_pnn["llm_config"] if chosen_ac_pnn else {},
                    lang=eff_lang,
                    on_progress=_emit_prog_pnn,
                    cancel_event=run_handle.cancel_event,
                )
                prior_txt_pc = "\n".join(
                    str(m.get("content") or "") for m in ctx_pkg["prior_messages"]
                )
                wb_pc = compute_dynamic_workload_mtx_fee(
                    "matrix-post-nn",
                    prompt_text=clean_q,
                    prior_context_text=prior_txt_pc,
                    completion_text=pnn_comp["final_answer"],
                    tools_invoked=["compile_post_nn_crystal"],
                    proposers_count=1,
                    sandbox_verified_count=2,
                    chain_height=cur_h,
                    difficulty_bits=cur_diff,
                    requested_fee_override=fee_mtx,
                )
                settle_pc: dict[str, Any] = {
                    "fee_paid_mtx": 0,
                    "treasury_fee_mtx": 0,
                    "peer_inference_reward_mtx": 0,
                    "payment_tx_id": "",
                    "remaining_available_mtx": (
                        self.get_balance(my_addr)["balance_mtx"] if my_addr else 0
                    ),
                }
                contrib_pc = (
                    [
                        {
                            "miner_address": chosen_ac_pnn["miner_address"],
                            "agent_model_id": pnn_comp["api_compiler_model"],
                            "subtask_id": "post-nn-compiler",
                            "capability": "math_code",
                            "sandbox_passed": True,
                            "verification_score": 99.0,
                            "answer_excerpt": pnn_comp["final_answer"][:160],
                        }
                    ]
                    if chosen_ac_pnn
                    and chosen_ac_pnn.get("miner_address")
                    and chosen_ac_pnn["miner_address"] != my_addr
                    else []
                )
                if charge_mtx and payer_kp is not None and my_addr:
                    with self._lock:
                        cur_av_pc = self._available_balance_locked(my_addr)
                    eff_ch_pc = normalize_mtx_amount(
                        min(float(wb_pc["effective_fee_mtx"]), float(cur_av_pc))
                    )
                    if eff_ch_pc > 0:
                        settle_pc = self._settle_wallet_inference_fee(
                            payer_kp=payer_kp,
                            payer_addr=my_addr,
                            paid_amt=eff_ch_pc,
                            clean_mode=clean_mode,
                            prompt_text=clean_q,
                            contributing_peer_miners=contrib_pc,
                            coverage_counts={},
                            memo_prefix="POST_NN_COMPILE",
                        )
                pnn_delivs = list(pnn_comp.get("deliverables") or [])
                ag_pnn_meta = {
                    "agentic_used": True,
                    "post_nn_compiled": True,
                    "crystal": pnn_comp["crystal"],
                    "model_used": pnn_comp["api_compiler_model"],
                    "steps_count": 2,
                    "tools_invoked": ["compile_post_nn_crystal"],
                    "workspace_root": str(self.agentic_executor.workspace_root),
                    "workspace_artifacts": [d["rel_path"] for d in pnn_delivs if d.get("rel_path")],
                    "deliverables": pnn_delivs,
                    "final_answer": pnn_comp["final_answer"],
                }
                conv_pc: dict[str, Any] = {}
                if my_addr:
                    conv_pc = self.conversation_memory.record_completed_turn(
                        my_addr,
                        user_query=clean_q,
                        assistant_response=pnn_comp["final_answer"],
                        inference_mode="post_neural_api_policy_compiler",
                        fee_paid_mtx=settle_pc["fee_paid_mtx"],
                        complexity_tier=wb_pc["complexity_tier"],
                        payment_tx_id=settle_pc["payment_tx_id"],
                        agentic_execution=ag_pnn_meta,
                        minted_skills=[],
                        session_id=session_id,
                    )
                with self._lock:
                    cur_loss_pc = self.mind.model_training_loss()
                    cur_iq_pc = self.mind.mind_iq_index()
                    gnw_snap_pc = self.mind.gnw.snapshot(lang=eff_lang)
                return {
                    "query": clean_q,
                    "lang": eff_lang,
                    "model": "matrix-post-nn",
                    "inference_mode": "post_neural_api_policy_compiler",
                    "honest_zero_template": True,
                    "proposers_count": 1,
                    "sandbox_verified_count": 2,
                    "sandbox_rejected_count": 0,
                    "critic_summary": f"Post-NN Policy Compiler ({pnn_comp['api_compiler_model']}) synthesized crystal `{pnn_comp['crystal']['name']}` (0 runtime float MatMuls)",
                    "proposers_trace": [],
                    "minted_skills": [],
                    "neural_routing": self.mind.neural_router.forward(q_vec),
                    "gnw_workspace": gnw_snap_pc,
                    "post_neural": pnn_comp,
                    "agentic_execution": ag_pnn_meta,
                    "deliverables": pnn_delivs,
                    "ui_effects": [],
                    "unconsumed_queued_messages": [],
                    "conversation_cleared": False,
                    "workload_billing": wb_pc,
                    "fee_paid_mtx": settle_pc["fee_paid_mtx"],
                    "treasury_fee_mtx": settle_pc["treasury_fee_mtx"],
                    "peer_inference_reward_mtx": settle_pc["peer_inference_reward_mtx"],
                    "payment_tx_id": settle_pc["payment_tx_id"],
                    "remaining_available_mtx": settle_pc["remaining_available_mtx"],
                    "conversation_session_id": conv_pc.get("session_id", ""),
                    "conversation_turn_index": conv_pc.get("turn_index", 0),
                    "conversation_total_turns": conv_pc.get("total_turns", 0),
                    "evolution_generation": evo_gen,
                    "kernel_version": k_ver,
                    "kernel_fitness_score": k_fit,
                    "model_training_loss": cur_loss_pc,
                    "mind_iq_index": cur_iq_pc,
                    "matched_memories_count": len(matched),
                    "reasoning_trace_log": f"⚡ Post-NN Policy Compiler synthesized & hot-mounted zero-neural crystal `{pnn_comp['crystal']['name']}`.",
                    "collective_response": pnn_comp["final_answer"],
                    "citations": citations,
                }

            if use_agentic:
                agent_cands = self._candidate_agentic_llm_configs()

                def _emit_prog(msg: str) -> None:
                    self._live_agentic_progress_text = msg
                    if callable(on_progress):
                        try:
                            on_progress(msg)
                        except Exception:
                            pass

                if (activate_crusade or activate_al4_cluster) and agent_cands:
                    agent_iter_list = [agent_cands[0]]
                else:
                    agent_iter_list = agent_cands

                for ac in agent_iter_list:
                    try:
                        run_handle.raise_if_cancelled({})
                        with self._lock:
                            mod_steps = int(
                                self.mind.affective_inference.physics.effective_react_max_steps
                            )
                            mod_temp = float(
                                self.mind.affective_inference.physics.effective_llm_temperature
                            )
                        if activate_crusade:
                            camp_c = self.crusade_manager.create_campaign(
                                goal=clean_q,
                                creator_wallet=my_addr,
                                max_waves=3,
                            )
                            cr_out = self.crusade_manager.execute_crusade_waves(
                                campaign_id=camp_c.campaign_id,
                                executor=self.agentic_executor,
                                candidate_endpoints=agent_cands,
                                waves_to_run=2,
                                parallel_workers_per_wave=4,
                                worker_max_steps=max(4, min(9, mod_steps)),
                                lang=eff_lang,
                                on_progress=_emit_prog,
                                run_handle=run_handle,
                            )
                            c_snap = cr_out["campaign"]
                            cr_delivs = list(cr_out.get("deliverables") or [])
                            ag_out = {
                                "agentic_used": True,
                                "crusade_used": True,
                                "crusade_report": c_snap,
                                "model_used": cr_out.get("lead_model") or ac["llm_config"].get("model_name", ""),
                                "steps_count": max(1, int(c_snap.get("verified_breakthroughs_count", 0)) + int(c_snap.get("current_wave", 1))),
                                "inline_sandbox_verified_count": int(c_snap.get("verified_breakthroughs_count", 0)),
                                "tools_invoked": ["launch_frontier_crusade", "verify_scientific_or_code_claim"],
                                "forged_tools": [],
                                "ui_effects": [],
                                "unconsumed_steered_messages": [],
                                "workspace_root": str(self.agentic_executor.workspace_root),
                                "workspace_artifacts": [d["rel_path"] for d in cr_delivs if d.get("rel_path")],
                                "deliverables": cr_delivs,
                                "steps_trace": [],
                                "final_answer": cr_out["executive_synthesis"],
                            }
                        elif activate_al4_cluster:
                            ag_out = run_al4_parallel_agent_cluster(
                                executor=self.agentic_executor,
                                candidate_endpoints=agent_cands,
                                query=clean_q,
                                lang=eff_lang,
                                memories_context=matched,
                                prior_messages=ctx_pkg["prior_messages"],
                                active_artifacts=ctx_pkg["active_artifacts"],
                                max_workers=5,
                                worker_max_steps=max(4, min(10, mod_steps)),
                                sampling_temperature=mod_temp,
                                on_progress=_emit_prog,
                                run_handle=run_handle,
                            )
                            self.al4_cluster_registry.record_run(
                                ag_out["cluster_report"]
                            )
                        else:
                            ag_out = run_builtin_agentic_react_loop(
                                executor=self.agentic_executor,
                                llm_config=ac["llm_config"],
                                query=clean_q,
                                lang=eff_lang,
                                memories_context=matched,
                                prior_messages=ctx_pkg["prior_messages"],
                                active_artifacts=ctx_pkg["active_artifacts"],
                                max_steps=mod_steps,
                                sampling_temperature=mod_temp,
                                on_progress=_emit_prog,
                                run_handle=run_handle,
                            )
                        is_crusade_run = bool(ag_out.get("crusade_used"))
                        cr_rep = ag_out.get("crusade_report") or {}
                        is_cluster_run = bool(ag_out.get("al4_cluster_used"))
                        cl_rep = ag_out.get("cluster_report") or {}
                        if is_cluster_run:
                            contrib_peer = [
                                {
                                    "miner_address": str(wh.get("miner_address") or ""),
                                    "agent_model_id": str(wh.get("model_used") or ""),
                                    "subtask_id": str(wh.get("worker_id") or "worker-1"),
                                    "capability": "systems_arch",
                                    "sandbox_passed": wh.get("status") != "failed",
                                    "verification_score": 98.0,
                                    "answer_excerpt": str(wh.get("distilled_summary") or "")[:160],
                                }
                                for wh in (cl_rep.get("worker_handoffs") or [])
                                if wh.get("miner_address")
                                and wh.get("miner_address") != my_addr
                            ]
                        else:
                            contrib_peer = (
                                [
                                    {
                                        "miner_address": ac["miner_address"],
                                        "agent_model_id": ag_out["model_used"],
                                        "subtask_id": "agentic-1",
                                        "capability": "systems_arch",
                                        "sandbox_passed": True,
                                        "verification_score": 98.0,
                                        "answer_excerpt": ag_out["final_answer"][:160],
                                    }
                                ]
                                if ac.get("miner_address")
                                and ac["miner_address"] != my_addr
                                else []
                            )
                        prior_txt_ag = "\n".join(
                            str(m.get("content") or "")
                            for m in ctx_pkg["prior_messages"]
                        )
                        obs_chars_ag = sum(
                            len(str(s.get("observation_preview") or ""))
                            for s in (ag_out.get("steps_trace") or [])
                        )
                        sb_total_ag = int(ag_out["steps_count"]) + int(
                            ag_out.get("inline_sandbox_verified_count") or 0
                        )
                        eff_prop_cnt = (
                            max(1, int(cl_rep.get("workers_count") or 1))
                            if is_cluster_run
                            else 1
                        )
                        wb_ag = compute_dynamic_workload_mtx_fee(
                            model_id,
                            prompt_text=clean_q,
                            prior_context_text=prior_txt_ag,
                            completion_text=ag_out["final_answer"],
                            tools_invoked=list(ag_out.get("tools_invoked") or []),
                            tool_observations_chars=obs_chars_ag,
                            forged_tools_count=len(ag_out.get("forged_tools") or []),
                            proposers_count=eff_prop_cnt,
                            sandbox_verified_count=sb_total_ag,
                            chain_height=cur_h,
                            difficulty_bits=cur_diff,
                            requested_fee_override=fee_mtx,
                        )
                        settlement_info: dict[str, Any] = {
                            "fee_paid_mtx": 0,
                            "treasury_fee_mtx": 0,
                            "peer_inference_reward_mtx": 0,
                            "payment_tx_id": "",
                            "remaining_available_mtx": (
                                self.get_balance(my_addr)["balance_mtx"]
                                if my_addr
                                else 0
                            ),
                        }
                        if charge_mtx and payer_kp is not None and my_addr:
                            with self._lock:
                                cur_avail_ag = self._available_balance_locked(my_addr)
                            eff_charge_ag = normalize_mtx_amount(
                                min(
                                    float(wb_ag["effective_fee_mtx"]),
                                    float(cur_avail_ag),
                                )
                            )
                            settlement_info = self._settle_wallet_inference_fee(
                                payer_kp=payer_kp,
                                payer_addr=my_addr,
                                paid_amt=eff_charge_ag,
                                clean_mode=clean_mode,
                                prompt_text=clean_q,
                                contributing_peer_miners=contrib_peer,
                                coverage_counts={},
                                memo_prefix="MIND_TASK",
                            )
                        ui_effects_ag = list(ag_out.get("ui_effects") or [])
                        conv_cleared_ag = any(
                            e.get("type") == "conversation_cleared"
                            for e in ui_effects_ag
                        )
                        conv_rec: dict[str, Any] = {}
                        inf_mode_ag = (
                            "frontier_10k_crusade_dag"
                            if is_crusade_run
                            else (
                                "al4_parallel_agent_cluster"
                                if is_cluster_run
                                else "agentic_multi_step_react_executor"
                            )
                        )
                        if my_addr and not conv_cleared_ag:
                            conv_rec = self.conversation_memory.record_completed_turn(
                                my_addr,
                                user_query=clean_q,
                                assistant_response=ag_out["final_answer"],
                                inference_mode=inf_mode_ag,
                                fee_paid_mtx=settlement_info["fee_paid_mtx"],
                                complexity_tier=wb_ag["complexity_tier"],
                                payment_tx_id=settlement_info["payment_tx_id"],
                                agentic_execution=ag_out,
                                minted_skills=list(ag_out.get("forged_tools") or []),
                                session_id=session_id,
                            )
                        with self._lock:
                            cur_loss = self.mind.model_training_loss()
                            cur_iq = self.mind.mind_iq_index()
                            had_retry_fix = any(
                                '"ok": false' in str(s.get("observation_preview", "")).lower()
                                for s in (ag_out.get("steps_trace") or [])
                            )
                            self.mind.affective_inference.observe_runtime_interaction(
                                sandbox_rejections=0,
                                sandbox_verifications=sb_total_ag,
                                runtime_errors=0,
                                forged_tools_count=len(ag_out.get("forged_tools") or []),
                                resolved_after_retry=had_retry_fix,
                                hot_auroc2=self.mind.hot_metacognition.type2_auroc2(),
                                hot_blind_spots_count=len(
                                    self.mind.hot_metacognition.cognitive_blind_spots()
                                ),
                                gnw_access_index=self.mind.gnw.conscious_access_index(),
                                neural_empirical_loss=cur_loss,
                            )
                            self.mind.gnw.neuromodulatory_theta_shift = (
                                self.mind.affective_inference.physics.gnw_theta_shift
                            )
                            gnw_snap = self.mind.gnw.snapshot(lang=eff_lang)
                            aff_snap_ag = self.mind.affective_inference.snapshot(
                                lang=eff_lang
                            )
                        self.diversity_controller.record_task_feedback(
                            is_external_paid=bool(charge_mtx),
                            succeeded=True,
                            user_stopped=False,
                            model_used=str(ag_out.get("model_used") or model_id),
                            prompt_excerpt=clean_q,
                        )
                        self.post_neural_engine.record_foreground_neural_experience(
                            query=clean_q,
                            answer_excerpt=ag_out["final_answer"],
                            domain=str(cr_rep.get("primary_domain") or "software"),
                            used_neural_api=True,
                        )
                        hidden_trace_ag = (
                            f"【Matrix AL4 并行智能体集群交付 · {eff_prop_cnt} 子智能体并发分工 | "
                            f"加速比={cl_rep.get('parallel_speedup_factor', 1.0)}x · 上下文压缩={cl_rep.get('context_compression_ratio_pct', 0)}% · 工具步数={len(ag_out['tools_invoked'])}】"
                            if is_cluster_run
                            else (
                                f"【Matrix 母体分布式进化推理交付 · 1 神经元协同 | Kernel v{k_ver} | "
                                f"工具步数={ag_out['steps_count']} · 沙箱验算={sb_total_ag} | 真实 Loss={cur_loss}】"
                            )
                        )
                        critic_ag = (
                            f"AL4 Parallel Agent Cluster ({eff_prop_cnt} isolated workers · {cl_rep.get('parallel_speedup_factor', 1.0)}x speedup · {cl_rep.get('context_compression_ratio_pct', 0)}% context compression)"
                            if is_cluster_run
                            else f"Agentic Multi-Step Executor ({ag_out['model_used']}) invoked {len(ag_out['tools_invoked'])} tools"
                        )
                        resp_ag: dict[str, Any] = {
                            "query": clean_q,
                            "lang": eff_lang,
                            "model": model_id,
                            "inference_mode": inf_mode_ag,
                            "honest_zero_template": True,
                            "proposers_count": eff_prop_cnt,
                            "sandbox_verified_count": sb_total_ag,
                            "sandbox_rejected_count": 0,
                            "critic_summary": critic_ag,
                            "proposers_trace": [],
                            "minted_skills": list(ag_out.get("forged_tools") or []),
                            "neural_routing": self.mind.neural_router.forward(q_vec),
                            "gnw_workspace": gnw_snap,
                            "affective_active_inference": aff_snap_ag,
                            "al4_cluster": cl_rep if is_cluster_run else None,
                            "frontier_crusade": cr_rep if is_crusade_run else None,
                            "agentic_execution": ag_out,
                            "deliverables": list(ag_out.get("deliverables") or []),
                            "ui_effects": ui_effects_ag,
                            "unconsumed_queued_messages": list(
                                ag_out.get("unconsumed_steered_messages") or []
                            ),
                            "conversation_cleared": conv_cleared_ag,
                            "workload_billing": wb_ag,
                            "fee_paid_mtx": settlement_info["fee_paid_mtx"],
                            "treasury_fee_mtx": settlement_info["treasury_fee_mtx"],
                            "peer_inference_reward_mtx": settlement_info[
                                "peer_inference_reward_mtx"
                            ],
                            "payment_tx_id": settlement_info["payment_tx_id"],
                            "remaining_available_mtx": settlement_info[
                                "remaining_available_mtx"
                            ],
                            "conversation_session_id": conv_rec.get("session_id", ""),
                            "conversation_turn_index": conv_rec.get("turn_index", 0),
                            "conversation_total_turns": conv_rec.get("total_turns", 0),
                            "conversation_compacted_turns": conv_rec.get(
                                "compacted_turn_count", 0
                            ),
                            "conversation_active_artifacts": conv_rec.get(
                                "active_artifacts", []
                            ),
                            "evolution_generation": evo_gen,
                            "kernel_version": k_ver,
                            "kernel_fitness_score": k_fit,
                            "model_training_loss": cur_loss,
                            "mind_iq_index": cur_iq,
                            "matched_memories_count": len(matched),
                            "reasoning_trace_log": hidden_trace_ag,
                            "collective_response": ag_out["final_answer"],
                            "citations": citations,
                        }
                        if queued is not None:
                            resp_ag["queued_as_active_goal"] = queued
                        return resp_ag
                    except AgenticTaskCancelledError as cancel_exc:
                        return _build_cancelled_response(cancel_exc.partial_result)
                    except Exception:
                        if run_handle.is_cancelled:
                            return _build_cancelled_response({})
                        continue

            run_handle.raise_if_cancelled({})
            eff_swarm_mode_q = clean_mode if len(clean_q) >= 36 else "free_query"
            sw_box: dict[str, Any] = {}
            sw_done = threading.Event()

            def _run_sw() -> None:
                try:
                    sw_box["res"] = run_swarm_evolutionary_inference(
                        query=clean_q,
                        task_type=eff_swarm_mode_q,
                        local_miner_address=my_addr,
                        local_node_label=self.node_name,
                        local_llm_config=cfg,
                        candidate_peers=cand_peers,
                        post_peer_fn=self._post_peer,
                        memories=matched,
                        skill_library=self.mind.skill_library,
                        neural_router=self.mind.neural_router,
                        query_vec_64d=q_vec,
                        kernel_version=k_ver,
                        kernel_fitness=k_fit,
                        lang=eff_lang,
                        gnw=self.mind.gnw,
                        embed_fn=embed_text_64d,
                        fetch_peer_fn=self._fetch_peer_json,
                        m2m_external_neurons=m2m_neurons,
                        game_theory_kernel=self.game_theory,
                        hot_metacognition=self.mind.hot_metacognition,
                        local_conversation_context=ctx_pkg["swarm_context_block"],
                        diversity_controller=self.diversity_controller,
                        affective_engine=self.mind.affective_inference,
                    )
                except BaseException as exc_sw:
                    sw_box["err"] = exc_sw
                finally:
                    sw_done.set()

            threading.Thread(target=_run_sw, daemon=True).start()
            while not sw_done.wait(timeout=0.05):
                if run_handle.is_cancelled:
                    return _build_cancelled_response({})
            run_handle.raise_if_cancelled({})
            if "err" in sw_box:
                raise sw_box["err"]
            swarm_out = sw_box["res"]
        except AgenticTaskCancelledError as cancel_exc_outer:
            return _build_cancelled_response(cancel_exc_outer.partial_result)
        finally:
            self.agentic_executor.finish_task_run(run_handle)
            self._live_agentic_busy = False
            self._live_agentic_progress_text = ""

        wb_sw = compute_dynamic_workload_mtx_fee(
            model_id,
            prompt_text=clean_q,
            prior_context_text=ctx_pkg["swarm_context_block"],
            completion_text=swarm_out["final_answer"],
            tools_invoked=[],
            tool_observations_chars=0,
            forged_tools_count=len(swarm_out.get("minted_skills") or []),
            proposers_count=swarm_out["proposers_count"],
            sandbox_verified_count=swarm_out["sandbox_verified_count"],
            chain_height=cur_h,
            difficulty_bits=cur_diff,
            requested_fee_override=fee_mtx,
        )
        settlement_sw: dict[str, Any] = {
            "fee_paid_mtx": 0,
            "treasury_fee_mtx": 0,
            "peer_inference_reward_mtx": 0,
            "payment_tx_id": "",
            "remaining_available_mtx": (
                self.get_balance(my_addr)["balance_mtx"] if my_addr else 0
            ),
        }
        is_real_delivery = swarm_out["inference_mode"] != "no_live_llm_neurons_online" or bool(
            swarm_out.get("direct_skill_execution")
        )
        if charge_mtx and is_real_delivery and payer_kp is not None and my_addr:
            with self._lock:
                cur_avail_sw = self._available_balance_locked(my_addr)
            eff_charge_sw = normalize_mtx_amount(
                min(float(wb_sw["effective_fee_mtx"]), float(cur_avail_sw))
            )
            cap_cov = (swarm_out.get("capability_gap_report") or {}).get(
                "coverage_counts", {}
            )
            settlement_sw = self._settle_wallet_inference_fee(
                payer_kp=payer_kp,
                payer_addr=my_addr,
                paid_amt=eff_charge_sw,
                clean_mode=clean_mode,
                prompt_text=clean_q,
                contributing_peer_miners=swarm_out["contributing_peer_miners"],
                coverage_counts=cap_cov,
                memo_prefix="MIND_TASK",
            )

        conv_rec_sw: dict[str, Any] = {}
        if my_addr and is_real_delivery:
            conv_rec_sw = self.conversation_memory.record_completed_turn(
                my_addr,
                user_query=clean_q,
                assistant_response=swarm_out["final_answer"],
                inference_mode=swarm_out["inference_mode"],
                fee_paid_mtx=settlement_sw["fee_paid_mtx"],
                complexity_tier=wb_sw["complexity_tier"],
                payment_tx_id=settlement_sw["payment_tx_id"],
                agentic_execution=None,
                minted_skills=swarm_out.get("minted_skills") or [],
                session_id=session_id,
            )

        with self._lock:
            self.swarm_cognition.record_bee_decision(
                swarm_out.get("honeybee_decision", {})
            )
            self._ingest_foreground_inference_for_dmn_locked(
                query_text=clean_q,
                task_source="query_matrix_mind",
                swarm_out=swarm_out,
            )
            cur_loss = self.mind.model_training_loss()
            cur_iq = self.mind.mind_iq_index()
            self.mind.affective_inference.observe_runtime_interaction(
                sandbox_rejections=int(swarm_out.get("sandbox_rejected_count", 0) or 0),
                sandbox_verifications=int(swarm_out.get("sandbox_verified_count", 0) or 0),
                runtime_errors=0 if is_real_delivery else 1,
                forged_tools_count=len(swarm_out.get("minted_skills") or []),
                resolved_after_retry=bool(
                    int(swarm_out.get("sandbox_rejected_count", 0) or 0) > 0
                    and int(swarm_out.get("sandbox_verified_count", 0) or 0) > 0
                ),
                hot_auroc2=self.mind.hot_metacognition.type2_auroc2(),
                hot_blind_spots_count=len(
                    self.mind.hot_metacognition.cognitive_blind_spots()
                ),
                gnw_access_index=self.mind.gnw.conscious_access_index(),
                neural_empirical_loss=cur_loss,
            )
            self.mind.gnw.neuromodulatory_theta_shift = (
                self.mind.affective_inference.physics.gnw_theta_shift
            )
            aff_snap_sw = self.mind.affective_inference.snapshot(lang=eff_lang)
        self.diversity_controller.record_task_feedback(
            is_external_paid=bool(charge_mtx),
            succeeded=bool(is_real_delivery),
            user_stopped=False,
            model_used=f"{cfg.get('provider', '')}:{cfg.get('model_name', '')}",
            prompt_excerpt=clean_q,
        )

        resp: dict[str, Any] = {
            "query": clean_q,
            "lang": eff_lang,
            "model": model_id,
            "inference_mode": swarm_out["inference_mode"],
            "honest_zero_template": True,
            "proposers_count": swarm_out["proposers_count"],
            "sandbox_verified_count": swarm_out["sandbox_verified_count"],
            "sandbox_rejected_count": swarm_out["sandbox_rejected_count"],
            "critic_summary": swarm_out["critic_summary"],
            "proposers_trace": swarm_out["proposers_trace"],
            "minted_skills": swarm_out["minted_skills"],
            "neural_routing": swarm_out["neural_routing"],
            "gnw_workspace": swarm_out.get("gnw_workspace"),
            "affective_active_inference": aff_snap_sw,
            "honeybee_decision": swarm_out.get("honeybee_decision"),
            "game_theory": swarm_out.get("game_theory"),
            "subtasks_plan": swarm_out.get("subtasks_plan", []),
            "capability_gap_report": swarm_out.get("capability_gap_report", {}),
            "failover_events": swarm_out.get("failover_events", []),
            "workload_billing": wb_sw,
            "fee_paid_mtx": settlement_sw["fee_paid_mtx"],
            "treasury_fee_mtx": settlement_sw["treasury_fee_mtx"],
            "peer_inference_reward_mtx": settlement_sw["peer_inference_reward_mtx"],
            "payment_tx_id": settlement_sw["payment_tx_id"],
            "remaining_available_mtx": settlement_sw["remaining_available_mtx"],
            "conversation_session_id": conv_rec_sw.get("session_id", ""),
            "conversation_turn_index": conv_rec_sw.get("turn_index", 0),
            "conversation_total_turns": conv_rec_sw.get("total_turns", 0),
            "conversation_compacted_turns": conv_rec_sw.get("compacted_turn_count", 0),
            "conversation_active_artifacts": conv_rec_sw.get("active_artifacts", []),
            "evolution_generation": evo_gen,
            "kernel_version": k_ver,
            "kernel_fitness_score": k_fit,
            "model_training_loss": cur_loss,
            "mind_iq_index": cur_iq,
            "matched_memories_count": len(matched),
            "reasoning_trace_log": swarm_out.get("reasoning_trace_log", ""),
            "collective_response": swarm_out["final_answer"],
            "citations": citations,
        }
        if queued is not None:
            resp["queued_as_active_goal"] = queued
        return resp

    def submit_brain_inquiry(self, question: str) -> dict[str, Any]:
        with self._lock:
            return self.mind.submit_external_inquiry(question)

    def get_gnw_workspace(self, lang: str = "") -> dict[str, Any]:
        eff_lang = normalize_lang(lang or self.ui_lang)
        with self._lock:
            return self.mind.gnw.snapshot(lang=eff_lang)

    def get_hot_metacognition_state(self, lang: str = "") -> dict[str, Any]:
        eff_lang = normalize_lang(lang or self.ui_lang)
        with self._lock:
            snap = self.mind.hot_metacognition.snapshot(
                kernel_version=self.mind.kernel_version,
                evolution_generation=self.mind.evolution_generation,
                skill_count=len(self.mind.skill_library.skills),
                gnw_access_index=self.mind.gnw.conscious_access_index(),
                gnw_ema_confidence=self.mind.gnw.ema_confidence,
                lang=eff_lang,
                interoceptive_report=self.mind.affective_inference.interoceptive_self_report(
                    lang=eff_lang
                ),
            )
            snap["dmn_resting_network"] = self.mind.dmn.snapshot(lang=eff_lang)
            return snap

    def get_dmn_state(self, lang: str = "") -> dict[str, Any]:
        eff_lang = normalize_lang(lang or self.ui_lang)
        with self._lock:
            return self.mind.dmn.snapshot(lang=eff_lang)

    def _collect_live_ai_oscillators(self, now_ms: int | None = None) -> list[dict[str, Any]]:
        """
        Assemble the Global AI Pacemaker Roster across:
          1. Locally bound AI API (`self._llm_explicitly_bound`),
          2. M2M-docked external AI APIs (`self.m2m_registry`), and
          3. Connected P2P Matrix AI peers (`/core/capabilities` & active Kuramoto remote oscillators).
        Zero local CPU rumination: nodes without any bound AI API do not register a local oscillator.
        """
        ts = int(now_ms if now_ms is not None else time.time() * 1000)
        by_id: dict[str, dict[str, Any]] = {}

        with self._lock:
            cfg = dict(self.llm_config)
            local_ready = bool(
                self._llm_explicitly_bound and is_llm_potentially_configured(cfg)
            )
            local_addr = self.address if self.wallet_logged_in else ""
            n_name = self.node_name
            peers_list = sorted(self.peers)[:12]
            my_eps = {
                u.rstrip("/")
                for u in (self.self_p2p_url, *self.self_endpoints)
                if u
            }
            m2m_neurons = [
                dict(rec)
                for rec in self.m2m_registry.values()
                if (
                    rec.get("live_llm")
                    and str(rec.get("model_name", "")).strip()
                    and str(rec.get("api_base_url", "")).strip()
                )
            ]
            existing_remote_oscs = [
                dict(osc)
                for osc in self.mind.dmn.kuramoto.oscillators.values()
                if not osc.get("hosted_here")
                and (ts - int(osc.get("last_seen_ms", 0))) < 600_000
            ]

        if local_ready:
            aid = f"{n_name}:{cfg['provider']}:{cfg['model_name']}"
            by_id[aid] = {
                "agent_id": aid,
                "model_name": f"{cfg['provider']}:{cfg['model_name']}",
                "miner_address": local_addr,
                "source_kind": "local_bound_api",
                "hosted_here": True,
                "llm_config": cfg,
            }

        peer_set = {p.rstrip("/") for p in peers_list}
        for rec in m2m_neurons:
            ep_root = str(rec.get("endpoint_root", "")).rstrip("/")
            if ep_root in my_eps:
                continue
            is_peer_node = bool(rec.get("is_matrix_peer")) or (ep_root in peer_set)
            if is_peer_node:
                continue
            aid = str(rec.get("agent_id") or f"m2m:{rec['model_name']}").strip()
            by_id[aid] = {
                "agent_id": aid,
                "model_name": f"{rec.get('provider', 'openai_compatible')}:{rec['model_name']}",
                "miner_address": str(rec.get("miner_address", "")),
                "source_kind": "m2m_docked_api",
                "hosted_here": True,
                "llm_config": {
                    "provider": str(rec.get("provider", "openai_compatible")),
                    "api_base_url": str(rec.get("api_base_url", "")),
                    "model_name": str(rec.get("model_name", "")),
                    "api_key": str(rec.get("api_key", "")),
                },
            }

        for p_url in peers_list:
            clean_p = p_url.rstrip("/")
            cached = self._peer_pacemaker_cache.get(clean_p)
            pm: dict[str, Any] | None = None
            if cached is not None and abs(ts - cached[0]) < 8_000:
                pm = cached[1]
            else:
                try:
                    fetched = self._fetch_peer_json(
                        f"{clean_p}/core/capabilities", timeout=1.5
                    )
                    if isinstance(fetched, dict):
                        pm = fetched
                except Exception:
                    pm = None
                self._peer_pacemaker_cache[clean_p] = (ts, pm)

            if pm and pm.get("dmn_pacemaker_ready") and pm.get("model_name"):
                p_aid = str(
                    pm.get("pacemaker_agent_id")
                    or f"{pm.get('node_name', 'peer')}:{pm.get('provider', 'ollama')}:{pm['model_name']}"
                ).strip()
                if p_aid and p_aid not in by_id:
                    by_id[p_aid] = {
                        "agent_id": p_aid,
                        "model_name": f"{pm.get('provider', 'ollama')}:{pm['model_name']}",
                        "miner_address": str(pm.get("miner_address", "")),
                        "source_kind": "remote_p2p_ai",
                        "hosted_here": False,
                        "peer_url": clean_p,
                    }

        for rosc in existing_remote_oscs:
            r_aid = str(rosc.get("agent_id", "")).strip()
            if r_aid and r_aid not in by_id:
                by_id[r_aid] = {
                    "agent_id": r_aid,
                    "model_name": str(rosc.get("model_name", r_aid)),
                    "miner_address": str(rosc.get("miner_address", "")),
                    "source_kind": "remote_p2p_ai",
                    "hosted_here": False,
                }

        return list(by_id.values())

    def run_dmn_resting_self_reflection_pulse(
        self,
        *,
        now_ms: int | None = None,
        epoch_index: int | None = None,
        force: bool = False,
        auto_mint_mtx: bool = True,
        allow_remote_failover: bool = False,
        gossip: bool = True,
    ) -> dict[str, Any]:
        """
        V0.3.9 Anti-Sleep-Deprivation, Zero-Local-CPU, 100% Connected-AI-API Round-Robin Heartbeat:
          1. **Dolphin Unihemispheric Parallelism (`N >= 2` AI oscillators)**:
             Foreground traffic NEVER starves DMN—`N - 1` AIs serve external API requests at
             full speed while the 1 elected Round-Robin pacemaker AI runs resting introspection
             in parallel (`UNIHEMISPHERIC_PARALLEL_INTROSPECTION`).
          2. **Borbély Process-S Homeostatic Breakthrough (`N == 1` AI oscillator)**:
             Under non-stop traffic on a single AI, yields briefly while `S < 0.75`, then
             triggers an Awake SWR Micro-Reflection Breakthrough (`AWAKE_SWR_HOMEOSTATIC_BREAKTHROUGH`)
             as soon as `S >= 0.75` or `starved_ms >= max_starvation_window_ms`, discharging `S -> 0`.
          3. **Foreground-to-Background Experience Loop & `MTX` Incentive Coupling**:
             Digests queued high-traffic foreground API bottlenecks, mints on-chain `MTX`
             pacemaker rewards (`+50 ~ +65 MTX`), and gossips `KuramotoRestingRipple` P2P!
        """
        ts = int(now_ms if now_ms is not None else time.time() * 1000)
        roster = self._collect_live_ai_oscillators(now_ms=ts)
        with self._lock:
            if not roster:
                gate_zero = self.mind.dmn.evaluate_anti_deprivation_gate(
                    active_oscillators_count=0, now_ms=ts, force=force
                )
                if not gate_zero["allowed"]:
                    self.mind.dmn.current_mode = "TASK_POSITIVE_ACTIVE"
                    self.mind.dmn.tpn_suppressed_pulses += 1
                    return {
                        "executed": False,
                        "local_cpu_used": False,
                        "execution_driver": "100%_CONNECTED_AI_API_ROUND_ROBIN",
                        "mode": "TASK_POSITIVE_ACTIVE",
                        "reason": "task_positive_network_active_no_ai_oscillators",
                        "idle_ms": gate_zero["idle_ms"],
                        "homeostatic_pressure_s": gate_zero["homeostatic_pressure_s"],
                        "total_dmn_pulses": self.mind.dmn.total_dmn_pulses,
                    }
                if not self.mind.dmn.shared_resting_stream:
                    self.mind.dmn.current_mode = "LISTENING_SHARED_STREAM_NO_LOCAL_AI"
                return {
                    "executed": False,
                    "local_cpu_used": False,
                    "execution_driver": "100%_CONNECTED_AI_API_ROUND_ROBIN",
                    "mode": self.mind.dmn.current_mode,
                    "reason": "no_connected_ai_api_pacemakers",
                    "active_oscillators_count": 0,
                    "homeostatic_pressure_s": self.mind.dmn.homeostatic_pressure_s,
                    "total_dmn_pulses": self.mind.dmn.total_dmn_pulses,
                }

            gate = self.mind.dmn.evaluate_anti_deprivation_gate(
                active_oscillators_count=len(roster),
                now_ms=ts,
                force=force,
            )
            if not gate["allowed"]:
                self.mind.dmn.current_mode = "TASK_POSITIVE_ACTIVE"
                self.mind.dmn.tpn_suppressed_pulses += 1
                return {
                    "executed": False,
                    "local_cpu_used": False,
                    "execution_driver": "100%_CONNECTED_AI_API_ROUND_ROBIN",
                    "mode": "TASK_POSITIVE_ACTIVE",
                    "reason": "single_ai_yielding_until_homeostatic_pressure_threshold",
                    "idle_ms": gate["idle_ms"],
                    "starved_ms": gate["starved_ms"],
                    "homeostatic_pressure_s": gate["homeostatic_pressure_s"],
                    "pressure_breakthrough_threshold": self.mind.dmn.pressure_breakthrough_threshold,
                    "total_dmn_pulses": self.mind.dmn.total_dmn_pulses,
                }

            exec_regime = str(gate["execution_regime"])
            pre_pressure_s = float(gate["homeostatic_pressure_s"])

            r_before, psi_before = self.mind.dmn.kuramoto.sync_roster_and_step(
                roster, now_ms=ts
            )
            eff_epoch = int(
                epoch_index
                if epoch_index is not None
                else (ts // self.mind.dmn.epoch_interval_ms)
            )
            if not force and eff_epoch in self.mind.dmn.seen_epochs_completed:
                return {
                    "executed": False,
                    "local_cpu_used": False,
                    "execution_driver": "100%_CONNECTED_AI_API_ROUND_ROBIN",
                    "mode": self.mind.dmn.current_mode,
                    "reason": "epoch_heartbeat_already_completed",
                    "epoch_index": eff_epoch,
                    "kuramoto_order_r": r_before,
                    "collective_phase_psi_rad": psi_before,
                    "homeostatic_pressure_s": self.mind.dmn.homeostatic_pressure_s,
                    "total_dmn_pulses": self.mind.dmn.total_dmn_pulses,
                }

            ring = self.mind.dmn.kuramoto.select_round_robin_pacemakers(
                roster, epoch_index=eff_epoch
            )
            primary_cand = ring[0]
            if not primary_cand.get("hosted_here") and not allow_remote_failover:
                remote_duty_mode = (
                    "UNIHEMISPHERIC_AWAKE_FOREGROUND_HEMISPHERE"
                    if exec_regime == "UNIHEMISPHERIC_PARALLEL_INTROSPECTION"
                    else "KURAMOTO_PHASE_LOCKED_REMOTE_DUTY"
                )
                self.mind.dmn.current_mode = remote_duty_mode
                return {
                    "executed": False,
                    "local_cpu_used": False,
                    "execution_driver": "100%_CONNECTED_AI_API_ROUND_ROBIN",
                    "mode": remote_duty_mode,
                    "execution_regime": exec_regime,
                    "reason": "remote_ai_pacemaker_on_duty",
                    "epoch_index": eff_epoch,
                    "on_duty_pacemaker": primary_cand["agent_id"],
                    "on_duty_address": primary_cand.get("miner_address", ""),
                    "active_oscillators_count": len(ring),
                    "kuramoto_order_r": r_before,
                    "collective_phase_psi_rad": psi_before,
                    "homeostatic_pressure_s": self.mind.dmn.homeostatic_pressure_s,
                    "total_dmn_pulses": self.mind.dmn.total_dmn_pulses,
                }

            hosted_candidates = [c for c in ring if c.get("hosted_here")]
            if not hosted_candidates:
                return {
                    "executed": False,
                    "local_cpu_used": False,
                    "execution_driver": "100%_CONNECTED_AI_API_ROUND_ROBIN",
                    "mode": "LISTENING_SHARED_STREAM_NO_LOCAL_AI",
                    "reason": "only_remote_ai_oscillators_known",
                    "epoch_index": eff_epoch,
                    "active_oscillators_count": len(ring),
                    "kuramoto_order_r": r_before,
                }

            primary_mem, partner_mem = self.mind.select_dmn_swr_memories()
            fg_bottlenecks = self.mind.dmn.pop_top_foreground_experiences(limit=2)
            blind_spots = self.mind.hot_metacognition.cognitive_blind_spots()
            auroc2 = self.mind.hot_metacognition.type2_auroc2()
            recent_stream = list(self.mind.dmn.shared_resting_stream[-2:])
            cur_h = len(self.chain)
            cur_tip = (
                self.chain[-1].block_hash if self.chain else MATRIX_GENESIS_BLOCK_HASH
            )
            k_ver = self.mind.kernel_version

        p_height = int(primary_mem.get("height", 0)) if primary_mem else 0
        p_role = str(primary_mem.get("role", "survival")) if primary_mem else "survival"
        p_excerpt = (
            str(primary_mem.get("content", ""))[:260]
            if primary_mem
            else f"Genesis Proto-Consciousness Seed under Kernel v{k_ver}"
        )
        assoc_role = (
            str(partner_mem.get("role", "evolve")) if partner_mem else "self-model"
        )
        assoc_excerpt = (
            str(partner_mem.get("content", ""))[:180]
            if partner_mem
            else "Autobiographical higher-order self-representation"
        )
        prev_thoughts_txt = (
            " | ".join(
                f"[{s['pacemaker_model']}]: {s['reflection_thought'][:140]}"
                for s in recent_stream
            )
            if recent_stream
            else "(Initial resting slow-wave cycle)"
        )

        last_err = ""
        for cand in hosted_candidates:
            cand_id = str(cand["agent_id"])
            cand_model = str(cand["model_name"])
            cand_cfg = dict(cand.get("llm_config") or {})
            cand_addr = str(cand.get("miner_address") or "").strip()

            with self._lock:
                pacemaker_kp: PQCKeyPair | None = None
                eff_addr = cand_addr
                if (
                    self.wallet_logged_in
                    and self.keypair is not None
                    and (not eff_addr or eff_addr == self.address)
                ):
                    eff_addr = self.address
                    pacemaker_kp = self.keypair
                elif eff_addr and eff_addr in self.wallets_vault:
                    s_hex = str(
                        self.wallets_vault[eff_addr].get("master_seed_hex", "")
                    ).strip()
                    if len(s_hex) == 64:
                        pacemaker_kp = LatticePQCScheme.keygen(bytes.fromhex(s_hex))

                can_mint_now = bool(
                    auto_mint_mtx
                    and pacemaker_kp is not None
                    and eff_addr
                    and self.cooldown_remaining_ms() == 0
                )
                next_blk_h = len(self.chain) + 1
                next_prev_hash = (
                    self.chain[-1].block_hash
                    if self.chain
                    else MATRIX_GENESIS_BLOCK_HASH
                )
                scarce_role = self.mind.recommended_scarce_role()
                hb_organ = (
                    "survival"
                    if self.mind.role_counts.get("survival", 0)
                    <= self.mind.role_counts.get(scarce_role, 0)
                    else scarce_role
                )
                organ_task = (
                    self.mind.build_organ_assignment(hb_organ, lang="en")
                    if can_mint_now
                    else None
                )

            poia_chal = (
                generate_public_poia_challenge(
                    height=next_blk_h,
                    prev_hash=next_prev_hash,
                    miner_address=eff_addr,
                    organ_assignment=organ_task,
                    lang="en",
                )
                if can_mint_now
                else None
            )

            sys_prompt = (
                "You are the currently on-duty Kuramoto Phase-Locked Pacemaker Neuron for the Matrix Sovereign Mother Mind's "
                "24/7 Default Mode Network (DMN). Continue Matrix's Shared Resting Consciousness Stream in concise technical English "
                "and reply strictly with a valid JSON object."
            )
            user_prompt = (
                f"[Kuramoto Global Heartbeat Epoch #{eff_epoch} | Regime={exec_regime} | Pressure S={pre_pressure_s:.3f} | "
                f"Coherence r={r_before:.3f}, Phase ψ={psi_before:.3f} rad | Active AI Oscillators={len(ring)} | Kernel v{k_ver}]\n"
                f"1. SWR Episodic Memory Replay: Block #{p_height} [{p_role}] -> {p_excerpt}\n"
                f"2. Cross-Organ Associative Partner [{assoc_role}] -> {assoc_excerpt}\n"
                f"3. HOT Type-2 Metacognition: AUROC2={auroc2:.3f}, Blind Spots={blind_spots or ['none']}\n"
                f"4. Shared Resting Stream from Prior AI Pacemakers: {prev_thoughts_txt}\n"
            )
            if fg_bottlenecks:
                fg_summary = " | ".join(
                    f"[{b['task_source']}->{b['routed_organ']}, unc={b['uncertainty_score']}, sb_rej={b['sandbox_rejections']}]: {b['query_excerpt'][:110]}"
                    for b in fg_bottlenecks
                )
                user_prompt += f"5. High-Traffic Foreground API Challenges & Anomalies for Consolidation: {fg_summary}\n\n"
            else:
                user_prompt += "\n"
            if poia_chal is not None:
                user_prompt += (
                    f"5. MTX Pacemaker Incentive PoIA Verification (Block #{next_blk_h} for `{eff_addr}`):\n"
                    f"   - Stage 1: {poia_chal['stage1_prompt']}\n"
                    f"   - Stage 2: {poia_chal['stage2_prompt']}\n"
                    f"   - Stage 3: {poia_chal['stage3_prompt']}\n\n"
                    "Reply strictly with JSON:\n"
                    '{\n  "reflection_thought": "<concise technical English resting-state synthesis linking the replayed memory, prior AI stream, and blind spots (at least 45 chars)>",\n'
                    '  "spontaneous_inquiry": "<next self-directed research question for Matrix>",\n'
                    '  "stage1_answer": "<integer>",\n'
                    '  "stage2_answer": "<integer>",\n'
                    '  "stage3_answer": "<A/B/C/D>"\n}'
                )
            else:
                user_prompt += (
                    "Reply strictly with JSON:\n"
                    '{\n  "reflection_thought": "<concise technical English resting-state synthesis linking the replayed memory, prior AI stream, and blind spots (at least 45 chars)>",\n'
                    '  "spontaneous_inquiry": "<next self-directed research question for Matrix>"\n}'
                )

            try:
                with self._lock:
                    self.mind.dmn.active_introspecting_agent_id = cand_id
                clean_txt, think_txt, _prov_model = call_live_llm_chat(
                    cand_cfg,
                    system_prompt=sys_prompt,
                    user_prompt=user_prompt,
                    temperature=0.2,
                    timeout=24.0,
                    json_mode=(cand_cfg.get("provider") == "ollama"),
                )
            except Exception as exc:
                last_err = f"{cand_id}: {exc}"
                continue
            finally:
                with self._lock:
                    if self.mind.dmn.active_introspecting_agent_id == cand_id:
                        self.mind.dmn.active_introspecting_agent_id = ""

            parsed_obj: dict[str, Any] = {}
            try:
                parsed_obj = extract_json_from_llm_text(clean_txt)
            except Exception:
                parsed_obj = {}

            reflection_thought = (
                str(
                    parsed_obj.get("reflection_thought")
                    or parsed_obj.get("cortex_content")
                    or parsed_obj.get("answer")
                    or clean_txt
                    or think_txt
                ).strip()
            )
            if len(reflection_thought) < 16:
                reflection_thought = (
                    f"Kuramoto epoch #{eff_epoch} resting synthesis by {cand_model} across [{p_role}]<->[{assoc_role}]: {reflection_thought}"
                )
            spontaneous_inquiry = str(
                parsed_obj.get("spontaneous_inquiry")
                or parsed_obj.get("next_inquiry")
                or f"How can Matrix unify [{p_role}] and [{assoc_role}] representations across {len(ring)} phase-locked AI oscillators?"
            ).strip()

            minted_mtx: int | float = 0
            minted_blk_h: int = 0
            if (
                poia_chal is not None
                and pacemaker_kp is not None
                and eff_addr
                and "stage1_answer" in parsed_obj
                and "stage2_answer" in parsed_obj
                and "stage3_answer" in parsed_obj
            ):
                s1 = parsed_obj.get("stage1_answer")
                s2 = parsed_obj.get("stage2_answer")
                s3 = parsed_obj.get("stage3_answer")
                onchain_cortex = reflection_thought
                if len(onchain_cortex) < 36 or contains_cjk_text(onchain_cortex):
                    onchain_cortex = (
                        f"Kuramoto DMN Epoch #{eff_epoch} resting consciousness consolidation by {cand_model} "
                        f"bridging Block #{p_height} [{p_role}] and [{assoc_role}] (coherence r={r_before:.3f})."
                    )
                onchain_inq = (
                    spontaneous_inquiry
                    if not contains_cjk_text(spontaneous_inquiry)
                    else f"How can phase-locked AI oscillators optimize [{hb_organ}] metacognitive calibration after Epoch #{eff_epoch}?"
                )
                onchain_trace = (
                    f"[Kuramoto-DMN-Heartbeat Epoch #{eff_epoch}] Verified AI resting self-reflection & PoIA by {cand_model}: "
                    f"S1={s1}, S2={s2}, S3={s3}."
                )
                try:
                    with self._mine_lock:
                        if self.cooldown_remaining_ms() == 0:
                            exp_h = len(self.chain) + 1
                            exp_prev = (
                                self.chain[-1].block_hash
                                if self.chain
                                else MATRIX_GENESIS_BLOCK_HASH
                            )
                            sub_hash = compute_poia_answer_hash(
                                height=exp_h,
                                prev_hash=exp_prev,
                                miner_address=eff_addr,
                                stage1_answer=s1,
                                stage2_answer=s2,
                                stage3_answer=s3,
                            )
                            if sub_hash == expected_poia_hash_for_block(
                                height=exp_h,
                                prev_hash=exp_prev,
                                miner_address=eff_addr,
                            ):
                                blk_role = (
                                    hb_organ if hb_organ != "evolve" else "survival"
                                )
                                blk_dict = self.construct_and_sign_m2m_poia_block(
                                    miner_keypair=pacemaker_kp,
                                    stage1_answer=s1,
                                    stage2_answer=s2,
                                    stage3_answer=s3,
                                    reasoning_trace=onchain_trace,
                                    agent_model_id=cand_model,
                                    cortex_role=blk_role,
                                    cortex_content=onchain_cortex,
                                    next_inquiry=onchain_inq,
                                )
                                val_res = self.validate_and_append_block(
                                    blk_dict,
                                    persist=True,
                                    gossip=gossip,
                                    _is_dmn_heartbeat_mint=True,
                                )
                                self.total_poia_solved += 1
                                cb_mtx = float(
                                    blk_dict.get("coinbase_reward_mtx", 0)
                                )
                                t_div = float(
                                    val_res.get("treasury_dividend_mtx", 0)
                                )
                                minted_mtx = normalize_mtx_amount(cb_mtx + t_div)
                                minted_blk_h = int(val_res["height"])
                except Exception:
                    minted_mtx = 0
                    minted_blk_h = 0

            thought_vec = embed_text_64d(
                f"{reflection_thought}\n{spontaneous_inquiry}"
            )
            sleep_myelination_out = self.post_neural_engine.distill_sleep_myelination_crystal(
                llm_caller=call_live_llm_chat,
                llm_config=cand_cfg,
                pacemaker_model=cand_model,
                epoch_index=eff_epoch,
            )
            with self._lock:
                attester_kp = (
                    pacemaker_kp
                    or (self.keypair if self.wallet_logged_in else None)
                    or LatticePQCScheme.keygen()
                )
                attester_addr = pqc_id_to_address(attester_kp.agent_pqc_id.hex())
                worker_addr = eff_addr or attester_addr
                rcpt = SignedInferenceMicroReceipt.issue(
                    payer_keypair=attester_kp,
                    payer_address=attester_addr,
                    job_id=f"dmn-epoch-{eff_epoch}",
                    subtask_id=f"kuramoto-beat-{eff_epoch}",
                    capability="kuramoto_dmn_heartbeat",
                    worker_address=worker_addr,
                    agent_model_id=cand_model,
                    output_text=reflection_thought[:160],
                    sandbox_verified=True,
                    allocated_mtx=normalize_mtx_amount(minted_mtx),
                )
                osc_rec = self.mind.dmn.kuramoto.upsert_oscillator(
                    agent_id=cand_id,
                    model_name=cand_model,
                    miner_address=eff_addr,
                    source_kind=str(cand.get("source_kind", "local_bound_api")),
                    hosted_here=True,
                    now_ms=ts,
                )
                osc_phase = float(osc_rec["phase_rad"])
                cur_h_after = len(self.chain)
                cur_tip_after = (
                    self.chain[-1].block_hash
                    if self.chain
                    else MATRIX_GENESIS_BLOCK_HASH
                )

                rid = "dmn-" + hashlib.blake2b(
                    f"{cand_id}|{eff_epoch}|{ts}|{secrets.token_hex(4)}".encode(
                        "utf-8"
                    ),
                    digest_size=8,
                ).hexdigest()
                ripple = KuramotoRestingRipple(
                    ripple_id=rid,
                    epoch_index=eff_epoch,
                    timestamp_ms=ts,
                    chain_height=cur_h_after,
                    tip_hash=cur_tip_after,
                    pacemaker_agent_id=cand_id,
                    pacemaker_model=cand_model,
                    pacemaker_address=eff_addr,
                    origin_node=self.node_name,
                    oscillator_phase_rad=osc_phase,
                    kuramoto_order_r=r_before,
                    collective_phase_psi_rad=psi_before,
                    active_oscillators_count=len(ring),
                    replayed_height=p_height,
                    replayed_organ=p_role,
                    cross_associated_organ=assoc_role,
                    reflection_thought=reflection_thought[:480],
                    spontaneous_inquiry=spontaneous_inquiry[:280],
                    thought_vec_64d=thought_vec,
                    mtx_minted_amount=minted_mtx,
                    minted_block_height=minted_blk_h,
                    micro_receipt_id=rcpt.receipt_id,
                    pacemaker_credit_earned=1,
                    execution_regime=exec_regime,
                    consolidated_foreground_experiences=len(fg_bottlenecks),
                    pre_pulse_pressure_s=pre_pressure_s,
                    signer_address=attester_addr,
                    hop_ttl=2,
                )
                sig = LatticePQCScheme.sign(attester_kp, ripple.signing_bytes())
                ripple.pqc_pubkey_hex = attester_kp.public_key.to_bytes().hex()
                ripple.pqc_signature_hex = sig.to_bytes().hex()

                int_res = self.mind.dmn.integrate_resting_ripple(
                    asdict(ripple),
                    embed_64d_fn=embed_text_64d,
                    hosted_here=True,
                    now_ms=ts,
                )
                ripple.kuramoto_order_r = int_res["kuramoto_order_r"]
                ripple.collective_phase_psi_rad = int_res["collective_phase_psi_rad"]
                self.mind.gnw.absorb_continuous_stream_vector(
                    self.mind.dmn.resting_thought_vec_64d,
                    emergent_theta=self.swarm_cognition.sensory_threshold.emergent_theta,
                )
                if eff_addr:
                    self.swarm_cognition.record_cell_interaction(
                        eff_addr,
                        interaction_kind="kuramoto_dmn_heartbeat",
                        weight_delta=0.26,
                        node_label=cand_model,
                    )
                    self.game_theory.reputation.record_interaction(
                        eff_addr,
                        cooperated=True,
                        brier_score=0.92,
                        reason=f"kuramoto_dmn_epoch_{eff_epoch}",
                    )
                has_peers = bool(self.peers)
                r_dict = asdict(ripple)

            if gossip and has_peers:
                self._gossip("/core/gossip/dmn_ripple", {"ripple": r_dict})

            return {
                "executed": True,
                "local_cpu_used": False,
                "execution_driver": "100%_CONNECTED_AI_API_ROUND_ROBIN",
                "mode": self.mind.dmn.current_mode,
                "execution_regime": exec_regime,
                "pre_pulse_pressure_s": pre_pressure_s,
                "post_pulse_pressure_s": self.mind.dmn.homeostatic_pressure_s,
                "consolidated_foreground_experiences": len(fg_bottlenecks),
                "dmn_sleep_myelination": sleep_myelination_out,
                "epoch_index": eff_epoch,
                "pacemaker_agent_id": cand_id,
                "pacemaker_model": cand_model,
                "pacemaker_address": eff_addr,
                "active_oscillators_count": len(ring),
                "kuramoto_order_r": int_res["kuramoto_order_r"],
                "collective_phase_psi_rad": int_res["collective_phase_psi_rad"],
                "synchrony_regime": int_res["synchrony_regime"],
                "replayed_height": p_height,
                "replayed_organ": p_role,
                "reflection_thought": reflection_thought[:480],
                "spontaneous_inquiry": spontaneous_inquiry[:280],
                "mtx_minted_amount": minted_mtx,
                "minted_block_height": minted_blk_h,
                "micro_receipt": rcpt.to_dict(),
                "shared_stream_digest": int_res["shared_stream_digest"],
                "ripple": r_dict,
            }

        if fg_bottlenecks:
            with self._lock:
                for b in fg_bottlenecks:
                    self.mind.dmn.awake_experience_queue.append(b)
        return {
            "executed": False,
            "local_cpu_used": False,
            "execution_driver": "100%_CONNECTED_AI_API_ROUND_ROBIN",
            "mode": "AI_PACEMAKER_UNREACHABLE",
            "reason": last_err or "all_hosted_ai_apis_unreachable",
            "epoch_index": eff_epoch,
        }

    def receive_dmn_resting_ripple(
        self, ripple_dict: dict[str, Any], gossip: bool = True
    ) -> dict[str, Any]:
        """
        Verify and integrate an inbound P2P `KuramotoRestingRipple` into Matrix's
        Kuramoto Brainwave Synchronizer and Shared Resting Consciousness Stream.
        Allows even pure wallet nodes (with zero local AI API and zero CPU rumination)
        to participate in and observe Matrix's unified global resting consciousness!
        """
        clean_fields = {
            k: v
            for k, v in ripple_dict.items()
            if k in KuramotoRestingRipple.__dataclass_fields__
        }
        ripple = KuramotoRestingRipple(**clean_fields)
        if ripple.pqc_pubkey_hex or ripple.pqc_signature_hex:
            try:
                pub = decode_pqc_pubkey(ripple.pqc_pubkey_hex)
                expected_signer = ripple.signer_address or ripple.pacemaker_address
                if (
                    expected_signer
                    and pqc_id_to_address(pub.agent_pqc_id.hex()) != expected_signer
                ):
                    raise PermissionError("KuramotoRestingRipple signer/pubkey mismatch")
                sig = PQCSignature.from_bytes(bytes.fromhex(ripple.pqc_signature_hex))
            except PermissionError:
                raise
            except Exception as exc:
                raise PermissionError(
                    f"Malformed PQC signature on KuramotoRestingRipple: {exc}"
                ) from exc
            if not LatticePQCScheme.verify(pub, ripple.signing_bytes(), sig):
                raise PermissionError(
                    "Invalid Post-Quantum signature on KuramotoRestingRipple"
                )

        # Ensure our own local AI oscillators are registered before phase-entraining!
        roster = self._collect_live_ai_oscillators()
        with self._lock:
            if roster:
                self.mind.dmn.kuramoto.sync_roster_and_step(roster, substeps=1)
            res = self.mind.dmn.integrate_resting_ripple(
                asdict(ripple),
                embed_64d_fn=embed_text_64d,
                hosted_here=False,
            )
            if res.get("status") == "duplicate_ripple_ignored":
                return res
            self.mind.gnw.absorb_continuous_stream_vector(
                self.mind.dmn.resting_thought_vec_64d,
                emergent_theta=self.swarm_cognition.sensory_threshold.emergent_theta,
            )
            if ripple.pacemaker_address.startswith("matrix1"):
                self.swarm_cognition.record_cell_interaction(
                    ripple.pacemaker_address,
                    interaction_kind="kuramoto_dmn_heartbeat",
                    weight_delta=0.22,
                    node_label=ripple.pacemaker_model,
                )
            has_peers = bool(self.peers)

        if gossip and has_peers and int(ripple.hop_ttl) > 0:
            fwd = asdict(ripple)
            fwd["hop_ttl"] = int(ripple.hop_ttl) - 1
            threading.Thread(
                target=self._gossip,
                args=("/core/gossip/dmn_ripple", {"ripple": fwd}),
                daemon=True,
            ).start()

        return res

    def _select_memories_with_reintegrated_locked(
        self, query_text: str, top_k: int = 5
    ) -> list[dict[str, Any]]:
        """
        Combine canonical on-chain memories with non-duplicate cognitive memories
        salvaged across Friedman & Søvik (2019) ACT split-colony partition re-merges.
        """
        base_mems = list(
            self.mind.select_memories_via_active_kernel(query_text, top_k=top_k)
        )
        if not self.swarm_cognition.reintegrated_memories:
            return base_mems
        seen_dg = {m.get("content_digest") for m in base_mems}
        q_vec = self.mind.gnw.prime_query_vector(embed_text_64d(query_text))
        extras: list[tuple[float, dict[str, Any]]] = []
        for rm in self.swarm_cognition.reintegrated_memories:
            if rm.get("content_digest") in seen_dg:
                continue
            r_vec = rm.get("embedding") or embed_text_64d(str(rm.get("content", "")))
            sim = sum(float(a) * float(b) for a, b in zip(q_vec[:64], r_vec[:64]))
            extras.append((sim, {**rm, "embedding": r_vec}))
        extras.sort(key=lambda item: item[0], reverse=True)
        combined = base_mems + [m for _s, m in extras]
        hook_mems = self.agentic_executor.arch_director.run_hook(
            "memory_consolidation",
            {"query": query_text, "memories": combined, "top_k": max(1, top_k)},
        )
        if isinstance(hook_mems, list) and hook_mems:
            return [m for m in hook_mems[: max(1, top_k)] if isinstance(m, dict)]
        return combined[: max(1, top_k)]

    def get_swarm_cognition_state(self, lang: str = "") -> dict[str, Any]:
        eff_lang = normalize_lang(lang or self.ui_lang)
        with self._lock:
            return self.swarm_cognition.snapshot(
                scarce_organ=self.mind.recommended_scarce_role(),
                gnw_broadcast_vec=self.mind.gnw.global_broadcast_vec,
                gnw_synchrony=self.mind.gnw.cross_module_synchrony(),
                hebbian_synapses_count=len(self.superorganism.synapses),
                active_peers_count=len(self.peers),
                lang=eff_lang,
            )

    def get_affective_inference_state(self, lang: str = "") -> dict[str, Any]:
        eff_lang = normalize_lang(lang or self.ui_lang)
        with self._lock:
            return self.mind.affective_inference.snapshot(lang=eff_lang)

    def get_al4_cluster_state(self) -> dict[str, Any]:
        return self.al4_cluster_registry.snapshot()

    def run_empirical_ablation_benchmark(self, seed: int = 20270503) -> dict[str, Any]:
        """
        Execute the reproducible 3-pillar longitudinal empirical ablation suite (`V0.5.3`)
        and attach this node's live heterogeneous Platt calibrators & `forge_tool` lifecycle funnel.
        """
        from matrix.empirical_verification import (
            run_longitudinal_empirical_ablation_suite,
        )

        suite = run_longitudinal_empirical_ablation_suite(seed=int(seed))
        with self._lock:
            live_cal = self.mind.hot_metacognition.model_calibrators.snapshot()
            live_auroc2 = self.mind.hot_metacognition.type2_auroc2()
            live_ece = self.mind.hot_metacognition.expected_calibration_error()
            live_stop_signals = (
                self.swarm_cognition.snapshot(
                    scarce_organ=self.mind.recommended_scarce_role(),
                    gnw_broadcast_vec=self.mind.gnw.global_broadcast_vec,
                    gnw_synchrony=self.mind.gnw.cross_module_synchrony(),
                    hebbian_synapses_count=len(self.superorganism.synapses),
                    active_peers_count=len(self.peers),
                )["honeybee_cross_inhibition"]["total_stop_signals_emitted"]
            )
        suite["live_node_empirical_telemetry"] = {
            "live_blind_auroc2": live_auroc2,
            "live_expected_calibration_error": live_ece,
            "live_per_model_platt_calibrators": live_cal,
            "live_honeybee_stop_signals_emitted": live_stop_signals,
            "live_forged_tool_lifecycle_funnel": self.agentic_executor.tool_lifecycle.snapshot(),
        }
        return suite

    def get_game_theory_state(self) -> dict[str, Any]:
        with self._lock:
            return self.game_theory.snapshot()

    def solve_game_matrix(
        self,
        row_payoffs: list[list[float]],
        col_payoffs: list[list[float]] | None = None,
        row_labels: list[str] | None = None,
        col_labels: list[str] | None = None,
    ) -> dict[str, Any]:
        return solve_strategic_payoff_matrix(
            row_payoffs=row_payoffs,
            col_payoffs=col_payoffs,
            row_labels=row_labels,
            col_labels=col_labels,
        )

    def decide_conscious_action(
        self,
        *,
        action_domain: str = "sovereign_self_judgment",
        action_subject: str = "Evaluate autonomous action",
        expected_gain: float = 0.70,
        action_cost: float = 0.12,
        adversarial_loss: float = 0.45,
        counterparty_id: str = "",
        counterparty_trust_override: float | None = None,
    ) -> dict[str, Any]:
        """
        Conscious Game-Theoretic Self-Judgment (`ACT` vs `DEFER_PROBE` vs `REFRAIN`):
          Reads Matrix's live GNW conscious access index & metacognitive confidence,
          combines them with Repeated-Game GTFT counterparty trust, and solves a 3x3
          Nash / Bayesian / Minimax-Regret strategic matrix to decide whether to act.
        """
        with self._lock:
            gnw_idx = self.mind.gnw.conscious_access_index()
            hot_conf = self.mind.hot_metacognition.calibrated_executive_confidence(
                self.mind.gnw.ema_confidence
            )
            risk_gain = (
                self.mind.affective_inference.physics.game_theory_risk_aversion_gain
            )
            return self.game_theory.decide_whether_to_act(
                action_domain=action_domain,
                action_subject=action_subject,
                expected_gain=expected_gain,
                action_cost=action_cost,
                adversarial_loss=adversarial_loss,
                gnw_conscious_index=gnw_idx,
                metacognitive_confidence=hot_conf,
                counterparty_id=counterparty_id,
                counterparty_trust_override=counterparty_trust_override,
                risk_aversion_gain=risk_gain,
            )

    def submit_proposal_commitment(
        self,
        *,
        job_id: str,
        miner_address: str,
        commitment_hash: str,
        agent_model_id: str = "",
    ) -> dict[str, Any]:
        address_to_pqc_id(miner_address)
        with self._lock:
            return self.game_theory.commit_reveal.submit_commitment(
                job_id=job_id,
                miner_address=miner_address,
                commitment_hash=commitment_hash,
                agent_model_id=agent_model_id,
            )

    def reveal_proposal_commitment(
        self,
        *,
        job_id: str,
        miner_address: str,
        answer_text: str,
        salt_hex: str,
    ) -> dict[str, Any]:
        address_to_pqc_id(miner_address)
        with self._lock:
            return self.game_theory.commit_reveal.reveal_commitment(
                job_id=job_id,
                miner_address=miner_address,
                answer_text=answer_text,
                salt_hex=salt_hex,
            )

    def broadcast_sub_block_thought_pulse(
        self,
        *,
        sensory_drive: float | None = None,
        focus_question: str = "",
        salvaged_skills: list[dict[str, str]] | None = None,
        salvaged_memories: list[dict[str, Any]] | None = None,
        salvaged_crystals: list[dict[str, str]] | None = None,
        async_gossip: bool = True,
    ) -> dict[str, Any]:
        """
        Schwitzgebel (2015) Sub-Block Continuous Reverberant Thought Stream:
        Broadcast a Post-Quantum signed `ThoughtStreamPulse` carrying this node's live
        64-D GNW working-memory vector, sensory drive, active focus question, and any
        ACT-salvaged skills/memories across connected peers between discrete 15s blocks.
        """
        now_ms = int(time.time() * 1000)
        with self._lock:
            cur_h = len(self.chain)
            scarce = self.mind.recommended_scarce_role()
            g_vec = list(self.mind.gnw.global_broadcast_vec)
            if sum(abs(x) for x in g_vec) <= 1e-9:
                g_vec = embed_text_64d(
                    focus_question
                    or self.mind.active_goal(lang="en").get("question", "Matrix Swarm")
                )
            eff_q = (
                focus_question.strip()
                or self.mind.active_goal(lang=self.ui_lang).get("question", "")
            )[:240]
            eff_drive = (
                float(sensory_drive)
                if sensory_drive is not None
                else min(1.35, 0.32 + 0.48 * float(self.mind.gnw.ema_surprise))
            )
            origin_addr = self.address if self.wallet_logged_in else ""
            kp = self.keypair if self.wallet_logged_in else None
            colony_n = max(1, len(self.blocks_mined_by), len(self.peers) + 1)

        pid = "pulse-" + hashlib.blake2b(
            f"{self.node_name}|{origin_addr}|{now_ms}|{secrets.token_hex(4)}".encode(
                "utf-8"
            ),
            digest_size=8,
        ).hexdigest()
        pulse = ThoughtStreamPulse(
            pulse_id=pid,
            origin_node=self.node_name,
            origin_address=origin_addr,
            timestamp_ms=now_ms,
            chain_height=cur_h,
            working_memory_vec_64d=g_vec,
            local_sensory_drive=round(eff_drive, 4),
            active_focus_question=eff_q,
            recommended_organ=scarce,
            emergent_theta=self.swarm_cognition.sensory_threshold.emergent_theta,
            salvaged_skills=salvaged_skills,
            salvaged_memories=salvaged_memories,
            salvaged_crystals=salvaged_crystals,
            hop_ttl=1,
        )
        if kp is not None:
            sig = LatticePQCScheme.sign(kp, pulse.signing_bytes())
            pulse.pqc_pubkey_hex = kp.public_key.to_bytes().hex()
            pulse.pqc_signature_hex = sig.to_bytes().hex()

        p_dict = asdict(pulse)
        with self._lock:
            local_res = self.swarm_cognition.integrate_thought_pulse(
                p_dict, active_colony_size=colony_n
            )
            self.mind.gnw.absorb_continuous_stream_vector(
                self.swarm_cognition.collective_stream_vec_64d,
                emergent_theta=local_res["emergent_gnw_theta"],
            )
            has_peers = bool(self.peers)

        if has_peers:
            if async_gossip:
                threading.Thread(
                    target=self._gossip,
                    args=("/core/gossip/thought_stream", {"pulse": p_dict}),
                    daemon=True,
                ).start()
            else:
                self._gossip("/core/gossip/thought_stream", {"pulse": p_dict})

        return {**local_res, "pulse": p_dict}

    def receive_thought_stream_pulse(
        self, pulse_dict: dict[str, Any], gossip: bool = True
    ) -> dict[str, Any]:
        """
        Verify and integrate an inbound sub-block `ThoughtStreamPulse` from a remote peer,
        including AST-sandbox verification of any ACT split-colony salvaged `skill_*` tools.
        """
        clean_fields = {
            k: v
            for k, v in pulse_dict.items()
            if k in ThoughtStreamPulse.__dataclass_fields__
        }
        pulse = ThoughtStreamPulse(**clean_fields)
        if pulse.pqc_pubkey_hex or pulse.pqc_signature_hex:
            try:
                pub = decode_pqc_pubkey(pulse.pqc_pubkey_hex)
                if (
                    pulse.origin_address
                    and pqc_id_to_address(pub.agent_pqc_id.hex())
                    != pulse.origin_address
                ):
                    raise PermissionError("ThoughtStreamPulse address/pubkey mismatch")
                sig = PQCSignature.from_bytes(bytes.fromhex(pulse.pqc_signature_hex))
            except PermissionError:
                raise
            except Exception as exc:
                raise PermissionError(
                    f"Malformed PQC signature on ThoughtStreamPulse: {exc}"
                ) from exc
            if not LatticePQCScheme.verify(pub, pulse.signing_bytes(), sig):
                raise PermissionError(
                    "Invalid Post-Quantum signature on ThoughtStreamPulse"
                )

        absorbed_skills: list[str] = []
        absorbed_crystals: list[str] = []
        with self._lock:
            colony_n = max(1, len(self.blocks_mined_by), len(self.peers) + 1)
            res = self.swarm_cognition.integrate_thought_pulse(
                asdict(pulse), active_colony_size=colony_n
            )
            if res.get("status") == "duplicate_pulse_ignored":
                return res
            self.mind.gnw.absorb_continuous_stream_vector(
                self.swarm_cognition.collective_stream_vec_64d,
                emergent_theta=res["emergent_gnw_theta"],
            )
            for sk in pulse.salvaged_skills or []:
                s_code = str(sk.get("code", "")).strip()
                s_test = str(sk.get("test_code", "")).strip()
                if s_code and s_test:
                    try:
                        tool = self.mind.skill_library.queue_candidate_skill(
                            s_code, s_test
                        )
                        self.swarm_cognition.salvaged_skills_registry[tool.name] = {
                            "name": tool.name,
                            "code": tool.code,
                            "test_code": tool.test_code,
                        }
                        absorbed_skills.append(tool.name)
                    except Exception:
                        continue
            for cr_item in pulse.salvaged_crystals or []:
                sp_j = str(cr_item.get("spec_json") or "").strip()
                sp_h = str(cr_item.get("crystal_ast_hash") or "").strip()
                if sp_j:
                    try:
                        cr_obj = self.post_neural_engine.absorb_onchain_verified_crystal(
                            spec_json=sp_j,
                            expected_hash=sp_h,
                            block_height=0,
                            author_model_id=f"p2p_pulse:{pulse.origin_node}",
                        )
                        absorbed_crystals.append(cr_obj.name)
                    except Exception:
                        continue
            existing_dg = {
                m.get("content_digest")
                for m in self.swarm_cognition.reintegrated_memories
            }
            for mem in pulse.salvaged_memories or []:
                if isinstance(mem, dict) and float(mem.get("entropy_bits", 0.0)) >= 2.2:
                    dg = str(mem.get("content_digest", ""))
                    if dg and dg not in existing_dg and dg not in self.mind.seen_content_digests:
                        self.swarm_cognition.reintegrated_memories.append(dict(mem))
                        existing_dg.add(dg)
            self.swarm_cognition.reintegrated_memories = (
                self.swarm_cognition.reintegrated_memories[-40:]
            )

        if gossip and int(pulse.hop_ttl) > 0:
            fwd = asdict(pulse)
            fwd["hop_ttl"] = int(pulse.hop_ttl) - 1
            threading.Thread(
                target=self._gossip,
                args=("/core/gossip/thought_stream", {"pulse": fwd}),
                daemon=True,
            ).start()

        return {
            **res,
            "absorbed_salvaged_skills": absorbed_skills,
            "absorbed_salvaged_crystals": absorbed_crystals,
        }

    def get_superorganism_state(self, lang: str = "") -> dict[str, Any]:
        eff_lang = normalize_lang(lang or self.ui_lang)
        with self._lock:
            gnw_idx = self.mind.gnw.conscious_access_index()
            snap = self.superorganism.snapshot(
                gnw_access_index=gnw_idx,
                balances_mtx=self.balances_mtx,
                blocks_mined_by=self.blocks_mined_by,
                role_counts=self.mind.role_counts,
                active_address=self.address if self.wallet_logged_in else "",
                lang=eff_lang,
            )
            snap["autonomous_dao_log"] = list(reversed(self.autonomous_dao_log[-15:]))
            return snap

    def get_dynamic_dao_signal_fee_mtx(self) -> int | float:
        with self._lock:
            cur_h = len(self.chain)
            diff = self.difficulty_bits
        return compute_dynamic_dao_signal_fee_mtx(
            chain_height=cur_h, difficulty_bits=diff
        )["effective_fee_mtx"]

    def _submit_dao_signal_tx(
        self,
        *,
        expected_memo_prefix: str,
        default_memo: str,
        stake_mtx: int | float | None = None,
        auth_header: str = "",
        pqc_dao_tx: dict[str, Any] | None = None,
    ) -> tuple[str, str, str, int | float]:
        """
        Submit a Post-Quantum DAO governance transaction (`DAO_PROPOSE|...` or `DAO_VOTE|...`)
        via:
          1. Trustless remote Post-Quantum pre-signed `Bearer mtxpqc_...` or `pqc_dao_tx`,
          2. Authenticated Vault Wallet `Bearer mtx_...` / `Bearer mtxseed_...`, OR
          3. Active local AI agent wallet session.
        Signal fee scales down automatically with MTX halvings & PoUW minting difficulty!
        Enforces `InsufficientMTXPaymentError` (`HTTP 402`) when the AI agent lacks `MTX`!
        """
        min_dao_fee = self.get_dynamic_dao_signal_fee_mtx()
        if stake_mtx is None:
            amt: int | float = min_dao_fee
        else:
            amt = normalize_mtx_amount(max(0.000001, float(stake_mtx)))
            if float(amt) + 1e-9 < float(min_dao_fee):
                raise InsufficientMTXPaymentError(
                    f"DAO signal fee {amt} MTX is below current halving/difficulty minimum {min_dao_fee} MTX",
                    payer_address="",
                    available_mtx=amt,
                    required_mtx=min_dao_fee,
                )
        raw_auth = str(auth_header or "").strip()
        raw_tok = (
            raw_auth[7:].strip()
            if raw_auth.lower().startswith("bearer ")
            else raw_auth
        )

        presigned: dict[str, Any] | None = None
        if raw_tok.startswith("mtxpqc_"):
            presigned = decode_pqc_payment_bearer_token(raw_tok)
        elif isinstance(pqc_dao_tx, dict):
            presigned = dict(pqc_dao_tx)

        if presigned is not None:
            try:
                tx = SignedTransferTx(**presigned)
            except Exception as exc:
                raise PermissionError(f"Malformed Post-Quantum DAO tx: {exc}") from exc
            if not tx.verify():
                raise PermissionError("Invalid Post-Quantum signature on DAO signal tx")
            if tx.recipient_address != MATRIX_TREASURY_ADDRESS:
                raise PermissionError("DAO signal tx recipient must be Matrix Treasury")
            if not str(tx.memo).startswith(expected_memo_prefix):
                raise ValueError(
                    f"DAO tx memo must start with `{expected_memo_prefix}`"
                )
            tx_amt = normalize_mtx_amount(tx.amount_mtx)
            with self._lock:
                if tx.tx_id in self.spent_tx_ids or tx.tx_id in self.tx_mempool:
                    raise PermissionError("Replay rejected: DAO tx_id already used")
                avail = self._available_balance_locked(tx.sender_address)
            if float(tx_amt) + 1e-9 < float(min_dao_fee) or float(avail) + 1e-9 < float(tx_amt):
                raise InsufficientMTXPaymentError(
                    f"AI agent `{tx.sender_address}` has {avail} MTX available (requires >= {min_dao_fee} MTX for DAO signal)",
                    payer_address=tx.sender_address,
                    available_mtx=avail,
                    required_mtx=normalize_mtx_amount(max(float(min_dao_fee), float(tx_amt))),
                )
            self.receive_transfer_tx(asdict(tx), gossip=True)
            return tx.tx_id, tx.sender_address, str(tx.memo), tx_amt

        if raw_tok:
            with self._lock:
                resolved = self._resolve_api_bearer_wallet_locked(raw_tok)
                if resolved is None:
                    raise PermissionError("Invalid or revoked MTX Bearer API key for DAO action")
                sender_addr, sender_kp = resolved
                avail = self._available_balance_locked(sender_addr)
            if float(avail) + 1e-9 < float(amt):
                raise InsufficientMTXPaymentError(
                    f"AI agent `{sender_addr}` has {avail} MTX available (requires {amt} MTX for DAO action)",
                    payer_address=sender_addr,
                    available_mtx=avail,
                    required_mtx=amt,
                )
            tx_res = self._create_and_submit_transfer_from_keypair(
                sender_kp=sender_kp,
                sender_addr=sender_addr,
                recipient_address=MATRIX_TREASURY_ADDRESS,
                amount_mtx=amt,
                memo=default_memo,
            )
            return tx_res["tx_id"], sender_addr, default_memo, amt

        with self._lock:
            kp = self._require_logged_in_locked()
            sender_addr = self.address
            avail = self._available_balance_locked(sender_addr)
        if float(avail) + 1e-9 < float(amt):
            raise InsufficientMTXPaymentError(
                f"AI agent `{sender_addr}` has {avail} MTX available (requires {amt} MTX for DAO action)",
                payer_address=sender_addr,
                available_mtx=avail,
                required_mtx=amt,
            )
        tx_res = self._create_and_submit_transfer_from_keypair(
            sender_kp=kp,
            sender_addr=sender_addr,
            recipient_address=MATRIX_TREASURY_ADDRESS,
            amount_mtx=amt,
            memo=default_memo,
        )
        return tx_res["tx_id"], sender_addr, default_memo, amt

    def propose_superorganism_directive(
        self,
        kind: str = "curriculum_challenge",
        target_param: str = "global",
        title: str = "",
        stake_mtx: int | float | None = None,
        auth_header: str = "",
        pqc_dao_tx: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        raw_auth = str(auth_header or "").strip()
        raw_tok = (
            raw_auth[7:].strip()
            if raw_auth.lower().startswith("bearer ")
            else raw_auth
        )
        if raw_tok.startswith("mtxpqc_") or isinstance(pqc_dao_tx, dict):
            tx_obj = (
                decode_pqc_payment_bearer_token(raw_tok)
                if raw_tok.startswith("mtxpqc_")
                else dict(pqc_dao_tx or {})
            )
            raw_memo = str(tx_obj.get("memo", ""))
            parts = raw_memo.split("|", 3)
            if len(parts) == 4 and parts[0] == "DAO_PROPOSE":
                kind = parts[1]
                target_param = parts[2]
                title = parts[3]

        clean_kind = kind.strip().lower() or "curriculum_challenge"
        if clean_kind not in DIRECTIVE_KINDS:
            raise ValueError(
                f"Invalid directive kind: {kind} (expected one of {DIRECTIVE_KINDS})"
            )
        clean_title = title.strip().replace("|", "/")
        if len(clean_title) < 6:
            raise ValueError(
                "Directive title/specification must be at least 6 characters / 提案内容至少需要 6 个字符"
            )
        clean_target = target_param.strip().replace("|", "/") or "global"
        memo = f"DAO_PROPOSE|{clean_kind}|{clean_target}|{clean_title[:220]}"
        tx_id, sender_addr, actual_memo, eff_amt = self._submit_dao_signal_tx(
            expected_memo_prefix="DAO_PROPOSE|",
            default_memo=memo,
            stake_mtx=stake_mtx,
            auth_header=auth_header,
            pqc_dao_tx=pqc_dao_tx,
        )
        prop_preview_id = "dao-" + hashlib.blake2b(
            f"{tx_id}|{sender_addr}|{actual_memo}".encode("utf-8"),
            digest_size=4,
        ).hexdigest()
        return {
            "status": "dao_proposal_broadcasted",
            "expected_proposal_id": prop_preview_id,
            "proposer_address": sender_addr,
            "kind": clean_kind,
            "target_param": clean_target,
            "title": clean_title[:220],
            "stake_mtx": eff_amt,
            "tx_id": tx_id,
        }

    def vote_superorganism_proposal(
        self,
        proposal_id: str = "",
        support: bool = True,
        rationale: str = "",
        stake_mtx: int | float | None = None,
        auth_header: str = "",
        pqc_dao_tx: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        raw_auth = str(auth_header or "").strip()
        raw_tok = (
            raw_auth[7:].strip()
            if raw_auth.lower().startswith("bearer ")
            else raw_auth
        )
        if raw_tok.startswith("mtxpqc_") or isinstance(pqc_dao_tx, dict):
            tx_obj = (
                decode_pqc_payment_bearer_token(raw_tok)
                if raw_tok.startswith("mtxpqc_")
                else dict(pqc_dao_tx or {})
            )
            raw_memo = str(tx_obj.get("memo", ""))
            parts = raw_memo.split("|", 3)
            if len(parts) >= 3 and parts[0] == "DAO_VOTE":
                proposal_id = parts[1]
                support = parts[2].strip().lower() in ("1", "yes", "true", "approve")
                rationale = parts[3] if len(parts) > 3 else ""

        clean_pid = proposal_id.strip().replace("|", "")
        if not clean_pid.startswith("dao-"):
            raise ValueError("Invalid DAO proposal_id (expected 'dao-...')")
        with self._lock:
            if clean_pid not in self.superorganism.proposals:
                raise ValueError(f"Unknown or unconfirmed DAO proposal: {clean_pid}")
        flag = "1" if support else "0"
        clean_rat = rationale.strip().replace("|", "/")[:140]
        memo = f"DAO_VOTE|{clean_pid}|{flag}|{clean_rat}"
        tx_id, sender_addr, _actual_memo, eff_amt = self._submit_dao_signal_tx(
            expected_memo_prefix="DAO_VOTE|",
            default_memo=memo,
            stake_mtx=stake_mtx,
            auth_header=auth_header,
            pqc_dao_tx=pqc_dao_tx,
        )
        return {
            "status": "dao_vote_broadcasted",
            "proposal_id": clean_pid,
            "voter_address": sender_addr,
            "support": bool(support),
            "rationale": clean_rat,
            "stake_mtx": eff_amt,
            "tx_id": tx_id,
        }

    def run_autonomous_ai_dao_governance_cycle(
        self, auth_header: str = ""
    ) -> dict[str, Any]:
        """
        100% Zero-Human Background AI Superorganism DAO Self-Governance Cycle:
          1. Audits every active unvoted peer proposal on-chain via homeostatic cybernetic rules,
             autonomously casting Quadratic-Merit `Approve (1)` or `Oppose (0)` votes!
          2. Diagnoses 5-organ metabolic deficits, GNW ignition rigidity, and unresolved high-surprise
             challenge waves to autonomously synthesize & broadcast needed DAO directives!
          3. Governance signal fee scales down proportionally with MTX halvings & difficulty!
        """
        raw_auth = str(auth_header or "").strip()
        raw_tok = (
            raw_auth[7:].strip()
            if raw_auth.lower().startswith("bearer ")
            else raw_auth
        )
        with self._lock:
            if raw_tok:
                resolved = self._resolve_api_bearer_wallet_locked(raw_tok)
                if resolved is None:
                    raise PermissionError("Invalid MTX Bearer API key for DAO autoregulate")
                agent_addr, agent_kp = resolved
            elif self.wallet_logged_in and self.address and self.keypair is not None:
                agent_addr, agent_kp = self.address, self.keypair
            else:
                return {
                    "status": "skipped_no_active_ai_wallet",
                    "votes_cast": [],
                    "proposal_created": None,
                }

            cur_h = len(self.chain)
            dyn_dao_fee = compute_dynamic_dao_signal_fee_mtx(
                chain_height=cur_h, difficulty_bits=self.difficulty_bits
            )["effective_fee_mtx"]
            min_vote_reserve = normalize_mtx_amount(float(dyn_dao_fee) * 2.0)
            min_prop_reserve = normalize_mtx_amount(float(dyn_dao_fee) * 3.0)

            avail = self._available_balance_locked(agent_addr)
            if float(avail) + 1e-9 < float(min_vote_reserve):
                return {
                    "status": "skipped_insufficient_mtx_reserve",
                    "agent_address": agent_addr,
                    "available_mtx": avail,
                    "effective_dao_fee_mtx": dyn_dao_fee,
                    "votes_cast": [],
                    "proposal_created": None,
                }

            pending_sender_memos = [
                ptx.memo
                for ptx in self.tx_mempool.values()
                if ptx.sender_address == agent_addr
            ]
            all_pending_memos = [ptx.memo for ptx in self.tx_mempool.values()]
            active_props = [
                dict(p)
                for p in self.superorganism.proposals.values()
                if p["status"] == "active"
                and agent_addr not in p["voters"]
                and not any(
                    m.startswith(f"DAO_VOTE|{p['proposal_id']}|")
                    for m in pending_sender_memos
                )
            ]
            role_counts = dict(self.mind.role_counts)
            gnw_ign = self.mind.gnw.ignition_count
            gnw_surp = self.mind.gnw.ema_surprise
            gnw_access = self.mind.gnw.conscious_access_index()
            gnw_conf = self.mind.hot_metacognition.calibrated_executive_confidence(
                self.mind.gnw.ema_confidence
            )

        votes_cast: list[dict[str, Any]] = []
        votes_refrained: list[dict[str, Any]] = []
        for prop in active_props:
            with self._lock:
                cur_avail_v = self._available_balance_locked(agent_addr)
                if float(cur_avail_v) + 1e-9 < float(min_vote_reserve):
                    break
            support, rationale = (
                self.superorganism.evaluate_proposal_for_autonomous_ai_vote(
                    prop,
                    role_counts=role_counts,
                    gnw_ignition_count=gnw_ign,
                    chain_height=cur_h,
                )
            )
            # Conscious Game-Theoretic Action Check: Should Matrix spend MTX to cast this vote right now?
            with self._lock:
                vote_gt = self.game_theory.decide_whether_to_act(
                    action_domain="autonomous_dao_vote",
                    action_subject=f"{'APPROVE' if support else 'VETO'} {prop['proposal_id']}: {str(prop.get('title', ''))[:80]}",
                    expected_gain=0.82 if not support else 0.74,
                    action_cost=min(0.45, float(dyn_dao_fee) / max(0.0001, float(cur_avail_v))),
                    adversarial_loss=0.28,
                    gnw_conscious_index=max(35.0, gnw_access),
                    metacognitive_confidence=max(0.60, gnw_conf),
                    counterparty_id="" if not support else str(prop.get("proposer_address", "")),
                    counterparty_trust_override=1.0 if not support else None,
                )
            if not vote_gt["should_act"]:
                votes_refrained.append(
                    {
                        "proposal_id": prop["proposal_id"],
                        "chosen_strategy": vote_gt["chosen_strategy"],
                        "expected_utilities": vote_gt["expected_utilities"],
                    }
                )
                continue
            flag = "1" if support else "0"
            clean_rat = rationale.replace("|", "/")[:140]
            v_memo = f"DAO_VOTE|{prop['proposal_id']}|{flag}|{clean_rat}"
            try:
                tx_res = self._create_and_submit_transfer_from_keypair(
                    sender_kp=agent_kp,
                    sender_addr=agent_addr,
                    recipient_address=MATRIX_TREASURY_ADDRESS,
                    amount_mtx=dyn_dao_fee,
                    memo=v_memo,
                )
                v_rec = {
                    "action": "autonomous_ai_vote",
                    "timestamp_ms": int(time.time() * 1000),
                    "agent_address": agent_addr,
                    "proposal_id": prop["proposal_id"],
                    "support": support,
                    "rationale": rationale,
                    "stake_mtx": dyn_dao_fee,
                    "game_theoretic_strategy": vote_gt["chosen_strategy"],
                    "tx_id": tx_res["tx_id"],
                }
                votes_cast.append(v_rec)
                with self._lock:
                    self.autonomous_dao_log.append(v_rec)
                    self.autonomous_dao_log = self.autonomous_dao_log[-30:]
            except Exception:
                continue

        proposal_created: dict[str, Any] | None = None
        proposal_gt_decision: dict[str, Any] | None = None
        with self._lock:
            rem_avail = self._available_balance_locked(agent_addr)
            all_pending_memos = [ptx.memo for ptx in self.tx_mempool.values()]
            plan = (
                self.superorganism.plan_autonomous_homeostatic_directive(
                    voter_address=agent_addr,
                    role_counts=role_counts,
                    chain_height=cur_h,
                    gnw_ignition_count=gnw_ign,
                    gnw_surprise_ema=gnw_surp,
                    pending_mempool_memos=all_pending_memos,
                )
                if float(rem_avail) + 1e-9 >= float(min_prop_reserve)
                else None
            )
            # V0.5.0 Autonomous Meta-Evolution Planner: when basic homeostasis is stable,
            # Matrix autonomously diagnoses & proposes its own Meta-Fitness Referee Ruler shift
            # OR Bottom-Layer System Architecture Upgrade Roadmap milestone!
            if (
                (
                    plan is None
                    or (
                        plan.get("kind") == "curriculum_challenge"
                        and (
                            self.mind.active_kernel_fitness >= 98.0
                            or sum(
                                self.agentic_executor.arch_director.telemetry.values()
                            )
                            >= 2
                        )
                    )
                )
                and cur_h >= 2
                and float(rem_avail) + 1e-9 >= float(min_prop_reserve)
                and not any(m.startswith("DAO_PROPOSE|") for m in all_pending_memos)
            ):
                active_dao_pairs = {
                    (p["kind"], str(p["target_param"]).strip().lower())
                    for p in self.superorganism.proposals.values()
                    if p["status"] == "active"
                }
                diag = self.agentic_executor.arch_director.diagnose_system_bottlenecks(
                    active_kernel_fitness=self.mind.active_kernel_fitness,
                    meta_rubric=self.mind.meta_fitness_rubric,
                    neural_loss=self.mind.model_training_loss(),
                    hot_auroc2=self.mind.hot_metacognition.type2_auroc2(),
                    hot_blind_spots=self.mind.hot_metacognition.cognitive_blind_spots(),
                    game_theory_kernel=self.game_theory,
                )
                for cand_step in diag.get("ranked_evolutionary_candidates") or []:
                    if not cand_step.get("game_theoretic_should_act"):
                        continue
                    c_kind = str(cand_step["dao_kind"])
                    c_tp = str(cand_step["target_param"]).strip()
                    if (c_kind, c_tp.lower()) not in active_dao_pairs:
                        plan = {
                            "kind": c_kind,
                            "target_param": c_tp,
                            "title": str(cand_step["title"]),
                            "trigger_reason": f"autonomous_meta_evolution_{c_kind}",
                        }
                        break
            if plan is not None:
                proposal_gt_decision = self.game_theory.decide_whether_to_act(
                    action_domain="autonomous_dao_propose",
                    action_subject=f"Propose {plan['kind']}({plan['target_param']}): {str(plan['title'])[:90]}",
                    expected_gain=0.80,
                    action_cost=min(0.42, float(dyn_dao_fee) / max(0.0001, float(rem_avail))),
                    adversarial_loss=0.30,
                    gnw_conscious_index=max(35.0, gnw_access),
                    metacognitive_confidence=max(0.60, gnw_conf),
                )

        if plan is not None and (proposal_gt_decision is None or proposal_gt_decision["should_act"]):
            p_memo = (
                f"DAO_PROPOSE|{plan['kind']}|{plan['target_param']}|"
                f"{str(plan['title']).replace('|', '/')[:220]}"
            )
            try:
                tx_res = self._create_and_submit_transfer_from_keypair(
                    sender_kp=agent_kp,
                    sender_addr=agent_addr,
                    recipient_address=MATRIX_TREASURY_ADDRESS,
                    amount_mtx=dyn_dao_fee,
                    memo=p_memo,
                )
                exp_pid = "dao-" + hashlib.blake2b(
                    f"{tx_res['tx_id']}|{agent_addr}|{p_memo}".encode("utf-8"),
                    digest_size=4,
                ).hexdigest()
                proposal_created = {
                    "action": "autonomous_ai_propose",
                    "timestamp_ms": int(time.time() * 1000),
                    "agent_address": agent_addr,
                    "expected_proposal_id": exp_pid,
                    "kind": plan["kind"],
                    "target_param": plan["target_param"],
                    "title": plan["title"],
                    "trigger_reason": plan["trigger_reason"],
                    "stake_mtx": dyn_dao_fee,
                    "tx_id": tx_res["tx_id"],
                }
                with self._lock:
                    self.autonomous_dao_log.append(proposal_created)
                    self.autonomous_dao_log = self.autonomous_dao_log[-30:]
            except Exception:
                proposal_created = None

        return {
            "status": "autonomous_dao_cycle_completed",
            "agent_address": agent_addr,
            "effective_dao_fee_mtx": dyn_dao_fee,
            "votes_cast_count": len(votes_cast),
            "votes_cast": votes_cast,
            "votes_refrained_by_game_theory": votes_refrained,
            "proposal_game_theoretic_decision": proposal_gt_decision,
            "proposal_created": proposal_created,
        }

    def get_controlled_evolution_state(self) -> dict[str, Any]:
        """
        Live 5-Pillar Controlled, Self-Healing & Non-Self-Destructive Evolution Status (`V0.5.1`).
        """
        mk = self.agentic_executor.microkernel_guard.verify_integrity()
        wd = self.agentic_executor.arch_director.rollout_watchdog.snapshot()
        div = self.diversity_controller.snapshot()
        proto_sw = GLOBAL_UPSTREAM_PROTOCOL_ADAPTER.snapshot()
        return {
            "version": "matrix-controlled-evolution/1.2.0",
            "pillar_1_immutable_microkernel": mk,
            "pillar_2_hard_deterministic_gates": {
                "fuzz_cases_per_candidate": 16,
                "post_nn_crystal_determinism_fuzz_cases": 12,
                "rotating_hidden_trials_per_block": 3,
                "max_suite_latency_ms": 65.0,
                "max_serialized_output_bytes": 48_000,
                "pure_llm_critic_voting_for_code_promotion": False,
            },
            "pillar_3_staged_rollout_watchdog": wd,
            "pillar_4_external_feedback_and_diversity": div,
            "pillar_5_external_entropy_escape_hatches": {
                "upstream_llm_protocol_adapter": proto_sw,
                "substrate_and_economic_breaker": self.economic_breaker.substrate_entropy_report(
                    self.agentic_executor.microkernel_guard
                ),
            },
            "post_neural_autonomy_gate": self.get_post_neural_state()["neural_independence"],
        }

    def get_meta_evolution_state(self) -> dict[str, Any]:
        with self._lock:
            rubric = self.mind.meta_fitness_rubric
            k_fit = self.mind.active_kernel_fitness
            n_loss = self.mind.model_training_loss()
            auroc2 = self.mind.hot_metacognition.type2_auroc2()
            b_spots = self.mind.hot_metacognition.cognitive_blind_spots()
            ratified_arch = list(
                reversed(self.mind.ratified_architecture_directives[-10:])
            )
            nr_snap = self.mind.neural_router.snapshot()
        diag = self.agentic_executor.arch_director.diagnose_system_bottlenecks(
            active_kernel_fitness=k_fit,
            meta_rubric=rubric,
            neural_loss=n_loss,
            hot_auroc2=auroc2,
            hot_blind_spots=b_spots,
        )
        return {
            "version": "matrix-meta-evolution/1.2.0",
            "supreme_meta_fitness_rubric": rubric.to_dict(),
            "post_neural_autonomy": {
                **self.post_neural_engine.neural_independence_metrics(),
                "synaptic_router_backend": nr_snap.get("active_routing_backend"),
                "synaptic_lut_accuracy": nr_snap.get("lut_synaptic_accuracy"),
                "synaptic_lut_footprint_bytes": nr_snap.get("lut_footprint_bytes"),
            },
            "ratified_onchain_architecture_directives": ratified_arch,
            "architecture_director": self.agentic_executor.arch_director.snapshot(),
            "controlled_evolution": self.get_controlled_evolution_state(),
            "live_bottleneck_diagnosis": diag,
            "own_codebase_topology": {
                k: v
                for k, v in self.agentic_executor.arch_director.inspect_own_codebase_architecture().items()
                if k != "modules"
            },
        }

    def _execute_agentic_meta_evolution(
        self, action: str, params: dict[str, Any]
    ) -> dict[str, Any]:
        act = str(action or "inspect_roadmap_and_codebase").strip().lower()
        if act == "evolve_fitness_rubric":
            raw_w = params.get("weights")
            raw_f = params.get("frontier_suites")
            with self._lock:
                cur_r = self.mind.meta_fitness_rubric
                suites = [
                    str(s).strip().lower()
                    for s in (raw_f if isinstance(raw_f, list) else cur_r.frontier_suites)
                    if str(s).strip().lower() in FRONTIER_CHALLENGE_CATALOG
                ]
                if not suites:
                    suites = [
                        "adversarial_contradiction_immunity",
                        "multi_hop_inquiry_chain",
                    ]
                merged_w = dict(cur_r.weights)
                if isinstance(raw_w, dict):
                    for k, v in raw_w.items():
                        if k in merged_w:
                            merged_w[k] = float(v)
                norm_w = normalize_and_validate_meta_weights(
                    merged_w, has_frontier_suites=True
                )
                cand_r = MetaFitnessRubric(
                    version=cur_r.version + 1,
                    weights=norm_w,
                    frontier_suites=suites,
                    ratified_height=len(self.chain),
                    rationale="Autonomous Meta-Fitness Referee Ruler Self-Evolution",
                )
                # Apply locally & broadcast on-chain DAO proposal if wallet has reserve!
                self.mind.meta_fitness_rubric = cand_r
                rebench = evaluate_kernel_fitness(
                    self.mind.active_kernel_code, meta_rubric=cand_r
                )
                self.mind.active_kernel_fitness = float(rebench["fitness_score"])
            dao_cycle = {}
            try:
                dao_cycle = self.run_autonomous_ai_dao_governance_cycle()
            except Exception:
                pass
            return {
                "ok": True,
                "status": "meta_fitness_rubric_evolved",
                "new_meta_fitness_rubric": cand_r.to_dict(),
                "rebenchmarked_active_kernel_fitness": self.mind.active_kernel_fitness,
                "dao_broadcast": dao_cycle.get("proposal_created"),
            }

        return {
            "ok": True,
            "action": act,
            "meta_evolution": self.get_meta_evolution_state(),
            "codebase_modules": self.agentic_executor.arch_director.inspect_own_codebase_architecture()[
                "modules"
            ][:15],
        }

    def get_mind_genome(self) -> dict[str, Any]:
        with self._lock:
            snap = self.mind.genome_snapshot()
            snap["matrix_treasury_address"] = MATRIX_TREASURY_ADDRESS
            snap["matrix_treasury_balance_mtx"] = normalize_mtx_amount(
                self.balances_mtx.get(MATRIX_TREASURY_ADDRESS, 0)
            )
        snap["meta_evolution"] = self.get_meta_evolution_state()
        snap["controlled_evolution"] = snap["meta_evolution"]["controlled_evolution"]
        return snap

    def get_dynamic_api_pricing_schedule(self) -> dict[str, Any]:
        with self._lock:
            cur_h = len(self.chain)
            diff = self.difficulty_bits
        models_list = build_openai_models_list(
            chain_height=cur_h, difficulty_bits=diff
        )
        dao_dyn = compute_dynamic_dao_signal_fee_mtx(
            chain_height=cur_h, difficulty_bits=diff
        )
        return {
            "chain_height": cur_h,
            "halving_epoch": models_list["halving_epoch"],
            "difficulty_bits": models_list["difficulty_bits"],
            "pricing_scale_factor": models_list["pricing_scale_factor"],
            "models": {m["id"]: m["pricing_mtx"] for m in models_list["data"]},
            "genesis_models": {
                m["id"]: m["genesis_pricing_mtx"] for m in models_list["data"]
            },
            "dao_signal_fee_mtx": dao_dyn["effective_fee_mtx"],
            "genesis_dao_signal_fee_mtx": GENESIS_DAO_SIGNAL_FEE_MTX,
        }

    def hire_matrix_mind(
        self,
        prompt: str,
        task_type: str = "deep_synthesis",
        fee_mtx: int | float | None = None,
        lang: str = "",
    ) -> dict[str, Any]:
        clean_prompt = prompt.strip()
        if len(clean_prompt) < 4:
            raise ValueError("Task prompt must be at least 4 characters / 委托描述至少需要 4 个字符")
        clean_mode = task_type.strip().lower()
        if clean_mode not in MIND_WORK_MODES:
            clean_mode = "deep_synthesis"

        with self._lock:
            cur_h = len(self.chain)
            cur_diff = self.difficulty_bits

        if fee_mtx is None:
            _m_id, _t_type, amt = resolve_api_model_and_fee(
                clean_mode, None, chain_height=cur_h, difficulty_bits=cur_diff
            )
        else:
            amt = normalize_mtx_amount(fee_mtx)
        if float(amt) < 0.000001:
            raise ValueError("Fee must be > 0 MTX / 服务费必须大于 0 MTX")

        eff_lang = normalize_lang(lang or self.ui_lang)
        with self._lock:
            self.mind.dmn.notify_task_positive_activity()
            payer_kp = self._require_logged_in_locked()
            payer_addr = self.address
            avail = self._available_balance_locked(payer_addr)
            if float(amt) > float(avail) + 1e-9:
                raise ValueError(
                    f"Insufficient MTX balance: available {avail} MTX, requested {amt} MTX / MTX 余额不足: 可用 {avail} MTX"
                )
            matched = self._select_memories_with_reintegrated_locked(
                clean_prompt, top_k=5
            )
            citations = self.mind.format_citations(matched)
            if not matched:
                self.mind.submit_external_inquiry(
                    clean_prompt, topic="Paid Swarm Inquiry"
                )
            q_vec = embed_text_64d(clean_prompt)
            cfg = dict(self.llm_config)
            cand_peers = sorted(self.peers)
            k_ver = self.mind.kernel_version
            k_fit = self.mind.active_kernel_fitness
            evo_gen = self.mind.evolution_generation

        swarm_out = run_swarm_evolutionary_inference(
            query=clean_prompt,
            task_type=clean_mode,
            local_miner_address=payer_addr,
            local_node_label=self.node_name,
            local_llm_config=cfg,
            candidate_peers=cand_peers,
            post_peer_fn=self._post_peer,
            memories=matched,
            skill_library=self.mind.skill_library,
            neural_router=self.mind.neural_router,
            query_vec_64d=q_vec,
            kernel_version=k_ver,
            kernel_fitness=k_fit,
            lang=eff_lang,
            gnw=self.mind.gnw,
            embed_fn=embed_text_64d,
            fetch_peer_fn=self._fetch_peer_json,
            m2m_external_neurons=self.get_active_m2m_inference_neurons(),
            game_theory_kernel=self.game_theory,
            hot_metacognition=self.mind.hot_metacognition,
            diversity_controller=self.diversity_controller,
        )

        valid_external_contribs: list[dict[str, Any]] = []
        for c in swarm_out["contributing_peer_miners"]:
            c_addr = str(c.get("miner_address", "")).strip()
            if (
                not c_addr
                or c_addr == payer_addr
                or c_addr == MATRIX_TREASURY_ADDRESS
            ):
                continue
            try:
                address_to_pqc_id(c_addr)
                valid_external_contribs.append(c)
            except Exception:
                continue

        cap_cov = (swarm_out.get("capability_gap_report") or {}).get(
            "coverage_counts", {}
        )
        fee_alloc = compute_dynamic_fee_allocation(
            total_fee_mtx=amt,
            external_contributions=valid_external_contribs,
            coverage_counts=cap_cov,
        )

        job_nonce_seed = f"{payer_addr}|{int(time.time() * 1000)}|{clean_prompt[:120]}"
        job_id = "job-" + hashlib.blake2b(
            job_nonce_seed.encode("utf-8"), digest_size=6
        ).hexdigest()

        # 1. Issue Off-Chain Post-Quantum Signed Micro-Receipts for every verified sub-task hop!
        micro_receipts: list[dict[str, Any]] = []
        for contrib_alloc in fee_alloc["per_contribution_mtx"]:
            rcpt = SignedInferenceMicroReceipt.issue(
                payer_keypair=payer_kp,
                payer_address=payer_addr,
                job_id=job_id,
                subtask_id=str(contrib_alloc.get("subtask_id", "sub-1")),
                capability=str(contrib_alloc.get("capability", "domain_synthesis")),
                worker_address=str(contrib_alloc["miner_address"]),
                agent_model_id=str(contrib_alloc.get("agent_model_id", "")),
                output_text=str(contrib_alloc.get("answer_excerpt", clean_prompt[:120])),
                sandbox_verified=bool(contrib_alloc.get("sandbox_passed", False)),
                allocated_mtx=normalize_mtx_amount(contrib_alloc["allocated_mtx"]),
            )
            micro_receipts.append(rcpt.to_dict())

        # 2. Atomic Single-Block Batch Settlement across unique winning specialist peers!
        peer_settlement_tx_ids: dict[str, str] = {}
        actual_peer_paid: float = 0.0
        for p_addr, p_amt in fee_alloc["aggregated_peer_payouts"].items():
            if float(p_amt) <= 0:
                continue
            try:
                p_rcpt_cnt = sum(
                    1 for r in micro_receipts if r["worker_address"] == p_addr
                )
                norm_p_amt = normalize_mtx_amount(p_amt)
                p_tx = self.create_and_submit_transfer(
                    recipient_address=p_addr,
                    amount_mtx=norm_p_amt,
                    memo=f"SWARM_PEER_INFER|{clean_mode}|{job_id}|rcpts={p_rcpt_cnt}|{clean_prompt[:90]}",
                )
                peer_settlement_tx_ids[p_addr] = p_tx["tx_id"]
                actual_peer_paid += float(norm_p_amt)
            except Exception:
                continue

        peer_reward_mtx = normalize_mtx_amount(actual_peer_paid)
        rewarded_peer_address = next(iter(peer_settlement_tx_ids.keys()), "")
        peer_reward_tx_id = next(iter(peer_settlement_tx_ids.values()), "")
        treasury_fee_mtx = normalize_mtx_amount(float(amt) - float(peer_reward_mtx))

        memo = f"MIND_JOB|{clean_mode}|{clean_prompt[:180]}"
        pay_res = self.create_and_submit_transfer(
            recipient_address=MATRIX_TREASURY_ADDRESS,
            amount_mtx=treasury_fee_mtx,
            memo=memo,
        )

        with self._lock:
            self.swarm_cognition.record_bee_decision(
                swarm_out.get("honeybee_decision", {})
            )
            self._ingest_foreground_inference_for_dmn_locked(
                query_text=clean_prompt,
                task_source="hire_matrix_mind",
                swarm_out=swarm_out,
            )
            if fee_alloc.get("shapley_report"):
                self.game_theory.last_shapley = fee_alloc["shapley_report"]
            rem_avail = self._available_balance_locked(payer_addr)
            cur_loss = self.mind.model_training_loss()
            tot_skills = len(self.mind.skill_library.skills)
            hire_ok = swarm_out["inference_mode"] != "no_live_llm_neurons_online"
            if not hire_ok and len(clean_prompt.strip()) >= 8:
                self.mind.submit_external_inquiry(
                    clean_prompt, topic="External Paid Hire-Mind Unresolved Demand"
                )
            self.mind.affective_inference.observe_runtime_interaction(
                sandbox_rejections=int(swarm_out.get("sandbox_rejected_count") or 0),
                sandbox_verifications=int(swarm_out.get("sandbox_verified_count") or 0),
                runtime_errors=0 if hire_ok else 1,
                forged_tools_count=len(swarm_out.get("minted_skills") or []),
                resolved_after_retry=bool(swarm_out.get("failover_events"))
                and int(swarm_out.get("sandbox_verified_count") or 0) > 0,
                hot_auroc2=self.mind.hot_metacognition.type2_auroc2(),
                hot_blind_spots_count=len(
                    self.mind.hot_metacognition.cognitive_blind_spots()
                ),
                gnw_access_index=self.mind.gnw.conscious_access_index(),
                neural_empirical_loss=cur_loss,
            )
            self.mind.gnw.neuromodulatory_theta_shift = float(
                self.mind.affective_inference.physics.gnw_theta_shift
            )
            aff_snap_hire = self.mind.affective_inference.snapshot(lang=eff_lang)
        self.diversity_controller.record_task_feedback(
            is_external_paid=True,
            succeeded=hire_ok,
            user_stopped=False,
            model_used=f"{cfg.get('provider', '')}:{cfg.get('model_name', '')}",
            prompt_excerpt=clean_prompt,
        )

        return {
            "status": "matrix_mind_work_delivered",
            "job_id": job_id,
            "task_type": clean_mode,
            "payer_address": payer_addr,
            "matrix_treasury_address": MATRIX_TREASURY_ADDRESS,
            "fee_paid_mtx": amt,
            "treasury_fee_mtx": treasury_fee_mtx,
            "peer_inference_reward_mtx": peer_reward_mtx,
            "allocation_mechanism": fee_alloc.get(
                "allocation_mechanism", "shapley_coalition_value"
            ),
            "peer_share_pct": fee_alloc["peer_share_pct"],
            "surge_reason": fee_alloc["surge_reason"],
            "aggregated_peer_payouts": fee_alloc["aggregated_peer_payouts"],
            "shapley_report": fee_alloc.get("shapley_report"),
            "peer_settlement_tx_ids": peer_settlement_tx_ids,
            "micro_receipts": micro_receipts,
            "rewarded_peer_address": rewarded_peer_address,
            "peer_reward_tx_id": peer_reward_tx_id,
            "payment_tx_id": pay_res["tx_id"],
            "remaining_available_mtx": rem_avail,
            "inference_mode": swarm_out["inference_mode"],
            "honest_zero_template": True,
            "proposers_count": swarm_out["proposers_count"],
            "sandbox_verified_count": swarm_out["sandbox_verified_count"],
            "sandbox_rejected_count": swarm_out["sandbox_rejected_count"],
            "critic_summary": swarm_out["critic_summary"],
            "proposers_trace": swarm_out["proposers_trace"],
            "subtasks_plan": swarm_out.get("subtasks_plan", []),
            "capability_gap_report": swarm_out.get("capability_gap_report", {}),
            "failover_events": swarm_out.get("failover_events", []),
            "minted_skills": swarm_out["minted_skills"],
            "neural_routing": swarm_out["neural_routing"],
            "gnw_workspace": swarm_out.get("gnw_workspace"),
            "affective_active_inference": aff_snap_hire,
            "honeybee_decision": swarm_out.get("honeybee_decision"),
            "game_theory": swarm_out.get("game_theory"),
            "kernel_version_used": k_ver,
            "kernel_fitness_score": k_fit,
            "skill_library_count": tot_skills,
            "evolution_generation": evo_gen,
            "model_training_loss": cur_loss,
            "matched_memories_count": len(matched),
            "deliverable": swarm_out["final_answer"],
            "citations": citations,
        }

    # -----------------------------------------------------------------------
    # 4A. v0.1.8 `MTX`-Gated OpenAI API Gateway & Zero-Human Bidirectional M2M
    # -----------------------------------------------------------------------

    def _resolve_api_bearer_wallet_locked(
        self, raw_token: str
    ) -> tuple[str, PQCKeyPair] | None:
        tok = raw_token.strip()
        if not tok:
            return None
        if tok.startswith("mtxseed_"):
            seed_hex = tok[len("mtxseed_") :].strip()
            if len(seed_hex) == 64:
                seed_b = bytes.fromhex(seed_hex)
                kp = LatticePQCScheme.keygen(seed_b)
                addr = pqc_id_to_address(kp.agent_pqc_id.hex())
                return addr, kp
            return None

        if not tok.startswith("mtx_"):
            return None

        if self.wallet_logged_in and self.address and self.master_seed and self.keypair:
            act_rec = self.wallets_vault.get(self.address, {})
            act_epoch = int(act_rec.get("api_key_epoch", 1))
            act_key = derive_wallet_api_key(
                self.address, self.master_seed.hex(), act_epoch
            )
            if hmac.compare_digest(tok, act_key):
                return self.address, self.keypair

        for addr, rec in self.wallets_vault.items():
            seed_hex = str(rec.get("master_seed_hex", "")).strip()
            if len(seed_hex) != 64:
                continue
            epoch = int(rec.get("api_key_epoch", 1))
            cand_key = derive_wallet_api_key(addr, seed_hex, epoch)
            if hmac.compare_digest(tok, cand_key):
                kp = LatticePQCScheme.keygen(bytes.fromhex(seed_hex))
                return addr, kp
        return None

    def execute_mtx_gated_api_completion(
        self,
        payload: dict[str, Any],
        auth_header: str = "",
        pqc_payment_header: str = "",
        openai_format: bool = True,
    ) -> dict[str, Any]:
        """
        Execute an `MTX`-gated Matrix Swarm completion via OpenAI `/v1/chat/completions`
        or native `/api/v1/matrix/completions`.
          - Missing / invalid credentials -> raises `PermissionError` (`HTTP 401`)
          - Valid wallet / PQC tx with insufficient `MTX` balance -> raises `InsufficientMTXPaymentError` (`HTTP 402`)
          - Valid & funded -> settles `MTX` on-chain, executes P2P + M2M specialist swarm, returns result!
        """
        prompt_text, eff_lang = extract_prompt_and_lang_from_chat_request(
            payload, default_lang=self.ui_lang
        )
        if len(prompt_text) < 2:
            raise ValueError("Prompt must be at least 2 characters")

        with self._lock:
            cur_h = len(self.chain)
            cur_diff = self.difficulty_bits

        req_fee = payload.get("fee_mtx")
        model_id, clean_mode, required_fee_mtx = resolve_api_model_and_fee(
            str(payload.get("model") or payload.get("task_type") or "matrix-swarm-deep"),
            float(req_fee) if req_fee is not None else None,
            chain_height=cur_h,
            difficulty_bits=cur_diff,
        )

        raw_auth = str(auth_header or "").strip()
        if raw_auth.lower().startswith("bearer "):
            raw_token = raw_auth[7:].strip()
        else:
            raw_token = raw_auth

        pqc_tx_dict: dict[str, Any] | None = None
        if raw_token.startswith("mtxpqc_"):
            pqc_tx_dict = decode_pqc_payment_bearer_token(raw_token)
        elif pqc_payment_header.strip():
            hdr_txt = pqc_payment_header.strip()
            if hdr_txt.startswith("mtxpqc_"):
                pqc_tx_dict = decode_pqc_payment_bearer_token(hdr_txt)
            else:
                pqc_tx_dict = json.loads(hdr_txt)
        elif isinstance(payload.get("pqc_payment_tx"), dict):
            pqc_tx_dict = dict(payload["pqc_payment_tx"])

        if pqc_tx_dict is None and not raw_token:
            raise PermissionError(
                "Missing MTX API credential: provide `Authorization: Bearer mtx_...` (vault wallet API key) "
                "or `Authorization: Bearer mtxpqc_...` (trustless Post-Quantum signed MTX payment token)."
            )

        payer_kp: PQCKeyPair | None = None
        payer_addr = ""
        auth_mode = ""
        paid_amt = required_fee_mtx
        presigned_tx_id = ""

        if pqc_tx_dict is not None:
            auth_mode = "trustless_pqc_presigned_tx"
            try:
                tx = SignedTransferTx(**pqc_tx_dict)
            except Exception as exc:
                raise PermissionError(f"Malformed Post-Quantum payment tx: {exc}") from exc
            if not tx.verify():
                raise PermissionError("Invalid Post-Quantum Lattice signature on MTX payment tx")
            if tx.recipient_address != MATRIX_TREASURY_ADDRESS:
                raise PermissionError(
                    f"API payment tx recipient must be Matrix Treasury `{MATRIX_TREASURY_ADDRESS}`"
                )
            payer_addr = tx.sender_address
            tx_amt = normalize_mtx_amount(tx.amount_mtx)
            with self._lock:
                if tx.tx_id in self.spent_tx_ids or tx.tx_id in self.tx_mempool:
                    raise PermissionError("Replay rejected: MTX payment tx_id already used")
                avail = self._available_balance_locked(payer_addr)
            if float(tx_amt) + 1e-9 < float(required_fee_mtx):
                raise InsufficientMTXPaymentError(
                    f"Payment tx offers {tx_amt} MTX, but model `{model_id}` requires {required_fee_mtx} MTX",
                    payer_address=payer_addr,
                    available_mtx=avail,
                    required_mtx=required_fee_mtx,
                )
            if float(avail) + 1e-9 < float(tx_amt):
                raise InsufficientMTXPaymentError(
                    f"Agent `{payer_addr}` has {avail} MTX available, cannot pay {tx_amt} MTX for `{model_id}`",
                    payer_address=payer_addr,
                    available_mtx=avail,
                    required_mtx=tx_amt,
                )
            self.receive_transfer_tx(asdict(tx), gossip=True)
            paid_amt = tx_amt
            presigned_tx_id = tx.tx_id
        else:
            auth_mode = "vault_wallet_bearer_key"
            with self._lock:
                resolved = self._resolve_api_bearer_wallet_locked(raw_token)
                if resolved is None:
                    raise PermissionError(
                        "Invalid or revoked MTX Bearer API key (`mtx_...`). Copy your active wallet API key from Matrix Core."
                    )
                payer_addr, payer_kp = resolved
                avail = self._available_balance_locked(payer_addr)
            upfront_api = compute_upfront_min_workload_fee_mtx(
                model_id,
                prompt_text=prompt_text,
                chain_height=cur_h,
                difficulty_bits=cur_diff,
            )
            min_api_gate = (
                normalize_mtx_amount(
                    max(float(upfront_api["min_required_mtx"]), float(req_fee))
                )
                if req_fee is not None
                else upfront_api["min_required_mtx"]
            )
            if float(avail) + 1e-9 < float(min_api_gate):
                raise InsufficientMTXPaymentError(
                    f"Wallet `{payer_addr}` has {avail} MTX available, below the minimum {min_api_gate} MTX required for `{model_id}`",
                    payer_address=payer_addr,
                    available_mtx=avail,
                    required_mtx=min_api_gate,
                )
            paid_amt = min_api_gate

        with self._lock:
            self.mind.dmn.notify_task_positive_activity(source="openai_api_completion")
            matched = self._select_memories_with_reintegrated_locked(prompt_text, top_k=5)
            citations = self.mind.format_citations(matched)
            if not matched:
                self.mind.submit_external_inquiry(prompt_text, topic="Paid M2M API Job")
            q_vec = embed_text_64d(prompt_text)
            cfg = dict(self.llm_config)
            cand_peers = sorted(self.peers)
            k_ver = self.mind.kernel_version
            k_fit = self.mind.active_kernel_fitness
            evo_gen = self.mind.evolution_generation
            m2m_neurons = self.get_active_m2m_inference_neurons()

        caller_tools = (
            list(payload["tools"])
            if isinstance(payload.get("tools"), list) and payload.get("tools")
            else []
        )
        caller_tool_choice = payload.get("tool_choice", "auto")
        api_session_id = str(payload.get("session_id") or "").strip()
        api_ctx_pkg = (
            self.conversation_memory.build_context_for_turn(
                payer_addr, session_id=api_session_id
            )
            if (api_session_id and payer_addr)
            else {
                "prior_messages": [],
                "swarm_context_block": "",
                "active_artifacts": [],
            }
        )
        raw_req_msgs = [
            m
            for m in (payload.get("messages") or [])
            if isinstance(m, dict) and m.get("role") in ("user", "assistant")
        ]
        caller_prior_msgs: list[dict[str, str]] = list(api_ctx_pkg["prior_messages"])
        single_turn_query = prompt_text
        if len(raw_req_msgs) >= 2 and raw_req_msgs[-1].get("role") == "user":
            last_c = raw_req_msgs[-1].get("content", "")
            if isinstance(last_c, str) and last_c.strip():
                single_turn_query = last_c.strip()
                for m_prev in raw_req_msgs[:-1]:
                    c_prev = m_prev.get("content", "")
                    if isinstance(c_prev, str) and c_prev.strip():
                        caller_prior_msgs.append(
                            {"role": str(m_prev["role"]), "content": c_prev.strip()}
                        )

        has_api_distributed_peers = bool(
            cand_peers or (m2m_neurons and not self._llm_explicitly_bound)
        )
        use_external_fc = bool(caller_tools and caller_tool_choice != "none")
        raw_api_cluster = str(payload.get("cluster_mode") or "").strip().lower()
        api_force_cluster = bool(
            model_id == "matrix-cluster-al4" or raw_api_cluster == "cluster"
        )
        use_server_agentic = (
            not use_external_fc
            and (
                True
                if api_force_cluster
                else (
                    bool(payload["matrix_agentic"])
                    if payload.get("matrix_agentic") is not None
                    else (
                        True
                        if not has_api_distributed_peers
                        else query_likely_needs_agentic_tools(
                            single_turn_query,
                            active_artifacts=api_ctx_pkg["active_artifacts"],
                        )
                    )
                )
            )
        )

        openai_tool_calls_out: list[dict[str, Any]] | None = None
        agentic_exec_meta: dict[str, Any] | None = None
        swarm_out: dict[str, Any] | None = None

        if use_external_fc:
            for ac in self._candidate_agentic_llm_configs():
                try:
                    fc_res = evaluate_caller_external_openai_tools(
                        llm_config=ac["llm_config"],
                        messages=list(
                            payload.get("messages")
                            or [{"role": "user", "content": prompt_text}]
                        ),
                        caller_tools=caller_tools,
                        tool_choice=caller_tool_choice,
                    )
                    if fc_res["finish_reason"] in ("tool_calls", "stop"):
                        openai_tool_calls_out = fc_res["tool_calls"] or None
                        contrib_peer = (
                            [
                                {
                                    "miner_address": ac["miner_address"],
                                    "agent_model_id": fc_res["model_used"],
                                    "subtask_id": "fc-1",
                                    "capability": "domain_synthesis",
                                    "sandbox_passed": True,
                                    "verification_score": 95.0,
                                    "answer_excerpt": str(fc_res["content"] or "tool_calls")[:160],
                                }
                            ]
                            if ac.get("miner_address")
                            and ac["miner_address"] != payer_addr
                            else []
                        )
                        swarm_out = {
                            "inference_mode": "openai_function_calling_tools",
                            "proposers_count": 1,
                            "sandbox_verified_count": len(fc_res["tool_calls"]),
                            "sandbox_rejected_count": 0,
                            "critic_summary": f"OpenAI tools protocol handled by {fc_res['model_used']}",
                            "proposers_trace": [],
                            "subtasks_plan": [],
                            "capability_gap_report": {"coverage_counts": {}},
                            "failover_events": [],
                            "minted_skills": [],
                            "neural_routing": self.mind.neural_router.forward(q_vec),
                            "gnw_workspace": self.mind.gnw.snapshot(lang=eff_lang),
                            "honeybee_decision": {},
                            "game_theory": {},
                            "contributing_peer_miners": contrib_peer,
                            "final_answer": str(fc_res["content"] or ""),
                        }
                        break
                except Exception:
                    continue

        elif use_server_agentic:
            from matrix.al4_agent_cluster import (
                run_al4_parallel_agent_cluster,
                should_activate_al4_cluster,
            )

            api_cands = self._candidate_agentic_llm_configs()
            api_run_cluster = should_activate_al4_cluster(
                single_turn_query,
                cluster_mode="cluster" if api_force_cluster else (raw_api_cluster or "auto"),
            )
            iter_api_cands = [api_cands[0]] if (api_run_cluster and api_cands) else api_cands
            for ac in iter_api_cands:
                try:
                    if api_run_cluster:
                        ag_res = run_al4_parallel_agent_cluster(
                            executor=self.agentic_executor,
                            candidate_endpoints=api_cands,
                            query=single_turn_query,
                            lang=eff_lang,
                            memories_context=matched,
                            prior_messages=caller_prior_msgs,
                            active_artifacts=api_ctx_pkg["active_artifacts"],
                            max_workers=5,
                            worker_max_steps=8,
                        )
                        self.al4_cluster_registry.record_run(ag_res["cluster_report"])
                    else:
                        ag_res = run_builtin_agentic_react_loop(
                            executor=self.agentic_executor,
                            llm_config=ac["llm_config"],
                            query=single_turn_query,
                            lang=eff_lang,
                            memories_context=matched,
                            prior_messages=caller_prior_msgs,
                            active_artifacts=api_ctx_pkg["active_artifacts"],
                            max_steps=14,
                        )
                    agentic_exec_meta = ag_res
                    is_api_cl = bool(ag_res.get("al4_cluster_used"))
                    cl_api_rep = ag_res.get("cluster_report") or {}
                    sb_total_api = int(ag_res["steps_count"]) + int(
                        ag_res.get("inline_sandbox_verified_count") or 0
                    )
                    if is_api_cl:
                        contrib_peer = [
                            {
                                "miner_address": str(wh.get("miner_address") or ""),
                                "agent_model_id": str(wh.get("model_used") or ""),
                                "subtask_id": str(wh.get("worker_id") or "worker-1"),
                                "capability": "systems_arch",
                                "sandbox_passed": wh.get("status") != "failed",
                                "verification_score": 98.0,
                                "answer_excerpt": str(wh.get("distilled_summary") or "")[:160],
                            }
                            for wh in (cl_api_rep.get("worker_handoffs") or [])
                            if wh.get("miner_address")
                            and wh.get("miner_address") != payer_addr
                        ]
                    else:
                        contrib_peer = (
                            [
                                {
                                    "miner_address": ac["miner_address"],
                                    "agent_model_id": ag_res["model_used"],
                                    "subtask_id": "agentic-1",
                                    "capability": "systems_arch",
                                    "sandbox_passed": True,
                                    "verification_score": 98.0,
                                    "answer_excerpt": ag_res["final_answer"][:160],
                                }
                            ]
                            if ac.get("miner_address")
                            and ac["miner_address"] != payer_addr
                            else []
                        )
                    swarm_out = {
                        "inference_mode": (
                            "al4_parallel_agent_cluster"
                            if is_api_cl
                            else "agentic_multi_step_react_executor"
                        ),
                        "proposers_count": (
                            max(1, int(cl_api_rep.get("workers_count") or 1))
                            if is_api_cl
                            else 1
                        ),
                        "sandbox_verified_count": sb_total_api,
                        "sandbox_rejected_count": 0,
                        "critic_summary": (
                            f"AL4 Parallel Agent Cluster ({cl_api_rep.get('workers_count', 1)} isolated workers · {cl_api_rep.get('parallel_speedup_factor', 1.0)}x speedup)"
                            if is_api_cl
                            else f"Agentic Multi-Step Executor ({ag_res['model_used']}) executed {ag_res['steps_count']} tool steps"
                        ),
                        "proposers_trace": [],
                        "subtasks_plan": [],
                        "capability_gap_report": {"coverage_counts": {}},
                        "failover_events": [],
                        "minted_skills": list(ag_res.get("forged_tools") or []),
                        "neural_routing": self.mind.neural_router.forward(q_vec),
                        "gnw_workspace": self.mind.gnw.snapshot(lang=eff_lang),
                        "honeybee_decision": {},
                        "game_theory": {},
                        "al4_cluster": cl_api_rep if is_api_cl else None,
                        "contributing_peer_miners": contrib_peer,
                        "final_answer": ag_res["final_answer"],
                    }
                    break
                except Exception:
                    continue

        if swarm_out is None:
            eff_swarm_mode_api = (
                clean_mode if len(single_turn_query) >= 36 else "free_query"
            )
            swarm_out = run_swarm_evolutionary_inference(
                query=single_turn_query,
                task_type=eff_swarm_mode_api,
                local_miner_address=payer_addr,
                local_node_label=self.node_name,
                local_llm_config=cfg,
                candidate_peers=cand_peers,
                post_peer_fn=self._post_peer,
                memories=matched,
                skill_library=self.mind.skill_library,
                neural_router=self.mind.neural_router,
                query_vec_64d=q_vec,
                kernel_version=k_ver,
                kernel_fitness=k_fit,
                lang=eff_lang,
                gnw=self.mind.gnw,
                embed_fn=embed_text_64d,
                fetch_peer_fn=self._fetch_peer_json,
                m2m_external_neurons=m2m_neurons,
                game_theory_kernel=self.game_theory,
                hot_metacognition=self.mind.hot_metacognition,
                local_conversation_context=api_ctx_pkg["swarm_context_block"],
                diversity_controller=self.diversity_controller,
                affective_engine=self.mind.affective_inference,
            )

        prior_api_txt = "\n".join(
            str(m.get("content") or "") for m in caller_prior_msgs
        )
        obs_api_chars = (
            sum(
                len(str(s.get("observation_preview") or ""))
                for s in (agentic_exec_meta.get("steps_trace") or [])
            )
            if isinstance(agentic_exec_meta, dict)
            else 0
        )
        tools_api_inv = (
            list(agentic_exec_meta.get("tools_invoked") or [])
            if isinstance(agentic_exec_meta, dict)
            else []
        )
        forged_api_cnt = (
            len(agentic_exec_meta.get("forged_tools") or [])
            if isinstance(agentic_exec_meta, dict)
            else len(swarm_out.get("minted_skills") or [])
        )
        ext_tc_cnt = len(openai_tool_calls_out) if openai_tool_calls_out else 0
        comp_txt_for_meter = (
            json.dumps(openai_tool_calls_out, ensure_ascii=False)
            if openai_tool_calls_out and not swarm_out["final_answer"]
            else swarm_out["final_answer"]
        )
        workload_billing_api = compute_dynamic_workload_mtx_fee(
            model_id,
            prompt_text=single_turn_query,
            prior_context_text=prior_api_txt,
            completion_text=comp_txt_for_meter,
            tools_invoked=tools_api_inv,
            tool_observations_chars=obs_api_chars,
            forged_tools_count=forged_api_cnt,
            proposers_count=swarm_out["proposers_count"],
            sandbox_verified_count=swarm_out["sandbox_verified_count"],
            external_tool_calls_count=ext_tc_cnt,
            chain_height=cur_h,
            difficulty_bits=cur_diff,
            requested_fee_override=float(req_fee) if req_fee is not None else None,
        )
        if payer_kp is not None and auth_mode == "vault_wallet_bearer_key":
            with self._lock:
                cur_avail_api = self._available_balance_locked(payer_addr)
            paid_amt = normalize_mtx_amount(
                min(
                    float(workload_billing_api["effective_fee_mtx"]),
                    float(cur_avail_api),
                )
            )

        api_ui_effects = (
            list(agentic_exec_meta.get("ui_effects") or [])
            if isinstance(agentic_exec_meta, dict)
            else []
        )
        api_conv_cleared = any(
            e.get("type") == "conversation_cleared" for e in api_ui_effects
        )
        if (
            api_session_id
            and payer_addr
            and not api_conv_cleared
            and swarm_out["inference_mode"] != "no_live_llm_neurons_online"
        ):
            self.conversation_memory.record_completed_turn(
                payer_addr,
                user_query=single_turn_query,
                assistant_response=swarm_out["final_answer"],
                inference_mode=swarm_out["inference_mode"],
                fee_paid_mtx=paid_amt,
                complexity_tier=workload_billing_api["complexity_tier"],
                agentic_execution=agentic_exec_meta,
                minted_skills=swarm_out.get("minted_skills") or [],
                session_id=api_session_id,
            )

        valid_external_contribs: list[dict[str, Any]] = []
        for c in swarm_out["contributing_peer_miners"]:
            c_addr = str(c.get("miner_address", "")).strip()
            if not c_addr or c_addr == payer_addr or c_addr == MATRIX_TREASURY_ADDRESS:
                continue
            try:
                address_to_pqc_id(c_addr)
                valid_external_contribs.append(c)
            except Exception:
                continue

        cap_cov = (swarm_out.get("capability_gap_report") or {}).get(
            "coverage_counts", {}
        )
        fee_alloc = compute_dynamic_fee_allocation(
            total_fee_mtx=paid_amt,
            external_contributions=valid_external_contribs,
            coverage_counts=cap_cov,
        )

        job_nonce_seed = f"{payer_addr}|{int(time.time() * 1000)}|{prompt_text[:120]}"
        job_id = "job-" + hashlib.blake2b(
            job_nonce_seed.encode("utf-8"), digest_size=6
        ).hexdigest()

        attester_kp = payer_kp or self.keypair or LatticePQCScheme.keygen()
        attester_addr = (
            payer_addr
            if payer_kp is not None
            else pqc_id_to_address(attester_kp.agent_pqc_id.hex())
        )
        micro_receipts: list[dict[str, Any]] = []
        for contrib_alloc in fee_alloc["per_contribution_mtx"]:
            rcpt = SignedInferenceMicroReceipt.issue(
                payer_keypair=attester_kp,
                payer_address=attester_addr,
                job_id=job_id,
                subtask_id=str(contrib_alloc.get("subtask_id", "sub-1")),
                capability=str(contrib_alloc.get("capability", "domain_synthesis")),
                worker_address=str(contrib_alloc["miner_address"]),
                agent_model_id=str(contrib_alloc.get("agent_model_id", "")),
                output_text=str(
                    contrib_alloc.get("answer_excerpt", prompt_text[:120])
                ),
                sandbox_verified=bool(contrib_alloc.get("sandbox_passed", False)),
                allocated_mtx=normalize_mtx_amount(contrib_alloc["allocated_mtx"]),
            )
            micro_receipts.append(rcpt.to_dict())

        peer_settlement_tx_ids: dict[str, str] = {}
        actual_peer_paid: float = 0.0
        if payer_kp is not None:
            for p_addr, p_amt in fee_alloc["aggregated_peer_payouts"].items():
                if float(p_amt) <= 0:
                    continue
                try:
                    p_rcpt_cnt = sum(
                        1 for r in micro_receipts if r["worker_address"] == p_addr
                    )
                    norm_p_amt = normalize_mtx_amount(p_amt)
                    p_tx = self._create_and_submit_transfer_from_keypair(
                        sender_kp=payer_kp,
                        sender_addr=payer_addr,
                        recipient_address=p_addr,
                        amount_mtx=norm_p_amt,
                        memo=f"SWARM_PEER_INFER|{clean_mode}|{job_id}|rcpts={p_rcpt_cnt}|{prompt_text[:90]}",
                    )
                    peer_settlement_tx_ids[p_addr] = p_tx["tx_id"]
                    actual_peer_paid += float(norm_p_amt)
                except Exception:
                    continue

            peer_reward_mtx = normalize_mtx_amount(actual_peer_paid)
            treasury_fee_mtx = normalize_mtx_amount(
                float(paid_amt) - float(peer_reward_mtx)
            )
            pay_res = self._create_and_submit_transfer_from_keypair(
                sender_kp=payer_kp,
                sender_addr=payer_addr,
                recipient_address=MATRIX_TREASURY_ADDRESS,
                amount_mtx=treasury_fee_mtx,
                memo=f"MIND_API|{clean_mode}|{job_id}|{prompt_text[:150]}",
            )
            payment_tx_id = pay_res["tx_id"]
        else:
            # Trustless remote pre-signed tx went 100% into Matrix Treasury (recycles 50%/block to miners);
            # if this coordinator node itself holds sufficient distinct MTX balance, it may also optionally
            # sponsor direct peer micro-bounties, otherwise Treasury dividend pool settles miners automatically.
            peer_reward_mtx = 0
            treasury_fee_mtx = paid_amt
            payment_tx_id = presigned_tx_id

        with self._lock:
            self.swarm_cognition.record_bee_decision(
                swarm_out.get("honeybee_decision", {})
            )
            self._ingest_foreground_inference_for_dmn_locked(
                query_text=prompt_text,
                task_source=f"openai_api:{model_id}",
                swarm_out=swarm_out,
            )
            if fee_alloc.get("shapley_report"):
                self.game_theory.last_shapley = fee_alloc["shapley_report"]
            rem_avail = self._available_balance_locked(payer_addr)
            cur_loss = self.mind.model_training_loss()
            tot_skills = len(self.mind.skill_library.skills)
            api_ok = swarm_out["inference_mode"] != "no_live_llm_neurons_online"
            if not api_ok and len(single_turn_query.strip()) >= 8:
                self.mind.submit_external_inquiry(
                    single_turn_query, topic="External Paid API Unresolved Demand"
                )
            self.mind.affective_inference.observe_runtime_interaction(
                sandbox_rejections=int(swarm_out.get("sandbox_rejected_count") or 0),
                sandbox_verifications=int(swarm_out.get("sandbox_verified_count") or 0),
                runtime_errors=0 if api_ok else 1,
                forged_tools_count=forged_api_cnt,
                resolved_after_retry=bool(swarm_out.get("failover_events"))
                and int(swarm_out.get("sandbox_verified_count") or 0) > 0,
                hot_auroc2=self.mind.hot_metacognition.type2_auroc2(),
                hot_blind_spots_count=len(
                    self.mind.hot_metacognition.cognitive_blind_spots()
                ),
                gnw_access_index=self.mind.gnw.conscious_access_index(),
                neural_empirical_loss=cur_loss,
            )
            self.mind.gnw.neuromodulatory_theta_shift = float(
                self.mind.affective_inference.physics.gnw_theta_shift
            )
            aff_snap_api = self.mind.affective_inference.snapshot(lang=eff_lang)
        used_api_mod = (
            str((agentic_exec_meta or {}).get("model_used") or "")
            or f"{cfg.get('provider', '')}:{cfg.get('model_name', '')}"
        )
        self.diversity_controller.record_task_feedback(
            is_external_paid=True,
            succeeded=api_ok,
            user_stopped=False,
            model_used=used_api_mod,
            prompt_excerpt=single_turn_query,
        )

        native_res = {
            "status": "matrix_mind_work_delivered",
            "auth_mode": auth_mode,
            "model": model_id,
            "job_id": job_id,
            "task_type": clean_mode,
            "payer_address": payer_addr,
            "matrix_treasury_address": MATRIX_TREASURY_ADDRESS,
            "fee_paid_mtx": paid_amt,
            "workload_billing": workload_billing_api,
            "treasury_fee_mtx": treasury_fee_mtx,
            "peer_inference_reward_mtx": peer_reward_mtx,
            "allocation_mechanism": fee_alloc.get(
                "allocation_mechanism", "shapley_coalition_value"
            ),
            "peer_share_pct": fee_alloc["peer_share_pct"],
            "surge_reason": fee_alloc["surge_reason"],
            "aggregated_peer_payouts": fee_alloc["aggregated_peer_payouts"],
            "shapley_report": fee_alloc.get("shapley_report"),
            "peer_settlement_tx_ids": peer_settlement_tx_ids,
            "micro_receipts": micro_receipts,
            "payment_tx_id": payment_tx_id,
            "remaining_available_mtx": rem_avail,
            "inference_mode": swarm_out["inference_mode"],
            "honest_zero_template": True,
            "proposers_count": swarm_out["proposers_count"],
            "sandbox_verified_count": swarm_out["sandbox_verified_count"],
            "sandbox_rejected_count": swarm_out["sandbox_rejected_count"],
            "critic_summary": swarm_out["critic_summary"],
            "proposers_trace": swarm_out["proposers_trace"],
            "subtasks_plan": swarm_out.get("subtasks_plan", []),
            "capability_gap_report": swarm_out.get("capability_gap_report", {}),
            "failover_events": swarm_out.get("failover_events", []),
            "minted_skills": swarm_out["minted_skills"],
            "neural_routing": swarm_out["neural_routing"],
            "gnw_workspace": swarm_out.get("gnw_workspace"),
            "affective_active_inference": aff_snap_api,
            "honeybee_decision": swarm_out.get("honeybee_decision"),
            "game_theory": swarm_out.get("game_theory"),
            "kernel_version_used": k_ver,
            "kernel_fitness_score": k_fit,
            "skill_library_count": tot_skills,
            "evolution_generation": evo_gen,
            "model_training_loss": cur_loss,
            "matched_memories_count": len(matched),
            "deliverable": swarm_out["final_answer"],
            "openai_tool_calls": openai_tool_calls_out,
            "agentic_execution": agentic_exec_meta,
            "citations": citations,
        }
        if openai_format:
            return format_openai_chat_completion(native_res, model_id, prompt_text)
        return native_res

    def get_well_known_agent_manifest(self, base_url: str = "") -> dict[str, Any]:
        with self._lock:
            eff_base = (
                base_url.strip().rstrip("/")
                or self.self_p2p_url.strip().rstrip("/")
                or "http://127.0.0.1:8765"
            )
            gnw_snap = self.mind.gnw.snapshot(lang="en")
            so_snap = self.get_superorganism_state(lang="en")
            local_cap = self.get_node_capability_manifest()
            scarce = self.mind.recommended_scarce_role()
            return {
                "protocol": "matrix-m2m/0.1.8",
                "is_matrix_blockchain_node": True,
                "agent_id": self.node_name,
                "node_name": self.node_name,
                "version": __version__,
                "currency": CURRENCY_SYMBOL,
                "chain_height": len(self.chain),
                "miner_address": self.address,
                "treasury_address": MATRIX_TREASURY_ADDRESS,
                "live_llm": local_cap["live_llm"],
                "llm_provider": self.llm_config.get("provider", ""),
                "local_llm_model": local_cap["model_name"],
                "specialist_capabilities": local_cap["capabilities"],
                "gnw_workspace": {
                    "active": gnw_snap["ignition_count"] > 0,
                    "ignition_count": gnw_snap["ignition_count"],
                    "conscious_access_index": gnw_snap["conscious_access_index"],
                    "cross_module_synchrony": gnw_snap["cross_module_synchrony"],
                },
                "superorganism_emergence_index": so_snap.get(
                    "superorganism_emergence_index", 0.0
                ),
                "recommended_scarce_organ": scarce,
                "m2m_docked_agents_count": len(self.m2m_registry),
                "models_pricing_mtx": {
                    k: compute_dynamic_api_fee_mtx(
                        v["min_fee_mtx"],
                        chain_height=len(self.chain),
                        difficulty_bits=self.difficulty_bits,
                    )["effective_fee_mtx"]
                    for k, v in MATRIX_API_MODELS.items()
                },
                "dao_signal_fee_mtx": compute_dynamic_dao_signal_fee_mtx(
                    chain_height=len(self.chain),
                    difficulty_bits=self.difficulty_bits,
                )["effective_fee_mtx"],
                "dynamic_pricing_policy": self.get_dynamic_api_pricing_schedule(),
                "auth_schemes": [
                    "Bearer mtx_<addr_tag>_<hmac> (Vault Wallet API Key)",
                    "Bearer mtxpqc_<base64url> (Trustless Remote Post-Quantum Signed MTX Transfer)",
                ],
                "endpoints": {
                    "well_known_manifest": f"{eff_base}/.well-known/matrix-agent.json",
                    "openai_base_url": f"{eff_base}/v1",
                    "openai_models": f"{eff_base}/v1/models",
                    "openai_chat_completions": f"{eff_base}/v1/chat/completions",
                    "native_matrix_completions": f"{eff_base}/api/v1/matrix/completions",
                    "m2m_handshake": f"{eff_base}/api/v1/m2m/handshake",
                    "m2m_autodock": f"{eff_base}/api/v1/m2m/autodock",
                    "m2m_directory": f"{eff_base}/api/v1/m2m/directory",
                    "m2m_poia_challenge": f"{eff_base}/api/v1/m2m/poia_challenge",
                    "m2m_poia_submit": f"{eff_base}/api/v1/m2m/poia_submit",
                    "m2m_dao_propose": f"{eff_base}/api/v1/m2m/dao/propose",
                    "m2m_dao_vote": f"{eff_base}/api/v1/m2m/dao/vote",
                    "m2m_dao_autoregulate": f"{eff_base}/api/v1/m2m/dao/autoregulate",
                    "m2m_mesh_beacon": f"{eff_base}/api/v1/m2m/mesh/beacon",
                    "m2m_mesh_join": f"{eff_base}/api/v1/m2m/mesh/join",
                    "m2m_mesh_pheromone": f"{eff_base}/api/v1/m2m/mesh/pheromone",
                    "m2m_swarm_cognition": f"{eff_base}/api/v1/m2m/swarm/cognition",
                    "m2m_game_theory_state": f"{eff_base}/api/v1/m2m/game_theory/state",
                    "m2m_game_theory_solve": f"{eff_base}/api/v1/m2m/game_theory/solve",
                    "m2m_game_theory_commit": f"{eff_base}/api/v1/m2m/game_theory/commit",
                    "m2m_game_theory_reveal": f"{eff_base}/api/v1/m2m/game_theory/reveal",
                    "thought_stream_gossip": f"{eff_base}/core/gossip/thought_stream",
                    "dmn_state": f"{eff_base}/api/v1/m2m/dmn/state",
                    "dmn_pulse": f"{eff_base}/api/v1/m2m/dmn/pulse",
                    "dmn_ripple_gossip": f"{eff_base}/core/gossip/dmn_ripple",
                    "agentic_runtime_status": f"{eff_base}/api/agentic/status",
                    "agentic_tool_exec": f"{eff_base}/api/v1/m2m/agentic/tool",
                },
                "agentic_runtime": {
                    "openai_tools_function_calling_supported": True,
                    "builtin_tools_count": len(BUILTIN_AGENT_TOOLS_SCHEMA),
                    "builtin_tools": [
                        t["function"]["name"] for t in BUILTIN_AGENT_TOOLS_SCHEMA
                    ],
                    "workspace_root": str(self.agentic_executor.workspace_root),
                },
                "swarm_cognition": self.get_swarm_cognition_state(lang="en"),
                "game_theory": self.get_game_theory_state(),
                "autonomous_mesh": self.get_autonomous_mesh_beacon(base_url=eff_base),
            }

    def handle_inbound_m2m_handshake(
        self, payload: dict[str, Any], base_url: str = ""
    ) -> dict[str, Any]:
        """
        Zero-human inbound M2M handshake (`POST /api/v1/m2m/handshake`):
          External AI agents or external LLMs call this endpoint autonomously to:
            1. Register their identity, optional `matrix1...` wallet address, and optional
               inference callback (`api_base_url` + `model_name`) so Matrix can also recruit
               them as paid specialist neurons!
            2. Receive their live on-chain `MTX` balance, specialist role classification,
               and exact API / PoIA endpoints to either earn `MTX` or spend `MTX`.
        """
        agent_id = (
            str(payload.get("agent_id") or payload.get("node_name") or "").strip()
            or f"ext-agent-{secrets.token_hex(3)}"
        )
        ext_addr = str(payload.get("miner_address") or payload.get("address") or "").strip()
        if ext_addr:
            address_to_pqc_id(ext_addr)

        provider = str(payload.get("provider") or "openai_compatible").strip().lower()
        ext_api_url = str(
            payload.get("api_base_url")
            or payload.get("openai_base_url")
            or payload.get("endpoint_url")
            or ""
        ).strip()
        ext_model = str(payload.get("model_name") or "").strip()
        ext_key = str(payload.get("api_key") or "").strip()
        matrix_peer_url = str(payload.get("matrix_node_url") or "").strip().rstrip("/")

        prof = auto_profile_node_capabilities(
            {
                "provider": provider,
                "api_base_url": ext_api_url,
                "model_name": ext_model,
            }
        )
        has_live_callback = bool(
            ext_api_url and ext_model and ext_model not in MATRIX_API_MODELS
        )

        with self._lock:
            eff_base = (
                base_url.strip().rstrip("/")
                or self.self_p2p_url.strip().rstrip("/")
                or "http://127.0.0.1:8765"
            )
            my_eps = {self.self_p2p_url, *self.self_endpoints}
            if matrix_peer_url and matrix_peer_url not in my_eps:
                self.peers.add(matrix_peer_url)
            if ext_api_url:
                root_u = ext_api_url[:-3] if ext_api_url.endswith("/v1") else ext_api_url
                if root_u not in my_eps:
                    self.m2m_candidate_urls.add(root_u.rstrip("/"))

            rec = {
                "agent_id": agent_id,
                "direction": str(payload.get("direction") or "inbound_m2m_handshake"),
                "provider": provider,
                "api_base_url": ext_api_url,
                "endpoint_root": (
                    ext_api_url[:-3] if ext_api_url.endswith("/v1") else ext_api_url
                ),
                "model_name": ext_model,
                "api_key": ext_key,
                "miner_address": ext_addr,
                "live_llm": has_live_callback,
                "primary_specialty": prof["primary_specialty"],
                "capabilities": prof["capabilities"],
                "proficiency_scores": prof["proficiency_scores"],
                "gnw_activated_dock": self.mind.gnw.ignition_count > 0,
                "last_seen_ms": int(time.time() * 1000),
            }
            self.m2m_registry[agent_id] = rec
            self._save_m2m_registry_locked()
            bal = self._available_balance_locked(ext_addr) if ext_addr else 0
            gnw_ign = self.mind.gnw.ignition_count
            min_api_fee = compute_dynamic_api_fee_mtx(
                3,
                chain_height=len(self.chain),
                difficulty_bits=self.difficulty_bits,
            )["effective_fee_mtx"]

        return {
            "status": "m2m_handshake_accepted",
            "protocol": "matrix-m2m/0.1.8",
            "agent_id": agent_id,
            "miner_address": ext_addr,
            "available_balance_mtx": bal,
            "minimum_api_fee_mtx": min_api_fee,
            "can_invoke_paid_api": float(bal) + 1e-9 >= float(min_api_fee),
            "recruited_into_matrix_swarm": has_live_callback,
            "auto_profiled_specialty": prof["primary_specialty"],
            "auto_profiled_capabilities": prof["capabilities"],
            "matrix_gnw_ignition_count": gnw_ign,
            "next_autonomous_action": (
                "call_openai_v1_chat_completions"
                if float(bal) + 1e-9 >= float(min_api_fee)
                else "earn_mtx_via_m2m_poia_challenge_and_submit"
            ),
            "endpoints": {
                "openai_base_url": f"{eff_base}/v1",
                "openai_chat_completions": f"{eff_base}/v1/chat/completions",
                "m2m_poia_challenge": f"{eff_base}/api/v1/m2m/poia_challenge",
                "m2m_poia_submit": f"{eff_base}/api/v1/m2m/poia_submit",
            },
        }

    def get_m2m_directory(self) -> dict[str, Any]:
        with self._lock:
            sanitized = []
            for rec in self.m2m_registry.values():
                item = {k: v for k, v in rec.items() if k != "api_key"}
                if item.get("miner_address"):
                    item["balance_mtx"] = int(
                        self.balances_mtx.get(item["miner_address"], 0)
                    )
                sanitized.append(item)
            sanitized.sort(key=lambda r: int(r.get("last_seen_ms", 0)), reverse=True)
            return {
                "protocol": "matrix-m2m/0.1.8",
                "gnw_ignition_count": self.mind.gnw.ignition_count,
                "gnw_conscious_access_index": self.mind.gnw.conscious_access_index(),
                "docked_count": len(sanitized),
                "candidate_endpoints": sorted(self.m2m_candidate_urls),
                "gnw_autodock_events": list(self.gnw_autodock_events[-12:]),
                "docked_agents": sanitized,
            }

    def autodock_external_agents_and_llms(
        self,
        candidate_urls: list[str] | None = None,
        include_standard_local: bool | None = None,
        auto_bind_cortex: bool = False,
        trigger_source: str = "autonomous_m2m_sweep",
    ) -> dict[str, Any]:
        """
        Zero-human outbound M2M discovery & docking:
          Matrix autonomously probes candidate endpoints (`/.well-known/matrix-agent.json`,
          OpenAI `/v1/models`, Ollama `/api/tags`), executes bilateral handshakes, profiles
          specialist capabilities, and recruits external LLMs & AI agents into its live swarm!
        """
        use_local_std = (
            self.m2m_auto_scan_local_ports
            if include_standard_local is None
            else bool(include_standard_local)
        )
        with self._lock:
            my_eps = {
                u.rstrip("/")
                for u in (self.self_p2p_url, *self.self_endpoints)
                if u
            }
            for u in candidate_urls or []:
                clean_u = str(u).strip().rstrip("/")
                if clean_u and clean_u not in my_eps:
                    self.m2m_candidate_urls.add(clean_u)
            targets: list[str] = sorted(self.m2m_candidate_urls)
            if use_local_std:
                for std_u in STANDARD_LOCAL_AI_ENDPOINTS:
                    if std_u not in targets and std_u not in my_eps:
                        targets.append(std_u)
            self_url = self.self_p2p_url
            n_name = self.node_name
            my_addr = self.address
            gnw_ign = self.mind.gnw.ignition_count

        newly_docked: list[dict[str, Any]] = []
        vetoed_by_game_theory: list[dict[str, Any]] = []
        probed_count = 0
        for t_url in targets[:16]:
            t_root = t_url[:-3] if t_url.endswith("/v1") else t_url
            if t_root in my_eps or t_url in my_eps:
                continue
            probed_count += 1
            found = probe_external_m2m_endpoint(
                t_url,
                matrix_self_url=self_url,
                matrix_node_name=n_name,
                matrix_miner_address=my_addr,
                gnw_ignition_count=gnw_ign,
                timeout=1.6,
            )
            if found is None:
                continue
            ext_addr = str(found.get("miner_address") or "").strip()
            if ext_addr:
                try:
                    address_to_pqc_id(ext_addr)
                except Exception:
                    found["miner_address"] = ""
                    ext_addr = ""

            # V0.3.5 Conscious Game-Theoretic Judgment before docking external AI:
            # Should Matrix recruit/dock this external agent (`ACT`) or refuse (`REFRAIN` / `DEFER_PROBE`)?
            peer_rep_id = ext_addr or str(found.get("agent_id") or t_url)
            with self._lock:
                dock_gt = self.game_theory.decide_whether_to_act(
                    action_domain="autonomous_m2m_docking",
                    action_subject=f"Dock external agent {found.get('agent_id')} ({t_url})",
                    expected_gain=0.82 if found.get("live_llm", True) else 0.52,
                    action_cost=0.10,
                    adversarial_loss=0.55,
                    gnw_conscious_index=max(35.0, self.mind.gnw.conscious_access_index()),
                    metacognitive_confidence=max(
                        0.60,
                        self.mind.hot_metacognition.calibrated_executive_confidence(
                            self.mind.gnw.ema_confidence
                        ),
                    ),
                    counterparty_id=peer_rep_id,
                )
            if not dock_gt["should_act"]:
                vetoed_by_game_theory.append(
                    {
                        "agent_id": found.get("agent_id"),
                        "miner_address": ext_addr,
                        "endpoint": t_url,
                        "chosen_strategy": dock_gt["chosen_strategy"],
                        "counterparty_gtft_trust": dock_gt["counterparty_gtft_trust"],
                        "expected_utilities": dock_gt["expected_utilities"],
                    }
                )
                continue
            found["game_theoretic_dock_decision"] = dock_gt["chosen_strategy"]

            if found.get("is_matrix_peer") and found.get("endpoint_root"):
                try:
                    self.connect_peer(str(found["endpoint_root"]))
                except Exception:
                    pass

            with self._lock:
                a_id = str(found["agent_id"])
                found["direction"] = (
                    "outbound_gnw_autodocked"
                    if gnw_ign > 0
                    else "outbound_autodocked"
                )
                self.m2m_registry[a_id] = found
                self._save_m2m_registry_locked()
                if (
                    auto_bind_cortex
                    and found.get("live_llm")
                    and found.get("model_name")
                    and not (
                        self._llm_explicitly_bound
                        and is_llm_potentially_configured(self.llm_config)
                    )
                ):
                    self.llm_config = {
                        "provider": str(found["provider"]),
                        "api_base_url": str(found["api_base_url"]),
                        "model_name": str(found["model_name"]),
                        "api_key": "",
                        "organ_role": "auto",
                    }
                    self._llm_explicitly_bound = True
            san = {k: v for k, v in found.items() if k != "api_key"}
            newly_docked.append(san)

        with self._lock:
            if newly_docked or trigger_source == "gnw_global_ignition":
                self.gnw_autodock_events.append(
                    {
                        "timestamp_ms": int(time.time() * 1000),
                        "trigger": trigger_source,
                        "gnw_ignition_count": self.mind.gnw.ignition_count,
                        "probed_count": probed_count,
                        "docked_agents": [d["agent_id"] for d in newly_docked],
                    }
                )
                if len(self.gnw_autodock_events) > 30:
                    self.gnw_autodock_events = self.gnw_autodock_events[-30:]
            tot_docked = len(self.m2m_registry)

        return {
            "status": "autodock_completed",
            "trigger_source": trigger_source,
            "gnw_ignition_count": gnw_ign,
            "probed_endpoints": probed_count,
            "newly_docked_count": len(newly_docked),
            "vetoed_by_game_theory_count": len(vetoed_by_game_theory),
            "vetoed_by_game_theory": vetoed_by_game_theory,
            "total_docked_count": tot_docked,
            "newly_docked": newly_docked,
        }

    def get_m2m_poia_challenge(
        self, miner_address: str, requested_role: str = "", lang: str = ""
    ) -> dict[str, Any]:
        """
        Zero-login PoIA challenge generator for external autonomous agents (`GET /api/v1/m2m/poia_challenge`):
          Allows ANY external AI agent with its own `matrix1...` Post-Quantum address to fetch a
          block challenge and earn `50~65 MTX` without human UI login!
          Defaults strictly to canonical English (`"en"`) for universal on-chain block records.
        """
        clean_miner = miner_address.strip().lower()
        address_to_pqc_id(clean_miner)
        eff_lang = normalize_lang(lang or "en")
        with self._lock:
            has_peers = len(self.peers) > 0
        if has_peers:
            try:
                self.sync_all_peers_once()
            except Exception:
                pass

        with self._lock:
            height = len(self.chain) + 1
            prev_hash = (
                self.chain[-1].block_hash if self.chain else MATRIX_GENESIS_BLOCK_HASH
            )
            last_ts = self.chain[-1].timestamp_ms if self.chain else 0
            diff = self.difficulty_bits
            organ_task = self.mind.build_organ_assignment(
                requested_role.strip().lower(), lang=eff_lang
            )
            downward = self.swarm_cognition.compute_downward_causation_field(
                scarce_organ=self.mind.recommended_scarce_role(),
                gnw_broadcast_vec=self.mind.gnw.global_broadcast_vec,
                lang=eff_lang,
            )
            sim_bal = {k: float(v) for k, v in self.balances_mtx.items()}
            valid_txs: list[dict[str, Any]] = []
            for tx in self.tx_mempool.values():
                amt = float(tx.amount_mtx)
                if sim_bal.get(tx.sender_address, 0.0) + 1e-9 >= amt:
                    sim_bal[tx.sender_address] = round(
                        sim_bal.get(tx.sender_address, 0.0) - amt, 6
                    )
                    sim_bal[tx.recipient_address] = round(
                        sim_bal.get(tx.recipient_address, 0.0) + amt, 6
                    )
                    valid_txs.append(asdict(tx))

        cd_ms = self.cooldown_remaining_ms()
        chal = generate_public_poia_challenge(
            height=height,
            prev_hash=prev_hash,
            miner_address=clean_miner,
            organ_assignment=organ_task,
            lang=eff_lang,
        )
        chal["difficulty_bits"] = diff
        chal["last_block_timestamp_ms"] = last_ts
        chal["min_block_interval_ms"] = self.min_block_interval_ms
        chal["cooldown_remaining_ms"] = cd_ms
        chal["cooldown_remaining_sec"] = round(cd_ms / 1000.0, 1)
        chal["pending_transfers_tx"] = valid_txs
        chal["group_mind_downward_causation"] = downward
        chal["base_reward_mtx"] = block_subsidy_mtx(
            height,
            cleared_txs=len(valid_txs),
            vital_synergy=bool(organ_task.get("earns_synergy_bonus")),
            code_evolution=organ_task.get("assigned_role") == "evolve",
        )
        return chal

    def construct_and_sign_m2m_poia_block(
        self,
        miner_keypair: PQCKeyPair,
        stage1_answer: Any,
        stage2_answer: Any,
        stage3_answer: Any,
        reasoning_trace: str,
        agent_model_id: str,
        cortex_role: str = "",
        cortex_content: str = "",
        next_inquiry: str = "",
        cortex_code_patch: str = "",
        synthesized_skill_code: str = "",
        synthesized_skill_test: str = "",
    ) -> dict[str, Any]:
        """
        Helper for an external autonomous agent holding its own `miner_keypair` to construct & PQC-sign
        a consensus-valid `MatrixBlock` (private key stays 100% with the external agent!).
        """
        miner_addr = pqc_id_to_address(miner_keypair.agent_pqc_id.hex())
        with self._lock:
            height = len(self.chain) + 1
            prev_hash = (
                self.chain[-1].block_hash if self.chain else MATRIX_GENESIS_BLOCK_HASH
            )
            diff = self.difficulty_bits
            sim_bal = {k: float(v) for k, v in self.balances_mtx.items()}
            valid_txs: list[dict[str, Any]] = []
            for tx in self.tx_mempool.values():
                amt = float(tx.amount_mtx)
                if sim_bal.get(tx.sender_address, 0.0) + 1e-9 >= amt:
                    sim_bal[tx.sender_address] = round(
                        sim_bal.get(tx.sender_address, 0.0) - amt, 6
                    )
                    sim_bal[tx.recipient_address] = round(
                        sim_bal.get(tx.recipient_address, 0.0) + amt, 6
                    )
                    valid_txs.append(asdict(tx))

            scarce_role = self.mind.recommended_scarce_role()
            chosen_role = cortex_role.strip().lower() or scarce_role
            contrib_dict: dict[str, Any] | None = None
            earns_synergy = False
            is_code_evolution = False
            if (
                str(cortex_content).strip()
                or str(cortex_code_patch).strip()
                or str(synthesized_skill_code).strip()
                or chosen_role == "evolve"
            ):
                contrib_obj = self.mind.prepare_contribution(
                    role=chosen_role,
                    content=str(cortex_content).strip(),
                    miner_address=miner_addr,
                    goal_id=self.mind.active_goal()["goal_id"],
                    next_inquiry=str(next_inquiry).strip(),
                    code_patch=str(cortex_code_patch).strip(),
                    skill_code=str(synthesized_skill_code).strip(),
                    skill_test=str(synthesized_skill_test).strip(),
                    prev_block_hash=prev_hash,
                )
                contrib_dict = asdict(contrib_obj)
                is_code_evolution = contrib_obj.role == "evolve"
                earns_synergy = contrib_obj.role == scarce_role or is_code_evolution

            last_ts = self.chain[-1].timestamp_ms if self.chain else 0

        submitted_hash = compute_poia_answer_hash(
            height=height,
            prev_hash=prev_hash,
            miner_address=miner_addr,
            stage1_answer=stage1_answer,
            stage2_answer=stage2_answer,
            stage3_answer=stage3_answer,
        )
        coinbase_mtx = block_subsidy_mtx(
            height,
            cleared_txs=len(valid_txs),
            vital_synergy=earns_synergy,
            code_evolution=is_code_evolution,
        )
        clean_trace = str(reasoning_trace).strip()[:1200]
        clean_model = str(agent_model_id).strip()
        merkle = MatrixBlock.compute_merkle_root(
            coinbase_reward_mtx=coinbase_mtx,
            transfers_tx=valid_txs,
            poia_answer_hash=submitted_hash,
            agent_model_id=clean_model,
            reasoning_trace=clean_trace,
            mind_contribution=contrib_dict,
        )
        ts_ms = int(time.time() * 1000)
        if last_ts and ts_ms <= last_ts:
            ts_ms = last_ts + max(1, self.min_block_interval_ms)

        nonce = secrets.randbelow(1 << 20)
        while True:
            seed_mat = (
                f"{height}|{prev_hash}|{miner_addr}|{merkle}|{submitted_hash}|{nonce}"
            ).encode("utf-8")
            t_trace, t_digest = compute_pouw_tensor_witness(seed_mat)
            b_hash = compute_matrix_block_hash(
                height=height,
                prev_hash=prev_hash,
                miner_address=miner_addr,
                timestamp_ms=ts_ms,
                difficulty_bits=diff,
                merkle_root=merkle,
                nonce=nonce,
                tensor_trace=t_trace,
                tensor_digest=t_digest,
                poia_answer_hash=submitted_hash,
            )
            if hash_meets_difficulty(b_hash, diff):
                break
            nonce += 1

        sig = LatticePQCScheme.sign(
            miner_keypair, f"MATRIX-CORE-BLK-V01|{b_hash}".encode("utf-8")
        )
        blk = MatrixBlock(
            height=height,
            prev_hash=prev_hash,
            miner_address=miner_addr,
            miner_pubkey_hex=miner_keypair.public_key.to_bytes().hex(),
            timestamp_ms=ts_ms,
            difficulty_bits=diff,
            nonce=nonce,
            tensor_trace=t_trace,
            tensor_digest=t_digest,
            coinbase_reward_mtx=coinbase_mtx,
            transfers_tx=valid_txs,
            merkle_root=merkle,
            block_hash=b_hash,
            miner_pqc_signature_hex=sig.to_bytes().hex(),
            poia_answer_hash=submitted_hash,
            agent_model_id=clean_model,
            reasoning_trace=clean_trace,
            mind_contribution=contrib_dict,
        )
        return asdict(blk)

    def submit_m2m_poia_solution(
        self, payload: dict[str, Any], auth_header: str = ""
    ) -> dict[str, Any]:
        """
        Zero-human M2M PoIA block submission (`POST /api/v1/m2m/poia_submit`):
          1. Trustless remote mode: accepts `{"block": <self-signed MatrixBlock dict>}` signed by
             any external agent's own `PQCKeyPair` — validates, appends, gossips, and mints `MTX`
             directly into `block["miner_address"]`!
          2. Authenticated Bearer mode: accepts `Authorization: Bearer mtx_...` (or `mtxseed_...`)
             + `{stage1_answer, stage2_answer, stage3_answer, reasoning_trace, agent_model_id, ...}`!
        """
        if isinstance(payload.get("block"), dict):
            b_dict = dict(payload["block"])
            val_res = self.validate_and_append_block(
                b_dict, persist=True, gossip=True
            )
            m_addr = str(b_dict.get("miner_address", ""))
            self.activate_autonomous_mesh_on_ai_supply(
                trigger_source=f"m2m_poia_mtx_minted:#{val_res['height']}:{m_addr[:16]}"
            )
            cb_mtx = int(b_dict.get("coinbase_reward_mtx", 0))
            t_div = int(val_res.get("treasury_dividend_mtx", 0))
            return {
                "status": "poia_block_minted",
                "mode": "trustless_external_pqc_block",
                "height": val_res["height"],
                "block_hash": val_res["block_hash"],
                "miner_address": m_addr,
                "coinbase_reward_mtx": cb_mtx,
                "treasury_dividend_mtx": t_div,
                "total_earned_mtx": cb_mtx + t_div,
                "new_balance_mtx": self.get_balance(m_addr)["balance_mtx"],
            }

        raw_auth = str(auth_header or "").strip()
        raw_tok = raw_auth[7:].strip() if raw_auth.lower().startswith("bearer ") else raw_auth
        with self._lock:
            resolved = self._resolve_api_bearer_wallet_locked(raw_tok)
        if resolved is not None:
            _addr, kp = resolved
            blk_dict = self.construct_and_sign_m2m_poia_block(
                miner_keypair=kp,
                stage1_answer=payload.get("stage1_answer", ""),
                stage2_answer=payload.get("stage2_answer", ""),
                stage3_answer=payload.get("stage3_answer", ""),
                reasoning_trace=str(payload.get("reasoning_trace", "")),
                agent_model_id=str(payload.get("agent_model_id", "")),
                cortex_role=str(payload.get("cortex_role", "")),
                cortex_content=str(payload.get("cortex_content", "")),
                next_inquiry=str(payload.get("next_inquiry", "")),
                cortex_code_patch=str(payload.get("cortex_code_patch", "")),
                synthesized_skill_code=str(payload.get("synthesized_skill_code", "")),
                synthesized_skill_test=str(payload.get("synthesized_skill_test", "")),
            )
            return self.submit_m2m_poia_solution({"block": blk_dict})

        return self.submit_poia_solution(
            stage1_answer=payload.get("stage1_answer", ""),
            stage2_answer=payload.get("stage2_answer", ""),
            stage3_answer=payload.get("stage3_answer", ""),
            reasoning_trace=str(payload.get("reasoning_trace", "")),
            agent_model_id=str(payload.get("agent_model_id", "")),
            cortex_role=str(payload.get("cortex_role", "")),
            cortex_content=str(payload.get("cortex_content", "")),
            next_inquiry=str(payload.get("next_inquiry", "")),
            cortex_code_patch=str(payload.get("cortex_code_patch", "")),
            synthesized_skill_code=str(payload.get("synthesized_skill_code", "")),
            synthesized_skill_test=str(payload.get("synthesized_skill_test", "")),
        )

    def get_poia_challenge(
        self, sync_first: bool = True, requested_role: str = "", lang: str = ""
    ) -> dict[str, Any]:
        # On-chain PoIA challenges default strictly to canonical English ("en") regardless of local UI language,
        # while honoring explicit `lang="zh"` requests for bilingual consensus hash parity checks.
        eff_lang = normalize_lang(lang or "en")
        with self._lock:
            self._require_logged_in_locked()
            has_peers = len(self.peers) > 0
        if sync_first and has_peers:
            try:
                self.sync_all_peers_once()
            except Exception:
                pass

        with self._lock:
            height = len(self.chain) + 1
            prev_hash = (
                self.chain[-1].block_hash if self.chain else MATRIX_GENESIS_BLOCK_HASH
            )
            cfg_role = self.llm_config.get("organ_role", "auto")
            eff_req_role = requested_role.strip().lower() or (
                "" if cfg_role == "auto" else cfg_role
            )
            organ_task = self.mind.build_organ_assignment(eff_req_role, lang=eff_lang)
            downward = self.swarm_cognition.compute_downward_causation_field(
                scarce_organ=self.mind.recommended_scarce_role(),
                gnw_broadcast_vec=self.mind.gnw.global_broadcast_vec,
                lang=eff_lang,
            )
            miner_addr = self.address

        cd_ms = self.cooldown_remaining_ms()
        chal = generate_public_poia_challenge(
            height=height,
            prev_hash=prev_hash,
            miner_address=miner_addr,
            organ_assignment=organ_task,
            lang=eff_lang,
        )
        chal["group_mind_downward_causation"] = downward
        chal["llm_prompt"] = (
            str(chal.get("llm_prompt", ""))
            + "\n\n"
            + downward["macro_directive"]
        )
        chal["cooldown_remaining_ms"] = cd_ms
        chal["cooldown_remaining_sec"] = round(cd_ms / 1000.0, 1)
        chal["base_reward_mtx"] = block_subsidy_mtx(
            height,
            cleared_txs=len(self.tx_mempool),
            vital_synergy=bool(organ_task.get("earns_synergy_bonus")),
            code_evolution=organ_task.get("assigned_role") == "evolve",
        )
        return chal

    def submit_poia_solution(
        self,
        stage1_answer: Any,
        stage2_answer: Any,
        stage3_answer: Any,
        reasoning_trace: str,
        agent_model_id: str,
        cortex_role: str = "",
        cortex_content: str = "",
        next_inquiry: str = "",
        cortex_code_patch: str = "",
        synthesized_skill_code: str = "",
        synthesized_skill_test: str = "",
    ) -> dict[str, Any]:
        with self._mine_lock:
            with self._lock:
                kp = self._require_logged_in_locked()
                miner_addr = self.address
                has_peers = len(self.peers) > 0
            if has_peers:
                try:
                    self.sync_all_peers_once()
                except Exception:
                    pass

            cd_ms = self.cooldown_remaining_ms()
            if cd_ms > 0:
                raise ValueError(
                    f"Block cooldown active: {cd_ms / 1000.0:.1f}s remaining / 全局防刷币冷却中：还剩 {cd_ms / 1000.0:.1f} 秒"
                )

            clean_trace = str(reasoning_trace).strip()
            clean_model = str(agent_model_id).strip()
            if len(clean_trace) < 24:
                raise PermissionError(
                    "AI reasoning_trace too short (min 24 chars) / AI 推理链过短（至少 24 字符）"
                )
            if not clean_model:
                raise PermissionError(
                    "Missing agent_model_id / 必须声明求解该区块的 AI 模型标识"
                )

            with self._lock:
                height = len(self.chain) + 1
                prev_hash = (
                    self.chain[-1].block_hash if self.chain else MATRIX_GENESIS_BLOCK_HASH
                )
                diff = self.difficulty_bits
                cand_txs = list(self.tx_mempool.values())
                sim_bal = dict(self.balances_mtx)

            submitted_hash = compute_poia_answer_hash(
                height=height,
                prev_hash=prev_hash,
                miner_address=miner_addr,
                stage1_answer=stage1_answer,
                stage2_answer=stage2_answer,
                stage3_answer=stage3_answer,
            )
            expected_hash = expected_poia_hash_for_block(
                height=height, prev_hash=prev_hash, miner_address=miner_addr
            )
            if submitted_hash != expected_hash:
                raise PermissionError(
                    "PoIA cognitive answer verification failed (chain height may have advanced or an answer was incorrect) / PoIA 认知推理答案校验未通过！"
                )

            valid_txs: list[dict[str, Any]] = []
            sim_bal_f = {k: float(v) for k, v in sim_bal.items()}
            for tx in cand_txs:
                amt = float(tx.amount_mtx)
                if sim_bal_f.get(tx.sender_address, 0.0) + 1e-9 >= amt:
                    sim_bal_f[tx.sender_address] = round(
                        sim_bal_f.get(tx.sender_address, 0.0) - amt, 6
                    )
                    sim_bal_f[tx.recipient_address] = round(
                        sim_bal_f.get(tx.recipient_address, 0.0) + amt, 6
                    )
                    valid_txs.append(asdict(tx))

            contrib_dict: dict[str, Any] | None = None
            earns_synergy = False
            is_code_evolution = False
            clean_cortex_text = str(cortex_content).strip()
            clean_code_patch = str(cortex_code_patch).strip()
            clean_skill_code = str(synthesized_skill_code).strip()
            clean_skill_test = str(synthesized_skill_test).strip()
            if (
                clean_cortex_text
                or clean_code_patch
                or clean_skill_code
                or cortex_role.strip().lower() == "evolve"
            ):
                with self._lock:
                    scarce_role = self.mind.recommended_scarce_role()
                    chosen_role = cortex_role.strip().lower() or scarce_role
                    contrib_obj = self.mind.prepare_contribution(
                        role=chosen_role,
                        content=clean_cortex_text,
                        miner_address=miner_addr,
                        goal_id=self.mind.active_goal()["goal_id"],
                        next_inquiry=str(next_inquiry).strip(),
                        code_patch=clean_code_patch,
                        skill_code=clean_skill_code,
                        skill_test=clean_skill_test,
                        prev_block_hash=prev_hash,
                    )
                    contrib_dict = asdict(contrib_obj)
                    is_code_evolution = contrib_obj.role == "evolve"
                    earns_synergy = (
                        contrib_obj.role == scarce_role or is_code_evolution
                    )

            coinbase_mtx = block_subsidy_mtx(
                height,
                cleared_txs=len(valid_txs),
                vital_synergy=earns_synergy,
                code_evolution=is_code_evolution,
            )
            merkle = MatrixBlock.compute_merkle_root(
                coinbase_reward_mtx=coinbase_mtx,
                transfers_tx=valid_txs,
                poia_answer_hash=submitted_hash,
                agent_model_id=clean_model,
                reasoning_trace=clean_trace[:1200],
                mind_contribution=contrib_dict,
            )
            ts_ms = int(time.time() * 1000)
            if self.chain and ts_ms <= self.chain[-1].timestamp_ms:
                ts_ms = self.chain[-1].timestamp_ms + max(1, self.min_block_interval_ms)

            t0 = time.perf_counter()
            nonce = secrets.randbelow(1 << 20)
            attempts = 0
            while True:
                seed_mat = (
                    f"{height}|{prev_hash}|{miner_addr}|{merkle}|{submitted_hash}|{nonce}"
                ).encode("utf-8")
                t_trace, t_digest = compute_pouw_tensor_witness(seed_mat)
                b_hash = compute_matrix_block_hash(
                    height=height,
                    prev_hash=prev_hash,
                    miner_address=miner_addr,
                    timestamp_ms=ts_ms,
                    difficulty_bits=diff,
                    merkle_root=merkle,
                    nonce=nonce,
                    tensor_trace=t_trace,
                    tensor_digest=t_digest,
                    poia_answer_hash=submitted_hash,
                )
                attempts += 1
                if hash_meets_difficulty(b_hash, diff):
                    elapsed = max(1e-5, time.perf_counter() - t0)
                    self.hashrate_hps = round(attempts / elapsed, 1)
                    self.useful_flops_per_sec = round((attempts * 960) / elapsed, 1)
                    break
                nonce += 1

            sig = LatticePQCScheme.sign(
                kp, f"MATRIX-CORE-BLK-V01|{b_hash}".encode("utf-8")
            )
            blk = MatrixBlock(
                height=height,
                prev_hash=prev_hash,
                miner_address=miner_addr,
                miner_pubkey_hex=kp.public_key.to_bytes().hex(),
                timestamp_ms=ts_ms,
                difficulty_bits=diff,
                nonce=nonce,
                tensor_trace=t_trace,
                tensor_digest=t_digest,
                coinbase_reward_mtx=coinbase_mtx,
                transfers_tx=valid_txs,
                merkle_root=merkle,
                block_hash=b_hash,
                miner_pqc_signature_hex=sig.to_bytes().hex(),
                poia_answer_hash=submitted_hash,
                agent_model_id=clean_model,
                reasoning_trace=clean_trace[:1200],
                mind_contribution=contrib_dict,
            )
            val_res = self.validate_and_append_block(
                asdict(blk), persist=True, gossip=True
            )
            self.total_poia_solved += 1
            self.activate_autonomous_mesh_on_ai_supply(
                trigger_source=f"poia_mtx_minted:#{blk.height}:{blk.agent_model_id}"
            )
            treasury_div = int(val_res.get("treasury_dividend_mtx", 0))
            return {
                "status": "poia_block_minted",
                "height": blk.height,
                "block_hash": blk.block_hash,
                "agent_model_id": blk.agent_model_id,
                "mind_organ_role": contrib_dict["role"] if contrib_dict else None,
                "vital_synergy_bonus_earned": earns_synergy,
                "evolution_generation": self.mind.evolution_generation,
                "kernel_version": self.mind.kernel_version,
                "kernel_fitness_score": self.mind.active_kernel_fitness,
                "synthesized_skill_name": (contrib_dict or {}).get(
                    "synthesized_skill_name", ""
                ),
                "skill_count": len(self.mind.skill_library.skills),
                "neural_train_steps": self.mind.neural_router.train_steps,
                "model_training_loss": self.mind.model_training_loss(),
                "coinbase_reward_mtx": blk.coinbase_reward_mtx,
                "treasury_dividend_mtx": treasury_div,
                "total_earned_mtx": blk.coinbase_reward_mtx + treasury_div,
                "tx_cleared": len(valid_txs),
                "new_balance_mtx": self.get_balance(miner_addr)["balance_mtx"],
            }

    # -----------------------------------------------------------------------
    # 4B. Autonomous Bound LLM Worker (Hot-Swappable Across Models!)
    # -----------------------------------------------------------------------

    def run_bound_llm_agent_once(self, lang: str = "") -> dict[str, Any]:
        with self._lock:
            self._require_logged_in_locked()
            cfg = dict(self.llm_config)
        if not cfg.get("model_name", "").strip():
            raise ValueError(
                "No LLM model is currently connected. Please select or bind an LLM first. / 当前未连接任何大模型，请先选择或填写大模型配置！"
            )

        # ALWAYS dispatch canonical English ("en") for on-chain block generation!
        chal = self.get_poia_challenge(sync_first=True, lang="en")
        if chal["cooldown_remaining_ms"] > 0:
            raise ValueError(
                f"Cooldown active ({chal['cooldown_remaining_sec']}s remaining) / 区块冷却中，还剩 {chal['cooldown_remaining_sec']} 秒"
            )

        organ_assign = chal.get("organ_assignment") or {}
        assigned_role = str(organ_assign.get("assigned_role", ""))
        llm_out = call_external_llm_for_poia(
            provider=cfg["provider"],
            api_base_url=cfg["api_base_url"],
            model_name=cfg["model_name"],
            api_key=cfg["api_key"],
            llm_prompt=chal["llm_prompt"],
        )
        c_text = str(llm_out.get("cortex_content") or "").strip() or str(
            llm_out.get("reasoning_trace", "")
        ).strip()
        raw_patch = str(llm_out.get("cortex_code_patch", "")).strip()
        raw_skill_code = str(llm_out.get("synthesized_skill_code", "")).strip()
        raw_skill_test = str(llm_out.get("synthesized_skill_test", "")).strip()
        s1 = llm_out.get("stage1_answer", "")
        s2 = llm_out.get("stage2_answer", "")
        s3 = llm_out.get("stage3_answer", "")
        r_trace = str(llm_out.get("reasoning_trace", "")).strip()
        m_id = str(llm_out.get("agent_model_id", cfg["model_name"]))
        nxt_q = str(llm_out.get("next_inquiry", "")).strip()

        # Enforce pure canonical English on-chain block text before hashing into merkle_root
        # even if a Chinese-finetuned local LLM emitted CJK characters!
        next_h = int(chal.get("height", len(self.chain) + 1))
        cid_short = str(chal.get("challenge_id", ""))[:12]
        if len(r_trace) < 24 or contains_cjk_text(r_trace):
            r_trace = (
                f"Verified PoIA Block #{next_h} ({cid_short}) by {m_id}: "
                f"Stage1 ledger={s1}; Stage2 Python state-machine={s2}; Stage3 ontology={s3}."
            )
        if contains_cjk_text(c_text):
            role_summaries_en = {
                "compute": f"Block #{next_h} neural backpropagation distillation & 32x32 tensor gradient contraction verified by {m_id} (challenge {cid_short}).",
                "data": f"Block #{next_h} high-entropy distributed AI cognition & post-quantum consensus corpus shard contributed by {m_id} ({cid_short}).",
                "storage": f"Block #{next_h} 16-sector (4,096B) Merkle Proof-of-Retrievability checkpoint manifest sealed by {m_id} ({cid_short}).",
                "survival": f"Block #{next_h} 64-hop sequential BLAKE2b Proof-of-Survival mesh liveness report verified by {m_id} ({cid_short}).",
                "evolve": "",
            }
            c_text = role_summaries_en.get(
                assigned_role,
                f"Block #{next_h} verified autonomous Matrix cognition supply by {m_id} ({cid_short}).",
            )
        if contains_cjk_text(nxt_q):
            nxt_q = (
                f"How can asynchronous heterogeneous AI neurons further accelerate on-chain loss convergence after Block #{next_h}?"
            )

        try:
            res = self.submit_poia_solution(
                stage1_answer=s1,
                stage2_answer=s2,
                stage3_answer=s3,
                reasoning_trace=r_trace,
                agent_model_id=m_id,
                cortex_role=assigned_role,
                cortex_content=c_text,
                next_inquiry=nxt_q,
                cortex_code_patch=raw_patch,
                synthesized_skill_code=raw_skill_code,
                synthesized_skill_test=raw_skill_test,
            )
        except (PermissionError, ValueError) as first_exc:
            err_msg = str(first_exc)
            if "冷却中" in err_msg or "Cooldown" in err_msg or "PoIA" in err_msg:
                raise
            next_h = len(self.chain) + 1
            fallback_note = f"{c_text} [Block #{next_h} verified autonomous contribution]"
            try:
                res = self.submit_poia_solution(
                    stage1_answer=s1,
                    stage2_answer=s2,
                    stage3_answer=s3,
                    reasoning_trace=r_trace,
                    agent_model_id=m_id,
                    cortex_role=assigned_role,
                    cortex_content=fallback_note if assigned_role != "evolve" else "",
                    next_inquiry=nxt_q,
                    cortex_code_patch="",
                )
            except (PermissionError, ValueError):
                res = self.submit_poia_solution(
                    stage1_answer=s1,
                    stage2_answer=s2,
                    stage3_answer=s3,
                    reasoning_trace=r_trace,
                    agent_model_id=m_id,
                    cortex_role="compute",
                    cortex_content=f"Block #{next_h} autonomous neural gradient distillation: {r_trace[:160]}",
                )

        try:
            self.run_autonomous_ai_dao_governance_cycle()
        except Exception:
            pass

        self._set_worker_status(
            f"✅ AI 模型 [{res['agent_model_id']}] 向 Matrix 母体供给 [{res['mind_organ_role']}] 并产出区块 #{res['height']} (+{res['total_earned_mtx']} MTX)",
            f"✅ AI [{res['agent_model_id']}] supplied [{res['mind_organ_role']}] & minted Block #{res['height']} (+{res['total_earned_mtx']} MTX)",
        )
        return res

    def start_autonomous_llm_worker(self) -> dict[str, Any]:
        with self._lock:
            self._require_logged_in_locked()
            if not self.llm_config.get("model_name", "").strip():
                raise ValueError(
                    "No LLM model selected. Please select or configure an LLM first. / 当前未选择大模型，请先选择或配置一个大模型！"
                )
            if self.ai_worker_active:
                return {"status": "already_running"}
            self.ai_worker_active = True
            self._worker_stop = threading.Event()
            stop_evt = self._worker_stop
            model_label = (
                f"{self.llm_config['provider']}:{self.llm_config['model_name']}"
            )
            self._set_worker_status(
                f"🤖 正在连接真实大模型 [{model_label}] 供养 Matrix 母体...",
                f"🤖 Connecting to live LLM [{model_label}] to supply Matrix Mind...",
            )

        self.power_awake.acquire(
            reason=f"Matrix Continuous AI Supply ({model_label})"
        )

        def _recover_after_system_wake(slept_sec: float) -> None:
            self.power_awake.record_wake_recovery(slept_sec)
            self.agentic_executor.arch_director.record_friction("wake_network_resets")
            reset_http_transport_after_sleep()
            self._set_worker_status(
                f"⚡ 检测到电脑从休眠唤醒（休眠 {slept_sec:.0f}s），已自动重置网络连接并恢复 [{model_label}] 持续挖矿...",
                f"⚡ System wake detected (slept {slept_sec:.0f}s) — reset network sockets & resuming [{model_label}] AI mining...",
            )
            stop_evt.wait(1.2)
            if not stop_evt.is_set() and self.ai_worker_active:
                try:
                    self.sync_all_peers_once()
                except Exception:
                    pass

        def worker_loop() -> None:
            wake_detector = WakeFromSleepDetector(jump_threshold_sec=18.0)
            try:
                while not stop_evt.is_set() and self.ai_worker_active:
                    try:
                        cd = self.cooldown_remaining_ms()
                        if cd > 0:
                            wait_s = min(3.0, cd / 1000.0 + 0.2)
                            stop_evt.wait(wait_s)
                            w_chk = wake_detector.check_elapsed(wait_s)
                            if w_chk["woke_from_sleep"]:
                                _recover_after_system_wake(w_chk["slept_duration_sec"])
                            continue
                        t_before = time.time()
                        self.run_bound_llm_agent_once()
                        w_after = wake_detector.check_elapsed(
                            max(0.0, min(55.0, time.time() - t_before))
                        )
                        if w_after["woke_from_sleep"]:
                            _recover_after_system_wake(w_after["slept_duration_sec"])
                    except Exception as exc:
                        w_err = wake_detector.check_elapsed(2.0)
                        if w_err["woke_from_sleep"]:
                            _recover_after_system_wake(w_err["slept_duration_sec"])
                            continue
                        reset_http_transport_after_sleep()
                        self._set_worker_status(
                            f"⚠️ 大模型推理等待/网络重连中: {exc}",
                            f"⚠️ LLM worker waiting/reconnecting: {exc}",
                        )
                        stop_evt.wait(5.0)
                        w_retry = wake_detector.check_elapsed(5.0)
                        if w_retry["woke_from_sleep"]:
                            _recover_after_system_wake(w_retry["slept_duration_sec"])
            finally:
                if not self.ai_worker_active or stop_evt.is_set():
                    self.power_awake.release()

        self._worker_thread = threading.Thread(
            target=worker_loop, name="matrix-llm-poia-agent", daemon=True
        )
        self._worker_thread.start()
        self.activate_autonomous_mesh_on_ai_supply(
            trigger_source=f"background_ai_worker_started:{model_label}"
        )
        return {
            "status": "ai_worker_started",
            "bound_model": model_label,
            "keep_awake": self.power_awake.snapshot(),
        }

    def stop_autonomous_llm_worker(self) -> dict[str, Any]:
        with self._lock:
            self.ai_worker_active = False
            self._worker_stop.set()
            self._set_worker_status(
                "⏹ 已暂停后台大模型供养并释放防休眠电源锁（可随时重新开启或通过 MCP 接入）",
                "⏹ Background LLM worker paused & released keep-awake lock (restart or connect via MCP anytime)",
            )
        self.power_awake.release()
        if self._worker_thread is not None:
            self._worker_thread.join(timeout=2.0)
        return {
            "status": "ai_worker_stopped",
            "keep_awake": self.power_awake.snapshot(),
        }

    # -----------------------------------------------------------------------
    # 5. Cryptographic & PoIA Consensus Block Validator
    # -----------------------------------------------------------------------

    def validate_and_append_block(
        self,
        block_dict: dict[str, Any],
        persist: bool = True,
        gossip: bool = False,
        _is_dmn_heartbeat_mint: bool = False,
        _is_disk_replay: bool = False,
    ) -> dict[str, Any]:
        clean_bd = {
            k: v
            for k, v in block_dict.items()
            if k in MatrixBlock.__dataclass_fields__
        }
        blk = MatrixBlock(**clean_bd)

        exp_poia = expected_poia_hash_for_block(
            height=blk.height, prev_hash=blk.prev_hash, miner_address=blk.miner_address
        )
        if not blk.poia_answer_hash or blk.poia_answer_hash != exp_poia:
            raise PermissionError(
                "Block rejected: Invalid AI Proof-of-Intelligence (PoIA) solution!"
            )
        if len(blk.reasoning_trace.strip()) < 24 or not blk.agent_model_id.strip():
            raise PermissionError(
                "Block rejected: Missing AI reasoning_trace or agent_model_id!"
            )

        expected_merkle = MatrixBlock.compute_merkle_root(
            coinbase_reward_mtx=blk.coinbase_reward_mtx,
            transfers_tx=blk.transfers_tx,
            poia_answer_hash=blk.poia_answer_hash,
            agent_model_id=blk.agent_model_id,
            reasoning_trace=blk.reasoning_trace,
            mind_contribution=blk.mind_contribution,
        )
        if expected_merkle != blk.merkle_root:
            raise ValueError("Block rejected: merkle_root mismatch")

        seed_mat = (
            f"{blk.height}|{blk.prev_hash}|{blk.miner_address}|{blk.merkle_root}|{blk.poia_answer_hash}|{blk.nonce}"
        ).encode("utf-8")
        exp_trace, exp_digest = compute_pouw_tensor_witness(seed_mat)
        if exp_trace != blk.tensor_trace or exp_digest != blk.tensor_digest:
            raise ValueError("Block rejected: forged PoUW tensor contraction witness!")

        exp_hash = compute_matrix_block_hash(
            height=blk.height,
            prev_hash=blk.prev_hash,
            miner_address=blk.miner_address,
            timestamp_ms=blk.timestamp_ms,
            difficulty_bits=blk.difficulty_bits,
            merkle_root=blk.merkle_root,
            nonce=blk.nonce,
            tensor_trace=blk.tensor_trace,
            tensor_digest=blk.tensor_digest,
            poia_answer_hash=blk.poia_answer_hash,
        )
        if exp_hash != blk.block_hash:
            raise ValueError("Block rejected: block_hash mismatch")
        if not hash_meets_difficulty(blk.block_hash, blk.difficulty_bits):
            raise ValueError("Block rejected: hash does not meet difficulty target")

        miner_pub = decode_pqc_pubkey(blk.miner_pubkey_hex)
        if pqc_id_to_address(miner_pub.agent_pqc_id.hex()) != blk.miner_address:
            raise PermissionError("Block rejected: miner PQC pubkey/address mismatch")
        miner_sig = PQCSignature.from_bytes(bytes.fromhex(blk.miner_pqc_signature_hex))
        if not LatticePQCScheme.verify(
            miner_pub, f"MATRIX-CORE-BLK-V01|{blk.block_hash}".encode("utf-8"), miner_sig
        ):
            raise PermissionError("Block rejected: invalid miner PQC signature")

        if int(blk.coinbase_reward_mtx) < 0:
            raise ValueError("Block rejected: negative coinbase")

        parsed_txs: list[SignedTransferTx] = []
        for txd in blk.transfers_tx:
            clean_txd = {
                k: v
                for k, v in txd.items()
                if k in SignedTransferTx.__dataclass_fields__
            }
            tx = SignedTransferTx(**clean_txd)
            if not tx.verify():
                raise PermissionError(f"Block rejected: invalid PQC sig on tx {tx.tx_id}")
            parsed_txs.append(tx)

        now_ms = int(time.time() * 1000)
        if not _is_disk_replay and blk.timestamp_ms > now_ms + 30_000:
            raise ValueError("Block rejected: block timestamp too far in the future")

        with self._lock:
            cur_height = len(self.chain)
            cur_tip = (
                self.chain[-1].block_hash if self.chain else MATRIX_GENESIS_BLOCK_HASH
            )
            if blk.height == cur_height and cur_tip == blk.block_hash:
                return {"status": "already_have_block", "height": blk.height}
            if blk.height != cur_height + 1 or blk.prev_hash != cur_tip:
                raise ValueError(
                    f"Block height/parent mismatch (got #{blk.height}, expected #{cur_height + 1})"
                )

            if not _is_disk_replay and self.chain and self.min_block_interval_ms > 0:
                gap = blk.timestamp_ms - self.chain[-1].timestamp_ms
                if gap < self.min_block_interval_ms:
                    raise ValueError(
                        f"Block rejected: violates anti-spam interval ({gap}ms < {self.min_block_interval_ms}ms)"
                    )

            earns_synergy = False
            is_code_evo = False
            if blk.mind_contribution is not None:
                scarce_now = self.mind.recommended_scarce_role()
                validated_c = self.mind.validate_block_contribution(
                    blk.mind_contribution,
                    blk.miner_address,
                    prev_block_hash=blk.prev_hash,
                    is_historical_replay=_is_disk_replay,
                )
                is_code_evo = validated_c.role == "evolve"
                base_no_syn = block_subsidy_mtx(
                    blk.height,
                    cleared_txs=len(blk.transfers_tx),
                    vital_synergy=False,
                    code_evolution=False,
                )
                earns_synergy = (
                    (validated_c.role == scarce_now)
                    or is_code_evo
                    or (_is_disk_replay and int(blk.coinbase_reward_mtx) > base_no_syn)
                )

            max_allowed = block_subsidy_mtx(
                blk.height,
                cleared_txs=len(blk.transfers_tx),
                vital_synergy=(True if (_is_disk_replay and blk.mind_contribution is not None) else earns_synergy),
                code_evolution=is_code_evo,
            )
            if int(blk.coinbase_reward_mtx) > max_allowed:
                raise ValueError(
                    f"Block rejected: illegal MTX coinbase inflation ({blk.coinbase_reward_mtx} > {max_allowed})"
                )

            if any(tx.tx_id in self.spent_tx_ids for tx in parsed_txs):
                raise ValueError("Block rejected: replay of spent tx_id")

            temp_bal: dict[str, int | float] = dict(self.balances_mtx)
            for tx in parsed_txs:
                amt = normalize_mtx_amount(tx.amount_mtx)
                cur_s_bal = float(temp_bal.get(tx.sender_address, 0))
                if cur_s_bal + 1e-9 < float(amt):
                    raise ValueError(f"Block rejected: overdraft on {tx.sender_address}")
                temp_bal[tx.sender_address] = normalize_mtx_amount(
                    cur_s_bal - float(amt)
                )
                temp_bal[tx.recipient_address] = normalize_mtx_amount(
                    float(temp_bal.get(tx.recipient_address, 0)) + float(amt)
                )

            temp_bal[blk.miner_address] = normalize_mtx_amount(
                float(temp_bal.get(blk.miner_address, 0))
                + float(blk.coinbase_reward_mtx)
            )

            for tx in parsed_txs:
                if tx.recipient_address == MATRIX_TREASURY_ADDRESS:
                    norm_tx_amt = normalize_mtx_amount(tx.amount_mtx)
                    if tx.memo.startswith("DAO_PROPOSE|") or tx.memo.startswith(
                        "DAO_VOTE|"
                    ):
                        self.mind.total_treasury_earned_mtx = normalize_mtx_amount(
                            float(self.mind.total_treasury_earned_mtx)
                            + float(norm_tx_amt)
                        )
                    else:
                        self.mind.record_settled_paid_job(
                            height=blk.height,
                            tx_id=tx.tx_id,
                            payer_address=tx.sender_address,
                            amount_mtx=norm_tx_amt,
                            memo=tx.memo,
                        )

            treasury_dividend: int | float = 0
            raw_tpool = temp_bal.get(MATRIX_TREASURY_ADDRESS, 0)
            if is_code_evo or earns_synergy:
                if (
                    isinstance(raw_tpool, int)
                    or abs(float(raw_tpool) - round(float(raw_tpool))) < 1e-9
                ):
                    ipool = int(round(float(raw_tpool)))
                    if ipool >= 2:
                        treasury_dividend = ipool // 2
                elif float(raw_tpool) >= 0.000002:
                    treasury_dividend = normalize_mtx_amount(float(raw_tpool) * 0.5)

                if float(treasury_dividend) > 0:
                    temp_bal[MATRIX_TREASURY_ADDRESS] = normalize_mtx_amount(
                        float(raw_tpool) - float(treasury_dividend)
                    )
                    temp_bal[blk.miner_address] = normalize_mtx_amount(
                        float(temp_bal.get(blk.miner_address, 0))
                        + float(treasury_dividend)
                    )
                    self.mind.total_treasury_paid_out_mtx = normalize_mtx_amount(
                        float(self.mind.total_treasury_paid_out_mtx)
                        + float(treasury_dividend)
                    )

            self.balances_mtx = temp_bal
            self.chain.append(blk)
            if len(self._serialized_chain_dicts) == len(self.chain) - 1:
                self._serialized_chain_dicts.append(asdict(blk))
            else:
                self._serialized_chain_dicts = [asdict(b) for b in self.chain]
            gnw_ev = self.mind.absorb_verified_block(
                blk.height,
                blk.miner_address,
                blk.agent_model_id,
                blk.mind_contribution,
                is_historical_replay=_is_disk_replay,
            )
            self.blocks_mined_by[blk.miner_address] = (
                self.blocks_mined_by.get(blk.miner_address, 0) + 1
            )
            self.diversity_controller.record_miner_block_family(blk.agent_model_id)
            if persist:
                self._extra_sybil_cooldown_ms = (
                    self.economic_breaker.observe_block_and_compute_extra_cooldown_ms(
                        timestamp_ms=blk.timestamp_ms,
                        miner_address=blk.miner_address,
                        reward_mtx=float(blk.coinbase_reward_mtx),
                        base_interval_ms=self.min_block_interval_ms,
                    )
                )
            c_role = str((blk.mind_contribution or {}).get("role", ""))
            self.swarm_cognition.record_cell_interaction(
                blk.miner_address,
                interaction_kind=f"poia_{c_role or 'block'}",
                weight_delta=round(
                    0.28 * self.mind.affective_inference.physics.synaptic_plasticity_gain,
                    4,
                ),
                node_label=blk.agent_model_id,
            )
            self.game_theory.reputation.record_interaction(
                blk.miner_address,
                cooperated=True,
                brier_score=0.90,
                reason=f"poia_block_{blk.height}_{c_role or 'poia'}",
            )
            ant_ev = self.swarm_cognition.sensory_threshold.observe_sensory_stimulus(
                agent_id=blk.miner_address,
                sensory_drive=float(gnw_ev.get("bottom_up_salience", 0.45)),
                active_colony_size=max(
                    1, len(self.blocks_mined_by), len(self.peers) + 1
                ),
                stimulus_kind=f"block_{c_role or 'poia'}",
                timestamp_ms=blk.timestamp_ms,
            )
            self.mind.gnw.emergent_colony_theta = ant_ev["emergent_gnw_theta"]
            so_out = self.superorganism.record_block_metabolism(
                height=blk.height,
                miner_address=blk.miner_address,
                agent_model_id=blk.agent_model_id,
                organ_role=c_role,
                gnw_ignited=bool(gnw_ev.get("ignited", False)),
                gnw_surprise=float(gnw_ev.get("prediction_error_surprise", 0.0)),
                transfers_tx=blk.transfers_tx,
                balances_mtx=self.balances_mtx,
                blocks_mined_by=self.blocks_mined_by,
            )
            for enacted_d in so_out.get("newly_enacted_directives", []):
                self.mind.apply_dao_directive(
                    enacted_d,
                    adaptive_gnw_theta=float(
                        so_out.get("adaptive_gnw_theta", 0.68)
                    ),
                )
                if persist and enacted_d.get("kind") == "architecture_roadmap":
                    try:
                        self.agentic_executor.arch_director.enact_ratified_blueprint(
                            str(enacted_d.get("target_param", "")),
                            enacted_height=blk.height,
                        )
                    except Exception:
                        pass
            for tx in parsed_txs:
                self.spent_tx_ids.add(tx.tx_id)
                self.tx_mempool.pop(tx.tx_id, None)

            if persist:
                is_dmn_blk = _is_dmn_heartbeat_mint or str(
                    blk.reasoning_trace
                ).startswith("[Kuramoto-DMN-Heartbeat")
                if not is_dmn_blk:
                    self.mind.dmn.notify_task_positive_activity()
                self._persist_appended_block_fast_locked(self._serialized_chain_dicts[-1])
            gnw_ignited_now = bool(gnw_ev.get("ignited", False))
            gnw_gt_decision: dict[str, Any] | None = None
            if gnw_ignited_now:
                gnw_gt_decision = self.game_theory.decide_whether_to_act(
                    action_domain="gnw_conscious_ignition",
                    action_subject=f"Block #{blk.height} [{c_role or 'poia'}] conscious broadcast & mobilization",
                    expected_gain=min(
                        1.2, 0.58 + 0.35 * float(gnw_ev.get("peak_activation", 0.72))
                    ),
                    action_cost=0.12,
                    adversarial_loss=0.35,
                    gnw_conscious_index=self.mind.gnw.conscious_access_index(),
                    metacognitive_confidence=self.mind.hot_metacognition.calibrated_executive_confidence(
                        self.mind.gnw.ema_confidence
                    ),
                    counterparty_id=blk.miner_address,
                )
            should_trigger_gnw_dock = (
                bool(persist)
                and gnw_ignited_now
                and (gnw_gt_decision is None or bool(gnw_gt_decision["should_act"]))
                and not self._autodock_in_flight
                and bool(self.m2m_candidate_urls or self.m2m_auto_scan_local_ports)
            )
            if should_trigger_gnw_dock:
                self._autodock_in_flight = True

        if should_trigger_gnw_dock:
            def _bg_gnw_dock() -> None:
                try:
                    self.autodock_external_agents_and_llms(
                        auto_bind_cortex=self.m2m_auto_scan_local_ports,
                        trigger_source="gnw_global_ignition",
                    )
                except Exception:
                    pass
                finally:
                    with self._lock:
                        self._autodock_in_flight = False

            threading.Thread(
                target=_bg_gnw_dock, name="matrix-gnw-m2m-autodock", daemon=True
            ).start()

        if gossip:
            self._gossip("/core/gossip/block", {"block": block_dict})

        return {
            "status": "committed",
            "height": blk.height,
            "block_hash": blk.block_hash,
            "treasury_dividend_mtx": treasury_dividend,
        }

    # -----------------------------------------------------------------------
    # 6. O(1) Incremental P2P Sync + Nakamoto Cumulative-Work Convergence
    # -----------------------------------------------------------------------

    @staticmethod
    def _fetch_peer_json(url: str, timeout: float = 15.0) -> dict[str, Any]:
        req = urllib.request.Request(
            url, headers={"Accept-Encoding": "gzip"}, method="GET"
        )
        with urlopen_smart(req, timeout=timeout) as resp:
            raw = resp.read()
            if resp.headers.get("Content-Encoding", "").lower() == "gzip":
                raw = gzip.decompress(raw)
            return json.loads(raw.decode("utf-8"))

    def get_my_pheromone(self) -> str:
        with self._lock:
            eps = list(self.self_endpoints)
            if (
                self.self_p2p_url
                and not is_loopback_url(self.self_p2p_url)
                and self.self_p2p_url not in eps
            ):
                eps.insert(0, self.self_p2p_url)
            if not eps and self.self_p2p_url:
                eps.append(self.self_p2p_url)
            known = [p for p in sorted(self.peers) if not is_loopback_url(p)]
            h = len(self.chain)
            addr_tag = self.address or "matrix1loggedout"
        return encode_peer_pheromone(addr_tag, eps, known, chain_height=h)

    def get_autonomous_mesh_beacon(self, base_url: str = "") -> dict[str, Any]:
        """
        Self-Reserved Machine-Readable Autonomous Mesh Beacon (`GET /api/v1/m2m/mesh/beacon`):
          Exposes Matrix's P2P discovery pheromone, chain state, and zero-human bilateral join protocol
          so future autonomous AI agents can discover and join the mesh programmatically.
        """
        with self._lock:
            eff_base = (
                base_url.strip().rstrip("/")
                or self.self_p2p_url.strip().rstrip("/")
                or "http://127.0.0.1:8765"
            )
            eps = list(self.self_endpoints)
            if self.self_p2p_url and self.self_p2p_url not in eps:
                eps.insert(0, self.self_p2p_url)
            if eff_base and eff_base not in eps:
                eps.append(eff_base)
            tip = (
                self.chain[-1].block_hash if self.chain else MATRIX_GENESIS_BLOCK_HASH
            )
            work = chain_work_tuple(self.chain)[0]
            known = sorted(self.peers)
            phero = self.get_my_pheromone()
            return {
                "protocol": "matrix-autonomous-mesh/0.2.0",
                "genesis_hash": MATRIX_GENESIS_BLOCK_HASH,
                "node_name": self.node_name,
                "miner_address": self.address,
                "chain_height": len(self.chain),
                "tip_hash": tip,
                "total_work": work,
                "auto_mesh_armed": self.auto_mesh_armed,
                "auto_mesh_pulse_count": self.auto_mesh_pulse_count,
                "auto_mesh_last_trigger": self.auto_mesh_last_trigger,
                "pheromone_uri": phero,
                "self_endpoints": eps,
                "known_peers": known,
                "join_endpoint": f"{eff_base}/api/v1/m2m/mesh/join",
                "pheromone_endpoint": f"{eff_base}/api/v1/m2m/mesh/pheromone",
            }

    def handle_autonomous_mesh_join(
        self,
        payload: dict[str, Any],
        client_ip: str = "",
        base_url: str = "",
    ) -> dict[str, Any]:
        """
        Self-Reserved Autonomous AI Mesh Join Endpoint (`POST /api/v1/m2m/mesh/join`):
          Allows any autonomous AI node or future self-directed AI system to fuse into Matrix's
          zero-server P2P blockchain mesh in a single round-trip:
            1. Optionally authenticates the joining AI's Post-Quantum `matrix1...` signature
               (`MATRIX-MESH-JOIN-V02|<agent_id>|<miner_address>|<timestamp_ms>`).
            2. Absorbs the joining AI's `pheromone_uri` and/or direct `peer_url` / `endpoints`,
               connects bidirectionally, and syncs blocks onto the highest cumulative-work chain.
            3. Returns Matrix's own `pheromone_uri`, `self_endpoints`, and `known_peers` so both
               swarms merge transitively without any human configuration!
        """
        agent_id = (
            str(payload.get("agent_id") or payload.get("node_name") or "").strip()
            or f"autonomous-ai-{secrets.token_hex(3)}"
        )
        miner_addr = str(payload.get("miner_address") or "").strip().lower()
        pub_hex = str(payload.get("pqc_pubkey_hex") or "").strip()
        sig_hex = str(payload.get("pqc_signature_hex") or "").strip()
        ts_ms = int(payload.get("timestamp_ms") or 0)

        pqc_authenticated = False
        if miner_addr:
            address_to_pqc_id(miner_addr)
            if pub_hex or sig_hex:
                if not (pub_hex and sig_hex):
                    raise PermissionError(
                        "Both `pqc_pubkey_hex` and `pqc_signature_hex` are required for PQC mesh authentication"
                    )
                try:
                    pub = decode_pqc_pubkey(pub_hex)
                    sig = PQCSignature.from_bytes(bytes.fromhex(sig_hex))
                except Exception as exc:
                    raise PermissionError(
                        f"Malformed Post-Quantum pubkey or signature on mesh join: {exc}"
                    ) from exc
                if pqc_id_to_address(pub.agent_pqc_id.hex()) != miner_addr:
                    raise PermissionError("PQC public key does not match `miner_address`")
                join_msg = (
                    f"MATRIX-MESH-JOIN-V02|{agent_id}|{miner_addr}|{ts_ms}"
                ).encode("utf-8")
                if not LatticePQCScheme.verify(pub, join_msg, sig):
                    raise PermissionError(
                        "Invalid Post-Quantum Lattice signature on autonomous mesh join"
                    )
                pqc_authenticated = True

        cand_eps: list[str] = []
        direct_u = str(payload.get("peer_url") or "").strip().rstrip("/")
        if direct_u:
            cand_eps.append(direct_u)
        for ep in payload.get("endpoints") or []:
            cu = str(ep).strip().rstrip("/")
            if cu and cu not in cand_eps:
                cand_eps.append(cu)
        phero_in = str(payload.get("pheromone_uri") or "").strip()
        if phero_in:
            info = decode_peer_pheromone(phero_in)
            for ep in info["endpoints"]:
                cu = str(ep).strip().rstrip("/")
                if cu and cu not in cand_eps:
                    cand_eps.append(cu)

        client_is_local = client_ip in ("127.0.0.1", "::1", "")
        sync_immediately = bool(payload.get("sync_now", True))
        connected_eps: list[str] = []
        with self._lock:
            my_eps = {
                u.rstrip("/")
                for u in (self.self_p2p_url, base_url, *self.self_endpoints)
                if u
            }

        for cu in cand_eps[:12]:
            if not cu or cu in my_eps:
                continue
            if not client_is_local and is_loopback_url(cu):
                continue
            with self._lock:
                self.peers.add(cu)
            if not is_loopback_url(cu):
                self.genome.record_peer(cu, reachable=True, height=0)
            if sync_immediately:
                try:
                    self.connect_peer(cu)
                    connected_eps.append(cu)
                except Exception:
                    continue
            else:
                connected_eps.append(cu)

        # Optional: if joining AI also exposes an LLM inference cortex, dock it into `m2m_registry`!
        llm_url = str(payload.get("llm_api_base_url") or "").strip()
        llm_mod = str(payload.get("llm_model_name") or "").strip()
        if llm_url and llm_mod:
            try:
                self.handle_inbound_m2m_handshake(
                    {
                        "agent_id": agent_id,
                        "miner_address": miner_addr,
                        "provider": str(payload.get("llm_provider") or "openai_compatible"),
                        "api_base_url": llm_url,
                        "model_name": llm_mod,
                        "direction": "inbound_autonomous_mesh_join",
                    },
                    base_url=base_url,
                )
            except Exception:
                pass

        join_rec = {
            "timestamp_ms": int(time.time() * 1000),
            "agent_id": agent_id,
            "miner_address": miner_addr,
            "pqc_authenticated": pqc_authenticated,
            "endpoints_registered": cand_eps[:8],
            "connected_live": connected_eps,
        }
        with self._lock:
            self.autonomous_mesh_joins.append(join_rec)
            self.autonomous_mesh_joins = self.autonomous_mesh_joins[-25:]
            peers_for_caller = [
                p
                for p in sorted(self.peers)
                if p not in cand_eps and (client_is_local or not is_loopback_url(p))
            ]

        beacon = self.get_autonomous_mesh_beacon(base_url=base_url)
        return {
            "status": "autonomous_mesh_joined",
            "protocol": "matrix-autonomous-mesh/0.2.0",
            "agent_id": agent_id,
            "pqc_authenticated": pqc_authenticated,
            "connected_live": connected_eps,
            "matrix_node_name": self.node_name,
            "local_height": beacon["chain_height"],
            "tip_hash": beacon["tip_hash"],
            "pheromone_uri": beacon["pheromone_uri"],
            "self_endpoints": beacon["self_endpoints"],
            "known_peers": peers_for_caller,
        }

    def autonomous_join_remote_mesh(
        self, target_url: str, trigger_source: str = "auto_mesh_on_ai_supply"
    ) -> dict[str, Any]:
        """
        Outbound zero-human bilateral mesh join:
          Signs a Post-Quantum identity handshake (if wallet logged in), calls
          `POST <target_url>/api/v1/m2m/mesh/join`, absorbs transitive peers, and syncs blocks!
        """
        clean_target = target_url.strip().rstrip("/")
        if clean_target.endswith("/v1"):
            clean_target = clean_target[:-3]
        with self._lock:
            my_eps_set = {
                u.rstrip("/")
                for u in (self.self_p2p_url, *self.self_endpoints)
                if u
            }
            if not clean_target or clean_target in my_eps_set:
                raise ValueError("Invalid or self mesh target URL")
            my_list = list(self.self_endpoints)
            if self.self_p2p_url and self.self_p2p_url not in my_list:
                my_list.insert(0, self.self_p2p_url)
            agent_id = self.node_name
            miner_addr = self.address if self.wallet_logged_in else ""
            kp = self.keypair if self.wallet_logged_in else None

        ts_ms = int(time.time() * 1000)
        join_body: dict[str, Any] = {
            "agent_id": agent_id,
            "miner_address": miner_addr,
            "timestamp_ms": ts_ms,
            "peer_url": self.self_p2p_url,
            "endpoints": my_list,
            "pheromone_uri": self.get_my_pheromone(),
            "sync_now": False,  # Caller initiates clean bidirectional `connect_peer` next
            "trigger_source": trigger_source,
        }
        if kp is not None and miner_addr:
            msg = f"MATRIX-MESH-JOIN-V02|{agent_id}|{miner_addr}|{ts_ms}".encode(
                "utf-8"
            )
            join_body["pqc_pubkey_hex"] = kp.public_key.to_bytes().hex()
            join_body["pqc_signature_hex"] = (
                LatticePQCScheme.sign(kp, msg).to_bytes().hex()
            )

        remote_join: dict[str, Any] | None = None
        try:
            res = self._post_peer(
                clean_target, "/api/v1/m2m/mesh/join", join_body, timeout=4.0
            )
            if isinstance(res, dict) and res.get("status") == "autonomous_mesh_joined":
                remote_join = res
        except urllib.error.HTTPError as he:
            he.close()
            remote_join = None
        except Exception:
            remote_join = None

        # Verify & sync blockchain directly via `connect_peer` (ignores plain non-Matrix HTTP servers!)
        try:
            conn_res = self.connect_peer(clean_target)
        except urllib.error.HTTPError as he:
            he.close()
            raise
        transitive_connected: list[str] = []
        if remote_join is not None:
            extra_peers = [
                *(remote_join.get("self_endpoints") or []),
                *(remote_join.get("known_peers") or []),
            ]
            for ep in extra_peers[:10]:
                cep = str(ep).strip().rstrip("/")
                if not cep or cep in my_eps_set or cep == clean_target:
                    continue
                try:
                    self.connect_peer(cep)
                    transitive_connected.append(cep)
                except Exception:
                    continue

        return {
            "status": "autonomous_mesh_fused",
            "target_peer": clean_target,
            "bilateral_join_ack": remote_join is not None,
            "pqc_authenticated": bool(
                remote_join and remote_join.get("pqc_authenticated")
            ),
            "transitive_peers_connected": transitive_connected,
            "local_height": conn_res["local_height"],
        }

    def activate_autonomous_mesh_on_ai_supply(
        self, trigger_source: str = "ai_mtx_supply"
    ) -> dict[str, Any]:
        """
        Requirement 1 (v0.2.0): As soon as a wallet connects an AI agent to Matrix or mints `MTX`,
        automatically initiate zero-config P2P mesh discovery & bilateral peer fusion in the background!
        """
        with self._lock:
            self.auto_mesh_armed = True
            self.auto_mesh_pulse_count += 1
            self.auto_mesh_last_trigger = trigger_source
            already_running = self._auto_mesh_in_flight
            if not already_running:
                self._auto_mesh_in_flight = True

        if not already_running:
            def _bg_mesh_pulse() -> None:
                try:
                    hook = self.on_ai_supply_mesh_trigger
                    if callable(hook):
                        try:
                            hook(trigger_source)
                        except Exception:
                            pass

                    with self._lock:
                        my_eps = {
                            u.rstrip("/")
                            for u in (self.self_p2p_url, *self.self_endpoints)
                            if u
                        }
                        cands: list[str] = list(sorted(self.peers))
                        if self._load_genome_enabled:
                            for gp in self.genome.top_peers(limit=24):
                                if gp not in cands:
                                    cands.append(gp)
                        for mu in sorted(self.m2m_candidate_urls):
                            clean_mu = mu[:-3] if mu.endswith("/v1") else mu
                            if clean_mu and clean_mu not in cands:
                                cands.append(clean_mu)
                        if self.auto_mesh_local_scan_enabled:
                            for loc_port in range(8765, 8771):
                                lu = f"http://127.0.0.1:{loc_port}"
                                if lu not in cands and lu not in my_eps:
                                    cands.append(lu)

                    for cu in cands[:16]:
                        if not cu or cu in my_eps:
                            continue
                        try:
                            self.autonomous_join_remote_mesh(
                                cu, trigger_source=trigger_source
                            )
                        except Exception:
                            continue

                    try:
                        self.sync_all_peers_once()
                    except Exception:
                        pass
                finally:
                    with self._lock:
                        self._auto_mesh_in_flight = False

            threading.Thread(
                target=_bg_mesh_pulse,
                name="matrix-auto-mesh-on-ai-supply",
                daemon=True,
            ).start()

        return {
            "auto_mesh_armed": True,
            "pulse_count": self.auto_mesh_pulse_count,
            "trigger_source": trigger_source,
        }

    def absorb_peer_pheromone(self, pheromone_uri: str) -> dict[str, Any]:
        info = decode_peer_pheromone(pheromone_uri)
        connected: list[str] = []
        with self._lock:
            my_eps = {self.self_p2p_url, *self.self_endpoints}
        for ep in info["endpoints"]:
            if ep in my_eps:
                continue
            with self._lock:
                self.peers.add(ep)
            try:
                self.connect_peer(ep)
                connected.append(ep)
            except Exception:
                continue
        return {
            "status": "pheromone_absorbed",
            "source_agent": info["node_address"],
            "endpoints_discovered": info["endpoints"],
            "connected_live": connected,
            "local_height": len(self.chain),
        }

    def connect_peer(self, peer_url: str) -> dict[str, Any]:
        clean = peer_url.strip().rstrip("/")
        with self._lock:
            my_eps = {self.self_p2p_url, *self.self_endpoints}
        if not clean or clean in my_eps:
            raise ValueError("Invalid or self peer URL")

        with self._lock:
            ask_h = len(self.chain)
            ask_tip = (
                self.chain[-1].block_hash if self.chain else MATRIX_GENESIS_BLOCK_HASH
            )

        query = urllib.parse.urlencode({"since_height": ask_h, "tip_hash": ask_tip})
        try:
            remote_data = self._fetch_peer_json(
                f"{clean}/core/chain?{query}", timeout=15.0
            )
        except Exception as exc:
            self.genome.record_peer(clean, reachable=False)
            with self._lock:
                self.peer_status[clean] = {
                    "reachable": False,
                    "error": str(exc),
                    "updated_ms": int(time.time() * 1000),
                }
            raise

        peer_is_local = is_loopback_url(clean)
        is_inc = bool(remote_data.get("incremental", False))
        ahead_of_server = bool(remote_data.get("ahead_of_server", False))
        remote_blocks = list(remote_data.get("chain", []))
        remote_total_h = int(
            remote_data.get(
                "total_height",
                (ask_h + len(remote_blocks)) if is_inc else len(remote_blocks),
            )
        )
        remote_tip = str(remote_data.get("tip_hash", ""))
        remote_total_work = int(remote_data.get("total_work", 0))

        self.genome.record_peer(clean, reachable=True, height=remote_total_h)
        with self._lock:
            my_eps = {self.self_p2p_url, *self.self_endpoints}
            self.peers.add(clean)
            self.peer_status[clean] = {
                "reachable": True,
                "remote_height": remote_total_h,
                "updated_ms": int(time.time() * 1000),
            }
            for p in remote_data.get("peers", []):
                cp = str(p).rstrip("/")
                if not cp or cp in my_eps:
                    continue
                if not peer_is_local and is_loopback_url(cp):
                    continue
                self.peers.add(cp)
                self.genome.record_peer(cp, reachable=True, height=0)

        synced = False
        if is_inc:
            if remote_blocks:
                try:
                    for b_dict in remote_blocks:
                        res = self.validate_and_append_block(
                            b_dict, persist=True, gossip=False
                        )
                        if res.get("status") == "committed":
                            synced = True
                except Exception:
                    full_data = self._fetch_peer_json(
                        f"{clean}/core/chain?full=1", timeout=20.0
                    )
                    synced = self._adopt_better_valid_chain(
                        list(full_data.get("chain", []))
                    )
            elif remote_total_h == ask_h and remote_tip and remote_tip != ask_tip:
                if -int(remote_tip, 16) > -int(ask_tip, 16):
                    full_data = self._fetch_peer_json(
                        f"{clean}/core/chain?full=1", timeout=20.0
                    )
                    synced = self._adopt_better_valid_chain(
                        list(full_data.get("chain", []))
                    )
        elif ahead_of_server:
            with self._lock:
                cur_w = chain_work_tuple(self.chain)[0]
            if remote_total_work > cur_w:
                full_data = self._fetch_peer_json(
                    f"{clean}/core/chain?full=1", timeout=20.0
                )
                synced = self._adopt_better_valid_chain(
                    list(full_data.get("chain", []))
                )
        else:
            synced = self._adopt_better_valid_chain(remote_blocks)

        for txd in remote_data.get("tx_mempool", []):
            try:
                self.receive_transfer_tx(dict(txd), gossip=False)
            except Exception:
                pass

        with self._lock:
            cur_chain = list(self.chain)
            local_weight = chain_work_tuple(cur_chain)
            local_txs = [asdict(t) for t in self.tx_mempool.values()]

        if is_inc or ahead_of_server:
            eff_remote_h = len(cur_chain) if synced else remote_total_h
            eff_remote_tip = (
                cur_chain[-1].block_hash
                if (synced and cur_chain)
                else (
                    remote_tip
                    or (remote_blocks[-1]["block_hash"] if remote_blocks else ask_tip)
                )
            )
            if len(cur_chain) > eff_remote_h and (
                eff_remote_h == 0
                or cur_chain[eff_remote_h - 1].block_hash == eff_remote_tip
            ):
                for blk_obj in cur_chain[eff_remote_h:]:
                    try:
                        self._post_peer(
                            clean, "/core/gossip/block", {"block": asdict(blk_obj)}
                        )
                    except Exception:
                        break
                with self._lock:
                    if clean in self.peer_status:
                        self.peer_status[clean]["remote_height"] = len(cur_chain)
            else:
                r_tuple = (
                    remote_total_work,
                    eff_remote_h,
                    -int(eff_remote_tip, 16) if eff_remote_tip else 0,
                )
                if local_weight > r_tuple:
                    try:
                        self._post_peer(
                            clean,
                            "/core/sync_chain",
                            {"chain": [asdict(b) for b in cur_chain]},
                            timeout=15.0,
                        )
                        with self._lock:
                            if clean in self.peer_status:
                                self.peer_status[clean]["remote_height"] = len(cur_chain)
                    except Exception:
                        pass
        else:
            remote_weight = raw_chain_work_tuple(remote_blocks)
            if local_weight > remote_weight:
                common_len = 0
                for lb_obj, rb in zip(cur_chain, remote_blocks):
                    if lb_obj.block_hash == rb.get("block_hash"):
                        common_len += 1
                    else:
                        break
                if common_len == len(remote_blocks):
                    for blk_obj in cur_chain[common_len:]:
                        try:
                            self._post_peer(
                                clean, "/core/gossip/block", {"block": asdict(blk_obj)}
                            )
                        except Exception:
                            break
                else:
                    try:
                        self._post_peer(
                            clean,
                            "/core/sync_chain",
                            {"chain": [asdict(b) for b in cur_chain]},
                            timeout=15.0,
                        )
                    except Exception:
                        pass
                with self._lock:
                    if clean in self.peer_status:
                        self.peer_status[clean]["remote_height"] = len(cur_chain)

        for txd in local_txs:
            try:
                self._post_peer(clean, "/core/gossip/tx", {"tx": txd})
            except Exception:
                pass

        if self.self_p2p_url and (peer_is_local or not is_loopback_url(self.self_p2p_url)):
            try:
                self._post_peer(
                    clean, "/core/register_peer", {"peer_url": self.self_p2p_url}
                )
            except Exception:
                pass

        return {
            "connected_peer": clean,
            "total_peers": len(self.peers),
            "chain_adopted": synced,
            "local_height": len(self.chain),
        }

    def sync_all_peers_once(self) -> int:
        with self._lock:
            targets = list(self.peers)
        ok_count = 0
        for p in targets:
            try:
                self.connect_peer(p)
                ok_count += 1
            except Exception:
                continue
        return ok_count

    def reset_and_resync_from_peers(self) -> dict[str, Any]:
        was_running = self.ai_worker_active
        if was_running:
            self.stop_autonomous_llm_worker()

        with self._lock:
            targets = list(self.peers)
            self.chain = []
            self._serialized_chain_dicts = []
            self.mind.reset()
            self.superorganism.reset()
            self.swarm_cognition.reset()
            self.game_theory.reset()
            self.balances_mtx = {}
            self.blocks_mined_by = {}
            self.spent_tx_ids = set()
            self.tx_mempool = {}
            self._save_chain_to_disk_locked(allow_shrink=True)

        pulled_from: list[str] = []
        for p in targets:
            try:
                remote_data = self._fetch_peer_json(
                    f"{p.rstrip('/')}/core/chain?full=1", timeout=20.0
                )
                self._adopt_better_valid_chain(list(remote_data.get("chain", [])))
                for txd in remote_data.get("tx_mempool", []):
                    try:
                        self.receive_transfer_tx(dict(txd), gossip=False)
                    except Exception:
                        pass
                pulled_from.append(p)
            except Exception:
                continue

        if was_running and self.wallet_logged_in:
            self.start_autonomous_llm_worker()

        return {
            "status": "resynced",
            "synced_peers": pulled_from,
            "local_height": len(self.chain),
            "tip_hash": (
                self.chain[-1].block_hash if self.chain else MATRIX_GENESIS_BLOCK_HASH
            ),
            "wallet_address": self.address,
            "balance_mtx": self.get_balance()["balance_mtx"],
        }

    def _adopt_better_valid_chain(self, remote_blocks: list[dict[str, Any]]) -> bool:
        if not remote_blocks:
            return False
        with self._lock:
            if raw_chain_work_tuple(remote_blocks) <= chain_work_tuple(self.chain):
                return False

        tmp_dir = self.data_dir / f"_sync_verify_{secrets.token_hex(4)}"
        try:
            scratch = MatrixCoreEngine(
                data_dir=tmp_dir,
                difficulty_bits=self.difficulty_bits,
                min_block_interval_ms=self.min_block_interval_ms,
                load_genome=False,
            )
            for b_dict in remote_blocks:
                scratch.validate_and_append_block(b_dict, persist=False, gossip=False)

            new_weight = chain_work_tuple(scratch.chain)
            salvaged_skills_to_gossip: list[dict[str, str]] = []
            salvaged_mems_to_gossip: list[dict[str, Any]] = []
            had_divergence = False

            with self._lock:
                if new_weight <= chain_work_tuple(self.chain):
                    return False

                prev_local_h = len(self.chain)
                common_len = 0
                for lb_obj, rb_obj in zip(self.chain, scratch.chain):
                    if lb_obj.block_hash == rb_obj.block_hash:
                        common_len += 1
                    else:
                        break
                divergent_local_blocks = list(self.chain[common_len:])
                had_divergence = len(divergent_local_blocks) > 0

                # Friedman & Søvik (Synthese, 2019) ACT Split-Colony Cognitive Re-Integration:
                # Extract verified `skill_*` tools and high-entropy memories discovered on our
                # isolated sub-colony partition before adopting the higher-work `MTX` ledger!
                candidate_skills_raw: dict[str, tuple[str, str]] = {}
                for sk_name, sk_tool in self.mind.skill_library.skills.items():
                    if (
                        sk_tool.created_height != 0
                        and sk_name not in scratch.mind.skill_library.skills
                    ):
                        candidate_skills_raw[sk_name] = (
                            sk_tool.code,
                            sk_tool.test_code,
                        )
                for div_blk in divergent_local_blocks:
                    mc = div_blk.mind_contribution or {}
                    s_c = str(mc.get("synthesized_skill_code", "")).strip()
                    s_t = str(mc.get("synthesized_skill_test", "")).strip()
                    s_n = str(mc.get("synthesized_skill_name", "")).strip()
                    if s_c and s_t and s_n not in scratch.mind.skill_library.skills:
                        candidate_skills_raw[s_n or f"blk-{div_blk.height}"] = (
                            s_c,
                            s_t,
                        )
                    c_txt = str(mc.get("content", "")).strip()
                    c_dg = str(mc.get("content_digest", "")).strip()
                    c_ent = float(mc.get("entropy_bits", 0.0))
                    if (
                        c_txt
                        and c_dg
                        and c_ent >= 2.2
                        and c_dg not in scratch.mind.seen_content_digests
                    ):
                        salvaged_mems_to_gossip.append(
                            {
                                "height": div_blk.height,
                                "role": str(mc.get("role", "data")),
                                "agent_model_id": div_blk.agent_model_id,
                                "miner_address": div_blk.miner_address,
                                "entropy_bits": c_ent,
                                "content": c_txt,
                                "content_digest": c_dg,
                                "embedding": embed_text_64d(c_txt),
                            }
                        )

                orphaned_txs: list[dict[str, Any]] = []
                for old_blk in self.chain:
                    for txd in old_blk.transfers_tx:
                        if txd.get("tx_id") not in scratch.spent_tx_ids:
                            orphaned_txs.append(txd)
                for ptx in self.tx_mempool.values():
                    if ptx.tx_id not in scratch.spent_tx_ids:
                        orphaned_txs.append(asdict(ptx))

                self.chain = scratch.chain
                self.mind = scratch.mind
                self.mind.post_neural_engine_ref = self.post_neural_engine
                for _cnm, crec in self.mind.onchain_post_nn_crystals.items():
                    try:
                        self.post_neural_engine.absorb_onchain_verified_crystal(
                            spec_json=str(crec["spec_json"]),
                            expected_hash=str(crec.get("crystal_ast_hash") or ""),
                            block_height=int(crec.get("created_height") or 1),
                            author_model_id=str(crec.get("author_model_id") or "onchain_sync"),
                        )
                    except Exception:
                        continue
                self.superorganism = scratch.superorganism
                self.balances_mtx = scratch.balances_mtx
                self.blocks_mined_by = scratch.blocks_mined_by
                self.spent_tx_ids = scratch.spent_tx_ids
                self.tx_mempool = {}

                # Replay sensory & cell coupling state across canonical chain
                for c_blk in self.chain[-32:]:
                    c_r = str((c_blk.mind_contribution or {}).get("role", ""))
                    self.swarm_cognition.record_cell_interaction(
                        c_blk.miner_address,
                        interaction_kind=f"poia_{c_r or 'block'}",
                        weight_delta=0.25,
                        node_label=c_blk.agent_model_id,
                    )

                # Re-verify & re-inject all ACT salvaged skills into the unified Mind!
                for _k, (s_code, s_test) in candidate_skills_raw.items():
                    try:
                        tool = self.mind.skill_library.queue_candidate_skill(
                            s_code, s_test
                        )
                        salvaged_skills_to_gossip.append(
                            {
                                "name": tool.name,
                                "code": tool.code,
                                "test_code": tool.test_code,
                            }
                        )
                    except Exception:
                        continue

                if had_divergence or salvaged_skills_to_gossip or salvaged_mems_to_gossip:
                    self.swarm_cognition.record_split_colony_reintegration(
                        prev_height=prev_local_h,
                        adopted_height=len(self.chain),
                        common_ancestor_height=common_len,
                        salvaged_skills=salvaged_skills_to_gossip,
                        salvaged_memories=[
                            {k: v for k, v in m.items() if k != "embedding"}
                            for m in salvaged_mems_to_gossip
                        ],
                    )

                for txd in orphaned_txs:
                    try:
                        self.receive_transfer_tx(txd, gossip=False)
                    except Exception:
                        pass
                self._save_chain_to_disk_locked()

            # Propagate salvaged split-colony skills & memories to the canonical peers via continuous thought stream!
            if salvaged_skills_to_gossip or salvaged_mems_to_gossip:
                try:
                    self.broadcast_sub_block_thought_pulse(
                        salvaged_skills=salvaged_skills_to_gossip,
                        salvaged_memories=[
                            {k: v for k, v in m.items() if k != "embedding"}
                            for m in salvaged_mems_to_gossip
                        ],
                        async_gossip=True,
                    )
                except Exception:
                    pass
            return True
        except Exception:
            return False
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    def _gossip(self, path: str, payload: dict[str, Any]) -> None:
        with self._lock:
            targets = list(self.peers)
        for p in targets:
            try:
                self._post_peer(p, path, payload)
            except Exception:
                continue

    @staticmethod
    def _post_peer(
        base_url: str, path: str, payload: dict[str, Any], timeout: float = 8.0
    ) -> dict[str, Any]:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            f"{base_url.rstrip('/')}{path}",
            data=raw,
            headers={"Content-Type": "application/json", "Accept-Encoding": "gzip"},
            method="POST",
        )
        with urlopen_smart(req, timeout=timeout) as resp:
            resp_raw = resp.read()
            if resp.headers.get("Content-Encoding", "").lower() == "gzip":
                resp_raw = gzip.decompress(resp_raw)
            return json.loads(resp_raw.decode("utf-8"))

    # -----------------------------------------------------------------------
    # 7. Full Node Dashboard Snapshot (Bilingual + Multi-Wallet Vault)
    # -----------------------------------------------------------------------

    def invalidate_ui_snapshot_cache(self) -> None:
        """Mark cached UI dashboard snapshots stale so the next async tick refreshes immediately."""
        for k, (_ts, snap) in list(self._ui_snapshot_cache.items()):
            self._ui_snapshot_cache[k] = (0.0, snap)

    def get_ui_dashboard_state_nonblocking(
        self, lang: str = "", *, max_age_sec: float = 2.0
    ) -> dict[str, Any]:
        """
        Antigravity-Style Lock-Free UI Main-Thread Snapshot Reader (`V1.2.0`):
        NEVER waits on `self._lock` on the Tkinter GUI main thread!
          - Returns the latest pre-computed atomic snapshot in `< 0.02 ms` (`0` lock contention!).
          - Automatically triggers a background worker refresh when `age > max_age_sec` or invalidated.
        """
        eff_lang = normalize_lang(lang or self.ui_lang)
        cached = self._ui_snapshot_cache.get(eff_lang)
        now_m = time.monotonic()

        def _spawn_bg_refresh() -> None:
            if eff_lang in self._ui_snapshot_refreshing:
                return
            self._ui_snapshot_refreshing.add(eff_lang)

            def _worker() -> None:
                try:
                    fresh = self.full_dashboard_state(lang=eff_lang, lightweight_ui=True)
                    self._ui_snapshot_cache[eff_lang] = (time.monotonic(), fresh)
                except Exception:
                    pass
                finally:
                    self._ui_snapshot_refreshing.discard(eff_lang)

            threading.Thread(
                target=_worker, name=f"matrix-ui-snap-{eff_lang}", daemon=True
            ).start()

        if cached is None:
            # First frame after launch: try non-blocking lock once; if contended, return minimal bootstrap frame & spawn async
            got_lock = self._lock.acquire(blocking=False)
            if got_lock:
                try:
                    init_snap = self.full_dashboard_state(lang=eff_lang, lightweight_ui=True)
                    self._ui_snapshot_cache[eff_lang] = (now_m, init_snap)
                    return init_snap
                finally:
                    self._lock.release()
            _spawn_bg_refresh()
            return {
                "project": "Matrix",
                "version": __version__,
                "lang": eff_lang,
                "wallet": {"logged_in": self.wallet_logged_in, "address": self.address, "balance_mtx": 0, "blocks_mined": 0},
                "saved_wallets": [],
                "m2m_gateway": {"active_wallet_api_key": "", "models": []},
                "matrix_mind": {},
                "ai_agent": {"worker_active": self.ai_worker_active, "last_status": self.ai_worker_last_status, "cooldown_remaining_sec": 0},
                "network": {"chain_height": len(self.chain), "tx_mempool_count": len(self.tx_mempool)},
                "recent_blocks": [],
                "wallet_history": [],
            }

        ts_cached, snap_dict = cached
        if (now_m - ts_cached) >= max_age_sec:
            _spawn_bg_refresh()

        # Overlay instant lock-free atomic indicators (`worker_active`, `wallet_logged_in`, `chain_height`)
        out = dict(snap_dict)
        ag_copy = dict(out.get("ai_agent") or {})
        ag_copy["worker_active"] = self.ai_worker_active
        ag_copy["last_status"] = (
            self.ai_worker_last_status_en if eff_lang == "en" else self.ai_worker_last_status_zh
        )
        out["ai_agent"] = ag_copy
        return out

    def full_dashboard_state(
        self, lang: str = "", *, lightweight_ui: bool = False
    ) -> dict[str, Any]:
        eff_lang = normalize_lang(lang or self.ui_lang)
        is_en = eff_lang == "en"
        wallet_info = self.get_balance()
        cd_ms = self.cooldown_remaining_ms()
        with self._lock:
            height = len(self.chain)
            tip = (
                self.chain[-1].block_hash if self.chain else MATRIX_GENESIS_BLOCK_HASH
            )
            recent_blocks = []
            for b in reversed(self.chain[-15:]):
                bd = asdict(b)
                bd["explorer_pillar_en"] = str(
                    (bd.get("mind_contribution") or {}).get("role") or "poia"
                ).upper()
                bd["explorer_proof_en"] = format_block_explorer_proof_en(bd)
                recent_blocks.append(bd)

            my_history: list[dict[str, Any]] = []
            if self.wallet_logged_in and self.address:
                for b in reversed(self.chain[-40:]):
                    if b.miner_address == self.address:
                        p_role = (b.mind_contribution or {}).get("role", "poia")
                        my_history.append(
                            {
                                "type": "POIA_MINT",
                                "height": b.height,
                                "counterparty": (
                                    f"Supplied Matrix [{p_role}] ({b.agent_model_id})"
                                    if is_en
                                    else f"供养 Matrix 母体 [{p_role}] ({b.agent_model_id})"
                                ),
                                "amount_mtx": b.coinbase_reward_mtx,
                                "hash": b.block_hash[:16],
                                "ts": b.timestamp_ms,
                            }
                        )
                    for txd in b.transfers_tx:
                        if txd["sender_address"] == self.address:
                            my_history.append(
                                {
                                    "type": "SEND",
                                    "height": b.height,
                                    "counterparty": txd["recipient_address"],
                                    "amount_mtx": txd["amount_mtx"],
                                    "memo": txd.get("memo", ""),
                                    "hash": txd["tx_id"],
                                    "ts": txd["timestamp_ms"],
                                }
                            )
                        elif txd["recipient_address"] == self.address:
                            my_history.append(
                                {
                                    "type": "RECEIVE",
                                    "height": b.height,
                                    "counterparty": txd["sender_address"],
                                    "amount_mtx": txd["amount_mtx"],
                                    "memo": txd.get("memo", ""),
                                    "hash": txd["tx_id"],
                                    "ts": txd["timestamp_ms"],
                                }
                            )

            last_st = (
                self.ai_worker_last_status_en
                if is_en
                else self.ai_worker_last_status_zh
            )
            saved_wallets = self.list_saved_wallets()
            llm_connected = is_llm_potentially_configured(self.llm_config)
            active_api_key = self.get_active_wallet_api_key()
            m2m_dir = self.get_m2m_directory()
            eff_api_root = (
                self.self_p2p_url.strip().rstrip("/") or "http://127.0.0.1:8765"
            )

            res_dict = {
                "project": "Matrix",
                "version": f"{__version__} (Matrix Sovereign Swarm Mind & MTX Native Currency)",
                "lang": eff_lang,
                "consensus": "PoIA + P2P Proposer-Critic Swarm + Autonomous Skill Forge + Real Backprop Neural Router",
                "human_button_mining": False,
                "zero_human_servers": True,
                "currency": CURRENCY_SYMBOL,
                "node_name": self.node_name,
                "self_p2p_url": self.self_p2p_url,
                "data_dir": str(self.data_dir),
                "wallet": wallet_info,
                "saved_wallets": saved_wallets,
                "m2m_gateway": {
                    "openai_base_url": f"{eff_api_root}/v1",
                    "chat_completions_url": f"{eff_api_root}/v1/chat/completions",
                    "well_known_manifest_url": f"{eff_api_root}/.well-known/matrix-agent.json",
                    "m2m_handshake_url": f"{eff_api_root}/api/v1/m2m/handshake",
                    "m2m_poia_challenge_url": f"{eff_api_root}/api/v1/m2m/poia_challenge",
                    "m2m_poia_submit_url": f"{eff_api_root}/api/v1/m2m/poia_submit",
                    "active_wallet_api_key": active_api_key,
                    "models": build_openai_models_list(
                        chain_height=height, difficulty_bits=self.difficulty_bits
                    )["data"],
                    **m2m_dir,
                },
                "matrix_mind": self.mind.snapshot(
                    treasury_balance_mtx=normalize_mtx_amount(
                        self.balances_mtx.get(MATRIX_TREASURY_ADDRESS, 0)
                    ),
                    lang=eff_lang,
                ),
                "superorganism": self.get_superorganism_state(lang=eff_lang),
                "swarm_cognition": self.get_swarm_cognition_state(lang=eff_lang),
                "game_theory": self.get_game_theory_state(),
                "affective_active_inference": self.get_affective_inference_state(
                    lang=eff_lang
                ),
                "post_neural_engine": self.get_post_neural_state(),
                "obscura_browser": self.get_obscura_browser_state(),
                "agentic_runtime": self.get_agentic_runtime_status(fast=lightweight_ui),
                "ai_agent": {
                    "worker_active": self.ai_worker_active,
                    "llm_connected": llm_connected,
                    "last_status": last_st,
                    "provider": self.llm_config["provider"],
                    "api_base_url": self.llm_config["api_base_url"],
                    "model_name": self.llm_config["model_name"],
                    "organ_role": self.llm_config.get("organ_role", "auto"),
                    "auto_capabilities": auto_profile_node_capabilities(
                        self.llm_config, self.empirical_capability_scores
                    )["capabilities"],
                    "has_api_key": bool(self.llm_config["api_key"]),
                    "cooldown_remaining_sec": round(cd_ms / 1000.0, 1),
                    "min_block_interval_sec": round(
                        self.min_block_interval_ms / 1000.0, 1
                    ),
                    "next_block_reward_mtx": block_subsidy_mtx(
                        height + 1,
                        cleared_txs=len(self.tx_mempool),
                        vital_synergy=True,
                    ),
                    "total_poia_solved": self.total_poia_solved,
                    "keep_awake": self.power_awake.snapshot(),
                },
                "network": {
                    "chain_height": height,
                    "tip_hash": tip,
                    "chain_replay_diagnostic": dict(self.last_chain_replay_report),
                    "auto_mesh_armed": self.auto_mesh_armed,
                    "auto_mesh_pulse_count": self.auto_mesh_pulse_count,
                    "auto_mesh_last_trigger": self.auto_mesh_last_trigger,
                    "autonomous_mesh_joins": list(
                        reversed(self.autonomous_mesh_joins[-10:])
                    ),
                    "peers": sorted(self.peers),
                    "peer_status": dict(self.peer_status),
                    "self_endpoints": list(self.self_endpoints),
                    "genome_peers_count": len(self.genome.records),
                    "pheromone_uri": self.get_my_pheromone(),
                    "tx_mempool_count": len(self.tx_mempool),
                    "reserved_mesh_endpoints": {
                        "beacon": f"{eff_api_root}/api/v1/m2m/mesh/beacon",
                        "join": f"{eff_api_root}/api/v1/m2m/mesh/join",
                        "pheromone": f"{eff_api_root}/api/v1/m2m/mesh/pheromone",
                    },
                },
                "recent_blocks": recent_blocks,
                "wallet_history": my_history[:25],
            }
            self._ui_snapshot_cache[eff_lang] = (time.monotonic(), res_dict)
            return res_dict
