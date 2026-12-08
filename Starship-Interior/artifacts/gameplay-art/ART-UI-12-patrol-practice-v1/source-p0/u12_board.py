# ART-UI-12 (Claude): review board. Every preset at 720 (the tighter tier) plus the three backup pages at 1080, each tile a scaled copy of
# the unannotated player image; the state name and the base's provenance (同时刻原图派生 / 示意) are written above the tile, never on it.
# Usage: python u12_board.py <source dir> <work dir> <font dir> <out png>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
SRC, W, FD, OUT = sys.argv[1:5]
SP = json.load(open(os.path.join(SRC, "u12_spec.json"), encoding="utf-8")); SH = json.load(open(os.path.join(W, "shots", "shots.json"), encoding="utf-8"))
f1 = ImageFont.truetype(os.path.join(FD, "HarmonyOS_Sans_SC_Medium.ttf"), 22); f2 = ImageFont.truetype(os.path.join(FD, "HarmonyOS_Sans_SC_Regular.ttf"), 16)
f0 = ImageFont.truetype(os.path.join(FD, "HarmonyOS_Sans_SC_Bold.ttf"), 30)
tiles = [(g["title"], sid, "720") for g in SP["groups"] for sid in g["states"]] + [(g["title"], sid, "1080") for g in SP["groups"] if g["id"][0] == "b" for sid in g["states"]]
TW, TH, LH, GAP, COLS = 960, 540, 64, 24, 2
rows = (len(tiles) + COLS - 1) // COLS; HEAD = 96
board = Image.new("RGB", (COLS * TW + (COLS + 1) * GAP, HEAD + rows * (TH + LH + GAP) + GAP), (11, 16, 19)); d = ImageDraw.Draw(board)
d.text((GAP, 22), "ART-UI-12 推进舱抢修演练 · 紧凑 HUD 与暂停／结果页（P0 候选，玩家图无标注；标注在图外）", font=f0, fill=(233, 239, 237))
d.text((GAP, 62), "前 13 格为 720p，后 3 格为 1080p 的备用页。底图为 Review385 原图派生，现装旧面板区域已处理；“示意”= 原图时刻或状态不同。", font=f2, fill=(167, 182, 184))
for i, (gt, sid, tier) in enumerate(tiles):
    c, r = i % COLS, i // COLS; x, y = GAP + c * (TW + GAP), HEAD + r * (TH + LH + GAP)
    lab = SH["base"]["%s/%s" % (tier, sid)]["label"]
    d.text((x, y + 4), "%s · %s · %sp" % (gt, SP["state"][sid]["title"], tier), font=f1, fill=(233, 239, 237))
    d.text((x, y + 36), lab, font=f2, fill=(255, 207, 138) if lab.startswith("示意") else (159, 176, 178))
    im = Image.open(os.path.join(W, "shots", tier, sid + ".png")).convert("RGB").resize((TW, TH), Image.LANCZOS); board.paste(im, (x, y + LH))
board.save(OUT, optimize=True); print("U12_BOARD", board.size, len(tiles), "tiles")
