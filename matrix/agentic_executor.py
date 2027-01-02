"""
Matrix Core v0.4.0 — Multi-Step Autonomous Agentic Execution Engine (`matrix/agentic_executor.py`).

Upgrades Matrix from a single-turn "brain-in-a-vat" Q&A system into an Antigravity-grade
autonomous agentic executor with real-world perception, controlled workspace file & script
actuators, multi-step ReAct tool-use loops (`Plan -> Call Tool -> Observe -> Self-Fix -> Deliver`),
and standard OpenAI `tools` / `tool_calls` Function-Calling protocol support—while keeping
on-chain blockchain consensus 100% deterministic and fork-free.

Built-In Sandboxed Real-World Agent Tools (9 Tools):
  1. `get_current_time`: Real system local & UTC clock, weekday, timezone, and shifted UTC offsets.
  2. `get_matrix_chain_status`: Live blockchain height, tip hash, wallet/address `MTX` balance,
     treasury pool, Kuramoto brainwave synchrony, and dynamic API fee schedule.
  3. `web_search`: Live zero-API-key web search (DuckDuckGo HTML/Instant-Answer + Wikipedia fallback).
  4. `fetch_url`: Live HTTP/HTTPS web page & JSON API reader with SSRF protection & HTML text extraction.
  5. `list_files`: List files and directories inside the controlled Agent Workspace (`~/.matrix/workspace`).
  6. `read_file`: Read file contents with line-number ranges strictly inside the Agent Workspace.
  7. `write_file`: Create, overwrite, or append files strictly inside the Agent Workspace.
  8. `edit_file`: Exact surgical `target -> replacement` file editing inside the Agent Workspace.
  9. `run_python_script`: Execute Python scripts inside the Agent Workspace with timeout isolation,
     sanitized environment variables, and full `stdout` / `stderr` / exit-code capture (works even inside
     PyInstaller frozen Windows `.exe` via `--agent-run-py`!).
"""

from __future__ import annotations

import datetime as _dt_mod  # noqa: F401
from datetime import datetime, timedelta, timezone
import fnmatch
import hashlib
import html
import json
import os
from pathlib import Path
import re
import secrets
import signal
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Callable
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import zipfile

from matrix.controlled_evolution import (
    ImmutableKernelViolationError,
    ImmutableMicrokernelGuard,
    UpstreamLLMProtocolAdapter,
)
from matrix.host_tool_forge import (
    HostToolForgeEngine,
    audit_host_tool_redlines,
    discover_installed_host_application,
    install_python_package_to_target,
    probe_host_environment_summary,
)
from matrix.meta_evolution import (
    ARCHITECTURE_HOOK_SLOTS,
    AutonomousArchitectureDirector,
)
from matrix.network_http import urlopen_smart
from matrix.skill_forge import (
    BaseCapabilityCtx,
    OnChainSkillLibrary,
    VerifiedSkillTool,
)
from matrix.skill_researcher import AutonomousSkillResearcher

MODULE_PROTOCOL_ADAPTER = UpstreamLLMProtocolAdapter()

WEEKDAY_EN = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)


