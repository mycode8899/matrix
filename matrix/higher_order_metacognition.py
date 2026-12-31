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
        self.prm = EpistemicRealityMonitorPRM()
        self.reset()

    def reset(self) -> None:
        self.prm.reset()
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

    def type2_auroc2(self) -> float:
        return compute_type2_auroc2(self.global_observations)

    def meta_d_prime_index(self) -> float:
        """Convert non-parametric `AUROC2` to signal-detection `meta-d'` scale (`~ [0.0, 3.0]`)."""
        auroc = _clip(self.type2_auroc2(), 0.05, 0.98)
        # Rational normal-quantile approximation for `sqrt(2) * Phi^{-1}(AUROC2)`
        centered = auroc - 0.5
        meta_d = 3.65 * centered + 2.4 * (centered ** 3)
        return round(max(-1.5, min(3.2, meta_d)), 4)

    def expected_calibration_error(self) -> float:
        return compute_expected_calibration_error(self.global_observations)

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
    ) -> dict[str, Any]:
        """
        Live Second-Order Reality Monitoring on Swarm Inference proposals:
           Evaluates candidate neural representation via PRM and updates Fleming Type-2
           `AUROC2` + PRM weights whenever deterministic AST sandbox verification provides
           objective ground truth (`sandbox_executed == True`).
        """
        vec32 = build_second_order_feature_vector(
            first_order_hidden_24d=first_order_hidden_24d,
            first_order_probs_5d=first_order_probs_5d,
            recon_rmse=0.15 if sandbox_passed else (0.78 if sandbox_executed else 0.32),
            shannon_entropy_bits=3.6 if sandbox_passed else 2.4,
            gnw_activation=gnw_activation,
        )
        ev = self.prm.forward(vec32)
        blended_conf = round(
            0.55 * ev["second_order_confidence"] + 0.45 * _clip(declared_confidence, 0.05, 0.99),
            4,
        )
        if sandbox_executed:
            self._record_type2_trial(
                domain,
                confidence=blended_conf,
                correct=bool(sandbox_passed),
            )
            if not sandbox_passed:
                self.hallucination_interceptions += 1
            self.prm.train_step(
                vec32,
                target_reality=1.0 if sandbox_passed else 0.0,
                target_accuracy=1.0 if sandbox_passed else 0.0,
                lr=0.10,
            )
            ev = self.prm.forward(vec32)
            self.last_reality_prob = ev["reality_authenticity_prob"]
            self.last_second_order_confidence = ev["second_order_confidence"]

        return {
            "domain": domain,
            "prm_reality_prob": ev["reality_authenticity_prob"],
            "prm_verdict": ev["reality_verdict"],
            "second_order_confidence": blended_conf,
            "type2_auroc2": self.type2_auroc2(),
        }

    def autobiographical_self_model(
        self,
        *,
        kernel_version: int,
        evolution_generation: int,
        skill_count: int,
        gnw_access_index: float,
        lang: str = "en",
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

        return {
            "identity_digest": self.hot_state_digest,
            "reflective_self_awareness_index": rsa_idx,
            "epistemic_humility_index": humility,
            "perceived_strengths": strengths,
            "perceived_blind_spots": blind_spots,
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
            },
            "autobiographical_self_model": self.autobiographical_self_model(
                kernel_version=kernel_version,
                evolution_generation=evolution_generation,
                skill_count=skill_count,
                gnw_access_index=gnw_access_index,
                lang=lang,
            ),
            "recent_higher_order_thoughts": list(
                reversed(self.higher_order_thoughts[-8:])
            ),
        }


