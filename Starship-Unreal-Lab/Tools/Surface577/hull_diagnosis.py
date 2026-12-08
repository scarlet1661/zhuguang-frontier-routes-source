"""Pin the existing K01 geometry/material boundary for the next visual stage.

No new art task is issued here, and no source asset or frozen pack is changed.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
from diagnose import L, A, E, read, write, sha, ref, module, density, weighted_quantile


def main():
    package = A / 'ART-K01-01-exterior-refinement-v1/candidate-starboard-hull-p0'
    fbx = package / 'fbx/part_02484.fbx'
    asset = L / 'Content/Exterior417/Meshes/batch_013_part_02484.uasset'
    assert sha(fbx) == 'a98728f40414743b642ee266922dac18de3261861cc4ff7ee2690a99df03a959'
    assert sha(asset) == '4643b9e64a67c1947aa061b935a141bbd3c9d71352e81f12cc95aa20f2c2dfae'
    live = read(E / 'hull-native/read.json')
    assert live['nativeExecuted'] and live['readOnly'] and live['inputs']['NORMAL'] is None
    pins = read(E / 'hull-native/inputs.json')['inputs']
    assert all(sha(L / name) == value for name, value in pins.items())
    k = module('hull_fbx577', A / 'ART-WORLD-14-belt-environment-v1/candidate-foundation-p0/source/k6_fbxio.py')
    d = k.read(fbx)
    o = next(n for n in d['top'] if n.name == 'Objects')
    g = o.one('Geometry')
    get = lambda n, name: k.value(n.one(name).props[0])
    v = get(g, 'Vertices').reshape(-1, 3)
    ix = get(g, 'PolygonVertexIndex')
    assert len(ix) == 6979 * 3 and np.all(ix[2::3] < 0)
    ix = np.where(ix < 0, -ix - 1, ix).reshape(-1, 3)
    uv_layer = next(n for n in g.find('LayerElementUV') if get(n, 'Name') == b'UVMap')
    uv = get(uv_layer, 'UV').reshape(-1, 2)[get(uv_layer, 'UVIndex')].reshape(-1, 3, 2)
    rows = read(package / 'data/face-map.json')['faces']
    selected = np.array([r[1] for r in rows])
    slots = get(g.one('LayerElementMaterial'), 'Materials')
    assert set(selected) == set(np.where(slots == 4)[0])
    # K01 source positions are metres. Verify the exporter setting before converting.
    global_settings = next(n for n in d['top'] if n.name == 'GlobalSettings')
    props = {k.value(n.props[0]): k.value(n.props[-1]) for n in global_settings.one('Properties70').kids}
    assert props[b'UnitScaleFactor'] == 100.0
    sv, area = density(v[ix[selected]] * 100.0, uv[selected], 1024)
    orm_path = package / 'textures/T_K01StarboardHullFore_ORM.png'
    orm = np.asarray(Image.open(orm_path).convert('RGB'))
    assert orm.shape == (1024, 1024, 3)
    uv_center = uv[selected].mean(axis=1)
    coords = np.stack([uv_center[:, 0] * 1024, (1 - uv_center[:, 1]) * 1024], axis=1)
    coords = np.clip(coords.astype(int), 0, 1023)
    samples = orm[coords[:, 1], coords[:, 0]].astype(float) / 255
    result = []
    for role in ('hullPaint', 'structure'):
        take = np.array([r[3] == role for r in rows])
        result.append(dict(role=role, triangles=int(take.sum()), areaM2=float(area[take].sum()),
            quantiles=[.1, .5, .9],
            leastResolvedPixelsPerMetre=weighted_quantile(sv[take, 1], area[take], [.1, .5, .9]),
            roughnessAtSourceTriangleCentres=weighted_quantile(samples[take, 1], area[take], [.1, .5, .9]),
            metallicAtSourceTriangleCentres=weighted_quantile(samples[take, 2], area[take], [.1, .5, .9])))
    source550 = read(L / 'Automation/Evidence/Identity550/source-integration.json')
    protected_bc = next(p for p in source550['files'] if p['path'] == 'Content/Exterior417/Textures/T_K01StarboardHullFore_BC.uasset')
    assert sha(L / protected_bc['path']) == protected_bc['sha256']
    # The old capture documents the material target. Only target assets, not the
    # entire old scene or light setup, are asserted unchanged.
    originals = read(L / 'Automation/Evidence/Identity550/originals-for-claude.json')
    write(E / 'hull-next-stage.json', dict(task='MAIN577', stage='2 engineering preflight; not a new Claude dispatch',
        sources=[ref(fbx), ref(asset), ref(orm_path), ref(package / 'data/face-map.json'),
                 ref(L / protected_bc['path']), ref(E / 'hull-native/read.json')],
        nativeMaterial=live, selectedSourceFaces=selected.tolist(), statistics=result,
        statisticsLimit='Area-weighted full-resolution UV density and one source-ORM sample per triangle centre; not compressed GPU or screen measurements.',
        observations=[
            'Current private right hull really has only BaseColor/ORM inputs; normal is unconnected. This is the prior accepted design, not a binding error.',
            'Roughness/metallic multipliers are 1, sRGB and compression match the contract; no evidence for repairing an import switch or globally increasing specular.',
            'MAIN550 hull marking and identity stripe remain installed and protected. Their old acceptance is not reopened.',
            'Existing starboard source changes 598 faces through a private slot. Original tangents remained frozen under UV-only scope; adding a non-flat normal map would require tangent-basis verification.',
            'The MAIN407 reflection experiment did not establish a benefit from darkening skylight or disabling reflections. It remains historical evidence, not a claim that current whole-scene lighting was retested.'
        ], nextScopeProposal=dict(region='右舷主舱外侧至驾驶舱过渡的一段连续板面与原结构接合；不改顶/尾已验样段或全船轮廓。',
            geometricApproach='先由实际源面确定可向内做厚度/收边的边界，保护玻璃、门框、内饰与已装K-01标记；不是直接把所有598面重新制作。',
            materialApproach='优先真实折边/面板层次与现有ORM。只有正常视距确需凹槽细节才引入私有Normal输入，并重算这一域切线；共享M_K01_Surface不改。',
            stillNeeded='精确改动面域和原实体内可用深度尚未核准，本文件不授权作者开工。MAIN577母岩/设备主备保持，不追加并行重复任务。'),
        imageIndex=ref(L / 'Automation/Evidence/Identity550/originals-for-claude.json'),
        artworkChanged=False, gameplayChanged=False, gpuRerun=False, desktop='MAIN576 r3 unchanged'))
    print(result)


if __name__ == '__main__':
    main()
