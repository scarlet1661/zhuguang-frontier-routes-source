# ART-UI-04-FIRST-INTERCEPTION (Claude): builds the sample page from the template and work/interception.json; frames stay files.
# Usage: python build_interception.py <template> <work dir> <out html>
import sys, os, json
TPL, W, OUT = sys.argv[1:4]
D = json.load(open(os.path.join(W, 'interception.json'), encoding='utf-8'))
html = open(TPL, encoding='utf-8').read(); assert html.count('/*@DATA@*/{}') == 1
open(OUT, 'w', encoding='utf-8', newline='\n').write(html.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
print('BUILD_INTERCEPTION', OUT, '%.2f MB' % (os.path.getsize(OUT) / 1e6))
