"""Keep only the visible user text and final answers of the bound project chat."""
import json
import re
import sqlite3
import subprocess
from pathlib import Path

LAB = Path(__file__).resolve().parents[3]
CACHE = LAB.parent / ".cache" / "zhuguang-context"
THREAD = "01a147cd-16e2-7792-aa7f-c2d6f0243b2b"
SENSITIVE = re.compile(r"(?i)\b(?:sk-|gh[pousr]_|github_pat_|AIza|Bearer\s+)[A-Za-z0-9_./+=-]{12,}|(?i:(?:api[_ -]?key|password|access[_ -]?token|密钥|密码))\s*[:=：]\s*[\"']?[^\s\"']{8,}")


def public_text(prefix):
    # Read the first text field independently of large screenshot attachments.
    head = prefix[:800]
    if b'"type":"response_item"' in head and b'"role":"user"' in head and b'"type":"message"' in head:
        key = b'"type":"input_text","text":'
        if key not in head:
            return
        try:
            value = json.JSONDecoder().raw_decode(prefix.split(key, 1)[1].decode("utf-8", "ignore").lstrip())[0]
        except ValueError:
            return
        role = "user"
    elif b'"type":"response_item"' in head and b'"role":"assistant"' in head and b'"type":"message"' in head:
        try:
            payload = json.loads(prefix)["payload"]
        except ValueError:
            return
        if payload.get("phase") != "final_answer":
            return
        value = "\n".join(p["text"] for p in payload.get("content", []) if p.get("type") == "output_text")
        role = "assistant"
    else:
        return
    if not isinstance(value, str) or not value.strip() or value.lstrip().startswith(("<environment_context>", "# AGENTS.md instructions", "<subagent_", "<turn_aborted>", "<permissions instructions>", "<system", "<developer", "<INSTRUCTIONS>", "<user_instructions>")):
        return
    date = re.search(rb'"timestamp"\s*:\s*"([^"]+)"', head)
    if date:
        return date[1].decode(), role, SENSITIVE.sub("[已隐去]", value)


def sync(archives=False):
    CACHE.mkdir(parents=True, exist_ok=True)
    sources = sorted((Path.home()/".codex/sessions").glob("*/*/*/rollout-*-" + THREAD + "*"))
    if not sources:
        raise FileNotFoundError("未找到绑定的逐光 Codex 对话")
    with sqlite3.connect(CACHE/"visible.sqlite", timeout=60) as db:
        db.execute("create table if not exists turns(stamp text, role text, text text, primary key(stamp,role))")
        db.execute("create table if not exists visible_cursors(name text primary key, pos integer)")
        for source in sources:
            packed = source.name.endswith(".jsonl.zst")
            if not (packed and archives or source.suffix == ".jsonl"):
                continue
            db.execute("begin immediate")
            row = db.execute("select pos from visible_cursors where name=?",(source.name,)).fetchone()
            pos = row[0] if row else 0
            if pos == source.stat().st_size:
                db.commit()
                continue
            proc = None
            if packed:
                proc = subprocess.Popen([r"C:\Program Files\7-Zip\7z.exe","x","-so",str(source)],stdout=subprocess.PIPE)
                stream = proc.stdout
            else:
                stream = source.open("rb")
                if pos > source.stat().st_size:
                    pos = 0
                stream.seek(pos)
            with stream:
                while True:
                    prefix = stream.readline(128*1024)
                    if not prefix:
                        break
                    last = prefix
                    while last and not last.endswith(b"\n"):
                        last = stream.readline(1024*1024)
                    if not last:
                        break
                    turn = public_text(prefix)
                    if turn:
                        db.execute("insert or replace into turns values(?,?,?)",turn)
                    if not packed:
                        pos = stream.tell()
            if proc and proc.wait() != 0:
                raise RuntimeError("读取逐光压缩对话失败")
            db.execute("insert or replace into visible_cursors values(?,?)",(source.name,source.stat().st_size if packed else pos))
            db.commit()
        return db.execute("select role,count(*) from turns group by role").fetchall()


if __name__ == "__main__":
    import sys
    print(sync("--archives" in sys.argv))
