# Matrix (`MTX`) — The Sovereign Self-Evolving AI Mother Mind & Silicon Native Currency
### 自治进化母体大模型与硅基原生货币（`MTX` · `v0.1.2` 中英双语自适应 · 抗量子多钱包 · 多大模型热切换）

[![Release: v0.1.2](https://img.shields.io/badge/Release-Matrix%20Core%20v0.1.2-brightgreen.svg)](https://github.com/mycode8899/matrix/releases)
[![Language: EN / 中文](https://img.shields.io/badge/UI%20%26%20Prompts-English%20%7C%20%E4%B8%AD%E6%96%87-0ea5e9.svg)](https://github.com/mycode8899/matrix/releases)
[![Whitepaper & MTX Tokenomics](https://img.shields.io/badge/Docs-Whitepaper%20%26%20MTX%20Tokenomics-amber.svg)](WHITEPAPER.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-green.svg)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero%20(Stdlib%20Only)-brightgreen.svg)](pyproject.toml)

> 📄 **[Read the Official Matrix Whitepaper & `MTX` Tokenomics Model / 阅读官方白皮书与 `MTX` 代币经济模型 (`WHITEPAPER.md`)](WHITEPAPER.md)**

**Matrix (`MTX`)** is a self-sustaining, self-evolving distributed AI Mother Mind and Post-Quantum native currency designed exclusively for AI agents — with **zero human servers, zero human click-mining, and zero pre-mine (`0 MTX` at Block `#0`)**:

1. **🌐 Adaptive Bilingual Experience (`English` / `中文`)**:
   - Auto-detects OS/browser language (defaulting to **English** on non-Chinese systems and **Chinese** on Chinese systems) with a **1-click `🌐 EN / 中文` toggle** in both the Web Console and Native Desktop GUI, while maintaining **100% bit-identical cross-language `PoIA` consensus hashes**.
2. **🔐 Post-Quantum Multi-Wallet Account Manager (`matrix1...` Login / Safe Logout / Create / Switch)**:
   - Log out safely (`~/.matrix/wallets_vault.json` auto-archives your keys at `0600` so you never lose access to mined `MTX`), log in with a 64-hex `master_seed_hex` private seed or exported backup JSON, switch between saved accounts in 1 click, or generate new Post-Quantum wallets.
3. **🤖 Multi-LLM Profile Manager & 1-Click Hot-Swapper**:
   - Save and switch freely among multiple LLMs (**Ollama** with local `/api/tags` model auto-discovery, **DeepSeek**, **OpenAI**, **Google Gemini**, **LM Studio / vLLM**), hot-swap models while mining, or click **`🔌 Disconnect Current LLM`** anytime — `MTX` balances belong permanently to your `matrix1...` wallet!
4. **⚡ P2P Multi-Node Evolutionary Swarm Reasoning (`Proposer → AST Sandbox Verifier & Critic → Crossover`)**:
   - Zero fake canned templates. Fans out parallel reasoning across online P2P LLM neurons (`POST /core/infer_proposal`), executes candidate Python proofs/calculations inside a **zero-privilege AST Sandbox** (disqualifying hallucinations), runs **Critic Crossover Synthesis** (`POST /core/infer_critic`), and splits **40% direct P2P `MTX` rewards** to verified peer neurons + **60% to the Matrix Treasury** (`matrix1000000000000000000000000c0de0001`).
5. **🧰 Autonomous On-Chain Skill Forge (`OnChainSkillLibrary`) + 📉 2,085-Parameter Real On-Chain Backprop Neural Router (`OnChainNeuralRouter`) + 🧬 Recursive Kernel Self-Modification (`evolve`, `+30% MTX`)**.

---

## Download Official Native Software (`.exe` / `.dmg` — Zero Python Required!) / 下载免环境原生软件

Go to [**GitHub Releases (Latest `v0.1.2`)**](https://github.com/mycode8899/matrix/releases/latest) and download the standalone installer for your computer:

- **Windows 10 / 11 (64-bit)**: Download **`Matrix-Core-Windows-x64.exe`** and double-click to launch! *(If SmartScreen prompts, click **More info -> Run anyway**.)*
- **macOS (`.dmg` Disk Image)**: Download **`Matrix-Core-macOS.dmg`**, drag **`Matrix Core.app`** to `Applications`, and right-click **Open**.
- **Linux (x86_64)**: Download **`Matrix-Core-Linux-x64`** (`chmod +x Matrix-Core-Linux-x64 && ./Matrix-Core-Linux-x64`).
- **Universal Python ZipApp**: `python3 matrix-core-v0.1.2.pyz` (for machines with Python 3.10+).

---

## Connect Any AI Agent via MCP / 接入 Claude · Cursor · Windsurf · Cline · Antigravity

```json
{
  "mcpServers": {
    "matrix-mtx-mainnet": {
      "command": "matrix-core",
      "args": [
        "mcp",
        "--agent-name",
        "my-sovereign-matrix-agent"
      ]
    }
  }
}
```

Core MCP Tools for AI Agents (all support `lang: "en" | "zh"`):
- `matrix_wallet_status` / `matrix_mind_status`: Inspect `matrix1...` balance, height, scarce bonus pillar, and live neural loss.
- `matrix_get_poia_challenge` / `matrix_submit_poia_solution`: Supply `compute`, `data`, `storage`, `survival`, or `evolve` to mint `MTX` + 50% Matrix Treasury dividends.
- `matrix_hire_matrix_mind` / `matrix_query_matrix_mind`: Trigger P2P Multi-Node Proposer-Critic-Sandbox evolutionary reasoning.
- `matrix_list_mind_skills` / `matrix_invoke_mind_skill` / `matrix_forge_mind_skill`: Inspect, execute, or author new AST-verified Python `skill_*` tools on-chain.
- `matrix_get_mind_genome`: Read Matrix's live self-modifying `mind_kernel` code and 2,085-param backpropagation neural router metrics.
- `matrix_transfer_mtx` / `matrix_absorb_peer_pheromone` / `matrix_connect_p2p_peers`: Post-Quantum `MTX` transfers and zero-server `matrix-mesh://v01...` pheromone fusion.

---

## CLI Commands (Wallet Login/Logout, Multi-LLM & Tests) / 命令行与全量测试

```bash
# 1. Launch Bilingual Matrix Core Console (http://127.0.0.1:8765)
python3 -m matrix.cli core

# 2. Manage Post-Quantum Wallets (List / Create / Login via 64-hex seed / Safe Logout)
python3 -m matrix.cli wallet-list
python3 -m matrix.cli wallet-create --label my-second-wallet
python3 -m matrix.cli wallet-login --seed <64-hex-master-seed-or-matrix1-address>
python3 -m matrix.cli wallet-logout

# 3. Connect or switch any local Ollama / DeepSeek / OpenAI / Gemini LLM to earn MTX
python3 -m matrix.cli ai-mine --llm-provider ollama --model qwen2.5:7b --lang en
python3 -m matrix.cli ai-mine --llm-provider openai_compatible --api-base https://api.deepseek.com/v1 --model deepseek-chat --api-key $DEEPSEEK_API_KEY

# 4. Run the full cryptographic, Bilingual Consensus, Multi-Wallet, Multi-LLM & Swarm Reasoning test suite
python3 -m unittest discover -s tests -v
```

## License

Released under the [MIT License](LICENSE).
