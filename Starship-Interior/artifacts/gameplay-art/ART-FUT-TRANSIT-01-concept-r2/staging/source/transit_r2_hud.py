# ART-FUT-TRANSIT-01 r2 (Claude, MAIN-182 item 1 / 4, MAIN-183): HUD protection areas on the two REAL layouts, using the historical MAIN173
# Shipping captures as reference only (ShippingAcceptance 20261026-160235-7b448f62: stellar-10-03 cockpit 1280x720, stellar-11-04 external
# 1920x1080 - not new captures). Per layout: reference HUD rectangles (Codex's MAIN-182 rectangles for 10-03; read off 11-04 at 1.5 x), the
# cockpit interior (window pillars + everything below the dash line) or the ship occluder (thresholded hull), the permitted effect area,
# a correct composite of the r2 cruise layer, a FORBIDDEN full-screen-tint example, an expanded operations panel inset, the luminance
# metric of every composite, and text-free masks. Rectangles are reference coordinates: the future adapter takes the arranged Slate
# rectangles at the actual DPI every frame. Usage: python transit_r2_hud.py <capture dir> <out dir> <font ttf>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import transit_r2_fx as FX
CAP, OUT, FONT = sys.argv[1:4]; F = lambda s: ImageFont.truetype(FONT, s)
for d in ("boards", "masks", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
LAYOUTS = {"cockpit": {"file": "stellar-10-03.png", "view": "cockpit (seated)", "rects": {"status": [21, 21, 261, 209], "operations": [1006, 21, 1259, 296], "toast": [481, 631, 798, 664], "footer": [329, 673, 951, 699]},
                       "rectSource": "Codex MAIN-182 review.json hudReference (pixels of the 1280 x 720 capture)"},
           "external": {"file": "stellar-11-04.png", "view": "external", "rects": {"status": [33, 33, 391, 312], "operations": [1508, 33, 1887, 443], "toast": [765, 949, 1156, 996], "footer": [505, 1010, 1416, 1048]},
                        "rectSource": "read off the 1920 x 1080 capture by Claude (about 1.5 x the 720p rectangles, i.e. the same DPI scaling)"}}
MARGIN, FEATHER = 8, 16                                                                          # px at 720p, scaled by H / 720 (DPI stand-in)
def rect_mask(W, H, rects, s):
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32); m = np.zeros((H, W), np.float32)
    for x0, y0, x1, y1 in rects:
        dx = np.maximum(np.maximum(x0 - X, X - x1), 0); dy = np.maximum(np.maximum(y0 - Y, Y - y1), 0); dist = np.hypot(dx, dy)
        m = np.maximum(m, 1 - FX.sstep(MARGIN * s, (MARGIN + FEATHER) * s, dist))
    return m
def shift_max(a, r, axis):
    out = a.copy()
    for k in range(1, r + 1): out = np.maximum(out, np.roll(a, k, axis)); out = np.maximum(out, np.roll(a, -k, axis))
    return out
