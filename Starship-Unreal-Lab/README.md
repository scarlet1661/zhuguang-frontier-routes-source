# 逐光：边境航线 · Unreal 工程

桌面启动入口、编辑器和分发包见[当前版本](Docs/当前版本.md)。从停靠港出发可看[星图选港与委托导航图解](Docs/星图与委托导航.md)。准备在启明港造第二艘船时，可用[代运回本试算](Docs/代运回本试算.html)估算几趟能收回投入。

MAIN483 历史记录：雪鸮舱内材质、十处灯具、气闸薄灯和登船材质已通过两档实拍，低位掉漆同步。P14货梯材质落地可辨，甲板位缺照明，暂不安装；MAIN484补局部作业灯布局。[发布回执](Docs/ArtContracts/ART-SHIP-C03-cabin-main483-review.json)。下方为历史记录。

## MAIN268：首条委托加工流程，CPU通过、运行版待验（2026-10-31）

已写入工程源码：在启明港贸易页查看价格并确认，将自带4U矿料加工为4U工程配件；候选加工费80CR，完成两个不同港到站周期后领取。成品留厂不占货舱，满舱或合同预留不足时保留成品。报价显示含原料的总成本及单位成本，加工不保证就地出售获利。

实际Gameplay/Session/SaveStore的42项专项、11次重开及21份既有回归通过，覆盖装卸中退出、途中读档、保存失败、重复领取、满舱、旧档升级精确备份失败和其它写入者冲突。个人档未访问；只在首次成功下加工单时启用schema13。清理2.776GiB可再生缓存，证据与合成档保留。

**尚未安装到编辑器或桌面运行版。** NIKKE仍运行，本轮无GPU图；贸易页实际输入、1080p/720p布局与价格平衡待验。桌面MAIN259-r3、Play MAIN238、Unity备用及Claude资源保持。待空闲后将同源验收与MAIN266设备屏/停靠待验项一起处理。

[验收与待验清单](Automation/Evidence/Processing268-20261031/review.json) · [加工接口](Docs/ArtContracts/processing-main268.json) · [清理记录](Automation/Evidence/Processing268-20261031/cleanup.json) · [Claude提示词](Docs/ArtRequests.md)。

## MAIN266：优化版已封包，实机验收中途暂缓（2026-10-31）

MAIN265设备屏优化及MAIN264停靠修复已进入独立Shipping候选；编译、资源容器和普通权限启动的静态检查通过。候选保留，后续可直接续验，不必重复封包。

Discovery退出后开始1080p维修实机测试，随后检测到NIKKE启动，验证器只停止了自己的客户端。中断前内部112项流程检查及21张截图已产生，但外部退出检查、重开和720p未完成，**不计完整GPU通过、不发布**。已离线审看8张：保存失败/重试、换泵芯状态正确；设备屏残留笔画、诊断台顶部裁切仍需GPU诊断。后者的固定测试机位禁用了正常角色对焦，不能直接归因于游戏相机。

桌面MAIN259-r3、编辑器Play MAIN238及个人存档、Unity备用、Claude资源保持。本轮清理7.606GiB可再生封包缓存，候选/源码/资源/二进制/合成档/证据保留；无测试进程常驻。两站P1仍在制作，无新作者阻断。

[本轮状态与待验项](Automation/Evidence/Client266-20261031/status.json) · [实机局部截图（合成保存失败场景，未完整验收）](Automation/Evidence/Client266-20261031/preview-save-failure.png) · [清理记录](Automation/Evidence/Client266-20261031/cleanup.json) · [Claude提示词](Docs/ArtRequests.md)。

## MAIN265：舱内设备屏CPU优化完成，运行版待验（2026-10-31）

五块设备屏共享本次刷新的维修状态，省去重复构建HUD、船员卡与维修卡；不跨帧缓存，不降低刷新频率，不改文案、按钮条件、玩法或存档。配对CPU测量中，五屏数据计算由正常状态1.580ms降至0.363ms、故障状态4.111ms降至0.894ms（约77%–78%）。这是Development/NullRHI下该部分的计算耗时，不是总帧率结论。

335帧、1675块屏逐字段对照一致；真实维修保存失败、打开船员管理重试、关闭面板继续维修，以及21份本轮运输/经营/读档回归通过。首轮测试步骤遗漏及修正保留在共享日志。已清理2.770GiB再生缓存，源码、资源、证据、个人存档和Unity备用保留。

**工程源码已更新，尚未安装到运行版。** Discovery仍在运行，同源Shipping的1080p/720p设备屏、实际输入及帧耗时待验；与MAIN263/264追尾和停靠验收合并安排。桌面MAIN259-r3、编辑器Play MAIN238保持，没有本轮新实机图或常驻测试。

[CPU验收与待验清单](Automation/Evidence/Presentation265-20261031/review.json) · [清理记录](Automation/Evidence/Presentation265-20261031/cleanup.json) · [Claude提示词](Docs/ArtRequests.md)。

## MAIN264：自动停靠碰撞补漏完成，待实机验收（2026-10-31）

最后对位及最终姿态归零现在先检查船体净空；受阻立即停车，清障后按 C 恢复。偏离入口轴线或高度的船先在门外对齐再进港，保持一键导航，不加存档字段。两站真实地图碰撞、独立测试档和完整货运回归通过。

**源码已修，尚未安装**：34项原生专项与20份本轮回归通过；GPU短暂空闲后Discovery启动，未进行画面测试。追尾视角、双分辨率进港/停车/C恢复，以及新P1几何下门梯装卸仍待验。桌面MAIN259-r3、编辑器Play MAIN238保持，个人档和Unity备用未动。Claude两站P1尚未交齐，无作者返修项。

已清理2.767GiB可再生编译缓存，无测试进程残留。[工程回执](Automation/Evidence/Docking264-20261031/review.json) · [接口及待验项](Docs/ArtContracts/docking-clearance-main264.json) · [Claude提示词](Docs/ArtRequests.md)。

## MAIN263：默认航行追尾候选CPU通过（2026-10-31）

镜头按实际行进方向跟随，倒退入泊位也能面向站口；右拖保留自选角度，Home恢复自动跟随。保留防穿墙扫球并缓慢回伸，不改玩法或存档。两站原生进港、星系换基及独立合成档回归通过。

**仍是默认关闭的候选**：用户游戏运行，GPU画面/手感待验，桌面MAIN259-r3、编辑器Play MAIN238不变。Claude继续MAIN262两站P1。已清理2.765GiB临时编译缓存。

[回执](Automation/Evidence/Camera263-20261031/review.json) · [接口与GPU待验项](Docs/ArtContracts/flight-camera-main263.json) · [Claude提示词](Docs/ArtRequests.md)。


## MAIN262：麦穗站与远望站P0已验收，P1可开始（2026-10-31）

两站分件方案通过CPU审阅，已补现装机库14个挂点、实际进港/相机数据与P1制作接口。进近冠保留为独立候选，并须接到实际屋顶。暂无作者阻断，不重复P0。

新空间站尚未安装；真实P1碰撞、任意手动姿态和GPU仍待验。桌面MAIN259-r3、编辑器Play MAIN238、个人档和Unity备用不变。

[P0回执](Docs/ArtContracts/ART-WORLD-02-P0-main262-review.json) · [P1工程契约](Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json) · [Claude提示词](Docs/ArtRequests.md)。

## MAIN261：WORLD01纹理原生验收通过，显示层仍为隔离候选（2026-10-31）

10张贴图导入与独立重开通过，两张高度图保持16位、遮罩保持8位，Windows CPU烘焙逐字节一致。新增远近层完整就绪/回退规划和五港太阳方向接口；20份本轮合成档回归通过。接口尚未连接真实渲染加载和帧提交，不能把此结论视为无缝进近已上线。

塔科夫运行，本轮没有GPU验收或新实机截图。**桌面MAIN259-r3、编辑器Play MAIN238**不变；存档、Unity备用、Claude冻结源保留。无作者阻断，Claude继续两站近景P0。已清理3个再生缓存约2.758 GiB，测试已结束。

[原生回执](Docs/ArtContracts/ART-WORLD-01-P1-main261-native-review.json) · [显示接口与待验项](Docs/ArtContracts/ART-WORLD-01-runtime-layers-main261.json) · [Claude提示词](Docs/ArtRequests.md)。

## MAIN260：WORLD01 P1通过CPU验收，原生接入待做（2026-10-31）

新交星系层/青禾进近包174文件核对通过，作者13/13及贴图精度/所有权边界复核完成；无作者阻断，原包冻结。60km远近对照仍有可见接缝，实际加载切换、材质照明及GPU需要Codex隔离接入验收，不能视为已上线。下一Claude主任务为麦穗站/远望站近景P0，正式制作仍等专项工程接口。

[验收回执](Docs/ArtContracts/ART-WORLD-01-P1-main260-review.json) · [Claude提示词与任务](Docs/ArtRequests.md) · [CPU进近方案，非实机](../Starship-Interior/artifacts/gameplay-art/ART-WORLD-01-system-foundation-v1/staging-p1/previews/W01S-1-approach-pairs.png)。桌面 **MAIN259-r3** 已更新，编辑器Play仍 **MAIN238**；个人存档、Unity备用与Claude源未改。本轮CPU临时目录已回收，无后台检查残留。

## MAIN259：桌面已更新至验收通过的 r3（2026-10-31）

原桌面“逐光：边境航线”和工程内启动入口已切换至 **MAIN259-r3**，原 UserDir 与 Unity 备用未变，旧MAIN233-r2包及快捷方式备份保留；没有启动个人档。Unreal编辑器Play模块仍为MAIN238。

修正贸易页供需标签竖排、自动验收过期按钮名。独立Shipping完成经营页720p/1080p、标牌/交互、轮机员授权维修与重开、Flight237量子/大气/浮标双分辨率；逐字节范围证明保留未改玩法的600秒、18趟、55次重载证据。实际玩家视口与Slate委托已验，不等同人工键鼠驾驶。测试中0原生窗口、0提权、0网络端点。规则3、机器人、新遭遇与WORLD01层仍未启用。

[发布检查点](Automation/Evidence/Desktop259-20261031/status.json) · [验收汇总](Automation/Evidence/Desktop259-20261031/acceptance-summary.json) · [实际画面审阅及非阻断后续](Automation/Evidence/Desktop259-20261031/visual-review.json) · [安装与回退](Automation/Evidence/Desktop259-20261031/desktop-installation.json)。本次结束清理9个再生缓存10.357 GiB，候选/回退包、资源、存档与证据保留。无后台测试残留。

## MAIN258：P1准备清单已验收，制作顺序与待定接口已同步

27文件/114个FBX引用和8项检查通过，无作者返修；八项决定已给Claude。006D沿用已验B隔离候选，天体先复用现有贴图，以连续分层过渡准备一条启明→青禾完整进近切片；三港扩建排后。纯CPU参考通过边界/五港/分辨率检查，尚未成为运行时渲染器。

[回执](Docs/ArtContracts/ART-WORLD-01-prep-main258-review.json) · [决定补充](Docs/ArtContracts/ART-WORLD-01-prep-decisions-main258.json) · [Claude提示词](Docs/ArtRequests.md)。本轮不改玩法、资产或存档，**Play MAIN238、桌面MAIN233-r2**保持；rules3须完成同源实机验收后才用于新航次，旧航次不迁移。

## MAIN257：首个星系P0通过CPU评审，P1制作接口已给出

WORLD01冻结包128文件与全部清单一致，作者17/17和独立坐标/太阳方向/引用检查通过；四张CPU拼板已查看，无作者阻断。P1采用偏移恒星及矿业母巨星固定时刻候选，五港主太阳方向已给出；不改变现有位置、航路或存档，不把候选轨道视为动态天文系统。

[回执](Docs/ArtContracts/ART-WORLD-01-P0-main257-review.json) · [P1契约](Docs/ArtContracts/ART-WORLD-01-system-layers-main257.json) · [Claude主任务提示词](Docs/ArtRequests.md)。下一美术主交付是可接入星系层及启明→青禾大气/地形交接切片。当前只是CPU概念验收，未导入Unreal或做GPU；**Play仍MAIN238、桌面MAIN233-r2**。以下为历史检查点。

## MAIN256：连续航路接管CPU通过，正式版本保持

候选已接到隔离Session/Gameplay：沿航路减速退出、惯性手动飞行、C返回航路、暂停/面板、保存失败与独立重开。28项专项、16份当前范围回归、两趟原装卸结算通过。临近进近点按X保持停止，C完成姿态收敛后才接原着陆。rules2旧档不转换；rules3由隔离候选开关显式启用。

源码在工程，**当前Play模块仍MAIN238，桌面MAIN233-r2**；驾驶手感、实际图形与完整极限扫掠待验。塔科夫运行，未做GPU。已清理约2.75GiB临时缓存，保留所有证据和资源。[回执](Docs/ArtContracts/FLIGHT-main256-pilot-review.json) · [CPU验收图（非实机）](Automation/Evidence/FlightPilot256-20261030/flight-pilot256-cpu-preview.png) · [Claude提示词](Docs/ArtRequests.md)。

## MAIN255：连续航路候选通过CPU验收，尚未切换正常飞行

已实现绕行曲线、连续位置/速度/加速度和随航迹朝向；20条港间航路103项检查及现有独立合成完整流程通过。保守净空使用明确的20m球形测试包络，真实K-01扫掠、接管适配、速度与姿态调校及GPU体验仍待验。旧rules2与个人档未修改，**当前Play模块仍MAIN238，桌面MAIN233-r2**。

[工程回执](Docs/ArtContracts/FLIGHT-main255-path-review.json) · [CPU路线对照图（非实机）](Automation/Evidence/FlightPath255-20261030/flight-path255-cpu-preview.png) · [Claude主项目提示词](Docs/ArtRequests.md)。本轮无窗口、输入、GPU或UAC；已清理约2.75GiB结束宿主缓存，保留资源、源文件、合成档和证据，无常驻测试。WORLD01尚无冻结包，继续由Claude制作。

## MAIN254 / MAIN253：遭遇P1 CPU通过；分层飞行与星系制作已立项

COMBAT01 P1的113文件与清单一致，作者检查复跑22/22；暂无作者阻断。外部C/X/E行接受左扩40px、16pt，屏内目标按真实位置裁切。修复源码呈现器在保存失败时错误隐藏目标的问题，普通令牌NullRHI专项186项及完整合成流程通过；冻结作者包未改。上述是CPU/原生逻辑证据，**新遭遇HUD未安装，真实Slate输入、照明/玻璃和GP008亮度仍待验**。

正式工程模块仍MAIN238，桌面MAIN233-r2，入口保持`WayfarerPlay → Play`。Tarkov运行时不做GPU；个人档、Unity备用和Claude源保留。结束宿主可再生缓存已清理约2.75GiB，无常驻测试。[验收回执](Docs/ArtContracts/ART-COMBAT-01-P1-main254-review.json) · [作者CPU样张（非实机）](../Starship-Interior/artifacts/gameplay-art/ART-COMBAT-01-visual-integration-v1/staging-p1/keyframes/S2-sea_720.png)。

新的飞行方向已写入[总体策划9.1B](Docs/总体策划.md)：连续姿态/加减速与有依据的绕行，近景视差、天体方向和稳定星空提供运动参照。当前只完成代码现状快照和[WORLD01制作契约](Docs/ArtContracts/ART-WORLD-01-system-foundation-main253.json)，**尚未实现新轨迹或安装完整星系**。[Claude完整连续提示词](Docs/ArtRequests.md)。下方为历史检查点。

## MAIN251：炮口插槽已通过；遭遇整体呈现尚未安装

炮口补包已通过原生导入、全父子链和独立重开。首次遭遇P0已审阅，P1采用紧凑导航、屏内目标裁切框；CPU预演不等于实机。工程MAIN238、桌面MAIN233-r2保持，战斗后端与新HUD尚未启用。

**GPU待验：**游戏进程运行时暂缓。队列包括MAIN250最终贴花、完整舱内照明/玻璃、GP008尺寸亮度及首次遭遇双视角HUD；先确认无玩家且持续空闲，再用隔离普通令牌无窗口入口验收。结果见[MAIN251回执](Docs/ArtContracts/ART-COMBAT-01-P0-main251-review.json)，Claude继续主任务见[ArtRequests](Docs/ArtRequests.md)。

## MAIN249：炮塔碰撞小修通过，尚未安装

E248-01已通过CPU独立复算和隔离Unreal创建/重开后的真实碰撞查询。T2的22个形状符合预算；T1只作对照。Claude可直接继续P1-A材质与制作流程，无需重复出碰撞或UI。完整游戏门梯扫掠、热区/承力和GPU仍待验，G1/G2仍为待实现契约。

正式工程模块仍MAIN238，桌面MAIN233-r2；本轮不改玩法、个人档或Unity备用，没有新实机画面。[验收回执](Docs/ArtContracts/ART-GP-010-K01-defense-collision-main249-review.json) · [Claude完整提示词](Docs/ArtRequests.md)。下方保留历史进度。

## MAIN243补充：机器人完整协作候选CPU通过

32项真实舱内协作检查通过：收展、让行、维修、保存失败和合成重开，已修待命净空、逐帧冻结与斜路径支撑。原玩法/存档格式及正式人类初始化不变。尚未做同源Shipping/GPU，故未安装机器人或更新桌面；GPU繁忙时继续排队。已清结束缓存2.743GiB。

[工程回执](Docs/ArtContracts/ART-GP-006-ROBOT-duty-main243-review.json) · [本轮UI验收及Claude提示词](Docs/ArtRequests.md)。以下为历史记录。

## MAIN244：首次遭遇界面CPU审阅完成，等待三组定向返修

206文件哈希与作者21/21通过，旧六个反例关闭；独立检查发现事件门禁、零方向箭头与组合重试优先级问题，已给出精确返修。图文布局保留，不启用战斗或替换桌面。GPU待空闲与实际后端接入，CPU拼板不作实机证据。

