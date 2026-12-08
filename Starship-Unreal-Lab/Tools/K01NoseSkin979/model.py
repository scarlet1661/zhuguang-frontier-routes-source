"""Form the upper nose skin and the graphite undertray as a shared longitudinal surface."""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01NoseReturn978.model import Flank, area, axes, ease, ev, f, fx, key

out = ev / here.name / "model"
source_dir = ev / "K01NoseReturn978/model"
station_x = [850,855,875,898,918,924,953,986,1012,1035,1049,1055]
previous_top = [-25,-18,12,46,70,72,63,52,43,35,30,27]
previous_fold = [-29,-29.5,-29,-27,-24,-22,-18,-14,-8,-1,5,9]

def unique_stations(ids, x):
    ids=ids[np.argsort(x[ids])]
    assert len(set(x[ids]))==len(ids)
    return ids

def unit(v):
    return v / np.linalg.norm(v,axis=-1,keepdims=True)

def normal_on_strip(points, side, dz):
    slope=np.gradient(points[:,1],points[:,0])-dz*np.gradient(points[:,2],points[:,0])
    return unit(np.column_stack((-side*slope, np.full(len(points),side), -side*dz)))

def fit(xyz,tri,normal,mat,row):
    stock_count=row["originalTriangles"]
    original=f.batch_models(ev/"K01NoseSkid976/model"/row["fbx"],{key})[key]
    reference=original["V"]*axes
    x,_,z=reference.T
    top=np.interp(x,station_x,previous_top)
    bend=np.interp(x,station_x,previous_fold)
    target=xyz.copy()
    normals=normal.copy()
    slots=mat.copy()
    witnesses=[]
    checks=[]
    for side,shoe in zip((-1,1),row["shoes"],strict=True):
        faces=np.arange(shoe["first"],shoe["first"]+shoe["triangles"])
        verts=np.unique(tri[faces])
        cast=Flank(xyz[tri[:stock_count]],side,z_range=(-58,105))
        upper, joint, fold=[unique_stations(verts[np.abs(z[verts]-h[verts])<.001],x)
                            for h in (top,top-1.5,bend)]
        assert np.array_equal(x[upper],x[joint]) and np.array_equal(x[joint],x[fold])
        xx=x[upper]
        for i,(u,j,b) in enumerate(zip(upper,joint,fold)):
            xx_i=xx[i]
            # Match the cream casting just above its original finish line.
            # Run the material boundary down the aft rub rail and into the nose cap.
            w=ease(850,880,xx_i)*(1-ease(1047,1055,xx_i))
            paint_edge=np.interp(xx_i,[850,875,880,898,905,915,920,924,928,944,980,1020,1035,1055],
                             [9.2,9.2,13.4,42.2,52.4,65.9,72.2,76.2,76.,72.,60.5,47.2,41.8,35.8])
            za=max(xyz[u,2]+1.2,paint_edge+3.0)
            # The joint picks up the existing rub rail at the back, rounds
            # the shoulder and converges on the nose light without turning up.
            runs=[850,860,870,878,886,898,908,916,923,928,953,986,1012,1035,1049,1055]
            heights=[9.2,9.2,9.5,11.0,18.5,34.,47.,54.,57.,56.3,48.,43.5,40.5,38.3,36.7,35.8]
            zb=sum(v*np.interp(xx_i+offset,runs,heights) for offset,v in
                   ((-2,.125),(-1,.20),(0,.35),(1,.20),(2,.125)))
            za=max(za,zb+3.0)
            ya=cast.at(xx_i,za)-.24
            # Taper out at the two original intersections with the shell.
            yb=cast.at(xx_i,zb)+.50
            for t in np.linspace(0,.94,17):
                zs=zb+(xyz[b,2]-zb)*t
                yb=max(yb,(cast.at(xx_i,zs)+.5-t*side*xyz[b,1])/(1-t))
            yb=min(yb,max(side*xyz[j,1]+.20,cast.at(xx_i,zb)+.50))
            target[u,1:]=[side*ya,za]
            join_fade=ease(850,856,xx_i)*(1-ease(1053.5,1055,xx_i))
            target[j,1:]=[side*((1-join_fade)*(cast.at(xx_i,zb)-.35)+join_fade*yb),zb]
            if abs(xx_i-953)<.001:
                witnesses.append(target[j].tolist())
                checks.append(dict(side=side,station=float(xx_i),oldUpperEdgeCm=float(np.linalg.norm(xyz[u]-xyz[j])),
                              newTransitionCm=float(np.linalg.norm(target[u]-target[j])),
                              oldLipWidthCm=side*(xyz[j,1]-xyz[u,1]),
                              afterSkinSlope=float((side*target[j,1]-side*target[u,1])/(za-zb))))
        # Carry the attachment sockets with the face. Preserve depth of the head
        # and the diameter, measured in the same longitudinal section.
        strip_verts=np.setdiff1d(verts,np.r_[upper,joint,fold])
        fil=strip_verts[z[strip_verts]>bend[strip_verts]+.01]
        for idx in fil:
            x0=x[idx]
            interp=lambda vals:np.interp(x0,xx,vals)
            # Translate the screw as one piece, using the centre of its own pocket.
            pocket=.49 if x0<900 else .79
            def surface(points,zz):
                t=(zz-interp(points[fold,2]))/(interp(points[joint,2])-interp(points[fold,2]))
                return interp(points[fold,1])*(1-t)+interp(points[joint,1])*t
            target[idx,2]=xyz[idx,2]+pocket*interp(target[joint,2]-xyz[joint,2])
            target[idx,1]+=surface(target,target[idx,2])-surface(xyz,xyz[idx,2])
        vu=np.isin(tri[faces],upper)
        vj=np.isin(tri[faces],joint)
        top_faces=faces[(vu|vj).all(1)]
        slots[top_faces]=row["slots"].index("K01_Ivory")
        main_faces=faces[np.isin(tri[faces],np.r_[upper,joint,fold,fil]).all(1)]
        # At the colour break both finishes have exactly the same vertices and normals.
        # Blend from the ivory stock's tangent to the graphite belly's tangent.
        p0,p1,p2=target[upper],target[joint],target[fold]
        # Dress the underlying casting into the same section. Its outer surface
        # meets the upper edge, then falls behind the shared two-finish skin.
        stock_ids=np.unique(tri[:stock_count])
        sx,sy,sz=xyz[stock_ids].T
        za=np.interp(sx,xx,p0[:,2])
        zb=np.interp(sx,xx,p1[:,2])
        depth=(za-sz)/(za-zb)
        nearby=(sx>851)&(sx<1054)&(depth>-.40)&(depth<1.75)&(sy*side>145)
        ids=stock_ids[nearby]
        t=depth[nearby]
        xq=sx[nearby]
        wall=np.interp(xq,xx,side*p0[:,1])*(1-t)+np.interp(xq,xx,side*p1[:,1])*t
        d=np.clip(t-1,0,1)
        wall=np.where(t<=1,wall,np.interp(xq,xx,side*p1[:,1])-
                      d*(za[nearby]-zb[nearby])*np.interp(xq,xx,side*(p1[:,1]-p2[:,1])/(p1[:,2]-p2[:,2])))
        # Preserve the approach slope in the paint above the join and fade at
        # both ends to avoid a new ridge where this region meets the rub rail.
        weight=ease(851,866,xq)*(1-ease(1052,1054,xq))*ease(-.40,0,t)*(1-ease(1.3,1.75,t))
        allowance=.30-.95*ease(0,.33,t)
        envelope=np.array([cast.at(px,pz) for px,pz in zip(xq,sz[nearby])])
        relief=np.maximum(0,envelope-wall-allowance)
        behind=envelope-xyz[ids,1]*side
        target[ids,1]-=side*relief*weight*(1-ease(5,20,behind))
        top_dz=(p1[:,1]-p0[:,1])/(p1[:,2]-p0[:,2])
        lower_dz=(p2[:,1]-p1[:,1])/(p2[:,2]-p1[:,2])
        stock_dz=np.array([side*(cast.at(x0,z0+.45)-cast.at(x0,z0-.45))/.90
                            for x0,_,z0 in p0])
        ns=[normal_on_strip(ring,side,slope) for ring,slope in
            ((p0,stock_dz),(p1,(top_dz+lower_dz)*.5),(p2,lower_dz))]
        for face in main_faces:
            cs=tri[face]
            if mat[face]!=row["slots"].index("K01_Graphite"):
                # Screw body and bottom retain their local shading.
                continue
            values=[]
            for idx in cs:
                t=np.searchsorted(xx,x[idx])
                if idx in upper:
                    values.append(ns[0][t])
                elif idx in joint:
                    values.append(ns[1][t])
                elif idx in fold:
                    values.append(ns[2][t])
                else:
                    mix=(target[idx,2]-np.interp(x[idx],xx,p2[:,2]))/(np.interp(x[idx],xx,p1[:,2]-p2[:,2]))
                    v=[np.interp(x[idx],xx,n1)*mix+np.interp(x[idx],xx,n2)*(1-mix)
                       for n1,n2 in zip(ns[1].T,ns[2].T)]
                    values.append(unit(np.array(v)))
            normals[face]=values
        assert len(top_faces)==2*(len(xx)-1)
        assert all(np.isfinite(normals[main_faces]).ravel())
        assert np.array_equal(xyz[fold],target[fold])
    base_tri=tri[:stock_count]
    modified=np.any(np.abs(target[base_tri]-xyz[base_tri])>1e-7,axis=(1,2))
    old_n=unit(area(xyz[base_tri[modified]]))
    new_n=unit(area(target[base_tri[modified]]))
    roll=np.cross(old_n,new_n)[:,None,:]
    cos=np.sum(old_n*new_n,axis=1)[:,None,None]
    ns=normal[:stock_count][modified]
    normals[np.flatnonzero(modified)]=unit(ns+np.cross(roll,ns)+np.cross(roll,np.cross(roll,ns))/(1+cos))
    return target,normals,slots,witnesses,checks

