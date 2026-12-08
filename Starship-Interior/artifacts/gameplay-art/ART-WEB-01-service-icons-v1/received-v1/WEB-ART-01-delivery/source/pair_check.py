#!/usr/bin/env python3
"""易混淆图标对的小尺寸差异自检（作者自检，非玩家标定）。
依赖：Python 3.10+、Pillow、numpy。运行（成果根目录）：python3 source/pair_check.py
指标：alpha 覆盖的软 IoU（0=完全不同，1=完全相同）。仅作参考，不替代人工审图。"""
import itertools
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parent.parent
PAIRS = [("svc_market", "svc_supply"), ("svc_orders", "svc_ledger"), ("svc_upgrades", "svc_yard"),
         ("svc_upgrades", "svc_factory"), ("svc_yard", "svc_factory"), ("svc_crew", "svc_fleet"),
         ("svc_yard", "svc_build"), ("svc_yard", "svc_fleet"), ("svc_build", "svc_fleet"), ("svc_upgrades", "svc_supply")]
def a(i, s): return np.asarray(Image.open(ROOT / f"textures/{s}/{i}.png").getchannel("A"), dtype=float) / 255
def iou(x, y): return float(np.minimum(x, y).sum() / max(np.maximum(x, y).sum(), 1e-9))
ids = sorted(p.stem for p in (ROOT / "textures/16").glob("*.png"))
for s in (16, 24):
    print(f"[{s}px] 指定易混淆对:")
    for x, y in PAIRS:
        if x in ids and y in ids:
            print(f"  {x:18} vs {y:18} IoU={iou(a(x, s), a(y, s)):.3f}")
    worst = max(((iou(a(x, s), a(y, s)), x, y) for x, y in itertools.combinations(ids, 2)))
    print(f"  全部组合中最相近: {worst[1]} vs {worst[2]} IoU={worst[0]:.3f}")
