"""Record current-client visual acceptance and the unchanged desktop entry."""
import sys
import shutil
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
E = LAB / 'Automation/Evidence/Station434'
OUT = E / 'normal'
sys.path.insert(0, str(LAB / 'Tools'))
from Session370.capture import read, write, sha


def visual():
    identity = read(OUT / 'plan.json')['normalExecutableSHA']
    images = []
    for height in (720, 1080):
        receipt = OUT / f'station{height}.json'
        result = read(receipt)
        assert result['passed'] and result['pid'] is None and result['sha256'] == identity
        assert result['stationWalking'] and result['transactionRecovery'] and result['crossProcessFreight']
        for name in ('station-entry', 'station-services', 'station-return'):
            path = Path(result['output']) / (name + '.png')
            images.append(dict(height=height, state=name, path=str(path), sha256=sha(path), sourceReceipt=str(receipt)))
    review = dict(passed=True, sha256=identity, images=images,
        method='Codex directly inspected the six ordinary Shipping originals at their respective resolutions.',
        findings=[
            'The airlock and hall are lit and traversable; the ground stripe leads toward the service area.',
            'The existing F2 trade page is legible at both sizes without new control overlap or clipping.',
            'The return route, station doorway and ship stair remain visible; actual capsule movement completed in the same client.',
        ],
        limitations=[
            'Station geometry uses the accepted graybox; the author material and service-detail candidates are not installed.',
            'The path uses simulated character input and accelerated navigation in an independent save, not manual piloting.',
            'The ordinary HUD retains its existing board/seat guidance; no new wayfinding UI is claimed.',
        ])
    write(OUT / 'visual-review.json', review)
    write(E / 'originals-for-claude.json', dict(task='MAIN434', sha256=identity, images=images,
        ordinaryClient=True, graybox=True, personalSaveAccessed=False, authorAssetsChanged=False))


def desktop():
    prior = LAB / 'Automation/Evidence/Sun431/desktop-installation.json'
    record = read(prior)
    installed = OUT / 'installed.json'
    result = read(installed)
    assert result['installed'] and result['version'] == 434
    assert sha(Path(record['executable'])) == read(OUT / 'plan.json')['normalExecutableSHA']
    for link in record['links']:
        assert sha(Path(link['path'])) == link['sha256'], 'Preserve independently changed shortcuts'
    record.update(version=434, executableSha256=sha(Path(record['executable'])), programReceipt=str(installed),
        priorReceipt=str(prior), programUpdated=True, shortcutChanged=False, personalSaveAccessed=False)
    write(E / 'desktop-installation.json', record)


def editor():
    folder = E / 'editor-r1'
    plan = read(folder / 'installation-plan.json')
    installed = read(LAB / 'Automation/Evidence/runtime-candidate.json')
    build = read(Path(plan['buildStatus']))
    assert (LAB / installed['buildStatus']).resolve() == Path(plan['buildStatus']).resolve()
    assert build['state'] == 'completed' and build['exitCode'] == 0
    for name, expected in plan['sourceHashes'].items():
        assert sha(LAB / 'Plugins/WayfarerRuntime/Source' / name) == expected
        assert sha(Path(build['package']) / 'Plugins/WayfarerRuntime/Source' / name) == expected
    for row in plan['files']:
        assert sha(Path(row['target'])) == row['sha256']
    assert sha(Path(plan['config']['target'])) == plan['config']['afterSHA256']
    dll = LAB / 'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
    assert sha(dll) == installed['dllHash'].lower()
    reports = sorted((LAB / 'Automation/Evidence').glob('VerifyPlayEntry-*-status.json'), key=lambda p: p.stat().st_mtime)
    status = reports[-1]
    result = read(status)
    assert result['state'] == 'completed' and result['exitCode'] == 0
    assert status.stat().st_mtime > Path(plan['buildStatus']).stat().st_mtime
    proof = LAB / 'Automation/Evidence/play-entry-final.json'
    check = read(proof)
    assert check['passed'] and not check['personalSaveAccessed'] and not check['gameplayStarted']
    assert proof.stat().st_mtime > Path(plan['buildStatus']).stat().st_mtime
    shutil.copy2(proof, E / 'editor-entry-verification.json')
    write(E / 'editor-installation.json', dict(task='MAIN434', version=434, installed=True, verified=True,
        module=dict(path=str(dll), sha256=sha(dll)), build=plan['buildStatus'], backup=installed['backup'],
        entryVerification=str(E / 'editor-entry-verification.json'), entryVerificationStatus=str(status),
        assetsReceipt=str(folder / 'assets-installed.json'), sourceHashes=plan['sourceHashes'],
        validationScope='NullRHI default editor/map entry. Actual station gameplay uses the ordinary Shipping receipts.',
        personalSaveAccessed=False))


