"""Load the same two user-maintained instruction files for local Claude Code."""
import json
from pathlib import Path


if __name__ == "__main__":
    workspace = Path(__file__).resolve().parents[3]
    documents = [Path.home() / ".codex/AGENTS.md", workspace / "AGENTS.md"]
    context = "\n\n".join(f"{doc}\n{doc.read_text(encoding='utf-8-sig')}" for doc in documents)
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "SessionStart", "additionalContext": context
    }}, ensure_ascii=False))
