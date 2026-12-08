"""Present registered, unaltered Shipping crops together with their geometric measurements."""
from raking import OUT,BASE,CASES,game,w
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from pathlib import Path
import os

NAMES={'boarding':'登船侧','opposite':'另一舷','stern':'尾斜','top':'机顶','belly':'船腹',
       'fore-belly':'前腹侧 · 内折板面','side-heel':'舷侧中段 · 斜折面',
       'near-aft-return':'登船侧 · 后段竖向包边','far-aft-return':'对侧 · 后段竖向包边'}
def detail_crop(name):
    return {'fore-belly':(404,208,876,479),'side-heel':(490,202,790,374),
            'near-aft-return':(494,241,786,409),'far-aft-return':(494,241,786,409)}[name]
def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
def compose(pairs,pathname,detail):
    width,height=(600,340) if not detail else (550,315)
    pad,header,caption=8,48,36
    board=Image.new('RGB',(width*2+3*pad,header+len(pairs)*(height+caption+pad)),(22,27,29))
    draw=ImageDraw.Draw(board)
    for j,title in enumerate(('改前','改后')):
        draw.text((pad+(pad+width)*j,7),title,fill='#ffffff',font=font(23))
    for i,(name,images) in enumerate(pairs):
        y=header+i*(height+caption+pad)
        label=NAMES[name]
        if detail:
            mm=game.read(OUT/'review-points.json')[name]['mm']
            label+=f'     最大校正 {mm:.2f} mm'
        draw.text((pad+3,y),label,font=font(19),fill='#e3e6e3')
        for j,image in enumerate(images):
            im=image
            if detail:
                # Both the aim point and crop are fixed across each pair.
                im=im.crop(detail_crop(name))
            im=im.resize((width,height),Image.Resampling.LANCZOS)
            board.paste(im,(pad+(pad+width)*j,y+caption))
    board.save(pathname,quality=95,subsampling=0)
def run():
    sel=game.read(OUT/'selected-assets.json'); new=Path(sel['directory'])
    parent=Path(sel['base'])
    assert parent==BASE or game.read(parent/'recipe.json')['baseline']==game.digest(BASE/'mounted/files.json')
    details=game.read(OUT/'details.json')
    reuse=game.read(OUT/'reuse-views.json') if (OUT/'reuse-views.json').exists() else None
    if reuse:assert reuse['final']==new.name and reuse['parent']==parent.name
    groups=[[],[]]
    metrics={}
    for name in [*CASES,*details]:
        if name in ('belly','fore-belly'):
            shot='fore-092.png' if name=='belly' else 'aft-092.png'
            dirs=[OUT/'underflight'/p.name for p in (BASE,new)]
            samples=[]
            for folder in dirs:
                proof=game.read(folder/'phase-110.json')
                assert proof['passed'] and proof['actualPackagedClient']
                assert game.read(folder/'captures.json')['images'][shot]==game.digest(folder/shot)
                samples.append(next(x for x in proof['presentationMetrics']['samples'] if x['file']==shot))
            assert all(samples[0][k]==samples[1][k] for k in ('camera','rotation','fov','exposure','inspectionLiftCm','landing'))
        else:
            target=parent if reuse and reuse['views'][name]['mount']==parent.name else new
            shot='ground.png';dirs=[OUT/'raking'/p.name/name for p in (BASE,target)]
            before,after=(game.read(d/'capture_summary.json') for d in dirs)
            assert all(before[k]==after[k] for k in ('localEye','localAim','height','fov','seedSha256','binarySha256','samples'))
            assert before['mountFilesSha256']==game.digest(BASE/'mounted/files.json') and after['mountFilesSha256']==game.digest(target/'mounted/files.json')
        imgs=[Image.open(d/shot).convert('RGB') for d in dirs]
        groups[int(name in details)].append((name,imgs))
        delta=np.abs(np.asarray(imgs[0],dtype=np.int16)-np.asarray(imgs[1],dtype=np.int16)).max(2)
        if name in details:
            x1,y1,x2,y2=detail_crop(name);a=delta[y1:y2,x1:x2]
        else:a=delta
        metrics[name]=dict(changedOverEight=int((a>8).sum()),changedOverTwenty=int((a>20).sum()),maximum=int(a.max()),
            before=str(dirs[0]/shot),after=str(dirs[1]/shot))
    compose(groups[0],OUT/'whole-raking.jpg',False)
    order=['fore-belly','side-heel','near-aft-return','far-aft-return']
    groups[1].sort(key=lambda r:order.index(r[0]))
    compose(groups[1][:2],OUT/'fore-details.jpg',True)
    compose(groups[1][2:],OUT/'aft-details.jpg',True)
    game.write(OUT/'review.json',dict(mount=new.name,measurement=game.read(OUT/'measurements.json'),views=metrics,
                                    closeCropXYXY={k:detail_crop(k) for k in details},hangarRakeCd=2900,
                                    underside='K01WideGear919 installed off-axis light rig at 1320 cm'))
    print({k:v['changedOverEight'] for k,v in metrics.items()})
def mount_on_isolated():
    from Workflow.builds import digest,load
    root=Path(load(w.OUT.parent/'LaneBerths/isolated.json')['root'])
    assert root.resolve()==(w.f.prior.art.LAB/'Builds/Wayfarer-LaneBerths/Windows').resolve()
    paks=root/'WayfarerCandidate/Content/Paks'
    mount=Path(game.read(OUT/'selected-assets.json')['directory'])
    parent=Path(game.read(OUT/'selected-assets.json')['base'])
    baseline={**game.read(BASE/'bundle/files.json'),**game.read(parent/'bundle/files.json')}
    assert all(digest(paks/k)==v for k,v in baseline.items())
    additions=game.read(mount/'bundle/files.json')
    for k,value in additions.items():
        assert Path(k).name==k and k not in baseline and digest(mount/'bundle'/k)==value
        dest=paks/k
        if dest.exists():assert digest(dest)==value
        else:os.link(mount/'bundle'/k,dest)
    assert all(digest(paks/k)==v for k,v in additions.items())
    game.write(OUT/'isolated.json',dict(root=str(root),mount=mount.name,bundle=additions))
if __name__=='__main__':run()