[验收回执](Docs/ArtContracts/ART-UI-04-encounter-guidance-main244-review.json) · [Claude小修后主任务提示词](Docs/ArtRequests.md)。正式模块仍MAIN238、桌面MAIN233-r2。以下为历史记录。

## MAIN242：遭遇界面只读边界完成，尚未启用战斗

新增源码准备了未知值、暂停/保存失败与事件去重接口，50项专项及原货运/维修/读档CPU回归通过。没有遭遇权威后端或新的UI画面；Claude正在制作UI-04-P1，原包和MAIN241契约冻结。正式工程模块仍MAIN238，桌面MAIN233-r2。此轮未用GPU、未接触个人存档或Unity，已清结束缓存2.739 GiB。

[验证回执](Docs/ArtContracts/ART-UI-04-runtime-main242-review.json) · [Claude连续提示词](Docs/ArtRequests.md)。下方为历史记录。

## MAIN241 · 首次遭遇界面P0验收与正式接口（2026-10-30）

已审阅Claude UI-04-P0：148文件/147哈希一致，作者17/17复跑通过，五张CPU拼板与流程图已看。接受38状态/短文案/布局作为P1起点；独立六个反例归并三项：未知组件/跟踪不能补正常或清晰，保存失败不能仍显示自卫执行或触发炮火，组件日志不能取字典第一项（空值还会异常）。均一次并入新P1，原P0不改、不单独重出。

接口结论：导航页点选脱离/自卫，不新加键；战斗冷却不直接映射现装冷链；终端/暂停冻结遭遇双方，保存失败停止推进、恢复最后完整检查点；结束后玩家C接管原航路。43字段加2个门禁辅助字段已定义为**待实现契约**，不是现装接口。本轮仅工具/文档/CPU证据，未启用战斗、未读写个人档、未改游戏代码/资源/Unity/桌面，也没有GPU、窗口或常驻任务。

契约：[MAIN241](Docs/ArtContracts/ART-UI-04-encounter-guidance-main241.json)；证据：`Automation/Evidence/EncounterGuidance241-20261030`；Claude完整连续提示词见[ArtRequests顶部](Docs/ArtRequests.md)。原MAIN239契约和所有作者包保持冻结；机器人MAIN240候选仍待同源Shipping及GPU/完整协作验收，本轮不重复相关工作。无大型临时产物需要清理。

## MAIN240：机器人支撑候选已过CPU，尚未安装

当前可运行工程仍MAIN238，桌面MAIN233-r2。机器人P1已交齐并完成原生导入；本轮修复地面/压板支撑、转向轮缘与待命收纳位置，四条路线及三档轮胎表面检查通过，未改玩家碰撞或作者模型。代码只在隔离测试启用；原角色继续可用。

NIKKE仍在运行，GPU验收未启动，也没有新实机图。下一次须生成MAIN240同源候选并确认地面CPU数据保留，再验材质/动态LOD/收展、机器人让行与维修完整流程；旧MAIN239包不能替代。个人档、Unity备用和Claude冻结源保留，已清结束缓存2.734GiB，无常驻测试。[本轮回执](Automation/Evidence/RobotSupport240-20261030/review.json) · [实机待验清单](Automation/Evidence/RobotSupport240-20261030/gpu-pending.json) · [Claude连续提示词](Docs/ArtRequests.md)。下方为历史记录。

**当前工程：MAIN238；桌面仍为已验 MAIN233-r2（2026-10-30）。** 飞行套件E237-01说明补包验收完成，无需Claude重出。机器人瞬态收展/停止反向/轮速接口和轮机员只读输入已编译、通过28项专项与3项真实流程适配检查并安装工程代码；完整独立档货运、维修、失败恢复和读档回归通过。当前仍显示原轮机员，机器人P1未交齐，尚未绑定可见模型或启用收展移动门禁；真实机构净空、门槛支撑和GPU留待P1。

入口保持 `WayfarerPlay → Play`。无存档格式/玩法/碰撞/资源变化，Unity与Claude源保留；本轮不运行GPU、不更新桌面、不占用输入或弹窗。已清理结束宿主可再生缓存，源码、全部证据及回退保留。[本轮简报与证据](Automation/Evidence/RobotRuntime238-20261030/review.json) · [运行接口](Docs/ArtContracts/ART-GP-006-ROBOT-runtime-main238.json) · [Claude连续任务](Docs/ArtRequests.md)。下方保留历史记录。

**当前工程：MAIN237；桌面：已验收 MAIN233-r2（2026-10-30）。** 飞行视觉套件已接入：量子航行/进入退出/真实中断、青禾大气和固定进近浮标。保持原导航、碰撞与存档；使用 `WayfarerPlay → Play`，`C` 导航接管、`V` 座舱/整船切换。机器人折叠小样已完成工程回执，仍未替换现有人物，Claude 接续 P1 正式模型。

已完成独立存档CPU回归及标准档1080p/720p真实Shipping验收，76张对照图、162项流程检查；包含暂停、手动接管、保存失败/重试/退出重进及远望站、青禾、矿港到站交付。修复接入中的封包槽名、船壳/HUD叠光和材质通道错误。游戏流程由内部Slate/输入代理驱动、时间加速，不称人工驾驶手感验收；远距LOD全部切换及长时GPU负载仍待专项。作者包和个人档未改，Unity备用保留，桌面未替换。 已清理本轮结束宿主13处可再生缓存10.286GiB，原始证据和回退保留。

[本轮验收与限制](Docs/ArtContracts/ART-FLIGHT-01-main237-review.json) · [安装/回退](Automation/Evidence/FlightVisuals237-20261030/installed.json) · [机器人折叠接口](Docs/ArtContracts/ART-GP-006-ROBOT-fold-main236.json) · [Claude连续任务](Docs/ArtRequests.md)。下方为历史检查点。

**当前工程与桌面：MAIN233（2026-10-29）**。ART-UI-03驾驶指引已接入：`V`快速切换座舱/整船视角（不离座），`C`导航接管，`X`制动，`Tab`查看驾驶要点。主仪表按真实航段显示全程剩余时间或返回航路偏离；暂停/保存失败隐藏动态读数。保存恢复旧通知、按键遮挡主仪表已修复。1052项CPU回归、1080p/720p实际Shipping合成档流程通过；36张关键视图留证，无OS窗口/输入/网络/UAC，不等同人工驾驶手感验收。

Unreal仍从`WayfarerPlay → Play`查看，原桌面入口已指向MAIN233-r2，UserDir不变。个人档、Unity备用、Claude冻结包保持；旧版本可回退。[验收回执](Docs/ArtContracts/ART-UI-03-P1-main233-review.json) · [实际驾驶画面](Automation/Evidence/ShippingAcceptance/20261029-233911-0267bbf0/stellar-10-03.png)。量子特效、星球大气和空间参照物仍待ART-FLIGHT-01资源，不算完成。

**机器人候选MAIN234**：P0只读CPU审阅，选A轮式+独立骨架；胶囊底帽外露/门槛/轮轴说明需补证，未原生导入或安装。用户新增待命折叠/工作展开，先交机构灰模再冻结精模，沿用现有派工、碰撞和存档。[机器人回执](Docs/ArtContracts/ART-GP-006-ROBOT-main234.json) · [Claude连续任务提示词](Docs/ArtRequests.md)。下方为历史检查点。

**当前工程与桌面：MAIN232（2026-10-29）。** ART-UI-02 P2维修协作界面已接入共享接口并发布。修正Tab状态卡拉宽、终端提示与通知重叠，以及轮机员途中状态误弹通知。独立CPU/原生检查通过；同源Shipping在1080p/720p完成46张玩家视口及248项流程检查，覆盖实际到岗、授权、玩家接管、失败重试和新进程恢复。使用原桌面入口，或Unreal打开 `WayfarerPlay → Play`。个人存档路径、Unity备用及Claude冻结源保持。

这些是独立合成档、真实客户端和内部Slate操作，不等同于人工驾驶手感验收。风机/旧故障/低余额/修复后超温等其它分支本轮以CPU证据为主；720p少量长句换行列为后续精简，无遮挡操作。UI-03接口契约已补齐但尚未实现；下一美术大项目按职责设计维修作业机器人，不限定人形/双足，现有人形仍保留。[本轮验收与发布](Automation/Evidence/RepairShipping232-20261029/review.json) · [实机画面](Automation/Evidence/RepairShipping232-20261029/visual-review.json) · [Claude连续任务提示词](Docs/ArtRequests.md)。下方保留历史检查点。

**MAIN231：P2候选代码已接入，CPU/原生验收通过；实机待验。** 153条文案与HUD/设备屏/船员页/Tab接入共享维修接口，987项独立CPU/NullRHI检查通过（P2专项30项）。修正失败上下文、暂缓原因、普通成功通知去重和720p字号/间距适配，不改变维修规则或存档格式。P2及12个相关冻结包完整，暂无作者阻断返修。

Discovery运行且GPU约90–92%，本轮未启动图形验收。Shipping 1080p/720p清晰度、按键条/通知间距、座舱可见带和实际流程仍待验，**候选尚未安装：已安装工程模块MAIN230，桌面MAIN227**，继续使用原入口。个人档、Unity备用、Claude源保持；已清理3处结束缓存2.712GiB，没有常驻测试。[本轮结果](Automation/Evidence/RepairUI231-20261029/review.json) · [实机待验清单](Automation/Evidence/RepairUI231-20261029/shipping-acceptance-pending.json) · [Claude下一主任务提示词](Docs/ArtRequests.md)。下方为历史检查点。


**MAIN229：维修方案P0补充审阅完成，未改运行版。** 53文件与作者9/9检查通过，26状态/78文案可作P2起点；P0/P1继续冻结，按MAIN228接口及MAIN229补充处理失败动作归属、修好后仍超温、终端暂停和保冷标签。六张720p设计图已看，正式字号与GPU可读性待P2接入验。工程/桌面仍MAIN227。[具体条目与接口补充](Docs/ArtContracts/ART-UI-02-P0-main229-review.json) · [Claude正式资源提示词](Docs/ArtRequests.md)。

**最新接口工作：MAIN228（仅方案审阅，运行版本仍MAIN227）**。ART-UI-02维修与轮机员协作方向、四项呈现变化已接受，IF-15～20字段/来源/刷新契约已确定。P1哈希与作者6/6检查通过，独立核对发现权限模型两处偏差，并补暂停/保存失败/事件去重/条件文案边界；Claude在新P2一次修正后直接交正式界面资源。未改运行代码、未GPU或客户端验收，本轮不更新桌面，不动个人档/Unity/冻结包。[接口契约](Docs/ArtContracts/ART-UI-02-repair-crew-main228.json) · [审阅回执](Automation/Evidence/RepairInterface228-20261029/review.json) · [下一轮Claude完整提示词](Docs/ArtRequests.md)。B3“开放边不新增”勘误已记录，沿用MAIN227证据。

**当前工程与桌面：MAIN227（2026-10-29）**。ART-UI-01 三批界面重构已接入：简洁 HUD、三块驾驶舱仪表、五块设备屏、经营/船员/弹窗布局，以及23块新标牌（替换15块、新装8块）。控制台采用40mm文字；修掉遗留悬空标题和冷链读数，相关读数保留在设备屏。原报价确认、交互、碰撞和存档规则不变。Unreal 打开 `WayfarerPlay → Play`，或直接使用原桌面快捷方式。

919项CPU/NullRHI检查、真实Shipping178项检查及57张视图通过；实际客户端使用独立合成档和内部Slate事件，全程无OS窗口/输入/UAC，不等同于人工驾驶手感验收。23牌原生三角/轮廓与源一致、无新增缺面，MI_Sign槽位、NoCollision/无投影/无Nanite已核对；平面字自带轮廓边，不宣称全部水密。后方站姿遮住部分控制台字按正常几何保留；旧托架共面问题继续后排。Claude无新增阻断返修，三批源包与作者flags保持冻结。

工程资源及DLL、桌面入口安装后哈希一致；原UserDir、个人档、Unity备用和旧版回退保持。清理15处已结束的可再生缓存10.185GiB，保留候选、原生资产、源、证据与备份，无仍运行的自有测试。[本轮验收与安装](Automation/Evidence/Interface227-20261029/review.json) · [真实座舱标牌画面](Automation/Evidence/ShippingAcceptance/20261029-175031-39cd8139/ui-24-41.png) · [Claude下一主要任务](Docs/ArtRequests.md)。以下检查点保留历史状态，以本条为准。

**当前工程与桌面：MAIN223（2026-10-29）**。首名轮机员正式模型已绑定到招聘、移动与到岗维修流程；修复船员页任务状态不刷新。正常Shipping用独立测试档通过招聘、材料授权、维修、保存失败重试和第二进程重开，12张玩家画面已审。原桌面快捷方式可直接启动，或 Unreal 打开 `WayfarerPlay → Play`；启明港 `V → 船员` 雇佣。保持原个人存档路径与Unity备用，未读取个人档。[发布、证据与回退](Automation/Evidence/EngineerInstall223-20261029/review.json) · [实际维修完成画面](Automation/Evidence/ShippingAcceptance/20261029-140950-aef1c961/crew-flow-02.png)。人物仍是简化候选，没有维修接触动作；编辑器专有VSM警告待单独复核。

**MAIN224美术验收**：GP007-P2与GP008-P1通过隔离工程/GPU原型验收，尚未安装或启用完整战斗。GP008五类表现完成20张实际UE图，推荐侧尾焰贴片搭配正后锥面；没有新的阻断返修。Claude下一主要任务为ART-GP-009首次遭遇HUD源套件。[GP008回执](Automation/Evidence/CombatFeedback224-20261029/review.json) · [尾焰UE预览](Automation/Evidence/CombatFeedback224-20261029/gpu-20261029-135046-434485c9/thrust-side-standard.png) · [Claude完整提示词](Docs/ArtRequests.md)。GPU截图是隔离SceneCapture，完整触发/时序/池回收/实战负载尚未验证。收尾清理33.377GiB临时缓存及失败准备副本，源/证据/回退保留；没有常驻后台测试。

以下为历史检查点，当前状态以上文为准。


**MAIN222接口补包已验；Claude主要任务已明确。** 拦截艇说明补包逐文件和坐标/方向/闭合碰撞范围通过，无新增模型返修。下一工作为新副本的单艘P2基础PBR/LOD外观候选，原灰模/轮机员/源文件冻结，未装入正式游戏。[完整Claude提示词](Docs/ArtRequests.md) · [工程契约](Docs/ArtContracts/ART-GP-007-P2-visual-v1.json)。

**MAIN221：12m拦截艇灰模通过CPU/原生工程验收（2026-10-29）**。独立副本的12件装配、16盒碰撞、6插槽、门0–90°及炮管99.83cm滑移已复核；无需拆门或重做模型。GPU外观、实际飞行与战斗接入未验，候选未装入正式Content，当前Play仍为MAIN220、桌面MAIN215保持。灰模原包及所有存档不改。[验收回执](Automation/Evidence/Interceptor221-20261029/review.json) · [接入约定](Docs/ArtContracts/ART-GP-007-P1-main221-engineering.json) · [Claude文档补充提示词](Docs/ArtRequests.md)。GPU待验队列新增本灰模真实光照/机构表现；不与轮机员r3或VSM黄字的待验结论混用。

**MAIN220：维修权限修复已更新 Unreal 工程（2026-10-29）**。修改材料授权不再解除玩家的维修接管，也不重置半程维修；只有明确“委派冷链维修”才复工，状态会显示“由你接管”。836项独立CPU/NullRHI检查通过，含终端命令、两处保存失败、途中重开、一次扣料/工资与真实胶囊通行。下次打开`WayfarerPlay → Play`即可使用；桌面仍MAIN215，个人档、Unity备用和美术保持。没有运行GPU验收，正式轮机员模型仍未安装。[验证与回退](Automation/Evidence/EngineerCommands-20261028/review.json) · [Claude拦截艇灰模任务](Docs/ArtRequests.md)。

**MAIN222续验完成（2026-10-29）**：修复手动动画没有更新LOD的问题，代码已装入工程。独立CPU623项、实际Shipping235项及99张截图通过；三档动画、自动LOD和真实舱内位移已验，背部尖折未再现。角色仍是隔离候选，尚未正式绑定/安装，简化人物外观不代表最终美术定稿；桌面MAIN215保持。清理10.16GiB可再生缓存，个人档、Unity备用和Claude源未动；无运行中测试。[本轮完整回执](Automation/Evidence/EngineerLOD222-20261029/review.json) · [舱内行走实机图](Automation/Evidence/ShippingAcceptance/20261029-122934-5c498c75/engineer-22-94.png)。下一工程项是正式角色绑定及完整招聘/避让/维修/重开验收，不能直接发布当前testOnly包。

**MAIN219 轮机员 r3：隔离实机包已备妥，等待玩家游戏退出（2026-10-28）**。沿用 MAIN218 的978项CPU/原生通过结论，已完成99视图固定Shipping候选的编译、资源与普通令牌静态检查。启动前识别到 `NIKKE.exe` 正在运行，未启动图形客户端；已加入玩家活动保护，不因为瞬时低GPU而开测。待验背面/斜后全周期、idle27、wait腋窝/正面条、自动LOD和实际位移脚滑。**角色未安装，工程MAIN217、桌面MAIN215保持。** 正式三项封包指针已恢复、6055受保护文件与三冻结包保持；清理7.475GiB再生缓存，候选包及失败/成功证据保留，无继续运行的测试。后续按报告中的固定resume步骤直接复用，不重新封包。[当前验收状态](Automation/Evidence/EngineerCharacterR3-20261028/gpu-review-main219.json) · [Claude接手](Docs/ArtRequests.md)。


