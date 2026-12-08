"""Read original mesh policy, then import/reopen B2 at the same isolated package paths."""
import json
import math
import os
from pathlib import Path

import unreal as ue


LAB = Path(os.environ['WF_B2_LAB'])
OUT = LAB/'Automation/Evidence/PumpFlanges742'
HOST = LAB/'Automation/Work/Release382Assets'
phase = os.environ['WF_B2_PHASE']
assert Path(ue.Paths.project_dir()).resolve()==HOST.resolve()
assert '-nullrhi' in ue.SystemLibrary.get_command_line().lower()
parts = json.loads((OUT/'geometry.json').read_bytes())['parts']
lib = ue.EditorAssetLibrary
sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
assets = ue.AssetToolsHelpers.get_asset_tools()


def mesh_path(key):
    return '/Game/Wayfarer/Meshes/batch_009_'+key


def collision_flag(body):
    return next(k for k in ('CTF_USE_DEFAULT','CTF_USE_SIMPLE_AND_COMPLEX',
                'CTF_USE_SIMPLE_AS_COMPLEX','CTF_USE_COMPLEX_AS_SIMPLE')
                if getattr(ue.CollisionTraceFlag,k)==body.get_editor_property('collision_trace_flag'))


def stock_shapes(mesh):
    body=mesh.get_editor_property('body_setup')
    return dict(simple=sub.get_simple_collision_count(mesh),trace=collision_flag(body))


def stock_entry(key, row):
    m=lib.load_asset(mesh_path(key))
    assert isinstance(m,ue.StaticMesh)
    assert m.get_material(0).get_name()=='MI_'+row['slots'][0]
    result=stock_shapes(m)
    result['lod0Triangles']=sum(len(ue.ProceduralMeshLibrary.get_section_from_static_mesh(m,0,s)[1])//3
                                for s in range(m.get_num_sections(0)))
    assert result['lod0Triangles']==384, (key,result)
    if result['simple']:
        src=mesh_path(key)
        assert lib.duplicate_asset(src,src.replace('/Meshes/','/Inspection742Ref/'))
    return result


def import_lods(key, row, base):
    path=mesh_path(key)
    opt=ue.FbxImportUI()
    opt.automated_import_should_detect_type=False
    opt.import_as_skeletal=opt.import_materials=opt.import_textures=False
    opt.mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH
    data=opt.static_mesh_import_data
    data.combine_meshes=data.convert_scene=data.convert_scene_unit=data.transform_vertex_to_absolute=True
    data.generate_lightmap_u_vs=data.auto_generate_collision=data.remove_degenerates=False
    data.normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    task=ue.AssetImportTask()
    task.filename=str(OUT/'fbx'/row['lods'][0]['file'])
    task.destination_path,task.destination_name=path.rsplit('/',1)
    task.factory=ue.FbxFactory()
    task.automated=True
    task.options=opt
    assets.import_asset_tasks([task])
    mesh=lib.load_asset(path)
    assert isinstance(mesh,ue.StaticMesh),path
    mesh.set_editor_property('allow_cpu_access',True)
    for i in (1,2):
        assert sub.import_lod(mesh,i,str(OUT/'fbx'/row['lods'][i]['file']))==i
    for i,s in enumerate(mesh.static_materials):
        name=str(s.get_editor_property('imported_material_slot_name'))
        mi=lib.load_asset('/Game/Wayfarer/Materials/Instances/MI_'+name)
        assert isinstance(mi,ue.MaterialInstanceConstant),name
        mesh.set_material(i,mi)
    sub.remove_collisions(mesh)
    body=mesh.get_editor_property('body_setup')
    if base['simple']:
        old=lib.load_asset(path.replace('/Meshes/','/Inspection742Ref/'))
        body.set_editor_property('agg_geom',old.get_editor_property('body_setup').get_editor_property('agg_geom'))
    body.set_editor_property('collision_trace_flag',getattr(ue.CollisionTraceFlag,base['trace']))
    for i in range(3):
        build=sub.get_lod_build_settings(mesh,i)
        build.recompute_normals=False
        build.recompute_tangents=True
        build.remove_degenerates=False
        sub.set_lod_build_settings(mesh,i,build)
    assert sub.set_lod_screen_sizes(mesh,[1.,.075,.025])
    assert lib.save_loaded_asset(mesh,False)


