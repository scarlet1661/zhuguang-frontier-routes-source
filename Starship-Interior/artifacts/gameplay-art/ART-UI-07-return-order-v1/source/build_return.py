# ART-UI-07-RETURN-ORDER (Claude, MAIN309): builds the single-file return-order sample. Embeds Barlow Semi Condensed (SIL OFL 1.1),
# the 2 x 14 Return309 client PNGs byte for byte (each checked against the review's SHA256 here), and work/frames.json.
# Run prep_return.py first.
# Usage: python build_return.py <游戏 root> <template> <work dir> <out html>
import sys, os, base64, json, hashlib
ROOT, TPL, W, OUT = sys.argv[1:5]
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
FONTS = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts')
b64 = lambda b: base64.b64encode(b).decode('ascii')
faces = ''.join('@font-face{font-family:"Barlow SC";font-weight:%d;font-style:normal;src:url(data:font/ttf;base64,%s) format("truetype")}\n' % (w, b64(open(os.path.join(FONTS, n), 'rb').read()))
                for w, n in ((400, 'BarlowSemiCondensed-Regular.ttf'), (600, 'BarlowSemiCondensed-SemiBold.ttf')))
D = json.load(open(os.path.join(W, 'frames.json'), encoding='utf-8'))
img = {}
for t in ('720', '1080'):
    img[t] = {}
    for e in D['order']:
        r = D['frames'][e]['res'][t]; b = open(os.path.join(LAB, *r['png'].split('/')), 'rb').read()
        if hashlib.sha256(b).hexdigest() != r['sha256']: sys.exit('SHA differs: ' + r['png'])
        img[t][e] = 'data:image/png;base64,' + b64(b)
html = open(TPL, encoding='utf-8').read()
for k in ('/*@FONTS@*/', '/*@IMAGES@*/{}', '/*@DATA@*/{}'):
    assert html.count(k) == 1, k
html = html.replace('/*@FONTS@*/', faces).replace('/*@IMAGES@*/{}', json.dumps(img)).replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('BUILD_RETURN', OUT, '%.1f MB' % (os.path.getsize(OUT) / 1e6))
