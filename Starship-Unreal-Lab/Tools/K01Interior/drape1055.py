"""Stage an editable, shader-only variant from existing 54A geometry, with independent writable cook outputs."""
import hashlib,json,os
from pathlib import Path

def read(path):
    return json.loads(path.read_bytes())

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def stage(source, revision):
    assert revision in ('55A','55B')
    target=source.with_name(source.name+revision)
    model=read(source/'changes.json')
    mesh=read(source/'cooked.json')['glb']
    assert source.name.endswith('53B54A') and read(source/'trial54.json')['underFrame']==model['underFrame']
    assert digest(source/'K01-helm.glb')==mesh
    assert digest(source/model['model'])==model['modelSHA256']
    target.mkdir(exist_ok=True)
    # All names below are immutable inputs. Materials, spec, cook logs and physics reports are written separately.
    for name in ('K01-helm.glb','runtime.json','source-map.json','materials-source.json','source-lights.json',
                 'screen-planes.json','selection.json','degenerate-source.json',model['model']):
        src=source/name
        dst=target/name
        if dst.exists():assert os.path.samefile(src,dst)
        else:os.link(src,dst)
    model['hemTorsion']=dict(source=source.name,geometry=mesh,shader='ue_zone.py',runtime='torsion1055.py',revision=revision)
    (target/'changes.json').write_text(json.dumps(model,indent=1,ensure_ascii=False),encoding='utf8')
    print('Reused 54A rest geometry',mesh)

if __name__=='__main__':
    import sys
    stage(Path(sys.argv[1]).resolve(),sys.argv[2])
