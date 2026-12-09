"""Local, scoped text workspace for the project's Open WebUI tool."""
import ast
import hashlib
import hmac
import json
import os
import tempfile
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path, PureWindowsPath

ROOT = Path("/project")
TYPES = {"runtime": {".h", ".cpp", ".cs", ".inl"}, "server": {".py"},
         "helm": {".py", ".inl", ".md"}, "freight": {".py", ".h", ".inc"},
         "handoff": {".md"}, "guide": {".md", ".json"},
         "docs": {".md",".json"}, "art-handoffs": {".json",".md"}}
READ_ONLY = {"guide","docs","art-handoffs"}
MAX_SIZE = 2 * 1024 * 1024


def context():
    handoff = (ROOT/"handoff/当前.md").read_text(encoding="utf-8-sig")
    rules = (ROOT/"guide/rules.md").read_text(encoding="utf-8-sig")
    status = Path("/context/status.json")
    return {"handoff": handoff[:5000], "workspace_rules": rules[:6500],
            "last_contributor_snapshot": json.loads(status.read_text("utf-8")) if status.is_file() else None,
            "rules": ["guide/global.md","guide/rules.md","guide/unreal.md","guide/interior.md","guide/preferences.md"],
            "sources": sorted(p.name for p in (ROOT/"guide").iterdir())}


def lookup(query, source):
    query = query.strip().casefold()
    if len(query) > 120 or not query and source != "codex":
        raise ValueError("文档检索需要关键词，最长 120 字")
    if source == "codex":
        with sqlite3.connect("file:/context/visible.sqlite?mode=ro", uri=True) as db:
            rows = db.execute("select stamp,role,text from turns where instr(lower(text),?)>0 order by stamp desc limit 8",(query,))
            results = []
            for stamp,role,text in rows:
                index = text.casefold().find(query)
                results.append(dict(time=stamp,role=role,excerpt=text[max(0,index-90):index+280]))
            return results
    if source != "guide":
        raise ValueError("来源可选 codex 或 guide")
    results = []
    for path in sorted((ROOT/"guide").glob("*.md")):
        with path.open(encoding="utf-8-sig") as f:
            for number,line in enumerate(f,1):
                index = line.casefold().find(query)
                if index >= 0:
                    results.append(dict(path="guide/"+path.name,line=number,excerpt=line[max(0,index-65):index+160].strip()))
                    break
    return results


def location(name, directory=False):
    parts = name.split("/")
    if parts[0] not in TYPES or any(not s or s.startswith(".") or
            s.endswith((" ", ".")) or PureWindowsPath(s).is_reserved() or
            any(ord(c) < 32 or c in '<>:"|?*\\' for c in s) for s in parts):
        raise ValueError("工程路径无效")
    path = ROOT.joinpath(*parts)
    if path.resolve() != path or not directory and path.suffix.lower() not in TYPES[parts[0]]:
        raise ValueError("选择工程目录中的文本文件")
    return path


def run(action, args):
    if action == "context":
        return context()
    if action == "search":
        return lookup(args["query"],args["source"])
    if action == "list":
        if not args["path"]:
            return sorted(TYPES)
        path = location(args["path"], True)
        return sorted(p.name + ("/" if p.is_dir() else "") for p in path.iterdir()
                      if not p.name.startswith((".", "__")) and not p.is_symlink()
                      and (p.is_dir() or p.suffix.lower() in TYPES[args["path"].split("/")[0]]))
    path = location(args["path"])
    scope = args["path"].split("/")[0]
    if path.exists() and (not path.is_file() or path.stat().st_size > (8*MAX_SIZE if action == "read" and scope in READ_ONLY else MAX_SIZE)):
        raise ValueError("文件大小或类型不适合文本工具")
    previous = path.read_bytes() if path.is_file() else None
    digest = hashlib.sha256(previous).hexdigest() if previous is not None else "new"
    if action == "read":
        if previous is None:
            raise FileNotFoundError(args["path"])
        lines = previous.decode("utf-8-sig").splitlines()
        start = max(1, int(args.get("start", 1)))
        return dict(sha256=digest, total_lines=len(lines), start=start,
                    text="\n".join(lines[start-1:start-1+min(200,max(1,int(args.get("count",100))))]))
    if action != "edit" or scope in READ_ONLY:
        raise ValueError("操作不适用于这个路径")
    if not hmac.compare_digest(args["expected"], digest):
        raise ValueError("文件版本已变化，请重读")
    old, new = args["old"], args["new"]
    if previous is None:
        if old or not new:
            raise ValueError("创建时 old 为空，new 为完整内容")
        data = new.encode()
    else:
        if not old:
            raise ValueError("修改时必须给出唯一的已有片段")
        eol = "\r\n" if b"\r\n" in previous else "\n"
        def encode(value):
            return value.replace("\r\n", "\n").replace("\n", eol).encode()
        match = encode(old)
        if previous.count(match) != 1:
            raise ValueError("已有片段需要唯一匹配")
        data = previous.replace(match, encode(new), 1)
    if len(data) > MAX_SIZE:
        raise ValueError("文本过大")
    if path.suffix == ".py":
        ast.parse(data.decode("utf-8-sig"))
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
        tmp = Path(output.name)
        try:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        except BaseException:
            output.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        if previous is None:
            os.link(tmp, path)
        else:
            if path.read_bytes() != previous:
                raise ValueError("写入前文件已更新，请重读")
            os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return {"saved":args["path"], "sha256":hashlib.sha256(data).hexdigest()}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if not hmac.compare_digest(self.headers.get("Authorization",""), "Bearer "+TOKEN):
            self.send_error(403)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_SIZE*2:
                raise ValueError("请求大小无效")
            result = run(self.path.lstrip("/"), json.loads(self.rfile.read(length)))
            status = 200
        except (ValueError, OSError, KeyError, SyntaxError, TypeError) as exc:
            result, status = {"error": str(exc)}, 400
        data = json.dumps(result, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    TOKEN = Path("/run/zg-key").read_text().strip()
    HTTPServer(("0.0.0.0", 8104), Handler).serve_forever()
