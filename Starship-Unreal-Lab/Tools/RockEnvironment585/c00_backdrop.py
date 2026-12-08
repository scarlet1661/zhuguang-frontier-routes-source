"""Test which C00 silhouette rays could actually reveal sky in the accepted approach."""
import numpy as np
from PIL import Image, ImageDraw

from far_view import LAB, digest, load, ue_basis, write, xyz


def raster(depth, triangles, focal, centre, offset):
    """Nearest positive camera-space depth at pixel centres, in site centimetres."""
    in_front = triangles[:,:,0] > 0
    if (in_front.any(1) != in_front.all(1)).any():
        raise ValueError('Rock crosses camera near plane')
    triangles = triangles[in_front.all(1)]
    if not len(triangles):
        return
    z = triangles[:,:,0]
    xy = centre + triangles[:,:,1:] * [focal,-focal] / z[:,:,None] - offset
    lo = np.maximum(0, np.ceil(xy.min(1)-0.5).astype(int))
    hi = np.minimum(np.array(depth.shape[::-1])-1, np.floor(xy.max(1)-0.5).astype(int))
    for i in np.flatnonzero(np.all(hi >= lo, axis=1)):
        x,y = lo[i]
        X,Y = hi[i]+1
        a,b,c = xy[i]
        u,v = b-a,c-a
        det = u[0]*v[1]-u[1]*v[0]
        if abs(det)<1e-9:
            continue
        yy,xx = np.ogrid[y:Y,x:X]
        px,py = xx+0.5-a[0],yy+0.5-a[1]
        s = (px*v[1]-py*v[0])/det
        t = (u[0]*py-u[1]*px)/det
        inside = (s>=0)&(t>=0)&(s+t<=1)
        inv = (1-s-t)/z[i,0]+s/z[i,1]+t/z[i,2]
        np.minimum(depth[y:Y,x:X],np.divide(1,inv,out=np.full(s.shape,np.inf),where=inside),out=depth[y:Y,x:X])


def main():
    evidence=LAB/'Automation/Evidence'
    identity=load(evidence/'Environment667/far-rocks.json')
    path=LAB/'Content/World428/Data/environment571.json'
    original=evidence/'Rock568/native-main/reload.json'
    assert digest(path)==identity['layoutSHA'] and digest(original)==identity['nativeGeometrySHA']
    rocks=load(path)['instances']
    meshes={p['asset']:np.concatenate([np.array(s['vertices'])[np.array(s['indices']).reshape(-1,3)]
                                        for s in p['sections']]) for p in load(original)['parts']}
    out=evidence/'Environment669'
    out.mkdir(exist_ok=True)
    results={}
    for height in (720,1080):
        src=evidence/f'Foreground665/terminal/shipping/{height}'
        ref=identity['views'][str(height)]
        photo=src/'approach-far.png'
        assert digest(photo)==ref['imageSHA'] and digest(src/'phase-108.json')==ref['cameraSHA']
        state=next(s for s in load(src/'phase-108.json')['presentationMetrics']['samples'] if s['file']==photo.name)
        frame=Image.open(photo).convert('RGB')
        w,h=frame.size
        focal=0.5*w/np.tan(np.deg2rad(state['fov']/2))
        basis=ue_basis(xyz(state['rotation'])) @ ue_basis(xyz(state['siteRoot'].split('|')[1])).T
        eye=xyz(state['siteCameraCm'])
        box=list(ref['windows'][0]['window'])
        box[1]=round(20*h/720)
        x,y,X,Y=box
        c00=np.full((Y-y,X-x),np.inf)
        others=c00.copy()
        for row in rocks:
            tris=meshes[row['asset']]
            axes=np.array([row[k+'AxisUe'] for k in 'xyz'])
            site=tris[:,:,[1,0,2]]*[-1,1,1] @ axes * row['scale'] + row['locationUeCm']
            raster(c00 if row['id']=='C00' else others,(site-eye) @ basis.T,focal,np.array([w,h])/2,np.array([x,y]))
        visible=c00<others
        only=visible & ~np.isfinite(others)
        backed=visible & np.isfinite(others)
        front=np.isfinite(c00) & (others<c00)
        # Choose three vertical sight lines on the upper-right edge. Where the real
        # pixels immediately above are bright, do not label the background clear.
        columns=[]
        for col in (414,422,430):
            j=round(col*w/1280)-x
            hit=np.flatnonzero(np.isfinite(c00[:,j]))
            if not len(hit) or hit[0]<4:
                continue
            k=int(hit[0])
            run=0
            while k+run<len(only) and only[k+run,j]:
                run+=1
            exterior=frame.crop((x+j,y+k-4,x+j+1,y+k-1))
            columns.append(dict(x=x+j,edgeY=y+k,clearOfOtherRocksInwardPx=run,
                                skySideMaxRGB=max(v[1] for v in exterior.getextrema()),
                                metresPerPixelAtFirstHit=round(float(c00[k,j]/(100*focal)),3)))
        rgb=np.array(frame.crop(box),dtype=float)
        for mask,color in ((only,[36,190,180]),(backed,[230,155,40]),(front,[202,74,110])):
            rgb[mask]=rgb[mask]*0.4+np.array(color)*0.6
        compare=Image.new('RGB',(2*(X-x)+26,Y-y+40),'#1a2025')
        compare.paste(frame.crop(box),(6,27))
        compare.paste(Image.fromarray(rgb.astype('uint8')),(X-x+18,27))
        draw=ImageDraw.Draw(compare)
        draw.text((6,6),'Shipping',fill='white')
        draw.text((X-x+18,6),'Rock ray ownership',fill='white')
        compare.save(out/f'backdrop-{height}.png')
        results[str(height)]=dict(imageSHA=ref['imageSHA'],cameraSHA=ref['cameraSHA'],box=box,
                                  c00Only=int(only.sum()),otherRockBehind=int(backed.sum()),
                                  otherRockInFront=int(front.sum()),columns=columns)
    write(out/'backdrop.json',dict(views=results,layoutSHA=identity['layoutSHA'],nativeMeshSHA=identity['nativeGeometrySHA'],
        scope='Nearest native visual rock triangles for 61 placed rocks. Unmodelled HUD, station and star background are not depth-tested. Edge sky brightness sampled in real frame. No candidate or collision claim.'))
    print(results)


if __name__=='__main__':
    main()
