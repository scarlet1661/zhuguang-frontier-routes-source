"""Check the original sloping liner triangle outside the real plenum aperture, on the delivered GLB."""
from pathlib import Path
import json
import sys

import numpy as np

LAB=Path(__file__).resolve().parents[2]
ART=LAB/'Automation/Evidence/K01HelmIntegration'
sys.path.insert(0,str(LAB/'Tools/K01HelmIntegration/native'))
from reimport_modules import Geometry


def triangles(revision):
    source=Geometry(ART/('native-'+revision))
    group='Stock fitting part_00124';material='Cabin | warm grey glass-reinforced trim'
    prim=source.primitives[group,material]
    ix=source.array(prim['indices']).reshape(-1,3)
    tri=source.array(prim['attributes']['POSITION'])[ix][:,:,[0,2,1]].astype(float)*100
    normals=source.array(prim['attributes']['NORMAL'])[ix].mean(axis=1)[:,[0,2,1]]
    return tri,normals


def inside(pts,tri,tol=1.e-6):
    p,q,r=tri
    uv=(pts-p)@np.linalg.inv(np.stack([q-p,r-p]))
    return (uv[:,0]>=-tol)&(uv[:,1]>=-tol)&(uv.sum(axis=1)<=1+tol)


def check(revision):
    baseline,normals=triangles('r19')
    tri=baseline[32]
    up=normals[32].astype(float);up/=np.linalg.norm(up)
    axis=np.array([1.,0,0]);v=np.cross(up,axis)
    if v[2]<0:v=-v
    axes=np.stack([axis,v],axis=1)
    o=np.array([678.1,0,118.4])
    o[1]=np.dot(tri[0]-o,up)/up[1]
    outline=(tri-o)@axes
    minx,miny=outline.min(0);maxx,maxy=outline.max(0)
    gx,gy=np.meshgrid(np.arange(minx+.125,maxx,.25),np.arange(miny+.125,maxy,.25))
    points=np.column_stack((gx.ravel(),gy.ravel()))
    points=points[inside(points,outline)]
    # Keep a small guard band immediately around the rounded opening; every other sample must have a front surface.
    delta=np.abs(points)-np.array([37.8/2-2.1,11.2/2-2.1])
    distance=np.linalg.norm(np.maximum(delta,0),axis=1)+np.minimum(np.max(delta,axis=1),0)-2.1
    points=points[distance>.08]
    tris,n=triangles(revision)
    in_plane=np.max(np.abs((tris-o)@up),axis=1)<.025
    facing=n@up>.98
    cover=(tris[in_plane&facing]-o)@axes
    covered=np.zeros(len(points),dtype=bool)
    area=0.;in_domain=[]
    for face in cover:
        if not inside(face.mean(axis=0)[None],outline)[0]:continue
        cross=np.linalg.det(np.stack((face[1]-face[0],face[2]-face[0])))
        if abs(cross)<1.e-7:continue
        area+=abs(cross)/2;in_domain.append(face)
        mask=(~covered)&np.all(points>=face.min(0)-.005,axis=1)&np.all(points<=face.max(0)+.005,axis=1)
        covered[mask]=inside(points[mask],face)
    exact_missing=np.flatnonzero(~covered)
    gaps=[]
    for i in exact_missing if in_domain else ():
        xy=points[i]
        nearest=float('inf')
        for face in in_domain:
            for a,b in zip(face,np.roll(face,1,axis=0)):
                edge=b-a
                t=np.clip(((xy-a)@edge)/max(edge@edge,1.e-20),0,1)
                nearest=min(nearest,float(np.linalg.norm(xy-(a+t*edge))))
        # Native vertices are float32 in metres. One micron is below the useful precision
        # of coordinates at x=7.5 m; count separately any exact barycentric edge ties.
        if nearest<=.0001:covered[i]=True
        if len(gaps)<8:gaps.append(dict(xyCm=xy.round(7).tolist(),distanceToEdgeCm=round(nearest,9)))
    return dict(native=revision,region='part_00124 original interior triangle 32; actual aperture excluded',
        originalAreaCm2=round(float(np.linalg.norm(np.cross(tri[1]-tri[0],tri[2]-tri[0]))/2),4),
        matchingTriangles=len(in_domain),planarVisibleAreaCm2=round(float(area),4),samples=len(points),
        holes=int((~covered).sum()),exactBarycentricMisses=len(exact_missing),edgePrecisionCm=.0001,
        edgeWitness=gaps,samplePitchCm=.25,apertureGuardCm=.08)


if __name__=='__main__':
    rev=sys.argv[1]
    report=check(rev)
    out=ART/('craft-'+rev)/'inspection/native-wall-coverage.json'
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=1),encoding='utf8')
    print(report)
    if rev=='r21' and report['holes']:raise ValueError('The retained cabin wall is still incomplete')
