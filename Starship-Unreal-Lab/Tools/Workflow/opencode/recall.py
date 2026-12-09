"""Look up visible history for this project from either development client."""
import argparse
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


def recall(source, query):
    if len(query) > 160:
        raise ValueError("检索词最多 160 字")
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
        raise ValueError("来源为 codex、opencode 或 webui")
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
    manuscripts = state["schoolManuscripts"]
    digest = hashlib.sha256(json.dumps(manuscripts, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    brief["schoolManuscriptIndex"] = {"titles": len(manuscripts), "sha256": digest}
    if include_manuscripts:
        brief["schoolManuscripts"] = manuscripts
    return brief


def serve():
    schema = {"type":"object","properties":{"source":{"type":"string","enum":["codex","opencode","webui"]},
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
        parser.add_argument("source",choices=("codex","opencode","webui"))
        parser.add_argument("query",nargs="?",default="")
        a = parser.parse_args()
        print(json.dumps(recall(a.source,a.query),ensure_ascii=False))
