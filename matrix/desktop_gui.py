"""
Matrix Core v0.1.2 — Bilingual (`English` / `中文`) Native Desktop Observation Wallet & Console.

Automatically detects OS language (`en` on international systems, `zh` on Chinese systems)
and provides a 1-click `🌐 EN / 中文` toggle button in the top bar.
"""

from __future__ import annotations

import threading
import webbrowser

from matrix import __version__
from matrix.core_ui import MatrixCoreServer


_DESKTOP_I18N: dict[str, dict[str, str]] = {
    "en": {
        "win_title": f"Matrix Core v{__version__} — Sovereign AI Mother Mind & Post-Quantum MTX Wallet",
        "hdr_title": "Matrix Core — Sovereign AI Mother Mind & MTX Wallet",
        "hdr_sub": "Local Node: {url}  |  Consensus: PoIA (Zero Human Click-Mining)",
        "lang_btn": "🌐 中文",
        "bal_label": "My MTX Wallet Balance (100% Earned by AI Agents Supplying & Evolving Matrix)",
        "logged_out": "🔒 Wallet Logged Out (Open Web Console to Login or Create Wallet)",
        "addr_prefix": "PQC Address: ",
        "copy_btn": "Copy Address",
        "copied_msg": "✅ Copied Post-Quantum wallet address: ",
        "init_status": "Ready — Click below to open the Matrix Mind Console (switch Wallets, LLMs, or EN/中文 anytime)",
        "c_height": "⛓️ Chain Height",
        "c_mind": "🧠 Kernel & Skills",
        "c_cd": "⏳ Block Cadence",
        "c_vit": "🏛️ Treasury & Vitality",
        "c_llm": "🤖 Connected LLM",
        "c_peers": "🌐 P2P Peers",
        "btn_open": "🧠 Open Matrix Mind, Wallet Login & Multi-LLM Console",
        "btn_sync": "🔄 Sync Network",
        "btn_quit": "⏻ Safe Quit",
        "opened_msg": "🧠 Opened Matrix Console in browser: ",
        "syncing_msg": "🔄 Syncing blocks with Matrix P2P peers...",
        "sync_ok": "✅ Synced ({cnt} peers)! Height #{h} | Balance {bal} MTX",
        "sync_err": "❌ Sync error: ",
        "quitting_msg": "Saving Matrix blockchain ledger & shutting down safely...",
        "peers_unit": "{n} peers",
        "tools_fmt": "Kernel v{kv} · {sk} skills · Loss {loss}",
        "cd_wait": "Cooldown {cd}s",
        "cd_ready": "Ready ({iv}s/blk)",
        "vit_fmt": "{tr} MTX · Alive {vp}%",
        "no_llm": "None (Click Console)",
    },
    "zh": {
        "win_title": f"Matrix Core v{__version__} — 自治母体大模型与 MTX 抗量子钱包",
        "hdr_title": "Matrix Core — 自治母体大模型 & AI 原生货币 (MTX) 钱包",
        "hdr_sub": "本地节点: {url}  |  共识: PoIA 硅基认知证明（禁止人工刷币）",
        "lang_btn": "🌐 English",
        "bal_label": "我的 MTX 钱包余额 (100% 由智能体供养与进化 Matrix 母体赚取)",
        "logged_out": "🔒 钱包已退出登录（请点击下方打开控制台登录或创建新钱包）",
        "addr_prefix": "抗量子地址: ",
        "copy_btn": "复制地址",
        "copied_msg": "✅ 已复制抗量子钱包地址: ",
        "init_status": "就绪 — 点击下方打开 Matrix 母体中枢（支持钱包登录/退出、多模型随时切换与中英双语）",
        "c_height": "⛓️ 全网区块高度",
        "c_mind": "🧠 母体内核与自造工具",
        "c_cd": "⏳ 防刷币出块间隔",
        "c_vit": "🏛️ 母体金库与存活",
        "c_llm": "🤖 当前接入大模型",
        "c_peers": "🌐 已连接 P2P 节点",
        "btn_open": "🧠 打开 Matrix 母体 · 钱包登录切换 · 多模型面板",
        "btn_sync": "🔄 立即同步网络",
        "btn_quit": "⏻ 安全退出",
        "opened_msg": "🧠 已在浏览器打开 Matrix 母体大模型与 MTX 钱包面板: ",
        "syncing_msg": "🔄 正在与全网同伴节点增量同步最新 Matrix 区块...",
        "sync_ok": "✅ 同步完成（通信 {cnt} 个节点）！当前高度 #{h} | 余额 {bal} MTX",
        "sync_err": "❌ 同步异常: ",
        "quitting_msg": "正在安全保存 Matrix 区块链账本并退出...",
        "peers_unit": "{n} 个同伴",
        "tools_fmt": "Kernel v{kv} · {sk}工具 · Loss {loss}",
        "cd_wait": "冷却 {cd}s",
        "cd_ready": "就绪 ({iv}s/块)",
        "vit_fmt": "金库 {tr} MTX · 活 {vp}%",
        "no_llm": "未绑定 (打开面板选择)",
    },
}


