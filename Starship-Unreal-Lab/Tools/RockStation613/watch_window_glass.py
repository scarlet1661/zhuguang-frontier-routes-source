"""A material witness at the proposed window wall, separate from the author's design."""
import os
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from candidate_review import game, observe_stop_request
from mouth624_review import same_view
from pickup_material676 import camera, base, photo
from beacon664_compare import xyz, ue_basis
from Workflow.resource_budget import reserve

out=game.lab/'Automation/Evidence/WatchWindow682/glazing'
asset='/Game/World428/Study682/SM_WindowMaterialTest'
materials=['/Game/World269Ready/Materials/MI_AGP006_'+s for s in ('HullPanel','StructureDark','WindowWarm')]
materials+=['/Game/Station434/Materials/M_ViewGlass']
columns={'open':83.8,'warm':88.,'viewGlass':92.2}
centre_z=13.


def prepare():
    out.mkdir(exist_ok=True,parents=True)
    release=game.read(base/'normal/static.json')
    manifest=Path(release['root'])/'Manifest_UFSFiles_Win64.txt'
    assert game.digest(manifest)==release['hashes'][manifest.name]
    entries={l.split('\t')[0] for l in manifest.read_text('utf-8-sig').splitlines()}
    assert all('WayfarerCandidate/Content/'+m[6:]+'.uasset' in entries for m in materials)
    assert all((game.host/'Content'/Path(m[6:]).with_suffix('.uasset')).is_file() for m in materials)
    faces=[]
    def panel(x,y,low,high,slot):
        points=[[x,y-1.75,low],[x,y+1.75,low],[x,y+1.75,high],[x,y-1.75,high]]
        for ids in ((0,1,2),(0,2,3)):
            faces.append(dict(points=[points[i] for i in ids],slot=slot,uv=[.5,.5]))
    for mode,y in columns.items():
        panel(-67.96,y,centre_z-1.8,centre_z,1)
        panel(-67.96,y,centre_z,centre_z+1.8,0)
        if mode!='open':
            panel(-67.84,y,centre_z-1.8,centre_z+1.8,2 if mode=='warm' else 3)
    game.write(out/'spec.json',dict(faces=faces,materials=materials,asset=asset,columns=columns,
        zMid=centre_z,releaseManifestSHA=game.digest(manifest),scope='Temporary plates 4 and 16 cm in front of existing wall. No cut, no final glazing or interior.'))
    game.guard.idle(game.host)
    script=Path(__file__).with_name('pickup_material_asset.py')
    for phase in ('create','reopen'):
        if (out/(phase+'.json')).exists():continue
        env=dict(os.environ,WF676_LAB=str(game.lab),WF676_PHASE=phase,WF682_WINDOW='1',WAYFARER_COMMANDLET='1')
        args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(script),*game.guard.FLAGS]
        with reserve('texture'):
            game.run_tool(args,game.host,phase,out,env)
    rec=game.read(out/'reopen.json')
    assert rec==game.read(out/'create.json')
    game.write(out/'asset.json',rec)
    packed=game.read(base/'normal/packaged-world/review.json')['actual']
    assert game.digest(Path(packed['path']))==packed['sha256']
    table=game.read(Path(packed['path']))
    table['pieces'].append(dict(site='belt_mine',id='belt_mine/windowStudy682',asset=asset,forcedLod=1,scale=1,
        xAxisUe=[0,-1,0],yAxisUe=[1,0,0],zAxisUe=[0,0,1],locationUeCm=[0,0,0],boundsUeCm=rec['boundsCm']))
    table['instances']=len(table['pieces'])
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(asset[6:]),'Window682Cook',assembly=table)


def capture():
    release=game.read(base/'normal/static.json')
    binary=Path(release['exe'])
    assert game.digest(binary)==release['hashes'][game.exe.as_posix()]
    game.capture('Cavern615',binary=binary,folder=out/'720',height=720,bundle_dir=out/'bundle',base_version=665)


def review():
    folder=out/'720'
    shot=camera(folder)
    same_view(camera(photo.parent),shot)
    pic=folder/photo.name
    assert game.digest(pic)==game.read(folder/'captures.json')['images'][pic.name]
    images=[Image.open(f).convert('RGB') for f in (photo,pic)]
    eye=xyz(shot['siteCameraCm'])/100
    basis=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    yy,xx=np.mgrid[145:195,540:610]
    f=640/np.tan(np.deg2rad(shot['fov']/2))
    rays=basis[0]+(xx[...,None]+.5-640)/f*basis[1]-(yy[...,None]+.5-360)/f*basis[2]
    points=eye+rays*((-67.96-eye[0])/rays[:,:,0])[:,:,None]
    luma=[np.asarray(im)[yy,xx]@[.2126,.7152,.0722] for im in images]
    rows={}
    for mode,y in columns.items():
        rows[mode]={}
        for key,delta in [('light',.94),('dark',-.94)]:
            inside=(abs(points[:,:,1]-y)<.95)&(abs(points[:,:,2]-centre_z-delta)<.45)
            assert inside.sum()>=16
            rows[mode][key]=dict(pixels=int(inside.sum()),medianLuma=[round(float(np.median(v[inside])),2) for v in luma])
        rows[mode]['contrast']=round(rows[mode]['light']['medianLuma'][1]-rows[mode]['dark']['medianLuma'][1],2)
    assert rows['open']['contrast']>10,rows
    board=Image.new('RGB',(700,260),'#152027')
    draw=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
    for i,(im,title) in enumerate(zip(images,('现装舱壁','同曝光实拍 · 选材样片'))):
        board.paste(im.crop((416,110,742,218)),(334*i,34))
        draw.text((334*i+6,5),title,font=font,fill='white')
    detail=images[1].crop((542,153,602,182))
    board.paste(detail.resize((180,87), Image.Resampling.NEAREST),(10,160))
    draw.text((200,153),'左到右 · 站窗玻璃 / 原暖窗 / 无玻璃',font=font,fill='white')
    draw.text((200,182),'窗后明暗差（亮度 0–255）',font=font,fill='#adc4cc')
    values='  /  '.join(f"{rows[key]['contrast']:.1f}" for key in ('viewGlass','warm','open'))
    draw.text((200,208),values,font=font,fill='white')
    draw.text((12,239),'局部 3×',font=font,fill='white')
    board.save(out/'native-crops.png')
    game.write(out/'readback.json',dict(originalSHA=game.digest(photo),sampleSHA=game.digest(pic),rows=rows,
        scope='Positive control and two flat panes over identical backing material roles; medians at pixel centres within both rows. One camera and exposure.'))
    print(rows)


if __name__=='__main__':
    observe_stop_request()
    {'prepare':prepare,'capture':capture,'review':review}[sys.argv[1]]()
