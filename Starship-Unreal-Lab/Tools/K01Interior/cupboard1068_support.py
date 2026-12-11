"""Check whether the upper cabinet's nested stoneware actually rests on the bowl below."""
import json,math,sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from fixture1064_probe import bvh,world
prefix='H08C | Upper liner | '
bodies=sorted((o for o in bpy.data.objects if o.name.startswith(prefix+'stoneware')), key=lambda o:o.name)
assert len(bodies)==16
groups={}
for body in bodies:
    pts=world(body)
    mid=[(min(p[i] for p in pts)+max(p[i] for p in pts))*.5 for i in range(3)]
    key=tuple(round(n,1) for n in mid[:2]);groups.setdefault(key,[]).append((mid[2],body))
report=[]
for xy,stack in groups.items():
    stack.sort(key=lambda x:x[0])
    for (_,lower),(_,upper) in zip(stack,stack[1:]):
        suffix=upper.name.removeprefix(prefix+'stoneware')
        foot=bpy.data.objects[prefix+'unglazed foot'+suffix]
        cup,ring=bvh(lower),bvh(foot)
        foot_points=world(foot)
        zmin=min(p.z for p in foot_points)
        bottom=[p for p in foot_points if p.z<zmin+.008]
        gaps=[]
        for point in bottom:
            # Start below this physical foot and above the shelf; hit the exposed inside of the lower bowl from above.
            hit=cup.ray_cast(Vector((point.x,point.y,zmin+8)),Vector((0,0,-1)),20)[0]
            if hit is not None:gaps.append(point.z-hit.z)
        assert gaps
        report.append(dict(lower=lower.name,upper=upper.name,rays=len(gaps),
                           footToBowlMinCm=min(gaps),footToBowlMaxCm=max(gaps),
                           bodyIntersections=len(bvh(upper).overlap(cup)),footIntersections=len(ring.overlap(cup))))
out=Path(bpy.data.filepath).parent
(out/'cupboard-stack-support.json').write_text(json.dumps(report,indent=1))
print('Stacks',list(map(len,groups.values())),'adjacent pairs',len(report))
for r in report: print(r['upper'],round(r['footToBowlMinCm'],3),round(r['footToBowlMaxCm'],3),r['bodyIntersections'],r['footIntersections'])
