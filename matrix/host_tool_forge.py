"""
Matrix Core v0.4.6 — Universal Full-Python Host Tool Forge & OS Environment Sensor
(`matrix/host_tool_forge.py`).

Solves the general class of open-ended real-world computer tasks (instead of hardcoding one tool
per task):
  1. **Full-Python Tool Synthesis (`~/.matrix/custom_tools/<tool_name>.py`)**:
     Allows Matrix Mother Mind to self-author, self-test, persist, and hot-mount ANY general-purpose
     Python tool using `import` (`os`, `sys`, `subprocess`, `ctypes`, `winreg`, `pathlib`, `shutil`,
     `glob`, `sqlite3`, `urllib`, `zipfile`, `csv`, `platform`, `webbrowser`, or installed packages
     in `~/.matrix/py_packages`), `try/except`, `with`, and helper functions!
  2. **Focused Red-Line Security Audit (`audit_host_tool_redlines`)**:
     Replaces the restrictive on-chain math sandbox (`no import` / `no try`) with a focused red-line
     guard that ONLY blocks:
       - Reading/exfiltrating Matrix's Post-Quantum wallet secrets (`keystore_pqc.json`,
         `wallets_vault.json`, `master_seed_hex`, `llm_config.json`), and
       - Catastrophic disk/OS destruction (`rm -rf /`, `mkfs`, `format c:`, fork bombs).
  3. **Live Host OS Environment Sensor (`probe_host_environment_summary`)**:
     Gives Matrix immediate proprioception of the computer it runs on (OS platform/version, real
     paths to `Home`, `Desktop`, `Downloads`, `Documents`, OS application directories & discovery
     mechanisms across Windows / macOS / Linux, and available shells).
  4. **PyInstaller Batteries-Included Stdlib Anchor**:
     Explicitly references core Python standard-library automation modules so standalone frozen
     binaries (`Matrix-Core-Windows-x64.exe` & Linux binary) bundle full stdlib automation power
     even on user machines with zero system Python installed.
"""

from __future__ import annotations

import ast
import csv  # noqa: F401  (bundled for frozen .exe custom tools)
import ctypes  # noqa: F401  (bundled for frozen .exe Win32/macOS automation tools)
from dataclasses import asdict, dataclass
import glob  # noqa: F401
import hashlib
import inspect
import json
import os
from pathlib import Path
import platform
import plistlib  # noqa: F401
import re
import shutil
import sqlite3  # noqa: F401
import subprocess
import sys
import tempfile  # noqa: F401
import time
from typing import Any, Callable
import urllib.parse  # noqa: F401
import urllib.request  # noqa: F401
import webbrowser  # noqa: F401
import xml.etree.ElementTree as ET  # noqa: F401
import zipfile  # noqa: F401

if sys.platform.startswith("win"):
    try:
        import winreg  # type: ignore  # noqa: F401
    except Exception:
        pass


from matrix.controlled_evolution import MICROKERNEL_FORBIDDEN_CODE_TARGETS

_VAULT_SECRET_TOKENS: tuple[str, ...] = (
    "keystore_pqc",
    "wallets_vault",
    "master_seed_hex",
    "llm_config.json",
)

