# ART-UI-12 MAIN396 close-out (Claude): one read-only check of the seven installed variants against candidate-variants-p0, on the 18
# Review396 originals referenced by path + SHA (nothing copied or redrawn), plus the backup key table for the pause page.
#  map    every capture's client record (phase-115 texts / controls) against the candidate rule for that state: stage line, readouts,
#         card caption, other-drill zone, exits, the in-flight action and whether it is enabled; then two pixel facts the record cannot
#         carry (incoming evade amber when aimed, grey while strafing) and text fit (PIL width of each recorded text at its font size
#         and weight vs its Slate box width)
#  keys   the installed pause-page hint vs the real bindings (citations re-found in the current source)
# Usage: python m396_map.py <游戏 root> <out dir>
import sys, os, re, json, hashlib
import numpy as np
from PIL import Image, ImageFont
ROOT, OUT = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
UL = os.path.join(ROOT, "Starship-Unreal-Lab"); EV = os.path.join(UL, "Automation", "Evidence", "Review396")
IDX = os.path.join(EV, "originals-for-claude.json"); idx = json.load(open(IDX, encoding="utf-8"))
assert sha(IDX).startswith("e753cac7") and idx["exeSHA256"].startswith("897b4b16"), "Review396 index changed"
FONT = os.path.join(ROOT, "Starship-Interior", "artifacts", "freight-art-v132", "fonts", "HarmonyOS_Sans_SC")
face = {w: os.path.join(FONT, "HarmonyOS_Sans_SC_%s.ttf" % w) for w in ("Regular", "Medium", "Bold")}
def width(text, px, weight):   # Style(): >=26 pt Bold, >=18 pt Medium, else Regular (WayfarerClientHUD.cpp:482); measure at 64 px and scale
    return ImageFont.truetype(face[weight], 64).getlength(text) * px / 64.
