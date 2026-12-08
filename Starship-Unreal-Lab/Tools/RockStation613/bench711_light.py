"""Isolated A/B of the north-wall cut face, on the released berth material."""
import os
import sys
from pathlib import Path

# Load the release builder before the capture harness imports its own shipping module.
if __name__ == '__main__' and sys.argv[1] in ('build','ordinary'):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
    import release

from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

lab = game.lab
out = lab/'Automation/Evidence/Berth711/bench-light'
family = lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1'
author = family/'light-north-wall-bench-sidelight-p0'
source_key = 'WayfarerRuntime/Private/WayfarerOuterArt.cpp'
condition = 'WF_ISOLATED_BENCH711_LIGHT'


def prepare():
    out.mkdir(parents=True, exist_ok=True)
    handoff = game.read(family/'handoff-main711-bench-sidelight.json')['deliver']
    sums = author/'SHA256SUMS.txt'
    assert game.digest(sums) == handoff['sha256sums'] == 'af69037cb93cd031f0b33812a9dca2d1a17568aebe680df59cc4be49443bc66c'
    members = {sums.resolve()}
    for line in sums.read_text('utf-8-sig').splitlines():
        sha, name = line.split(maxsplit=1)
        path = (author/name).resolve()
        assert path.is_relative_to(author.resolve()) and path not in members and game.digest(path) == sha
        members.add(path)
    assert members == {p.resolve() for p in author.rglob('*') if p.is_file()}
    assert len(members) == handoff['files']
    lamp = game.read(author/'data/lamp.json')
    assert (lamp['castShadows'],lamp['useInverseSquaredFalloff'],lamp['sourceRadiusCm'],lamp['intensityUnits']) == (True,True,25,'Candelas')
    def vector(values):
        return '{' + ','.join(format(n,'.10g') for n in values) + '}'
    mount = vector(lamp['relativeLocationUeCm'])
    aim = vector([100*v for v in lamp['aimSiteM']])
    rgb = ','.join(f'{v:.4f}f' for v in lamp['lightColor'])
    parameters = ','.join(str(lamp[k]) for k in ('intensity','attenuationRadiusCm','innerConeAngleDeg','outerConeAngleDeg'))
    production_call = f'ServiceLamp({mount},{aim},{parameters},{{{rgb}}});'
    call = f'        if (FPlatformMisc::GetEnvironmentVariable(TEXT("{condition}")) == TEXT("1")) '+production_call
    source = lab/'Plugins/WayfarerRuntime/Source'/source_key
    raw = source.read_bytes()
    newline = b'\r\n' if b'\r\n' in raw else b'\n'
    raw = raw.replace(b'        '+production_call.encode()+newline,b'')
    marker = b'        ServiceLamp({3000,7300,3345}'
    assert raw.count(marker) == 1
    edited = out/source.name
    edited.write_bytes(raw.replace(marker,call.encode()+newline+marker))
    from hashlib import sha256
    game.write(out/'input.json',dict(manifest=game.digest(sums),files=len(members),source=sha256(raw).hexdigest(),
              candidate=game.digest(edited),release=711,call=call,baseline='same binary with isolated light off'))
    return edited


def build():
    from beacon_distance671 import build as build_binary
    source = prepare()
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),out/'build-authorization.json',0)
    with reserve('build'):
        build_binary(out,711,isolated_sources={source_key:source})


def capture(height, mode):
    assert mode in ('on','off')
    record = game.read(out/'build.json')
    program = out/record['binary']
    assert record['hostRestored'] and record['sourceHashes'][source_key] == game.read(out/'input.json')['candidate']
    assert game.digest(program) == record['sha256']
    os.environ[condition] = '1' if mode == 'on' else '0'
    game.capture('Cavern615',binary=program,base_version=711,base_content_only=True,
                 height=height,folder=out/mode/str(height))


