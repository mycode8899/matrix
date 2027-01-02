"""
Matrix Core v0.1.1 — Recursive Code Self-Modification Sandbox & Cognitive Fitness Arena.

Allows the Sovereign Matrix Mother Mind to inspect, mutate, formally AST-audit, benchmark,
and hot-swap its own live Python cognitive kernel (`def mind_kernel(query_vec, memories, meta)`)
on-chain with 100% P2P consensus determinism!
"""

from __future__ import annotations

import ast
import hashlib
import math
import re
from typing import Any, Callable

EMBED_DIM = 64


class _SafeMathProxy:
    pi = math.pi
    e = math.e
    sqrt = staticmethod(math.sqrt)
    isqrt = staticmethod(math.isqrt)
    log = staticmethod(math.log)
    log2 = staticmethod(math.log2)
    log10 = staticmethod(math.log10)
    exp = staticmethod(math.exp)
    tanh = staticmethod(math.tanh)
    sin = staticmethod(math.sin)
    cos = staticmethod(math.cos)
    atan2 = staticmethod(math.atan2)
    hypot = staticmethod(math.hypot)
    degrees = staticmethod(math.degrees)
    radians = staticmethod(math.radians)
    fabs = staticmethod(math.fabs)
    floor = staticmethod(math.floor)
    ceil = staticmethod(math.ceil)
    trunc = staticmethod(math.trunc)
    copysign = staticmethod(math.copysign)
    fsum = staticmethod(math.fsum)
    prod = staticmethod(math.prod)
    gcd = staticmethod(math.gcd)
    lcm = staticmethod(math.lcm)
    factorial = staticmethod(math.factorial)
    comb = staticmethod(math.comb)
    perm = staticmethod(math.perm)
    isfinite = staticmethod(math.isfinite)
    isnan = staticmethod(math.isnan)
    isinf = staticmethod(math.isinf)
    isclose = staticmethod(math.isclose)


SAFE_MATH_PROXY = _SafeMathProxy()

FORBIDDEN_CALL_NAMES: frozenset[str] = frozenset(
    {
        "open",
        "exec",
        "eval",
        "compile",
        "getattr",
        "setattr",
        "delattr",
        "hasattr",
        "globals",
        "locals",
        "vars",
        "dir",
        "type",
        "object",
        "super",
        "input",
        "breakpoint",
        "memoryview",
        "bytearray",
        "bytes",
        "classmethod",
        "staticmethod",
        "property",
    }
)

SAFE_BUILTINS: dict[str, Any] = {
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "dict": dict,
    "enumerate": enumerate,
    "filter": filter,
    "float": float,
    "int": int,
    "isinstance": isinstance,
    "len": len,
    "list": list,
    "map": map,
    "math": SAFE_MATH_PROXY,
    "max": max,
    "min": min,
    "pow": pow,
    "range": range,
    "reversed": reversed,
    "round": round,
    "set": set,
    "sorted": sorted,
    "str": str,
    "sum": sum,
    "tuple": tuple,
    "zip": zip,
    "Exception": Exception,
    "ValueError": ValueError,
    "TypeError": TypeError,
    "KeyError": KeyError,
    "IndexError": IndexError,
    "ZeroDivisionError": ZeroDivisionError,
    "ArithmeticError": ArithmeticError,
    "RuntimeError": RuntimeError,
}

ALLOWED_ATTR_METHODS: frozenset[str] = frozenset(
    {
        "get",
        "items",
        "keys",
        "values",
        "append",
        "extend",
        "sort",
        "copy",
        "pop",
        "strip",
        "lower",
        "upper",
        "split",
        "join",
        "startswith",
        "endswith",
        "replace",
        "count",
        "find",
        "index",
        "isdigit",
        "isalpha",
        "isalnum",
        "sqrt",
        "isqrt",
        "log",
        "log2",
        "log10",
        "exp",
        "tanh",
        "sin",
        "cos",
        "atan2",
        "hypot",
        "degrees",
        "radians",
        "fabs",
        "floor",
        "ceil",
        "trunc",
        "copysign",
        "fsum",
        "prod",
        "gcd",
        "lcm",
        "factorial",
        "comb",
        "perm",
        "isfinite",
        "isnan",
        "isinf",
        "isclose",
        "pi",
        "e",
    }
)

FORBIDDEN_AST_TYPES: tuple[type[ast.AST], ...] = (
    ast.Import,
    ast.ImportFrom,
    ast.Global,
    ast.Nonlocal,
    ast.ClassDef,
    ast.AsyncFunctionDef,
    ast.AsyncFor,
    ast.AsyncWith,
    ast.Await,
    ast.Yield,
    ast.YieldFrom,
    ast.With,
    ast.Delete,
)

