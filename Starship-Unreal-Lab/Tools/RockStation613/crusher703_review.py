"""Independent berth checks, on the triangles bound to the ordinary capture."""
from collections import Counter
from itertools import product
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from left_face699 import evidence, first_hits, lab, mine_rows, read, site, ue_basis, unpack, xyz
from workface_inbound693 import sight


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def main():
    source = lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1'
    package = source/'analysis-crusher-intake-face-p0'
    manifest = package/'SHA256SUMS.txt'
    handoff = read(source/'handoff-main703-crusher-intake-face.json')
    assert digest(manifest)==handoff['deliver']['sha256sums']
    listed = {manifest}
    for line in manifest.read_text('utf-8-sig').splitlines():
        expected, name = line.split(maxsplit=1)
        assert digest(package/name)==expected
        listed.add(package/name)
    assert listed=={p for p in package.rglob('*') if p.is_file()}
    image_folder = evidence/'Access698/normal/shipping/720/mine'
    image = image_folder/'berth-wide.png'
    assert digest(image)==read(package/'data/summary.json')['photo']['sha256']
    capture = read(image_folder/'captures.json')
    assert capture['images'][image.name]==digest(image)
    shot, = [s for s in capture['samples'] if s['file']==image.name]
    eye = xyz(shot['siteCameraCm'])/100
    axes = ue_basis(xyz(shot['rotation']))
    focal = 640/np.tan(np.deg2rad(shot['fov']/2))
    scene,_,_ = site()
    rows = mine_rows('Access698')
    for key, part in zip(('001','002'), read(evidence/'Surface577/connections/main-review.json')['parts'],strict=True):
        row=rows['belt_mine/'+key]
        assert digest(Path(part['source']))==part['sourceSHA'] and row['visualAsset']==part['candidate']
        basis=np.array([row[a+'AxisUe'] for a in 'xyz'])
        tri=(unpack(Path(part['source']))['tris'][...,[1,0,2]]@basis*row['scale']+row['locationUeCm'])/100
        np.testing.assert_array_equal(tri,scene[key])
    # Project the unaffected bridge and ladder bounds to exclude them from the crop.
    for key in ('bridge637','ladder691'):
        row=rows['belt_mine/'+key]
        lo,hi=np.array(row['boundsUeCm'])/100
        box=np.array(list(product(*zip(lo,hi))))
        corners=(box-eye)@axes.T
        assert np.all(corners[:,0]>0)
        assert np.min(640+focal*corners[:,1]/corners[:,0])>290
    xs=np.arange(64,291)+.5
    ys=np.arange(52,244)+.5
    # Reject entire objects behind a screen side plane. Clip straddling triangles
    # against the camera plane when necessary, retaining their original face ID.
    visible={}
    old_ids={}
    for name,tris in scene.items():
        cam=(tris-eye)@axes.T
        depth=cam[:,:,0]
        planes=[depth-.0001,cam[:,:,1]*focal+(640-xs[0])*depth,
                (xs[-1]-640)*depth-cam[:,:,1]*focal,(360-ys[0])*depth-cam[:,:,2]*focal,
                cam[:,:,2]*focal+(ys[-1]-360)*depth]
        use=np.flatnonzero(np.logical_and.reduce([p.max(1)>=0 for p in planes]))
        if not len(use): continue
        fronts=use[depth[use].min(1)>0]
        faces=list(tris[fronts])
        ids=list(fronts)
        for i in np.setdiff1d(use,fronts):
            poly=[]
            for a,b in zip(range(3),(1,2,0)):
                za,zb=depth[i,[a,b]]-.0001
                if za>=0: poly.append(tris[i,a])
                if (za<0)!=(zb<0): poly.append(tris[i,a]+(tris[i,b]-tris[i,a])*za/(za-zb))
            for j in range(1,len(poly)-1):
                faces.append([poly[0],poly[j],poly[j+1]])
                ids.append(i)
        if faces:
            visible[name]=np.array(faces)
            old_ids[name]=np.array(ids)
    depth,owner,face=first_hits(visible,eye,axes,focal,xs,ys,720)
    body=scene['002']
    crusher=owner==list(visible).index('002')
    indices=np.full(face.shape,-1)
    indices[crusher]=old_ids['002'][face[crusher]]
    def region(mask):
        y,x=np.nonzero(mask)
        return dict(pixels=len(x),bounds=[int(xs[x.min()]),int(ys[y.min()]),int(xs[x.max()]),int(ys[y.max()])] if len(x) else None)
    groups={}
    for name,ids in [('headEast',range(156,184)),('bodyEast',range(112,156))]:
        ids=np.array(list(ids))
        xmax=body[ids,:,0].max()
        on_east=np.all(np.isclose(body[ids,:,0],xmax),axis=1)
        groups[name]=region(np.isin(indices,ids[on_east]))
    groups['bodyNorth']=region(np.isin(indices,np.arange(112,122)))
    top=body[156:184]
    norm=np.cross(top[:,1]-top[:,0],top[:,2]-top[:,0])
    norm/=np.linalg.norm(norm,axis=1)[:,None]
    orient=np.sum(norm*(top.mean(1)-np.unique(top.reshape(-1,3),axis=0).mean(0)),axis=1)
    upward=np.flatnonzero(norm[:,2]*np.sign(orient)>.5)
    counts={}
    for label,which in [('flat',np.flatnonzero(np.all(np.isclose(top[:,:,2],35),axis=1))),('upwardIncludingBevel',upward)]:
        points=[a+(b-a)*s+(c-a)*t for a,b,c in top[which] for s in np.linspace(.1,.8,5) for t in np.linspace(.1,.8,5) if s+t<=.95]
        counts[label]=dict(Counter(sight(scene,eye,np.array(points),reverse=True)))
    # Hit points on the *actual* visible conveyor ribs, independently of their rectangle.
    ix=owner==list(visible).index('001')
    yy,xx=np.where(ix)
    rays=axes[0]+(xs[xx,None]-640)*axes[1]/focal-(ys[yy,None]-360)*axes[2]/focal
    hits=eye+rays*depth[yy,xx,None]
    chute=ix.copy()
    chute[yy,xx]=(hits[:,1]>105)&(hits[:,2]>22.5)
    groups['southChuteVisible']=region(chute)
    # Rectangular step hulls each have their own height. One AABB for the
    # entire staircase incorrectly fills the space above its two front steps.
    steps=scene['004'].reshape(3,12,3,3)
    src=lab.parent/read(evidence/'Transfer622/clear/blockout.json')['sources']['004']
    row=rows['belt_mine/004']
    assert Path(row.get('visualAsset',row['asset'])).name==src.stem
    basis=np.array([row[a+'AxisUe'] for a in 'xyz'])
    np.testing.assert_allclose((unpack(src)['tris'][...,[1,0,2]]@basis*row['scale']+row['locationUeCm'])/100,
                               scene['004'],atol=1.e-6)
    report_steps=[]
    for step in steps:
        lo,hi=step.min((0,1)),step.max((0,1))
        assert set(map(tuple,step.reshape(-1,3)))==set(product(*zip(lo,hi)))
        bounds={}
        for name,part in [('body',body[112:156]),('head',body[156:184])]:
            gap=np.maximum(0,np.maximum(lo-part.max((0,1)),part.min((0,1))-hi))
            bounds[name]=float(np.linalg.norm(gap))
        report_steps.append(dict(lo=lo.tolist(),hi=hi.tolist(),distanceLowerBoundsM=bounds))
    assert all(min(s['distanceLowerBoundsM'].values())>0 for s in report_steps)
    out=evidence/'Crusher703'
    out.mkdir(exist_ok=True)
    board=np.array(Image.open(image).convert('RGB'))
    patch=board[52:244,64:291]
    for mask,color in [(chute,(245,142,50)),(np.isin(indices,range(156,184)),(100,226,153))]:
        interior=np.pad(mask,1)
        core=mask & interior[:-2,1:-1] & interior[2:,1:-1] & interior[1:-1,:-2] & interior[1:-1,2:]
        patch[mask & ~core]=color
    Image.fromarray(board).save(out/'visible-edges-720.png')
    section=Image.new('RGB',(750,480),'#19222a')
    pen=ImageDraw.Draw(section)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
    def yz(y,z): return (round(38+(y-105)*11.5),round(432-z*9.5))
    pen.text((20,12),'砾环 · 破碎机与采面 004 的站点纵剖（X = 0 m）',font=font,fill='white')
    for s in report_steps:
        _,y0,z0=s['lo']; _,y1,z1=s['hi']
        pen.rectangle([yz(y0,z1),yz(y1,z0)],fill='#666052',outline='#ddc098',width=2)
    for triangles,color in [(body[112:156],'#aacdd9'),(body[156:184],'#92deb0')]:
        for tri in triangles:
            points=[]
            for a,b in zip(tri,np.roll(tri,-1,axis=0)):
                if a[0]*b[0]<0:
                    _,y,z=a+(b-a)*a[0]/(a[0]-b[0])
                    points.append(yz(y,z))
            if len(points)==2:pen.line(points,fill=color,width=2)
    pen.text(yz(110,20),'破碎机本体',font=font,fill='#aacdd9')
    pen.text(yz(121,39),'头部',font=font,fill='#92deb0')
    pen.text(yz(140,10),'采面台阶',font=font,fill='#ffefce')
    pen.text((20,451),'图中只画本体、头部和三层采面。横纵比例分别为 11.5 与 9.5 像素/米。',font=font,fill='white')
    section.save(out/'step-section.png')
    report=dict(manifest=digest(manifest),files=len(listed),photoSHA=digest(image),regions=groups,firstOccluders=counts,cutFaceSteps=report_steps,
                method='Independent perspective pixel-centre triangle raster and continuous ray/triangle tests at author sample points. Measurements refer to the 720p berth-wide pose.')
    (out/'review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(groups,counts)


if __name__=='__main__':
    main()