**MAIN218 轮机员r3：CPU/Unreal导入复核通过，GPU待验（2026-10-28）**。三档背部权重返修有效，原Skeleton/三动画复用且22骨/root保持，同导入路径未新增警告。GPU连续采样未满足空闲门槛，背面/袖窿和动态LOD实机验收未运行；**正式角色仍未安装**。开发代码MAIN217、桌面MAIN215保持。待空闲补三档三动画全周期背面/斜后、idle27、wait腋窝/正面条、自动LOD 0→1→2→1→0，再验移动脚滑/门口/维修表现。未启动任何后台待跑图形任务。[本轮结果](Automation/Evidence/EngineerCharacterR3-20261028/review.json) · [Claude冻结提示](Docs/ArtRequests.md)。

**MAIN217 轮机员动画驱动已更新工程（2026-10-28）**：行走按真实位移匹配步速，受阻/材料等待时停步，暂停/菜单/保存失败冻结姿态，读档后重建单一角色。838项CPU检查通过，隔离原生骨骼实际取样覆盖977个移动帧、20个等待帧和3次绑定；含中途读档及2秒材料授权等待的维修模拟94.4秒。修复了接入时未开启SingleNode导致留在绑定姿势的问题。**正式角色仍未安装，当前画面仍是占位；r3背部返修和移动脚滑/画面过渡待验。** 桌面保持MAIN215，个人档/Unity/Claude源不动；本轮未用GPU，清理2.685GiB缓存。[验收与代码回退](Automation/Evidence/EngineerPresentation-20261028/review.json) · [Claude当前任务](Docs/ArtRequests.md)。

**MAIN216 角色r2验收（2026-10-28）**：尺寸、22骨共享Skeleton、材质、三动画及三档LOD已做隔离客户端检查，18张真实玩家视口已审；发现背部中央错误权重造成明显尖折，Blender源文件同样复现，已给Claude唯一返修E216-01。正式角色暂不安装，工程/桌面继续下述MAIN215占位版。47.89cm/s原速与约54.07cm行走深度接受，手部接触目标待实测。生产资源、个人档和Unity备用未改；已恢复正式包指针并清理本轮7.474GiB缓存。[背面实机图](Automation/Evidence/ShippingAcceptance/20261028-165252-fa2838fe/engineer-22-01.png) · [完整验收](Automation/Evidence/EngineerCharacterR2-20261028/review.json) · [Claude返修指令](Docs/ArtRequests.md)。

**MAIN215 开发工程与桌面已更新（2026-10-28）**：占位轮机员采用47.89cm/s原步速，修复避让后玩家入座/切外部视角可能不再返回岗位的问题。821项CPU/真实地图碰撞检查通过，关闭驾驶门通行6.9秒，合成维修含一次读档92.4秒；22项实际客户端检查和8张画面已审。使用原桌面入口，或Unreal打开`WayfarerPlay → Play`；启明港`V → 船员`可雇佣。保留原存档目录、碰撞和Unity备用，清理10.142GiB缓存。Claude正式角色仍未安装，r2验收结果见上方MAIN216；非Shipping VSM黄字仍待复核。[验收与恢复](Automation/Evidence/EngineerGait-20261028/review.json) · [Claude接手](Docs/ArtRequests.md)。

**MAIN214 轮机员候选验收（2026-10-28）**：原包清单与源步态通过，Unreal导入/重开确认22骨、root顶骨及共享Skeleton；但绑定根骨100倍、动画根骨1倍，动画尺寸缩小100倍，暂不安装。选择47.89cm/s原步态，接受行走54.04cm深度，保持30cm径向；手部接触动作待工程测量。GPU播放、通行与动态LOD等单位返修后再验，桌面保留已更新的MAIN213。[结论与证据](Automation/Evidence/EngineerCharacter-20261028/review.json) · [Claude精确返修提示词](Docs/ArtRequests.md)。

**MAIN213 已更新工程与桌面（2026-10-28）**：修复地表标牌继承100倍缩放后伸进驾驶舱的巨大文字，退休遮天的旧展示球体；原模型、船体碰撞及存档路径保持。轮机员占位实体已接通移动、门口让路、到岗维修与招聘，服务页改为3列2行避免文字裁切。812项CPU检查、22项实际客户端操作和8张玩家视口图通过；合成往返为加速流程，不等于人工驾驶手感验收。直接使用原桌面快捷方式；Unreal打开 `WayfarerPlay → Play`，启明港 `V → 船员` 可雇佣。角色仍是占位模型，正式模型由Claude制作。清理已结束缓存10.142GiB，Unity备用、Claude源及个人存档未动。

**待验清单与GPU安排**：①编辑器的VSM非Nanite队列溢出黄字仍未完成复核：Shipping不编译此类屏幕警告，额外非Shipping诊断触及安全检查而停止，无有效结论；不关闭警告。②正式轮机员动画/包络和完整维修动作画面等资源交齐后验收。每次推进先检查玩家游戏进程、Play状态和GPU；游戏运行时先登记，继续CPU工作，无玩家游戏且GPU持续空闲后补验，不能仅凭低负载启动。没有额外常驻监控。 [验收、发布与回退](Automation/Evidence/EngineerRuntime-20261028/review.json) · [驾驶舱实机图](Automation/Evidence/ShippingAcceptance/20261028-153728-a0a00812/player-00.png) · [船员页实机图](Automation/Evidence/ShippingAcceptance/20261028-153728-a0a00812/crew-00.png) · [Claude当前任务](Docs/ArtRequests.md)。以下是历史版本状态。

**MAIN212（2026-10-28）阶段3A规则验收通过**：首名轮机员的雇佣、航程工资、材料权限和真实冷链维修规则已更新开发模块，791项CPU/NullRHI通过；尚未开放招聘按钮。角色实体移动、门口避让及到岗证据仍待阶段3B，不能把规则通过当作可玩NPC已交付。旧档查看/继续游戏不产生新船员费用；候选v12只供明确雇佣事务，已有精确旧档归档保护。桌面仍下述MAIN211，原入口可用。Claude三批设备成品基础CPU通过、未安装，下一主要资源为一名轮机员的模型/骨架/基础动作；已清理2.679GiB结束缓存。[验收与恢复](Automation/Evidence/EngineerRules-20261028/review.json) · [Claude任务与提示词](Docs/ArtRequests.md)。

**MAIN211（2026-10-28）开发工程与桌面已同步**：石脊矿料采购完成90项真实客户端检查，720p/1080p共16视图已审，保存失败不成交、重新报价只成交一次、退出重进恢复正常；复用未变玩法的745项CPU证据。使用原桌面快捷方式，或`WayfarerPlay → Play → 完成石脊备件补给 → V → 贸易 → 矿料`。沿用原存档目录，首次矿料成交才按既有规则留旧档归档并升v11；不回退覆盖新进度。Unity备用、个人档与Claude源未动，新交三批灰模尚未安装。清理10.884GiB临时缓存及重复包。[验收与恢复](Automation/Evidence/MineAcceptance-20261028/review.json) · [实机报价图](Automation/Evidence/ShippingAcceptance/20261028-133635-170ecd54/mine-19-01.png) · [Claude下一批成品任务](Docs/ArtRequests.md)。以下为历史记录；本轮不等于所有美术或人工驾驶体验已验。

**MAIN209（2026-10-28）已更新开发工程**：石脊可采购未被合同预留的矿料，经原装卸/量子航行运到轨道港出售；库存和启明加工线联动，报价提示采购后合同货源是否不足。入口：`WayfarerPlay → Play → 完成石脊矿场备件补给 → V → 贸易 → 矿料`。745项CPU/NullRHI检查通过，其中矿料专项38项、主链9次重进，涵盖分批出售、合同混装、保存拒绝和旧档归档。首次矿料成交升为v11并先留旧档原字节备份；查看报价不升级，旧桌面程序无法继续读取v11新进度，不可拿旧备份覆盖新进度。开发模块已安装，实际Slate/画面与人工节奏未验，桌面仍MAIN201。存档、Unity备用、Claude源和正式Content未改，清理2.672GiB结束缓存。[验收/恢复](Automation/Evidence/MineTrade-20261028/review.json) · [安装证据](Automation/Evidence/MineTrade-20261028/installation.json) · [Claude接手](Docs/ArtRequests.md)。

**MAIN205（2026-10-28）**：驾驶舱台面的明显阶梯阴影已通过局部VSM过滤修正，工程`DefaultEngine.ini`已更新，下次打开Unreal生效。三组隔离Shipping共66图、8机位环境对比和慢转头采样完成；帧时仅作本机短时检查。灯光亮度、模型、碰撞、玩法和存档保持，桌面仍MAIN201；Claude审美制作继续，P1/P2尚未安装。已清理7.457GiB编译缓存。[前后图](Automation/Evidence/CockpitShadow-20261027/before-after.png) · [验收与限制](Automation/Evidence/CockpitShadow-20261027/review.json) · [配置备份与回退](Automation/Evidence/CockpitShadow-20261027/installation.json) · [Claude接手要求](Docs/ArtRequests.md)。以下为历史记录。

**MAIN-202 当前状态（2026-10-27）**：桌面已更新MAIN201药品报价候选。109项真实客户端检查、720p/1080p共16视图通过，混装品质折价、保存失败不成交及退出重进恢复已验证；复用原707项CPU检查。r3完成49帧自动LOD及固定引擎画面对比，仍为隔离候选，未安装到开发/桌面；运动阴影与完整Play另验。Claude新增40件驾驶舱设备精细化任务，工程映射已给出。存档路径/Unity备用/源资源保持，清理2.67GiB再生缓存。[验收与回退](Automation/Evidence/ConsoleR3-20261027/review202.json) · [Claude详细任务](Docs/ArtRequests.md)。下方为历史记录。

**MAIN-201 当前状态（2026-10-27）**：药品报价候选已编译封包，707项完整地图CPU检查通过；启动前GPU恢复约94%占用，未启动实际客户端，桌面仍MAIN197。开发工程已安装MAIN201（药品规则与MAIN200相同，仅扩充固定验收）。Claude r3原生导入/重开138项通过，B近/中景1114/732面全保留、无开边；未安装美术，动态LOD/GPU另验。本轮清理缓存12.77GiB，存档、Unity备用、Claude源及待验候选保留。[状态与续验](Automation/Evidence/MedicineShipping-20261027/review.json) · [r3结果](Automation/Evidence/ConsoleR3-20261027/review.json)。以下为历史记录。

**MAIN-200 药品混装采购预估已修正（2026-10-27）**：低品质旧货与新货混装后，预计差价按混装品质计算，避免把亏损显示为盈利；实际交易、冷链和存档规则不变。707项无窗口合成流程检查通过，受测开发模块已安装。进入`WayfarerPlay → Play → V → 贸易 → 药品买入预览`查看；GPU布局未验，桌面保持MAIN197。临时缓存已清理8.005GiB，存档/Unity/Claude源保留。[证据与回退](Automation/Evidence/MedicineForecast-20261027/review.json)。

**MAIN-199 台面r2新增内容CPU验收完成（2026-10-27）**：UV补证和中段横缝候选接受；原生缺面的修复仍未交，本轮不安装、不重跑已知失败的冻结近景网格。开发及桌面保持MAIN197。GPU未执行，动态LOD与引擎画面未验；精确返修范围已收敛为B近/中景局部收口，旧包保持。[结果](Automation/Evidence/ConsoleR2-20261027/review.json) · [Claude合并r3任务](Docs/ArtRequests.md)。

**MAIN-198 台面美术r1已验收，需局部返修（2026-10-27）**：源级CPU检查通过，但独立Unreal导入/重开确认B近景少3面、中景少1面并留下微小开边，暂不安装；A与最远档完整，材质绑定/UV通道/包络正常。GPU未执行，不冒称可见漏光已证实。精确面索引、UV补证和LOD接缝建议已交接，开发及桌面仍为下述MAIN197。[验收证据](Automation/Evidence/ConsoleR1-20261027/review.json) · [Claude r2任务与提示词](Docs/ArtRequests.md)。

**MAIN-197 贸易页已验收并更新桌面版（2026-10-27）**：720p/1080p真实Shipping的117项检查、24张界面图通过，包含采购前食品去向比较、展开/滚动/收起、保存拒绝后的持续提示、重新报价和退出重进。686项既有CPU证据仅在源码未变范围复用。桌面及项目入口已指向本版，原存档路径不变；Unity备用、Claude源及MAIN192回退包保留。打开游戏后按`V → 贸易 → 预览食品买入 → 展开地区详情`查看。全程无原生窗口/OS输入/UAC，清理本轮可再生缓存10.10GiB；人工驾驶手感、新美术和全面经营平衡不在本次结论内。[验收与恢复](Automation/Evidence/TradeAcceptance-20261027/review.json) · [1080p采购预览](Automation/Evidence/ShippingAcceptance/20261027-165624-d08abd1d/trade-13-02.png) · [Claude当前返修](Docs/ArtRequests.md)。以下条目保留当时状态，以本条为当前版本。

**MAIN-196 采购前食品去向比较已更新开发工程（2026-10-27）**：`WayfarerPlay → Play → V → 贸易 → 预览食品买入 → 展开地区详情`可比较采购后整批食品（含已有货物）的成本与各港回收预估。取消、过期或保存失败时恢复显示实际持货；仍须原确认按钮才成交。686项CPU合成检查通过，受测DLL已安装；GPU采样未达连续空闲，实际布局/Slate点击待验，桌面MAIN192保持。[证据与恢复](Automation/Evidence/FoodPurchaseChoices-20261027/review.json) · [Claude当前任务](Docs/ArtRequests.md)。

**MAIN-195 食品出售地点比较已更新开发工程（2026-10-27）**：停靠并持有自营食品时，进入`WayfarerPlay → Play → V → 贸易 → 展开地区详情`，可比较三座轨道港的整批回收额、真实成本差额和原量子段时间；当前港显示现价，异港按下一次抵达预估，两地表港不虚构收购。只读，不替玩家选航线、不预留或买卖，也不升级旧档。664项完整地图CPU合成回归通过，受测开发DLL已安装；GPU仍未连续空闲，实际新布局/Slate点击待验，桌面保持MAIN192。Claude台面v1源级CPU通过但未安装，原资产和碰撞保持。[结果与恢复](Automation/Evidence/FoodDestinations-20261027/review.json) · [美术验收及提示词](Docs/ArtRequests.md)。

**MAIN-193（2026-10-27）已更新Unreal开发工程**：青禾可交易食品优先，报价和确认紧随对应货品；保存失败提示持续保留，重新预览后才能再确认。简化常驻说明，保留库存不足委托的风险，已预留货物单独说明；默认青禾→启明报价仍显示整批预估差价，明确选择地表目的地时不虚构转售预测。648项CPU合成档检查通过，包括69项贸易专项，受测DLL已安装。进入`WayfarerPlay → Play → V → 贸易`查看。GPU负载不稳定，本轮未验实际布局/点击，桌面保持已通过的MAIN192；不动存档、Unity和Claude源。[结果/备份/限制](Automation/Evidence/TradeUI-20261027/review.json) · [Claude继续制作的任务](Docs/ArtRequests.md)。

**MAIN-192（2026-10-27）已完成并更新桌面版**：修正卸货后HUD历史货量残留；632项CPU回归及同一Shipping候选0–11阶段通过，包含经营页展开/收起、导航接管、两港起降、维修与退出重进。10分钟测试完成18趟加速货运和55次同世界合成档重开；720p/1080p抽样画面已看，人工驾驶手感和新青禾美术未验。桌面“逐光：边境航线”及项目候选入口已指向MAIN192，原存档参数不变，旧包与Unity备用保留。约694GiB旧编译/烘焙缓存已清理。[发布与限制](Automation/Evidence/Release-20261027/review.json) · [入口回退证据](Automation/Evidence/Release-20261027/desktop-installation.json) · [Claude制作任务](Docs/ArtRequests.md)。下方各MAIN记录保留当时状态，以顶部最新条目为准。

**MAIN-191 青禾食品采购已更新开发工程（2026-10-27）**：完成青禾补给后，停靠青禾，按V查看整船→贸易→食品→预览买入/确认；使用真实农业库存与原装卸流程，再自行选择轨道港出售。食品采购与委托共用库存，预留合同货不能卖；价格与利润按实际交易显示，不保证每批赚钱。首次确认采购才升v10并原字节备份，浏览旧档不升级。完整WayfarerPlay CPU626项通过，专项47项及9次主链重开；受测DLL已安装。**桌面MAIN141、Unity备用、个人档和Claude源保持；GPU/真实页面点击及经营平衡未验。** [验收/备份/限制](Automation/Evidence/FarmTrade-20261027/review.json) · [Claude本轮已通过与下一轮提示词](Docs/ArtRequests.md)。固定CPU入口仍为`Tools/Run-Headless.ps1 -Task VerifyTransitPresentation`。

**MAIN-190航程反馈已更新开发工程（2026-10-27）**：修正偏航后C接管仍显示原航程倒计时的问题。返回航路显示当前偏离距离；正常导航明确为“至进近点约N秒”，不冒充已停靠；手动、暂停、终端/报告、保存失败及只读保护时不显示预计时间。Tab航行详情补充计时范围，不改速度、操作、碰撞、经济或存档字段。完整WayfarerPlay的9份CPU报告579项通过，其中状态/读档专项72项、7次合成档重开；受测DLL已安装，5867内容资产和配置不变。**GPU布局、舱内仪表实际显示及人工操作未验；桌面MAIN141、个人存档、Unity备用和Claude源文件不动。** 打开WayfarerPlay → Play，离港后看左上状态卡，Tab看解释。[验收与恢复路径](Automation/Evidence/NavigationFeedback-20261027/review.json) · [当前美术交接](Docs/ArtRequests.md)。固定CPU入口沿用`Tools/Run-Headless.ps1 -Task VerifyTransitPresentation`，MAIN183表现事件契约不变。