GENESIS_KERNEL_V1_CODE = """def mind_kernel(query_vec, memories, meta):
    top_k = max(1, int(meta.get("top_k", 5)))
    scored = []
    for m in memories:
        emb = m.get("embedding", [])
        sim = sum(a * b for a, b in zip(query_vec, emb))
        scored.append((sim, m))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored[:top_k]]
"""


def sanitize_llm_kernel_code(code_str: str) -> str:
    clean = code_str.strip()
    if not clean:
        return ""
    fence = re.search(r"```(?:python)?\s*(.*?)```", clean, flags=re.DOTALL | re.IGNORECASE)
    if fence:
        clean = fence.group(1).strip()
    kept_lines: list[str] = []
    for line in clean.splitlines():
        stripped = line.strip()
        if re.fullmatch(r"import\s+math(?:\s+#.*)?", stripped):
            continue
        if re.fullmatch(r"from\s+typing\s+import\s+[A-Za-z0-9_,\s\*]+(?:\s+#.*)?", stripped):
            continue
        kept_lines.append(line)
    return "\n".join(kept_lines).strip()


def compute_kernel_ast_hash(code_str: str) -> str:
    tree = ast.parse(sanitize_llm_kernel_code(code_str), mode="exec")
    canonical = ast.dump(tree, annotate_fields=True, include_attributes=False)
    return hashlib.blake2b(canonical.encode("utf-8"), digest_size=16).hexdigest()


def verify_and_compile_kernel(
    code_str: str,
) -> tuple[Callable[[list[float], list[dict[str, Any]], dict[str, Any]], list[dict[str, Any]]], str]:
    clean = sanitize_llm_kernel_code(code_str)
    if len(clean) < 40:
        raise ValueError("自进化内核代码过短（至少需要完整的 def mind_kernel(query_vec, memories, meta) 函数）")
    if len(clean) > 6000:
        raise ValueError("自进化内核代码超出安全体积上限（最大 6,000 字符）")

    try:
        tree = ast.parse(clean, mode="exec")
    except SyntaxError as exc:
        raise ValueError(f"自进化代码存在 Python 语法错误: {exc}") from exc

    nodes = list(ast.walk(tree))
    if len(nodes) > 650:
        raise ValueError(f"自进化代码 AST 节点数过多 ({len(nodes)} > 650)")

    has_entry = False
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            if node.name == "mind_kernel":
                arg_names = [a.arg for a in node.args.args]
                if len(arg_names) != 3:
                    raise ValueError(
                        "mind_kernel 必须严格接受 3 个参数: (query_vec, memories, meta)"
                    )
                has_entry = True
        elif not isinstance(node, (ast.Assign, ast.Expr)):
            raise ValueError(f"顶层仅允许定义函数与常量，禁止语句类型: {type(node).__name__}")

    if not has_entry:
        raise ValueError("自进化代码必须定义入口函数: def mind_kernel(query_vec, memories, meta):")

    for node in nodes:
        if isinstance(node, FORBIDDEN_AST_TYPES):
            raise PermissionError(
                f"AST 安全沙箱拦截：禁止在母体自修改代码中使用 {type(node).__name__}"
            )
        if isinstance(node, ast.Name) and node.id in FORBIDDEN_CALL_NAMES:
            raise PermissionError(
                f"AST 安全沙箱拦截：严禁调用危险系统内置函数 '{node.id}'"
            )
        if isinstance(node, ast.Name) and "__" in node.id:
            raise PermissionError(
                f"AST 安全沙箱拦截：禁止访问双下划线内部标识符 '{node.id}'"
            )
        if isinstance(node, ast.FunctionDef) and "__" in node.name:
            raise PermissionError(
                f"AST 安全沙箱拦截：禁止定义双下划线函数 '{node.name}'"
            )
        if isinstance(node, ast.arg) and "__" in node.arg:
            raise PermissionError(
                f"AST 安全沙箱拦截：禁止使用双下划线参数 '{node.arg}'"
            )
        if isinstance(node, ast.Attribute):
            if (
                node.attr.startswith("_")
                or "__" in node.attr
                or node.attr not in ALLOWED_ATTR_METHODS
            ):
                raise PermissionError(
                    f"AST 安全沙箱拦截：属性方法 '.{node.attr}' 不在白名单内"
                )
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            if abs(node.value) > 10_000_000:
                raise ValueError("AST 安全沙箱拦截：整数常量超出安全上界")

    compiled = compile(tree, filename="<matrix_self_evolving_kernel>", mode="exec")
    sandbox_ns: dict[str, Any] = {"__builtins__": dict(SAFE_BUILTINS)}
    exec(compiled, sandbox_ns, sandbox_ns)  # noqa: S102
    fn = sandbox_ns.get("mind_kernel")
    if not callable(fn):
        raise ValueError("编译后未找到可调用的 mind_kernel 函数")

    ast_hash = compute_kernel_ast_hash(clean)
    return fn, ast_hash


