"""Import and reopen the industrial counter with the original counter import settings."""
from pathlib import Path

exec((Path(__file__).parents[1]/'Review496/assets.py').read_text('utf8').split('binding=read(')[0])
package = W/'candidate-counter-handoff-slot-p0'
spec = read(package/'data/binding.json')['newDisplay']
slots = {slot['fbxSlot']: slot['material'] for slot in spec['slots']}
folder = '/Game/Industrial495/Interior'
mesh = import_mesh(package/spec['fbx'], folder, 'SM_W06I_CounterHandoff', slots)
stock = load(folder+'/SM_W06I_Counter')
new_count, points, _ = geometry(mesh)
old_count, old_points, _ = geometry(stock)
def bounds(vertices):
    return [[op(p[a] for p in vertices) for a in range(3)] for op in (min,max)]
assert (new_count,old_count) == (560,420)
assert all(abs(a-b)<.01 for u1,u2 in zip(bounds(points),bounds(old_points)) for a,b in zip(u1,u2))
assert sub.get_num_uv_channels(mesh,0)==sub.get_num_uv_channels(stock,0)
(E/(phase+'.json')).write_bytes(json.dumps(dict(passed=True,asset=mesh.get_path_name().split('.')[0],
    triangles=new_count,stockTriangles=old_count,materials=slots,boundsCm=bounds(points),
    uvChannels=sub.get_num_uv_channels(mesh,0),noSimpleCollision=True)).encode())
