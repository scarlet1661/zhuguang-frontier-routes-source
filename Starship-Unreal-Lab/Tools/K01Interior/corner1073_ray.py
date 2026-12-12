"""Trace the geometric sight lines of the two 1080p diagnostic views through the actual visible parts."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector
from collections import Counter
sys.path.insert(0,str(Path(__file__).parent))
from fixture1064_probe import bvh
from hab1072 import load
src,meta,rows=load()
trees={}
for o in bpy.context.scene.objects:
    stock=o.name.partition(' | ')[0]
    if o.type!='MESH' or (o.name not in rows and not stock.startswith('part_')) or stock in meta['retire']:continue
    box=[o.matrix_world@Vector(pt) for pt in o.bound_box]
    if max(q.z for q in box)<256 or max(abs(q.x) for q in box)<96 or min(q.y for q in box)>-297:continue
    if min(abs(q.x) for q in box)>155 and (min(q.x for q in box)>0 or max(q.x for q in box)<0):continue
    if max(q.y for q in box)<-344:continue
    trees[o.name]=bvh(o)
out={}
for s in (-1,1):
    eye=Vector((s*90,270,224))
    f=(Vector((s*118,308,274.5))-eye).normalized()
    r=Vector((-f.y,f.x,0)).normalized()
    up=f.cross(r)
    k=math.tan(math.radians(15))/960
    def hit(x,y):
        d=(f+r*((x+.5-960)*k)+up*((540-y-.5)*k)).normalized()
        d.y*=-1
        start=Vector((eye.x,-eye.y,eye.z))
        h=sorted((dist,n,pt) for n,t in trees.items() for pt,_,_,dist in [t.ray_cast(start,d,134.)] if pt is not None)
        return h[0] if h else (999,'void',Vector((0,0,0)))
    c=Counter()
    see=[]
    rays=[]
    for u in range(510,715,3):
        x=u if s<0 else 1919-u
        for y in range(205,480,3):
            dist,name,pt=hit(x,y)
            c[name]+=1
            if name.startswith('part_02259'):see.append([u,y,round(abs(pt.x),3),round(-pt.y,3)])
            if u==600 and y in (250,289,310,340,388,406,469):
                rays.append((x,y,name,tuple(round(n,3) for n in (pt.x,-pt.y,pt.z))))
    out[str(s)]=dict(firstHit=c,rays=rays,exposedByScreenQuadrant=Counter('forward' if pt[3]<307.5 else 'rear' for pt in see),
                     exposedBounds=[[min(v),max(v)] for v in zip(*see)],exposed=see[::max(len(see)//5,1)][:6])
    print(s,dict(c))
    if s<0:print(rays)
(src.parent/'jamb-rays.json').write_text(json.dumps(dict(sha256=meta['modelSHA256'],sides=out),indent=1))
