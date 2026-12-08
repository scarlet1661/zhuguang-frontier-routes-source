"""Assemble the verified full-frame MAIN821 living-quarter photographs."""
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).resolve().parents[2] / 'Automation/Evidence/K01LivingPhotos821'
SHOTS = {
    'tour': {
        '01-living-aisle.png': '生活区通道',
        '02-galley.png': '厨房全景',
        '03-appliances-open.png': '冰箱和烤箱开门',
        '04-fridge.png': '冰箱隔层与门架',
        '05-hob-oven.png': '烤箱旋钮与烤架',
        '06-dining.png': '餐桌和折叠座椅',
        '07-serving.png': '递餐台与保温热板',
        '08-berth.png': '卧铺全景',
        '09-pillow.png': '枕边与软靠背',
        '10-ceiling.png': '从枕边仰看星图',
    },
    'stock': {
        'aisle.png': '从通道看床柜',
        'closed.png': '床下收纳柜闭合',
        'right-open.png': '床下右柜打开',
    },
}
PAGES = (
    ('厨房与餐区', (2, 3, 4, 5, 6, 7)),
    ('卧铺与收纳', (1, 8, 9, 10, 12, 13)),
)


def originals():
    provenance = json.loads((OUT/'photo-source.json').read_bytes())
    photos = []
    for source, names in SHOTS.items():
        folder = OUT/source/'1080'
        capture = json.loads((folder/'captures.json').read_bytes())
        executable = provenance['ordinaryExecutable' if source=='stock' else 'isolatedCameraExecutable']
        if capture['clientSha256'] != executable or capture['testOnly'] != (source=='tour'):
            raise ValueError(f'Unexpected executable in {folder}')
        if set(names) != set(capture['images']):
            raise ValueError(f'Missing or unexpected photograph in {folder}')
        for name, caption in names.items():
            path = folder/name
            with path.open('rb') as file:
                actual = hashlib.file_digest(file, 'sha256').hexdigest()
            if actual != capture['images'][name]:
                raise ValueError(f'Source image changed: {path}')
            with Image.open(path) as image:
                if image.format != 'PNG' or image.size != (1920, 1080):
                    raise ValueError(f'Expected 1080p PNG: {path}')
            photos.append((path, caption))
    return photos


def board(photos, section, numbers):
    width, height, margin, gap = 872, 491, 28, 20
    row = height + 50
    canvas = Image.new('RGB', (width*2 + margin*2 + gap, 94 + 3*row + 2*gap + margin), '#20292c')
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 23)
    bold = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 38)
    draw.text((margin, 20), section, fill='#f4ede1', font=bold)
    draw.text((canvas.width-margin, 48), '红隼 K-01   /   MAIN821', fill='#c0cdcf', font=font, anchor='rm')
    for i, number in enumerate(numbers):
        path, caption = photos[number-1]
        left = margin + (i % 2)*(width+gap)
        top = 94 + (i//2)*(row+gap)
        with Image.open(path) as image:
            reduced = image.convert('RGB')
            reduced.thumbnail((width,height), Image.Resampling.LANCZOS)
            canvas.paste(reduced, (left,top))
        draw.text((left,top+height+8), f'{number:02d}   {caption}', fill='#f4ede1', font=font)
    target = OUT/f'{section}实拍.jpg'
    canvas.save(target, quality=93, subsampling=0, optimize=True)
    return target


def main():
    photos = originals()
    for section, numbers in PAGES:
        print(board(photos,section,numbers))
    archive = OUT/'红隼生活区_MAIN821_1080p原片.zip'
    with ZipFile(archive, 'w', ZIP_STORED) as output:
        for number, (path, caption) in enumerate(photos,1):
            output.write(path,f'{number:02d} {caption}.png')
    with ZipFile(archive) as saved:
        assert len(saved.infolist()) == len(photos) and saved.testzip() is None
    print(f'{len(photos)} images, {archive.stat().st_size} bytes: {archive}')


if __name__=='__main__':
    main()