def compare(height):
    import numpy as np
    from PIL import Image

    def luma(path):
        with Image.open(path) as im:
            return np.asarray(im.convert('RGB'),dtype=np.float32) @ np.array([.2126,.7152,.0722],dtype=np.float32)

    def sample(folder):
        info = game.read(folder/'captures.json')
        frame = 'berth-wide.png'
        assert game.digest(folder/frame) == info['images'][frame]
        return next(s for s in info['samples'] if s['file']==frame), luma(folder/frame)

    off, before = sample(out/'off'/str(height))
    on, after = sample(out/'on'/str(height))
    stock, desktop = sample(out.parent/'normal/shipping'/str(height))
    for key in ('siteCameraCm','siteRoot','rotation','fov','phase','exposure'):
        assert off[key] == on[key] == stock[key], key
    baseline = author/'views/before-720.png'
    predicted = luma(author/'views/after-cpu-simulation-720.png') - luma(baseline)
    # Select the predicted bright face without selecting pixels from the measured result.
    mask = Image.fromarray((predicted > 18).astype('uint8')).resize((after.shape[1],height),Image.Resampling.NEAREST)
    face = np.asarray(mask).astype(bool)
    scale = height/720
    delta = after-before
    def stats(a):
        return {k:round(float(v),2) for k,v in zip(('p10','median','p90'),np.percentile(a,[10,50,90]))}
    def patch(a,rect):
        x,y,r,b = (round(v*scale) for v in rect)
        return a[y:b,x:r]
    controls = {n:stats(patch(delta,r)) for n,r in {'deck':(320,400,460,435),'ship':(608,361,652,370),
                'redTank':(675,179,703,217),'upperRock':(780,56,848,83)}.items()}
    # Pair a face pixel with the pixel above it across the top of the predicted lit plane.
    offset=round(4*scale)
    edge=face[offset:] & ~face[:-offset]
    edge[:round(148*scale)]=False
    edge[round(171*scale):]=False
    edge[:,:round(746*scale)]=False
    edge[:,round(845*scale):]=False
    edges={name:stats((im[offset:]-im[:-offset])[edge]) for name,im in [('off',before),('on',after)]} if edge.any() else {}
    game.write(out/f'comparison-{height}.json',dict(height=height,matchedCameraAndExposure=True,
               facePixels=int(face.sum()),predictedMedianGain720=stats(predicted[predicted>18])['median'],
               actualBefore=stats(before[face]),actualAfter=stats(after[face]),actualGain=stats(delta[face]),
               offVsDesktop=stats((before-desktop)[face]),controls=controls,topEdgePairs=int(edge.sum()),topEdgeContrast=edges,
               offSHA=game.digest(out/'off'/str(height)/'berth-wide.png'),onSHA=game.digest(out/'on'/str(height)/'berth-wide.png')))


def inspect_spot():
    """Trace the small dark mark visible in front of the illuminated bench at 720p."""
    import numpy as np
    from PIL import Image
    from feeder710_occlusion import unpack, ue_basis, xyz, trace
    basis=game.read(lab/'Automation/Evidence/Bench706/north-wall710-review.json')['basis']
    with np.load(lab/'Automation/Evidence/Mouth620/bench/site.npz') as f:
        scene={k:f[k] for k in f}
    for k,v in basis.items():
        p=Path(v['file'])
        assert game.digest(p)==v['sha256']
        scene[k]=unpack(p)['tris'][...,[1,0,2]]*.01
    triangles=np.concatenate(list(scene.values())).astype(float)
    owners=np.repeat(list(scene),[len(t) for t in scene.values()])
    localface=np.concatenate([np.arange(len(t)) for t in scene.values()])
    normals=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-12)
    normals=np.repeat(normals[:,None],3,axis=1)
    camera=game.read(lab/'Automation/Evidence/Bench706/north-wall710-review.json')['camera']['720']
    eye=xyz(camera['siteCameraCm'])/100
    axes=ue_basis(xyz(camera['rotation']))@ue_basis(xyz(camera['siteRoot'].split('|')[1])).T
    focal=640/np.tan(np.deg2rad(camera['fov']/2))
    mount=np.array(game.read(author/'data/lamp.json')['mountSiteM'])
    frames=[np.asarray(Image.open(out/k/'720/berth-wide.png').convert('RGB')) for k in ('off','on')]
    rows=[]
    for x,y in [(826,163),(828,167),(823,162),(815,165),(834,165),(826,174)]:
        d=axes.T@np.array([1,(x+.5-640)/focal,(360-y-.5)/focal])
        a=trace(eye,d.copy(),triangles,normals)
        hit=np.array(a['point'])
        lightRay=hit-mount
        b=trace(mount,lightRay.copy(),triangles,normals)
        rows.append(dict(pixel=[x,y],offOnRGB=[f[y,x].tolist() for f in frames],
                cameraOwner=owners[a['face']],face=int(localface[a['face']]),siteM=hit.tolist(),
                firstFromLamp=owners[b['face']] if b else None,
                distanceBeforeFaceM=round(float(np.linalg.norm(lightRay)-b['distance']),3) if b else None))
    game.write(out/'spot-rays.json',dict(samples=rows,scope='Author CPU scene with engineering wall meshes; runtime effects and ship excluded.'))

