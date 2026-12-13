"""Read the two project instruction files only. No chat, state, relay or network access."""
import hashlib
import json
from pathlib import Path
import re
import sys

LAB = Path(__file__).resolve().parents[2]
BEGIN = "<!-- K01-FIRST-HAUL-20261213 BEGIN -->"
END = "<!-- K01-FIRST-HAUL-20261213 END -->"
SOURCES = {"startup", "compact", "resume", "clear", "fork"}


def section(path):
    if path.resolve(strict=True) != path:
        raise ValueError(f"请先核对规则文件路径 {path}")
    text = path.read_text(encoding="utf-8-sig")
    if text.count(BEGIN) != 1 or text.count(END) != 1 or text.index(END) <= text.index(BEGIN):
        raise ValueError(f"阶段标记缺失、重复或顺序不正确，请核对 {path}")
    return text.split(BEGIN, 1)[1].split(END, 1)[0].strip()


def read_stage(lab=LAB):
    if "../AGENTS.md" not in section(lab / "AGENTS.md"):
        raise ValueError("主工程 AGENTS.md 缺少工作区入口")
    text = section(lab.parent / "AGENTS.md")
    rules, marker, review = text.partition("### 玩家指定完整保留的七节复盘")
    if not marker or re.findall(r"^## ([一二三四五六七])、", review, re.M) != list("一二三四五六七"):
        raise ValueError("请核对根 AGENTS.md 的七节复盘")
    numbers = re.findall(r"^(\d+)[.] \*\*.+?\*\*", rules, re.M)
    if numbers != [str(n) for n in range(1, 15)]:
        raise ValueError("请核对根 AGENTS.md 的第 1–14 条和试玩反馈")
    return text


def summary(lab):
    text = read_stage(lab)
    return {"source": "../AGENTS.md", "sha256": hashlib.sha256(text.encode()).hexdigest(),
            "read": re.findall(r"^\d+[.] \*\*(.+?)\*\*", text, re.M),
            "onResume": "只看到摘要时，先在主工程执行 C:/Users/A/AppData/Local/Programs/Python/Python313/python.exe -I -S -B -X utf8 Tools/Workflow/first_haul_context.py --read"}


def start_context(event, lab=LAB):
    if event.get("hook_event_name") != "SessionStart" or event.get("source") not in SOURCES:
        return {}
    cwd = Path(event.get("cwd") or Path.cwd())
    if not cwd.is_absolute() or not cwd.resolve().is_relative_to(lab.parent):
        return {}
    result = {}
    try:
        text = read_stage(lab)
        context = "《逐光》根 AGENTS.md 当前阶段全文，按用户最新指示接续。\n" + text
    except (ValueError, OSError) as exc:
        context = f"《逐光》阶段规则加载失败（{exc}）。先核读两级 AGENTS.md 和开发交接，别沿用过期摘要。"
        result["systemMessage"] = context
    result["hookSpecificOutput"] = {"hookEventName": "SessionStart", "additionalContext": context}
    return result


if __name__ == "__main__":
    if sys.argv[1:] == ["--read"]:
        print(read_stage())
    elif sys.argv[1:] == ["--session-start"]:
        print(json.dumps(start_context(json.load(sys.stdin)), ensure_ascii=False))
    else:
        raise SystemExit("first_haul_context.py --read | --session-start")
