# ART-UI-08-TITLE (Claude): builds the title page sample from the template and work/title.json. The key art stays a file (img/), the
# font is the repository's own (../../../../Assets/fonts/NotoSansSC.ttf).
# Usage: python build_title.py <template> <work dir> <out html>
import sys, os, json
TPL, W, OUT = sys.argv[1:4]
D = json.load(open(os.path.join(W, 'title.json'), encoding='utf-8'))
html = open(TPL, encoding='utf-8').read()
assert html.count('/*@DATA@*/{}') == 1
open(OUT, 'w', encoding='utf-8', newline='\n').write(html.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
print('BUILD_TITLE', OUT, '%.2f MB' % (os.path.getsize(OUT) / 1e6))
