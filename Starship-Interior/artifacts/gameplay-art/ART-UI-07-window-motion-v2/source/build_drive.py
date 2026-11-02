# ART-UI-07-WINDOW-DRIVE (Claude, MAIN307 + MAIN308): builds the single-file continuous-drive sample. Embeds Barlow Semi Condensed
# (SIL OFL 1.1); the 2 x 311 client frames of the continuous run as prep_drive.py re-encoded them (frames.json lists both SHAs of
# each); run.json with each frame's helm fields (prep_helm308.py); the two re-flights' photos, as captured and readings-hidden, at
# 720p and 1080p (reflight.json lists every SHA); the source PNG paths, used only when a shot asks for the originals.
# Run prep_drive.py, then prep_helm308.py (it adds the helm fields to run.json), then this.
# Usage: python build_drive.py <游戏 root> <template> <work dir> <out html>
import sys, os, base64, json, hashlib
ROOT, TPL, W, OUT = sys.argv[1:5]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts')
b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode('ascii')
faces = ''.join('@font-face{font-family:"Barlow SC";font-weight:%d;font-style:normal;src:url(data:font/ttf;base64,%s) format("truetype")}\n' % (w, b64(os.path.join(FONTS, n)))
                for w, n in ((400, 'BarlowSemiCondensed-Regular.ttf'), (600, 'BarlowSemiCondensed-SemiBold.ttf')))
man = json.load(open(os.path.join(W, 'frames.json'), encoding='utf-8')); run = json.load(open(os.path.join(W, 'run.json'), encoding='utf-8'))
ref = json.load(open(os.path.join(W, 'reflight.json'), encoding='utf-8'))
assert all('helm' in f for f in run['frames']), 'run.json has no helm fields: run prep_helm308.py after prep_drive.py'
webp = lambda p, d: (lambda b: (hashlib.sha256(b).hexdigest() == d or sys.exit('SHA differs: ' + p)) and 'data:image/webp;base64,' + base64.b64encode(b).decode('ascii'))(open(p, 'rb').read())
fr, png = {}, {}
for v, info in man['views'].items():
    rows = info['frames']; assert [r['n'] for r in rows] == list(range(311))
    fr[v] = [webp(os.path.join(W, 'frames', v, '%04d.webp' % r['n']), r['webpSha256']) for r in rows]; png[v] = [r['png'] for r in rows]
fr['re'] = {}
for fl, F in ref['flights'].items():
    fr['re'][fl] = {}
    for p in F['photos']:
        for res, e in p['res'].items():
            fr['re'][fl].setdefault(res, {})[p['n']] = {var: webp(os.path.join(W, 'reflight', fl, res, 'f%04d-%s.webp' % (p['n'], var)), e['webpSha256'][var]) for var in ('orig', 'hidden')}
keep = ('n', 't', 'X', 'Z', 'd', 'v', 'yaw', 'auto', 'align', 'dock', 'in', 'helm')
R = {'events': run['events'], 'frames': [{k: f[k] for k in keep} for f in run['frames']], 'png': png, 'source': run['source'], 'helmSource': run['helmSource'],
     'reflight': {fl: {'name': F['name'], 'first': F['first'], 'V': F['V'],
                       'photos': [{k: p[k] for k in ('n', 'view', 'inputs', 'since', 'manualOrbit', 'hud')} | {'res': {r: {'png': e['png'], 'hiddenPng': e['hiddenPng']} for r, e in p['res'].items()}}
                                  for p in F['photos']]} for fl, F in ref['flights'].items()}}
html = open(TPL, encoding='utf-8').read()
for k in ('/*@FONTS@*/', '/*@FRAMES@*/{}', '/*@RUN@*/{}'):
    assert html.count(k) == 1, k
html = html.replace('/*@FONTS@*/', faces).replace('/*@FRAMES@*/{}', json.dumps(fr)).replace('/*@RUN@*/{}', json.dumps(R, ensure_ascii=False))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('BUILD_DRIVE', OUT, '%.1f MB' % (os.path.getsize(OUT) / 1e6))
