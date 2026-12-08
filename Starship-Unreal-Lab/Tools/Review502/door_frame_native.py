"""Read the stock wall's actual material; import and reopen the private 004."""
from pathlib import Path

exec((Path(__file__).parents[1]/'Review496/assets.py').read_text('utf8').split('binding=read(')[0])
revision = os.environ.get('WF_DOOR_FRAME_REV','p0')
package = W / ('candidate-berth-door-frame-'+revision)
spec = read(package/'data/binding.json')['newDisplay']
stock = load('/Game/Station434/Meshes/SM_W05_Spine_Walls')
slot, = stock.static_materials
assert str(slot.material_slot_name) == spec['slots'][0]['fbxSlot']
material = stock.get_material(0).get_path_name().split('.')[0]
mesh = import_mesh(package/spec['fbx'], '/Game/Industrial495/Interior', 'SM_W06I_SpineWallsFrame'+('R1' if revision=='p1' else ''),
                   {str(slot.material_slot_name): material})
count, points, _ = geometry(mesh)
assert count == spec['triangles'] and sub.get_num_uv_channels(mesh, 0) == sub.get_num_uv_channels(stock, 0)
# The open passage extends below local Z 300.5, between the two jambs.
# Check whole native triangles against that prism (a straddling top/side triangle
# can violate the aperture even if all three vertices are clear).
def clip(poly, axis, sign, value):
    result = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = sign*(a[axis]-value), sign*(b[axis]-value)
        if da >= 0:
            result.append(a)
        if (da < 0) != (db < 0):
            result.append(tuple(x+(y-x)*da/(da-db) for x,y in zip(a,b)))
    return result

vs, ix, *_ = u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, 0)
for i in range(0,len(ix),3):
    poly = [(vs[j].x, vs[j].y, vs[j].z) for j in ix[i:i+3]]
    # Row origin Y=9450. Limit the prism to the new near doorway at
    # station Y=9885..9908, including 5 cm of corridor on each side.
    for axis, sign, value in ((1,1,424),(1,-1,463),(0,1,-199.99),(0,-1,199.99),(2,-1,300.49),(2,1,.01)):
        poly = clip(poly,axis,sign,value)
    assert not poly,(i//3,poly)
report = dict(asset=mesh.get_path_name().split('.')[0], triangles=count, material=material,
              uvChannels=sub.get_num_uv_channels(mesh,0), checkedClearanceCm=[400,300.5],
              apertureTriangleIntersections=0, clearanceToleranceCm=.01, noSimpleCollision=True)
(E/(phase+'.json')).write_bytes(json.dumps(report).encode())
