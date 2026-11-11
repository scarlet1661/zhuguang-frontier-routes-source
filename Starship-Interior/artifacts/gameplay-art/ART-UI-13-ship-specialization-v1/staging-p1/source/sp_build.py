# ART-UI-13 ship specialization staging-p0 (Claude, MAIN436): builds the single-file sample from the template, Barlow Semi Condensed (SIL OFL 1.1),
# work/specialization.json and the two layout diagrams.
# Usage: python sp_build.py <游戏 root> <work dir> <out html>
import sys, os, base64, json
ROOT, W, OUT = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); FONTS = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts'); b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode('ascii')
faces = ''.join('@font-face{font-family:"Barlow SC";font-weight:%d;font-style:normal;src:url(data:font/ttf;base64,%s) format("truetype")}\n' % (w, b64(os.path.join(FONTS, n))) for w, n in ((400, 'BarlowSemiCondensed-Regular.ttf'), (600, 'BarlowSemiCondensed-SemiBold.ttf')))
D = json.load(open(os.path.join(W, 'specialization.json'), encoding='utf-8')); L = json.load(open(os.path.join(W, 'layouts.json'), encoding='utf-8')); html = open(os.path.join(HERE, 'specialization.template.html'), encoding='utf-8').read()
for k in ('/*@FONTS@*/', '/*@DATA@*/{}', '/*@LAYOUTS@*/{}'): assert html.count(k) == 1, k
html = html.replace('/*@FONTS@*/', faces).replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)).replace('/*@LAYOUTS@*/{}', json.dumps(L, ensure_ascii=False).replace('</', '<\\/'))
open(OUT, 'w', encoding='utf-8', newline='\n').write(html); print('SP_BUILD', OUT, '%.2f MB' % (os.path.getsize(OUT) / 1e6))
