"""Verify and publish the normal K-01 twin-exhaust desktop client."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from return309 import release, stability

release.OUT=release.E/'DrivePlume330/normal'
release.DEST=release.LAB/'Builds/Wayfarer-Playable-330'
if '--retake' in sys.argv:
    sys.argv.remove('--retake')
    release.OUT=release.E/'DrivePlume330-r2/normal'
    release.DEST=release.LAB/'Builds/Wayfarer-Playable-330-r2'
modes=('plume720','plume1080','flow','1080')

def comparison_sheet(rows, path):
    titles=['双侧加推','滑行','左机隔离 · 右机加推','配平 · 右机怠速',
            '旁路限功 · 双侧配平','解除配平 · 右机满推']
    sheet=Image.new('RGB',(1200,780),'#10191d')
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
    for i,(row,title) in enumerate(zip(rows,titles,strict=True)):
        with Image.open(row['image']) as im:
            # Both nozzle projections come from the same rendered view. Keep ship context
            # forward of the nozzles while allowing the aft end of the longest plume to fit.
            right=max(m['pixel'][0] for m in row['motors'])
            bottom=max(m['pixel'][1] for m in row['motors'])
            x=max(0,min(im.width-990,round(right+190-990)))
            y=max(0,min(im.height-363,round(bottom-300)))
            crop=im.crop((x,y,x+990,y+363)).resize((600,220),Image.Resampling.LANCZOS)
        col,top=i%2*600,i//2*260
        draw.text((col+12,top+3),title,font=font,fill='#e1e9ec')
        sheet.paste(crop,(col,top+40))
    sheet.save(path,quality=94)

def review():
    root=release.OUT
    program=release.read(root/'plan.json')['normalExecutableSHA']
    views={}
    for mode in modes:
        receipt=release.read(root/('flight1080.json' if mode=='1080' else mode+'.json'))
        assert receipt['passed'] and receipt['pid'] is None and receipt['sha256']==program
        assert not any(receipt.get(k) for k in ('personalSaveAccessed','nativeWindows','osInput'))
        if not mode.startswith('plume'):continue
        folder=Path(receipt['output'])
        samples=release.read(folder/'phase-82.json')['presentationMetrics']['samples']
        assert [r['frame'] for r in samples]==['boost','coast','isolated','trimmed','limited','unbalanced']
        rows=[]
        for row in samples:
            path=folder/f"plume-{row['frame']}.png"
            with Image.open(path) as im:
                assert list(im.size)==receipt['resolution']
                row['pixels']=[]
                for motor in row['motors']:
                    x,y=map(round,motor['pixel'])
                    assert 4<=x<im.width-4 and 4<=y<im.height-4
                    crop=im.crop((x-2,y-2,x+3,y+3)).convert('RGB')
                    row['pixels'].append(round(sum(sum(rgb)/3 for rgb in crop.getdata())/25,2))
            rows.append(dict(**row,image=str(path),sha256=release.sha(path)))
        # At the native probe 2 m aft, a firing plume must stand out against
        # the same engine coasting. Also distinguish bypass from full thrust.
        pixels={row['frame']:row['pixels'] for row in rows}
        for i in (0,1):
            assert pixels['boost'][i]>pixels['limited'][i]+3
            assert pixels['limited'][i]>max(pixels['coast'][i],pixels['trimmed'][i])+35
        assert pixels['isolated'][1]>pixels['isolated'][0]+35
        assert pixels['unbalanced'][1]>pixels['unbalanced'][0]+3
        views[mode]=rows
    release.write(root.parent/'plume-review.json',dict(program=program,views=views))
    comparison_sheet(views['plume1080'],root.parent/'双推进尾焰实拍.jpg')
    return program

if __name__=='__main__':
    mode,=sys.argv[1:]
    if mode=='build':
        release.build(330)
        log=max(release.OUT.glob('cook-*.log'),key=lambda p:p.stat().st_mtime_ns)
        for line in log.read_text('utf-8',errors='replace').splitlines():
            if 'M_K01_Exhaust' in line and ('Failed to compile Material' in line or "doesn't have a valid ShaderMap" in line):
                raise RuntimeError(line)
    elif mode in modes:release.smoke(mode)
    elif mode=='stability':stability()
    elif mode in ('review','install'):
        h=review()
        if mode=='install':
            visual=release.read(release.OUT.parent/'visual-acceptance.json')
            assert visual['passed'] and visual['program']==h
            assert release.read(release.OUT.parent/'stability/verified.json')['candidateAccepted']
            data=release.read(release.OUT/'static.json')
            assert data['sourceHashes']==release.playable.candidate.hashes(release.LAB) and not data['testOnly']
            release.write(release.OUT/'visual-review.json',dict(passed=True,normalExecutableSHA=h))
            prev=release.playable
            prev.OUT,prev.DEST,prev.paths=release.OUT,release.DEST,release.paths
            prev.OLD=release.E/'RobotStation329/normal/installed.json'
            prev.install(329,330)
    else:raise SystemExit('unknown mode')

