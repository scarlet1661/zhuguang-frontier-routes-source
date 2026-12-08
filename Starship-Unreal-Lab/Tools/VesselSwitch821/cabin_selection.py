"""Pin the photographed K-01 door and inspection-cover packages for release."""
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from Workflow.builds import digest,load,write

EV = LAB/'Automation/Evidence'
O = EV/'K01Backlog821/selection.json'
LAYERS = ('ServiceShoulder732', 'CockpitSill734r1', 'CockpitShoulder735r1',
          'CockpitTrack736r1', 'K01CargoDeckStudy/sample')


def indexed(path):
    return dict(path=path.relative_to(LAB).as_posix(),sha256=digest(path))


def generate():
    groups,owners,files,reviews = {},{},{},{}
    prefix = 'WayfarerCandidate/Content/Paks/'
    for label in LAYERS:
        root = EV/label/'bundle'
        manifest = load(root/'files.json')
        pak, = (n for n in manifest if n.endswith('.pak'))
        stem = Path(pak).stem
        assert set(manifest)=={stem+s for s in ('.pak','.utoc','.ucas')}
        members = [line.split('" "../../../HostProject/Content/')[1][:-1] for line in
                   (root/'io.txt').read_text('utf8').splitlines() if line.endswith('.uasset"')]
        assert all(name.startswith('Wayfarer/Meshes/batch_') for name in members)
        owners.update(dict.fromkeys(members,stem))
        groups[stem] = dict(manifest=indexed(root/'files.json'),assets=members)
        for name,h in manifest.items():
            assert digest(root/name)==h and prefix+name not in files
            files[prefix+name]=indexed(root/name)

    service = EV/LAYERS[0]
    r = load(service/'review.json')
    assert r['ordinaryShippingRenderer'] and r['apertureCm']==[178,250]
    for name,pair in r['captures'].items():
        assert all(digest(service/s/(name+'.png'))==pair[s] for s in ('before','after'))
    reviews['service'] = indexed(service/'review.json')

    cockpit = EV/LAYERS[3]
    r = load(cockpit/'review.json')
    assert r['ordinaryShipping'] and not r['exposureAdjusted'] and r['leafCenterSeparationCm']==[90,280]
    assert load(cockpit/'layered/files.json') == {**load(LAB/r['baseOverlay']),**r['overlay']}
    for resolution,pair in r['images'].items():
        assert [digest(LAB/pair[key]) for key in ('old','new')]==pair['sha256']
    reviews['cockpit'] = indexed(cockpit/'review.json')

    deck = EV/LAYERS[4]
    for side in ('before','after'):
        folder=deck/'shipping'/side/'720'
        receipt=load(folder/'captures.json')
        assert receipt['shipping'] and receipt['cameraOnlyObserver'] and receipt['safety']['exitCode']==0
        assert all(digest(folder/name)==sha for name,sha in receipt['images'].items())
        if side=='after':
            assert receipt['bundle']==load(deck/'bundle/files.json')
        reviews['deck_'+side] = indexed(folder/'captures.json')
    assert len(files)==15 and len(owners)==29
    assert not owners.keys() & load(EV/'K01GalleyDining820/selection.json')['effectiveAssets'].keys()
    assert not files.keys() & load(EV/'K01GalleyDining820/normal/static.json')['hashes'].keys()
    assert owners['Wayfarer/Meshes/batch_005_part_01041.uasset'].startswith('zzzCockpitShoulder735r1_')
    assert owners['Wayfarer/Meshes/batch_003_part_00739.uasset'].startswith('zzzzCockpitTrack736r1_')
    return dict(files=files,layers=groups,effectiveAssets=owners,shipping=reviews,
        excluded=['K01CargoDeckStudy/ribs-r2','candidate-p03-bay-base-p0'])


if __name__=='__main__':
    result=generate()
    write(O,result)
    print(digest(O),len(result['files']))
