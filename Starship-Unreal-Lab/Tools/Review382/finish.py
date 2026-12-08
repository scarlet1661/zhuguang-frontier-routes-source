"""Close MAIN382 only from installed identities and completed ordinary-client evidence."""
import hashlib
import json
import re
import shutil
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
ART = LAB.parent/'Starship-Interior'
OUT = LAB/'Automation/Evidence/Review382'
def read(p):
    b=p.read_bytes()
    return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d): p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
def record(p): return dict(path=str(p),sha256=sha(p))

installed=read(OUT/'normal/installed.json')
desktop=read(OUT/'desktop-installation.json')
digest=desktop['executableSha256']
assert installed['installed'] and desktop['version']==382 and sha(Path(desktop['executable']))==digest
for mode in ('flow','flight720','flight1080'):
    r=read(OUT/f'normal/{mode}.json')
    assert r['passed'] and r['pid'] is None and r['sha256']==digest
for name in ('visual-review','flight-visual-review'):
    r=read(OUT/f'normal/{name}.json')
    assert r['passed'] and r['sha256']==digest
    assert all(sha(Path(x['path']))==x['sha256'] for x in r['images'])

assets=read(OUT/'asset-install.json')
assert all(sha(LAB/p)==h for p,h in assets['files'].items())
frozen=read(OUT/'frozen-check.json')
for entry in frozen['packages']:
    folder=Path(entry['path']); manifest=folder/'SHA256SUMS.txt'
    assert sha(manifest)==entry['manifestSHA']
    for line in manifest.read_text('utf-8-sig').splitlines():
        if not line.strip():continue
        m=re.match(r'^([0-9a-fA-F]{64})\s+\*?(.+)$',line)
        assert m, line
        target=(folder/m[2]).resolve()
        assert target.is_relative_to(folder.resolve()) and sha(target)==m[1].lower()
replacement=ART/'artifacts/gameplay-art/ART-REPLACE-MAP-20261106/replacement-map.json'
assert sha(replacement)==frozen['replacementMapSHA']
write(OUT/'frozen-final.json',dict(passed=True,packages=frozen['packages'],replacementMap=record(replacement)))

runtime=read(LAB/'Automation/Evidence/runtime-candidate.json')
build=LAB/runtime['buildStatus']
assert read(build)['exitCode']==0 and read(build)['state']=='completed'
module=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
assert sha(module)==runtime['dllHash'].lower()
client=LAB/'Automation/Evidence/client-integration-verification.json'
r=read(client)
assert r['passed'] and not r['personalSaveAccessed'] and not r['mapModified']
shutil.copy2(client,OUT/'editor-client-verification.json')
cleanup=LAB/'Automation/Evidence/Cleanup-20261106-140411-436/result.json'
assert read(cleanup)['state']=='completed'
editor=dict(task='MAIN382',installed=True,module=record(module),editorBuild=str(build),backup=runtime['backup'],
    checks=dict(VerifyClient=record(OUT/'editor-client-verification.json')),
    assets=assets['files'],desktopVerified=True,desktopReceipt=record(OUT/'desktop-installation.json'),
    shippingExeSHA256=digest,screenReview=record(OUT/'normal/visual-review.json'),
    cleanup=record(cleanup),cleanedBytes=read(cleanup)['bytesRemoved'],personalSaveAccessed=False,
    scope='编辑器普通模块以NullRHI原生集成核对；画面验收来自同源普通Shipping，不声称打开编辑器人工Play。')
write(OUT/'installed-final.json',editor)

receipt=dict(task='MAIN382',accepted=True,unrealIntegrated=True,gpuVerified=True,desktopInstalled=True,
    authorPackagesModified=False,authorRepairs=[],personalSaveAccessed=False,unityModified=False,
    installedAssets=assets['files'],shippingExecutable=record(Path(desktop['executable'])),
    editor=record(OUT/'installed-final.json'),screenshots=record(OUT/'originals-for-claude.json'),
    nativeRoundtrip=record(OUT/'native-roundtrip-review.json'),
    lifecycle='8箱真实装卸随动、卸完组件清理、104标签的6类映射；源会话保持不变。',
    visualScope=read(OUT/'normal/visual-review.json')['scope'],
    rollback=dict(strut=assets['rollback'],editor=runtime['backup'],desktop=str(OUT/'normal/installed.json'),
                  rule='先核对当前文件身份和占用；仅回退相匹配程序/资产，绝不恢复个人存档。'),
    nextAuthorContract=record(LAB/'Docs/ArtContracts/ART-OPT-01-cargo-surfaces-main382.json'),
    nextMain='OPT-01-CARGO 箱壳/护边参数候选',fallback='OPT-01-STRAP 六段黄色绑带参数候选',
    distribution='本轮更新桌面与本机普通客户端，现有对外ZIP仍为MAIN300。')
