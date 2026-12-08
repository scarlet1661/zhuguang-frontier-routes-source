"""Only the two new private counters; compare the installed Station434 mesh."""
from pathlib import Path
exec((Path(__file__).parents[1]/'Review496/assets.py').read_text('utf8').split('binding=read(')[0])
P=W/'candidate-counter-material-p0';rows={}
for name,row in read(P/'data/bindings.json')['pieces'].items():
    slots={x['slot']:'/Game/Industrial495/Materials/'+x['material'] for x in row['slots']}
    mesh=import_mesh(P/row['fbx'],'/Game/Industrial495/Interior',name,slots)
    old=load('/Game/Station434/Meshes/'+name.replace('W06I','W05'))
    referenceSlots={s:str(old.get_material(i).get_path_name()).split('.')[0] for i,s in enumerate(slots)}
    reference=import_mesh(L.parent/row['source'],'/Game/Industrial497Reference',name.replace('W06I','W05'),referenceSlots)
    g=geometry(mesh);before=geometry(reference);installed=geometry(old)
    assert g[0]==before[0] and g[2]==before[2],(name,'differs from contracted P1 geometry/normals/sections')
    assert sub.get_num_uv_channels(mesh,0)==sub.get_num_uv_channels(reference,0)
    def bounds(points):return [[min(v[a] for v in points) for a in range(3)],[max(v[a] for v in points) for a in range(3)]]
    nb,ob=bounds(g[1]),bounds(installed[1])
    assert max(abs(a-b) for av,bv in zip(nb,ob) for a,b in zip(av,bv))<.01,(name,'installed envelope changed',nb,ob)
    rows[name]=dict(triangles=g[0],contractP1GeometryNormalsSlotsUnchanged=True,uvChannels=sub.get_num_uv_channels(mesh,0),newCollision=False,
        installedP0Triangles=installed[0],installedP0EnvelopeCm=ob,candidateEnvelopeCm=nb,installedP0GeometryIdentical=g[2]==installed[2])
(E/(phase+'.json')).write_bytes(json.dumps(dict(passed=True,meshes=rows,installed=False,gpuVerified=False)).encode())