def main():
    row=json.loads((source_dir/"manifest.json").read_bytes())["parts"][key]
    source=source_dir/row["fbx"]
    assert hashlib.sha256(source.read_bytes()).hexdigest()==row["sha256"]
    m=f.batch_models(source,{key})[key]
    tri=m["corners"].reshape(-1,3)
    xyz=m["V"]*axes
    normal=m["N"].reshape(-1,3,3)*[1,-1,1]
    target,normals,slots,witnesses,checks=fit(xyz,tri,normal,m["mat"],row)
    moved=(np.abs(target-xyz)>1e-7).any(1)
    changed=moved[tri].any(1)
    a0,a1=area(xyz[tri[changed]]),area(target[tri[changed]])
    # The foremost skin is a graph over X/Z. Its signed projected area must
    # stay oriented, even when the old near-horizontal lip turns over 90 degrees.
    assert np.all(a0[:,1]*a1[:,1]>=-1e-9) and np.all(np.linalg.norm(a1,axis=1)>1e-8)
    assert np.any(changed[:row["originalTriangles"]])
    doc=fx.read(source)
    g=next(n for n in doc["top"] if n.name=="Objects").one("Geometry")
    coords=m["V"].copy()
    coords[moved]=target[moved]/axes
    g.one("Vertices").props[0]=fx.array("d",coords.ravel())
    g.one("LayerElementMaterial").one("Materials").props[0]=fx.array("i",slots)
    layer=g.one("LayerElementNormal")
    old=fx.value(layer.one("Normals").props[0]).reshape(-1,3)
    indexes=fx.value(layer.one("NormalsIndex").props[0]).copy()
    changed_n=np.any(np.abs(normals-normal)>1e-10,axis=-1).ravel()
    extra,ind=np.unique((normals*[1,-1,1]).reshape(-1,3)[changed_n],axis=0,return_inverse=True)
    indexes[changed_n]=len(old)+ind
    layer.one("NormalsIndex").props[0]=fx.array("i",indexes)
    layer.one("Normals").props[0]=fx.array("d",np.r_[old,extra].ravel())
    out.mkdir(parents=True,exist_ok=True)
    dest=out/row["fbx"]
    dest.write_bytes(fx.write_bytes(doc))
    imported=f.batch_models(dest,{key})[key]
    assert np.array_equal(imported["slots"],m["slots"]) and np.array_equal(imported["corners"],m["corners"])
    assert np.array_equal(imported["V"][~moved],m["V"][~moved]) and np.array_equal(imported["mat"],slots)
    assert all(np.array_equal(imported["UV"][k],v) for k,v in m["UV"].items())
    assert np.array_equal(imported["N"][~changed_n],m["N"][~changed_n])
    assert np.allclose(imported["V"]*axes,target,atol=.00001)
    result=dict(row,baseSha256=row["sha256"],sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
                importWitnessesLocalCm=witnesses+row["orientationWitnessesLocalCm"][:1],
                sectionTriangles={s:int((slots==i).sum()) for i,s in enumerate(row["slots"])},
                upperTransitions=checks,formedVertices=int(moved.sum()))
    (out/"manifest.json").write_text(json.dumps({"parts":{key:result}},indent=2))
    print(checks)

if __name__=="__main__":
    main()
