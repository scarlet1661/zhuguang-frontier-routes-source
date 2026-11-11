# ART-UI-14 quantum chain staging-p1 (Claude, MAIN440): builds the single HTML entry (template + adapter.js + work/quantum.json) and the backup
# item: the three route-state marks and two chain examples as editable SVG, with the same geometry the page and slate-params.json use.
# The three quantum textures are not embedded: the page loads them by relative path from the frozen ART-FLIGHT-01 package.
# Usage: python qc_build.py <work dir> <out html>
import sys, os, json
W, OUT = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(os.path.join(W, 'quantum.json'), encoding='utf-8')); html = open(os.path.join(HERE, 'quantum.template.html'), encoding='utf-8').read(); ad = open(os.path.join(HERE, 'adapter.js'), encoding='utf-8').read()
assert html.count('/*@DATA@*/{}') == 1 and html.count('/*@ADAPTER@*/') == 1 and '</script' not in ad
open(OUT, 'w', encoding='utf-8', newline='\n').write(html.replace('/*@ADAPTER@*/', ad).replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
K = D['installed']['colours']; MARK = {'unit': 'fractions of the mark side s', 'current': {'fill': 'teal', 'rect': [0, 0, 1, 1]}, 'done': {'stroke': 'sub', 'strokeWidth': 0.12, 'frame': [0.06, 0.06, 0.88, 0.88], 'polyline': [[0.24, 0.52], [0.43, 0.72], [0.78, 0.28]]}, 'next': {'stroke': 'dim', 'strokeWidth': 0.08, 'frame': [0.04, 0.04, 0.92, 0.92]},
        'grayscale': 'solid block / frame with an inner stroke / thin empty frame: three different amounts of ink, readable without colour', 'reducedMotion': 'the marks never animate'}
def mark(x, y, s, state, grey=False):
    c = {'teal': '#b4b4b4' if grey else K['teal'], 'sub': '#9a9a9a' if grey else K['sub'], 'dim': '#5f5f5f' if grey else K['dim']}
    if state == 'current': return '<rect x="%g" y="%g" width="%g" height="%g" fill="%s"/>' % (x, y, s, s, c['teal'])
    if state == 'done': w = max(2, s * .12); return '<rect x="%g" y="%g" width="%g" height="%g" fill="none" stroke="%s" stroke-width="%g"/><polyline points="%s" fill="none" stroke="%s" stroke-width="%g"/>' % (x + w / 2, y + w / 2, s - w, s - w, c['sub'], w, ' '.join('%g,%g' % (x + s * a, y + s * b) for a, b in MARK['done']['polyline']), c['sub'], w)
    w = max(1.5, s * .08); return '<rect x="%g" y="%g" width="%g" height="%g" fill="none" stroke="%s" stroke-width="%g"/>' % (x + w / 2, y + w / 2, s - w, s - w, c['dim'], w)
def chain(nodes, title):
    rh = 38; h = 70 + len(nodes) * rh; s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 %d" font-family="Microsoft YaHei, Noto Sans SC, sans-serif">' % h, '<rect width="520" height="%d" fill="%s"/>' % (h, K['bg']), '<text x="20" y="34" fill="%s" font-size="18">%s</text>' % (K['sub'], title)]
    for i, (label, state, port) in enumerate(nodes):
        cy = 60 + i * rh + rh / 2
        if i < len(nodes) - 1: s.append('<line x1="29" y1="%g" x2="29" y2="%g" stroke="%s" stroke-width="2"%s/>' % (cy + 11, cy + rh - 11, K['sub'] if nodes[i + 1][1] != 'next' else K['dim'], ' stroke-dasharray="4 5"' if nodes[i + 1][1] == 'next' else ''))
        s.append(mark(20, cy - 9, 18, state)); s.append('<text x="52" y="%g" fill="%s" font-size="%d" dominant-baseline="middle">%s</text>' % (cy, K['main'] if state == 'current' or (port and state != 'done') else K['sub'] if state == 'done' else K['dim'], 26 if port else 22, label))
    return '\n'.join(s + ['</svg>']) + '\n'
os.makedirs(os.path.join(W, 'marks'), exist_ok=True)
rows = ''.join('<g transform="translate(%d,60)">%s<text x="0" y="78" fill="%s" font-size="16">%s</text></g>' % (40 + i * 150, mark(0, 0, 48, st, g), '#9a9a9a' if g else K['sub'], lab) for g, base in ((False, 0), (True, 3)) for i, (st, lab) in enumerate((('done', '完成'), ('current', '当前'), ('next', '未到达')), base))
open(os.path.join(W, 'marks', 'route-state-marks.svg'), 'w', encoding='utf-8', newline='\n').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 170" font-family="Microsoft YaHei, Noto Sans SC, sans-serif"><rect width="960" height="170" fill="%s"/><text x="40" y="34" fill="%s" font-size="18">航段三态标记：左三个为原色，右三个为灰度</text>%s</svg>\n' % (K['bg'], K['sub'], rows))
open(os.path.join(W, 'marks', 'chain-two-legs.svg'), 'w', encoding='utf-8', newline='\n').write(chain([('启明港', 'done', True), ('量子 1', 'done', False), ('量子 2', 'current', False), ('远望站', 'next', True)], '合成两跳：第二段进行中'))
open(os.path.join(W, 'marks', 'chain-long-folded.svg'), 'w', encoding='utf-8', newline='\n').write(chain([('启明港', 'done', True), ('已完成 3 段', 'done', False), ('量子 4', 'current', False), ('量子 5', 'next', False), ('量子 6', 'next', False), ('远望站', 'next', True)], '合成长链（六段）：第四段进行中，已完成的折叠'))
json.dump(MARK, open(os.path.join(W, 'marks', 'mark-geometry.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('QC_BUILD', OUT, '%.0f KB' % (os.path.getsize(OUT) / 1e3), '+ marks 3 svg')
