# ART-UI-09-RISK-CHAIN (Claude): builds the sample - Barlow Semi Condensed (SIL OFL 1.1) and work/chain.json. The flight frames stay
# beside the page in frames/ (the page loads them by relative path).
# Usage: python build_chain.py <游戏 root> <template> <work dir> <out html>
import sys, os, base64, json
ROOT, TPL, W, OUT = sys.argv[1:5]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts')
b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode('ascii')
faces = ''.join('@font-face{font-family:"Barlow SC";font-weight:%d;font-style:normal;src:url(data:font/ttf;base64,%s) format("truetype")}\n' % (w, b64(os.path.join(FONTS, n)))
                for w, n in ((400, 'BarlowSemiCondensed-Regular.ttf'), (600, 'BarlowSemiCondensed-SemiBold.ttf')))
D = json.load(open(os.path.join(W, 'chain.json'), encoding='utf-8'))
assert all(os.path.isfile(os.path.join(os.path.dirname(OUT), *f['file'].split('/'))) for f in D['flight'])
html = open(TPL, encoding='utf-8').read()
for k in ('/*@FONTS@*/', '/*@DATA@*/{}'):
    assert html.count(k) == 1, k
html = html.replace('/*@FONTS@*/', faces).replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False))
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('BUILD_CHAIN', OUT, '%.2f MB' % (os.path.getsize(OUT) / 1e6))
