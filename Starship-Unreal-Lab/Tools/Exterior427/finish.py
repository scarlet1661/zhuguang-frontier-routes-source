"""Record the completed isolated author review; production stays MAIN425."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import common as c
import capture

def main():
    capture.configure(c.SHA)
    binary=capture.OUT/'shipping'/capture.EXE.name
    frames=[]
    for height in (720,1080):
        folder=capture.OUT/'shipping'/str(height)
        c.require(capture.accepted(folder,c.sha(binary),height),'Incomplete same-build capture')
        for name,digest in c.read(folder/'originals.json').items():
            frames.append(dict(height=height,state=name.removesuffix('.png'),path=str(folder/name),sha256=digest))
    c.require(c.read(c.ROOT/'native/basis-check.json')['passed'],'Native basis not accepted')
    c.preflight()
    desktop=c.read(c.LAB/'Automation/Evidence/Outer425/desktop-installation.json')
    editor=c.read(c.LAB/'Automation/Evidence/Outer425/editor-installation.json')
    c.require(c.sha(Path(desktop['executable']))==desktop['executableSha256'],'Desktop changed')
    for row in desktop['links']:c.require(c.sha(Path(row['path']))==row['sha256'],'Shortcut changed')
    c.require(c.sha(Path(editor['module']['path']))==editor['module']['sha256'],'Editor changed')
    sources=c.LAB/'Plugins/WayfarerRuntime/Source'
    c.require(all(c.sha(sources/n)==h for n,h in editor['sourceHashes'].items()),'Production source changed')
    index=dict(task='MAIN427',scope='MAIN425 full-game isolated fixed-camera comparison; not a production installation',
               clientSha256=c.sha(binary),candidateManifestSha256=c.SHA,images=frames)
    c.write(c.ROOT/'originals-for-claude.json',index)
    visual=dict(task='MAIN427',reviewedImages=frames,accepted=True,qualityScope='local normal repair only',
        observations=[
            '720p和1080p整船尾斜视：近侧右动力肩顶棱下方的阶梯亮纹减轻，过渡更连续。',
            '保留真实面板折线；本组画面没有新增露缝、遮挡、反向明暗或明显亮带。',
            '收益局部且有限；船壳整体发白、大块分面与玩具感仍在，不能称整船质感已解决。'],
        measured='Same camera, FOV, exposure, session, material identity and unchanged component transforms/collision verified by runtime fixture.',
        limitations=['仅此尾斜视机库光照；未做其它光照、人工驾驶或动态闪烁认证。',
                     '未改灯光、粗糙度、几何或保护折面；未推广到左舷或其它角点。'],
        installed=False)
    c.write(c.ROOT/'isolated-visual-review.json',visual)
    receipt=dict(task='MAIN427',package=str(c.PACKAGE),packageSha256sums=c.SHA,
        status='CPU及隔离原生、两档实拍通过：局部法线修正；尚未正式安装。',
        blockingAuthorRepairs=[],allowedNext='MAIN425 WORLD-04三地点外部灰盒→MAIN426 WORLD-05北辰内部P0；备用按原契约同包航标/模块复用。',
        nativeVerified=True,gpuVerified=True,installed=False,authorFlagsRemainUntouched=True,
        evidence=dict(cpu=str(c.ROOT/'cpu.json'),native=str(c.ROOT/'native/native-assets.json'),
                      basis=str(c.ROOT/'native/basis-check.json'),visual=str(c.ROOT/'isolated-visual-review.json'),
                      originals=str(c.ROOT/'originals-for-claude.json')),
        integration=dict(status='ready-for-targeted-integration-in-next-authorized-release',
            source=str(c.FBX),sourceSha256=c.FBX_SHA,
            target='/Game/Exterior412/Meshes/batch_013_part_02488',
            method='只定向重导该FBX并保留当前两槽材质，显式NormalsAndTangents；先备份旧uasset。不能把/Game/Exterior427测试资产直接按文件改名覆盖。',
            preserved=['part_02479','shared materials','lights/exposure','geometry','collision','saves','Unity','frozen author packages'],
            verification='复用本轮隔离对照及CPU；正式接入后只补同版普通入口与该部件显示，不重跑无变化的货运维修。'),
        authorAction='无返修、无第四次法线试做、无重渲或重包；本轮四张原图按路径/SHA只读复用。')
    rp=c.LAB/'Docs/ArtContracts/ART-K01-01-surface-continuity-main427-review.json'
    c.write(rp,receipt)
    prompt='''先读 ArtRequests MAIN427。candidate-starboard-surface-p0（4f806b6f…）的CPU、隔离原生和720p/1080p同机位实拍已通过，只认右动力肩阶梯亮纹的局部改善，不称整船玩具感已解决。无作者返修，不做第四次法线试做，不重渲、不重包、不推广到左舷或其它角点；原包冻结。原图见 Automation/Evidence/Exterior427/originals-for-claude.json，按路径和SHA引用。

主要任务不变：按 ART-WORLD-04-outer-belt-main425.json 完成北辰补给站、砾环采掘点、寂静中继站的完整外部灰盒。复用现有站体/矿业模块，守坐标、进近与停船保护体；每处20k/15k/12k三角、≤3共享灰材质、0新贴图、合计最多6张低成本CPU图。交分件FBX、可编辑源、assembly、markers、reuse索引和清单，一次完整交付，标记仍false。

随后按 ART-WORLD-05-station-interior-main426.json 做北辰“泊位侧通道→气闸→短通廊→服务大厅”的一层P0。沿用既定候选包络和地面：主路≥240cm、门洞≥160×240cm；≤30k三角、≤4灰材质、0新贴图、最多4张CPU图。柜台只预留交易/委托/补给，船上F2保留，北辰不加船坞。细节以契约和 Station426/claude-prompt.txt 为准，不凭本提示改已冻结尺寸。

备用：在同一交付中完成航标/模块复用索引，站内门墙窗柜台的复用表及“出口／服务／补给”短导向。不要另开重复说明样板或长片。未知工位挂点与接口留空；出现保护体冲突或须改船体、旧港、玩法时列出具体缺口后停止该项，继续不受影响部分。不得改Unreal、Unity、存档或冻结包。仅按已核实的生成目录清理临时产物，保留源、有效回退、原图和报告。
'''
    (c.ROOT/'claude-prompt.txt').write_text(prompt,'utf-8')
    review=dict(task='MAIN427',completed=True,scope='author candidate acceptance, not installation',
        receipt=str(rp),receiptSha256=c.sha(rp),originals=str(c.ROOT/'originals-for-claude.json'),
        cpuDeltaPassed=True,nativeExecuted=True,gpuComparisonComplete=True,localVisualBenefit=True,
        productionVersion=425,productionUnchanged=True,installed=False,
        productionSourceFilesVerified=len(editor['sourceHashes']),
        desktopExeSha256=desktop['executableSha256'],editorModuleSha256=editor['module']['sha256'],
        personalSaveAccessed=False,osInput=False,nativeWindows=0,
        packaging=dict(failedAttemptsPreserved=True,workaround='CookSinglePackageNoRefs with explicit mesh request; all material dependencies reused from MAIN425',
            rootCause='Unrestricted dependency cook asserts in engine; exact offending dependency not established, not attributed to author FBX.',
            acceptedManifest=str(capture.OUT/'bundle-r4/manifest.json')),
        cleanup=c.read(c.ROOT/'cleanup.json'),noBackgroundTasks=True)
    c.write(c.ROOT/'review.json',review)
    text='''## MAIN427 · 右动力肩法线候选验收通过，局部收益收口（Codex，2026-11-10）

Claude最新实交为candidate-starboard-surface-p0（4f806b6f…，15文件），另核对prep-starboard-surface 8文件；WORLD-04/05尚未发现正式交付目录，不据此断言制作失败。前两次低成本尝试已停止，第三次作者记录为其聊天中的用户追加要求；本轮只验该实际候选，不开启第四次微调。

**结论：局部法线修正通过，无作者阻断项。** 工作区清单和11个可编辑处理源一致；只读复跑12/12。仅156角点的法线及UV0切线变化，2332三角、两槽、两层UV、几何、保护扭面/真折线和发动机罩不变。隔离NullRHI导入及重开通过，6996原生角点基底复核：位置误差≤0.000067cm，法线≤0.365°、切线≤0.352°；没有新增碰撞。沿用旧几何/接触证据，不重复货运和维修测试。

无玩家游戏且持续20秒低GPU后，用当前MAIN425 Cook和私有测试程序fe8b4d92…完成720p/1080p同机位换前/换后，共4张原图。相机、曝光、材质与独立档一致；右动力肩顶棱下的阶梯亮纹局部减轻，没有看到新增露缝、遮挡或反向明暗。整体大块分面与发白仍在，不称整船质感已解决。这里只是固定尾斜视机库光照验收，非人工驾驶/动态闪烁认证。原图和SHA：`Automation/Evidence/Exterior427/originals-for-claude.json`；回执：`ART-K01-01-surface-continuity-main427-review.json`。

隔离依赖Cook曾触发引擎数组断言，失败记录保留；单网格Cook成功并直接复用现装材质，完整客户端两档加载也通过，未把工程工具故障列作作者返修。实际崩溃依赖尚未唯一定位，不声称已修通用Cook。只清本轮关闭宿主的可再生缓存126,062,974字节（约120.2MiB），原图、报告、原生候选、测试程序和有效回退保留。

**本轮是验收，不安装/发布。** 桌面和编辑器保持MAIN425，程序/模块/源码与原快捷方式SHA核对未变；个人存档未访问，Unity与冻结包未动。后续可只定向接入该一件，复用本轮通过项再补普通客户端必要验证。作者无需再交文件。

**给Claude（已在聊天告知）**：不重渲、不重包、不再调法线；主要任务保持WORLD-04三地点完整灰盒→WORLD-05北辰一层站内P0。备用为同包航标/模块复用索引及站内短导向，不另造重复样板。边界与预算仍按MAIN425/426契约；可复制提示词 `Exterior427/claude-prompt.txt`。N374-01仍并入下一次实际UI交付。所有测试结束，无后台任务。

'''
    for p in (c.LAB/'Docs/ArtRequests.md',c.LAB.parent/'Starship-Interior/docs/并行开发.md'):
        old=p.read_text('utf-8-sig');c.require('## MAIN427 ·' not in old,'Receipt already logged')
        pos=old.index('## MAIN426 ·');p.write_text(old[:pos]+text+old[pos:],'utf-8')
    opt=c.LAB/'Docs/美术资源与优化清单.md';old=opt.read_text('utf-8-sig')
    note='MAIN427：右动力肩法线候选4f806b6f…已完成CPU/隔离原生/两档整船实拍，只有阶梯亮纹的局部改善，无作者返修；尚未正式安装，桌面与编辑器MAIN425不变。不再重开法线试做，WORLD-04→WORLD-05及同包备用任务保持。原图、回执、提示词见Exterior427。\n\n'
    pos=old.index('MAIN426：');opt.write_text(old[:pos]+note+old[pos:],'utf-8')
    print('MAIN427 isolated acceptance recorded; production unchanged.')

if __name__=='__main__':main()
