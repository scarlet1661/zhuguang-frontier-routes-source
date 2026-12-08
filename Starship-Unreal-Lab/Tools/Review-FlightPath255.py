"""Fixed MAIN255 receipt and CPU trajectory diagram from native audit output."""
from pathlib import Path
import hashlib, json, math, sys
from PIL import Image, ImageDraw, ImageFont
import numpy as np
LAB=Path(__file__).resolve().parents[1]
OUT=LAB/'Automation/Evidence/FlightPath255-20261030'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def diagram(report):
    # CPU diagram only. No engine, GPU, image-generation or source art used.
    img=Image.new('RGB',(1680,1110),'#f3f5f7');d=ImageDraw.Draw(img)
    fonts={n:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n) for n in (17,20,23,30,38)}
    def text(x,y,s,size=20,color='#253544'):d.text((x,y),s,font=fonts[size],fill=color)
    text(38,24,'连续航路候选：转弯与加减速',38)
    text(40,79,'CPU 原生采样示意 · 不是游戏画面 · 沿用当前航程时间，动力学数值尚未调优',23)
    orange='#c87336';blue='#247eae'
    d.line((42,135,86,135),fill=orange,width=4);text(96,119,'旧航路',20)
    d.line((225,135,269,135),fill=blue,width=5);text(279,119,'连续曲线候选',20)
    body=next(b for b in report['bodies'] if b['id']=='agri_world')
    center=np.array(body['center']);radius=body['radius']/1000
    def project(p):
        p=(np.array(p)-center)/1000
        return np.array([.75*p[...,0]+math.sqrt(1-.75**2)*p[...,2],.8660254*p[...,1]-.5*(-math.sqrt(1-.75**2)*p[...,0]+.75*p[...,2])]).T
    for k,r in enumerate(report['previewRoutes']):
        x0=38+k*824;w=786;y0=210;h=470
        text(x0,170,'启明港 → '+('麦穗站：天体绕行' if r['destination']=='meadow' else '青禾港：地表进近'),23)
        d.rounded_rectangle((x0,y0,x0+w,y0+h),12,fill='white',outline='#d8dfe6')
        s=r['samples'];p=project([a['position'] for a in s]);old=project([a['legacyPosition'] for a in s])
        lo=np.minimum(np.minimum(p.min(0),old.min(0)),[-radius,-radius]);hi=np.maximum(np.maximum(p.max(0),old.max(0)),[radius,radius])
        scale=min((w-70)/(hi[0]-lo[0]),(h-65)/(hi[1]-lo[1]));mid=(lo+hi)/2
        def xy(a):return (x0+w/2+(a[0]-mid[0])*scale,y0+h/2-(a[1]-mid[1])*scale)
        cx,cy=xy([0,0]);rr=radius*scale
        d.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),fill='#e3e9df',outline='#adbfa5',width=2)
        d.line([xy(a) for a in old],fill=orange,width=3)
        d.line([xy(a) for a in p],fill=blue,width=4)
        for a in [p[0],p[-1]]:
            xx,yy=xy(a);d.ellipse((xx-5,yy-5,xx+5,yy+5),fill='#253544')
        text(x0+14,y0+h-29,'三维正交投影；圆为农业行星，遮挡深度未绘制',17,'#566675')
        bx=x0+65;by=760;bw=w-90;bh=235
        times=np.array([a['t'] for a in s]);vel=np.linalg.norm([a['velocity'] for a in s],axis=1)
        maxlog=math.ceil(math.log10(vel.max()/1000+1)*2)/2
        def speedxy(t,v):return (bx+t/times[-1]*bw,by+bh-math.log10(v/1000+1)/maxlog*bh)
        text(x0,708,'候选速度曲线（km/s，对数刻度）',20)
        for tick in (0,1,10,100,1000,10000):
            if math.log10(tick+1)>maxlog:continue
            yy=by+bh-math.log10(tick+1)/maxlog*bh;d.line((bx,yy,bx+bw,yy),fill='#dce3e8',width=1)
            text(x0,yy-12,str(tick),17)
        for frac in (0,.25,.5,.75,1):
            xx=bx+frac*bw;text(xx-15,by+bh+10,str(round(frac*times[-1]))+'s',17)
        d.line([speedxy(t,v) for t,v in zip(times,vel)],fill=blue,width=4)
    text(40,1067,'尚未接入正式飞行：真实船体扫掠、手动接管和第一／第三人称实机体验仍待验。',20)
    img.save(OUT/'flight-path255-cpu-preview.png')
