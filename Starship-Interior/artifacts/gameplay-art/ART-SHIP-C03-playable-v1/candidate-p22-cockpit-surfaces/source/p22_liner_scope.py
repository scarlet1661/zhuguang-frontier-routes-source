# ART-SHIP-C03 MAIN516 backup (Claude): classify the first-hit rays of p22_liner_rays.py and compare, per class, the texture albedo the class samples
# with the luminance of the same pixels in the Detail511 ordinary-client 720p after frames (contract SHAs). Separates: geometric gaps (unlined hull
# seen from its inside), texture monotony (many pixels on few texels / one flat value) and lighting (normal albedo but dark in the game frame).
# Writes <out>/liner-scope.json and <out>/liner-seated-annotated.png. Usage: python p22_liner_scope.py <work> <out>
import sys, os, json, hashlib
import numpy as np
from PIL import Image, ImageDraw
WORK, OUT = sys.argv[1], sys.argv[2]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..'))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CT = json.load(open(os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-surface-main516.json'), encoding='utf-8'))
IMG = {i['state'].split('-')[0]: i for i in CT['baseline']['ordinaryImages'] if i['height'] == 720}
for i in IMG.values(): assert sha(i['path']) == i['sha256'], i['path']
P8 = os.path.join(SHIP, 'candidate-p8-interior-material', 'textures'); BC8 = np.asarray(Image.open(os.path.join(P8, 'T_C03_Interior_BC.png')).convert('RGB')) / 255.0
P20 = os.path.join(SHIP, 'candidate-p20-exterior-finish', 'textures'); BCX = np.asarray(Image.open(os.path.join(P20, 'T_C03_Exterior_BC.png')).convert('RGB')) / 255.0
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); luma = lambda rgb: lin(np.asarray(rgb)) @ [0.2126, 0.7152, 0.0722]
SIX = ('pilot_seat_base', 'pilot_seat_back', 'instrument_console', 'instrument_0_plane_support', 'instrument_1_plane_support', 'instrument_2_plane_support')
def cls(o, piece, slot, back, x, y, z):
    if o == 'nothing': return 'nothing'
    if o == 'Glass': return 'glass'
    if o == 'Deck': return 'deck'
    if o.startswith('SM_C03_Cooling'): return 'cooling'
    if o == 'Hull':
        if 830 <= x <= 1000 and z > 135 and slot == 'mat_0000': return 'windowFrame (hull brow / mullion)'
        return 'hullInsideUnlined' if back else 'hullOutside'
    if slot == 'mat_0003': return 'screens'
    if piece in SIX: return 'p22 pieces (seat / console / supports)'
    if piece == 'inner_liner': return 'liner (cockpit)' if x > 640 else 'liner (cabin)'
    if piece == 'windshield_reveal': return 'windshieldReveal'
    if piece.startswith('riser_'): return 'riser'
    if piece.startswith('bulkhead_fore'): return 'bulkheadFore'
    return 'interiorOther:' + piece
R = json.load(open(os.path.join(WORK, 'liner-rays.json'), encoding='utf-8')); REP = {'method': 'first hit of 320 x 180 rays per contract camera on the installed geometry; albedo = BC of the sampled texel (Interior / Deck: P8, hull: installed P20 exterior); game luminance = the same pixel block of the Detail511 720p ordinary after frame (contract SHA); lightingRatio = game luminance / albedo luminance',
                                                                                  'cameraNote': 'Detail511 capture camera = contract camera + 98.5 cm Z (ship actor placement); same relative pose', 'views': {}}
