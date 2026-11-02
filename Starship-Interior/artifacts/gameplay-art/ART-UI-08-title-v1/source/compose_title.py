# ART-UI-08-TITLE (Claude): review sheet of the 720p player images; state names sit above each image, never on it. No clip (MAIN315:
# the long background film waits until the interaction has passed).
# Usage: python compose_title.py <work dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; K = os.path.join(W, 'shots', 'keyframes', '720')
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc' if n < 0 else r'C:\Windows\Fonts\msyh.ttc', abs(n))
BG, T1, AM = (6, 8, 10), (233, 239, 237), (255, 181, 71)
CAP = {'s01-new': '首次游玩：开始游戏', 's02-continue': '正常续玩：继续航程 + 一行停靠港', 's03-backup': '有效备份：继续航程 + 一行恢复提示',
       's04-protected-newer': '受保护 · 较新版本：退出在先，只读预览', 's05-protected-unverified': '受保护 · 无法校验：退出在先，只读预览',
       's06-startup-error': '启动错误：一行原因 + 退出', 's07-continue-focus-motion': '键盘焦点在第二项', 's08-credits': '制作信息：字体声明'}
names = [n[:-4] for n in sorted(os.listdir(K))]
cols, sc = 4, .5; tw, th = int(1280 * sc), int(720 * sc); rows = (len(names) + cols - 1) // cols
im = Image.new('RGB', (24 + cols * (tw + 20), 80 + rows * (th + 56)), BG); dr = ImageDraw.Draw(im)
dr.text((24, 18), '逐光：边境航线 · 开始页 · 无标注玩家图（720p）；出处与说明见 README 和 title-fields.md', fill=T1, font=F(-28))
for i, n in enumerate(names):
    x, y = 24 + (i % cols) * (tw + 20), 80 + (i // cols) * (th + 56)
    im.paste(Image.open(os.path.join(K, n + '.png')).convert('RGB').resize((tw, th), Image.LANCZOS), (x, y + 30)); dr.text((x, y + 2), CAP[n], fill=AM, font=F(20))
im.save(os.path.join(W, 'title-01-读档结果.png')); print('SHEET', im.size, len(names))
