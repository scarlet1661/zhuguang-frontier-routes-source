"""Look up visible history for this project from either development client."""
import argparse
from collections import deque
import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[3]
WEBUI = LAB / "Tools/Workflow/webui"
sys.path.insert(0, str(WEBUI))
from history import CACHE, SENSITIVE, sync

SOURCES = ("codex", "opencode", "webui", "claude")
MAIN_CLAUDE = "ddc05744-9e06-4105-9b13-4ff6d34dcd4b"


def claude_history(query):
    # The desktop transcript is the continuing copy. The relay profile only contains the initial handoff.
    matches = list((Path.home()/".claude/projects").glob(f"*/{MAIN_CLAUDE}.jsonl"))
    if len(matches) != 1:
        raise ValueError("桌面主开发记录缺失或不唯一")
    hits = deque(maxlen=8)
    with matches[0].open(encoding="utf-8") as stream:
        for line in stream:
            if not line.endswith("\n"):  # The active writer may still be finishing a record.
                continue
            row = json.loads(line)
            if row.get("sessionId") != MAIN_CLAUDE or row.get("cwd") is None or Path(row["cwd"]) != LAB:
                continue
            role, msg = row.get("type"), row.get("message") or {}
            if role not in ("user", "assistant") or row.get("isMeta") or row.get("isSidechain") or row.get("isCompactSummary"):
                continue
            if msg.get("role") != role or role == "assistant" and msg.get("stop_reason") != "end_turn":
                continue
            content = msg.get("content")
            if isinstance(content, list):
                if role == "user" and any(part.get("type") == "tool_result" for part in content):
                    continue
                content = "\n".join(p["text"] for p in content if p.get("type") == "text" and p.get("text"))
            if not isinstance(content, str):
                continue
            content = content.strip()
            if not content or content.startswith(("<system-reminder", "<local-command", "<command-name", "<task-notification")):
                continue
            content = SENSITIVE.sub("[已隐去]", content)
            pos = content.casefold().find(query.casefold())
            if pos >= 0:
                hits.append(dict(time=row.get("timestamp"), role=role, text=content[max(0,pos-100):pos+330]))
    return list(reversed(hits))


def recall(source, query):
    if len(query) > 160:
        raise ValueError("检索词最多 160 字")
    if source == "claude":
        return claude_history(query)
    if source == "webui":
        proc = subprocess.run([sys.executable, str(WEBUI/"recall.py"), query],
                              stdout=subprocess.PIPE, check=True, timeout=15)
        return json.loads(proc.stdout.decode("utf-8"))
    if source == "codex":
        sync()
        path = CACHE/"visible.sqlite"
        sql = """select stamp,role,text from turns where instr(lower(text),lower(?))>0
                 order by stamp desc limit 8"""
        args = (query,)
    elif source == "opencode":
        path = Path.home()/".local/share/opencode/opencode.db"
        sql = """with visible as (
          select m.time_created stamp, m.type role, json_extract(m.data,'$.text') text
          from session_message m join session_v2 s on s.id=m.session_id
          where s.directory=? collate nocase and m.type='user'
          union all
          select p.time_created, m.type, json_extract(p.data,'$.text')
          from session_part p join session_message m on m.id=p.message_id and m.session_id=p.session_id
          join session_v2 s on s.id=p.session_id
          where s.directory=? collate nocase and m.type='assistant' and p.type='text'
          and json_extract(m.data,'$.finish')='stop')
          select stamp,role,text from visible where instr(lower(text),lower(?))>0
          order by stamp desc limit 8"""
        args = (LAB.as_posix(),LAB.as_posix(),query)
    else:
        raise ValueError("来源为 " + "、".join(SOURCES))
    with sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=4) as db:
        rows = db.execute(sql,args).fetchall()
    hits = []
    for stamp,role,text in rows:
        index = max(0,text.casefold().find(query.casefold()))
        hits.append(dict(time=stamp,role=role,text=SENSITIVE.sub("[已隐去]",text[max(0,index-100):index+330])))
    return hits


def contributor_status(include_manuscripts=False):
    sys.path.insert(0, str(LAB/"Tools/Workflow/relay"))
    from progress import snapshot
    state = snapshot()
    brief = {who: {k: row[k] for k in ("id", "relay", "state", "evidence", "action", "reason") if k in row}
             for who in ("claude", "gemini", "deepseek") if (row := state.get(who))}
    brief["school"] = state["school"]
    brief["schoolAvailability"] = state["schoolAvailability"]
    manuscripts = state["schoolManuscripts"]
    digest = hashlib.sha256(json.dumps(manuscripts, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    brief["schoolManuscriptIndex"] = {"titles": len(manuscripts), "sha256": digest}
    if include_manuscripts:
        brief["schoolManuscripts"] = manuscripts
    return brief


def serve():
    schema = {"type":"object","properties":{"source":{"type":"string","enum":list(SOURCES)},
              "query":{"type":"string","maxLength":160}},"required":["source"],"additionalProperties":False}
    for line in sys.stdin.buffer:
        req = json.loads(line)
        if "id" not in req:
            continue
        result = {}
        reply = {"jsonrpc":"2.0","id":req["id"]}
        method = req.get("method")
        if method == "initialize":
            result = {"protocolVersion":"2025-06-18","serverInfo":{"name":"zhuguang-history","version":"1"},
                      "capabilities":{"tools":{}}}
        elif method == "tools/list":
            result = {"tools":[{"name":"recall_project_history","description":"只查逐光的用户原话和完成答复。空关键词取最近八条。",
                                "inputSchema":schema},
                               {"name":"get_project_contributor_status",
                                "description":"读取逐光协作者当前工单、学校文稿审稿状态与交付指纹。不派工。不需要 shell。",
                                "inputSchema":{"type":"object","properties":{"includeManuscripts":{"type":"boolean","description":"需要核对自由稿变动时列出逐稿指纹。"}},"additionalProperties":False}}]}
        elif method == "tools/call" and req.get("params",{}).get("name") in ("recall_project_history", "get_project_contributor_status"):
            try:
                args = req["params"].get("arguments",{})
                if req["params"]["name"] == "get_project_contributor_status":
                    payload = contributor_status(args.get("includeManuscripts") is True)
                else:
                    payload = recall(args["source"],args.get("query",""))
                value = json.dumps(payload,ensure_ascii=False)
                result = {"content":[{"type":"text","text":value}]}
            except (KeyError,TypeError,ValueError,OSError,sqlite3.Error,subprocess.SubprocessError) as exc:
                result = {"isError":True,"content":[{"type":"text","text":str(exc)}]}
        elif method != "ping":
            reply["error"] = {"code":-32601,"message":"Method not found"}
        if "error" not in reply:
            reply["result"] = result
        print(json.dumps(reply,ensure_ascii=True),flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--mcp"]:
        serve()
    else:
        parser = argparse.ArgumentParser()
        parser.add_argument("source",choices=SOURCES)
        parser.add_argument("query",nargs="?",default="")
        a = parser.parse_args()
        print(json.dumps(recall(a.source,a.query),ensure_ascii=False))
