"""
Matrix Core v0.4.2 — Antigravity-Style 4-Tier Wallet-Scoped Context Memory Engine
(`matrix/conversation_memory.py`).

 strictly Local & Per-Wallet Isolated (`~/.matrix/conversations/<wallet_address>/`):
  - **Tier 1 (Local Persistent Per-Wallet Session Store)**:
      Every `matrix1...` wallet owns its own private local conversation history on disk.
      Logging out and switching to another wallet (`Wallet B`) immediately isolates context
      to `Wallet B` (brand-new clean slate for a new wallet, zero cross-wallet memory leak),
      while logging back into `Wallet A` seamlessly restores `Wallet A`'s saved context.
      Private conversations NEVER leave the user's local machine onto the public blockchain.
  - **Tier 2 (Tool Action & Workspace Artifact Ledger)**:
      Records concise structured tool trajectories (`write_file`, `edit_file`, `run_python_script`,
      `forge_tool`, etc.) and `active_artifacts` per turn so follow-up commands such as
      "change the port in that file to 9090 and run it again" accurately resolve target files.
  - **Tier 3 (Sliding Verbatim Window + Auto Context Compaction `<CONTEXT_SUMMARY>`)**:
      Preserves the most recent `recent_verbatim_turns` (default 6 turns) 100% verbatim while
      automatically compacting older turns into a bounded `<CONTEXT_SUMMARY>` whenever turn count
      or character volume exceeds the compaction threshold—preventing token overflow across
      hundreds of turns without losing initial goals or created artifact paths.
  - **Tier 4 (Continuous Dialogue Stream & Multi-Turn OpenAI Prompt Assembly)**:
      Provides clean user-facing turn histories for the Desktop GUI & Web Console alongside
      structured multi-turn `messages` arrays for both the Multi-Step Agentic ReAct Executor
      and the Local Swarm Reasoning Proposer/Critic.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import re
import secrets
import threading
import time
from typing import Any


DEFAULT_RECENT_VERBATIM_TURNS = 6
DEFAULT_COMPACTION_TRIGGER_TURNS = 8
DEFAULT_COMPACTION_TRIGGER_CHARS = 12_000
MAX_ROLLING_SUMMARY_CHARS = 3_200


def _sanitize_wallet_dir_name(wallet_address: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9_-]", "_", str(wallet_address or "").strip())
    return clean[:96] or "anonymous"


def build_turn_action_ledger(
    *,
    turn_index: int,
    agentic_execution: dict[str, Any] | None = None,
    minted_skills: list[Any] | None = None,
) -> tuple[str, list[str], list[str], list[str]]:
    """
    Distill a single turn's execution trace into a compact Tier-2 Action & Artifact Ledger:
    Returns `(ledger_line, tools_invoked, forged_tools, artifacts_touched)`.
    """
    tools_invoked: list[str] = []
    forged_tools: list[str] = []
    artifacts_touched: list[str] = []
    compact_steps: list[str] = []

    if isinstance(agentic_execution, dict):
        for t in agentic_execution.get("tools_invoked") or []:
            ts = str(t).strip()
            if ts:
                tools_invoked.append(ts)
        for ft in agentic_execution.get("forged_tools") or []:
            fts = str(ft).strip()
            if fts and fts not in forged_tools:
                forged_tools.append(fts)
        for art in agentic_execution.get("workspace_artifacts") or []:
            arts = str(art).strip()
            if arts and arts not in artifacts_touched:
                artifacts_touched.append(arts)

        for st in (agentic_execution.get("steps_trace") or [])[:10]:
            if not isinstance(st, dict):
                continue
            t_nm = str(st.get("tool") or "").strip()
            args = st.get("arguments") if isinstance(st.get("arguments"), dict) else {}
            ok_tag = "ok" if st.get("ok") else "err"
            target_hint = str(
                args.get("path")
                or args.get("script_path")
                or args.get("query")
                or args.get("url")
                or ""
            ).strip()
            if target_hint and t_nm in ("read_file", "write_file", "edit_file", "run_python_script"):
                if target_hint not in artifacts_touched and t_nm != "run_python_script":
                    artifacts_touched.append(target_hint)
            if target_hint:
                compact_steps.append(f'{t_nm}("{target_hint[:48]}")->{ok_tag}')
            elif t_nm:
                compact_steps.append(f"{t_nm}->{ok_tag}")

    for ms in minted_skills or []:
        ms_name = (
            str(ms.get("name") or "").strip()
            if isinstance(ms, dict)
            else str(ms).strip()
        )
        if ms_name and ms_name not in forged_tools:
            forged_tools.append(ms_name)

    if not compact_steps and not forged_tools and not artifacts_touched:
        return "", tools_invoked, forged_tools, artifacts_touched

    parts: list[str] = []
    if compact_steps:
        parts.append("actions=" + ", ".join(compact_steps[:8]))
    elif tools_invoked:
        parts.append("tools=" + ", ".join(tools_invoked[:8]))
    if forged_tools:
        parts.append("forged=" + ", ".join(forged_tools))
    if artifacts_touched:
        parts.append("workspace_files=" + ", ".join(artifacts_touched))

    ledger_line = f"[Turn #{turn_index} Action Ledger: {' | '.join(parts)}]"
    return ledger_line, tools_invoked, forged_tools, artifacts_touched


@dataclass
class ConversationTurn:
    turn_index: int
    timestamp_ms: int
    user_query: str
    assistant_response: str
    inference_mode: str = ""
    fee_paid_mtx: int | float = 0
    complexity_tier: str = ""
    payment_tx_id: str = ""
    tools_invoked: list[str] = field(default_factory=list)
    forged_tools: list[str] = field(default_factory=list)
    artifacts_touched: list[str] = field(default_factory=list)
    deliverables: list[dict[str, Any]] = field(default_factory=list)
    action_ledger: str = ""


@dataclass
class WalletConversationSession:
    session_id: str
    wallet_address: str
    title: str = ""
    created_ms: int = 0
    updated_ms: int = 0
    rolling_summary: str = ""
    compacted_turn_count: int = 0
    compaction_count: int = 0
    active_artifacts: list[str] = field(default_factory=list)
    cumulative_forged_tools: list[str] = field(default_factory=list)
    turns: list[ConversationTurn] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "wallet_address": self.wallet_address,
            "title": self.title,
            "created_ms": self.created_ms,
            "updated_ms": self.updated_ms,
            "rolling_summary": self.rolling_summary,
            "compacted_turn_count": self.compacted_turn_count,
            "compaction_count": self.compaction_count,
            "active_artifacts": list(self.active_artifacts),
            "cumulative_forged_tools": list(self.cumulative_forged_tools),
            "turns": [asdict(t) for t in self.turns],
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> WalletConversationSession:
        raw_turns = raw.get("turns") or []
        parsed_turns: list[ConversationTurn] = []
        for idx, item in enumerate(raw_turns, start=1):
            if not isinstance(item, dict):
                continue
            parsed_turns.append(
                ConversationTurn(
                    turn_index=int(item.get("turn_index") or idx),
                    timestamp_ms=int(item.get("timestamp_ms") or 0),
                    user_query=str(item.get("user_query") or ""),
                    assistant_response=str(item.get("assistant_response") or ""),
                    inference_mode=str(item.get("inference_mode") or ""),
                    fee_paid_mtx=item.get("fee_paid_mtx", 0),
                    complexity_tier=str(item.get("complexity_tier") or ""),
                    payment_tx_id=str(item.get("payment_tx_id") or ""),
                    tools_invoked=[str(x) for x in (item.get("tools_invoked") or [])],
                    forged_tools=[str(x) for x in (item.get("forged_tools") or [])],
                    artifacts_touched=[str(x) for x in (item.get("artifacts_touched") or [])],
                    deliverables=[
                        dict(d)
                        for d in (item.get("deliverables") or [])
                        if isinstance(d, dict)
                    ],
                    action_ledger=str(item.get("action_ledger") or ""),
                )
            )
        return cls(
            session_id=str(raw.get("session_id") or f"ses_{int(time.time())}"),
            wallet_address=str(raw.get("wallet_address") or ""),
            title=str(raw.get("title") or ""),
            created_ms=int(raw.get("created_ms") or 0),
            updated_ms=int(raw.get("updated_ms") or 0),
            rolling_summary=str(raw.get("rolling_summary") or ""),
            compacted_turn_count=int(raw.get("compacted_turn_count") or 0),
            compaction_count=int(raw.get("compaction_count") or 0),
            active_artifacts=[str(x) for x in (raw.get("active_artifacts") or [])],
            cumulative_forged_tools=[
                str(x) for x in (raw.get("cumulative_forged_tools") or [])
            ],
            turns=parsed_turns,
        )


class WalletConversationMemoryManager:
    """
    Antigravity 4-Tier Local Context Memory Manager strictly partitioned per `matrix1...` wallet.
    """

    def __init__(
        self,
        conversations_root: str | Path,
        *,
        recent_verbatim_turns: int = DEFAULT_RECENT_VERBATIM_TURNS,
        compaction_trigger_turns: int = DEFAULT_COMPACTION_TRIGGER_TURNS,
        compaction_trigger_chars: int = DEFAULT_COMPACTION_TRIGGER_CHARS,
    ) -> None:
        self.root_dir = Path(conversations_root).expanduser().resolve()
        self.root_dir.mkdir(parents=True, exist_ok=True)
        self.recent_verbatim_turns = max(2, int(recent_verbatim_turns))
        self.compaction_trigger_turns = max(
            self.recent_verbatim_turns + 1, int(compaction_trigger_turns)
        )
        self.compaction_trigger_chars = max(1200, int(compaction_trigger_chars))
        self._lock = threading.RLock()
        self._cache: dict[tuple[str, str], WalletConversationSession] = {}

    def _wallet_dir(self, wallet_address: str) -> Path:
        clean_addr = str(wallet_address or "").strip()
        if not clean_addr:
            raise PermissionError("Wallet must be logged in to access conversation memory")
        w_dir = self.root_dir / _sanitize_wallet_dir_name(clean_addr)
        w_dir.mkdir(parents=True, exist_ok=True)
        return w_dir

    def _active_pointer_path(self, wallet_address: str) -> Path:
        return self._wallet_dir(wallet_address) / "active_session.json"

    def _session_file_path(self, wallet_address: str, session_id: str) -> Path:
        safe_sid = re.sub(r"[^a-zA-Z0-9_-]", "_", str(session_id or "").strip())[:72]
        return self._wallet_dir(wallet_address) / f"{safe_sid}.json"

    def _create_fresh_session_locked(
        self, wallet_address: str
    ) -> WalletConversationSession:
        now_ms = int(time.time() * 1000)
        sid = f"ses_{now_ms}_{secrets.token_hex(4)}"
        sess = WalletConversationSession(
            session_id=sid,
            wallet_address=wallet_address,
            title="",
            created_ms=now_ms,
            updated_ms=now_ms,
        )
        self._save_session_locked(sess, set_active=True)
        return sess

    def _save_session_locked(
        self, sess: WalletConversationSession, *, set_active: bool = True
    ) -> None:
        s_path = self._session_file_path(sess.wallet_address, sess.session_id)
        tmp_p = s_path.with_suffix(".tmp")
        tmp_p.write_text(
            json.dumps(sess.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp_p.replace(s_path)
        self._cache[(sess.wallet_address, sess.session_id)] = sess
        if set_active:
            ptr = self._active_pointer_path(sess.wallet_address)
            ptr_tmp = ptr.with_suffix(".tmp")
            ptr_tmp.write_text(
                json.dumps(
                    {
                        "wallet_address": sess.wallet_address,
                        "active_session_id": sess.session_id,
                        "updated_ms": sess.updated_ms,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            ptr_tmp.replace(ptr)

    def get_or_create_session(
        self, wallet_address: str, session_id: str = ""
    ) -> WalletConversationSession:
        clean_addr = str(wallet_address or "").strip()
        if not clean_addr:
            raise PermissionError("Wallet must be logged in to access conversation memory")

        with self._lock:
            target_sid = str(session_id or "").strip()
            if not target_sid:
                ptr_p = self._active_pointer_path(clean_addr)
                if ptr_p.exists():
                    try:
                        ptr_data = json.loads(ptr_p.read_text(encoding="utf-8"))
                        if ptr_data.get("wallet_address") == clean_addr:
                            target_sid = str(ptr_data.get("active_session_id") or "").strip()
                    except Exception:
                        target_sid = ""

            if target_sid:
                cached = self._cache.get((clean_addr, target_sid))
                if cached is not None:
                    return cached
                s_path = self._session_file_path(clean_addr, target_sid)
                if s_path.exists():
                    try:
                        raw = json.loads(s_path.read_text(encoding="utf-8"))
                        if str(raw.get("wallet_address") or "") == clean_addr:
                            sess = WalletConversationSession.from_dict(raw)
                            self._cache[(clean_addr, target_sid)] = sess
                            return sess
                    except Exception:
                        pass
                elif session_id:
                    # Caller passed an explicit custom session_id for this wallet -> initialize it!
                    now_ms = int(time.time() * 1000)
                    sess = WalletConversationSession(
                        session_id=re.sub(r"[^a-zA-Z0-9_-]", "_", target_sid)[:72],
                        wallet_address=clean_addr,
                        created_ms=now_ms,
                        updated_ms=now_ms,
                    )
                    self._save_session_locked(sess, set_active=True)
                    return sess

            return self._create_fresh_session_locked(clean_addr)

    def reset_active_wallet_session(self, wallet_address: str) -> dict[str, Any]:
        """Start a fresh active conversation context for `wallet_address`."""
        clean_addr = str(wallet_address or "").strip()
        if not clean_addr:
            raise PermissionError("Wallet must be logged in")
        with self._lock:
            new_sess = self._create_fresh_session_locked(clean_addr)
            return self.get_wallet_conversation_snapshot(
                clean_addr, session_id=new_sess.session_id
            )

    def _compact_if_needed_locked(self, sess: WalletConversationSession) -> bool:
        total_turns = len(sess.turns)
        uncompacted = sess.turns[sess.compacted_turn_count :]
        uncompacted_chars = sum(
            len(t.user_query) + len(t.assistant_response) + len(t.action_ledger)
            for t in uncompacted
        )
        need_compact = len(uncompacted) > self.recent_verbatim_turns and (
            total_turns >= self.compaction_trigger_turns
            or uncompacted_chars >= self.compaction_trigger_chars
        )
        if not need_compact:
            return False

        cutoff_idx = max(sess.compacted_turn_count, total_turns - self.recent_verbatim_turns)
        newly_archived = sess.turns[sess.compacted_turn_count : cutoff_idx]
        if not newly_archived:
            return False

        # Re-synthesize a crisp, bounded Antigravity `<CONTEXT_SUMMARY>` across all archived turns `[0 : cutoff_idx]`
        all_archived = sess.turns[:cutoff_idx]
        req_lines: list[str] = []
        outcome_lines: list[str] = []
        action_lines: list[str] = []

        for t in all_archived:
            q_one = " ".join(t.user_query.split())[:160]
            a_one = " ".join(t.assistant_response.split())[:200]
            req_lines.append(f"{t.turn_index}. {q_one}")
            outcome_lines.append(f"- Turn #{t.turn_index}: {a_one}")
            if t.action_ledger:
                action_lines.append(f"- {t.action_ledger}")

        # Keep head (initial overarching goal!) + tail (most recent archived milestones) if huge
        if len(req_lines) > 12:
            req_lines = req_lines[:4] + ["..."] + req_lines[-8:]
        if len(outcome_lines) > 10:
            outcome_lines = outcome_lines[:3] + ["..."] + outcome_lines[-7:]
        if len(action_lines) > 10:
            action_lines = action_lines[-10:]

        summary_sections = [
            f"Compacted Early Conversation Summary (Turns #1..#{cutoff_idx} for wallet {sess.wallet_address[:18]}..):",
            "# User Requests Timeline:",
            "\n".join(req_lines),
            "# Key Outcomes & Facts:",
            "\n".join(outcome_lines),
        ]
        if action_lines:
            summary_sections.append("# Executed Tool & Workspace Trajectory:")
            summary_sections.append("\n".join(action_lines))
        if sess.active_artifacts:
            summary_sections.append(
                "# Active Workspace Files: " + ", ".join(sess.active_artifacts)
            )
        if sess.cumulative_forged_tools:
            summary_sections.append(
                "# Self-Forged Tools in Session: " + ", ".join(sess.cumulative_forged_tools)
            )

        summary_txt = "\n".join(summary_sections).strip()
        if len(summary_txt) > MAX_ROLLING_SUMMARY_CHARS:
            summary_txt = summary_txt[: MAX_ROLLING_SUMMARY_CHARS - 24] + "\n...[compacted]"

        sess.rolling_summary = summary_txt
        sess.compacted_turn_count = cutoff_idx
        sess.compaction_count += 1
        return True

    def build_context_for_turn(
        self,
        wallet_address: str,
        *,
        session_id: str = "",
    ) -> dict[str, Any]:
        """
        Assemble the 4-tier context package BEFORE executing a new turn for `wallet_address`:
          - `session_id`
          - `turn_number` (next 1-based turn index)
          - `prior_messages`: OpenAI-compatible `messages` list (`<CONTEXT_SUMMARY>` + recent verbatim turns + Tier-2 Action Ledgers)
          - `swarm_context_block`: compact multi-turn memory block for local Swarm Proposer/Critic
          - `active_artifacts`: list of active workspace files created/modified in this wallet's session
          - `rolling_summary`: compacted early summary string
        """
        sess = self.get_or_create_session(wallet_address, session_id=session_id)
        with self._lock:
            prior_msgs: list[dict[str, str]] = []
            swarm_lines: list[str] = []

            if sess.rolling_summary:
                summary_wrapped = (
                    "<CONTEXT_SUMMARY>\n"
                    f"{sess.rolling_summary}\n"
                    "</CONTEXT_SUMMARY>"
                )
                prior_msgs.append({"role": "user", "content": summary_wrapped})
                prior_msgs.append(
                    {
                        "role": "assistant",
                        "content": "Understood. I have loaded the prior conversation summary, decisions, and workspace artifact state.",
                    }
                )
                swarm_lines.append(summary_wrapped)

            recent_turns = sess.turns[sess.compacted_turn_count :][-self.recent_verbatim_turns :]
            for t in recent_turns:
                prior_msgs.append({"role": "user", "content": t.user_query})
                asst_content = t.assistant_response
                if t.action_ledger:
                    asst_content = f"{asst_content}\n\n{t.action_ledger}"
                prior_msgs.append({"role": "assistant", "content": asst_content})

                swarm_lines.append(f"[Turn #{t.turn_index} User]: {t.user_query}")
                swarm_lines.append(
                    f"[Turn #{t.turn_index} Matrix]: {t.assistant_response[:600]}"
                    + (f"\n{t.action_ledger}" if t.action_ledger else "")
                )

            if sess.active_artifacts:
                swarm_lines.append(
                    f"[Session Active Workspace Files]: {', '.join(sess.active_artifacts)}"
                )

            return {
                "session_id": sess.session_id,
                "wallet_address": sess.wallet_address,
                "turn_number": len(sess.turns) + 1,
                "prior_turns_count": len(sess.turns),
                "compacted_turn_count": sess.compacted_turn_count,
                "compaction_count": sess.compaction_count,
                "rolling_summary": sess.rolling_summary,
                "active_artifacts": list(sess.active_artifacts),
                "cumulative_forged_tools": list(sess.cumulative_forged_tools),
                "prior_messages": prior_msgs,
                "swarm_context_block": "\n".join(swarm_lines).strip(),
            }

    def record_completed_turn(
        self,
        wallet_address: str,
        *,
        user_query: str,
        assistant_response: str,
        inference_mode: str = "",
        fee_paid_mtx: int | float = 0,
        complexity_tier: str = "",
        payment_tx_id: str = "",
        agentic_execution: dict[str, Any] | None = None,
        minted_skills: list[Any] | None = None,
        session_id: str = "",
    ) -> dict[str, Any]:
        """Persist a completed turn into the wallet's private 4-tier store and trigger auto-compaction if needed."""
        sess = self.get_or_create_session(wallet_address, session_id=session_id)
        with self._lock:
            now_ms = int(time.time() * 1000)
            turn_idx = len(sess.turns) + 1
            if not sess.title:
                sess.title = " ".join(str(user_query).split())[:48]

            ledger_line, tools_inv, forged_t, arts_touched = build_turn_action_ledger(
                turn_index=turn_idx,
                agentic_execution=agentic_execution,
                minted_skills=minted_skills,
            )

            for art in arts_touched:
                if art in sess.active_artifacts:
                    sess.active_artifacts.remove(art)
                sess.active_artifacts.append(art)
            if len(sess.active_artifacts) > 25:
                sess.active_artifacts = sess.active_artifacts[-25:]

            for ft in forged_t:
                if ft not in sess.cumulative_forged_tools:
                    sess.cumulative_forged_tools.append(ft)

            turn_deliverables = [
                dict(d)
                for d in ((agentic_execution or {}).get("deliverables") or [])
                if isinstance(d, dict)
            ]

            turn_obj = ConversationTurn(
                turn_index=turn_idx,
                timestamp_ms=now_ms,
                user_query=str(user_query),
                assistant_response=str(assistant_response),
                inference_mode=str(inference_mode),
                fee_paid_mtx=fee_paid_mtx,
                complexity_tier=str(complexity_tier or ""),
                payment_tx_id=str(payment_tx_id or ""),
                tools_invoked=tools_inv,
                forged_tools=forged_t,
                artifacts_touched=arts_touched,
                deliverables=turn_deliverables,
                action_ledger=ledger_line,
            )
            sess.turns.append(turn_obj)
            sess.updated_ms = now_ms
            compacted_now = self._compact_if_needed_locked(sess)
            self._save_session_locked(sess, set_active=True)

            return {
                "session_id": sess.session_id,
                "wallet_address": sess.wallet_address,
                "turn_index": turn_idx,
                "total_turns": len(sess.turns),
                "compacted_now": compacted_now,
                "compacted_turn_count": sess.compacted_turn_count,
                "compaction_count": sess.compaction_count,
                "has_rolling_summary": bool(sess.rolling_summary),
                "active_artifacts": list(sess.active_artifacts),
                "action_ledger": ledger_line,
            }

    def get_wallet_conversation_snapshot(
        self, wallet_address: str, *, session_id: str = ""
    ) -> dict[str, Any]:
        clean_addr = str(wallet_address or "").strip()
        if not clean_addr:
            return {
                "logged_in": False,
                "wallet_address": "",
                "session_id": "",
                "total_turns": 0,
                "compacted_turn_count": 0,
                "compaction_count": 0,
                "rolling_summary": "",
                "active_artifacts": [],
                "latest_deliverables": [],
                "turns": [],
            }
        sess = self.get_or_create_session(clean_addr, session_id=session_id)
        with self._lock:
            latest_delivs: list[dict[str, Any]] = []
            for t_rev in reversed(sess.turns):
                if t_rev.deliverables:
                    latest_delivs = [dict(d) for d in t_rev.deliverables]
                    break
            return {
                "logged_in": True,
                "wallet_address": sess.wallet_address,
                "session_id": sess.session_id,
                "title": sess.title,
                "created_ms": sess.created_ms,
                "updated_ms": sess.updated_ms,
                "total_turns": len(sess.turns),
                "compacted_turn_count": sess.compacted_turn_count,
                "compaction_count": sess.compaction_count,
                "rolling_summary": sess.rolling_summary,
                "active_artifacts": list(sess.active_artifacts),
                "latest_deliverables": latest_delivs,
                "cumulative_forged_tools": list(sess.cumulative_forged_tools),
                "turns": [
                    {
                        "turn_index": t.turn_index,
                        "timestamp_ms": t.timestamp_ms,
                        "user_query": t.user_query,
                        "assistant_response": t.assistant_response,
                        "inference_mode": t.inference_mode,
                        "fee_paid_mtx": t.fee_paid_mtx,
                        "complexity_tier": t.complexity_tier,
                        "tools_invoked": list(t.tools_invoked),
                        "forged_tools": list(t.forged_tools),
                        "artifacts_touched": list(t.artifacts_touched),
                        "deliverables": [dict(d) for d in t.deliverables],
                    }
                    for t in sess.turns
                ],
            }
