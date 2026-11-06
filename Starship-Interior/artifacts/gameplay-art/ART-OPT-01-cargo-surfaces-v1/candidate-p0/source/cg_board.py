# ART-OPT-01 cargo surfaces (Claude): review board. A the primary item's two low-cost attempts (960 x 540 probes, right-bay crop x2) with the
# role-mask numbers and the stop conclusion; B the strap candidate, two same-camera groups (1080 and 720 F12, full frame + right-bay crop);
# C the check summary. Review board, not a player image. Usage: python cg_board.py <游戏 root> <candidate dir>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
ROOT, C = sys.argv[1:3]
FONTS = os.path.join(ROOT, "Starship-Interior", "artifacts", "freight-art-v132", "fonts", "HarmonyOS_Sans_SC", "HarmonyOS_Sans_SC_%s.ttf")
F = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, OK, AMB, RED = (14, 18, 22), (232, 238, 236), (176, 190, 190), (112, 128, 132), (94, 211, 197), (126, 200, 120), (230, 176, 80), (255, 80, 70)
J = lambda *p: json.load(open(os.path.join(C, *p), encoding="utf-8"))
S1, S2, K = J("logs", "probe-a1", "stats.json"), J("logs", "probe-a2", "stats.json"), J("data", "checks.json")
P1, P2, PF = J("logs", "probe-a1", "params.json"), J("logs", "probe-a2", "params.json"), J("source", "cg_params.json")
BW = 2200; im = Image.new("RGB", (BW, 3000), BG); d = ImageDraw.Draw(im)
def T(xy, s, w="Regular", px=17, col=INK): d.text(xy, s, font=F(w, px), fill=col)
def crop(path, box, z): c = Image.open(path).convert("RGB").crop(box); return c.resize((int(c.width * z), int(c.height * z)), Image.LANCZOS)
T((40, 26), "ART-OPT-01 货箱表面 候选 P0 · 1U 通用箱（CPU 候选，未安装；验证标记 false）", "Medium", 28)
T((40, 68), "主任务（箱壳 cmat_0002 / 上下护边 cmat_0000）两次低成本尝试无正常视距收益，按契约写结论停止、不推荐参数；备用（六段绑带 cmat_0004）交一组私有 MI 参数。", "Regular", 17, SUB)
y = 112
T((40, y), "A  主任务：两次低成本尝试（960 × 540、16 采样小样，右侧货位 2 倍裁切；同机位同曝光）", "Medium", 19); y += 34
x = 40
for lab, path in (("原状", ("logs", "probe-a1", "original_540.png")), ("尝试 1：箱壳 / 护边颜色 ×0.85，箱壳粗糙 0.66，护边金属 1.0", ("logs", "probe-a1", "main_540.png")),
                  ("尝试 2：箱壳颜色 ×0.92、粗糙 0.64、Broad 0.10；护边金属 1.0、粗糙 0.40", ("logs", "probe-a2", "main_540.png"))):
    c = crop(os.path.join(C, *path), (690, 250, 960, 480), 2.0); im.paste(c, (x, y + 26)); T((x, y), lab, "Regular", 14, SUB); x += c.width + 14
y += 26 + 460 + 16
rows = [("原状", S1["variants"]["original"]), ("尝试 1", S1["variants"]["main"]), ("尝试 2", S2["variants"]["a2_main"])]
T((60, y), "（显示亮度，角色蒙版内）", "Regular", 14, DIM); cols = [("箱壳中位", 300), ("护边中位", 470), ("护边高光 p90", 640), ("护边局部对比", 830), ("壳 / 边分离", 1030)]
for name, cx in cols: T((cx, y), name, "Medium", 14, SUB)
y += 26
for name, s in rows:
    T((60, y), name, "Medium", 15); vals = [s["shell"]["median"], s["rim"]["median"], s["rim"]["p90"], s["rim"]["localContrastMedian"], s["shellRimSeparation"]]
    for (cn, cx), v in zip(cols, vals): T((cx, y), ("%.4f" % v) if v < 0.01 else ("%.3f" % v), "Regular", 15, INK)
    y += 26
y += 8
for i, line in enumerate(["结论：尝试 1 只是整箱变暗，护边高光反而下降（p90 0.243 → 0.156）；尝试 2 与原状在正常视距几乎看不出差别（分离度 0.40 → 0.42）。按契约停止，不交主任务参数。",
                          "原因（只改参数做不到）：护边 Family 1 的粗糙度被着色器夹在 0.35–0.65，出不了利落金属高光；货舱反射环境偏暗，金属护边本来就渲成深色带（实拍同样）；",
                          "箱壳 Family 0 的细节贴图约 48 cm 一次重复、大尺度噪声约 31 cm 一块，F12 距离下看不出涂层颗粒。可见的变化只剩明暗，而契约不允许靠变亮或变暗取得辨认。"]):
    T((40, y), line, "Regular", 16, AMB if i == 0 else SUB); y += 28
