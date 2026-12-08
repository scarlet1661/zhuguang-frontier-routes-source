"""Admit and inspect the six private P1 fragments against the published travel paths."""
import os
from pathlib import Path
import sys

from cluster713_review import base, candidate_layout, game, kinds, out, private, verify_mount
from candidate_review import observe_stop_request
from Workflow.resource_budget import reserve

family = game.lab.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1'
pack = family / 'reshape-c00-cluster-p1'
manifest_sha = '9895a5cb2ae2c0b890a653ce6d39f1817b122f35ecc4f138d9f147263a161b55'


def admit():
    import numpy as np
    from notch680_paths import swept_box, unpack
    manifest = pack / 'SHA256SUMS.txt'
    assert game.digest(manifest) == manifest_sha
    entries = set()
    for line in manifest.read_text('utf-8-sig').splitlines():
        sha, name = line.split(maxsplit=1)
        path = (pack / name).resolve()
        assert path.is_relative_to(pack) and path not in entries and game.digest(path) == sha, name
        entries.add(path)
    assert entries | {manifest} == {p for p in pack.rglob('*') if p.is_file()}
    layout = candidate_layout(kinds)
    rows = {r['id']: r for r in layout['instances']}
    definitions = game.read(pack / 'data/mapping.json')['instances']
    assert set(definitions) == kinds.keys()
    surfaces, assets = {}, {}
    for key, entry in definitions.items():
        new = entry['proposedDisplay']
        fbx = pack / new['fbx']
        assert fbx in entries and game.digest(fbx) == new['sha256']
        tris = unpack(fbx)['tris']
        assert len(tris) == new['triangles']['reshaped']
        row = rows[key]
        basis = np.array([row[k+'AxisUe'] for k in 'xyz'])
        surfaces[key] = (tris[..., [1,0,2]] @ basis) * row['scale'] + row['locationUeCm']
        native = (tris * [1,-1,1]).reshape(-1,3)
        assets[key] = dict(asset=private+key, reference=row['asset'], fbx=str(fbx), sha256=new['sha256'],
                           triangles=len(tris), bounds=[native.min(0).tolist(),native.max(0).tolist()])
    paths = game.read(base/'rock-group/contact-constraints.json')
    hits = {}
    for name,case in paths['cases'].items():
        distances = {key:swept_box(tris,case['startSiteCm'],case['endSiteCm'],paths['hullHalfCm'])
                     for key,tris in surfaces.items()}
        contacts = sorted((v,key) for key,v in distances.items() if v is not None)
        first = contacts[0][0] if contacts else None
        expected = case['firstContactM']
        assert (first is None if expected is None else contacts[0][1]=='C00' and abs(first-expected)<.002), (name,contacts)
        hits[name] = distances
    game.write(out/'environment-candidate.json',layout)
    game.write(out/'admission.json',dict(manifest=manifest_sha, verifiedFiles=len(entries), assets=assets, sourceSweepsM=hits))
    print('Verified',len(entries),'files plus manifest;',hits)


def import_assets(target=out, uv=False):
    for phase in ('import','reopen'):
        game.guard.idle(game.host)
        with reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                           '-script='+str(Path(__file__).with_name('cluster713_asset.py').resolve()),*game.guard.FLAGS],
                          game.host, phase, target, dict(os.environ, WF_CLUSTER_PHASE=phase, WF_CLUSTER_UV='all' if uv=='all' else str(int(uv)), WAYFARER_COMMANDLET='1'))
    assert game.read(target/'import.json') == game.read(target/'reopen.json')
    meshes=game.read(target/'reopen.json')
    game.write(target/'asset.json',dict(asset=game.read(target/'admission.json')['assets']['C00']['asset'],meshes=meshes))


def capture(mode):
    build = game.read(out/'build/build.json')
    binary = out/'build'/build['binary']
    assert build['hostRestored'] and game.digest(binary)==build['sha256']
    folder=out/'shipping'/mode
    manual = mode=='manual'
    fixed=mode=='1080-matched'
    game.capture('C00Manual713' if manual else 'Cavern615',binary=binary,bundle_dir=out/'bundle',folder=folder,
                 height=720 if manual else int(mode.split('-')[0]),base_version=713,fixed_step=fixed)
    if not manual:
        verify_mount(game.read(out/'environment-candidate.json'),game.read(folder/'phase-108.json')['presentationMetrics'])


def compare(uv_pair=False, all_uv=False):
    """Keep both frames at original pixel size; compare cameras independently of image content."""
    import re
    import numpy as np
    from PIL import Image
    results = {}
    for height in (720,1080):
        p1 = out/'shipping'/('1080-matched' if height==1080 else '720')
        target = out/'uv3' if all_uv else out/'uv2' if uv_pair else out
        if all_uv:
            control=out/'uv2/shipping'/str(height)
        else:
            control = p1 if uv_pair else base/'normal/shipping'/str(height)
        trial = target/'shipping'/str(height) if uv_pair or all_uv else p1
        table = game.read(target/'environment-candidate.json')
        metrics = game.read(trial/'phase-108.json')['presentationMetrics']
        verify_mount(table,metrics)
        def far_sample(folder):
            samples = game.read(folder/'captures.json')['samples']
            return next(s for s in samples if s['file']=='approach-far.png')
        a,b = far_sample(control),far_sample(trial)
        for key in ('exposure','phase','fov','external','seated'):
            assert a[key]==b[key],key
        delta = {}
        for key,tolerance in [('rotation',.00001),('siteCameraCm',.003),('camera',.003),('siteRoot',.003)]:
            def values(s):
                return np.array([float(v) for v in re.findall(r'-?\d+(?:\.\d+)?',s[key])])
            delta[key] = float(np.max(np.abs(values(a)-values(b))))
            assert delta[key]<=tolerance,(height,key,delta[key])
        scale=height/720
        box=tuple(int(i*scale) for i in (240,0,480,200))
        crops=[]
        hashes=[]
        for folder in (control,trial):
            photo=folder/'approach-far.png'
            sha=game.digest(photo)
            assert sha==game.read(folder/'captures.json')['images'][photo.name]
            with Image.open(photo) as im:
                assert im.size==(height*16//9,height)
                crops.append(im.convert('RGB').crop(box))
            hashes.append(sha)
        w,h=crops[0].size
        sheet=Image.new('RGB',(w*2+4,h))
        sheet.paste(crops[0],(0,0))
        sheet.paste(crops[1],(w+4,0))
        sheet.save(target/f'far-pair-{height}.png')
        results[height]=dict(before=hashes[0],after=hashes[1],cameraDeltas=delta,
                             cropBox=box,exposure=a['exposure'],fov=a['fov'])
    game.write(target/'camera-comparison.json',results)


if __name__=='__main__':
    action=sys.argv[1]
    if action not in ('admit','compare','compare-uv','compare-uv3'):
        observe_stop_request()
    if action=='admit':
        admit()
    elif action=='asset':
        import_assets()
    elif action=='cook':
        game.bundle(out,Path((private+'C00')[6:]),'Cluster713ReshapeCook',assets_only=True,
                    extra_assets=[private+k for k in kinds if k!='C00'],environment_layout=out/'environment-candidate.json')
    elif action in ('720','1080','1080-matched','manual'):
        capture(action)
    elif action in ('compare','compare-uv','compare-uv3'):
        compare(uv_pair=action=='compare-uv',all_uv=action=='compare-uv3')
    else:
        raise SystemExit('admit | asset | cook | 720 | 1080 | manual')
