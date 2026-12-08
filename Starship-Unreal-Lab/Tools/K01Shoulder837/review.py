"""Pair MAIN836 and MAIN837 photographs after verifying source, camera and mount."""
import json
import sys
from pathlib import Path

from PIL import Image
import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
sys.path.insert(0, str(TOOLS))
from K01Nozzle832 import review as photo

BASE = photo.EVIDENCE / 'K01Shoulder836/shipping/after'
CASE = photo.EVIDENCE / 'K01Shoulder837'
OUT = CASE / 'review'
DETAIL = 'shoulder-service.png'


def lower_seam(photo_frame):
    # Three vertical strips under the central cover, same 1080p service eye.
    grey = np.asarray(photo_frame.convert('L'))
    return {str(x): int((np.median(grey[317:367, x-3:x+4], axis=1) < 60).sum())
            for x in (675, 850, 1075)}


def main():
    photo.OUT = OUT
    parts = photo.read(HERE / 'model/manifest.json')['parts']
    clay_hashes = photo.read(OUT / 'clay.json')
    assert clay_hashes == {key: photo.sha(HERE / 'model' / spec['fbx']) for key,spec in parts.items()}
    playable = photo.read(CASE / 'playable.json')
    assert photo.sha(Path(playable['launcher'])) == playable['launcherSha256']
    original = photo.picture(photo.REF).resize((1920, 1080), Image.Resampling.LANCZOS)
    labels = ['改前  ·  MAIN836 实拍', '改后  ·  MAIN837 实拍']
    pairs = {}
    rim = {}
    for height in (720, 1080):
        after_dir = CASE / 'shipping/after' / str(height)
        before_dir = BASE / str(height)
        inputs = photo.read(after_dir / 'inputs.json')
        overlay = photo.read(CASE / 'assets' / inputs['assetRecipe'] / 'overlay.json')
        assert inputs['mountedSHA256'] == overlay['mountedSHA256'] == playable['bundleSha256']
        assert {key: row['fbxSHA256'] for key,row in overlay['parts'].items()} == clay_hashes
        frames = [photo.SIDE, photo.REAR, DETAIL] if height == 1080 else [photo.SIDE, photo.REAR]
        for name in frames:
            a, old_cam, old_info = photo.shipping(before_dir, name)
            b, new_cam, new_info = photo.shipping(after_dir, name)
            assert old_cam == new_cam and a.size == b.size == (height * 16 // 9, height)
            pairs[f'{height}/{name}'] = dict(before=old_info, after=new_info, camera=new_cam)
            if height != 1080:
                continue
            pics = [a, b]
            if name == photo.SIDE:
                photo.board('boarding.jpg', [(s, im.crop(photo.SIDE_ALL)) for s,im in zip(labels,pics)], 1050,355,1)
                crop = (438,393,826,633)
                photo.board('reference.jpg', [(s,im.crop(crop)) for s,im in
                            zip(['选定原图  ·  设计参考', *labels], [original, *pics])],440,275,3)
            elif name == photo.REAR:
                photo.board('stern.jpg', [(s, im.crop((358,335,1330,845))) for s,im in zip(labels,pics)],660,350,2)
            else:
                rim = {'MAIN836': lower_seam(a), 'MAIN837': lower_seam(b)}
                photo.board('service.jpg', [(s, im.crop((305,84,1715,775))) for s,im in zip(labels,pics)],1040,510,1)
                close = (1190,140,1710,490)
                photo.board('shoulder-curve.jpg', [(s, im.crop(close)) for s,im in zip(labels,pics)],520,350,2)
    clay = [(f'{view_label}  ·  {state_label}',photo.picture(OUT/f'{view}-{state}.png'))
            for view,view_label in [('side','登船侧'),('upper','高位尾斜')]
            for state,state_label in [('assembly','装配灰模'),('changed','本轮改动面')]]
    photo.board('grey.jpg',clay,600,335,2)
    report = dict(sourceFBX=clay_hashes, cameras=pairs, serviceLowerSeamDarkPixels=rim, launcher=playable['launcher'],
                  desktopInstalled=playable['installedOnDesktop'])
    (OUT/'acceptance.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(f'{len(pairs)} matched photos; {playable["launcher"]}')


if __name__ == '__main__':
    main()
