"""claude_call.py - one clean, tool-less `claude -p` call = one agent that is born and dies.

Every call gets a fresh context window: no tools, no MCP, no settings, no CLAUDE.md,
no saved session. Returns text + token usage + cost.
"""
import json
import re
import shutil
import subprocess
import time

CLAUDE = shutil.which("claude") or "claude"


def call(system_prompt: str, text: str, model: str, retries: int = 3) -> dict:
    cmd = [CLAUDE, "-p", "--model", model, "--system-prompt", system_prompt,
           "--output-format", "json", "--tools", "", "--strict-mcp-config",
           "--setting-sources", "", "--no-session-persistence"]
    last = ""
    for attempt in range(retries):
        t0 = time.time()
        p = subprocess.run(cmd, input=text, capture_output=True, text=True,
                           encoding="utf-8", timeout=300)
        try:
            out = json.loads(p.stdout)
        except json.JSONDecodeError:
            last = (p.stderr or p.stdout)[:300]
            time.sleep(5 * (attempt + 1))
            continue
        if out.get("is_error"):
            last = str(out.get("result"))[:300]
            time.sleep(5 * (attempt + 1))
            continue
        u = out.get("usage", {})
        return {
            "text": (out.get("result") or "").strip(),
            "input_tokens": u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
            + u.get("cache_read_input_tokens", 0),
            "output_tokens": u.get("output_tokens", 0),
            "cost_usd": out.get("total_cost_usd", 0.0),
            "seconds": round(time.time() - t0, 2),
        }
    raise RuntimeError(f"claude call failed: {last}")


def first_json(text: str) -> dict:
    """Extract the first {...} object from a reply (the judge sometimes adds words)."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError(f"no JSON in: {text[:200]}")
    return json.loads(m.group(0))
