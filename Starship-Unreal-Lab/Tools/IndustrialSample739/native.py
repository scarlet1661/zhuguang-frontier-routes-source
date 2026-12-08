"""Import the frozen FBX in the artwork host and measure it after station placement."""
from pathlib import Path

exec((Path(__file__).parents[1]/'Review496/assets.py').read_text('utf8').split('binding=read(')[0])
package = W/'candidate-sample-cassette-p0'
binding = read(package/'data/binding.json')
mount = binding['mount']
folder, name = mount['asset'].rsplit('/', 1)
slots = {row['slot']: row['material'] for row in binding['slots']}
mesh = import_mesh(package/binding['fbx']['file'], folder, name, slots)
triangles, points, _ = geometry(mesh)
assert triangles == binding['fbx']['triangles'], triangles
assert sub.get_lod_count(mesh) == 1 and sub.get_num_uv_channels(mesh, 0) == 1

x, y, z = mount['locationUeCm']
# StationInterior composes identity row axes with +90 degrees around its own Z.
placed = [(x-p[1], y+p[0], z+p[2]) for p in points]
bounds = [[fn(p[k] for p in placed) for k in range(3)] for fn in (min, max)]
expected = [[-405.,11182.9,-40.],[-227.,11199.9,.1]]
assert all(abs(a-b)<.03 for v,w in zip(bounds,expected) for a,b in zip(v,w)), bounds
(E/(phase+'.json')).write_text(json.dumps(dict(asset=mount['asset'], triangles=triangles,
    slots=slots, stationBoundsCm=bounds, uvChannels=1, noSimpleCollision=True),indent=2),encoding='utf8')
