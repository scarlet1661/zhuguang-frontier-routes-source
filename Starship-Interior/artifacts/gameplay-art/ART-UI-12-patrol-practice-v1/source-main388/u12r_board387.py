# ART-UI-12 MAIN388 (Claude): review board for the Review387 three-lamp record (annotated review image, not a player image).
# Panels: practice near (46.70 s) and arrived (47.64 s) at 720p and 1080p, each the untouched original scaled to 960x540 with the measured
# lamp keeps (teal), beacon silhouettes (white) and that frame's own HUD rects (amber); a dashed amber line marks the HUD top of all states.
# Usage: python u12r_board387.py <游戏 root> <work dir>
import sys, os, json, hashlib
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]
EV = os.path.join(ROOT, "Starship-Unreal-Lab", "Automation", "Evidence", "Review387")
OCC = json.load(open(os.path.join(W, "occlusion387.json"), encoding="utf-8"))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
F = lambda n: ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", n)
def load_phase(tier):
    raw = open(os.path.join(EV, "terminal", "shipping", tier, "phase-112.json"), "rb").read()
    return json.loads(raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig"))
PW, PH, CAP, HEAD = 960, 540, 64, 84
board = Image.new("RGB", (PW * 2, HEAD + (PH + CAP) * 2), (14, 20, 23)); d = ImageDraw.Draw(board)
d.text((24, 16), "Review387 同版原图三灯遮挡记录（普通 Shipping b5f544f9，现装 UI-12 P0）", font=F(30), fill=(233, 239, 237))
d.text((24, 52), "青框＝灯光留空（实测光晕＋16/24 px）  白框＝灯架轮廓  琥珀框＝本帧 HUD 控件与文字  琥珀虚线＝各演练状态里最高的 HUD 顶边（暂停卡）", font=F(19), fill=(167, 182, 184))
NAMES = {"near": "接近接应区", "arrived": "已进入接应区"}
for row, tier in enumerate(("720", "1080")):
    T = OCC["tiers"][tier]; S = 1080 / 1080 if tier == "1080" else 720 / 1080; fw = 1280 if tier == "720" else 1920; k = PW / fw
    samples = {x["file"].replace("\\", "/").split("/")[-1][4:-4]: x for x in load_phase(tier)["presentationMetrics"]["samples"]}
    for col, view in enumerate(("near", "arrived")):
        src = os.path.join(EV, "terminal", "shipping", tier, "hud-%s.png" % view)
        assert sha(src) == next(f["sha256"] for f in T["frames"] if f["file"] == "hud-%s.png" % view)
        im = Image.open(src).convert("RGB").resize((PW, PH), Image.LANCZOS); g = ImageDraw.Draw(im)
        R = lambda r: [r[0] * k, r[1] * k, r[2] * k - 1, r[3] * k - 1]
        smp = samples[view]
        for c in smp["layout"]["controls"]: g.rectangle(R([c["x"] * S, c["y"] * S, (c["x"] + c["w"]) * S, (c["y"] + c["h"]) * S]), outline=(255, 181, 71), width=1)
        for t in smp["texts"]:
            if t["text"]: g.rectangle(R([t["x"], t["y"], t["x"] + t["w"], t["y"] + t["h"]]), outline=(255, 181, 71), width=1)
        top = T["check"]["hudTopPx"] * k; sx0, sx1 = (v * k for v in T["check"]["hudTopSpanPx"])
        for x in range(int(sx0), int(sx1), 14): g.line([x, top, min(sx1, x + 7), top], fill=(255, 181, 71), width=2)
        for l in T["lamps"]:
            if l["file"] != "hud-%s.png" % view: continue
            g.rectangle(R(l["beacon"]), outline=(233, 239, 237), width=1); g.rectangle(R(l["keep"]), outline=(95, 211, 195), width=2)
        x0, y0 = col * PW, HEAD + row * (PH + CAP); board.paste(im, (x0, y0))
        lamps = [l for l in T["lamps"] if l["file"] == "hud-%s.png" % view]
        side = {"left": "左", "right": "右", "top": "顶"}
        got = "、".join(side[l["lamp"]] for l in sorted(lamps, key=lambda l: ["left", "right", "top"].index(l["lamp"])))
        clock = next(f["clock"] for f in T["frames"] if f["file"] == "hud-%s.png" % view)
        extra = "；顶灯在画面上方（不在帧内）" if view == "arrived" else ""
        d.text((x0 + 16, y0 + PH + 8), "%sp · %s %.2f s：实测 %s 灯%s" % (tier, NAMES[view], clock, got, extra), font=F(21), fill=(233, 239, 237))
        d.text((x0 + 16, y0 + PH + 36), "最低留空/灯架底 %d px，HUD 顶 %.1f px；本档比对 %d 次，重叠 %d" % (T["check"]["lowestZoneBottomPx"], T["check"]["hudTopPx"], T["check"]["comparisons"],
                len(T["check"]["overlaps"])), font=F(17), fill=(167, 182, 184))
out = os.path.join(W, "occlusion387-三灯.png"); board.save(out, optimize=True); print("BOARD", out, board.size, sha(out))