def complete():
    from Workflow import shared_markdown as md
    desk = read(E / 'desktop-installation.json')
    ed = read(E / 'editor-installation.json')
    assert desk['version'] == ed['version'] == 434 and ed['verified']
    assert sha(Path(desk['executable'])) == desk['executableSha256']
    assert sha(Path(ed['module']['path'])) == ed['module']['sha256']
    cleared = sum(read(E / name)['bytes'] for name in ('cleanup.json', 'cleanup-editor.json'))
    block = f'''## MAIN434 · 北辰服务区通行与服务接入（Codex，2026-11-10，已发布）

已完成下船→门梯→泊位→气闸→大厅→柜台→回船路径。实际角色胶囊连续步行，前视/距离/遮挡判定下按E打开交易或补给；共用现有服务与报价，不改费用或存档格式。离船不能启航，回船保留快捷服务。站内为17件P0加观察窗、24实例、34查询碰撞和4局部工作灯的灰盒首版；作者P1材质与四件服务细化尚未安装，不称最终美术完成。

验证：原生连续往返、拒写不改钱货、原报价重试只一次、补给/委托以及独立重开通过。使用既有外缘航次挣得7982CR的完整独立档，不读取个人档。两档普通Shipping各走连续步行、柜台采购和装货、回船、启航保存及另一进程恢复到港；每档仅入口/柜台/回船3张原图，全部逐张审阅，无新裁切或遮挡。模拟角色输入与加速航行，非人工驾驶。旧UI、维修和已验航路不重复全测。

桌面/本机可玩版更新MAIN434，普通EXE {desk['executableSha256']}；快捷方式目标、原存档参数与字节保持。Unreal编辑器同源模块 {ed['module']['sha256']}，新增24资产/装配表及StationInterior配置，默认Play地图NullRHI入口通过；该入口检查未启动玩法，实际玩法证据在普通Shipping。分发ZIP仍MAIN300，未重打。

首轮原生夹具的无驱动物理与无余额已修在验收器；未放宽存档规则。编辑器首轮旧UBTMakefile漏新CPP导致链接失败，恢复宿主后以NoUBTMakefiles重建依赖通过，失败日志在editor/、成功在editor-r1/。桌面身份记录的路径类型错误已修为Path后核对通过，不涉及安装或程序变化。

证据：Station434/native-current.json、normal/acceptance-verified.json、originals-for-claude.json（6张同版原图及SHA）、desktop-installation.json、editor-installation.json。回退保留正常431模块/配置和普通程序白名单；两批清理同哈希重复备份共{int(cleared)}字节，保留失败证据、热缓存、作者源、冻结包、Unity及存档。所有本轮测试结束，无常驻输入或窗口。

Claude candidate-service-p1（48f4f14a…）22文件、四件1744三角CPU通过，无作者阻断；台面低0.6cm/背板后退2.5cm/无人补给柜与接口相容。原生与实际灯光待独立增量验收，三个作者标记保持false，不重包重渲。下一主要任务与备用项见MAIN435契约；N374-01仍随实际UI-11交付合并。

'''
    for path in (LAB / 'Docs/ArtRequests.md', LAB.parent / 'Starship-Interior/docs/并行开发.md'):
        md.replace_section(path, '## MAIN434 · 北辰服务区通行与服务接入', '## MAIN433 · 外缘矿带首版已发布', block)
        old = path.read_bytes()
        before = 'MAIN434北辰服务路径普通客户端两档已通过并安装桌面，编辑器同步中；'.encode()
        after = 'MAIN434北辰服务路径普通客户端两档已通过，桌面与编辑器均已同步；'.encode()
        assert old.count(before) == 1
        md.atomic_write(path, old.replace(before, after, 1), expected=old)
    write(E / 'completion-audit.json', dict(task='MAIN434', stationMilestoneComplete=True,
        longTermGoalComplete=False, desktopVersion=434, editorVersion=434,
        ordinaryClientSHA256=desk['executableSha256'], editorSHA256=ed['module']['sha256'],
        newOriginals=6, temporaryBytesRemoved=int(cleared), personalSaveAccessed=False,
        gameplayValidated='Automated physical station walk, existing services, refusal/retry, cargo and cross-process navigation.',
        remaining=['Author P1 materials/service-detail integration', 'Persistent relay restoration gameplay',
                   'Ship specialization, production and second system remain future milestones']))


if __name__ == '__main__':
    {'visual': visual, 'desktop': desktop, 'editor': editor, 'complete': complete}[sys.argv[1]]()
    print(sys.argv[1] + ' recorded')
