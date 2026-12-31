"""
Matrix Core v0.4.5 — Autonomous Research, Literature Discovery & `SKILL.md` Acquisition Engine
(`matrix/skill_researcher.py`).

Enables Matrix Mother Mind to solve unfamiliar tasks autonomously when no existing tool suffices:
  1. **GitHub Repositories & `SKILL.md` Discovery**:
     Searches GitHub repositories & agent-skill playbooks (`SKILL.md`, `README.md`, MCP/CLI tools),
     and converts GitHub blob URLs to raw content URLs for instant study & ingestion.
  2. **Scientific Literature & arXiv Paper Discovery**:
     Queries the arXiv Open API (`export.arxiv.org/api/query`) to retrieve relevant research papers,
     mathematical formulations, and algorithmic methods.
  3. **Live Web Technical Documentation Search**:
     Combines live web search with clean documentation extraction.
  4. **Persistent Local `SKILL.md` Library (`~/.matrix/skills/<slug>/SKILL.md`)**:
     Allows Matrix to distill researched knowledge (or import remote GitHub `SKILL.md` files) into
     permanent, standard YAML-frontmatter `SKILL.md` playbooks automatically indexed into Matrix's
     executive cortex across all future turns.
"""

from __future__ import annotations

import html
import json
from pathlib import Path
import re
import time
from typing import Any, Callable
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from matrix.network_http import urlopen_smart


def _slugify_skill_name(raw_name: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(raw_name or "").strip().lower()).strip("-")
    return clean[:64] or f"skill-{int(time.time())}"


def normalize_github_raw_url(url: str) -> str:
    """Convert `https://github.com/<owner>/<repo>/blob/<ref>/<path>` into `raw.githubusercontent.com`."""
    u = str(url or "").strip()
    m = re.match(
        r"^https?://github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+)$",
        u,
        flags=re.IGNORECASE,
    )
    if m:
        owner, repo, ref, rel_path = m.groups()
        return f"https://raw.githubusercontent.com/{owner}/{repo}/{ref}/{rel_path}"
    return u


def parse_skill_md_frontmatter(markdown_text: str, fallback_name: str = "") -> dict[str, str]:
    """Parse standard Agent `SKILL.md` YAML frontmatter (`name`, `description`) + body."""
    txt = str(markdown_text or "").strip()
    name = fallback_name
    desc = ""
    body = txt
    fm_match = re.match(r"^---\s*\r?\n(.*?)\r?\n---\s*\r?\n?(.*)$", txt, flags=re.DOTALL)
    if fm_match:
        fm_raw, body = fm_match.group(1), fm_match.group(2).strip()
        for ln in fm_raw.splitlines():
            if ":" not in ln:
                continue
            k, v = ln.split(":", 1)
            k_clean = k.strip().lower()
            v_clean = v.strip().strip('"').strip("'")
            if k_clean == "name" and v_clean:
                name = v_clean
            elif k_clean == "description" and v_clean:
                desc = v_clean
    if not desc and body:
        first_para = next(
            (
                ln.lstrip("# ").strip()
                for ln in body.splitlines()
                if ln.strip() and not ln.strip().startswith("```")
            ),
            "",
        )
        desc = first_para[:220]
    return {
        "name": _slugify_skill_name(name or "learned-skill"),
        "description": desc[:260] or "Learned autonomous skill playbook",
        "body": body,
    }