def main():
    assert sys.argv[1:]==['--finish']
    runs=sorted(OUT.glob('runtime-*/status.json'))
    assert runs
    run=runs[-1].parent;status=read(run/'status.json')
    assert status['task']=='MAIN255' and status['state']=='completed' and status['passed'] and status['productionUnchanged'] and status['pid'] is None
    report=read(run/'flight-path255-verification.json')
    assert report['passed'] and len(report['routes'])==20 and len(report['previewRoutes'])==2
    # This host is reused; count only audits explicitly executed by this scope,
    # never historical reports copied alongside the current raw evidence.
    current=('client-integration','stellar-client','route-preview','transport-chain','transit-presentation',
             'farm-trade','mine-trade','engineer','engineer-runtime','repair230','interface225','interface226',
             'encounter242','encounter252','flight-path255')
    checks=[run/(n+'-verification.json') for n in current]
    assert all(read(p)['passed'] for p in checks)
    for n in ('build','integration'):
        safety=read(run/(n+'-safety.json'))
        assert safety['normalToken'] and safety['windows']==0 and safety['endpoints']==0 and safety['samples']>0
    diagram(report)
    source=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
    paths=[source/'Public/WayfarerFlightPath.h',source/'Private/WayfarerFlightPath.cpp',source/'Private/WayfarerFlightPathAudit.cpp',source/'Private/WayfarerClientAuditCommandlet.cpp']
    review=dict(task='MAIN255',passed=True,nativeCpuVerified=True,runtimeEvidence=str(run),host=status['host'],candidateOnly=True,
        checks=len(report['checks']),routes=len(report['routes']),regressionReports=len(checks),testEnvelopeRadiusMetres=report['testEnvelopeRadiusMetres'],
        source={str(p.relative_to(LAB)):sha(p) for p in paths},reportSha256=sha(run/'flight-path255-verification.json'),
        productionUnchanged=status['productionUnchanged'],personalSaveAccessed=False,unityChanged=False,claudeSourceChanged=False,
        rules2Changed=False,installed=False,gpuVerified=False,desktopUpdated=False,installedBaseline='MAIN238',desktopBaseline='MAIN233-r2',
        preview=dict(path=str(OUT/'flight-path255-cpu-preview.png'),kind='CPU native data diagram; not gameplay screenshot'),
        limits=['20 m spherical test envelope is not a certified K-01 geometry sweep','No port mesh / mechanism sweep',
            'Not selected by live departure or campaign saves; rules2 and its signatures unchanged',
            'Absolute-epoch replay passed; live pause/manual/autopilot handoff adapter not connected',
            'Velocity / acceleration / turn rates are diagnostic; physical and gameplay tuning pending',
            'No GPU / Slate / complete gameplay acceptance or installation'],
        next=['Integrate versioned candidate replay and continuous manual/autopilot handoff in isolated gameplay',
              'Validate actual K-01 sweeps and turn/acceleration limits',
              'Review WORLD01 when a frozen staging package is delivered; then first/third-person flight acceptance'])
    write(OUT/'review.json',review);write(LAB/'Docs/ArtContracts/FLIGHT-main255-path-review.json',review)
    print(json.dumps({k:review[k] for k in ('passed','checks','routes','regressionReports','runtimeEvidence')},ensure_ascii=False))
if __name__=='__main__':main()