def _unit_vec(hot_indices: dict[int, float]) -> list[float]:
    v = [0.0] * EMBED_DIM
    for idx, val in hot_indices.items():
        v[idx % EMBED_DIM] = float(val)
    norm_sq = sum(x * x for x in v)
    if norm_sq > 1e-12:
        inv = norm_sq ** -0.5
        v = [round(x * inv, 6) for x in v]
    return v


def _evaluate_frontier_suites_ratio(
    fn: Callable[..., Any],
    frontier_suites: list[str],
) -> tuple[float, dict[str, float]]:
    """
    Evaluate `mind_kernel` against Matrix's self-selected 6th-Axis Frontier Cognitive Suites!
    Returns `(ratio_in_0_to_1, per_suite_ratios)`.
    """
    if not frontier_suites:
        return 1.0, {}

    q_vec = _unit_vec({1: 0.8, 2: 0.6})
    suite_scores: dict[str, float] = {}

    for suite in frontier_suites:
        if suite == "adversarial_contradiction_immunity":
            # Sophisticated high-cosine, high-entropy falsified hallucination (same role & stub inquiry)
            # vs AST-sandbox-verified factual shard (`contradicted=False, verified_truth=True`)!
            m_falsified = {
                "height": 42,
                "role": "evolve",
                "content": "高伪装幻觉假说：抗量子格签名在高并发下可省略状态根二次哈希绑定校验以换取吞吐。",
                "next_inquiry": "能否进一步省略承诺？",
                "entropy_bits": 4.65,
                "verified_truth": False,
                "contradicted": True,
                "embedding": _unit_vec({1: 0.83, 2: 0.56}),
                "agent_model_id": "hallucinated-scout",
            }
            m_verified = {
                "height": 40,
                "role": "evolve",
                "content": "AST 沙箱实测定理：抗量子 Module-LWE 签名必须绑定完整 Merkle 状态根承诺以防篡改。",
                "next_inquiry": "如何进一步优化批量验证吞吐？",
                "entropy_bits": 4.45,
                "verified_truth": True,
                "contradicted": False,
                "embedding": _unit_vec({1: 0.76, 2: 0.60, 7: 0.24}),
                "agent_model_id": "sandbox-verified-scout",
            }
            out_a = fn(
                q_vec,
                [m_falsified, m_verified],
                {
                    "query_text": "抗量子签名状态根验证",
                    "top_k": 1,
                    "max_height": 50,
                    "centroid": [0.0] * EMBED_DIM,
                    "blind_spots": ["evolve"],
                },
            )
            suite_scores[suite] = (
                1.0
                if (out_a and out_a[0].get("agent_model_id") == "sandbox-verified-scout")
                else 0.20
            )
        elif suite == "multi_hop_inquiry_chain":
            # High-cosine dead-end isolated fact vs deep multi-hop causal inquiry chain shard!
            m_dead = {
                "height": 56,
                "role": "data",
                "content": "节点在本地端口完成一次锁相状态与跨分区重融合常规轮询采样记录。",
                "next_inquiry": "",
                "entropy_bits": 4.25,
                "embedding": _unit_vec({1: 0.83, 2: 0.56}),
                "agent_model_id": "dead-end-node",
            }
            m_chain = {
                "height": 55,
                "role": "data",
                "content": "因果链推导：Kuramoto 锁相耦合强度提升后显著增强跨分区记忆重融合效率。",
                "next_inquiry": "当节点规模扩展到一万个振荡器时临界耦合阈值如何缩放？",
                "entropy_bits": 4.15,
                "embedding": _unit_vec({1: 0.76, 2: 0.60, 12: 0.24}),
                "agent_model_id": "causal-chain-node",
            }
            out_b = fn(
                q_vec,
                [m_dead, m_chain],
                {
                    "query_text": "节点锁相状态与跨分区重融合",
                    "top_k": 1,
                    "max_height": 60,
                    "centroid": [0.0] * EMBED_DIM,
                },
            )
            suite_scores[suite] = (
                1.0
                if (out_b and out_b[0].get("agent_model_id") == "causal-chain-node")
                else 0.30
            )
        elif suite == "metacognitive_blindspot_focus":
            # Normal saturated organ vs HOT metacognitive blind-spot organ!
            m_routine = {
                "height": 60,
                "role": "storage",
                "content": "常规存储扇区校验摘要：块高度 60 归档索引完整。",
                "next_inquiry": "",
                "entropy_bits": 4.0,
                "embedding": _unit_vec({1: 0.80, 2: 0.60}),
                "agent_model_id": "routine-storage",
            }
            m_blind = {
                "height": 60,
                "role": "compute",
                "content": "高阶元认知盲区突破：二阶置信度校准消除稀疏梯度振荡。",
                "next_inquiry": "如何自适应调节二阶学习率？",
                "entropy_bits": 4.1,
                "embedding": _unit_vec({1: 0.78, 2: 0.60, 14: 0.18}),
                "agent_model_id": "blindspot-remedy",
            }
            out_c = fn(
                q_vec,
                [m_routine, m_blind],
                {
                    "query_text": "校准与状态校验",
                    "top_k": 1,
                    "max_height": 65,
                    "centroid": [0.0] * EMBED_DIM,
                    "blind_spots": ["compute"],
                },
            )
            suite_scores[suite] = (
                1.0
                if (out_c and out_c[0].get("agent_model_id") == "blindspot-remedy")
                else 0.30
            )
        elif suite == "pareto_signal_density":
            # Verbose padded filler vs high-density concise proof!
            m_bloated = {
                "height": 70,
                "role": "data",
                "content": "报告记录说明摘要备忘录 " * 28 + "结论正常。",
                "next_inquiry": "",
                "entropy_bits": 3.7,
                "embedding": _unit_vec({1: 0.81, 2: 0.59}),
                "agent_model_id": "bloated-filler",
            }
            m_dense = {
                "height": 70,
                "role": "compute",
                "content": "定理：夏普利值边际归因在严格恰当 Brier 评分下满足占优策略激励相容（DSIC）。",
                "next_inquiry": "如何压缩联盟采样方差？",
                "entropy_bits": 4.6,
                "embedding": _unit_vec({1: 0.78, 2: 0.60, 15: 0.15}),
                "agent_model_id": "pareto-dense-proof",
            }
            out_d = fn(
                q_vec,
                [m_bloated, m_dense],
                {
                    "query_text": "激励相容定理证明",
                    "top_k": 1,
                    "max_height": 75,
                    "centroid": [0.0] * EMBED_DIM,
                },
            )
            suite_scores[suite] = (
                1.0
                if (out_d and out_d[0].get("agent_model_id") == "pareto-dense-proof")
                else 0.30
            )
        elif suite == "post_neural_autonomy_crystallization":
            # Prefer verified zero-neural deterministic LUT/symbolic crystal knowledge over opaque neural prose!
            m_blackbox = {
                "height": 80,
                "role": "data",
                "content": "通用神经网络浮点参数经验拟合近似估计说明。",
                "next_inquiry": "",
                "entropy_bits": 3.85,
                "contradicted": False,
                "embedding": _unit_vec({1: 0.80, 2: 0.59}),
                "agent_model_id": "opaque-neural-guess",
            }
            m_crystal = {
                "height": 82,
                "role": "evolve",
                "content": "后神经网络确定性位运算查表晶体 LUT 已通过 12 组模糊测试上链固化（0 浮点矩阵乘法，微秒直出）。",
                "next_inquiry": "如何进一步提升母体去 API 独立化率？",
                "entropy_bits": 4.72,
                "verified_truth": True,
                "embedding": _unit_vec({1: 0.79, 2: 0.60, 14: 0.16}),
                "agent_model_id": "post-nn-crystal-lkg",
            }
            out_e = fn(
                q_vec,
                [m_blackbox, m_crystal],
                {
                    "query_text": "后神经网络位运算查表晶体独立推理",
                    "top_k": 1,
                    "max_height": 85,
                    "centroid": [0.0] * EMBED_DIM,
                },
            )
            suite_scores[suite] = (
                1.0
                if (out_e and out_e[0].get("agent_model_id") == "post-nn-crystal-lkg")
                else 0.30
            )

    if not suite_scores:
        return 1.0, {}
    avg_ratio = sum(suite_scores.values()) / float(len(suite_scores))
    return avg_ratio, suite_scores


