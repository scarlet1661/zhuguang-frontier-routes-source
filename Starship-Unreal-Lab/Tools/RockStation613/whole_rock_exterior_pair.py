"""Use the selected shoulder and wide rear views on the same mounted whole-rock mesh."""
import argparse
import hashlib
import re

from motherrock_overview import build, game, key, observe_stop_request, observer, out, reserve
from mouth624_review import same_view

root = out.parent
normal = game.lab/'Automation/Evidence/CoolingService721/normal'
seed = game.lab/'Automation/Evidence/BerthContact641/terminal/shipping/720/crew-seed.json'
stock = '/Game/Inspection660/SM_MineRock_Foreground.SM_MineRock_Foreground'
names = ('approach-shoulder','rear-underside')


def program():
    source = observer(False, both_wide=root/'exterior-pair/source')
    pins = game.read(normal/'acceptance-plan.json')['options']['baseline_sources']
    overrides = {k:game.lab/v for k,v in pins.items()}
    outer = 'WayfarerRuntime/Private/WayfarerOuterArt.cpp'
    overrides[outer] = game.lab/'Plugins/WayfarerRuntime/Source'/outer
    overrides[key] = source
    expected = game.read(normal/'static.json')['sourceHashes'].copy()
    for name,path in overrides.items():
        expected[name] = game.digest(path)
    signature = hashlib.sha256(repr(sorted(expected.items())).encode()).hexdigest()
    folder = root/'exterior-pair/build'/signature[:16]
    if not (folder/'build.json').exists():
        with reserve('build'):
            build(folder,721,isolated_sources=overrides)
    receipt = game.read(folder/'build.json')
    binary = folder/receipt['binary']
    assert receipt['sourceHashes']==expected and receipt['hostRestored'] and receipt['sha256']==game.digest(binary)
    return binary


def capture(binary,height,sha):
    cameras=game.read(root/'whole-rock-review-cameras.json')['stockViews']
    index=cameras[str(height) if sha else '720']
    bundle=None
    count=None
    expected=stock
    label='stock'
    if sha:
        assert re.fullmatch('[a-f0-9]{64}',sha)
        folder=root/'private-import'/sha
        mesh=game.read(folder/'reopen.json')
        assert mesh==game.read(folder/'import.json') and mesh['sourceSHA']==sha and mesh['complexAsSimple']
        count=sum(section['triangles'] for section in mesh['sections'])
        expected=mesh['asset']+'.SM_MotherRock'
        bundle=folder/'voyage/bundle'
        row,=[r for r in game.read(bundle/'assembly.json')['pieces'] if r['id']=='belt_mine/foundation574/rock00']
        assert row['asset']==mesh['asset'] and not row.get('visualAsset')
        label=sha
    target=root/'exterior-pair'/game.digest(binary)[:16]/label/str(height)
    if not (target/'captures.json').exists():
        observe_stop_request()
        game.capture('Cavern615',binary=binary,folder=target,height=height,base_content_only=bundle is None,
                     bundle_dir=bundle,seed=seed,base_version=721,expected_rock_triangles=count)
    phase=game.read(target/'phase-108.json')
    m=phase['presentationMetrics']
    assert phase['passed'] and phase['actualPackagedClient'] and m['arrived'] and m['reason']=='whole rock exterior reference'
    assert m['wallAtBerth'] and m['bridgeAtBerth'] and m['berthRockPath']==expected
    assert m['rimAtBerth']==(sha is None) and m['berthRockTriangles']==(14336 if sha is None else count)
    trace=game.read(target/'captures.json')
    assert trace['clientSha256']==game.digest(binary)
    for name,sample in zip(names,m['samples'],strict=True):
        assert sample['file']==name+'.png'
        source=game.read(root/index[name]['source'])
        original,=[r for r in source['frames'] if r['sample']['file']==sample['file']]
        assert game.digest(game.lab/original['path'])==original['sha256']==index[name]['sha256']
        same_view(original['sample'],sample)
        assert game.digest(target/sample['file'])==trace['images'][sample['file']]
        if sha:
            baseline=game.lab/index[name]['file']
            assert game.digest(baseline)==index[name]['sha256']
            for png in (baseline,target/sample['file']):
                with png.open('rb') as stream:
                    header=stream.read(24)
                assert header[:8]==b'\x89PNG\r\n\x1a\n'
                assert int.from_bytes(header[20:24],'big')==height
    return target


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('build','stock','candidate'))
    p.add_argument('--height',type=int,choices=(720,1080),default=1080)
    p.add_argument('--sha')
    a=p.parse_args()
    if (a.action=='candidate')!=bool(a.sha): p.error('--sha is required only for the candidate')
    observe_stop_request()
    binary=program()
    print(binary if a.action=='build' else capture(binary,a.height,a.sha))
