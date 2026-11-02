# ART-UI-07-REFIT-VOYAGE (Claude): builds the sample - Barlow Semi Condensed (SIL OFL 1.1) and work/voyage.json inlined; the helm
# player images stay files next to it (img/helm-*.png, from rv_helm.py) and are referenced relatively.
# Usage: python build_voyage.py <游戏 root> <template> <work dir> <out html>
import sys, os, base64, json
ROOT, TPL, W, OUT = sys.argv[1:5]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts')
b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode('ascii')
faces = ''.join('@font-face{font-family:"Barlow SC";font-weight:%d;font-style:normal;src:url(data:font/ttf;base64,%s) format("truetype")}\n' % (w, b64(os.path.join(FONTS, n)))
                for w, n in ((400, 'BarlowSemiCondensed-Regular.ttf'), (600, 'BarlowSemiCondensed-SemiBold.ttf')))
D = json.load(open(os.path.join(W, 'voyage.json'), encoding='utf-8'))
H = json.load(open(os.path.join(W, 'helm.json'), encoding='utf-8'))
for n in H['images']:
    assert os.path.exists(os.path.join(os.path.dirname(OUT), 'img', n)), n
html = open(TPL, encoding='utf-8').read()
for k in ('/*@FONTS@*/', '/*@DATA@*/{}'):
    assert html.count(k) == 1, k
html = html.replace('/*@FONTS@*/', faces).replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False))
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('BUILD_VOYAGE', OUT, '%.2f MB' % (os.path.getsize(OUT) / 1e6), 'helm images', len(H['images']))
