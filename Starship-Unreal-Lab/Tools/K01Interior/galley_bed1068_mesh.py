"""Land the cloth increment and fix the mismatched winding between rings of the stowed dishes."""
import bpy,bmesh,sys,hashlib,json,math
from pathlib import Path
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).parent))
from fixture1064_probe import bvh,world
source=Path(bpy.data.filepath)
target=Path(sys.argv[-1])
assert target.is_absolute() and target==source.parent.with_name(source.parent.name+'68A')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
meta=json.loads((source.parent/'changes.json').read_bytes())
assert sha(source)==meta['modelSHA256']
lib=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h22-duvet-gather-r3'
assert sha(lib/'SHA256SUMS.txt')=='a631842a71b84a723077763fe872a11f209e9c5f431e2189961ddf671d325b14'
script=lib/'source/duvet_gather_r3.py'
hashes={name.strip():h for h,name in (line.split(maxsplit=1) for line in (lib/'SHA256SUMS.txt').read_text().splitlines())}
assert sha(script)==hashes['source/duvet_gather_r3.py']
sys.path.insert(0,str(script.parent))
import duvet_gather_r3
cloth=duvet_gather_r3.apply()
assert cloth['positionsAfterSHA256']==json.loads((lib/'gather.json').read_bytes())['positionsAfterSHA256']
assert not any(cloth['contactsAfter'].values())
rows={r['object']:r for r in meta['changes']}
def bounds(o):
    pts=world(o)
    rows[o.name].update(boundsMin=[min(v[i]*s for v in pts) for i,s in enumerate((1,-1,1))],
                        boundsMax=[max(v[i]*s for v in pts) for i,s in enumerate((1,-1,1))])
bounds(bpy.data.objects[cloth['object']])
prefix='H08C | Upper liner | '
name=lambda stem,i:prefix+stem+(('.%03d'%i) if i else '')
groups={}
for index in range(16):
    body=bpy.data.objects[name('stoneware',index)]
    if body.data.users>1:body.data=body.data.copy()
    mesh=body.data
    assert len(mesh.vertices)==19*72
    pts=world(body)
    x,y=[(max(p[k] for p in pts)+min(p[k] for p in pts))/2 for k in range(2)]
    def direction(p):return Vector((p.x-x,p.y-y)).normalized()
    inverse=body.matrix_world.inverted()
    # The nine inside rings ran clockwise against a counterclockwise lip.
    # Map the measured ring to the same azimuth; preserve the profile and the existing UV islands.
    for j in range(10,19):
        for i in range(72):
            a=j*72+i
            b=j*72+(-i)%72
            assert direction(pts[i]).dot(direction(pts[b]))>.99995
            mesh.vertices[a].co=inverse@pts[b]
    mesh.update()
    tree=bvh(body)
    hit=tree.ray_cast(Vector((x,y,max(p.z for p in pts)+1)),Vector((0,0,-1)),10)[0]
    assert hit is not None and max(p.z for p in pts)-hit.z>4.
    pieces=[body,bpy.data.objects[name('unglazed foot',index)],bpy.data.objects[name('slip band',2*index)],bpy.data.objects[name('slip band',2*index+1)]]
    groups.setdefault((round(x,1),round(y,1)),[]).append((min(p.z for p in pts),pieces))
nest=[]
for stack in groups.values():
    stack.sort(key=lambda row:row[0])
    for (_,lower),(_,upper) in zip(stack,stack[1:]):
        trees=[bvh(o) for o in lower]
        lift=max(p.z for p in world(lower[0]))+1
        delta=-100.
        support=None
        for o in upper:
            for v in world(o):
                for t in trees:
                    hit=t.ray_cast(Vector((v.x,v.y,lift)),Vector((0,0,-1)),10)[0]
                    if hit and hit.z-v.z>delta:
                        delta=hit.z-v.z
                        support=o.name
        assert -10.<delta<0,(upper[0].name,delta)
        shift=delta+.008
        for o in upper:o.matrix_world=Matrix.Translation((0,0,shift))@o.matrix_world
        bpy.context.view_layer.update()
        contacts=sum(len(t.overlap(bvh(o))) for t in trees for o in upper)
        assert contacts==0,(upper[0].name,contacts)
        for o in upper:bounds(o)
        nest.append(dict(upper=upper[0].name,shiftCm=shift,support=support,designClearanceCm=.008,trianglePairs=contacts))
assert len(nest)==11
target.mkdir(exist_ok=True);dest=target/'K01-HAB-galley-bed68A.blend'
assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
meta.update(model=dest.name,ticket=dest.stem,modelSHA256=sha(dest),previous=source.name,previousSHA256=sha(source),
            dishNesting=nest,duvetR3=cloth['positionsAfterSHA256'])
(target/'changes.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
(target/'duvet-r3-replay.json').write_text(json.dumps(cloth,indent=1))
print('Nested',len(nest),'adjacent pairs; supports:',[(r['support'],round(r['shiftCm'],2)) for r in nest])
