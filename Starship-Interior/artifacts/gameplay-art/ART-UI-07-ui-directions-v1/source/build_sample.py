# ART-UI-07 (Claude): builds the single-file UI direction sample. Embeds Barlow Semi Condensed (SIL OFL 1.1, the copy already in
# Starship-Interior/Assets/fonts) as data URLs, because a page opened from disk may not load font files beside it; the Noto and Cascadia
# families come from the installed system fonts. Backgrounds stay as files in bg/ (prep_backgrounds.py).
# Usage: python build_sample.py <游戏 root> <template> <out html>
import sys, os, base64
ROOT, TPL, OUT = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts')
faces = ''
for weight, name in ((400, 'BarlowSemiCondensed-Regular.ttf'), (600, 'BarlowSemiCondensed-SemiBold.ttf')):
    data = base64.b64encode(open(os.path.join(FONTS, name), 'rb').read()).decode('ascii')
    faces += '@font-face{font-family:"Barlow SC";font-weight:%d;font-style:normal;src:url(data:font/ttf;base64,%s) format("truetype")}\n' % (weight, data)
html = open(TPL, encoding='utf-8').read()
assert '/*@FONTS@*/' in html
open(OUT, 'w', encoding='utf-8', newline='\n').write(html.replace('/*@FONTS@*/', faces))
print('BUILD_SAMPLE', OUT, os.path.getsize(OUT))
