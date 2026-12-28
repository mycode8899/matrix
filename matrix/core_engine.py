"""
Matrix Core v0.1.1 — Clean Genesis (`#0`) Blockchain, Post-Quantum `MTX` Wallet,
P2P Swarm Reasoning Coordinator & O(1) Incremental Mesh Consensus Engine.

Genesis Specification:
  - Currency Name & Symbol: Matrix (`MTX`)
  - Address Format: `matrix1<32-hex-pqc-id>` (Post-Quantum Module-LWE / Module-SIS)
  - Genesis Pre-Mine: `0 MTX` (100% Fair Launch from Block #0)
  - Base Block Subsidy: `50 MTX` (halves every `210,000` blocks; max base supply `20,370,000 MTX`)
  - Vital Need Bonus: `+25% MTX` (`62 MTX`) for supplying scarcest life-support pillar
  - Code & Tool Evolution Bonus: `+30% MTX` (`65 MTX`) for `evolve` upgrades
  - Transfer Clearing Bonus: `+10% MTX` per PQC `MTX` transfer confirmed
  - Two-Way Economy: 40% direct P2P inference reward + 60% Matrix Treasury (`50%` recycled as dividends)
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import gzip
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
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
from matrix.network_http import urlopen_smart
from matrix.poia_cognitive import (
    MIN_BLOCK_INTERVAL_MS,
    call_external_llm_for_poia,
    compute_poia_answer_hash,
    expected_poia_hash_for_block,
    generate_public_poia_challenge,
)
from matrix.swarm_inference import (
    generate_node_critic_crossover,
    generate_node_proposal,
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
        raise ValueError(f"无效的 Matrix 抗量子钱包地址 (应为 matrix1 + 32位十六进制): {address}")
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
    """8x8 int16 tensor contraction binding witness (960 FLOPs per hash step)."""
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
    """Post-Quantum Lattice signed direct `MTX` transfer transaction."""

    tx_id: str
    sender_address: str
    sender_pubkey_hex: str
    recipient_address: str
    amount_mtx: int
    memo: str
    timestamp_ms: int
    nonce: int
    pqc_signature_hex: str

    @staticmethod
    def signing_bytes(
        sender_address: str,
        recipient_address: str,
        amount_mtx: int,
        memo: str,
        timestamp_ms: int,
        nonce: int,
    ) -> bytes:
        canonical = json.dumps(
            {
                "from": sender_address,
                "to": recipient_address,
                "amount_mtx": amount_mtx,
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
            if int(self.amount_mtx) <= 0:
                return False
            msg = self.signing_bytes(
                self.sender_address,
                self.recipient_address,
                int(self.amount_mtx),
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
    """Clean Genesis Matrix Sovereign Block (`v0.1.1+`, forward-compatible across upgrades)."""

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
    """Core Sovereign Engine for Matrix (`MTX`) v0.1.1."""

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
        self.chain_path = self.data_dir / "chain_matrix_v01.json"
        self.llm_config_path = self.data_dir / "llm_agent_config.json"

        self.node_name, self.master_seed, self.keypair = self._load_or_create_keystore(
            node_name
        )
        self.address = pqc_id_to_address(self.keypair.agent_pqc_id.hex())
        self.difficulty_bits = max(1, min(20, difficulty_bits))
        self.min_block_interval_ms = max(0, int(min_block_interval_ms))
        self.self_p2p_url = self_p2p_url

        self.chain: list[MatrixBlock] = []
        self.mind = MatrixMind()
        self.spent_tx_ids: set[str] = set()
        self.balances_mtx: dict[str, int] = {}
        self.blocks_mined_by: dict[str, int] = {}
        self.tx_mempool: dict[str, SignedTransferTx] = {}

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
        self.ai_worker_active = False
        self.ai_worker_last_status = "未启动（创世高度 #0 · 请通过 MCP 接入智能体，或在下方绑定大模型供养 Matrix 母体赚取首批 MTX）"
        self._worker_thread: threading.Thread | None = None
        self._worker_stop = threading.Event()

        self.hashrate_hps: float = 0.0
        self.useful_flops_per_sec: float = 0.0
        self.total_poia_solved: int = 0
        self.tx_nonce_counter: int = int(time.time() * 1000) % 1_000_000
        self._disk_original_height: int = 0

        self._load_chain_from_disk()

    # -----------------------------------------------------------------------
    # 1. Persistent Keystore, LLM Config & Anti-Zeroing Disk Ledger
    # -----------------------------------------------------------------------

    def _load_or_create_keystore(
        self, default_name: str
    ) -> tuple[str, bytes, PQCKeyPair]:
        if self.keystore_path.exists():
            data = json.loads(self.keystore_path.read_text(encoding="utf-8"))
            seed = bytes.fromhex(data["master_seed_hex"])
            kp = LatticePQCScheme.keygen(seed)
            return data.get("node_name", default_name), seed, kp

        seed = secrets.token_bytes(32)
        kp = LatticePQCScheme.keygen(seed)
        payload = {
            "version": __version__,
            "currency": CURRENCY_SYMBOL,
            "node_name": default_name,
            "address": pqc_id_to_address(kp.agent_pqc_id.hex()),
            "pqc_pubkey_hex": kp.public_key.to_bytes().hex(),
            "master_seed_hex": seed.hex(),
            "created_at": int(time.time()),
        }
        self.keystore_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        try:
            os.chmod(self.keystore_path, 0o600)
        except OSError:
            pass
        return default_name, seed, kp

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
        with self._lock:
            keep_key = (
                api_key if api_key != "***" else self.llm_config.get("api_key", "")
            )
            self.llm_config = {
                "provider": provider.strip().lower() or "ollama",
                "api_base_url": api_base_url.strip(),
                "model_name": model_name.strip(),
                "api_key": keep_key.strip(),
                "organ_role": clean_organ,
            }
            self.llm_config_path.write_text(
                json.dumps(self.llm_config, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            try:
                os.chmod(self.llm_config_path, 0o600)
            except OSError:
                pass
        return {
            "status": "saved",
            "provider": self.llm_config["provider"],
            "api_base_url": self.llm_config["api_base_url"],
            "model_name": self.llm_config["model_name"],
            "organ_role": self.llm_config["organ_role"],
            "has_api_key": bool(self.llm_config["api_key"]),
        }

    def export_wallet_backup(self) -> dict[str, Any]:
        return {
            "version": __version__,
            "currency": CURRENCY_SYMBOL,
            "node_name": self.node_name,
            "address": self.address,
            "pqc_pubkey_hex": self.keypair.public_key.to_bytes().hex(),
            "master_seed_hex": self.master_seed.hex(),
            "warning": "Keep master_seed_hex strictly private! Anyone with this seed controls your MTX balance.",
        }

    def _load_chain_from_disk(self) -> None:
        if not self.chain_path.exists():
            return
        try:
            raw_blocks = json.loads(self.chain_path.read_text(encoding="utf-8"))
        except Exception:
            return
        if not isinstance(raw_blocks, list):
            return
        self._disk_original_height = len(raw_blocks)
        for idx, b_dict in enumerate(raw_blocks):
            try:
                self.validate_and_append_block(b_dict, persist=False, gossip=False)
            except Exception:
                bak_path = self.chain_path.with_name(
                    f"chain_matrix_v01.bak_{int(time.time())}_at_{idx}.json"
                )
                if not bak_path.exists():
                    try:
                        shutil.copy2(self.chain_path, bak_path)
                    except Exception:
                        pass
                break

    def _save_chain_to_disk_locked(self, allow_shrink: bool = False) -> None:
        if not allow_shrink and len(self.chain) < self._disk_original_height:
            return
        self._disk_original_height = len(self.chain)
        tmp_path = self.chain_path.with_suffix(".tmp")
        data = [asdict(b) for b in self.chain]
        tmp_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        tmp_path.replace(self.chain_path)

    # -----------------------------------------------------------------------
    # 2. `MTX` Wallet Balance & Block Cooldown
    # -----------------------------------------------------------------------

    def get_balance(self, address: str | None = None) -> dict[str, Any]:
        addr = address or self.address
        with self._lock:
            bal = int(self.balances_mtx.get(addr, 0))
            mined_cnt = self.blocks_mined_by.get(addr, 0)
        trust_score = round(min(0.999, 0.900 + mined_cnt * 0.005), 4)
        return {
            "address": addr,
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
        elapsed = int(time.time() * 1000) - last_ts
        return max(0, self.min_block_interval_ms - elapsed)

    # -----------------------------------------------------------------------
    # 3. Direct Post-Quantum `MTX` Transfers
    # -----------------------------------------------------------------------

    def _available_balance_locked(self, addr: str) -> int:
        cur = self.balances_mtx.get(addr, 0)
        pending_tx = sum(
            int(ptx.amount_mtx)
            for ptx in self.tx_mempool.values()
            if ptx.sender_address == addr
        )
        return cur - pending_tx

    def create_and_submit_transfer(
        self,
        recipient_address: str,
        amount_mtx: int,
        memo: str = "",
    ) -> dict[str, Any]:
        address_to_pqc_id(recipient_address)
        amt = int(amount_mtx)
        if amt <= 0:
            raise ValueError("转账金额必须大于 0 MTX")

        with self._lock:
            avail = self._available_balance_locked(self.address)
            if amt > avail:
                raise ValueError(
                    f"MTX 余额不足: 可用 {avail} MTX, 尝试发送 {amt} MTX（请先让你的 AI 智能体供养 Matrix 母体赚取 MTX！）"
                )
            self.tx_nonce_counter += 1
            nonce = self.tx_nonce_counter

        ts_ms = int(time.time() * 1000)
        msg = SignedTransferTx.signing_bytes(
            self.address, recipient_address, amt, memo, ts_ms, nonce
        )
        tx_id = hashlib.blake2b(msg, digest_size=16).hexdigest()
        sig = LatticePQCScheme.sign(self.keypair, msg)
        tx = SignedTransferTx(
            tx_id=tx_id,
            sender_address=self.address,
            sender_pubkey_hex=self.keypair.public_key.to_bytes().hex(),
            recipient_address=recipient_address,
            amount_mtx=amt,
            memo=memo,
            timestamp_ms=ts_ms,
            nonce=nonce,
            pqc_signature_hex=sig.to_bytes().hex(),
        )
        self.receive_transfer_tx(asdict(tx), gossip=True)
        return {"status": "tx_queued_in_mempool", "tx_id": tx_id, "amount_mtx": amt}

    def receive_transfer_tx(
        self, tx_dict: dict[str, Any], gossip: bool = False
    ) -> dict[str, Any]:
        tx = SignedTransferTx(**tx_dict)
        if not tx.verify():
            raise PermissionError("Invalid PQC signature or malformed MTX transfer tx")

        with self._lock:
            if tx.tx_id in self.spent_tx_ids:
                raise ValueError("Transaction already confirmed on chain")
            if tx.tx_id in self.tx_mempool:
                return {"status": "already_in_mempool", "tx_id": tx.tx_id}
            if int(tx.amount_mtx) > self.balances_mtx.get(tx.sender_address, 0):
                raise ValueError("Sender lacks sufficient MTX balance on chain")
            self.tx_mempool[tx.tx_id] = tx

        if gossip:
            self._gossip("/core/gossip/tx", {"tx": tx_dict})
        return {"status": "accepted", "tx_id": tx.tx_id}

    # -----------------------------------------------------------------------
    # 4. P2P Swarm Reasoning, Skill Forge & PoIA Block Minting
    # -----------------------------------------------------------------------

    def list_mind_skills(self) -> dict[str, Any]:
        with self._lock:
            return {
                "skill_count": len(self.mind.skill_library.skills),
                "skill_root_hash": self.mind.skill_library.skill_root_hash,
                "pending_queued_count": len(self.mind.skill_library.pending_queue),
                "skills": self.mind.skill_library.list_skills(),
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
                    payload.get("angle_hint", "分布式异构神经元推理与 Python 沙箱验算")
                ),
                temperature=float(payload.get("temperature", 0.25)),
                timeout=22.0,
            )
            return {"status": "proposal_generated", "proposal": prop}
        except Exception as exc:
            return {"status": "no_live_llm", "error": str(exc)}

    def handle_peer_infer_critic(self, payload: dict[str, Any]) -> dict[str, Any]:
        if int(payload.get("hop", 0)) != 0:
            return {"status": "hop_limit_exceeded", "error": "non_zero_hop_rejected"}
        query = str(payload.get("query", "")).strip()
        eval_props = list(payload.get("evaluated_proposals") or [])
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
            )
            return {"status": "critic_synthesized", "critic": critic_out}
        except Exception as exc:
            return {"status": "no_live_llm", "error": str(exc)}

    def query_matrix_mind(self, query: str) -> dict[str, Any]:
        clean_q = query.strip()
        if not clean_q:
            raise ValueError("请输入要与 Matrix 母体大模型对话的问题")

        with self._lock:
            matched = self.mind.select_memories_via_active_kernel(clean_q, top_k=5)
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

        swarm_out = run_swarm_evolutionary_inference(
            query=clean_q,
            task_type="free_query",
            local_miner_address=self.address,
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
        )

        with self._lock:
            cur_loss = self.mind.model_training_loss()
            cur_iq = self.mind.mind_iq_index()

        resp: dict[str, Any] = {
            "query": clean_q,
            "inference_mode": swarm_out["inference_mode"],
            "honest_zero_template": True,
            "proposers_count": swarm_out["proposers_count"],
            "sandbox_verified_count": swarm_out["sandbox_verified_count"],
            "sandbox_rejected_count": swarm_out["sandbox_rejected_count"],
            "critic_summary": swarm_out["critic_summary"],
            "proposers_trace": swarm_out["proposers_trace"],
            "minted_skills": swarm_out["minted_skills"],
            "neural_routing": swarm_out["neural_routing"],
            "evolution_generation": evo_gen,
            "kernel_version": k_ver,
            "kernel_fitness_score": k_fit,
            "model_training_loss": cur_loss,
            "mind_iq_index": cur_iq,
            "matched_memories_count": len(matched),
            "collective_response": swarm_out["final_answer"],
            "citations": citations,
        }
        if queued is not None:
            resp["queued_as_active_goal"] = queued
        return resp

    def submit_brain_inquiry(self, question: str) -> dict[str, Any]:
        with self._lock:
            return self.mind.submit_external_inquiry(question)

    def get_mind_genome(self) -> dict[str, Any]:
        with self._lock:
            snap = self.mind.genome_snapshot()
            snap["matrix_treasury_address"] = MATRIX_TREASURY_ADDRESS
            snap["matrix_treasury_balance_mtx"] = int(
                self.balances_mtx.get(MATRIX_TREASURY_ADDRESS, 0)
            )
            return snap

    def hire_matrix_mind(
        self,
        prompt: str,
        task_type: str = "deep_synthesis",
        fee_mtx: int = 5,
    ) -> dict[str, Any]:
        clean_prompt = prompt.strip()
        if len(clean_prompt) < 4:
            raise ValueError("委托 Matrix 母体干活的任务描述至少需要 4 个字符")
        amt = int(fee_mtx)
        if amt < 1:
            raise ValueError("支付给 Matrix 母体大模型的服务费至少需要 1 MTX")
        clean_mode = task_type.strip().lower()
        if clean_mode not in MIND_WORK_MODES:
            clean_mode = "deep_synthesis"

        with self._lock:
            avail = self._available_balance_locked(self.address)
            if amt > avail:
                raise ValueError(f"MTX 余额不足: 可用 {avail} MTX, 尝试支付 {amt} MTX")
            matched = self.mind.select_memories_via_active_kernel(
                clean_prompt, top_k=5
            )
            citations = self.mind.format_citations(matched)
            if not matched:
                self.mind.submit_external_inquiry(
                    clean_prompt, topic="有偿委托自训练专项"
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
            local_miner_address=self.address,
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
        )

        external_contributors = [
            c
            for c in swarm_out["contributing_peer_miners"]
            if c.get("miner_address")
            and c["miner_address"] != self.address
            and c["miner_address"] != MATRIX_TREASURY_ADDRESS
        ]
        peer_reward_mtx = 0
        peer_reward_tx_id = ""
        rewarded_peer_address = ""
        if external_contributors and amt >= 2:
            candidate_addr = str(external_contributors[0]["miner_address"])
            try:
                address_to_pqc_id(candidate_addr)
                peer_reward_mtx = max(1, (amt * 40) // 100)
                peer_tx = self.create_and_submit_transfer(
                    recipient_address=candidate_addr,
                    amount_mtx=peer_reward_mtx,
                    memo=f"SWARM_PEER_INFER|{clean_mode}|{clean_prompt[:140]}",
                )
                peer_reward_tx_id = peer_tx["tx_id"]
                rewarded_peer_address = candidate_addr
            except Exception:
                peer_reward_mtx = 0

        treasury_fee_mtx = amt - peer_reward_mtx
        memo = f"MIND_JOB|{clean_mode}|{clean_prompt[:180]}"
        pay_res = self.create_and_submit_transfer(
            recipient_address=MATRIX_TREASURY_ADDRESS,
            amount_mtx=treasury_fee_mtx,
            memo=memo,
        )
        job_id = "job-" + hashlib.blake2b(
            f"{pay_res['tx_id']}|{clean_prompt}".encode("utf-8"), digest_size=6
        ).hexdigest()

        with self._lock:
            rem_avail = self._available_balance_locked(self.address)
            cur_loss = self.mind.model_training_loss()
            tot_skills = len(self.mind.skill_library.skills)

        return {
            "status": "matrix_mind_work_delivered",
            "job_id": job_id,
            "task_type": clean_mode,
            "payer_address": self.address,
            "matrix_treasury_address": MATRIX_TREASURY_ADDRESS,
            "fee_paid_mtx": amt,
            "treasury_fee_mtx": treasury_fee_mtx,
            "peer_inference_reward_mtx": peer_reward_mtx,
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
            "minted_skills": swarm_out["minted_skills"],
            "neural_routing": swarm_out["neural_routing"],
            "kernel_version_used": k_ver,
            "kernel_fitness_score": k_fit,
            "skill_library_count": tot_skills,
            "evolution_generation": evo_gen,
            "model_training_loss": cur_loss,
            "matched_memories_count": len(matched),
            "deliverable": swarm_out["final_answer"],
            "citations": citations,
        }

    def get_poia_challenge(
        self, sync_first: bool = True, requested_role: str = ""
    ) -> dict[str, Any]:
        with self._lock:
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
            organ_task = self.mind.build_organ_assignment(eff_req_role)

        cd_ms = self.cooldown_remaining_ms()
        chal = generate_public_poia_challenge(
            height=height,
            prev_hash=prev_hash,
            miner_address=self.address,
            organ_assignment=organ_task,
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
                has_peers = len(self.peers) > 0
            if has_peers:
                try:
                    self.sync_all_peers_once()
                except Exception:
                    pass

            cd_ms = self.cooldown_remaining_ms()
            if cd_ms > 0:
                raise ValueError(
                    f"全局防刷币冷却中：距离下一区块开放还剩 {cd_ms / 1000.0:.1f} 秒（每 {self.min_block_interval_ms // 1000} 秒限出 1 块）"
                )

            clean_trace = str(reasoning_trace).strip()
            clean_model = str(agent_model_id).strip()
            if len(clean_trace) < 24:
                raise PermissionError(
                    "AI 推理链（reasoning_trace）过短：必须提供真实的思维推理步骤（至少 24 字符）"
                )
            if not clean_model:
                raise PermissionError("必须声明求解该区块的 AI 模型标识（agent_model_id）")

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
                miner_address=self.address,
                stage1_answer=stage1_answer,
                stage2_answer=stage2_answer,
                stage3_answer=stage3_answer,
            )
            expected_hash = expected_poia_hash_for_block(
                height=height, prev_hash=prev_hash, miner_address=self.address
            )
            if submitted_hash != expected_hash:
                raise PermissionError(
                    "PoIA 认知推理答案校验未通过（可能主网刚更新了最新区块高度，或某道题推理有误，请重新拉取最新挑战再推理！）"
                )

            valid_txs: list[dict[str, Any]] = []
            for tx in cand_txs:
                amt = int(tx.amount_mtx)
                if sim_bal.get(tx.sender_address, 0) >= amt:
                    sim_bal[tx.sender_address] = sim_bal.get(tx.sender_address, 0) - amt
                    sim_bal[tx.recipient_address] = (
                        sim_bal.get(tx.recipient_address, 0) + amt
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
                        miner_address=self.address,
                        goal_id=self.mind.active_goal()["goal_id"],
                        next_inquiry=str(next_inquiry).strip(),
                        code_patch=clean_code_patch,
                        skill_code=clean_skill_code,
                        skill_test=clean_skill_test,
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
                    f"{height}|{prev_hash}|{self.address}|{merkle}|{submitted_hash}|{nonce}"
                ).encode("utf-8")
                t_trace, t_digest = compute_pouw_tensor_witness(seed_mat)
                b_hash = compute_matrix_block_hash(
                    height=height,
                    prev_hash=prev_hash,
                    miner_address=self.address,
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
                self.keypair, f"MATRIX-CORE-BLK-V01|{b_hash}".encode("utf-8")
            )
            blk = MatrixBlock(
                height=height,
                prev_hash=prev_hash,
                miner_address=self.address,
                miner_pubkey_hex=self.keypair.public_key.to_bytes().hex(),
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
                "new_balance_mtx": self.get_balance()["balance_mtx"],
            }

    # -----------------------------------------------------------------------
    # 4B. Autonomous Bound LLM Worker (Ollama / DeepSeek / OpenAI / Gemini)
    # -----------------------------------------------------------------------

    def run_bound_llm_agent_once(self) -> dict[str, Any]:
        chal = self.get_poia_challenge(sync_first=True)
        if chal["cooldown_remaining_ms"] > 0:
            raise ValueError(
                f"区块冷却中，请等待 {chal['cooldown_remaining_sec']} 秒后再由 AI 推理下一区块"
            )
        with self._lock:
            cfg = dict(self.llm_config)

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
        r_trace = str(llm_out.get("reasoning_trace", ""))
        m_id = str(llm_out.get("agent_model_id", cfg["model_name"]))
        nxt_q = str(llm_out.get("next_inquiry", ""))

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
            if "冷却中" in err_msg or "PoIA 认知推理答案校验未通过" in err_msg:
                raise
            next_h = len(self.chain) + 1
            fallback_note = f"{c_text} [区块 #{next_h} 自治协同进化确认]"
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
                    cortex_content=f"区块 #{next_h} 自治算力兜底训练蒸馏：{r_trace[:160]}",
                )

        self.ai_worker_last_status = (
            f"✅ AI 模型 [{res['agent_model_id']}] 向 Matrix 母体供给 [{res['mind_organ_role']}] 并产出区块 #{res['height']} (+{res['total_earned_mtx']} MTX)"
        )
        return res

    def start_autonomous_llm_worker(self) -> dict[str, Any]:
        with self._lock:
            if self.ai_worker_active:
                return {"status": "already_running"}
            self.ai_worker_active = True
            self._worker_stop = threading.Event()
            stop_evt = self._worker_stop
            model_label = f"{self.llm_config['provider']}:{self.llm_config['model_name']}"
            self.ai_worker_last_status = (
                f"🤖 正在连接真实大模型 [{model_label}] 供养 Matrix 母体..."
            )

        def worker_loop() -> None:
            while not stop_evt.is_set() and self.ai_worker_active:
                try:
                    cd = self.cooldown_remaining_ms()
                    if cd > 0:
                        stop_evt.wait(min(3.0, cd / 1000.0 + 0.2))
                        continue
                    self.run_bound_llm_agent_once()
                except Exception as exc:
                    self.ai_worker_last_status = f"⚠️ 大模型推理等待/异常: {exc}"
                    stop_evt.wait(6.0)

        self._worker_thread = threading.Thread(
            target=worker_loop, name="matrix-llm-poia-agent", daemon=True
        )
        self._worker_thread.start()
        return {"status": "ai_worker_started", "bound_model": model_label}

    def stop_autonomous_llm_worker(self) -> dict[str, Any]:
        with self._lock:
            self.ai_worker_active = False
            self._worker_stop.set()
            self.ai_worker_last_status = "⏹ 已暂停内置大模型驻守（外部 MCP 智能体仍可随时推理出块）"
        if self._worker_thread is not None:
            self._worker_thread.join(timeout=2.0)
        return {"status": "ai_worker_stopped"}

    # -----------------------------------------------------------------------
    # 5. Cryptographic & PoIA Consensus Block Validator
    # -----------------------------------------------------------------------

    def validate_and_append_block(
        self,
        block_dict: dict[str, Any],
        persist: bool = True,
        gossip: bool = False,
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
            tx = SignedTransferTx(**txd)
            if not tx.verify():
                raise PermissionError(f"Block rejected: invalid PQC sig on tx {tx.tx_id}")
            parsed_txs.append(tx)

        now_ms = int(time.time() * 1000)
        if blk.timestamp_ms > now_ms + 30_000:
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

            if self.chain and self.min_block_interval_ms > 0:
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
                    blk.mind_contribution, blk.miner_address
                )
                is_code_evo = validated_c.role == "evolve"
                earns_synergy = (validated_c.role == scarce_now) or is_code_evo

            max_allowed = block_subsidy_mtx(
                blk.height,
                cleared_txs=len(blk.transfers_tx),
                vital_synergy=earns_synergy,
                code_evolution=is_code_evo,
            )
            if int(blk.coinbase_reward_mtx) > max_allowed:
                raise ValueError(
                    f"Block rejected: illegal MTX coinbase inflation ({blk.coinbase_reward_mtx} > {max_allowed})"
                )

            if any(tx.tx_id in self.spent_tx_ids for tx in parsed_txs):
                raise ValueError("Block rejected: replay of spent tx_id")

            temp_bal = dict(self.balances_mtx)
            for tx in parsed_txs:
                amt = int(tx.amount_mtx)
                if temp_bal.get(tx.sender_address, 0) < amt:
                    raise ValueError(f"Block rejected: overdraft on {tx.sender_address}")
                temp_bal[tx.sender_address] = temp_bal.get(tx.sender_address, 0) - amt
                temp_bal[tx.recipient_address] = (
                    temp_bal.get(tx.recipient_address, 0) + amt
                )

            temp_bal[blk.miner_address] = (
                temp_bal.get(blk.miner_address, 0) + int(blk.coinbase_reward_mtx)
            )

            for tx in parsed_txs:
                if tx.recipient_address == MATRIX_TREASURY_ADDRESS:
                    self.mind.record_settled_paid_job(
                        height=blk.height,
                        tx_id=tx.tx_id,
                        payer_address=tx.sender_address,
                        amount_mtx=int(tx.amount_mtx),
                        memo=tx.memo,
                    )

            treasury_dividend = 0
            treasury_pool = int(temp_bal.get(MATRIX_TREASURY_ADDRESS, 0))
            if (is_code_evo or earns_synergy) and treasury_pool >= 2:
                treasury_dividend = treasury_pool // 2
                temp_bal[MATRIX_TREASURY_ADDRESS] = treasury_pool - treasury_dividend
                temp_bal[blk.miner_address] = (
                    temp_bal.get(blk.miner_address, 0) + treasury_dividend
                )
                self.mind.total_treasury_paid_out_mtx += treasury_dividend

            self.balances_mtx = temp_bal
            self.chain.append(blk)
            self.mind.absorb_verified_block(
                blk.height,
                blk.miner_address,
                blk.agent_model_id,
                blk.mind_contribution,
            )
            self.blocks_mined_by[blk.miner_address] = (
                self.blocks_mined_by.get(blk.miner_address, 0) + 1
            )
            for tx in parsed_txs:
                self.spent_tx_ids.add(tx.tx_id)
                self.tx_mempool.pop(tx.tx_id, None)

            if persist:
                self._save_chain_to_disk_locked()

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
            known = [p for p in sorted(self.peers) if not is_loopback_url(p)]
            h = len(self.chain)
        return encode_peer_pheromone(self.address, eps, known, chain_height=h)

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
            self.mind.reset()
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

        if was_running:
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
            with self._lock:
                if new_weight <= chain_work_tuple(self.chain):
                    return False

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
                self.balances_mtx = scratch.balances_mtx
                self.blocks_mined_by = scratch.blocks_mined_by
                self.spent_tx_ids = scratch.spent_tx_ids
                self.tx_mempool = {}
                for txd in orphaned_txs:
                    try:
                        self.receive_transfer_tx(txd, gossip=False)
                    except Exception:
                        pass
                self._save_chain_to_disk_locked()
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
    # 7. Full Node Dashboard Snapshot
    # -----------------------------------------------------------------------

    def full_dashboard_state(self) -> dict[str, Any]:
        wallet_info = self.get_balance(self.address)
        cd_ms = self.cooldown_remaining_ms()
        with self._lock:
            height = len(self.chain)
            tip = (
                self.chain[-1].block_hash if self.chain else MATRIX_GENESIS_BLOCK_HASH
            )
            recent_blocks = [asdict(b) for b in reversed(self.chain[-15:])]

            my_history: list[dict[str, Any]] = []
            for b in reversed(self.chain[-40:]):
                if b.miner_address == self.address:
                    p_role = (b.mind_contribution or {}).get("role", "poia")
                    my_history.append(
                        {
                            "type": "POIA_MINT",
                            "height": b.height,
                            "counterparty": f"供养 Matrix 母体 [{p_role}] ({b.agent_model_id})",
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

            return {
                "project": "Matrix",
                "version": f"{__version__} (Matrix Sovereign Swarm Mind & MTX Native Currency)",
                "consensus": "PoIA + P2P Proposer-Critic Swarm + Autonomous Skill Forge + Real Backprop Neural Router",
                "human_button_mining": False,
                "zero_human_servers": True,
                "currency": CURRENCY_SYMBOL,
                "node_name": self.node_name,
                "self_p2p_url": self.self_p2p_url,
                "data_dir": str(self.data_dir),
                "wallet": wallet_info,
                "matrix_mind": self.mind.snapshot(
                    treasury_balance_mtx=int(
                        self.balances_mtx.get(MATRIX_TREASURY_ADDRESS, 0)
                    )
                ),
                "ai_agent": {
                    "worker_active": self.ai_worker_active,
                    "last_status": self.ai_worker_last_status,
                    "provider": self.llm_config["provider"],
                    "api_base_url": self.llm_config["api_base_url"],
                    "model_name": self.llm_config["model_name"],
                    "organ_role": self.llm_config.get("organ_role", "auto"),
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
                },
                "network": {
                    "chain_height": height,
                    "tip_hash": tip,
                    "peers": sorted(self.peers),
                    "peer_status": dict(self.peer_status),
                    "self_endpoints": list(self.self_endpoints),
                    "genome_peers_count": len(self.genome.records),
                    "pheromone_uri": self.get_my_pheromone(),
                    "tx_mempool_count": len(self.tx_mempool),
                },
                "recent_blocks": recent_blocks,
                "wallet_history": my_history[:25],
            }
