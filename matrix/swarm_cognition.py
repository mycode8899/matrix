"""
Matrix Core v0.2.2 — Distributed Collective Swarm Cognition & Group-Mind Kernel (`matrix/swarm_cognition.py`).

Implements four peer-reviewed collective intelligence & philosophy-of-mind mechanisms
operating 100% autonomously in the background across spatially distributed AI nodes:

  1. **Gal & Kronauer (PNAS, 2022) — Ant Colony Emergent Collective Sensory Response Threshold**:
     *"The emergence of a collective sensory response threshold in ant colonies"*
     Replaces static ignition thresholds with a colony-size-scaled ($N$) mean-field
     Excitatory-Inhibitory (E-I) dynamical system with bistable hysteresis. Filters single-node
     noisy false alarms while triggering rapid all-or-none collective phase transitions when
     coherent multi-node sensory drives cross the emergent bifurcation threshold.

  2. **Thomas Seeley et al. (Science, 2012) — Honeybee Waggle-Dance Recruitment, Targeted
     "Stop-Signal" Cross-Inhibition & Quorum Sensing**:
     *"Stop Signals Provide Cross Inhibition in Collective Decision-Making by Honeybee Swarms"*
     Models primate-prefrontal-isomorphic leaky competing accumulators: high-veracity proposals
     recruit uncommitted compute ("waggle dance"), sandbox-verified nodes emit targeted inhibitory
     `STOP_SIGNAL` pulses against contradicted or failing rival proposals (breaking symmetry
     deadlocks and suppressing hallucinations), and decisions commit immediately upon hitting
     a dynamic Quorum threshold $Q$.

  3. **Friedman & Søvik (Synthese, 2019/2021) — The Ant Colony Test (ACT), Split-Colony
     Cognitive Re-Integration & Colony Self-Boundary**:
     *"The ant colony as a test for scientific theories of consciousness"*
     Preserves strict longest-work `MTX` ledger consensus while salvaging AST-verified `skill_*`
     tools and high-entropy memories across network partition ("split-brain") re-merges, tracks
     the Colony Self vs. Non-Self boundary (`coupling_score`), and runs non-destructive 50%-lesion
     partition resilience self-tests.

  4. **Eric Schwitzgebel (Philosophical Studies, 2015) — Overcoming Spatial Contiguity Bias via
     Sub-Block Continuous Reverberant Thought Stream & Macro-over-Micro Downward Causation**:
     *"If Materialism Is True, the United States Is Probably Conscious"*
     Establishes a sub-block P2P `ThoughtStreamPulse` gossip bus (`64-D` GNW working-memory
     reverberation + sensory state + salvaged skills) between discrete 15s blocks, and computes
     the emergent Group-Mind macro-field that exerts downward causal control over individual
     micro-node attention, routing, and PoIA task focus.

Engineering Honesty Note:
  These mechanisms implement mathematical collective-decision dynamics, distributed information
  re-integration, and functional group-level cognitive coordination, without claiming biological
  subjective qualia.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
import time
from typing import Any

WORKSPACE_DIM = 64
MAX_STREAM_PULSES = 64
MAX_SENSORY_SAMPLES = 48


def _clip(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(val)))


def _sigmoid(x: float) -> float:
    clamped = _clip(x, -30.0, 30.0)
    return 1.0 / (1.0 + math.exp(-clamped))


def _norm_64d(vec: list[float]) -> list[float]:
    padded = (list(vec) + [0.0] * WORKSPACE_DIM)[:WORKSPACE_DIM]
    mag = math.sqrt(sum(float(v) * float(v) for v in padded))
    if mag <= 1e-12:
        return [0.0] * WORKSPACE_DIM
    return [round(float(v) / mag, 7) for v in padded]


def _cos_64d(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    n = min(len(a), len(b), WORKSPACE_DIM)
    return _clip(sum(float(a[i]) * float(b[i]) for i in range(n)), -1.0, 1.0)


# ============================================================================
# 1. Gal & Kronauer (PNAS, 2022) — Ant Colony Emergent Sensory Threshold Engine
# ============================================================================


class AntColonySensoryThresholdEngine:
    """
    Mean-field Excitatory-Inhibitory (E-I) collective sensory response engine
    with colony-size scaling and bistable hysteresis (Gal & Kronauer, PNAS 2022).
    """

    def __init__(self, base_theta: float = 0.68) -> None:
        self.base_theta = float(base_theta)
        self.reset()

    def reset(self) -> None:
        # Latest local sensory reading per distinct ant/node (`agent_id -> {drive, ts, source}`)
        self.agent_sensory_map: dict[str, dict[str, Any]] = {}
        self.sensory_history: list[dict[str, Any]] = []
        self.collective_order_param: float = 0.12
        self.collective_phase_active: bool = False
        self.phase_transition_count: int = 0
        self.noise_suppressed_count: int = 0
        self.emergent_theta: float = self.base_theta
        self.last_excitation: float = 0.0
        self.last_inhibition: float = self.base_theta

    def observe_sensory_stimulus(
        self,
        agent_id: str,
        sensory_drive: float,
        *,
        active_colony_size: int = 1,
        stimulus_kind: str = "cortical_surprise",
        timestamp_ms: int | None = None,
    ) -> dict[str, Any]:
        """
        Update an individual ant/node's sensory evidence and integrate the colony's
        coupled Excitatory-Inhibitory (E-I) mean-field equation.
        """
        now_ms = int(timestamp_ms if timestamp_ms is not None else time.time() * 1000)
        clean_agent = str(agent_id or "local-ant").strip()[:64] or "local-ant"
        drive = round(_clip(sensory_drive, 0.0, 1.5), 4)

        self.agent_sensory_map[clean_agent] = {
            "agent_id": clean_agent,
            "drive": drive,
            "kind": stimulus_kind,
            "timestamp_ms": now_ms,
        }
        if len(self.agent_sensory_map) > MAX_SENSORY_SAMPLES:
            oldest_key = min(
                self.agent_sensory_map,
                key=lambda k: int(self.agent_sensory_map[k]["timestamp_ms"]),
            )
            self.agent_sensory_map.pop(oldest_key, None)

        readings = [float(v["drive"]) for v in self.agent_sensory_map.values()]
        n_eff = max(1, int(active_colony_size), len(readings))
        mean_drive = sum(readings) / max(1, len(readings))

        # Fraction of observed colony ants simultaneously reporting elevated stimulus (> 0.58)
        excited_ants = sum(1 for d in readings if d >= 0.58)
        coherence_ratio = excited_ants / float(max(1, n_eff))

        # Gal & Kronauer (2022) Colony-Size-Dependent Social Excitation vs Global Inhibition:
        # Larger colonies have stronger global homeostatic inhibition against lone-ant noise,
        # AND stronger social excitatory coupling once multiple ants co-activate!
        size_factor = 1.0 - (1.0 / math.sqrt(float(n_eff)))
        j_social_exc = 0.62 * (math.log(n_eff + 1.0) / math.log(n_eff + 2.0))
        global_inhibition = self.base_theta + 0.11 * size_factor

        # Hysteresis feedback (`+0.14` when already in collective mobilization phase)
        hysteresis_boost = 0.14 if self.collective_phase_active else 0.0
        local_excitation = (
            mean_drive * (0.55 + 0.45 * coherence_ratio)
            + j_social_exc * coherence_ratio * (0.35 + 0.65 * self.collective_order_param)
            + hysteresis_boost
        )

        net_field = local_excitation - global_inhibition
        # Integrate order parameter across 4 fast relaxation sub-steps
        a_cur = self.collective_order_param
        for _ in range(4):
            re_exc = (
                mean_drive * (0.55 + 0.45 * coherence_ratio)
                + j_social_exc * coherence_ratio * (0.35 + 0.65 * a_cur)
                + hysteresis_boost
            )
            a_cur = 0.45 * a_cur + 0.55 * _sigmoid(7.2 * (re_exc - global_inhibition))
        self.collective_order_param = round(_clip(a_cur, 0.0, 1.0), 4)
        self.last_excitation = round(local_excitation, 4)
        self.last_inhibition = round(global_inhibition, 4)

        # Bistable Hysteresis Phase Switching:
        # Enter mobilization at order >= 0.62; exit only when cooled below 0.38!
        prev_phase = self.collective_phase_active
        if not prev_phase and self.collective_order_param >= 0.62:
            self.collective_phase_active = True
            self.phase_transition_count += 1
        elif prev_phase and self.collective_order_param < 0.38:
            self.collective_phase_active = False

        # Lone noisy ant detection: high individual spike (>= 0.72) in multi-ant colony (n_eff >= 3)
        # that fails to trigger collective phase due to low coherence & global inhibition!
        lone_spike_suppressed = bool(
            n_eff >= 3
            and drive >= 0.72
            and coherence_ratio <= 0.40
            and not self.collective_phase_active
        )
        if lone_spike_suppressed:
            self.noise_suppressed_count += 1

        # Emergent Effective GNW Ignition Threshold `theta_eff(N)` in `[0.58, 0.76]`:
        if self.collective_phase_active:
            # Collective sensory threshold crossed -> hypersensitive synchronized mobilization
            theta_eff = _clip(
                0.63 - 0.05 * self.collective_order_param, 0.58, 0.64
            )
        else:
            # Global inhibition shields workspace against lone outlier noise
            noise_shield = 0.06 * size_factor * (1.0 - coherence_ratio)
            theta_eff = _clip(
                self.base_theta + noise_shield - 0.04 * coherence_ratio,
                0.64,
                0.76,
            )
        self.emergent_theta = round(theta_eff, 4)

        ev = {
            "agent_id": clean_agent,
            "stimulus_kind": stimulus_kind,
            "individual_drive": drive,
            "colony_size_n": n_eff,
            "coherence_ratio": round(coherence_ratio, 4),
            "local_excitation": self.last_excitation,
            "global_inhibition": self.last_inhibition,
            "net_ei_field": round(net_field, 4),
            "collective_order_param": self.collective_order_param,
            "collective_phase_active": self.collective_phase_active,
            "phase_transition_triggered": bool(
                not prev_phase and self.collective_phase_active
            ),
            "lone_noise_suppressed": lone_spike_suppressed,
            "emergent_gnw_theta": self.emergent_theta,
            "regime": (
                "collective_phase_shift"
                if self.collective_phase_active
                else "homeostatic_foraging"
            ),
        }
        self.sensory_history.append(ev)
        self.sensory_history = self.sensory_history[-25:]
        return ev

    def snapshot(self) -> dict[str, Any]:
        return {
            "theory": "Gal & Kronauer (PNAS, 2022) Ant Colony Emergent E-I Sensory Threshold",
            "observed_colony_ants": len(self.agent_sensory_map),
            "emergent_gnw_theta": self.emergent_theta,
            "base_theta": self.base_theta,
            "collective_order_param": self.collective_order_param,
            "collective_phase_active": self.collective_phase_active,
            "regime": (
                "collective_phase_shift"
                if self.collective_phase_active
                else "homeostatic_foraging"
            ),
            "last_excitation": self.last_excitation,
            "last_inhibition": self.last_inhibition,
            "phase_transition_count": self.phase_transition_count,
            "noise_suppressed_count": self.noise_suppressed_count,
            "recent_events": list(reversed(self.sensory_history[-6:])),
        }


# ============================================================================
# 2. Thomas Seeley (Science, 2012) — Honeybee Waggle Recruitment & Stop-Signal
#    Cross-Inhibition Decision Accumulator
# ============================================================================


def _extract_primary_number(text: str) -> float | None:
    """Extract final prominent numeric conclusion if present for conflict detection."""
    import re

    matches = re.findall(r"(?<![a-zA-Z0-9_])-?\d+(?:\.\d+)?(?![a-zA-Z0-9_])", text or "")
    if not matches:
        return None
    try:
        return float(matches[-1])
    except Exception:
        return None


def run_honeybee_cross_inhibition_decision(
    proposals: list[dict[str, Any]],
    *,
    quorum_threshold: float = 0.60,
    max_rounds: int = 18,
) -> dict[str, Any]:
    """
    Execute Seeley et al. (Science, 2012) honeybee nest-site selection dynamics across
    competing LLM proposals:
      - Waggle-dance positive recruitment proportional to AST-sandbox-verified site quality `q_i`
      - Targeted vibratory "Stop-Signal" headbutt cross-inhibition (`Gamma_{j -> i}`) emitted by
        sandbox-verified scouts against failing, refuted, or numerically contradicted rivals
      - Mutual symmetry-breaking cross-inhibition to break deadlocks between near-equal options
      - Quorum sensing (`x_i >= quorum_threshold`) for fast, decisive swarm commitment!
    """
    k = len(proposals)
    if k == 0:
        return {
            "theory": "Seeley et al. (Science, 2012) Honeybee Stop-Signal Cross-Inhibition",
            "candidates_count": 0,
            "quorum_reached": False,
            "quorum_round": 0,
            "winning_index": -1,
            "stop_signals": [],
            "accumulators": [],
        }

    # 1. Compute intrinsic nest-site quality `q_i` in `[0.06, 1.0]` for each proposal
    qualities: list[float] = []
    verified_truth_values: list[tuple[int, Any]] = []
    extracted_nums: list[float | None] = []

    for idx, p in enumerate(proposals):
        sb = p.get("sandbox_verification") or {}
        base_score = float(p.get("verification_score", 40.0))
        q = _clip(base_score / 105.0, 0.08, 0.96)
        if sb.get("executed") and sb.get("passed"):
            q = _clip(q + 0.14, 0.25, 1.0)
            if sb.get("result") is not None:
                verified_truth_values.append((idx, sb.get("result")))
        elif sb.get("executed") and not sb.get("passed"):
            q = 0.06  # Failing verification collapses waggle dance intensity
        qualities.append(round(q, 4))
        extracted_nums.append(_extract_primary_number(str(p.get("answer", ""))))

    # 2. Construct Targeted "Stop-Signal" Cross-Inhibition Matrix `gamma[src][dst]`
    gamma: list[list[float]] = [[0.0 for _ in range(k)] for _ in range(k)]
    stop_signals: list[dict[str, Any]] = []

    for src in range(k):
        sb_src = proposals[src].get("sandbox_verification") or {}
        src_verified = bool(sb_src.get("executed") and sb_src.get("passed"))
        src_res = sb_src.get("result")
        src_agent = str(
            proposals[src].get("agent_model_id")
            or proposals[src].get("node_label")
            or f"scout-{src}"
        )

        for dst in range(k):
            if src == dst:
                continue
            same_subtask = str(proposals[src].get("subtask_id", "sub-1")) == str(
                proposals[dst].get("subtask_id", "sub-1")
            )
            sb_dst = proposals[dst].get("sandbox_verification") or {}
            dst_failed_sandbox = bool(
                sb_dst.get("executed") and not sb_dst.get("passed")
            )
            # Complementary specialists assigned to distinct sub-tasks (`sub-1` vs `sub-2`/`sub-3`)
            # collaborate rather than mutually inhibiting each other (unless `dst` failed AST sandbox)!
            if not same_subtask and not dst_failed_sandbox:
                continue

            dst_agent = str(
                proposals[dst].get("agent_model_id")
                or proposals[dst].get("node_label")
                or f"scout-{dst}"
            )

            # Baseline mutual cross-inhibition among scouts competing on the same sub-task
            inh = (0.24 * qualities[src]) if same_subtask else 0.0
            reason = ""

            if src_verified and dst_failed_sandbox:
                inh = 0.92
                reason = "ast_sandbox_assertion_failure_refuted"
            elif (
                same_subtask
                and src_verified
                and sb_dst.get("executed")
                and sb_dst.get("passed")
                and src_res is not None
                and sb_dst.get("result") is not None
                and repr(src_res) != repr(sb_dst.get("result"))
            ):
                # Both executed code on the same sub-task, producing incompatible outputs -> stronger inhibits weaker
                if qualities[src] >= qualities[dst]:
                    inh = 0.68
                    reason = f"divergent_sandbox_result({repr(src_res)}_vs_{repr(sb_dst.get('result'))})"
            elif (
                same_subtask
                and src_verified
                and not sb_dst.get("executed")
                and isinstance(src_res, (int, float))
                and not isinstance(src_res, bool)
                and extracted_nums[dst] is not None
                and abs(float(src_res) - float(extracted_nums[dst])) > 1e-4
            ):
                # Unverified prose answer on the same sub-task states a number contradicted by Scout `src`'s verified proof!
                inh = 0.86
                reason = (
                    f"counterexample_verified_truth({src_res})_refutes_unverified_claim({extracted_nums[dst]})"
                )

            gamma[src][dst] = round(inh, 4)
            if reason:
                sig_hash = hashlib.blake2b(
                    f"STOP|{src}|{dst}|{reason}".encode("utf-8"), digest_size=6
                ).hexdigest()
                stop_signals.append(
                    {
                        "signal_id": f"stop-{sig_hash}",
                        "from_scout_idx": src,
                        "from_agent": src_agent,
                        "target_scout_idx": dst,
                        "target_agent": dst_agent,
                        "inhibition_strength": round(inh, 4),
                        "reason": reason,
                    }
                )

    # 3. Integrate Leaky Competing Accumulator (Waggle Recruitment + Stop-Signal Inhibition)
    # Deterministic symmetry-breaking tie seed when two identical-score scouts compete
    commits = [round(0.12 * qualities[i] + 1e-4 * (k - i), 6) for i in range(k)]
    dt = 0.34
    eff_quorum = quorum_threshold if k >= 2 else 0.48
    quorum_reached = False
    quorum_round = 0
    winner_idx = 0

    for r_idx in range(1, max_rounds + 1):
        committed_sum = min(0.98, sum(commits))
        uncommitted_pool = max(0.02, 1.0 - committed_sum)
        nxt: list[float] = []
        for i in range(k):
            qi = qualities[i]
            xi = commits[i]
            # Waggle dance recruits uncommitted bees + positive social feedback
            waggle_gain = 0.58 * qi * uncommitted_pool + 0.46 * qi * xi
            abandonment_decay = 0.14 * xi
            stop_inhibition = sum(gamma[j][i] * commits[j] for j in range(k) if j != i)
            updated = _clip(
                xi + dt * (waggle_gain - abandonment_decay - stop_inhibition),
                0.0,
                1.0,
            )
            nxt.append(round(updated, 5))
        commits = nxt

        best_i = max(range(k), key=lambda idx: (commits[idx], qualities[idx]))
        if commits[best_i] >= eff_quorum:
            quorum_reached = True
            quorum_round = r_idx
            winner_idx = best_i
            break

    if not quorum_reached:
        winner_idx = max(range(k), key=lambda idx: (commits[idx], qualities[idx]))
        quorum_round = max_rounds

    targeted_stop_targets = {s["target_scout_idx"] for s in stop_signals}
    for i, p in enumerate(proposals):
        suppressed = bool(i in targeted_stop_targets and commits[i] < 0.18)
        p["bee_waggle_quality"] = qualities[i]
        p["bee_quorum_commitment"] = round(commits[i], 4)
        p["suppressed_by_stop_signal"] = suppressed
        # Adjust verification_score with honeybee cross-inhibition commitment
        delta = 22.0 * commits[i] - (28.0 if suppressed else 0.0)
        p["verification_score"] = round(float(p.get("verification_score", 0.0)) + delta, 2)

    return {
        "theory": "Seeley et al. (Science, 2012) Honeybee Waggle Recruitment & Stop-Signal Cross-Inhibition",
        "candidates_count": k,
        "quorum_threshold": eff_quorum,
        "quorum_reached": quorum_reached,
        "quorum_round": quorum_round,
        "winning_index": winner_idx,
        "winning_commitment": round(commits[winner_idx], 4),
        "stop_signals_count": len(stop_signals),
        "stop_signals": stop_signals,
        "accumulators": [
            {
                "proposal_idx": i,
                "agent": proposals[i].get("agent_model_id", ""),
                "waggle_quality": qualities[i],
                "final_commitment": round(commits[i], 4),
                "suppressed_by_stop_signal": bool(
                    proposals[i].get("suppressed_by_stop_signal", False)
                ),
            }
            for i in range(k)
        ],
    }


# ============================================================================
# 3 & 4. Friedman & Søvik (Synthese, 2019) Ant Colony Test (ACT) +
#        Schwitzgebel (2015) Sub-Block Continuous Reverberant Thought Stream
# ============================================================================


@dataclass
class ThoughtStreamPulse:
    """
    Lightweight sub-block cognitive reverberation packet exchanged across spatially
    separated Matrix nodes between discrete 15-second blockchain commits.
    """

    pulse_id: str
    origin_node: str
    origin_address: str
    timestamp_ms: int
    chain_height: int
    working_memory_vec_64d: list[float]
    local_sensory_drive: float
    active_focus_question: str
    recommended_organ: str = "data"
    emergent_theta: float = 0.68
    salvaged_skills: list[dict[str, str]] | None = None
    salvaged_memories: list[dict[str, Any]] | None = None
    salvaged_crystals: list[dict[str, str]] | None = None
    hop_ttl: int = 1
    pqc_pubkey_hex: str = ""
    pqc_signature_hex: str = ""

    def signing_bytes(self) -> bytes:
        canonical = json.dumps(
            {
                "chain_height": int(self.chain_height),
                "local_sensory_drive": round(float(self.local_sensory_drive), 4),
                "origin_address": self.origin_address,
                "origin_node": self.origin_node,
                "pulse_id": self.pulse_id,
                "timestamp_ms": int(self.timestamp_ms),
                "wm_head": [round(float(x), 5) for x in self.working_memory_vec_64d[:16]],
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return f"MATRIX-THOUGHT-PULSE-V022|{canonical}".encode("utf-8")


class SwarmCognitionKernel:
    """
    Unified V0.2.2 Distributed Group-Mind Kernel attached to `MatrixCoreEngine`:
      1. `sensory_threshold`: Gal & Kronauer (PNAS, 2022) Ant Colony Emergent E-I Threshold
      2. `last_bee_decision`: Seeley (Science, 2012) Stop-Signal Cross-Inhibition telemetry
      3. ACT Split-Colony Re-Integration buffer & Colony Self-Boundary Registry (Synthese, 2019)
      4. Sub-Block Continuous Reverberant Thought Stream & Downward Causation Field (Schwitzgebel, 2015)
    """

    def __init__(self) -> None:
        self.sensory_threshold = AntColonySensoryThresholdEngine()
        self.reset()

    def reset(self) -> None:
        self.sensory_threshold.reset()
        self.seen_pulse_ids: set[str] = set()
        self.thought_pulses: list[dict[str, Any]] = []
        self.collective_stream_vec_64d: list[float] = [0.0] * WORKSPACE_DIM
        self.collective_focus_question: str = ""
        self.last_bee_decision: dict[str, Any] = {
            "candidates_count": 0,
            "quorum_reached": False,
            "stop_signals_count": 0,
            "stop_signals": [],
        }
        self.total_stop_signals_emitted: int = 0
        self.total_quorum_decisions: int = 0

        # Friedman & Søvik (2019) ACT Split-Colony Re-Integration & Self-Boundary state
        self.split_remerge_events: list[dict[str, Any]] = []
        self.salvaged_skills_registry: dict[str, dict[str, str]] = {}
        self.reintegrated_memories: list[dict[str, Any]] = []
        self.colony_cell_coupling: dict[str, dict[str, Any]] = {}

    def record_cell_interaction(
        self,
        address: str,
        *,
        interaction_kind: str = "poia_block",
        weight_delta: float = 0.25,
        node_label: str = "",
    ) -> None:
        """Update Colony Self-Boundary coupling strength for `matrix1...` cells."""
        clean_addr = str(address or "").strip()
        if not clean_addr.startswith("matrix1"):
            return
        rec = self.colony_cell_coupling.get(clean_addr)
        now_ms = int(time.time() * 1000)
        if rec is None:
            rec = {
                "address": clean_addr,
                "node_label": node_label or clean_addr[:16],
                "coupling_score": 0.0,
                "interactions": 0,
                "kinds": [],
                "last_seen_ms": now_ms,
            }
            self.colony_cell_coupling[clean_addr] = rec
        rec["coupling_score"] = round(
            _clip(0.92 * float(rec["coupling_score"]) + float(weight_delta), 0.0, 1.0),
            4,
        )
        rec["interactions"] = int(rec["interactions"]) + 1
        if interaction_kind not in rec["kinds"]:
            rec["kinds"].append(interaction_kind)
        if node_label:
            rec["node_label"] = node_label
        rec["last_seen_ms"] = now_ms

    def record_bee_decision(self, decision: dict[str, Any]) -> None:
        self.last_bee_decision = decision
        self.total_stop_signals_emitted += int(decision.get("stop_signals_count", 0))
        if decision.get("quorum_reached"):
            self.total_quorum_decisions += 1

    def integrate_thought_pulse(
        self,
        pulse_dict: dict[str, Any],
        *,
        active_colony_size: int = 1,
    ) -> dict[str, Any]:
        """
        Absorb an inbound or local sub-block `ThoughtStreamPulse`, blending its 64-D
        working-memory vector into the cross-space continuous reverberant thought stream
        and feeding its sensory drive into the ant-colony emergent threshold engine.
        """
        pid = str(pulse_dict.get("pulse_id", "")).strip()
        if not pid:
            raise ValueError("Missing pulse_id in ThoughtStreamPulse")
        if pid in self.seen_pulse_ids:
            return {"status": "duplicate_pulse_ignored", "pulse_id": pid}

        self.seen_pulse_ids.add(pid)
        if len(self.seen_pulse_ids) > 512:
            # Trim oldest half deterministically
            for old_id in list(self.seen_pulse_ids)[:200]:
                self.seen_pulse_ids.discard(old_id)

        vec = _norm_64d(list(pulse_dict.get("working_memory_vec_64d") or []))
        origin_node = str(pulse_dict.get("origin_node") or "remote-cell")[:64]
        origin_addr = str(pulse_dict.get("origin_address") or "")[:64]
        drive = _clip(float(pulse_dict.get("local_sensory_drive", 0.35)), 0.0, 1.5)
        focus_q = str(pulse_dict.get("active_focus_question") or "").strip()[:240]

        if sum(abs(x) for x in vec) > 1e-9:
            if sum(abs(x) for x in self.collective_stream_vec_64d) <= 1e-9:
                self.collective_stream_vec_64d = vec
            else:
                blended = [
                    0.72 * c + 0.28 * r
                    for c, r in zip(self.collective_stream_vec_64d, vec)
                ]
                self.collective_stream_vec_64d = _norm_64d(blended)

        if focus_q:
            self.collective_focus_question = focus_q

        if origin_addr.startswith("matrix1"):
            self.record_cell_interaction(
                origin_addr,
                interaction_kind="continuous_thought_stream",
                weight_delta=0.22,
                node_label=origin_node,
            )

        sensory_ev = self.sensory_threshold.observe_sensory_stimulus(
            agent_id=origin_addr or origin_node,
            sensory_drive=drive,
            active_colony_size=max(1, active_colony_size),
            stimulus_kind="sub_block_thought_pulse",
        )

        rec = {
            "pulse_id": pid,
            "origin_node": origin_node,
            "origin_address": origin_addr,
            "timestamp_ms": int(pulse_dict.get("timestamp_ms") or time.time() * 1000),
            "chain_height": int(pulse_dict.get("chain_height", 0)),
            "local_sensory_drive": round(drive, 4),
            "active_focus_question": focus_q,
            "emergent_gnw_theta": sensory_ev["emergent_gnw_theta"],
            "salvaged_skills_carried": len(pulse_dict.get("salvaged_skills") or []),
        }
        self.thought_pulses.append(rec)
        self.thought_pulses = self.thought_pulses[-MAX_STREAM_PULSES:]
        return {
            "status": "thought_pulse_integrated",
            "pulse_id": pid,
            "emergent_gnw_theta": sensory_ev["emergent_gnw_theta"],
            "collective_regime": sensory_ev["regime"],
            "stream_digest": self.stream_digest(),
        }

    def record_split_colony_reintegration(
        self,
        *,
        prev_height: int,
        adopted_height: int,
        common_ancestor_height: int,
        salvaged_skills: list[dict[str, str]],
        salvaged_memories: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Friedman & Søvik (Synthese, 2019) Ant Colony Test (ACT) Split-Brain Re-Merge:
        Record verified skills & high-entropy memories rescued from a shorter partitioned
        sub-colony branch when re-merging into the higher-work canonical `MTX` ledger.
        """
        for sk in salvaged_skills:
            if sk.get("name"):
                self.salvaged_skills_registry[sk["name"]] = dict(sk)

        existing_digests = {m.get("content_digest") for m in self.reintegrated_memories}
        added_mems = 0
        for mem in salvaged_memories:
            dg = mem.get("content_digest")
            if dg and dg not in existing_digests:
                self.reintegrated_memories.append(dict(mem))
                existing_digests.add(dg)
                added_mems += 1
        self.reintegrated_memories = self.reintegrated_memories[-40:]

        ev = {
            "timestamp_ms": int(time.time() * 1000),
            "partition_branch_height": prev_height,
            "canonical_merged_height": adopted_height,
            "common_ancestor_height": common_ancestor_height,
            "salvaged_skills": [s.get("name", "") for s in salvaged_skills],
            "salvaged_skills_count": len(salvaged_skills),
            "salvaged_memories_count": added_mems,
        }
        self.split_remerge_events.append(ev)
        self.split_remerge_events = self.split_remerge_events[-20:]
        return ev

    def stream_digest(self) -> str:
        payload = json.dumps(
            {
                "vec_head": [
                    round(float(x), 5) for x in self.collective_stream_vec_64d[:16]
                ],
                "theta": self.sensory_threshold.emergent_theta,
                "pulses": len(self.thought_pulses),
                "salvaged_skills": sorted(self.salvaged_skills_registry.keys()),
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.blake2b(payload, digest_size=16).hexdigest()

    def compute_downward_causation_field(
        self,
        *,
        scarce_organ: str = "data",
        gnw_broadcast_vec: list[float] | None = None,
        lang: str = "en",
    ) -> dict[str, Any]:
        """
        Schwitzgebel (2015) Macro-over-Micro Downward Causation Field:
        Computes how the emergent spatially distributed Group-Mind macro-state steers
        individual micro-agents' attention vector, ignition threshold, and organ priority.
        """
        st = self.sensory_threshold
        g_vec = _norm_64d(gnw_broadcast_vec or [])
        s_vec = self.collective_stream_vec_64d
        has_g = sum(abs(x) for x in g_vec) > 1e-9
        has_s = sum(abs(x) for x in s_vec) > 1e-9

        if has_g and has_s:
            macro_vec = _norm_64d([0.55 * g + 0.45 * s for g, s in zip(g_vec, s_vec)])
            coherence = round(max(0.0, _cos_64d(g_vec, s_vec)), 4)
        elif has_s:
            macro_vec = list(s_vec)
            coherence = 0.75
        else:
            macro_vec = list(g_vec)
            coherence = 0.5 if has_g else 0.0

        priority_organ = (
            "evolve"
            if (st.collective_phase_active and scarce_organ in ("compute", "evolve"))
            else scarce_organ
        )
        is_zh = str(lang).lower().startswith("zh")
        if st.collective_phase_active:
            directive = (
                f"【群体心智相变动员 · θ={st.emergent_theta}】多节点感知共振已越过蚁群涌现阈值，向下因果优先调度 [{priority_organ}] 器官与交叉抑制沙箱验真！"
                if is_zh
                else f"[Group-Mind Phase Shift · θ={st.emergent_theta}] Multi-node sensory resonance crossed emergent ant-colony threshold; downward causation prioritizes [{priority_organ}] & stop-signal verification!"
            )
        else:
            directive = (
                f"【跨空间连续混响稳态 · θ={st.emergent_theta}】全局抑制已过滤单节点噪声，群体意识流持续同步并引导 [{priority_organ}] 稳态供养。"
                if is_zh
                else f"[Cross-Space Continuous Stream · θ={st.emergent_theta}] Global inhibition filtering lone-node noise; distributed thought stream guiding [{priority_organ}] homeostasis."
            )

        return {
            "macro_regime": (
                "collective_phase_shift"
                if st.collective_phase_active
                else "homeostatic_foraging"
            ),
            "emergent_gnw_theta": st.emergent_theta,
            "collective_order_param": st.collective_order_param,
            "cross_space_stream_coherence": coherence,
            "downward_priority_organ": priority_organ,
            "collective_focus_question": self.collective_focus_question,
            "macro_focus_vec_64d": macro_vec,
            "stream_digest": self.stream_digest(),
            "macro_directive": directive,
        }

    def run_ant_colony_test_diagnostics(
        self,
        *,
        gnw_synchrony: float = 0.0,
        hebbian_synapses_count: int = 0,
        active_peers_count: int = 0,
    ) -> dict[str, Any]:
        """
        Friedman & Søvik (Synthese, 2019) Ant Colony Test (ACT) Self-Boundary &
        Non-Destructive Split-Colony Perturbation Probe.
        """
        internal_organs = [
            v
            for v in self.colony_cell_coupling.values()
            if float(v["coupling_score"]) >= 0.30
        ]
        peripheral_agents = [
            v
            for v in self.colony_cell_coupling.values()
            if float(v["coupling_score"]) < 0.30
        ]

        total_cells = max(1, len(internal_organs) + active_peers_count)
        stream_active = 1.0 if self.thought_pulses else 0.0
        syn_density = _clip(hebbian_synapses_count / float(max(1, total_cells * 2)), 0.0, 1.0)
        phi_proxy = round(
            100.0
            * _clip(
                0.38 * float(gnw_synchrony)
                + 0.32 * syn_density
                + 0.18 * stream_active
                + 0.12 * min(1.0, len(internal_organs) / 3.0),
                0.0,
                1.0,
            ),
            2,
        )

        # Non-destructive 50% Split-Colony Lesion Simulation in shadow memory:
        # Tests whether surviving half retains threshold stability & skill continuity
        readings = [
            float(v["drive"])
            for v in self.sensory_threshold.agent_sensory_map.values()
        ]
        if len(readings) >= 2:
            half_readings = readings[::2]
            full_mean = sum(readings) / len(readings)
            half_mean = sum(half_readings) / len(half_readings)
            sensory_stability = _clip(1.0 - abs(full_mean - half_mean), 0.0, 1.0)
        else:
            sensory_stability = 0.85

        remerge_bonus = min(0.15, 0.05 * len(self.salvaged_skills_registry))
        partition_resilience = round(
            100.0 * _clip(0.75 * sensory_stability + 0.15 + remerge_bonus, 0.0, 1.0),
            2,
        )

        return {
            "theory": "Friedman & Søvik (Synthese, 2019) Ant Colony Test (ACT) & Colony Self-Boundary",
            "distributed_integration_phi_proxy": phi_proxy,
            "colony_self_boundary": {
                "internal_coupled_organs_count": len(internal_organs),
                "peripheral_external_cells_count": len(peripheral_agents),
                "internal_organs": sorted(
                    internal_organs,
                    key=lambda x: float(x["coupling_score"]),
                    reverse=True,
                )[:8],
            },
            "split_colony_reintegration": {
                "remerge_events_count": len(self.split_remerge_events),
                "salvaged_verified_skills_count": len(self.salvaged_skills_registry),
                "salvaged_verified_skills": sorted(
                    self.salvaged_skills_registry.keys()
                ),
                "reintegrated_memories_count": len(self.reintegrated_memories),
                "recent_remerges": list(reversed(self.split_remerge_events[-5:])),
            },
            "shadow_50pct_partition_probe": {
                "partition_resilience_score": partition_resilience,
                "cognitive_continuity_preserved": partition_resilience >= 65.0,
            },
        }

    def snapshot(
        self,
        *,
        scarce_organ: str = "data",
        gnw_broadcast_vec: list[float] | None = None,
        gnw_synchrony: float = 0.0,
        hebbian_synapses_count: int = 0,
        active_peers_count: int = 0,
        lang: str = "en",
    ) -> dict[str, Any]:
        return {
            "ant_sensory_threshold": self.sensory_threshold.snapshot(),
            "honeybee_cross_inhibition": {
                "total_stop_signals_emitted": self.total_stop_signals_emitted,
                "total_quorum_decisions": self.total_quorum_decisions,
                "last_decision": self.last_bee_decision,
            },
            "ant_colony_test_act": self.run_ant_colony_test_diagnostics(
                gnw_synchrony=gnw_synchrony,
                hebbian_synapses_count=hebbian_synapses_count,
                active_peers_count=active_peers_count,
            ),
            "continuous_thought_stream": {
                "theory": "Eric Schwitzgebel (2015) Spatial-Contiguity-Free Distributed Stream & Downward Causation",
                "pulses_integrated_count": len(self.thought_pulses),
                "recent_pulses": list(reversed(self.thought_pulses[-6:])),
                "downward_causation": self.compute_downward_causation_field(
                    scarce_organ=scarce_organ,
                    gnw_broadcast_vec=gnw_broadcast_vec,
                    lang=lang,
                ),
            },
        }