**MAIN-183量子表现接口已更新开发工程（2026-10-26）**：新增只读 `FWayfarerGameplay::TransitPresentation()` 与每消费者独立 `FCursor`。连续阶段/进度、暂停、步行视角、保存保护和真正手动中断分开；读档、恢复暂停及C接管不重播。成功保存重试会清除过期的退出失败标记。48项专项、7次合成档打开及完整WayfarerPlay/两港/货运回归共555项通过；安装DLL与隔离受测DLL一致，5867内容资产及配置不改。**这是代码接口，无新增特效或GPU验收；桌面MAIN141、个人档、Unity备用与Claude源保留。** 平常仍打开WayfarerPlay → Play，无需新建项目或迁移存档。[字段/消费契约](Automation/Evidence/TransitPresentation-20261026/presentation-contract.json) · [验收与恢复路径](Automation/Evidence/TransitPresentation-20261026/review.json) · [Claude提示词](Docs/ArtRequests.md)。固定CPU入口 `Tools/Run-Headless.ps1 -Task VerifyTransitPresentation`。


**MAIN-181青禾材质样板CPU隔离通过（2026-10-26）**：已接Claude r1–r4，20张贴图、6块分层地形、G1温室玻璃和W1河面导入/重开/SM6通过；修复旧导入忽略顶点权重的问题，原几何和独立碰撞不改。新DLL与8个样板显示件实际挂载已核实，完整WayfarerPlay隔离8报告402项通过，37新资产保留Staging。早期误用旧DLL的流程结论已单独更正。**未用GPU，未安装正式Content/运行DLL，不更新桌面MAIN141；个人档与Unity备用保持。** 当前普通Play代码已更新MAIN183，但美术仍为原正式资源，不会自动显示这些隔离样板。固定入口`Tools/Run-Headless.ps1 -Task VerifyQingheMaterial`仅用于CPU验收。[结果与限制](Automation/Evidence/QingheMaterial-20261026/review.json) · [Claude r5返修提示词](Docs/ArtRequests.md)。

**MAIN-179 航线决策信息已更新工程（2026-10-26）**：WayfarerPlay → Play → V → 航行，在停靠状态可比较各目的地类型、规划量子航距和量子段预计时间；展开“航距与时间说明”查看两港直线距离与充能/巡航/退出时间。委托→展开运输机会同时显示合同航段和异地接货的调船航段。仍是选目的地后一次C接管；预估不包含当地离港、进近、装卸和故障。20条航线、合成存档读写保护、连续运输及完整游戏NullRHI通过；运行DLL已安装，**未做GPU/实际Slate点击验收，桌面MAIN141不变**。[代码验收](Automation/Evidence/RoutePreview-20261026/review.json)。

**MAIN-180 青禾完整游戏隔离通过**：源/原生/重开前置检查及最终393项CPU流程检查通过。修正凸包检查器的Element→Body坐标转换后，五风机最大射线误差约0.003114mm；源资源不需返修。隔离接入为新公里级地形增加新旧场景兼容规则，起降、门梯、装卸结算、读档及地点关闭碰撞通过；24,068采样、133组机构包络未发现新增侵入。79候选资产保留在Staging，**未正式安装，未用GPU；桌面MAIN141、Unity备用和个人存档保持**。详见[验收结果](Automation/Evidence/QingheIntegration-20261026/review.json)及[Claude续作提示词](Docs/ArtRequests.md)。此前失败/内存竞争记录均保留。

**MAIN-178青禾收件检查（2026-10-26）**：近区法线r2尚未交付；远区staging-far已有40个FBX，但缺manifest、FILELIST、SHA256SUMS，未满足隔离验收条件。原近区/预览/补证哈希复核通过；不重复旧凸包测试、不导入半成品。本轮未启动引擎/GPU，正式资源、桌面MAIN141、存档和Unity备用保持。[具体缺项](Automation/Evidence/QingheAcceptance-20261026/receipt-main178.json) · [给Claude的交付指令](Docs/ArtRequests.md)。

**MAIN-177（2026-10-26）**：07号标牌双槽完成隔离原生导入/重开51项检查，原几何、两文字挂点和两个碰撞盒保持，3个新候选位于`Staging/Haven177/20261026-181023-955d41e4`。青禾近区源数据77项、2912实体三角的精确碰撞覆盖、65个Chaos凸包及12480次查询通过；7张CPU预览和补证已复核。发现四条地形共边法线不一致（最大约3.35°），返修清单要求只改法线的r2并检查近远连续性。**未安装正式Content/运行DLL，桌面MAIN141保持；没有GPU、个人存档或Unity变更。** 固定入口`Tools/Run-Headless.ps1 -Task VerifyMarkerPatch` / `VerifyQingheCollision`，只能用于隔离CPU检查。[完整结果](Automation/Evidence/MarkerPatch-20261026/review.json) · [本轮Claude返修提示词](Docs/ArtRequests.md)。下方MAIN176及更早结果为历史基线。

**MAIN-176启明完整游戏隔离联动（2026-10-26）**：复用67候选资产，实际WayfarerPlay的地点切换、手动/自动起降、门梯、装卸、结算及49次阶段读档通过；两港18条实际CharacterMovement路线通过。370项检查、24,068模拟样本、165组机构包络及新增碰撞启停正负对照通过。**仅CPU隔离副本，正式Content/运行源码/DLL、桌面MAIN141及存档保持；尚未GPU验收。** 首次沙箱编译出现.NET错误框，已加缓存预检和自有子进程错误框抑制，失败留证。Claude新07分槽和MOD r2已做源级复核，无需重复制作。入口：`Tools/Run-Headless.ps1 -Task VerifyHavenIntegration`（普通用户、独立ASCII宿主、合成档、NullRHI，不能当发布包）。[结果/限制](Automation/Evidence/HavenIntegration-20261026/review.json) · [Claude最新反馈和提示词](Docs/ArtRequests.md)。下方MAIN175是历史前置阶段。

**MAIN-175启明隔离候选（2026-10-26）**：21部件/35个LOD文件和11材质已完成原生导入、保存重开；480盒/57凸包的实际世界查询、地点关闭、14次LOD碰撞独立性通过。两侧文字Socket修正已能保存；尚未画面验证。新增67资产保留Staging/Haven175，**未安装正式工程**，现有WayfarerPlay/桌面MAIN141/存档/Unity保持。下一步在原游戏世界隔离副本接机构/装卸，再验GPU；120次旋转仅覆盖外进近区离散姿态，不代表全船任意驾驶。Claude KIT/NAV r2已复核，07牌独立材质槽接口及轮机员布局条件见[美术接手与提示词](Docs/ArtRequests.md)。[候选验收与入口](Automation/Evidence/HavenCandidate-20261026/review.json)。

**MAIN-174启明资源原生复验（2026-10-26）**：Claude最新A-r4/B-r3的配套清单、35个不变FBX及碰撞身份通过；正式57个凸包在独立Unreal NullRHI宿主完成原生生成、查询和保护区/固定朝向离港净空检查，最大轴向命中偏差约0.041mm。发现并在定向夹具修正07标牌挂点的引擎轴向翻转，源模型不改。另有4个旧概念代理的原生查询误差仍保留为工程待修，不冒称181个全过。新美术未写正式Content，材质/文字场景绑定、全船转动/机构和GPU验收尚待完成；`WayfarerPlay → Play`与桌面MAIN141保持。KIT-01组件索引和NAV-01导航概念已检查，具体改进及可直接发给Claude的详细指令见[美术交接](Docs/ArtRequests.md)。[原生验收证据](Automation/Evidence/NativeCollision-20261026/review.json)。

**MAIN-173导航验收与资源交接（2026-10-26）**：同一MAIN171开发源码的独立Shipping候选已在低GPU负载下通过固定10/11实际客户端检查，720p/1080p共14张导航视角逐张复核，新增引导/手动进近读数无可见裁切或重叠；航程中断重开、C接管及两地表港着陆/结算通过。无OS输入、原生窗口、提权或监听记录，人工驾驶手感与所有极端读数仍未验。开发入口仍`WayfarerPlay → Play`，桌面MAIN141保持。Claude精度返修的194项身份、181凸包通过独立CPU复核；文字朝向及006B新版配套清单待补，未安装新美术。未来船型/船员/模块/港区需求已补入[现有美术清单](Docs/ArtRequests.md)，分概念与正式制作门槛。[验收检查点](Automation/Evidence/navigation-acceptance.json) · [720p预览](Automation/Evidence/ShippingAcceptance/20261026-160235-7b448f62/stellar-10-00.png) · [1080p预览](Automation/Evidence/ShippingAcceptance/20261026-160235-7b448f62/stellar-11-04.png)。

**MAIN-172验收准备（2026-10-26）**：MAIN171最新代码已封成独立Shipping候选`Unreal-Candidate-20261026-153947-cf307132`，12,998容器条目/3,640必需资源、SM6及asInvoker/禁用Trace监听静态检查通过；源工程与安装模块保持MAIN171，未启动图形客户端、未切桌面。GPU开工约90%，收尾42–46%，仍高于15%/连续20秒的验收门槛；实际导航HUD待空闲按固定10/11入口验720p/1080p。Claude006A/006B的35个FBX完成补充CPU检查；新居住环精度及07号两侧挂点朝向需确认，资源未安装。见[美术返修说明](Docs/ArtRequests.md)及[本轮证据](Automation/Evidence/navigation-acceptance.json)。

**手动进近与停靠反馈（MAIN-171，2026-10-26；开发工程已安装、CPU通过，GPU显示待验）**：进入 `WayfarerPlay → Play`，离港后在驾驶位或整船视角手动驾驶，左上显示前速、X制动距离估算、附近泊位高差/横偏，并提示舷梯推进锁定、转向、减速或C接管。高差是停靠参考点偏差，不是船底离地净空；Space/Ctrl升降需松开按键。靠近不代表已停靠，C仍完成原对位/着陆与装卸衔接。量子、自动导航、步行和已停靠时收起该手动块；Tab可读解释。无新存档字段，不改速度、航路或碰撞。固定真实地图4趟货运、13次磁盘重开和原导航回归通过；152源码与安装DLL一致，5867内容资源保持。GPU持续约89–91%，本轮未运行图形客户端、未做实际Slate布局验收，桌面MAIN141保持。Claude r4与启明分件完成CPU初检，尚未安装，精度/引擎复验建议见[美术清单](Docs/ArtRequests.md)。[本轮检查点](Automation/Evidence/approach-feedback.json)。

**手动导航指引（MAIN-170，2026-10-26；开发工程CPU验证通过，显示待验）**：在 `WayfarerPlay → Play` 进入驾驶位或整船视角，离港后左上状态卡显示下一引导点、距离及相对船头的左右/上下角度；C仍一键接管，X制动。地表起降提示垂直爬升/对准/下降，量子段按原航路逐点提示，偏航先显示返回点。步行、停靠及保存保护状态收起。修复了手动爬升重进后读数使用临时航段的问题，依据已保存的位置恢复；没有新增存档字段或改变运动/碰撞。20条航线和160阶段边界、当前地图4趟货运/13重开通过。新Shipping包已封装并通过资源/普通权限静态检查，但GPU预检升至约90%，实际HUD画面验收已延后；没有启动测试客户端或改桌面，也没有遗留后台等待。[本轮检查点](Automation/Evidence/navigation-guidance.json)。

**环境接手接口（MAIN-168，2026-10-26）**：Claude启明/青禾r1已完成概念评审，坐标、真实船体/港区保护包络与20条现有航路已导出为[制作契约](SourceData/StellarEnvironment168/contract.json)。[返修和制作要求](Docs/ArtRequests.md)已写入；新港区美术尚未安装。本轮仅新增NullRHI只读接口审计，原手动/导航及两港货运回归通过，没有改变玩法、导航坐标、存档或现有渲染。运行入口仍WayfarerPlay → Play；桌面MAIN141、Unity备用和个人档保持。


**手动/量子驾驶验收与显示修正（MAIN-167，2026-10-26）**：开发工程已更新，入口仍为 `WayfarerPlay → Play`。新航程HUD常驻阶段、距离及手动/导航状态，底部显示W/S推力、A/D转向、↑/↓俯仰、Space/Ctrl升降、C接管、X制动。飞行中风险详情可展开，禁用目的地列表收起，右侧背景随内容收拢。新星系模式停用位置不正确的旧固定星球占位体，旧导航恢复原显示；没有替换Claude美术或改碰撞/存档协议。

实际Shipping两进程合成档验收通过：手动离港、C接管、量子中断/制动、退出重进、重接导航、青禾/石脊起降与装卸结算；14张720p/1080p真实HUD图完成定向复验，无原生窗口、提权或监听端口。加速模拟通过不等于人类驾驶手感或所有角度的闪烁验收。新天体/站体纵深仍待Claude，**桌面仍MAIN141，Unity与个人存档保留**。当前截图/范围见[最新检查点](Automation/Evidence/stellar-presentation.json)，[导航截图](Automation/Evidence/ShippingAcceptance/20261026-115302-3f70f738/stellar-10-03.png)。以下MAIN166记录为前阶段CPU基线，GPU后续以本段为准。


**量子航程＋手动驾驶候选（MAIN-166，2026-10-26，已安装开发工程）**：现在可在 `WayfarerPlay` 的 Play 中使用手动驾驶，或按 C 让导航接管。W/S 推力、A/D 转向、↑/↓ 俯仰、Space/Ctrl 升降、X 制动；这些键只在驾驶位或整船控制状态生效。手动输入交还控制，C 从当前偏移回归航路；量子途中可中断，保留实际位置，随后继续。导航仍可一次完成离港、轨道段、量子、进近与原停靠；离席自动导航保持，手动状态离席减速。

旧 v1–v8 在途档沿原航次完成，不重新解释旧位置；停靠后明确启航才启用 v9，SaveStore 先保留原始字节归档，失败拒写。未知航路定义只读保护。开发只使用独立合成测试档，没有读取、改写或自动迁移个人档。

**验证范围**：真实地图 NullRHI 已通过各港区可见物/碰撞隔离及恢复、手动离港和地表升降、制动/导航接管、量子中断、13 次磁盘重开，以及启明→远望→启明→青禾→石脊→启明的运输衔接。会话层另有 38 次独立重开，保存失败、旧档归档和原经济回归通过。原三站/两港的门梯、登船、起降及装卸回归通过。编译和 CPU 验收不代表驾驶手感、HUD 布局或 GPU 画面通过。

**视觉仍待交付**：三维星系位置和局部场景接管已接入，但天体参照、站体纵深、远景过渡及港外地形由 Claude 按 ART-GP-006 制作；现有站体模型尚未立体化重做。暂不发布桌面 MAIN-141，不动 Unity 备用、美术源文件或原 Content。[本轮检查点](Automation/Evidence/stellar-transit.json) · [实际地图验收](Automation/Evidence/StellarTransit-20261026/stellar-client-verification.json) · [美术缺口与改进意见](Docs/ArtRequests.md)。

**三地运输机会（MAIN-164，2026-10-25，开发工程已更新）**：在 Play 停靠后打开 V 经营界面，进入“委托”或“账本”，点“展开运输机会”。五条既有路线会显示生产缺料/仓满原因、货量、完好收入上限及当前限制。本站按钮选择待接委托，仍需确认接取；异地按钮只设置前往接单港的航线，到港后重新核货源，不自动接单、扣货或启航。结算后可直接选择下一路线，单次保存失败保留上一单结算；重复点击不会重复开单。

130项新玩法检查通过，包含9趟运输/36次独立重开、货位不足、真实采购后缺货、只读保护、保存失败与旧v7读取；实际Runtime命令入口4项、两港起降登船装卸和存档恢复回归通过。**本轮全为NullRHI/CPU验证，Slate按钮的实际点击与布局、GPU画面仍未验。** 桌面MAIN141、Unity备用、个人存档与Claude源文件保持。[本轮检查点](Automation/Evidence/transport-choices.json) · [原始报告](Automation/Evidence/TransportChoices-20261025/transport-choices-verification.json)。


**货签工程接口（MAIN-163，2026-10-25）**：Claude v2提案的真实货箱挂面已完成CPU复核，纯只读`WFCargoMounts::ForCase`接口已安装到开发工程，详见[制作尺寸与改进意见](Docs/ArtRequests.md)和[机器契约](SourceData/CargoLabels163/contract.json)。100原网格、80挂框、185装箱状态、2192帧装卸和12次合成档重开通过。**这次没有安装实体货签，Play仍是原货箱外观；GPU清晰度/遮挡/闪烁待正式资源交付后验收。** 桌面、个人存档和Unity备用保持。


**两港资源接入（MAIN-162，2026-10-25）**：青禾港、石脊矿场的18件模型已接入当前Unreal开发工程，材质、导向标记及5处服务台文字绑定完成。原碰撞、门梯、装卸、玩法和存档格式保持；只替换运行时灰盒外观，原地图未改。打开WayfarerPlay后点Play，从启明接取青禾补给或矿场补给，按原流程装货、一键航行到港即可查看；港口实体在Play创建，静态资源位于`Content/Wayfarer/Runtime/SurfacePorts162`。

已通过实际地图的NullRHI起降/登船/装卸、36次独立档重开，以及185装箱状态/2192帧对照。材质连接、真实渲染顶点与文字单面深度配置、全部93新资源的SM6离线缓存通过。**没有使用GPU，文字实际清晰度、闪烁、灯光和整体观感仍待验。** 桌面MAIN141、个人存档、Unity备用及Claude源文件保持。[本轮检查点](Automation/Evidence/surface-port-art.json) · [返修与后续验收](Docs/ArtRequests.md)。下方MAIN161/160条目保留历史阶段，资源是否已安装以本段为准。


