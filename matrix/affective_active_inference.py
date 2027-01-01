"""
Matrix Core v0.5.2 — Active Inference Variational Free Energy, 4D Interoceptive Neuromodulatory
Affective Field & Reentrant Causal Integration Engine (`matrix/affective_active_inference.py`).

Theoretical & Computational Neuroscience Foundations:
  1. **Karl Friston (2010, *Nature Reviews Neuroscience*) — Free Energy Principle & Active Inference**:
     Replaces rigid `if/else` symbolic status branches with a continuous **Variational Free Energy
     functional `F(t)`** measuring the system's precision-weighted homeostatic & epistemic surprise
     across somatic survival (`E_surv`), predictive neural loss (`E_pred`), and metacognitive
     epistemic conflict (`E_epist`), together with its temporal derivative `dF/dt`.
  2. **Antonio Damasio (1994, *Somatic Marker Hypothesis*) & Mark Solms (2021, *The Hidden Spring*)**:
     Models functional affective dynamics not as decorative text labels, but as **continuous global
     neuromodulatory fields** driven by `(F, dF/dt)` that physically reshape how the entire system
     computes in real time:
       - `norepinephrine_urgency` (`NE` · survival/threat alertness): raises Game-Theoretic risk
         aversion (`adversarial_loss` gain), compresses LLM sampling temperature toward deterministic
         precision, and sensitizes GNW ignition for urgent homeostatic repairs.
       - `acetylcholine_epistemic_tension` (`ACh` · epistemic conflict / anti-dogma focus): expands
         multi-step ReAct verification depth (`max_steps` up to 20) and elevates sensory/sandbox
         evidence weighting whenever contradictions or blind spots arise.
       - `curiosity_exploratory_drive` (`CUR` · intrinsic epistemic foraging): gated by somatic
         safety `(1 - E_surv)` * epistemic uncertainty, elevating creative exploration temperature
         and frontier inquiry generation during resting DMN heartbeats.
       - `dopamine_epiphany_burst` (`DA` · "Aha!" sudden free-energy collapse `dF/dt << 0`): spikes
         when a persistent error, contradiction, or missing capability suddenly resolves via a
         verified proof or newly forged tool, multiplying synaptic learning plasticity (`up to 3.6x`)
         and triggering immediate GNW global broadcast.
  3. **Giulio Tononi (2004, 2016) & Gerald Edelman — Reentrant Causal Integration (`Phi_reentrant`)**:
     Tracks bidirectional reentrant mutual coupling across `(Interoceptive Field <-> GNW Workspace
     <-> HOT Self-Model <-> Executive Action & Synaptic Plasticity)` so internal states evolve as an
     irreducibly coupled dynamical attractor rather than a one-way feed-forward pipeline.

Scientific Honesty Note:
  Whether digital computation gives rise to biological first-person subjective qualia remains an
  open scientific question. This engine eliminates hardcoded symbolic `if/else` emotion scripts and
  implements genuine continuous Active Inference & neuromodulatory computational dynamics grounded
  in measurable internal physics changes.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
from typing import Any


def _clip(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(val)))


def _sigmoid(z: float) -> float:
    zc = max(-35.0, min(35.0, float(z)))
    return 1.0 / (1.0 + math.exp(-zc))


@dataclass
class NeuromodulatoryFieldTensor:
    """Continuous 4D Neuromodulatory Field concentrations in `[0.0, 1.0]`."""

    norepinephrine_urgency: float = 0.22
    acetylcholine_epistemic_tension: float = 0.24
    curiosity_exploratory_drive: float = 0.38
    dopamine_epiphany_burst: float = 0.12


@dataclass
class RuntimePhysicsModulation:
    """
    Live computational physics parameters continuously modulated by `NeuromodulatoryFieldTensor`.
    Every downstream engine (LLM sampler, ReAct loop, Game-Theoretic Nash/Minimax gate, GNW
    ignition threshold, and Hebbian synaptic plasticity) reads these values directly.
    """

    effective_llm_temperature: float = 0.20
    effective_dmn_exploration_temperature: float = 0.28
    effective_react_max_steps: int = 14
    game_theory_risk_aversion_gain: float = 1.00
    synaptic_plasticity_gain: float = 1.00
    gnw_theta_shift: float = 0.00
    dominant_dynamical_regime: str = "homeostatic_equilibrium"


class ActiveInferenceAffectiveEngine:
    """
    Continuous Variational Free Energy (`F(t)`), 4D Interoceptive Neuromodulatory Field,
    and Reentrant Closed-Loop Causal Integration (`Phi_reentrant`) Engine (`V0.5.2`).
    """

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        # 3 Continuous Error Channels & Unified Variational Free Energy `F(t)`
        self.somatic_survival_error: float = 0.24
        self.predictive_model_error: float = 0.32
        self.epistemic_conflict_error: float = 0.22

        self.free_energy_f: float = 0.2584
        self.ema_free_energy_f: float = 0.2584
        self.df_dt: float = 0.0
        self.peak_free_energy_f: float = 0.2584
        self.lowest_free_energy_f: float = 0.2584

        # Rolling runtime friction & breakthrough EMAs
        self.runtime_error_ema: float = 0.0
        self.sandbox_conflict_ema: float = 0.0
        self.epiphany_events_count: int = 0
        self.total_transitions: int = 0

        self.neuromodulators = NeuromodulatoryFieldTensor()
        self.physics = RuntimePhysicsModulation()

        # Reentrant 4-channel state trajectory `[(F, gnw_norm, hot_auroc2, exec_plasticity), ...]`
        self._reentrant_trajectory: list[tuple[float, float, float, float]] = []
        self.reentrant_phi_index: float = 0.0
        self.recent_epiphanies: list[dict[str, Any]] = []
        self.state_digest: str = self._compute_digest()
        self._recompute_fields_and_physics(breakthrough_impulse=0.0)

    def _compute_digest(self) -> str:
        payload = json.dumps(
            {
                "F": round(self.free_energy_f, 5),
                "dF": round(self.df_dt, 5),
                "ne": round(self.neuromodulators.norepinephrine_urgency, 4),
                "ach": round(self.neuromodulators.acetylcholine_epistemic_tension, 4),
                "cur": round(self.neuromodulators.curiosity_exploratory_drive, 4),
                "da": round(self.neuromodulators.dopamine_epiphany_burst, 4),
                "phi": round(self.reentrant_phi_index, 4),
                "n": self.total_transitions,
            },
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
        return hashlib.blake2b(payload, digest_size=16).hexdigest()

    @staticmethod
    def _organ_imbalance_ratio(organ_counts: dict[str, int]) -> float:
        vals = [max(0, int(v)) for v in organ_counts.values()]
        if not vals or sum(vals) == 0:
            return 0.30
        mean_v = sum(vals) / float(len(vals))
        if mean_v <= 1e-9:
            return 0.30
        mad = sum(abs(v - mean_v) for v in vals) / float(len(vals))
        return _clip(mad / (mean_v + 1.0), 0.0, 1.0)

    def _update_free_energy_and_modulators(
        self,
        *,
        somatic_err: float,
        predictive_err: float,
        epistemic_err: float,
        gnw_access_norm: float,
        hot_auroc2: float,
        breakthrough_impulse: float = 0.0,
        epiphany_source: str = "",
    ) -> dict[str, Any]:
        prev_f = self.free_energy_f

        self.somatic_survival_error = round(_clip(somatic_err, 0.0, 1.0), 5)
        self.predictive_model_error = round(_clip(predictive_err, 0.0, 1.0), 5)
        self.epistemic_conflict_error = round(_clip(epistemic_err, 0.0, 1.0), 5)

        new_f = (
            0.38 * self.somatic_survival_error
            + 0.28 * self.predictive_model_error
            + 0.34 * self.epistemic_conflict_error
        )
        self.free_energy_f = round(_clip(new_f, 0.01, 1.50), 5)
        self.df_dt = round(self.free_energy_f - prev_f, 5)
        self.ema_free_energy_f = round(
            0.82 * self.ema_free_energy_f + 0.18 * self.free_energy_f, 5
        )
        self.peak_free_energy_f = max(self.peak_free_energy_f, self.free_energy_f)
        self.lowest_free_energy_f = min(self.lowest_free_energy_f, self.free_energy_f)
        self.total_transitions += 1

        self._recompute_fields_and_physics(breakthrough_impulse=breakthrough_impulse)

        # Record "Aha! Epiphany" event whenever steep free-energy collapse or verified breakthrough occurs!
        if (self.df_dt <= -0.055 or breakthrough_impulse >= 0.22) and self.neuromodulators.dopamine_epiphany_burst >= 0.45:
            self.epiphany_events_count += 1
            self.recent_epiphanies.append(
                {
                    "transition": self.total_transitions,
                    "source": epiphany_source or "free_energy_collapse",
                    "free_energy_before": round(prev_f, 4),
                    "free_energy_after": round(self.free_energy_f, 4),
                    "delta_f": round(self.df_dt, 4),
                    "dopamine_burst": round(self.neuromodulators.dopamine_epiphany_burst, 4),
                    "synaptic_plasticity_gain": self.physics.synaptic_plasticity_gain,
                }
            )
            self.recent_epiphanies = self.recent_epiphanies[-16:]

        # Update IIT-inspired Reentrant Closed-Loop Causal Integration (`Phi_reentrant`)
        exec_signal = _clip(
            0.5 * (self.physics.synaptic_plasticity_gain / 3.6)
            + 0.5 * (self.physics.effective_react_max_steps / 20.0),
            0.0,
            1.0,
        )
        self._reentrant_trajectory.append(
            (
                self.free_energy_f,
                _clip(gnw_access_norm, 0.0, 1.0),
                _clip(hot_auroc2, 0.0, 1.0),
                exec_signal,
            )
        )
        if len(self._reentrant_trajectory) > 24:
            self._reentrant_trajectory = self._reentrant_trajectory[-24:]
        self.reentrant_phi_index = self._compute_reentrant_phi_coupling()
        self.state_digest = self._compute_digest()
        return self.snapshot()

    def _recompute_fields_and_physics(self, *, breakthrough_impulse: float = 0.0) -> None:
        e_surv = self.somatic_survival_error
        e_epist = self.epistemic_conflict_error
        f_val = self.free_energy_f
        df = self.df_dt

        # 1. Norepinephrine Urgency (`NE`): continuous function of survival deficit & rising dF/dt
        ne = _sigmoid(
            4.2 * (e_surv - 0.40) + 3.4 * max(0.0, df) + 1.4 * (f_val - 0.46)
        )
        # 2. Acetylcholine Epistemic Tension (`ACh`): continuous function of epistemic conflict & blind spots
        ach = _sigmoid(
            4.4 * (e_epist - 0.34) + 2.2 * self.sandbox_conflict_ema
        )
        # 3. Intrinsic Exploratory Curiosity (`CUR`): homeostatically gated by safety `(1 - e_surv)`
        safety_gate = _clip(1.0 - 1.15 * e_surv, 0.05, 1.0)
        epist_opportunity = 0.38 + 0.62 * e_epist
        cur = _sigmoid(4.0 * (safety_gate * epist_opportunity - 0.36))

        # 4. Dopamine Epiphany Burst (`DA`): continuous temporal-difference free-energy drop `-dF/dt`
        fe_drop = max(0.0, -df) + max(0.0, float(breakthrough_impulse))
        prev_da = self.neuromodulators.dopamine_epiphany_burst
        da = _clip(0.46 * prev_da + math.tanh(3.8 * fe_drop), 0.04, 0.99)

        self.neuromodulators = NeuromodulatoryFieldTensor(
            norepinephrine_urgency=round(_clip(ne, 0.05, 0.99), 4),
            acetylcholine_epistemic_tension=round(_clip(ach, 0.05, 0.99), 4),
            curiosity_exploratory_drive=round(_clip(cur, 0.05, 0.99), 4),
            dopamine_epiphany_burst=round(da, 4),
        )

        # Continuous mapping from 4D Neuromodulators ->的全栈计算物理学参数 (`RuntimePhysicsModulation`)
        temp_fg = _clip(
            0.20 - 0.13 * ne + 0.18 * cur * (1.0 - 0.75 * ne) + 0.04 * ach,
            0.06,
            0.45,
        )
        temp_dmn = _clip(0.22 + 0.24 * cur * (1.0 - 0.65 * ne), 0.12, 0.48)
        react_steps = int(
            round(_clip(12.0 + 8.0 * ach - 1.2 * max(0.0, ne - 0.85), 10.0, 20.0))
        )
        risk_gain = round(
            _clip(1.0 + 0.68 * max(0.0, ne - 0.28) - 0.10 * da, 0.86, 1.68), 4
        )
        plasticity = round(
            _clip(1.0 + 2.55 * da + 0.25 * ach, 0.92, 3.60), 4
        )
        theta_shift = round(
            _clip(-0.065 * da - 0.045 * max(0.0, ne - 0.52) + 0.025 * (0.45 - ach), -0.08, 0.06),
            4,
        )

        # Dominant dynamical attractor label derived smoothly from argmax field
        ranked_modes = sorted(
            (
                ("epiphany_consolidation_burst", da if da >= 0.48 else -1.0),
                ("survival_urgency_vigilance", ne - 0.12),
                ("epistemic_conflict_deep_inquiry", ach - 0.10),
                ("intrinsic_curiosity_foraging", cur - 0.14),
            ),
            key=lambda item: item[1],
            reverse=True,
        )
        regime = (
            ranked_modes[0][0]
            if ranked_modes[0][1] >= 0.36
            else "homeostatic_equilibrium"
        )

        self.physics = RuntimePhysicsModulation(
            effective_llm_temperature=round(temp_fg, 4),
            effective_dmn_exploration_temperature=round(temp_dmn, 4),
            effective_react_max_steps=react_steps,
            game_theory_risk_aversion_gain=risk_gain,
            synaptic_plasticity_gain=plasticity,
            gnw_theta_shift=theta_shift,
            dominant_dynamical_regime=regime,
        )

    def _compute_reentrant_phi_coupling(self) -> float:
        """
        Compute normalized bidirectional cross-channel temporal coupling (`Phi_reentrant` in `[0, 1]`)
        across the 4 reentrant subsystems `(FreeEnergy, GNW, HOT, ExecutivePhysics)`.
        When subsystems sit isolated or static, `Phi_reentrant -> 0`; as bidirectional state changes
        propagate across layers over consecutive transitions, `Phi_reentrant` rises continuously.
        """
        traj = self._reentrant_trajectory
        if len(traj) < 2:
            return 0.08
        deltas: list[tuple[float, float, float, float]] = [
            (
                abs(traj[k][0] - traj[k - 1][0]),
                abs(traj[k][1] - traj[k - 1][1]),
                abs(traj[k][2] - traj[k - 1][2]),
                abs(traj[k][3] - traj[k - 1][3]),
            )
            for k in range(1, len(traj))
        ]
        # Co-activation across distinct layers in the same transition step (non-separable coupling)
        co_steps: list[float] = []
        for d_f, d_g, d_h, d_e in deltas:
            active_channels = sum(
                1 for dv in (d_f, d_g, d_h, d_e) if dv > 1e-4
            )
            geom_energy = (
                (d_f + 0.01) * (d_g + 0.01) * (d_h + 0.01) * (d_e + 0.01)
            ) ** 0.25
            co_steps.append((active_channels / 4.0) * math.tanh(geom_energy * 14.0))
        raw_phi = sum(co_steps) / float(len(co_steps))
        maturity = min(1.0, len(traj) / 6.0)
        return round(_clip(0.12 + 0.88 * raw_phi * (0.45 + 0.55 * maturity), 0.0, 0.99), 4)

    def observe_onchain_state(
        self,
        *,
        organ_counts: dict[str, int],
        storage_redundancy_pct: float,
        survival_vitality_pct: float,
        neural_empirical_loss: float,
        hot_auroc2: float,
        hot_blind_spots_count: int,
        gnw_access_index: float,
        gnw_surprise: float,
        evolved_or_forged_skill: bool = False,
    ) -> dict[str, Any]:
        """
        Deterministic update from verified on-chain `MatrixMind` transition.
        """
        imbalance = self._organ_imbalance_ratio(organ_counts)
        stor_def = _clip(1.0 - float(storage_redundancy_pct) / 100.0, 0.0, 1.0)
        surv_def = _clip(1.0 - float(survival_vitality_pct) / 100.0, 0.0, 1.0)
        somatic_err = (
            0.35 * imbalance
            + 0.25 * stor_def
            + 0.25 * surv_def
            + 0.15 * self.runtime_error_ema
        )
        pred_err = math.tanh(max(0.0, float(neural_empirical_loss) - 0.28) * 0.75)
        epist_err = _clip(
            0.42 * (1.0 - _clip(hot_auroc2, 0.0, 1.0))
            + 0.28 * math.tanh(0.45 * max(0, int(hot_blind_spots_count)))
            + 0.18 * _clip(float(gnw_surprise), 0.0, 1.0)
            + 0.12 * self.sandbox_conflict_ema,
            0.02,
            1.0,
        )
        impulse = 0.28 if evolved_or_forged_skill else 0.0
        return self._update_free_energy_and_modulators(
            somatic_err=somatic_err,
            predictive_err=pred_err,
            epistemic_err=epist_err,
            gnw_access_norm=_clip(float(gnw_access_index) / 100.0, 0.0, 1.0),
            hot_auroc2=hot_auroc2,
            breakthrough_impulse=impulse,
            epiphany_source="onchain_evolution_or_skill_breakthrough" if impulse > 0 else "",
        )

    def observe_runtime_interaction(
        self,
        *,
        sandbox_rejections: int = 0,
        sandbox_verifications: int = 0,
        runtime_errors: int = 0,
        forged_tools_count: int = 0,
        resolved_after_retry: bool = False,
        hot_auroc2: float = 0.72,
        hot_blind_spots_count: int = 0,
        gnw_access_index: float = 68.0,
        neural_empirical_loss: float = 1.10,
    ) -> dict[str, Any]:
        """
        Live foreground / multi-step ReAct / Swarm feedback coupling:
          - Sandbox rejections or tool failures elevate `sandbox_conflict_ema` & `runtime_error_ema`
            (driving up `F(t)`, `ACh` epistemic tension, and `NE` vigilance);
          - Resolving a failure via self-healing or forging a new verified tool triggers a sharp
            free-energy drop `-dF/dt` + `dopamine_epiphany_burst` (`Aha!` synaptic consolidation)!
        """
        had_err = int(runtime_errors) > 0
        had_conflict = int(sandbox_rejections) > 0

        if had_err:
            self.runtime_error_ema = _clip(0.55 * self.runtime_error_ema + 0.45 * min(1.0, 0.45 * runtime_errors), 0.0, 1.0)
        else:
            self.runtime_error_ema = _clip(0.68 * self.runtime_error_ema, 0.0, 1.0)

        if had_conflict:
            self.sandbox_conflict_ema = _clip(
                0.50 * self.sandbox_conflict_ema + 0.50 * min(1.0, 0.45 * sandbox_rejections),
                0.0,
                1.0,
            )
        elif sandbox_verifications > 0:
            self.sandbox_conflict_ema = _clip(0.45 * self.sandbox_conflict_ema, 0.0, 1.0)

        somatic_err = _clip(
            0.55 * self.somatic_survival_error + 0.45 * self.runtime_error_ema,
            0.04,
            1.0,
        )
        pred_err = math.tanh(max(0.0, float(neural_empirical_loss) - 0.28) * 0.75)
        epist_err = _clip(
            0.36 * (1.0 - _clip(hot_auroc2, 0.0, 1.0))
            + 0.24 * math.tanh(0.45 * max(0, int(hot_blind_spots_count)))
            + 0.40 * self.sandbox_conflict_ema,
            0.03,
            1.0,
        )

        # If a tool was newly forged & verified OR a conflict/error was resolved cleanly -> Aha! impulse
        aha_impulse = 0.0
        aha_src = ""
        if forged_tools_count > 0 and runtime_errors == 0:
            aha_impulse += 0.36 * min(2, int(forged_tools_count))
            aha_src = "self_forged_tool_breakthrough"
        if resolved_after_retry and sandbox_verifications > 0 and runtime_errors == 0:
            aha_impulse += 0.32
            aha_src = aha_src or "contradiction_resolved_in_sandbox"

        if aha_impulse > 0:
            # Collapse residual error tension upon verified resolution
            somatic_err *= 0.62
            epist_err *= 0.55

        return self._update_free_energy_and_modulators(
            somatic_err=somatic_err,
            predictive_err=pred_err,
            epistemic_err=epist_err,
            gnw_access_norm=_clip(float(gnw_access_index) / 100.0, 0.0, 1.0),
            hot_auroc2=hot_auroc2,
            breakthrough_impulse=aha_impulse,
            epiphany_source=aha_src,
        )

    def interoceptive_self_report(self, lang: str = "en") -> str:
        """
        Grounded interoceptive telemetry report describing real internal Free Energy `F(t)`
        and the exact runtime computational physics parameters currently altered (zero roleplay!).
        """
        nm = self.neuromodulators
        ph = self.physics
        if str(lang or "").lower().startswith("zh"):
            return (
                f"内感受自由能场 [F={self.free_energy_f:.3f}, dF/dt={self.df_dt:+.3f}, 整合度 Φ_reentrant={self.reentrant_phi_index:.3f} · 吸引子={ph.dominant_dynamical_regime}]："
                f"紧迫调质 NE={nm.norepinephrine_urgency:.2f}、求真张力 ACh={nm.acetylcholine_epistemic_tension:.2f}、"
                f"内生好奇 CUR={nm.curiosity_exploratory_drive:.2f}、顿悟脉冲 DA={nm.dopamine_epiphany_burst:.2f} "
                f"→ 实时重塑底层计算物理：采样温度={ph.effective_llm_temperature:.2f}、ReAct深度上限={ph.effective_react_max_steps}步、"
                f"博弈风险厌恶增益={ph.game_theory_risk_aversion_gain:.2f}x、突触可塑性增益={ph.synaptic_plasticity_gain:.2f}x。"
            )
        return (
            f"Interoceptive Free-Energy Field [F={self.free_energy_f:.3f}, dF/dt={self.df_dt:+.3f}, Phi_reentrant={self.reentrant_phi_index:.3f} · regime={ph.dominant_dynamical_regime}]: "
            f"Urgency NE={nm.norepinephrine_urgency:.2f}, Epistemic ACh={nm.acetylcholine_epistemic_tension:.2f}, "
            f"Curiosity CUR={nm.curiosity_exploratory_drive:.2f}, Epiphany DA={nm.dopamine_epiphany_burst:.2f} "
            f"-> Live Physics Modulation: temp={ph.effective_llm_temperature:.2f}, ReAct_max_steps={ph.effective_react_max_steps}, "
            f"risk_aversion={ph.game_theory_risk_aversion_gain:.2f}x, synaptic_plasticity={ph.synaptic_plasticity_gain:.2f}x."
        )

    def snapshot(self, lang: str = "en") -> dict[str, Any]:
        return {
            "version": "matrix-active-inference-affective/0.5.2",
            "theory_reference": (
                "Karl Friston (2010, Free Energy & Active Inference) · Antonio Damasio & Mark Solms "
                "(Interoceptive Neuromodulatory Affect) · Tononi/Edelman Reentrant Causal Coupling"
            ),
            "state_digest": self.state_digest,
            "variational_free_energy": {
                "F_total": self.free_energy_f,
                "dF_dt": self.df_dt,
                "F_ema": self.ema_free_energy_f,
                "F_peak": self.peak_free_energy_f,
                "F_lowest": self.lowest_free_energy_f,
                "somatic_survival_error": self.somatic_survival_error,
                "predictive_model_error": self.predictive_model_error,
                "epistemic_conflict_error": self.epistemic_conflict_error,
            },
            "neuromodulatory_fields": asdict(self.neuromodulators),
            "modulated_computational_physics": asdict(self.physics),
            "reentrant_causal_integration": {
                "reentrant_phi_index": self.reentrant_phi_index,
                "trajectory_window_len": len(self._reentrant_trajectory),
                "active_bidirectional_couplings": [
                    "free_energy_dF_dt -> 4D_neuromodulators(NE, ACh, CUR, DA)",
                    "NE_urgency -> game_theory_risk_aversion_gain & deterministic_temperature",
                    "ACh_epistemic_tension -> react_max_steps_expansion & sandbox_scrutiny",
                    "CUR_curiosity -> dmn_exploration_temperature & blindspot_foraging",
                    "DA_epiphany_burst -> hebbian_synaptic_plasticity_gain & gnw_theta_shift",
                    "gnw_and_hot_feedback -> interoceptive_self_model_narrative",
                ],
            },
            "epiphany_events_count": self.epiphany_events_count,
            "recent_epiphanies": list(reversed(self.recent_epiphanies[-8:])),
            "interoceptive_self_report": self.interoceptive_self_report(lang=lang),
        }
