"""Measure departures from the anchored perimeter of connected painted facets, in cm."""
from pathlib import Path
from collections import defaultdict
import sys
import numpy as np
from planes import g, f, fx, PAINT
from raking import OUT,BASE,w

def sources():
    rows={}
    for directory in [BASE,*w.f.camera.mounted_parents(BASE)]:
        if not (directory/'recipe.json').exists():continue
        recipe=g.read(directory/'recipe.json')
        for key,row in recipe.get('rows',{}).items():
            if key in rows or not isinstance(row,dict) or not all(k in row for k in ('fbx','pivotCm','sha256','slotAssets')):continue
            src=Path(row['fbx'])
            if not src.is_absolute():
                src=directory.parents[1]/'model'/src
            if src.is_file() and g.digest(src)==row['sha256']:
                rows[key]=dict(row,fbx=str(src))
    # The mounted Skin941 asset copied a specific earlier RubRail export. Later
    # exports reused the same FBX filename and altered the underside of the rail.
    mesh='part_02487'
    original=w.OUT.parent/'K01RubRail887/assets/251a6bd8f66f'
    paint=w.OUT.parent/'K01HullSkin941/assets/e464549cd9a8'
    resolved=g.read(original/'recipe.json')['rows'][mesh].copy()
    archived=original/'input'/(mesh+'.fbx')
    bindings=g.read(paint/'recipe.json')['meshes'][mesh]
    assert g.digest(archived)==resolved['sha256'] and g.digest(original/'native/K01ShellMatch830'/(mesh+'.uasset'))==bindings['source']
    resolved['fbx']=str(archived)
    rows[mesh]=resolved
    return rows

def surface(row,key):
    m=f.batch_models(Path(row['fbx']),{key})[key]
    assert np.all(m['sizes']==3)
    world=m['V']*[100,-100,100]+row['pivotCm']
    _,indices,rev=np.unique(world.round(4),axis=0,return_index=True,return_inverse=True)
    vertices=world[indices]
    tri=rev[m['corners']].reshape(-1,3)
    points=vertices[tri]
    cross=np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0])
    size=np.linalg.norm(cross,axis=1)
    normal=cross/np.maximum(1.e-12,size[:,None])
    return m,vertices,tri,normal,size,rev

def survey(key,row,angle=4):
    m,v,tri,n,size,rev=surface(row,key)
    # Physical-size and material filters omit mechanisms, recess interiors and fasteners.
    usable=np.isin(np.array(m['slots'])[m['mat']],list(PAINT)) & (size>.005)
    edges=defaultdict(list)
    faces=np.flatnonzero(usable)
    for face,(a,b,c) in zip(faces,tri[faces]):
        for i,j in ((a,b),(b,c),(c,a)):edges[min(i,j),max(i,j)].append(face)
    group=np.arange(len(n))
    def find(i):
        while group[i]!=i:
            group[i]=group[group[i]]
            i=group[i]
        return i
    cos=np.cos(np.radians(angle))
    boundary=defaultdict(list)
    for edge,rows in edges.items():
        if len(rows)==2:
            i,j=rows
            if m['mat'][i]==m['mat'][j] and n[i]@n[j]>cos:
                group[find(i)]=find(j)
                continue
        for i in rows:boundary[i].extend(edge)
    members=defaultdict(list)
    for i in faces:members[find(i)].append(i)
    output=[]
    for ls in members.values():
        if len(ls)<5:continue
        ix=np.array(ls)
        area=size[ix].sum()/2
        if area<230:continue
        bound=np.unique([x for i in ls for x in boundary.get(i,[])])
        allv=np.unique(tri[ix])
        inside=np.setdiff1d(allv,bound)
        if len(bound)<4 or not len(inside):continue
        edge=v[bound]
        centre=edge.mean(0)
        _,sing,vectors=np.linalg.svd(edge-centre,full_matrices=False)
        if sing[1]/len(bound)**.5<3:continue
        norm=vectors[-1]
        if n[ix[0]]@norm<0:norm=-norm
        distance=(v[inside]-centre)@norm
        bdist=(edge-centre)@norm
        peak=int(np.argmax(abs(distance)))
        depart=abs(distance[peak])
        boundaryMax=abs(bdist).max()
        if depart<.06 or depart>8 or boundaryMax>max(.24,.59*depart):continue
        if (n[ix]@norm).min()<.92:continue
        output.append(dict(key=key,face=int(ix[0]),faces=len(ls),area=round(area,1),boundary=round(boundaryMax,4),
            error=round(float(distance[peak]),4),point=v[inside[peak]].round(2).tolist(),centre=centre.round(2).tolist(),
            normal=norm.round(5).tolist(),span=np.ptp(v[allv],axis=0).round(2).tolist(),slot=m['slots'][m['mat'][ix[0]]],
            perimeter=bound.tolist(),inside=inside.tolist(),faceIds=list(map(int,ls))))
    return output

if __name__=='__main__':
    rows=sources()
    OUT.mkdir(parents=True,exist_ok=True)
    g.write(OUT/'source-index.json',rows)
    total=0
    for key,row in rows.items():
        exterior=key.startswith(('part_024','part_025','batch_013_part_','batch_010_part_018','SM_K01_FlushSkin'))
        if not exterior and not any(term in key.lower() for term in ('shell','hull','cowl','hatch','shroud','fair','nose','cover','skid','spine','bezel','frame','stern','roof','shoulder')):continue
        file=OUT/'survey'/(key+'.json')
        if not file.exists():
            file.parent.mkdir(exist_ok=True)
            res=survey(key,row)
            g.write(file,res)
        else:res=g.read(file)
        print(key,len(res),flush=True)
        total+=len(res)
    print('candidates',total)
