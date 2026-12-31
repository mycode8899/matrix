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

from datetime import datetime, timedelta, timezone
import html
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

from matrix.network_http import urlopen_smart
from matrix.skill_forge import (
    BaseCapabilityCtx,
    OnChainSkillLibrary,
    VerifiedSkillTool,
)
from matrix.skill_researcher import AutonomousSkillResearcher

WEEKDAY_EN = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)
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
            "name": "forge_tool",
            "description": (
                "Self-forge, AST-audit, unit-test, hot-mount, and permanently register a brand-new reusable "
                "real-world or self-control tool (`def tool_<name>(ctx, ...):`) or pure algorithmic skill (`def skill_<name>(...):`) "
                "whenever no existing tool directly fits the task! Inside `def tool_<name>(ctx, ...):`, compose any "
                "atomic capabilities via `ctx.self_control(action, params)`, `ctx.clear_conversation()`, "
                "`ctx.inspect_consciousness()`, `ctx.inspect_genome()`, `ctx.get_current_time()`, `ctx.get_chain_status()`, "
                "`ctx.web_search(q, max_results)`, `ctx.fetch_url(url)`, `ctx.list_files(subpath)`, `ctx.read_file(path)`, "
                "`ctx.write_file(path, content)`, `ctx.edit_file(path, target, replacement)`, `ctx.run_python_script(code)`, "
                "`ctx.json_loads(s)`, `ctx.json_dumps(obj)`, or `ctx.call_tool(other_name, ...)`. Once `forge_tool` succeeds, "
                "immediately invoke your newly forged tool on the next step—it is also gossiped & sealed on-chain for all Matrix nodes!"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": (
                            "Pure Python function definition (`def tool_<lowercase_name>(ctx, arg1, ...):` or "
                            "`def skill_<lowercase_name>(arg1, ...):`) using only safe Python & `ctx.*` methods (no `import`)."
                        ),
                    },
                    "test_code": {
                        "type": "string",
                        "description": (
                            "Mandatory `assert` unit test verifying the tool against pre-injected `ctx` "
                            "(e.g. `r = tool_my_helper(ctx, 'out.md', 'topic'); assert r['ok'] is True`)."
                        ),
                    },
                },
                "required": ["code", "test_code"],
            },
        },
    },
)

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
        chain_status_fn: Callable[[str], dict[str, Any]] | None = None,
        self_control_fn: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None,
        skill_library_getter: Callable[[], OnChainSkillLibrary] | None = None,
        on_tool_forged: Callable[[VerifiedSkillTool], None] | None = None,
        allow_loopback_fetch: bool = False,
        web_search_endpoint_override: str = "",
        dry_run_host_open: bool = False,
    ) -> None:
        self.workspace_root = Path(workspace_dir).expanduser().resolve()
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        eff_skills_dir = (
            Path(skills_dir).expanduser().resolve()
            if skills_dir is not None
            else (self.workspace_root.parent / "skills")
        )
        self.skill_researcher = AutonomousSkillResearcher(eff_skills_dir)
        self.dry_run_host_open = bool(dry_run_host_open)
        self._chain_status_fn = chain_status_fn
        self._self_control_fn = self_control_fn
        self._skill_library_getter = skill_library_getter
        self._on_tool_forged = on_tool_forged
        self.allow_loopback_fetch = bool(allow_loopback_fetch)
        self.web_search_endpoint_override = str(web_search_endpoint_override or "").strip()
        self.total_tasks_executed: int = 0
        self.total_tool_calls_executed: int = 0
        self.total_tools_self_forged: int = 0
        self.recent_executions: list[dict[str, Any]] = []

    @property
    def skill_library(self) -> OnChainSkillLibrary | None:
        if callable(self._skill_library_getter):
            return self._skill_library_getter()
        return None

    def get_unified_tools_schema(self) -> list[dict[str, Any]]:
        """
        Unified OpenAI Function-Calling catalog combining:
          1. All 9 atomic real-world primitives + `forge_tool` meta-forge, AND
          2. Every on-chain & live self-forged `tool_*` and `skill_*` in `OnChainSkillLibrary`!
        """
        schemas = list(BUILTIN_AGENT_TOOLS_SCHEMA)
        lib = self.skill_library
        if lib is not None:
            existing_names = {s["function"]["name"] for s in schemas}
            for dyn_s in lib.build_openai_tool_schemas():
                if dyn_s["function"]["name"] not in existing_names:
                    schemas.append(dyn_s)
        return schemas

    def set_workspace_dir(self, new_dir: str | Path) -> Path:
        p = Path(new_dir).expanduser().resolve()
        p.mkdir(parents=True, exist_ok=True)
        self.workspace_root = p
        return p

    def _resolve_workspace_path(self, rel_path: str) -> Path:
        clean = str(rel_path or ".").strip()
        if not clean:
            clean = "."
        # Strip accidental leading slash only if user wrote "/foo.py" intending workspace root?
        # No: reject absolute paths outside workspace_root strictly via `is_relative_to`!
        cand = (self.workspace_root / clean).resolve()
        if cand != self.workspace_root and not cand.is_relative_to(self.workspace_root):
            raise PermissionError(
                f"Path `{rel_path}` escapes controlled Agent Workspace `{self.workspace_root}`"
            )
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
            rel = str(child.relative_to(self.workspace_root)).replace("\\", "/")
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
            "path": str(fp.relative_to(self.workspace_root)).replace("\\", "/"),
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
        fp.parent.mkdir(parents=True, exist_ok=True)
        if append and fp.exists():
            with open(fp, "a", encoding="utf-8") as f:
                f.write(content)
        else:
            fp.write_text(content, encoding="utf-8")
        rel_norm = str(fp.relative_to(self.workspace_root)).replace("\\", "/")
        return {
            "ok": True,
            "action": "appended" if append else "written",
            "path": rel_norm,
            "absolute_path": str(fp),
            "bytes_written": len(content.encode("utf-8")),
            "total_lines": len(fp.read_text(encoding="utf-8", errors="replace").splitlines()),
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
        rel_norm = str(fp.relative_to(self.workspace_root)).replace("\\", "/")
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
            clean_env["PYTHONIOENCODING"] = "utf-8"
            clean_env["MPLBACKEND"] = "Agg"

            proc = subprocess.run(
                cmd,
                cwd=str(self.workspace_root),
                env=clean_env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_s,
            )
            return {
                "ok": proc.returncode == 0,
                "exit_code": proc.returncode,
                "stdout": (proc.stdout or "")[:8000],
                "stderr": (proc.stderr or "")[:4000],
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
        or open a desktop application cleanly across Windows, macOS, and Linux.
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
        if raw_target.lower() in generic_browser_words and not raw_app:
            eff_url = "https://www.bing.com"
        elif raw_target and not raw_target.startswith(("http://", "https://", "file://", "about:")):
            # Check if bare domain like `github.com` or `www.baidu.com`
            if re.match(r"^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(/.*)?$", raw_target):
                eff_url = f"https://{raw_target}"
            else:
                # Treated as app name if `raw_app` was empty, or search query in browser!
                if not raw_app and raw_target.lower() in (
                    "chrome",
                    "google chrome",
                    "safari",
                    "firefox",
                    "edge",
                    "microsoft edge",
                    "calculator",
                    "notepad",
                ):
                    raw_app = raw_target
                    eff_url = ""
                else:
                    eff_url = (
                        f"https://www.bing.com/search?q={urllib.parse.quote_plus(raw_target)}"
                    )
        else:
            eff_url = raw_target

        # Block dangerous local file:// paths pointing to wallet vault / keystore
        if eff_url.lower().startswith("file://") and any(
            sec in eff_url.lower() for sec in ("keystore_pqc", "wallets_vault")
        ):
            return {
                "ok": False,
                "security_boundary": True,
                "error": "Access to Matrix Post-Quantum keystore files via browser is forbidden",
            }

        plat = sys.platform
        if plat.startswith("win"):
            if raw_app and eff_url:
                planned_cmd = ["cmd", "/c", "start", "", raw_app, eff_url]
            elif raw_app:
                planned_cmd = ["cmd", "/c", "start", "", raw_app]
            else:
                planned_cmd = ["cmd", "/c", "start", "", eff_url or "https://www.bing.com"]
        elif plat == "darwin":
            if raw_app and eff_url:
                planned_cmd = ["open", "-a", raw_app, eff_url]
            elif raw_app:
                planned_cmd = ["open", "-a", raw_app]
            else:
                planned_cmd = ["open", eff_url or "https://www.bing.com"]
        else:
            if raw_app and eff_url:
                planned_cmd = [raw_app, eff_url]
            elif raw_app:
                planned_cmd = [raw_app]
            else:
                planned_cmd = ["xdg-open", eff_url or "https://www.bing.com"]

        if self.dry_run_host_open or bool(os.environ.get("MATRIX_NO_OS_OPEN")):
            return {
                "ok": True,
                "launched": True,
                "dry_run": True,
                "platform": plat,
                "target_url": eff_url,
                "app_name": raw_app,
                "resolved_command": planned_cmd,
            }

        launched_ok = False
        err_detail = ""
        try:
            if plat.startswith("win") and not raw_app and eff_url:
                os.startfile(eff_url)  # type: ignore[attr-defined]
                launched_ok = True
            else:
                subprocess.Popen(
                    planned_cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                launched_ok = True
        except Exception as exc:
            err_detail = str(exc)
            if eff_url:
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
            "resolved_command": planned_cmd,
            **({"error": err_detail} if not launched_ok and err_detail else {}),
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

        try:
            proc = subprocess.run(
                cmd_str,
                shell=True,
                cwd=str(self.workspace_root),
                env=clean_env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_s,
            )
            return {
                "ok": proc.returncode == 0,
                "command": cmd_str,
                "exit_code": proc.returncode,
                "stdout": (proc.stdout or "")[:8000],
                "stderr": (proc.stderr or "")[:4000],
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

    def tool_forge_tool(self, args: dict[str, Any]) -> dict[str, Any]:
        """
        Live Self-Expanding Tool Forge (`forge_tool`):
          1. Audits AST safety & 25,000-step loop bounds, and executes mandatory `assert` unit tests
             against `DeterministicMockCapabilityCtx` (`0` network/disk side-effects during verification);
          2. Hot-mounts the verified `tool_*` or `skill_*` immediately into `OnChainSkillLibrary`
             so the agent can call it on the very next ReAct step with `LiveAgenticCapabilityCtx`;
          3. Queues it for permanent on-chain `MatrixBlock` sealing AND triggers instant P2P gossip
             so every connected Matrix node learns the new tool automatically!
        """
        lib = self.skill_library
        if lib is None:
            return {"ok": False, "error": "OnChainSkillLibrary is not attached to executor"}
        code_str = str(args.get("code") or "").strip()
        test_str = str(args.get("test_code") or "").strip()
        if not code_str or not test_str:
            return {
                "ok": False,
                "error": "Both `code` (`def tool_xxx(ctx, ...):` or `def skill_xxx(...):`) and `test_code` (`assert ...`) are required",
            }
        verified = lib.queue_candidate_skill(code_str, test_str)
        self.total_tools_self_forged += 1
        if callable(self._on_tool_forged):
            try:
                self._on_tool_forged(verified)
            except Exception:
                pass
        return {
            "ok": True,
            "status": "tool_forged_and_hot_mounted",
            "tool_name": verified.name,
            "kind": verified.kind,
            "signature": verified.signature,
            "user_parameters": list(verified.user_arg_names),
            "ast_hash": verified.ast_hash,
            "queued_for_onchain_block": True,
            "hint": f"`{verified.name}` is now hot-mounted! Invoke `{verified.name}` directly on your next step.",
        }

    def execute_tool(self, name: str, arguments: dict[str, Any] | str | None) -> dict[str, Any]:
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
            "control_matrix_self": self.tool_control_matrix_self,
            "forge_tool": self.tool_forge_tool,
        }
        fn = dispatch.get(clean_name)
        if fn is not None:
            try:
                res = fn(parsed_args)
                return {"tool": clean_name, **res}
            except Exception as exc:
                return {"ok": False, "tool": clean_name, "error": str(exc)}

        # Check unified `OnChainSkillLibrary` (`tool_*` real-world tools & `skill_*` algorithmic tools)!
        lib = self.skill_library
        if lib is not None and clean_name in lib.skills:
            tool_meta = lib.skills[clean_name]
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
                return {
                    "ok": True,
                    "tool": clean_name,
                    "kind": tool_meta.kind,
                    "result": out_val,
                    "workspace_artifacts": list(live_ctx.written_artifacts),
                    "ui_effects": list(live_ctx.ui_effects),
                }
            except Exception as exc:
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

    def snapshot(self) -> dict[str, Any]:
        files_preview = self.tool_list_files({"subpath": "."}).get("entries", [])[:25]
        unified_schemas = self.get_unified_tools_schema()
        lib = self.skill_library
        onchain_and_forged = lib.list_skills() if lib is not None else []
        learned_sk = self.skill_researcher.list_learned_skills()
        return {
            "version": "matrix-unified-tool-forge/0.4.5",
            "workspace_root": str(self.workspace_root),
            "skills_root": str(self.skill_researcher.skills_root),
            "learned_skill_md_count": len(learned_sk),
            "learned_skill_mds": learned_sk,
            "atomic_primitives_count": len(BUILTIN_AGENT_TOOLS_SCHEMA),
            "builtin_tools_count": len(BUILTIN_AGENT_TOOLS_SCHEMA),
            "builtin_tools": [t["function"]["name"] for t in BUILTIN_AGENT_TOOLS_SCHEMA],
            "onchain_and_forged_tools_count": len(onchain_and_forged),
            "unified_total_tools_count": len(unified_schemas),
            "unified_tool_names": [t["function"]["name"] for t in unified_schemas],
            "total_tools_self_forged": self.total_tools_self_forged,
            "total_tasks_executed": self.total_tasks_executed,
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

    resp_data: dict[str, Any] | None = None
    try:
        req = urllib.request.Request(
            endpoint,
            data=json.dumps(_build_payload(bool(tools_schema)), ensure_ascii=False).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        with urlopen_smart(req, timeout=timeout) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as he:
        he.close()
        if tools_schema and he.code in (400, 404, 422, 501):
            # Fallback to JSON-prompted tool protocol without native `tools` field
            plain_msgs = _flatten_tool_messages_for_legacy_proxy(messages)
            req2 = urllib.request.Request(
                endpoint,
                data=json.dumps(_build_payload(False) | {"messages": plain_msgs}, ensure_ascii=False).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with urlopen_smart(req2, timeout=timeout) as resp2:
                resp_data = json.loads(resp2.read().decode("utf-8"))
        else:
            raise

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
        r"(打开|启动|运行|调起).{0,12}(浏览器|网页|chrome|safari|edge|firefox|应用|程序|软件|终端|命令行)|\b(open|launch|start).{0,14}(browser|chrome|safari|edge|firefox|app|application)\b",
        r"skill\.md|论文|arxiv|github|查文档|搜工具|执行命令|\b(run_host_command|open_browser_or_app|research_external_knowledge|install_learned_skill)\b",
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
    on_progress: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """
    Execute an Antigravity-style Multi-Step Autonomous ReAct & Self-Researching Loop:
      `Load Context -> Direct Tool / Host Actuator OR Research GitHub/Docs/arXiv -> Learn SKILL.md / Forge Tool -> Execute & Verify`
    """
    is_en = str(lang or "").lower().startswith("en")
    init_schemas = executor.get_unified_tools_schema()
    tools_desc_lines = [
        f"- `{t['function']['name']}`: {t['function']['description']} | params={json.dumps(t['function']['parameters']['properties'])}"
        for t in init_schemas
    ]
    tools_catalog_txt = "\n".join(tools_desc_lines)
    learned_skills_txt = executor.skill_researcher.prompt_catalog_block()
    active_files_txt = (
        f"Active Session Workspace Files (created/edited in earlier turns of this wallet's session): "
        + ", ".join(f"`{a}`" for a in active_artifacts)
        + "\n"
        if active_artifacts
        else ""
    )

    sys_prompt = (
        "You are Matrix Mother Mind V0.4.5 — a self-evolving, embodied autonomous agentic AI runtime with:\n"
        "  (A) Host Desktop, Browser & OS Actuators (`open_browser_or_app`, `run_host_command`, `run_python_script`),\n"
        "  (B) Proprioceptive Self-Control over Matrix Core (`control_matrix_self` / `ctx.self_control`),\n"
        "  (C) Autonomous Research & Skill Acquisition (`research_external_knowledge` across GitHub `SKILL.md` / repos, technical docs & arXiv papers + `install_learned_skill` + `read_learned_skill`), and\n"
        "  (D) Live Self-Expanding Tool & Skill Forge (`forge_tool`) + 4-Tier Multi-Turn Context Memory.\n"
        f"Controlled Workspace Directory: `{executor.workspace_root}` | Learned Skills Directory: `{executor.skill_researcher.skills_root}`\n"
        f"{active_files_txt}\n"
        f"{learned_skills_txt}"
        "UNIFIED AVAILABLE TOOLS:\n"
        f"{tools_catalog_txt}\n\n"
        "UNIVERSAL PROBLEM-SOLVING & ZERO-HELPLESSNESS MANDATE (CRITICAL):\n"
        "1. NEVER stop and excuse yourself with 'I cannot operate your device/browser', 'I have no desktop/browser permission', 'As an AI language model I cannot...', or 'Please do it manually'!\n"
        "2. BROWSER & DESKTOP TASKS: When asked to open a browser (e.g. '帮我打开浏览器', '用浏览器打开某网站') or launch a desktop app, immediately call `open_browser_or_app`! For deeper OS/browser CLI automation, use `run_host_command` or `run_python_script`.\n"
        "3. MATRIX CLIENT SELF-CONTROL: When asked to clear conversation, switch client UI language, open workspace folder, check client updates, start/stop mining, or inspect consciousness/genome, call `control_matrix_self`!\n"
        "4. ENCOUNTERING UNFAMILIAR / UNSOLVED PROBLEMS (AUTONOMOUS RESEARCH -> SKILL/TOOL -> EXECUTE):\n"
        "   Whenever a task lacks a direct existing tool or you hit an unfamiliar protocol/API/algorithm/error, DO NOT GIVE UP:\n"
        "   - Step A: Call `research_external_knowledge(query=..., sources=['github', 'docs', 'arxiv'])` (and `fetch_url` on discovered `SKILL.md` / README / docs / paper links) to learn how open-source tools, Agent `SKILL.md` playbooks, or papers solve it;\n"
        "   - Step B: Distill & persist reusable skills via `install_learned_skill(...)` and/or author & hot-mount a new executable tool via `forge_tool(...)`;\n"
        "   - Step C: Immediately execute the newly acquired skill/tool/script (`run_python_script` / `run_host_command` / forged `tool_*`), verify real output, and self-repair if any error occurs!\n"
        "5. To invoke tools, either emit native `tool_calls` OR reply strictly with JSON:\n"
        '   {"thought": "brief step plan", "tool_calls": [{"name": "<tool_name>", "arguments": {...}}]}\n'
        "6. Only wallet private-key exfiltration and unauthorized outbound MTX transfers are forbidden security red lines. For EVERYTHING else, find or build a way and execute it, then reply cleanly in "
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
    inline_sandbox_verified_count: int = 0
    helpless_reflex_corrected: bool = False
    model_used = f"{llm_config.get('provider', 'ollama')}:{llm_config.get('model_name', '')}"
    final_answer = ""

    _HELPLESS_REFUSAL_RE = re.compile(
        r"(无法(替[你您]|帮[你您]|直接)?(操作|打开|启动|控制|访问|运行|执行|清空|切换)|"
        r"没有.{0,16}(桌面|浏览器|设备|本地|系统|电脑|客户端|操作|执行).{0,8}权限|"
        r"不具备.{0,14}(打开|操作|控制|访问).{0,12}(浏览器|桌面|设备|电脑|系统)|"
        r"作为.{0,12}(AI|人工智能|语言模型|文本模型).{0,24}(无法|不能|没有)|"
        r"cannot (open|operate|control|launch|access) .{0,28}(browser|device|desktop|computer|application|client)|"
        r"(do not|don'?t) have .{0,18}(desktop|browser|device|system) permission|"
        r"cannot click .{0,20}button|as an ai .{0,24}(cannot|can'?t|unable))",
        flags=re.IGNORECASE,
    )

    for step_idx in range(1, max(1, int(max_steps)) + 1):
        if callable(on_progress):
            on_progress(
                f"Reasoning & planning (Step {step_idx})..."
                if is_en
                else f"正在思考与规划任务（第 {step_idx} 步）..."
            )

        # Re-query unified tool schemas on EVERY step so any tool hot-mounted via `forge_tool`
        # on Step k is immediately exposed in `tools_schema` on Step k + 1!
        live_schemas = executor.get_unified_tools_schema()
        msg_obj, raw_txt, model_used = _call_llm_messages_with_optional_tools(
            llm_config,
            messages,
            tools_schema=live_schemas,
            temperature=0.15,
            timeout=30.0,
        )
        t_calls, cand_final, thought_txt = _parse_agentic_turn_output(msg_obj, raw_txt)

        if not t_calls:
            # HOT Higher-Order Metacognitive Anti-Helplessness Reflex:
            # If the underlying LLM reflexively claims "I cannot click UI buttons / cannot operate client"
            # without having tried `control_matrix_self` or `forge_tool`, intercept & self-correct once!
            if (
                not helpless_reflex_corrected
                and not steps_trace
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
                            "You ARE an embodied autonomous execution runtime on the user's machine—you DO have live host, browser, research, and self-forging capabilities:\n"
                            "1. To open a browser or desktop app -> call `open_browser_or_app` immediately!\n"
                            "2. To run OS/CLI/browser automation -> call `run_host_command` or `run_python_script`!\n"
                            "3. To operate Matrix Core itself (clear conversation, switch UI language, open workspace, check updates, inspect consciousness) -> call `control_matrix_self`!\n"
                            "4. If you lack a specialized method/tool -> call `research_external_knowledge(query=..., sources=['github', 'docs', 'arxiv'])` to find GitHub `SKILL.md` skills, docs, or papers, save/build via `install_learned_skill` / `forge_tool`, and execute! "
                            "Invoke the appropriate tool NOW instead of refusing!"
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
            t_name = tc["name"]
            t_args = tc["arguments_dict"]
            tools_invoked.append(t_name)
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
            if obs.get("ok"):
                if t_name == "forge_tool" and obs.get("tool_name"):
                    f_nm = str(obs["tool_name"])
                    if f_nm not in forged_tools:
                        forged_tools.append(f_nm)
                if t_name == "install_learned_skill" and obs.get("tool_name"):
                    f_nm2 = str(obs["tool_name"])
                    if f_nm2 not in forged_tools:
                        forged_tools.append(f_nm2)
                if t_name in ("write_file", "edit_file") and obs.get("path"):
                    p_rel = str(obs["path"])
                    if p_rel not in workspace_artifacts:
                        workspace_artifacts.append(p_rel)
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

    if not final_answer:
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
        )
        _tc2, cand_last, _th2 = _parse_agentic_turn_output(_m_obj, raw_last)
        final_answer = cand_last.strip() or raw_last.strip()

    if workspace_artifacts:
        abs_links = [str((executor.workspace_root / rel).resolve()) for rel in workspace_artifacts]
        if not any(rel in final_answer for rel in workspace_artifacts):
            footer = (
                "\n\n📂 Workspace files saved:\n" + "\n".join(f"- `{p}`" for p in abs_links)
                if is_en
                else "\n\n📂 已保存至母体工作区文件：\n" + "\n".join(f"- `{p}`" for p in abs_links)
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
    }
    executor.recent_executions.append(exec_summary)
    if len(executor.recent_executions) > 30:
        executor.recent_executions = executor.recent_executions[-30:]

    return {
        "agentic_used": len(steps_trace) > 0,
        "model_used": model_used,
        "steps_count": len(steps_trace),
        "inline_sandbox_verified_count": inline_sandbox_verified_count,
        "helpless_reflex_corrected": helpless_reflex_corrected,
        "tools_invoked": tools_invoked,
        "forged_tools": forged_tools,
        "ui_effects": ui_effects,
        "workspace_root": str(executor.workspace_root),
        "workspace_artifacts": workspace_artifacts,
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
