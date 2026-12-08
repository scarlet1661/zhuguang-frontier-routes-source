"""MAIN189: CPU-only, read-only acceptance of GP007 r3. No engine or author CLI.

The author drawing functions are selected from an inspected AST for in-memory
reproduction. Independent pixel and triangle checks determine acceptance.
"""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
import ast, hashlib, importlib.util, json, math, sys, traceback
from collections import Counter
from datetime import datetime
from pathlib import Path
sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('main187', LAB/'Tools/Review-TransitR4-187.py')
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
np, Image, R, W, sha = h.np, h.Image, h.R, h.W, h.sha
from PIL import ImageDraw
ART = h.ART
P = ART/'ART-GP-007-interceptor-concept-r3/staging'
P2 = ART/'ART-GP-007-interceptor-concept-r2/staging'
P1 = ART/'ART-GP-007-interceptor-concept/staging'
E = LAB/'Automation/Evidence/GP007R3-20261027'/('run-'+datetime.now().strftime('%H%M%S-%f'))
DIGEST = '4208fb5109a7a834ba232e2b7d0d23fc67c76e25f8b778c24ba23943fdfee84d'


def border(a, n):
    return int(max(a[:n].max(), a[-n:].max(), a[:, :n].max(), a[:, -n:].max()))


def drawing_functions():
    names = {'G', 'g_prop', 'g_sens', 'g_power', 'g_cool', 'g_weap', 'modifier', 'master', 'valley', 'sha_png'}
    tree = ast.parse((P/'source/gp007_r3_icons.py').read_text(encoding='utf-8-sig'))
    nodes = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names]
    assert {n.name for n in nodes} == names
    ns = dict(np=np, Image=Image, ImageDraw=ImageDraw, math=math, hashlib=hashlib, S=512, K=8., W=33.6)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), '<inspected-pure-drawing-defs>', 'exec'), ns)
    return ns


