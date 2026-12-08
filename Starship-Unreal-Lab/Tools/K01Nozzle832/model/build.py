"""Form the two concentric outlet sleeves and the four local shroud sections, in ship cm."""
from collections import Counter
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
PREV = LAB / "Tools/K01ShellMatch830/stern"
BASE = json.loads((PREV / "manifest.json").read_bytes())["parts"]["part_02484"]
IMPORTED = LAB / "Automation/Evidence/K01ShellMatch830/assets/539f2259009c/parts.json"
ORIGINS = {r["id"]: np.array(r["origin"]) for r in
           json.loads((LAB / "SourceData/import-manifest.json").read_bytes())["parts"]}
spec = importlib.util.spec_from_file_location("stern830", PREV / "build.py")
stern = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stern)
from model import Surface, export_surface, read_surface, source, norm

ASSET = "/Game/K01Nozzle832"
PREVIOUS_MAT = "/Game/K01ShellMatch830/Materials/MI_K01_"
RING_MATS = {"K01_NozzleSilver": ASSET+"/Materials/MI_K01_NozzleSilver",
             "K01_NozzleRubber": ASSET+"/Materials/MI_K01_NozzleRubber",
             "K01_Graphite": PREVIOUS_MAT+"Graphite", "K01_SkirtMetal": PREVIOUS_MAT+"SkirtMetal",
             "K01_HeatLip": "/Game/Wayfarer/Materials/Instances/MI_mat_0244"}
SILVER, SEAL, GRAPHITE, TITANIUM, HEAT = range(5)
UPPER, LOWER = stern.PAINT, stern.GRAPHITE


def sleeves(side):
    # Ordered section, from the inner mouth to the removable band and back through
    # the socket. (x, radius, material leading to next station). No end disc.
    # The bore at the old exit stays outside the original 116 cm flared rim.
    profile = [
        (-1237.5,117.2,GRAPHITE), (-1243.5,114.6,GRAPHITE), (-1255.4,128.75,HEAT),
        (-1257.8,132.8,HEAT), (-1259.2,134.2,HEAT), (-1259.1,137.7,HEAT),
        (-1257.3,139.5,HEAT), (-1251.,138.9,HEAT), (-1248.,139.1,HEAT),
        (-1247.,138.9,HEAT), (-1243.3,139.45,HEAT), (-1241.6,140.8,HEAT),
        (-1237.3,143.4,HEAT), (-1218.3,146.3,HEAT), (-1215.5,146.1,SEAL),
        (-1214.4,143.0,SEAL), (-1209.9,143.4,SEAL), (-1208.,146.7,SILVER),
        (-1203.6,149.8,SILVER), (-1185.1,153.2,TITANIUM), (-1178.7,155.1,TITANIUM),
        (-1160.,155.4,TITANIUM), (-1156.,153.2,SEAL), (-1147.,153.2,SEAL),
        (-1143.,157.6,GRAPHITE), (-1136.,160.1,GRAPHITE), (-1105.,160.6,GRAPHITE),
        (-1101.,158.6,GRAPHITE), (-1101.,151.1,GRAPHITE), (-1151.,151.1,GRAPHITE),
        (-1163.,152.3,GRAPHITE), (-1176.,152.3,GRAPHITE), (-1185.,142.1,GRAPHITE),
        (-1208.,118.0,GRAPHITE), (-1220.,117.9,GRAPHITE), (-1237.5,117.2,GRAPHITE)]
    mesh = Surface()
    count = 96
    theta = np.linspace(0,2*np.pi,count+1)
    def row(x,r):
        return np.stack(np.broadcast_arrays(x,side*(470.+r*np.cos(theta)),78.+r*np.sin(theta)),axis=1)
    # The stock HeatMetal map has an axial temper gradient and circumferential brushing.
    # Route its bronze / steel-blue / bronze transition once across the whole lip.
    heat_stations=[-1259.2,-1257.3,-1251.,-1243.3,-1237.3,-1228.,-1218.3,-1215.5]
    heat_uv=[.41,.45,.52,.65,.71,.63,.46,.42]
    for (x,r,slot),(u,s,_) in zip(profile,profile[1:]):
        a,b=row(x,r),row(u,s)
        # An axial change towards the bow is the outward sweep of the strip.
        n=norm(np.stack(np.broadcast_arrays(r-s, side*(u-x)*np.cos(theta),(u-x)*np.sin(theta)),axis=1))
        # Continuous normals around the circumference, sharp breaks only at profile stations.
        for j in range(count):
            k=j+1
            points=np.array([a[j],a[k],b[k],b[j]])
            v,w=np.interp([x,u],heat_stations,heat_uv) if slot==HEAT else (0.,1.)
            uv=np.array([[j/count,v],[k/count,v],[k/count,w],[j/count,w]])
            mesh.add(np.column_stack([points,n[[j,k,k,j]],uv,uv]),slot)
    return mesh


