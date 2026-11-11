# ART-UI-14 quantum chain staging-p0 (Claude, MAIN438): builds the single HTML entry from the template and work/quantum.json. The three quantum
# textures are NOT embedded: the page loads them by relative path from the frozen ART-FLIGHT-01 package.
# Usage: python qc_build.py <work dir> <out html>
import sys, os, json
W, OUT = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(os.path.join(W, 'quantum.json'), encoding='utf-8')); html = open(os.path.join(HERE, 'quantum.template.html'), encoding='utf-8').read()
assert html.count('/*@DATA@*/{}') == 1; open(OUT, 'w', encoding='utf-8', newline='\n').write(html.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False))); print('QC_BUILD', OUT, '%.0f KB' % (os.path.getsize(OUT) / 1e3))