write(LAB/'Docs/ArtContracts/ART-OPT-02-NEED-06-main382-integration-review.json',receipt)

closeout='''
**MAIN382 完成回执**：C′窗柱和NEED-06实体货签已正式接入。6个资产定向安装；窗柱142三角/两UV/原MI_mat_0202/无碰撞，原件保留回退；货签使用永久CargoLabels路径、共享BC1完整mip图集驻留约2.67MiB，名称/数量变化更新、装卸随动和清空回收不改业务。两档普通Shipping各6张原图全部审阅，矿料/配件、净水/食品可分，窗柱正视/转头/抬头未见新增露缝或遮挡。药品/中性只验映射，不扩大视觉结论。

同源普通客户端SHA `14c320127ee8f014c1ddf8e28924c63e122f5ea65feb4c5b1cd9f1d1e7427e1e`：独立货运/维修/跨进程恢复及两档航行通过，另审6张航行图。真实GPU玩家视口，但机位和货物排列由脚本设置，不称人工游玩或辨认率测验。全部自有客户端退出，零原生窗口/OS输入/端点/UAC，个人档未访问。桌面从MAIN378更新至MAIN382，快捷方式、原UserDir和DesktopProfile参数及哈希保持；普通编辑器模块由MAIN333更新至MAIN382并通过VerifyClient，地图未改。分发ZIP仍MAIN300，本轮未重打对外包。

原图和SHA：`Automation/Evidence/Review382/originals-for-claude.json`；正式回执：`Docs/ArtContracts/ART-OPT-02-NEED-06-main382-integration-review.json`。本方无图形导入查询UV的接口不受支持，已改原生FBX导出与MAIN381数组逐项比对，几何/法线/两UV完全一致；首次检查失败留证，不算作者问题。原生JSON的UTF16读入兼容已修正。冻结包和replacement-map收尾复核不变，无作者返修/重渲/重包。

已按完成宿主清单释放2.796GiB编译缓存，保留当前普通包、回退、唯一实拍、失败证据与可复用资产宿主。Claude继续下方完整货箱材质阶段和独立绑带备用项，不等待本轮实拍；新Review382原图可补作当前版本参照，既定契约及Review380基线SHA不改。N374-01仍随下次实际UI-11交付合并。当前分支codex/exterior-seams-v78，其它未提交工作未合并或回退；本轮源码和回执待提交。

'''
for path in (LAB/'Docs/ArtRequests.md',ART/'docs/并行开发.md'):
    text=path.read_text('utf-8-sig')
    start=text.index('## MAIN382')
    end=text.index('## MAIN381',start)
    section=text[start:end]
    if '**MAIN382 完成回执**' not in section:
        at=text.index('**给Claude（本轮先行）**',start,end)
        text=text[:at]+closeout+text[at:]
        path.write_text(text,'utf-8')
path=LAB/'Docs/美术资源与优化清单.md'
text=path.read_text('utf-8-sig')
lines=text.splitlines()
for i,line in enumerate(lines):
    if '| 6 · NEED-06 ' in line:
        lines[i]='| 6 · NEED-06 货物种类与装卸状态 | 在货舱识别货物及装卸状态 | MAIN382实体货签正式接入；普通客户端两档F12矿料/配件、净水/食品通过，装卸随动和清空回收通过；药品/中性仅验映射 | 无作者返修或重包；原图及SHA见Review382，保持原图集/尺寸/挂点 | 已接入并更新桌面MAIN382 |'
    if '| 10 · OPT-02 ' in line:
        lines[i]='| 10 · OPT-02 局部模型精细度 | 常用视距的真实厚度和合理接缝 | C′窗柱candidate-p1在MAIN381隔离通过，MAIN382定向安装并经两档普通客户端复验 | 本样收口；原102面、玻璃、02460亮边、材质及碰撞保持，无作者返修 | 已接入并更新桌面MAIN382 |'
path.write_text('\n'.join(lines)+'\n','utf-8')
prompt=OUT/'claude-prompt.txt'
text=prompt.read_text('utf-8-sig')
if '正式接入已完成' not in text:
    prompt.write_text(text+'\n补充：MAIN382正式接入已完成，无新增返修。当前普通客户端原图与SHA见 Automation/Evidence/Review382/originals-for-claude.json，可直接只读参考；原契约中的Review380基线不替换、不改SHA。\n','utf-8')
print(json.dumps(dict(task='MAIN382',desktop=382,editor=382,authorRepairs=0,cleanedBytes=read(cleanup)['bytesRemoved'])))