y += 18
T((40, y), "B  备用：六段固定绑带（cmat_0004 → 私有 MI，只给 cpart_00470–00475）", "Medium", 19); y += 34
for h, box, z in (("1080", (1380, 500, 1920, 960), 1.0), ("720", (920, 333, 1280, 640), 1.5)):
    T((40, y), "%sp  F12 同机位：原状 / 候选（全图缩放 + 右侧货位裁切）" % h, "Medium", 16, SUB); y += 26; x = 40
    for v, lab in (("original", "原状"), ("strap", "候选")):
        full = Image.open(os.path.join(C, "previews", "raw", "%s_%s.png" % (v, h))).convert("RGB").resize((520, 293), Image.LANCZOS); im.paste(full, (x, y + 22)); T((x, y), lab, "Regular", 14, ACC if v == "strap" else DIM)
        x += 530
    for v in ("original", "strap"):
        c = crop(os.path.join(C, "previews", "raw", "%s_%s.png" % (v, h)), box, z); c = c.resize((int(c.width * 440 / c.height), 440), Image.LANCZOS); im.paste(c, (x, y + 22)); x += c.width + 10
    y += 22 + 470
o, cand = K["C_noNewResources"]["original"], K["C_noNewResources"]["candidate"]; E = K["E_strapIdentity"]
for line, col in [("参数（Tint 为写入 MI 的值，Unreal 按线性读取，与 install_runtime_cargo.py 现状同口径）：原 Tint (%.4f, %.4f, %.4f)、Broad %.2f → 候选 Tint (%.2f, %.2f, %.2f)、Broad %.2f；" % (*o["Tint"], o["Broad"], *cand["Tint"], cand["Broad"]), INK),
                  ("其余不变：Family 2、Metallic 0、Stain 0、Variation 0.19、Patterned 0、三张贴图。Family 2 的粗糙度由着色器定为 0.88 + 0.1 × 织纹，Roughness 参数不起作用，绑带本来就是低光泽。", SUB),
                  ("显示色：原 色相 %.0f° 饱和 %.2f（奶油色，像硬纸板）→ 候选 色相 %.0f° 饱和 %.2f（织带黄）；绑带仍比箱壳亮 %.1f 倍以上，绑带只在 secured 箱上，固定 / 未固定的识别不变。" % (
                      E["originalHueSatVal"][0], E["originalHueSatVal"][1], E["candidateHueSatVal"][0], E["candidateHueSatVal"][1], min(min(K["F_untouched"][h]["strapOverShellMedian"].values()) for h in ("1080", "720"))), SUB)]:
    T((40, y), line, "Regular", 16, col); y += 28
y += 16
T((40, y), "C  检查（data/checks.json）", "Medium", 19); y += 34
names = [("A_identities", "来源 / 原生资产 / MI / 实拍原图 SHA 与契约一致"), ("B_whitelist", "白名单：6 段绑带、cmat_0004、仅 supplies_S1_secured；loose 箱没有绑带槽；主任务不推荐参数"),
         ("C_noNewResources", "不增面、槽、贴图；母材质、Family、Metallic、Patterned、Stain 不变，只改 Tint / Broad"), ("D_inputsUnchanged", "货签图集、UV 表、batch_004、三张贴图与渲染输入一致"),
         ("E_strapIdentity", "黄色识别：显示色相 30–60°、饱和不低于原值；两档静帧绑带仍明显亮于箱壳"), ("F_untouched", "两档静帧中货签和箱壳 / 护边像素不受绑带改动影响")]
for k, txt in names:
    ok = K[k]["pass"]; T((60, y), txt, "Regular", 15, SUB); T((2080, y), "通过" if ok else "未过", "Medium", 15, OK if ok else RED); y += 28
y += 12
for s in ["· 限制：静帧是 v132 货舱 CPU 重建（Cycles），不是 Unreal 实机；M_Industrial 按 import_ship.py 原式重建，噪声的逐像素图样与 GPU 不同。真实反射、抗锯齿 / mip 和曝光由 Codex 实机验收。",
          "· 布局为对照用：下层 secured、上层与上架 loose，不代表真实装载单；运行时文字未绘制。"]:
    T((40, y), s, "Regular", 15, DIM); y += 26
im = im.crop((0, 0, BW, y + 20)); im.save(os.path.join(C, "previews", "cg-01-货箱表面候选对照.png")); print("CG_BOARD_OK", im.size)