def saddle(mesh,side):
    # In the fitted reference the lower shoe ends below the nozzle equator.
    # Taper its outboard end forward, leaving the cylinder visible on the boarding side.
    angles=np.deg2rad([161,181,205,229,248,265,278,293,307,321,330])
    reach=np.array([0,0,0,0,0,0,0,2,6,13,20])
    radii=np.array([178,181,187,205,197,191,195,204,203,192,185])
    def ring(x,r,cut):
        return np.column_stack(np.broadcast_arrays(x+reach*cut,side*(470.+r*np.cos(angles)),78+r*np.sin(angles)))
    sections=[(-1036.,165.,0),(-1036.,radii-10.,0),(-1089.,radii,0),
              (-1164.,radii,.75),(-1184.,radii-1.3,1),(-1191.,radii-6.,1),
              (-1191.,166.,1),(-1184.,162.5,1),(-1152.,162.,.15),(-1036.,165.,0)]
    rings=[ring(x,r,c) for x,r,c in sections]
    # Chamfer the outboard terminal corner back into the supporting metal.
    # The inside edge remains fixed. Its short folded land catches a separate highlight
    # below the exposed cylinder without extending into the existing silver silhouette.
    original_outer=[ring[-1].copy() for ring in rings]
    for j,degrees in ((1,3.),(2,4.2),(3,5.0),(4,4.1),(5,3.4)):
        p=rings[j][-1]
        rad=np.hypot(side*p[1]-470.,p[2]-78.)
        angle=angles[-1]-np.radians(degrees)
        p[1:]=[side*(470.+rad*np.cos(angle)),78.+rad*np.sin(angle)]
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        for i in range(len(angles)-1):
            mid=(angles[i]+angles[i+1])*.5
            radial=np.array([0.,side*np.cos(mid),np.sin(mid)])
            normal=[1,0,0] if j==0 else [-1,0,0] if j==5 else -radial if j>=7 else radial
            if j in (4,6): normal=np.array([-1.,0,0])+(radial if j==4 else -radial)
            stern.facet(mesh,[a[i],a[i+1],b[i+1],b[i]],normal,LOWER)
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    loop=np.array([r[0] for r in rings[:-1]])
    n=np.array([0.,side*np.sin(angles[0]),-np.cos(angles[0])])
    for tri in tessellate_polygon([[Vector(p) for p in loop]]):
        stern.facet(mesh,loop[list(tri)],n,LOWER)
    top=[row[-1] for row in rings]
    split=(top[2][0]-top[0][0])/(top[8][0]-top[0][0])
    inner=np.array([top[0],top[0]+split*(top[8]-top[0]),top[8],top[7],top[6]])
    land=inner+.54*(np.array(original_outer[1:6])-inner)
    outer=np.array(top[1:6])
    n=np.array([0.,-side*np.sin(angles[-1]),np.cos(angles[-1])])
    for a,b in ((inner,land),(land,outer)):
        for i in range(4):
            stern.facet(mesh,[a[i],a[i+1],b[i+1],b[i]],n,LOWER)
    # Close the small chamfer end triangles on both radial end faces.
    for i,direction in ((0,1),(-1,-1)):
        stern.facet(mesh,[inner[i],land[i],outer[i]],[direction,0,0],LOWER)


