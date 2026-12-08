"""Measure existing 4 x 2 m shell seams on the unoccluded foreground bin, on published berth images."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from left_face699 import first_hits, ue_basis, xyz, unpack
from playable_study import lab, read, write, digest

evidence=lab/'Automation/Evidence'
out=evidence/'Feeder711/bin-shell'
roi=(973,580,1269,714)  # Plain shell to the right of the cage, below the roof ring and clear of HUD.


def profile(luma,field,valid,period):
    # Offsets normal to the mapped seam, in equivalent atlas centimetres.
    # Use locally linear UV only inside one face, away from other seams.
    gy,gx=np.gradient(field)
    grad=np.hypot(gx,gy)
    dist=(field+period/2)%period-period/2
    flank=20.
    chosen=valid & (grad>0) & (abs(dist)<grad*.5)
    y,x=np.nonzero(chosen)
    g=grad[y,x]
    def sample(offset):
        dx=(offset-dist[y,x])*gx[y,x]/(g*g);dy=(offset-dist[y,x])*gy[y,x]/(g*g)
        xx=x+dx;yy=y+dy
        xi=np.floor(xx).astype(int);yi=np.floor(yy).astype(int)
        safe=(xi>=0)&(yi>=0)&(xi+1<field.shape[1])&(yi+1<field.shape[0])
        xi=np.clip(xi,0,field.shape[1]-2);yi=np.clip(yi,0,field.shape[0]-2)
        safe &= valid[yi,xi]&valid[yi+1,xi]&valid[yi,xi+1]&valid[yi+1,xi+1]
        fx=np.clip(xx-xi,0,1);fy=np.clip(yy-yi,0,1)
        val=(1-fy)*((1-fx)*luma[yi,xi]+fx*luma[yi,xi+1])+fy*((1-fx)*luma[yi+1,xi]+fx*luma[yi+1,xi+1])
        return val,safe
    a,ok1=sample(-flank); b,ok2=sample(0); c,ok3=sample(flank)
    ok=ok1&ok2&ok3
    assert ok.any()
    dark=(a+c)*.5-b
    return dict(samples=int(ok.sum()),medianDarkening=float(np.median(dark[ok])),
        darkeningRangeP10P90=np.percentile(dark[ok],[10,90]).tolist(),
        medianGrooveFullWidthPixels=float(np.median(4./g[ok]))), (x[ok],y[ok])


def main():
    out.mkdir(exist_ok=True)
    info=read(evidence/'OreBin611/admission.json'); meshfile=Path(info['fbx'])
    assert digest(meshfile)==info['sha256']
    released=read(evidence/'YardBoom701/normal-r2/packaged-world/review.json')['actual']
    assert digest(Path(released['path']))==released['sha256']
    bins=[r for r in read(Path(released['path']))['pieces'] if r['id'] in {f'belt_mine/{i:03}' for i in (10,11,12)}]
    installed=read(evidence/'OreBin611/asset-installation.json')
    assert len(bins)==3 and all(r['visualAsset']=='/Game/World428/OreBin611/Meshes/SM_W04_Mine_OreBin' for r in bins)
    assert digest(Path(installed['privateAsset']))==installed['assetSHA256']
    mesh=unpack(meshfile)
    tris=mesh['tris'][:,:,[1,0,2]]
    scene={r['id']:(tris@np.array([r[k] for k in ('xAxisUe','yAxisUe','zAxisUe')])*r['scale']+r['locationUeCm'])/100 for r in bins}
    uv=mesh['uv'].copy();uv[:,:,1]=1-uv[:,:,1]
    results={}
    for h in (720,1080):
        folder=evidence/f'Bench706/baseline/{h}'
        rec=read(folder/'captures.json');name='berth-wide.png';img=folder/name
        assert not rec['testOnly'] and digest(img)==rec['images'][name]
        shot=next(s for s in rec['samples'] if s['file']==name)
        eye=xyz(shot['siteCameraCm'])/100
        axes=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
        f=h*8/9/np.tan(np.deg2rad(shot['fov']/2))
        x,y,X,Y=np.rint(np.array(roi)*h/720).astype(int)
        xs=np.arange(x,X)+.5;ys=np.arange(y,Y)+.5
        d,owners,faces=first_hits(scene,eye,axes,f,xs,ys,h)
        assert np.all(owners==owners[0,0]) and owners[0,0]>=0
        ident=list(scene)[owners[0,0]]
        assert np.all(mesh['slots'][faces]==0)
        rays=axes[0]+(xs[None,:,None]-h*8/9)*axes[1]/f-(ys[:,None,None]-h/2)*axes[2]/f
        point=eye+d[:,:,None]*rays
        tri=scene[ident][faces]
        a=tri[:,:,0]; b=tri[:,:,1]-a; c=tri[:,:,2]-a
        n=np.cross(b,c);norm=(n*n).sum(2)
        u=(np.cross(point-a,c)*n).sum(2)/norm; v=(np.cross(b,point-a)*n).sum(2)/norm
        coords=(1-u-v)[:,:,None]*uv[faces,0]+u[:,:,None]*uv[faces,1]+v[:,:,None]*uv[faces,2]
        assert coords[:,:,1].min()>=0 and coords[:,:,1].max()<.5
        fields=[coords[:,:,0]*4000,(.5-coords[:,:,1])*5120]
        valid=np.ones(faces.shape,bool)
        for dx,dy in ((0,1),(1,0),(-1,0),(0,-1)):valid &= faces==np.roll(faces,(dy,dx),(0,1))
        valid[[0,-1],:]=False;valid[:,[0,-1]]=False
        with Image.open(img) as src:
            crop=src.crop((x,y,X,Y)).convert('RGB'); luma=np.asarray(crop.convert('L'),float)
        marks=crop.copy();pen=ImageDraw.Draw(marks);metrics={}
        for i,(key,period,color) in enumerate((('vertical',400,(103,216,235)),('horizontal',200,(196,110,255)))):
            cross=fields[1-i];other=200 if i==0 else 400
            metrics[key],(sx,sy)=profile(luma,fields[i],valid & (abs((cross+other/2)%other-other/2)>24),period)
            for px,py in zip(sx,sy):pen.point((int(px),int(py)),fill=color)
        board=Image.new('RGB',(crop.width*2+22,crop.height+38),'#1c2529')
        draw=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
        for i,(image,caption) in enumerate(((crop,f'{h}p　原大仓壁'),(marks,'实拍上叠加接缝采样位置'))):
            left=6+i*(crop.width+8);board.paste(image,(left,30));draw.text((left,4),caption,font=font,fill='white')
        board.save(out/f'shell-{h}.png')
        results[h]=dict(id=ident,imageSHA=digest(img),region=[int(a) for a in (x,y,X,Y)],faces=np.unique(faces).tolist(),profiles=metrics)
    write(out/'review.json',dict(meshSHA=info['sha256'],assemblySHA=released['sha256'],regionOnly=True,
        method='Unchanged 4 x 2 m atlas grid on the shell. Pixel-bilinear luminance at projected seam vs +/-20 atlas cm. Full footprint = nonzero groove in source; not a human threshold.',frames=results))


if __name__=='__main__':main()
