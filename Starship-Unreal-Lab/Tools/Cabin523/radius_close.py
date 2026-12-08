"""Close the inspected, unsuccessful radius diagnostic and restore its entrypoints."""
import hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cabin523';O=E/'terminal/shipping/1080'
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'radius-closeout.json').exists()
    r=read(O/'status.json');m=read(O/'phase-108.json')['presentationMetrics']
    assert r['passed'] and r['pid'] is None and not r['testOnly'] and m['lightRestored']
    assert r['sha256']==read(E/'normal/plan.json')['normalExecutableSHA']
    assert len(m['samples'])==2
    a,b=m['samples'];assert [a['sourceRadiusCm'],a['softSourceRadiusCm'],b['sourceRadiusCm'],b['softSourceRadiusCm']]==[12,24,2,0]
    for key in ('state','camera','rotation','fov','candela'):assert a[key]==b[key]
    images=[dict(path=str(O/x['file']),sha256=sha(O/x['file']),height=1080,state=x['file'].removesuffix('.png')) for x in m['samples']]
    assert {Path(x['path']).name:x['sha256'] for x in images}==read(O/'originals.json')
    write(E/'radius-review.json',dict(task='MAIN523',ordinaryClient=True,clientSHA256=r['sha256'],
        executionPassed=True,visualAccepted=False,directlyInspected=True,images=images,
        finding='The broad ceiling hotspot remains; console and seat separation is effectively unchanged. A smaller source alone is not a cabin improvement.',
        decision='Stop this radius-only experiment. No 720 capture, asset installation or desktop replacement.',
        limitations=['One docked stairs view; does not identify all sources of the lighting imbalance.',
                    'Transient HUD text differs between the two timestamps; it is not used to assess the scene.'],
        frozenPackagesChanged=False,personalSaveAccessed=False,unityChanged=False))
    rows=read(E/'radius-source-integration.json')['files']
    assert all(sha(L/x['path'])==x['afterSHA256'] for x in rows)
    for x in rows:
        p=L/x['path'];backup=E/'radius-tested-source'/x['path'];backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes())
    for x in rows:
        p=L/x['path']
        if x['beforeSHA256'] is None:
            assert p.resolve()==(L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerRadius523Audit.inl').resolve()
            p.unlink()
        else:
            prior=Path(x['rollback']);assert sha(prior)==x['beforeSHA256'];p.write_bytes(prior.read_bytes())
    assert all((sha(L/x['path']) if (L/x['path']).exists() else None)==x['beforeSHA256'] for x in rows)
    desktop=read(L/'Automation/Evidence/Joints522/desktop-installation.json')
    assert sha(Path(desktop['executable']))==desktop['executableSha256']
    assert all(sha(Path(x['path']))==x['sha256'] for x in desktop['links'])
    write(E/'radius-originals-for-claude.json',dict(task='MAIN523',ordinaryClient=True,clientSHA256=r['sha256'],images=images,acceptedForInstallation=False))
    write(E/'radius-closeout.json',dict(task='MAIN523',sourceRestored=True,ownProcessExited=True,desktopVersion=522,
        desktopSHA256=desktop['executableSha256'],installed=False,reviewSHA256=sha(E/'radius-review.json'),goalComplete=False))
    progress=read(E/'engineering-progress.json');progress['radiusDiagnostic']='Ordinary 1080p pair rejected: hotspot and dark structures essentially unchanged; observer source restored, no 720/install.'
    progress['remaining']=['C03 cabin lighting balance and small front-right gap','Connect existing pump work pose to real cold-chain job','Remaining long-term art stages']
    write(E/'engineering-progress.json',progress)
    block='''半径诊断收口：普通客户端 MAIN523（66ae7824…）同一楼梯机位1080p前后两张，仅将 cockpit_ambient 的 SourceRadius/SoftSourceRadius 从12/24改为2/0厘米，位置、4.9cd、曝光和资产不变。实拍亮斑仍在，台体/座椅暗部分层没有明显改善，拒绝这条单变量路线；不补720、不安装、不继续试相近半径。全部临时观察入口恢复原SHA，运行时灯光与桌面仍MAIN522，程序已退出。原图与SHA见Cabin523/radius-originals-for-claude.json；不把该局部阴性结果称为照明已修复。下一项是现有泵组动作接线，Claude本轮无返修、重渲或新动画任务。'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        raw=p.read_bytes();text=raw.decode('utf-8');marker='## MAIN522 · P24前舱接缝已安装'
        assert text.count(marker)==1 and '半径诊断收口：普通客户端 MAIN523' not in text
        text=text.replace(marker,block+'\n\n'+marker,1);md.atomic_write(p,md.crlf(text),expected=raw)
    p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();text=raw.decode('utf-8')
    start=text.index('下一动作：P24已');end=text.index('\r\n\r\nMAIN517：',start)
    text=text[:start]+'下一动作：P24桌面MAIN522保持。P25只读分析已验收并停止，无新资源需求；现装点光半径12/24→2/0厘米的普通1080p对照无明显收益，同样停止且未安装。工程继续把已原生量准的泵组接触动作接入实际冷链工单，仅更换阶段伸臂，不改维修时长；C03照明与右前小缺口仍未解决，长期目标保持活动。'+text[end:]
    md.atomic_write(p,md.crlf(text),expected=raw)
    print('Radius diagnostic rejected and restored; desktop MAIN522 retained.')
if __name__=='__main__':main()