def crown(mesh,side):
    # Preserve the shoulder-end profile. At the exit the roof and the short
    # outer fold have different aft lengths; the radial aperture has a rolled hem.
    offsets=np.array([-159.,-143.,-105.,-84.,75.,97.,127.,150.])
    heights=np.array([195.,238.,274.,285.,286.,277.,246.,196.])
    stations=[(-1189.,.91,1.,1.),(-1181.,.95,7.,.80),(-1134.,1.,21.,.36),
              (-1078.,1.04,39.,0),(-1025.,1.015,47.,0),(-982.,.97,48.,0)]
    setbacks=np.array([13.,3.,0,0,0,1.,8.,24.])
    def point(x,w,h):
        return np.stack(np.broadcast_arrays(x,side*(470.+w),h),axis=-1)
    rings=[point(x+cut*setbacks,offsets*scale,heights+dz+cut*np.array([6,2,0,0,0,0,3,11]))
           for x,scale,dz,cut in stations]
    inner=[]
    for row in rings:
        rw=side*row[:,1]-470.;rz=row[:,2]-78.;mag=np.hypot(rw,rz)
        inner.append(point(row[:,0]+1.8,rw/mag*166.8,78.+rz/mag*166.8))
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        c,d=inner[i:i+2]
        for j in range(len(offsets)-1):
            n=[0,side*(offsets[j]+offsets[j+1])/225.,1]
            for pts,normal,slot in (([a[j],a[j+1],b[j+1],b[j]],n,UPPER),
                                    ([c[j],c[j+1],d[j+1],d[j]],-np.asarray(n),LOWER)):
                stern.facet(mesh,pts,normal,slot)
        for j,s in ((0,-1),(-1,1)):
            # Light paint ends just beyond the first brake fold, above a recessed
            # charcoal return. This is a physical raised flange along the corner.
            u=a[j]+.24*(c[j]-a[j]);v=b[j]+.24*(d[j]-b[j])
            stern.facet(mesh,[a[j],b[j],v,u],[0,s*side,.2],UPPER)
            stern.facet(mesh,[u,v,d[j],c[j]],[0,s*side,-.3],LOWER)
    for i,sg in ((0,-1),(-1,1)):
        for j in range(len(offsets)-1):
            a,c=rings[i],inner[i]
            if i==-1:
                stern.facet(mesh,[a[j],a[j+1],c[j+1],c[j]],[1,0,0],UPPER)
                continue
            # Wide pale facets and a short inward folded lip visible from behind.
            base=a[j:j+2];throat=c[j:j+2]
            line=base+.74*(throat-base);fold=base+.87*(throat-base)
            fold[:,0]+=.7
            for outer,inside,slot in ((base,line,UPPER),(line,fold,UPPER),(fold,throat,LOWER)):
                stern.facet(mesh,[outer[0],outer[1],inside[1],inside[0]],[sg,0,0],slot)


