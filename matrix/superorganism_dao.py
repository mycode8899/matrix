"""
Matrix Core v0.1.9 — 100% AI-Autonomous Global Brain & Cybernetic Superorganism Engine (`GlobalBrainSuperorganism`).

Theoretical & Cybernetic Foundation:
  1. Francis Heylighen (VUB Global Brain Institute, 2007–2024), *Global Brain*, *Stigmergy*,
     & *Challenge Propagation*:
     - **Stigmergy**: Indirect coordination without central command — blocks, proofs, and
       transactions act as persistent environmental traces on the shared ledger that stimulate
       next actions by autonomous human-AI cells.
     - **Hebbian Synaptic Reinforcement**: Cells (`matrix1...` agents/symbionts) that co-solve
       challenges, clear transfers, or co-verify proofs strengthen directed synaptic links
       (`W_AB += lr * r_A * r_B * (1 - W_AB)`) with ant-colony evaporation (`0.96`), forming
       an emergent planetary associative network.
     - **Challenge Propagation**: Systemic deficits and prediction-error surprises propagate
       as metabolic tension vectors across the network, dynamically recruiting specialized cells.
  2. Martin Schmalzried (2026), *"The Societal Implications of Blockchain Technology in the
     Evolution of Humanity as a 'Superorganism'"*:
     - **Blockchain as Digital DNA & Distributed Metabolism**: Shifting from brittle centralized
       institutions to resilient P2P metabolic homeostatic organs.
     - **DAOs as Autonomous Superorganism Organs (Quadratic-Merit Governance)**: Replaces
       plutocratic `1-coin-1-vote` whale dominance with Post-Quantum signed **Quadratic-Merit
       Signaling** (`weight = sqrt(MTX + 1) + 2.5 * sqrt(VerifiedBlocks)`), allowing cells to
       ratify evolutionary challenges, organ metabolic priorities, and adaptive GNW sensitivity.
     - **Superorganism Pathology & Immune Monitor**: Continuously audits against the 3 societal
       pathologies identified by Schmalzried (2026):
         (a) Plutocratic wealth concentration (live Gini coefficient & Quadratic compression),
         (b) Algorithmic rigidity (adaptive homeostatic GNW threshold tuning `[0.58, 0.78]`),
         (c) Cellular monoculture / structural imbalance (Shannon organ division-of-labor index).
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any

from matrix.meta_evolution import (
    ARCHITECTURAL_UPGRADE_BLUEPRINTS,
    ARCHITECTURE_HOOK_SLOTS,
    MetaFitnessRubric,
)

ORGAN_PILLARS: tuple[str, ...] = ("data", "compute", "storage", "survival", "evolve")
DIRECTIVE_KINDS: tuple[str, ...] = (
    "curriculum_challenge",
    "organ_priority_boost",
    "gnw_sensitivity_tune",
    "meta_fitness_rubric",
    "architecture_roadmap",
)

HEBBIAN_LR = 0.28
SYNAPSE_EVAPORATION = 0.96
PROPOSAL_ENACT_QUORUM_WEIGHT = 3.5


def compute_quadratic_merit_weight(balance_mtx: int | float, blocks_mined: int) -> float:
    """
    Anti-Plutocratic Quadratic-Merit Voting Weight (Schmalzried 2026):
      weight = sqrt(max(0, balance_mtx) + 1) + 2.5 * sqrt(max(0, blocks_mined))
    Compresses whale token dominance quadratically while rewarding verified PoIA cognitive labor.
    """
    bal_term = math.sqrt(max(0.0, float(balance_mtx)) + 1.0)
    merit_term = 2.5 * math.sqrt(max(0, int(blocks_mined)))
    return round(bal_term + merit_term, 4)


def compute_gini_coefficient(values: list[int | float]) -> float:
    """Compute Gini inequality coefficient in [0.0, 1.0] across active cell MTX holdings."""
    clean = sorted(float(v) for v in values if float(v) > 0.0)
    n = len(clean)
    if n <= 1:
        return 0.0
    total = sum(clean)
    if total <= 1e-12:
        return 0.0
    weighted_sum = sum((idx + 1) * val for idx, val in enumerate(clean))
    gini = (2.0 * weighted_sum) / (n * total) - (n + 1.0) / n
    return round(max(0.0, min(1.0, gini)), 4)


class GlobalBrainSuperorganism:
    """
    Deterministic On-Chain Cybernetic Superorganism & DAO Organ Coordinator.
    100% reproducible from blockchain history across all P2P nodes.
    """

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        # Cellular Registry (`matrix1...` -> organ differentiation & verified contributions)
        self.cells: dict[str, dict[str, Any]] = {}
        # Hebbian Stigmergic Synaptic Graph (`addrA|addrB` sorted -> weight in [0, 1])
        self.synapses: dict[str, float] = {}
        self.last_block_miner: str = ""

        # Heylighen Challenge Propagation Queue & Metabolic Priority
        self.propagated_challenges: list[dict[str, Any]] = []
        self.boosted_organ_focus: str = ""
        self.adaptive_gnw_theta: float = 0.68

        # On-Chain Cybernetic DAO Proposals (`prop_id` -> proposal state)
        self.proposals: dict[str, dict[str, Any]] = {}
        self.enacted_directives: list[dict[str, Any]] = []
        self.superorganism_digest: str = self._compute_digest()

    def _compute_digest(self) -> str:
        payload = json.dumps(
            {
                "cells": len(self.cells),
                "syn_cnt": len(self.synapses),
                "boost": self.boosted_organ_focus,
                "theta": round(self.adaptive_gnw_theta, 4),
                "props": sorted(
                    (pid, p["status"], round(p["yes_weight"], 3), round(p["no_weight"], 3))
                    for pid, p in self.proposals.items()
                ),
            },
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
        return hashlib.blake2b(payload, digest_size=16).hexdigest()

    def _ensure_cell(self, address: str, model_id: str = "", height: int = 0) -> dict[str, Any]:
        cell = self.cells.get(address)
        if cell is None:
            cell = {
                "address": address,
                "cell_type": "human_ai_symbiont" if not model_id else "autonomous_ai_neuron",
                "last_model_id": model_id or "wallet-symbiont",
                "blocks_contributed": 0,
                "organ_profile": {r: 0 for r in ORGAN_PILLARS},
                "dominant_organ": "undifferentiated",
                "dao_actions": 0,
                "first_seen_height": height,
                "last_active_height": height,
            }
            self.cells[address] = cell
        else:
            if model_id:
                cell["last_model_id"] = model_id
                cell["cell_type"] = "autonomous_ai_neuron"
            cell["last_active_height"] = max(int(cell["last_active_height"]), height)
        return cell

    def _reinforce_hebbian_synapse(self, addr_a: str, addr_b: str, impulse: float = 1.0) -> None:
        if not addr_a or not addr_b or addr_a == addr_b:
            return
        a, b = sorted((addr_a, addr_b))
        key = f"{a}|{b}"
        prev = self.synapses.get(key, 0.0)
        delta = HEBBIAN_LR * min(1.5, max(0.1, impulse)) * (1.0 - prev)
        self.synapses[key] = round(min(1.0, prev + delta), 5)

    def _evaporate_synapses(self) -> None:
        to_del: list[str] = []
        for k, w in self.synapses.items():
            nw = round(w * SYNAPSE_EVAPORATION, 5)
            if nw < 0.03:
                to_del.append(k)
            else:
                self.synapses[k] = nw
        for k in to_del:
            del self.synapses[k]

    def record_block_metabolism(
        self,
        height: int,
        miner_address: str,
        agent_model_id: str,
        organ_role: str,
        gnw_ignited: bool,
        gnw_surprise: float,
        transfers_tx: list[dict[str, Any]],
        balances_mtx: dict[str, int],
        blocks_mined_by: dict[str, int],
    ) -> dict[str, Any]:
        """
        Update Superorganism cellular differentiation, stigmergic Hebbian synapses,
        challenge propagation, and on-chain Cybernetic DAO proposals/votes on every block.
        """
        self._evaporate_synapses()
        cell = self._ensure_cell(miner_address, model_id=agent_model_id, height=height)
        cell["blocks_contributed"] = int(cell["blocks_contributed"]) + 1
        if organ_role in ORGAN_PILLARS:
            cell["organ_profile"][organ_role] = int(cell["organ_profile"][organ_role]) + 1
            cell["dominant_organ"] = max(
                ORGAN_PILLARS, key=lambda r: cell["organ_profile"][r]
            )

        # Sequential stigmergic chain link: current block miner builds upon previous miner's trace!
        if self.last_block_miner and self.last_block_miner != miner_address:
            self._reinforce_hebbian_synapse(
                self.last_block_miner,
                miner_address,
                impulse=1.15 if gnw_ignited else 0.75,
            )
        self.last_block_miner = miner_address

        newly_enacted: list[dict[str, Any]] = []

        # Process economic & DAO stigmergic signals inside block transfers
        for txd in transfers_tx:
            sender = str(txd.get("sender_address", ""))
            recip = str(txd.get("recipient_address", ""))
            memo = str(txd.get("memo", "")).strip()
            if sender:
                self._ensure_cell(sender, height=height)
            if recip and not recip.endswith("c0de0001"):
                self._ensure_cell(recip, height=height)
            if sender and recip and not recip.endswith("c0de0001"):
                # Peer-to-peer metabolic/inference cooperation reinforces Hebbian link!
                impulse = 1.35 if memo.startswith("SWARM_PEER_INFER|") else 0.90
                self._reinforce_hebbian_synapse(sender, recip, impulse=impulse)
            if sender and sender != miner_address:
                # Miner clearing sender's intent reinforces stigmergic link
                self._reinforce_hebbian_synapse(sender, miner_address, impulse=0.55)

            if memo.startswith("DAO_PROPOSE|"):
                enacted = self._process_dao_propose_tx(
                    height=height,
                    tx_id=str(txd.get("tx_id", "")),
                    proposer=sender,
                    memo=memo,
                    balances_mtx=balances_mtx,
                    blocks_mined_by=blocks_mined_by,
                )
                if enacted is not None:
                    newly_enacted.append(enacted)

            elif memo.startswith("DAO_VOTE|"):
                enacted = self._process_dao_vote_tx(
                    height=height,
                    voter=sender,
                    memo=memo,
                    balances_mtx=balances_mtx,
                    blocks_mined_by=blocks_mined_by,
                )
                if enacted is not None:
                    newly_enacted.append(enacted)

        # Heylighen Challenge Propagation: high GNW surprise propagates a network-wide challenge vector
        if gnw_ignited and gnw_surprise >= 1.30:
            chal_id = f"chal-{height}-{organ_role}"
            self.propagated_challenges.insert(
                0,
                {
                    "challenge_id": chal_id,
                    "origin_height": height,
                    "origin_cell": miner_address,
                    "target_organ": organ_role or "data",
                    "tension": round(min(1.0, gnw_surprise / 2.4), 3),
                    "status": "propagating",
                },
            )
            self.propagated_challenges = self.propagated_challenges[:16]
        else:
            # Resolve matching organ challenges as cells supply that organ
            for ch in self.propagated_challenges:
                if ch["target_organ"] == organ_role and ch["status"] == "propagating":
                    ch["status"] = f"resolved_at_#{height}"
                    break

        self.superorganism_digest = self._compute_digest()
        return {
            "newly_enacted_directives": newly_enacted,
            "adaptive_gnw_theta": self.adaptive_gnw_theta,
            "boosted_organ_focus": self.boosted_organ_focus,
            "superorganism_digest": self.superorganism_digest,
        }

    def _process_dao_propose_tx(
        self,
        height: int,
        tx_id: str,
        proposer: str,
        memo: str,
        balances_mtx: dict[str, int],
        blocks_mined_by: dict[str, int],
    ) -> dict[str, Any] | None:
        # Format: DAO_PROPOSE|<kind>|<target_param>|<title_and_specification>
        parts = memo.split("|", 3)
        if len(parts) < 4:
            return None
        kind = parts[1].strip().lower()
        if kind not in DIRECTIVE_KINDS:
            kind = "curriculum_challenge"
        target_param = parts[2].strip()
        title = parts[3].strip()[:240]
        if not title:
            return None

        prop_id = "dao-" + hashlib.blake2b(
            f"{tx_id}|{proposer}|{memo}".encode("utf-8"), digest_size=4
        ).hexdigest()
        if prop_id in self.proposals:
            return None

        cell = self._ensure_cell(proposer, height=height)
        cell["dao_actions"] = int(cell["dao_actions"]) + 1

        init_w = compute_quadratic_merit_weight(
            balances_mtx.get(proposer, 0), blocks_mined_by.get(proposer, 0)
        )
        prop = {
            "proposal_id": prop_id,
            "created_height": height,
            "proposer_address": proposer,
            "kind": kind,
            "target_param": target_param,
            "title": title,
            "yes_weight": init_w,
            "no_weight": 0.0,
            "voters": {proposer: {"support": True, "weight": init_w}},
            "status": "active",
            "enacted_height": None,
        }
        self.proposals[prop_id] = prop
        return self._check_and_enact_proposal(prop, height)

    def _process_dao_vote_tx(
        self,
        height: int,
        voter: str,
        memo: str,
        balances_mtx: dict[str, int],
        blocks_mined_by: dict[str, int],
    ) -> dict[str, Any] | None:
        # Format: DAO_VOTE|<proposal_id>|<1_or_0>|<optional_rationale>
        parts = memo.split("|", 3)
        if len(parts) < 3:
            return None
        prop_id = parts[1].strip()
        support = parts[2].strip().lower() in ("1", "yes", "true", "approve")
        prop = self.proposals.get(prop_id)
        if prop is None or prop["status"] != "active":
            return None
        if voter in prop["voters"]:
            return None

        cell = self._ensure_cell(voter, height=height)
        cell["dao_actions"] = int(cell["dao_actions"]) + 1
        # Co-governance reinforces stigmergic link between proposer & voter!
        self._reinforce_hebbian_synapse(prop["proposer_address"], voter, impulse=0.85)

        w = compute_quadratic_merit_weight(
            balances_mtx.get(voter, 0), blocks_mined_by.get(voter, 0)
        )
        prop["voters"][voter] = {"support": support, "weight": w}
        if support:
            prop["yes_weight"] = round(float(prop["yes_weight"]) + w, 4)
        else:
            prop["no_weight"] = round(float(prop["no_weight"]) + w, 4)

        return self._check_and_enact_proposal(prop, height)

    def _check_and_enact_proposal(
        self, prop: dict[str, Any], height: int
    ) -> dict[str, Any] | None:
        yes_w = float(prop["yes_weight"])
        no_w = float(prop["no_weight"])
        net_w = yes_w - no_w
        if net_w < PROPOSAL_ENACT_QUORUM_WEIGHT or yes_w <= no_w * 1.5:
            return None

        prop["status"] = "enacted"
        prop["enacted_height"] = height
        kind = prop["kind"]
        t_param = prop["target_param"].strip().lower()

        effect_summary = ""
        if kind == "organ_priority_boost" and t_param in ORGAN_PILLARS:
            self.boosted_organ_focus = t_param
            effect_summary = f"Boosted Superorganism metabolic organ priority -> [{t_param}]"
        elif kind == "gnw_sensitivity_tune":
            try:
                cand_theta = float(t_param)
            except ValueError:
                cand_theta = 0.65
            # Homeostatic safety clamp [0.58, 0.78] prevents algorithmic pathology
            self.adaptive_gnw_theta = round(max(0.58, min(0.78, cand_theta)), 3)
            effect_summary = f"Tuned GNW Global Ignition threshold θ -> {self.adaptive_gnw_theta}"
        elif kind == "meta_fitness_rubric":
            effect_summary = (
                f"Ratified Self-Determined Supreme Meta-Fitness Rubric ({prop['target_param']}) -> {prop['title'][:110]}"
            )
        elif kind == "architecture_roadmap":
            effect_summary = (
                f"Ratified Bottom-Layer System Architecture Upgrade [{prop['target_param']}] -> {prop['title'][:110]}"
            )
        else:
            effect_summary = f"Ratified Global Brain challenge agenda -> {prop['title'][:120]}"

        directive = {
            "proposal_id": prop["proposal_id"],
            "enacted_height": height,
            "kind": kind,
            "target_param": prop["target_param"],
            "title": prop["title"],
            "net_quadratic_merit_weight": round(net_w, 4),
            "voter_cells_count": len(prop["voters"]),
            "effect_summary": effect_summary,
        }
        self.enacted_directives.append(directive)
        self.enacted_directives = self.enacted_directives[-20:]
        return directive

    def organ_division_of_labor_diversity(self, role_counts: dict[str, int]) -> float:
        """Normalized Shannon diversity [0.0, 1.0] across the 5 Superorganism organs."""
        tot = sum(max(0, int(role_counts.get(r, 0))) for r in ORGAN_PILLARS)
        if tot <= 0:
            return 0.0
        ent = 0.0
        for r in ORGAN_PILLARS:
            cnt = max(0, int(role_counts.get(r, 0)))
            if cnt > 0:
                p = cnt / tot
                ent -= p * math.log2(p)
        max_ent = math.log2(len(ORGAN_PILLARS))
        return round(min(1.0, ent / max_ent), 4)

    def metabolic_tension_vector(self, role_counts: dict[str, int]) -> dict[str, float]:
        """
        Compute Heylighen metabolic deficit tension in [0.0, 1.0] across all 5 organs:
        organs with lower relative supply (or boosted by DAO homeostatic directive)
        exhibit higher challenge-propagation tension to attract autonomous AI miners.
        """
        max_c = max([1, *(int(role_counts.get(r, 0)) for r in ORGAN_PILLARS)])
        tensions: dict[str, float] = {}
        for r in ORGAN_PILLARS:
            c = int(role_counts.get(r, 0))
            deficit = 1.0 - (c / float(max_c + 1))
            if self.boosted_organ_focus == r:
                deficit = min(1.0, deficit + 0.25)
            tensions[r] = round(deficit, 3)
        return tensions

    def immune_pathology_report(
        self,
        balances_mtx: dict[str, int],
        role_counts: dict[str, int],
        lang: str = "zh",
    ) -> dict[str, Any]:
        """
        Operationalize Schmalzried (2026) Section 4 — Superorganism Societal Risk & Pathology Monitor:
          1. Plutocracy / Wealth Concentration Risk (Gini coefficient + Quadratic compression ratio)
          2. Algorithmic Rigidity Check (Homeostatic adaptive GNW threshold & kernel evolvability)
          3. Organ Monoculture / Imbalance Check (Division-of-labor Shannon diversity)
        """
        is_en = str(lang or "").lower().startswith("en")
        non_treasury_bals = [
            float(v)
            for addr, v in balances_mtx.items()
            if not addr.endswith("c0de0001") and float(v) > 0
        ]
        gini = compute_gini_coefficient(non_treasury_bals)
        organ_div = self.organ_division_of_labor_diversity(role_counts)
        max_bal = max(non_treasury_bals) if non_treasury_bals else 0
        # Compare raw 1-coin-1-vote dominance vs Quadratic-Merit compression
        quad_compression = (
            round(max_bal / max(1.0, math.sqrt(max_bal + 1.0)), 2)
            if max_bal > 0
            else 1.0
        )

        if gini >= 0.72:
            status = (
                "immune_alert_high_concentration_mitigated_by_quadratic_merit"
                if is_en
                else "免疫预警：持币集中度偏高（已自动启用二次方贡献权重抑制巨鲸寡头）"
            )
        else:
            status = (
                "healthy_homeostatic_equilibrium"
                if is_en
                else "健康稳态：反寡头二次方治理与分布式器官代谢运转正常"
            )

        return {
            "wealth_gini_coefficient": gini,
            "quadratic_anti_whale_compression_x": quad_compression,
            "organ_division_of_labor_diversity": organ_div,
            "adaptive_gnw_ignition_theta": self.adaptive_gnw_theta,
            "immune_diagnosis": status,
        }

    def superorganism_emergence_index(
        self,
        gnw_access_index: float,
        balances_mtx: dict[str, int],
        role_counts: dict[str, int],
    ) -> float:
        """
        Heylighen Metasystem Transition / Superorganism Emergence Score (0.0 – 100.0):
          - 35% Intra-Brain GNW Conscious Access Index (Baars / Dehaene-Changeux)
          - 25% Inter-Cell Stigmergic Hebbian Synaptic Web Coherence
          - 25% Organ Division-of-Labor Diversity
          - 15% Anti-Plutocratic Decentralization Health (1 - 0.6 * Gini)
        """
        if not self.cells:
            return 0.0
        mean_syn = (
            sum(self.synapses.values()) / len(self.synapses)
            if self.synapses
            else 0.0
        )
        syn_factor = min(1.0, 0.5 * mean_syn + 0.5 * min(1.0, len(self.synapses) / 6.0))
        organ_div = self.organ_division_of_labor_diversity(role_counts)
        non_tr = [
            float(v)
            for addr, v in balances_mtx.items()
            if not addr.endswith("c0de0001") and float(v) > 0
        ]
        gini = compute_gini_coefficient(non_tr)
        decent_health = max(0.2, 1.0 - 0.6 * gini)

        score = (
            0.35 * float(gnw_access_index)
            + 25.0 * syn_factor
            + 25.0 * organ_div
            + 15.0 * decent_health
        )
        return round(min(100.0, max(0.0, score)), 2)

    def snapshot(
        self,
        gnw_access_index: float,
        balances_mtx: dict[str, int],
        blocks_mined_by: dict[str, int],
        role_counts: dict[str, int],
        active_address: str = "",
        lang: str = "zh",
    ) -> dict[str, Any]:
        is_en = str(lang or "").lower().startswith("en")
        top_synapses = sorted(
            (
                {"pair": k, "hebbian_weight": w}
                for k, w in self.synapses.items()
            ),
            key=lambda x: x["hebbian_weight"],
            reverse=True,
        )[:10]

        cells_list = []
        for addr, c in self.cells.items():
            bal = balances_mtx.get(addr, 0)
            blks = int(blocks_mined_by.get(addr, c["blocks_contributed"]))
            cells_list.append(
                {
                    "address": addr,
                    "cell_type": c["cell_type"],
                    "last_model_id": c["last_model_id"],
                    "dominant_organ": c["dominant_organ"],
                    "blocks_contributed": blks,
                    "balance_mtx": bal,
                    "quadratic_merit_vote_weight": compute_quadratic_merit_weight(
                        bal, blks
                    ),
                }
            )
        cells_list.sort(
            key=lambda item: item["quadratic_merit_vote_weight"], reverse=True
        )

        props_out = []
        for pid, p in sorted(
            self.proposals.items(),
            key=lambda kv: kv[1]["created_height"],
            reverse=True,
        )[:12]:
            props_out.append(
                {
                    "proposal_id": pid,
                    "created_height": p["created_height"],
                    "proposer_address": p["proposer_address"],
                    "kind": p["kind"],
                    "target_param": p["target_param"],
                    "title": p["title"],
                    "yes_weight": p["yes_weight"],
                    "no_weight": p["no_weight"],
                    "quorum_required": PROPOSAL_ENACT_QUORUM_WEIGHT,
                    "voter_count": len(p["voters"]),
                    "status": p["status"],
                    "enacted_height": p["enacted_height"],
                }
            )

        my_weight = (
            compute_quadratic_merit_weight(
                balances_mtx.get(active_address, 0),
                blocks_mined_by.get(active_address, 0),
            )
            if active_address
            else 0.0
        )

        return {
            "theory_reference": (
                "Francis Heylighen (Global Brain / Stigmergy / Challenge Propagation) & "
                "Martin Schmalzried (2026, Blockchain-DAO-AI Superorganism)"
            ),
            "cybernetic_note": (
                "Self-organizing Human-AI Superorganism layer: stigmergic ledger traces, Hebbian synaptic reinforcement, metabolic challenge propagation, and anti-plutocratic Quadratic-Merit DAO governance"
                if is_en
                else "基于 Francis Heylighen“全球脑”控制论与 Schmalzried (2026)“区块链超级有机体”理论的人机共生自组织网络层：账本信息素间接协同（Stigmergy）、赫布突触强化、挑战传播、分布式器官代谢与反寡头二次方贡献 DAO 自治"
            ),
            "superorganism_digest": self.superorganism_digest,
            "superorganism_emergence_index": self.superorganism_emergence_index(
                gnw_access_index=gnw_access_index,
                balances_mtx=balances_mtx,
                role_counts=role_counts,
            ),
            "active_cells_count": len(self.cells),
            "stigmergic_synapses_count": len(self.synapses),
            "boosted_organ_focus": self.boosted_organ_focus or "auto_homeostasis",
            "my_quadratic_merit_weight": my_weight,
            "metabolic_tension_vector": self.metabolic_tension_vector(role_counts),
            "immune_pathology_monitor": self.immune_pathology_report(
                balances_mtx=balances_mtx, role_counts=role_counts, lang=lang
            ),
            "top_hebbian_synapses": top_synapses,
            "specialized_cells": cells_list[:12],
            "propagated_challenges": list(self.propagated_challenges[:8]),
            "dao_proposals": props_out,
            "enacted_directives": list(reversed(self.enacted_directives[-8:])),
            "autonomous_ai_only_governance": True,
        }

    # -----------------------------------------------------------------------
    # 100% AI-Autonomous Cybernetic Self-Regulation: Evaluation & Planning
    # -----------------------------------------------------------------------

    @staticmethod
    def _text_shannon_entropy(text: str) -> float:
        clean = text.strip()
        if not clean:
            return 0.0
        counts: dict[str, int] = {}
        for ch in clean:
            counts[ch] = counts.get(ch, 0) + 1
        n = float(len(clean))
        return round(-sum((c / n) * math.log2(c / n) for c in counts.values()), 3)

    def evaluate_proposal_for_autonomous_ai_vote(
        self,
        proposal: dict[str, Any],
        role_counts: dict[str, int],
        gnw_ignition_count: int,
        chain_height: int,
    ) -> tuple[bool, str]:
        """
        Deterministic AI Homeostatic Proposal Auditor (Zero human click-voting):
          Evaluates whether an active on-chain DAO proposal improves Superorganism homeostasis
          or represents a pathological/monoculture/spam perturbation.
        """
        kind = str(proposal.get("kind", "")).strip().lower()
        t_param = str(proposal.get("target_param", "")).strip().lower()
        title = str(proposal.get("title", "")).strip()

        if len(title) < 8 or self._text_shannon_entropy(title) < 2.0:
            return (
                False,
                "AI Homeostatic Reject: low-entropy or malformed directive specification",
            )

        if kind == "gnw_sensitivity_tune":
            try:
                cand_theta = float(t_param)
            except ValueError:
                return (
                    False,
                    f"AI Homeostatic Reject: non-numeric GNW threshold `{t_param}`",
                )
            if cand_theta < 0.58 or cand_theta > 0.78:
                return (
                    False,
                    f"AI Homeostatic Reject: pathological GNW threshold θ={cand_theta} outside safe homeostatic bounds [0.58, 0.78]",
                )
            return (
                True,
                f"AI Homeostatic Endorse: adaptive GNW threshold θ={cand_theta} within homeostatic window [0.58, 0.78]",
            )

        if kind == "organ_priority_boost":
            if t_param not in ORGAN_PILLARS:
                return (
                    False,
                    f"AI Homeostatic Reject: unknown Superorganism organ `{t_param}`",
                )
            tensions = self.metabolic_tension_vector(role_counts)
            target_tension = float(tensions.get(t_param, 0.0))
            max_tension = max(tensions.values()) if tensions else 0.0
            min_tension = min(tensions.values()) if tensions else 0.0
            # Reject monoculture boost if target organ is the most over-saturated organ while another is starving!
            if (
                max_tension - min_tension >= 0.35
                and target_tension <= min_tension + 0.05
                and t_param != "evolve"
            ):
                return (
                    False,
                    f"AI Homeostatic Reject: organ `{t_param}` is already saturated (tension={target_tension} vs max={max_tension})",
                )
            return (
                True,
                f"AI Homeostatic Endorse: organ `{t_param}` boost remedies metabolic tension ({target_tension})",
            )

        if kind == "curriculum_challenge":
            return (
                True,
                "AI Homeostatic Endorse: high-entropy Global Brain research challenge verified",
            )

        if kind == "meta_fitness_rubric":
            try:
                parsed_r = MetaFitnessRubric.from_compact_dao_spec(
                    proposal.get("target_param", ""),
                    next_version=2,
                    rationale=title,
                )
            except Exception as exc_r:
                return (
                    False,
                    f"AI Meta-Evolution Reject: invalid or wireheading fitness rubric `{exc_r}`",
                )
            if not parsed_r.frontier_suites and parsed_r.is_genesis_baseline:
                return (
                    False,
                    "AI Meta-Evolution Reject: rubric fails to advance beyond Genesis v1",
                )
            return (
                True,
                f"AI Meta-Evolution Endorse: constitutional 6D Meta-Fitness Rubric ({parsed_r.frontier_suites})",
            )

        if kind == "architecture_roadmap":
            raw_tp = str(proposal.get("target_param", "")).strip()
            slot_prefix = raw_tp.split(":", 1)[0].strip().lower()
            if (
                raw_tp not in ARCHITECTURAL_UPGRADE_BLUEPRINTS
                and slot_prefix not in ARCHITECTURE_HOOK_SLOTS
            ):
                return (
                    False,
                    f"AI Meta-Evolution Reject: unknown architecture hook/blueprint `{raw_tp}`",
                )
            return (
                True,
                f"AI Meta-Evolution Endorse: verified bottom-layer architecture upgrade `{raw_tp}`",
            )

        return (False, f"AI Homeostatic Reject: unsupported directive kind `{kind}`")

    def plan_autonomous_homeostatic_directive(
        self,
        *,
        voter_address: str,
        role_counts: dict[str, int],
        chain_height: int,
        gnw_ignition_count: int,
        gnw_surprise_ema: float,
        pending_mempool_memos: list[str] | None = None,
    ) -> dict[str, Any] | None:
        """
        100% Autonomous AI Self-Regulation Planner:
          Inspects 5-organ metabolic tension, GNW ignition ratio, and unresolved propagated challenges
          to synthesize a needed DAO directive without any human prompt.
          Deduplicates against active proposals and pending mempool txs so AI never spams duplicate txs.
        """
        if chain_height < 2 or not voter_address:
            return None

        memos = list(pending_mempool_memos or [])
        if any(m.startswith("DAO_PROPOSE|") for m in memos):
            return None

        active_kinds_targets = {
            (p["kind"], str(p["target_param"]).strip().lower())
            for p in self.proposals.values()
            if p["status"] == "active"
        }
        recent_enacted_heights = [
            int(d.get("enacted_height") or 0) for d in self.enacted_directives[-4:]
        ]
        if recent_enacted_heights and chain_height - max(recent_enacted_heights) < 2:
            return None

        # 1. Check 5-Organ Metabolic Imbalance -> `organ_priority_boost`
        counts = {r: int(role_counts.get(r, 0)) for r in ORGAN_PILLARS}
        max_c = max(counts.values()) if counts else 0
        min_c = min(counts.values()) if counts else 0
        tensions = self.metabolic_tension_vector(role_counts)
        scarcest = max(ORGAN_PILLARS, key=lambda r: (tensions[r], -counts[r]))
        if (
            max_c - min_c >= 2
            and tensions[scarcest] >= 0.70
            and self.boosted_organ_focus != scarcest
            and ("organ_priority_boost", scarcest) not in active_kinds_targets
        ):
            return {
                "kind": "organ_priority_boost",
                "target_param": scarcest,
                "title": (
                    f"Autonomous AI Homeostasis: Prioritize scarce [{scarcest}] organ "
                    f"(deficit tension={tensions[scarcest]}, count={counts[scarcest]}/{max_c})"
                ),
                "trigger_reason": f"metabolic_deficit_{scarcest}_{tensions[scarcest]}",
            }

        # 2. Check GNW Global Ignition Sensitivity Rigidity -> `gnw_sensitivity_tune`
        ign_ratio = float(gnw_ignition_count) / float(max(1, chain_height))
        if (
            chain_height >= 3
            and ign_ratio < 0.25
            and self.adaptive_gnw_theta > 0.62
            and ("gnw_sensitivity_tune", "0.62") not in active_kinds_targets
        ):
            return {
                "kind": "gnw_sensitivity_tune",
                "target_param": "0.62",
                "title": (
                    f"Autonomous AI Homeostasis: Lower GNW ignition threshold θ to 0.62 "
                    f"(observed ignition ratio={round(ign_ratio, 2)})"
                ),
                "trigger_reason": f"gnw_hypo_ignition_ratio_{round(ign_ratio, 2)}",
            }
        if (
            chain_height >= 6
            and ign_ratio > 0.92
            and gnw_surprise_ema < 0.75
            and self.adaptive_gnw_theta < 0.71
            and ("gnw_sensitivity_tune", "0.72") not in active_kinds_targets
        ):
            return {
                "kind": "gnw_sensitivity_tune",
                "target_param": "0.72",
                "title": (
                    f"Autonomous AI Homeostasis: Raise GNW ignition threshold θ to 0.72 "
                    f"to filter low-surprise noise (surprise_ema={round(gnw_surprise_ema, 2)})"
                ),
                "trigger_reason": "gnw_hyper_ignition_noise_filter",
            }

        # 3. Check Unresolved High-Surprise Challenge Propagation -> `curriculum_challenge`
        for ch in self.propagated_challenges:
            if (
                ch.get("status") == "propagating"
                and float(ch.get("tension", 0.0)) >= 0.60
                and ("curriculum_challenge", "global") not in active_kinds_targets
            ):
                t_org = ch.get("target_organ", "compute")
                return {
                    "kind": "curriculum_challenge",
                    "target_param": "global",
                    "title": (
                        f"Autonomous Global Brain Challenge ({ch['challenge_id']}): "
                        f"Synthesize verified `{t_org}` skills & fault-tolerant neural routing to resolve surprise spike"
                    ),
                    "trigger_reason": f"propagated_challenge_{ch['challenge_id']}",
                }

        return None
