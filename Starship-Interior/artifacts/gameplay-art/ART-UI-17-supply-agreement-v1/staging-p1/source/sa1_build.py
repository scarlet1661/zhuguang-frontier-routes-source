# ART-UI-17 supply agreement source-p1 (Claude, MAIN505): assemble the snapshot-bound page and assert its vocabulary: every Chinese literal the card can
# show (sa_adapter.js + the card part of the template) is a located source word (supply-p1.json words), a MAIN505 contract-only word, a place name of the
# catalog, or a fragment of the located format 第 %d / 3 批. Usage: python sa1_build.py <work dir>
import sys, os, re, json
W = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); rd = lambda p: open(p, encoding='utf-8').read()
D = json.load(open(os.path.join(W, 'supply-p1.json'), encoding='utf-8')); ad = rd(os.path.join(HERE, 'sa_adapter.js')); tpl = rd(os.path.join(HERE, 'supply1.template.html'))
card_js = tpl[tpl.index('function render()'):tpl.index('// a click is logged only')]
raw = re.findall(r"'([^']*[一-鿿][^']*)'", ad + card_js); lits = set()
for s in raw: lits |= {t for t in re.findall(r'>([^<]+)<', s) if re.search('[一-鿿]', t)} if '<' in s else {s}
ok = set(D['words']) | set(D['contractOnly']) | set(D['names']['places'].values()) | {'第 ', ' / 3 批'}
norm = lambda s: s.replace('&nbsp;', ' ')
bad = sorted(s for s in lits if norm(s) not in ok)
assert not bad, ('card words not located in the source / contract copy', bad)
html = tpl.replace('/*@ADAPTER@*/', ad).replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False))
open(os.path.join(W, 'supply-sample.html'), 'w', encoding='utf-8', newline='\n').write(html)
json.dump({'cardLiterals': {s: D['words'].get(norm(s)) or ('contract copy' if norm(s) in D['contractOnly'] else 'place name / format fragment') for s in sorted(lits)}}, open(os.path.join(W, 'vocabulary.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('SA1_BUILD ok', len(lits), 'card literals')
