import sys, json
from PIL import Image
sys.dont_write_bytecode = True
from q1_common import *
S = sys.argv[1]; F = S + r'\w\frames'; CON = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-mine-mouth-rim-main619.json'))
b, a = Image.open(F + r'\rim_approach-far_before_720.png').convert('RGB'), Image.open(F + r'\rim_approach-far_after_720.png').convert('RGB'); rows = []
for (x0, y0, x1, y1) in CON['scope720']:
    m = 16; box = (x0 - m, y0 - m, x1 + m, y1 + m); w, h = (box[2] - box[0]) * 3, (box[3] - box[1]) * 3; rows.append((b.crop(box).resize((w, h), Image.LANCZOS), a.crop(box).resize((w, h), Image.LANCZOS)))
W = max(r[0].width for r in rows) * 2 + 12; H = sum(r[0].height for r in rows) + 12 * (len(rows) - 1); sheet = Image.new('RGB', (W, H), (0, 0, 0)); y = 0
for bb, aa in rows: sheet.paste(bb, (0, y)); sheet.paste(aa, (bb.width + 12, y)); y += bb.height + 12
sheet.save(F + r'\rim_crop-pair_3x.png', optimize=True); print('saved', sheet.size)
