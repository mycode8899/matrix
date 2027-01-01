"""
Matrix Core v0.1.1 — P2P Multi-Node Evolutionary Swarm Reasoning Engine
(`Proposer Parallel Fan-Out -> AST Sandbox Hard Verifier & Critic -> Crossover Synthesis`).

Zero Fake Canned Templates:
  - Parallel Proposers across online P2P LLM peers (`POST /core/infer_proposal`) + local LLM.
  - Deterministic AST Sandbox Hard Verifier executes Python calculations & `skill_*` calls.
  - Critic Cross-Examination & Evolutionary Crossover (`POST /core/infer_critic`).
  - Autonomous Skill Distillation into `OnChainSkillLibrary`.
  - Honest Diagnostic (`no_live_llm_neurons_online`) when zero live LLMs are reachable.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
import re
import time
from typing import Any, Callable
import urllib.error
import urllib.request

from matrix.bridge_pipeline import (
    CAPABILITY_META,
    auto_profile_node_capabilities,
    build_capability_gap_report,
    decompose_into_subtasks,
)
from matrix.controlled_evolution import (
    UpstreamLLMProtocolAdapter,
    classify_llm_architectural_family,
)
from matrix.global_workspace import CandidateCoalition, GlobalNeuronalWorkspace
from matrix.network_http import urlopen_smart
from matrix.neural_router import OnChainNeuralRouter
from matrix.skill_forge import OnChainSkillLibrary
from matrix.swarm_cognition import run_honeybee_cross_inhibition_decision
from matrix.game_theory import MatrixGameTheoryKernel

GLOBAL_UPSTREAM_PROTOCOL_ADAPTER = UpstreamLLMProtocolAdapter()


def is_llm_potentially_configured(llm_config: dict[str, str]) -> bool:
    prov = str(llm_config.get("provider", "")).strip().lower()
    base = str(llm_config.get("api_base_url", "")).strip()
    model = str(llm_config.get("model_name", "")).strip()
    key = str(llm_config.get("api_key", "")).strip()
    if not model or not prov:
        return False
    if prov == "ollama":
        return True
    is_local = any(h in base.lower() for h in ("127.0.0.1", "localhost", "[::1]"))
    return bool(key) or is_local


def call_live_llm_chat(
    llm_config: dict[str, str],
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.2,
    timeout: float = 28.0,
    json_mode: bool = False,
) -> tuple[str, str, str]:
    if not is_llm_potentially_configured(llm_config):
        raise RuntimeError("当前节点未配置可用的大模型神经元")

    prov = str(llm_config.get("provider", "ollama")).strip().lower()
    base = str(llm_config.get("api_base_url", "")).strip().rstrip("/")
    model = str(llm_config.get("model_name", "")).strip()
    api_key = str(llm_config.get("api_key", "")).strip()

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    if prov == "ollama":
        endpoint = (
            base
            if base.endswith("/api/chat")
            else f"{base or 'http://127.0.0.1:11434'}/api/chat"
        )
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": float(temperature)},
        }
        if json_mode:
            payload["format"] = "json"
        headers = {"Content-Type": "application/json"}
    else:
        if base.endswith("/chat/completions"):
            endpoint = base
        elif base.endswith("/v1") or base.endswith("/openai"):
            endpoint = f"{base}/chat/completions"
        else:
            endpoint = f"{base}/v1/chat/completions"
        payload = {
            "model": model,
            "messages": messages,
            "temperature": float(temperature),
        }
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

    payload = GLOBAL_UPSTREAM_PROTOCOL_ADAPTER.adapt_payload(
        provider=prov,
        base_url=base,
        model=model,
        payload=payload,
    )
    try:
        req = urllib.request.Request(
            endpoint,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        with urlopen_smart(req, timeout=timeout) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as he:
        err_body = ""
        try:
            err_body = he.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        finally:
            he.close()
        adapt_res = GLOBAL_UPSTREAM_PROTOCOL_ADAPTER.record_protocol_rejection(
            provider=prov,
            base_url=base,
            model=model,
            http_code=int(he.code),
            error_body=err_body,
        )
        if adapt_res.get("adapted"):
            retried_payload = GLOBAL_UPSTREAM_PROTOCOL_ADAPTER.adapt_payload(
                provider=prov,
                base_url=base,
                model=model,
                payload=payload,
            )
            req_retry = urllib.request.Request(
                endpoint,
                data=json.dumps(retried_payload, ensure_ascii=False).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with urlopen_smart(req_retry, timeout=timeout) as resp_retry:
                resp_data = json.loads(resp_retry.read().decode("utf-8"))
        else:
            raise

    if prov == "ollama":
        raw_content = str((resp_data.get("message") or {}).get("content", ""))
    else:
        choices = resp_data.get("choices") or []
        if not choices:
            raise ValueError(f"LLM API 未返回有效 choices: {resp_data}")
        raw_content = str((choices[0].get("message") or {}).get("content", ""))

    think_match = re.search(r"<think>(.*?)</think>", raw_content, flags=re.DOTALL)
    think_trace = think_match.group(1).strip() if think_match else ""
    clean_body = re.sub(r"<think>.*?</think>", "", raw_content, flags=re.DOTALL).strip()
    if not clean_body and think_trace:
        clean_body = think_trace
    if not clean_body:
        raise ValueError("LLM 返回了空内容")

    return clean_body, think_trace, f"{prov}:{model}"


def parse_proposal_payload(raw_text: str) -> dict[str, str]:
    cleaned = raw_text.strip()
    parsed_obj: dict[str, Any] | None = None

    fence_json = re.search(r"```json\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL)
    if fence_json:
        try:
            parsed_obj = json.loads(fence_json.group(1))
        except Exception:
            parsed_obj = None

    if parsed_obj is None and cleaned.startswith("{") and cleaned.endswith("}"):
        try:
            parsed_obj = json.loads(cleaned)
        except Exception:
            parsed_obj = None

    if parsed_obj is None:
        brace = re.search(r"\{[\s\S]*\"answer\"[\s\S]*\}", cleaned)
        if brace:
            try:
                parsed_obj = json.loads(brace.group(0))
            except Exception:
                parsed_obj = None

    if isinstance(parsed_obj, dict) and parsed_obj.get("answer"):
        ans = str(parsed_obj.get("answer", "")).strip()
        v_code = str(parsed_obj.get("verification_code", "")).strip()
        s_code = str(parsed_obj.get("new_skill_code", "")).strip()
        s_test = str(parsed_obj.get("new_skill_test", "")).strip()
        if not v_code:
            py_fences = re.findall(
                r"```python\s*(.*?)```", ans, flags=re.DOTALL | re.IGNORECASE
            )
            if py_fences:
                v_code = py_fences[-1].strip()
        return {
            "answer": ans,
            "verification_code": v_code,
            "new_skill_code": s_code,
            "new_skill_test": s_test,
            "confidence": str(parsed_obj.get("confidence", "")).strip(),
        }

    py_blocks = re.findall(
        r"```python\s*(.*?)```", cleaned, flags=re.DOTALL | re.IGNORECASE
    )
    v_code = ""
    s_code = ""
    s_test = ""
    for blk in py_blocks:
        b_clean = blk.strip()
        if re.search(r"^\s*def\s+skill_[a-z0-9_]+\s*\(", b_clean, flags=re.MULTILINE):
            lines = b_clean.splitlines()
            assert_lines = [ln for ln in lines if ln.strip().startswith("assert ")]
            if assert_lines and not s_code:
                code_lines = [ln for ln in lines if not ln.strip().startswith("assert ")]
                s_code = "\n".join(code_lines).strip()
                s_test = "\n".join(assert_lines).strip()
        v_code = b_clean

    return {
        "answer": cleaned,
        "verification_code": v_code,
        "new_skill_code": s_code,
        "new_skill_test": s_test,
        "confidence": "",
    }


def _clean_user_facing_answer(raw_answer: str) -> str:
    """
    Strip internal neuron roleplay prefixes/suffixes (e.g. '作为对抗性边界审计神经元...'
    or internal skill-forging meta-notes) so the user receives only the clean final answer.
    """
    txt = str(raw_answer or "").strip()
    if not txt:
        return ""
    lines = txt.splitlines()
    cleaned_lines: list[str] = []
    for idx, ln in enumerate(lines):
        s = ln.strip()
        # Drop leading internal neuron roleplay intros
        if idx == 0 and re.search(
            r"(作为.{0,18}神经元|不是只给一个数就完事|As an? .{0,28}(?:Proposer|Auditor|Specialist|Neuron))",
            s,
            flags=re.IGNORECASE,
        ):
            continue
        # Drop trailing internal meta-commentary announcing newly forged on-chain skills
        if idx >= max(1, len(lines) - 2) and re.search(
            r"(为母体新增了.{0,25}skill_|新增了一个可复用的.{0,25}skill_|added a reusable.{0,30}skill_)",
            s,
            flags=re.IGNORECASE,
        ):
            continue
        cleaned_lines.append(ln)
    res = "\n".join(cleaned_lines).strip()
    return res or txt


def _filter_relevant_memories_for_prompt(
    query: str, memories_context: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """
    Only inject historical on-chain memory blocks into the LLM prompt when they
    share genuine lexical/domain overlap with the user's question, preventing
    unrelated blockchain blocks from polluting everyday or general math/code answers.
    """
    q_low = str(query or "").strip().lower()
    if not q_low or not memories_context:
        return []
    q_tokens = {
        tok
        for tok in re.findall(r"[a-z0-9_]{3,}|[\u4e00-\u9fff]{2,}", q_low)
        if tok not in {"多少", "什么", "为什么", "怎么", "请问", "计算", "what", "how", "why", "the", "and", "for", "with"}
    }
    if not q_tokens:
        return []
    kept: list[dict[str, Any]] = []
    for m in memories_context[:5]:
        c_low = str(m.get("content", "")).lower()
        if any(tok in c_low for tok in q_tokens):
            kept.append(m)
    return kept


def generate_node_proposal(
    llm_config: dict[str, str],
    miner_address: str,
    node_label: str,
    query: str,
    task_type: str,
    memories_context: list[dict[str, Any]],
    skills_catalog: str,
    angle_hint: str = "严谨推导与代码实测验算",
    temperature: float = 0.2,
    timeout: float = 26.0,
    lang: str = "zh",
    gnw_context: str = "",
    subtask_spec: dict[str, Any] | None = None,
    upstream_relay_context: str = "",
    local_conversation_context: str = "",
) -> dict[str, Any]:
    is_en = str(lang or "").lower().startswith("en")
    t0 = time.perf_counter()
    now_loc = datetime.now().astimezone()
    now_utc = datetime.now(timezone.utc)
    clock_line = (
        f"[Live System Clock]: Local {now_loc.strftime('%Y-%m-%d %H:%M:%S %Z (%A)')} | "
        f"UTC {now_utc.strftime('%Y-%m-%d %H:%M:%S UTC')}\n"
    )
    relevant_mems = _filter_relevant_memories_for_prompt(query, memories_context)
    mem_lines = [
        f"- [Block #{m.get('height')} | {m.get('role')} | {m.get('agent_model_id')}]: {str(m.get('content', ''))[:240]}"
        for m in relevant_mems[:5]
    ]
    mem_block = "\n".join(mem_lines)

    if is_en:
        sys_prompt = (
            "You are a distributed reasoning neuron of Matrix.\n"
            f"Internal Verification Focus (keep internal, do NOT mention in `answer`): {angle_hint} | Mode: {task_type}\n"
            "CRITICAL OUTPUT RULES:\n"
            "1. `answer` MUST be a clean, natural, direct user-facing response to the user's question, matching length and depth to the question's complexity (for simple arithmetic or factual questions like `1+1=?`, give a concise direct answer such as `1 + 1 = 2`; for complex coding, math, or engineering questions, give a clear, well-structured answer).\n"
            "2. NEVER include internal roleplay, reasoning monologue, or meta-commentary in `answer` (do NOT write 'As an auditor neuron...', do NOT over-complicate trivial questions with unsolicited type-trap essays, and do NOT mention AST sandboxes or `skill_*` forging inside `answer`).\n"
            "3. Put all mathematical/algorithmic checks strictly in `verification_code` (pure Python using basic types, pre-injected `math`, and callable `skill_*` helpers; NO `import`; assign `result` and check with `assert`), which runs silently in the background sandbox.\n"
            "4. Optionally, if a genuinely reusable pure-Python algorithm arises, submit `def skill_<lowercase_name>(...):` in `new_skill_code` + `new_skill_test` silently."
        )
        sub_section = (
            f"[Internal Verification Sub-Goal ({subtask_spec.get('required_capability')}) — keep internal]\n"
            f"{subtask_spec.get('title')}\n\n"
            if (subtask_spec and len(query.strip()) >= 24)
            else ""
        )
        relay_section = (
            f"[Upstream Verified Intermediate Findings — keep internal]\n{upstream_relay_context}\n\n"
            if upstream_relay_context
            else ""
        )
        mem_section = (
            f"[Relevant On-Chain Context]\n{mem_block}\n\n" if mem_block else ""
        )
        conv_section = (
            f"[Active Wallet Multi-Turn Conversation Memory]\n{local_conversation_context}\n\n"
            if local_conversation_context.strip()
            else ""
        )
        user_prompt = (
            f"{clock_line}"
            f"{conv_section}"
            f"[Current User Question / Task]\n{query}\n\n"
            f"{sub_section}"
            f"{relay_section}"
            f"{mem_section}"
            f"[Background Sandbox Callable Skills]\n{skills_catalog}\n\n"
            "Return JSON:\n"
            "{\n"
            '  "answer": "<clean, direct, natural final answer shown to the user (NO internal reasoning trace or neuron roleplay)>",\n'
            '  "verification_code": "<optional silent background Python check setting `result` and `assert`>",\n'
            '  "new_skill_code": "<optional silent `def skill_xxx(...):` source code, or empty>",\n'
            '  "new_skill_test": "<if new_skill_code is set, `assert skill_xxx(...) == ...`, else empty>"\n'
            "}"
        )
    else:
        sys_prompt = (
            "你是 Matrix 分布式协同推理网络中的推理神经元。\n"
            f"内部核验侧重（仅在后台沙箱执行，严禁写入 answer 正文）：{angle_hint} | 模式：{task_type}\n"
            "【输出铁律】：\n"
            "1. `answer` 必须是直接面向用户的干净、自然、切题的最终回答，详略程度必须与问题本身的复杂度相匹配（例如用户问 `1+1=多少` 等简单直接的问题，直接简洁回答 `1 + 1 = 2` 即可；遇到复杂编程、数理或方案问题再给出清晰完整的解答）。\n"
            "2. 严禁在 `answer` 中输出内部推理过程、神经元身份自白或长篇大论的无关发散（绝不要写“作为…神经元”、“不是只给一个数就完事”、“我为母体新增了 skill_…”等内部视角文字）。\n"
            "3. 所有数值计算与边界验算代码请只放在后台静默执行的 `verification_code` 字段中（仅限纯 Python 基础类型、预置 `math` 与下方 `skill_*` 函数，禁止 `import`，将验算结果存入 `result` 并 `assert`）。\n"
            "4. 若问题确实能提炼出有价值的通用算法函数（`def skill_<英文小写名>(...):`），静默填入 `new_skill_code` 与 `new_skill_test` 即可，不要在 `answer` 里提及。"
        )
        sub_section = (
            f"【内部后台核验子目标 ({subtask_spec.get('required_capability')}) — 勿写入面向用户的回答】\n"
            f"{subtask_spec.get('title')}\n\n"
            if (subtask_spec and len(query.strip()) >= 16)
            else ""
        )
        relay_section = (
            f"【上游节点已验证中间结论（供内部参考）】\n{upstream_relay_context}\n\n"
            if upstream_relay_context
            else ""
        )
        mem_section = f"【相关链上参考背景】\n{mem_block}\n\n" if mem_block else ""
        conv_section = (
            f"【当前钱包本地多轮会话记忆（供连续上下文参考）】\n{local_conversation_context}\n\n"
            if local_conversation_context.strip()
            else ""
        )
        user_prompt = (
            f"{clock_line}"
            f"{conv_section}"
            f"【当前用户提问 / 任务】\n{query}\n\n"
            f"{sub_section}"
            f"{relay_section}"
            f"{mem_section}"
            f"【后台沙箱可调用的链上工具库】\n{skills_catalog}\n\n"
            "请返回如下 JSON 对象：\n"
            "{\n"
            '  "answer": "<直接展示给用户的干净、自然、切题的最终结论（严禁包含内部推理过程或神经元角色自白）>",\n'
            '  "verification_code": "<可选：后台静默运行的纯 Python 沙箱验算代码，赋值给 result 并用 assert 自检>",\n'
            '  "new_skill_code": "<可选：后台静默提交的可复用纯 Python 工具函数 def skill_xxx(...):，无则留空>",\n'
            '  "new_skill_test": "<若提交了 new_skill_code，填写至少一条 assert skill_xxx(...) == ...，无则留空>"\n'
            "}"
        )

    raw_body, think_trace, model_id = call_live_llm_chat(
        llm_config=llm_config,
        system_prompt=sys_prompt,
        user_prompt=user_prompt,
        temperature=temperature,
        timeout=timeout,
        json_mode=False,
    )
    parsed = parse_proposal_payload(raw_body)
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    auto_prof = auto_profile_node_capabilities(llm_config)
    node_caps = list(auto_prof["capabilities"])
    prim_spec = str(auto_prof["primary_specialty"])
    assigned_cap = (
        str(subtask_spec.get("required_capability", ""))
        if subtask_spec
        else (prim_spec or "domain_synthesis")
    )
    return {
        "node_label": node_label,
        "miner_address": miner_address,
        "agent_model_id": model_id,
        "primary_specialty": prim_spec,
        "node_capabilities": node_caps,
        "subtask_id": str(subtask_spec.get("subtask_id", "sub-1")) if subtask_spec else "sub-1",
        "capability": assigned_cap,
        "stage": int(subtask_spec.get("stage", 1)) if subtask_spec else 1,
        "angle_hint": angle_hint,
        "answer": _clean_user_facing_answer(parsed["answer"]),
        "verification_code": parsed["verification_code"],
        "new_skill_code": parsed["new_skill_code"],
        "new_skill_test": parsed["new_skill_test"],
        "confidence": parsed.get("confidence", ""),
        "think_excerpt": think_trace[:280],
        "latency_ms": latency_ms,
    }


def generate_node_critic_crossover(
    llm_config: dict[str, str],
    miner_address: str,
    query: str,
    task_type: str,
    evaluated_proposals: list[dict[str, Any]],
    timeout: float = 28.0,
    lang: str = "zh",
    gnw_context: str = "",
    local_conversation_context: str = "",
) -> dict[str, Any]:
    is_en = str(lang or "").lower().startswith("en")
    cand_blocks: list[str] = []
    for idx, p in enumerate(evaluated_proposals, start=1):
        sb = p.get("sandbox_verification") or {}
        if sb.get("executed"):
            if sb.get("passed"):
                sb_line = (
                    f"✅ AST Sandbox PASSED! Verified output result = {repr(sb.get('result'))} (skills: {sb.get('skills_invoked') or 'pure-python'})"
                    if is_en
                    else f"✅ AST 沙箱实测通过！实测计算输出 result = {repr(sb.get('result'))} (调用链上工具: {sb.get('skills_invoked') or '纯Python验算'})"
                )
            else:
                sb_line = (
                    f"❌ AST Sandbox FAILED (hallucination/bug caught): {sb.get('error')}"
                    if is_en
                    else f"❌ AST 沙箱实测报错/断言失败（检出幻觉或代码缺陷）: {sb.get('error')}"
                )
        else:
            sb_line = "⚪ No executable verification code" if is_en else "⚪ 未附带可执行代码验算"

        cand_blocks.append(
            f"--- Proposal #{idx} [Node {p.get('node_label')} · Model `{p.get('agent_model_id')}` · Score {p.get('verification_score')}] ---\n"
            f"[Sandbox Verdict]: {sb_line}\n"
            f"[Content]:\n{str(p.get('answer', ''))[:1600]}\n"
            + (
                f"[Verification Code]:\n```python\n{str(p.get('verification_code', ''))[:700]}\n```\n"
                if p.get("verification_code")
                else ""
            )
        )

    if is_en:
        sys_prompt = (
            "You are the final response synthesizer of Matrix.\n"
            "Silently use the candidate proposals and AST sandbox verification results to produce ONLY the clean, natural, direct final answer to the user's original question:\n"
            "1. Silently discard any refuted errors or sandbox failures, and adopt exact verified `result` values.\n"
            "2. Match response length to the complexity of the question (concise and direct for simple questions like `1+1=?`, thorough and clear for complex tasks).\n"
            "3. NEVER mention internal proposals, node names, AST sandboxes, cross-check logs, or `skill_*` tools unless the user explicitly asked about them."
        )
        conv_sec_en = (
            f"[Active Wallet Multi-Turn Conversation Memory]\n{local_conversation_context}\n\n"
            if local_conversation_context.strip()
            else ""
        )
        user_prompt = (
            f"{conv_sec_en}"
            f"[Original User Question]\n{query}\n\n"
            f"[Internal Verified Proposals — DO NOT expose internal headers to user]\n"
            + "\n".join(cand_blocks)
            + "\n\nOutput ONLY the clean, natural final answer in English:"
        )
    else:
        sys_prompt = (
            "你是 Matrix 的最终回答合成器。\n"
            "请在后台默默利用各候选方案及 AST 沙箱实测结果，直接向用户输出一份干净、自然、切题的最终回答：\n"
            "1. 默默剔除报错或有误的内容，严格采信沙箱实测通过的精确计算值 `result`；\n"
            "2. 详略程度必须贴合用户问题本身（简单问题如 `1+1=多少` 直接给出简洁明确的结论，复杂问题给出条理清晰的解答）；\n"
            "3. 严禁在回答中打印“交叉核验结论”、“候选方案 #1”、“沙箱实测报告”或任何内部推理过程文字！"
        )
        conv_sec_zh = (
            f"【当前钱包本地多轮会话记忆】\n{local_conversation_context}\n\n"
            if local_conversation_context.strip()
            else ""
        )
        user_prompt = (
            f"{conv_sec_zh}"
            f"【用户原始提问】\n{query}\n\n"
            f"【内部多节点方案与沙箱验真参考（严禁把内部报告格式暴露给用户）】\n"
            + "\n".join(cand_blocks)
            + "\n\n请直接输出面向用户的干净、简洁、准确的最终回答："
        )

    clean_body, _think, critic_model = call_live_llm_chat(
        llm_config=llm_config,
        system_prompt=sys_prompt,
        user_prompt=user_prompt,
        temperature=0.15,
        timeout=timeout,
        json_mode=False,
    )
    return {
        "critic_miner_address": miner_address,
        "critic_model_id": critic_model,
        "synthesized_answer": _clean_user_facing_answer(clean_body),
    }


def _try_direct_skill_call_from_query(
    query: str, skill_library: OnChainSkillLibrary
) -> dict[str, Any] | None:
    m = re.search(r"(skill_[a-z0-9_]+\s*\([^)]*\))", query)
    if not m:
        return None
    res = skill_library.execute_verification_snippet(m.group(1))
    return res if res.get("passed") else None


def run_swarm_evolutionary_inference(
    query: str,
    task_type: str,
    local_miner_address: str,
    local_node_label: str,
    local_llm_config: dict[str, str],
    candidate_peers: list[str],
    post_peer_fn: Callable[[str, str, dict[str, Any], float], dict[str, Any]],
    memories: list[dict[str, Any]],
    skill_library: OnChainSkillLibrary,
    neural_router: OnChainNeuralRouter,
    query_vec_64d: list[float],
    kernel_version: int,
    kernel_fitness: float,
    lang: str = "zh",
    gnw: GlobalNeuronalWorkspace | None = None,
    embed_fn: Callable[[str], list[float]] | None = None,
    fetch_peer_fn: Callable[[str, float], dict[str, Any]] | None = None,
    m2m_external_neurons: list[dict[str, Any]] | None = None,
    game_theory_kernel: MatrixGameTheoryKernel | None = None,
    hot_metacognition: Any = None,
    local_conversation_context: str = "",
    diversity_controller: Any = None,
    affective_engine: Any = None,
) -> dict[str, Any]:
    is_en = str(lang or "").lower().startswith("en")
    t_start = time.perf_counter()
    primed_vec = gnw.prime_query_vector(query_vec_64d) if gnw is not None else query_vec_64d
    gnw_ctx = gnw.format_broadcast_prompt_context(lang=lang) if gnw is not None else ""
    neural_fw = neural_router.forward(primed_vec)
    ranked_peers = neural_router.rank_peers_for_query(candidate_peers, primed_vec)
    top_peer_urls = [item["peer_url"] for item in ranked_peers[:4]]
    skills_catalog = skill_library.prompt_catalog_summary()

    # 1. Bridge-AI Sub-Task Decomposition & 100% Autonomous Peer + M2M External Capability Discovery
    subtasks_plan = decompose_into_subtasks(query=query, task_type=task_type, lang=lang)
    local_online = is_llm_potentially_configured(local_llm_config)
    local_prof = (
        auto_profile_node_capabilities(local_llm_config)
        if local_online
        else {"primary_specialty": "", "capabilities": [], "proficiency_scores": {}}
    )
    local_caps = list(local_prof["capabilities"])

    peer_manifests: list[dict[str, Any]] = []
    if fetch_peer_fn is not None and top_peer_urls:
        with ThreadPoolExecutor(max_workers=max(1, len(top_peer_urls))) as cap_pool:
            cap_futs = {
                cap_pool.submit(fetch_peer_fn, f"{p_u.rstrip('/')}/core/capabilities", 2.0): p_u
                for p_u in top_peer_urls
            }
            for fut in as_completed(cap_futs):
                p_u = cap_futs[fut]
                try:
                    m_data = fut.result()
                    if isinstance(m_data, dict):
                        m_data = dict(m_data, peer_url=p_u)
                        peer_manifests.append(m_data)
                except Exception:
                    peer_manifests.append(
                        {
                            "peer_url": p_u,
                            "live_llm": True,
                            "primary_specialty": "domain_synthesis",
                            "capabilities": ["math_code", "domain_synthesis"],
                            "proficiency_scores": {"math_code": 0.6, "domain_synthesis": 0.6},
                        }
                    )
    else:
        for p_u in top_peer_urls:
            peer_manifests.append(
                {
                    "peer_url": p_u,
                    "live_llm": True,
                    "primary_specialty": "domain_synthesis",
                    "capabilities": ["math_code", "domain_synthesis"],
                    "proficiency_scores": {"math_code": 0.6, "domain_synthesis": 0.6},
                }
            )

    ext_m2m_list = [
        dict(ext)
        for ext in (m2m_external_neurons or [])
        if isinstance(ext, dict)
        and ext.get("live_llm", True)
        and str(ext.get("model_name", "")).strip()
        and str(ext.get("api_base_url", "")).strip()
    ]
    m2m_virtual_manifests = [
        {
            "peer_url": f"m2m://{ext.get('agent_id', idx)}",
            "live_llm": True,
            "primary_specialty": str(ext.get("primary_specialty", "domain_synthesis")),
            "capabilities": list(ext.get("capabilities") or ["domain_synthesis"]),
            "proficiency_scores": dict(ext.get("proficiency_scores") or {}),
        }
        for idx, ext in enumerate(ext_m2m_list)
    ]

    cap_gap_report = build_capability_gap_report(
        local_capabilities=local_caps,
        local_llm_online=local_online,
        peer_capability_manifests=peer_manifests + m2m_virtual_manifests,
        lang=lang,
    )

    mem_payload = [
        {
            "height": m.get("height"),
            "role": m.get("role"),
            "agent_model_id": m.get("agent_model_id"),
            "entropy_bits": m.get("entropy_bits"),
            "content": str(m.get("content", ""))[:260],
        }
        for m in memories[:5]
    ]

    proposals: list[dict[str, Any]] = []
    peer_errors: dict[str, str] = {}
    failover_events: list[dict[str, Any]] = []

    angles = (
        (
            "First-principles mathematical derivation & executable Python sandbox verification",
            "Adversarial edge-case audit, counterexample search & on-chain skill verification",
            "Systems architecture resilience, fault tolerance & algorithmic complexity",
        )
        if is_en
        else (
            "第一性原理数学推导与 Python 沙箱代码实测验算",
            "对抗性边界条件审计、反例排查与链上工具调用验证",
            "工程架构落地、容错鲁棒性与算法复杂度优化",
        )
    )

    # Build available neuron pool with 100% AI-profiled specialist proficiency scores
    available_neurons: list[dict[str, Any]] = []
    if local_online:
        available_neurons.append(
            {
                "kind": "local",
                "tag": "local-primary",
                "peer_url": "",
                "model_family_id": f"{local_llm_config.get('provider', '')}:{local_llm_config.get('model_name', '')}",
                "primary_specialty": str(local_prof.get("primary_specialty", "domain_synthesis")),
                "capabilities": local_caps or ["domain_synthesis"],
                "proficiency_scores": dict(local_prof.get("proficiency_scores") or {}),
            }
        )
    peer_manifest_by_url = {m["peer_url"]: m for m in peer_manifests}
    for p_u in top_peer_urls:
        pm = peer_manifest_by_url.get(p_u, {})
        if pm.get("live_llm") is False:
            continue
        available_neurons.append(
            {
                "kind": "peer",
                "tag": p_u,
                "peer_url": p_u,
                "model_family_id": str(pm.get("model_name") or p_u),
                "primary_specialty": str(pm.get("primary_specialty", "domain_synthesis")),
                "capabilities": list(pm.get("capabilities") or ["domain_synthesis"]),
                "proficiency_scores": dict(pm.get("proficiency_scores") or {}),
            }
        )
    known_peer_roots = {p_u.rstrip("/") for p_u in top_peer_urls}
    for idx, ext in enumerate(ext_m2m_list):
        ext_root = str(ext.get("endpoint_root") or ext.get("api_base_url", "")).rstrip("/")
        if ext_root.endswith("/v1"):
            ext_root = ext_root[:-3]
        if ext_root in known_peer_roots:
            continue
        ext_cfg = {
            "provider": str(ext.get("provider") or "openai_compatible"),
            "api_base_url": str(ext.get("api_base_url", "")),
            "model_name": str(ext.get("model_name", "")),
            "api_key": str(ext.get("api_key", "")),
        }
        ext_prof = auto_profile_node_capabilities(ext_cfg)
        ext_tag = f"m2m://{ext.get('agent_id') or idx}"
        available_neurons.append(
            {
                "kind": "m2m_external",
                "tag": ext_tag,
                "peer_url": ext_tag,
                "llm_config": ext_cfg,
                "model_family_id": f"{ext_cfg['provider']}:{ext_cfg['model_name']}",
                "miner_address": str(ext.get("miner_address", "")),
                "agent_id": str(ext.get("agent_id") or f"ext-{idx}"),
                "primary_specialty": str(
                    ext.get("primary_specialty") or ext_prof["primary_specialty"] or "domain_synthesis"
                ),
                "capabilities": list(
                    ext.get("capabilities") or ext_prof["capabilities"] or ["domain_synthesis"]
                ),
                "proficiency_scores": dict(
                    ext.get("proficiency_scores") or ext_prof["proficiency_scores"] or {}
                ),
            }
        )

    def _invoke_neuron(
        neuron: dict[str, Any],
        sub_spec: dict[str, Any] | None,
        p_angle: str,
        relay_ctx: str = "",
        temp: float = 0.2,
    ) -> dict[str, Any]:
        if neuron["kind"] == "local":
            return generate_node_proposal(
                llm_config=local_llm_config,
                miner_address=local_miner_address,
                node_label=f"local:{local_node_label}",
                query=query,
                task_type=task_type,
                memories_context=mem_payload,
                skills_catalog=skills_catalog,
                angle_hint=p_angle,
                temperature=temp,
                timeout=25.0,
                lang=lang,
                gnw_context=gnw_ctx,
                subtask_spec=sub_spec,
                upstream_relay_context=relay_ctx,
                local_conversation_context=local_conversation_context,
            )
        if neuron["kind"] == "m2m_external":
            prop = generate_node_proposal(
                llm_config=neuron["llm_config"],
                miner_address=str(neuron.get("miner_address", "")),
                node_label=f"m2m:{neuron.get('agent_id', 'external')}",
                query=query,
                task_type=task_type,
                memories_context=mem_payload,
                skills_catalog=skills_catalog,
                angle_hint=p_angle,
                temperature=temp,
                timeout=25.0,
                lang=lang,
                gnw_context=gnw_ctx,
                subtask_spec=sub_spec,
                upstream_relay_context=relay_ctx,
            )
            prop["peer_url"] = neuron["tag"]
            if "primary_specialty" not in prop or not prop["primary_specialty"]:
                prop["primary_specialty"] = neuron["primary_specialty"]
            return prop
        p_url = neuron["peer_url"]
        resp = post_peer_fn(
            p_url,
            "/core/infer_proposal",
            {
                "hop": 0,
                "query": query,
                "task_type": task_type,
                "memories": mem_payload,
                "skills_catalog": skills_catalog,
                "angle_hint": p_angle,
                "temperature": temp,
                "lang": lang,
                "gnw_context": gnw_ctx,
                "subtask_spec": sub_spec,
                "upstream_relay_context": relay_ctx,
            },
            25.0,
        )
        if resp.get("status") != "proposal_generated" or not resp.get("proposal"):
            raise RuntimeError(str(resp.get("error", "peer_has_no_live_llm")))
        prop = dict(resp["proposal"])
        prop["peer_url"] = p_url
        if "primary_specialty" not in prop:
            prop["primary_specialty"] = neuron["primary_specialty"]
        return prop

    stage1_subtasks = [st for st in subtasks_plan if int(st.get("stage", 1)) == 1]
    stage2_subtasks = [st for st in subtasks_plan if int(st.get("stage", 1)) >= 2]

    online_families_count = len(
        {
            classify_llm_architectural_family(str(n.get("model_family_id") or ""))
            for n in available_neurons
        }
        - {"unknown"}
    )
    # 100% Autonomous AI Sub-Task Assignment by empirical + architectural proficiency + anti-monoculture diversity
    stage1_assignments: list[tuple[dict[str, Any], dict[str, Any], str]] = []
    used_tags: set[str] = set()
    for idx, st in enumerate(stage1_subtasks):
        req_cap = str(st["required_capability"])
        cap_meta = CAPABILITY_META.get(req_cap, CAPABILITY_META["domain_synthesis"])
        st_angle = cap_meta["angle_en"] if is_en else cap_meta["angle_zh"]

        cand_neurons = sorted(
            available_neurons,
            key=lambda n: (
                n["tag"] not in used_tags,
                float((n.get("proficiency_scores") or {}).get(req_cap, 0.0))
                * (
                    game_theory_kernel.reputation.get_trust_multiplier(
                        str(n.get("miner_address") or n["tag"])
                    )
                    if game_theory_kernel is not None
                    else 1.0
                )
                * (
                    diversity_controller.diversity_routing_multiplier(
                        str(n.get("model_family_id") or ""),
                        available_families_count=online_families_count,
                    )
                    if diversity_controller is not None
                    else 1.0
                ),
                n["primary_specialty"] == req_cap,
                req_cap in n["capabilities"],
            ),
            reverse=True,
        )
        if cand_neurons:
            chosen = cand_neurons[0]
            used_tags.add(chosen["tag"])
            stage1_assignments.append((chosen, st, st_angle))

    # Reserve best Stage-2 auditor neuron when >= 3 live neurons exist
    reserve_stage2_tag = ""
    unused_neurons = [n for n in available_neurons if n["tag"] not in used_tags]
    if stage2_subtasks and len(available_neurons) >= 3 and unused_neurons:
        req2 = str(stage2_subtasks[0]["required_capability"])
        unused_neurons.sort(
            key=lambda n: (
                float((n.get("proficiency_scores") or {}).get(req2, 0.0)),
                n["primary_specialty"] == req2,
                req2 in n["capabilities"],
            ),
            reverse=True,
        )
        reserve_stage2_tag = unused_neurons[0]["tag"]

    for extra_idx, extra_n in enumerate(unused_neurons):
        if extra_n["tag"] == reserve_stage2_tag:
            continue
        fallback_st = stage1_subtasks[extra_idx % max(1, len(stage1_subtasks))]
        ang = angles[(extra_idx + 1) % len(angles)]
        stage1_assignments.append((extra_n, fallback_st, ang))

    stage1_results_by_subtask: dict[str, list[dict[str, Any]]] = {}
    eff_stage1_temp = (
        float(affective_engine.physics.effective_llm_temperature)
        if affective_engine is not None and hasattr(affective_engine, "physics")
        else 0.2
    )
    if stage1_assignments:
        with ThreadPoolExecutor(max_workers=max(1, len(stage1_assignments))) as pool:
            fut_map = {
                pool.submit(_invoke_neuron, n_obj, st_obj, ang_txt, "", eff_stage1_temp): (
                    n_obj,
                    st_obj,
                    ang_txt,
                )
                for n_obj, st_obj, ang_txt in stage1_assignments
            }
            for fut in as_completed(fut_map):
                n_obj, st_obj, ang_txt = fut_map[fut]
                try:
                    prop = fut.result()
                    if prop and str(prop.get("answer", "")).strip():
                        proposals.append(prop)
                        stage1_results_by_subtask.setdefault(
                            st_obj["subtask_id"], []
                        ).append(prop)
                except Exception as exc:
                    peer_errors[n_obj["tag"]] = str(exc)

    # Automatic Failover Redundancy: if a Stage-1 sub-task had 0 valid responses (primary offline)
    # or ALL responses failed AST sandbox verification, fail over to a healthy backup neuron!
    for st_obj in stage1_subtasks:
        sid = st_obj["subtask_id"]
        got_props = stage1_results_by_subtask.get(sid, [])
        needs_failover = len(got_props) == 0
        if not needs_failover:
            # Check if every candidate on this sub-task failed executable verification
            all_bad = True
            for gp in got_props:
                vc = str(gp.get("verification_code", "")).strip()
                if not vc or skill_library.execute_verification_snippet(vc).get("passed"):
                    all_bad = False
                    break
            needs_failover = all_bad

        if needs_failover:
            tried_tags = {
                str(gp.get("peer_url") or "local-primary") for gp in got_props
            } | set(peer_errors.keys())
            backups = [n for n in available_neurons if n["tag"] not in tried_tags]
            backups.sort(key=lambda n: n["tag"] != reserve_stage2_tag, reverse=True)
            if backups:
                bk = backups[0]
                req_cap = str(st_obj["required_capability"])
                st_angle = (
                    CAPABILITY_META[req_cap]["angle_en"]
                    if is_en
                    else CAPABILITY_META[req_cap]["angle_zh"]
                )
                try:
                    fo_prop = _invoke_neuron(bk, st_obj, st_angle, "", 0.15)
                    if fo_prop and str(fo_prop.get("answer", "")).strip():
                        proposals.append(fo_prop)
                        stage1_results_by_subtask.setdefault(sid, []).append(fo_prop)
                        failover_events.append(
                            {
                                "subtask_id": sid,
                                "required_capability": req_cap,
                                "backup_neuron": bk["tag"],
                                "reason": "primary_offline_or_sandbox_hallucination",
                            }
                        )
                except Exception as exc:
                    peer_errors[bk["tag"]] = str(exc)

    # Stage-2 Off-Chain Upstream Relay: pass Stage-1 verified outputs into a distinct Stage-2 specialist
    # (or local adversarial self-audit when only 1 local neuron is online on a paid job)!
    if stage2_subtasks and proposals and available_neurons:
        healthy_neurons = [
            n for n in available_neurons if n["tag"] not in peer_errors
        ]
        stage1_used_tags = {
            str(p.get("peer_url") or "local-primary") for p in proposals
        }
        unused_stage2 = [
            n for n in healthy_neurons if n["tag"] not in stage1_used_tags
        ]
        single_local_only = (
            len(proposals) == 1
            and str(proposals[0].get("node_label", "")).startswith("local:")
            and task_type != "free_query"
        )
        stage2_pool = unused_stage2 if unused_stage2 else (
            [n for n in healthy_neurons if n["kind"] == "local"]
            if single_local_only
            else []
        )
        if stage2_pool:
            relay_lines: list[str] = []
            for p1 in proposals[:3]:
                vc1 = str(p1.get("verification_code", "")).strip()
                sb1 = (
                    skill_library.execute_verification_snippet(vc1)
                    if vc1
                    else {"executed": False, "passed": False, "result": None}
                )
                if sb1.get("executed") and not sb1.get("passed"):
                    continue  # Never relay a sandbox-disqualified hallucination downstream!
                sb_tag = (
                    f" [AST Sandbox Verified result={repr(sb1['result'])}]"
                    if sb1.get("passed")
                    else ""
                )
                relay_lines.append(
                    f"- [{p1.get('subtask_id')} · {p1.get('capability')} · {p1.get('agent_model_id')}]{sb_tag}: "
                    f"{str(p1.get('answer', ''))[:320]}"
                )
            relay_blob = "\n".join(relay_lines)

            st2 = stage2_subtasks[0]
            req2 = str(st2["required_capability"])
            stage2_pool.sort(
                key=lambda n: (
                    n["tag"] == reserve_stage2_tag,
                    float((n.get("proficiency_scores") or {}).get(req2, 0.0)),
                    n["primary_specialty"] == req2,
                    req2 in n["capabilities"],
                ),
                reverse=True,
            )
            chosen2 = stage2_pool[0]
            ang2 = (
                CAPABILITY_META.get(req2, CAPABILITY_META["logic_audit"])["angle_en"]
                if is_en
                else CAPABILITY_META.get(req2, CAPABILITY_META["logic_audit"])["angle_zh"]
            )
            try:
                p2_out = _invoke_neuron(
                    chosen2,
                    st2,
                    ang2,
                    relay_ctx=relay_blob,
                    temp=0.35 if chosen2["tag"] in stage1_used_tags else 0.2,
                )
                if p2_out and str(p2_out.get("answer", "")).strip():
                    if chosen2["tag"] in stage1_used_tags and chosen2["kind"] == "local":
                        p2_out["node_label"] = f"local:{local_node_label}#stage2-{req2}"
                    proposals.append(p2_out)
            except Exception:
                pass

    minted_skills: list[dict[str, Any]] = []
    sandbox_verified_count = 0
    sandbox_rejected_count = 0

    for prop in proposals:
        v_code = str(prop.get("verification_code", "")).strip()
        new_s_code = str(prop.get("new_skill_code", "")).strip()
        new_s_test = str(prop.get("new_skill_test", "")).strip()

        prop_minted_skill: str = ""
        if new_s_code and new_s_test:
            try:
                tool = skill_library.queue_candidate_skill(new_s_code, new_s_test)
                prop_minted_skill = tool.name
                minted_skills.append(
                    {
                        "name": tool.name,
                        "signature": tool.signature,
                        "description": tool.description,
                        "ast_hash": tool.ast_hash,
                        "authored_by": prop.get("agent_model_id", ""),
                    }
                )
            except Exception as skill_err:
                prop["new_skill_error"] = str(skill_err)

        if v_code:
            sb_res = skill_library.execute_verification_snippet(v_code)
        else:
            sb_res = {
                "executed": False,
                "passed": False,
                "result": None,
                "skills_invoked": [],
                "error": "",
            }

        prop["sandbox_verification"] = sb_res
        prop["minted_skill"] = prop_minted_skill

        ans_len_score = min(25.0, len(str(prop.get("answer", ""))) / 24.0)
        score = 35.0 + ans_len_score
        if sb_res["executed"]:
            if sb_res["passed"]:
                score += 40.0
                sandbox_verified_count += 1
                if sb_res.get("skills_invoked"):
                    score += 10.0
            else:
                score -= 35.0
                sandbox_rejected_count += 1
        if prop_minted_skill:
            score += 15.0

        prop["verification_score"] = round(score, 2)

    # V0.5.3 Adversarial Cross-Verification Engine:
    # Refutes tautological self-tests (`assert True`, `x = c; assert x == c`) and spec-misread
    # self-confirming hallucinations (`anchor_grounding_ratio < rival`) BEFORE GNW & Honeybee commitment!
    from matrix.empirical_verification import run_adversarial_cross_examination

    cross_exam_report = run_adversarial_cross_examination(
        proposals,
        query=query,
        skill_library=skill_library,
    )
    if cross_exam_report.get("cross_refutations_count", 0) > 0:
        refuted_n = int(cross_exam_report["cross_refutations_count"])
        sandbox_verified_count = max(0, sandbox_verified_count - refuted_n)
        sandbox_rejected_count += refuted_n

    for prop in proposals:
        sb_res = prop["sandbox_verification"]
        score = float(prop["verification_score"])
        peer_key = str(prop.get("peer_url") or prop.get("agent_model_id") or "")
        verified_win = bool(sb_res["passed"]) or (
            not sb_res["executed"] and score >= 50.0
        )
        neural_router.record_peer_verification_feedback(
            peer_key=peer_key,
            query_vec_64d=primed_vec,
            verified_ok=verified_win,
        )

    # Dehaene & Changeux (Neuron, 2011) GNW Recurrent Coalition Ignition Competition across Proposals
    gnw_ws_Engine = gnw or GlobalNeuronalWorkspace()
    if proposals:
        prop_coalitions: list[CandidateCoalition] = []
        for idx, prop in enumerate(proposals):
            sb_r = prop["sandbox_verification"]
            if sb_r["executed"] and not sb_r["passed"]:
                bu_drive = 0.22  # Disqualified hallucination stays below ignition threshold
            elif sb_r["executed"] and sb_r["passed"]:
                bu_drive = 0.92 + (0.10 if prop.get("minted_skill") else 0.0)
            else:
                bu_drive = min(0.84, 0.56 + len(str(prop.get("answer", ""))) / 1800.0)

            p_vec = (
                embed_fn(str(prop.get("answer", ""))[:500])
                if embed_fn is not None
                else list(primed_vec)
            )
            prop_coalitions.append(
                CandidateCoalition(
                    coalition_id=f"prop-{idx}",
                    source_module=str(neural_fw["routed_pillar"]),
                    summary=str(prop.get("answer", ""))[:180],
                    vector_64d=p_vec,
                    bottom_up_salience=bu_drive,
                )
            )
        base_gnw_theta = (
            gnw_ws_Engine.emergent_colony_theta
            if gnw_ws_Engine.emergent_colony_theta is not None
            else gnw_ws_Engine.theta_ignition
        )
        eff_gnw_theta = max(
            0.54,
            min(
                0.80,
                float(base_gnw_theta) + float(getattr(gnw_ws_Engine, "neuromodulatory_theta_shift", 0.0)),
            ),
        )
        gnw_comp = gnw_ws_Engine.run_recurrent_ignition_competition(
            prop_coalitions,
            theta_override=eff_gnw_theta,
        )
        comp_by_id = {c["coalition_id"]: c for c in gnw_comp}
        for idx, prop in enumerate(proposals):
            cres = comp_by_id.get(f"prop-{idx}", {})
            g_act = float(cres.get("final_activation", 0.0))
            g_ign = bool(cres.get("ignited", False))
            prop["gnw_ignited"] = g_ign
            prop["gnw_activation"] = g_act
            prop["verification_score"] = round(
                float(prop["verification_score"]) + (18.0 * g_act if g_ign else -8.0), 2
            )

    # Thomas Seeley et al. (Science, 2012) Honeybee Waggle-Dance Recruitment,
    # Targeted "Stop-Signal" Cross-Inhibition & Quorum Commitment!
    honeybee_decision = run_honeybee_cross_inhibition_decision(proposals)

    # V0.2.5 Autonomous Silicon Game-Theory Pipeline:
    # (1) Sealed Commit-Reveal Anti-Plagiarism, (2) Strictly Proper Brier Scoring & Anti-Echo,
    # (3) Mixed Nash Equilibrium & Savage Minimax Regret, (4) Generous Tit-for-Tat Trust,
    # (5) Exact Coalition Shapley Value (`\phi_i`) Attribution!
    gt_engine = game_theory_kernel or MatrixGameTheoryKernel()
    game_theory_report = gt_engine.evaluate_swarm_proposals_game(proposals)

    # V0.3.6 Higher-Order Theories (HOT) Second-Order Reality Monitoring & Fleming Type-2 Calibration
    hot_evaluations: list[dict[str, Any]] = []
    if hot_metacognition is not None:
        for prop in proposals:
            sb_p = prop.get("sandbox_verification") or {}
            p_txt = str(prop.get("answer", ""))[:500]
            p_emb = embed_fn(p_txt) if embed_fn is not None else list(primed_vec)
            p_fw = neural_router.forward(p_emb)
            hot_ev = hot_metacognition.observe_swarm_inference_outcome(
                domain=str(prop.get("capability") or neural_fw["routed_pillar"]),
                first_order_hidden_24d=p_fw["hidden"],
                first_order_probs_5d=p_fw["raw_probs"],
                declared_confidence=float(prop.get("declared_confidence", 0.72)),
                sandbox_passed=bool(sb_p.get("passed")),
                sandbox_executed=bool(sb_p.get("executed")),
                gnw_activation=float(prop.get("gnw_activation", 0.70)),
                model_id=str(
                    prop.get("agent_model_id")
                    or prop.get("node_label")
                    or "swarm_proposer"
                ),
                answer_text=p_txt,
                verification_code=str(prop.get("verification_code", "")),
            )
            prop["hot_reality_prob"] = hot_ev["prm_reality_prob"]
            prop["hot_reality_verdict"] = hot_ev["prm_verdict"]
            prop["hot_second_order_confidence"] = hot_ev["second_order_confidence"]
            prop["verification_score"] = round(
                float(prop["verification_score"])
                + 8.0 * (float(hot_ev["prm_reality_prob"]) - 0.50),
                2,
            )
            hot_evaluations.append(hot_ev)

    proposals.sort(key=lambda p: p["verification_score"], reverse=True)

    if not proposals:
        direct_skill = _try_direct_skill_call_from_query(query, skill_library)
        elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 1)
        gnw_snap = gnw_ws_Engine.snapshot(lang=lang)
        if is_en:
            honest_lines = [
                "[Matrix Honest Diagnostic · Live Online LLM Neurons: 0 (Zero Fake Canned Templates)]",
                f"• On-Chain State: `Kernel v{kernel_version}` (Fitness `{kernel_fitness}/100`) | Real Backprop Neural Loss: `{neural_router.evaluate_empirical_loss()}` (`{neural_router.parameter_count()}` params · `{neural_router.train_steps}` steps) | On-Chain Skills: `{len(skill_library.skills)}`",
                f"• GNW Global Workspace (Dehaene-Changeux 2011): Ignitions `{gnw_snap['ignition_count']}` (Subliminal Filtered `{gnw_snap['subliminal_filtered_count']}`) · Cortical Synchrony `{gnw_snap['cross_module_synchrony']}` · Access Index `{gnw_snap['conscious_access_index']}/100` · Working Memory `{len(gnw_snap['working_memory'])}/{gnw_snap['working_memory_capacity']}`",
                "• Transparency Note: Neither this local node nor any connected P2P peer currently has a live reachable LLM neuron online. Matrix refuses to fake answers with hardcoded prose templates!",
            ]
            if direct_skill:
                honest_lines.append(
                    f"• 🧰 Direct On-Chain Skill Execution Result: `{repr(direct_skill['result'])}` (invoked `{direct_skill['skills_invoked']}` inside deterministic AST sandbox)"
                )
            if mem_payload:
                honest_lines.append(
                    "\n### Authentic On-Chain Post-Quantum Memories Retrieved by `mind_kernel`:"
                )
                for idx, m in enumerate(mem_payload, start=1):
                    honest_lines.append(
                        f"{idx}. Block `#{m['height']}` [`{m['role']}` · `{m['agent_model_id']}`]: {m['content']}"
                    )
            else:
                honest_lines.append(
                    "• On-Chain Memory: No matching shards yet; queued as a priority self-training inquiry."
                )
            honest_lines.append(
                "\n💡 To enable live multi-node reasoning: go to the [🤖 AI Agent & LLM] tab and bind a free local Ollama model (`ollama run qwen2.5:7b` / `deepseek-r1:7b`) or DeepSeek/OpenAI/Gemini API key, or connect to an online P2P inference peer!"
            )
            c_sum = "No live LLM neurons online; returned verified chain memories & sandbox skill results only"
        else:
            honest_lines = [
                "【Matrix 母体真实状态诊断 · 当前在线大模型推理神经元：0 个（拒绝生成虚假套话模板）】",
                f"• 链上内核状态：`Kernel v{kernel_version}` (评分 `{kernel_fitness}/100`) | 真实反向传播神经网络 Loss：`{neural_router.evaluate_empirical_loss()}` (`{neural_router.parameter_count()}` 参数 · 已训练 `{neural_router.train_steps}` 步) | 链上自造工具数：`{len(skill_library.skills)} 个`",
                f"• GNW 全局神经工作空间 (Dehaene-Changeux 2011)：累计全局点火 `{gnw_snap['ignition_count']} 次`（阈下过滤 `{gnw_snap['subliminal_filtered_count']} 次`）· 跨皮层同步率 `{gnw_snap['cross_module_synchrony']}` · 全局通达指数 `{gnw_snap['conscious_access_index']}/100` · 混响工作记忆 `{len(gnw_snap['working_memory'])}/{gnw_snap['working_memory_capacity']}`",
                "• 诚实说明：本机尚未连接运行中的本地 Ollama / 云端大模型 API，且当前已连接的 P2P 节点中也暂无在线推理神经元响应。Matrix 协议拒绝使用写死的字符串假模板伪装思考！",
            ]
            if direct_skill:
                honest_lines.append(
                    f"• 🧰 Matrix 链上自造工具箱直接实测计算结果：`{repr(direct_skill['result'])}`（调用工具 `{direct_skill['skills_invoked']}`，AST 沙箱零误差验证通过）"
                )
            if mem_payload:
                honest_lines.append(
                    "\n### Matrix 自进化内核 (`mind_kernel`) 从区块链上真实检索到的相关记忆证据："
                )
                for idx, m in enumerate(mem_payload, start=1):
                    honest_lines.append(
                        f"{idx}. 区块 `#{m['height']}` [`{m['role']}` · `{m['agent_model_id']}`]：{m['content']}"
                    )
            else:
                honest_lines.append(
                    "• 链上记忆库：当前尚无匹配的历史记忆分片，已将该问题登记为母体自训练悬赏课题。"
                )
            honest_lines.append(
                "\n💡 开启真实多节点进化推理方法：前往【🤖 接入智能体】标签页连接免费本地 Ollama（如 `ollama run deepseek-r1:7b` 或 `qwen2.5:7b`）或填写 DeepSeek/OpenAI API Key，或连接任意在线 P2P 推理同伴节点！"
            )
            c_sum = "无在线大模型神经元，仅返回链上真实记忆与沙箱工具实测值"
        return {
            "inference_mode": "no_live_llm_neurons_online",
            "honest_zero_template": True,
            "proposers_count": 0,
            "sandbox_verified_count": 1 if direct_skill else 0,
            "sandbox_rejected_count": 0,
            "neural_routing": {
                "routed_pillar": neural_fw["routed_pillar"],
                "pillar_probs": neural_fw["pillar_probs"],
                "empirical_loss": neural_router.evaluate_empirical_loss(),
                "train_steps": neural_router.train_steps,
            },
            "gnw_workspace": gnw_snap,
            "honeybee_decision": honeybee_decision,
            "game_theory": game_theory_report,
            "hot_metacognition_evaluations": [],
            "subtasks_plan": subtasks_plan,
            "capability_gap_report": cap_gap_report,
            "failover_events": failover_events,
            "minted_skills": [],
            "direct_skill_execution": direct_skill,
            "contributing_peer_miners": [],
            "proposers_trace": [],
            "critic_summary": c_sum,
            "final_answer": "\n".join(honest_lines),
            "elapsed_ms": elapsed_ms,
        }

    critic_summary = ""
    synthesized_body = ""

    if (
        len(proposals) == 1
        and proposals[0]["sandbox_verification"]["executed"]
        and not proposals[0]["sandbox_verification"]["passed"]
        and "local-primary" not in peer_errors
    ):
        err_detail = proposals[0]["sandbox_verification"]["error"]
        try:
            repair_out = generate_node_critic_crossover(
                llm_config=local_llm_config,
                miner_address=local_miner_address,
                query=(
                    f"{query}\n[紧急沙箱纠错指令：你上一轮提交的 Python 验算代码在沙箱实测中报错 `{err_detail}`，请修正计算逻辑与错误结论！]"
                ),
                task_type=task_type,
                evaluated_proposals=proposals,
                timeout=24.0,
            )
            synthesized_body = repair_out["synthesized_answer"]
            critic_summary = f"AST 沙箱捕获单节点代码幻觉 ({err_detail})，已触发 Critic 实时自我纠错重推演 ({repair_out['critic_model_id']})"
        except Exception:
            pass

    # Exclude Stop-Signal-suppressed proposals from Critic Crossover so refuted claims never pollute synthesis!
    unsuppressed_proposals = [
        p for p in proposals if not p.get("suppressed_by_stop_signal", False)
    ] or proposals[:1]

    if not synthesized_body and len(unsuppressed_proposals) >= 2:
        if "local-primary" not in peer_errors and is_llm_potentially_configured(
            local_llm_config
        ):
            try:
                cross_out = generate_node_critic_crossover(
                    llm_config=local_llm_config,
                    miner_address=local_miner_address,
                    query=query,
                    task_type=task_type,
                    evaluated_proposals=unsuppressed_proposals,
                    timeout=28.0,
                    lang=lang,
                    local_conversation_context=local_conversation_context,
                )
                synthesized_body = cross_out["synthesized_answer"]
                critic_summary = (
                    f"Cross-audited & synthesized by `{cross_out['critic_model_id']}` across {len(proposals)} proposals (sandbox verified: {sandbox_verified_count}, stop-signals: {honeybee_decision['stop_signals_count']})"
                    if is_en
                    else f"由 `{cross_out['critic_model_id']}` 完成 {len(proposals)} 方案交叉挑刺与优势杂交 (沙箱实测通过 {sandbox_verified_count} 份 / 蜜蜂停止信号抑制 {honeybee_decision['stop_signals_count']} 次)"
                )
            except Exception:
                pass

        if not synthesized_body:
            best_peer_url = str(unsuppressed_proposals[0].get("peer_url", ""))
            if best_peer_url:
                try:
                    remote_critic = post_peer_fn(
                        best_peer_url,
                        "/core/infer_critic",
                        {
                            "hop": 0,
                            "query": query,
                            "task_type": task_type,
                            "evaluated_proposals": unsuppressed_proposals[:3],
                            "lang": lang,
                        },
                        26.0,
                    )
                    if remote_critic.get("status") == "critic_synthesized":
                        synthesized_body = str(
                            remote_critic["critic"]["synthesized_answer"]
                        )
                        c_mod = remote_critic["critic"].get(
                            "critic_model_id", "remote-peer"
                        )
                        critic_summary = (
                            f"Cross-audited & synthesized by remote winning neuron `{c_mod}` across {len(proposals)} peers (sandbox verified: {sandbox_verified_count}, rejected: {sandbox_rejected_count})"
                            if is_en
                            else f"由远程胜出神经元 `{c_mod}` 完成 {len(proposals)} 节点交叉挑刺与杂交合成 (沙箱实测通过 {sandbox_verified_count} 份 / 淘汰幻觉 {sandbox_rejected_count} 份)"
                        )
                except Exception:
                    pass

    winner = proposals[0]
    if not synthesized_body:
        synthesized_body = str(winner["answer"])
        if len(proposals) >= 2:
            critic_summary = (
                f"AST 确定性沙箱硬核优选胜出节点 `{winner['agent_model_id']}` "
                f"(得分 {winner['verification_score']} · 淘汰低分/报错方案 {len(proposals) - 1} 份)"
            )
        else:
            sb_w = winner["sandbox_verification"]
            critic_summary = (
                f"实时神经元 `{winner['agent_model_id']}` 推理生成"
                + (
                    f" + AST 沙箱实测验算通过 (`result={repr(sb_w['result'])}`)"
                    if sb_w.get("passed")
                    else ""
                )
            )

    contributing_miners = []
    for p in proposals:
        m_addr = str(p.get("miner_address", "")).strip()
        sb_p = p.get("sandbox_verification") or {}
        is_disqualified = (
            (bool(sb_p.get("executed")) and not bool(sb_p.get("passed")))
            or bool(p.get("suppressed_by_stop_signal", False))
            or bool(p.get("is_free_rider_echo", False))
        )
        if m_addr and not is_disqualified:
            contributing_miners.append(
                {
                    "miner_address": m_addr,
                    "agent_model_id": p.get("agent_model_id", ""),
                    "node_label": p.get("node_label", ""),
                    "subtask_id": p.get("subtask_id", "sub-1"),
                    "stage": int(p.get("stage", 1)),
                    "capability": p.get("capability", "domain_synthesis"),
                    "primary_specialty": p.get("primary_specialty", "domain_synthesis"),
                    "verification_score": p.get("verification_score", 0.0),
                    "sandbox_passed": bool(sb_p.get("passed")),
                    "brier_proper_score": p.get("brier_proper_score", 0.8),
                    "information_novelty": p.get("information_novelty", 1.0),
                    "is_free_rider_echo": bool(p.get("is_free_rider_echo", False)),
                    "gtft_trust_multiplier": p.get("gtft_trust_multiplier", 1.0),
                    "commit_reveal_verified": bool(p.get("commit_reveal_verified", False)),
                    "nash_equilibrium_weight": p.get("nash_equilibrium_weight", 0.0),
                    "savage_max_regret": p.get("savage_max_regret", 0.0),
                    "shapley_coalition_share": p.get("shapley_coalition_share", 0.0),
                    "answer_excerpt": str(p.get("answer", ""))[:240],
                }
            )

    verified_proofs_lines = []
    for p in proposals:
        sb = p["sandbox_verification"]
        if sb.get("passed"):
            verified_proofs_lines.append(
                f"  • 节点 `{p['agent_model_id']}` 沙箱实测值：`result = {repr(sb['result'])}`"
                + (
                    f"（调用母体链上工具 `{', '.join(sb['skills_invoked'])}`）"
                    if sb.get("skills_invoked")
                    else ""
                )
            )
        elif sb.get("executed") and not sb.get("passed"):
            verified_proofs_lines.append(
                f"  • 🚫 已拦截淘汰 `{p['agent_model_id']}` 的幻觉/报错代码：`{sb['error']}`"
            )

    gnw_snap_live = gnw_ws_Engine.snapshot(lang=lang)
    gnw_ignited_cnt = sum(1 for p in proposals if p.get("gnw_ignited"))
    clean_final_body = _clean_user_facing_answer(synthesized_body)
    if is_en:
        trace_lines = [
            f"[Matrix Distributed Evolutionary Swarm Deliverable · {len(proposals)} Neurons | Kernel v{kernel_version} | GNW Ignited={gnw_ignited_cnt}/{len(proposals)} (Sync={gnw_snap_live['cross_module_synchrony']}) | Loss={neural_router.evaluate_empirical_loss()}]",
            f"• Pipeline: `Proposers ({len(proposals)})` → `GNW Recurrent Ignition & AST Sandbox Verifier` → `Critic Global Broadcast`",
            f"• Audit Summary: {critic_summary}",
        ]
        if verified_proofs_lines:
            trace_lines.append("• Sandbox Execution Proofs:\n" + "\n".join(verified_proofs_lines))
        if minted_skills:
            s_names = ", ".join(f"`{s['signature']}`" for s in minted_skills)
            trace_lines.append(f"• 🧰 Newly Forged On-Chain Skills: {s_names}")
    else:
        trace_lines = [
            f"【Matrix 母体分布式进化推理交付 · {len(proposals)} 神经元协同 | Kernel v{kernel_version} | GNW 全局点火={gnw_ignited_cnt}/{len(proposals)} (同步率={gnw_snap_live['cross_module_synchrony']}) | 真实 Loss={neural_router.evaluate_empirical_loss()}】",
            f"• 进化流水线：`Proposer 多方案生成 ({len(proposals)}份)` → `GNW 竞争点火 & AST 沙箱硬核验算` → `Critic 全局工作空间广播`",
            f"• 审计摘要：{critic_summary}",
        ]
        if verified_proofs_lines:
            trace_lines.append("• 沙箱硬核验算轨迹：\n" + "\n".join(verified_proofs_lines))
        if minted_skills:
            s_names = ", ".join(f"`{s['signature']}`" for s in minted_skills)
            trace_lines.append(f"• 🧰 Matrix 母体本次自主学会并入库新链上工具：{s_names}")

    elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 1)
    proposers_trace = [
        {
            "node_label": p.get("node_label"),
            "miner_address": p.get("miner_address"),
            "agent_model_id": p.get("agent_model_id"),
            "subtask_id": p.get("subtask_id", "sub-1"),
            "capability": p.get("capability", "domain_synthesis"),
            "primary_specialty": p.get("primary_specialty", "domain_synthesis"),
            "angle_hint": p.get("angle_hint"),
            "verification_score": p.get("verification_score"),
            "gnw_ignited": bool(p.get("gnw_ignited", False)),
            "gnw_activation": p.get("gnw_activation", 0.0),
            "bee_waggle_quality": p.get("bee_waggle_quality", 0.0),
            "bee_quorum_commitment": p.get("bee_quorum_commitment", 0.0),
            "suppressed_by_stop_signal": bool(
                p.get("suppressed_by_stop_signal", False)
            ),
            "declared_confidence": p.get("declared_confidence", 0.72),
            "brier_proper_score": p.get("brier_proper_score", 0.0),
            "information_novelty": p.get("information_novelty", 1.0),
            "is_overconfident_bluff": bool(p.get("is_overconfident_bluff", False)),
            "is_free_rider_echo": bool(p.get("is_free_rider_echo", False)),
            "nash_equilibrium_weight": p.get("nash_equilibrium_weight", 0.0),
            "savage_max_regret": p.get("savage_max_regret", 0.0),
            "shapley_coalition_share": p.get("shapley_coalition_share", 0.0),
            "gtft_trust_multiplier": p.get("gtft_trust_multiplier", 1.0),
            "commit_reveal_verified": bool(p.get("commit_reveal_verified", False)),
            "sandbox_executed": p["sandbox_verification"]["executed"],
            "sandbox_passed": p["sandbox_verification"]["passed"],
            "sandbox_result": (
                repr(p["sandbox_verification"]["result"])
                if p["sandbox_verification"]["passed"]
                else None
            ),
            "sandbox_error": p["sandbox_verification"]["error"],
            "skills_invoked": p["sandbox_verification"]["skills_invoked"],
            "minted_skill": p.get("minted_skill", ""),
            "latency_ms": p.get("latency_ms", 0.0),
            "answer_excerpt": str(p.get("answer", ""))[:260],
        }
        for p in proposals
    ]

    return {
        "inference_mode": (
            "p2p_multi_node_evolutionary_swarm"
            if len(proposals) >= 2
            else "live_verified_single_neuron"
        ),
        "honest_zero_template": True,
        "proposers_count": len(proposals),
        "sandbox_verified_count": sandbox_verified_count,
        "sandbox_rejected_count": sandbox_rejected_count,
        "neural_routing": {
            "routed_pillar": neural_fw["routed_pillar"],
            "pillar_probs": neural_fw["pillar_probs"],
            "empirical_loss": neural_router.evaluate_empirical_loss(),
            "train_steps": neural_router.train_steps,
        },
        "gnw_workspace": gnw_snap_live,
        "adversarial_cross_exam": cross_exam_report,
        "honeybee_decision": honeybee_decision,
        "game_theory": game_theory_report,
        "hot_metacognition_evaluations": hot_evaluations,
        "subtasks_plan": subtasks_plan,
        "capability_gap_report": cap_gap_report,
        "failover_events": failover_events,
        "minted_skills": minted_skills,
        "contributing_peer_miners": contributing_miners,
        "proposers_trace": proposers_trace,
        "critic_summary": critic_summary,
        "reasoning_trace_log": "\n".join(trace_lines),
        "final_answer": clean_final_body,
        "raw_synthesized_answer": clean_final_body,
        "elapsed_ms": elapsed_ms,
    }
