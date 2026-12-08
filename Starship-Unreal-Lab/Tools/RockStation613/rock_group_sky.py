"""Trace the two designed sky gaps through all existing belt rocks at the approved camera."""
from pathlib import Path
import sys
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw
from notch669_compare import game, out, pack, unpack, ue_basis, xyz

sys.path.insert(0, str(game.lab/'Tools/RockEnvironment585'))
from c00_backdrop import raster


def selected_gaps(frame):
    # In this part of the approved drawing every column crosses, in order,
    # the thin shard, the main overhang and the lower wedge.
    gaps = [[], []]
    for x in range(290, 316):
        solid = frame[50:161, x].max(axis=1) > 5
        edges = np.where(solid[1:] != solid[:-1])[0] + 51
        assert not solid[0] and not solid[-1] and len(edges) == 6, (x, edges)
        for points, (start, end) in zip(gaps, [edges[1:3], edges[3:5]]):
            points.extend((x, y) for y in range(start, end))
    return gaps


def main():
    root = out.parent/'Notch713'
    dest = root/'rock-group'
    selected = dest/'selected-placement-720.png'
    handoff = game.read(pack.parent/'analysis-c00-cluster-p0/data/cluster.json')
    shot = handoff['camera']
    for key in ('image', 'layout', 'nativeGeometry', 'c00Display'):
        assert game.digest(Path(handoff[key]['path'])) == handoff[key]['sha256']
    assert game.digest(selected) == game.read(dest/'contact-constraints.json')['selectedImageSHA']
    concept = Image.open(selected).convert('RGB')
    gaps = selected_gaps(np.array(concept))
    parts = game.read(Path(handoff['nativeGeometry']['path']))['parts']
    meshes = {p['asset']: np.concatenate([np.array(s['vertices'])[np.array(s['indices']).reshape(-1, 3)]
                                          for s in p['sections']]) for p in parts}
    basis = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    eye = xyz(shot['siteCameraCm'])
    focal = 640 / np.tan(np.deg2rad(shot['fov']/2))
    left, top, right, bottom = 270, 30, 336, 181
    rows = game.read(Path(handoff['layout']['path']))['instances']
    traces = {p: [] for gap in gaps for p in gap}
    existing_rock = np.zeros((bottom-top, right-left), dtype=bool)
    for row in rows:
        axes = np.array([row[k] for k in ('xAxisUe', 'yAxisUe', 'zAxisUe')])
        if row.get('visualAsset'):
            assert row['id'] == 'C00' and row['visualAsset'].endswith('C00Notch')
            local = unpack(Path(handoff['c00Display']['path']))['tris'][:, :, [1, 0, 2]]
        else:
            local = meshes[row['asset']][:, :, [1, 0, 2]] * [-1, 1, 1]
        site = local @ axes * row['scale'] + row['locationUeCm']
        depth = np.full((bottom-top, right-left), np.inf)
        raster(depth, (site-eye) @ basis.T, focal, np.array([640, 360]), np.array([left, top]))
        existing_rock |= np.isfinite(depth)
        for (x, y), hits in traces.items():
            distance = depth[y-top, x-left]
            if np.isfinite(distance):
                hits.append((distance, row['id']))

    before = Image.open(handoff['image']['path']).convert('RGB')
    marked = before.copy()
    draw = ImageDraw.Draw(marked)
    readings = {}
    for name, gap in zip(('upper', 'lower'), gaps):
        owners, layers = Counter(), Counter()
        for point in gap:
            hits = sorted(traces[point])
            owners[hits[0][1] if hits else 'sky'] += 1
            layers.update([','.join(h[1] for h in hits) or 'sky'])
            draw.point(point, fill=('#50d6c8' if not hits else '#f4a956' if len(hits)==1 else '#f077c4'))
        readings[name] = dict(samplePixels=len(gap), nearest=dict(owners), frontToBack=dict(layers))
    # Locate the closest equally shaped strip of actual clear background. This
    # is guidance for placing the edge of a shard, not a move of either rock.
    x, y = np.array(gaps[0]).T
    hits, _, dx, dy = min(
        (int(existing_rock[y+dy-top, x+dx-left].sum()), dx*dx+dy*dy, dx, dy)
        for dx in range(-20, 21) for dy in range(-20, 21))
    readings['bestExistingUpperStrip'] = dict(dx=dx, dy=dy, hits=hits, testedPixels=len(x),
                                               searchRadiusPerAxisPx=20)
    crop = (255, 41, 450, 170)
    board = Image.new('RGB', (784, 285), '#12171d')
    for index, im in enumerate((marked, concept)):
        board.paste(im.crop(crop).resize((390, 258), Image.Resampling.NEAREST), (394*index, 24))
    draw = ImageDraw.Draw(board)
    draw.text((4, 4), 'Current | teal: clear / amber: one / pink: stacked', fill='white')
    draw.text((399, 4), 'Selected layout | same crop, 2x', fill='white')
    board.save(dest/'gap-ownership.png')
    game.write(dest/'gap-ownership.json', dict(views=readings, rockCount=len(rows), columns720=[290,315],
               originalSHA=handoff['image']['sha256'], selectedSHA=game.digest(selected),
               scope='Current rock triangles on pixel-centre rays; design gaps only, in the chosen columns. '
                     'Does not simulate the future mesh, station, lighting, anti-aliasing or ship clearance.'))
    print(readings)


if __name__ == '__main__':
    main()