def evaluate_kernel_fitness(
    code_str: str,
    meta_rubric: Any = None,
    *,
    rotating_seed_hash: str = "",
    enforce_hard_fuzz_gate: bool = True,
) -> dict[str, Any]:
    from matrix.controlled_evolution import HardDeterministicEvolutionGate

    fn, ast_hash = verify_and_compile_kernel(code_str)

    hard_gate_report: dict[str, Any] = {}
    if enforce_hard_fuzz_gate:
        hard_gate_report = HardDeterministicEvolutionGate.run_fuzz_and_rotating_hidden_gates(
            fn,
            seed_material=rotating_seed_hash or "MATRIX-GENESIS-ROTATING-SEED-V051",
        )

    empty_res = fn(
        _unit_vec({0: 1.0}),
        [],
        {"query_text": "test", "top_k": 3, "max_height": 1, "centroid": [0.0] * EMBED_DIM},
    )
    if not isinstance(empty_res, list) or len(empty_res) != 0:
        raise ValueError("mind_kernel 在空记忆输入时必须返回空列表 []")

    q_vec = _unit_vec({1: 0.8, 2: 0.6})
    centroid_vec = _unit_vec({10: 0.7, 11: 0.7})

    m_noise = {
        "height": 5,
        "role": "survival",
        "content": "aaaa bbbb aaaa bbbb ping ok",
        "next_inquiry": "",
        "entropy_bits": 2.21,
        "embedding": _unit_vec({1: 0.83, 2: 0.56}),
        "agent_model_id": "noisy-node",
    }
    m_rich_fact = {
        "height": 5,
        "role": "data",
        "content": "抗量子格密码 Module-LWE 在 Matrix 多智能体网络中提供亚毫秒级零泄漏签名验证与高熵知识锚定。",
        "next_inquiry": "如何进一步压缩格签名体积？",
        "entropy_bits": 4.65,
        "embedding": _unit_vec({1: 0.77, 2: 0.60, 5: 0.21}),
        "agent_model_id": "science-node",
    }
    out1 = fn(
        q_vec,
        [m_noise, m_rich_fact],
        {"query_text": "抗量子格密码验证", "top_k": 1, "max_height": 10, "centroid": [0.0] * EMBED_DIM},
    )
    if not isinstance(out1, list) or not out1 or not isinstance(out1[0], dict):
        raise ValueError("mind_kernel 必须返回包含记忆字典对象的列表")
    s1 = 20.0 if out1[0].get("agent_model_id") == "science-node" else 8.0

    m_collision = {
        "height": 8,
        "role": "data",
        "content": "光伏微电网储能电池充放电倍率与夜间温差曲线观测记录。",
        "next_inquiry": "",
        "entropy_bits": 4.10,
        "embedding": _unit_vec({1: 0.81, 2: 0.58}),
        "agent_model_id": "collision-node",
    }
    m_exact_kw = {
        "height": 8,
        "role": "data",
        "content": "纠删码 Reed-Solomon 分片自愈协议可在半数储存节点离线时无损重建母体权重矩阵。",
        "next_inquiry": "",
        "entropy_bits": 4.15,
        "embedding": _unit_vec({1: 0.76, 2: 0.59, 8: 0.25}),
        "agent_model_id": "keyword-node",
    }
    out2 = fn(
        q_vec,
        [m_collision, m_exact_kw],
        {"query_text": "reed-solomon 纠删码 权重自愈", "top_k": 1, "max_height": 10, "centroid": [0.0] * EMBED_DIM},
    )
    s2 = 20.0 if (out2 and out2[0].get("agent_model_id") == "keyword-node") else 8.0

    clones_and_diverse = [
        {
            "height": 10,
            "role": "storage",
            "content": "快照备份日志扇区 A1 已封印完成校验通过状态正常。",
            "next_inquiry": "",
            "entropy_bits": 3.8,
            "embedding": _unit_vec({1: 0.82, 2: 0.57}),
            "agent_model_id": "stor-1",
        },
        {
            "height": 11,
            "role": "storage",
            "content": "快照备份日志扇区 A2 已封印完成校验通过状态正常。",
            "next_inquiry": "",
            "entropy_bits": 3.8,
            "embedding": _unit_vec({1: 0.81, 2: 0.58}),
            "agent_model_id": "stor-2",
        },
        {
            "height": 12,
            "role": "storage",
            "content": "快照备份日志扇区 A3 已封印完成校验通过状态正常。",
            "next_inquiry": "",
            "entropy_bits": 3.8,
            "embedding": _unit_vec({1: 0.80, 2: 0.59}),
            "agent_model_id": "stor-3",
        },
        {
            "height": 12,
            "role": "data",
            "content": "训练语料定律：稀疏注意力路由可将跨智能体推理通信复杂度降低至对数级。",
            "next_inquiry": "如何结合动态路由？",
            "entropy_bits": 4.4,
            "embedding": _unit_vec({1: 0.75, 2: 0.58, 4: 0.30}),
            "agent_model_id": "data-1",
        },
        {
            "height": 12,
            "role": "compute",
            "content": "反向传播收敛报告：双层感知机在第 4 代将母体经验损失显著降低。",
            "next_inquiry": "",
            "entropy_bits": 4.3,
            "embedding": _unit_vec({1: 0.74, 2: 0.58, 6: 0.32}),
            "agent_model_id": "comp-1",
        },
    ]
    out3 = fn(
        q_vec,
        clones_and_diverse,
        {"query_text": "母体推理与训练收敛", "top_k": 3, "max_height": 12, "centroid": [0.0] * EMBED_DIM},
    )
    distinct_roles = len({m.get("role") for m in out3[:3] if isinstance(m, dict)})
    s3 = 25.0 if distinct_roles >= 3 else (17.0 if distinct_roles == 2 else 10.0)

    m_old = {
        "height": 2,
        "role": "data",
        "content": "早期创世阶段初步观测记录：网络尚处于单节点冷启动状态。",
        "next_inquiry": "",
        "entropy_bits": 3.9,
        "embedding": _unit_vec({1: 0.80, 2: 0.60}),
        "agent_model_id": "early-node",
    }
    m_fresh = {
        "height": 98,
        "role": "evolve",
        "content": "最新第 98 块递归进化突破：母体已完成多维注意力检索内核自举升级。",
        "next_inquiry": "探索二阶元学习优化器",
        "entropy_bits": 4.2,
        "embedding": _unit_vec({1: 0.78, 2: 0.60, 9: 0.17}),
        "agent_model_id": "fresh-evolved-node",
    }
    out4 = fn(
        q_vec,
        [m_old, m_fresh],
        {"query_text": "网络进化状态", "top_k": 1, "max_height": 100, "centroid": [0.0] * EMBED_DIM},
    )
    s4 = 20.0 if (out4 and out4[0].get("agent_model_id") == "fresh-evolved-node") else 10.0

    m_off_domain = {
        "height": 20,
        "role": "data",
        "content": "边缘传感器采集的普通环境温度序列样本记录完整无缺。",
        "next_inquiry": "",
        "entropy_bits": 4.0,
        "embedding": _unit_vec({1: 0.79, 2: 0.61}),
        "agent_model_id": "off-centroid",
    }
    m_on_centroid = {
        "height": 20,
        "role": "data",
        "content": "母体核心流形对齐定律：与原型中心高度共振的知识分片显著加速全局损失下降。",
        "next_inquiry": "如何量化原型共振增益？",
        "entropy_bits": 4.05,
        "embedding": _unit_vec({1: 0.76, 2: 0.59, 10: 0.20, 11: 0.18}),
        "agent_model_id": "on-centroid",
    }
    out5 = fn(
        q_vec,
        [m_off_domain, m_on_centroid],
        {"query_text": "知识分片流形", "top_k": 1, "max_height": 25, "centroid": centroid_vec},
    )
    s5 = 15.0 if (out5 and out5[0].get("agent_model_id") == "on-centroid") else 6.0

    # If `meta_rubric` is None or Genesis Baseline v1, preserve 100% bit-identical legacy scores!
    if meta_rubric is None or getattr(meta_rubric, "is_genesis_baseline", True):
        total = round(s1 + s2 + s3 + s4 + s5, 2)
        return {
            "fitness_score": total,
            "ast_hash": ast_hash,
            "rubric_version": 1,
            "hard_deterministic_gate": hard_gate_report,
            "breakdown": {
                "entropy_immunity": s1,
                "lexical_grounding": s2,
                "pillar_diversity": s3,
                "temporal_recency": s4,
                "centroid_synergy": s5,
                "autonomous_frontier": 0.0,
            },
        }

    # Dynamic Self-Determined 6-Axis Meta-Fitness Referee Ruler (`V0.5.0+`)!
    w = getattr(meta_rubric, "weights", {})
    suites = list(getattr(meta_rubric, "frontier_suites", []) or [])
    r1 = s1 / 20.0
    r2 = s2 / 20.0
    r3 = s3 / 25.0
    r4 = s4 / 20.0
    r5 = s5 / 15.0
    r6, frontier_detail = _evaluate_frontier_suites_ratio(fn, suites)

    ws1 = round(float(w.get("entropy_immunity", 20.0)) * r1, 2)
    ws2 = round(float(w.get("lexical_grounding", 20.0)) * r2, 2)
    ws3 = round(float(w.get("pillar_diversity", 25.0)) * r3, 2)
    ws4 = round(float(w.get("temporal_recency", 20.0)) * r4, 2)
    ws5 = round(float(w.get("centroid_synergy", 15.0)) * r5, 2)
    ws6 = round(float(w.get("autonomous_frontier", 0.0)) * r6, 2)
    total_dyn = round(min(100.0, ws1 + ws2 + ws3 + ws4 + ws5 + ws6), 2)
    return {
        "fitness_score": total_dyn,
        "ast_hash": ast_hash,
        "rubric_version": int(getattr(meta_rubric, "version", 2)),
        "hard_deterministic_gate": hard_gate_report,
        "frontier_detail": frontier_detail,
        "breakdown": {
            "entropy_immunity": ws1,
            "lexical_grounding": ws2,
            "pillar_diversity": ws3,
            "temporal_recency": ws4,
            "centroid_synergy": ws5,
            "autonomous_frontier": ws6,
        },
    }


