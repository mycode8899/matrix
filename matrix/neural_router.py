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


class OnChainNeuralRouter:
    """Deterministic 2-Layer Multi-Head Neural Network with Real Analytical Backpropagation."""

    def __init__(self) -> None:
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
        return {
            "hidden": h,
            "logits": [round(z, 6) for z in logits],
            "pillar_probs": {
                PILLAR_LABELS[k]: round(probs[k], 4) for k in range(NUM_PILLARS)
            },
            "raw_probs": probs,
            "recon_16d": recon,
            "routed_pillar": PILLAR_LABELS[best_idx],
            "confidence": round(probs[best_idx], 4),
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

    def snapshot(self) -> dict[str, Any]:
        return {
            "architecture": f"2-Layer Multi-Head MLP ({INPUT_DIM} -> {HIDDEN_DIM} tanh -> {NUM_PILLARS} softmax + {RECON_DIM} recon)",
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
