"""Project-scoped visible history for the development clients and the local MCP server."""
import argparse
from contextlib import closing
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
CLAUDE_INDEX = LAB / "Automation/WorkRelay/desktop/visible.sqlite"


def desktop_turn(row):
    if row.get("sessionId") != MAIN_CLAUDE or not row.get("cwd") or Path(row["cwd"]) != LAB:
        return
    role, msg = row.get("type"), row.get("message") or {}
    if role not in ("user", "assistant") or not row.get("timestamp") or msg.get("role") != role:
        return
    if any(row.get(key) for key in ("isMeta", "isSidechain", "isCompactSummary", "isApiErrorMessage", "isSynthetic")):
        return
    if role == "assistant" and msg.get("stop_reason") not in ("end_turn", "stop_sequence"):
        return
    content = msg.get("content")
    if isinstance(content, list):
        if any(p.get("type") in ("tool_result", "tool_use") for p in content):
            return
        content = "\n".join(p["text"] for p in content if p.get("type") == "text" and p.get("text"))
    if not isinstance(content, str):
        return
    content = content.strip()
    if not content or content.startswith(("<system-reminder", "<local-command", "<command-name", "<task-notification", "[Request interrupted")):
        return
    return row["timestamp"], role, SENSITIVE.sub("[已隐去]", content)


def sync_desktop():
    # This cache stays in the ignored project inbox, outside the legacy WebUI mount.
    project = "".join(c if c.isascii() and c.isalnum() else "-" for c in str(LAB))
    source = Path.home()/".claude/projects"/project/(MAIN_CLAUDE+".jsonl")
    CLAUDE_INDEX.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as stream, closing(sqlite3.connect(CLAUDE_INDEX, timeout=4)) as db, db:
        db.execute("begin immediate")
        db.execute("create table if not exists turns(stamp text,role text,text text,primary key(stamp,role))")
        db.execute("create table if not exists cursor(file_id text primary key, pos integer)")
        stat = source.stat()
        file_id = f"{MAIN_CLAUDE}:{stat.st_ino}"
        row = db.execute("select pos from cursor where file_id=?", (file_id,)).fetchone()
        if row and row[0] <= stat.st_size:
            stream.seek(row[0])
        else:
            db.execute("delete from cursor")
            db.execute("delete from turns")
        pos = stream.tell()
        if pos == stat.st_size:
            return
        for line in stream:
            if not line.endswith(b"\n"):
                break  # The active writer has not committed this record yet.
            pos = stream.tell()
            if turn := desktop_turn(json.loads(line)):
                db.execute("insert or replace into turns values(?,?,?)", turn)
        db.execute("insert or replace into cursor values(?,?)", (file_id,pos))


def visible_index(source, *, include_archives=False):
    if source == "codex":
        sync(archives=include_archives)
        return CACHE/"visible.sqlite"
    if source == "claude":
        sync_desktop()
        return CLAUDE_INDEX
    raise ValueError("项目原话来源限 codex 和 claude")


def read_turn(source, stamp, role, offset=0):
    """Read a located public message in pages; return no filesystem or arbitrary DB access."""
    if source not in ("codex", "claude") or role not in ("user", "assistant") or not isinstance(offset, int) or offset < 0:
        raise ValueError("需要 codex/claude 来源、有效角色与非负偏移")
    path = visible_index(source,include_archives=True)
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True, timeout=4)) as db:
        row = db.execute("select text from turns where stamp=? and role=?", (stamp,role)).fetchone()
    if row is None:
        raise ValueError("绑定的项目对话中没有这条公开消息")
    content = SENSITIVE.sub("[已隐去]", row[0])
    end = min(len(content), offset + 4000)
    return dict(time=stamp, role=role, text=content[offset:end], nextOffset=end if end < len(content) else None)


