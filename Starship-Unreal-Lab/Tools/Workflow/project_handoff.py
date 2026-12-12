"""Read one project checkpoint and the latest independently recorded handoff facts."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from opencode.recall import LAB, MAIN_CLAUDE, SENSITIVE, visible_index


PAGE = LAB / "Docs/开发交接/当前.md"
DESKTOP = LAB / "Automation/WorkRelay/desktop"
START = "<!-- 共享交接开始 -->"
END = "<!-- 共享交接结束 -->"


def checkpoint():
    text = PAGE.read_text(encoding="utf-8-sig")
    if text.count(START) != 1 or text.count(END) != 1 or text.index(END) < text.index(START):
        raise ValueError(f"请修复共享交接段标记，直接核读 {PAGE}")
    section = text.split(START, 1)[1].split(END, 1)[0].strip()
    if not section:
        raise ValueError(f"共享交接段为空，请核读 {PAGE}")
    return section


def excerpt(text, limit):
    visible = " ".join(SENSITIVE.sub("[已隐去]", text).split())
    return visible if len(visible) <= limit else visible[:limit] + "…"


def desktop_work():
    """Use receipts, not a new model call. Keep art submissions and reviews distinct."""
    state = {"paused": (DESKTOP/"PAUSE").exists() or (DESKTOP.parent/"PAUSE").exists()}
    jobs = []
    for path in (DESKTOP/"jobs").glob("ZG-*.json"):
        row = json.loads(path.read_bytes())
        if row.get("session") == MAIN_CLAUDE and row.get("ticket") == path.stem:
            jobs.append(row)
    pending = []
    for row in sorted(jobs, key=lambda job:job["at"], reverse=True):
        phase = row["phase"]
        if phase.startswith("desktop-"):
            pending.append([row["ticket"],phase])
        elif phase in ("complete", "awaiting-player", "needs-review") and row["kind"] not in state:
            state[row["kind"]] = {
                "ticket":row["ticket"], "phase":phase, "at":row["at"],
                "summary":excerpt(row.get("answer") or row.get("reason") or "", 200),
            }
    state["pending"] = pending[::-1]
    return state


def latest_turns(peer):
    """Only public text from the bound project, never a prompt to run the previous task."""
    try:
        index = visible_index(peer)
        with closing(sqlite3.connect(index.as_uri()+"?mode=ro", uri=True, timeout=3)) as db:
            rows = db.execute("select stamp,role,text from turns order by stamp desc limit 3").fetchall()
    except (OSError, sqlite3.Error, ValueError) as exc:
        return {"unavailable": type(exc).__name__}
    return [{"time":stamp,"role":role,"excerpt":excerpt(text,160)} for stamp,role,text in rows]


def current(peer, *, brief=False):
    section = checkpoint()
    if peer not in ("codex","claude"):
        raise ValueError("交接来源仅限本项目的 codex 和 claude")
    revision = hashlib.sha256(section.encode()).hexdigest()[:16]
    history = latest_turns(peer)
    if brief:
        # The per-message check carries a fingerprint, not the previous conversation.
        latest = history[0] if isinstance(history,list) and history else {}
        return {
            "revision": revision,
            "lastPublicTurn": latest.get("time") if isinstance(history,list) else history,
            "peer": peer,
        }
    return {
        "page":"Docs/开发交接/当前.md",
        "revision":revision,
        "desktop":desktop_work(),
        "peer":peer,
        "history":history,
        "checkpoint": section,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--peer", choices=("codex","claude"), required=True)
    print(json.dumps(current(parser.parse_args().peer),ensure_ascii=False,indent=2))
