"""Close the first outer-region milestone using current, already executed evidence."""
import sys
from pathlib import Path
from finish import LAB,E,OUT,read,write,sha,ref
sys.path.insert(0,str(LAB/'Tools'))
from Workflow.shared_markdown import insert_before

def checked(relative):
    p=LAB/'Automation/Evidence'/relative
    d=read(p); assert d['passed'],relative
    return p,d

def main():
    release=read(OUT/'acceptance-verified.json')
    assert release['passed'] and release['captures']==8
    installed=read(OUT/'installed.json'); desktop=read(E/'desktop-installation.json'); editor=read(E/'editor-installation.json')
    assert installed['installed'] and desktop['version']==editor['version']==431 and editor['verified']
    assert sha(desktop['executable'])==release['exeSHA256']
    assert sha(editor['module']['path'])==editor['module']['sha256']
    source=LAB/'Plugins/WayfarerRuntime/Source'
    static=read(OUT/'static.json')
    assert all(sha(source/k)==v for k,v in static['sourceHashes'].items())
    for link in desktop['links']: assert sha(link['path'])==link['sha256']
    assetplan=read(E/'editor/installation-plan-r1.json')
    assert all(sha(f['target'])==f['sha256'] for f in assetplan['files'])
    assert sha(assetplan['config']['target'])==assetplan['config']['afterSHA256']
    images=read(E/'originals-for-claude.json')['images']
    assert len(images)==8 and all(sha(i['path'])==i['sha256'] for i in images)

    native=LAB/'Automation/Evidence/Outer425/native/20261110-125600-036252'
    journey=read(native/'journey.json'); reopen=read(native/'reopen.json')
    assert journey['passed'] and reopen['passed']
    assert all(x['passed'] for x in journey['checks']+reopen['checks'])
    geometry=LAB/'Automation/Evidence/Planet428/native/20261110-140429-051113/geometry.json'
    assert read(geometry)['passed']
    sun=Path(read(E/'native-current.json')['folder'])/'sun.json'
    assert read(sun)['passed']
    # Preserve immutable earlier native/build receipts. Verify their recorded
    # identities instead of rerunning the same gameplay and artwork checks.
    for rel in ['Sun431/cpu.json','Outer429/cpu.json']:
        _,d=checked(rel)
        for path,digest in d['receipts'].items(): assert sha(path)==digest

    states=[];active=[];removed=[]
    for height in (720,1080):
        r=read(OUT/f'outer{height}.json'); assert r['passed'] and r['pid'] is None
        assert r['sha256']==release['exeSHA256'] and r['crossProcessFreight'] and r['transactionRecovery']
        assert not r['osInput'] and not r['personalSaveAccessed'] and r['nativeWindows']==0
        folder=Path(r['output'])
        a=read(folder/'phase-125.json')['presentationMetrics']; b=read(folder/'phase-126.json')['presentationMetrics']
        assert a['finalState']==b['loadedState']
        final=b['finalState']; assert final['stage']=='settled' and final['flight']['dock']=='outer_hub'
        assert final['order_key']=='relay_recovery' and final['credits']==5987
        assert final['paid']==['BR-001','BR-002','BR-003']
        for sample in a['samples']+b['samples']:
            art=sample['outerArt']; assert art['ready'] and art['instances']==105 and not art['candidateOnly']
            assert sample['context']['inactiveContacts']==0
            active.append(dict(height=height,frame=sample['file'],visible=art['visible'],queryCollision=art['contacts']))
        clone=Path(r['fixture']).parents[2]
        assert not clone.exists() and (folder/'campaign-unreal.json').exists()
        removed.append(str(clone))
        states.append(dict(height=height,balance=final['credits'],paid=final['paid'],port=final['flight']['dock'],separateProcessStateExact=True))

    # The first visual record inherited an obsolete MAIN425 limitation. Keep
    # the accepted record immutable and explicitly correct that one statement.
    write(E/'visual-review-clarification.json',dict(task='MAIN431',
        original=ref(OUT/'visual-review.json'),
        correction='The old sentence saying only pad collision is authored is obsolete for MAIN431. WORLD04 parts use ComplexAsSimple query collision in the active location, in addition to the retained pad. Inactive locations have zero active contacts.',
        runtimeEvidence=active,source=ref(source/'WayfarerRuntime/Private/WayfarerOuterArt.cpp'),
        limitations='No claim of manual piloting, station-interior walking or arbitrary full-scene collision exploration.',
        codeOrProgramChanged=False,recaptureRequired=False))

    def item(requirement,files,proof):
        return dict(requirement=requirement,status='proven',evidence=[ref(p) for p in files],proof=proof)
    requirements=[
      item('现有五地点和外缘三地点的稳定ID、三维坐标及天体关系',
           [source/'WayfarerRuntime/Private/WayfarerStellar.cpp',source/'WayfarerRuntime/Private/WayfarerPlanetSurface.cpp',geometry,native/'journey.json'],
           '八地点；农业地表/矿业月球和轨道站沿用固定时刻框架。站点父体为农业行星或主恒星；新区域非共面。动态公转不是本轮要求。'),
      item('航线避开天体、各地进近方向不同、恒星与太阳灯一致',
           [native/'journey.json',sun,E/'normal-r1/outer720.json',E/'normal-r1/outer1080.json'],
           '56条有向航路原生检查通过；实际客户端扫掠航行/接管/停靠；八地点光照方向、转向、自由观察和恢复检查通过。'),
      item('北辰补给站可停靠、交易、补给和接单',
           [native/'journey.json',source/'WayfarerRuntime/Private/WayfarerCatalog.cpp',E/'normal-r1/outer1080.json'],
           '原生真实交易/装卸/库存持久化及市场服务复用；本版客户端完成8U生活补给并显示北辰贸易页。'),
      item('采掘点有设备补给和矿料运输，废弃中继站有回收目标',
           [native/'journey.json',E/'terminal-r1/shipping/1080/phase-126.json'],
           '矿带补给、12U矿料返运已用真实运行时验证；本版完整客户端自由选择中继站，载回4U设备并结算一次。未新增玩家采矿系统。'),
      item('三个地点具有可辨环境、区域加载与近处尺度参照',
           [E/'normal-r1/visual-review.json',E/'visual-review-clarification.json',E/'originals-for-claude.json'],
           '50个原生资产、105实例按地点显示及启用查询碰撞；供给站模块、采掘岩体、破损中继结构各异。720p/1080p实际画面已审；首版灰盒明确保留。'),
      item('普通量子段15–25秒，长线略长；不以延长等待扩大宇宙',
           [source/'WayfarerRuntime/Private/WayfarerStellar.cpp',source/'WayfarerRuntime/Private/WayfarerStellarTransit.cpp',native/'journey.json'],
           '新航程使用ShortCruise：15+距离/2.5Gm，最大28秒；原生非共面新航路时长边界通过。旧在途签名和计时保持兼容。'),
      item('从现有港出发，自主去新区域完成活动，保存退出后继续',
           [E/'normal-r1/outer720.json',E/'normal-r1/outer1080.json',native/'reopen.json'],
           '同一普通EXE双分辨率各两个进程：启明→北辰→砾环，中途手动/导航与暂停，保存退出再开，前往中继回收返北辰；恢复状态精确相同。拒写不结算，重试仅一次，最终5987CR、三笔委托。'),
      item('旧档兼容及用户数据保护；桌面与Unreal工程可用',
           [native/'journey.json',native/'reopen.json',E/'desktop-installation.json',E/'editor-installation.json'],
           '浏览不迁移；明确选择新区域才写schema15，拒写保留旧字节。实测仅独立档；原桌面存档参数及快捷方式字节不变，MAIN431默认Play入口核对通过。'),
      item('Claude空间布局/三个灰盒已交；站内建造加入后续计划',
           [LAB/'Automation/Evidence/Planet428/world04-review.json',LAB/'Docs/ArtContracts/ART-WORLD-05-service-detail-main432.json'],
           '已交WORLD04首区资产进入普通版；WORLD05站内、窗口、材质仍独立候选；MAIN432主要任务及备用已给出明确制作边界。')
    ]
    audit=dict(task='MAIN433',milestone='外缘矿带首轮可探索区域',passed=True,requirements=requirements,
        unresolvedRequired=[],ordinaryClientSHA256=release['exeSHA256'],desktopVersion=431,editorVersion=431,
        actualRun=states,method='Reuse immutable relevant native checks and inspect current ordinary Shipping outcomes; no additional gameplay run for this audit.',
        laterScope=['第二星系','玩家采矿与基地','整颗星球自由降落','站内步行服务与正式材质'],
        laterScopeReason='目标明确先交三地点灰盒活动闭环，邻近星系/采矿/完整行星后续开放；站内工作已加入计划，未声称已安装。',
        limits=['自动化实际客户端，航程模拟加速；不等同人工驾驶手感验收。','外观仍为灰盒；没有把CPU材质候选当正式美术。'],
        personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False)
    write(E/'completion-audit.json',audit)
    write(E/'cleanup-release.json',dict(task='MAIN433',removedTestClones=removed,alreadyRemovedBy='Session370 TemporaryDirectory after preserving unique evidence and synthetic final state',
        additionalDelete=False,reason='No new cook/build caches created this turn; keep current package, one rollback, hot cache and unique evidence.',personalSaveAccessed=False))
    write(E/'editor/installer-checks.json',dict(passed=True,sourceInputs={str(p.relative_to(LAB)):sha(p) for p in [Path(__file__).with_name('finish.py'),Path(__file__).with_name('install-assets.ps1')]},
        checks=['Dry plan validated 51 absent destinations and exact source/config identities','Actual apply verified all installed asset hashes and exact config','Ordinary module source/build identity verified','NullRHI normal default Play entry passed','Existing shortcut bytes and save arguments unchanged'],
        receipts=[ref(E/'editor/assets-installed.json'),ref(E/'editor-installation.json'),ref(E/'desktop-installation.json')]))

    r=read(E/'review.json');r.update(gpuVerified=True,installed=True,desktopVersion=431,editorVersion=431,
        activeBuildOrTestWorkers=[],next=[],completionAudit=str(E/'completion-audit.json'),
        releaseAcceptance=str(OUT/'acceptance-verified.json'),visualClarification=str(E/'visual-review-clarification.json'))
    write(E/'review.json',r)
    statepath=LAB/'Automation/Evidence/Planet428/work-state.json'; state=read(statepath)
    state.update(status='first_outer_region_complete',desktopVersion=431,editorVersion=431,gpuVerified=True,installed=True,
        currentWork='First outer-region ordinary release MAIN431 is installed on desktop and editor; eight current screenshots and cross-process activity accepted. Station interiors/materials remain subsequent independent candidates.',remaining=[])
    state['currentContinuation'].update(next=[],releaseEvidence=str(OUT),completed=True)
    state['evidence']['completionAudit']='../Sun431/completion-audit.json'
    write(statepath,state)

    entry='''## MAIN433 · 外缘矿带首版已发布（Codex，2026-11-10）

MAIN431普通客户端两档各两进程通过：启明→北辰补给→砾环采掘，中途接管/暂停与保存退出重开，再自主前往寂静中继站回收返北辰；拒写不结算、重试只一次，终态5987CR与三笔委托一致。使用独立档，实际客户端模拟加速；不冒称人工驾驶或站内步行验收。GPU无用户游戏且持续低占用后启动，零OS窗口/输入；两档共8张计划原图逐张审阅。场景为灰盒，未装作者材质与站内候选。

桌面及本机可玩入口已从425更新到431，普通EXE ce34e824d4ae856dbb3cd87da1db5a838e5dd8fc3cebb69418bc9b57864b7252；快捷方式与原存档参数字节不变。编辑器安装同源模块、50资产和1份装配表，开启OuterRegionArt，NullRHI默认Play入口通过。分发ZIP仍300，未重打包。八地点太阳方向与天体同源，亮度颜色保持。证据 Sun431/normal-r1、desktop-installation.json、editor-installation.json、completion-audit.json；原图索引 Sun431/originals-for-claude.json。

首轮完成口径按原目标核对：八地点三维框架、天体父体/安全航路、15–25秒普通巡航/长线28秒上限、三处新环境、补给/矿料/回收与保存恢复。旧原生证明复用，未加无关回归。实拍记录中沿用425的“仅坪面碰撞”一句已单独勘误：431新增场景按所在地点启用查询碰撞（41/32/32件），非活动地点为0；原发布回执保持历史身份，详见 visual-review-clarification.json。

**给Claude：继续MAIN432完整服务区阶段，范围不变。** Counter、CounterBackboard、SupplyBooth为主要任务，Bench备用；不重做MAIN430材质或旧图，按原契约在candidate-service-p1交付。工程已给实际新区域原图索引，若仅需引用按路径/SHA使用，不为换背景重复出包。站内行走、材质、窗户原生/实机仍是后续独立阶段，未以灰盒首区发布宣称它们已完成。

本轮无重新编译/烘焙，两份独立客户端临时副本已由捕捉器在保存唯一证据后清理。保留当前程序、425有效回退、热缓存和失败证据；个人存档、Unity、作者冻结包未动。共享日志经单次CRLF字节插入，未改历史段；全部自有测试已退出。

'''
    for path in [LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md']:
        insert_before(path,'## MAIN432 ',entry,identity='## MAIN433 · 外缘矿带首版已发布')
    print('First-region completion audit recorded; desktop/editor MAIN431 verified, eight originals, no active test.')

if __name__=='__main__':main()
