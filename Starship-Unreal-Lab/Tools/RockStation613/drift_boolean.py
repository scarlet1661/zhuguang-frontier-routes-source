"""Background Blender CPU booleans for the engineering study. No project file is opened."""
import json
import sys
from pathlib import Path
import bpy
import bmesh
import numpy as np

work=Path(sys.argv[sys.argv.index('--')+1])
inputs=np.load(work/'operands.npz')
bpy.ops.wm.read_factory_settings(use_empty=True)

def make(name, tris):
    verts,idx=np.unique(np.round(tris.reshape(-1,3),7),axis=0,return_inverse=True)
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(),[],idx.reshape(-1,3).tolist())
    bm=bmesh.new()
    bm.from_mesh(me)
    assert all(e.is_manifold for e in bm.edges), name
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    obj=bpy.data.objects.new(name,me)
    bpy.context.collection.objects.link(obj)
    return obj

def boolean(obj,tool,op):
    mod=obj.modifiers.new(op,'BOOLEAN')
    mod.operation=op
    mod.solver='EXACT'
    mod.object=tool
    bpy.context.view_layer.objects.active=obj
    assert bpy.ops.object.modifier_apply(modifier=mod.name)=={'FINISHED'}

def result(obj):
    me=obj.data
    bm=bmesh.new()
    bm.from_mesh(me)
    assert all(e.is_manifold for e in bm.edges), obj.name
    volume=bm.calc_volume(signed=True)
    bm.free()
    assert volume>0, obj.name
    me.calc_loop_triangles()
    v=np.array([x.co[:] for x in me.vertices])
    return v[np.array([t.vertices[:] for t in me.loop_triangles])],volume

cutter=make('north cutting solid',inputs['cutter'])
shell=make('cavern',inputs['shell'])
old=make('old main display rock',inputs['rock'])
query=make('old main query rock',inputs['query'])
apron=make('rock bench from north deck',inputs['apron'])
boolean(shell,old,'UNION')
boolean(shell,apron,'UNION')
_,vbase=result(shell)
boolean(shell,cutter,'DIFFERENCE')
new,vcut=result(shell)
_,qbase=result(query)
queryBody=make('complete study query',inputs['shell'])
# Union the untouched operands first, then cut once. Reusing an already-cut
# operand leaves coincident coplanar fragments at the floor and the haunches.
boolean(queryBody,query,'UNION')
boolean(queryBody,apron,'UNION')
boolean(queryBody,cutter,'DIFFERENCE')
fullQuery,_=result(queryBody)
boolean(query,cutter,'DIFFERENCE')
querymesh,qcut=result(query)
assert vcut<vbase and qcut<qbase
np.savez_compressed(work/'result.npz',combined=new,query=querymesh,fullQuery=fullQuery)
(work/'boolean.json').write_text(json.dumps(dict(blender=bpy.app.version_string,
    combinedClosed=True,queryClosed=True,removedVisualM3=vbase-vcut,removedQueryM3=qbase-qcut,
    combinedTriangles=len(new),queryTriangles=len(querymesh)),indent=2),'utf-8')
