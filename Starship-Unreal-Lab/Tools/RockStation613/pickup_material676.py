"""Measure the installed W11 finishes near the proposed cutter on an ordinary isolated voyage."""
import os
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve
from beacon664_compare import xyz,ue_basis
from transfer659_sight import site
from site_checks import hits

e=game.lab/'Automation/Evidence'
out=e/'Pickup675/material'
base=e/'Foreground665'
photo=base/'terminal/shipping/720/berth-wide.png'
asset='/Game/World428/Study676/SM_ReceivingMaterialTest'


def camera(folder):
    return next(s for s in game.read(folder/'phase-108.json')['presentationMetrics']['samples'] if s['file']==photo.name)


def prepare():
    out.mkdir(exist_ok=True)
    src=game.lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1/candidate-main-p0'
    layout=game.read(src/'source/m1_layout.json')
    mats=game.read(src/'binding.json')['materialInstances']
    frame=camera(photo.parent)
    eye=xyz(frame['siteCameraCm'])/100
    spec=game.read(e/'Pickup675/anchors.json')
    assert spec['originalSHA']==game.digest(photo)
    scene,bridge_lo,bridge_hi=site()
    tri=np.concatenate(list(scene.values()))
    def clear(p):
        ray=p-eye
        dist=np.linalg.norm(ray)
        times=(np.array([bridge_lo,bridge_hi])-eye)/ray
        if max(0.,times.min(0).max())<=min(1.,times.max(0).min()):return False
        cross=hits(tri,eye,ray/dist)
        return not cross.size or cross.min()>=dist-.01
    chips=[]
    for key in ('baseCentre','cuttingHeadContact'):
        anchor=np.array(spec['anchors'][key]['siteM'])
        z_lift=3.4 if key=='baseCentre' else 0.
        for retreat in (1.5,3.,5.,7.,9.):
            group=[]
            for name,dx,dz in [('shellplain',-1.65,1.5),('dark',1.65,1.5),('metal',-1.65,-1.5),('wear',1.65,-1.5)]:
                centre=anchor+[dx,-retreat,dz+z_lift]
                if not all(clear(centre+[x,0,z]) for x in (-1,0,1) for z in (-1,0,1)):break
                # UE procedural UVs have v growing down the texture image.
                uv=[(layout['swatches'][name]+layout['swatchWidth']/2)/layout['page'],
                    np.mean(layout['swatchRow'])/layout['page']]
                group.append(dict(group=key,name=name,centreM=centre.tolist(),centreUV=uv,
                                  slot=0 if name=='shellplain' else 1))
            if len(group)==4:
                chips.extend(group);break
        else:raise ValueError('No clear calibration patch near '+key)
    cpp=(game.lab/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerOuterArt.cpp').read_text('utf-8-sig')
    lamps=[([30,73,33.45],82),([100,-122,84.94],114)]
    assert 'ServiceLamp({3000,7300,3345}' in cpp and '30000,11400,18,32' in cpp
    for chip in chips:
        chip['lampDistancesM']=[round(float(np.linalg.norm(np.array(chip['centreM'])-p)),2) for p,r in lamps]
        assert all(d>r for d,(_,r) in zip(chip['lampDistancesM'],lamps))
    game.write(out/'spec.json',dict(asset=asset,chips=chips,materials=[mats[k]['path'] for k in ('MI_W11_MineShell','MI_W11_MineFrame')],
        sourceSHA=game.digest(src/'source/m1_layout.json'),photoSHA=spec['originalSHA'],lampRadiiM=[82,114]))


def cook():
    game.guard.idle(game.host)
    script=Path(__file__).with_name('pickup_material_asset.py')
    for phase in ('create','reopen'):
        if (out/(phase+'.json')).exists():continue
        args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(script),*game.guard.FLAGS]
        with reserve('texture'):
            game.run_tool(args,game.host,phase,out,dict(os.environ,WF676_LAB=str(game.lab),WF676_PHASE=phase,WAYFARER_COMMANDLET='1'))
    rec=game.read(out/'reopen.json')
    assert rec==game.read(out/'create.json')
    game.write(out/'asset.json',rec)
    actual=game.read(base/'normal/packaged-world/review.json')['actual']
    assert game.digest(Path(actual['path']))==actual['sha256']
    table=game.read(Path(actual['path']))
    table['pieces'].append(dict(site='belt_mine',id='belt_mine/materialStudy676',asset=asset,
        forcedLod=1,scale=1,locationUeCm=[0,0,0],xAxisUe=[0,-1,0],yAxisUe=[1,0,0],zAxisUe=[0,0,1],boundsUeCm=rec['boundsCm']))
    table['instances']=len(table['pieces'])
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(asset[6:]),'Material676Cook',assembly=table)


