# ART-UI-13 ship specialization staging-p0 (Claude, MAIN436), backup item: two small 2D layout diagrams of the same K-01 hold, as editable SVG.
# Author diagrams, not player pictures, so they may carry labels. What is from the installed source: five bays of 8 / 8 / 4 / 8 / 4 U, bays 3 and 5
# present from 货舱扩容 Mk.1 / Mk.2 (work/specialization.json -> existing). What is a proposal: that the cold-chain equipment takes the place of bay 5.
# Schematic only: not to scale, no hull, collision, loading route or mount is implied. Crates, tag and cooler are plain stand-in shapes.
# Usage: python sp_layout.py <work dir> <out dir>
import sys, os, json
W, OUT = sys.argv[1:3]; X = json.load(open(os.path.join(W, 'specialization.json'), encoding='utf-8'))['existing']; CAPS, NEED = X['bayCapacity'], X['bayNeedsHoldLevel']; os.makedirs(OUT, exist_ok=True)
T1, T2, T3, AM, TE, INV, LINE = '#e9efed', '#a7b6b8', '#6f8387', '#ffb547', '#5ed3c5', '#8fb8ff', '#22343a'; CELL, GAP, Y0 = 34, 6, 150
def bay_x():
    xs, x = [], 70
    for c in CAPS: w = (c // 2) * (CELL + GAP) + GAP; xs.append((x, w)); x += w + 26
    return xs
def crate(x, y): return '<rect x="%d" y="%d" width="%d" height="%d" rx="3" fill="#1b2e34" stroke="%s" stroke-width="1.5"/><rect x="%d" y="%d" width="10" height="5" fill="%s"/>' % (x, y, CELL, CELL, TE, x + 4, y + 4, AM)
def draw(kind, title, lines):
    s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 400" font-family="Microsoft YaHei, Noto Sans SC, sans-serif">', '<defs><pattern id="h" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="10" height="10" fill="#14222b"/><rect width="4" height="10" fill="#27405a"/></pattern></defs>',
         '<rect width="960" height="400" fill="#0b1317"/>', '<text x="28" y="40" fill="%s" font-size="22" font-weight="700">%s</text>' % (T1, title), '<text x="28" y="66" fill="%s" font-size="14">K-01 货舱俯视示意 · 不按比例 · 备用项，作者提案</text>' % T3,
         '<rect x="44" y="104" width="872" height="150" rx="14" fill="none" stroke="%s" stroke-width="2"/>' % LINE]
    for j, ((x, w), c) in enumerate(zip(bay_x(), CAPS)):
        cold = kind == 'cold_chain' and j == 4; later = NEED[j] > 0
        s.append('<rect x="%d" y="%d" width="%d" height="%d" rx="6" fill="%s" stroke="%s" stroke-width="1.5"%s/>' % (x, Y0 - 22, w, 2 * (CELL + GAP) + GAP + 22, 'url(#h)' if cold else 'none', INV if cold else LINE, ' stroke-dasharray="6 4"' if later and not cold else ''))
        s.append('<text x="%d" y="%d" fill="%s" font-size="13">货位 %d · %d U</text>' % (x + 6, Y0 - 7, T2, j + 1, c))
        if cold:
            cx, cy = x + w / 2, Y0 + CELL + GAP; s.append('<circle cx="%.0f" cy="%.0f" r="22" fill="#0b1317" stroke="%s" stroke-width="2"/><path d="M%.0f %.0f v-18 M%.0f %.0f l16 9 M%.0f %.0f l-16 9" stroke="%s" stroke-width="2"/>' % (cx, cy, INV, cx, cy, cx, cy, cx, cy, INV))
        else:
            for k in range(c): s.append(crate(x + GAP + (k // 2) * (CELL + GAP), Y0 + GAP + (k % 2) * (CELL + GAP)))
        if later: s.append('<text x="%d" y="%d" fill="%s" font-size="12">%s</text>' % (x - 8, Y0 + 2 * (CELL + GAP) + GAP + 38, INV if cold else T3, '拟议：冷链设备占用' if cold else '货舱扩容 Mk.%d 启用' % NEED[j]))
    y = 300
    s.append(crate(28, y - 12).replace('width="%d" height="%d"' % (CELL, CELL), 'width="18" height="18"')); s.append('<text x="54" y="%d" fill="%s" font-size="14">可用货位（每格 1 U）</text>' % (y + 3, T2))
    if kind == 'cold_chain': s.append('<rect x="230" y="%d" width="18" height="18" rx="3" fill="url(#h)" stroke="%s"/><text x="256" y="%d" fill="%s" font-size="14">拟议冷链设备占用区（位置和大小待工程定）</text>' % (y - 12, INV, y + 3, T2))
    for i, l in enumerate(lines): s.append('<text x="28" y="%d" fill="%s" font-size="14">%s</text>' % (336 + i * 22, T2, l))
    return '\n'.join(s + ['</svg>']) + '\n'
DOC = {'freight': draw('freight', '通用货运 · 货位全部留给货物', ['现装：货位 1、2、4 常设（24 U），货位 3、5 随货舱扩容启用（+4 U、+4 U）。', '提案：通用货运不装冷链设备，可用货位怎样增加由工程定。']),
       'cold_chain': draw('cold_chain', '冷链运输 · 一处货位让给冷链设备', ['现装：隔热增强只改变故障升温速度（0.18 / 0.12 / 0.08 °C/s），不改变货位。', '提案：冷链运输加装的设备占用一处货位，换取故障期间更慢的升温；占哪里、占多少由工程定。'])}
for k, d in DOC.items(): open(os.path.join(OUT, 'hold-%s.svg' % k.replace('_', '-')), 'w', encoding='utf-8', newline='\n').write(d)
json.dump(DOC, open(os.path.join(W, 'layouts.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False); print('SP_LAYOUT', sorted(DOC))
