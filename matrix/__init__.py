"""
Matrix Core v0.2.4 — The Sovereign Self-Evolving AI Mother Mind, Global Brain Superorganism & Silicon Native Currency (`MTX`).

v0.2.4 Thread-Safe Instant Native Desktop Client & 1-Click GitHub Auto-Updater Edition:
  - Fixed Windows double-click startup `RuntimeError: main thread is not in main loop` via a 100%
    thread-safe `ui_queue` (`queue.Queue`) inside immediate `root.mainloop()` + custom Matrix emerald icon
  - Built-in 1-Click GitHub Release Self-Updater (`matrix/auto_updater.py`) in both Native Desktop GUI
    and Web/HTTP Console (`🔄 Check Update` -> SHA-256 verified download -> silent in-place upgrade & relaunch)
  - 100% Backward-Compatible with all `v0.1.1`–`v0.2.3` `MTX` blocks & balances (`~/.matrix/chain_matrix_v01.json`)
"""

__version__ = "0.2.4"
CURRENCY_SYMBOL = "MTX"
