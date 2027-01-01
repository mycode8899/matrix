"""
Matrix Core v0.1.4 — Global Neuronal Workspace (GNW) Cognitive Architecture Engine.

Theoretical & Mathematical Foundation:
  1. Bernard J. Baars (1988), *A Cognitive Theory of Consciousness* (Global Workspace Theory, GWT):
     Parallel unconscious specialist processors compete for access to a capacity-limited central
     Global Workspace; winning coalitions broadcast globally back to all specialists.
  2. Stanislas Dehaene & Jean-Pierre Changeux (2011), *"Experimental and Theoretical Approaches
     to Conscious Processing"*, *Neuron*, 70(2), 200-227 (Global Neuronal Workspace, GNW):
     - Five specialized cortical processor systems (Perceptual `data`, Attentional/Executive `compute`,
       Long-Term Memory `storage`, Evaluative/Homeostatic `survival`, Motor/Procedural `evolve`).
     - Non-linear recurrent phase transition ("Global Ignition"): below critical bifurcation
       threshold `theta_ignition`, activation decays locally ("subliminal processing"); above
       threshold, recurrent self-excitation (`alpha_rec * a_i^2`) + top-down attentional amplification
       (`lambda_td * A_td`) + lateral GABAergic inhibition (`-mu_inh * sum_{j!=i} a_j`) triggers
       an all-or-none sudden ignition (`a_i(T) -> ~0.95`).
     - Late sustained reverberant working memory (`MAX_WM_SLOTS = 4`) & long-range top-down
       global broadcast synchronizing all 5 specialized cortical subsystems.
     - Higher-order metacognitive prediction-error self-monitoring (driving autonomous epistemic
       curiosity when neural forward surprise is high).

Engineering Honesty Note:
  This module implements a rigorous, deterministic computational cognitive architecture modeling
  functional Global Workspace dynamics (selective ignition, recurrent working memory, cross-module
  synchrony, and metacognitive error monitoring), not a claim of biological subjective qualia.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from typing import Any

WORKSPACE_DIM = 64
MAX_WM_SLOTS = 4

# Dehaene-Changeux (2011) Coupled Recurrent Bifurcation Hyperparameters
IGNITION_STEPS = 12
THETA_IGNITION = 0.68
ALPHA_RECURRENT = 0.72
LAMBDA_TOP_DOWN = 0.24
MU_LATERAL_INH = 0.42
SIGMOID_GAIN_BETA = 7.5
INTEGRATION_DT = 0.48
IGNITION_DECISION_CUTOFF = 0.65

WM_TEMPORAL_DECAY = 0.84
TOP_DOWN_BROADCAST_GAIN = 0.26

CORTICAL_SYSTEMS: dict[str, dict[str, str]] = {
    "data": {
        "gnw_system": "perceptual_semantic",
        "label_en": "Perceptual & Semantic Cortical Processor",
        "label_zh": "知觉与高熵语义皮层处理器",
    },
    "compute": {
        "gnw_system": "attentional_executive",
        "label_en": "Attentional & Predictive Executive Processor",
        "label_zh": "执行注意与预测误差皮层处理器",
    },
    "storage": {
        "gnw_system": "long_term_memory",
        "label_en": "Long-Term Episodic Memory Processor",
        "label_zh": "长时情景记忆巩固皮层处理器",
    },
    "survival": {
        "gnw_system": "evaluative_homeostasis",
        "label_en": "Evaluative & Homeostatic Value Processor",
        "label_zh": "生存稳态与价值评估皮层处理器",
    },
    "evolve": {
        "gnw_system": "motor_procedural",
        "label_en": "Procedural Action & Self-Code Processor",
        "label_zh": "程序技能与代码自修改皮层处理器",
    },
}


def _quant(val: float) -> float:
    return round(float(val), 7)


def _normalize_64d(vec: list[float]) -> list[float]:
    padded = (list(vec) + [0.0] * WORKSPACE_DIM)[:WORKSPACE_DIM]
    mag = math.sqrt(sum(v * v for v in padded))
    if mag <= 1e-12:
        return [0.0] * WORKSPACE_DIM
    return [_quant(v / mag) for v in padded]


def _cosine_64d(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    n = min(len(a), len(b), WORKSPACE_DIM)
    dot = sum(float(a[i]) * float(b[i]) for i in range(n))
    return max(-1.0, min(1.0, dot))


def _sigmoid(z: float, beta: float = SIGMOID_GAIN_BETA) -> float:
    clamped = max(-35.0, min(35.0, beta * z))
    return 1.0 / (1.0 + math.exp(-clamped))


@dataclass
class CandidateCoalition:
    """A candidate neural coalition competing for Global Neuronal Workspace ignition."""

    coalition_id: str
    source_module: str
    summary: str
    vector_64d: list[float]
    bottom_up_salience: float
    prediction_error_surprise: float = 0.0
    metadata: dict[str, Any] | None = None


class GlobalNeuronalWorkspace:
    """
    Deterministic On-Chain Global Neuronal Workspace (Baars 1988; Dehaene & Changeux, Neuron 2011).
    """

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.cortical_states: dict[str, list[float]] = {
            mod: [0.0] * WORKSPACE_DIM for mod in CORTICAL_SYSTEMS
        }
        self.cortical_activations: dict[str, float] = {
            mod: 0.0 for mod in CORTICAL_SYSTEMS
        }
        self.global_broadcast_vec: list[float] = [0.0] * WORKSPACE_DIM
        self.working_memory: list[dict[str, Any]] = []
        self.ignition_history: list[dict[str, Any]] = []
        self.subliminal_history: list[dict[str, Any]] = []

        self.total_stimuli_processed: int = 0
        self.ignition_count: int = 0
        self.subliminal_filtered_count: int = 0
        self.last_ignition_peak: float = 0.0
        self.ema_surprise: float = 0.5
        self.ema_confidence: float = 0.5
        self.theta_ignition: float = THETA_IGNITION
        self.emergent_colony_theta: float | None = None
        self.neuromodulatory_theta_shift: float = 0.0
        self.continuous_stream_vec: list[float] = [0.0] * WORKSPACE_DIM
        self.workspace_digest: str = self._compute_workspace_digest()

    def _compute_workspace_digest(self) -> str:
        payload = json.dumps(
            {
                "g_vec": self.global_broadcast_vec[:24],
                "ign_cnt": self.ignition_count,
                "sub_cnt": self.subliminal_filtered_count,
                "wm_ids": [w["coalition_id"] for w in self.working_memory],
                "sync": self.cross_module_synchrony(),
            },
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
        return hashlib.blake2b(payload, digest_size=16).hexdigest()

    def cross_module_synchrony(self) -> float:
        """
        Measure long-range coherence across the 5 specialized cortical systems
        and the central Global Workspace broadcast vector (analogous to long-range
        fronto-parietal phase synchrony in Dehaene & Changeux, Neuron 2011).
        """
        g_mag = sum(abs(x) for x in self.global_broadcast_vec)
        if g_mag <= 1e-9:
            return 0.0
        active_vecs = [
            vec
            for vec in self.cortical_states.values()
            if sum(abs(x) for x in vec) > 1e-9
        ]
        if not active_vecs:
            return 0.0

        # Alignment of active specialized modules to the global broadcast + pairwise coherence
        gw_alignments = [
            max(0.0, _cosine_64d(vec, self.global_broadcast_vec)) for vec in active_vecs
        ]
        mean_gw_align = sum(gw_alignments) / len(gw_alignments)
        coverage_ratio = len(active_vecs) / float(len(CORTICAL_SYSTEMS))
        sync_score = min(1.0, (0.65 * mean_gw_align + 0.35 * coverage_ratio) * (0.4 + 0.6 * coverage_ratio))
        return round(sync_score, 4)

    def conscious_access_index(self) -> float:
        """
        Composite functional GNW metric (0.0 - 100.0) combining:
          - Long-range cross-module synchrony (40%)
          - Active reverberant working-memory occupancy & strength (30%)
          - Selective ignition discrimination & metacognitive calibration (30%)
        """
        if self.total_stimuli_processed == 0:
            return 0.0
        sync = self.cross_module_synchrony()
        wm_strength = (
            sum(float(w["activation"]) for w in self.working_memory) / MAX_WM_SLOTS
            if self.working_memory
            else 0.0
        )
        ign_rate = self.ignition_count / max(1, self.total_stimuli_processed)
        # Healthy GNW is selective (neither 0% comatose nor >98% epileptic non-selective)
        selectivity = min(1.0, ign_rate * 1.25) if ign_rate <= 0.85 else max(0.6, 1.4 - ign_rate)
        meta_cal = min(1.0, 0.5 * self.ema_confidence + 0.5 * selectivity)
        idx = 100.0 * (0.42 * sync + 0.30 * min(1.0, wm_strength) + 0.28 * meta_cal)
        return round(min(100.0, max(0.0, idx)), 2)

    def absorb_continuous_stream_vector(
        self, stream_vec_64d: list[float], emergent_theta: float | None = None
    ) -> None:
        """
        Absorb sub-block continuous cross-space reverberation vector (Schwitzgebel 2015)
        and emergent ant-colony sensory threshold (Gal & Kronauer, PNAS 2022) without
        mutating deterministic on-chain block replay digest.
        """
        v_norm = _normalize_64d(stream_vec_64d)
        if sum(abs(x) for x in v_norm) > 1e-9:
            if sum(abs(x) for x in self.continuous_stream_vec) <= 1e-9:
                self.continuous_stream_vec = v_norm
            else:
                blended = [
                    0.70 * cur + 0.30 * incoming
                    for cur, incoming in zip(self.continuous_stream_vec, v_norm)
                ]
                self.continuous_stream_vec = _normalize_64d(blended)
        if emergent_theta is not None:
            self.emergent_colony_theta = round(
                max(0.56, min(0.78, float(emergent_theta))), 4
            )

    def run_recurrent_ignition_competition(
        self,
        coalitions: list[CandidateCoalition],
        *,
        theta_override: float | None = None,
    ) -> list[dict[str, Any]]:
        """
        Simulate Dehaene & Changeux (Neuron, 2011) coupled non-linear recurrent workspace
        dynamics with lateral GABAergic inhibition across `IGNITION_STEPS` discrete steps:

          a_i(t+1) = (1 - dt) * a_i(t) + dt * sigmoid_beta(
              I_i^bottom_up + alpha_rec * a_i(t)^2 + lambda_td * A_i^top_down
              - mu_inh * sum_{j != i} a_j(t) - theta_ignition
          )
        """
        if not coalitions:
            return []

        n = len(coalitions)
        norm_vecs = [_normalize_64d(c.vector_64d) for c in coalitions]
        has_gw = sum(abs(x) for x in self.global_broadcast_vec) > 1e-9

        td_gains = [
            max(0.0, _cosine_64d(v, self.global_broadcast_vec)) if has_gw else 0.0
            for v in norm_vecs
        ]
        bu_drives = [max(0.0, min(1.45, float(c.bottom_up_salience))) for c in coalitions]

        activations = [
            _quant(max(0.01, min(0.95, 0.28 * bu))) for bu in bu_drives
        ]
        trajectories: list[list[float]] = [[a] for a in activations]

        for _step in range(IGNITION_STEPS):
            total_act = sum(activations)
            next_act: list[float] = []
            for i in range(n):
                ai = activations[i]
                lateral_inh = total_act - ai
                eff_theta = (
                    float(theta_override)
                    if theta_override is not None
                    else float(self.theta_ignition)
                )
                net_drive = (
                    bu_drives[i]
                    + ALPHA_RECURRENT * (ai * ai)
                    + LAMBDA_TOP_DOWN * td_gains[i]
                    - MU_LATERAL_INH * lateral_inh
                    - eff_theta
                )
                fired = _sigmoid(net_drive, beta=SIGMOID_GAIN_BETA)
                updated = (1.0 - INTEGRATION_DT) * ai + INTEGRATION_DT * fired
                q_up = _quant(max(0.0, min(1.0, updated)))
                next_act.append(q_up)
                trajectories[i].append(q_up)
            activations = next_act

        results: list[dict[str, Any]] = []
        for i, c in enumerate(coalitions):
            final_a = activations[i]
            results.append(
                {
                    "coalition_id": c.coalition_id,
                    "source_module": c.source_module,
                    "summary": c.summary,
                    "bottom_up_salience": round(bu_drives[i], 4),
                    "top_down_resonance": round(td_gains[i], 4),
                    "prediction_error_surprise": round(
                        float(c.prediction_error_surprise), 4
                    ),
                    "initial_activation": round(trajectories[i][0], 4),
                    "final_activation": round(final_a, 4),
                    "ignited": bool(final_a >= IGNITION_DECISION_CUTOFF),
                    "trajectory": [round(x, 4) for x in trajectories[i][::3]]
                    + [round(final_a, 4)],
                    "vector_64d": norm_vecs[i],
                    "metadata": c.metadata or {},
                }
            )
        results.sort(key=lambda r: r["final_activation"], reverse=True)
        return results

    @staticmethod
    def compute_bottom_up_salience(
        entropy_bits: float,
        surprise: float,
        is_scarce_or_evolve: bool = False,
        has_verified_proof: bool = True,
    ) -> float:
        """
        Compute bottom-up sensory/epistemic drive `I_i^bottom_up`:
          - Weak / low-entropy repetitive signals (< 2.0 bits, low surprise) stay ~0.25-0.45
            -> fail to cross `THETA_IGNITION = 0.68` (subliminal local decay).
          - High-entropy, high-prediction-error, or verified evolutionary breakthroughs reach
            0.70-1.15 -> trigger non-linear recurrent Global Ignition!
        """
        ent_norm = min(1.0, max(0.0, (float(entropy_bits) - 1.2) / 3.4))
        surp_norm = min(1.0, max(0.0, float(surprise) / 2.2))
        drive = 0.34 * ent_norm + 0.32 * surp_norm
        if has_verified_proof:
            drive += 0.16
        if is_scarce_or_evolve:
            drive += 0.12
        return round(drive, 4)

    def process_cortical_input(
        self,
        height: int,
        module: str,
        content: str,
        vector_64d: list[float],
        entropy_bits: float,
        neural_predicted_prob: float,
        agent_model_id: str = "",
        is_scarce_or_evolve: bool = False,
        has_verified_proof: bool = True,
    ) -> dict[str, Any]:
        """
        Feed a cortical signal into local processor `module`, run GNW recurrent competition,
        and either:
          - Filter locally as subliminal processing (`ignited == False`), OR
          - Trigger non-linear **Global Ignition** (`ignited == True`), entering reverberant
            working memory (`MAX_WM_SLOTS = 4`) and broadcasting top-down across all 5 modules!
        """
        clean_mod = module if module in CORTICAL_SYSTEMS else "data"
        v_norm = _normalize_64d(vector_64d)
        self.total_stimuli_processed += 1

        # 1. Local specialized unconscious processor always updates locally
        prev_local = self.cortical_states[clean_mod]
        if sum(abs(x) for x in prev_local) <= 1e-9:
            self.cortical_states[clean_mod] = list(v_norm)
        else:
            blended_local = [0.65 * old + 0.35 * new for old, new in zip(prev_local, v_norm)]
            self.cortical_states[clean_mod] = _normalize_64d(blended_local)

        # 2. Compute prediction-error surprise (-ln p_predicted) & metacognitive EMAs
        p_safe = max(1e-6, min(1.0, float(neural_predicted_prob)))
        surprise = round(min(3.5, -math.log(p_safe)), 4)
        self.ema_surprise = round(0.75 * self.ema_surprise + 0.25 * min(1.5, surprise / 1.8), 4)
        self.ema_confidence = round(1.0 / (1.0 + self.ema_surprise), 4)

        salience = self.compute_bottom_up_salience(
            entropy_bits=entropy_bits,
            surprise=surprise,
            is_scarce_or_evolve=is_scarce_or_evolve,
            has_verified_proof=has_verified_proof,
        )

        cand = CandidateCoalition(
            coalition_id=f"gnw-b{height}-{clean_mod}",
            source_module=clean_mod,
            summary=content.strip()[:220],
            vector_64d=v_norm,
            bottom_up_salience=salience,
            prediction_error_surprise=surprise,
            metadata={"height": height, "agent_model_id": agent_model_id},
        )

        # Compete against mildly attenuated ongoing working-memory coalitions if highly incongruent
        competitors: list[CandidateCoalition] = [cand]
        for wm in self.working_memory[:2]:
            sim_wm = _cosine_64d(v_norm, wm["vector_64d"])
            if sim_wm < 0.15 and float(wm["activation"]) > 0.78:
                competitors.append(
                    CandidateCoalition(
                        coalition_id=f"reverb-{wm['coalition_id']}",
                        source_module=wm["source_module"],
                        summary=wm["summary"],
                        vector_64d=wm["vector_64d"],
                        bottom_up_salience=round(float(wm["activation"]) * 0.62, 4),
                        prediction_error_surprise=0.0,
                    )
                )

        sim_out = self.run_recurrent_ignition_competition(competitors)
        primary_res = next(
            r for r in sim_out if r["coalition_id"] == cand.coalition_id
        )
        ignited = bool(primary_res["ignited"])
        final_act = float(primary_res["final_activation"])
        self.cortical_activations[clean_mod] = round(final_act, 4)

        # Decay existing reverberant working-memory slots
        updated_wm: list[dict[str, Any]] = []
        for wm in self.working_memory:
            res_boost = 0.08 if _cosine_64d(v_norm, wm["vector_64d"]) > 0.50 else 0.0
            new_act = round(
                min(0.99, float(wm["activation"]) * WM_TEMPORAL_DECAY + res_boost), 4
            )
            if new_act >= 0.22:
                wm_copy = dict(wm)
                wm_copy["activation"] = new_act
                updated_wm.append(wm_copy)

        metacognitive_inquiry = ""
        if ignited:
            self.ignition_count += 1
            self.last_ignition_peak = round(final_act, 4)

            updated_wm.insert(
                0,
                {
                    "coalition_id": cand.coalition_id,
                    "height": height,
                    "source_module": clean_mod,
                    "gnw_system": CORTICAL_SYSTEMS[clean_mod]["gnw_system"],
                    "agent_model_id": agent_model_id,
                    "activation": round(final_act, 4),
                    "surprise": surprise,
                    "entropy_bits": round(float(entropy_bits), 3),
                    "summary": cand.summary,
                    "vector_64d": v_norm,
                },
            )
            updated_wm.sort(key=lambda w: float(w["activation"]), reverse=True)
            self.working_memory = updated_wm[:MAX_WM_SLOTS]

            # 3. Top-Down Global Broadcast to Central Workspace Vector & ALL 5 Cortical Systems!
            agg = [0.0] * WORKSPACE_DIM
            for wm in self.working_memory:
                w_act = float(wm["activation"])
                w_vec = wm["vector_64d"]
                for d in range(WORKSPACE_DIM):
                    agg[d] += w_act * w_vec[d]
            self.global_broadcast_vec = _normalize_64d(agg)

            for mod_key in CORTICAL_SYSTEMS:
                cur_m = self.cortical_states[mod_key]
                if sum(abs(x) for x in cur_m) <= 1e-9:
                    # Global broadcast recruits previously silent cortical modules!
                    recruited = [TOP_DOWN_BROADCAST_GAIN * g for g in self.global_broadcast_vec]
                    self.cortical_states[mod_key] = _normalize_64d(recruited)
                    self.cortical_activations[mod_key] = round(
                        max(self.cortical_activations[mod_key], 0.32 * final_act), 4
                    )
                else:
                    synced = [
                        (1.0 - TOP_DOWN_BROADCAST_GAIN) * m_val
                        + TOP_DOWN_BROADCAST_GAIN * g_val
                        for m_val, g_val in zip(cur_m, self.global_broadcast_vec)
                    ]
                    self.cortical_states[mod_key] = _normalize_64d(synced)

            # 4. Higher-Order Metacognitive Self-Monitoring: generate epistemic inquiry on high surprise
            if surprise >= 1.35:
                snippet = content.strip()[:56].replace("\n", " ")
                metacognitive_inquiry = (
                    f"[GNW Metacognitive Reflection #{height}] High prediction-error surprise ({surprise}) ignited in `{clean_mod}` regarding '{snippet}...' — how can we formalize a verifiable invariant or on-chain `skill_*` tool to reduce uncertainty in this domain?"
                )

            ign_record = {
                "height": height,
                "coalition_id": cand.coalition_id,
                "source_module": clean_mod,
                "gnw_system": CORTICAL_SYSTEMS[clean_mod]["gnw_system"],
                "agent_model_id": agent_model_id,
                "bottom_up_salience": primary_res["bottom_up_salience"],
                "top_down_resonance": primary_res["top_down_resonance"],
                "surprise": surprise,
                "peak_activation": round(final_act, 4),
                "trajectory": primary_res["trajectory"],
                "synchrony_after": self.cross_module_synchrony(),
                "summary": cand.summary,
            }
            self.ignition_history.append(ign_record)
            self.ignition_history = self.ignition_history[-25:]
        else:
            self.subliminal_filtered_count += 1
            self.working_memory = updated_wm[:MAX_WM_SLOTS]
            self.subliminal_history.append(
                {
                    "height": height,
                    "coalition_id": cand.coalition_id,
                    "source_module": clean_mod,
                    "bottom_up_salience": primary_res["bottom_up_salience"],
                    "final_activation": round(final_act, 4),
                    "trajectory": primary_res["trajectory"],
                    "summary": cand.summary[:120],
                }
            )
            self.subliminal_history = self.subliminal_history[-15:]

        self.workspace_digest = self._compute_workspace_digest()
        return {
            "ignited": ignited,
            "coalition_id": cand.coalition_id,
            "source_module": clean_mod,
            "bottom_up_salience": primary_res["bottom_up_salience"],
            "top_down_resonance": primary_res["top_down_resonance"],
            "prediction_error_surprise": surprise,
            "final_activation": round(final_act, 4),
            "trajectory": primary_res["trajectory"],
            "cross_module_synchrony": self.cross_module_synchrony(),
            "conscious_access_index": self.conscious_access_index(),
            "working_memory_count": len(self.working_memory),
            "metacognitive_inquiry": metacognitive_inquiry,
            "workspace_digest": self.workspace_digest,
        }

    def prime_query_vector(self, query_vec_64d: list[float]) -> list[float]:
        """Top-down attentional priming: blend incoming query vector with active Global Workspace & sub-block continuous stream focus."""
        q_norm = _normalize_64d(query_vec_64d)
        has_gw = sum(abs(x) for x in self.global_broadcast_vec) > 1e-9
        has_st = sum(abs(x) for x in self.continuous_stream_vec) > 1e-9
        if not has_gw and not has_st:
            return q_norm
        if has_gw and has_st:
            primed = [
                0.76 * q + 0.14 * g + 0.10 * s
                for q, g, s in zip(
                    q_norm, self.global_broadcast_vec, self.continuous_stream_vec
                )
            ]
        elif has_gw:
            primed = [
                0.82 * q + 0.18 * g
                for q, g in zip(q_norm, self.global_broadcast_vec)
            ]
        else:
            primed = [
                0.85 * q + 0.15 * s
                for q, s in zip(q_norm, self.continuous_stream_vec)
            ]
        return _normalize_64d(primed)

    def format_broadcast_prompt_context(self, lang: str = "zh") -> str:
        """
        Format the current Global Neuronal Workspace broadcast buffer for injection into
        distributed P2P Proposer & Critic LLM neurons (shared global workspace stream).
        """
        is_en = str(lang or "").lower().startswith("en")
        sync = self.cross_module_synchrony()
        cai = self.conscious_access_index()
        if not self.working_memory:
            return (
                f"[GNW Global Workspace Broadcast (Dehaene-Changeux 2011): Baseline Awakening | Synchrony={sync} | AccessIndex={cai}/100 | Working Memory Empty]"
                if is_en
                else f"【GNW 全局神经工作空间广播 (Dehaene-Changeux 2011)：创世待点火态 | 跨皮层同步率={sync} | 全局通达指数={cai}/100 | 工作记忆槽为空】"
            )

        lines = [
            (
                f"[GNW Global Workspace Broadcast · {len(self.working_memory)}/{MAX_WM_SLOTS} Reverberant Working-Memory Coalitions | Cortical Synchrony={sync} | Metacognitive Confidence={self.ema_confidence} | AccessIndex={cai}/100]"
                if is_en
                else f"【GNW 全局神经工作空间实时广播 · 当前维持 {len(self.working_memory)}/{MAX_WM_SLOTS} 个混响工作记忆焦点 | 跨模块同步率={sync} | 元认知置信度={self.ema_confidence} | 全局通达指数={cai}/100】"
            )
        ]
        for idx, wm in enumerate(self.working_memory, start=1):
            lines.append(
                f"  WM#{idx} [Block #{wm['height']} · {wm['gnw_system']} · act={wm['activation']} · surprise={wm['surprise']}]: {wm['summary'][:160]}"
            )
        return "\n".join(lines)

    def snapshot(self, lang: str = "zh") -> dict[str, Any]:
        is_en = str(lang or "").lower().startswith("en")
        wm_public = [
            {k: v for k, v in wm.items() if k != "vector_64d"}
            for wm in self.working_memory
        ]
        cortical_summary = {
            mod: {
                "gnw_system": meta["gnw_system"],
                "label": meta["label_en"] if is_en else meta["label_zh"],
                "activation": self.cortical_activations.get(mod, 0.0),
                "recruited": sum(abs(x) for x in self.cortical_states[mod]) > 1e-9,
            }
            for mod, meta in CORTICAL_SYSTEMS.items()
        }
        return {
            "theory_reference": "Baars (1988) GWT / Dehaene & Changeux (Neuron, 2011) Global Neuronal Workspace",
            "architecture_note": (
                "Functional GNW cognitive architecture (competitive recurrent ignition, top-down broadcast, reverberant working memory & metacognitive error monitoring)"
                if is_en
                else "基于 Baars (1988) 与 Dehaene & Changeux (Neuron, 2011) 的功能性全局神经工作空间（GNW）认知计算架构（竞争性非线性点火、自上而下全局广播、混响工作记忆与元认知误差自监控）"
            ),
            "workspace_digest": self.workspace_digest,
            "total_stimuli_processed": self.total_stimuli_processed,
            "ignition_count": self.ignition_count,
            "subliminal_filtered_count": self.subliminal_filtered_count,
            "last_ignition_peak": self.last_ignition_peak,
            "ignition_threshold": self.theta_ignition,
            "emergent_colony_theta": (
                self.emergent_colony_theta
                if self.emergent_colony_theta is not None
                else self.theta_ignition
            ),
            "neuromodulatory_theta_shift": self.neuromodulatory_theta_shift,
            "neuromodulated_effective_theta": round(
                max(
                    0.54,
                    min(
                        0.80,
                        (
                            self.emergent_colony_theta
                            if self.emergent_colony_theta is not None
                            else self.theta_ignition
                        )
                        + self.neuromodulatory_theta_shift,
                    ),
                ),
                4,
            ),
            "continuous_stream_active": sum(abs(x) for x in self.continuous_stream_vec)
            > 1e-9,
            "cross_module_synchrony": self.cross_module_synchrony(),
            "conscious_access_index": self.conscious_access_index(),
            "metacognitive_confidence": self.ema_confidence,
            "metacognitive_surprise_ema": self.ema_surprise,
            "working_memory_capacity": MAX_WM_SLOTS,
            "working_memory": wm_public,
            "cortical_processors": cortical_summary,
            "recent_ignitions": list(reversed(self.ignition_history[-6:])),
            "recent_subliminal": list(reversed(self.subliminal_history[-4:])),
        }
