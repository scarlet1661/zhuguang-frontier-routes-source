"""Run the isolated single-row display swap with the existing Snow Owl arrival observer."""
from pathlib import Path
import sys


lab = Path(__file__).resolve().parents[2]
out = lab / 'Automation/Evidence/YardBoom701'
build_dir = out / 'shipping-r3'


def build():
    sys.path.insert(0, str(lab / 'Tools'))
    from Build516 import benchmark
    from beacon_distance671 import build as shipping_build
    from Workflow.resource_budget import reserve
    benchmark.g.guard.require_no_authorization(benchmark.g.guard.processes(), out/'build-authorization.json', 0)
    with reserve('build'):
        shipping_build(build_dir, 698)


def capture(height):
    from candidate_review import game, observe_stop_request
    observe_stop_request()
    result = game.read(build_dir/'build.json')
    binary = build_dir/result['binary']
    assert result['ordinarySources'] and result['hostRestored'] and game.digest(binary)==result['sha256']
    live = game.read(lab/'Content/World428/Data/assembly.json')
    row, = (r for r in live['pieces'] if r['id']=='belt_mine/reuse02')
    assert row==game.read(out/'scope.json')['row']
    row['visualAsset'] = game.read(out/'asset.json')['asset']
    assert live==game.read(out/'bundle/assembly.json')
    seed = lab/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    game.capture('YardBoom701', folder=out/'threshold'/str(height), binary=binary, bundle_dir=out/'bundle',
                 height=height, seed=seed, base_version=698)
    compare(height)


def compare(height):
    import numpy as np
    from PIL import Image, ImageDraw
    import playable_study as game
    sys.path[:0]=[str(lab/'Tools/Foundation574'),str(lab/'Tools/Outer561')]
    from check_views import xyz, ue_basis
    from review import unpack
    folder=out/'threshold'/str(height)
    capture=game.read(folder/'captures.json')
    view,stock=capture['samples']
    for key in ('camera','siteCameraCm','siteRoot','rotation','fov','body','phase','exposure','seated','external'):
        assert view[key]==stock[key],key
    before,after=[np.asarray(Image.open(folder/n).convert('RGB'),dtype=np.int16) for n in ('mouth-stock.png','mouth.png')]
    ref=game.read(out/'scope.json')
    triangles=unpack(Path(game.read(out/'admission.json')['fbx']))['tris'][900:,:,[1,0,2]]
    triangles=triangles*.01+np.array(ref['row']['locationUeCm'])*.01
    def project(s):
        axes=ue_basis(xyz(s['rotation']))@ue_basis(xyz(s['siteRoot'].split('|')[1])).T
        local=(triangles-xyz(s['siteCameraCm'])/100)@axes.T
        focal=height*8/9/np.tan(np.deg2rad(s['fov']/2))
        return np.stack((height*8/9+focal*local[:,:,1]/local[:,:,0],height/2-focal*local[:,:,2]/local[:,:,0]),axis=-1)
    projected=project(view)
    delta=abs(after-before).max(2)
    members={}
    for i,name in enumerate(('lower','closing','diagonal1','diagonal2','diagonal3','diagonal4')):
        mask=Image.new('1',(before.shape[1],height));draw=ImageDraw.Draw(mask)
        for tri in projected[12*i:12*i+12]: draw.polygon([tuple(p) for p in tri],fill=1)
        v=delta[np.asarray(mask)]
        members[name]=dict(projectedPixels=len(v),medianMaxChannelDelta=float(np.median(v)),above6=int((v>6).sum()))
    old=ref['camera']
    offset=float(np.linalg.norm(projected-project(old),axis=2).max())
    assert view['seated'] and not view['external'] and view['exposure']==old['exposure'] and view['fov']==old['fov']
    game.write(folder/'comparison.json',dict(nativePair=capture['images'],sameCameraAndExposure=True,
        historicalPoseMaxVertexDriftPixels=offset,projectedMemberDifferences=members,
        note='Projected masks include antialiased edges and occluded pixels. Native full-frame inspection decides readability.'))
    print(height,offset,members)


if __name__=='__main__':
    if sys.argv[1]=='build':
        build()
    elif sys.argv[1] in ('720','1080'):
        capture(int(sys.argv[1]))
    elif sys.argv[1]=='compare':
        compare(int(sys.argv[2]))
    else:
        raise SystemExit('build | 720 | 1080')
