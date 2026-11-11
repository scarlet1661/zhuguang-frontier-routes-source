# ART-UI-13 ship specialization staging-p1 (Claude, MAIN437), backup item: the two 2D layout diagrams of the same K-01 hold, as editable SVG.
# Author diagrams, not player pictures. From the source: five bays of 8 / 8 / 4 / 8 / 4 U, bays 3 and 5 present from 货舱扩容 Mk.1 / Mk.2, cargo is
# loaded in the bay order 1, 2, 4, 3, 5. From MAIN437: the cold-chain configuration takes the LAST 4 U of the usable capacity in that order, so the
# place moves with the hold level; no bay is fixed and no hardware mount is defined. Schematic only: not to scale, no hull, collision or route implied.
# Usage: python sp_layout.py <work dir> <out dir>
import sys, os, json
W, OUT = sys.argv[1:3]; X = json.load(open(os.path.join(W, 'specialization.json'), encoding='utf-8'))['rules']; CAPS, NEED, ORDER = X['bayCapacity'], X['bayNeedsHoldLevel'], X['loadOrder']; os.makedirs(OUT, exist_ok=True)
T1, T2, T3, AM, TE, INV, LINE = '#e9efed', '#a7b6b8', '#6f8387', '#ffb547', '#5ed3c5', '#8fb8ff', '#22343a'; CELL, GAP = 26, 5
def bay_x():
    xs, x = [], 190
    for c in CAPS: w = (c // 2) * (CELL + GAP) + GAP; xs.append((x, w)); x += w + 22
    return xs
def cell(x, y, taken):
    if taken: return '<rect x="%d" y="%d" width="%d" height="%d" rx="3" fill="url(#h)" stroke="%s" stroke-width="1.5"/>' % (x, y, CELL, CELL, INV)
    return '<rect x="%d" y="%d" width="%d" height="%d" rx="3" fill="#1b2e34" stroke="%s" stroke-width="1.5"/><rect x="%d" y="%d" width="8" height="4" fill="%s"/>' % (x, y, CELL, CELL, TE, x + 3, y + 3, AM)
def taken_cells(level, cold):
    """(bay, cell) addresses the cold-chain equipment takes: the last 4 U of the usable capacity in the load order"""
    cells = [(b, k) for b in ORDER if NEED[b] <= level for k in range(CAPS[b])]; return set(cells[-X['coldParts']:]) if cold else set()
def hold_row(y, level, cold):
    tk = taken_cells(level, cold); usable = sum(CAPS[b] for b in range(5) if NEED[b] <= level) - len(tk); s = ['<text x="28" y="%d" fill="%s" font-size="14">货舱等级 %d</text><text x="28" y="%d" fill="%s" font-size="14">可用 %d U</text>' % (y + 28, T1, level, y + 50, TE, usable)]
    for j, ((x, w), c) in enumerate(zip(bay_x(), CAPS)):
        on = NEED[j] <= level; s.append('<rect x="%d" y="%d" width="%d" height="%d" rx="5" fill="none" stroke="%s" stroke-width="1.5"%s/>' % (x, y, w, 2 * (CELL + GAP) + GAP, LINE, '' if on else ' stroke-dasharray="5 4"'))
        if on: s += [cell(x + GAP + (k // 2) * (CELL + GAP), y + GAP + (k % 2) * (CELL + GAP), (j, k) in tk) for k in range(c)]
        else: s.append('<text x="%d" y="%d" fill="%s" font-size="11" text-anchor="middle">Mk.%d</text>' % (x + w / 2, y + CELL + GAP + 6, T3, NEED[j]))
    return s
def draw(kind, title, levels, lines):
    cold = kind == 'cold_chain'; rowh = 86; H = 118 + rowh * len(levels) + 46 + 22 * len(lines)
    s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 %d" font-family="Microsoft YaHei, Noto Sans SC, sans-serif">' % H, '<defs><pattern id="h" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="8" height="8" fill="#14222b"/><rect width="3" height="8" fill="#3a5f86"/></pattern></defs>',
         '<rect width="960" height="%d" fill="#0b1317"/>' % H, '<text x="28" y="40" fill="%s" font-size="22" font-weight="700">%s</text>' % (T1, title), '<text x="28" y="66" fill="%s" font-size="14">K-01 货舱示意 · 不按比例 · 备用项，作者图</text>' % T3]
    for j, (x, w) in enumerate(bay_x()): s.append('<text x="%d" y="100" fill="%s" font-size="13" text-anchor="middle">货位 %d · %d U</text>' % (x + w / 2, T2, j + 1, CAPS[j]))
    for i, lv in enumerate(levels): s += hold_row(112 + i * rowh, lv, cold)
    y = 112 + rowh * len(levels) + 18; s.append(cell(28, y - 14, False).replace('width="%d" height="%d"' % (CELL, CELL), 'width="16" height="16"')); s.append('<text x="52" y="%d" fill="%s" font-size="14">可用货位（每格 1 U）</text>' % (y, T2))
    if cold: s.append('<rect x="230" y="%d" width="16" height="16" rx="3" fill="url(#h)" stroke="%s"/><text x="254" y="%d" fill="%s" font-size="14">冷链设备占用：装载顺序末端的 4 U</text>' % (y - 14, INV, y, T2))
    s.append('<rect x="560" y="%d" width="16" height="16" rx="3" fill="none" stroke="%s" stroke-dasharray="5 4"/><text x="584" y="%d" fill="%s" font-size="14">随货舱扩容启用的货位</text>' % (y - 14, LINE, y, T2))
    for i, l in enumerate(lines): s.append('<text x="28" y="%d" fill="%s" font-size="14">%s</text>' % (y + 34 + i * 22, T2, l))
    return '\n'.join(s + ['</svg>']) + '\n'
DOC = {'freight': draw('freight', '通用货运 · 默认配置，货位全部留给货物', [0, 1, 2], ['所有旧档的默认配置，不用购买。可用货位 24 / 28 / 32 U，随货舱等级。', '故障升温 0.18 / 0.12 / 0.08 °C/s，随隔热等级。']),
       'cold_chain': draw('cold_chain', '冷链运输 · 末端 4 U 让给冷链设备', [0, 1, 2], ['装货顺序为货位 1、2、4、3、5；设备占用其中最后 4 U，所以位置随货舱等级变化，不固定在某一货位。', '可用货位 20 / 24 / 28 U；故障升温减半为 0.09 / 0.06 / 0.04 °C/s。纯示意，不定硬件挂点。'])}
for k, d in DOC.items(): open(os.path.join(OUT, 'hold-%s.svg' % k.replace('_', '-')), 'w', encoding='utf-8', newline='\n').write(d)
chk = {lv: sorted(taken_cells(lv, True)) for lv in (0, 1, 2)}; assert {b for b, k in chk[0]} == {3} and {b for b, k in chk[1]} == {2} and {b for b, k in chk[2]} == {4}, chk
json.dump(DOC, open(os.path.join(W, 'layouts.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False); print('SP_LAYOUT', sorted(DOC), {lv: sorted({b + 1 for b, k in v}) for lv, v in chk.items()})
