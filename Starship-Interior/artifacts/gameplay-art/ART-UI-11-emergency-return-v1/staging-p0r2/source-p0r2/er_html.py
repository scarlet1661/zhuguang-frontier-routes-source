# ART-UI-11 · 键盘小修 p0r2 (Claude): the p0r1 sample with the fixed template; no frame is redrawn. The states, hot areas and frame list
# are p0r1's (staging-p0r1/data/sample-states.json, frozen); frame paths are re-rooted so the page in staging-p0r2 loads p0r1's own frames
# from ../staging-p0r1/player/ and the reused ones from ../staging-p0/player/ as before.
# Usage: python er_html.py <package dir (ART-UI-11)> <work dir> <template>
import sys, os, json
K, W, TPL = sys.argv[1:4]
D = json.load(open(os.path.join(K, 'staging-p0r1', 'data', 'sample-states.json'), encoding='utf-8'))
for fid, by in D['paths'].items():
    for r, p in by.items():
        if p.startswith('player/'): by[r] = '../staging-p0r1/' + p
        assert by[r].startswith(('../staging-p0r1/player/', '../staging-p0/player/')) and os.path.exists(os.path.join(K, *by[r][3:].split('/'))), by[r]
html = open(TPL, encoding='utf-8').read(); assert html.count('/*@DATA@*/{}') == 1
os.makedirs(os.path.join(W, 'data'), exist_ok=True)
open(os.path.join(W, 'emergency-sample.html'), 'w', encoding='utf-8', newline='\n').write(html.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'sample-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ER_HTML_P0R2', os.path.getsize(os.path.join(W, 'emergency-sample.html')))
