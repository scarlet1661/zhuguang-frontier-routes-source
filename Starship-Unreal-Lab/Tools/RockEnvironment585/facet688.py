"""Isolate silhouette and normal smoothing at the actual far-approach pixel scale."""
from collections import defaultdict, deque
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from far_view import LAB,digest,load,ue_basis,xyz

ev=LAB/'Automation/Evidence'
out=ev/'BeltFacets688'
def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)


def patches(tri,corner):
    area_normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    normals=unit(area_normal)
    normals*=np.sign((normals*corner.mean(axis=1)).sum(axis=1))[:,None]
    # Join only triangles sharing a physical edge, even across UV splits.
    edge_faces=defaultdict(list)
    for i,face in enumerate(tri.round(2)):
        for a,b in zip(face,np.roll(face,-1,axis=0)):
            edge_faces[tuple(sorted((tuple(a),tuple(b))))].append(i)
    adj=defaultdict(list)
    for a in edge_faces.values():
        if len(a)==2:adj[a[0]].append(a[1]);adj[a[1]].append(a[0])
    owner=np.full(len(tri),-1);modified=corner.copy();regions=[]
    weights=np.linalg.norm(area_normal,axis=1)
    for i in np.argsort(-weights,kind='stable'):
        if owner[i]>=0:continue
        key=len(regions);owner[i]=key;todo=deque([i]);members=[]
        while todo:
            f=todo.popleft();members.append(f)
            for nb in adj[f]:
                if owner[nb]<0 and normals[i]@normals[nb]>=np.cos(np.deg2rad(18)):
                    owner[nb]=key;todo.append(nb)
        regions.append(len(members))
        # Never create individual triangular highlights on an otherwise smooth rock.
        if len(members)>=3:
            plane=unit(np.average(normals[members],weights=weights[members],axis=0))
            modified[members]=unit(.2*corner[members]+.8*plane)
    return modified,regions


