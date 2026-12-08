"""Consolidate this milestone into existing project records after installation."""
from pathlib import Path
import json,hashlib
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Outer425'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf8')
assert read(E/'desktop-installation.json')['version']==425
assert read(E/'editor-installation.json')['verified']
cache=LAB/'Automation/Evidence/Cleanup-20261110-131220-118/result.json'
assert read(cache)['state']=='completed'
removed=read(E/'cleanup.json')['bytes']+read(cache)['bytesRemoved']
write(E/'cleanup-total.json',dict(task='MAIN425',completed=True,bytes=removed,GiB=removed/1024**3,
    receipts=[ref(E/'cleanup.json'),ref(cache)],temporaryCaptureCopiesRemoved=True,personalSaveAccessed=False))
review=dict(task='MAIN425',milestone='外缘矿带首个可玩阶段',implemented=True,cpuVerified=True,
    gpuVerified=True,desktopInstalled=True,editorInstalled=True,prototypeArt=True,
    places=['outer_hub','belt_mine','silent_relay'],contracts=['outer_supply','belt_supply','belt_ore','relay_recovery'],
    receipts=[ref(E/'cpu.json'),ref(E/'normal/acceptance-verified.json'),ref(E/'normal/visual-review.json'),
      ref(E/'desktop-installation.json'),ref(E/'editor-installation.json'),ref(E/'cleanup-total.json')],
    playerEntry='停靠后从 F1 航线与船务→航行选择外缘矿带；启明 F2 委托可接北辰远行补给。',
    saveMigration='Explicit new-region selection only: state schema15 / envelope24, existing SaveStore backup and atomic commit; browsing alone does not migrate.',
    limits=['Graybox pads and scenery; author scene art is not yet installed.','No manual flight handling or walking certification; runtime automation used accelerated simulation.',
      'No player mining, whole-planet landing, fuel system, neighboring star system or new weapon tree in this milestone.',
      'Existing full native baseline failures unchanged; only this milestone and affected paths are accepted.'],
    personalSaveAccessed=False,unityChanged=False,authorFrozenPackagesChanged=False,distributionVersion=300)
write(E/'review.json',review)
entry=f'''## MAIN425 · 外缘矿带首个可玩阶段已发布（Codex，2026-11-10）

新增北辰补给站、砾环采掘点、寂静中继站，地点由5增至8。三地点采用不共面的双精度星系位置，保留旧五港坐标、原有航路和已签合同。北辰有贸易/补给，砾环只接设备补给与矿料外运，寂静中继提供一次设备回收；后两处没有虚构市场。新合同为北辰远行补给8U、矿带设备补给8U、矿带矿料外运12U、设备回收4U，复用现有风险、装卸与结算。普通量子15–25秒，长线沿用现有28秒上限。

旧档只有成功选择新区域/订单才启用schema15、外缘市场标记及envelope24，浏览不迁移；沿用原有备份和原子写盘。修复首次选择时持久航行上下文与运行时预览未同步，避免退出拒存；比较港口表在旧档未开放外缘市场时保持旧范围。无人采掘/中继不作为常规安全补给港。

**验证**：独立档完成启明→北辰→砾环→北辰→寂静中继→北辰及返回旧港，包含矿料回运、真实市场买卖、拒写/重试/只付款一次和跨进程恢复。旧原生核心失败集合与MAIN405基线相同，不能称全部旧套件绿色；新增问题仅定向复测。普通Shipping SHA `70ccaf727c4b0abce53cc987e904d55299ce5d099beeae16b61733c6c4395076` 在720p/1080p各一条跨进程实际流程通过：新地图上下文、坪面碰撞、门梯就绪、装卸、手动停止后导航接管、暂停和拒写恢复。每档4张、共8张原图全部审阅。流程内部命令/加速模拟，场景图为固定观察机位，未宣称人工操纵手感、步行全程或机构逐帧扫掠认证。

**桌面和Unreal编辑器已同步MAIN425**。桌面程序白名单替换，原快捷方式及存档参数SHA不变，MAIN424程序回退保留；编辑器模块按同源构建，VerifyPlayEntry通过，6004个来源资产未变。分发ZIP仍MAIN300。入口：停靠后F1「航线与船务」→「航行」→外缘矿带；在启明F2委托可接「北辰远行补给」。已签旧单照常完成，不替用户重置进度。

**目前是可玩工程灰盒**：三地点有平台、远近参照和角色区分；场景用基础几何与现有工业材质，远处灰盒无玩法碰撞，正式站体/矿岩尚待作者交付。不是完整采矿、燃料、基地或第二星系。原图及SHA在 `Outer425/originals-for-claude.json`，总回执 `Outer425/review.json`，普通发布证据 `Outer425/normal`。

**给Claude（先行提示词范围不变）**：主要任务为三地点完整灰盒与空间关系，备用为同包进近航标/模块复用索引；按 `ART-WORLD-04-outer-belt-main425.json` 开工，完整提示词 `Outer425/claude-prompt.txt`。现在可只读引用本轮8张实拍了解停靠尺度；这些不是最终美术参考，按契约保护体重用现有站体模块，避免照抄大立方体。预算20k/15k/12k、每处≤3共享灰材质、合计最多6张低成本CPU图，不做PBR/精细LOD/长片。MAIN423已有成果保留、不重包、不销毁；N374-01仍随实际UI交付合并。当前无作者返修，不需要额外交文件来接工程灰盒。

本轮清理 {removed:,} 字节（约{removed/1024**3:.2f} GiB）已恢复宿主的重复二进制与已关闭编辑器宿主缓存，临时实拍客户端自动清理；源、证据、热编译缓存、现装/回退、个人档、Unity和作者冻结包保留。构建及测试均已退出，无后台任务。

'''
for path in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
    text=path.read_text('utf-8-sig');start=text.index('## MAIN425 ·');end=text.index('## MAIN424 ·',start)
    path.write_text(text[:start]+entry+text[end:],'utf8')