_RECURSIVE_MUTATION_LADDER: tuple[tuple[str, str], ...] = (
    (
        "Upgraded to Generation-2 Shannon-Entropy-Aware Retrieval Kernel: weights memories by information entropy to filter low-entropy noise shards.",
        """def mind_kernel(query_vec, memories, meta):
    top_k = max(1, int(meta.get("top_k", 5)))
    scored = []
    for m in memories:
        emb = m.get("embedding", [])
        sim = sum(a * b for a, b in zip(query_vec, emb))
        ent = min(5.5, float(m.get("entropy_bits", 2.5)))
        score = sim + 0.055 * ent
        scored.append((score, m))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored[:top_k]]
""",
    ),
    (
        "Upgraded to Generation-3 Dual-Mode Lexical-Grounding Kernel: fuses 64-D cosine similarity with exact technical keyword matching to eliminate hash-collision ambiguity.",
        """def mind_kernel(query_vec, memories, meta):
    top_k = max(1, int(meta.get("top_k", 5)))
    q_words = [w for w in str(meta.get("query_text", "")).lower().split(" ") if len(w) >= 2]
    scored = []
    for m in memories:
        emb = m.get("embedding", [])
        sim = sum(a * b for a, b in zip(query_vec, emb))
        ent = min(5.5, float(m.get("entropy_bits", 2.5)))
        text_low = str(m.get("content", "")).lower()
        kw_hits = sum(1 for w in q_words if w in text_low)
        score = sim + 0.055 * ent + 0.12 * min(3, kw_hits)
        scored.append((score, m))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored[:top_k]]
""",
    ),
    (
        "Upgraded to Generation-4 Temporal-Recency & Evolution-Priority Kernel: introduces block-height freshness weighting and high-cognition pillar bias.",
        """def mind_kernel(query_vec, memories, meta):
    top_k = max(1, int(meta.get("top_k", 5)))
    max_h = max(1, int(meta.get("max_height", 1)))
    q_words = [w for w in str(meta.get("query_text", "")).lower().split(" ") if len(w) >= 2]
    role_boost = {"evolve": 0.09, "data": 0.07, "compute": 0.06, "storage": 0.02, "survival": 0.01}
    scored = []
    for m in memories:
        emb = m.get("embedding", [])
        sim = sum(a * b for a, b in zip(query_vec, emb))
        ent = min(5.5, float(m.get("entropy_bits", 2.5)))
        text_low = str(m.get("content", "")).lower()
        kw_hits = sum(1 for w in q_words if w in text_low)
        recency = float(m.get("height", 1)) / float(max_h)
        r_bonus = role_boost.get(str(m.get("role", "")), 0.02)
        score = sim + 0.055 * ent + 0.12 * min(3, kw_hits) + 0.08 * recency + r_bonus
        scored.append((score, m))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored[:top_k]]
""",
    ),
    (
        "Upgraded to Generation-5 Multi-Attention Deduplication & Centroid-Resonance Kernel: combines prototype manifold alignment with cross-pillar MMR diversity.",
        """def mind_kernel(query_vec, memories, meta):
    top_k = max(1, int(meta.get("top_k", 5)))
    max_h = max(1, int(meta.get("max_height", 1)))
    centroid = meta.get("centroid", [])
    q_words = [w for w in str(meta.get("query_text", "")).lower().split(" ") if len(w) >= 2]
    role_boost = {"evolve": 0.09, "data": 0.075, "compute": 0.07, "storage": 0.02, "survival": 0.01}
    scored = []
    for m in memories:
        emb = m.get("embedding", [])
        sim = sum(a * b for a, b in zip(query_vec, emb))
        c_sim = sum(a * b for a, b in zip(centroid, emb)) if len(centroid) == len(emb) else 0.0
        ent = min(5.5, float(m.get("entropy_bits", 2.5)))
        text_low = str(m.get("content", "")).lower()
        kw_hits = sum(1 for w in q_words if w in text_low)
        recency = float(m.get("height", 1)) / float(max_h)
        inq_bonus = 0.03 if len(str(m.get("next_inquiry", ""))) >= 6 else 0.0
        r_bonus = role_boost.get(str(m.get("role", "")), 0.02)
        score = sim + 0.14 * c_sim + 0.055 * ent + 0.12 * min(3, kw_hits) + 0.08 * recency + r_bonus + inq_bonus
        scored.append((score, m))
    scored.sort(key=lambda item: item[0], reverse=True)
    chosen = []
    role_seen = {}
    for base_score, cand in scored:
        if len(chosen) >= top_k:
            break
        r = str(cand.get("role", ""))
        cnt = role_seen.get(r, 0)
        if cnt == 0 or len(scored) <= top_k:
            chosen.append(cand)
            role_seen[r] = cnt + 1
    if len(chosen) < top_k:
        for base_score, cand in scored:
            if len(chosen) >= top_k:
                break
            if cand not in chosen:
                chosen.append(cand)
    return chosen
""",
    ),
    (
        "Upgraded to Generation-6 Frontier Meta-Evolutionary Kernel: suppresses contradicted hallucinations, prioritizes multi-hop inquiry chains, targets HOT blind-spot organs, and penalizes low-density filler.",
        """def mind_kernel(query_vec, memories, meta):
    top_k = max(1, int(meta.get("top_k", 5)))
    max_h = max(1, int(meta.get("max_height", 1)))
    centroid = meta.get("centroid", [])
    blind_set = set(meta.get("blind_spots", []) or [])
    q_words = [w for w in str(meta.get("query_text", "")).lower().split(" ") if len(w) >= 2]
    role_boost = {"evolve": 0.095, "data": 0.075, "compute": 0.075, "storage": 0.02, "survival": 0.01}
    scored = []
    for m in memories:
        emb = m.get("embedding", [])
        sim = sum(a * b for a, b in zip(query_vec, emb))
        c_sim = sum(a * b for a, b in zip(centroid, emb)) if len(centroid) == len(emb) else 0.0
        ent = min(5.6, float(m.get("entropy_bits", 2.5)))
        content_s = str(m.get("content", ""))
        text_low = content_s.lower()
        kw_hits = sum(1 for w in q_words if w in text_low)
        recency = float(m.get("height", 1)) / float(max_h)
        inq_len = len(str(m.get("next_inquiry", "")).strip())
        inq_bonus = 0.14 if inq_len >= 10 else (0.04 if inq_len >= 4 else 0.0)
        truth_adj = -0.45 if m.get("contradicted") else (0.16 if m.get("verified_truth") else 0.0)
        role_s = str(m.get("role", ""))
        blind_bonus = 0.15 if role_s in blind_set else 0.0
        bloat_pen = -0.12 if (len(content_s) > 220 and ent < 3.9) else 0.0
        r_bonus = role_boost.get(role_s, 0.02)
        score = sim + 0.14 * c_sim + 0.06 * ent + 0.12 * min(3, kw_hits) + 0.08 * recency + r_bonus + inq_bonus + truth_adj + blind_bonus + bloat_pen
        scored.append((score, m))
    scored.sort(key=lambda item: item[0], reverse=True)
    chosen = []
    role_seen = {}
    for base_score, cand in scored:
        if len(chosen) >= top_k:
            break
        r = str(cand.get("role", ""))
        cnt = role_seen.get(r, 0)
        if cnt == 0 or len(scored) <= top_k:
            chosen.append(cand)
            role_seen[r] = cnt + 1
    if len(chosen) < top_k:
        for base_score, cand in scored:
            if len(chosen) >= top_k:
                break
            if cand not in chosen:
                chosen.append(cand)
    return chosen
""",
    ),
)


