"""Prepare the existing isolated Shipping audit hook; never launch or publish a client.

--plan works before the art is delivered. --prepare requires its reviewed full
manifest SHA and imported private assets. The resulting INL replaces Terminal372
only in a test build; it must never be copied into the production plugin.
"""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import material_adapter as adapter

LAB = adapter.LAB
OUT = LAB / 'Automation/Evidence/Exterior409'
HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sub(a, b):
    return [x-y for x, y in zip(a, b)]


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def unit(v):
    length = math.sqrt(dot(v, v))
    if length <= 1e-9:
        raise ValueError('Zero view vector')
    return [x/length for x in v]


def project(point, eye, target, fov):
    forward = unit(sub(target, eye))
    right = unit([-forward[1], forward[0], 0])
    up = [-forward[2]*right[1], forward[2]*right[0],
          forward[0]*right[1]-forward[1]*right[0]]
    delta = sub(point, eye)
    depth = dot(delta, forward)
    if depth <= 0:
        return [float('inf'), float('inf')]
    extent = depth*math.tan(math.radians(fov/2))
    return [dot(delta, right)/extent, dot(delta, up)/extent*16/9]


def camera(eye, target, fov, corners):
    # Conservative source AABB framing, not a claim of current-game visibility.
    arm = sub(eye, target)
    for _ in range(80):
        projected = [project(p, eye, target, fov) for p in corners]
        edge = max(abs(n) for p in projected for n in p)
        if edge <= .88:
            return dict(eyeUeCm=eye, targetUeCm=target, horizontalFov=fov,
                        maxNdcEdge=edge, framing='source-AABB-only; native occlusion pending')
        arm = [x*1.04 for x in arm]
        eye = [x+y for x, y in zip(target, arm)]
    raise ValueError('Cannot frame source bounds')


def plan():
    source = LAB/'SourceData/import-manifest.json'
    parts = [p for p in read(source)['parts'] if p['kind'] == 'visual']
    lo = [min(p['boundsMin'][i] for p in parts) for i in range(3)]
    hi = [max(p['boundsMax'][i] for p in parts) for i in range(3)]
    corners = list(itertools.product(*zip(lo, hi)))
    target = [(a+b)/2 for a, b in zip(lo, hi)]
    # Haven's existing hangar side wall occupies Y=-2520..-2400 cm
    # (RuntimeWorld wpart_00281). A narrow lens pushed the original camera
    # outside that wall. Keep both eyes inside; never hide or move the hangar.
    views = {'oblique': camera([1100, -2200, 850], target, 76, corners),
             'rear': camera([-3000, -2100, 1000], target, 64, corners)}
    assert all(-2300 < v['eyeUeCm'][1] < 2300 for v in views.values())
    return dict(task='MAIN409', testOnly=True, baselineVersion=405,
                sourceManifestSha256=sha(source), boundsUeCm=[lo, hi], views=views,
                frames=[dict(name='oblique-before', view='oblique', candidate=False),
                        dict(name='oblique-after', view='oblique', candidate=True),
                        dict(name='rear-after', view='rear', candidate=True)],
                resolutions=[[1280, 720], [1920, 1080]],
                captureBudgetPerResolution=3, engineCompiled=False, gpuVerified=False,
                comparison='same synthetic checkpoint, no Simulate, fixed exposure and camera',
                pending=['frozen author identity', 'native import/reopen',
                         'current isolated Shipping build', 'game/GPU gate and native capture'])


def cpp_vector(v):
    if len(v) != 3 or not all(math.isfinite(x) for x in v):
        raise ValueError('Invalid camera vector')
    return 'FVector('+','.join(f'{x:.9f}' for x in v)+')'


