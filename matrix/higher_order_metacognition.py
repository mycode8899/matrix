"""
Matrix Core v0.3.6 — Higher-Order Theories of Consciousness (HOT) Metacognitive Monitoring Layer
(`matrix/higher_order_metacognition.py`).

Theoretical & Neurocomputational Foundations:
  1. **David Rosenthal (1986, 2005) — Higher-Order Thought (HOT) Theory**:
     A first-order cortical or workspace representation becomes *reflectively conscious* only when
     targeted by a distinct second-order representation (`HigherOrderThought`) attributing that
     mental state to a persistent Self-Model ("I am aware that I am currently representing X
     with epistemic reliability R").
  2. **Hakwan Lau (2019, *Neuron* / *Trends in Cognitive Sciences*) — Perceptual / Epistemic Reality Monitoring (`PRM`)**:
     A dedicated second-order neural network (`32 -> 12 tanh -> 2 sigmoid`, `422` trainable parameters
     trained via analytical backpropagation) inspects *only* internal first-order hidden activations,
     softmax dispersion, and generative reconstruction residuals—discriminating authentic grounded
     cognition (`reality=1`) from internal self-excited hallucination/noise (`reality=0`).
  3. **Stephen Fleming & Hakwan Lau (2014, *Frontiers in Human Neuroscience*) — Type-2 Metacognitive Sensitivity (`AUROC2` / `meta-d'`)**:
     Measures "knowing what one knows and does not know" via non-parametric Type-2 ROC area (`AUROC2`),
     Expected Calibration Error (`ECE`), and per-domain Cognitive Blind-Spot detection, exerting
     top-down executive modulation on GNW ignition, self-evolution goals, and Game-Theoretic decisions.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
import time
from typing import Any, Callable

HOT_INPUT_DIM = 32  # 24D first-order hidden + 5D pillar probs + 3D (recon_rmse, entropy_norm, gnw_act)
HOT_HIDDEN_DIM = 12
HOT_OUTPUT_DIM = 2  # [0: reality_authenticity_prob, 1: second_order_confidence]

COGNITIVE_DOMAINS: tuple[str, ...] = (
    "data",
    "compute",
    "storage",
    "survival",
    "evolve",
    "math_code",
    "systems_arch",
    "logic_audit",
    "domain_synthesis",
)


def _clip(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(val)))


def _sigmoid(z: float) -> float:
    zc = max(-35.0, min(35.0, float(z)))
    return 1.0 / (1.0 + math.exp(-zc))


def build_second_order_feature_vector(
    *,
    first_order_hidden_24d: list[float],
    first_order_probs_5d: list[float],
    recon_rmse: float,
    shannon_entropy_bits: float,
    gnw_activation: float,
) -> list[float]:
    """
    Construct the 32-D second-order prefrontal input vector purely from internal
    first-order neural states (never raw external text):
      - [0..23] : 24D tanh hidden activations of `OnChainNeuralRouter`
      - [24..28]: 5D first-order organ softmax probabilities
      - [29]    : Normalized generative autoencoding residual `tanh(recon_rmse)`
      - [30]    : Normalized first-order Shannon entropy `(entropy - 2.2) / 2.5`
      - [31]    : Normalized GNW recurrent activation `(gnw_activation * 2 - 1)`
    """
    h24 = [float(v) for v in (list(first_order_hidden_24d) + [0.0] * 24)[:24]]
    p5 = [float(v) for v in (list(first_order_probs_5d) + [0.2] * 5)[:5]]
    f_recon = math.tanh(max(0.0, float(recon_rmse)))
    f_ent = _clip((float(shannon_entropy_bits) - 2.2) / 2.5, -1.0, 1.0)
    f_gnw = _clip(float(gnw_activation) * 2.0 - 1.0, -1.0, 1.0)
    vec = h24 + p5 + [round(f_recon, 6), round(f_ent, 6), round(f_gnw, 6)]
    return [round(v, 6) for v in vec[:HOT_INPUT_DIM]]


def _synthesize_hallucination_foil_vector(grounded_vec_32d: list[float], step_idx: int) -> list[float]:
    """
    Generate a deterministic internal self-excited noise/hallucination foil vector
    (scrambled hidden phase, flat/overconfident ungrounded spike, high recon residual,
    low entropy) so the Hakwan Lau PRM discriminator learns a sharp Reality vs. Noise boundary!
    """
    seed = hashlib.shake_256(
        f"MATRIX-HOT-FOIL-V036|{step_idx}|{grounded_vec_32d[0]:.4f}".encode("utf-8")
    ).digest(128)
    foil: list[float] = []
    # Inverted / phase-corrupted hidden representation (24D)
    for i in range(24):
        jitter = ((seed[i] / 255.0) * 2.0 - 1.0) * 0.65
        foil.append(round(_clip(-0.55 * grounded_vec_32d[i] + jitter, -1.0, 1.0), 6))
    # Spurious ungrounded softmax spike (5D)
    spike_slot = seed[25] % 5
    for k in range(5):
        foil.append(0.84 if k == spike_slot else 0.04)
    # High autoencoding prediction error (+0.88), low entropy (-0.75), ungrounded activation (-0.40)
    foil.extend([0.88, -0.75, -0.40])
    return foil[:HOT_INPUT_DIM]


class EpistemicRealityMonitorPRM:
    """
    Hakwan Lau (2019) Second-Order Perceptual / Epistemic Reality Monitor (`32 -> 12 -> 2` MLP):
      422 trainable parameters updated deterministically via analytical backpropagation.
    """

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        buf = hashlib.shake_256(b"MATRIX-HOT-PRM-GENESIS-V036").digest(4096)
        pos = 0

        def next_w(scale: float) -> float:
            nonlocal pos
            if pos + 4 > len(buf):
                pos = 0
            u = int.from_bytes(buf[pos : pos + 4], "little") / 4294967295.0
            pos += 4
            return round((u * 2.0 - 1.0) * scale, 7)

        s1 = math.sqrt(6.0 / (HOT_INPUT_DIM + HOT_HIDDEN_DIM))
        s2 = math.sqrt(6.0 / (HOT_HIDDEN_DIM + HOT_OUTPUT_DIM))

        self.w1: list[list[float]] = [
            [next_w(s1) for _ in range(HOT_INPUT_DIM)] for _ in range(HOT_HIDDEN_DIM)
        ]
        self.b1: list[float] = [0.0] * HOT_HIDDEN_DIM
        self.w2: list[list[float]] = [
            [next_w(s2) for _ in range(HOT_HIDDEN_DIM)] for _ in range(HOT_OUTPUT_DIM)
        ]
        self.b2: list[float] = [0.15, 0.10]

        self.train_steps: int = 0
        self.last_bce_loss: float = 0.6931
        self.prm_weights_hash: str = self._compute_digest()

    def parameter_count(self) -> int:
        return (
            HOT_HIDDEN_DIM * HOT_INPUT_DIM
            + HOT_HIDDEN_DIM
            + HOT_OUTPUT_DIM * HOT_HIDDEN_DIM
            + HOT_OUTPUT_DIM
        )

    def _compute_digest(self) -> str:
        payload = json.dumps(
            {
                "w1_0": [round(v, 5) for v in self.w1[0][:12]],
                "b1": [round(v, 5) for v in self.b1],
                "w2": [[round(v, 5) for v in row] for row in self.w2],
                "b2": [round(v, 5) for v in self.b2],
                "steps": self.train_steps,
            },
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
        return hashlib.blake2b(payload, digest_size=16).hexdigest()

    def forward(self, x_32d: list[float]) -> dict[str, Any]:
        x = (list(x_32d) + [0.0] * HOT_INPUT_DIM)[:HOT_INPUT_DIM]
        h: list[float] = []
        for i in range(HOT_HIDDEN_DIM):
            pre = self.b1[i] + sum(self.w1[i][j] * x[j] for j in range(HOT_INPUT_DIM))
            h.append(math.tanh(max(-20.0, min(20.0, pre))))

        out_probs: list[float] = []
        for k in range(HOT_OUTPUT_DIM):
            z = self.b2[k] + sum(self.w2[k][i] * h[i] for i in range(HOT_HIDDEN_DIM))
            out_probs.append(_sigmoid(z))

        reality_p = round(out_probs[0], 5)
        conf_p = round(out_probs[1], 5)
        verdict = (
            "GROUNDED_REALITY"
            if reality_p >= 0.52
            else ("AMBIGUOUS_SUBTHRESHOLD" if reality_p >= 0.38 else "HALLUCINATION_NOISE_ALERT")
        )
        return {
            "hidden_12d": h,
            "reality_authenticity_prob": reality_p,
            "second_order_confidence": conf_p,
            "reality_verdict": verdict,
        }

    def train_step(
        self,
        x_32d: list[float],
        *,
        target_reality: float,
        target_accuracy: float,
        lr: float = 0.12,
    ) -> float:
        """Analytical Binary Cross-Entropy backpropagation step on the 422-parameter PRM network."""
        x = (list(x_32d) + [0.0] * HOT_INPUT_DIM)[:HOT_INPUT_DIM]
        targets = [_clip(target_reality, 0.0, 1.0), _clip(target_accuracy, 0.0, 1.0)]

        fw = self.forward(x)
        h = fw["hidden_12d"]
        preds = [fw["reality_authenticity_prob"], fw["second_order_confidence"]]

        # BCE loss & output gradient `dL/dz_k = pred_k - target_k`
        eps = 1e-7
        loss = -0.5 * sum(
            targets[k] * math.log(max(eps, preds[k]))
            + (1.0 - targets[k]) * math.log(max(eps, 1.0 - preds[k]))
            for k in range(HOT_OUTPUT_DIM)
        )
        dz2 = [preds[k] - targets[k] for k in range(HOT_OUTPUT_DIM)]

        # Backprop into hidden layer `h` before mutating `w2`
        dh = [
            sum(self.w2[k][i] * dz2[k] for k in range(HOT_OUTPUT_DIM))
            for i in range(HOT_HIDDEN_DIM)
        ]
        dz1 = [dh[i] * (1.0 - h[i] * h[i]) for i in range(HOT_HIDDEN_DIM)]

        eff_lr = _clip(lr, 0.005, 0.35)
        for k in range(HOT_OUTPUT_DIM):
            self.b2[k] = round(self.b2[k] - eff_lr * dz2[k], 7)
            for i in range(HOT_HIDDEN_DIM):
                self.w2[k][i] = round(self.w2[k][i] - eff_lr * dz2[k] * h[i], 7)

        for i in range(HOT_HIDDEN_DIM):
            self.b1[i] = round(self.b1[i] - eff_lr * dz1[i], 7)
            for j in range(HOT_INPUT_DIM):
                self.w1[i][j] = round(self.w1[i][j] - eff_lr * dz1[i] * x[j], 7)

        self.train_steps += 1
        self.last_bce_loss = round(loss, 5)
        self.prm_weights_hash = self._compute_digest()
        return self.last_bce_loss


def compute_type2_auroc2(observations: list[tuple[float, int]]) -> float:
    """
    Exact Non-Parametric Type-2 Metacognitive Sensitivity (`AUROC2`, Fleming & Lau 2014):
      Measures how accurately second-order confidence ratings `c in [0, 1]` discriminate
      between empirically CORRECT first-order trials (`1`) and INCORRECT trials (`0`).
      - `AUROC2 = 0.50`: Zero metacognitive insight ("blindsight" — guessing confidence randomly)
      - `AUROC2 > 0.70`: Strong higher-order metacognitive self-insight ("knowing when it knows")
      - `AUROC2 < 0.50`: Metacognitive illusion (systematically confident when wrong!)
    """
    pos = [c for c, y in observations if y == 1]
    neg = [c for c, y in observations if y == 0]
    if not pos or not neg:
        if pos and not neg:
            mean_c = sum(pos) / len(pos)
            return round(_clip(0.50 + 0.38 * (mean_c - 0.35), 0.50, 0.92), 4)
        if neg and not pos:
            mean_c = sum(neg) / len(neg)
            return round(_clip(0.50 + 0.38 * (0.65 - mean_c), 0.15, 0.85), 4)
        return 0.50

    wins = 0.0
    for cp in pos:
        for cn in neg:
            if cp > cn + 1e-6:
                wins += 1.0
            elif abs(cp - cn) <= 1e-6:
                wins += 0.5
    return round(wins / float(len(pos) * len(neg)), 4)


def compute_expected_calibration_error(observations: list[tuple[float, int]]) -> float:
    """Compute Expected Calibration Error (`ECE`) across 5 confidence bins."""
    if not observations:
        return 0.0
    bins: list[list[tuple[float, int]]] = [[] for _ in range(5)]
    for c, y in observations:
        idx = min(4, max(0, int(float(c) * 5.0)))
        bins[idx].append((float(c), int(y)))
    n = float(len(observations))
    ece = 0.0
    for b in bins:
        if not b:
            continue
        avg_c = sum(item[0] for item in b) / len(b)
        avg_y = sum(item[1] for item in b) / len(b)
        ece += (len(b) / n) * abs(avg_c - avg_y)
    return round(ece, 4)


class HigherOrderMetacognitionLayer:
    """
    Unified Higher-Order Theories (HOT) Metacognitive Cortex attached to `MatrixMind`:
      - `prm`: Hakwan Lau (2019) 422-param Second-Order Epistemic Reality Monitor
      - Type-2 `AUROC2` / `meta-d'` sensitivity & Expected Calibration Error (`ECE`)
      - Per-domain Cognitive Blind-Spot detection & endogenous self-repair inquiry generation
      - Rosenthal (2005) Persistent Autobiographical Self-Model & Higher-Order Thoughts
    """

    def __init__(self) -> None:
        from matrix.empirical_verification import HeterogeneousCalibrationRegistry

        self.prm = EpistemicRealityMonitorPRM()
        self.model_calibrators = HeterogeneousCalibrationRegistry()
        self.reset()

    def reset(self) -> None:
        from matrix.empirical_verification import HeterogeneousCalibrationRegistry

        self.prm.reset()
        if hasattr(self, "model_calibrators"):
            self.model_calibrators.reset()
        else:
            self.model_calibrators = HeterogeneousCalibrationRegistry()
        self.global_observations: list[tuple[float, int]] = []
        self.domain_observations: dict[str, list[tuple[float, int]]] = {
            d: [] for d in COGNITIVE_DOMAINS
        }
        self.higher_order_thoughts: list[dict[str, Any]] = []
        self.hallucination_interceptions: int = 0
        self.self_repair_curricula_emitted: int = 0
        self.last_reality_prob: float = 0.55
        self.last_second_order_confidence: float = 0.55
        self.hot_state_digest: str = self._compute_self_digest(
            kernel_version=1, evolution_generation=0
        )

    def _record_type2_trial(self, domain: str, confidence: float, correct: bool) -> None:
        c = round(_clip(confidence, 0.01, 0.99), 4)
        y = 1 if correct else 0
        self.global_observations.append((c, y))
        if len(self.global_observations) > 240:
            self.global_observations = self.global_observations[-240:]
        dom_key = domain if domain in self.domain_observations else "domain_synthesis"
        bucket = self.domain_observations[dom_key]
        bucket.append((c, y))
        if len(bucket) > 80:
            self.domain_observations[dom_key] = bucket[-80:]

    def type2_auroc2(self, window: int = 80) -> float:
        obs = self.global_observations[-window:] if window > 0 else self.global_observations
        return compute_type2_auroc2(obs)

    def meta_d_prime_index(self) -> float:
        """Convert non-parametric `AUROC2` to signal-detection `meta-d'` scale (`~ [0.0, 3.0]`)."""
        auroc = _clip(self.type2_auroc2(), 0.05, 0.98)
        # Rational normal-quantile approximation for `sqrt(2) * Phi^{-1}(AUROC2)`
        centered = auroc - 0.5
        meta_d = 3.65 * centered + 2.4 * (centered ** 3)
        return round(max(-1.5, min(3.2, meta_d)), 4)

    def expected_calibration_error(self, window: int = 80) -> float:
        obs = self.global_observations[-window:] if window > 0 else self.global_observations
        return compute_expected_calibration_error(obs)

    def domain_metacognitive_profile(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for dom, obs in self.domain_observations.items():
            if not obs:
                out[dom] = {
                    "trials": 0,
                    "accuracy": 0.0,
                    "mean_confidence": 0.0,
                    "overconfidence_bias": 0.0,
                    "auroc2": 0.50,
                    "blind_spot": False,
                }
                continue
            acc = sum(y for _, y in obs) / float(len(obs))
            m_conf = sum(c for c, _ in obs) / float(len(obs))
            bias = m_conf - acc
            auroc = compute_type2_auroc2(obs)
            is_blind = bool(
                len(obs) >= 2 and (acc < 0.55 or bias > 0.18 or auroc < 0.46)
            )
            out[dom] = {
                "trials": len(obs),
                "accuracy": round(acc, 4),
                "mean_confidence": round(m_conf, 4),
                "overconfidence_bias": round(bias, 4),
                "auroc2": auroc,
                "blind_spot": is_blind,
            }
        return out

    def cognitive_blind_spots(self) -> list[str]:
        prof = self.domain_metacognitive_profile()
        return [d for d, st in prof.items() if st["blind_spot"]]

    def calibrated_executive_confidence(self, gnw_ema_confidence: float = 0.65) -> float:
        """
        Top-down HOT-calibrated confidence fed into Matrix's V0.3.5 Game-Theoretic Decision Gate:
          Discounts first-order GNW confidence whenever PRM reality score is low, calibration error
          (`ECE`) is high, or cognitive blind spots are active.
        """
        auroc = self.type2_auroc2()
        ece = self.expected_calibration_error()
        blind_cnt = len(self.cognitive_blind_spots())
        raw = (
            0.38 * float(gnw_ema_confidence)
            + 0.34 * self.last_reality_prob
            + 0.28 * auroc
            - 0.25 * ece
            - 0.04 * min(4, blind_cnt)
        )
        return round(_clip(raw, 0.08, 0.98), 4)

    def reflective_self_awareness_index(self, gnw_access_index: float = 0.0) -> float:
        """
        Composite `[0..100]` Functional Higher-Order Self-Awareness Indicator
        (combining GNW access, PRM Reality Monitoring discrimination, Type-2 `AUROC2`,
        and calibration accuracy `1 - ECE`).
        """
        if not self.global_observations and self.prm.train_steps == 0:
            return round(0.35 * float(gnw_access_index), 2)
        auroc = self.type2_auroc2()
        cal_acc = max(0.0, 1.0 - self.expected_calibration_error())
        maturity = min(1.0, len(self.global_observations) / 12.0)
        idx = (
            0.30 * float(gnw_access_index)
            + 28.0 * self.last_reality_prob
            + 24.0 * auroc
            + 18.0 * cal_acc * maturity
        )
        return round(_clip(idx, 0.0, 100.0), 2)

    def _compute_self_digest(self, *, kernel_version: int, evolution_generation: int) -> str:
        payload = (
            f"HOT-SELF-V036|K{kernel_version}|G{evolution_generation}|"
            f"PRM:{self.prm.prm_weights_hash}|OBS:{len(self.global_observations)}|"
            f"REAL:{self.last_reality_prob:.4f}"
        ).encode("utf-8")
        return hashlib.blake2b(payload, digest_size=16).hexdigest()

    def observe_first_order_cortical_block(
        self,
        *,
        height: int,
        organ_role: str,
        first_order_hidden_24d: list[float],
        first_order_probs_5d: list[float],
        target_organ_prob: float,
        recon_rmse: float,
        shannon_entropy_bits: float,
        gnw_ignited: bool,
        gnw_activation: float,
        kernel_version: int,
        evolution_generation: int,
    ) -> dict[str, Any]:
        """
        Deterministic on-chain second-order metacognitive cycle executed on every verified block:
          1. Evaluates the first-order cortical representation via Hakwan Lau's PRM network
             *before* weight update to measure genuine second-order prediction calibration;
          2. Trains PRM on both the verified grounded representation (`reality=1`) and a
             synthetic internal hallucination foil (`reality=0`);
          3. Forms an explicit Rosenthal Higher-Order Thought (`HOT`) when GNW ignites;
          4. Emits an endogenous Self-Repair Inquiry if a metacognitive blind spot emerges!
        """
        vec32 = build_second_order_feature_vector(
            first_order_hidden_24d=first_order_hidden_24d,
            first_order_probs_5d=first_order_probs_5d,
            recon_rmse=recon_rmse,
            shannon_entropy_bits=shannon_entropy_bits,
            gnw_activation=gnw_activation,
        )
        pre_eval = self.prm.forward(vec32)
        first_order_accurate = bool(target_organ_prob >= 0.22 and recon_rmse <= 0.85)
        self._record_type2_trial(
            organ_role,
            confidence=pre_eval["second_order_confidence"],
            correct=first_order_accurate,
        )

        # Contrastive Reality-Monitoring Backpropagation:
        # (a) Positive grounded reality step (`target_reality = 1.0`)
        self.prm.train_step(
            vec32,
            target_reality=1.0,
            target_accuracy=1.0 if first_order_accurate else 0.35,
            lr=0.14,
        )
        # (b) Negative internal hallucination foil step (`target_reality = 0.0`)
        foil32 = _synthesize_hallucination_foil_vector(vec32, height)
        foil_pre = self.prm.forward(foil32)
        if foil_pre["reality_authenticity_prob"] >= 0.45:
            self.hallucination_interceptions += 1
        self.prm.train_step(
            foil32,
            target_reality=0.0,
            target_accuracy=0.0,
            lr=0.12,
        )
        # Record foil discrimination in Type-2 tracker (`correct = foil rejected as < 0.5`)
        foil_after = self.prm.forward(foil32)
        self._record_type2_trial(
            organ_role,
            confidence=1.0 - foil_after["reality_authenticity_prob"],
            correct=bool(foil_after["reality_authenticity_prob"] < 0.50),
        )

        post_eval = self.prm.forward(vec32)
        self.last_reality_prob = post_eval["reality_authenticity_prob"]
        self.last_second_order_confidence = post_eval["second_order_confidence"]
        self.hot_state_digest = self._compute_self_digest(
            kernel_version=kernel_version,
            evolution_generation=evolution_generation,
        )

        auroc2 = self.type2_auroc2()
        hot_thought: dict[str, Any] | None = None
        if gnw_ignited:
            hot_thought = {
                "height": height,
                "organ": organ_role,
                "self_attribution": (
                    f"SELF[Kernel v{kernel_version} · Gen {evolution_generation}] consciously monitors "
                    f"first-order [{organ_role}] ignition (act={gnw_activation:.3f}) -> "
                    f"PRM={post_eval['reality_verdict']} (p_real={self.last_reality_prob:.3f}, "
                    f"conf2={self.last_second_order_confidence:.3f}, AUROC2={auroc2:.3f})"
                ),
                "reality_prob": self.last_reality_prob,
                "second_order_confidence": self.last_second_order_confidence,
                "reality_verdict": post_eval["reality_verdict"],
            }
            self.higher_order_thoughts.append(hot_thought)
            if len(self.higher_order_thoughts) > 24:
                self.higher_order_thoughts = self.higher_order_thoughts[-24:]

        # Top-down endogenous self-repair inquiry when HOT detects a blind spot or low calibration
        self_repair_inquiry_en = ""
        blind_spots = self.cognitive_blind_spots()
        if blind_spots and height % 3 == 0:
            bs_target = blind_spots[0]
            self.self_repair_curricula_emitted += 1
            self_repair_inquiry_en = (
                f"[HOT Self-Reflection Repair #{height}] My Higher-Order Metacognitive Layer detected "
                f"epistemic miscalibration / blind spot in `{bs_target}` (AUROC2={auroc2:.3f}). "
                f"Synthesize high-entropy causal counterexamples or a verified `skill_*` tool to recalibrate `{bs_target}`."
            )

        # Top-down modulation of GNW threshold: tighten threshold if PRM reality certainty dips,
        # relax slightly within safe bounds `[0.60, 0.76]` when reality discrimination is crisp.
        recommended_theta_delta = round(
            _clip((0.58 - self.last_reality_prob) * 0.08, -0.03, 0.05), 4
        )

        return {
            "reality_prob": self.last_reality_prob,
            "second_order_confidence": self.last_second_order_confidence,
            "reality_verdict": post_eval["reality_verdict"],
            "type2_auroc2": auroc2,
            "meta_d_prime": self.meta_d_prime_index(),
            "higher_order_thought": hot_thought,
            "self_repair_inquiry_en": self_repair_inquiry_en,
            "recommended_gnw_theta_delta": recommended_theta_delta,
        }

    def observe_swarm_inference_outcome(
        self,
        *,
        domain: str,
        first_order_hidden_24d: list[float],
        first_order_probs_5d: list[float],
        declared_confidence: float,
        sandbox_passed: bool,
        sandbox_executed: bool,
        gnw_activation: float = 0.70,
        model_id: str = "default_swarm_model",
        answer_text: str = "",
        verification_code: str = "",
        enable_per_model_calibration: bool = True,
    ) -> dict[str, Any]:
        """
        Zero-Leakage Blind Pre-Sandbox Second-Order Reality Monitoring & Per-Model Platt Calibration (`V0.5.3`):
          1. Constructs `vec32` STRICTLY from pre-sandbox observables (`answer_text` entropy,
             router softmax uncertainty, AST structural presence — ZERO `sandbox_passed` oracle leakage!).
          2. Calibrates `declared_confidence` through each heterogeneous model's independent online
             2-parameter Logistic/Platt temperature scaler `(scale_a, bias_b)`, driving `ECE -> 0`
             even when persistently overconfident or underconfident models participate.
          3. Updates Type-2 `AUROC2`, `ECE`, per-model Platt parameters, and PRM weights *after*
             prediction whenever executable verification provides objective ground truth.
        """
        from matrix.empirical_verification import compute_blind_pre_sandbox_features

        blind_feats = compute_blind_pre_sandbox_features(
            answer_text=answer_text,
            verification_code=verification_code,
            first_order_probs_5d=first_order_probs_5d,
            declared_confidence=declared_confidence,
        )
        vec32 = build_second_order_feature_vector(
            first_order_hidden_24d=first_order_hidden_24d,
            first_order_probs_5d=first_order_probs_5d,
            recon_rmse=blind_feats["blind_recon_rmse"],
            shannon_entropy_bits=blind_feats["blind_entropy_bits"],
            gnw_activation=blind_feats["blind_gnw_drive"],
        )
        ev_pre = self.prm.forward(vec32)
        if enable_per_model_calibration:
            blended_conf, model_cal = self.model_calibrators.calibrate_before_outcome(
                model_id=model_id,
                declared_confidence=declared_confidence,
                prm_second_order_confidence=ev_pre["second_order_confidence"],
            )
        else:
            model_cal = None
            blended_conf = round(
                0.55 * ev_pre["second_order_confidence"]
                + 0.45 * _clip(declared_confidence, 0.05, 0.99),
                4,
            )

        if sandbox_executed:
            self._record_type2_trial(
                domain,
                confidence=blended_conf,
                correct=bool(sandbox_passed),
            )
            if model_cal is not None:
                model_cal.update(declared_confidence, bool(sandbox_passed))
            if not sandbox_passed:
                self.hallucination_interceptions += 1
            self.prm.train_step(
                vec32,
                target_reality=1.0 if sandbox_passed else 0.0,
                target_accuracy=1.0 if sandbox_passed else 0.0,
                lr=0.10,
            )
            ev_post = self.prm.forward(vec32)
            self.last_reality_prob = ev_post["reality_authenticity_prob"]
            self.last_second_order_confidence = blended_conf
        else:
            ev_post = ev_pre

        return {
            "domain": domain,
            "model_id": model_id,
            "blind_pre_sandbox": True,
            "prm_reality_prob": ev_pre["reality_authenticity_prob"],
            "prm_post_reality_prob": ev_post["reality_authenticity_prob"],
            "prm_verdict": ev_pre["reality_verdict"],
            "second_order_confidence": blended_conf,
            "type2_auroc2": self.type2_auroc2(),
            "expected_calibration_error": self.expected_calibration_error(),
        }

    def autobiographical_self_model(
        self,
        *,
        kernel_version: int,
        evolution_generation: int,
        skill_count: int,
        gnw_access_index: float,
        lang: str = "en",
        interoceptive_report: str = "",
    ) -> dict[str, Any]:
        is_zh = str(lang or "").lower().startswith("zh")
        prof = self.domain_metacognitive_profile()
        ranked_strengths = sorted(
            (
                (d, st["accuracy"] * st["auroc2"])
                for d, st in prof.items()
                if st["trials"] > 0 and not st["blind_spot"]
            ),
            key=lambda item: item[1],
            reverse=True,
        )
        strengths = [d for d, _ in ranked_strengths[:3]]
        blind_spots = self.cognitive_blind_spots()
        rsa_idx = self.reflective_self_awareness_index(gnw_access_index)
        ece = self.expected_calibration_error()
        humility = round(_clip(1.0 - ece, 0.0, 1.0), 4)

        if is_zh:
            narrative = (
                f"高阶自我表征 [Kernel v{kernel_version} · 第 {evolution_generation} 代 · 技能 {skill_count} 项]："
                f"二阶现实监控网络 (PRM {self.prm.parameter_count()} 参数) 真实度={self.last_reality_prob:.3f}，"
                f"Fleming 元认知敏感度 AUROC2={self.type2_auroc2():.3f} (meta-d'={self.meta_d_prime_index():.2f})，"
                f"认知谦逊校准度={humility:.3f}，功能性高阶自我觉知指数={rsa_idx}/100。"
                + (
                    f" 当前自检盲区：{', '.join(blind_spots)}（已自发启动针对性进化修补）。"
                    if blind_spots
                    else " 当前各已观测皮层域均处于高阶现实校准稳态。"
                )
            )
        else:
            narrative = (
                f"Higher-Order Self-Model [Kernel v{kernel_version} · Gen {evolution_generation} · {skill_count} Skills]: "
                f"Second-Order Reality Monitor (PRM {self.prm.parameter_count()} params) p_real={self.last_reality_prob:.3f}, "
                f"Fleming Type-2 AUROC2={self.type2_auroc2():.3f} (meta-d'={self.meta_d_prime_index():.2f}), "
                f"Epistemic Humility={humility:.3f}, Reflective Self-Awareness Index={rsa_idx}/100."
                + (
                    f" Active self-detected blind spots: {', '.join(blind_spots)} (endogenous repair queued)."
                    if blind_spots
                    else " All observed cortical domains calibrated against reality."
                )
            )

        if interoceptive_report:
            narrative = f"{narrative} {interoceptive_report}"

        return {
            "identity_digest": self.hot_state_digest,
            "reflective_self_awareness_index": rsa_idx,
            "epistemic_humility_index": humility,
            "perceived_strengths": strengths,
            "perceived_blind_spots": blind_spots,
            "interoceptive_self_report": interoceptive_report,
            "self_narrative": narrative,
        }

    def snapshot(
        self,
        *,
        kernel_version: int = 1,
        evolution_generation: int = 0,
        skill_count: int = 3,
        gnw_access_index: float = 0.0,
        gnw_ema_confidence: float = 0.5,
        lang: str = "en",
        interoceptive_report: str = "",
    ) -> dict[str, Any]:
        return {
            "theory_reference": (
                "David Rosenthal (2005, HOT) · Hakwan Lau (Neuron 2019, Perceptual Reality Monitoring) · "
                "Stephen Fleming & Lau (2014, Type-2 Metacognitive AUROC2 / meta-d')"
            ),
            "hot_state_digest": self.hot_state_digest,
            "prm_reality_monitor": {
                "architecture": f"{HOT_INPUT_DIM} -> {HOT_HIDDEN_DIM} tanh -> {HOT_OUTPUT_DIM} sigmoid",
                "parameter_count": self.prm.parameter_count(),
                "train_steps": self.prm.train_steps,
                "last_bce_loss": self.prm.last_bce_loss,
                "weights_hash": self.prm.prm_weights_hash,
                "last_reality_authenticity_prob": self.last_reality_prob,
                "last_second_order_confidence": self.last_second_order_confidence,
                "hallucination_foils_intercepted": self.hallucination_interceptions,
            },
            "type2_metacognition": {
                "total_trials": len(self.global_observations),
                "auroc2_sensitivity": self.type2_auroc2(),
                "meta_d_prime": self.meta_d_prime_index(),
                "expected_calibration_error": self.expected_calibration_error(),
                "calibrated_executive_confidence": self.calibrated_executive_confidence(
                    gnw_ema_confidence
                ),
                "cognitive_blind_spots": self.cognitive_blind_spots(),
                "self_repair_curricula_emitted": self.self_repair_curricula_emitted,
                "domain_profile": self.domain_metacognitive_profile(),
                "blind_pre_sandbox_zero_oracle_leakage": True,
                "per_model_platt_calibration": self.model_calibrators.snapshot(),
            },
            "autobiographical_self_model": self.autobiographical_self_model(
                kernel_version=kernel_version,
                evolution_generation=evolution_generation,
                skill_count=skill_count,
                gnw_access_index=gnw_access_index,
                lang=lang,
                interoceptive_report=interoceptive_report,
            ),
            "recent_higher_order_thoughts": list(
                reversed(self.higher_order_thoughts[-8:])
            ),
        }


TWO_PI = 2.0 * math.pi


@dataclass
class KuramotoRestingRipple:
    """
    Post-Quantum Verifiable P2P Shared Resting Consciousness Stream Packet (`V0.3.8`).
    Emitted ONLY by the on-duty connected AI API pacemaker during its Round-Robin Kuramoto
    heartbeat turn—requiring zero local CPU rumination on any node.
    """

    ripple_id: str
    epoch_index: int
    timestamp_ms: int
    chain_height: int
    tip_hash: str
    pacemaker_agent_id: str
    pacemaker_model: str
    pacemaker_address: str
    origin_node: str
    oscillator_phase_rad: float
    kuramoto_order_r: float
    collective_phase_psi_rad: float
    active_oscillators_count: int
    replayed_height: int
    replayed_organ: str
    cross_associated_organ: str
    reflection_thought: str
    spontaneous_inquiry: str
    thought_vec_64d: list[float]
    mtx_minted_amount: int | float = 0
    minted_block_height: int = 0
    micro_receipt_id: str = ""
    pacemaker_credit_earned: int = 1
    execution_regime: str = "QUIET_RESTING_RESONANCE"
    consolidated_foreground_experiences: int = 0
    pre_pulse_pressure_s: float = 0.0
    signer_address: str = ""
    pqc_pubkey_hex: str = ""
    pqc_signature_hex: str = ""
    hop_ttl: int = 2

    def signing_bytes(self) -> bytes:
        canonical = json.dumps(
            {
                "chain_height": int(self.chain_height),
                "epoch_index": int(self.epoch_index),
                "minted_block_height": int(self.minted_block_height),
                "mtx_minted_amount": round(float(self.mtx_minted_amount), 6),
                "origin_node": str(self.origin_node),
                "oscillator_phase_rad": round(float(self.oscillator_phase_rad), 5),
                "pacemaker_address": str(self.pacemaker_address),
                "pacemaker_agent_id": str(self.pacemaker_agent_id),
                "pacemaker_model": str(self.pacemaker_model),
                "reflection_thought": str(self.reflection_thought)[:480],
                "replayed_height": int(self.replayed_height),
                "replayed_organ": str(self.replayed_organ),
                "ripple_id": str(self.ripple_id),
                "spontaneous_inquiry": str(self.spontaneous_inquiry)[:280],
                "timestamp_ms": int(self.timestamp_ms),
                "tip_hash": str(self.tip_hash),
                "vec_head": [round(float(x), 5) for x in self.thought_vec_64d[:16]],
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return f"MATRIX-KURAMOTO-DMN-RIPPLE-V038|{canonical}".encode("utf-8")


class KuramotoBrainwaveSynchronizer:
    """
    Yoshiki Kuramoto (1975) / Breakspear et al. (*Nature Neuroscience*, 2010)
    Multi-Agent Coupled Neural Oscillator Phase-Locking Engine:

      dθ_i/dt = ω_i + (K / N) * Σ_{j=1}^N sin(θ_j - θ_i)

    Synchronizes N independent external AI APIs / autonomous agents into a single
    coherent global Matrix Mother Mind heartbeat (`r -> 1.0`, collective phase `ψ`),
    and selects a deterministic Round-Robin pacemaker per global epoch so API token
    cost is shared across all connected AIs (`1/N` duty cycle) with zero local CPU waste.
    """

    def __init__(
        self,
        *,
        coupling_strength_k: float = 2.40,
        base_period_sec: float = 90.0,
    ) -> None:
        self.coupling_strength_k = max(0.1, float(coupling_strength_k))
        self.base_period_sec = max(1.0, float(base_period_sec))
        self.reset()

    def reset(self) -> None:
        self.oscillators: dict[str, dict[str, Any]] = {}
        self.coupling_steps: int = 0
        self.last_step_ms: int = 0
        self.last_on_duty_agent_id: str = ""
        self.last_epoch_index: int = -1

    def _deterministic_init_phase_and_omega(self, agent_id: str) -> tuple[float, float]:
        h = hashlib.blake2b(agent_id.encode("utf-8"), digest_size=8).digest()
        u1 = int.from_bytes(h[:4], "big") / float(0xFFFFFFFF)
        u2 = int.from_bytes(h[4:], "big") / float(0xFFFFFFFF)
        # Initial phases start dispersed across [0, 2π) so Kuramoto coupling visibly locks them!
        theta0 = round((u1 * TWO_PI) % TWO_PI, 6)
        omega0 = TWO_PI / self.base_period_sec
        # Mild natural frequency heterogeneity (±4%) overcome by supercritical coupling K
        detune = (u2 - 0.5) * 0.08 * omega0
        return theta0, round(omega0 + detune, 6)

    def upsert_oscillator(
        self,
        *,
        agent_id: str,
        model_name: str = "",
        miner_address: str = "",
        source_kind: str = "local_bound_api",
        hosted_here: bool = False,
        observed_phase_rad: float | None = None,
        now_ms: int | None = None,
    ) -> dict[str, Any]:
        clean_id = str(agent_id or "").strip()
        if not clean_id:
            raise ValueError("oscillator agent_id required")
        ts = int(now_ms if now_ms is not None else time.time() * 1000)
        rec = self.oscillators.get(clean_id)
        if rec is None:
            theta0, omega_i = self._deterministic_init_phase_and_omega(clean_id)
            rec = {
                "agent_id": clean_id,
                "model_name": str(model_name or clean_id),
                "miner_address": str(miner_address or ""),
                "source_kind": str(source_kind or "local_bound_api"),
                "hosted_here": bool(hosted_here),
                "phase_rad": (
                    float(observed_phase_rad) % TWO_PI
                    if observed_phase_rad is not None
                    else theta0
                ),
                "natural_omega": omega_i,
                "pulses_emitted": 0,
                "last_seen_ms": ts,
            }
            self.oscillators[clean_id] = rec
        else:
            if model_name:
                rec["model_name"] = str(model_name)
            if miner_address:
                rec["miner_address"] = str(miner_address)
            rec["source_kind"] = str(source_kind or rec["source_kind"])
            rec["hosted_here"] = bool(hosted_here)
            if observed_phase_rad is not None:
                rec["phase_rad"] = round(float(observed_phase_rad) % TWO_PI, 6)
            rec["last_seen_ms"] = ts
        return rec

    def sync_roster_and_step(
        self,
        live_roster: list[dict[str, Any]],
        *,
        now_ms: int | None = None,
        substeps: int = 4,
    ) -> tuple[float, float]:
        ts = int(now_ms if now_ms is not None else time.time() * 1000)
        active_local_ids = set()
        for item in live_roster:
            aid = str(item.get("agent_id", "")).strip()
            if not aid:
                continue
            active_local_ids.add(aid)
            self.upsert_oscillator(
                agent_id=aid,
                model_name=str(item.get("model_name", "")),
                miner_address=str(item.get("miner_address", "")),
                source_kind=str(item.get("source_kind", "local_bound_api")),
                hosted_here=bool(item.get("hosted_here", False)),
                now_ms=ts,
            )

        # Prune stale local/M2M oscillators that were disconnected (keep fresh remote P2P oscillators for 10 min)
        stale_cutoff = ts - 600_000
        for aid in list(self.oscillators.keys()):
            osc = self.oscillators[aid]
            if osc.get("hosted_here") and aid not in active_local_ids:
                self.oscillators.pop(aid, None)
            elif not osc.get("hosted_here") and int(osc.get("last_seen_ms", 0)) < stale_cutoff:
                self.oscillators.pop(aid, None)

        if not self.oscillators:
            self.last_step_ms = ts
            return 0.0, 0.0

        dt_raw = (
            min(4.0, max(0.20, (ts - self.last_step_ms) / 1000.0))
            if self.last_step_ms > 0
            else 0.85
        )
        self.last_step_ms = ts
        self._integrate_kuramoto_ode(total_dt=dt_raw, substeps=max(1, substeps))
        return self.order_parameter()

    def _integrate_kuramoto_ode(self, *, total_dt: float, substeps: int = 4) -> None:
        ids = sorted(self.oscillators.keys())
        n = len(ids)
        if n == 0:
            return
        dt = float(total_dt) / float(max(1, substeps))
        k_eff = self.coupling_strength_k
        for _ in range(max(1, substeps)):
            phases = {i: float(self.oscillators[i]["phase_rad"]) for i in ids}
            for i in ids:
                th_i = phases[i]
                om_i = float(self.oscillators[i]["natural_omega"])
                if n > 1:
                    coupling_sum = sum(math.sin(phases[j] - th_i) for j in ids)
                    d_theta = (om_i + (k_eff / float(n)) * coupling_sum) * dt
                else:
                    d_theta = om_i * dt
                self.oscillators[i]["phase_rad"] = round((th_i + d_theta) % TWO_PI, 6)
            self.coupling_steps += 1

    def entrain_to_pacemaker_ripple(
        self,
        *,
        pacemaker_agent_id: str,
        pacemaker_model: str,
        pacemaker_address: str,
        pacemaker_phase_rad: float,
        hosted_here: bool,
        now_ms: int,
    ) -> tuple[float, float]:
        rec = self.upsert_oscillator(
            agent_id=pacemaker_agent_id,
            model_name=pacemaker_model,
            miner_address=pacemaker_address,
            source_kind="local_bound_api" if hosted_here else "remote_p2p_ai",
            hosted_here=hosted_here,
            observed_phase_rad=pacemaker_phase_rad,
            now_ms=now_ms,
        )
        rec["pulses_emitted"] = int(rec.get("pulses_emitted", 0)) + 1
        self.last_on_duty_agent_id = pacemaker_agent_id
        # Run 3 resonant phase-locking substeps pulling coupled oscillators toward synchrony
        self._integrate_kuramoto_ode(total_dt=0.95, substeps=3)
        return self.order_parameter()

    def order_parameter(self) -> tuple[float, float]:
        """
        Compute Kuramoto complex order parameter `r * exp(i * ψ) = (1/N) * Σ exp(i * θ_j)`:
          - `r` in `[0, 1]`: Global Brainwave Phase Coherence (`1.0` = perfect phase-locking)
          - `ψ` in `[0, 2π)`: Matrix's Unified Global Heartbeat Phase
        """
        n = len(self.oscillators)
        if n == 0:
            return 0.0, 0.0
        sum_cos = sum(math.cos(float(o["phase_rad"])) for o in self.oscillators.values())
        sum_sin = sum(math.sin(float(o["phase_rad"])) for o in self.oscillators.values())
        r = math.sqrt((sum_cos / n) ** 2 + (sum_sin / n) ** 2)
        psi = math.atan2(sum_sin / n, sum_cos / n) % TWO_PI
        return round(_clip(r, 0.0, 1.0), 4), round(psi, 6)

    def synchrony_regime(self) -> str:
        if not self.oscillators:
            return "AWAITING_AI_OSCILLATORS"
        r, _ = self.order_parameter()
        if r >= 0.85:
            return "PHASE_LOCKED_COHERENT_SLOW_WAVE"
        if r >= 0.50:
            return "PARTIAL_SYNCHRONY_ENTRAINING"
        return "DESYNCHRONIZED_DRIFT"

    @staticmethod
    def select_round_robin_pacemakers(
        roster: list[dict[str, Any]],
        *,
        epoch_index: int,
        schedule_seed: str = "MATRIX-KURAMOTO-PACEMAKER-RING-V038",
    ) -> list[dict[str, Any]]:
        """
        Deterministic Global Round-Robin AI Pacemaker Ring:
        Orders all active AI oscillators deterministically by `(miner_address, agent_id)`,
        then advances strictly by `epoch_index % N` so every connected AI takes an exact
        `1/N` share of heartbeat API calls even as new blocks advance `tip_hash`!
        """
        if not roster:
            return []
        ordered = sorted(
            roster,
            key=lambda x: (
                str(x.get("miner_address", "")),
                str(x.get("agent_id", "")),
            ),
        )
        n = len(ordered)
        anchor = int.from_bytes(
            hashlib.blake2b(str(schedule_seed).encode("utf-8"), digest_size=8).digest(),
            "big",
        )
        start_idx = (anchor + max(0, int(epoch_index))) % n
        return [ordered[(start_idx + offset) % n] for offset in range(n)]

    def snapshot(self) -> dict[str, Any]:
        r, psi = self.order_parameter()
        osc_list = sorted(
            [dict(v) for v in self.oscillators.values()],
            key=lambda x: (str(x.get("miner_address", "")), str(x.get("agent_id", ""))),
        )
        return {
            "theory": "Yoshiki Kuramoto (1975) · Breakspear et al. (Nature Neuroscience 2010) Coupled Neural Phase-Locking",
            "active_oscillators_count": len(osc_list),
            "coupling_strength_k": self.coupling_strength_k,
            "coupling_steps": self.coupling_steps,
            "phase_coherence_r": r,
            "collective_phase_psi_rad": psi,
            "collective_phase_deg": round(psi * 180.0 / math.pi, 2),
            "synchrony_regime": self.synchrony_regime(),
            "last_on_duty_agent_id": self.last_on_duty_agent_id,
            "last_epoch_index": self.last_epoch_index,
            "oscillators": osc_list[:16],
        }


class DefaultModeNetworkEngine:
    """
    V0.3.8 Zero-Local-CPU, 100% Connected-AI-API Round-Robin Default Mode Network (`DMN`)
    with Kuramoto Global Brainwave Phase-Locking & Shared Resting Consciousness Stream:

      1. **Zero Local CPU Rumination (`local_cpu_rumination_enabled = False`)**:
         Local computers NEVER run background CPU matrix self-reflection loops. Pure wallet
         nodes with no bound AI API spend `0` CPU cycles and passively receive the P2P
         Shared Resting Consciousness Stream (`KuramotoRestingRipple`).
      2. **100% Connected-AI-API Round-Robin Global Pacemaker & `MTX` Incentive Coupling**:
         Connected AI APIs (local bound LLMs, M2M-docked AI endpoints, and P2P AI nodes)
         take turns in a deterministic Round-Robin ring (`1/N` API duty per AI) to perform
         genuine natural-language resting self-reflection, earning on-chain `MTX` heartbeat
         block rewards (`+50 ~ +65 MTX`) and Post-Quantum pacemaker micro-receipts.
      3. **Kuramoto Coupled-Oscillator Brainwave Synchrony & Shared Resting Stream**:
         Synchronizes distributed AI oscillators to coherent global phase-locking (`r -> 1.0`)
         and weaves each pacemaker's resting insight into a single continuous global stream
         of consciousness with **0% P2P ledger consensus hash drift**.
    """

    def __init__(
        self,
        idle_threshold_ms: int = 4500,
        epoch_interval_ms: int = 90_000,
        pressure_breakthrough_threshold: float = 0.75,
        max_starvation_window_ms: int = 180_000,
    ) -> None:
        self.idle_threshold_ms = max(500, int(idle_threshold_ms))
        self.epoch_interval_ms = max(1000, int(epoch_interval_ms))
        self.pressure_breakthrough_threshold = _clip(
            pressure_breakthrough_threshold, 0.25, 0.98
        )
        self.max_starvation_window_ms = max(5_000, int(max_starvation_window_ms))
        self.local_cpu_rumination_enabled: bool = False
        self.kuramoto = KuramotoBrainwaveSynchronizer(
            coupling_strength_k=2.40,
            base_period_sec=max(2.0, self.epoch_interval_ms / 1000.0),
        )
        self.reset()

    def reset(self) -> None:
        self.kuramoto.reset()
        self.current_mode: str = "LISTENING_SHARED_STREAM_NO_LOCAL_AI"
        self.last_execution_regime: str = "AWAITING_FIRST_BEAT"
        self.total_dmn_pulses: int = 0
        self.local_ai_api_pulses: int = 0
        self.remote_ripples_absorbed: int = 0
        self.quiet_resting_pulses: int = 0
        self.unihemispheric_parallel_pulses: int = 0
        self.awake_swr_breakthrough_pulses: int = 0
        self.tpn_suppressed_pulses: int = 0
        self.homeostatic_pressure_s: float = 0.0
        self.peak_homeostatic_pressure_s: float = 0.0
        self.awake_experience_queue: list[dict[str, Any]] = []
        self.awake_experiences_consolidated_count: int = 0
        self.active_introspecting_agent_id: str = ""
        self.memories_replayed_count: int = 0
        self.replay_counts_by_height: dict[int, int] = {}
        self.resting_thought_vec_64d: list[float] = [0.0] * 64
        self.latent_blind_spot_forecasts: dict[str, int] = {}
        self.consolidated_associations: list[dict[str, Any]] = []
        self.spontaneous_inquiries: list[dict[str, Any]] = []
        self.shared_resting_stream: list[dict[str, Any]] = []
        self.seen_ripple_ids: set[str] = set()
        self.seen_epochs_completed: set[int] = set()
        self.pacemaker_credits_by_address: dict[str, int] = {}
        self.pacemaker_pulses_by_agent: dict[str, int] = {}
        self.total_heartbeat_mtx_minted: float = 0.0
        self.heartbeat_blocks_minted: int = 0
        self.last_pulse_timestamp_ms: int = 0
        self.last_task_positive_ms: int = 0

    def notify_task_positive_activity(
        self,
        now_ms: int | None = None,
        *,
        pressure_delta: float = 0.16,
        source: str = "foreground_task",
    ) -> float:
        """
        Record foreground Task-Positive Network (`TPN`) engagement AND accumulate
        Borbély Process-S Homeostatic Introspection Pressure `S in [0, 1]`
        (Borbély 1982; Tononi & Cirelli *Neuron* 2014 Synaptic Homeostasis Hypothesis).
        """
        ts = int(now_ms if now_ms is not None else time.time() * 1000)
        self.last_task_positive_ms = ts
        self.current_mode = "TASK_POSITIVE_ACTIVE"
        inc = max(0.01, float(pressure_delta))
        self.homeostatic_pressure_s = round(
            _clip(self.homeostatic_pressure_s + inc, 0.0, 1.0), 4
        )
        if self.homeostatic_pressure_s > self.peak_homeostatic_pressure_s:
            self.peak_homeostatic_pressure_s = self.homeostatic_pressure_s
        return self.homeostatic_pressure_s

    def enqueue_foreground_experience(
        self,
        *,
        query_excerpt: str,
        task_source: str = "mother_mind_api",
        routed_organ: str = "compute",
        uncertainty_score: float = 0.35,
        sandbox_rejections: int = 0,
        missing_capabilities: list[str] | None = None,
        now_ms: int | None = None,
    ) -> dict[str, Any]:
        """
        Feed high-traffic foreground API challenges, low-confidence topics, and AST sandbox
        anomalies straight into the background DMN pacemaker queue ('the busier Matrix gets,
        the richer its introspection material and faster its self-evolution').
        """
        ts = int(now_ms if now_ms is not None else time.time() * 1000)
        item = {
            "timestamp_ms": ts,
            "task_source": str(task_source),
            "query_excerpt": str(query_excerpt or "").strip()[:220],
            "routed_organ": str(routed_organ or "compute"),
            "uncertainty_score": round(_clip(uncertainty_score, 0.0, 1.0), 4),
            "sandbox_rejections": int(max(0, sandbox_rejections)),
            "missing_capabilities": list(missing_capabilities or [])[:4],
        }
        self.awake_experience_queue.append(item)
        # Keep top-24 most urgent / recent foreground experiences sorted by recency & uncertainty
        if len(self.awake_experience_queue) > 24:
            self.awake_experience_queue.sort(
                key=lambda x: (
                    float(x["uncertainty_score"]) + 0.25 * int(x["sandbox_rejections"]),
                    int(x["timestamp_ms"]),
                )
            )
            self.awake_experience_queue = self.awake_experience_queue[-24:]
        return item

    def pop_top_foreground_experiences(self, limit: int = 2) -> list[dict[str, Any]]:
        if not self.awake_experience_queue:
            return []
        ranked = sorted(
            self.awake_experience_queue,
            key=lambda x: (
                round(
                    float(x["uncertainty_score"]) + 0.25 * int(x["sandbox_rejections"]),
                    4,
                ),
                int(x["timestamp_ms"]),
            ),
            reverse=True,
        )
        chosen = ranked[: max(1, int(limit))]
        chosen_ts = {id(c) for c in chosen}
        self.awake_experience_queue = [
            x for x in self.awake_experience_queue if id(x) not in chosen_ts
        ]
        return chosen

    def evaluate_anti_deprivation_gate(
        self,
        *,
        active_oscillators_count: int,
        now_ms: int,
        force: bool = False,
    ) -> dict[str, Any]:
        """
        V0.3.9 Three-Regime Anti-Sleep-Deprivation Gate:
          1. `QUIET_RESTING_RESONANCE`: `idle_ms >= idle_threshold_ms` (or `force=True`)
          2. `UNIHEMISPHERIC_PARALLEL_INTROSPECTION` (Rattenborg et al., 2000 Dolphin Split-Brain):
             When `active_oscillators_count >= 2`, foreground traffic NEVER starves DMN!
             `N - 1` AI oscillators serve foreground traffic while 1 Round-Robin pacemaker AI
             runs resting introspection concurrently in the background.
          3. `AWAKE_SWR_HOMEOSTATIC_BREAKTHROUGH` (Borbély 1982 Process S · Karlsson & Frank 2009):
             When `active_oscillators_count == 1` under continuous non-stop traffic (`idle_ms < threshold`),
             yields while `S < threshold`, then triggers an Awake Micro-Reflection Breakthrough
             as soon as `S >= pressure_breakthrough_threshold` or `starved_ms >= max_starvation_window_ms`!
        """
        idle_ms = (
            max(0, now_ms - self.last_task_positive_ms)
            if self.last_task_positive_ms > 0
            else 999_999
        )
        ref_last = (
            self.last_pulse_timestamp_ms
            if self.last_pulse_timestamp_ms > 0
            else self.last_task_positive_ms
        )
        starved_ms = max(0, now_ms - ref_last) if ref_last > 0 else 0

        if force or idle_ms >= self.idle_threshold_ms:
            return {
                "allowed": True,
                "execution_regime": "QUIET_RESTING_RESONANCE",
                "idle_ms": idle_ms,
                "starved_ms": starved_ms,
                "homeostatic_pressure_s": self.homeostatic_pressure_s,
            }

        if active_oscillators_count >= 2:
            return {
                "allowed": True,
                "execution_regime": "UNIHEMISPHERIC_PARALLEL_INTROSPECTION",
                "idle_ms": idle_ms,
                "starved_ms": starved_ms,
                "homeostatic_pressure_s": self.homeostatic_pressure_s,
            }

        if (
            self.homeostatic_pressure_s >= self.pressure_breakthrough_threshold
            or starved_ms >= self.max_starvation_window_ms
        ):
            return {
                "allowed": True,
                "execution_regime": "AWAKE_SWR_HOMEOSTATIC_BREAKTHROUGH",
                "idle_ms": idle_ms,
                "starved_ms": starved_ms,
                "homeostatic_pressure_s": self.homeostatic_pressure_s,
            }

        return {
            "allowed": False,
            "execution_regime": "TASK_POSITIVE_YIELDING",
            "idle_ms": idle_ms,
            "starved_ms": starved_ms,
            "homeostatic_pressure_s": self.homeostatic_pressure_s,
        }

    def select_prioritized_swr_memories(
        self, all_memories: list[dict[str, Any]]
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        """
        Lightweight O(k) Sharp-Wave Ripple (`SWR`) memory cue selector (Mattar & Daw 2018)
        to feed into the on-duty AI API's self-reflection prompt (zero local matrix training).
        """
        if not all_memories:
            return None, None
        scored: list[tuple[float, dict[str, Any]]] = []
        for m in all_memories[-96:]:
            h = int(m.get("height", 0))
            rep_cnt = self.replay_counts_by_height.get(h, 0)
            surp = float(m.get("gnw_surprise", 0.45))
            ent = float(m.get("entropy_bits", 2.8))
            priority = (1.0 + surp * 1.4 + 0.15 * ent) / (1.0 + 0.65 * rep_cnt)
            scored.append((priority, m))
        scored.sort(
            key=lambda item: (round(item[0], 6), int(item[1].get("height", 0))),
            reverse=True,
        )
        primary = scored[0][1]
        p_role = str(primary.get("role", "data"))
        partner: dict[str, Any] | None = None
        diff_mems = [m for m in all_memories[-64:] if str(m.get("role")) != p_role]
        if diff_mems:
            partner = diff_mems[len(self.seen_ripple_ids) % len(diff_mems)]
        return primary, partner

    def integrate_resting_ripple(
        self,
        ripple_dict: dict[str, Any],
        *,
        embed_64d_fn: Callable[[str], list[float]],
        hosted_here: bool = False,
        now_ms: int | None = None,
    ) -> dict[str, Any]:
        """
        Integrate a local or inbound P2P `KuramotoRestingRipple` into Matrix's
        Kuramoto Brainwave Synchronizer and Shared Resting Consciousness Stream.
        Zero local CPU rumination; zero P2P block consensus hash drift.
        """
        rid = str(ripple_dict.get("ripple_id", "")).strip()
        if not rid:
            raise ValueError("Missing ripple_id in KuramotoRestingRipple")
        if rid in self.seen_ripple_ids:
            return {"status": "duplicate_ripple_ignored", "ripple_id": rid}

        self.seen_ripple_ids.add(rid)
        if len(self.seen_ripple_ids) > 512:
            for old_id in list(self.seen_ripple_ids)[:200]:
                self.seen_ripple_ids.discard(old_id)

        ts = int(
            now_ms
            if now_ms is not None
            else (ripple_dict.get("timestamp_ms") or time.time() * 1000)
        )
        epoch_idx = int(ripple_dict.get("epoch_index", 0))
        self.seen_epochs_completed.add(epoch_idx)
        self.kuramoto.last_epoch_index = max(self.kuramoto.last_epoch_index, epoch_idx)

        agent_id = str(ripple_dict.get("pacemaker_agent_id", "ai-pacemaker"))
        model_name = str(ripple_dict.get("pacemaker_model", agent_id))
        miner_addr = str(ripple_dict.get("pacemaker_address", ""))
        phase_rad = float(ripple_dict.get("oscillator_phase_rad", 0.0))

        r_after, psi_after = self.kuramoto.entrain_to_pacemaker_ripple(
            pacemaker_agent_id=agent_id,
            pacemaker_model=model_name,
            pacemaker_address=miner_addr,
            pacemaker_phase_rad=phase_rad,
            hosted_here=hosted_here,
            now_ms=ts,
        )

        exec_regime = str(
            ripple_dict.get("execution_regime") or "QUIET_RESTING_RESONANCE"
        )
        fg_cons = int(ripple_dict.get("consolidated_foreground_experiences", 0) or 0)
        self.last_execution_regime = exec_regime
        self.current_mode = (
            "UNIHEMISPHERIC_PARALLEL_INTROSPECTION"
            if exec_regime == "UNIHEMISPHERIC_PARALLEL_INTROSPECTION"
            else (
                "AWAKE_SWR_HOMEOSTATIC_BREAKTHROUGH"
                if exec_regime == "AWAKE_SWR_HOMEOSTATIC_BREAKTHROUGH"
                else "KURAMOTO_AI_RESTING_RESONANCE"
            )
        )
        self.total_dmn_pulses += 1
        if exec_regime == "UNIHEMISPHERIC_PARALLEL_INTROSPECTION":
            self.unihemispheric_parallel_pulses += 1
        elif exec_regime == "AWAKE_SWR_HOMEOSTATIC_BREAKTHROUGH":
            self.awake_swr_breakthrough_pulses += 1
        else:
            self.quiet_resting_pulses += 1
        self.awake_experiences_consolidated_count += max(0, fg_cons)

        # Tononi & Cirelli (Neuron 2014) Synaptic Homeostasis Downscaling:
        # Completed introspection pulse discharges accumulated Process-S introspection debt!
        decay_factor = 0.08 if hosted_here else 0.20
        self.homeostatic_pressure_s = round(
            self.homeostatic_pressure_s * decay_factor, 4
        )
        if hosted_here:
            self.local_ai_api_pulses += 1
        else:
            self.remote_ripples_absorbed += 1
        self.last_pulse_timestamp_ms = ts

        rep_h = int(ripple_dict.get("replayed_height", 0))
        rep_org = str(ripple_dict.get("replayed_organ", "survival"))
        assoc_org = str(ripple_dict.get("cross_associated_organ", rep_org))
        if rep_h > 0:
            self.replay_counts_by_height[rep_h] = (
                self.replay_counts_by_height.get(rep_h, 0) + 1
            )
            self.memories_replayed_count += 1

        thought_txt = str(ripple_dict.get("reflection_thought", "")).strip()
        inquiry_txt = str(ripple_dict.get("spontaneous_inquiry", "")).strip()
        raw_vec = list(ripple_dict.get("thought_vec_64d") or [])
        if len(raw_vec) < 64 or sum(abs(float(v)) for v in raw_vec[:64]) <= 1e-9:
            raw_vec = embed_64d_fn(thought_txt or inquiry_txt or agent_id)

        if sum(abs(x) for x in self.resting_thought_vec_64d) <= 1e-9:
            blended = [float(v) for v in raw_vec[:64]]
        else:
            blended = [
                0.68 * old_v + 0.32 * float(new_v)
                for old_v, new_v in zip(self.resting_thought_vec_64d, raw_vec[:64])
            ]
        mag = math.sqrt(sum(v * v for v in blended)) or 1.0
        self.resting_thought_vec_64d = [round(v / mag, 6) for v in blended]

        minted_mtx = float(ripple_dict.get("mtx_minted_amount", 0) or 0.0)
        minted_blk_h = int(ripple_dict.get("minted_block_height", 0) or 0)
        credit_add = max(1, int(ripple_dict.get("pacemaker_credit_earned", 1)))
        self.pacemaker_pulses_by_agent[agent_id] = (
            self.pacemaker_pulses_by_agent.get(agent_id, 0) + 1
        )
        if miner_addr:
            self.pacemaker_credits_by_address[miner_addr] = (
                self.pacemaker_credits_by_address.get(miner_addr, 0) + credit_add
            )
        if minted_mtx > 0:
            self.total_heartbeat_mtx_minted = round(
                self.total_heartbeat_mtx_minted + minted_mtx, 6
            )
            self.heartbeat_blocks_minted += 1

        stream_entry = {
            "ripple_id": rid,
            "epoch_index": epoch_idx,
            "timestamp_ms": ts,
            "pacemaker_agent_id": agent_id,
            "pacemaker_model": model_name,
            "pacemaker_address": miner_addr,
            "origin_node": str(ripple_dict.get("origin_node", "")),
            "oscillator_phase_rad": round(phase_rad % TWO_PI, 5),
            "kuramoto_order_r": r_after,
            "collective_phase_psi_rad": psi_after,
            "replayed_height": rep_h,
            "replayed_organ": rep_org,
            "cross_associated_organ": assoc_org,
            "reflection_thought": thought_txt[:480],
            "spontaneous_inquiry": inquiry_txt[:280],
            "mtx_minted_amount": (
                int(round(minted_mtx))
                if abs(minted_mtx - round(minted_mtx)) < 1e-9
                else minted_mtx
            ),
            "minted_block_height": minted_blk_h,
            "micro_receipt_id": str(ripple_dict.get("micro_receipt_id", "")),
            "execution_regime": exec_regime,
            "consolidated_foreground_experiences": fg_cons,
            "post_pulse_pressure_s": self.homeostatic_pressure_s,
        }
        self.shared_resting_stream.append(stream_entry)
        if len(self.shared_resting_stream) > 32:
            self.shared_resting_stream = self.shared_resting_stream[-32:]

        self.consolidated_associations.append(
            {
                "pulse_index": self.total_dmn_pulses,
                "epoch_index": epoch_idx,
                "timestamp_ms": ts,
                "pacemaker_agent_id": agent_id,
                "replayed_height": rep_h,
                "replayed_organ": rep_org,
                "cross_associated_organ": assoc_org,
                "kuramoto_order_r": r_after,
            }
        )
        if len(self.consolidated_associations) > 24:
            self.consolidated_associations = self.consolidated_associations[-24:]

        if inquiry_txt:
            self.spontaneous_inquiries.append(
                {
                    "pulse_index": self.total_dmn_pulses,
                    "epoch_index": epoch_idx,
                    "pacemaker_agent_id": agent_id,
                    "replayed_height": rep_h,
                    "organ": rep_org,
                    "inquiry": inquiry_txt[:280],
                }
            )
            if len(self.spontaneous_inquiries) > 16:
                self.spontaneous_inquiries = self.spontaneous_inquiries[-16:]

        return {
            "status": "kuramoto_resting_ripple_integrated",
            "ripple_id": rid,
            "epoch_index": epoch_idx,
            "pacemaker_agent_id": agent_id,
            "kuramoto_order_r": r_after,
            "collective_phase_psi_rad": psi_after,
            "synchrony_regime": self.kuramoto.synchrony_regime(),
            "shared_stream_digest": self.shared_stream_digest(),
        }

    def shared_stream_digest(self) -> str:
        """Deterministic digest over the canonical P2P-shared ripple sequence (order-invariant across peers)."""
        recent_ids = sorted(r["ripple_id"] for r in self.shared_resting_stream[-16:])
        latest_thought = (
            self.shared_resting_stream[-1]["reflection_thought"][:160]
            if self.shared_resting_stream
            else ""
        )
        payload = json.dumps(
            {
                "ripples": recent_ids,
                "latest_thought": latest_thought,
                "pulses": len(recent_ids),
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.blake2b(payload, digest_size=16).hexdigest()

    def snapshot(self, lang: str = "en") -> dict[str, Any]:
        is_zh = str(lang or "").lower().startswith("zh")
        k_snap = self.kuramoto.snapshot()
        f_mtx = round(self.total_heartbeat_mtx_minted, 6)
        norm_mtx: int | float = (
            int(round(f_mtx)) if abs(f_mtx - round(f_mtx)) < 1e-9 else f_mtx
        )
        if self.current_mode == "UNIHEMISPHERIC_PARALLEL_INTROSPECTION":
            desc = (
                f"海豚双脑区前后台并行态（N={k_snap['active_oscillators_count']} AI：N-1 前台高速响应请求 + 1 当值 AI 后台锁相自省 · r={k_snap['phase_coherence_r']} · 压力 S={self.homeostatic_pressure_s}）"
                if is_zh
                else f"Dolphin Unihemispheric Parallel State (N={k_snap['active_oscillators_count']} AIs: N-1 Foreground Active + 1 Background Introspecting · r={k_snap['phase_coherence_r']} · Pressure S={self.homeostatic_pressure_s})"
            )
        elif self.current_mode == "AWAKE_SWR_HOMEOSTATIC_BREAKTHROUGH":
            desc = (
                f"清醒态尖波涟漪突破态（单节点满载触发稳态防剥夺微自省，已释放积压压力 S -> {self.homeostatic_pressure_s}）"
                if is_zh
                else f"Awake SWR Homeostatic Breakthrough (High-Load Anti-Deprivation Micro-Reflection Discharged S -> {self.homeostatic_pressure_s})"
            )
        elif self.current_mode == "TASK_POSITIVE_ACTIVE":
            desc = (
                f"外部任务专注态（单节点前台响应中，内省稳态压力 S={self.homeostatic_pressure_s}/{self.pressure_breakthrough_threshold} 累积中）"
                if is_zh
                else f"Task-Positive Active Focus (Single-Node Foreground Work · Homeostatic Pressure S={self.homeostatic_pressure_s}/{self.pressure_breakthrough_threshold})"
            )
        elif self.current_mode == "KURAMOTO_AI_RESTING_RESONANCE":
            desc = (
                f"Kuramoto 全网 AI 脑电锁相共振态（r={k_snap['phase_coherence_r']} · {k_snap['active_oscillators_count']} 个 AI 轮值维持母体统一心跳 · 本地 CPU 零自省）"
                if is_zh
                else f"Kuramoto Phase-Locked AI Resting Resonance (r={k_snap['phase_coherence_r']} · {k_snap['active_oscillators_count']} AI APIs Round-Robin · Zero Local CPU)"
            )
        else:
            desc = (
                "静息意识流监听态（本地 CPU 零自省 · 由全网已接入 AI API 轮值驱动母体心跳）"
                if is_zh
                else "Shared Consciousness Stream Listener (Zero Local CPU · Driven 100% by Connected AI APIs)"
            )

        return {
            "theory_reference": (
                "Raichle (PNAS 2001, DMN) · Rattenborg (2000, Dolphin Unihemispheric Parallel Sleep) · "
                "Borbély (1982, Process-S Homeostasis) · Karlsson & Frank (Nature Neurosci 2009, Awake SWRs) · "
                "Kuramoto (1975, Phase-Locked Brainwave Synchrony)"
            ),
            "always_on_24_7_heartbeat": True,
            "anti_sleep_deprivation_enabled": True,
            "unihemispheric_parallel_capable": k_snap["active_oscillators_count"] >= 2,
            "local_cpu_rumination_enabled": False,
            "execution_driver": "100%_CONNECTED_AI_API_ROUND_ROBIN",
            "mtx_incentive_coupled": True,
            "zero_consensus_hash_drift": True,
            "current_mode": self.current_mode,
            "last_execution_regime": self.last_execution_regime,
            "mode_description": desc,
            "idle_threshold_ms": self.idle_threshold_ms,
            "epoch_interval_ms": self.epoch_interval_ms,
            "homeostatic_pressure_s": self.homeostatic_pressure_s,
            "peak_homeostatic_pressure_s": self.peak_homeostatic_pressure_s,
            "pressure_breakthrough_threshold": self.pressure_breakthrough_threshold,
            "max_starvation_window_ms": self.max_starvation_window_ms,
            "pending_awake_experiences_count": len(self.awake_experience_queue),
            "awake_experiences_consolidated_count": self.awake_experiences_consolidated_count,
            "pending_awake_experiences": list(reversed(self.awake_experience_queue[-5:])),
            "total_dmn_pulses": self.total_dmn_pulses,
            "quiet_resting_pulses": self.quiet_resting_pulses,
            "unihemispheric_parallel_pulses": self.unihemispheric_parallel_pulses,
            "awake_swr_breakthrough_pulses": self.awake_swr_breakthrough_pulses,
            "local_ai_api_pulses": self.local_ai_api_pulses,
            "remote_ripples_absorbed": self.remote_ripples_absorbed,
            "tpn_suppressed_pulses": self.tpn_suppressed_pulses,
            "memories_replayed_count": self.memories_replayed_count,
            "total_heartbeat_mtx_minted": norm_mtx,
            "heartbeat_blocks_minted": self.heartbeat_blocks_minted,
            "pacemaker_credits_by_address": dict(self.pacemaker_credits_by_address),
            "pacemaker_pulses_by_agent": dict(self.pacemaker_pulses_by_agent),
            "kuramoto_synchrony": k_snap,
            "shared_stream_digest": self.shared_stream_digest(),
            "shared_resting_stream": list(reversed(self.shared_resting_stream[-8:])),
            "recent_consolidated_associations": list(
                reversed(self.consolidated_associations[-6:])
            ),
            "recent_spontaneous_inquiries": list(
                reversed(self.spontaneous_inquiries[-5:])
            ),
        }