**阶段2路线说明（MAIN-161，2026-10-25，Unreal开发工程已更新）**：选择青禾或石脊相关委托、或已启用该供需循环后，V界面的“展开地区详情”先列五条运输路线的始发/目的港、体积和当前接单限制。复用真实OrderOffer，远港不会显示成本站可接；当前单保留锁定条款，保护状态及装卸中不会误示可接。只读查看不预留货物、不写档、不推进生产。加工说明明确矿场补给预留8U备件、青禾补给预留4U。

Build212127、VerifyGameplay212439和VerifyClient212654通过：农业232项/9趟/27重开（新增45项路线与读取无副作用检查），三地经营24趟/72重开，原两港真实地图通行/装卸恢复保持。117源码与已安装开发DLL匹配。**文字逻辑/NullRHI物理通过；实际Slate展开布局和GPU观感本轮未验证**。桌面MAIN141、Unity备用、个人存档不动。

Claude两港`3ed6af8`清单已完整同步（32/33行SHA），CPU资源复验完成，保留一条远景道路亚精度共面改进建议；当时资源尚未导入；现已由MAIN162定向接入，GPU仍待验。详见[美术接入与返修记录](Docs/ArtRequests.md)及[阶段2检查点](Automation/Evidence/surface-routes.json)。

用户已授权在不降低质量时使用现有DeepSeek API辅助；`Tools/Invoke-DeepSeekReview.ps1`复用旧本地凭据配置，仅允许模型连通检查和本轮固定代码白名单审查，不写Godot、不发送存档/账号/美术/聊天，不输出密钥，无工具执行或自动重试。当前Flash用于低风险初审，Codex独立核实，核心架构/存档/最终验收不外包。不能把外部调用token数直接当成本聊天节省量。


**阶段2货签数据接口与两港返修（MAIN-160，2026-10-25，CPU通过、开发工程已更新）**：合同货箱现在按锁定条款和4U批次派生名称、已知货类与每箱实际1U/4U数量；混合补给、未指明内容的冷藏货物使用中性标记，原箱型、碰撞、装卸、经济和保存格式不变。`WFCargoLabels::Describe`是后续货签的代码入口；这次尚未安装实体货签，进入Play不会凭空出现新贴片。

134项货签检查/12次独立读档、185种原装箱状态、2192帧装卸对照以及两港通行通过；连续24趟/72次读档、资金和生产守恒回归通过。仅修正旧Unity验收文案适配及合成档报告说明，失败证据保留。[检查点](Automation/Evidence/cargo-labels.json)。当前开发源码与已安装DLL一致；不做GPU验收、不更新桌面或个人档。

Claude 4386472的005/005B返修初验时，8件替换FBX、52行SHA及原共面问题通过；但两港包随后重新导出，收尾核对为7/6项SHA不匹配、各5个FBX未列入清单，**当前包暂停接入，等待重新打包交付**。历史通过不延续到变动文件。具体反馈见[美术返修清单](Docs/ArtRequests.md)，两港资源尚未导入Unreal。仍使用现有WayfarerPlay → Play → V查看玩法；桌面MAIN141、Unity备用保持。


**当前查看／发布习惯（2026-10-25）**：优先在 Unreal 开发工程查看最新改动；桌面版本可放缓到里程碑或用户明确要求时再发布。编译或源码更新不代表画面验收通过，GPU占用期间保留待验标记。当前桌面仍为下方MAIN-141。

**阶段2农业—工业—矿业循环（MAIN-159，2026-10-25，CPU通过、开发工程已更新）**：青禾港消耗备件生产食品，食品既可回运启明，也可直送石脊；与现有启明加工备件、石脊产矿组成真实供需循环。青禾每个不同港到站周期消耗1U备件产出4U食品，容量备件16U/食品32U，缺料或整批空间不足则暂停。初始食品8U是既有收成，没有额外免费补库；启明食品每周期实际消耗2U，停止原基线自动补货。

仍从 **Play → V → 委托 → 地区详情** 查看库存和停产原因。在启明接“青禾地表补给”，原8U混合货物中的4U农业备件从启明实际库存预留；交付青禾后，后续到站周期才产食品。两份食品单都从青禾同一库存预留8U，交付才进入对应港口。货量、报酬、一键装卸/航行、起降和登船流程保持。缺备件可回运矿料至启明推进加工，或用现有贸易补进备件；先看库存再安排线路，未达一整单时不会凭空出货。

仅首次成功接新的青禾补给/收成回运/矿场食品单启用v8农业规则。v1–v7读取与旧已接单保持，保存升级前按既有机制留原字节归档，失败不提交；不存在读档或离线补算生产。所有测试使用独立合成档，个人档不读写，Unity与桌面保持。[农业循环检查点](Automation/Evidence/agriculture-loop.json)；GPU布局与真人节奏未验。

最终CPU验收：农业187项，9趟/27次磁盘重开；三地连续经营390项，24趟/72次重开，结余33220CR。旧档与已接合同、预留失败、满仓/断供、损坏恢复均通过；两港起降、登船及原交互/机构回归通过。112项源码与已安装DLL一致。GPU画面、人工节奏未验，不更新桌面。

Claude资源会随开发核对，返修改进按“位置、影响、要求、复验、接入状态”写入[美术任务与反馈](Docs/ArtRequests.md)。005/005B两港首批文件和原始FBX初检已记录；服务台侧向识别、箭头磨损连续性及文字挂点说明已给出建议。资源未导入，不动Claude的制作文件。

**阶段2启明工业循环（MAIN-158，2026-10-25，CPU通过、开发工程已更新）**：启明港每个不同港到站周期加工4U矿料，产出4U备件，达到64U补库目标或不足4U矿料时停工且不扣料。备件停止自动补库；石脊补给接单从启明真实库存预留8U，运到矿场后才入库，矿场再消耗备件生产矿料、由玩家运回启明。订单与自营贸易共用市场库存，原合同报酬和一键操作不变。已有超出64U的交易库存保留，加工暂停直到有空间。

查看仍在 **Play → V → 委托 → 地区详情**：加工线会显示矿料、可用备件、停工原因与产出。可以先从启明接石脊备件单，再运矿料回启明；缺食品则从青禾补给。矿料交付后在后续到站周期加工，原地等候和离线不推进生产。首次接取新矿业单才启用v7工业规则并备份旧格式；只读载入及旧在途合同保持原语义，个人存档不自动迁移。已有矿场v6的累计生产和历史合同不重新计算。

本轮无GPU/窗口，只用独立合成测试档；最终状态与证据见[工业循环检查点](Automation/Evidence/industry-loop.json)。桌面MAIN141和Unity备用保持，Claude当前首港/矿港美术分离制作；画面布局与真人节奏未验收。

验收结果：工业354项、连续24航次/20单/64次磁盘重开通过，结余28500 CR。启明加工80U矿料、产出80U备件并向矿场运出48U，矿场累计产矿132U；两地全部库存和资金与独立守恒核算一致。断供恢复、仓满停工、超量交易库存保留、旧v6进度及已接单、v7损坏恢复通过，两港实体通行/起降/机构和原经营回归保持。[完整连续运输证据](Automation/Evidence/IndustryLoop-20261025/industry-loop-verification.json)

**阶段2矿场生产（MAIN-157，2026-10-25，CPU通过、开发工程已更新）**：石脊矿场的备件、食品和矿料接入原经营账本。每次到达不同港口，足料且有整批库容时消耗2U备件/耗材和1U食品，产出6U矿料；缺料或仓满则停产。8U备件/食品运输在交付时补库，12U矿料接单即预留，送至启明后增加实际市场库存；启明矿料每周期消耗4U，不再自动补库，价格按原库存规则变化。浏览、同港停靠、读档及离线不会推进生产。

查看入口仍为 **Play → V → 委托 → 石脊矿场备件补给**；在「地区详情」查看库存、产量和停产原因。推荐先从启明送备件到石脊，再将矿料运回启明；食品不足时去青禾接食品直运。到站交付、装卸和起降仍是一键操作。港内仍无自由贸易或改装；合同货物不能作为自营货物再卖一次。

最终无GPU验证：矿场191项通过，独立档12航次/10单/32次磁盘重开，产出60U矿料、消耗20U备件和10U食品，期末余额14250 CR；库存、预留、失败事务和重复结算核对一致。两港实体碰撞通行、起降、机构及原保存/经营回归均通过。画面布局和真人经营节奏仍待查看。

兼容：首次成功接取新矿业单才启用生产并采用v6，沿用原逐字节升级备份；只读载入不迁移，旧v5已接订单照原条款完成，不补算历史产量。测试只使用独立合成档；个人档不读取，Unity备用和桌面MAIN141保持。新增生产逻辑与两港灰盒资源分离，Claude美术文件不改。[生产检查点](Automation/Evidence/mining-production.json) · [连续运输证据](Automation/Evidence/MiningProduction-20261025/mining-production-verification.json)。GPU画面与人工经营节奏未验收；不代表阶段2整体完成。

**阶段2第二港（MAIN-156，2026-10-25，CPU通过、开发工程已更新）**：石脊矿港 `mine_surface` 复用现有自动起降、门梯、货梯和搬运车。三份revision1合同为：启明→石脊备件8U，报酬1400／服务70／完好净收入1330 CR；石脊→启明矿料12U，1650／70／1580 CR；青禾→石脊食品8U，1250／70／1180 CR。该轮建立货运接口，生产库存现状以上方MAIN157为准；主动采矿、矿权未实现，港内不提供自由市场及改装。

查看入口：正常打开 `逐光：边境航线.uproject` → `WayfarerPlay` → Play，在启明港 **V → 委托 → 石脊矿场备件补给 → 接取 → 一键装货 → C**。若有当前合同先完成它，已结算则“下一单”；矿料外运在石脊接，食品直运在青禾接。到站沿原舷梯下船，登船侧服务台正面瞄准按E，或继续用V界面交付；人须回船上才能起飞。矿港目前使用运行时灰盒，不会覆盖Claude的美术。

兼容：仅成功选择矿港航线或矿业合同才采用v5，沿用逐字节`.upgrade-vN-摘要`备份；v1–v4普通读取不改写，青禾首次启用仍最低v4，已经v5的航程不能退回v4。较旧版本对较新档只读保护，不自动以旧备份覆盖进度。所有本轮验证只用独立合成档；桌面MAIN141、Unity备用及个人存档保持。

验收：第二港115项、26次磁盘重开、9条真实物理通行通过。同档完成6航次/4单，期末5070 CR、已付记录与市场周期准确；青禾原72项和原三站航行、保存、冷链/维修、机构及连续经营回归保持通过。[第二港检查点](Automation/Evidence/mining-port.json) · [完整场景报告](Automation/Evidence/MiningPort-20261025/mining-port-verification.json) · [美术缺口与接口](Docs/ArtRequests.md)。本轮无GPU、无窗口；画面、灰盒可读性与玩家体验未验收，桌面未发布。

**阶段2首港灰盒（MAIN-155，2026-10-25，开发工程已更新）**：新增独立地点“青禾地表港”，保留麦穗轨道站及原三站。接通启明→青禾的8U补给、青禾→启明的8U收成运输、自动进近/着陆/起飞、原门梯/货梯/搬运车、瞄准式地面服务。真实地图NullRHI通过72项新检查、10次磁盘重开、9条CharacterMovement通行路线及原航行/经济/保存/门梯/连续经营回归；整船平移和旋转扫掠拒绝穿地、侧向障碍，人在地面不能起飞。**这仍是灰盒技术版本，未验GPU画面或人工体验，不代表阶段2整体完成；第二港现状以上方MAIN156为准。** 桌面MAIN141保持。

查看：正常打开本工程 `逐光：边境航线.uproject`，进入 `WayfarerPlay` 的Play；在启明港按 **V → 委托 → 青禾地表补给 → 接取 → 一键装货 → 一键航行（C）**。若当前单已结算，先“下一单”；若在其他港，先自由航行回启明。到青禾后可以沿原舷梯走下；登船侧服务台在船体参考点UE局部(5.20m,12.00m,-0.70m)，看向正面按E打开服务，或沿用V界面一键卸货结算。回运单在青禾接取，仍需本人登船后起飞。该港没有自由市场或改装设施，不显示伪造的到站售价。

存档：仅首次成功选择地表航线/合同才写v4；写入前保留原v1/v2/v3逐字节升级备份，备份失败则拒绝操作，普通读档不升级。旧静态市场档只在主动使用新内容时添加起点跟踪，不添加新库存或清空货物。现桌面v3对v4会只读保护，不自动回退/覆盖；本轮只操作独立合成测试档，未读取个人存档。若未来要回退，先另外保留较新进度再人工选定历史备份，不自动恢复旧档覆盖正常进度。

[当前检查点](Automation/Evidence/surface-port.json) · [首港验证证据](Automation/Evidence/SurfacePort-20261025/surface-port-verification.json) · [地表美术接口](Docs/ArtRequests.md) · [上一轮起降逻辑基础](Automation/Evidence/surface-navigation.json)
**开发中（MAIN-153，未发布）**：经营页新增可展开的地区详情、经营明细、货舱清单与历史流水，默认优先显示金额、地区现状与原有操作。完整预计结算／已结算单保留，摘要不改变价格、订单或保存格式。已通过最终编译和70项NullRHI客户端检查，独立Shipping封包和静态检查通过（候选20261025-150527-4b13402b）；按用户安排延后GPU验收，新的展开／收起按钮和720p/1080p布局尚未实机验收。桌面仍保持MAIN-141，MAIN-152的已验收候选仍保留，不能用其旧截图替代本轮验收。[本轮检查点](Automation/Evidence/business-readability.json)

开发策划：[逐光总体策划](Docs/总体策划.md)（2026-10-25 设计草案1.2）。第6节已纳入船级提案的采纳边界与六项决策，包含小船长期用途、专业变体、模块和阶段7的开发次序；尺寸、容量与价格仍是候选，不启动资源制作。规划及开发候选不等于下方桌面版已发布。

这是 UE 5.8.4 工程。单机玩法已迁入 Unreal，当前桌面版为 **Unreal-Candidate-20261024-175314-a2b614aa**（MAIN-141：机库文字统一）。默认关卡 WayfarerPlay；Unity 保留备用，个人存档路径参数保持。

**当前接入验收（MAIN-152）**：17个图标已接入订单、货物、升级和状态说明，保留中文标签与缺图回退；003客户/地区草稿未装。货损提示已修为跨阈值即时刷新，并通过实际Slate合成档检查。候选`Unreal-Candidate-20261025-140105-9b21c2af`通过68项NullRHI及完整Shipping0–9的300项检查；已逐图检查720p/1080p的24张经营与缺图截图，布局、着色、滚动和文字回退正常。600秒渲染测试完成18趟加速货运、55次同世界读档，对象数未持续累积；不代表真人节奏或所有DPI已验收。此次没有原生窗口、OS输入或检测到的提权请求。**开发候选验收通过，桌面继续MAIN-141，未自动发布**；玩法规则、碰撞、Claude源交付、个人档和Unity备用保持，测试进程已退出。 [接入验收](Automation/Evidence/GameplayIconsIntegration-20261025/acceptance.json) · [检查点](Automation/Evidence/gameplay-icons-integration.json) · [1080p委托实机图](Automation/Evidence/ShippingAcceptance/20261025-141926-23a31d0b/business-9-4.png) · [缺图回退实机图](Automation/Evidence/ShippingAcceptance/20261025-141926-23a31d0b/business-9-11.png)

当前开发线（MAIN-144–152，2026-10-25）已实现地点/合同接口、订单条款锁定、12U整批冷链、麦穗客户与食品回运、航次风险和维修选择，以及阶段1E连续经营汇总。站点服务的“委托／贸易”页查看地区简讯；“航行”页查看本次风险、隔热缓冲和保冷余量。泵故障后，在系统诊断台诊断，再按屏幕所列数字键选择免费临时旁路、暂缓或原换泵流程。

结算后在“委托”页查看收入和可继续的目标；“账本”页及 J 日志显示最近结算的报酬、服务费、泵芯、货损，以及购货、卖货利润、维护和改装。现金净变动与已实现收益分开，当前在船采购成本尚未兑现；结算后的交易另列，地区简讯注明是当前状态。全部由原账本只读计算，不新增扣费、存档字段或强制操作。

临时旁路目标8°C、推进目标上限100m/s（按原加减速渐变），不收费用、不清除故障，也不恢复已损品质；完整换泵仍120CR，恢复原推进。原可靠性40/25/10%故障率、事故后下一趟平静、90秒应急保冷和一键航行保留。实体终端打开期间仍暂停航行；退出终端、离开驾驶位后自动航行继续。

阶段1E已通过独立合成档10趟连续经营、53次磁盘重开、4次故障和249项检查；1D的79项、旧域185步/185磁盘恢复、地区39项、24趟压力货运及客户端终端/交互回归保持。正常模拟没有额外悬停，但合成测试不包含玩家行走和思考耗时。**独立Shipping候选 `Unreal-Candidate-20261025-015734-33f39d8f` 已通过完整0–9：10进程、9次精确恢复、239项检查，以及600秒渲染中的18趟加速货运／55次同世界重载。720p／1080p经营分段页截图已检查；正常节奏平衡未人工试玩，桌面仍MAIN-141。** 个人档未读取，Unity备用、Claude美术和原场景保持。v1/v2读取不改写，新风险／应对使用v3，首次成功升级前保留逐字节副本；旧在途合同继续原固定条款，不重新抽签。升级前备份不得自动覆盖之后产生的进度。