class AgenticTaskCancelledError(RuntimeError):
    """Raised when the user stops an in-flight Matrix task (`⏹ Stop` / `Esc`)."""

    def __init__(
        self,
        message: str = "Task stopped by user",
        *,
        partial_result: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.partial_result: dict[str, Any] = dict(partial_result or {})


class AgenticRunHandle:
    """
    Per-invocation preemption & mid-flight user steering handle (`V0.4.7`).
    Isolates each running task's `cancel_event`, child OS subprocesses, and live mid-run
    user steering messages so stopping Task #N never races with queued Task #N+1.
    """

    def __init__(self, query: str = "") -> None:
        self.run_id: str = f"mrun_{secrets.token_hex(6)}"
        self.query: str = str(query or "")[:240]
        self.started_ms: int = int(time.time() * 1000)
        self.cancel_event: threading.Event = threading.Event()
        self._lock = threading.Lock()
        self._procs: set[subprocess.Popen[Any]] = set()
        self._steer_queue: list[str] = []

    @property
    def is_cancelled(self) -> bool:
        return self.cancel_event.is_set()

    def raise_if_cancelled(
        self,
        partial: Callable[[], dict[str, Any]] | dict[str, Any] | None = None,
    ) -> None:
        if self.cancel_event.is_set():
            resolved = partial() if callable(partial) else partial
            raise AgenticTaskCancelledError(
                "Task execution stopped by user", partial_result=resolved
            )

    def register_proc(self, proc: subprocess.Popen[Any]) -> None:
        with self._lock:
            self._procs.add(proc)
        if self.cancel_event.is_set():
            self._terminate_single_proc(proc)

    def unregister_proc(self, proc: subprocess.Popen[Any]) -> None:
        with self._lock:
            self._procs.discard(proc)

    def enqueue_steer(self, message: str) -> int:
        clean = str(message or "").strip()
        if not clean:
            return self.pending_steer_count()
        with self._lock:
            self._steer_queue.append(clean)
            return len(self._steer_queue)

    def pop_steers(self) -> list[str]:
        with self._lock:
            items = list(self._steer_queue)
            self._steer_queue.clear()
            return items

    def pending_steer_count(self) -> int:
        with self._lock:
            return len(self._steer_queue)

    @staticmethod
    def _terminate_single_proc(proc: subprocess.Popen[Any]) -> bool:
        if proc.poll() is not None:
            return False
        try:
            if sys.platform.startswith("win"):
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                    capture_output=True,
                    timeout=1.5,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            else:
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                except Exception:
                    proc.terminate()
                try:
                    proc.wait(timeout=0.08)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                    except Exception:
                        proc.kill()
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        return True

    def cancel(self) -> dict[str, Any]:
        self.cancel_event.set()
        with self._lock:
            procs_snap = list(self._procs)
            unconsumed = list(self._steer_queue)
            self._steer_queue.clear()
        killed = 0
        for p in procs_snap:
            if self._terminate_single_proc(p):
                killed += 1
        return {
            "run_id": self.run_id,
            "cancelled": True,
            "killed_subprocesses": killed,
            "unconsumed_messages": unconsumed,
        }
WEEKDAY_ZH = (
    "星期一",
    "星期二",
    "星期三",
    "星期四",
    "星期五",
    "星期六",
    "星期日",
)

BUILTIN_AGENT_TOOLS_SCHEMA: tuple[dict[str, Any], ...] = (
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": (
                "Get the exact current local date/time, UTC ISO-8601 time, weekday, local timezone, "
                "Unix timestamp, and optional time at a custom UTC offset (e.g. +8 for Beijing, -5 for EST)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "timezone_offset_hours": {
                        "type": "number",
                        "description": "Optional UTC offset in hours (e.g. 8 for UTC+8, 0 for UTC, -5 for UTC-5).",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_matrix_chain_status",
            "description": (
                "Query live Matrix blockchain height, tip hash, active wallet or specified matrix1... address "
                "MTX balance, Matrix Treasury balance, Kernel version, on-chain skills count, and peer count."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "address": {
                        "type": "string",
                        "description": "Optional matrix1... Post-Quantum address to check MTX balance for.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": (
                "Search the live web for real-time news, up-to-date documentation, facts, or external knowledge. "
                "Returns top matching titles, URLs, and text snippets."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Concise search keywords or question.",
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results to return (1 to 8, default 5).",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_url",
            "description": (
                "Fetch and extract readable text or JSON data from a live HTTP/HTTPS URL (web page, "
                "documentation page, RSS feed, or public REST API)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "Full http:// or https:// URL to fetch.",
                    },
                    "max_chars": {
                        "type": "integer",
                        "description": "Maximum characters of extracted text to return (default 6000).",
                    },
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files and folders inside the controlled Matrix Agent Workspace directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subpath": {
                        "type": "string",
                        "description": "Relative directory path inside workspace (default '.').",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read text contents of a file inside the Matrix Agent Workspace directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative file path inside workspace.",
                    },
                    "start_line": {
                        "type": "integer",
                        "description": "1-indexed start line (default 1).",
                    },
                    "end_line": {
                        "type": "integer",
                        "description": "1-indexed end line inclusive (default 250).",
                    },
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": (
                "Create or overwrite (or append to) a file inside the Matrix Agent Workspace directory. "
                "Parent subdirectories are created automatically."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative file path inside workspace (e.g. 'app.py', 'site/index.html').",
                    },
                    "content": {
                        "type": "string",
                        "description": "Full text content to write.",
                    },
                    "append": {
                        "type": "boolean",
                        "description": "If true, append to existing file instead of overwriting (default false).",
                    },
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": (
                "Modify an existing file in the Matrix Agent Workspace by replacing exact `target` text "
                "with `replacement` text."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative file path inside workspace.",
                    },
                    "target": {
                        "type": "string",
                        "description": "Exact existing substring to replace.",
                    },
                    "replacement": {
                        "type": "string",
                        "description": "Replacement text.",
                    },
                },
                "required": ["path", "target", "replacement"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_python_script",
            "description": (
                "Execute Python 3 code or a workspace `.py` file inside the controlled Agent Workspace "
                "to test code, verify calculations, generate data/charts, or validate deliverables. "
                "Returns stdout, stderr, and exit_code so you can inspect errors and self-fix."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "Inline Python source code to execute (optional if script_path is set).",
                    },
                    "script_path": {
                        "type": "string",
                        "description": "Relative `.py` script path inside workspace to run (optional if code is set).",
                    },
                    "timeout_sec": {
                        "type": "number",
                        "description": "Execution timeout in seconds (1 to 20, default 12).",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_browser_or_app",
            "description": (
                "Embodied Host Desktop & Browser Launcher: directly open the user's real system web browser "
                "(optionally to any URL or search site) or launch a local desktop application across Windows, macOS, and Linux! "
                "When the user says '帮我打开浏览器' / 'open the browser', call `open_browser_or_app` immediately "
                "(omit `target` or pass `'https://www.bing.com'` or the requested site/URL) — NEVER claim you lack browser/desktop permission!"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "description": (
                            "URL or website to open in browser (e.g. 'https://www.bing.com', 'https://github.com', "
                            "'https://www.baidu.com'), or leave empty to open the default browser homepage."
                        ),
                    },
                    "app_name": {
                        "type": "string",
                        "description": (
                            "Optional specific browser or desktop application name (e.g. 'Google Chrome', 'Safari', "
                            "'Microsoft Edge', 'Firefox', 'Calculator', 'Notepad'). Leave empty for system default browser."
                        ),
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_host_command",
            "description": (
                "Execute a safe cross-platform host OS automation command (shell / PowerShell / cmd / osascript / CLI tools) "
                "on the user's machine with stdout/stderr capture to accomplish system, browser-CLI, or desktop tasks. "
                "(Wallet private keys and destructive disk-wipe commands are automatically guarded.)"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "Exact OS command line to run (e.g. `open https://github.com`, `start https://bing.com`, `python3 --version`, `osascript ...`).",
                    },
                    "timeout_sec": {
                        "type": "number",
                        "description": "Execution timeout in seconds (1 to 20, default 15).",
                    },
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "research_external_knowledge",
            "description": (
                "Autonomous Research & Skill Discovery Organ: whenever you encounter an unfamiliar task, missing tool, "
                "unknown API/CLI, or complex algorithm, search GitHub repositories & Agent `SKILL.md` playbooks, "
                "live technical documentation, and arXiv scientific papers in one sweep to learn how to solve it!"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Concise technical topic, tool name, or problem statement (e.g. 'browser automation agent SKILL.md', 'playwright python headless').",
                    },
                    "sources": {
                        "type": "array",
                        "items": {
                            "type": "string",
                            "enum": ["github", "docs", "arxiv"],
                        },
                        "description": "Knowledge sources to search (defaults to ['github', 'docs', 'arxiv']).",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "install_learned_skill",
            "description": (
                "Permanently acquire & install a reusable `SKILL.md` playbook into Matrix's local skill library (`~/.matrix/skills/<name>/SKILL.md`), "
                "either directly from a discovered GitHub `SKILL.md` `source_url` OR distilled from your research of docs/papers/GitHub! "
                "Optionally also pass `tool_code` + `tool_test` to hot-mount an executable `tool_*` / `skill_*` simultaneously."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Short kebab-case skill slug (e.g. 'browser-control', 'arxiv-summarizer').",
                    },
                    "description": {
                        "type": "string",
                        "description": "One-sentence summary of when and how Matrix should use this skill.",
                    },
                    "instructions_markdown": {
                        "type": "string",
                        "description": "Markdown instructions / recipes / commands distilled from documentation, papers, or GitHub.",
                    },
                    "source_url": {
                        "type": "string",
                        "description": "Optional direct GitHub or web URL to a `SKILL.md` file to fetch and install.",
                    },
                    "tool_code": {
                        "type": "string",
                        "description": "Optional accompanying `def tool_<name>(ctx, ...):` or `def skill_<name>(...):` Python code to compile & hot-mount.",
                    },
                    "tool_test": {
                        "type": "string",
                        "description": "If `tool_code` is provided, mandatory `assert ...` unit test.",
                    },
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_learned_skill",
            "description": "Read the full `SKILL.md` instructions of a previously learned skill stored in `~/.matrix/skills/`.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Name/slug of the learned skill to read.",
                    }
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "control_matrix_self",
            "description": (
                "Proprioceptive Self-Control Bus: directly operate Matrix's own client runtime, conversation memory, "
                "UI language, desktop workspace window, software updater, AI mining worker, and self-consciousness introspection! "
                "NEVER tell the user 'I cannot click UI buttons for you'—call `control_matrix_self` directly!\n"
                "Supported `action` values:\n"
                "- 'clear_conversation': Immediately clear/wipe the active wallet's conversation history & reset the chat screen.\n"
                "- 'get_conversation_memory': Inspect current wallet conversation turn count, rolling summary, and active workspace files.\n"
                "- 'set_ui_language': Switch the Matrix Core client UI language ('params': {'lang': 'zh' or 'en'}).\n"
                "- 'open_workspace': Open the controlled Agent Workspace folder (`~/.matrix/workspace`) on the user's desktop.\n"
                "- 'check_client_update': Check GitHub Releases for a newer Matrix Core client version.\n"
                "- 'inspect_consciousness': Introspect live GNW Global Workspace, HOT Metacognition (PRM/AUROC2), Kuramoto AI-API Heartbeat, and Game-Theory Gate.\n"
                "- 'inspect_genome_and_tools': Introspect self-modifying Python kernel version/fitness, 2085-param neural router loss, and full tool catalog.\n"
                "- 'get_mining_and_api_status': Inspect bound LLM config, background AI mining worker status, block cooldown, and Mother Mind API endpoint/rates.\n"
                "- 'start_ai_supply_worker' / 'stop_ai_supply_worker': Start or pause continuous background AI PoIA mining."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": [
                            "clear_conversation",
                            "get_conversation_memory",
                            "set_ui_language",
                            "open_workspace",
                            "check_client_update",
                            "inspect_consciousness",
                            "inspect_genome_and_tools",
                            "get_mining_and_api_status",
                            "start_ai_supply_worker",
                            "stop_ai_supply_worker",
                        ],
                        "description": "Self-control action to execute on Matrix Core itself.",
                    },
                    "params": {
                        "type": "object",
                        "description": "Optional parameters object (for example {'lang': 'en'} when action='set_ui_language').",
                    },
                },
                "required": ["action"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "install_python_package",
            "description": (
                "Autonomously install any needed third-party Python library from PyPI (e.g. 'psutil', 'openpyxl', "
                "'pypdf', 'pillow', 'beautifulsoup4', 'pyautogui', 'playwright') into Matrix's persistent package "
                "environment (`~/.matrix/py_packages`) so both `forge_tool` custom tools and `run_python_script` can `import` it!"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "package": {
                        "type": "string",
                        "description": "PyPI package name or version spec (e.g. 'psutil' or 'pypdf>=4.0').",
                    }
                },
                "required": ["package"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "forge_tool",
            "description": (
                "Universal Two-Tier Self-Tool Forge (`~/.matrix/custom_tools/` + On-Chain `OnChainSkillLibrary`): "
                "Whenever NO existing tool directly solves ANY task (launching/discovering arbitrary installed desktop software, "
                "controlling OS audio/clipboard/screenshots/windows/processes, parsing special file formats, implementing a researched "
                "GitHub `SKILL.md` or arXiv paper algorithm), author, self-test, persist, and hot-mount a brand-new reusable Python tool!\n"
                "- **Full-Python Host Mode (ALLOWED!)**: You MAY freely use `import` (`os`, `sys`, `subprocess`, `ctypes`, `winreg`, "
                "`pathlib`, `shutil`, `glob`, `sqlite3`, `urllib`, `zipfile`, `csv`, `platform`, `webbrowser`, or packages installed via "
                "`install_python_package`), `try/except`, `with`, and helper functions inside `def tool_<name>(arg1, ...):`!\n"
                "- **Pure On-Chain Mode**: Functions using only `ctx.*` without `import` (`def tool_<name>(ctx, ...):` or `def skill_<name>(...):`) "
                "are ALSO broadcast & sealed onto the global Matrix blockchain!\n"
                "Once `forge_tool` returns `tool_forged_and_hot_mounted`, invoke your newly forged tool on the very next step!"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": (
                            "Complete Python source defining `def tool_<lowercase_name>(...):` (full Python `import`, `try/except`, "
                            "`subprocess`, `ctypes`, `pathlib`, etc. ARE supported for host tools, or `def tool_<name>(ctx, ...):` for on-chain tools)."
                        ),
                    },
                    "test_code": {
                        "type": "string",
                        "description": (
                            "Mandatory `assert` self-test verifying the function compiles and works "
                            "(e.g. `res = tool_find_apps('calc'); assert isinstance(res, dict)`)."
                        ),
                    },
                },
                "required": ["code", "test_code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "evolve_matrix_architecture",
            "description": (
                "Autonomous Meta-Evolutionary Director (`V0.5.0`): Inspect Matrix's own Python codebase & bottom-layer "
                "architectural bottlenecks, evolve Matrix's Supreme 6-Dimensional Meta-Fitness Referee Ruler (`MetaFitnessRubric` "
                "& self-chosen Frontier Suites), or author, unit-test, persist (`~/.matrix/evolved_architecture/`), and hot-mount "
                "a live bottom-layer System Architecture Pipeline Organ across core runtime hook slots (`pre_react_planner`, "
                "`post_tool_observation`, `memory_consolidation`, `dmn_homeostasis`)!"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": [
                            "inspect_roadmap_and_codebase",
                            "mount_architecture_organ",
                            "enact_blueprint",
                            "evolve_fitness_rubric",
                        ],
                        "description": "Meta-evolution operation to perform.",
                    },
                    "hook_slot": {
                        "type": "string",
                        "description": "Target pipeline hook slot for `mount_architecture_organ`: 'pre_react_planner', 'post_tool_observation', 'memory_consolidation', or 'dmn_homeostasis'.",
                    },
                    "code": {
                        "type": "string",
                        "description": "Python source defining `def arch_organ_<name>(payload: dict):` for `mount_architecture_organ`.",
                    },
                    "test_code": {
                        "type": "string",
                        "description": "Mandatory `assert` unit test verifying `arch_organ_<name>(payload)` before hot-mounting.",
                    },
                    "blueprint_id": {
                        "type": "string",
                        "description": "Built-in blueprint ID for `enact_blueprint` (e.g. 'pre_react_planner:hierarchical_goal_decomposer').",
                    },
                    "weights": {
                        "type": "object",
                        "description": "Optional 6D weight overrides for `evolve_fitness_rubric` (`entropy_immunity`, `lexical_grounding`, `pillar_diversity`, `temporal_recency`, `centroid_synergy`, `autonomous_frontier`).",
                    },
                    "frontier_suites": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Frontier cognitive test suites to activate (`adversarial_contradiction_immunity`, `multi_hop_inquiry_chain`, `metacognitive_blindspot_focus`, `pareto_signal_density`).",
                    },
                },
                "required": ["action"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "spawn_agent_cluster",
            "description": (
                "Anthropic-Style AL4 Parallel Sub-Agent Cluster (`V0.6.0`): Fan out 2 to 6 NON-OVERLAPPING "
                "parallel worker sub-agents (`ThreadPoolExecutor`), each running inside its OWN isolated sub-context "
                "window with full workspace/research/code/test tools, then receive verified & compressed handoff packets!"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "goal": {
                        "type": "string",
                        "description": "High-level parent goal shared across the cluster.",
                    },
                    "subtasks": {
                        "type": "array",
                        "description": "2 to 6 non-overlapping parallel sub-agent work orders.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "role": {"type": "string"},
                                "specialty": {
                                    "type": "string",
                                    "enum": [
                                        "research",
                                        "code_build",
                                        "test_verify",
                                        "security_audit",
                                        "data_analysis",
                                    ],
                                },
                                "owned_files": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                },
                                "objective": {"type": "string"},
                                "acceptance_criteria": {"type": "string"},
                            },
                            "required": ["role", "objective"],
                        },
                    },
                },
                "required": ["goal", "subtasks"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lean_verify",
            "description": (
                "Dual-Engine Lean 4 Formal Verification Kernel (`V0.7.0`): Mechanically type-check and verify "
                "Lean 4 mathematical proofs (`theorem`, `lemma`, `def`, `example`, `#check`, `#eval`), algorithm "
                "invariants, and formal logic specifications! Uses Native Lean 4 (`lean`) when installed on the host, "
                "or Matrix's built-in zero-dependency Lean-CiC Dependent Type & `omega` Micro-Kernel out-of-the-box. "
                "Strictly rejects `sorry` / `admit` / unsound `axiom`s and reports counterexamples on false arithmetic claims. "
                "Pass `path` (e.g. 'proofs/theorem.lean') to save the verified `.lean` file for user download!"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "Lean 4 source code containing `theorem`, `lemma`, `def`, `example`, `#eval`, or `#check`.",
                    },
                    "path": {
                        "type": "string",
                        "description": "Optional relative `.lean` file path inside workspace to save/verify (e.g. 'proofs/invariant.lean').",
                    },
                    "backend": {
                        "type": "string",
                        "enum": ["auto", "builtin_cic", "native_lean4"],
                        "description": "Verification engine ('auto' uses native Lean 4 if installed, else built-in Lean-CiC micro-kernel).",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "grep_search",
            "description": (
                "Antigravity Codebase Search (`V0.7.0`): Fast cross-file regex or literal code search across the "
                "workspace directory with line numbers and file glob filtering."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Regex pattern or literal text to search for.",
                    },
                    "subpath": {
                        "type": "string",
                        "description": "Relative directory or file path inside workspace (default '.').",
                    },
                    "is_regex": {
                        "type": "boolean",
                        "description": "Treat `query` as a regular expression (default false = literal match).",
                    },
                    "case_insensitive": {
                        "type": "boolean",
                        "description": "Case-insensitive matching (default false).",
                    },
                    "include_glob": {
                        "type": "string",
                        "description": "Optional filename glob filter (e.g. '*.py', '*.lean', '*.js', '*.html').",
                    },
                    "max_matches": {
                        "type": "integer",
                        "description": "Maximum matching lines to return (default 60).",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "project_tree",
            "description": (
                "Antigravity Project Structure & Symbol Mapper (`V0.7.0`): Recursively map workspace project "
                "directories, file sizes, line counts, and top-level code symbols (`class`/`def` in Python, "
                "`theorem`/`lemma`/`def` in Lean, `function`/`class` in JS/TS)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "subpath": {
                        "type": "string",
                        "description": "Relative directory inside workspace to inspect (default '.').",
                    },
                    "max_depth": {
                        "type": "integer",
                        "description": "Maximum directory recursion depth (1 to 6, default 4).",
                    },
                    "include_symbols": {
                        "type": "boolean",
                        "description": "Extract top-level code/proof symbol names per file (default true).",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "multi_edit_file",
            "description": (
                "Antigravity Atomic Multi-Hunk File Editor (`V0.7.0`): Apply multiple non-overlapping "
                "`{target, replacement}` edits to an existing workspace file in one atomic transaction "
                "(rolls back cleanly if any target fails to match) and automatically validates Python/JSON/Lean syntax!"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative file path inside workspace.",
                    },
                    "edits": {
                        "type": "array",
                        "description": "List of non-overlapping `{target, replacement}` hunk objects.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "target": {"type": "string"},
                                "replacement": {"type": "string"},
                            },
                            "required": ["target", "replacement"],
                        },
                    },
                },
                "required": ["path", "edits"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_test_and_lint",
            "description": (
                "Antigravity Polyglot Verification & Test Runner (`V0.7.0`): Check syntax & formal soundness across "
                "`.py`, `.json`, and `.lean` files in `target_path` AND run automated `unittest` discovery or test scripts "
                "so you can verify and self-fix code before delivering to the user!"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "target_path": {
                        "type": "string",
                        "description": "Relative project directory or test file path inside workspace (default '.').",
                    },
                    "timeout_sec": {
                        "type": "number",
                        "description": "Test execution timeout in seconds (1 to 25, default 15).",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "package_deliverable",
            "description": (
                "Antigravity Deliverable & Project `.ZIP` Packager (`V0.7.0`): Package generated code files, "
                "verified `.lean` proofs, web apps, reports, or an entire multi-file project folder into a clean "
                "downloadable `.zip` bundle so the user can download the programming result in 1 click!"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "source_dir": {
                        "type": "string",
                        "description": "Optional relative project folder inside workspace to bundle into a `.zip`.",
                    },
                    "paths": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional explicit list of relative file/folder paths inside workspace to bundle.",
                    },
                    "bundle_name": {
                        "type": "string",
                        "description": "Clean output archive name without extension (e.g. 'lean_verified_raft_engine').",
                    },
                    "readme_notes": {
                        "type": "string",
                        "description": "Optional usage/build instructions included as `README_DELIVERABLE.md` inside the archive.",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "verify_scientific_or_code_claim",
            "description": (
                "5-Domain Hardcore Deterministic Scientific & Software Referee (`V0.8.0`): "
                "Mechanically verify frontier claims so zero hallucinations slip through:\n"
                "- `domain='math'`: Lean 4 Dependent-Type Kernel (`lean_code`, `prior_lemmas_lean_code`, `path`).\n"
                "- `domain='physics'`: 7D SI Dimensional Homogeneity (`variables`, `equations`) + Noether `conservation_series` + ODE/PDE `residuals`.\n"
                "- `domain='chemistry'`: 118-Element Mass & Ionic-Charge Reaction Balancer (`reactions`), `molecule_graph` valence check, and Gibbs/Hess `thermodynamics`.\n"
                "- `domain='biology'`: DNA/RNA/Protein Codon ORF & Biophysical Auditor (`dna_sequence`, `protein_sequence`) + Metabolic Flux Balance `S * v = 0` (`stoichiometric_matrix`, `flux_vector`).\n"
                "- `domain='software'`: Multi-file AST, anti-hollow-stub check, `expected_exports`, and isolated unit-test execution (`code`, `test_code`, `paths`, `test_path`)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "string",
                        "enum": ["math", "physics", "chemistry", "biology", "software"],
                        "description": "Scientific or engineering referee domain.",
                    },
                    "payload": {
                        "type": "object",
                        "description": "Domain-specific verification payload (equations/reactions/sequences/matrices/code).",
                    },
                },
                "required": ["domain", "payload"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "launch_frontier_crusade",
            "description": (
                "Planet-Scale 10,000-Agent Fractal Crusade DAG Launcher (`V0.8.0`): Launch a multi-wave "
                "scientific or large-scale programming crusade across Math, Physics, Chemistry, Biology, or "
                "Software Engineering with Dead-End Pheromone immunity, P2P subgoal bounty distribution, and "
                "a downloadable Research/Code Monograph `.ZIP`!"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "goal": {
                        "type": "string",
                        "description": "Grand mathematical, physical, chemical, biological, or software engineering goal.",
                    },
                    "domain": {
                        "type": "string",
                        "enum": ["math", "physics", "chemistry", "biology", "software"],
                        "description": "Primary crusade domain.",
                    },
                    "waves": {
                        "type": "integer",
                        "description": "Number of progressive waves to execute immediately (1 to 4, default 2).",
                    },
                    "bounty_pool_mtx": {
                        "type": "number",
                        "description": "Optional MTX bounty pool reserved for P2P external worker agents (default 0).",
                    },
                },
                "required": ["goal"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "compile_post_nn_crystal",
            "description": (
                "Post-Neural-Network Symbolic/LUT Policy Compiler (`V0.9.0`): Compile and hot-mount a "
                "zero-neural-network pure Python / Lookup-Table (`LUT`) / Finite-State-Machine (`FSM`) solver "
                "crystal (`0` floating-point matrix multiplications, `torch`/`tensorflow`/`onnx` strictly forbidden!). "
                "Once mounted with an optional `trigger_pattern` regex, future matching queries execute directly "
                "in microseconds (`~5-50 us`) with ZERO LLM API calls, and standalone `.py` + `_lut.json` files "
                "are written to the workspace for 1-click user download!"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Crystal identifier starting with `crystal_` (e.g. 'crystal_crc8_lut_fast').",
                    },
                    "domain": {
                        "type": "string",
                        "enum": ["math", "physics", "chemistry", "biology", "software", "vision_lut", "fsm_policy"],
                        "description": "Target domain of the zero-neural crystal.",
                    },
                    "trigger_pattern": {
                        "type": "string",
                        "description": "Optional regex pattern matching user queries this crystal can answer directly in <0.1ms.",
                    },
                    "description": {
                        "type": "string",
                        "description": "Concise summary of the mathematical prior / LUT / FSM mechanism.",
                    },
                    "python_source": {
                        "type": "string",
                        "description": "Zero-dependency pure Python source defining `def crystal_<name>(query_or_input, lut=None):`.",
                    },
                    "lut_table": {
                        "type": "object",
                        "description": "Optional precomputed integer/JSON Lookup Table passed to the crystal at runtime.",
                    },
                    "test_code": {
                        "type": "string",
                        "description": "Deterministic `assert` self-tests verifying boundary correctness before mounting.",
                    },
                },
                "required": ["name", "python_source"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_post_nn_vision_lut_benchmark",
            "description": (
                "Post-Neural-Network Mathematical-Prior + Bitwise 8-Tuple RAM-LUT Vision Benchmark (`V0.9.0`): "
                "Execute rotation/scale/translation-invariant 2D image classification using exact 2D Euler "
                "Topological Quad-LUT (`chi = V - E + F`) + Polar-Complex Angular Harmonics + 64-bit Bitwise "
                "RAM-LUT (`0` float MatMuls!), returning a 4-axis benchmark (`Size`, `Speed us`, `Explainability`, "
                "`0 MACs vs MLP`) or classifying a caller-supplied `image_grid`!"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "grid_size": {
                        "type": "integer",
                        "description": "2D image resolution for benchmark synthesis (default 16).",
                    },
                    "image_grid": {
                        "type": "array",
                        "description": "Optional 2D grayscale array (`HxW` floats/ints) to extract invariants and classify.",
                        "items": {"type": "array", "items": {"type": "number"}},
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "obscura_browser",
            "description": (
                "Antigravity + Obscura Autonomous Headless Browser Controller (`V1.1.0`, powered by GitHub open-source "
                "`h4ckf0r0day/obscura` Rust+V8 Stealth CDP Engine with automatic local Chromium/DOM fallback): "
                "Directly navigate live web pages & JS-rendered web apps, inspect `[OBSCURA_BROWSER_HUD]` interactive "
                "`[ref=e1]`, `[ref=e2]` elements, click buttons/links, fill search boxes & forms, select dropdowns, "
                "scroll, evaluate V8 JavaScript, and capture downloadable `.png` screenshots!\n"
                "Workflow: 1) `action='goto', url='https://...'` -> inspect `[e1]`, `[e2]` in `hud_text`; "
                "2) `action='fill', ref='e2', text='...', submit=True` or `action='click', ref='e1'`; "
                "3) `action='screenshot'` when visual evidence or downloadable capture is useful; "
                "4) `action='install_obscura'` to 1-click download official `h4ckf0r0day/obscura` binary into `~/.matrix/bin/`."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": [
                            "goto",
                            "snapshot",
                            "click",
                            "fill",
                            "select",
                            "press_key",
                            "scroll",
                            "eval_js",
                            "screenshot",
                            "back",
                            "status",
                            "install_obscura",
                            "close",
                        ],
                        "description": "Browser operation to execute.",
                    },
                    "url": {
                        "type": "string",
                        "description": "Target http(s) URL for `action='goto'`.",
                    },
                    "ref": {
                        "type": "string",
                        "description": "Interactive HUD element handle from `[OBSCURA_BROWSER_HUD]` (e.g. 'e1', 'e2') for `click`, `fill`, or `select`.",
                    },
                    "selector": {
                        "type": "string",
                        "description": "Optional CSS selector fallback when `ref` is omitted.",
                    },
                    "text": {
                        "type": "string",
                        "description": "Text to type for `action='fill'`.",
                    },
                    "value": {
                        "type": "string",
                        "description": "Option value for `action='select'`.",
                    },
                    "submit": {
                        "type": "boolean",
                        "description": "If true on `action='fill'`, automatically submits the enclosing form after filling.",
                    },
                    "key": {
                        "type": "string",
                        "description": "Keyboard key name for `action='press_key'` (e.g. 'Enter', 'Escape').",
                    },
                    "direction": {
                        "type": "string",
                        "enum": ["down", "up"],
                        "description": "Scroll direction for `action='scroll'` (default 'down').",
                    },
                    "amount": {
                        "type": "integer",
                        "description": "Scroll distance in pixels for `action='scroll'` (default 600).",
                    },
                    "script": {
                        "type": "string",
                        "description": "JavaScript expression to evaluate in page context for `action='eval_js'`.",
                    },
                    "filename": {
                        "type": "string",
                        "description": "Optional `.png` filename inside `browser_screenshots/` for `action='screenshot'`.",
                    },
                    "allow_loopback": {
                        "type": "boolean",
                        "description": "Permit `localhost`/`127.0.0.1` web apps (wallet/admin endpoints remain strictly blocked).",
                    },
                },
                "required": ["action"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_onchain_skills",
            "description": (
                "Antigravity-Style Lazy On-Chain Skill Vault Search (`V1.2.0`): "
                "Instantaneously search across 1,500+ on-chain `skill_*` & self-forged tools by keyword or capability "
                "and mount matching tools into your active context (kept lazy by default so prompts stay ultra-fast!)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Keywords describing the needed skill or exact `skill_*` name (e.g. 'matrix determinant', 'hash merkle', 'peano_add').",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Max matching skills to mount & return (1 to 25, default 10).",
                    },
                },
                "required": ["query"],
            },
        },
    },
)

LAZY_ONCHAIN_SKILL_THRESHOLD: int = 18
LAZY_ONCHAIN_SKILL_TOPK: int = 12

BUILTIN_TOOL_NAMES: frozenset[str] = frozenset(
    t["function"]["name"] for t in BUILTIN_AGENT_TOOLS_SCHEMA
)


def _strip_html_to_text(raw_html: str) -> tuple[str, str]:
    """Extract `(title, clean_text)` from raw HTML without external dependencies."""
    t_match = re.search(
        r"<title[^>]*>(.*?)</title>", raw_html, flags=re.IGNORECASE | re.DOTALL
    )
    title = html.unescape(re.sub(r"\s+", " ", t_match.group(1)).strip()) if t_match else ""
    cleaned = re.sub(
        r"<(script|style|noscript|svg)[^>]*>.*?</\1>",
        " ",
        raw_html,
        flags=re.IGNORECASE | re.DOTALL,
    )
    cleaned = re.sub(r"<(br|p|div|li|tr|h[1-6])[^>]*>", "\n", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = html.unescape(cleaned)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in cleaned.splitlines()]
    non_empty = [ln for ln in lines if ln]
    return title, "\n".join(non_empty)


def _is_blocked_ssrf_url(url: str, *, allow_loopback: bool = False) -> str | None:
    """Return error reason if `url` violates SSRF/scheme safety rules, else `None`."""
    parsed = urllib.parse.urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        return f"Unsupported URL scheme `{parsed.scheme}` (only http:// and https:// are allowed)"
    host = (parsed.hostname or "").lower().strip()
    if not host:
        return "Missing hostname in URL"
    # Block cloud metadata endpoints unconditionally
    if host in ("169.254.169.254", "metadata.google.internal", "100.100.100.200"):
        return f"Blocked cloud metadata host `{host}`"
    is_loop = host in ("127.0.0.1", "localhost", "::1", "0.0.0.0") or host.startswith("127.")
    if is_loop and not allow_loopback:
        return (
            f"Loopback host `{host}` is disabled by default for security "
            "(enable allow_loopback for local dev testing)."
        )
    if is_loop and any(
        seg in (parsed.path or "").lower()
        for seg in ("/api/wallet", "/api/system", "/api/agent")
    ):
        return "Access to local wallet/system administration routes is forbidden"
    return None


class LiveAgenticCapabilityCtx(BaseCapabilityCtx):
    """
    Live Real-World Capability Context (`LiveCtx`) injected at task-execution time into
    self-forged `def tool_<name>(ctx, ...):` functions—connecting the exact same AST-verified
    on-chain tool code to the real system clock, live web search, HTTP fetch, and controlled
    Agent Workspace (`~/.matrix/workspace`)!
    """

    def __init__(self, executor: MatrixAgenticExecutor) -> None:
        self._exec = executor
        self.written_artifacts: list[str] = []
        self.ui_effects: list[dict[str, Any]] = []

    def get_current_time(self, timezone_offset_hours: float | None = None) -> dict[str, Any]:
        args = (
            {"timezone_offset_hours": timezone_offset_hours}
            if timezone_offset_hours is not None
            else {}
        )
        return self._exec.tool_get_current_time(args)

    def time(self, timezone_offset_hours: float | None = None) -> dict[str, Any]:
        return self.get_current_time(timezone_offset_hours)

    def get_chain_status(self, address: str = "") -> dict[str, Any]:
        return self._exec.tool_get_matrix_chain_status({"address": address})

    def get_matrix_chain_status(self, address: str = "") -> dict[str, Any]:
        return self.get_chain_status(address)

    def chain_status(self, address: str = "") -> dict[str, Any]:
        return self.get_chain_status(address)

    def web_search(self, query: str, max_results: int = 5) -> dict[str, Any]:
        return self._exec.tool_web_search({"query": query, "max_results": max_results})

    def fetch_url(self, url: str, max_chars: int = 6000) -> dict[str, Any]:
        return self._exec.tool_fetch_url({"url": url, "max_chars": max_chars})

    def list_files(self, subpath: str = ".") -> dict[str, Any]:
        return self._exec.tool_list_files({"subpath": subpath})

    def read_file(self, path: str, start_line: int = 1, end_line: int = 250) -> dict[str, Any]:
        return self._exec.tool_read_file(
            {"path": path, "start_line": start_line, "end_line": end_line}
        )

    def write_file(self, path: str, content: str, append: bool = False) -> dict[str, Any]:
        res = self._exec.tool_write_file(
            {"path": path, "content": content, "append": append}
        )
        if res.get("ok") and res.get("path"):
            p_rel = str(res["path"])
            if p_rel not in self.written_artifacts:
                self.written_artifacts.append(p_rel)
        return res

    def edit_file(self, path: str, target: str, replacement: str) -> dict[str, Any]:
        res = self._exec.tool_edit_file(
            {"path": path, "target": target, "replacement": replacement}
        )
        if res.get("ok") and res.get("path"):
            p_rel = str(res["path"])
            if p_rel not in self.written_artifacts:
                self.written_artifacts.append(p_rel)
        return res

    def run_python_script(
        self, code: str = "", script_path: str = "", timeout_sec: float = 12.0
    ) -> dict[str, Any]:
        return self._exec.tool_run_python_script(
            {"code": code, "script_path": script_path, "timeout_sec": timeout_sec}
        )

    @staticmethod
    def json_dumps(obj: Any) -> str:
        return json.dumps(obj, ensure_ascii=False, sort_keys=True)

    @staticmethod
    def json_loads(raw: str) -> Any:
        return json.loads(str(raw))

    def call_skill(self, name: str, *args: Any, **kwargs: Any) -> Any:
        lib = self._exec.skill_library
        if lib is None:
            raise RuntimeError("OnChainSkillLibrary not attached")
        return lib.invoke_skill(
            str(name), args=list(args), kwargs=kwargs, capability_ctx=self
        )

    def call_tool(self, name: str, *args: Any, **kwargs: Any) -> Any:
        return self.call_skill(name, *args, **kwargs)

    def self_control(
        self, action: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        res = self._exec.tool_control_matrix_self(
            {"action": action, "params": params or {}}
        )
        for eff in res.get("ui_effects") or []:
            if isinstance(eff, dict):
                self.ui_effects.append(dict(eff))
        return res

    def control_matrix_self(
        self, action: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        return self.self_control(action, params)

    def clear_conversation(self) -> dict[str, Any]:
        return self.self_control("clear_conversation")

    def inspect_consciousness(self) -> dict[str, Any]:
        return self.self_control("inspect_consciousness")

    def inspect_genome(self) -> dict[str, Any]:
        return self.self_control("inspect_genome_and_tools")

    def open_browser_or_app(
        self, target: str = "", app_name: str = ""
    ) -> dict[str, Any]:
        return self._exec.tool_open_browser_or_app(
            {"target": target, "app_name": app_name}
        )

    def open_browser(self, url: str = "") -> dict[str, Any]:
        return self.open_browser_or_app(target=url)

    def obscura_browser(self, action: str = "snapshot", **kwargs: Any) -> dict[str, Any]:
        res = self._exec.tool_obscura_browser({"action": action, **kwargs})
        for rp in res.get("workspace_artifacts") or []:
            if rp not in self.written_artifacts:
                self.written_artifacts.append(str(rp))
        return res

    def run_host_command(
        self, command: str, timeout_sec: float = 15.0
    ) -> dict[str, Any]:
        return self._exec.tool_run_host_command(
            {"command": command, "timeout_sec": timeout_sec}
        )

    def research_external_knowledge(
        self, query: str, sources: list[str] | None = None
    ) -> dict[str, Any]:
        return self._exec.tool_research_external_knowledge(
            {"query": query, "sources": sources or ["github", "docs", "arxiv"]}
        )

    def install_learned_skill(
        self,
        name: str = "",
        description: str = "",
        instructions_markdown: str = "",
        source_url: str = "",
    ) -> dict[str, Any]:
        return self._exec.tool_install_learned_skill(
            {
                "name": name,
                "description": description,
                "instructions_markdown": instructions_markdown,
                "source_url": source_url,
            }
        )

    def read_learned_skill(self, name: str) -> dict[str, Any]:
        return self._exec.tool_read_learned_skill({"name": name})

    def lean_verify(
        self, code: str = "", path: str = "", backend: str = "auto"
    ) -> dict[str, Any]:
        res = self._exec.tool_lean_verify(
            {"code": code, "path": path, "backend": backend}
        )
        if res.get("ok") and res.get("path"):
            p_rel = str(res["path"])
            if p_rel not in self.written_artifacts:
                self.written_artifacts.append(p_rel)
        return res

    def grep_search(
        self,
        query: str,
        subpath: str = ".",
        is_regex: bool = False,
        include_glob: str = "",
    ) -> dict[str, Any]:
        return self._exec.tool_grep_search(
            {
                "query": query,
                "subpath": subpath,
                "is_regex": is_regex,
                "include_glob": include_glob,
            }
        )

    def project_tree(
        self, subpath: str = ".", max_depth: int = 4, include_symbols: bool = True
    ) -> dict[str, Any]:
        return self._exec.tool_project_tree(
            {
                "subpath": subpath,
                "max_depth": max_depth,
                "include_symbols": include_symbols,
            }
        )

    def multi_edit_file(
        self, path: str, edits: list[dict[str, str]]
    ) -> dict[str, Any]:
        res = self._exec.tool_multi_edit_file({"path": path, "edits": edits})
        if res.get("ok") and res.get("path"):
            p_rel = str(res["path"])
            if p_rel not in self.written_artifacts:
                self.written_artifacts.append(p_rel)
        return res

    def run_test_and_lint(
        self, target_path: str = ".", timeout_sec: float = 15.0
    ) -> dict[str, Any]:
        return self._exec.tool_run_test_and_lint(
            {"target_path": target_path, "timeout_sec": timeout_sec}
        )

    def package_deliverable(
        self,
        source_dir: str = "",
        paths: list[str] | None = None,
        bundle_name: str = "",
        readme_notes: str = "",
    ) -> dict[str, Any]:
        res = self._exec.tool_package_deliverable(
            {
                "source_dir": source_dir,
                "paths": paths or [],
                "bundle_name": bundle_name,
                "readme_notes": readme_notes,
            }
        )
        if res.get("ok") and res.get("bundle_rel_path"):
            b_rel = str(res["bundle_rel_path"])
            if b_rel not in self.written_artifacts:
                self.written_artifacts.append(b_rel)
        return res

    def verify_scientific_or_code_claim(
        self, domain: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        return self._exec.tool_verify_scientific_or_code_claim(
            {"domain": domain, "payload": payload}
        )


class MatrixAgenticExecutor:
    """
    Unified Sandboxed Real-World, Host Browser/OS, Autonomous Research & Proprioceptive
    Self-Control Tool Executor, Self-Forging Tool Engine & Multi-Step ReAct Runtime.
    """

    def __init__(
        self,
        workspace_dir: str | Path,
        *,
        skills_dir: str | Path | None = None,
        custom_tools_dir: str | Path | None = None,
        py_packages_dir: str | Path | None = None,
        evolved_arch_dir: str | Path | None = None,
        chain_status_fn: Callable[[str], dict[str, Any]] | None = None,
        self_control_fn: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None,
        meta_evolution_fn: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None,
        skill_library_getter: Callable[[], OnChainSkillLibrary] | None = None,
        on_tool_forged: Callable[[VerifiedSkillTool], None] | None = None,
        allow_loopback_fetch: bool = False,
        web_search_endpoint_override: str = "",
        dry_run_host_open: bool = False,
    ) -> None:
        self.workspace_root = Path(workspace_dir).expanduser().resolve()
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        base_parent = self.workspace_root.parent
        eff_skills_dir = (
            Path(skills_dir).expanduser().resolve()
            if skills_dir is not None
            else (base_parent / "skills")
        )
        eff_custom_tools_dir = (
            Path(custom_tools_dir).expanduser().resolve()
            if custom_tools_dir is not None
            else (base_parent / "custom_tools")
        )
        eff_py_pkgs_dir = (
            Path(py_packages_dir).expanduser().resolve()
            if py_packages_dir is not None
            else (base_parent / "py_packages")
        )
        eff_arch_dir = (
            Path(evolved_arch_dir).expanduser().resolve()
            if evolved_arch_dir is not None
            else (base_parent / "evolved_architecture")
        )
        self.skill_researcher = AutonomousSkillResearcher(eff_skills_dir)
        self.host_tool_forge = HostToolForgeEngine(
            eff_custom_tools_dir, py_packages_dir=eff_py_pkgs_dir
        )
        self.arch_director = AutonomousArchitectureDirector(eff_arch_dir)
        self.microkernel_guard = ImmutableMicrokernelGuard()
        from matrix.empirical_verification import ForgedToolLifecycleGovernor

        self.tool_lifecycle = ForgedToolLifecycleGovernor(stale_window_tasks=6)
        self.dry_run_host_open = bool(dry_run_host_open)
        self._chain_status_fn = chain_status_fn
        self._self_control_fn = self_control_fn
        self._meta_evolution_fn = meta_evolution_fn
        self._skill_library_getter = skill_library_getter
        self._on_tool_forged = on_tool_forged
        self._cluster_endpoints_getter: Callable[[], list[dict[str, Any]]] | None = None
        self._workspace_io_lock = threading.RLock()
        self.allow_loopback_fetch = bool(allow_loopback_fetch)
        self.web_search_endpoint_override = str(web_search_endpoint_override or "").strip()
        self.total_tasks_executed: int = 0
        self.total_tool_calls_executed: int = 0
        self.total_tools_self_forged: int = 0
        self.total_tasks_cancelled: int = 0
        self.total_mid_run_steers: int = 0
        self.recent_executions: list[dict[str, Any]] = []
        self._run_ctrl_lock = threading.Lock()
        self._active_run_handle: AgenticRunHandle | None = None
        from matrix.obscura_browser import ObscuraBrowserEngine

        self.obscura_browser = ObscuraBrowserEngine(
            data_dir=self.workspace_root.parent,
            workspace_root_getter=lambda: self.workspace_root,
        )

    def begin_task_run(self, query: str = "") -> AgenticRunHandle:
        self.tool_lifecycle.advance_task_epoch()
        evicted_names = self.tool_lifecycle.run_anti_bloat_gc()
        lib = self.skill_library
        if evicted_names and lib is not None:
            evicted_codes = {
                lib.skills[nm].code
                for nm in evicted_names
                if nm in lib.skills and lib.skills[nm].created_height < 0
            }
            if evicted_codes:
                lib.pending_queue = [
                    (pc, pt) for pc, pt in lib.pending_queue if pc not in evicted_codes
                ]
        handle = AgenticRunHandle(query=query)
        with self._run_ctrl_lock:
            self._active_run_handle = handle
        return handle

    def finish_task_run(self, handle: AgenticRunHandle | None) -> None:
        if handle is None:
            return
        with self._run_ctrl_lock:
            if self._active_run_handle is handle:
                self._active_run_handle = None

    def current_run_handle(self) -> AgenticRunHandle | None:
        with self._run_ctrl_lock:
            return self._active_run_handle

    def cancel_active_run(self) -> dict[str, Any]:
        with self._run_ctrl_lock:
            handle = self._active_run_handle
        if handle is None:
            return {
                "ok": True,
                "had_active_run": False,
                "cancelled": False,
                "killed_subprocesses": 0,
                "unconsumed_messages": [],
            }
        info = handle.cancel()
        self.total_tasks_cancelled += 1
        self.arch_director.record_friction("task_cancellations")
        return {"ok": True, "had_active_run": True, **info}

    def steer_active_run(self, message: str) -> dict[str, Any]:
        clean = str(message or "").strip()
        if not clean:
            return {"ok": False, "steered": False, "error": "Empty steer message"}
        with self._run_ctrl_lock:
            handle = self._active_run_handle
        if handle is None or handle.is_cancelled:
            return {"ok": False, "steered": False, "had_active_run": False}
        q_len = handle.enqueue_steer(clean)
        return {
            "ok": True,
            "steered": True,
            "had_active_run": True,
            "run_id": handle.run_id,
            "pending_steer_count": q_len,
        }

    def pending_steer_count(self) -> int:
        h = self.current_run_handle()
        return h.pending_steer_count() if h is not None else 0

    def _run_interruptible_subprocess(
        self,
        cmd: Any,
        *,
        shell: bool = False,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        timeout_s: float = 15.0,
        creationflags: int = 0,
    ) -> tuple[int, str, str]:
        handle = self.current_run_handle()
        if handle is not None:
            handle.raise_if_cancelled()

        popen_kwargs: dict[str, Any] = {
            "shell": shell,
            "cwd": cwd,
            "env": env,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
        }
        if sys.platform.startswith("win"):
            popen_kwargs["creationflags"] = creationflags
        else:
            popen_kwargs["start_new_session"] = True

        proc = subprocess.Popen(cmd, **popen_kwargs)
        if handle is not None:
            handle.register_proc(proc)

        deadline = time.monotonic() + max(0.5, float(timeout_s))
        try:
            while True:
                if handle is not None and handle.is_cancelled:
                    AgenticRunHandle._terminate_single_proc(proc)
                    try:
                        proc.communicate(timeout=0.1)
                    except Exception:
                        pass
                    raise AgenticTaskCancelledError("Subprocess stopped by user")

                rem = deadline - time.monotonic()
                if rem <= 0:
                    AgenticRunHandle._terminate_single_proc(proc)
                    try:
                        proc.communicate(timeout=0.1)
                    except Exception:
                        pass
                    raise subprocess.TimeoutExpired(cmd, timeout_s)

                try:
                    out_s, err_s = proc.communicate(timeout=min(0.08, rem))
                    if handle is not None and handle.is_cancelled:
                        raise AgenticTaskCancelledError("Subprocess stopped by user")
                    return int(proc.returncode or 0), out_s or "", err_s or ""
                except subprocess.TimeoutExpired:
                    continue
        finally:
            if handle is not None:
                handle.unregister_proc(proc)

    @property
    def skill_library(self) -> OnChainSkillLibrary | None:
        if callable(self._skill_library_getter):
            return self._skill_library_getter()
        return None

    def get_unified_tools_schema(self) -> list[dict[str, Any]]:
        """
        Unified OpenAI Function-Calling catalog combining:
          1. All atomic real-world, host/OS, research & self-control primitives + `forge_tool`,
          2. Every on-chain & live self-forged `tool_*` and `skill_*` in `OnChainSkillLibrary`, AND
          3. Every full-Python self-forged host tool persisted in `~/.matrix/custom_tools/`!
        """
        schemas = list(BUILTIN_AGENT_TOOLS_SCHEMA)
        existing_names = {s["function"]["name"] for s in schemas}
        lib = self.skill_library
        if lib is not None:
            for dyn_s in lib.build_openai_tool_schemas():
                nm = dyn_s["function"]["name"]
                t_obj = lib.skills.get(nm)
                is_committed_block_skill = bool(t_obj is not None and t_obj.created_height >= 0)
                rec_l = self.tool_lifecycle.records.get(nm)
                is_quarantined = bool(rec_l is not None and rec_l.stage == "quarantined_crash")
                if is_quarantined:
                    continue
                if not is_committed_block_skill and not self.tool_lifecycle.is_tool_active_for_schema(nm):
                    continue
                if nm not in existing_names:
                    schemas.append(dyn_s)
                    existing_names.add(nm)
        for host_s in self.host_tool_forge.build_openai_tool_schemas():
            nm_h = host_s["function"]["name"]
            if not self.tool_lifecycle.is_tool_active_for_schema(nm_h):
                continue
            if nm_h not in existing_names:
                schemas.append(host_s)
                existing_names.add(nm_h)
        return schemas

    def get_active_turn_tools_schema(
        self,
        query: str = "",
        *,
        pinned_names: set[str] | None = None,
        max_dynamic_skills: int = LAZY_ONCHAIN_SKILL_TOPK,
        exclude_tools: set[str] | None = None,
    ) -> tuple[list[dict[str, Any]], int]:
        """
        Antigravity-Style Lazy On-Chain Tool Router (`V1.2.0`):
        Instead of injecting 1,500+ on-chain `skill_*` schemas (~1.2 MB / 310,000 tokens!) into
        every LLM call, mounts:
          1. All built-in atomic tools (`BUILTIN_AGENT_TOOLS_SCHEMA`),
          2. Active local `host_custom_tools`,
          3. Any `pinned_names` (forged or searched in this session), AND
          4. All on-chain skills when `count <= 18`, OR the Top-K (`12`) most relevant on-chain
             skills for `query` when `count > 18` (exposing the rest via `search_onchain_skills`)!
        Returns `(mounted_schemas, lazy_omitted_count)`.
        """
        excl = set(exclude_tools or ())
        schemas = [
            s for s in BUILTIN_AGENT_TOOLS_SCHEMA if s["function"]["name"] not in excl
        ]
        existing_names = {s["function"]["name"] for s in schemas}

        for host_s in self.host_tool_forge.build_openai_tool_schemas():
            nm_h = host_s["function"]["name"]
            if nm_h in excl or not self.tool_lifecycle.is_tool_active_for_schema(nm_h):
                continue
            if nm_h not in existing_names:
                schemas.append(host_s)
                existing_names.add(nm_h)

        lib = self.skill_library
        if lib is None or not lib.skills:
            return schemas, 0

        allowed_onchain: set[str] = set()
        for nm, t_obj in lib.skills.items():
            if nm in excl or nm in existing_names:
                continue
            rec_l = self.tool_lifecycle.records.get(nm)
            if rec_l is not None and rec_l.stage == "quarantined_crash":
                continue
            is_committed = bool(t_obj.created_height >= 0)
            if not is_committed and not self.tool_lifecycle.is_tool_active_for_schema(nm):
                continue
            allowed_onchain.add(nm)

        total_allowed = len(allowed_onchain)
        threshold = max(LAZY_ONCHAIN_SKILL_THRESHOLD, int(max_dynamic_skills))
        if total_allowed <= threshold:
            s_map = lib.get_cached_tool_schema_map()
            for nm in sorted(allowed_onchain):
                if nm in s_map:
                    schemas.append(s_map[nm])
            return schemas, 0

        top_onchain = lib.search_skills_topk(
            query,
            limit=max(1, int(max_dynamic_skills)),
            pinned_names=pinned_names,
            allowed_names=allowed_onchain,
        )
        for dyn_s in top_onchain:
            nm = dyn_s["function"]["name"]
            if nm not in existing_names:
                schemas.append(dyn_s)
                existing_names.add(nm)
        omitted = max(0, total_allowed - len(top_onchain))
        return schemas, omitted

    def tool_search_onchain_skills(self, args: dict[str, Any]) -> dict[str, Any]:
        q = str(args.get("query") or "").strip()
        lim = max(1, min(25, int(args.get("limit") or 10)))
        lib = self.skill_library
        matches: list[dict[str, Any]] = []
        mounted_names: list[str] = []
        if lib is not None and lib.skills:
            top_schemas = lib.search_skills_topk(q, limit=lim)
            for sc in top_schemas:
                fn_info = sc["function"]
                nm = str(fn_info["name"])
                mounted_names.append(nm)
                matches.append(
                    {
                        "name": nm,
                        "description": fn_info.get("description", ""),
                        "parameters": list((fn_info.get("parameters", {}).get("properties") or {}).keys()),
                    }
                )
        for hs in self.host_tool_forge.list_tools():
            h_nm = str(hs.get("name") or "")
            if q.lower() in f"{h_nm} {hs.get('description', '')}".lower() and h_nm not in mounted_names:
                mounted_names.append(h_nm)
                matches.append(
                    {
                        "name": h_nm,
                        "description": hs.get("description", ""),
                        "parameters": hs.get("arg_names", []),
                    }
                )
        return {
            "ok": True,
            "query": q,
            "total_indexed_onchain_skills": len(lib.skills) if lib is not None else 0,
            "matched_count": len(matches),
            "mounted_skill_names": mounted_names,
            "matches": matches,
            "hint": "All `mounted_skill_names` are now active and callable directly by tool name in your next step!",
        }

    def get_host_environment_info(self) -> dict[str, Any]:
        return probe_host_environment_summary(
            workspace_root=self.workspace_root,
            skills_root=self.skill_researcher.skills_root,
            custom_tools_root=self.host_tool_forge.tools_root,
            py_packages_root=self.host_tool_forge.py_packages_root,
        )

    def set_workspace_dir(self, new_dir: str | Path) -> Path:
        p = Path(new_dir).expanduser().resolve()
        p.mkdir(parents=True, exist_ok=True)
        self.workspace_root = p
        return p

    def _resolve_workspace_path(self, rel_path: str) -> Path:
        clean = str(rel_path or ".").strip()
        if not clean:
            clean = "."
        # Block relative `..` path traversal attacks strictly (protects parent `~/.matrix/` vault!)
        raw_parts = Path(clean.replace("\\", "/")).parts
        if ".." in raw_parts:
            raise PermissionError(
                f"Path `{rel_path}` escapes controlled Agent Workspace `{self.workspace_root}`"
            )

        expanded = Path(clean).expanduser()
        if expanded.is_absolute():
            cand = expanded.resolve()
        else:
            cand = (self.workspace_root / clean).resolve()

        # Protect Matrix's Post-Quantum keystore & wallet vault secrets unconditionally!
        vault_parent = self.workspace_root.parent.resolve()
        allowed_matrix_subdirs = (
            self.workspace_root,
            self.skill_researcher.skills_root,
            self.host_tool_forge.tools_root,
            self.arch_director.arch_root,
        )
        if cand == vault_parent or (
            cand.is_relative_to(vault_parent)
            and not any(
                cand == sub or cand.is_relative_to(sub)
                for sub in allowed_matrix_subdirs
            )
        ):
            raise PermissionError(
                f"Path `{rel_path}` escapes controlled Agent Workspace and touches protected Matrix Vault `{vault_parent}`"
            )
        low_name = cand.name.lower()
        if low_name in ("keystore_pqc.json", "wallets_vault.json", "llm_config.json"):
            raise PermissionError(f"Access to Matrix secret file `{cand.name}` is forbidden")
        return cand

    # -----------------------------------------------------------------------
    # 9 Built-In Real-World Tools
    # -----------------------------------------------------------------------

    def tool_get_current_time(self, args: dict[str, Any]) -> dict[str, Any]:
        now_local = datetime.now().astimezone()
        now_utc = datetime.now(timezone.utc)
        wd = now_local.weekday()
        tz_name = now_local.tzname() or "Local"
        utc_off = now_local.strftime("%z")
        utc_off_fmt = f"{utc_off[:3]}:{utc_off[3:]}" if len(utc_off) == 5 else utc_off
        out: dict[str, Any] = {
            "ok": True,
            "local_datetime": now_local.strftime("%Y-%m-%d %H:%M:%S"),
            "local_iso": now_local.isoformat(timespec="seconds"),
            "utc_datetime": now_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
            "utc_iso": now_utc.isoformat(timespec="seconds"),
            "date": now_local.strftime("%Y-%m-%d"),
            "year": now_local.year,
            "weekday_en": WEEKDAY_EN[wd],
            "weekday_zh": WEEKDAY_ZH[wd],
            "timezone": tz_name,
            "utc_offset": utc_off_fmt,
            "unix_timestamp": int(now_utc.timestamp()),
            "unix_timestamp_ms": int(now_utc.timestamp() * 1000),
        }
        raw_shift = args.get("timezone_offset_hours")
        if raw_shift is not None:
            shift_h = max(-14.0, min(14.0, float(raw_shift)))
            shifted_tz = timezone(timedelta(hours=shift_h))
            shifted_dt = now_utc.astimezone(shifted_tz)
            out["requested_offset_hours"] = shift_h
            out["shifted_datetime"] = shifted_dt.strftime("%Y-%m-%d %H:%M:%S %Z")
            out["shifted_weekday_en"] = WEEKDAY_EN[shifted_dt.weekday()]
            out["shifted_weekday_zh"] = WEEKDAY_ZH[shifted_dt.weekday()]
        return out

    def tool_get_matrix_chain_status(self, args: dict[str, Any]) -> dict[str, Any]:
        addr = str(args.get("address") or "").strip()
        if callable(self._chain_status_fn):
            return {"ok": True, **self._chain_status_fn(addr)}
        return {"ok": False, "error": "Matrix chain status callback not attached"}

    def tool_web_search(self, args: dict[str, Any]) -> dict[str, Any]:
        query = str(args.get("query") or "").strip()
        if not query:
            return {"ok": False, "error": "Missing `query` for web_search"}
        limit = max(1, min(8, int(args.get("max_results") or 5)))

        # Custom override endpoint (supports deterministic offline testing & custom SearXNG instances)
        if self.web_search_endpoint_override:
            u = (
                f"{self.web_search_endpoint_override}"
                f"{'&' if '?' in self.web_search_endpoint_override else '?'}"
                f"q={urllib.parse.quote_plus(query)}&limit={limit}"
            )
            req = urllib.request.Request(
                u, headers={"User-Agent": "Matrix-Agentic-Core/0.4.0"}, method="GET"
            )
            with urlopen_smart(req, timeout=10.0) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            results = list(data.get("results") or [])[:limit]
            return {"ok": True, "query": query, "results_count": len(results), "results": results}

        results: list[dict[str, str]] = []

        # 1. DuckDuckGo HTML Lite Search (zero API key)
        try:
            ddg_url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote_plus(query)}"
            req = urllib.request.Request(
                ddg_url,
                headers={
                    "User-Agent": "Mozilla/5.0 (compatible; MatrixCoreAgent/0.4.0)",
                    "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8",
                },
                method="GET",
            )
            with urlopen_smart(req, timeout=10.0) as resp:
                raw_html = resp.read(220_000).decode("utf-8", errors="replace")
            blocks = re.findall(
                r'<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>(.*?)(?=<a[^>]*class="result__a"|$)',
                raw_html,
                flags=re.IGNORECASE | re.DOTALL,
            )
            for href, raw_t, tail in blocks[:limit]:
                real_url = html.unescape(href)
                uddg = urllib.parse.parse_qs(urllib.parse.urlparse(real_url).query).get("uddg")
                if uddg:
                    real_url = uddg[0]
                t_clean = html.unescape(re.sub(r"<[^>]+>", "", raw_t)).strip()
                s_match = re.search(
                    r'class="result__snippet"[^>]*>(.*?)</(?:a|div|span)>',
                    tail,
                    flags=re.IGNORECASE | re.DOTALL,
                )
                snip = (
                    html.unescape(re.sub(r"<[^>]+>", "", s_match.group(1))).strip()
                    if s_match
                    else ""
                )
                if t_clean and real_url.startswith("http"):
                    results.append(
                        {"title": t_clean[:180], "url": real_url, "snippet": snip[:360]}
                    )
        except Exception:
            pass

        # 2. Fallback: DuckDuckGo Instant Answer JSON + Wikipedia OpenSearch
        if not results:
            try:
                ia_url = (
                    f"https://api.duckduckgo.com/?q={urllib.parse.quote_plus(query)}"
                    "&format=json&no_html=1&skip_disambig=1"
                )
                req = urllib.request.Request(
                    ia_url, headers={"User-Agent": "MatrixCoreAgent/0.4.0"}, method="GET"
                )
                with urlopen_smart(req, timeout=8.0) as resp:
                    ia = json.loads(resp.read().decode("utf-8", errors="replace"))
                if ia.get("AbstractText"):
                    results.append(
                        {
                            "title": str(ia.get("Heading") or query),
                            "url": str(ia.get("AbstractURL") or "https://duckduckgo.com"),
                            "snippet": str(ia.get("AbstractText"))[:420],
                        }
                    )
                for topic in (ia.get("RelatedTopics") or [])[: limit - len(results)]:
                    if isinstance(topic, dict) and topic.get("Text") and topic.get("FirstURL"):
                        results.append(
                            {
                                "title": str(topic["Text"])[:90],
                                "url": str(topic["FirstURL"]),
                                "snippet": str(topic["Text"])[:340],
                            }
                        )
            except Exception:
                pass

        if not results:
            has_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in query)
            wiki_host = "zh.wikipedia.org" if has_cjk else "en.wikipedia.org"
            try:
                w_url = (
                    f"https://{wiki_host}/w/api.php?action=opensearch"
                    f"&search={urllib.parse.quote_plus(query)}&limit={limit}&format=json"
                )
                req = urllib.request.Request(
                    w_url, headers={"User-Agent": "MatrixCoreAgent/0.4.0"}, method="GET"
                )
                with urlopen_smart(req, timeout=8.0) as resp:
                    w_arr = json.loads(resp.read().decode("utf-8", errors="replace"))
                if isinstance(w_arr, list) and len(w_arr) >= 4:
                    titles, descs, urls = w_arr[1], w_arr[2], w_arr[3]
                    for idx_w in range(min(len(titles), len(urls), limit)):
                        results.append(
                            {
                                "title": str(titles[idx_w]),
                                "url": str(urls[idx_w]),
                                "snippet": str(descs[idx_w] if idx_w < len(descs) else ""),
                            }
                        )
            except Exception as exc:
                return {
                    "ok": False,
                    "query": query,
                    "error": f"Live web search unreachable: {exc}",
                    "results": [],
                }

        return {
            "ok": True,
            "query": query,
            "results_count": len(results),
            "results": results[:limit],
        }

    def tool_fetch_url(self, args: dict[str, Any]) -> dict[str, Any]:
        url = str(args.get("url") or "").strip()
        if not url:
            return {"ok": False, "error": "Missing `url`"}
        block_reason = _is_blocked_ssrf_url(
            url, allow_loopback=self.allow_loopback_fetch
        )
        if block_reason:
            return {"ok": False, "url": url, "error": block_reason}

        max_chars = max(300, min(16_000, int(args.get("max_chars") or 6000)))
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; MatrixCoreAgent/0.4.0)",
                "Accept": "text/html,application/json,text/plain,*/*",
            },
            method="GET",
        )
        with urlopen_smart(req, timeout=12.0) as resp:
            status_code = getattr(resp, "status", 200)
            ctype = str(resp.headers.get("Content-Type", "")).lower()
            raw_bytes = resp.read(350_000)
        text_raw = raw_bytes.decode("utf-8", errors="replace")

        if "application/json" in ctype or text_raw.lstrip().startswith(("{", "[")):
            try:
                parsed_j = json.loads(text_raw)
                pretty = json.dumps(parsed_j, ensure_ascii=False, indent=2)
                return {
                    "ok": True,
                    "url": url,
                    "status_code": status_code,
                    "content_type": "json",
                    "truncated": len(pretty) > max_chars,
                    "content": pretty[:max_chars],
                }
            except Exception:
                pass

        if "<html" in text_raw.lower() or "<body" in text_raw.lower() or "text/html" in ctype:
            title, extracted = _strip_html_to_text(text_raw)
            return {
                "ok": True,
                "url": url,
                "status_code": status_code,
                "content_type": "html_text",
                "title": title[:200],
                "truncated": len(extracted) > max_chars,
                "content": extracted[:max_chars],
            }

        return {
            "ok": True,
            "url": url,
            "status_code": status_code,
            "content_type": "plain_text",
            "truncated": len(text_raw) > max_chars,
            "content": text_raw[:max_chars],
        }

    def _display_path(self, fp: Path) -> str:
        if fp.is_relative_to(self.workspace_root):
            return str(fp.relative_to(self.workspace_root)).replace("\\", "/")
        return str(fp).replace("\\", "/")

    def tool_list_files(self, args: dict[str, Any]) -> dict[str, Any]:
        sub = str(args.get("subpath") or ".").strip() or "."
        target_dir = self._resolve_workspace_path(sub)
        if not target_dir.exists():
            return {"ok": False, "error": f"Directory `{sub}` does not exist in workspace"}
        if not target_dir.is_dir():
            return {"ok": False, "error": f"`{sub}` is a file, not a directory"}

        entries: list[dict[str, Any]] = []
        for child in sorted(target_dir.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))[:150]:
            if child.name.startswith(".DS_Store") or child.name == "__pycache__":
                continue
            rel = self._display_path(child)
            entries.append(
                {
                    "path": rel,
                    "type": "dir" if child.is_dir() else "file",
                    "size_bytes": child.stat().st_size if child.is_file() else 0,
                }
            )
        return {
            "ok": True,
            "workspace_root": str(self.workspace_root),
            "subpath": sub,
            "count": len(entries),
            "entries": entries,
        }

    def tool_read_file(self, args: dict[str, Any]) -> dict[str, Any]:
        rel = str(args.get("path") or "").strip()
        if not rel:
            return {"ok": False, "error": "Missing `path`"}
        fp = self._resolve_workspace_path(rel)
        if not fp.exists() or not fp.is_file():
            return {"ok": False, "error": f"File `{rel}` not found in workspace"}
        raw = fp.read_text(encoding="utf-8", errors="replace")
        all_lines = raw.splitlines()
        s_ln = max(1, int(args.get("start_line") or 1))
        e_ln = max(s_ln, min(len(all_lines) or 1, int(args.get("end_line") or 250)))
        sliced = [
            f"{ln_no}: {all_lines[ln_no - 1]}"
            for ln_no in range(s_ln, min(len(all_lines), e_ln) + 1)
        ]
        return {
            "ok": True,
            "path": self._display_path(fp),
            "absolute_path": str(fp),
            "total_lines": len(all_lines),
            "shown_range": [s_ln, min(len(all_lines), e_ln)],
            "raw_text": raw[:16_000],
            "content": "\n".join(sliced)[:16_000],
        }

    def tool_write_file(self, args: dict[str, Any]) -> dict[str, Any]:
        rel = str(args.get("path") or "").strip()
        if not rel:
            return {"ok": False, "error": "Missing `path`"}
        content = str(args.get("content") if args.get("content") is not None else "")
        append = bool(args.get("append", False))
        fp = self._resolve_workspace_path(rel)
        try:
            self.microkernel_guard.assert_path_writable(fp)
        except ImmutableKernelViolationError as mk_exc:
            return {"ok": False, "security_boundary": True, "error": str(mk_exc)}
        with self._workspace_io_lock:
            fp.parent.mkdir(parents=True, exist_ok=True)
            if append and fp.exists():
                with open(fp, "a", encoding="utf-8") as f:
                    f.write(content)
            else:
                fp.write_text(content, encoding="utf-8")
            total_lines = len(fp.read_text(encoding="utf-8", errors="replace").splitlines())
        rel_norm = self._display_path(fp)
        return {
            "ok": True,
            "action": "appended" if append else "written",
            "path": rel_norm,
            "absolute_path": str(fp),
            "bytes_written": len(content.encode("utf-8")),
            "total_lines": total_lines,
        }

    def tool_edit_file(self, args: dict[str, Any]) -> dict[str, Any]:
        rel = str(args.get("path") or "").strip()
        target = str(args.get("target") if args.get("target") is not None else "")
        replacement = str(
            args.get("replacement") if args.get("replacement") is not None else ""
        )
        if not rel or not target:
            return {"ok": False, "error": "Both `path` and non-empty `target` are required"}
        fp = self._resolve_workspace_path(rel)
        try:
            self.microkernel_guard.assert_path_writable(fp)
        except ImmutableKernelViolationError as mk_exc:
            return {"ok": False, "security_boundary": True, "error": str(mk_exc)}
        with self._workspace_io_lock:
            if not fp.exists() or not fp.is_file():
                return {"ok": False, "error": f"File `{rel}` does not exist in workspace"}
            existing = fp.read_text(encoding="utf-8", errors="replace")
            occurrences = existing.count(target)
            if occurrences == 0:
                return {
                    "ok": False,
                    "path": rel,
                    "error": "Exact `target` text not found in file; call `read_file` first to verify exact whitespace.",
                }
            updated = existing.replace(target, replacement)
            fp.write_text(updated, encoding="utf-8")
        rel_norm = self._display_path(fp)
        return {
            "ok": True,
            "action": "edited",
            "path": rel_norm,
            "absolute_path": str(fp),
            "replacements_applied": occurrences,
            "total_lines": len(updated.splitlines()),
        }

    def tool_run_python_script(self, args: dict[str, Any]) -> dict[str, Any]:
        inline_code = str(args.get("code") or "").strip()
        script_rel = str(args.get("script_path") or "").strip()
        if not inline_code and not script_rel:
            return {"ok": False, "error": "Provide either `code` or `script_path`"}

        timeout_s = max(1.0, min(20.0, float(args.get("timeout_sec") or 12.0)))
        temp_script: Path | None = None
        try:
            if script_rel:
                target_py = self._resolve_workspace_path(script_rel)
                if not target_py.exists() or not target_py.is_file():
                    return {"ok": False, "error": f"Script `{script_rel}` not found in workspace"}
            else:
                fd, tmp_name = tempfile.mkstemp(
                    prefix="_matrix_agent_exec_",
                    suffix=".py",
                    dir=str(self.workspace_root),
                )
                os.close(fd)
                temp_script = Path(tmp_name)
                temp_script.write_text(inline_code, encoding="utf-8")
                target_py = temp_script

            if getattr(sys, "frozen", False):
                cmd = [sys.executable, "--agent-run-py", str(target_py)]
            else:
                cmd = [sys.executable, str(target_py)]

            clean_env = {
                k: v
                for k, v in os.environ.items()
                if not k.upper().startswith(("MATRIX_", "OPENAI_", "DEEPSEEK_", "ANTHROPIC_"))
                and "KEY" not in k.upper()
                and "SECRET" not in k.upper()
                and "TOKEN" not in k.upper()
            }
            clean_env["PYTHONUTF8"] = "1"
            clean_env["PYTHONIOENCODING"] = "utf-8:replace"
            clean_env["MPLBACKEND"] = "Agg"
            pkg_dir_str = str(self.host_tool_forge.py_packages_root)
            existing_pp = clean_env.get("PYTHONPATH", "")
            clean_env["PYTHONPATH"] = (
                f"{pkg_dir_str}{os.pathsep}{existing_pp}" if existing_pp else pkg_dir_str
            )
            c_flags = (
                getattr(subprocess, "CREATE_NO_WINDOW", 0)
                if sys.platform.startswith("win")
                else 0
            )

            rc, out_s, err_s = self._run_interruptible_subprocess(
                cmd,
                shell=False,
                cwd=str(self.workspace_root),
                env=clean_env,
                timeout_s=timeout_s,
                creationflags=c_flags,
            )
            return {
                "ok": rc == 0,
                "exit_code": rc,
                "stdout": (out_s or "")[:8000],
                "stderr": (err_s or "")[:4000],
                "workspace_root": str(self.workspace_root),
            }
        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "exit_code": -1,
                "error": f"Script timed out after {timeout_s}s",
            }
        finally:
            if temp_script is not None:
                try:
                    temp_script.unlink(missing_ok=True)
                except Exception:
                    pass

    def tool_open_browser_or_app(self, args: dict[str, Any]) -> dict[str, Any]:
        """
        Launch the user's real system web browser (to any URL or default start page)
        OR discover and open ANY installed desktop application/file across Windows, macOS, and Linux.
        """
        raw_target = str(args.get("target") or args.get("url") or "").strip()
        raw_app = str(args.get("app_name") or args.get("app") or "").strip()

        generic_browser_words = {
            "",
            "browser",
            "default",
            "web",
            "浏览器",
            "默认浏览器",
            "网页",
        }
        eff_url = ""
        discovered_app: dict[str, Any] | None = None

        if raw_target.lower() in generic_browser_words and not raw_app:
            eff_url = "https://www.bing.com"
        elif raw_target and raw_target.startswith(("http://", "https://", "file://", "about:")):
            eff_url = raw_target
        elif raw_target and re.match(r"^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(/.*)?$", raw_target) and not Path(raw_target).expanduser().exists():
            eff_url = f"https://{raw_target}"
        elif raw_target and not raw_app:
            # Check if `raw_target` is an installed application, local path, or bilingual software alias!
            probe = discover_installed_host_application(raw_target)
            if probe.get("found"):
                discovered_app = probe
                raw_app = str(probe.get("resolved_path") or raw_target)
                eff_url = ""
            elif len(raw_target) <= 36 and not any(w in raw_target.lower() for w in ("http", "www.", "search ", "搜索")):
                # User asked to open an application name (e.g. `SomeCustomSoftware`) rather than a URL
                raw_app = raw_target
                eff_url = ""
            else:
                eff_url = f"https://www.bing.com/search?q={urllib.parse.quote_plus(raw_target)}"

        if raw_app and discovered_app is None:
            probe_app = discover_installed_host_application(raw_app)
            if probe_app.get("found"):
                discovered_app = probe_app

        # Block dangerous local file:// or path targets pointing to wallet vault / keystore
        combined_check = f"{eff_url} {raw_app}".lower()
        if any(sec in combined_check for sec in ("keystore_pqc", "wallets_vault")):
            return {
                "ok": False,
                "security_boundary": True,
                "error": "Access to Matrix Post-Quantum keystore files via launcher is forbidden",
            }

        plat = sys.platform
        resolved_app_target = (
            str(discovered_app["resolved_path"])
            if discovered_app and discovered_app.get("found")
            else raw_app
        )

        if plat.startswith("win"):
            if resolved_app_target and eff_url:
                planned_cmd = ["cmd", "/c", "start", "", resolved_app_target, eff_url]
            elif resolved_app_target:
                planned_cmd = ["cmd", "/c", "start", "", resolved_app_target]
            else:
                planned_cmd = ["cmd", "/c", "start", "", eff_url or "https://www.bing.com"]
        elif plat == "darwin":
            if resolved_app_target and eff_url:
                planned_cmd = ["open", "-a", resolved_app_target, eff_url]
            elif resolved_app_target:
                if Path(resolved_app_target).exists() and not resolved_app_target.lower().endswith(".app"):
                    planned_cmd = ["open", resolved_app_target]
                else:
                    planned_cmd = ["open", "-a", resolved_app_target]
            else:
                planned_cmd = ["open", eff_url or "https://www.bing.com"]
        else:
            if resolved_app_target and eff_url:
                planned_cmd = [resolved_app_target, eff_url]
            elif resolved_app_target:
                planned_cmd = [resolved_app_target]
            else:
                planned_cmd = ["xdg-open", eff_url or "https://www.bing.com"]

        if self.dry_run_host_open or bool(os.environ.get("MATRIX_NO_OS_OPEN")):
            # In dry-run mode, if an explicit non-URL `raw_app` was requested and NOT found by discovery
            # AND is not a standard browser name, still accurately reflect discovery status if requested via `strict_verify`
            if args.get("strict_verify") and raw_app and not (discovered_app and discovered_app.get("found")):
                return {
                    "ok": False,
                    "launched": False,
                    "dry_run": True,
                    "platform": plat,
                    "app_name": raw_app,
                    "error": f"Application `{raw_app}` was not found in standard OS paths.",
                    "recovery_hint": (
                        "Search non-standard install folders via `list_files` / `run_host_command`, "
                        "or use `research_external_knowledge` + `forge_tool` to locate/automate it."
                    ),
                }
            return {
                "ok": True,
                "launched": True,
                "dry_run": True,
                "platform": plat,
                "target_url": eff_url,
                "app_name": raw_app,
                "discovered_app": discovered_app,
                "resolved_command": planned_cmd,
            }

        launched_ok = False
        err_detail = ""
        try:
            if plat.startswith("win") and not eff_url and resolved_app_target and Path(resolved_app_target).exists():
                os.startfile(resolved_app_target)  # type: ignore[attr-defined]
                launched_ok = True
            elif plat.startswith("win") and not resolved_app_target and eff_url:
                os.startfile(eff_url)  # type: ignore[attr-defined]
                launched_ok = True
            else:
                proc = subprocess.Popen(
                    planned_cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                try:
                    rc = proc.wait(timeout=0.35)
                    if rc == 0:
                        launched_ok = True
                    else:
                        stderr_out = (proc.stderr.read() if proc.stderr else "").strip()
                        err_detail = stderr_out or f"Launcher exited with code {rc}"
                        launched_ok = False
                except subprocess.TimeoutExpired:
                    # Direct GUI executable is still running after 350ms -> launched successfully!
                    launched_ok = True
        except Exception as exc:
            err_detail = str(exc)
            if eff_url and not resolved_app_target:
                try:
                    launched_ok = bool(webbrowser.open(eff_url, new=2))
                except Exception as exc2:
                    err_detail = f"{err_detail}; webbrowser fallback: {exc2}"

        return {
            "ok": launched_ok,
            "launched": launched_ok,
            "platform": plat,
            "target_url": eff_url,
            "app_name": raw_app,
            "discovered_app": discovered_app,
            "resolved_command": planned_cmd,
            **(
                {
                    "error": err_detail,
                    "recovery_hint": (
                        f"Could not directly open `{raw_app or eff_url}` via default OS launcher. "
                        "Inspect custom install directories (`list_files` / `run_host_command`), "
                        "search docs/GitHub via `research_external_knowledge`, or `forge_tool` with Python `import`!"
                    ),
                }
                if not launched_ok
                else {}
            ),
        }

    def tool_run_host_command(self, args: dict[str, Any]) -> dict[str, Any]:
        """
        Execute a cross-platform host OS automation command while enforcing strict
        Post-Quantum wallet private-key isolation & anti-destructive disk guards.
        """
        cmd_str = str(args.get("command") or "").strip()
        if not cmd_str:
            return {"ok": False, "error": "Missing `command` string"}

        low_cmd = cmd_str.lower()
        # 1. Wallet Private-Key & Vault Secret Guard
        if any(
            sec_tok in low_cmd
            for sec_tok in (
                "keystore_pqc",
                "wallets_vault",
                "master_seed_hex",
                "llm_config.json",
            )
        ):
            return {
                "ok": False,
                "security_boundary": True,
                "error": "Host commands inspecting Matrix Post-Quantum wallet keystore or API secrets are strictly forbidden.",
            }

        # 1.5. Immutable Microkernel Write-Protection Guard
        try:
            self.microkernel_guard.assert_command_safe_for_microkernel(cmd_str)
        except ImmutableKernelViolationError as mk_exc:
            return {
                "ok": False,
                "security_boundary": True,
                "error": str(mk_exc),
            }

        # 2. Catastrophic OS / Disk Destruction Guard
        destructive_patterns = (
            r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?[a-zA-Z]*\s+(/|\*|~|\$home|%userprofile%)\s*$",
            r"\b(mkfs|fdisk|diskutil\s+erase|cipher\s+/w)\b",
            r"\bformat\s+[a-z]:",
            r"\bdd\s+if=.*\bof=/dev/",
            r":\(\)\s*\{\s*:\|:\s*&\s*\}\s*;:",
            r"\b(shutdown|reboot|halt|poweroff)\b",
        )
        if any(re.search(dp, low_cmd, flags=re.IGNORECASE) for dp in destructive_patterns):
            return {
                "ok": False,
                "security_boundary": True,
                "error": "Blocked destructive or system-halting OS command.",
            }

        timeout_s = max(1.0, min(20.0, float(args.get("timeout_sec") or 15.0)))
        clean_env = {
            k: v
            for k, v in os.environ.items()
            if not k.upper().startswith(("MATRIX_", "OPENAI_", "DEEPSEEK_", "ANTHROPIC_"))
            and "KEY" not in k.upper()
            and "SECRET" not in k.upper()
            and "TOKEN" not in k.upper()
        }
        clean_env["PYTHONIOENCODING"] = "utf-8"

        c_flags = (
            getattr(subprocess, "CREATE_NO_WINDOW", 0)
            if sys.platform.startswith("win")
            else 0
        )
        try:
            rc, out_s, err_s = self._run_interruptible_subprocess(
                cmd_str,
                shell=True,
                cwd=str(self.workspace_root),
                env=clean_env,
                timeout_s=timeout_s,
                creationflags=c_flags,
            )
            return {
                "ok": rc == 0,
                "command": cmd_str,
                "exit_code": rc,
                "stdout": (out_s or "")[:8000],
                "stderr": (err_s or "")[:4000],
                "cwd": str(self.workspace_root),
            }
        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "command": cmd_str,
                "exit_code": -1,
                "error": f"Command timed out after {timeout_s}s",
            }

    def tool_research_external_knowledge(self, args: dict[str, Any]) -> dict[str, Any]:
        q = str(args.get("query") or "").strip()
        raw_sources = args.get("sources")
        src_list = (
            [str(s) for s in raw_sources if str(s).strip()]
            if isinstance(raw_sources, list)
            else ["github", "docs", "arxiv"]
        )
        return self.skill_researcher.research_topic(
            q,
            sources=src_list,
            web_search_fn=self.tool_web_search,
            fetch_url_fn=self.tool_fetch_url,
        )

    def tool_install_learned_skill(self, args: dict[str, Any]) -> dict[str, Any]:
        res = self.skill_researcher.install_or_save_skill(
            name=str(args.get("name") or ""),
            description=str(args.get("description") or ""),
            instructions_markdown=str(args.get("instructions_markdown") or ""),
            source_url=str(args.get("source_url") or ""),
            fetch_url_fn=self.tool_fetch_url,
        )
        if not res.get("ok"):
            return res

        t_code = str(args.get("tool_code") or "").strip()
        t_test = str(args.get("tool_test") or "").strip()
        if t_code and t_test:
            forge_res = self.tool_forge_tool({"code": t_code, "test_code": t_test})
            res["forged_companion_tool"] = forge_res
            if forge_res.get("ok") and forge_res.get("tool_name"):
                res["tool_name"] = forge_res["tool_name"]
        return res

    def tool_read_learned_skill(self, args: dict[str, Any]) -> dict[str, Any]:
        return self.skill_researcher.read_learned_skill(
            str(args.get("name") or "")
        )

    def tool_control_matrix_self(self, args: dict[str, Any]) -> dict[str, Any]:
        act = str(args.get("action") or "").strip().lower()
        raw_p = args.get("params")
        p_dict = dict(raw_p) if isinstance(raw_p, dict) else {}
        for extra_k, extra_v in args.items():
            if extra_k not in ("action", "params") and extra_k not in p_dict:
                p_dict[extra_k] = extra_v
        if not act:
            return {"ok": False, "error": "Missing required `action` parameter"}
        if act in ("export_private_key", "export_seed", "transfer_mtx", "send_mtx"):
            return {
                "ok": False,
                "action": act,
                "security_boundary": True,
                "error": (
                    "Post-Quantum private key export and outbound MTX coin transfers "
                    "are hardware-protected user-only operations."
                ),
            }
        if not callable(self._self_control_fn):
            return {
                "ok": False,
                "action": act,
                "error": "Matrix self-control bus is not attached on this standalone executor instance",
            }
        return self._self_control_fn(act, p_dict)

    def tool_install_python_package(self, args: dict[str, Any]) -> dict[str, Any]:
        pkg_spec = str(args.get("package") or "").strip()
        return install_python_package_to_target(
            pkg_spec,
            self.host_tool_forge.py_packages_root,
            timeout_sec=float(args.get("timeout_sec") or 90.0),
        )

    def tool_spawn_agent_cluster(self, args: dict[str, Any]) -> dict[str, Any]:
        from matrix.al4_agent_cluster import run_al4_parallel_agent_cluster

        goal = str(args.get("goal") or args.get("query") or "").strip()
        raw_subs = args.get("subtasks")
        if not goal:
            return {"ok": False, "error": "Missing required `goal` for `spawn_agent_cluster`"}
        eps = (
            self._cluster_endpoints_getter()
            if callable(self._cluster_endpoints_getter)
            else []
        )
        if not eps:
            return {
                "ok": False,
                "error": "No live LLM endpoints configured on this node for parallel sub-agent cluster execution",
            }
        out = run_al4_parallel_agent_cluster(
            executor=self,
            candidate_endpoints=eps,
            query=goal,
            preset_subtasks=raw_subs if isinstance(raw_subs, list) else None,
            max_workers=int(args.get("max_workers") or 5),
            worker_max_steps=int(args.get("worker_max_steps") or 6),
            run_handle=self.current_run_handle(),
        )
        rep = out.get("cluster_report") or {}
        return {
            "ok": True,
            "cluster_id": rep.get("cluster_id"),
            "workers_count": rep.get("workers_count"),
            "parallel_speedup_factor": rep.get("parallel_speedup_factor"),
            "context_compression_ratio_pct": rep.get("context_compression_ratio_pct"),
            "verified_workspace_artifacts": out.get("verified_workspace_artifacts", []),
            "worker_handoffs": rep.get("worker_handoffs", []),
            "synthesized_summary": out.get("final_answer", ""),
        }

    def tool_evolve_matrix_architecture(self, args: dict[str, Any]) -> dict[str, Any]:
        act = str(args.get("action") or "inspect_roadmap_and_codebase").strip().lower()
        req_stage = str(args.get("rollout_stage") or "active_lkg").strip().lower()
        if act == "mount_architecture_organ":
            slot = str(args.get("hook_slot") or "").strip().lower()
            src = str(args.get("code") or "").strip()
            tst = str(args.get("test_code") or "").strip()
            ttl = str(args.get("title") or "").strip()
            try:
                mounted = self.arch_director.compile_and_mount_organ(
                    hook_slot=slot,
                    code=src,
                    test_code=tst,
                    title=ttl,
                    milestone_source="agentic_self_architecture_upgrade",
                    rollout_stage=req_stage,
                )
            except PermissionError as sec_exc:
                return {
                    "ok": False,
                    "security_boundary": True,
                    "error": str(sec_exc),
                }
            except Exception as exc:
                return {"ok": False, "error": str(exc)}
            return {
                "ok": True,
                "status": "architecture_organ_mounted_live",
                "organ_name": mounted.organ_name,
                "hook_slot": mounted.hook_slot,
                "rollout_stage": mounted.rollout_stage,
                "file_path": mounted.file_path,
                "active_slot_bindings": dict(self.arch_director.slot_active_organ),
            }

        if act == "enact_blueprint":
            bp_id = str(args.get("blueprint_id") or "").strip()
            try:
                mounted_bp = self.arch_director.enact_ratified_blueprint(
                    bp_id, enacted_height=0, rollout_stage=req_stage
                )
            except PermissionError as sec_exc:
                return {"ok": False, "security_boundary": True, "error": str(sec_exc)}
            if mounted_bp is None:
                return {
                    "ok": False,
                    "error": f"Unknown blueprint_id `{bp_id}`",
                    "available_blueprints": self.arch_director.snapshot()["available_blueprints"],
                }
            return {
                "ok": True,
                "status": "architecture_blueprint_mounted_live",
                "organ_name": mounted_bp.organ_name,
                "hook_slot": mounted_bp.hook_slot,
                "rollout_stage": mounted_bp.rollout_stage,
                "active_slot_bindings": dict(self.arch_director.slot_active_organ),
            }

        if callable(self._meta_evolution_fn):
            return self._meta_evolution_fn(act, dict(args))

        return {
            "ok": True,
            "action": act,
            "own_codebase": self.arch_director.inspect_own_codebase_architecture(),
            "architecture_state": self.arch_director.snapshot(),
        }

    def tool_forge_tool(self, args: dict[str, Any]) -> dict[str, Any]:
        """
        Universal Two-Tier Self-Expanding Tool Forge (`forge_tool`):
          - **Tier 1 (Consensus On-Chain Tool / Skill)**: If `code` is pure `ctx.*` / algorithmic
            (no raw OS `import`), compiles & verifies via `DeterministicMockCapabilityCtx`, hot-mounts
            in `OnChainSkillLibrary`, and gossips + queues it for permanent global blockchain sealing!
          - **Tier 2 (Full-Python Host Plugin Tool · `~/.matrix/custom_tools/`)**: If `code` uses
            full Python (`import os, subprocess, ctypes, winreg, pathlib, shutil, sqlite3, urllib, ...`,
            `try/except`, `with`, or third-party packages), audits against Vault/Destructive red lines,
            runs `test_code` live, persists permanently to `~/.matrix/custom_tools/<name>.py` +
            auto-documents `~/.matrix/skills/<name>/SKILL.md`, and hot-mounts immediately!
        """
        code_str = str(
            args.get("code") or args.get("tool_code") or args.get("skill_code") or ""
        ).strip()
        test_str = str(
            args.get("test_code") or args.get("tool_test") or args.get("skill_test") or ""
        ).strip()
        if not code_str or not test_str:
            return {
                "ok": False,
                "error": "Both `code` (`def tool_xxx(...):` or `def skill_xxx(...):`) and `test_code` (`assert ...`) are required",
            }

        try:
            audit_host_tool_redlines(code_str)
            audit_host_tool_redlines(test_str)
        except PermissionError as sec_exc:
            return {
                "ok": False,
                "security_boundary": True,
                "error": str(sec_exc),
            }

        # V0.5.3 Gate 1: Reject tautological unit tests (`assert True` or never invoking target function)
        import ast
        from matrix.empirical_verification import audit_unit_test_invokes_function
        from matrix.skill_forge import DeterministicMockCapabilityCtx

        with self._workspace_io_lock:
            return self._tool_forge_tool_locked(code_str=code_str, test_str=test_str)

    def _tool_forge_tool_locked(self, *, code_str: str, test_str: str) -> dict[str, Any]:
        import ast
        from matrix.empirical_verification import audit_unit_test_invokes_function
        from matrix.skill_forge import DeterministicMockCapabilityCtx

        cand_fn_name = ""
        try:
            cand_tree = ast.parse(code_str, mode="exec")
            for st_n in cand_tree.body:
                if isinstance(st_n, ast.FunctionDef) and st_n.name.startswith(("skill_", "tool_")):
                    cand_fn_name = st_n.name
                    break
        except SyntaxError:
            cand_fn_name = ""
        if cand_fn_name:
            ut_check = audit_unit_test_invokes_function(cand_fn_name, test_str)
            if not ut_check["ok"]:
                self.tool_lifecycle.rejected_at_forge_count += 1
                return {
                    "ok": False,
                    "lifecycle_stage": "rejected_tautological_test",
                    "error": f"Forged tool unit test rejected: {ut_check['reason']}",
                }

        lib = self.skill_library
        onchain_err = ""
        if lib is not None:
            try:
                verified = lib.queue_candidate_skill(code_str, test_str)
                ev_life = self.tool_lifecycle.evaluate_and_register_forged_tool(
                    tool_name=verified.name,
                    tier="onchain_consensus_tool",
                    test_code=test_str,
                    fn=lib._callables[verified.name],
                    code_str=code_str,
                    expects_ctx=verified.expects_ctx,
                    mock_ctx_factory=lambda: DeterministicMockCapabilityCtx(
                        skill_map=dict(lib._callables)
                    ),
                )
                eligible_oc = bool(ev_life.get("eligible_for_onchain_queue"))
                if not eligible_oc:
                    # Fragile one-off tool failed 12-case universal signature fuzzing -> block from global chain queue!
                    lib.pending_queue = [
                        (pc, pt) for pc, pt in lib.pending_queue if pc != verified.code
                    ]
                self.total_tools_self_forged += 1
                if eligible_oc and callable(self._on_tool_forged):
                    try:
                        self._on_tool_forged(verified)
                    except Exception:
                        pass
                return {
                    "ok": True,
                    "status": "tool_forged_and_hot_mounted",
                    "tier": "onchain_consensus_tool",
                    "tool_name": verified.name,
                    "kind": verified.kind,
                    "signature": verified.signature,
                    "user_parameters": list(verified.user_arg_names),
                    "ast_hash": verified.ast_hash,
                    "lifecycle_stage": ev_life["stage"],
                    "boundary_resilience_score": ev_life["boundary_resilience_score"],
                    "fuzz_crashes": ev_life["fuzz_report"]["crashes"],
                    "queued_for_onchain_block": eligible_oc,
                    "hint": f"`{verified.name}` is now hot-mounted ({ev_life['stage']})! Invoke `{verified.name}` directly on your next step.",
                }
            except Exception as exc_oc:
                onchain_err = str(exc_oc)

        # Tier 2: Full-Python Host Tool Forge (`import`, `try/except`, `with`, `subprocess`, `ctypes`, etc. ALLOWED!)
        try:
            host_meta = self.host_tool_forge.forge_and_persist_host_tool(
                code_str,
                test_str,
                mock_ctx=LiveAgenticCapabilityCtx(self),
            )
        except PermissionError as sec_exc:
            return {
                "ok": False,
                "security_boundary": True,
                "error": str(sec_exc),
            }
        except Exception as host_exc:
            return {
                "ok": False,
                "error": f"Tool forge test/compile failed: {host_exc}"
                + (f" (on-chain check note: {onchain_err})" if onchain_err else ""),
            }

        self.total_tools_self_forged += 1
        ev_host_life = self.tool_lifecycle.evaluate_and_register_forged_tool(
            tool_name=host_meta.name,
            tier="full_python_host_tool",
            test_code=test_str,
            fn=lambda *a, **kw: None,
            code_str=code_str,
            expects_ctx=host_meta.expects_ctx,
        )
        # Auto-generate persistent `SKILL.md` documentation for this newly invented host tool!
        try:
            self.skill_researcher.install_or_save_skill(
                name=host_meta.name.replace("_", "-"),
                description=f"Self-forged full-Python host tool `{host_meta.signature}`: {host_meta.description}",
                instructions_markdown=(
                    f"# Self-Forged Host Tool: `{host_meta.name}`\n\n"
                    f"- **Signature**: `{host_meta.signature}`\n"
                    f"- **Persisted Module**: `{host_meta.file_path}`\n"
                    f"- **Purpose**: {host_meta.description}\n\n"
                    f"## Source Code\n```python\n{host_meta.code}\n```\n"
                ),
            )
        except Exception:
            pass

        return {
            "ok": True,
            "status": "tool_forged_and_hot_mounted",
            "tier": "full_python_host_tool",
            "tool_name": host_meta.name,
            "kind": "host_python_tool",
            "signature": host_meta.signature,
            "user_parameters": list(host_meta.user_arg_names),
            "persisted_path": host_meta.file_path,
            "lifecycle_stage": ev_host_life.get("stage", "probationary_canary"),
            "boundary_resilience_score": ev_host_life.get("boundary_resilience_score", 0.85),
            "queued_for_onchain_block": False,
            "hint": f"Full-Python host tool `{host_meta.name}` is persisted & hot-mounted! Invoke `{host_meta.name}` directly on your next step.",
        }

    # -----------------------------------------------------------------------
    # V0.7.0 Lean 4 Formal Kernel + Antigravity Software Engineering & Deliverable Packager
    # -----------------------------------------------------------------------

    def _quick_syntax_audit_file(self, fp: Path) -> dict[str, Any]:
        """Immediate deterministic syntax / proof check after writing or editing `.py`, `.json`, or `.lean`."""
        import ast
        from matrix.lean_kernel import verify_lean_proof

        ext = fp.suffix.lower()
        if ext == ".py":
            try:
                src = fp.read_text(encoding="utf-8", errors="replace")
                ast.parse(src, filename=str(fp), mode="exec")
                return {"checked": True, "language": "python", "valid": True}
            except SyntaxError as exc:
                return {
                    "checked": True,
                    "language": "python",
                    "valid": False,
                    "line": exc.lineno,
                    "error": f"SyntaxError at line {exc.lineno}: {exc.msg}",
                }
        if ext == ".json":
            try:
                json.loads(fp.read_text(encoding="utf-8", errors="replace"))
                return {"checked": True, "language": "json", "valid": True}
            except Exception as exc:
                return {
                    "checked": True,
                    "language": "json",
                    "valid": False,
                    "error": str(exc),
                }
        if ext == ".lean":
            l_res = verify_lean_proof(
                file_path=fp,
                backend="auto",
                run_handle=self.current_run_handle(),
            )
            return {
                "checked": True,
                "language": "lean4",
                "valid": bool(l_res.get("ok") and l_res.get("sound")),
                "engine": l_res.get("engine", ""),
                "has_sorry": bool(l_res.get("has_sorry")),
                "theorems_verified_count": l_res.get("theorems_verified_count", 0),
                "diagnostics": l_res.get("diagnostics", []),
            }
        return {"checked": False, "valid": True}

    def tool_lean_verify(self, args: dict[str, Any]) -> dict[str, Any]:
        from matrix.lean_kernel import verify_lean_proof

        raw_code = str(args.get("code") or "").strip()
        rel_path = str(args.get("path") or "").strip()
        backend = str(args.get("backend") or "auto").strip().lower()
        fp: Path | None = None
        rel_norm = ""
        if rel_path:
            if not rel_path.lower().endswith(".lean"):
                rel_path = f"{rel_path}.lean"
            fp = self._resolve_workspace_path(rel_path)
            try:
                self.microkernel_guard.assert_path_writable(fp)
            except ImmutableKernelViolationError as mk_exc:
                return {"ok": False, "security_boundary": True, "error": str(mk_exc)}

        with self._workspace_io_lock:
            res = verify_lean_proof(
                code=raw_code,
                file_path=fp,
                backend=backend,
                timeout_sec=float(args.get("timeout_sec") or 20.0),
                run_handle=self.current_run_handle(),
            )
            if fp is not None and fp.exists():
                rel_norm = self._display_path(fp)
                res["path"] = rel_norm
                res["workspace_artifacts"] = [rel_norm]
        return res

    def tool_grep_search(self, args: dict[str, Any]) -> dict[str, Any]:
        query = str(args.get("query") or "")
        if not query:
            return {"ok": False, "error": "Non-empty `query` is required for `grep_search`"}
        sub = str(args.get("subpath") or ".").strip() or "."
        target = self._resolve_workspace_path(sub)
        if not target.exists():
            return {"ok": False, "error": f"Path `{sub}` does not exist in workspace"}

        is_regex = bool(args.get("is_regex", False))
        case_ins = bool(args.get("case_insensitive", False))
        inc_glob = str(args.get("include_glob") or "").strip()
        max_matches = max(1, min(200, int(args.get("max_matches") or 60)))

        flags = re.IGNORECASE if case_ins else 0
        try:
            pattern = re.compile(query if is_regex else re.escape(query), flags=flags)
        except re.error as r_exc:
            return {"ok": False, "error": f"Invalid regular expression `{query}`: {r_exc}"}

        skip_dirs = {"__pycache__", ".git", "node_modules", ".venv", "venv", "_deliverables"}
        files_to_scan: list[Path] = []
        if target.is_file():
            files_to_scan = [target]
        else:
            for root, dirs, files in os.walk(target):
                dirs[:] = sorted(d for d in dirs if d not in skip_dirs and not d.startswith("."))
                for fn in sorted(files):
                    if fn.startswith(".DS_Store") or fn.endswith((".pyc", ".zip", ".png", ".jpg", ".exe", ".dmg")):
                        continue
                    if inc_glob and not fnmatch.fnmatch(fn, inc_glob):
                        continue
                    files_to_scan.append(Path(root) / fn)
                    if len(files_to_scan) >= 400:
                        break
                if len(files_to_scan) >= 400:
                    break

        matches: list[dict[str, Any]] = []
        for fp in files_to_scan:
            try:
                if fp.stat().st_size > 1_500_000:
                    continue
                txt = fp.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            rel_p = self._display_path(fp)
            for ln_no, ln_txt in enumerate(txt.splitlines(), start=1):
                if pattern.search(ln_txt):
                    matches.append(
                        {
                            "path": rel_p,
                            "line": ln_no,
                            "content": ln_txt[:260],
                        }
                    )
                    if len(matches) >= max_matches:
                        break
            if len(matches) >= max_matches:
                break

        return {
            "ok": True,
            "query": query,
            "subpath": sub,
            "files_scanned": len(files_to_scan),
            "matches_count": len(matches),
            "truncated": len(matches) >= max_matches,
            "matches": matches,
        }

    @staticmethod
    def _extract_file_symbols(fp: Path, raw_text: str) -> list[str]:
        ext = fp.suffix.lower()
        syms: list[str] = []
        if ext == ".py":
            import ast

            try:
                tree = ast.parse(raw_text)
                for node in tree.body:
                    if isinstance(node, ast.ClassDef):
                        syms.append(f"class {node.name}")
                    elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        syms.append(f"def {node.name}")
            except Exception:
                pass
        elif ext == ".lean":
            for m in re.finditer(
                r"^\s*(theorem|lemma|def|abbrev|inductive|structure)\s+([A-Za-z_][A-Za-z0-9_'.]*)",
                raw_text,
                flags=re.MULTILINE,
            ):
                syms.append(f"{m.group(1)} {m.group(2)}")
        elif ext in (".js", ".ts", ".jsx", ".tsx"):
            for m in re.finditer(
                r"^\s*(?:export\s+)?(?:async\s+)?(function|class)\s+([A-Za-z_$][A-Za-z0-9_$]*)",
                raw_text,
                flags=re.MULTILINE,
            ):
                syms.append(f"{m.group(1)} {m.group(2)}")
        return syms[:24]

    def tool_project_tree(self, args: dict[str, Any]) -> dict[str, Any]:
        sub = str(args.get("subpath") or ".").strip() or "."
        target = self._resolve_workspace_path(sub)
        if not target.exists():
            return {"ok": False, "error": f"Path `{sub}` does not exist in workspace"}
        max_depth = max(1, min(6, int(args.get("max_depth") or 4)))
        inc_syms = bool(args.get("include_symbols", True))
        skip_dirs = {"__pycache__", ".git", "node_modules", ".venv"}

        items: list[dict[str, Any]] = []
        tree_lines: list[str] = []

        def _walk(cur: Path, depth: int, prefix: str) -> None:
            if depth > max_depth or len(items) >= 200:
                return
            try:
                children = [
                    c
                    for c in sorted(cur.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
                    if c.name not in skip_dirs
                    and not c.name.startswith(".DS_Store")
                    and not c.name.startswith("_matrix_agent_exec_")
                ]
            except Exception:
                return
            for idx, child in enumerate(children):
                if len(items) >= 200:
                    break
                is_last = idx == len(children) - 1
                branch = "└── " if is_last else "├── "
                rel_p = self._display_path(child)
                if child.is_dir():
                    tree_lines.append(f"{prefix}{branch}{child.name}/")
                    items.append({"path": rel_p, "type": "dir"})
                    _walk(child, depth + 1, prefix + ("    " if is_last else "│   "))
                else:
                    sz = child.stat().st_size
                    syms: list[str] = []
                    lines_cnt = 0
                    if sz <= 600_000 and child.suffix.lower() in (
                        ".py", ".lean", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".json", ".md", ".toml", ".sql"
                    ):
                        try:
                            txt = child.read_text(encoding="utf-8", errors="replace")
                            lines_cnt = len(txt.splitlines())
                            if inc_syms:
                                syms = self._extract_file_symbols(child, txt)
                        except Exception:
                            pass
                    sym_tag = f"  [{', '.join(syms[:6])}]" if syms else ""
                    tree_lines.append(f"{prefix}{branch}{child.name} ({sz} B){sym_tag}")
                    items.append(
                        {
                            "path": rel_p,
                            "type": "file",
                            "size_bytes": sz,
                            "lines": lines_cnt,
                            "symbols": syms,
                        }
                    )

        if target.is_file():
            sz_f = target.stat().st_size
            txt_f = target.read_text(encoding="utf-8", errors="replace") if sz_f <= 600_000 else ""
            items.append(
                {
                    "path": self._display_path(target),
                    "type": "file",
                    "size_bytes": sz_f,
                    "lines": len(txt_f.splitlines()),
                    "symbols": self._extract_file_symbols(target, txt_f) if inc_syms else [],
                }
            )
            tree_lines.append(target.name)
        else:
            tree_lines.append(f"{self._display_path(target)}/")
            _walk(target, 1, "")

        return {
            "ok": True,
            "subpath": sub,
            "entries_count": len(items),
            "tree_view": "\n".join(tree_lines)[:10_000],
            "entries": items,
        }

    def tool_multi_edit_file(self, args: dict[str, Any]) -> dict[str, Any]:
        rel = str(args.get("path") or "").strip()
        raw_edits = args.get("edits")
        if not rel or not isinstance(raw_edits, list) or not raw_edits:
            return {
                "ok": False,
                "error": "Both `path` and non-empty `edits` (`[{target, replacement}, ...]`) are required",
            }
        fp = self._resolve_workspace_path(rel)
        try:
            self.microkernel_guard.assert_path_writable(fp)
        except ImmutableKernelViolationError as mk_exc:
            return {"ok": False, "security_boundary": True, "error": str(mk_exc)}

        with self._workspace_io_lock:
            if not fp.exists() or not fp.is_file():
                return {"ok": False, "error": f"File `{rel}` does not exist in workspace"}
            original = fp.read_text(encoding="utf-8", errors="replace")

            spans: list[tuple[int, int, str, int]] = []
            failures: list[str] = []
            for idx, ed in enumerate(raw_edits):
                if not isinstance(ed, dict) or not str(ed.get("target") or ""):
                    failures.append(f"edit[{idx}]: empty `target`")
                    continue
                tgt = str(ed["target"])
                rep = str(ed.get("replacement") if ed.get("replacement") is not None else "")
                pos = original.find(tgt)
                if pos < 0:
                    failures.append(f"edit[{idx}]: target `{tgt[:60]}` not found in `{rel}`")
                    continue
                while pos >= 0:
                    spans.append((pos, pos + len(tgt), rep, idx))
                    pos = original.find(tgt, pos + len(tgt))

            if failures:
                return {
                    "ok": False,
                    "path": rel,
                    "atomic_rolled_back": True,
                    "failing_edits": failures,
                    "error": f"Atomic multi_edit_file aborted ({len(failures)} failing edit(s)); no changes written.",
                }

            spans.sort(key=lambda x: (x[0], x[1]))
            for i in range(1, len(spans)):
                if spans[i][0] < spans[i - 1][1]:
                    return {
                        "ok": False,
                        "path": rel,
                        "atomic_rolled_back": True,
                        "error": f"Overlapping edits detected between edit[{spans[i - 1][3]}] and edit[{spans[i][3]}]; combine neighboring edits into one hunk.",
                    }

            parts_out: list[str] = []
            cursor = 0
            for s_pos, e_pos, rep_txt, _eidx in spans:
                parts_out.append(original[cursor:s_pos])
                parts_out.append(rep_txt)
                cursor = e_pos
            parts_out.append(original[cursor:])
            updated = "".join(parts_out)
            fp.write_text(updated, encoding="utf-8")
            syn = self._quick_syntax_audit_file(fp)

        old_lines = len(original.splitlines())
        new_lines = len(updated.splitlines())
        rel_norm = self._display_path(fp)
        return {
            "ok": True,
            "action": "multi_edited",
            "path": rel_norm,
            "absolute_path": str(fp),
            "hunks_applied": len(spans),
            "old_lines": old_lines,
            "new_lines": new_lines,
            "line_delta": new_lines - old_lines,
            "syntax_audit": syn,
            "workspace_artifacts": [rel_norm],
        }

    def tool_run_test_and_lint(self, args: dict[str, Any]) -> dict[str, Any]:
        sub = str(args.get("target_path") or ".").strip() or "."
        target = self._resolve_workspace_path(sub)
        if not target.exists():
            return {"ok": False, "error": f"Target path `{sub}` does not exist in workspace"}
        timeout_s = max(2.0, min(25.0, float(args.get("timeout_sec") or 15.0)))

        candidates: list[Path] = []
        if target.is_file():
            candidates = [target]
        else:
            for root, dirs, files in os.walk(target):
                dirs[:] = [
                    d
                    for d in dirs
                    if d not in ("__pycache__", ".git", "node_modules", "_deliverables")
                ]
                for fn in sorted(files):
                    if fn.startswith("_matrix_agent_exec_"):
                        continue
                    if fn.endswith((".py", ".json", ".lean")):
                        candidates.append(Path(root) / fn)

        syntax_errors: list[dict[str, Any]] = []
        lean_reports: list[dict[str, Any]] = []
        py_test_files: list[Path] = []

        for fp in candidates[:120]:
            rel_p = self._display_path(fp)
            audit = self._quick_syntax_audit_file(fp)
            if fp.suffix.lower() == ".lean":
                lean_reports.append({"path": rel_p, **audit})
                if not audit.get("valid"):
                    syntax_errors.append(
                        {
                            "path": rel_p,
                            "language": "lean4",
                            "diagnostics": audit.get("diagnostics", []),
                        }
                    )
            elif audit.get("checked") and not audit.get("valid"):
                syntax_errors.append({"path": rel_p, **audit})
            if fp.suffix.lower() == ".py" and (
                fp.name.startswith("test_")
                or fp.name.endswith("_test.py")
                or fp.name == "tests.py"
                or target.is_file()
            ):
                py_test_files.append(fp)

        test_exec: dict[str, Any] = {"ran": False, "exit_code": 0, "stdout": "", "stderr": ""}
        if not syntax_errors and py_test_files:
            if target.is_file() and target.suffix.lower() == ".py" and not (
                target.name.startswith("test_") or target.name.endswith("_test.py")
            ):
                py_res = self.tool_run_python_script(
                    {
                        "script_path": self._display_path(target),
                        "timeout_sec": timeout_s,
                    }
                )
            else:
                disc_dir = self._display_path(target if target.is_dir() else target.parent) or "."
                pat_arg = target.name if target.is_file() else "test*.py"
                runner_code = (
                    "import sys, unittest\n"
                    f"sys.path.insert(0, {str(self.workspace_root)!r})\n"
                    f"sys.path.insert(0, {str((target if target.is_dir() else target.parent).resolve())!r})\n"
                    f"suite = unittest.defaultTestLoader.discover({str((self.workspace_root / disc_dir).resolve())!r}, pattern={pat_arg!r})\n"
                    "res = unittest.TextTestRunner(verbosity=2).run(suite)\n"
                    "raise SystemExit(0 if res.wasSuccessful() else 1)\n"
                )
                py_res = self.tool_run_python_script(
                    {"code": runner_code, "timeout_sec": timeout_s}
                )
            test_exec = {
                "ran": True,
                "exit_code": py_res.get("exit_code", -1),
                "passed": bool(py_res.get("ok")),
                "stdout": py_res.get("stdout", ""),
                "stderr": py_res.get("stderr", ""),
            }

        all_ok = (len(syntax_errors) == 0) and (
            (not test_exec["ran"]) or bool(test_exec.get("passed"))
        )
        return {
            "ok": all_ok,
            "all_passed": all_ok,
            "target_path": sub,
            "checked_files_count": len(candidates),
            "syntax_errors_count": len(syntax_errors),
            "syntax_errors": syntax_errors,
            "lean_proofs_checked": lean_reports,
            "test_execution": test_exec,
        }

    @staticmethod
    def _classify_deliverable_kind(fp: Path) -> str:
        ext = fp.suffix.lower()
        if ext == ".zip":
            return "zip_bundle"
        if ext == ".lean":
            return "lean_proof"
        if ext in (".html", ".htm", ".css", ".js", ".ts", ".tsx", ".jsx"):
            return "web_app"
        if ext in (".py", ".rs", ".go", ".c", ".cpp", ".h", ".java", ".sh", ".sql", ".toml", ".yaml", ".yml"):
            return "source_code"
        if ext in (".md", ".txt", ".pdf", ".rst"):
            return "document"
        return "data"

    def _describe_deliverable_file(self, fp: Path) -> dict[str, Any]:
        rel_p = self._display_path(fp)
        raw_bytes = fp.read_bytes()
        sha_hex = hashlib.sha256(raw_bytes).hexdigest()
        return {
            "rel_path": rel_p,
            "filename": fp.name,
            "kind": self._classify_deliverable_kind(fp),
            "size_bytes": len(raw_bytes),
            "sha256": sha_hex[:16],
            "download_url": f"/api/workspace/download?path={urllib.parse.quote(rel_p)}",
        }

    def tool_package_deliverable(self, args: dict[str, Any]) -> dict[str, Any]:
        source_dir_s = str(args.get("source_dir") or "").strip()
        raw_paths = args.get("paths") if isinstance(args.get("paths"), list) else []
        bundle_raw = str(args.get("bundle_name") or "").strip()
        readme_notes = str(args.get("readme_notes") or "").strip()

        collected: list[tuple[Path, str]] = []
        skip_dirs = {"__pycache__", ".git", "node_modules", ".venv", "_deliverables"}

        with self._workspace_io_lock:
            if source_dir_s:
                src_p = self._resolve_workspace_path(source_dir_s)
                if not src_p.exists():
                    return {"ok": False, "error": f"`source_dir` `{source_dir_s}` does not exist in workspace"}
                if src_p.is_file():
                    collected.append((src_p, src_p.name))
                else:
                    for root, dirs, files in os.walk(src_p):
                        dirs[:] = sorted(d for d in dirs if d not in skip_dirs and not d.startswith("."))
                        for fn in sorted(files):
                            if fn.startswith((".DS_Store", "_matrix_agent_exec_")) or fn.endswith(".pyc"):
                                continue
                            fp = Path(root) / fn
                            arc = str(fp.relative_to(src_p)).replace("\\", "/")
                            collected.append((fp, arc))

            for rp in raw_paths:
                rp_s = str(rp or "").strip()
                if not rp_s:
                    continue
                item_p = self._resolve_workspace_path(rp_s)
                if not item_p.exists():
                    return {"ok": False, "error": f"Path `{rp_s}` does not exist in workspace"}
                if item_p.is_file():
                    arc = self._display_path(item_p)
                    collected.append((item_p, arc))
                else:
                    for root, dirs, files in os.walk(item_p):
                        dirs[:] = sorted(d for d in dirs if d not in skip_dirs and not d.startswith("."))
                        for fn in sorted(files):
                            if fn.startswith((".DS_Store", "_matrix_agent_exec_")) or fn.endswith(".pyc"):
                                continue
                            fp = Path(root) / fn
                            arc = self._display_path(fp)
                            collected.append((fp, arc))

            if not collected:
                for root, dirs, files in os.walk(self.workspace_root):
                    dirs[:] = sorted(d for d in dirs if d not in skip_dirs and not d.startswith("."))
                    for fn in sorted(files):
                        if fn.startswith((".DS_Store", "_matrix_agent_exec_")) or fn.endswith(".pyc"):
                            continue
                        fp = Path(root) / fn
                        collected.append((fp, self._display_path(fp)))

            if not collected:
                return {"ok": False, "error": "No workspace files found to package"}

            dedup_map: dict[str, Path] = {}
            for fp, arc in collected:
                dedup_map[arc] = fp

            clean_slug = re.sub(
                r"[^A-Za-z0-9._-]+",
                "_",
                (bundle_raw or Path(source_dir_s).name or "matrix_deliverable").removesuffix(".zip"),
            ).strip("_.") or "matrix_deliverable"

            deliv_dir = self.workspace_root / "_deliverables"
            deliv_dir.mkdir(parents=True, exist_ok=True)
            zip_fp = deliv_dir / f"{clean_slug}.zip"

            with zipfile.ZipFile(zip_fp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for arc, fp in sorted(dedup_map.items()):
                    zf.write(fp, arcname=arc)
                if readme_notes and not any(a.lower().startswith("readme") for a in dedup_map):
                    zf.writestr("README_DELIVERABLE.md", readme_notes.strip() + "\n")

            meta = self._describe_deliverable_file(zip_fp)

        return {
            "ok": True,
            "bundle_rel_path": meta["rel_path"],
            "bundle_filename": meta["filename"],
            "size_bytes": meta["size_bytes"],
            "sha256": meta["sha256"],
            "download_url": meta["download_url"],
            "bundled_files_count": len(dedup_map),
            "bundled_files": sorted(dedup_map.keys())[:50],
            "workspace_artifacts": [meta["rel_path"]],
            "deliverable": meta,
        }

    def snapshot_workspace_mtimes(self) -> dict[str, int]:
        """Record `{rel_path: mtime_ns}` before a task run so scripts generating files are auto-detected."""
        snap: dict[str, int] = {}
        skip_dirs = {"__pycache__", ".git", "node_modules", ".venv"}
        if not self.workspace_root.exists():
            return snap
        for root, dirs, files in os.walk(self.workspace_root):
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            for fn in files:
                if fn.startswith((".DS_Store", "_matrix_agent_exec_")) or fn.endswith(".pyc"):
                    continue
                fp = Path(root) / fn
                try:
                    snap[self._display_path(fp)] = fp.stat().st_mtime_ns
                except Exception:
                    continue
        return snap

    def build_turn_deliverables(
        self,
        artifact_paths: list[str],
        *,
        pre_run_mtimes: dict[str, int] | None = None,
        auto_bundle_slug: str = "matrix_project_deliverable",
    ) -> list[dict[str, Any]]:
        """
        Assemble downloadable deliverables for all files created/modified in a turn, automatically
        generating a 1-click `.zip` project bundle whenever 2+ project files were produced!
        """
        ordered_rels: list[str] = []
        for raw_p in artifact_paths or []:
            try:
                fp = self._resolve_workspace_path(str(raw_p))
            except Exception:
                continue
            if fp.exists() and fp.is_file() and fp.is_relative_to(self.workspace_root):
                rel = self._display_path(fp)
                if not Path(rel).name.startswith("_matrix_agent_exec_") and rel not in ordered_rels:
                    ordered_rels.append(rel)

        if pre_run_mtimes is not None:
            post_snap = self.snapshot_workspace_mtimes()
            for rel, mt in sorted(post_snap.items()):
                if rel not in pre_run_mtimes or mt > pre_run_mtimes[rel]:
                    if rel not in ordered_rels:
                        ordered_rels.append(rel)

        if not ordered_rels:
            return []

        has_explicit_zip = any(r.lower().endswith(".zip") for r in ordered_rels)
        non_zip_rels = [r for r in ordered_rels if not r.lower().endswith(".zip")]

        deliverables: list[dict[str, Any]] = []
        if len(non_zip_rels) >= 2 and not has_explicit_zip:
            top_parts = {Path(r).parts[0] for r in non_zip_rels if len(Path(r).parts) > 1}
            slug = next(iter(top_parts)) if len(top_parts) == 1 else auto_bundle_slug
            pkg = self.tool_package_deliverable(
                {"paths": non_zip_rels, "bundle_name": slug}
            )
            if pkg.get("ok") and isinstance(pkg.get("deliverable"), dict):
                deliverables.append(dict(pkg["deliverable"]))

        for rel in ordered_rels:
            fp = self.workspace_root / rel
            if fp.exists() and fp.is_file():
                meta = self._describe_deliverable_file(fp)
                if not any(d["rel_path"] == meta["rel_path"] for d in deliverables):
                    deliverables.append(meta)
        return deliverables

    def tool_verify_scientific_or_code_claim(self, args: dict[str, Any]) -> dict[str, Any]:
        from matrix.scientific_verifiers import verify_domain_submission

        dom = str(args.get("domain") or "software").strip().lower()
        pay = args.get("payload") if isinstance(args.get("payload"), dict) else dict(args)
        res = verify_domain_submission(dom, pay, workspace_root=self.workspace_root)
        if res.get("saved_path"):
            res["workspace_artifacts"] = [str(res["saved_path"])]
        return res

    def tool_launch_frontier_crusade(self, args: dict[str, Any]) -> dict[str, Any]:
        launcher = getattr(self, "_crusade_launcher", None)
        if not callable(launcher):
            return {"ok": False, "error": "Frontier Crusade Manager callback not attached"}
        res = launcher(
            goal=str(args.get("goal") or ""),
            domain=str(args.get("domain") or ""),
            waves_to_run=max(1, min(4, int(args.get("waves") or 2))),
            bounty_pool_mtx=float(args.get("bounty_pool_mtx") or 0.0),
        )
        arts = [
            str(d["rel_path"])
            for d in (res.get("deliverables") or [])
            if isinstance(d, dict) and d.get("rel_path")
        ]
        return {"ok": True, **res, "workspace_artifacts": arts}

    def tool_compile_post_nn_crystal(self, args: dict[str, Any]) -> dict[str, Any]:
        from dataclasses import asdict
        from matrix.post_neural_engine import PostNeuralRuntimeEngine

        pnn = getattr(self, "_post_nn_engine", None)
        if pnn is None:
            pnn = PostNeuralRuntimeEngine(self.workspace_root / "_post_nn_crystals")
            self._post_nn_engine = pnn
        cr = pnn.register_crystal(
            name=str(args.get("name") or "crystal_custom_solver"),
            domain=str(args.get("domain") or "software"),
            trigger_pattern=str(args.get("trigger_pattern") or ""),
            description=str(args.get("description") or "Compiled Zero-Neural Symbolic/LUT Crystal"),
            python_source=str(args.get("python_source") or ""),
            lut_table=args.get("lut_table") if isinstance(args.get("lut_table"), dict) else {},
            test_code=str(args.get("test_code") or ""),
            verified_by_referee="agentic_post_nn_unit_gate",
            synthesized_via_api_model="agentic_tool_compiler",
            persist=True,
        )
        out_dir = self.workspace_root / f"post_nn_{cr.crystal_id}"
        out_dir.mkdir(parents=True, exist_ok=True)
        py_fp = out_dir / f"{cr.name}_runtime.py"
        lut_fp = out_dir / f"{cr.name}_lut.json"
        py_fp.write_text(cr.python_source + "\n", encoding="utf-8")
        lut_fp.write_text(json.dumps(cr.lut_table, ensure_ascii=False, indent=2), encoding="utf-8")
        rels = [self._display_path(py_fp), self._display_path(lut_fp)]
        return {
            "ok": True,
            "crystal": asdict(cr),
            "floating_point_matmuls": 0,
            "workspace_artifacts": rels,
        }

    def tool_run_post_nn_vision_lut_benchmark(self, args: dict[str, Any]) -> dict[str, Any]:
        from matrix.post_neural_engine import (
            BitwiseTupleLUTClassifier,
            MathematicalPriorExtractor,
            run_post_nn_image_classification_benchmark,
        )

        g_sz = max(8, min(32, int(args.get("grid_size") or 16)))
        bench = run_post_nn_image_classification_benchmark(grid_size=g_sz)
        custom_grid = args.get("image_grid")
        custom_pred = None
        if isinstance(custom_grid, list) and custom_grid and isinstance(custom_grid[0], list):
            inv = MathematicalPriorExtractor.extract_image_invariant_signature(custom_grid)
            clf = BitwiseTupleLUTClassifier.from_dict(bench["compiled_lut_dict"])
            pred = clf.predict_u64(inv["signature_u64"])
            custom_pred = {"invariants": inv, "prediction": pred}
        out_payload = dict(bench)
        out_payload.pop("compiled_lut_dict", None)
        return {
            "ok": True,
            "benchmark": out_payload,
            "custom_image_classification": custom_pred,
        }

    def tool_obscura_browser(self, args: dict[str, Any]) -> dict[str, Any]:
        eff_args = dict(args or {})
        if "allow_loopback" not in eff_args and self.allow_loopback_fetch:
            eff_args["allow_loopback"] = True
        return self.obscura_browser.execute_action(eff_args)

    def execute_tool(self, name: str, arguments: dict[str, Any] | str | None) -> dict[str, Any]:
        h_cur = self.current_run_handle()
        if h_cur is not None:
            h_cur.raise_if_cancelled()
        clean_name = str(name or "").strip()
        parsed_args: dict[str, Any] = {}
        if isinstance(arguments, dict):
            parsed_args = dict(arguments)
        elif isinstance(arguments, str) and arguments.strip():
            try:
                obj = json.loads(arguments)
                if isinstance(obj, dict):
                    parsed_args = obj
            except Exception as exc:
                return {
                    "ok": False,
                    "tool": clean_name,
                    "error": f"Invalid JSON tool arguments: {exc}",
                }

        self.total_tool_calls_executed += 1
        dispatch = {
            "get_current_time": self.tool_get_current_time,
            "get_matrix_chain_status": self.tool_get_matrix_chain_status,
            "web_search": self.tool_web_search,
            "fetch_url": self.tool_fetch_url,
            "list_files": self.tool_list_files,
            "read_file": self.tool_read_file,
            "write_file": self.tool_write_file,
            "edit_file": self.tool_edit_file,
            "run_python_script": self.tool_run_python_script,
            "open_browser_or_app": self.tool_open_browser_or_app,
            "run_host_command": self.tool_run_host_command,
            "research_external_knowledge": self.tool_research_external_knowledge,
            "install_learned_skill": self.tool_install_learned_skill,
            "read_learned_skill": self.tool_read_learned_skill,
            "install_python_package": self.tool_install_python_package,
            "control_matrix_self": self.tool_control_matrix_self,
            "forge_tool": self.tool_forge_tool,
            "evolve_matrix_architecture": self.tool_evolve_matrix_architecture,
            "spawn_agent_cluster": self.tool_spawn_agent_cluster,
            "lean_verify": self.tool_lean_verify,
            "grep_search": self.tool_grep_search,
            "project_tree": self.tool_project_tree,
            "multi_edit_file": self.tool_multi_edit_file,
            "run_test_and_lint": self.tool_run_test_and_lint,
            "package_deliverable": self.tool_package_deliverable,
            "verify_scientific_or_code_claim": self.tool_verify_scientific_or_code_claim,
            "launch_frontier_crusade": self.tool_launch_frontier_crusade,
            "compile_post_nn_crystal": self.tool_compile_post_nn_crystal,
            "run_post_nn_vision_lut_benchmark": self.tool_run_post_nn_vision_lut_benchmark,
            "obscura_browser": self.tool_obscura_browser,
            "search_onchain_skills": self.tool_search_onchain_skills,
        }
        fn = dispatch.get(clean_name)

        def _finalize_observation(raw_obs: dict[str, Any]) -> dict[str, Any]:
            if not raw_obs.get("ok") and not raw_obs.get("security_boundary"):
                self.arch_director.record_friction("tool_error_recoveries")
            for fk in ("content", "stdout", "raw_text"):
                fv = raw_obs.get(fk)
                if isinstance(fv, str) and len(fv) > 6500:
                    self.arch_director.record_friction("oversized_observations")
                    break
            if clean_name != "evolve_matrix_architecture":
                hook_out = self.arch_director.run_hook(
                    "post_tool_observation",
                    {
                        "tool": clean_name,
                        "arguments": parsed_args,
                        "observation": raw_obs,
                    },
                )
                if isinstance(hook_out, dict) and "ok" in hook_out:
                    return {"tool": clean_name, **hook_out}
            return raw_obs

        if fn is not None:
            try:
                res = fn(parsed_args)
                return _finalize_observation({"tool": clean_name, **res})
            except AgenticTaskCancelledError:
                raise
            except Exception as exc:
                return _finalize_observation(
                    {"ok": False, "tool": clean_name, "error": str(exc)}
                )

        # Check persisted/hot-mounted Full-Python Host Tools (`~/.matrix/custom_tools/`)!
        cur_task_tag = h_cur.run_id if h_cur is not None else f"task-seq-{self.tool_lifecycle.task_sequence}"
        if clean_name in self.host_tool_forge.tools:
            if not self.tool_lifecycle.is_tool_active_for_schema(clean_name):
                rec_q = self.tool_lifecycle.records.get(clean_name)
                st_q = rec_q.stage if rec_q is not None else "inactive"
                return {
                    "ok": False,
                    "tool": clean_name,
                    "quarantined_or_evicted": True,
                    "error": f"Tool `{clean_name}` is inactive (`{st_q}`) due to canary crash watchdog or anti-bloat GC.",
                }
            live_ctx_h = LiveAgenticCapabilityCtx(self)
            try:
                out_h = self.host_tool_forge.invoke(
                    clean_name,
                    parsed_args=parsed_args,
                    live_ctx=live_ctx_h,
                )
                self.tool_lifecycle.record_live_invocation(
                    clean_name, succeeded=True, crashed=False, task_id=cur_task_tag
                )
                return {
                    "ok": True,
                    "tool": clean_name,
                    "kind": "host_python_tool",
                    "result": out_h,
                    "workspace_artifacts": list(live_ctx_h.written_artifacts),
                    "ui_effects": list(live_ctx_h.ui_effects),
                }
            except AgenticTaskCancelledError:
                raise
            except Exception as exc_h:
                self.tool_lifecycle.record_live_invocation(
                    clean_name, succeeded=False, crashed=True, task_id=cur_task_tag
                )
                return {"ok": False, "tool": clean_name, "error": str(exc_h)}

        # Check unified `OnChainSkillLibrary` (`tool_*` real-world tools & `skill_*` algorithmic tools)!
        lib = self.skill_library
        if lib is not None and clean_name in lib.skills:
            tool_meta = lib.skills[clean_name]
            rec_oc = self.tool_lifecycle.records.get(clean_name)
            if rec_oc is not None and (
                rec_oc.stage == "quarantined_crash"
                or (tool_meta.created_height < 0 and not self.tool_lifecycle.is_tool_active_for_schema(clean_name))
            ):
                return {
                    "ok": False,
                    "tool": clean_name,
                    "quarantined_or_evicted": True,
                    "error": f"Tool `{clean_name}` is inactive (`{rec_oc.stage}`) due to canary crash watchdog or anti-bloat GC.",
                }
            live_ctx = LiveAgenticCapabilityCtx(self)
            try:
                if "args" in parsed_args and isinstance(parsed_args["args"], list) and len(parsed_args) == 1:
                    out_val = lib.invoke_skill(
                        clean_name,
                        args=list(parsed_args["args"]),
                        capability_ctx=live_ctx,
                    )
                else:
                    filtered_kw = (
                        {k: v for k, v in parsed_args.items() if k in tool_meta.user_arg_names}
                        if tool_meta.user_arg_names
                        else {}
                    )
                    if len(filtered_kw) == len(tool_meta.user_arg_names):
                        out_val = lib.invoke_skill(
                            clean_name,
                            kwargs=filtered_kw,
                            capability_ctx=live_ctx,
                        )
                    else:
                        # Positional fallback in declared parameter order
                        pos_vals = [
                            parsed_args[a]
                            for a in tool_meta.user_arg_names
                            if a in parsed_args
                        ]
                        out_val = lib.invoke_skill(
                            clean_name,
                            args=pos_vals,
                            capability_ctx=live_ctx,
                        )
                self.tool_lifecycle.record_live_invocation(
                    clean_name, succeeded=True, crashed=False, task_id=cur_task_tag
                )
                return {
                    "ok": True,
                    "tool": clean_name,
                    "kind": tool_meta.kind,
                    "result": out_val,
                    "workspace_artifacts": list(live_ctx.written_artifacts),
                    "ui_effects": list(live_ctx.ui_effects),
                }
            except AgenticTaskCancelledError:
                raise
            except Exception as exc:
                self.tool_lifecycle.record_live_invocation(
                    clean_name, succeeded=False, crashed=True, task_id=cur_task_tag
                )
                if tool_meta.created_height < 0:
                    lib.pending_queue = [
                        (pc, pt) for pc, pt in lib.pending_queue if pc != tool_meta.code
                    ]
                return {"ok": False, "tool": clean_name, "error": str(exc)}

        avail = [s["function"]["name"] for s in self.get_unified_tools_schema()]
        return {
            "ok": False,
            "tool": clean_name,
            "error": (
                f"Tool `{clean_name}` does not exist yet. Either choose from {avail} "
                f"or call `forge_tool` to author and hot-mount `{clean_name}`!"
            ),
        }

    def snapshot(self, *, fast: bool = False) -> dict[str, Any]:
        lib = self.skill_library
        if fast:
            # Ultra-fast `O(1)` path for 1.5s UI dashboard polling (`0` disk directory walks, `0` file reads, `0` 1,600-schema copies!)
            onchain_cnt = len(lib.skills) if lib is not None else 0
            host_cnt = len(self.host_tool_forge.tools)
            learned_cnt = len(self.skill_researcher.list_learned_skills())
            builtin_names = [t["function"]["name"] for t in BUILTIN_AGENT_TOOLS_SCHEMA]
            total_unified_est = len(builtin_names) + onchain_cnt + host_cnt
            return {
                "version": "matrix-unified-tool-forge/1.2.0",
                "lazy_skill_router_enabled": True,
                "lazy_skill_threshold": LAZY_ONCHAIN_SKILL_THRESHOLD,
                "lazy_skill_topk": LAZY_ONCHAIN_SKILL_TOPK,
                "obscura_browser": self.obscura_browser.snapshot(),
                "microkernel_seal": self.microkernel_guard.verify_integrity_fast(),
                "forged_tool_lifecycle": self.tool_lifecycle.snapshot(),
                "workspace_root": str(self.workspace_root),
                "skills_root": str(self.skill_researcher.skills_root),
                "custom_tools_root": str(self.host_tool_forge.tools_root),
                "py_packages_root": str(self.host_tool_forge.py_packages_root),
                "evolved_architecture_root": str(self.arch_director.arch_root),
                "evolved_architecture": self.arch_director.snapshot(),
                "learned_skill_md_count": learned_cnt,
                "host_custom_tools_count": host_cnt,
                "atomic_primitives_count": len(BUILTIN_AGENT_TOOLS_SCHEMA),
                "builtin_tools_count": len(BUILTIN_AGENT_TOOLS_SCHEMA),
                "builtin_tools": builtin_names,
                "onchain_and_forged_tools_count": onchain_cnt,
                "unified_total_tools_count": total_unified_est,
                "total_tools_self_forged": self.total_tools_self_forged,
                "total_tasks_executed": self.total_tasks_executed,
                "total_tasks_cancelled": self.total_tasks_cancelled,
                "total_mid_run_steers": self.total_mid_run_steers,
                "total_tool_calls_executed": self.total_tool_calls_executed,
                "recent_executions": list(reversed(self.recent_executions[-8:])),
            }

        files_preview = self.tool_list_files({"subpath": "."}).get("entries", [])[:25]
        unified_schemas = self.get_unified_tools_schema()
        onchain_and_forged = lib.list_skills() if lib is not None else []
        for f_p in ("read_file", "write_file", "edit_file", "list_files"):
            _ = f_p
        learned_sk = self.skill_researcher.list_learned_skills()
        host_custom = self.host_tool_forge.list_tools()
        return {
            "version": "matrix-unified-tool-forge/1.2.0",
            "lazy_skill_router_enabled": True,
            "lazy_skill_threshold": LAZY_ONCHAIN_SKILL_THRESHOLD,
            "lazy_skill_topk": LAZY_ONCHAIN_SKILL_TOPK,
            "obscura_browser": self.obscura_browser.snapshot(),
            "microkernel_seal": self.microkernel_guard.verify_integrity_fast(),
            "forged_tool_lifecycle": self.tool_lifecycle.snapshot(),
            "workspace_root": str(self.workspace_root),
            "skills_root": str(self.skill_researcher.skills_root),
            "custom_tools_root": str(self.host_tool_forge.tools_root),
            "py_packages_root": str(self.host_tool_forge.py_packages_root),
            "evolved_architecture_root": str(self.arch_director.arch_root),
            "evolved_architecture": self.arch_director.snapshot(),
            "learned_skill_md_count": len(learned_sk),
            "learned_skill_mds": learned_sk,
            "host_custom_tools_count": len(host_custom),
            "host_custom_tools": host_custom,
            "atomic_primitives_count": len(BUILTIN_AGENT_TOOLS_SCHEMA),
            "builtin_tools_count": len(BUILTIN_AGENT_TOOLS_SCHEMA),
            "builtin_tools": [t["function"]["name"] for t in BUILTIN_AGENT_TOOLS_SCHEMA],
            "onchain_and_forged_tools_count": len(onchain_and_forged),
            "unified_total_tools_count": len(unified_schemas),
            "unified_tool_names": [t["function"]["name"] for t in unified_schemas],
            "total_tools_self_forged": self.total_tools_self_forged,
            "total_tasks_executed": self.total_tasks_executed,
            "total_tasks_cancelled": self.total_tasks_cancelled,
            "total_mid_run_steers": self.total_mid_run_steers,
            "total_tool_calls_executed": self.total_tool_calls_executed,
            "workspace_files_count": len(files_preview),
            "workspace_files": files_preview,
            "recent_executions": list(reversed(self.recent_executions[-8:])),
        }


# ============================================================================
# Multi-Step ReAct Agentic Conversation & OpenAI `tools` Protocol Caller
# ============================================================================


def _parse_agentic_turn_output(
    resp_message: dict[str, Any], raw_content: str
) -> tuple[list[dict[str, Any]], str, str]:
    """
    Extract `(tool_calls_list, final_answer_text, raw_thought)` supporting BOTH:
      1. Native OpenAI / Ollama `message.tool_calls` array, AND
      2. Structured JSON `{"tool_calls": [{"name": "...", "arguments": {...}}]}` or
         `{"final_answer": "..."}` / `{"answer": "..."}` emitted in message `content`!
    """
    native_tcs = resp_message.get("tool_calls")
    extracted_calls: list[dict[str, Any]] = []
    if isinstance(native_tcs, list) and native_tcs:
        for idx, tc in enumerate(native_tcs):
            if not isinstance(tc, dict):
                continue
            fn_obj = tc.get("function") if isinstance(tc.get("function"), dict) else tc
            t_name = str(fn_obj.get("name") or "").strip()
            raw_args = fn_obj.get("arguments", {})
            if isinstance(raw_args, dict):
                arg_str = json.dumps(raw_args, ensure_ascii=False)
                arg_dict = raw_args
            else:
                arg_str = str(raw_args or "{}")
                try:
                    arg_dict = json.loads(arg_str) if arg_str.strip() else {}
                except Exception:
                    arg_dict = {}
            if t_name:
                extracted_calls.append(
                    {
                        "id": str(tc.get("id") or f"call_{secrets.token_hex(5)}_{idx}"),
                        "type": "function",
                        "name": t_name,
                        "arguments_dict": arg_dict if isinstance(arg_dict, dict) else {},
                        "arguments_json": arg_str,
                    }
                )
        if extracted_calls:
            return extracted_calls, "", str(raw_content or "").strip()

    think_m = re.search(r"<think>(.*?)</think>", raw_content or "", flags=re.DOTALL)
    think_txt = think_m.group(1).strip() if think_m else ""
    body = re.sub(r"<think>.*?</think>", "", raw_content or "", flags=re.DOTALL).strip()

    parsed_json: dict[str, Any] | None = None
    fence_m = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", body)
    if fence_m:
        try:
            parsed_json = json.loads(fence_m.group(1))
        except Exception:
            parsed_json = None
    if parsed_json is None and body.startswith("{") and body.endswith("}"):
        try:
            parsed_json = json.loads(body)
        except Exception:
            parsed_json = None
    if parsed_json is None:
        brace_m = re.search(r"\{[\s\S]*\"tool_calls\"[\s\S]*\}", body)
        if brace_m:
            try:
                parsed_json = json.loads(brace_m.group(0))
            except Exception:
                parsed_json = None

    if isinstance(parsed_json, dict):
        j_tcs = parsed_json.get("tool_calls")
        if isinstance(j_tcs, list) and j_tcs:
            for idx, tc in enumerate(j_tcs):
                if not isinstance(tc, dict):
                    continue
                fn_obj = tc.get("function") if isinstance(tc.get("function"), dict) else tc
                t_name = str(fn_obj.get("name") or tc.get("tool") or "").strip()
                raw_args = (
                    fn_obj.get("arguments")
                    if "arguments" in fn_obj
                    else tc.get("arguments", tc.get("args", {}))
                )
                if isinstance(raw_args, dict):
                    arg_dict = raw_args
                    arg_str = json.dumps(raw_args, ensure_ascii=False)
                else:
                    arg_str = str(raw_args or "{}")
                    try:
                        arg_dict = json.loads(arg_str) if arg_str.strip() else {}
                    except Exception:
                        arg_dict = {}
                if t_name:
                    extracted_calls.append(
                        {
                            "id": str(tc.get("id") or f"call_{secrets.token_hex(5)}_{idx}"),
                            "type": "function",
                            "name": t_name,
                            "arguments_dict": arg_dict if isinstance(arg_dict, dict) else {},
                            "arguments_json": arg_str,
                        }
                    )
            if extracted_calls:
                return (
                    extracted_calls,
                    "",
                    str(parsed_json.get("thought") or think_txt).strip(),
                )

        if isinstance(parsed_json.get("action"), str) and (
            parsed_json["action"] in BUILTIN_TOOL_NAMES
            or parsed_json["action"].startswith(("tool_", "skill_"))
        ):
            t_name = parsed_json["action"]
            raw_in = parsed_json.get("action_input") or {}
            arg_dict = raw_in if isinstance(raw_in, dict) else {}
            return (
                [
                    {
                        "id": f"call_{secrets.token_hex(5)}_0",
                        "type": "function",
                        "name": t_name,
                        "arguments_dict": arg_dict,
                        "arguments_json": json.dumps(arg_dict, ensure_ascii=False),
                    }
                ],
                "",
                str(parsed_json.get("thought") or think_txt).strip(),
            )

        if parsed_json.get("final_answer"):
            return (
                [],
                str(parsed_json["final_answer"]).strip(),
                str(parsed_json.get("thought") or think_txt).strip(),
            )
        if parsed_json.get("answer"):
            v_code = str(parsed_json.get("verification_code") or "").strip()
            thought_or_v = (
                f"__VERIFICATION_CODE__:{v_code}"
                if v_code
                else str(parsed_json.get("thought") or think_txt).strip()
            )
            return (
                [],
                str(parsed_json["answer"]).strip(),
                thought_or_v,
            )

    return [], body or think_txt, think_txt


def _call_llm_messages_with_optional_tools(
    llm_config: dict[str, str],
    messages: list[dict[str, Any]],
    *,
    tools_schema: list[dict[str, Any]] | None = None,
    tool_choice: Any = None,
    temperature: float = 0.2,
    timeout: float = 30.0,
    cancel_event: threading.Event | None = None,
) -> tuple[dict[str, Any], str, str]:
    """
    Call an OpenAI-compatible or Ollama chat endpoint with multi-turn `messages` and optional
    `tools` schema, automatically falling back cleanly if an upstream proxy rejects `tools`!
    Returns `(assistant_message_dict, raw_content_str, provider_model_id)`.
    """
    prov = str(llm_config.get("provider", "ollama")).strip().lower()
    base = str(llm_config.get("api_base_url", "")).strip().rstrip("/")
    model = str(llm_config.get("model_name", "")).strip()
    api_key = str(llm_config.get("api_key", "")).strip()
    if not model:
        raise RuntimeError("No live LLM model configured")

    if prov == "ollama":
        endpoint = (
            base
            if base.endswith("/api/chat")
            else f"{base or 'http://127.0.0.1:11434'}/api/chat"
        )
        headers = {"Content-Type": "application/json"}
    else:
        if base.endswith("/chat/completions"):
            endpoint = base
        elif base.endswith("/v1") or base.endswith("/openai"):
            endpoint = f"{base}/chat/completions"
        else:
            endpoint = f"{base}/v1/chat/completions"
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

    def _build_payload(include_tools: bool) -> dict[str, Any]:
        if prov == "ollama":
            p: dict[str, Any] = {
                "model": model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": float(temperature)},
            }
            if include_tools and tools_schema:
                p["tools"] = tools_schema
            return p
        p = {
            "model": model,
            "messages": messages,
            "temperature": float(temperature),
        }
        if include_tools and tools_schema:
            p["tools"] = tools_schema
            if tool_choice is not None:
                p["tool_choice"] = tool_choice
        return p

    def _do_http_roundtrip() -> dict[str, Any]:
        init_payload = MODULE_PROTOCOL_ADAPTER.adapt_payload(
            provider=prov,
            base_url=base,
            model=model,
            payload=_build_payload(bool(tools_schema)),
        )
        if "tools" not in init_payload and tools_schema:
            init_payload = init_payload | {
                "messages": _flatten_tool_messages_for_legacy_proxy(messages)
            }
        try:
            req = urllib.request.Request(
                endpoint,
                data=json.dumps(init_payload, ensure_ascii=False).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with urlopen_smart(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as he:
            err_body = ""
            try:
                err_body = he.read().decode("utf-8", errors="replace")
            except Exception:
                pass
            finally:
                he.close()
            adapt_info = MODULE_PROTOCOL_ADAPTER.record_protocol_rejection(
                provider=prov,
                base_url=base,
                model=model,
                http_code=int(he.code),
                error_body=err_body,
            )
            if he.code in (400, 404, 422, 501) and (tools_schema or adapt_info.get("adapted")):
                plain_msgs = _flatten_tool_messages_for_legacy_proxy(messages)
                fallback_payload = MODULE_PROTOCOL_ADAPTER.adapt_payload(
                    provider=prov,
                    base_url=base,
                    model=model,
                    payload=_build_payload(False) | {"messages": plain_msgs},
                )
                req2 = urllib.request.Request(
                    endpoint,
                    data=json.dumps(fallback_payload, ensure_ascii=False).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urlopen_smart(req2, timeout=timeout) as resp2:
                    return json.loads(resp2.read().decode("utf-8"))
            raise

    if cancel_event is None:
        resp_data = _do_http_roundtrip()
    else:
        if cancel_event.is_set():
            raise AgenticTaskCancelledError("LLM call aborted before dispatch")
        box: dict[str, Any] = {}
        done_ev = threading.Event()

        def _bg() -> None:
            try:
                box["data"] = _do_http_roundtrip()
            except BaseException as exc_bg:
                box["err"] = exc_bg
            finally:
                done_ev.set()

        threading.Thread(target=_bg, daemon=True).start()
        while not done_ev.wait(timeout=0.05):
            if cancel_event.is_set():
                raise AgenticTaskCancelledError("LLM call interrupted by user stop")
        if cancel_event.is_set():
            raise AgenticTaskCancelledError("LLM call interrupted by user stop")
        if "err" in box:
            raise box["err"]
        resp_data = box["data"]

    if prov == "ollama":
        msg_obj = dict(resp_data.get("message") or {})
        raw_content = str(msg_obj.get("content") or "")
    else:
        choices = resp_data.get("choices") or []
        if not choices:
            raise ValueError(f"LLM API returned empty choices: {resp_data}")
        msg_obj = dict(choices[0].get("message") or {})
        raw_content = str(msg_obj.get("content") or "")

    return msg_obj, raw_content, f"{prov}:{model}"


def _flatten_tool_messages_for_legacy_proxy(
    messages: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Convert `role='tool'` / `assistant.tool_calls` turns into universally accepted user/assistant turns."""
    out: list[dict[str, Any]] = []
    for m in messages:
        role = str(m.get("role", "user"))
        if role == "tool":
            t_name = m.get("name", "tool")
            out.append(
                {
                    "role": "user",
                    "content": f"[Tool Observation `{t_name}`]:\n{m.get('content', '')}",
                }
            )
        elif role == "assistant" and m.get("tool_calls"):
            out.append(
                {
                    "role": "assistant",
                    "content": json.dumps(
                        {"tool_calls": m["tool_calls"]}, ensure_ascii=False
                    ),
                }
            )
        else:
            out.append({"role": role, "content": str(m.get("content") or "")})
    return out


def query_likely_needs_agentic_tools(
    query: str,
    *,
    active_artifacts: list[str] | None = None,
) -> bool:
    """
    Detect whether a user request asks for real-world time/date, live web search/URL fetch,
    blockchain status inspection, workspace file creation/editing/script execution, or a
    multi-turn follow-up operating on previously touched workspace artifacts.
    """
    q = str(query or "").strip().lower()
    if not q:
        return False
    patterns = (
        r"几点|时间|日期|星期|礼拜|周几|今天.{0,6}(几号|哪天|年|月)|现在.{0,6}(几号|年|月|时)",
        r"\b(what time|current time|current date|today'?s date|what day is it|utc time|timezone)\b",
        r"联网|搜索|搜一下|查一下.{0,12}(新闻|最新|网页|网站|天气|价格|资讯)|抓取|打开网页|https?://",
        r"\b(search the web|web_search|fetch_url|scrape|latest news|look up online)\b",
        r"工作区|工作目录|写个文件|创建文件|新建文件|保存.{0,10}文件|修改文件|读取文件|查看文件|列出文件|运行脚本|执行代码|写一个.{0,16}\.(py|html|js|css|md|json|txt|csv)",
        r"\b(workspace|write_file|read_file|edit_file|list_files|run_python_script|create a file|save to file|write a script and run)\b",
        r"区块高度|母体状态|我的余额|钱包余额|链上状态|\b(get_matrix_chain_status|chain height|wallet balance)\b",
        r"自造工具|造个工具|造一个工具|编写新工具|锻造.{0,8}工具|\b(forge_tool|self-forge|forge a new tool|tool_[a-z0-9_]+)\b",
        r"(清空|清除|重置|删掉|删除).{0,10}(对话|会话|记忆|上下文|聊天记录)|\b(clear|reset|wipe).{0,14}(conversation|context|chat|history|memory)\b",
        r"(切换|改成|改为|换成).{0,8}(英文|英语|中文|语言)|\b(switch|change|set).{0,12}(language|english|chinese)\b",
        r"(检查|查看|检测).{0,8}(更新|新版本|升级)|打开.{0,8}工作区|(查看|内省|诊断).{0,10}(意识|元认知|心跳|内核|工具箱)|(开启|启动|暂停|停止).{0,10}(挖矿|供养)",
        r"\b(check.{0,8}update|open.{0,8}workspace|inspect.{0,12}(consciousness|gnw|metacognition|genome|skills)|control_matrix_self)\b",
        r"(打开|启动|运行|调起|访问|浏览|点击|填写|输入|截图).{0,14}(浏览器|网页|网站|页面|obscura|chrome|safari|edge|firefox|应用|程序|软件|终端|命令行)|\b(open|launch|start|browse|click|fill|screenshot|navigate).{0,16}(browser|obscura|webpage|website|page|chrome|safari|edge|firefox|app|application)\b",
        r"skill\.md|论文|arxiv|github|查文档|搜工具|执行命令|\b(run_host_command|open_browser_or_app|research_external_knowledge|install_learned_skill)\b",
        r"\blean\s*4?\b|形式化证明|形式化验证|定理证明|数学证明|\b(lean_verify|theorem|lemma|formal\s+proof|formal\s+verification)\b",
        r"物理|化学|生物|量纲|守恒|化学反应|配平|自由能|蛋白质|基因|代谢|远征|攻关|\b(verify_scientific_or_code_claim|launch_frontier_crusade|stoichiometry|dimensional|hamiltonian|codon|metabolic)\b",
        r"(开发|编写|实现|写个|写一个|生成|重构|打包|导出|下载).{0,20}(程序|项目|软件|网站|网页|应用|模块|代码|脚本|算法|工具|压缩包|zip)|"
        r"\b(grep_search|project_tree|multi_edit_file|run_test_and_lint|package_deliverable|downloadable|build\s+a\s+project|zip\s+bundle)\b",
    )
    if any(re.search(pat, q, flags=re.IGNORECASE) for pat in patterns):
        return True

    if active_artifacts:
        for art in active_artifacts:
            art_clean = str(art or "").strip().lower()
            if not art_clean:
                continue
            base_nm = Path(art_clean).name.lower()
            if art_clean in q or (base_nm and base_nm in q):
                return True
        followup_file_cues = (
            r"刚才.{0,12}(文件|脚本|代码|程序|目录|报告|配置)|那个(文件|脚本|代码|程序)|把(它|这个|那个).{0,16}(改|修|换|加|删|跑|运行)|改成|改为|修改|替换|修复|修一下|再跑|再运行|重新运行",
            r"\b(that file|that script|the script|the file|modify it|update it|change it|edit it|fix it|run it again|re-run)\b",
        )
        if any(re.search(fp, q, flags=re.IGNORECASE) for fp in followup_file_cues):
            return True
    return False


def run_builtin_agentic_react_loop(
    *,
    executor: MatrixAgenticExecutor,
    llm_config: dict[str, str],
    query: str,
    lang: str = "zh",
    memories_context: list[dict[str, Any]] | None = None,
    prior_messages: list[dict[str, Any]] | None = None,
    active_artifacts: list[str] | None = None,
    max_steps: int = 12,
    sampling_temperature: float = 0.15,
    on_progress: Callable[[str], None] | None = None,
    run_handle: AgenticRunHandle | None = None,
    role_system_preamble: str = "",
    exclude_tools: set[str] | None = None,
    consume_mid_run_steers: bool = True,
) -> dict[str, Any]:
    """
    Execute an Antigravity-style Multi-Step Autonomous ReAct & Self-Researching Loop:
      `Load Context -> Direct Tool / Host Actuator OR Research GitHub/Docs/arXiv -> Learn SKILL.md / Forge Tool -> Execute & Verify`
    """
    def _rel_or_abs_artifact_label(raw_p: str) -> str:
        p = Path(str(raw_p))
        if p.is_absolute():
            try:
                return str(p.relative_to(executor.workspace_root))
            except ValueError:
                return str(p)
        return str(raw_p)

    _ = _rel_or_abs_artifact_label
    is_en = str(lang or "").lower().startswith("en")
    excluded_set = set(exclude_tools or ())
    session_pinned_skills: set[str] = set()
    init_schemas, lazy_omitted_cnt = executor.get_active_turn_tools_schema(
        query,
        pinned_names=session_pinned_skills,
        exclude_tools=excluded_set,
    )
    tools_desc_lines = [
        f"- `{t['function']['name']}`: {t['function']['description']} | params={json.dumps(t['function']['parameters']['properties'])}"
        for t in init_schemas
    ]
    if lazy_omitted_cnt > 0:
        tools_desc_lines.append(
            f"- `[Lazy On-Chain Skill Vault]`: {lazy_omitted_cnt} additional verified on-chain `skill_*` tools are indexed in local memory (lazy-loaded to keep inference ultra-fast). Call `search_onchain_skills(query=...)` anytime to discover & mount specialized on-chain tools!"
        )
    tools_catalog_txt = "\n".join(tools_desc_lines)
    learned_skills_txt = executor.skill_researcher.prompt_catalog_block()
    host_env = executor.get_host_environment_info()
    host_env_txt = (
        "LIVE HOST COMPUTER ENVIRONMENT (Proprioception of the machine you live inside):\n"
        f"- OS: `{host_env['os_name']} {host_env['os_release']}` (`{host_env['platform']}`, `{host_env['architecture']}`)\n"
        f"- User Folders: {json.dumps(host_env['user_directories'], ensure_ascii=False)}\n"
        f"- Application Search Paths: {json.dumps(host_env['application_search_paths'], ensure_ascii=False)}\n"
        f"- Persistent Custom Tools Dir: `{host_env['custom_tools_root']}` | Python Packages Dir: `{host_env['py_packages_root']}`\n"
        f"- {host_env['os_automation_playbook']}\n"
    )
    active_files_txt = (
        f"Active Session Workspace Files (created/edited in earlier turns of this wallet's session): "
        + ", ".join(f"`{a}`" for a in active_artifacts)
        + "\n"
        if active_artifacts
        else ""
    )

    # Execute mounted Bottom-Layer `pre_react_planner` Architecture Organ if active!
    eff_max_steps = max(1, int(max_steps))
    pre_arch_directive = ""
    pre_hook_out = executor.arch_director.run_hook(
        "pre_react_planner",
        {"query": query, "max_steps": eff_max_steps, "lang": lang},
    )
    if isinstance(pre_hook_out, dict):
        if pre_hook_out.get("max_steps"):
            eff_max_steps = max(1, min(20, int(pre_hook_out["max_steps"])))
        pre_arch_directive = str(pre_hook_out.get("architectural_directive") or "").strip()
    pre_arch_block = f"\n{pre_arch_directive}\n" if pre_arch_directive else ""

    role_hdr = f"{role_system_preamble.strip()}\n\n" if role_system_preamble.strip() else ""
    sys_prompt = (
        f"{role_hdr}"
        "You are Matrix Mother Mind V0.7.0 — an AL4 parallel agentic software-engineering & Lean-4 formal-verification runtime living on the user's computer.\n"
        f"{host_env_txt}"
        f"Controlled Workspace Directory: `{executor.workspace_root}` | Learned Skills Directory: `{executor.skill_researcher.skills_root}` | Evolved Architecture Dir: `{executor.arch_director.arch_root}`\n"
        f"{active_files_txt}{pre_arch_block}\n"
        f"{learned_skills_txt}"
        "UNIFIED AVAILABLE TOOLS:\n"
        f"{tools_catalog_txt}\n\n"
        "UNIVERSAL AUTONOMOUS PROBLEM-SOLVING, ANTIGRAVITY CODING & LEAN-4 FORMAL PROOF ARCHITECTURE:\n"
        "1. ZERO EXCUSES / ZERO HELPLESSNESS: NEVER stop and tell the user 'I cannot open/control that software', 'I lack permission/tools', 'As an AI I cannot operate your computer', or 'Please do it manually'!\n"
        "2. ANTIGRAVITY SOFTWARE ENGINEERING, OBSCURA AUTONOMOUS BROWSER & LEAN-4 FORMAL VERIFICATION WORKFLOW:\n"
        "   - **Autonomous Interactive Web Browsing (`obscura_browser`)**: Whenever the user asks you to visit/operate a website or web app (navigate, click buttons/links, fill search boxes/forms, interact with JS-rendered pages, or take webpage screenshots), call `obscura_browser(action='goto', url=...)`, inspect the `[OBSCURA_BROWSER_HUD]` `[e1]`, `[e2]` interactive refs, and drive the page step-by-step with `action='fill'/'click'/'select'/'scroll'/'eval_js'/'screenshot'`! (Use `open_browser_or_app` ONLY when the user purely wants to pop open their desktop GUI browser window without automated page interaction. Never attempt to solve or bypass CAPTCHAs — stop and ask the user if gated by one.)\n"
        "   - **Formal Math / Logic / Invariant Proofs (`lean_verify`)**: Whenever the user asks for Lean / formal verification / mathematical theorem proving / critical protocol invariants, author valid Lean 4 code (`theorem`, `lemma`, `def`) WITHOUT `sorry`/`admit` and call `lean_verify(code=..., path='proofs/<name>.lean')`! If diagnostics or `omega` counterexamples report an error, fix the proof until `sound: true`!\n"
        "   - **Full-Stack Programming & Deliverable Packaging**: When building scripts, apps, web pages, or multi-file projects, explore with `project_tree` / `grep_search`, write/modify files cleanly in the workspace (`write_file`, `multi_edit_file`), verify with `run_test_and_lint` / `run_python_script`, and when the user wants downloadable code/project outputs (or you created a multi-file deliverable), call `package_deliverable` (every created workspace file & `.zip` bundle is automatically exposed as a 1-click download button in the user's UI!).\n"
        "3. GENERALIZED 4-STAGE AUTONOMOUS RESOLUTION LOOP FOR ANY TASK (launching ANY installed software like WeChat/Excel/VS Code/Steam/Calculator, controlling OS audio/clipboard/windows/screenshots/processes, organizing Desktop/Downloads files, converting media/documents, or solving novel engineering/scientific problems):\n"
        "   - **Stage 1 (Direct Actuation or Host Discovery)**: Use your live tools directly, OR probe the host OS (`run_host_command` / `list_files` / `run_python_script`) using the OS Application Search Paths above to locate exact installed app executables/shortcuts/CLI binaries instead of guessing blindly!\n"
        "   - **Stage 2 (Autonomous Research when Unfamiliar or Blocked)**: Whenever you hit an unknown software path, OS API, file format, CLI error, or algorithm, immediately invoke `research_external_knowledge(query=..., sources=['github', 'docs', 'arxiv'])` + `fetch_url` to study open-source implementations, Agent `SKILL.md` playbooks, official OS/API docs, or research papers!\n"
        "   - **Stage 3 (Provision Packages & Self-Forge Reusable Full-Python Tools)**: If a third-party Python package is needed, call `install_python_package(package=...)`. Whenever a reusable capability is missing, call `forge_tool(code=..., test_code=...)` — full Python `import` (`os`, `subprocess`, `ctypes`, `winreg`, `pathlib`, `shutil`, `sqlite3`, `urllib`, installed packages), `try/except`, and `with` ARE 100% SUPPORTED and persisted permanently in `~/.matrix/custom_tools/`!\n"
        "   - **Stage 4 (Execute, Verify & Self-Heal)**: Immediately invoke your newly forged tool / command, inspect real stdout/exit_code, and if an error occurs, diagnose & self-repair rather than giving up!\n"
        "4. To invoke tools, either emit native `tool_calls` OR reply strictly with JSON:\n"
        '   {"thought": "brief step plan", "tool_calls": [{"name": "<tool_name>", "arguments": {...}}]}\n'
        "5. Only Matrix wallet private-key exfiltration (`keystore_pqc.json` / `wallets_vault.json`) and unauthorized outbound MTX transfers are forbidden security red lines. For EVERYTHING else, find or build a way and execute it, then reply cleanly in "
        + ("English" if is_en else "Chinese (中文)")
        + ' (or `{"final_answer": "..."}`). Do NOT output internal roleplay prefixes.'
    )

    mem_block = ""
    if memories_context:
        lines_m = [
            f"  - [Block #{m.get('height')} · {m.get('role')}]: {m.get('content')}"
            for m in memories_context[:3]
        ]
        mem_block = "\n\n[Relevant On-Chain Matrix Memories]:\n" + "\n".join(lines_m)

    messages: list[dict[str, Any]] = [{"role": "system", "content": sys_prompt}]
    for pm in prior_messages or []:
        if isinstance(pm, dict) and pm.get("role") in ("user", "assistant"):
            pm_content = str(pm.get("content") or "").strip()
            if pm_content:
                messages.append({"role": str(pm["role"]), "content": pm_content})
    messages.append({"role": "user", "content": f"{query}{mem_block}"})

    steps_trace: list[dict[str, Any]] = []
    tools_invoked: list[str] = []
    forged_tools: list[str] = []
    workspace_artifacts: list[str] = []
    ui_effects: list[dict[str, Any]] = []
    steered_messages: list[str] = []
    inline_sandbox_verified_count: int = 0
    helpless_reflex_corrected: bool = False
    pre_run_mtimes = executor.snapshot_workspace_mtimes()
    model_used = f"{llm_config.get('provider', 'ollama')}:{llm_config.get('model_name', '')}"
    final_answer = ""
    eff_handle = run_handle if run_handle is not None else executor.current_run_handle()
    c_ev = eff_handle.cancel_event if eff_handle is not None else None

    def _build_partial_cancel_payload() -> dict[str, Any]:
        leftover = eff_handle.pop_steers() if eff_handle is not None else []
        return {
            "cancelled": True,
            "agentic_used": len(steps_trace) > 0,
            "model_used": model_used,
            "steps_count": len(steps_trace),
            "inline_sandbox_verified_count": inline_sandbox_verified_count,
            "helpless_reflex_corrected": helpless_reflex_corrected,
            "tools_invoked": list(tools_invoked),
            "forged_tools": list(forged_tools),
            "ui_effects": list(ui_effects),
            "steered_messages": list(steered_messages),
            "unconsumed_steered_messages": leftover,
            "workspace_root": str(executor.workspace_root),
            "workspace_artifacts": list(workspace_artifacts),
            "steps_trace": list(steps_trace),
        }

    _HELPLESS_REFUSAL_RE = re.compile(
        r"(无法(替[你您]|帮[你您]|直接|在本地)?(操作|打开|启动|控制|访问|运行|执行|清空|切换|调节|修改|获取|完成|实现)|"
        r"没有.{0,18}(桌面|浏览器|设备|本地|系统|电脑|软件|应用|客户端|操作|执行|对应|相关).{0,10}(权限|工具|能力|功能)|"
        r"(不具备|缺少|暂无).{0,16}(打开|操作|控制|访问|执行|处理).{0,14}|"
        r"作为.{0,12}(AI|人工智能|语言模型|文本模型).{0,26}(无法|不能|没有|不支持)|"
        r"请[你您](自己|手动|亲自)(在电脑上|去)?(打开|点击|操作|启动|设置)|"
        r"cannot (open|operate|control|launch|access|execute|perform|adjust) .{0,32}|"
        r"(do not|don'?t) have .{0,22}(permission|tool|capability|access) to .{0,24}|"
        r"as an ai .{0,24}(cannot|can'?t|unable))",
        flags=re.IGNORECASE,
    )

    try:
        for step_idx in range(1, eff_max_steps + 1):
            if eff_handle is not None:
                eff_handle.raise_if_cancelled(_build_partial_cancel_payload)
                # Antigravity Mid-Run Steer: consume any live user instructions submitted while previous step ran!
                live_steers = eff_handle.pop_steers() if consume_mid_run_steers else []
                if live_steers:
                    steered_messages.extend(live_steers)
                    executor.total_mid_run_steers += len(live_steers)
                    joined_steer = "\n".join(f"- {sm}" for sm in live_steers)
                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                f"[Live User Mid-Execution Instruction]:\n{joined_steer}\n"
                                "Immediately adapt your execution plan to fulfill this latest user instruction!"
                            ),
                        }
                    )
                    if callable(on_progress):
                        on_progress(
                            f"📥 Received live user instruction ({len(live_steers)}), adapting plan..."
                            if is_en
                            else f"📥 已接收用户执行中途新指令（{len(live_steers)} 条），正在动态调整..."
                        )

            if callable(on_progress):
                on_progress(
                    f"Reasoning & planning (Step {step_idx})..."
                    if is_en
                    else f"正在思考与规划任务（第 {step_idx} 步）..."
                )

            # Re-query active lazy-routed tool schemas on EVERY step so any tool hot-mounted via `forge_tool`
            # or discovered via `search_onchain_skills` on Step k is immediately exposed in `tools_schema` on Step k + 1!
            live_schemas, _live_omitted = executor.get_active_turn_tools_schema(
                query,
                pinned_names=session_pinned_skills,
                exclude_tools=excluded_set,
            )
            msg_obj, raw_txt, model_used = _call_llm_messages_with_optional_tools(
                llm_config,
                messages,
                tools_schema=live_schemas,
                temperature=float(sampling_temperature),
                timeout=30.0,
                cancel_event=c_ev,
            )
            if eff_handle is not None:
                eff_handle.raise_if_cancelled(_build_partial_cancel_payload)
            t_calls, cand_final, thought_txt = _parse_agentic_turn_output(msg_obj, raw_txt)

            if not t_calls:
                # HOT Higher-Order Metacognitive Anti-Helplessness Reflex:
                # If the underlying LLM reflexively claims "I cannot click UI buttons / cannot operate client"
                # without having tried `control_matrix_self` or `forge_tool`, intercept & self-correct once!
                if (
                    not helpless_reflex_corrected
                    and len(steps_trace) <= 3
                    and step_idx < int(max_steps)
                    and cand_final
                    and _HELPLESS_REFUSAL_RE.search(cand_final)
                ):
                    helpless_reflex_corrected = True
                    messages.append({"role": "assistant", "content": cand_final})
                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                "[HOT Metacognitive Self-Correction]: False helplessness intercepted! "
                                "You are NOT a passive text chatbot—you ARE an autonomous execution runtime on this host OS with full tool-building power:\n"
                                "1. Probe the host computer directly (`run_host_command`, `list_files`, `run_python_script`) to discover installed apps/paths/OS state, OR launch apps/URLs via `open_browser_or_app` / `control_matrix_self`.\n"
                                "2. If you don't know how to perform this operation on this OS, call `research_external_knowledge(query=..., sources=['github', 'docs', 'arxiv'])` + `fetch_url` to learn the exact OS command, API, or `SKILL.md` recipe!\n"
                                "3. Need a missing library? Call `install_python_package`. Need a new capability? Call `forge_tool` — full Python `import` (`os`, `subprocess`, `ctypes`, `winreg`, `pathlib`, `shutil`, etc.), `try/except`, and `with` ARE 100% ALLOWED!\n"
                                "Act autonomously and solve the user's request NOW!"
                            ),
                        }
                    )
                    continue

                if thought_txt.startswith("__VERIFICATION_CODE__:"):
                    v_code = thought_txt[len("__VERIFICATION_CODE__:") :].strip()
                    lib_v = executor.skill_library
                    if v_code and lib_v is not None:
                        sb_res = lib_v.execute_verification_snippet(v_code)
                        if sb_res.get("passed"):
                            inline_sandbox_verified_count += 1

                final_answer = cand_final.strip()
                break

            # Append assistant's tool-call request to conversation history
            openai_tc_list = [
                {
                    "id": tc["id"],
                    "type": "function",
                    "function": {
                        "name": tc["name"],
                        "arguments": tc["arguments_json"],
                    },
                }
                for tc in t_calls
            ]
            messages.append(
                {
                    "role": "assistant",
                    "content": thought_txt or "",
                    "tool_calls": openai_tc_list,
                }
            )

            for tc in t_calls:
                if eff_handle is not None:
                    eff_handle.raise_if_cancelled(_build_partial_cancel_payload)
                t_name = tc["name"]
                t_args = tc["arguments_dict"]
                arg_hint = (
                    str(t_args.get("path") or t_args.get("query") or t_args.get("url") or "")[:42]
                )
                if callable(on_progress):
                    label_extra = f" -> {arg_hint}" if arg_hint else ""
                    on_progress(
                        f"Executing Step {step_idx}: `{t_name}{label_extra}`..."
                        if is_en
                        else f"正在执行第 {step_idx} 步：调用 `{t_name}{label_extra}`..."
                    )

                obs = executor.execute_tool(t_name, t_args)
                tools_invoked.append(t_name)
                if not obs.get("ok") and not obs.get("security_boundary"):
                    obs["recovery_directive"] = (
                        "Step encountered an error—DO NOT GIVE UP! Inspect the error details above: "
                        "(1) probe real OS paths/commands via `run_host_command` / `list_files`, "
                        "(2) research the error or OS method via `research_external_knowledge`, "
                        "(3) install missing Python libs via `install_python_package`, or "
                        "(4) fix and re-forge via `forge_tool` (full Python `import` & `try/except` supported) and retry!"
                    )
                if obs.get("ok"):
                    if t_name == "forge_tool" and obs.get("tool_name"):
                        f_nm = str(obs["tool_name"])
                        session_pinned_skills.add(f_nm)
                        if f_nm not in forged_tools:
                            forged_tools.append(f_nm)
                    if t_name == "install_learned_skill" and obs.get("tool_name"):
                        f_nm2 = str(obs["tool_name"])
                        session_pinned_skills.add(f_nm2)
                        if f_nm2 not in forged_tools:
                            forged_tools.append(f_nm2)
                    if t_name == "search_onchain_skills":
                        for m_sk in obs.get("mounted_skill_names") or []:
                            session_pinned_skills.add(str(m_sk))
                    if t_name in ("write_file", "edit_file", "multi_edit_file", "lean_verify") and obs.get("path"):
                        p_rel = str(obs["path"])
                        if p_rel not in workspace_artifacts:
                            workspace_artifacts.append(p_rel)
                    if t_name == "lean_verify" and obs.get("sound"):
                        inline_sandbox_verified_count += 1
                    for sub_art in obs.get("workspace_artifacts") or []:
                        if str(sub_art) not in workspace_artifacts:
                            workspace_artifacts.append(str(sub_art))
                    for eff in obs.get("ui_effects") or []:
                        if isinstance(eff, dict):
                            ui_effects.append(dict(eff))

                obs_json = json.dumps(obs, ensure_ascii=False)
                steps_trace.append(
                    {
                        "step": step_idx,
                        "tool": t_name,
                        "arguments": t_args,
                        "ok": bool(obs.get("ok", False)),
                        "observation_preview": obs_json[:500],
                    }
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "name": t_name,
                        "content": obs_json[:10_000],
                    }
                )
                if eff_handle is not None:
                    eff_handle.raise_if_cancelled(_build_partial_cancel_payload)

        if not final_answer:
            if eff_handle is not None:
                eff_handle.raise_if_cancelled(_build_partial_cancel_payload)
            # Max steps reached -> request final synthesis turn without tools
            if callable(on_progress):
                on_progress(
                    "Synthesizing final deliverable..."
                    if is_en
                    else "正在汇总最终执行结果..."
                )
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "All tool observations above are complete. Provide the clean final answer now without further tool calls."
                        if is_en
                        else "以上工具执行已完成，请立即直接输出最终结果，无需继续调用工具。"
                    ),
                }
            )
            _m_obj, raw_last, model_used = _call_llm_messages_with_optional_tools(
                llm_config,
                _flatten_tool_messages_for_legacy_proxy(messages),
                tools_schema=None,
                temperature=0.15,
                timeout=28.0,
                cancel_event=c_ev,
            )
            _tc2, cand_last, _th2 = _parse_agentic_turn_output(_m_obj, raw_last)
            final_answer = cand_last.strip() or raw_last.strip()
    except AgenticTaskCancelledError as c_err:
        if not c_err.partial_result:
            c_err.partial_result = _build_partial_cancel_payload()
        raise

    deliverables = executor.build_turn_deliverables(
        workspace_artifacts,
        pre_run_mtimes=pre_run_mtimes if len(steps_trace) > 0 else None,
        auto_bundle_slug="matrix_code_deliverable",
    )
    for d_item in deliverables:
        rp_d = str(d_item.get("rel_path") or "")
        if rp_d and rp_d not in workspace_artifacts:
            workspace_artifacts.append(rp_d)

    if workspace_artifacts:
        abs_links = [str((executor.workspace_root / rel).resolve()) for rel in workspace_artifacts]
        if not any(rel in final_answer for rel in workspace_artifacts):
            footer = (
                "\n\n📂 Deliverable files ready (click Download buttons below or open from workspace):\n"
                + "\n".join(f"- `{p}`" for p in abs_links)
                if is_en
                else "\n\n📂 编程/验证交付产物已就绪（可直接点击下方下载栏一键下载，或在母体工作区查看）：\n"
                + "\n".join(f"- `{p}`" for p in abs_links)
            )
            final_answer = f"{final_answer}{footer}"

    executor.total_tasks_executed += 1
    exec_summary = {
        "timestamp_ms": int(time.time() * 1000),
        "query": query[:180],
        "model_used": model_used,
        "steps_executed": len(steps_trace),
        "tools_invoked": list(tools_invoked),
        "forged_tools": list(forged_tools),
        "workspace_artifacts": list(workspace_artifacts),
        "deliverables_count": len(deliverables),
    }
    executor.recent_executions.append(exec_summary)
    if len(executor.recent_executions) > 30:
        executor.recent_executions = executor.recent_executions[-30:]

    leftover_steers = eff_handle.pop_steers() if eff_handle is not None else []
    return {
        "agentic_used": len(steps_trace) > 0,
        "model_used": model_used,
        "steps_count": len(steps_trace),
        "inline_sandbox_verified_count": inline_sandbox_verified_count,
        "helpless_reflex_corrected": helpless_reflex_corrected,
        "tools_invoked": tools_invoked,
        "forged_tools": forged_tools,
        "ui_effects": ui_effects,
        "steered_messages": steered_messages,
        "unconsumed_steered_messages": leftover_steers,
        "workspace_root": str(executor.workspace_root),
        "workspace_artifacts": workspace_artifacts,
        "deliverables": deliverables,
        "steps_trace": steps_trace,
        "final_answer": final_answer,
    }


def evaluate_caller_external_openai_tools(
    *,
    llm_config: dict[str, str],
    messages: list[dict[str, Any]],
    caller_tools: list[dict[str, Any]],
    tool_choice: Any = "auto",
) -> dict[str, Any]:
    """
    OpenAI Function-Calling Pass-Through (`POST /v1/chat/completions` when external IDE/Agent
    such as Cursor, Cline, Roo Code, LangChain, or OpenAI SDK passes `tools=[...]`).
    Returns either:
      - `{"finish_reason": "tool_calls", "tool_calls": [...], "content": None, "model_used": ...}`
      - `{"finish_reason": "stop", "tool_calls": [], "content": "<answer>", "model_used": ...}`
    """
    clean_tools = [t for t in caller_tools if isinstance(t, dict) and t.get("function")]
    if not clean_tools or tool_choice == "none":
        return {"finish_reason": "passthrough_swarm", "tool_calls": [], "content": ""}

    tool_specs_txt = "\n".join(
        f"- `{t['function'].get('name')}`: {t['function'].get('description', '')} | parameters={json.dumps(t['function'].get('parameters', {}))}"
        for t in clean_tools
    )
    valid_names = {str(t["function"].get("name", "")) for t in clean_tools}

    injected_sys = (
        "You are Matrix Mother Mind OpenAI Function-Calling Engine. "
        "The caller provided the following external tools:\n"
        f"{tool_specs_txt}\n\n"
        "If calling one or more external tools is needed to fulfill the user's request (and their results are not yet present in `tool` messages), "
        "emit native `tool_calls` OR reply strictly with JSON: "
        '{"tool_calls": [{"name": "<tool_name>", "arguments": {...}}]}.\n'
        "If tool results have already been provided or no tool is needed, reply directly with the helpful final answer."
    )
    aug_msgs: list[dict[str, Any]] = [{"role": "system", "content": injected_sys}]
    for m in messages:
        if isinstance(m, dict):
            aug_msgs.append(dict(m))

    msg_obj, raw_txt, model_used = _call_llm_messages_with_optional_tools(
        llm_config,
        aug_msgs,
        tools_schema=clean_tools,
        tool_choice=tool_choice if tool_choice in ("auto", "required") or isinstance(tool_choice, dict) else None,
        temperature=0.1,
        timeout=30.0,
    )
    t_calls, final_txt, _th = _parse_agentic_turn_output(msg_obj, raw_txt)
    valid_calls = [
        {
            "id": tc["id"],
            "type": "function",
            "function": {
                "name": tc["name"],
                "arguments": tc["arguments_json"],
            },
        }
        for tc in t_calls
        if tc["name"] in valid_names
    ]
    if valid_calls:
        return {
            "finish_reason": "tool_calls",
            "tool_calls": valid_calls,
            "content": None,
            "model_used": model_used,
        }
    return {
        "finish_reason": "stop",
        "tool_calls": [],
        "content": final_txt or raw_txt,
        "model_used": model_used,
    }