def capture():
    binary=Path(game.read(base/'normal/static.json')['exe'])
    assert game.digest(binary)==game.read(base/'desktop-installation.json')['executableSha256']
    game.capture('Cavern615',binary=binary,folder=out/'720',height=720,bundle_dir=out/'bundle',base_version=665)


def review():
    from mouth624_review import same_view
    spec=game.read(out/'spec.json')
    folder=out/'720'
    shot=camera(folder)
    same_view(camera(photo.parent),shot)
    native=folder/photo.name
    assert game.digest(native)==game.read(folder/'captures.json')['images'][photo.name]
    images=[Image.open(p).convert('RGB') for p in (photo,native)]
    arrays=[np.asarray(im) for im in images]
    eye=xyz(shot['siteCameraCm'])/100
    basis=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    focal=640/np.tan(np.deg2rad(shot['fov']/2))
    ys,xs=np.mgrid[120:240,736:880]
    ray=basis[0]+(xs[...,None]+.5-640)*basis[1]/focal-(ys[...,None]+.5-360)*basis[2]/focal
    rows=[]
    for chip in spec['chips']:
        pt=np.array(chip['centreM'])
        offsets=eye+ray*((pt[1]-eye[1])/ray[:,:,1:2])-pt
        # Stay well inside each plate so edge antialiasing cannot set the median.
        select=(abs(offsets[:,:,0])<.72)&(abs(offsets[:,:,2])<.72)
        y,x=ys[select],xs[select]
        assert len(x)>=6
        old,new=[im[y,x] for im in arrays]
        lum=np.array([.2126,.7152,.0722])
        rows.append(dict(group=chip['group'],name=chip['name'],pixel=[round(float(x.mean()),1),round(float(y.mean()),1)],
                         inside=int(len(x)),RGB=np.median(new,axis=0).round(1).tolist(),
                         medianDisplayLuma=round(float(np.median(new@lum)),1),
                         originalBackground=round(float(np.median(old@lum)),1)))
    assert any(abs(r['medianDisplayLuma']-r['originalBackground'])>10 for r in rows),'Probe not apparent on real frame'
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
    board=Image.new('RGB',(864,229),'#182027');draw=ImageDraw.Draw(board)
    for i,(im,txt) in enumerate(zip(images,['现装泊位','同曝光实拍 · 临时选材样片'])):
        board.paste(im.crop((600,80,1028,244)),(436*i,34))
        draw.text((436*i+8,5),txt,font=font,fill='white')
    draw.text((8,202),'每组从画面左至右：上排为暗支架、赭色漆；下排为耐磨板、裸钢。',font=font,fill='white')
    board.save(out/'material-comparison.png')
    game.write(out/'readback.json',dict(measurements=rows,originalSHA=game.digest(photo),candidateSHA=game.digest(native),
        identicalExposure=True,scope='2 m vertical planar chips with normal toward site -Y in the installed lighting. Final display luminance, not irradiance or final cutter art.'))
    print(rows)


if __name__=='__main__':
    observe_stop_request()
    {'prepare':prepare,'cook':cook,'capture':capture,'review':review}[sys.argv[1]]()