上述阶段1E基线无原生窗口、OS输入、监听或检测到的提权请求。普通帧P99约16.75ms，普通帧没有超过50ms；批量合成动作／重载／显式GC的慢帧仍保留在总统计中（最大164.63ms），不宣称所有操作无卡顿。对象数量稳定、内存没有持续增长，仅覆盖该基线的本机固定10分钟测试。经营页可用但文字较密，后续信息精简和玩家30–60分钟节奏验收仍待进行。Claude的7件旧SVG／PNG和3项记录返修已由MAIN151复验关闭；MAIN149历史候选不含新图标，当前MAIN152接入进度见顶部，不能混用两轮验收结论。

[阶段1E验收](Automation/Evidence/BusinessLoop-20261025/acceptance.json) · [开发检查点](Automation/Evidence/business-loop.json) · [1080p经营账本](Automation/Evidence/ShippingAcceptance/20261025-020230-de451ee1/business-9-1.png) · [720p订单](Automation/Evidence/ShippingAcceptance/20261025-020230-de451ee1/business-5-3.png) · [总体策划](Docs/总体策划.md) · [美术返修清单](Docs/ArtRequests.md) · [共享开发日志](../Starship-Interior/docs/并行开发.md)

## 当前版本：机库文字（MAIN-141）

继续双击桌面 **逐光：边境航线**。三座机库共12处「航道 / TRANSIT」「站名 / 货运机库」「仓库 / CARGO」已复用安装的HarmonyOS Sans Medium与现有深底浅字配色，增加字重与留白；9处保留原位，3处站名移到梁旁的完整墙板（沿墙+900cm），防止中央结构梁遮住文字。原字网格保留，仅在运行时隐藏，新字单面、受深度遮挡、无碰撞/阴影/交互，跟随各站参考坐标。静态显示只构建一次。其它泊位/温室标记与舱内标牌不在本轮范围。纯commandlet没有Slate时仍显示原网格，因此新字以实际Shipping/PIE为准。

原资源、照明配置、门梯/碰撞/货运/经济/存档逻辑未改；Claude的并行交付未安装。NullRHI实际地图通过59项和66项交互，含三站字牌定位、旋转平移参考坐标及重复初始化。实际Shipping固定5–9通过 **130项、5次精确重进、5次Slate保存退出**；已审查三站字牌与机库近远视角及舱内回归截图。新增36帧近/远静止、横向移动与遮挡对照通过；仅是受控短序列，不代表所有视角/帧率/硬件。未变化的玩法复用MAIN-139完整0–9、600秒、18趟、55重载基线，本包未重复该长测。21160项原资源/配置/Unity文件SHA保持。此为独立合成档与截图验收，不是玩家人工Play或所有视角保证。

[验收证据](Automation/Evidence/ShippingAcceptance/20261024-175710-c2059fb7/review.json) · [连续帧与遮挡](Automation/Evidence/ShippingAcceptance/20261024-175710-c2059fb7/optical-review.json) · [保护范围](Automation/Evidence/hangar-text-scope.json) · [发布记录](Automation/Evidence/hangar-text-release.json) · [航道字牌](Automation/Evidence/ShippingAcceptance/20261024-175710-c2059fb7/signage-18.png) · [站名字牌](Automation/Evidence/ShippingAcceptance/20261024-175710-c2059fb7/signage-20.png) · [仓库字牌](Automation/Evidence/ShippingAcceptance/20261024-175710-c2059fb7/signage-21.png)

桌面及工程入口已更新，保留原UserDir、Unity备用入口、关闭RunAs；旧MAIN-140包及`Automation/Backups/main141-hangar-text-20261024-165455/Shortcuts`可只回退启动入口，不回滚进度。个人存档未读取、复制或迁移。后台验证没有原生窗口、OS输入、监听或观察到的同路径系统授权事件。

## 上一轮保留：机库照明（MAIN-140）

继续双击桌面 **逐光：边境航线**。三座港口的机库高位顶灯单独校准后，船体、登船舷梯、仓库门和地面通路更清楚，保留结构阴影。原驾驶舱/走廊/货舱参数、曝光、模型材质、碰撞、玩法和个人存档保持；Claude 的新交付未混入。

`Config/DefaultGame.ini` 的 `[WayfarerLighting]` 新增 `HangarCeilingIntensityScale=512.0`，仅作用于三站12盏已识别高位灯；低位站点灯仍为64，16盏舱内灯保持原配置。新参数合法范围0.25–2048，缺失或非法值使用旧站点增益，回退仅需删除该新增配置。正式使用还需重新封包，编辑器每次Play读取当前配置。

先做原64、候选1024、候选512的同机位比较，1024因地面/船壳偏白弃用；最终512已检查三站9个机库机位及舱内预览。NullRHI通过56项和66项交互；实际Shipping定向5–9通过 **86项、5次精确重进、5次Slate保存退出**，检查带HUD的机库/舱内画面。未变化的玩法复用MAIN-139完整0–9/600秒/18趟/55重载基线，未声称本包重跑该长测。21156项原Unreal资产/Unity文件SHA保持。实际验收为合成夹具和原始截图检查，不是玩家人工Play或所有视角保证。

[机库验收](Automation/Evidence/ShippingAcceptance/20261024-164614-1fd2a965/review.json) · [资源/代码保护](Automation/Evidence/hangar-lighting-scope.json) · [桌面发布](Automation/Evidence/hangar-lighting-release.json) · [实际机库全景](Automation/Evidence/ShippingAcceptance/20261024-164614-1fd2a965/signage-15.png) · [登船舷梯](Automation/Evidence/ShippingAcceptance/20261024-164614-1fd2a965/signage-16.png) · [仓库门](Automation/Evidence/ShippingAcceptance/20261024-164614-1fd2a965/signage-17.png)

当前桌面及工程快捷方式已更新，原UserDir和Unity备用入口保持，无RunAs。旧MAIN-139包及`Automation/Backups/main140-hangar-20261024-161549/Shortcuts`可用于只回退入口，不回滚进度。个人存档未读写、复制或迁移。后台验证未创建原生窗口、未操作OS输入、未观察到提权/端口/同路径授权事件。

## 上一轮保留：部件使用判定（MAIN-139）

继续双击桌面 **逐光：边境航线** 启动。使用提示和 E 操作现在共用同一目标：在原来的触达距离内、视角中心约15°范围内、面朝设备可用面且没有遮挡。多个设备靠近时优先选你正看着的可用设备，不再固定选距离最近的一台。关闭已打开的终端、离开驾驶位和外景回舱保持原有操作。

本轮只修改交互选择及相关固定验收，原资源、灯光、碰撞、门梯、经济和存档格式保持。Claude 的 staging 在并行更新，本轮没有安装或覆盖其新交付。个人存档未读取、复制或迁移，原启动参数和 Unity 备用入口保持；上一 MAIN-138 包与两个入口备份保留，可只恢复入口而不回滚进度。

NullRHI 实际地图通过55项流程和66项朝向/遮挡检查，玩法回归101项通过；新 Shipping 包完整0–9通过 **176项流程 + 66项定向交互**，10个独立进程、9次精确恢复、10次真实Slate保存退出，连续渲染600.0秒、18趟加速货运、55次同世界重载。原生窗口、OS输入、网络端点和UAC均未发生；使用合成测试档，不是玩家人工Play确认或所有视角/硬件保证。已检查正对设备时的 E 提示和未对准设备时的无提示截图。

[交互验收](Automation/Evidence/ShippingAcceptance/20261024-155608-8ed21cd1/review.json) · [资源与代码保护](Automation/Evidence/interaction-protection.json) · [桌面发布](Automation/Evidence/interaction-release.json) · [正对维修终端](Automation/Evidence/ShippingAcceptance/20261024-155608-8ed21cd1/phase-2.png) · [未对准终端时](Automation/Evidence/ShippingAcceptance/20261024-155608-8ed21cd1/phase-7.png)

## 上一轮保留：舱内标牌与 HUD（MAIN-138）

双击桌面 **逐光：边境航线**，或本目录 **启动逐光 Unreal 候选版.lnk**。运行采用已验收的 Shipping 内层程序，普通权限、无 RunAs 标记；本次没有替玩家启动游戏。原存档参数保留，个人档未读取、复制或迁移，Unity 备用链接逐字节一致，上一版 MAIN-135 包和链接备份保留。

- 接入 Claude 锁定交付的21件舱内标牌、10种材质实例、44张HUD纹理和HarmonyOS Sans原版三字重。包含四块Filter/Power帽盖的13:13深牌浅字返修；另八件第三波交付待单独验收，不在本版内。新增资源位于 `Content/Wayfarer/Runtime/FreightArt132`；原始FBX/PNG/配方/字体在 `SourceData/FreightArt132`。运行显示层定向隐藏旧字，原地图和原模型未覆盖。
- HUD 使用简讯卡、五图标服务页、短通知和四键提示；底部按键条有深色衬底，在浅色设备前也保持可读。按 **Tab** 展开/收起详情；**J** 查看本次会话最近100条通知及既有日志。原一键航行、装卸、财务报价确认、维修与存档格式保持。字体许可保留在游戏包 `Licenses/HarmonyOS_Sans/LICENSE_Fonts`，暂停菜单有声明。
- 首轮实机发现底部提示竖排、重复DPI缩放和材质槽未保存绑定；均已定向修复。随后实拍发现Filter/Power帽盖在设备阴影下难读，接入Claude已交付的四件返修。最终21件/36槽/10材质经独立进程重载复核。本轮完整候选0–9通过，包含600秒、18趟加速货运、55次重载。随后只补上底部快捷键深色底并修正三个低位验收机位的站姿眼高，全部5757资源、玩法源码和运行配置一致；最终包定向5–9复验通过。组合证据共 **15个实际进程 / 258项 / 14次精确恢复 / 15次真实保存退出**，分别标明完整回归与定向复验所属包。720p、900p、1080p实际Slate和15个固定标牌视角已检查。
- 原标牌背景、世界文字遮挡、通行与门梯保持；上述两轮通过运行没有原生游戏窗口、OS输入、网络监听或新增UAC/同路径防火墙授权事件。此前14:45一次来源不明consent检测已按保护中断，失败记录保留，未确认出现可见提示。24273个受保护原文件检查无变更。这里的实际运行由固定合成夹具驱动，不是玩家人工确认，也不代表所有角度/硬件/时长均已验收。

[本轮运行验收](Automation/Evidence/ShippingAcceptance/20261024-152632-0c5d1d74/review.json) · [资源/代码保护](Automation/Evidence/stage0-protection.json) · [桌面发布](Automation/Evidence/stage0-release.json) · [四牌返修](Automation/Evidence/freight-caps-installation.json) · [实际材质槽复核](Automation/Evidence/freight-bindings-20261024-140435.json)

实际客户端截图：[简讯与装货界面](Automation/Evidence/ShippingAcceptance/20261024-145135-a4a21260/phase-0.png)、[维修区](Automation/Evidence/ShippingAcceptance/20261024-152632-0c5d1d74/signage-0.png)、[驾驶舱](Automation/Evidence/ShippingAcceptance/20261024-152632-0c5d1d74/phase-6.png)、[走廊与详情](Automation/Evidence/ShippingAcceptance/20261024-152632-0c5d1d74/signage-11.png)、[货舱](Automation/Evidence/ShippingAcceptance/20261024-152632-0c5d1d74/phase-8.png)、[全屏导览](Automation/Evidence/ShippingAcceptance/20261024-152632-0c5d1d74/phase-9.png)。这些是原始Shipping截图，无后期提亮；Blender设计稿不作为实机结果。

范围仅为阶段0本轮标牌/HUD接入。策划的后续地点、战斗、船员等系统尚未开工；第三波八件标牌和玩家反馈仍通过原共享日志跟进。

## 后续帧率复查（MAIN-136，历史诊断）

以下为 MAIN-136 当时的诊断结果；当前入口以上方 MAIN-139 为准。该轮只增加固定测试的GPU低负载门槛和线程/GPU计时，没有改动玩法、美术或画质。

GPU连续20秒≤15%后执行独立合成档复测：实际渲染600秒、18趟加速运输、55次同世界重载及9次实际进程恢复。外部GPU占用P95 **13.13%**；三个时段的普通帧P99为 **16.759 / 16.760 / 16.797 ms**，31773个普通帧中超过50ms的数量为 **2**。上轮并发高GPU负载时P99为75–86ms；本轮未重现那种普通帧波动，支持外部GPU争用是主要影响因素。

范围为本机1600×900、60帧上限、固定视角/合成流程；多动作、8步加速模拟、三次重载及显式GC被单列，全部帧间隔计入统计，并保留前64个慢帧样本。末段仍有2个普通帧超过50ms（最长55.59ms）；游戏线程等待时间同样出现2次超过50ms，而该时段游戏线程计算最大4.56ms、GPU工作最大11.21ms。外部GPU曾短暂回升；由于计时异步、慢帧样本有上限，尚不能逐帧确定这两次尖峰的原因。不能据此保证所有正常交互、分辨率和硬件都无卡顿。未关闭或调低其它程序，未访问个人档，Unity及Claude资源保持。

[复查记录](Automation/Evidence/frame-pacing.json) · [实际运行证据](Automation/Evidence/ShippingAcceptance/20261024-005425-e6f24adf/review.json)

## MAIN-135 持续运行性能（历史，功能保留）

双击桌面 **逐光：边境航线** 即可使用。原个人存档路径参数保持，未读取或迁移个人档；Unity备用版和上一版游戏包保留。

- 修复随货运账本增长而变慢的导航刷新/运行就绪查询：不再逐次重放完整账本，构造、读档、交易提交和保存仍完整核验。存档格式、余额、货物、碰撞和玩法不变。
- 同机固定热点测量：120趟有效账本的RefreshFlight均值 **5.616ms → 0.002791ms**。只代表该CPU热点，不等于整机FPS改善；错误余额仍被拒绝。
- 真实Shipping渲染循环持续 **600.1秒**，穿插18趟加速货运和55次同世界测试会话重载；另10个客户端进程/9次精确恢复/148项通过。
- 回到同一空载状态，Actor **4421**、货运组件 **280** 保持。后4次回收后私有内存 **5619.07–5686.05 MiB**，对象槽 **64894–64894**；完整回收前后数据和逐窗口帧耗时见报告。
- 此结论限定本机1600×900、60帧上限和十分钟夹具。加速运输、三连重载和显式完整回收的停顿单列，不能称为数小时真实游玩或所有视角零卡顿。
- 实际帧间隔仍有尖峰；同时观察到另一程序占用GPU，因此本轮未验收独占GPU下的流畅度，也未干扰那个程序。完整数据和资源争用采样均保留，不能将热点CPU优化等同于全帧卡顿已消除。
- 本轮无原生窗口、OS输入或提权；Claude美术、5681UE资源、4配置及8951Unity文件保持。

[性能与保护回执](Automation/Evidence/longrun-performance.json) · [实际持续运行验收](Automation/Evidence/ShippingAcceptance/20261024-001543-4c950e6c/review.json) · [发布回执](Automation/Evidence/longrun-performance-release.json)

## MAIN-134 连续货运与异常恢复（历史，功能保留）

直接双击桌面 **逐光：边境航线**。原存档路径参数保持，个人档未读取、迁移或重置；Unity备用入口、上一版游戏包和本轮定向源码/链接备份保留。

- 备份轮转被占用时，已经提交的进度仍成功保存；主档随后损坏/缺失，可从保留的独立备份中选择最近的有效状态。未提交的pending文件不会变成进度；较新版本档仍只读保护。加载恢复不覆盖原损坏文件。
- 空载启航保存失败会留在泊位并明确提示；重复失败不再被普通提示遮住。保存退出失败会留在游戏里，解除文件占用后可以重试。
- 独立合成档：24趟连续货运、32次装卸/途中/维修/结算重载、8次维修通过；185状态往返、原19项及新增24项存储故障检查通过。原101项流程与48项客户端检查保持通过。
- 实际Shipping：10次进程启动、9次精确恢复、10次真实保存退出按钮，另连续完成3趟实际世界运输；锁住测试档时拒绝启航和退出，解除后重试。146项通过，没有观察到原生窗口、网络监听、UAC或同路径防火墙授权事件。
- 以上为加速模拟、真实文件锁与进程重启；不是实际断电或长时间人工游玩。没有改模型、材质、灯光、碰撞、游戏规则或v1存档格式，Claude资源仍独立交付。

[可靠性回执](Automation/Evidence/freight-reliability.json) · [实际客户端验收](Automation/Evidence/ShippingAcceptance/20261023-234025-b427654e/review.json) · [发布回执](Automation/Evidence/freight-reliability-release.json) · [Claude美术清单](Docs/ArtRequests.md)

## MAIN-133 显示刷新优化（历史，功能保留）

直接双击桌面 **逐光：边境航线**，或打开工程的 WayfarerPlay 后 Play。存档目录参数原样保留，个人档未读取、迁移或重置；Unity 备用入口和上一版游戏包保留。

- 舱内节点/分组预绑定，材质和灯色仅在变化时写入；机构逐帧动画、碰撞、告警响应与玩法保持。
- 24块世界文字屏复用文字控件，内容改变时更新并重绘，不再每次数值变化重建整个控件树。
- 通知变化不再重建菜单；真正的航行/权限/存档失败状态仍刷新按钮。实际60次通知更新的菜单重建为0，滚动控件和位置保持。
- 同机固定NullRHI CPU微基准：舱内Apply从0.357–0.378ms降至0.101–0.125ms（约67–72%）。只测这段显示更新，不代表整机FPS/GPU提升。
- Client48项、Cabin185状态/14800姿态/2960文字/16灯通过；实际Shipping10进程/120项/9次精确恢复/10次保存退出通过。无原生窗口、OS输入或新增监听/提权事件。5681UE资产、4配置、8951Unity文件一致；人工完整游玩另计。

[优化与测量回执](Automation/Evidence/presentation-performance.json) · [实际客户端验收](Automation/Evidence/ShippingAcceptance/20261023-230627-8a25fc28/review.json) · [发布回执](Automation/Evidence/presentation-performance-release.json) · [Claude美术清单](Docs/ArtRequests.md)

