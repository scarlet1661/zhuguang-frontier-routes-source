"""Test the two UV-only replacements using the P1 material, layout and geometry controls."""
import sys
from pathlib import Path
if __name__=='__main__' and sys.argv[1:2]==['compile']:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
    import release
from cluster713_native import base, out, family, pack, game, kinds, import_assets, observe_stop_request
from cluster713_review import candidate_layout, compile_review, mesh_path, verify_mount

all_uv=__name__=='__main__' and sys.argv[2:]==['p3']
variant='all' if all_uv else True
dest=out/('uv3' if all_uv else 'uv2')
fix=family/('uv0fix-c00-cluster-p3' if all_uv else 'uv0fix-c00-cluster-p2')


def admit():
    import numpy as np
    from notch680_paths import unpack
    dest.mkdir(exist_ok=True)
    manifest=fix/'SHA256SUMS.txt'
    sha='5ab01d676e0b7a072bb6001f361fe2fc19f5a5c8f414d991764ca08e9d961295'
    handoff=family/'handoff-main713-c00-cluster-uv0fix.json'
    if all_uv:
        sha='bf281a966ec197143ab9447ce89cde0b0f3f573e5e9a2eda27a53c9a5cfe7815'
        handoff=family/'handoff-main713-c00-cluster-uv0fix-p3.json'
    assert game.digest(manifest)==sha==game.read(handoff)['deliver']['sha256sums']
    entries=set()
    for line in manifest.read_text('utf-8-sig').splitlines():
        digest, name=line.split(maxsplit=1)
        p=(fix/name).resolve()
        assert p.is_relative_to(fix) and p not in entries and game.digest(p)==digest,name
        entries.add(p)
    assert entries|{manifest}=={p for p in fix.rglob('*') if p.is_file()}
    corrected=game.read(fix/'data/binding.json')['instances']
    assert set(corrected)==({'C01','C08','C09','C10'} if all_uv else {'C00','C02'})
    records=game.read((out/'uv2' if all_uv else out)/'admission.json')['assets']
    for key,r in corrected.items():
        new=fix/r['fbx']
        prev=pack/r['replaces']['fbx']
        assert new in entries and game.digest(new)==r['sha256']
        assert game.digest(prev)==r['replaces']['sha256']==records[key]['sha256']
        a,b=unpack(prev),unpack(new)
        assert np.array_equal(a['tris'],b['tris']) and np.array_equal(a['normals'],b['normals'])
        records[key].update(fbx=str(new),sha256=r['sha256'],asset=mesh_path(key,variant))
    game.write(dest/'admission.json',dict(manifest=sha,verifiedFiles=len(entries),sameOrderedSourceTriangles=True,assets=records))
    game.write(dest/'environment-candidate.json',candidate_layout(kinds,uv=variant))


def capture(height):
    build=game.read(dest/'build/build.json')
    binary=dest/'build'/build['binary']
    assert build['hostRestored'] and game.digest(binary)==build['sha256']
    folder=dest/'shipping'/str(height)
    game.capture('Cavern615',binary=binary,bundle_dir=dest/'bundle',folder=folder,height=height,base_version=713,fixed_step=True)
    verify_mount(game.read(dest/'environment-candidate.json'),game.read(folder/'phase-108.json')['presentationMetrics'])


if __name__=='__main__':
    action=sys.argv[1]
    if action=='admit':
        admit()
    else:
        observe_stop_request()
        if action=='compile':
            compile_review(dest,variant)
        elif action=='asset':
            import_assets(dest,variant)
        elif action=='cook':
            game.bundle(dest,Path(mesh_path('C00',variant)[6:]),'Cluster713UV3Cook' if all_uv else 'Cluster713UVCook',assets_only=True,
                        extra_assets=[mesh_path(k,variant) for k in kinds if k!='C00'],environment_layout=dest/'environment-candidate.json')
        elif action in ('720','1080'):
            capture(int(action))
        else:
            raise SystemExit('admit | compile | asset | cook | 720 | 1080')
