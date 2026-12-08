"""Boarding-side pump B: carry the inlet casting into a strapped horizontal barrel."""
from pathlib import Path
import hashlib
import json
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

tools = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(tools), str(tools/"K01Belly968")]
from K01Nozzle832.model import build as io
from section import islands

ev = tools.parent/"Automation/Evidence"
out = ev/"K01ShoulderPump981/model"
key = "part_02488"
read = lambda path: json.loads(path.read_bytes())
unit = io.norm
forward = unit(np.array([1., -.375, 0.]))
outer = np.array([-forward[1],forward[0],0.])
up = np.array([0.,0.,1.])
start = np.array([-875.,625.32,85.])
cast, metal, rubber, amber = 7,8,4,5

def tree(tri):
    return BVHTree.FromPolygons(tri.reshape(-1,3).tolist(),
                                np.arange(tri.size//3).reshape(-1,3).tolist(),all_triangles=True)

class Pump:
    def __init__(self, surface, floor):
        self.surface, self.floor = surface, floor
        self.feet = []

    def walls(self, rows, material, cap_start=False, cap_end=False, smooth=True):
        points = np.asarray(rows)
        centres = points.mean(axis=1)
        for j,(r,s) in enumerate(zip(points,points[1:])):
            normals = unit(np.cross(np.roll(r,-1,axis=0)-np.roll(r,1,axis=0), s-r))
            n2 = unit(np.cross(np.roll(s,-1,axis=0)-np.roll(s,1,axis=0), s-r))
            if np.sum(normals*(r-centres[j]))+np.sum(n2*(s-centres[j+1])) < 0:
                normals, n2 = -normals, -n2
            for i in range(len(r)):
                k=(i+1)%len(r)
                q=np.array([r[i],r[k],s[k],s[i]])
                ns=np.array([normals[i],normals[k],n2[k],n2[i]])
                if not smooth:
                    ns=np.tile(unit(ns.sum(0)),(4,1))
                uv=np.array([[i/len(r),j],[ (i+1)/len(r),j],[(i+1)/len(r),j+1],[i/len(r),j+1]])
                self.surface.add(np.column_stack([q,ns,uv,uv]),material[j])
        for active,row,direction,mat in [(cap_start,points[0],centres[0]-centres[1],material[0]),
                                         (cap_end,points[-1],centres[-1]-centres[-2],material[-1])]:
            if active:
                normal=unit(direction)
                axes=np.argsort(np.abs(normal))[:2]
                uv=row[:,axes]/60.
                self.surface.add(np.column_stack([row,np.tile(normal,(len(row),1)),uv,uv]),mat)

    def build(self, first, back):
        # Keep the installed line's actual section vertices and the manifold seam.
        radial=first-start
        ang=np.arctan2(radial@outer,radial@forward)
        order=np.argsort(ang)
        ang=ang[order]
        first=first[order]
        def circle(pos,a,b,r):
            return pos+r*(np.cos(ang)[:,None]*a+np.sin(ang)[:,None]*b)
        rows=[first]
        mats=[]
        def add(r,m):
            rows.append(r); mats.append(m)
        for z,r,m in [(84.6,22.5,cast),(84.1,23.6,metal),(83.2,24.0,metal),(82.8,23.6,rubber),
                      (82.3,24.1,amber),(77.4,24.1,amber),(77.,23.6,rubber),(76.6,24.,metal),(76.,24.,metal)]:
            add(circle(start+(z-85)*up,forward,outer,r),m)
        R=25.2
        for t in np.linspace(.03,np.pi/2,21):
            w=t/(np.pi/2)
            radius=np.interp(t,[0,.075,.125,.25,.48,np.pi/2],[24.,23.9,22.4,21.5,20.1,15.7])
            centre=start+(76.-85)*up+R*((1-np.cos(t))*forward-np.sin(t)*up)
            add(circle(centre,np.cos(t)*forward+np.sin(t)*up,outer,radius),
                metal if t<.13 else cast)
        self.axis=start+(76.-R-85)*up
        for x,r,m in [(31,15.7,cast),(33,16.3,cast),(34,17.3,metal),(36,17.3,metal),
                     (36.7,16.,rubber),(38.4,16.,rubber),(39.,18.8,cast),(41,19.5,cast),
                     (43,20.0,cast),(47,23.5,cast),(49,24.3,cast),(54,24.3,cast),(106.5,24.3,rubber),(114,24.3,cast),
                     (117,24.15,cast),(118,23.4,cast),(118.6,23.4,metal),(119.4,23.,metal),
                     (119.8,21.5,rubber),(120.4,21.5,rubber),(120.9,22.4,cast),
                     (123,22.4,cast),(125,21.0,cast),(126.5,17.5,cast),(127,14.5,cast)]:
            add(circle(self.axis+x*forward,up,outer,r),m)
        self.walls(rows,mats,cap_end=True)
        for station in (55.5,106.5):
            self.strap(station)
        # Back-facing return meets the back wall and enters the casting away from the straps.
        ctr=self.axis+81*forward+3*up
        hit=back.ray_cast(Vector(ctr),Vector(-outer),100)[0]
        assert hit is not None
        run=float(np.dot(ctr-np.array(hit),outer))
        assert 28<run<60,run
        ports=[(21.,9.4),(23.5,9.4),(24.3,10.5),(26.6,10.5),(27.3,8.4),
               (run-2.,8.4),(run-1.4,11.),(run+.6,11.)]
        self.walls([circle(ctr-d*outer,forward,up,r) for d,r in ports],
                   [cast,cast,metal,metal,cast,cast,cast],True,True)
        return run

    def deck(self,pt):
        hit=self.floor.ray_cast(Vector([pt[0],pt[1],40.]),Vector([0.,0.,-1.]),70)[0]
        if hit is None: raise ValueError(("Missing shoulder seat",pt))
        return float(hit.z)

    def strap(self,station):
        centre=self.axis+station*forward
        # Each end of the semicircular clamp turns out to a shoe on the sloped bay floor.
        rad=24.9
        def path_end(sign):
            # Turn both shoes inward onto the level pan, clear of its rolled front lip.
            offsets=np.array([15.3,17.8,20.3,22.2,23.9,24.7,rad])
            lifts=[1.05,1.08,1.12,1.3,2.25,3.9,6.2]
            return [(sign*d,self.deck(centre+sign*d*outer)-centre[2]+z) for d,z in zip(offsets,lifts)]
        profile=path_end(1)+[(rad*np.cos(a),rad*np.sin(a)) for a in np.linspace(0,np.pi,35)]+path_end(-1)[::-1]
        profile=np.array(profile)
        tang=unit(np.gradient(profile,axis=0))
        perpendicular=np.column_stack([tang[:,1],-tang[:,0]])
        # Rounded band edges, a distinct highlight, and a consistent bearing surface.
        section=np.array([[-3.7,-.9],[3.7,-.9],[4.2,-.55],[4.2,.6],[3.65,1.05],
                          [-3.65,1.05],[-4.2,.6],[-4.2,-.55]])
        rings=[]
        for (d,h),normal in zip(profile,perpendicular):
            q=centre+outer*d+up*h
            rings.append([q+forward*w+(outer*normal[0]+up*normal[1])*n for w,n in section])
        self.walls(rings,[metal]*(len(rings)-1),True,True,False)
        for sign in (1,-1):
            # Thick cast shoe spreads the clamp load on the pan along the barrel, away from its rolled rim.
            octagon=np.array([[-11,-4],[-9,-6],[7,-6],[9,-4],[9,4],[7,6],[-9,6],[-11,4]])
            pads=[]
            for lift,scale in [(-.4,.98),(1.,1.),(4.,1.),(4.6,.93)]:
                loop=[]
                for x,y in octagon*scale:
                    point=centre+x*forward+sign*(19.8+y)*outer
                    point[2]=self.deck(point)+lift
                    loop.append(point)
                pads.append(loop)
            self.walls(pads,[cast,cast,cast],True,True,False)
            pt=centre-7.0*forward+sign*19.9*outer
            pt[2]=self.deck(pt)
            self.feet.append(pt.tolist())
            for levels,segments,mat in [([(4.25,2.95),(4.75,3.1),(5.30,3.1),(5.5,2.90)],22,cast),
                                       ([(5.3,2.45),(7.35,2.45),(7.7,2.1)],6,metal)]:
                t=np.arange(segments)*2*np.pi/segments
                ring=np.cos(t)[:,None]*forward+np.sin(t)[:,None]*outer
                self.walls([pt+h*up+r*ring for h,r in levels],[mat]*(len(levels)-1),True,True,segments>6)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    base=ev/"K01Rail973/model"
    row=read(base/"manifest.json")["parts"][key]
    source=base/row["fbx"]
    assert hashlib.sha256(source.read_bytes()).hexdigest()==row["sha256"]
    raw=io.source.batch_models(source,{key})[key]
    mesh=io.read_surface(raw,100,np.array(row["pivotCm"]))
    faces=np.asarray(mesh.faces)
    tri=faces[:,:,:3]
    groups=islands(tri)
    # Islands of the old casting, recessed face hardware and inlet shoe in this frozen file.
    cases=[1663,2094,4803,5399,5400,5447,5448,6041,6113,8489,8490,8584,8585]
    pipe=groups==1707
    assert pipe.sum()==10194 and (groups==4803).sum()==1010
    cut=pipe&(tri[:,:,2].max(1)<85.001)
    preserved=~(np.isin(groups,cases)|cut)
    assert not ((tri[pipe,:,2].min(1)<84.999)&(tri[pipe,:,2].max(1)>85.001)).any()
    # Group the ring by direction: intersections at the same longitude can have close distinct radii.
    # Source blend already has one continuous section here; reuse the actual boundary vertices.
    lower=np.unique(tri[cut].reshape(-1,3).round(5),axis=0)
    upper=np.unique(tri[pipe&~cut].reshape(-1,3).round(5),axis=0)
    boundary=np.array(sorted(set(map(tuple,lower))&set(map(tuple,upper))))
    assert 27<=len(boundary)<=60 and np.max(np.abs(boundary[:,2]-85))<.001,(len(boundary),boundary)
    support=tree(tri[preserved&~pipe])
    out.mkdir(parents=True,exist_ok=True)
    mesh.faces=list(faces[preserved])
    mesh.slots=np.array(mesh.slots)[preserved].tolist()
    count=len(mesh.faces)
    pump=Pump(mesh,support)
    run=pump.build(boundary,support)
    added=np.asarray(mesh.faces[count:])[:,:,:3]
    assert np.isfinite(added).all()
    added_tree=tree(added)
    vane=tree(tri[groups==9514])
    assert not added_tree.overlap(vane),"Interference with first cooling vane"
    io.HERE=out
    io.ASSET=row["asset"].rsplit("/Meshes/",1)[0]
    io.ORIGINS[key]=np.array(row["pivotCm"])
    new=io.register(key,mesh,row["slotAssets"],list(raw["UV"]),row["sha256"],{})
    after=io.source.batch_models(out/new["fbx"],{key})[key]
    decoded=io.read_surface(after,100,np.array(row["pivotCm"]))
    keep_new=np.asarray(decoded.faces[:count])
    assert len(decoded.faces)==len(mesh.faces)
    assert np.allclose(keep_new[:,:,:3],faces[preserved,:,:3],atol=.001)
    assert np.allclose(keep_new[:,:,6:],faces[preserved,:,6:],atol=1e-6)
    assert np.array_equal(decoded.slots[:count],mesh.slots[:count])
    assert raw["slots"]==after["slots"]
    new["orientationWitnessesLocalCm"]=(added[[23,len(added)//2,-19],0,:]-row["pivotCm"]).round(5).tolist()
    (out/"manifest.json").write_text(json.dumps({"parts":{key:new}},indent=2))
    fit=dict(keptTriangles=count,removedTriangles=int((~preserved).sum()),addedTriangles=len(added),
             inletMatchedVertices=len(boundary),frontVaneCrossings=0,mountingFeetCm=pump.feet,
             rearReturnFromAxisCm=round(run,3),rearReturnInsetCm=.6,source=row["sha256"])
    (out/"fit.json").write_text(json.dumps(fit,indent=2))
    print(fit)

if __name__=="__main__": main()
