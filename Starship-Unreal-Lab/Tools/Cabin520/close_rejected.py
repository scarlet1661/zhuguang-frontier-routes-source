"""Reject the single-light gain after ordinary 1080p comparison; restore only our delta."""
import sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
from record import HEAD,BLOCK

def main():
    assert not (E/'closeout.json').exists()
    r=read(O/'client1080.json');assert r['passed'] and r['pid'] is None and not r['testOnly']
    out=Path(r['output']);native=read(out/'phase-108.json');m=native['presentationMetrics']
    assert m['passed'] and m['normalEntry'] and m['lightRestored'] and m['installedAssets']
    assert all(abs(x['candela']-(9.8 if x['after'] else 4.9))<.001 for x in m['samples'])
    images=[dict(height=1080,state=n,path=str(out/(n+'.png')),sha256=sha(out/(n+'.png'))) for n in STATES]
    from PIL import Image
    import numpy as np
    # Descriptive measurement of the already observed ceiling hotspot; no pass/fail threshold.
    glare={}
    for n in ('stairs-before','stairs-after'):
        a=np.asarray(Image.open(out/(n+'.png')).convert('RGB'))[0:220,600:1300]
        glare[n]=dict(region=[600,0,1300,220],pixelsAllRgbAtLeast240=int((a.min(axis=2)>=240).sum()))
    review=dict(task='MAIN520',ordinaryClient=True,sha256=r['sha256'],executionPassed=True,visualAccepted=False,
        directlyInspected=True,images=images,glareObservation=glare,
        findings=['Native runtime confirmed 4.9/9.8 cd and restored the latter; the input did apply.',
            'At normal approach view the large dark front/bottom connection area gains little useful separation.',
            'Seated centre pillar becomes brighter; displays and hangar beyond the glass remain readable.',
            'Stair view ceiling hotspot expands; dark lower structures remain dark. Broadening brightness alone is not the desired visual improvement.'],
        decision='Reject intensity-only candidate, restore MAIN519. No 720p capture or installation warranted.',
        next='Keep P24 structural joints task. Investigate directional distribution of the existing ceiling fixture before any further light-gain proposal; no material repaint requested.',
        limitations=['One docked fixture and three fixed cameras, not all-flight or all-angle lighting acceptance.','This rejects one gain proposal; does not establish the sole root cause of the dark cabin.'])
    write(E/'review-rejected.json',review)
    records=read(E/'source-integration.json')['files']
    # Refuse to undo intervening edits. Copy the rejected input before restoring its recorded predecessor.
    assert all(sha(L/x['path'])==x['afterSHA256'] for x in records)
    for x in records:
        p=L/x['path'];backup=E/'rejected-source'/x['path'];backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes())
    for x in records:
        p=L/x['path']
        if x['beforeSHA256'] is None:
            assert p.resolve().is_relative_to((L/'Plugins/WayfarerRuntime/Source').resolve()) and p.name=='WayfarerCabin520Audit.inl'
            p.unlink()
        else:
            b=Path(x['rollback']);assert sha(b)==x['beforeSHA256'];p.write_bytes(b.read_bytes())
    assert all((sha(L/x['path']) if (L/x['path']).exists() else None)==x['beforeSHA256'] for x in records)
    desktop=read(L/'Automation/Evidence/Closure519/desktop-installation.json')
    assert sha(Path(desktop['executable']))==desktop['executableSha256']
    assert all(sha(Path(x['path']))==x['sha256'] for x in desktop['links'])
    new=HEAD+'''

长期美术目标阶段一的单变量实验已完成，结论不采用。普通MAIN520（7049df60…）在独立合成档中实际核对cockpit_ambient为4.9/9.8cd，1080p走近/坐姿/楼梯六张原图已直接审阅。加亮使中间窗柱和顶棚更亮，前舱下部暗区辨识收益有限，楼梯机位顶棚亮斑扩大；这不是所需的整体改善。只完成1080p筛选，按无明显收益停止，不补无价值720p、不发布。

运行字段与本轮专用观察入口及共享工具改动已逐文件按原SHA恢复到MAIN519；拒绝候选源码、132.21秒封包回执、六张原图及GPU记录保留在Automation/Evidence/Cabin520。桌面仍MAIN519且快捷方式/存档参数未变；存档、Unity和冻结包未改。新增灯数/网格/贴图为0，未修改曝光、灯位或其它灯。本轮没有证明暗部的唯一根因；下一照明方案应先处理现有灯具配光和顶棚亮斑，不继续盲目加亮。

Claude继续MAIN519已派P24完整接缝和engineering机器人接触映射备用，范围不变，无本次作者返修或重包。当前已见source-p24-cockpit-joints，尚无冻结候选。工程下一项可在原灯位上比较有方向的配光；P24交齐后只验新增结构，不重复P23和材质验收。长期目标保持活动，阶段一未完成。
'''
    old=md.crlf(BLOCK).strip(b'\r\n')+b'\r\n\r\n';newbytes=md.crlf(new).strip(b'\r\n')+b'\r\n\r\n'
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        raw=p.read_bytes();assert raw.count(old)==1;md.atomic_write(p,raw.replace(old,newbytes,1),expected=raw)
    roadmap=L/'Docs/美术资源与优化清单.md';raw=roadmap.read_bytes()
    old='工程保持灯光/曝光并查实际暗部原因。'
    new='MAIN520单灯加亮已在1080p对照否决并恢复，保持原灯/曝光；后续先查配光与顶棚亮斑。'
    assert raw.count(old.encode())==1;md.atomic_write(roadmap,raw.replace(old.encode(),new.encode(),1),expected=raw)
    write(E/'closeout.json',dict(task='MAIN520',state='rejected-and-restored',reviewSHA256=sha(E/'review-rejected.json'),
        sourceRestored=True,desktopVersion=519,desktopSHA256=desktop['executableSha256'],ordinaryClientExited=True,
        screenshots=6,height=1080,capture720NotNeededForRejectedCandidate=True,installed=False,
        personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False,goalComplete=False))
    print('Rejected gain restored; desktop MAIN519 unchanged. Ordinary evidence retained.')
if __name__=='__main__':main()