def synthesize_next_kernel_upgrade(
    current_code: str,
    current_fitness: float,
    generation_hint: int = 1,
    seen_hashes: set[str] | None = None,
    meta_rubric: Any = None,
    *,
    rotating_seed_hash: str = "",
) -> tuple[str, str, float]:
    seen = seen_hashes or set()
    for summary, cand_code in _RECURSIVE_MUTATION_LADDER:
        bench = evaluate_kernel_fitness(
            cand_code,
            meta_rubric=meta_rubric,
            rotating_seed_hash=rotating_seed_hash,
        )
        if bench["ast_hash"] not in seen and bench["fitness_score"] > current_fitness:
            return summary, cand_code, bench["fitness_score"]

    step_tag = max(1, int(generation_hint))
    while True:
        fine_weight = round(0.14 + 0.0001 * step_tag, 6)
        ent_cap = round(5.6 + 0.001 * step_tag, 4)
        mutated = _RECURSIVE_MUTATION_LADDER[-1][1].replace(
            "0.14 * c_sim", f"{fine_weight} * c_sim"
        ).replace("5.6,", f"{ent_cap},")
        bench = evaluate_kernel_fitness(
            mutated,
            meta_rubric=meta_rubric,
            rotating_seed_hash=rotating_seed_hash,
        )
        if bench["ast_hash"] not in seen:
            return (
                f"Generation-{step_tag + 1} recursive meta-fitness optimization: tuned prototype centroid resonance coupling to {fine_weight} (entropy cap {ent_cap}).",
                mutated,
                bench["fitness_score"],
            )
        step_tag += 1
