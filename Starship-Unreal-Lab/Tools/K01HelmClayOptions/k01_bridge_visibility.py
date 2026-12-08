"""Reopen the native cabin; compare every in-frame window pixel at 1920 by 1080."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


SIZE=(1920,1080)
FRONT="Transparency | front laminated pane"
PORT="mfd-1-systems"
STARBOARD="mfd-2-nav"
ACTIVE=("K01 flight | anti-reflective protective window","K01 berth | anti-reflective protective window")


def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()


def coords(o):
    return np.array([list(o.matrix_world@v.co) for v in o.data.vertices],dtype=np.float64)


def aperture(o,eye):
    """Front optical surface. The original four-vertex pane gained two rounded faces."""
    pts=coords(o)
    if len(pts)==4:return pts
    caps=sorted(o.data.polygons,key=lambda p:p.area,reverse=True)[:2]
    if len(caps)!=2 or min(len(p.vertices) for p in caps)<4:
        raise ValueError(f'No front/back optical faces on {o.name}')
    front=min(caps,key=lambda p:np.linalg.norm(pts[list(p.vertices)].mean(axis=0)-eye))
    return pts[list(front.vertices)]


def visible_solids(scene,eye,targets):
    dg=bpy.context.evaluated_depsgraph_get()
    all_points=np.concatenate((eye.reshape(1,3),*(coords(scene.objects[name]) for name in targets)))
    lo,hi=all_points.min(axis=0)-1,all_points.max(axis=0)+1
    vs=[];fs=[];indices=[];names=[]
    for obj in scene.objects:
        if obj.hide_render or obj.type not in {"MESH","FONT","CURVE","SURFACE"}:continue
        ev=obj.evaluated_get(dg)
        bounds=np.asarray([list(ev.matrix_world@Vector(p)) for p in ev.bound_box])
        if np.any(bounds.max(axis=0)<lo) or np.any(bounds.min(axis=0)>hi):continue
        ge=ev.to_mesh()
        if ge is None:continue
        try:
            if not len(ge.polygons):continue
            ge.calc_loop_triangles()
            v=np.empty(len(ge.vertices)*3,np.float32);ge.vertices.foreach_get("co",v)
            m=np.asarray(ev.matrix_world);verts=v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
            f=np.empty(len(ge.loop_triangles)*3,np.int32);ge.loop_triangles.foreach_get("vertices",f)
            fs.extend((f.reshape(-1,3)+len(vs)).tolist());vs.extend(verts.tolist())
            indices.extend([len(names)]*len(ge.loop_triangles));names.append(obj.name)
        finally:ev.to_mesh_clear()
    return BVHTree.FromPolygons(vs,fs,all_triangles=True),np.asarray(indices),names


def projected_hits(corners,matrix,eye,tree,fids,labels):
    """Intersect half-pixel camera rays with the quadrilateral through its screen-space polygon."""
    w,h=SIZE
    clip=np.column_stack((corners,np.ones(len(corners))))@matrix.T
    if np.any(clip[:,3]<=0):raise ValueError("A target crosses the camera near plane")
    coord=clip[:,:2]/clip[:,3,None];coord=(coord+1)*np.array([w,h])*.5
    center=coord.mean(axis=0);order=np.argsort(np.arctan2(coord[:,1]-center[1],coord[:,0]-center[0]))
    poly=coord[order];c=corners[order]
    result=np.zeros((h,w),np.int16)
    xmin,ymin=np.maximum(0,np.floor(poly.min(axis=0)).astype(int))
    xmax,ymax=np.minimum([w,h],np.ceil(poly.max(axis=0)).astype(int))
    if xmin>=xmax or ymin>=ymax:return result
    normal=np.cross(c[1]-c[0],c[2]-c[0]) if len(c)==4 else np.linalg.svd(c-c.mean(axis=0),full_matrices=False)[2][-1]
    normal/=np.linalg.norm(normal)
    length=(c.mean(axis=0)-eye)@normal
    inv=np.linalg.inv(matrix);ex=Vector(eye)
    # The plate itself terminates the ray. Include the other protective windows
    # in the BVH so an overlapping display would be reported as an obstruction.
    for y0 in range(ymin,ymax,96):
        yy,xx=np.mgrid[y0:min(ymax,y0+96),xmin:xmax];x=xx+.5;y=yy+.5
        inside=np.ones_like(xx,dtype=bool)
        for a,b in zip(poly,np.roll(poly,-1,axis=0)):
            inside&=(b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0])>=-1e-8
        if not inside.any():continue
        xc,yc=x[inside],y[inside]
        ndc=np.column_stack((xc/w*2-1,yc/h*2-1,-np.ones(len(xc)),np.ones(len(xc))))
        wp=ndc@inv.T;ray=wp[:,:3]/wp[:,3,None]-eye
        ray/=np.linalg.norm(ray,axis=1)[:,None]
        distances=length/(ray@normal)
        vals=np.empty(len(distances),np.int16)
        for i,(di,limit) in enumerate(zip(ray,distances)):
            _,_,idx,_=tree.ray_cast(ex,Vector(di),float(limit-.018))
            vals[i]=1 if idx is None else 2+fids[idx]
        result[h-1-yy[inside],xx[inside]]=vals
    return result


def full_surface(corners,eye,tree,fids,labels):
    center=corners.mean(axis=0)
    if len(corners)==4:
        right=corners[1]-corners[0];right/=np.linalg.norm(right)
        normal=np.cross(right,corners[3]-corners[0]);normal/=np.linalg.norm(normal);up=np.cross(normal,right)
        order=np.argsort(np.arctan2((corners-center)@up,(corners-center)@right));q=corners[order]
    else:
        normal=np.linalg.svd(corners-center,full_matrices=False)[2][-1]
        right=np.cross(normal,[0,0,1.]);right/=np.linalg.norm(right)
        up=np.cross(normal,right)
        horizontal=(corners-center)@right;vertical=(corners-center)@up
        q=np.array([center+x*right+y*up for x,y in
                    ((horizontal.min(),vertical.min()),(horizontal.max(),vertical.min()),
                     (horizontal.max(),vertical.max()),(horizontal.min(),vertical.max()))])
    mask=[];bad=Counter();ex=Vector(eye)
    for j in range(35):
        v=(j+.5)/35
        for i in range(61):
            u=(i+.5)/61
            target=(1-v)*((1-u)*q[0]+u*q[1])+v*((1-u)*q[3]+u*q[2]);delta=target-eye
            dist=float(np.linalg.norm(delta));_,_,idx,_=tree.ray_cast(ex,Vector(delta/dist),dist-.018)
            mask.append(idx is None)
            if idx is not None:bad[labels[fids[idx]]]+=1
    return np.array(mask,dtype=bool),dict(bad)


def power_check(scene):
    result={};original=scene.get("ground_power")
    if original is None:raise RuntimeError("Native ground power control missing")
    dg=bpy.context.evaluated_depsgraph_get()
    for setting in (0,1):
        scene["ground_power"]=float(setting);scene.update_tag();bpy.context.view_layer.update()
        view={}
        for role in ("flight","berth"):
            obj=scene.objects["K01 "+role+" | LCD on recessed bonded layer"]
            m=obj.material_slots[0].material.evaluated_get(dg)
            node=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
            im=next(n.image for n in m.node_tree.nodes if n.type=="TEX_IMAGE")
            light=scene.objects["Optics | K01 "+role+" aperture"].data.evaluated_get(dg)
            glass=scene.objects["K01 "+role+" | anti-reflective protective window"]
            view[role]={"emissionStrength":round(node.inputs["Emission Strength"].default_value,5),
                        "exitanceLampEnergy":round(light.energy,4),"imagePixels":list(im.size),
                        "imagePacked":bool(im.packed_file),"glassVisible":not glass.hide_render}
        lamp=scene.objects.get("K01 selector reading lamp")
        if lamp is not None:
            diffuser=scene.objects["Bonded optics | selector lens"]
            mat=diffuser.active_material.evaluated_get(dg)
            shader=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
            view["selectorReadingLamp"]={"apertureStrength":round(shader.inputs["Emission Strength"].default_value,5),
                                        "lightingEnergy":round(lamp.data.evaluated_get(dg).energy,3)}
        result["on" if setting else "off"]=view
    scene["ground_power"]=original;scene.update_tag();bpy.context.view_layer.update()
    result["originalSetting"]=original
    return result


def flight_reference(scene,look_down,art_file):
    matrix=scene.objects['K01 flight | LCD on recessed bonded layer']
    image=next(n.image for n in matrix.material_slots[0].material.node_tree.nodes if n.type=='TEX_IMAGE')
    u,v=1232/1760,1-471/864
    uv=matrix.data.uv_layers.active.data
    corners={tuple(uv[loop.index].uv):np.array(matrix.matrix_world@matrix.data.vertices[loop.vertex_index].co)
             for loop in matrix.data.loops}
    loc=(1-u)*(1-v)*corners[(0,0)]+u*(1-v)*corners[(1,0)]+u*v*corners[(1,1)]+(1-u)*v*corners[(0,1)]
    projected=look_down@np.append(loc,1);ndc=projected[:2]/projected[3]
    packed_hash=hashlib.sha256(image.packed_file.data).hexdigest()
    return {'directorCentreInArtworkPx':[1232,471],'matrixWorldPositionCm':loc.tolist(),
            'offsetFromKeelCm':float(abs(loc[1])),
            'lookDownViewPx':[(ndc[0]+1)*SIZE[0]/2,(1-ndc[1])*SIZE[1]/2],
            'packedSHA256':packed_hash,'packedMatchesArtwork':packed_hash==sha(art_file)}


def layers(scene,role,eye,tree,fids,labels):
    lcd=scene.objects["K01 "+role+" | LCD on recessed bonded layer"]
    glass=scene.objects["K01 "+role+" | anti-reflective protective window"]
    back=coords(lcd);front=aperture(glass,eye)
    normal=np.cross(back[1]-back[0],back[3]-back[0]);normal/=np.linalg.norm(normal)
    if (eye-back.mean(axis=0))@normal<0:normal=-normal
    depth=(coords(glass)-back[0])@normal
    materials=[glass.data.materials[p.material_index] for p in sorted(glass.data.polygons,key=lambda p:p.area,reverse=True)[:2]]
    img=next(n.image for n in lcd.active_material.node_tree.nodes if n.type=='TEX_IMAGE')
    trace_counts=Counter()
    def trace(u,v):
        p=(1-u)*(1-v)*back[0]+u*(1-v)*back[1]+u*v*back[2]+(1-u)*v*back[3]
        origin=Vector(eye);direc=(Vector(p)-origin).normalized();end=Vector(p);names=[]
        for _ in range(8):
            hit,_,idx,_=tree.ray_cast(origin,direc,(end-origin).length+.025)
            if idx is None:break
            name=labels[fids[idx]]
            names.append('cover' if name==glass.name else 'matrix' if name==lcd.name else name)
            if name!=glass.name:break
            origin=hit+direc*.003
        return ' / '.join(names)
    for y in range(35):
        for x in range(61):
            trace_counts[trace((x+.5)/61,(y+.5)/35)]+=1
    shader=[]
    for mat in materials:
        nodes=mat.node_tree.nodes
        transmission=[round(n.inputs['IOR'].default_value,4) for n in nodes if n.type=='BSDF_REFRACTION']
        shader.append({'material':mat.name,'refractionIOR':transmission,
                       'transparentBranch':any(n.type=='BSDF_TRANSPARENT' for n in nodes)})
    return {'rayMethod':'Straight geometric line of sight from eye to LCD through the installed optics, without refractive pixel shift.',
            'sampleCount':2135,'opticalStackHitSequences':dict(trace_counts),'centreRay':trace(.5,.5),
            'flightDatumRay':trace(1232/1760,1-471/864) if role=='flight' else None,
            'frontToMatrixNormalCm':float(((front-back[0])@normal).mean()),
            'rearToMatrixGapCm':float(depth.min()),'opticalCoverDepthCm':float(np.ptp(depth)),
            'coverShaders':shader,'packedLCDSHA256':hashlib.sha256(img.packed_file.data).hexdigest()}


def screen_perimeter(scene,role,eye,tree,fids,labels):
    lcd=scene.objects["K01 "+role+" | LCD on recessed bonded layer"]
    glass=scene.objects["K01 "+role+" | anti-reflective protective window"]
    im=next(n.image for n in lcd.active_material.node_tree.nodes if n.type=='TEX_IMAGE')
    w,h=im.size
    xy=coords(lcd)
    visual=np.empty(w*h*4,dtype=np.float32);im.pixels.foreach_get(visual);visual=visual.reshape(h,w,4)
    bands={}
    opaque={}
    for label,rows in [('top',range(32)),('bottom',range(h-32,h))]:
        occlusion=Counter();bright=Counter();ranges={};eyevec=Vector(eye)
        for y in rows:
            v=1-(y+.5)/h
            pa=(1-v)*xy[0]+v*xy[3];pb=(1-v)*xy[1]+v*xy[2]
            for x in range(w):
                end=Vector(pa+(x+.5)/w*(pb-pa));o=eyevec;direc=(end-o).normalized()
                for _ in range(7):
                    pos,_,idx,_=tree.ray_cast(o,direc,(end-o).length+.018)
                    if idx is None:raise ValueError(f'No receiver at source pixel {role} {x},{y}')
                    name=labels[fids[idx]]
                    if name==lcd.name:break
                    if name==glass.name:o=pos+direc*.003;continue
                    occlusion[name]+=1;rr=ranges.setdefault(name,[x,y,x,y])
                    rr[0]=min(rr[0],x);rr[2]=max(rr[2],x);rr[1]=min(rr[1],y);rr[3]=max(rr[3],y)
                    if max(visual[h-1-y,x,:3])>.19:bright[name]+=1
                    break
        bands[label]={'rawTexelCentres':len(rows)*w,'reachedMatrix':len(rows)*w-sum(occlusion.values()),
                      'firstOccluder':dict(occlusion),'occluderBoundsPx':ranges,'occludedBrightTexels':dict(bright)}
    return {'role':role,'rawArtSize':[w,h],'test':'32 rows at both edges of the authored, full-bleed LCD artwork. Traverse the physical cover to the matrix. Its integral ceramic print and weather seal intentionally mask the edge. Bright pixels have at least one linear channel above 0.19.','edges':bands}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--reference",action="store_true")
    parser.add_argument("--cache",type=Path,required=True)
    parser.add_argument("--baseline",type=Path,required=True)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--flight-art",type=Path)
    parser.add_argument("--perimeter-only",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    scene=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
    cam=scene.objects["K01 normal seated view"];eye=np.array(cam.matrix_world.translation)
    m=np.array(cam.calc_matrix_camera(dg,x=SIZE[0],y=SIZE[1],scale_x=1,scale_y=1))@np.linalg.inv(np.asarray(cam.matrix_world))
    names=(FRONT,PORT,STARBOARD)+(("mfd-0-attitude",) if args.reference else ACTIVE)
    tree,indices,labels=visible_solids(scene,eye,names)
    if args.perimeter_only:
        output={r:screen_perimeter(scene,r,eye,tree,indices,labels) for r in ('flight','berth')}
        output['sourceSHA256']=sha(Path(bpy.data.filepath))
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(json.dumps(output,indent=2),encoding='utf8');return
    print("Sampling actual camera rays",SIZE,flush=True)
    masks={};grids={};report={}
    for name in names:
        corners=aperture(scene.objects[name],eye);masks[name]=projected_hits(corners,m,eye,tree,indices,labels)
        g,oc=full_surface(corners,eye,tree,indices,labels);grids[name]=g
        vals,n=np.unique(masks[name],return_counts=True)
        blockers={labels[int(v)-2]:int(count) for v,count in zip(vals,n) if v>1}
        report[name]={"projectedPixelsInFrame":int(np.sum(masks[name]!=0)),"clearProjectedPixels":int(np.sum(masks[name]==1)),
                      "projectedOccluders":blockers,"fullGlassSamples":int(g.size),"clearFullGlassSamples":int(g.sum()),"sampleOccluders":oc}
        print(name,report[name]["clearProjectedPixels"],report[name]["projectedPixelsInFrame"],flush=True)
    source=Path(bpy.data.filepath).resolve()
    if args.reference:
        args.cache.parent.mkdir(parents=True,exist_ok=True)
        np.savez_compressed(args.cache,source=str(source),sha=sha(source),eye=eye,matrix=m,camera=np.array(cam.matrix_world),
                            report=json.dumps(report),**{"clear"+k:v==1 for k,v in masks.items()},
                            **{"area"+k:v!=0 for k,v in masks.items()},**{"surface"+k:v for k,v in grids.items()})
        return
    ref=np.load(args.cache)
    if str(ref["sha"])!=sha(args.baseline):raise ValueError("Baseline changed since reference raycast")
    down=scene.objects['Pilot | original eye looking down']
    down_eye=np.asarray(down.matrix_world.translation)
    down_matrix=np.asarray(down.calc_matrix_camera(dg,x=SIZE[0],y=SIZE[1],scale_x=1,scale_y=1))@np.linalg.inv(np.asarray(down.matrix_world))
    if np.max(np.abs(down_eye-eye))>0.001:raise ValueError('The look-down instrument camera does not share the pilot eye')
    instruments={}
    for name in (PORT,STARBOARD,*ACTIVE):
        down_mask=projected_hits(aperture(scene.objects[name],eye),down_matrix,down_eye,tree,indices,labels)
        instruments[name]={'projectedPixelsInFrame':int(np.count_nonzero(down_mask)),
                           'clearProjectedPixels':int(np.sum(down_mask==1))}
    comparison={}
    for k in (FRONT,PORT,STARBOARD):
        old=ref["clear"+k];new=masks[k]==1;lost=old&~new
        lost_ids,counts=np.unique(masks[k][lost],return_counts=True)
        comparison[k]={"newlyCoveredPixels":int(lost.sum()),"newlyClearedPixels":int((new&~old).sum()),
                       "apertureMaskChangedPixels":int(((masks[k]!=0)!=ref["area"+k]).sum()),
                       "newlyCoveredBy":{labels[int(v)-2] if v>1 else "outside new projected aperture":int(cnt) for v,cnt in zip(lost_ids,counts)},
                       "fullGlassSamplesNewlyCovered":int((ref["surface"+k]&~grids[k]).sum())}
    result={"baseline":str(ref["source"]),"baselineSHA256":str(ref["sha"]),"candidate":str(source),"candidateSHA256":sha(source),
            "camera":"K01 normal seated view","cameraPixelSize":SIZE,"eyeCm":eye.tolist(),
            "cameraWorldMatrixMaxDifference":float(np.abs(np.asarray(cam.matrix_world)-ref["camera"]).max()),
            "viewProjectionMaxDifference":float(np.abs(m-ref["matrix"]).max()),
            "test":"One ray per pixel centre inside the projected polygon of the physical front surface at 1920x1080. Obstacles include evaluated render-visible meshes, text, curves and surfaces up to 0.018 cm in front of the target. Separate 61x35 grid covers the complete pane including offscreen margins.",
            "before":json.loads(str(ref["report"])),"after":report,"comparison":comparison,
            "lookDownAtInstruments":{"camera":down.name,"eyeCm":down_eye.tolist(),"surfaces":instruments},
            "flightDirectorCentreline":flight_reference(scene,down_matrix,args.flight_art or args.cache.parent.parent/'display-faces/flight.png'),
            "opticalLayers":{role:layers(scene,role,eye,tree,indices,labels) for role in ('flight','berth')},
            "displayGroundPower":power_check(scene)}
    out=args.out or source.parent/"visibility.json"
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    print("Finished",comparison,result["displayGroundPower"],flush=True)


if __name__=="__main__":main()
