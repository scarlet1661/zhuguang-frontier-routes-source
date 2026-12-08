"""Trace the actual two K01 canopy instances, distinct from the shared C03 parent."""
import hashlib,json,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF577_LAB']);H=L/'Automation/Work/Release382Assets'
O=L/'Automation/Evidence/Surface577/glass-roles-native'
assert Path(u.Paths.project_dir()).resolve()==H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
assert not (O/'read.json').exists()
edit=u.MaterialEditingLibrary
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
pins={}
def pin(obj):
    p=obj.get_path_name().split('.')[0]
    if p.startswith('/Game/'):
        rel='Content/'+p[6:]+'.uasset';assert sha(L/rel)==sha(H/rel)
        pins[rel]=sha(L/rel)
def graph(master,node,seen):
    if node is None:return None
    key=node.get_name()
    if key in seen:return dict(reference=key)
    seen.add(key);r=dict(name=key,type=node.get_class().get_name())
    fields=[]
    if isinstance(node,u.MaterialExpressionMultiply):fields=['const_a','const_b']
    elif isinstance(node,u.MaterialExpressionConstant):fields=['r']
    elif isinstance(node,u.MaterialExpressionScalarParameter):fields=['parameter_name','default_value']
    for field in fields:
        v=node.get_editor_property(field);r[field]=str(v) if field=='parameter_name' else v
    names=edit.get_material_expression_input_names(node);nodes=edit.get_inputs_for_material_expression(master,node)
    r['inputs']={str(n):graph(master,v,seen) for n,v in zip(names,nodes)}
    return r
rows=[]
for n in ('0192','0193'):
    mi=u.load_asset('/Game/Wayfarer/Materials/Instances/MI_mat_'+n);assert isinstance(mi,u.MaterialInstanceConstant)
    pin(mi);master=mi.parent;assert isinstance(master,u.Material);pin(master)
    textures={}
    for name in edit.get_texture_parameter_names(mi):
        t=edit.get_material_instance_texture_parameter_value(mi,name);assert t;pin(t)
        textures[str(name)]=dict(path=t.get_path_name(),srgb=t.get_editor_property('srgb'))
    scalars={str(k):edit.get_material_instance_scalar_parameter_value(mi,k) for k in edit.get_scalar_parameter_names(mi)}
    vectors={}
    for k in edit.get_vector_parameter_names(mi):
        v=edit.get_material_instance_vector_parameter_value(mi,k);vectors[str(k)]=[v.r,v.g,v.b,v.a]
    rows.append(dict(instance=mi.get_path_name(),parent=master.get_path_name(),blend=str(master.get_editor_property('blend_mode')),
        twoSided=master.get_editor_property('two_sided'),scalars=scalars,vectors=vectors,textures=textures,
        inputs={k:graph(master,edit.get_material_property_input_node(master,getattr(u.MaterialProperty,'MP_'+k)),set()) for k in ('ROUGHNESS','OPACITY','BASE_COLOR')}))
(O/'read.json').write_bytes((json.dumps(dict(task='MAIN577',readOnly=True,nativeExecuted=True,materials=rows,sourceHashes=pins,
    gpuVerified=False,assetsSaved=False,limitation='Exact installed instance/parent graph; no live component override or new GPU claim.'),ensure_ascii=False,indent=2)+'\n').encode())
