"""Project a wall-facing maintenance ladder into the existing Haven berth captures."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from shoulder_relief import pixels, read
from berth_panels653 import xyz
from diagnose import L, ref, write


def build():
    evidence = L / 'Automation/Evidence/HavenGallery697'
    study = read(evidence / 'sight-and-scale.json')
    floor = study['floorZcm']
    deck = 525
    mesh = []
    steel, rail = (105, 111, 108), (153, 151, 133)

    def box(name, x, y, z, colour):
        vertices = [[a, b, c] for c in z for b in y for a in x]
        faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4),
                 (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        mesh.append((name, np.array(vertices), faces, colour))

    box('landing', (570, 1640), (-2363, -2261), (deck-14, deck), steel)
    for z in (deck+45, deck+99):
        box('guard', (570, 1640), (-2266, -2261), (z-4, z), rail)
        box('end_guard', (570, 575), (-2363, -2266), (z-4, z), rail)
    box('end_post', (570, 574), (-2363, -2359), (deck, deck+99), steel)
    for x in (570, 785, 1000, 1215, 1430, 1636):
        box('post', (x, x+4), (-2266, -2261), (deck, deck+99), steel)
    for x in (590, 1080, 1595):
        # Model the full triangular wall corbel so both sides meet the wall.
        vertices = [[u, y, z] for u in (x, x+9)
                    for y, z in ((-2400, deck-14), (-2264, deck-14), (-2400, deck-100))]
        mesh.append(('wall_corbel', np.array(vertices),
                     [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], steel))
    x1, x2 = 1654, 1732
    for x in (x1, x2):
        box('ladder_rail', (x-3, x+3), (-2304, -2297), (floor, deck+102), rail)
        for z in np.linspace(floor+65, deck-45, 4):
            box('wall_standoff', (x-3, x+3), (-2400, -2304), (z, z+5), steel)
    rung_z = np.linspace(floor+22, deck-3, 23)
    for z in rung_z:
        box('rung', (x1, x2), (-2304, -2297), (z, z+4), rail)
    # The upper end opens sideways onto the landing, without crossing its deck.
    polys = []
    obj = ['# Station-space centimetres. Concept mesh only.']
    base = 1
    for name, vertices, faces, colour in mesh:
        obj.append('g ' + name)
        obj.extend('v %.3f %.3f %.3f' % tuple(point) for point in vertices)
        for face in faces:
            obj.append('f ' + ' '.join(str(base+i) for i in face))
            v = vertices[list(face)]
            normal = np.cross(v[1]-v[0], v[2]-v[0]).astype(float)
            normal /= np.linalg.norm(normal)
            polys.append((v, colour, normal))
        base += len(vertices)
    (evidence / 'wall-ladder-cm.obj').write_text('\n'.join(obj)+'\n', encoding='ascii')
    for key, row in study['capture'].items():
        frame = Path(row['source'])
        if not frame.is_absolute():
            frame = L / frame
        assert ref(frame)['sha256'] == row['sha256']
        camera = read(frame.parent/'phase-108.json')['presentationMetrics']['samples'][0]
        picture = Image.open(frame).convert('RGB')
        canvas = ImageDraw.Draw(picture)
        eye = xyz(camera['eye'])
        for v, colour, normal in sorted(polys, key=lambda p: -np.linalg.norm(p[0].mean(0)-eye)):
            shade = .72 + .37 * max(0, normal @ [-.3, .55, .77])
            canvas.polygon(list(map(tuple, pixels(v, camera, picture.size))),
                           fill=tuple(round(c*shade) for c in colour))
        picture.save(evidence / f'ladder-study-{key}.png')
        def projected(z):
            return pixels([[x1, -2300, z], [x2, -2300, z]], camera, picture.size)
        pts = np.concatenate([projected(floor), projected(deck)])
        row['ladder'] = dict(footAndTopRailEndsPx=pts.round(1).tolist(),
                             projectedRungWidthPx=round(float(np.linalg.norm(np.diff(projected(deck), axis=0))), 2),
                             bothInFrame=bool(np.all((pts >= 0) & (pts < picture.size))))
    study['ladderStudy'] = dict(platformCm=[570,1640,-2363,-2261,deck], railTopZcm=624,
                                rungCentreSpanCm=x2-x1, rungPitchCm=round(float(np.diff(rung_z)[0]), 2),
                                access='Side exit at east end of deck. Ladder rungs face into hangar.',
                                mesh=ref(evidence / 'wall-ladder-cm.obj'),
                                limits='Projection only. No scene depth, game lighting, native import, structural certification, collision or player interaction tests.')
    write(evidence/'sight-and-scale.json', study)


if __name__ == '__main__':
    build()
