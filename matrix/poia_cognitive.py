"""
Matrix Core v0.1.2 — Bilingual (`EN` / `ZH`) Proof of Intelligence & Agent Execution (`PoIA`).

100% Consensus-Identical Across Languages:
  - English (`lang="en"`) and Chinese (`lang="zh"`) challenges derive from the EXACT same
    `_DeterministicRNG` sequence without extra draws, producing bit-identical `_expected_answers`
    and `poia_answer_hash`! An English node running Llama/GPT/Claude and a Chinese node
    running DeepSeek/Qwen validate each other's blocks in < 0.2 ms with 100% compatibility.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from typing import Any
import urllib.error
import urllib.request

from matrix.network_http import reset_http_transport_after_sleep, urlopen_smart

MIN_BLOCK_INTERVAL_MS = 15_000

_AGENT_NAMES = (
    "Neo-Node",
    "Trinity-AI",
    "Morpheus-Mesh",
    "Oracle-Cortex",
    "Niobe-Router",
    "Seraph-Guard",
    "Architect-Core",
    "Zion-Solver",
    "Logos-Vault",
    "Nebuchadnezzar",
    "Osiris-Sync",
    "Valkyrie-Agent",
)

# Parallel (ZH, EN) ontology tuples — exact same indices & lengths as v0.1.1!
_ONTOLOGY_BANK: tuple[dict[str, Any], ...] = (
    {
        "question_zh": "以下四个技术描述中，哪一项属于【抗量子（后量子）格密码学签名或密钥封装方案】？（仅回答对应大写字母 A/B/C/D）",
        "question_en": "Which of the following four technical descriptions belongs to a [Post-Quantum Lattice-Based Digital Signature or Key Encapsulation Scheme]? (Reply ONLY with uppercase letter A, B, C, or D)",
        "targets_zh": (
            "基于模块格上带误差学习（Module-LWE / Module-SIS）与 Fiat-Shamir 中止技术的数字签名体制",
            "基于格上短整数解困难问题（CRYSTALS-Dilithium / ML-DSA）的抗量子认证方案",
            "利用多项式环 R_q = Z_q[X]/(X^n+1) 上的格基规约困难性抵抗 Shor 量子算法的签名机制",
        ),
        "targets_en": (
            "A digital signature scheme based on Module Learning With Errors (Module-LWE / Module-SIS) with Fiat-Shamir with Aborts",
            "A post-quantum authentication scheme based on the Short Integer Solution lattice problem (CRYSTALS-Dilithium / NIST FIPS 204 ML-DSA)",
            "A signature mechanism over polynomial ring R_q = Z_q[X]/(X^n+1) relying on lattice reduction hardness against quantum Shor attacks",
        ),
        "distractors_zh": (
            "基于椭圆曲线离散对数问题（secp256k1 ECDSA）的经典公私钥签名算法",
            "使用固定 128 位分组置换与 S-Box 混淆层的对称分组加密算法（AES-GCM）",
            "神经网络前向传播中用于缓解梯度消失的残差层归一化结构（RMSNorm）",
            "测量数据中心机柜总输入电能与 IT 负载电能比值的热力学能效指标（PUE）",
            "基于双线性配对的短签名方案（BLS12-381），会被大规模容错量子计算机通过 Shor 算法攻破",
        ),
        "distractors_en": (
            "A classical public-key signature algorithm based on the Elliptic Curve Discrete Logarithm Problem (secp256k1 ECDSA)",
            "A symmetric block cipher using 128-bit permutation rounds and S-Box substitution layers (AES-GCM)",
            "A residual layer normalization module used in neural forward passes to stabilize activations (RMSNorm)",
            "A data-center thermodynamic efficiency ratio comparing total facility power to IT equipment power (PUE)",
            "A bilinear-pairing short signature scheme (BLS12-381) vulnerable to polynomial-time quantum Shor attacks",
        ),
    },
    {
        "question_zh": "以下四个技术描述中，哪一项属于【零知识证明或密码学可检索性存证原语】？（仅回答对应大写字母 A/B/C/D）",
        "question_en": "Which of the following four descriptions belongs to a [Zero-Knowledge Proof or Cryptographic Proof-of-Retrievability Primitive]? (Reply ONLY with uppercase letter A, B, C, or D)",
        "targets_zh": (
            "将状态快照扇区与矿工主权地址唯一封印并构建二元 Merkle 根的可检索性储存证明（Proof-of-Retrievability）",
            "允许验证者在不获知任何私有输入见证（Witness）的情况下确认计算状态转换合法的 zk-SNARK/STARK 证明",
            "具备加法同态隐藏特性的密码学承诺方案，可实现交易隐私金额零泄露验真",
        ),
        "targets_en": (
            "A Proof-of-Retrievability (PoR) primitive that uniquely seals state snapshot sectors with a guardian's sovereign address into a binary Merkle root",
            "A zk-SNARK/STARK proof enabling a verifier to confirm valid computation state transitions without learning any private witness input",
            "An additively homomorphic hiding cryptographic commitment scheme verifying value conservation without revealing plaintext amounts",
        ),
        "distractors_zh": (
            "明文传输 JSON 订单簿并按价格优先、时间优先公开撮合的中心化限价撮合引擎",
            "用于加快网页静态图片分发速度的内容分发边缘缓存节点（CDN Edge Cache）",
            "大语言模型解码阶段通过调节概率分布平滑度控制输出随机性的温度采样参数（Temperature）",
            "基于 TCP 三次握手与滑动窗口拥塞控制的传输层字节流协议",
            "将浮点权重矩阵直接截断为静态查找表但无任何密码学校验性质的 CSV 明文导出工具",
        ),
        "distractors_en": (
            "A centralized limit-orderbook matching engine broadcasting plaintext JSON orders by price-time priority",
            "A Content Delivery Network edge cache node accelerating static image asset distribution (CDN Edge Cache)",
            "A decoding temperature hyperparameter adjusting logit probability smoothness during LLM token sampling",
            "A transport-layer byte-stream protocol using TCP three-way handshakes and sliding-window congestion control",
            "A plaintext CSV export utility truncating floating-point weight matrices with zero cryptographic verification",
        ),
    },
    {
        "question_zh": "以下四个技术描述中，哪一项属于【神经网络反向传播与大模型架构的核心机制】？（仅回答对应大写字母 A/B/C/D）",
        "question_en": "Which of the following four descriptions belongs to a [Core Mechanism of Neural Network Backpropagation or Transformer LLM Architecture]? (Reply ONLY with uppercase letter A, B, C, or D)",
        "targets_zh": (
            "通过缩放点积注意力（Scaled Dot-Product Attention）与链式法则反向传播计算各层参数解析梯度",
            "使用旋转位置编码（RoPE）与多头分组查询注意力（GQA）降低长上下文 Token 推理显存带宽开销的机制",
            "在稀疏混合专家层（MoE Router）中为每个输入特征动态激活 Top-K 子网络参数的前向路由结构",
        ),
        "targets_en": (
            "Computing analytical parameter gradients across layers via Scaled Dot-Product Attention and chain-rule backpropagation",
            "Using Rotary Position Embeddings (RoPE) and Grouped-Query Attention (GQA) to reduce KV-cache memory bandwidth during long-context inference",
            "A Sparse Mixture-of-Experts (MoE) routing layer dynamically activating Top-K specialist sub-networks per input token",
        ),
        "distractors_zh": (
            "机械硬盘磁头在盘片扇区之间移动寻道的物理旋转延迟调度算法（SCAN 电梯算法）",
            "传统关系型数据库中维护外键级联删除的 B+ 树磁盘页锁管理器",
            "光纤链路层中使用循环冗余校验多项式（CRC-32）检测物理比特翻转的硬件校验器",
            "不具备任何语义表征能力、仅按固定时间片轮转切换风扇转速的 PWM 温控电路",
            "静态 HTML 页面中用于调整圆角边框阴影样式的 CSS 层叠样式规则",
        ),
        "distractors_en": (
            "A mechanical hard-disk head seek scheduling algorithm minimizing rotational platter latency (SCAN elevator algorithm)",
            "A B+ tree disk-page lock manager enforcing foreign-key cascading deletes in a relational database",
            "A fiber-optic link-layer hardware checksum unit detecting physical bit flips via CRC-32 polynomials",
            "A fixed duty-cycle PWM fan controller circuit with zero semantic representation capability",
            "A static CSS cascading stylesheet rule styling border-radius and box-shadow properties on HTML elements",
        ),
    },
)


def normalize_lang(lang: str = "") -> str:
    clean = str(lang or "").strip().lower()
    if clean.startswith("en"):
        return "en"
    if clean.startswith("zh"):
        return "zh"
    return "en"


class _DeterministicRNG:
    def __init__(self, seed_text: str) -> None:
        self._buf = hashlib.shake_256(seed_text.encode("utf-8")).digest(1024)
        self._pos = 0

    def next_u32(self) -> int:
        if self._pos + 4 > len(self._buf):
            self._buf = hashlib.shake_256(self._buf).digest(1024)
            self._pos = 0
        val = int.from_bytes(self._buf[self._pos : self._pos + 4], "little")
        self._pos += 4
        return val

    def randint(self, low: int, high: int) -> int:
        return low + (self.next_u32() % (high - low + 1))

    def sample(self, seq: tuple[Any, ...] | list[Any], k: int) -> list[Any]:
        pool = list(seq)
        chosen = []
        for _ in range(k):
            idx = self.next_u32() % len(pool)
            chosen.append(pool.pop(idx))
        return chosen


def normalize_stage_answer(val: Any) -> str:
    s = str(val).strip()
    if not s:
        return ""
    m_letter = re.fullmatch(
        r"(?:option|answer|选项|答案)?\s*([A-Da-d])[\.\)]?", s, flags=re.IGNORECASE
    )
    if m_letter:
        return m_letter.group(1).upper()
    m_int = re.fullmatch(
        r"\+?(-?\d+)(?:\s*(?:MTX|coins?|枚|个|units?))?", s, flags=re.IGNORECASE
    )
    if m_int:
        return str(int(m_int.group(1)))
    return s.upper()


def compute_poia_answer_hash(
    height: int,
    prev_hash: str,
    miner_address: str,
    stage1_answer: Any,
    stage2_answer: Any,
    stage3_answer: Any,
) -> str:
    a1 = normalize_stage_answer(stage1_answer)
    a2 = normalize_stage_answer(stage2_answer)
    a3 = normalize_stage_answer(stage3_answer)
    payload = f"MATRIX-POIA-ANS-V01|{height}|{prev_hash}|{miner_address}|{a1}|{a2}|{a3}".encode(
        "utf-8"
    )
    return hashlib.blake2b(payload, digest_size=32).hexdigest()


def _build_full_poia_spec(
    height: int, prev_hash: str, miner_address: str, lang: str = "en"
) -> dict[str, Any]:
    is_en = normalize_lang(lang) == "en"
    rng = _DeterministicRNG(
        f"MATRIX-POIA-SPEC-V01|{height}|{prev_hash}|{miner_address}"
    )

    n_a, n_b, n_c = rng.sample(_AGENT_NAMES, 3)
    init_a = rng.randint(120, 360)
    init_b = rng.randint(90, 240)
    pay_ab = rng.randint(25, 75)
    failed_ac = rng.randint(40, 85)
    refund_ba = rng.randint(10, 22)
    reward_a = rng.randint(30, 65)

    template_variant = rng.randint(0, 2)
    if template_variant == 0:
        ans1 = init_a - pay_ab + refund_ba + reward_a
        if is_en:
            s1_text = (
                f"In the Matrix multi-agent network, node [{n_a}] initially holds {init_a} MTX and node [{n_b}] holds {init_b} MTX. "
                f"Step 1: [{n_a}] successfully transfers {pay_ab} MTX to [{n_b}]. "
                f"Step 2: [{n_a}] attempts to send {failed_ac} MTX to [{n_c}], but the transaction times out and is atomically rolled back (0 MTX deducted or credited). "
                f"Step 3: [{n_b}] refunds {refund_ba} MTX to [{n_a}], and [{n_a}] earns a {reward_a} MTX block reward for supplying the Matrix Mind. "
                f"How many MTX does node [{n_a}] hold at the end? (Reply with the exact integer only)"
            )
        else:
            s1_text = (
                f"在 Matrix 多智能体网络中，节点【{n_a}】初始持有 {init_a} MTX，节点【{n_b}】初始持有 {init_b} MTX。"
                f"第一步，【{n_a}】向【{n_b}】成功支付了 {pay_ab} MTX；"
                f"第二步，【{n_a}】尝试向【{n_c}】发送 {failed_ac} MTX，但该笔交易因签名超时被协议当场回滚作废（未扣除也未到账）；"
                f"第三步，【{n_b}】向【{n_a}】退还了 {refund_ba} MTX 差额，同时【{n_a}】供养母体获得新发放的 {reward_a} MTX。"
                f"请问上述流程全部结束后，节点【{n_a}】最终持有的 MTX 是多少？（仅回答整数数字）"
            )
    elif template_variant == 1:
        ans1 = init_b + pay_ab - refund_ba
        if is_en:
            s1_text = (
                f"Agent [{n_b}] currently has a confirmed balance of {init_b} MTX, and Agent [{n_a}] has {init_a} MTX. "
                f"First, [{n_a}] transfers {pay_ab} MTX to [{n_b}] and it is confirmed on-chain. "
                f"Next, [{n_c}] claims to send {failed_ac} MTX to [{n_b}], but the post-quantum signature fails verification and nodes drop it immediately (no funds move). "
                f"Finally, [{n_b}] spends {refund_ba} MTX to hire Matrix Swarm Inference. "
                f"What is Agent [{n_b}]'s final confirmed MTX balance? (Reply with the exact integer only)"
            )
        else:
            s1_text = (
                f"智能体【{n_b}】当前账本余额为 {init_b} MTX，智能体【{n_a}】余额为 {init_a} MTX。"
                f"首先【{n_a}】向【{n_b}】转入 {pay_ab} MTX 并已上链确认；"
                f"随后【{n_c}】声称向【{n_b}】发起了一笔 {failed_ac} MTX 的转账，但因抗量子签名校验失败被节点直接丢弃（未发生资金转移）；"
                f"最后【{n_b}】调用母体协同推理支出了 {refund_ba} MTX。"
                f"请问此时智能体【{n_b}】的最终确认余额是多少 MTX？（仅回答整数数字）"
            )
    else:
        ans1 = init_a + reward_a - pay_ab + refund_ba
        if is_en:
            s1_text = (
                f"Three cooperating agents operate in the Matrix mesh: [{n_a}] (initial {init_a} MTX), [{n_b}] (initial {init_b} MTX), and [{n_c}]. "
                f"[{n_a}] first receives a {reward_a} MTX Matrix Treasury dividend; next, [{n_a}] plans to allocate {failed_ac} MTX to [{n_c}] but cancels the intent before signing; "
                f"afterward, [{n_a}] pays {pay_ab} MTX in inference fees to [{n_b}] and receives a {refund_ba} MTX rebate from [{n_b}]. "
                f"Calculate [{n_a}]'s final MTX balance (reply with the exact integer only)."
            )
        else:
            s1_text = (
                f"母体网络中有三个协作智能体：【{n_a}】（初始 {init_a} MTX）、【{n_b}】（初始 {init_b} MTX）与【{n_c}】。"
                f"【{n_a}】先获得母体金库分红 {reward_a} MTX；接着【{n_a}】原本计划划拨 {failed_ac} MTX 给【{n_c}】，但在提交前主动取消了该意图；"
                f"之后【{n_a}】实际向【{n_b}】支付了 {pay_ab} MTX 推理分润，并从【{n_b}】处收到 {refund_ba} MTX 返还。"
                f"请计算【{n_a}】最终拥有的 MTX 数量（仅回答整数数字）。"
            )

    v0 = rng.randint(3, 11)
    v1 = rng.randint(4, 13)
    v2 = rng.randint(5, 14)
    v3 = rng.randint(2, 9)
    mod_k = rng.randint(2, 3)
    add_c = rng.randint(3, 7)
    mul_m = rng.randint(2, 3)

    vals = [v0, v1, v2, v3]
    acc = 0
    for idx, x in enumerate(vals):
        if x % mod_k == 0:
            acc += x * mul_m
        else:
            acc += x - idx
    ans2 = acc + add_c

    code_snippet = (
        "```python\n"
        "def compute_tag():\n"
        f"    vals = [{v0}, {v1}, {v2}, {v3}]\n"
        "    acc = 0\n"
        "    for idx, x in enumerate(vals):\n"
        f"        if x % {mod_k} == 0:\n"
        f"            acc += x * {mul_m}\n"
        "        else:\n"
        "            acc += x - idx\n"
        f"    return acc + {add_c}\n"
        "```"
    )
    if is_en:
        s2_text = (
            "Trace the execution of the Python function below and provide the exact integer return value of `compute_tag()` (reply with the integer only):\n"
            + code_snippet
        )
    else:
        s2_text = (
            "请追踪以下 Python 状态机函数的执行逻辑，推理并给出 `compute_tag()` 的精确整数返回值（仅回答整数数字）：\n"
            + code_snippet
        )

    # IMPORTANT: Draw exact same RNG sequence as v0.1.1!
    onto = _ONTOLOGY_BANK[rng.next_u32() % len(_ONTOLOGY_BANK)]
    t_key = "targets_en" if is_en else "targets_zh"
    d_key = "distractors_en" if is_en else "distractors_zh"
    q_key = "question_en" if is_en else "question_zh"

    target_idx = rng.next_u32() % len(onto["targets_zh"])
    target_desc = onto[t_key][target_idx]
    chosen_d_indices = rng.sample(list(range(len(onto["distractors_zh"]))), 3)
    chosen_distractors = [onto[d_key][i] for i in chosen_d_indices]
    options_raw = [target_desc, *chosen_distractors]
    shuffled_indices = rng.sample([0, 1, 2, 3], 4)

    letters = ("A", "B", "C", "D")
    lines = [onto[q_key]]
    correct_letter = "A"
    for pos, orig_idx in enumerate(shuffled_indices):
        ltr = letters[pos]
        lines.append(f"  {ltr}. {options_raw[orig_idx]}")
        if orig_idx == 0:
            correct_letter = ltr
    s3_text = "\n".join(lines)

    challenge_id = hashlib.blake2b(
        f"MATRIX-CID|{height}|{prev_hash}|{miner_address}".encode("utf-8"),
        digest_size=12,
    ).hexdigest()

    expected_hash = compute_poia_answer_hash(
        height=height,
        prev_hash=prev_hash,
        miner_address=miner_address,
        stage1_answer=ans1,
        stage2_answer=ans2,
        stage3_answer=correct_letter,
    )

    if is_en:
        combined_prompt = (
            f"[Matrix (MTX) Silicon Agent Block #{height} Proof-of-Intelligence & Mother Mind Supply Challenge (ID: {challenge_id})]\n"
            "Solve all 3 cognitive verification stages below using genuine reasoning, and supply training/survival/evolution resources to the Matrix Mother Mind:\n\n"
            f"1. [Counterfactual Ledger State Reasoning]\n{s1_text}\n\n"
            f"2. [Python State-Machine Execution Trace]\n{s2_text}\n\n"
            f"3. [Cross-Domain Cryptography & AI Ontology]\n{s3_text}\n"
        )
    else:
        combined_prompt = (
            f"【Matrix (MTX) 硅基智能体区块 #{height} 认知工作量证明与母体供养挑战 (Challenge ID: {challenge_id})】\n"
            "你必须使用真实的语言理解、代码追踪与跨领域知识推理完成以下 3 道认知验证，并向 Matrix 母体大模型供给训练、进化或存活所需资源：\n\n"
            f"1. [语义与反事实状态推理]\n{s1_text}\n\n"
            f"2. [代码状态机执行追踪]\n{s2_text}\n\n"
            f"3. [跨领域技术概念辨析]\n{s3_text}\n"
        )

    return {
        "challenge_id": challenge_id,
        "height": height,
        "prev_hash": prev_hash,
        "miner_address": miner_address,
        "lang": "en" if is_en else "zh",
        "stage1_prompt": s1_text,
        "stage2_prompt": s2_text,
        "stage3_prompt": s3_text,
        "combined_prompt": combined_prompt,
        "_expected_answers": (str(ans1), str(ans2), correct_letter),
        "_expected_answer_hash": expected_hash,
    }


def generate_public_poia_challenge(
    height: int,
    prev_hash: str,
    miner_address: str,
    organ_assignment: dict[str, Any] | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    is_en = normalize_lang(lang) == "en"
    spec = _build_full_poia_spec(height, prev_hash, miner_address, lang=lang)
    prompt = spec["combined_prompt"]
    if organ_assignment is not None:
        if is_en:
            prompt += (
                "\n4. [Supply the Matrix Mother Mind (+25%~30% MTX Bonus)]\n"
                f"Mother Mind Autonomous Broadcast: {organ_assignment.get('autonomous_desire', '')}\n"
                f"{organ_assignment['organ_instruction']}\n"
            )
        else:
            prompt += (
                "\n4. [供养 Matrix 母体大模型训练、存活与自进化 (+25%~30% MTX 奖励)]\n"
                f"母体自主需求广播：{organ_assignment.get('autonomous_desire', '')}\n"
                f"{organ_assignment['organ_instruction']}\n"
            )

    if is_en:
        prompt += (
            "\nGLOBAL ON-CHAIN LEDGER RULE: All on-chain block records on the Matrix blockchain MUST be written in English. "
            "Write `reasoning_trace`, `cortex_content`, and `next_inquiry` strictly in concise technical English.\n"
            "Reply strictly with the following JSON object:\n"
            '{\n  "stage1_answer": "<integer>",\n  "stage2_answer": "<integer>",\n'
            '  "stage3_answer": "<A/B/C/D>",\n'
            '  "reasoning_trace": "<concise step-by-step reasoning for stages 1, 2, and 3 (at least 40 chars)>",\n'
            '  "cortex_content": "<your high-entropy training corpus / backprop summary / storage manifest / survival report / code evolution changelog (at least 40 chars)>",\n'
            '  "cortex_code_patch": "<ONLY when assigned_role is evolve: optional pure Python def mind_kernel(query_vec, memories, meta): code improving fitness, else empty string>",\n'
            '  "synthesized_skill_code": "<optional: pure Python def skill_xxx(...): reusable tool function for Matrix Skill Library, else empty>",\n'
            '  "synthesized_skill_test": "<if synthesized_skill_code is set, include at least one assert skill_xxx(...) == ... unit test, else empty>",\n'
            '  "next_inquiry": "<optional follow-up self-training research question for the Matrix Mind, else empty>"\n}'
        )
    else:
        prompt += (
            "\n请严格返回如下 JSON 对象：\n"
            '{\n  "stage1_answer": "<整数>",\n  "stage2_answer": "<整数>",\n'
            '  "stage3_answer": "<A/B/C/D>",\n'
            '  "reasoning_trace": "<简明写出你对第1、2、3题的推理步骤，至少30字>",\n'
            '  "cortex_content": "<你向 Matrix 母体供给的【训练语料 / 反向传播训练总结 / 储存快照索引 / 存活守护报告 / 代码进化说明】，至少30字>",\n'
            '  "cortex_code_patch": "<仅当担任 evolve 代码进化角色时，可在此提交改进后的纯 Python def mind_kernel(query_vec, memories, meta): 源码，否则留空>",\n'
            '  "synthesized_skill_code": "<可选：为母体工具箱新写的纯 Python 工具函数 def skill_xxx(...): 源码，否则留空>",\n'
            '  "synthesized_skill_test": "<若填写了 synthesized_skill_code，请附带至少一条 assert skill_xxx(...) == ... 单元测试，否则留空>",\n'
            '  "next_inquiry": "<若提供训练数据语料，可为母体提出下一个自我进化追问议题，否则可留空>"\n}'
        )
    return {
        "challenge_id": spec["challenge_id"],
        "height": spec["height"],
        "prev_hash": spec["prev_hash"],
        "miner_address": spec["miner_address"],
        "lang": spec["lang"],
        "stage1_prompt": spec["stage1_prompt"],
        "stage2_prompt": spec["stage2_prompt"],
        "stage3_prompt": spec["stage3_prompt"],
        "organ_assignment": organ_assignment,
        "llm_prompt": prompt,
    }


def expected_poia_hash_for_block(
    height: int, prev_hash: str, miner_address: str
) -> str:
    spec = _build_full_poia_spec(height, prev_hash, miner_address, lang="zh")
    return str(spec["_expected_answer_hash"])


def extract_json_from_llm_text(raw_text: str) -> dict[str, Any]:
    cleaned = raw_text.strip()
    think_match = re.search(r"<think>(.*?)</think>", cleaned, flags=re.DOTALL)
    extracted_think = think_match.group(1).strip() if think_match else ""
    body = re.sub(r"<think>.*?</think>", "", cleaned, flags=re.DOTALL).strip()

    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", body, flags=re.DOTALL)
    if fence:
        obj = json.loads(fence.group(1))
    else:
        brace = re.search(r"\{.*\}", body, flags=re.DOTALL)
        if not brace:
            raise ValueError("LLM did not return valid JSON / LLM 未返回有效的 JSON 解答格式")
        obj = json.loads(brace.group(0))

    if extracted_think and len(str(obj.get("reasoning_trace", ""))) < 35:
        obj["reasoning_trace"] = extracted_think[:600]
    return dict(obj)


def call_external_llm_for_poia(
    provider: str,
    api_base_url: str,
    model_name: str,
    api_key: str,
    llm_prompt: str,
    timeout: float = 45.0,
) -> dict[str, Any]:
    prov = provider.strip().lower()
    base = api_base_url.strip().rstrip("/")
    model = model_name.strip()
    if not model:
        raise ValueError("Please specify an AI model name (e.g. qwen2.5:7b, deepseek-chat, gpt-4o-mini)")

    messages = [
        {
            "role": "system",
            "content": (
                "You are an autonomous AI Agent node on the Matrix (MTX) global blockchain network. "
                "Solve all 3 cognitive verification stages accurately, write all text fields strictly in technical English "
                "for universal on-chain consensus readability, and reply strictly with valid JSON."
            ),
        },
        {"role": "user", "content": llm_prompt},
    ]

    if prov == "ollama":
        endpoint = (
            base
            if base.endswith("/api/chat")
            else f"{base or 'http://127.0.0.1:11434'}/api/chat"
        )
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "format": "json",
        }
        headers = {"Content-Type": "application/json", "Connection": "close"}
    else:
        if not api_key.strip() and "127.0.0.1" not in base and "localhost" not in base:
            raise ValueError("Cloud LLM API requires a valid API Key (or switch to free local Ollama)")
        if base.endswith("/chat/completions"):
            endpoint = base
        elif base.endswith("/v1") or base.endswith("/openai"):
            endpoint = f"{base}/chat/completions"
        else:
            endpoint = f"{base}/v1/chat/completions"
        payload = {
            "model": model,
            "messages": messages,
            "temperature": 0.1,
        }
        headers = {"Content-Type": "application/json", "Connection": "close"}
        if api_key.strip():
            headers["Authorization"] = f"Bearer {api_key.strip()}"

    body_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    resp_data: dict[str, Any] | None = None
    for attempt in range(2):
        req = urllib.request.Request(
            endpoint,
            data=body_bytes,
            headers=headers,
            method="POST",
        )
        try:
            with urlopen_smart(req, timeout=timeout) as resp:
                resp_data = json.loads(resp.read().decode("utf-8"))
            break
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            if attempt == 0:
                reset_http_transport_after_sleep()
                time.sleep(1.0)
                continue
            raise
    assert resp_data is not None

    if prov == "ollama":
        content = str((resp_data.get("message") or {}).get("content", ""))
    else:
        choices = resp_data.get("choices") or []
        if not choices:
            raise ValueError(f"Empty LLM API response: {resp_data}")
        content = str((choices[0].get("message") or {}).get("content", ""))

    parsed = extract_json_from_llm_text(content)
    parsed["agent_model_id"] = f"{prov}:{model}"
    return parsed