art=LAB/'Docs/美术资源与优化清单.md';text=art.read_text('utf-8-sig');anchor='## 按当前收益排序的资源清单\n\n'
assert anchor in text and 'MAIN425：' not in text
text=text.replace(anchor,anchor+'MAIN425：用户确认把主线转为扩展宇宙。工程已发布外缘矿带3地点可玩灰盒，桌面/编辑器MAIN425；作者主任务为WORLD-04三个地点的完整灰盒与空间关系，备用为同包航标/复用索引，详见outer-belt-main425契约和Outer425提示词/原图索引。先复用站体/矿业模块、守进近净空；本阶段不做PBR/精细LOD/长片。MAIN423已有船体细化保留，本轮不重复精修。下方旧“当前”均为历史条目，不能据此重开已收口任务。\n\n',1);art.write_text(text,'utf8')
design=LAB/'Docs/总体策划.md';text=design.read_text('utf-8-sig');anchor='## 1 文档入口与当前基础\n\n'
assert anchor in text and '**MAIN425执行补充' not in text
text=text.replace(anchor,anchor+'''**MAIN425执行补充（2026-11-10）**：用户确认近期重心为“扩展可探索宇宙”。空间按内圈生活、中圈工业、外缘边境、后续邻近星系组织；本轮已完成第一个可玩外缘矿带：北辰补给站、砾环采掘点、寂静中继站，新增补给/矿料运输和一次设备回收，旧五港保留。普通量子节奏保持15–25秒、现有长线最多28秒。稳定地点ID、三维坐标、场景切换、旧档按操作迁移及保存恢复已实现，桌面/编辑器MAIN425，场景仍为工程灰盒。下一制作阶段先完成三个地点的可辨识站体与矿带环境，再评估新增活动；不同时启动全行星落地、玩家开矿、燃料/基地、整船制造或跨星系。首区玩法闭环已验，不为等待美术重复检查。正式天体层级/相机渲染继续复用已验星系基础，新邻近星系尚未实现。

''',1);design.write_text(text,'utf8')
readme=LAB/'README.md';text=readme.read_text('utf-8-sig');heading='# 逐光：边境航线 · Unreal 工程\n\n'
assert text.startswith(heading)
readme.write_text(text.replace(heading,heading+'当前入口与版本以 [开发入口](Docs/开发入口.md) 和 [当前版本](Docs/当前版本.md) 为准。MAIN425 外缘矿带已同步桌面与编辑器，详见 [本轮回执](Automation/Evidence/Outer425/review.json)；下方 MAIN268 等条目是历史记录。\n\n',1),'utf8')
print(dict(task='MAIN425',completed=True,cleanupGiB=removed/1024**3))
