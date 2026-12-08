"""Create private station assets in the already isolated asset host (NullRHI only)."""
import json,os,sys,hashlib
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Station434/assets'
HOST=LAB/'Automation/Work/Exterior427Assets'
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-05-station-interior-v1'

def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    import unreal as u
    assert Path(u.Paths.project_dir()).resolve()==HOST.resolve()
    assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
    phase=os.environ['WF434_PHASE'];assert phase in ('create','reload')
    lib=u.EditorAssetLibrary;sub=u.get_default_object(u.StaticMeshEditorSubsystem)
    accepted=read(LAB/'Automation/Evidence/Planet428/world05-native/receipt.json')
    assert accepted['passed'] and all(sha(HOST/n)==h for n,h in accepted['assets'].items())
    p0=ART/'staging-p0';window=ART/'candidate-window-p1'
    assert sha(window/'SHA256SUMS.txt')=='f50bf776b329235bdc50234c1f70d1259bdaad6871eb96efc02f9586b3fdaf2b'
    a=read(p0/'data/assembly.json');meshes={}
    colors=a['greyPreviewColours'];materials={}
    base=u.load_asset('/Game/Wayfarer/Materials/M_Industrial')
    assert base
    for slot,color in colors.items():
        path='/Game/Station434/Materials/'+slot
        if phase=='create' and not lib.does_asset_exist(path):
            mi=u.AssetToolsHelpers.get_asset_tools().create_asset(slot,'/Game/Station434/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
            u.MaterialEditingLibrary.set_material_instance_parent(mi,base)
            u.MaterialEditingLibrary.set_material_instance_vector_parameter_value(mi,'Tint',u.LinearColor(*color,1))
            for k,v in {'Roughness':.72,'Metallic':.15,'Stain':0,'Variation':.04}.items():u.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi,k,v)
            assert lib.save_loaded_asset(mi,False)
        materials[slot]=u.load_asset(path);assert materials[slot]
    # Private translucent observation pane; exterior shell materials remain unchanged.
    glass_path='/Game/Station434/Materials/M_ViewGlass'
    if phase=='create' and not lib.does_asset_exist(glass_path):
        glass=u.AssetToolsHelpers.get_asset_tools().create_asset('M_ViewGlass','/Game/Station434/Materials',u.Material,u.MaterialFactoryNew())
        glass.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
        glass.set_editor_property('two_sided',True)
        opacity=u.MaterialEditingLibrary.create_material_expression(glass,u.MaterialExpressionConstant,0,0);opacity.set_editor_property('r',.08)
        u.MaterialEditingLibrary.connect_material_property(opacity,'',u.MaterialProperty.MP_OPACITY)
        tint=u.MaterialEditingLibrary.create_material_expression(glass,u.MaterialExpressionConstant3Vector,0,100);tint.set_editor_property('constant',u.LinearColor(.08,.14,.18,1))
        u.MaterialEditingLibrary.connect_material_property(tint,'',u.MaterialProperty.MP_BASE_COLOR)
        u.MaterialEditingLibrary.recompile_material(glass);assert lib.save_loaded_asset(glass,False)
    glass=u.load_asset(glass_path);assert glass
    for piece in a['pieces']:
        name=Path(piece['fbx']).stem;path='/Game/Station434/Meshes/'+name
        if phase=='create' and not lib.does_asset_exist(path):
            mesh=lib.duplicate_asset('/Game/Station428/Meshes/'+name,path);assert mesh
            for i,s in enumerate(mesh.static_materials):
                slot=str(s.get_editor_property('imported_material_slot_name'))
                mesh.set_material(i,glass if name=='SM_W05_Pane_View' else materials[slot])
            assert lib.save_loaded_asset(mesh,False)
        mesh=u.load_asset(path);assert mesh
        assert sum(len(u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)[1])//3 for i in range(mesh.get_num_sections(0)))==piece['triangles']
        meshes[name]=path
    name='SM_W04_Hub_Terminal';path='/Game/Station434/Meshes/'+name
    if phase=='create' and not lib.does_asset_exist(path):
        opt=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
        for k,v in dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=False,import_uniform_scale=1.0,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():opt.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask();t.filename=str(window/'fbx'/f'{name}.fbx');t.destination_path='/Game/Station434/Meshes';t.automated=True;t.save=True;t.options=opt;t.factory=u.FbxFactory()
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]);mesh=u.load_asset(path);assert mesh
        mapping={slot:u.load_asset('/Game/World428/Materials/'+slot) for slot in ('MI_W04_GreyStructure','MI_W04_GreyDark','MI_W04_GreyGlass')}
        assert all(mapping.values())
        for i,s in enumerate(mesh.static_materials):mesh.set_material(i,mapping[str(s.get_editor_property('imported_material_slot_name'))])
        sub.remove_collisions(mesh);mesh.set_editor_property('allow_cpu_access',True)
        mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        assert lib.save_loaded_asset(mesh,False)
    shell=u.load_asset(path);assert shell and sum(len(u.ProceduralMeshLibrary.get_section_from_static_mesh(shell,0,i)[1])//3 for i in range(shell.get_num_sections(0)))==312
    contacts=[]
    for b in read(p0/'data/collision-proposal.json')['boxes']:contacts.append({'id':b['id'],'min':b['minUeCm'],'max':b['maxUeCm']})
    for row in a['instances']:
        if row['piece'] in ('SM_W05_Counter','SM_W05_Bench','SM_W05_Pane_View','SM_W05_Ceiling_Airlock','SM_W05_Ceiling_Spine','SM_W05_Ceiling_Hall'):
            contacts.append({'id':row['id'],'min':row['boundsUeCm'][0],'max':row['boundsUeCm'][1]})
    table=dict(schema=1,site='outer_hub',shellAsset=path,contacts=contacts,pieces=[dict(id=x['id'],asset=meshes[x['piece']],**{k:x[k] for k in ('locationUeCm','xAxisUe','yAxisUe','zAxisUe')}) for x in a['instances']])
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'assembly.json').write_bytes(json.dumps(table,ensure_ascii=False,indent=2).encode('utf8'))
    report=dict(passed=True,meshes=18,instances=24,contacts=len(contacts),phase=phase,geometryBase='MAIN428 accepted 17 meshes + MAIN429 accepted CPU window',
        assets={str(p.relative_to(HOST)):sha(p) for p in (HOST/'Content/Station434').rglob('*.uasset')},authorSourcesUnchanged=True,gpuVerified=False,installed=False)
    (OUT/(phase+'.json')).write_bytes(json.dumps(report,indent=2).encode('utf8'))

if __name__=='__main__':main()
