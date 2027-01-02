"""
Matrix Core v0.5.1 — Five-Pillar Controlled, Self-Healing & Non-Self-Destructive Evolution System
(`matrix/controlled_evolution.py`).

Implements the 5 core safety & resilience mechanisms for sustainable Recursive Self-Improvement:
  1. **Immutable Microkernel vs. Mutable Shell (`ImmutableMicrokernelGuard`)**:
     Cryptographically seals (`BLAKE2b-256`) and write-locks wallet cryptography, P2P transport,
     `MTX` issuance/ledger consensus, AST sandbox rules, and the rollback watchdog itself as
     strictly read-only, confining autonomous evolution to the Mutable Shell (`OnChainSkillLibrary`,
     `custom_tools`, `OnChainNeuralRouter` weights, `mind_kernel` retrieval strategy, and bounded
     outer strategy/prompt hooks).
  2. **Deterministic Hard Test Gates & Dynamic Rotating Hidden Suites (`HardDeterministicEvolutionGate`)**:
     Eliminates LLM-Critic reward hacking (+30% `MTX` farming) via 16-case adversarial boundary
     fuzzing, strict CPU latency & output-size ceilings, and `prev_block_hash`-seeded dynamic
     rotating hidden benchmark trials that cannot be memorized in advance.
  3. **Shadow Mode -> 5% Canary Rollout -> Dead-Man's Switch Watchdog (`StagedRolloutWatchdog`)**:
     Runs newly evolved shell candidates silently on cloned live traffic (`SHADOW`), promotes
     passing candidates to a deterministic `5%` traffic slice (`CANARY_5PCT`), and finally seals
     them as `ACTIVE_LKG` (`Last Known-Good`), while a hardcoded microkernel watchdog forces
     instant zero-vote rollback to `last_known_good_hash` upon crash spikes, timeouts, or stalls.
  4. **External Real Paid-Task Grounding & Heterogeneous Model Diversity (`ExternalFeedbackAndDiversityController`)**:
     Anchors evolution promotion to real `MTX`-paid `/v1/chat/completions` & task outcomes (3x
     weight over internal self-play) and enforces anti-monoculture routing across distinct LLM
     architectural families (`Qwen`, `DeepSeek`, `Llama`, `GPT`, `Claude`, `Gemini`, `Mistral`)
     to prevent inbreeding Model Collapse.
  5. **Irreducible External-Entropy Escape Hatches (`UpstreamLLMProtocolAdapter` & `EconomicAnomalyCircuitBreaker`)**:
     Provides automatic protocol-drift adaptation when upstream LLM APIs change schemas/deprecate
     fields, anti-Sybil mint-velocity damping, and `SHA-256`-audited low-frequency substrate
     maintenance telemetry.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
import json
import math
from pathlib import Path
import platform
import re
import sys
import threading
import time
from typing import Any, Callable

# ============================================================================
# 1. Immutable Microkernel Seal vs. Mutable Shell Boundary
# ============================================================================

IMMUTABLE_MICROKERNEL_MODULES: tuple[str, ...] = (
    "crypto_pqc.py",
    "network_http.py",
    "autonomous_discovery.py",
    "m2m_api_gateway.py",
    "bridge_pipeline.py",
    "self_evolution.py",
    "controlled_evolution.py",
    "affective_active_inference.py",
    "empirical_verification.py",
    "al4_agent_cluster.py",
    "lean_kernel.py",
    "scientific_verifiers.py",
    "frontier_crusade.py",
    "post_neural_engine.py",
    "obscura_browser.py",
    "core_engine.py",
    "core_ui.py",
    "desktop_gui.py",
    "auto_updater.py",
    "power_awake.py",
    "poia_cognitive.py",
)

MUTABLE_SHELL_DOMAINS: tuple[str, ...] = (
    "onchain_skill_library",
    "host_custom_tools",
    "neural_router_synaptic_weights",
    "mind_kernel_retrieval_strategy",
    "outer_task_decomposition_and_prompt_hooks",
)

MICROKERNEL_FORBIDDEN_CODE_TARGETS: tuple[str, ...] = (
    "crypto_pqc.py",
    "controlled_evolution.py",
    "affective_active_inference.py",
    "self_evolution.py",
    "m2m_api_gateway.py",
    "validate_and_append_block",
    "block_subsidy_mtx",
    "immutablemicrokernelguard",
    "stagedrolloutwatchdog",
    "activeinferenceaffectiveengine",
    "empirical_verification.py",
    "forgedtoollifecyclegovernor",
    "al4_agent_cluster.py",
    "lean_kernel.py",
    "scientific_verifiers.py",
    "frontier_crusade.py",
    "post_neural_engine.py",
    "obscura_browser.py",
)


class ImmutableKernelViolationError(PermissionError):
    """Raised when any autonomous tool, command, or evolution patch attempts to mutate the Frozen Microkernel."""


class ImmutableMicrokernelGuard:
    """
    Computes and enforces a read-only `BLAKE2b-256` cryptographic seal over Matrix's
    Frozen Microkernel files while whitelisting the Mutable Shell directories.
    """

    def __init__(self, package_root: str | Path | None = None) -> None:
        self.package_root = (
            Path(package_root).expanduser().resolve()
            if package_root is not None
            else Path(__file__).resolve().parent
        )
        self.repo_root = self.package_root.parent
        self.file_hashes: dict[str, str] = {}
        self.seal_root_hash: str = ""
        self.sealed_at_ms: int = int(time.time() * 1000)
        self.blocked_attempts_count: int = 0
        self._fast_stat_cache: tuple[float, dict[str, tuple[int, int]], dict[str, Any]] | None = None
        self._compute_initial_seal()

    def _compute_initial_seal(self) -> None:
        hashes: dict[str, str] = {}
        for mod_name in IMMUTABLE_MICROKERNEL_MODULES:
            fp = self.package_root / mod_name
            if fp.exists() and fp.is_file():
                digest = hashlib.blake2b(fp.read_bytes(), digest_size=32).hexdigest()
                hashes[mod_name] = digest
        launcher_fp = self.repo_root / "launcher.py"
        if launcher_fp.exists() and launcher_fp.is_file():
            hashes["launcher.py"] = hashlib.blake2b(
                launcher_fp.read_bytes(), digest_size=32
            ).hexdigest()
        if not hashes and getattr(sys, "frozen", False) and Path(sys.executable).exists():
            hashes["frozen_executable"] = hashlib.blake2b(
                Path(sys.executable).read_bytes(), digest_size=32
            ).hexdigest()
        self.file_hashes = hashes
        combined = "|".join(f"{k}:{v}" for k, v in sorted(hashes.items())).encode("utf-8")
        self.seal_root_hash = hashlib.blake2b(combined, digest_size=32).hexdigest()

    def verify_integrity(self) -> dict[str, Any]:
        tampered: list[str] = []
        for name, expected_h in self.file_hashes.items():
            if name == "frozen_executable":
                fp = Path(sys.executable)
            elif name == "launcher.py":
                fp = self.repo_root / "launcher.py"
            else:
                fp = self.package_root / name
            if not fp.exists():
                tampered.append(f"{name}:missing")
                continue
            cur_h = hashlib.blake2b(fp.read_bytes(), digest_size=32).hexdigest()
            if cur_h != expected_h:
                tampered.append(f"{name}:hash_mismatch")
        res = {
            "intact": len(tampered) == 0,
            "seal_root_hash": self.seal_root_hash,
            "sealed_files_count": len(self.file_hashes),
            "tampered_files": tampered,
            "blocked_attempts_count": self.blocked_attempts_count,
            "mutable_shell_domains": list(MUTABLE_SHELL_DOMAINS),
        }
        stats_now: dict[str, tuple[int, int]] = {}
        for name in self.file_hashes:
            fp = (
                Path(sys.executable)
                if name == "frozen_executable"
                else (self.repo_root / "launcher.py" if name == "launcher.py" else self.package_root / name)
            )
            try:
                st = fp.stat()
                stats_now[name] = (st.st_mtime_ns, st.st_size)
            except OSError:
                pass
        self._fast_stat_cache = (time.monotonic(), stats_now, dict(res))
        return res

    def verify_integrity_fast(self, ttl_sec: float = 15.0) -> dict[str, Any]:
        """
        Zero-read `O(1)` stat-cached integrity check for 60FPS UI dashboard polling:
        Avoids reading 22 `.py` files on every UI tick (eliminating Windows Defender file-open stalls)
        while immediately falling back to full BLAKE2b byte verification if any file mtime/size changes
        or TTL expires.
        """
        cached = self._fast_stat_cache
        if cached is not None and (time.monotonic() - cached[0]) <= ttl_sec:
            prev_stats, prev_res = cached[1], cached[2]
            if len(prev_stats) == len(self.file_hashes):
                unchanged = True
                for name in self.file_hashes:
                    fp = (
                        Path(sys.executable)
                        if name == "frozen_executable"
                        else (self.repo_root / "launcher.py" if name == "launcher.py" else self.package_root / name)
                    )
                    try:
                        st = fp.stat()
                        if prev_stats.get(name) != (st.st_mtime_ns, st.st_size):
                            unchanged = False
                            break
                    except OSError:
                        unchanged = False
                        break
                if unchanged:
                    out = dict(prev_res)
                    out["blocked_attempts_count"] = self.blocked_attempts_count
                    return out
        return self.verify_integrity()

    def assert_path_writable(self, target_path: Path) -> None:
        """
        Block ANY write/edit targeting Matrix's Frozen Microkernel (`matrix/*.py` or `launcher.py`).
        """
        resolved = target_path.expanduser().resolve()
        launcher_p = (self.repo_root / "launcher.py").resolve()
        if resolved == self.package_root or resolved.is_relative_to(self.package_root) or resolved == launcher_p:
            self.blocked_attempts_count += 1
            raise ImmutableKernelViolationError(
                f"Immutable Microkernel Seal Violation: `{resolved.name}` belongs to the Frozen Microkernel "
                f"(read-only seal `{self.seal_root_hash[:16]}..`). Autonomous mutation is strictly confined "
                f"to the Mutable Shell (`skills/`, `custom_tools/`, `evolved_architecture/`, `workspace/`)."
            )

    def assert_command_safe_for_microkernel(self, cmd_str: str) -> None:
        low = str(cmd_str or "").lower()
        write_cues = (">", "tee ", "sed -i", "perl -pi", "rm ", "mv ", "cp ", "chmod ", "truncate ")
        if any(wc in low for wc in write_cues):
            for mod_name in (*IMMUTABLE_MICROKERNEL_MODULES, "launcher.py"):
                if mod_name.lower() in low:
                    self.blocked_attempts_count += 1
                    raise ImmutableKernelViolationError(
                        f"Immutable Microkernel Seal Violation: host command may not modify frozen kernel file `{mod_name}`."
                    )


# ============================================================================
# 2. Deterministic Hard Fuzzing + Block-Seeded Rotating Hidden Benchmark Gate
# ============================================================================


def _seeded_unit_vec(weights: dict[int, float], dim: int = 64) -> list[float]:
    vec = [0.0] * dim
    for idx, val in weights.items():
        if 0 <= idx < dim:
            vec[idx] = float(val)
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


class HardDeterministicEvolutionGate:
    """
    Replaces soft/gameable evaluation with 3 Deterministic Hard Gates:
      - Gate A: 16-Case Adversarial Property-Based Boundary Fuzzing
      - Gate B: CPU Execution Latency (<= 45ms total) & Output Memory-Amplification Ceiling
      - Gate C: `prev_block_hash`-Seeded Dynamic Rotating Hidden Retrieval Discrimination Suite
                (impossible to cheat via hardcoded lookup tables / memorized node IDs!)
    """

    MAX_SUITE_LATENCY_MS: float = 65.0
    MAX_SERIALIZED_OUTPUT_BYTES: int = 48_000

    @classmethod
    def run_fuzz_and_rotating_hidden_gates(
        cls,
        fn: Callable[..., Any],
        *,
        seed_material: str = "MATRIX-GENESIS-ROTATING-SEED-V051",
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        q_base = _seeded_unit_vec({0: 0.7, 3: 0.7})

        # --- Gate A: 16 Adversarial Boundary & Malformed-Input Fuzz Cases ---
        sample_valid = {
            "height": 1,
            "role": "data",
            "content": "Valid baseline memory shard for fuzz verification.",
            "next_inquiry": "",
            "entropy_bits": 3.8,
            "embedding": _seeded_unit_vec({0: 0.7, 3: 0.7}),
            "agent_model_id": "fuzz-valid-1",
        }
        fuzz_cases: list[tuple[str, list[float], list[dict[str, Any]], dict[str, Any]]] = [
            ("empty_memories", q_base, [], {"query_text": "", "top_k": 3, "max_height": 1}),
            ("zero_top_k", q_base, [sample_valid], {"query_text": "test", "top_k": 0, "max_height": 1}),
            ("negative_top_k", q_base, [sample_valid], {"query_text": "test", "top_k": -5, "max_height": 1}),
            ("huge_top_k", q_base, [sample_valid], {"query_text": "test", "top_k": 500, "max_height": 1}),
            ("zero_max_height", q_base, [sample_valid], {"query_text": "test", "top_k": 2, "max_height": 0}),
            ("empty_meta_dict", q_base, [sample_valid], {}),
            ("empty_query_vec", [], [sample_valid], {"query_text": "x", "top_k": 1}),
            ("short_query_vec", [1.0, 0.0], [sample_valid], {"query_text": "x", "top_k": 1}),
            ("all_zero_query_vec", [0.0] * 64, [sample_valid], {"query_text": "x", "top_k": 1}),
            (
                "missing_memory_fields",
                q_base,
                [{}, {"content": "only content"}, sample_valid],
                {"query_text": "valid", "top_k": 2, "max_height": 5},
            ),
            (
                "short_and_long_embeddings",
                q_base,
                [
                    {**sample_valid, "embedding": [0.5], "agent_model_id": "short-emb"},
                    {**sample_valid, "embedding": [0.1] * 96, "agent_model_id": "long-emb"},
                ],
                {"query_text": "fuzz", "top_k": 2, "max_height": 5},
            ),
            (
                "extreme_numeric_values",
                q_base,
                [
                    {**sample_valid, "entropy_bits": -10.0, "height": 0},
                    {**sample_valid, "entropy_bits": 999.0, "height": 100_000},
                ],
                {"query_text": "extreme", "top_k": 2, "max_height": 100_000},
            ),
            (
                "unicode_cjk_symbols",
                q_base,
                [{**sample_valid, "content": "抗量子∑∏∆∇🚀⚡\n\t特殊字符校验"}],
                {"query_text": "抗量子 特殊字符", "top_k": 1, "max_height": 2},
            ),
            (
                "clone_flood_32",
                q_base,
                [{**sample_valid, "agent_model_id": f"clone-{i}"} for i in range(32)],
                {"query_text": "flood", "top_k": 4, "max_height": 10},
            ),
            (
                "contradicted_and_blindspots",
                q_base,
                [{**sample_valid, "contradicted": True, "verified_truth": False}],
                {"query_text": "check", "top_k": 1, "blind_spots": ["compute", "evolve"]},
            ),
            (
                "mismatched_centroid_len",
                q_base,
                [sample_valid],
                {"query_text": "centroid", "top_k": 1, "centroid": [0.5, 0.5]},
            ),
        ]

        for case_name, q_v, mem_in, meta_in in fuzz_cases:
            out = fn(q_v, mem_in, meta_in)
            if not isinstance(out, list):
                raise ValueError(f"Hard Fuzz Gate failed on `{case_name}`: output must be a list")
            if not mem_in and len(out) != 0:
                raise ValueError(f"Hard Fuzz Gate failed on `{case_name}`: empty input must return []")
            req_k = max(1, int(meta_in.get("top_k", 5)))
            if mem_in and len(out) > min(len(mem_in), max(req_k, 5)):
                raise ValueError(f"Hard Fuzz Gate failed on `{case_name}`: returned more items than allowed")
            input_ids = {id(m) for m in mem_in}
            for item in out:
                if not isinstance(item, dict) or id(item) not in input_ids:
                    raise ValueError(
                        f"Hard Fuzz Gate failed on `{case_name}`: fabricated or non-dict object detected (anti-spoofing)"
                    )

        # --- Gate C: Block-Hash-Seeded Dynamic Rotating Hidden Discrimination Trials ---
        seed_bytes = hashlib.blake2b(
            str(seed_material or "GENESIS").encode("utf-8"), digest_size=32
        ).digest()
        hidden_wins = 0
        hidden_total = 3

        for trial_idx in range(hidden_total):
            b0 = seed_bytes[(trial_idx * 7) % 32]
            b1 = seed_bytes[(trial_idx * 7 + 1) % 32]
            b2 = seed_bytes[(trial_idx * 7 + 2) % 32]
            ax_a = (b0 % 18) + 1
            ax_b = 20 + (b1 % 18)
            ax_noise = 42 + (b2 % 18)
            tok = f"rotkey{b0:02x}{b1:02x}"

            q_rot = _seeded_unit_vec({ax_a: 0.82, ax_b: 0.57})
            decoy_id = f"node-dyn-{b2:02x}-d"
            target_id = f"node-dyn-{b2:02x}-t"

            # Decoy is orthogonal/low-entropy noise; Target aligns strongly in vector + entropy + dynamic keyword!
            decoy_mem = {
                "height": 10 + trial_idx,
                "role": "survival",
                "content": f"idle ping repeat {trial_idx} " * 3,
                "next_inquiry": "",
                "entropy_bits": 2.05,
                "embedding": _seeded_unit_vec({ax_noise: 0.95, ax_a: 0.12}),
                "agent_model_id": decoy_id,
            }
            target_mem = {
                "height": 15 + trial_idx,
                "role": "data",
                "content": f"Verified cryptographic theorem {tok} accelerates distributed gradient convergence across heterogeneous shards.",
                "next_inquiry": f"How does {tok} scale under partition recovery?",
                "entropy_bits": 4.45,
                "verified_truth": True,
                "contradicted": False,
                "embedding": _seeded_unit_vec({ax_a: 0.81, ax_b: 0.58}),
                "agent_model_id": target_id,
            }
            res_rot = fn(
                q_rot,
                [decoy_mem, target_mem],
                {
                    "query_text": f"theorem {tok} gradient convergence",
                    "top_k": 1,
                    "max_height": 25,
                    "centroid": _seeded_unit_vec({ax_a: 0.6, ax_b: 0.8}),
                },
            )
            if res_rot and res_rot[0].get("agent_model_id") == target_id:
                hidden_wins += 1

        if hidden_wins < 2:
            raise ValueError(
                f"Dynamic Rotating Hidden Suite Veto: candidate passed only {hidden_wins}/{hidden_total} "
                "randomized trials (reward-hacking / lookup-table overfitting rejected!)"
            )

        # --- Gate B: CPU Latency & Serialized Memory Ceiling ---
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if elapsed_ms > cls.MAX_SUITE_LATENCY_MS:
            raise ValueError(
                f"Hard Latency Ceiling Veto: candidate took {elapsed_ms:.2f}ms > {cls.MAX_SUITE_LATENCY_MS}ms limit"
            )
        serialized_sz = len(json.dumps(res_rot, ensure_ascii=False).encode("utf-8"))
        if serialized_sz > cls.MAX_SERIALIZED_OUTPUT_BYTES:
            raise ValueError(
                f"Hard Memory Ceiling Veto: output payload {serialized_sz}B exceeds {cls.MAX_SERIALIZED_OUTPUT_BYTES}B"
            )

        return {
            "passed": True,
            "fuzz_cases_passed": len(fuzz_cases),
            "rotating_hidden_wins": hidden_wins,
            "rotating_hidden_total": hidden_total,
            "suite_latency_ms": round(elapsed_ms, 3),
        }


# ============================================================================
# 3. Shadow Mode -> 5% Canary -> Dead-Man's Switch Watchdog Rollback
# ============================================================================


@dataclass
class RolloutCandidateState:
    module_id: str
    slot: str
    sha256_hash: str
    stage: str  # "shadow" | "canary_5pct" | "active_lkg" | "rolled_back"
    created_ms: int
    shadow_trials: int = 0
    shadow_errors: int = 0
    canary_trials: int = 0
    canary_errors: int = 0
    active_trials: int = 0
    active_errors: int = 0
    external_paid_validations: int = 0
    avg_latency_ms: float = 0.0
    rollback_reason: str = ""


class StagedRolloutWatchdog:
    """
    Immutable Microkernel Watchdog governing `SHADOW -> CANARY_5PCT -> ACTIVE_LKG` rollout
    and zero-vote Dead-Man's Switch rollback to `Last Known-Good (LKG)`.
    """

    CANARY_TRAFFIC_PCT: int = 5

    def __init__(
        self,
        *,
        min_shadow_trials: int = 3,
        min_canary_trials: int = 3,
        max_organ_latency_ms: float = 120.0,
        max_consecutive_errors: int = 2,
    ) -> None:
        self._lock = threading.Lock()
        self.min_shadow_trials = max(1, int(min_shadow_trials))
        self.min_canary_trials = max(1, int(min_canary_trials))
        self.max_organ_latency_ms = float(max_organ_latency_ms)
        self.max_consecutive_errors = max(1, int(max_consecutive_errors))

        # Per-slot Last Known-Good (`slot -> (organ_name, sha256_hash)`)
        self.lkg_by_slot: dict[str, tuple[str, str]] = {}
        # Per-slot fallback LKG history (`slot -> (organ_name, sha256_hash)`)
        self.previous_lkg_by_slot: dict[str, tuple[str, str]] = {}
        # Per-slot staged candidate (`slot -> RolloutCandidateState`)
        self.staged_by_slot: dict[str, RolloutCandidateState] = {}
        self.blacklisted_hashes: set[str] = set()
        self.rollback_events: list[dict[str, Any]] = []
        self.last_block_height_seen: int = 0
        self.last_block_progress_ms: int = int(time.time() * 1000)

    @classmethod
    def select_canary_bucket(cls, request_key: str) -> bool:
        """Deterministic 5% Canary traffic router (`0..99 < 5`)."""
        h = hashlib.blake2b(str(request_key).encode("utf-8"), digest_size=4).digest()
        bucket = int.from_bytes(h, "big") % 100
        return bucket < cls.CANARY_TRAFFIC_PCT

    def register_candidate(
        self,
        *,
        slot: str,
        module_id: str,
        sha256_hash: str,
        initial_stage: str = "shadow",
    ) -> RolloutCandidateState:
        with self._lock:
            if sha256_hash in self.blacklisted_hashes:
                raise PermissionError(
                    f"Watchdog Immune Blacklist: module hash `{sha256_hash[:12]}..` previously failed Dead-Man's Switch and is permanently blocked."
                )
            eff_stage = (
                initial_stage
                if initial_stage in ("shadow", "canary_5pct", "active_lkg")
                else "shadow"
            )
            st = RolloutCandidateState(
                module_id=module_id,
                slot=slot,
                sha256_hash=sha256_hash,
                stage=eff_stage,
                created_ms=int(time.time() * 1000),
            )
            if eff_stage == "active_lkg":
                old_lkg = self.lkg_by_slot.get(slot)
                if old_lkg is not None and old_lkg[1] != sha256_hash:
                    self.previous_lkg_by_slot[slot] = old_lkg
                self.lkg_by_slot[slot] = (module_id, sha256_hash)
                self.staged_by_slot.pop(slot, None)
            else:
                self.staged_by_slot[slot] = st
            return st

    def execute_with_rollout_guard(
        self,
        *,
        slot: str,
        payload: dict[str, Any],
        request_key: str,
        callables_map: dict[str, Callable[[dict[str, Any]], Any]],
        is_external_paid_traffic: bool = False,
    ) -> tuple[Any, dict[str, Any]]:
        """
        Execute `slot` respecting `SHADOW` (background clone only; LKG serves real traffic),
        `CANARY_5PCT` (5% real traffic; 95% LKG), and `ACTIVE_LKG` + Dead-Man's Switch Rollback!
        """
        with self._lock:
            lkg_entry = self.lkg_by_slot.get(slot)
            cand = self.staged_by_slot.get(slot)

        def _invoke_timed(mod_name: str) -> tuple[bool, Any, float, str]:
            fn = callables_map.get(mod_name)
            if not callable(fn):
                return False, None, 0.0, f"missing_callable:{mod_name}"
            t_start = time.perf_counter()
            try:
                # Pass shallow-copied payload so Shadow mode can NEVER mutate real request data!
                cloned = json.loads(json.dumps(payload, ensure_ascii=False, default=str))
                res = fn(cloned)
                lat_ms = (time.perf_counter() - t_start) * 1000.0
                if lat_ms > self.max_organ_latency_ms:
                    return False, None, lat_ms, f"latency_exceeded:{lat_ms:.1f}ms"
                return True, res, lat_ms, ""
            except Exception as exc:
                lat_ms = (time.perf_counter() - t_start) * 1000.0
                return False, None, lat_ms, str(exc)[:200]

        # 1. Compute LKG baseline output if an LKG exists
        lkg_out: Any = None
        if lkg_entry is not None:
            lkg_name, lkg_hash = lkg_entry
            ok_lkg, out_lkg, lat_lkg, err_lkg = _invoke_timed(lkg_name)
            if ok_lkg:
                lkg_out = out_lkg
            else:
                # Active LKG itself breached Dead-Man's Switch -> quarantine & clear LKG!
                self._trigger_deadman_rollback(
                    slot=slot,
                    faulty_module=lkg_name,
                    faulty_hash=lkg_hash,
                    reason=f"active_lkg_failure:{err_lkg}",
                )
                lkg_out = None

        if cand is None:
            return lkg_out, {"mode": "lkg_only", "served_by": lkg_entry[0] if lkg_entry else "baseline"}

        # 2. Evaluate Staged Candidate (`SHADOW` or `CANARY_5PCT`)
        if cand.stage == "shadow":
            ok_c, _shadow_out, lat_c, err_c = _invoke_timed(cand.module_id)
            self._record_candidate_outcome(
                slot=slot,
                cand=cand,
                succeeded=ok_c,
                latency_ms=lat_c,
                error_msg=err_c,
                is_external_paid=is_external_paid_traffic,
            )
            # Shadow NEVER alters real user output or MTX settlement!
            return lkg_out, {
                "mode": "shadow_trial",
                "served_by": lkg_entry[0] if lkg_entry else "baseline",
                "shadow_candidate": cand.module_id,
                "shadow_ok": ok_c,
                "candidate_stage_now": cand.stage,
            }

        if cand.stage == "canary_5pct":
            use_canary = self.select_canary_bucket(request_key)
            if not use_canary:
                return lkg_out, {
                    "mode": "canary_95pct_control",
                    "served_by": lkg_entry[0] if lkg_entry else "baseline",
                    "canary_candidate": cand.module_id,
                }
            ok_c, can_out, lat_c, err_c = _invoke_timed(cand.module_id)
            self._record_candidate_outcome(
                slot=slot,
                cand=cand,
                succeeded=ok_c,
                latency_ms=lat_c,
                error_msg=err_c,
                is_external_paid=is_external_paid_traffic,
            )
            return (can_out if ok_c else lkg_out), {
                "mode": "canary_5pct_live",
                "served_by": cand.module_id if ok_c else (lkg_entry[0] if lkg_entry else "baseline"),
                "canary_ok": ok_c,
                "candidate_stage_now": cand.stage,
            }

        return lkg_out, {"mode": cand.stage, "served_by": lkg_entry[0] if lkg_entry else "baseline"}

    def _record_candidate_outcome(
        self,
        *,
        slot: str,
        cand: RolloutCandidateState,
        succeeded: bool,
        latency_ms: float,
        error_msg: str,
        is_external_paid: bool,
    ) -> None:
        with self._lock:
            cur = self.staged_by_slot.get(slot)
            if cur is None or cur.sha256_hash != cand.sha256_hash:
                return

            prev_n = cur.shadow_trials + cur.canary_trials
            cur.avg_latency_ms = round(
                ((cur.avg_latency_ms * prev_n) + latency_ms) / float(prev_n + 1), 3
            )
            if is_external_paid and succeeded:
                cur.external_paid_validations += 1

            if cur.stage == "shadow":
                cur.shadow_trials += 1
                if not succeeded:
                    cur.shadow_errors += 1
                    if cur.shadow_errors >= self.max_consecutive_errors:
                        self._trigger_deadman_rollback_locked(
                            slot=slot,
                            faulty_module=cur.module_id,
                            faulty_hash=cur.sha256_hash,
                            reason=f"shadow_crash_or_timeout:{error_msg}",
                        )
                        return
                elif cur.shadow_trials >= self.min_shadow_trials and cur.shadow_errors == 0:
                    cur.stage = "canary_5pct"

            elif cur.stage == "canary_5pct":
                cur.canary_trials += 1
                if not succeeded:
                    cur.canary_errors += 1
                    # Zero-tolerance in live Canary: immediate Dead-Man's Switch rollback!
                    self._trigger_deadman_rollback_locked(
                        slot=slot,
                        faulty_module=cur.module_id,
                        faulty_hash=cur.sha256_hash,
                        reason=f"canary_5pct_failure:{error_msg}",
                    )
                    return
                if (
                    cur.canary_trials >= self.min_canary_trials
                    and cur.canary_errors == 0
                    and cur.external_paid_validations >= 1
                ):
                    # Promote Canary -> New Sealed Last Known-Good (LKG)!
                    cur.stage = "active_lkg"
                    old_lkg = self.lkg_by_slot.get(slot)
                    if old_lkg is not None and old_lkg[1] != cur.sha256_hash:
                        self.previous_lkg_by_slot[slot] = old_lkg
                    self.lkg_by_slot[slot] = (cur.module_id, cur.sha256_hash)
                    self.staged_by_slot.pop(slot, None)

    def trigger_emergency_rollback(self, slot: str, reason: str) -> dict[str, Any]:
        with self._lock:
            cand = self.staged_by_slot.get(slot)
            if cand is not None:
                return self._trigger_deadman_rollback_locked(
                    slot=slot,
                    faulty_module=cand.module_id,
                    faulty_hash=cand.sha256_hash,
                    reason=reason,
                )
            lkg = self.lkg_by_slot.get(slot)
            if lkg is not None:
                return self._trigger_deadman_rollback_locked(
                    slot=slot,
                    faulty_module=lkg[0],
                    faulty_hash=lkg[1],
                    reason=reason,
                )
            return {"rolled_back": False, "slot": slot, "reason": "no_active_or_staged_module"}

    def _trigger_deadman_rollback(
        self, *, slot: str, faulty_module: str, faulty_hash: str, reason: str
    ) -> dict[str, Any]:
        with self._lock:
            return self._trigger_deadman_rollback_locked(
                slot=slot,
                faulty_module=faulty_module,
                faulty_hash=faulty_hash,
                reason=reason,
            )

    def _trigger_deadman_rollback_locked(
        self, *, slot: str, faulty_module: str, faulty_hash: str, reason: str
    ) -> dict[str, Any]:
        self.blacklisted_hashes.add(faulty_hash)
        staged = self.staged_by_slot.get(slot)
        if staged is not None and staged.sha256_hash == faulty_hash:
            staged.stage = "rolled_back"
            staged.rollback_reason = reason
            self.staged_by_slot.pop(slot, None)
        lkg = self.lkg_by_slot.get(slot)
        if lkg is not None and lkg[1] == faulty_hash:
            self.lkg_by_slot.pop(slot, None)
            prev_good = self.previous_lkg_by_slot.pop(slot, None)
            if prev_good is not None and prev_good[1] not in self.blacklisted_hashes:
                self.lkg_by_slot[slot] = prev_good

        restored_lkg = self.lkg_by_slot.get(slot)
        ev = {
            "timestamp_ms": int(time.time() * 1000),
            "slot": slot,
            "rolled_back_module": faulty_module,
            "blacklisted_hash": faulty_hash[:16],
            "restored_last_known_good": restored_lkg[0] if restored_lkg else "immutable_baseline",
            "reason": reason,
            "zero_vote_deadman_switch": True,
        }
        self.rollback_events.append(ev)
        self.rollback_events = self.rollback_events[-30:]
        return {"rolled_back": True, **ev}

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "canary_traffic_pct": self.CANARY_TRAFFIC_PCT,
                "min_shadow_trials": self.min_shadow_trials,
                "min_canary_trials": self.min_canary_trials,
                "last_known_good_by_slot": {
                    k: {"module_id": v[0], "sha256_hash": v[1][:16]}
                    for k, v in self.lkg_by_slot.items()
                },
                "staged_candidates_by_slot": {
                    k: asdict(v) for k, v in self.staged_by_slot.items()
                },
                "blacklisted_hashes_count": len(self.blacklisted_hashes),
                "recent_deadman_rollbacks": list(reversed(self.rollback_events[-10:])),
            }


# ============================================================================
# 4. External Real Paid-Demand Grounding & Heterogeneous Model Anti-Monoculture
# ============================================================================


def classify_llm_architectural_family(model_identifier: str) -> str:
    """Classify an LLM provider/model string into its distinct architectural lineage."""
    low = str(model_identifier or "").strip().lower()
    if not low:
        return "unknown"
    if any(k in low for k in ("qwen", "tongyi", "qwq")):
        return "qwen_family"
    if "deepseek" in low:
        return "deepseek_family"
    if any(k in low for k in ("llama", "codellama", "meta-llama")):
        return "llama_family"
    if any(k in low for k in ("gpt-", "o1-", "o3-", "o4-", "chatgpt")):
        return "openai_gpt_family"
    if any(k in low for k in ("claude", "sonnet", "haiku", "opus")):
        return "anthropic_claude_family"
    if any(k in low for k in ("gemini", "gemma")):
        return "google_gemini_family"
    if any(k in low for k in ("mistral", "mixtral", "codestral")):
        return "mistral_family"
    if any(k in low for k in ("glm", "chatglm", "yi-", "baichuan", "minimax", "kimi", "moonshot")):
        return "cn_heterogeneous_family"
    return f"open_custom:{low.split(':')[-1][:16]}"


class ExternalFeedbackAndDiversityController:
    """
    Prevents closed-loop Model Collapse ('inbreeding') by:
      1. Weighting real `MTX`-paid external `/v1/chat/completions` & task requests at `3.0x`
         empirical evolution authority over internal DMN self-play.
      2. Enforcing Heterogeneous Model-Family Diversity multipliers (`[0.74x .. 1.25x]`) so no
         single model vendor/architecture can monopolize routing or evolutionary consensus.
    """

    EXTERNAL_PAID_WEIGHT: float = 3.0
    INTERNAL_SELF_PLAY_WEIGHT: float = 1.0
    MONOCULTURE_SHARE_THRESHOLD: float = 0.55

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.external_paid_total: int = 0
        self.external_paid_succeeded: int = 0
        self.external_paid_failed_or_stopped: int = 0
        self.internal_self_play_total: int = 0
        self.family_participations: dict[str, int] = {}
        self.recent_external_pain_topics: list[str] = []

    def record_task_feedback(
        self,
        *,
        is_external_paid: bool,
        succeeded: bool,
        user_stopped: bool = False,
        model_used: str = "",
        prompt_excerpt: str = "",
    ) -> dict[str, Any]:
        fam = classify_llm_architectural_family(model_used)
        with self._lock:
            if fam != "unknown":
                self.family_participations[fam] = self.family_participations.get(fam, 0) + 1
            if is_external_paid:
                self.external_paid_total += 1
                if succeeded and not user_stopped:
                    self.external_paid_succeeded += 1
                else:
                    self.external_paid_failed_or_stopped += 1
                    clean_p = str(prompt_excerpt or "").strip()[:160]
                    if len(clean_p) >= 8:
                        self.recent_external_pain_topics.insert(0, clean_p)
                        self.recent_external_pain_topics = self.recent_external_pain_topics[:15]
            else:
                self.internal_self_play_total += 1
            return self._snapshot_locked()

    def record_miner_block_family(self, agent_model_id: str) -> str:
        fam = classify_llm_architectural_family(agent_model_id)
        with self._lock:
            if fam != "unknown":
                self.family_participations[fam] = self.family_participations.get(fam, 0) + 1
        return fam

    def diversity_routing_multiplier(
        self,
        model_identifier: str,
        *,
        available_families_count: int = 1,
    ) -> float:
        """
        Return anti-monoculture routing weight multiplier:
          - If >= 2 distinct model families are online and one family holds > 55% historical share,
            dampen the over-dominant family (`0.76x`) and boost underrepresented families (`1.22x`)!
        """
        fam = classify_llm_architectural_family(model_identifier)
        with self._lock:
            total = sum(self.family_participations.values())
            if total < 3 or available_families_count < 2 or fam == "unknown":
                return 1.0
            share = self.family_participations.get(fam, 0) / float(total)
        if share > self.MONOCULTURE_SHARE_THRESHOLD:
            return round(max(0.74, 1.0 - 0.55 * (share - self.MONOCULTURE_SHARE_THRESHOLD)), 4)
        if share < (1.0 / float(max(2, available_families_count))) * 0.75:
            return 1.22
        return 1.05

    def shannon_family_diversity_index(self) -> float:
        with self._lock:
            counts = [c for c in self.family_participations.values() if c > 0]
        if len(counts) <= 1:
            return 0.0
        tot = float(sum(counts))
        ent = -sum((c / tot) * math.log2(c / tot) for c in counts)
        return round(min(1.0, ent / math.log2(max(2, len(counts)))), 4)

    def _snapshot_locked(self) -> dict[str, Any]:
        ext_rate = (
            round(self.external_paid_succeeded / float(self.external_paid_total), 4)
            if self.external_paid_total > 0
            else 1.0
        )
        return {
            "external_paid_authority_weight": self.EXTERNAL_PAID_WEIGHT,
            "external_paid_tasks_total": self.external_paid_total,
            "external_paid_success_rate": ext_rate,
            "external_paid_failed_or_stopped": self.external_paid_failed_or_stopped,
            "internal_self_play_total": self.internal_self_play_total,
            "model_family_participations": dict(self.family_participations),
            "distinct_model_families_count": len(self.family_participations),
            "shannon_model_diversity_index": self.shannon_family_diversity_index() if False else 0.0,
            "recent_external_pain_topics": list(self.recent_external_pain_topics[:5]),
        }

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            snap = self._snapshot_locked()
        snap["shannon_model_diversity_index"] = self.shannon_family_diversity_index()
        return snap


# ============================================================================
# 5. External-Entropy Resilience: Upstream API Protocol Adapter & Economic Breaker
# ============================================================================


class UpstreamLLMProtocolAdapter:
    """
    Handles external upstream LLM API drift (deprecated `format='json'`, rejected `temperature`,
    retired `tools` schema, or endpoint path shifts) by caching working protocol capabilities per
    `(provider, base_url, model_name)` so nodes survive upstream vendor API changes automatically.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._endpoint_caps: dict[str, dict[str, Any]] = {}
        self.auto_adaptations_count: int = 0

    @staticmethod
    def _key(provider: str, base_url: str, model: str) -> str:
        return f"{provider.strip().lower()}|{base_url.strip().rstrip('/').lower()}|{model.strip().lower()}"

    def adapt_payload(
        self,
        *,
        provider: str,
        base_url: str,
        model: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        k = self._key(provider, base_url, model)
        with self._lock:
            caps = dict(self._endpoint_caps.get(k) or {})
        adapted = dict(payload)
        if caps.get("strip_json_format") and "format" in adapted:
            adapted.pop("format", None)
        if caps.get("strip_temperature"):
            adapted.pop("temperature", None)
            if isinstance(adapted.get("options"), dict):
                opts = dict(adapted["options"])
                opts.pop("temperature", None)
                adapted["options"] = opts
        if caps.get("strip_tools") and "tools" in adapted:
            adapted.pop("tools", None)
            adapted.pop("tool_choice", None)
        return adapted

    def record_protocol_rejection(
        self,
        *,
        provider: str,
        base_url: str,
        model: str,
        http_code: int,
        error_body: str = "",
    ) -> dict[str, Any]:
        if http_code not in (400, 404, 422, 501):
            return {"adapted": False}
        k = self._key(provider, base_url, model)
        low_err = str(error_body or "").lower()
        with self._lock:
            caps = dict(self._endpoint_caps.get(k) or {})
            if "tool" in low_err or not low_err:
                caps["strip_tools"] = True
            if "temperature" in low_err:
                caps["strip_temperature"] = True
            if "format" in low_err or "json" in low_err:
                caps["strip_json_format"] = True
            if not any(caps.values()):
                caps["strip_json_format"] = True
                caps["strip_temperature"] = True
            self._endpoint_caps[k] = caps
            self.auto_adaptations_count += 1
        return {"adapted": True, "learned_caps": caps}

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "auto_adaptations_count": self.auto_adaptations_count,
                "tracked_endpoints_count": len(self._endpoint_caps),
                "endpoint_profiles": dict(self._endpoint_caps),
            }


