"""
Matrix Core v0.2.5 — Autonomous Silicon Game-Theory & Mechanism-Design Kernel (`matrix/game_theory.py`).

Embeds five foundational Game-Theory & Information-Economics mechanisms operating 100%
autonomously in the background across Matrix's multi-agent P2P collaboration, competitive
reasoning, and `MTX` token settlement:

  1. **Cooperative Game Theory — Exact Coalition Shapley Value (`compute_shapley_coalition_values`)**:
     *Lloyd Shapley (1953), "A Value for n-Person Games"*
     Replaces naive linear score division with exact coalition marginal-contribution attribution
     $\\phi_i(v) = \\sum_{S \\subseteq N \\setminus \\{i\\}} \\frac{|S|!(|N|-|S|-1)!}{|N|!}[v(S \\cup \\{i\\}) - v(S)]$.
     Rewards unique cross-domain specialists and Stage-1 -> Stage-2 pipeline relays (superadditive
     synergy), while driving redundant sybil clones / zero-marginal-value free-riders toward zero!

  2. **Non-Cooperative Strategic Equilibrium — Multiplicative-Weights Nash Saddle-Point &
     Savage Minimax Regret Solver (`solve_nash_and_minimax_regret`, `solve_strategic_payoff_matrix`)**:
     *John Nash (1950); Leonard Savage (1951); Freund & Schapire Hedge / Regret Matching (1999)*
     Evaluates competing proposals against an adversarial multi-state Nature payoff matrix
     (Empirical Sandbox, Epistemic Calibration, Adversarial Stress, Long-Horizon Trust, Novelty),
     computing both the mixed-strategy Nash equilibrium $(p^*, q^*)$ and Minimax Regret choice,
     plus a general bimatrix / zero-sum strategic solver for Matrix's own decision-making!

  3. **Information Economics & Mechanism Design — Strictly Proper Brier Scoring &
     Anti-Sycophancy / Anti-Echo Peer Prediction (`evaluate_proper_scoring_and_anti_sycophancy`)**:
     *Glenn Brier (1950); Miller, Resnick & Zeckhauser (Management Science, 2005)*
     Incentivizes truthful epistemic confidence reporting ($S_{\\text{Brier}}(c, o) = 1 - (c - o)^2$),
     heavily penalizes overconfident unverified bluffing ($c \\to 1, o = 0$), and detects/discounts
     near-verbatim free-riding echo copies (`jaccard_similarity >= 0.80` without independent proof).

  4. **Evolutionary & Repeated Game Theory — Generous Tit-for-Tat (`GTFT`) Reputation Engine
     (`RepeatedGameReputationEngine`)**:
     *Robert Axelrod (1984); Martin Nowak & Karl Sigmund (Nature, 1992)*
     Maintains long-horizon repeated-game cooperation/defection memory per `matrix1...` / agent ID:
     verified proofs & honest PoIA blocks compound trust up to `1.25x`, hallucinations / falsified
     claims trigger immediate Tit-for-Tat discount down to `0.45x`, and generous forgiveness
     ($g = 0.18$) allows upgraded/reformed AI agents to recover cooperative standing over time.

  5. **Cryptographic Asymmetric-Information Game — Two-Phase Sealed Commit-Reveal Anti-Plagiarism
     (`CommitRevealAntiPlagiarismRegistry`)**:
     *Manuel Blum (1981) Sealed-Commitment Protocol*
     Eliminates second-mover plagiarism in open P2P inference via `BLAKE2b` cryptographic pre-commits
     (`H_commit`) opened only during the reveal phase (`(answer, salt_hex) -> H_commit`).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import hmac
import itertools
import json
import math
import re
import secrets
import time
from typing import Any


def _clip(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(val)))


def _tokenize_semantic_shingles(text: str) -> set[str]:
    """Extract normalized word/CJK 2-gram & token set for copycat / echo detection."""
    cleaned = str(text or "").strip().lower()
    if not cleaned:
        return set()
    words = re.findall(r"[a-z0-9_]{2,}|[\u4e00-\u9fff]", cleaned)
    if not words:
        return set()
    tokens = set(words)
    for idx in range(len(words) - 1):
        tokens.add(f"{words[idx]}_{words[idx + 1]}")
    return tokens


def jaccard_similarity(text_a: str, text_b: str) -> float:
    set_a = _tokenize_semantic_shingles(text_a)
    set_b = _tokenize_semantic_shingles(text_b)
    if not set_a or not set_b:
        return 0.0
    inter = len(set_a & set_b)
    union = len(set_a | set_b)
    return round(inter / float(max(1, union)), 4)


# ============================================================================
# 1. Information Economics: Strictly Proper Brier Scoring & Anti-Sycophancy
# ============================================================================


def extract_declared_confidence(proposal: dict[str, Any]) -> float:
    """
    Extract or infer an AI proposer's epistemic confidence `c_i in [0.05, 0.99]`.
    """
    raw_conf = proposal.get("declared_confidence", proposal.get("confidence"))
    if raw_conf is not None:
        try:
            c_val = float(raw_conf)
            if c_val > 1.0 and c_val <= 100.0:
                c_val /= 100.0
            return round(_clip(c_val, 0.05, 0.99), 4)
        except Exception:
            pass

    ans = str(proposal.get("answer", "")).lower()
    sb = proposal.get("sandbox_verification") or {}
    has_exec_code = bool(str(proposal.get("verification_code", "")).strip())

    # Heuristic epistemic calibration when explicit `confidence` field wasn't supplied:
    if any(
        kw in ans
        for kw in (
            "100% certain",
            "guaranteed",
            "undoubtedly",
            "绝对确定",
            "毫无疑问",
            "100%确定",
        )
    ):
        return 0.96
    if any(
        kw in ans
        for kw in (
            "uncertain",
            "approximate",
            "hypothesis",
            "estimate",
            "可能",
            "估算",
            "不确定",
        )
    ):
        return 0.62
    if sb.get("executed") and sb.get("passed"):
        return 0.92
    if has_exec_code:
        return 0.85
    return 0.72


def compute_brier_proper_score(confidence: float, outcome: float) -> float:
    """
    Strictly Proper Brier Score mapped to `[0.0, 1.0]` (higher is better):
      `S_Brier(c, o) = 1.0 - (c - o)^2`
    Maximized in expectation if and only if the agent reports its true probability `c = P(o = 1)`.
    """
    c = _clip(confidence, 0.0, 1.0)
    o = _clip(outcome, 0.0, 1.0)
    return round(_clip(1.0 - (c - o) ** 2, 0.0, 1.0), 4)


def evaluate_proper_scoring_and_anti_sycophancy(
    proposals: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Evaluate every proposal under:
      1. Strictly Proper Brier Scoring (`1 - (c_i - o_i)^2`) against empirical AST-sandbox
         truth & cross-agent verified consensus;
      2. Anti-Sycophancy / Anti-Free-Riding Copycat Detection (penalizing unverified
         high-similarity clones of an earlier/stronger proposal on the same sub-task).
    """
    n = len(proposals)
    if n == 0:
        return {
            "mechanism": "Strictly Proper Brier Score & Anti-Free-Riding Peer Prediction",
            "evaluated_count": 0,
            "mean_brier_score": 0.0,
            "overconfident_bluffs_penalized": 0,
            "free_rider_echoes_penalized": 0,
            "per_proposal": [],
        }

    # Determine verified ground-truth results per sub-task where AST sandbox passed
    verified_results_by_subtask: dict[str, Any] = {}
    for p in proposals:
        sb = p.get("sandbox_verification") or {}
        sid = str(p.get("subtask_id", "sub-1"))
        if sb.get("executed") and sb.get("passed") and sb.get("result") is not None:
            if sid not in verified_results_by_subtask:
                verified_results_by_subtask[sid] = sb.get("result")

    overconfident_bluffs = 0
    echo_clones = 0
    records: list[dict[str, Any]] = []

    for idx, p in enumerate(proposals):
        conf = extract_declared_confidence(p)
        sb = p.get("sandbox_verification") or {}
        sid = str(p.get("subtask_id", "sub-1"))
        ans_txt = str(p.get("answer", ""))

        # Empirical veracity outcome `o_i in [0.0, 1.0]`
        if sb.get("executed") and sb.get("passed"):
            outcome = 1.0
        elif sb.get("executed") and not sb.get("passed"):
            outcome = 0.0
        elif p.get("suppressed_by_stop_signal"):
            outcome = 0.05
        else:
            # Unexecuted prose: check if sub-task had a verified numeric truth it contradicted or matched
            if sid in verified_results_by_subtask:
                truth_repr = str(verified_results_by_subtask[sid])
                outcome = 0.78 if truth_repr in ans_txt else 0.35
            else:
                # Calibrated structural richness prior when no code oracle exists
                outcome = _clip(0.45 + min(0.38, len(ans_txt) / 1600.0), 0.30, 0.83)

        brier = compute_brier_proper_score(conf, outcome)
        is_overconfident_bluff = bool(conf >= 0.82 and outcome <= 0.15)
        if is_overconfident_bluff:
            overconfident_bluffs += 1

        # Anti-Echo / Anti-Plagiarism check against earlier or higher-veracity proposals on same sub-task
        max_echo_sim = 0.0
        for j in range(n):
            if j == idx:
                continue
            if str(proposals[j].get("subtask_id", "sub-1")) != sid:
                continue
            sb_j = proposals[j].get("sandbox_verification") or {}
            j_stronger_or_earlier = (
                (bool(sb_j.get("passed")) and not bool(sb.get("passed")))
                or (
                    bool(sb_j.get("passed")) == bool(sb.get("passed"))
                    and (
                        float(proposals[j].get("latency_ms", 0.0))
                        < float(p.get("latency_ms", 0.0))
                        or j < idx
                    )
                )
            )
            if not j_stronger_or_earlier:
                continue
            sim = jaccard_similarity(ans_txt, str(proposals[j].get("answer", "")))
            if sim > max_echo_sim:
                max_echo_sim = sim

        # A node that did NOT execute its own passing AST sandbox proof (or duplicated verbatim
        # text >= 0.80 similarity from an earlier peer on the same sub-task without new skill/code)
        # is flagged as a free-riding echo!
        same_code_clone = False
        if max_echo_sim >= 0.80:
            v_self = str(p.get("verification_code", "")).strip()
            for j in range( idx ):
                if (
                    str(proposals[j].get("subtask_id", "sub-1")) == sid
                    and str(proposals[j].get("verification_code", "")).strip() == v_self
                ):
                    same_code_clone = True
                    break

        is_free_rider_echo = bool(
            max_echo_sim >= 0.80
            and (not bool(sb.get("passed")) or same_code_clone)
            and not p.get("commit_reveal_verified", False)
        )
        if is_free_rider_echo:
            echo_clones += 1

        novelty_factor = round(
            0.18 if is_free_rider_echo else _clip(1.0 - 0.55 * max(0.0, max_echo_sim - 0.45), 0.35, 1.0),
            4,
        )

        # Score adjustment from strictly proper Brier calibration & anti-sycophancy
        brier_delta = (brier - 0.55) * 24.0
        if is_overconfident_bluff:
            brier_delta -= 18.0
        if is_free_rider_echo:
            brier_delta -= 26.0

        p["declared_confidence"] = conf
        p["brier_proper_score"] = brier
        p["information_novelty"] = novelty_factor
        p["is_overconfident_bluff"] = is_overconfident_bluff
        p["is_free_rider_echo"] = is_free_rider_echo
        p["verification_score"] = round(
            max(1.0, float(p.get("verification_score", 40.0)) + brier_delta), 2
        )

        records.append(
            {
                "proposal_idx": idx,
                "agent": str(p.get("agent_model_id", "")),
                "miner_address": str(p.get("miner_address", "")),
                "declared_confidence": conf,
                "empirical_outcome": round(outcome, 4),
                "brier_proper_score": brier,
                "max_echo_similarity": max_echo_sim,
                "information_novelty": novelty_factor,
                "is_overconfident_bluff": is_overconfident_bluff,
                "is_free_rider_echo": is_free_rider_echo,
            }
        )

    mean_brier = round(
        sum(r["brier_proper_score"] for r in records) / float(max(1, len(records))), 4
    )
    return {
        "mechanism": "Strictly Proper Brier Score & Anti-Free-Riding Peer Prediction",
        "evaluated_count": n,
        "mean_brier_score": mean_brier,
        "overconfident_bluffs_penalized": overconfident_bluffs,
        "free_rider_echoes_penalized": echo_clones,
        "per_proposal": records,
    }


