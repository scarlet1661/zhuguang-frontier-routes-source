"""Import unmodified P0 as isolated inspection assets, no world or collision."""
import json,os
from pathlib import Path
import unreal as u
assert 'Release382Assets' in u.Paths.project_dir()
lab=Path(os.environ['WF456S_LAB']);out=Path(os.environ['WF456S_OUT']);phase=os.environ['WF456S_PHASE']
package=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p2-lift-support'
manifest=json.loads((package/'manifest.json').read_text('utf-8-sig'))
folder='/Game/Wayfarer/Inspection456/C03Support';lib=u.EditorAssetLibrary
mats={s:('/Game/Wayfarer/Materials/M_Glass_TwoSided' if s=='M_Glass_TwoSided' else '/Game/Wayfarer/Materials/Instances/MI_'+s) for s in sorted({s for item in manifest['fbx'].values() for s in item['slots']})}
rows={}
for name,item in manifest['fbx'].items():
    path=folder+'/'+name
    if phase=='create':
        assert not lib.does_asset_exist(path),path
        ui=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():ui.set_editor_property(k,v)
        for k,v in dict(auto_generate_collision=False,combine_meshes=True,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,
                        generate_lightmap_u_vs=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():ui.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask();t.filename=str(package/item['fbx']);t.destination_path=folder;t.destination_name=name;t.automated=True;t.options=ui;t.factory=u.FbxFactory()
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]);assert len(t.imported_object_paths)==1
        mesh=u.load_asset(path);assert mesh
        slots=[str(s.material_slot_name) for s in mesh.get_editor_property('static_materials')]
        assert slots==item['slots'],(name,slots,item['slots'])
        for i,s in enumerate(slots):
            mat=u.load_asset(mats[s]);assert mat,mats[s];mesh.set_material(i,mat)
        mesh.set_editor_property('allow_cpu_access',True)
        assert lib.save_loaded_asset(mesh,False)
    mesh=u.load_asset(path);assert mesh
    slots=[str(s.material_slot_name) for s in mesh.get_editor_property('static_materials')]
    assert slots==item['slots']
    positions=[];triangles=0;sections=[]
    for i,s in enumerate(slots):
        assert mesh.get_material(i).get_path_name()==mats[s]+'.'+mats[s].rsplit('/',1)[-1]
        vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        positions.extend([[v.x,v.y,v.z] for v in vs]);triangles+=len(ix)//3
        sections.append(dict(slot=s,triangles=len(ix)//3))
    assert triangles==item['triangles'],(name,triangles,item['triangles'])
    bounds=[[min(v[i] for v in positions) for i in range(3)],[max(v[i] for v in positions) for i in range(3)]]
    error=max(abs(bounds[j][i]-item['boundsUECm'][k][i]) for j,k in enumerate(('min','max')) for i in range(3))
    assert error<.02,(name,bounds,item['boundsUECm'])
    agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    collision={k:len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems')}
    assert not any(collision.values())
    if phase=='reload':
        task=u.AssetExportTask();task.object=mesh;task.filename=str(out/'roundtrip'/f'{name}.fbx');task.automated=True;task.prompt=False;task.replace_identical=False
        task.exporter=u.StaticMeshExporterFBX();task.options=u.FbxExportOption();assert u.Exporter.run_asset_export_task(task)
    rows[name]=dict(path=path,boundsCm=bounds,boundsErrorCm=error,triangles=triangles,sections=sections,collision=collision)
(out/(phase+'.json')).write_text(json.dumps(dict(passed=True,phase=phase,meshes=rows,installed=False,gpuVerified=False,
    actualCollisionOrWalkabilityVerified=False),indent=2),'utf8')

# Executed by native Unreal Python after reloading the imported meshes.
if phase=='reload':
    import math
    data=json.loads((package/'data/lift-support.json').read_text(encoding='utf-8-sig'))
    D=data['design'];parts=data['parts'];max_error=0.;max_pin=0.;rows=[]
    theta0=math.asin(2.2/190);w0=math.sqrt(190**2-2.2**2)
    def ut(dx=0,dy=0,dz=0,angle=0,pivot=(0,0)):
        # Construct the native quaternion from the explicit +X-axis formula.
        q=u.Quat(math.sin(angle/2),0,0,math.cos(angle/2))
        pp=u.Vector(0,*pivot);r=q.rotate_vector(pp)
        return u.Transform(location=u.Vector(dx+pp.x-r.x,dy+pp.y-r.y,dz+pp.z-r.z),rotation=q.rotator(),scale=u.Vector(1,1,1))
    def calc(name,t,cache):
        if name in cache:return cache[name]
        uu=max(0,min(1,(t-.5)*2));shift=-260*max(0,min(1,t*2));h=2.2+115*uu;theta=math.asin(h/190);span=math.sqrt(190**2-h*h)
        if name.endswith('_Carriage'):x=ut(dy=shift)
        elif name.endswith('_Platform'):x=ut(dy=shift,dz=-230*uu)
        else:
            v=parts[name];m=v['motion'];local=ut()
            if m['kind'].startswith('turns'):
                angle=(theta-theta0)*(-1 if m['angleRad'].startswith('-') else 1)
                local=ut(angle=angle,pivot=m['pivotYZUECm'])
            elif m['kind'].startswith('slides'):local=ut(dy=span-w0)
            x=local*calc(v['parent'],t,cache)
        cache[name]=x;return x
    for name,item in parts.items():
        for key,matrix in item['shipSpace'].items():
            t=float(key);tr=calc(name,t,{})
            for p in [(0,0,0),(0,-436,-23.3),(-884,-246.01274,-27.7),(1,0,0),(0,1,0),(0,0,1)]:
                got=tr.transform_location(u.Vector(*p));want=[sum(matrix[j][k]*p[k] for k in range(3))+matrix[j][3] for j in range(3)]
                err=max(abs(a-b) for a,b in zip((got.x,got.y,got.z),want));max_error=max(max_error,err)
        rows.append(dict(part=name,parent=item['parent']))
    # Shared joint centres, computed independently from both parent branches.
    prefix='SM_C03_CargoLift_Support';y=-436.;a=-436+w0;top=-23.3;mid=-25.5;bottom=-27.7
    pairs=[('Mount','Arm1A',(y,top)),('SliderTop','Arm1B',(a,top)),('Arm1A','Arm1B',((y+a)/2,(top+mid)/2)),
           ('Arm1B','Arm2A',(y,mid)),('Arm1A','Arm2B',(a,mid)),('Arm2A','Arm2B',((y+a)/2,(bottom+mid)/2)),('Rail','Arm2B',(y,bottom)),('SliderBottom','Arm2A',(a,bottom))]
    for i in range(221):
        t=i/220;cache={}
        for a,b,p in pairs:
            A=calc(prefix+a,t,cache).transform_location(u.Vector(-880,*p));B=calc(prefix+b,t,cache).transform_location(u.Vector(-880,*p))
            max_pin=max(max_pin,math.sqrt((A.x-B.x)**2+(A.y-B.y)**2+(A.z-B.z)**2))
    assert max_error<.002 and max_pin<.002,(max_error,max_pin)
    (out/'transforms.json').write_text(json.dumps(dict(passed=True,parts=rows,nativeMatrixMaxCm=max_error,nativeJointMismatchMaxCm=max_pin,
      samples=221,scope='Native Unreal Transform parent composition; imported mesh identity checked separately. Not collision, full scene binding or GPU acceptance.'),indent=2),'utf8')
