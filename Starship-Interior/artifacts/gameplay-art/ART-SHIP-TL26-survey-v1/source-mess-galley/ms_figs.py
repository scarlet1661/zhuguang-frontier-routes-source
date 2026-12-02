# TL26 mess table + galley study (Claude): figures, three columns now | A | B, same camera / exposure / frame per sheet.
#   MS_full_now_A_B.png   the standing full frames
#   MS_near_now_A_B.png   the table-edge oblique close-ups
#   MS_side_now_A_B.png   the side grey elevations
# Usage: python ms_figs.py <raw dir> <shots json> <out dir>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
RAW, SHJ, OUT = sys.argv[1:4]; SH = {s['name']: s for s in json.load(open(SHJ, encoding='utf-8'))['shots']}
F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
SRC = '图像来源：Blender CPU 设计预览（Claude），不是客户端实拍 · P0 预览灯组 · 曝光 0 · 1280×720 原图在 views/raw · 现状 = 当前累计装配（Interior_Crew 33f0efbb，含上下铺 A）'
LAB = {'now': '现状', 'A': 'A 短停用餐位', 'B': 'B 交接班共用餐位'}
def cam(s): return '机位：眼点 (%s) → 目标 (%s)，hfov %s，16:9' % (', '.join('%g' % v for v in s['eye']), ', '.join('%g' % v for v in s['target']), s['hfov'])
def sheet(shot, kind, title, note, fn, W1=840):
    H1 = W1 * 9 // 16; G = 12; im = Image.new('RGB', (3 * W1 + 4 * G, 56 + 44 + H1 + 112), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, tag in enumerate(('now', 'A', 'B')):
        x = G + k * (W1 + G); d.text((x + 4, 62), LAB[tag], font=F(22), fill=YEL if k else INK)
        im.paste(Image.open(os.path.join(RAW, 'M1_%s_%s_%s.png' % (shot, kind, tag))).convert('RGB').resize((W1, H1), Image.LANCZOS), (x, 100))
    d.text((G, im.height - 104), cam(SH[shot]) + ' · ' + note, font=F(18), fill=SUB); d.text((G, im.height - 72), SRC, font=F(18), fill=SUB)
    d.text((G, im.height - 40), '只是选稿预览：未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）', font=F(18), fill=SUB); im.save(os.path.join(OUT, fn)); print(fn, im.size)
sheet('full', 'look', '听澜 TL-26 · 值班室餐桌与备餐台选稿 · 站姿全图（同机位、同曝光、同画幅）', '值班室后端可站点，站姿眼高 162，胶囊 r 32 不碰任何碰撞盒；桌面与台面在此处互不遮挡', 'MS_full_now_A_B.png')
sheet('near', 'look', '听澜 TL-26 · 值班室餐桌与备餐台选稿 · 桌边斜近景', '作者机位：通道里站在餐桌靠备餐台一端，向下斜看桌角、餐位和台面前沿', 'MS_near_now_A_B.png')
sheet('side', 'grey', '听澜 TL-26 · 值班室餐桌与备餐台选稿 · 侧面灰模（板厚、折边、安装根部）', '从通道一侧平视，中灰；只显示值班室内衬、甲板、值班舱壁、舷窗和餐桌 / 备餐件（值班座椅靠背会挡住餐桌）', 'MS_side_now_A_B.png')