def dilate(a, r): return shift_max(shift_max(a, r, 0), r, 1)
def erode(a, r): return 1 - dilate(1 - a, r)
def interior(name, img):
    H, W = img.shape[:2]; Y, X = np.mgrid[0:H, 0:W].astype(np.float32); s = H / 720
    if name == "cockpit":                                                                         # dash line and the two window pillars (by eye, reference)
        m = (Y >= 468 * s).astype(np.float32)
        for (ax, ay), (bx, by) in (((0, 118), (262, 468)), ((1280, 88), (1004, 468))):
            ax, ay, bx, by = ax * s, ay * s, bx * s, by * s; t = np.clip(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
            m = np.maximum(m, (np.hypot(X - (ax + t * (bx - ax)), Y - (ay + t * (by - ay))) < 11 * s).astype(np.float32))
        return m
    small = np.asarray(Image.fromarray(img).resize((W // 4, H // 4), Image.BOX), np.float32).max(2) > 22   # hull: anything brighter than the sky
    a = erode(small.astype(np.float32), 2); a = dilate(a, 2); a = dilate(a, 3); a = erode(a, 3)          # drop stars, close the hull
    bg = np.zeros_like(a); bg[0, :] = bg[-1, :] = 1; bg[:, 0] = bg[:, -1] = 1; bg *= (1 - a)
    for _ in range(600):
        nb = dilate(bg, 1) * (1 - a)
        if (nb == bg).all(): break
        bg = nb
    return np.asarray(Image.fromarray(((1 - bg) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255
def metric(base_lin, comp_lin, region):
    d = FX.rel_lum(comp_lin) - FX.rel_lum(base_lin); r = region > .5
    return {"deltaLmean": round(float(d[r].mean()), 5) if r.any() else None, "deltaLp95": round(float(np.percentile(d[r], 95)), 5) if r.any() else None, "pixels": int(r.sum())}
REPORT = {"reference": "historical MAIN173 Shipping captures - layout reference only, not new in-game frames", "marginPxAt720": MARGIN, "featherPxAt720": FEATHER, "layouts": {}}
for name, L in LAYOUTS.items():
    p = os.path.join(CAP, L["file"]); img = np.asarray(Image.open(p).convert("RGB")); H, W = img.shape[:2]; s = H / 720; fr = FX.Frame(W, H)
    hud = rect_mask(W, H, L["rects"].values(), s); inn = interior(name, img); allowed = (1 - hud) * (1 - inn)
    core = np.zeros((H, W), np.float32)                                                           # the widgets themselves (metric region; mask = + margin / feather)
    for x0, y0, x1, y1 in L["rects"].values(): core[y0:y1 + 1, x0:x1 + 1] = 1
    base = FX.lin(img); eff = fr.layer("cruise", .5, preset="standard"); good = base + eff * allowed[..., None]
    bad = base + fr.layer("cruise", .5, preset="r1") + np.array([.010, .022, .030])                # forbidden: unmasked r1 density + a full-screen wash
    ell = (fr.SAFE < 1).astype(np.float32)
    tiers = {t: metric(base, base + fr.layer("cruise", .5, preset=t) * allowed[..., None], allowed) for t in FX.PRESETS}   # cruise p = 0.5 per intensity tier
    REPORT["layouts"][name] = {"capture": L["file"], "captureSha256": hashlib.sha256(open(p, "rb").read()).hexdigest(), "size": [W, H], "view": L["view"], "rectSource": L["rectSource"],
                              "rectsPx": L["rects"], "rectsNormalised": {k: [round(v[0] / W, 4), round(v[1] / H, 4), round(v[2] / W, 4), round(v[3] / H, 4)] for k, v in L["rects"].items()},
                              "interior": "window pillars + below the dash line (by eye)" if name == "cockpit" else "ship occluder: thresholded hull of the capture, stars removed",
                              "permittedFraction": round(float(allowed.mean()), 4),
                              "cruiseP05": {"correct (standard tier)": {"permitted": metric(base, good, allowed), "hudWidgets": metric(base, good, core), "interior": metric(base, good, inn), "centreEllipse": metric(base, good, ell)},
                                            "forbidden (r1 tier, no mask, full-screen wash)": {"permitted": metric(base, bad, allowed), "hudWidgets": metric(base, bad, core), "interior": metric(base, bad, inn)},
                                            "tiersPermittedArea": tiers}}
    Image.fromarray((hud * 255).astype(np.uint8)).save(os.path.join(OUT, "masks", "hud_%s_ref.png" % name)); Image.fromarray((inn * 255).astype(np.uint8)).save(os.path.join(OUT, "masks", "%s_%s_ref.png" % ("interior" if name == "cockpit" else "occluder", name)))
    # ---------------------------------------------------------------- board: reference | masks | correct | forbidden (+ expanded panel inset)
    pw = 760; ph = pw * H // W; k = pw / W
    a = Image.fromarray(img).resize((pw, ph), Image.LANCZOS); da = ImageDraw.Draw(a)
    for nm, (x0, y0, x1, y1) in L["rects"].items(): da.rectangle((x0 * k, y0 * k, x1 * k, y1 * k), outline=(255, 90, 60), width=2); da.text((x0 * k + 4, y1 * k + 2), nm, font=F(13), fill=(255, 140, 110))
    vis = np.dstack([np.clip(hud, 0, 1), np.zeros_like(hud), np.clip(inn, 0, 1) * .8]) * .75 + FX.lin(img) * .25; vis = np.where((allowed > .5)[..., None], FX.lin(img) * .6 + np.array([.0, .05, .0]), vis)
    b = Image.fromarray(FX.enc(vis)).resize((pw, ph), Image.LANCZOS); db = ImageDraw.Draw(b)
    for t in range(0, 360, 6):
        a0, a1 = math.radians(t), math.radians(t + 3); db.line([((fr.CX + fr.RX * math.cos(a0)) * k, (fr.CY + fr.RY * math.sin(a0)) * k), ((fr.CX + fr.RX * math.cos(a1)) * k, (fr.CY + fr.RY * math.sin(a1)) * k)], fill=(120, 220, 120), width=1)
    if name == "external":
        x0, y0, x1, _ = L["rects"]["operations"]; db.rectangle((x0 * k, y0 * k, x1 * k, 0.78 * H * k), outline=(255, 210, 80), width=2); db.text((x0 * k - 150, 0.78 * H * k - 18), "操作页展开时（示意）", font=F(13), fill=(255, 210, 80))
    c = Image.fromarray(FX.enc(good)).resize((pw, ph), Image.LANCZOS); dd = Image.fromarray(FX.enc(bad)).resize((pw, ph), Image.LANCZOS)
    BW = 2 * pw + 36; BH = 2 * ph + 190; im = Image.new("RGB", (BW, BH), (246, 246, 242)); d = ImageDraw.Draw(im)
    d.text((12, 10), "TRANSIT-01 r2 · HUD 保护区（%s 视角）· 底图 = 历史 MAIN173 截图 %s，只作布局参考，不是新实机" % ({"cockpit": "驾驶座", "external": "外部"}[name], L["file"]), font=F(17), fill=(20, 30, 34))
    for i, (pic, t) in enumerate(((a, "参考矩形（未来由实际 Slate 矩形 / DPI 每帧计算）"), (b, "红 = HUD 保护（含 %d px 余量 + %d px 羽化，按 DPI 缩放）· 蓝 = %s · 绿 = 允许 · 绿虚线 = 中央椭圆候选" % (MARGIN, FEATHER, "座舱内部" if name == "cockpit" else "船体遮挡")),
                                 (c, "正确：巡航层 p = 0.5（标准档）只进允许区（舱外 / 船后）"), (dd, "禁止：r1 密度、不加遮罩 + 整屏染色，压住 HUD 和%s" % ("座舱" if name == "cockpit" else "船体")))):
        x, y = 12 + (i % 2) * (pw + 12), 44 + (i // 2) * (ph + 40); im.paste(pic, (x, y + 20)); d.text((x, y), t, font=F(13), fill=(20, 30, 34))
    if True:
        x, y = 12 + pw + 12, 44 + ph + 40; d.line((x, y + 20, x + pw, y + 20 + ph), fill=(220, 40, 40), width=4); d.line((x + pw, y + 20, x, y + 20 + ph), fill=(220, 40, 40), width=4)
    m_ = REPORT["layouts"][name]["cruiseP05"]; ok_ = m_["correct (standard tier)"]; tr = m_["tiersPermittedArea"]
    d.text((12, BH - 76), "亮度口径（显示线性相对亮度 L，WCAG 定义；同一帧开 / 关效果层之差 ΔL）：标准档 允许区均值 %.4f、p95 %.4f；HUD 控件区 %.4f；%s %.4f；中央椭圆 %.4f（屏幕装饰为 0）" % (
        ok_["permitted"]["deltaLmean"], ok_["permitted"]["deltaLp95"], ok_["hudWidgets"]["deltaLmean"], "座舱区" if name == "cockpit" else "船体区", ok_["interior"]["deltaLmean"], ok_["centreEllipse"]["deltaLmean"]), font=F(13), fill=(20, 30, 34))
    d.text((12, BH - 52), "分档（允许区均值 / p95）：r1 %.3f / %.3f · 标准 %.3f / %.3f · 低 %.3f / %.3f · 关 0 / 0" % (tr["r1"]["deltaLmean"], tr["r1"]["deltaLp95"], tr["standard"]["deltaLmean"], tr["standard"]["deltaLp95"],
        tr["low"]["deltaLmean"], tr["low"]["deltaLp95"]), font=F(13), fill=(20, 30, 34))
    d.text((12, BH - 28), "以上是 CPU 概念估算（基于历史截图），不是 GPU 实测；矩形与遮挡只作参考，舱内仪表、窗框、文字和步行视角一律不染色", font=F(13), fill=(90, 98, 106))
    im.save(os.path.join(OUT, "boards", "TRANSIT-01-r2-hud-%s.png" % name))
json.dump(REPORT, open(os.path.join(OUT, "data", "hud-protection-reference.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("HUD_OK", {k: (v["cruiseP05"]["correct (standard tier)"]["hudWidgets"]["deltaLmean"], {t: (x["deltaLmean"], x["deltaLp95"]) for t, x in v["cruiseP05"]["tiersPermittedArea"].items()}) for k, v in REPORT["layouts"].items()})
