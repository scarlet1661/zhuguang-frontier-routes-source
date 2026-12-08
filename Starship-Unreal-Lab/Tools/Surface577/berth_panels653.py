"""Project K01 exterior source surfaces onto existing berth views. No game or asset writes."""
from collections import defaultdict
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw
from diagnose import L,A,module,read,write,ref

sys.path.insert(0,str(L/'Tools/Foundation574'))
from check_views import xyz,ue_basis

family=A/'ART-K01-01-exterior-refinement-v1'
out=L/'Automation/Evidence/BerthPanels653'
updated={2484:'candidate-stern-surface-p4',2463:'candidate-hood-surface-p6',2487:'candidate-port-section-p0r1',
         2478:'candidate-port-section-p0',2479:'candidate-starboard-section-p0',2488:'candidate-starboard-surface-p0'}


def surfaces():
    reader=module('panels653_fbx',family/'candidate-port-section-p0/source/k1_fbx.py')
    manifest=read(L/'SourceData/import-manifest.json')['parts']
    groups=defaultdict(dict)
    for p in manifest:
        if p['kind']!='visual':continue
        section=p['sourcePath'].split('/')[1]
        if section not in ('ExteriorP2','LandingMechanisms','DrivesP4a','HullArmor','PortDrive','StarboardDrive','BoardingPressureDoor','AirlockCollar') and 'Canopy' not in section:continue
        pid=p['id']
        src=(family/updated[int(pid[5:])]/'fbx'/(pid+'.fbx') if int(pid[5:]) in updated else L/'SourceData/FBX'/p['fbx'])
        groups[src][pid]=p
    triangles=[]; labels=[]; roles=[]; sources=[]
    for path,parts in groups.items():
        meshes=reader.batch_models(path,wanted=set(parts))
        assert set(meshes)==set(parts)
        for pid,m in meshes.items():
            p=parts[pid]; assert np.all(m['sizes']==3)
            pts=m['V']*[100,-100,100]+p['origin']
            assert np.max(np.abs(np.array([pts.min(0),pts.max(0)])-np.array([p['boundsMin'],p['boundsMax']])))<.6,pid
            faces=pts[m['corners'].reshape(-1,3)]
            triangles.append(faces); labels.extend([pid]*len(faces))
            roles.extend([m['slots'][s] for s in m['mat']])
        sources.append(ref(path))
    return np.concatenate(triangles),np.array(labels),np.array(roles),sources


def screen(tris,camera,w,h,step=3):
    basis=ue_basis(xyz(camera['rot']));eye=xyz(camera['eye'])
    coords=(tris-eye)@basis.T
    assert coords[:,:,0].min()>1
    focal=w*.5/np.tan(np.radians(camera['fov']*.5))
    x=w*.5+focal*coords[:,:,1]/coords[:,:,0];y=h*.5-focal*coords[:,:,2]/coords[:,:,0]
    lowx,highx=x.min(1),x.max(1);lowy,highy=y.min(1),y.max(1)
    inv=1/coords[:,:,0]
    ys,xs=np.arange(0,h,step),np.arange(0,w,step)
    owners=np.full((len(ys),len(xs)),-1)
    for row in range(0,len(ys),12):
        for col in range(0,len(xs),12):
            yy,xx=np.meshgrid(ys[row:row+12]+.5,xs[col:col+12]+.5,indexing='ij')
            idx=np.flatnonzero((highx>=xx.min())&(lowx<=xx.max())&(highy>=yy.min())&(lowy<=yy.max()))
            if not len(idx):continue
            px,py=xx.ravel(),yy.ravel()
            depth=np.zeros(px.shape);best=np.full(px.shape,-1)
            for group in np.array_split(idx,(len(idx)+191)//192):
                x0,x1,x2=x[group].T[:,:,None]; y0,y1,y2=y[group].T[:,:,None]
                det=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
                det[np.abs(det)<1e-10]=np.nan
                a=((y1-y2)*(px-x2)+(x2-x1)*(py-y2))/det
                b=((y2-y0)*(px-x2)+(x0-x2)*(py-y2))/det
                c=1-a-b
                dz=np.where((a>=0)&(b>=0)&(c>=0),a*inv[group,0,None]+b*inv[group,1,None]+c*inv[group,2,None],0)
                face=dz.argmax(0);z=dz[face,np.arange(len(px))]
                replace=z>depth
                depth[replace]=z[replace];best[replace]=group[face[replace]]
            owners[row:row+12,col:col+12]=best.reshape(xx.shape)
    return owners


def main():
    out.mkdir(exist_ok=True)
    tri,lab,role,inputs=surfaces()
    base=out.parent
    views=[('port',base/'Tank650/terminal/shipping/720','orbit-feet.png'),
           ('other',base/'EastHead651/720','berth-before.png')]
    result={}
    palette={'part_02484':'#65b5b1','part_02487':'#eaa74b','part_02488':'#eaa74b','part_02491':'#d85a76','part_02492':'#d85a76','part_02463':'#9d87e0'}
    for key,folder,name in views:
        f=folder/name;rec=folder/'phase-108.json'
        assert ref(f)['sha256']==read(folder/'originals.json')[name]
        cam,=[r for r in read(rec)['presentationMetrics']['samples'] if r['file']==name]
        img=Image.open(f).convert('RGB');w,h=img.size
        owners=screen(tri,cam,w,h); yy,xx=np.nonzero(owners>=0);idx=owners[yy,xx]
        counts,positions={},{}
        for p in np.unique(lab[idx]):
            take=lab[idx]==p; py,px=yy[take]*3,xx[take]*3
            counts[p]=int(take.sum())
            positions[p]=dict(box=[int(px.min()),int(py.min()),int(px.max()),int(py.max())],slots={str(s):int(np.sum(take&(role[idx]==s))) for s in set(role[idx[take]])})
        ordered=sorted(counts,key=counts.get,reverse=True)
        result[key]=dict(frame=ref(f),receipt=ref(rec),gridStep=3,surfaceSamples=len(idx),
                         parts={p:dict(samples=counts[p],**positions[p]) for p in ordered})
        board=img.copy();draw=ImageDraw.Draw(board)
        for p,color in palette.items():
            pick=lab[idx]==p
            draw.point(list(zip((xx[pick]*3).tolist(),(yy[pick]*3).tolist())),fill=color)
        board.save(out/f'{key}-surface-map.png')
        print(key,[(p,counts[p],positions[p]['box']) for p in ordered[:10]])
    write(out/'surface-map.json',dict(inputs=inputs,views=result,
        limit='CPU projection at 3 px intervals of exterior source shells incl. six replacement FBXs, canopy and rest-pose mechanisms. No actor-ID buffer, decals, cabin foreground, deployed mechanism pose, alpha test or material shading. Counts are samples within this set.'))


if __name__=='__main__':main()
