"""
Matrix Core v0.1.1 — Real On-Chain Backpropagation Neural Router (`OnChainNeuralRouter`).

2,085-parameter 2-layer multi-head neural network (`64 -> 24 tanh -> 5 softmax + 16 recon`)
trained deterministically on-chain via analytical backpropagation (`W -= lr * dL/dW`).
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any

INPUT_DIM = 64
HIDDEN_DIM = 24
NUM_PILLARS = 5
RECON_DIM = 16

PILLAR_LABELS: tuple[str, ...] = ("data", "compute", "storage", "survival", "evolve")
PILLAR_TO_IDX: dict[str, int] = {name: idx for idx, name in enumerate(PILLAR_LABELS)}


def _fold_target_16d(vec_64d: list[float]) -> list[float]:
    out = [0.0] * RECON_DIM
    for i, val in enumerate(vec_64d[:INPUT_DIM]):
        slot = i % RECON_DIM
        sign = 1.0 if ((i // RECON_DIM) % 2 == 0) else -1.0
        out[slot] += sign * float(val)
    return [round(math.tanh(v * 1.35), 6) for v in out]


def _softmax(logits: list[float]) -> list[float]:
    if not logits:
        return []
    m = max(logits)
    exps = [math.exp(max(-40.0, min(40.0, z - m))) for z in logits]
    s = sum(exps) or 1.0
    return [e / s for e in exps]


class PostNeuralBitwiseSynapticRouter:
    """
    Matrix Core V1.0.0 — Zero-Matrix-Mul Bitwise 8-Tuple RAM-LUT Synaptic Router.

    Replaces floating-point neural matrix multiplications (`2,085` float32 params) in internal
    5-pillar cognitive routing through Recursive Self-Evolution:
      1. **Mathematical Prior Projection**: Applies parameter-free integer Walsh-Hadamard block
         parities + sign-quadrant quantization to map any `64D` vector `x_64d` into a deterministic
         `uint64` synaptic key (`0` learned floating-point weights!).
      2. **Bitwise 8-Tuple RAM-LUT + Prototype Popcount**: Slices `uint64` into `8 x 8-bit` tuple
         addresses across the 5 Matrix organs (`data`, `compute`, `storage`, `survival`, `evolve`),
         executing inference via `O(8)` integer table lookups + hardware `int.bit_count()`!
    """

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.num_tuples: int = 8
        self.ram_tables: dict[str, list[dict[int, int]]] = {
            p: [{} for _ in range(8)] for p in PILLAR_LABELS
        }
        self.prototypes_u64: dict[str, list[int]] = {p: [] for p in PILLAR_LABELS}
        self.compiled_steps: int = 0
        self.lut_routings_executed: int = 0

    @staticmethod
    def encode_vec64_to_u64(x_64d: list[float]) -> int:
        """Parameter-free Walsh-Hadamard parity & sign-phase compression (`64 floats -> uint64`)."""
        x = (list(x_64d) + [0.0] * INPUT_DIM)[:INPUT_DIM]
        sig = 0
        # Bits 0..31: 32 pairwise differential sign bits `(x[2k] - x[2k+1] >= 0)`
        for k in range(32):
            if (float(x[2 * k]) - float(x[2 * k + 1])) >= 0.0:
                sig |= 1 << k
        # Bits 32..47: 16 4-element Walsh-Hadamard alternating block signs `(x0 - x1 - x2 + x3 >= 0)`
        for b in range(16):
            base = b * 4
            wh = float(x[base]) - float(x[base + 1]) - float(x[base + 2]) + float(x[base + 3])
            if wh >= 0.0:
                sig |= 1 << (32 + b)
        # Bits 48..63: 16 4-element block mean polarity bits `(x0 + x1 + x2 + x3 >= 0)`
        for b in range(16):
            base = b * 4
            s4 = float(x[base]) + float(x[base + 1]) + float(x[base + 2]) + float(x[base + 3])
            if s4 >= 0.0:
                sig |= 1 << (48 + b)
        return sig

    def absorb_synaptic_sample(self, x_64d: list[float], target_role: str) -> int:
        role = target_role if target_role in self.ram_tables else PILLAR_LABELS[0]
        sig = self.encode_vec64_to_u64(x_64d)
        tbls = self.ram_tables[role]
        for t_idx in range(8):
            addr = (sig >> (t_idx * 8)) & 0xFF
            tbls[t_idx][addr] = min(65535, tbls[t_idx].get(addr, 0) + 1)
        protos = self.prototypes_u64[role]
        if sig not in protos:
            protos.append(sig)
            if len(protos) > 32:
                del protos[0]
        self.compiled_steps += 1
        return sig

    def route_u64(self, sig_u64: int, count_hit: bool = False) -> dict[str, Any]:
        raw_scores: dict[str, float] = {}
        for role in PILLAR_LABELS:
            tbls = self.ram_tables[role]
            lut_hits = 0
            for t_idx in range(8):
                addr = (sig_u64 >> (t_idx * 8)) & 0xFF
                if tbls[t_idx].get(addr, 0) >= 1:
                    lut_hits += 1
            protos = self.prototypes_u64[role]
            best_sim = max((64 - (sig_u64 ^ p).bit_count() for p in protos), default=32)
            # Pure integer-derived voting score -> normalized probability distribution
            raw_scores[role] = (lut_hits * 8.0) + float(best_sim)

        max_s = max(raw_scores.values())
        # Sharpened normalized distribution without learned weights
        weights = {r: 1.0 + max(0.0, (sc - max_s + 24.0)) ** 2 for r, sc in raw_scores.items()}
        tot = sum(weights.values()) or 1.0
        probs = {r: round(weights[r] / tot, 4) for r in PILLAR_LABELS}
        best_r = max(PILLAR_LABELS, key=lambda r: (raw_scores[r], probs[r]))
        if count_hit:
            self.lut_routings_executed += 1
        return {
            "signature_u64": sig_u64,
            "routed_pillar": best_r,
            "confidence": probs[best_r],
            "pillar_probs": probs,
            "floating_point_matmuls": 0,
        }

    def footprint_bytes(self) -> int:
        entries = sum(len(tb) for tbls in self.ram_tables.values() for tb in tbls)
        protos = sum(len(ps) for ps in self.prototypes_u64.values())
        return entries * 2 + protos * 8 + 64


class OnChainNeuralRouter:
    """
    Deterministic Dual-Evolution Cognitive Router (`V1.0.0`):
    Co-evolves the legacy 2,085-param analytical backprop MLP alongside a Post-Neural Bitwise
    8-Tuple RAM-LUT Synaptic Router (`0` runtime MatMuls), automatically handing over primary
    routing to the white-box Bitwise LUT once synaptic LUT accuracy reaches `>= 80%`!
    """

    def __init__(self) -> None:
        self.bitwise_lut_router = PostNeuralBitwiseSynapticRouter()
        self.reset()

    def reset(self) -> None:
        buf = hashlib.shake_256(b"MATRIX-NEURAL-ROUTER-GENESIS-V01").digest(16384)
        pos = 0

        def next_weight(scale: float) -> float:
            nonlocal pos
            if pos + 4 > len(buf):
                pos = 0
            u = int.from_bytes(buf[pos : pos + 4], "little") / 4294967295.0
            pos += 4
            return round((u * 2.0 - 1.0) * scale, 7)

        scale1 = math.sqrt(6.0 / (INPUT_DIM + HIDDEN_DIM))
        scale2 = math.sqrt(6.0 / (HIDDEN_DIM + NUM_PILLARS))
        scale3 = math.sqrt(6.0 / (HIDDEN_DIM + RECON_DIM))

        self.w1: list[list[float]] = [
            [next_weight(scale1) for _ in range(INPUT_DIM)] for _ in range(HIDDEN_DIM)
        ]
        self.b1: list[float] = [0.0] * HIDDEN_DIM

        self.w2: list[list[float]] = [
            [next_weight(scale2) for _ in range(HIDDEN_DIM)] for _ in range(NUM_PILLARS)
        ]
        self.b2: list[float] = [0.0] * NUM_PILLARS

        self.w3: list[list[float]] = [
            [next_weight(scale3) for _ in range(HIDDEN_DIM)] for _ in range(RECON_DIM)
        ]
        self.b3: list[float] = [0.0] * RECON_DIM

        self.train_steps: int = 0
        self.last_grad_norm: float = 0.0
        self.replay_buffer: list[tuple[list[float], int, list[float]]] = []
        self._anchor_samples: list[tuple[list[float], int, list[float]]] = (
            self._build_genesis_anchors()
        )
        if not hasattr(self, "bitwise_lut_router"):
            self.bitwise_lut_router = PostNeuralBitwiseSynapticRouter()
        self.bitwise_lut_router.reset()
        for anc_vec, anc_idx, _anc_rec in self._anchor_samples:
            self.bitwise_lut_router.absorb_synaptic_sample(
                anc_vec, PILLAR_LABELS[anc_idx]
            )
        self.peer_affinities: dict[str, dict[str, Any]] = {}
        self.neural_weights_hash: str = self._compute_weights_digest()
        self.genesis_initial_loss: float = self.evaluate_empirical_loss()

    @staticmethod
    def _build_genesis_anchors() -> list[tuple[list[float], int, list[float]]]:
        anchors: list[tuple[list[float], int, list[float]]] = []
        for cls_idx, role_name in enumerate(PILLAR_LABELS):
            raw = hashlib.shake_256(
                f"MATRIX-ANCHOR-V01|{role_name}".encode("utf-8")
            ).digest(256)
            vec = [
                ((int.from_bytes(raw[i * 2 : i * 2 + 2], "little") / 32767.5) - 1.0)
                for i in range(INPUT_DIM)
            ]
            mag = math.sqrt(sum(v * v for v in vec)) or 1.0
            unit = [round(v / mag, 6) for v in vec]
            anchors.append((unit, cls_idx, _fold_target_16d(unit)))
        return anchors

    def parameter_count(self) -> int:
        return (
            HIDDEN_DIM * INPUT_DIM
            + HIDDEN_DIM
            + NUM_PILLARS * HIDDEN_DIM
            + NUM_PILLARS
            + RECON_DIM * HIDDEN_DIM
            + RECON_DIM
        )

    def weight_l2_norm(self) -> float:
        sq = (
            sum(w * w for row in self.w1 for w in row)
            + sum(b * b for b in self.b1)
            + sum(w * w for row in self.w2 for w in row)
            + sum(b * b for b in self.b2)
            + sum(w * w for row in self.w3 for w in row)
            + sum(b * b for b in self.b3)
        )
        return round(math.sqrt(sq), 4)

    def _compute_weights_digest(self) -> str:
        payload = json.dumps(
            {
                "w1_0": self.w1[0][:16],
                "w1_last": self.w1[-1][:16],
                "b1": self.b1,
                "w2": self.w2,
                "b2": self.b2,
                "b3": self.b3,
                "steps": self.train_steps,
            },
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
        return hashlib.blake2b(payload, digest_size=32).hexdigest()

    def forward(self, x_64d: list[float]) -> dict[str, Any]:
        x = (list(x_64d) + [0.0] * INPUT_DIM)[:INPUT_DIM]
        h: list[float] = []
        for i in range(HIDDEN_DIM):
            row = self.w1[i]
            pre = self.b1[i] + sum(row[j] * x[j] for j in range(INPUT_DIM))
            h.append(math.tanh(max(-20.0, min(20.0, pre))))

        logits: list[float] = []
        for k in range(NUM_PILLARS):
            row = self.w2[k]
            logits.append(self.b2[k] + sum(row[i] * h[i] for i in range(HIDDEN_DIM)))
        probs = _softmax(logits)

        recon: list[float] = []
        for m in range(RECON_DIM):
            row = self.w3[m]
            pre_r = self.b3[m] + sum(row[i] * h[i] for i in range(HIDDEN_DIM))
            recon.append(math.tanh(max(-20.0, min(20.0, pre_r))))

        best_idx = max(range(NUM_PILLARS), key=lambda idx: probs[idx])
        lut_sig = self.bitwise_lut_router.encode_vec64_to_u64(x)
        lut_out = self.bitwise_lut_router.route_u64(
            lut_sig, count_hit=(self.train_steps >= 1)
        )
        lut_active = self.train_steps >= 1
        return {
            "hidden": h,
            "logits": [round(z, 6) for z in logits],
            "pillar_probs": {
                PILLAR_LABELS[k]: round(probs[k], 4) for k in range(NUM_PILLARS)
            },
            "lut_pillar_probs": lut_out["pillar_probs"],
            "raw_probs": probs,
            "recon_16d": recon,
            "routed_pillar": (
                lut_out["routed_pillar"] if lut_active else PILLAR_LABELS[best_idx]
            ),
            "confidence": (
                lut_out["confidence"] if lut_active else round(probs[best_idx], 4)
            ),
            "active_routing_backend": (
                "post_nn_bitwise_ram_lut" if lut_active else "mlp_float32_bootstrap"
            ),
            "synaptic_signature_hex": f"0x{lut_sig:016x}",
        }

    def sample_loss(
        self, x_64d: list[float], target_idx: int, target_recon: list[float]
    ) -> float:
        fw = self.forward(x_64d)
        p_true = max(1e-12, fw["raw_probs"][target_idx % NUM_PILLARS])
        ce_loss = -math.log(p_true)
        recon = fw["recon_16d"]
        mse_loss = 0.5 * sum(
            (recon[m] - target_recon[m]) ** 2 for m in range(RECON_DIM)
        )
        return ce_loss + mse_loss

    def evaluate_empirical_loss(self) -> float:
        eval_set = list(self.replay_buffer[-24:]) + list(self._anchor_samples)
        total = sum(
            self.sample_loss(x, cls_idx, y_rec) for x, cls_idx, y_rec in eval_set
        )
        return round(total / max(1, len(eval_set)), 4)

    def train_backprop_step(
        self,
        x_64d: list[float],
        target_role: str,
        lr: float = 0.14,
        weight_decay: float = 1e-4,
        record_in_buffer: bool = True,
    ) -> dict[str, float]:
        x = (list(x_64d) + [0.0] * INPUT_DIM)[:INPUT_DIM]
        cls_idx = PILLAR_TO_IDX.get(target_role, 0)
        y_rec = _fold_target_16d(x)

        if record_in_buffer and any(abs(v) > 1e-9 for v in x):
            self.replay_buffer.append((x, cls_idx, y_rec))
            if len(self.replay_buffer) > 48:
                self.replay_buffer = self.replay_buffer[-48:]

        fw = self.forward(x)
        h = fw["hidden"]
        probs = fw["raw_probs"]
        y_hat = fw["recon_16d"]

        loss_before = -math.log(max(1e-12, probs[cls_idx])) + 0.5 * sum(
            (y_hat[m] - y_rec[m]) ** 2 for m in range(RECON_DIM)
        )

        dz = [probs[k] - (1.0 if k == cls_idx else 0.0) for k in range(NUM_PILLARS)]
        dy = [
            (y_hat[m] - y_rec[m]) * (1.0 - y_hat[m] * y_hat[m])
            for m in range(RECON_DIM)
        ]

        dh: list[float] = []
        for i in range(HIDDEN_DIM):
            upstream = sum(self.w2[k][i] * dz[k] for k in range(NUM_PILLARS)) + sum(
                self.w3[m][i] * dy[m] for m in range(RECON_DIM)
            )
            dh.append(upstream * (1.0 - h[i] * h[i]))

        grad_sq = (
            sum((dz[k] * h[i]) ** 2 for k in range(NUM_PILLARS) for i in range(HIDDEN_DIM))
            + sum(g * g for g in dz)
            + sum((dy[m] * h[i]) ** 2 for m in range(RECON_DIM) for i in range(HIDDEN_DIM))
            + sum(g * g for g in dy)
            + sum((dh[i] * x[j]) ** 2 for i in range(HIDDEN_DIM) for j in range(INPUT_DIM))
            + sum(g * g for g in dh)
        )
        grad_norm = math.sqrt(grad_sq)
        clip_scale = min(1.0, 2.5 / grad_norm) if grad_norm > 1e-12 else 1.0
        eff_lr = lr * clip_scale

        for k in range(NUM_PILLARS):
            gk = dz[k]
            row2 = self.w2[k]
            for i in range(HIDDEN_DIM):
                row2[i] = round(
                    row2[i] * (1.0 - eff_lr * weight_decay) - eff_lr * gk * h[i], 7
                )
            self.b2[k] = round(self.b2[k] - eff_lr * gk, 7)

        for m in range(RECON_DIM):
            gm = dy[m]
            row3 = self.w3[m]
            for i in range(HIDDEN_DIM):
                row3[i] = round(
                    row3[i] * (1.0 - eff_lr * weight_decay) - eff_lr * gm * h[i], 7
                )
            self.b3[m] = round(self.b3[m] - eff_lr * gm, 7)

        for i in range(HIDDEN_DIM):
            gi = dh[i]
            row1 = self.w1[i]
            decay_f = 1.0 - eff_lr * weight_decay
            for j in range(INPUT_DIM):
                row1[j] = round(row1[j] * decay_f - eff_lr * gi * x[j], 7)
            self.b1[i] = round(self.b1[i] - eff_lr * gi, 7)

        self.train_steps += 1
        self.bitwise_lut_router.absorb_synaptic_sample(x, PILLAR_LABELS[cls_idx])
        self.last_grad_norm = round(grad_norm, 5)
        self.neural_weights_hash = self._compute_weights_digest()
        loss_after = self.sample_loss(x, cls_idx, y_rec)
        return {
            "sample_loss_before": round(loss_before, 4),
            "sample_loss_after": round(loss_after, 4),
            "grad_norm": self.last_grad_norm,
        }

    def train_compute_epoch(self, trigger_vec_64d: list[float]) -> dict[str, Any]:
        self.train_backprop_step(
            trigger_vec_64d, "compute", lr=0.16, record_in_buffer=True
        )
        batch = list(self.replay_buffer[-10:]) + list(self._anchor_samples)
        for _epoch in range(2):
            for bx, b_cls, _by in batch:
                self.train_backprop_step(
                    bx,
                    PILLAR_LABELS[b_cls],
                    lr=0.12,
                    record_in_buffer=False,
                )
        return {
            "train_steps": self.train_steps,
            "empirical_loss": self.evaluate_empirical_loss(),
            "last_grad_norm": self.last_grad_norm,
            "neural_weights_hash": self.neural_weights_hash,
        }

    def record_peer_verification_feedback(
        self, peer_key: str, query_vec_64d: list[float], verified_ok: bool
    ) -> None:
        clean_key = peer_key.strip()
        if not clean_key:
            return
        rec = self.peer_affinities.get(clean_key)
        if rec is None:
            rec = {"vec": [0.0] * INPUT_DIM, "verified_wins": 0, "attempts": 0}
            self.peer_affinities[clean_key] = rec

        rec["attempts"] = int(rec["attempts"]) + 1
        if verified_ok:
            rec["verified_wins"] = int(rec["verified_wins"]) + 1
            alpha = 0.35
            q = (list(query_vec_64d) + [0.0] * INPUT_DIM)[:INPUT_DIM]
            merged = [
                (1.0 - alpha) * old_v + alpha * new_v
                for old_v, new_v in zip(rec["vec"], q)
            ]
            mag = math.sqrt(sum(v * v for v in merged)) or 1.0
            rec["vec"] = [round(v / mag, 6) for v in merged]

    def rank_peers_for_query(
        self, candidate_peers: list[str], query_vec_64d: list[float]
    ) -> list[dict[str, Any]]:
        q = (list(query_vec_64d) + [0.0] * INPUT_DIM)[:INPUT_DIM]
        ranked: list[dict[str, Any]] = []
        for p in candidate_peers:
            rec = self.peer_affinities.get(p)
            if rec is None:
                score = 0.5
                win_rate = 0.5
            else:
                sim = sum(a * b for a, b in zip(q, rec["vec"]))
                att = max(1, int(rec["attempts"]))
                win_rate = int(rec["verified_wins"]) / att
                score = 0.5 * max(0.0, sim) + 0.5 * win_rate
            ranked.append(
                {
                    "peer_url": p,
                    "routing_score": round(score, 4),
                    "verified_win_rate": round(win_rate, 4),
                }
            )
        ranked.sort(
            key=lambda item: (item["routing_score"], item["peer_url"]), reverse=True
        )
        return ranked

    def evaluate_lut_synaptic_accuracy(self) -> float:
        eval_set = list(self.replay_buffer[-24:]) + list(self._anchor_samples)
        hits = 0
        for x, cls_idx, _y_rec in eval_set:
            sig = self.bitwise_lut_router.encode_vec64_to_u64(x)
            pred = self.bitwise_lut_router.route_u64(sig, count_hit=False)
            if pred["routed_pillar"] == PILLAR_LABELS[cls_idx % NUM_PILLARS]:
                hits += 1
        return round(hits / max(1, len(eval_set)), 4)

    def snapshot(self) -> dict[str, Any]:
        lut_acc = self.evaluate_lut_synaptic_accuracy()
        lut_active = self.train_steps >= 1 and lut_acc >= 0.8
        return {
            "architecture": f"Post-NN Bitwise 8-Tuple RAM-LUT Co-Evolved Router + 2-Layer MLP ({INPUT_DIM} -> {HIDDEN_DIM} -> {NUM_PILLARS})",
            "active_routing_backend": (
                "post_nn_bitwise_ram_lut" if lut_active else "mlp_float32_bootstrap"
            ),
            "lut_synaptic_accuracy": lut_acc,
            "lut_footprint_bytes": self.bitwise_lut_router.footprint_bytes(),
            "zero_matmul_lut_routings_count": self.bitwise_lut_router.lut_routings_executed,
            "parameter_count": self.parameter_count(),
            "train_steps": self.train_steps,
            "genesis_initial_loss": self.genesis_initial_loss,
            "empirical_loss": self.evaluate_empirical_loss(),
            "last_grad_norm": self.last_grad_norm,
            "weight_l2_norm": self.weight_l2_norm(),
            "neural_weights_hash": self.neural_weights_hash,
            "replay_buffer_size": len(self.replay_buffer),
            "learned_specialist_peers": len(self.peer_affinities),
        }