def independent_gap(a, body, modifier):
    """Require both expected strokes, then inspect their gap, including merged runs.

    Only the declared middle rows are tested; this is not a general recognizer.
    Empty-body rows are not successful measurements. No complete pair is unknown.
    """
    pairs = []
    for y in range(int(len(a)*.3), int(len(a)*.62)):
        for side, flip in [('left', False), ('right', True)]:
            av, bv, mv = (v[y, ::-1] if flip else v[y] for v in (a, body, modifier))
            bb = np.flatnonzero(bv[:len(a)//2] >= 200)
            mm = np.flatnonzero(mv[:len(a)//2] >= 200)
            if not len(bb) or not len(mm):
                continue
            start, end = int(mm[-1]), int(bb[0])
            value = int(av[start:end+1].min()) if end > start else 255
            pairs.append(dict(row=y, side=side, modifierEnd=start, bodyStart=end, valleyAlpha=value))
    return dict(pairs=len(pairs), worstValleyAlpha=max((r['valleyAlpha'] for r in pairs), default=None), samples=pairs)


def main():
    E.mkdir(parents=True, exist_ok=False)
    before = h.inventory(P, DIGEST)
    m = R(P/'manifest.json'); deps = m['dependencies']
    assert m['conceptOnly'] and not m['installable'] and not m['unrealVerified']
    assert m['runtimeKeys'] is None and m['runtimeKeysStage6'] is None and not m['main183Changed']
    packages = {P: before}; dep_report = {}
    for label, v in deps['packages re-verified (not written)'].items():
        path = ART/v['path'].split('/gameplay-art/')[-1]
        entries = h.inventory(path, v['sha256sumsSha256'])
        assert len(entries) == v['files']
        packages[path] = entries
        dep_report[label] = dict(sha256sums=v['sha256sumsSha256'], entries=len(entries), files=len(entries)+1)
    def dep(path, expected):
        assert sha(path) == expected, str(path)
        dep_report[str(path.relative_to(h.ROOT)) if path.is_relative_to(h.ROOT) else path.name] = expected
    for path, value in deps['task'].items():
        if path.startswith('Automation/'):
            dep(LAB/path, value)
    for path, value in deps['geometry (read-only dump of KestrelExterior.blend by TRANSIT-01 r1 dump_k01.py)'].items():
        if path != 'KestrelExterior.blend':
            dep(ART/path, value)
    ref = LAB/'Automation/Evidence/TransitR3-20261026/reference-membership.json'
    dep(ref, deps['Automation/Evidence/TransitR3-20261026/reference-membership.json'])
    dep(P2/'data/turret-occlusion-r2.json', deps['ART-GP-007 r2 data/turret-occlusion-r2.json (pivots, ring XY gaps)'])
    dep(h.PACK/'data/clearance-r4.json', deps['ART-FUT-TRANSIT-01 r4 data/clearance-r4.json (pod boxes)'])
    for name, value in deps['font (board text only, not shipped)'].items():
        dep(Path('C:/Windows/Fonts')/name, value)
    for name, v in m['localDiff']['source'].items():
        assert sha(P2/name) == v['r2'] == v['r3'] == sha(P/name) and not v['changed']
    diff = m['localDiff']['icons r3 (replace r1)']
    old_review = R(LAB/'Automation/Evidence/TransitR4-20261027/gp007-r2-review.json')
    expected = {f"icons/{r['size']}/{r['key']}.png" for r in old_review['remainingStrict2pxFailures']}
    assert set(diff) == expected and len(expected) == 20
    for name, v in diff.items():
        assert sha(P1/name) == v['r1'] and sha(P/name) == v['r3'] and v['r1'] != v['r3']
    print('Package, exact 20-file change scope and frozen dependencies passed', flush=True)

    comp = R(P/'data/icon-composite-r3.json'); catalog = R(P2/'icons/icons.json')
    keys = {v['key'] for v in catalog}
    assert set(comp['files']) == {f'icons/{size}/{key}.png' for size in (48, 64) for key in keys}
    assert set(comp['files']) == set(m['compositeIcons']['files']) and comp['count'] == 52
    icons = {}; masks = {48: set(), 64: set()}; layers = Counter()
    for name, row in comp['files'].items():
        path, layer = next((p/name, label) for p, label in [(P, 'r3'), (P2, 'r2'), (P1, 'r1')] if (p/name).is_file())
        assert layer == row['layer'] == m['compositeIcons']['files'][name]['layer']
        assert sha(path) == row['sha256'] == m['compositeIcons']['files'][name]['sha256']
        im = Image.open(path); size = int(name.split('/')[1]); a = np.array(im)[:, :, 3]
        assert im.mode == 'RGBA' and im.size == (size, size) and a.max() == 255
        assert (np.array(im)[:, :, :3] == 255).all()
        assert border(a, 2) == row['border2pxMaxAlpha'] == 0
        assert border(a, 1) == row['edge1pxMaxAlpha'] == 0
        icons[name] = dict(layer=layer, sha256=sha(path), border2pxMaxAlpha=border(a, 2))
        masks[size].add(a.tobytes()); layers[layer] += 1
    assert all(len(v) == 26 for v in masks.values()) and layers == {'r1': 24, 'r2': 8, 'r3': 20}
    ns = drawing_functions(); funcs = {k: ns[v] for k, v in [('propulsion', 'g_prop'), ('sensor', 'g_sens'), ('power', 'g_power'), ('cooling', 'g_cool'), ('weapon', 'g_weap')]}
    mods = {'degraded': 'underline', 'failed': 'slash', 'isolated': 'brackets'}
    measurements = R(P/'icons/r3-icons.json'); reproduced = []; gaps = {}
    assert len(measurements['rows']) == 35
    for row in measurements['rows']:
        key, size = row['key'], row['size']; _, component, state = key.split('_')
        fn, mod = funcs[component], mods[state]
        old = ns['master'](fn, mod, 0, 0, 0).png(size)
        new = ns['master'](fn, mod, 1, 1, 2.5, 3.6).png(size)
        name = f'icons/{size}/{key}.png'
        assert ns['sha_png'](new) == row['sha256'] == sha(P/name), name
        a, b = np.array(old)[:, :, 3], np.array(new)[:, :, 3]
        assert row['delivered'] == (size != 24)
        for tag, ar in [('before', a), ('after', b)]:
            assert row[tag] == dict(edge1px=border(ar, 1), border2px=border(ar, 2))
        assert row['alphaSumBefore'] == int(a.sum()) and row['alphaSumAfter'] == int(b.sum())
        if size != 24:
            assert ns['sha_png'](old) == sha(P1/name)
        if state == 'isolated':
            body = ns['G'](.66, (32, 29)); fn(body)
            modifier = ns['G'](); ns['modifier'](modifier, 'brackets', 1, 1, 2.5, 3.6)
            gaps[name] = independent_gap(b, np.array(body.png(size))[:, :, 3], np.array(modifier.png(size))[:, :, 3])
            assert ns['valley'](b.astype(int), range(int(size*.3), int(size*.62))) == row['bracketBodyValley']['after']
        reproduced.append(name)
    # A deliberately fused row must not receive a successful separation score.
    fused = np.zeros((48, 48), np.uint8); fused[14:29, 5:23] = 255
    fused_body = np.zeros_like(fused); fused_body[14:29, 15:23] = 255
    fused_mod = np.zeros_like(fused); fused_mod[14:29, 5:8] = 255
    meta = dict(authorValley=ns['valley'](fused, range(14, 29)), independent=independent_gap(fused, fused_body, fused_mod))
    assert meta['authorValley'] == 0 and meta['independent']['worstValleyAlpha'] == 255
    icon_report = dict(status='strict-padding-and-reproduction-passed', compositeFiles=52, layers=dict(layers), resolved=icons,
                       targetChanges=20, reproducedFiles=reproduced, zeroInsetReproducesR1=20, bracketSeparation=gaps,
                       fusedStrokeNegativeFixture=meta, diagnostic24NotApprovedForHUD=True)
    W(E/'icons.json', icon_report)
    print('52 resolved icons have transparent 2px borders; 35 in-memory reproductions match bytes', flush=True)

    work = ART/'ART-FUT-TRANSIT-01-concept/work'
    t = np.load(work/'k01_tris.npz')['tris'].astype(np.float64); objects = R(work/'k01.json')['objects']
    members = R(ref)['objects']; assert len(objects) == len(members)
    for o, mb in zip(objects, members):
        assert o['name'] == mb['referenceObject'] and o['collections'][0] == mb['collection'] and o['triangles'] == mb['triangles']
    owner = np.repeat(np.arange(len(objects)), [o['triangles'] for o in objects])
    active = np.array([o['currentImportedAndBound'] for o in members], bool)
    cur, cid = t[active[owner]], owner[active[owner]]
    assert len(cur) == 275300 and int(active.sum()) == 1370
    mesh = h.RayMesh(cur); rays = R(P/'data/sightline-r3.json')
    r2 = R(P2/'data/turret-occlusion-r2.json'); clr = R(h.PACK/'data/clearance-r4.json')
    pivots = {k.split()[0]: [0., v['yM'], v['pivotZM']] for k, v in r2['results']['currentImportMatched']['candidates'].items()}
    boxes = {k.split()[0].replace('JC-', ''): v['boxM'] for k, v in clr['candidates'].items() if k.split()[0] in ('JC-A2', 'JC-A2f', 'JC-C2')}
    assert rays['pivotsBlenderM'] == pivots and rays['pods'] == boxes
    assert rays['conceptOnly'] and not rays['unrealVerified'] and rays['runtimeKeysStage6'] is None and not rays['main183Changed']
    def direction(el):
        e = math.radians(el)
        return np.array([0., -math.cos(e), math.sin(e)])
    def hull(tur, el):
        hit = mesh.hit(np.array(pivots[tur]), direction(el))
        return dict(distance=None if hit is None else hit[0], object=None if hit is None else objects[cid[hit[1]]]['name'], triangle=None if hit is None else hit[1])
    def box(tur, pod, el):
        b = boxes[pod]
        return h.ray_box(np.array(pivots[tur]), direction(el), np.array([b[a][0] for a in 'xyz']), np.array([b[a][1] for a in 'xyz']))
    def same(a, b):
        return (a is None and b is None) or (a is not None and b is not None and abs(a-b) < 1e-6)
    witnesses = []
    for w in rays['witnessRays']:
        assert w['azimuthDeg'] == 180
        tur, pod, el = w['turret'], w['pod'], w['elevationDeg']
        hit, bx = hull(tur, el), box(tur, pod, el)
        new = bool(bx is not None and (hit['distance'] is None or bx[0] < hit['distance']))
        assert same(hit['distance'], w['hullFirstDistanceM']) and hit['object'] == w['hullFirstObject']
        assert bx is not None and same(bx[0], w['podEntryDistanceM']) and same(bx[1], w['podExitDistanceM'])
        assert new == w['podIsNewFirstBlocker']
        point = np.array(pivots[tur])+bx[0]*direction(el)
        assert np.max(np.abs(point-np.array(w['podEntryBlenderM']))) < 1e-6
        witnesses.append(dict(turret=tur, pod=pod, elevationDeg=el, hull=hit, box=bx, newFirstBlocker=new, entry=point.tolist()))
    assert len(witnesses) == 6 and sum(w['newFirstBlocker'] for w in witnesses) == 4
    print('Four A2/A2f counterexamples and both C2 controls independently reproduced', flush=True)
    sweep, differences, corroboration = {}, [], []
    for tur in pivots:
        hits = {el: hull(tur, el) for el in np.arange(-30., 10.001, .5)}
        for pod in boxes:
            key = tur+'+'+pod; rows = rays['azimuth180Sweep'][key]['rows']
            assert [r['el'] for r in rows] == list(hits)
            bands = []; measured = []
            for row in rows:
                el = row['el']; hit = hits[el]; bx = box(tur, pod, el)
                new = bool(bx is not None and (hit['distance'] is None or bx[0] < hit['distance']))
                state = 'podNewFirstBlocker' if new else ('hullFirst' if hit['distance'] is not None else 'clear')
                if new: bands.append(el)
                assert same(None if bx is None else bx[0], row['podEntryDistanceM'])
                observed = dict(el=el, state=state, hull=hit, podEntry=None if bx is None else bx[0])
                measured.append(observed)
                if state != row['state'] or not same(hit['distance'], row['hullFirstDistanceM']) or hit['object'] != row['hullFirstObject']:
                    differences.append(dict(key=key, delivered=row, measured=observed))
            band = [min(bands), max(bands)] if bands else None
            sweep[key] = dict(rows=measured, bandDeg=band, sameBlockerSampleList=bands == rays['azimuth180Sweep'][key]['podNewFirstBlockerElevationsDeg'])
        print('Sweep independently measured:', tur, flush=True)
    # For disagreements, independently solve the triangle plane and barycentrics.
    # Record dtype precision: longdouble is still 64-bit on this Windows runtime.
    seen = set()
    for diffrow in differences:
        tur = diffrow['key'].split('+')[0]; observed = diffrow['measured']; el = observed['el']
        if (tur, el) in seen: continue
        seen.add((tur, el)); tri = cur[observed['hull']['triangle']].astype(np.longdouble)
        a, b, c = tri; o = np.array(pivots[tur], dtype=np.longdouble); d = direction(el).astype(np.longdouble)
        e1, e2 = b-a, c-a; normal = np.cross(e1, e2)
        distance = np.dot(a-o, normal)/np.dot(d, normal); point = o+distance*d; q = point-a
        aa, bb, ab = np.dot(e1, e1), np.dot(e2, e2), np.dot(e1, e2); det = aa*bb-ab*ab
        u = (np.dot(q, e1)*bb-np.dot(q, e2)*ab)/det
        v = (np.dot(q, e2)*aa-np.dot(q, e1)*ab)/det
        corroboration.append(dict(turret=tur, elevationDeg=el, triangle=tri.astype(float).tolist(), point=point.astype(float).tolist(),
                                  planeDistanceM=float(distance), barycentric=[float(1-u-v), float(u), float(v)],
                                  insideWithin1eMinus12=bool(min(u, v, 1-u-v) >= -1e-12), longdoubleBits=np.finfo(np.longdouble).bits))
    contacts = {}
    for key, record in rays['fiveThings'].items():
        tur, pod = key.split('+'); p, b = np.array(pivots[tur]), boxes[pod]
        lo, hi = np.array([b[a][0] for a in 'xyz']), np.array([b[a][1] for a in 'xyz'])
        dist = float(np.linalg.norm(np.maximum(np.maximum(lo-p, p-hi), 0))); radius = math.sqrt(1.8**2+2*.06**2)
        assert record['deployedBarrelContact']['gapM'] == round(dist-radius, 4)
        assert record['deployedBarrelContact']['clear'] == (dist > radius)
        assert record['stowPath']['value'] is None and record['heat']['value'] is None
        contacts[key] = dict(pivotBoxDistanceM=dist, straightBarrelBoundingRadiusM=radius, gapM=dist-radius)
    ray_report = dict(referenceObjects=1370, referenceTriangles=275300, referenceMembershipSha256=sha(ref),
                      witnesses=witnesses, sweeps=sweep, differences=differences, nearestTrianglePlaneCrossChecks=corroboration,
                      contacts=contacts, method='canonical x=0; double-sided triangle with barycentric tolerance 1e-8; box slab tolerance 1e-12',
                      scope='static reference triangles and boxes; no complete firing arc, motion, heat or native Unreal check')
    W(E/'rays.json', ray_report)
    for path, entries in packages.items():
        assert h.inventory(path, sha(path/'SHA256SUMS.txt')) == entries, str(path)
    out = dict(task='MAIN189', time=datetime.now().astimezone().isoformat(), status='measurements-complete-decision-pending',
               package=str(P.relative_to(h.ROOT)), sha256sums=DIGEST, entries=len(before), actualFiles=len(before)+1,
               dependencies=dep_report, icons='icons.json', rays='rays.json',
               witnessPassed=6, iconChangesPassed=20, compositeIconsPassed=52,
               sweepDifferingRows=len(differences), sweepDifferingUniqueRays=len(seen),
               sweepClassificationDifferences=sum(d['delivered']['state'] != d['measured']['state'] for d in differences),
               sweepBandsUnchanged=all(v['sameBlockerSampleList'] for v in sweep.values()),
               actualBracketGaps={k: {a: v[a] for a in ('pairs', 'worstValleyAlpha')} for k, v in gaps.items()},
               generatorNegativeFixture=dict(authorValley=meta['authorValley'], correctValley=meta['independent']['worstValleyAlpha']),
               sourcePackagesUnchanged=True, codeChanged=False, desktopChanged=False, unityAccessed=False, personalSaveAccessed=False,
               engineStarted=False, gpuUsed=False, sourceArtWritten=False, artInstalled=False, activeBackgroundTasks=[])
    W(E/'review.json', out)
    print(str(E), flush=True)
    print(json.dumps(out, ensure_ascii=True), flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception:
        if E.is_dir():
            (E/('failure-'+datetime.now().strftime('%H%M%S')+'.txt')).write_text(traceback.format_exc(), encoding='utf-8')
        raise