## MAIN-132 货运修复记录（历史，功能保留）

直接双击桌面 **逐光：边境航线**；已更新到上述Shipping版本，Unity备用快捷方式保持。编辑器打开WayfarerPlay再Play也包含本轮代码。正常入口的存档参数原样保留，本轮只使用独立合成数据，未读取个人档。

- 目标提示改为实际菜单页/按钮，不再把V视角切换说成装货或结算；启航按钮说明不可用原因。
- 装货开始/搬运中/完成分开提示；卸货显示结算已保存与搬运仍进行，避免提前宣称全部完成；挡住搬运通道会明确提醒。终端提示说明航行暂缓，保持一键操作和原规则。
- 真实Shipping10进程/118项/9次精确恢复及10次菜单保存退出通过，覆盖装卸中断、途中故障、维修和结算；另有Client48项、Gameplay101项/4场景。1392次观察无游戏原生窗口、提权请求或网络端点，同路径安全事件为0。实际GPU图已核，未声称人工全流程试玩。
- Unity8951文件、UE5681资产/4配置保持；旧包及链接备份可恢复。美术问题交Claude独立staging资源验收，未改灯光/模型/碰撞或制作美术。

[本轮验收](Automation/Evidence/ShippingAcceptance/20261023-223543-1c59beb8/review.json) · [装货界面](Automation/Evidence/ShippingAcceptance/20261023-223543-1c59beb8/phase-0.png) · [卸货结算界面](Automation/Evidence/ShippingAcceptance/20261023-223543-1c59beb8/phase-3.png) · [开发回执](Automation/Evidence/freight-polish.json) · [Claude美术清单](Docs/ArtRequests.md)

## MAIN-131 首次切换入口记录（历史，已由上述新版替代）

桌面 **逐光：边境航线** 现在直接启动已验收的 Unreal Shipping 212251 内层 EXE；**逐光：边境航线（Unity 备用）** 保留原 Unity 目标、参数和工作目录，Godot 备用入口保持。快捷方式不要求管理员权限，本轮没有启动客户端或修改 Windows 安全设置。30 个候选文件 SHA 全部匹配既有实际运行验收，无需重新封包。

从 Epic 卡片或 `逐光：边境航线.uproject` 打开工程，默认进入 **WayfarerPlay**；按工具栏 Play 开始游戏。Epic 库显示项目名「逐光：边境航线」。`Content/Wayfarer/Maps/KestrelLab.umap` 已核实无资产引用后删除，只移除旧测试关卡，不删除共享飞船/内饰/材质。后台队列与固定 DDC 入口同步切至 Play；Play 模式、脏资源、版本校验仍阻止冲突写入。

Unreal 继续使用既有 `PlayerData/Standalone`；Unity/Godot/编辑器 Play 原存档不读取、不覆盖、不导入。本次验证实际载入 Play 和完整运行组件、1864 个桥接部件；8 项状态门禁、22 项独立模型更新夹具及真实 status/inventory 队列通过。默认打开模式设为 ProjectDefault；引擎会剔除与项目默认相同的本地 INI 项，这是正常继承行为。本轮无 GPU/鼠标键盘验收，沿用相同游戏包已通过的运行证据。

[入口与安装验证](Automation/Evidence/play-release-installation.json) · [默认 Play 复核](Automation/Evidence/play-entry-final.json)

恢复资料在 `Automation/Backups/main131-play-release-20261023-215637`：原桌面链接、旧 Lab 地图、改前配置/脚本逐文件保留并记录 SHA。需要旧 Unity 时直接用桌面备用入口；恢复旧 Lab 配置前应核对后续改动，不能整份覆盖正常进度。以下旧“桌面尚未切换／保留 Lab”记录属于历史阶段。

## MAIN-131 迁移验收结果（历史，2026-10-23）

本轮完成最后一项已知渲染兼容修复：三站54件大面积不透明机库网格启用Nanite，5个原材质实例增加兼容标记。原资源回退能复现阴影标记队列溢出，优化后三站15个固定机位未再出现。未关闭阴影或屏蔽警告；672个三角形、顶点、材质参数、独立碰撞、内饰、门梯、两张地图和亮度配置保持。资源备份与SHA门禁见 [安装回执](Automation/Evidence/runtime-world-shadow-installation.json)。

- 新包实际 **10次启动、89项检查、9次精确读档恢复** 全部通过。涵盖装货中退出、途中离座/冷链故障、实体终端维修、卸货结算退出、防重复支付、贸易供需/升级与三站航行。一键操作保持。
- E入座/离座及碰撞恢复、F手电、纵向视角、M导览、F8问题报告和F12对比图通过；报告与PNG仅保存在本地合成夹具内，不上传、不含存档或账号。已查看实际0/5/6/7/8/9阶段GPU画面，正常消息显示，空通知不留黑块。
- 本轮1,243次普通令牌/窗口/IPv4+IPv6 TCP/UDP/consent观察无异常；逐阶段同路径防火墙授权事件和UAC事件均0。直接使用内层Shipping EXE，未修改Windows安全设置。实测仅对应本机本版，不承诺所有环境永不提示。
- 封包5,554项项目资源、3,454项必需资源、30文件SHA及SM6通过，无Cook错误。Build211517已安装；客户端40项和通行38项回归通过。Unity8,951文件/原UE2,227资产保护检查通过，个人存档未访问。

[完整验收](Automation/Evidence/ShippingAcceptance/20261023-212715-98d0a053/review.json) · [实际进程记录](Automation/Evidence/ShippingAcceptance/20261023-212715-98d0a053/status.json) · [三站阴影对照](Automation/Evidence/ShadowTrial/20261023-211703/status.json)

## 启动和查看

双击本目录的 **启动逐光 Unreal 候选版.lnk**，已指向上述新包，管理员标记关闭。进度固定使用 `PlayerData/Standalone/Saved/WayfarerRuntime/campaign-unreal.json`，更新候选不会改变存档位置；不自动导入Unity、Godot或编辑器Play存档。旧候选全部保留。

在 Unreal 编辑器：打开 WayfarerLab 后默认显示 `WayfarerPlay` → Play → 进入游戏。桌面主入口为 Unreal，Unity 由单独备用入口启动。

首次迁移版历史1600×900截图（当前标牌/HUD以上方 MAIN-138 为准）：[整船](Automation/Evidence/ShippingAcceptance/20261023-212715-98d0a053/phase-0.png)、[驾驶舱](Automation/Evidence/ShippingAcceptance/20261023-212715-98d0a053/phase-6.png)、[走廊](Automation/Evidence/ShippingAcceptance/20261023-212715-98d0a053/phase-7.png)、[货舱](Automation/Evidence/ShippingAcceptance/20261023-212715-98d0a053/phase-8.png)、[全屏导览](Automation/Evidence/ShippingAcceptance/20261023-212715-98d0a053/phase-9.png)。[三站15机位预览总览](Automation/Evidence/ShadowTrial/20261023-211703/three-station-previews.png)仅缩放排版，无调色或生成式绘图；SceneCapture预览无HUD，与完整Play视图历史有所不同。

固定机位和生产输入绑定验收不等于所有角度的闪烁检查或真人完整操作体验。首次迁移时个别浅色标牌低对比已交美术处理；MAIN-138 的21件交付接入情况见上方当前版本。后台验收已结束，无持续客户端任务。旧Development自动启动门禁保持，新包一次性验收授权已消耗。

固定预览可通过 `Tools/Render-LightingPreview.ps1 -Profile Current -Station haven` 生成，Station仅允许haven/relay/meadow；独立QA已同步本轮已安装资源。以后源码/资源改变时先按下方说明更新QA，不直接在主工程启动另一个编辑器。开发日志仍统一写入 `../Starship-Interior/docs/并行开发.md`。

以下为历史阶段记录，旧包路径和旧“未验证”描述不覆盖上述当前结论。

**2026-10-23 19:24：区域灯光微调已安装，并提供后台真实预览。** 当前运行模块为 BuildRuntime-191224，配置与最终预览逐字节相同。新增16盏已知舱内灯的有限单灯增益覆盖；驾驶舱/货舱后段与局部作业亮斑适度降低，间接光1.30、镜面贡献0.50、局部阴影/高光对比0.90/0.98。位置、颜色、range、阴影开关、告警绑定、固定全局曝光、模型材质、碰撞和玩法未改。Client191945通过39项，Cabin192035通过185状态/14800姿态/2960文字/16灯；8951 Unity文件和2227原UE资产保护通过。

- [三舱前后对比](Automation/Evidence/LightingPreview/20261023-191745-824-Candidate/comparison.png)：左为本轮修改前，右为安装后。原图1600×900，拼图只缩放排版，没有图片调色。
- [两处舱门过渡对比](Automation/Evidence/LightingPreview/20261023-191745-824-Candidate/transitions.png)。全部5机位在同目录，详见preview.json。
- 使用独立WayfarerStartupQA、DX12/Lumen纹理采集，无原生窗口、无OS输入、无个人存档。截图不含HUD，部分动态仪表未显示，视图历史与完整Play存在差异；不能据此声称交互/性能全面通过。预热仍出现VSM非Nanite标记队列溢出警告，未抑制或宣称修复。
- 已更新本工程WayfarerPlay运行时；KestrelLab静态查看图、旧独立包和桌面Unity入口保持。可直接看图反馈，不必启动游戏。

后续生成预览：先使用成功BuildRuntime回执调用`Tools/prepare_lighting_preview.py --build-status <回执相对路径>`更新独立QA快照（内部有占用/锁保护），再用PowerShell7运行`Tools/Render-LightingPreview.ps1 -Profile Current`。原工程可继续打开；独立QA必须关闭。候选配置固定放在`Automation/LightingPreview/Candidate.ini`后用`-Profile Candidate`，不先覆盖作者配置。工具输出每轮独立图片、配置与日志；`Tools/compose_lighting_comparison.py --before <目录名> --after <目录名>`校验同机位后排成对比图。首次快照同步不使用`--reuse-assets`，该选项仅适用于已确认资产未变化的同轮参数比较。

本轮恢复参考`Automation/Backups/main131-region-preview-20261023-185927`及runtime-candidate.json里的DLL备份；须先核对后续编辑，只恢复明确的灯光配置/模块，不能整目录回滚正常进度。证据继续写入原worklight/verification.json与共享日志。


**2026-10-23 18:30：已按“整体发白、发灰”反馈微调工作舱照明。** 仅改运行配置：取消上一版局部明暗压缩（阴影/高光对比1/1），顶灯14→12、作业8→7、驾驶舱10→8、间接光1.5→1.15、辉光0.15→0.05。保留光锥与光源尺寸、镜面贡献、灯色/位置/范围/阴影、装饰灯/站点灯、全局固定曝光和原模型材质。模块无需重编译或替换；停止/重新Play读取。Client182914通过38项，Cabin182939通过185状态/14800姿态/2960文字/16告警灯；本轮无GPU画面验收，用户自行查看。

查看候选：打开本工程 **WayfarerPlay → Play → 进入游戏 → 进入船内**。旧独立exe和桌面入口不含本轮改动。参数在 `Config/DefaultGame.ini` 的 `[WayfarerLighting]`，停止/重新Play读取；将 `WorklightEnabled=False` 可回到上一增益方案，不影响存档。本轮配置及原验收记录备份位于 `Automation/Backups/main131-worklight-tune-20261023-182906`，不要直接整目录回滚。用户已选择只做后台修改、自己查看；本轮不恢复图形操控或自动开窗口。证据见 `Automation/Evidence/gpu-acceptance-20261023/worklight/verification.json`。

**2026-10-23 17:16：启动、输入及显示修复已安装，独立 Play 采样验收通过。** 原工程采用 BuildRuntime-170927。实际窗口启动无原本的中文自检/心跳错误；鼠标上移会抬高视角；中文改用同源静态400字重，导航五标签保持单行；货舱门楣两行文字适配降顶后的可见区域。座椅遮挡中央仪表、正面显示和按E入座已实际检查；玻璃可透看机库门。证据及截图见 [GPU验收记录](Automation/Evidence/gpu-acceptance-20261023/summary.json)。测试窗口均已正常关闭。

运行灯光增益调整为**舱内8、空间站64**，保留物理衰减、固定曝光、色彩、范围、阴影和告警；各区域采样可读，观感仍可在用户Play后细调。编辑器每次停止/重新Play会重读`Config/DefaultGame.ini`。静态比较地图/编辑视口保留原导入灯光，其亮度不能当成Play结果。

三片机库可见地板已启用Nanite，原独立碰撞、材质、包络及两张地图哈希不变；最终采样未观察到VSM标记队列溢出，尚不代表所有航线与角度均已排除。个别浅色面板浮雕标字仍低对比，保留美术交接；未用关闭深度/阴影绕过问题。原工程客户端35项、舱内185状态/14800姿态、门梯通行38项自动回归通过，Unity8951文件和2227原始UE资源保护检查通过。17:20独立包首次启动暴露JSON临时对象生命周期崩溃和地板材质缺Nanite标记，正在返修，171655候选不能作为可玩版本；原失败日志保留。旧13:34包也不含这些修复，桌面Unity不变。

**2026-10-23 14:49 玩家返修**：编辑器运行模块已修复鼠标上下反向，并把舱内／机库局部灯从首次导入的错误 unitless ×1000、非平方反比，恢复为米制强度对应的 candela／平方反比。只影响 Game/PIE 世界，原比较图和美术资产未保存或覆盖。33项客户端／完整运输流程、185组舱内状态和38项门梯通行检查通过；真实亮度和鼠标体验仍待重新打开 `WayfarerPlay` → Play 验收。下述13:34独立候选包**尚不包含本轮修复**，桌面Unity入口保持原样。

2026-10-23 记录完整性说明：早期UAT构建因主控误配日志目录，清理了Automation/Evidence内01:26前的原始记录。旧备份、资源快照和共享开发日志仍在；以下历史证据链接部分已失效，不能当作原始文件仍存在。当前重建的索引带reconstructed标记，具体影响和新核验见Evidence/evidence-recovery.json及共享日志MAIN-131。构建已改为唯一临时宿主，导入增加实际资源门禁。不能依据记录缺失重新生成整船或覆盖编辑。

2026-10-23 13:42：原生玩法候选已编译、安装、启用，并生成独立 Windows 候选包。移动/门梯、三站航行、舱内交互、订单装卸、贸易供需/升级、冷链维修、账本和独立保存已接入；真实 Game 世界完整流程、原版数据对照和封包资源检查通过。仍未进行 GPU/玩家操作验收，不能称正式发布完成。运行部分采用 Unreal 原生 C++ 模块，资产仍使用现有已安装副本；编辑器 Python 只承担受限后台接口。证据统一进入原 Automation/Evidence/checkpoint.json 和共享开发日志。阶段划分：

1. 原生构建、运行地图、角色移动、内外视角、舱门/舷梯/货梯及碰撞。
2. 舱内交互、驾驶界面、一键航行、途中离座及到站停靠。
3. 接单/装卸/交付、买卖/供需/升级、冷链故障及维修、温室补给。
4. 独立保存读档、退出恢复、防重复结算、完整流程回归及候选打包。

Unity、Godot与真实存档只读。Unreal开发测试只用隔离合成数据，不自动扫描或导入玩家进度。原 KestrelLab 和后台编辑接口保留；编辑器默认仍打开查看图，独立游戏默认进入 WayfarerPlay。最终桌面替换需另行验收，当前桌面 Unity 不变。

### 本轮玩法验收入口

1. 在 WayfarerLab 编辑器的内容浏览器打开 **Content → Wayfarer → Maps → WayfarerPlay**，点击 **Play**，再点 **进入游戏**。KestrelLab 是静态查看图，不能用它验收完整玩法。
2. 先在“委托”选择边境补给，接取并一键装货；装卸完成后点“一键航行”或 C。E 进入船内/交互，V 切换整船视角，J 查看货单和账本，M 看舱内导览。
3. 若冷链航次出现故障，可离开驾驶位，按提示到诊断台、备件柜和泵组，E 打开实体终端后用数字键操作。到站一键卸货结算；暂停菜单保存退出，重新 Play 检查 Unreal 进度。
4. F8 在本机记录问题说明、位置/视角及候选部件；F12 请求对比图。真实截图生成、透明玻璃、文字遮挡/清晰度、鼠标和按键体验仍需玩家检查。

独立候选入口：`Builds/Unreal-Candidate-20261023-133418-c3551585/WayfarerCandidate.exe`。已逐文件校验复制，程序和启动器清单均为 asInvoker；尚未启动此图形程序。候选包含 5,553 份项目资源，3,453 项必需资源无缺失，包含 SM6 库和原中文字体。原始打包出现一次 Zen 连接失败，随后自动恢复并 exit0；备用直接磁盘 Cook 配置已准备但没有重复构建，不能称备用方案通过。

编辑器进度使用本工程 `Saved/WayfarerRuntime/campaign-unreal.json`，独立包使用其自身 Unreal Saved 目录。两者不自动读取或覆盖 Unity/Godot 存档；测试只写 Automation/Verification/save_*。启用前配置备份见 `Automation/Backups/main131-enable-20261023-134104-224`，运行图安装前备份见 `Automation/Backups/main131-client-20261023-132603`。需要恢复时先核对后续改动，不能直接整份回滚覆盖玩家新进度。

## 打开查看

1. 打开本目录 `逐光：边境航线.uproject`。不用新建空白项目。
2. 默认关卡为 `Content/Wayfarer/Maps/KestrelLab`。首次打开需等待本地着色器编译。
3. 在右侧 Outliner 展开 `Views`，选 `View_Exterior` 或 `View_Cockpit / View_Living / View_Cargo / View_Maintenance`，右键选择 **Pilot（驾驶该相机）** 查看固定视角；退出 Pilot 后可自由移动编辑视口。
4. 视口内按住右键并用 WASD 移动，滚轮调整移动速度。选中部件按 F 聚焦。

