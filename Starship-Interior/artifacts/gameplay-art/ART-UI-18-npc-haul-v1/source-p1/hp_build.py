# ART-UI-18 NPC haul source-p0 (Claude, MAIN507): assemble the snapshot-bound page and assert its vocabulary: every Chinese literal the card can show
# (hp_adapter.js code + the card part of the template) is a located source word (haul-p0.json words), the one listed new label (船况), a place / vessel
# name, or a fragment of a located format. Usage: python hp_build.py <游戏 root> <work dir>
import sys, os, re, json
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); rd = lambda p: open(p, encoding='utf-8').read()
RT = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private')
# source-p1 (MAIN508) reads haul-p1.json
D = json.load(open(os.path.join(W, 'haul-p1.json'), encoding='utf-8')); ad = rd(os.path.join(HERE, 'hp_adapter.js')); tpl = rd(os.path.join(HERE, 'haul.template.html'))
card_js = tpl[tpl.index('function render()'):tpl.index('// a click is logged only')] + tpl[tpl.index('NAV=['):tpl.index('let tier')]
code = '\n'.join(l for l in ad.splitlines() if not l.lstrip().startswith('//'))
raw = re.findall(r"'([^']*[一-鿿][^']*)'", code + card_js); lits = set()
for s in raw: lits |= {t for t in re.findall(r'>([^<]+)<', s) if re.search('[一-鿿]', t)} if '<' in s else {s}
assert 'TEXT("右"):TEXT("左")' in rd(os.path.join(RT, 'WayfarerWorkbench298.inl')), 'yard side words moved'
FRAG = {' 段航程': '%d 段航程', '左': 'WayfarerWorkbench298.inl yard side', '右': 'WayfarerWorkbench298.inl yard side'}
ok = set(D['words']) | set(D['newCopy']) | set(D['names']['places'].values()) | set(D['names']['vessels'].values()) | set(FRAG)
norm = lambda s: s.replace('&nbsp;', ' ')
bad = sorted(s for s in lits if norm(s) not in ok); assert not bad, ('card words not located in the source', bad)
html = tpl.replace('/*@ADAPTER@*/', ad).replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False))
open(os.path.join(W, 'haul-sample.html'), 'w', encoding='utf-8', newline='\n').write(html)
src = lambda s: D['words'].get(norm(s)) or ('new copy' if s in D['newCopy'] else FRAG.get(s) or 'place / vessel name')
json.dump({'cardLiterals': {s: src(s) for s in sorted(lits)}, 'newCopy': D['newCopy']}, open(os.path.join(W, 'vocabulary.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('HP_BUILD ok', len(lits), 'card literals')
