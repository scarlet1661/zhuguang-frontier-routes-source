# ART-UI-07-HELM-PROJECTION P1 (Claude, MAIN302): builds the single-file manual-approach sample. Embeds Barlow Semi Condensed (SIL OFL
# 1.1, Starship-Interior/Assets/fonts), the cleaned MAIN301 backdrops at both sizes (prep_views.py: the seat's cockpit with the sky, the
# window's stars and glow, and 远望站 and the two beacons as sprites), the window panes, the two docked backdrops of ART-UI-07 and the
# MAIN303 native approach frames (Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-07-approach-main303.json).
# Sprite places on the approach (metres, berth at 0,0, centreline = z) follow from where the shot shows them, taken from the centreline
# 296 m out with a 90 deg lens: x = depth * (screen x - 960) / 960, z = depth - 296. The depths are assumptions, to be sampled.
# Usage: python build_projection.py <游戏 root> <template> <views dir> <out html> <real frames dir (prep_real.py)>
import sys, os, base64, json
ROOT, TPL, VIEWS, OUT, REALDIR = sys.argv[1:6]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts')
BGDIR = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-07-ui-directions-v1', 'work', 'sample', 'bg')
b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode('ascii')
faces = ''.join('@font-face{font-family:"Barlow SC";font-weight:%d;font-style:normal;src:url(data:font/ttf;base64,%s) format("truetype")}\n' % (w, b64(os.path.join(FONTS, n)))
                for w, n in ((400, 'BarlowSemiCondensed-Regular.ttf'), (600, 'BarlowSemiCondensed-SemiBold.ttf')))
bg = {}
for r in (1080, 720):
    bg['seat-%d' % r] = 'data:image/jpeg;base64,' + b64(os.path.join(VIEWS, 'seat-%d-sky.jpg' % r))
    for n in ('stars', 'glow'):
        bg['seat-%s-%d' % (n, r)] = 'data:image/jpeg;base64,' + b64(os.path.join(VIEWS, 'seat-%d-%s.jpg' % (r, n)))
    for i in range(3):
        bg['seat-obj%d-%d' % (i, r)] = 'data:image/png;base64,' + b64(os.path.join(VIEWS, 'seat-%d-obj%d.png' % (r, i)))
    bg['chase-%d' % r] = 'data:image/jpeg;base64,' + b64(os.path.join(VIEWS, 'chase-%d.jpg' % r))
bg.update({n: 'data:image/jpeg;base64,' + b64(os.path.join(BGDIR, n + '.jpg')) for n in ('dock-cockpit', 'dock-external')})
views = json.load(open(os.path.join(VIEWS, 'views.json'), encoding='utf-8'))
SHOT = 296
# 远望站 at the berth, anchored on the berth straight ahead; beacon A assumed 90 m in front of the berth (the align point's distance),
# beacon B 150 m in front; their screen anchors are the centres of their pixels in the shot
sprites = []
for i, depth, anchor, kmax in ((0, SHOT, [960, 540], 2.5), (1, 206, views['seat-1080-obj1.png']['centre1080'], 4), (2, 146, views['seat-1080-obj2.png']['centre1080'], 4)):
    sprites.append({'anchor': anchor, 'f0': depth, 'pos': [round(depth * (anchor[0] - 960) / 960, 2), depth - SHOT], 'kmax': kmax, 'keep': i == 0})
world = {'panes': views['seat-1080-obj.png']['panes1080'], 'shot': SHOT, 'sprites': sprites}
# the MAIN303 native frames (two real flights from one save) seed the scenes and the review frames
n303 = json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-07-approach-main303.json'), encoding='utf-8'))['frames']
# the real client frames of those instants, cleaned by prep_real.py, at both sizes, with their source, SHA and actual TravelCaption
real, meta = json.load(open(os.path.join(REALDIR, 'real.json'), encoding='utf-8')), {}
for n, info in real.items():
    bg[n[:-4]] = 'data:image/jpeg;base64,' + b64(os.path.join(REALDIR, n))
    meta.setdefault('%s-%s-%s' % (info['case'], info['event'], info['view']), {})[str(info['size'][1])] = {'source': info['source'], 'sha256': info['sourceSha256'],
                                                                                                    'travelCaption': info['travelCaption'], 'notice': info.get('noticePatched', False)}
html = open(TPL, encoding='utf-8').read()
assert '/*@FONTS@*/' in html and '/*@BG@*/{}' in html and '/*@WORLD@*/{}' in html and '/*@N303@*/[]' in html and '/*@REAL@*/{}' in html
html = (html.replace('/*@FONTS@*/', faces).replace('/*@BG@*/{}', json.dumps(bg)).replace('/*@WORLD@*/{}', json.dumps(world))
        .replace('/*@N303@*/[]', json.dumps(n303, ensure_ascii=False)).replace('/*@REAL@*/{}', json.dumps(meta, ensure_ascii=False)))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('BUILD_APPROACH', OUT, os.path.getsize(OUT), json.dumps(sprites))