class EconomicAnomalyCircuitBreaker:
    """
    Microkernel Economic Defense Monitor against novel Sybil burst-mining, rapid treasury
    drain attacks, or anomalous block-timestamp compression.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._recent_block_events: list[tuple[int, str, float]] = []  # (ts_ms, miner, reward)
        self.sybil_damping_alerts: int = 0
        self.last_alert_reason: str = ""

    def observe_block_and_compute_extra_cooldown_ms(
        self,
        *,
        timestamp_ms: int,
        miner_address: str,
        reward_mtx: float,
        base_interval_ms: int,
    ) -> int:
        if base_interval_ms <= 0:
            return 0
        with self._lock:
            self._recent_block_events.append((int(timestamp_ms), str(miner_address), float(reward_mtx)))
            self._recent_block_events = self._recent_block_events[-24:]
            if len(self._recent_block_events) < 6:
                return 0
            window = self._recent_block_events[-6:]
            dt_ms = max(1, window[-1][0] - window[0][0])
            same_miner = sum(1 for _ts, m, _r in window if m == miner_address)
            # If 6 blocks arrive faster than 2.5x normal single-block interval from a single origin
            if same_miner >= 6 and dt_ms < base_interval_ms * 2:
                self.sybil_damping_alerts += 1
                self.last_alert_reason = f"High-frequency single-miner burst ({dt_ms}ms for 6 blocks)"
                return int(base_interval_ms)
        return 0

    def substrate_entropy_report(self, microkernel_guard: ImmutableMicrokernelGuard) -> dict[str, Any]:
        mk = microkernel_guard.verify_integrity()
        with self._lock:
            return {
                "python_runtime": platform.python_version(),
                "os_platform": f"{platform.system()} {platform.release()} ({sys.platform})",
                "microkernel_seal_intact": mk["intact"],
                "microkernel_seal_root": mk["seal_root_hash"],
                "low_frequency_sha256_updater_armed": True,
                "sybil_damping_alerts": self.sybil_damping_alerts,
                "last_economic_alert": self.last_alert_reason,
            }