COLORS = {'hullInsideUnlined': (255, 60, 60), 'liner (cockpit)': (80, 220, 120), 'windshieldReveal': (255, 210, 60), 'windowFrame (hull brow / mullion)': (90, 150, 255), 'bulkheadFore': (220, 120, 255), 'riser': (255, 140, 40)}
for vn, v in R.items():
    game = np.asarray(Image.open(IMG[vn]['path']).convert('RGB')) / 255.0; H, Wd = game.shape[:2]; sy, sx = H / 180, Wd / 320
    grid = np.empty((180, 320), object); stats = {}
    for i, j, o, f, piece, slot, back, u, vv, x, y, z in v['rows']:
        c = cls(o, piece, slot, back, x, y, z); grid[j, i] = c
        blk = game[int(j * sy):int((j + 1) * sy), int(i * sx):int((i + 1) * sx)].reshape(-1, 3); g = float(luma(blk).mean())
        a = None
        if o in ('Interior', 'Deck') or o.startswith('SM_C03_Cooling'): a = float(luma(BC8[min(2047, int((1 - vv) * 2048)), min(2047, int(u * 2048))]))
        elif o == 'Hull': a = float(luma(BCX[min(2047, int((1 - vv) * 2048)), min(2047, int(u * 2048))]))
        st = stats.setdefault(c, {'rays': 0, 'game': [], 'alb': [], 'tex': set(), 'faces': set(), 'back': 0, 'x': [], 'y': [], 'z': [], 'pieces': {}})
        st['rays'] += 1; st['game'].append(g); st['back'] += back; st['faces'].add((o, f)); st['x'].append(x); st['y'].append(y); st['z'].append(z); st['pieces'][piece or slot or o] = st['pieces'].get(piece or slot or o, 0) + 1
        if a is not None: st['alb'].append(a); st['tex'].add((int(u * 2048) // 8, int(vv * 2048) // 8))
    out = {}
    for c, st in sorted(stats.items(), key=lambda kv: -kv[1]['rays']):
        g = np.array(st['game']); al = np.array(st['alb']) if st['alb'] else None
        out[c] = {'rays': st['rays'], 'share': round(st['rays'] / 57600, 4), 'faces': len(st['faces']), 'gameLumaMean': round(float(g.mean()), 4), 'gameLumaStd': round(float(g.std()), 4),
                  'albedoLumaMean': round(float(al.mean()), 4) if al is not None else None, 'albedoLumaStd': round(float(al.std()), 4) if al is not None else None,
                  'distinctTexelBins8px': len(st['tex']) if al is not None else None, 'lightingRatio': round(float(g.mean() / max(al.mean(), 1e-4)), 2) if al is not None else None,
                  'backFaceShare': round(st['back'] / st['rays'], 3), 'ueBox': [[round(float(np.min(st[k])), 1) for k in 'xyz'], [round(float(np.max(st[k])), 1) for k in 'xyz']] if c != 'nothing' else None,
                  'topSources': dict(sorted(st['pieces'].items(), key=lambda kv: -kv[1])[:6])}
    REP['views'][vn] = {'eye': v['eye'], 'target': v['target'], 'image': {'path': IMG[vn]['path'], 'sha256': IMG[vn]['sha256']}, 'classes': out}
    if vn == 'seated':
        im = Image.open(IMG[vn]['path']).convert('RGB'); ov = Image.new('RGB', im.size); dr = ImageDraw.Draw(ov)
        for j in range(180):
            for i in range(320):
                c = grid[j, i]
                if c in COLORS: dr.rectangle([int(i * sx), int(j * sy), int((i + 1) * sx) - 1, int((j + 1) * sy) - 1], fill=COLORS[c])
        mask = np.asarray(ov).any(2)[..., None]; a = np.asarray(im).astype(float); b = np.asarray(ov).astype(float); res = np.where(mask, a * 0.55 + b * 0.45, a).astype(np.uint8)
        im2 = Image.fromarray(res); d2 = ImageDraw.Draw(im2); y0 = 8
        for c, col in COLORS.items(): d2.rectangle([8, y0, 22, y0 + 12], fill=col); d2.text((28, y0), c, fill=(255, 255, 255)); y0 += 16
        d2.text((8, y0 + 4), 'MAIN516 backup: first-hit classes at the contract seated camera (Detail511 720p after frame, annotation only)', fill=(255, 255, 255))
        os.makedirs(OUT, exist_ok=True); im2.save(os.path.join(OUT, 'liner-seated-annotated.png'), optimize=True)
os.makedirs(OUT, exist_ok=True); json.dump(REP, open(os.path.join(OUT, 'liner-rays-summary.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for vn, v in REP['views'].items():
    print(vn); [print('  %-40s %5d %.3f game %.3f alb %s ratio %s bins %s back %.2f' % (c, s['rays'], s['share'], s['gameLumaMean'], s['albedoLumaMean'], s['lightingRatio'], s['distinctTexelBins8px'], s['backFaceShare'])) for c, s in v['classes'].items()]
