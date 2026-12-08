"""Resolve the real berth photograph against the mine pieces and compare the cleared opening."""
import sys

import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from candidate_review import game
from continuous_mouth import EV,xyz
from mouth_review import board
from views import text

out=EV/'Transfer622'
new=out/'clear'
old=EV/'Mouth620/bench'


def light_review():
    rays=np.load(out/'berth-rays.npz')
    names=rays['names'].tolist()
    owner=rays['owner']
    y,x=np.indices(owner.shape)
    visible=(y*4+2>=60)
    projected=rays['hasCut'] & visible
    ids=owner[projected]
    assert (ids>=0).all()
    cut=visible & (owner==names.index('004'))
    assert np.all(projected[cut])
    raw=old/'720/berth-wide.png'
    assert game.digest(raw)==game.read(old/'720/captures.json')['images'][raw.name]
    im=Image.open(raw).convert('RGB')
    data=np.asarray(im)[2:360:4,2::4]
    mask=Image.fromarray(np.uint8(cut)*255).resize((1280,360),Image.Resampling.NEAREST)
    canvas=Image.new('RGB',(1280,565),'#182027')
    canvas.paste(im.crop((0,0,1280,360)),(0,92))
    border=np.asarray(mask.filter(ImageFilter.MaxFilter(3)))!=np.asarray(mask.filter(ImageFilter.MinFilter(3)))
    canvas.paste('#89ece1',(0,92,1280,452),Image.fromarray(border))
    pen=ImageDraw.Draw(canvas)
    text(pen,(16,12),'泊位回望　｜　原采切面露在哪里',28,bold=True)
    text(pen,(16,55),'上轮隔离客户端原帧局部　·　青线勾出原三级采面的可见部分（每 4 px 采样）',18)
    for label,tip,end in [('破碎机',(151,161),(73,305)),('输送机',(245,210),(220,341)),
                           ('值班舱的储罐端面',(681,192),(755,298))]:
        x0,y0=tip; x1,y1=end
        pen.line((x0,y0+92,x1,y1+92),fill='#e6cf8e',width=2)
        pen.ellipse((x0-3,y0+89,x0+3,y0+95),fill='#e6cf8e')
        text(pen,(x1+5,y1+74),label,17,'#fff0bd')
    counts={names[i]:int((ids==i).sum()) for i in np.unique(ids)}
    text(pen,(16,465),f'采面投影 {len(ids):,} 个样点　／　直接可见 {int(cut.sum())}　／　其中现有北工作灯可直照 {int((cut&rays["unshadowed"]).sum())}',22)
    text(pen,(16,514),'左侧机组挡住大部分采面。红色端盖属于值班舱，装载方向须看门架和破碎机。',19,'#c4d1d6')
    canvas.save(out/'泊位实拍-设备与采面.jpg',quality=94)
    files=[out/p for p in ['existing-clay.png','side-clay.png']]
    cpu=[np.asarray(Image.open(p).convert('RGB'),dtype=np.int16)[2:360:4,2::4] for p in files]
    delta=(cpu[1]-cpu[0])@np.array([.2126,.7152,.0722])
    reached=cut&rays['sideClear']
    report=dict(source=str(raw.relative_to(game.lab)),photoSHA=game.digest(raw),projectionSampleSpacingPx=4,
        region720=[0,60,1280,360],cutProjectionSamples=int(projected.sum()),nearestObject=counts,
        cutDirectReach=dict(original=int((cut&rays['unshadowed']).sum()),side=int(reached.sum())),
        reachableCutMedianDisplayLumaDeltaInClay=float(np.median(delta[reached])),
        cutOriginalPhotoMedianDisplayLuma=round(float(np.median(data[cut]@[.2126,.7152,.0722])),2),
        spotProposal=game.read(out/'mount.json'),clayComparison={p.name:game.digest(p) for p in files},
        conclusion='侧灯可照到部分低矮岩阶，中央空隙只亮出一处方形端面，仍不能读出三级采面。保留既有作业灯。')
    game.write(out/'lighting-review.json',report)
    return report


def captures(h):
    a=old/str(h)
    b=new/str(h)
    old_receipt,new_receipt=[game.read(p/'captures.json') for p in (a,b)]
    assert old_receipt['clientSha256']==new_receipt['clientSha256']==game.read(EV/'Gantry618/normal/plan.json')['normalExecutableSHA']
    records=[game.read(p/'phase-108.json') for p in (a,b)]
    for r in records:
        assert r['passed'] and r['presentationMetrics']['manualAndResume'] and r['presentationMetrics']['reason']=='returned to hub'
        assert not (r['osInput'] or r['nativeWindow'] or r['personalSaveAccessed'])
    originals={}
    for prev,now in zip(*(r['presentationMetrics']['samples'] for r in records),strict=True):
        for k in ('file','fov','siteRoot','phase','exposure'): assert prev[k]==now[k],k
        for k,tol in [('siteCameraCm',.02),('rotation',.001)]:
            assert np.allclose(xyz(prev[k]),xyz(now[k]),rtol=0,atol=tol),k
        name=now['file']
        paths=[p/name for p in (a,b)]
        shas=[game.digest(p) for p in paths]
        assert shas==[old_receipt['images'][name],new_receipt['images'][name]]
        originals[name]=dict(before=shas[0],after=shas[1])
        if name=='approach-near.png':continue
        box=(510,114,685,238) if name=='approach-far.png' else (304,62,553,224)
        box=tuple(round(x*h/720) for x in box)
        images=[Image.open(p).convert('RGB') for p in paths]
        assert all(im.size==(h*16//9,h) for im in images)
        board(*images,box,'2.04 公里进港' if name=='approach-far.png' else '泊位回望北侧采巷',
            f'普通客户端隔离实拍　·　{h}p　·　同机位、同曝光　·　下排为等比局部',
            out/f'{name[:-4]}-{h}.jpg',labels=('上轮灰模','断口与保留的巷口'))
    report=dict(ordinaryClientSHA=new_receipt['clientSha256'],height=h,originals=originals,installed=False,
        gallery=game.read(new/'gallery-clearance.json'),asset=game.read(new/'asset.json'))
    game.write(b/'comparison.json',report)


if __name__=='__main__':
    if sys.argv[1]=='lighting': light_review()
    else: captures(int(sys.argv[1]))
