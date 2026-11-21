# assemble the data files of candidate-mother-rock-ridge-p1 from the build outputs (no new measurement here).
# Usage: python r31_pkgdata.py <rock3 dir> <package .building dir> <engineering shoulder candidate png>
import sys, os, json, shutil
from PIL import Image, ImageDraw, ImageFont
R, B, ENG = sys.argv[1], sys.argv[2], sys.argv[3]; D = os.path.join(B, 'data')
mc = json.load(open(os.path.join(R, 'q11_checks.json'), encoding='utf-8'))
mc['volumeM3'] = {'method': 'absolute enclosed volume of each final FBX read the same way (raw cm [y, x, z] / 100 = site m), |signed tetra sum| (source/r21_volume.py)',
                  'installed660': 116208852.8, 'frozen721W': 111597860.3, 'candidate721W2': 110614956.8,
                  'deltaVsInstalled660': -5593896.0, 'deltaVsInstalled660Percent': -4.81, 'deltaVsFrozen721W': -982903.5, 'deltaVsFrozen721WPercent': -0.88}
mc['minAreaNote'] = 'w13 rounds to 0.01 cm2; m5_fbx minCross2 4.35e-6 cm4 is above the UE drop threshold 1e-8, ueDegenerate 0'
json.dump(mc, open(os.path.join(D, 'model-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
cd = json.load(open(os.path.join(R, 'q11_collision.json'), encoding='utf-8')); cd['frozen721W'] = cd.pop('base721'); cd['new721W2'] = cd.pop('new')
cd['note'] = 'same method as candidate-mother-rock-whole-p0/data/collision-difference.json; reference display = frozen 721W (42f13385), candidate = 721W2'
json.dump(cd, open(os.path.join(D, 'collision-difference.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
shutil.copy(os.path.join(R, 'q11.json'), os.path.join(D, 'design-params.json')); shutil.copy(os.path.join(R, 'q11_bearings.json'), os.path.join(D, 'berth-supports.json'))
shutil.copy(os.path.join(R, 'q11_routegaps.json'), os.path.join(D, 'route-gaps.json')); shutil.copy(os.path.join(R, 'q11_airsplit.txt'), os.path.join(D, 'cavity-guard.txt'))
shutil.copy(os.path.join(R, 'fbx11', 'fbx', 'SM_MineRock_Foreground721W2-report.json'), os.path.join(D, 'fbx-report.json')); shutil.copy(os.path.join(R, 'fbx11', 'coplanar-check.json'), os.path.join(D, 'coplanar-check.json'))
im = Image.open(ENG).convert('RGB').crop((240, 90, 720, 250)); W, H = im.size; S = Image.new('RGB', (W * 2, H * 2 + 36), (24, 24, 24)); S.paste(im.resize((W * 2, H * 2)), (0, 36))
ImageDraw.Draw(S).text((8, 6), '工程实拍裁切 · 42f13385 · approach-shoulder 720p · x240–720 y90–250 · 2×', font=ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 20), fill=(230, 230, 230))
S.save(os.path.join(B, 'views', 'shoulder-plank_engineering-720_crop.png')); print('ok')
