"""Publish small review frames from the real player without waiting on the second trip."""
import json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
LAB=Path(__file__).resolve().parents[2]
TASK=sys.argv[1] if __name__=='__main__' and len(sys.argv)>1 else 'MAIN291'
assert TASK in ('MAIN291','MAIN292')
OUT=LAB/'Automation/Evidence'/('Flight'+TASK[4:]+'-20261101')
def read(p):return json.loads(p.read_text('utf-8-sig'))
def frame(row):
    with Image.open(row['path']) as im:
        assert im.size==(1920,1080)
        return im.convert('RGB').resize((640,360),Image.Resampling.LANCZOS)
def review():
    reports={};rows=[];phases={}
    for view in ('cockpit','external'):
        p=OUT/'shipping'/f'{view}-1080-brake/shipping-1080.json'
        if not p.exists():continue
        state=read(p);root=Path(state['output']);assert state['task']==TASK and root.parent==(OUT.parent/'ShippingAcceptance')
        assert state['industrialSeedSHA']=='e167d9612d18f9bb060f377a24a743c3fbc8ac8bfe737d8b495146f030e3aefd'
        for phase in state['phases']:
            doc=read(root/f'phase-{phase}.json');m=doc['presentationMetrics']
            assert doc['actualPackagedClient'] and doc['passed'] and m['actualPlayerViewport'] and m['normalFrameDelta']
            reports[f'{view}{phase}']=[c['name'] for c in doc['checks'] if c['pass']]
            phases[f'{view}{phase}']={'jobId':m['jobId'],'feeAtBooking':m['feeAtBooking'],'collectedAtHaven':m['collectedAtHaven']}
            for r in m['images']:
                assert r['external']==(view=='external') and Path(r['file']).name==r['file']
                if r['flightArt']:assert r['flightArt']['noCollision']
                rows.append(dict(r,view=view,path=str(root/r['file']),process=phase))
    picks=[]
    shots=[
        ('驾驶座 · 量子巡航','cockpit','cruise',lambda f:f['flightArt'].get('fxVisible',0)>0),
        ('驾驶座 · 进近','cockpit','orbital_arrive',lambda f:f['flightArt'].get('laneVisible',0)>0),
        ('追尾 · 航道参照','external','orbital_arrive',lambda f:f['flightArt'].get('laneVisible',0)>0),
        ('追尾 · 倒车入泊','external',None,lambda f:f['docking'] and 10<f['dockDistanceM']<60)]
    if TASK=='MAIN292':
        shots.extend([
            ('驾驶座 · 量子刹车','cockpit','cruise',lambda f:.08<f['flightArt'].get('streakLength',0)<.95),
            ('贸易页 · 成品装船','cockpit',None,lambda f:f['process']==36 and f['step']==5)])
    for title,view,phase,condition in shots:
        options=[r for r in rows if r['view']==view and (not phase or r['phase']==phase) and condition(r)]
        if options:picks.append((title,options[len(options)//2]))
    if picks:
        w=640;h=398
        sheet=Image.new('RGB',(w*min(2,len(picks)),h*((len(picks)+1)//2)),'#101a22')
        d=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
        for i,(title,r) in enumerate(picks):
            x=i%2*w;y=i//2*h;sheet.paste(frame(r),(x,y));d.text((x+14,y+366),title,font=font,fill='white')
        sheet.save(OUT/'flight-contact.jpg',quality=91)
    rates=[r['flightArt'].get('flowRate',0) for r in rows if r['phase']=='cruise']
    exit_rates=[r['flightArt'].get('flowRate',0) for r in rows if r['phase']=='exit']
    layers=[r['flightArt'].get('laneVisible',0) for r in rows]
    completed={'cockpit35','cockpit36','external36'}<=set(phases) and all((phases.get('cockpit36') or {}).get(k) for k in ('collectedAtHaven','jobId'))
    if completed:
        assert 0<max(rates)<=1 and exit_rates and min(exit_rates)<.001
        if TASK=='MAIN292':
            lengths=[r['flightArt']['streakLength'] for r in rows if r['phase'] in ('cruise','exit')]
            assert max(lengths)>.99 and min(lengths)<.081 and all(abs(r['flightArt']['streakLength']-max(.08,r['flightArt']['flowRate']))<.0001 for r in rows if r['phase'] in ('cruise','exit'))
            assert len(picks)==len(shots),'Missing a required live viewpoint or factory receipt frame'
        assert max(layers)>0 and all(0<=n<=36 for n in layers)
        assert phases['cockpit35']['jobId']==phases['cockpit36']['jobId'] and phases['cockpit35']['feeAtBooking']==80
        assert any('final disk' in x for x in reports['cockpit36'])
    summary=dict(completed=completed,checks=reports,phases=phases,reviewFrames=[dict(caption=t,file=r['path'],phase=r['phase'],time=r['time']) for t,r in picks],
                 cruiseFlow=rates,exitFlow=exit_rates,peakVisibleLane=max(layers,default=0),humanHandlingVerified=False)
    (OUT/'journey.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),'utf-8')
    header=['# 启明港 → 远望站 → 启明港｜实拍验收','',
            f'新版：{TASK} 隔离 Shipping 客户端，1920 × 1080。','']
    if picks:
        header+=['已取到实际玩家视口；'+('两种视角的自动化流程通过，画面仍需审阅。' if completed else '其余机位或返港流程尚未完成。'),'',
                 '![本轮实拍](flight-contact.jpg)','']
    else:
        wait=('新版实拍待 GPU 空闲。' if TASK=='MAIN291' else
              '新版实拍待封包和 GPU 空闲。查看 [后台作业的当前状态](release-status.json)。')
        header+=[wait,'',
                 '[查看上一版 MAIN288 的实机对照（旧图）](../Dock288-20261101/visual/MAIN288-cockpit-1080-frames.jpg)','']
    if (OUT/'native/accepted.json').is_file():header+=['[本轮独立档：加工、货运、航中重开和返港领件原生回执](native/accepted.json)','']
    if (OUT/'native.json').is_file():header+=['[本轮贸易页、整船通行和转向实测](native.json)','']
    (OUT/'画面验收.md').write_text('\n'.join(header),'utf-8')
    print('reviews:',len(picks),'completed:',completed,'verified processes:',list(phases))
if __name__=='__main__':review()
