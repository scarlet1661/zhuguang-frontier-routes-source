"""Compare a private rock's visible and query FBXs at its installed transform (CPU)."""
import argparse
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from notch680_paths import swept_box
from notch669_compare import game, out, pack, unpack, xyz, ue_basis

sys.path.insert(0, str(game.lab / 'Tools/RockEnvironment585'))
from c00_backdrop import raster


def inspect(rock, visible, query, destination):
    dest = out.parent / 'Notch713'
    captures = game.read(dest / 'normal/shipping/720/captures.json')
    shot = next(s for s in captures['samples'] if s['file'] == 'approach-far.png')
    limits = game.read(dest / 'rock-group/contact-constraints.json')
    row = next(r for r in game.read(game.lab / 'Content/World428/Data/environment571.json')['instances']
               if r['id'] == rock)
    axes = np.array([row[k] for k in ('xAxisUe', 'yAxisUe', 'zAxisUe')])
    basis = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    eye = xyz(shot['siteCameraCm'])
    focal = 640 / np.tan(np.deg2rad(shot['fov'] / 2))
    half = np.array(limits['hullHalfCm'])
    roles, depths = {}, {}
    for role, path in [('visible', visible), ('query', query)]:
        triangles = unpack(path)['tris'][..., [1, 0, 2]] @ axes * row['scale'] + row['locationUeCm']
        if not len(triangles) or not np.isfinite(triangles).all():
            raise ValueError(f'Empty or non-finite rock mesh: {path}')
        depth = np.full((720, 1280), np.inf)
        raster(depth, (triangles-eye) @ basis.T, focal, np.array([640,360]), np.array([0,0]))
        depths[role] = depth
        roles[role] = dict(file=str(path.resolve()), sha256=game.digest(path), triangles=len(triangles),
                           hullSweepsM={k:swept_box(triangles, c['startSiteCm'], c['endSiteCm'], half)
                                        for k,c in limits['cases'].items()})

    display, contact = depths['visible'], depths['query']
    invisible_wall = np.isfinite(contact) & ~np.isfinite(display)
    unsupported_face = np.isfinite(display) & ~np.isfinite(contact)
    both = np.isfinite(display) & np.isfinite(contact)
    delta = np.zeros_like(display)
    delta[both] = (display[both]-contact[both])/100  # Camera-forward depth, metres.
    # Store the extrema separately from the one-metre diagnostic overlay.
    photo = dest/'normal/shipping/720/approach-far.png'
    assert game.digest(photo) == captures['images'][photo.name]
    pixels = np.array(Image.open(photo).convert('RGB'))
    pixels[invisible_wall] = (255, 85, 82)
    pixels[unsupported_face] = (50, 223, 239)
    pixels[both & (delta > 1)] = (249, 182, 59)
    pixels[both & (delta < -1)] = (108, 152, 255)
    destination.mkdir(exist_ok=True, parents=True)
    Image.fromarray(pixels).save(destination/'depth-overlay-720.png')
    reports = dict(instance=rock, roles=roles, photoSHA=game.digest(photo),
                   missingDisplayPixels=int(invisible_wall.sum()), missingQueryPixels=int(unsupported_face.sum()),
                   maxQueryProtrudesInViewM=float(delta.max()), maxQueryRecedesInViewM=float(-delta.min()),
                   pixelsQueryProtrudesOver1m=int((delta>1).sum()), pixelsQueryRecedesOver1m=int((delta< -1).sum()),
                   publishedC00SweepsM={k:v['firstContactM'] for k,v in limits['cases'].items()},
                   scope='Single-instance source FBXs in the archived rock export frame, same installed transform. '
                         'Two-sided pixel-centre camera rays without other objects. Four continuous hull sweeps. '
                         'Not a cooked query, all-direction clearance test or rendering of the candidate.')
    game.write(destination/'fit.json', reports)
    return reports


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('instance')
    parser.add_argument('visible', type=Path)
    parser.add_argument('query', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    result = inspect(args.instance, args.visible, args.query, args.output)
    print({k:result[k] for k in ('missingDisplayPixels','missingQueryPixels','maxQueryProtrudesInViewM')})
    print({role:r['hullSweepsM'] for role,r in result['roles'].items()})
