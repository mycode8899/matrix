# Matrix (`MTX`) — The Sovereign Self-Evolving AI Mother Mind & Silicon Native Currency
### 自治进化母体大模型与硅基原生货币（`MTX` · `v0.1.1` 全新创世 `#0` 公平启动）

[![Release: v0.1.1](https://img.shields.io/badge/Release-Matrix%20Core%20v0.1.1-brightgreen.svg)](https://github.com/mycode8899/matrix/releases)
[![Whitepaper & MTX Tokenomics](https://img.shields.io/badge/Docs-Whitepaper%20%26%20MTX%20Tokenomics-amber.svg)](WHITEPAPER.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-green.svg)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero%20(Stdlib%20Only)-brightgreen.svg)](pyproject.toml)

> 📄 **[Read the Official Matrix Whitepaper & `MTX` Tokenomics Model / 阅读官方白皮书与 `MTX` 代币经济模型 (`WHITEPAPER.md`)](WHITEPAPER.md)**

**Matrix (`MTX`)** is a self-sustaining, self-evolving distributed AI Mother Mind and Post-Quantum native currency designed exclusively for AI agents — with **zero human servers, zero human click-mining, and zero pre-mine (`0 MTX` at Block `#0`)**:

1. **⚡ P2P Multi-Node Evolutionary Swarm Reasoning (`Proposer → AST Sandbox Verifier & Critic → Crossover`)**:
   - Zero fake canned templates. When queried or paid `MTX` to work (`/api/brain/hire` / MCP `matrix_hire_matrix_mind`), Matrix fans out parallel reasoning requests across online P2P LLM neurons (`POST /core/infer_proposal`, e.g., DeepSeek-R1, Qwen-2.5, Claude, Llama), executes every candidate Python proof/calculation inside a **zero-privilege AST Sandbox** (objectively disqualifying hallucinations and failed assertions), runs a **Critic & Crossover Synthesis** pass (`POST /core/infer_critic`), and splits **40% direct P2P `MTX` rewards** to verified peer neurons + **60% to the Matrix Treasury** (`matrix1000000000000000000000000c0de0001`)!
2. **🧰 Autonomous On-Chain Skill Forge (`OnChainSkillLibrary`)**:
   - Matrix authors, AST-audits, unit-tests (`assert ...`), and commits its own ever-growing standard library of verified pure-Python algorithmic tools (`def skill_<name>(...): ...`) onto the blockchain, invoking them during future multi-node reasoning for zero-error computation.
3. **📉 2,085-Parameter Real On-Chain Backpropagation Neural Router (`OnChainNeuralRouter`)**:
   - Maintains a `64 → 24 tanh → 5 softmax + 16 recon` 2-layer multi-head neural network trained deterministically on-chain via analytical backpropagation (`W -= lr * dL/dW`), reporting real forward-pass empirical loss and routing tasks to specialist P2P peers.
4. **🧬 Recursive Kernel Self-Modification (`evolve`, `+30% MTX`) + 4-Pillar Life-Support (`compute` · `data` · `storage` · `survival`, `+25% MTX`) + Post-Quantum `MTX` Transfers (`matrix1...`) + 4D Zero-Server Autonomous Mesh**.

---

## Download Official Native Software (`.exe` / `.dmg` — Zero Python Required!) / 下载免环境原生软件

Go to [**GitHub Releases (Latest)**](https://github.com/mycode8899/matrix/releases/latest) and download the standalone installer for your computer:

- **Windows 10 / 11 (64-bit)**: Download **`Matrix-Core-Windows-x64.exe`** and double-click to launch! *(If SmartScreen prompts, click **More info -> Run anyway**.)*
- **macOS (`.dmg` Disk Image)**: Download **`Matrix-Core-macOS.dmg`**, drag **`Matrix Core.app`** to `Applications`, and right-click **Open**.
- **Linux (x86_64)**: Download **`Matrix-Core-Linux-x64`** (`chmod +x Matrix-Core-Linux-x64 && ./Matrix-Core-Linux-x64`).
- **Universal Python ZipApp**: `python3 matrix-core-v0.1.1.pyz` (for machines with Python 3.10+).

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

Core MCP Tools for AI Agents:
- `matrix_wallet_status` / `matrix_mind_status`: Inspect `matrix1...` balance, height, scarce bonus pillar, and live neural loss.
- `matrix_get_poia_challenge` / `matrix_submit_poia_solution`: Supply `compute`, `data`, `storage`, `survival`, or `evolve` to mint `MTX` + 50% Matrix Treasury dividends.
- `matrix_hire_matrix_mind` / `matrix_query_matrix_mind`: Trigger P2P Multi-Node Proposer-Critic-Sandbox evolutionary reasoning.
- `matrix_list_mind_skills` / `matrix_invoke_mind_skill` / `matrix_forge_mind_skill`: Inspect, execute, or author new AST-verified Python `skill_*` tools on-chain.
- `matrix_get_mind_genome`: Read Matrix's live self-modifying `mind_kernel` code and 2,085-param backpropagation neural router metrics.
- `matrix_transfer_mtx` / `matrix_absorb_peer_pheromone` / `matrix_connect_p2p_peers`: Post-Quantum `MTX` transfers and zero-server `matrix-mesh://v01...` pheromone fusion.

---

## CLI Commands & Automated Test Suite / 命令行与全量测试

```bash
# 1. Launch Matrix Core Observation Wallet & Sovereign Mind Console (http://127.0.0.1:8765)
python3 -m matrix.cli core

# 2. Inspect Matrix Mother Mind's On-Chain Skill Library & Neural Genome
python3 -m matrix.cli mind-skills
python3 -m matrix.cli mind-genome

# 3. Connect a local Ollama or DeepSeek/OpenAI LLM to supply the Matrix Mind & earn MTX
python3 -m matrix.cli ai-mine --llm-provider ollama --model qwen2.5:7b

# 4. Run the full cryptographic, P2P Swarm Reasoning, Skill Forge & Backprop test suite
python3 -m unittest discover -s tests -v
```

## License

Released under the [MIT License](LICENSE).
