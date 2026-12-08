# ART-UI-12 MAIN388 close-out (Claude): continuous state map on the Review388 same-version originals (path + SHA, read only, not copied).
# Chain (MAIN388 给Claude（更新）): 进入演练 → 受击 → 派工 → 到岗授权 → 接手或完工 → 进入/错过接应区 → 暂停 → 重新演练 → 返回开始界面.
# For every mapped original it reads the client's own record (phase-112 drill chain, phase-113 synthetic timing probes): stage text,
# structure key, controls (Slate units) and the DrillMotion counters; the amber control is measured on the original's pixels. Both tiers
# must agree on stage, structure, control ids and texts. Output: data/map388.json.
# Usage: python u12r_map388.py <游戏 root> <work dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
ROOT, W = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
EV = os.path.join(ROOT, "Starship-Unreal-Lab", "Automation", "Evidence", "Review388"); IDX = os.path.join(EV, "originals-for-claude.json")
INDEX = json.load(open(IDX, encoding="utf-8")); assert sha(IDX).startswith("572c3309") and INDEX["executableSHA"].startswith("1b7a4a19"), "Review388 index changed"
listed = {os.path.normcase(os.path.normpath(i["path"])): i["sha256"] for i in INDEX["images"]}
for p, s in listed.items(): assert sha(p) == s, ("Review388 original / SHA", p)
def load(p):
    b = open(p, "rb").read(); return json.loads(b.decode("utf-16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else b.decode("utf-8-sig"))
LABEL = {"patch:locker": ("查看备件柜", "离开备件柜"), "patch:view": ("查看检修台", "查看船外"), "practice:pause": ("暂停   Esc", "继续   Esc"),
         "practice:balance": ("配平推力",), "practice:fullthrust": ("恢复双机全推",), "patch:dispatch": ("派轮机员抢修",), "patch:take": ("接手检修台",),
         "patch:authorize": ("领用抢修包",), "patch:bypass": ("接通旁路",), "practice:patch": ("重新演练",), "practice:light": ("其他演练",), "practice:back": ("返回开始界面",)}
AMBER = np.array([255, 181, 71])
def frame(tier, view):
    p = os.path.join(EV, "terminal", "shipping", tier, view + ".png"); k = os.path.normcase(os.path.normpath(p)); assert k in listed, p
    return p, listed[k]
samples = {}
for tier in ("720", "1080"):
    for ph in ("phase-112.json", "phase-113.json"):
        for s in load(os.path.join(EV, "terminal", "shipping", tier, ph))["presentationMetrics"]["samples"]:
            samples[(tier, s["file"].replace("\\", "/").split("/")[-1][:-4])] = dict(s, phase=ph[6:9])
GEOM = {}   # control rects from the drill chain; the probes record zero geometry (captured on the rebuild frame), and controls never move
for (tier, v), s in samples.items():
    if s["phase"] == "112" and s["layout"].get("active"):
        for c in s["layout"]["controls"]:
            if c["w"] > 0: GEOM.setdefault((tier, c["id"], c["y"] < 960 or c["x"] > 1300), (c["x"], c["y"], c["w"], c["h"]))
def state(view):
    out = {}
    for tier in ("720", "1080"):
        s = samples[(tier, view)]; lay = s["layout"]; p, h = frame(tier, view); S = int(tier) / 1080
        rec = {"original": os.path.relpath(p, ROOT).replace("\\", "/"), "sha256": h}
        if lay.get("active"):
            a = np.asarray(Image.open(p).convert("RGB")).astype(float); amber, lifted, borrowed = [], [], False
            card = any(c["id"] == "practice:light" for c in lay["controls"])
            for c in lay["controls"]:
                if not c["enabled"]: continue
                x, y, w, hh = c["x"], c["y"], c["w"], c["h"]
                if w <= 0:
                    x, y, w, hh = GEOM[(tier, c["id"], card and c["id"] in ("practice:pause", "practice:patch", "practice:light", "practice:back"))]; borrowed = True
                x0, y0, x1, y1 = (int(round(v * S)) for v in (x + 4, y + 4, x + 14, y + hh - 4))   # left padding strip: fill only, no glyphs
                r, g, b = a[y0:y1, x0:x1].reshape(-1, 3).mean(axis=0)
                if r >= 230 and g >= 150 and b <= 170 and r - b >= 80:       # amber fill, or amber under the white DrillReady lift
                    amber.append(c["id"])
                    if g > 190: lifted.append(c["id"])
            rec.update(amber=amber, liftedAmber=lifted, geometryFromChain=borrowed)
        out[tier] = rec
    s7, s1 = samples[("720", view)], samples[("1080", view)]; l7, l1 = s7["layout"], s1["layout"]
    assert l7.get("stage") == l1.get("stage") and l7.get("structure") == l1.get("structure"), ("tiers disagree", view)
    assert [(c["id"], c["enabled"]) for c in l7.get("controls", [])] == [(c["id"], c["enabled"]) for c in l1.get("controls", [])], ("controls differ", view)
    t7 = [t["text"] for t in s7.get("texts", []) if t["text"]]; t1 = [t["text"] for t in s1.get("texts", []) if t["text"]]
    assert t7 == t1, ("texts differ", view)
    assert out["720"].get("amber") == out["1080"].get("amber"), ("amber differs", view, out)
    if l7.get("active"): assert len(out["720"]["amber"]) == l7["primaryCount"], ("amber count vs client primaryCount", view, out["720"]["amber"], l7["primaryCount"])
    m = l7.get("motion") or {}
    return {"view": view, "kind": "演练链（脚本驱动实际客户端）" if s7["phase"] == "112" else "合成时序探针", "syntheticBlockedProbe": bool(s7.get("syntheticBlockedProbe")),
            "clock": round(s7["clock"], 2) if "clock" in s7 else None, "stage": l7.get("stage"), "structure": l7.get("structure"), "texts": t7,
            "controls": [{"id": c["id"], "enabled": c["enabled"]} for c in l7.get("controls", [])], "amber": out["720"].get("amber"),
            "motion": {k: m.get(k) for k in ("stageStarts", "readyStarts", "stageLeft", "readyLeft", "reduced")} if m else None, "tiers": out}
CHAIN = [  # step, view, next command(s) -> next view; commands are the existing ids, labels as installed
    ("开始界面", "hud-return", [("title:practice:start 追逐演练", "轻载演练窗格（旧面板，无同版原图）"), ("practice:limp 带伤脱离", "带伤脱离窗格（旧面板，无同版原图）"), ("practice:patch 推进舱抢修", "hud-depart")]),
    ("进入演练·出发", "hud-depart", [("事件：受击", "hud-damaged")]),
    ("受击未配平", "hud-damaged", [("practice:balance 配平推力", "hud-balanced"), ("事件：未配平，越过接应区（新一轮）", "hud-missed")]),
    ("受击·时序探针", "motion-hit", [("约 0.22 s 后", "motion-hit-end")]),
    ("已配平·待派工", "hud-balanced", [("patch:dispatch 派轮机员抢修", "hud-enroute")]),
    ("轮机员前往", "hud-enroute", [("合成受阻探针", "hud-blocked"), ("事件：到岗", "hud-permission")]),
    ("轮机员通行受阻（合成探针）", "hud-blocked", [("探针撤销后到岗", "hud-permission")]),
    ("到岗授权", "hud-permission", [("patch:view 查看检修台", "hud-console"), ("patch:authorize 领用抢修包（轮机员完工路线）", "无同版原图")]),
    ("到岗·时序探针", "motion-arrival", [("约 0.22 s 后", "motion-arrival-end")]),
    ("到岗·检修台视角", "hud-console", [("patch:take 接手检修台", "hud-taken")]),
    ("检修台已接手", "hud-taken", [("patch:authorize 领用抢修包", "hud-isolating")]),
    ("正在隔离左推进", "hud-isolating", [("事件：隔离完成", "hud-isolated")]),
    ("左推进已隔离", "hud-isolated", [("patch:bypass 接通旁路", "hud-bypass")]),
    ("正在接通旁路", "hud-bypass", [("事件：旁路完成，patch:view 查看船外", "hud-limited")]),
    ("完工·左推进限功运行", "hud-limited", [("Esc 或窗口失焦", "hud-paused"), ("时间推进", "hud-near")]),
    ("演练已暂停", "hud-paused", [("practice:pause 继续   Esc", "hud-near（恢复不补播）"), ("practice:patch 重新演练", "motion-restarted"), ("practice:back 返回开始界面", "hud-return")]),
    ("暂停·时序探针", "motion-paused", [("practice:pause 继续", "motion-resumed")]),
    ("恢复·时序探针", "motion-resumed", [("不补播提示", "—")]),
    ("接近接应区", "hud-near", [("事件：进入接应区", "hud-arrived")]),
    ("已进入接应区", "hud-arrived", [("patch:locker 查看备件柜", "hud-locker"), ("practice:patch 重新演练", "motion-restarted"), ("practice:back 返回开始界面", "hud-return")]),
    ("已进入·备件柜视角", "hud-locker", [("practice:patch 重新演练（新一轮未配平）", "hud-missed")]),
    ("重新演练后第一帧（时序探针）", "motion-restarted", [("同 hud-depart 结构", "hud-depart")]),
    ("错过接应区", "hud-missed", [("practice:light 其他演练 → practice:back 返回开始界面", "hud-return"), ("practice:back 返回开始界面", "hud-return")]),
    ("受阻·时序探针", "motion-blocked", [("约 0.22 s 后", "motion-blocked-end")]),
    ("快速重入·时序探针", "motion-rapid", [("约 0.22 s 后", "motion-rapid-end")]),
    ("减少动态·时序探针", "motion-reduced", [("无提示", "—")]),
    ("切视角·时序探针", "motion-view", [("无提示", "—")]),
    ("出结果·时序探针", "motion-result", [("practice:back 返回开始界面（会话与存档不变，无截图）", "开始界面")]),
]
rows = []
for step, view, nxt in CHAIN:
    r = state(view); r.update(step=step, next=[{"command": c, "to": t} for c, t in nxt]); rows.append(r)
by = {r["view"]: r for r in rows}
# lifecycle facts read from the same records
assert by["hud-depart"]["structure"] == by["motion-restarted"]["structure"], "restart first frame is not the depart structure"
assert by["hud-paused"]["motion"]["stageStarts"] == by["hud-limited"]["motion"]["stageStarts"] == by["hud-near"]["motion"]["stageStarts"], "pause/resume replayed a cue"
assert by["motion-paused"]["motion"]["stageStarts"] == by["motion-resumed"]["motion"]["stageStarts"] and by["motion-resumed"]["motion"]["stageLeft"] == 0, "probe resume replayed"
for v in ("hud-arrived", "hud-locker", "hud-missed", "hud-paused"): assert by[v]["motion"]["stageLeft"] == 0 and by[v]["motion"]["readyLeft"] == 0, v
for v in ("motion-restarted", "motion-view", "motion-result", "motion-reduced"): assert by[v]["motion"]["stageLeft"] == 0 and by[v]["motion"]["readyLeft"] == 0, ("lifecycle cue", v)
assert by["motion-reduced"]["motion"]["reduced"] is True, "reduced probe not in reduced mode"
for v in ("motion-hit", "motion-arrival", "motion-blocked", "motion-rapid"): assert by[v]["motion"]["stageLeft"] > 0, ("event probe without cue", v)
for v in ("hud-paused", "hud-arrived", "hud-missed"):
    ids = [c["id"] for c in by[v]["controls"]]; assert ids[-3:] == ["practice:patch", "practice:light", "practice:back"], ("exit set", v, ids)
pos = lambda v, t: [(c["id"], round(c["x"], 1), round(c["y"], 1)) for c in samples[(t, v)]["layout"]["controls"] if c["id"] in ("practice:patch", "practice:light", "practice:back")]
for t in ("720", "1080"): assert pos("hud-paused", t) == pos("hud-arrived", t) == pos("hud-missed", t), ("exit positions differ", t)
dup = {r["view"]: sorted({t for t in r["texts"] if r["texts"].count(t) > 1}) for r in rows if r["texts"]}
reduced = load(os.path.join(EV, "inspection", "reduced-terminal-pixels.json"))
out = {"task": "MAIN388 给Claude（更新）: continuous state map", "client": INDEX["executableSHA"], "index": {"path": os.path.relpath(IDX, ROOT).replace("\\", "/"), "sha256": sha(IDX)},
       "originalsVerified": len(listed), "rows": rows, "duplicateTextsPerFrame": {k: v for k, v in dup.items() if v}, "reducedTerminalPixels": reduced}
os.makedirs(os.path.join(W, "data"), exist_ok=True)
json.dump(out, open(os.path.join(W, "data", "map388.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("U12R_MAP388 rows", len(rows), "originals", len(listed), "duplicate texts", out["duplicateTextsPerFrame"])
for r in rows: print("  %-22s amber=%s lifted720=%s lifted1080=%s starts=%s/%s left=%s/%s" % (r["view"], r["amber"], r["tiers"]["720"].get("liftedAmber"), r["tiers"]["1080"].get("liftedAmber"),
                     (r["motion"] or {}).get("stageStarts"), (r["motion"] or {}).get("readyStarts"), (r["motion"] or {}).get("stageLeft"), (r["motion"] or {}).get("readyLeft")))
