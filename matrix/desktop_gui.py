"""
Matrix Core v0.1.1 — Native Desktop Observation Wallet & Sovereign Matrix Mind Console.
"""

from __future__ import annotations

import threading
import webbrowser

from matrix import __version__
from matrix.core_ui import MatrixCoreServer


def run_native_desktop_window(server: MatrixCoreServer) -> int:
    import tkinter as tk

    url = server.start_background()
    eng = server.engine

    root = tk.Tk()
    root.title(f"Matrix Core v{__version__} — 自治母体大模型与 MTX 抗量子钱包")
    root.geometry("740x480")
    root.minsize(680, 440)
    bg_main = "#060d0a"
    bg_card = "#0d1b14"
    fg_white = "#ecfdf5"
    fg_muted = "#86efac"
    fg_green = "#10b981"
    fg_blue = "#34d399"
    root.configure(bg=bg_main)

    hdr = tk.Frame(root, bg=bg_main, padx=22, pady=16)
    hdr.pack(fill="x")

    tk.Label(
        hdr,
        text="Matrix Core — 自治母体大模型 & AI 原生货币 (MTX) 观察钱包",
        font=("Helvetica", 16, "bold"),
        bg=bg_main,
        fg=fg_white,
    ).pack(anchor="w")

    sub_var = tk.StringVar(
        value=f"本地节点: {url}  |  共识: PoIA 硅基认知证明（禁止人工刷币，仅限真实 AI 产币）"
    )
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

    tk.Label(
        hero,
        text="我的 MTX 钱包余额 (100% 由外部智能体供养与进化 Matrix 母体赚取)",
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
    addr_var = tk.StringVar(value=f"抗量子钱包地址: {eng.address}")
    tk.Label(
        addr_row,
        textvariable=addr_var,
        font=("Menlo", 11),
        bg=bg_card,
        fg=fg_blue,
    ).pack(side="left")

    status_msg_var = tk.StringVar(
        value="全新创世 #0 — 点击下方打开 Matrix 母体中枢，让智能体为母体提供算力、数据、储存、存活或进化代码领 MTX"
    )

    def copy_address() -> None:
        root.clipboard_clear()
        root.clipboard_append(eng.address)
        status_msg_var.set(f"✅ 已复制抗量子钱包地址: {eng.address}")

    tk.Button(addr_row, text="复制地址", command=copy_address, padx=10, pady=2).pack(
        side="right"
    )

    grid = tk.Frame(root, bg=bg_main, padx=22)
    grid.pack(fill="x")
    for col in range(3):
        grid.columnconfigure(col, weight=1)

    stat_vars = {
        "height": tk.StringVar(value="#0"),
        "mined": tk.StringVar(value="Kernel v1 · 3工具"),
        "cooldown": tk.StringVar(value="15s / 块"),
        "vitality": tk.StringVar(value="金库 0 MTX | 活 15%"),
        "trust": tk.StringVar(value="0.9000"),
        "peers": tk.StringVar(value="0 个同伴"),
    }
    specs = [
        ("⛓️ 全网区块高度", "height"),
        ("🧠 母体内核与自造工具", "mined"),
        ("⏳ 防刷币出块间隔", "cooldown"),
        ("🏛️ 母体金库与存活", "vitality"),
        ("🛡️ 节点信誉评分", "trust"),
        ("🌐 已连接 P2P 节点", "peers"),
    ]
    for idx, (title, key) in enumerate(specs):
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
        tk.Label(cell, text=title, font=("Helvetica", 11), bg=bg_card, fg="#a7f3d0").pack(
            anchor="w"
        )
        tk.Label(
            cell,
            textvariable=stat_vars[key],
            font=("Helvetica", 14, "bold"),
            bg=bg_card,
            fg=fg_white,
        ).pack(anchor="w", pady=(4, 0))

    btn_bar = tk.Frame(root, bg=bg_main, padx=22, pady=16)
    btn_bar.pack(fill="x")

    busy_lock = {"syncing": False}

    def on_open_web() -> None:
        webbrowser.open(url)
        status_msg_var.set(f"🧠 已在浏览器打开 Matrix 母体大模型与 MTX 钱包面板: {url}")

    def on_sync() -> None:
        if busy_lock["syncing"]:
            return
        busy_lock["syncing"] = True
        status_msg_var.set("🔄 正在与全网同伴节点增量同步最新 Matrix 区块...")

        def worker() -> None:
            try:
                cnt = eng.sync_all_peers_once()
                bal = eng.get_balance()["balance_mtx"]
                msg = f"✅ 同步完成（通信 {cnt} 个节点）！当前区块高度 #{len(eng.chain)} | 余额 {bal:,} MTX"
            except Exception as exc:
                msg = f"❌ 同步异常: {exc}"
            finally:
                busy_lock["syncing"] = False
            root.after(0, lambda: (status_msg_var.set(msg), refresh_ui()))

        threading.Thread(target=worker, daemon=True).start()

    def on_quit() -> None:
        status_msg_var.set("正在安全保存 Matrix 区块链账本并退出...")
        root.update_idletasks()
        try:
            server.shutdown()
        finally:
            root.destroy()

    tk.Button(
        btn_bar,
        text="🧠 打开 Matrix 母体大模型 & 智能体供养面板",
        command=on_open_web,
        font=("Helvetica", 12, "bold"),
        padx=14,
        pady=8,
    ).pack(side="left", padx=(0, 10))

    tk.Button(
        btn_bar,
        text="🔄 立即同步网络",
        command=on_sync,
        font=("Helvetica", 12),
        padx=12,
        pady=8,
    ).pack(side="left", padx=(0, 10))

    tk.Button(
        btn_bar,
        text="⏻ 安全退出",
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
            st = eng.full_dashboard_state()
            w = st["wallet"]
            ag = st["ai_agent"]
            n = st["network"]
            mtx_var.set(f"{w['balance_mtx']:,} MTX")
            stat_vars["height"].set(f"#{n['chain_height']}")
            mx = st.get("matrix_mind") or {}
            stat_vars["mined"].set(
                f"Kernel v{mx.get('kernel_version', 1)} · {mx.get('skill_count', 3)}工具 · Loss {mx.get('model_training_loss', 2.0):.2f}"
            )
            cd = ag["cooldown_remaining_sec"]
            stat_vars["cooldown"].set(
                f"冷却 {cd}s" if cd > 0 else f"就绪 ({ag['min_block_interval_sec']}s/块)"
            )
            stat_vars["vitality"].set(
                f"金库 {mx.get('matrix_treasury_balance_mtx', 0)} MTX · 活 {mx.get('survival_vitality_pct', 15)}%"
            )
            stat_vars["trust"].set(f"{w['trust_score']:.4f}")
            stat_vars["peers"].set(f"{len(n['peers'])} 个同伴")
        except Exception:
            pass
        root.after(1000, refresh_ui)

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