def recall(source, query, *, before=None, role=None):
    if not isinstance(query,str) or len(query) > 160:
        raise ValueError("检索词最多 160 字")
    if role not in (None, "assistant", "user"):
        raise ValueError("角色限 user 或 assistant")
    if (before or role) and source not in ("codex","claude"):
        raise ValueError("按时间及角色筛选限 codex 和 claude")
    if source == "webui":
        proc = subprocess.run([sys.executable, str(WEBUI/"recall.py"), query],
                              stdout=subprocess.PIPE, check=True, timeout=15)
        return json.loads(proc.stdout.decode("utf-8"))
    if source in ("codex", "claude"):
        path = visible_index(source,include_archives=True)
        sql = """select stamp,role,text from turns where instr(lower(text),lower(?))>0
                 and (? is null or stamp < ?) and (? is null or role = ?)
                 order by stamp desc limit 8"""
        args = (query,before,before,role,role)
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
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=4)) as db:
        rows = db.execute(sql,args).fetchall()
    hits = []
    for stamp,role,text in rows:
        index = max(0,text.casefold().find(query.casefold()))
        hits.append(dict(time=stamp,role=role,text=SENSITIVE.sub("[已隐去]",text[max(0,index-100):index+330])))
    return hits


def contributor_status():
    sys.path.insert(0, str(LAB/"Tools/Workflow/relay"))
    from progress import snapshot
    state = snapshot()
    brief = {who: {k: row[k] for k in ("id", "relay", "state", "evidence", "action", "reason","paused") if k in row}
             for who in ("claude", "desktop", "gemini", "deepseek") if (row := state.get(who))}
    return brief


def serve():
    schema = {"type":"object","properties":{"source":{"type":"string","enum":list(SOURCES)},
              "query":{"type":"string","maxLength":160},"before":{"type":"string"},
              "role":{"type":"string","enum":["user","assistant"]}},"required":["source"],"additionalProperties":False}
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
            result = {"tools":[{"name":"recall_project_history","description":"只查逐光的用户原话和完成答复。空关键词取最近八条。codex 和 claude 可传 role 或 before（上页最早 time）继续往前查。",
                                "inputSchema":schema},
                               {"name":"get_project_handoff","description":"读取本轮项目交接、桌面回执、暂停状态和对方最近公开记录。peer 为要查的对方。",
                                "inputSchema":{"type":"object","properties":{"peer":{"type":"string","enum":["codex","claude"]}},
                                "required":["peer"],"additionalProperties":False}},
                               {"name":"read_project_turn","description":"按检索结果的来源、time 和 role 分页读取项目公开原话；每页 4000 字。",
                                "inputSchema":{"type":"object","properties":{"source":{"type":"string","enum":["codex","claude"]},
                                "time":{"type":"string"},"role":{"type":"string","enum":["user","assistant"]},"offset":{"type":"integer","minimum":0}},
                                "required":["source","time","role"],"additionalProperties":False}},
                               {"name":"get_project_contributor_status",
                                "description":"读取逐光协作者当前工单与交付指纹。不派工。不需要 shell。",
                                "inputSchema":{"type":"object","properties":{},"additionalProperties":False}}]}
        elif method == "tools/call" and req.get("params",{}).get("name") in ("recall_project_history", "read_project_turn", "get_project_handoff","get_project_contributor_status"):
            try:
                args = req["params"].get("arguments",{})
                if req["params"]["name"] == "get_project_contributor_status":
                    payload = contributor_status()
                elif req["params"]["name"] == "get_project_handoff":
                    sys.path.insert(0,str(LAB/"Tools/Workflow"))
                    from project_handoff import current
                    payload = current(args["peer"])
                elif req["params"]["name"] == "read_project_turn":
                    payload = read_turn(args["source"],args["time"],args["role"],args.get("offset",0))
                else:
                    payload = recall(args["source"],args.get("query",""),before=args.get("before"),role=args.get("role"))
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
        parser.add_argument("--time")
        parser.add_argument("--before")
        parser.add_argument("--role", choices=("user","assistant"))
        parser.add_argument("--offset",type=int,default=0)
        a = parser.parse_args()
        payload = read_turn(a.source,a.time,a.role,a.offset) if a.time else recall(a.source,a.query,before=a.before,role=a.role)
        print(json.dumps(payload,ensure_ascii=False))
