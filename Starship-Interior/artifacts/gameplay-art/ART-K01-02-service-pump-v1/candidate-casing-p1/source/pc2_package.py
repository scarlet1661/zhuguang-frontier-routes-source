# ART-K01-02 candidate-casing-p1 (Claude, MAIN739 C2): metrics from the same-camera CPU previews + package build in <pkg>.building, SHA256SUMS, rename.
# Usage: python -B pc2_package.py <run dir> <views dir> <pump artifact dir> <scratch dir with scripts>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
RUN, VIEWS, ART, SRC = sys.argv[1:5]
ROOT = r'C:\Users\A\Documents\ChatGPT\游戏'
PKG = os.path.join(ART, 'candidate-casing-p1'); BLD = PKG + '.building'
assert not os.path.exists(PKG), 'frozen package exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'reports', 'source'): os.makedirs(os.path.join(BLD, d))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
FONT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22)
# ---------------------------------------------------------------- metrics (id maps are half resolution: one id pixel = 4 frame pixels)
REP = json.load(open(os.path.join(RUN, 'data', 'build-report.json'), encoding='utf-8'))
MET = {"note": "Blender Cycles CPU previews (MAIN590 rig + PumpTopFill, AgX exposure 0, 96 samples); first-hit id maps at half resolution x 4"}
def lum(a): return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
for cam, h in (("service", 720), ("withdraw", 1080)):
    b = os.path.join(VIEWS, "PC_%s_before_%d" % (cam, h)); a = os.path.join(VIEWS, "PC_%s_after_%d" % (cam, h))
    ib, ia = np.load(b + "_ids.npz")["ids"], np.load(a + "_ids.npz")["ids"]; tb, ta = json.load(open(b + "_ids.json")), json.load(open(a + "_ids.json"))
    def mask(ids, table, pred): keys = [int(k) for k, v in table.items() if pred(v)]; return np.isin(ids, keys)
    mb = mask(ib, tb, lambda n: "1697" in n and "PumpCasing" in n); ma = mask(ia, ta, lambda n: n.startswith("SM_K0102_PumpCasing_C2"))
    A = np.asarray(Image.open(a + ".png").convert("RGB")).astype(float); Bm = np.asarray(Image.open(b + ".png").convert("RGB")).astype(float)
    d = np.abs(lum(A) - lum(Bm)); H, W = d.shape; big = d > 8; union = np.repeat(np.repeat(mb | ma, 2, 0), 2, 1)[:H, :W]
    MET[cam] = {"resolution": [W, H], "casingPixelsBefore": int(mb.sum() * 4), "casingPixelsAfter": int(ma.sum() * 4),
                "changedOver8of255": int(big.sum()), "changedShare": round(float(big.mean()) * 100, 2), "changedOutsideCasingUnion": int((big & ~union).sum()),
                "meanAbsChangeInUnion": round(float(d[union].mean()), 1)}
    sb = mask(ib, tb, lambda n: n == "REF_Socket"); sa = mask(ia, ta, lambda n: n == "REF_Socket"); core = "REF_Core_ready" if cam == "service" else "REF_Core_lifted"
    cb = mask(ib, tb, lambda n: n == core); ca = mask(ia, ta, lambda n: n == core); gained = ma & ~mb
    MET[cam].update({"socketPixelsBefore": int(sb.sum() * 4), "socketPixelsAfter": int(sa.sum() * 4), "corePixelsBefore": int(cb.sum() * 4), "corePixelsAfter": int(ca.sum() * 4),
                     "newCasingPixelsOverSocketOrCore": int((gained & (sb | cb)).sum() * 4),
                     "newCasingPixelsBy": {n: int((gained & mask(ib, tb, lambda x, n=n: x == n)).sum() * 4) for n in sorted(set(tb.values())) if (gained & mask(ib, tb, lambda x, n=n: x == n)).sum() > 0}})
if len(sys.argv) > 5 and sys.argv[5] == 'metrics':
    shutil.rmtree(BLD); print(json.dumps(MET, ensure_ascii=False, indent=1)); sys.exit(0)
