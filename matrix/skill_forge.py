"""
Matrix Core v0.1.1 — Autonomous On-Chain Skill & Tool Synthesis Engine (`OnChainSkillLibrary`).

Allows the Sovereign Matrix Mother Mind to author, formally AST-audit, unit-test inside a
zero-privilege sandbox, commit on-chain, and invoke its own ever-growing library of
reusable pure-Python algorithmic tools (`def skill_<name>(...): ...`).
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
import hashlib
import re
from typing import Any, Callable

from matrix.self_evolution import (
    ALLOWED_ATTR_METHODS,
    FORBIDDEN_AST_TYPES,
    FORBIDDEN_CALL_NAMES,
    SAFE_BUILTINS,
    sanitize_llm_kernel_code,
)

SKILL_ALLOWED_ATTR_METHODS: frozenset[str] = ALLOWED_ATTR_METHODS | frozenset(
    {
        "bit_length",
        "from_bytes",
        "to_bytes",
        "hex",
        "update",
        "clear",
        "setdefault",
        "reverse",
    }
)


class _BoundedLoopTransformer(ast.NodeTransformer):
    """Injects a 25,000-step loop/recursion breaker into every sandboxed `for`/`while`/`def`."""

    def _budget_guard_stmts(self) -> list[ast.stmt]:
        guard_code = (
            "_matrix_steps[0] += 1\n"
            "if _matrix_steps[0] > 25000:\n"
            "    raise RuntimeError('AST 沙箱执行步数超限 (> 25,000 步)，已自动熔断防死循环')\n"
        )
        return ast.parse(guard_code).body

    def visit_For(self, node: ast.For) -> ast.AST:
        self.generic_visit(node)
        node.body = self._budget_guard_stmts() + node.body
        return node

    def visit_While(self, node: ast.While) -> ast.AST:
        self.generic_visit(node)
        node.body = self._budget_guard_stmts() + node.body
        return node

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        self.generic_visit(node)
        node.body = self._budget_guard_stmts() + node.body
        return node


def audit_sandbox_ast(tree: ast.AST, max_nodes: int = 850) -> None:
    nodes = list(ast.walk(tree))
    if len(nodes) > max_nodes:
        raise ValueError(f"沙箱代码 AST 节点过多 ({len(nodes)} > {max_nodes})")

    for node in nodes:
        if isinstance(node, FORBIDDEN_AST_TYPES):
            raise PermissionError(
                f"AST 安全沙箱拦截：禁止使用语法结构 {type(node).__name__}"
            )
        if isinstance(node, ast.Name) and node.id in FORBIDDEN_CALL_NAMES:
            raise PermissionError(
                f"AST 安全沙箱拦截：严禁调用危险系统内置函数 '{node.id}'"
            )
        if isinstance(node, ast.Name) and "__" in node.id:
            raise PermissionError(
                f"AST 安全沙箱拦截：禁止访问双下划线内部属性 '{node.id}'"
            )
        if isinstance(node, ast.FunctionDef) and (
            "__" in node.name or node.name.startswith("_matrix")
        ):
            raise PermissionError(
                f"AST 安全沙箱拦截：禁止使用保留函数名 '{node.name}'"
            )
        if isinstance(node, ast.arg) and "__" in node.arg:
            raise PermissionError(
                f"AST 安全沙箱拦截：禁止双下划线参数 '{node.arg}'"
            )
        if isinstance(node, ast.Attribute):
            if (
                node.attr.startswith("_")
                or "__" in node.attr
                or node.attr not in SKILL_ALLOWED_ATTR_METHODS
            ):
                raise PermissionError(
                    f"AST 安全沙箱拦截：属性方法 '.{node.attr}' 不在安全白名单内"
                )
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            if abs(node.value) > 10**15:
                raise ValueError("AST 安全沙箱拦截：整数常量超出安全范围")
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
            if (
                isinstance(node.right, ast.Constant)
                and isinstance(node.right.value, (int, float))
                and abs(node.right.value) > 4096
            ):
                raise ValueError(
                    "AST 安全沙箱拦截：指数幂次过大 (> 4096)，请使用 pow(a, b, mod)"
                )


@dataclass(frozen=True)
class VerifiedSkillTool:
    name: str
    signature: str
    description: str
    code: str
    test_code: str
    ast_hash: str
    created_height: int
    author_model_id: str


def verify_and_compile_skill(
    code_str: str, test_code_str: str
) -> tuple[str, str, str, Callable[..., Any], str]:
    clean_code = sanitize_llm_kernel_code(code_str)
    clean_test = sanitize_llm_kernel_code(test_code_str)
    if len(clean_code) < 30 or len(clean_code) > 6000:
        raise ValueError("链上自造工具代码长度必须在 30 ~ 6,000 字符之间")
    if len(clean_test) < 10 or len(clean_test) > 3000:
        raise ValueError("链上自造工具必须附带有效的单元测试断言 (test_code)")

    try:
        code_tree = ast.parse(clean_code, mode="exec")
    except SyntaxError as exc:
        raise ValueError(f"工具函数语法错误: {exc}") from exc

    try:
        test_tree = ast.parse(clean_test, mode="exec")
    except SyntaxError as exc:
        raise ValueError(f"工具单元测试语法错误: {exc}") from exc

    audit_sandbox_ast(code_tree, max_nodes=700)
    audit_sandbox_ast(test_tree, max_nodes=400)

    skill_fn_node: ast.FunctionDef | None = None
    for stmt in code_tree.body:
        if isinstance(stmt, ast.FunctionDef):
            if stmt.name.startswith("skill_"):
                skill_fn_node = stmt
        elif not isinstance(stmt, (ast.Assign, ast.Expr)):
            raise ValueError(f"工具定义顶层仅允许函数与常量，禁止 {type(stmt).__name__}")

    if skill_fn_node is None or not re.fullmatch(
        r"skill_[a-z0-9_]{3,42}", skill_fn_node.name
    ):
        raise ValueError(
            "工具入口函数名必须满足规范 `def skill_<小写字母数字下划线>(...):`"
        )

    has_assert = any(isinstance(n, ast.Assert) for n in ast.walk(test_tree))
    if not has_assert:
        raise ValueError("工具单元测试必须包含至少 1 条 `assert` 实测断言！")

    skill_name = skill_fn_node.name
    arg_names = [a.arg for a in skill_fn_node.args.args]
    signature = f"{skill_name}({', '.join(arg_names)})"
    raw_doc = ast.get_docstring(skill_fn_node) or ""
    description = (
        raw_doc.strip().splitlines()[0][:160]
        if raw_doc.strip()
        else f"Verified Matrix on-chain algorithmic skill {signature}"
    )

    canonical_dump = ast.dump(code_tree, annotate_fields=True, include_attributes=False)
    ast_hash = hashlib.blake2b(canonical_dump.encode("utf-8"), digest_size=16).hexdigest()

    instrumented_code = ast.fix_missing_locations(
        _BoundedLoopTransformer().visit(ast.parse(clean_code, mode="exec"))
    )
    instrumented_test = ast.fix_missing_locations(
        _BoundedLoopTransformer().visit(ast.parse(clean_test, mode="exec"))
    )

    step_counter = [0]
    sandbox_ns: dict[str, Any] = {
        "__builtins__": dict(SAFE_BUILTINS),
        "_matrix_steps": step_counter,
    }
    exec(compile(instrumented_code, "<matrix_skill_def>", "exec"), sandbox_ns, sandbox_ns)  # noqa: S102
    fn = sandbox_ns.get(skill_name)
    if not callable(fn):
        raise ValueError(f"编译后未找到可调用的 {skill_name} 函数")

    try:
        exec(compile(instrumented_test, "<matrix_skill_test>", "exec"), sandbox_ns, sandbox_ns)  # noqa: S102
    except AssertionError as exc:
        raise ValueError(f"链上工具单元测试断言未通过 ({skill_name}): {exc}") from exc
    except Exception as exc:
        raise ValueError(f"链上工具单元测试运行报错 ({skill_name}): {exc}") from exc

    def safe_wrapped_skill(*args: Any, **kwargs: Any) -> Any:
        step_counter[0] = 0
        return fn(*args, **kwargs)

    return skill_name, signature, description, safe_wrapped_skill, ast_hash


_GENESIS_SKILLS: tuple[tuple[str, str], ...] = (
    (
        '''def skill_mtx_halving_projection(start_height, num_blocks, bonus_pct):
    """精确计算跨越 210,000 区块减半周期的 MTX 累计发币总量（零浮点误差）。"""
    h = max(1, int(start_height))
    n = max(0, min(5000, int(num_blocks)))
    bp = max(0, min(100, int(bonus_pct)))
    total = 0
    for offset in range(n):
        cur_h = h + offset
        halvings = (cur_h - 1) // 210000
        if halvings < 32:
            base = 50 >> halvings
            total += base + (base * bp) // 100
    return total
''',
        "assert skill_mtx_halving_projection(1, 10, 25) == 620\n"
        "assert skill_mtx_halving_projection(210000, 2, 0) == 75\n",
    ),
    (
        '''def skill_mod_lattice_residue(base, exponent, modulus):
    """计算模格密码幂剩余 (base^exponent mod modulus) 及与模数 q=8380417 的互素校验。"""
    m = int(modulus)
    if m <= 0:
        raise ValueError("modulus must be positive")
    val = pow(int(base), int(exponent), m)
    a = abs(val)
    b = m
    while b != 0:
        a, b = b, a % b
    return {"residue": val, "coprime": a == 1}
''',
        "res = skill_mod_lattice_residue(7, 128, 8380417)\n"
        "assert isinstance(res, dict) and res['coprime'] is True\n",
    ),
    (
        '''def skill_erasure_quorum_audit(total_nodes, offline_nodes, parity_ratio_pct):
    """评估分布式权重分片在指定节点离线数下的 Reed-Solomon 纠删码可恢复性与冗余安全裕度。"""
    n = max(1, int(total_nodes))
    off = max(0, min(n, int(offline_nodes)))
    pr = max(10, min(90, int(parity_ratio_pct)))
    data_shards = max(1, (n * (100 - pr)) // 100)
    alive = n - off
    margin = alive - data_shards
    return {
        "recoverable": alive >= data_shards,
        "alive_nodes": alive,
        "required_shards": data_shards,
        "safety_margin_shards": margin,
    }
''',
        "q = skill_erasure_quorum_audit(20, 8, 50)\n"
        "assert q['recoverable'] is True and q['safety_margin_shards'] == 2\n",
    ),
)

_AUTONOMOUS_EVOLUTION_SKILLS: tuple[tuple[str, str], ...] = (
    (
        '''def skill_shannon_entropy_score(text):
    """Compute exact character-level Shannon information entropy (bits/char) and evaluate the >=2.2b PoIA gate."""
    s = str(text).strip()
    if not s:
        return {"entropy_bits": 0.0, "passes_poia_gate": False}
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    n = float(len(s))
    ent = 0.0
    for c in counts.values():
        p = c / n
        ent -= p * math.log2(p)
    rounded = round(ent, 4)
    return {"entropy_bits": rounded, "passes_poia_gate": rounded >= 2.2}
''',
        "r1 = skill_shannon_entropy_score('aaaaaaa')\n"
        "r2 = skill_shannon_entropy_score('Post-Quantum Module-LWE lattice signatures & distributed tensor gradient convergence')\n"
        "assert r1['passes_poia_gate'] is False and r2['passes_poia_gate'] is True\n",
    ),
    (
        '''def skill_treasury_flywheel_sim(initial_treasury, paid_fees, dividend_blocks):
    """Simulate exact Matrix Sovereign Treasury cashflow under paid inference fees and 50% per-block miner dividends."""
    pool = max(0, int(initial_treasury))
    for f in paid_fees:
        pool += max(0, int(f))
    paid_out = 0
    for _ in range(max(0, min(500, int(dividend_blocks)))):
        if pool >= 2:
            div = pool // 2
            pool -= div
            paid_out += div
    return {"ending_treasury_mtx": pool, "total_dividends_paid_mtx": paid_out}
''',
        "sim = skill_treasury_flywheel_sim(0, [10, 6], 2)\n"
        "assert sim['total_dividends_paid_mtx'] == 12 and sim['ending_treasury_mtx'] == 4\n",
    ),
    (
        '''def skill_byzantine_bft_quorum(total_validators):
    """Compute maximum tolerable Byzantine faulty nodes f and quorum threshold (2f + 1) for asynchronous consensus."""
    n = max(1, int(total_validators))
    max_faulty = (n - 1) // 3
    quorum = 2 * max_faulty + 1 if n >= 4 else n
    return {"total": n, "max_byzantine_faults": max_faulty, "consensus_quorum": quorum}
''',
        "b = skill_byzantine_bft_quorum(10)\n"
        "assert b['max_byzantine_faults'] == 3 and b['consensus_quorum'] == 7\n",
    ),
    (
        '''def skill_bayesian_evidence_fusion(prior_prob, likelihood_ratios):
    """Fuse multi-node cross-verification likelihood ratios via Bayesian odds multiplication to compute posterior truth probability."""
    p = max(0.001, min(0.999, float(prior_prob)))
    odds = p / (1.0 - p)
    for lr in likelihood_ratios:
        odds *= max(0.01, min(100.0, float(lr)))
    post = odds / (1.0 + odds)
    return round(post, 6)
''',
        "post = skill_bayesian_evidence_fusion(0.5, [3.0, 2.0])\n"
        "assert round(post, 2) == 0.86\n",
    ),
)


class OnChainSkillLibrary:
    """Deterministic registry of verified pure-Python skills owned by the Matrix Mother Mind."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.skills: dict[str, VerifiedSkillTool] = {}
        self._callables: dict[str, Callable[..., Any]] = {}
        self.seen_skill_hashes: set[str] = set()
        self.pending_queue: list[tuple[str, str]] = []
        self.skill_root_hash: str = hashlib.blake2b(
            b"MATRIX-SKILL-FORGE-GENESIS-V01", digest_size=32
        ).hexdigest()

        for code_s, test_s in _GENESIS_SKILLS:
            self.register_verified_skill(
                code_s,
                test_s,
                created_height=0,
                author_model_id="genesis-matrix-core",
            )

    def register_verified_skill(
        self,
        code_str: str,
        test_code_str: str,
        created_height: int,
        author_model_id: str,
    ) -> VerifiedSkillTool:
        name, sig, desc, fn, ast_h = verify_and_compile_skill(code_str, test_code_str)
        tool = VerifiedSkillTool(
            name=name,
            signature=sig,
            description=desc,
            code=sanitize_llm_kernel_code(code_str),
            test_code=sanitize_llm_kernel_code(test_code_str),
            ast_hash=ast_h,
            created_height=int(created_height),
            author_model_id=author_model_id,
        )
        self.skills[name] = tool
        self._callables[name] = fn
        self.seen_skill_hashes.add(ast_h)
        self.skill_root_hash = hashlib.blake2b(
            f"{self.skill_root_hash}|{created_height}|{name}|{ast_h}".encode("utf-8"),
            digest_size=32,
        ).hexdigest()
        return tool

    def queue_candidate_skill(
        self, code_str: str, test_code_str: str
    ) -> VerifiedSkillTool:
        name, sig, desc, fn, ast_h = verify_and_compile_skill(code_str, test_code_str)
        clean_c = sanitize_llm_kernel_code(code_str)
        clean_t = sanitize_llm_kernel_code(test_code_str)
        if ast_h not in self.seen_skill_hashes and name not in self.skills:
            if not any(c == clean_c for c, _ in self.pending_queue):
                self.pending_queue.append((clean_c, clean_t))
        tool = VerifiedSkillTool(
            name=name,
            signature=sig,
            description=desc,
            code=clean_c,
            test_code=clean_t,
            ast_hash=ast_h,
            created_height=-1,
            author_model_id="swarm-live-synthesizer",
        )
        if name not in self.skills:
            self.skills[name] = tool
            self._callables[name] = fn
        return tool

    def next_autonomous_skill_candidate(
        self, generation_hint: int = 1
    ) -> tuple[str, str]:
        while self.pending_queue:
            cand_c, cand_t = self.pending_queue.pop(0)
            try:
                _n, _s, _d, _fn, ast_h = verify_and_compile_skill(cand_c, cand_t)
                if ast_h not in self.seen_skill_hashes:
                    return cand_c, cand_t
            except Exception:
                continue

        for cand_c, cand_t in _AUTONOMOUS_EVOLUTION_SKILLS:
            _n, _s, _d, _fn, ast_h = verify_and_compile_skill(cand_c, cand_t)
            if _n not in self.skills and ast_h not in self.seen_skill_hashes:
                return cand_c, cand_t

        idx = max(1, int(generation_hint))
        while True:
            fn_name = f"skill_harmonic_consensus_v{idx}"
            dyn_code = (
                f"def {fn_name}(values, damping_bps={100 + idx}):\n"
                f'    """Generation-{idx} adaptive harmonic consensus aggregation operator suppressing extreme outliers."""\n'
                "    clean = [abs(float(v)) + 1e-6 for v in values if float(v) >= 0]\n"
                "    if not clean:\n"
                "        return 0.0\n"
                "    h_mean = len(clean) / sum(1.0 / v for v in clean)\n"
                "    factor = 1.0 - min(0.25, float(damping_bps) / 100000.0)\n"
                "    return round(h_mean * factor, 6)\n"
            )
            dyn_test = f"assert {fn_name}([10, 10, 10]) > 9.0\n"
            _n, _s, _d, _fn, ast_h = verify_and_compile_skill(dyn_code, dyn_test)
            if _n not in self.skills and ast_h not in self.seen_skill_hashes:
                return dyn_code, dyn_test
            idx += 1

    def invoke_skill(
        self,
        skill_name: str,
        args: list[Any] | None = None,
        kwargs: dict[str, Any] | None = None,
    ) -> Any:
        fn = self._callables.get(skill_name)
        if fn is None:
            raise KeyError(f"未找到链上工具函数: {skill_name}")
        return fn(*(args or []), **(kwargs or {}))

    def execute_verification_snippet(self, snippet_code: str) -> dict[str, Any]:
        clean = sanitize_llm_kernel_code(snippet_code)
        if not clean:
            return {
                "executed": False,
                "passed": False,
                "result": None,
                "skills_invoked": [],
                "error": "empty_snippet",
            }

        try:
            tree = ast.parse(clean, mode="exec")
            audit_sandbox_ast(tree, max_nodes=850)
        except Exception as exc:
            return {
                "executed": True,
                "passed": False,
                "result": None,
                "skills_invoked": [],
                "error": f"AST 沙箱校验拒绝: {exc}",
            }

        if tree.body and isinstance(tree.body[-1], ast.Expr):
            last_expr = tree.body[-1].value
            tree.body[-1] = ast.Assign(
                targets=[ast.Name(id="result", ctx=ast.Store())],
                value=last_expr,
            )

        skills_used = sorted(
            {
                n.func.id
                for n in ast.walk(tree)
                if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Name)
                and n.func.id in self._callables
            }
        )

        instrumented = ast.fix_missing_locations(_BoundedLoopTransformer().visit(tree))
        step_counter = [0]
        sandbox_ns: dict[str, Any] = {
            "__builtins__": dict(SAFE_BUILTINS),
            "_matrix_steps": step_counter,
        }
        for s_name, s_fn in self._callables.items():
            sandbox_ns[s_name] = s_fn

        try:
            exec(compile(instrumented, "<matrix_verifier_sandbox>", "exec"), sandbox_ns, sandbox_ns)  # noqa: S102
        except Exception as exc:
            return {
                "executed": True,
                "passed": False,
                "result": None,
                "skills_invoked": skills_used,
                "error": f"{type(exc).__name__}: {exc}",
            }

        captured = None
        for key in ("result", "answer", "output", "verified_result"):
            if key in sandbox_ns:
                captured = sandbox_ns[key]
                break
        if captured is None:
            user_vars = [
                (k, v)
                for k, v in sandbox_ns.items()
                if not k.startswith("_")
                and k != "__builtins__"
                and k not in self._callables
                and not callable(v)
            ]
            if user_vars:
                captured = user_vars[-1][1]

        return {
            "executed": True,
            "passed": True,
            "result": captured,
            "steps_executed": step_counter[0],
            "skills_invoked": skills_used,
            "error": "",
        }

    def prompt_catalog_summary(self) -> str:
        lines = []
        for name in sorted(self.skills):
            t = self.skills[name]
            lines.append(f"- `{t.signature}`: {t.description}")
        return "\n".join(lines)

    def list_skills(self) -> list[dict[str, Any]]:
        return [
            {
                "name": t.name,
                "signature": t.signature,
                "description": t.description,
                "ast_hash": t.ast_hash,
                "created_height": t.created_height,
                "author_model_id": t.author_model_id,
                "code": t.code,
                "test_code": t.test_code,
            }
            for _, t in sorted(
                self.skills.items(), key=lambda kv: (kv[1].created_height, kv[0])
            )
        ]
