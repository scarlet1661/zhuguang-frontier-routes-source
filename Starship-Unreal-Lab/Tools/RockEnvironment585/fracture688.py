"""A closed D08 fracture sample. Both surfaces use exactly the same indexed geometry."""
from collections import Counter,defaultdict
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from facet688 import LAB,ev,out,unit,load,digest,ue_basis,xyz,json


def cut(faces,normal,offset,tag):
    result=[];edges=[]
    for points,ns,which in faces:
        ds=points@normal-offset
        if max(ds)<=0:result.append((points,ns,which));continue
        if min(ds)>=0:continue
        poly=[];pn=[];ends=[]
        for j in range(3):
            k=(j+1)%3
            if ds[j]<=0:poly.append(points[j]);pn.append(ns[j])
            if (ds[j]<0)!=(ds[k]<0):
                u=ds[j]/(ds[j]-ds[k]);v=points[j]+u*(points[k]-points[j])
                poly.append(v);pn.append(unit(ns[j]+u*(ns[k]-ns[j])));ends.append(v)
        assert len(ends)==2
        edges.append(ends)
        for k in range(1,len(poly)-1):
            ix=[0,k,k+1];result.append((np.array(poly)[ix],np.array(pn)[ix],which))
    links=defaultdict(list);coords={}
    for a,b in edges:
        i,j=tuple(a.round(5)),tuple(b.round(5));links[i].append(j);links[j].append(i);coords[i]=a;coords[j]=b
    assert links and all(len(v)==2 for v in links.values())
    first=next(iter(links));loop=[first];prev=None
    while True:
        nxt=next(k for k in links[loop[-1]] if k!=prev)
        if nxt==first:break
        assert nxt not in loop;prev=loop[-1];loop.append(nxt)
    assert len(loop)==len(links)
    ring=np.array([coords[k] for k in loop]);center=ring.mean(0)
    turns=np.cross(ring-center,np.roll(ring,-1,axis=0)-center)@normal
    assert (turns>0).all() or (turns<0).all()
    if turns[0]<0:ring=ring[::-1]
    for a,b in zip(ring,np.roll(ring,-1,axis=0)):
        result.append((np.array([center,a,b]),np.tile(normal,(3,1)),tag))
    return result


