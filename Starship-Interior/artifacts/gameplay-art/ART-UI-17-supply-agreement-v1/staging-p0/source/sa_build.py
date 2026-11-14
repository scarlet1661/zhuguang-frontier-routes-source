# ART-UI-17 supply agreement source-p0 (Claude, MAIN504): assemble the sample page and assert its vocabulary.
# Every Chinese literal the CARD can show (sa_view.js + the card part of the template) must be an installed literal of the contract sources (and the two
# installed copy / HUD files that hold the reused words) or one of the listed NEW_COPY words. Usage: python sa_build.py <游戏 root> <work dir>
import sys, os, re, json, hashlib
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(W, exist_ok=True)
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); RT = os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rd = lambda p: open(p, encoding='utf-8').read()
CON = json.load(open(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-UI-17-supply-agreement-main504.json'), encoding='utf-8'))
for f, h in CON['sources'].items(): assert sha(os.path.join(RT, f)) == h, ('contract source changed: read it again', f)
EXTRA = ['WayfarerView.cpp', 'WayfarerClientHUD.cpp', 'WayfarerInterfaceCopy226.inl']
SRC = {f: rd(os.path.join(RT, f)) for f in list(CON['sources']) + EXTRA}; ALL = '\n'.join(SRC.values())
view = rd(os.path.join(HERE, 'sa_view.js')); tpl = rd(os.path.join(HERE, 'supply.template.html')); fields = json.load(open(os.path.join(HERE, 'fields.json'), encoding='utf-8'))
NEW = json.loads('[' + re.search(r"const NEW_COPY = \[(.*?)\];", view).group(1).replace("'", '"') + ']')
card_js = tpl[tpl.index('function render()'):tpl.index('// a card click')]
raw = re.findall(r"'([^']*[一-鿿][^']*)'", view + card_js); lits = set()
for s in raw: lits |= {t for t in re.findall(r'>([^<]+)<', s) if re.search('[一-鿿]', t)} if '<' in s else {s}   # text nodes of HTML literals
lits = sorted(lits)
def located(s):
    core = s.replace('&nbsp;&nbsp;', '   ').strip()
    for f, t in SRC.items():
        for probe in (core, core.replace('   ', '  ')):
            if 'TEXT("' + probe + '")' in t or '"' + probe + '"' in t: return f
    return None
VOC = {}
for s in lits:
    parts = [p for p in re.split(r"\s*(?:第 | / | 批|\+|·)\s*", s) if re.search('[一-鿿]', p)] if s not in NEW else [s]
    VOC[s] = {'new': s in NEW, 'installed': {p: located(p) for p in parts} if s not in NEW else None}
bad = {s: v for s, v in VOC.items() if not v['new'] and not (v['installed'] and all(v['installed'].values()))}
assert not bad, ('card words neither installed nor listed as new copy', bad)
html = tpl.replace('/*@VIEW@*/', view).replace('/*@DATA@*/{}', json.dumps(fields, ensure_ascii=False))
open(os.path.join(W, 'supply-sample.html'), 'w', encoding='utf-8', newline='\n').write(html)
json.dump({'sources': {f: sha(os.path.join(RT, f)) for f in SRC}, 'vocabulary': VOC, 'newCopy': NEW}, open(os.path.join(W, 'vocabulary.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('SA_BUILD ok', len(VOC), 'card literals,', sum(v['new'] for v in VOC.values()), 'new copy')
