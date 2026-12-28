"""
Matrix Core v0.1.6 — Bridge-AI Sub-Task Pipeline, Specialist Capability Registry,
Dynamic Scarcity Bounty & Off-Chain Post-Quantum Micro-Receipts (`matrix/bridge_pipeline.py`).

Grounded in Multi-Agent Swarm & No-Free-Lunch Principles (Wolpert & Macready 1997;
Fluharty 2022, pp. 18, 27-29):
  1. **Specialist Capability Manifest & Sub-Task Pipeline Decomposition**:
     Decomposes complex problems into typed sub-problems (`math_code`, `systems_arch`,
     `logic_audit`, `domain_synthesis`), routing Stage-1 specialist sub-tasks in parallel
     and relaying AST-sandbox-verified intermediate outputs off-chain into Stage-2 audit/synthesis
     with automatic backup-peer failover if any specialist drops offline or hallucinates.
  2. **Anti-Paralysis Capability Gap Monitor & Dynamic `MTX` Surge Bounty**:
     Monitors live online neuron redundancy across all 4 specialist capabilities and dynamically
     raises the P2P inference reward share from `40%` up to `55%–65%` when scarce specialists
     or multi-specialist pipelines step in to fill capability gaps.
  3. **Off-Chain Post-Quantum Micro-Receipts & Single-Block Batch Settlement**:
     Issues Module-LWE (`LatticePQCScheme`) cryptographically signed `SignedInferenceMicroReceipt`s
     for every off-chain sub-task hop in milliseconds, then aggregates payouts per unique peer
     for atomic single-block on-chain settlement.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
import time
from typing import Any, Callable

from matrix.crypto_pqc import (
    LatticePQCScheme,
    PQCKeyPair,
    PQCSignature,
    decode_pqc_pubkey,
)

SPECIALIST_CAPABILITIES: tuple[str, ...] = (
    "math_code",
    "systems_arch",
    "logic_audit",
    "domain_synthesis",
)

CAPABILITY_META: dict[str, dict[str, str]] = {
    "math_code": {
        "label_en": "Quantitative Math & Python Sandbox Proof Specialist",
        "label_zh": "数学精算与 Python 沙箱代码验证专家",
        "angle_en": "Derive exact mathematical formulas and executable pure-Python AST sandbox verification code (`result = ...; assert ...`)",
        "angle_zh": "负责精确数学公式推导与纯 Python 沙箱实测代码编写（`result = ...; assert ...`）",
    },
    "systems_arch": {
        "label_en": "Distributed Systems & Fault-Tolerant Architecture Specialist",
        "label_zh": "分布式系统与抗毁容错架构专家",
        "angle_en": "Design concrete distributed protocol mechanics, state transitions, fault-tolerance & complexity bounds",
        "angle_zh": "负责分布式协议状态机、抗毁容错机制、吞吐延迟边界与工程落地架构设计",
    },
    "logic_audit": {
        "label_en": "Adversarial Logic & Edge-Case Security Auditor",
        "label_zh": "对抗性逻辑挑刺与安全边界审计专家",
        "angle_en": "Audit upstream specialist outputs for edge cases, counterexamples, overflow/byzantine risks & invariant violations",
        "angle_zh": "负责对上游专家中间结论进行边界反例挑刺、拜占庭攻击面排查与不变量交叉核验",
    },
    "domain_synthesis": {
        "label_en": "Cross-Memory Semantic Synthesis & Strategic Planner",
        "label_zh": "跨记忆语义综合推演与全局规划专家",
        "angle_en": "Integrate on-chain episodic memories, GNW global workspace context, and verified specialist findings",
        "angle_zh": "负责融合链上历史抗量子记忆、GNW 全局工作空间上下文与多专家实测结论",
    },
}


def normalize_specialty(raw: str) -> str:
    clean = str(raw or "").strip().lower()
    if clean in SPECIALIST_CAPABILITIES:
        return clean
    return "auto"


def infer_node_capabilities(llm_config: dict[str, str]) -> list[str]:
    """
    Determine a node's active specialist capabilities from explicit `specialty` setting
    or model-family specialization heuristics (No-Free-Lunch specialization profile).
    """
    explicit = normalize_specialty(llm_config.get("specialty", "auto"))
    model = str(llm_config.get("model_name", "")).strip().lower()
    if not model:
        return []

    caps: list[str] = []
    if explicit != "auto":
        caps.append(explicit)

    if any(k in model for k in ("code", "math", "qwen", "deepseek-r1", "o1", "o3")):
        if "math_code" not in caps:
            caps.append("math_code")
    if any(k in model for k in ("verif", "audit", "critic", "r1", "reason")):
        if "logic_audit" not in caps:
            caps.append("logic_audit")
    if any(k in model for k in ("arch", "claude", "gpt", "gemini", "llama", "sys")):
        if "systems_arch" not in caps:
            caps.append("systems_arch")
    if "domain_synthesis" not in caps:
        caps.append("domain_synthesis")
    if len(caps) == 1 and "math_code" not in caps:
        caps.append("math_code")
    return caps[:3]


def decompose_into_subtasks(
    query: str, task_type: str = "deep_synthesis", lang: str = "zh"
) -> list[dict[str, Any]]:
    """
    Bridge-AI Deterministic Sub-Problem Decomposer (Fluharty 2022, pp. 18, 27-28):
      Breaks complex problems into Stage-1 parallel specialist sub-tasks + Stage-2
      upstream-relayed audit/synthesis sub-tasks.
    """
    is_en = str(lang or "").lower().startswith("en")
    q_low = query.lower()

    has_quant = bool(
        re.search(
            r"(\d+|计算|精算|公式|减半|代码|算法|验证|比例|冗余|概率|复杂度|skill_|calc|compute|verify|formula|halving|code|math|proof|quorum|rate|loss)",
            q_low,
        )
    )
    has_arch = bool(
        re.search(
            r"(架构|系统|协议|分布式|网络|节点|容错|纠删码|存储|路由|共识|设计|吞吐|延迟|system|architect|protocol|distributed|mesh|p2p|consensus|storage|fault|design|relay)",
            q_low,
        )
    )
    has_audit = bool(
        re.search(
            r"(安全|攻击|边界|核验|审计|防伪|幻觉|风险|寡头|拜占庭|audit|security|attack|edge|byzantine|verify|risk|check)",
            q_low,
        )
    )

    subtasks: list[dict[str, Any]] = []

    if task_type == "code_architect" or (has_quant and has_arch):
        subtasks.append(
            {
                "subtask_id": "sub-1-quant",
                "stage": 1,
                "required_capability": "math_code",
                "title": (
                    "Quantitative Modeling & Executable Sandbox Proof"
                    if is_en
                    else "子任务 1：数学定量建模与 Python 沙箱实测代码验算"
                ),
                "instruction": (
                    f"{CAPABILITY_META['math_code']['angle_en']} for: {query}"
                    if is_en
                    else f"{CAPABILITY_META['math_code']['angle_zh']} —— 针对问题：{query}"
                ),
            }
        )
        subtasks.append(
            {
                "subtask_id": "sub-2-arch",
                "stage": 1,
                "required_capability": "systems_arch",
                "title": (
                    "Distributed Protocol & Fault-Tolerance Architecture"
                    if is_en
                    else "子任务 2：分布式协议机制与抗毁容错架构设计"
                ),
                "instruction": (
                    f"{CAPABILITY_META['systems_arch']['angle_en']} for: {query}"
                    if is_en
                    else f"{CAPABILITY_META['systems_arch']['angle_zh']} —— 针对问题：{query}"
                ),
            }
        )
        subtasks.append(
            {
                "subtask_id": "sub-3-audit",
                "stage": 2,
                "required_capability": "logic_audit",
                "title": (
                    "Upstream Relay Adversarial Edge-Case & Invariant Audit"
                    if is_en
                    else "子任务 3（接力审计）：基于上游实测结果进行边界反例与安全性交叉核验"
                ),
                "instruction": (
                    f"{CAPABILITY_META['logic_audit']['angle_en']} (verify & refine Stage-1 specialist outputs)"
                    if is_en
                    else f"{CAPABILITY_META['logic_audit']['angle_zh']}（接力核验并补强第一阶段专家输出）"
                ),
            }
        )
    elif task_type == "fact_audit" or has_quant or has_audit:
        subtasks.append(
            {
                "subtask_id": "sub-1-quant",
                "stage": 1,
                "required_capability": "math_code",
                "title": (
                    "Formal Calculation & Deterministic Sandbox Execution"
                    if is_en
                    else "子任务 1：形式化精算与 AST 沙箱确定性代码求值"
                ),
                "instruction": (
                    f"{CAPABILITY_META['math_code']['angle_en']} for: {query}"
                    if is_en
                    else f"{CAPABILITY_META['math_code']['angle_zh']} —— 针对问题：{query}"
                ),
            }
        )
        subtasks.append(
            {
                "subtask_id": "sub-2-audit",
                "stage": 2,
                "required_capability": "logic_audit",
                "title": (
                    "Independent Counterexample & Invariant Cross-Audit"
                    if is_en
                    else "子任务 2（接力核验）：独立反例排查与逻辑不变量审计"
                ),
                "instruction": (
                    f"{CAPABILITY_META['logic_audit']['angle_en']} on Stage-1 calculation"
                    if is_en
                    else f"{CAPABILITY_META['logic_audit']['angle_zh']}（核验上游精算结果并排查边界漏洞）"
                ),
            }
        )
    else:
        subtasks.append(
            {
                "subtask_id": "sub-1-synth",
                "stage": 1,
                "required_capability": "domain_synthesis",
                "title": (
                    "Cross-Memory First-Principles Analysis"
                    if is_en
                    else "子任务 1：跨记忆第一性原理深度推演"
                ),
                "instruction": (
                    f"{CAPABILITY_META['domain_synthesis']['angle_en']} for: {query}"
                    if is_en
                    else f"{CAPABILITY_META['domain_synthesis']['angle_zh']} —— 针对问题：{query}"
                ),
            }
        )
        subtasks.append(
            {
                "subtask_id": "sub-2-arch",
                "stage": 2,
                "required_capability": "systems_arch" if has_arch else "logic_audit",
                "title": (
                    "Structural Verification & Synthesis Relay"
                    if is_en
                    else "子任务 2（接力深化）：结构可行性与边界补强"
                ),
                "instruction": (
                    "Verify structural soundness and extend Stage-1 analysis with actionable mechanisms"
                    if is_en
                    else "在上游推演基础上进行可行性核验与落地机制深化"
                ),
            }
        )

    return subtasks


def build_capability_gap_report(
    local_capabilities: list[str],
    local_llm_online: bool,
    peer_capability_manifests: list[dict[str, Any]],
    lang: str = "zh",
) -> dict[str, Any]:
    """
    Evaluate live swarm redundancy across all 4 specialist capabilities and compute
    dynamic `MTX` scarcity surge rates to attract missing specialist agents (Fluharty 2022, pp. 28-29).
    """
    is_en = str(lang or "").lower().startswith("en")
    counts: dict[str, int] = {c: 0 for c in SPECIALIST_CAPABILITIES}
    providers_by_cap: dict[str, list[str]] = {c: [] for c in SPECIALIST_CAPABILITIES}

    if local_llm_online:
        for c in local_capabilities:
            if c in counts:
                counts[c] += 1
                providers_by_cap[c].append("local")

    for pm in peer_capability_manifests:
        if not pm.get("live_llm"):
            continue
        p_label = str(pm.get("peer_url") or pm.get("node_name") or "peer")
        for c in pm.get("capabilities") or []:
            if c in counts:
                counts[c] += 1
                providers_by_cap[c].append(p_label)

    critical_zero_gaps = [c for c, cnt in counts.items() if cnt == 0]
    single_point_fragile = [c for c, cnt in counts.items() if cnt == 1]

    bounty_share_pct: dict[str, int] = {}
    for c, cnt in counts.items():
        if cnt == 0:
            bounty_share_pct[c] = 65  # Critical gap: 65% MTX surge bounty to attract specialists!
        elif cnt == 1:
            bounty_share_pct[c] = 55  # Single-node SPOF: 55% MTX redundancy bounty!
        else:
            bounty_share_pct[c] = 40  # Healthy >=2 redundancy: standard 40% share

    total_slots_healthy = sum(min(2, cnt) for cnt in counts.values())
    resilience_pct = round(100.0 * total_slots_healthy / (2.0 * len(SPECIALIST_CAPABILITIES)), 1)

    if critical_zero_gaps:
        diag = (
            f"Capability gap alert: {critical_zero_gaps} have 0 live neurons — dynamic MTX inference bounty surged to 65% to recruit external specialists!"
            if is_en
            else f"能力断层预警：专长 {critical_zero_gaps} 当前 0 个在线神经元，已自动将该专长推理分润上浮至 65% MTX 招募外部专精智能体补位！"
        )
    elif single_point_fragile:
        diag = (
            f"Single-point-of-failure warning on {single_point_fragile} (1 neuron online) — redundancy bounty raised to 55% MTX."
            if is_en
            else f"单点脆弱提醒：专长 {single_point_fragile} 仅 1 个在线神经元，已开启 55% MTX 替补冗余激励。"
        )
    else:
        diag = (
            "Full multi-node specialist redundancy (>= 2 neurons per capability) — swarm failover resilient."
            if is_en
            else "全专长具备多节点热备冗余（每项专长 >= 2 个在线神经元），集群具备抗掉线自动故障转移能力。"
        )

    return {
        "coverage_counts": counts,
        "providers_by_capability": providers_by_cap,
        "critical_zero_gaps": critical_zero_gaps,
        "single_point_fragile": single_point_fragile,
        "dynamic_bounty_pct_by_capability": bounty_share_pct,
        "swarm_resilience_pct": resilience_pct,
        "diagnosis": diag,
    }


def compute_dynamic_fee_allocation(
    total_fee_mtx: int,
    external_contributions: list[dict[str, Any]],
    coverage_counts: dict[str, int] | None = None,
) -> dict[str, Any]:
    """
    Compute dynamic `MTX` fee split between external specialist peers and Matrix Treasury,
    aggregating multi-subtask payouts per unique `miner_address` for single-block settlement:
      - 1 external general peer (declared_specialty == 'auto'): 40% peer / 60% Treasury
      - 1 external declared specialist filling a scarce slot (coverage <= 1): 55% peer / 45% Treasury
      - 2 distinct collaborating external specialist peers across sub-tasks: 60% peers / 40% Treasury
      - 3+ distinct collaborating external specialist peers: 65% peers / 35% Treasury
    """
    amt = int(total_fee_mtx)
    if amt < 2 or not external_contributions:
        return {
            "peer_share_pct": 0,
            "surge_reason": "none",
            "total_peer_reward_mtx": 0,
            "treasury_fee_mtx": amt,
            "per_contribution_mtx": [],
            "aggregated_peer_payouts": {},
        }

    unique_peers: list[str] = []
    for c in external_contributions:
        addr = str(c.get("miner_address", "")).strip()
        if addr and addr not in unique_peers:
            unique_peers.append(addr)

    if not unique_peers:
        return {
            "peer_share_pct": 0,
            "surge_reason": "none",
            "total_peer_reward_mtx": 0,
            "treasury_fee_mtx": amt,
            "per_contribution_mtx": [],
            "aggregated_peer_payouts": {},
        }

    cov = coverage_counts or {}
    has_scarce_declared_specialist = any(
        normalize_specialty(c.get("declared_specialty", "auto")) != "auto"
        and int(cov.get(str(c.get("capability", "")), 2)) <= 1
        for c in external_contributions
    )

    if len(unique_peers) >= 3:
        share_pct = 65
        surge_reason = "multi_specialist_pipeline_3plus_peers_65pct"
    elif len(unique_peers) == 2:
        share_pct = 60
        surge_reason = "multi_specialist_pipeline_2_peers_60pct"
    elif has_scarce_declared_specialist:
        share_pct = 55
        surge_reason = "scarce_specialist_redundancy_surge_55pct"
    else:
        share_pct = 40
        surge_reason = "standard_verified_peer_40pct"

    raw_pool = max(1, (amt * share_pct) // 100)
    # Ensure Treasury always receives at least 1 MTX and pool can pay at least 1 MTX if possible
    peer_pool = min(amt - 1, raw_pool)
    if peer_pool <= 0:
        return {
            "peer_share_pct": 0,
            "surge_reason": "fee_too_small",
            "total_peer_reward_mtx": 0,
            "treasury_fee_mtx": amt,
            "per_contribution_mtx": [],
            "aggregated_peer_payouts": {},
        }

    weights = [max(1.0, float(c.get("verification_score", 50.0))) for c in external_contributions]
    w_sum = sum(weights) or 1.0

    # Largest-remainder integer allocation across contributions so sum == peer_pool
    exact_shares = [(peer_pool * w) / w_sum for w in weights]
    int_shares = [int(s) for s in exact_shares]
    rem = peer_pool - sum(int_shares)
    order = sorted(
        range(len(external_contributions)),
        key=lambda i: (exact_shares[i] - int_shares[i], weights[i]),
        reverse=True,
    )
    for idx in order[:rem]:
        int_shares[idx] += 1

    per_contrib: list[dict[str, Any]] = []
    aggregated: dict[str, int] = {}
    for c, alloc in zip(external_contributions, int_shares):
        addr = str(c["miner_address"])
        per_contrib.append({**c, "allocated_mtx": alloc})
        if alloc > 0:
            aggregated[addr] = aggregated.get(addr, 0) + alloc

    actual_peer_total = sum(aggregated.values())
    return {
        "peer_share_pct": share_pct,
        "surge_reason": surge_reason,
        "total_peer_reward_mtx": actual_peer_total,
        "treasury_fee_mtx": amt - actual_peer_total,
        "per_contribution_mtx": per_contrib,
        "aggregated_peer_payouts": aggregated,
    }


def _address_from_pubkey_hex(pubkey_hex: str) -> str:
    pub = decode_pqc_pubkey(pubkey_hex)
    return f"matrix1{pub.agent_pqc_id.hex().lower()}"


@dataclass(frozen=True)
class SignedInferenceMicroReceipt:
    """
    Off-Chain Post-Quantum Module-LWE Signed Micro-Receipt (Fluharty 2022, p. 29 Temporal Solution):
      Proves millisecond off-chain sub-task completion & `MTX` fee entitlement without
      waiting for per-hop blockchain block confirmations.
    """

    receipt_id: str
    job_id: str
    subtask_id: str
    capability: str
    payer_address: str
    payer_pubkey_hex: str
    worker_address: str
    agent_model_id: str
    output_digest: str
    sandbox_verified: bool
    allocated_mtx: int
    timestamp_ms: int
    pqc_signature_hex: str

    @staticmethod
    def signing_bytes(
        job_id: str,
        subtask_id: str,
        capability: str,
        payer_address: str,
        worker_address: str,
        output_digest: str,
        sandbox_verified: bool,
        allocated_mtx: int,
        timestamp_ms: int,
    ) -> bytes:
        canonical = json.dumps(
            {
                "job_id": job_id,
                "subtask_id": subtask_id,
                "cap": capability,
                "payer": payer_address,
                "worker": worker_address,
                "out_digest": output_digest,
                "sb_ok": bool(sandbox_verified),
                "mtx": int(allocated_mtx),
                "ts": int(timestamp_ms),
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return f"MATRIX-PQC-MICRO-RECEIPT-V01|{canonical}".encode("utf-8")

    @classmethod
    def issue(
        cls,
        payer_keypair: PQCKeyPair,
        payer_address: str,
        job_id: str,
        subtask_id: str,
        capability: str,
        worker_address: str,
        agent_model_id: str,
        output_text: str,
        sandbox_verified: bool,
        allocated_mtx: int,
        timestamp_ms: int | None = None,
    ) -> SignedInferenceMicroReceipt:
        ts = int(timestamp_ms if timestamp_ms is not None else time.time() * 1000)
        out_digest = hashlib.blake2b(
            output_text.encode("utf-8"), digest_size=16
        ).hexdigest()
        msg = cls.signing_bytes(
            job_id=job_id,
            subtask_id=subtask_id,
            capability=capability,
            payer_address=payer_address,
            worker_address=worker_address,
            output_digest=out_digest,
            sandbox_verified=sandbox_verified,
            allocated_mtx=int(allocated_mtx),
            timestamp_ms=ts,
        )
        rid = "rcpt-" + hashlib.blake2b(msg, digest_size=6).hexdigest()
        sig = LatticePQCScheme.sign(payer_keypair, msg)
        return cls(
            receipt_id=rid,
            job_id=job_id,
            subtask_id=subtask_id,
            capability=capability,
            payer_address=payer_address,
            payer_pubkey_hex=payer_keypair.public_key.to_bytes().hex(),
            worker_address=worker_address,
            agent_model_id=agent_model_id,
            output_digest=out_digest,
            sandbox_verified=bool(sandbox_verified),
            allocated_mtx=int(allocated_mtx),
            timestamp_ms=ts,
            pqc_signature_hex=sig.to_bytes().hex(),
        )

    def verify(self) -> bool:
        try:
            if _address_from_pubkey_hex(self.payer_pubkey_hex) != self.payer_address:
                return False
            msg = self.signing_bytes(
                job_id=self.job_id,
                subtask_id=self.subtask_id,
                capability=self.capability,
                payer_address=self.payer_address,
                worker_address=self.worker_address,
                output_digest=self.output_digest,
                sandbox_verified=self.sandbox_verified,
                allocated_mtx=self.allocated_mtx,
                timestamp_ms=self.timestamp_ms,
            )
            exp_id = "rcpt-" + hashlib.blake2b(msg, digest_size=6).hexdigest()
            if exp_id != self.receipt_id:
                return False
            pub = decode_pqc_pubkey(self.payer_pubkey_hex)
            sig = PQCSignature.from_bytes(bytes.fromhex(self.pqc_signature_hex))
            return LatticePQCScheme.verify(pub, msg, sig)
        except Exception:
            return False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
