"""Compare the fixed gameplay cameras and the chosen art for the shoulder and access door."""
import json
import sys
from pathlib import Path

from PIL import Image
import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
sys.path.insert(0, str(TOOLS))
from K01Nozzle832 import review as photo

EV = TOOLS.parent / 'Automation/Evidence'
BASE = EV / 'K01Cowl835/shipping/after'
CASE = EV / 'K01Shoulder836'
OUT = CASE / 'review'
DETAIL = 'shoulder-service.png'
ZONES = (438,393,826,633)


def cover_seam(im):
    # Dark trough under the cover, read from the identical boarding crop.
    # Average seven neighbouring columns to avoid a lone specular pixel.
    grey = np.asarray(im.convert('L'), dtype=float)
    return {str(x):472 + int(grey[472:511,x-3:x+4].mean(axis=1).argmin())
            for x in (510,565,645,690)}


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    photo.OUT = OUT
    reference = photo.picture(photo.REF).resize((1920,1080), Image.Resampling.LANCZOS)
    assert photo.sha(photo.REF) == '05ca4769ea0d7b1f1ff4948447e1f37ceb545d2ce36933ca4ded3eeeb4810f56'
    parts = photo.read(HERE/'model/manifest.json')['parts']
    hashes = {k:photo.sha(HERE/'model'/r['fbx']) for k,r in parts.items()}
    assert hashes == photo.read(OUT/'clay.json')['sha256'] == {k:r['sha256'] for k,r in parts.items()}
    preservation = photo.read(HERE/'model/check.json')
    assert preservation['hashes'] == hashes
    for groups in preservation['preserved'].values():
        for item in groups.values():
            assert item['positionErrorCm'] == item['uvError'] == 0
    playable = photo.read(CASE/'playable.json')
    assert photo.sha(Path(playable['launcher'])) == playable['launcherSha256']
    observer = photo.read(CASE/'observer/build.json')
    assert observer['sha256'] == playable['captureBinarySha256']
    pairs = {}
    seams = {}
    old_label,new_label = '改前  ·  MAIN835 实拍','改后  ·  MAIN836 实拍'
    for h in (720,1080):
        folder = CASE/'shipping/after'/str(h)
        captures = photo.read(folder/'captures.json')
        assert captures['clientSha256'] == observer['sha256']
        for name in ([photo.SIDE,photo.REAR,DETAIL] if h == 1080 else [photo.SIDE,photo.REAR]):
            before_dir = (CASE/'shipping/before' if name == DETAIL else BASE)/str(h)
            before,cam,old = photo.shipping(before_dir,name)
            after,matched,new = photo.shipping(folder,name)
            assert cam == matched and before.size == after.size == (h*16//9,h)
            shot = next(p for p in captures['samples'] if p['file']==name)
            for key,spec in parts.items():
                obj = shot['meshParts'][key]
                assert obj['triangles']==spec['triangles'] and not obj['collision'] and obj['visible']
            pairs[f'{h}/{name}'] = dict(before=old,after=new,camera=cam)
            if h != 1080:
                continue
            if name == photo.SIDE:
                seams = {k:cover_seam(im) for k,im in [('reference',reference),('835',before),('836',after)]}
                photo.board('zones-03-04-reference.jpg',
                    [('选定原图  ·  设计参考',reference.crop(ZONES)),(old_label,before.crop(ZONES)),(new_label,after.crop(ZONES))],
                    472,292,3)
                photo.board('boarding-whole.jpg',[(old_label,before.crop(photo.SIDE_ALL)),(new_label,after.crop(photo.SIDE_ALL))],
                            1000,340,1)
            elif name == DETAIL:
                photo.board('service-close.jpg',[(old_label,before),(new_label,after)],850,478,2)
            else:
                region = (358,335,1330,845)
                photo.board('stern.jpg',[(old_label,before.crop(region)),(new_label,after.crop(region))],690,365,2)
    tiles=[]
    for view,label in [('side','舷侧'),('upper','高位尾斜')]:
        for state,caption in [('assembly','装配灰模'),('changes','改动面单独显示')]:
            tiles.append((f'{label}  ·  {caption}',photo.picture(OUT/f'clay-{view}-{state}.png')))
    photo.board('grey-assembly.jpg',tiles,590,328,2)
    report=dict(candidate=hashes, reference=str(photo.REF),referenceSHA256=photo.sha(photo.REF),
                cameras=pairs,coverSeamY1080=seams,protectedEquipment=str(HERE/'model/check.json'),
                launcher=playable['launcher'], desktopInstalled=playable['installedOnDesktop'])
    (OUT/'acceptance.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(f'{len(pairs)} paired views, {len(parts)} runtime meshes')


if __name__ == '__main__':
    main()