def register(key,mesh,materials,uv,previous,more):
    dest=HERE/(key+".fbx");p=ORIGINS[key];slots=list(materials)
    row=export_surface(key,mesh,p,slots,uv,dest)
    reread=source.batch_models(dest,{key})[key]
    v=reread["V"]*[100.,-100.,100.]
    indices=[np.argmax(v@np.array(d)) for d in ((-.8,.93,.41),(-.47,-1,.22),(.8,.73,-.64))]
    witnesses=v[indices]
    assert reread["slots"]==slots and len(reread["UV"])==2
    row.update(part=key,fbx=dest.name,slotAssets=materials,pivotCm=p.tolist(),pivot=p.tolist(),
               uvChannels=2,asset=ASSET+"/Meshes/"+key,baseSha256=previous,
               sectionTriangles=dict(Counter(slots[s] for s in mesh.slots)),
               orientationWitnessesLocalCm=witnesses.round(5).tolist(),**more)
    return row


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    old=PREV/"part_02484.fbx"
    assert sha256(old.read_bytes()).hexdigest()==BASE["sha256"]
    data=source.batch_models(old)["part_02484"]
    stock=read_surface(data,100,ORIGINS["part_02484"])
    # The original export records contiguous zones; verify bounds against the
    # author receipt before changing individual ranges. All other corners survive.
    result=Surface();start=BASE["baseTriangles"];keep=np.ones(len(stock.faces),bool)
    covers={}
    for name,zone in BASE["zones"].items():
        end=start+zone["triangles"]
        points=np.asarray(stock.faces[start:end])[:,:,:3]
        assert np.allclose([points.min((0,1)),points.max((0,1))],zone["boundsShipCm"],atol=.002)
        if name.endswith(("Crown","Mount")):
            keep[start:end]=False
            # Keep both central mounting shoes and the existing little crown lids.
            if name.endswith("Mount"):
                # The shoe was appended as one solid at the end of the zone.
                old_zone=Surface();stern.cradle(old_zone,-1 if name.startswith("port") else 1)
                tail=old_zone.faces
                shoe_first=next(i for i,tri in enumerate(tail) if np.any(np.abs(tri[:,1])<=230.01))
                keep[start:end]=False;keep[start+shoe_first:end]=True
            else:
                # The prior inspection hatch and its rim sit on the flat central crown.
                # Refit each point to the revised longitudinal rise of this casting.
                cover=(np.max(np.abs(np.abs(points[:,:,1])-470.),axis=1)<55.0)&(points[:,:,2].min(1)>285)
                assert cover.sum()==38
                covers[name]=[tri.copy() for tri in np.asarray(stock.faces[start:end])[cover]]
                for tri in covers[name]:
                    x=tri[:,0]
                    tri[:,2]+=np.interp(x,[-1189,-1181,-1134,-1078,-1025,-982],[1,7,21,39,47,48])-np.interp(
                              x,[-1194,-1182,-1133,-1078,-1025,-982],[-2,8,21,39,47,48])
                covers[name]=list(zip(covers[name],np.array(stock.slots[start:end])[cover]))
        start=end
    assert start==len(stock.faces)
    for idx in np.flatnonzero(keep):
        result.faces.append(stock.faces[idx]);result.slots.append(stock.slots[idx])
    protected=len(result.faces)
    regions={}
    for side,name in ((-1,"port"),(1,"starboard")):
        for tool,label in ((saddle,"Mount"),(crown,"Crown")):
            begin=len(result.faces);tool(result,side)
            if label=="Crown":
                for tri,slot in covers[name+label]:
                    result.add(tri,int(slot))
            regions[name+label]=dict(firstTriangle=begin,triangles=len(result.faces)-begin)
    oldbindings=json.loads(IMPORTED.read_bytes())["part_02484"]
    assert oldbindings["sha256"]==BASE["sha256"]
    parts={"part_02484":register("part_02484",result,oldbindings["slotAssets"],list(data["UV"]),
              BASE["sha256"],dict(protectedTriangles=protected,features=regions))}
    prev_out=LAB/"Automation/Evidence/K01HullOutlet827/model"
    oldrings=json.loads((prev_out/"geometry.json").read_bytes())["parts"]
    for side,key in ((-1,"part_02475"),(1,"part_02476")):
        previous=prev_out/oldrings[key]["fbx"]
        assert sha256(previous.read_bytes()).hexdigest()==oldrings[key]["sha256"]
        parts[key]=register(key,sleeves(side),RING_MATS,["UVMap","SourceProjection"],oldrings[key]["sha256"],
                 dict(axisShipCm=[None,470.*side,78.],originalOutletPlaneXcm=-1243.,newLipPlaneXcm=-1259.2))
    manifest={"parts":parts,"units":"UE centimetres, X forward, Y starboard, Z up",
              "base":"MAIN831 assembly; MAIN830 private hull and original paired drive cores, nozzle throats and plumes",
              "outletAxisSpacingCm":940.,"collision":"NoCollision"}
    (HERE/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf8")
    print([(k,d["triangles"]) for k,d in parts.items()],flush=True)


if __name__=="__main__":
    main()