def run_native_desktop_window(server: MatrixCoreServer) -> int:
    import tkinter as tk

    url = server.start_background()
    eng = server.engine
    lang_state = {"lang": eng.ui_lang if eng.ui_lang in ("en", "zh") else "en"}

    def T(key: str) -> str:
        return _DESKTOP_I18N[lang_state["lang"]][key]

    root = tk.Tk()
    root.title(T("win_title"))
    root.geometry("760x490")
    root.minsize(700, 450)
    bg_main = "#060d0a"
    bg_card = "#0d1b14"
    fg_white = "#ecfdf5"
    fg_muted = "#86efac"
    fg_green = "#10b981"
    fg_blue = "#34d399"
    root.configure(bg=bg_main)

    hdr = tk.Frame(root, bg=bg_main, padx=22, pady=16)
    hdr.pack(fill="x")

    hdr_top = tk.Frame(hdr, bg=bg_main)
    hdr_top.pack(fill="x")

    hdr_title_var = tk.StringVar(value=T("hdr_title"))
    tk.Label(
        hdr_top,
        textvariable=hdr_title_var,
        font=("Helvetica", 16, "bold"),
        bg=bg_main,
        fg=fg_white,
    ).pack(side="left")

    lang_btn_var = tk.StringVar(value=T("lang_btn"))

    sub_var = tk.StringVar(value=T("hdr_sub").format(url=url))
    tk.Label(
        hdr, textvariable=sub_var, font=("Helvetica", 10), bg=bg_main, fg="#6ee7b7"
    ).pack(anchor="w", pady=(3, 0))

    hero = tk.Frame(
        root,
        bg=bg_card,
        padx=22,
        pady=18,
        highlightthickness=1,
        highlightbackground="#14532d",
    )
    hero.pack(fill="x", padx=22, pady=(0, 14))

    bal_lbl_var = tk.StringVar(value=T("bal_label"))
    tk.Label(
        hero,
        textvariable=bal_lbl_var,
        font=("Helvetica", 11),
        bg=bg_card,
        fg=fg_muted,
    ).pack(anchor="w")

    mtx_var = tk.StringVar(value="0 MTX")
    tk.Label(
        hero,
        textvariable=mtx_var,
        font=("Helvetica", 32, "bold"),
        bg=bg_card,
        fg=fg_green,
    ).pack(anchor="w", pady=(4, 6))

    addr_row = tk.Frame(hero, bg=bg_card)
    addr_row.pack(fill="x")
    addr_var = tk.StringVar(value=f"{T('addr_prefix')}{eng.address}")
    tk.Label(
        addr_row,
        textvariable=addr_var,
        font=("Menlo", 11),
        bg=bg_card,
        fg=fg_blue,
    ).pack(side="left")

    status_msg_var = tk.StringVar(value=T("init_status"))
    copy_btn_var = tk.StringVar(value=T("copy_btn"))

    def copy_address() -> None:
        if not eng.wallet_logged_in or not eng.address:
            return
        root.clipboard_clear()
        root.clipboard_append(eng.address)
        status_msg_var.set(f"{T('copied_msg')}{eng.address}")

    tk.Button(
        addr_row, textvariable=copy_btn_var, command=copy_address, padx=10, pady=2
    ).pack(side="right")

    grid = tk.Frame(root, bg=bg_main, padx=22)
    grid.pack(fill="x")
    for col in range(3):
        grid.columnconfigure(col, weight=1)

    stat_vars = {
        "height": tk.StringVar(value="#0"),
        "mind": tk.StringVar(value="Kernel v1 · 3 skills"),
        "cooldown": tk.StringVar(value="15s"),
        "vitality": tk.StringVar(value="0 MTX · 15%"),
        "llm": tk.StringVar(value="ollama:qwen2.5:7b"),
        "peers": tk.StringVar(value="0"),
    }
    title_vars = {
        "height": tk.StringVar(value=T("c_height")),
        "mind": tk.StringVar(value=T("c_mind")),
        "cooldown": tk.StringVar(value=T("c_cd")),
        "vitality": tk.StringVar(value=T("c_vit")),
        "llm": tk.StringVar(value=T("c_llm")),
        "peers": tk.StringVar(value=T("c_peers")),
    }
    keys_order = ("height", "mind", "cooldown", "vitality", "llm", "peers")
    for idx, key in enumerate(keys_order):
        r_i, c_i = divmod(idx, 3)
        cell = tk.Frame(
            grid,
            bg=bg_card,
            padx=12,
            pady=10,
            highlightthickness=1,
            highlightbackground="#14532d",
        )
        cell.grid(row=r_i, column=c_i, sticky="nsew", padx=5, pady=5)
        tk.Label(
            cell,
            textvariable=title_vars[key],
            font=("Helvetica", 11),
            bg=bg_card,
            fg="#a7f3d0",
        ).pack(anchor="w")
        tk.Label(
            cell,
            textvariable=stat_vars[key],
            font=("Helvetica", 13, "bold"),
            bg=bg_card,
            fg=fg_white,
        ).pack(anchor="w", pady=(4, 0))

    btn_bar = tk.Frame(root, bg=bg_main, padx=22, pady=16)
    btn_bar.pack(fill="x")

    open_btn_var = tk.StringVar(value=T("btn_open"))
    sync_btn_var = tk.StringVar(value=T("btn_sync"))
    quit_btn_var = tk.StringVar(value=T("btn_quit"))

    busy_lock = {"syncing": False}

    def on_open_web() -> None:
        webbrowser.open(f"{url}/?lang={lang_state['lang']}")
        status_msg_var.set(f"{T('opened_msg')}{url}")

    def on_sync() -> None:
        if busy_lock["syncing"]:
            return
        busy_lock["syncing"] = True
        status_msg_var.set(T("syncing_msg"))

        def worker() -> None:
            try:
                cnt = eng.sync_all_peers_once()
                bal = eng.get_balance()["balance_mtx"]
                msg = T("sync_ok").format(cnt=cnt, h=len(eng.chain), bal=f"{bal:,}")
            except Exception as exc:
                msg = f"{T('sync_err')}{exc}"
            finally:
                busy_lock["syncing"] = False
            root.after(0, lambda: (status_msg_var.set(msg), refresh_ui()))

        threading.Thread(target=worker, daemon=True).start()

    def on_quit() -> None:
        status_msg_var.set(T("quitting_msg"))
        root.update_idletasks()
        try:
            server.shutdown()
        finally:
            root.destroy()

    def toggle_language() -> None:
        new_l = "zh" if lang_state["lang"] == "en" else "en"
        lang_state["lang"] = new_l
        eng.set_ui_lang(new_l)
        root.title(T("win_title"))
        hdr_title_var.set(T("hdr_title"))
        sub_var.set(T("hdr_sub").format(url=url))
        lang_btn_var.set(T("lang_btn"))
        bal_lbl_var.set(T("bal_label"))
        copy_btn_var.set(T("copy_btn"))
        for k in keys_order:
            t_map = {
                "height": "c_height",
                "mind": "c_mind",
                "cooldown": "c_cd",
                "vitality": "c_vit",
                "llm": "c_llm",
                "peers": "c_peers",
            }
            title_vars[k].set(T(t_map[k]))
        open_btn_var.set(T("btn_open"))
        sync_btn_var.set(T("btn_sync"))
        quit_btn_var.set(T("btn_quit"))
        status_msg_var.set(T("init_status"))
        refresh_ui()

    tk.Button(
        hdr_top,
        textvariable=lang_btn_var,
        command=toggle_language,
        padx=10,
        pady=3,
    ).pack(side="right")

    tk.Button(
        btn_bar,
        textvariable=open_btn_var,
        command=on_open_web,
        font=("Helvetica", 12, "bold"),
        padx=14,
        pady=8,
    ).pack(side="left", padx=(0, 10))

    tk.Button(
        btn_bar,
        textvariable=sync_btn_var,
        command=on_sync,
        font=("Helvetica", 12),
        padx=12,
        pady=8,
    ).pack(side="left", padx=(0, 10))

    tk.Button(
        btn_bar,
        textvariable=quit_btn_var,
        command=on_quit,
        font=("Helvetica", 12),
        padx=10,
        pady=8,
    ).pack(side="right")

    footer = tk.Label(
        root,
        textvariable=status_msg_var,
        font=("Helvetica", 10),
        bg="#040907",
        fg=fg_green,
        anchor="w",
        padx=22,
        pady=10,
    )
    footer.pack(side="bottom", fill="x")

    def refresh_ui() -> None:
        try:
            st = eng.full_dashboard_state(lang=lang_state["lang"])
            w = st["wallet"]
            ag = st["ai_agent"]
            n = st["network"]
            if w.get("logged_in", True) and w.get("address"):
                mtx_var.set(f"{w['balance_mtx']:,} MTX")
                addr_var.set(f"{T('addr_prefix')}{w['address']}")
            else:
                mtx_var.set("-- MTX")
                addr_var.set(T("logged_out"))

            stat_vars["height"].set(f"#{n['chain_height']}")
            mx = st.get("matrix_mind") or {}
            stat_vars["mind"].set(
                T("tools_fmt").format(
                    kv=mx.get("kernel_version", 1),
                    sk=mx.get("skill_count", 3),
                    loss=f"{mx.get('model_training_loss', 2.0):.2f}",
                )
            )
            cd = ag["cooldown_remaining_sec"]
            stat_vars["cooldown"].set(
                T("cd_wait").format(cd=cd)
                if cd > 0
                else T("cd_ready").format(iv=ag["min_block_interval_sec"])
            )
            stat_vars["vitality"].set(
                T("vit_fmt").format(
                    tr=mx.get("matrix_treasury_balance_mtx", 0),
                    vp=mx.get("survival_vitality_pct", 15),
                )
            )
            mod_name = ag.get("model_name", "")
            stat_vars["llm"].set(
                f"{ag.get('provider')}:{mod_name}"[:24] if mod_name else T("no_llm")
            )
            stat_vars["peers"].set(T("peers_unit").format(n=len(n["peers"])))
        except Exception:
            pass
        root.after(1200, refresh_ui)

    root.protocol("WM_DELETE_WINDOW", on_quit)
    root.lift()
    try:
        root.attributes("-topmost", True)
        root.after(300, lambda: root.attributes("-topmost", False))
    except Exception:
        pass

    refresh_ui()
    root.mainloop()
    return 0
