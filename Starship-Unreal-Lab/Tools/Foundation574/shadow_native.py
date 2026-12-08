"""One isolated mesh's distance-field self-shadow bias; all geometry is retained."""
import hashlib,json,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF561_LAB']);E=L/'Automation/Evidence/Foundation574'
H=L/'Automation/Work/Release382Assets';phase=os.environ['WF561_PHASE']
assert Path(u.Paths.project_dir()).resolve()==H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
mesh=u.load_asset('/Game/World428/Foundation574/Meshes/SM_W14_MotherRock');assert mesh
sub=u.get_default_object(u.StaticMeshEditorSubsystem)
def geometry():
    rows=[]
    for i in range(mesh.get_num_sections(0)):
        v,ix,n,uv,t=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        rows.append(dict(slot=i,vertices=[[x.x,x.y,x.z] for x in v],indices=list(ix),
            normals=[[x.x,x.y,x.z] for x in n],uv=[[x.x,x.y] for x in uv]))
    return rows
before=geometry();old=mesh.get_editor_property('distance_field_self_shadow_bias')
if phase=='create':
    # A 600 m closed object has metre-scale distance-field voxels. Only its
    # near-surface self occlusion is biased; light/shadow quality is unchanged.
    mesh.set_editor_property('distance_field_self_shadow_bias',500.)
    assert u.EditorAssetLibrary.save_loaded_asset(mesh,False)
assert mesh.get_editor_property('distance_field_self_shadow_bias')==500.
assert geometry()==before
reference=json.loads((E/'native-query/reload.json').read_bytes())['parts'][0]
assert before==reference['sections']
assert mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
assert [str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]==reference['slots']
out=dict(passed=True,phase=phase,priorBiasCm=old,biasCm=500.,geometryNormalsUVSlotsAndCollisionUnchanged=True,
    beforeNativeSHA=hashlib.sha256((E/'native-query/reload.json').read_bytes()).hexdigest(),installed=False,gpuVerified=False)
(E/'native-shadow'/(phase+'.json')).write_bytes((json.dumps(out,indent=2)+'\n').encode())
