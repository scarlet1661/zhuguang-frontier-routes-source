"""Close the second bounded light trial using its real ordinary-client images."""
import sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
from record import HEAD,BLOCK

def main():
    assert not (E/'closeout.json').exists()
    r=read(O/'client1080.json');out=Path(r['output'])
    m=read(out/'phase-108.json')['presentationMetrics']
    assert r['passed'] and r['pid'] is None and not r['testOnly']
    assert m['passed'] and m['normalEntry'] and m['lightRestored']
    assert len(m['samples'])==3 and all(abs(x['candela']-9.8)<.001 for x in m['samples'])
    base=L/'Automation/Evidence/Cabin520/terminal/shipping/1080'
    images=[dict(state=n,candidate=str(out/(n+'.png')),candidateSHA256=sha(out/(n+'.png')),
                 baseline=str(base/(n+'-before.png')),baselineSHA256=sha(base/(n+'-before.png'))) for n in STATES]
    write(E/'review-rejected.json',dict(task='MAIN521',ordinaryClient=True,sha256=r['sha256'],executionPassed=True,
        visualAccepted=False,directlyInspected=True,images=images,
        findings=['The downward spotlight eliminates the large bright ceiling patch.',
                  'The stair view loses nearly all readable ceiling and upper-frame structure.',
                  'Approach console and seat separation is not materially improved; lower dark joints remain dark.',
                  'Seated window and displays remain clear, but the centre pillar becomes darker.'],
        decision='Reject: redistributing light alone is not a net cabin improvement. This is attempt 2/2; stop this batch, restore MAIN519.',
        next='Review P24 geometry using the unchanged accepted light. No third light variant, repaint or additional lamp task.',
        limitations=['Docked synthetic fixture, three fixed views at 1080p, not an all-flight lighting review.']))
    rows=read(E/'source-integration.json')['files']
    assert all(sha(L/x['path'])==x['afterSHA256'] for x in rows)
    for x in rows:
        p=L/x['path'];b=E/'rejected-source'/x['path'];b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(p.read_bytes())
    for x in rows:
        p=L/x['path']
        if x['beforeSHA256'] is None:
            assert p.resolve().is_relative_to((L/'Plugins/WayfarerRuntime/Source').resolve()) and p.name=='WayfarerCabin521Audit.inl'
            p.unlink()
        else:
            b=Path(x['rollback']);assert sha(b)==x['beforeSHA256'];p.write_bytes(b.read_bytes())
    assert all((sha(L/x['path']) if (L/x['path']).exists() else None)==x['beforeSHA256'] for x in rows)
    desktop=read(L/'Automation/Evidence/Closure519/desktop-installation.json')
    assert sha(Path(desktop['executable']))==desktop['executableSha256']
    assert all(sha(Path(x['path']))==x['sha256'] for x in desktop['links'])
    new=HEAD+'''

本批第二次也是最后一次配光尝试已完成，不采用。普通MAIN521（3c2d3ca9…）1080p三机位实际验证向下spot、原位置方向、50/78度锥角与9.8cd；原图对照复用MAIN520的4.9cd点光基线。顶棚亮斑消失，但楼梯视角顶棚/上窗框几乎全黑，台体与座椅辨识没有明显收益，整体未改善。停止本批，不补720p、不发布、不继续试第三组参数。

绑定、观察入口及共享工具已按本轮记录恢复到MAIN519原SHA；三张新图、原生回执和拒绝候选源保留Cabin521。桌面仍MAIN519，快捷方式与存档参数不变；个人存档、Unity、冻结包未改。后续P24在原灯光下验收，照明仍为阶段一未完成项，不把拒绝实验记为解决。

P24已交candidate-p24-cockpit-joints（5a3f9418…），233三角；作者说明返边仍有真实结构间隙，不能称完全封闭。工程继续只验新增网格及普通视角收益；备用机器人接触映射已交，未发新制作任务。长期目标保持活动。
'''
    old=md.crlf(BLOCK).strip(b'\r\n')+b'\r\n\r\n';bnew=md.crlf(new).strip(b'\r\n')+b'\r\n\r\n'
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        raw=p.read_bytes();assert raw.count(old)==1;md.atomic_write(p,raw.replace(old,bnew,1),expected=raw)
    p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes()
    old='MAIN520单灯加亮已在1080p对照否决并恢复，保持原灯/曝光；后续先查配光与顶棚亮斑。'.encode()
    new='MAIN520加亮与MAIN521向下聚光两次1080p对照均未获整体收益，已恢复原灯/曝光；停止本批参数尝试，P24交齐后继续空间验收。'.encode()
    assert raw.count(old)==1;md.atomic_write(p,raw.replace(old,new,1),expected=raw)
    write(E/'closeout.json',dict(task='MAIN521',state='rejected-and-restored',reviewSHA256=sha(E/'review-rejected.json'),sourceRestored=True,
          desktopVersion=519,desktopSHA256=desktop['executableSha256'],ordinaryClientExited=True,installed=False,
          capture720NotNeededForRejectedCandidate=True,attemptsUsed=2,attemptsMax=2,personalSaveAccessed=False,
          unityChanged=False,frozenPackagesChanged=False,goalComplete=False))
    print('MAIN521 rejected and source restored; desktop MAIN519 unchanged; light trial closed at 2/2.')
if __name__=='__main__':main()
