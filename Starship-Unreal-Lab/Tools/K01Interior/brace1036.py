"""Inspect contact continuity in the static brace assembly, not a kinematic solver."""
import bpy,sys,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
dest=Path(sys.argv[-1])
data=json.loads(dest.with_name('changes.json').read_bytes())
assert {'part_01360','part_01361'}<=set(data['retire'])
def build(r):
    ob=bpy.data.objects[r['object']]
    m=ob.data;m.calc_loop_triangles()
    return BVHTree.FromPolygons([ob.matrix_world@v.co for v in m.vertices],[t.vertices[:] for t in m.loop_triangles],all_triangles=True)
def label(r):return r['object'].split(' | ')[-1].split('.')[0]
seq=['stud plate','folded ear','pivot cheek','clevis pin','rod eye','swivel ferrule','brace','swivel ferrule','rod eye','clevis pin','pivot cheek','folded ear','socket pad']
out={}
for station in [185,274]:
    rows=[r for r in data['changes'] if r['zone']=='Dining' and abs((r['boundsMin'][0]+r['boundsMax'][0])/2-station)<7 and label(r) in seq]
    meshes={r['object']:build(r) for r in rows}
    def chain(path):
        if len(path)==len(seq):return path
        for r in rows:
            key=r['object']
            if key in path or label(r)!=seq[len(path)]:continue
            if path and not meshes[key].overlap(meshes[path[-1]]):continue
            found=chain(path+[key])
            if found:return found
    out[str(station)]=chain([])
    print(station,out[str(station)])
    assert out[str(station)],'broken support'
dest.write_text(json.dumps(out,indent=2))
