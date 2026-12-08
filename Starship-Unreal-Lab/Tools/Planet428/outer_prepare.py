"""Create isolated placement clones; author files and accepted native originals stay immutable."""
import json,os,hashlib,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Planet428/outer-ready'
PKG=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-04-outer-belt-v1/staging-p0'
HOST=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild/20261029-200714-340daa6c'

def main():
    import unreal as u
    assert Path(u.Paths.project_dir()).resolve()==HOST.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
    phase=os.environ['WF428_OUTER_PHASE'];assert phase in ('create','reload')
    a=json.loads((PKG/'data/assembly.json').read_bytes());lib=u.EditorAssetLibrary
    materials={};created={};rows=[];native=[]
    colours={}
    for site in a['sites'].values():
        for name,rgb in site['greyPreviewColours'].items():
            assert name not in colours or colours[name]==rgb
            colours[name]=rgb
    for name,rgb in colours.items():
        path='/Game/World428/Materials/'+name
        if phase=='create' and not lib.does_asset_exist(path):
            m=u.AssetToolsHelpers.get_asset_tools().create_asset(name,'/Game/World428/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
            u.MaterialEditingLibrary.set_material_instance_parent(m,u.load_asset('/Game/Wayfarer/Materials/M_Industrial'))
            u.MaterialEditingLibrary.set_material_instance_vector_parameter_value(m,'Tint',u.LinearColor(*rgb,1))
            for k,v in {'Roughness':.85,'Metallic':0,'Patterned':0,'Variation':0,'Stain':0,'Broad':0}.items():u.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(m,k,v)
            assert lib.save_loaded_asset(m,False)
        materials[name]=u.load_asset(path);assert materials[name]
    for site,s in a['sites'].items():
        for reuse,entries in ((False,s['instances']),(True,s['reuse'])):
            for row in entries:
                name=row['unit'] if reuse else row['piece']
                old='/Game/World269Ready/Meshes/'+name if reuse else '/Game/World428/Meshes/'+name
                dest='/Game/World428/'+('Reuse' if reuse else 'Placed')+'/'+name
                if dest not in created:
                    if phase=='create' and not lib.does_asset_exist(dest):
                        mesh=lib.duplicate_asset(old,dest);assert mesh,(old,dest)
                        mesh.set_editor_property('allow_cpu_access',True)
                        mesh.set_editor_property('lod_for_collision',2 if reuse else 0)
                        mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
                        if not reuse:
                            for i,slot in enumerate(mesh.static_materials):mesh.set_material(i,materials[str(slot.get_editor_property('imported_material_slot_name'))])
                        assert lib.save_loaded_asset(mesh,False)
                    mesh=u.load_asset(dest);assert mesh
                    lod=2 if reuse else 0;tri=0
                    for si in range(mesh.get_num_sections(lod)):
                        vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,lod,si);tri+=len(ix)//3
                    expected=row['triangles'] if reuse else next(p['triangles'] for p in s['pieces'] if p['piece']==name)
                    assert tri==expected,(name,tri,expected)
                    assert mesh.get_editor_property('lod_for_collision')==lod
                    assert mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
                    native.append(dict(asset=dest,triangles=tri,collisionLod=lod,materials=[str(v.material_interface.get_path_name()) for v in mesh.static_materials]))
                    created[dest]=True
                rows.append({k:row[k] for k in ('id','locationUeCm','xAxisUe','yAxisUe','zAxisUe','scale','boundsUeCm')}|dict(site=site,asset=dest,forcedLod=3 if reuse else 1))
    result=dict(task='MAIN428',schema=1,instances=len(rows),pieces=rows,prototypeOnly=True,testOnly=True)
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/(phase+'.json')).write_text(json.dumps(dict(passed=True,assets=native,manifest=result),ensure_ascii=False,indent=2)+'\n','utf8')
    if phase=='create':(OUT/'assembly.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
    else:assert result==json.loads((OUT/'assembly.json').read_bytes())

if __name__=='__main__':main()
