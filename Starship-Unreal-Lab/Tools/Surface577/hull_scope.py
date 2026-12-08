"""Visualise the measured hull boundary, without editing any model or image."""
import sys
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
from diagnose import L, A, E, module, read, write, ref


def main():
    package = A / 'ART-K01-01-exterior-refinement-v1/candidate-starboard-hull-p0'
    parser = module('scope_fbx577', package / 'source/k1_fbx.py')
    manifest = read(L / 'SourceData/import-manifest.json')
    own = next(p for p in manifest['parts'] if p['id'] == 'part_02484')
    source = package / 'fbx/part_02484.fbx'
    mesh = parser.batch_models(str(source), wanted={own['id']})[own['id']]
    triangles = mesh['V'][mesh['corners'][parser.triangles(mesh)]] * [100, -100, 100] + own['origin']
    area = np.linalg.norm(np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1) * .5
    scope = read(E / 'hull-panel-volume.json')
    clear = set(scope['sourceNeighbourClearFaces'])
    excluded = {r['sourceTriangle'] for r in scope['excluded']}
    # Coincident geometric edges, not the split UV/normal vertex indices.
    edges = defaultdict(list)
    for i in clear:
        points = [tuple(np.round(p, 5)) for p in triangles[i]]
        for a, b in zip(points, points[1:] + points[:1]):
            edges[tuple(sorted((a, b)))].append(i)
    neighbours = defaultdict(set)
    for faces in edges.values():
        for f in faces:
            neighbours[f].update(set(faces) - {f})
    unseen = set(clear)
    components = []
    while unseen:
        first = min(unseen)
        unseen.remove(first)
        found, pending = {first}, [first]
        while pending:
            f = pending.pop()
            for g in neighbours[f] & unseen:
                unseen.remove(g)
                found.add(g)
                pending.append(g)
        ids = sorted(found)
        t = triangles[ids]
        components.append(dict(sourceTriangles=ids, areaM2=float(area[ids].sum() / 10000),
                               boundsMinCm=t.min(axis=(0, 1)).tolist(), boundsMaxCm=t.max(axis=(0, 1)).tolist()))
    components.sort(key=lambda row: row['areaM2'], reverse=True)
    largest = set(components[0]['sourceTriangles'])
    write(E / 'hull-scope.json', dict(task='MAIN577', sources=[ref(source), ref(E / 'hull-panel-volume.json')],
        components=components, status='engineering boundary only; no asset altered or new author task issued',
        nextDecision='Use one coherent visible panel assembly, not every individually clear triangle; protect current identity artwork, perimeter and original neighbour contacts.'))
    font_path = 'C:/Windows/Fonts/msyh.ttc'
    title_font = ImageFont.truetype(font_path, 25)
    font = ImageFont.truetype(font_path, 17)
    for dims, name, title in [((0, 2), 'hull-scope-side', '右舷侧视：已测板面与需避让区域'),
                              ((0, 1), 'hull-scope-top', '俯视：保持船体轮廓，局部细化候选域')]:
        im = Image.new('RGB', (1440, 750), '#f5f6f7')
        draw = ImageDraw.Draw(im)
        lo = triangles[:, :, dims].min(axis=(0, 1)) * .01
        hi = triangles[:, :, dims].max(axis=(0, 1)) * .01
        scale = min(1290 / (hi[0] - lo[0]), 430 / (hi[1] - lo[1]))
        def points(tri):
            p = tri[:, dims] * .01
            return [(75 + (x - lo[0]) * scale, 645 - (y - lo[1]) * scale) for x, y in p]
        # Geometry-only diagram. No compositing onto historical game captures.
        for tri in triangles:
            draw.polygon(points(tri), fill='#dfe3e6')
        for ids, colour in [(clear - largest, '#a2c9e7'), (excluded, '#db786c'), (largest, '#258d83')]:
            for tri in triangles[sorted(ids)]:
                draw.polygon(points(tri), fill=colour, outline='#55616a')
        draw.text((45, 25), title, fill='#26323d', font=title_font)
        draw.text((45, 65), '源网格工程示意，非游戏实拍；颜色不代表新涂装', fill='#55616a', font=font)
        for i, (colour, caption) in enumerate([('#258d83', '最大连续候选面域'), ('#a2c9e7', '其它邻件未命中面'),
                                               ('#db786c', '5 cm 内移体与邻件接触/相交，排除')]):
            y = 112 + i * 28
            draw.rectangle((45, y, 61, y + 16), fill=colour)
            draw.text((70, y - 4), caption, fill='#26323d', font=font)
        draw.text((75, 677), '船尾 ←   X / m   → 船首；' + ('竖直为 Z 高度' if dims[1] == 2 else '竖直为 Y 右舷'), fill='#26323d', font=font)
        for x in np.arange(np.ceil(lo[0] / 2) * 2, hi[0] + .01, 2):
            px = 75 + (x - lo[0]) * scale
            draw.line((px, 649, px, 657), fill='#55616a')
            draw.text((px - 10, 657), f'{x:g}', fill='#55616a', font=font)
        im.save(E / (name + '.png'))
    print(dict(components=len(components), largest=components[:3]))


if __name__ == '__main__':
    main()
