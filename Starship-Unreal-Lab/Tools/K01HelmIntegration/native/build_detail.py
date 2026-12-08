"""Append authored R7 collections to a verified native cockpit without recooking its source finishes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys

TOOLS=Path(__file__).resolve().parent
LAB=TOOLS.parents[2]
EVIDENCE=LAB/'Automation/Evidence/K01HelmIntegration'
BLENDER=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=1),encoding='utf8')


def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def clone(base,out):
    receipt=read(base/'cooked.json')
    if not receipt['modules'] or not receipt['shaderFormats']:raise ValueError('Unverified baseline')
    if out==base or base in out.parents or out in base.parents:raise ValueError('Use a sibling isolated directory')
    out.mkdir(exist_ok=True,parents=True)
    for name in ['host/Content','host/Saved/Cooked','textures']:
        shutil.copytree(base/name,out/name,dirs_exist_ok=True)
    for name in ('degenerate-source.json','footwell-light.json','glare-transfer.json',
                 'isolated-surfaces.json','material-plan.json','materials-source.json','native-import.json',
                 'native-surface-bindings.json','runtime.json','screen-planes.json','seat-fabric-materials.json',
                 'seat-fabric-source.json','source-lights.json','source-map.json','targeted-material-spots.json'):
        if (base/name).is_file():shutil.copy2(base/name,out/name)
    shutil.copy2(base/'K01-helm.glb',out/'K01-helm.glb')
    write(out/'detail-baseline.json',{'directory':str(base),'glb':receipt['glbSHA256'],'source':receipt['source']})


def unpack(path):
    raw=path.read_bytes()
    size=struct.unpack_from('<I',raw,12)[0]
    return json.loads(raw[20:20+size]),raw[28+size:]


def join_glb(base,detail,out):
    a,old_bin=unpack(base)
    b,new_bin=unpack(detail)
    materials={m['name']:i for i,m in enumerate(a['materials'])}
    indices={}
    for i,m in enumerate(b['materials']):
        k=m['name']
        if k not in materials:
            materials[k]=len(a['materials']);a['materials'].append(m)
        indices[i]=materials[k]
    mesh_offset=len(a['meshes']);node_offset=len(a['nodes']);view_offset=len(a['bufferViews']);accessor_offset=len(a['accessors'])
    for v in b['bufferViews']:v['byteOffset']+=len(old_bin)
    for ac in b['accessors']:ac['bufferView']+=view_offset
    for m in b['meshes']:
        for p in m['primitives']:
            p['attributes']={k:v+accessor_offset for k,v in p['attributes'].items()}
            p['indices']+=accessor_offset;p['material']=indices[p['material']]
    for n in b['nodes']:n['mesh']+=mesh_offset
    for key in ('meshes','nodes','bufferViews','accessors'):a[key].extend(b[key])
    a['scenes'][0]['nodes'].extend(i+node_offset for i in b['scenes'][0]['nodes'])
    a['buffers'][0]['byteLength']=len(old_bin)+len(new_bin)
    j=json.dumps(a,separators=(',',':')).encode()
    j+=b' '*((-len(j))%4)
    with out.open('wb') as f:
        f.write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(old_bin)+len(new_bin)))
        f.write(struct.pack('<I4s',len(j),b'JSON'));f.write(j)
        f.write(struct.pack('<I4s',len(old_bin)+len(new_bin),b'BIN\0'));f.write(old_bin);f.write(new_bin)


def prepare_geometry(base,out,detail,blend,prefix):
    detail.mkdir(exist_ok=True);logs=out/'logs';logs.mkdir(exist_ok=True)
    with (logs/'detail-export.log').open('w',encoding='utf8') as log:
        subprocess.run([BLENDER,'-b',blend,'-t','4','--python-exit-code','1','-P',TOOLS/'export_cabin.py','--',detail],
                       env={**os.environ,'K01_DETAIL_EXPORT':'1','K01_DETAIL_COLLECTION_PREFIX':prefix},stdout=log,stderr=subprocess.STDOUT,
                       creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    rt=read(base/'runtime.json');dr=read(detail/'runtime.json')
    reserved={r['asset'] for r in rt['modules']}
    if any(r['asset'] in reserved for r in dr['modules']):raise ValueError('New asset collides with a baseline module')
    if not dr['modules'] or any(not r['name'].startswith(prefix) for r in dr['modules']):
        raise ValueError('Wrong incremental model collection')
    write(detail/'baseline-modules.json',sorted(reserved))
    base_source=read(base/'source-map.json');ds=read(detail/'source-map.json')
    overlap={o['object'] for o in base_source['objects']}&{o['object'] for o in ds['objects']}
    if overlap:raise ValueError(f'Original editable objects in the new assemblies: {sorted(overlap)}')
    rt['modules'].extend(dr['modules'])
    if dr.get('retiredLegacyLights'):
        rt['retiredLegacyLights']=sorted(set(rt.get('retiredLegacyLights',[]))|set(dr['retiredLegacyLights']))
    write(out/'runtime.json',rt)
    base_source['objects'].extend(ds['objects']);base_source['triangles']+=ds['triangles']
    base_source.update(sourceFile=ds['sourceFile'],sha256=ds['sha256'])
    write(out/'source-map.json',base_source)
    join_glb(base/'K01-helm.glb',detail/'K01-helm.glb',out/'K01-helm.glb')
    from gltf_metrics import measure
    measure(detail)
    write(out/'degenerate-source.json',{**read(base/'degenerate-source.json'),**read(detail/'degenerate-source.json')})


def prepare_finishes(base,out,detail,blend):
    originals=read(base/'materials-source.json');used=read(detail/'materials-source.json')
    fresh={k:v for k,v in used.items() if k not in originals}
    if fresh:
        bake=detail/'new-finishes';bake.mkdir(exist_ok=True)
        write(bake/'materials-source.json',fresh)
        with (out/'logs/detail-finishes.log').open('w',encoding='utf8') as log:
            subprocess.run([BLENDER,'-b',blend,'-t','4','--python-exit-code','1','-P',TOOLS/'bake_coatings.py','--',bake],
                           stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
        subprocess.run([sys.executable,TOOLS/'pack_finishes.py',bake],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        from split_swatches import split
        split(bake)
        (detail/'textures').mkdir(exist_ok=True)
        for path in (bake/'textures').iterdir():
            if path.name in ('T_K01NativeCoating.png','T_K01NativeORM.png','T_K01NativeNormal.png'):continue
            for dst in (detail/'textures'/path.name,out/'textures'/path.name):
                if dst.exists() and digest(path)!=digest(dst):raise ValueError(f'Name conflict: {dst.name}')
                if not dst.exists():shutil.copy2(path,dst)
        for name in ('material-plan.json','isolated-surfaces.json'):shutil.copy2(bake/name,detail/name)
    else:
        write(detail/'material-plan.json',{});write(detail/'isolated-surfaces.json',{})
    write(out/'materials-source.json',{**originals,**fresh})
    for name in ('material-plan.json','isolated-surfaces.json'):
        a=read(base/name);b=read(detail/name)
        if a.keys() & b.keys():raise ValueError('Detail finish collision')
        write(out/name,{**a,**b})


def import_delta(base,out,detail):
    os.environ['K01_NATIVE_OUT']=str(out)
    import build_native as host
    host.env['K01_DETAIL_IMPORT']=str(detail)
    before=(detail/'native-import.json').stat().st_mtime_ns if (detail/'native-import.json').exists() else 0
    host.run('detail-import',[host.engine,host.project,'-run=pythonscript',f'-script={TOOLS/"ue_import.py"}','-NoShaderCompile',*host.flags])
    report=detail/'native-import.json'
    if not report.exists() or report.stat().st_mtime_ns<=before:raise RuntimeError('Missing verified incremental import receipt')
    delta=read(report)
    if not delta['passed']:raise RuntimeError(delta['errors'])
    merged=read(base/'native-import.json');merged['meshes'].extend(delta['meshes'])
    merged['materials']+=len(read(detail/'material-plan.json'));merged['sources']=merged['materials']
    write(out/'native-import.json',merged)
    write(out/'native-surface-bindings.json',{**read(base/'native-surface-bindings.json'),**read(detail/'native-surface-bindings.json')})


def verify(base,out,detail,updated_materials=()):
    stable={}
    edited={}
    for name in ('host/Content/K01HelmNative','host/Saved/Cooked/Windows/K01Native/Content/K01HelmNative'):
        left=base/name;right=out/name
        paths=[p.relative_to(left) for p in left.rglob('*') if p.is_file()]
        differences=[str(p) for p in paths if not (right/p).is_file() or digest(left/p)!=digest(right/p)]
        permitted={p for p in differences if Path(p).parent.as_posix()=='Materials' and Path(p).stem in updated_materials
                   and Path(p).suffix.lower() in ('.uasset','.uexp','.ubulk')}
        if set(differences)!=permitted or {Path(p).stem for p in permitted}!=set(updated_materials):
            raise ValueError(f'Original cockpit payload differs from the approved native materials in {name}: {differences[:25]}')
        edited[name]=sorted(permitted)
        stable[name]=len(paths)-len(permitted)
    src=read(detail/'source-map.json');report=read(detail/'native-import.json')
    evidence={'verifiedBaseSHA':read(base/'cooked.json')['glbSHA256'],'unchangedFiles':stable,
              'newSourceObjects':len(src['objects']),'newNativeModules':len(report['meshes']),
              'newSourceTriangles':src['triangles'],'newNativeTriangles':sum(m['triangles'] for m in report['meshes']),
              'originalFinishesReusedInNewParts':len(read(detail/'materials-source.json'))-len(read(detail/'material-plan.json')),
              'newFinishes':len(read(detail/'material-plan.json')),'modules':report['meshes']}
    if updated_materials:evidence['updatedMaterials']=edited
    write(out/'detail-verified.json',evidence);print(json.dumps({k:v for k,v in evidence.items() if k!='modules'},indent=2))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--baseline',type=Path,default=EVIDENCE/'native-r6')
    p.add_argument('--out',type=Path,default=EVIDENCE/'native-r7-detail')
    p.add_argument('--blend',type=Path,default=EVIDENCE/'fit/K01-flightdeck-craft-r7.blend')
    p.add_argument('--collection-prefix',default='R7 |')
    p.add_argument('--prepare-only',action='store_true')
    p.add_argument('--r10-finishes',action='store_true',help='Apply the seven reviewed R10 finish corrections before cooking')
    a=p.parse_args();base=a.baseline.resolve(strict=True);out=a.out.resolve()
    if a.prepare_only or not (out/'detail-baseline.json').exists():clone(base,out)
    if a.prepare_only:return
    if read(out/'detail-baseline.json')['glb']!=read(base/'cooked.json')['glbSHA256']:raise ValueError('Working folder has a different baseline')
    blend=a.blend.resolve(strict=True);detail=out/'detail'
    sys.path.insert(0,str(LAB/'Tools/Workflow'))
    from resource_budget import acceptance_session
    with acceptance_session():
        prepare_geometry(base,out,detail,blend,a.collection_prefix)
        prepare_finishes(base,out,detail,blend)
        import_delta(base,out,detail)
    allowed=()
    if a.r10_finishes:
        if out.name!='native-r10' or base.name!='native-r9':raise ValueError('R10 expects its own independent R9 copy')
        subprocess.run([sys.executable,TOOLS/'finish_cabin_r10.py',out],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        allowed=tuple(v['instance'] for v in read(out/'whole-cabin-surfaces.json').values())
    subprocess.run([sys.executable,TOOLS/'build_native.py','--reuse-import','--iterate'],check=True,
                   env={**os.environ,'K01_NATIVE_OUT':str(out)},creationflags=subprocess.CREATE_NO_WINDOW)
    verify(base,out,detail,allowed)


if __name__=='__main__':main()
