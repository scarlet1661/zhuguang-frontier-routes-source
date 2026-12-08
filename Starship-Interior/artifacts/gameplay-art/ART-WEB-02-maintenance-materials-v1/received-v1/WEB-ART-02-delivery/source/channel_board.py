#!/usr/bin/env python3
"""材质通道板：每种材料 BC / N / ORM(分通道) 的 1:1 局部 + 2×2 平铺缩略（检查接缝）。
依赖 numpy、Pillow。运行：python source/channel_board.py → previews/channels.png
本图是贴图本身的展示，不是渲染，也不是游戏实拍。"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parent.parent
IDS = [i for i in ["KitShell", "KitRubber", "KitMetal", "CabinetCoat"] if (ROOT / "textures" / f"T_WA02_{i}_BC.png").exists()]
C = 200  # 1:1 裁切边长
def load(i, ch): return Image.open(ROOT / "textures" / f"T_WA02_{i}_{ch}.png").convert("RGB")
def main():
    cols = ["BC 1:1", "N 1:1", "AO (R)", "Rough (G, contrast x4)", "Metal (B)", "BC 2x2 tile"]
    W, H = 20 + len(cols) * (C + 12), 40 + len(IDS) * (C + 34)
    board = Image.new("RGB", (W, H), (24, 28, 32)); d = ImageDraw.Draw(board)
    d.text((20, 10), "WEB-ART-02 texture channels (maps only, not a render, not gameplay)", fill="white")
    for r, i in enumerate(IDS):
        y = 40 + r * (C + 34)
        d.text((20, y), i, fill=(220, 226, 230))
        bc, n, orm = load(i, "BC"), load(i, "N"), np.asarray(load(i, "ORM"), float)
        crop = lambda im: im.crop((0, 0, C, C))
        g = orm[:, :, 1]; gc = np.clip((g - g.mean()) * 4 + 128, 0, 255)
        tiles = [crop(bc), crop(n),
                 crop(Image.fromarray(np.uint8(orm[:, :, 0])).convert("RGB")),
                 crop(Image.fromarray(np.uint8(gc)).convert("RGB")),
                 crop(Image.fromarray(np.uint8(orm[:, :, 2])).convert("RGB"))]
        t2 = Image.new("RGB", (bc.width * 2, bc.height * 2))
        for a in (0, 1):
            for b in (0, 1): t2.paste(bc, (a * bc.width, b * bc.height))
        tiles.append(t2.resize((C, C), Image.LANCZOS))
        for k, im in enumerate(tiles):
            x = 20 + k * (C + 12)
            board.paste(im, (x, y + 16))
            if r == 0: d.text((x, 26), cols[k], fill=(170, 180, 186))
    (ROOT / "previews").mkdir(exist_ok=True)
    board.save(ROOT / "previews" / "channels.png"); print("previews/channels.png")
if __name__ == "__main__": main()
