# ART-K01-01 hull continuity prep (Claude, MAIN417 / MAIN418): the one range mark. numpy + PIL only, no render.
# A copy of the engineering MAIN416 original (starboard oblique, 1920x1080) with the outlines of the partition groups drawn on it. The outlines come
# from the per-pixel first-hit buffer of k7_scan.py (same camera as the original), so hidden parts of a group are not drawn. Pixels outside the
# outlines, the tags and the legend panel are the original's pixels, unchanged. The original file itself is only read.
# Usage: python k7_mark.py <游戏 root> <source dir> <ART-K01-01 dir> <out dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
G, SRC, ART, OUT = sys.argv[1:5]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
PR = json.load(open(os.path.join(SRC, 'k7_params.json'), encoding='utf-8')); R = json.load(open(os.path.join(OUT, 'scope.json'), encoding='utf-8')); VIEW = 'engOblique'
OP = gp(PR['originals'][VIEW]['path']); assert sha(OP) == PR['originals'][VIEW]['sha256']
img = np.asarray(Image.open(OP).convert('RGB')).copy(); H, W = img.shape[:2]; assert [W, H] == R['views'][VIEW]['resolution']
Z = np.load(os.path.join(OUT, 'idbuf.npz')); buf = Z['id_' + VIEW]; OWN = Z['own']; hk = int(Z['hull_part']); H0 = int(Z['hull_first']); nT = len(R['mapping']['sourceFaceOfBaseTriangle'])
hull = np.where(buf >= 0, OWN[np.maximum(buf, 0)], -1) == hk; tri = np.where(hull, buf - H0, -1)
P = R['partition']; B = R['blocks']
GROUPS = [  # tag, colour, line px, base triangles, legend text
 ('T1', (255, 0, 200), 3, [r[1] for r in R['blockFaces']['topFore']],
  'T1 顶部前段（建议首块）：%d 面，%.1f m²，%s 像素' % (B['topFore']['faces'], B['topFore']['areaM2'], format(B['topFore']['views'][VIEW]['pixels'], ','))),
 ('T2', (255, 138, 0), 2, [r[1] for r in R['blockFaces']['topAft']],
  'T2 顶部后段（备用准备）：%d 面，%s 像素' % (B['topAft']['faces'], format(B['topAft']['views'][VIEW]['pixels'], ','))),
 ('A', (0, 176, 80), 2, [r[1] for r in R['blockFaces']['starboardAftVisible']],
  'A 门后右舷可见部分（分区信息）：%d 面，%s 像素' % (B['starboardAftVisible']['faces'], format(B['starboardAftVisible']['views'][VIEW]['pixels'], ','))),
 ('F', (0, 144, 255), 2, R['protectedSets']['occupiedStarboardFore']['baseTriangles'], 'F 右舷门前 598 面：MAIN417 候选，未安装，不重复纳入'),
 ('M', (128, 64, 255), 2, R['protectedSets']['protectedModule0241']['baseTriangles'], 'M 舱顶模块带 mat_0241：%d 面，不动' % P['protectedModule0241']['faces']),
 ('D', (224, 0, 0), 2, R['protectedSets']['protectedDoorStairs']['baseTriangles'] + R['protectedSets']['protectedPending']['baseTriangles'],
  'D 门梯接触 %d 面与待工程 %d 面：不动' % (P['protectedDoorStairs']['faces'], P['protectedPending']['faces']))]
def erode(m, n):
    for _ in range(n):
        e = m.copy(); e[1:, :] &= m[:-1, :]; e[:-1, :] &= m[1:, :]; e[:, 1:] &= m[:, :-1]; e[:, :-1] &= m[:, 1:]; e[0, :] = e[-1, :] = False; e[:, 0] = e[:, -1] = False; m = e
    return m
def font(sz):
    for f in ('msyh.ttc', 'simhei.ttf', 'simsun.ttc'):
        p = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', f)
        if os.path.isfile(p): return ImageFont.truetype(p, sz)
    raise SystemExit('no CJK font found')