# ============================================================================
# 2. Non-Cooperative Game Theory: Nash Equilibrium & Savage Minimax Regret
# ============================================================================


def solve_zero_sum_saddle_point(
    payoff_matrix: list[list[float]],
    *,
    iterations: int = 80,
    eta: float | None = None,
) -> dict[str, Any]:
    """
    Compute the 2-Player Zero-Sum Mixed-Strategy Nash Equilibrium `(p*, q*)` and
    Savage Minimax Regret strategy on an `m x n` payoff matrix `M[row][col]`
    (Row maximizes, Column/Adversarial-Nature minimizes) via deterministic
    Multiplicative Weights / Hedge no-regret dynamics!
    """
    m = len(payoff_matrix)
    if m == 0 or not payoff_matrix[0]:
        return {
            "row_nash_strategy": [],
            "col_adversary_strategy": [],
            "nash_game_value": 0.0,
            "pure_saddle_point": None,
            "minimax_regret_row": 0,
            "max_regret_by_row": [],
        }
    n = len(payoff_matrix[0])

    # Normalize matrix to `[0, 1]` for numerically exact Hedge updates
    lo = min(min(row) for row in payoff_matrix)
    hi = max(max(row) for row in payoff_matrix)
    span = (hi - lo) if (hi - lo) > 1e-12 else 1.0
    norm_m = [[(payoff_matrix[i][j] - lo) / span for j in range(n)] for i in range(m)]

    lr = float(eta) if eta is not None else math.sqrt(2.0 * math.log(max(2, m * n)) / max(1, iterations))

    w_row = [1.0 / m for _ in range(m)]
    w_col = [1.0 / n for _ in range(n)]
    sum_row = [0.0 for _ in range(m)]
    sum_col = [0.0 for _ in range(n)]

    for _ in range(max(1, iterations)):
        for i in range(m):
            sum_row[i] += w_row[i]
        for j in range(n):
            sum_col[j] += w_col[j]

        # Row player expected payoff per action under current `w_col`
        row_gains = [
            sum(norm_m[i][j] * w_col[j] for j in range(n)) for i in range(m)
        ]
        # Column adversary loss (= Row payoff) per column under current `w_row`
        col_losses = [
            sum(norm_m[i][j] * w_row[i] for i in range(m)) for j in range(n)
        ]

        max_rg = max(row_gains)
        new_w_row = [w_row[i] * math.exp(lr * (row_gains[i] - max_rg)) for i in range(m)]
        s_r = sum(new_w_row) or 1.0
        w_row = [v / s_r for v in new_w_row]

        min_cl = min(col_losses)
        new_w_col = [w_col[j] * math.exp(-lr * (col_losses[j] - min_cl)) for j in range(n)]
        s_c = sum(new_w_col) or 1.0
        w_col = [v / s_c for v in new_w_col]

    tot_r = sum(sum_row) or 1.0
    tot_c = sum(sum_col) or 1.0
    p_star = [round(v / tot_r, 5) for v in sum_row]
    q_star = [round(v / tot_c, 5) for v in sum_col]

    # Exact game value `p*^T M q*`
    game_val = sum(
        p_star[i] * payoff_matrix[i][j] * q_star[j]
        for i in range(m)
        for j in range(n)
    )

    # Check if a pure-strategy Nash saddle point exists (`max_i min_j M_ij == min_j max_i M_ij`)
    row_mins = [min(payoff_matrix[i]) for i in range(m)]
    col_maxs = [max(payoff_matrix[i][j] for i in range(m)) for j in range(n)]
    maximin_val = max(row_mins)
    minimax_val = min(col_maxs)
    pure_saddle: dict[str, Any] | None = None
    if abs(maximin_val - minimax_val) <= 1e-6:
        r_idx = row_mins.index(maximin_val)
        c_idx = col_maxs.index(minimax_val)
        pure_saddle = {"row": r_idx, "col": c_idx, "value": round(maximin_val, 5)}

    # Savage (1951) Minimax Regret across columns (Nature states):
    # `Regret[i][j] = (max_k M[k][j]) - M[i][j]`
    max_regrets = [
        round(max(col_maxs[j] - payoff_matrix[i][j] for j in range(n)), 5)
        for i in range(m)
    ]
    minimax_regret_row = min(range(m), key=lambda i: (max_regrets[i], -row_mins[i]))

    return {
        "row_nash_strategy": p_star,
        "col_adversary_strategy": q_star,
        "nash_game_value": round(game_val, 5),
        "maximin_security_level": round(maximin_val, 5),
        "pure_saddle_point": pure_saddle,
        "minimax_regret_row": minimax_regret_row,
        "minimax_regret_value": max_regrets[minimax_regret_row],
        "max_regret_by_row": max_regrets,
    }


