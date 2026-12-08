"""Fixed MAIN256 receipt; only the latest completed native CPU run is eligible."""
from pathlib import Path
import hashlib,json,sys,math
from PIL import Image,ImageDraw,ImageFont
LAB=Path(__file__).resolve().parents[1]
OUT=LAB/'Automation/Evidence/FlightPilot256-20261030'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def preview(r):
    # Evidence diagram, never presented as a screenshot or an art render.
    im=Image.new('RGB',(1480,850),'#f1f4f6');d=ImageDraw.Draw(im)
    fs={n:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n) for n in (19,23,30,38)}
    def txt(x,y,t,n=23,c='#263846'):d.text((x,y),t,font=fs[n],fill=c)
    txt(40,24,'连续航路：手动与导航接管验收',38)
    txt(42,82,'原生 CPU 数据简报 · 不是游戏截图 · 未安装到正式客户端',23)
    phases={0:'导航航行',1:'沿航路减速',2:'手动驾驶',3:'手动减速',4:'返回航路',5:'重新加速',6:'进入当地进近'}
    rows=r['samples'];yy=148
    for i,s in enumerate(rows[:8]):
        d.rounded_rectangle((40,yy,1440,yy+62),8,fill='white')
        txt(60,yy+15,f'{i+1:02d}   '+phases[s['mode']])
        txt(500,yy+15,f"速度 {s['speed']:,.2f} m/s",19)
        txt(900,yy+15,f"偏离航路 {s['offset']:,.2f} m",19)
        yy+=73
    txt(42,760,'暂停、打开面板、保存失败与独立重开；复用原起降、门梯、装卸和结算流程',23)
    txt(42,804,'保持原航程时长；加速度与转弯手感未定案，真实图形验收仍待 GPU 空闲。',19)
    im.save(OUT/'flight-pilot256-cpu-preview.png')
def main():
    assert sys.argv[1:]==['--finish']
    run=sorted(OUT.glob('runtime-*/status.json'))[-1].parent;s=read(run/'status.json')
    assert s['task']=='MAIN256' and s['state']=='completed' and s['passed'] and s['productionUnchanged'] and s['pid'] is None
    names=('client-integration','stellar-client','route-preview','transport-chain','transit-presentation','farm-trade','mine-trade','engineer','engineer-runtime','repair230','interface225','interface226','encounter242','encounter252','flight-path255','flight-pilot256')
    assert all(read(run/(n+'-verification.json'))['passed'] for n in names)
    for n in ('build','integration'):
        g=read(run/(n+'-safety.json'));assert g['normalToken'] and g['windows']==0 and g['endpoints']==0 and g['samples']>0
    r=read(run/'flight-pilot256-verification.json');assert len(r['trips'])==2 and all(x['passed'] for x in r['trips'])
    geometry=read(run/'client-integration-verification.json')['surfacePort']['geometry']
    hull_radius=math.sqrt(sum(max(abs(a),abs(b))**2 for a,b in zip(geometry['hullMinCm'],geometry['hullMaxCm'])))/100
    assert geometry['ready'] and hull_radius<20
    before=read(run/'production-before.json');assert before==read(run/'production-after.json')
    sources={p:h for p,h in before.items() if '/Source/' in p}
    assert all(sha(LAB/p)==h for p,h in sources.items()),'Source changed after verified build'
    preview(r)
    result=dict(task='MAIN256',passed=True,nativeCpuVerified=True,runtimeEvidence=str(run),host=s['host'],productionUnchanged=True,
        candidateOnly=True,admission='Session.SmoothFlightCandidate, false by default; isolated fixed FlightPilot256 fixture only',
        rules3='versioned control state and continuous path; no automatic rules2 conversion',rules2Changed=False,
        checks=len(r['checks']),regressionReports=len(names),reopens=r['reopens'],trips=r['trips'],clearanceCalls=r['clearanceCalls'],
        actualExistingHullRadiusMetres=hull_radius,systemTestRadiusMetres=20,
        source=sources,reportSha256=sha(run/'flight-pilot256-verification.json'),personalSaveAccessed=False,unityChanged=False,claudeSourceChanged=False,
        installed=False,gpuVerified=False,desktopUpdated=False,installedBaseline='MAIN238',desktopBaseline='MAIN233-r2',
        preview=dict(path=str(OUT/'flight-pilot256-cpu-preview.png'),kind='native CPU checkpoints; not gameplay screenshot'),
        limits=['20 m system-space sphere covers the measured existing hull bound; future attachments and mechanism extremes are not certified',
                'Actual local map uses the existing conservative full-hull box with candidate full quaternion sweep',
                'All-route/obstacle extremes and final acceleration/turn-rate tuning are not complete',
                'No GPU, visual occlusion, user-input feel or desktop installation approval'],
        next=['Complete angular-rate and live frame presentation tuning with measured feedback','Review WORLD01 only after frozen staging delivery','Use guarded Shipping visual flight acceptance when no player game is running'])
    write(OUT/'review.json',result);write(LAB/'Docs/ArtContracts/FLIGHT-main256-pilot-review.json',result)
    print(json.dumps({k:result[k] for k in ('passed','checks','regressionReports','reopens','runtimeEvidence')},ensure_ascii=False))
if __name__=='__main__':main()
