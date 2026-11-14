# ART-UI-17 supply agreement source-p2 (Claude, MAIN506; from p1): assemble the snapshot-bound page and assert its vocabulary: every Chinese literal the
# card can show (sa_adapter.js + the card part of the template) is a located source word (supply-p2.json words), a MAIN505 contract-only word, a place
# name of the catalog, or a fragment of a located format (第 %d / 3 批, ，报酬含 %d CR 风险津贴。). Usage: python sa2_build.py <work dir>
import sys, os, re, json
W = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); rd = lambda p: open(p, encoding='utf-8').read()
D = json.load(open(os.path.join(W, 'supply-p2.json'), encoding='utf-8')); ad = rd(os.path.join(HERE, 'sa_adapter.js')); tpl = rd(os.path.join(HERE, 'supply2.template.html'))
card_js = tpl[tpl.index('function render()'):tpl.index('// a click is logged only')]
code = '\n'.join(l for l in ad.splitlines() if not l.lstrip().startswith('//'))                    # comments are not card text
raw = re.findall(r"'([^']*[一-鿿][^']*)'", code + card_js); lits = set()
for s in raw: lits |= {t for t in re.findall(r'>([^<]+)<', s) if re.search('[一-鿿]', t)} if '<' in s else {s}
FRAG = {'第 ': '第 %d / 3 批', ' / 3 批': '第 %d / 3 批', '，报酬含 ': '，报酬含 %d CR 风险津贴。', ' CR 风险津贴。': '，报酬含 %d CR 风险津贴。'}
ok = set(D['words']) | set(D['contractOnly']) | set(D['names']['places'].values()) | set(FRAG)
norm = lambda s: s.replace('&nbsp;', ' ')
bad = sorted(s for s in lits if norm(s) not in ok)
assert not bad, ('card words not located in the source / contract copy', bad)
html = tpl.replace('/*@ADAPTER@*/', ad).replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False))
open(os.path.join(W, 'supply-sample.html'), 'w', encoding='utf-8', newline='\n').write(html)
src = lambda s: D['words'].get(norm(s)) or ('contract copy' if norm(s) in D['contractOnly'] else D['words'].get(FRAG.get(s, ''), 'place name'))
json.dump({'cardLiterals': {s: src(s) for s in sorted(lits)}}, open(os.path.join(W, 'vocabulary.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('SA2_BUILD ok', len(lits), 'card literals')