def main():
    pack=ev/'Rock568/native-main/reload.json';layout=LAB/'Content/World428/Data/environment571.json'
    rows=load(layout)['instances'];target=next(r for r in rows if r['id']=='D08')
    meshes={p['asset']:p['sections'][0] for p in load(pack)['parts']}
    base=ev/'Foreground665/terminal/shipping/720';frame=base/'approach-far.png'
    cam=next(c for c in load(base/'phase-108.json')['presentationMetrics']['samples'] if c['file']==frame.name)
    assert digest(frame)==load(out/'review.json')['frameSHA']
    basis=ue_basis(xyz(cam['rotation']))@ue_basis(xyz(cam['siteRoot'].split('|')[1])).T
    eye=xyz(cam['siteCameraCm']);f=640/np.tan(np.deg2rad(cam['fov']/2))
    def transform(row):
        return np.array([[0,1,0],[-1,0,0],[0,0,1]])@np.array([row[k+'AxisUe'] for k in 'xyz'])
    def faces(row):
        m=meshes[row['asset']];ind=np.array(m['indices']).reshape(-1,3)
        tt=np.array(m['vertices'])[ind];nn=unit(np.array(m['normals'])[ind])
        flip=(np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0])*nn.mean(1)).sum(1)<0
        tt[flip]=tt[flip,::-1];nn[flip]=nn[flip,::-1]
        return [(t,n,0) for t,n in zip(tt,nn)]
    original=faces(target);t=np.concatenate([a for a,_,_ in original])
    q=transform(target);towardEye=unit(eye-target['locationUeCm'])
    right=unit(basis[1]-towardEye*(basis[1]@towardEye));up=unit(np.cross(right,towardEye))
    if up@basis[2]<0:up=-up
    revised=original;planes=[]
    for i,(site,level) in enumerate(((towardEye*.66-right*.9+up*.60,.70),(towardEye*.25+right*.80-up*.83,.72))):
        n=unit(site)@q.T;proj=t@n;d=float(np.min(proj)+level*np.ptp(proj))
        revised=cut(revised,n,d,i+1);planes.append(dict(normalLocal=n.tolist(),offsetCm=d))
    ids={};verts=[];indices=[];corners=[];tags=[]
    for a,b,tag in revised:
        face=[]
        for v in a:
            k=tuple(v.round(5))
            if k not in ids:ids[k]=len(verts);verts.append(v.tolist())
            face.append(ids[k])
        indices.append(face);corners.append(b.tolist());tags.append(tag)
    edges=Counter((a,b) for face in indices for a,b in zip(face,face[1:]+face[:1]))
    assert all(n==1 and edges[b,a]==1 for (a,b),n in edges.items())
    vertex=np.array(verts);inds=np.array(indices)
    assert (np.linalg.norm(np.cross(vertex[inds[:,1]]-vertex[inds[:,0]],vertex[inds[:,2]]-vertex[inds[:,0]]),axis=1)>1e-6).all()
    geo=out/'D08-isolated-shape.json';geo.write_text(json.dumps(dict(frame='native mesh local UE cm',vertices=verts,faces=indices,
        cornerNormals=corners,surfaces=tags,planes=planes,scope='isolated geometry, same triangles proposed for query; no cooked collision or installation'),separators=(',',':')),encoding='utf8')
    bounds=(1138,405,1279,524);ox,oy,rx,by=bounds;sw=rx-ox;sh=by-oy
    def render(changed):
        depth=np.full((sh,sw),np.inf);own=np.full((sh,sw),-1);part=own.copy();shade=np.zeros((sh,sw))
        for row_n,row in enumerate(rows):
            ro=transform(row)
            m=meshes[row['asset']];samples=np.array(m['vertices'])@ro*row['scale']+row['locationUeCm']
            test=(samples-eye)@basis.T
            if test[:,0].max()<0:continue
            assert test[:,0].min()>0
            px=[640,360]+test[:,1:]/test[:,:1]*[f,-f]
            if (px.max(0)<[ox,oy]).any() or (px.min(0)>[rx,by]).any():continue
            ff=revised if changed and row==target else faces(row)
            for a,n,tag in ff:
                xyzcam=(a@ro*row['scale']+row['locationUeCm']-eye)@basis.T
                uv=[640-ox,360-oy]+xyzcam[:,1:]/xyzcam[:,:1]*[f,-f]
                x,y=np.maximum(0,np.ceil(uv.min(0)-.5).astype(int));r,h=np.minimum([sw,sh],np.floor(uv.max(0)-.5).astype(int)+1)
                if x>=r or y>=h:continue
                aa,b,c=uv;u=b-aa;v=c-aa;det=u[0]*v[1]-u[1]*v[0]
                if abs(det)<1e-9:continue
                yy,xx=np.ogrid[y:h,x:r];xx=xx+.5-aa[0];yy=yy+.5-aa[1]
                s=(xx*v[1]-yy*v[0])/det;w=(yy*u[0]-xx*u[1])/det
                bary=np.stack([1-s-w,s,w],axis=-1); inv=bary/xyzcam[:,0]
                z=1/np.maximum(inv.sum(-1),1e-10)
                pick=(bary.min(-1)>=0)&(z<depth[y:h,x:r])
                if not pick.any():continue
                depth[y:h,x:r][pick]=z[pick];own[y:h,x:r][pick]=row_n;part[y:h,x:r][pick]=tag
                norm=unit(inv[pick]@(n@ro));shade[y:h,x:r][pick]=36+150*np.maximum(0,norm@unit(np.array([.878,-.252,.407])))
        return own,part,shade
    before,_,oldshade=render(False);after,tag,shade=render(True);k=rows.index(target);keep=(after==k);was=before==k
    raw=Image.open(frame).convert('RGB')
    board=Image.new('RGB',(3*180,162),'#182129');draw=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',13)
    for i,(label,im) in enumerate([('现装游戏实拍',raw.crop(bounds)),('原形 · 单灰',Image.fromarray(oldshade.round().astype('uint8'))),('试切两面 · 单灰',Image.fromarray(shade.round().astype('uint8')))]):
        board.paste(im,(i*180+5,34));draw.text((i*180+7,6),label,font=font,fill='white')
    board.save(out/'fracture-native-scale.png')
    rec=dict(geometrySHA=digest(geo),target='D08',sourceFrameSHA=digest(frame),nativeGeometrySHA=digest(pack),closedOrientedEdges=True,
        originalTriangles=len(original),candidateTriangles=len(revised),oldSilhouettePx=int(was.sum()),retainedSilhouettePx=int(keep.sum()),
        skyRevealedPx=int((was&(after<0)).sum()),otherRocksRevealedPx=int((was&(after>=0)&~keep).sum()),
        growthOutsideSilhouettePx=int((keep&~was).sum()),capPixels=[int((keep&(tag==i)).sum()) for i in (1,2)],
        capLuma=[round(float(np.median(shade[keep&(tag==i)])),1) if np.any(keep&(tag==i)) else None for i in (1,2)],
        scope='CPU diagnostic at the native 720p scale. No engine collision, material, shadow or flight test.')
    assert rec['growthOutsideSilhouettePx']==0
    (out/'fracture-review.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(rec)


if __name__=='__main__':main()
