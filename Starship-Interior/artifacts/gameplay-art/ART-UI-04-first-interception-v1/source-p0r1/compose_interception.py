# ART-UI-04-FIRST-INTERCEPTION (Claude): proves each page screenshot equals its frame pixel for pixel, copies the two delivered player
# images (驾驶座 = e1, 追尾 = e4) and lays out the review sheet of the chain (state names above each image, never on it).
# Usage: python compose_interception.py <work dir>
import sys, os, json, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; D = json.load(open(os.path.join(W, 'interception.json'), encoding='utf-8'))
for s in D['states']:
    a = np.asarray(Image.open(os.path.join(W, 'shots', s['id'] + '.png')).convert('RGB')); b = np.asarray(Image.open(os.path.join(W, s['file'])).convert('RGB'))
    assert a.shape == b.shape == (720, 1280, 3) and (a == b).all(), ('page differs from frame', s['id'])
os.makedirs(os.path.join(W, 'player'), exist_ok=True)
shutil.copyfile(os.path.join(W, 'frames', 'e1-spotted.png'), os.path.join(W, 'player', '驾驶座-发现来船-720.png'))
shutil.copyfile(os.path.join(W, 'frames', 'e4-await-c.png'), os.path.join(W, 'player', '追尾-按C恢复-720.png'))
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc' if n < 0 else r'C:\Windows\Fonts\msyh.ttc', abs(n))
CAP = {'e1-spotted': '1 发现来船：点「脱离」（驾驶座）', 'e2-escaping': '2 脱离中', 'e3-escaped': '3 已脱离', 'e4-await-c': '4 遭遇结束：按 C 恢复（追尾）', 'e5-resumed': '5 恢复原航线：只剩窗外'}
tw, th, cols = 640, 360, 3; rows = (len(D['states']) + cols - 1) // cols
im = Image.new('RGB', (24 + cols * (tw + 20), 80 + rows * (th + 56)), (6, 8, 10)); dr = ImageDraw.Draw(im)
dr.text((24, 18), '首次拦截 · 无标注玩家图（720p）；哪些是模拟、哪些是现装见 events-map.md', fill=(233, 239, 237), font=F(-28))
for i, s in enumerate(D['states']):
    x, y = 24 + (i % cols) * (tw + 20), 80 + (i // cols) * (th + 56)
    im.paste(Image.open(os.path.join(W, s['file'])).convert('RGB').resize((tw, th), Image.LANCZOS), (x, y + 30)); dr.text((x, y + 2), CAP[s['id']], fill=(255, 181, 71), font=F(20))
im.save(os.path.join(W, 'interception-01-链路.png')); print('SHEET', im.size, 'frames == page: ok')
