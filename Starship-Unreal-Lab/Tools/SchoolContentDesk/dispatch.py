"""Service one school desk tick. Windows task runs as the signed-in user."""
from contextlib import contextmanager
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile

from issue import QUEUE, school_availability


def store(path, data):
    raw = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
    if path.is_file() and path.read_bytes() == raw:
        return
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        f.write(raw)
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


@contextmanager
def exclusive(path):
    with path.open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            yield False
        else:
            try:
                yield True
            finally:
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def verify(brief, revision, final):
    job = json.loads(brief.read_bytes())
    doc = json.loads(final.read_bytes())
    fields = {f["key"]: f["maxChars"] for f in job["fields"]}
    entries = doc["entries"]
    keys = [entry["key"] for entry in entries]
    digest = sha256(json.dumps(entries, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    if (job["id"] != brief.stem or doc["id"] != job["id"] or doc["revision"] != revision
            or digest != doc["contentSha256"] or len(keys) != len(set(keys)) or set(keys) != set(fields)):
        raise ValueError("交稿的编号、版本、正文指纹或条目不匹配")
    for entry in entries:
        text = entry["text"]
        if not isinstance(text, str) or not text.strip() or len(text) > fields[entry["key"]]:
            raise ValueError(f"条目正文不合格 {entry['key']}")
    return {"state": "已核对，待内容审阅", "revision": revision, "contentSha256": digest,
            "chars": {e["key"]: len(e["text"]) for e in entries}}


def tick(queue=QUEUE, sender=None):
    # Retired by the player. A stale task must never read, reserve or send a live order.
    if Path(queue).resolve()==Path(QUEUE).resolve():
        return "retired"
    desk = queue.parent
    journal = desk / "后台派工"
    journal.mkdir(exist_ok=True)
    with exclusive(journal / "dispatch.lock") as held:
        if not held:
            return "another tick is active"
        pending = []
        for brief in sorted(queue.glob("*.json")):
            revision = sha256(brief.read_bytes()).hexdigest()
            stem = f"{brief.stem}.{revision}"
            final = desk / "待审" / stem / "文稿.json"
            intent = journal / (stem + ".intent")
            receipt = journal / (stem + ".json")
            if final.is_file():
                if intent.is_file():
                    # Manuscripts are immutable once filed; recheck a replaced file.
                    stamp = final.stat()
                    version = [stamp.st_size, stamp.st_mtime_ns]
                    prior = json.loads(receipt.read_bytes()) if receipt.is_file() else {}
                    if prior.get("fileVersion") != version:
                        try:
                            result = verify(brief, revision, final)
                        except (ValueError, KeyError, TypeError) as exc:
                            result = {"state": "交稿校验失败", "revision": revision, "problem": str(exc)}
                        store(receipt, {**result, "fileVersion": version})
                continue
            pending.append((brief.stem, revision, intent, receipt))
        if not pending:
            return "queue clear"
        order, revision, intent, receipt = pending[0]
        if intent.exists():
            return f"{order} awaiting delivery; reserved against replay"
        if sender is None:
            availability = school_availability()
            if availability["state"] == "不可用":
                return availability["reason"]
            ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
            run = subprocess.run([str(ps), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                                  "-File", str(Path(__file__).with_name("Send-SchoolOrder.ps1")),
                                  "-Order", order, "-Revision", revision],
                                 capture_output=True, encoding="utf-8", errors="replace", timeout=50,
                                 creationflags=subprocess.CREATE_NO_WINDOW)
            state = (run.stdout if run.returncode in (0, 3, 4) else run.stderr).strip()[:500]
        else:
            state = sender(order, revision, intent)
        store(receipt, {"revision": revision, "state": state})
        return f"{order} {state}"


if __name__ == "__main__":
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8")
    outcome = tick()
    if sys.stdout:
        print(outcome)

