# ART-GP-007 (Claude, concept) board 1: the opponent interceptor (proportion model from gp007_common) against the real K-01 triangles,
# same scale in side / top / front, plus shaded 3/4 views with a 1.8 m person. CPU z-buffer, rendered at 2x and downsampled.
# Usage: python gp007_silhouette.py <k01_tris.npz> <k01.json> <out dir> <font ttf>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gp007_common as C
NPZ, JS, OUT, FONT = sys.argv[1:5]; F = lambda s: ImageFont.truetype(FONT, s); os.makedirs(OUT, exist_ok=True)
K = C.k01(NPZ, JS); IT, ITAG = C.soup(C.interceptor()); SS = 2
def shot(tris, tags, cols, v, scale):
    img, cov, zb, fr = C.render(tris, C.view(v), scale * SS, tags, colours=cols, pad=12 * SS); im = C.to_image(img, cov)
    return im.resize((im.width // SS, im.height // SS), Image.LANCZOS), fr
kb = K.reshape(-1, 3); ib = IT.reshape(-1, 3); kd, idim = kb.max(0) - kb.min(0), ib.max(0) - ib.min(0)
W, H = 1900, 1120; bd = Image.new("RGB", (W, H), (246, 246, 242)); d = ImageDraw.Draw(bd)
d.text((20, 14), "ART-GP-007 · 对手截击艇轮廓概念（设计预览，非 Unreal 实机；比例研究模型，不是可安装网格）", font=F(24), fill=(20, 30, 34))
d.text((20, 50), "左：与红隼 K-01 同比例的侧 / 顶 / 前视（K-01 = KestrelExterior.blend 当前外壳的真实三角，只读）；右：同比例 3/4 视图与 1.8 m 人形", font=F(15), fill=(70, 80, 84))
SC = 22; y = 96; KC, IC = C.K01COL, C.TAGCOL
for label, v in (("侧视（机头向右）", "side"), ("顶视（机头向右，左舷在上）", "top"), ("前视（迎面）", "front")):
    a, _ = shot(K, None, KC, v, SC); b, _ = shot(IT, ITAG, IC, v, SC); d.text((20, y), label + " · 1 m = %d px" % SC, font=F(15), fill=(20, 30, 34))
    bd.paste(a, (20, y + 22)); xb = 20 + a.width + 50; bd.paste(b, (xb, y + 22 + (a.height - b.height) // 2))
    if v == "side":
        for x0, im, txt in ((20, a, "K-01 实测 %.1f m" % kd[1]), (xb, b, "截击艇 约 %.1f m（比例假设）" % idim[1])):
            yy = y + 22 + a.height + 4; d.line((x0 + 12, yy, x0 + im.width - 12, yy), fill=(90, 98, 106), width=1)
            for xx in (x0 + 12, x0 + im.width - 12): d.line((xx, yy - 4, xx, yy + 4), fill=(90, 98, 106))
            d.text((x0 + im.width // 2 - 60, yy + 4), txt, font=F(13), fill=(30, 40, 44))
        y += 30
    y += a.height + 40
LX = 20 + int(kd[1] * SC) + 24 + 50 + int(idim[1] * SC) + 24 + 40          # right block starts after the ortho columns
OS = 26; ka, _ = shot(K, None, KC, (.75, .55, .45), OS); ia, _ = shot(IT, ITAG, IC, (.75, .55, .45), OS)
d.text((LX, 96), "3/4 视图（右前上方）· 1 m = %d px" % OS, font=F(15), fill=(20, 30, 34)); bd.paste(ka, (LX, 122)); d.text((LX + 10, 122 + ka.height), "红隼 K-01（玩家船，成熟现役：蓝灰）", font=F(14), fill=(30, 40, 44))
iy = 122 + ka.height + 40; bd.paste(ia, (LX, iy)); d.text((LX + 10, iy + ia.height), "对手截击艇（旧式改装候选：暖灰）", font=F(14), fill=(30, 40, 44))
px = LX + ia.width + 20; base = iy + ia.height - 30; hh = 1.8 * OS                                   # 1.8 m person at the same scale
d.ellipse((px - 4, base - hh, px + 4, base - hh + 8), fill=(60, 66, 74)); d.rounded_rectangle((px - 5, base - hh + 9, px + 5, base), 3, fill=(60, 66, 74)); d.text((px + 10, base - 16), "1.8 m", font=F(12), fill=(60, 66, 74))
NOTES = ["比例假设：截击艇长约 %.1f m（含主喷口）、宽 %.1f m、高 %.1f m（炮舱门展开时）。尺寸待 Codex 小样（总体策划 6.1：17 m 拦截艇只是比例假设）；K-01 实测 %.1f × %.1f × %.1f m，不缩放。" % (idim[1], idim[0], idim[2], kd[1], kd[0], kd[2]),
         "识别轮廓：俯视是“三叉”（中央长矛形机身 + 两侧外挂推进舱）；前视 / 后视是“H 形 + 背鳍”；侧视是低平长矛 + 后掠背鳍 + 机腹炮舱。",
         "红隼是紧凑楔形、后置双推进。两者在三个正交方向上的轮廓都不重合，不靠颜色区分。",
         "造型语言候选“旧式可靠（改装）”：暖灰厚板、外露管线、褪色识别色（飞船分级提案第 6 节）。阵营与标识留作运行时贴花面板，本包不定阵营。",
         "只做外观：没有可进入内饰；座舱玻璃只表示位置。不做整支舰队，只有这一型。",
         "本模型只是放样体比例研究：没有碰撞、挂点、LOD、材质。射界、武器挂点、目标碰撞、受损状态和特效预算由 Codex 冻结后，再做正式模型。"]
ny = max(y, iy + ia.height + 40) + 6
for i, n in enumerate(NOTES): d.text((20, ny + i * 25), "· " + n, font=F(15), fill=(30, 40, 44))
bd = bd.crop((0, 0, W, ny + len(NOTES) * 25 + 24)); bd.save(os.path.join(OUT, "GP007-silhouette.png"))
json.dump({"interceptorBoundsM": [ib.min(0).round(3).tolist(), ib.max(0).round(3).tolist()], "interceptorSizeM": idim.round(2).tolist(), "k01SizeM": kd.round(2).tolist(),
           "interceptorTriangles": int(len(IT)), "status": "proportion model for silhouettes only - size is an assumption pending Codex's sample"},
          open(os.path.join(OUT, "silhouette.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SILHOUETTE_OK", bd.size, idim.round(2).tolist())
