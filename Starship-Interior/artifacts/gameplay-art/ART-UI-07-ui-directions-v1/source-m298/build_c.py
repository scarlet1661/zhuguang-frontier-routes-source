# ART-UI-07 (Claude): builds the single-file workbench sample (direction C, MAIN298 order segment on the fourth version). Embeds Barlow Semi Condensed (SIL OFL 1.1,
# Starship-Interior/Assets/fonts) and the four prepared backgrounds as data URLs, so the page shows the same thing wherever it is opened.
# Usage: python build_c.py <游戏 root> <template> <bg dir> <out html>
import sys, os, base64, json
ROOT, TPL, BGDIR, OUT = sys.argv[1:5]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts')
b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode('ascii')
faces = ''.join('@font-face{font-family:"Barlow SC";font-weight:%d;font-style:normal;src:url(data:font/ttf;base64,%s) format("truetype")}\n' % (w, b64(os.path.join(FONTS, n)))
                for w, n in ((400, 'BarlowSemiCondensed-Regular.ttf'), (600, 'BarlowSemiCondensed-SemiBold.ttf')))
bg = {n: 'data:image/jpeg;base64,' + b64(os.path.join(BGDIR, n + '.jpg')) for n in ('arrive-cockpit', 'arrive-external', 'dock-cockpit', 'dock-external')}
html = open(TPL, encoding='utf-8').read()
assert '/*@FONTS@*/' in html and '/*@BG@*/{}' in html
html = html.replace('/*@FONTS@*/', faces).replace('/*@BG@*/{}', json.dumps(bg))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('BUILD_C', OUT, os.path.getsize(OUT))
