"""Reimport only approved, in-place mesh edits into an independent native cockpit host."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

import numpy as np

import build_detail as detail
from gltf_metrics import measure


class Geometry:
    def __init__(self,folder):
        self.doc,self.binary=detail.unpack(folder/'K01-helm.glb')
        self.materials={row['code']:key for key,row in detail.read(folder/'materials-source.json').items()}
        self.modules={row['asset'].split('.')[-1]:row['name'] for row in detail.read(folder/'runtime.json')['modules']}
        self.primitives={}
        for mesh in self.doc['meshes']:
            for primitive in mesh['primitives']:
                material=self.materials[self.doc['materials'][primitive['material']]['name']]
                self.primitives[self.modules[mesh['name']],material]=primitive

    def array(self,index):
        accessor=self.doc['accessors'][index]
        view=self.doc['bufferViews'][accessor['bufferView']]
        width={'VEC4':4,'VEC3':3,'VEC2':2,'SCALAR':1}[accessor['type']]
        dtype={5126:'<f4',5125:'<u4'}[accessor['componentType']]
        if 'byteStride' in view or 'sparse' in accessor: raise ValueError('Unexpected interleaved or sparse source geometry')
        return np.frombuffer(self.binary,dtype,count=width*accessor['count'],
            offset=view.get('byteOffset',0)+accessor.get('byteOffset',0)).reshape(-1,width)

    def fingerprint(self,obj):
        signature=hashlib.sha256()
        for name,start,count in sorted(obj['primitiveRanges']):
            signature.update(name.encode())
            primitive=self.primitives[obj['module'],name]
            index=self.array(primitive['indices']).ravel()[start*3:(start+count)*3]
            for key,accessor in sorted(primitive['attributes'].items()):
                signature.update(key.encode())
                signature.update(self.array(accessor)[index].tobytes())
        return signature.hexdigest()


def merge_glb(original,patch,dest):
    # Both files have exactly one buffer. Copy just reachable accessors and views, to
    # keep inherited bytes exact and avoid loading any retired mesh a second time.
    paths=(original,patch)
    out=copy.deepcopy(original.doc)
    repaired={m['name']:m for m in patch.doc['meshes']}
    mats={m['name']:i for i,m in enumerate(out['materials'])}
    out['accessors'],out['bufferViews']=[],[]
    raw=bytearray()
    accessors,views={},{}
    def copy_accessor(source,index):
        key=(source,index)
        if key in accessors: return accessors[key]
        item=paths[source]
        a=dict(item.doc['accessors'][index])
        v=a['bufferView']
        if (source,v) not in views:
            view=dict(item.doc['bufferViews'][v])
            if view['buffer']!=0: raise ValueError('Expected a single native GLB buffer')
            start=view.get('byteOffset',0)
            raw.extend(b'\0'*(-len(raw)%4))
            view['byteOffset']=len(raw)
            raw.extend(item.binary[start:start+view['byteLength']])
            views[source,v]=len(out['bufferViews'])
            out['bufferViews'].append(view)
        a['bufferView']=views[source,v]
        accessors[key]=len(out['accessors'])
        out['accessors'].append(a)
        return accessors[key]
    for i,old in enumerate(original.doc['meshes']):
        use=int(old['name'] in repaired)
        mesh=copy.deepcopy(repaired.get(old['name'],old))
        for primitive in mesh['primitives']:
            primitive['attributes']={k:copy_accessor(use,v) for k,v in primitive['attributes'].items()}
            primitive['indices']=copy_accessor(use,primitive['indices'])
            primitive['material']=mats[paths[use].doc['materials'][primitive['material']]['name']]
        out['meshes'][i]=mesh
    raw.extend(b'\0'*(-len(raw)%4))
    out['buffers']=[dict(byteLength=len(raw))]
    meta=json.dumps(out,separators=(',',':')).encode('utf8')
    meta+=b' '*(-len(meta)%4)
    with dest.open('wb') as f:
        f.write(struct.pack('<4sIIII',b'glTF',2,28+len(meta)+len(raw),len(meta),0x4e4f534a))
        f.write(meta)
        f.write(struct.pack('<I4s',len(raw),b'BIN\0'))
        f.write(raw)


def preserve_unedited_uvs(before,after,originals,fixes,names,path):
    """Keep exact installed UV0 values across a Blender save/load float round trip."""
    after.binary=bytearray(after.binary)
    kept=[]
    for name in sorted(names):
        old,new=originals[name],fixes[name]
        for (a,ai,ac),(b,bi,bc) in zip(sorted(old['primitiveRanges']),sorted(new['primitiveRanges']),strict=True):
            if (a,ac)!=(b,bc):raise ValueError('Unexpected material or topology change: '+name)
            p,q=before.primitives[old['module'],a],after.primitives[new['module'],b]
            i=before.array(p['indices']).ravel()[3*ai:3*(ai+ac)]
            j=after.array(q['indices']).ravel()[3*bi:3*(bi+bc)]
            if p['attributes'].keys()!=q['attributes'].keys():raise ValueError('Unexpected attributes: '+name)
            for key in p['attributes']:
                v=before.array(p['attributes'][key])[i]; target=after.array(q['attributes'][key]); w=target[j]
                if v.tobytes()==w.tobytes():continue
                step=np.maximum(np.abs(np.spacing(v)),np.abs(np.spacing(w)))
                if key!='TEXCOORD_0' or not np.all(np.isfinite(v) & np.isfinite(w) & (np.abs(v-w)<=4*step)):
                    raise ValueError('An unlisted object changed beyond UV float roundoff: '+name+' '+key)
                target[j]=v
        kept.append(name)
    with path.open('r+b') as f:
        f.seek(12);json_length=struct.unpack('<I',f.read(4))[0]
        f.seek(28+json_length);f.write(after.binary)
    return kept


def prepare(base,out,manifest):
    proof=detail.read(manifest)
    source=Path(proof['source']).resolve(strict=True)
    baseline=detail.read(base/'cooked.json')
    if detail.digest(source)!=proof['sha256'] or baseline['source']!=proof['baseSourceSHA256']:
        raise ValueError('Incorrect original or revised editable source')
    changes=proof['changes']
    modules={r['module'] for r in changes}
    allowed={r['object'] for r in changes}
    if not changes or len(allowed)!=len(changes): raise ValueError('Empty or repeated object edits')
    if not (out/'detail-baseline.json').exists():detail.clone(base,out)
    if detail.read(out/'detail-baseline.json')['glb']!=baseline['glbSHA256']:raise ValueError('Invalid private working copy')
    part=out/'detail';part.mkdir(exist_ok=True)
    logs=out/'logs';logs.mkdir(exist_ok=True)
    with (logs/'module-repair-export.log').open('w',encoding='utf8') as log:
        subprocess.run([detail.BLENDER,'-b',source,'-t','4','--python-exit-code','1','-P',
            detail.TOOLS/'export_repaired_modules.py','--',part],cwd=detail.LAB,
            env={**os.environ,'K01_REPAIR_MANIFEST':str(manifest),'K01_REPAIR_BASEMAP':str(base/'source-map.json')},
            stdout=log,stderr=subprocess.STDOUT,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    previous=detail.read(base/'source-map.json')
    current=detail.read(part/'source-map.json')
    originals={r['object']:r for r in previous['objects'] if r['module'] in modules}
    fixes={r['object']:r for r in current['objects']}
    old_geo,new_geo=Geometry(base),Geometry(part)
    diffs={name for name in originals.keys()|fixes.keys() if name not in originals or name not in fixes
        or old_geo.fingerprint(originals[name])!=new_geo.fingerprint(fixes[name])}
    rounded=(diffs-allowed)&originals.keys()&fixes.keys()
    kept=[]
    if rounded:
        kept=preserve_unedited_uvs(old_geo,new_geo,originals,fixes,rounded,part/'K01-helm.glb')
        new_geo=Geometry(part)
        diffs={name for name in originals.keys()|fixes.keys() if name not in originals or name not in fixes
            or old_geo.fingerprint(originals[name])!=new_geo.fingerprint(fixes[name])}
    if diffs!=allowed: raise ValueError(f'Actual triangle, texture-coordinate or normal changes differ from manifest: {diffs^allowed}')
    base_runtime=detail.read(base/'runtime.json');patched=detail.read(part/'runtime.json')
    new_modules={r['name']:r for r in patched['modules']}
    if set(new_modules)!=modules or not modules<={r['name'] for r in base_runtime['modules']}:
        raise ValueError('Native module list differs from source authorization')
    reserved=[]
    for i,r in enumerate(base_runtime['modules']):
        if r['name'] in modules:
            next_module=new_modules[r['name']]
            if (r['asset'],r['role'])!=(next_module['asset'],next_module['role']):raise ValueError('Changed an original mount or role')
            base_runtime['modules'][i]=next_module
        else: reserved.append(r['asset'])
    detail.write(out/'runtime.json',base_runtime)
    detail.write(part/'baseline-modules.json',reserved)
    records=[r for r in previous['objects'] if r['module'] not in modules]+list(fixes.values())
    detail.write(out/'source-map.json',dict(previous,sourceFile=str(source),sha256=proof['sha256'],objects=records,
        triangles=sum(r['triangles'] for r in records)))
    original_finishes=detail.read(base/'materials-source.json')
    if any(original_finishes.get(k,{}).get('code')!=v['code'] for k,v in detail.read(part/'materials-source.json').items()):
        raise ValueError('A material in the update does not use the original native finish')
    for file in ('material-plan.json','isolated-surfaces.json'): detail.write(part/file,{})
    merge_glb(old_geo,new_geo,out/'K01-helm.glb')
    measure(part)
    detail.write(out/'degenerate-source.json',{**detail.read(base/'degenerate-source.json'),**detail.read(part/'degenerate-source.json')})
    return modules,dict(originalGeometry=baseline['glbSHA256'],source=proof['sha256'],edits=changes,
        changedObjects=sorted(diffs),exactlyPreservedObjectsInTouchedModules=len(originals.keys()&fixes.keys()-diffs),
        installedUVRestored=kept)


def import_and_cook(base,out,modules,receipt):
    part=out/'detail'
    os.environ['K01_NATIVE_OUT']=str(out)
    import build_native as host
    host.env['K01_DETAIL_IMPORT']=str(part)
    old=detail.read(base/'native-import.json')
    report=part/'native-import.json'
    prior_time=report.stat().st_mtime_ns if report.exists() else 0
    host.run('module-repair-import',[host.engine,host.project,'-run=pythonscript',f'-script={detail.TOOLS/"ue_import.py"}',
        '-NoShaderCompile',*host.flags])
    if not report.exists() or report.stat().st_mtime_ns<=prior_time:raise ValueError('Missing native reimport receipt')
    result=detail.read(report)
    reread={r['name']:r for r in result['meshes']}
    if not result['passed'] or reread.keys()!=modules:raise ValueError('UE did not read back the exact updated module set')
    for i,r in enumerate(old['meshes']):
        if r['name'] in reread:old['meshes'][i]=reread[r['name']]
    detail.write(out/'native-import.json',old)
    edited_instances=set()
    extra_textures=set()
    model=detail.read(detail.EVIDENCE/out.name.replace('native-','craft-')/'assembly.json') if out.name in ('native-r19','native-r20') else {}
    if model.get('finishMaterials'):
        finisher='r19_seat_materials.py' if out.name=='native-r19' else 'r20_finishes.py'
        subprocess.run([sys.executable,detail.TOOLS.parent/'craft'/finisher,out],
                       cwd=detail.LAB,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        recipe=detail.read(out/'whole-cabin-surfaces.json')
        native_maps=detail.read(out/'whole-cabin-finish-readback.json')
        bindings=detail.read(base/'native-surface-bindings.json')
        expected={n:{c:row['after'] for c,row in rec['maps'].items()} for n,rec in recipe.items()}
        if set(model['finishMaterials'])!=set(recipe) or expected!=native_maps:
            raise ValueError('Native finish readback differs from the frozen list')
        for name,rec in recipe.items():
            edited_instances.add(rec['instance'])
            channels=set(rec['maps'])
            valid_channels={'BaseColor','ORM','Normal'}
            if (not channels or not channels<=valid_channels or
                    (out.name=='native-r19' and channels!=valid_channels) or
                    (out.name=='native-r20' and name in ('K01 pedals | worn heel slide -1','K01 pedals | worn heel slide 1')
                     and channels!={'ORM'})):
                raise ValueError('Incomplete revised private finish: '+name)
            for channel,change in rec['maps'].items():
                src=Path(change['file']).resolve(strict=True)
                if (src.parent!=(out/'textures') or src.stem!=change['after'] or
                        detail.digest(src)!=change['sha256'] or bindings[name][channel]!=change['before']):
                    raise ValueError('Incorrect finish source or prior map: '+str(src))
                extra_textures.add(change['after'])
            bindings[name].update(expected[name])
        if bindings!=detail.read(out/'native-surface-bindings.json'):
            raise ValueError('An unrelated texture binding changed')
        receipt['finishMaterials']=native_maps
    subprocess.run([sys.executable,detail.TOOLS/'build_native.py','--reuse-import','--iterate'],env=host.env,
        cwd=detail.LAB,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    mesh_stems={r['asset'].split('.')[-1] for r in detail.read(part/'runtime.json')['modules']}
    file_sets={}
    for root in ('host/Content/K01HelmNative','host/Saved/Cooked/Windows/K01Native/Content/K01HelmNative'):
        left=base/root;right=out/root
        original_paths={p.relative_to(left) for p in left.rglob('*') if p.is_file()}
        final_paths={p.relative_to(right) for p in right.rglob('*') if p.is_file()}
        extra=final_paths-original_paths
        if (not original_paths<=final_paths or {p.stem for p in extra}!=extra_textures
                or any(p.parent.as_posix()!='Textures' or p.suffix not in ('.uasset','.ubulk','.uexp') for p in extra)):
            raise ValueError('Native package names changed outside the declared finish textures')
        differences=[p for p in original_paths if detail.digest(left/p)!=detail.digest(right/p)]
        if (set((p.parent.as_posix(),p.stem) for p in differences)!=
                {('Meshes',s) for s in mesh_stems}|{('Materials',s) for s in edited_instances}):
            raise ValueError(f'Cook changed an unrelated asset in {root}: {differences}')
        file_sets[root]=dict(unchanged=len(original_paths)-len(differences),updated=sorted(p.as_posix() for p in differences))
        if extra:file_sets[root]['added']=sorted(p.as_posix() for p in extra)
    receipt.update(passed=True,originalAssets=file_sets,geometry=detail.read(out/'cooked.json')['glbSHA256'])
    detail.write(out/'reimport-verified.json',receipt)
    print(json.dumps(receipt,ensure_ascii=False),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base',type=Path);parser.add_argument('out',type=Path);parser.add_argument('manifest',type=Path)
    args=parser.parse_args()
    original=args.base.resolve(strict=True);dest=args.out.resolve()
    if original==dest or original in dest.parents or dest in original.parents: raise ValueError('Need two distinct siblings')
    sys.path.insert(0,str(detail.LAB/'Tools/Workflow'))
    from resource_budget import acceptance_session
    with acceptance_session():
        approved,proof=prepare(original,dest,args.manifest.resolve(strict=True))
        import_and_cook(original,dest,approved,proof)
