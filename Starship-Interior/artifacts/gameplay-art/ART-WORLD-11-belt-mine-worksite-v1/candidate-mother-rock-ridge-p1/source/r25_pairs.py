# engineering review pairs (private-import/42f13385.../review/pairs.json): verify each PNG's SHA256 against the index, write stock|candidate
# side-by-side sheets (native pixels, labelled outside the frames) and a per-pixel change mask summary. Usage: python r25_pairs.py <pairs.json> <out dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
P = json.load(open(sys.argv[1], encoding='utf-8'))['pairs']; O = sys.argv[2]; os.makedirs(O, exist_ok=True); F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22)
for k, v in P.items():
    ok = [hashlib.sha256(open(v[s], 'rb').read()).hexdigest() == v[s + 'SHA'] for s in ('stock', 'candidate')]
    a = np.asarray(Image.open(v['stock']).convert('RGB')).astype(int); b = np.asarray(Image.open(v['candidate']).convert('RGB')).astype(int)
    ch = np.abs(a - b).max(2) > 12; ys, xs = np.nonzero(ch); H, W = a.shape[:2]
    print(k, 'sha ok', ok, 'size', W, H, 'changed>12', int(ch.sum()), 'bbox', [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None,
          'mean lum stock/cand %.1f / %.1f' % ((a @ [.2126, .7152, .0722]).mean(), (b @ [.2126, .7152, .0722]).mean()))
    if k.endswith('-720'):
        S = Image.new('RGB', (W * 2 + 16, H + 40), (24, 24, 24)); S.paste(Image.fromarray(a.astype(np.uint8)), (0, 40)); S.paste(Image.fromarray(b.astype(np.uint8)), (W + 16, 40))
        d = ImageDraw.Draw(S); d.text((10, 8), '改前 · 现装 Shipping 原图', font=F, fill=(230, 230, 230)); d.text((W + 26, 8), '改后 · 候选 42f13385 Shipping 原图（工程实拍）', font=F, fill=(255, 200, 90))
        S.save(os.path.join(O, k + '_pair.png'))
