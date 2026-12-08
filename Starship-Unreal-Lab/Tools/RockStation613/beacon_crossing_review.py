"""Measure just the lens in the moving cockpit frames using the native camera poses."""
import numpy as np
from PIL import Image, ImageDraw

from beacon666_compare import project, unpack, lab, evidence, load, write


def main():
    out = evidence/'Beacon666'
    folder = out/'crossing/720'
    shots = load(folder/'captures.json')['samples']
    stock = next((lab.parent/'Starship-Interior/artifacts/gameplay-art').glob(
        'ART-WORLD-02-*/staging-p1/fbx/SM_W02_Relay_MastBeacons_C0_LOD2.fbx'))
    mesh = unpack(stock)
    lens = mesh['tris'][mesh['slots'] == 1]
    rows = {row['id'].split('/')[-1]: row for row in load(out/'assembly-candidate.json')['pieces'] if row.get('nearVisualAsset')}
    sheet = Image.new('RGB', (6*130, 2*135), '#20272b')
    draw = ImageDraw.Draw(sheet)
    results = []
    for shot in shots:
        lamp, index = shot['file'].split('.')[0].split('-')
        x = int(index)*130
        y = 135*sorted(rows).index(lamp)
        draw.text((x+4,y+4),f"{lamp} {shot['metres']:.1f}m",fill='white')
        with Image.open(folder/shot['file']) as frame:
            tris = project(lens, rows[lamp], shot, frame.size)
            if tris is None:
                draw.text((x+4,y+42),'Behind camera',fill='#b2c2cc')
                results.append(dict(file=shot['file'],metres=shot['metres'],status='behind camera'))
                continue
            low = np.floor(tris.min(axis=(0,1))).astype(int) - 4
            high = np.ceil(tris.max(axis=(0,1))).astype(int) + 4
            box = (*low, *high)
            crop = frame.crop(box).convert('RGB')
        mask = Image.new('L', (crop.width*4, crop.height*4))
        polygon = ImageDraw.Draw(mask)
        for tri in (tris-low)*4:
            polygon.polygon(list(map(tuple,tri)), fill=255)
        area = float(np.asarray(mask).sum()) / (255*16)
        rgb = np.asarray(crop, dtype='int16')
        count = int(((rgb[:,:,0] > 175) & (rgb[:,:,0]-rgb[:,:,1] > 45)).sum())
        results.append(dict(file=shot['file'], metres=shot['metres'], orange=count, stockProjectedPixels=round(area,2),
                            orangePerProjectedArea=round(count/area,3), rect=list(map(int,box))))
        draw.text((x+4,y+23),f"{count} orange px",fill='#ddb384')
        scale = 3
        sheet.paste(crop.resize((crop.width*scale,crop.height*scale),Image.Resampling.NEAREST),(x+4,y+42))
    write(folder/'signal-area.json',results)
    sheet.save(folder/'moving-lamps.png')
    print([(r['file'],round(r['metres'],1),r.get('orange'),r.get('orangePerProjectedArea')) for r in results])


if __name__ == '__main__':
    main()
