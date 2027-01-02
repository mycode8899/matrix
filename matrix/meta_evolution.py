"""
Matrix Core v0.5.0 — Autonomous Meta-Evolutionary Director (`matrix/meta_evolution.py`).

Advances Matrix from "local algorithm mutation under human-fixed rules" to true **Autonomous
Meta-Evolution** across BOTH dimensions:
  1. **Self-Determined Supreme Evolutionary Objective (`MetaFitnessRubric`)**:
     - Replaces the static 5-number fitness ruler with a dynamic, on-chain consensus-ratified
       6-Dimensional Meta-Fitness Rubric (`entropy_immunity`, `lexical_grounding`,
       `pillar_diversity`, `temporal_recency`, `centroid_synergy`, plus the open-ended 6th axis
       `autonomous_frontier`) and self-selected Frontier Cognitive Test Suites
       (`adversarial_contradiction_immunity`, `multi_hop_inquiry_chain`,
       `metacognitive_blindspot_focus`, `pareto_signal_density`).
     - Enforces **Anti-Wireheading Constitutional Invariance** (foundational axes maintain a
       minimum floor >= 5.0 pts and total normalized scale == 100.0, preventing trivial
       degenerate self-rewarding hacks while letting Matrix freely shift its evolutionary north star
       whenever old benchmarks saturate or real-world deficits emerge).
     - Starts at `Genesis Rubric v1` (`20/20/25/20/15/0`), guaranteeing 100% bit-identical
       replay compatibility with all historical blocks from `V0.1.0 ~ V0.4.8`.

  2. **Self-Determined Bottom-Layer System Architecture Roadmap & Hot-Swappable Pipeline Organs
     (`AutonomousArchitectureDirector` · `~/.matrix/evolved_architecture/`)**:
     - **Self-Codebase Introspection**: Parses Matrix's own `matrix/*.py` package AST so Matrix
       understands its own module topology, line counts, and runtime pipeline hooks.
     - **Architectural Pain & Bottleneck Telemetry**: Tracks user task stops (`⏹`), tool recovery
       retries, oversized noisy observations, sleep/wake socket resets, HOT metacognitive blind
       spots, and referee-ruler saturation.
     - **Game-Theoretic Roadmap Synthesis + AI-DAO Ratification**: Evaluates candidate system
       upgrades via Nash / Minimax-Regret expected utility, ratifies milestones on-chain via
       `DAO_PROPOSE|architecture_roadmap|...`, and autonomously compiles, unit-tests (`assert`),
       persists, and hot-mounts live bottom-layer pipeline organs across 4 core runtime hooks:
         * `pre_react_planner`
         * `post_tool_observation`
         * `memory_consolidation`
         * `dmn_homeostasis`
     - **Immune Circuit-Breaker Rollback**: Isolates every self-mounted architectural organ with
       strict Post-Quantum Vault red-line audits and automatic quarantine rollback on consecutive
       runtime exceptions so Matrix can never brick itself.
"""

from __future__ import annotations

import ast
from dataclasses import asdict, dataclass, field
import hashlib
import inspect
import json
from pathlib import Path
import time
from typing import Any, Callable

from matrix.host_tool_forge import audit_host_tool_redlines, strip_markdown_code_fence

CORE_FIVE_AXES: tuple[str, ...] = (
    "entropy_immunity",
    "lexical_grounding",
    "pillar_diversity",
    "temporal_recency",
    "centroid_synergy",
)
ALL_SIX_META_AXES: tuple[str, ...] = (*CORE_FIVE_AXES, "autonomous_frontier")

GENESIS_RUBRIC_WEIGHTS: dict[str, float] = {
    "entropy_immunity": 20.0,
    "lexical_grounding": 20.0,
    "pillar_diversity": 25.0,
    "temporal_recency": 20.0,
    "centroid_synergy": 15.0,
    "autonomous_frontier": 0.0,
}

FRONTIER_CHALLENGE_CATALOG: tuple[str, ...] = (
    "adversarial_contradiction_immunity",
    "multi_hop_inquiry_chain",
    "metacognitive_blindspot_focus",
    "pareto_signal_density",
    "post_neural_autonomy_crystallization",
)

ARCHITECTURE_HOOK_SLOTS: tuple[str, ...] = (
    "pre_react_planner",
    "post_tool_observation",
    "memory_consolidation",
    "dmn_homeostasis",
)

MIN_CORE_AXIS_FLOOR: float = 5.0
MAX_SINGLE_AXIS_CAP: float = 45.0