def measure_front(triangles, sign, angle):
    # Trace along the pipe axis at the bolt circle, independently of builder rows.
    y,z=7.7*math.cos(angle),7.7*math.sin(angle)
    hits=[]
    for a,b,c in triangles:
        by,bz=b.y-a.y,b.z-a.z
        cy,cz=c.y-a.y,c.z-a.z
        det=by*cz-bz*cy
        if abs(det)<1.e-8:
            continue
        u=((y-a.y)*cz-(z-a.z)*cy)/det
        v=(by*(z-a.z)-bz*(y-a.y))/det
        if min(u,v,1-u-v)>=-1.e-5:
            hits.append(sign*(a.x+u*(b.x-a.x)+v*(c.x-a.x)))
    assert hits,(angle,sign)
    return round(max(hits),3)


def inspect(key,row,base):
    mesh=lib.load_asset(mesh_path(key))
    assert mesh.get_num_lods()==3 and stock_shapes(mesh)=={'trace':base['trace'],'simple':base['simple']}
    slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert slots==row['slots'],(key,slots)
    assert all(mesh.get_material(i).get_path_name().split('.')[0]=='/Game/Wayfarer/Materials/Instances/MI_'+s
               for i,s in enumerate(slots))
    lods=[]
    for lod,v in enumerate(row['lods']):
        sections=[]
        pts=[]
        tri=[]
        for j,slot in enumerate(slots):
            vs,ix,*_=ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,lod,j)
            sections.append(len(ix)//3)
            pts.extend(vs)
            if slot=='mat_0026' and lod==0:
                tri.extend(tuple(vs[ix[k+n]] for n in range(3)) for k in range(0,len(ix),3))
        assert all(sections) and sum(sections)==v['triangles'],(key,lod,sections,v)
        box=[[round(fn(getattr(p,k) for p in pts),3) for k in ('x','y','z')] for fn in (min,max)]
        result=dict(triangles=sum(sections),sections=sections,boundsCm=box)
        if row['kind']=='flange':
            assert max(abs(x-y) for e,f in zip(box,[[-3,-10,-10],[3,10,10]]) for x,y in zip(e,f))<.012
            if lod==0:
                pads=[measure_front(tri,row['sign'],i*math.tau/6) for i in range(6)]
                valleys=[measure_front(tri,row['sign'],(i+.5)*math.tau/6) for i in range(6)]
                assert min(pads)>2.98 and max(valleys)<2.13,(key,pads,valleys)
                rear=[p for p in pts if abs(p.x*row['sign']+2.9)<.01]
                assert rear and min(math.hypot(p.y,p.z) for p in rear)>9.98
                result.update(boltSeatsCm=pads,betweenSeatsCm=valleys,rearRadiusCm=10)
        else:
            xs=[p.x*row['sign'] for p in pts]
            assert abs(max(xs)-1.2)<.01 and abs(min(xs)+1.16)<.01,(key,box)
        lods.append(result)
    return dict(path=mesh_path(key),slots=slots,collision=stock_shapes(mesh),lods=lods)


if phase=='stock':
    report={k:stock_entry(k,v) for k,v in parts.items()}
else:
    assert phase in ('import','reopen')
    stock=json.loads((OUT/'stock.json').read_bytes())
    templates={}
    for k,row in parts.items():
        if phase=='import':
            path=mesh_path(k)
            assert not lib.does_asset_exist(path),path
            group=row['group']
            # All six bolts of one hand share geometry and their own original policy.
            if group in templates and stock[k]==stock[templates[group]]:
                copy=lib.duplicate_asset(mesh_path(templates[group]),path)
                assert copy and lib.save_loaded_asset(copy,False)
            else:
                import_lods(k,row,stock[k])
                templates[group]=k
    report={k:inspect(k,row,stock[k]) for k,row in parts.items()}
(OUT/(phase+'.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
