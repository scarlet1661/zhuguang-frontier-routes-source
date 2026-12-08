#!/usr/bin/env python3
"""WEB-ART-02 程序化 PBR 贴图生成（可复现，固定随机种子）

依赖：Python 3.10+、numpy、Pillow
运行（交付根目录 WEB-ART-02-delivery/ 下）：
    python source/build_textures.py            # 重建 textures/ 下全部 12 张
    python source/build_textures.py KitShell   # 只重建指定材料
    python source/build_textures.py --include-stopped KitMetal   # 试验：生成已停止项（不属于交付）
参数：source/materials.json（每层波长/强度/粗糙度增减）

材料逻辑：每种表面 = 基底层（真实材料底色与固有粗糙度/金属度）
  → 工艺层（注塑咬花 / 橡胶模压粒 / 缎面喷砂 / 粉末橘皮，主要进法线与粗糙度）
  → 轻使用层（只降低粗糙度的大尺度光泽差，不改颜色、不加白边、不加污迹）。
不烘焙光照：BC 只含反照率，AO 只在工艺层凹处轻微下降（≥0.9）。
所有噪声为 FFT 周期带通噪声，在纹理边界天然连续（可无缝平铺）。
法线：DirectX（+G 指向 -V），由高度场周期差分得到，平面 = (128,128,255)。
"""
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((Path(__file__).parent / "materials.json").read_text(encoding="utf-8"))
TILE_MM = 1000.0  # 1 UV = 100 cm


def band_noise(n, wl_px, rng):
    """周期带通噪声：波长区间 wl_px=(最短,最长) 像素，零均值单位方差。"""
    white = rng.standard_normal((n, n))
    f = np.fft.fftfreq(n)
    fr = np.sqrt(f[None, :] ** 2 + f[:, None] ** 2)
    lo, hi = 1.0 / wl_px[1], 1.0 / wl_px[0]
    centre, width = np.sqrt(lo * hi), max(np.log(hi / lo) / 2, 0.45)  # ≥约 1 倍频程，避免窄带蠕虫纹
    with np.errstate(divide="ignore"):
        w = np.exp(-0.5 * (np.log(np.maximum(fr, 1e-9) / centre) / width) ** 2)
    w[0, 0] = 0.0
    out = np.real(np.fft.ifft2(np.fft.fft2(white) * w))
    return (out - out.mean()) / (out.std() + 1e-12)


def mm2px(wl_mm, n):
    return (wl_mm[0] / TILE_MM * n, wl_mm[1] / TILE_MM * n)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def normal_from_height(h, rms_slope):
    """周期中心差分；按目标 RMS 斜率缩放；DirectX 绿通道 = -dh/dy（图像 y 向下）。"""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    rms = np.sqrt((dx ** 2 + dy ** 2).mean()) + 1e-12
    k = rms_slope / rms
    nx, ny_dx, nz = -dx * k, -dy * k, np.ones_like(h)
    l = np.sqrt(nx ** 2 + ny_dx ** 2 + nz ** 2)
    return np.stack([nx / l, ny_dx / l, nz / l], -1)


def to_srgb(lin):
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)


def build(name, c):
    n = c["size"]
    rng = np.random.default_rng(c["seed"])
    # 1 基底层：颜色只有极低频的明度起伏（材料批次/厚度），不含色相噪声
    var = band_noise(n, mm2px(c["base"]["varWavelengthMm"], n), rng)
    albedo = np.array(c["base"]["linear"])[None, None, :] * (1 + c["base"]["valueVar"] * var)[..., None]
    rough = np.full((n, n), float(c["roughness"]))
    ao = np.ones((n, n))
    # 2 工艺层：高度 → 法线；凸起略粗糙，凹处 AO 轻降
    t = c["texture"]
    tex = band_noise(n, mm2px(t["wavelengthMm"], n), rng)
    if t.get("plateau", 0) > 0:  # 咬花：把凸起压成微平台
        tex = smoothstep(-t["plateau"], t["plateau"], tex) * 2 - 1
    height = tex.copy()
    rough += t["roughDelta"] * np.tanh(tex)
    ao -= t["aoDip"] * smoothstep(0.0, 1.5, -tex)
    nrm = normal_from_height(height, t["normalRmsSlope"])
    if "waviness" in c:  # 金属：低频成形起伏，单独叠加
        wv = c["waviness"]
        w = band_noise(n, mm2px(wv["wavelengthMm"], n), rng)
        nw = normal_from_height(w, wv["normalRmsSlope"])
        nrm = nrm + nw - np.array([0, 0, 1.0])
        nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    # 3 喷涂颗粒（只柜涂层）：稀疏、只改反照率明度
    if "speckle" in c:
        s = c["speckle"]
        g = band_noise(n, (1.2, 2.5), rng)
        thr = np.quantile(np.abs(g), 1 - s["density"])
        mask = smoothstep(thr, thr * 1.25, np.abs(g)) * np.sign(g)
        albedo *= (1 + s["valueDelta"] * mask)[..., None]
    # 4 轻使用层：大尺度、只降粗糙度，不改颜色
    sh = c["sheen"]
    m = band_noise(n, mm2px(sh["wavelengthMm"], n), rng)
    rough += sh["roughDelta"] * (0.5 + 0.5 * np.tanh(0.6 * m))  # 无阈值、无硬边
    rough = np.clip(rough, 0.08, 1.0)
    ao = np.clip(ao, 0.9, 1.0)
    metal = np.full((n, n), float(c["metallic"]))

    bc = np.uint8(np.rint(to_srgb(albedo) * 255))
    nm = np.uint8(np.rint((nrm * 0.5 + 0.5) * 255))
    orm = np.uint8(np.rint(np.stack([ao, rough, metal], -1) * 255))
    out = ROOT / "textures"
    out.mkdir(exist_ok=True)
    for ch, arr in (("BC", bc), ("N", nm), ("ORM", orm)):
        Image.fromarray(arr, "RGB").save(out / f"T_WA02_{name}_{ch}.png", optimize=True)
    return dict(id=name, size=n, bcMeanSRGB=bc.reshape(-1, 3).mean(0).round(1).tolist(),
                roughMinMeanMax=[round(float(x), 3) for x in (rough.min(), rough.mean(), rough.max())],
                aoMin=round(float(ao.min()), 3), metallic=c["metallic"])


if __name__ == "__main__":
    names = [k for k in CFG if not k.startswith("_")]
    args = sys.argv[1:]
    inc = "--include-stopped" in args
    only = [a for a in args if not a.startswith("--")]
    for k in names:
        if only and k not in only:
            continue
        if CFG[k].get("status") == "stopped" and not inc:
            print(json.dumps({"id": k, "skipped": "stopped", "reason": CFG[k].get("stoppedReason", "")}, ensure_ascii=False))
            continue
        print(json.dumps(build(k, CFG[k]), ensure_ascii=False))