def weight_of(px, scale): pt = px / scale * 3 / 4; return "Bold" if pt >= 25.5 else "Medium" if pt >= 17.5 else "Regular"
LIST = ["轻载", "满载直逃", "满载自卫", "来弹规避", "艉盾演练", "带伤脱离", "推进受损", "巡逻接应"]
LISTID = ["light", "full", "defend", "incoming", "shield", "limp", "damaged", "patrol"]
PURSUIT = r"^\d+\.\d{2} km　(拉开|逼近) \d+ m/s$"
EXPECT = {   # candidate-variants-p0 rules (record-variants-p0.md sections 2-3), numbers taken from the record itself
 "patrol-running":    {"drill": "patrol", "stage": r"^导航规避　距接应区 \d+\.\d{2} km$", "reads": [PURSUIT], "card": None, "action": None},
 "full-paused":       {"drill": "full", "stage": r"^导航规避$", "reads": [PURSUIT], "card": "演练已暂停", "action": None},
 "damaged-result":    {"drill": "damaged", "stage": None, "reads": [PURSUIT], "card": "已被截住", "action": None},
 "defend-running":    {"drill": "defend", "stage": r"^(停火|弹药耗尽|射界受限|转炮中|自由射击)$", "reads": [r"^余弹 \d+$", PURSUIT], "card": None, "action": ("practice:permit", "切换开火许可", True, False)},
 "incoming-aimed":    {"drill": "incoming", "stage": r"^敌炮已对准$", "reads": [PURSUIT], "card": None, "action": ("practice:evade", "侧推规避", True, True)},
 "incoming-strafe":   {"drill": "incoming", "stage": r"^侧推中$", "reads": [PURSUIT], "card": None, "action": ("practice:evade", "侧推规避", False, False)},
 "reserve-running":   {"drill": "reserve", "stage": r"^舰尾迎敌$", "reads": [r"^艉盾 45%$"], "card": None, "action": ("practice:turnside", "转舷迎弹", True, False)},
 "reserve-result":    {"drill": "reserve", "stage": None, "reads": [r"^艉盾 \d+%　余甲 \d+%$"], "card": "艉甲受击", "action": None},
 "escort-shieldstop": {"drill": "escort", "stage": r"^艉盾截住来弹$", "reads": [r"^左推 \d+%$", r"^右推 \d+%$", r"^\d+ m/s$"], "card": None, "action": ("practice:balance", "配平推力", True, False)},
}
ZONE = {d: [(LIST[i], LISTID[i]) for i in range(8) if LISTID[i] != d] for d in ("full", "damaged", "patrol", "defend", "incoming")}
ZONE["reserve"] = [("满电重试", "shield")]; ZONE["escort"] = [("推进舱抢修", "patch"), ("无盾重试", "limp")]
OTHER = {"reserve": True, "escort": True}
rows, fails = [], []
for tier in ("720", "1080"):
    raw = open(os.path.join(EV, "terminal", "shipping", tier, "phase-115.json"), "rb").read()
    rec = json.loads(raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"))
    samples = {s["file"]: s for s in rec["presentationMetrics"]["samples"]}
    scale = 1.0 if tier == "1080" else 0.666
    for im in [i for i in idx["images"] if str(i["height"]) == tier]:
        st = im["state"]; e = EXPECT[st]; p = os.path.join(UL, im["path"]); assert sha(p) == im["sha256"], ("SHA", p)
        s = samples[st + ".png"]; v = s["view"]; T = v["texts"]; C = {c["id"]: c for c in v["controls"]}
        bad = []
        if s["profile"] != e["drill"]: bad.append("profile %s" % s["profile"])
        y0 = 902 * scale + (720 / 0.666 - 1080) * scale if tier == "720" else 902      # stage box top (bottom-anchored)
        stage = [t for t in T if abs(t["x"] - 44 * scale) < 1.5 and abs(t["h"] - 30 * scale) < 1.5]
        reads = [t["text"] for t in T if abs(t["h"] - 26 * scale) < 1.5 and t["x"] < 520 * scale]
        if len(stage) != 1: bad.append("stage boxes %d" % len(stage))
        elif e["stage"] is None and stage[0]["text"] != "": bad.append("stage on a result: " + stage[0]["text"])
        elif e["stage"] and not re.match(e["stage"], stage[0]["text"]): bad.append("stage " + stage[0]["text"])
        if len(reads) != len(e["reads"]) or any(not re.match(r, t) for r, t in zip(e["reads"], reads)): bad.append("readouts %s" % reads)
        caps = [t["text"] for t in T if abs(t["h"] - 41 * scale) < 1.5]
        if (e["card"] is None) != (not caps) or (e["card"] and caps != [e["card"]]): bad.append("card %s" % caps)
        acts = [c for c in v["controls"] if c["id"] in ("practice:permit", "practice:evade", "practice:turnside", "practice:turnaft", "practice:balance", "practice:fullthrust")]
        if e["action"] is None and acts: bad.append("action on %s" % st)
        if e["action"]:
            cmd, cap, en, amber = e["action"]
            if [a["id"] for a in acts] != [cmd] or acts[0]["enabled"] != en: bad.append("action %s" % acts)
            if not any(t["text"] == cap for t in T): bad.append("action caption")
            # pixel facts: the action column (516,1009,192,47 SU) interior, away from the caption
            img = np.asarray(Image.open(p).convert("RGB")).astype(int); x0 = int(round(516 * scale)) + int(150 * scale); yb = 720 if tier == "720" else 1080
            yy = int(round(yb - (24 + 47 / 2) * scale)); px = img[yy - 2:yy + 3, x0:x0 + 5].reshape(-1, 3).mean(axis=0)
            is_amber = abs(px[0] - 255) < 20 and abs(px[1] - 181) < 25 and abs(px[2] - 71) < 30
            if amber != is_amber: bad.append("action fill %s (amber expected %s)" % (px.round(), amber))
            if not en and not (px.max() < 40): bad.append("disabled fill %s" % px.round())
        if e["card"]:
            zone = [(t["text"]) for t in T if abs(t["h"] - 29 * scale) < 1.5 and t["x"] > 1000 * scale and t["text"] not in ("重新演练", "其他演练", "返回开始界面", "继续   Esc")]
            if zone != [z[0] for z in ZONE[e["drill"]]]: bad.append("zone %s" % zone)
            ids = set(C); want = {"practice:" + z[1] for z in ZONE[e["drill"]]} | {"practice:" + e["drill"], "practice:back"} | ({"practice:light"} if OTHER.get(e["drill"]) else set())
            if e["card"] == "演练已暂停": want |= {"practice:pause"}
            if not want <= ids: bad.append("missing entries %s" % sorted(want - ids))
            exits = [t["text"] for t in T if t["text"] in ("重新演练", "其他演练", "返回开始界面")]
            if exits != (["重新演练", "其他演练", "返回开始界面"] if OTHER.get(e["drill"]) else ["重新演练", "返回开始界面"]): bad.append("exits %s" % exits)
        # text fit: readouts are AutoWidth blocks (their recorded box is Slate's own text width), so only the row extent can overflow the
        # 436 SU status content; every other text sits in a fixed box, compared with the PIL width (Slate and PIL differ by ~1 px: 2 px allowed)
        fit = []
        rowR = [t for t in T if t["text"] and abs(t["h"] - 26 * scale) < 1.5 and t["x"] < 520 * scale]
        if rowR:
            ext = max(t["x"] + t["w"] for t in rowR) - 44 * scale
            fit.append({"text": "读数行", "box": round(436 * scale, 1), "text_w": round(ext, 1), "slack": round(436 * scale - ext, 1)})
        for t in T:
            if not t["text"] or t in rowR: continue
            wpx = width(t["text"], t["fontPx"], weight_of(t["fontPx"], scale)); fit.append({"text": t["text"], "box": round(t["w"], 1), "text_w": round(wpx, 1), "slack": round(t["w"] - wpx, 1)})
        for f in fit:
            if f["slack"] < -2: bad.append("clipped: %s (%.1f > %.1f)" % (f["text"], f["text_w"], f["box"]))
        tight = min(fit, key=lambda f: f["slack"])
        rows.append({"tier": tier, "state": st, "path": im["path"], "sha256": im["sha256"], "profile": s["profile"], "paused": s["paused"],
                     "stage": stage[0]["text"] if stage else None, "readouts": reads, "card": caps, "controls": [[c["id"], c["enabled"]] for c in v["controls"]],
                     "tightestText": tight, "differences": bad})
        fails += ["%s/%s: %s" % (tier, st, b) for b in bad]
# ---------- backup: pause-page key hint vs bindings ----------
SRCP = os.path.join(UL, "Plugins", "WayfarerRuntime", "Source", "WayfarerRuntime")
CITE = [("Private/WayfarerPracticeHUD393.inl", 123, 'X 手动   C 导航   W/S 加减速   A/D 转向   ↑↓ 俯仰'),
        ("Private/WayfarerPracticeHUD387.inl", 112, 'X 手动   C 导航   W/S 加减速   A/D 转向   ↑↓ 俯仰'),
        ("Private/WayfarerPracticePresentation.cpp", 58, 'if(P.Profile==TEXT("incoming"))S.Actions.Add({TEXT("practice:evade"),S.Active()&&P.StrafeRemaining<=0.,false});'),
        ("Private/WayfarerGameRuntime.cpp", 234, 'Manual=FVector3f(PC->IsInputKeyDown(EKeys::A)-PC->IsInputKeyDown(EKeys::D),'),
        ("Private/WayfarerGameRuntime.cpp", 235, 'PC->IsInputKeyDown(EKeys::Up)-PC->IsInputKeyDown(EKeys::Down),PC->IsInputKeyDown(EKeys::W)-PC->IsInputKeyDown(EKeys::S));'),
        ("Private/WayfarerGameRuntime.cpp", 238, 'Vertical=(PC->IsInputKeyDown(EKeys::SpaceBar)?1.f:0.f)-(PC->IsInputKeyDown(EKeys::LeftControl)?1.f:0.f);'),
        ("Private/WayfarerInterceptor317.inl", 63, 'P.Advance(Dt,Manual,Vertical);'),
        ("Private/WayfarerPursuit.cpp", 413, '(Manual.Y+Vertical)*TurnRate*StepSeconds;'),
        ("Private/WayfarerPursuit.cpp", 437, 'Heading.Pitch=FMath::Clamp(Heading.Pitch+(Manual.Y+Vertical)*Turn,-85.,85.);'),
        ("Private/WayfarerPursuit.cpp", 438, 'Thrust=Manual.Z<0 ? -Run.Hauler.Velocity.GetSafeNormal()'),
        ("Private/WayfarerPursuit.cpp", 436, 'Heading.Yaw=FRotator::NormalizeAxis(Heading.Yaw-Manual.X*Turn);'),
        ("Private/WayfarerGameRuntime.cpp", 160, 'else if(Command==TEXT("travel"))PursuitPractice->Auto=true;'),
        ("Private/WayfarerGameRuntime.cpp", 161, 'else if(Command==TEXT("stop"))PursuitPractice->Auto=false;'),
        ("Private/WayfarerCharacter.cpp", 46, 'Input->BindKey(EKeys::C,IE_Pressed,this,&AWayfarerCharacter::Travel);'),
        ("Private/WayfarerCharacter.cpp", 49, 'Input->BindKey(EKeys::R,IE_Pressed,this,&AWayfarerCharacter::Travel);'),
        ("Private/WayfarerCharacter.cpp", 50, 'Input->BindKey(EKeys::X,IE_Pressed,this,&AWayfarerCharacter::StopFlight);'),
        ("Private/WayfarerClientHUD.cpp", 237, 'Key==EKeys::C?TEXT("travel"):Key==EKeys::X?TEXT("stop"):Key==EKeys::Escape?TEXT("practice:pause"):nullptr;'),
        ("Private/WayfarerGameRuntime.cpp", 153, 'if(Command==TEXT("practice:evade")){PursuitPractice->Evade();return;}'),
        ("Private/WayfarerPracticeHUD393.inl", 109, '[PatchButton387(TEXT("practice:evade"),TEXT("侧推规避"),192,Enabled,Enabled&&(S.IncomingHeld>0.||S.IncomingFired))];}'),
        ("Private/WayfarerFlightGuidance.cpp", 14, 'Add(TEXT("vertical"),{V("Space").Data,V("LeftControl").Data},TEXT("空格 / Ctrl"));')]
cites = []
for f, l, n in CITE:
    p = os.path.join(SRCP, f.replace("/", os.sep)); ls = open(p, encoding="utf-8-sig").read().splitlines()
    hit = [i + 1 for i in range(max(0, l - 3), min(len(ls), l + 2)) if n in ls[i]]
    cites.append({"file": f, "line": l, "found": hit, "sha256": sha(p)})
    if not hit: fails.append("citation not re-found %s:%d" % (f, l))
HINT = "X 手动   C 导航   W/S 加减速   A/D 转向   ↑↓ 俯仰"
ONELINE = "X 手动 C 导航 W/S 加减速 A/D 转向 ↑↓/空格/Ctrl 俯仰"     # the shortest one-line form that also names Space / Ctrl
fitK = {}
for tier, px, box in (("720", 16 * 4 / 3 * .666, 520 * .666), ("1080", 16 * 4 / 3, 520.)):
    fitK[tier] = {"box": round(box, 1), "installed": round(width(HINT, px, "Regular"), 1), "shortestWithSpaceCtrl": round(width(ONELINE, px, "Regular"), 1)}
keys = [
 {"hint": "X 手动", "binding": "X → StopFlight → Execute(\"stop\") → Auto=false", "source": ["WayfarerCharacter.cpp:50", "WayfarerClientHUD.cpp:237", "WayfarerGameRuntime.cpp:161"], "fix": ""},
 {"hint": "C 导航", "binding": "C（另有 R）→ Travel → Execute(\"travel\") → Auto=true", "source": ["WayfarerCharacter.cpp:46、49", "WayfarerClientHUD.cpp:237", "WayfarerGameRuntime.cpp:160"], "fix": ""},
 {"hint": "W/S 加减速", "binding": "Manual.Z = W − S：正为推进，负为反推制动", "source": ["WayfarerGameRuntime.cpp:235", "WayfarerPursuit.cpp:438"], "fix": ""},
 {"hint": "A/D 转向", "binding": "Manual.X = A − D：偏航", "source": ["WayfarerGameRuntime.cpp:234", "WayfarerPursuit.cpp:436"], "fix": ""},
 {"hint": "↑↓ 俯仰", "binding": "Manual.Y = ↑ − ↓ 与 Vertical = 空格 − 左 Ctrl 相加后作俯仰；演练里没有单独升降（正常航行中同两键是升降）",
  "source": ["WayfarerGameRuntime.cpp:235、238", "WayfarerInterceptor317.inl:63", "WayfarerPursuit.cpp:413、437", "WayfarerFlightGuidance.cpp:14"], "fix": "",
  "note": "空格／左 Ctrl 只是俯仰的第二组键，演练里不存在升降功能，现装文案不错；并入一行的最短写法也超出 520 SU 框，不改"},
 {"hint": "（无）侧推", "binding": "侧推规避只有来弹规避的按钮（practice:evade）；演练按键只处理 C／X／Esc，没有侧推键", "source": ["WayfarerPracticeHUD393.inl:109", "WayfarerPracticePresentation.cpp:58", "WayfarerGameRuntime.cpp:153", "WayfarerClientHUD.cpp:237"], "fix": ""},
]
os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
json.dump({"index": {"path": os.path.relpath(IDX, ROOT).replace("\\", "/"), "sha256": sha(IDX), "exe": idx["exeSHA256"]}, "copied": 0, "rows": rows, "differences": [f for f in fails if not f.startswith("key-line") and not f.startswith("citation")]},
          open(os.path.join(OUT, "data", "map396.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
json.dump({"installedHint": HINT, "necessaryFixes": [k for k in keys if k["fix"]], "shortestOneLineWithSpaceCtrl": ONELINE, "fit": fitK, "keys": keys, "citations": cites},
          open(os.path.join(OUT, "data", "keys396.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
for r in rows: print(r["tier"], r["state"], "OK" if not r["differences"] else r["differences"], "tightest", r["tightestText"]["text"][:16], r["tightestText"]["slack"])
print("keys fit", fitK); print("M396", len(rows), "captures, differences", len(fails), fails[:6])
