"""Integrate only accepted private signs; calibrate the industrial-only light."""
import json,shutil,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import insert_before
E=L/'Automation/Evidence/Review502';H=L/'Automation/Work/Release382Assets';S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
def main():
    rows=[]
    def save(p,data):
        q=E/'before'/p.relative_to(L);assert not q.exists();q.parent.mkdir(parents=True,exist_ok=True)
        if p.exists():shutil.copy2(p,q)
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        rows.append(dict(path=p.relative_to(L).as_posix(),before=sha(q) if q.exists() else None,after=sha(p)))
    a=read(E/'native/assets.json');assert a['passed'];assets=read(L/'Automation/Evidence/Review500/asset-integration.json')
    for n,h in a['assets'].items():
        assert sha(H/n)==h and not (L/n).exists();save(L/n,(H/n).read_bytes());assets['assets'][n]=h
    p=L/'Content/Industrial495/Data/assembly.json';d=read(p)
    for r in d['pieces']:
        if r['id'] in ('industrial_exchange/interior/021','industrial_exchange/interior/022'):
            r['asset']='/Game/Industrial495/Interior/SM_W06I_SignBlade_'+('Berth' if r['id'].endswith('021') else 'Trade')
    save(p,json.dumps(d,ensure_ascii=False,indent=2).encode('utf8'));assets['data'][p.relative_to(L).as_posix()]=sha(p)
    write(E/'asset-integration.json',assets)
    p=S/'WayfarerStationInterior.cpp';b=p.read_text('utf8');assert b.count('L->SetIntensity(600);')==1
    save(p,b.replace('L->SetIntensity(600);','L->SetIntensity(60);').encode())
    p=S/'WayfarerHall501Audit.inl';b=p.read_text('utf8')
    b=b.replace('View==0?FVector(-600,10150,5):FVector(-316,10710,5)','View==0?FVector(0,9960,5):View==1?FVector(-316,10710,5):FVector(-316,10760,5)')
    b=b.replace('View==0?FVector(50,10950,-30):FVector(-316,10940,-65)','View==0?FVector(0,10905,55):View==1?FVector(-316,10940,-65):FVector(0,9905,80)')
    b=b.replace('View==0?TEXT("industrial-hall-entry"):TEXT("industrial-hall-counter")','View==0?TEXT("industrial-hall-entry"):View==1?TEXT("industrial-hall-counter"):TEXT("industrial-hall-berth")')
    b=b.replace('if(++View==2)','if(++View==3)');save(p,b.encode())
    p=L/'Tools/UI298/release.py';b=p.read_text('utf8');a="'Review500/asset-integration.json' if version>=501 else"
    assert b.count(a)==1;save(p,b.replace(a,"'Review502/asset-integration.json' if version>=502 else "+a).encode())
    p=L/'Tools/Session370/capture.py';b=p.read_text('utf8')
    b=b.replace("r.get('baseVersion') == 501","r.get('baseVersion') in (501,502)")
    b=b.replace("(1 if phase==108 else 2)","(1 if phase==108 else 3 if r.get('baseVersion')==502 else 2)")
    b=b.replace('if version==501:return','if version in (501,502):return')
    b=b.replace('normal_roots = {',"normal_roots = {\n            (LAB/'Automation/Evidence/Review502/normal').resolve(): (502, 'Review502'),")
    b=b.replace('normal_version in (494,497,498,499,501)','normal_version in (494,497,498,499,501,502)').replace('normal_version in (497,498,499,501)','normal_version in (497,498,499,501,502)')
    save(p,b.encode())
    # Exact reviewed visual-only assets: geometry/normal/collision equality was measured.
    p=L/'Tools/Workflow/plan.py';b=p.read_text('utf8');allowed={r['path'].lower():r['after'] for r in rows if r['path'].endswith('.uasset') or r['path'].endswith(('assembly.json','WayfarerStationInterior.cpp'))}
    a="    if '/config/' in '/'+path: return 'core'";assert b.count(a)==1
    b=b.replace(a,"    signs502="+repr(allowed)+"\n    if path in signs502 and (LAB/str(name)).is_file() and digest(LAB/str(name))==signs502[path]: return 'visual'\n"+a);save(p,b.encode())
    write(E/'integration.json',dict(task='MAIN502',files=rows,installed=False,scope='Two private signs, 600 to 60 cd industrial-only calibration, three fixed read-only views. Geometry, navigation, economy, saves, north and exposure unchanged.'))
    write(L/'Automation/Evidence/Review500/visual-blocker.json',dict(passed=False,reason='600 cd ordinary 720p washed out hall floor, walls and counter colors; stop 1080, retain originals; no installation.',nextCandidate='MAIN502',personalSaveAccessed=False))
    block='''## MAIN502 · 工业港导向与最后光度校准（Codex，2026-11-13）

MAIN500两块导向牌36文件身份及原始节点边界通过，隔离导入/重开完成后只替换工业港021/022。MAIN501普通720货梯加载与原生绑定通过；大厅600cd实拍偏亮，停止该版1080和发布。改工业港四灯60cd，曝光/北辰不动；冻结作者包不修改。

MAIN502合并两牌及光度修正，只验入口交易牌、柜台材质、回望泊位牌与C03甲板两档8图；复用MAIN499完整制造/跨星系/柜台拒写重试/装卸/步行/跨进程证据，不重跑。通过后统一更新桌面与编辑器，当前仍483。个人存档完全不访问，Unity/冻结包保留，无窗口/OS输入。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):insert_before(p,'## MAIN501 · 大厅材质与实拍阻断修复',block,identity='## MAIN502 · 工业港导向与最后光度校准')
    print('MAIN502 bounded integration ready.')
if __name__=='__main__':main()