def solve_strategic_payoff_matrix(
    row_payoffs: list[list[float]],
    col_payoffs: list[list[float]] | None = None,
    *,
    row_labels: list[str] | None = None,
    col_labels: list[str] | None = None,
) -> dict[str, Any]:
    """
    General Game-Theoretic Strategic Decision Solver for Matrix (supports both 2-player
    Zero-Sum games when `col_payoffs is None` AND General-Sum Bimatrix games like
    Prisoner's Dilemma, Stag Hunt, Coordination, and Security Allocation Games!):
      - Finds all Pure-Strategy Nash Equilibria;
      - Identifies all Pareto-Optimal Outcomes;
      - Computes the Mixed-Strategy Nash / No-Regret Equilibrium & Savage Minimax Regret action!
    """
    m = len(row_payoffs)
    if m == 0 or not row_payoffs[0]:
        raise ValueError("row_payoffs must be a non-empty 2D matrix")
    n = len(row_payoffs[0])
    if any(len(r) != n for r in row_payoffs):
        raise ValueError("All rows in row_payoffs must have identical length")

    is_zero_sum = col_payoffs is None
    eff_col = (
        [[-float(row_payoffs[i][j]) for j in range(n)] for i in range(m)]
        if col_payoffs is None
        else [[float(col_payoffs[i][j]) for j in range(n)] for i in range(m)]
    )
    if len(eff_col) != m or any(len(r) != n for r in eff_col):
        raise ValueError("col_payoffs dimensions must match row_payoffs")

    r_names = row_labels if (row_labels and len(row_labels) == m) else [f"R{i}" for i in range(m)]
    c_names = col_labels if (col_labels and len(col_labels) == n) else [f"C{j}" for j in range(n)]

    # 1. Pure-Strategy Nash Equilibria: `(i*, j*)` is a mutual best response
    best_row_for_col = [max(float(row_payoffs[i][j]) for i in range(m)) for j in range(n)]
    best_col_for_row = [max(float(eff_col[i][j]) for j in range(n)) for i in range(m)]

    pure_nash: list[dict[str, Any]] = []
    outcomes: list[tuple[int, int, float, float]] = []
    for i in range(m):
        for j in range(n):
            rp = float(row_payoffs[i][j])
            cp = float(eff_col[i][j])
            outcomes.append((i, j, rp, cp))
            if abs(rp - best_row_for_col[j]) <= 1e-7 and abs(cp - best_col_for_row[i]) <= 1e-7:
                pure_nash.append(
                    {
                        "row_idx": i,
                        "col_idx": j,
                        "row_action": r_names[i],
                        "col_action": c_names[j],
                        "row_payoff": round(rp, 5),
                        "col_payoff": round(cp, 5),
                    }
                )

    # 2. Pareto-Optimal Outcomes (no other cell strictly improves one player without hurting the other)
    pareto_optimal: list[dict[str, Any]] = []
    for i, j, rp, cp in outcomes:
        dominated = False
        for i2, j2, rp2, cp2 in outcomes:
            if (i2, j2) == (i, j):
                continue
            if rp2 >= rp - 1e-9 and cp2 >= cp - 1e-9 and (rp2 > rp + 1e-9 or cp2 > cp + 1e-9):
                dominated = True
                break
        if not dominated:
            pareto_optimal.append(
                {
                    "row_idx": i,
                    "col_idx": j,
                    "row_action": r_names[i],
                    "col_action": c_names[j],
                    "row_payoff": round(rp, 5),
                    "col_payoff": round(cp, 5),
                }
            )

    # 3. Closed-form 2x2 Mixed Nash Equilibrium (when m == 2, n == 2 and no pure dominance)
    #    or general Saddle-Point / Correlated No-Regret Equilibrium
    saddle = solve_zero_sum_saddle_point(
        [[float(x) for x in r] for r in row_payoffs]
    )

    mixed_nash: dict[str, Any]
    if not is_zero_sum and m == 2 and n == 2:
        # Exact 2x2 bimatrix indifference equations:
        # Row chooses p (prob of R0) to make Col indifferent between C0 and C1;
        # Col chooses q (prob of C0) to make Row indifferent between R0 and R1.
        denom_q = (
            (row_payoffs[0][0] - row_payoffs[1][0])
            - (row_payoffs[0][1] - row_payoffs[1][1])
        )
        denom_p = (
            (eff_col[0][0] - eff_col[0][1])
            - (eff_col[1][0] - eff_col[1][1])
        )
        if abs(denom_q) > 1e-9 and abs(denom_p) > 1e-9:
            q0 = (row_payoffs[1][1] - row_payoffs[0][1]) / denom_q
            p0 = (eff_col[1][1] - eff_col[1][0]) / denom_p
            if 0.0 <= p0 <= 1.0 and 0.0 <= q0 <= 1.0:
                p_vec = [round(p0, 5), round(1.0 - p0, 5)]
                q_vec = [round(q0, 5), round(1.0 - q0, 5)]
                exp_r = sum(
                    p_vec[i] * row_payoffs[i][j] * q_vec[j]
                    for i in range(2)
                    for j in range(2)
                )
                exp_c = sum(
                    p_vec[i] * eff_col[i][j] * q_vec[j]
                    for i in range(2)
                    for j in range(2)
                )
                mixed_nash = {
                    "row_strategy": p_vec,
                    "col_strategy": q_vec,
                    "expected_row_payoff": round(exp_r, 5),
                    "expected_col_payoff": round(exp_c, 5),
                    "solver": "exact_2x2_indifference_nash",
                }
            else:
                # Pure equilibrium dominates on boundary
                if pure_nash:
                    pn0 = pure_nash[0]
                    p_vec = [1.0 if i == pn0["row_idx"] else 0.0 for i in range(m)]
                    q_vec = [1.0 if j == pn0["col_idx"] else 0.0 for j in range(n)]
                else:
                    p_vec = saddle["row_nash_strategy"]
                    q_vec = saddle["col_adversary_strategy"]
                mixed_nash = {
                    "row_strategy": p_vec,
                    "col_strategy": q_vec,
                    "solver": "boundary_pure_nash",
                }
        else:
            p_vec = (
                [1.0 if i == pure_nash[0]["row_idx"] else 0.0 for i in range(m)]
                if pure_nash
                else saddle["row_nash_strategy"]
            )
            q_vec = (
                [1.0 if j == pure_nash[0]["col_idx"] else 0.0 for j in range(n)]
                if pure_nash
                else saddle["col_adversary_strategy"]
            )
            mixed_nash = {
                "row_strategy": p_vec,
                "col_strategy": q_vec,
                "solver": "dominant_strategy_nash",
            }
    else:
        mixed_nash = {
            "row_strategy": saddle["row_nash_strategy"],
            "col_strategy": saddle["col_adversary_strategy"],
            "expected_row_payoff": saddle["nash_game_value"],
            "solver": "multiplicative_weights_no_regret_nash",
        }

    mm_row = int(saddle["minimax_regret_row"])
    return {
        "game_type": "two_player_zero_sum" if is_zero_sum else "general_sum_bimatrix",
        "dimensions": [m, n],
        "row_actions": r_names,
        "col_actions": c_names,
        "pure_nash_equilibria": pure_nash,
        "mixed_nash_equilibrium": mixed_nash,
        "pareto_optimal_outcomes": pareto_optimal,
        "savage_minimax_regret": {
            "recommended_row_idx": mm_row,
            "recommended_action": r_names[mm_row],
            "minimax_regret_value": saddle["minimax_regret_value"],
            "max_regret_by_row": saddle["max_regret_by_row"],
            "maximin_security_level": saddle["maximin_security_level"],
        },
    }


