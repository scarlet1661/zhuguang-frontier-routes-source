# ART-UI-02-COLD-REPAIR (Claude): builds the single-file repair sample. Embeds Barlow Semi Condensed (SIL OFL 1.1), the P2 kit renders of
# every step (each checked against the SHA cr_prep.py wrote) and work/repair.json. Run cr_prep.py first.
# Usage: python build_repair.py <游戏 root> <template> <work dir> <out html>
import sys, os, base64, json, hashlib
ROOT, TPL, W, OUT = sys.argv[1:5]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts')
b64 = lambda b: base64.b64encode(b).decode('ascii')
faces = ''.join('@font-face{font-family:"Barlow SC";font-weight:%d;font-style:normal;src:url(data:font/ttf;base64,%s) format("truetype")}\n' % (w, b64(open(os.path.join(FONTS, n), 'rb').read()))
                for w, n in ((400, 'BarlowSemiCondensed-Regular.ttf'), (600, 'BarlowSemiCondensed-SemiBold.ttf')))
D = json.load(open(os.path.join(W, 'repair.json'), encoding='utf-8'))
img = {}
for r in D['routes'].values():
    for st in r:
        for e in st['files'].values():
            b = open(os.path.join(W, 'img', e['file']), 'rb').read()
            if hashlib.sha256(b).hexdigest() != e['sha256']: sys.exit('SHA differs: ' + e['file'])
            img[e['file']] = 'data:image/png;base64,' + b64(b)
html = open(TPL, encoding='utf-8').read()
for k in ('/*@FONTS@*/', '/*@IMAGES@*/{}', '/*@DATA@*/{}'):
    assert html.count(k) == 1, k
html = html.replace('/*@FONTS@*/', faces).replace('/*@IMAGES@*/{}', json.dumps(img)).replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False))
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('BUILD_REPAIR', OUT, len(img), 'images', '%.1f MB' % (os.path.getsize(OUT) / 1e6))
