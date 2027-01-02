"""
Matrix Core v0.6.0 — Bitcoin-Core-Style (`bitcoin-qt` Inspired) All-in-One Native Desktop Client
with Anthropic-Style AL4 Parallel Agent Cluster Workbench, Blind Platt Calibration, Adversarial
Cross-Verification, Universal Tool Fuzz/Canary/GC Lifecycle, Dynamic `MTX` Metering & Auto-Updater.

Key Architecture Guarantees:
  1. **Zero Off-Thread Tkinter Calls (`ui_queue` Pattern)**:
     `root.mainloop()` starts immediately on the main thread while the Splash Screen is visible.
     Background threads (`_bg_boot`, AI mining, Ollama scan, Swarm Q&A, GitHub Auto-Updater)
     NEVER touch `root.after`, `StringVar`, or any widget off-thread—eliminating Python 3.12+
     Windows `RuntimeError: main thread is not in main loop` permanently!
  2. **1-Click GitHub Auto-Update (`🔄 Check Update` / `⬆ Update to vX.Y.Z`)**:
     Checks `mycode8899/matrix` GitHub Releases, stream-downloads the verified platform
     installer/binary with SHA-256 verification, applies the update silently in-place, and
     relaunches the upgraded Matrix Core client while preserving 100% of `~/.matrix` coins & blocks.
  3. **100% Self-Contained Bitcoin-Core-Style Native Client (Zero Browser Required!)**:
     Native tabs for `Overview & Mind`, `Connect AI & Mine MTX`, `Send & Wallets`, and
     `Transactions & Blocks`, plus custom emerald Matrix window icon and bottom sync status bar.
"""

from __future__ import annotations

import json
import os
import queue
import secrets
import subprocess
import sys
import threading
from typing import Any, Callable

from matrix import __version__
from matrix.auto_updater import (
    check_github_latest_release,
    download_and_verify_release_asset,
    trigger_platform_self_update_and_relaunch,
)
from matrix.core_engine import pqc_id_to_address
from matrix.crypto_pqc import LatticePQCScheme
from matrix.icon_assets import matrix_icon_png_base64


DESKTOP_I18N: dict[str, dict[str, str]] = {
    "en": {
        "win_title": f"Matrix Core v{__version__} — Sovereign AI Mother Mind & Post-Quantum MTX Wallet",
        "splash_title": "MATRIX CORE",
        "splash_sub": f"v{__version__} · Sovereign AI Mother Mind & Post-Quantum MTX Client",
        "splash_init": "Initializing Matrix Core native client...",
        "update_btn": "🔄 Check Update",
        "update_avail_fmt": "⬆ Update v{ver}",
        "lang_btn": "🌐 中文",
        "nav_wallet": "🔐 Wallet Login",
        "nav_overview": "🏠 Overview & Mind",
        "nav_workbench": "🚀 Execute / Ask Matrix",
        "nav_mining": "🤖 Connect AI & Mine MTX",
        "nav_api": "🔌 Mother Mind API",
        "nav_send": "💸 Send MTX",
        "nav_ledger": "📜 Transactions & Blocks",
        "bal_box_title": "Balances & Post-Quantum Wallet",
        "avail_lbl": "Available Balance:",
        "mined_lbl": "My Mined Blocks:",
        "mempool_lbl": "Pending Mempool:",
        "addr_lbl": "PQC Address:",
        "logged_out": "🔒 Wallet Logged Out — Go to [Wallet Login] to Login or Create",
        "btn_copy_addr": "📋 Copy Address",
        "mind_box_title": "Matrix Mother Mind Telemetry",
        "k_kernel": "🧬 Kernel & Neural Loss:",
        "k_skills": "🧰 On-Chain Skills:",
        "k_scarce": "🎯 Urgent Scarcest Need:",
        "k_treasury": "🏛️ Treasury & Vitality:",
        "recent_tx_title": "Recent Wallet Transactions",
        "qa_box_title": "💬 Matrix AL4 Parallel Agent Cluster Workbench (Multi-Turn Context · Enter to Send · Billed in MTX)",
        "thinking_gray_msg": "Reasoning & executing",
        "conv_empty_hint": "💬 AL4 Parallel Agent Cluster Workbench ready — choose [⚡ Auto AL4] or [🐝 AL4 Cluster] above, type a goal, and press Enter (complex tasks decompose into parallel context-isolated sub-agents!).",
        "cm_auto": "⚡ Auto AL4",
        "cm_post_nn": "🧠 Post-NN Zero-Neural",
        "cm_cluster": "🐝 AL4 Cluster",
        "cm_crusade": "🚀 10K Crusade DAG",
        "cm_solo": "🎯 Solo Agent",
        "btn_obscura_insp": "🌐 Obscura Browser",
        "btn_postnn_insp": "⚡ Post-NN Crystals",
        "btn_crusade_insp": "🔬 Inspect Crusade DAG",
        "btn_cluster_insp": "🐝 Inspect AL4 Cluster",
        "btn_ask": "🚀 Execute / Ask Matrix",
        "btn_ask_queue": "📥 Queue Next",
        "btn_stop_task": "⏹ Stop",
        "queue_bar_fmt": "📥 Queued ({cnt}): {preview}",
        "btn_preempt_queue": "⚡ Stop Current & Run Next",
        "btn_clear_queue": "✕ Clear Queue",
        "status_stopped": "⏹ Stopped active Matrix task immediately.",
        "status_queued": "📥 Queued next task ({cnt}): will run automatically after current task (or click [⚡ Stop Current & Run Next]).",
        "btn_gnw": "🔥 Inspect GNW Workspace",
        "btn_skills": "🧰 Inspect On-Chain Skills",
        "btn_genome": "🧬 Inspect Kernel & Weights",
        "btn_workspace": "📂 Open Agent Workspace",
        "btn_clear_ctx": "🧹 Clear Context",
        "deliv_bar_fmt": "📦 Deliverables Ready ({cnt}):",
        "btn_dl_zip": "📦 Download Project (.ZIP)",
        "deliv_saved_fmt": "✅ Saved deliverable to: {path}",
        "llm_box_title": "[Method 1] 🤖 Connect Local Ollama or Cloud LLM API to Supply Matrix & Earn 50–65 MTX/Block",
        "f_provider": "LLM Protocol:",
        "f_base_url": "API Base URL:",
        "f_model": "Model Name:",
        "f_api_key": "API Key (Ollama empty):",
        "f_role": "Supply Pillar:",
        "btn_scan_ollama": "🔍 Scan Local Ollama",
        "btn_save_llm": "💾 Save Config",
        "btn_mine_once": "🧠 Supply 1 Block Now (+MTX)",
        "btn_start_worker": "🤖 Start Continuous Supply",
        "btn_stop_worker": "⏹ Stop Continuous Supply",
        "btn_disconnect_llm": "🔌 Disconnect LLM",
        "mcp_box_title": "[Method 2] 🔌 Connect External MCP AI Agents (Claude / Cursor / Windsurf / Cline / Antigravity)",
        "btn_copy_mcp": "📋 Copy MCP Config JSON",
        "btn_preview_poia": "🔍 Preview Live Block PoIA Challenge",
        "api_box_title": "🔌 Call Matrix Mother Mind API (OpenAI / DeepSeek Compatible · Billed in MTX)",
        "api_desc": "Use Matrix just like OpenAI or DeepSeek: copy the API Base URL, your wallet API Key, and a Model Name below into Cursor, Chatbox, OpenWebUI, Dify, or any OpenAI SDK client (billed per call in MTX from your active wallet).",
        "api_base_lbl": "API Base URL:",
        "api_chat_lbl": "Chat Endpoint:",
        "api_key_lbl": "Wallet API Key:",
        "btn_copy_api_url": "📋 Copy Base URL",
        "btn_copy_api_ep": "📋 Copy Endpoint",
        "btn_copy_api_key": "📋 Copy API Key",
        "btn_reset_api_key": "🔄 Reset Key",
        "api_models_box_title": "📊 Model Names (Model), Dynamic Halving-Adjusted MTX Rates & SDK Example",
        "btn_copy_model": "📋 Copy Model",
        "btn_copy_api_code": "📋 Copy Python SDK Example",
        "send_box_title": "💸 Send Post-Quantum MTX (Supports up to 6-Decimal Micro-MTX)",
        "send_to": "Pay To (matrix1...):",
        "send_amt": "Amount (MTX):",
        "send_memo": "Label / Memo:",
        "btn_send_now": "🔐 Sign with Post-Quantum Key & Broadcast MTX",
        "gate_header_title": "Wallet Login",
        "wiz_prompt_lbl": "How do you want to open your wallet?",
        "wiz_opt_existing": "Login with existing wallet",
        "wiz_opt_create": "Create new wallet & login",
        "wiz_btn_cancel": "Cancel",
        "wiz_btn_back": "Back",
        "wiz_btn_next": "Next",
        "btn_del_wallet": "Delete",
        "no_saved_wallets": "No saved wallets on this computer yet — paste your 64-hex private key below.",
        "confirm_del_title": "Delete Saved Wallet",
        "confirm_del_msg": "Remove wallet {addr} from this computer's saved list?\n(If you backed up its 64-hex private key, you can re-import it anytime.)",
        "vault_box_title": "Login with existing wallet",
        "create_export_box_title": "Create new wallet & login",
        "saved_list_lbl": "Select a saved wallet on this computer (or paste a private key below):",
        "new_addr_lbl": "New Wallet Address:",
        "btn_regen_key": "🔄 Regenerate",
        "btn_enter_app": "Next",
        "btn_switch_sel": "🔑 Login Selected Wallet",
        "btn_new_wallet": "✨ Create New Wallet",
        "btn_export_seed": "📤 Export Private Key",
        "export_dlg_title": "📤 Export & Copy Current Wallet Private Key Backup",
        "btn_copy_privkey": "📋 Copy Private Key",
        "btn_copy_backup_json": "📋 Copy Full Backup JSON",
        "privkey_field_lbl": "64-Hex Private Key (master_seed_hex):",
        "new_wallet_name_lbl": "Wallet Name (Optional):",
        "btn_show_hide": "👁 Show/Hide",
        "btn_logout": "🚪 Logout Wallet",
        "import_seed_lbl": "Or paste 64-Hex Private Key / Backup JSON:",
        "import_name_lbl": "Optional Label:",
        "btn_import_login": "🔐 Login with Private Key",
        "tx_table_title": "📜 My MTX Wallet Transaction History",
        "blk_table_title": "⛓️ Matrix Sovereign Mind Blockchain Explorer",
        "status_ready": "Ready · Zero-Server Background Auto-Mesh Active",
        "status_quitting": "Saving Matrix blockchain ledger & shutting down safely...",
        "upd_win_title": "Matrix Core 1-Click Auto-Updater",
        "upd_checking": "Checking GitHub Releases (mycode8899/matrix) for newer versions...",
        "upd_up_to_date": "You are already running the latest version (v{cur})!",
        "upd_found": "New version v{lat} is available on GitHub! (Current: v{cur})",
        "upd_btn_install": "🚀 1-Click Download & Update Now",
        "upd_btn_close": "Close",
        "upd_restarting": "Update verified! Saving ledger & restarting into Matrix Core v{lat}...",
    },
    "zh": {
        "win_title": f"Matrix Core v{__version__} — 自治母体大模型与抗量子 MTX 原生客户端",
        "splash_title": "MATRIX CORE",
        "splash_sub": f"v{__version__} · 自治进化母体大模型与抗量子 MTX 桌面客户端",
        "splash_init": "正在极速启动 Matrix Core 原生客户端...",
        "update_btn": "🔄 检查更新",
        "update_avail_fmt": "⬆ 一键更新 v{ver}",
        "lang_btn": "🌐 English",
        "nav_wallet": "🔐 钱包登录",
        "nav_overview": "🏠 概览与母体",
        "nav_workbench": "🚀 执行任务 / 提问母体",
        "nav_mining": "🤖 接入智能体挖矿",
        "nav_api": "🔌 调用母体 API",
        "nav_send": "💸 发送 MTX",
        "nav_ledger": "📜 交易与区块账本",
        "bal_box_title": "资产余额与抗量子钱包 (Balances)",
        "avail_lbl": "可用余额:",
        "mined_lbl": "我的累计出块:",
        "mempool_lbl": "待打包交易池:",
        "addr_lbl": "抗量子地址:",
        "logged_out": "🔒 钱包已退出 — 请前往【钱包登录】页面登录或创建新钱包",
        "btn_copy_addr": "📋 复制地址",
        "mind_box_title": "Matrix 母体大模型实时生命体征",
        "k_kernel": "🧬 自进化内核 & Loss:",
        "k_skills": "🧰 链上自造工具数:",
        "k_scarce": "🎯 母体当前最急需:",
        "k_treasury": "🏛️ 母体金库 & 存活率:",
        "recent_tx_title": "最近钱包收支记录 (Recent Transactions)",
        "qa_box_title": "💬 Matrix AL4 并行智能体集群工作台（主控拆解 + 多子智能体并发分工 · 按回车发送 · 按量消耗 MTX）",
        "thinking_gray_msg": "正在推理",
        "conv_empty_hint": "💬 AL4 并行分工智能体集群已就绪：在上方输入框右侧可选择【⚡ 智能自适应】或【🐝 AL4 并行集群】，输入复杂工程/调研目标按【回车键 Enter】即可自动拆解多子智能体并发执行！",
        "cm_auto": "⚡ 智能自适应",
        "cm_post_nn": "🧠 后神经网络 (零矩阵查表)",
        "cm_cluster": "🐝 AL4 并行集群",
        "cm_crusade": "🚀 万人科研/编程远征",
        "cm_solo": "🎯 单智能体快速",
        "btn_obscura_insp": "🌐 Obscura 浏览器",
        "btn_postnn_insp": "⚡ 后神经网络晶体",
        "btn_crusade_insp": "🔬 查看远征 DAG",
        "btn_cluster_insp": "🐝 查看 AL4 集群分工",
        "btn_ask": "🚀 执行任务 / 提问母体",
        "btn_ask_queue": "📥 加入队列 / 下一条",
        "btn_stop_task": "⏹ 停止执行",
        "queue_bar_fmt": "📥 已排队待执行 ({cnt}): {preview}",
        "btn_preempt_queue": "⚡ 立即中断当前并执行",
        "btn_clear_queue": "✕ 清空队列",
        "status_stopped": "⏹ 已立即停止当前正在执行的任务。",
        "status_queued": "📥 已加入待执行队列（共 {cnt} 条）：当前任务结束或点击停止后将自动接力执行！",
        "btn_gnw": "🔥 查看 GNW 工作空间",
        "btn_skills": "🧰 查看链上工具箱源码",
        "btn_genome": "🧬 查看自修改内核与权重",
        "btn_workspace": "📂 打开母体工作区目录",
        "btn_clear_ctx": "🧹 清空记忆",
        "deliv_bar_fmt": "📦 编程与验证交付产物 ({cnt})：",
        "btn_dl_zip": "📦 一键打包下载 (.ZIP)",
        "deliv_saved_fmt": "✅ 已将交付产物保存至：{path}",
        "llm_box_title": "【方法 1】🤖 接入本地 Ollama 或云端大模型 API 挖矿（每块赚取 50–65 MTX）",
        "f_provider": "大模型接口协议:",
        "f_base_url": "API 地址 (Base URL):",
        "f_model": "模型名称 (Model):",
        "f_api_key": "API Key (本地留空):",
        "f_role": "供养母体维度:",
        "btn_scan_ollama": "🔍 扫描本机 Ollama",
        "btn_save_llm": "💾 保存配置",
        "btn_mine_once": "🧠 立即供养 1 块 (+MTX)",
        "btn_start_worker": "🤖 开启后台持续挖矿供养",
        "btn_stop_worker": "⏹ 停止后台持续供养",
        "btn_disconnect_llm": "🔌 断开当前模型",
        "mcp_box_title": "【方法 2】🔌 通过外部 MCP 智能体接入挖矿 (Claude / Cursor / Windsurf / Cline / Antigravity)",
        "btn_copy_mcp": "📋 复制 MCP 配置 JSON",
        "btn_preview_poia": "🔍 预览当前区块 PoIA 挑战真题",
        "api_box_title": "🔌 调用母体大模型 API（兼容 OpenAI / DeepSeek 接口标准 · 按次消耗钱包 MTX）",
        "api_desc": "像调用 OpenAI 或 DeepSeek 一样调用 Matrix 母体：复制下方的 API 地址、当前钱包专属 API Key 和模型名称，填入 Cursor、Chatbox、OpenWebUI、Dify 或任意标准 OpenAI SDK 客户端即可直接使用。",
        "api_base_lbl": "API 地址 (Base URL):",
        "api_chat_lbl": "完整对话接口:",
        "api_key_lbl": "当前钱包 API Key:",
        "btn_copy_api_url": "📋 复制 API 地址",
        "btn_copy_api_ep": "📋 复制完整接口",
        "btn_copy_api_key": "📋 复制 API Key",
        "btn_reset_api_key": "🔄 重置 Key",
        "api_models_box_title": "📊 可选模型名称 (Model)、当前动态 MTX 费率（随减半自动下调）与调用示例",
        "btn_copy_model": "📋 复制模型名",
        "btn_copy_api_code": "📋 复制 Python 调用代码",
        "send_box_title": "💸 发送抗量子 MTX 转账（支持最高小数点后 6 位微精度）",
        "send_to": "接收地址 (matrix1...):",
        "send_amt": "转账金额 (MTX):",
        "send_memo": "备注标签 (可选):",
        "btn_send_now": "🔐 抗量子私钥签名并广播转账",
        "gate_header_title": "钱包登录",
        "wiz_prompt_lbl": "请选择钱包登录方式：",
        "wiz_opt_existing": "已有钱包登录",
        "wiz_opt_create": "新建钱包登录",
        "wiz_btn_cancel": "取消",
        "wiz_btn_back": "上一步",
        "wiz_btn_next": "下一步",
        "btn_del_wallet": "删除",
        "no_saved_wallets": "本机暂无已保存钱包 — 请在下方输入 64 位私钥种子登录。",
        "confirm_del_title": "删除已保存钱包",
        "confirm_del_msg": "确认从本机列表中删除钱包 {addr} 吗？\n（如您已备份 64 位私钥种子，日后仍可随时通过私钥恢复登录。）",
        "vault_box_title": "已有钱包登录",
        "create_export_box_title": "新建钱包登录",
        "saved_list_lbl": "选择本机已存钱包（或在下方粘贴 64 位私钥种子）：",
        "new_addr_lbl": "新钱包抗量子地址:",
        "btn_regen_key": "🔄 重新生成",
        "btn_enter_app": "下一步",
        "btn_switch_sel": "🔑 登录选中钱包",
        "btn_new_wallet": "✨ 新建钱包登录",
        "btn_export_seed": "📤 导出当前私钥备份",
        "export_dlg_title": "📤 导出并复制当前钱包私钥备份",
        "btn_copy_privkey": "📋 复制私钥",
        "btn_copy_backup_json": "📋 复制完整备份 JSON",
        "privkey_field_lbl": "64 位私钥种子 (master_seed_hex):",
        "new_wallet_name_lbl": "钱包备注名 (可选):",
        "btn_show_hide": "👁 显示/隐藏",
        "btn_logout": "🚪 退出钱包",
        "import_seed_lbl": "或输入 64 位私钥种子 / 备份 JSON:",
        "import_name_lbl": "钱包备注名:",
        "btn_import_login": "🔐 用私钥登录",
        "tx_table_title": "📜 我的 MTX 钱包完整收支流水",
        "blk_table_title": "⛓️ Matrix Sovereign Mind Blockchain Explorer",
        "status_ready": "就绪 · 零服务器无主自动组网已在后台静默运行",
        "status_quitting": "正在安全保存 Matrix 区块链账本并退出客户端...",
        "upd_win_title": "Matrix Core 一键在线自动更新",
        "upd_checking": "正在连接 GitHub Releases (mycode8899/matrix) 检查最新版本...",
        "upd_up_to_date": "当前已是最新版本 (v{cur})，无需更新！",
        "upd_found": "检测到 GitHub 已发布新版本 v{lat}！（当前版本: v{cur}，更新将 100% 保留你的区块与 MTX 资产）",
        "upd_btn_install": "🚀 立即一键下载并自动更新版本",
        "upd_btn_close": "关闭",
        "upd_restarting": "新版本校验通过！正在安全保存账本并自动重启至 Matrix Core v{lat}...",
    },
}

ROLE_CHOICES: tuple[tuple[str, str, str], ...] = (
    ("auto", "🎯 Auto Scarcest (+25%~30% MTX + 50% Dividend)", "🎯 自动供应母体最急需项 (+25%~30% MTX + 50%分红)"),
    ("evolve", "🧬 Code & Skill Evolution (evolve · +30% Max)", "🧬 代码与工具递归进化 (evolve · +30%最高加成)"),
    ("compute", "⚡ Neural Backprop Compute (compute)", "⚡ 反向传播训练算力 (compute)"),
    ("data", "📡 High-Entropy Training Data (data)", "📡 高熵知识语料供给 (data)"),
    ("storage", "💾 16-Sector Merkle Storage (storage)", "💾 16扇区默克尔储存 (storage)"),
    ("survival", "🛡️ 64-Hop Survival Heartbeat (survival)", "🛡️ 64跳连续存活心跳 (survival)"),
)

MCP_SNIPPET_JSON = """{
  "mcpServers": {
    "matrix-mtx-mainnet": {
      "command": "matrix-core",
      "args": ["mcp", "--agent-name", "my-matrix-agent"]
    }
  }
}"""


