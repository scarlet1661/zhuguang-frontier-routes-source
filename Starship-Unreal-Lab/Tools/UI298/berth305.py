"""Isolated full-client verification of a single BR-002 through docking, handoff and reload."""
import ctypes
import sys
from pathlib import Path
import release

def review():
    from PIL import Image, ImageDraw, ImageFont
    out=release.OUT.parent
    rows={}
    summary={}
    for size in (720,1080):
        status=release.read(release.OUT/f'handoff{size}.json')
        assert status['passed'] and status['phases']==[53,54] and not status['personalSaveAccessed'] and not status['osInput'] and status['nativeWindows']==0
        folder=Path(status['output'])
        first=release.read(folder/'phase-53.json')['presentationMetrics']
        second=release.read(folder/'phase-54.json')['presentationMetrics']
        assert first['creditsAfter']==second['creditsAfter'] and first['contract']==second['contract']=='BR-002'
        r={v['event']:v for v in first['images']}
        assert r['write-failed']['texts'].count('交付保存失败，货物和余额未变。')==1
        assert '重试交付' in r['write-failed']['texts'] and '交付并卸货' in r['berthed']['texts']
        assert '限速' not in r['write-failed']['texts'] and sum('失败' in t for t in r['write-failed']['texts'])==1
        for v in r.values():
            f=folder/v['file']
            with Image.open(f) as im:
                assert im.size==(size*16//9,size)
                im.verify()
            v['sha256']=release.sha(f)
        rows[size]=r
        summary[size]=dict(directory=folder.relative_to(release.LAB).as_posix(),exeSHA256=status['sha256'],contract=first['contract'],
            creditsBefore=first['creditsBefore'],creditsAfter=first['creditsAfter'],reloadVerified=second['passed'],frames=r)
    for event,left in rows[720].items():
        for key in ('credits','stage','dock','deliveryButton','speedMps','cargoOnBoard','pending','received'):
            assert left[key]==rows[1080][event][key],(event,key)
    release.write(out/'handoff-frames.json',summary)
    sheet=Image.new('RGB',(1536,932),(14,22,26));draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
    for i,(tag,label) in enumerate([('stopped','停稳，仍在港外'),('berthed','确认停靠，可以交付'),
        ('write-failed','保存失败，原位重试'),('first-received','首车 8 U 入库，还剩 12 U')]):
        x,y=i%2*768,i//2*466
        draw.text((x+12,y+2),label,font=font,fill=(225,236,234))
        with Image.open(release.LAB/summary[1080]['directory']/rows[1080][tag]['file']) as im:
            sheet.paste(im.convert('RGB').resize((768,432),Image.Resampling.LANCZOS),(x,y+34))
    sheet.save(out/'berth-review.jpg',quality=94)
    print('Verified the same BR-002 in both resolutions, 20 real screenshots and two fresh reloads.')

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    release.OUT=release.E/'Berth305/r2/normal'
    release.DEST=release.LAB/'Builds/Wayfarer-Preview-305-r2'
    if sys.argv[1:]==['build']:
        release.build(305,desktop_candidate=False)
    elif sys.argv[1:]==['review']:
        review()
    elif len(sys.argv)==2 and sys.argv[1] in ('handoff720','handoff1080','flow'):
        release.smoke(sys.argv[1])
    else:
        raise SystemExit('berth305.py build | handoff720 | handoff1080 | flow | review')
