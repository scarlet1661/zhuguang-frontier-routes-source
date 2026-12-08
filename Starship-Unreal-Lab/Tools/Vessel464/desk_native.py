"""Inspect the replacement in Unreal's real desk coordinate frame."""
from pathlib import Path
exec((Path(__file__).parents[1]/'Review496/assets.py').read_text('utf8').split('binding=read(')[0])
package=A/'ART-GP-005-desk-shelter-main718/candidate-desk-shelter-p0'
port=read(L/'SourceData/SurfacePorts162/import-plan.json')['ports'][0]
desk=port['pieces'][5]
original=desk.get('priorDisplay',desk)
assert original['name']=='SM_AGP005_ServiceDesk'
stock=load(original['asset'].split('.')[0])
spec=read(package/'data/binding.json')
folder=stock.get_path_name().rsplit('/',1)[0]
slots={str(s.material_slot_name):stock.get_material(i).get_path_name().split('.')[0] for i,s in enumerate(stock.static_materials)}
assert list(slots)==desk['slots']==[s.split()[1] for s in spec['slots']]
mesh=import_mesh(package/spec['newMesh']['fbx'],folder,'SM_AGP005_ServiceDeskShelter',slots)
count,points,_=geometry(mesh)
sockets={}
for name,expected in spec['sockets'].items():
    if name=='note':continue
    socket=mesh.find_socket(name)
    assert socket and stock.find_socket(name),name
    v=socket.relative_location
    actual=[v.x,v.y,v.z]
    assert max(abs(a-b) for a,b in zip(actual,expected))<.1,(name,actual,expected)
    prior=stock.find_socket(name).relative_location
    assert max(abs(a-b) for a,b in zip(actual,(prior.x,prior.y,prior.z)))<.01,name
    sockets[name]=actual
assert count==original['triangles']+48,(count,original['triangles'])
bounds=[[fn(p[i] for p in points) for i in range(3)] for fn in (min,max)]
assert abs(bounds[0][0]+185)<.1 and abs(bounds[1][2]-256)<.1,bounds
(E/(phase+'.json')).write_bytes(json.dumps(dict(asset=mesh.get_path_name().split('.')[0],sockets=sockets,
    boundsCm=bounds,materialSlots=slots,triangles=count,simpleCollision=sub.get_simple_collision_count(mesh))).encode())