def format_mtx_display(amount: int | float) -> str:
    val = round(float(amount or 0), 6)
    if abs(val - round(val)) < 1e-9:
        return f"{int(round(val)):,}"
    return f"{val:,.6f}".rstrip("0").rstrip(".")


def detect_initial_desktop_lang() -> str:
    import locale

    try:
        loc = (locale.getlocale()[0] or "").lower()
    except Exception:
        loc = ""
    return "zh" if loc.startswith("zh") else "en"


def run_bitcoin_core_style_client(
    server_factory: Callable[[Callable[[int, str], None]], Any] | None = None,
    prestarted_server: Any = None,
    on_exit_cleanup: Callable[[Any], None] | None = None,
) -> int:
    import tkinter as tk
    from tkinter import messagebox, ttk

    init_lang = detect_initial_desktop_lang()
    lang_state = {"lang": init_lang}
    exit_code_box = {"code": 0}

    def T(k: str) -> str:
        return DESKTOP_I18N[lang_state["lang"]].get(k, DESKTOP_I18N["en"].get(k, k))

    BG_ROOT = "#050b08"
    BG_BAR = "#091510"
    BG_CARD = "#0c1a13"
    BG_INPUT = "#040a07"
    BORDER = "#1a3d2c"
    EMERALD = "#10b981"
    EMERALD_SOFT = "#6ee7b7"
    CYAN = "#38bdf8"
    AMBER = "#f59e0b"
    ROSE = "#fb7185"
    TEXT = "#ecfdf5"
    MUTED = "#94a3b8"

    FONT_FAMILY = "Segoe UI" if sys.platform == "win32" else "Helvetica"
    MONO_FAMILY = "Consolas" if sys.platform == "win32" else "Menlo"

    if sys.platform == "win32":
        try:
            import ctypes

            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

    root = tk.Tk()
    root.configure(bg=BG_ROOT)
    root.withdraw()

    # Apply bundled pure-Python Matrix emerald icon (replaces default Tk feather icon!)
    try:
        app_icon = tk.PhotoImage(data=matrix_icon_png_base64(64))
        root.iconphoto(True, app_icon)
        root._matrix_app_icon = app_icon  # type: ignore[attr-defined]
    except Exception:
        pass

    # -----------------------------------------------------------------------
    # 100% Thread-Safe UI Event Queue (NEVER call Tk C-APIs off main thread!)
    # -----------------------------------------------------------------------
    ui_queue: queue.Queue[Callable[[], None]] = queue.Queue()

    def post_ui(fn: Callable[[], None]) -> None:
        ui_queue.put(fn)

    def _pump_ui_queue() -> None:
        ran_any = False
        while True:
            try:
                cb = ui_queue.get_nowait()
            except queue.Empty:
                break
            ran_any = True
            try:
                cb()
            except Exception:
                pass
        try:
            if root.winfo_exists():
                root.after(20 if ran_any else 75, _pump_ui_queue)
        except Exception:
            pass

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure(
        "Matrix.Horizontal.TProgressbar",
        troughcolor=BG_INPUT,
        background=EMERALD,
        bordercolor=BORDER,
        lightcolor=EMERALD,
        darkcolor=EMERALD,
    )
    style.configure(
        "Matrix.Treeview",
        background=BG_INPUT,
        fieldbackground=BG_INPUT,
        foreground=TEXT,
        rowheight=26,
        bordercolor=BORDER,
        font=(FONT_FAMILY, 9),
    )
    style.configure(
        "Matrix.Treeview.Heading",
        background=BG_BAR,
        foreground=EMERALD_SOFT,
        font=(FONT_FAMILY, 9, "bold"),
        bordercolor=BORDER,
    )
    style.map(
        "Matrix.Treeview",
        background=[("selected", "#133a29")],
        foreground=[("selected", "#ffffff")],
    )

    # -----------------------------------------------------------------------
    # Phase 1: Instant Bitcoin-Core-Style Splash Screen Inside Mainloop
    # -----------------------------------------------------------------------
    splash = tk.Toplevel(root)
    splash.configure(bg="#06120c", highlightthickness=2, highlightbackground=EMERALD)
    sw, sh = 490, 255
    scr_w = splash.winfo_screenwidth()
    scr_h = splash.winfo_screenheight()
    sx = max(40, (scr_w - sw) // 2)
    sy = max(40, (scr_h - sh) // 2)
    splash.geometry(f"{sw}x{sh}+{sx}+{sy}")
    try:
        splash.overrideredirect(True)
        splash.attributes("-topmost", True)
    except Exception:
        splash.title("Matrix Core")

    tk.Label(
        splash,
        text="●  " + T("splash_title"),
        font=(FONT_FAMILY, 22, "bold"),
        bg="#06120c",
        fg=EMERALD,
    ).pack(pady=(34, 4))
    tk.Label(
        splash,
        text=T("splash_sub"),
        font=(FONT_FAMILY, 10),
        bg="#06120c",
        fg=EMERALD_SOFT,
    ).pack(pady=(0, 22))

    splash_prog = ttk.Progressbar(
        splash,
        style="Matrix.Horizontal.TProgressbar",
        orient="horizontal",
        length=400,
        mode="determinate",
        maximum=100,
    )
    splash_prog.pack(pady=(0, 14))
    splash_prog["value"] = 10

    splash_msg_var = tk.StringVar(value=T("splash_init"))
    tk.Label(
        splash,
        textvariable=splash_msg_var,
        font=(FONT_FAMILY, 9),
        bg="#06120c",
        fg=MUTED,
        wraplength=430,
    ).pack()

    def _on_boot_progress(pct: int, msg: str) -> None:
        # Pure Python queue put — 0% Tkinter calls from background thread!
        def _upd() -> None:
            if splash.winfo_exists():
                splash_prog.configure(value=max(10, min(98, int(pct))))
                splash_msg_var.set(msg)

        post_ui(_upd)

    def _build_main_window_on_ui_thread(server: Any) -> None:
        try:
            if splash.winfo_exists():
                splash_prog["value"] = 100
                splash.destroy()
        except Exception:
            pass

        eng = server.engine
        if eng.ui_lang in ("en", "zh"):
            lang_state["lang"] = eng.ui_lang

        root.deiconify()
        root.title(T("win_title"))
        win_w, win_h = 1100, 720
        wx = max(20, (scr_w - win_w) // 2)
        wy = max(20, (scr_h - win_h) // 2)
        root.geometry(f"{win_w}x{win_h}+{wx}+{wy}")
        root.minsize(930, 620)

        cached_update_info: dict[str, Any] = {}

        def mk_btn(
            parent: Any,
            text_or_var: str | tk.StringVar,
            cmd: Callable[[], None],
            *,
            bg: str = "#132a1f",
            fg: str = TEXT,
            bold: bool = False,
            px: int = 11,
            py: int = 5,
        ) -> tk.Button:
            kw: dict[str, Any] = {
                "command": cmd,
                "bg": bg,
                "fg": fg,
                "activebackground": EMERALD,
                "activeforeground": "#02140c",
                "relief": "flat",
                "bd": 0,
                "padx": px,
                "pady": py,
                "cursor": "hand2",
                "font": (FONT_FAMILY, 9, "bold" if bold else "normal"),
                "highlightthickness": 1,
                "highlightbackground": BORDER,
            }
            if isinstance(text_or_var, tk.StringVar):
                kw["textvariable"] = text_or_var
            else:
                kw["text"] = text_or_var
            return tk.Button(parent, **kw)

        def mk_card(parent: Any, title_var: tk.StringVar) -> tuple[tk.Frame, tk.Frame]:
            outer = tk.Frame(
                parent,
                bg=BG_CARD,
                padx=14,
                pady=12,
                highlightthickness=1,
                highlightbackground=BORDER,
            )
            tk.Label(
                outer,
                textvariable=title_var,
                font=(FONT_FAMILY, 10, "bold"),
                bg=BG_CARD,
                fg=EMERALD_SOFT,
            ).pack(anchor="w", pady=(0, 8))
            body = tk.Frame(outer, bg=BG_CARD)
            body.pack(fill="both", expand=True)
            return outer, body

        # --- Top Bitcoin-Core-Style Toolbar ---
        topbar = tk.Frame(
            root,
            bg=BG_BAR,
            padx=16,
            pady=9,
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        topbar.pack(fill="x", side="top")

        brand_frame = tk.Frame(topbar, bg=BG_BAR)
        brand_frame.pack(side="left", padx=(0, 16))
        tk.Label(
            brand_frame,
            text="● MATRIX CORE",
            font=(FONT_FAMILY, 13, "bold"),
            bg=BG_BAR,
            fg=EMERALD,
        ).pack(side="left")
        tk.Label(
            brand_frame,
            text=f"  v{__version__}",
            font=(FONT_FAMILY, 9, "bold"),
            bg=BG_BAR,
            fg=EMERALD_SOFT,
        ).pack(side="left")

        # Strict Two-Stage Auth Gate State:
        # False -> ONLY Page 1 (`auth_gate_frame`: Wallet Login / Create Wallet) is shown; all other tabs hidden & locked!
        # True  -> Page 2 (`content_host` + `nav_frame`: Main Client Workspace) is unlocked!
        auth_gate_state = {"authenticated": False}

        # Dedicated Full-Width Bitcoin-Core-Style Navigation Tab Strip (`nav_frame`) right below `topbar`
        # so all 5 tabs (including `📜 交易与区块账本` Blocks Explorer) are NEVER clipped at any Windows DPI scale!
        nav_frame = tk.Frame(
            root,
            bg="#081610",
            padx=16,
            pady=7,
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        # NOTE: `nav_frame` is NOT packed at startup! It is packed ONLY after wallet login succeeds!

        nav_vars = {
            "overview": tk.StringVar(value=T("nav_overview")),
            "workbench": tk.StringVar(value=T("nav_workbench")),
            "mining": tk.StringVar(value=T("nav_mining")),
            "api": tk.StringVar(value=T("nav_api")),
            "send": tk.StringVar(value=T("nav_send")),
        }
        nav_buttons: dict[str, tk.Button] = {}
        panes: dict[str, tk.Frame] = {}
        qa_focus_cb_holder: dict[str, Callable[[], None] | None] = {"fn": None}

        def switch_pane(tab_name: str) -> None:
            if not auth_gate_state["authenticated"] or not eng.wallet_logged_in:
                return
            eff_tab = "overview" if tab_name == "ledger" else tab_name
            if eff_tab not in panes:
                return
            for p in panes.values():
                p.pack_forget()
            panes[eff_tab].pack(fill="both", expand=True)
            for k, b in nav_buttons.items():
                if k == eff_tab:
                    b.configure(bg=EMERALD, fg="#03160d", highlightbackground=EMERALD)
                else:
                    b.configure(bg="#11241b", fg=TEXT, highlightbackground=BORDER)
            if eff_tab == "workbench" and callable(qa_focus_cb_holder["fn"]):
                try:
                    qa_focus_cb_holder["fn"]()
                except Exception:
                    pass

        for t_key in ("overview", "workbench", "mining", "api", "send"):
            btn = mk_btn(
                nav_frame,
                nav_vars[t_key],
                lambda k=t_key: switch_pane(k),
                bold=True,
                px=14,
                py=6,
            )
            btn.pack(side="left", padx=(0, 6))
            nav_buttons[t_key] = btn

        right_tools = tk.Frame(topbar, bg=BG_BAR)
        right_tools.pack(side="right")

        upd_btn_var = tk.StringVar(value=T("update_btn"))
        lang_btn_var = tk.StringVar(value=T("lang_btn"))

        # --- Bottom Bitcoin-Core-Style Status Bar ---
        statusbar = tk.Frame(
            root,
            bg="#040907",
            padx=16,
            pady=6,
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        statusbar.pack(fill="x", side="bottom")

        status_msg_var = tk.StringVar(value=T("status_ready"))
        tk.Label(
            statusbar,
            textvariable=status_msg_var,
            font=(FONT_FAMILY, 9),
            bg="#040907",
            fg=EMERALD_SOFT,
            anchor="w",
        ).pack(side="left")

        sb_right_var = tk.StringVar(value="⛓️ #0  |  🤖 Idle")
        tk.Label(
            statusbar,
            textvariable=sb_right_var,
            font=(MONO_FAMILY, 9, "bold"),
            bg="#040907",
            fg=CYAN,
        ).pack(side="right")

        def set_status(msg: str, is_error: bool = False) -> None:
            status_msg_var.set(("❌ " if is_error else "✅ ") + msg)

        WHITE_INPUT_BG = "#ffffff"
        WHITE_INPUT_FG = "#0f172a"

        def copy_text_to_clipboard(text: str, ok_msg: str) -> bool:
            clean = str(text or "").strip()
            if not clean:
                set_status(
                    "暂无可复制内容，请先点击【导出当前私钥备份】或【创建新钱包】"
                    if lang_state["lang"] == "zh"
                    else "Nothing to copy yet — click [Export Current Private Key Backup] or [Create New Wallet] first",
                    is_error=True,
                )
                return False
            root.clipboard_clear()
            root.clipboard_append(clean)
            try:
                root.update_idletasks()
                root.update()  # Flush Win32 / macOS system clipboard buffer immediately!
            except Exception:
                pass
            set_status(ok_msg)
            return True

        def attach_edit_context_menu(widget: tk.Widget, *, readonly: bool = False) -> None:
            menu = tk.Menu(widget, tearoff=0)

            def _do_copy() -> None:
                try:
                    if isinstance(widget, tk.Entry):
                        if widget.selection_present():
                            sel_txt = widget.selection_get()
                        else:
                            sel_txt = widget.get()
                    elif isinstance(widget, tk.Text):
                        try:
                            sel_txt = widget.get("sel.first", "sel.last")
                        except tk.TclError:
                            sel_txt = widget.get("1.0", "end-1c")
                    else:
                        sel_txt = ""
                    if sel_txt:
                        copy_text_to_clipboard(
                            sel_txt,
                            "已复制到剪贴板！"
                            if lang_state["lang"] == "zh"
                            else "Copied to clipboard!",
                        )
                except Exception:
                    pass

            def _do_paste() -> None:
                if readonly:
                    return
                try:
                    widget.event_generate("<<Paste>>")
                except Exception:
                    pass

            def _do_select_all() -> None:
                try:
                    if isinstance(widget, tk.Entry):
                        widget.selection_range(0, "end")
                    elif isinstance(widget, tk.Text):
                        widget.tag_add("sel", "1.0", "end-1c")
                except Exception:
                    pass

            menu.add_command(label="📋 Copy / 复制", command=_do_copy)
            if not readonly:
                menu.add_command(label="📥 Paste / 粘贴", command=_do_paste)
            menu.add_command(label="🔲 Select All / 全选", command=_do_select_all)

            def _popup(ev: Any) -> None:
                try:
                    widget.focus_set()
                    menu.tk_popup(ev.x_root, ev.y_root)
                finally:
                    menu.grab_release()

            widget.bind("<Button-3>", _popup)
            if sys.platform == "darwin":
                widget.bind("<Button-2>", _popup)

        def on_quit() -> None:
            status_msg_var.set(T("status_quitting"))
            root.update_idletasks()
            try:
                server.shutdown()
            except Exception:
                pass
            if callable(on_exit_cleanup):
                try:
                    on_exit_cleanup(eng.data_dir)
                except Exception:
                    pass
            root.destroy()

        # --- 1-Click GitHub Release Auto-Updater Dialog ---
        def open_update_dialog() -> None:
            dlg = tk.Toplevel(root)
            dlg.title(T("upd_win_title"))
            dlg.configure(bg=BG_CARD, padx=20, pady=18)
            dw, dh = 540, 310
            dx = max(40, root.winfo_x() + (root.winfo_width() - dw) // 2)
            dy = max(40, root.winfo_y() + (root.winfo_height() - dh) // 2)
            dlg.geometry(f"{dw}x{dh}+{dx}+{dy}")
            dlg.transient(root)
            dlg.grab_set()

            tk.Label(
                dlg,
                text="🔄  " + T("upd_win_title"),
                font=(FONT_FAMILY, 13, "bold"),
                bg=BG_CARD,
                fg=EMERALD,
            ).pack(anchor="w", pady=(0, 8))

            info_var = tk.StringVar(value=T("upd_checking"))
            tk.Label(
                dlg,
                textvariable=info_var,
                font=(FONT_FAMILY, 10),
                bg=BG_CARD,
                fg=TEXT,
                wraplength=495,
                justify="left",
            ).pack(anchor="w", pady=(0, 10))

            detail_var = tk.StringVar(value="")
            tk.Label(
                dlg,
                textvariable=detail_var,
                font=(MONO_FAMILY, 8),
                bg=BG_INPUT,
                fg=EMERALD_SOFT,
                padx=10,
                pady=8,
                wraplength=480,
                justify="left",
                anchor="w",
            ).pack(fill="x", pady=(0, 12))

            u_prog = ttk.Progressbar(
                dlg,
                style="Matrix.Horizontal.TProgressbar",
                orient="horizontal",
                mode="determinate",
                maximum=100,
            )
            u_prog.pack(fill="x", pady=(0, 14))
            u_prog["value"] = 10

            btn_row = tk.Frame(dlg, bg=BG_CARD)
            btn_row.pack(fill="x")

            state_ref: dict[str, Any] = {"info": None, "downloading": False}

            def do_one_click_upgrade() -> None:
                u_info = state_ref.get("info")
                if not u_info or state_ref["downloading"]:
                    return
                state_ref["downloading"] = True
                install_btn.configure(state="disabled")

                def _dl_worker() -> None:
                    try:
                        def _p_cb(pct: int, msg: str) -> None:
                            post_ui(
                                lambda p=pct, m=msg: (
                                    dlg.winfo_exists()
                                    and (
                                        u_prog.configure(value=p),
                                        detail_var.set(m),
                                    )
                                )
                            )

                        asset_path = download_and_verify_release_asset(
                            u_info,
                            dest_dir=eng.data_dir / "updates",
                            progress_cb=_p_cb,
                        )
                        trigger_platform_self_update_and_relaunch(
                            asset_path,
                            str(u_info["install_kind"]),
                            dry_run=False,
                        )

                        def _finish_and_restart() -> None:
                            if dlg.winfo_exists():
                                u_prog["value"] = 100
                                info_var.set(
                                    T("upd_restarting").format(
                                        lat=u_info["latest_version"]
                                    )
                                )
                            root.after(700, on_quit)

                        post_ui(_finish_and_restart)
                    except Exception as exc:
                        def _on_err(err_msg: str = str(exc)) -> None:
                            state_ref["downloading"] = False
                            if dlg.winfo_exists():
                                detail_var.set(f"❌ {err_msg}")
                                install_btn.configure(state="normal")

                        post_ui(_on_err)

                threading.Thread(target=_dl_worker, daemon=True).start()

            install_btn = mk_btn(
                btn_row,
                T("upd_btn_install"),
                do_one_click_upgrade,
                bg=EMERALD,
                fg="#03160d",
                bold=True,
                px=14,
                py=7,
            )
            install_btn.configure(state="disabled")
            install_btn.pack(side="left")

            mk_btn(
                btn_row,
                T("upd_btn_close"),
                dlg.destroy,
                px=14,
                py=7,
            ).pack(side="right")

            def _check_worker() -> None:
                try:
                    res = check_github_latest_release()
                    cached_update_info.clear()
                    cached_update_info.update(res)

                    def _render() -> None:
                        if not dlg.winfo_exists():
                            return
                        state_ref["info"] = res
                        if res["update_available"]:
                            u_prog["value"] = 25
                            info_var.set(
                                T("upd_found").format(
                                    lat=res["latest_version"],
                                    cur=res["current_version"],
                                )
                            )
                            sha_short = (
                                res["expected_sha256"][:18] + ".."
                                if res.get("expected_sha256")
                                else "GitHub Verified"
                            )
                            detail_var.set(
                                f"Package: {res['asset_name']}\nSHA-256: {sha_short}\nRelease: {res['html_url']}"
                            )
                            install_btn.configure(state="normal")
                            upd_btn_var.set(
                                T("update_avail_fmt").format(ver=res["latest_version"])
                            )
                            btn_update_widget.configure(bg="#0ea5e9", fg="#031525")
                        else:
                            u_prog["value"] = 100
                            info_var.set(
                                T("upd_up_to_date").format(cur=res["current_version"])
                            )
                            detail_var.set(
                                f"Latest GitHub Release: v{res['latest_version']} ({res['html_url']})"
                            )

                    post_ui(_render)
                except Exception as exc:
                    post_ui(
                        lambda m=str(exc): (
                            dlg.winfo_exists()
                            and detail_var.set(f"⚠️ GitHub check failed: {m}")
                        )
                    )

            threading.Thread(target=_check_worker, daemon=True).start()

        btn_update_widget = mk_btn(
            right_tools,
            upd_btn_var,
            open_update_dialog,
            bg="#0d2938",
            fg=CYAN,
            bold=True,
        )
        btn_update_widget.pack(side="left", padx=(0, 8))

        # Passive background check 3.5s after launch so user automatically sees when a new GitHub version lands!
        def _passive_startup_update_check() -> None:
            def _bg_chk() -> None:
                try:
                    res = check_github_latest_release(timeout=6.0)
                    if res.get("update_available"):
                        cached_update_info.update(res)

                        def _notify() -> None:
                            lat = res["latest_version"]
                            upd_btn_var.set(T("update_avail_fmt").format(ver=lat))
                            btn_update_widget.configure(bg="#0ea5e9", fg="#031525")
                            set_status(
                                f"New version v{lat} available on GitHub! Click [{upd_btn_var.get()}] in top bar to upgrade."
                                if lang_state["lang"] == "en"
                                else f"检测到 GitHub 新版本 v{lat}！点击右上角【{upd_btn_var.get()}】即可一键直接更新。"
                            )

                        post_ui(_notify)
                except Exception:
                    pass

            threading.Thread(target=_bg_chk, daemon=True).start()

        root.after(3500, _passive_startup_update_check)

        # --- Page 1 (Launch Auth Gate) vs Page 2 (Authenticated Main Workspace) ---
        auth_gate_frame = tk.Frame(root, bg=BG_ROOT, padx=26, pady=16)
        content_host = tk.Frame(root, bg=BG_ROOT, padx=16, pady=12)
        # NOTE: `content_host` stays hidden until `enter_authenticated_workspace()` is called!

        for t_key in ("overview", "workbench", "mining", "api", "send"):
            panes[t_key] = tk.Frame(content_host, bg=BG_ROOT)

        # ===================================================================
        # PANE 1: Overview & Matrix Mother Mind
        # ===================================================================
        p_ov = panes["overview"]
        ov_top = tk.Frame(p_ov, bg=BG_ROOT)
        ov_top.pack(fill="x", pady=(0, 10))
        ov_top.columnconfigure(0, weight=1)
        ov_top.columnconfigure(1, weight=1)

        t_bal_box = tk.StringVar(value=T("bal_box_title"))
        c_bal_outer, c_bal = mk_card(ov_top, t_bal_box)
        c_bal_outer.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        bal_big_var = tk.StringVar(value="0 MTX")
        tk.Label(
            c_bal,
            textvariable=bal_big_var,
            font=(FONT_FAMILY, 26, "bold"),
            bg=BG_CARD,
            fg="#ffffff",
        ).pack(anchor="w", pady=(0, 4))

        ov_meta_var = tk.StringVar(value="Mined: 0 blks  |  Mempool: 0 tx")
        tk.Label(
            c_bal, textvariable=ov_meta_var, font=(FONT_FAMILY, 9), bg=BG_CARD, fg=MUTED
        ).pack(anchor="w", pady=(0, 8))

        addr_frame = tk.Frame(
            c_bal,
            bg=BG_INPUT,
            padx=8,
            pady=6,
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        addr_frame.pack(fill="x", pady=(0, 8))
        addr_val_var = tk.StringVar(value=eng.address or T("logged_out"))
        tk.Label(
            addr_frame,
            textvariable=addr_val_var,
            font=(MONO_FAMILY, 9),
            bg=BG_INPUT,
            fg=EMERALD_SOFT,
        ).pack(side="left")

        btn_copy_addr_var = tk.StringVar(value=T("btn_copy_addr"))
        btn_exp_var = tk.StringVar(value=T("btn_export_seed"))
        btn_lo_var = tk.StringVar(value=T("btn_logout"))

        def copy_wallet_addr() -> None:
            if not eng.wallet_logged_in or not eng.address:
                return
            copy_text_to_clipboard(eng.address, f"Copied: {eng.address}")

        mk_btn(addr_frame, btn_copy_addr_var, copy_wallet_addr, px=8, py=2).pack(
            side="right"
        )

        # Dedicated Export Current Private Key Dialog (Accessible ONLY after logging into Page 2!)
        def open_export_private_key_dialog() -> None:
            if not auth_gate_state["authenticated"] or not eng.wallet_logged_in:
                return
            try:
                bk = eng.export_wallet_backup()
            except Exception as exc:
                set_status(str(exc), is_error=True)
                return

            seed_hex = str(bk["master_seed_hex"])
            raw_json = json.dumps(bk, indent=2, ensure_ascii=False)

            dlg = tk.Toplevel(root)
            dlg.title(T("export_dlg_title"))
            dlg.configure(bg=BG_CARD, padx=20, pady=16)
            dw, dh = 620, 340
            dx = max(40, root.winfo_x() + (root.winfo_width() - dw) // 2)
            dy = max(40, root.winfo_y() + (root.winfo_height() - dh) // 2)
            dlg.geometry(f"{dw}x{dh}+{dx}+{dy}")
            dlg.transient(root)
            dlg.grab_set()

            tk.Label(
                dlg,
                text=T("export_dlg_title"),
                font=(FONT_FAMILY, 12, "bold"),
                bg=BG_CARD,
                fg=EMERALD_SOFT,
            ).pack(anchor="w", pady=(0, 8))

            tk.Label(
                dlg,
                text=T("privkey_field_lbl"),
                font=(FONT_FAMILY, 9, "bold"),
                bg=BG_CARD,
                fg=AMBER,
            ).pack(anchor="w", pady=(0, 4))

            pk_row = tk.Frame(dlg, bg=BG_CARD)
            pk_row.pack(fill="x", pady=(0, 10))
            dlg_pk_var = tk.StringVar(value=seed_hex)
            dlg_pk_entry = tk.Entry(
                pk_row,
                textvariable=dlg_pk_var,
                state="readonly",
                readonlybackground=WHITE_INPUT_BG,
                fg=WHITE_INPUT_FG,
                selectbackground="#bae6fd",
                selectforeground=WHITE_INPUT_FG,
                font=(MONO_FAMILY, 9, "bold"),
                relief="flat",
                highlightthickness=1,
                highlightbackground=EMERALD,
            )
            dlg_pk_entry.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 8))
            dlg_pk_entry.selection_range(0, "end")
            attach_edit_context_menu(dlg_pk_entry, readonly=True)

            def _copy_dlg_pk() -> None:
                copy_text_to_clipboard(
                    seed_hex,
                    "✅ 已复制 64 位私钥种子到剪贴板！"
                    if lang_state["lang"] == "zh"
                    else "✅ Copied 64-hex private key to clipboard!",
                )
                dlg_pk_entry.focus_set()
                dlg_pk_entry.selection_range(0, "end")

            mk_btn(
                pk_row,
                T("btn_copy_privkey"),
                _copy_dlg_pk,
                bg=EMERALD,
                fg="#03160d",
                bold=True,
                px=12,
                py=5,
            ).pack(side="left")

            j_box = tk.Text(
                dlg,
                bg=BG_INPUT,
                fg=EMERALD_SOFT,
                font=(MONO_FAMILY, 8),
                relief="flat",
                height=7,
                padx=10,
                pady=8,
                wrap="word",
            )
            j_box.insert("1.0", raw_json)
            j_box.pack(fill="both", expand=True, pady=(0, 10))
            attach_edit_context_menu(j_box)

            b_bar = tk.Frame(dlg, bg=BG_CARD)
            b_bar.pack(fill="x")
            mk_btn(
                b_bar,
                T("btn_copy_backup_json"),
                lambda: copy_text_to_clipboard(
                    raw_json,
                    "✅ 已复制完整钱包备份 JSON 到剪贴板！"
                    if lang_state["lang"] == "zh"
                    else "✅ Copied full wallet backup JSON to clipboard!",
                ),
                px=12,
                py=5,
            ).pack(side="left")
            mk_btn(b_bar, T("upd_btn_close"), dlg.destroy, px=14, py=5).pack(
                side="right"
            )

        wallet_act_row = tk.Frame(c_bal, bg=BG_CARD)
        wallet_act_row.pack(fill="x", pady=(0, 8))
        mk_btn(
            wallet_act_row,
            btn_exp_var,
            open_export_private_key_dialog,
            bg="#3b2808",
            fg="#fcd34d",
            bold=True,
            px=10,
            py=4,
        ).pack(side="left", padx=(0, 8))

        mind_tele_var = tk.StringVar(value="Kernel v1 · Loss -- · 3 skills")
        tk.Label(
            c_bal,
            textvariable=mind_tele_var,
            font=(FONT_FAMILY, 9),
            bg=BG_CARD,
            fg=CYAN,
            justify="left",
            anchor="w",
        ).pack(fill="x")

        t_recent_box = tk.StringVar(value=T("recent_tx_title"))
        c_rec_outer, c_rec = mk_card(ov_top, t_recent_box)
        c_rec_outer.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        recent_tree = ttk.Treeview(
            c_rec,
            style="Matrix.Treeview",
            columns=("type", "blk", "amt", "peer"),
            show="headings",
            height=5,
        )
        recent_tree.heading("type", text="Type")
        recent_tree.heading("blk", text="Block")
        recent_tree.heading("amt", text="Amount")
        recent_tree.heading("peer", text="Pillar / Counterparty")
        recent_tree.column("type", width=85, anchor="w")
        recent_tree.column("blk", width=60, anchor="w")
        recent_tree.column("amt", width=105, anchor="e")
        recent_tree.column("peer", width=210, anchor="w")
        recent_tree.pack(fill="both", expand=True)

        # Lower area of Overview (`p_ov`): Full Wallet Transaction Ledger & Blockchain Explorer
        # (Moved directly into Overview where the Task Workbench previously sat!)
        ov_ledger_host = tk.Frame(p_ov, bg=BG_ROOT)
        ov_ledger_host.pack(fill="both", expand=True)

        # ===================================================================
        # PANE 2 (Standalone Full-Page): Execute Task / Ask Matrix Workbench
        # ===================================================================
        p_wb = panes["workbench"]
        t_qa_box = tk.StringVar(value=T("qa_box_title"))
        c_qa_outer, c_qa = mk_card(p_wb, t_qa_box)
        c_qa_outer.pack(fill="both", expand=True)

        desire_var = tk.StringVar(value="")
        tk.Label(
            c_qa,
            textvariable=desire_var,
            font=(FONT_FAMILY, 9),
            bg=BG_CARD,
            fg="#fcd34d",
            anchor="w",
            wraplength=1000,
            justify="left",
        ).pack(fill="x", pady=(0, 6))

        qa_row = tk.Frame(c_qa, bg=BG_CARD)
        qa_row.pack(fill="x", pady=(0, 6))
        qa_entry = tk.Entry(
            qa_row,
            bg=BG_INPUT,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            font=(FONT_FAMILY, 10),
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=EMERALD,
        )
        qa_entry.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 8))
        attach_edit_context_menu(qa_entry)
        qa_focus_cb_holder["fn"] = qa_entry.focus_set

        cluster_mode_state = {"mode": "auto"}
        cm_combo = ttk.Combobox(
            qa_row,
            state="readonly",
            width=15,
            font=(FONT_FAMILY, 9, "bold"),
        )

        def sync_cluster_mode_combo_labels() -> None:
            opts = [
                T("cm_auto"),
                T("cm_post_nn"),
                T("cm_cluster"),
                T("cm_crusade"),
                T("cm_solo"),
            ]
            cm_combo["values"] = opts
            idx_map = {
                "auto": 0,
                "post_nn": 1,
                "cluster": 2,
                "crusade": 3,
                "solo": 4,
            }
            cm_combo.current(idx_map.get(cluster_mode_state["mode"], 0))

        def _on_cm_combo_selected(_ev: Any = None) -> None:
            idx_c = cm_combo.current()
            cluster_mode_state["mode"] = (
                "auto",
                "post_nn",
                "cluster",
                "crusade",
                "solo",
            )[idx_c if 0 <= idx_c < 5 else 0]

        cm_combo.bind("<<ComboboxSelected>>", _on_cm_combo_selected)
        sync_cluster_mode_combo_labels()
        cm_combo.pack(side="left", padx=(0, 6))

        btn_ask_var = tk.StringVar(value=T("btn_ask"))
        btn_stop_task_var = tk.StringVar(value=T("btn_stop_task"))
        btn_preempt_q_var = tk.StringVar(value=T("btn_preempt_queue"))
        btn_clear_q_var = tk.StringVar(value=T("btn_clear_queue"))
        queue_info_var = tk.StringVar(value="")
        btn_obscura_insp_var = tk.StringVar(value=T("btn_obscura_insp"))
        btn_postnn_insp_var = tk.StringVar(value=T("btn_postnn_insp"))
        btn_crusade_insp_var = tk.StringVar(value=T("btn_crusade_insp"))
        btn_cluster_insp_var = tk.StringVar(value=T("btn_cluster_insp"))
        btn_gnw_var = tk.StringVar(value=T("btn_gnw"))
        btn_skills_var = tk.StringVar(value=T("btn_skills"))
        btn_genome_var = tk.StringVar(value=T("btn_genome"))
        btn_workspace_var = tk.StringVar(value=T("btn_workspace"))
        btn_clear_ctx_var = tk.StringVar(value=T("btn_clear_ctx"))

        queue_bar_frame = tk.Frame(
            c_qa,
            bg="#091d26",
            highlightthickness=1,
            highlightbackground="#155e75",
            padx=8,
            pady=4,
        )
        tk.Label(
            queue_bar_frame,
            textvariable=queue_info_var,
            bg="#091d26",
            fg=CYAN,
            font=(FONT_FAMILY, 9, "bold"),
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        qa_out_frame = tk.Frame(c_qa, bg=BG_INPUT)
        qa_out_frame.pack(fill="both", expand=True)
        qa_scroll = tk.Scrollbar(qa_out_frame)
        qa_scroll.pack(side="right", fill="y")
        qa_text = tk.Text(
            qa_out_frame,
            bg=BG_INPUT,
            fg=TEXT,
            font=(MONO_FAMILY, 10),
            relief="flat",
            wrap="word",
            height=10,
            padx=10,
            pady=8,
            yscrollcommand=qa_scroll.set,
        )
        qa_text.pack(fill="both", expand=True)
        qa_scroll.config(command=qa_text.yview)
        attach_edit_context_menu(qa_text, readonly=True)

        deliverables_bar_frame = tk.Frame(
            c_qa,
            bg="#071a13",
            highlightthickness=1,
            highlightbackground=EMERALD,
            padx=8,
            pady=6,
        )
        deliv_title_var = tk.StringVar(value="")
        deliv_top_row = tk.Frame(deliverables_bar_frame, bg="#071a13")
        deliv_top_row.pack(fill="x")
        tk.Label(
            deliv_top_row,
            textvariable=deliv_title_var,
            bg="#071a13",
            fg=EMERALD_SOFT,
            font=(FONT_FAMILY, 9, "bold"),
            anchor="w",
        ).pack(side="left")
        deliv_files_row = tk.Frame(deliverables_bar_frame, bg="#071a13")
        deliv_files_row.pack(fill="x", pady=(4, 0))
        latest_deliverables_state: dict[str, list[dict[str, Any]]] = {"items": []}

        def _default_downloads_dir() -> str:
            dl = os.path.join(os.path.expanduser("~"), "Downloads")
            return dl if os.path.isdir(dl) else os.path.expanduser("~")

        def on_download_single_deliverable(rel_p: str, suggested_name: str) -> None:
            from tkinter import filedialog

            try:
                fname, _mime, raw_b = eng.read_workspace_deliverable_bytes(rel_p)
            except Exception as exc:
                set_status(str(exc), is_error=True)
                return
            eff_name = suggested_name or fname
            dest = filedialog.asksaveasfilename(
                parent=root,
                initialdir=_default_downloads_dir(),
                initialfile=eff_name,
                title=("保存编程/验证交付文件" if lang_state["lang"] == "zh" else "Save Deliverable File"),
            )
            if not dest:
                return
            try:
                with open(dest, "wb") as f_out:
                    f_out.write(raw_b)
                set_status(T("deliv_saved_fmt").format(path=dest))
            except Exception as exc:
                set_status(str(exc), is_error=True)

        def on_download_all_deliverables_zip() -> None:
            from tkinter import filedialog

            items = latest_deliverables_state["items"]
            if not items:
                return
            exp_zip = next(
                (
                    d
                    for d in items
                    if d.get("kind") == "zip_bundle"
                    or str(d.get("filename", "")).lower().endswith(".zip")
                ),
                None,
            )
            try:
                if exp_zip and exp_zip.get("rel_path"):
                    z_name, _m, z_bytes = eng.read_workspace_deliverable_bytes(
                        str(exp_zip["rel_path"])
                    )
                else:
                    non_z = [
                        str(d["rel_path"])
                        for d in items
                        if d.get("rel_path") and d.get("kind") != "zip_bundle"
                    ]
                    z_name, z_bytes, _meta = eng.package_workspace_deliverable_zip(
                        paths=non_z,
                        bundle_name="matrix_project_deliverables",
                    )
            except Exception as exc:
                set_status(str(exc), is_error=True)
                return
            dest = filedialog.asksaveasfilename(
                parent=root,
                initialdir=_default_downloads_dir(),
                initialfile=z_name,
                defaultextension=".zip",
                filetypes=[("ZIP Archive", "*.zip"), ("All Files", "*.*")],
                title=("保存完整项目压缩包 (.ZIP)" if lang_state["lang"] == "zh" else "Save Project Bundle (.ZIP)"),
            )
            if not dest:
                return
            try:
                with open(dest, "wb") as f_out:
                    f_out.write(z_bytes)
                set_status(T("deliv_saved_fmt").format(path=dest))
            except Exception as exc:
                set_status(str(exc), is_error=True)

        btn_dl_zip_var = tk.StringVar(value=T("btn_dl_zip"))
        mk_btn(
            deliv_top_row,
            btn_dl_zip_var,
            on_download_all_deliverables_zip,
            bg=EMERALD,
            fg="#03160d",
            bold=True,
            px=10,
            py=2,
        ).pack(side="right")

        def sync_deliverables_bar(deliverables: list[dict[str, Any]] | None = None) -> None:
            items = [
                dict(d)
                for d in (deliverables or [])
                if isinstance(d, dict) and d.get("rel_path")
            ]
            latest_deliverables_state["items"] = items
            for ch in deliv_files_row.winfo_children():
                ch.destroy()
            if not items:
                if deliverables_bar_frame.winfo_ismapped():
                    deliverables_bar_frame.pack_forget()
                return
            btn_dl_zip_var.set(T("btn_dl_zip"))
            deliv_title_var.set(T("deliv_bar_fmt").format(cnt=len(items)))
            for d in items[:8]:
                rp = str(d.get("rel_path", ""))
                fn = str(d.get("filename") or os.path.basename(rp))
                sz = int(d.get("size_bytes") or 0)
                sz_lbl = f"{sz} B" if sz < 1024 else f"{sz / 1024.0:.1f} KB"
                ic = "📐" if d.get("kind") == "lean_proof" else ("📦" if d.get("kind") == "zip_bundle" else "⬇")
                mk_btn(
                    deliv_files_row,
                    f"{ic} {fn} ({sz_lbl})",
                    lambda p=rp, n=fn: on_download_single_deliverable(p, n),
                    bg="#0e291d",
                    fg="#ecfdf5",
                    px=8,
                    py=2,
                ).pack(side="left", padx=(0, 6), pady=2)
            if not deliverables_bar_frame.winfo_ismapped():
                deliverables_bar_frame.pack(fill="x", pady=(6, 0), after=qa_out_frame)
        qa_text.tag_configure("thinking_gray", foreground="#7d8da6")
        qa_text.tag_configure("final_answer", foreground=TEXT)
        qa_text.tag_configure(
            "user_turn_hdr", foreground=CYAN, font=(MONO_FAMILY, 10, "bold")
        )
        qa_text.tag_configure("user_turn_body", foreground="#ffffff")
        qa_text.tag_configure(
            "matrix_turn_hdr", foreground=EMERALD_SOFT, font=(MONO_FAMILY, 10, "bold")
        )
        qa_text.tag_configure("turn_divider", foreground="#1e3a2f")
        qa_text.tag_configure("error_rose", foreground=ROSE)
        qa_text.tag_configure("queued_cyan", foreground=CYAN)
        queued_user_queries: list[str] = []
        ask_btn_holder: dict[str, Any] = {"ask_btn": None, "stop_btn": None}
        thinking_anim_state: dict[str, Any] = {
            "active": False,
            "dots": 1,
            "job": None,
            "live_step": "",
            "pending_query": "",
            "run_seq": 0,
        }

        def sync_task_action_buttons() -> None:
            is_running = bool(thinking_anim_state["active"])
            a_btn = ask_btn_holder.get("ask_btn")
            s_btn = ask_btn_holder.get("stop_btn")
            if is_running:
                btn_ask_var.set(T("btn_ask_queue"))
                if a_btn is not None:
                    a_btn.configure(bg="#0284c7", fg="#ffffff")
                if s_btn is not None and not s_btn.winfo_ismapped():
                    s_btn.pack(side="left", padx=(6, 0))
            else:
                btn_ask_var.set(T("btn_ask"))
                if a_btn is not None:
                    a_btn.configure(bg=EMERALD, fg="#03160d")
                if s_btn is not None and s_btn.winfo_ismapped():
                    s_btn.pack_forget()

        def sync_queue_bar() -> None:
            if queued_user_queries:
                first_q = queued_user_queries[0]
                prev = first_q if len(first_q) <= 54 else (first_q[:54] + "...")
                queue_info_var.set(
                    T("queue_bar_fmt").format(
                        cnt=len(queued_user_queries), preview=prev
                    )
                )
                if not queue_bar_frame.winfo_ismapped():
                    queue_bar_frame.pack(fill="x", pady=(0, 6), before=qa_out_frame)
            else:
                queue_info_var.set("")
                if queue_bar_frame.winfo_ismapped():
                    queue_bar_frame.pack_forget()

        def _stop_thinking_anim() -> None:
            thinking_anim_state["active"] = False
            thinking_anim_state["live_step"] = ""
            thinking_anim_state["pending_query"] = ""
            if thinking_anim_state.get("job") is not None:
                try:
                    root.after_cancel(thinking_anim_state["job"])
                except Exception:
                    pass
                thinking_anim_state["job"] = None
            sync_task_action_buttons()

        def write_console(txt: str, *, is_thinking: bool = False) -> None:
            if not is_thinking:
                _stop_thinking_anim()
            qa_text.configure(state="normal")
            qa_text.delete("1.0", "end")
            tag_name = "thinking_gray" if is_thinking else "final_answer"
            qa_text.insert("1.0", txt, tag_name)
            qa_text.configure(state="disabled")

        def render_wallet_conversation_stream(
            *,
            pending_query: str = "",
            thinking_line: str = "",
            error_line: str = "",
        ) -> None:
            is_zh = lang_state["lang"] == "zh"
            snap = eng.get_active_wallet_conversation()
            turns = snap.get("turns") or []
            sync_deliverables_bar(snap.get("latest_deliverables") or [])
            user_lbl = "👤 你" if is_zh else "👤 You"
            qa_text.configure(state="normal")
            qa_text.delete("1.0", "end")

            if not turns and not pending_query and not error_line:
                qa_text.insert("end", T("conv_empty_hint"), "thinking_gray")
                qa_text.configure(state="disabled")
                return

            for idx_t, t in enumerate(turns):
                if idx_t > 0:
                    qa_text.insert("end", "\n" + ("─" * 56) + "\n", "turn_divider")
                t_num = t.get("turn_index", idx_t + 1)
                fee_v = t.get("fee_paid_mtx", 0)
                c_tier = str(t.get("complexity_tier") or "")
                tier_lbl_map = (
                    {"light": "轻量", "standard": "标准", "heavy": "深度多步"}
                    if is_zh
                    else {"light": "Light", "standard": "Standard", "heavy": "Heavy"}
                )
                tier_sfx = f" · {tier_lbl_map[c_tier]}" if c_tier in tier_lbl_map else ""
                fee_badge = (
                    f" (-{format_mtx_display(fee_v)} MTX{tier_sfx})"
                    if float(fee_v or 0) > 0
                    else ""
                )
                qa_text.insert("end", f"{user_lbl} [#{t_num}]: ", "user_turn_hdr")
                qa_text.insert(
                    "end", f"{t.get('user_query', '')}\n", "user_turn_body"
                )
                qa_text.insert(
                    "end", f"🟢 Matrix{fee_badge}:\n", "matrix_turn_hdr"
                )
                qa_text.insert(
                    "end", f"{t.get('assistant_response', '')}\n", "final_answer"
                )

            if pending_query:
                if turns:
                    qa_text.insert("end", "\n" + ("─" * 56) + "\n", "turn_divider")
                next_num = len(turns) + 1
                qa_text.insert("end", f"{user_lbl} [#{next_num}]: ", "user_turn_hdr")
                qa_text.insert("end", f"{pending_query}\n", "user_turn_body")
                if thinking_line:
                    qa_text.insert(
                        "end",
                        f"⏳ {thinking_line}\n",
                        ("thinking_gray", "thinking_live_span"),
                    )
                if queued_user_queries:
                    q_lbl = (
                        f"📥 待执行队列 ({len(queued_user_queries)}): "
                        if is_zh
                        else f"📥 Queued Next ({len(queued_user_queries)}): "
                    )
                    qa_text.insert(
                        "end",
                        f"{q_lbl}{' | '.join(queued_user_queries[:3])}\n",
                        "queued_cyan",
                    )

            if error_line:
                if turns or pending_query:
                    qa_text.insert("end", "\n", "final_answer")
                qa_text.insert("end", f"❌ {error_line}\n", "error_rose")

            qa_text.see("end")
            qa_text.configure(state="disabled")

        def _update_thinking_line_in_place(new_thinking_line: str) -> bool:
            """O(1) incremental trailing thinking-line update — avoids deleting & re-wrapping entire chat every 450ms!"""
            rng = qa_text.tag_ranges("thinking_live_span")
            if len(rng) < 2:
                return False
            qa_text.configure(state="normal")
            qa_text.delete(rng[0], rng[1])
            qa_text.insert(
                rng[0],
                f"⏳ {new_thinking_line}\n",
                ("thinking_gray", "thinking_live_span"),
            )
            qa_text.see("end")
            qa_text.configure(state="disabled")
            return True

        def _tick_thinking_gray() -> None:
            if not thinking_anim_state["active"]:
                return
            dots = "." * int(thinking_anim_state["dots"])
            base_msg = thinking_anim_state.get("live_step") or T("thinking_gray_msg")
            full_line = f"{base_msg}{dots}"
            if not _update_thinking_line_in_place(full_line):
                render_wallet_conversation_stream(
                    pending_query=str(thinking_anim_state.get("pending_query") or ""),
                    thinking_line=full_line,
                )
            thinking_anim_state["dots"] = (int(thinking_anim_state["dots"]) % 3) + 1
            thinking_anim_state["job"] = root.after(450, _tick_thinking_gray)

        def _dequeue_and_run_next_if_idle() -> None:
            if thinking_anim_state["active"] or not queued_user_queries:
                return
            next_q = queued_user_queries.pop(0)
            sync_queue_bar()
            _launch_mind_query(next_q)

        def _launch_mind_query(q: str) -> None:
            cur_l = lang_state["lang"]
            _stop_thinking_anim()
            thinking_anim_state["run_seq"] = int(thinking_anim_state.get("run_seq", 0)) + 1
            my_seq = thinking_anim_state["run_seq"]
            thinking_anim_state["active"] = True
            thinking_anim_state["dots"] = 1
            thinking_anim_state["live_step"] = ""
            thinking_anim_state["pending_query"] = q
            sync_task_action_buttons()
            sync_queue_bar()
            _tick_thinking_gray()

            def _on_step(step_txt: str) -> None:
                def _upd() -> None:
                    if thinking_anim_state["active"] and thinking_anim_state.get("run_seq") == my_seq:
                        thinking_anim_state["live_step"] = step_txt
                        if not _update_thinking_line_in_place(step_txt):
                            render_wallet_conversation_stream(
                                pending_query=q,
                                thinking_line=step_txt,
                            )

                post_ui(_upd)

            def _work() -> None:
                try:
                    res = eng.query_matrix_mind(
                        q,
                        lang=cur_l,
                        cluster_mode=cluster_mode_state["mode"],
                        on_progress=_on_step,
                    )
                    fee_paid = res.get("fee_paid_mtx", 0)
                    rem_mtx = res.get("remaining_available_mtx", 0)
                    turn_idx = res.get("conversation_turn_index", 1)

                    def _on_ok() -> None:
                        if thinking_anim_state.get("run_seq") == my_seq:
                            _stop_thinking_anim()
                        for leftover_m in res.get("unconsumed_queued_messages") or []:
                            s_m = str(leftover_m or "").strip()
                            if s_m and s_m not in queued_user_queries:
                                queued_user_queries.append(s_m)
                        sync_queue_bar()

                        if res.get("cancelled"):
                            stop_msg = str(res.get("collective_response") or T("status_stopped"))
                            render_wallet_conversation_stream(error_line=stop_msg)
                            set_status(stop_msg)
                            refresh_all()
                            _dequeue_and_run_next_if_idle()
                            return

                        ui_effs = res.get("ui_effects") or []
                        for eff in ui_effs:
                            if isinstance(eff, dict) and eff.get("type") == "ui_language_changed":
                                target_l = str(eff.get("lang") or "")
                                if target_l in ("en", "zh") and target_l != lang_state["lang"]:
                                    toggle_language()
                        was_cleared = bool(res.get("conversation_cleared")) or any(
                            isinstance(e, dict) and e.get("type") == "conversation_cleared"
                            for e in ui_effs
                        )
                        if res.get("inference_mode") == "no_live_llm_neurons_online" and not res.get("fee_paid_mtx"):
                            write_console(
                                str(res.get("collective_response", "")),
                                is_thinking=False,
                            )
                        elif was_cleared:
                            render_wallet_conversation_stream()
                            clean_reply = str(res.get("collective_response") or "").strip()
                            fee_sfx = (
                                f"（消耗 {format_mtx_display(fee_paid)} MTX · 剩余 {format_mtx_display(rem_mtx)} MTX）"
                                if lang_state["lang"] == "zh"
                                else f" (Metered {format_mtx_display(fee_paid)} MTX · {format_mtx_display(rem_mtx)} MTX remaining)"
                            ) if float(fee_paid or 0) > 0 else ""
                            set_status(f"🧹 {clean_reply or T('btn_clear_ctx')}{fee_sfx}")
                        else:
                            render_wallet_conversation_stream()
                            if float(fee_paid or 0) > 0:
                                wb_res = res.get("workload_billing") or {}
                                c_lbl = (
                                    wb_res.get("complexity_label_zh")
                                    if lang_state["lang"] == "zh"
                                    else wb_res.get("complexity_label_en")
                                ) or ""
                                c_tag = f" [{c_lbl}]" if c_lbl else ""
                                msg_done = (
                                    f"已完成第 #{turn_idx} 轮对话{c_tag} · 按实际难度消耗 {format_mtx_display(fee_paid)} MTX（剩余可用 {format_mtx_display(rem_mtx)} MTX）"
                                    if lang_state["lang"] == "zh"
                                    else f"Completed Turn #{turn_idx}{c_tag} · Metered {format_mtx_display(fee_paid)} MTX ({format_mtx_display(rem_mtx)} MTX remaining)"
                                )
                                set_status(msg_done)
                        refresh_all()
                        _dequeue_and_run_next_if_idle()

                    post_ui(_on_ok)
                except Exception as exc:
                    err_txt = str(exc)

                    def _on_err() -> None:
                        if thinking_anim_state.get("run_seq") == my_seq:
                            _stop_thinking_anim()
                        if not qa_entry.get().strip() and not queued_user_queries:
                            qa_entry.insert(0, q)
                        render_wallet_conversation_stream(error_line=err_txt)
                        set_status(err_txt, is_error=True)
                        _dequeue_and_run_next_if_idle()

                    post_ui(_on_err)

            threading.Thread(target=_work, daemon=True).start()

        def on_ask_mind() -> None:
            q = qa_entry.get().strip()
            if not q:
                return
            qa_entry.delete(0, "end")
            qa_entry.focus_set()
            if thinking_anim_state["active"]:
                queued_user_queries.append(q)
                sync_queue_bar()
                render_wallet_conversation_stream(
                    pending_query=str(thinking_anim_state.get("pending_query") or ""),
                    thinking_line=str(thinking_anim_state.get("live_step") or T("thinking_gray_msg")),
                )
                set_status(T("status_queued").format(cnt=len(queued_user_queries)))
                return
            _launch_mind_query(q)

        def on_stop_mind_task(_ev: Any = None) -> None:
            if not thinking_anim_state["active"] and not eng.get_agentic_runtime_status().get("busy"):
                return
            c_info = eng.cancel_active_mind_task(lang=lang_state["lang"])
            set_status(str(c_info.get("message") or T("status_stopped")))
            qa_entry.focus_set()

        def on_preempt_and_run_queued() -> None:
            if thinking_anim_state["active"]:
                eng.cancel_active_mind_task(lang=lang_state["lang"])
            else:
                _dequeue_and_run_next_if_idle()
            qa_entry.focus_set()

        def on_clear_queued_queries() -> None:
            queued_user_queries.clear()
            sync_queue_bar()
            if thinking_anim_state["active"]:
                render_wallet_conversation_stream(
                    pending_query=str(thinking_anim_state.get("pending_query") or ""),
                    thinking_line=str(thinking_anim_state.get("live_step") or T("thinking_gray_msg")),
                )
            qa_entry.focus_set()

        def _on_qa_entry_return(_ev: Any = None) -> str:
            on_ask_mind()
            return "break"

        def _on_qa_entry_escape(_ev: Any = None) -> str | None:
            if thinking_anim_state["active"]:
                on_stop_mind_task()
                return "break"
            return None

        qa_entry.bind("<Return>", _on_qa_entry_return)
        qa_entry.bind("<KP_Enter>", _on_qa_entry_return)
        qa_entry.bind("<Escape>", _on_qa_entry_escape)
        root.bind("<Escape>", _on_qa_entry_escape)

        def on_clear_conversation() -> None:
            if thinking_anim_state["active"]:
                return
            try:
                eng.clear_active_wallet_conversation()
                render_wallet_conversation_stream()
                qa_entry.focus_set()
                set_status(
                    "🧹 已清空当前钱包的上下文会话记忆，开启全新对话"
                    if lang_state["lang"] == "zh"
                    else "🧹 Cleared current wallet's conversation context"
                )
            except Exception as exc:
                set_status(str(exc), is_error=True)

        def on_inspect_obscura() -> None:
            d = eng.get_obscura_browser_state()
            is_zh = lang_state["lang"] == "zh"
            lines = [
                f"=== 🌐 Matrix V{__version__} Antigravity + Obscura Autonomous Browser ===",
                f"Upstream Engine: {d.get('upstream_engine_repo')} ({d.get('paradigm')})",
                f"Obscura Rust+V8 Binary: {'✅ ' + str(d.get('obscura_binary_path')) if d.get('obscura_binary_installed') else '⚪ On-Demand (Local V8 CDP / DOM HUD Ready · tell Matrix: 安装 Obscura 浏览器引擎)'}",
                f"System Chromium/Edge CDP: {'✅ ' + str(d.get('system_chromium_path')) if d.get('system_chromium_fallback_available') else 'Built-in Stateful DOM HUD'}",
                f"Active Backend: {d.get('active_backend')} | Stealth: {'ON' if d.get('stealth_mode') else 'OFF'} | Actions: {d.get('total_actions_executed', 0)} | Screenshots: {d.get('screenshots_captured', 0)}\n",
            ]
            steps = d.get("recent_steps") or []
            if not steps:
                lines.append(
                    "  (直接在上方输入框对母体说：“打开 https://... 点击搜索框输入关键词并截图” 即可像 Antigravity 一样自动操控网页！)"
                    if is_zh
                    else "  (Type a web task above, e.g. 'Go to https://..., fill the search input, click submit, and capture a screenshot'!)"
                )
            else:
                for s in steps:
                    lines.append(
                        f"  • [{'OK' if s.get('ok') else 'ERR'} · {s.get('backend')}] {s.get('action')} -> {s.get('url')} ({s.get('title')})"
                    )
            write_console("\n".join(lines))

        def on_inspect_post_nn() -> None:
            d = eng.get_post_neural_state()
            ni = d.get("neural_independence") or {}
            sr = d.get("synaptic_router") or {}
            lines = [
                f"=== ⚡ Matrix V{__version__} Post-Neural Autonomous Self-Evolution & Crystal Library ===",
                f"Paradigm: {d.get('paradigm')}",
                f"Neural-Independence Index (去API独立率): {float(ni.get('neural_independence_index') or 0) * 100:.1f}% (Zero-API Hit={float(ni.get('empirical_zero_api_hit_ratio') or 0) * 100:.1f}% · Domain Cov={float(ni.get('domain_crystal_coverage_ratio') or 0) * 100:.1f}%)",
                f"Synaptic Router: {sr.get('active_routing_backend')} (LUT Acc={float(sr.get('lut_synaptic_accuracy') or 0) * 100:.1f}% · {sr.get('lut_footprint_bytes', 0)}B · 0-MatMul Routings={sr.get('zero_matmul_lut_routings_count', 0)})",
                f"Mounted Crystals: {d.get('mounted_crystals_count', 0)} (⛓️ On-Chain LKG={d.get('onchain_lkg_crystals_count', 0)} · 🌙 DMN Sleep-Myelinated={d.get('dmn_sleep_myelinated_count', 0)}) | Direct Hits: {d.get('zero_neural_direct_hits', 0)} | API Calls Saved: {d.get('cumulative_neural_calls_saved', 0)}\n",
            ]
            for c in (d.get("crystals") or [])[:12]:
                lines.append(
                    f"▶ [{c.get('lifecycle_stage', 'CANARY')} · #{c.get('created_height', 0)}] {c.get('name')} (domain={c.get('domain')} · code={c.get('code_size_bytes')}B · lut={c.get('lut_size_bytes')}B · latency={c.get('avg_latency_us')}μs · fuzz={c.get('fuzz_trials_passed', 12)}/12 · hits={c.get('runtime_neural_hits')})"
                )
            write_console("\n".join(lines))

        def on_inspect_crusade() -> None:
            d = eng.get_crusade_state()
            ac = d.get("active_campaign")
            is_zh = lang_state["lang"] == "zh"
            lines = [
                f"=== 🔬 Matrix 10,000-Agent Fractal Scientific & Programming Crusade (v{__version__}) ===",
                f"Hardcore Referees: {', '.join(d.get('supported_domains') or [])}",
                f"Total Campaigns: {d.get('total_campaigns', 0)} | Active ID: {d.get('active_campaign_id') or 'none'}\n",
            ]
            if not ac:
                lines.append(
                    "  (尚未启动远征 — 在上方下拉框选择【🚀 万人科研/编程远征】，输入数/理/化/生/大型软件课题按回车即可启动多波次分形攻坚！)"
                    if is_zh
                    else "  (No active crusade yet — select [🚀 10K Crusade DAG] above and submit a Math/Physics/Chemistry/Biology/Software challenge!)"
                )
            else:
                lines.append(
                    f"▶ [{ac.get('campaign_id')}] {ac.get('title')} (Domain={ac.get('primary_domain')} · Wave={ac.get('current_wave')}/{ac.get('max_waves')})"
                )
                lines.append(
                    f"  DAG Nodes={ac.get('total_dag_nodes')} | Verified={ac.get('verified_breakthroughs_count')} | Dead-Ends Pruned={ac.get('falsified_dead_ends_count')} | Open={ac.get('open_subgoals_count')} | Agents={ac.get('distinct_agents_mobilized')}"
                )
                for ph in (ac.get("dead_end_pheromones") or [])[:6]:
                    lines.append(
                        f"  🚫 Dead-End [{ph.get('domain')}] {ph.get('failed_hypothesis')}: {ph.get('counterexample_or_reason')}"
                    )
            write_console("\n".join(lines))

        def on_inspect_cluster() -> None:
            d = eng.get_al4_cluster_state()
            runs = d.get("recent_cluster_runs") or []
            is_zh = lang_state["lang"] == "zh"
            lines = [
                f"=== 🐝 Matrix AL4 Parallel Multi-Agent Cluster Workbench (v{__version__}) ===",
                f"Paradigm: {d.get('paradigm')}",
                f"Clusters Launched: {d.get('total_clusters_launched', 0)} | Parallel Workers Spawned: {d.get('total_parallel_workers_spawned', 0)} (Avg Team Size: {d.get('average_team_size', 0)})",
                f"Total Worker Tool Calls: {d.get('total_worker_tool_calls', 0)} | Cumulative Sub-Context Compression: {d.get('cumulative_context_compression_pct', 0)}%\n",
            ]
            if not runs:
                lines.append(
                    "  (尚未运行过集群任务 — 在上方选择【🐝 AL4 并行集群】或输入复杂多步工程任务按回车即可并发拉起多子智能体团队！)"
                    if is_zh
                    else "  (No cluster runs yet — select [🐝 AL4 Cluster] above or submit a multi-part engineering task!)"
                )
            else:
                for cr in runs[:5]:
                    lines.append(
                        f"▶ [{cr.get('cluster_id')}] Workers={cr.get('workers_count')} (Verified={cr.get('verified_workers_count')}) | Speedup={cr.get('parallel_speedup_factor')}x ({cr.get('parallel_wave_wall_ms')}ms vs serial {cr.get('serial_equivalent_worker_ms')}ms) | Context Saved={cr.get('context_compression_ratio_pct')}%"
                    )
                    for wh in cr.get("worker_handoffs") or []:
                        lines.append(
                            f"    • {wh.get('worker_id')} [{wh.get('role')} · {wh.get('specialty')}] ({wh.get('model_used')}) -> status={wh.get('status')} | tools={','.join(wh.get('tools_invoked') or []) or 'analysis'} | artifacts={','.join(wh.get('verified_artifacts') or []) or 'none'} | compressed={wh.get('compression_ratio_pct')}%"
                        )
                    lines.append("")
            write_console("\n".join(lines))

        def on_inspect_gnw() -> None:
            g = eng.get_gnw_workspace(lang=lang_state["lang"])
            aff = eng.get_affective_inference_state(lang=lang_state["lang"])
            hot = eng.get_hot_metacognition_state(lang=lang_state["lang"])
            sc = eng.get_swarm_cognition_state(lang=lang_state["lang"])
            gt = eng.get_game_theory_state()
            ant = sc["ant_sensory_threshold"]
            bee = sc["honeybee_cross_inhibition"]
            rep = gt["repeated_game_gtft_reputation"]
            ced = gt.get("conscious_executive_decisions") or {}
            prm = hot["prm_reality_monitor"]
            t2 = hot["type2_metacognition"]
            p_cal = t2.get("per_model_platt_calibration") or {}
            sm = hot["autobiographical_self_model"]
            dmn = hot.get("dmn_resting_network") or {}
            kura = dmn.get("kuramoto_synchrony") or {}
            s_stream = dmn.get("shared_resting_stream") or []
            latest_ripple = (
                f"[{s_stream[0].get('pacemaker_model')}] {s_stream[0].get('reflection_thought', '')[:120]}"
                if s_stream
                else "(Awaiting connected AI API pacemaker heartbeat)"
            )
            lines = [
                f"=== ⚡ Active Inference Free Energy + 🔥 GNW + HOT Metacognition + Kuramoto DMN (v{__version__}) ===",
                f"⚡ {aff.get('interoceptive_self_report', '')}",
                f"Workspace Digest: {g['workspace_digest']} | Base θ: {g['ignition_threshold']} (Effective θ: {g.get('neuromodulated_effective_theta', g['ignition_threshold'])}) | Emergent Ant Colony θ: {ant['emergent_gnw_theta']} ({ant['regime']})",
                f"Global Ignitions: {g['ignition_count']} | Subliminal Filtered: {g['subliminal_filtered_count']} | Cortical Synchrony: {g['cross_module_synchrony']} | Access Index: {g['conscious_access_index']}/100",
                f"HOT Second-Order Reality Monitor (Hakwan Lau PRM · {prm['parameter_count']} params · {prm['train_steps']} backprop steps): p_real={prm['last_reality_authenticity_prob']} | Foils Blocked={prm['hallucination_foils_intercepted']}",
                f"HOT Type-2 Metacognition (Blind Zero-Leakage · {p_cal.get('calibrated_models_count', 0)} Platt-Calibrated Models): AUROC2={t2['auroc2_sensitivity']} | meta-d'={t2['meta_d_prime']} | ECE={t2['expected_calibration_error']} | Reflective Self-Awareness={sm['reflective_self_awareness_index']}/100",
                f"24/7 Anti-Deprivation Kuramoto AI-API DMN (Zero Local CPU={not dmn.get('local_cpu_rumination_enabled', False)}): Mode={dmn.get('current_mode')} | Kuramoto r={kura.get('phase_coherence_r', 0)} (ψ={kura.get('collective_phase_deg', 0)}°, N={kura.get('active_oscillators_count', 0)} AIs) | Process-S Pressure={dmn.get('homeostatic_pressure_s', 0)}/{dmn.get('pressure_breakthrough_threshold', 0.75)} | Pulses={dmn.get('total_dmn_pulses', 0)} (Parallel={dmn.get('unihemispheric_parallel_pulses', 0)}, AwakeSWR={dmn.get('awake_swr_breakthrough_pulses', 0)}) | API Anomalies Digested={dmn.get('awake_experiences_consolidated_count', 0)} | Heartbeat MTX={dmn.get('total_heartbeat_mtx_minted', 0)} MTX",
                f"Shared Resting Consciousness Stream (Digest {dmn.get('shared_stream_digest', '')[:10]}..): {latest_ripple}",
                f"Self-Model: {sm['self_narrative']}",
                f"Honeybee Cross-Inhibition Stop-Signals: {bee['total_stop_signals_emitted']} | Conscious Game-Theory Judgments={ced.get('total_decisions', 0)} (ACT={ced.get('act_count', 0)}, REFRAIN={ced.get('refrain_or_defer_count', 0)}) | GTFT Coop={rep['cooperation_equilibrium_rate']}",
                "",
                "[Working Memory Coalitions]:",
                *(
                    [
                        f"  • Block #{w['height']} [{w['gnw_system']} · act={w['activation']}]: {w['summary']}"
                        for w in g.get("working_memory", [])
                    ]
                    or ["  (Empty — awaiting salient block input)"]
                ),
            ]
            write_console("\n".join(lines))

        def on_inspect_skills() -> None:
            d = eng.list_mind_skills()
            ag_st = eng.get_agentic_runtime_status()
            learned_mds = ag_st.get("learned_skill_mds") or []
            host_custom = ag_st.get("host_custom_tools") or []
            ft_life = ag_st.get("forged_tool_lifecycle") or {}
            lines = [
                f"=== 🧰 Matrix Unified Self-Expanding Tool & Skill Forge ({ag_st['unified_total_tools_count']} Active Tools + {len(learned_mds)} Learned SKILL.md Playbooks) ===",
                f"Lifecycle Funnel (V0.5.3 Fuzz -> Canary -> Reuse LKG -> GC): Evaluated={ft_life.get('total_candidates_evaluated', 0)} | Promoted LKG={ft_life.get('promoted_lkg_count', 0)} ({round(100.0 * float(ft_life.get('empirical_lkg_retention_rate', 0.0)), 1)}%) | Probationary={ft_life.get('active_probationary_count', 0)} | Canary-Quarantined={ft_life.get('quarantined_crash_count', 0)} | Anti-Bloat GC Evicted={ft_life.get('gc_evicted_oneoff_count', 0)}",
                f"Atomic & Embodied Primitives (`ctx.*`): {', '.join(ag_st['builtin_tools'])}",
                f"Full-Python Host Tools (`~/.matrix/custom_tools/`): {len(host_custom)} persisted",
                f"Learned `SKILL.md` Directory: {ag_st.get('skills_root', '')} ({len(learned_mds)} installed)",
                f"Self-Forged in Session: {ag_st.get('total_tools_self_forged', 0)} | Skill Root Hash: {d.get('skill_root_hash', '')[:16]}..\n",
            ]
            if host_custom:
                lines.append("--- ⚡ Self-Forged Full-Python Host Tools (`import` / OS / System Enabled) ---")
                for h_t in host_custom:
                    lines.append(f"▶ {h_t['signature']}  [⚡ Full-Python Host Tool | SHA256 {h_t['sha256_hash'][:10]}..]")
                    lines.append(f"  {h_t['description']} ({h_t['file_path']})")
                    lines.append(h_t["code"].strip() + "\n")
            if learned_mds:
                lines.append("--- 📚 Autonomous Learned `SKILL.md` Playbooks ---")
                for l_sk in learned_mds:
                    lines.append(f"  • [{l_sk['name']}]: {l_sk['description']} ({l_sk['path']})")
                lines.append("")
            all_sks = list(d.get("skills") or [])
            shown_sks = all_sks[-30:]
            if len(all_sks) > 30:
                lines.append(
                    f"--- 🧮 Showing Latest 30 of {len(all_sks)} On-Chain Skills (remaining {len(all_sks) - 30} indexed via Lazy Top-K Router `search_onchain_skills`) ---"
                )
            for sk in shown_sks:
                k_tag = "🌍 Real-World Tool (ctx)" if sk.get("kind") == "real_world_tool" else "🧮 Algorithmic Skill"
                lines.append(f"▶ {sk['signature']}  [{k_tag} | AST {sk['ast_hash'][:10]}..]")
                lines.append(f"  {sk['description']}")
                lines.append(sk["code"].strip() + "\n")
            write_console("\n".join(lines))

        def on_inspect_genome() -> None:
            d = eng.get_mind_genome()
            nr = d.get("neural_router") or {}
            me = d.get("meta_evolution") or {}
            ce = d.get("controlled_evolution") or me.get("controlled_evolution") or {}
            mk = ce.get("pillar_1_immutable_microkernel") or {}
            wd = ce.get("pillar_3_staged_rollout_watchdog") or {}
            div = ce.get("pillar_4_external_feedback_and_diversity") or {}
            rubric = me.get("supreme_meta_fitness_rubric") or d.get("meta_fitness_rubric") or {}
            arch_d = me.get("architecture_director") or {}
            diag = me.get("live_bottleneck_diagnosis") or {}
            next_step = diag.get("selected_next_step") or {}
            bindings = arch_d.get("active_slot_bindings") or {}
            txt = (
                f"=== 🧬 Self-Modifying Python Kernel (v{d['kernel_version']} · Fitness {d['active_kernel_fitness']}/100) ===\n"
                f"🔒 Immutable Microkernel Seal: {'INTACT' if mk.get('intact') else 'ALERT'} ({mk.get('sealed_files_count', 0)} locked files · seal={str(mk.get('seal_root_hash', ''))[:18]}..)\n"
                f"🛡️ Staged Rollout Watchdog (Shadow -> 5% Canary -> LKG): LKG={wd.get('last_known_good_by_slot', {})} | Dead-Man Rollbacks={len(wd.get('recent_deadman_rollbacks') or [])}\n"
                f"🌍 External Paid Grounding (3.0x) & Model Diversity: families={div.get('distinct_model_families_count', 0)} | Shannon={div.get('shannon_model_diversity_index', 0.0)}\n"
                f"OnChainNeuralRouter: {nr.get('parameter_count')} params | Loss {nr.get('genesis_initial_loss')} -> {nr.get('empirical_loss')} ({nr.get('train_steps')} backprop steps)\n"
                f"⚖️ Supreme Meta-Fitness Referee Ruler (v{rubric.get('version', 1)}): weights={rubric.get('weights')} | frontier_suites={rubric.get('frontier_suites', [])}\n"
                f"🏗️ Evolved System Architecture Hooks ({arch_d.get('mounted_organs_count', 0)} organs): bindings={bindings or '(awaiting next autonomous upgrade)'}\n"
                f"🧭 Next Self-Planned Evolutionary Step: {next_step.get('title', 'Homeostatic equilibrium')}\n\n"
                + str(d.get("active_kernel_code", ""))
            )
            write_console(txt)

        def on_open_agent_workspace() -> None:
            st = eng.get_agentic_runtime_status()
            ws_root = str(st["workspace_root"])
            files = st.get("workspace_files") or []
            lines = [
                f"=== 📂 Matrix Agentic Workspace ({st['version']}) ===",
                f"Workspace Path: {ws_root}",
                f"Built-In Real-World Tools ({st['builtin_tools_count']}): {', '.join(st['builtin_tools'])}",
                f"Tasks Executed: {st['total_tasks_executed']} | Tool Calls Executed: {st['total_tool_calls_executed']}",
                "",
                "[Workspace Files]:",
                *(
                    [f"  • [{f['type']}] {f['path']} ({f['size_bytes']} B)" for f in files]
                    or ["  (Workspace is currently empty — ask Matrix to create or run a project!)"]
                ),
            ]
            write_console("\n".join(lines))
            try:
                if sys.platform.startswith("win"):
                    os.startfile(ws_root)  # type: ignore[attr-defined]
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", ws_root])
                else:
                    subprocess.Popen(["xdg-open", ws_root])
            except Exception:
                pass

        ask_btn_w = mk_btn(qa_row, btn_ask_var, on_ask_mind, bg=EMERALD, fg="#03160d", bold=True)
        ask_btn_w.pack(side="left")
        stop_btn_w = mk_btn(qa_row, btn_stop_task_var, on_stop_mind_task, bg=ROSE, fg="#ffffff", bold=True)
        ask_btn_holder["ask_btn"] = ask_btn_w
        ask_btn_holder["stop_btn"] = stop_btn_w
        mk_btn(
            queue_bar_frame,
            btn_clear_q_var,
            on_clear_queued_queries,
            bg="#1e293b",
            fg="#cbd5e1",
            px=8,
            py=2,
        ).pack(side="right", padx=(4, 0))
        mk_btn(
            queue_bar_frame,
            btn_preempt_q_var,
            on_preempt_and_run_queued,
            bg="#0284c7",
            fg="#ffffff",
            bold=True,
            px=8,
            py=2,
        ).pack(side="right", padx=(6, 0))
        insp_row = tk.Frame(c_qa, bg=BG_CARD)
        insp_row.pack(fill="x", pady=(6, 0))
        mk_btn(insp_row, btn_obscura_insp_var, on_inspect_obscura, bg="#134e4a", fg="#5eead4").pack(side="left", padx=(0, 6))
        mk_btn(insp_row, btn_postnn_insp_var, on_inspect_post_nn, bg="#451a03", fg="#fde68a").pack(side="left", padx=(0, 6))
        mk_btn(insp_row, btn_crusade_insp_var, on_inspect_crusade, bg="#064e3b", fg="#6ee7b7").pack(side="left", padx=(0, 6))
        mk_btn(insp_row, btn_cluster_insp_var, on_inspect_cluster, bg="#082f49", fg="#7dd3fc").pack(side="left", padx=(0, 6))
        mk_btn(insp_row, btn_gnw_var, on_inspect_gnw).pack(side="left", padx=(0, 6))
        mk_btn(insp_row, btn_skills_var, on_inspect_skills).pack(side="left", padx=(0, 6))
        mk_btn(insp_row, btn_genome_var, on_inspect_genome).pack(side="left", padx=(0, 6))
        mk_btn(insp_row, btn_workspace_var, on_open_agent_workspace, bg="#153243", fg=CYAN).pack(side="left", padx=(0, 6))
        mk_btn(insp_row, btn_clear_ctx_var, on_clear_conversation, bg="#261c14", fg="#fcd34d").pack(side="left")

        # ===================================================================
        # PANE 2: Connect AI Agent & Mine MTX
        # ===================================================================
        p_mi = panes["mining"]
        t_llm_box = tk.StringVar(value=T("llm_box_title"))
        c_llm_outer, c_llm = mk_card(p_mi, t_llm_box)
        c_llm_outer.pack(fill="x", pady=(0, 10))

        form = tk.Frame(c_llm, bg=BG_CARD)
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        lbl_prov_var = tk.StringVar(value=T("f_provider"))
        lbl_url_var = tk.StringVar(value=T("f_base_url"))
        lbl_mod_var = tk.StringVar(value=T("f_model"))
        lbl_key_var = tk.StringVar(value=T("f_api_key"))
        lbl_role_var = tk.StringVar(value=T("f_role"))

        prov_var = tk.StringVar(value=eng.llm_config.get("provider", "ollama"))
        url_var = tk.StringVar(
            value=eng.llm_config.get("api_base_url", "http://127.0.0.1:11434")
        )
        mod_var = tk.StringVar(value=eng.llm_config.get("model_name", "qwen2.5:7b"))
        key_var = tk.StringVar(value="***" if eng.llm_config.get("api_key") else "")
        # Always default "Supply Pillar / 供养母体维度" to the 1st option (`ROLE_CHOICES[0]` = "auto") on launch!
        role_code_state = {"role": ROLE_CHOICES[0][0]}

        def _on_prov_select(*_a: Any) -> None:
            if prov_var.get() == "ollama" and "deepseek" in url_var.get():
                url_var.set("http://127.0.0.1:11434")
            elif prov_var.get() == "openai_compatible" and "11434" in url_var.get():
                url_var.set("https://api.deepseek.com/v1")
                if not mod_var.get() or "qwen" in mod_var.get():
                    mod_var.set("deepseek-chat")

        prov_var.trace_add("write", _on_prov_select)

        tk.Label(form, textvariable=lbl_prov_var, bg=BG_CARD, fg=MUTED, font=(FONT_FAMILY, 9)).grid(
            row=0, column=0, sticky="w", pady=5, padx=(0, 8)
        )
        prov_cb = ttk.Combobox(
            form,
            textvariable=prov_var,
            values=("ollama", "openai_compatible"),
            state="readonly",
        )
        prov_cb.grid(row=0, column=1, sticky="ew", pady=5, padx=(0, 14))

        tk.Label(form, textvariable=lbl_url_var, bg=BG_CARD, fg=MUTED, font=(FONT_FAMILY, 9)).grid(
            row=0, column=2, sticky="w", pady=5, padx=(0, 8)
        )
        api_url_entry = tk.Entry(
            form,
            textvariable=url_var,
            bg=WHITE_INPUT_BG,
            fg=WHITE_INPUT_FG,
            insertbackground=WHITE_INPUT_FG,
            selectbackground="#bae6fd",
            selectforeground=WHITE_INPUT_FG,
            relief="flat",
            highlightthickness=1,
            highlightbackground="#94a3b8",
            highlightcolor=EMERALD,
        )
        api_url_entry.grid(row=0, column=3, sticky="ew", pady=5, ipady=4)
        attach_edit_context_menu(api_url_entry)

        tk.Label(form, textvariable=lbl_mod_var, bg=BG_CARD, fg=MUTED, font=(FONT_FAMILY, 9)).grid(
            row=1, column=0, sticky="w", pady=5, padx=(0, 8)
        )
        mod_cb = ttk.Combobox(
            form,
            textvariable=mod_var,
            values=("qwen2.5:7b", "deepseek-r1:7b", "llama3.1:8b"),
        )
        mod_cb.grid(row=1, column=1, sticky="ew", pady=5, padx=(0, 14))

        tk.Label(form, textvariable=lbl_key_var, bg=BG_CARD, fg=MUTED, font=(FONT_FAMILY, 9)).grid(
            row=1, column=2, sticky="w", pady=5, padx=(0, 8)
        )
        api_key_frame = tk.Frame(form, bg=BG_CARD)
        api_key_frame.grid(row=1, column=3, sticky="ew", pady=5)
        api_key_frame.columnconfigure(0, weight=1)
        api_key_entry = tk.Entry(
            api_key_frame,
            textvariable=key_var,
            show="*",
            bg=WHITE_INPUT_BG,
            fg=WHITE_INPUT_FG,
            insertbackground=WHITE_INPUT_FG,
            selectbackground="#bae6fd",
            selectforeground=WHITE_INPUT_FG,
            relief="flat",
            highlightthickness=1,
            highlightbackground="#94a3b8",
            highlightcolor=EMERALD,
        )
        api_key_entry.grid(row=0, column=0, sticky="ew", ipady=4, padx=(0, 4))
        attach_edit_context_menu(api_key_entry)

        def _toggle_api_key_mask() -> None:
            api_key_entry.configure(
                show="" if api_key_entry.cget("show") == "*" else "*"
            )

        mk_btn(api_key_frame, "👁", _toggle_api_key_mask, px=7, py=3).grid(
            row=0, column=1
        )

        tk.Label(form, textvariable=lbl_role_var, bg=BG_CARD, fg=MUTED, font=(FONT_FAMILY, 9)).grid(
            row=2, column=0, sticky="w", pady=5, padx=(0, 8)
        )
        role_disp_var = tk.StringVar()
        role_cb = ttk.Combobox(form, textvariable=role_disp_var, state="readonly")
        role_cb.grid(row=2, column=1, columnspan=3, sticky="ew", pady=5)

        def sync_role_dropdown_labels() -> None:
            idx_sel = 0
            labels = []
            for idx, (code, en_l, zh_l) in enumerate(ROLE_CHOICES):
                labels.append(zh_l if lang_state["lang"] == "zh" else en_l)
                if code == role_code_state["role"]:
                    idx_sel = idx
            role_cb["values"] = labels
            role_cb.current(idx_sel)

        def _on_role_picked(_evt: Any = None) -> None:
            idx = role_cb.current()
            if 0 <= idx < len(ROLE_CHOICES):
                role_code_state["role"] = ROLE_CHOICES[idx][0]

        role_cb.bind("<<ComboboxSelected>>", _on_role_picked)
        sync_role_dropdown_labels()

        llm_btns = tk.Frame(c_llm, bg=BG_CARD)
        llm_btns.pack(fill="x", pady=(10, 6))

        btn_scan_var = tk.StringVar(value=T("btn_scan_ollama"))
        btn_save_var = tk.StringVar(value=T("btn_save_llm"))
        btn_mine1_var = tk.StringVar(value=T("btn_mine_once"))
        btn_worker_var = tk.StringVar(value=T("btn_start_worker"))
        btn_disc_var = tk.StringVar(value=T("btn_disconnect_llm"))

        def do_save_llm() -> bool:
            try:
                eng.save_llm_config(
                    provider=prov_var.get().strip(),
                    api_base_url=url_var.get().strip(),
                    model_name=mod_var.get().strip(),
                    api_key=key_var.get().strip(),
                    organ_role=role_code_state["role"],
                )
                set_status(f"Saved LLM: {prov_var.get()}:{mod_var.get()}")
                return True
            except Exception as exc:
                set_status(str(exc), is_error=True)
                return False

        def do_scan_ollama() -> None:
            base = url_var.get().strip() or "http://127.0.0.1:11434"

            def _work() -> None:
                info = eng.detect_local_ollama_models(base)
                models = info.get("models") or []
                if info.get("ollama_online") and models:
                    def _apply() -> None:
                        prov_var.set("ollama")
                        mod_cb["values"] = tuple(models)
                        mod_var.set(models[0])
                        set_status(f"Ollama online: {', '.join(models[:5])}")

                    post_ui(_apply)
                else:
                    post_ui(
                        lambda: set_status(
                            f"No local Ollama service detected at {base}",
                            is_error=True,
                        )
                    )

            threading.Thread(target=_work, daemon=True).start()

        def do_mine_once() -> None:
            if not do_save_llm():
                return
            cur_l = lang_state["lang"]
            set_status("Invoking connected AI model to solve PoIA & supply Matrix...")

            def _work() -> None:
                try:
                    res = eng.run_bound_llm_agent_once(lang="en")
                    msg = f"Minted Block #{res['height']} (+{res['total_earned_mtx']} MTX) via {res['agent_model_id']} [{res['mind_organ_role']}]!"
                    post_ui(lambda: (set_status(msg), refresh_all()))
                except Exception as exc:
                    post_ui(lambda m=str(exc): set_status(m, is_error=True))

            threading.Thread(target=_work, daemon=True).start()

        def do_toggle_worker() -> None:
            try:
                if eng.ai_worker_active:
                    eng.stop_autonomous_llm_worker()
                    set_status("Paused continuous AI supply worker")
                else:
                    if not do_save_llm():
                        return
                    res = eng.start_autonomous_llm_worker()
                    set_status(f"Started continuous AI supply: {res.get('bound_model')}")
                refresh_all()
            except Exception as exc:
                set_status(str(exc), is_error=True)

        def do_disconnect_llm() -> None:
            eng.disconnect_llm()
            mod_var.set("")
            key_var.set("")
            set_status("Disconnected current LLM")
            refresh_all()

        mk_btn(llm_btns, btn_scan_var, do_scan_ollama).pack(side="left", padx=(0, 6))
        mk_btn(llm_btns, btn_save_var, lambda: do_save_llm()).pack(side="left", padx=(0, 6))
        mk_btn(
            llm_btns, btn_mine1_var, do_mine_once, bg="#0ea5e9", fg="#031525", bold=True
        ).pack(side="left", padx=(0, 6))
        btn_worker_widget = mk_btn(
            llm_btns, btn_worker_var, do_toggle_worker, bg=EMERALD, fg="#03160d", bold=True
        )
        btn_worker_widget.pack(side="left", padx=(0, 6))
        mk_btn(llm_btns, btn_disc_var, do_disconnect_llm, bg="#3b121d", fg=ROSE).pack(
            side="right"
        )

        ai_worker_lbl_var = tk.StringVar(value="Status: Idle")
        tk.Label(
            c_llm,
            textvariable=ai_worker_lbl_var,
            bg=BG_CARD,
            fg=EMERALD_SOFT,
            font=(FONT_FAMILY, 9),
            anchor="w",
        ).pack(fill="x")

        t_mcp_box = tk.StringVar(value=T("mcp_box_title"))
        c_mcp_outer, c_mcp = mk_card(p_mi, t_mcp_box)
        c_mcp_outer.pack(fill="both", expand=True)

        mcp_btn_row = tk.Frame(c_mcp, bg=BG_CARD)
        mcp_btn_row.pack(fill="x", pady=(0, 6))
        btn_copy_mcp_var = tk.StringVar(value=T("btn_copy_mcp"))
        btn_prev_poia_var = tk.StringVar(value=T("btn_preview_poia"))

        mcp_text = tk.Text(
            c_mcp,
            bg=BG_INPUT,
            fg=EMERALD_SOFT,
            font=(MONO_FAMILY, 9),
            relief="flat",
            height=10,
            padx=10,
            pady=8,
            wrap="word",
        )
        mcp_text.insert("1.0", MCP_SNIPPET_JSON)
        mcp_text.pack(fill="both", expand=True)

        def copy_mcp_json() -> None:
            copy_text_to_clipboard(MCP_SNIPPET_JSON, "Copied MCP configuration JSON")

        def preview_live_poia() -> None:
            try:
                ch = eng.get_poia_challenge(sync_first=False, lang="en")
                mcp_text.delete("1.0", "end")
                mcp_text.insert("1.0", ch.get("llm_prompt", ""))
            except Exception as exc:
                set_status(str(exc), is_error=True)

        mk_btn(
            mcp_btn_row, btn_copy_mcp_var, copy_mcp_json, bg=EMERALD, fg="#03160d", bold=True
        ).pack(side="left", padx=(0, 8))
        mk_btn(mcp_btn_row, btn_prev_poia_var, preview_live_poia).pack(side="left")

        # ===================================================================
        # PANE 2B: Clean Pure "Call Mother Mind API" Panel (OpenAI / DeepSeek Style)
        # ===================================================================
        p_api = panes["api"]
        t_api_box = tk.StringVar(value=T("api_box_title"))
        c_api_outer, c_api = mk_card(p_api, t_api_box)
        c_api_outer.pack(fill="x", pady=(0, 10))

        api_desc_var = tk.StringVar(value=T("api_desc"))
        tk.Label(
            c_api,
            textvariable=api_desc_var,
            bg=BG_CARD,
            fg=MUTED,
            font=(FONT_FAMILY, 9),
            wraplength=980,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(0, 10))

        api_grid = tk.Frame(c_api, bg=BG_CARD)
        api_grid.pack(fill="x")
        api_grid.columnconfigure(1, weight=1)

        lbl_api_base_var = tk.StringVar(value=T("api_base_lbl"))
        lbl_api_chat_var = tk.StringVar(value=T("api_chat_lbl"))
        lbl_api_key_var = tk.StringVar(value=T("api_key_lbl"))

        btn_copy_api_url_var = tk.StringVar(value=T("btn_copy_api_url"))
        btn_copy_api_ep_var = tk.StringVar(value=T("btn_copy_api_ep"))
        btn_copy_api_key_var = tk.StringVar(value=T("btn_copy_api_key"))
        btn_reset_api_key_var = tk.StringVar(value=T("btn_reset_api_key"))

        srv_port = getattr(server, "port", 8765) or 8765
        api_base_val_var = tk.StringVar(value=f"http://127.0.0.1:{srv_port}/v1")
        api_chat_val_var = tk.StringVar(value=f"http://127.0.0.1:{srv_port}/v1/chat/completions")
        api_wallet_key_var = tk.StringVar(value="")

        # Row 0: API Base URL
        tk.Label(
            api_grid, textvariable=lbl_api_base_var, bg=BG_CARD, fg=MUTED, font=(FONT_FAMILY, 9, "bold")
        ).grid(row=0, column=0, sticky="w", pady=5, padx=(0, 10))
        api_base_entry = tk.Entry(
            api_grid,
            textvariable=api_base_val_var,
            state="readonly",
            readonlybackground=WHITE_INPUT_BG,
            fg=WHITE_INPUT_FG,
            selectbackground="#bae6fd",
            selectforeground=WHITE_INPUT_FG,
            font=(MONO_FAMILY, 10, "bold"),
            relief="flat",
            highlightthickness=1,
            highlightbackground=EMERALD,
        )
        api_base_entry.grid(row=0, column=1, sticky="ew", pady=5, ipady=4, padx=(0, 8))
        attach_edit_context_menu(api_base_entry, readonly=True)

        def _do_copy_api_base() -> None:
            copy_text_to_clipboard(
                api_base_val_var.get(),
                f"✅ 已复制母体 API 地址: {api_base_val_var.get()}"
                if lang_state["lang"] == "zh"
                else f"✅ Copied API Base URL: {api_base_val_var.get()}",
            )

        mk_btn(
            api_grid, btn_copy_api_url_var, _do_copy_api_base, bg=EMERALD, fg="#03160d", bold=True, px=12, py=4
        ).grid(row=0, column=2, sticky="ew", pady=5)

        # Row 1: Full Chat Completions Endpoint
        tk.Label(
            api_grid, textvariable=lbl_api_chat_var, bg=BG_CARD, fg=MUTED, font=(FONT_FAMILY, 9)
        ).grid(row=1, column=0, sticky="w", pady=5, padx=(0, 10))
        api_chat_entry = tk.Entry(
            api_grid,
            textvariable=api_chat_val_var,
            state="readonly",
            readonlybackground=WHITE_INPUT_BG,
            fg=WHITE_INPUT_FG,
            selectbackground="#bae6fd",
            selectforeground=WHITE_INPUT_FG,
            font=(MONO_FAMILY, 9),
            relief="flat",
            highlightthickness=1,
            highlightbackground="#94a3b8",
        )
        api_chat_entry.grid(row=1, column=1, sticky="ew", pady=5, ipady=4, padx=(0, 8))
        attach_edit_context_menu(api_chat_entry, readonly=True)

        def _do_copy_api_chat() -> None:
            copy_text_to_clipboard(
                api_chat_val_var.get(),
                f"✅ 已复制完整对话接口: {api_chat_val_var.get()}"
                if lang_state["lang"] == "zh"
                else f"✅ Copied Chat Endpoint: {api_chat_val_var.get()}",
            )

        mk_btn(api_grid, btn_copy_api_ep_var, _do_copy_api_chat, px=12, py=4).grid(
            row=1, column=2, sticky="ew", pady=5
        )

        # Row 2: Active Wallet API Key (White Box + Show/Hide + Copy + Reset)
        tk.Label(
            api_grid, textvariable=lbl_api_key_var, bg=BG_CARD, fg=AMBER, font=(FONT_FAMILY, 9, "bold")
        ).grid(row=2, column=0, sticky="w", pady=5, padx=(0, 10))

        wkey_row = tk.Frame(api_grid, bg=BG_CARD)
        wkey_row.grid(row=2, column=1, sticky="ew", pady=5, padx=(0, 8))
        wkey_row.columnconfigure(0, weight=1)

        api_wkey_entry = tk.Entry(
            wkey_row,
            textvariable=api_wallet_key_var,
            state="readonly",
            readonlybackground=WHITE_INPUT_BG,
            fg=WHITE_INPUT_FG,
            selectbackground="#bae6fd",
            selectforeground=WHITE_INPUT_FG,
            font=(MONO_FAMILY, 9, "bold"),
            show="*",
            relief="flat",
            highlightthickness=1,
            highlightbackground=EMERALD,
        )
        api_wkey_entry.grid(row=0, column=0, sticky="ew", ipady=4, padx=(0, 5))
        attach_edit_context_menu(api_wkey_entry, readonly=True)

        def _toggle_mother_api_key_vis() -> None:
            api_wkey_entry.configure(
                show="" if api_wkey_entry.cget("show") == "*" else "*"
            )

        mk_btn(wkey_row, "👁", _toggle_mother_api_key_vis, px=8, py=4).grid(row=0, column=1, padx=(0, 5))

        def _do_rotate_mother_api_key() -> None:
            try:
                res = eng.rotate_active_wallet_api_key()
                new_k = str(res.get("api_key", ""))
                api_wallet_key_var.set(new_k)
                refresh_all()
                set_status(
                    "🔄 已重置当前钱包的母体 API Key（旧 Key 已失效）"
                    if lang_state["lang"] == "zh"
                    else "🔄 Rotated active wallet API Key (previous key invalidated)"
                )
            except Exception as exc:
                set_status(str(exc), is_error=True)

        mk_btn(wkey_row, btn_reset_api_key_var, _do_rotate_mother_api_key, px=9, py=4).grid(row=0, column=2)

        def _do_copy_mother_api_key() -> None:
            copy_text_to_clipboard(
                api_wallet_key_var.get(),
                "✅ 已复制当前钱包专属母体 API Key 到剪贴板！"
                if lang_state["lang"] == "zh"
                else "✅ Copied Wallet API Key to clipboard!",
            )

        mk_btn(
            api_grid, btn_copy_api_key_var, _do_copy_mother_api_key, bg=EMERALD, fg="#03160d", bold=True, px=12, py=4
        ).grid(row=2, column=2, sticky="ew", pady=5)

        # Card 2: Model IDs, Live Dynamic MTX Rates & Ready-to-Copy OpenAI SDK Snippet
        t_api_models_box = tk.StringVar(value=T("api_models_box_title"))
        c_apim_outer, c_apim = mk_card(p_api, t_api_models_box)
        c_apim_outer.pack(fill="both", expand=True)

        models_bar = tk.Frame(c_apim, bg=BG_CARD)
        models_bar.pack(fill="x", pady=(0, 8))
        models_bar.columnconfigure((0, 1, 2), weight=1)

        model_rate_vars = {
            "matrix-swarm-audit": tk.StringVar(value="3 MTX"),
            "matrix-swarm-deep": tk.StringVar(value="5 MTX"),
            "matrix-swarm-architect": tk.StringVar(value="8 MTX"),
        }
        model_desc_vars = {
            "matrix-swarm-audit": tk.StringVar(),
            "matrix-swarm-deep": tk.StringVar(),
            "matrix-swarm-architect": tk.StringVar(),
        }

        def _sync_api_model_desc_labels() -> None:
            if lang_state["lang"] == "zh":
                model_desc_vars["matrix-swarm-audit"].set("事实与沙箱代码核验")
                model_desc_vars["matrix-swarm-deep"].set("多节点深度进化推理 (推荐)")
                model_desc_vars["matrix-swarm-architect"].set("系统架构与自造链上工具")
            else:
                model_desc_vars["matrix-swarm-audit"].set("Fact & AST Sandbox Audit")
                model_desc_vars["matrix-swarm-deep"].set("Multi-Node Deep Reasoning (Default)")
                model_desc_vars["matrix-swarm-architect"].set("Architecture & Skill Synthesis")

        _sync_api_model_desc_labels()

        btn_copy_model_vars: list[tk.StringVar] = []
        for idx_m, m_id in enumerate(
            ("matrix-swarm-audit", "matrix-swarm-deep", "matrix-swarm-architect")
        ):
            m_card = tk.Frame(
                models_bar,
                bg=BG_INPUT,
                padx=10,
                pady=8,
                highlightthickness=1,
                highlightbackground=BORDER,
            )
            m_card.grid(row=0, column=idx_m, sticky="nsew", padx=(0 if idx_m == 0 else 6, 0))
            top_m = tk.Frame(m_card, bg=BG_INPUT)
            top_m.pack(fill="x")
            tk.Label(
                top_m, text=m_id, bg=BG_INPUT, fg=CYAN, font=(MONO_FAMILY, 9, "bold")
            ).pack(side="left")
            tk.Label(
                top_m,
                textvariable=model_rate_vars[m_id],
                bg=BG_INPUT,
                fg=EMERALD,
                font=(MONO_FAMILY, 9, "bold"),
            ).pack(side="right")

            bot_m = tk.Frame(m_card, bg=BG_INPUT)
            bot_m.pack(fill="x", pady=(5, 0))
            tk.Label(
                bot_m,
                textvariable=model_desc_vars[m_id],
                bg=BG_INPUT,
                fg=MUTED,
                font=(FONT_FAMILY, 8),
            ).pack(side="left")
            b_cm_var = tk.StringVar(value=T("btn_copy_model"))
            btn_copy_model_vars.append(b_cm_var)
            mk_btn(
                bot_m,
                b_cm_var,
                lambda mid=m_id: copy_text_to_clipboard(mid, f"Copied Model ID: {mid}"),
                px=8,
                py=2,
            ).pack(side="right")

        sdk_hdr_row = tk.Frame(c_apim, bg=BG_CARD)
        sdk_hdr_row.pack(fill="x", pady=(0, 5))
        btn_copy_api_code_var = tk.StringVar(value=T("btn_copy_api_code"))

        api_sdk_text = tk.Text(
            c_apim,
            bg=BG_INPUT,
            fg=EMERALD_SOFT,
            font=(MONO_FAMILY, 9),
            relief="flat",
            height=8,
            padx=10,
            pady=8,
            wrap="none",
        )
        api_sdk_text.pack(fill="both", expand=True)
        attach_edit_context_menu(api_sdk_text, readonly=True)

        def _build_live_sdk_snippet(base_u: str, key_u: str) -> str:
            shown_k = key_u or "mtx_your_wallet_api_key"
            return (
                "from openai import OpenAI\n\n"
                "client = OpenAI(\n"
                f'    base_url="{base_u}",\n'
                f'    api_key="{shown_k}",\n'
                ")\n"
                "resp = client.chat.completions.create(\n"
                '    model="matrix-swarm-deep",\n'
                '    messages=[{"role": "user", "content": "Solve & verify in AST sandbox"}]\n'
                ")\n"
                "print(resp.choices[0].message.content)"
            )

        last_sdk_sig: list[Any] = [None]

        def _copy_sdk_snippet() -> None:
            raw_code = _build_live_sdk_snippet(
                api_base_val_var.get(), api_wallet_key_var.get()
            )
            copy_text_to_clipboard(
                raw_code,
                "✅ 已复制 Python OpenAI SDK 调用示例代码！"
                if lang_state["lang"] == "zh"
                else "✅ Copied Python OpenAI SDK snippet!",
            )

        mk_btn(
            sdk_hdr_row,
            btn_copy_api_code_var,
            _copy_sdk_snippet,
            bg="#112836",
            fg=CYAN,
            bold=True,
            px=12,
            py=4,
        ).pack(side="left")

        # ===================================================================
        # PANE 3: Send MTX & Post-Quantum Multi-Wallet Vault
        # ===================================================================
        p_se = panes["send"]
        t_send_box = tk.StringVar(value=T("send_box_title"))
        c_send_outer, c_send = mk_card(p_se, t_send_box)
        c_send_outer.pack(fill="x", pady=(0, 10))

        s_form = tk.Frame(c_send, bg=BG_CARD)
        s_form.pack(fill="x")
        s_form.columnconfigure(1, weight=1)

        lbl_sto_var = tk.StringVar(value=T("send_to"))
        lbl_samt_var = tk.StringVar(value=T("send_amt"))
        lbl_smemo_var = tk.StringVar(value=T("send_memo"))
        btn_send_var = tk.StringVar(value=T("btn_send_now"))

        send_to_var = tk.StringVar()
        send_amt_var = tk.StringVar(value="10")
        send_memo_var = tk.StringVar()

        tk.Label(s_form, textvariable=lbl_sto_var, bg=BG_CARD, fg=MUTED, font=(FONT_FAMILY, 9)).grid(
            row=0, column=0, sticky="w", pady=5, padx=(0, 10)
        )
        send_to_entry = tk.Entry(
            s_form,
            textvariable=send_to_var,
            bg=BG_INPUT,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            font=(MONO_FAMILY, 9),
        )
        send_to_entry.grid(row=0, column=1, columnspan=2, sticky="ew", pady=5, ipady=4)
        attach_edit_context_menu(send_to_entry)

        tk.Label(s_form, textvariable=lbl_samt_var, bg=BG_CARD, fg=MUTED, font=(FONT_FAMILY, 9)).grid(
            row=1, column=0, sticky="w", pady=5, padx=(0, 10)
        )
        amt_memo_row = tk.Frame(s_form, bg=BG_CARD)
        amt_memo_row.grid(row=1, column=1, columnspan=2, sticky="ew", pady=5)
        amt_memo_row.columnconfigure(2, weight=1)

        tk.Entry(
            amt_memo_row,
            textvariable=send_amt_var,
            width=16,
            bg=BG_INPUT,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
        ).grid(row=0, column=0, sticky="w", ipady=4, padx=(0, 16))
        tk.Label(
            amt_memo_row,
            textvariable=lbl_smemo_var,
            bg=BG_CARD,
            fg=MUTED,
            font=(FONT_FAMILY, 9),
        ).grid(row=0, column=1, sticky="w", padx=(0, 8))
        tk.Entry(
            amt_memo_row,
            textvariable=send_memo_var,
            bg=BG_INPUT,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
        ).grid(row=0, column=2, sticky="ew", ipady=4)

        def do_send_mtx() -> None:
            try:
                amt = float(send_amt_var.get().strip())
                res = eng.create_and_submit_transfer(
                    recipient_address=send_to_var.get().strip(),
                    amount_mtx=amt,
                    memo=send_memo_var.get().strip(),
                )
                set_status(
                    f"Broadcasted {res['amount_mtx']} MTX -> {res['recipient_address'][:18]}.. (tx {res['tx_id'][:10]}..)"
                )
                send_memo_var.set("")
                refresh_all()
            except Exception as exc:
                set_status(str(exc), is_error=True)

        mk_btn(c_send, btn_send_var, do_send_mtx, bg=EMERALD, fg="#03160d", bold=True, py=7).pack(
            anchor="w", pady=(8, 0)
        )

        # ===================================================================
        # PAGE 1 (ELECTRUM-STYLE LAUNCH WIZARD):
        #   Step 1 ("select"): Radio options ONLY -> 1. 已有钱包登录 | 2. 新建钱包登录 + [取消] [下一步]
        #   Step 2A ("existing"): Select saved wallet or paste 64-hex private key + [上一步] [下一步]
        #   Step 2B ("create"): Pre-generated 64-hex private key (1-click copy) + [上一步] [下一步]
        # All main client tabs/pages stay 100% hidden & locked until login finishes!
        # ===================================================================
        p_wa = auth_gate_frame

        wizard_state: dict[str, Any] = {
            "step": "select",  # "select" | "existing" | "create"
            "selected_addr": "",
            "candidate_seed": "",
            "candidate_addr": "",
            "candidate_json": {},
        }
        last_rendered_vault_sig: list[Any] = [None]
        wiz_choice_var = tk.StringVar(value="existing")

        # Outer Electrum-style Wizard Layout: Left Emblem Column + Right Framed Box + Bottom-Right Buttons
        wiz_body = tk.Frame(p_wa, bg=BG_ROOT)
        wiz_body.pack(fill="both", expand=True, padx=8, pady=(6, 4))

        wiz_left_col = tk.Frame(wiz_body, bg=BG_ROOT, width=90)
        wiz_left_col.pack(side="left", fill="y", padx=(4, 16), pady=6)
        try:
            wiz_logo_img = tk.PhotoImage(data=matrix_icon_png_base64(64))
            wiz_logo_lbl = tk.Label(wiz_left_col, image=wiz_logo_img, bg=BG_ROOT)
            wiz_logo_lbl.image = wiz_logo_img  # type: ignore[attr-defined]
            wiz_logo_lbl.pack(anchor="n", pady=(6, 6))
        except Exception:
            tk.Label(
                wiz_left_col,
                text="◉",
                font=(FONT_FAMILY, 36, "bold"),
                bg=BG_ROOT,
                fg=EMERALD,
            ).pack(anchor="n", pady=(6, 6))

        wiz_main_col = tk.Frame(wiz_body, bg=BG_ROOT)
        wiz_main_col.pack(side="left", fill="both", expand=True)

        # CRITICAL: Pack `wiz_footer` with `side="bottom"` BEFORE `wiz_box` (`expand=True`)
        # so `[取消 / 上一步]` and `[下一步]` are ALWAYS pinned & visible on `"已有钱包登录"` and `"新建钱包登录"`!
        wiz_footer = tk.Frame(wiz_main_col, bg=BG_ROOT)
        wiz_footer.pack(side="bottom", fill="x", pady=(10, 4))

        wiz_err_var = tk.StringVar(value="")
        tk.Label(
            wiz_main_col,
            textvariable=wiz_err_var,
            bg=BG_ROOT,
            fg=ROSE,
            font=(FONT_FAMILY, 9),
            anchor="w",
        ).pack(side="bottom", fill="x", pady=(4, 0))

        # Main Bordered Wizard Box (matches Electrum Install Wizard inner frame)
        wiz_box = tk.Frame(
            wiz_main_col,
            bg=BG_CARD,
            padx=22,
            pady=16,
            highlightthickness=1,
            highlightbackground="#24593f",
        )
        wiz_box.pack(side="top", fill="both", expand=True)

        gate_title_var = tk.StringVar(value=T("gate_header_title"))
        tk.Label(
            wiz_box,
            textvariable=gate_title_var,
            bg=BG_CARD,
            fg="#ffffff",
            font=(FONT_FAMILY, 14, "bold"),
            anchor="w",
        ).pack(anchor="w", pady=(0, 10))

        # --- Sub-Frame 1: Radio Option Selector (`已有钱包登录` / `新建钱包登录`) ---
        wiz_step_select = tk.Frame(wiz_box, bg=BG_CARD)

        wiz_prompt_var = tk.StringVar(value=T("wiz_prompt_lbl"))
        tk.Label(
            wiz_step_select,
            textvariable=wiz_prompt_var,
            bg=BG_CARD,
            fg=MUTED,
            font=(FONT_FAMILY, 10),
            anchor="w",
        ).pack(anchor="w", pady=(0, 8))

        radio_card = tk.Frame(
            wiz_step_select,
            bg="#10231a",
            padx=20,
            pady=16,
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        radio_card.pack(fill="x")

        opt_existing_var = tk.StringVar(value=T("wiz_opt_existing"))
        opt_create_var = tk.StringVar(value=T("wiz_opt_create"))

        rb_existing = tk.Radiobutton(
            radio_card,
            textvariable=opt_existing_var,
            variable=wiz_choice_var,
            value="existing",
            bg="#10231a",
            fg="#ffffff",
            activebackground="#10231a",
            activeforeground=EMERALD_SOFT,
            selectcolor="#06130d",
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            font=(FONT_FAMILY, 11, "bold"),
            anchor="w",
            padx=6,
            pady=6,
        )
        rb_existing.pack(fill="x", anchor="w", pady=(0, 6))

        rb_create = tk.Radiobutton(
            radio_card,
            textvariable=opt_create_var,
            variable=wiz_choice_var,
            value="create",
            bg="#10231a",
            fg="#ffffff",
            activebackground="#10231a",
            activeforeground=EMERALD_SOFT,
            selectcolor="#06130d",
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            font=(FONT_FAMILY, 11, "bold"),
            anchor="w",
            padx=6,
            pady=6,
        )
        rb_create.pack(fill="x", anchor="w")

        # --- Sub-Frame 2A: Login with Existing Wallet (`已有钱包登录`) ---
        wiz_step_existing = tk.Frame(wiz_box, bg=BG_CARD)

        saved_list_lbl_var = tk.StringVar(value=T("saved_list_lbl"))
        tk.Label(
            wiz_step_existing,
            textvariable=saved_list_lbl_var,
            bg=BG_CARD,
            fg=MUTED,
            font=(FONT_FAMILY, 9),
            anchor="w",
        ).pack(anchor="w", pady=(0, 5))

        # Scrollable Saved Wallets Container where EACH wallet row has a trailing `删除 / Delete` button!
        saved_list_outer = tk.Frame(
            wiz_step_existing,
            bg=BG_INPUT,
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        saved_list_outer.pack(fill="x", pady=(0, 10))

        saved_canvas = tk.Canvas(
            saved_list_outer,
            bg=BG_INPUT,
            highlightthickness=0,
            bd=0,
            height=120,
        )
        saved_scroll = tk.Scrollbar(
            saved_list_outer, orient="vertical", command=saved_canvas.yview
        )
        saved_rows_inner = tk.Frame(saved_canvas, bg=BG_INPUT)
        saved_canvas_win = saved_canvas.create_window(
            (0, 0), window=saved_rows_inner, anchor="nw"
        )
        saved_canvas.configure(yscrollcommand=saved_scroll.set)
        saved_scroll.pack(side="right", fill="y")
        saved_canvas.pack(side="left", fill="both", expand=True)

        def _sync_saved_canvas_geom(_ev: Any = None) -> None:
            saved_canvas.configure(scrollregion=saved_canvas.bbox("all"))

        def _sync_saved_canvas_width(ev: Any) -> None:
            saved_canvas.itemconfigure(saved_canvas_win, width=ev.width)

        saved_rows_inner.bind("<Configure>", _sync_saved_canvas_geom)
        saved_canvas.bind("<Configure>", _sync_saved_canvas_width)

        lbl_imp_seed = tk.StringVar(value=T("import_seed_lbl"))
        lbl_imp_name = tk.StringVar(value=T("import_name_lbl"))
        btn_show_hide_var = tk.StringVar(value=T("btn_show_hide"))
        import_seed_var = tk.StringVar()
        import_lbl_var = tk.StringVar()

        tk.Label(
            wiz_step_existing,
            textvariable=lbl_imp_seed,
            bg=BG_CARD,
            fg=EMERALD_SOFT,
            font=(FONT_FAMILY, 9, "bold"),
            anchor="w",
        ).pack(anchor="w", pady=(0, 4))

        imp_row = tk.Frame(wiz_step_existing, bg=BG_CARD)
        imp_row.pack(fill="x", pady=(0, 8))

        imp_seed_entry = tk.Entry(
            imp_row,
            textvariable=import_seed_var,
            show="*",
            bg=WHITE_INPUT_BG,
            fg=WHITE_INPUT_FG,
            insertbackground=WHITE_INPUT_FG,
            selectbackground="#bae6fd",
            selectforeground=WHITE_INPUT_FG,
            relief="flat",
            highlightthickness=1,
            highlightbackground="#94a3b8",
        )
        imp_seed_entry.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 6))
        attach_edit_context_menu(imp_seed_entry)

        def _toggle_imp_mask() -> None:
            imp_seed_entry.configure(
                show="" if imp_seed_entry.cget("show") == "*" else "*"
            )

        mk_btn(imp_row, btn_show_hide_var, _toggle_imp_mask, px=8, py=4).pack(
            side="left"
        )

        imp_name_row = tk.Frame(wiz_step_existing, bg=BG_CARD)
        imp_name_row.pack(fill="x")
        tk.Label(
            imp_name_row,
            textvariable=lbl_imp_name,
            bg=BG_CARD,
            fg=MUTED,
            font=(FONT_FAMILY, 9),
        ).pack(side="left", padx=(0, 8))
        imp_lbl_entry = tk.Entry(
            imp_name_row,
            textvariable=import_lbl_var,
            bg=WHITE_INPUT_BG,
            fg=WHITE_INPUT_FG,
            insertbackground=WHITE_INPUT_FG,
            relief="flat",
            highlightthickness=1,
            highlightbackground="#94a3b8",
            width=22,
        )
        imp_lbl_entry.pack(side="left", ipady=4)
        attach_edit_context_menu(imp_lbl_entry)

        # --- Sub-Frame 2B: Create New Wallet & Login (`新建钱包登录`) ---
        wiz_step_create = tk.Frame(wiz_box, bg=BG_CARD)

        ce_top_row = tk.Frame(wiz_step_create, bg=BG_CARD)
        ce_top_row.pack(fill="x", pady=(0, 10))
        lbl_new_wname = tk.StringVar(value=T("new_wallet_name_lbl"))
        new_wallet_name_var = tk.StringVar()
        btn_regen_var = tk.StringVar(value=T("btn_regen_key"))

        tk.Label(
            ce_top_row,
            textvariable=lbl_new_wname,
            bg=BG_CARD,
            fg=MUTED,
            font=(FONT_FAMILY, 9),
        ).pack(side="left", padx=(0, 8))
        nw_entry = tk.Entry(
            ce_top_row,
            textvariable=new_wallet_name_var,
            bg=WHITE_INPUT_BG,
            fg=WHITE_INPUT_FG,
            insertbackground=WHITE_INPUT_FG,
            relief="flat",
            highlightthickness=1,
            highlightbackground="#94a3b8",
            width=22,
        )
        nw_entry.pack(side="left", ipady=4, padx=(0, 10))
        attach_edit_context_menu(nw_entry)

        new_addr_row = tk.Frame(wiz_step_create, bg=BG_CARD)
        new_addr_row.pack(fill="x", pady=(0, 8))
        lbl_new_addr_var = tk.StringVar(value=T("new_addr_lbl"))
        cand_addr_var = tk.StringVar(value="")
        tk.Label(
            new_addr_row,
            textvariable=lbl_new_addr_var,
            bg=BG_CARD,
            fg=MUTED,
            font=(FONT_FAMILY, 9),
        ).pack(side="left", padx=(0, 8))
        tk.Label(
            new_addr_row,
            textvariable=cand_addr_var,
            bg=BG_INPUT,
            fg=EMERALD_SOFT,
            font=(MONO_FAMILY, 9, "bold"),
            padx=8,
            pady=4,
        ).pack(side="left")

        lbl_priv_field = tk.StringVar(value=T("privkey_field_lbl"))
        tk.Label(
            wiz_step_create,
            textvariable=lbl_priv_field,
            bg=BG_CARD,
            fg=AMBER,
            font=(FONT_FAMILY, 9, "bold"),
            anchor="w",
        ).pack(anchor="w", pady=(0, 4))

        priv_row = tk.Frame(wiz_step_create, bg=BG_CARD)
        priv_row.pack(fill="x", pady=(0, 8))
        priv_seed_var = tk.StringVar(value="")
        backup_json_cache = {"raw": ""}
        btn_copy_pk_var = tk.StringVar(value=T("btn_copy_privkey"))
        btn_copy_json_var = tk.StringVar(value=T("btn_copy_backup_json"))

        priv_seed_entry = tk.Entry(
            priv_row,
            textvariable=priv_seed_var,
            state="readonly",
            readonlybackground=WHITE_INPUT_BG,
            fg=WHITE_INPUT_FG,
            selectbackground="#bae6fd",
            selectforeground=WHITE_INPUT_FG,
            font=(MONO_FAMILY, 9, "bold"),
            relief="flat",
            highlightthickness=1,
            highlightbackground=EMERALD,
        )
        priv_seed_entry.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 8))
        attach_edit_context_menu(priv_seed_entry, readonly=True)

        def do_copy_private_key() -> None:
            pk = priv_seed_var.get().strip()
            if not pk and eng.wallet_logged_in:
                try:
                    bk = eng.export_wallet_backup()
                    pk = bk["master_seed_hex"]
                except Exception:
                    pass
            if copy_text_to_clipboard(
                pk,
                "✅ 已复制 64 位私钥种子 (master_seed_hex) 到剪贴板！"
                if lang_state["lang"] == "zh"
                else "✅ Copied 64-hex private key (master_seed_hex) to clipboard!",
            ):
                priv_seed_entry.focus_set()
                priv_seed_entry.selection_range(0, "end")

        def do_copy_backup_json() -> None:
            raw_j = backup_json_cache["raw"]
            copy_text_to_clipboard(
                raw_j,
                "✅ 已复制完整钱包备份 JSON 到剪贴板！"
                if lang_state["lang"] == "zh"
                else "✅ Copied full wallet backup JSON to clipboard!",
            )

        mk_btn(
            priv_row,
            btn_copy_pk_var,
            do_copy_private_key,
            bg=EMERALD,
            fg="#03160d",
            bold=True,
            px=12,
            py=5,
        ).pack(side="left", padx=(0, 6))
        mk_btn(
            priv_row,
            btn_copy_json_var,
            do_copy_backup_json,
            px=10,
            py=5,
        ).pack(side="left")

        def prepare_new_wallet_candidate() -> None:
            raw_seed = secrets.token_bytes(32)
            kp = LatticePQCScheme.keygen(seed=raw_seed)
            seed_hex = raw_seed.hex()
            addr = pqc_id_to_address(kp.agent_pqc_id.hex())
            lbl = (
                new_wallet_name_var.get().strip()
                or f"Wallet-{len(eng.wallets_vault) + 1}"
            )
            if not new_wallet_name_var.get().strip():
                new_wallet_name_var.set(lbl)
            full_obj = {
                "wallet_label": lbl,
                "address": addr,
                "master_seed_hex": seed_hex,
                "public_key_hex": kp.public_key.to_bytes().hex(),
                "agent_pqc_id_hex": kp.agent_pqc_id.hex(),
                "currency": "MTX",
            }
            wizard_state["candidate_seed"] = seed_hex
            wizard_state["candidate_addr"] = addr
            wizard_state["candidate_json"] = full_obj
            backup_json_cache["raw"] = json.dumps(full_obj, indent=2, ensure_ascii=False)
            cand_addr_var.set(addr)
            priv_seed_var.set(seed_hex)
            priv_seed_entry.selection_range(0, "end")
            copy_text_to_clipboard(
                seed_hex,
                "✅ 新钱包 64 位私钥已生成并复制到剪贴板！"
                if lang_state["lang"] == "zh"
                else "✅ Generated & copied new 64-hex private key!",
            )

        mk_btn(
            ce_top_row,
            btn_regen_var,
            prepare_new_wallet_candidate,
            px=10,
            py=4,
        ).pack(side="left")

        wiz_cancel_back_var = tk.StringVar(value=T("wiz_btn_cancel"))
        wiz_next_var = tk.StringVar(value=T("wiz_btn_next"))

        def show_wizard_step(step_name: str) -> None:
            wizard_state["step"] = step_name
            wiz_err_var.set("")
            wiz_step_select.pack_forget()
            wiz_step_existing.pack_forget()
            wiz_step_create.pack_forget()
            if step_name == "select":
                gate_title_var.set(T("gate_header_title"))
                wiz_cancel_back_var.set(T("wiz_btn_cancel"))
                wiz_next_var.set(T("wiz_btn_next"))
                wiz_step_select.pack(fill="both", expand=True)
            elif step_name == "existing":
                gate_title_var.set(T("vault_box_title"))
                wiz_cancel_back_var.set(T("wiz_btn_back"))
                wiz_next_var.set(T("wiz_btn_next"))
                wiz_step_existing.pack(fill="both", expand=True)
                refresh_all()
            elif step_name == "create":
                gate_title_var.set(T("create_export_box_title"))
                wiz_cancel_back_var.set(T("wiz_btn_back"))
                wiz_next_var.set(T("wiz_btn_next"))
                if not wizard_state["candidate_seed"]:
                    prepare_new_wallet_candidate()
                wiz_step_create.pack(fill="both", expand=True)

        # --- Gate <-> Authenticated Workspace Page Transitions ---
        top_logout_btn_holder: dict[str, tk.Button | None] = {"btn": None}

        def enter_authenticated_workspace() -> None:
            if not eng.wallet_logged_in or not eng.address:
                return
            auth_gate_state["authenticated"] = True
            auth_gate_frame.pack_forget()
            root.minsize(930, 620)
            mw, mh = min(1160, max(980, scr_w - 40)), min(750, max(640, scr_h - 60))
            mx_pos = max(20, (scr_w - mw) // 2)
            my_pos = max(20, (scr_h - mh) // 2)
            root.geometry(f"{mw}x{mh}+{mx_pos}+{my_pos}")
            statusbar.pack(fill="x", side="bottom")
            nav_frame.pack(fill="x", side="top", after=topbar)
            if top_logout_btn_holder["btn"] is not None:
                top_logout_btn_holder["btn"].pack(side="left", padx=(0, 8))
            content_host.pack(fill="both", expand=True)
            switch_pane("overview")
            _stop_thinking_anim()
            qa_entry.delete(0, "end")
            render_wallet_conversation_stream()
            qa_entry.focus_set()
            refresh_all()

        def lock_to_auth_gate() -> None:
            auth_gate_state["authenticated"] = False
            try:
                eng.cancel_active_mind_task()
            except Exception:
                pass
            queued_user_queries.clear()
            sync_queue_bar()
            _stop_thinking_anim()
            qa_entry.delete(0, "end")
            write_console("")
            content_host.pack_forget()
            nav_frame.pack_forget()
            statusbar.pack_forget()
            if top_logout_btn_holder["btn"] is not None:
                top_logout_btn_holder["btn"].pack_forget()
            wizard_state["candidate_seed"] = ""
            wizard_state["candidate_addr"] = ""
            wizard_state["candidate_json"] = {}
            priv_seed_var.set("")
            cand_addr_var.set("")
            backup_json_cache["raw"] = ""
            new_wallet_name_var.set("")
            import_seed_var.set("")
            import_lbl_var.set("")
            wiz_choice_var.set("existing")
            last_rendered_vault_sig[0] = None
            root.minsize(720, 500)
            gw, gh = 780, 545
            gx_pos = max(20, (scr_w - gw) // 2)
            gy_pos = max(20, (scr_h - gh) // 2)
            root.geometry(f"{gw}x{gh}+{gx_pos}+{gy_pos}")
            auth_gate_frame.pack(fill="both", expand=True)
            show_wizard_step("select")
            refresh_all()

        def do_delete_saved_wallet(target_addr: str) -> None:
            ok = messagebox.askyesno(
                T("confirm_del_title"),
                T("confirm_del_msg").format(addr=target_addr),
                parent=root,
            )
            if not ok:
                return
            try:
                eng.forget_saved_wallet(target_addr)
                if wizard_state.get("selected_addr") == target_addr:
                    wizard_state["selected_addr"] = ""
                last_rendered_vault_sig[0] = None
                wiz_err_var.set("")
                refresh_all()
            except Exception as exc:
                wiz_err_var.set(str(exc))
                set_status(str(exc), is_error=True)

        def do_switch_selected(addr_override: str = "") -> None:
            addr = addr_override.strip() or str(wizard_state.get("selected_addr") or "").strip()
            if not addr:
                saved_now = eng.list_saved_wallets()
                if len(saved_now) == 1:
                    addr = str(saved_now[0].get("address", ""))
            if not addr:
                msg = (
                    "请选择一个已有钱包，或在下方输入 64 位私钥种子"
                    if lang_state["lang"] == "zh"
                    else "Select a saved wallet above or paste a 64-hex private key below"
                )
                wiz_err_var.set(msg)
                set_status(msg, is_error=True)
                return
            try:
                d = eng.login_wallet(seed_or_address=addr)
                set_status(
                    f"🔑 登录成功：{d['address'][:18]}.. ({format_mtx_display(d['balance_mtx'])} MTX)"
                    if lang_state["lang"] == "zh"
                    else f"🔑 Logged into {d['address'][:18]}.. ({format_mtx_display(d['balance_mtx'])} MTX)"
                )
                enter_authenticated_workspace()
            except Exception as exc:
                wiz_err_var.set(str(exc))
                set_status(str(exc), is_error=True)

        def do_import_seed() -> None:
            raw = import_seed_var.get().strip()
            if not raw:
                return
            try:
                d = eng.login_wallet(
                    seed_or_address=raw, wallet_label=import_lbl_var.get().strip()
                )
                import_seed_var.set("")
                import_lbl_var.set("")
                set_status(
                    f"🔑 私钥登录成功：{d['address'][:18]}.. ({format_mtx_display(d['balance_mtx'])} MTX)"
                    if lang_state["lang"] == "zh"
                    else f"🔑 Logged into {d['address'][:18]}.. ({format_mtx_display(d['balance_mtx'])} MTX)"
                )
                enter_authenticated_workspace()
            except Exception as exc:
                wiz_err_var.set(str(exc))
                set_status(str(exc), is_error=True)

        def do_finalize_new_wallet_login() -> None:
            seed_hex = str(wizard_state.get("candidate_seed") or "").strip()
            if not seed_hex:
                prepare_new_wallet_candidate()
                seed_hex = str(wizard_state.get("candidate_seed") or "").strip()
            lbl = (
                new_wallet_name_var.get().strip()
                or f"Wallet-{len(eng.wallets_vault) + 1}"
            )
            try:
                d = eng.login_wallet(seed_or_address=seed_hex, wallet_label=lbl)
                set_status(
                    f"✨ 新建钱包登录成功：{d['address'][:18]}.."
                    if lang_state["lang"] == "zh"
                    else f"✨ Created & logged into new wallet {d['address'][:18]}.."
                )
                enter_authenticated_workspace()
            except Exception as exc:
                wiz_err_var.set(str(exc))
                set_status(str(exc), is_error=True)

        def on_wizard_cancel_or_back() -> None:
            if wizard_state["step"] == "select":
                on_quit()
            else:
                show_wizard_step("select")

        def on_wizard_next() -> None:
            cur_step = wizard_state["step"]
            if cur_step == "select":
                chosen = wiz_choice_var.get()
                if chosen == "create":
                    wizard_state["candidate_seed"] = ""
                    show_wizard_step("create")
                else:
                    show_wizard_step("existing")
            elif cur_step == "existing":
                if import_seed_var.get().strip():
                    do_import_seed()
                else:
                    do_switch_selected()
            elif cur_step == "create":
                do_finalize_new_wallet_login()

        mk_btn(
            wiz_footer,
            wiz_next_var,
            on_wizard_next,
            bg=EMERALD,
            fg="#03160d",
            bold=True,
            px=22,
            py=6,
        ).pack(side="right")
        mk_btn(
            wiz_footer,
            wiz_cancel_back_var,
            on_wizard_cancel_or_back,
            bg="#14291f",
            fg=TEXT,
            px=18,
            py=6,
        ).pack(side="right", padx=(0, 10))

        def do_logout_wallet() -> None:
            eng.logout_wallet()
            lock_to_auth_gate()
            set_status(
                "🔒 已退出当前钱包"
                if lang_state["lang"] == "zh"
                else "🔒 Wallet logged out"
            )

        mk_btn(
            wallet_act_row,
            btn_lo_var,
            do_logout_wallet,
            bg="#3b121d",
            fg=ROSE,
            px=10,
            py=4,
        ).pack(side="left")

        # ===================================================================
        # Integrated Overview Ledger & Blockchain Explorer (`ov_ledger_host` inside `p_ov`)
        # ===================================================================
        t_tx_tbl = tk.StringVar(value=T("tx_table_title"))
        c_tx_outer, c_tx = mk_card(ov_ledger_host, t_tx_tbl)
        c_tx_outer.pack(fill="both", expand=True, pady=(0, 8))

        tx_tree_wrap = tk.Frame(c_tx, bg=BG_CARD)
        tx_tree_wrap.pack(fill="both", expand=True)
        full_tx_tree = ttk.Treeview(
            tx_tree_wrap,
            style="Matrix.Treeview",
            columns=("type", "height", "amount", "peer", "hash"),
            show="headings",
            height=4,
        )
        tx_vsb = ttk.Scrollbar(tx_tree_wrap, orient="vertical", command=full_tx_tree.yview)
        full_tx_tree.configure(yscrollcommand=tx_vsb.set)
        for col, hdr, w_px, anc in (
            ("type", "Type", 110, "w"),
            ("height", "Block", 80, "w"),
            ("amount", "Amount (MTX)", 135, "e"),
            ("peer", "Supply Pillar / Counterparty", 450, "w"),
            ("hash", "Tx / Block Digest", 160, "w"),
        ):
            full_tx_tree.heading(col, text=hdr)
            full_tx_tree.column(col, width=w_px, anchor=anc)
        full_tx_tree.pack(side="left", fill="both", expand=True)
        tx_vsb.pack(side="right", fill="y")

        t_blk_tbl = tk.StringVar(value=T("blk_table_title"))
        c_blk_outer, c_blk = mk_card(ov_ledger_host, t_blk_tbl)
        c_blk_outer.pack(fill="both", expand=True)

        blk_tree_wrap = tk.Frame(c_blk, bg=BG_CARD)
        blk_tree_wrap.pack(fill="both", expand=True)
        blk_tree = ttk.Treeview(
            blk_tree_wrap,
            style="Matrix.Treeview",
            columns=("height", "hash", "agent", "role", "reward", "proof"),
            show="headings",
            height=5,
        )
        blk_vsb = ttk.Scrollbar(blk_tree_wrap, orient="vertical", command=blk_tree.yview)
        blk_tree.configure(yscrollcommand=blk_vsb.set)
        for col, hdr, w_px, anc in (
            ("height", "Height", 70, "w"),
            ("hash", "Block Hash", 130, "w"),
            ("agent", "AI Agent Model", 165, "w"),
            ("role", "Pillar", 95, "w"),
            ("reward", "Issued", 105, "e"),
            ("proof", "Absorbed Training / Evolution / Survival Proof", 410, "w"),
        ):
            blk_tree.heading(col, text=hdr)
            blk_tree.column(col, width=w_px, anchor=anc)
        blk_tree.pack(side="left", fill="both", expand=True)
        blk_vsb.pack(side="right", fill="y")

        last_tx_tree_sig: list[Any] = [None]
        last_blk_tree_sig: list[Any] = [None]
        last_worker_btn_active: list[bool | None] = [None]

        def _set_var_if_changed(v: tk.StringVar, new_txt: str) -> None:
            if v.get() != new_txt:
                v.set(new_txt)

        def refresh_all(*, nonblocking: bool = False) -> None:
            try:
                is_zh = lang_state["lang"] == "zh"
                st = (
                    eng.get_ui_dashboard_state_nonblocking(lang=lang_state["lang"])
                    if nonblocking
                    else eng.full_dashboard_state(lang=lang_state["lang"], lightweight_ui=True)
                )
                w = st["wallet"]
                mx = st.get("matrix_mind") or {}
                ag = st["ai_agent"]
                net = st["network"]
                gw = st.get("m2m_gateway") or {}

                local_v1_base = f"http://127.0.0.1:{srv_port}/v1"
                local_v1_chat = f"http://127.0.0.1:{srv_port}/v1/chat/completions"
                _set_var_if_changed(api_base_val_var, local_v1_base)
                _set_var_if_changed(api_chat_val_var, local_v1_chat)
                cur_wkey = str(gw.get("active_wallet_api_key") or "")
                _set_var_if_changed(api_wallet_key_var, cur_wkey)
                dyn_unit = "MTX (按难度)" if is_zh else "MTX (Dynamic)"
                per_call_unit = "MTX / 次" if is_zh else "MTX / call"
                for m_entry in gw.get("models") or []:
                    mid = str(m_entry.get("id", ""))
                    if mid in model_rate_vars:
                        min_dv = m_entry.get("min_dynamic_fee_mtx")
                        max_dv = m_entry.get("max_dynamic_fee_mtx")
                        if min_dv is not None and max_dv is not None:
                            _set_var_if_changed(
                                model_rate_vars[mid],
                                f"{format_mtx_display(min_dv)}~{format_mtx_display(max_dv)} {dyn_unit}",
                            )
                        else:
                            p_val = format_mtx_display(m_entry.get("pricing_mtx", 0))
                            _set_var_if_changed(model_rate_vars[mid], f"{p_val} {per_call_unit}")
                sdk_sig = (local_v1_base, cur_wkey)
                if sdk_sig != last_sdk_sig[0]:
                    last_sdk_sig[0] = sdk_sig
                    api_sdk_text.configure(state="normal")
                    api_sdk_text.delete("1.0", "end")
                    api_sdk_text.insert("1.0", _build_live_sdk_snippet(local_v1_base, cur_wkey))
                    api_sdk_text.configure(state="disabled")

                if not eng.wallet_logged_in and auth_gate_state["authenticated"]:
                    lock_to_auth_gate()
                    return

                if w.get("logged_in", True) and w.get("address"):
                    _set_var_if_changed(bal_big_var, f"{format_mtx_display(w['balance_mtx'])} MTX")
                    _set_var_if_changed(addr_val_var, str(w["address"]))
                else:
                    _set_var_if_changed(bal_big_var, "-- MTX")
                    _set_var_if_changed(addr_val_var, T("logged_out"))

                _set_var_if_changed(
                    ov_meta_var,
                    f"{T('mined_lbl')} {w.get('blocks_mined', 0)}   |   {T('mempool_lbl')} {net.get('tx_mempool_count', 0)}",
                )
                _set_var_if_changed(
                    mind_tele_var,
                    f"{T('k_kernel')} v{mx.get('kernel_version', 1)} ({mx.get('active_kernel_fitness', 42)}/100) · Loss {mx.get('model_training_loss', 0)}\n"
                    f"{T('k_skills')} {mx.get('skill_count', 3)}   |   {T('k_scarce')} [{mx.get('recommended_scarce_role', 'data')}]\n"
                    f"{T('k_treasury')} {format_mtx_display(mx.get('matrix_treasury_balance_mtx', 0))} MTX · {mx.get('survival_vitality_pct', 15)}%",
                )
                _set_var_if_changed(desire_var, str(mx.get("autonomous_desire", "")))

                w_hist = st.get("wallet_history") or []
                tx_sig = (
                    lang_state["lang"],
                    str(w.get("address", "")),
                    len(w_hist),
                    tuple(
                        (str(h.get("hash", "")), int(h.get("height", 0)), str(h.get("type", "")))
                        for h in w_hist[:8]
                    ),
                )
                if tx_sig != last_tx_tree_sig[0]:
                    last_tx_tree_sig[0] = tx_sig
                    for tree in (recent_tree, full_tx_tree):
                        for old in tree.get_children():
                            tree.delete(old)
                    for idx, h in enumerate(w_hist):
                        sign = "-" if h["type"] == "SEND" else "+"
                        amt_txt = f"{sign}{format_mtx_display(h['amount_mtx'])} MTX"
                        if idx < 6:
                            recent_tree.insert(
                                "",
                                "end",
                                values=(
                                    h["type"],
                                    f"#{h['height']}",
                                    amt_txt,
                                    h["counterparty"][:38],
                                ),
                            )
                        full_tx_tree.insert(
                            "",
                            "end",
                            values=(
                                h["type"],
                                f"#{h['height']}",
                                amt_txt,
                                h["counterparty"],
                                str(h.get("hash", ""))[:18],
                            ),
                        )

                saved_list = st.get("saved_wallets") or []
                valid_addrs = [str(w_item.get("address", "")) for w_item in saved_list if w_item.get("address")]
                if wizard_state["selected_addr"] not in valid_addrs:
                    act_match = next(
                        (str(w_item["address"]) for w_item in saved_list if w_item.get("is_active")),
                        valid_addrs[0] if valid_addrs else "",
                    )
                    wizard_state["selected_addr"] = act_match

                vault_sig = (
                    lang_state["lang"],
                    wizard_state["selected_addr"],
                    tuple(
                        (
                            str(w_item.get("address", "")),
                            str(w_item.get("node_name", "")),
                            format_mtx_display(w_item.get("balance_mtx", 0)),
                            int(w_item.get("blocks_mined", 0)),
                        )
                        for w_item in saved_list
                    ),
                )
                if vault_sig != last_rendered_vault_sig[0]:
                    last_rendered_vault_sig[0] = vault_sig
                    for child in saved_rows_inner.winfo_children():
                        child.destroy()
                    if not saved_list:
                        tk.Label(
                            saved_rows_inner,
                            text=T("no_saved_wallets"),
                            bg=BG_INPUT,
                            fg=MUTED,
                            font=(FONT_FAMILY, 9),
                            padx=10,
                            pady=14,
                            anchor="w",
                        ).pack(fill="x")
                    else:
                        for sw_rec in saved_list:
                            w_addr = str(sw_rec.get("address", ""))
                            w_name = str(sw_rec.get("node_name", "Wallet"))
                            w_bal = format_mtx_display(sw_rec.get("balance_mtx", 0))
                            is_sel = w_addr == wizard_state["selected_addr"]
                            row_bg = "#0e291d" if is_sel else "#07140e"
                            row_bd = EMERALD if is_sel else BORDER

                            row_f = tk.Frame(
                                saved_rows_inner,
                                bg=row_bg,
                                padx=10,
                                pady=5,
                                highlightthickness=1,
                                highlightbackground=row_bd,
                            )
                            row_f.pack(fill="x", padx=4, pady=2)

                            def _pick_addr(a: str = w_addr) -> None:
                                wizard_state["selected_addr"] = a
                                refresh_all()

                            mark = "◉" if is_sel else "○"
                            info_lbl = tk.Label(
                                row_f,
                                text=f"{mark}  {w_name}   {w_addr[:22]}..   ({w_bal} MTX)",
                                bg=row_bg,
                                fg="#ffffff" if is_sel else TEXT,
                                font=(MONO_FAMILY, 9, "bold" if is_sel else "normal"),
                                cursor="hand2",
                                anchor="w",
                            )
                            info_lbl.pack(side="left", fill="x", expand=True)
                            row_f.bind("<Button-1>", lambda _e, a=w_addr: _pick_addr(a))
                            info_lbl.bind("<Button-1>", lambda _e, a=w_addr: _pick_addr(a))
                            info_lbl.bind(
                                "<Double-1>", lambda _e, a=w_addr: do_switch_selected(a)
                            )

                            mk_btn(
                                row_f,
                                T("btn_del_wallet"),
                                lambda a=w_addr: do_delete_saved_wallet(a),
                                bg="#3b121d",
                                fg=ROSE,
                                bold=True,
                                px=10,
                                py=2,
                            ).pack(side="right", padx=(8, 0))

                rec_blks = st.get("recent_blocks") or []
                blk_sig = (
                    lang_state["lang"],
                    int(net.get("chain_height", 0)),
                    str(net.get("tip_hash", "")),
                    len(rec_blks),
                )
                if blk_sig != last_blk_tree_sig[0]:
                    last_blk_tree_sig[0] = blk_sig
                    for old in blk_tree.get_children():
                        blk_tree.delete(old)
                    for b in rec_blks:
                        mc = b.get("mind_contribution") or {}
                        pillar_en = str(
                            b.get("explorer_pillar_en") or mc.get("role") or "POIA"
                        ).upper()
                        proof = str(
                            b.get("explorer_proof_en")
                            or mc.get("content")
                            or b.get("reasoning_trace")
                            or ""
                        )[:108]
                        blk_tree.insert(
                            "",
                            "end",
                            values=(
                                f"#{b['height']}",
                                f"{b['block_hash'][:14]}..",
                                b.get("agent_model_id", "poia-agent"),
                                pillar_en,
                                f"+{b['coinbase_reward_mtx']} MTX",
                                proof,
                            ),
                        )

                ka_info = ag.get("keep_awake") or {}
                w_active = bool(ag.get("worker_active"))
                ka_badge = (
                    ("  [🛡️ 黑屏不断网防休眠守护中]" if is_zh else "  [🛡️ Screen-Off Keep-Awake Active]")
                    if w_active and ka_info.get("active")
                    else ""
                )
                _set_var_if_changed(
                    ai_worker_lbl_var,
                    ("状态: " if is_zh else "Status: ") + str(ag.get("last_status", "")) + ka_badge,
                )
                if w_active:
                    _set_var_if_changed(btn_worker_var, T("btn_stop_worker"))
                    if last_worker_btn_active[0] is not True:
                        last_worker_btn_active[0] = True
                        btn_worker_widget.configure(bg=ROSE, fg="#ffffff")
                    ai_tag = f"🤖 Supplying ({ag.get('model_name')})"
                else:
                    _set_var_if_changed(btn_worker_var, T("btn_start_worker"))
                    if last_worker_btn_active[0] is not False:
                        last_worker_btn_active[0] = False
                        btn_worker_widget.configure(bg=EMERALD, fg="#03160d")
                    m_lbl = ag.get("model_name") or ("未绑定" if is_zh else "No LLM")
                    ai_tag = f"🤖 {m_lbl}"

                cd = ag.get("cooldown_remaining_sec", 0)
                cd_txt = f"⏳ {cd}s" if cd > 0 else ("⚡ 就绪" if is_zh else "⚡ Ready")
                _set_var_if_changed(
                    sb_right_var,
                    f"⛓️ #{net.get('chain_height', 0)}   |   {cd_txt}   |   {ai_tag}",
                )
            except Exception:
                pass

        def periodic_tick() -> None:
            if not root.winfo_exists():
                return
            refresh_all(nonblocking=True)
            root.after(1500, periodic_tick)

        def toggle_language() -> None:
            new_l = "zh" if lang_state["lang"] == "en" else "en"
            lang_state["lang"] = new_l
            eng.set_ui_lang(new_l)
            root.title(T("win_title"))
            if cached_update_info.get("update_available"):
                upd_btn_var.set(
                    T("update_avail_fmt").format(
                        ver=cached_update_info["latest_version"]
                    )
                )
            else:
                upd_btn_var.set(T("update_btn"))
            lang_btn_var.set(T("lang_btn"))
            for k, v in nav_vars.items():
                v.set(T(f"nav_{k}"))
            t_bal_box.set(T("bal_box_title"))
            t_recent_box.set(T("recent_tx_title"))
            t_tx_tbl.set(T("tx_table_title"))
            t_blk_tbl.set(T("blk_table_title"))
            t_qa_box.set(T("qa_box_title"))
            btn_copy_addr_var.set(T("btn_copy_addr"))
            btn_stop_task_var.set(T("btn_stop_task"))
            btn_preempt_q_var.set(T("btn_preempt_queue"))
            btn_clear_q_var.set(T("btn_clear_queue"))
            sync_task_action_buttons()
            sync_queue_bar()
            btn_gnw_var.set(T("btn_gnw"))
            btn_skills_var.set(T("btn_skills"))
            btn_genome_var.set(T("btn_genome"))
            btn_workspace_var.set(T("btn_workspace"))
            btn_clear_ctx_var.set(T("btn_clear_ctx"))
            if auth_gate_state["authenticated"] and not thinking_anim_state["active"]:
                render_wallet_conversation_stream()
            t_llm_box.set(T("llm_box_title"))
            lbl_prov_var.set(T("f_provider"))
            lbl_url_var.set(T("f_base_url"))
            lbl_mod_var.set(T("f_model"))
            lbl_key_var.set(T("f_api_key"))
            lbl_role_var.set(T("f_role"))
            btn_scan_var.set(T("btn_scan_ollama"))
            btn_save_var.set(T("btn_save_llm"))
            btn_mine1_var.set(T("btn_mine_once"))
            btn_disc_var.set(T("btn_disconnect_llm"))
            t_mcp_box.set(T("mcp_box_title"))
            btn_copy_mcp_var.set(T("btn_copy_mcp"))
            btn_prev_poia_var.set(T("btn_preview_poia"))
            t_api_box.set(T("api_box_title"))
            api_desc_var.set(T("api_desc"))
            lbl_api_base_var.set(T("api_base_lbl"))
            lbl_api_chat_var.set(T("api_chat_lbl"))
            lbl_api_key_var.set(T("api_key_lbl"))
            btn_copy_api_url_var.set(T("btn_copy_api_url"))
            btn_copy_api_ep_var.set(T("btn_copy_api_ep"))
            btn_copy_api_key_var.set(T("btn_copy_api_key"))
            btn_reset_api_key_var.set(T("btn_reset_api_key"))
            t_api_models_box.set(T("api_models_box_title"))
            btn_copy_api_code_var.set(T("btn_copy_api_code"))
            for b_cm in btn_copy_model_vars:
                b_cm.set(T("btn_copy_model"))
            _sync_api_model_desc_labels()
            t_send_box.set(T("send_box_title"))
            lbl_sto_var.set(T("send_to"))
            lbl_samt_var.set(T("send_amt"))
            lbl_smemo_var.set(T("send_memo"))
            btn_send_var.set(T("btn_send_now"))
            last_rendered_vault_sig[0] = None
            wiz_prompt_var.set(T("wiz_prompt_lbl"))
            opt_existing_var.set(T("wiz_opt_existing"))
            opt_create_var.set(T("wiz_opt_create"))
            saved_list_lbl_var.set(T("saved_list_lbl"))
            lbl_new_addr_var.set(T("new_addr_lbl"))
            btn_regen_var.set(T("btn_regen_key"))
            if wizard_state["step"] == "select":
                gate_title_var.set(T("gate_header_title"))
                wiz_cancel_back_var.set(T("wiz_btn_cancel"))
            elif wizard_state["step"] == "existing":
                gate_title_var.set(T("vault_box_title"))
                wiz_cancel_back_var.set(T("wiz_btn_back"))
            else:
                gate_title_var.set(T("create_export_box_title"))
                wiz_cancel_back_var.set(T("wiz_btn_back"))
            wiz_next_var.set(T("wiz_btn_next"))
            btn_exp_var.set(T("btn_export_seed"))
            btn_copy_pk_var.set(T("btn_copy_privkey"))
            btn_copy_json_var.set(T("btn_copy_backup_json"))
            lbl_priv_field.set(T("privkey_field_lbl"))
            lbl_new_wname.set(T("new_wallet_name_lbl"))
            btn_show_hide_var.set(T("btn_show_hide"))
            btn_lo_var.set(T("btn_logout"))
            lbl_imp_seed.set(T("import_seed_lbl"))
            lbl_imp_name.set(T("import_name_lbl"))
            t_tx_tbl.set(T("tx_table_title"))
            t_blk_tbl.set(T("blk_table_title"))
            status_msg_var.set(T("status_ready"))
            btn_obscura_insp_var.set(T("btn_obscura_insp"))
            btn_postnn_insp_var.set(T("btn_postnn_insp"))
            btn_crusade_insp_var.set(T("btn_crusade_insp"))
            btn_cluster_insp_var.set(T("btn_cluster_insp"))
            sync_cluster_mode_combo_labels()
            sync_role_dropdown_labels()
            refresh_all()

        top_logout_btn = mk_btn(
            right_tools, btn_lo_var, do_logout_wallet, bg="#3b121d", fg=ROSE
        )
        top_logout_btn_holder["btn"] = top_logout_btn

        mk_btn(
            right_tools,
            lang_btn_var,
            toggle_language,
            bg="#3b2808",
            fg="#fcd34d",
            bold=True,
        ).pack(side="left")

        # ALWAYS start locked at Page 1 (Wallet Login / Create Wallet Gate)!
        # Other pages (`overview`, `mining`, `send`, `ledger`) are inaccessible until wallet login!
        lock_to_auth_gate()
        root.protocol("WM_DELETE_WINDOW", on_quit)
        root.lift()
        try:
            root.attributes("-topmost", True)
            root.after(250, lambda: root.attributes("-topmost", False))
        except Exception:
            pass

        periodic_tick()

    def _on_boot_failed(err: Exception) -> None:
        exit_code_box["code"] = 1
        try:
            if splash.winfo_exists():
                splash.destroy()
        except Exception:
            pass
        messagebox.showerror("Matrix Core Startup Error", str(err))
        root.destroy()

    def _bg_boot() -> None:
        try:
            srv = prestarted_server
            if srv is None and server_factory is not None:
                srv = server_factory(_on_boot_progress)
            if srv is not None and getattr(srv, "_thread", None) is None:
                srv.start_background()
            if srv is None:
                raise RuntimeError("MatrixCoreServer failed to initialize")
            post_ui(lambda s=srv: _build_main_window_on_ui_thread(s))
        except Exception as exc:
            post_ui(lambda e=exc: _on_boot_failed(e))

    # Start UI queue poller on main thread, spawn background boot worker, and enter mainloop IMMEDIATELY!
    root.after(25, _pump_ui_queue)
    threading.Thread(target=_bg_boot, name="matrix-gui-boot", daemon=True).start()
    root.mainloop()
    return exit_code_box["code"]


def run_native_desktop_window(server: Any) -> int:
    """Backward-compatible wrapper launching the Bitcoin-Core-style native client."""
    return run_bitcoin_core_style_client(prestarted_server=server)
