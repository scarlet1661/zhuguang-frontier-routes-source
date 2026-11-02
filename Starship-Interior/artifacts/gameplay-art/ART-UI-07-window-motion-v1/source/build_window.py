# ART-UI-07-WINDOW-MOTION (Claude, MAIN306): builds the single-file window-motion reference. Embeds Barlow Semi Condensed (SIL OFL 1.1),
# the run's real frames and the window layers (prep_window.py), the recovered projection (fit_cameras.py, fit_station.py) and the run's
# instants (Helm306/r2 approach-frames.json yaw1080: time, BerthOffset, speed and the heading from RightDegrees).
# Usage: python build_window.py <游戏 root> <template> <layers dir> <cameras.json> <station.json> <out html>
import sys, os, base64, json, math
ROOT, TPL, LAYERS, CAMS, STATION, OUT = sys.argv[1:7]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts')
b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode('ascii')
faces = ''.join('@font-face{font-family:"Barlow SC";font-weight:%d;font-style:normal;src:url(data:font/ttf;base64,%s) format("truetype")}\n' % (w, b64(os.path.join(FONTS, n)))
                for w, n in ((400, 'BarlowSemiCondensed-Regular.ttf'), (600, 'BarlowSemiCondensed-SemiBold.ttf')))
bg = {}
for n in sorted(os.listdir(LAYERS)):
    if n.endswith('.jpg') or n.endswith('.png'):
        bg[n[:-4]] = ('data:image/jpeg;base64,' if n.endswith('.jpg') else 'data:image/png;base64,') + b64(os.path.join(LAYERS, n))
cams = json.load(open(CAMS, encoding='utf-8')); st = json.load(open(STATION, encoding='utf-8')); win = json.load(open(os.path.join(LAYERS, 'window.json'), encoding='utf-8'))
frames = {f['event']: f for f in json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Helm306', 'r2', 'approach-frames.json'), encoding='utf-8'))['captures']['yaw1080']['frames'] if f['view'] == 'seat'}
run = {}
for e in ('auto', 'off_axis', 'corrected'):
    f = frames[e]; X, Y, Z = f['berthOffsetM']
    run[e] = {'t': f['localSeconds'], 'X': X, 'Z': Z, 'v': f['speedMps'], 'Yaw': math.atan2(X, Z) + math.radians(f['rightDeg']), 'right': f['rightDeg'], 'distance': f['distanceM']}
seat = cams['seat']; a = run['auto']; Fw = (-math.sin(a['Yaw']), -math.cos(a['Yaw'])); cx, cz = a['X'] + Fw[0] * seat['ahead'], a['Z'] + Fw[1] * seat['ahead']
def depth(P):
    return (P[0] - cx) * Fw[0] + (P[2] - cz) * Fw[1]
def screen_u(P):
    Rt = (math.cos(a['Yaw']), -math.sin(a['Yaw'])); return 960 + seat['focal1080'] * ((P[0] - cx) * Rt[0] + (P[2] - cz) * Rt[1]) / depth(P)
sprites = []
for key, L in win['layers']['1080']['sprites'].items():
    if key == 'station':
        continue
    P = cams['beacons'][key.replace('-', '/')]; sprites.append({'key': key, 'world': P, 'anchor': L['anchor1080'], 'z0': depth(P)})
SP = [0.0, seat['height'], st['stationZ']]                                                   # the station billboard on the centreline, at eye height
station = {'key': 'station', 'world': SP, 'anchor': [screen_u(SP), 540.0], 'z0': depth(SP)}
for e in run:                                                                                 # the chase camera trails the heading by its fitted offset
    run[e]['camYawOffset'] = cams['chase']['rig'][e]['yawOffsetRad']
cam = {'seat': seat, 'chaseFocal': cams['chase']['focal1080'], 'panes': win['layers']['1080']['panes1080'], 'sprites': [station] + sprites, 'station': station}
html = open(TPL, encoding='utf-8').read()
for k in ('/*@FONTS@*/', '/*@BG@*/{}', '/*@CAM@*/{}', '/*@RUN@*/{}'):
    assert k in html, k
html = html.replace('/*@FONTS@*/', faces).replace('/*@BG@*/{}', json.dumps(bg)).replace('/*@CAM@*/{}', json.dumps(cam)).replace('/*@RUN@*/{}', json.dumps(run))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('BUILD_WINDOW', OUT, os.path.getsize(OUT), json.dumps({'sprites': [(s['key'], [round(v, 1) for v in s['anchor']], round(s['z0'], 1)) for s in cam['sprites']], 'chaseFocal': cam['chaseFocal']}))
