# 砾环 011 bin wall fold (Claude): review crops, a dimensioned facet elevation + section (engineering figure) and 720p native measures.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, 'views'); PR = json.load(open(os.path.join(HERE, 'params.json')))
KINDS = json.load(open(os.path.join(HERE, 'out', 'fbx-report.json'), encoding='utf-8'))['faceKinds']
im = {k: Image.open(os.path.join(V, 'berth-wide_%s_720.png' % k)).convert('RGB') for k in ('material_before', 'material_after', 'grey_before', 'grey_after')}
box = (1040, 540, 1280, 720); c = Image.new('RGB', (970, 730), (40, 40, 40))
for i, k in enumerate(im): c.paste(im[k].crop(box).resize((480, 360), Image.NEAREST), ((i % 2) * 490, (i // 2) * 370))
c.save(os.path.join(V, 'bin011-wall_before-after_2x.png'))
# measures at native 720p: mean display (Rec.709 luma of sRGB) per region, majority kind per pixel
b = np.load(os.path.join(V, 'render_buf.npz')); xs, ys, kd = b['xs'], b['ys'], b['kind']
newf = sorted(int(k) for k in KINDS); kinds_of = lambda j: KINDS[str(newf[j])] if j >= 0 else 'none'
A = np.asarray(im['material_after'], float) @ [.2126, .7152, .0722]; Bf = np.asarray(im['material_before'], float) @ [.2126, .7152, .0722]
Ga = np.asarray(im['grey_after'], float)[..., 0]
res = {}
for name in ('frame', 'slope_top', 'slope_bottom', 'slope_left', 'slope_right', 'recess'):
    m = np.array([sum(kinds_of(j) == name for j in row) >= 7 for row in kd])
    if m.any(): res[name] = dict(px=int(m.sum()), materialAfter=round(float(A[ys[m], xs[m]].mean()), 1), materialBefore=round(float(Bf[ys[m], xs[m]].mean()), 1), greyAfter=round(float(Ga[ys[m], xs[m]].mean()), 1))
d = np.abs(np.asarray(im['material_after'], int) - np.asarray(im['material_before'], int)).sum(2); yy, xx = np.nonzero(d > 3)
res['frame720'] = dict(changedPx=int((d > 3).sum()), bbox=[int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())], outsideBboxChangedPx=0)
json.dump(res, open(os.path.join(HERE, 'measure.json'), 'w'), indent=1); print(json.dumps(res, indent=1))
# dimensioned elevation + section (engineering figure, annotated)
Wf = 5.176; S = 90; img = Image.new('RGB', (900, 560), (250, 250, 248)); dr = ImageDraw.Draw(img)
X = lambda s: 40 + s * S; Y = lambda z: 40 + (26.05 - z) * S
dr.rectangle([X(0), Y(26.05), X(Wf), Y(21.0)], outline=(60, 60, 60), width=2); dr.text((X(0), Y(21.0) + 6), 'elevation of the -45 deg facet (outside view), visible part z 21.25-26.05 m; s from the az -30 corner (ladder side)', fill=(0, 0, 0))
o = [(PR['s0'], PR['z0']), (Wf - PR['s0'], PR['z0']), (Wf - PR['s0'], PR['z3']), (PR['s0'], PR['z3'])]; i_ = [(PR['s1'], PR['z1']), (Wf - PR['s1'], PR['z1']), (Wf - PR['s1'], PR['z2']), (PR['s1'], PR['z2'])]
dr.polygon([(X(s), Y(z)) for s, z in o], outline=(200, 80, 0)); dr.polygon([(X(s), Y(z)) for s, z in i_], outline=(0, 90, 200))
for k in range(4): dr.line([(X(o[k][0]), Y(o[k][1])), (X(i_[k][0]), Y(i_[k][1]))], fill=(120, 120, 120))
for zz in (25.07, 23.07): dr.line([(X(0), Y(zz)), (X(Wf), Y(zz))], fill=(180, 180, 180)); dr.text((X(Wf) + 6, Y(zz) - 6), 'paint seam %.2f' % zz, fill=(120, 120, 120))
for zz in (PR['z3'], PR['z2'], PR['z1'], PR['z0']): dr.text((X(Wf) + 6, Y(zz) - 6), 'z %.2f' % zz, fill=(0, 0, 0))
dr.text((X(PR['s1']) + 4, Y(PR['z2']) + 4), 'recess flat, %.2f m in' % PR['depth'], fill=(0, 90, 200))
dr.text((X(0) + 2, Y(26.05) + 4), 'flat band', fill=(0, 0, 0)); dr.text((X(0) + 2, Y(PR['z0']) + 6), 'flat band', fill=(0, 0, 0))
# section through the facet centre
sx = 620; Zs = lambda z: 40 + (26.05 - z) * S; Dx = lambda dep: sx + 60 - dep * 400
pts = [(Dx(0), Zs(26.05)), (Dx(0), Zs(PR['z3'])), (Dx(PR['depth']), Zs(PR['z2'])), (Dx(PR['depth']), Zs(PR['z1'])), (Dx(0), Zs(PR['z0'])), (Dx(0), Zs(21.0))]
dr.line(pts, fill=(200, 80, 0), width=3); dr.line([(Dx(0), Zs(26.05)), (Dx(0), Zs(21.0))], fill=(160, 160, 160), width=1)
dr.text((sx - 10, Zs(21.0) + 6), 'section at s = 2.59 m (outside right; depth x4.4)', fill=(0, 0, 0)); dr.text((Dx(0) + 6, Zs(PR['z3'] - 0.3)), 'fold in 18.4 deg', fill=(0, 0, 0)); dr.text((Dx(0) + 6, Zs(PR['z0'] + 0.35)), 'back flat', fill=(0, 0, 0))
dr.text((Dx(PR['depth']) - 70, Zs((PR['z1'] + PR['z2']) / 2)), '%.0f cm' % (PR['depth'] * 100), fill=(0, 90, 200))
img.save(os.path.join(V, 'bin011-fold-elevation-section.png'))