out = img.copy(); marked = np.zeros((H, W), bool); tags = []; counts = {}
for tag, col, wpx, tris, text in GROUPS:
    sel = np.zeros(nT + 1, bool); sel[np.array(tris, np.int64)] = True; m = sel[np.where(tri >= 0, tri, nT)]; counts[tag] = int(m.sum())
    if not m.any(): continue
    line = m & ~erode(m, wpx); out[line] = col; marked |= line
    ys, xs = np.nonzero(erode(m, 6) if erode(m, 6).any() else m); cy, cx = ys.mean(), xs.mean(); i = int(np.argmin((ys - cy) ** 2 + (xs - cx) ** 2)); tags.append((tag, col, int(xs[i]), int(ys[i])))
assert counts['T1'] == B['topFore']['views'][VIEW]['pixels'] and counts['T2'] == B['topAft']['views'][VIEW]['pixels'] and counts['F'] == P['occupiedStarboardFore']['views'][VIEW]['pixels']
im = Image.fromarray(out); dr = ImageDraw.Draw(im, 'RGBA'); ft = font(20); fs = font(17); fb = font(22)
for tag, col, x, y in tags:
    w = dr.textlength(tag, font=fb); box = [x - w / 2 - 6, y - 15, x + w / 2 + 6, y + 15]; dr.rectangle(box, fill=(16, 18, 22, 235), outline=col + (255,), width=2); dr.text((x - w / 2, y - 14), tag, font=fb, fill=(255, 255, 255, 255))
    marked[int(box[1]):int(box[3]) + 1, int(box[0]):int(box[2]) + 1] = True
lines = [g[4] for g in GROUPS]; st = R['blocks']['stern']
foot = ['像素数是各组在本机位 1080p 画面里实占的像素，不代表改善幅度。',
        'S 尾端 %d 面（分区信息）在本机位看不到。' % st['faces'],
        '范围标注（Claude，MAIN417/418），不是新截图：线框按安装态',
        '模型在同一机位逐像素求交得到，只画看得见的部分。',
        '底图：工程 MAIN416 实拍原图 starboard-oblique.png（1080p），',
        'SHA %s…；线框、标签和本说明以外的像素未改。' % PR['originals'][VIEW]['sha256'][:8]]
lh = 27; ph = 12 + lh * len(lines) + 8 + 23 * len(foot) + 10; pw = int(max([dr.textlength(t, font=ft) + 44 for t in lines] + [dr.textlength(t, font=fs) + 24 for t in foot])) + 12
x0 = 22; y0 = H - 18 - ph                                                                                         # lower left floor area: clear of the ship and of the game's own panels
assert pw <= 608 and not (buf[y0 - 12:y0 + ph + 1, x0:x0 + pw + 13] >= 0).any(), (ph, pw)
dr.rectangle([x0, y0, x0 + pw, y0 + ph], fill=(16, 18, 22, 255)); marked[y0:y0 + ph + 1, x0:x0 + pw + 1] = True; y = y0 + 10
for (tag, col, wpx, tris, text) in GROUPS:
    dr.rectangle([x0 + 12, y + 5, x0 + 32, y + 21], fill=col + (255,)); dr.text((x0 + 42, y), text, font=ft, fill=(240, 242, 245, 255)); y += lh
y += 8
for t in foot: dr.text((x0 + 12, y), t, font=fs, fill=(190, 196, 204, 255)); y += 23
res = np.asarray(im.convert('RGB')); assert np.array_equal(res[~marked], img[~marked]), 'pixels outside the marks changed'
OP2 = os.path.join(OUT, 'range-on-original.png'); Image.fromarray(res).save(OP2, optimize=True)
json.dump({'image': 'range-on-original.png', 'sha256': sha(OP2), 'size': [W, H], 'view': VIEW, 'original': PR['originals'][VIEW], 'groupPixels': counts,
           'changedPixels': int(marked.sum()), 'unchangedPixelsEqualOriginal': True, 'legendPanel': [x0, y0, x0 + pw, y0 + ph],
           'tags': {t[0]: [t[2], t[3]] for t in tags}}, open(os.path.join(OUT, 'mark-log.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K7_MARK_OK', counts, 'panel', [x0, y0, x0 + pw, y0 + ph], os.path.getsize(OP2))
