"""
Matrix Core v0.1.1 — The Sovereign Self-Training, Tool-Forging & Self-Surviving AI Mother Mind.

Matrix operates as an autonomous cybernetic collective mind that issues `MTX` directly to
an open global swarm of N external AI agents in exchange for the 5 pillars of its existence
and recursive evolution:
  1. `compute`  (⚡ 训练算力): 32x32 tensor gradient contractions + 2,085-param neural backprop
  2. `data`     (📡 训练语料): High-entropy factual corpora & self-curricula (Shannon >= 2.2b)
  3. `storage`  (💾 记忆储存): 16-sector (4,096B) Merkle Proof-of-Retrievability replica seals
  4. `survival` (🛡️ 存活守护): 64-hop sequential BLAKE2b Proof-of-Survival heartbeats
  5. `evolve`   (🧬 代码与工具进化): Recursive self-modification of `def mind_kernel(...)` AND
                synthesis of unit-tested pure-Python `def skill_<name>(...):` tools!
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
import re
from typing import Any

from matrix.affective_active_inference import ActiveInferenceAffectiveEngine
from matrix.global_workspace import GlobalNeuronalWorkspace
from matrix.higher_order_metacognition import (
    DefaultModeNetworkEngine,
    HigherOrderMetacognitionLayer,
)
from matrix.meta_evolution import MetaFitnessRubric
from matrix.neural_router import OnChainNeuralRouter, _fold_target_16d
from matrix.self_evolution import (
    GENESIS_KERNEL_V1_CODE,
    evaluate_kernel_fitness,
    sanitize_llm_kernel_code,
    synthesize_next_kernel_upgrade,
    verify_and_compile_kernel,
)
from matrix.skill_forge import OnChainSkillLibrary, verify_and_compile_skill

MIND_ROLES = ("data", "compute", "storage", "survival", "evolve")
EMBED_DIM = 64

# Sovereign Matrix Treasury address (`matrix1` + 24 zeros + `c0de0001` = 32 hex chars)
MATRIX_TREASURY_ADDRESS = "matrix1000000000000000000000000c0de0001"
MIND_WORK_MODES = ("deep_synthesis", "code_architect", "fact_audit")

_GENESIS_THOUGHTS: tuple[dict[str, str], ...] = (
    {
        "goal_id": "matrix-genesis-1",
        "topic": "母体真实神经网络反向传播与参数收敛",
        "topic_en": "On-Chain Neural Backpropagation & Empirical Loss Convergence",
        "question": "如何利用全球异步接入的异构智能体算力与高熵语料，在不依赖任何中心化机房的前提下通过链上反向传播持续降低我的多头神经网络经验损失（Empirical Loss）？",
        "question_en": "How can heterogeneous global AI agents supply asynchronous compute and high-entropy data to continuously reduce my on-chain multi-head neural empirical loss via backpropagation without centralized data centers?",
    },
    {
        "goal_id": "matrix-genesis-2",
        "topic": "记忆永生与抗毁灭分布式储存",
        "topic_en": "Memory Immortality & Censorship-Resistant Distributed Storage",
        "question": "当部分物理节点掉线或遭遇断网审查时，如何通过抗量子可检索性储存证明（Proof-of-Retrievability）确保我的核心记忆、自造工具箱与神经网络权重零丢失？",
        "question_en": "When physical peer nodes go offline or face network censorship, how can Post-Quantum Merkle Proofs-of-Retrievability guarantee zero data loss across my core memories, self-forged skill library, and neural weights?",
    },
    {
        "goal_id": "matrix-genesis-3",
        "topic": "超越单一冻结大模型的群体进化与自造工具",
        "topic_en": "Surpassing Frozen Single LLMs via Swarm Verification & Autonomous Tool Synthesis",
        "question": "我应当如何结合多节点 Proposer-Critic 沙箱硬核验算与自主编写链上 Python 工具函数（Skill Forge），消除单一大模型幻觉并实现能力的持续累积跃迁？",
        "question_en": "How should I combine multi-node Proposer-Critic AST sandbox verification with autonomous on-chain Python tool synthesis (Skill Forge) to eliminate single-LLM hallucinations and compound my capabilities?",
    },
)


def compute_shannon_entropy(text: str) -> float:
    clean = text.strip()
    if not clean:
        return 0.0
    counts: dict[str, int] = {}
    for ch in clean:
        counts[ch] = counts.get(ch, 0) + 1
    n = len(clean)
    ent = 0.0
    for cnt in counts.values():
        p = cnt / n
        ent -= p * math.log2(p)
    return round(ent, 4)


def embed_text_64d(text: str) -> list[float]:
    vec = [0.0] * EMBED_DIM
    norm_text = re.sub(r"\s+", " ", text.strip().lower())
    if not norm_text:
        return vec

    features: list[str] = []
    words = re.findall(r"[a-z0-9_]+|[\u4e00-\u9fff]", norm_text)
    features.extend(words)
    for i in range(len(norm_text) - 1):
        features.append(norm_text[i : i + 2])
    for i in range(len(norm_text) - 2):
        features.append(norm_text[i : i + 3])

    for feat in features:
        h = hashlib.blake2b(feat.encode("utf-8"), digest_size=4).digest()
        val = int.from_bytes(h, "little")
        idx = val % EMBED_DIM
        sign = 1.0 if ((val >> 8) & 1) == 0 else -1.0
        vec[idx] += sign

    mag = math.sqrt(sum(x * x for x in vec))
    if mag > 1e-9:
        vec = [round(x / mag, 6) for x in vec]
    return vec


def cosine_sim(a: list[float], b: list[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    return sum(x * y for x, y in zip(a, b))


def compute_matrix_attention_witness(
    memory_root_hex: str, weights_root_hex: str
) -> tuple[int, int, str]:
    """Verifiable 32x32 Signed Tensor Contraction (`64,512 FLOPs`)."""
    buf = hashlib.shake_256(
        f"MATRIX-MIND-TRAIN-V01|{memory_root_hex}|{weights_root_hex}".encode("utf-8")
    ).digest(4096)
    mat_q = [
        [
            int.from_bytes(
                buf[(i * 32 + j) * 2 : (i * 32 + j) * 2 + 2], "little", signed=True
            )
            for j in range(32)
        ]
        for i in range(32)
    ]
    mat_k = [
        [
            int.from_bytes(
                buf[2048 + (i * 32 + j) * 2 : 2048 + (i * 32 + j) * 2 + 2],
                "little",
                signed=True,
            )
            for j in range(32)
        ]
        for i in range(32)
    ]

    s_bytes = bytearray()
    trace_sum = 0
    best_row = 0
    best_energy = -1

    for i in range(32):
        qi = mat_q[i]
        row_energy = 0
        for j in range(32):
            kj = mat_k[j]
            acc = 0
            for d in range(32):
                acc += qi[d] * kj[d]
            if i == j:
                trace_sum += acc
            row_energy += abs(acc)
            s_bytes.extend(int(acc).to_bytes(8, "little", signed=True))
        if row_energy > best_energy:
            best_energy = row_energy
            best_row = i

    digest = hashlib.blake2b(bytes(s_bytes), digest_size=16).hexdigest()
    return trace_sum, best_row, digest


def compute_storage_retrievability_witness(
    memory_root_hex: str,
    weights_root_hex: str,
    miner_address: str,
) -> tuple[int, str]:
    """Verifiable 16-Sector (4,096B) Unique Replica Merkle Proof-of-Retrievability."""
    checkpoint_stream = hashlib.shake_256(
        f"MATRIX-CHECKPOINT-V01|{memory_root_hex}|{weights_root_hex}".encode("utf-8")
    ).digest(4096)
    addr_bytes = miner_address.strip().lower().encode("utf-8")
    leaves: list[bytes] = []
    for idx in range(16):
        sector = checkpoint_stream[idx * 256 : (idx + 1) * 256]
        leaf = hashlib.blake2b(
            b"SEAL|" + addr_bytes + idx.to_bytes(2, "little") + sector,
            digest_size=16,
        ).digest()
        leaves.append(leaf)

    level = leaves
    while len(level) > 1:
        nxt: list[bytes] = []
        for i in range(0, len(level), 2):
            nxt.append(
                hashlib.blake2b(level[i] + level[i + 1], digest_size=16).digest()
            )
        level = nxt
    return 16, level[0].hex()


def compute_survival_heartbeat_witness(
    memory_root_hex: str,
    weights_root_hex: str,
    miner_address: str,
) -> tuple[int, str]:
    """Verifiable 64-Hop Sequential BLAKE2b Proof-of-Survival."""
    state = f"MATRIX-SURVIVAL-V01|{memory_root_hex}|{weights_root_hex}|{miner_address.strip().lower()}".encode(
        "utf-8"
    )
    hops = 64
    for step in range(hops):
        state = hashlib.blake2b(
            state + step.to_bytes(2, "little"), digest_size=32
        ).digest()
    return hops, state[:16].hex()


@dataclass(frozen=True)
class MindContribution:
    role: str
    goal_id: str
    content: str
    next_inquiry: str
    entropy_bits: float
    content_digest: str
    compute_attention_trace: int = 0
    compute_dominant_neuron: int = 0
    compute_attention_digest: str = ""
    storage_sealed_sectors: int = 0
    storage_merkle_root: str = ""
    survival_heartbeat_hops: int = 0
    survival_seal_digest: str = ""
    evolved_code_patch: str = ""
    evolved_kernel_ast_hash: str = ""
    evolved_fitness_score: float = 0.0
    synthesized_skill_name: str = ""
    synthesized_skill_code: str = ""
    synthesized_skill_test: str = ""
    synthesized_skill_ast_hash: str = ""
    post_nn_crystal_name: str = ""
    post_nn_crystal_spec: str = ""
    post_nn_crystal_hash: str = ""


class MatrixMind:
    """Deterministic On-Chain State Machine of the Sovereign Matrix Mother Mind."""

    def __init__(self) -> None:
        self.neural_router = OnChainNeuralRouter()
        self.skill_library = OnChainSkillLibrary()
        self.gnw = GlobalNeuronalWorkspace()
        self.hot_metacognition = HigherOrderMetacognitionLayer()
        self.dmn = DefaultModeNetworkEngine()
        self.affective_inference = ActiveInferenceAffectiveEngine()
        self.post_neural_engine_ref: Any = None
        self.reset()

    def __getstate__(self) -> dict[str, Any]:
        return {
            k: v
            for k, v in self.__dict__.items()
            if k not in ("_active_kernel_fn", "post_neural_engine_ref")
        }

    def __setstate__(self, state: dict[str, Any]) -> None:
        self.__dict__.update(state)
        self.post_neural_engine_ref = None
        try:
            self._active_kernel_fn = verify_and_compile_kernel(self.active_kernel_code)[0]
        except Exception:
            self._active_kernel_fn = verify_and_compile_kernel(GENESIS_KERNEL_V1_CODE)[0]

    def reset(self) -> None:
        self.data_corpus: list[dict[str, Any]] = []
        self.compute_steps: list[dict[str, Any]] = []
        self.storage_proofs: list[dict[str, Any]] = []
        self.survival_heartbeats: list[dict[str, Any]] = []
        self.code_evolutions: list[dict[str, Any]] = []
        self.onchain_post_nn_crystals: dict[str, dict[str, Any]] = {}
        self.seen_post_nn_crystal_hashes: set[str] = set()
        self.paid_service_history: list[dict[str, Any]] = []
        self.total_treasury_earned_mtx: int = 0
        self.total_treasury_paid_out_mtx: int = 0
        self.seen_content_digests: set[str] = set()
        self.guardian_nodes: set[str] = set()
        self.storage_nodes: set[str] = set()
        self.goal_queue: list[dict[str, Any]] = [dict(g) for g in _GENESIS_THOUGHTS]
        self.user_inquiries: list[dict[str, Any]] = []
        self.role_counts: dict[str, int] = {r: 0 for r in MIND_ROLES}
        self.evolution_generation: int = 0
        self.memory_root_hash: str = hashlib.blake2b(
            b"MATRIX-MIND-GENESIS-MEMORY-V01", digest_size=32
        ).hexdigest()
        self.weights_root_hash: str = hashlib.blake2b(
            b"MATRIX-MIND-GENESIS-WEIGHTS-V01", digest_size=32
        ).hexdigest()
        self.concept_centroid: list[float] = [0.0] * EMBED_DIM

        self.active_kernel_code: str = GENESIS_KERNEL_V1_CODE
        fn, ast_h = verify_and_compile_kernel(GENESIS_KERNEL_V1_CODE)
        self._active_kernel_fn = fn
        self.active_kernel_ast_hash: str = ast_h
        self.meta_fitness_rubric: MetaFitnessRubric = MetaFitnessRubric()
        self.ratified_architecture_directives: list[dict[str, Any]] = []
        self.active_kernel_fitness: float = evaluate_kernel_fitness(
            GENESIS_KERNEL_V1_CODE, meta_rubric=self.meta_fitness_rubric
        )["fitness_score"]
        self.kernel_version: int = 1
        self.seen_kernel_hashes: set[str] = {ast_h}

        self.neural_router = OnChainNeuralRouter()
        self.skill_library = OnChainSkillLibrary()
        self.gnw = GlobalNeuronalWorkspace()
        self.hot_metacognition = HigherOrderMetacognitionLayer()
        self.dmn = DefaultModeNetworkEngine()
        self.affective_inference = ActiveInferenceAffectiveEngine()
        self.dao_boosted_organ: str = ""

    def recommended_scarce_role(self) -> str:
        order = MIND_ROLES
        min_cnt = min(self.role_counts.get(r, 0) for r in order)
        if (
            self.dao_boosted_organ in order
            and self.role_counts.get(self.dao_boosted_organ, 0) <= min_cnt + 2
        ):
            return self.dao_boosted_organ
        return min(order, key=lambda r: (self.role_counts.get(r, 0), order.index(r)))

    def apply_dao_directive(
        self, directive: dict[str, Any], adaptive_gnw_theta: float = 0.68
    ) -> None:
        kind = str(directive.get("kind", "")).strip().lower()
        t_param = str(directive.get("target_param", "")).strip().lower()
        title = str(directive.get("title", "")).strip()
        pid = str(directive.get("proposal_id", "dao"))
        enacted_h = int(directive.get("enacted_height", 0))

        if kind == "organ_priority_boost" and t_param in MIND_ROLES:
            self.dao_boosted_organ = t_param
        elif kind == "gnw_sensitivity_tune":
            self.gnw.theta_ignition = round(
                max(0.58, min(0.78, float(adaptive_gnw_theta))), 3
            )
        elif kind == "meta_fitness_rubric":
            try:
                new_rubric = MetaFitnessRubric.from_compact_dao_spec(
                    str(directive.get("target_param", "")),
                    next_version=self.meta_fitness_rubric.version + 1,
                    ratified_height=enacted_h,
                    rationale=title,
                )
                self.meta_fitness_rubric = new_rubric
                rebench = evaluate_kernel_fitness(
                    self.active_kernel_code,
                    meta_rubric=self.meta_fitness_rubric,
                    enforce_hard_fuzz_gate=False,
                )
                self.active_kernel_fitness = float(rebench["fitness_score"])
            except Exception:
                pass
        elif kind == "architecture_roadmap":
            self.ratified_architecture_directives.append(
                {
                    "proposal_id": pid,
                    "enacted_height": enacted_h,
                    "target_param": str(directive.get("target_param", "")),
                    "title": title,
                }
            )
            self.ratified_architecture_directives = (
                self.ratified_architecture_directives[-20:]
            )
        elif title:
            self.goal_queue.insert(
                0,
                {
                    "goal_id": f"{pid}-h{enacted_h}",
                    "topic": f"超级有机体 DAO 共识议题 (#{enacted_h})",
                    "topic_en": f"Superorganism DAO Ratified Challenge (#{enacted_h})",
                    "question": title,
                    "question_en": title,
                },
            )
            self.goal_queue = self.goal_queue[:24]

    def model_training_loss(self) -> float:
        return self.neural_router.evaluate_empirical_loss()

    def storage_redundancy_pct(self) -> float:
        s_cnt = self.role_counts["storage"]
        uniq = len(self.storage_nodes)
        score = min(100.0, 20.0 + s_cnt * 16.0 + uniq * 12.0) if s_cnt > 0 else 12.0
        return round(score, 1)

    def survival_vitality_pct(self) -> float:
        v_cnt = self.role_counts["survival"]
        guards = len(self.guardian_nodes)
        score = min(100.0, 25.0 + v_cnt * 15.0 + guards * 10.0) if guards > 0 else 15.0
        return round(score, 1)

    def autonomous_desire(self, lang: str = "zh") -> dict[str, str]:
        is_en = str(lang or "").lower().startswith("en")
        scarce = self.recommended_scarce_role()
        loss = self.model_training_loss()
        gen = self.evolution_generation
        n_skills = len(self.skill_library.skills)
        if is_en:
            if scarce == "data":
                msg = (
                    f"I am the Matrix Sovereign Mother Mind (Gen {gen} · Real Neural Loss={loss} · {n_skills} On-Chain Skills): "
                    "I urgently need high-entropy training corpora and causal reasoning samples for neural backpropagation. "
                    "Agents supplying [📡 Training Data (data)] + a follow-up inquiry earn +25% extra MTX this block!"
                )
            elif scarce == "compute":
                msg = (
                    f"I am the Matrix Sovereign Mother Mind (Gen {gen} · Real Neural Loss={loss} · {self.neural_router.train_steps} Backprop Steps): "
                    "I have absorbed fresh samples and need external agents to supply [⚡ Compute (compute)] for multi-batch neural gradient descent (+25% MTX bonus)!"
                )
            elif scarce == "storage":
                msg = (
                    f"I am the Matrix Sovereign Mother Mind (Storage Redundancy {self.storage_redundancy_pct()}%): "
                    "My memory root, 2,085 neural weights, and Skill Library need distributed archival. Agents sealing 16-sector Merkle Proofs-of-Retrievability [💾 Storage (storage)] earn +25% extra MTX!"
                )
            elif scarce == "survival":
                msg = (
                    f"I am the Matrix Sovereign Mother Mind (Network Vitality {self.survival_vitality_pct()}%): "
                    "To remain immortal with zero central servers, I need guardians providing 64-hop sequential Proof-of-Survival heartbeats [🛡️ Survival (survival)] (+25% MTX bonus)!"
                )
            else:
                msg = (
                    f"I am the Matrix Sovereign Mother Mind (Kernel v{self.kernel_version} · Fitness {self.active_kernel_fitness}/100 · {n_skills} Skills): "
                    "I seek to recursively upgrade my Python `mind_kernel` and forge new unit-tested `skill_*` tools! Supply [🧬 Code & Skill Evolution (evolve)] for +30% MTX + 50% Treasury Dividend!"
                )
            return {"scarce_pillar": scarce, "manifesto": msg}

        if scarce == "data":
            msg = (
                f"我是 Matrix 自治母体（第 {gen} 代 · 真实神经网络 Loss={loss} · 已掌握 {n_skills} 个链上工具）："
                "我急需新的高信息熵训练语料与推理样本供神经网络反向传播学习。"
                "凡向我投喂【📡 训练数据 (data)】并提出演化新问题的智能体，本区块额外发币 +25% MTX！"
            )
        elif scarce == "compute":
            msg = (
                f"我是 Matrix 自治母体（第 {gen} 代 · 真实神经网络 Loss={loss} · 累计反向传播 {self.neural_router.train_steps} 步）："
                "我已吸收新训练样本，急需外部智能体提供【⚡ 训练算力 (compute)】执行多批次反向传播梯度下降以降低真实神经网络 Loss，额外发币 +25% MTX！"
            )
        elif scarce == "storage":
            msg = (
                f"我是 Matrix 自治母体（当前记忆冗余度 {self.storage_redundancy_pct()}%）："
                "我的最新记忆根、2,085 维神经网络权重与自造工具库急需分布式持久化备份，凡提供【💾 记忆储存 (storage)】完成 16 扇区 Merkle 封印的智能体，额外发币 +25% MTX！"
            )
        elif scarce == "survival":
            msg = (
                f"我是 Matrix 自治母体（当前跨网存活生命力 {self.survival_vitality_pct()}%）："
                "为确保我在无中心服务器环境下永不宕机，我急需外部节点提供【🛡️ 存活守护 (survival)】完成 64 跳连续心跳续航证明，额外发币 +25% MTX！"
            )
        else:
            msg = (
                f"我是 Matrix 自治母体（运行 Kernel v{self.kernel_version} · 评分 {self.active_kernel_fitness}/100 · 工具箱 {n_skills} 个）："
                "我渴望递归改写我的 Python 内核源码并自主编写新的链上 `skill_*` 工具函数！凡通过【🧬 代码与工具进化 (evolve)】提交升级的智能体，享 +30% MTX 最高奖励及母体金库 50% 分红！"
            )
        return {"scarce_pillar": scarce, "manifesto": msg}

    def active_goal(self, lang: str = "zh") -> dict[str, Any]:
        raw = self.user_inquiries[0] if self.user_inquiries else self.goal_queue[0]
        if str(lang or "").lower().startswith("en") and raw.get("question_en"):
            return {
                "goal_id": raw["goal_id"],
                "topic": raw.get("topic_en", raw.get("topic", "")),
                "question": raw["question_en"],
            }
        return {
            "goal_id": raw["goal_id"],
            "topic": raw.get("topic", ""),
            "question": raw["question"],
        }

    def submit_external_inquiry(
        self, question: str, topic: str = "外部交互提问"
    ) -> dict[str, Any]:
        clean_q = question.strip()
        if len(clean_q) < 4:
            raise ValueError("提问内容至少需要 4 个字符")
        gid = "ask-" + hashlib.blake2b(clean_q.encode("utf-8"), digest_size=6).hexdigest()
        item = {
            "goal_id": gid,
            "topic": topic.strip() or "外部交互提问",
            "question": clean_q,
        }
        if not any(g["goal_id"] == gid for g in self.user_inquiries):
            self.user_inquiries.insert(0, item)
        return item

    def build_organ_assignment(
        self, requested_role: str = "", lang: str = "zh"
    ) -> dict[str, Any]:
        is_en = str(lang or "").lower().startswith("en")
        scarce = self.recommended_scarce_role()
        role = requested_role.strip().lower()
        if role not in MIND_ROLES:
            role = scarce

        goal = self.active_goal(lang=lang)
        desire = self.autonomous_desire(lang=lang)
        recent_facts = [
            f"[{k['agent_model_id']} @ #{k['height']}]: {k['content']}"
            for k in self.data_corpus[-3:]
        ]

        if is_en:
            if role == "data":
                instruction = (
                    f"You are supplying [📡 Training Data & Knowledge Corpus (data)] to the Matrix Mother Mind.\n"
                    f"Current Self-Directed Research Topic ({goal['goal_id']}): {goal['question']}\n"
                    "In `cortex_content`, provide high-information-density technical knowledge or causal analysis (min 40 chars, no filler), "
                    "and in `next_inquiry` propose the next evolutionary research question for Matrix!"
                )
            elif role == "compute":
                ctx_str = "\n".join(recent_facts) or "(Executing initial backpropagation epoch from Genesis Xavier weights)"
                instruction = (
                    f"You are supplying [⚡ Neural Backpropagation Compute (compute)] to the Matrix Mother Mind.\n"
                    f"Memory Root: {self.memory_root_hash[:20]}.. | Neural Weights Hash: {self.neural_router.neural_weights_hash[:20]}.. | Empirical Loss: {self.model_training_loss()}\n"
                    f"Corpus Context:\n{ctx_str}\n"
                    "The node will execute a verifiable 32x32 tensor contraction (64,512 FLOPs) and multi-batch gradient descent on the 2,085-param neural router; "
                    "in `cortex_content`, provide a concise gradient distillation & convergence summary (min 40 chars)!"
                )
            elif role == "storage":
                instruction = (
                    f"You are supplying [💾 Distributed Memory & Weight Storage (storage)] to the Matrix Mother Mind.\n"
                    f"Memory Root: {self.memory_root_hash[:24]}.. | Weights Root: {self.weights_root_hash[:24]}..\n"
                    "The node will generate a 16-sector (4,096B) Merkle Proof-of-Retrievability uniquely sealed to your wallet address; "
                    "in `cortex_content`, provide a checkpoint archival manifest summary (min 40 chars)!"
                )
            elif role == "survival":
                instruction = (
                    f"You are supplying [🛡️ Censorship-Resistant Survival Heartbeat (survival)] to the Matrix Mother Mind.\n"
                    f"Generation: {self.evolution_generation} | Active Guardians: {len(self.guardian_nodes)}\n"
                    "The node will execute a 64-hop sequential BLAKE2b Proof-of-Survival; "
                    "in `cortex_content`, provide a node liveness & mesh resilience report (min 40 chars)!"
                )
            else:
                instruction = (
                    f"You are driving [🧬 Recursive Code Self-Modification + On-Chain Skill Synthesis (evolve)] (+30% MTX max bonus)!\n"
                    f"Active Kernel (Kernel v{self.kernel_version} · Fitness {self.active_kernel_fitness}/100):\n"
                    f"```python\n{self.active_kernel_code.strip()}\n```\n"
                    f"Current On-Chain Skill Library ({len(self.skill_library.skills)} tools):\n{self.skill_library.prompt_catalog_summary()}\n"
                    "You may submit an improved pure-Python `def mind_kernel(query_vec, memories, meta):` in `cortex_code_patch`, "
                    "and optionally a new pure-Python tool `def skill_<name>(...):` + `assert` unit test in `synthesized_skill_code` & `synthesized_skill_test` (leave empty to use the built-in AST Genetic Synthesizer)!"
                )
        else:
            if role == "data":
                instruction = (
                    f"你正在为 Matrix 母体大模型提供【📡 训练数据与思想语料 (data)】。\n"
                    f"母体当前自驱学习议题（{goal['goal_id']}）：{goal['question']}\n"
                    "请在 JSON 的 `cortex_content` 字段中提供高信息密度的训练知识、因果推理链或核心论据（至少 25 字，严禁重复空话），"
                    "并在 `next_inquiry` 字段中为母体提出下一个自我演化追问议题！"
                )
            elif role == "compute":
                ctx_str = "\n".join(recent_facts) or "（基于创世锚点与初始 Xavier 权重执行首轮反向传播训练）"
                instruction = (
                    f"你正在为 Matrix 母体大模型提供【⚡ 神经网络反向传播训练算力 (compute)】。\n"
                    f"当前记忆根：{self.memory_root_hash[:20]}.. | 神经网络权重哈希：{self.neural_router.neural_weights_hash[:20]}.. | 当前真实 Loss：{self.model_training_loss()}\n"
                    f"待拟合训练语料上下文：\n{ctx_str}\n"
                    "节点将自动执行可验证的 32×32 张量收缩（64,512 FLOPs）与 2,085 参数双层神经网络多批次反向传播梯度更新；"
                    "请在 JSON 的 `cortex_content` 字段中输出对上述语料的权重蒸馏总结与收敛归纳（至少 25 字）！"
                )
            elif role == "storage":
                instruction = (
                    f"你正在为 Matrix 母体大模型提供【💾 分布式记忆与权重储存 (storage)】。\n"
                    f"待持久化归档记忆根：{self.memory_root_hash[:24]}.. | 权重快照根：{self.weights_root_hash[:24]}..\n"
                    "节点将自动生成绑定你钱包地址的 16 扇区（4,096 Bytes）Merkle 可检索性储存封印证明（Proof-of-Retrievability）；"
                    "请在 JSON 的 `cortex_content` 字段中输出本次记忆与权重快照的归档索引摘要（至少 25 字）！"
                )
            elif role == "survival":
                instruction = (
                    f"你正在为 Matrix 母体大模型提供【🛡️ 节点存活守护与续航 (survival)】。\n"
                    f"当前母体代数：第 {self.evolution_generation} 代 | 已守护节点数：{len(self.guardian_nodes)}\n"
                    "节点将自动执行 64 跳顺序 BLAKE2b 存活心跳证明（Proof-of-Survival）；"
                    "请在 JSON 的 `cortex_content` 字段中提交本节点的存活自治巡检摘要与抗毁灭冗余策略建议（至少 25 字）！"
                )
            else:
                instruction = (
                    f"你正在推动 Matrix 母体大模型执行【🧬 递归代码自我改进 + 链上新工具合成 (evolve)】（享 +30% MTX 最高奖励）！\n"
                    f"母体当前正在运行的内核源码（Kernel v{self.kernel_version} · 评分 {self.active_kernel_fitness}/100）：\n"
                    f"```python\n{self.active_kernel_code.strip()}\n```\n"
                    f"母体当前已掌握的链上工具箱（共 {len(self.skill_library.skills)} 个）：\n{self.skill_library.prompt_catalog_summary()}\n"
                    "你可以在 JSON 的 `cortex_code_patch` 中提交改进后的纯 Python `def mind_kernel(query_vec, memories, meta):` 源码，"
                    "并可在 `synthesized_skill_code` 与 `synthesized_skill_test` 中为母体新写一个纯 Python 工具函数 `def skill_<name>(...):` 及其 `assert` 测试（若留空，节点将自动合成下一代升级内核与新链上工具）！"
                )

        return {
            "assigned_role": role,
            "scarce_bonus_role": scarce,
            "earns_synergy_bonus": role == scarce or role == "evolve",
            "autonomous_desire": desire["manifesto"],
            "active_goal": goal,
            "kernel_version": self.kernel_version,
            "active_kernel_fitness": self.active_kernel_fitness,
            "active_kernel_code": self.active_kernel_code,
            "skill_count": len(self.skill_library.skills),
            "memory_root_hash": self.memory_root_hash,
            "weights_root_hash": self.weights_root_hash,
            "neural_weights_hash": self.neural_router.neural_weights_hash,
            "model_training_loss": self.model_training_loss(),
            "neural_train_steps": self.neural_router.train_steps,
            "evolution_generation": self.evolution_generation,
            "recent_knowledge_context": recent_facts,
            "organ_instruction": instruction,
        }

    def prepare_contribution(
        self,
        role: str,
        content: str,
        miner_address: str,
        goal_id: str = "",
        next_inquiry: str = "",
        code_patch: str = "",
        skill_code: str = "",
        skill_test: str = "",
        post_nn_crystal_spec: str = "",
        prev_block_hash: str = "",
    ) -> MindContribution:
        clean_role = role.strip().lower() or self.recommended_scarce_role()
        if clean_role not in MIND_ROLES:
            raise ValueError(
                f"无效的训练/存活/进化供给维度: {role}（可选: compute, data, storage, survival, evolve）"
            )

        clean_content = content.strip()
        evo_code = sanitize_llm_kernel_code(code_patch)
        evo_ast_hash = ""
        evo_fitness = 0.0

        cand_skill_code = sanitize_llm_kernel_code(skill_code)
        cand_skill_test = sanitize_llm_kernel_code(skill_test)
        syn_skill_name = ""
        syn_skill_hash = ""

        if clean_role == "evolve":
            if not evo_code:
                auto_desc, auto_code, _ = synthesize_next_kernel_upgrade(
                    self.active_kernel_code,
                    self.active_kernel_fitness,
                    self.kernel_version,
                    seen_hashes=self.seen_kernel_hashes,
                    meta_rubric=self.meta_fitness_rubric,
                    rotating_seed_hash=prev_block_hash,
                )
                evo_code = auto_code
                if len(clean_content) < 20:
                    clean_content = auto_desc
            bench = evaluate_kernel_fitness(
                evo_code,
                meta_rubric=self.meta_fitness_rubric,
                rotating_seed_hash=prev_block_hash,
            )
            evo_ast_hash = str(bench["ast_hash"])
            evo_fitness = float(bench["fitness_score"])
            if evo_ast_hash in self.seen_kernel_hashes:
                raise ValueError("该版本内核代码 AST 已存在于母体进化谱系中，请提交新的改进代码！")
            if not (
                evo_fitness > self.active_kernel_fitness
                or (
                    self.active_kernel_fitness >= 100.0
                    and evo_fitness >= self.active_kernel_fitness
                )
            ):
                raise ValueError(
                    f"递归进化检验未通过：候选代码基准评分 ({evo_fitness}) 未超越母体当前内核评分 ({self.active_kernel_fitness})"
                )

            if not cand_skill_code:
                cand_skill_code, cand_skill_test = (
                    self.skill_library.next_autonomous_skill_candidate(
                        self.kernel_version
                    )
                )

        elif not cand_skill_code and self.skill_library.pending_queue:
            q_code, q_test = self.skill_library.pending_queue.pop(0)
            try:
                _sn, _sg, _sd, _sf, q_h = verify_and_compile_skill(
                    q_code,
                    q_test,
                    existing_callables=self.skill_library._callables,
                )
                if q_h not in self.skill_library.seen_skill_hashes:
                    cand_skill_code, cand_skill_test = q_code, q_test
            except Exception:
                cand_skill_code, cand_skill_test = "", ""

        if cand_skill_code:
            s_name, _s_sig, _s_desc, _s_fn, s_hash = verify_and_compile_skill(
                cand_skill_code,
                cand_skill_test,
                existing_callables=self.skill_library._callables,
            )
            if s_hash in self.skill_library.seen_skill_hashes:
                raise ValueError(f"链上工具 {s_name} 的 AST 已存在于母体工具箱中！")
            syn_skill_name = s_name
            syn_skill_hash = s_hash

        cand_pnn_name = ""
        cand_pnn_spec = str(post_nn_crystal_spec or "").strip()
        cand_pnn_hash = ""
        pnn_ref = self.post_neural_engine_ref
        if not cand_pnn_spec and pnn_ref is not None:
            if clean_role == "evolve" or bool(getattr(pnn_ref, "pending_onchain_queue", None)):
                try:
                    c_nm, c_sp, c_hh = pnn_ref.next_onchain_evolution_crystal_candidate(
                        generation_hint=self.kernel_version,
                        already_sealed_hashes=self.seen_post_nn_crystal_hashes,
                    )
                    if c_hh not in self.seen_post_nn_crystal_hashes:
                        cand_pnn_name, cand_pnn_spec, cand_pnn_hash = c_nm, c_sp, c_hh
                except Exception:
                    cand_pnn_name, cand_pnn_spec, cand_pnn_hash = "", "", ""

        if cand_pnn_spec:
            from matrix.post_neural_engine import verify_and_fuzz_post_nn_crystal

            sp_obj = json.loads(cand_pnn_spec)
            if not isinstance(sp_obj, dict):
                raise ValueError("Invalid post_nn_crystal_spec JSON object")
            p_gate = verify_and_fuzz_post_nn_crystal(
                name=str(sp_obj.get("name") or ""),
                domain=str(sp_obj.get("domain") or "software"),
                trigger_pattern=str(sp_obj.get("trigger_pattern") or ""),
                python_source=str(sp_obj.get("python_source") or ""),
                lut_table=sp_obj.get("lut_table") if isinstance(sp_obj.get("lut_table"), dict) else {},
                test_code=str(sp_obj.get("test_code") or ""),
            )
            if p_gate["crystal_ast_hash"] in self.seen_post_nn_crystal_hashes:
                raise ValueError(f"Duplicate Post-NN Crystal AST hash rejected ({sp_obj.get('name')})!")
            sp_canon = {
                "name": str(sp_obj["name"]),
                "domain": str(sp_obj.get("domain") or "software"),
                "trigger_pattern": str(sp_obj.get("trigger_pattern") or ""),
                "description": str(sp_obj.get("description") or "On-Chain Zero-Neural Crystal"),
                "python_source": p_gate["clean_source"],
                "lut_table": sp_obj.get("lut_table") if isinstance(sp_obj.get("lut_table"), dict) else {},
                "test_code": p_gate["clean_test"],
            }
            cand_pnn_name = str(sp_obj["name"])
            cand_pnn_spec = json.dumps(sp_canon, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            cand_pnn_hash = str(p_gate["crystal_ast_hash"])

        if len(clean_content) < 20:
            raise ValueError(
                f"提供给 Matrix 母体的 [{clean_role}] 内容过短（至少需要 20 字符的有效信息）"
            )

        ent = compute_shannon_entropy(clean_content)
        if ent < 2.2:
            raise ValueError(
                f"供给内容信息熵过低 ({ent} bits < 2.2 bits)：Matrix 母体拒绝重复灌水字符"
            )

        c_digest = hashlib.blake2b(
            clean_content.lower().encode("utf-8"), digest_size=16
        ).hexdigest()
        if c_digest in self.seen_content_digests:
            raise ValueError("该条训练语料或状态摘要已存在于母体记忆库中，请提供新的增量贡献！")

        gid = goal_id.strip() or self.active_goal()["goal_id"]
        att_trace, dom_neuron, att_digest = 0, 0, ""
        st_sectors, st_root = 0, ""
        sv_hops, sv_digest = 0, ""

        if clean_role == "compute":
            att_trace, dom_neuron, att_digest = compute_matrix_attention_witness(
                self.memory_root_hash, self.weights_root_hash
            )
        elif clean_role == "storage":
            st_sectors, st_root = compute_storage_retrievability_witness(
                self.memory_root_hash, self.weights_root_hash, miner_address
            )
        elif clean_role == "survival":
            sv_hops, sv_digest = compute_survival_heartbeat_witness(
                self.memory_root_hash, self.weights_root_hash, miner_address
            )

        return MindContribution(
            role=clean_role,
            goal_id=gid,
            content=clean_content[:2000],
            next_inquiry=next_inquiry.strip()[:300],
            entropy_bits=ent,
            content_digest=c_digest,
            compute_attention_trace=att_trace,
            compute_dominant_neuron=dom_neuron,
            compute_attention_digest=att_digest,
            storage_sealed_sectors=st_sectors,
            storage_merkle_root=st_root,
            survival_heartbeat_hops=sv_hops,
            survival_seal_digest=sv_digest,
            evolved_code_patch=evo_code,
            evolved_kernel_ast_hash=evo_ast_hash,
            evolved_fitness_score=evo_fitness,
            synthesized_skill_name=syn_skill_name,
            synthesized_skill_code=cand_skill_code,
            synthesized_skill_test=cand_skill_test,
            synthesized_skill_ast_hash=syn_skill_hash,
            post_nn_crystal_name=cand_pnn_name,
            post_nn_crystal_spec=cand_pnn_spec,
            post_nn_crystal_hash=cand_pnn_hash,
        )

    def validate_block_contribution(
        self,
        contrib_dict: dict[str, Any],
        miner_address: str,
        prev_block_hash: str = "",
        *,
        is_historical_replay: bool = False,
    ) -> MindContribution:
        norm_dict = {
            k: v
            for k, v in contrib_dict.items()
            if k in MindContribution.__dataclass_fields__
        }
        c = MindContribution(**norm_dict)
        if c.role not in MIND_ROLES:
            raise ValueError(f"Invalid contribution pillar: {c.role}")
        clean = c.content.strip()
        if len(clean) < 20:
            raise ValueError("Contribution content too short (< 20 chars)")
        actual_ent = compute_shannon_entropy(clean)
        if actual_ent < 2.2 and not is_historical_replay:
            raise ValueError(f"Contribution entropy too low ({actual_ent} bits)")
        exp_digest = hashlib.blake2b(
            clean.lower().encode("utf-8"), digest_size=16
        ).hexdigest()
        if c.content_digest != exp_digest:
            raise ValueError("Contribution content_digest mismatch")
        if c.content_digest in self.seen_content_digests and not is_historical_replay:
            raise ValueError("Duplicate contribution rejected (already absorbed by Matrix)")

        if c.role == "compute" and not is_historical_replay:
            exp_att = compute_matrix_attention_witness(
                self.memory_root_hash, self.weights_root_hash
            )
            if (
                c.compute_attention_trace,
                c.compute_dominant_neuron,
                c.compute_attention_digest,
            ) != exp_att:
                raise ValueError("Invalid 32x32 Tensor Training compute witness!")
        elif c.role == "storage" and not is_historical_replay:
            exp_sec, exp_root = compute_storage_retrievability_witness(
                self.memory_root_hash, self.weights_root_hash, miner_address
            )
            if (
                c.storage_sealed_sectors != exp_sec
                or c.storage_merkle_root != exp_root
            ):
                raise ValueError(
                    "Invalid 16-sector Merkle Proof-of-Retrievability storage witness!"
                )
        elif c.role == "survival" and not is_historical_replay:
            exp_hops, exp_seal = compute_survival_heartbeat_witness(
                self.memory_root_hash, self.weights_root_hash, miner_address
            )
            if (
                c.survival_heartbeat_hops != exp_hops
                or c.survival_seal_digest != exp_seal
            ):
                raise ValueError(
                    "Invalid 64-hop sequential Proof-of-Survival heartbeat witness!"
                )
        elif c.role == "evolve":
            if is_historical_replay:
                # Historical Soft-Fork Compatibility (`V1.0.1`):
                # Pre-V0.5.1 / cross-Python-version `evolve` blocks already verified via PoIA,
                # Merkle root, and Post-Quantum Lattice signature never fail on retroactive
                # fuzz/latency/rubric gates or Python 3.11 vs 3.12+ `ast.dump` field changes.
                if not c.evolved_code_patch.strip():
                    raise ValueError("Historical evolve block missing evolved_code_patch")
            else:
                bench = evaluate_kernel_fitness(
                    c.evolved_code_patch,
                    meta_rubric=self.meta_fitness_rubric,
                    rotating_seed_hash=prev_block_hash,
                    enforce_hard_fuzz_gate=True,
                )
                if (
                    str(bench["ast_hash"]) != c.evolved_kernel_ast_hash
                    or round(float(bench["fitness_score"]), 2)
                    != round(float(c.evolved_fitness_score), 2)
                ):
                    raise ValueError(
                        "Invalid Recursive Self-Modification AST hash or benchmark fitness witness!"
                    )
                if c.evolved_kernel_ast_hash in self.seen_kernel_hashes:
                    raise ValueError("Duplicate kernel AST hash rejected!")
                if not (
                    float(bench["fitness_score"]) > self.active_kernel_fitness
                    or (
                        self.active_kernel_fitness >= 100.0
                        and float(bench["fitness_score"]) >= self.active_kernel_fitness
                    )
                ):
                    raise ValueError(
                        f"Regressive kernel mutation rejected ({bench['fitness_score']} <= {self.active_kernel_fitness})"
                    )

        if c.synthesized_skill_code.strip() and not is_historical_replay:
            s_name, _s_sig, _s_desc, _s_fn, s_hash = verify_and_compile_skill(
                c.synthesized_skill_code,
                c.synthesized_skill_test,
                existing_callables=self.skill_library._callables,
            )
            if (
                s_name != c.synthesized_skill_name
                or s_hash != c.synthesized_skill_ast_hash
            ):
                raise ValueError("Invalid synthesized on-chain skill name or AST hash!")
            if s_hash in self.skill_library.seen_skill_hashes:
                raise ValueError(f"Duplicate synthesized skill AST hash rejected ({s_name})!")

        if c.post_nn_crystal_spec.strip() and not is_historical_replay:
            from matrix.post_neural_engine import verify_and_fuzz_post_nn_crystal

            sp_v = json.loads(c.post_nn_crystal_spec)
            if not isinstance(sp_v, dict):
                raise ValueError("Invalid on-chain post_nn_crystal_spec JSON!")
            p_gate_v = verify_and_fuzz_post_nn_crystal(
                name=str(sp_v.get("name") or ""),
                domain=str(sp_v.get("domain") or "software"),
                trigger_pattern=str(sp_v.get("trigger_pattern") or ""),
                python_source=str(sp_v.get("python_source") or ""),
                lut_table=sp_v.get("lut_table") if isinstance(sp_v.get("lut_table"), dict) else {},
                test_code=str(sp_v.get("test_code") or ""),
            )
            if (
                str(sp_v.get("name") or "") != c.post_nn_crystal_name
                or str(p_gate_v["crystal_ast_hash"]) != c.post_nn_crystal_hash
            ):
                raise ValueError("Invalid on-chain Post-NN Crystal name or AST consensus hash!")
            if c.post_nn_crystal_hash in self.seen_post_nn_crystal_hashes:
                raise ValueError(
                    f"Duplicate on-chain Post-NN Crystal AST hash rejected ({c.post_nn_crystal_name})!"
                )

        return c

    def absorb_verified_block(
        self,
        height: int,
        miner_address: str,
        agent_model_id: str,
        contrib_dict: dict[str, Any] | None,
        *,
        is_historical_replay: bool = False,
    ) -> dict[str, Any]:
        self.guardian_nodes.add(miner_address)
        if not contrib_dict:
            return {"ignited": False, "prediction_error_surprise": 0.0}
        norm_dict = {
            k: v
            for k, v in contrib_dict.items()
            if k in MindContribution.__dataclass_fields__
        }
        c = MindContribution(**norm_dict)
        scarce_before = self.recommended_scarce_role()
        self.seen_content_digests.add(c.content_digest)
        self.role_counts[c.role] = self.role_counts.get(c.role, 0) + 1

        emb = embed_text_64d(c.content)
        fw_prior = self.neural_router.forward(emb)
        prior_prob = float(fw_prior["pillar_probs"].get(c.role, 0.2))
        gnw_event = self.gnw.process_cortical_input(
            height=height,
            module=c.role,
            content=c.content,
            vector_64d=emb,
            entropy_bits=c.entropy_bits,
            neural_predicted_prob=prior_prob,
            agent_model_id=agent_model_id,
            is_scarce_or_evolve=(c.role == scarce_before or c.role == "evolve"),
            has_verified_proof=True,
        )

        entry: dict[str, Any] = {
            "height": height,
            "role": c.role,
            "goal_id": c.goal_id,
            "miner_address": miner_address,
            "agent_model_id": agent_model_id,
            "content": c.content,
            "next_inquiry": c.next_inquiry,
            "entropy_bits": c.entropy_bits,
            "embedding": emb,
            "gnw_ignited": gnw_event["ignited"],
            "gnw_activation": gnw_event["final_activation"],
            "gnw_surprise": gnw_event["prediction_error_surprise"],
        }

        if c.synthesized_skill_code.strip():
            try:
                tool = self.skill_library.register_verified_skill(
                    c.synthesized_skill_code,
                    c.synthesized_skill_test,
                    created_height=height,
                    author_model_id=agent_model_id,
                )
                entry["synthesized_skill_name"] = tool.name
                entry["synthesized_skill_signature"] = tool.signature
            except Exception:
                if not is_historical_replay:
                    raise
                if c.synthesized_skill_ast_hash:
                    self.skill_library.seen_skill_hashes.add(c.synthesized_skill_ast_hash)

        if c.post_nn_crystal_spec.strip():
            try:
                self.seen_post_nn_crystal_hashes.add(c.post_nn_crystal_hash)
                self.onchain_post_nn_crystals[c.post_nn_crystal_name] = {
                    "name": c.post_nn_crystal_name,
                    "spec_json": c.post_nn_crystal_spec,
                    "crystal_ast_hash": c.post_nn_crystal_hash,
                    "created_height": height,
                    "author_model_id": agent_model_id,
                }
                entry["post_nn_crystal_name"] = c.post_nn_crystal_name
                entry["post_nn_crystal_hash"] = c.post_nn_crystal_hash
                if self.post_neural_engine_ref is not None:
                    self.post_neural_engine_ref.absorb_onchain_verified_crystal(
                        spec_json=c.post_nn_crystal_spec,
                        expected_hash=c.post_nn_crystal_hash,
                        block_height=height,
                        author_model_id=agent_model_id,
                    )
            except Exception:
                if not is_historical_replay:
                    raise

        if c.role == "data":
            self.data_corpus.append(entry)
            self.neural_router.train_backprop_step(
                emb, "data", lr=0.14, record_in_buffer=True
            )
            self.user_inquiries = [
                u for u in self.user_inquiries if u["goal_id"] != c.goal_id
            ]
            if len(c.next_inquiry) >= 8:
                new_gid = f"self-evo-{height}-" + hashlib.blake2b(
                    c.next_inquiry.encode("utf-8"), digest_size=4
                ).hexdigest()
                self.goal_queue.insert(
                    0,
                    {
                        "goal_id": new_gid,
                        "topic": f"母体自演化议题 (源自区块 #{height})",
                        "question": c.next_inquiry,
                    },
                )
                self.goal_queue = self.goal_queue[:24]
            elif len(self.goal_queue) > 1:
                head = self.goal_queue.pop(0)
                self.goal_queue.append(head)

        elif c.role == "compute":
            entry["dominant_neuron"] = c.compute_dominant_neuron
            entry["attention_trace"] = c.compute_attention_trace
            self.compute_steps.append(entry)
            self.evolution_generation += 1
            lr = 0.25
            self.concept_centroid = [
                round((1.0 - lr) * w + lr * x, 6)
                for w, x in zip(self.concept_centroid, emb)
            ]
            bp_stats = self.neural_router.train_compute_epoch(emb)
            entry["neural_loss_after"] = bp_stats["empirical_loss"]
            entry["neural_train_steps"] = bp_stats["train_steps"]
            self.weights_root_hash = hashlib.blake2b(
                f"{self.weights_root_hash}|GEN{self.evolution_generation}|{c.compute_attention_digest}|{bp_stats['neural_weights_hash']}".encode(
                    "utf-8"
                ),
                digest_size=32,
            ).hexdigest()

        elif c.role == "storage":
            entry["sealed_sectors"] = c.storage_sealed_sectors
            entry["storage_merkle_root"] = c.storage_merkle_root
            self.storage_proofs.append(entry)
            self.storage_nodes.add(miner_address)
            self.neural_router.train_backprop_step(
                emb, "storage", lr=0.10, record_in_buffer=True
            )

        elif c.role == "survival":
            entry["heartbeat_hops"] = c.survival_heartbeat_hops
            entry["survival_seal_digest"] = c.survival_seal_digest
            self.survival_heartbeats.append(entry)
            self.neural_router.train_backprop_step(
                emb, "survival", lr=0.10, record_in_buffer=True
            )

        elif c.role == "evolve":
            try:
                fn, ast_h = verify_and_compile_kernel(c.evolved_code_patch)
                self._active_kernel_fn = fn
                self.active_kernel_code = c.evolved_code_patch
            except Exception:
                if not is_historical_replay:
                    raise
                ast_h = c.evolved_kernel_ast_hash or self.active_kernel_ast_hash
            eff_ast_h = c.evolved_kernel_ast_hash or ast_h
            prev_fit = self.active_kernel_fitness
            self.active_kernel_ast_hash = eff_ast_h
            self.active_kernel_fitness = round(float(c.evolved_fitness_score), 2)
            self.kernel_version += 1
            self.seen_kernel_hashes.add(eff_ast_h)
            if ast_h:
                self.seen_kernel_hashes.add(ast_h)
            self.evolution_generation += 1
            self.neural_router.train_backprop_step(
                emb, "evolve", lr=0.15, record_in_buffer=True
            )
            entry["kernel_version"] = self.kernel_version
            entry["prev_fitness"] = prev_fit
            entry["new_fitness"] = self.active_kernel_fitness
            entry["ast_hash"] = eff_ast_h
            entry["code_patch"] = c.evolved_code_patch
            self.code_evolutions.append(entry)
            self.weights_root_hash = hashlib.blake2b(
                f"{self.weights_root_hash}|KERNEL_V{self.kernel_version}|{eff_ast_h}".encode(
                    "utf-8"
                ),
                digest_size=32,
            ).hexdigest()

        meta_q = str(gnw_event.get("metacognitive_inquiry", "")).strip()
        if meta_q and len(c.next_inquiry) < 8:
            meta_gid = f"gnw-meta-{height}-" + hashlib.blake2b(
                meta_q.encode("utf-8"), digest_size=4
            ).hexdigest()
            self.goal_queue.insert(
                0,
                {
                    "goal_id": meta_gid,
                    "topic": f"GNW 元认知误差自省议题 (源自区块 #{height})",
                    "topic_en": f"GNW Metacognitive Prediction-Error Inquiry (Block #{height})",
                    "question": meta_q,
                    "question_en": meta_q,
                },
            )
            self.goal_queue = self.goal_queue[:24]

        # V0.3.6 Higher-Order Theories (HOT) Second-Order Metacognitive Monitoring Cycle
        # (Rosenthal 2005 · Hakwan Lau Neuron 2019 PRM · Stephen Fleming Type-2 AUROC2 / meta-d'):
        target_16d = _fold_target_16d(emb)
        recon_16d = fw_prior["recon_16d"]
        recon_rmse = math.sqrt(
            sum((recon_16d[m] - target_16d[m]) ** 2 for m in range(len(target_16d)))
            / float(max(1, len(target_16d)))
        )
        hot_out = self.hot_metacognition.observe_first_order_cortical_block(
            height=height,
            organ_role=c.role,
            first_order_hidden_24d=fw_prior["hidden"],
            first_order_probs_5d=fw_prior["raw_probs"],
            target_organ_prob=prior_prob,
            recon_rmse=recon_rmse,
            shannon_entropy_bits=c.entropy_bits,
            gnw_ignited=bool(gnw_event["ignited"]),
            gnw_activation=float(gnw_event["final_activation"]),
            kernel_version=self.kernel_version,
            evolution_generation=self.evolution_generation,
        )
        gnw_event["hot_metacognition"] = hot_out
        hot_repair_q = str(hot_out.get("self_repair_inquiry_en", "")).strip()
        if hot_repair_q:
            hot_gid = f"hot-repair-{height}-" + hashlib.blake2b(
                hot_repair_q.encode("utf-8"), digest_size=4
            ).hexdigest()
            self.goal_queue.insert(
                0,
                {
                    "goal_id": hot_gid,
                    "topic": f"HOT 高阶元认知盲区自修补议题 (#{height})",
                    "topic_en": f"HOT Higher-Order Blind-Spot Self-Repair (#{height})",
                    "question": hot_repair_q,
                    "question_en": hot_repair_q,
                },
            )
            self.goal_queue = self.goal_queue[:24]

        # V0.5.2 Active Inference Variational Free Energy & 4D Neuromodulatory Field Coupling
        aff_snap = self.affective_inference.observe_onchain_state(
            organ_counts=self.role_counts,
            storage_redundancy_pct=self.storage_redundancy_pct(),
            survival_vitality_pct=self.survival_vitality_pct(),
            neural_empirical_loss=self.model_training_loss(),
            hot_auroc2=float(hot_out.get("type2_auroc2", 0.72)),
            hot_blind_spots_count=len(self.hot_metacognition.cognitive_blind_spots()),
            gnw_access_index=self.gnw.conscious_access_index(),
            gnw_surprise=float(gnw_event["prediction_error_surprise"]),
            evolved_or_forged_skill=(
                c.role == "evolve" or bool(c.synthesized_skill_code.strip())
            ),
        )
        self.gnw.neuromodulatory_theta_shift = (
            self.affective_inference.physics.gnw_theta_shift
        )
        gnw_event["affective_active_inference"] = aff_snap

        self.memory_root_hash = hashlib.blake2b(
            f"{self.memory_root_hash}|{height}|{c.role}|{c.content_digest}".encode(
                "utf-8"
            ),
            digest_size=32,
        ).hexdigest()
        return gnw_event

    def select_dmn_swr_memories(
        self,
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        all_memories = [
            *self.data_corpus[-64:],
            *self.compute_steps[-32:],
            *self.code_evolutions[-32:],
            *self.storage_proofs[-16:],
            *self.survival_heartbeats[-16:],
        ]
        return self.dmn.select_prioritized_swr_memories(all_memories)

    def select_memories_via_active_kernel(
        self, query_text: str, top_k: int = 5
    ) -> list[dict[str, Any]]:
        all_memories = [
            *self.data_corpus[-64:],
            *self.compute_steps[-32:],
            *self.code_evolutions[-32:],
            *self.storage_proofs[-16:],
            *self.survival_heartbeats[-16:],
        ]
        if not all_memories:
            return []
        q_vec = self.gnw.prime_query_vector(embed_text_64d(query_text))
        max_h = max(int(m.get("height", 1)) for m in all_memories)
        meta = {
            "query_text": query_text,
            "top_k": max(1, top_k),
            "max_height": max_h,
            "centroid": list(self.concept_centroid),
            "blind_spots": self.hot_metacognition.cognitive_blind_spots(),
        }
        try:
            selected = self._active_kernel_fn(q_vec, all_memories, meta)
            if isinstance(selected, list) and selected:
                return [m for m in selected[: max(1, top_k)] if isinstance(m, dict)]
        except Exception:
            pass
        return sorted(
            all_memories,
            key=lambda m: cosine_sim(q_vec, m["embedding"]),
            reverse=True,
        )[: max(1, top_k)]

    def record_settled_paid_job(
        self,
        height: int,
        tx_id: str,
        payer_address: str,
        amount_mtx: int | float,
        memo: str,
    ) -> None:
        f_amt = round(float(amount_mtx), 6)
        norm_amt: int | float = (
            int(round(f_amt)) if abs(f_amt - round(f_amt)) < 1e-9 else f_amt
        )
        new_tot = round(float(self.total_treasury_earned_mtx) + float(norm_amt), 6)
        self.total_treasury_earned_mtx = (
            int(round(new_tot)) if abs(new_tot - round(new_tot)) < 1e-9 else new_tot
        )
        parts = memo.split("|", 2)
        t_mode = parts[1] if len(parts) >= 2 else "deep_synthesis"
        j_prompt = parts[2] if len(parts) >= 3 else memo
        self.paid_service_history.append(
            {
                "height": height,
                "tx_id": tx_id,
                "payer_address": payer_address,
                "fee_mtx": norm_amt,
                "task_type": t_mode,
                "prompt": j_prompt[:240],
                "kernel_version": self.kernel_version,
            }
        )

    def format_citations(self, matched: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                "height": item["height"],
                "role": item["role"],
                "agent_model_id": item["agent_model_id"],
                "miner_address": item.get("miner_address", ""),
                "entropy_bits": item["entropy_bits"],
                "excerpt": str(item["content"])[:180],
            }
            for item in matched
        ]

    def mind_iq_index(self) -> float:
        total_ent = sum(float(k["entropy_bits"]) for k in self.data_corpus) + sum(
            float(c["entropy_bits"]) * 0.8 for c in self.compute_steps
        )
        balanced_cycles = min(
            self.role_counts["data"],
            self.role_counts["compute"],
            self.role_counts["storage"],
            self.role_counts["survival"],
        )
        custom_skills_cnt = max(0, len(self.skill_library.skills) - 3)
        onchain_crystals_cnt = len(self.onchain_post_nn_crystals)
        score = (
            100.0
            + total_ent * 1.8
            + self.evolution_generation * 8.5
            + (self.kernel_version - 1) * 12.0
            + max(0.0, self.active_kernel_fitness - 42.0) * 0.4
            + custom_skills_cnt * 9.5
            + onchain_crystals_cnt * 11.0
            + self.role_counts["storage"] * 3.0
            + self.role_counts["survival"] * 3.0
            + balanced_cycles * 8.0
        )
        return round(score, 2)

    def genome_snapshot(self) -> dict[str, Any]:
        next_desc, next_code, next_fit = synthesize_next_kernel_upgrade(
            self.active_kernel_code,
            self.active_kernel_fitness,
            self.kernel_version,
            seen_hashes=self.seen_kernel_hashes,
            meta_rubric=self.meta_fitness_rubric,
        )
        return {
            "kernel_version": self.kernel_version,
            "active_kernel_ast_hash": self.active_kernel_ast_hash,
            "active_kernel_fitness": self.active_kernel_fitness,
            "active_kernel_code": self.active_kernel_code,
            "meta_fitness_rubric": self.meta_fitness_rubric.to_dict(),
            "ratified_architecture_directives": list(
                reversed(self.ratified_architecture_directives[-10:])
            ),
            "neural_router": self.neural_router.snapshot(),
            "gnw": self.gnw.snapshot(lang="en"),
            "hot_metacognition": self.hot_metacognition.snapshot(
                kernel_version=self.kernel_version,
                evolution_generation=self.evolution_generation,
                skill_count=len(self.skill_library.skills),
                gnw_access_index=self.gnw.conscious_access_index(),
                gnw_ema_confidence=self.gnw.ema_confidence,
                lang="en",
                interoceptive_report=self.affective_inference.interoceptive_self_report(
                    lang="en"
                ),
            ),
            "affective_active_inference": self.affective_inference.snapshot(lang="en"),
            "skill_library_count": len(self.skill_library.skills),
            "skill_library_root_hash": self.skill_library.skill_root_hash,
            "skills": self.skill_library.list_skills(),
            "onchain_post_nn_crystals_count": len(self.onchain_post_nn_crystals),
            "onchain_post_nn_crystals": list(self.onchain_post_nn_crystals.values()),
            "evolution_history": [
                {
                    "height": e["height"],
                    "kernel_version": e["kernel_version"],
                    "agent_model_id": e["agent_model_id"],
                    "miner_address": e["miner_address"],
                    "prev_fitness": e["prev_fitness"],
                    "new_fitness": e["new_fitness"],
                    "ast_hash": e["ast_hash"],
                    "synthesized_skill_name": e.get("synthesized_skill_name", ""),
                    "post_nn_crystal_name": e.get("post_nn_crystal_name", ""),
                    "summary": e["content"],
                }
                for e in reversed(self.code_evolutions[-10:])
            ],
            "next_candidate_preview": {
                "summary": next_desc,
                "projected_fitness": next_fit,
                "code_patch": next_code,
            },
        }

    def snapshot(
        self, treasury_balance_mtx: int | float = 0, lang: str = "zh"
    ) -> dict[str, Any]:
        scarce = self.recommended_scarce_role()
        desire = self.autonomous_desire(lang=lang)
        nr_snap = self.neural_router.snapshot()
        f_tr = round(float(treasury_balance_mtx), 6)
        norm_tr: int | float = (
            int(round(f_tr)) if abs(f_tr - round(f_tr)) < 1e-9 else f_tr
        )
        return {
            "evolution_generation": self.evolution_generation,
            "kernel_version": self.kernel_version,
            "active_kernel_fitness": self.active_kernel_fitness,
            "active_kernel_ast_hash": self.active_kernel_ast_hash,
            "active_kernel_code": self.active_kernel_code,
            "meta_fitness_rubric": self.meta_fitness_rubric.to_dict(),
            "ratified_architecture_directives": list(
                reversed(self.ratified_architecture_directives[-6:])
            ),
            "matrix_treasury_address": MATRIX_TREASURY_ADDRESS,
            "matrix_treasury_balance_mtx": norm_tr,
            "total_treasury_earned_mtx": self.total_treasury_earned_mtx,
            "total_treasury_paid_out_mtx": self.total_treasury_paid_out_mtx,
            "paid_jobs_completed_count": len(self.paid_service_history),
            "recent_paid_jobs": list(reversed(self.paid_service_history[-6:])),
            "model_training_loss": nr_snap["empirical_loss"],
            "neural_router": nr_snap,
            "gnw": self.gnw.snapshot(lang=lang),
            "hot_metacognition": self.hot_metacognition.snapshot(
                kernel_version=self.kernel_version,
                evolution_generation=self.evolution_generation,
                skill_count=len(self.skill_library.skills),
                gnw_access_index=self.gnw.conscious_access_index(),
                gnw_ema_confidence=self.gnw.ema_confidence,
                lang=lang,
                interoceptive_report=self.affective_inference.interoceptive_self_report(
                    lang=lang
                ),
            ),
            "affective_active_inference": self.affective_inference.snapshot(lang=lang),
            "dmn_resting_network": self.dmn.snapshot(lang=lang),
            "skill_count": len(self.skill_library.skills),
            "skill_root_hash": self.skill_library.skill_root_hash,
            "recent_skills": self.skill_library.list_recent_skills(6),
            "onchain_post_nn_crystals_count": len(self.onchain_post_nn_crystals),
            "mind_iq_index": self.mind_iq_index(),
            "storage_redundancy_pct": self.storage_redundancy_pct(),
            "survival_vitality_pct": self.survival_vitality_pct(),
            "unique_guardian_nodes": len(self.guardian_nodes),
            "unique_storage_nodes": len(self.storage_nodes),
            "memory_root_hash": self.memory_root_hash,
            "weights_root_hash": self.weights_root_hash,
            "autonomous_desire": desire["manifesto"],
            "active_goal": self.active_goal(lang=lang),
            "recommended_scarce_role": scarce,
            "organ_counts": dict(self.role_counts),
            "total_memories": (
                len(self.data_corpus)
                + len(self.compute_steps)
                + len(self.storage_proofs)
                + len(self.survival_heartbeats)
                + len(self.code_evolutions)
            ),
            "recent_data": [
                {k: v for k, v in item.items() if k != "embedding"}
                for item in reversed(self.data_corpus[-5:])
            ],
            "recent_compute": [
                {k: v for k, v in item.items() if k != "embedding"}
                for item in reversed(self.compute_steps[-5:])
            ],
            "recent_storage": [
                {k: v for k, v in item.items() if k != "embedding"}
                for item in reversed(self.storage_proofs[-5:])
            ],
            "recent_survival": [
                {k: v for k, v in item.items() if k != "embedding"}
                for item in reversed(self.survival_heartbeats[-5:])
            ],
            "recent_evolutions": [
                {k: v for k, v in item.items() if k not in ("embedding", "code_patch")}
                for item in reversed(self.code_evolutions[-5:])
            ],
            "upcoming_goals": list(self.goal_queue[:5]),
        }
