"""Audit signed volumes in the editable file before import."""
import bpy,bmesh,collections
groups=collections.Counter()
for o in bpy.data.objects:
    if o.type!='MESH' or not o.name.startswith(('M01 |','M02 |')):continue
    bm=bmesh.new();bm.from_mesh(o.data);bm.transform(o.matrix_world);bm.normal_update()
    sign=bm.calc_volume(signed=True)
    groups[(o.name[:3], sign<0)]+=1
    if any(k in o.name for k in ['cleat','grip','lever cheek','cover.001','folded rail','suspension.002']):print(o.name,round(sign,4))
    bm.free()
print(groups)
assert groups and not any(negative for prefix,negative in groups),groups