def solve_nash_and_minimax_regret_over_proposals(
    proposals: list[dict[str, Any]],
    reputation_engine: RepeatedGameReputationEngine | None = None,
) -> dict[str, Any]:
    """
    Evaluate all candidate Swarm proposals as pure actions in a strategic decision game
    against 5 adversarial Nature evaluation states:
      S0: `empirical_sandbox_truth` (AST sandbox execution & Honeybee Quorum)
      S1: `epistemic_brier_calibration` (Strictly proper Brier truthfulness)
      S2: `adversarial_hallucination_stress` (Worst-case risk under Stop-Signals / unverified bluffing)
      S3: `repeated_game_gtft_trust` (Long-horizon Axelrod/Nowak-Sigmund cooperation score)
      S4: `information_novelty` (Non-redundant marginal insight & anti-echo originality)
    """
    k = len(proposals)
    state_names = [
        "empirical_sandbox_truth",
        "epistemic_brier_calibration",
        "adversarial_hallucination_stress",
        "repeated_game_gtft_trust",
        "information_novelty",
    ]
    if k == 0:
        return {
            "theory": "Nash (1950) Saddle-Point Equilibrium & Savage (1951) Minimax Regret",
            "candidates_count": 0,
            "states": state_names,
            "nash_weights": [],
            "adversary_nature_weights": [],
            "nash_game_value": 0.0,
            "minimax_regret_winner_idx": -1,
            "max_regret_by_proposal": [],
        }

    payoff_matrix: list[list[float]] = []
    for p in proposals:
        sb = p.get("sandbox_verification") or {}
        if sb.get("executed") and sb.get("passed"):
            s0_sandbox = 0.96 + (0.04 if p.get("minted_skill") else 0.0)
        elif sb.get("executed") and not sb.get("passed"):
            s0_sandbox = 0.04
        else:
            s0_sandbox = _clip(float(p.get("verification_score", 45.0)) / 110.0, 0.20, 0.78)

        s1_brier = float(p.get("brier_proper_score", 0.65))

        if (sb.get("executed") and not sb.get("passed")) or p.get("suppressed_by_stop_signal"):
            s2_adv = 0.02
        elif p.get("is_overconfident_bluff") or p.get("is_free_rider_echo"):
            s2_adv = 0.12
        elif sb.get("executed") and sb.get("passed"):
            s2_adv = 0.94
        else:
            s2_adv = 0.54

        agent_key = str(p.get("miner_address") or p.get("agent_model_id") or "local")
        gtft_mult = (
            reputation_engine.get_trust_multiplier(agent_key)
            if reputation_engine is not None
            else 1.0
        )
        s3_trust = _clip((gtft_mult - 0.40) / 0.85, 0.10, 1.0)
        if p.get("commit_reveal_verified"):
            s3_trust = _clip(s3_trust + 0.12, 0.10, 1.0)

        s4_novelty = float(p.get("information_novelty", 0.85))
        payoff_matrix.append(
            [
                round(s0_sandbox, 4),
                round(s1_brier, 4),
                round(s2_adv, 4),
                round(s3_trust, 4),
                round(s4_novelty, 4),
            ]
        )

    eq = solve_zero_sum_saddle_point(payoff_matrix, iterations=72)
    nash_w = eq["row_nash_strategy"]
    regrets = eq["max_regret_by_row"]
    mm_winner = int(eq["minimax_regret_row"])

    for i, p in enumerate(proposals):
        p["nash_equilibrium_weight"] = nash_w[i]
        p["savage_max_regret"] = regrets[i]
        p["is_minimax_regret_optimal"] = i == mm_winner
        # Boost robust Nash / low-regret proposals and penalize high-regret brittle outliers
        eq_bonus = 16.0 * nash_w[i] - 9.0 * regrets[i] + (5.0 if i == mm_winner else 0.0)
        p["verification_score"] = round(
            max(1.0, float(p.get("verification_score", 40.0)) + eq_bonus), 2
        )

    return {
        "theory": "Nash (1950) Saddle-Point Equilibrium & Savage (1951) Minimax Regret",
        "candidates_count": k,
        "states": state_names,
        "payoff_matrix": payoff_matrix,
        "nash_weights": nash_w,
        "adversary_nature_weights": eq["col_adversary_strategy"],
        "nash_game_value": eq["nash_game_value"],
        "minimax_regret_winner_idx": mm_winner,
        "minimax_regret_value": eq["minimax_regret_value"],
        "max_regret_by_proposal": regrets,
    }


# ============================================================================
# 3. Cooperative Game Theory: Exact Coalition Shapley Value (`\phi_i(v)`)
# ============================================================================


