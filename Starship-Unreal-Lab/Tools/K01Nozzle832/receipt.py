"""Attach the two camera pairs, final native mesh and isolated launcher to one receipt."""
from pathlib import Path
import json

from review import CASE, HERE, OUT, read, sha


def main():
    playable=read(CASE/'playable.json')
    launch=Path(playable['launcher'])
    assert launch.is_file() and sha(launch)==playable['launcherSha256']
    assert not playable['installedOnDesktop'] and Path(playable['isolatedSave']).is_relative_to(launch.parent)
    assets=CASE/'assets'/launch.parent.name.rsplit('-',1)[1]
    inputs=read(assets/'recipe.json')['rows']
    native=read(assets/'reopen.json')
    assert read(assets/'import.json')==native
    model=read(HERE/'model/manifest.json')['parts']
    names=set(model)
    assert names=={'part_02475','part_02476','part_02484'}==set(inputs)==set(native)
    mesh_hashes={k:sha(HERE/'model'/part['fbx']) for k,part in model.items()}
    assert mesh_hashes=={k:r['sha256'] for k,r in inputs.items()}==read(OUT/'clay-source.json')['modelHashes']
    container=sha(assets/'mounted/files.json')
    assert container==playable['bundleSha256']
    comparison=read(OUT/'camera-comparison.json')
    assert len(comparison['views'])==4
    for h in (720,1080):
        after=CASE/'shipping/after'/str(h)
        assert read(after/'inputs.json')['mountedSHA256']==container
        phase=read(after/'phase-110.json')
        assert phase['actualPackagedClient'] and not any(phase[k] for k in ('osInput','nativeWindow','personalSaveAccessed'))
        captures=read(after/'captures.json')
        assert captures['clientSha256']==playable['binarySha256']
        for shot in captures['samples']:
            lookup=comparison['views'][f"{h}/{shot['file']}"]
            assert lookup['after']['sha256']==captures['images'][shot['file']]
            for key in names:
                actual=shot['meshParts'][key]
                assert actual['triangles']==native[key]['triangles'] and actual['collision']==0
            assert '/K01Windshield831/' in shot['meshParts']['forward']['mesh']
    result=dict(reference=comparison['reference'],referenceSHA256=comparison['referenceSHA256'],
                meshHashes=mesh_hashes, nativeMeshes=str(assets/'reopen.json'),
                comparisons=comparison['views'], geometry=str(HERE/'model/visibility.json'),
                isolatedSave=True, desktopInstalled=False, launcher=str(launch))
    (OUT/'acceptance.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf8')
    print('4 camera pairs across two resolutions, three imported meshes, matched isolated executable.')


if __name__=='__main__':
    main()