def main():
    out.mkdir(exist_ok=True)
    native=ev/'Rock568/native-main/reload.json'
    layout=LAB/'Content/World428/Data/environment571.json'
    old=load(ev/'Environment667/far-rocks.json')
    assert digest(native)==old['nativeGeometrySHA'] and digest(layout)==old['layoutSHA']
    frame=ev/'Foreground665/terminal/shipping/720/approach-far.png'
    phase=frame.parent/'phase-108.json';assert digest(frame)==old['views']['720']['imageSHA'] and digest(phase)==old['views']['720']['cameraSHA']
    cam=next(s for s in load(phase)['presentationMetrics']['samples'] if s['file']==frame.name)
    view=ue_basis(xyz(cam['rotation']))@ue_basis(xyz(cam['siteRoot'].split('|')[1])).T
    eye=xyz(cam['siteCameraCm']);f=640/np.tan(np.deg2rad(cam['fov']/2))
    meshes={};regions={}
    for p in load(native)['parts']:
        if p['asset'].endswith(('DeckNorth','DeckSouth')):continue
        sec,=p['sections'];idx=np.array(sec['indices']).reshape(-1,3)
        tri=np.array(sec['vertices'])[idx];n=unit(np.array(sec['normals'])[idx])
        m,reg=patches(tri,n);meshes[p['asset']]=(tri,n,m);regions[p['asset'].rsplit('_',1)[1]]=reg
    depth=np.full((720,1280),np.inf);owner=np.full(depth.shape,-1)
    values=np.zeros((*depth.shape,2))
    light=unit(np.array([.878,-.252,.407]))
    rows=load(layout)['instances']
    for row_n,row in enumerate(rows):
        rot=np.array([row[k+'AxisUe'] for k in 'xyz'])
        tri,n,m=meshes[row['asset']]
        def turn(a):return (a[...,[1,0,2]]*[-1,1,1])@rot
        pos=turn(tri)*row['scale']+row['locationUeCm']
        c=(pos-eye)@view.T
        if c[:,:,0].max()<=0:continue
        assert c[:,:,0].min()>0
        uv=[640,360]+c[:,:,1:]/c[:,:,:1]*[f,-f]
        lighting=np.stack([turn(n),turn(m)],axis=-2)
        for i in range(len(c)):
            a,b,d=uv[i];u,v=b-a,d-a;det=u[0]*v[1]-u[1]*v[0]
            x,y=np.maximum(0,np.ceil(uv[i].min(0)-.5).astype(int))
            r,h=np.minimum([1280,720],np.floor(uv[i].max(0)-.5).astype(int)+1)
            if x>=r or y>=h or abs(det)<1e-9:continue
            yy,xx=np.ogrid[y:h,x:r];xx=xx+.5-a[0];yy=yy+.5-a[1]
            s=(xx*v[1]-yy*v[0])/det;t=(u[0]*yy-u[1]*xx)/det
            bary=np.stack([1-s-t,s,t],axis=-1)
            w=bary/c[i,:,0]
            z=1/np.maximum(w.sum(axis=-1),1e-14)
            pick=(bary.min(axis=-1)>=0)&(z<depth[y:h,x:r])
            if not pick.any():continue
            depth[y:h,x:r][pick]=z[pick];owner[y:h,x:r][pick]=row_n
            ns=unit(((w[pick]*z[pick,None])@lighting[i].reshape(3,6)).reshape(-1,2,3))
            values[y:h,x:r][pick]=36+150*np.maximum(ns@light,0)
    # Two clear sky regions; exclude the native top toolbar, mother rock, ship and berth HUD.
    yy,xx=np.mgrid[:720,:1280]
    sky=((xx<470)&(yy<255)|(xx>1110)&(yy>380)&(yy<610))&(yy>=52)
    visible=sky&(owner>=0);base=np.array(Image.open(frame).convert('RGB'))
    source=base@np.array([.2126,.7152,.0722])
    metrics=[]
    for i,row in enumerate(rows):
        mask=visible&(owner==i)
        if mask.sum()<50:continue
        y,x=np.nonzero(mask);delta=abs(values[:,:,1][mask]-values[:,:,0][mask])
        metrics.append(dict(id=row['id'],kind=row['asset'].split('_')[-1],px=int(mask.sum()),
            box=[int(x.min()),int(y.min()),int(x.max()),int(y.max())],
            pixelsOver12=int((delta>12).sum()),medianDelta=round(float(np.median(delta)),2),
            visibleOnNative=round(float((source[mask]>16).mean()),3)))
    metrics.sort(key=lambda r:-r['px'])
    for j,filename in enumerate(['smooth.png','facets.png']):
        pixels=base.copy();pixels[visible]=np.rint(values[:,:,j][visible]).astype(np.uint8)[:,None]
        Image.fromarray(pixels).save(out/filename)
    board=Image.new('RGB',(1100,255),'#182129');draw=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
    for i,(name,im) in enumerate([('现装实拍',Image.fromarray(base)),('同机位单灰 · 原法线',Image.open(out/'smooth.png')),('同机位单灰 · 相邻面共用法线',Image.open(out/'facets.png'))]):
        board.paste(im.crop((220,52,470,252)),(i*365+5,35))
        board.paste(im.crop((1152,417,1252,517)),(i*365+257,52))
        draw.text((i*365+6,5),name,fill='white',font=font)
    board.save(out/'native-scale.png')
    report=dict(frameSHA=digest(frame),nativeMeshSHA=digest(native),layoutSHA=digest(layout),lightToSource=light.tolist(),rows=metrics,
        limit='Same native triangles and camera, two untextured CPU diffuse controls, no cast shadows or engine tonemapper. Counts limited to unobscured sky windows, with clipping; no collision or installation changes.')
    (out/'review.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(metrics[:6])


if __name__=='__main__':main()