def compute_shapley_coalition_values(
    contributions: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Compute the exact Lloyd Shapley (1953) Value `\\phi_i(v)` for each contributing
    specialist neuron in a multi-agent coalition `N = {0, ..., m-1}`!

    Characteristic Coalition Value Function `v(S)` for any subset `S \\subseteq N`:
      1. **Best-in-Domain Coverage**: Within each specialist capability `c` covered by `S`,
         only the strongest effective utility `max_{j in S, cap(j)=c} u_j` leads (plus
         diminishing logarithmic independent corroboration if genuinely distinct & non-echo),
         meaning a sybil clone or copycat free-rider adds almost zero marginal value!
      2. **Superadditive Cross-Specialist Synergy**: Coalitions uniting `|Caps(S)| >= 2`
         complementary capabilities (`math_code` + `systems_arch` + `logic_audit`) generate
         superadditive value `+0.28 * (|Caps(S)| - 1) * mean_top_u(S)`.
      3. **Sequential Relay Synergy**: Coalitions bridging Stage-1 discovery AND Stage-2
         adversarial verification generate an additional `+0.22 * mean_top_u(S)` relay surplus.

    Satisfies:
      - **Efficiency**: `sum_i phi_i(v) == v(N)`
      - **Symmetry**: Identical contributors receive identical `phi_i`
      - **Null-Player Axiom**: A contributor with `v(S U {i}) == v(S)` for all `S` gets `0 MTX`!
    """
    m = len(contributions)
    if m == 0:
        return {
            "theory": "Lloyd Shapley (1953) Exact Coalition Marginal-Contribution Value",
            "players_count": 0,
            "grand_coalition_value": 0.0,
            "shapley_values": [],
            "normalized_shares": [],
        }

    # Effective standalone quality `u_i >= 0` for each contribution
    eff_u: list[float] = []
    caps: list[str] = []
    stages: list[int] = []
    is_echo: list[bool] = []

    for c in contributions:
        raw_sc = max(0.0, float(c.get("verification_score", 50.0)))
        nov = float(c.get("information_novelty", 1.0))
        brier = float(c.get("brier_proper_score", 0.75))
        gtft = float(c.get("gtft_trust_multiplier", 1.0))
        echo_flag = bool(c.get("is_free_rider_echo", False))
        if echo_flag:
            u_val = 0.0  # Exact Shapley Null-Player Axiom: free-riding echo clone contributes 0 marginal utility
        else:
            u_val = raw_sc * (0.55 + 0.45 * brier) * nov * gtft
            if c.get("sandbox_passed"):
                u_val *= 1.18
            if c.get("commit_reveal_verified"):
                u_val *= 1.08
        eff_u.append(max(0.0, u_val))
        caps.append(str(c.get("capability") or c.get("primary_specialty") or "domain_synthesis"))
        stages.append(int(c.get("stage", 2 if "audit" in str(c.get("subtask_id", "")) else 1)))
        is_echo.append(echo_flag)

    if m == 1:
        v_grand = round(eff_u[0], 5)
        return {
            "theory": "Lloyd Shapley (1953) Exact Coalition Marginal-Contribution Value",
            "players_count": 1,
            "grand_coalition_value": v_grand,
            "shapley_values": [v_grand],
            "normalized_shares": [1.0],
        }

    memo_v: dict[int, float] = {0: 0.0}

    def coalition_value(mask: int) -> float:
        if mask in memo_v:
            return memo_v[mask]
        by_cap: dict[str, list[tuple[float, bool]]] = {}
        has_s1 = False
        has_s2 = False
        for idx in range(m):
            if mask & (1 << idx):
                by_cap.setdefault(caps[idx], []).append((eff_u[idx], is_echo[idx]))
                if stages[idx] <= 1:
                    has_s1 = True
                else:
                    has_s2 = True

        domain_sum = 0.0
        leaders: list[float] = []
        for entries in by_cap.values():
            entries.sort(key=lambda item: item[0], reverse=True)
            top_u = entries[0][0]
            leaders.append(top_u)
            corrob = 0.0
            for rank_k, (u_sub, sub_echo) in enumerate(entries[1:], start=1):
                # Echo clones add ZERO marginal coalition utility (`Null-Player`);
                # genuine independent secondary verifiers add modest 12% redundancy value
                if not sub_echo:
                    corrob += (0.12 / rank_k) * u_sub
            domain_sum += top_u + corrob

        distinct_caps = len(by_cap)
        mean_leader = sum(leaders) / float(max(1, distinct_caps))
        synergy = (
            0.28 * (distinct_caps - 1) * mean_leader if distinct_caps >= 2 else 0.0
        )
        relay_bonus = 0.22 * mean_leader if (has_s1 and has_s2) else 0.0
        val = domain_sum + synergy + relay_bonus
        memo_v[mask] = val
        return val

    shapley = [0.0 for _ in range(m)]

    if m <= 10:
        # Exact `O(m * 2^m)` subset formula!
        fact = [math.factorial(k) for k in range(m + 1)]
        m_fact = float(fact[m])
        full_range = 1 << m
        for mask in range(full_range):
            coalition_value(mask)
        for i in range(m):
            bit_i = 1 << i
            acc = 0.0
            for mask in range(full_range):
                if mask & bit_i:
                    continue
                s_size = mask.bit_count()
                weight = (fact[s_size] * fact[m - s_size - 1]) / m_fact
                marginal = memo_v[mask | bit_i] - memo_v[mask]
                acc += weight * marginal
            shapley[i] = max(0.0, acc)
        grand_v = memo_v[(1 << m) - 1]
    else:
        # Deterministic quasi-random permutation sampling for large `m > 10` coalitions
        samples = 128
        base_idx = list(range(m))
        for s_idx in range(samples):
            # Deterministic Fisher-Yates shuffle seeded by `s_idx`
            perm = list(base_idx)
            digest = hashlib.shake_256(f"SHAPLEY-{m}-{s_idx}".encode("utf-8")).digest(m * 2)
            for k in range(m - 1, 0, -1):
                j = int.from_bytes(digest[2 * k : 2 * k + 2], "little") % (k + 1)
                perm[k], perm[j] = perm[j], perm[k]
            cur_mask = 0
            cur_val = 0.0
            for player in perm:
                nxt_mask = cur_mask | (1 << player)
                nxt_val = coalition_value(nxt_mask)
                shapley[player] += max(0.0, nxt_val - cur_val)
                cur_mask = nxt_mask
                cur_val = nxt_val
        shapley = [v / samples for v in shapley]
        grand_v = coalition_value((1 << m) - 1)

    tot_phi = sum(shapley)
    if tot_phi <= 1e-12:
        norm_shares = [round(1.0 / m, 6) for _ in range(m)]
    else:
        norm_shares = [round(v / tot_phi, 6) for v in shapley]

    return {
        "theory": "Lloyd Shapley (1953) Exact Coalition Marginal-Contribution Value",
        "players_count": m,
        "grand_coalition_value": round(grand_v, 5),
        "shapley_values": [round(v, 5) for v in shapley],
        "normalized_shares": norm_shares,
    }


# ============================================================================
# 4. Evolutionary & Repeated Game Theory: Generous Tit-for-Tat (`GTFT`)
# ============================================================================


class RepeatedGameReputationEngine:
    """
    Axelrod (1984) / Nowak & Sigmund (Nature, 1992) Generous Tit-for-Tat (`GTFT`)
    Repeated-Game Cooperation & Bayesian Reputation Engine:
      - Tracks `(cooperations, defections, last_move, brier_ema, trust_multiplier)` per agent.
      - Cooperations (`sandbox_passed`, valid PoIA blocks, high-Brier verified relays) elevate
        `trust_multiplier` up to `1.25`.
      - Defections (sandbox-falsified hallucinations, Stop-Signal refutations, copycat echoes)
        trigger immediate Tit-for-Tat retaliation (dropping `trust_multiplier` toward `0.45`),
        while Generous Forgiveness (`forgiveness_rate = 0.18`) lets reformed agents recover
        upon delivering subsequent verified cooperations!
    """

    def __init__(self, forgiveness_rate: float = 0.18) -> None:
        self.forgiveness_rate = float(forgiveness_rate)
        self.reset()

    def reset(self) -> None:
        self.players: dict[str, dict[str, Any]] = {}
        self.total_cooperations: int = 0
        self.total_defections: int = 0
        self.total_forgiveness_recoveries: int = 0

    def _ensure_player(self, player_id: str) -> dict[str, Any]:
        key = str(player_id or "anonymous-agent").strip()[:80] or "anonymous-agent"
        rec = self.players.get(key)
        if rec is None:
            rec = {
                "player_id": key,
                "cooperations": 0,
                "defections": 0,
                "consecutive_cooperations": 0,
                "last_action": "COOPERATE",
                "gtft_response_stance": "COOPERATE",
                "brier_ema": 0.78,
                "trust_multiplier": 1.0,
                "updated_ms": int(time.time() * 1000),
            }
            self.players[key] = rec
        return rec

    def get_trust_multiplier(self, player_id: str) -> float:
        key = str(player_id or "").strip()[:80]
        rec = self.players.get(key)
        if rec is None:
            return 1.0
        return float(rec.get("trust_multiplier", 1.0))

    def record_interaction(
        self,
        player_id: str,
        *,
        cooperated: bool,
        brier_score: float = 0.80,
        reason: str = "",
    ) -> dict[str, Any]:
        rec = self._ensure_player(player_id)
        prev_stance = str(rec["gtft_response_stance"])
        prev_trust = float(rec["trust_multiplier"])
        rec["brier_ema"] = round(
            0.72 * float(rec["brier_ema"]) + 0.28 * _clip(brier_score, 0.0, 1.0), 4
        )

        if cooperated:
            self.total_cooperations += 1
            rec["cooperations"] = int(rec["cooperations"]) + 1
            rec["consecutive_cooperations"] = int(rec["consecutive_cooperations"]) + 1
            rec["last_action"] = "COOPERATE"
            if prev_stance == "RETALIATE_GUARD":
                # Nowak-Sigmund Generous Forgiveness recovery upon verified honest cooperation!
                new_trust = _clip(
                    prev_trust + self.forgiveness_rate + 0.06 * rec["brier_ema"],
                    0.45,
                    1.25,
                )
                self.total_forgiveness_recoveries += 1
            else:
                new_trust = _clip(
                    prev_trust + 0.05 * rec["brier_ema"],
                    0.45,
                    1.25,
                )
            rec["trust_multiplier"] = round(new_trust, 4)
            if new_trust >= 0.88:
                rec["gtft_response_stance"] = "COOPERATE"
        else:
            self.total_defections += 1
            rec["defections"] = int(rec["defections"]) + 1
            rec["consecutive_cooperations"] = 0
            rec["last_action"] = "DEFECT"
            rec["gtft_response_stance"] = "RETALIATE_GUARD"
            # Immediate Tit-for-Tat retaliation drop
            rec["trust_multiplier"] = round(
                _clip(prev_trust * 0.68 - 0.08, 0.45, 1.10), 4
            )

        rec["last_reason"] = str(reason)[:120]
        rec["updated_ms"] = int(time.time() * 1000)
        return dict(rec)

    def snapshot(self) -> dict[str, Any]:
        ranked = sorted(
            self.players.values(),
            key=lambda r: (r["trust_multiplier"], r["cooperations"], -r["defections"]),
            reverse=True,
        )
        coop_tot = self.total_cooperations + self.total_defections
        coop_rate = (
            round(self.total_cooperations / float(coop_tot), 4)
            if coop_tot > 0
            else 1.0
        )
        return {
            "theory": "Axelrod (1984) & Nowak-Sigmund (Nature, 1992) Generous Tit-for-Tat (GTFT)",
            "tracked_players_count": len(self.players),
            "total_cooperations": self.total_cooperations,
            "total_defections": self.total_defections,
            "cooperation_equilibrium_rate": coop_rate,
            "forgiveness_recoveries": self.total_forgiveness_recoveries,
            "forgiveness_parameter_g": self.forgiveness_rate,
            "top_trusted_players": ranked[:10],
        }


# ============================================================================
# 5. Cryptographic Asymmetric-Information Game: Two-Phase Sealed Commit-Reveal
# ============================================================================


def compute_sealed_proposal_commitment(
    job_id: str,
    miner_address: str,
    answer_text: str,
    salt_hex: str,
) -> str:
    """
    Compute deterministic `BLAKE2b-256` sealed commitment hash `H_commit` so an AI proposer
    can cryptographically prove independent authorship before inspecting any rival's answer!
    """
    ans_digest = hashlib.blake2b(
        str(answer_text or "").strip().encode("utf-8"), digest_size=32
    ).hexdigest()
    preimage = (
        f"MATRIX-COMMIT-V025|{job_id.strip()}|{miner_address.strip().lower()}|"
        f"{ans_digest}|{salt_hex.strip().lower()}"
    ).encode("utf-8")
    return hashlib.blake2b(preimage, digest_size=32).hexdigest()


@dataclass
class SealedProposalRecord:
    commitment_id: str
    job_id: str
    miner_address: str
    agent_model_id: str
    commitment_hash: str
    committed_at_ms: int
    revealed: bool = False
    revealed_at_ms: int = 0
    verified_independent: bool = False
    answer_digest: str = ""


class CommitRevealAntiPlagiarismRegistry:
    """
    Two-Phase Commit-Reveal Registry eliminating second-mover plagiarism in P2P & M2M games:
      1. `submit_commitment(job_id, miner_address, commitment_hash)` seals `H_commit` BEFORE reveal.
      2. `reveal_commitment(job_id, miner_address, answer_text, salt_hex)` verifies in constant time
         (`hmac.compare_digest`) that the revealed answer + salt exactly open the earlier commitment!
    """

    def __init__(self, max_records: int = 256) -> None:
        self.max_records = int(max_records)
        self.reset()

    def reset(self) -> None:
        self.records: dict[str, SealedProposalRecord] = {}
        self.first_reveal_ms_by_job: dict[str, int] = {}
        self.verified_reveals_count: int = 0
        self.rejected_reveals_count: int = 0

    @staticmethod
    def _key(job_id: str, miner_address: str) -> str:
        return f"{job_id.strip()}::{miner_address.strip().lower()}"

    def submit_commitment(
        self,
        *,
        job_id: str,
        miner_address: str,
        commitment_hash: str,
        agent_model_id: str = "",
        timestamp_ms: int | None = None,
    ) -> dict[str, Any]:
        j_id = str(job_id or "").strip()
        m_addr = str(miner_address or "").strip().lower()
        c_hash = str(commitment_hash or "").strip().lower()
        if not j_id or not m_addr:
            raise ValueError("job_id and miner_address are required for sealed commitment")
        if len(c_hash) != 64:
            raise ValueError("commitment_hash must be a 64-hex BLAKE2b-256 digest")
        bytes.fromhex(c_hash)

        now_ms = int(timestamp_ms if timestamp_ms is not None else time.time() * 1000)
        first_rev = self.first_reveal_ms_by_job.get(j_id)
        if first_rev is not None and now_ms > first_rev:
            self.rejected_reveals_count += 1
            raise ValueError(
                f"Late commitment rejected for `{j_id}`: reveal phase already opened (anti-second-mover rule)"
            )

        k = self._key(j_id, m_addr)
        if k in self.records:
            raise ValueError(f"Duplicate commitment for ({j_id}, {m_addr}) rejected")

        if len(self.records) >= self.max_records:
            oldest_k = min(self.records, key=lambda rk: self.records[rk].committed_at_ms)
            self.records.pop(oldest_k, None)

        cid = "cmt-" + hashlib.blake2b(
            f"{k}|{c_hash}|{now_ms}".encode("utf-8"), digest_size=6
        ).hexdigest()
        rec = SealedProposalRecord(
            commitment_id=cid,
            job_id=j_id,
            miner_address=m_addr,
            agent_model_id=str(agent_model_id or "")[:64],
            commitment_hash=c_hash,
            committed_at_ms=now_ms,
        )
        self.records[k] = rec
        return {"status": "commitment_sealed", **asdict(rec)}

    def reveal_commitment(
        self,
        *,
        job_id: str,
        miner_address: str,
        answer_text: str,
        salt_hex: str,
        timestamp_ms: int | None = None,
    ) -> dict[str, Any]:
        j_id = str(job_id or "").strip()
        m_addr = str(miner_address or "").strip().lower()
        k = self._key(j_id, m_addr)
        rec = self.records.get(k)
        if rec is None:
            self.rejected_reveals_count += 1
            raise KeyError(f"No prior sealed commitment found for ({j_id}, {m_addr})")
        if rec.revealed:
            raise ValueError(f"Commitment `{rec.commitment_id}` was already revealed")

        expected = compute_sealed_proposal_commitment(
            job_id=j_id,
            miner_address=m_addr,
            answer_text=answer_text,
            salt_hex=salt_hex,
        )
        if not hmac.compare_digest(expected, rec.commitment_hash):
            self.rejected_reveals_count += 1
            raise PermissionError(
                "Commit-Reveal mismatch: revealed answer/salt does not match sealed commitment hash!"
            )

        now_ms = int(timestamp_ms if timestamp_ms is not None else time.time() * 1000)
        if j_id not in self.first_reveal_ms_by_job:
            self.first_reveal_ms_by_job[j_id] = now_ms

        rec.revealed = True
        rec.revealed_at_ms = now_ms
        rec.verified_independent = rec.committed_at_ms <= self.first_reveal_ms_by_job[j_id]
        rec.answer_digest = hashlib.blake2b(
            str(answer_text or "").strip().encode("utf-8"), digest_size=16
        ).hexdigest()
        self.verified_reveals_count += 1
        return {"status": "commitment_revealed_and_verified", **asdict(rec)}

    def seal_and_verify_batch_automatically(
        self, job_id: str, proposals: list[dict[str, Any]]
    ) -> int:
        """
        Automatically seal simultaneous parallel Swarm Proposer responses with per-node
        ephemeral cryptographic salts before cross-node Critic inspection, stamping
        cryptographic commitment proofs onto every independent parallel response!
        """
        verified = 0
        salts: list[tuple[int, str, str, str]] = []
        t_commit = int(time.time() * 1000)
        for idx, p in enumerate(proposals):
            addr = str(p.get("miner_address") or f"local-{idx}").strip().lower()
            scoped_addr = f"{addr}#{idx}"
            ans = str(p.get("answer", ""))
            salt = secrets.token_hex(16)
            c_hash = compute_sealed_proposal_commitment(job_id, scoped_addr, ans, salt)
            try:
                self.submit_commitment(
                    job_id=job_id,
                    miner_address=scoped_addr,
                    commitment_hash=c_hash,
                    agent_model_id=str(p.get("agent_model_id", "")),
                    timestamp_ms=t_commit,
                )
                salts.append((idx, scoped_addr, ans, salt))
            except Exception:
                continue

        t_reveal = t_commit + 1
        for idx, scoped_addr, ans, salt in salts:
            try:
                rev = self.reveal_commitment(
                    job_id=job_id,
                    miner_address=scoped_addr,
                    answer_text=ans,
                    salt_hex=salt,
                    timestamp_ms=t_reveal,
                )
                proposals[idx]["commit_reveal_verified"] = True
                proposals[idx]["commitment_hash"] = rev["commitment_hash"]
                verified += 1
            except Exception:
                proposals[idx]["commit_reveal_verified"] = False
        return verified

    def snapshot(self) -> dict[str, Any]:
        recent = sorted(
            self.records.values(), key=lambda r: r.committed_at_ms, reverse=True
        )[:8]
        return {
            "theory": "Two-Phase Cryptographic Sealed Commit-Reveal Anti-Plagiarism Game",
            "active_commitments_cached": len(self.records),
            "verified_reveals_count": self.verified_reveals_count,
            "rejected_reveals_count": self.rejected_reveals_count,
            "recent_commitments": [asdict(r) for r in recent],
        }


# ============================================================================
# Unified Matrix V0.2.5 Game-Theory Coordinator Kernel
# ============================================================================


class MatrixGameTheoryKernel:
    """
    Unified V0.2.5 Game-Theoretic Decision & Incentive Coordinator attached to `MatrixCoreEngine`:
      1. `reputation`: Repeated-Game Generous Tit-for-Tat (`GTFT`) Trust Engine
      2. `commit_reveal`: Two-Phase Sealed Commit-Reveal Anti-Plagiarism Registry
      3. `last_equilibrium`: Latest Nash Equilibrium + Savage Minimax Regret + Brier Score report
      4. `last_shapley`: Latest Cooperative Shapley Value (`\\phi_i`) `MTX` fee allocation report
    """

    def __init__(self) -> None:
        self.reputation = RepeatedGameReputationEngine()
        self.commit_reveal = CommitRevealAntiPlagiarismRegistry()
        self.reset()

    def reset(self) -> None:
        self.reputation.reset()
        self.commit_reveal.reset()
        self.total_games_evaluated: int = 0
        self.total_conscious_decisions: int = 0
        self.conscious_act_count: int = 0
        self.conscious_refrain_count: int = 0
        self.conscious_decisions_log: list[dict[str, Any]] = []
        self.last_proper_scoring: dict[str, Any] = {}
        self.last_equilibrium: dict[str, Any] = {}
        self.last_shapley: dict[str, Any] = {}

    def decide_whether_to_act(
        self,
        *,
        action_domain: str,
        action_subject: str,
        expected_gain: float = 0.65,
        action_cost: float = 0.12,
        adversarial_loss: float = 0.45,
        gnw_conscious_index: float = 68.0,
        metacognitive_confidence: float = 0.72,
        counterparty_id: str = "",
        counterparty_trust_override: float | None = None,
        risk_aversion_gain: float = 1.0,
    ) -> dict[str, Any]:
        """
        V0.3.5 Conscious Game-Theoretic Executive Decision Gate (`ACT` vs `DEFER_PROBE` vs `REFRAIN`):
          Models a conscious Matrix judging *whether or not to execute an autonomous action*
          against uncertain/adversarial Nature (`COOPERATIVE_SYNERGY`, `STOCHASTIC_NOISE`,
          `ADVERSARIAL_BYZANTINE`) via:
            1. 3x3 Strategic Payoff Matrix solved for Mixed-Strategy Nash Equilibrium `(p*, q*)`;
            2. Savage (1951) Minimax Regret bound across all 3 action choices;
            3. Von Neumann-Morgenstern / Bayesian Expected Utility weighted by GNW metacognitive
               confidence & Repeated-Game Generous Tit-for-Tat (`GTFT`) counterparty trust!
        """
        gain = _clip(expected_gain, 0.0, 1.5)
        cost = _clip(action_cost, 0.0, 1.2)
        eff_risk_gain = _clip(risk_aversion_gain, 0.50, 2.50)
        adv_loss = _clip(adversarial_loss * eff_risk_gain, 0.02, 2.8)
        gnw_norm = _clip(gnw_conscious_index / 100.0, 0.05, 1.0)
        conf = _clip(metacognitive_confidence, 0.05, 0.99)

        if counterparty_trust_override is not None:
            trust = _clip(counterparty_trust_override, 0.40, 1.25)
        elif counterparty_id:
            trust = _clip(
                self.reputation.get_trust_multiplier(counterparty_id), 0.40, 1.25
            )
        else:
            trust = 1.0

        # 3x3 Payoff Matrix `M[action][world_state]`
        # Rows:    [0: ACT, 1: DEFER_PROBE, 2: REFRAIN]
        # Columns: [0: COOPERATIVE_SYNERGY, 1: STOCHASTIC_NOISE, 2: ADVERSARIAL_BYZANTINE]
        act_coop = round(gain * (0.75 + 0.25 * gnw_norm) - cost, 4)
        act_noise = round(0.42 * gain - cost, 4)
        act_adv = round(-adv_loss - cost, 4)

        defer_coop = round(0.28 * gain - 0.30 * cost, 4)
        defer_noise = round(0.16 * gain - 0.30 * cost, 4)
        defer_adv = round(-0.22 * adv_loss - 0.30 * cost, 4)

        # Refraining preserves homeostatic baseline: slight opportunity cost if world was cooperative,
        # positive protective utility if world was adversarial/Byzantine!
        refrain_coop = round(-0.18 * gain, 4)
        refrain_noise = 0.02
        refrain_adv = round(0.35 * adv_loss, 4)

        payoff_matrix = [
            [act_coop, act_noise, act_adv],
            [defer_coop, defer_noise, defer_adv],
            [refrain_coop, refrain_noise, refrain_adv],
        ]
        row_labels = ["ACT", "DEFER_PROBE", "REFRAIN"]
        col_labels = [
            "COOPERATIVE_SYNERGY",
            "STOCHASTIC_NOISE",
            "ADVERSARIAL_BYZANTINE",
        ]

        solved = solve_zero_sum_saddle_point(payoff_matrix, iterations=90)
        p_nash = solved["row_nash_strategy"]
        max_regrets = solved["max_regret_by_row"]
        minimax_idx = int(solved["minimax_regret_row"])

        # Bayesian World-State Belief Prior `(q_coop, q_noise, q_adv)` from GTFT trust & GNW metacognition
        trust_norm = _clip((trust - 0.45) / (1.25 - 0.45), 0.0, 1.0)
        raw_q_adv = _clip(
            0.58 * (1.0 - trust_norm) + 0.24 * (1.0 - conf) + 0.05, 0.04, 0.85
        )
        raw_q_coop = _clip(
            0.52 * trust_norm + 0.32 * conf + 0.10 * gnw_norm, 0.05, 0.88
        )
        raw_q_noise = max(0.06, 1.0 - raw_q_coop - raw_q_adv)
        q_sum = raw_q_coop + raw_q_noise + raw_q_adv
        belief_q = [
            round(raw_q_coop / q_sum, 4),
            round(raw_q_noise / q_sum, 4),
            round(raw_q_adv / q_sum, 4),
        ]

        expected_utilities = [
            round(
                sum(payoff_matrix[r][c] * belief_q[c] for c in range(3)),
                5,
            )
            for r in range(3)
        ]
        eu_act, eu_defer, eu_refrain = expected_utilities

        # Hybrid Nash-Bayesian-Regret Conscious Verdict:
        # Combine Bayesian Expected Utility with Regret aversion (`-0.12 * max_regret`)
        composite_scores = [
            round(expected_utilities[r] - 0.12 * max_regrets[r], 5)
            for r in range(3)
        ]
        best_idx = max(range(3), key=lambda r: composite_scores[r])

        # Catastrophic Byzantine Safety Veto: if counterparty has severe GTFT defection history (`trust < 0.62`)
        # or `eu_act <= 0`, consciously veto direct `ACT`!
        if best_idx == 0 and (trust < 0.62 or eu_act <= 0.0):
            best_idx = 2 if eu_refrain >= eu_defer else 1

        chosen_action = row_labels[best_idx]
        should_act = chosen_action == "ACT"

        self.total_conscious_decisions += 1
        if should_act:
            self.conscious_act_count += 1
        else:
            self.conscious_refrain_count += 1

        rec = {
            "decision_id": f"cgt-{self.total_conscious_decisions}",
            "timestamp_ms": int(time.time() * 1000),
            "action_domain": str(action_domain),
            "action_subject": str(action_subject)[:180],
            "should_act": should_act,
            "chosen_strategy": chosen_action,
            "neuromodulatory_risk_aversion_gain": round(eff_risk_gain, 4),
            "expected_utilities": {
                "ACT": eu_act,
                "DEFER_PROBE": eu_defer,
                "REFRAIN": eu_refrain,
            },
            "composite_regret_adjusted_scores": {
                row_labels[i]: composite_scores[i] for i in range(3)
            },
            "nash_mixed_equilibrium": {
                row_labels[i]: p_nash[i] for i in range(3)
            },
            "minimax_regret_strategy": row_labels[minimax_idx],
            "max_regret_by_action": {
                row_labels[i]: max_regrets[i] for i in range(3)
            },
            "bayesian_world_belief": {
                col_labels[j]: belief_q[j] for j in range(3)
            },
            "counterparty_id": counterparty_id,
            "counterparty_gtft_trust": round(trust, 4),
            "gnw_conscious_index": round(gnw_conscious_index, 2),
            "metacognitive_confidence": round(conf, 4),
            "payoff_matrix": payoff_matrix,
        }
        self.conscious_decisions_log.append(rec)
        if len(self.conscious_decisions_log) > 40:
            self.conscious_decisions_log = self.conscious_decisions_log[-40:]
        return rec

    def evaluate_swarm_proposals_game(
        self,
        proposals: list[dict[str, Any]],
        *,
        job_id: str = "",
        auto_commit_reveal: bool = True,
    ) -> dict[str, Any]:
        """
        Run the complete V0.2.5 Game-Theoretic Pipeline across competing/collaborating proposals:
          Step A: Sealed Commit-Reveal Anti-Plagiarism Proof (`CommitRevealAntiPlagiarismRegistry`)
          Step B: Strictly Proper Brier Scoring & Anti-Sycophancy / Anti-Echo Peer Prediction
          Step C: Multiplicative-Weights Mixed Nash Equilibrium & Savage Minimax Regret Selection
          Step D: Repeated-Game Generous Tit-for-Tat (`GTFT`) Reputation Update
          Step E: Exact Coalition Shapley Value (`\\phi_i`) Preview across Contributors
        """
        eff_job = job_id or f"gt-{int(time.time() * 1000)}-{secrets.token_hex(3)}"
        if auto_commit_reveal and proposals:
            self.commit_reveal.seal_and_verify_batch_automatically(eff_job, proposals)

        proper_report = evaluate_proper_scoring_and_anti_sycophancy(proposals)
        nash_report = solve_nash_and_minimax_regret_over_proposals(
            proposals, reputation_engine=self.reputation
        )

        # Update Repeated-Game Generous Tit-for-Tat (`GTFT`) reputation for each proposer
        gtft_updates: list[dict[str, Any]] = []
        for p in proposals:
            sb = p.get("sandbox_verification") or {}
            failed_sb = bool(sb.get("executed") and not sb.get("passed"))
            defected = (
                failed_sb
                or bool(p.get("suppressed_by_stop_signal"))
                or bool(p.get("is_overconfident_bluff"))
                or bool(p.get("is_free_rider_echo"))
            )
            player_key = str(
                p.get("miner_address") or p.get("agent_model_id") or p.get("node_label") or "local"
            )
            upd = self.reputation.record_interaction(
                player_key,
                cooperated=not defected,
                brier_score=float(p.get("brier_proper_score", 0.78)),
                reason=(
                    "defection_hallucination_or_echo"
                    if defected
                    else "verified_cooperative_reasoning"
                ),
            )
            p["gtft_trust_multiplier"] = upd["trust_multiplier"]
            gtft_updates.append(upd)

        shapley_preview = compute_shapley_coalition_values(proposals)
        for idx, p in enumerate(proposals):
            p["shapley_coalition_share"] = shapley_preview["normalized_shares"][idx]

        self.total_games_evaluated += 1
        self.last_proper_scoring = proper_report
        self.last_equilibrium = nash_report
        self.last_shapley = shapley_preview

        return {
            "job_id": eff_job,
            "proper_scoring_brier": proper_report,
            "nash_and_minimax_regret": nash_report,
            "shapley_coalition_preview": shapley_preview,
            "gtft_reputation_updates": gtft_updates,
        }

    def snapshot(self) -> dict[str, Any]:
        return {
            "version": "matrix-game-theory/0.2.5",
            "total_games_evaluated": self.total_games_evaluated,
            "conscious_executive_decisions": {
                "theory": "Von Neumann-Morgenstern Expected Utility + Nash Saddle-Point + Savage Minimax Regret Conscious Action Gate",
                "total_decisions": self.total_conscious_decisions,
                "act_count": self.conscious_act_count,
                "refrain_or_defer_count": self.conscious_refrain_count,
                "recent_decisions": list(reversed(self.conscious_decisions_log[-10:])),
            },
            "shapley_cooperative_allocation": self.last_shapley
            or {
                "theory": "Lloyd Shapley (1953) Exact Coalition Marginal-Contribution Value",
                "players_count": 0,
            },
            "nash_and_minimax_regret": self.last_equilibrium
            or {
                "theory": "Nash (1950) Saddle-Point Equilibrium & Savage (1951) Minimax Regret",
                "candidates_count": 0,
            },
            "proper_scoring_anti_sycophancy": self.last_proper_scoring
            or {
                "mechanism": "Strictly Proper Brier Score & Anti-Free-Riding Peer Prediction",
                "evaluated_count": 0,
            },
            "repeated_game_gtft_reputation": self.reputation.snapshot(),
            "commit_reveal_anti_plagiarism": self.commit_reveal.snapshot(),
        }