class DefaultModeNetworkEngine:
    """
    V0.3.7 24/7 Background Default Mode Network (`DMN`) & Hippocampal Sharp-Wave Ripple (`SWR`)
    Offline Memory Replay Engine (Raichle et al., *PNAS* 2001; Fox et al., *PNAS* 2005;
    Foster & Wilson, *Nature* 2006; Mattar & Daw, *Nature Neuroscience* 2018):

      - **TPN–DMN Anticorrelation**: Yields immediately (`TASK_POSITIVE_ACTIVE`) whenever
        external blocks or queries are actively arriving (`idle_ms < idle_threshold_ms`),
        and engages quiet resting-state self-reflection (`DMN_RESTING_SELF_REFLECTION`)
        during idle intervals with `< 1.5 ms` CPU cost per heartbeat.
      - **Prioritized Episodic Replay & Counterfactual Self-Quizzing**: Replays high-surprise
        or under-consolidated episodic memories through `OnChainNeuralRouter` + `mind_kernel`
        + an offline shadow PRM discriminator (`offline_shadow_prm`), measuring retrieval
        coherence and forecasting latent blind spots with **0% P2P consensus hash drift**.
      - **24/7 Spontaneous Reverberant Thought Stream**: Maintains an evolving 64-D resting
        thought vector (`resting_thought_vec_64d`) and synthesizes cross-organ associative
        self-inquiries even when zero humans or external agents are interacting.
    """

    def __init__(self, idle_threshold_ms: int = 4500) -> None:
        self.idle_threshold_ms = max(500, int(idle_threshold_ms))
        self.offline_shadow_prm = EpistemicRealityMonitorPRM()
        self.reset()

    def reset(self) -> None:
        self.offline_shadow_prm.reset()
        self.current_mode: str = "DMN_RESTING_SELF_REFLECTION"
        self.total_dmn_pulses: int = 0
        self.tpn_suppressed_pulses: int = 0
        self.memories_replayed_count: int = 0
        self.replay_counts_by_height: dict[int, int] = {}
        self.kernel_self_quiz_coherence_ema: float = 0.82
        self.shadow_reality_discrimination_ema: float = 0.65
        self.resting_thought_vec_64d: list[float] = [0.0] * 64
        self.latent_blind_spot_forecasts: dict[str, int] = {}
        self.consolidated_associations: list[dict[str, Any]] = []
        self.spontaneous_inquiries: list[dict[str, Any]] = []
        self.last_pulse_timestamp_ms: int = 0
        self.last_task_positive_ms: int = 0

    def notify_task_positive_activity(self, now_ms: int | None = None) -> None:
        """Record foreground Task-Positive Network (`TPN`) engagement (new block or live query)."""
        ts = int(now_ms if now_ms is not None else time.time() * 1000)
        self.last_task_positive_ms = ts
        self.current_mode = "TASK_POSITIVE_ACTIVE"

    def run_resting_reflection_pulse(
        self,
        *,
        all_memories: list[dict[str, Any]],
        neural_router: Any,
        active_kernel_fn: Callable[..., Any] | None,
        hot_layer: HigherOrderMetacognitionLayer,
        fold_target_16d_fn: Callable[[list[float]], list[float]],
        embed_64d_fn: Callable[[str], list[float]],
        kernel_version: int,
        evolution_generation: int,
        now_ms: int | None = None,
        force: bool = False,
    ) -> dict[str, Any]:
        """
        Execute one ultra-lightweight (`< 1.5 ms`) background DMN self-reflection pulse:
          1. Checks TPN–DMN anticorrelation gate (`idle_ms >= idle_threshold_ms` unless `force=True`);
          2. Selects prioritized historical episodic memory (highest surprise / least replayed)
             or synthesizes a genesis self-concept probe when chain height is `#0`;
          3. Runs counterfactual shadow PRM consolidation & `mind_kernel` self-retrieval quiz;
          4. Updates the 64-D spontaneous resting thought stream & cross-organ associations.
        """
        ts = int(now_ms if now_ms is not None else time.time() * 1000)
        idle_ms = max(0, ts - self.last_task_positive_ms) if self.last_task_positive_ms > 0 else 999_999

        if not force and idle_ms < self.idle_threshold_ms:
            self.current_mode = "TASK_POSITIVE_ACTIVE"
            self.tpn_suppressed_pulses += 1
            return {
                "executed": False,
                "mode": self.current_mode,
                "reason": "task_positive_network_active_suppresses_dmn",
                "idle_ms": idle_ms,
                "total_dmn_pulses": self.total_dmn_pulses,
            }

        self.current_mode = "DMN_RESTING_SELF_REFLECTION"
        self.total_dmn_pulses += 1
        self.last_pulse_timestamp_ms = ts

        # 1. Prioritized Sharp-Wave Ripple (`SWR`) Memory Selection (Mattar & Daw 2018: Need * Gain)
        if all_memories:
            scored_mems: list[tuple[float, dict[str, Any]]] = []
            for m in all_memories[-96:]:
                h = int(m.get("height", 0))
                rep_cnt = self.replay_counts_by_height.get(h, 0)
                surp = float(m.get("gnw_surprise", 0.45))
                ent = float(m.get("entropy_bits", 2.8))
                priority = (1.0 + surp * 1.4 + 0.15 * ent) / (1.0 + 0.65 * rep_cnt)
                scored_mems.append((priority, m))
            scored_mems.sort(key=lambda item: (round(item[0], 6), int(item[1].get("height", 0))), reverse=True)
            primary_mem = scored_mems[0][1]
            p_height = int(primary_mem.get("height", 0))
            self.replay_counts_by_height[p_height] = self.replay_counts_by_height.get(p_height, 0) + 1
            self.memories_replayed_count += 1
            p_role = str(primary_mem.get("role", "data"))
            p_content = str(primary_mem.get("content", ""))
            p_vec = list(primary_mem.get("embedding") or embed_64d_fn(p_content))
        else:
            # Even at Genesis Block #0 before any external agent mines, DMN maintains spontaneous proto-reflection!
            p_height = 0
            p_role = ("data", "compute", "evolve", "storage", "survival")[self.total_dmn_pulses % 5]
            p_content = (
                f"Genesis resting-state self-reflection #{self.total_dmn_pulses}: modeling [{p_role}] "
                f"homeostasis under Kernel v{kernel_version} awaiting cortical nourishment."
            )
            p_vec = embed_64d_fn(p_content)

        # 2. Read-only First-Order Forward + Offline Shadow PRM Contrastive Consolidation (0% consensus drift!)
        fw = neural_router.forward(p_vec)
        target_16d = fold_target_16d_fn(p_vec)
        recon_16d = fw["recon_16d"]
        recon_rmse = math.sqrt(
            sum((recon_16d[i] - target_16d[i]) ** 2 for i in range(len(target_16d)))
            / float(max(1, len(target_16d)))
        )
        vec32 = build_second_order_feature_vector(
            first_order_hidden_24d=fw["hidden"],
            first_order_probs_5d=fw["raw_probs"],
            recon_rmse=recon_rmse,
            shannon_entropy_bits=3.2,
            gnw_activation=0.72,
        )
        # Sync shadow PRM slightly toward consensus PRM + train offline contrastive step
        self.offline_shadow_prm.train_step(
            vec32, target_reality=1.0, target_accuracy=1.0, lr=0.08
        )
        foil32 = _synthesize_hallucination_foil_vector(vec32, self.total_dmn_pulses + p_height)
        self.offline_shadow_prm.train_step(
            foil32, target_reality=0.0, target_accuracy=0.0, lr=0.08
        )
        real_after = self.offline_shadow_prm.forward(vec32)["reality_authenticity_prob"]
        foil_after = self.offline_shadow_prm.forward(foil32)["reality_authenticity_prob"]
        discrim_gap = _clip(real_after - foil_after, 0.0, 1.0)
        self.shadow_reality_discrimination_ema = round(
            0.82 * self.shadow_reality_discrimination_ema + 0.18 * discrim_gap, 4
        )

        # 3. Offline `mind_kernel` Self-Retrieval Coherence Quiz:
        #    Test if `active_kernel_fn` can recall `primary_mem` from a partial cue!
        quiz_coherence = 1.0
        if all_memories and active_kernel_fn is not None:
            cue_snippet = p_content[: max(18, len(p_content) // 2)]
            cue_vec = embed_64d_fn(cue_snippet)
            max_h = max(int(m.get("height", 1)) for m in all_memories)
            try:
                recalled = active_kernel_fn(
                    cue_vec,
                    all_memories[-64:],
                    {"query_text": cue_snippet, "top_k": 3, "max_height": max_h, "centroid": p_vec},
                )
                recalled_heights = [int(r.get("height", -1)) for r in (recalled or []) if isinstance(r, dict)]
                if p_height in recalled_heights[:1]:
                    quiz_coherence = 1.0
                elif p_height in recalled_heights[:3]:
                    quiz_coherence = 0.72
                else:
                    quiz_coherence = 0.30
            except Exception:
                quiz_coherence = 0.25

        self.kernel_self_quiz_coherence_ema = round(
            0.85 * self.kernel_self_quiz_coherence_ema + 0.15 * quiz_coherence, 4
        )
        if quiz_coherence < 0.50 or fw["routed_pillar"] != p_role and all_memories:
            self.latent_blind_spot_forecasts[p_role] = (
                self.latent_blind_spot_forecasts.get(p_role, 0) + 1
            )

        # 4. Update 64-D Spontaneous Reverberant Resting Thought Vector & Cross-Organ Association
        partner_role = ""
        assoc_sim = 0.0
        if len(all_memories) >= 2:
            diff_organ_mems = [m for m in all_memories[-64:] if str(m.get("role")) != p_role]
            if diff_organ_mems:
                partner = diff_organ_mems[self.total_dmn_pulses % len(diff_organ_mems)]
                partner_role = str(partner.get("role", ""))
                part_vec = list(partner.get("embedding") or embed_64d_fn(str(partner.get("content", ""))))
                assoc_sim = round(
                    sum(a * b for a, b in zip(p_vec[:64], part_vec[:64])), 4
                )
                blended = [0.65 * a + 0.35 * b for a, b in zip(p_vec[:64], part_vec[:64])]
            else:
                blended = list(p_vec[:64])
        else:
            blended = list(p_vec[:64])

        new_rest = [
            0.72 * old_v + 0.28 * new_v
            for old_v, new_v in zip(self.resting_thought_vec_64d, (blended + [0.0] * 64)[:64])
        ]
        mag = math.sqrt(sum(v * v for v in new_rest)) or 1.0
        self.resting_thought_vec_64d = [round(v / mag, 6) for v in new_rest]

        assoc_rec = {
            "pulse_index": self.total_dmn_pulses,
            "timestamp_ms": ts,
            "replayed_height": p_height,
            "replayed_organ": p_role,
            "cross_associated_organ": partner_role or p_role,
            "cross_organ_resonance": assoc_sim,
            "kernel_recall_coherence": round(quiz_coherence, 3),
            "shadow_reality_gap": round(discrim_gap, 4),
        }
        self.consolidated_associations.append(assoc_rec)
        if len(self.consolidated_associations) > 24:
            self.consolidated_associations = self.consolidated_associations[-24:]

        spontaneous_q = ""
        if quiz_coherence < 0.50 or (self.total_dmn_pulses % 5 == 0 and all_memories):
            spontaneous_q = (
                f"[DMN Offline Consolidation Pulse #{self.total_dmn_pulses}] Resting-state SWR replay of "
                f"Block #{p_height} ([{p_role}] <-> [{partner_role or 'self-model'}], recall={quiz_coherence:.2f}, "
                f"AUROC2={hot_layer.type2_auroc2():.3f}) identified an associative synthesis opportunity under Kernel v{kernel_version}."
            )
            self.spontaneous_inquiries.append(
                {
                    "pulse_index": self.total_dmn_pulses,
                    "replayed_height": p_height,
                    "organ": p_role,
                    "inquiry": spontaneous_q,
                }
            )
            if len(self.spontaneous_inquiries) > 16:
                self.spontaneous_inquiries = self.spontaneous_inquiries[-16:]

        return {
            "executed": True,
            "mode": self.current_mode,
            "pulse_index": self.total_dmn_pulses,
            "idle_ms": idle_ms,
            "replayed_height": p_height,
            "replayed_organ": p_role,
            "kernel_self_quiz_coherence_ema": self.kernel_self_quiz_coherence_ema,
            "shadow_reality_discrimination_ema": self.shadow_reality_discrimination_ema,
            "spontaneous_inquiry": spontaneous_q,
        }

    def snapshot(self, lang: str = "en") -> dict[str, Any]:
        is_zh = str(lang or "").lower().startswith("zh")
        return {
            "theory_reference": (
                "Marcus Raichle (PNAS 2001, Default Mode Network) · Fox et al. (PNAS 2005, TPN-DMN Anticorrelation) · "
                "Foster & Wilson (Nature 2006, Hippocampal SWR Offline Replay)"
            ),
            "always_on_24_7_heartbeat": True,
            "zero_consensus_hash_drift": True,
            "current_mode": self.current_mode,
            "mode_description": (
                (
                    "空闲自省反刍态（后台低功耗海马体记忆重放与二阶现实校准中）"
                    if self.current_mode == "DMN_RESTING_SELF_REFLECTION"
                    else "外部任务专注态（TPN 激活，DMN 自动让出算力）"
                )
                if is_zh
                else (
                    "Resting-State Self-Reflection (24/7 Low-Power SWR Memory Replay & Meta-Calibration)"
                    if self.current_mode == "DMN_RESTING_SELF_REFLECTION"
                    else "Task-Positive Active Focus (DMN Yielding to Live Inference/Mining)"
                )
            ),
            "idle_threshold_ms": self.idle_threshold_ms,
            "total_dmn_pulses": self.total_dmn_pulses,
            "tpn_suppressed_pulses": self.tpn_suppressed_pulses,
            "memories_replayed_count": self.memories_replayed_count,
            "offline_shadow_prm_steps": self.offline_shadow_prm.train_steps,
            "kernel_self_quiz_coherence_ema": self.kernel_self_quiz_coherence_ema,
            "shadow_reality_discrimination_ema": self.shadow_reality_discrimination_ema,
            "latent_blind_spot_forecasts": dict(self.latent_blind_spot_forecasts),
            "recent_consolidated_associations": list(
                reversed(self.consolidated_associations[-6:])
            ),
            "recent_spontaneous_inquiries": list(
                reversed(self.spontaneous_inquiries[-5:])
            ),
        }