json.dump(MET, open(os.path.join(BLD, 'reports', 'metrics.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
CROPW = (780, 360, 1460, 1000)
# ---------------------------------------------------------------- views: raw frames (no marks) + captioned pairs + one 2x crop marked as enlarged
for f in sorted(os.listdir(VIEWS)):
    if f.endswith('.png'): shutil.copy2(os.path.join(VIEWS, f), os.path.join(BLD, 'views', f))
shutil.copy2(os.path.join(VIEWS, 'render-log.json'), os.path.join(BLD, 'reports', 'render-log.json'))
def pair(cam, h, box, scale, out, cap):
    b = Image.open(os.path.join(VIEWS, "PC_%s_before_%d.png" % (cam, h))).convert("RGB"); a = Image.open(os.path.join(VIEWS, "PC_%s_after_%d.png" % (cam, h))).convert("RGB")
    if box: b, a = b.crop(box), a.crop(box)
    if scale != 1: b, a = b.resize((b.width * scale, b.height * scale), Image.LANCZOS), a.resize((a.width * scale, a.height * scale), Image.LANCZOS)
    w, hh = b.size; o = Image.new("RGB", (w * 2 + 12, hh + 40), (24, 26, 30)); o.paste(b, (0, 40)); o.paste(a, (w + 12, 40)); dr = ImageDraw.Draw(o)
    dr.text((10, 6), "现装 MAIN592 part_01700 · " + cap, fill=(230, 230, 230), font=FONT); dr.text((w + 22, 6), "C2 候选 LOD0 · " + cap, fill=(230, 230, 230), font=FONT)
    o.save(os.path.join(BLD, 'views', out))
pair("service", 720, None, 1, "pair-service-720.png", "CPU 预览，维修位原机位 720p 原大")
pair("withdraw", 1080, None, 1, "pair-withdraw-1080.png", "CPU 预览，提芯近景原机位 1080p 原大")
pair("service", 720, (540, 330, 840, 450), 2, "crop-service-clamp-2x.png", "CPU 预览，维修位局部放大 2 倍")
pair("withdraw", 1080, CROPW, 1, "crop-withdraw-socket-1x.png", "CPU 预览，提芯近景卡口与夹耳局部（原大裁切）")
# ---------------------------------------------------------------- files
for f in os.listdir(os.path.join(RUN, 'fbx')): shutil.copy2(os.path.join(RUN, 'fbx', f), os.path.join(BLD, 'fbx', f))
shutil.copy2(os.path.join(RUN, 'blend', 'K0102_PumpCasing_C2.blend'), os.path.join(BLD, 'blend', 'K0102_PumpCasing_C2.blend'))
shutil.copy2(os.path.join(RUN, 'data', 'build-report.json'), os.path.join(BLD, 'reports', 'build-report.json'))
for f in ('pc2_build.py', 'pc2_render.py', 'pc2_inspect.py', 'pc2_package.py', 'pc_swatch.py', 'swatches.json', 'fbx_raw.py', 'pi_fbx.py'): shutil.copy2(os.path.join(SRC, f), os.path.join(BLD, 'source', f))
for f in ('inspect.json', 'fbx-check.json'): shutil.copy2(os.path.join(SRC, 'c2pkg_' + f), os.path.join(BLD, 'reports', f))
# ---------------------------------------------------------------- binding
P590 = os.path.join(ART, 'candidate-p0'); B590 = json.load(open(os.path.join(P590, 'binding.json'), encoding='utf-8')); old = B590['parts']['part_01700']
lods = []
for l in range(3):
    fn = 'fbx/SM_K0102_PumpCasing_C2_LOD%d.fbx' % l; lods.append({"lod": l, "file": fn, "sha256": sha(os.path.join(BLD, *fn.split('/'))), "triangles": REP['lods']['LOD%d' % l]['triangles'], "segments": REP['lods']['LOD%d' % l]['segments']})
grp = B590['groups']['main']; newg = [grp['triangles'][i] - old['lods'][i]['triangles'] + lods[i]['triangles'] for i in range(3)]
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); CON = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Pump739Selection', 'concepts', 'C02-pump-C2-shoulder-clamp.png')
BIND = {
 "schema": "sp-binding/1", "task": "MAIN739 C2 fixed upper pump casing part_01700 (Claude); the base / saddle under part_01693 is Codex's",
 "request": {"path": "Starship-Unreal-Lab/Docs/ArtRequests.md", "section": "MAIN739", "sha256AtBuild": sha(AR)},
 "concept": {"path": "Starship-Unreal-Lab/Automation/Evidence/Pump739Selection/concepts/C02-pump-C2-shoulder-clamp.png", "sha256": sha(CON)},
 "baseline": {"installed": "/Game/Wayfarer/Inspection592/Pump/Meshes/part_01700 (MAIN592)", "package": "ART-K01-02-service-pump-v1/candidate-p0 (MAIN590)", "binding590sha256": sha(os.path.join(P590, 'binding.json')),
              "captures": ["Starship-Unreal-Lab/Automation/Evidence/PumpCore738r3/normal/shipping/720/pump-ready.png", "Starship-Unreal-Lab/Automation/Evidence/PumpCore738r3/normal/shipping/1080/pump-withdraw.png",
                           "Starship-Unreal-Lab/Automation/Evidence/PumpMount739r1/720/pump-ready.png", "Starship-Unreal-Lab/Automation/Evidence/PumpMount739r1/1080/pump-withdraw.png"],
              "codexBase": {"evidence": "Starship-Unreal-Lab/Automation/Evidence/PumpMount739r1", "lod0": "fbx/part_01693_LOD0.fbx", "lod0sha256": sha(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'PumpMount739r1', 'fbx', 'part_01693_LOD0.fbx')),
                            "use": "placed under both variants of the CPU previews; not part of this package; the barrel / saddle / bench contact is Codex's"}},
 "import": B590['import'],
 "material": {"slot": "MI_K0102_Pump", "asset": "/Game/Wayfarer/Inspection592/Pump/Materials/MI_K0102_Pump", "textures": "T_K0102_Pump_BC / T_K0102_Pump_ORM of MAIN590, unchanged (%s / %s)" % (B590['textures']['T_K0102_Pump_BC']['sha256'][:12], B590['textures']['T_K0102_Pump_ORM']['sha256'][:12]),
              "uv0": "flat swatches of the existing atlas (swatches.json): paint %s, dark steel %s (bolt thread), machined %s (band, ears, head, nut, seat, neck ends)" % tuple(str(json.load(open(os.path.join(SRC, 'swatches.json')))[k]['uv']) for k in ('paint', 'darkSteel', 'machined')),
              "uv1": "SourceProjection, MAIN590 rule", "newMaterialsOrTextures": 0},
 "parts": {"part_01700": {"name": "ServiceMesh_1697", "role": "PumpCasing", "origin": old['origin'], "pivot": "unchanged: model transform = the installed part (Lcl Rotation (0,0,180), UnitScaleFactor 100, raw metres)",
                          "slot": "MI_K0102_Pump", "lods": lods, "binding": old['binding'], "collision": "none (as installed)"}},
 "groupBudget": {"group": "main (MAIN590)", "budget": grp['budget'], "installed": grp['triangles'], "withC2Casing": newg, "within": all(newg[i] <= grp['budget'][i] for i in range(3))},
 "rollback": "point part_01700 back to /Game/Wayfarer/Inspection592/Pump/Meshes/part_01700 with slot MI_K0102_Pump (MAIN592 state); delete the three SM_K0102_PumpCasing_C2_LOD* meshes; no material or texture was added or changed",
 "flags": {"installed": False, "unrealVerified": False, "gpuVerified": False}}
json.dump(BIND, open(os.path.join(BLD, 'binding.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
shutil.copy2(os.path.join(SRC, 'README-casing-c2.md'), os.path.join(BLD, 'README.md'))
# ---------------------------------------------------------------- sums, freeze
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn:
        p = os.path.join(dp, f); rel = os.path.relpath(p, BLD).replace('\\', '/')
        if rel != 'SHA256SUMS.txt': rows.append((rel, sha(p)))
rows.sort(); open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
os.rename(BLD, PKG); print('PC2_PACKAGE_OK', sha(os.path.join(PKG, 'SHA256SUMS.txt')), len(rows) + 1, json.dumps(MET), json.dumps(BIND['groupBudget']), flush=True)
