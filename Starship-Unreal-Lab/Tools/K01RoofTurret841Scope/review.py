"""Compare the existing roof and reference to the live turret in the same two cameras."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from K01Nozzle832 import review as photo

ROOT = photo.EVIDENCE
OLD = ROOT/'K01Roof840r1/shipping/after/1080'
CASE = ROOT/'K01RoofTurret841Scope'
NEW = CASE/'shipping/after/1080'
OUT = CASE/'review'
LOW, HIGH = 'haven-glass.png', 'roof-service.png'
NEUTRAL = '上轮屋顶实拍'
ACTIVE = '本次停港实拍 · 现装炮台'


def registered_pairs():
    ref = photo.read(ROOT/'K01Roof840r1/review/acceptance.json')
    assert photo.sha(photo.REF) == ref['referenceSHA256']
    before_inputs = photo.read(OLD/'inputs.json')
    after_inputs = photo.read(NEW/'inputs.json')
    assert all(before_inputs[key] == after_inputs[key] for key in ('seedSHA256','mountedSHA256'))
    samples = {s['file']:s for s in photo.read(NEW/'captures.json')['samples']}
    image_pairs = {}
    proof = {}
    for name in (LOW, HIGH):
        old, cam, a = photo.shipping(OLD, name)
        new, new_cam, b = photo.shipping(NEW, name)
        assert old.size == new.size == (1920, 1080)
        assert cam == new_cam == ref['matchingCameras'][name]['camera'], (name,cam,new_cam)
        assert a['sha256'] == ref['matchingCameras'][name]['after']['sha256']
        image_pairs[name] = (old, new)
        turret = samples[name]['turret']
        assert len(turret) == 5 and all(row['visible'] and row['projected'] for row in turret)
        proof[name] = dict(old=a, new=b, camera=cam, mountedSHA256=before_inputs['mountedSHA256'],
                turretScreenCenters={p['asset'].split('.')[-1]:[round(p['screenX']),round(p['screenY'])] for p in turret})
    return image_pairs, proof


def main():
    image_pairs, proof = registered_pairs()
    OUT.mkdir(parents=True, exist_ok=True)
    photo.OUT = OUT
    ref = photo.picture(photo.REF).resize((1920,1080), Image.Resampling.LANCZOS)
    crops = {LOW:(690, 340, 1325, 522), HIGH:(0, 220, 1520, 904)}
    old, new = image_pairs[LOW]
    for name, box in crops.items():
        proof[name]['crop'] = list(box)
    # The concept has one low viewpoint; only that panel can be compared to it.
    labels = [('屋顶参考 · 设计图', ref), (NEUTRAL, old), (ACTIVE, new)]
    photo.board('boarding.jpg', [(name, img.crop(crops[LOW])) for name, img in labels], 760, 218, 1)
    photo.board('high.jpg', [(name, img.crop(crops[HIGH])) for name, img in
                zip((NEUTRAL, ACTIVE), image_pairs[HIGH])], 850, 383, 1)
    # The standing camera and near grate are both invariant through 839 -> 840r1.
    # Changes in this mask include cast shadows as well as direct image occlusion.
    with np.load(ROOT/'K01Roof839/review/boarding-groups.npz') as data:
        labels = data['names'].tolist()
        mask = np.isin(data['mask'], [i for i,v in enumerate(labels) if v.startswith('starboard 07')])
        x, y = data['origin']
    h, w = mask.shape
    rect = (x, y, x+w, y+h)
    delta = np.max(np.abs(np.asarray(old.crop(rect), dtype=np.int16)-
                          np.asarray(new.crop(rect), dtype=np.int16)),axis=2)[mask]
    proof[LOW]['nearGrilleLightOrOcclusion'] = dict(maskPixels=int(delta.size),
            pixelsChangedOver12=int(np.sum(delta>12)),medianAbsoluteRGB=float(np.median(delta)))
    geo_path = CASE/'geometry/roof-mount-geometry.json'
    geo = photo.read(geo_path)['versions']['840r1']
    assert geo['roofSHA256'] == photo.read(ROOT/'K01Roof840r1/review/acceptance.json')['sourceFBX']
    pieces = geo['geometryByPiece']
    def closest(zone):
        contacts = [measure for surfaces in pieces.values()
                    for feature, measure in surfaces.items() if feature.endswith(zone)]
        assert contacts and not any(row['overlapOrContact'] for row in contacts)
        return min(row['distanceCm'] for row in contacts)
    receipt = dict(photos=proof, reference=str(photo.REF),referenceSHA256=photo.sha(photo.REF),
                   geometry=str(geo_path),roof07ClearanceCm=closest('07'),roof08ClearanceCm=closest('08'),
                   note='Images compare appearances; shadows and perspective alone do not establish a mesh intersection.')
    (OUT/'images.json').write_text(json.dumps(receipt, indent=2, ensure_ascii=False),encoding='utf-8')


if __name__=='__main__':
    main()
