"""Keep only the visible user text and final answers of the bound project chat."""
from contextlib import closing
import json
import re
import sqlite3
import subprocess
from pathlib import Path

LAB = Path(__file__).resolve().parents[3]
CACHE = LAB.parent / ".cache" / "zhuguang-context"
THREAD = "01a147cd-16e2-7792-aa7f-c2d6f0243b2b"
NON_PLAYER = (
    "<environment_context>", "# AGENTS.md instructions", "<subagent_", "<turn_aborted>",
    "<permissions instructions>", "<system", "<developer", "<INSTRUCTIONS>", "<user_instructions>",
    "<codex_internal_context", "<external_codex_apps_", "<heartbeat>", "<runtime_environment>",
)
SENSITIVE = re.compile(r"(?i)\b(?:sk-|gh[pousr]_|github_pat_|AIza|Bearer\s+)[A-Za-z0-9_./+=-]{12,}|(?i:(?:api[_ -]?key|password|access[_ -]?token|密钥|密码))\s*[:=：]\s*[\"']?[^\s\"']{8,}")


def player_text(text):
    return bool(text.strip()) and not text.lstrip().startswith(NON_PLAYER)


def public_text(prefix):
    # Read the first text field independently of large screenshot attachments.
    head = prefix[:800]
    if b'"type":"response_item"' not in head or b'"type":"message"' not in head:
        return
    if prefix.endswith(b"\n"):
        event = json.loads(prefix)
        payload = event.get("payload", {})
        if event.get("type") != "response_item" or payload.get("type") != "message":
            return
        role = payload.get("role")
        if role == "user":
            kind = "input_text"
        elif role == "assistant" and payload.get("phase") == "final_answer":
            kind = "output_text"
        else:
            return
        value = "\n".join(p["text"] for p in payload.get("content", []) if p.get("type") == kind)
    elif b'"role":"user"' in head and b'"payload":{"type":"message"' in head:
        key = b'"type":"input_text","text":'
        if key not in head:
            return
        try:
            value = json.JSONDecoder().raw_decode(prefix.split(key, 1)[1].decode("utf-8", "ignore").lstrip())[0]
        except ValueError:
            return
        role = "user"
    else:
        return
    if not isinstance(value, str) or not player_text(value):
        return
    date = re.search(rb'"timestamp"\s*:\s*"([^"]+)"', head)
    if date:
        return date[1].decode(), role, SENSITIVE.sub("[已隐去]", value)


def sync(archives=False):
    CACHE.mkdir(parents=True, exist_ok=True)
    sources = sorted((Path.home()/".codex/sessions").glob("*/*/*/rollout-*-" + THREAD + "*"))
    if not sources:
        raise FileNotFoundError("未找到绑定的逐光 Codex 对话")
    with closing(sqlite3.connect(CACHE/"visible.sqlite", timeout=60)) as db, db:
        db.execute("create table if not exists turns(stamp text, role text, text text, primary key(stamp,role))")
        db.execute("create table if not exists visible_cursors(name text primary key, pos integer)")
        if db.execute("pragma user_version").fetchone()[0] < 1:
            # Older local indexes included automatic context packets as player utterances.
            # Filter only the derived cache. Never edit or duplicate the source transcript.
            db.create_function("is_player_text", 1, player_text)
            db.execute("delete from turns where role='user' and not is_player_text(text)")
            db.execute("pragma user_version=1")
            db.commit()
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
                proc = subprocess.Popen([r"C:\Program Files\7-Zip\7z.exe","x","-so",str(source)],
                                        stdout=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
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
