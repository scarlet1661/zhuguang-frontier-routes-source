# ART-UI-07-BERTH-HANDOFF (Claude, MAIN305): builds the single-file sample. Embeds Barlow Semi Condensed (SIL OFL 1.1, Starship-Interior/
# Assets/fonts); the layered seat view of MAIN301 for the stretches between instants (prep_views.py); the real client frames of the
# BR-002 run at both sizes (prep_real.py); that run's ten readings (Berth305/r2 handoff-frames.json); and its arrival state and measured
# unloading (Berth305/r2 stability native.json settlement305), from which each job's fetch and the grip / haul / return times are read.
# Sprite places on the approach follow from where the MAIN301 shot shows them (P1: depth assumed, to be sampled).
# Usage: python build_berth.py <游戏 root> <template> <views dir> <real dir> <out html>
import sys, os, base64, json
ROOT, TPL, VIEWS, REALDIR, OUT = sys.argv[1:6]
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); EV = os.path.join(LAB, 'Automation', 'Evidence', 'Berth305', 'r2')
FONTS = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts')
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
views = json.load(open(os.path.join(VIEWS, 'views.json'), encoding='utf-8'))
SHOT = 296
sprites = []
for i, depth, anchor, kmax in ((0, SHOT, [960, 540], 2.5), (1, 206, views['seat-1080-obj1.png']['centre1080'], 4), (2, 146, views['seat-1080-obj2.png']['centre1080'], 4)):
    sprites.append({'anchor': anchor, 'f0': depth, 'pos': [round(depth * (anchor[0] - 960) / 960, 2), depth - SHOT], 'kmax': kmax, 'keep': i == 0})
world = {'panes': views['seat-1080-obj.png']['panes1080'], 'shot': SHOT, 'sprites': sprites}
# the run's ten readings; both sizes come from separate runs of the same flow and must read the same
frames = json.load(open(os.path.join(EV, 'handoff-frames.json'), encoding='utf-8'))
KEEP = ('event', 'contract', 'dock', 'speedMps', 'docking', 'saveFailed', 'credits', 'stage', 'cargoBusy', 'cargoOnBoard', 'pending', 'received', 'deliveryButton', 'texts')
pick = lambda r: {e: {k: f[k] for k in KEEP} for e, f in frames[r]['frames'].items()}
n305 = pick('1080')
assert pick('720') == n305, 'the 720p and 1080p runs differ in their readings'
real, meta = json.load(open(os.path.join(REALDIR, 'real.json'), encoding='utf-8')), {}
for n, info in real.items():
    bg[n[:-4]] = 'data:image/jpeg;base64,' + b64(os.path.join(REALDIR, n))
    meta.setdefault(info['event'], {})[str(info['size'][1])] = {'source': info['source'], 'sha256': info['sourceSha256'], 'notice': info['noticePatched']}
# the arrival and the measured queue of the same run: jobs follow the phase samples (1 fetch, 2 grip, 3 loaded haul, 4 return, 5 final
# return, 0 home); a job's units are what leaves the hold at its grip
native = json.load(open(os.path.join(EV, 'stability', '122815-279742', 'native.json'), encoding='utf-8'))['settlement305']
arr, P = native['arrival'], native['phaseSamples']; terms = arr['contract_terms']
assert arr['flight']['dock'] == 'relay' and terms['destination'] == 'relay' and terms['instance'] == 'BR-002' and arr['credits'] == frames['1080']['creditsBefore']
jobs, grips, hauls, rets = [], [], [], []
for i, s in enumerate(P):
    if s['phase'] == 1:
        g, h, back, end = P[i + 1], P[i + 2], P[i + 3], P[i + 4]
        assert (g['phase'], h['phase'], back['phase'] in (4, 5), end['phase'] in (0, 1)) == (2, 3, True, True)
        jobs.append({'bay': s['slot'] - 1, 'units': g['onBoard'] - h['onBoard'], 'fetch': round(g['s'] - s['s'], 6)})
        grips.append(h['s'] - g['s']); hauls.append(back['s'] - h['s']); rets.append(end['s'] - back['s'])
for xs in (grips, hauls, rets):
    assert max(xs) - min(xs) < 1e-6, xs
c4 = {'credits': arr['credits'], 'terms': {'gross': terms['gross'], 'service': terms['service'], 'name': terms['name'], 'id': terms['instance']}, 'jobs': jobs,
      'grip': round(grips[0], 6), 'haul': round(hauls[0], 6), 'ret': round(rets[0], 6), 'stocks': arr['economy']['stocks']['relay'], 'ore': arr['economy']['hold']['ore'],
      'phaseSamples': P, 'unblockedSeconds': native['unblockedSeconds']}
assert c4['terms']['gross'] - c4['terms']['service'] == frames['1080']['creditsAfter'] - frames['1080']['creditsBefore']
html = open(TPL, encoding='utf-8').read()
for k in ('/*@FONTS@*/', '/*@BG@*/{}', '/*@WORLD@*/{}', '/*@N305@*/{}', '/*@REAL@*/{}', '/*@C4@*/{}'):
    assert k in html, k
html = (html.replace('/*@FONTS@*/', faces).replace('/*@BG@*/{}', json.dumps(bg)).replace('/*@WORLD@*/{}', json.dumps(world))
        .replace('/*@N305@*/{}', json.dumps(n305, ensure_ascii=False)).replace('/*@REAL@*/{}', json.dumps(meta, ensure_ascii=False))
        .replace('/*@C4@*/{}', json.dumps(c4, ensure_ascii=False)))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('BUILD_BERTH', OUT, os.path.getsize(OUT), len(n305), 'readings', len(meta), 'real instants', json.dumps({k: c4[k] for k in ('credits', 'jobs', 'grip', 'haul', 'ret')}))