class AutonomousSkillResearcher:
    """
    Manages Matrix's autonomous external research (GitHub / Docs / arXiv) and persistent
    `~/.matrix/skills/<slug>/SKILL.md` skill acquisition library.
    """

    def __init__(
        self,
        skills_dir: str | Path,
        *,
        github_api_base_override: str = "",
        arxiv_api_url_override: str = "",
    ) -> None:
        self.skills_root = Path(skills_dir).expanduser().resolve()
        self.skills_root.mkdir(parents=True, exist_ok=True)
        self.github_api_base_override = str(github_api_base_override or "").strip().rstrip("/")
        self.arxiv_api_url_override = str(arxiv_api_url_override or "").strip()

    # -----------------------------------------------------------------------
    # 1. External Multi-Source Research (GitHub + arXiv + Web Docs)
    # -----------------------------------------------------------------------

    def search_github_solutions_and_skills(
        self, query: str, max_results: int = 4
    ) -> list[dict[str, Any]]:
        q = str(query or "").strip()
        if not q:
            return []
        lim = max(1, min(6, int(max_results or 4)))
        api_base = self.github_api_base_override or "https://api.github.com"
        results: list[dict[str, Any]] = []

        # Search repositories matching the task / SKILL.md / agent tool topic
        encoded_q = urllib.parse.quote_plus(q)
        repo_search_url = (
            f"{api_base}/search/repositories?q={encoded_q}&sort=stars&order=desc&per_page={lim}"
        )
        try:
            req = urllib.request.Request(
                repo_search_url,
                headers={
                    "Accept": "application/vnd.github+json",
                    "User-Agent": "Matrix-Core-Autonomous-Researcher/0.4.5",
                },
            )
            with urlopen_smart(req, timeout=8.0) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            for item in (data.get("items") or [])[:lim]:
                if not isinstance(item, dict):
                    continue
                full_name = str(item.get("full_name") or "")
                def_branch = str(item.get("default_branch") or "main")
                html_url = str(item.get("html_url") or "")
                results.append(
                    {
                        "source": "github_repo",
                        "title": full_name,
                        "url": html_url,
                        "stars": int(item.get("stargazers_count") or 0),
                        "description": str(item.get("description") or "")[:300],
                        "candidate_skill_md_url": (
                            f"https://raw.githubusercontent.com/{full_name}/{def_branch}/SKILL.md"
                            if full_name
                            else ""
                        ),
                        "candidate_readme_url": (
                            f"https://raw.githubusercontent.com/{full_name}/{def_branch}/README.md"
                            if full_name
                            else ""
                        ),
                    }
                )
        except Exception:
            pass
        return results

    def search_arxiv_papers(
        self, query: str, max_results: int = 3
    ) -> list[dict[str, Any]]:
        q = str(query or "").strip()
        if not q:
            return []
        lim = max(1, min(5, int(max_results or 3)))
        base_u = self.arxiv_api_url_override or "http://export.arxiv.org/api/query"
        sep = "&" if "?" in base_u else "?"
        url = f"{base_u}{sep}search_query=all:{urllib.parse.quote_plus(q)}&start=0&max_results={lim}"
        papers: list[dict[str, Any]] = []
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Matrix-Core-Autonomous-Researcher/0.4.5"},
            )
            with urlopen_smart(req, timeout=8.0) as resp:
                xml_raw = resp.read().decode("utf-8", errors="replace")
            root = ET.fromstring(xml_raw)
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            for entry in root.findall("atom:entry", ns)[:lim]:
                title_el = entry.find("atom:title", ns)
                sum_el = entry.find("atom:summary", ns)
                id_el = entry.find("atom:id", ns)
                authors = [
                    (a.findtext("atom:name", default="", namespaces=ns) or "").strip()
                    for a in entry.findall("atom:author", ns)
                ]
                title_txt = " ".join((title_el.text if title_el is not None and title_el.text else "").split())
                sum_txt = " ".join((sum_el.text if sum_el is not None and sum_el.text else "").split())
                link_txt = (id_el.text if id_el is not None and id_el.text else "").strip()
                if title_txt:
                    papers.append(
                        {
                            "source": "arxiv_paper",
                            "title": html.unescape(title_txt),
                            "url": link_txt,
                            "authors": [a for a in authors if a][:4],
                            "abstract_snippet": html.unescape(sum_txt)[:420],
                        }
                    )
        except Exception:
            pass
        return papers

    def research_topic(
        self,
        query: str,
        *,
        sources: list[str] | None = None,
        web_search_fn: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
        fetch_url_fn: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
        max_results_per_source: int = 4,
    ) -> dict[str, Any]:
        """
        Unified autonomous research sweep across GitHub (`SKILL.md` / repos), live web docs,
        and arXiv papers, optionally fetching a direct URL or top discovered `SKILL.md` / README!
        """
        q = str(query or "").strip()
        if not q:
            return {"ok": False, "error": "Missing `query` for external research"}

        req_sources = {
            str(s).strip().lower()
            for s in (sources or ["github", "docs", "arxiv"])
            if str(s).strip()
        }
        if not req_sources:
            req_sources = {"github", "docs", "arxiv"}

        github_hits: list[dict[str, Any]] = []
        doc_hits: list[dict[str, Any]] = []
        paper_hits: list[dict[str, Any]] = []

        if "github" in req_sources or "skills" in req_sources or "all" in req_sources:
            github_hits = self.search_github_solutions_and_skills(
                q, max_results=max_results_per_source
            )
            # Also search specifically with `SKILL.md` keyword if user didn't include it and results were sparse
            if len(github_hits) < 2 and "skill" not in q.lower():
                extra_gh = self.search_github_solutions_and_skills(
                    f"{q} SKILL.md agent", max_results=2
                )
                seen_urls = {g.get("url") for g in github_hits}
                for eg in extra_gh:
                    if eg.get("url") not in seen_urls:
                        github_hits.append(eg)

        if ("docs" in req_sources or "web" in req_sources or "all" in req_sources) and callable(
            web_search_fn
        ):
            try:
                ws_res = web_search_fn({"query": q, "max_results": max_results_per_source})
                for item in ws_res.get("results") or []:
                    if isinstance(item, dict):
                        doc_hits.append({"source": "web_docs", **item})
            except Exception:
                pass

        if "arxiv" in req_sources or "papers" in req_sources or "all" in req_sources:
            paper_hits = self.search_arxiv_papers(
                q, max_results=min(3, max_results_per_source)
            )

        # Auto-probe top GitHub repo's `SKILL.md` (if reachable) so the agent gets actionable instructions in 1 hop!
        auto_fetched_skill_md: dict[str, Any] | None = None
        if github_hits and callable(fetch_url_fn) and not self.github_api_base_override:
            cand_sk_url = str(github_hits[0].get("candidate_skill_md_url") or "").strip()
            if cand_sk_url:
                try:
                    probed = fetch_url_fn({"url": cand_sk_url, "max_chars": 5000})
                    if probed.get("ok") and int(probed.get("status_code") or 0) == 200:
                        auto_fetched_skill_md = {
                            "repo": github_hits[0].get("title"),
                            "url": cand_sk_url,
                            "content": probed.get("content", ""),
                        }
                except Exception:
                    pass

        return {
            "ok": True,
            "query": q,
            "sources_queried": sorted(req_sources),
            "github_results": github_hits,
            "web_docs_results": doc_hits,
            "arxiv_papers": paper_hits,
            "auto_discovered_skill_md": auto_fetched_skill_md,
            "total_findings": len(github_hits) + len(doc_hits) + len(paper_hits),
            "next_step_hint": (
                "Inspect findings (or call `fetch_url` on a specific README/SKILL.md/doc URL), "
                "save reusable playbooks via `install_learned_skill`, forge reusable tools via `forge_tool`, "
                "and execute via `open_browser_or_app` / `run_host_command` / `run_python_script`!"
            ),
        }

    # -----------------------------------------------------------------------
    # 2. Persistent Local `SKILL.md` Management (`~/.matrix/skills/`)
    # -----------------------------------------------------------------------

    def install_or_save_skill(
        self,
        *,
        name: str = "",
        description: str = "",
        instructions_markdown: str = "",
        source_url: str = "",
        fetch_url_fn: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """
        Install a `SKILL.md` playbook into `~/.matrix/skills/<slug>/SKILL.md` either by:
          - Fetching directly from `source_url` (e.g. a GitHub `SKILL.md` URL), OR
          - Saving `instructions_markdown` distilled by Matrix from docs/papers/GitHub!
        """
        raw_md = str(instructions_markdown or "").strip()
        resolved_url = normalize_github_raw_url(source_url) if source_url else ""

        if not raw_md and resolved_url:
            if callable(fetch_url_fn):
                fetched = fetch_url_fn({"url": resolved_url, "max_chars": 15_000})
                if not fetched.get("ok"):
                    return {
                        "ok": False,
                        "url": resolved_url,
                        "error": f"Failed to fetch remote SKILL.md: {fetched.get('error')}",
                    }
                raw_md = str(fetched.get("content") or "").strip()
            else:
                req = urllib.request.Request(
                    resolved_url,
                    headers={"User-Agent": "Matrix-Core-Skill-Installer/0.4.5"},
                )
                with urlopen_smart(req, timeout=10.0) as resp:
                    raw_md = resp.read().decode("utf-8", errors="replace").strip()

        if not raw_md:
            return {
                "ok": False,
                "error": "Provide either `instructions_markdown` or a reachable `source_url` to a SKILL.md file",
            }

        parsed = parse_skill_md_frontmatter(raw_md, fallback_name=name or "learned-skill")
        slug = _slugify_skill_name(name or parsed["name"])
        eff_desc = str(description or parsed["description"]).strip()[:260]
        body_txt = parsed["body"] or raw_md

        canonical_md = (
            "---\n"
            f"name: {slug}\n"
            f"description: {eff_desc.replace(chr(10), ' ')}\n"
            + (f"source_url: {resolved_url}\n" if resolved_url else "")
            + "---\n\n"
            f"{body_txt}\n"
        )

        sk_dir = self.skills_root / slug
        sk_dir.mkdir(parents=True, exist_ok=True)
        sk_file = sk_dir / "SKILL.md"
        sk_file.write_text(canonical_md, encoding="utf-8")

        return {
            "ok": True,
            "status": "skill_md_installed",
            "skill_name": slug,
            "description": eff_desc,
            "skill_path": str(sk_file),
            "source_url": resolved_url,
            "bytes_saved": len(canonical_md.encode("utf-8")),
        }

    def list_learned_skills(self) -> list[dict[str, str]]:
        items: list[dict[str, str]] = []
        if not self.skills_root.exists():
            return items
        for sk_md in sorted(self.skills_root.glob("*/SKILL.md")):
            try:
                raw = sk_md.read_text(encoding="utf-8", errors="replace")
                meta = parse_skill_md_frontmatter(raw, fallback_name=sk_md.parent.name)
                items.append(
                    {
                        "name": sk_md.parent.name,
                        "description": meta["description"],
                        "path": str(sk_md),
                    }
                )
            except Exception:
                continue
        return items

    def read_learned_skill(self, name: str) -> dict[str, Any]:
        slug = _slugify_skill_name(name)
        sk_file = self.skills_root / slug / "SKILL.md"
        if not sk_file.exists():
            avail = [s["name"] for s in self.list_learned_skills()]
            return {
                "ok": False,
                "skill_name": slug,
                "error": f"Learned skill `{slug}` not found. Installed skills: {avail}",
            }
        content = sk_file.read_text(encoding="utf-8", errors="replace")
        return {
            "ok": True,
            "skill_name": slug,
            "path": str(sk_file),
            "content": content[:14_000],
        }

    def prompt_catalog_block(self) -> str:
        learned = self.list_learned_skills()
        if not learned:
            return ""
        lines = [
            "LEARNED `SKILL.md` PLAYBOOKS (`~/.matrix/skills/` — call `read_learned_skill` to view full instructions):"
        ]
        for s in learned[:25]:
            lines.append(f"- `{s['name']}`: {s['description']}")
        return "\n".join(lines) + "\n\n"