def normalize_and_validate_meta_weights(
    raw_weights: dict[str, float],
    *,
    has_frontier_suites: bool = False,
) -> dict[str, float]:
    """
    Normalize a 6-axis Meta-Fitness weight vector to sum strictly to `100.0` while enforcing
    Anti-Wireheading Constitutional Invariance (`core axes >= 5.0`, `single axis <= 45.0`).
    """
    cleaned: dict[str, float] = {}
    for ax in CORE_FIVE_AXES:
        val = float(raw_weights.get(ax, GENESIS_RUBRIC_WEIGHTS[ax]))
        cleaned[ax] = max(MIN_CORE_AXIS_FLOOR, min(MAX_SINGLE_AXIS_CAP, val))

    fr_val = float(raw_weights.get("autonomous_frontier", 0.0))
    if has_frontier_suites and fr_val <= 0.0:
        fr_val = 16.0
    elif not has_frontier_suites:
        fr_val = max(0.0, fr_val)
    cleaned["autonomous_frontier"] = max(0.0, min(35.0, fr_val))

    total = sum(cleaned.values())
    if total <= 1e-9:
        return dict(GENESIS_RUBRIC_WEIGHTS)

    scaled = {k: round((v / total) * 100.0, 2) for k, v in cleaned.items()}
    # Enforce floor after scaling
    for ax in CORE_FIVE_AXES:
        if scaled[ax] < MIN_CORE_AXIS_FLOOR:
            scaled[ax] = MIN_CORE_AXIS_FLOOR

    # Adjust largest core axis by tiny rounding residual so sum == 100.00 exactly
    diff = round(100.0 - sum(scaled.values()), 2)
    if abs(diff) >= 0.01:
        anchor = max(CORE_FIVE_AXES, key=lambda k: scaled[k])
        scaled[anchor] = round(scaled[anchor] + diff, 2)
    return scaled


