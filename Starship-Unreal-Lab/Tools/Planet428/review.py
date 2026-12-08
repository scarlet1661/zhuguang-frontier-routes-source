"""Record reviewed WORLD04 frames without modifying immutable author packages."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
E = LAB / 'Automation/Evidence/Planet428'
sys.path.insert(0, str(LAB / 'Tools'))
from Session370.capture import read, write, sha


def main():
    build = read(E / 'shipping/build.json')
    assert build['testOnly'] and build['hostRestored'] and not build['installed']
    expected = {f'{site}-{view}.png' for site in ('outer_hub', 'belt_mine', 'silent_relay')
                for view in ('arrival', 'overview')}
    images, reports = [], []
    for height in (720, 1080):
        folder = E / 'shipping' / str(height)
        status, report, index = (read(folder / name) for name in
                                 ('status.json', 'phase-108.json', 'originals.json'))
        assert status['passed'] and report['passed'] and status['sha256'] == build['sha']
        assert status['exitCode'] == 0 and status['pid'] is None
        assert status['nativeWindows'] == 0 and not status['osInput']
        assert not status['personalSaveAccessed'] and status['testOnly']
        assert set(index) == expected
        samples = {row['file']: row for row in report['presentationMetrics']['samples']}
        assert set(samples) == expected
        for name in sorted(index):
            path = folder / name
            assert sha(path) == index[name], path
            sample = samples[name]
            images.append(dict(path=str(path), sha256=index[name], height=height,
                               site=sample['site'], view=name.split('-')[1].split('.')[0],
                               camera=sample['camera'], rotation=sample['rotation'], fov=sample['fov']))
        reports.append(dict(height=height, path=str(folder / 'phase-108.json'),
                            sha256=sha(folder / 'phase-108.json'), status=str(folder / 'status.json')))
    author = read(E / 'world04-review.json')
    assert sha(Path(author['package']) / 'SHA256SUMS.txt') == author['packageSHA256']
    installed_exe = LAB / 'Builds/Wayfarer-Playable-273/Windows/WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
    assert sha(installed_exe) == '70ccaf727c4b0abce53cc987e904d55299ce5d099beeae16b61733c6c4395076'
    scope = ('同一测试Shipping、MAIN425完整地图、独立合成档；正常导航到达三地点后，固定观察机位拍进场方向和总览。'
             '航行模拟加速，不是手动驾驶、正常玩家追尾视角、连续运动或整船同框对比验收。行星表面候选未在本组图中开启。')
    originals = dict(task='MAIN428', actualPackagedClient=True, testOnly=True,
                     clientSHA256=build['sha'], packageSHA256=author['packageSHA256'],
                     scope=scope, images=images, reports=reports, personalSaveAccessed=False)
    write(E / 'originals-for-claude.json', originals)
    visual = dict(task='MAIN428', passed=True, acceptance='WORLD04 P0 greybox only',
                  actualPackagedClient=True, testOnly=True, installed=False,
                  clientSHA256=build['sha'], scope=scope, images=images, reports=reports,
                  observations=[
                      '北辰的储罐/集装箱与服务塔、砾环的矿岩/加工设备、寂静中继的倾斜天线/太阳板轮廓，在两档进场和总览中可区分。',
                      '12张原图均已人工审阅；未见明显轴向错置、部件脱开或新增结构挡住既定进场通道。',
                      '寂静中继进场观察机位裁到顶部天线；总览包含完整塔身。属本组固定观察构图，不列模型返修。',
                      '灰材质、低面数岩体及大面积空地属于P0边界，不宣称最终质感或世界内容完成。'],
                  authorBlockers=[], remaining=[
                      '正常客户端定向接入、发布及桌面/编辑器更新。',
                      '站内步行和服务路径属于WORLD05；高空悬垂任意姿态绕飞未覆盖。',
                      '这组固定远景不含整船同框，不作为船体可见性或普通追尾相机的通过证据。',
                      '真实星球远近景/大气衔接、任意地表手动访问仍待工程。'],
                  nativeWindows=0, osInput=False, personalSaveAccessed=False)
    write(E / 'world04-visual-review.json', visual)
    author['gpuVerified'] = True
    author['visualReview'] = dict(path=str(E / 'world04-visual-review.json'),
                                  sha256=sha(E / 'world04-visual-review.json'), scope=scope)
    author['originals'] = dict(path=str(E / 'originals-for-claude.json'),
                              sha256=sha(E / 'originals-for-claude.json'))
    author['engineeringPending'] = visual['remaining']
    author['installed'] = False
    for path in (E / 'world04-review.json', LAB / 'Docs/ArtContracts/ART-WORLD-04-outer-belt-main428-review.json'):
        write(path, author)
    state = read(E / 'work-state.json')
    state['authorProgress'] = 'WORLD04 CPU/native/105-instance physics and two-resolution Shipping greybox review passed; no author blockers. WORLD05 continues.'
    state['world04GpuVerified'] = True
    state['gpuVerified'] = False  # Whole-planet candidate has not been visually accepted.
    state['remaining'] = ['near/far rendering and atmosphere continuity',
                          'general planet manual access beyond existing local-port domain',
                          'planetary GPU review', 'normal release and desktop/editor update']
    state['evidence']['world04Visual'] = 'world04-visual-review.json'
    state['evidence']['originals'] = 'originals-for-claude.json'
    write(E / 'work-state.json', state)
    passage = ('Claude WORLD04已交齐并冻结（60032a62…、53文件），只读27/27、29个新FBX原生导入和重开通过。'
               '105实例装配与两档Shipping实拍验收通过，无作者阻断。无玩家游戏且连续20秒低GPU后，'
               '以私有测试程序60db41c3…、MAIN425完整地图完成三站正常导航到达，每站进场方向/总览各一张，共12张原图；已全部审阅。'
               '三种职责轮廓可分，未见明显装配错置或进场通道被新增件遮挡；固定远景不含整船同框，不作为普通追尾相机、'
               '手动驾驶或连续运动认证。灰材质/低模属于P0，不称最终美术完成。行星候选未在本组图中开启，星球远近衔接仍待验。'
               '原图与SHA：Planet428/originals-for-claude.json；工程回执：ART-WORLD-04-outer-belt-main428-review.json。'
               '作者包三个标记原样保持，回执单独记录工程验收。原生局部Yaw+90只换算一次，WORLD02复用LOD2；工具失败日志保留。')
    footer = ('本轮作者资源验收已完成，正式安装/发布尚未执行，桌面与编辑器仍MAIN425；不能安装测试程序。'
              '所有测试进程已退出，未访问个人存档、未改Unity或冻结包。清理重复回退二进制918,212,547字节（约876MiB），'
              '完整回退、热编译缓存、失败证据及原图保留。总体星球目标继续见work-state，不将本次灰盒通过当作整体目标完成。')
    for path in (LAB / 'Docs/ArtRequests.md', LAB.parent / 'Starship-Interior/docs/并行开发.md'):
        text = path.read_text('utf-8-sig')
        head, tail = text.split('## MAIN427', 1)
        start = head.index('Claude WORLD04已交齐')
        end = head.index('\n\n给Claude', start)
        head = head[:start] + passage + head[end:]
        if footer not in head:
            head = head.rstrip() + '\n\n' + footer + '\n\n'
        path.write_text(head + '## MAIN427' + tail, 'utf8')
    path = LAB / 'Docs/美术资源与优化清单.md'
    text = path.read_text('utf-8-sig')
    start = text.index('MAIN428：')
    end = text.index('\n\n', start)
    text = text[:start] + ('MAIN428：WORLD04三地点外部灰盒60032a62…已完成CPU、29件原生重开、105实例碰撞/中心线扫掠及两档Shipping固定机位实拍，'
                           '无作者返修；尚未正式安装，桌面/编辑器MAIN425保持。下一主要阶段继续WORLD05北辰一层站内P0，'
                           '备用同包复用模块与短导向，范围不变。回执和12张原图SHA见Planet428，不重复外部出包。') + text[end:]
    path.write_text(text, 'utf8')
    path = E / 'claude-prompt.txt'
    lines = path.read_text('utf-8-sig').splitlines()
    lines[1] = ('WORLD04 staging-p0（60032a62…）已通过只读、原生导入/重开、105实例接触/中心线离港扫掠与720p/1080p灰盒实拍，'
                '无作者阻断返修。12张原图路径与SHA见Planet428/originals-for-claude.json，供只读参考。'
                '不重渲、不重包、不增加PBR或LOD；任意姿态绕飞、正式接入及发布由Codex继续。')
    path.write_text('\n'.join(lines) + '\n', 'utf8')
    print('WORLD04 review recorded: 12 originals, no author blockers; desktop 425 unchanged; whole-planet goal remains in progress.')


if __name__ == '__main__':
    main()
