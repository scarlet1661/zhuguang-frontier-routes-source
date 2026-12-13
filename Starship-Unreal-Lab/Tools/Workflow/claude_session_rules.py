"""Serve bounded project context to the local Claude Code desktop session."""
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from project_handoff import LAB, MAIN_CLAUDE, DESKTOP, current, checkpoint

GLOBAL = Path.home()/".codex/AGENTS.md"
PROJECT = LAB.parent/"AGENTS.md"
RULES = (GLOBAL, PROJECT, LAB/"AGENTS.md", LAB/"CLAUDE.md", LAB/"Docs/用户长期约定与设计意向.md")
SEEN = DESKTOP/"context-revisions.json"


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def load_rules(path):
    text = path.read_text(encoding="utf-8-sig")
    if len(text) > 9000:
        return f"规则原文较长，先用 Read 阅读 {path}。"
    return f"{path}\n{text}"


def changes(starting):
    # A resume/compaction needs the full checkpoint, even if no files changed.
    previous = {} if starting or not SEEN.exists() else json.loads(SEEN.read_bytes())
    state = current("codex")
    rules = {str(p):digest(p.read_text(encoding="utf-8-sig")) for p in RULES}
    parts = []
    if not starting:
        changed = [name for name,sha in rules.items() if previous.get("rules",{}).get(name) != sha]
        if changed:
            parts.append("规则有更新，按原件核读：" + "、".join(changed))
    if state["revision"] != previous.get("revision"):
        section = state["checkpoint"]
        if len(section) > 3500:
            section = section[:1800] + "\n共享段较长，继续读取当前.md原文。"
        parts.append("Docs/开发交接/当前.md\n" + section)
    revisions = {"rules":rules,"revision":state["revision"]}
    for key,label in (("desktop","桌面派工与作者回执"),("history","Codex 最近公开对话")):
        value = json.dumps(state[key], ensure_ascii=False)
        revisions[key] = digest(value)
        if revisions[key] != previous.get(key):
            if len(value) > 1800:
                value = value[:1600] + "… 详见 Tools/Workflow/project_handoff.py --peer codex"
            parts.append(f"{label}（历史资料，按本轮要求执行）\n{value}")
    if revisions != previous:
        SEEN.parent.mkdir(parents=True, exist_ok=True)
        tmp = SEEN.with_suffix(f".{os.getpid()}.tmp")
        try:
            tmp.write_text(json.dumps(revisions), encoding="utf-8")
            tmp.replace(SEEN)
        finally:
            tmp.unlink(missing_ok=True)
    return "\n\n".join(parts)


def project_start(update):
    # Keep the mandatory block whole even when the global project page or
    # handoff grows past the normal excerpt threshold.
    from first_haul_context import read_stage
    stage = read_stage(LAB)
    prefix = f"{PROJECT} 当前阶段原文。另读该文件常驻约定、主工程 AGENTS.md 和交接页顶部。\n{stage}\n\n"
    if len(prefix) > 9600:
        raise ValueError("当前阶段原文超出会话入口预算")
    if len(prefix) + len(update) > 9600:
        room = 9600 - len(prefix)
        notice = "\n交接有后续，请续读 Docs/开发交接/当前.md。"
        update = update[:room-len(notice)] + notice if room >= len(notice) else ""
    return prefix + update


def run(event, mode):
    start = mode != "--changes"
    if mode == "--global":
        return load_rules(GLOBAL)
    if event.get("session_id") != MAIN_CLAUDE:
        return project_start(checkpoint()) if start else ""
    if os.environ.get("CLAUDE_CODE_MESSAGING_SOCKET"):
        sys.path.insert(0,str(HERE/"relay"))
        import desktop_inbox as inbox
        if inbox.orders.desktop_only():
            try:
                inbox.start()
            except (ValueError,OSError,KeyError) as exc:
                inbox.w.write(inbox.BOX/"startup.json",dict(at=inbox.w.stamp(),error=type(exc).__name__))
    update = changes(start)
    return project_start(update) if start else update


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv)>1 else "--project"
    event = json.loads(sys.stdin.read() or "{}") if not sys.stdin.isatty() else {}
    event_name = "UserPromptSubmit" if mode == "--changes" else "SessionStart"
    try:
        context = run(event, mode)
    except (OSError, ValueError) as exc:
        context = f"交接载入异常（{type(exc).__name__}），先读全局与项目 AGENTS.md 和 Docs/开发交接/当前.md。"
    if len(context) > 9600:
        context = "请先完整读取 " + str(PROJECT) + " 和 Docs/开发交接/当前.md。\n" + context[-4500:]
    if context:
        print(json.dumps({"hookSpecificOutput":{"hookEventName":event_name,"additionalContext":context}},ensure_ascii=False))
