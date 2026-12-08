"""Fit the K-01 exterior's stationary skins to the measured neighbouring castings."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
sys.path.insert(0,str(HERE.parent))
import survey
from K01Boarding843.model import build as boarding
from Exterior748.model import norm as unit

BODY,FORE=boarding.BODY,boarding.FORWARD
io=boarding.io


def fade(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)


def tree(tri):
    return BVHTree.FromPolygons(tri.reshape(-1,3).tolist(),np.arange(len(tri)*3).reshape(-1,3).tolist(),all_triangles=True)


def data(case,key):
    p=TOOLS/case/'model'
    rec=json.loads((p/'manifest.json').read_bytes())['parts'][key]
    mesh,spec,uv,_=boarding.load_mesh(p,key,np.array(rec['pivotCm']))
    return mesh,spec,uv


def face_key(f):
    return tuple(sorted(tuple(p) for p in np.round(f[:,:3],2)))


def indices_for(current,ref,start,count):
    by_face={face_key(f):i for i,f in enumerate(current.faces)}
    return [by_face[face_key(f)] for f in ref.faces[start:start+count]]


def transport(f,warp):
    before=f[:,:3].copy()
    out=np.array([warp(p) for p in before])
    if np.max(abs(before-out))<1.e-7:
        return
    a=unit(np.cross(before[1]-before[0],before[2]-before[0]))
    b=unit(np.cross(out[1]-out[0],out[2]-out[0]))
    v=np.cross(a,b);n=f[:,3:6]
    if a@b>-.98:
        f[:,3:6]=unit(n+np.cross(v,n)+np.cross(v,np.cross(v,n))/(1.+a@b))
    f[:,:3]=out


def subdivide(f):
    # All triangles sharing an edge make the same split decision, including
    # the thin folded returns and the edges of the recessed handle.
    lengths=np.linalg.norm(f[:,:3]-np.roll(f[:,:3],-1,axis=0),axis=1)
    split=lengths>32.
    n=int(sum(split))
    if not n:
        yield f.copy()
        return
    if n==3:
        a,b,c=f
        ab,bc,ca=(a+b)/2,(b+c)/2,(c+a)/2
        tris=[[a,ab,ca],[ab,b,bc],[ca,bc,c],[ab,bc,ca]]
    else:
        k=next(i for i in range(3) if split[i] and (n==1 or split[(i+1)%3]))
        a,b,c=np.roll(f,-k,axis=0)
        ab=(a+b)/2
        if n==1:
            tris=[[a,ab,c],[ab,b,c]]
        else:
            bc=(b+c)/2
            tris=[[a,ab,c],[ab,bc,c],[ab,b,bc]]
    for t in tris:
        yield from subdivide(np.array(t))


def fair_cap(mesh,ids,side):
    # Keep the buried inboard pocket below the crown. The sleeve behind it
    # has internal ledges and fasteners which must never drive the outer sheet.
    def warp(p):
        x,y,z=p
        a=abs(y)
        reach=fade((a-372.)/52.)*fade((619.-a)/35.)
        end=np.interp(a,[315,375,416,440,500,530,604,626],
                        [-910.,-904.,-889.,-885.,-885.,-891.,-910.,-913.])
        toe=fade((x+1000.)/(end+1000.))
        crown=fade((x+1101.)/43.)*fade((a-412.)/30.)*fade((539.-a)/38.)
        # The measured original receiving surface falls from 335 to 281 cm
        # across the outer fold. Turn the tongue down into that same casting.
        depth=np.interp(a,[320,382,418,445,465,494,527,568,600,625],
                         [0.,0.,2.,-.4,-2.1,-10.2,-18.,-15.,-4.,0.])
        return p+np.array([41.*toe*reach,0.,8.1*crown*(1.-toe)+toe*reach*depth])
    patches=[]
    for i in ids:
        for f in subdivide(mesh.faces[i]):
            transport(f,warp)
            patches.append((f,mesh.slots[i]))
    return patches


def soften_fold(mesh,ids):
    # A folded sheet has a common tangent across the diagonal of each quad.
    # Average by corner angle instead of letting long diagonal faces dominate.
    arr=np.asarray(mesh.faces)[ids]
    pos=arr[:,:,:3]
    normals=unit(np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0]))
    normals*=np.where(np.sum(normals*arr[:,:,3:6].mean(1),axis=1)>0,1.,-1.)[:,None]
    refs={}
    for i,face in enumerate(pos):
        for j,p in enumerate(face):
            a,b=unit(face[(j+1)%3]-p),unit(face[(j+2)%3]-p)
            w=np.arccos(np.clip(a@b,-1.,1.))
            refs.setdefault(tuple(np.round(p,3)),[]).append((i,w))

    for i,face in enumerate(pos):
        for j,p in enumerate(face):
            nearby=refs[tuple(np.round(p,3))]
            n=sum(normals[k]*w for k,w in nearby if normals[k]@normals[i]>.855)
            mesh.faces[ids[i]][j,3:6]=unit(n)


def seated_end(p,bed,side,w):
    if w<=0:return p
    x,y,z=p
    hit=bed.ray_cast((x,side*760.,z),(0.,-side,0.),625.)[0]
    if hit is None:return p
    # Only the outermost folded faces need to turn in. Leave the embedded
    # root below the casting and finish the exposed end with a shallow lip.
    height=side*(y-hit.y)
    if height<=.55:return p
    return p-np.array([0.,side*w*min(height-.55,19.),0.])


def side_landing(mesh,base,side):
    # A thin continuous landing behind the existing two panel lips. Its width
    # follows the bottom of the inspection cheek down to the rubbing strake.
    zs=[43.,46.,49.,54.,62.,73.,84.,110.,145.,170.,182.,189.,198.,207.,217.,225.]
    edges=[]
    slot=0
    for z in zs:
        x1=np.interp(z,[43,49,63,198,225],[642,644,650,650,645])
        x2=np.interp(z,[43,50,59,181,189,203,225],[687,689,683,683,681,672,649])
        r=[]
        for t in [0.,.12,.23,.78,.94,1.]:
            x=x1+(x2-x1)*t
            h=base.ray_cast((x,side*445.,z),(0.,-side,0.),215.)[0]
            if h is None:raise ValueError(('side skin',x,z,side))
            # Fit between the two existing external edges, underlapping both.
            off=float(np.interp(t,[0,.12,.23,.78,.94,1.],[-.65,.45,1.35,1.4,.45,-.65]))
            off*=fade((225.-z)/14.)
            r.append(np.array([x,h.y+side*off,z]))
        edges.append(r)
    for a,b in zip(edges,edges[1:]):
        for j in range(len(a)-1):
            for t in [[a[j],a[j+1],b[j+1]],[a[j],b[j+1],b[j]]]:
                v=np.asarray(t);nor=unit(np.cross(v[1]-v[0],v[2]-v[0]))
                if nor[1]*side<0:nor=-nor
                uv=v[:,[0,2]]/70.
                mesh.add(np.column_stack((v,np.tile(nor,(3,1)),uv,uv)),slot)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts,piv=survey.assembly()
    def tri(k):
        m=parts[k]
        return (m['V']*[100,-100,100]+piv[k])[m['corners'][survey.fbx.triangles(m)]]
    hull,spec,uv=data('K01Boarding845',BODY)
    fore,fspec,fuv=data('K01Joints865',FORE)
    old_cowl,old_spec,_=data('K01Cowl835',BODY)
    roof,rs,_=data('K01Roof840r1',BODY)
    outgoing=set()
    caps=[]
    for side,tag,nozzle,drive in [(1,'starboard','part_02479','part_02488'),(-1,'port','part_02478','part_02487')]:
        def span(ref,table,key):
            a=table['features'][key]
            return indices_for(hull,ref,a['firstTriangle'],a['triangles'])
        ids=span(old_cowl,old_spec,tag+'Canopy')
        backing=tree(np.concatenate([tri(nozzle),tri(drive)]))
        caps+=fair_cap(hull,ids,side)
        outgoing.update(ids)
        rear=span(old_cowl,old_spec,tag+'Sill')
        for i in rear:
            transport(hull.faces[i],lambda p:seated_end(p,backing,side,fade((-962.-p[0])/53.)))
        apron=span(roof,rs,tag+' 08 continuous folded apron')
        soften_fold(hull,apron)
        sleeve=tree(np.concatenate([tri(k) for k in ('part_02482','part_02463','part_02462','part_02454','part_02464','part_02465')]))
        bay_back=tree(np.concatenate([tri(k) for k in (BODY,'part_02482','part_02463','part_02462','part_02454','part_02464','part_02465')]))
        side_landing(fore,bay_back,side)
        for f in fore.faces:
            P=f[:,:3]
            if P[:,0].max()<875. or P[:,0].min()>918. or P[:,2].min()< -1 or P[:,2].max()>48. or (side*P[:,1]).min()<236.:continue
            transport(f,lambda p:seated_end(p,sleeve,side,fade((p[0]-873.)/41.)))
    keep=[i for i in range(len(hull.faces)) if i not in outgoing]
    hull.faces=[hull.faces[i] for i in keep]+[p[0] for p in caps]
    hull.slots=[hull.slots[i] for i in keep]+[p[1] for p in caps]
    output={}
    for name,mesh,row,uvs in [(BODY,hull,spec,uv),(FORE,fore,fspec,fuv)]:
        io.HERE=HERE
        io.ASSET=row['asset'].split('/Meshes/')[0]
        io.ORIGINS[name]=np.array(row['pivotCm'])
        output[name]=io.register(name,mesh,row['slotAssets'],uvs,row['sha256'],dict(sourcePivotCm=row['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=output),indent=2),encoding='utf8')
    print([(k,v['triangles']) for k,v in output.items()])

if __name__=='__main__':main()
