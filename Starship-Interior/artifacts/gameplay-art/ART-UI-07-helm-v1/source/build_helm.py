# ART-UI-07-HELM (Claude): builds the single-file helm sample. Embeds Barlow Semi Condensed (SIL OFL 1.1, Starship-Interior/Assets/fonts)
# and the four backgrounds prepared for ART-UI-07 (work/sample/bg: two docked, two in flight), so the page plays the same anywhere.
# Usage: python build_helm.py <游戏 root> <template> <out html>
import sys, os, base64, json
ROOT, TPL, OUT = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts')
BGDIR = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-07-ui-directions-v1', 'work', 'sample', 'bg')
b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode('ascii')
faces = ''.join('@font-face{font-family:"Barlow SC";font-weight:%d;font-style:normal;src:url(data:font/ttf;base64,%s) format("truetype")}\n' % (w, b64(os.path.join(FONTS, n)))
                for w, n in ((400, 'BarlowSemiCondensed-Regular.ttf'), (600, 'BarlowSemiCondensed-SemiBold.ttf')))
bg = {n: 'data:image/jpeg;base64,' + b64(os.path.join(BGDIR, n + '.jpg')) for n in ('dock-cockpit', 'dock-external', 'arrive-cockpit', 'arrive-external')}
html = open(TPL, encoding='utf-8').read()
assert '/*@FONTS@*/' in html and '/*@BG@*/{}' in html
html = html.replace('/*@FONTS@*/', faces).replace('/*@BG@*/{}', json.dumps(bg))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('BUILD_HELM', OUT, os.path.getsize(OUT))