def record_review():
    from Workflow.shared_markdown import insert_before
    studied=(out/'WayfarerOuterArt.cpp').read_bytes()
    live=(lab/'Plugins/WayfarerRuntime/Source'/source_key).read_bytes()
    guard=f'if (FPlatformMisc::GetEnvironmentVariable(TEXT("{condition}")) == TEXT("1")) '.encode()
    assert studied.count(guard)==1 and studied.replace(guard,b'').splitlines()==live.splitlines()
    checks={}
    for h in (720,1080):
        checks[h]=game.read(out/f'comparison-{h}.json')
        for mode in ('off','on'):
            folder=out/mode/str(h)
            r=game.read(folder/'client-safety.json')
            assert r['exitCode']==r['windows']==r['endpoints']==0
            assert game.read(folder/'captures.json')['clientSha256']==game.read(out/'build.json')['sha256']
            assert checks[h][mode+'SHA']==game.digest(folder/'berth-wide.png')
    game.write(out/'review.json',dict(acceptedForNormalCandidate=True,desktopInstalled=False,
               runtimeSourceSHA=game.digest(lab/'Plugins/WayfarerRuntime/Source'/source_key),
               decision='Lower cut face and top edge distinguishable at the berth at both native resolutions. Dark silhouette is existing approach buoy 025.',
               comparisons=checks))
    title='### 北壁采台侧光 · 两档实拍通过'
    insert_before(lab/'Docs/ArtRequests.md','### 北壁采台局部侧光 · 给 Claude（取代 004）',
        title+'\n\n同一隔离 Shipping 程序、同一泊位与曝光，720p / 1080p 的立面相对上方台面的边沿亮度差中位由 −1.86 / −1.15 变为 +31.19 / +30.40。红罐、上方岩壁与甲板取样的变化中位绝对值小于 1。亮面前的小黑影射线命中现装 belt_mine/025 进近浮标。4000 cd 侧光已接入工程普通光源分支。桌面仍为已发布的 MAIN711 地坪版，侧光待普通发布。作者无需返修。证据与两档原图在 Automation/Evidence/Berth711/bench-light/review.json 及同目录 off、on。',identity=title)

def build_ordinary():
    from beacon_distance671 import build as build_binary
    from Build516 import benchmark
    ref=game.read(out.parent/'normal/static.json')['sourceHashes']
    actual=benchmark.release.playable.candidate.hashes(lab)
    assert set(actual)==set(ref)
    ordinary=lab/'Automation/Evidence/BenchLight712/compiled'
    ordinary.mkdir(parents=True,exist_ok=True)
    assert not (ordinary/'build.json').exists()
    review=game.read(out/'review.json')
    assert review['acceptedForNormalCandidate'] and actual[source_key]==review['runtimeSourceSHA']
    archived=out/'release-baseline'
    sources={k:archived/k for k in ref if ref[k]!=actual[k] and k!=source_key}
    assert all(game.digest(p)==ref[k] for k,p in sources.items())
    assert ref[source_key]==game.read(out/'input.json')['source']
    expected={**ref,source_key:actual[source_key]}
    game.write(ordinary/'scope.json',dict(baselineSHA=game.digest(out.parent/'normal/static.json'),reviewSHA=game.digest(out/'review.json'),
                sourceHashes=expected,unchangedArchivedSources={k:game.digest(v) for k,v in sources.items()},changed=[source_key]))
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),ordinary/'authorization.json',0)
    with reserve('build'):
        build_binary(ordinary,711,isolated_sources=sources)
    result=game.read(ordinary/'build.json')
    assert result['hostRestored'] and result['sourceHashes']==expected and game.digest(ordinary/result['binary'])==result['sha256']

if __name__ == '__main__':
    observe_stop_request()
    if sys.argv[1] == 'build':
        build()
    elif sys.argv[1] == 'prepare':
        prepare()
    elif sys.argv[1] == 'compare':
        compare(int(sys.argv[2]))
    elif sys.argv[1] == 'spot':
        inspect_spot()
    elif sys.argv[1] == 'record':
        record_review()
    elif sys.argv[1] == 'ordinary':
        build_ordinary()
    else:
        capture(int(sys.argv[1]),sys.argv[2])
