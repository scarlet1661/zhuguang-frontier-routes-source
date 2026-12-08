"""Isolated native import and reopen for the rear mine cut; units are local centimetres."""
from pathlib import Path
exec((Path(__file__).parents[1]/'Review496/assets.py').read_text('utf8').split('binding=read(')[0])
pkg=A/'ART-WORLD-11-belt-mine-worksite-v1/candidate-drift-cut-p0'
slots={'MI_W13_RockMass':'/Game/World428/RockStation614/MI_CavernNaturalPhoto',
       'MI_W11_CutFace':'/Game/World428/RockStation613/MI_CavernCut'}
name='SM_MineDriftCut717'
mesh=import_mesh(pkg/'fbx'/(name+'.fbx'),'/Game/Inspection717',name,slots)
sections=[u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i) for i in range(2)]
counts=[len(s[1])//3 for s in sections]
allv=[v for s in sections for v in s[0]]
bbox=[[fn(getattr(v,c) for v in allv) for c in 'xyz'] for fn in (min,max)]
assert counts==[60,28] and sub.get_simple_collision_count(mesh)==0
expected=read(E/'source-bounds.json')['boundsCm']
row=read(pkg/'data/binding.json')['newRow']
assert [row[key] for key in ('xAxisUe','yAxisUe','zAxisUe')]==[[1,0,0],[0,1,0],[0,0,1]]
assert row['locationUeCm']==[0,0,0] and row['scale']==1
# InitializeOuterArt appends a 90-degree yaw to the identity assembly rotation.
placed=[(-v.y,v.x,v.z) for v in allv]
site_bounds=[[fn(p[i] for p in placed) for i in range(3)] for fn in (min,max)]
assert all(abs(a-b)<.1 for p,q in zip(site_bounds,expected) for a,b in zip(p,q)),(site_bounds,expected)
(E/(phase+'.json')).write_bytes(json.dumps(dict(asset=mesh.get_path_name(),sections=counts,materialSlots=slots,
        boundsCm=bbox,siteBoundsCm=site_bounds,simpleCollision=0,uvChannels=sub.get_num_uv_channels(mesh,0))).encode())