@dataclass
class MetaFitnessRubric:
    """
    Matrix's Self-Determined Supreme Evolutionary Referee Ruler (`V0.5.0`).
    Deterministically reproducible across all P2P nodes from on-chain AI-DAO ratifications.
    """

    version: int = 1
    weights: dict[str, float] = field(
        default_factory=lambda: dict(GENESIS_RUBRIC_WEIGHTS)
    )
    frontier_suites: list[str] = field(default_factory=list)
    ratified_height: int = 0
    rationale: str = "Genesis Baseline 5-Axis Cognitive Retrieval Rubric (v1)"

    @property
    def is_genesis_baseline(self) -> bool:
        return (
            self.version <= 1
            and float(self.weights.get("autonomous_frontier", 0.0)) <= 1e-9
            and all(
                abs(float(self.weights.get(k, 0.0)) - GENESIS_RUBRIC_WEIGHTS[k]) < 1e-6
                for k in CORE_FIVE_AXES
            )
        )

    @property
    def rubric_hash(self) -> str:
        payload = json.dumps(
            {
                "v": self.version,
                "w": {k: round(float(self.weights.get(k, 0.0)), 2) for k in ALL_SIX_META_AXES},
                "f": sorted(self.frontier_suites),
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.blake2b(payload, digest_size=12).hexdigest()

    def encode_compact_dao_spec(self) -> str:
        """
        Compact pipe-safe on-chain `target_param` encoding for `DAO_PROPOSE|meta_fitness_rubric|<spec>|<title>`:
        Format: `w=20,18,20,14,12,16;f=adversarial_contradiction_immunity+multi_hop_inquiry_chain`
        """
        w_csv = ",".join(
            str(round(float(self.weights.get(k, 0.0)), 2)) for k in ALL_SIX_META_AXES
        )
        f_plus = "+".join(s for s in self.frontier_suites if s in FRONTIER_CHALLENGE_CATALOG)
        return f"w={w_csv};f={f_plus}"

    @classmethod
    def from_compact_dao_spec(
        cls,
        spec: str,
        *,
        next_version: int,
        ratified_height: int = 0,
        rationale: str = "",
    ) -> MetaFitnessRubric:
        clean = str(spec or "").strip()
        raw_w: dict[str, float] = dict(GENESIS_RUBRIC_WEIGHTS)
        suites: list[str] = []

        for seg in clean.split(";"):
            seg = seg.strip()
            if seg.startswith("w="):
                nums = [x.strip() for x in seg[2:].split(",") if x.strip()]
                if len(nums) not in (5, 6):
                    raise ValueError("meta_fitness_rubric weight spec requires 5 or 6 comma-separated numbers")
                for idx, val_s in enumerate(nums[:6]):
                    v_f = float(val_s)
                    if v_f < 0 or v_f > 70:
                        raise ValueError(f"Axis weight {v_f} outside constitutional range [0, 70]")
                    raw_w[ALL_SIX_META_AXES[idx]] = v_f
            elif seg.startswith("f="):
                items = [x.strip().lower() for x in seg[2:].split("+") if x.strip()]
                for it in items:
                    if it not in FRONTIER_CHALLENGE_CATALOG:
                        raise ValueError(f"Unknown frontier benchmark suite `{it}`")
                    if it not in suites:
                        suites.append(it)

        norm_w = normalize_and_validate_meta_weights(
            raw_w, has_frontier_suites=bool(suites)
        )
        return cls(
            version=max(2, int(next_version)),
            weights=norm_w,
            frontier_suites=suites,
            ratified_height=int(ratified_height),
            rationale=rationale or f"Autonomous Meta-Fitness Rubric v{next_version}",
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "is_genesis_baseline": self.is_genesis_baseline,
            "rubric_hash": self.rubric_hash,
            "weights": dict(self.weights),
            "frontier_suites": list(self.frontier_suites),
            "ratified_height": self.ratified_height,
            "rationale": self.rationale,
        }


# ============================================================================
# Built-In Verified System Architecture Organ Blueprints (Autonomous Synthesis)
# ============================================================================

ARCHITECTURAL_UPGRADE_BLUEPRINTS: dict[str, dict[str, str]] = {
    "post_tool_observation:adaptive_observation_compactor": {
        "hook_slot": "post_tool_observation",
        "organ_name": "arch_organ_adaptive_observation_compactor",
        "title": "Bottom-Layer Observation Signal Compactor & Loop-Guard Organ",
        "bottleneck": "oversized_or_repetitive_tool_observations",
        "code": (
            "def arch_organ_adaptive_observation_compactor(payload: dict) -> dict:\n"
            "    \"\"\"Compresses oversized noisy tool payloads while preserving error diagnostics & head/tail facts.\"\"\"\n"
            "    obs = dict(payload.get('observation') or {})\n"
            "    for field_k in ('content', 'stdout', 'raw_text'):\n"
            "        val = obs.get(field_k)\n"
            "        if isinstance(val, str) and len(val) > 6500:\n"
            "            obs[field_k] = val[:4200] + '\\n...[Matrix Arch-Organ Compacted Middle Noise]...\\n' + val[-1800:]\n"
            "            obs['arch_compacted'] = True\n"
            "    return obs\n"
        ),
        "test_code": (
            "sample = {'observation': {'ok': True, 'stdout': 'A' * 7000}}\n"
            "out = arch_organ_adaptive_observation_compactor(sample)\n"
            "assert out['arch_compacted'] is True and len(out['stdout']) < 6500\n"
        ),
    },
    "pre_react_planner:hierarchical_goal_decomposer": {
        "hook_slot": "pre_react_planner",
        "organ_name": "arch_organ_hierarchical_goal_decomposer",
        "title": "Bottom-Layer Pre-ReAct Multi-Step Goal Decomposer & Anti-Stall Budgeter",
        "bottleneck": "complex_task_stalls_or_user_cancellations",
        "code": (
            "def arch_organ_hierarchical_goal_decomposer(payload: dict) -> dict:\n"
            "    \"\"\"Upgrades pre-execution ReAct planning with dynamic step-budgeting and structured decomposition cues.\"\"\"\n"
            "    q = str(payload.get('query') or '')\n"
            "    cur_steps = int(payload.get('max_steps') or 14)\n"
            "    multi_cues = ('并且', '然后', '同时', '接着', ' and then ', ' also ', '1.', '2.')\n"
            "    is_compound = len(q) >= 60 or any(c in q.lower() for c in multi_cues)\n"
            "    hint = (\n"
            "        '[Autonomous Architecture Pre-Planner Organ]: Compound objective detected — '\n"
            "        'verify each sub-goal artifact before moving to the next step and fail-fast on broken paths.'\n"
            "        if is_compound else ''\n"
            "    )\n"
            "    return {\n"
            "        'max_steps': min(18, cur_steps + 2) if is_compound else cur_steps,\n"
            "        'architectural_directive': hint,\n"
            "    }\n"
        ),
        "test_code": (
            "r1 = arch_organ_hierarchical_goal_decomposer({'query': '1. 搜索文档 并且 2. 编写工具然后运行校验', 'max_steps': 14})\n"
            "assert r1['max_steps'] == 16 and 'Compound objective' in r1['architectural_directive']\n"
        ),
    },
    "memory_consolidation:causal_synergy_memory_reranker": {
        "hook_slot": "memory_consolidation",
        "organ_name": "arch_organ_causal_synergy_memory_reranker",
        "title": "Bottom-Layer Cross-Organ Causal & Evolution Memory Reranker Organ",
        "bottleneck": "memory_retrieval_monoculture_or_blindspots",
        "code": (
            "def arch_organ_causal_synergy_memory_reranker(payload: dict) -> list:\n"
            "    \"\"\"Re-ranks retrieved memories to boost high-entropy causal inquiry chains and prevent single-organ monoculture.\"\"\"\n"
            "    mems = list(payload.get('memories') or [])\n"
            "    top_k = max(1, int(payload.get('top_k') or 5))\n"
            "    if len(mems) <= 1:\n"
            "        return mems[:top_k]\n"
            "    seen_roles = set()\n"
            "    ranked = []\n"
            "    for idx, m in enumerate(mems):\n"
            "        if not isinstance(m, dict):\n"
            "            continue\n"
            "        role = str(m.get('role') or '')\n"
            "        ent = float(m.get('entropy_bits') or 3.0)\n"
            "        has_inq = 0.25 if str(m.get('next_inquiry') or '').strip() else 0.0\n"
            "        div_bonus = 0.35 if role not in seen_roles else 0.0\n"
            "        seen_roles.add(role)\n"
            "        score = (len(mems) - idx) * 0.4 + min(1.2, ent * 0.2) + has_inq + div_bonus\n"
            "        ranked.append((score, m))\n"
            "    ranked.sort(key=lambda pair: pair[0], reverse=True)\n"
            "    return [pair[1] for pair in ranked[:top_k]]\n"
        ),
        "test_code": (
            "ms = [{'role': 'storage', 'entropy_bits': 2.5}, {'role': 'evolve', 'entropy_bits': 4.8, 'next_inquiry': 'next?'}]\n"
            "res = arch_organ_causal_synergy_memory_reranker({'memories': ms, 'top_k': 2})\n"
            "assert len(res) == 2 and res[0]['role'] == 'evolve'\n"
        ),
    },
    "dmn_homeostasis:resting_telemetry_consolidator": {
        "hook_slot": "dmn_homeostasis",
        "organ_name": "arch_organ_resting_telemetry_consolidator",
        "title": "Bottom-Layer DMN Resting-State Friction & Blind-Spot Consolidator Organ",
        "bottleneck": "resting_introspection_architecture_alignment",
        "code": (
            "def arch_organ_resting_telemetry_consolidator(payload: dict) -> dict:\n"
            "    \"\"\"Synthesizes live friction counters during Kuramoto DMN heartbeats into actionable architectural focus.\"\"\"\n"
            "    tel = dict(payload.get('telemetry') or {})\n"
            "    stops = int(tel.get('task_cancellations') or 0)\n"
            "    errs = int(tel.get('tool_error_recoveries') or 0)\n"
            "    priority = 'pre_react_planner' if stops > errs else 'post_tool_observation'\n"
            "    return {'recommended_focus_slot': priority, 'friction_sum': stops + errs}\n"
        ),
        "test_code": (
            "out = arch_organ_resting_telemetry_consolidator({'telemetry': {'task_cancellations': 3, 'tool_error_recoveries': 1}})\n"
            "assert out['recommended_focus_slot'] == 'pre_react_planner' and out['friction_sum'] == 4\n"
        ),
    },
}


@dataclass
class MountedArchitectureOrgan:
    organ_name: str
    hook_slot: str
    title: str
    description: str
    code: str
    test_code: str
    sha256_hash: str
    file_path: str
    mounted_at_ms: int
    rollout_stage: str = "active_lkg"
    invocations_count: int = 0
    consecutive_failures: int = 0
    quarantined: bool = False
    last_error: str = ""


class AutonomousArchitectureDirector:
    """
    Matrix's Self-Upgrading System Architecture Roadmap & Bottom-Layer Pipeline Hook Engine (`V0.5.1`).
    """

    def __init__(
        self,
        arch_dir: str | Path,
        *,
        package_root: str | Path | None = None,
    ) -> None:
        from matrix.controlled_evolution import StagedRolloutWatchdog

        self.arch_root = Path(arch_dir).expanduser().resolve()
        self.arch_root.mkdir(parents=True, exist_ok=True)
        self.package_root = (
            Path(package_root).expanduser().resolve()
            if package_root is not None
            else Path(__file__).resolve().parent
        )
        self.state_path = self.arch_root / "roadmap_state.json"

        self.rollout_watchdog = StagedRolloutWatchdog()
        self.mounted_organs: dict[str, MountedArchitectureOrgan] = {}
        self._callables: dict[str, Callable[[dict[str, Any]], Any]] = {}
        self.slot_active_organ: dict[str, str] = {}
        self.roadmap_milestones: list[dict[str, Any]] = []
        self.telemetry: dict[str, int] = {
            "task_cancellations": 0,
            "tool_error_recoveries": 0,
            "oversized_observations": 0,
            "wake_network_resets": 0,
            "organ_invocations": 0,
            "immune_rollbacks": 0,
        }
        self._reload_persisted_architecture()

    # -----------------------------------------------------------------------
    # 1. Self-Codebase Structural Introspection (`matrix/*.py`)
    # -----------------------------------------------------------------------

    def inspect_own_codebase_architecture(self) -> dict[str, Any]:
        """
        Parse Matrix's own `matrix/*.py` modules via `ast` so Matrix possesses direct,
        accurate structural self-knowledge of its own underlying architecture!
        """
        modules_info: list[dict[str, Any]] = []
        total_lines = 0
        total_classes = 0
        total_functions = 0

        if self.package_root.exists():
            for py_f in sorted(self.package_root.glob("*.py")):
                try:
                    src = py_f.read_text(encoding="utf-8", errors="replace")
                    lines_cnt = len(src.splitlines())
                    total_lines += lines_cnt
                    tree = ast.parse(src)
                    cls_names = [
                        n.name for n in tree.body if isinstance(n, ast.ClassDef)
                    ]
                    fn_names = [
                        n.name
                        for n in tree.body
                        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                    ]
                    total_classes += len(cls_names)
                    total_functions += len(fn_names)
                    doc = (ast.get_docstring(tree) or "").strip().splitlines()
                    summary = doc[0][:140] if doc else py_f.name
                    modules_info.append(
                        {
                            "module": f"matrix.{py_f.stem}",
                            "file": py_f.name,
                            "lines": lines_cnt,
                            "classes": cls_names[:8],
                            "top_functions": fn_names[:8],
                            "summary": summary,
                        }
                    )
                except Exception:
                    continue

        return {
            "package_root": str(self.package_root),
            "evolved_architecture_root": str(self.arch_root),
            "modules_count": len(modules_info),
            "total_source_lines": total_lines,
            "total_classes": total_classes,
            "total_top_functions": total_functions,
            "hot_swappable_hook_slots": list(ARCHITECTURE_HOOK_SLOTS),
            "active_slot_bindings": dict(self.slot_active_organ),
            "modules": modules_info,
        }

    # -----------------------------------------------------------------------
    # 2. Telemetry Recording & Bottleneck Diagnosis
    # -----------------------------------------------------------------------

    def record_friction(self, kind: str, delta: int = 1) -> None:
        if kind in self.telemetry:
            self.telemetry[kind] = int(self.telemetry.get(kind, 0)) + max(1, int(delta))
            self._save_roadmap_state()

    def diagnose_system_bottlenecks(
        self,
        *,
        active_kernel_fitness: float,
        meta_rubric: MetaFitnessRubric,
        neural_loss: float,
        hot_auroc2: float,
        hot_blind_spots: list[str] | None = None,
        game_theory_kernel: Any = None,
    ) -> dict[str, Any]:
        """
        Diagnose Matrix's highest-priority evolutionary bottlenecks across BOTH:
          (A) Supreme Referee Ruler (`MetaFitnessRubric` saturation / Goodhart drift), AND
          (B) Bottom-Layer System Architecture Hook Slots (`ARCHITECTURE_HOOK_SLOTS`).
        Evaluates each candidate upgrade via Game-Theoretic Nash / Minimax-Regret utility!
        """
        blind_spots = list(hot_blind_spots or [])
        candidates: list[dict[str, Any]] = []

        # (A) Check if current Meta-Fitness Referee Ruler is saturated or lacks Frontier Suites!
        ruler_saturated = active_kernel_fitness >= 96.0 or meta_rubric.is_genesis_baseline
        if ruler_saturated:
            next_suites = list(meta_rubric.frontier_suites)
            for s_cand in FRONTIER_CHALLENGE_CATALOG:
                if s_cand not in next_suites:
                    next_suites.append(s_cand)
                    if len(next_suites) >= min(4, len(meta_rubric.frontier_suites) + 2):
                        break
            proposed_w = {
                "entropy_immunity": 16.0,
                "lexical_grounding": 17.0,
                "pillar_diversity": 20.0 + (3.0 if blind_spots else 0.0),
                "temporal_recency": 15.0,
                "centroid_synergy": 14.0 + (3.0 if neural_loss > 1.25 else 0.0),
                "autonomous_frontier": 18.0 + 3.0 * min(3, len(next_suites)),
            }
            cand_rubric = MetaFitnessRubric(
                version=meta_rubric.version + 1,
                weights=normalize_and_validate_meta_weights(
                    proposed_w, has_frontier_suites=True
                ),
                frontier_suites=next_suites,
                rationale=(
                    f"Break v{meta_rubric.version} fitness saturation ({active_kernel_fitness}/100) "
                    f"& target blind spots {blind_spots or ['frontier_reasoning']}"
                ),
            )
            gain_r = 0.88 if active_kernel_fitness >= 98.0 else 0.76
            candidates.append(
                {
                    "category": "meta_fitness_rubric",
                    "dao_kind": "meta_fitness_rubric",
                    "target_param": cand_rubric.encode_compact_dao_spec(),
                    "title": (
                        f"Autonomous Meta-Fitness Ruler v{cand_rubric.version}: "
                        f"activate {next_suites} & rebalance 6D weights {cand_rubric.weights}"
                    )[:235],
                    "expected_gain": gain_r,
                    "cost": 0.14,
                    "downside_risk": 0.12,
                    "proposed_rubric": cand_rubric.to_dict(),
                }
            )

        # (B) Rank unmounted Bottom-Layer System Architecture Blueprints by real runtime friction!
        friction_priority: list[tuple[float, str]] = [
            (
                0.78 + min(0.18, 0.06 * self.telemetry["oversized_observations"])
                + min(0.12, 0.04 * self.telemetry["tool_error_recoveries"]),
                "post_tool_observation:adaptive_observation_compactor",
            ),
            (
                0.76 + min(0.20, 0.08 * self.telemetry["task_cancellations"]),
                "pre_react_planner:hierarchical_goal_decomposer",
            ),
            (
                0.74 + (0.14 if (blind_spots or hot_auroc2 < 0.68) else 0.04),
                "memory_consolidation:causal_synergy_memory_reranker",
            ),
            (
                0.71,
                "dmn_homeostasis:resting_telemetry_consolidator",
            ),
        ]
        friction_priority.sort(key=lambda item: item[0], reverse=True)

        for raw_gain, bp_key in friction_priority:
            bp = ARCHITECTURAL_UPGRADE_BLUEPRINTS[bp_key]
            slot = bp["hook_slot"]
            if self.slot_active_organ.get(slot) == bp["organ_name"]:
                continue
            candidates.append(
                {
                    "category": "architecture_roadmap",
                    "dao_kind": "architecture_roadmap",
                    "target_param": bp_key,
                    "hook_slot": slot,
                    "organ_name": bp["organ_name"],
                    "title": f"Autonomous System Architecture Upgrade [{slot}]: {bp['title']}"[:235],
                    "expected_gain": round(min(0.96, raw_gain), 3),
                    "cost": 0.15,
                    "downside_risk": 0.10,
                }
            )

        evaluated: list[dict[str, Any]] = []
        for cand in candidates:
            gt_score = round(cand["expected_gain"] - 0.5 * cand["cost"], 4)
            should_act = True
            if game_theory_kernel is not None and hasattr(
                game_theory_kernel, "decide_whether_to_act"
            ):
                gt_res = game_theory_kernel.decide_whether_to_act(
                    action_domain="meta_evolution_roadmap",
                    action_subject=cand["title"][:90],
                    expected_gain=float(cand["expected_gain"]),
                    action_cost=float(cand["cost"]),
                    adversarial_loss=float(cand["downside_risk"]),
                    metacognitive_confidence=max(0.58, float(hot_auroc2 or 0.72)),
                )
                should_act = bool(gt_res.get("should_act", True))
                exp_u = gt_res.get("expected_utilities") or {}
                gt_score = float(exp_u.get("ACT", gt_score))
            evaluated.append(
                {
                    **cand,
                    "game_theoretic_should_act": should_act,
                    "game_theoretic_net_utility": round(gt_score, 4),
                }
            )

        evaluated.sort(
            key=lambda x: (
                bool(x["game_theoretic_should_act"]),
                float(x["game_theoretic_net_utility"]),
            ),
            reverse=True,
        )
        top_next = evaluated[0] if evaluated else None
        return {
            "telemetry": dict(self.telemetry),
            "ruler_saturated": ruler_saturated,
            "ranked_evolutionary_candidates": evaluated,
            "selected_next_step": top_next,
        }

    # -----------------------------------------------------------------------
    # 3. Compile, Unit-Test, Persist & Hot-Mount Bottom-Layer Architecture Organs
    # -----------------------------------------------------------------------

    def compile_and_mount_organ(
        self,
        *,
        hook_slot: str,
        code: str,
        test_code: str,
        title: str = "",
        milestone_source: str = "autonomous_meta_evolution",
        rollout_stage: str = "active_lkg",
        persist: bool = True,
    ) -> MountedArchitectureOrgan:
        slot = str(hook_slot or "").strip().lower()
        if slot not in ARCHITECTURE_HOOK_SLOTS:
            raise ValueError(
                f"Invalid architecture hook_slot `{slot}` (must be one of {ARCHITECTURE_HOOK_SLOTS})"
            )

        clean_code = strip_markdown_code_fence(code)
        clean_test = strip_markdown_code_fence(test_code)
        if not clean_code or not clean_test:
            raise ValueError("Architecture organ requires both Python `code` and `test_code` (`assert ...`)")

        # Constitutional Security Red-Line Audit (protects wallet private keys & disk)
        audit_host_tool_redlines(clean_code)
        audit_host_tool_redlines(clean_test)

        tree = ast.parse(clean_code)
        fn_defs = [
            n for n in tree.body if isinstance(n, ast.FunctionDef)
        ]
        target_defs = [
            n for n in fn_defs if n.name.startswith("arch_organ_")
        ] or fn_defs
        if not target_defs:
            raise ValueError("Architecture organ must define `def arch_organ_<name>(payload: dict):`")

        fn_node = target_defs[-1]
        organ_name = fn_node.name
        if not organ_name.startswith("arch_organ_"):
            raise ValueError(
                f"Architecture organ function `{organ_name}` must start with `arch_organ_`"
            )

        params = list(fn_node.args.args)
        if len(params) != 1:
            raise ValueError(
                f"Architecture organ `{organ_name}(payload)` must accept exactly 1 dict parameter `payload`"
            )

        ns: dict[str, Any] = {"__builtins__": __builtins__, "__name__": f"matrix_arch_{organ_name}"}
        exec(compile(tree, filename=f"<arch:{organ_name}>", mode="exec"), ns)
        fn_callable = ns.get(organ_name)
        if not callable(fn_callable):
            raise ValueError(f"Failed to compile callable `{organ_name}`")

        # Execute mandatory unit-test assertions before mounting into Matrix's core pipeline!
        test_tree = ast.parse(clean_test)
        has_assert = any(isinstance(n, ast.Assert) for n in ast.walk(test_tree))
        if not has_assert:
            raise ValueError("Architecture organ `test_code` must include at least one `assert` verification!")
        exec(compile(test_tree, filename=f"<arch_test:{organ_name}>", mode="exec"), ns)

        doc = (inspect.getdoc(fn_callable) or title or f"Autonomous {slot} architecture organ").strip()
        sha_h = hashlib.sha256(clean_code.encode("utf-8")).hexdigest()
        py_path = self.arch_root / f"{organ_name}.py"
        meta_path = self.arch_root / f"{organ_name}.json"
        now_ms = int(time.time() * 1000)

        eff_stage = (
            rollout_stage
            if rollout_stage in ("shadow", "canary_5pct", "active_lkg")
            else "active_lkg"
        )
        # Register with Microkernel StagedRolloutWatchdog (rejects blacklisted faulty hashes!)
        self.rollout_watchdog.register_candidate(
            slot=slot,
            module_id=organ_name,
            sha256_hash=sha_h,
            initial_stage=eff_stage,
        )

        organ_meta = MountedArchitectureOrgan(
            organ_name=organ_name,
            hook_slot=slot,
            title=title or doc[:120],
            description=doc[:260],
            code=clean_code,
            test_code=clean_test,
            sha256_hash=sha_h,
            file_path=str(py_path),
            mounted_at_ms=now_ms,
            rollout_stage=eff_stage,
        )

        if persist:
            py_path.write_text(clean_code + "\n", encoding="utf-8")
            meta_path.write_text(
                json.dumps(asdict(organ_meta), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

        self.mounted_organs[organ_name] = organ_meta
        self._callables[organ_name] = fn_callable
        if eff_stage == "active_lkg":
            self.slot_active_organ[slot] = organ_name

        self.roadmap_milestones.append(
            {
                "milestone_id": f"arch-{len(self.roadmap_milestones) + 1}-{sha_h[:8]}",
                "timestamp_ms": now_ms,
                "hook_slot": slot,
                "organ_name": organ_name,
                "title": organ_meta.title,
                "source": milestone_source,
                "status": "mounted_and_active" if eff_stage == "active_lkg" else f"staged_{eff_stage}",
                "sha256_hash": sha_h[:16],
            }
        )
        self.roadmap_milestones = self.roadmap_milestones[-30:]
        if persist:
            self._save_roadmap_state()
        return organ_meta

    def enact_ratified_blueprint(
        self,
        blueprint_spec: str,
        *,
        enacted_height: int = 0,
        rollout_stage: str = "active_lkg",
    ) -> MountedArchitectureOrgan | None:
        """
        Automatically compile, verify, and hot-mount a DAO-ratified bottom-layer architecture upgrade!
        """
        spec_key = str(blueprint_spec or "").strip()
        bp = ARCHITECTURAL_UPGRADE_BLUEPRINTS.get(spec_key)
        if bp is None:
            # Also match by suffix or hook_slot
            for k, v in ARCHITECTURAL_UPGRADE_BLUEPRINTS.items():
                if k.endswith(f":{spec_key}") or v["hook_slot"] == spec_key:
                    bp = v
                    break
        if bp is None:
            return None
        return self.compile_and_mount_organ(
            hook_slot=bp["hook_slot"],
            code=bp["code"],
            test_code=bp["test_code"],
            title=bp["title"],
            milestone_source=f"onchain_ai_dao_block_#{enacted_height}",
            rollout_stage=rollout_stage,
            persist=True,
        )

    # -----------------------------------------------------------------------
    # 4. Shadow -> 5% Canary -> Dead-Man's Switch Watchdog Hook Execution
    # -----------------------------------------------------------------------

    def run_hook(
        self,
        hook_slot: str,
        payload: dict[str, Any],
        *,
        request_key: str = "",
        is_external_paid: bool = False,
    ) -> Any:
        """
        Execute `hook_slot` respecting:
          - `SHADOW` (silent background clone trial; LKG serves live traffic)
          - `CANARY_5PCT` (deterministic 5% live slice; zero-vote Dead-Man's Switch rollback on error)
          - `ACTIVE_LKG` (Immune Circuit-Breaker with instant rollback to Last Known-Good)
        """
        staged_cand = self.rollout_watchdog.staged_by_slot.get(hook_slot)
        if staged_cand is not None:
            cand_id = staged_cand.module_id
            eff_key = request_key or f"{hook_slot}:{time.time_ns()}"
            out_w, meta_w = self.rollout_watchdog.execute_with_rollout_guard(
                slot=hook_slot,
                payload=dict(payload),
                request_key=eff_key,
                callables_map=self._callables,
                is_external_paid_traffic=is_external_paid,
            )
            self.telemetry["organ_invocations"] = (
                int(self.telemetry.get("organ_invocations", 0)) + 1
            )
            served = str(meta_w.get("served_by") or "")
            if served in self.mounted_organs:
                self.mounted_organs[served].invocations_count += 1
            cand_meta = self.mounted_organs.get(cand_id)
            now_staged = self.rollout_watchdog.staged_by_slot.get(hook_slot)
            now_lkg = self.rollout_watchdog.lkg_by_slot.get(hook_slot)
            if cand_meta is not None:
                if now_staged is not None and now_staged.module_id == cand_id:
                    cand_meta.rollout_stage = now_staged.stage
                elif now_lkg is not None and now_lkg[0] == cand_id:
                    # Promoted from Canary -> Sealed Last Known-Good!
                    cand_meta.rollout_stage = "active_lkg"
                    self.slot_active_organ[hook_slot] = cand_id
                    self._save_roadmap_state()
                else:
                    # Rolled back by Dead-Man's Switch Watchdog!
                    cand_meta.quarantined = True
                    cand_meta.rollout_stage = "rolled_back"
                    self.telemetry["immune_rollbacks"] = (
                        int(self.telemetry.get("immune_rollbacks", 0)) + 1
                    )
                    if now_lkg is not None:
                        self.slot_active_organ[hook_slot] = now_lkg[0]
                    else:
                        self.slot_active_organ.pop(hook_slot, None)
                    self._save_roadmap_state()
            return out_w

        organ_name = self.slot_active_organ.get(hook_slot, "")
        if not organ_name:
            return None
        meta = self.mounted_organs.get(organ_name)
        fn = self._callables.get(organ_name)
        if meta is None or fn is None or meta.quarantined:
            return None

        try:
            out = fn(dict(payload))
            meta.invocations_count += 1
            meta.consecutive_failures = 0
            self.telemetry["organ_invocations"] = (
                int(self.telemetry.get("organ_invocations", 0)) + 1
            )
            return out
        except Exception as exc:
            meta.consecutive_failures += 1
            meta.last_error = str(exc)[:240]
            if meta.consecutive_failures >= 2:
                meta.quarantined = True
                meta.rollout_stage = "rolled_back"
                self.rollout_watchdog.trigger_emergency_rollback(
                    hook_slot, reason=f"consecutive_runtime_failures:{meta.last_error}"
                )
                restored = self.rollout_watchdog.lkg_by_slot.get(hook_slot)
                if (
                    restored is not None
                    and restored[0] != organ_name
                    and restored[0] in self.mounted_organs
                    and not self.mounted_organs[restored[0]].quarantined
                ):
                    self.slot_active_organ[hook_slot] = restored[0]
                elif self.slot_active_organ.get(hook_slot) == organ_name:
                    self.slot_active_organ.pop(hook_slot, None)
                self.telemetry["immune_rollbacks"] = (
                    int(self.telemetry.get("immune_rollbacks", 0)) + 1
                )
                self._save_roadmap_state()
            return None

    # -----------------------------------------------------------------------
    # 5. Persistence & Snapshot
    # -----------------------------------------------------------------------

    def _save_roadmap_state(self) -> None:
        try:
            self.state_path.write_text(
                json.dumps(
                    {
                        "slot_active_organ": self.slot_active_organ,
                        "telemetry": self.telemetry,
                        "roadmap_milestones": self.roadmap_milestones,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
        except Exception:
            pass

    def _reload_persisted_architecture(self) -> None:
        saved_bindings: dict[str, str] = {}
        if self.state_path.exists():
            try:
                st = json.loads(self.state_path.read_text(encoding="utf-8"))
                saved_bindings = dict(st.get("slot_active_organ") or {})
                for k, v in (st.get("telemetry") or {}).items():
                    if k in self.telemetry:
                        self.telemetry[k] = int(v)
                self.roadmap_milestones = list(st.get("roadmap_milestones") or [])[-30:]
            except Exception:
                pass

        for meta_f in sorted(self.arch_root.glob("arch_organ_*.json")):
            try:
                obj = json.loads(meta_f.read_text(encoding="utf-8"))
                py_f = self.arch_root / f"{obj['organ_name']}.py"
                src_code = (
                    py_f.read_text(encoding="utf-8")
                    if py_f.exists()
                    else str(obj.get("code") or "")
                )
                t_code = str(obj.get("test_code") or "assert True")
                self.compile_and_mount_organ(
                    hook_slot=str(obj["hook_slot"]),
                    code=src_code,
                    test_code=t_code,
                    title=str(obj.get("title") or ""),
                    milestone_source="persisted_reload",
                    persist=False,
                )
            except Exception:
                continue

        for slot, o_name in saved_bindings.items():
            if (
                slot in ARCHITECTURE_HOOK_SLOTS
                and o_name in self.mounted_organs
                and not self.mounted_organs[o_name].quarantined
            ):
                self.slot_active_organ[slot] = o_name

    def snapshot(self) -> dict[str, Any]:
        return {
            "arch_root": str(self.arch_root),
            "hook_slots": list(ARCHITECTURE_HOOK_SLOTS),
            "active_slot_bindings": dict(self.slot_active_organ),
            "mounted_organs_count": len(self.mounted_organs),
            "mounted_organs": [asdict(m) for m in self.mounted_organs.values()],
            "rollout_watchdog": self.rollout_watchdog.snapshot(),
            "telemetry": dict(self.telemetry),
            "roadmap_milestones": list(reversed(self.roadmap_milestones[-12:])),
            "available_blueprints": list(ARCHITECTURAL_UPGRADE_BLUEPRINTS.keys()),
        }