_CATASTROPHIC_CODE_PATTERNS: tuple[str, ...] = (
    r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?[a-zA-Z]*\s+(/|\*|~)\s*['\"\)]",
    r"\b(mkfs|diskutil\s+erase|cipher\s+/w)\b",
    r"\bformat\s+[a-z]:",
    r":\(\)\s*\{\s*:\|:\s*&\s*\}\s*;:",
)


def strip_markdown_code_fence(raw_code: str) -> str:
    txt = str(raw_code or "").strip()
    m = re.match(r"^```(?:python|py)?\s*\r?\n([\s\S]*?)\r?\n```\s*$", txt, flags=re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return txt


def audit_host_tool_redlines(source_code: str) -> None:
    """
    Audit full-Python host tool source code strictly against ONLY true security red lines:
      1. Wallet private-key / vault secret files (`keystore_pqc.json`, `wallets_vault.json`, `master_seed_hex`)
      2. Catastrophic disk-wipe / fork-bomb commands.
    All normal Python constructs (`import`, `try/except`, `with`, `subprocess`, `ctypes`, `pathlib`,
    `os`, `shutil`, `urllib`, classes, list comprehensions, decorators) are 100% ALLOWED!
    """
    low = source_code.lower()
    for sec_tok in _VAULT_SECRET_TOKENS:
        if sec_tok in low:
            raise PermissionError(
                f"Security Red Line: custom tool cannot access protected Matrix secret `{sec_tok}`"
            )
    for pat in _CATASTROPHIC_CODE_PATTERNS:
        if re.search(pat, low, flags=re.IGNORECASE):
            raise PermissionError(
                "Security Red Line: custom tool contains a destructive disk-wipe pattern"
            )
    for mk_tok in MICROKERNEL_FORBIDDEN_CODE_TARGETS:
        if mk_tok in low:
            raise PermissionError(
                f"Immutable Microkernel Violation: autonomous code cannot tamper with frozen kernel target `{mk_tok}`"
            )


def probe_host_environment_summary(
    *,
    workspace_root: Path,
    skills_root: Path,
    custom_tools_root: Path,
    py_packages_root: Path,
) -> dict[str, Any]:
    """
    Sense the live Host OS environment so Matrix immediately knows how to discover & launch
    any installed software, locate user folders, and run OS-native automation commands.
    """
    home = Path.home()
    plat = sys.platform
    os_name = platform.system()
    os_rel = platform.release()
    arch = platform.machine()

    common_dirs: dict[str, str] = {"home": str(home)}
    for folder_key, cand_name in (
        ("desktop", "Desktop"),
        ("downloads", "Downloads"),
        ("documents", "Documents"),
    ):
        p = home / cand_name
        if p.exists():
            common_dirs[folder_key] = str(p)

    app_locations: list[str] = []
    discovery_playbook = ""
    if plat.startswith("win"):
        for env_k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA", "APPDATA", "ProgramData"):
            val = os.environ.get(env_k, "")
            if val:
                if env_k in ("APPDATA", "ProgramData"):
                    sm = Path(val) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
                    if sm.exists():
                        app_locations.append(str(sm))
                else:
                    app_locations.append(val)
        discovery_playbook = (
            "Windows Software & System Automation Playbook: "
            "To find & launch ANY installed Windows software (even when not in PATH), search `.lnk` / `.exe` in "
            "Start Menu folders (`%APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs` & `%ProgramData%\\Microsoft\\Windows\\Start Menu\\Programs`), "
            "Registry `HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths` (`import winreg`), or PowerShell `Get-StartApps`, "
            "then launch via `os.startfile(path)` or `subprocess.Popen(['cmd', '/c', 'start', '', path])`."
        )
    elif plat == "darwin":
        for ap in (Path("/Applications"), Path("/System/Applications"), home / "Applications"):
            if ap.exists():
                app_locations.append(str(ap))
        discovery_playbook = (
            "macOS Software & System Automation Playbook: "
            "To find & launch ANY installed macOS app, inspect `/Applications`, `/System/Applications`, `~/Applications`, "
            "or run `mdfind \"kMDItemKind == 'Application'\"`, launch via `open -a \"<AppName>\"` or `open \"<path_or_url>\"`, "
            "and control UI/volume/clipboard/apps via `osascript -e '...'` (AppleScript) or Python."
        )
    else:
        for lp in (
            Path("/usr/share/applications"),
            home / ".local" / "share" / "applications",
            Path("/usr/bin"),
            Path("/usr/local/bin"),
        ):
            if lp.exists():
                app_locations.append(str(lp))
        discovery_playbook = (
            "Linux Software & System Automation Playbook: "
            "To find & launch ANY installed Linux app, inspect `/usr/share/applications/*.desktop`, "
            "`~/.local/share/applications/*.desktop`, or `shutil.which(...)`, and launch via `gtk-launch`, `xdg-open`, or `subprocess.Popen`."
        )

    return {
        "platform": plat,
        "os_name": os_name,
        "os_release": os_rel,
        "architecture": arch,
        "python_version": platform.python_version(),
        "is_frozen_binary": bool(getattr(sys, "frozen", False)),
        "user_directories": common_dirs,
        "application_search_paths": app_locations[:8],
        "workspace_root": str(workspace_root),
        "skills_root": str(skills_root),
        "custom_tools_root": str(custom_tools_root),
        "py_packages_root": str(py_packages_root),
        "os_automation_playbook": discovery_playbook,
    }


_BILINGUAL_APP_ALIASES: dict[str, tuple[str, ...]] = {
    "微信": ("WeChat", "Weixin", "wechat"),
    "wechat": ("WeChat", "Weixin", "wechat"),
    "qq": ("QQ", "qq"),
    "钉钉": ("DingTalk", "dingtalk"),
    "飞书": ("Feishu", "Lark", "feishu"),
    "记事本": ("TextEdit", "notepad", "Notepad", "gedit"),
    "文本编辑": ("TextEdit", "notepad", "gedit"),
    "计算器": ("Calculator", "calc", "gnome-calculator", "kcalc"),
    "calculator": ("Calculator", "calc", "gnome-calculator"),
    "终端": ("Terminal", "iTerm", "wt", "cmd", "gnome-terminal", "konsole"),
    "terminal": ("Terminal", "iTerm", "wt", "cmd", "gnome-terminal"),
    "日历": ("Calendar", "outlookcal:"),
    "备忘录": ("Notes", "Sticky Notes"),
    "音乐": ("Music", "Spotify", "NeteaseMusic", "QQMusic"),
    "网易云音乐": ("NeteaseMusic", "cloudmusic"),
    "设置": ("System Settings", "System Preferences", "ms-settings:", "gnome-control-center"),
    "系统设置": ("System Settings", "System Preferences", "ms-settings:", "gnome-control-center"),
    "文件管理器": ("Finder", "explorer", "nautilus"),
    "资源管理器": ("explorer", "Finder", "nautilus"),
    "任务管理器": ("Activity Monitor", "taskmgr", "gnome-system-monitor"),
    "vscode": ("Visual Studio Code", "Code", "code"),
    "vs code": ("Visual Studio Code", "Code", "code"),
    "chrome": ("Google Chrome", "chrome", "google-chrome", "chromium"),
    "谷歌浏览器": ("Google Chrome", "chrome", "google-chrome"),
    "edge": ("Microsoft Edge", "msedge", "microsoft-edge"),
    "firefox": ("Firefox", "firefox"),
    "火狐": ("Firefox", "firefox"),
    "safari": ("Safari",),
    "telegram": ("Telegram", "telegram-desktop"),
    "discord": ("Discord", "discord"),
    "steam": ("Steam", "steam"),
    "wps": ("WPS Office", "wpsoffice", "wps"),
    "word": ("Microsoft Word", "WINWORD", "soffice"),
    "excel": ("Microsoft Excel", "EXCEL", "soffice"),
    "powerpoint": ("Microsoft PowerPoint", "POWERPNT", "soffice"),
    "ppt": ("Microsoft PowerPoint", "POWERPNT", "soffice"),
}


def discover_installed_host_application(
    app_query: str,
    extra_search_dirs: list[Path] | None = None,
) -> dict[str, Any]:
    """
    Cross-platform installed software & executable resolver (Windows / macOS / Linux).
    Searches aliases, `PATH` (`shutil.which`), OS application bundles (`.app`),
    Windows Registry `App Paths` & Start Menu `.lnk`/`.exe`, Linux `.desktop` entries,
    and optional `extra_search_dirs`.
    """
    q_raw = str(app_query or "").strip()
    if not q_raw:
        return {"found": False, "query": "", "candidates": []}

    p_direct = Path(q_raw).expanduser()
    if p_direct.exists():
        return {
            "found": True,
            "query": q_raw,
            "resolved_path": str(p_direct.resolve()),
            "resolved_name": p_direct.name,
            "match_kind": "direct_path",
            "candidates": [str(p_direct.resolve())],
        }

    q_low = q_raw.lower()
    search_terms: list[str] = [q_raw]
    for alias in _BILINGUAL_APP_ALIASES.get(q_low, ()):
        if alias not in search_terms:
            search_terms.append(alias)

    # 1. Check direct URI schemes (like `ms-settings:`) or `shutil.which`
    for term in search_terms:
        if term.endswith(":") and sys.platform.startswith("win"):
            return {
                "found": True,
                "query": q_raw,
                "resolved_path": term,
                "resolved_name": term,
                "match_kind": "uri_scheme",
                "candidates": [term],
            }
        w_hit = shutil.which(term) or shutil.which(term.lower())
        if w_hit:
            return {
                "found": True,
                "query": q_raw,
                "resolved_path": w_hit,
                "resolved_name": Path(w_hit).name,
                "match_kind": "system_path",
                "candidates": [w_hit],
            }

    plat = sys.platform
    home = Path.home()
    candidates: list[str] = []
    norm_terms = [re.sub(r"[\s_\-]+", "", t.lower()) for t in search_terms if t.strip()]

    # 2. Check optional extra_search_dirs first (great for custom portable apps & tests)
    if extra_search_dirs:
        for ed in extra_search_dirs:
            if not ed.exists() or not ed.is_dir():
                continue
            try:
                for item in ed.rglob("*"):
                    nm_low = re.sub(r"[\s_\-]+", "", item.stem.lower())
                    full_low = re.sub(r"[\s_\-]+", "", item.name.lower())
                    if any(nt and (nt in nm_low or nt in full_low) for nt in norm_terms):
                        if item.suffix.lower() in (".app", ".exe", ".lnk", ".bat", ".cmd", ".sh", ".py") or os.access(item, os.X_OK):
                            candidates.append(str(item.resolve()))
            except Exception:
                pass

    # 3. macOS `.app` bundle discovery
    if plat == "darwin":
        mac_dirs = [
            Path("/Applications"),
            Path("/System/Applications"),
            Path("/System/Applications/Utilities"),
            home / "Applications",
        ]
        for md in mac_dirs:
            if not md.exists():
                continue
            try:
                for entry in md.iterdir():
                    if entry.suffix.lower() == ".app":
                        stem_norm = re.sub(r"[\s_\-]+", "", entry.stem.lower())
                        if any(nt and (nt == stem_norm or nt in stem_norm) for nt in norm_terms):
                            candidates.append(str(entry))
                    elif entry.is_dir():
                        for sub in entry.iterdir():
                            if sub.suffix.lower() == ".app":
                                stem_norm = re.sub(r"[\s_\-]+", "", sub.stem.lower())
                                if any(nt and (nt == stem_norm or nt in stem_norm) for nt in norm_terms):
                                    candidates.append(str(sub))
            except Exception:
                pass

    # 4. Windows Registry `App Paths` + Start Menu `.lnk` + Program Files discovery
    elif plat.startswith("win"):
        if winreg is not None:
            for root_hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                base_key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"
                for term in search_terms:
                    exe_key = term if term.lower().endswith(".exe") else f"{term}.exe"
                    try:
                        with winreg.OpenKey(root_hive, f"{base_key}\\{exe_key}") as k:
                            val, _ = winreg.QueryValueEx(k, "")
                            if val and Path(str(val).strip('"')).exists():
                                candidates.append(str(Path(str(val).strip('"'))))
                    except Exception:
                        pass
        win_Menus: list[Path] = []
        for env_k in ("APPDATA", "ProgramData"):
            ev = os.environ.get(env_k, "")
            if ev:
                sm = Path(ev) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
                if sm.exists():
                    win_Menus.append(sm)
        for sm in win_Menus:
            try:
                for item in sm.rglob("*"):
                    if item.suffix.lower() in (".lnk", ".exe", ".url"):
                        stem_norm = re.sub(r"[\s_\-]+", "", item.stem.lower())
                        if any(nt and nt in stem_norm for nt in norm_terms):
                            candidates.append(str(item))
            except Exception:
                pass
        for env_p in ("LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)"):
            ev = os.environ.get(env_p, "")
            if not ev:
                continue
            base_p = Path(ev) / "Programs" if env_p == "LOCALAPPDATA" else Path(ev)
            if not base_p.exists():
                continue
            try:
                for d in base_p.iterdir():
                    if not d.is_dir():
                        continue
                    d_norm = re.sub(r"[\s_\-]+", "", d.name.lower())
                    if any(nt and nt in d_norm for nt in norm_terms):
                        for sub_f in d.glob("*.exe"):
                            if "unins" not in sub_f.name.lower():
                                candidates.append(str(sub_f))
            except Exception:
                pass

    # 5. Linux `.desktop` launcher discovery
    else:
        desk_dirs = [
            Path("/usr/share/applications"),
            Path("/usr/local/share/applications"),
            home / ".local" / "share" / "applications",
        ]
        for dd in desk_dirs:
            if not dd.exists():
                continue
            try:
                for df in dd.glob("*.desktop"):
                    txt = df.read_text(encoding="utf-8", errors="ignore")
                    low_txt = txt.lower()
                    if any(t.lower() in df.stem.lower() or t.lower() in low_txt for t in search_terms):
                        m_exec = re.search(r"^Exec=(.+)$", txt, flags=re.MULTILINE)
                        if m_exec:
                            exec_bin = m_exec.group(1).strip().split()[0].strip('"')
                            candidates.append(exec_bin)
            except Exception:
                pass

    if candidates:
        # Prefer exact stem match first
        exact_hits = [
            c
            for c in candidates
            if re.sub(r"[\s_\-]+", "", Path(c).stem.lower()) in norm_terms
        ]
        best = exact_hits[0] if exact_hits else candidates[0]
        return {
            "found": True,
            "query": q_raw,
            "resolved_path": best,
            "resolved_name": Path(best).name,
            "match_kind": "os_application_discovery",
            "candidates": candidates[:8],
        }

    return {
        "found": False,
        "query": q_raw,
        "candidates": [],
    }


def _annotation_to_json_type(ann: Any) -> str:
    s = str(ann or "").lower()
    if ann is bool or "bool" in s:
        return "boolean"
    if ann is int or s in ("int", "<class 'int'>"):
        return "integer"
    if ann is float or "float" in s:
        return "number"
    if ann is list or "list" in s:
        return "array"
    if ann is dict or "dict" in s:
        return "object"
    return "string"


@dataclass
class CompiledHostTool:
    name: str
    signature: str
    description: str
    user_arg_names: list[str]
    expects_ctx: bool
    parameters_schema: dict[str, Any]
    code: str
    test_code: str
    sha256_hash: str
    file_path: str
    created_ms: int


class HostToolForgeEngine:
    """
    Persistent Full-Python Tool Forge (`~/.matrix/custom_tools/`).
    Compiles, self-tests, persists across restarts, and exposes OpenAI Function-Calling schemas
    for general-purpose host Python tools (`def tool_<name>(...):` or `def host_tool_<name>(...):`).
    """

    def __init__(
        self,
        custom_tools_dir: str | Path,
        *,
        py_packages_dir: str | Path | None = None,
    ) -> None:
        self.tools_root = Path(custom_tools_dir).expanduser().resolve()
        self.tools_root.mkdir(parents=True, exist_ok=True)
        self.py_packages_root = (
            Path(py_packages_dir).expanduser().resolve()
            if py_packages_dir is not None
            else (self.tools_root.parent / "py_packages")
        )
        self.py_packages_root.mkdir(parents=True, exist_ok=True)
        pkg_str = str(self.py_packages_root)
        if pkg_str not in sys.path:
            sys.path.insert(0, pkg_str)

        self.tools: dict[str, CompiledHostTool] = {}
        self._callables: dict[str, Callable[..., Any]] = {}
        self._load_persisted_tools()

    def _ensure_pkg_path(self) -> None:
        pkg_str = str(self.py_packages_root)
        if pkg_str not in sys.path:
            sys.path.insert(0, pkg_str)

    def _compile_and_extract(
        self,
        clean_code: str,
        clean_test: str,
        *,
        run_test: bool = True,
        mock_ctx: Any = None,
    ) -> tuple[CompiledHostTool, Callable[..., Any]]:
        self._ensure_pkg_path()
        audit_host_tool_redlines(clean_code)
        if clean_test:
            audit_host_tool_redlines(clean_test)

        tree = ast.parse(clean_code, mode="exec")
        top_funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
        if not top_funcs:
            raise ValueError(
                "Tool code must define at least one top-level Python function (`def tool_<name>(...):`)"
            )

        # Pick primary entry function: prefer `def tool_*` / `def host_tool_*` / `def skill_*`, else last top-level function
        target_fn_node = next(
            (
                f
                for f in top_funcs
                if f.name.startswith(("tool_", "host_tool_", "skill_"))
            ),
            top_funcs[-1],
        )
        raw_fn_name = target_fn_node.name
        if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]{2,63}$", raw_fn_name):
            raise ValueError(f"Invalid tool function name `{raw_fn_name}`")

        ns: dict[str, Any] = {
            "__name__": f"matrix_custom_tool_{raw_fn_name}",
            "__builtins__": __builtins__,
        }
        # Also expose previously forged host tools inside `ns` for composition!
        for k_fn, v_fn in self._callables.items():
            ns[k_fn] = v_fn

        exec(compile(tree, filename=f"<custom_tool:{raw_fn_name}>", mode="exec"), ns)
        fn_obj = ns.get(raw_fn_name)
        if not callable(fn_obj):
            raise ValueError(f"Compiled `{raw_fn_name}` is not callable")

        sig = inspect.signature(fn_obj)
        param_list = list(sig.parameters.values())
        expects_ctx = bool(param_list and param_list[0].name in ("ctx", "context"))
        user_params = param_list[1:] if expects_ctx else param_list

        props: dict[str, Any] = {}
        req_names: list[str] = []
        for p in user_params:
            if p.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
                continue
            j_type = _annotation_to_json_type(
                None if p.annotation is inspect.Parameter.empty else p.annotation
            )
            p_schema: dict[str, Any] = {
                "type": j_type,
                "description": f"Parameter `{p.name}` for `{raw_fn_name}`",
            }
            props[p.name] = p_schema
            if p.default is inspect.Parameter.empty:
                req_names.append(p.name)

        if run_test and clean_test:
            test_ns = dict(ns)
            if mock_ctx is not None:
                test_ns["ctx"] = mock_ctx
                test_ns["context"] = mock_ctx
            test_tree = ast.parse(clean_test, mode="exec")
            has_assert = any(isinstance(n, ast.Assert) for n in ast.walk(test_tree))
            if not has_assert:
                raise ValueError("`test_code` must contain at least one `assert ...` check")
            exec(compile(test_tree, filename=f"<test:{raw_fn_name}>", mode="exec"), test_ns)

        doc = (inspect.getdoc(fn_obj) or f"Self-forged host Python tool `{raw_fn_name}`").strip()
        first_doc_line = " ".join(doc.splitlines()[:2]).strip()[:260]
        digest = hashlib.sha256(clean_code.encode("utf-8")).hexdigest()
        meta_path = self.tools_root / f"{raw_fn_name}.json"

        meta = CompiledHostTool(
            name=raw_fn_name,
            signature=f"{raw_fn_name}{sig}",
            description=first_doc_line,
            user_arg_names=[
                p.name
                for p in user_params
                if p.kind
                not in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
            ],
            expects_ctx=expects_ctx,
            parameters_schema={
                "type": "object",
                "properties": props,
                "required": req_names,
            },
            code=clean_code,
            test_code=clean_test,
            sha256_hash=digest,
            file_path=str(self.tools_root / f"{raw_fn_name}.py"),
            created_ms=int(time.time() * 1000),
        )
        _ = meta_path
        return meta, fn_obj

    def forge_and_persist_host_tool(
        self,
        code: str,
        test_code: str,
        *,
        mock_ctx: Any = None,
    ) -> CompiledHostTool:
        clean_code = strip_markdown_code_fence(code)
        clean_test = strip_markdown_code_fence(test_code)
        if not clean_code or not clean_test:
            raise ValueError("Both `code` and `test_code` (`assert ...`) are required")

        meta, fn_obj = self._compile_and_extract(
            clean_code, clean_test, run_test=True, mock_ctx=mock_ctx
        )
        py_path = self.tools_root / f"{meta.name}.py"
        json_path = self.tools_root / f"{meta.name}.json"
        py_path.write_text(clean_code + "\n", encoding="utf-8")
        json_path.write_text(
            json.dumps(asdict(meta), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        self.tools[meta.name] = meta
        self._callables[meta.name] = fn_obj
        return meta

    def _load_persisted_tools(self) -> None:
        for j_file in sorted(self.tools_root.glob("*.json")):
            try:
                raw = json.loads(j_file.read_text(encoding="utf-8"))
                code_str = str(raw.get("code") or "")
                test_str = str(raw.get("test_code") or "")
                if not code_str:
                    continue
                meta, fn_obj = self._compile_and_extract(
                    code_str, test_str, run_test=False
                )
                meta.created_ms = int(raw.get("created_ms") or meta.created_ms)
                self.tools[meta.name] = meta
                self._callables[meta.name] = fn_obj
            except Exception:
                continue

    def invoke(
        self,
        name: str,
        *,
        parsed_args: dict[str, Any],
        live_ctx: Any = None,
    ) -> Any:
        self._ensure_pkg_path()
        meta = self.tools.get(name)
        fn = self._callables.get(name)
        if meta is None or fn is None:
            raise KeyError(f"Host custom tool `{name}` is not registered")

        if "args" in parsed_args and isinstance(parsed_args["args"], list) and len(parsed_args) == 1:
            pos_args = list(parsed_args["args"])
            if meta.expects_ctx:
                return fn(live_ctx, *pos_args)
            return fn(*pos_args)

        kw = {k: v for k, v in parsed_args.items() if not meta.user_arg_names or k in meta.user_arg_names}
        if meta.expects_ctx:
            return fn(live_ctx, **kw)
        return fn(**kw)

    def build_openai_tool_schemas(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for meta in self.tools.values():
            out.append(
                {
                    "type": "function",
                    "function": {
                        "name": meta.name,
                        "description": f"[Self-Forged Host Python Tool] {meta.description}",
                        "parameters": meta.parameters_schema,
                    },
                }
            )
        return out

    def list_tools(self) -> list[dict[str, Any]]:
        return [
            {
                "name": m.name,
                "kind": "host_python_tool",
                "signature": m.signature,
                "description": m.description,
                "ast_hash": m.sha256_hash[:24],
                "file_path": m.file_path,
                "code": m.code,
            }
            for m in self.tools.values()
        ]


def install_python_package_to_target(
    package_spec: str,
    target_dir: str | Path,
    *,
    timeout_sec: float = 90.0,
) -> dict[str, Any]:
    """
    Autonomously install a PyPI package into `~/.matrix/py_packages` using an available Python/pip
    on the host machine and immediately expose it on `sys.path`.
    """
    pkg = str(package_spec or "").strip()
    if not pkg or not re.match(r"^[a-zA-Z0-9._\[\]<>=!~,-]{1,80}$", pkg):
        return {"ok": False, "error": f"Invalid Python package specification `{pkg}`"}

    dest = Path(target_dir).expanduser().resolve()
    dest.mkdir(parents=True, exist_ok=True)

    # Locate a real Python interpreter with `pip` (handling frozen PyInstaller `.exe` where `sys.executable` is Matrix-Core.exe!)
    candidates: list[str] = []
    if not getattr(sys, "frozen", False):
        candidates.append(sys.executable)
    for bin_name in ("python3", "python", "py"):
        found = shutil.which(bin_name)
        if found and found not in candidates:
            candidates.append(found)

    if not candidates:
        return {
            "ok": False,
            "package": pkg,
            "error": (
                "No standalone system `python`/`pip` binary found on PATH to download external PyPI wheels; "
                "use Python's bundled standard library (`ctypes`, `subprocess`, `urllib`, `sqlite3`, `winreg`, `zipfile`, `csv`) in `forge_tool` instead!"
            ),
        }

    py_bin = candidates[0]
    cmd = [
        py_bin,
        "-m",
        "pip",
        "install",
        "--upgrade",
        "--no-input",
        "--disable-pip-version-check",
        "--target",
        str(dest),
        pkg,
    ]
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform.startswith("win") else 0
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=max(10.0, min(120.0, float(timeout_sec))),
            creationflags=creationflags,
        )
        dest_str = str(dest)
        if dest_str not in sys.path:
            sys.path.insert(0, dest_str)
        return {
            "ok": proc.returncode == 0,
            "package": pkg,
            "target_dir": dest_str,
            "exit_code": proc.returncode,
            "stdout": (proc.stdout or "")[-4000:],
            "stderr": (proc.stderr or "")[-3000:],
        }
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "package": pkg,
            "error": f"`pip install {pkg}` timed out after {timeout_sec}s",
        }
