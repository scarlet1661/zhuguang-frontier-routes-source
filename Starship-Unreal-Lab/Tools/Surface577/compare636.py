"""Measure the same-session front pane against a local control at native screenshot scale."""
from PIL import Image, ImageDraw
import numpy as np

from canopy636 import out, read_panes, xyz, ue_basis, read, ref, write


def front_mask(size, sample, triangles):
    width, height = size
    focal = width * .5 / np.tan(np.deg2rad(sample['fov'] / 2))
    axes = ue_basis(xyz(sample['rotation']))
    mask = Image.new('1', size)
    draw = ImageDraw.Draw(mask)
    for triangle in triangles:
        local = (triangle - xyz(sample['eye'])) @ axes.T
        assert (local[:, 0] > 0).all()
        u = width * .5 + focal * local[:, 1] / local[:, 0]
        v = height * .5 - focal * local[:, 2] / local[:, 0]
        draw.polygon(list(zip(u, v)), fill=1)
    return mask


def measure(folder):
    samples = read(folder / 'phase-108.json')['presentationMetrics']['samples']
    _, triangles, *_ = next(p for p in read_panes() if p[0] == 'part_01822')
    metrics = {}
    for baseline, candidate in zip(samples[::2], samples[1::2], strict=True):
        paths = [folder / s['file'] for s in (baseline, candidate)]
        a, b = [np.asarray(Image.open(p).convert('RGB'), dtype=np.int16) for p in paths]
        assert a.shape == b.shape and baseline['eye'] == candidate['eye']
        height, width, _ = a.shape
        mask = front_mask((width, height), baseline, triangles)
        x1, y1, x2, y2 = mask.getbbox()
        pane = np.asarray(mask, dtype=bool)
        control = np.zeros_like(pane)
        control[max(y1-16, 0):min(y2+16, height), max(x1-16, 0):min(x2+16, width)] = True
        control &= ~pane
        delta = np.abs(a-b)
        def stats(region):
            d = delta[region]
            return dict(pixels=len(d), meanAbsRGB=round(float(d.mean()), 3),
                        changedAbove6=int((d.max(axis=1)>6).sum()),
                        changedAbove20=int((d.max(axis=1)>20).sum()))
        metrics[baseline['file']] = dict(frames=[ref(p) for p in paths], projectedBox=[x1,y1,x2,y2],
            projectedFront=stats(pane), surroundingControl=stats(control))
    write(out/'comparison.json', dict(samples=metrics, scope='Source pane projection includes occluded pixels. Same-camera delta, before visual decision.'))

if __name__ == '__main__':
    measure(out/'720')
