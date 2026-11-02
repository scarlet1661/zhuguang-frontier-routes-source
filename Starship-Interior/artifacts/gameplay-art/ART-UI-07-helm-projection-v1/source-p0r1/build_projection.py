# ART-UI-07-HELM-PROJECTION (Claude): builds the single-file sample. Embeds Barlow Semi Condensed (SIL OFL 1.1, Starship-Interior/Assets/fonts),
# the cleaned MAIN301 seat / chase backdrops at both sizes (prep_views.py; the seat split into sky and window objects, with the window
# panes the objects are clipped to) and the two docked backdrops of ART-UI-07 for the workbenches.
# Usage: python build_projection.py <游戏 root> <template> <views dir> <out html>
import sys, os, base64, json
ROOT, TPL, VIEWS, OUT = sys.argv[1:5]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts')
BGDIR = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-07-ui-directions-v1', 'work', 'sample', 'bg')
b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode('ascii')
faces = ''.join('@font-face{font-family:"Barlow SC";font-weight:%d;font-style:normal;src:url(data:font/ttf;base64,%s) format("truetype")}\n' % (w, b64(os.path.join(FONTS, n)))
                for w, n in ((400, 'BarlowSemiCondensed-Regular.ttf'), (600, 'BarlowSemiCondensed-SemiBold.ttf')))
# the seat view is two layers: the stars with the cockpit (fixed) and the objects outside the window (远望站, its boom, the beacons)
bg = {'seat-%d' % r: 'data:image/jpeg;base64,' + b64(os.path.join(VIEWS, 'seat-%d-sky.jpg' % r)) for r in (1080, 720)}
bg.update({'seat-obj-%d' % r: 'data:image/png;base64,' + b64(os.path.join(VIEWS, 'seat-%d-obj.png' % r)) for r in (1080, 720)})
bg.update({n: 'data:image/jpeg;base64,' + b64(os.path.join(VIEWS, n + '.jpg')) for n in ('chase-1080', 'chase-720')})
bg.update({n: 'data:image/jpeg;base64,' + b64(os.path.join(BGDIR, n + '.jpg')) for n in ('dock-cockpit', 'dock-external')})
info = json.load(open(os.path.join(VIEWS, 'views.json'), encoding='utf-8'))['seat-1080-obj.png']
world = {'panes': info['panes1080'], 'anchor': [960, 540], 'dref': 296, 'smax': 2.5}
html = open(TPL, encoding='utf-8').read()
assert '/*@FONTS@*/' in html and '/*@BG@*/{}' in html and '/*@WORLD@*/{}' in html
html = html.replace('/*@FONTS@*/', faces).replace('/*@BG@*/{}', json.dumps(bg)).replace('/*@WORLD@*/{}', json.dumps(world))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('BUILD_PROJECTION', OUT, os.path.getsize(OUT))