KestrelLab 不需要 Play 就能查看、选择和编辑，各相机起始位置可在 Details 中自行调整。完整玩法请按上方入口打开 WayfarerPlay；该图已迁入 E/V 等交互。

在 **Epic → 虚幻引擎 → 库 → 我的工程 → 逐光：边境航线** 打开工程，封面使用工程同目录的同名 PNG。同目录的 **打开 Unreal 对照工程.lnk** 也已由用户实际打开确认，可保留为备用入口；它直接调用本机UE5.8编辑器并传入原工程路径，无管理员标记。

MAIN-128 已按 Epic 当前正式安装记录将 EngineAssociation 统一为 `5.8`（实际引擎5.8.4 / CL58902052）。此前临时本机GUID已失效，不能恢复旧GUID关联。若修复前已打开“转换项目”弹窗，先取消，再浏览并选择原文件以重新读取；本次没有转换任何资源，入口修复也不需要新建副本。

MAIN-129 已在本机 Epic 的 `Saved/Config/WindowsEditor/GameUserSettings.ini` 的 Launcher 节登记工程父目录 `C:/Users/A/Documents/ChatGPT/游戏`；卡片已出现，工程位置不变。若需撤销，完全退出 Epic 后仅移除本次新增的对应 CreatedProjectPaths 行；原状态与哈希见 `Automation/Backups/main129-launcher-discovery/project-paths-before.json`，不要恢复整份旧配置覆盖后来的设置。

2026-10-23：**用户已确认完全退出并重开 Epic 后，“项目文件未关联”提示消失。MAIN-130 完成。** 启动采集发现 Epic 读取到的用户关联视图与工具直接读取的视图不同；Windows `StdRegProv` 服务独立确认实际 `.uproject` 下仍有 Monaco 预览器子树及旧 OpenWithList。已在真实系统视图中备份并定向修复：将原预览注册保留在 `SystemFileAssociations\.uproject`，删除冲突子树和旧打开历史，机器关联/打开命令不变。证据 `Automation/Evidence/association-system-view-repair.json`；实际预览画面未另行验证，原 CLSID 注册保留。诊断已结束，无后台监听。Unity、Unreal资源及存档未修改。

本次实际生效的用户配置备份是 `Automation/Backups/main130-association-warning/system-view-before.json`。必要时可用 `Tools/Repair-EpicAssociationSystemView.ps1 -Restore` 定向恢复；恢复会拒绝覆盖后来变化，也会恢复已知冲突，因此不要作为日常步骤执行。该脚本通过本机 Windows 注册表服务操作同一用户的四个已审阅键，机器关联只读。早前直接注册表读取的“用户键已不存在”不能再作为 Epic 的实际视图依据。

系统关联备份/定向回退见 `Automation/Backups/main130-machine-association/registry-values-before.json` 与 `Tools/Repair-EpicMachineAssociation.ps1 -Rollback`（需另获一次管理员授权，不自动执行）；用户扩展修复备份/恢复见 `Automation/Backups/main130-association-warning/registry-before.json` 与 `Tools/Repair-EpicAssociationWarning.ps1 -Restore`。打开方式历史备份为同目录 `openwith-history-before.json`，恢复用同脚本 `-RestoreOpenWithHistory`（普通用户）。恢复工具会拒绝覆盖后来改动；恢复旧冲突可能让提示重现，不因旧记录自动回退。不能直接恢复整份旧注册表。证据分别为 `machine-association-repair.json` 与 `association-warning-repair.json`。

## 资源与编辑

- `Content/Wayfarer/Meshes`：1,496 个可见船体/内饰网格、80 处静态文字、270 个独立碰撞网格。所有资产是本项目自己的副本。
- `Content/Wayfarer/Materials/Instances`：337 个源材质/文字实例；修改 Tint、Roughness、Metallic 等可独立调节。`MI_mat_9999` 是后台接口测试夹具，不用于飞船。
- `Content/Wayfarer/Textures`：原项目使用的纹理副本；工业纹理保留原物体空间投影，发动机贴图及玻璃粗糙度/透明贴图保留关联。
- Outliner 的 `Kestrel/Ship / Exterior / Labels / Collision / Lights` 分组方便选择。组件名称保留源节点名和固定 id；网格 Metadata 保留源层级路径。
- 碰撞网格不可见，使用现有碰撞形状的静态表面；本次没有迁移角色控制器或走路/门梯动画。修改可见网格并不会自动改碰撞。
- 文字使用原 Noto Sans SC 字库转成静态网格，保留原位置和测量尺寸，执行正常深度遮挡。文字内容的修改需更新来源并定向重新导入，不能直接当 UMG 文本编辑。
- `SourceData` 是导入快照；`Intermediate/UnityReadOnlyExport` 是一次性隔离导出工程。不要将其当作原 Unity 主工程，也不要重新运行整船导入覆盖后续编辑。

## 后台修改接口

使用**本机文件队列**，没有网络端口、远程 Python 或任意代码执行。你自行打开本工程后，编辑器内的 Python tick 会尝试消费 `Automation/Inbox`。需要退出 Play，并先保存自己正在修改的资源；接口不会替你切换关卡、操作输入或处理保存确认。编辑器关闭时可用固定 NullRHI commandlet 处理同一队列，不创建图形窗口。

用 PowerShell 7 在本目录调用：

```powershell
./Tools/Send-UnrealCommand.ps1 -Operation status
# 编辑器未打开本项目时：
./Tools/Run-Headless.ps1 -Task Queue
```

发送工具返回请求 id 和 `Automation/Outbox/<id>.json`。先读取 status 的 `result.revision`；所有写入必须携带此版本，成功写入后使用响应中的新版本。`inventory` 可按名称片段筛选固定 id：

```powershell
./Tools/Send-UnrealCommand.ps1 -Operation inventory -Arguments @{ contains = 'Cockpit' }
./Tools/Send-UnrealCommand.ps1 -Operation set_material -ExpectedRevision '<刚读取的 revision>' -Arguments @{ id = 'mat_0001'; parameters = @{ Roughness = 0.72 } }
```

允许的操作：

| 操作 | 参数 | 范围 |
|---|---|---|
| status | 无 | 当前关卡、Play、未保存资源、版本 |
| inventory | contains（可选） | 已导入部件及位置 |
| inspect_presentation | 无 | 只读检查光源优先级、玻璃/文字深度设置与场景保护签名 |
| inspect_surfaces | 无 | 只读核验真实材质图、玻璃/金属纹理通道、纹理色彩空间、文字深度和源灯光属性 |
| repair_surface_graphs | 无，需 expectedRevision | MAIN-126 定向转换修复：玻璃 RGB × Tint、两份布料图案纹理 sRGB 和对应采样器；先检查和备份，拒绝未知差异 |
| repair_directional_priority | 无，需 expectedRevision | 仅解除两盏既有方向光的同优先级冲突；保留原亮度、颜色及其他场景内容，写前备份 |
| set_transform | id、location/rotation/scale | 可见网格；位置为厘米，角度为度；不改碰撞 |
| set_visibility | id、visible | 可见网格/文字显隐 |
| set_light | id、intensity/range/color | 源点光/聚光；range 为厘米，color 为 RGBA |
| set_material | id、parameters | Tint/Emission 为 RGBA；Metallic/Roughness/Opacity 为 0–1 |
| model_contract | id | 只读获取目标模型、局部包围盒、厘米单位、材质槽和 Actor 状态哈希 |
| prepare_model | update、manifestSha256，需 expectedRevision | 导入独立候选并校验；不替换场景部件 |
| apply_model | update，需 expectedRevision | 只替换指定可见 Actor 的 mesh 引用，保存地图 |
| restore_model | update，需 expectedRevision | 仅恢复该次替换；后续有人编辑过目标时拒绝覆盖 |

写前备份放在 `Automation/Backups/<请求id>`。相同请求不会重复执行，过期版本、非法路径、非白名单操作、Play 和未保存状态会拒绝写入。**不要一边拖动同一部件一边发送修改。** 恢复备份前必须退出项目并核对后续编辑，不能直接覆盖他人的新工作。

首次整船导入有完成标记保护；`Import` 命令会拒绝再次整体覆盖。后续使用下面的定向模型流程，不重建整船。

### 编辑器开着或关闭都可以

关闭编辑器时，固定 `Run-Headless.ps1 -Task Queue` 使用 NullRHI 处理队列，不打开图形窗口。打开本项目时，由编辑器原有主线程回调处理，每两秒最多一条；不能另起同项目 commandlet。接口不会控制鼠标、键盘或窗口焦点。模型导入和着色器编译仍会占用资源，导入期间视口可能短暂停顿。

普通 Python 后台逻辑更新无需重启。修改 `Content/Python` 下的 `presentation_checks.py`、`model_updates.py`、`wayfarer_bridge.py` 后，完成整个修改并运行：

```powershell
& 'C:/Users/A/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' ./Tools/publish_bridge.py
```

发布工具先做语法检查，再原子写入 `Automation/CodeRelease.json`。启动器校验固定三份源文件的完整哈希，在当前请求结束、退出 Play 且无未保存资源时切换；只改文件而不发布不会切换已加载的版本。`Automation/loader-status.json` 的 generation 应与清单相同；pending/error 表示延后或失败。语法或载入失败保留之前的内存处理器，错误写入文件；不要继续发送依赖新版本的写入请求。首次启动没有可用旧版本时必须先修复发布包。

基础启动器 `wayfarer_bootstrap.py`、`init_unreal.py`、插件、C++ 和底层渲染配置不属于这一热更新范围，修改它们可能仍需重启。发布清单历史在 `Automation/CodeReleases`；它只归档哈希，回退代码还需恢复对应源文件并重新发布。该接口不接收任意 Python 路径或网络执行命令。

### 定向替换模型

1. 用 `inventory` 找到目标 id，再调用 `model_contract`。交付单位为厘米，使用返回的 **Unreal 模型局部坐标和原轴心**；不要使用世界坐标，也不要自动居中、重新缩放。目标必须是已安装的 visual Actor、显式关闭碰撞、且不继承模型默认碰撞。文字和独立碰撞不能通过此流程替换。
2. 将单个静态网格放在 `Staging/Models/<本次唯一编号>/mesh.fbx`，同时提交 `manifest.json`。只接受一个网格、唯一命名材质槽、最多 100 MiB/30 万三角面。保留原材质槽名，接口按名称绑定原有效材质，不导入新材质或纹理。多件交付分别建立包，本接口不提供整船批量替换。
3. manifest 必须包含下面这些字段。expectedMesh、expectedActorSha256、slots 取自 contract；boundsMin/Max 是候选的实际局部包围盒，maxBoundsDeltaCm 是本轮已审阅的最大变化（上限 10 cm）。示意中的哈希和路径需换成实值：

```json
{
  "schema": 1,
  "target": "part_00004",
  "file": "mesh.fbx",
  "sha256": "FBX 的 SHA256 小写十六进制",
  "expectedMesh": "contract 返回的原 mesh 资源路径",
  "expectedActorSha256": "contract 返回的 Actor 状态哈希",
  "units": "cm",
  "boundsMin": [-2.75, -1.0, -6.5],
  "boundsMax": [2.75, 1.0, 6.5],
  "slots": ["mat_0002"],
  "maxBoundsDeltaCm": 0.1
}
```

4. 计算完成后的 manifest SHA256，发送 `prepare_model`，携带最新内容 revision。候选保存在 `/Game/WayfarerUpdates/<编号>`，回执在 `Automation/ModelUpdates`。准备成功只代表数据检查通过；需另行评审几何/通道/接缝，不以包围盒通过代表没有穿模。
5. 审查通过后发送 `apply_model`，使用 prepare 响应的新 revision。准备后资源或目标状态变化会拒绝安装；按现状重新准备新编号，不能强制覆盖。apply 保留 Actor 变换、标签、显隐、原材质与独立碰撞，保存前备份地图。原 mesh 保留，不原位覆盖 FBX 资产。
6. 需撤销时用 `restore_model`，仅撤销该目标的本次引用与材质覆盖；不会整张地图回滚。若后来编辑过目标则拒绝操作。保存失败时先检查脏状态、ModelUpdates 回执及 Backups，不能自动恢复整张旧地图覆盖后来工作。

```powershell
./Tools/Send-UnrealCommand.ps1 -Operation model_contract -Arguments @{id='part_00004'}
# 读取回执、完成并审阅 staging 后：
./Tools/Send-UnrealCommand.ps1 -Operation prepare_model -ExpectedRevision '<当前revision>' -Arguments @{update='hull_example_01';manifestSha256='<manifest的SHA256>'}
# 读取 prepared 回执、审查候选后：
./Tools/Send-UnrealCommand.ps1 -Operation apply_model -ExpectedRevision '<prepare返回的revision>' -Arguments @{update='hull_example_01'}
```

修改可见模型不会修改独立碰撞；超出原碰撞/通道的设计需要另行协调，不擅自调整碰撞来凑合。候选和验证夹具不放入正式关卡。

### SM6 提示

MAIN-125 根据当前引擎默认项目配置补齐 Windows 的 DX12 与 `PCD3D_SM6` 目标。原日志显示 GPU 支持 SM6.6，但项目此前实际使用 SM5，因此出现虚拟阴影贴图警告。设置下次启动生效，可能重新编译着色器；NullRHI 检查不验证 GPU 的实际 SM6 激活和警告消失。

MAIN-127 已补做实际离线编译：通过既有保护入口运行 [Epic 的 DDC 填充命令](https://dev.epicgames.com/documentation/unreal-engine/using-derived-data-cache-in-unreal-engine?lang=en-US)，限定本对照关卡、WindowsEditor 目标和 NullRHI。现有关卡实际使用的235份材质（含80份文字）全部处理，7种父材质实际进入SM6及已有SM5目标编译；原生日志为0错误、0警告，耗时3分7秒。337份已导入材质中其余102份未用于当前可见部件，不将其计入本次关卡编译覆盖。

以后只有材质或渲染配置变更、编译问题未解决时才需要再运行；不要重复未变更的验收：

```powershell
./Tools/Run-Headless.ps1 -Task VerifyShaderCache -TimeoutSeconds 900
```

该任务使用 `UnrealEditor-Cmd -run=DerivedDataCache -fill -ProjectOnly -TargetPlatform=WindowsEditor -Map=<KestrelLab> -nullrhi`，沿用本项目正在运行时拒绝并发的保护，不消费编辑队列、不保存源资源、不运行玩法。只生成本地派生缓存和日志；不会打开图形窗口。原生DDC命令最后可以返回0，即使中间出现材质失败，因此还必须检查原生日志的错误/警告、默认材质回退、SM6目标和实际材质覆盖，不能只看进程退出码。

本次证据：`Automation/Evidence/shader-cache-verification.json`、`shader-cache-protection.json`，原日志 `VerifyShaderCache-20261022-215740-999.log`。2,221份UE资源及8,951份Unity保护文件均未变化；没有保存或改写关卡。离线编译成功不代表实际GPU透明观感、文字遮挡、阴影/闪烁或SM6运行警告已经验收。

## 验证范围与限制

MAIN-126 修正了两项可复现的转换遗漏：`M_Glass_TwoSided` 原先只读取玻璃透明度和粗糙度贴图，现已补回 `_MainTex.RGB × Tint → BaseColor`；`tex_002/tex_013` 根据原 Unity 资源元数据恢复 sRGB，并同步两个工业材质的 Pattern 采样器。Detail/Fabric 等数据纹理继续按线性读取。没有重新导入整船，没有调整灯光、色值参数、文字、模型、碰撞或机构。

资源已经通过无窗口保存、重新加载与材质连接检查。最新详细报告为 `Automation/Outbox/33faa0bbe7ff4589a4955128196c8764.json`；汇总与保护证据为 `Automation/Evidence/surface-verification.json`、`surface-protection.json`。5份原资源备份在 `Automation/Backups/538292cefbaf4020b7679a94f3898f44_0` 至 `_4`，各目录 manifest 记录原包名与SHA；如需恢复，应关闭本工程并确认没有后续编辑后逐份恢复，不能整图回滚。重新打开同一个项目即可查看本轮修改；无需重新导入或另建项目。实际 GPU 透明观感、文字遮挡画面、阴影与闪烁未在本轮自动验收。

自动验证证据在 `Automation/Evidence`；共享开发日志为 `../Starship-Interior/docs/并行开发.md`。已经执行的检查以 `verification.json`、`final-setup.json` 和 `unity-protection-final.json` 为准。

NullRHI 验证可以检查关卡重新加载、数据、几何尺寸、材质引用、碰撞设置及接口行为。它不能证明 GPU 外观、透明排序、阴影、闪烁或实际行走体验。原工业着色逻辑已转写为 Unreal 材质图，但引擎光照/色调映射不同，不能视为逐像素一致；点光/聚光采用源强度乘 1000 的 UE unitless 初始换算，灯色、作用范围及阴影开关保留。另加一个中性环境反射作为对照照明，尚待实际画面校准。

本轮没有由自动化打开图形窗口或进行实际输入。用户自行打开后，编辑器 tick 的 status / inventory 实际响应已经确认；MAIN-125 还在同一 PID 56112 内实测了后台脚本版本 MAIN-125.1 → MAIN-125.2，无重启且场景内容版本未变。固定模块热更新已工作；最终模型替换、保存重载、定向恢复及拒绝路径在隔离 NullRHI 夹具与专用测试队列中 22/22 通过（`Automation/Evidence/qa_9691c5d35b6a/verification.json`）。模型的实时视口更新和 GPU 观感仍未代验。MAIN-124.2 方向光修复的无窗口保存/重载证据保留。不要把这份样板当成迁移完毕的 Unreal 游戏。
