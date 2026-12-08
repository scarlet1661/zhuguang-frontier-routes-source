"""Independent geometric checks of the final GLB and the editable R7 pressure-shelf flanges."""
from collections import Counter
from pathlib import Path
import sys,json,hashlib
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"fit"))
import door_glass_clearance as models
from door_glass_clearance import EVIDENCE,SOURCE,WINDSCREENS,tree,bounds,box_distance,intersection


def coverage_at_y(tri,y):
    sect=tri[(tri[:,:,1].min(1)<=y)&(tri[:,:,1].max(1)>=y)]
    ranges=[]
    for face in sect:
        cut=[]
        for i,j in ((0,1),(1,2),(2,0)):
            p,q=face[i],face[j]
            if (p[1]<=y<q[1]) or (q[1]<=y<p[1]):
                cut.append(p[0]+(q[0]-p[0])*(y-p[1])/(q[1]-p[1]))
        if len(cut)==2:ranges.append(sorted(cut))
    merged=[]
    for lo,hi in sorted(ranges):
        if merged and lo<=merged[-1][1]+.00025:merged[-1][1]=max(hi,merged[-1][1])
        else:merged.append([lo,hi])
    return merged


def main():
    models.NATIVE=EVIDENCE.parent/("native-r7-final" if "--final" in sys.argv else "native-r7-detail")
    tags=("R7 brow","R7 air control","R7 demist")
    source={};info={}
    for rec,tri in models.candidate_triangles():
        name=rec["object"]; source[name]=tri; info[name]=rec
    from_editable="--source-rebuild" in sys.argv
    if from_editable:
        sys.path.insert(0,str(Path(__file__).parent))
        import glare_detail
        group=bpy.data.collections.get("R7 | Glare shield and demist")
        for ob in list(group.objects):
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.collections.remove(group)
        for k in list(source):
            if k.startswith(tags):del source[k]
        for ob in glare_detail.build().objects:
            mesh=ob.data
            mesh.calc_loop_triangles()
            vertices=np.array([ob.matrix_world@v.co for v in mesh.vertices])*[1,-1,1]
            source[ob.name]=vertices[np.array([t.vertices[:] for t in mesh.loop_triangles])]
    new={n:t for n,t in source.items() if n.startswith(tags)}
    ask=[r for r in json.loads((SOURCE/"import-manifest.json").read_bytes())["parts"] if r["id"] in WINDSCREENS]
    winds=models.native_triangles(ask)
    targets={n:t for n,t in source.items() if n in info and info[n]["module"].startswith("Screen ")}|winds
    exposed={};contacts={}
    for name,ts in new.items():
        b=bounds(ts);moving=tree(ts)
        protected={}
        for k,t in targets.items():
            d=box_distance(b,bounds(t))
            if d>0: protected[k]={"aabbLowerBoundCm":round(d,3),"cuts":0};continue
            other=tree(t)
            cuts=sum(bool(intersection(ts[i],t[j])) for i,j in moving.overlap(other))
            closest=min(other.find_nearest(Vector(p))[3] for p in np.unique(ts.reshape(-1,3),axis=0))
            protected[k]={"cuts":cuts,"nearestCandidateVertexCm":round(closest,3)}
        exposed[name]=protected
        mates=[]
        for k,t in source.items():
            if k==name or box_distance(b,bounds(t))>.001:continue
            pairs=moving.overlap(tree(t))
            hits=sum(bool(intersection(ts[i],t[j])) for i,j in pairs)
            if hits:mates.append({"object":k,"crossingPairs":hits})
        contacts[name]=mates
    out={}
    ribs={}
    saddle=tree(source["R7 air control | finger saddle with captured vane clip"])
    for rib in [k for k in new if "thumb serration" in k]:
        ob=bpy.data.objects[rib]
        m=np.asarray(ob.matrix_world)
        coords=(np.array([v.co for v in ob.data.vertices])@m[:3,:3].T+m[:3,3])*[1,-1,1]
        s=[]
        for p in coords[:len(coords)//3]:
            q=saddle.ray_cast(Vector((p[0],p[1],200)),Vector((0,0,-1)))
            if q[2] is not None:s.append(p[2]-q[0].z)
        ribs[rib]=[round(min(s),4),round(max(s),4)]
    leafContacts={}
    for name,t in new.items():
        if not name.startswith("R7 demist | rolled outlet flange"):continue
        # Original shelf and new rim in Blender ship centimetres for direct bounds comparison.
        suffix=int(name.rsplit(" ",1)[1])
        stage=1 if suffix < -100 else 3 if suffix>100 else 2
        shelf_name=f"Instrument joint | removable demist shelf {stage}"
        skin=source[shelf_name]*[1,-1,1]
        bvh=tree(skin)
        lip=t*[1,-1,1]
        lo,hi=(suffix,suffix+(28 if abs(suffix)>=100 else 41))
        sample_y=np.linspace(lo+.025,hi-.025,1+int((hi-lo)/.12))
        before=after=0;side_intrusions=[];fully_closed=[];uncut=[]
        for y in sample_y:
            frame=coverage_at_y(lip,y); plate=coverage_at_y(skin,y)
            if len(plate)<2:
                uncut.append(round(float(y),3));continue
            # Only the hole under this flange belongs to the comparison.
            mid=(min(l for l,_ in frame)+max(h for _,h in frame))/2
            original=next(((q[1],r[0]) for q,r in zip(plate,plate[1:]) if q[1]<=mid<=r[0]),None)
            if original is None:uncut.append(round(float(y),3));continue
            current=next(((q[1],r[0]) for q,r in zip(frame,frame[1:]) if q[1]<=mid<=r[0]),None)
            before+=original[1]-original[0]
            if current is None:
                fully_closed.append(round(float(y),3));continue
            same=(max(current[0],original[0]),min(current[1],original[1]))
            after+=max(0,same[1]-same[0])
            if min(y-lo,hi-y)>1.:side_intrusions.append((current[0]-original[0],original[1]-current[1]))
        # Outer skirt is the first seven-ring profile of the editable asset. Check
        # every skirt vertex directly against its own real pressed panel surface.
        ob=bpy.data.objects[name]
        verts=[ob.matrix_world@v.co for v in ob.data.vertices]
        skirt=verts[:len(verts)//7]
        offset=[];miss=0
        for p in skirt:
            q=bvh.ray_cast(Vector((p.x,p.y,220)),Vector((0,0,-1)))
            if q[2] is None:miss+=1
            else:offset.append(p.z-q[0].z)
        out[name]={"parent":shelf_name,"outletLengthCm":hi-lo,"crossSectionSamples":len(sample_y),
                   "crossSectionsWithoutOriginalAperture":uncut,"fullyClosedYcm":fully_closed,
                   "estimatedOpenAreaRetainedFraction":round(after/before,5) if before else None,
                   "clearWidthLossPerEdgeRangeCm":np.array([np.min(side_intrusions,0),np.max(side_intrusions,0)]).round(4).tolist() if side_intrusions else None,
                   "outerSkirt":{"vertices":len(skirt),"missingParent":miss,
                                 "signedHeightRangeCm":np.round([min(offset),max(offset)],4).tolist() if offset else None}}
        # Locate each leaf seam relative to the top of the new outer flange.
        rim=tree(lip)
        depths=[];contact_xyz=[]
        for item in contacts[name]:
            if "cambered leaf" not in item["object"]:continue
            blades=source[item["object"]]*[1,-1,1]
            other=tree(blades)
            for i,j in rim.overlap(other):
                for q in intersection(lip[i],blades[j]):
                    contact_xyz.append(q)
                    top=rim.ray_cast(Vector((q[0],q[1],220)),Vector((0,0,-1)))
                    if top[2] is not None:depths.append(top[0].z-q[2])
        leafContacts[name]=np.round([min(depths),max(depths)],4).tolist() if depths else None
        if depths:
            leaves=tree(np.concatenate([source[a["object"]]*[1,-1,1] for a in contacts[name] if "cambered leaf" in a["object"]]))
            overlap=0;bleed=[];high_at=[]
            lowhigh=bounds(lip)
            pitch=.035
            for y in np.arange(lowhigh[0,1]+pitch/2,lowhigh[1,1],pitch):
                areas=coverage_at_y(lip,y)
                for a,b in areas:
                    for x in np.arange(a+pitch/2,b,pitch):
                        point=Vector((x,y,220))
                        p=leaves.ray_cast(point,Vector((0,0,-1)))
                        if p[2] is None:continue
                        q=rim.ray_cast(point,Vector((0,0,-1)))
                        if q[2] is None:continue
                        overlap+=1;dz=p[0].z-q[0].z
                        if dz>.002:
                            bleed.append(dz);high_at.append((x,y,p[0].z))
            out[name]["leafTipsUnderFlange"]={"planSamplePitchCm":pitch,"overlappingSamples":overlap,
                "emergingSamples":len(bleed),"maxProtrusionCm":round(max(bleed),4) if bleed else 0,
                "exposedAreaEstimateCm2":round(len(bleed)*pitch*pitch,3),
                "witnessBlenderCm":list(np.round(high_at[int(np.argmax(bleed))],4)) if bleed else None}
            micro=[]
            for q in np.unique(np.round(contact_xyz,4),axis=0):
                for dx in (-.015,-.005,0,.005,.015):
                    for dy in (-.015,0,.015):
                        ray=Vector((q[0]+dx,q[1]+dy,220));down=Vector((0,0,-1))
                        a=leaves.ray_cast(ray,down);b=rim.ray_cast(ray,down)
                        if a[2] is not None and b[2] is not None:micro.append(a[0].z-b[0].z)
            out[name]["leafTipsUnderFlange"]["localEdgeProbes"]=len(micro)
            out[name]["leafTipsUnderFlange"]["localWorstProtrusionCm"]=round(max(micro),5) if micro else None
    plane=json.loads((models.NATIVE/"screen-planes.json").read_bytes())
    vtree=tree(np.concatenate(list(new.values())));on_screens={}
    eye=np.array([725,0,187.])
    for label,corners in plane.items():
        a,b,c,d=np.asarray(corners)*[1,-1,1];hits=0
        for v in np.linspace(.001,.999,33):
            for u in np.linspace(.001,.999,65):
                pt=(1-v)*((1-u)*a+u*b)+v*((1-u)*d+u*c)
                dra=pt-eye
                hits+=int(vtree.ray_cast(Vector(eye),Vector(dra/np.linalg.norm(dra)),np.linalg.norm(dra)-.001)[2] is not None)
        on_screens[label]={"obstructedSamples":hits,"testedSamples":33*65}
    # Cast through every projected front/side pane, also outside the neutral
    # 76 degree camera, using its true 1920 px angular sampling rate.
    f=960/np.tan(np.radians(38))
    oldtree=None
    optical={}
    for name,t in winds.items():
        p=t.reshape(-1,3)-eye
        minx=p[:,0].min()
        if minx<=0:
            raise ValueError(f"Glazing {name} crosses behind neutral pilot")
        uv=p[:,1:]/p[:,0,None]*f
        uvlo=uv.min(0).astype(int)-1;uvhi=uv.max(0).astype(int)+1
        g=tree(t); raw=blocked=clear=hitglass=0
        for v in range(int(uvlo[1]),int(uvhi[1])+1,4):
            for u in range(int(uvlo[0]),int(uvhi[0])+1,4):
                direction=Vector((1,u/f,v/f)).normalized()
                h=g.ray_cast(Vector(eye),direction)
                if h[2] is None:continue
                hitglass+=1
                n=vtree.ray_cast(Vector(eye),direction,h[3]-.001)
                if n[2] is None:continue
                raw+=1
                if oldtree is None:
                    frameids={"part_01838","part_01839","part_02460","part_02462"}
                    manifest=json.loads((SOURCE/"import-manifest.json").read_bytes())["parts"]
                    frames=models.native_triangles([r for r in manifest if r["id"] in frameids])
                    # Only unchanged R6 art and the retained original frames may
                    # prove a sightline was already obstructed on the old ship.
                    pieces=[t for n,t in source.items() if not n.startswith("R7")
                            and t[:,:,2].max()>120 and t[:,:,0].max()>eye[0]]
                    pieces.extend(frames.values())
                    oldtree=tree(np.concatenate(pieces))
                if oldtree.ray_cast(Vector(eye),direction,h[3]-.001)[2] is None:
                    clear+=1
                else:blocked+=1
        optical[name]={"glazingSamples":hitglass,"addedMetalAheadOfPane":raw,
                       "alreadyBehindOldShipGeometry":blocked,"newlyBlockedGlazingSamples":clear}
    result={"editable":bpy.data.filepath,"openings":out,"actualContacts":contacts,"protectedSurfaces":exposed,
            "thumbRibBaseVersusSaddleTopCm":ribs,"leafContactDepthBelowFlangeTopCm":leafContacts,
            "driverViewToLCD":on_screens,"pilotViewThroughGlassAt4px":optical}
    with (models.NATIVE/"K01-helm.glb").open("rb") as f:result["glbSha256"]=hashlib.file_digest(f,"sha256").hexdigest()
    directory=EVIDENCE.parent/"craft";directory.mkdir(exist_ok=True)
    result["comparisonSource"]="edited Blender geometry plus unchanged GLB" if from_editable else "native GLB"
    filename=("centre-openings-editable-check.json" if from_editable else
              "centre-openings-final-check.json" if "--final" in sys.argv else "centre-openings-check.json")
    (directory/filename).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({"apertures":out,"physicalContact":contacts},ensure_ascii=False),flush=True)


if __name__=="__main__":main()
