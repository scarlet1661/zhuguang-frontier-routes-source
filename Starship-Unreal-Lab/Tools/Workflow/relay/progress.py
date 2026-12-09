"""Read the project's contributor status without scheduling new model work."""
import json
from pathlib import Path
import subprocess
import sys

import orders

sys.path.insert(0, str(orders.w.LAB / "Tools/SchoolContentDesk"))
from issue import desk_status, manuscript_status, school_availability


def follow_up(phase, approved):
    if phase == "complete":
        return "本批已交齐。核对验收及是否已续派；有值得做的下一批就派并确认收到"
    if phase == "needs-review":
        return "本单中断或交付不齐。核对原因与现存成果，续办缺项"
    if phase in ("issued", "ready"):
        return "已入队，核实作者收到" if approved else "仅有任务单，尚未投递"
    if phase == "sending":
        return "核对原会话是否实际开始；中断时从已有产物恢复"
    if phase == "awaiting-player":
        return "已交选项，向玩家展示"
    return ""


def deepseek_status():
    consult = orders.w.LAB / "Automation/Evidence/DeepSeek/latest-consult.json"
    if not consult.is_file():
        return {"state": "no-orders"}
    row = orders.w.read(consult)
    if row.get("state") != "running":
        return row
    # The offline status entry verifies the saved process identity after an interrupted dispatch.
    cli = orders.w.LAB / "Tools/Invoke-DeepSeekReview.ps1"
    result = subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-File", str(cli), "-Action", "Status"],
                            capture_output=True, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    return json.loads(result.stdout)


def snapshot():
    live = {}
    # Direct dispatch stages an approved brief without writing a copy into issued/.
    # The queue is the authoritative version when a brief exists in both locations.
    candidates = {p.name: p for folder in (orders.w.OUT / "issued", orders.INBOX)
                  for p in folder.glob("ZG-*.json")}
    briefs = sorted(candidates.values(), key=lambda p: (p.stat().st_mtime_ns, p.name), reverse=True)
    for brief in briefs:
        job = orders.w.read(brief)
        journal = orders.w.OUT / "orders" / job["id"] / "status.json"
        stamp = orders.w.read(journal) if journal.is_file() else {}
        step = job["steps"][min(stamp.get("index", 0), len(job["steps"]) - 1)]
        who = step["provider"]
        if who in live:
            continue
        changed = []
        folders = set()
        for check in step["checks"]:
            path = orders.artifact(who, check["path"])
            if check.get("requireChange", True):
                folders.add(path.parent)
            if path.is_file() and (not check.get("requireChange", True) or
                                   orders.digest(path) != stamp.get("before", {}).get(check["path"])):
                changed.append(check["path"])
        complete = len(changed) == len(step["checks"])
        # Directory entries are enough to tell a work in progress from an empty dispatch.
        started = any(folder.is_dir() and any(folder.iterdir()) for folder in folders)
        phase = stamp.get("phase", "issued")
        live[who] = dict(id=job["id"], relay=phase, evidence="交付文件齐，核对验收记录" if complete
                         else "候选目录有产物，交付未齐" if started else "暂无候选文件", files=changed,
                         action=follow_up(phase, (orders.INBOX/brief.name).is_file()), reason=stamp.get("reason") or None)
        if len(live) == 2:
            break
    school = desk_status()
    return dict(**live, deepseek=deepseek_status(), schoolAvailability=school_availability(),
                school=[row for row in school if row["status"] != "已审"],
                schoolReviewed=sum(row["status"] == "已审" for row in school),
                schoolManuscripts=manuscript_status())


if __name__ == "__main__":
    result = snapshot()
    cache = orders.w.ROOT / ".cache/zhuguang-context"
    if cache.is_dir():
        import os
        from datetime import datetime, timezone
        from tempfile import NamedTemporaryFile
        sys.path.insert(0,str(orders.w.LAB/"Tools/Workflow/webui"))
        from history import sync
        sync()
        info = {"at":datetime.now(timezone.utc).isoformat(),
                "contributors":{k:{n:v[n] for n in ("id","relay","evidence","state") if n in v}
                                for k,v in result.items() if isinstance(v,dict)},
                "school":result["school"],"schoolReviewed":result["schoolReviewed"]}
        with NamedTemporaryFile(mode="w",encoding="utf-8",dir=cache, delete=False) as f:
            json.dump(info,f,ensure_ascii=False)
        os.replace(f.name,cache/"status.json")
    print(json.dumps(result, ensure_ascii=False))
