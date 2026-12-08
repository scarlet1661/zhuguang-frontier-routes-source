# ART-UI-12 motion stage (Claude): media and compares.
#  compare <P0 staging> <checks dir> <out json>   end state of every P0 preset in the motion page vs the P0 player image (pixel exact), and
#                                                  three states reached by events after their cues ended vs the P0 image of that state
#  media <work dir> <font dir>                     the two short samples as GIF (shared palette, no dither, 30 fps) + HUD-band frame strips,
#                                                  the key frames under delivery names, and the review boards (labels outside the images)
import sys, os, json, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont
mode = sys.argv[1]
if mode == "compare":
    P0, CK, OUT = sys.argv[2:5]; res = {"presets": {}, "events": {}}
    for tier in ("720", "1080"):
        for f in sorted(glob.glob(os.path.join(CK, tier, "*.png"))):
            name = os.path.basename(f)[:-4]; kind, sid = name.split("-", 1)
            a = np.asarray(Image.open(f).convert("RGB")).astype(int); b = np.asarray(Image.open(os.path.join(P0, "shots", tier, sid + ".png")).convert("RGB")).astype(int)
            d = np.abs(a - b) if a.shape == b.shape else None
            (res["presets"] if kind == "preset" else res["events"])["%s/%s" % (tier, sid)] = {"sameSize": d is not None, "maxDiff": int(d.max()) if d is not None else None,
                                                                                            "diffPixels": int((d.max(axis=2) > 0).sum()) if d is not None else None}
    res["passed"] = all(v["sameSize"] and v["maxDiff"] == 0 for g in ("presets", "events") for v in res[g].values())
    json.dump(res, open(OUT, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print("U12M_COMPARE presets", len(res["presets"]), "events", len(res["events"]), "passed", res["passed"],
          [k for g in ("presets", "events") for k, v in res[g].items() if v["maxDiff"]])
else:
    W, FD = sys.argv[2:4]; CAP = os.path.join(W, "capture"); log = json.load(open(os.path.join(CAP, "capture.json"), encoding="utf-8"))
    f1 = ImageFont.truetype(os.path.join(FD, "HarmonyOS_Sans_SC_Medium.ttf"), 22); f2 = ImageFont.truetype(os.path.join(FD, "HarmonyOS_Sans_SC_Regular.ttf"), 16)
    f0 = ImageFont.truetype(os.path.join(FD, "HarmonyOS_Sans_SC_Bold.ttf"), 28); BG = (11, 16, 19); TX = (233, 239, 237); SX = (167, 182, 184)
    NAMES = {"a-repair-steps": "motion-a-抢修阶段连续切换-720p", "b-pause-result": "motion-b-暂停恢复结果-720p"}; made = []
    for key, S in log["samples"].items():
        frames = [Image.open(p).convert("RGB") for p in sorted(glob.glob(os.path.join(CAP, key, "*.png")))]; assert len(frames) == S["frames"], key
        sample = Image.new("RGB", (frames[0].width, frames[0].height * 6)); idx = np.linspace(0, len(frames) - 1, 6).astype(int)
        for i, j in enumerate(idx): sample.paste(frames[j], (0, i * frames[0].height))
        pal = sample.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        q = [fr.quantize(palette=pal, dither=Image.Dither.NONE) for fr in frames]
        gif = os.path.join(W, NAMES[key] + ".gif"); q[0].save(gif, save_all=True, append_images=q[1:], duration=round(1000 / log["fps"]), loop=0, optimize=False, disposal=1)
        made.append(os.path.basename(gif))
        # HUD-band strip: the first frame, then each event's first frame and +100 ms / +200 ms, cropped to the bottom band at full size
        ev = S["events"]; picks = [(0, "起始")] + [(e["frame"] + d, "%s%s" % (e["label"], "（首帧）" if d == 0 else "（+%d ms）" % round(d * 1000 / log["fps"]))) for e in ev for d in (0, 3, 6)]
        y0 = 540; band = [(f, lab, frames[min(f, len(frames) - 1)].crop((0, y0, 1280, 720))) for f, lab in picks]
        strip = Image.new("RGB", (1280 + 48, 84 + len(band) * (180 + 40)), BG); d = ImageDraw.Draw(strip)
        d.text((24, 18), "%s · 浏览器短样逐帧（720p 底部 HUD 区，原尺寸；30 fps）" % S["title"], font=f0, fill=TX)
        d.text((24, 56), "标注写在图外；首帧为事件当帧，阶段底带 180 ms、主动作提亮 160 ms 后消失。", font=f2, fill=SX)
        for i, (f, lab, im) in enumerate(band):
            y = 84 + i * 220; d.text((24, y + 8), "t = %.2f s · %s" % (f / log["fps"], lab), font=f1, fill=TX); strip.paste(im, (24, y + 40))
        sp = os.path.join(W, NAMES[key].replace("-720p", "") + "-逐帧.png"); strip.save(sp, optimize=True); made.append(os.path.basename(sp))
    KEYS = {"k1-hit-start": "k1-受击-提示首帧", "k2-hit-end": "k2-受击-200ms后终态", "k3-arrived-start": "k3-轮机员到岗-提示首帧", "k4-paused-first": "k4-暂停-首帧即终态"}
    os.makedirs(os.path.join(W, "keys"), exist_ok=True); tiles = []
    for tier in ("720", "1080"):
        for k, name in KEYS.items():
            src = os.path.join(CAP, "keys", "%s-%s.png" % (k, tier)); dst = os.path.join(W, "keys", "%s-%sp.png" % (name, tier))
            Image.open(src).save(dst, optimize=True); made.append("keys/" + os.path.basename(dst)); tiles.append((name, tier, dst))
    TW, TH = 960, 540; board = Image.new("RGB", (2 * TW + 72, 96 + 4 * (TH + 64)), BG); d = ImageDraw.Draw(board)
    d.text((24, 20), "ART-UI-12 紧凑 HUD 动效增量 · 关键帧（左 720p，右 1080p；玩家图无标注）", font=f0, fill=TX)
    d.text((24, 60), "只加两条装饰：状态行底带（180 ms）与新主动作提亮（160 ms）。文字、读数、按钮、暂停／结果页即时为真实值，位置不动。", font=f2, fill=SX)
    for i, (name, tier, p) in enumerate(tiles):
        c, r = (0 if tier == "720" else 1), i % 4; x, y = 24 + c * (TW + 24), 96 + r * (TH + 64)
        d.text((x, y + 6), "%s · %sp" % (name.split("-", 1)[1], tier), font=f1, fill=TX); board.paste(Image.open(p).convert("RGB").resize((TW, TH), Image.LANCZOS), (x, y + 40))
    bp = os.path.join(W, "motion-00-关键帧总览.png"); board.save(bp, optimize=True); made.append(os.path.basename(bp))
    occ = sorted(glob.glob(os.path.join(W, "occlusion386", "p0-over-review386-*.png")))
    if occ:
        ob = Image.new("RGB", (2 * TW + 72, 96 + 2 * (TH + 64)), BG); d = ImageDraw.Draw(ob)
        d.text((24, 20), "P0 HUD 叠在 MAIN386 白灯原图上（Review386，按路径与 SHA）", font=f0, fill=TX)
        d.text((24, 60), "左 46.70 s 接近接应区（左、右、顶三灯都露出），右 47.72 s 进入接应区（左灯上部原被现装旧面板挡住，原图无像素）。上行 720p，下行 1080p。", font=f2, fill=SX)
        order = [("limited", "720"), ("entered", "720"), ("limited", "1080"), ("entered", "1080")]
        for i, (sid, tier) in enumerate(order):
            x, y = 24 + (i % 2) * (TW + 24), 96 + (i // 2) * (TH + 64)
            d.text((x, y + 6), "%s · %sp" % ("46.70 s 接近" if sid == "limited" else "47.72 s 进入", tier), font=f1, fill=TX)
            ob.paste(Image.open(os.path.join(W, "occlusion386", "p0-over-review386-%s-%s.png" % (sid, tier))).convert("RGB").resize((TW, TH), Image.LANCZOS), (x, y + 40))
        op = os.path.join(W, "occlusion386-三灯对照.png"); ob.save(op, optimize=True); made.append(os.path.basename(op))
    print("U12M_MEDIA", len(made), {m: os.path.getsize(os.path.join(W, m)) for m in made if m.endswith(".gif")})
