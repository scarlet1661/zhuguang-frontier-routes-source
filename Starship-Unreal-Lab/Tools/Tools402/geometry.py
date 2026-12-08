"""Compare imported vertices, winding and UVs to frozen FBX; no author writers."""
import ast,json,struct,zlib
from pathlib import Path
import numpy as np
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Tools402'
PKG=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-012-service-tools-v1/staging-p0'
tree=ast.parse((PKG/'source/st_check.py').read_text('utf8'))
funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('parse_fbx','find','child','arr','props70','load')]
env=dict(np=np,struct=struct,zlib=zlib);exec(compile(ast.Module(body=funcs,type_ignores=[]),'read-only-fbx','exec'),env)
mapping=json.loads((PKG.parent/'prep-mount-main400/mapping/gp012-unreal-mapping.json').read_bytes());rows=[]
for part in mapping['meshes']:
 for lod in part['lods']:
  name=Path(lod['path']).stem;src=env['load'](str(PKG/lod['path']));native=json.loads((OUT/'native'/(name+'.json')).read_bytes())
  v=np.array(native['positions']);ix=np.array(native['indices']).reshape(-1,3);ns=np.array(native['normals']);uv=np.array(native['uv0'])
  sv=src['V']*np.array([1,-1,1]);sf=np.array(src['polys']);suv=src['UV'].copy();suv[:,1]=1-suv[:,1]
  # Compare per-corner geometry/UV multisets; import may split or merge vertices and reorder by material.
  a=np.c_[v[ix.reshape(-1)],uv[ix.reshape(-1)]];b=np.c_[sv[sf.reshape(-1)],suv]
  def sorted_rows(x):return x[np.lexsort(tuple(np.round(x[:,i],3) for i in reversed(range(x.shape[1]))))]
  a=sorted_rows(a);b=sorted_rows(b);err=float(abs(a-b).max());assert err<.001,(name,err)
  t=v[ix];cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);dot=(cross[:,None,:]*ns[ix]).sum(2)
  # UE native indices are clockwise viewed from the outside (also confirmed against accepted Review381).
  assert dot.max()<1e-5,(name,float(dot.max()))
  rows.append(dict(mesh=name,maxCornerPositionOrUvError=err,maxClockwiseWindingNormalDot=float(dot.max()),triangles=len(ix)))
(OUT/'geometry.json').write_text(json.dumps(dict(passed=True,checks=rows,scope='Imported vertices/UV/winding; no gameplay or GPU claim'),indent=2),'utf8')
print('Native geometry matches all 12 authored LODs')
