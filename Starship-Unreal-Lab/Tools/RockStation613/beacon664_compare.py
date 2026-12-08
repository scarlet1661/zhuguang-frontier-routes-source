"""Measure only the two installed signal heads and supports at the recorded voyage poses."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw

from transfer659_sight import lab, evidence, read, mine_rows
sys.path[:0] = [str(lab/'Tools/Outer561'), str(lab/'Tools/Foundation574')]
from review import unpack, write, sha
from check_views import xyz, ue_basis


def project(mesh, row, sample, size):
    w, h = size
    pos = mesh[:, :, [1,0,2]] @ np.array([row[key+'AxisUe'] for key in 'xyz']) + np.array(row['locationUeCm'])
    basis = ue_basis(xyz(sample['rotation'])) @ ue_basis(xyz(sample['siteRoot'].split('|')[1])).T
    q = (pos/100 - xyz(sample['siteCameraCm'])/100) @ basis.T
    if q[:, :, 0].min() <= 0:
        return None
    return [w/2,h/2] + w*.5/np.tan(np.deg2rad(sample['fov']*.5))*q[:, :, 1:]*[1,-1]/q[:, :, :1]


def main(height):
    dest = evidence/'Beacon664'
    folder = dest/'shipping'/str(height)
    report = read(folder/'phase-108.json')
    assert report['passed'] and not any(report[field] for field in ('personalSaveAccessed','nativeWindow','osInput'))
    photos = {s['file']:s for s in report['presentationMetrics']['samples']}
    source = next((lab.parent/'Starship-Interior/artifacts/gameplay-art').glob(
        'ART-WORLD-02-*/staging-p1/fbx/SM_W02_Relay_MastBeacons_C0_LOD2.fbx'))
    mesh = unpack(source)
    assert sha(source) == read(evidence/'Mouth624/cockpit-worksite/beacon-study.json')['source']
    rows = mine_rows('Canopy657')
    pairs = []
    for key in ('approach-far','approach-near','mouth','berth-wide'):
        before, after = [photos[key+suffix+'.png'] for suffix in ('','-paint')]
        assert all(v == after[k] for k,v in before.items() if k != 'file'), key
        images = [Image.open(folder/p['file']).convert('RGB') for p in (before,after)]
        w,h = images[0].size
        assert h == height and (w,h) == images[1].size
        arrays = [np.asarray(im).astype(float) for im in images]
        masks = [Image.new('L',(w,h)) for _ in range(2)]
        for slot,mask in enumerate(masks):
            draw = ImageDraw.Draw(mask)
            for row in ('belt_mine/reuse04','belt_mine/reuse05'):
                faces = project(mesh['tris'][mesh['slots']==slot], rows[row], before, (w,h))
                if faces is not None:
                    for tri in faces:
                        draw.polygon([tuple(pt) for pt in tri], fill=255)
        mount, lens = [np.asarray(m)>0 for m in masks]
        mount &= ~lens
        # Exclude HUD when the berth view clips the lamps at the top.
        mount[:int(53*h/720)] = False
        lens[:int(53*h/720)] = False
        row = dict(view=key,stock=sha(folder/before['file']),painted=sha(folder/after['file']),
                   matchedCameraAndExposure=True,mountPixels=int(mount.sum()),lensPixels=int(lens.sum()))
        if mount.any():
            lum = [im @ [0.2126,0.7152,0.0722] for im in arrays]
            row['mountMedianLuma255'] = [round(float(np.median(v[mount])),1) for v in lum]
            row['mountPixelsMeanRGBChangeOver6'] = int(((np.abs(arrays[1]-arrays[0]).mean(2)>6)&mount).sum())
        row['warmLensPixels'] = [int((lens & (im[:,:,0]>175) & (im[:,:,0]>im[:,:,1]+45)).sum()) for im in arrays]
        pairs.append(row)
    write(folder/'mount-comparison.json', dict(views=pairs,scope='Projected structure excluding lens and HUD; includes subpixel edges. Stock and candidate taken in the same process.'))
    print(pairs)


if __name__ == '__main__':
    main(int(sys.argv[1]))
