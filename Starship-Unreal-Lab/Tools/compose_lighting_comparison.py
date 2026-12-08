"""Lay out genuine engine captures without changing their colors or exposure."""
from pathlib import Path
import argparse
import hashlib
import json
from PIL import Image, ImageDraw, ImageFont

lab = Path(__file__).resolve().parents[1]
evidence = lab / 'Automation/Evidence/LightingPreview'
parser = argparse.ArgumentParser()
parser.add_argument('--before', required=True)
parser.add_argument('--after', required=True)
args = parser.parse_args()
before, after = [(evidence / value).resolve() for value in (args.before, args.after)]
for folder in (before, after):
    assert folder.is_relative_to(evidence) and folder.is_dir()
reports = [json.loads((p / 'preview.json').read_text(encoding='utf-8-sig')) for p in (before, after)]
assert all(r['rendered'] and r['engineGenerated'] for r in reports)
assert reports[0]['images'] == reports[1]['images'], 'Compare the same cameras and FOV'
assert reports[0]['width'] == reports[1]['width'] == 1600
assert reports[0]['height'] == reports[1]['height'] == 900
font_path = Path('C:/Windows/Fonts/msyh.ttc')
title_font = ImageFont.truetype(str(font_path), 32)
label_font = ImageFont.truetype(str(font_path), 26)
small_font = ImageFont.truetype(str(font_path), 22)
labels = {'cockpit': '驾驶舱', 'corridor': '走廊 / 生活区', 'cargo': '货舱',
          'cockpit-corridor': '驾驶舱 → 走廊', 'corridor-cargo': '走廊 → 货舱'}
provenance = []

def compose(names, file_name):
    # Only downsample to fit two columns; original PNGs remain at 1600 x 900.
    width, height = 1664, 142 + 500 * len(names)
    sheet = Image.new('RGB', (width, height), '#10191e')
    draw = ImageDraw.Draw(sheet)
    draw.text((24, 17), '逐光 · Unreal 舱内照明同机位对比', font=title_font, fill='#e3eeee')
    draw.text((24, 69), '调整前', font=label_font, fill='#b8c3c7')
    draw.text((840, 69), '本轮调整后', font=label_font, fill='#8fcebe')
    for row, name in enumerate(names):
        y = 111 + row * 500
        draw.text((24, y), labels[name], font=label_font, fill='#e3eeee')
        for column, folder in enumerate((before, after)):
            path = folder / (name + '.png')
            with Image.open(path) as im:
                assert im.size == (1600, 900)
                sheet.paste(im.convert('RGB').resize((800, 450), Image.Resampling.LANCZOS),
                            (24 + column * 816, y + 39))
            provenance.append({'file': str(path.relative_to(lab)),
                               'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    draw.text((24, height - 27), '实际引擎渲染 · 同机位 / 同固定曝光 · 无图片调色 · 不含 HUD，部分动态仪表未显示',
              font=small_font, fill='#adbec5')
    output = after / file_name
    sheet.save(output)
    print(output)

compose(['cockpit', 'corridor', 'cargo'], 'comparison.png')
compose(['cockpit-corridor', 'corridor-cargo'], 'transitions.png')
(after / 'comparison-source.json').write_text(json.dumps({
    'before': before.name, 'after': after.name,
    'imageProcessing': 'Layout, labels and proportional resize only; no exposure, contrast or color edits.',
    'fullInteractivePlayVerified': False, 'sources': provenance
}, ensure_ascii=False, indent=2), encoding='utf-8')