def render(p, spec):
    # validate_spec runs before this. Names come from the existing source index.
    index = read(LAB/'Automation/Evidence/Exterior406/source-index.json')
    approved = {x['id']: x for x in index['parts']}
    rows = []
    for pid in sorted(spec['parts']):
        original = approved[pid]['nativeObjectPath']
        name = original.rsplit('.', 1)[1]
        candidate = f'/Game/Exterior408/Meshes/{name}.{name}'
        rows.append(f'{{TEXT("{original}"),TEXT("{candidate}")}}')
    frames = []
    for f in p['frames']:
        v = p['views'][f['view']]
        frames.append('{TEXT("%s"),%s,%s,%.9ff,%s}' % (
            f['name'], cpp_vector(v['eyeUeCm']), cpp_vector(v['targetUeCm']),
            v['horizontalFov'], 'true' if f['candidate'] else 'false'))
    raw = (HERE/'compare.inl.template').read_text('utf-8')
    return raw.replace('@@PARTS@@', ',\n'.join(rows)).replace('@@FRAMES@@', ',\n'.join(frames))


def prepare(digest, receipt_path, with_joints=False):
    spec = read(adapter.source_file('data/candidate.json'))
    adapter.validate_spec(spec, digest)
    p = plan()
    receipt = read(receipt_path)
    if receipt.get('candidateManifestSha256') != digest or receipt.get('reopened') is not True:
        raise ValueError('Same-package native import/reopen receipt required')
    assets = {}
    expected = ['Content/Exterior408/Materials/M_K01_Surface.uasset']
    expected += [f'Content/Exterior408/Textures/T_{adapter.CHANNELS[k][0]}.uasset' for k in spec['textures']]
    for pid in spec['parts']:
        expected.append(f'Content/Exterior408/Meshes/batch_013_{pid}.uasset')
    expected += [f'Content/Exterior408/Materials/MI_{role}.uasset' for role in spec['materials']]
    for relative in expected:
        f = adapter.HOST/relative
        if not f.resolve().is_relative_to(adapter.HOST.resolve()) or not f.is_file():
            raise ValueError('Native isolated asset is missing: '+str(f))
        digest_now = sha(f)
        if receipt.get('files', {}).get(relative) != digest_now:
            raise ValueError('Native asset differs from reopened receipt: '+relative)
        assets[relative] = digest_now
    import bundle
    if with_joints:
        import joints
        extra,_,_=joints.preflight(joints.SHA)
        combined=bundle.identity(digest,True)
        assets=combined['files']
        spec=dict(spec,parts={**spec['parts'],**extra['parts']})
        p.update(jointManifestSha256=joints.SHA,jointReceiptSha256=combined['jointReceiptSha256'])
    # Both frozen identities define the combined preparation; old eight-part evidence stays intact.
    folder = bundle.comparison_folder(digest,with_joints)
    folder.mkdir(parents=True, exist_ok=True)
    data = render(p, spec).encode('utf-8')
    dest = folder/'WayfarerTerminal372Audit.inl'
    if dest.exists() and dest.read_bytes() != data:
        raise ValueError('Prior preparation differs; retain it and review the change')
    dest.write_bytes(data)
    p.update(candidateManifestSha256=digest, nativeReceiptSha256=sha(receipt_path), nativeFiles=assets,
             fixtureSha256=sha(dest), authorInstalled=False,
             requiredIncludes=['UObject/StrongObjectPtr.h', 'HAL/IConsoleManager.h', 'Camera/PlayerCameraManager.h'],
             runner='Reuse Review381 guarded Shipping host/phase 108; use current MAIN405 program assets, not the old MAIN372 base.')
    (folder/'comparison.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), 'utf-8')
    return p


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_mutually_exclusive_group(required=True)
    modes.add_argument('--plan', action='store_true')
    modes.add_argument('--prepare', metavar='FULL_REVIEWED_MANIFEST_SHA')
    cli.add_argument('--native-receipt', type=Path)
    cli.add_argument('--with-joints', action='store_true')
    args = cli.parse_args()
    if args.prepare and not args.native_receipt:
        cli.error('--prepare needs --native-receipt')
    result = plan() if args.plan else prepare(args.prepare, args.native_receipt,args.with_joints)
    if args.plan:
        (OUT/'comparison-plan.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
