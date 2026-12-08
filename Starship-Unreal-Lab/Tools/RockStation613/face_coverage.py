"""Map the real approach and berth photographs back to the mine's surface and material slots."""
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from launch_channel import folder,unpack,game
from north_drift import source_file,triangles
from drift_views import render
from views import equipment

out=folder/'face-coverage'

def run():
    out.mkdir(exist_ok=True)
    mesh=unpack(folder/'SM_W14_MotherRock.fbx')
    shell=mesh['tris'][:,:,[1,0,2]]/100
    geometry={'613 shell':shell}
    assembly=game.read(folder/'bundle/assembly.json')
    for row in assembly['pieces']:
        if row['site']!='belt_mine' or '/foundation' in row['id']:continue
        name=row['id'].split('belt_mine/')[-1]
        if name in ('006','007'):
            source=folder.parent/'rock-joint'/('Visual-'+row['asset'].split('/')[-1]+'.json')
            geometry[name]=np.asarray(game.read(source))/100
        else:geometry[name]=triangles(row,source_file(row))
    geometry['berth']=next(t for n,t,c in equipment() if n=='berth')
    n=np.cross(shell[:,1]-shell[:,0],shell[:,2]-shell[:,0])
    n/=np.linalg.norm(n,axis=1)[:,None]
    wall=(mesh['slots']==1)&(abs(n[:,2])<.7)
    records={}
    source=Path(game.read(folder.parent/'admission.json')['fbx'])
    protected=np.any(unpack(source)['vertices']!=mesh['vertices'],axis=1)
    for camera in game.read(folder/'720/captures.json')['samples']:
        name=camera['file']
        _,ids=render(geometry,camera,face_ids_for='613 shell')
        face=ids-1
        valid=ids>0
        vertical=valid&wall[face]
        mask=Image.fromarray(np.uint8(vertical)*255)
        board=Image.open(folder/'720'/name).convert('RGB')
        edge=np.asarray(mask.filter(ImageFilter.MaxFilter(3)))!=np.asarray(mask.filter(ImageFilter.MinFilter(3)))
        board.paste('#ffbe67',(0,0,1280,720),Image.fromarray(edge))
        data=dict(wallPixels=int(vertical.sum()),allCutPixels=int((valid&(mesh['slots'][face]==1)).sum()),
                  longestVerticalRun=max_vertical_run(vertical),original=game.digest(folder/'720'/name))
        if name=='approach-near.png':
            # Right-hand ledge; this rectangle is clear of ship and HUD in the reference photograph.
            x,y,X,Y=870,286,1160,436
            area=face[y:Y,x:X]
            indexes,pixels=np.unique(area[area>=0],return_counts=True)
            order=np.argsort(-pixels,kind='stable')[:10]; dominant=indexes[order]
            chosen=forecourt_scope(mesh,shell,indexes,pixels,protected)
            domain=np.isin(face,chosen)
            focus=board.copy()
            m=Image.fromarray(np.uint8(domain)*255)
            outline=np.asarray(m.filter(ImageFilter.MaxFilter(5)))!=np.asarray(m.filter(ImageFilter.MinFilter(5)))
            focus.paste('#75dfda',(0,0,1280,720),Image.fromarray(outline))
            focus.save(out/'forecourt-domain.png')
            data['forecourt']=dict(rect=[x,y,X,Y],faces=len(indexes),naturalFraction=float(np.mean(mesh['slots'][area[area>=0]]==0)),
                largest=[dict(face=int(i),pixels=int(v),centreM=shell[i].mean(0).round(2).tolist(),
                    longestEdgeM=round(float(np.max(np.linalg.norm(shell[i]-np.roll(shell[i],1,axis=0),axis=1))),2))
                    for i,v in zip(dominant,pixels[order])])
            lines=np.zeros(area.shape,bool);lines[:,1:]|=area[:,1:]!=area[:,:-1];lines[1:]|=area[1:]!=area[:-1]
            board.paste('#79d7e5',(x,y,X,Y),Image.fromarray(lines))
        records[name]=data
        board.save(out/name)
    game.write(out/'coverage.json',dict(scope='CPU surface projection with native camera, corrected cavern, local equipment and both gallery cuts. Counts are upper bounds; the ship, HUD and surrounding environment rocks are not drawn.',views=records))

def forecourt_scope(mesh,tris,indices,pixels,protected):
    idx=mesh['indices']
    # An interior area well below the launch lane, away from both silhouette and excavated floor.
    centre=tris.mean(1)
    allowed=(mesh['slots']==0)&(~protected[idx].any(1))&(centre[:,0]>265)&(centre[:,0]<340)&(centre[:,1]>-160)&(centre[:,1]<-22)&(centre[:,2]<-12)&(centre[:,2]>-108)
    at=defaultdict(list)
    for f in np.flatnonzero(allowed):
        for a,b in zip(idx[f],np.roll(idx[f],1)):
            at[tuple(sorted((int(a),int(b))))].append(int(f))
    seeds=set(int(i) for i,v in zip(indices,pixels) if allowed[i] and v>=8)
    neighbours=defaultdict(set)
    for owners in at.values():
        for f in owners:neighbours[f].update(owners)
    chosen_seed=next(int(i) for i in indices[np.argsort(-pixels)] if int(i) in seeds)
    candidates=seeds|{a for f in seeds for a in neighbours[f]}
    selected={chosen_seed};todo=[chosen_seed]
    while todo:
        extra=(neighbours[todo.pop()]&candidates)-selected
        selected.update(extra);todo.extend(extra)
    edge_counts=defaultdict(int)
    for f in selected:
        for a,b in zip(idx[f],np.roll(idx[f],1)):edge_counts[tuple(sorted((int(a),int(b))))]+=1
    boundary=sorted([list(e) for e,n in edge_counts.items() if n==1])
    ids=sorted(selected)
    pts=tris[ids]
    result=dict(source=game.digest(folder/'SM_W14_MotherRock.fbx'),zeroBasedFBXTriangleOrdinals=ids,lockedBoundaryVertexEdges=boundary,
        siteMetreBounds=[a.round(3).tolist() for a in (pts.min((0,1)),pts.max((0,1)))],
        recordedPrimaryView='720/approach-near.png',pixelsInsideAnalysisRect=int(sum(p for i,p in zip(indices,pixels) if i in selected)),
        changedLaunchVerticesInScope=int(protected[idx[ids]].sum()))
    assert boundary and not result['changedLaunchVerticesInScope']
    game.write(out/'forecourt-scope.json',result)
    return ids

def max_vertical_run(mask):
    lengths=np.zeros(mask.shape[1],int)
    longest=0
    for row in mask:
        lengths=(lengths+1)*row
        longest=max(longest,int(lengths.max()))
    return longest

if __name__=='__main__': run()
