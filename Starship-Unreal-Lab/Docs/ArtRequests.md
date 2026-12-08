## TL26 · 检修车整套入坞动作选定 A

ZG-TL26-CART-DOCK-FULL-CYCLE 采用原锁钩和脚踏。最后一段先踩住脚踏，推到定位点后松脚，让锁钩落在横杆后，再放驻车脚撑。退出时从操作者扶稳车开始，抬脚撑，踩踏板保持到锁钩越杆。已验脚轮与推行段复用，整套交齐后在隔离客户端连播验收。

TL26 检修车 A · 隔离动作实拍。采用现件，最后 15 cm 持续踩踏，定位后松脚扣住，再放驻车脚撑。隔离客户端装配 69 件，播放 221 帧，复用既有推行。原生网格钩杆最小净距入、退均 0.300 cm，末帧离杆 12.40 cm。自然站姿看不清被车架遮住的钩口，近拍用了车底检验灯。当前是机构验收，人物踩踏姿态与活动碰撞另验。动作来源指纹、照明与拍摄记录见[实机回执](../Automation/Evidence/TL26CartDockCycle/machinery-light/review.json)，[站姿视频](../Automation/Evidence/TL26CartDockCycle/machinery-light/cart-cycle.mp4)。

## TL26 · 准备间洗样台沥水面选稿

做听澜 TL-26 准备间右舷的洗样台，先交 A/B 同机位选图。请从 candidate-glovebox-glove-ports-a 的累计版 SM_TL26_Interior_Sample 起步，参考 candidate-b2-g2-crew-stations/views/B2_05_prep_starboard_mat_cand.png。现在盆右边有几根平行凸条，却看不出湿岩芯放在哪里、冲洗水流向哪里。

A 做一片与台面齐平的可拆沥水板，有能托住圆柱岩芯的浅鞍槽、可抬起的指扣和落在盆沿上的支承边。B 让盆右沿直接折成斜沥水台，沿挡边放稳一段岩芯，水沿台面回流入盆。两案都只用同一段临时湿岩芯示范尺度，用现有舱内材质和灯光。

各交 B2_05_prep_starboard 正常站姿同机位的现状/A/B 全幅，再交两版同尺度斜上近景，看清支承、排水和台盆收边。冷藏柜作比例参照，已选手套口、留样架、通道和碰撞沿用。选稿阶段只交预览，标明 CPU 渲染；我选定后再做正式件。

## TL26-B9 · 留样匣岩芯外观选稿

做听澜留样匣里的主样和对照岩芯，先交两版同机位预览供选。底本在 Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/candidate-b3-g3-read-and-archive/。先看 views/B3_12_archive_open_mat_cand.png，按现行装配定位两份样本。用 B2_06_archive_near 原机位，抽匣到止挡、压条翻开，沿用原来的光照和曝光。
A 做浅色层理岩芯，细层从钻取侧壁连到新鲜断面。B 做深色细粒岩芯，一条浅色矿脉穿过断面，在侧壁露出对应走向。每版里的主样和对照样来自同一地层，但有各自的断口。保留钻芯尺度和托座接触面，把几何细节用在玩家能看到的断口、崩边和外缘；侧面钻痕与断面粗糙度分开处理。
交一张现状/A/B 正常站姿对照和一张同尺度断口近景，标明作者预览。等我选定再做正式私有资产。抽匣、压条、托座和驾驶椅沿用现有版本。

上工回执：B8 椅材质 A 已交。bba2ba37 清单 29/29 相符，加清单自身共 30 件。原生材质观感待工程验收。

## TL26-B8 · 驾驶椅材质预览（待选）

听澜驾驶椅 B8 的下一工只做两版材质预览，给玩家选。用提交 2da02afb 的冻结灰模，在独立目录出图。A 用细织物坐垫、哑光复合壳、包胶扶手。B 用耐擦洗的细纹软垫、同一副薄壳，在手掌实际握持处换较深的胶面。两版都沿用听澜的舱内配色，黄色限于原握持提示。

每版用同一张 r2-helm-walk-in 入舱视角和同一张前斜近景，曝光、姿态和画幅一致。入舱图要看清软垫与薄壳的边界，近景要看清头枕包边、坐垫下卷和扶手根部。交两张 A/B 并排图，标明作者预览。等玩家选定再做正式材质。本工保留 B8 几何，沿用已有回转和视线结果。

## TL26-B7-R1 · 头枕颈板上下接点

以已选 A 版 candidate-b7-helm-seat-shell（4af807d3）为底本，只改 SM_TL26_HelmSeat.fbx 的 neck_plate。B7 下端至椅背壳为 1.099 cm，上端至头枕壳为 0.917 cm。两端各做与原壳面贴合的安装面并埋入约 0.1 cm，保持头枕和靠背姿态、外轮廓、座椅其余零件、材质和机构。源文件 source-b7-helm-seat-shell/s10_layout.py 的 neck_plate 调用附近可见，bar 的板厚在该线段上朝 −X 延伸，安装面须往壳体 +X 找实。仅修颈板，留意共用 bar 的其他调用。

在独立增量目录交同名 FBX、上下两处实际埋入量和一张装配侧面灰模。图中同时看清两个接点，可在同一张图附局部放大。回转与视线沿用 B7 结果。[两处接点的实测坐标](../Automation/Evidence/TL26HelmSeatB7/geometry/neck-plate-connections.json) · [隔离版实拍与验收简报](../Automation/Evidence/TL26HelmSeatB7/验收简报.md)

**工程回执 · B7-R1 接点通过，整椅造型待定。** 2026-11-29。已核对 5c2850b6 的 56 项清单及清单自身。隔离重开 1,778 三角，原生网格测得下端埋入 0.0939–0.1045 cm、上端约 0.1000 cm；壳前至少留 0.795 cm。其余 840 个 FBX 多边形逐角相同，回转与视线沿用 B7。[原生复测](../Automation/Evidence/TL26HelmSeatB7R1/geometry/neck-plate-connections.json) · [1080p 近侧实拍](../Automation/Evidence/TL26HelmSeatB7R1/shipping/after/1080/neck-port-side.png)

玩家认为整椅模型完成度低。近侧实拍中头枕边缘为大块平切面，入舱视角下椅背软垫、承托薄壳和握持部位的分层不足。本次颈板回执只覆盖安装关系。整椅保留在隔离环境，造型重做先看[同视角设计方向](../Automation/Evidence/TL26HelmSeatB7R1/review/chair-quality-direction.png)。

## TL26-BATCH-05 · 听澜登船前室的航天服柜与地质工具架

供用户转交 Claude。这次做船员出舱前拿装备的地方。左舷的服装柜占了入口原图的大半，近看只有平面；对侧工具架在舱壁阴影里只有外廓。走到前室，应能凭外形找到头盔、地质锤和手铲，斜看能读出装备怎样承托、怎样锁住、从哪边取。沿用汐原科研船的色板和尺度。

### 作底与取景

整船摆位取 [隔离组合的 after](../Automation/Evidence/TL26Batch04RampLips/selection.json)。乘员舱内饰单独以 [B4 G2 驾驶台作者件](../../Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/candidate-b4-g2-helm-console/fbx/SM_TL26_Interior_Crew.fbx) 为编辑底本，SHA256 为 852e782290fbfd71e48c1a02a9abd3e2deeb8bd246f638abc3af00e0628dbcc6。隔离组合的同名内饰仍指 B2。已比对 suit_locker、tool_rack 在两版作者源中的角点和色区，可复用原片。两处都在同一个 FBX，最终交一个包含两处改动、保留 G2 驾驶台的文件。

对照 [服装柜 720p 原片](../Automation/Evidence/TL26Batch04Scope/shipping/before/720/r2-entry-locker.png) 和 [工具架 720p 原片](../Automation/Evidence/TL26Batch04Scope/shipping/before/720/r2-entry-tools.png)。[原机位和门位](../Automation/Evidence/TL26Batch04Scope/before/inspection-plan.json) 中两者 hfov 均为 76°。服装柜眼点在物件的 +X / +Y 侧，工具架在 +X / −Y 侧。先找从通道可见的面，再排开口、托位和握柄。工具架处的暗部是实际条件。

### 主项十处

| 件 | 需要在模型上交代的细节 |
| --- | --- |
| 01 服装柜壳 | 在原 36 × 54 × 185 cm 包络里做出柜口、连续折边和内胆。近看转角能读出板厚。 |
| 02 头盔 | 做一只收纳中的勘探头盔，面罩与颈环轮廓要能从上船方向分辨。用原材质色区表达面罩，无需制作整套人物装备。 |
| 03 头盔托 | 颈环实际坐到托座上，后挡负责定位，前侧有戴手套能摸到的止脱扣。给取出方向留空。 |
| 04 肩托与束带 | 肩托从内胆受力，宽束带穿过固定耳并扣回。斜看能看见软带如何绕过硬件。 |
| 05 柜底 | 做内收的接尘盘、翻边和取盘凹口，柜脚落到甲板。先做能进入正常站姿视野的部分。 |
| 06 工具架 | 在 36 × 52 × 150 cm 包络内做一体折板背架和开放的取工具侧。架与工具之间留真实空隙。 |
| 07 地质锤 | 做偏头锤头、锤颈和有止滑轮廓的握柄，手柄前面留出戴手套抓握的位置。 |
| 08 取样手铲 | 做有凹度的浅铲斗、卷边、铲肩和短握柄。让铲斗与锤头从通道方向错开。 |
| 09 锤托 | 锤头落在承重叉里，柄身由侧扣止摆。站在架前能指出先松哪一处。 |
| 10 铲座 | 铲刃插在护脚座内，上端束住手柄。让护脚座与折板连成一体，同时给取铲留出空间。 |

柜口有两种可选读法。A 为开放式浅龛，从通道看见盔口和托座；B 为短护眉加单侧护颊，正面仍能看见盔口。共用同一套托座和装备，先给一张同机位、同尺度的 A/B 灰模对照让玩家选。共用装备和工具架可先推进。选中后只深化一版。固定装备按收纳姿态交付；取放顺序用结构交代，游戏操作和状态接口沿用基线。

### 独立备用与验收

备用为乘员舱左前固定落地脚。在 [坡脚原片](../Automation/Evidence/TL26Batch04Scope/shipping/before/720/r2-ramp-foot.png) 里能看到坡道右侧的方柱和圆盘。取 [P0 的 SM_TL26_LandingFeet](../../Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/staging-p0/fbx/SM_TL26_LandingFeet.fbx)，只试 crew_fore_port。做出柱脚如何把力传到脚盘，以及脚盘的承压外缘。保持接地位置、高度、外包络和固定姿态，其余五只作对照。主项等待选图时可独立做；若在坡脚原图大小读不出承重关系，留一张对照收口。

沿用船根坐标、单位变换、MI_TL26_Surface、UVMap 与 UV1。沿用原碰撞、各门行程、R2 通道、坡道及两道遮缝件。作者核对新增几何的通行净空、安装接触和可见性；既有机构沿用已有结果。两原机位按 720p 原幅、同姿态同曝光比较，能认出头盔入托、锤铲分置。若需要放大或补光才看得出，指出具体遮挡面或光照条件并收口。材质视图配装船正斜视和拆出的多角度灰模，隐藏处给同角度的装配与单件图。

主项独立目录交可编辑源、累计 FBX、变更部件与基线 SHA、三角增量、替换与回退清单、原大图和简短交接。备用单独收口。作者图标 CPU 预览；普通客户端同机位实拍由工程接手。

## TL26-BATCH-03 · 听澜地质样本工作台与科研外包（待用户转交 Claude）

首单玩法提案为大学地质组的《砾环浅色夹层复核》。Claude 的美术主项沿实物链做 12 个结构改件，取回和固定、手套箱分样、仪器制样与归档。手套箱的 A 折板壳与 B 抽换舱芯等用户看图选择，独立的样本、筒座、夹具和分析配件可先开工。备用为档案匣与双样内托。玩法与报酬为设计示例。

[派工全文、基线、尺寸和交付口径](<../../Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/brief-b3-research-workflow/派工与委托方案.md>) · [A 整体折板壳](<../../Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/brief-b3-research-workflow/A-folded-shell.png>) · [B 抽换舱芯](<../../Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/brief-b3-research-workflow/B-service-cassette.png>)。两图是以 B2 准备间实拍为底的概念图。

## TL26-BATCH-02 · 汐原「听澜」轻型勘探船整船精修（Claude 作者派工）

本批供用户转交。汐原的设计从人和样本怎么走出发。按采样交接、舱内工作、船外识别三组连续制作 12 项。优先把检修平台眼前的探臂和准备间手边的托盘做透，其余按同样的玩家视距取舍。

输入为 [听澜专项目录](<../../Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/>) 的 `staging-p0`、`source-p0/tl_layout.py`、`candidate-p1-lab-instruments` 及相应作者源。P0 提交 17b844aa，P1 清单 bf3cf2ca。先读[工程 P0 实拍与机构回执](../Automation/Evidence/TL26SurveyP0/review.md)、同目录 `for-claude.txt` 和 P1 的 `data/replacement.json`。碰到同一 FBX 用最新交付作底，每组交一个能组合的增量。显微镜、封闭分析仪随 P1 继承。整船双舱轮廓、现有玻璃、机构枢轴、乘员与样本路线是设计基准。此前采样舱外形 A/B 仍由玩家选，本批第 2 项限定在既有口径、内侧和盖口配合。

**第一组　样本从船外到分析台**

1. 探臂腕部与可换采样头。取 `Probe_Fore / Probe_Head` 的腕轴、采样杆和筒体做避让与支承。从检修位看清销、工作头的装入方向和取下时能握的位置。沿用原取样点、接收口轴线、开盖避让及关键姿态。按 `wrist.json` 特别看收回、过渡、交接，核全行程非铰接表面交线为零，销轴正常配合单列。47.11 cm 是旧交线离腕轴的距离。
2. 右舷接收口内外接口。沿原孔做引导口、密封座和内侧承接面，使人在准备间能看出样本从哪来、盖如何闭合。按隔离宿主已验的 `inspection-plan.json` 将 `prep_forward_wall` 碰撞绕开接收孔。
3. 两室传递窗和梭盘。精修两侧窗框、盖口搭接、梭盘承样凹座、导轨与末端挡止。保留两盖开合和沿 −X 的 66 cm 行程。从两侧能看到载物面及导向。按同一宿主将 `bulkhead_prep` 的涉孔盒绕开传递窗，两处用原 1 cm 样本探针复核。
4. 准备间接样工作台和手套箱。用 `prep_bench_forward / prep_glovebox` 做出观察面、双手操作口和样品落台面，三者对着同一工作区。保护接收口、转身位置与向传递窗移样的台面路径。

**第二组　人在船里如何工作**

5. 洗样与冷藏。从 `prep_wash / prep_cold_store` 做有深度的洗槽、沥液边和保温柜门封边，用防滑握位和材料区别湿操作与低温存放。柜门前留出操作空间。
6. 分析室留样架。从 `archive_racks` 做可抽出的样本匣、承托导槽和防脱挡肩，在分析员站位能指出样本怎样归档和取回。让分析台操作面留空。
7. 驾驶员近场观察位。调整现有座侧与台缘的局部结构，让驾驶员转向右舷时既能读出近手支撑，也能看到外部采样头。沿用原坐姿眼点和 `sight.json` 的 77 个可见点，保护每一条原有视线。
8. 舱内值班台。从 `duty_room` 的现有观察与记录工位做出屏的安装、可倚靠台缘和固定记录物的位置。从卧铺沿 R3 进入，一眼能认出第二名船员该在哪里交班，关闭样本舱时照常通行。

**第三组　从泊位看懂勘探设备**

9. 双舱连接颈。按 `Neck` 和两端四片滑门做压力端环、门叶收纳缝及门槛过渡。外侧能看出两舱如何连接，舱内能看懂隔离边界；保护门净宽和每片门的扫掠。
10. 外检修平台与登梯。从 `ServicePlatform` 的梯侧梁、上梯抓点、栏杆柱脚和平台托座做连续受力结构。保留 R4 站位、手够到探头的空间及收臂包络。从原检修眼点和外侧斜视观察。
11. 顶置勘测传感器。以 `sensor_base / sensor_drum / sensor_eye` 做出光学窗、遮光口、可拆底座和检修分缝。保持原高与安装位，从整船右前斜看能认出观测方向。
12. 艉部推进与散热。沿现有推进块和散热器做出喷口内唇、隔热间隙、散热面与船壳相连的支承。原后斜机位能看清气流出口与散热部位的区别，守住艉部轮廓。

**共用交付与停止条件。** 在专项下另建可回退的作者增量，三组可分别交。相同 FBX 只交一份累积替换，并注明相对 P0 / P1 的来源。给可编辑源、实际改件、材质与绑定差异、回退路径。优先使用既有汐原色板，橙色对应样本接触，黄色对应手握。每组用原光照、原比例做与改前对应的 720p 玩家视角全帧，再给重点改件正侧背和装配斜视灰模。用于验证整体的图保留原大，细节另给近景。优先复用 P0 已有机位，对它没有覆盖的工位前后共用新角色眼点，注明相机与 CPU 出图。某项只能在放大图中看出时记录原因，继续下一项。沿用 P0 已通过的 R1–R4、叉架和旧机构验证，只检查实际受影响的净空和视线。各组检查期间可推进另外两组。玩法、引擎与桌面安装由工程负责，普通客户端两档实拍由工程接手。

## TL26-LAB-01 · 听澜分析台仪器精修（按 MAIN394 精简验收）

Claude 作者独立开工。冻结 P0（`17b844aa`），只精修右舷分析室同一张工作台上的 `microscope` 和 `analyser`。两件并在 [原内饰 FBX](<../../Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/staging-p0/fbx/SM_TL26_Interior_Sample.fbx>) 内，部位按 [tl_layout.py](<../../Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/source-p0/tl_layout.py>) 的同名件辨认。外观 A/B 的取舍另案处理，腕部返修沿用原单。

- 让人看懂操作。紧靠橙色传递窗的小件做低矮体视显微镜，样品托台与物镜之间留出可放样的开口，支臂把观察头带到托台正上方，目镜和调焦手轮朝操作员。旁边的大件做封闭样本分析仪，操作面做出可放样的进样座、盖口和手能握的开合处。底脚实际落在台面，近看能辨别接合关系。进样舱可以用一个明确的静态姿态交代，机构与玩法归工程。
- 沿用汐原色板、现有 UV 与材质槽的约定，颜色用于区分可握部件和样本接触面。依靠轮廓、负空间和板厚说明用途。台高 90 cm，原显微镜占地深 30 × 宽 35 cm，分析仪深 43 × 宽 80 cm，深沿船体 X、宽沿 Y，操作侧朝 −X。以原占地安排两台实物，保留工作台、座凳、窗洞、两片窗盖、橙色托盘及导轨。托盘沿 −X 走满 66 cm，检查新增几何与两盖开启、托盘全行程及原取样侧的净空。
- 先看 [P0 工作台全景（原模型 CPU 渲染）](<../../Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/brief-p1-sampling/P0-analysis-bench-wide.png>) 和 [分析台侧 Shipping 原图](<../Automation/Evidence/TL26SurveyP0/shipping/lighting-0.065/720/pass-lab.png>)。全景相机为船体 UE cm，从 (69,459,161) 看向 (360,216,108)，水平视场角 83°。同光同机位各渲 P0 和候选，720p 原大能分清两台仪器，能指出观察头、样品托台和进样口。第二个机位用于检查原托盘、窗盖是否被新增设备挡住。交真实改件的正、侧、背及装配斜视灰模，背面能看清支承安装方式。
- 在本专项另建 `candidate-p1-lab-instruments/` 与相应可编辑源。交改过的内饰 FBX、受影响部位和回退源、上述前后图及局部净空结果。其余同件几何、UV、槽、轴心保留 P0。主项交付即可独立验收，工程接手隔离客户端两档同机位实拍。等待期间的备用沿用已登记的传递托盘，分目录交付；已具备的对照图与通行记录直接复用。

## TL26-P1 · 听澜采样舱与探臂（按 MAIN394 精简验收）

先并入 P0 已确认的腕部避让和两处通孔碰撞修正；造型以玩家转交的 A 或 B 为准。A 精修端壁接样口和探臂支座，B 精修实验窗及相邻检修盖。先交所选主项，待实拍期间的备用为准备间与分析台的传递托盘。原包 17b844aa 冻结，Claude 独立交增量，工程接同机位实拍。两张选形图、源件、原生基线、交付和停止条件见[作者制作单](<../../Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/brief-p1-sampling/README.md>)。

## MAIN751 · 给 Claude：雪鸮 C-03 货舱顶肩散热百叶

在启明港的船首和船尾整船实拍里，青色腰线上方的一长排百叶看起来像贴在白壳上的深色短板。把它做成可辨认的固定散热组件。先做镜头侧的左舷，有原大收益后把同一结构适配右舷。Claude 可自行定叶片截面、倾角、间距和框厚；新造型限定在原散热带占地和船肩外轮廓以内。

- 输入。只读使用[现装船壳对应 FBX](<../../Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p18-hull-nozzles-r1/fbx/SM_C03_Hull.fbx>)（SHA256 9084b99523369594e6f1ed1726143849741d4bbeb64ff31cd82e0e4c04ef2354），[P20 材质与槽序](<../../Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p20-exterior-finish/data/bindings.json>)。每舷原有七段 radiator、十片 louvre，命名与装配见 [c3_layout.py](<../../Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/source-p0/c3_layout.py>) 第 98–108 行；旧脚本只用于辨认部件。
- 制作。只替换 radiator_* 与 louvre_* 占用的显示几何。在原有蒙皮外侧做承托、端部收边和带折边的斜叶片，片间要能看到比叶面更低的槽底，斜看能读出前后遮挡，叶片两端有落脚。保留蒙皮、顶脊整流罩、喷口、门件、碰撞、机构及现装 UV 材质体系；新面复用现有样块。几何负责产生遮挡与高光，不增加发光、灯、字样或整船贴图，不在实拍上补画阴影。
- 验收。对齐 MAIN748 普通客户端[船首](<../Automation/Evidence/Exterior748/shipping/final/720/door/front-after.png>)与[船尾](<../Automation/Evidence/Exterior748/shipping/final/720/door/rear-after.png>)机位；同目录 [captures.json](<../Automation/Evidence/Exterior748/shipping/final/720/door/captures.json>) 记录实际相机。作者前后均用同一机位、材质、光照和曝光，标明 CPU 预览。在 720p 原大，两张整船图里都应能辨出外框和成组叶片，至少一张能看清叶片压住槽底。近看检查两端安装关系；若只有放大才可分辨，可针对阅读问题再改一次，仍无收益就交对照收口。
- 交付。在 ART-SHIP-C03-playable-v1 下新建 candidate-p30-shoulder-radiators 与相应 source 目录。通过作者审图后交可导入的船壳 FBX、可编辑源、两组整船前后、同一组件的装船斜视与拆出后的侧视/背视灰模、修改范围和恢复原件路径及 SHA。核对范围外船壳的几何、UV 和槽归属；无需重验喷口、门漆或整船机构。工程负责隔离实拍与安装。
- 等待审图时的备用仅限本部件。若整船转远后细叶片有明显闪纹，先查现装百叶能否复作远景显示，并随主包给复用建议，不另做一套船壳。

## MAIN746 · 红隼 C-02 备件台实体屏可领件

瞄准抽屉前缘屏幕，按 E 拉开。显示可领时再按 E 领取一枚备用泵芯，柜内和随身数量跟随实际库存，台上的泵芯同时移走。拒写时在屏上原处重试。普通客户端用独立档完成 720p、1080p 六张实拍，抽屉移动中连按未发放，拒写后库存仍在，重试成功只记一笔。另一客户端直接载入同一份存档，领件记录与随身库存一致。桌面版 MAIN746 保留 MAIN745 程序回退。

[领件前 720p](<../Automation/Evidence/LockerDisplay746/normal/shipping/720/locker-open-stock.png>) · [领件后 720p](<../Automation/Evidence/LockerDisplay746/normal/shipping/720/locker-open-issued.png>) · [领件后 1080p](<../Automation/Evidence/LockerDisplay746/normal/shipping/1080/locker-open-issued.png>) · [桌面回执](<../Automation/Evidence/LockerDisplay746/desktop-installation.json>)

## MAIN745 · 红隼 C-02 备件台替换原台面

备件台沿用原台面 45 × 65 cm 的占地与 96 cm 台面标高。收起时托座位于台面中心，朝向操作者的玻璃屏净宽 42.6 cm，左右各留 1.2 cm。拉开 26.5 cm 后可看到后方固定接液盘和线束。普通客户端 720p、1080p 各检查了收起、带芯拉出、领芯和离开后收回。桌面版 MAIN745 沿用原存档入口，保留 MAIN744 程序回退。

[收起同机位](<../Automation/Evidence/LockerWorktop745/review/compare-locker-closed.png>) · [拉出同机位](<../Automation/Evidence/LockerWorktop745/review/compare-locker-open-stock.png>) · [灰模三视角](<../Automation/Evidence/LockerWorktop745/review/grey-three-views.png>) · [桌面回执](<../Automation/Evidence/LockerWorktop745/desktop-installation.json>)

## MAIN744 · 红隼 C-02 一体接液盘抽屉已更新桌面

打开红隼中舱备件柜，屏面和 C-02 托座向通道滑出 26.5 cm，中轨移动半程，柜内接液盘与后排液接头固定。合上终端界面可以低头查看，离开柜前后抽屉收回。720p、1080p 普通客户端各用独立档验证了开柜、领芯和收回，每趟领件流水一笔。故障应急照明下右侧托座较暗。桌面快捷方式已指向 MAIN744，沿用原存档入口，保留 MAIN742 程序回退。

[旧版与新版同机位](<../Automation/Evidence/LockerDrawer744/review/same-view-before-after-720.png>) · [拉出实拍](<../Automation/Evidence/LockerDrawer744/normal/shipping/1080/locker-open-stock.png>) · [领件后实拍](<../Automation/Evidence/LockerDrawer744/normal/shipping/1080/locker-open-issued.png>) · [双视角灰模](<../Automation/Evidence/LockerDrawer744/review/drawer-grey-two-views.png>) · [桌面回执](<../Automation/Evidence/LockerDrawer744/desktop-installation.json>)

## MAIN743 · 红隼中舱备件柜 B 版嵌入式领件台（隔离）

按玩家选定的 B 图，领件台采用齐平石墨灰盖板、两颗对角沉头螺钉和前沿圆角撬口。首轮实拍面板偏亮，最终稿使用私有石墨灰材质，撬口中段改直。重开确认外包络 45 × 65 × 12 cm，承载面仍在船内 Z 96 cm。普通 MAIN742 程序用同一独立测试档在 720p、1080p 实拍，领件后玩家持有泵芯，C-02 刻字托座留在柜上。桌面版为 MAIN742，本版供玩家审图。

[领件前实拍](<../Automation/Evidence/LockerShelf743/r1/views/rack-stock-compare-720.png>) · [领件后实拍](<../Automation/Evidence/LockerShelf743/r1/views/rack-issued-compare-720.png>) · [四视角灰模](<../Automation/Evidence/LockerShelf743/r1/views/clay-four-views.png>) · [实拍回执](<../Automation/Evidence/LockerShelf743/r1/review.json>)

## MAIN742 · 红隼 C-02 泵两侧 B2 法兰已更新桌面

按玩家选定的圆角修订版安装两片法兰和十二颗紧固件。沿用实拍版装配位置，维修位左侧的上压环会遮住一段法兰。正式客户端在独立测试档核对 720p 和 1080p 的维修位和抽芯近景，并完成换芯、恢复冷却循环，每档新增一笔安装流水。桌面沿用原快捷方式与存档参数，已留存 MAIN741 程序和原网格。 [桌面回执](<../Automation/Evidence/PumpFlanges742/desktop-installation.json>) · [1080p 实拍](<../Automation/Evidence/PumpFlanges742/normal/shipping/1080/pump-withdraw.png>) · [四视角灰模](<../Automation/Evidence/PumpFlanges742/relief-radius/occlusion-views/flange-four-views.png>)

## MAIN742 · C-02 法兰按 B2 参考重修凹面（隔离）

玩家指出初版盘面的凹凸像波纹。本次只重做两片前盘的截面和法线。螺栓座下留平面，座间保留宽槽底，开口两端以圆弧接入槽底。直斜面中间稿在近景显方，供工程留档。最终版复用十二颗六角螺栓和原灯光。两档均以同一 MAIN741 普通程序、同一独立测试档和原维修位、抽芯机位完成前后实拍。720p 可读出左盘各承压台，1080p 能看清圆弧与槽底；右盘由手轮部分遮挡，下方凹面的明暗比概念图强。游戏中手轮转过 45°，换芯后冷却恢复。桌面仍为 MAIN741，修订样件待玩家审图。

[B2 原案及两版左法兰实拍](<../Automation/Evidence/PumpFlanges742/relief-radius/comparison/reference-and-left-1080.png>) · [右法兰实拍](<../Automation/Evidence/PumpFlanges742/relief-radius/comparison/right-1080.png>) · [正常维修距离](<../Automation/Evidence/PumpFlanges742/relief-radius/comparison/service-720.png>) · [同机位回执](<../Automation/Evidence/PumpFlanges742/relief-radius/comparison/review.json>)。

## MAIN742 · 红隼 C-02 两侧 B2 法兰隔离实拍

两侧各六颗六角螺栓沿用原孔位。朝泵壳的盘面在螺栓间开凹，两盘之间露出一圈深色密封缝。720p 维修原位能分开左侧前后盘；右盘部分被手轮挡住，1080p 抽芯近景可见盘沿和垫圈。两档用 MAIN741 普通客户端和独立测试档完成换芯，手轮转动 45° 后主冷却恢复，每档新增一笔安装流水。网格保守测量给出右侧轮缘至少 4.81 cm、轮毂及轮辐至少 2.93 cm 的间距。桌面仍使用 MAIN741，B2 供玩家审阅。

[720p 维修位](<../Automation/Evidence/PumpFlanges742/comparison/service-720.png>) · [1080p 左法兰](<../Automation/Evidence/PumpFlanges742/comparison/left-detail-1080.png>) · [1080p 右法兰](<../Automation/Evidence/PumpFlanges742/comparison/right-detail-1080.png>) · [验收数据](<../Automation/Evidence/PumpFlanges742/comparison/review.json>)。

## MAIN741 · 红隼 C-02 管根修正版已更新桌面

按玩家选定的 neck-r2 接入红隼维修区，沿用 B 版绿漆。复用实拍用的 Shipping 程序和烹制包。720p、1080p 各在独立测试档按原机位核对外观并完成换芯，冷却循环恢复，每档新增一笔安装流水。桌面沿用原快捷方式及存档参数。[发布回执](<../Automation/Evidence/PumpShoulder741/desktop-installation.json>) · [管根近景对照](<../Automation/Evidence/PumpShoulder741/normal/comparison/junction-1080.png>) · [MAIN740 程序回退](<../Automation/Evidence/PumpShoulder741/normal/rollback-740-program>)

## MAIN741 · C-02 右侧管根过渡（隔离）

红隼 C-02 的 B 版绿壳在右侧宽面接管处重新放样，沿原管侧宽度收进法兰。第一版侧面产生凹痕，已从候选中排除。第二版在同一独立档复用 B 版机位、灯光、原漆和程序，已拍 720p 与 1080p 维修位及抽芯近景。管根顶部同一截线的最大局部转角从 15.33° 降至 0.63°，近景上沿的折点明显减弱；720p 正常维修视距变化较轻。两档均完成换芯复测，循环恢复，换芯流水各一笔。桌面使用 MAIN740，接头等待用户看图。

[1080p 接头近景](<../Automation/Evidence/PumpShoulder741/neck-r2/comparison/junction-1080.png>) · [720p 维修位](<../Automation/Evidence/PumpShoulder741/neck-r2/comparison/service-720.png>) · [原图与测量](<../Automation/Evidence/PumpShoulder741/neck-r2/comparison/review.json>)。

## MAIN741 · 红隼 C-02 泵壳 B 版隔离实拍

泵壳沿原前肩做 4.5 mm 圆角，两端收至 0.36 mm，管根沿用原漆色。首个隔离包复制材质实例时缺少 M_K01_Surface，壳体显示棕色花纹，已作废。隔离宿主补齐现装父材质及其依赖，重开与烹制均核对父材质路径。

普通客户端用同一独立档对照维修位及抽芯机位，两档抽芯画面中央漆面的 RGB 中位均与现装相同（116、131、104）。1080p 近景可见前肩转折放柔，右侧高光渐收。720p 维修位差异较轻。安装与复测各走完一次，每档只增加一条换芯流水。桌面使用 MAIN740。 [两档实拍与回执](<../Automation/Evidence/PumpShoulder741/final-B/comparison/review.json>)。

## MAIN740 · 工业港柜台样品架 P1 已更新桌面版

工业港右柜台采用 Claude 的托块垫高方案（candidate-sample-cassette-p1，014db7fa）。隔离导入、重开确认 2,046 三角，沿用柜体与金属两槽。P0 用 IndustrialSample739 两档原图，P1 在相同固定机位、视角、照明及独立测试档补拍四张普通 Shipping 原图。入口可辨抬起的支座轮廓，柜台两档可辨双耳、销孔和托块。
在柜台按 E 打开交易，两档均报出 8 U 食品 1,373 CR。取消并退出后仍为 11,536 CR、在船 8 U。现有桌面入口已更新，MAIN739 回退保存在 IndustrialSample740/normal/rollback-739-program。
验收索引为 Starship-Unreal-Lab/Automation/Evidence/IndustrialSample740/comparison/photos.json，发布回执为同目录上一级的 desktop-installation.json。

## MAIN739 · 红隼 C-02 固定循环泵选择 C2，制作隔离样件

**桌面版 MAIN739 已安装**　2026-11-23，红隼维修区已装上 C2 斜肩泵壳、隔振鞍座、B 款三辐手轮及固定压盖、过滤 A 六螺栓压盖和 B 款检修台接液盘。接液盘为静态外观。正式程序在独立档用 720p 和 1080p 各完成一次换芯，泵路隔离时手轮转 45°、压盖固定，复测恢复冷却，每档安装流水各增一笔。原桌面快捷方式继续使用原存档位置，MAIN738 程序回退已留存。[安装回执](<../Automation/Evidence/PumpStation739/desktop-installation.json>) · [720p 新旧对照](<../Automation/Evidence/PumpStation739/desktop-pump-pair-720.png>) · [1080p 提芯原图](<../Automation/Evidence/PumpStation739/normal/shipping/1080/pump-withdraw.png>)。

用户已选 C2 整套做一版隔离样件。Claude 负责 part_01700 铸壳、内收夹耳、嵌入夹箍和横向螺栓；Codex 负责 part_01693 底部的折弯低鞍座、两端隔振垫与台面紧固件。桌面和实拍基线为 MAIN738。观察对象是绿色固定壳、两侧管口及深色下筒与台面的接触；三耳卡口、提手、C-02 刻字和提芯轨迹作为共同装配基准。

- A · 一体铸壳。壳肩圆滑收到左右管口，底部采用两只短铸脚。
- B · 检修盖。壳体朝玩家的一面有圆角盖板、密封缝与四个下沉螺栓座，下筒用两只短折钢脚固定。
- C · 夹箍与鞍座。窄钢箍沿壳体接缝收紧，正面能看到夹耳；下筒落在低鞍座上，两侧露出隔振垫。
- C2 · 斜肩泵壳与嵌入式夹箍。绿色铸壳从偏心卡口向两侧管根收低，夹箍贴着壳缝落在浅槽内，靠维修侧的夹耳围着一根横向紧固螺栓。保留 C 的低鞍座与两端隔振垫。已选 C2。

两件独立装配。图中漆色、现有管端轴线、手轮位置和光照共用；新图供比较外形。

**现装依据**　[MAIN590 可编辑场景](<../../Starship-Interior/artifacts/gameplay-art/ART-K01-02-service-pump-v1/candidate-p0/blend/K0102_ServicePump.blend>) 中的候选主组对应 [MAIN592 现装清单](<../Automation/Evidence/Pump592/selected-assets.json>)；上泵壳 LOD0 为 `SM_K0102_ServiceMesh_1697_PumpCasing_LOD0.fbx`，原生件为 `/Game/Wayfarer/Inspection592/Pump/Meshes/part_01700`。建模时将 [固定卡口](<../Automation/Evidence/PumpCore737/SM_K01_C02_Socket.fbx>) 和 [MAIN738r3 泵芯](<../Automation/Evidence/PumpCore738r3/C02-service.blend>) 按 [现装装配和换芯轨迹](<../Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPumpCorePresentation.cpp>) 对回场景。船内厘米，壳轴平面坐标 (−860, −185)，卡口中心 (−868, −181, 144)，相对偏移 X −8、Y +4 cm。保留实际偏心和原卡口落座面。

**同机位摆放**　[现装截图机位](<../Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPumpCore737Audit.inl>) 均用船内厘米、水平视角 76°。维修位从 (−760, −47, 167) 看向 (−870, −180, 132)，提芯近景从 (−819, −90, 169) 看向 (−873, −177, 146)。

[A、B、C 三案概念图（依据维修位实拍生成）](<../Automation/Evidence/Pump739Selection/concepts/C02-pump-A-B-C.png>)

[C2 单案概念图，维修位全貌与夹耳近景](<../Automation/Evidence/Pump739Selection/concepts/C02-pump-C2-shoulder-clamp.png>)

**选型基线**　[720p 维修位](<../Automation/Evidence/PumpCore738r3/normal/shipping/720/pump-ready.png>)、[1080p 提芯近景](<../Automation/Evidence/PumpCore738r3/normal/shipping/1080/pump-withdraw.png>) 均为现有普通客户端实拍。使用这两处同状态、同曝光的前后图验收管口连接、固定与活动件的关系。

**C2 隔离试装·低鞍座**　Codex 已完成 part_01693 三档网格并原生重开。折钢板厚 0.72 cm，两端隔振垫压缩后 1.25 cm，胶垫落在台面 Z 81.5。试装中将鞍座向内收 5 cm，已避开旁边的泵芯托座。用 MAIN738 普通客户端和同一独立档完成 720p、1080p 两个原机位对照。维修位看得见右前钢脚、橡胶垫和压紧螺栓；另一端被筒身和备件架遮挡。两档均完成提芯、压入与旋锁，安装流水各增加一条。原机位上壳仍为现装。Claude 交付 part_01700 后与此底座合验，桌面继续使用 MAIN738。

[720p 维修位前后对照](<../Automation/Evidence/PumpMount739r1/repair-view.jpg>)　[1080p 原像素裁切](<../Automation/Evidence/PumpMount739r1/mount-detail.png>)　[可编辑底座和三档 FBX](<../Automation/Evidence/PumpMount739r1/>)　[原机位与换芯回执](<../Automation/Evidence/PumpMount739r1/camera-review.json>)

**C2 上泵壳与低鞍座合验 · 右管根返修建议**

Claude 的 candidate-casing-p1（f6e6f77b，清单 ae7925d9，含清单 29 个文件）已与 PumpMount739r1 的低鞍座在 MAIN738 普通客户端同档合验。720p 维修位能看出铸壳接到两侧管根，前方的箍带、两耳及横栓可辨。1080p 提芯时，泵芯、落座面及卡口可辨。两档压入、旋锁和复测均成功，安装各记一笔。左右对照的底座相同。[720p 维修位](<../Automation/Evidence/PumpCasing739/service-pair-720.png>) · [1080p 提芯全幅](<../Automation/Evidence/PumpCasing739/withdraw-pair-1080.png>) · [1080p 管根原像素](<../Automation/Evidence/PumpCasing739/pipe-root-1080.png>)。

建议在 p1 之外仅做一次 part_01700 右侧铸颈与壳肩的连续圆角，验收以原提芯画面右侧的亮尖和突然转暗的竖棱消失、管根上缘可一路读到法兰为准。保留夹耳、横栓、法兰端面、约 0.5 cm 的法兰螺栓余量、卡口和现有灯光。必要时只整理相邻两圈面的法线。用户随后指定该处由 Codex 直接修，结果见下方同机位实拍。

上壳原生三档 1562 / 1106 / 298 面，一个原材质、两套 UV，无简单碰撞。按 MAIN590 同一组八件计，作者的 4094 / 2486 / 1166 采用旧下筒；C2 下筒替换后实际为 7982 / 4574 / 2190，高于先前 4096 / 2500 / 1200 的预算。差额主要来自 Codex 鞍座，工程负责，尚无帧耗结论。桌面仍为 MAIN738。[原生、实拍和装配回执](<../Automation/Evidence/PumpCasing739/review.json>)。

**C2 右管根圆角 · Codex 隔离实拍通过**

Codex 调整了 part_01700 维修侧的右铸颈与壳肩。LOD0 最大位移 1.59 cm。沿用 C2 漆面、法兰与低鞍座，两次普通客户端均使用 MAIN738 同一程序、同一独立档、同机位和提芯姿态。720p 维修位能看到壳肩连续收向管口；1080p 原像素近景的亮尖和竖直暗棱已消失，靠近夹箍的下缘留有一段短暗边。提芯、压入、旋锁均完成，两档各记一笔安装。上壳三档为 1926 / 1330 / 298 面，远档直接复用。含 C2 鞍座的整组为 8346 / 4798 / 2190 面，仍超 MAIN590 旧预算。此次只做外观隔离验收，桌面为 MAIN738。

[1080p 右管根原像素前后](<../Automation/Evidence/PumpCasing739r1/junction-detail-1080.png>) · [720p 维修位前后](<../Automation/Evidence/PumpCasing739r1/service-pair-720.png>) · [两档原图路径与 SHA](<../Automation/Evidence/PumpCasing739r1/review.json>) · [可编辑泵壳](<../Automation/Evidence/PumpCasing739r1/C2-right-neck.blend>)。

**C-02 手轮 B · 三辐浅碟铸轮隔离实拍**

沿用 C2 泵壳、低鞍座和直径 24 cm 的黄轮缘。原两根平条换成浅碟形三辐轮毂、压紧螺母和短阀杆，填料压盖贴合右侧弯管。维修位原机位 720p 已能分清三辐和轮心，1080p 斜视能顺着约 4.3 cm 的外露阀杆看到它进入压盖。轮辐与黄轮缘交接处在暗面仍有一道材质接缝。两个独立档副本均实测隔离泵路转动 45°，压盖固定；完成换芯并恢复冷却，安装各记一笔。三辐轮与传动 1228 三角，压盖 568 三角，较两条旧平条净增 1772 面，本次仅交 LOD0。桌面验收入口为 MAIN738。

[720p 维修位前后](<../Automation/Evidence/PumpHandwheel739/service-pair-720.png>) · [1080p 斜视原像素前后](<../Automation/Evidence/PumpHandwheel739/angle-pair-1080.png>) · [两档原图与机位记录](<../Automation/Evidence/PumpHandwheel739/review.json>) · [Blender 源文件](<../Automation/Evidence/PumpHandwheel739/C02-handwheel-B.blend>)。

**过滤 A · 六螺栓压盖隔离实拍**

按用户选定的左案完成。锥形压盖落在黑色滤罐顶面上，沿用六个原螺位，中央压套按原管径收窄。720p 维修位能看见薄法兰和前排螺栓。1080p 提芯时，三颗近侧螺栓的六角头、承压座及法兰下方的细缝可辨，后排被管颈遮住。两档使用与手轮 B 基线相同的程序、机位和独立档，各完成一次换芯并恢复冷却。两件合计 3888 / 864 个三角形，沿用三种材质。桌面版仍为 MAIN738。

[720p 维修位前后](<../Automation/Evidence/PumpFilter739r1/service-pair-720.png>) · [1080p 提芯近景前后](<../Automation/Evidence/PumpFilter739r1/withdraw-pair-1080.png>) · [原图、SHA 与安装流水](<../Automation/Evidence/PumpFilter739r1/review.json>) · [可编辑压盖](<../Automation/Evidence/PumpFilter739r1/C02-filter-A-bolted-cover.blend>)。

**C-02 检修台 B · 固定承台与前抽接液盘**

台面 part_00269 用一件固定框架承载泵脚与备用芯座，前沿长圆口贯通至浅盘底，盘面带独立的 2.72 cm 深指窝。台面沿用 72 × 58 cm、船内 Z 81.5。导轨间的浅盘沿抽出方向平移 17 cm 可完全离架，包围盒扫掠与固定框架相交为零。备用芯底板有 99.68% 面积落在平面上，外缘两点跨过台面倒角，最大间隙 0.7 mm。原生重开核对两档 916 / 332 三角，三种材质均为现装实例。

沿用过滤 A 通过的普通客户端、独立档与维修机位，720p、1080p 的换芯和冷却恢复均完成，各增加一笔安装流水。正常站姿可分出台面落液口、前沿盘缝及指窝，底部快捷键栏遮住盘面右端。盘在客户端内静止；CPU 检视图里手动移出 14 cm。用户已确认 B 款外观定稿。下列实拍留作隔离对照，正式版同机位实拍见本节顶部。

[720p 同机位裁切对照](<../Automation/Evidence/PumpTray739/service-pair-720.png>) · [1080p 局部原像素对照](<../Automation/Evidence/PumpTray739/detail-pair-1080.png>) · [抽出状态的模型检视](<../Automation/Evidence/PumpTray739/open-pan-CPU.png>) · [原图索引与几何回执](<../Automation/Evidence/PumpTray739/review.json>) · [可编辑源](<../Automation/Evidence/PumpTray739/C02-service-tray-B.blend>)。

**工业港 018 柜台 B 款样匣 · 工程隔离实拍**

Claude 提交 da481fce，清单 e8743b29，含清单 24 个文件全部相符。隔离宿主原生重开 2034 个三角形，沿用两槽。原装配限定工业港 28 件；隔离分支单独识别 s01 行，总数 29，36 个碰撞体沿用。MAIN738 独立档在入口和柜台原机位完成 720p 与 1080p 同进程前后实拍。两档交易点可达，画面中黄色交接槽完整，会话无交易。

柜台可辨长轴的台阶、长短匣、挂轨和右件的两个销孔，托座在前唇后的阴影里。入口原大能看到左边长轴；右边双耳在 720p 的几何投影约 7 × 6 像素，只读成灰点。耳顶比匣背低约 8 cm。工程建议先让用户选择是否将右支座垫高或斜置，当前只登记候选。桌面为 MAIN738。[720p 入口](<../Automation/Evidence/IndustrialSample739/720/industrial-hall-entry.png>) · [柜台 720p 前后](<../Automation/Evidence/IndustrialSample739/counter-pair-720.png>) · [1080p 原像素细节](<../Automation/Evidence/IndustrialSample739/counter-detail-1080.png>) · [工程回执与原图 SHA](<../Automation/Evidence/IndustrialSample739/review.json>)。

## MAIN738 · 红隼 C-02 泵芯与托座直接刻字

泵芯外圈的两个检修朝向各下刻 C-02 约 1.7 mm。备件柜中的泵芯和泵顶旋紧后的泵芯各有一处编号朝向玩家。托座的编号下刻在前沿 1.4 mm，领件后即可看见空架的型号。提手改为两脚固定的金属弓形把手，中段包胶。两块独立标牌已移除。

沿用 MAIN737 普通客户端与原机位，独立档实拍 720p 和 1080p。领出、提离、压入、旋锁和复测通过。可玩桌面版已更新；快捷方式与原存档路径经核对。原始实拍、同机位对照、几何深度和安装回执在 Starship-Unreal-Lab/Automation/Evidence/PumpCore738r3/。

## MAIN737 · 红隼冷链泵芯的存放、拆装与复测

K-01 中舱备件柜原黄筒 part_02651 改为 C-02 循环泵芯。柜架与检修架承托，泵顶有三耳旋锁接口。随身件在维修位入架，换芯提交后旧芯提离、新芯对槽压入并旋转 30°，旧件落架。复测后恢复主冷却。采购、领用和安装沿用原账目与守卫。

普通 Shipping 720p、1080p 各七帧，另开进程一帧；启明出港医疗货，购买 120 CR、领用与安装各一笔 0 CR，余额 3980。原位拒写、重试、重复输入与修复档重进均核对。测试用独立档和程序内指令，未访问个人存档。原图与回执在 Automation/Evidence/PumpCore737/，可编辑模型为 C02-service.blend。桌面已更新，原存档参数及 MAIN731 程序回退已核对。

## MAIN736 · 红隼驾驶舱地板导轨与门脚端座

在 MAIN735r1 样件上只更换驾驶舱通行板 batch_003_part_00739。槽口从 2.85 加宽到 8.4 cm，槽底低于地板 1.47 cm，两侧压边延伸入门袋，四颗沉头件低于地板。通行板外侧拼缝也从板内切出 1.6 cm 倒角。首版槽底与金属边在通道实拍中明度接近，r1 收陡槽壁并沿用船内深色哑光材质。独立档同机位同曝光，720p 通道槽口投影约 2 → 6 像素，1080p 门脚约 14 → 40 像素。客户端实测门叶关闭和收回时中心间距分别为 90、280 cm。原生重开 2116 三角，四个槽均绑已有材质。本轮为隔离样件，桌面版 MAIN731。

[720p 通道对照](../Automation/Evidence/CockpitTrack736r1/aisle-track-pair.png) · [1080p 门脚对照](../Automation/Evidence/CockpitTrack736r1/foot-track-pair.png) · [实拍回执](../Automation/Evidence/CockpitTrack736r1/review.json)

## MAIN735 · 红隼驾驶舱门框上角折边

以 MAIN734r1 的齐平通行板为基线，将两根门柱的内沿从地板上方 227.15 cm 起折，单侧向内收 26.02 cm，折回面接入原横梁下表面。首版通道视角露出了旧门柱端面，r1 将外包边贴回柱面，两处亮三角在修正版实拍中消失。驾驶舱回望可分出门袋前后两道折边。只更换固定显示件 batch_005_part_01041，原生重开 1460 三角、沿用原三槽。独立档在普通 Shipping 完成两个机位的 720p / 1080p 同机位前后对照，门扇关合与收回正常。当前为隔离样件。原图索引与校验见 Starship-Unreal-Lab/Automation/Evidence/CockpitShoulder735r1/review.json，可编辑模型 K01_CockpitShoulder.blend 在同目录。

## MAIN734 · 红隼驾驶舱门脚与通行板隔离样件

以 MAIN733r1 的床铺侧门框为基线，把门口错缝相交的地板接成一张齐平通行板；黄引导线并入板面，门袋固定包边加深，门脚间留一道横向收门槽。独立档在普通 Shipping 完成床铺旁正视和站姿门脚斜视的 720p / 1080p 同机位前后对照，并验证两片门叶关闭与收回。原生重开、原图、净距和可编辑模型见 Automation/Evidence/CockpitSill734r1/review.json 及同目录 K01_CockpitSill.blend。桌面仍为 MAIN731。

## MAIN733 · 红隼驾驶舱门框折边隔离样件

从床铺旁看向驾驶位，将固定框两侧的窄折边接进横梁，外沿收回原梁平面，覆盖原先露出的两块方形柱头。只替换固定显示件 batch_005_part_01041，原生重开为 1364 三角、原三槽。复用 MAIN731 独立档与 720p 床铺旁原机位，照片见 Automation/Evidence/CockpitReturn733r1/upper-corners-pair.png，原图与检查见同目录 review.json。此轮为外观样件，桌面为 MAIN731。

## MAIN732 · 红隼维修门 B 斜肩隔离样件

红隼仅在维修区货舱侧试装 B 版。斜肩与墙板横缝相接，进深 10.8 cm，门洞净口 178 × 250 cm。五件网格经原生重开，同一独立档、同一 Shipping 观察程序在货舱通道和门前斜视各拍一对 720p。原图和样件见 Automation/Evidence/ServiceShoulder732/review.json。桌面仍为 MAIN731。

Gemini 44 的六份派工实录在 Automation/Evidence/RobotGround44Review/review.json 独立复算。派工帧中位 381.3 → 200.7 ms，六次 738 刻到同一落点。保留现有计时；ShiftHeight 后两份三角高度差的舍入不一致，需修正并补一个边界用例。

## MAIN731 · 红隼维修区门楣收平

只更新维修区固定门框上沿，两档普通客户端原通道机位复核后更新桌面。原程序、存档入口与 MAIN730 回退均已保留；原图与安装回执见 Automation/Evidence/ServiceHeader731。

## MAIN730 · 红隼四处固定舱门框 E2

维修区样件经 720p 通道及门脚斜看通过。货舱通道、驾驶舱与登船气闸按各自固定框适配，两档正式候选已验。桌面沿用原程序与个人档入口，保留第三版门槛、活动门叶与 MAIN729 回退。实拍与回执见 Automation/Evidence/K01Frames730。

## MAIN729 · 机器人首次派工优化 42

第 42 项普通客户端已接入。沿用 MAIN728 第三版门槛和存档入口。首次派工同档 591.59 → 308.96 ms，两版均 738 步到岗。回执见 Automation/Evidence/RobotDispatch729。Claude 继续货箱端面，Gemini 分析点击耗时。

## MAIN728 · 红隼维修区门槛第三版

已将第三版防滑嵌条及收边接入桌面版。沿用 MAIN727 普通程序，复用隔离 Shipping 的 720p 通道、门前低头实拍。安装与回退见 Starship-Unreal-Lab/Automation/Evidence/ServiceSillR3。Claude 继续货箱端面。

## MAIN727 · 配电柜 16 左移

左右上排的 16 各向 PWR / 靠近 2.5 cm，间距 5.88 cm。桌面安装与两档同机位实拍见 Automation/Evidence/Circuit16。

## MAIN726 · 红隼配电柜字牌

方案 A 已安装。六块铭牌沿用 Barlow Semi Condensed SemiBold，回路数字字高 6.2 cm，PWR / 字高 4.1 cm；柜顶主副标题分别为 4.4 和 2.1 cm。普通 Shipping 从独立存档完成货舱通道和维修位 720p、1080p 同机位对照。MAIN725 程序回退已核验。实拍与安装回执见 Starship-Unreal-Lab/Automation/Evidence/CabinetType726。

## MAIN725 · 红隼维修区配电柜已更新桌面

货舱通道和维修位在普通 Shipping 的 720p / 1080p 原机位通过。六块抽屉保留原有回路字牌，新增顶部百叶、拉手凹槽、锁扣和中央线束。独立读档复核了默认挂载，MAIN724 程序回退已校验。配电柜字样另有 A/B/C 三版 CPU 设计样，待选型。雪鸮 P29 后货门收边按正常装卸视距收口留档，未安装。

## 雪鸮后货门装卸视角与机器人首次派工余耗（分别给 Claude、Gemini）

Claude 主项为 C-03 后货门的装配细节。底图见 ../../交付包/Antigravity-逐光美术/37-货舱显隐重复遍历优化-实机实测/shots/cargo37-moving.png。按 Content/Vessels/C03/bindings.json 的后货门开门变换确认镜头所见板面，以已装 Inspection514 同名件为源，只在原轮廓与收展包络内做门边折返和一处合理的加强或锁闭结构。优先做原机位看得清的厚薄与遮挡，小图案限于确有用途的位置。货梯、船壳、前货门、机构与共享材质沿用现装。交可编辑源、私有件、绑定、回退和同构图全帧；备用仅用现成收门画面核对接缝、标识和静态包络。

Gemini 从优化 40 的三轮普通客户端原始计时继续。先对照 MAIN723 的源与 40 的补丁，复用 37、38、39、40 已有记录，把首次派工主线程剩余时间归到互不重叠的调用段，找到一处值得做的实际热点后交单一隔离补丁。在相同硬件、档位、存档与采样条件下比较整帧、到岗步数与脚点，避免把延迟转到下一帧。没有稳定收益就交定位结果收口，正式接入与发布归工程。

## MAIN724 · 砾环整块母岩与泊位作业灯已更新桌面

沿用 P2 顶脊、洞沿、嵌坪和背口，在固定吊机立柱加 6500 cd 作业灯。普通客户端 720p / 1080p 同档实际进港、停靠、离港接管并返航，已核对进港和背面同机位。1080p 船顶、后肩、前侧板亮度中位数从无灯 P2 的 32.5 / 11 / 15 升到 82 / 107 / 113.5，黄罐 167。红隼与雪鸮的通道和背口碰撞沿用相同 P2 的原生回读。MAIN723 程序回退已逐文件核验，存档与原快捷方式沿用。 [实拍对照](../Automation/Evidence/MotherRock724/comparisons.json)。以下泊位返修记录归档。

## 当前阶段 · 整岩 P2 泊位船体遮光修正（给 Claude）

泊位作业灯隔离实拍已完成。P2 原形、原曝光，吊机固定立柱向泊位投光。6500 cd 时，720p 船顶、后肩、前侧板由 32 / 10 / 14.5 升至 81 / 107 / 112；1080p 由 32.5 / 11 / 15 升至 81 / 107 / 113。两档黄罐均为 167。船身可辨且保留岩影，采用该档作为发布候选，Claude 可收口为船身补光而切岩的分支。125000 cd 实拍泛白，弃用。此结论为隔离 Shipping 灯光对照。[720p 全帧](../Automation/Evidence/DriftCut719/whole-motherrock/berth-crane-light-6500/on-720/berth-wide.png) · [1080p 左关右开](../Automation/Evidence/DriftCut719/whole-motherrock/berth-crane-light-6500/on-1080/ship-off-on.png)。

泊位照明补充决定：工程先在隔离 P2 的南堆场固定吊机立柱上试一盏泊位作业灯，比较同档同曝光的船顶、后肩和前侧板。Claude 保留现有几何与已做的返修进度，等工程实拍决定是否还需切岩；作业灯由工程负责。

以 721W3 私有整岩为底。用泊位原图与现装恒星光向，从船顶、后肩和前侧板回查首先截光的三角面；确认现装与 P2 的命中差异，再在独立目录做一版有归因的几何退让。首稿与 P2 船顶同样变暗，不能据此认定背口顶梁是根因。保护背口顶梁、顶脊接侧肩的轮廓、洞沿、嵌坪、航路与设备落脚，灯光、相机、曝光和材质沿用原设置。交可编辑源、私有 FBX 和 SHA、改面范围、光路命中记录和泊位全帧。遇到受保护结构冲突，报告最小冲突范围。

工程已从泊位实拍三处船身矩形反投，每处 3×3 个像点，每条视线在红隼实测包络内取五个深度。沿目录恒星方向朝光源查第一处母岩三角面，现装 0/135 被挡，P2 135/135 被挡。船顶和后肩中央样本都命中 P2 的面 12012，站点米分别约 (230.0, −44.7, 111.4) 和 (230.8, −51.7, 116.7)；船首侧板中央样本命中面 11850，约 (233.8, −46.2, 111.3)。面号为工程 FBX 逐多边形顺序扇形三角化的零基序号。请从这些位置检查沿光路的整段岩体厚度，避免只移开第一层。样本深度来自船体包络，未逐像素读取引擎深度。此结果可直接用于定位，作者无需重复跑同一组射线。[命中坐标与光向](../Automation/Evidence/DriftCut719/whole-motherrock/private-import/d901df5053a168acdfbe4921982f56a597462bd8a9b8dafd2327f743815ddd35/review/shadow-review/rock-only-rays.json)。

沿上述 135 条样本光路，P2 均与母岩相交两次。两交点之间的岩段长 92.32–105.74 m（沿光线量，并非岩壁法向厚度）。先比较檐边退让能否让整束光擦过，保住开放轮廓和受保护结构。

已排除单双组件切换本身造成船身变暗。用三张已有普通客户端 720p 原图核对相机、曝光、资产回执与 SHA。现装显示件、单组件旧母岩、单组件 P2 的船顶中位亮度依次为 133 / 132 / 31，后肩为 108 / 108 / 10，前侧板为 102.5 / 103 / 15，黄罐均为 167。继续改 P2 截光岩面，保留单组件方案。[三组实拍与采样](../Automation/Evidence/DriftCut719/whole-motherrock/private-import/d901df5053a168acdfbe4921982f56a597462bd8a9b8dafd2327f743815ddd35/review/shadow-review/three-mesh-control-720.json)。

工程已复用原图，为 720p 和 1080p 锁定船顶、后肩、前侧板三个观测区与黄罐参照。720p 现装/P2 分别为 133/31、108/10、102.5/15；黄罐 167/167。验收看三处结构在整幅图的可读性。工程用下一件的普通客户端泊位、进港和背面同机位图验收，按改面复验受影响通行与碰撞，通过后更新桌面并留回退。[720p 船体实拍裁切](../Automation/Evidence/DriftCut719/whole-motherrock/private-import/d901df5053a168acdfbe4921982f56a597462bd8a9b8dafd2327f743815ddd35/review/shadow-review/stock-candidate-720.png) · [两档采样及原图 SHA](../Automation/Evidence/DriftCut719/whole-motherrock/private-import/d901df5053a168acdfbe4921982f56a597462bd8a9b8dafd2327f743815ddd35/review/shadow-review/measurements.json)。

## 砾环母岩 P2 · 背口顶梁与泊位实拍

背口顶梁版 721W3（FBX d901df50…）已隔离导入、重开。普通客户端用原曝光和原机位跑完进港、停靠及离港，720p / 1080p 共十对，均已与基线相机和原图 SHA 对齐。红隼与雪鸮的船体包络均能穿过航道；两船对背口顶梁、岩肩的接触点与源网格预测相符。[两档原图路径、相机与 SHA](../Automation/Evidence/DriftCut719/whole-motherrock/private-import/d901df5053a168acdfbe4921982f56a597462bd8a9b8dafd2327f743815ddd35/review/pairs.json) · [背面](../Automation/Evidence/DriftCut719/whole-motherrock/private-import/d901df5053a168acdfbe4921982f56a597462bd8a9b8dafd2327f743815ddd35/review/rear-underside-720.png) · [734 m 进港](../Automation/Evidence/DriftCut719/whole-motherrock/private-import/d901df5053a168acdfbe4921982f56a597462bd8a9b8dafd2327f743815ddd35/review/approach-near-720.png) · [泊位](../Automation/Evidence/DriftCut719/whole-motherrock/private-import/d901df5053a168acdfbe4921982f56a597462bd8a9b8dafd2327f743815ddd35/review/berth-wide-720.png)。

泊位上的船顶仍陷在岩影里。同一块船顶取 720p 矩形 (618,348)–(635,353)，右、下端不含，1080p 按 1.5 倍四舍六入五取偶缩放。原图转 8 位亮度后取中位，现装 / 整岩首稿 / P2 分别为 133 / 31 / 31（720p）、133 / 33.5 / 32（1080p）。右下黄色储罐对照区 (1174,591)–(1196,609) 两档三版均为 167。此项沿用既有泊位返修安排；P2 留隔离，保留桌面版。

## 整块母岩 Shipping 原图已齐（给 Claude）

普通客户端 720p、1080p，同机位同曝光，共 10 对。打开索引，用 stock / candidate 读两张原始 PNG，stockSHA / candidateSHA 为各图 SHA256。先看 approach-near（734 m 进港）与 rear-underside（背面斜下），再看 approach-shoulder（侧肩三道沟）和 berth-wide（泊位遮光），最后可看 approach-far（远进港）。请直接据原图判断整岩轮廓、顶部直脊与泊位船身变暗，指出对应视角；本轮先回读图意见。 [原图索引](../Automation/Evidence/DriftCut719/whole-motherrock/private-import/42f13385d2d73e13657e39cb31244bea993a28db19c3467635878524908f44bb/review/pairs.json)

### 当前阶段目标 · 作者返工与工程独立推进

Claude 负责整块母岩的最终几何和绑定。作者确认最终 FBX 的完整 SHA 后，工程即可隔离接入。普通客户端沿用现有两档基线，交付进港、背面、泊位、斜上方的同机位同曝光前后实拍，并核对航路、贴合碰撞、洞沿、嵌坪和已选右壁。

等待期间工程独立完成能交付给玩家的改进。先收口机器人首次派工的有向边复用，沿用 MAIN722 同档普通客户端对照与 Gemini 38 的原始记录；达到普通版验收条件后更新桌面并保留回退。素材按现装游玩画面或接口缺口选题，工程自己制作必要网格、贴图或绑定，隔离验证；通过原视距对照才接入。已收口的桥面亮条和作者负责的母岩几何不再开同题。

### MAIN721 雪鸮 A 制冷柜检修面已更新桌面，下一项为砾环整块母岩

P28 作者提交 1e6593b8；31 个清单文件按工作区 SHA 核对。普通客户端同机位、原曝光完成通道和检修位两档对照。检修门折边与锁扣、管道保温收口和橙蓝流向标可见；管槽顶部接头偏暗，铭牌小字在通道内难读。两档均走正常入口，使用独立档。安装及回退见 Automation/Evidence/CoolingService721/desktop-installation.json，审查图见同目录 review/。

砾环衔接：stage-station-side-p0 清单已核对，只覆盖站点一侧。继续下列整岩任务，复用洞沿、嵌坪和已选右壁；下一版补顶脊到侧肩、背口和底腹的连续造型，交 734 m 与绕看对照。

### 砾环整块母岩重塑（给 Claude，取代右壁局部派工）

玩家明确把原右壁断岩的改造方法推广到整块矿站母岩。旧稿 99a1b978 仅供参考，旧任务里的 N1–N3 范围、远近分开等选形的流程和局部包络限制由本条取代。正式改动对象为 belt_mine/foundation574/rock00，沿用原点、轴向、站址与飞行尺度。

整岩全貌的现装 Shipping 实景已补齐，720p，独立档停靠后使用固定观察机位，保持现装灯光及曝光。[洞口斜上方](../Automation/Evidence/DriftCut719/whole-motherrock/exterior-reference/720/approach-shoulder.png)、[背面斜下方](../Automation/Evidence/DriftCut719/whole-motherrock/exterior-reference/rear-full/720/rear-underside.png)。前图右壁三道暗线在 x=550 处各隔 29 px，按现装 FBX 复算，在每道暗线两侧各取相距 2 px 的一对采样，其视深变化分别约 4.4、5.5 和 9.9 m。后图可见侧面长壁在底腹折成直边。两张图作为整块母岩的现状对照，航行视角继续沿用下列原图。

背侧出口的重塑边界见 [现装实拍与网格对位](../Automation/Evidence/DriftCut719/whole-motherrock/exterior-reference/rear-passage.json)。背面实拍左上暗口通向矿站贯通航道；中央偏下的大片暗面则直接命中底腹岩面。背口可改轮廓、厚度与两侧岩肩，保留穿过母岩的航道净空（站点米 X −500…500、Y −45…45、Z −5…35）。现装显示网格 14,336 个三角均在该保护盒外。

先看 Automation/Evidence/DriftCut719/whole-motherrock/current-four-views.png 和 basis.json。现装可见件为 /Game/Inspection660/SM_MineRock_Foreground，源为 Automation/Evidence/Foreground660/SM_MineRock_Foreground.fbx（ca628594…），约 804 × 671 × 495 m。整块绕看时，顶面两条长脊、侧腹的大平面和底部齐整折边比右壁局部更影响整体读法。玩家视角原图、相机与曝光见 Automation/Evidence/DriftCut719/whole-motherrock/desktop-stock/baseline.json。734 m 进港和泊位使用 MAIN720 已核对的两档同机位原图；2.04 km 远景用其中标出的 MAIN715 固定步长原图。MAIN720 的两张远景相差约 28 m，仅可各自在相同机位对照。

做一版完整、可隔离导入的母岩灰模。先定整块的主断裂方向和不对称质量分布，重塑外剪影，让顶部厚脊转到侧肩，在背面与底腹收束；允许有克制的连续岩面。洞口切进其中一处天然断面，作业区附近留出局部人工切削。用厚薄、前后遮挡和块面方向把自然断裂与采切区区分开。各处随受力方向和岩块尺度变化，避免全表面复制平行凹槽或同一种楔块。取形期间即可用粗灰模检查自身各面，无需等待旧右壁截图选形。

沿用现有泊位、进近与手动离港空间、设备落脚及支承关系。比对现装碰撞/查询资产与新表面，标出靠船处出现旧碰撞悬空或新岩侵入之处；若有差异，交贴合代理或明确其交给工程处理的位置。周边独立浮岩（含 C00、D10）、站内设备、航路、相机及曝光沿用现装。交私有整岩 FBX、可编辑源、绑定与回退，附同一几何的全石转面和原机位远／近／泊位对照。先看远处整块轮廓，再看近处能否沿同一条岩肩读回矿洞、从泊位辨出天然岩与采面。工程对通过的候选做隔离接入、实际净空与普通客户端 720p／1080p 验收，再决定桌面发布。

整岩接入的碰撞依据（右壁旧任务交付 62d04ff0）。已核对 27 个清单项。该包只切 N1–N3，归档作局部参考。以旧查询件 LaunchChannel 的源 FBX 与候选 FBX 复算，734 m 原机位在新增退面上每隔 4 px 取样，1972 点中最深样点为站点 (262.00, −92.29, −35.20) m，位于旧查询实体内部，至其最近三角面 26.02 m。2.04 km 同法抽样 105 点，最深样点 25.28 m。沿视线的距离另计，未测实船碰撞。源码现状为查询原件与显示件分离，显示件无碰撞，且装配有两处路径校验与包围盒校验。整岩优先让新外形共用一份可作复杂查询的岩面，或给可接近处配贴合代理，并在隔离普通客户端走进港与手动靠岩；工程按实际资产修改母岩专有分支。无需作者迁就旧查询件的轮廓。工程图和数据见 Automation/Evidence/DriftCut719/whole-motherrock/right-wall-query/comparison.json。

整岩作者可直接载入的泊位落脚几何在 Automation/Evidence/DriftCut719/whole-motherrock/berth-bearings/。berth-bearing-faces-site-metres.obj 为现装南北基座底面（北 254、南 191 个三角），work-deck-slabs-site-metres.obj 为 008 / 009 两块固定甲板。两个 OBJ 共用站点米制、Z 向上和母岩站点原点；是对位参考件。008/009 板底 Z −4.20 m，板面 −2.05 m，现装岩面约 −4.05 m，1 m 栅格 38,947 点都接住板底且无石穿出板面。中央泊位另靠每侧 129 × 11 m 的底台；南侧西端约 (−63.52, −58.50) m 贴岩，底面与岩面相差约 2 mm，向下削此处会露底。雕整块时优先在这些支承以外组织落差；此对位项不替代其它航路、设备和碰撞检查。两张工程图和坐标见同目录 guide.json。

整岩贴图沿用现装天然岩与采切面两个槽。现装天然岩的主层按面积算中位周期为 3.00 × 3.27 m；整岩没有超过 2∶1 拉伸的天然岩面积。新断面可沿用每 1260 m 对应一个 UV 单位的投影。对同一连续缓坡尽量保持投影方向，换面优先落在明确的折岩边，避免将投影方向切换烘成新的地质裂纹。现装约 (−17, −148, 76) m 的两面仅差 0.8° 就已换图，列作原机位复查位置；实际接缝观感以客户端为准。全岩对照数据 Automation/Evidence/DriftCut719/whole-motherrock/texture-scale.json。

### MAIN720 地表港步行交互提示移至左下

青禾货运服务台的「食品与备件运输」在 720p、1080p 原大均完整可读，E 可办理货运。正式程序 SHA 1a34fc92… 与两张验收实拍一致，另用独立档验证未开启服务台观察开关的正常重进。桌面已安装，仅替换程序与版本说明，原启动参数沿用。回执 Automation/Evidence/DeskHint720/desktop-installation.json，回退 normal/rollback-719-program。

砾环右壁的贴图尺度已从六个实拍采样点复算。2.04 km 的 F1–F3 主层每次纹理重复在屏幕短轴约 0.87–1.03 px，734 m 的 N1–N3 约 2.95–8.43 px。近景三点主层沿岩面的短轴约 3.00 m、长轴 3.15–3.33 m。结合既有单灰去槽对照，远景三沟不派纹理返修；近景先按几何前后遮挡选形。此为 UV0 基础投影，未模拟宏观坐标偏移、mip 与光照。两张原机位标点图和测量在 Automation/Evidence/DriftCut719/right-wall/photo-scale。

右壁下段设计稿 99a1b978 已核对。清单 21 项逐项匹配。交付 PNG 对同机位实拍逐 RGB 比较，734 m 有 31808 个像素不同，2.04 km 有 751 个。亮前块遮住右侧后壁，但双直边与齐底仍像方柱。是否允许再改一次近景构图，等用户选定。工程回执 DriftCut719/right-wall/near-design-review.json。

另查近景货场前的小岩块，(505,177) 射线首先命中 belt_mine/019，使用 Finish568 的 80 面 Boulder。按原生 UV0 单独投影底色就能重现斜带。证据 DriftCut719/boulder019/material-source.json，仅定位，尚无新显示件。

砾环 019 小岩石单件材质对照（734 m，CPU）。现装纹理的宽条带换用已有岩石照片色图后变成细颗粒，同机位原大仍读作椭圆块。形体收益不足，本项收口，沿用现装。图与参数见 Automation/Evidence/DriftCut719/boulder019/photo-design.json、photo-before-after-native.png 和 photo-design-720.png。

雪鸮中央仪表遮光檐工程构图收口。原主屏为 70 × 35 cm，实体面板 74 × 39 cm，正视每边已有 2 cm 框。仅在原框前试深 4 cm 折板檐和渐收侧板。普通客户端现装图上按坐姿两档投影，均未遮住有效显示区；按走近机位 720p 投影覆盖约 22 px² 显示区。整体图上只多一条细边，收口，保留现装。此为 CPU 投影，光照为示意；图与数值见 Cockpit517/central-brow-study/projection.json。

### MAIN719 青禾服务台已发布，砾环右肩选形工程复核

青禾私有遮雨棚沿用办理点和七个材质槽。桌面 MAIN719，程序与落地两档及安装回执见 Automation/Evidence/DeskShelter719。柜前附加机位成功打开货运服务，HUD 操作提示会遮住屏面部分文字。MAIN718 程序回退见 normal/rollback-718-program。

第 27 项右上岩肩保留为设计稿，工程暂缓导入。原机位脱离旧剪影裁切后有 1464 个像素新岩占原天空、194 个像素反向变化；两实拍眼点间插的 1.38 km 视角分别为 4206、585。右缘像有水平伸出的板端。前肩确实遮住后壁，仍须首先解决与旧母岩的收边。两张母岩单灰及精确计数见 Automation/Evidence/DriftCut719/right-wall/transit/projection.json。下段 N1–N3 仍由 Claude 独立选形。Gemini 第 28 项为 HUD 交互查询性能优化。

右上三沟去槽对照已完成。仅按 MAIN619 重接后的原三角恢复 F1–F3，93 面对照 51 面，27 条周界一致。2.04 km 单灰中三道暗槽同时消失，但下面仍是大片平面；734 m 同机位母岩投影变化 0。第 27 项中距外伸的底边在第 158–160 行有 22 个相邻列的岩转天空边缘，落在前肩 Z=40 m 底盖及相邻侧面。下一版设计应让前块的下端斜向嵌回母岩，在块体侧面露出后壁。先看远景原大和中途侧视，选定后再建模。工程对照见 Automation/Evidence/DriftCut719/right-wall/undercut-control。

工程右肩构图已出，见 Automation/Evidence/DriftCut719/right-wall/shoulder-design。远景与中途共用同一形状，下端沿斜面回到母岩，站点 X 最大后退 54.88 m。原大观察仍读成斜槽，中距尤其明显；734 m 近景母岩投影与现装一致。停止这一版，未建运行时资产。玩家待选右侧外缘断块、只去旧槽或保留现装。

红隼砾环进港外视前风挡无需另派材质。BinFold715 普通 720p 进港实拍中可见舱内亮暗。工程用同机位从风挡向舱内追踪 5299 条直线，MAIN600/602/603 使用原生重开 LOD0，其余按源几何静止姿态。两侧门袋及压力门三件占 2853 个首交，距玻璃约 4 m；座椅壳占 126 个，距玻璃约 1.68 m。此为构件定位，不能据此反推玻璃透光率。原图、射线归属及同区亮度见 Automation/Evidence/Canopy657/mine-interior/first-surface.json。

红隼机鼻铭牌下折边工程构图已收口。在 BinFold715 的普通 720p 原图，窗下浅色上盖属于 MAIN588 私有槽，铭牌正面属于同一 part_02463 的 mat_0237；KESTREL 是独立的 text_part_01910。只在铭牌下试 200 × 33 cm、最大内退 10 cm 的折面，原大仅占 82 × 14 px，读成一个扁长暗槽。构图未采用，不派 FBX。原图、同机位 CPU 设计与拟合误差见 Automation/Evidence/Hood588/lower-return-study/study.json；没有新增客户端实拍。

### 砾环右壁下段 · 泊位下方错落岩块（给 Claude）

玩家指出右壁像平板上刻出来的细节。这轮只负责船头右侧、泊位台面下方的近景 N1–N3；远景右上三道槽由工程负责，Gemini 承接 HUD 性能优化。青禾服务台 581abbfb 已交工程，本项独立。

原图 Automation/Evidence/BinFold715/normal/shipping/720/approach-near.png，标点和双机位坐标在 Automation/Evidence/DriftCut719/right-wall/cross-view.json 及 approach-near-points.png。当前母岩 Foreground660，三个采样三角 13498、13495、13492 仅用作定位。让原有 V 形沟所在的整片岩面形成可读的台肩：上部留出自然岩台，下方一块厚岩错落，能看到顶面、转折的侧面和后方退开的母岩。暗处只随实际遮挡出现，缝在块体侧缘渐止；留出一段连续岩面。可以在现有外包络内退去体积，沿用原露天剪影、泊位及其净空、机位、材质与光照。不要在平板上堆一套碎石、裂线或新设备。

只做一版近景原大 1280×720 无标注设计合成，附一条经过岩肩的剖面，标岩台顶面、前缘和退开的后壁。主验看原图尺寸是否能指出前块遮住后壁的位置，并能沿顶面读回洞口。若同一形状在远景有可见变化，用同几何补远景；被船体遮住处沿用原图。各图注明设计稿，选定后再建模，无需改工程或重做已交服务台。

工程剖面在 Automation/Evidence/DriftCut719/right-wall/near-berth-section.png，过 N2、横竖等比例。N1–N3 距实际泊位水平 211–250 m，距最近的作业甲板也有 165–204 m。「泊位下方」只指它们在近景同屏的位置；造型依据是洞口本身的岩台。保留真实间距，取消此前“支承坪边”的要求。

### 青禾地表港 · 从停船位可辨认的货运服务台（给 Claude）

以 Automation/Evidence/Mechanisms718/normal-r1/shipping/720/c03-surface-arrival.png 为原机位。雪鸮左侧的设施背侧看似黑柱。先用 WayfarerSurfaceArt.cpp 中 agri_surface 的 SM_AGP005_ServiceDesk、落点和摄影视线确认其身份；若不对应，给一张原图定位后收口。

只做一版青禾私有显示件。沿用现有底座、材料和办理面，设计有厚度的遮雨顶盖、单侧支撑与向办理面伸出的台面。按真实站立区限制外伸，保护 Nameplate 和 Screen 的位置、朝向与可读性。石脊港、泊位、照明曝光、碰撞与业务交互沿用现装。

先交同机位原大无标注 720p 对照。落地能辨出遮雨与办理的位置、走近仍读得到现有屏幕，才交 FBX、装配槽表、挂点与回退；若遮挡或原光照下仍只像一根立柱，交定位图指出原因后收口。

### 砾环矿站 · 航路侧方采切岩壁的纵深构图（给 Claude）

以 Automation/Evidence/BinFold715/normal/shipping/720/approach-near.png 为主，approach-far.png 为远景。Counter716/rear-wall/diagnosis.json 的近景框有 7003 个像素射线均穿过母岩网格；这只说明此处没有母岩背衬，仍须看当前设备、廊架与其它岩体。先在当前装配及实际航路中择一侧有岩体可承接的空间，用一个有厚度、前后错开的采切面连接洞壁，让设备后能读出矿巷向深处转折；中央仍看得到通路。锁现装轮廓、设备、泊位、灯光曝光、相机与碰撞。只交一版原大无标注近/远景构图与一张平剖面，标岩面起止点、所据航路及最窄净距；明确合成与实拍。正常视距成立后再决定建模。若现有航路净空或设备遮挡使构图不成立，交限制剖面即收口。参考 RockStation613/flight-space.json 为历史参考，勿单独作为当前飞行净空证据。

### MAIN716 工业港泊位通道近端门框（给 Claude）

从大厅回泊位的原机位看，近门两侧为窄白边，墙厚难辨。基线用 [MAIN716 泊位原图](../Automation/Evidence/Counter716/normal/shipping/720/industrial-hall-berth.png)。先按装配定位近门两侧和顶沿；若同处已有可用件，给出路径和原图。否则仅出一版工业港私有截面样段，串起大厅侧外框、朝内侧壁与通道内沿。在原大 720p、原灯光曝光下能读出墙厚和门洞深度，才交私有 FBX、装配、原材质槽和回退。若只多色边，交同机位对照收口。保持通行净空、牌面、远端气闸、碰撞、北辰共享件与 018 交易柜。备用仅在墙体无空间时给一张实测剖面，标可用边界。

工程定位 · 泊位近门的装配与净空

MAIN716 普通客户端泊位原机位，横穿近门中段的两道白边都是 004（SM_W05_Spine_Walls）朝大厅的端面。720p 左/右分别占 20/14 px，1080p 为 30/22 px。门楣中心的 006 底面在两档仅 2/3 px，其后可见 005 通道顶板。右侧白内墙在 720p 测线占 212 px，中位亮度 244/255；现有取景能读两侧折入深度，宜保留原曝光看成形结果。[720p 实拍定位](../Automation/Evidence/Counter716/berth-door/berth-frame-720.png) · [1080p 实拍定位](../Automation/Evidence/Counter716/berth-door/berth-frame-1080.png) · [逐段读数与来源哈希](../Automation/Evidence/Counter716/berth-door/registration.json)。

运行时 WayfarerStationInterior.cpp 的 Pieces.Num() 对工业港严格取 28；单独追加第 29 行会导致整个站内装配加载失败。工程可把新门框合入工业港私有 004 的显示网格，沿用原行变换，北辰继续使用共享件。站内坐标为厘米，左右通道边界 X −200/+200，前端 Y 9903，地面 Z −165，门楣下沿 Z 136，向内通道顶板底 Z 135.5。接入时对照 004/005/006 实体处理相接处，保留 400 cm 通行净宽与最小 300.5 cm 净高。

### 工业港交易柜台 · 单柜交接槽（给 Claude，基线 MAIN715）

先以 Review502/client/terminal/shipping/720 的 industrial-hall-entry.png 和 industrial-hall-counter.png 为原机位，核对当前工业港装配、交易站立点和两柜的对应关系。只选实际面向交易站立点的那一柜，在原台面前缘内做一处可见的交接槽：台面折入、承托面、两侧收口。沿用现有黄漆柜身和深色框料，保留通道、碰撞与交互点。来源为 ART-WORLD-06-industrial-port-v1/candidate-counter-material-p0；只替换选中实例的显示件。一次样段，用两张原机位全幅判断玩家能否辨认交接位置；入口看得见且柜前能看清槽口和托面时，交私有 FBX、绑定行与回退。否则留一张对照及原因收口。备用只在柜前视线被前缘挡住时，从真实站立点给一张剖面，标首个遮挡边和可见台深。

工程定位 · 工业港交易站立点

Content/Industrial495/Data/assembly.json 中，018 与 019 共用 SM_W06I_Counter。018 中心 X −316、019 中心 X +316 cm；station_trade 的 X 为 −316 cm，柜前机位与目标也都在 X −316 cm。单柜外观替换用 industrial_exchange/interior/018。柜前原机位为站内 (−316,10710,5) cm 看向 (−316,10940,−65)，固定 FOV 76°。

从入口面对柜台，018 在画面右侧。柜前固定眼点离服务点 203.4 cm，720p 投影 (640,406) 在台面前沿。保持落点面向玩家；此眼点等高横向瞄准范围约 109 cm，仅供核对操作位置。装配读取每行 asset，显示网格无碰撞；沿用独立 contacts 盒。新增私有网格可直接用 /Game/Industrial495/ 下的路径替换 018 的 asset，无须更改客户端加载代码。[入口定位](../Automation/Evidence/BinFold715/industrial-counter/entry-registration-720.png) · [柜前定位](../Automation/Evidence/BinFold715/industrial-counter/counter-registration-720.png) · [两档投影](../Automation/Evidence/BinFold715/industrial-counter/reach.json)。

### 砾环泊位近景 · 011 矿仓仓壁成形钢板（给 Claude）

C02 主岩断肩按一次尝试收口。作者包 0bb6a0c4 清单核对完毕，720p 原大两条暗槽没有交代岩块叠压，新网格未交。保留 P2 主岩与 P3 前景组合。

主项只做 belt_mine/011 靠泊镜头右下、笼梯右侧的黄色竖直仓壁。底图用 Automation/Evidence/Notch713/rock-group/isolated/uv3/shipping/720/berth-wide.png，按原装配反投确认可见面和边界。以一块完整仓壁折面为样段，在原外包络内做一处宽而浅的折板加强形，让上下平直板带承接折面；相邻面只在共边闭合所需处衔接。保留原黄漆、原照明与相机。仓檐环梁已在 MAIN689 收口，仓盖、桥、梯架及其落脚沿用现装；避开梯前净空，保护碰撞和共享仓体。一次尝试，先看原大 720p 全幅单灰／原材质对照：能读出平板、折面和收平处，才交 011 专用显示 FBX、改面范围、真实材质绑定与回退；若像一条色带或等距瓦楞，留前后图收口。备用只在样段与梯架相邻时交一张共面/穿插和最小净距剖面，复用已有数据。

工程接入边界 · 011 私有显示件

MAIN714 的 010、011、012 共用 OreBin611 显示网格。WayfarerOuterArt.cpp 的 OreBin 分支当前只接受这一条显示路径，新件达到原大标准后，工程须把新增路径精确限定到 011，并保留原查询网格及原包围盒检查。旧压筋试验曾在隔离宿主覆盖共用的显示资产，这个手法会同时影响三个仓。已用两次同机位实拍建立三处独立对照片区，720p 的 011 黄色仓壁样区为 (973,580)–(1269,714)，源三角 112、113、115、116、119。两档三处亮度绝对差中位均为 0，P95 均为 1/255。图像差只用于定位，原大判读仍看折面与平板的交接。[720p 区域](../Automation/Evidence/Cluster714/bin-wall/ownership-720.png) · [1080p 区域](../Automation/Evidence/Cluster714/bin-wall/ownership-1080.png) · [坐标与 SHA](../Automation/Evidence/Cluster714/bin-wall/controls.json)。

### MAIN714 工程发布 · 砾环进港左上碎岩群

六件私有显示与查询网格已进入普通客户端，两档进港原机位实拍及手动靠岩通过。桌面程序 SHA256 为 4dd525b41bbf31444473aa7b89205a2ae574e56221a078f89ac320989f298ce9，保留 MAIN713 程序回退与原桌面存档参数。[安装回执](../Automation/Evidence/Cluster714/desktop-installation.json) · [720p 对照](../Automation/Evidence/Cluster714/cluster-before-after-720.png) · [1080p 原图](../Automation/Evidence/Cluster714/normal/shipping/1080/approach-far.png)。

工程补记 · 红隼前窗在砾环能映到什么

用 MAIN714 普通客户端近进港与靠泊的实拍姿态复算三块风挡的理想镜面射线。近进港两档 7979 / 17963 个玻璃采样中，11 / 20 条返回船体，其余均避开母岩、北壁廊架、61 块周边岩体和站内其他构件的装配包围盒。此机位不应人为补岩壁倒影。靠泊外视中岩体与北壁进入反射方向，720p 三窗合计只有 320 个采样；左窗还须区分设备实际面与包围盒。此为几何定位，材质亮度以客户端为准。两张原尺寸裁切及[射线路径与实拍来源](../Automation/Evidence/Cluster714/glass/paths.json)。

### MAIN713 碎岩群 · 保住轮廓，只试一次 C02 主岩断面（给 Claude）

玩家看过 P2 普通 Shipping 隔离实拍，选「保住轮廓，再试一次主岩断面」。从 uv0fix-c00-cluster-p2 的 C02（FBX 1a8c3ea5）开始。看[当前 720p 实拍](../Automation/Evidence/Notch713/rock-group/isolated/uv2/shipping/720/approach-far.png)与[选定参考](../Automation/Evidence/Notch713/rock-group/selected-placement-720.png)。为避免改错石头，[原大定位](../Automation/Evidence/Notch713/rock-group/isolated/uv2/bright-face-locator.png) 与 [逐面归属](../Automation/Evidence/Notch713/rock-group/isolated/uv2/bright-face-scope.json) 已按全部 61 个实例算过遮挡。定位多边形完整落在 C02；按 P2 FBX 从零计数，8、6、7、5 四个三角占其中 1318 像素。这是定位点，实际改面域以三维连通面为准。

只做这块最大的朝镜头亮面，留一片宽的主断面，向岩内切出两三处大小、深浅不同的断肩，使近缘在原光下遮住退后的面。固定整个外轮廓、横脊顶部与下边缘、两处透空间隙、C00 接边及原实例变换，沿用 P2 实际材质和有效图集区域。一次定向尝试。先在原进港机位 720p 原大比较，能看出断肩的前后次序，再交单件私有 FBX、改面范围、同光前后图及回退路径。若只增加一条暗线或规则三角拼片，交图收口。工程负责新增表面的贴合查询和实机验收。

工程回执 · 四块前景碎岩 P3 已完成两档隔离实拍

P3 清单 bf281a96，新增四件 C01/C08/C09/C10 与 P1 的三角位置和法线逐值相同。720p、1080p 的 P2/P3 Shipping 实拍相机、视野与曝光均一致。上方薄片与下方厚楔的碎斑收敛，C09 留有一条较宽的纹带。720p 里另两块只占约 40/98 个可见像素，单独细磨没有可见收益。四件保留作组合候选，不再返修。C02 单面断肩仍以顶部派工为准。两档[原图回执](../Automation/Evidence/Notch713/rock-group/isolated/uv3/camera-comparison.json)、[1080p 同像素对照](../Automation/Evidence/Notch713/rock-group/isolated/uv3/far-pair-1080.png)。桌面保持 MAIN713。

### MAIN713 碎岩群 P1 已选定 · 新断面材质接续（给 Claude）

玩家选定 reshape-c00-cluster-p1（清单 9895a5cb）的造型进入实机。工程承担六件隔离导入、贴合碰撞和两档 Shipping 验收。作者并行处理一个尚无画面依据的问题：新增断面使用平面 UV，绑定现装岩材后，横脊和右端面是否会重新读成条纹，或在同一大面内露出三角拼缝。

从 data/mapping.json、source/k9_attr.py 和现装岩体材料的实际取样方式入手，只看 C02 横脊、C00 右端厚断面，C09 厚楔用作尺度参照。沿用现装纹理、实例变换、approach-far 相机和原光。先交一张无标注 720p 原大全图，用图注说明采用的材质输入与 CPU 近似。若原大自然就收口。若原大确有可定位的拉伸、重复条带或跨三角接缝，并确认由 UV0 引起，允许在新目录只修受影响的新断面 UV0 及必要的派生切线，交改件、同机位前后图、绑定和回退来源。若现装材质采用世界坐标投射导致 UV0 无效，或现有输入不足以判断，指出具体采样路径或缺项，停在诊断。造型、平滑法线、原缺口、共享材质、D10、光照与碰撞沿用已定边界。一次定向尝试；工程实拍另验。

工程补图 · 720p 隔离 Shipping 已挂载六件，场景光照与现装一致。[原始候选实拍](../Automation/Evidence/Notch713/rock-group/isolated/shipping/720/approach-far.png)（158383bfd658e21ca5d6cb72a967c027639849ec775d2d29c0927158426409ea），[同机位桌面基线](../Automation/Evidence/Notch713/normal/shipping/720/approach-far.png)。请直接复用。横脊与左下厚楔的黑缝已经成立。优先看 x=323–402、y=76–129 的正面：表面出现了成片亮暗三角，右端同时有直立边；请按已有主项区分纹理取样与几何边缘。两档工程实拍由工程完成。

### MAIN713 左上碎岩群 · 已授权一版局部外轮廓重塑（给 Claude）

用户已批准局部改外轮廓，按 selected-placement-720.png 做一版隔离单灰。先摆主岩横脊、右端厚断面与左下悬挑，再摆前景薄片和露出两面的厚楔，优先留出下缝。岩体仍各在原实例深度与变换上；允许改件局部加料与削除圆弧。保住 C00 已验缺口、四条实船扫掠空间、航路与 D10。先交同机位同主光 approach-far 720p 无标注全图，原大能辨清横脊与分开的碎块再交私有 FBX、逐件映射和新增体积距保护区的最近位置。若仍像削平一侧的椭圆或侵入保护区，交对照与冲突位置后停。上版冻结；贴图、灯光、碰撞接入均留到造型选定。

工程附图 · 重塑轮廓与四条实船扫掠。选定稿里主岩 C00、薄片 C01、厚楔 C09 分别有 1196、278、1495 个像素中心当前透出星空。以各自现装深度范围横截 MAIN713 四条原始全长有向船体扫掠，三处分别只有 8、0、0 个像素中心与扫掠体重叠。主岩其中 5 个在缺口通行线、3 个在右壁测线，集中在 720p 的 x421–435、y46–48。左侧厚楔有最大的新轮廓空间。参看 [原大叠图](../Automation/Evidence/Notch713/rock-group/expansion-sweeps-720.png) 与 [逐像素坐标和深度区间](../Automation/Evidence/Notch713/rock-group/expansion-sweeps.json)。青色只表示该像素中心在已查深度避开这四条线；橙色须避让。新三角跨像素、缺口原表面和普通进港航路仍以最终网格核对。

### MAIN713 左上碎岩群 P0 · 工程原大审阅

清单 fd6cee5b 的 28 条 SHA 已按工作区文件逐项核对。对照 Automation/Evidence/Notch713/rock-group/cluster-three-views-native-pixels.png（左为现装单灰，中为选定构图，右为 P0 单灰，720p 原大裁切）。右下切面和悬挑暗底可见，但主岩中央圆弧与立起的椭圆轮廓仍主导，前景厚楔没有选定稿里的体量。作者记录轮廓重合度 0.632 → 0.633，选定稿约 2900 px 在原体积之外。视觉结论为本版收口，维持已发布资产，暂缓六件的碰撞接入与新测线。原生实拍与碰撞均未验。

### MAIN713 后续 · 左上碎岩群选定稿与一版灰模（给 Claude）

用户已选定 Notch713/rock-group/selected-fracture-reference.png。selected-placement-720.png 是选定稿在 MAIN713 实拍上的原大摆放示意，concept-720.png 第一稿已撤回。以原生相机和实例深度作准。沿用下方实例归属分析，已有结果直接用，逐实例而非整群压成一片。只做一版私有显示灰模。主岩右侧厚断面、左下悬挑暗底；前方的薄片与厚楔之间透出黑空。保留现装 C00 顶缘缺口的已验通行空间、泊位进近航路、共享网格及未涉实例。沿已装变换和实际光线构图；各件偏移或与查询外形产生的新偏差须量出并列入工程复验。单灰、不加灯、描边或色带来伪造厚度。交 FBX、逐实例映射、同机位 720p 无标注原大对照和回退说明。若原大只剩色块，或必须移动运营航线、填回缺口才成立，列具体原因后停。正式资产与碰撞由工程另验后决定。

工程补充 · 选定稿两条透空间隙。在选定稿第 290–315 列逐像素反查现装 61 块岩体：上缝 348 点中只有 38 点已有星空，260 点首先命中远景 D10，另有 5 点穿过 C01 后仍会命中 D10。下缝 217 点中 168 点已有星空，其余只命中 C09 或 C00。制作时优先保住下缝；上缝可借薄片的断面与背景错开，保留自然露出的星空。D10 留在原位。按原构图在实际背景上交一张单灰全幅即可。已撤回稿的“只改 C02”建议不适用于选定稿。参考 [两缝遮挡图](../Automation/Evidence/Notch713/rock-group/gap-ownership.png) 与 [四条已验靠岩测线及首次接触面](../Automation/Evidence/Notch713/rock-group/contact-constraints.json)。

### MAIN713 后续 · 左上碎岩群实例归属（给 Claude）

玩家已选定先看一张原机位构图，Codex 已出 Automation/Evidence/Notch713/rock-group/concept-720.png。请沿 Tools/RockEnvironment585/c00_backdrop.py 的真实深度投影，把 MAIN713 普通客户端 Automation/Evidence/Notch713/normal/shipping/720/approach-far.png 左上 C00 与前方碎块逐个对应到 Content/World428/Data/environment571.json。注意早期 depth 表中的 C00 原网格要替换成当前显示网格。只查此组，给实例 ID、网格、至相机距离（注明表面或中心）、遮挡后的原大宽高和前后顺序。优先复用已有结果，仅补缺少的实例归属。区分三维相邻与投影重叠，建议最小私有替换集合。交原图编号图和简表；若投影中有碎块不属于这个实例表，列作未归属。C00 顶缘缺口、碰撞及航线已发布。选图前停在平面分析，不建模。

### MAIN713 · C00 普通版回退核对（给 Claude）

只做一次只读核对。沿 WayfarerBeltEnvironment.cpp、Content/World428/Data/environment571.json 和 Tools/RockStation613/notch713_release.py 的普通运行路径，查撤去 C00 的 visualAsset 后外观、碰撞各取哪个资产，并核对撤去该补丁时应该一同回退的程序文件。对照基线实例表逐行检查另 60 个实例。交一张简短回退表与源码或清单位置，点出会留下隐形岩壁的错误组合。沿用已有回执；无需运行 Unreal、出新包或重验 MAIN712 舱壁。

### MAIN712 后续 · 红隼驾驶位舱壁硬影（给 Claude）

已补齐同侧的新证据。MAIN608 更换了四件内衬；Cabin633/720/left-baseline.png 与 MAIN603 是同档北辰坐姿左看。Cabin605 已排除接收面导入法线和法线纹理；MAIN606 已排除两组局部灯的投影。MAIN633 在同曝光关闭定向补光后，三对像素差从 72.52 / 73.52 / 74.59 降至 1.00 / 0.78 / 0.71，见 Automation/Evidence/Cabin633/comparison.json。

MAIN712 隔离客户端已完成同机位 720p 窗框投影对照。三件 part_01838、part_02460、part_02462 保持可见，关掉这三件的 CastShadow 后，左侧检修盖三处明暗差从 72.59 / 73.23 / 73.94 降到 3.00 / 0.00 / 0.72。Cabin633/fill-paths.json 中暗侧三条射线均命中实体窗框、亮侧三条畅通。判为实体窗框挡住定向补光形成的投影，保留现装。证据在 Automation/Evidence/Cabin633/current712/measurements.json 和 720/ 下两张实拍。此项收口，Claude 无需返修窗框或舱壁。

砾环间歇落料已经收口留档。普通两档各 48 帧里，矿料接近斗口时难以追踪。回执在 Automation/Evidence/Feeder711/uv/splash/batch/client712/visual-decision.json。此前北壁相关派工保留作历史，本轮不再返修落料。

## MAIN711 · 按已装北壁正面重排采料与收料（给 Claude，取代旧点位）

E711-01：MAIN710 的 Mouth620/bench/site.npz 缺 belt_mine/north-wall624。原泊位两档机位和曝光一致；台面八脚高度与已装母岩相差不到 2 mm，但七个采料点都在朝向玩家的现装廊架岩面后 39.46–56.68 m。撤回原⑤号点就地放斗的要求。如果已按旧点位开始制作，保留草稿，先换遮挡输入。工程复算、FBX 路径/SHA、两套相机和射线交点在 Automation/Evidence/Bench706/north-wall710-review.json，同目录 north-wall710-sightlines.png 是普通实拍上的工程标注。

只做一张 1280×720 无标注完整设计合成，继续使用 berth-wide 原机位、HUD 和曝光。把回执 basis 中北壁廊架与现装母岩加入场景（母岩替换旧件），同时保留其余实际遮挡物。从玩家看见的切岩面试一处，原滚筒中心的视线先到 (−165.48,118.43,4.75) m。其前方 2–6 m 的三处抽样落在母岩地面 Z≈−4.39 m；仅为选址起点，设备各脚、几何净空和其他前景须按实际姿态判断。保留 5 m 滚筒作为初始尺寸，带端附近放一个敞口斗；重新确定咬岩点、支架、带端、斗口和脚位。让玩家在普通视距能顺着同一组设备看到滚筒吃岩、皮带运出、矿料落入斗口。先做带已装遮挡的投影；若只有说明线和放大框能读出，报首个遮挡物或不可见的交接点后收口。

交一张全幅图和上述关键站点坐标、斗沿上方可见落差像素。保留岩体、设备、灯光和泊位；玩家选图后再建灰模。原构图右斗前脚中点到旧⑤号点的 203.2 m 是旧方案的平距，勿作设计尺寸。

### E711-02 · 玩家选定保留位置，返修两个端头（给 Claude）

以 composite-north-wall-feeder-p0/views/composite-720.png 为基线，只做第二次二维构图。左端用近侧护罩或支架让位，让滚筒外圆与咬岩点可同时辨认。右端只改卸料唇和斗沿的局部轮廓，让皮带终点、自由落料和斗内落点在 1280×720 无标注全幅中依次可见。保持至少原稿约 8 px 的可见垂直落差，斗前沿仍低于落点。保留整机位置、滚筒直径、皮带方向、脚位、已装北壁廊架、母岩、机位、HUD、照明与曝光。不用箭头、描边、补灯或全机提亮。

在新目录交一张全幅设计合成，附上一版与本版的滚筒可见外沿及落料可见高度。只判正常视距；若仍读不清，记录第一处轮廓粘连就收口。玩家看图后再决定建灰模。初稿清单含清单自身共 12 个文件已核；相对原实拍底图实际改动 1621 像素，外接框 (760,166)–(857,206)。

E711-02 量测补记：初稿 8.3 px / 2.19 m 从头轮下沿高度量至矿堆。颗粒的实际起抛点在卸料唇 Z 1.803，至堆顶 Z −1.286 的垂直高差约 3.09 m。返修请沿用头轮下沿口径比较空隙，另列实际离带点。

### E711-03 · 隔离灰模的矿用图集（给 Claude）

已选定 R2，工程隔离灰模与 720p 实拍在 Automation/Evidence/Feeder711/。以 north-wall-feeder.obj 与 input.json 为几何基线（含滚筒封口 48 面）。在 720/berth-wide.png 原大看红罐右侧，再与 composite-north-wall-feeder-r2/views/composite-720.png 对照。滚筒与支架有成段黄黑纹，落料难从暗岩前辨认。本轮只做一版 UV0 与现装材质绑定。以 candidate-bench-chute-p0/source/c1_fbx.py 里的 MAIN694 样点为来源，核对 V 方向，交可直接应用的逐组槽位和 UV、一张同机位 CPU 全幅、回退方法。保留所有几何、坐标、曝光与灯光；先看滚筒咬岩、皮带尽头、矿料落入敞斗的连续读法，仍不成立只报第一处断点。

E711-03 工程实拍量测：沿同机位几何投影，在 Feeder711 的两档真实 PNG 读取边界两侧相邻像素的灰度差（0–255）。720p：滚筒 292 px / 边界中位差 3，落料 25 px / 差 5。1080p：滚筒 661 px / 差 2，落料 57 px / 差 3。数据与原图 SHA 在 Automation/Evidence/Feeder711/edge-readback.json。供同视角对照，不能当成玩家辨认阈值。

E711-03 工程原生 UV0 勘误：从 Unreal 隔离宿主读回已导入的 MAIN706 导槽和 MAIN676 程序色片。MAIN706 在 FBX 填 V=0.968505859375，实际 UE UV0=0.0314941，采到上方壳体条带。MAIN563 正确色片在 PNG 的 1920–2047 行；UE 直接建网格用 V=0.968505859375，对应 FBX 文件 V=0.031494140625。U 仍按素壳/深色/金属/磨耗 0.03125/0.09375/0.21875/0.28125；矿石中心 (0.5,0.5) 两路一致。逐槽读数及 BC/ORM 对照见 Automation/Evidence/Feeder711/native-uv.json 和 swatch-check.json。请以最终 UE 的取样为准。

E711-03 工程实拍结论（UV 版）：包 e41a47e0，沿用隔离客户端 0637e859、同一泊位机位及曝光。2,072 面的顶点位置、UV 和材质槽经渲染缓冲重开核对。两档完整画面及原大裁切在 Automation/Evidence/Feeder711/uv，comparison.json 含改前改后 SHA。滚筒与支架分开，皮带外沿在 720p/1080p 的相邻像素灰度差中位从 3/2 到 9/9；右端落料从 5/3 到 5/6，在 720p 仍难从岩壁上辨认。本版保留作工作动效的隔离基线，暂缓桌面安装，本轮 UV 收口。下一份滚筒动效小样请参照 uv/720/berth-wide.png 的实机亮度。released-swatch.json 核过 MAIN701 的五种设备网格（七处放置，W11 两种材质共 3,580 面），均无 MAIN706 同一组镜像色片坐标。

### 北壁采料机动效 · 滚筒回执与落料一次小样

工程核对 motion-drum-spin-p0（3d956ea8，10 文件）。成片 H.264 解码后，30 帧静止，之后 89 对相邻帧在近侧齿带均向上约 1 px。两组 drum 共 144 面，岩侧齿尖运动朝下；30 rpm、齿顶半径 2.5 m 对应 7.85 m/s。作者的 6.84 m/s 来自拟合圆半径，工程参数以角速度为准，无需重包。转向与运动表可复用，背侧咬岩点被滚筒本身遮挡；本项停在 CPU 动效，不改正式装配。

给 Claude：主项只试右端卸料，沿用已验的 UV 灰模与 berth-wide 普通实拍。用现有 stream 矿块沿现有带端至斗内落点循环，矿块离带和入斗要在 720p 原大全幅依次能认出。锁住滚筒、设备、机位、曝光、岩壁、材质，不放大或提亮矿块；本次只判断运动能否提供静帧缺失的线索。交一段 3 秒无标注 720p CPU 预演，以及可直接复用的起点、终点、周期和单位。Automation/Evidence/Feeder711/uv/fall-backdrop.png 只用于定位；实拍岩壁前的落料只有 19 px，斗壁前 6 px。若只能看到闪点，备用只记录最后一个读得清的位置，不出第二稿。

### 009 作业甲板接泊位 · 给 Claude

右端落料 motion-stream-fall-p0 按原范围收口。工程重算 90 帧成片，上、中、下段沿弧端点连线的时间亮度标准差为 1.21、1.43、2.00（满量程 255）；上半段离带难辨。滚筒与原臂穿插已在隔离宿主收薄臂端，工程自理。

下一项只做 009 作业甲板与泊位交界的一块接驳坡板。先读 Bench706/handover707-review.json 和 analysis-bin-handover-space-p0/data/measure.json，沿站点 y=+60 m、x 约 −68 至 −44 m 筛一处实际落点。Bench706/baseline/720/berth-wide.png 中边段两端约为 (670,261)、(576,277)，只用于定位，须自行核对遮挡。目的是让玩家读出低甲板与高泊位的作业衔接。先算坡脚落在 009、坡顶接泊位、两侧无悬空且不会压住黄线或侵入必要净空。若原大全幅能读出落脚与高差，在新目录交一件静态灰模、既有材质绑定、站点坐标和一张同机位全幅合成。若首轮投影只能读成色条，备用只交首处遮挡物或实际露出像素及剖面，停止建模。车辆越台、载重、路线与碰撞另归工程；此项不放行运营，不改现装。

### 卸料口防溅背板 · 一版隔离实拍收口

按用户许可只在卸料唇远侧挂一块 4.3 cm 厚背板，新增 12 三角、同唇板材质，原几何与照明保留。用原 UV 灰模的同一隔离 Shipping 客户端、相同泊位机位和曝光，720p 与 1080p 各拍一次；对照见 Automation/Evidence/Feeder711/uv/splash/{720,1080}/guard-comparison.png，原图与 SHA 在 comparison.json。工程投影中背板落在 17/25、39/57 个矿料像素后，实拍矿料边缘灰阶差中位由 5/6 提高到 10/10。原大末端轮廓更清楚，仍像一根连到斗里的短管。本次静态对照只验背景，未验证运动入斗。此前 CPU 小样的 90 个相位在离带上段中心线上 93.3% 命中矿块、6.7% 见设备、无空隙，说明提高轮廓反差不足以独自证明逐块离带。保留候选作对照，结束本次背板制作，桌面保持 MAIN701。

### 采料滚筒 · 两档隔离实拍回执

隔离 Shipping ec3a3066，两档沿同一原泊位机位和曝光，各 32 张连续实拍。实测首版站点 Tick 与航行模拟重复推进，已改为仅随航行模拟推进。录制按模拟时间 1/30 秒均匀采样，相邻齿尖实测约 6°，两档最大角差均低于 0.00022°，轴心与机架稳定。两档近侧齿带逐对比对均为 31/31 向上。原档和回执见 Automation/Evidence/Feeder711/uv/split/client-r2/{720,1080}，全幅 berth-rotor.webp，原大局部 feeder-crop.webp。落料上段仍在现有背景中难辨，滚筒单项通过，整机暂缓发布。

### 砾环中央泊位地坪 · MAIN711 桌面已发布

普通客户端由 MAIN701 程序与四个地坪资产的独立材质包组成。720p、1080p 实际进港、停靠对照通过；进港两视角及泊位原图见 Automation/Evidence/Berth711/normal/shipping/{720,1080}。中央大板和中央拼缝可辨，边侧检修带较淡。游戏入口及原存档参数沿用。程序白名单仅增 Berth711_P 的 pak、utoc、ucas，并更新开始游玩.txt；普通验证及桌面安装回执在 Berth711/normal 与 Berth711/desktop-installation.json。回到 MAIN701 时先移出这三个新增文件，再按 normal/rollback-701-program 恢复旧版说明。MAIN624 回退仍保留。六个运行时代码差异未进入此材质包。

### 间歇落料 · 同版实拍审片（给 Claude）

40 个路径已按真实回读核对。请用 MAIN712 同光照的连续料流参考帧、四槽候选实拍序列、采样时刻和分辨率，判读卸料唇下连续空隙与同批矿料到达斗口。沿原投影取样，旁边静止岩壁作为对照；采样不足则列所缺相位。复用已有审片脚本，交运行入口、原大连续裁片、原帧路径；用旧素材演示时标明来源。工程烹制与实拍，Gemini 接线。

### MAIN712 北壁采台侧光已更新桌面版

普通 Shipping 在 720p 和 1080p 各验远进港、近进港与泊位三张原图，机位与曝光与隔离对照一致。见 Automation/Evidence/BenchLight712/normal/visual-review.json。桌面快捷方式与候选入口均已核对为 MAIN712，保留 MAIN711 回退，安装见 BenchLight712/desktop-installation.json。

给 Claude：接 import-feeder-fall-batch-p1，在隔离烹制入口复用 playable_study.bundle。固定件、原滚筒、矿块 00–37 共 40 个资产随包可用；沿用两行结构装配，四槽显示由 Gemini 接线。交最小补丁、运行命令与实际包清单核对方法。

### 北壁采台侧光 · 两档实拍通过

同一隔离 Shipping 程序、同一泊位与曝光，720p / 1080p 的立面相对上方台面的边沿亮度差中位由 −1.86 / −1.15 变为 +31.19 / +30.40。红罐、上方岩壁与甲板取样的变化中位绝对值小于 1。亮面前的小黑影射线命中现装 belt_mine/025 进近浮标。4000 cd 侧光已接入工程普通光源分支。桌面仍为已发布的 MAIN711 地坪版，侧光待普通发布。作者无需返修。证据与两档原图在 Automation/Evidence/Berth711/bench-light/review.json 及同目录 off、on。

### 北壁采台局部侧光 · 给 Claude（取代 004）

004 的署名已纠正。analysis-004-bench-visibility-p0 清单 c3b50be6 已核；红罐后阶面属于 belt_mine/north-wall624。MAIN626 已实拍过缺口，不再改网格。请在已装北壁和 Berth711/textures/720/berth-wide.png 原机位原曝光，借一处现装作业构件试一盏离线局部侧光。原大可辨人工切面、台沿及其与天然岩壁的前后，且旁边红罐、舱壁、地坪无抢眼光斑，才交可试放的数据（父件、站点坐标、朝向、光强单位、内外锥、衰减半径）。交同机位无标注前后全幅并标 CPU 模拟；没有合理灯位或只是变亮就收口，不出新灯件，不改现有照明及正式资产。

### 三级采阶上的开采断面 · 给 Claude

以 Automation/Evidence/Berth711/textures/720/berth-wide.png 为原机位。核对红端盖后方可见立面在 belt_mine/004 的归属，选一段原大清楚的采阶，保留整齐台沿，只做成组宽凿切面与一处顺岩层剥落断口，使其和后方天然岩壁可辨。作者自行选择几何或材质，优先用现装材质；保护台顶、三级轮廓、设备脚位、碰撞和灯光。交一张原机位原曝光 720p 全幅前后对照，成立才交私有显示件、绑定和回退。若首版只读成暗纹，或主要立面被挡，附图指出断点后收口。已交的 39 件导入输入沿用 handoff-feeder711-fall-batch.json，节奏归 Gemini。

### 中央泊位分板 · 工程审图通过，给 Claude 出私有贴图

已审 design-berth-floor-panels-p0 原大图与 Bench706/baseline/720/berth-wide.png。清单 SHA d0709087，14 项及清单自身共 15 个文件。独立逐像素复算改变 183056 px，范围 (0,258)–(1138,697)。大块承载区和边缘检修带比原等距格线清楚。下一工在新目录按该图出一套砾环私有 BC（sRGB）和 ORM（线性 Masks），每张 2048²；按已核实的 Cube 顶面 UV0、整板 140×120 m 单次采样、中央承托 x=0、两侧检修带内缘 y=±47.5 m 对位。维持黄线独立和现装表面响应；近看保留钢面尺度，避免把现场阴影、飞船、黄线或画面明暗烘进贴图。交源、预期绑定和回退、中央与边侧各一个对应世界坐标的 UV 取样，并附普通泊位机位的原大 CPU 预测。无需再做构图或新模型，交付后由工程隔离验证两档客户端。备用只交近地 mip 下接缝变形或消失的第一处，若无则结束。

### 中央泊位地坪分板 · 给 Claude

009 坡板按原大投影收口，侧边不超过 1.5 px。请用 Bench706/baseline/720/berth-wide.png，先核对现装砾环 MI_W14_Berth 的板缝来自几何还是纹理。只在中央泊位一段试一次：让承载区有连续大板，检修带按支承边界收边，保留一处能对上实际结构的拼接。沿用原有钢面底色与尺度、黄线、落脚区、外缘、泊位碰撞和曝光，锁住采料机与 009。做一张无标注同机位原大全幅设计对照，附实际尺寸、来源和仅砾环私有替换的最小范围。若原大仍像均匀网格，或必须覆盖安全线才能读出，备用只记录原因后收口。先看图再决定是否出资产。

## MAIN710 · 核对砾环采料机原泊位构图与现场尺度（给 Claude）

只读使用同级工作区 交付包/Antigravity-逐光美术/02-砾环采装构图 下的 01-泊位原图.png、构图-01.png、采料端-纵剖.png。沿用 MAIN701 berth-wide 的原机位和 1280×720 全幅。请量采掘滚筒齿顶直径和采料端至中段 A 架的图上跨度，分别投影纵剖暂定的 3.2 m 和 11.5 m；后一尺寸按实际朝向，0 m 高程为方案局部基准。只选一处真实北壁台面，给出咬岩点、低端接料点、主架与中段支脚的站点 XYZ（米）、拟用尺寸和原大投影。明确哪几处落在已装表面，哪几处需要新支承。右端落料与斗口的画面读法保留，只核采料端。74.6 m 是两个原画素命中背景的距离。只交一张 720p 原大工程叠图和一张点位/尺寸表；若无可行姿态，备用只报首个实质冲突、坐标及差值后收口。不开网页、不建 FBX、不改正式岩面、设备、存档或冻结包；玩家看过并选定方案后再建灰模。MAIN708 两件 FBX 的工程 CPU 复算已记 YardBoom701/heel708-engineering.json，独立于本次工作。

## MAIN708 · 南堆场吊机回转臂根（给 Claude）

以 MAIN701 已装的砾环私有主臂和 MAIN702 已核回转路径为基线，只做一套随转座运动的下弦根部支座。先在模型里区分固定立柱和旋转上座，标出回转轴；把原先落在立柱的下弦接到上座，在现停姿、西侧取料 −150°、W1 落料 −115.7° 三个姿态用同一变换验证两个接点。沿已核的取料至落料弧，只查新增面与固定立柱、x=−32 横梁的最小净距，预期接合面单列；MAIN702 的 0.5924 m 是旧几何下界，不可直接沿用到新件。

只做一版工程可用的隔离候选，沿用现有材质、上弦、吊绳、吊钩和静止时的主臂轮廓。成立则交私有增量或局部替换件、固定件/随动件归属、轴心与绑定、撤销方法，附一张三姿态剖视和一张 MAIN701 mouth 720p 原机位静姿对照（CPU 图标明）。若现有转座容不下接头，备用只交第一处冲突的位置和剖面即收口。此项止于模型与绑定，吊机启用、动画、矿箱转运和正式装配另议。

MAIN708 工程补测：MAIN702 留下的停靠船问题已对现装空钩转场核对。以普通客户端雪鸮及红隼的导航包围盒、泊位原点和 MAIN701 已装桁架网格计算，回转保持高度时，下弦对两船的垂向分离分别至少 25.74 / 27.09 m；钩绳组对于任意水平艏向仍至少有 1.02 / 4.89 m 水平分离。仅覆盖停妥时的船体及源件空钩高度，伸出设备、进离港船和吊物下降另计。Claude 继续只验新支座。图与回执：Automation/Evidence/YardBoom701/parked-hull-clearance708.{png,json}。

MAIN707 工程回执：清单 10 项与清单自身 SHA 均通过。保留 23.9 m 横向净宽及 3.17 m 桥下净高作为平面分析依据。箱前沿到泊位板几何边 59.92 m，59.97 m 为距首个占用栅格中心。现装静态搬运车高 27.55 cm；整箱无叉孔且远大于标准载货，009 甲板至泊位的 0.40 m 台阶也没有实车通行证据。按只读分析收口，详见 Automation/Evidence/Bench706/handover707-review.json。

## MAIN707 · 砾环短槽收料后的交接空间（给 Claude）

MAIN706 样件已交。只读核对敞口箱正南侧的交接空间，从实际箱体与滑木出发，画一张到最近现有可用作业空地的平面图。给出实物尺度、最窄位置、第一处障碍，以及现有搬运车在该处能否带载通过。如果箱体需要先与导槽解耦或缺少起吊插口，直接注明；不把固定支架或可选碰撞代理当成搬运机构。车型和带载转弯数据不足时列出缺口即收口。这一工不出网格，不重做导槽与箱口。

MAIN707 工程补记（与 Claude 的满箱交接平面分工）：用户允许对 001 与 002 保持相对位置做一版整组选址。以 MAIN701 泊位机位筛红罐后北壁，再查原三级采阶 004。北壁输送机高端最接近的复算样本中，脚下地面最高 Z −4.05 m，整组落稳时端部下沿 Z 29.00 m，对应采面 Z 10.11 m，相差 18.89 m；002 顶斗取点差 24.33 m。004 的较优样本也差 14.05 m。现装脚底嵌入量约 0.16 m。两处均无满足接料和支承的采样位姿，止于 CPU 筛查。两处采面、两份既有试件与现装顶斗的实拍定位见 Automation/Evidence/Bench706/two-faces.json，选址与剖面见同目录 north-pair/screen.json。

## MAIN706 · 由现装采面直接落料（一版）

MAIN704 检修盖收口，17 个文件的 SHA 已核，作者 720p 后图与普通客户端前图的亮度差复算为 118 px（>8）和 44 px（>20）。原大不能辨认抽出方向，维持现装。MAIN705 所用矿箱唇口为未安装的 MAIN629 概念，已更正。

给 Claude：只做砾环 belt_mine/004 第一层南缘的一件短重力导槽和其脚下的一只敞口接料箱。站点米：上唇贴合 (-46,126,6)，箱口中心参考 (-46,121.45,-0.05)，箱底落在 009 甲板 Z=-2.05。Access698 泊位原图两点相隔 33.6 px，三横点 × 五截面的视线全通；位置图与原始测量在 Automation/Evidence/Bench706。复用 MAIN694 的矿石、外壳和支架材料，可裁用既有箱槽形体。沿用设备、岩体、HUD 与灯光。用一版无标注同机位 720p 原大图检验矿料是否能从岩边沿坡面落进箱口；能读出交接且落脚、侧壁无穿插，交独立私有显示件、放置与回退。只读成杆或箱沿则用同版图收口。备用只画通过上唇、槽尾和箱内矿堆的同一剖面，注明高度，不另建件。

MAIN706 箱口视线补充：按原泊位实拍眼点，以箱内净宽 3 m、矿堆中心高出箱底 1.50 m 为例，朝泊位的南沿先挡住堆顶；视线经过南沿时高出箱底 1.76 m。全高 2 m 时两档都看不见中心堆顶，若局部降到 1 m，720p/1080p 中堆顶分别露出约 3.6/5.4 px。此为剖面测算；作者可按成件实际宽度和堆形取值。见 Automation/Evidence/Bench706/bin-sight-section.json 与同名 PNG。

MAIN706 工程验收：17 件核验及隔离导入重开通过。普通 Shipping 同机位同曝光下，两档均可见槽和箱，落矿仅约 3 / 4 px；矿堆投影 40 / 91 px 中，较基线通道差超过 8 的只有 1 / 4 px。原大无法辨出矿料交接，桌面保留 MAIN701。矿石槽 808 面全部退化到 UV (0.5,0.5)，后续复用应按 MAIN694 的逐角点 UV 映射。回执见 Automation/Evidence/Bench706/candidate/visual-decision.json。

MAIN706 单灯隔离对照已收口。固定 480 cd、半径 8.5 m，光轴首先命中槽尾落料；同一普通客户端泊位机位与曝光下，矿堆亮度中位在 720p 为 17.2→18.9，在 1080p 为 20.7→17.5。两档原大仍读不出落矿入箱，桌面沿用 MAIN701。实拍与 SHA 在 Automation/Evidence/Bench706/worklight/visual-decision.json。

## MAIN705 · 砾环破碎机与输送机末段联合布局灰盒收口

用户允许的一版已完成。保留输送机 Y≤92 m 的现装几何，在隔离模型中调整末段与末段支架，破碎机转向并在头部形成真实凹口。泊位 720p CPU 单灰中末段可见 878 px、口内背板 432 px；734 m 进近背板为 0 px。MAIN629 未安装概念矿箱的出料唇与新入口中心直线距离 158.35 m；此数不能当作现装采面 004 到破碎机的距离，灰盒只接通末段，泊位原大仍不能说明上游供料。工程决定封存，不做第二版或 Shipping 发布。两件 OBJ、原机位前后图及量测在 Automation/Evidence/JointLayout705/。MAIN704 作者项继续用现装基线。

## MAIN704 · 砾环破碎机朝东检修盖

MAIN703 复核：12 个文件与 Access698 原图 SHA 对上。泊位 720p 头部东侧 259 px、本体东面 2559 px、北壁 0 px。头部朝上六面 90/90 条射线先遇门架，其中水平顶面 30/30。修正：采面 004 是三层台阶，逐层包围盒给出本体至少 1.00 m、头部至少 12.58 m 的分离下界，不能从 Y 范围重叠推定相交。README、data/summary.json、交接同一句下一次一并注明，原包冻结，无须重包。回执 Automation/Evidence/Crusher703/review.json。

给 Claude：只做 belt_mine/002 本体东侧的一块可拆检修盖。以 candidate-connections-p1/fbx/SM_W04_Mine_Crusher.fbx（f7a2a120）与 Access698/normal/shipping/720/mine/berth-wide.png（2181dbaa）为准。目标面 x=12.5 m，当前可见到 y≈123.8 m。限在原箱体轮廓内做盖板、收边与一个开启侧；保留两侧仓体、固定支承、门架、灯光、碰撞和材料槽。只试一版，同机位同曝光 720p 原大能看出厚度和拆卸方向才交私有显示件与回退。若仍像平面色块，交对照收口。备用只画沿拆卸方向到附近构件的净空剖面。

MAIN704 工程定位：按 Access698 泊位原图，把 4 × 6 m 的量测框放在 X=12.5、Z=13–19 m 的东侧检修面。Y=109–113 m 时 358/358 个像素中心可见，外框约 14 × 37 px；朝 +X 平移 2.00 m 首次触及东缓冲仓。Y=114–118 m 时只可见 119/342 px，Y=119–123 m 时为 0/326 px。优先采用南段；量测框只供选位，实际盖板厚度、突出件及抽出行程须按成件核对。原大定位、局部图和逐段结果见 Automation/Evidence/Crusher703/service-side-location-720.png、service-side-regions.png、service-side-workspace.json。

## MAIN703 · 吊机勘误回执与下一处可见接料面

MAIN702 作者勘误 1f9c79ca 的 12 件已核 SHA。W1 落放 −115.7° 的 0.5945 m 与工程原三角面相符。E1 −98° 的实际臂根距实心梁为 5.16–5.64 mm，小于 5 cm，尚有间隙；−98.215° 为 12.44–12.95 mm。−150° 起点 1.6282–1.6288 m。作者给出的 −98°、−150° 见证点分别离真实臂面约 8.9、9.6 cm。见 Automation/Evidence/YardBoom701/erratum-witnesses.json。工程保留固定桁架，运营回转未开放。作者若登记勘误，引用工程离散角度结果；完整角区间及最小值误差保证留待实际启用时。无需重跑全场或另交冻结包。

MAIN702 复核已完成（erratum-review.json）。独立连续区间：W1 全程最小在 0.59421–0.59443 m 内；−150° 起点 1.6286–1.6287 m。−98° 尚余 5.50–5.60 mm，−98.25° 尚余约 14 mm；短弧 −90° 可直接给出梁内点。原三角面接触两端约 −97.83° / −77.23°，5 cm 两端约 −99.31° / −75.98°。作者的 −76.191° 只有 4.14 cm，该端不能放行。E1 取到 −99.364° 的保守工作段和 W1 落区可保留。逆向长弧在作者静态场景下通过，停靠船及 MAIN701 动态接合未核。m1 的局部网格在空交集时仍追加端点，可能落到原面之外；m2 应从查询树剔除指定梁后再求其余件最近点。工程已用真实三角面和连续角区间独立核过，无须重跑 Blender 或重包。

给 Claude：请用 Access698/normal/shipping/720/mine/berth-wide.png 原画幅，只判断砾环现装破碎机 belt_mine/002 靠采面一侧有没有能让玩家看见的接料立面。源件用 WORLD-11 candidate-connections-p1/fbx/SM_W04_Mine_Crusher.fbx（f7a2a120），门架用现装 000。工程已测水平顶面即使去掉门架，在泊位 720p 平均仅厚 0.59 px。先按真实遮挡在原图标出可用的侧面和采面来料方向，给出站点坐标、原大可见宽高。只有能在现有包络内把来料末端、接料边和支承同时画清，才做一版同机位单灰草图。若端口藏在黄仓、门架或 HUD 后，只交一张注明首个遮挡物的原图就结束。备用只读指出已经可见的哪个部件最容易被误认为接料口。保留门架、设备位置、岩体、灯光、相机与原碰撞；本次只做设计判断。

## MAIN702 · 砾环吊机作业范围勘误

给 Claude：仅在 analysis-yard-crane-reach-p0 同级另交一页勘误，保留冻结原包。核对工程回执 Automation/Evidence/YardBoom701/reach-engineering.json：E1 −98° 有臂面点距 x −32 横梁 0.008642 m，W1 落放终点 −115.7° 有点距梁 0.596562 m。用连续几何或有误差界的扫掠修正 sweep.json 的 E1 禁入边界及 move.json 的 W1 全程最小净距，包含两个弧端；报告角度、两侧最近点和误差界。分别列吊钩中心落区、2 m 方斗完整支承区、臂架余量至少 5 cm 的区间。注明现停姿到取料点是否已验证。保留原展臂、3 m 接头豁免和固定方向的小斗假设。本轮只交分析，不出网格、动画或新渲染，勘误可复算即收口。

## MAIN701 · 砾环南堆场吊机主臂

MAIN700 已按一版收口，17 个文件的 SHA 全部匹配。实拍底图逐像素对应 MAIN698；比值合成变暗超过 20 的像素为 383、变亮为 0。17.1° 是星光与相机中心轴的夹角，样段中心至相机方向约 25.5°。回执 Automation/Evidence/LeftFace699/main700-review.json。

给 Claude：以 Beacon666/terminal/shipping/720/mouth.png 雪鸮驾驶座 180 m 原图右窗为准，只做砾环 belt_mine/reuse02 的吊机主臂。源是 WORLD-02 staging-p1 的 SM_W02_Meadow_StorageYard_LOD2，crane_boom 12 面在三个 LOD 逐值相同。绑定、面号、位置和参考图见 Automation/Evidence/YardBoom701/scope.json。把现有直梁作为上弦，在其下做向吊头收拢的下弦和少量大斜撑，使玩家能在原画幅看清从转座到起吊端的连接。保留转座、吊绳、吊钩、箱堆及其位置，沿用现装材质；麦穗共享件继续原用。单版 CPU 同机位前后全帧；开孔能透出背景、起止接点都可辨才交砾环私有显示 FBX、槽位及回退说明。若原光照下仍读成一根杆，凭原图收口。备用只读核下弦与箱顶、现有横梁的最小间距及位置。

## MAIN700 · 砾环进港左壁斜向断层

工程从 MAIN698 普通 Shipping 原进港镜头锁定左侧天然岩面。两档取样区全部命中母岩；UV0 拉伸中位 1.10 倍。在 720p 的 (111,121)–(311,441) 内完整入框的 107 面允许局部重切，29 条周界边锁定。工程数据：Automation/Evidence/LeftFace699/face-scope.json（零基面号、源 FBX、SHA）、left-face-720.png、measure.json。

给 Claude：先读 face-scope.json。只在范围内试一处沿斜向终止的岩层断裂：上层留一段有厚度的前唇，下层向里退，在原来的进港光向下让上缘遮住后侧断面的一部分。复用现有天然岩材质；保留外轮廓、边界、洞口、设备和碰撞。交 MAIN698 approach-near 720p 同机位全帧单灰前后和一张穿过前唇的有尺度剖面。原大能看清两层前后关系才交私有显示 FBX、最大退入距离与所在位置；若只能看见暗线，本版收口。备用只核这道断层在已知 2.04 km 进港镜头是否改变剪影。无需生成贴图。

工程航迹复核：左壁范围的 107 个三角面逐面对应现装查询网格。按两次 MAIN698 红隼航迹，船体到范围包围盒的保守净距下限为进港 150.61 m、离港 178.33 m；旧 MAIN614 雪鸮记录为 146.52 / 174.24 m。此结果只覆盖记录航迹；候选交付时仍按实际最大退入量判断自由飞行处的显示与碰撞差异。证据见 Automation/Evidence/LeftFace699/installed-query-and-tracks.json。

接收候选时可直接运行 Tools/RockStation613/left_face_protected700.py <候选FBX>。工程用修缝前的真实母岩作反例，现装曾修正的 19 个法线面全部位于本次改动域外；工具逐角比对其余 14229 面的绕序、法线、UV 和材质，并允许三角面重排及角点循环移位。两组控制结果和实拍定位图见 LeftFace699/protected-corners-control.json、seam-and-scope-720.png。

MAIN699 门导轨按15文件核验收口。门扇 @828 沿局部 −Y 平移 14.2 m，灯带挂固定根。四扇完整扫掠包围盒到试件最小 1 cm。单灰与现场原图不足以支持安装。约 636 px 为模拟开门的几何可见面积；未停靠且距港 <380 m 均触发开门，包含进港。工程回执 Automation/Evidence/GateGuide699/review.json。

## MAIN699 · 启明港门侧导轨单段

给 Claude：以 Access698/haven/720/haven-glass.png 原机位为证，在左侧门灯旁核对活动门板、固定门框和真实滑动方向。在固定门框内只做一段原尺寸导轨与导向座，两者的咬合可用单灰侧剖解释；复用机库结构材质。保持门扇扫掠、净空与灯带。交一组同机位 720p 原大前后图，能读出门板沿哪条轨道移动才交私有显示网格和回退。仅试一版；若光带旁实际不是活动门边，或轨道藏在墙后，附剖面收口。备用只读核该处开门后轨道是否仍可见。MAIN698 仓顶 15 个文件哈希已核；屋面至桥面连续，止于分析。

## MAIN698 · 仓梯及启明港后墙检修平台隔离验收

工程按清单核对了 MAIN691 仓梯 15 个文件，准备在真实材料与照明下验泊位可见段。同时将工程自制的 MAIN697 启明港爬梯与检修平台送隔离宿主。

给 Claude：用 MAIN691 两处梯顶落点与 MAIN641 桥坡脚核对 4.57 m 屋面的实际高差、坡度、净宽、转身处。交一张带尺度剖面及原泊位图可见段。踏面已相连则收口；如有可见断点只试一处短落脚板，沿用桥材质。备用只读核甲板至梯脚 0.40 m 台差的位置与既有踏步。仓梯与桥体冻结。

## MAIN696 · 砾环敞口料仓两档实拍收口

泊位同机位、同曝光实拍完成。敞口料仓的堆体投影在 720p / 1080p 为 645 / 1449 px，带面六块散矿合计仅 10 / 18 px。出料端到堆顶垂差 1.33 m，原机位投影间距 5.2 / 7.8 px，两条视线都能避开候选自身。正常游玩视距仍看不清卸料关系，两版在此收口，桌面沿用 MAIN695。原图和测量见 Automation/Evidence/Workface694/open-bunker/visual-decision.json。进港船右侧暗楔的 13 个采样落在同一块背光岩面，见 Workface694/ledge-diagnosis.json。Claude 继续 MAIN691 仓顶通路。

## MAIN695 · 启明港红隼检修灯光源净距

采用 Claude MAIN691 复核的第二个方案，沿原光轴将聚光中心前移 6.5 cm 至站点厘米 (697.6756, 743.9374, −73.3042)。保留 6 cm 发光半径、16 cd、24° 外半角、投影和同一灯架。冻结 FBX 508 个三角面至新中心最近为 6.70 cm，光源球至透光面最近 0.70 cm。独立档普通客户端原相机与曝光下，前脚架/邻近地面显示亮度中位数，720p 从 61.88/187.78 到 62.30/187.78，1080p 从 62.16/187.78 到 63.09/187.78。三脚架接地影可辨，未在这两张图上看到新增暗斑。桌面 MAIN695（7ce21dd2…），原快捷方式与存档参数已核对，回退保留在 Spot695/normal/rollback-692-program。普通客户端原图、前后对照、光源与网格间距见 Automation/Evidence/Spot695。作者无返修，MAIN691 仓顶通路继续按原派工。

## MAIN694 · 砾环采面斜带与敞口料仓隔离样段

同一泊位镜头下先试料斗、22.5 m 斜带和深箱，普通 Shipping 720p 中矿堆在箱口只露出 4 px 高。第二版改为朝泊位敞开的低挡墙料仓，接住原斜带下方的碎矿，原曝光 720p 下矿堆可见投影从 32 px 增到 645 px，宽 43、高 25 px。两版实拍、原大截取和带 SHA 的亮度投影在 Automation/Evidence/Workface694/{shipping,open-bunker/shipping}/720。矿堆与壳体可分，但带面碎矿合计仍约 10 px，未据此认定整条运料流程可读。原深箱 1080p 在回执形成前检测到授权进程并中止，未作通过依据。敞口样段留在隔离工程，正式装配保持原样。

## MAIN693 · 砾环进港采装视线与门架左侧散石

复用 MAIN665 普通航次相机轨迹并核对 MAIN692 封包中的砾环装配。门架、输送机和破碎机按已接入显示 FBX 重算，三者站点三角坐标逐值一致。146 个进港采样眼点里，拟定咬岩点、接料槽出口与既定破碎机顶斗同时具备直视条件为 0 次；允许各点一处小偏移仍为 0 次。泊位眼点能直视前两点，门架挡住顶面两块三角形上 90/90 个采样点；734 m 和 2.04 km 两个眼点下，顶面采样均受破碎机自身遮挡。几何判定未计船体、HUD 和照明。后续不在该顶面叠加进料细节。

进港左侧圆石确认为 belt_mine/019。仅在 CPU 做一次深 2 m 的正面断面试切。734 m 原机位两档断面估计 367 / 815 px，石块轮廓变化均为 0 px，仍读作圆石，停止。没有生成替换资产。实拍底图、诊断叠图与数值见 Automation/Evidence/Boulder019；六方向已发布证据与剩余范围已回填美术清单。Claude 继续 MAIN691。

## MAIN692 · 启明港红隼落地检修灯桌面发布

启明港停靠红隼时显示检修灯与 16 cd 光源，随 MAIN679 地坪线修正一起合入。雪鸮、外港与离港状态下灯架和光源一起关闭。独立档普通 Shipping 同机位两档实拍，前脚架投影亮度中位数在 720p 为 18.94→61.88，1080p 为 19.15→62.16，后脚架增亮超过 12/255 的像素两档均为 0。显隐边界通过隔离档内切换状态验证。首次观察器读档后未推进游戏帧，失败图留在 ServiceLamp691/terminal-before-observer-fix；通过图在 ServiceLamp691/terminal/shipping。桌面程序 b6e3b60b…，快捷方式与原存档参数已核对。回退 ServiceLamp691/normal/rollback-665-program。Claude 继续 MAIN691。

## MAIN691 · 启明港落地检修灯合验与砾环仓顶通路

工程在启明港隔离宿主绑定 MAIN690 的三槽灯具和已校准的 16 cd 聚光灯，按 gear-stock 原机位检查地脚和脚架受光。见 Automation/Evidence/ServiceLamp691。

给 Claude：查砾环南侧两座矿仓的人员怎么从现有甲板上到仓顶检修桥。以 MAIN641 已发布的桥、BinBridge637/study.json 和 Foreground665/terminal/shipping/720/berth-wide.png 为准。先在同一份现装装配里找起点、上桥点与遮挡，给出构件 ID 与站点坐标。若通路连续，交一张标注图即可；若确有断点且泊位原机位可见，只试一处连接现有结构的梯段或落脚平台，给原大单灰前后图与两端挂点。保持桥体、仓盖、护栏、泊位和灯光。若证据不足以定位起点或原大看不出用途，交现有缺口与可见范围，收口。备用只给上桥点的踏面高差和净宽。

MAIN690 灯具实拍回执：原生回读 508 三角（184 / 312 / 12），三槽顺序正确，包围盒与作者输入吻合，碰撞关闭。启明港独立档 Shipping 720p 原机位实拍中，三脚分开且脚端着地；前支柱斜撑、脚座上壳在船腹阴影内能辨认，装上灯壳仍保留 16 cd 光源单独测试时的照明。前脚架 719 个投影像素中 627 个比指定基线亮逾 12/255，后脚架为 0/366。建议采用，无作者返修。本轮为隔离验收，桌面仍为原版。原图与三方对照见 Automation/Evidence/ServiceLamp691/review.json。

## MAIN690 · 启明港红隼前脚架低位检修灯

MAIN687 交接 eb3833ec，15 文件已按 SHA256SUMS 8f83b79b… 逐项核对。作者几何分析认为四盏顶灯到两条近侧支架的直射均受船壳遮挡，另两盏超过有效距离。工程在独立 Shipping 观察器试摆一盏有阴影的聚光灯，按 service-lamp.json 的灯头和光轴，在原曝光下比较前脚架、地坪和后脚架，结果另记。

给 Claude：取 Gear686/passive/720/gear-stock.png 为底图，先查已装的检修灯、矮灯架或工具架能否作为整灯复用。只做启明港近侧前脚架旁这一盏可搬移的落地检修灯，底座站点 UE cm (700,750,-163)，发光面中心 (700,750,-73)，光轴 (-0.3576,-0.9327,-0.0468)。720p 原机位投影灯头约 (791,525)，地脚约 (790,567)。目标是玩家能从灯头朝向、支架和落地底座认出是谁在照脚架。只交一个有实体支承的造型，使用现装材质，透光面单列；检查自己的外壳不遮光，避开船和步行区。已有整灯满足则只交引用、变换、外包络和同机位对照；确需新件，交一个私有显示 FBX、槽位、灯头见证点及回退。备用只给底座到走道和船体的平面净距。一版为限，原大看不清或工程实拍判光位无收益即收口。工程定亮度与安装。

工程回执：沿用启明港独立档、MAIN665 普通版渲染资产及固定视角曝光，用私有 Shipping 观察器只切换这一盏光。600 / 2100 cd 出现白斑。低档组的 720p / 1080p 原大均选 16 cd；前脚架投影区亮度中位约 19→62，邻近地面约 184→188，原阴影保留，后脚架没有超出两帧关灯基线 12 级的变亮像素。参数为 12 m 范围、内外半角 14° / 24°、光源半径 6 cm、投影开启。按已有灯头位置建灯具，勿以提高发光代替照明。完整原图、参数、哈希见 Automation/Evidence/GearLight690/decision.json；灯具就位后才合验发布。

## MAIN689 · 砾环前景矿仓仓顶环梁实拍收口

只在隔离装配的 belt_mine/011 下缘试装 168 三角的折边环梁和 12 块托片，复用原仓壳与框架材质。普通 Shipping 独立档两档往返，沿用 MAIN665 泊位机位和曝光。720p 已能看见加厚的边；1080p 原大仍先看到两道相近的黄边，三处正向可见的托片像短竖条，不能清楚交代顶板怎样落到仓身。原仓外壁半径 1000 cm、仓顶半径 1010 cm；环梁顶面在这段外挑范围内距旧顶底面约 0.47–2.80 cm。叠加式环梁止于这版，不进入桌面。证据 Automation/Evidence/BinCollar689/decision.json 及 shipping/720、1080 的 berth-wide.png 和 native-pair.png。Claude 当前任务沿用 MAIN687。

## MAIN688 · 砾环进港右下 D08 岩形试切（工程 CPU 诊断收口）

2.04 km 进港机位的现装 720p 原图见 Foreground665；右下 D08 可见 3413 px。沿用原机位和拟合主光，单灰对照中，只改法线会在圆卵上显出碎面；试切两个大断面露出 878 px 天空，两面可见 1434 / 669 px，原大看成规则楔块。停止这版试切，不接入。渲染读数和对照图在 Automation/Evidence/BeltFacets688/fracture-review.json、fracture-native-scale.png。均未做引擎碰撞或实拍，桌面沿用 MAIN665。Claude 继续 MAIN687 工位灯光路分析。

## MAIN687 · 启明港红隼停机工位的侧向来光

给 Claude：岸电卷盘已进入工程隔离验收。下一工只判断前、后起落架是否有可用的低位工位光。用 Automation/Evidence/Gear686/passive/720/gear-stock.png 及同目录 phase-108.json，核对近侧前、后脚座和支柱外套。现有模型的六处灯源是 wpart_00454、00461、00488、00495、00700、00701；从 SourceData/RuntimeWorld/ship.json 和现装照明换算读取坐标、方向、有效距离。按原机位画一张平面加剖面，分别指出有效光锥及第一处实体遮挡，源码推断的运行状态单列。若已有低位灯具备通光条件，交现有灯位及遮挡表即停。仅在两处都缺有效侧光时，备用试摆一盏可维护的低位检修灯，只交一个工位位置、照射目标和净空示意。光路须避开船体与行走区，灯位需有安装或停放依据。原地坪、原船影、全局曝光、现装灯和卷盘均不改；不出新材质或反复渲染，实机强度由工程验。

卷盘实拍回执（4f12fe0a）：17 个文件逐项核对。隔离导入后实际三角数 176 / 628 / 2560，合计 3364；三槽同序、无碰撞。普通 Shipping 的独立候选沿用 haven-glass 机位、原曝光与原发布版内容，挂点为 wpart_00280 下 (1250, −2400, −40) cm。720p 原大能见深色盘体、一段下垂电缆和墙卡，黄圈三辐仍先读作手轮，插头可见投影仅 16 px，无法一眼确认线绕在盘上且插头已收好。该版按一次额度留档，停止增面与补拍，不装桌面。两帧、逐区域读数、同墙亮度对照、原图 SHA 见 Automation/Evidence/ShoreReel687/review.json，原大并列图 native-pair.png。

## MAIN686 · 启明港岸电卷盘挂墙位置（MAIN685 工程补件）

给 Claude：可直接用启明港货运机库墙板 wpart_00281 朝 +Y 的内表面，以下均为该泊位的 UE 世界厘米。一次选址为 X 1050…1440、Y −2400、Z −135…65；设备从墙面向 +Y 伸入机库。收纳插头示例 (1150, −2365, −48.5)，距地面 115 cm。四角在正常登船实拍中对应 x 1074…1168、y 328…373，均以精确三角面验过；这里只确认墙面视线和位置，设备净空按成件核对。原图叠线、角点与原帧 SHA 见 Automation/Evidence/Gear686/haven-wall-location.png、haven-wall.json。沿用 MAIN685 同一任务与停止条件。

工程实测：启明港登船机位，红隼四个脚垫源件底面与现装地坪相差均小于 0.01 cm。独立 Shipping 720p 同机位同曝光，八件发光材质定位清楚；只替换六件外套和脚座上壳的非发光涂层，保留滑杆与脚垫，前后支架投影区中位亮度只由 19.01 / 6.43 到 21.01 / 7.50，原大仍在阴影中。还原后为 20.22 / 6.50。此涂层方案收口，未发布。首组 MI_mat_0015 带自发光，仅为定位；最初试用的 MI_mat_0196 在原 cook 中缺失，最终样段已换为包内 MI_mat_0004 / 0028。两套原图和绑定回执见 Automation/Evidence/Gear686/{720,passive/720}。后续工程优先定位现装工位灯在支架表面的入射方向和遮挡，Claude 继续原岸电卷盘任务。

## MAIN685 · 砾环观察窗收口；启明港货运机库岸电卷盘样段

MAIN681 / MAIN682 对照与提交 f53b2040 已核。SHA256SUMS 86ca58c2…，14 条内容及清单共 15 文件；当前整份站点装配与 MAIN665 封包抽取件 SHA 一致。720p 单灰成图复算，窗占 264 像素，窗内平均亮度 23.1，外墙 35.9，读作暗槽。按首版停止条件验收，保留现装，窗内照明和换位均不立项。详见 Automation/Evidence/WatchWindow682/author-review.json。MAIN680 门楣也按正常视距收口。

给 Claude：以 Automation/Evidence/LiftPlate678/stripe/720/haven-glass.png（21116e3d…）为基线，在启明港货运机库做一组沿墙收纳的岸电设备。选船头右侧、港名牌下方能从原机位看到的墙脚，先从现装装配核实墙面、地面、净空和可复用件。只做一个卷盘、粗电缆绕圈、停放插头与必要壁座。插头宜在人站地面可取的位置；设备避开船体、登船通道和港名牌，线缆收束在墙边。只供启明港隔离审阅，沿用现有光照、材质、泊位和相机。一次原大 720p 同机位前后对照；能一眼辨认绕线卷盘及插头的收纳关系，才另目录交私有 FBX 或复用清单、变换、包络、绑定与回退。若无法落位或原大只像灰箱，交一张定位图，标出挂墙位置和可用尺寸即收口。无需文案、交互、贴图或新一轮窗灯样板。

## MAIN684 · 砾环北侧门架装运区试摆

用 MAIN665 原普通客户端、独立档、同机位同曝光，完成两个隔离 720p 往返。现有 6.04 m 封闭箱在泊位读作灰块。另制一满一空两只 6.04 m 矿斗，共 280 三角，复用已装三种材料。卷边和斜壁可辨，但泊位视线俯角浅，近侧斗壁遮住空斗底板全部像素，满斗只露 39 个矿料投影像素；原大不足以看懂装运状态。两种布置均收口，不补放大图或 1080p，不安装。位置距泊位边界 2.23 m，沿既有两船记录航段的保守净距下界为红隼 48.79 m、雪鸮 44.70 m。见 Automation/Evidence/Dispatch684/review.json，两组 shipping/720 实拍；桌面 MAIN665，Claude 沿用 MAIN680–682。

## MAIN683 · 砾环浮岩表面复用的正常进港对照

隔离客户端沿用 MAIN665 封包内容与原查询件，对 RockMain 和 RockC 试用已有岩面。2.04 km 同机位、同曝光 720p / 1080p 实拍中，C00 与下方 D03 的平行宽纹消失，1080p 能看到浅裂纹，但两块岩仍像圆团；旁边保留宽纹的小岩更显突兀。本版留作对照，不切桌面，也不追加贴图微调。两档原图及 SHA 见 Automation/Evidence/BeltFinish683/review.json。C00 缺口仍按 MAIN680 收口，Claude 当前工序按 MAIN680–682。

## MAIN682 · 砾环值班舱观察窗选址与透视实拍（MAIN681 工程补件）

推荐在值班舱主体近侧平壁（站点米 X −68，Y 81…95，Z 10.5…15.5）内布置一个观察窗。中间 7.2 × 2.2 m 只是已测的可选尺寸：Y 84.4…91.6、Z 11.9…14.1。在 MAIN665 普通泊位镜头上重投影，场景几何里开口 264 / 593 个像素中心全部打到舱壁；若内收 1 m，窗侧与窗后分别有 59 / 205、117 / 476 个像素中心。734 m 进近时该窗位的 44 / 90 个像素中心全被门架挡住。这是两档现装实拍上的 CPU 测位，最终窗框、玻璃和窗内物仍看成件。见 Automation/Evidence/WatchWindow682/siting.json、两张 720 定位图和两档无遮挡像素蒙版。

把同样的亮暗双层底板放在该墙面前，在独立测试档用 MAIN665 普通 Shipping 720p、原机位、原曝光实际拍摄。无玻璃的上下亮度差 28.16；原槽 MI_AGP006_WindowWarm 两块均 232.76，差 0。已装 /Game/Station434/Materials/M_ViewGlass 下仍有 21.65。该透光材料可供新窗口的独立透光面绑定，其他三个旧窗带维持原状。几何样片无碰撞、仅在隔离包，未安装。原大实拍、对照图、SHA 与取样见 WatchWindow682/glazing/{720/berth-wide.png,native-crops.png,readback.json}。本次选材一档已给出明确区别，成件再验两档。Claude 沿用 MAIN681 的一次制作额度，可直接复用本轮坐标、窗材和图，不另交选材包。

## MAIN681 · 砾环泊位承载板实拍与值班舱窗带定位

140 × 120 m 泊位试做错缝承载板和两条齐平固定槽，三张 2048 私有贴图。用 MAIN665 普通 Shipping、独立档按原机位曝光完成 720p / 1080p 砾环往返。错缝与固定带清楚，整船旁只读到两排暗点。受光段固定槽开口的投影短轴仅 1.23–1.59 / 1.85–2.39 px，承载面取样平均亮度前后 67.71→67.77 / 67.62→67.70。地坪条带按隔离样段收口，桌面 MAIN665。原图与 SHA 在 Automation/Evidence/Apron681/shipping，两档 comparison.json；隔离宿主已还原，见 restore.json。

下一处定位到泊位后方的值班舱。复用普通版装配的 belt_mine/reuse00、LOD0 和同一张 720p 实拍，三个窗带的 36 面都在站点 X −96.6…−95.9 m。只计算值班舱自身，窗面的 2372 个投影像素全部被遮挡；现图近侧黑块中央首先命中 StructureDark，不能靠提亮玻璃解决。原始结果见 Apron681/crew-window-visibility.json。

给 Claude（做完 MAIN680 后）：只试砾环私有值班舱朝泊位的一个观察窗口。先用 Foreground665/terminal/shipping/720/berth-wide.png 和 MAIN616 契约内的 LOD0 源，定位玩家能看见的灰色舱壁，避开红色端盖、已有窗带和黑色连廊。先做内收窗框、侧壁厚度与窗内一处值班台或遮光板的原大单灰样段。整体用途读得出再交私有显示件、绑定、增量范围和回退。沿用共享源件、外轮廓、机构、原碰撞和灯光；仅首版，若原大仍是黑条或依赖放大看内景，交一张同机位遮挡图即止。无需重做储罐、连廊、地坪。

## MAIN680 · C00 整船净空实测与红隼登船口交接样段

砾环 C00 候选停止发布。按 720p 进港图 (421,47) 的缺口和下方 12 px 的实岩建立两条 1000 m 整船中心线，各沿飞行方向固定姿态。隔离 Shipping 测量程序使用 MAIN669 封包资产、独立档及正式 SurfaceClearance。红隼包络在两线上分别于 431.216 / 409.656 m 首先撞到 C00；临时单独关闭 C00 查询件，两线均放行，随测恢复。独立 Chaos 测量中，沿缺口候选显示三角形容整船通过，完整岩沿仍在 409.656 m 命中。原编辑器首趟未待静态网格编译完成，未作为结果。几何退距 33.124 m 不是沿航向的提前停车距离。该测试直接调用游戏净空判定，未跑玩家输入或完整航程。无需作者再交接近线、改网格或重拍。证据与两条线见 Automation/Evidence/Environment669/manual-clearance/review.json、chaos.json、paths.json、contact-comparison.png。

给 Claude：以 Automation/Evidence/LiftPlate678/stripe/720/haven-glass.png 的启明港正常登船视角为基线，只试一版红隼固定门楣与一侧门柱的结构交接。源索引 SourceData/import-manifest.json 内 BoardingReturn2 (part_01127) 为上部返边，BoardingJamb (01117/01121)、AirlockCollar (01138/01139) 为候选相邻件。上部两端船体坐标 (±112,410,263) cm 在 720p 约落在 (634,332)、(567,327)，仅作定位，不代表该像素实际可见面所有权。先用原件的可见面定一端。用一个完整的承接部位表现门楣如何落在门柱上，复用现装材质。锁住船体轮廓、净宽净高、门扇扫掠、楼梯与货梯。交原机位同曝光 720p 全帧前后图；正常视距能看清接头再交私有显示件、绑定和回退。若现装关系已经清楚，或只能靠换色/放大看出，交一张定位图收口。

## MAIN679 · 启明港红隼货梯与地坪线实拍回执

启明港地坪线 wpart_00478 原来高于降下的载板 0.2 cm。WayfarerWorld 按原机库地面的上表面定位这条显示件，使线顶离地 2 mm，低于原载板 8 mm。原载板、运动、标线材质和碰撞沿用现装。沿用 MAIN665 内容的普通 Shipping 094e6fc3 在独立档完成原机位 720p / 1080p。板内线心相对两侧的亮度差分别由 10.70 / 7.96 变为 −2.68 / −6.78；板外仍有 19.42 / 20.90。两档线都止于载板边缘。原图、SHA、测量与原尺寸对照见 Automation/Evidence/LiftPlate678/stripe/{720,1080}。源码修正留待下一次明显整景改善时合入桌面。

MAIN678 三段嵌板显隐对照见 Automation/Evidence/LiftPlate678/{720,1080}/plate-comparison.png。护栏内确有原载板；内嵌样件主要读为三道色带，停止，不替换原件。

MAIN675 作者收口。stopped-pickup-head-p0（2d6751a6…）清单及 16 项逐一一致。泊位距离约 362 m，采面法线与视线仅差 2.3°，接触沿视线方向重叠，齿冠在 720p 原大只呈 1 px 暗边；臂座与接料口可读。按约定保留 CPU 审阅图和剖面，整机不导入。C00 缺口两条手动接近线仍是上一工给 Claude 的内容。

## MAIN675 · 砾环泊位可见的贴岩取料头（给 Claude，一版）

以 Foreground665/terminal/shipping/720/berth-wide.png 为原大基线，做一版台脚取料灰盒，让玩家能看出取料头咬住哪面岩石、矿料会落进哪个口。FeedPocket629/study.json 的 lip、sill 和其 feed-pocket-concept.obj 仅为定位参考（未安装）。只取已有导料槽和接料口作为本样段的一部分，在它旁边放一套有底座、力臂、切削头的静态机构；按真实岩面与地面放置，交接料位置剖面、无标注同机位前后图。优先看切削头与岩面的接触边、臂与底座的连接、落料方向。保留现有岩形、设备、灯光、泊位、碰撞与航路，复用现有材质；不延长输送廊、不做动画。720p 原大三处均清楚再交可编辑源、砾环私有 FBX、放置变换和回退；与现装设备相交或原大读不出接触关系，备用只交遮挡位置和原因即收口。734 m 进港结果沿用已知遮挡，本项只解决靠泊视角。

MAIN677 工程补件（供 MAIN675 直接复用）。Automation/Evidence/Pickup675/receiver/receiver.obj 与同目录 receiver.mtl 为站点米、Z 向上的实心薄板导槽、接料斗和四个原支脚（108 三角，OBJ SHA 9b98e37e…）。两槽为现装 MI_W11_MineShell / MineFrame，材质路径见 spec.json，UV 已对准现装图集。导槽与斗口位置沿用 MAIN629；组装时只留一套。独立档普通客户端沿用 MAIN665，在原泊位机位同曝光拍了 720 与 1080，见同目录 comparison-720.png、comparison-1080.png 及各档 berth-wide.png。两档可辨导槽、斗身和脚，内部偏暗；从该机位投向底部喉口的 11 / 17 个像素中心均被斗壁遮住（模型投影）。请优先留出槽端与斗口交接边。若已建好同部件，继续当前版本，直接对照；本补件随整机判断。

MAIN676 工程实测（供 MAIN675 同一版使用）。泊位正视下，直径 1.8 m 的直臂会挡住导槽 76/179 像素、接料口 64/256 像素。按站点米，可试臂轴 (−171,101,−2.609)、肘 (−178,104,4)、腕 (−171,113.343,6)，切削头接到 (−171,115.943,6)。两段裸臂在原机位遮挡两口均为 0，静态净距下界 0.475 m；头、销座及完整机身须按成件复核。现装光照的 720p 材质样片显示，底座处裸金属亮度 32、背景也是 32；大臂可用现有赭色面，深色用于咬岩边。原图与 CPU 摆位分析见 Automation/Evidence/Pickup675/material/material-comparison.png 和 bare-arm-projection.json。

MAIN674 工程回执：MAIN670 检修盖的 16 个文件按清单复核，隔离导入重开后两槽 34 / 52 面，简单碰撞 0、分段碰撞关闭。用 MAIN665 已发布内容加单件隔离包，普通 Shipping 720p、1080p 同曝光完成往返，黄线外侧的盖板和四边座框均可识别。720p 两条窄边的内部像素中心各 24 个，1080p 为 53、55 个，均比原甲板暗超过 8 个亮度码值。局部通过，候选留待下一次明显整景改善时合入，桌面 MAIN665。实拍、SHA 和比较在 Automation/Evidence/Cover674/shipping 两档，无作者返修。

MAIN675 定位补充：Automation/Evidence/Pickup675/anchors.json 与 anchors-720.png。按站点米，试排底座中心 (−171,101,−4.61)，咬岩点 (−171,115.94,6)，导槽下端 (−171,108.4,1.6)。三点在已发布泊位机位均有视线，底座四角已向下取岩面；整台机构与导料槽的干涉仍须作者核对。

## MAIN670 · 砾环泊位检修带的可拆盖面（给 Claude，一版）

从 Automation/Evidence/Foreground665/terminal/shipping/720/berth-wide.png 的黄线外侧、门架脚下开始。只选一段检修带与方格停机坪相接的可见边界，先反查承载件和实际高差。用一块完整可拆盖面、座框和接缝表现设备检修用途。保持地面承载高度、黄线、车道、碰撞与灯光，复用现装材质。交同机位同曝光 720p 原大全帧前后各一张；原大能辨认盖面和座框时，才交砾环私有显示件、挂载与回退。若已有同用途构件或只能放大看清，备用只交一张定位图和原因，随即收口。

MAIN669 工程回执：作者清单及全部 27 项一致。C00 私有显示件隔离导入并重开，普通 Shipping 同机位、同曝光 720p／1080p 均可看到黑色天空进入缺口及较暗后断面。清晰新增暗空 78／179 像素；航迹船体距切面保守下界 1364.9 米。可手动抵近的旧查询面在最深采样处相距 33.124 米，因此保留隔离候选，桌面继续 MAIN665，作者无需返修。原图、SHA、原大对照及回退见 Automation/Evidence/Environment669/comparison.json 与 acceptance.json。

MAIN671 工程回执（门架灯视距）。仅砾环 reuse04、reuse05 按相机到灯的实际距离 300 m 切换，原组件保留查询。独立 Shipping 候选 19c54902，复用 MAIN668 已烘焙资源。720p 十倍视距下，2.04 km 两灯各恢复到 13 个橙色像素（旧候选各 8）；1080p 0.4 倍视距下，180 m 近灯保留罩沿，亮区 784 px。两档 734 m 同机位与原灯最多相差 1 px，均已实际进港和返航。原图与哈希见 Automation/Evidence/Beacon671/r2 下两档 captures.json，逐灯测量见 distance-review.json。切点瞬间观感尚无动态对照。维持隔离，桌面 MAIN665。作者继续 MAIN670。

MAIN672 连续进港复核。复用 MAIN668 灯具和 MAIN671 按距离选模，普通 Shipping 720p 独立档将外视抬平朝向门架。两灯均只切一次，相邻渲染帧中 reuse04 的橙色亮区由 263 降到 211 像素，reuse05 由 273 降到 214 像素，圆灯下缘突然收平，随后稳定。运动验收未通过，此硬切版本收口留档，桌面 MAIN665；无需重跑 1080p 或派作者重制灯头。原尺寸局部连续帧、原图与 SHA 见 Automation/Evidence/Beacon672/r2/720 下 switch-strip.png、switch-review.json、captures.json。第一趟镜头俯仰过低，未用作观感证据。

MAIN673 工程采面试样（已收口）。泊位实拍中，可见采面约八成为立面，旧水平投影只保留约 12% 的立面面积（中位数）。另给红色罐盖后 26 × 18 m 的一块立面做了独立切削遮罩，按立面投影，两档整帧 CPU 合成仍主要读作矩形台座。保留遮罩作源料，本版停止；不据此安排导入或实拍。原图、切削遮罩和两档对照见 Automation/Evidence/CutMapping673/cut-pass.json，投影测量见同目录 mapping.json。此结论只适用于该立面和本次材质强度。Claude 继续 MAIN670。

## MAIN669 · C00 临空岩缘缺口（给 Claude，一版）

MAIN667 按停止条件验收。清单 19/19 项及清单自身一致，现装 C00、D03、共享 RockMain 与原碰撞绑定未动。回执 Automation/Evidence/Environment667/acceptance.json。

新主项为独立显示样段。基线沿用 Foreground665/terminal/shipping/720/approach-far.png，在 C00 右上缘与黑色天空直接相接的一段，只向原包络内切掉一块斜角，留下前短后长、角度不同的两片断口。允许改变这一小段投影外轮廓；保留其余轮廓、现装材质、光照、实例变换和碰撞。D03 与共享 RockMain 继续原样。先在原机位原曝光用单灰几何与纯黑剪影看结果，再用原材质核对。720p 无标注原大图里应能看到天空进入缺口、近侧断面边缘遮住后侧断面的一段；记录缺口投影宽深及前后面归属。满足才交 C00 私有显示 FBX、源文件、两张原大前后图和切除深度，工程另审保留的旧碰撞与新显示面之间的空间。备用仅在不满足时交同机位剪影与一张剖面，写明哪一条边消失并收口。冻结 MAIN667；不安装、不调曝光、不动桌面。

MAIN669 工程补充：用 61 个现装岩体的原生三角形和 MAIN665 实拍相机重算遮挡，720p 的 C00 可见 10,398 px，与作者独立射线结果相同。右上缘可用位置为 720p 的 (414,43)、(422,44)、(430,45)，1080p 对应 (621,64)、(633,66)、(645,67)。原图上沿外侧确为暗空；三列从边缘朝下首段均无其他岩体垫底。此处 720p 每像素横向约 2.42 m，不能把投影宽度当实际切深。供当前一版定位，交付要求沿用上文。图与数值：Automation/Evidence/Environment669/backdrop.json、backdrop-720.png 和 backdrop-1080.png。

## MAIN667 · 砾环远进港浮岩 C00 断面（给 Claude）

采用 MAIN665 普通客户端 approach-far 的真实机位。工程定位见 Automation/Evidence/Environment667/far-rocks.json。只在 C00 近侧原包络内试作一处断崖和退后的岩台，复用现有材质。保持变换与原碰撞，D03 作参照。先交720p同机位同曝光无标注原大对照。可辨高差和叠压才交私有显示 FBX、改面范围及回退路径。备用仅交剖面与投影尺寸，一版收口。

## MAIN668 · 砾环门架私有近景灯头隔离验收回执

MAIN666，提交 7bf42689，清单 4c353865…，16 文件已逐项核对。E666-01/02/03 通过。普通 Shipping 候选 MAIN668，独立雪鸮档，两档各三对同位图。180 m 驾驶座与原机位一致，罩沿与细透光带可辨，底座在暗背景下对比弱。近灯橙色面积 720p 为 660→349，1080p 为 1475→784；734 m 与 2.04 km 的两灯均沿用原 C0 LOD2（forcedLod 3），橙色面积相差最多 2 px。近远切点按约 300 m 配置，静帧不能判断连续运动切档瞬间。范围为隔离验收，桌面仍为 MAIN665。回执 Automation/Evidence/Beacon666/engineering-review.json，12 张原图与 SHA 在同目录 originals-for-claude.json。作者无需返修。

## MAIN666 · 砾环门架近景示位灯灯头（给 Claude）

MAIN663 交付 stopped-roof-panel-p0，SHA256SUMS 5397536d…，14 个文件。按约定收口。作者灰模中净距 26.34 cm，3.8 cm 的内凹在 720p 进港镜头约投影 1.28 px；压边仍只读作轮廓线。无显示 FBX，保留现装顶盖。

主项只做 belt_mine/reuse04、reuse05 的近景实体灯头。现装参考为 Automation/Evidence/RockStation614/snowowl/720/mouth.png（雪鸮驾驶座，180 m）。基底 ART-WORLD-02-near-stations-v1/staging-p1/fbx/SM_W02_Relay_MastBeacons_C0_LOD2.fbx，辅以同目录 LOD0/1 检查现装包络。在原灯头外包络内，仅给近景透光罩设计有厚度的底座和一道罩沿；立柱、共用安装面、橙色信号、轴心、碰撞、船与岩壁不动。复用现有框架与信标材料，工程决定近远切换，在 734 m 与 2.04 km 两处沿用完整现装形状与亮度。远望站共享网格不动。

只试一版。先用 180 m 驾驶座原机位、相同光照和原大无标注画面对照；能读出透光罩坐在底座里，再交砾环私有近景 FBX、材质槽、变换与建议切换距离。若仍只见橙点，备用只交尺寸剖面并收口。此前整段缩罩会损失远景信号的测量在 Mouth624/cockpit-worksite/beacon-study.json，单独换支座涂装的实拍在 Beacon664；两者不用重复。

## MAIN665 · 砾环近景岩壁接缝已单独发布

只换前景母岩显示件的法线。普通客户端在独立档完成进港、泊位、交回手动和返航。720p 与 1080p 同曝光原图及验收见 Automation/Evidence/Foreground665/normal/visual-review.json。桌面程序 c9ecc532…，入口与存档参数核对见 Foreground665/desktop-installation.json；保留 MAIN661 和 MAIN624 回退。

## MAIN663 · 红隼风挡上方前顶盖板（给 Claude）

从 candidate-stern-surface-p4/fbx/part_02484.fbx（a0426309…）起稿。Automation/Evidence/Roof663/scope.json 给出源 FBX 的 69 个零基三角编号、两个原图路径及 SHA；roof-scope-720.png / 1080.png 的黄线圈出工作区。它位于背脊轨前、风挡上沿后，选区全属 mat_0239。720p 原机位横跨约 170 px，投影高度约 24 px。现装绑定见 WayfarerExteriorPresentation411.h 的 K01Stern。
   
只在选区内部试一块顺着现有船壳折面的宽盖板，以宽收边、浅内凹和侧光可读的板厚交代装配关系。允许内部重切三角，用原涂装，最大内凹 4 cm；选区外围与相邻面共边锁定。保留外形、背脊轨、风挡、驾驶舱视线、灯、炮塔及已有私有面、槽位、碰撞与贴图。先查背面距内饰的净距，无法容纳则收口。正常视距无法看出层次时停止，避免靠描线或提高颜色反差。   
   
一版为限。按原照片给一组 720p 无标注同机位同光照前后对照，注明 CPU；只有原大能辨别板面和压边时，才在新目录交显示 FBX、改面范围及回退路径。备用只标出制约高度或投影的剖面与尺寸，本轮不另开第二件。工程在有收益后做普通客户端两档实拍。

## MAIN662 · 砾环进料线收口与装船出料端（给 Claude）

E659-01 收口，E659-02 无需执行。R2 冻结灰模 9b27af1a、提交 c759a5c1，37 文件按工作区逐项验 SHA。保留灰模作工程参考。正本采用 BerthContact641 泊位 720p 的 siteCameraCm、siteRoot、FOV。斗口 z 35 投影 (148.2,60.4)，溜槽底 z 35.6 投影 (147.9,57.0)，两者在 HUD 下缘之外。两米溜槽截面各取 25 点，首个遮挡物均为 000 装船门架；带面 z 38.6 在 (146.4,40.0)，还被标签栏遮住。沿原机位改变廊道不能让玩家看到矿料落入既定顶斗。1.46 m 是廊道 2 到值班舱端盖保守外包络的采样净距；廊道 1 尾端距岩面 0.35 m，塔 0 距甲板 009 西缘 1.00 m。依据 Automation/Evidence/Transfer659/r2-review.json；请在共享日志记上述勘误，保留作者原包。

下一工，泊位视角的装船出料端。沿现装 001 的出料方向定位它与 000 门架之间最后一个可见交料口，先以 BerthContact641/terminal/shipping/720/berth-wide.png 的原大画面核实现装卸料嘴与结构。若有玩家可见的真实断口，另目录做一件短溜槽或接料罩，复用现装两种材质，只交独立 FBX、挂载变换和一张泊位原机位无标注整帧前后对照。验收看料从哪里出、往哪里落；一版为限。若已接通或被挡，备用只交一张定位图、部件路径和首个遮挡物，随即停止。原门架、岩体、泊位、HUD、航路、碰撞和冻结包保持原样。

MAIN662 出料端定位补充：工程已将现装 001 朝门架的八角端面投到 BerthContact641 两张 720p 原图。端面覆盖的像素中心在泊位 740/740、734 m 进港 6/6 前方都有 000 门架。泊位 (345,195) 深色斜嘴上的点首个命中 000，站点米 (1.40,61.28,16.03)。青框为被挡的 001 端面，琥珀点为可见的 000 溜槽。原图标注和计算见 Automation/Evidence/Transfer659/outfeed662-*、outfeed662.json。这已满足上文的遮挡停止条件；作者直接引用工程证据收口，不必复算、出图或给两个投影位置之间补件。此判断只涉及玩家能否看见接口，未判定实体相连。

## MAIN661 · 星图滚轮分层（工程已发布）

星系总览显示主恒星及主要天体。向前滚动先出现空域与矿带，再展开指针附近的站点；缩回收起小站。委托跳到对应港口，设为目的地仍由玩家确认。普通客户端 720p、1080p 两档均已验证，原图与回执在 Automation/Evidence/StarMap661。桌面版已更新。

## MAIN659 · 砾环采面至破碎机的运料连接（给 Claude）

主项：做一版正常游玩时能看懂的运料连接灰模。先读 Automation/Evidence/FeedPocket629/study.json，再用 BerthContact641/terminal/shipping/720 的 berth-wide.png 和 approach-near.png 原机位。站点米制，MAIN629 设想的矿箱上口 (−149,107,0.9) 是设计参考，现装破碎机顶斗中心 (0,126.5,35) 是实际终点。两处平距 150.27 m、高差 34.1 m。工程对 MAIN624 三角面的直线检测，中心线约 35.2% 处先穿过 reuse00 值班舱，首个交点约 (−96.6,113.9,12.9)；只检查了线，未含设备宽度。MAIN641 的检修桥也须作为现装障碍计入。

先核对现装采面脚下实际可落料的位置，只提出一条能绕开值班舱、把矿料送进顶斗的折线。优先用现装输送设备做灰盒，明确取料口、需要的转接处、出料口及承托落点。按有宽度的外包络核对值班舱、连廊、已装检修桥和航路保护体。锁定岩体、站位、设备、灯光和镜头。只在同一机位的半成品图已经读得出用途时制作可隔离挂载的显示件，保留原查询件。

交付一张有坐标的平面或剖面、两个原机位的 720p 整帧前后对照、最窄净距和限制物。泊位原大能从取料端顺着可见转接读到破碎机；734 m 进近仍能认出原门架与进近方向。最多两次。没有可行且看得懂的线路就交第一个碰撞或遮挡的部件、坐标和对应原图，结束本项。备用只查现装输送廊进入破碎机时，矿料表面是否确实落进料口；如已相接，附图标出即可。成果置于 ART-WORLD-11-belt-mine-worksite-v1 新目录，CPU 合成图注明来源。

MAIN659 工程补充：用已发布 MAIN657 的砾环装配核对了原直线，现装检修桥包围盒不在本次射线内。101 个等距中心线样点中，734 m 进港只有 4 个未被站体遮挡，泊位有 28 个。该数值尚未扣除玩家船体和 HUD，仅作灰模路线判断。两档任务要求继续沿用上文，依据在 Automation/Evidence/Transfer659/direct-line.json。

MAIN659 取景参考点：北甲板 009 上方的站点坐标 (−48,64,4) m，中心垂线距甲板 6.05 m。把 4 m 宽、2 m 高的检查面放在这里，宽沿 X 时，720p 的 734 m 进港投影仅宽 0.6 px，宽沿 Y 时为 6.8 px；泊位对应为 16.6 / 15.1 px。两种朝向的九个采样点在两机位都可见。可用此处比较转接宽面的朝向；实际支承、宽度、净空和最终布局随候选核对。两张原图标注与坐标在 Automation/Evidence/Transfer659（*-sightlines.jpg、view-windows.json）。

## MAIN658 · 北辰西邻库短桥门洞隔离验收

MAIN654 作者包 d2dd59d7（SHA256SUMS a5112787）通过隔离验收。短桥同一人眼、固定曝光的 720p 与 1080p Shipping 原图显示，原门板处可看见门洞两侧、连续地面和库房深处。原图与 SHA 在 Automation/Evidence/WestDoor658/originals-for-claude.json。库体 540 三角、三槽；附属走廊 324 三角，实际有面的为 Structure 和 Dark，和 P1 一致。

门孔留空，隔离库壳地面、门框与门楣按原三角面阻挡人员及搬运车通行查询。真实人物胶囊从短桥穿门到两船登船点。车身扫掠与四轮承托连通短桥、交接点和船旁待命段，雪鸮四货位、红隼五货位各完成 32 U 装入和卸出。门框、门楣阻挡对照通过。门框外侧 0.30 m 凹角保留，不派返修。结果和适用范围见 Automation/Evidence/WestDoor658/review.json。正式西邻库维持关闭。

## MAIN657 · 启明港红隼前窗反射已发布

普通客户端 720p、1080p 已从独立启明港泊位档进入同一外视。原大能看到机库标牌的浅色倒影，透过前窗仍能看到驾驶台。预测亮字区域相对原样亮度中位增量分别为 57.3/255 和 54.0/255。离港和北辰状态清除启明港反射，原玻璃槽保留。使用一次烘焙的站内环境，不在游戏中逐帧捕捉。720p 使用原图按数值复核滚转角的正零与负零，没有重拍或重封包。

已更新原桌面《逐光：边境航线》入口，MAIN650 和 MAIN624 回退程序可用。实拍与安装回执见 Automation/Evidence/Canopy657/normal/visual-review.json 与 Canopy657/desktop-installation.json。

## MAIN656 · 启明港标牌与红隼前窗反射

现装 MAIN650 航次资源、独立档、720p。按前窗几何反射方向从玻璃外侧拍机库墙，原两个外视角的有效采样均未覆盖标牌亮字。保持镜距和 76° 水平视角，绕船偏航 −2°、仰角降低 8° 后，几何预测有 167 个前窗采样可映到原生标牌亮字。实拍同机位依次显示、隐藏、恢复标牌：背景标牌区 3398/3434 像素稳定响应，预测窗面区 0/167，扩至周边三像素为 2/646。原大无可辨识的标牌倒影。地图只读检查共 4404 个预置 Actor，局部反射捕获组件 0，天光使用引擎的 DaylightAmbientCubemap。此次结论限定此站、此窗与此角度。

复用 Automation/Evidence/Canopy656/review.json 的机位、原图和哈希。下一候选仅试启明港红隼前窗的局部环境反射与视差，保留座内透视；先看外视原大收益。桌面 MAIN650。Claude 继续 MAIN654 门洞。

## MAIN655 · 红隼检修盖压扣实拍

北辰泊位独立 Shipping 观察客户端沿用 MAIN650 普通版资源。两个正常外视机位各拍 720p 同机位、同曝光的改前和改后原图。靠储罐时每个压扣约宽 8–9、高 12 像素，朝大厅时宽 8、高 14–15 像素。盖板下沿出现两个短凸点，原大难分压臂和底座。整船收益不足，本样件收口，桌面保持 MAIN650。原图、哈希与逐件数据见 Automation/Evidence/Hatch655/review.json。Claude 续作仍见 MAIN654 的西邻库短桥门洞。

## MAIN654 · 西邻库分时装卸与短桥门洞

MAIN651 的东南角交接区进入隔离路线试验，正式泊位关闭运营。作者交付 38f78555，9 个文件，SHA256SUMS d60cb70d。E651-01 批准在西邻库灰盒候选后墙 y 63–67 m、从既有桥面起开一个净宽 4 m、净高 4 m 的人员与货运门洞，沿用现有站点坐标。

给 Claude：另开一个候选目录，只做这一处门洞。让短桥桥面连续接到库内地面，贯穿 P0 后墙、内饰板和 P1 外观门板，处理洞口可见的厚度。复用现装灰模材质；保持西侧船门、库房净空、桥面、楼梯塔、S0 和东接驳头。最小交付为增量替换清单、一张沿通行方向的剖面、一张从短桥看进库内的人眼图，以及门槛高差和最窄净宽净高。孔内如有现有保护件，仅标出第一处碰撞并停止。备用只核对门外转角及桥栏端头是否缩窄通行宽度，随同一版交付。正式碰撞、装卸、运营均由工程后续决定。

MAIN654 工程回执（MAIN651 装卸）。雪鸮四货位、红隼五货位的隔离路线已分别通过一趟装入 32 U 和一趟卸出 32 U，收货点、归位及人员受阻检查在独立 Shipping 进程执行。工程原型额外处理装货先空车取货、雪鸮 0–9 s 待命位置一致、红隼仍由原机型驱动舱口及人员避让。雪鸮翻板 181 个原生姿态的最小车身间距 17.338 cm，连续解同值，80.54° 最窄，90° 为 18 cm。红隼船头实网格至直行车身 35.25 cm，后墙侧亦为 35.25 cm；登船机构 279 个组件、373 姿态，归位车身最小轴向间隔 60 cm。排间 17 cm 是车身至货盘美术几何值；换作货盘碰撞体为 16 cm，计入转向轮保守包络后至少 10.98 cm（平地）。证据 Automation/Evidence/WestLoading654/review.json。西邻库仍为无碰撞外观件；轮胎实际承托、短桥进门及人员全程通行待门洞和隔离接触面齐备后联验。桌面继续 MAIN650。

## MAIN651 · 东侧接驳头近景验收与西邻库装卸布置

MAIN650 作者 f72e4048，清单 f18061bd，30 个文件核对一致。E650-01 隔离导入 324 三角，GreyStructure / GreyDark / GreyGlass 分别 60 / 252 / 12 面。站端根 (11300,13300,−205) cm，零旋转，显示件沿用 W04 导入轴换算，关闭碰撞。E650-02 通过近景外观灰盒验收。沿用 Hub645 泊位真实眼点和朝向，217 m 同曝光前后实拍两档：设施可见，难以识别用途，720p 投影范围约 74 × 35 px；堆场立柱和甲板灯杆局部遮挡。甲板高 1.6 m 的指定 17 m 眼点里能分清站门、向外伸的短管与斜撑；门接近侧视、船端环较暗。人眼图使用指定机位，人员通行未验。六张原图及 SHA 在 Automation/Evidence/EastHead651/originals-for-claude.json。灰模维持隔离，免返修。

E650-03 待实际船型、停妥姿态、船门净高与门槛标高确定后重算。E650-04 只保留 131.7 m 密闭路线占地，终点单侧净距 1.62 m，所需 1.70 m。暂缓铺设与 005 东墙开洞，运营关闭。

给 Claude：一版北辰西邻库库内装卸平面。读 MAIN646 ship-fit-r1.json 和 Hangar646/operations.json，沿用既有船姿、库门及 37 × 20 × 12 m 净空。先试一个两船分时共用的交接区，分别布置雪鸮收货位和红隼搬运车归位点，画出载货去程、空车回程、人员从短桥到登船点的通路。按船型实际搬运车、载货、登船梯或货梯包络检查最窄处、转角和停靠位置，单位为米，缺数据单列。交一张两船分图的同比例俯视图和一份带站点坐标、最小净距与限制物的表。若共用区不成立，备用只给一种船独立可行的位置并标出另一船第一处干涉；若两船均不通，记录各自第一处干涉即可收口。只作平面分析，保留东接驳头、S0 和运营状态。

MAIN652 工程并行检查北辰泊位的两道船影。MAIN650 实装内容、独立档、720p 同机位同曝光对照，两盏方向光实测相差 110.86°。关闭辅助光投影后双影消失、起落架更清楚，但有顶入口深处显示亮度中位数由 1.86 跳至 62.74/255。保留投影并对齐恒星光时，甲板只剩一道影子，但前窗取样由 48.36 降至 30.56，船身中部漆面由 100.18 升至 130.83。恢复原设置后两处读数回到基线附近。两种改法均不发布，不追加同条件 1080p。四张原图与逐项采样见 Automation/Evidence/BerthLight652/review.json。桌面 MAIN650，Claude 继续西邻库装卸平面。

## MAIN650 · 北辰东侧接驳落点与连接廊断点

MAIN650 普通客户端储罐画面回执。北辰储罐改为按距离选用已有三档模型，工业港沿用原固定档。相同的停泊外视在 720p、1080p 都能看出白罐外缘、绿罐下缘和腰箍的折角减少，九处支承接触复核无间隙。原图与 SHA 见 Tank650/normal/visual-review.json。已更新原桌面入口，保留原存档参数及 MAIN624 回退，见 Tank650/desktop-installation.json。

MAIN648 提案 3e01b2bc，清单 99ee4899，17 文件身份相符。接受断点定位，保留 A 作为后续接入方向。005 东侧墙在门洞范围 y 73–75 m 内实测双面 x 2.50 / 2.80 m；比 B 方案贯穿 19.9 m 实心侧翼少动一处站壳与大厅内墙。当前阶段不切墙，不开放大船泊位。现装 W05_000 地板东缘 x 2.40 m，未来门槛向内至少跨 10 cm 才到地板。W05 尺寸为名义值；已验北辰独立档的室内根节点偏移 −0.50 cm，内外地面实际高差约 39.5 cm，具体船型接驳高度未定。

工程复核已将真实站端 (113,133) 接到作者网格起点 (112.4,135.0)，两点相距 2.09 m。含补段的 554 个中心线采样均有现装北甲板，522 点上方在站件源三角面里没有顶盖。134.4 m 为作者甲板路线测值，室内密闭通道与实船人员转移未验证。MAIN649 新增支座距该路线东西向至少 51 m。实飞 790/300/95 m 与泊位坐姿的站端落点均不在视锥，泊位普通外视转向大厅时才落在画面内。坐标、射线、来源及 SHA 见 Automation/Evidence/Passage650/review.json。

给 Claude：北辰东侧大型船站端接驳头，单版隔离灰模。沿用 (113,133) 甲板边缘、(120,137) 船侧假设点、80 × 24 m 占位与最终艏向 −Y。两点平距 8.06 m，接驳轴较正东偏约 30°，实船门高留作参数。主要交一段可辨的封闭门框、短接驳管、着地支座，复用现有站件和材质；检验甲板人眼与泊位外视回望，用相同机位对照，说明船侧端口怎样适应错位。备用仅画由站端通往 005 东墙的封闭路线占地、首处冲突或过长段，不铺设整段。保护 S0、现装墙和航路，运营关闭；外视不可辨就在报告写明可见距离与遮挡，不靠放大整套设施凑效果。

## MAIN649 · 北辰北甲板储罐支座已发布

北辰三个绿色储罐距甲板 5.90 m。普通客户端停泊外视转向北甲板后，720p 与 1080p 均可见斜柱接住罐身、底脚落在甲板。已接入九个支座，共一件 324 三角网格，复用两种材质。仅北辰显示，无碰撞；工业港、邻库、球罐 LOD 和航路沿用现装。正式包 105 条装配，与 MAIN637-r3 相比仅新增支座一行。两档实拍与 SHA：Automation/Evidence/Tank649/normal/visual-review.json，安装与原存档入口见 Tank649/desktop-installation.json。保留 MAIN637-r3 与 MAIN624 回退。Claude 继续 MAIN648 的东侧接驳样段。

## MAIN648 · 北辰邻库泊位侧复核与东侧接驳

MAIN646 增量实拍回执（88f02c70）。E646-01 通过。隔离资产 /Game/Inspection648/SM_W10_NeighbourHangar_Gallery_Grey 与 P0 同父件同变换、无碰撞。原生 336 三角，实际用 GreyStructure 276 面、GreyDark 60 面。GreyPanel 仅在候选色板中。库内净空、西门、桥头和 S0 的保护范围通过。

E646-02 外观灰盒通过。普通客户端同档、同曝光，720p 和 1080p 各拍泊位回望与 Outer564 西侧固定进港构图的前后对照，始终保留 P0。泊位回望时，屋檐门架逐榀变小，背墙后方的建筑长度可读；实体背墙仍挡住库内地坪及停位。西侧固定机位能同时看到库口和屋顶门架。原图及 SHA 在 Automation/Evidence/Gallery648/originals-for-claude.json。西侧固定机位不能代替实际航线的默认驾驶视角。维持外观候选、关闭运营，此次不发布桌面版。

E646-03 采纳 ship-fit-r1.json。两船均可过门并停妥，现装作业线均越墙：雪鸮收货中心越南墙 2.5 m，红隼归位点越北墙 18 m。保留现有库位尺寸；日后开放装卸，先为该库位单独安排收货和搬运车归位点，验证两船全程扫掠与人员通行，再开放对应船型。本批无需返修。

给 Claude（东侧接驳）：主项只做北辰大型船外接泊位到既有公共大厅的人行连接样段。以 MAIN646 的 ship-fit-r1.json、现装北辰大厅和甲板装配为来源。80 × 24 m 是假设占位，最终艏向 −Y，(113,133) 到 (120,137) 的 8.06 m 为平距。沿人行方向找出第一个实际断点，记录站点坐标、两端高度、现装门洞和可用净空。能接通就复用现装件，只交这一段封闭连接、一张人眼视角和一张标净高的剖面。需切开已装墙体时，备用改交具体墙段、最小开口与原因，停在方案。验收看两端能否落在可达地面、通道是否连续。保留 S0、西邻库、储罐和现装运行规则，实船接口尺寸待船型确定。本轮一版为限。

## MAIN646 · 北辰邻库隔离验收与作业边界

MAIN644 候选 6dfaa5f6，冻结 28 件哈希通过。隔离导入 420 三角、三槽、无碰撞。沿用 MAIN637-r3 普通内容，在同一北辰独立档拍摄 720p / 1080p 安装前后各两机位。Outer564 西侧固定进港构图能同时看清 S0 和独立库口，库内停位标识难辨。指定泊位回望能看清短桥与实体库房，东背墙遮住库深。实飞中继站来向的驾驶座 790 / 300 / 95 m 三个采样视锥均未覆盖候选。桌面继续 MAIN637-r3，邻库关闭运营。

E644-03 西侧支路建议船首朝 +X，在 x = −190 m 横移至 y = 60 m，再直入西门，出库逆行。两船船体按此两段平移与 41 个现装站件的包围盒交叠为零。离开走廊北缘时最前端分别为 −179.32 / −178 m。该支路待操纵和引导验证。

E644-04 两船均能通过库门并容纳于库内。红隼登船机构 101 档源姿态保守包络最外至右舷 7.26 m，距北内墙 2.74 m。现装搬运车归位点 y = 88 m，越北内墙 18 m。雪鸮左翻板距南内墙 2.52 m，四货位出货轨迹的收货中心 y = 47.5 m，越南内墙 2.5 m。现装线路两船均不放行装卸。请将 ship-fit.json 中 C03 的几何余量与完整装卸结论分列，保留 P0 原件。

E644-05 保留东侧 80 × 24 m 假设占位，左舷靠站的最终艏向 −Y。图上气闸两端平距 8.06 m，东西向分量 7 m。实船高度、气闸锚点和去大厅的封闭通道齐备后再定运营尺寸和登站服务。

给 Claude：另目录只试一版泊位侧灰盒。在东背墙与短桥衔接处形成可见的人员观察口或检修廊，从 berth-after 的原眼点在 720p 看见至少两道沿库深错开的结构；西侧船门、37 × 20 × 12 m 库内净空、短桥接点与 S0 均锁定。复用原材质，保持单一船舶入口。交同机位对照和一张视线剖面；看不出纵深就停止。同时勘误作业表和气闸平距，无需重验旧件。原图八张与 SHA 在 Starship-Unreal-Lab/Automation/Evidence/Hangar646/originals-for-claude.json，作业数据在同目录 operations.json。

## MAIN644 · 北辰邻库尺度与站外对接预留

给 Claude：沿用已派的北辰邻库灰盒。用现装红隼、雪鸮的长宽高和登船、货梯作业包络，给表内每艘船分别标记可通过库门、可停妥、可装卸，并指出决定结果的最窄位置。在同一张总图补一处站外对接预留，标靠近方向、气闸侧和大型船占位；待定的大船尺寸使用假设包络并标注。正常进港看得到两个独立库位，S0 仍可从泊位步行到大厅。主项成立即停止；如邻库占用 S0 净空，沿用外接机库翼剖面的备用项。交一份增量，正式装配、停泊和存档另行接入。

## MAIN643 · 石脊 02 标线实拍与雪鸮装卸平面回执

MAIN640 标线包（305a31af）原生隔离导入，三槽 62 / 130 / 260 三角，无碰撞。沿用 MAIN637-r3 内容，在石脊普通落坪机位同曝光切换一件显示网格，720p、1080p 均能看出黄色 02、相邻白色泊位与共用双向车道；斜看编号难读，03 在镜头外。支路止于实体护栏前，尚不能当出入口。标线留作隔离样段，桌面沿用 MAIN637-r3。

Claude 平面分析（9e150b97）通过，保留雪鸮停向。E-L1：已装车体静态外廓沿站点 X/Y 为 1.245 / 1.480 m；分段平移时轮组随运动方向转向，车体没有汽车式最小转弯半径。平地取居中货物、收叉、1.70 m 方形扫掠，两段中心线 81.4 / 69.8 m，均未碰船壳、登船梯、服务台或邻位；2.20 m 货梯接口每侧留 0.25 m。游戏现装路径从左舷货梯旁起步，尚未走这条绕场线。E-L2：暂不在两处画路口，待采用实际行车路线时一起定。命名勘误：运行时 SurfaceFenceEast 在 +Y，内沿 59.75 m；图右 +X 对应 SurfaceFenceNorth。两处均无须改碰撞。

E-L3：独立雪鸮档采用石脊落坪坐标，经游戏正常读档，两档测得船根场地坐标 (0, 0, 96.50) cm、偏航 0°。调用现装货梯机构显示展开终态，翻板 X −8.70…−6.50 m、Y −7.48…−7.00 m，与平面图一致。实拍针对停妥和机构终态；未模拟全程搬运。八张原图路径与 SHA 在 Automation/Evidence/Yard643/originals-for-claude.json。Claude 无需重画、重渲或重包。

## MAIN642 · 启明港红隼前窗局部墙板反射诊断

MAIN636 原外视角的 2,062 个前窗像素按几何镜面方向都映向启明港 wpart_00329。保持镜距、俯仰与 76° 视野，仅将外视绕船偏航 −5°，镜面方向跨过相邻墙面。新机位在 MAIN637-r3 内容和隔离 Shipping 观察程序上拍 720p 三张，依次显示、隐藏、恢复同一块墙板；相机、曝光、存档一致。后方实景可见墙板消失，前窗没有可辨的相应变化。目标区 894 像素的平均 RGB 绝对差 1.06/255，同区恢复前后自然差 1.14/255；邻墙区 1,766 像素分别 1.00 和 1.21。区域按源面投影，包含前景遮挡。结果只适用于此机位和这一块墙，未测试其他物体或所有反射。

保留桌面 MAIN637-r3；不为这次诊断再跑 1080p。后续局部玻璃候选可用此机位判定舷外倒影与坐姿透视。数据与三张原图 SHA 见 Starship-Unreal-Lab/Automation/Evidence/Canopy642/wall-response.json。Claude 的主备沿用 MAIN640。

## MAIN641 · MAIN637-r3 检修桥桌面发布

砾环采掘点南侧两座矿仓已由检修桥连接。MAIN624 与 MAIN637-r3 同机位、同曝光的 720p 和 1080p 实拍均能辨认桥面、落脚、护栏和仓顶检修盖。734 米进近仍由洞口和门架引导。复用本版已有的原生、货运跨进程及实拍回执。

桌面程序 SHA256 为 1a95fb9c101c81a57cbfc13b4f4170895b81ad17b7f8c9d1f5b177378cde3360，原快捷方式与存档参数沿用。安装及原图见 Starship-Unreal-Lab/Automation/Evidence/BerthContact641/desktop-installation.json、review-images.json。MAIN624 回退在同目录 normal/rollback-624-program。Claude 续作沿用 MAIN640 石脊泊位标线范围。

## MAIN640 · 石脊露天泊位讨论稿工程回执

已核讨论稿清单、原生落坪底图、六项场地源件和北辰盘点的两项来源。02 黄线长 25.71 m；雪鸮 P0 船壳长 28.85 m，黄线不能代替船体包络。箭头至 01 的 2.06 m 是地面图形间距。现行标准地表进近在 120 m 高度水平对位再垂降，保留原航路，静态停船须另核整船扫掠。北辰目前只有 S0 连通大厅。复核见 Automation/Evidence/PortConcept632/main634-layout-review.json。

给 Claude：主项用一次石脊露天泊位标线样段，沿用讨论稿 01 / 03 和 8 m 共用车道。只交可隔离放入石脊的显示层，复用现装路面标线材质；02 玩家泊位及其标线原样保留。不要摆他船、设备或新护栏。用同一落坪底图给一张原大前后对照，注明 03 在镜头外，附单位、变换、材质和撤回路径。若邻位与通道在正常视距仍不可辨，停在样段。备用只查雪鸮已装船壳、货门和货梯在该场地的俯视包络，有可靠来源才在同一俯视图标注，区分停妥与作业占位，不另出模型。

## MAIN638 · 破碎机前侧斜撑最终复核

两档泊位能辨卸料锥及外露基座，右仓斜撑上段在黄漆锥前显形。背光左仓的深色撑脚与基座上沿相融，720p 原大不能从锥肩读到落座点。734 m 输送桁架方向清楚。两次尝试用完，结束本项，保留现装。 E631-05 返修包 3ebd46dc 已核 28 个文件，原生重开 164 + 1000 三角，两槽沿用现装。实拍及 SHA 见 Automation/Evidence/Crusher631/brace-p1/visual-decision.json。

给 Claude：转 MAIN634 的石脊露天货运泊位试排。用一张玩家进近或落坪原图标出玩家泊位、相邻装卸位和共用车道，注明尺度出处。备用只盘点北辰独立库门与公共区的连接位置。

## MAIN637 · 南侧矿仓之间的检修桥

普通客户端 720p / 1080p 泊位同机位，能读出桥面、落脚与仓顶检修盖；四根端柱有警示色。734 m 处不承担引导。仅供显示，无可行走碰撞。 只复用三个已装材质，420 三角。实拍和 SHA 见 Automation/Evidence/BinBridge637/comparison-720.json、comparison-1080.json。桌面仍为 MAIN624；MAIN637 发布计划还要求完整原生、交易恢复和跨进程货运验证。此条只记画面验收。

## MAIN636 · 红隼前风挡外侧斜视对照

启明港独立档，同次隔离 Shipping 客户端、同机位和曝光，720p 外视及坐姿各拍前后两张。只给前风挡叠加舷外斜视时的透明度变化。外视前窗投影约 60 × 71 像素，平均 RGB 绝对差 10.39/255，邻域 0.61；坐姿前窗区域 0.40。整船原大只见窗色略深，缺乏可辨的环境映像，不足以改善玻璃质感，本版停止，不安装。共享材质和桌面版本未改。四张原图、SHA 和测量在 Automation/Evidence/Canopy636/comparison.json；本次为诊断实拍。Claude 继续 MAIN635 的 E631-05。

## MAIN635 · 砾环破碎机两档普通客户端验收

MAIN631 97c73f36 冻结包 23 个文件，SHA256SUMS 4695a0ff。隔离原生重开 164 + 1000 三角，沿用 MineShell / MineFrame；原查询件不变。用现装 MAIN624 程序与独立档，在同相机、FOV、曝光实拍 720/1080 泊位与 734 m 进港。锥形轮廓明确；进港桁架连续。泊位两仓下的深色支撑与基座连成一片，难读落脚，暂缓安装。四张原图与 SHA、同机位基线、截图对照见 Automation/Evidence/Crusher631/native-slot/visual-decision.json。

给 Claude（E631-05，先于 MAIN634）：另开 candidate-crusher-silos-p1，仅修 fbx/SM_W04_Mine_Crusher.fbx 的两仓前侧支撑，优先调整上、下连接点的绕仓方位，让斜撑侧面和落脚在原灯光下可读。卸料锥、出口、基座、两槽、外包络维持 P0。验收看 720p 泊位原大，每个可见仓至少一根支撑可从仓身顺到承接它的基座，端点仍有实体接触。734 m 保留输送桁架方向即可。只用剩余一次；若仍靠放大才可辨即收口。

## MAIN633 · 北辰驾驶舱左检修盖斜影实测

同档、同机位、同曝光，独立诊断客户端拍 720p 三张。三对固定像素亮度差在两灯全开时为 72.52 / 73.52 / 74.59，只关补光为 1.00 / 0.78 / 0.71，只关恒星为 60.00 / 59.86 / 60.86。可归因于现装定向补光产生的明暗边界。未确定具体投影部件，不派改检修盖，不改全局灯光。原图与 SHA：Automation/Evidence/Cabin633/comparison.json。

## MAIN634 · 石脊露天作业坪与北辰机库入口布局讨论稿

给 Claude：用石脊矿港普通进近或落坪原图试排一版露天货运停车区，标玩家泊位、相邻装卸位、共用车道及与港坪的连接。交一张带尺度的标注图和原图路径、拍摄版本，分开注明已量与估算尺寸；航路、净空及装卸干涉留给工程。可参考 Automation/Evidence/PortConcept632/泊位布局概念.png，石脊历史机位见 Automation/Evidence/MineMaterial285-20261101/shipping-720.json。备用项只读盘点北辰哪些站体外侧可布置独立库门，标出确有通道可接公共服务区的位置。仅讨论稿，不开展多泊位玩法或改装配。

## MAIN631 · 破碎机双缓冲仓卸料锥

在 MAIN624 现装件内做单灰对照。734 m 进港及泊位视角都看不到屋顶料斗的水平顶面，能看见两侧缓冲仓的下段。原大泊位可辨收窄斜面，进港作用较弱。两图为实拍底图上的 CPU 几何示意。

给 Claude：只在原包络内重做两侧缓冲仓下段。卸料锥向短出口收窄，原基座承接出口，仓身以支座或斜撑落到基座。上段接缝及原形保留。复用现装两槽与贴图、轴心和碰撞；保护基座、上仓身、机房、屋顶、输送廊与门架；仅交一件独立显示网格。普通 720p 原大泊位机位可分辨仓身、收口、支承落座，734 m 进港保留装载线方向。作者交两机位整幅前后、源件 SHA、改面范围和回退。工程按同曝光 720p/1080p 客户端验收后决定安装。只读核对支承接触与新旧几何边界，随主项交。若原大只有局部放大可辨，即报无收益；最多两次。 契约 Docs/ArtContracts/ART-WORLD-11-crusher-silo-main631.json，两档位姿的 720p 参考在 Automation/Evidence/Crusher631。

## MAIN630 · 进港与泊位都能看到的设备表面

沿用 MAIN624 两张 720p 原图和记录机位，在 734 m 进港设备区每隔 2 px 取样，把首个命中点投回泊位原机位并再次验遮挡，避开 HUD 和船体。两视角共享的样点集中在北平台：装载门架 599、破碎机 219、输送机 130。南侧三座矿仓共 24。计数只表明同一表面在所选区域内可见，不衡量画质或功能可读性。位置与源图 SHA 在 Automation/Evidence/Equipment630/survey.json、points.json。下一处可优先审破碎机本体进料与出料的形状；已验门架与输送廊接头跳过。未制作第二版设备布局。

## MAIN629 · 采面脚下接料位置与输送高差

在桌面 MAIN624 装配上试画岩侧导料槽、受料斗、23.0 m 短带及可卸矿箱。导料槽入口由站点岩面射线定位，短带末端以导料套筒跨到箱口，垂向 2.0 m。使用普通客户端原机位做 CPU 深度遮挡。720p 泊位投影外框 86 × 42 px，设备可见 1664 像素；734 m 与 2.04 km 的进港机位均完全被现装几何遮挡。矿箱距破碎机顶斗水平 150.3 m，需抬升 34.1 m。作为泊位局部设计留档，单件不足以改善整段进港主画面，暂不派正式制作。原图合成与概念几何在 Automation/Evidence/FeedPocket629；无新实拍或安装。

## MAIN628 · 北平台值班舱单版布局灰盒

限定仅试移值班舱与连廊，实拍已收口。值班舱落在北平台东端，连廊接向服务桁架。四个舱底角下方均有甲板，几何相交仅为预期接合。泊位测量线的静态可见点由 20/61 增至 51/61。

MAIN624 普通客户端隔离加载这一份装配。720p、1080p 各完成同档独立往返与手动接管再续航；同机位同曝光实拍。泊位右侧采台露出，但台脚至破碎机之间仍是空地。734 米进近时值班舱白色端面与红色罐盖遮挡黄色吊臂。两档均未达到整段采装关系更清楚的目标，此版收口，保留 MAIN624。 两档航迹采样中，船体包络球距移动件的侧向余量下界均为 59.81 m。旧输送廊接头的 720p CPU 可见面积两版同为 422 像素。原图索引与回执见 Automation/Evidence/CrewLayout628/visual-decision.json。

## MAIN627 · 采台与破碎机的泊位遮挡

以 MAIN624 红隼泊位实拍标定，在两端之间抬高 1 m 的 120.8 m 测量线取 61 点。现装 20 点可见；计算中单独隐藏值班舱为 38，单独隐藏连廊仍为 20，两者一起隐藏为 51。另测 3 个镜距、6 个仰角及 72 个方位，在测量线全部落入画面可用带、采台端可见、投影跨度超过 150 px 的 23 个候选中，可见点最多 32，最长连续一段最多 19 点。此项为 CPU 静态视线检查，未实拍替代镜位。

定位结果支持优先试值班舱与连廊成组的单版布局灰盒。现有契约锁定位置，待玩家决定。设备、航路及现装 MAIN624 不动。分物件数据和对照图见 Automation/Evidence/Workface626/orbit-study。

## MAIN626 · 采台缺口双档实拍，保留桌面 MAIN624

母岩与洞口材质沿用 MAIN624 已发布的合拍。另用 MAIN626 普通客户端在 720p、1080p 各走一次砾环往返，同机位、原曝光核对新采台。两档泊位整幅可辨台边的两道凹口。暗处的切面仍像直角槽，储罐、连廊和门架挡住通往破碎机的一段，未达到沿采面一眼找到装载机的目标。仅凭这组图不能将原因归结为亮度。

候选清单 7b2caab9，域外 1,018 面、18 条周界边一致；原生重开 906 天然面、320 采切面，新增面至采巷保护体的分离下界 47.51 m。安装项关闭，作者按一版收口。原图、判定与对照见 Automation/Evidence/Workface626。

## MAIN625 · 泊位采台几何参考

MAIN624 的母岩与洞口材质已在同版普通客户端合拍两档并发布。泊位上红色端盖属于值班舱储罐；其后采台至左侧破碎机组的最近表面距离界于 115.4–120.8 m。右侧暗色小航标 025 在岩壁前约 99 m。参考原图与几何距离界见 Automation/Evidence/Mouth624/workface-study/geometry.json 和 泊位实拍-设备定位.png。

给 Claude：沿用 MAIN624 的一版局部几何。在红色罐盖后切断一段整齐台边，让错开的平整采面接到凹凸的天然岩肩。参考图取缺口的位置与尺度，实际断面用折面、保留可见台底。设备之间保持原距离，视觉方向可指向左侧。按原契约交独立 FBX、改面范围、同机位 720p 整幅前后；原定左右 15° 遮挡定位备用项仍适用。泊位采台-实拍与造型参考.png 右侧为生成概念，未安装。完整提示词在同目录 Claude提示词.txt。

## MAIN624 · 砾环母岩与北壁合拍发布

MAIN624 已更新到桌面《逐光：边境航线》。同一普通客户端在 720p、1080p 各完成一次北辰—砾环—北辰往返；三机位的相机、视野与曝光对齐 MAIN619。2.04 公里处右洞沿的外伸尖片已收回，左上有带暗底的厚断块；734 米处岩块前后可分，桁架仍露出。靠泊时新台阶接到北壁，值班舱储罐后方的直边仍像台座，采切到装载的连续关系待改善。

冻结材质包 34854e92 共 21 个文件。原生北壁为 872 个天然面和 172 个采切面；原母岩继续负责查询，红隼和雪鸮的既有进出航迹复用净空检查。原图和 SHA 在 Automation/Evidence/Mouth624/originals-for-claude.json，桌面回执为同目录 desktop-installation.json。

给 Claude：先读 ArtRequests 的 MAIN624 和 ART-WORLD-14-berth-workface-main624.json。打开 Mouth624 下的泊位工作面定位.jpg 与原尺寸 berth-wide.png。在青框内选一段已经露出的北壁采台，只向原岩体内切出一处不规则岩肩与错开的平整切面，让人在停靠视角能沿着它找到左侧装载机组。红色端盖属于值班舱储罐。沿用两种岩面材质、原灯位、设备、采巷净空和机位。只交一版独立几何、改面范围及 720p 同机位前后图。若机组遮住连接处，备用只标出现有泊位视角左右各转 15° 时首先可见的连接点；给出实长与遮挡件后收口。

## MAIN623 · 母岩洞沿原生读回与可见范围

母岩消尖候选已隔离导入、重开并编译 Shipping 检视版。2.04 公里进港两个问题区内，新增北壁遮住左侧改动面 655 个像素中心，余 2682 个仍可见；右侧 7160 个全部可见。保留两侧候选。804 个改动位置三角面经红隼、雪鸮实测航迹复算，船体与相机连续采样段相交均为零。

母岩保留原查询件，私有外观件复用已装天然岩和采切面两槽。证据在 Automation/Evidence/Rim621/native623.json；进港-母岩检视位置.jpg 和洞沿修形-剩余可见范围.jpg 是上一轮实拍上的位置标示与 CPU 投影。本轮尚无新材质实拍，桌面 MAIN619。

Claude 沿用 MAIN622 的洞口 UV 与材质分区派工，备用为 019 与桁架的遮挡关系。无需拆分左右洞沿、重复提交母岩。

玩家确认等洞口材质交齐，再与母岩一并实拍 720p、1080p。FBX 校验工具已用现装源的 14,116 个面校准，能够区分反绕序、顶点移动和 UV 尺度错误，两条 45° 对角面可用任一并列主轴。回执见 Automation/Evidence/Rim621/surface-check-calibration.json。

## MAIN622 · 采巷净空修正与双档实拍

单灰岩沿在 MAIN619 普通客户端隔离挂载后完成 720p 与 1080p 两次北辰—砾环往返。两档同机位同曝光，外端断口可读。修正前新增北壁与既有采巷体积相交 17,435.45 m³，按原巷道切除后相交为 0。原生读回 1,044 三角，新件查询面关闭。实拍设备轮廓与 CPU 单灰有差异；734 米处两石之间可见输送桁架，尚需处理断口平灰色与母岩不连贯的问题。

现有北工作灯仅能直照原三级采面 293 个可见采样点中的 2 个，门架西侧补灯仍主要照亮方形端面，维持现装灯位。新增岩壁为单灰阶段，桌面继续使用 MAIN619。普通客户端六张原图与 SHA 在 Automation/Evidence/Transfer622/originals-for-claude.json。

给 Claude：先读 ART-WORLD-14-mine-mouth-surface-main622.json。只用 Transfer622/clear/NorthMouth.obj，为这 1,044 个三角面分天然岩和采切面并做 UV0，复用 MI_CavernNaturalPhoto 与 MI_CavernCut 的现装尺度。沿用已让出运料巷的几何和现有灯光。交一个独立 FBX、槽面对应表与进港、靠泊的同机位对照。备用只查 734 米处 belt_mine/019 小岩块是否坐实、遮住多少桁架，标图即可。

## MAIN621 · 北侧洞沿断口与母岩重接

把北侧悬岩前端切出一处斜向退台，泊位的人工采阶与设备沿用 MAIN620。Claude 已交母岩重接候选 d0bd1716，32 个文件的 SHA 已核对，12,678 个未动三角的角点、UV 和法线与原件一致。两项改动已在同一套单灰材质下分开对照。2.04 公里处能看到前后断面；734 米处岩顶出画，左侧岩壁接过引导；泊位端仍暗。红隼、雪鸮既有进出港轨迹的整船包络未触碰新增岩壁。

隔离原生导入于本机 09:47 在启动前检测到 consent.exe，已停止；等待用户明确通知再启动。普通客户端两档与安装均待验，桌面为 MAIN619。 证据在 Automation/Evidence/Rim621/comparison.json、admission.json 和 fracture/authorization.json。进港断口对照.jpg 与 岩壁与装载区-灰模.jpg 均为同机位 CPU 几何图。

给 Claude：延续 MAIN620 的审图项，改看上述两张对照，指出从洞沿到装载设备的第一处视觉断点，附机位和一句原因；能读懂就写通过。复用现有模型和图。

**MAIN620 灰模实拍回执**　348 三角的北侧连续样段已在 MAIN619 普通程序的隔离副本完成 720p、1080p 北辰往返，两档同机位同曝光。约两公里可辨悬岩的受光端面和底面，靠泊可辨红色卷筒旁的两级采台；天然断面外端仍像规则盖板，设备后的连接处偏暗。保留为构图灰模，正式安装暂缓。两档对照、独立模型及航迹检查见 Automation/Evidence/Mouth620/bench。

## MAIN620 · 从洞沿到装载区的连续北侧岩壁

打开 Starship-Unreal-Lab/Automation/Evidence/Mouth620/bench/MineMouth.blend。工程已按实际进港、泊位与驾驶座机位做出一段连续的北侧灰模。直接用同目录的成对画面审图：远处圈出悬岩的端面、底面和后退断块；近处圈出人工切面与既有采阶、破碎机的交接。每处最多一句；有断开的地方，只标出第一个断点和对应机位。如果都能读懂，写通过即可。北侧灰模由工程持有；MAIN619 已做的来源诊断可直接复用。保留现有材质和设备，这轮到灰模评审为止。

## MAIN619 · 砾环洞口上沿尖片

MAIN619。先看 MAIN618 普通客户端的 approach-far.png 和 Automation/Evidence/Approach619/rim/samples.json。主项只查洞口上沿左右两簇扇形尖片。用当前已装母岩网格，把原图与同机位线框、统一灰材质对齐，区分几何折返、过长三角、法线和阴影。若证实由几何造成，在原边界内做一版有厚度、彼此错开的岩层断口，保留母岩外轮廓、洞口净空、航路、泊位和矿站设施；原碰撞、贴图和灯光沿用。交独立可回退的视觉候选、改动面清单和 720p 远进港整帧对照。若灰材质下没有尖片，交来源证据即可，由工程处理渲染。备用只作一张穿过右上岩沿的截面，标出岩层厚度和航路侧边界。门架、C00 浮岩和冻结包保持原状。

见 Docs/ArtContracts/ART-WORLD-14-mine-mouth-rim-main619.json（58c83366a55a），实拍定位与已装 FBX 的来源见契约。本轮门架工程验收和 C00 的独立测试由 Codex 处理。

**MAIN619 岩体造型参考**　720p 进港实拍在洞口采样 12 点，每像素约 1.28–1.42 m。与视线垂直的 10 m、30 m 结构分别投出约 7–8、21–23 像素。只作为估算可见尺寸的尺子。参考 ESA 的 67P 崖塌前后照，从旧岩顶、悬岩底面和退后的断面取形；近看碎块用 NASA 贝努采样区的侧光图。灰模诊断仍按原合同，原图外轮廓、净空和冻结域优先。生成概念图的洞口和外框偏大，只取厚度与遮挡。图片、实测和来源见 Automation/Evidence/Approach619/rim/mine-mouth-shape-concept.png、readable-scale.json、research-sources.json。

**MAIN619 发布回执 · 砾环装载门架**　已更新原桌面入口。隔离导入与重开确认使用 484 + 176 面、两个原材质和原查询网格。720p、1080p 的普通客户端均完成北辰至砾环、停靠、离港、手动制动、交回导航和返回北辰。泊位可辨内退腹板、两侧边梁与柱脚肋板；近进港可见横档。六张原图见 Automation/Evidence/Gantry618/terminal/shipping，发布回执在 Gantry618/normal/acceptance-verified.json，MAIN618 程序回退已保留。C00 单岩的换肤对照仅作分析，没有装入本版。岩沿资料与生成概念图见 Automation/Evidence/Approach619/rim。

## MAIN618 · 砾环装载门架主柱

请先读 ART-WORLD-11-loader-gantry-main618.json 与两张泊位、进港标图。只在 belt_mine/000 装载门架两根现装主柱的包络内重建（各 28 个源面）。让两根边梁承接横梁，柱身能看见内退腹板，柱脚收在现有轨座上。造型由大型结构和阴影表达。保留柱顶柱脚的位置、外轮廓、其余 140 面、轨道、料斗、溜槽、灯光、碰撞和现装材质。只交砾环私有替换 FBX、域外一致性与回退说明；以同机位同曝光 720p 泊位和进港整帧审阅。先一版，原尺寸看不出柱身和承托就停。备用仅核柱脚与轨道实际接触，在截面上标实测间隙，已有支承不增件。

MAIN617 连廊转角候选 0562fc95 已复核，原 332 面角点几何、法线、UV 和用槽沿用，新增 60 面。独立复算 CPU 图：227 像素变化超过 6 级，悬出端最大差仅 2/255。按正常视距停止，不安装。截面可供将来真正移动连廊时使用。详见 ART-WORLD-11-crew-link-main617-review.json。工程另用已发布普通客户端验证值班舱现装显示档位。

**MAIN618 造型参考 · 装载门架柱身**　Automation/Evidence/Gantry618/gantry-legs-concept.png 为生成的造型参考，只借柱身两侧边梁、内退腹板和柱脚三角肋的读法。柱脚仍须收进原包络，图上的柱色、曝光和 HUD 不作为依据。实拍位置用 berth-wide-legs.jpg；原图、源面和校验 SHA 在契约中。

**MAIN618 发布回执 · 值班舱显示档位**　已更新桌面《逐光：边境航线》。砾环值班舱单实例改用现装 LOD0，泊位可见更圆的红色罐端与两道箍带。普通 Shipping 两档各拍远进港、近进港、泊位三张，相机与曝光匹配；数据包与已装版本 SHA 一致（243f4a0e…）。实拍及前后对照见 Automation/Evidence/ServiceLOD618，独立档验收见 normal/acceptance-verified.json。原快捷方式、存档参数和 MAIN615 程序回退均保留。

## MAIN617 · 砾环值班舱连廊转角

先读 ART-WORLD-11-crew-link-main617.json 与原机位标图。只细化 belt_mine/reuse03 连廊西端：在值班舱东南角，让外露半边的上下弦通过一个短框接回现有舱壁。沿用原轴线、主桁架、两端位置、材质与查询碰撞，保护储罐。先交一个可回退的砾环私有视觉件和同一泊位720p整帧对照；原尺寸看不清就停。备用只核对已有支承、墙面接点及储罐净空，有确切关系再标一张截面。

原机位和几何上限见 Automation/Evidence/CrewModule617/link。隔离工程已编译值班舱专用外观入口；原查询网格在实机泊位读回为隐藏、碰撞启用。储罐正式交件提交 ecbab51e，原生导入与重开为 1458 三角、四个原槽，视觉结论待同机位实拍。

**MAIN617 工程回执 · 值班舱储罐**　冻结稿与仅调整支座侧板的工程样段已在同一隔离 Shipping 客户端、同一泊位和曝光下拍摄。侧板变亮后仍难从 720p 整帧看清罐与舱壁的承托关系；两版收口，桌面沿用 MAIN615。原图、网格重开、碰撞读回与回退源码 SHA 见 Docs/ArtContracts/ART-WORLD-11-crew-module-main616-review.json。连廊转角按上述 MAIN617 独立制作。

## MAIN616 · 砾环采掘面样段收口，值班舱储罐细化

请读 ArtRequests 顶部 MAIN616 与 ART-WORLD-11-crew-module-main616.json。主项只做砾环矿站值班舱 belt_mine/reuse00 的左侧外置储罐和就近安装连接。原生泊位图中红端面是 tank_port，灰色为 top/body，黑色桁架是另一件 reuse03。优先复用现有 LOD0 的曲面与支座，在端盖、罐壁压圈和接回舱体处做出正常 720p 能分辨的结构。现有舱体和储罐外轮廓、窗带与共享四槽保留。只交砾环私有视觉件，原碰撞沿用。首版给同一泊位全帧前后各一、FBX 和回退映射；放大才有收益就停。备用只查从泊位望值班舱的检修入口，有具体遮挡、悬空或断接再标图。来源与原图 SHA 均在契约，冻结包保持只读。

工程在 MAIN615 同一客户端、同一泊位和曝光下实测了 76 三角的未采尽岩台。从 720p 整帧看，门架后只有一小块暗阶，采掘关系难辨，本样段停止，不装入桌面。两船既有航迹与新件包络无相交候选。证据在 Automation/Evidence/CutFace616/review.json。储罐分件定位、指示图及 Claude 提示词在同级 service-lod；实际 LOD 已安装层级为 1372 / 956 / 300 三角。

**MAIN616 定向复核 · 值班舱现装高档**　普通客户端回读已确认最低档与最高档切换，同机位原图、SHA 和组件回读见 Automation/Evidence/CutFace616/service-lod/verified-comparison.json。最高档已能看出圆罐与两道箍带。请复用这些结构，以 mounted-720/berth-wide.png 作基线，只补浅弧封头与安装座。契约 isolationImage 的首次切档未生效。tank-connection-concept.png 是 AI 造型参考，尺寸和照明以实拍为准。桌面版沿用 MAIN615。

## MAIN615 · 砾环岩腹矿站已发布到桌面

普通 Shipping 桌面 MAIN615 已安装，程序 SHA256 0e7171632dc8b4504003bae3b958dada432fd17878bac3a013be50ec199345d0。天然岩体使用照片岩面，切削面沿用原材质。实际装配采用留有返程航槽的 14,272 三角母岩。MAIN614 已筛掉的方形岩台收口。两档独立档从北辰进港、停靠、离港后手动制动、重新交给导航并返回北辰，未访问个人存档。原桌面快捷方式和启动参数已核对，程序可回退至 MAIN611。

两档各三张原图与 SHA 见 Automation/Evidence/Cavern615/normal/paired-shots.json。泊位对照见同目录上一级 berth-comparison-1080.jpg，MAIN611 与 MAIN615 的泊位坐标、视野及曝光相同，俯仰差小于 0.001 度。造型参考图沿用 RockStation613/rock-station-art-direction.png。门架后采切壁区域在两档实拍中的显示亮度均值约 19/255，见 cut-wall-visibility.json。后续先评估正常视距可辨的采掘形状，再决定是否值得制作；本轮无需作者重出洞口或岩台。

## MAIN614 · 砾环进港右前断层与错层岩台

请读 ArtRequests 顶部 MAIN614 和 Docs/ArtContracts/ART-WORLD-14-cavern-forecourt-main614.json。以其中 baseFBX 和 allowedFacesAndBoundary 为准，只重做进港右前岩唇的 70 个自然岩面，锁住 32 条周界边。做一道斜贯断面和前后错开的两层岩台，让 734 m 进港整帧一眼能读到厚度。沿用现有岩石材质，保护泊位、航道、洞口和岩体轮廓，用 approachWithCorrectLight 核对。新目录交替换 FBX、局部变更与边界对照、原机位全帧前后各一。限一版。备用只查泊位门架后可见的采切面能否复用 MAIN612 样块，附一处画面依据即可。

工程同机位隔离实拍已将几何与补光分开。左侧两枚暗斑对应环境岩 A00、A04 的次方向光阴影；保持曝光和照度，次光转到恒星方向，两处边缘明暗差中位数分别由 37.93 / 16.07 降至 0.14 / 0.93（显示亮度 0–255）。右前大三角仍在，才列入本次作者范围。真实对照与相机在 Automation/Evidence/RockStation613/author-p0/launch-channel/approach-light；授权域与边界见同级 face-coverage。桌面仍是 MAIN611。

MAIN614 工程回执 · 砾环补光按地点恢复。已在工程侧对挂载岩腹母岩的砾环接通次光跟随恒星方向；航行离开后恢复原始朝向。720p 与 1080p 的 Shipping 独立档均完成北辰往返，四机位共八张与基线同姿态、同曝光；近景圆影消失，泊位保留设备阴影。实拍与 SHA 见 Automation/Evidence/RockStation613/author-p0/launch-channel/approach-light/site-aligned/review.json。此项隔离通过，桌面仍为 MAIN611；右前岩台见本段作者契约。

MAIN614 工程回执 · 母岩中尺度照片纹理。与现有补光版使用同一客户端、机位及曝光。第一次弱化了碎纹平铺但出现云斑，停止；第二次沿用 MAIN578 已核对的岩壁照片，把断纹与底色放在岩体本地坐标上，并保持原来的细粒、法线和粗糙度。720p 和 1080p 进港、洞口、泊位均已核对。1080p 前坡跨一个照片周期的残余亮度相关从 0.41/0.41 降到 −0.01/−0.04，平均亮度 115.27→114.53。主项仍是给 Claude 的同一份 70 面岩台，作者沿用原契约，材质由工程在最终网格只绑天然槽。备装资产和回退在 Automation/Evidence/RockStation614/surface-review.json；不重复做材质。桌面 MAIN611 等合件。

MAIN614 工程回执 · 雪鸮首次岩腹往返。独立雪鸮档完成启明→北辰→砾环→北辰。驾驶座实拍中，距泊1993 m、692 m时泊位仍在船后，约180 m入洞才出现在前窗。此项记录驾驶视角，不改航路。实录姿态复核进港2847段、离港626段，雪鸮包络与当前岩体零相交候选。见 Automation/Evidence/RockStation614/snowowl/review.json、sightlines.json。

MAIN614 右前岩台 · 原生筛选结束。冻结清单 94d60ea9，FBX 4f630533；导入重开 14646 三角，天然槽用照片材质。与原岩台同客户端、同机位、同光各完成 720p／1080p 往返；斜断层和唇下凹窝可读，但下方两道水平直边和尖角呈方块状，正常画幅仍有人工切削感。作者一次范围收口，暂不安装。前后原图、SHA 与判定见 Automation/Evidence/RockStation614/forecourt/review.json。

## MAIN613 · 砾环母岩扩体与岩腹矿站灰盒

用户将母岩扩体与洞内建站列为当前重点。MAIN612 的单独贴图任务暂缓；保留已有工作，等洞体和作业面确定再用。主项为单一连续母岩、沿 +X 可读的天然矿口、深入洞内的原泊位与北侧加工／南侧装运；−X 保留原飞行通廊。先比空间和采掘逻辑，复用设备，灯光只在后续实机阶段判定。

制作契约 Docs/ArtContracts/ART-WORLD-14-rock-station-main613.json（281dc0301b70）。灰盒、三个视图、可复制提示词和实测机位在 Automation/Evidence/RockStation613。基线与进近、保护盒和泊位已对坐标；静态检查覆盖两条实际基座。作者按第一个正常进港与泊位全帧设计母岩外形；备用仅查同场光照缺口。

MAIN613 工程补充 · 北平台西端斜采巷。原案巷底在靠泊原机位只有 129/187 个采样点落入画幅，实际可见为 0；仅撤下旧 007 仍只露 2 点。新巷沿北平台西端斜掘，画幅内 187 点、可见 182；同一 734 m 进近机位仍看不到巷底，远景用主矿口判断。操作数 north-drift-cutter-metres.obj、north-drift-apron-metres.obj 及原大机位 CPU 几何对照在 Automation/Evidence/RockStation613。采用这条巷道即可，原中央盲巷封回。门架、破碎机、北平台和现有泊位原位。工程侧同时协调 007 显示与查询；切割模型的法线绕序按目标引擎换算。原生证据 native-drift-r3/result.json 为隔离 Chaos 几何抽验：原体阻挡，修正体允许半径 1 m 球通过，端壁、两侧接缝与巷底地面有效。正式候选仍待整船、相机、灯光与实拍。

MAIN613 工程补充 · 岩口与镜头活动余量。西斜巷试切后的灰盒，按北辰来向的中心线和两型船历史原生包围盒连续算入泊段，红隼在倾角不超过 21.3°、雪鸮不超过 16.3° 时各向偏航均与母岩分离。四个船位共抽样 144 个水平／向上镜头方向，现装默认 43 m 均保留；拉到 160 m 时，洞口高角度回看一处需收至 100.4 m。两个历史实拍机位与候选母岩间均有镜头净空。维持两翼与岩顶，不为最大拉远扩大洞口；正式候选的查询面应挡 Camera，接入后沿真实航程看入洞与回弹。仅为母岩几何，实际转姿、其他站件和曝光留到候选实机。纵剖 flight-section.png，输入指纹和结果 flight-space.json，均在 Automation/Evidence/RockStation613。

MAIN613 造型参考 · 岩口与矿站。工程补充 rock-station-art-direction.png 与《岩腹矿站-造型参考.md》，均在 Automation/Evidence/RockStation613。概念画给出斜裂岩眉、大断块与人工采面的材质分界，三层仓体与画中设备摆位只用于表达尺度；实际北侧采巷、南侧三仓以装配坐标为准。仍是原先的一版洞体候选。

MAIN613 工程灰盒实拍 · 岩口与泊位照度。两趟独立档从北辰飞到砾环，用桌面同版 MAIN611 普通客户端挂载私有研究网格，灯光、曝光和原机位不变。720p 进近约 734 m 能从岩口辨认洞内门架、矿仓和泊位。靠泊后右前矿仓和船侧大块落入黑影；同机位显示亮度中位数（0–255）矿仓侧面 95.6→7.8、门架下甲板 88.1→44.9。原图在 Automation/Evidence/RockStation613/lighting-study/720/approach/near-exterior-after.png 与 720/berth/berth-wide-after.png，SHA、历史对照与机位在 lighting-study/review.json。正式作者候选继续按原契约雕刻洞口，优先打散前缘整片平坡；备用照明只考虑现有装卸设备附近的局部工作灯。当前只采到两个时刻，洞内逐段过渡与正式岩面留待候选。桌面仍为 MAIN611。

MAIN613 实机定向对照 · 两盏工作灯与岩纹尺度。隔离 Shipping 的 720p 靠泊同档同机位开关对照里，南侧第二座仓的侧面显示亮度中位数由 7.8 到 111.6，仓口和帽边可辨。北侧起重设备钢架由 4.9 到 44.1；黄色设备较抢眼，中央甲板及后口保持原有明暗。两盏有投影的灯分别挂在南侧仓区上方的灰盒岩顶和北门架横梁下。定位、原图 SHA 见 RockStation613/work-lights/inputs.json 和 review.json。独立的进港样段继续使用未加灯的桌面同版程序：原 16 m/UV 投影误用 420、168 的图集倍率，岩纹实际为 0.038、0.095 m；私有实例恢复投影尺度 3、7.5 m，并停用未配准的旧宏观图后，正常视距看得到颗粒，前唇仍像一整片平墙。见 RockStation613/metric-surface/review.json 与 720/near-exterior-after.png。给 Claude：沿用 MAIN613 的一版正式洞体，主洞口前缘做出错开的断层和露出的岩台，用约 734 m 进港机位看明暗和轮廓能否读出前后层次；照片尺度须按候选自身 UV 换算。灯位作备用：确定最终岩顶后再贴面核位。当前两项均为工程样段，尚未进桌面。

MAIN613 正式洞体验收 · 红隼已自北辰飞入砾环并靠泊。作者候选清单 375c366f…，隔离导入重开为 14,272 面；保留的北侧旧岩 006/007 对显示与碰撞分别开采巷。720p 普通客户端首次返航在 +X 135.60 m 防撞停车。按最后实际姿态及相邻姿态的角度余量复算，船体扫掠盒碰到中央航道底面（Z −5.45 m）。现试在中央离泊段单独加深航槽，优先复验同一存档从北辰入泊再返航。工程证据位于 Automation/Evidence/RockStation613/author-p0；作者冻结件、飞行规则及桌面版未改。

MAIN613 出入泊回执 · 同一测试档、同版普通客户端在 720p 和 1080p 均完成北辰→砾环岩洞→北辰。只下挖 60 个底面顶点，原停车点下方由 Z −5.45 m 降至 −18.42 m。两档四机位与曝光一致；北侧旧岩显示和查询已接合，19 条半米球扫掠均通过，保留 194 m 巷端。内部站点方向、洞沿和设备纵深已能辨认；约 692 m 机位左前坡仍有两块规则暗斑和尖三角，先做投影与网格对照，尚未更新桌面。截图及 SHA 在 Automation/Evidence/RockStation613/author-p0/launch-channel/review.json。

## MAIN612 · 砾环采掘通道切削面（给 Claude，2026-11-17）

先读 Docs/ArtContracts/ART-WORLD-14-cut-channel-main612.json（50ced4d526d2）与 Surface577/cut-tile/visual-review.json。主项只为母岩 slot 1 做一个可接入的私有切岩材质，让进港视角能看懂开挖的方向和尺度。停机坪旁也要保留岩质。固定机位、曝光、几何和自然岩不动。建议复用现装细节，交一版和两组 720p 原大对照。备用用同帧标出切面交界的接缝或重复；没有具体问题即可收口。

工程上轮的 16 米重复斑和改用细颗粒后过平的对照、原图与 SHA 都在契约内。MAIN611 矿仓已通过原生重开，工程正在普通客户端验收，无作者返修。

## MAIN611 · 砾环密封矿仓装料口（给 Claude，2026-11-17）

先读 Docs/ArtContracts/ART-WORLD-11-ore-bin-roof-main611.json（a5944070b2…）和 Automation/Evidence/OreBin611/scope.json。/010–012 共用一个矿仓。现装 FBX 的十二个锥顶斜面是本轮范围，原图和轮廓标注已附。主项在现有锥顶体积内做一个密封装料盖、盖座与少量锁紧件，保留两槽、仓身、支腿、外圈和最高点。/011 是主验收位置；备用用同一帧核对 /012 的裁切与 HUD。交一件候选、编辑源、改面清单和泊位 720p 原大对照，正常看不出就停止。

工程基线补测：顶面贴图 UV 只落在一个实色样块。BaseColor 为 63/63/66，法线为 128/128/255，ORM 为 255/128/76；旧法线与竖直夹角 0–19.6°。固定机位与原光照作为对照，先让开合关系在灰模可读。测量见 Automation/Evidence/OreBin611/roof-material-baseline.json。

桌面 MAIN608。MAIN610 已按约收口，保持 MAIN578 母岩。

MAIN611 工程回执（隔离导入）：矿仓候选 fdae6919… 已核对。UE 重新打开后为 800 个三角形、两个原槽，顶点最大偏差 0.000113 cm；仓身与支腿的 220 个原面逐角点一致。证据在 Automation/Evidence/OreBin611/admission.json 和 native/verified.json。下一项是从泊位看 /011 的同机位实拍。

MAIN611 工程完成：三个矿仓共用私有仓顶，原查询碰撞独立保留。普通客户端 720p、1080p 各一组同机位前后实拍，右前景盖座／铰扣可辨。已同步正式资产及桌面。原图与 SHA 在 Automation/Evidence/OreBin611/originals-for-claude.json。

## MAIN610 · 砾环母岩单处断崖样段已收口（2026-11-17）

用户已批准一次局部几何样段。先读 Docs/ArtContracts/ART-WORLD-14-approach-scarp-main610.json（bac88611…）与 Automation/Evidence/Scarp610/scope.json。approach-scope-720.png 在已有普通客户端实拍上标出边界。基线为现装 MAIN578 的源 FBX（23eaabb7…），进港船头右侧 59 个天然三角面，37 条周界边固定。只在圈内向内做一处不规则断崖与错开的岩台，用崖唇、断面和岩台建立前后关系。保留既有纹理和灯光、船体与母岩轮廓、泊位、查询和进近槽。

请在 ART-WORLD-14-belt-environment-v1/candidate-approach-scarp-p0 交候选 FBX、改动面和周界记录、同机位 720p 全帧对照与哈希。备用只读结论已备：在固定泊位回望机位，选区全部位于镜头后方；引用 scope.json 即可。正常距离不清楚即停止，不再做第二版。工程只对实际交付件做隔离查询和普通两档对照。

工程回执：MAIN610 冻结包 e41b2ef4… 共 17 个文件，独立几何核对通过。720p 同机位 CPU 全帧里，岩台与背后的岩面难以区分。按一次尝试的约定收口，母岩继续使用 MAIN578。见 Docs/ArtContracts/ART-WORLD-14-approach-scarp-main610-review.json。

## MAIN608 · 红隼左舱壁四件已验收并更新桌面版

Claude 提交 3f094cbb 的 candidate-liner-p0 已完成隔离导入并重开。四件共 12 档的三角、UV0 和新增面切线见 Automation/Evidence/Cabin608/native-verification.json。左回台备用项已按契约停止。同版普通客户端 720p、1080p 共八张原图已核对，盖板与筋条可辨，中央仪表及外视未见新增遮挡。桌面已更新到 MAIN608。作者可引用 Automation/Evidence/Cabin608/originals-for-claude.json，无需返修。

## MAIN606 · 驾驶舱局部灯投影隔离完成（Codex，2026-11-17）

在北辰泊位从正常入口入座，以 MAIN603 同一机位、视野与曝光拍摄了三张 720p 隔离 Shipping 图。窗下明暗交界两侧的 7×7 像素亮度中位数差为 80.96（原样）、80.96（关闭 18 盏站内局部灯投影）、81.02（关闭 10 盏船内局部灯投影），满量程 255。三图均可见这道硬边。船内灯关闭投影时左回台下方变亮。当前证据足以结束这两组局部灯的调参。

按同档北辰星位与船姿追踪三条 CPU 射线，均先后遇到 01799、02465、02463 三件原始不透明船壳。当前 02463 为 Inspection588 替换件。此结果限于原始几何，实际太阳光和屏幕像素归属须由当前运行场景验证。若结构候选实拍仍有硬边干扰，合并在同次实拍诊断，先查真实太阳贡献与接收面。不把硬边刻成板缝。

三张原图和 SHA 在 Automation/Evidence/Cabin606/720/originals.json，结果见 wall-samples.json、sun-source-paths.json 和 review.json。实拍终态记录相同会话和曝光，运行时恢复投影设置，客户端正常退出，个人档、Unity 和作者包均受保护。原先按字符串比较相机滚转，将 -0 与 +0 误分，已按数值精确核对，使用原图完成测量。桌面 MAIN603。MAIN604 结构候选待交，下一步只验新增几何；诊断版本不发布。

## MAIN605 · 舱壁原生法线与材质只读诊断（Codex，2026-11-17）

已完成part_00122和part_02243的隔离NullRHI只读检查。两件40/18三角全部对上源面，位置误差不足0.0001cm；原生法线逐分量与UE FPackedNormal的有符号8位编码/解码完全一致，两材质均未接Normal输入。源法线约0.302/0.137度差异是量化精度，不是待修导入问题，不要求作者改法线。

第一次读取因editor属性访问语法错误退出；改用get_editor_property后读取完成，原失败日志保留。CPU比较最初任意设定的0.1度上限不属于引擎契约，改为按本机PackedNormal.h及GenericPlatformMath.h公式逐分量核对，误差为0；没有放宽角度门槛来放过资产缺陷。证据Automation/Evidence/Cabin605/review.json、native-r2/read.json及read-safety.json。

本轮没有修游戏外观，也没有新GPU实拍。此读回不能判断当前BaseColor变化或具体灯光/阴影来源；不再轮询MAIN205旧参数，也不将已有三角阴影刻成板缝。正式资产和隔离宿主资产SHA均未变，本轮2个临时资产副本已撤销，无OS窗口/输入/端点、未访问个人档，Unity/作者冻结包和桌面MAIN603保持。

Claude仍执行MAIN604已给出的几何主备契约，不重复派工；候选目录尚未出现，不能验收或更新桌面。下一项是左舱壁结构样段/回台支撑的统一灰材质正常720审阅，明确可见后再接原生和普通两档实拍。颜色改善不替代结构目标，MAIN577保持未完成。

## MAIN604 · 左侧驾驶舱结构样段，先灰模后材质（Codex，2026-11-17）

MAIN603仅证明材质与收边有局部改善；用户认为主要只变色，本轮复核认可其几何细化收益不足，不作为MAIN577结构细化达标。原生兼容证据与已装版本保留，不改写旧原图或冻结包。

已先在聊天给完整提示词。主项part_00122/00127/02241和02243左侧四面，做少量宽面衬板、检修盖与接头；允许指定面域内拓扑重排、最多3cm向舱内结构，保留连续背板/外轮廓/窗口。备用part_00095左回台的承板、支撑、收口；原包络和承托面不变。零新贴图/实例，原槽复用；不改已验MAIN600/602/603、右侧、碰撞、通道、玩法或存档。

契约ART-K01-04-cockpit-structure-main604.json（631a7797）；源FBX、5件现装资产与父绑定均锁定。Cabin604/source-survey.json只用MAIN603原图相机定位原件；未启动Unreal，不是原生遮挡证明。几处三角明暗位于同一源三角面，不能按阴影刻板缝；工程尚未确认具体光源根因，不重复MAIN205旧参数试验。

每项最多两次。正常720统一灰材质看清结构后才交候选；主6000/3000/1200三角上限，备900/450/200，上限不作为收益指标。正常两档实拍有明显改善才安装。作者候选尚未交付，本轮只完成定位和派工边界，桌面仍MAIN603，未运行GPU或新游戏检查。个人档/Unity/冻结包保持，未清理不明文件。

作者新目录ART-K01-04-cockpit-structure-v1，先source-p0，主candidate-liner-p0、独立备candidate-return-p0；不为待验重出MAIN601。下一工程动作先做现有明暗的有界诊断或接收新灰模；已通过未受影响检查不重跑。

## MAIN603 · 主驾驶台材质与收边接入、桌面发布（Codex，2026-11-17）

DETAIL01 r3主台面part_00076（1114/732/112）及B图集通过普通720/1080两机位8张前后实拍，5个私有资产与桌面MAIN603（adabace9）已安装，MAIN602保留回退。左看时涂装外壳、嵌板收边和下缘可辨，中央低头收益较小；原舱壁硬影仍在，不称光照已解决。

原MAIN201/202几何与支承证据按SHA复用，本轮未重跑。首次重算切线出现LOD0/1的3/2个零切线顶点；进一步原始回读确认作者UV0各有1个零切线角点。只在工程FBX副本补这2个角点，采用其它作者法线/切线，其余节点、几何、UV和UV1基底不变；冻结包不改。重新导入/重开及普通客户端三LOD真实U/V基底通过，失败证据保留。五个资产中贴图和实例未重做。

MAIN600显示器、MAIN602操纵器、三块原嵌板、回台、八屏文字、轮廓、碰撞、光照和曝光保持。只验本轮新增风险，不宣称全角度、动态LOD或性能基准。

MAIN601冻结接入映射已验，P3无作者返修；P4仍是独立备用，旧AO接触带疑点D601-01保留，不为凑齐安装。Claude无需重包、重渲或修本轮工程切线副本。下一制作范围先由当前实拍定位，不重复派未变任务。

回执ART-FUT-DETAIL-01-console-main603-review.json；原图Console603/originals-for-claude.json；安装及回退见asset-installation.json、normal/installed.json、desktop-installation.json。快捷方式字节与旧UserDir参数保持，个人档未访问，Unity与冻结包不动；编辑器模块MAIN507、分发ZIP MAIN300不变。MAIN577整体目标保持进行中。

## MAIN602 · 驾驶舱操纵器复用验收与桌面发布（Codex，2026-11-17）

冻结DETAIL02 P3操纵器/油门/按键16件（f0433b3e）完成原生导入重开和普通720/1080三机位12张对照，20个私有资产及桌面MAIN602（aa35eb07）已安装，原MAIN600保留回退。右侧橡胶握持区/折层护套/金属夹板与按键、左侧油门握持带/金属杆/导轨分层明确；中央条边缘收益较小。屏字、台面、已装显示器、三隐藏护套环和碰撞保持。

48个冻结FBX与MAIN204/206原几何证据按SHA复用，64组原生源/三LOD回读及48组三LOD实际渲染U/V切线通过。本轮只验新增风险；原MAIN206距离换档失败不改为通过，不宣称动态LOD/完整帧时或新操纵器玩法。载入通知自然消失不计美术收益。

MAIN601还在building，未当作作者冻结交付。工程直接查拥有数据的源码和运行组件，16件无额外机构绑定；新显示器包围盒最近18.085cm，超过旧AO的15cm范围。P4原顶面/承托沿旧证明保持，两档未见明显烘焙残影；P3可独立接入，P4三块嵌板保持原件。未重烘焙、重建或修改作者包。

回执ART-FUT-DETAIL-02-controls-main602-review.json；原图Controls602/originals-for-claude.json，绑定与AO依据current-context.json，资产/桌面回退同目录asset-installation.json、normal/installed.json、desktop-installation.json。快捷方式字节和旧UserDir参数保持，个人档未访问，Unity/冻结包不动；编辑器模块仍MAIN507、分发ZIP仍MAIN300。MAIN577整体目标继续；Claude原MAIN601主备不变，不重复派工。

## MAIN601 · 驾驶舱操纵器与嵌板既有资源接入差异（Codex，2026-11-17）

已先在聊天说明并给完整提示词。主项DETAIL02 P3操纵器/油门/按键16件，备用P4嵌板3件；19件现装原生SHA和变换仍等于基础契约原件，EquipB未安装。正常MAIN600左看/低头实拍可见原操纵器仍圆钝同质，准备复用既有资源；不是重做已装显示器。隐藏护套环135/136/137保持。

契约ART-FUT-DETAIL-02-controls-reuse-main601.json（60428cb3）。只交integration-main601接入差异清单：三LOD/SHA/原点/槽/父变换/私有绑定回退、EquipB唯一来源、承托/裙边授权例外、当前运动绑定与MAIN600邻件AO。P4独立列收益依赖；复用MAIN204/206几何证据，旧动态距离失败不冒称通过。不建模/渲染/重烘焙/复制冻结件/反复全检。两组齐即停，具体冲突报文件与差异，工程原生和实拍再定安装。

屏面、文字、台面主壳、玻璃、已验显示器、碰撞、玩法、存档、Unity均保护。原图Cockpit600/originals-for-claude.json；完整提示词Cockpit600/claude-main601.txt。作者三个标记false。

## MAIN600 · 驾驶舱中央与左显示器复用验收、桌面发布（Codex，2026-11-17）

MAIN599 integration-main599（7c0073fb，5文件）接入清单已验，无作者返修。DETAIL02 P1/P2共18件、22私有资产通过原生导入重开和普通720/1080三机位12图，桌面MAIN600（8510c17c）已安装，旧MAIN598保留回退。正常驾驶、低头、左看时深色边框、金属把手与薄遮光罩有明确层次，较原同色厚壳减轻塑料感；屏字、显示矩形、窗外视线和台面保持。

原18件身份与变换、54FBX及MAIN203/206几何/屏幕采样按SHA复用；72组新旧原生回读和54组三LOD实际渲染U/V切线通过。只用P2完整2K三图，左半与P1逐像素相同。MAIN599确认ConsoleBridge r3未安装，C′窗柱在AO截止距离附近的微小差异无可见阻断；所审图未见新增明显串色或AO黑边。载入通知自然消失不计收益。

本轮只验静态代表机位，不宣称动态LOD往返或性能基准；MAIN206原4m/8m距离失败仍保留。原屏面0.85cm偏移及把手支柱间隙不重开。首次编译观察器函数重名已在r2修正，失败证据保留；安装脚本对r2证据路径的修正另存install_assets_r2.py，冻结构建输入不变。

回执ART-FUT-DETAIL-02-cockpit-main600-review.json，原图Cockpit600/originals-for-claude.json，安装与回退见normal-r2/installed.json及desktop-installation.json。快捷方式字节与旧UserDir参数保持，个人档未访问，Unity/冻结包不动；编辑器模块仍MAIN507、分发ZIP仍MAIN300。MAIN577长期目标继续；下一作者主备为MAIN601旧操纵器/嵌板接入差异清单，不重建重渲。

## MAIN599 · 驾驶舱中央与左显示器旧候选接入准备（Codex，2026-11-17）

已先在聊天告知并给完整提示词。MAIN595工具交付转MAIN598工程验收，阀轮无收益停止，不派返修。下一主项复用DETAIL02 P1中央显示器9件，备用复用P2左显示器9件；18件现装原生SHA仍等于基础契约原件，非重做已安装资产。目标是用已有壳体宽面/框/握把/遮光罩改善正常驾驶视距的设备层次，收益仍待普通客户端判断。

契约ART-FUT-DETAIL-02-reuse-main599.json（0c74824d）；作者新integration-main599只交18件源/候选三LOD/SHA/父变换/槽/绑定回退，图集A唯一来源与旧AO邻件兼容、屏面与文字保护表。P1 notes-r1已关闭结论沿用。不建模/重烘焙/重渲/复制冻结资源/重复全检；缺口报告文件和差异，两组齐即停。屏幕内容/台面/玻璃/碰撞/玩法不动。工程导入与两档实拍后才决定安装，作者标记false。

提示词ServiceTools598/claude-main599.txt；18件当前身份已写契约。MAIN577继续，个人档/Unity/冻结包保持。

## MAIN598 · 四把维修工具验收与桌面发布（Codex，2026-11-17）

MAIN595 candidate-p0（63ae9329，69文件）已通过原生与普通720/1080两站位8图，12件工具/15私有资产及桌面MAIN598（be86e086）已安装。叉头平面与倒边、杆身凹槽、尾环棱面在正常视距可辨，圆管拼接感减轻。三LOD总4064/2240/960，较原5760下降；2张1024和1私有MI，无新法线图。游戏比CPU预览暗但结构仍可读，不改灯光曝光补亮。

本轮只验新风险：冻结身份/现装绑定/36FBX原实体包容/夹具0.45cm关系、48组新旧原生回读重开、实际12组件与36组三LOD渲染U/V切线、相机/曝光/其它资产/会话保持。不是动态换档/完整性能或新工具玩法验收。屏面文字、夹具、已验柜泵板框、手轮与碰撞保持；载入通知自然消失不计收益。手轮备用无收益停止，不安装，不要求作者返修重渲重包。

回执ART-K01-03-service-tools-main598-review.json；原图ServiceTools598/originals-for-claude.json；安装与回退同目录desktop-installation.json、normal/installed.json、asset-installation.json。快捷方式字节和原UserDir参数保持，个人档未访问，Unity/冻结包不动；原MAIN594保留回退。编辑器模块仍MAIN507、分发ZIP仍MAIN300，不冒称同步。下一作者主备见MAIN599；MAIN577长期目标继续。

## MAIN597 · 红隼维修工作灯镜面分量诊断收口（Codex，2026-11-17）

已直接审阅两个正常工位的720p隔离前后4图：四盏Task灯SpecularScale从0.5到1只改变少量高光，没有明确减少塑料感，停止、不接入、不追加1080。灯位/亮度/曝光/正式光照源码与配置未改，桌面仍MAIN594，快捷方式字节未变。证据Lighting597/review.json；原图索引同目录originals-for-claude.json。

本次诊断不是完整通过：前两处保护误报已按真实相机关系定位（关闭的相机手电、随视角重排的星空）；r3产生4图后exit3，未写phase回执。末尾firstDifference为空Map是可疑失败点，不把缺回执写成成功；因画面本身已无收益，不为补检查数再次编译/实拍。个人档未访问，Unity/冻结包不动。

Claude MAIN595工具候选63ae9329已交，转MAIN598独立验收；阀轮备用无收益已停止，不要求重渲重包。MAIN577长期目标继续。

## MAIN596 · 货舱冷链与上部管夹复用验收收口（Codex，2026-11-17）

冻结DETAIL03 P4（c23a7590）24件完成原生与普通720p两机位四图。结论：正常视距收益不足，停止、不安装、不追加1080。冷链板内缘与接头有少量分段，但主体主要变暗；管夹仍像黑色圆环，未明显减少塑料/圆管感。已恢复本轮正式选择器、封包入口及验收接线，桌面和正式资产保持MAIN594（06387851），快捷方式字节/旧UserDir不变；未访问个人档，Unity和冻结包不动。

MAIN212几何与MAIN593映射复用；原生导入重开96组源/三LOD回读、147组当前邻件、5组条件升级件关系通过。实际普通24组件/72组三LOD切线通过，相机/曝光/其它绑定/会话保持；静态代表图LOD0/1/2不冒称动态换档。首轮观察器残留15件断言已按包/选择器/实测24件修正，失败候选与源码保留；此前静态检查器两处相交关系误判同样保留，不改模型迎合检查。原载入通知在pipe-after前自然消失，不算美术差异。

回执ArtContracts/ART-FUT-DETAIL-03-workbay-main596-review.json；原图Workbay596/originals-for-claude.json，普通客户端20931cfe；拒装/恢复证据Workbay596/rejection.json。孤立资产与冻结包留档，不要求Claude返修、重渲或重包。Claude继续MAIN595四把工具/手轮材料原主备，目前只发现source-p0，没有冻结交付；本轮不重复派工。MAIN577长期目标继续。

## MAIN595 · 四把维修工具及手轮材料（Codex，2026-11-17）

已先在聊天说明主项/备用并给完整提示词。MAIN593当前复用映射验收无阻断，P3已随MAIN594发布；不要求作者返修重包。正常rear/board原图显示四把旧工具仍像圆管/U形头/圆环组合，新范围只处理这些未改实体。契约ART-K01-03-service-tools-main595.json（157de8ed），源件/原生SHA/变换/材质/预算均已锁。

主项part_01676–01687四把完整工具12件，在原实体内改善宽面/收边/金属质感，保留整体轮廓、开口、长度、混合原点、接合与夹具覆盖区原截面；三LOD总≤4096/2400/1200（原5760）。独立备用part_01720/01721/01722手轮仅UV0/材料，原664三角/法线/装配/机构不变，保留黄色涂装金属轮缘及裸金属辐条身份。共≤1024一套、≤2私有MI、每件原单槽；不动已验板框/夹具/泵/柜体、共享材质、照明、碰撞、玩法或冻结包。每项最多两次，无正常视距收益即停。

作者新ART-K01-03-service-tools-v1/source-p0及candidate-p0；完整源/FBX/绑定回退/接触净空/UV法线/对照/清单。普通原图Workbay594/originals-for-claude.json按SHA引用，提示词Workbay594/claude-main595.txt。不凭派工宣称作者已开工。工程后续独立验P4，不重跑已验P3。个人档、Unity、冻结包保持，MAIN577整体目标仍在推进。

## MAIN594 · 后壁诊断板验收收口与桌面发布（Codex，2026-11-17）

冻结DETAIL03 P3（6fc7b14e）15件已通过普通720/1080两站位八张同版原图。面板内框、工具板边框和黄色夹具收边可辨，19个私有资产与普通客户端06387851已发布桌面MAIN594。快捷方式字节和旧UserDir不变，原MAIN592程序保留回退；未访问个人档，Unity和冻结包保持。编辑器模块仍MAIN507，分发ZIP仍MAIN300，未冒称同步。

MAIN212未变几何证据复用；原生导入重开60组新旧数据与54组当前邻件核对通过。实际运行15组件原绑定/零覆盖材质/NoCollision守卫通过，45组三LOD真实渲染切线通过。相机/曝光/组件变换/其它网格材质/会话数据保持；不重测经济、航次或旧柜体。代表图出现LOD0/1，未声称动态LOD或完整性能验收。

MAIN593完整映射已收，39件来源/117LOD引用与当前资产一致，未发现阻断；无需作者返修、重渲或重包。两块DC/24背板局部后退0.6cm保留记录，代表图下部裁切，未把可见部分无新增遮挡写成整块文字贴合修复。WorkbayB没有已变化遮挡物烘焙残影；条件升级件未进旧AO的限制保留。P4仍未安装，独立后续验收。

回执ArtContracts/ART-FUT-DETAIL-03-workbay-main594-review.json；证据Workbay594/{native-verification,contacts,author-map-review}.json；原图Workbay594/originals-for-claude.json。四把工具与手轮本体仍是原件，正常视距圆管感转MAIN595新主备；已验泵、柜体、板框不再打磨，MAIN577长期目标继续。

## MAIN593 · 后壁与货舱旧候选复用边界（Codex，2026-11-17）

已在聊天给Claude完整提示词。主项为冻结DETAIL03 P3 15件（6fc7b14e），独立备用为P4 24件（c23a7590）；只整理当前替换与保护映射，不重新制作模型/贴图或渲染，不重跑未变几何。两包共用WorkbayB三图按SHA引用一次。输出integration-main593/{replacement-map.json,conflicts.md,handoff}，对照runtime绑定及现装表现，列后续覆盖/屏字/工具/机器人点/碰撞保护和回退，检查AO旧环境依赖。契约ART-FUT-DETAIL-03-reuse-main593.json。

MAIN590主泵已普通两档验收并发布桌面MAIN592；备用法兰/密封圈预览收益小留档，不安装。MAIN589/591柜体不再精修，学校AI任务保持收口。本次派工不等于作者已开工；没有证实冲突时直接交可复用清单，不造返修。完整MAIN577目标继续；个人档、Unity、冻结包保持。

## MAIN592 · MAIN590 固定检修泵验收收口与发布（Codex，2026-11-17）

冻结candidate-p0清单f4fa4ec4、65文件；主项8件通过普通720/1080同service站位四张原图，已安装11个新私有资产与普通客户端d228c0d4，桌面当前MAIN592。两段上盖、分型缝、内收颈部及斜面散热环在正常视距可辨，实际比CPU更暗但各层仍可分。备用4件仅细缝和小倒边，CPU正常视距收益小，留档不安装、不追加GPU。原MAIN591程序保留回退，快捷方式字节/旧UserDir不变，未访问个人档；Unity和冻结包保持。

独立CPU核对36个FBX源身份、枢轴、源实体内包含、正体积/法线/UV与预算；原生导入重开48组新旧数据匹配。114组当前邻件对照无新增接触异常，包含已安装MAIN589左柜。无新碰撞，原屏幕/文字/手轮/管路、其它网格材质、实际相机曝光与会话数据保持。两档实际LOD0；三档数据通过不冒称动态LOD或完整性能基准通过。walk遮挡不重拍，不重复旧柜体、经济或航次。

交接摘要ORM短SHA过期，实际清单/绑定/README均为dd129220，记勘误不改包。工程工具首次读取缺省Lcl属性及复用导出器无tangentX已按实际格式修正；本材质无Normal输入，不增加无关切线验收。未改资源适应错误测试。回执ArtContracts/ART-K01-02-service-pump-main592-review.json；原图Pump592/originals-for-claude.json；资产/桌面安装回执同目录，独立客户端均已退出。

本局部收口，不要求Claude返修、重渲或重包。MAIN593已另派冻结P3/P4当前复用映射；完整MAIN577目标仍在推进。实际编辑器模块仍MAIN507、分发ZIP仍MAIN300，未冒称本轮同步。

## MAIN591 · 右侧维修柜验收收口与桌面发布（Codex，2026-11-16）

已复用冻结DETAIL03 P2（0878371d）并通过普通720p/1080p两个正常站位、八张同版前后原图。罐体、深色环箍、检修盖收边与护栏材料层次可辨，18件定向安装；20个私有资产和普通客户端b61fd678已发布桌面MAIN591。原MAIN589程序保留回退，两个快捷方式字节和旧UserDir参数不变；未访问个人档，Unity、冻结包和旧源资产保持。实际编辑器模块/分发ZIP未更新，不冒称同步。

现装MAIN333柜体/面板/柜格part_00240/00241/00243及碰撞保留。首轮旧source-manifest误当当前地图，被原绑定断言在截图前拦住；r1诊断定位Inset333后缩为其余18件。69组不变接触复用，36组当前邻件与54组三LOD备件领用扫掠通过。不是以整套旧P2覆盖嵌入式备件柜。

原生源/三LOD回读复用。切线验收器r2在极小UV面过早归一化，r3又误加Y负号；两版失败保留，未改作者资产。r4用本机UE自带Mikk库对54个实际LOD离线复算，再核普通客户端真实渲染缓冲：最小U点积0.959、V点积0.866，全部通过。独立证明后修正验收器，原正U/V断言保留，没有跳过失败或改资产适应错误测试。

曝光、相机、18件变换/无碰撞、其它全部网格材质和会话数据一致；屏字与备件柜开口保持。两站位实际均LOD0，三档原生数据通过不等于动态LOD/完整性能验收；私有AO固定1避免复制左侧泵影，零新增贴图。未重测经济、维修事务和旧航次。

回执ArtContracts/ART-FUT-DETAIL-03-workbay-main591-review.json；原图Workbay591/originals-for-claude.json；安装Workbay591/{asset-installation,desktop-installation}.json。充分通过后本局部收口，不追加P2返修。MAIN590作者继续原主项固定泵与独立法兰/密封备用，当前只有source-p0，未冻结交齐；完整MAIN577目标仍在推进。

## MAIN589 验收收口与 MAIN590 实拍补充（Codex，2026-11-16）

复用冻结DETAIL03 P1的已通过CPU证据，21件/三LOD隔离导入重开、84组原生源数据比对完成；232组LOD0相邻部件接触分类零新增异常。普通客户端720p/1080p各两组前后原图已核，service工位的机柜框、护栏收边、标签底板和罐体环缝层次可辨，允许安装。walk机位被现装隔板遮挡，只作记录，不算收益或动态LOD验收；未声称完整性能通过。原生三档回读独立有效，工位可见部分为LOD0。

已安装25个私有资产与MAIN589普通程序954d5bbb，桌面快捷方式字节及旧UserDir保持，未访问个人档；原MAIN588程序保留回退。Unity、冻结包和旧21件源资产未改。实际编辑器模块/分发ZIP仍按各自旧回执，不冒称同步。接触/视觉/同版源码与发布范围核验通过后停止，未重跑经济或旧航次。

捕获脚本曾在启动前因漏识别-r2目录后缀拒绝；只修目录映射，normal-r2-capture按原始五份证据SHA复用已封包二进制，未重建或放宽源/资产检查。历史构建和原生API失败证据保留。

回执ArtContracts/ART-FUT-DETAIL-03-workbay-main589-review.json；原图索引Workbay589/originals-for-claude.json。MAIN590正式契约不改，实拍补充见ART-K01-02-service-pump-main590-native-note.json：service前后中央泵相同可作作者基线，walk遮挡不重渲。主项/备用边界不变，无需作者重做DETAIL03；完整提示词Workbay589/claude-main590.txt。MAIN577目标继续，下一必要作者输入为MAIN590独立候选。

## MAIN590 · 左侧固定维修泵完整样段（Codex，2026-11-16）

已先在聊天告知主项/备用并给完整提示词。MAIN589工程复用DETAIL03已交P1，21件三LOD隔离导入/重开及84组源几何/法线/UV回读通过，普通两档对照待验，桌面MAIN588保持；不是重做旧机柜。学校WEB-ART继续留档不接入。

Claude新主项仅part_01693–01700主筒/六散热环/上盖；独立备用part_01702/01703/01711/01712两法兰和两密封圈。12件均不在DETAIL03的81件范围，也非动态绑定，当前为静态NoCollision。来源/原生SHA/包络/变换/材质/预算已锁在ArtContracts/ART-K01-02-service-pump-main590.json。保持轮廓/轴心/接触面，允许内收硬表面、法线与材料分层，主项三LOD≤4096/2500/1200，备用≤1536/900/400；共享一套≤1024私有PBR、≤2MI/每件1槽。无新玩法、碰撞、灯光、机构、屏字、管路、螺栓、手轮或旧包修改。每项最多两次，正常视距无收益即停。

新目录ART-K01-02-service-pump-v1/source-p0与candidate-p0；按契约完整交付。历史CPU图仅识别位置，Workbay589普通原图索引未生成前不得称实拍。工程补图后按SHA复用，无需重渲DETAIL03。MAIN577长期目标继续，P1接触差异与实拍未通过前不安装。

## MAIN588 验收收口与桌面发布（Codex，2026-11-16）

主线已恢复：学校WEB-ART-01/02只留档未安装，先前“MAIN577暂停”为历史状态。完整机头盖候选e52994d0已通过普通720p/1080p同机位4张原图，桌面更新MAIN588/c8974400；快捷方式字节及旧UserDir参数保持，未访问个人档，Unity、冻结包保持。只安装4个私有资产（网格/MI/BC/ORM），零增面、原两槽与碰撞不变；原MAIN584程序保留回退。

观感结论：风挡下完整深色哑光中心与浅色宽收边在正常整船距离可辨，没有新增接缝、遮挡或轮廓变化。改善局部材料层次，不宣称新增实体深度或整船橡皮泥感已解决。MAIN577完整目标未完成；已验大壳/肩/尾板及两试停止范围不重开。只复用CPU与原生重开，未重跑贸易/维修等旧测试。

本轮观察器最初误把尚未初始化的两只喷口静态材质当不变基线，普通航行生成MID后触发失败。诊断明确只有part_02513/02514、MI_mat_0213转动态实例。尝试重设基线的构建被自动审批拒绝，未执行；最终改为先走生产UpdateFlightVisuals(0)，再取一次不可变基线，原断言保留。r2两档均零其他绑定变化，失败证据保留，未放宽断言或修改作者资产。两个分辨率前后曝光/相机/会话一致，后台无窗口/OS输入。

回执ArtContracts/ART-K01-01-hood-surface-main588-review.json；Hood588/normal-r2包含同版验收与安装，originals-for-claude.json含四图SHA。Claude无需返修、重渲、重包或第三次尝试；收口提示词claude-closeout.txt。下一制作范围仍需可见证据，不用小图标/碎磨损凑活。

## WEB-ART-02 · 学校 Claude 抢修区实体材质（Codex，2026-11-16）

用户要求替换低必要性的图标批次，打包能独立交付、改善现装观感的素材任务；已在聊天明确主项和备用。MAIN577 开发目标保持暂停，本轮不启动 Unreal/GPU、导入、构建或桌面发布；用户自行上传 ZIP。

主项为现装 /Game/Locker331/SM_RepairKit 的箱壳、橡胶护角/密封与金属把手锁扣三套平铺 PBR；独立备用为 /Game/Inset333/SM_KitDrawerInsert 的 M_Locker_Coated 涂层。当前领用近景仍为纯色材质，正常互动视距有明确的材料分层目标；不承诺尚未制作的贴图已有实机收益。旧落地整柜不使用；DETAIL-03 已有舱壁/设备稿和 MAIN588 机头候选不重做。青色识别条、黑色导轨、空格底垫不改；无新模型/UV/机构/玩法/碰撞/灯光。

任务包 ../../交付包/学校Claude-抢修区实体材质任务02.zip，40 文件，2.97 MiB，SHA256 2db32ee6b1f3b18f730bdf760d47040a75772eed2e11b01fc4999215d3904bc7。自含实际 OBJ/逐三角 JSON、原 UV、7 份基线材质参数、两档历史普通客户端领用实拍、绑定表、CPU 预览工具和交付格式检查。作者仅需 Python/Pillow/numpy，不需要本机、连接器、Code 或引擎。主项三套加备用一套，最多12张 BC/DirectX N/ORM，1024/512；1UV=100cm；私有材质定向绑定，共享实例不改。每项最多两次；无正常视距收益可停止，不凑资源数量。交一份 WEB-ART-02-delivery.zip，三个验证标记 false。

准备验证：输入网格与 Inset333 原生参照双向顶点差最大 0.0000027cm，抢修包280/嵌入柜格192三角；现装柜格 uasset 与原回执同 SHA。CPU 预览实际跑通；格式检查对错误法线、尺寸/透明格式、纯色基线冒充候选拒绝，合规结构通过，不把格式通过当美术通过。ZIP CRC、逐文件字节与复制来源 SHA 均通过。证据 Automation/Evidence/WebArt02/input-check.json、checker-selftest.json、tool-plan.json；任务源 ART-WEB-02-maintenance-materials-v1/brief-v1。没有复制存档、二进制、商业模型/贴图，未发送外部消息，作者尚未开工。

### WEB-ART-02 交付评估（Codex，2026-11-16）

用户仅要求评估学校 Claude 的交付。ZIP a83f219590dbebdea14b75691b6d660bcbb08130e17819bbd6111a8b45a20fbb，原件只读；received-v1 保存20文件，19条SHA一致。原检查器通过，包外重建6张解码像素相同（3张PNG仅压缩字节不同），CPU候选与原工具重画逐像素一致；基线与输入相同。

决定：技术交付通过，正常物体尺度收益不足，不安装、不追加第三轮。KitShell/KitRubber两套只是细颗粒与微小明度层次，160px及过滤对照差别更弱；KitMetal/CabinetCoat两轮无收益停止符合契约。2x/4x均匀过滤为CPU敏感性诊断，不冒称Unreal的mip/压缩/实拍。此前派工把明显改善目标落在小物件微纹理，收益预估偏高，不继续以噪声幅度凑差异。

证据 Automation/Evidence/WebArt02/review-v1/{验收与必要性.md,review.json,receive.json,format-check.json,reproduction.json,filtering-diagnostic.json}。作者两处计数文案错误只记回执，不重包。素材与可编辑源备用；未授权新制作，本轮不新增任务。MAIN577继续暂停；未导入、GPU、封包或更新桌面，存档/Unity/冻结包保持。收口提示词见报告，未外发。

## WEB-ART-01 · 学校 Claude 独立图标试作（Codex，2026-11-16）

用户本轮只授权选择独立可交付美术任务并打 ZIP，自己上传学校 Claude；MAIN577 开发目标保持暂停，不恢复导入、GPU、封包或桌面发布。未向任何外部服务发送文件，也未宣称作者已开工。

主项：现装靠港左栏交易、委托、升级、船员、账本、补给、船坞、委托加工、中继恢复共 9 枚统一功能图标；独立备用为船坞子页的建造、船队 2 枚。源码确认当前菜单为文字，既有货签/地点/导航状态/维修/自卫图标不重做。本轮是资源候选，保留名称、状态、键位和点击语义；不是宣布 NEED-08 有已证实的玩法阻断。接入前仍须审实际小尺寸可读性与版式余量。

任务包：`../../交付包/学校Claude-靠港图标任务01.zip`（19 文件，1.20 MiB，ZIP SHA256 b15f540c7d80cc9b4968dfd93addb2220def9b9b012d7288f722c9b82706f0c5）。完整任务与提示词在 `../../Starship-Interior/artifacts/gameplay-art/ART-WEB-01-service-icons-v1/brief-v1/`；输入只有两档 MAIN507 合成测试档实拍、配色/入口摘录、文案规则与已有 SVG 约定，不包含个人档、商业模型或字体。只要求 SVG、16/24/32/48/64 RGBA PNG、绑定表、预览与可复现导出脚本；最多两轮调整，一次成果 ZIP，不做新 UI 规则替身或长篇提案。

准备与验证：Tools/WebArt01/prepare.py；证据 Automation/Evidence/WebArt01/input-check.json、checker-selftest.json、tool-plan.json。六份复制来源 SHA、ZIP CRC/逐字节内容通过；检查器对正确结构、错误黑底/透明格式、缺主图标完成定向验证，不代表作者美术或游戏验收。新任务已经在聊天说明范围和可复制提示词；收到成果后先审文件与轮廓，工程恢复时间由用户决定。存档、Unity、冻结包保持。

### WEB-ART-01 交付验收与必要性（Codex，2026-11-16）

用户要求验收学校 Claude 交回的 WEB-ART-01-delivery.zip，并评估必要性。ZIP SHA256 88c29315a70085a94760a77c4a240149c1f7638b4ac54499e71d30d97e732ce4；原件只读，解包存 ART-WEB-01-service-icons-v1/received-v1/。76文件/75清单SHA一致，11SVG与55PNG的可信结构检查67/67；包外隔离重建55PNG逐字节一致。

技术资源通过；正常小尺寸审图部分认可。交易、委托、船员、账本、补给、委托加工、中继恢复、船队8枚可作为带文字的备用；升级像房屋、船坞像指示牌、建造16px轮廓偏小。具体文件与期望见 Automation/Evidence/WebArt01/review-v1/验收与必要性.md 和 review.json。IoU不代表玩家识别率；未运行Unreal/GPU或重做已通过页面。

必要性低：现有文字导航可操作，本批增加识别辅助但不减少文案，也不改善模型/材质。建议留档、不整套接入、不追加第三轮制作；未来有实际页面改动时择需使用。收口提示词在报告内，未发送外部消息。MAIN577继续暂停，桌面、个人档、Unity与冻结输入/作者资源不变。

### MAIN588 主线恢复与普通客户端对照准备（Codex，2026-11-17）

用户要求暂不处理学校 AI，恢复 MAIN577 主目标。学校两批 WEB-ART 素材留档未安装。MAIN588 冻结候选 CPU、隔离导入及重开已通过，本轮复用这些结果，只补正常进近整船 720p 前后对照；有明确材料层次收益再做1080p并发布。只新增机头盖私有材质路径，不改几何、灯光、玩法、个人存档、Unity或冻结包；已通过的旧检查不重跑。原记录“等待原生”已更新，桌面目前仍MAIN584。证据 Hood588/native-verification.json、normal/acceptance-plan.json。作者两次尝试已用完，不追加微调任务。

## MAIN588 · 红隼完整机头盖材料层次（Codex，2026-11-16）

MAIN587两试无收益已收口。本轮已先在聊天给完整提示词：主项换到未处理的完整part_02463机头盖，源303–417共115面、4.54m²；不用XYZ截断完整板件。普通MAIN584前斜基线与CPU源投影对应（约4488像素；不是原生ID）。其余1107面、型号字、原两槽与全部几何/法线/UV1保护；仅UV0/TBN、末尾私有槽和≤1024 BC/ORM，必要才加法线。最多一私有MI，Normal只允许私有父材质接入。

Hood588/measurement.json保留完整盖板边界；已更正UE左右基的旧投影归档failed-right-vector。背层02465的八个同向面下面还有原始船壳01792，56个源射线采样间距约0.288cm，见backing-clearance.json；不得把采样当连续净空，也不授权几何内凹。完整盖板做宽幅材料层次，不靠窄边/脏点或假机械。

契约ART-K01-01-hood-surface-main588.json；作者source-hood-surface-p6/candidate-hood-surface-p6。独立备用只读02460/461对02464的疑似重合，交具体面/精确关系/可见性短表，不把365像素first-hit变化当GPU闪烁，不改件。主最多两试、一组720CPU对照，无正常收益停止不出包；源材质数据不冒充原生实拍。

工程只验新增UV/材质/可见性风险，普通720有收益才1080/桌面；不重跑无关玩法或已验范围。派工不等于作者已启动；当前只有CPU源测量与契约，未导入/封包/GPU/安装，桌面MAIN584保持。个人档未访问、Unity/冻结包保持，MAIN577完整目标继续。

MAIN588 工程准备 N588-01：source-hood-surface-p6 已出现，未据此声称作者进程在运行。Tools/Hood588/check_scope.py 复用 MAIN587 的逐节点/几何/UV1/槽位保护，只换当前契约、私有槽和完整面域；新边界探针确认417允许、紧邻418拒绝，旧检查不重跑。证据 Hood588/tool-boundary-check.json；这是工具自验，不是作者包、原生或画面验收。

工程接续已就绪，收到冻结 FBX 后直接运行本入口，并核贴图/绑定和可选 Normal；普通720收益后才1080与桌面。未编译/导入/GPU/安装，桌面MAIN584保持，个人档未访问，Unity与冻结包不动。主备范围不变，不重复派工或要求重包。

## MAIN587 · 红隼船首未处理面域的材料样段（Codex，2026-11-16）

MAIN586环境复用普通720收益不足已拒装，生产选择器恢复，桌面MAIN584保持。下一阶段依据MAIN584普通前斜整船图中风挡下方的平涂鼻部；已在聊天先给完整Claude主备提示词，不重开已收口主壳/动力肩/尾板。

主项仅batch_013的part_02460/02461/02462中源面177/14/447（最大638面；每角点X>=920、Z<=135cm），全件725/20/808三角保持，零增面。只UV0/TBN及末尾私有槽，原两槽/其它面/UV1/内饰/玻璃/座舱可见亮边/标识保护；最多1024 BC/ORM一套、一私有MI。具体面ID、源/原生SHA、两档普通基线和相机见ART-K01-01-nose-surface-main587.json及CockpitSurface587/scope.json。按已有结构分涂装/深色收边，不造假机械/高光/碎磨损。

作者source-nose-surface-p5/candidate-nose-surface-p5；一组720CPU前后、最多两试无收益即停。备用只读相邻外窗框归属与真实可见接合缺口，最多一页，不渲染、不新建件、不重试已停玻璃。当前派工不等于已开工。工程待冻结后只验新增UV/材料风险，普通720有收益才1080和桌面；不重复无关玩法。MAIN577整体目标保持，个人档/Unity/冻结包不动。

MAIN587 工程准备 N587-01：已出现 source-nose-surface-p5（场景与机位源），尚无冻结 candidate-nose-surface-p5 或交接SHA；不将源文件当已交/正在运行。Tools/CockpitSurface587/check_scope.py 复用已验FBX解析，按契约三件源面白名单检查UV0/TBN/末尾私有槽，其余几何、法线、UV1、原材质与变换保护。3件允许子集与6种定向越界反例通过；只为工程检查器自验，未验作者候选。报告CockpitSurface587/tool-selfcheck.json，工具计划tool-plan-r1.json；旧计划误把生成的progress证据列为core，已更正输入范围，不跑无关整趟回归。

待冻结后接真实候选与贴图/绑定预算、座舱亮边可见性检查，再隔离原生和普通720收益判断；通过才1080/桌面。未编译、未占GPU、没有本轮新实拍，桌面MAIN584/个人档/Unity/冻结包不动。主备任务范围不变，不重发提示词或重复出包。MAIN577整体仍在进行，本轮是有效工具增量；没有宣称作者制作进程已核实。

MAIN587 等待交付 N587-02：连续三轮核对仍无candidate-nose-surface-p5、SHA清单及交接；仅source-nose-surface-p5场景/构建源存在，不能当成候选或正在运行。当前只读进程核对没有匹配的制作/渲染进程，不据此推断作者聊天是否停止。逐面检查工具与定向反例已完成；已验阶段无变化、已停止范围不重开，没有新的有依据独立工程改动。本次按连续阻塞规则停止自动重复检查，MAIN577整体未完成。

恢复条件：Claude交MAIN587冻结候选及SHA/交接，或明确无收益停止回执；从CockpitSurface587/progress.json现有准备续接，不重复旧检查，不要求重出已验资源。桌面MAIN584保持，个人档未访问，Unity/冻结包不动，无新实拍、无新安装。

MAIN587 收口 N587-03：已收到 handoff-main587-nose-surface.json 的明确停止交付，两次尝试均无正常整船收益，未生成候选包。接受停止，不导入、不追加实拍、不重渲重包。CPU正常大小对照只多出细灰边，不能当制造结构改善；现装三件SHA与两档普通基线核对未变，桌面MAIN584保持。

本轮确认原选区的问题：XYZ截断拆开了两块完整角板，明显的大机头盖实际属于未纳入范围的part_02463。下一项先按完整构件量范围与可见性，不再修改本轮已耗尽两次的02460/461/462。作者所报365像素first-hit变化只列疑似重合观察，未独立证明精确穿插或客户端闪烁；窗框接合没有证实缺陷，保持已验件。

回执ArtContracts/ART-K01-01-nose-surface-main587-review.json；CockpitSurface587/progress.json已解除“等包”阻塞、记为无收益收口。MAIN577整体目标未完成，当前原生/GPU/安装均未执行，个人档未访问、Unity/冻结包不变。

## MAIN586 · 环境岩体复用普通验收（Codex，2026-11-16）

MAIN585候选749c95cc已交（18内容+清单=19文件），22实例映射/已验资源SHA通过，原阻塞解除。无需原生重导旧资源；仅把14个RockC和8个RockMain可见层换为已验私有网格，并在组件创建时写两项3m/7.5m平铺参数。原类型白名单、Placed query、变换、LOD、上下文显隐、39其它实例和已验站点不变。工程候选MAIN586，桌面仍MAIN584。

作者明确：本机位只有C00露出，D03被母岩挡，其余20出画；CPU受光面约比实拍亮一倍。先普通720同位前后两图，无明显收益就停止、不拍1080也不装；有收益才追加1080同一对。运行时核对全部61配对、22私有材质/尺度及保护资产，不将CPU或单视角写成全角度通过。备用D10等顶边少量像素价值低，当前不再派零碎单岩制作。

证据RockEnvironment585/normal；既有源/单件检查复用，不重跑星图、经济、维修。作者无返修重渲重包；个人档/Unity/冻结包不动，客户端无OS窗口/输入。通过后才安装，否则恢复本次选择器并保留失败证据。

MAIN586 收口 N586-01：已修复观察器 GetStaticMesh 的 UE5.8 指针类型编译错误，失败日志保留。普通候选 b02201ac 的720p同位两图已审：22项私有绑定/物理尺度、61项原query及其它资产保护通过，自然到达正常；但唯一可见C00只在画面上缘和页签后，正常视距无明确整体收益。按停止条件拒装，不拍1080、不任意调尺度重试。生产 WayfarerBeltEnvironment.cpp 已按本轮备份恢复 b3270398；桌面MAIN584/25afa024保持并核对，个人档未访问，Unity/作者冻结包不动。

原图及SHA：RockEnvironment585/originals-for-claude.json；回执：ArtContracts/ART-WORLD-14-environment-main586-review.json。CPU/绑定通过不等于画面通过，21个未露出实例没有全角度视觉结论。Claude无需返修、重渲、重包，也不另做低价值RockB/Boulder小块。MAIN577整体目标仍未完成；下一范围先依据未收口的正常游玩可见问题确定。

## MAIN585 · 环境岩体复用已验材质（Codex，2026-11-16）

MAIN584已安装，正常进近上缘环境岩仍保留旧条带。已在聊天先给完整Claude主备提示词。主项只做14个RockC+8个RockMain环境实例的复用表及一组720CPU对照；新网格/贴图/增面均为0。逐ID、现装源/SHA、私有替换与3m/7.5m细节周期见RockEnvironment585/reuse-inputs.json；真实相机/原图见views.json。不是重做已验站点单件，不让39个RockB/Boulder自动换材质。

契约ArtContracts/ART-WORLD-14-environment-material-reuse-main585.json；作者单写WORLD14/source-environment-reuse-p0和candidate-environment-reuse-p0。备用只读同机位剩余环境RockB/Boulder实际可见区与制作价值，不用包围盒冒充可见面积、不渲长片。两次无收益停止；MAIN583无返修重包。

工程先备绑定/尺度检查与局部选择器：保持原类型白名单及Placed query，私有可见网格绑定两项尺度参数，原摆放/碰撞/LOD/灯光不变。冻结交付后仅验新增实例风险，普通720有收益才1080，共四图；未验不发布。当前桌面MAIN584；个人档/Unity/冻结包保持。新派工不意味着作者进程已启动。

MAIN585 工程准备 N585-01：22实例输入/源SHA/两项物理尺度已锁定，绑定检查能拒绝新宏观图误配旧UV网格、忘乘实例缩放、越界改RockB/Boulder三种具体错误；工具定向正反例通过。prepared/runtime.diff只分离私有可见路径与原Placed query，参数在组件创建时设置一次，保持位置/碰撞/LOD/显隐代码不变。该差异仅存在证据目录，未改生产运行时代码，未编译/原生/GPU，也未生成新游戏版本。

作者冻结映射与一组对照仍待交；不把派工记录当运行进程，不重跑已验RockC/RockMain导入。准备记录RockEnvironment585/preparation.json；收到同SHA交接后复用本检查和原普通四图流程。桌面MAIN584保持，个人档/Unity/冻结包未动。

MAIN585 工程准备 N585-02：作者 source-environment-reuse-p0 已出现，冻结候选和SHA交接尚未交齐。已备22实例普通观察器：只在同姿态对照时换可见层，原自然航路/相机段与MAIN584相同；读取实际MID两项尺度、保留61个query、保护39个其它环境实例及已验站点。旧单件回执反例已拒绝，绑定ID/尺度与契约相符。仅Tools和证据文件，未编译或运行Unreal/GPU，不称原生/视觉通过。完整四图入口已备，无需继续追加准备性检查；下一实质步骤依赖冻结候选与映射。桌面MAIN584不变，既有Claude提示词不重发。

MAIN585 等待交付 N585-03：连续三轮仍无candidate-environment-reuse-p0、SHA256SUMS或交接；实际用户进程查询均无匹配e9/environment-reuse/RockEnvironment585运行句柄。source目录不等于已交或正在渲染。22实例绑定检查、局部选择器与普通四图观察器均已备；已验项不重复、失败范围不无证据重开，当前无必要独立步骤可继续。MAIN577目标未完成，本轮标记阻塞以停止自动空转。恢复条件：Claude交MAIN585冻结候选+SHA清单+handoff后从既有准备接验收。桌面MAIN584、个人档/Unity/冻结包保持；无新图、无新封包。

## MAIN584 · RockMain 单件普通客户端验收（Codex，2026-11-16）

MAIN583冻结候选989e1c27已交，原阻塞解除。25条哈希/26文件含清单一致，仅UV0/TBN变更；1280面/642顶点/法线/槽保持。隔离导入与第二进程重开通过，逐三角位置最大误差0.001099cm在float32量级内，UV误差4.43e-8，法线方向点积至少0.999982。复用MAIN578父材质/照片图；新增私有网格、MI与1K宏观图，约1.33MiB。包内“base below .5”与实际.564不符，属说明勘误，不改数值、不要求重包。

工程只选belt_mine/007/finish568新可见网格，原query和其它资产（含已验RockC、母岩、61环境实例）保持。原航路、同位对照每档两图，720无明显收益即停；有收益才1080与桌面MAIN584。基线MAIN582；不重跑星图/经济/维修/导航旧检查，不动个人档、Unity、冻结包。回执与过程在RockMain583。

作者备用RockB：进近被遮、泊位仅灰色细弧，当前两机位没有制作价值，不派新材质。原生、普通实拍未全部结束前不宣称安装通过；CPU约0.4%画面局部改善需实拍确认。当前Claude无小返修/重渲/重包任务，后续范围按本轮实际画面确定。

MAIN584 完成 N584-01：MAIN583 RockMain候选989e1c27已原生导入/重开、普通720/1080四张同位对照通过，三个私有资产及桌面MAIN584（25afa024）已安装核对。只改善RockC后方一小块规则色带，无新增轮廓/明暗突变；1280面/原query/其它资产不变。回执ArtContracts/ART-WORLD-13-rockmain-main584-review.json；原图RockMain583/originals-for-claude.json。作者无需返修/重渲/重包；.564的below .5说明勘误只留下一次文档更正。RockB站点006当前无制作价值。快捷方式/原UserDir不变，个人档未访问、Unity/冻结包保持，MAIN582回退保留；整体MAIN577仍未完成。

## MAIN583 · 单块 RockMain 去条带材质（Codex，2026-11-16）

MAIN582实拍确认RockC后方仍有规则色带，源三角面定向射线识别到belt_mine/007。已先在聊天给出完整Claude提示词：只做这一个Finish568可见层，1280面/642顶点零增面，仅UV0/TBN及一个私有MI/可选1K宏观图；复用MAIN578照片纹理/父材质，尺度按本件实测。不动已验RockC、母岩、8个其它RockMain环境实例、所有共享件、轮廓、法线、query、光照和曝光。

契约ArtContracts/ART-WORLD-13-rockmain-material-main583.json；原图、实际相机与源换算RockMain583/views.json；完整提示词RockMain583/claude-prompt.txt。作者只写WORLD13/source-rockmain-p1与candidate-rockmain-p1，一组普通进近CPU对照、最多两次无收益即停。备用只读RockB在已有进近/靠泊图的可见范围和遮挡，不渲长片、不新增资源。工程待冻结后仅验UV/材质增量及普通两档四张必要对照，通过才发布；本派工不触发新封包。目前未收到该候选，不声明作者已开工。

MAIN583 工程准备 N583-01：尚无source-rockmain-p1或冻结candidate-rockmain-p1，不把派工记录当作正在运行。新增Tools/RockMain583/check_scope.py仅复用已验RockC严格UV0/TBN与原始FBX解析；一条定向反例确认误选上一RockC包会被拒绝，旧解析/几何/法线测试未重跑。1280面/642顶点、槽位和来源按本契约锁定；已备普通进近四张同位对照观察器，保护已装RockC、母岩、原query与61环境实例。

准备记录RockMain583/preparation.json；观察器仅在Tools，未放进运行时、未编译、未运行Unreal/GPU，不改正式资产或桌面MAIN582。候选冻结后接范围/配方检查与隔离导入，复用MAIN578父材质和普通对照路径；只有新UV/材质风险需验证。主备派工不变，不重发提示词、不启动重复渲染，个人档/Unity/冻结包保持。

MAIN583 等待交付 N583-02：连续三轮仍无candidate-rockmain-p1与SHA交接，实际进程读取未发现匹配的制作/渲染句柄；source-rockmain-p1存在不等于交付。工程单件检查、私有绑定边界及四图观察器已备。既有通过项不重复，失败材质/灯光试验不超次数重开；当前没有可独立推进的明确修复。MAIN577整体目标尚未完成，本次标记阻塞以停止自动重复检查。恢复条件：Claude交冻结MAIN583候选及SHA/交接后，从现有准备接范围检查、原生导入与普通实拍。无需重出已验RockC或旧包；桌面MAIN582、个人档、Unity及冻结包保持。

## MAIN582 · 单块 RockC 去条带原生接入与实拍（Codex，2026-11-16）

接续MAIN577美术目标，基线为刚发布的MAIN581三维星图。MAIN579作者candidate-rockc-p1已冻结（cdcb2ea0，26文件含清单），范围检查与隔离导入/重开已过：320三角，顶点与法线不变，导入位置误差0.000489cm、UV误差3.67e-8、最小法线方向点积0.999986。仅UV0/TBN及私有宏观图/实例变更，MAIN578父材质和三张照片纹理复用。UE5.8参数setter返回值异常已以真实getter和重开读值核实，不放宽参数断言；native-r1失败证据保留，native-r2成功复用首轮贴图。

只对belt_mine/005/finish568选择RockC579私有网格；原query、其它岩体、61个环境实例、母岩、灯光/曝光不动。普通客户端按原航路自然进近，只在同位前后成对时暂停模拟，每档两张。720明确无收益则停，不强拍1080；通过才复制三个私有资产并更新桌面MAIN582。个人档未访问，Unity/作者冻结包不动，MAIN581程序回退保留。复用已过的星图、经济、维修与航路规则检查。

本轮不重派Claude既有RockC与备用共用范围表，不为等待实拍再出样板。下一项仅根据新实拍中确实可见且未收口的问题确定。

MAIN582 完成 N582-01：MAIN579 RockC 候选 cdcb2ea0 已原生导入/重开与普通 Shipping 720p/1080p 四张前后对照通过，三个私有资产已接入，桌面 MAIN582（1bf97ae7）已核对。规律环绕条带改为不规则颗粒和断裂，320面及轮廓、原 query、共享资产、母岩、61环境实例、光照曝光不变。原图/SHA：RockC579/originals-for-claude.json；回执：ArtContracts/ART-WORLD-13-rockc-main582-review.json；验收：RockC579/normal/acceptance-verified.json。

普通程序沿独立合成档自然航路到达，仅前后同位对照暂停模拟；不称全视角或跨硬件性能通过。新增风险充分通过后停止重复检查，星图/经济/维修复用原证据。桌面快捷方式及原 UserDir 未改，个人档未访问、Unity/冻结包不动，MAIN581程序回退保留；分发ZIP未更新。Claude无需返修/重渲/重包RockC。MAIN577总体美术目标仍在推进。

## MAIN581 · 可旋转三维星图（Codex，2026-11-16）

用户追加将刚发布的地图改为3D星图。基线MAIN580；保留既有选港/确认/C启航与任务详情控制器，只更换地图显示与相机输入。按WFStellar真实XYZ（Y向上）做透视投影，右键拖动旋转、滚轮缩放；星系总览聚合近邻港，点聚合组进入真实比例局部视图；支持回总览。空间网格/垂线和深度帮助辨认前后高低，不制造航线或在途坐标，不改存档与导航规则。只按变化验证拖动/缩放/点选、任务定位、切页重建后的视角保持与两档必要实拍，通过后更新桌面。复用MAIN580已过的完整拒写/恢复守卫，不重复整趟货运。

MAIN579冻结RockC候选现已交（cdcb2ea0，25内容文件+清单）；CPU范围通过：只变UV0/TBN，320面和162顶点不变。首次NullRHI在私有MI参数设置返回值断言处停止，正式与共享资产核对未变；原生日志RockC579/native-r1，不能称导入通过。遵循用户刚追加的星图优先顺序，记录待接续，不重启作者渲染、不改冻结包。

MAIN581 完成 N581-01：普通 Shipping 720p/1080p 各三张原图与新增三维交互通过，桌面已更新 MAIN581（4e421837）。F1→航线与船务：按真实 XYZ（Y向上）透视绘制，右键旋转、滚轮缩放、复位视角；近邻港聚合后可展开真实比例区域，任务定位会进入目标区域。保留既有预览→设为目的地→独立 C 启航；航路、经济与存档规则不改。没有伪造在途船位或另建航路规划器。

普通客户端实际验证：真实 Slate 右键拖动与滚轮、旋转后指针点选、界面重建保持视角、任务定位、回总览/复位/分星系、取消不改航线，整个视图操作前后会话一致。沿用MAIN580未变的导航控制器及事务/飞行守卫；不重跑整趟货运。六张原图逐屏审阅，地名不相交；实拍发现的连线穿字已用同色底衬修正。保留 failed-compile-1 与 failed-line-overlap 的错误日志和原图，不把旧图当新图。

验收：StarMap581/normal/acceptance-verified.json；原图与SHA：StarMap581/originals-for-claude.json；回执：Docs/ArtContracts/ART-UI-19-star-map-main581-review.json。桌面两个快捷方式字节、目标、原UserDir参数均不变；MAIN580回退保留，个人档未访问、Unity及冻结作者包不动。按32文件哈希白名单清理失败程序957254034字节，失败证据与热编译缓存保留。所有本轮客户端与构建已结束。分发ZIP未更新，本轮交付入口为桌面。

地图本项收口，MAIN577美术目标不标整体完成；RockC579候选已有CPU范围通过，原生首轮停止后的明确修复已备，仍需单独接续原生/实拍后才能安装。Claude无地图资源返修、重渲或重包，本轮不另派重复样板。

## MAIN580 · 星图选港与委托快速定位正式接入（Codex，2026-11-16）

用户要求等待作者时做其它已授权工作。本项复用UI19 staging-p0（a444a776）与Navigation575已过16项原生控制器；MAIN579 RockC作者主备继续，不重派、不读写其制作源。F1“航线与船务”从长港口列表改为双星系地图，近邻插图、真实WFStellar坐标；点选仅预览，确认调用现有ChooseDestination，启航仍为单独C/按钮。本港未接及已接未装任务打开F2详情，远程任务定位接单港，已装货定位交付港。

范围仅导航呈现/交互，不改航路规划、航行时长、改航权限、存档格式与美术资源。必要新增风险：取消/双击/按住C不误启航、拒写保留原航线和预览/原位重试/独立档读回、装卸/只读/在途/跨星系守卫，任务定位不自动接单。普通720/1080各拍选择、拒写、任务定位三屏；另在同次客户端检查确认后C启航/X接管，不重跑整趟经济和修理。通过后更新桌面；个人档不访问、Unity/冻结包不动。证据Navigation580，工程源与Tools/Navigation580为本方占用。

MAIN580 完成 N580-01：普通 Shipping 720p/1080p 各三张实际地图原图及同次真实 Slate 交互已通过，桌面更新 MAIN580（3afd516f）。F1→航线与船务现为双星系地图；近邻港口分区放大、原坐标投影；选港预览→设为目的地→独立 C 启航。本港委托打开既有 F2 详情，异港委托定位接单港；温室多接单港打开异地机会，不虚构最近港，不自动接单。

实际新增风险已覆盖：取消不写入、真实磁盘锁拒写不改原目的地、原按钮重试、独立测试档读回、指针双击不误启航、按住 C 不连发、只读/缺跃迁核心/在途不可改航、确认后 C 起飞和 X 接管。六张原图人工逐屏审阅：16pt 地名在720约14.2px，无文字相交；失败原因固定占一行，重试清除后按钮不跳位。没有重跑完整货运经济/修理。原始失败分别保留 failed-startup-2、failed-layout-3、failed-action-shift-4：封包器漏继承已装MAIN578私有岩石、标签拥挤和错误行改变按钮位置均已修根因；未放宽有效断言。

回执 Docs/ArtContracts/ART-UI-19-navigation-map-main580-review.json；六张原图与 SHA：Navigation580/originals-for-claude.json；发布验收 Navigation580/normal/acceptance-verified.json。快捷方式字节、目标和原UserDir参数核对不变，原MAIN578白名单回退保留，个人档未访问、Unity/冻结作者包不动。三个已淘汰失败封包按96文件哈希清单清理2859779237字节，失败原图/日志/源码与当前程序均保留，热编译缓存不清。

本项收口。MAIN577美术长期目标仍在推进，不因地图发布标记整体完成；MAIN579 RockC主备范围不变，等待作者冻结交付，不重复派工或重出UI19包。本轮是对既有UI19设计的工程接入，作者无需返修。

## MAIN579 · 单块 RockC 的条带材质替换（Codex，2026-11-16）

MAIN578母岩已实拍通过并更新桌面，本项不重开它。新实拍左上方旧RockC仍有环绕整块的规律色带，当前仅准belt_mine/005的私有可见层；周围环境实例继续原材质。源码ConfigureMineRock568确认可见层来自Finish568，assembly中的Placed是原query，不能混为源件。

已先在聊天给出完整Claude主备提示词。契约ArtContracts/ART-WORLD-13-rockc-material-main579.json；源SHA 8f127bdb、已装可见网格4754c2e9、MI 1e1c6f82；最新普通相机/原图SHA及CPU投影在RockC579/views.json。仅UV0/TBN、一个私有MI和可选1K宏观图；复用MAIN578三张照片贴图与既有父材质，零增面，不动轮廓/法线/摆放/碰撞/太阳/已验母岩。只影响此实例，不覆盖Finish568公共资产。

作者单写WORLD13/source-rockc-p1与candidate-rockc-p1，最多两版；一版成功即停，无收益两试停止。主要交付一个完整局部材质样段及进近一组CPU对照。源几何投影已证实RockC不在靠泊画面内，取消靠泊重拍；工程只拍进近两档前后共4张。14个其它环境RockC实例维持原样。备用只读RockB/RockMain/Boulder和环境61实例的共用关系与替换边界，不出新模型或无证据装饰。完整提示词RockC579/claude-prompt.txt。工程待候选冻结后只验新增UV/材质风险和普通两档必要实拍；不重复已过玩法或母岩。当前候选未交，无本项原生/GPU/安装通过，桌面仍为已验MAIN578。

MAIN579 工程准备 N579-01：候选与制作源尚未出现，不将聊天派工视为作者正在运行。复用MAIN568解析器新增Tools/RockC579/check_scope.py，保留逐记录身份/仅UV0与对应TBN允许变化；两项新反例（对象身份漂移、其它UV层改写）均拒绝，旧位置/法线/ByVertice解析测试不重跑。此结果仅为检查入口，不称作者/原生/画面通过。

实际已装MAIN578父材质接入界限已核：10个Scalar和4个Texture参数可通过私有MI覆盖；副纹理旋转37度与偏移[0.37,0.61]是图常量，不能当MI参数改。契约已补明确列表和integration-preparation.json，三张照片图继续按SHA复用，只替换belt_mine/005/finish568，14个其它RockC环境实例不动。没有启动引擎/封包/GPU，没有新图；桌面仍MAIN578。本轮进展为接入准备，下一实质验收依赖作者冻结候选；不重复已验母岩，也不扩大制作范围。

MAIN579 工程准备 N579-02：作者source-rockc-p1已出现，冻结候选未交。只读进程查询当前没有匹配本任务的Python/Blender渲染进程，未将其表述为已确认运行或重启作者任务。Tools/RockC579/observer.inl已备但未接入/编译：复用普通北辰→砾环流程，仅进近两档前后共4图，替换belt_mine/005/finish568，保留原query，记录其它站点网格/材质绑定不变。取消不可见的靠泊截图，母岩与14个其它RockC不重做。

新增check_frames.py明确拒绝MAIN578旧回执；用真实旧回执复验确实在任务身份处拒绝，不生成假MAIN579通过图或回执。无新客户端/GPU/封包，桌面MAIN578保持；冻结候选到达并过原生后才接入此观察器。当前接入准备已齐，不继续堆验收工具或重复检查。

MAIN579 依赖收口 B579-01：连续三轮核对均无冻结candidate-rockc-p1/交接清单，且无可确认在途的本任务构建或渲染进程；工程接入准备已齐，其它已验内容不重跑、已停两试内容不重开。当前MAIN577长期目标标记blocked（非完成），等待作者冻结包这一外部变化，停止重复轮询与同样汇报。Claude现有MAIN579主备继续有效，不重派、不干预制作源。恢复条件：交付candidate-rockc-p1及SHA256SUMS/交接身份；届时从RockC579/preparation.json、现有严格范围检查与四图观察器续接。桌面已验MAIN578继续可用，个人档/Unity/冻结包不动。本次无新实拍。

## MAIN578 · 真实岩面参考驱动的母岩材质重做（Codex，2026-11-16）

**当前有效状态（N578-04）**：第一版真实岩面材质已通过原生导入/重开和普通720/1080八张同位实拍，正式资产与桌面已更新到 MAIN578（b9a66842）。纹理颗粒和大块明暗改善；轮廓仍保持原状，周边旧岩条带另列。母岩本阶段收口，不用第二版；下方准备记录按时序保留。

用户已选择“另开材质重做阶段”，MAIN577长期目标恢复推进；本阶段最多两版。先前P1/P2与r11去条带修正拒装结论保持，不重开冻结包。桌面MAIN577 r10保持。这里是制作契约与工程准备，不是新外观已通过。

已先在聊天给出完整Claude主备提示词。主项只做现装9920三角母岩的自然岩slot0：UV0/对应切线和私有材质；所有顶点/法线/轮廓/台地/碰撞、切削面、装配和光照不变。真实输入为Poly Haven Rock Face03三张2K CC0原图，物理宽2.7m，已下载并按官方MD5/尺寸及本地SHA核对；只存一份、作者按路径引用。新图必须分开大尺度断裂组织与细颗粒，不能把原纹理无差别放大或继续均匀线网。最多2K BC/N/ORM加可选1K宏观图，一个私有父材质/实例，零增面。

契约：ArtContracts/ART-WORLD-14-rock-material-main578.json；完整提示词、源身份和机位在Automation/Evidence/RockMaterial578。新目录WORLD14/source-material-rebuild-p0、candidate-material-rebuild-p0由Claude单写；Codex只写契约/证据和后续隔离接入。备用独立只读：两正常视距的尺度/重复/mip风险与简单采样预算，不建资源、不另渲长片。

机位已从r11普通客户端before记录重新提取，不能把旧MAIN576相似机位或拒装after混用；720两原图按SHA引用，1080只有相同相机目标，尚未补拍。工程后续只验新增UV/材料风险，720两组明确失败则停止；通过再补1080，桌面仅在实拍改善后更新。个人档未访问、Unity/冻结包/正式资产不动；不重测已通过的船壳、支承、经济和维修。

准备检查：现装源与uasset身份、9920面/两槽、切削面UV保护基线、108项装配和输入参考已核。没有新GPU/导入/封包。作者尚未交新候选；待依此完整阶段制作后再验。提交待定。

MAIN578 工程准备 N578-01：作者已新增source-material-rebuild-p0制作源，冻结候选未交；不验半成品。工程复用MAIN577逐节点比较，增加自然岩/切削面边界保护，入口Tools/RockMaterial578/check_scope.py。五个内存探针确认：自然面三角UV平移允许；0.01cm顶点漂移、切削面UV、槽归属、切削面切线变化分别拒绝。只校准验收器，不称候选或观感通过。首轮工程误把原解析器当可读bytes接口，已改为克隆原节点树，未改冻结解析器或写测试FBX。

2026-11-16 14:33左右只读CIM确认作者Blender PID46948、父Python1136正在跑r8_render（4线程、后台）；没有重启或干预。上轮中断的工具句柄515已不存在，不能把旧查询当活跃作业。当前未启动本方原生/图形客户端，没有新实拍、没有桌面改动。源码检查入口已就绪，候选冻结后再核完整包身份/贴图/材质配方，随后隔离导入；不重复旧材质或已验玩法。个人档、Unity、冻结包不动。

MAIN578 工程准备 N578-02：作者两尺度配方的初稿使用Blender坐标（含DirectX绿通道转到+V），工程对UE5.8本机FBX导入器与Common.ush核对：导入把UV纵轴变成1-v，Normal采样已把RG解码到[-1,1]，不能再解码或直接漏掉最终坐标转换。新增Tools/RockMaterial578/normal_convention.py与RockMaterial578/normal-convention.json，明确旋转纹理先还原作者UV、采样时再转回UE；副法线在UE中用+角旋转，等价于作者在Blender中翻绿/-角旋转/最终再转回DirectX。三个手算方向例验证端点，不称原生材质或画面通过。

作者原始DirectX图和FlipGreenChannel=false不变，不需要因本项重画/重渲。1K RGBA宏观图优先BC7线性并保留alpha以满足总纹理约12MiB预算；无压缩RGBA8会超预算，不能静默放宽。待冻结配方到达再核对实际输入并建私有父材质。新制作源已更新；14:36曾确认PID65300/父70224用4线程跑两机位CPU对照，未干预，后续查询该进程已退出（未推断成功）。冻结候选仍待交，桌面r10不变。

MAIN578 工程接入 N578-03：第一版candidate-material-rebuild-p0已冻结（清单SHA db46843c），30条内容哈希一致；独立范围检查证明原9920面顶点/法线/槽/元数据不变，自然面UV/TBN可变，4457切削面逐角UV/TBN保持。四张纹理和七采样私有父材质已在隔离宿主生成，原生导入及重开均通过，UV误差1.17e-7、位置误差0.00312cm在该600m资产float32界内；原法线方向点积>=0.999978。宏观RGBA用BC7线性保alpha，照片DX法线不翻绿；全精度UV避免1260m图集高倍率采样的半精度误差。复用现装500cm私有自阴影偏置，灯光/曝光不改。

本方材质图首轮无名输入针脚和第二轮Python属性读取失配已修正；已保存贴图/材质复用，失败日志留存，不计作者尝试。CPU图较少皱褶且裂隙变稀疏，但靠泊收益温和，不能替代实拍。现准备MAIN578普通客户端720两组同位对照，明确失败就不拍1080；没有实拍通过或桌面更新。个人档/Unity/作者冻结包/正式资产与装配仍不动。

MAIN578 发布收口 N578-04：candidate-material-rebuild-p0（db46843c）第一版通过，七个私有资产与母岩一行路径已安装，9920面/切削面/台地/查询碰撞及光照保持。普通720/1080自然到港、同位前后8原图与容器108项装配通过；表面颗粒与大块明暗较旧版明确改善，静帧不证明任意角度或连续运动无闪烁。桌面MAIN578 EXE b9a66842，原快捷方式字节及存档参数不变；未访问个人档，Unity/冻结包保持。回执ART-WORLD-14-rock-material-main578-review.json，原图RockMaterial578/originals-for-claude.json。无作者返修/重渲/重包，不消耗第二次尝试。工程安装回执的packagedWorld继承链接已改指本轮实际PAK核验，未重跑或改变游戏。

轮廓圆润、其它旧岩条带仍是独立限制，整体MAIN577不标完成。当前验收进程已结束；共享构建宿主仍供下一轮增量使用，不清空共用DDC/引擎缓存，不删除原图、候选、合成档、正式包或必要回退。

## MAIN577 · 正常视距去除橡皮泥感：母岩断裂与设备接合样段（Codex，2026-11-15）

**当前有效状态（N577-27，2026-11-16）**：桌面MAIN577 r10保持。12cm上部板面、尾部材料和既有支座已安装。母岩去条带工程副本原生/普通720完成，规律刷纹减轻但仍像光滑体加细刻线，收益不足，停止不装、不补1080；本轮临时源码已精确回退。后续用户已批准MAIN578真实岩面材质重做，见顶部新阶段；不重开旧作者包。整体质感目标未完成。下方旧记录按时序保留。

用户已将六方向设为目标：岩体中尺度断裂、米制纹理、船体硬表面、材料区分、连接/人尺度、照明反射。先做砾环完整可见样段，再按实拍推进红隼与必要连接；首批派工或CPU检查不等于总目标完成。桌面MAIN576保持，原MAIN571区域构图阶段已完成。

已先在聊天给Claude完整主备提示词。主项WORLD14/source-surface-p1 → candidate-surface-p1，母岩+X自然面在原体量内细化，台地/槽/接点/未列面保持，最多16000三角/两槽；允许一套<=2048 BC/N/ORM、两个私有MI，米制铺展。备用WORLD11/source-connections-p1 → candidate-connections-p1，belt_mine/001输送机与002破碎机接合，保轮廓/旧query，增面<=1500、零新图、最多两个私有MI。契约ART-WORLD-14-surface-readability-main577.json（7a9d3588）；可复制提示词Surface577/claude-prompt.md。

工程独立源面测量：自然岩图集域624×312，较模糊方向面积加权中位数约0.57源像素/米；切面约128。自然侧壁仅四层深部环，整体平滑法线不能代替断裂平面。报告Surface577/surface-diagnosis.json；不是屏幕/mip实测。MAIN576已修复的DF黑斑不重验、不烘焙。Surface577/views.json直接引用两档原生near/berth四张原图、完整相机与太阳，避免作者再强制朝向。

每主备最多两次尝试，CPU主两组/备一组，不长渲。工程只验新增风险、普通两档同位对照有明显收益才安装并更新桌面。母岩新候选尚未收到；中央泊位3.17–3.85m短支座间隙列后续，不以遮住算接触。个人档不访问，Unity/冻结包/既有已验成果保持；本轮不封包、不改正式游戏资源。

MAIN577 工程补充 N577-01：红隼后续样段的原生材质盘点已完成。普通权限NullRHI只读加载六个正式材质/贴图副本，实际主壳M_K01_Surface的Normal未接；BaseColor/ORM、sRGB/Masks、1.0倍率正确。读取后六份副本按SHA清除，正式资产未变，无GPU/窗口/OS输入，不读个人档。首个沙箱内CIM查询受限时尚未启动引擎；改在普通用户环境运行现有安全守卫后通过，未提权为管理员。

源面盘点：右舷漆面343三角、结构面255三角，较模糊方向密度中位数分别148.91/148.50源像素每米，明显区别于母岩0.57。源ORM采样漆面粗糙度中位0.467、结构0.675，均为非金属涂层；不是绑定错误，不直接把涂装改成裸金属。已装MAIN550标记、主壳6979三角身份保持。后续应优先板面厚度、收边/接合；若引入私有非平法线，旧UV修改后保留的切线必须重核，不改共享母材质。证据Surface577/hull-native/read.json、protection.json及hull-next-stage.json。

这只是第二阶段工程预备，精确几何改动域与可用深度尚未批准，不追加Claude任务、不重做MAIN550或旧反射试验。当前母岩/设备主备尚未出现候选；桌面MAIN576保持，整体目标继续active。

MAIN577 工程补充 N577-02：后续红隼板面范围已完成源几何筛查。343个漆面沿导入平均法线向内5cm构成闭合三棱柱，对原可视邻件做逐三角分离轴检测，71面需避开、272面未命中邻件；先前四点射线只找到31面，不能把采样当全域净空。邻件含加强带、接缝背板、姿控基座与座舱边框，保持这些原连接，不统一全壳内凹。

剩余源面分成两个连续域：上部约4.97平方米、下部约2.93平方米。后续优先上部一段完整板面与收边，保护MAIN550型号/赭带的原UV、外轮廓、周界与内饰；不是把272面全部授权重做。源几何示意 hull-scope-side/top.png 不代表新涂装或实拍。5cm只是此次棱柱查询深度，不是统一获准切入量；实际候选仍须核自身接缝/保护面和当前邻件，不追加全量回归。

证据：Surface577/hull-clearance.json、hull-panel-volume.json、hull-scope.json。无网格/材质/正式工程修改，无GPU或封包；桌面MAIN576 r3保持。本次未增加作者任务，MAIN577母岩/两设备主备继续；已看到source-surface-p1及纹理制作脚本，尚无冻结candidate-surface-p1，不能作为交付验收。绘图先因环境无matplotlib停止，改用已有Pillow生成几何诊断图，无下载或新增依赖。

MAIN577 工程补充 N577-03：两档实拍观察器已备在Tools/Surface577/observer.inl，未接入或编译。复用MAIN576普通航路与正常轨道机位，只保留700m近进近/靠泊两组，每档4张；旧件→候选同位替换，不再把旧母岩隐藏来充当前图，模拟只在同位对照时冻结，恢复后跑候选。旧X/C与2km重复检查移除；新碰撞、阴影和实际观感仍需新候选原生/普通客户端验证。CPU准备不写成实拍通过。

另定位作者耗时：只读确认过PID51936在运行，约26分钟CPU但新FBX尚未输出，不能归因末尾距离循环；后该PID退出，工程未操作它。第一次独立前缀复现遇作者并行改源码，不作结论；固定4be24b52源码快照后，单BLAS线程下约15秒完成细分/内缩检查，未执行后半段、未写作者目录，不当作整包通过。

给Claude的效率补充（已先在聊天给出，不新增美术任务）：后续G.mesh_dist可复用Tools/Surface577/mesh_distance.py，精确谓词仍用原G.tri_dist，只以AABB距离下界剪枝；例如 G.mesh_dist=lambda a,b:mesh_distance.mesh_dist(a,b,G.tri_dist)。两个已发布真实源样本保持5.0cm/210.0cm，约0.8秒/0.07秒；小型穿透/平行/最近对排序用例与穷举一致。distance-optimization.json记录来源与实际筛选对数，这不是整体加速倍数或新候选验收。几何与依赖SHA不变时缓存结果，改纹理不重算全场；不停止当前作业、不改冻结包。仅制作/CPU工具增量，桌面仍MAIN576。

MAIN577 工程补充 N577-04：已先在聊天告知并给出下一阶段提示词，排在当前母岩与设备接合两项之后。ART-K01-01-hard-surface-main577.json锁定右舷前壳part_02484上部约4.97平方米的连续板面；保外轮廓/边界/内饰/现装MAIN550字样与赭带，只局部向内最多4cm、仍需实际邻件核对；一个FBX净增<=1200三角，复用五槽/贴图，零新图/材质。不是全壳统一内凹或重涂。正常整船原图与机位来自Identity550，岩体实拍机位不能代替船壳收益图。

备用只读核同画面动力肩生硬明暗分块的确切来源，不改件、不新增渲染。完整提示词Surface577/claude-hull-queued.txt。完成当前主备后可直接开工；不改变已签发母岩契约、不要求重包或打断当前进程。每项最多两试，无正常视距收益即停。

原生导入脚本Tools/Surface577/import_main.py与native_main.py已准备，未执行：仍等冻结candidate-surface-p1及独立CPU通过记录。复用已装母岩500cm私有自阴影偏置，原阴影仍开启；新几何须实拍。没有新GPU通过或桌面更新，个人档/Unity/冻结包不动。

MAIN577 工程补充 N577-05：作者当前FBX dbebc1ed已按内容SHA做独立几何检查，14942三角；8701个范围外源面的角点/绕序/法线保持，4457个切削面UV亦保持，封闭有向流形通过，三类保护体逐三角SAT及中心包含检查无侵入。报告Surface577/geometry-dbebc1ed/geometry.json；期望数组压缩存放，作者构建报告已固定副本。此时尚未冻结交付，不能称整包/原生/GPU通过；冻结后FBX与依赖SHA相同则复用本项，只补包身份和新增检查。未修改作者文件、正式资源或桌面，全部后续阶段仍保留。

MAIN577 工程补充 N577-06：母岩candidate-surface-p1已冻结（54120eae，27文件），网格dbebc1ed及三贴图与此前工程快照一致；复用独立几何与隔离原生重开结果，无重复导入。材料实例仅工程路径映射为Surface577根目录，参数相同。普通MAIN577（db4e2ac9）720/1080自然北辰→砾环、query和8张同位对照均跑完，两个进程退出。

视觉未通过：旧贴图糊面有所改善，但新自然岩表面细碎硬折纹遍布，近进近下缘与靠泊后墙有揉纸观感。按E577-01发唯一剩余一次贴图定向返修，优先逐块倾斜高度/法线；这是源码推断，未冒称平法线诊断证明。网格/UV/切面/曝光保持，新目录最小增量；不改冻结包、不安装本候选，桌面仍MAIN576 r3。回执ART-WORLD-14-surface-main577-review.json；原图/SHA见Surface577/originals-for-claude.json。提示词已先在聊天给出，随后继续已排红隼阶段，不无限精修。

设备接合备用candidate-connections-p1同时已交（2b97f8ca）：新增1064三角，旧140/384三角的角点、法线、UV与槽位保持，包络无扩张；仅这部分CPU通过，原生/视觉待验。首次工程误用了禁止点UV的岩体读取器，已改用这些设备原来验收的解析器，未放宽既有岩体检查或修改作者文件。所有个人档、Unity与冻结包不动。

MAIN577 工程补充 N577-07：母岩第二次贴图candidate-surface-p2（be467032）已隔离导入重开；原生顶点/索引/法线/UV与p1逐数组相同，不重复几何检查。两设备candidate-connections-p1（2b97f8ca）原生616/972三角及原面保持通过；旧破碎机小UV焊接差异与原已装缓冲一致，新面仍按严格源UV核对，不放宽新面标准。

普通MAIN577 r1（f2f19386）720/1080自然北辰→砾环及12张同机位原图完成，原设备query、碰撞和实际到港通过，两个客户端退出。实拍结论分开：母岩碎折纹下降但出现整面均匀刷纹，岩性收益不足，两试停止、不安装、不要求第三次返修；设备料斗圈梁、斜撑和支脚在正常靠泊视距可辨，通过，工程拆出设备单独发布，不把失败母岩混入桌面。回执surface-main577-final-review / connections-main577-review，原图与SHA见Surface577/originals-r1-for-claude.json。桌面目前仍MAIN576 r3。

Claude继续已经开工的ART-K01-01-hard-surface-main577主项与只读备用，不重复出母岩或设备包，不新增忙碌任务。现装母岩的旧质感限制保留，整体六方向目标仍active；存档、Unity、冻结包不动。

MAIN577 工程补充 N577-08：设备独立版MAIN577 r2（e0a0e33b）已通过普通720/1080同位前后四张实拍、自然北辰→砾环航路与原query保持，并安装两件私有网格和两行visualAsset。母岩保持MAIN576原件。桌面程序按既有白名单更新；快捷方式字节、目标与原存档参数不变，个人档未访问。原图与SHA见Surface577/originals-equipment-for-claude.json，发布和回退见normal-r2/installed.json及production-r2-before。两个客户端已退出，不声称完整性能测试。

红隼candidate-hard-surface-p1（9e3cdc83）已核全包身份，独立重算两张CPU差异72/98像素，并直接审阅正常尺寸前后图。采纳“两试无明确收益即停止”，不原生导入、不实拍、不安装；现装网格SHA保持。动力肩备用为来源推断，未做本轮原生证明，不修改已验折面或共享材质。原契约未禁止域内新增边线，不能把“不准重切”作为已证实限制；但本轮不追加第三试或扩大范围，无作者返修/重包。

已先在聊天给出第三阶段提示词：只补中央泊位板两侧到母岩的低矮基座，依ART-WORLD-14-pad-supports-main577.json；备用只读核正常可见的尺度接点，不出小装饰。母岩/船壳质感目标尚未达成，保留明确限制，整体MAIN577继续；旧源、Unity和冻结包不动。

MAIN577 第三阶段接口预检：ART-WORLD-14-pad-supports-main577.json（3f1fbd8a）已在磁盘，作者可开工。两侧范围X[-65,65]m、Y[-59,-47]m或[47,59]m、Z[-6.5,-2.15]m；顶面只允许列明0.1cm接触，底面按旧母岩实面接合。162个有限竖向采样间隙3.28–3.85m，不充当连续座合/净空验收。主项最多2网格/2实例/2000三角、只复用MineFrame；完整场景正常进近先判可见性，无收益即停。

原装配加载器会把新增行变成QueryOnly，所以不能只加数据行就宣称NoCollision。待候选后仅为这两个明确ID做显示层分支，旧默认query不变；不新增通用碰撞开关或重复加载器。当前只写预检，没有新运行时代码、原生导入或实拍。备用为000装载门架/004矿料储存区的原图尺度核对，无确证问题即停。对照与接入要求见Surface577/pad-integration-preflight.json；当前桌面MAIN577 r2已发布，红隼与母岩失败候选不在发布内。

MAIN577 工程补充 N577-09：等待第三阶段候选期间，只做了一次普通权限、无窗口NullRHI材料读取。密封条mat_0203为非金属/粗糙度0.84，Seals为非金属/0.90，TrimSteel为金属度0.90/粗糙度0.35；已装参数本身有明确区分。喷口mat_0244的标量Roughness=1不是最终粗糙度，父材质用OneMinus处理线性MetallicGlossMap，不能据单个标量误调。五网格槽位与相关21资产身份已核，宿主临时复制按SHA撤回，正式资源不变。

追加只读核对了红隼两份实际窗实例MI_mat_0192/0193，均继承双面半透明M_Glass_TwoSided；粗糙度和透明度由贴图乘倍率，源图R中位33/255、alpha中位66/255（包含窗框区，不是屏幕采样）。已补继承图来源，仍未核当前运行时覆盖或新增GPU画面，不称玻璃观感通过。既有MAIN407压暗天光/关闭反射实验没有确证收益，不重跑、不改曝光。证据Surface577/material-roles-native及material-scope-review.json。源码身份不足以替代画面目标；母岩/船壳质感限制继续保留，不把参数核对记成整体完成。

MAIN577 工程补充 N577-10：第三阶段作者基座当前只有制作源与首次CPU对照，09:47进程核对未发现仍在运行的本项目制作任务，冻结candidate尚未交付；不把等待记作后台完成。备选清单把belt_mine/004误称矿料储存区，实际为切岩面，矿料箱是010–012，作者源已记录此更正；未据此扩造新设施。

工程独立推进正常靠泊视野里的中央工作面：现装140×120m泊位只有M_Industrial纯色。隔离新建M_W14_Berth/MI_W14_Berth，复用已装W10甲板BC/ORM，按Engine Cube实际UV设24m图块/6m铺板，Tint统一0.5；零新贴图、零增面，不改标线/工作面/原UBox/作者基座/其它港口或光照。原生已保存重开并核图连接，记录在Surface577/pad-material/native-r7。前几次工具接口错误的日志保留，没有放宽资产检查；GPU观感尚未判定。

MAIN577 r3普通候选只加这一个材质替换，计划普通北辰→砾环、原碰撞保持与720/1080同机位前后共4图；不重复完整经济、维修或已验设备流程。通过才正式复制两件私有材质和更新桌面；桌面目前仍577 r2。此项只是材料区分增量，不能替代未达成的母岩/船壳目标；个人档、Unity与冻结包保持。

MAIN577 第三阶段基准勘误 N577-11：普通r4合成K01航路实测板顶−165.500012cm、板底−215.500012cm；ConfigureSurfaceHull在初始化后按船体净空下调，旧契约−215只是构造值。r3截图前固定高度断言失败已保留，r4按权威船体规则及前后完整变换核对通过；游戏碰撞没有修改。作者只将基座顶接触边改为−215.450012cm，保留0.05cm接触，不整体移动、不改母岩底座接点。契约补充ART-WORLD-14-pad-supports-main577-floor.json。此为工程勘误不占造型次数，可复用原CPU对照，只复核新增接触风险。完整提示词已先在聊天发出；无第三次母岩/船壳尝试，无备用新资源。

MAIN577 工程补充 N577-12：中央泊位材质普通r4（8d8b697f）720/1080各一组前后四张原图通过，能在正常尺度读出6m铺板，不再是整块平色；复用既有Finish561两贴图，只新增M_W14_Berth/MI_W14_Berth，零新纹理/面数/碰撞/灯光。两档均自然到达，Pad原extent与完整变换、设备query保持；两档实测板底均−215.500012cm。r3固定构造高度误断失败保留，r4只修验收观察器，不改高度规则。六个当前回执反例检查通过，未重跑无关经营流程。原图与SHA见Surface577/originals-pad-for-claude.json；回执ART-WORLD-14-pad-surface-main577-review.json。已按程序白名单更新桌面r4，快捷方式和原存档参数未变，未访问个人档，所有测试已退出；Unity/冻结包未动。基座作者尚未冻结，N577-11高度勘误已先给提示词；没有新增第三次船壳/母岩尝试，整体目标仍未完成。

MAIN577 第三阶段 N577-13：基座p0-r1（d4226088，26文件）已出现并完成独立SHA/FBX/槽位/轴向/保护盒核对，顶接触0.0499999cm；逐角确认只改顶部环Z，母岩接点和XY保持。初版p0（431e9aea）接触为0.550012cm，保留失败记录不导入。原生两资产导入在10:24:52检测到consent.exe（47380）后守卫停止自有PID64036，用户已确认是本人主动操作，工程未操作窗口；进程消失且确认无目标资产后，native-r2按相同守卫恢复，导入/重开通过、零窗口/端点。逐三角最大位置误差0.000592cm，UV误差<1e-7，法线最小点积0.999987；原失败证据保留。OuterArt只对两指定ID/路径放行NoCollision，r5启动因封包分支漏带已发布PadSurface577材质而失败，原回执保留；r6已补齐并确认宿主清单包含两材质及两基座，普通720实拍进行中，未改正式assembly或桌面r4；原query规则保持。r1 README遗留p0数值按作者handoff勘误与manifest/reports读取，不重包。未把原生通过写成实拍通过。

MAIN577 工程补充 N577-14：基座p0-r1（d4226088）两件936/882三角已通过隔离原生重开及普通r6两档同机位四张实拍。泊位两侧露出端有连续低矮承托，是局部接合收益，未改善母岩/船壳整体质感。普通两档自然到港、原pad完整变换/碰撞和设备query保持；基座初始加载与当地激活均NoCollision。安装两资产和两assembly行，零新纹理/材质/灯光；原图与SHA见Surface577/originals-supports-for-claude.json，回执pad-supports-main577-review。r5漏带已发布PadSurface577材质导致启动失败，保留原失败；r6只修封包依赖，C++与r5相同。桌面按32项程序白名单更新到r6，快捷方式及原存档参数保持，个人档未访问，Unity/作者冻结包未改。10:24授权进程由用户确认系本人主动操作，未干预；两个普通客户端已退出。Claude本基座无需返修/重渲/重包，无第三次母岩或船壳尝试。整体目标继续active，材料/光照观感仍需有证据的下一步。

MAIN577 光照诊断 N577-15：只读NullRHI加载当前普通版同SHA地图（508aace0）确认两盏方向光：DirectionalLight_0强度1.1/优先级1，DirectionalLight_1强度1.2/优先级0，均可见且投影；天光0.5。FlightVisuals仅选择前者按恒星转向，第二盏保留固定方向。此为新的具体诊断线索，不是已经证明的观感根因，也不是重复MAIN407的天光/反射关闭试验。scene-lights-native读取18次守卫检查零窗口/端点，地图与宿主SHA未变，无Play/存档。隔离灯光观察器只在原生自然进近同一机位比较第二盏1/.25/0并恢复，保持当前r6资源、恒星光、曝光、天光不变；不安装诊断二进制。隔离720p三态实拍完成并逐张审阅：降低次光主要变暗，原岩壁/船壳质感限制仍在，无足够收益；停止、不改正式灯光，不追加1080同样诊断。原光强已恢复，客户端退出。负结果与三张原图见Surface577/lighting-probe/review.json。

MAIN577 用户批准新边界 N577-16（2026-11-16）：原红隼4cm两试停止、冻结不装。用户明确选择“允许一版大块面样段”，现仅在相同191源面/约4.97平方米域内把内凹上限放宽到12cm，保持周界、外轮廓、内饰和MAIN550标记；允许域内重切成2–3块连贯大板面/宽收边，额外只一版，无收益即停，不以换目录重置次数。源邻件8/12cm棱柱筛查无命中，仅是前置证据，非候选完整净空通过。

已先向用户给出Claude主备提示词。新契约 ART-K01-01-large-panels-main577.json（f60aa35e），完整提示词 Surface577/claude-large-panels-prompt.txt；新source-large-panels-p2/candidate-large-panels-p2，作者单写制作目录，工程只写契约/证据。主件最多净增1200三角、五旧槽、零新图/材质，一组720正常整船CPU对照；备用只读核主件与邻接结构接点，复用数据不重渲。候选到齐才隔离原生/普通两档验新增风险与实际收益。桌面仍已验r6；负收益灯光诊断停止不改正式地图。此为派工和范围决定，未生成新美术、未宣称目标完成。提交待定。

MAIN577 工程补充 N577-17：用户额外批准的一版12cm大块面candidate-large-panels-p2已交（de737cda，22文件，7443三角/+464）。全包身份通过；独立检查发现283个收边三角绕序与法线同时朝内（E577-02），不是新造型问题。工程在包外仅交换这些面的角点次序、反转法线并保持UV/切线角点关联，修正版FBX为5b48a588；原作者64b6f015与冻结包未动，不追加一次造型尝试。

修正后独立复算：最大内凹12.00000000014cm、6890个未改面位置逐角点保持、周界/271条开放边/五槽保持。作者称属性逐角点相同需勘误：旧法线与UV经过12位小数舍入，最大约5e-13，不是位相同。隔离导入并重开已通过，7443面/两层UV/五槽/原碰撞设置保持，原生位置误差0.000104cm、最小法线方向点积0.999979；UV0按现装半精度一致，未宣称原生逐角点UV1导出验证。回执large-panels-main577-review、Surface577/large-panels/各报告留证。普通r7两档整船实拍尚待完成，桌面仍r6。

玻璃补充诊断结束：现装已为SurfacePerPixelLighting；只在测试客户端将Lumen前层反射0→1，同光照/曝光/机位720两组。整船变化小，驾驶座反而有模糊反光，停止不接入、不加1080重复诊断，正式材质/照明未改。Surface577/glass-probe/review.json明确test-only及负结论。个人档未访问、Unity与冻结包不动；整体六方向目标继续。

MAIN577 工程补充 N577-18：用户批准的额外一版红隼大块面已收口。工程修正版5b48a588在普通Shipping MAIN577 r7（2fde8995）720/1080两机位前后8张原图通过：型号上方宽收边与内凹在正常整船视距可辨，未见新增露缝、反向黑面或串色，前后机位/曝光/材料/会话/NoCollision一致。收益只限该局部；整船大片平色、动力肩旧折面与母岩限制仍在，整体六方向目标未完成。

一件私有网格已安装至Inspection577/K01LargePanels，旧Exterior417网格与五个材质全部保留；运行时只替换此visual路径与三角计数。桌面稳定程序已更新r7，快捷方式SHA及原存档参数保持，个人档未访问；两档客户端均已退出。回执large-panels-main577-review、原图索引Surface577/originals-panels-for-claude.json、发布/回退desktop-installation-r7与production-panels-install。30帧稳定采样未见明显新增开销，不称完整性能验收。

原candidate-large-panels-p2仍有E577-02但冻结不改；工程修正单独留证，作者无返修/重渲/重包或额外造型版本。N577-17玻璃诊断未随版接入。给Claude收口提示词Surface577/claude-panels-close.txt；下一制作域尚未签发，不为保持忙碌追加重复样板。只复用了未受影响r6验收，没有重跑货运/存档/航路全回归。Unity与所有冻结包保持。

MAIN577 工程补充 N577-19：r7发布及大块面局部已收口，未复验已通过图。已先在聊天给Claude下一完整样段提示词：只做双发动机外露机匣part_02511/02512的材料分层；源逐数组盘点每件1728三角/1604顶点，三槽面数360/1080/288，两层UV。现有三个材料角色已存在，不把观感不足说成错绑，也不改喷口/核心/尾焰、动力肩折面或主壳。

新契约ART-K01-01-drive-material-main577.json锁定两件UV0/匹配切线，零增面、一套最多1024 BC/ORM、最多三私有实例，复用M_K01_Surface。以r7后斜整船原图/同机位检验涂装、固定环金属与防热带的区别；最多两试，无正常视距收益停止。备用只读定位尾部中央灰板源面与用途，给下一范围依据，不建模/不追加渲染。本次是新机匣范围，不是旧板面第三次尝试。

原生补查已完成：两件现装网格三槽绑定与源一致；新增读取mat_0240和mat_0243，mat_0238复用旧读数。mat_0240为M_Industrial，mat_0243为M_PBRTextured且粗糙度由线性贴图与OneMinus驱动，不能把标量1误读成最终粗糙度1。没有证实错绑，后续是外观样段而非缺陷修补。NullRHI普通权限只读退出，零窗口/端点，两份临时网格按SHA清除、正式12项资源SHA不变；沙箱CIM预检被拒后在普通用户环境通过守卫，未提升管理员权限。证据Surface577/drive-material-native/read.json、protection.json、read-safety.json。未导入新候选、未改游戏材质、未占GPU或重封包，桌面仍MAIN577 r7；源范围drive-material-scope.json，完整提示词claude-drive-material.txt。个人档不访问，Unity与冻结包保持。

MAIN577 工程补充 N577-20：在检查剩余工程项时发现并实证r7封包回归：正式工程为108件，但直接提取r7成品PAK的World428/Data/assembly.json只有106件，缺pad577/baseN、baseS，其他条目相同。原因是release.py把支座与108件表限定在normal-r5/r6；r7退回旧equipment表。N577-18关于“旧支座保持”的描述不成立，r7宽收边实拍仍有效，不重验；原r6支座资源/几何验收保持。

已移除按证据目录名限定的分支及旧106件覆盖，>=577封包读正式装配表；封包完成后直接提取实际UFS表，与本轮正式输入比较，不一致即停止发布。准备r8，仅复用现有两档支座同位前后图和原query/到港断言，不重导入/重建网格，不改玩法或存档。失败原包与提取证据保留在Surface577/packaged-assembly-r7；普通修复版尚待封包/实拍/桌面切换。

Claude机匣source-drive-material-p3已出现制作源，但没有冻结候选，不验初稿、不改其文件；原N577-19主备继续。母岩/玻璃旧诊断不重复，无新增作者任务或第三次美术尝试。个人档、Unity与冻结包不动。

MAIN577 工程补充 N577-21：r8 已修复并发布 r7 的两件支座漏装。直接提取 r8 PAK 核对 World428 装配 108/108，原 r7 106/108 失败证据保留；封包现在使用正式装配表，移除按 r5/r6 目录名分支及旧表覆盖，并在封包后核对实际 UFS 内容。游戏源码和 EXE 仍为 2fde8995，资源包 SHA 为 ea5bb933；不能仅凭相同 EXE 当作相同资源版本。

普通客户端 720/1080 各一组前后共四图已逐张审阅，两端露出板边的低矮承托恢复，原 query、泊位完整变换/碰撞和自然到港断言通过；仅恢复 r6 局部连接，不声称母岩或整船质感已改善。不重跑已验的 r7 船壳及经营流程。Surface577/normal-r8、originals-restore-for-claude.json、desktop-installation-r8 留证；原作者包、旧实拍索引与原生几何回执不变。

按程序白名单更新桌面稳定入口，全部安装文件校验完成，快捷方式及原存档参数保持；未访问个人档，Unity 与冻结包未动。编辑器仍 MAIN507、分发包 MAIN300，本次未更新。两档客户端均已退出。作者机匣 candidate-drive-material-p3 已冻结出现，接着核对交付身份与新增材料风险；无新增派工、无重渲要求。

MAIN577 工程补充 N577-22：机匣 candidate-drive-material-p3（04550008，29文件）身份与独立白名单通过；两件各1728面，只有UV0/切线变化，几何/法线/UV1/槽名与归属保持。两贴图、三私有MI与两网格已隔离导入重开，逐三角位置误差0.0000244cm、UV0半精度误差0、法线点积>0.99998。首次脚本误信UE材质setter返回值（UE实现固定false），第二次槽名须get_editor_property读取；均是工程脚本问题，失败日志保留，已保存资产分阶段复用，不占作者造型次数、不改冻结包。

普通r9只加两件visual启动绑定，拍720/1080后斜整船前后四图；原喷口/尾焰、碰撞、参数、存档不改。作者CPU基线未采现装mat_0243贴图，因此不凭CPU认定收益。两次作者尝试已用满，不再深化本局部；真实收益通过才正式安装和更新桌面。当前桌面r8保持，整体目标未完成。

MAIN577 工程补充 N577-23：机匣P3已完成普通r9 720/1080后斜四张前后实拍，原生路径/私有材质、机位/曝光、几何/碰撞/合成档保持均通过；目视仅弱明度变化，现装原来已有环带与防热色差，未达到正常整船视距的明显收益。停止、不安装、不追加第三次。完整候选、两次脚本失败及原生证据保留；三个生产源码/封包增量按前置SHA精确回退，新增观察器归档，七资产仍仅隔离宿主。桌面r8及快捷方式未变，个人档未访问。回执ART-K01-01-drive-material-main577-review.json，原图Surface577/originals-drive-for-claude.json。不是技术导入失败，不以CPU弱基线判通过。

MAIN577 工程补充 N577-24：已先在聊天给完整主备提示词并落盘ART-K01-01-stern-surface-main577.json。新范围仅part_02484尾部封闭面的160面（2006–2165，10.65m²）UV/材料，允许追加末尾私有槽，原五槽和其余面保持、零增面；不重开已验上部板面或失败机匣。主项工艺边带/安静深灰场，最多1024 BC/ORM和一MI，两试无正常收益即停。备用只读分解母岩P2法线源码，工程将做未曾执行的单输入平法线诊断；不发第三次岩石制作。源/原图/停止边界齐全，可直接开工。整体质感目标仍active。

MAIN577 工程补充 N577-25：母岩P2平法线隔离诊断完成，720p同机位两张原图已直接审阅。几何、底色、ORM、光照曝光、相机和合成会话完全保持，只切Normal；结束恢复原材质。平法线减少局部细折痕，但全幅方向刷纹仍在，不能归因为Normal一项或仅减弱Normal解决。源码同一地层带同时写入反照率（约4.68/2.34m波长）与粗糙度；这些是剩余贡献来源的证据，不是三项贡献的独立定量归因。候选P2仍否决，现装MAIN576母岩不变，不追加第三版或1080诊断。首轮旧cook缺新泊位材质而启动失败，第二轮只换回与旧cook SHA一致的OuterPorts后成功，失败保留。诊断原图Surface577/originals-rock-normal-for-claude.json，review在rock-normal-probe-r2。普通桌面r8保持。

作者新尾部样段candidate-stern-surface-p4（671c95c2，27文件，两次已用满）已到，下面继续只验160面UV/私有槽增量，未安装；该新项不等于重开已停止的机匣。

MAIN577 工程补充 N577-26：candidate-stern-surface-p4（671c95c2，27文件）独立白名单、原生导入/重开及普通r10两档四张整船对照完成。7443三角/几何/法线/UV1保持；只有160面UV0与追加第六私有槽，原五槽/其余7283面不变。原生位置最大误差0.000104cm、UV0半精度误差0、法线点积>0.99997。普通720/1080的尾部连续工艺边带可读，中央涂装与周边壳体分界清楚，无新轮廓/露缝或可见渗色；这是局部收益，不称全船材质完成。

四私有资产已定向安装，普通r10验收通过并更新桌面；快捷方式SHA和旧存档参数保持，个人档未访问，Unity/作者冻结包不变。EXE c4dc22add74d7dd76c210700e2217cc2ce9451583d1151bae7b86002ca56e164；成品装配仍108/108。回执ART-K01-01-stern-surface-main577-review.json，原图Surface577/originals-stern-for-claude.json，桌面Surface577/desktop-installation-r10.json。原r8回退保留。两档短帧时仅作信号，不当性能基准；未重跑无关航次/经济/旧上板验收。

机匣P3停止不装；母岩P2仍拒装，N577-25平法线诊断已将剩余方向纹理问题与仅法线问题分开。作者本轮主备已交齐且收口，无返修/重渲/重包，不为持续忙碌追加第三次。整体MAIN577目标尚未完成，剩余岩体需新的纹理组织方案与边界；旧两试限制保持。Claude收口提示词Surface577/claude-stern-closeout.txt。

MAIN577 工程补充 N577-27：基于平法线单输入诊断，在工程独立目录只去掉P2生成器底色与粗糙度中的全域正弦条带；平均线性底色保持，N/AO/金属逐字节不变，粗糙度最多4/255变化。四私有资产隔离导入/重开通过，几何/槽位/碰撞复用P2已验原生数组，未重导FBX。普通r11真实北辰→砾环与近进近/靠泊720四张原图通过流程和同位检查，但目视仍为光滑体加均匀细刻线，不能称可信岩石，拒绝安装并停止本次修正，不追加1080或其它系数尝试。

首轮继承了船体样段的haven演练档，入口守卫正确拒绝；保留失败，换回原母岩outer_hub合成档，复用同一EXE/cook完成；临时捕获复用校验通过拒绝错误源码/未批准输入的反例，未重封包。本轮运行源码/封包临时挂接全部按前SHA恢复，正式资产、装配108项、桌面r10和快捷方式SHA保持，个人档/Unity/冻结包不动。原图索引Surface577/originals-rock-band-for-claude.json；工程结果rock-band-fix/final-review.json及rollback.json。客户端均退出，无窗口/OS输入。

母岩旧两试和本次工程最小修正均已停止。已向用户询问是否另开真实岩石参考驱动的材质阶段（保轮廓/台地/碰撞/灯光，最多两版）；在选择前不派第三次旧任务、不重包、不虚报整体完成。Claude无需返修或重复渲染旧包。

## MAIN576 · 砾环大型母岩已验收并更新桌面（Codex，2026-11-15）

MAIN574母岩152994ca通过并发布MAIN576 r3。新增一块约580×550 m、厚246 m的整体母岩（9920三角/两项旧材质），切削台地承接两侧设施，普通近进近能读成岩上采掘基地，靠泊周围由黑色虚空变成岩面与切岩壁。原岩带、105行既有装配、泊位工作面、航线和进近净空保持。MAIN571环境首个样段的正常游玩构图目标完成；不宣称所有支承细节或任意视角已完工。

独立源件/保护体检查、原生导入与重开、当前普通720/1080各6张同位前后图均通过；真实北辰→砾环航路、X/C接管、母岩查询命中和靠泊同时通过。原图12张已直接审阅；前视坐姿在该航段背对基地，不捏造驾驶座收益。新岩体固定LOD0，不引入换档；30帧短样本中配对中位帧耗差为−0.080～+0.386 ms，只说明本次定向样本未见显著退化。

首轮近景出现错误的黑色三角阴影。已在工程私有母岩资产把DistanceFieldSelfShadowBias从0设为500 cm，重开确认几何/法线/UV/槽位/碰撞不变；最终普通实拍使用正常全场阴影与原曝光。关闭阴影的诊断图不作为验收或发布。原native前件、诊断与失败证据保留，作者包不改。

正式Content仅新增私有母岩uasset及assembly一行；桌面程序按白名单更新MAIN576 r3（45ed8c63），快捷方式字节、目标与原存档参数不变。回退normal-r3-capture/rollback-571-program及production-before/assembly.json；个人档未访问，Unity与冻结包未动，客户端已退出。回执ART-WORLD-14-mother-rock-main576-review.json；原图/SHA为Foundation574/originals-for-claude.json。

保留一项已知细节：中央运行时泊位板下仍有3.17–3.85 m几何间隙；本轮高机位不证明物理接触，也不因被遮挡而记成承力通过。大型依托和正常构图已改善，完整底部短支座细化另议，不恢复与母岩相交的旧MAIN572八行。

给Claude：母岩本轮无作者返修、重渲或重包；只按上述原图索引引用。UI19星图staging-p0（a444a776，27文件/26哈希）已做身份登记，当前只通过身份核对，尚未做浏览器/Slate验收或接入；无需另出小包等待工程审阅。N374-01仍随下一次实际UI11交付。

## MAIN575 · 等母岩期间补星图工程接口（Codex，2026-11-15）

MAIN574仍是当前美术主项，source-foundation-p0已有、冻结候选尚未交付；不催促重复出图、不恢复MAIN572细梁独立发布。工程只在Tools/Navigation575准备隔离导航面板控制器：地点坐标读WFStellar，点选/取消只改UI局部状态，确认调用现有ChooseDestination；任务分别定位接单港、打开委托详情或定位已载货交付港。不接新改航权限，不修改原Session/Gameplay/存档格式。

只做普通权限NullRHI定向编译与合成内存档断言，核取消、拒写/重试、重建控制器、装卸/只读/暂停/在途/跨星系限制。作者UI19源和所有冻结包不动；暂无Slate页面接入、GPU或新发布，桌面MAIN571保持。母岩候选交齐后优先回到整体环境验收。证据Navigation575/plan.json，工程占用Tools/Navigation575，Claude继续MAIN574和已开工MAIN573。

MAIN575 工程结果：隔离地图控制器原生定向16项通过，源码仍只在Tools/Navigation575，正式Session/Gameplay/HUD未改。地点9项来自WFStellar；预览/取消不写盘，失败保留旧航线及预览，重试一次、重复确认不启航；任务区分接单港/原委托详情/已载货交付港。首轮唯一失败为测试误用天体ID mining_moon，实际合同源明确是港口 mine_surface，修正独立期望后通过，未放宽断言。回执Navigation575/review.json，面板快照索引与接入注意见ART-UI-19-navigation-map-main575-engineering.json。普通令牌NullRHI，窗口/端点0，隔离宿主恢复；不等同Slate、磁盘重进或GPU通过，不封包、不更新桌面。作者继续MAIN574母岩，UI19交齐后再接页面，不为本次工程快照另出小包。

MAIN574 工程接入预检：母岩可沿用EnableOuterArtCandidate，只往隔离assembly表追加belt_mine/foundation574行、更新实例数；不新造加载器，不放宽environment571的远景规则。旧固定编号表面不受影响。细节在Foundation574/integration-preflight.json；这只是源码预检，不代替新几何的原生/净空/视觉验收。作者当前f4_render已转为读取实际forward/up，仍未见冻结candidate-foundation-p0。

## MAIN574 · 砾环改为大型母岩上的采掘基地，停止细梁单独发布（用户纠正，2026-11-15）

用户指出仍是平面悬在太空；本轮方向改为整体大型母岩、切削台地与平台落点，不再靠周围碎石或细梁替代主体。原MAIN571目标继续，已装岩带只是局部增量；桌面MAIN571保持，整体合理化尚未完成。

MAIN572候选9042bb1a已核29文件，四网格隔离导入/重开与逐三角位置/法线/UV/槽位通过，最大位置误差0.00055cm；无GPU验收、未安装，无作者返修。隔离资产保留复用，不继续这八件的独立封包或实拍。回执ART-WORLD-14-belt-connections-main574-review.json。

已先在聊天给Claude完整提示词。主项按ART-WORLD-14-mother-rock-main574.json在source-foundation-p0/candidate-foundation-p0新目录交整体灰模；母岩最多3网格/16000三角，复用RockMass/CutFace，不新出贴图。允许改变新环境轮廓，飞船、实际泊位板、平台工作面、装卸/航路/原碰撞/灯光保留。运行时泊位板实际140×120m、Z[-2.15,-1.65]m，已补入Foundation574/runtime-pad.json；不能再漏掉装配表外的这一实体。

独立备用为平台/泊位到母岩的必要短基座接点，优先复用MAIN572，最多4新增实例/2000三角。有意岩-岩埋接与设备穿插分开；保护盒不变，新母岩不可用无碰撞掩盖净空。正常+X进近/正常外视必须读成岩上基地，不能只挑仰视；最多三组720 CPU对照/两次尝试，无整体收益停止。CPU图不作实机通过，工程后续按新候选只验新增风险。

MAIN573星图目录已开工，先保留并完成当前可交付步骤再接本项；星图确认目标后启航、任务快速定位的需求继续。无需重做MAIN572或已通过表面，所有冻结包/个人档/Unity保持；本轮未更新桌面。

MAIN574机位补充 N574-01（本轮工程增量）：Foundation574/camera-suitability.json按MAIN571两档真实相机与场景根变换复算，坐姿约2km帧的视轴距基地中心173.96°，整个获准母岩制作范围都在相机后方；不是母岩设计无效的证据。原图和actual-views.json保持，契约不重写。作者不要重渲这一帧来证明母岩收益，优先实际+X进近可见的外视（约6.04°偏角），坐姿只取基地真实进入窗口的航程/正常转头状态；若没有合格状态如实报告，不能改飞船姿态/世界/曝光凑图。该分析只核机位，不替代新模型、遮挡或GPU验收。母岩候选当前未出现，主备制作范围不变，不重复派工/封包。

MAIN574 N574-02（工程只读发现，2026-11-15）：当前作者 source-foundation-p0/f4_render.py 的 cam_of() 用原生 eye，但外视/坐姿强制朝-X、泊位朝+Y，并丢失站点旋转；不能叫原生同机位。已先在聊天告知Claude：用 Foundation574/native-camera-basis.json 的完整 site forward/right/up 与原FOV，旧坐姿约174°背对基地只作朝向限制，不渲作收益证据。已生成图可标构图示意；正常外视进近/泊位先交。此为交付前机位修正，不改契约SHA、不重做几何、不追加长渲染。

## MAIN573 · 星图选港与委托快速导航（用户提出，Codex派工，2026-11-15）

已先在聊天给Claude完整提示词。用户要在地图上选择目标、确认后启航，也能点任务快速定位。主项为F1航线与船务的可点选星图样板，替代港口长列表作为主要选择区域；先完成MAIN572再开工，不打断砾环连接件。契约ART-UI-19-navigation-map-main573.json，输出ART-UI-19-navigation-map-v1/source-p0与staging-p0。

交互：点港/点任务只预览，确认目的地才走现有写盘，随后按现有启航/C；不连带接单、装货或启航。远程未接任务定位接货港，本港未接任务进入原委托详情，已载任务定位合同交付港；航行中只读，不扩改航权限。失败保持旧目的地，原按钮重试。只读/装卸/当前委托/跨星系准入均保留，原因只在动作旁显示一次。

复用UI15标记和工作台配色；9地点按现源码星系米制坐标、不同星系分图，近邻局部放大，720地点名≥14px。不用旧FPlace局部坐标画星图，不凭空推航时/风险/路线；契约明确现有来源与待工程聚合字段，缺值隐藏。主交一个HTML、字段映射和6张CPU代表图；备用四种状态标记的重叠/灰度可读性，同包完成。最多两次，不渲长片、不改工程/存档/Unity/冻结包。本轮只完成契约，星图尚未接入，桌面仍为新发布MAIN571。

## MAIN572 · 砾环最小连接件制作；MAIN571岩带增量已发布（Codex，2026-11-15）

MAIN571两包2d5f3e19/9183a607无作者返修、重渲或重包。61实例/20720三角已通过CPU、原生及普通720/1080实际航路并更新桌面MAIN571；原图索引Environment571/originals-for-claude.json，按路径/SHA引用。外视近进近层次明显，坐姿收益小、泊位近景被旧设施遮挡；不是全环境目标完成。

当前作者仍按ART-WORLD-14-belt-connections-main572.json（9cfac397）制作N1/N2短承托、x±80m两条120m下挂梁和4吊挂：≤4网格/8实例/6000三角，复用MineFrame/Steel，无新贴图/灯光。ServiceTrusses原件18.3m深/53.6m宽不能直接套入3m深/2m宽，也不压扁；按完整三角面复核，不能只测梁中心线。备用只读015穿北平台的可见范围，未证实正常视距问题不改旧岩。

作者占用source-connectors-p1/candidate-connectors-p1，两次尝试、最多两组720 CPU对照；保持旧场景、航线、碰撞与冻结包。完成后接MAIN573星图样板；不打断已在做的连接件。工程整体MAIN571目标继续active。

## MAIN571 · 砾环岩带增量验收通过，桌面已更新；平台依托待MAIN572（Codex，2026-11-15）

作者布局2d5f3e19（950f9e13，20文件/19哈希）、连接方案9183a607（fee0807d，12文件/11哈希）身份通过。61实例/20720三角复用四种已装岩体和材质；六对宽包围盒重叠经精确三角面/包含检查无接触，航线禁入带最近559m。工程副本只规范frame/site、按交付取整变换重算bounds，61位置/朝向/比例未改；原0.50284cm元数据误差留证，不放宽阈值，不要求作者重包。

WayfarerBeltEnvironment独立地点入口已启用，不放宽旧2km守卫；每块近远岩配原查询网格，随原地点上下文启停/重定位，固定LOD0。原生实际地图两件合成探针核查询、旋转重定位、切地点和重复/部分安装拒绝；当前普通程序另核61件位置/比例/视觉查询配对及启动入口。既有设施/路线/灯光/曝光/玩法未改。

普通MAIN571 r2（c697429e）独立合成档北辰→砾环，720/1080自然航路、X/C接管及到泊通过；驾驶座近进近/手动轨道外视近进近/同轨道靠泊，六对12原图已直接审阅。外视近段有明确岩群层次、中央基地与通道无遮挡；坐姿前视收益小；靠泊前景挡住新岩带，基本不变。固定LOD0不新增切档；短帧时样本未见持续恶化，不称全面性能基准或任意视角验证。首轮24km机位无收益和观察器仪表未同步的失败审阅保留；仅修取图条件、普通Cabin.Apply和真实轨道输入，不靠移动岩体制造通过。

桌面程序已按白名单更新MAIN571 r2，快捷方式字节/目标/原存档参数不变，回退normal-r2-capture2/rollback-570-program；个人档未访问、Unity和作者冻结包未动。测试已结束。完整回执ART-WORLD-14-belt-environment-main571-review.json；原图/SHA在Environment571/originals-for-claude.json。连接方案北台经切岩面已接母岩，西端两处约4.2m缺口，南台缺依托；MAIN572候选完成前整体目标不宣称完成。

## MAIN570 · 砾环原岩与平台通过，合并取景改善更新桌面（Codex，2026-11-15）

MAIN568原岩a47ef265/平台a456cd41通过并发布。六网格仅UV/切线改变，原几何与作者法线保留；隔离导入重开、逐三角原生位置/法线/UV/槽位通过，六网格/三贴图/三私有MI、十二实例，零新增三角。平台复用北辰纹理，原查询碰撞原位保留。两档进近与北泊位共8张同机位原图已直接审阅，具体收益和限制见Rock570/visual-observations.json。

合并已验MAIN569 r1红隼默认外视31m→43m；雪鸮、缩放/拖动/Home、暂停与X/C接管保持，相关普通两档8图和输入证据直接复用。首轮观察器Map未初始化的退出3失败保留，修复仅在验收代码。相机拉远能留出环境空间，不宣称目的地始终在视轴中。

桌面已更新MAIN570，快捷方式目标/字节及原存档参数保持，程序回退normal/rollback-567-program。个人档未访问，Unity、作者冻结包、轮廓/碰撞/照明/玩法不变，测试已退出。MAIN568阶段目标完成；不重开MAIN562–567已过内容。原图/SHA见Rock570/originals-for-claude.json；回执ART-WORLD-13-belt-mine-rocks-main570-review.json。

给Claude：两包无作者返修、重渲或重包；按上述原图索引只读引用，保持冻结，不追加装饰。N374-01仍随下一次实际UI-11。

## MAIN569 · 等待作者期间改善红隼默认外视取景（Codex，2026-11-15）

用户要求等待结果期间继续有益工作。MAIN567普通进近原图显示红隼横占近整屏；只试默认相机31m→43m，雪鸮42.1m、滚轮范围、手动拖动、Home、碰撞回缩、航路和所有美术不变。此为工程取景调整，不给Claude追加任务，不打断MAIN568原岩/平台制作。

Codex占用Character两源、Framing569观察器及定向封包工具；保留本轮前工作区副本，不重置既有修改。独立合成档普通客户端仅北辰→砾环一段：实际输入绑定核缩放/切视角/暂停/Home与X/C接管；进近/泊位各31m和43m一对，两档共8张，配对时短暂保持模拟姿态。有可见收益才更新桌面，否则撤回此次默认值。个人档不访问，Unity、冻结包、造型/碰撞/照明/玩法保持。

MAIN568目标由用户重新激活；作者工作目录已出现，仍待实际候选/SHA，不重复工具自检或发相同提示词。当前桌面MAIN567，MAIN569尚未构建/实拍/发布。

## MAIN568 · 砾环大岩体与作业平台表面升级（Codex，2026-11-15）

用户要求下一阶段优先正常游玩可见收益，保留轮廓、不重磨已过内容；已先在聊天给完整Claude主备提示词并建立active目标。MAIN567五阶段保持完成，桌面仍MAIN567 r2，本轮仅定范围，不重新封包。

已直接查看MAIN566普通720的总览/北泊位和MAIN567实际进近图：采掘设备已可辨用途，大岩体仍为光滑均色，且在泊位后方占幅很大；两块作业平台尚为平色。选主项005–007、013–019（RockMain/B/C/Boulder，4网格10实例），独立备用008/009（2平台）。只UV0/匹配切线/私有材质，零几何；主≤2048一套PBR/2MI，备优先复用≤1024 BC/ORM/2MI。源法线映射按实际锁定，不强制旧解析器的ByPolygonVertex假设。

契约ART-WORLD-13-belt-mine-rocks-main568.json锁六源件/现装SHA、12实例装配、槽序、正常机位与MAIN566两档6张原图；原设备/CutFace、共享材质、其它地点、轮廓/碰撞/航路/灯光曝光/玩法/个人档/Unity和冻结包不变。作者占用新WORLD13源和候选目录；主备各最多两次，CPU主两组/备一组720对照，无收益即停；工程只验增量，合并最多三机位两档12原图，有收益才安装桌面，不重复全货运维修航线。

工程准备增量：WORLD13候选目录当前尚未出现。Tools/Rock568/mesh_delta.py已支持RockC的ByVertice/IndexToDirect及其余ByPolygonVertex法线，六源件读取、UV-only正例和顶点/法线改动反例通过（Rock568/mesh-reader-check-r1.json）；只校验未授权数组变化并生成后续原生比对数据，不把工具自检当作者/原生/GPU通过。制作边界和提示词不变，不编译或更新桌面。

目标等待外部交付：含派工轮在内连续三轮确认WORLD13作者目录未出现；上轮已完成可独立执行的验收器准备。当前没有可验收FBX/贴图或可核实的作者运行句柄，继续导入/实拍无输入。目标标记blocked，恢复条件为Claude交付主项/备用的冻结候选和SHA，或无收益停止报告；收到后沿现有契约继续，不重做准备或重发相同任务。桌面MAIN567保持。

给Claude：完整可复制提示词在Automation/Evidence/Rock568/claude-prompt.txt，按契约可直接开工。两项交齐后停止，无需返修MAIN562–567、重渲或重包；N374-01仍随实际UI-11。当前作者候选未到，不能把范围核对当作资源/原生/GPU通过。

## MAIN567 · 外缘三地点美术目标完成，桌面已更新（Codex，2026-11-15）

中继MAIN565主项4b93c0c4/平台b1e25d08通过并接入：5网格/3贴图/4私有MI，8视觉状态；七个原查询组件保留，004直接读既有Online。两档12张同机位原图已直接审阅，受损平台、老化主梁与恢复阵列的具体收益/限制见Relay567/visual-observations.json。原生未使用槽被省略导致的工程错绑已改按槽名绑定，逐面核对通过；观察脚本编译重名修复，失败证据保留。

普通MAIN567 r2完成北辰→砾环→寂静中继→北辰自然时间航线，两档共12张实际进近/泊位原图、状态切换和分段回调帧时见route-observations-r2.json及terminal-route-r2。首轮航线相机被验收代码强制为控制器旋转，只见星空/航标，已拒绝作为画面验收并保留；修复只在OuterRouteAudit，恢复现装轨道相机、不轮询OS输入并校验船体投影。材质两档12图保留原二进制身份，资产与正式游戏代码未变，按SHA复用。静态恢复验收中仅状态转换加速，完整航线不加速；不称手动驾驶/所有视角/无上限性能基准，没有重复玩法回归。

已按程序白名单更新桌面，快捷方式字节及原存档参数保持；回退normal-r2/rollback-566-program。个人存档未访问，Unity、轮廓/布局/碰撞/灯光/曝光/玩法和作者冻结包未改，作者标记保持原样。材质原图/SHA见Relay567/originals-for-claude.json；同版航线原图见originals-route-for-claude.json。长期五阶段收口：Docs/ArtContracts/ART-ART-GOAL-main567-closeout.json。

给Claude：本阶段主备均通过，无返修、重渲或重包。只读引用上述回执和原图索引；不追加装饰或扩全港，保留现有候选/源/回退，等待下一项明确范围。N374-01仍随实际UI-11交付，不为此单独出包。

## MAIN566 · 砾环设备与采掘岩壁通过并发布（Codex，2026-11-15）

MAIN563主项4fd1d788与岩壁769627e7通过。六网格/六贴图/三私有MI，设备八百三十二个新增实例三角位于50原实体内，264曲面三角与法线保留；岩壁只改UV/私有材质。原查询碰撞保留、追加八个NoCollision视觉组件；其它地点、灯光曝光、航路/玩法与存档不变。

MAIN566普通客户端进近/北泊位/总览两档前后12张原图已直接审阅；具体收益和限制见Mine566/visual-observations.json。已按程序白名单更新桌面，快捷方式字节与存档参数保持，独立合成档、零OS窗口/输入，测试已退出。原图/SHA见Mine566/originals-for-claude.json；回执ART-WORLD-11-belt-mine-worksite-main566-review.json。作者无返修、重渲或重包，冻结标记不改。

长期目标第1–3阶段完成；Claude继续MAIN565完整中继外观与破损平台备用，后续一趟既有代表航线收口。不重开已验北辰/砾环、经济维修或其它港口。

## MAIN565 · 寂静中继完整外观范围就绪，接在砾环之后（Codex，2026-11-15）

长期目标第4阶段排队，已先在聊天给完整提示词；不打断MAIN563设备组/岩壁，也不要求重做MAIN564。主项silent_relay/000、002–006与Relay435恢复阵列，四种网格七视觉状态实例；破损/恢复阵列只UV材质，支架/主梁限原闭合实体内，≤2048一套PBR/4MI/+3000三角。独立备用001破损平台零几何、优先复用，最多1024 BC/ORM/1MI。

契约ART-WORLD-12-silent-relay-surfaces-main565.json锁源/现装SHA、装配、历史恢复前后原图与Online来源。先读过MAIN435真实720图；恢复仍仅004切换，原查询碰撞保留，005/006与其它废站结构继续受损，800m外侧立难辨不改朝向/任意加亮。北辰/砾环已过内容、其它天线/散落物/航标、灯光/曝光、原碰撞、航路/玩法/存档/Unity/冻结包保持。

Claude完成MAIN563两项后可直接开始WORLD12新目录；每项两次有依据尝试，主最多2组备用1组720 CPU前后图，无正常视距收益即停。工程当前桌面已验MAIN564；此为依赖准备和下一阶段派工，非候选交付、原生或GPU通过，不占作者当前源。

## MAIN564 · 北辰进近与泊位通过并发布（Codex，2026-11-15）

MAIN561主项ee14d23c/平台47421269通过独立原始FBX与隔离导入/重开：8网格、5贴图、3私有MI，十实例净增496三角；四改件位于27原实体内，塔/现装观察窗/两平台几何不变。工程仅给塔/服务楼启用全精度UV，原失败与修正依据保留，作者无返修或重包。

普通MAIN564 e7a185b8在720/1080三机位前后共12张原图已直接审阅：泊位墙板、护墙基座、连廊与货物门框层次明显；全景平台分块可辨；远进近改善较克制。不宣称旧大模块、球罐、全部角度或运动闪烁已精修。原查询碰撞保留并隐藏，仅追加NoCollision视觉；工业港、站内、玻璃开口、灯光曝光、原装配及玩法不变。独立合成档、10FPS、零OS窗口/输入。

已按程序白名单更新桌面与本机可玩版MAIN564；快捷方式字节及原存档参数一致，个人档未访问，Unity/冻结包未改，测试均已退出。回执ART-WORLD-10-outer-hub-exterior-main564-review.json；原图与SHA见Automation/Evidence/Outer564/originals-for-claude.json；回退normal/installed.json。长期目标第1/2阶段完成，其余active。Claude继续既有MAIN563砾环7实例5设备与004岩壁备用，不重复北辰或已过玩法。

## MAIN563 · 砾环采掘作业区完整样段派工（Codex，2026-11-15）

MAIN561北辰主项ee14d23c与平台47421269均已交齐并通过原始FBX增量检查；隔离原生/普通画面仍在工程进行，不重复出包。已先在聊天给Claude完整提示词，转长期目标第3阶段制作。

主项belt_mine/000–003、010–012：7实例5网格，装载/输送/破碎/井架/矿料箱，原实体内有限细化，≤2048一套PBR/4私有MI/+6000三角。独立备用004岩壁只UV/材质、零几何，优先复用，最多1024一套PBR/1MI。契约ART-WORLD-11-belt-mine-worksite-main563.json锁源/原生SHA/装配/槽/原取景。主两组备用一组720p CPU对照、各两次有依据尝试，无收益停止。

轮廓、布局、其它岩体、船体、泊位/航路/装卸、原碰撞、玻璃灯面、共享材质、灯光曝光、玩法/存档/Unity与冻结包保持。Claude占用WORLD11新目录；Codex继续Tools/Outer561定向接入/实拍，桌面已验MAIN562保持。此为下一阶段派工，不宣称北辰外观或长期目标已经完成。

## MAIN562 · 北辰站内墙地与导向通过并发布（Codex，2026-11-15）

MAIN559主项f6f1f9ff与导向7f361847通过：15实例/14私有网格、7贴图、6私有MI，新增576三角均在47原实体内；24实例布局、34碰撞盒、门窗/服务点、原灯光曝光和工业港不变。原始FBX与隔离重开证据复用，只补一项地坪私有Tint校准及受影响画面。

首轮MAIN560普通12图保留且明确未获画面通过：地坪过暗，回望裁掉两块牌。工程仅将复用地坪MI的Tint=1改4（线性中值约0.25–0.29），无贴图/几何变化；入口移到通廊内、回望后退以完整观察导向，同对照机位保持一致。MAIN562两档三机位12张原图已直接审阅，具体收益与限制见visual-observations.json；不把远端原有暗通道、全角度/帧率/运动闪烁称为完成。

普通MAIN562已按程序白名单更新桌面与本机可玩版，原快捷方式字节和存档参数保持；个人档未访问、Unity和冻结包未改。回退见Station562/normal/installed.json。正式接入回执ART-WORLD-09-outer-hub-interior-main562-review.json；两档原图/SHA：Automation/Evidence/Station562/originals-for-claude.json。作者无需返修、重渲或重包；继续既有MAIN561北辰进近/泊位完整样段，备用两平台表面。长期目标仅第一阶段完成，其余阶段仍active，不重复已过船体或玩法。

## MAIN561 · 北辰进近与泊位完整样段派工（Codex，2026-11-15）

MAIN559站内与导向两包交齐，CPU/隔离原生通过，MAIN560普通封包实拍进行中；不重做站内。已先在聊天给Claude完整提示词：主项002/003/004/005/006/009–011共8实例6网格，补给臂—服务楼—主结构—货物储存区；≤2048一套PBR/4MI/净增6000三角，仅原实体内细化，006观察窗外壳只UV/材质。备用007/008两块平台UV/材质、零几何，优先复用，≤1024 BC/ORM/2MI。每项两次有依据尝试，最多主项两组/备用一组720p CPU对照，不渲长片。

契约ART-WORLD-10-outer-hub-exterior-main561.json逐件锁现装SHA、正确观察窗源、装配、槽、轴向与旧取景；旧WORLD04材质只作复用起点，sRGB Tint/常量金属度需按契约处理。北辰私有替换在工业港克隆与站内换壳之后，保留原查询碰撞。站内、玻璃灯面、其它模块、航标、太阳灯光、轮廓、航路、玩法/个人档/Unity与冻结包不变。Claude占用WORLD10新源/候选；Codex继续MAIN560验收并保留桌面558直到通过，不把新派工当作当前发布完成。

## MAIN560 · 北辰站内主项与导向普通客户端验收（Codex，2026-11-15）

MAIN559主项f6f1f9ff（40文件）与导向7f361847（23文件）交齐。独立原始FBX检查：主项11件新增576三角，47个原实体内包含；地面复用MAIN430两件UV变体，三块导向只改UV/切线。14网格、7贴图、6私有MI隔离NullRHI导入与重开通过，实际三角、槽/材质、逐角点坐标/UV/法线一致。共享资产、原34碰撞盒、门、玻璃、服务、灯光及工业港均保持。

正式源码只增加固定机位观察入口；北辰装配15行改私有路径、保留原表。普通MAIN560候选以独立北辰合成档拍入口/大厅/回望三机位720/1080前后12图；10FPS、零OS窗口/输入。图上有明确收益才更新桌面MAIN558。作者包与个人档/Unity不动，不重做已过玩法。当前已接线、待编译和普通实拍，尚未发布；工程占用Tools/Station559与Station560证据。Claude本阶段主项和备用已齐，无需重复制作，后续按长期目标锁范围后派工。

## MAIN559 · 外缘三地点长期美术目标与北辰首批（Codex，2026-11-15）

用户已设目标并开始推进：MAIN558为基线，依次北辰站内、北辰进近/泊位、砾环作业区、寂静中继恢复表现、完整航线收口。保留船体/地点总轮廓、布局、航路、泊位与既有玩法；材质+原实体内局部结构。主目标已active，尚未完成；桌面保持已验MAIN558。

给Claude的完整提示词已先发聊天；主项北辰interior/000–007、009、010、018、019共12实例11件，≤2048一套PBR/4私有MI/净增6000三角；备用021–023三块短导向，≤512×256新图集/零几何。契约ART-WORLD-09-outer-hub-interior-main559.json锁源/现装/保护体/服务点/灯光/三机位，提示词同名-prompt.txt。新目录WORLD09制作；WORLD05旧材质99f29bbf与服务48f4f14a先复用，但不误称已安装，不改冻结源。

工程核对：Station434原生重开回执23资产逐SHA与当前一致，装配逐字段一致；11件主项及1件共用标牌FBX与冻结P0清单、原生三角/槽位对应，复用旧完整原生证据，不再启动Unreal重读。当前视觉仍是P0灰材质。历史434原图只用于定位，不作新候选GPU通过。回执Station559/baseline.json；工程只写契约/工具/记录，正式游戏资产与源码、个人档/Unity/冻结包未改，未拍新图。

集成边界：只改北辰私有资源路径，不影响工业港共享件；24实例/34原碰撞盒/玻璃/门扇/服务点保持。中继后续直接读Online，不增字段。每阶段最多3机位×两档×前后12图，只测新增风险、有收益才装并更新桌面。Claude占用新WORLD09源/候选；Codex占用Tools/Station559、契约和验收。首批等作者候选，已验内容不重打磨；其它地点按阶段补齐明确源清单后制作。

MAIN559 工程准备增量：已用冻结的24实例实际三角面和34碰撞盒预检三个契约机位，相机距接触体大于12cm；两处服务点的候选观察位置距目标162.48/147.09cm、朝向正确。160×90双面射线只确认取景覆盖：hall看到交易牌，return看到泊位/补给；不代替实拍可读性、遮挡、亮度或完整交互验证。证据Station559/capture-preflight.json。Tools/Station559/observer.inl已备好同客户端6图/档的前后切换与还原，锁定同相机/曝光配置/灯光/存档/组件姿态；尚未接生产或编译，随候选原生通过后一次接线封包。当前只有作者source-main-p0，无冻结候选，不对半成品验收，不重复基线/交易/航行测试。桌面MAIN558、个人档、Unity、冻结包不变，本轮无GPU/新实拍。

MAIN559 后续阶段复用盘点：旧WORLD04 candidate-material-p1已独立只读核对30文件、28源件、6贴图，4岩体为几何相同/UV缩放1/8，未运行会改包内check.json的旧检查器。当前三地点105实例的现装路径/SHA/复用LOD/逐槽建议已整理到Station559/outer-reuse-review.json。北辰006实际是Station434观察窗壳，不能取World428旧实心壳；北辰更换须在工业港克隆及站内换壳之后按地点私有接入，防误染工业港或被覆盖；中继004还须处理现有Relay435恢复阵列，继续保留原查询碰撞和Online逻辑。旧材质Tint需按sRGB解码、Metallic是常量而非乘空B通道，玻璃/灯面保留现装。两张旧CPU图已审：用途色区有价值，大体块和重复纹理仍粗糙，只作后续完整样段的复用起点，不算长期目标或GPU通过；没有新增资源、原生导入或生产接线。Claude仍只做已派MAIN559北辰站内与导向，不增加并行新包；桌面558保持。

MAIN559 主项收件：candidate-main-p0 已冻结，SHA256SUMS f6f1f9ffabdb2f91a3f3769941a4d4a9dc8e4067d62959a665258c17d2d7a04e，40文件/39条哈希一致。独立原始FBX复核11件、47个原闭合实体，新增576三角都在各自原实体内；槽位/变换/外包络保持，6贴图核对通过。下一步隔离原生导入与重开，尚未GPU/安装，桌面558保持。MAIN430的1024地面属于原契约已有成果复用，允许原路径和SHA引用、增量显存单列，不要求合图/重包。已在聊天通知Claude：继续独立备用021–023泊位/交易/补给导向牌，主项保持冻结，仅实拍证实问题后最小返修。

## MAIN558 · 启明港内墙与地坪通过并发布（Codex，2026-11-15）

MAIN556主项candidate-wall-p0（ce9d4503，46文件）与独立备用candidate-floor-p0（fe2b89fc，28文件）均通过并已安装。18件内墙净增128三角且位于原盒体内，2件地坪仅UV0变化；20网格、5贴图、2私有MI已隔离导入及重开。只给启明既有visual换私有路径，共享原资产、碰撞、门洞、装卸空间、灯光与曝光不变。

普通MAIN558客户端782cca02在720/1080各三个同机位前后对照，共12张原图已直接审阅：仓库下部抗撞带、墙板与门框层次清楚；地面密集重复细纹改为克制的3m板块，原黄线、船影保持。未见本批新增露缝、遮挡或贴图渗色。此为静态视距验收，不称无上限帧率或运动闪烁基准；同身份已过玩法/船体证据复用，无无关复测。独立合成档、10FPS限帧，零OS窗口/输入。

桌面与本机可玩版已从MAIN555更新MAIN558；快捷方式字节、原存档参数保持，程序白名单回退为Hangar558/normal/rollback-555-program。个人档未访问、Unity与冻结包未改。编辑器和分发ZIP不属本轮发布。原生检查Vector.size及首轮观察器弱指针编译错误均已修正，失败证据保留，未作作者返修。

收口回执：Docs/ArtContracts/ART-WORLD-08-haven-hangar-main558-review.json；12张普通原图及SHA：Automation/Evidence/Hangar558/originals-for-claude.json；桌面回执：同目录desktop-installation.json。MAIN556主备项完成、原等待阻塞已解除；作者无需返修、重渲或重包，冻结包标记不改。没有追加凑量任务，下一制作阶段等待新的明确范围。工具和视觉接入已收口。

## MAIN557 · 等待制作期间修正桌面版本识别（Codex，2026-11-15）

用户恢复MAIN556目标并要求等待期间做独立工作。本轮只修已复现的工具缺陷：Windows COM在受限环境把桌面快捷方式目标重定位到不存在的CodexSandboxOffline用户目录，旧versions.py因目标非空跳过已安装快捷方式SHA核对，导致实际MAIN555显示“未匹配”。普通用户只读COM确认实际目标仍为原程序，快捷方式字节与MAIN555安装回执相同。

现仅在COM目标为空或不存在时，沿已有逻辑用完整快捷方式SHA匹配安装回执恢复目标；现存的其它目标、用户修改过的快捷方式或已删除程序均不会被回执覆盖。五项定向测试通过，新反例在旧代码复现；实际versions.py --check通过，桌面/本机均识别MAIN555。回执Version557/review.json；未启动游戏、未占GPU，快捷方式、程序、个人档、Unity、冻结包保持。本轮没有画面改动或新截图，不封包。

Claude继续MAIN556原契约18件内墙与独立2件地坪；未见冻结候选或handoff，不追加任务、不重跑已过基线。接入/两档实拍/桌面更新仍待作者实际交付，MAIN556范围不变。Tools/Workflow/versions.py与test_versions.py本轮修改已收口。

## MAIN556 · 启明港机库仓库侧与地坪样段（Codex，2026-11-15）

用户已设定下一阶段目标；聊天已先给Claude完整提示词。MAIN555首个长期美术里程碑保持完成，桌面仍555，不重开已验船体/工业港/麦穗/仪表/量子。

Claude主项：启明港 world/haven/FreightHangar 仓库侧18件静态墙板/立柱/防护面板/门框，整段材质与少量原实体内部细化，净增≤2500三角、一套2048 PBR、≤4私有MI。独立备用：wpart_00426/00643两块地坪UV/材质，零几何、一套1024 BC/ORM、≤2私有MI。机库和飞船轮廓、门洞、活动门、标牌、黄线、灯光、碰撞与装卸不改，仅启明私有实例。

契约 ART-WORLD-08-haven-hangar-main556.json 已锁20件源FBX/原生资产/材质/装配及4张历史环境参考SHA；完整提示词为同名-prompt.txt。参考Detail512/513非本轮实拍，当前客户端前后对照待候选交付。每项两次有依据尝试；整船/入口/地坪三个视点两档最多12张前后图，不渲长片或重跑无关玩法。无正常视距收益即停不安装；通过后定向接入并更新桌面。

工程准备增量：Tools/Hangar556 已在现有隔离宿主用 NullRHI 只读20件现装资产，240三角、两层UV、5种原槽与来源一致，无简单碰撞体；已保存原生几何/材质/构建设置供候选差异检查。首轮槽名属性访问错误修正为 get_editor_property，失败证据保留；r2通过。相同证据复用、原资产变更拒绝、证据变更拒绝三项工具检查通过。25份临时依赖副本已清理，零窗口/端点/GPU，正式资源、个人档、Unity与冻结包未改。证据 Hangar556/native-baseline-r2 与 baseline-check.json。source-wall-p0 已出现但无冻结候选，不把源目录视为交付；未新拍图或封包，桌面555保持。作者范围不变。

MAIN556当前状态：等待作者冻结交付（阻塞）。连续三轮均缺候选/SHA/交接，前两轮已完成派工与20件原生基线，可独立工程准备已完；本轮仅source-wall/source-floor源文件，无candidate或handoff。不重跑基线、不占GPU、不新增凑量工作。恢复条件为作者交付带SHA候选，或明确需要工程处理的制作缺口；接入、两档普通对照与桌面更新仍未完成。见 Hangar556/blocked-audit.json。

## MAIN555 · 普通封包引擎配置补接（Codex，2026-11-15）

MAIN555 已发布并完成首个长期美术里程碑：同一普通客户端720p/1080p自然航程各约77.02秒到麦穗，12图已直接审阅；运行时开关1、动态数字无旧字叠影，背景12帧同帧覆盖通过。局部文字边缘更锐但正常视距可读；分段回调帧时无持续航行退化，不称GPU/FPS基准。桌面550→555，快捷方式和原存档参数不变，个人档未访问。

六阶段按既定代表范围收口；船舱、两船、现有机构、工业港与麦穗未受影响证据复用，不重跑或扩大美术。回执ART-ART-GOAL-main555-closeout.json，原图Route555/originals-for-claude.json。Claude无返修、重渲或重包，也不追加凑量任务；下一阶段等用户决定。失败552/553/554证据保留，未拿失败版发布。

MAIN554普通1080的运行时断言正确拒绝temporalSupport=0。根因是release.py仅更新DefaultGame.ini，继续沿用宿主旧DefaultEngine；源码配置没有进封包。现只把明确的TemporalResponsiveness能力行暂存到宿主RendererSettings，构建后恢复，不复制其它配置；原生材质/C++与背景证据复用。先1080确认数字改善，再720及发布，桌面550保持到通过。

不重跑554的720，不改或重做Claude资产、字体/布局/10Hz、全局TSR、个人档、Unity、冻结包；无OS输入窗口。失败原图、支持值0和封包遗漏分别保存在Route554，不能算通过。

## MAIN554 · 仪表历史拒绝功能编译开关补齐（Codex，2026-11-15）

MAIN553普通1080实拍仍有残影，而读取的1024×512原仪表纹理字形清楚。UE5.8 VelocityRendering.cpp:72默认r.Velocity.TemporalResponsiveness.Supported=0，RenderUtils.cpp:1804与Shader.cpp:2885表明该开关控制编译路径和shader缓存键；之前只改私有材质没有启用能力。保留失败图，不重复553的720。

本轮仅启用该编译能力，运行时观察器断言实际值1；已验私有材质、Masked深度、全局TSR、字体/10Hz、同帧背景不变。普通两档沿原自然航线核数字与画面/帧时，通过后才更新桌面550。Claude无资源返修、不重包；个人档、Unity、冻结包不动，无OS输入窗口。

## MAIN553 · 仪表数字历史残留定向修复（Codex，2026-11-15）

MAIN552两档六机位实际航程完成：背景同帧投影误差低于0.01cm、硬直边消失，保留该修复；仪表仅HasPixelAnimation标记仍有数字残影，整版不发布。按本机UE5.8 MaterialExpressionTemporalResponsivenessOutput契约，私有仪表材质增加输出1，只拒绝该表面的旧历史；Masked、深度、字体/布局、10Hz与全局TSR保持。只在显式诊断下读一次原1024×512仪表纹理，分开看Slate源与最终画面，不用关闭全局AA掩盖。

新候选仍沿同自然航线六图/档，核字形、屏框/运动边缘与帧时；552背景证据复用，旧残影图保留。桌面550保持到视觉通过。无作者资产缺陷，Claude不需重包或补图；个人档/Unity/冻结包保持，无OS窗口输入。

## MAIN552 · 航行背景同帧投影与仪表动态像素（Codex，2026-11-15）

MAIN551两档自然时间启明→麦穗航程跑通，未发布诊断版。原生PostActorTick证明量子外视背景平面相机朝向滞后一帧，720p左边界露入14–22px；局部弧边属于天体，保留。距离数字出现旧像素残影，静态字正常。工程只把天体Read/Apply移到相机管理器之后TG_PostUpdateWork，演练同样使用当前相机；天体半径、航路、时钟、FX与光照不变。仪表沿用引擎材质图私有副本，单独启用HasPixelAnimation、保留Masked/单面与深度，不改全局TSR、字体、值和10Hz刷新。

私有材质已隔离生成重开；初始检查把应改变的继承标记也要求不变而失败，及一次Python枚举空字段失败均保留，后按UE实际属性逐字段核对通过。普通客户端每档六个既有航段/机位核覆盖和字形，通过才替换桌面550。Claude MAIN547无返修、无新制作项；不得为渲染时序重做资产。个人档/Unity/冻结包不动，无OS窗口输入。

## MAIN551 · 同航程原生投影与画面稳定性观察（Codex，2026-11-15）

MAIN550已发布，Claude型号涂装无返修。继续长期目标第4/6阶段：只加显式观察器，复用启明→麦穗既有C03自然时间航线、离港/量子/进近两视角；在截图帧PostActorTick读实际相机、天体四角投影与材质参数，记录分段帧时。用于确认背景细条是否为合法天体边缘、动态读数残影；不先改特效或模型。六图/档，生产视觉/航路/数据保持MAIN550，不重复旧专项。通过诊断再决定最小修复，纯观察器不单独替换桌面。个人档/Unity/冻结包不动，无OS窗口输入。Claude等待具体实拍缺陷，不重复涂装、纹理或清单。

## MAIN550 · 红隼型号涂装源审阅与隔离纹理导入（Codex，2026-11-15）

Claude MAIN547 candidate-identity-p0 ea262466已交：26文件/25哈希、契约及18来源匹配；独立图像核18288纹素改变、遮罩外0变化，满覆盖颜色75/83/87及150/130/96与声明一致，线性混合后正确sRGB。两张CPU前后图已直接审阅，斜侧型号清楚，后斜压缩仅能认出标记，不以CPU称GPU通过。无作者返修，不再追加重复涂装。

只在隔离Release382Assets复制并重导入现装私有BC，保留原sRGB/压缩/mip/寻址设置，重开后留候选并撤回临时副本；不动FBX/UV/ORM/MI/其它槽或灯光。正式源纹理及桌面保持至两档普通整船同机位前后对照通过。工程Tools/Identity550与Evidence/Identity550占用；个人档/Unity/冻结包不动，无OS输入窗口。MAIN549温室普通1080正在收口，不改其冻结计划。作者主项和备用均已交，新的制作范围等待实拍证实缺口，不为保持忙碌重做已验内容。

MAIN550 发布完成：私有BC原生重导入/重开保持设置；普通客户端518a08c7两档八张整船前后图已直接审阅，斜侧型号清楚、暖赭带自然，后斜仅有限可读，无新贴图缝/遮挡。桌面549→550，原快捷方式与存档参数不变，个人档未访问。第一次720监测遇系统03:18睡眠中断，原生完成图/回执已保留interrupted-sleep-720；同候选第二次720及1080正常退出/监测通过，不重建资产。Claude MAIN547无返修、重渲或重包；回执identity-main550-review及Identity550/originals-for-claude.json。后续只做航线遗留观察与完整航程收口。

## MAIN549 · 温室三站位观察器朝向纠正（Codex，2026-11-15）

MAIN548普通720逻辑已通过，但第一原图无文字，未发布、不重复1080。实测三张Yaw逐项等于2×预期Yaw−上次控制Yaw：观察器同时改PC控制转向和子相机世界转向，下一帧父角色又旋转一次。工程观察器问题，不是作者字形/挂点缺陷；失败图和可见性通过证据保留548。

只修固定观察器：不改控制转向，每帧施加契约相机，截图前断言牌中心投影在屏心1px内。生产接线与四件原生身份沿548/546复用；三原站位两档补拍，不新增机位、不要求作者重包。通过后桌面545→549，个人档/Unity/冻结包保持，无OS输入窗口。Claude MAIN547继续型号涂装和私有材质归属表，范围不变。

MAIN549 发布完成：普通客户端9282f174两档六原图已直接审阅；气闸出口/中途/仓库门前依契约机位，720p三态可辨，1080p一致，无新遮挡。三态由真实经济函数推进独立内存快照用于只读显示，离开/重返地点、未知隐藏和重复刷新通过；不是人工步行或整趟温室恢复事务验收。四字形2088面、0新贴图/材质/碰撞，MAIN546原生证据复用，无作者返修。

桌面已由545更新549，快捷方式和旧存档参数字节保持；个人档未访问，Unity/冻结包保持，客户端已退出。Greenhouse546早期可见性失败及548观察器朝向错误原图留存；549记录原图/SHA与回退。长期目标仍活动，K01新涂装MAIN547已交由MAIN550接入审阅，量子背景观察/最终航程性能尚未收口。

## MAIN548 · 温室动态标牌与地点隐藏衔接修复（Codex，2026-11-15）

MAIN546四字形原生/重开通过；首轮普通720在截图前因状态可见断言退出，未安装，不重复1080。根因：异地HiddenInGame本来应隐藏，观察器过早检查了可见；同时新动态phase没有同步StellarComponents.Visible，换地点会用初始化隐藏值覆盖。修复只在phase变化同步既有缓存，实际显示继续受地点/量子隐藏管；不修改真实温室经济/存档。

新普通候选复用四件原生资产，观察器实际到麦穗后验证未知隐藏、三态各一、重复更新及离开/返回地点缓存；三既定站位各一张每档，实际经济函数生成独立内存状态，不称完整交易或人工步行。失败客户端/日志保留Greenhouse546，新证据Greenhouse548；桌面545保持至实拍通过。Claude继续MAIN547型号涂装，不需改字形/重包。个人档/Unity/冻结包保持，无OS输入窗口。

## MAIN547 · 红隼右舷型号涂装小样（Codex，2026-11-15）

已先在聊天给完整提示词。MAIN543四字形源/隔离导入重开已过，无作者返修，普通状态接线由工程处理。Claude主项仅K01现装part_02484第5私有槽598面的型号识别：原灰绿底漆/深色结构保持，一处K-01和一条克制暖赭工业带，复用原1024 BC/ORM与UV。以Exterior421普通原图定位，非当前新版本实拍；不重做已验材质、FBX/轮廓/几何/UV、灯光或共享实例。源candidate-starboard-hull-p0，另source-identity-p1/candidate-identity-p0，契约ART-K01-01-identity-main547锁18来源。

最多两次/两线程/两张720CPU前后图；遮罩外像素保持原字节，正确sRGB，不能复现MAIN544线性色值错误。UV容纳不下或无正常视距收益即报具体范围并停，不扩展。独立备用仅现装五件逐槽共享/私有贴图SHA归属表，零渲染资源。沿用飞船美学技能已有案例原则，无商业资产提取。桌面MAIN545保持，个人档/Unity/冻结包不动。

## MAIN546 · 温室加粗字形源验收与原生接入（Codex，2026-11-15）

Claude MAIN543 candidate-visible-sign-weight-p0 62ea0395已交：33文件/32哈希与契约来源匹配，四件2088面；CPU总表直接审阅，加粗后标题/三态清楚。1.45px最差笔画仍属约1.5px，配/复小字怀留普通720斜视确认；不要求700或重做挂点/展开遮挡。FreeType/填充证据按已交只读复用，未冒称引擎通过。

本轮四件隔离导入到/Game/Wayfarer/Greenhouse546，复用MI_label_wpart_02322、无新材质/贴图/碰撞/投影。核导入轴向、法线/绕序、局部尺寸与槽位，重开后再接现有economy.frontier.phase只读显示；首次加载/状态变化更新，缺失或未知隐藏，真实经济规则/存档不变。普通两档只核现有三个正常站位的可读性与船站遮挡，状态切换用真实经济函数驱动，不造替代规则。

桌面MAIN545已发布：麦穗五表面局部改善，颜色编码由工程纠正，不需作者重包。个人档/Unity/冻结包保持，无OS输入窗口。占用Tools/Greenhouse546、Greenhouse546证据及后续World/SurfaceArt定向接线。原量子背景观察仍未判缺陷，不凭截图名称改生产渲染。

## MAIN545 · 麦穗贴图线性颜色编码纠正（Codex，2026-11-15）

MAIN544普通1080同机位对照完成并正常到站，但墙面明显变暗，不接受、不安装，也不重复720。根因已对生成器和原生安装源核实：现装wmat颜色直接作为LinearColor，作者w07c_build.py:67把该值当sRGB字节，w07c_render.py:20又错误解码旧基线。选区显示亮度0.1083→0.0307只佐证目视，不设事后通用阈值。

工程只在包外把这一张BC从线性数值编码为正确sRGB，原生仍sRGB/BC1；中位98/105/97→167/172/166，解码后最大线性量化误差0.002683。隔离导入/重开已过，另8个资产逐字节不变；不改冻结包、UV/几何、ORM、共享材质、灯光/曝光。MAIN540几何与544观察器复用，只重拍修正后的前后对照，效果成立再补720/发布，桌面542保持。

Claude继续MAIN543字重与状态表，不为工程编码勘误重渲重包。原始失败图和新编码/回退分别见Meadow544/Meadow545；个人档/Unity/冻结包不动，无OS窗口/输入。

MAIN545 发布完成：普通720/1080同机位前后四张原图已直接审阅；左侧连续板格正常视距可辨，纠正编码后保持旧墙明度，无新增遮挡/轮廓变化。两档正常航行到站，候选恢复，进程已退出。桌面由542更新545；快捷方式及旧存档参数字节不变，个人档未访问，Unity/冻结包保持。exe5d867cd2与未发布544相同，但BC/资源清单不同，按545完整static/编码SHA识别，不靠exe单独认版。源件五件合计76面，两私有MI共用两张1024贴图；旧几何/原生证据复用。原图及回退Meadow545，544失败图保留。

颜色勘误由工程完成，不需Claude返修重渲重包。回执ART-WORLD-07-main545-final-review.json。Claude继续MAIN543同字体字重与状态表；本批只改善现有墙面分层，农业用途的实际可见状态牌仍待交付和接入，不称完整第五阶段完成。

## MAIN544 · 麦穗五件表面普通同机位对照（Codex，2026-11-15）

复用MAIN540五件原生导入/重开，不再导入或重做CPU几何。只对wpart_01464/01475/01480/01481/01483五个既有visual换私有资产，原地图/变换/灯光/碰撞及共享件保持。普通独立C03档正常航行至距泊位约95m，固定当时实际默认外视，同一状态/机位/曝光只拍前后各一张每档，恢复候选后正常到站。实际收益通过才发布，当前桌面542。未把历史K01/CPU机位冒充当前画面。

精确World.cpp绑定与五个已验资产按SHA归视觉改动，不扩大其它World变更的豁免。占用Tools/Meadow544、专用Audit和封包入口。Claude继续MAIN543同字体字重修正及只读状态备用；个人档不访问，Unity与冻结包保持，无OS窗口/输入。

## MAIN543 · 温室状态牌源审阅与同字体字重修正（Codex，2026-11-15）

MAIN541 c10a1a46已交，26文件/25哈希匹配、17来源一致；CPU总表已直接审阅，展开姿态遮挡结果按作者证据复用。直接解析现装字体fvar确认wght100–900、默认100；当前细字关键笔画作者测0.56–1.2px，正常视距偏细，原生尚未开始。E543-01只返修四字形字重，不要求重跑挂点、旧几何或整站。回执Review543/source-review.json，不称原生/GPU通过。

已先在聊天给完整提示词：同字体wght600，必要时仅再试700，禁止Thin轮廓外扩；原36cm字高/46cm行距/280×100边界/挂点/材质/状态保持，≤6000面、零新贴图/材质/碰撞、一张720总表、两试两线程。新source-visible-sign-weight-p1与candidate-visible-sign-weight-p0，达不到约1.5px且不粘连则具体报告并停。独立备用只读状态字段及首次加载/离开/返回显示终态，无新图/规则替身。契约ART-WORLD-07-sign-weight-main543.json。工程继续MAIN540五件当前场景收益对照，桌面542；个人档/Unity/冻结包保持。

## MAIN542 · 量子光带边缘权重原生与普通客户端验收（Codex，2026-11-15）

MAIN538软边候选8ec3ef77经MAIN541源范围验收，无作者返修。只改M_FX_Sheath现有VC.b*Fresnel权重，乘smoothstep(0,.35,1-sqrt(saturate(Fresnel)))；零新网格/贴图/参数，保持99km深度、八HUD遮罩、流动、强度、其它五材质。先隔离原生编译重开，再用当前42.1m外视与驾驶座做普通720/1080量子阶段各一张，正常时间走同一航线到站，不重复离港/进近图或相机输入/经营检查。有改善才更新桌面，旧539程序与材质回退保留。

Claude继续MAIN541温室可见状态牌，主要/备用边界已在聊天与契约给出。MAIN540麦穗五件原生已过、普通场景对照待工程；不把原生通过称安装完成。占用Tools/Quantum542、Route527显式观察器缩减截图入口、Session370及普通封包材质清单。个人档不访问、Unity与冻结包保持，无OS窗口/输入。

MAIN542 发布完成：普通客户端e38226dd…两档量子驾驶座/外视共4原图已直接审阅。宽光带外沿硬亮线减弱、主体与流线保持，船壳/仪表/HUD没有新增遮挡；两个客户端以正常时间到达麦穗。仅一处Sheath边缘权重，原生编译/重开及同版普通检查通过；旧537驾驶座和539外视作定性参照，精确时刻/姿态不同，不作逐像素收益量化。桌面已由539更新542，快捷方式与旧存档参数字节不变，个人档未访问。背景竖细条与动态数字残影仍单列，不称量子全部收口。原图/回退Quantum542，拍摄进程均已退出。Claude继续MAIN541温室牌，麦穗五件下一步做当前场景对照。

## MAIN541 · 光带软边源验收与温室可见状态牌（Codex，2026-11-15）

Claude MAIN538 candidate-soft-edge-p1 8ec3ef77已交：22文件/21哈希、16契约来源匹配。独立核完整Custom代码只替换VC.b*Fresnel一处，保留99km深度与八遮罩；0..1曲线1001点有限、单调、c≥.35不衰减。CPU总表已直接看，软化方向接受，但配准残线/无泛光TSR/旧31m机位限制明确，原生/GPU待工程；无作者返修重渲重包。回执Review541/source-review.json。MAIN540五件麦穗表面隔离导入/重开通过，几何/法线/槽与现装一致，零碰撞生成、私有绑定，未正式安装。

已先在聊天给完整MAIN541提示词。主项先补三个既定站位的C03梯/坡边展开遮挡，过后只制作wpart_01855现有矩形内四个共享原点字形：三号温室、等待泵件、配件安装中、生产已恢复，未知隐藏；原字体/原MI，无新板/图标/贴图/发光/碰撞。≤6000三角，一张720CPU三态总表、两次尝试/两线程，另source-visible-sign-p1与candidate-visible-sign-p0。备用独立笔画像素表，低于1.5px只报具体字/机位与最小字重建议，不扩大牌面。姿态挡住则停止制作，不擅自移牌。契约ART-WORLD-07-visible-greenhouse-sign-main541.json锁全部来源。

桌面MAIN539保持；工程继续麦穗当前C03实拍和光带软边原生/普通验收，不重跑已验相机/舱内/经营。长期六阶段目标active；个人档未访问，Unity/冻结包保持，所有MAIN539客户端已退出。

## MAIN540 · 麦穗现装货运核心与墙皮原生接入（Codex，2026-11-15）

MAIN539 已完成两档普通航线/相机验收并更新桌面。继续长期第五阶段：复用 MAIN531 FreightCore 与 MAIN533 四块静态墙皮的源范围审阅，不重跑作者 CPU 渲染。只提取五个既有 FBX 节点，在隔离 Release382Assets 下导入、绑定两私有实例和共用两贴图、重开核对原生几何/槽/UV与法线；不全批导入百件，不覆盖共享源件。原生通过后再准备当前 C03 普通机位对照，收益通过才正式安装。保持灯光/曝光/几何/碰撞/航路/存档。

Claude MAIN538 光带软边与内墙可见挂点继续，未见冻结交付，不重复派工。工程占用 Tools/Meadow540 与 Meadow540 证据目录，隔离目录 /Game/Wayfarer/Meadow540。个人档不访问、Unity与冻结包保持，无OS窗口/输入；桌面539不变。

MAIN540 原生完成：五件合计76三角（核心68、墙皮各2），两个私有MI共用两张1024贴图；隔离导入/重开验证原生逐角点位置与法线、槽位及顺序和现装一致，两UV通道、UV0改动生效、未重算法线/切线、零简单碰撞。依赖扫描首次在启动前把目录元数据当资产已修正，未改源；原生两阶段均成功。明确依赖临时副本已按SHA撤回，正式资产/个人档未动。证据Meadow540/native；当前C03普通场景前后对照尚待执行，未称GPU通过或安装。

## MAIN539 · 雪鸮默认外视整船取景（Codex，2026-11-15）

上轮MAIN537已发布，MAIN538已派光带软边和内墙可见挂点，是有效增量。本轮只修V527-02：C03切入船型时默认轨道距离3100→4210cm，沿MAIN528现装包络建议；同根重复绑定、内外视切换不重置玩家缩放，K01保持3100。中心/FOV/拖拽/滚轮上下限/碰撞避让/航路/存档不变。

验收仅新增风险：普通合成档同一航线内用实际滚轮绑定验默认值、同根重绑、V切视图、暂停/恢复、拖拽/Home、限值和切回K01/C03；离港/量子/进近只拍外视各一张每档，到站检查相机无阻挡体侵入。只改该函数与只读getter的精确SHA归navigation，不放宽其它Character变更。稳定源只封一次，同版充分通过后更新桌面；当前桌面537保持。

Claude继续MAIN538，不重复派工。个人档、Unity与冻结包保持，无OS窗口/键鼠输入，GPU负载只记录。占用Tools/Framing539、Character两文件、专用Audit/审计登记及capture/plan定向入口。

MAIN539 发布完成：普通客户端 ed96950e… 两档沿启明→麦穗正常时间到站；离港/量子/进近六张外视原图已逐张审阅，C03船壳和喷口完整入镜。12项原生输入/到站检查两档均通过：同根重绑、切视角、暂停恢复和拖拽/复位保留缩放，2200/16000限值及K01 3100默认值不变。桌面已由537更新539，快捷方式与旧存档参数字节不变；个人档未访问，Unity/冻结包保持。回执和原图Framing539，程序回退沿 installed.json。未重复舱内/维修/经济检查，非任意手动驾驶或性能验收；光带几何亮边、背景细条和动态文字残影仍单列。Claude MAIN538源在制作，无新冻结交付，不重复派工。

## MAIN538 · 量子深度修复发布与可见光带软边派工（Codex，2026-11-15）

MAIN537 普通客户端两档均以正常时间完成启明→麦穗：离港/量子/进近各驾驶座和外视，共12原图已逐张审阅。六材质只改100km→99km深度比较；远处天体不再切断流线，近景船壳/舱内/HUD保护保持。原生修改/重开、冻结发布计划及受影响航路回执通过，桌面程序已按白名单从529更新537，快捷方式字节/存档参数不变，个人档未访问。exe 79c2b0e0…与536相同但537资源身份不同，按完整static/材质SHA认版；原图和回退Quantum537。宽光带几何亮边、C03外视裁尾、细背景边条与动态字残影仍单列，不称完整航线美术收口。

Claude MAIN534 candidate-greenhouse-state-p0 95ad6ee4…停止结论接受：15文件/14哈希身份已核，契约/16来源匹配；独立核RuntimeWorld侧墙位于原牌正面前方且完整覆盖其XZ，原牌/屋面不做无收益制作。840航迹/1098站点为作者证据未重复；无新网格、原生/GPU/安装。回执ART-WORLD-07-main534-source-review.json，无作者返修/重渲/重包。

已先在聊天说明并给完整MAIN538提示词。主项按ART-FLIGHT-03-soft-edge-main538契约只改Sheath边缘权重候选（现有UV/VC.b/Fresnel），保留99km深度、八遮罩、流动、颜色、强度及其它五材质；零网格/纹理，最多两尝试、一CPU对照板、两线程。备用仅wpart_01855内墙一处≤280×100cm状态牌可见挂点，最多三个现有正常站位，纳入机库和C03；无字形制作/新渲染，不可见即停。不重派531/533已交资产，不移动原牌/屋面，不扩玩法。

完整长期美术目标仍active；后续工程接C03外视取景及麦穗现装样段原生验收，复用已过证据。个人档、Unity和冻结包保持；测试均已退出，无OS窗口/输入。

## MAIN537 · 量子远景深度容差修复（Codex，2026-11-15）

MAIN536已复现V527-01：固定机位的天体/相机同步，两个控制图状态一致；100km天体代理在三个像素实测9,999,959cm，旧step(10,000,000,Depth)将它误判为近景，船体像素3,197.53cm正常遮挡。无/有采样器平均差0.103/255，99分位1/255。定位完成，不再重复诊断720；原始证据保留。

仅将六个量子材质的近景剔除阈值从100km改为99km，为最小100km背景留1%容差；保持船壳/舱内深度保护、HUD矩形、混合/深度测试、WPO、纹理、出力/动画参数。已在隔离宿主修改并重开，原生检查仅此一行变化；正式候选按SHA暂存，有逐件回退。复用Route527同一普通航线观察器，离港/量子/进近驾驶座及外视各一张每档，正常时间到站；不重测经营/维修。实际通过后更新桌面，当前仍MAIN529。默认外视裁船尾另项，不在本修复内。

Claude继续MAIN534温室状态制作与观察点备用，未发现新冻结交付，不重复派工。个人档不访问，Unity/冻结包保持；后台普通权限无OS窗口/输入。

## MAIN536 · 固定机位的背景同步修正（Codex，2026-11-15）

MAIN535普通1080对照与全分辨率深度读回完成，未写入区问题已消除；无/有采样器平均差0.091/255、99分位1/255。但冻结模拟后背景仍留在切换前驾驶座方向，两个画面都未复现原天体，不能用于硬边根因结论，取消其720重复。原图/失败说明保留Quantum535。

MAIN536只修显式诊断：固定相机后以零Delta刷新FlightVisuals，验证PlayerCameraManager与固定眼点相同、天体背景位置等于该眼点加视轴×背景深度；不推进模拟/FX时钟，不改生产相机/材质/航路/存档。1080有效后才补720。桌面MAIN529保持，Claude MAIN534温室主项源已开工但未交冻结候选，无重复派工。

## MAIN535 · 量子深度采样坐标修正与同帧控制对照（Codex，2026-11-15）

上轮MAIN534完成作者墙皮源审阅和温室派工，是有效增量。工程继续V527-01：已在UE5.8.4 SceneCaptureRendering/SceneRendering源码确认，主视图额外pass目标按UnscaledViewRect分配，但未忽略屏幕百分比时只按内部ViewRect写入；MAIN532按最终像素读取，两个点落入未写入区，失败不是材质结论。

MAIN535仅修显式诊断：额外pass用全分辨率像素，普通导航至量子6.48秒，再固定Route527实测机位、暂停模拟推进而不触发游戏暂停命令。两张1080分别无/有采样器，记录完全相同相机、经济/导航状态和FX时钟；不把额外pass称主深度附件，不隐瞒未共用TSR jitter。先确认诊断不改变可见画面，再据实测定位硬边。未改生产材质、相机参数、航路、存档或资产；旧失败保留，先1080有效再验720像素网格，不安装诊断包，桌面MAIN529保持。

独立合成档、普通权限、RenderOffScreen零OS窗口/输入，GPU负载只记录。Claude继续MAIN534主项/备用，无重复派工。占用Tools/Quantum535、专用Audit与公共审计登记/capture版本映射。

## MAIN534 · 麦穗墙皮源验收与温室恢复表现派工（Codex，2026-11-15）

Claude MAIN533 candidate-wall-skins-p0 be3e6dbf已交齐：25文件/24哈希、13来源、4回退资产与2复用贴图匹配。独立FBX树比较batch008只12数组、batch009只4数组变化，均为四指定墙皮UV0及对应切线；几何保持。两张CPU图已直接审阅，左上受光墙段的板缝连续，保守船盒和历史机位限制仍在。接受源范围，无作者返修/重渲/重包；原生与当前C03普通实拍待工程，不称安装通过。回执ART-WORLD-07-main533-source-review.json。README“只改贴图”在此勘误为UV0/切线及私有绑定，不改冻结包。

备用缺口已对原生成器、RuntimeWorld及现行经济/世界源码核对：三号温室的shortage/restoring/recovered仍存在，但当前未找到屋面/烘焙状态牌的运行时驱动。MAIN534先在聊天给完整提示词，再落greenhouse-state-main534契约：只为原牌text_wpart_02322制作三态短字形，标题三号温室，状态等待泵件/配件安装中/生产已恢复；四条屋面2281–2284只复用既有亮暗材质。先查现有可达视角，不可见就停止，不搬牌或扩站；零新贴图/材质/碰撞。备用一处泊位观察机位与遮挡数据，无新渲染。工程负责真实状态接入与验收，不改经济、航路或存档。

本轮纯CPU审阅/派工，不重复已过墙皮生成、灯光或舱内检查，没有新游戏实拍，桌面仍MAIN529。MAIN532深度采样失败保留，量子诊断仍待工程修正采样坐标并作受控对照；不把调查当已修复。个人档未访问，Unity/冻结包未改，无常驻任务。

## MAIN533 · 麦穗固定墙皮辨识与连续材质样段（Codex，2026-11-15）

用户请求Claude派工。发现MAIN531 candidate-current-surfaces-p0已生成，30文件、SHA256SUMS 0bd2271c…与12来源一致；独立FBX树比对仅FreightCore UV0/对应切线四数组变化。两张CPU图已直接看：左上受光小墙面板格可辨，但整帧收益有限，船体为保守盒、机位为历史K01；只完成源范围初审，未原生/GPU通过、未安装。两次尝试停止，不要求第三次精修、重渲或重包；若作者交接尚未完成，先完成原交接。

已查明四块大面板wpart_01475/01480/01481/01483来自station_blockout.wall_structure→station_wall.skin。独立按生成公式复算四角，最大偏差0.001006cm；当前运行绑定为meadow根下静态visual，不属于hangar leaves/warehouse。解除“可能为货门”的限制仅限这四件，记录Meadow533/wall-identity.json，不扩大到其它门或板。

已先在聊天给完整提示词：主项四墙皮连续材质样段，只改UV0/对应切线，优先复用MAIN531图集、最多新增1024 BC/ORM和1私有MI；几何、旧候选、共享材质、灯光/曝光保持。另目录source-wall-skins-p1/candidate-wall-skins-p0，最多两次、一组720CPU前后图、两线程。独立备用只读当前三组温室源件/槽/恢复状态调用链，24个种子件在greenhouse-seeds.json，无渲染、不改资源。契约ART-WORLD-07-wall-skins-main533.json，旧W02不当现装。

工程MAIN532已封普通诊断候选并取得一张量子外视，但额外depth采样有效性未通过，不能以此认定硬边原因或发布；失败证据保留，不重复同样运行。桌面仍MAIN529。本轮仅CPU初审/派工，无新游戏实拍、无运行资产变更；个人档未访问，Unity与冻结包保持。量子诊断继续由工程负责，不转交作者猜材质。

## MAIN532 · 量子外视硬边原生诊断（Codex，2026-11-15）

上轮MAIN531已纠正麦穗现装来源并派工，完整长期目标继续。工程恢复量子硬边调查：将MAIN529准备稿按修复后的UE5.8.4头文件核对后接入显式审计，只采一张1080普通量子外视，附实际FX/背景/船根变换、HUD矩形和6个RGBA32F深度采样。深度来自同主视图的额外base pass，不冒称主深度附件直接读取；阈值相等不能单独判根因。

复用MAIN529资产、独立C03档和受保护后台封包/RenderOffScreen入口。只增加诊断，未改量子材质、相机、航路或存档，不重验内衬/灯光、不补重复720、不安装诊断包；桌面MAIN529保持。占用Tools/Quantum532、专用Audit、审计登记及现有capture版本映射。Claude继续MAIN531主项/备用，无新派工。完成采样后按实际证据决定最小修法。

## MAIN531 · 麦穗现装源纠正与可见表面派工（Codex，2026-11-15）

MAIN530 proposal-p0（849baf3f…）16文件/14来源身份相符；独立以整三角五视锥面核9840三角×845历史机位，潜在交集0，接受温室A停止制作，无作者返修或重包。旧可见像素表不含共享机库和飞船，只作上界。原包未改，CPU范围不称原生/GPU通过。回执ART-WORLD-07-main530-review.json，证据Meadow531/review-main530.json。

本轮追查发现MAIN530把历史W02方案当现装候选来源：当前Content没有World269Ready，Habitation复用件在World428的outer_hub/reuse03；现装麦穗来自SourceData/RuntimeWorld的world/meadow。先前聊天中Habitation制作提示已明确撤回，未写契约、未制作。不得以候选类存在推断已安装，不能改北辰复用件充作麦穗改进。

已先向用户给出修正版完整提示词。Claude主项按visible-surfaces-main531契约及current-parts.json，在当前麦穗外壳中选≤12件连续不透明表面（优先FreightCore），先在两个历史机位补齐共享机库/站体/飞船遮挡，再仅做UV0、1024 BC/ORM和≤2私有MI；几何、轮廓、灯光、共享实例不改。全部被遮挡则停止制作，只报最少工程机位。备用为同一区域源→原生→槽位→跨港复用/回退表，无渲染。新目录source-current-surfaces-p1/candidate-current-surfaces-p0；最多两试/一组720前后图/两线程，不重扫840帧、不重包旧成果。

本轮只验收与派工，无游戏代码/资产/桌面变更；桌面保持已验MAIN529。量子硬边仍待工程原生变换/遮罩/深度诊断，六阶段长期目标继续active。个人存档未访问，Unity和冻结包保持；没有本轮新实拍。

## MAIN530 · 麦穗站农业辨识方案派工（Codex，2026-11-14）

上轮MAIN529为实际增量：UE5.8.4已恢复，P26/P27普通两档六图通过且更新桌面；原图Liner529/originals-for-claude.json。两内衬与旧灯光收口，不要求作者再返修、重渲或重包。长期目标继续，未把局部封闭当六阶段完成。

已先在聊天给出Claude完整提示词。主项为现有麦穗站温室农业辨识方案：只研究GreenhouseA、Glass、Mirrors，一个正常视距样段，先做可见性投影；保持旧站体轮廓、共享机库、冠/航标、航路/碰撞/灯光。交一页方案、scope.json与最多一组720p CPU对照，暂不制作正式替换件。历史W02原生机位明确标年代，不冒称当前实拍；不可见就停止渲染并列一个需工程补的机位。最多两次，无收益即停。源在WORLD07/source-p0，交proposal-p0。

独立备用为A/B温室及玻璃/反射板的远景LOD材质继承与细节像素预算，只读复用已有几何/SHA，不重跑整站，不直接修改LOD。契约ART-WORLD-07-meadow-identity-main530.json锁定3件9个FBX和装配/材质/机位/运行时来源；制作须先经工程确认，不因等待强行堆装饰。个人档、Unity和冻结包保持；量子硬边仍由工程补原生变换/遮罩/深度，不让作者猜材质修法。

## MAIN529 · 引擎恢复、P26/P27空间收口与量子诊断准备（Codex，2026-11-14）

UE5.8.4原安装已经Epic修复，11月14日本机23:33日志Success/OK，用户也确认修好；随后P27隔离导入与重开通过，38三角、两UV、原法线量化误差内、P22私有材质、NoCollision，逐角点最大误差0.000109cm。P26原生156三角证据复用，未重复。移除原因仍未知，不归责用户或作者；MAIN528阻塞记录留作历史，长期六阶段目标继续active。证据Quantum529/engine-repair-completed.json、Liner528/native/assets.json。

Claude FLIGHT03 candidate-p0（7eb920fc…）已只读验收：16文件、14项来源引用一致，两段CPU投影/取景复跑JSON相同，两张标注图逐字节相同，冻结包未变。接受诊断交付，不当作硬边根因或GPU通过。斜上沿与假设世界原点的鞘轮廓较吻合；B/C深度裁切待实际字段。背景板默认深度与原生特效裁切阈值同为100km，等值边界待测，不先改材质。作者无需返修、重渲或重包。

工程正在合并P26/P27候选：只追加两条scene.meshes，共194三角，旧场景、材质、灯光及碰撞不变。私有原生资产已复制，回退与逐文件身份在Liner529/source-integration.json；非桌面安装。Tools/Liner529观察普通客户端楼梯、走近、坐姿三个机位，720/1080共6图，与Cabin526原图比较；只查闭合、玻璃/屏面遮挡和接缝，不重验配光或玩法。计划第一次拒绝漏列MAIN527审计文件，已补入改动并集，未放宽断言。当前封包进行中，尚无新实拍，桌面仍MAIN526。

Tools/Quantum529另备一帧原生采集代码和注册补丁，尚未应用、编译或运行：真实FX/背景变换、材质可见性、HUD遮罩、地形状态及6点浮点深度。深度是同视角附加base pass，不能称主视图附件。4210cm只接受为C03取景候选，尚未改相机；保持K01、FOV、自定义缩放和碰撞规则。

下一步：完成合并普通两档空间验收，确有改善才更新桌面；随后以一帧原生诊断定位量子边界。Claude主项与备用均交齐，当前无依赖齐全的新制作需求，不重复派工。全程无OS输入/窗口，个人档未访问，Unity及冻结包不改。

MAIN529 空间验收与桌面发布完成：普通客户端0549586c…两档楼梯/走近/坐姿六张原图已直接审阅，右侧货运屏后原亮三角透空消失，屏幕与窗外可见带保持；楼梯和坐姿的整体构图基本不变。机位、旋转、FOV和独立合成档状态与MAIN526逐项相同。仅追加P26/P27两件194三角，原生文件合计33123字节，零新材质/贴图/碰撞；没有复跑旧灯光、货运或维修。原图索引Liner529/originals-for-claude.json，最终回执liners-main529-final-review，作者不需返修/重包。

桌面已由MAIN526更新到MAIN529，32项程序白名单与旧版回退保持，原快捷方式及存档参数SHA不变；个人档未访问，Unity与冻结包未改。两次拍摄进程均已退出，无OS窗口/输入。本次不称全航次、任意转头或性能验收；量子硬边和C03外视取景仍由工程下一步用现有CPU分析做一帧原生诊断，未提前宣布修好。

## MAIN528 · P26/P27舱内封闭验收与航行边界定位（Codex，2026-11-14）

P27 4b13fe18已交，31文件逐SHA核对、38三角/30顶点/双UV/法线绕序通过；复用P24已审三角相交算法对本件与P26/P24/Interior/Hull/玻璃重算，穿插和共面均0。两张CPU前后图已直接看：右前亮三角消失，仅代表CPU预览。无作者阻断返修、不重渲重包。回执side-liner-main528-review；P26此前原生156三角证据复用，拟两件合并普通两档楼梯/走近/坐姿验收。

原生导入本轮未能启动：已登记C:/Program Files/Epic Games/UE_5.8/Engine缺Binaries及RunUAT，CreateProcess错误2，零UE进程，create.log为空。已查安装登记和用户Builds注册，无可用替代；已向用户问新路径。未安装/下载/关闭程序，不重复启动。恢复条件是有效UE5.8安装；局部环境阻塞，长期目标保持active。接入差异已备在Liner528/prepared/bindings.json，只追加两行、旧绑定逐字段不变，未应用生产，桌面仍MAIN526。个人档未访问、Unity及冻结包不改。

已先在聊天给Claude完整提示词：MAIN528主项ART-FLIGHT-03，用Route527原生量子外视图、相机与实际材质读回做CPU边界投影诊断，比较网格边/HUD/深度三类解释；缺运行时字段则列最少补拍数据，不猜根因。备用只算C03三张现有外视的最小距离/观察中心修正，保持FOV、手动轨道、碰撞收臂及K01。零新资产、零工程改动、最多两张分析图/两次尝试。契约quantum-boundary-main528锁来源SHA。源代码模板不等于已安装材质，旧Cockpit椭圆代码与运行时参数须分开判断。


MAIN528阻塞收口：同一UE5.8编辑器/构建工具缺失已连续三轮确认，无替代安装路径，未再次启动失败导入。目标已标记blocked，六阶段范围不变、没有标记完成。Claude的FLIGHT03 source-p0已出现三个脚本，但无冻结候选/结果/交接，不把目录存在当通过或活跃进程。恢复条件：有效UE5.8安装路径或恢复原安装；若先收到可独立审阅的新增作者证据，可先恢复CPU工作。桌面MAIN526、生产绑定、个人档、Unity与冻结包保持。证据Liner528/native/blocked-audit.json。

## MAIN527 · 现装雪鸮航线视觉基线（Codex，2026-11-14）

上轮MAIN526三灯配光已经普通两档实拍并安装，是有效增量。本轮Claude的P26 source已出现、未冻结，主项和备用不变，不重复派工；工程独立补当前雪鸮“启明港→麦穗站”画面衔接依据。旧航行证据未覆盖当前整船材质、舱内灯光与量子组合。

只新增显式审计入口，使用已有独立合成档、实际入座与切视角、真实帧时长推进；每档离港/量子/进近×驾驶座/外视共6图，优先1080确认后再决定必要720。记录相位、出力/量子可见与流动、机位及到站，不重跑交易、维修或已过调光，不改航行玩法/相机参数/资产。普通候选只是调查基线，不自动替换已验桌面MAIN526。无OS窗口/输入、存档/Unity/冻结包不动。占用Tools/Route527、专用Audit及公共审计登记。

P26已在本轮交齐：f80dc33a…、34文件，工作区SHA/156三角/两UV/绕序法线/原范围通过；在实际FBX上复用已审三角相交算法复算周边五件，零穿插/共面，40+2接触，见Route527/p26-cpu-review.json。不是原生/GPU通过，尚未安装。CPU对照可见仪表间缝封住；右前小三角在X940–960，仍在已装MAIN526实拍中，单列未完成。

已先在聊天给Claude完整P27提示词并落ART-SHIP-C03-side-liner-main527.json：只新建右舷侧内衬，X925–965/Y245–285/Z128–162、≤96三角、同P22材质、零贴图/碰撞，所有旧件冻结，最多一对720/两次。独立备用只读现装C03玻璃与量子层的资产/深度/视角可见映射，一页一表，无渲染或资源改动。P26无需返修/重包，后续原生按新增风险验收。

航线观察首次编译误用弱指针bool转换，已改IsValid；原失败保留normal，新构建normal-r1。仅审计入口，未改运行玩法或桌面。

P26原生导入及重开已过：独立Inspection527/C03ForwardLiner，156三角、两UV、单槽P22私有材质、无碰撞；逐角点最大误差0.000102cm，法线误差在UE PackedNormal量化范围内，保护资产与主绑定SHA不变。首次被封包资源锁延后、未启动UE，锁释放后只执行一次导入和重开；不算作者返修。实拍及安装仍待，拟与P27一并审完整空间，避免为两个相邻内衬重复封包。P27 source目录已出现。

MAIN527航线基线完成：普通客户端beaf17b2…在独立C03档从启明到麦穗，实际模拟77.03秒到站，1080六张原图、两视角量子可见且时钟前进。只新增观察入口，不改生产航行规则。直接审图发现V527-01量子外视矩形硬边、V527-02默认侧前机位裁船尾；轨道进近中点目标右97度，前窗无明显站点参照，仅列该帧局限。画质不通过，不补重复720、不安装这份观察包；桌面仍MAIN526。原图/SHA及逐项说明见Route527/originals-for-claude.json、visual-review.json。所有自有拍摄/导入/封包已结束，无OS窗口输入、个人档/Unity/作者包未改。下一工程先查实际量子材质和船型相机尺度；P26原生已过、拟与P27完整空间一并实拍，不重复已过灯光。

## MAIN526 · 驾驶区最终配光与机头内衬收口（Codex，2026-11-14）

MAIN525三组普通1080对照已直接审阅：新布局消除顶棚中央亮斑并照亮台体，但70/45cd偏亮；运行时Lumen开关为1、GI质量3。停止首组强度，保留记录；工程最后一次标定为顶灯28cd/侧壁18cd/楼梯6cd，按P25实测安装面接入普通场景，单灯半径/锥角由scene字段读取。先两档三个代表视角，合格才更新桌面。未改曝光、材质、模型、存档或工单。

已先在聊天给Claude完整提示词：按ART-SHIP-C03-forward-liner-main526.json新建P26，仅补旧P24范围之外的机头内衬，X983.5–1065、|Y|≤285、Z90–225内沿实际不透明船壳，≤180三角、同P22样块、零贴图/碰撞；保护玻璃、全部旧几何、通路和轮廓。P24保持冻结，不作第三次返修；最多两次，两张720前后图，无收益/越界即停。独立备用只读定位椅背侧面、仪表支架、台体底部暗面的面号/材质/UV/法线，不改资产、不另渲染，照明交工程。

MAIN526 收口：普通客户端 ac634b41… 的720/1080楼梯、走近、坐姿六张原图已直接审阅并通过，桌面已更新MAIN526。顶棚原强亮斑消失，台体与支架可辨；28/18cd比首组70/45cd保留更多明暗，屏幕与窗外仍清楚。原生读取真实三灯28/18/6cd、方向/锥角/实体灯具/无碰撞，独立合成档不变；实际机位与MAIN525基线逐项相同。原图与SHA见Cabin526/originals-for-claude.json，发布回执normal-r3；截图为普通客户端固定观察，不称完整航次或性能基准。新增一个复用灯具/光源、无新资产，曝光/材质/碰撞/玩法不变。两处编译接口错误已修复，失败日志保留；未放宽断言。

原快捷方式及存档参数逐字节保持，程序白名单回退保留；个人存档未访问，Unity/作者冻结包未改，两次拍摄进程均已退出。P24/P25无需作者返修或重包。P26主项已写契约、source目录已出现，尚无冻结候选；备用暗面归属范围不变，可参考本轮新原图，不要求重渲。长期阶段一仍待机头右前内衬，未宣称六阶段目标完成。

## MAIN525 · 驾驶区分工配光标定（Codex，2026-11-14）

上轮MAIN524已接入真实换泵动作并发布，为有效进展；本轮复用其全部未变证据。驾驶区原点光加亮、向下聚光、缩半径三条旧实验已停止，不重复。复用P25实测安装面与三灯布局，在独立普通客户端观察入口标定顶灯70cd/侧壁补光45cd/楼梯6cd，前者照台体、后者照顶棚，曝光/材质/几何不改；工程强度与作者原4.9cd提案不同。只先拍1080走近/坐姿/楼梯三组，记录实际GI变量，若有明确整体收益再补两档正式接线。测试组件结束恢复，不直接安装诊断包。

保留存档、Unity、冻结包，无OS窗口/输入；桌面仍MAIN524。只复用P25数据，不要求Claude重渲或重包；当前没有新增作者资源需求。照明与右前缺口及长期其它阶段仍未完成。

## MAIN524 · 雪鸮泵组检修动作接线（Codex，2026-11-14）

上轮为有效进展：P25分析验收收口，半径单变量实拍无收益并恢复，桌面MAIN522保持。本轮复用原生已验的泵组接触点（0.3732cm）与现有BenchMotion，仅将C03实际更换泵芯阶段接入站定转向、伸臂、接管/结束收臂。诊断/隔离等短步骤不强行伸臂，不修改工期、授权、金额、存档字段、模型或碰撞。

先验证真实工单、暂停与接管收臂，再按实际接触/退让风险做普通客户端必要两档实拍，通过才更新桌面。无OS窗口/输入、个人存档/Unity/冻结包保持；只验新增风险，不重跑历史界面或整趟经营。工程占用EngineerPawn源码与Tools/Pump524，Claude当前无需新资源或重复动画。

MAIN524 已完成：雪鸮真实冷链更换工单复用现有Bench动作；到泵组停稳、按工单授权伸臂，原4个有效工作秒结束或玩家接管后先收臂再移动。独立合成档原生验证暂停冻结、两种收臂、单次泵芯安装，工具端点误差0.3732cm。普通客户端两档等待/接触/收臂各一张，明确固定观察机位及拍摄时暂停推进，未冒充完整航次实玩；原图/SHA见Pump524/originals-for-claude.json。通过后桌面更新MAIN524，快捷方式与原存档参数不变；Unity、个人档、作者冻结包、模型/灯光/碰撞均未改。首轮脚本将pump_install账本位置误作次数，保留失败并改查真实流水后通过。长期目标继续：本次仅补现有泵组动作，驾驶区照明与右前小缺口及后续阶段尚未完成。Claude当前无需新动画、重渲或重包。

## MAIN523 · 驾驶区完整配光布局与泵组动作映射（Codex，2026-11-14）

已先在聊天给Claude完整提示词。P24已安装MAIN522，无作者返修/重包；桌面cdadba09…，原图Joints522。长期阶段一仍未完成，右前小缺口及照明明确保留。

新依据：实际不透明FBX双面轴向射线，cockpit_ambient距顶棚6.001cm、helm_stair为3.998cm，现装SourceRadius为12cm。只说明尺度不匹配，不当亮斑唯一根因。MAIN520/521两次原位置参数实验停止；本项改为实际安装面、灯具位置及光路完整布局，不重复单灯加亮。

Claude主项：按ART-SHIP-C03-cockpit-lighting-main523.json，另目录candidate-p25-cockpit-lighting，调整两盏驾驶区灯及最多一盏有实体灯具的工作灯；复用P12，无新网格/贴图，不改曝光、材质、屏幕、其它十灯或通行。只交一套布局及最多三张640定位图，最多一次几何定向修正；不能解释两次失败则停止渲染。每灯半径/锥角为工程待接字段，不假称现装支持。

独立备用：C03冷链泵组机器人状态—动作入口只读映射，核真实维修是否已有伸臂驱动，缺口只列复用接口，不制作新动画、不重交engineering表。工程继续真实C03接触与光路诊断；作者源/候选由Claude单写。不重做红隼货箱已停止的参数实验。

工程增量：真实C03地图、贴地与骨骼测量已通过，engineering工具尖端距声明接触点0.3732cm（≤0.5cm），暂停保持、收臂返回均通过，会话及独立合成档不变；这是NullRHI直接驱动接触测量，不是整臂GPU/完整派工验收。证据Cabin523/contact-current.json。首轮因旧宿主缺现装外缘资源未进入机器人步骤，补齐已验资产后通过；没有修改游戏逻辑，宿主逐文件恢复。339.08秒首次编译后复用同SHA输入，定向再编译19.41秒。每灯半径/锥角接线仅放Tools/Cabin523/candidate，未接正式源码、未编译验证。桌面保持MAIN522，P25源目录已出现、尚无冻结交付。

P25已交并只读验收：candidate-p25-cockpit-lighting（64719695…，24文件/23条哈希，0不符），作者按停止条件只交分析、0张定位图，不推荐实拍。接受分析收口，不导入、不渲染、不安装；CPU报告中“已解决”只限直射光模型，不能记GPU通过。回执cockpit-lighting-main523-review。原强度不变是本布局取值，不等于永久禁止有依据的工程标定；原位盲目加亮/曝光改动仍关闭。

泵组独立原生测量也通过：真实贴地尖端误差0.3732cm、暂停保持及撤回返回成立，见Cabin523/pump-contact-current.json。现装冷链分支没有调用Bench，且面向终端约40.4度；实际工作应复用services.pump的90度接触朝向，不能直接在旧朝向伸臂。只证明现有动作在工位可用，尚未接进冷链工单。泵组编译误用新回执时间而重复全编340.21秒，工具已改读实际staged时间；不额外重复游戏检查来包装缓存通过。所有自有进程已退出、宿主恢复。桌面MAIN522及存档/Unity/冻结包保持；后续工程先完成半径单变量诊断和泵组表现接线，当前无需作者新资源、重包或重复动画。

半径诊断收口：普通客户端 MAIN523（66ae7824…）同一楼梯机位1080p前后两张，仅将 cockpit_ambient 的 SourceRadius/SoftSourceRadius 从12/24改为2/0厘米，位置、4.9cd、曝光和资产不变。实拍亮斑仍在，台体/座椅暗部分层没有明显改善，拒绝这条单变量路线；不补720、不安装、不继续试相近半径。全部临时观察入口恢复原SHA，运行时灯光与桌面仍MAIN522，程序已退出。原图与SHA见Cabin523/radius-originals-for-claude.json；不把该局部阴性结果称为照明已修复。下一项是现有泵组动作接线，Claude本轮无返修、重渲或新动画任务。

## MAIN522 · P24前舱接缝已安装（Codex，2026-11-14）

P24（5a3f9418…，32文件）已通过CPU身份/新增几何、隔离原生导入重开及普通MAIN522两档各4机位实拍，更新桌面MAIN522（cdadba09…）。走近时下沿与右侧地面亮缝减少；坐姿和左右30度未新增屏面/窗景遮挡，实体上返边形成受光横边。走近右前角仍有小缺口，配光仍偏暗，不能称整舱或长期阶段一完成。

仅替换独立Closure路径，233三角、零新贴图/材质/碰撞；其它场景行及原灯光不变。原生逐三角角点最大误差0.000107cm、两UV/单槽/P22材质/无碰撞通过。首次舍入桶和法线精确单位长度检查失败保留，修正依据为实际角点距离及UE FPackedNormal量化，而非作者返修。作者边界距离报告只查400个最近三角重心，不宣称全局精确距离。

回执Docs/ArtContracts/ART-SHIP-C03-cockpit-joints-main522-review.json；新原图/SHA为Joints522/originals-for-claude.json，基线复用Closure519。普通客户端、独立合成档、固定机位、10FPS、零OS窗口/输入；非人工全航程。所有自有拍摄进程已退出。桌面原快捷方式及存档参数保持，Unity、个人存档和作者冻结包未改。回退资产Inspection519/C03Closure与程序回退均保留。

无作者返修或重包要求。P24两次尝试已用完；MAIN520/521照明尝试停止且未发布。机器人备用映射已交，下一步工程先核C03真实接触；后续作者任务仍需具体正常视距证据和边界，本条未发新制作任务。长期目标保持活动。

## MAIN521 · 驾驶区向下配光候选（Codex，2026-11-14）

本批第二次也是最后一次配光尝试已完成，不采用。普通MAIN521（3c2d3ca9…）1080p三机位实际验证向下spot、原位置方向、50/78度锥角与9.8cd；原图对照复用MAIN520的4.9cd点光基线。顶棚亮斑消失，但楼梯视角顶棚/上窗框几乎全黑，台体与座椅辨识没有明显收益，整体未改善。停止本批，不补720p、不发布、不继续试第三组参数。

绑定、观察入口及共享工具已按本轮记录恢复到MAIN519原SHA；三张新图、原生回执和拒绝候选源保留Cabin521。桌面仍MAIN519，快捷方式与存档参数不变；个人存档、Unity、冻结包未改。后续P24在原灯光下验收，照明仍为阶段一未完成项，不把拒绝实验记为解决。

P24已交candidate-p24-cockpit-joints（5a3f9418…），233三角；作者说明返边仍有真实结构间隙，不能称完全封闭。工程继续只验新增网格及普通视角收益；备用机器人接触映射已交，未发新制作任务。长期目标保持活动。

## MAIN520 · 驾驶区单灯明度对照（Codex，2026-11-14）

长期美术目标阶段一的单变量实验已完成，结论不采用。普通MAIN520（7049df60…）在独立合成档中实际核对cockpit_ambient为4.9/9.8cd，1080p走近/坐姿/楼梯六张原图已直接审阅。加亮使中间窗柱和顶棚更亮，前舱下部暗区辨识收益有限，楼梯机位顶棚亮斑扩大；这不是所需的整体改善。只完成1080p筛选，按无明显收益停止，不补无价值720p、不发布。

运行字段与本轮专用观察入口及共享工具改动已逐文件按原SHA恢复到MAIN519；拒绝候选源码、132.21秒封包回执、六张原图及GPU记录保留在Automation/Evidence/Cabin520。桌面仍MAIN519且快捷方式/存档参数未变；存档、Unity和冻结包未改。新增灯数/网格/贴图为0，未修改曝光、灯位或其它灯。本轮没有证明暗部的唯一根因；下一照明方案应先处理现有灯具配光和顶棚亮斑，不继续盲目加亮。

Claude继续MAIN519已派P24完整接缝和engineering机器人接触映射备用，范围不变，无本次作者返修或重包。当前已见source-p24-cockpit-joints，尚无冻结候选。工程下一项可在原灯位上比较有方向的配光；P24交齐后只验新增结构，不重复P23和材质验收。长期目标保持活动，阶段一未完成。

## MAIN519 · P23前舱封板已发布；下一项完整接缝收口（Codex，2026-11-14）

MAIN518长期目标第一阶段推进。P23 af60f0bc已通过工作区SHA、独立真实三角截面核对、隔离导入与重开及普通720/1080各6图，安装桌面MAIN519（ea08fd3b…）。走近与坐姿时屏幕后大面积机库透空明显收敛；两侧30度转头未见新增屏面/玻璃遮挡。只增加92三角/一个组件，复用P22私有MI，无新纹理/碰撞/灯光。允许上沿205厘米；没有宣称前舱完全封闭，走近下沿和边角仍有薄亮缝。回执cockpit-closure-main519-review，原图Closure519/originals-for-claude.json。

作者包、旧几何/材质、个人存档和Unity未改；独立合成档、普通权限、零OS窗口/输入，非手动完整航次。冻结包只读身份保持。两灯参数沿用：倾角建议收益有限并减弱楼梯底部，暂不采用。用户已授权必要GPU与其它游戏并行，本轮10FPS静态拍摄、所有自有客户端已退出。

首次720拍摄完整成功，收件器误套旧“四图/换网格”约定；只修明确MAIN519“六图/可见性恢复”解析，按既有build-reuse绑定normal-r1，原程序、原图和原回执不变、不重拍。原生预检曾误把仅在主工程的JSON绑定作为隔离宿主文件；修改保护路径后导入，两次失败记录不删除。BuildCookRun87.12秒，复用2470项输入时间戳；无完整玩法重测。

给Claude（已先在聊天给提示词）：P23通过，无需重包。按ART-SHIP-C03-cockpit-joints-main519.json另做P24前舱接缝完整结构，只替换独立封板；新许可为甲板下Z90–100折边及封板前X933.5–984的真实上/侧返边，最大Z215，不填玻璃、不改既有内衬/船壳/台体/屏/座椅。沿实际断面连接，不只按两个机位裁边；同材质、零贴图、总计≤240三角、最多两试两组720对照，无正常视距收益即停。备用只读核C03 engineering工位、P16接触面与已装机器人动作的坐标/端点关系，一份JSON，不做新动作或渲染。P24是新放开的连接空间，不是重复P23原平板两次尝试。

桌面快捷方式与存档参数字节保持；编辑器模块仍MAIN507、分发ZIP MAIN300分别记账。阶段一仍在进行，长期目标未完成；后续继续材质、运动、一航线与两港代表区域，不扩新玩法。必要回退/原图/缓存保留，本轮没有额外磁盘清理授权清单，不删除它们。

## MAIN518 · 长期美术目标已启用：完整航程观感（Codex，2026-11-14）

用户明确要求把上一轮六阶段方案设为目标，已建立活动目标；详细范围/验收/停止条件写入Docs/美术资源与优化清单.md的“长期美术目标 · MAIN518”。依次为船内空间与光照、两船材质品质、现有机器运动表现、一条航线视觉连续性、两个不同用途港口代表区域、完整航程及性能收口。完成边界是雪鸮船内外样板、红隼关键补齐、一条现有航线和两港代表区域通过必要普通客户端实拍并更新桌面；不扩大到新船型/新玩法/其它星系/全港精装修。

当前第一阶段继续MAIN517已派出的Claude P23独立前舱封板，备用为cockpit_ambient/helm_stair只读分析；契约与作者范围不变，无需重派、重做P22或重复已过验收。先核交付，再只验封板新增风险与代表机位；照明改动依据实际问题另定。每批完整场景段、最多两次有依据尝试，无正常视距收益就停，未受影响证据复用。完成阶段并非关闭长期目标。

本次只登记活动目标和现有文档，不改工程/模型/灯光/存档，不运行GPU或封包，无新游戏实拍；桌面仍为已验MAIN517。文档经shared_markdown原子插入，旧正文保持。保留个人档、Unity备用和冻结包。后续按阶段推进，不因等待作者反复汇报同一状态。

## MAIN517 · P22驾驶区材质通过并更新桌面；P23前舱封板另行制作（Codex，2026-11-14）

P22（7586ad85…，bbfd7623）已完成冻结包/UV0/私有贴图增量核对、隔离Import Normals导入与重开、普通客户端720/1080走近及坐姿前后共8图，直接审阅通过；桌面已更新MAIN517（730496f9…）。走近时蓝灰驾驶台、暖灰座椅与深色支架分层更清楚，收益为材质区分，原造型保持。坐姿前视未见新增遮挡或屏面变化；渲染噪声与瞬时通知差异不宣称逐像素一致。旧机头透空单列P23，不把旧问题作为P22返修。

只安装Interior网格、一个私有MI和BC/ORM共4资产；5430三角、槽顺序、原生几何/法线保持，P8法线直接复用，三块屏面的共享MI_mat_0003与其它槽/Deck/Cooling不改。CPU核132面、50833纹素及受保护面采样；包内法线与AO检查勘误采用handoff，明确核AO/normal布尔项，不改冻结包、不要求重包。原生/CPU/客户端证据分阶段保留，作者标记不修改；最终工程结论见ART-SHIP-C03-cockpit-surface-main517-review.json。

证据Cockpit517/originals-for-claude.json、normal/acceptance-verified.json、normal/installed.json、desktop-installation.json；8张原图按路径/SHA供作者只读引用。独立合成档、固定机位、临时换旧P17网格后恢复，不称手动航次验收。桌面快捷方式字节和存档参数未变；个人档未访问、Unity及冻结包未改。旧MAIN515程序白名单回退与源绑定副本保留，全部客户端已结束，零OS窗口/输入。

本次实际使用MAIN516缓存：只编译PackageAudit的Editor/Shipping两次，7个构建动作，UBT34.80秒，BuildCookRun72.14秒；不重跑无改动/仅资源基准。收口读原生回执曾遇UTF-16 BOM误按UTF-8读取，新增finalize.py直接解析原字节，保留冻结构建输入/原回执/所有断言，无需重建或重拍。后续本轮回执使用finalize.py，不用旧finish.py。

给Claude：P22通过并安装，无作者返修、重渲或重包。继续已先在聊天派出的P23独立驾驶台前封板，范围X933.5–940、Z100–约195、两侧止于现有内衬；按真实截面裁边，至多96三角，一槽mat_0028现有样块，无新贴图/碰撞/机构。保护屏幕/支架、玻璃/侧壁、入座通路、原轮廓、相机与灯光；两机位只封空腔、不新增遮挡，最多两次、两组720前后，范围不足就报告不扩大。备用只读核cockpit_ambient/helm_stair与暗内衬关系、实际参数与换算，最多一个待验证调向建议，不改灯不加资源。契约ART-SHIP-C03-cockpit-closure-main517.json，原图已齐可引用；新候选单独验收，不重复本次材质。

## MAIN516 · 小更新增量构建目标；Claude并行驾驶区材质样段（Codex，2026-11-14）

工程目标完成：Tools/UI298/release.py通过OrdinaryCache按有效内容复用输入时间戳与最后成功的Shipping产物，仍运行UBT、依赖核对、发布门禁与宿主回退；不使用skipbuild。根因是每次写入现行源码后恢复World279旧内容，导致Build.cs等mtime刷新；同时Shipping程序被回退。共享宿主被别的构建改过时缓存自动失效，先重新预热，不信任旧目标文件。

实测Build516：首次预热UBT240.95秒；无改动0编译、2.50秒（含准备/恢复32.41秒）；仅UFS资源变化0编译、3.74秒（实际完整封包与恢复89.61秒），从实际pak只提取bindings.json确认新字节已入包；单CPP变化只编译Editor/Shipping各一次、23.31秒（全流程52.17秒）。测试注释已撤回并恢复缓存，程序SHA始终99a048ac…，与MAIN515一致。MAIN515旧日志320动作/267.25秒只作原构建参考；不把UBT时间当全部封包时间。仍保留全资源cook，不扩大到烘焙优化。

缓存错误、外部宿主构建、输入变更、回退时间戳等6项定向检查通过；复用原有普通发布入口门禁测试。首次无改动探针在沙箱CIM预检被拒、尚未写宿主，获工具权限后在新记录执行，未放松保护。已按清单清理2,881,235,651字节重复备份/临时包；保留首份恢复副本、有效缓存、原日志和回执。证据Automation/Evidence/Build516/review.json。主工程玩法源码/资产、个人档、Unity和冻结包未改；纯工具轮桌面保持MAIN515，无新游戏实拍。完整目标内没有剩余工程工作。

给Claude的主项P22与备用只读风挡分析已按ART-SHIP-C03-cockpit-surface-main516.json派出；candidate-p22-cockpit-surfaces已交（7586ad85…，handoff-main516.json）。候选收件不代表原生/GPU通过；用户随后要求验收，转下一MAIN独立接入，不重复本轮构建基准。P22法线与P8相同，采用现装P8；包内说明勘误留交接，不重包。P20/P21保持收口，不重复制作。

## MAIN515 · 雪鸮表面观感阶段完成，桌面已更新（Codex，2026-11-14）

MAIN514原目标主项P20和备用P21均已验收接入，桌面MAIN515（99a048ac…）。P20整船涂装的8张普通客户端前后斜整船图复用MAIN514；当前绑定和资源身份未变。冷链色带、标志/型号与动力段层次可辨，原低多边形轮廓保持，不宣称全部粗糙感消失。

P21甲板分区已完成源面/UV独立核对、隔离原生导入重开和普通客户端720/1080同机位前后4图，直接审阅通过。设备前低饱和标线能区分作业区，中间通路清楚；未观察到新增明显串色、屏面遮挡或错绑。只复制Deck网格/私有MI及两张BC/ORM，几何、UV、机构、碰撞、灯光与玩法保持。10218实际变化纹素=4140顶面+6078扩边；README4141是绘制覆盖数含1个未变纹素，非阻断勘误，不重包。本次是固定通道机位外观验收，不是手动通行或全航次验收；未受影响内容不重复跑。

证据：Surface515/review.json、originals-for-claude.json、normal/acceptance-verified.json、normal/installed.json、desktop-installation.json；最终回执ART-SHIP-C03-surface-finish-main514-final-review.json。P20原图仍引用Surface514/originals-for-claude.json。原生API返回值、依赖白名单、准备器旧模块缓存三次问题及各自原失败保留，修复后通过，不要求作者重做。

安装器只更新既有桌面程序白名单，快捷方式SHA与存档参数保持；个人档未访问、Unity与作者冻结包未改。全部客户端结束，普通权限、零OS窗口/输入、静态10FPS；其它游戏只记录负载。编辑器模块仍MAIN507，源资源已更新，分发ZIP保持MAIN300。当前缓存/已验原图/MAIN514回退均有用途，本轮未删除。没有待完成的本目标工作，不自动扩大到新船站或玩法。

用户询问其它可做事项，已只读发现：MAIN515因Build.cs变化失效缓存，320项构建动作、267.25秒，可优先调查减少重复编译；Supply505历史核心检查含货运4/运输6/矿业2个失败断言，可能有连锁及旧schema夹具，尚不能称12个游戏缺陷；UI18 staging-p1-r1已交，船队公共原因在源码重复显示，候选绑定仍缺计划接口。这些是后续候选，未在外观阶段顺手改玩法或承诺已修。

给Claude：P20/P21已通过并安装桌面MAIN515，无作者阻断项。原图按Surface514与Surface515/originals-for-claude.json路径/SHA只读引用；两包保持冻结，不重渲、不重包。4141/4140仅记勘误，无需单独出包。MAIN514完整阶段到此收口，暂不派第三轮装饰，等待新的明确方向。

## MAIN514 · 雪鸮表面观感整合：整船涂装主项与甲板分区备用（Codex，2026-11-14）

P20送验后更新：candidate-p20-exterior-finish 已按工作区 SHA256SUMS 19e48393… 收件；贴图范围/AO检查及隔离原生导入、重开通过，9个私有资产按原材质槽绑定。原先“等待交付”阻塞已解除，当前正常客户端MAIN514封包中，桌面仍MAIN513。原生设置函数返回值异常已按UE5.8实现核明，以设置后读取和重开核对；首次封包缺依赖白名单在修改宿主前停止，现按已验资产SHA补齐并另存normal-r1证据，不放宽身份检查。P21已有source目录，尚未冻结交付；作者继续原备用范围，不重复P20/旧模型。GPU与正式安装待本轮普通客户端前后对照。

用户要求下一阶段在保留轮廓、不重复已通过内容的前提下明显改善观感，已设活动目标。主项P20只做现装P18r1 Hull与两扇P7货门的BC/ORM：沿用浅色冷链舱、蓝灰驾驶/动力段身份，以大色块连续性、少量原创功能标记和粗糙度/金属差别，建立整船层次。几何、UV、法线、槽位、机构、灯光/曝光全保留；P7-r1碎点磨损问题不重开。不是重做P16–P19模型。

Claude主项source-p20-exterior-finish / candidate-p20-exterior-finish；独立备用source-p21-deck-zoning / candidate-p21-deck-zoning，只做Deck顶面通行/作业边界表面，私有MI避免影响Interior机器人停靠垫。其它部位纹素不改，源/贴图/现装资产/原图SHA和范围见ART-SHIP-C03-surface-finish-main514.json。完整提示词已先发聊天；契约现已落盘，可以直接开工。

每项最多两次有依据尝试。主项两组720前后、备用一组，不做长片/全库提取/重复样板。先原图普通视距可辨，再做必要原生及720/1080实拍；无收益就停，不能只用像素变化比例判优。已通过几何/机构/玩法检查不重跑。若UV约束无法表达，报告具体面/岛后转备用，不擅自重排。只替换有实拍收益的候选，再更新桌面。

本轮是目标与契约准备，没有新候选、GPU实拍或游戏修改；桌面仍MAIN513。观察基线来自Detail512前后斜整船与Detail509通道已验原图，SHA逐张复核，不称本轮改善。保留存档、Unity、冻结包；GPU按用户最新要求可与其它游戏并行，仍无OS窗口/输入，不关闭用户程序。作者交齐前，工程不重建或重复旧验收。

工程准备增量：Tools/Surface514/check_textures.py 已完成定向自检：正常局部改色可通过，AO误改、声明范围外改图、图集尺寸变化与意外Alpha均被拒绝；证据Surface514/checker-check.json。这里只证明检查器能发现这些错误，不是作者候选通过。P21仍需按源面/UV独立核对声明遮罩，且必须复制Deck专用MI，保留Interior机器人停靠垫原实例。现装五个MI的回退身份与隔离接入步骤已补入Surface514/scope-plan.json；尚无P20/P21交付，不启动引擎、不重复拍旧图，桌面仍MAIN513。

后续增量：作者已建立source-p20-exterior-finish的P7-r1复现起点，尚未生成冻结候选；不把源目录当交付或据此声称任务正在运行。工程已新增Tools/Surface514/native_assets.py，复用原生导入API，在隔离NullRHI宿主内复制三件外壳/货门或单件Deck及对应私有MI，仅替换BC/ORM、复用Normal；只做语法检查，尚未运行Unreal。候选交付后使用现有受保护启动器create/reload，再进行普通客户端对照；不改已装资产，不重建游戏。

工程验收等待交付（目标阻塞，2026-11-14）：P20已有p20_tex.py源文件，但P20/P21候选目录仍不存在。相同交付依赖已连续至少三轮存在；工程贴图检查、私有绑定与隔离导入准备已齐，当前无可执行的候选验收路径。只读进程查询未确认P20/P21脚本的在运行句柄，不能把源目录当作已交付或已启动后台任务。收到任一冻结候选路径、SHA256SUMS与交接后恢复增量验收；不要求作者重做、不改目标、不重跑旧内容。桌面仍MAIN513，无新实拍。

## MAIN513 · 四批可见精修已收口，桌面已更新（Codex，2026-11-14）

P19四件货梯已通过增量CPU、隔离原生导入/重开与普通客户端720/1080三机位前后对照，安装桌面MAIN513（b4f9d39a…）。地面机位能辨识坡板铰接分节与平台边缘层次，收益局部、有限；甲板/登船机位保持基线，没有发现新增明显穿插、错绑或遮挡。承载面、碰撞、父件/动作不变，不把固定机位对照称为手动通行或完整动态货运验收。12张原图及SHA见Detail513/originals-for-claude.json，发布回执normal-concurrent/installed.json，旧程序白名单回退已保留。

四批为P16冷链+2792、P17驾驶舱+252、P18r1主壳双喷口+1354、P19货梯+216，共4614三角，低于30000预算。前三批未受影响的证据复用，不重跑玩法。登船侧槽因正常前视无收益撤回，两件P13梯保持；剪叉支撑/滑架无批准余量，保持旧件，不宣称这两处已改善。活动踏板继续用户选D关闭，MAIN493照明不重开。

用户明确更新GPU政策：必要验收不再等待其它游戏退出或GPU连续空闲。本轮NIKKE运行期间完成两档实拍，静态10FPS；没有取得其它游戏帧时间，不宣称对其帧率零影响。仍普通权限、独立合成档、无OS输入/窗口/网络，不关闭用户程序。队列165/166已按当前SHA完整回执收口；修改仅验收工具与项目规则，无重建游戏。个人存档、Unity和作者冻结包未改。快捷方式目标/存档参数保持，编辑器模块仍MAIN507，分发ZIP保持原版。

给Claude：P19已验收安装，无作者返修；原图按上述索引和SHA只读引用，不重渲、不重包。P16/P17/P18r1/P19四批按约定收口；登船侧槽与支撑的停止结论保留。当前目标不再派新模型、样板或备用精修，等待用户新方向；仅遇本次实拍明确的新缺陷才另目录最小修复。handoff/replacement-index中的“six FBX”仍以实际四件为准，无需重包。

## MAIN512 · 主船壳与双喷口P18r1已发布；最后一批登船装卸制作中（Codex，2026-11-14）

P18r1（cf19dcec…）已通过增量几何、隔离原生导入/重开、普通客户端720/1080前后斜整船对照，安装桌面MAIN512。Hull共5604三角，相对现装净增1354，前三批累计4398。三处主壳接合在普通视距可辨，喷口唇口/内腔/安装过渡保留P18收益；原材质、灯光与曝光不变。2706个原P18面逐角点保持，新增34下沉面/74侧壁；完整三角距离核内衬最小1.815cm、开边28.42cm，未新增开放边。单LOD保留，不采用尚未验证的旧平面船壳LOD切换。相机按既有泊位碰撞缩短时记录实际位置，不冒称自由手动飞行。

证据Detail512/review.json、originals-for-claude.json。独立合成档、临时换旧P7-r1网格对照后恢复，普通令牌，无OS输入/窗口；个人档不访问，Unity与所有作者包不动。P16/P17已验内容复用，不重跑航行、维修和交易。编辑器模块仍MAIN507，工作区资产与绑定已更新；分发ZIP不变。

给Claude：P18/P18r1无作者阻断返修，不再渲染或重包；继续已发ART-SHIP-C03-boarding-loading-detail-main512.json完整P19。仅现装15件内的实际改件，坡道侧边、平台/坡边铰接和剪叉销座成组细化；保38度坡道、承载面、枢轴、时序、碰撞与通道，复用P13/P14及支承材质，净增≤4500，最多两次，三组720前后。备用同包绑定、回退和扫掠边界。E484-01照明已MAIN493关闭，不重开；活动踏板仍用户选D关闭。前三批完成，最后一批验收后四批收口，不扩船站或玩法。

## MAIN511 · 驾驶舱P17已发布；第三批主壳与双喷口制作中（Codex，2026-11-14）

P17 candidate-p17-cockpit-detail（88d64117…）已通过增量CPU、隔离导入与重开、普通客户端720/1080同机位前后对照，并安装桌面MAIN511。只替换Interior：5430三角、净增252，累计P16/P17为3044。其余2635面逐角点及顺序不变，三屏18盒面/36三角和共享MI不变；105条有限屏面射线无新增遮挡。台壳斜面、金属端封、座椅基座和头枕在走近视距可辨，坐姿前视用于保护检查。两个机位各换旧P16网格对照后恢复，独立合成档，无个人档访问、OS输入或窗口；不是手动通行或全机构扫掠验收。证据Detail511/review.json、originals-for-claude.json。P16冷链已验结果复用，不重跑货运/维修。编辑器模块仍MAIN507，工作区资产与绑定已更新，分发ZIP未更新。

给Claude：P16/P17无作者阻断返修，不重渲、不重包。继续已发的ART-SHIP-C03-hull-nozzles-main511.json完整第三批P18：只改Hull白名单，双喷口唇口/内腔/喉部和安装过渡、尾板连接、机头机尾局部折面；保轮廓、所有门窗/机构开口、出口外径和P10尾焰。复用P7/P7-r1四槽，净增≤8000，两组720同机位前后、最多两次尝试，正常整船无收益即停。备用同包只做第四批登船装卸源件/重建范围/扫掠保护表，保38度坡道，不重开活动踏板或新机构。四批目标已完成前两批，不扩船站和玩法。

## MAIN510 · 雪鸮冷链作业区精修已发布；驾驶舱结构阶段制作中（Codex，2026-11-14）

P16 candidate-p16-coldchain-detail（2e8360fb…，作者a23c6fa3）已通过只读身份、保护面/槽位/预算、联合实体复核、隔离原生导入与重开及普通客户端两档前后对照，安装到桌面MAIN510。三件LOD0为572/572/5178，净增2792；柜体LOD1复用已装P8的24面，阈值0.12。无新材质、灯光或碰撞。两柜跨单盒的56面全部位于原柜体/面板联合实体内，未新增通道或货位侵入；每柜48条有限屏面/接触视线样本通过，不冒称全机构连续实测。

Detail509/originals-for-claude.json给出两个机位×720/1080的8张同版普通客户端原图及SHA。固定相机、独立合成档、相同灯光材质，临时换旧网格作对照后恢复；不是手动通行验收。正常视距可辨新增格栅、面板层次、底座与货位框接合；具体观察见review.json。首次封包漏带旧对照网格，未出图即失败；r1仅补3个旧资源依赖，源码不变，原生检查复用，失败记录保留。桌面快捷方式与原存档参数不变，未读取个人PlayerData，Unity及作者包不动；编辑器模块仍MAIN507，工作区新资产和绑定已接入。不重复货运/交易/维修回归。

给Claude：P16无作者阻断返修，不重渲、不重包。继续ART-SHIP-C03-cockpit-detail-main510.json的完整P17驾驶舱阶段：台壳、三屏后支撑、座椅基座/靠背；三屏盒18面和其它Interior/P16冷链保护。净增≤3000，复用P8，最多两组720前后图/两次尝试，交source-p17-cockpit-detail与candidate-p17-cockpit-detail。备用同包只做主船壳/双喷口下一批边界表，不建网格。本目标四批已有第一批完成，待P17交付继续；不扩其它船站或新玩法。原图索引与工程回执均在Detail509。

## MAIN509 · 雪鸮可见模型精修目标启动：冷链作业区首批（Codex，2026-11-14）

用户已明确选定雪鸮整条体验，并允许局部重建几何。目标顺序：冷链作业区→驾驶舱→主船壳/双喷口→登船装卸；通过必要验收后逐批更新桌面，四批收口后不自动扩展船站或玩法。整体轮廓、门窗位置、货量、机构、存档、Unity备用与冻结包保持。总新增LOD0预算30000三角，首批8000；这覆盖旧P8只准UV的限制，仅限新白名单。

Claude主项：按ART-SHIP-C03-coldchain-detail-main509.json，以已装P8重建Cooling_A/B和Interior的24个cold_部件，并在原实体包络内完善作业区接合。三屏33面、两冷却屏、机器人接触、通道和货物空间保持。源source-p16-coldchain-detail，候选candidate-p16-coldchain-detail。备用为同包驾驶台/座椅/内衬结构方案，固定相机/屏幕/进出边界，不先交网格。先收MAIN508已有两项绑定小修后连续做本主项；不扩UI返修。完整提示词已先在聊天发出。

工程已登记活动目标；Detail509/baseline.json锁定现装源件、原生资产、逐部件可改面/保护摘要、运行接口和MAIN483原图SHA。当前桌面/编辑器仍MAIN507，本轮未修改运行资产或启用GPU，不把旧图当本轮改善。GPU单次观察7%，无常见游戏客户端；本轮无候选可拍，不因此启动窗口。待作者三件细化候选后只验新增风险，正常视距有改善才安装。未修改个人档/Unity/作者包，不复制uasset或重建引擎。

验收与工作量：每批最多两个代表机位×两档，旧证据复用；同方向最多两次有依据尝试。冷链完成后转驾驶舱，不将逐个螺丝、调色或缺图回填变成新阶段。四批目标尚未完成，当前标记为阻塞：连续三轮核对仍无source-p16或candidate-p16交付，工程基线与必要只读检查已就绪，没有可执行的导入/实拍对象。恢复条件为Claude交付candidate-p16-coldchain-detail及SHA256SUMS身份（若采用不同目录，提供准确路径）。恢复后直接验新增部分，不重跑准备工作。本阻塞是作者资源依赖，不是GPU占用；桌面MAIN507保持。

工程续推进：Tools/Detail509/check_candidate.py 已补好只读几何门禁，复用现有C03 FBX读取器与handoff身份核对；检查原槽顺序、原点/轴系、两层UV与保护面、首批净增面数，并把超出原实体盒的面列为人工几何复核（不直接宣称侵入）。verify_candidate_checker.py 以内存反例验证屏面UV1修改、通道侵入、原点变化和8002面超限能被发现，原件与范围内修改可通过，证据Detail509/checker-check.json。未启动引擎或GPU，未写作者包。此检查不替代真实净空扫掠、原生导入及正常视距收益。候选交付后运行 --package <候选> --sha <交付SHA256SUMS> --report <包外JSON>；导出格式不受旧读取器支持时单独核对，不算模型缺陷。

## MAIN508 · UI17收口，UI18两项绑定小修；本轮结束后待命（Codex，2026-11-13）

只读验收作者MAIN506 UI17 P2（a263a893）与MAIN507 UI18 P0（1e8f03ef），逐文件SHA由handoff登记，六张/包设计图已直接审阅；作者12/12与16/16复用，未重跑旧页面。独立适配器探针见Haul507/author-probes.json。UI17风险、比较行、对应结算单和奖励归属通过，E506-01关闭；M1–M4继续明示缺帧，不再出P3。普通BR-005成为最近单后，只保留三批完成、隐藏不匹配金额可接受，不增加历史查询接口。

UI18 E508-01：hp_adapter.js结算确认/拒写不得称实收，改“本次应收”；工程MAIN507-r1已修并发布。E508-02：缺HaulQuote/VesselQuote时不能仅凭公共reason为空点亮按钮，必须对应动作明确ok才可用，缺字段禁用并列缺口。H1–H8逐项见npc-haul-main508-review；保留浏览净收益、确认返港总报酬、船队换船主动作及原位重试；运输中可隐藏金额，公共受阻原因只写一次。工程当前直接调用真实报价守卫，不存在作者适配器的空字段放行；重复原因仅列下次相关UI变更，不因此再封包。两个作者包均未安装、不称GPU通过，三个标记不改。

给Claude（完整提示词已发聊天）：只做source-p1/staging-p1一次八状态绑定收口，按main508契约修E508-01/02并执行H1–H8；备用同包核原因归属和重复输入/重进。原生912 CR与普通买水后873 CR不可混；panel.fleetOffers为未安装接口，缺时禁用，不能造原生输出。最多两试/每档三图，无新模型贴图长片、不重复已通过检查、不改冻结包。完成即停止待命。

用户已清除长期目标并改为本轮收尾。工程桌面/编辑器MAIN507已发布，六张同版实拍见Haul507/originals-for-claude.json，回执review.json。当前不开始新玩法或美术阶段；后续等用户明确下一步。

## MAIN507 · 闲置第二艘船单次代运已发布（Codex，2026-11-13）

桌面与编辑器已同步MAIN507。入口：启明港F2→船坞7→船队→选择同港完好闲置船→查看代运报价。固定启明→远望→启明、委托方货物8U；派遣费150 CR，返港应收650 CR，净收入500 CR。玩家完成两次异港到站后待结算，回启明领取；最多一单，不自动续派、不离线推进、不占玩家货舱。派出的船在结算前不能驾驶，NPC只是有限委托抽象，未新增实体自动飞船、船长角色或战斗。

三进程原生事务验证拒写/重试/重进、占船保护、防重复付款、旧档首次提交的逐字节归档、账目/工单篡改拒绝，既有合同与完整SaveStore恢复通过。普通Shipping同版720/1080各两进程实际购买1U净水、派遣、往返、中途退出重进、拒写后结算；1062−39−150+650=1523，净水仍1U/成本39，代运净收500。航行加速，非手动手感测试。首轮审图发现待结算误称实收，工程仅改为“本次应收”，r1当前六张原图已直接审阅；不重跑未受影响的原生检查。旧12项历史回归失败仍记在Supply505，不改断言或称全绿。

原图与SHA：Haul507/originals-for-claude.json；八份原生面板：snapshots-for-claude.json；发布回执review.json。首次派遣迁移schema26/envelope35并保留旧档精确归档；工程验收只用合成独立档，未枚举/读取/哈希个人PlayerData。快捷方式及原存档参数不变，Unity和作者冻结包不动。仅清理有逐文件同SHA留存的重复宿主备份，当前版/505回退/唯一证据保留。

给Claude（完整提示词已先发聊天，范围不加码）：先收口MAIN506 UI17 P2，再按ART-UI-18-npc-haul-main507.json完成UI18一套连续船队代运样板，直接读八份原生快照与六张普通原图；报价和拒写用“应收”，结算后才用“实收”。备用同包核同港/完好/空闲/余额/只读与作业中原因，以及重复输入、退出重进的归属。最多两试、每档三张，不造数、不重复截图、不做新模型/贴图/长片、不扩公司系统。完成即停，待下一玩法决定。

## MAIN506 · UI17 P1绑定验收与一次收口（Codex，2026-11-13）

Claude MAIN505 P1（356bf21a…）24条/25文件只读一致，六张两档设计图已审；E505-01奖励归属、E505-02单一F1交付关闭。作者18项增量证据复用，不重跑P0。E506-01：P1接单前删掉Ⅲ风险和推进受损提示，列表只留名称；必须保留重要风险及货量/净收入比较，少字不能删决策依据。其它D1–D7逐项见supply-agreement-main506-review.json。O1金额归属正确，留下一次相关UI改动统一，不单独封包；M1–M4没有原生帧继续明示缺口，不为凑图重跑整链。

给Claude（完整提示词已先发聊天）：主项source-p2/staging-p2一次收口UI17，按回执补风险与比较行，奖励跟随净收入，完成状态用“三批已完成/本批实收”、无接单动作；不改实际F1交付。备用：普通单成为business.latest后保持协议完成，不错用其它结算或预览金额，缺对应结算就隐藏金额并列缺口。参考Supply505/originals-for-claude.json普通实拍，复用已通过数据，最多两试/每档三图，无新模型/贴图/长片，不另出零碎小包。UI17完成后暂收口。

## MAIN505 · 三批长期供货已发布，UI17正式绑定并行（Codex，2026-11-13）

桌面和编辑器已同步MAIN505。北辰补给站→砾环采掘点，三批各8U；前两批净上限1685 CR，末批2135 CR已含450 CR履约奖励。按顺序交付，每批计入完成趟数；批间可接其它委托或交易。旧矿带补给不追认，不加存档字段、计时、自动接单或离线收入。交付/拒写重试只有F1，F2只是“查看交付 F1”。

三进程原生事务及既有合同18项通过。普通720/1080同版各两进程走第三批接单拒写/重试、真实装货与航行、途中退出重进、截击后续航、交付拒写/重试一次、真实卸货与末批结算；净收2135与其中450奖励同一条账目。六张原图已直接审阅，原图及SHA见Supply505/originals-for-claude.json。航行使用加速模拟，不冒称自然节奏手动体验。首轮最后展开结算单的验收器ID错误已修，normal/与失败原图保留；normal-r1为最终身份，仅重建该观察器，玩法没有因此改动。六组旧核心回归仍有12个历史失败，与MAIN490逐项一致；保留原始失败，不写成全绿。

UI17 P0/P1均已只读验收，冻结包未动。P1已关闭E505-01奖励归属与E505-02单一F1交付；E506-01要求补回接单前风险。工程已用现装F2布局接入真实玩法，作者方案不冒称GPU或存档通过。

Claude下一步以顶部MAIN506与supply-agreement-main506契约为准，旧MAIN505 P1派工已完成，不重复制作。个人档未读取或写入，Unity/作者冻结包不变，快捷方式与原存档参数保留。本轮清理3918份同SHA重复宿主备份978200466字节，约933MiB，保留同份、唯一回退和原始证据。

## MAIN504 · 设备材质已发布，长期供货进入方案阶段（Codex，2026-11-13）

MAIN503设备材质通过，桌面和编辑器已同步MAIN504。普通客户端SHA e497978d7d01e6b03671683dedce5332e1576f049dbd87cbac5f338d1120831f；原快捷方式和存档参数不变。作者冻结31文件身份、六FBX仅UV0/切线变化已核；原生导入/重开三档几何法线、两UV、槽顺序和碰撞保持。只安装工业港p03零件架/p04配电柜两私有资产，不增加贴图或实例。

普通720/1080同机位原件与候选LOD0/1/2共八张实拍通过：60cd原灯光下深架/暖灰货物、柜门/底座/侧百叶可分，三档颜色归属统一。LOD2既有几何简化未改，本轮只验强制档位颜色，不冒称自动LOD距离/运动验收。作者事后CPU阈值未作为门槛；MAIN502大厅/MAIN499交易航行已通过部分复用，不重跑。编辑器只补同源模块及NullRHI默认入口，未弹窗口。

原图及SHA：Review504/originals-for-claude.json。回执：ART-WORLD-06-equipment-main504-review.json。MAIN503无作者返修、重渲或重包；冻结作者三个标记不改。清理本轮1959份同SHA重复备份489100233字节（约466MiB），保留可用同份、唯一回退及证据；个人档完全不访问，Unity保持，无OS键鼠输入。

给Claude（完整提示词已先发聊天）：按ART-UI-17-supply-agreement-main504.json主项复用F2委托页做三批长期供货完整交互方案，分批运输结算、末批奖励、批间可另做生意，无计时/自动接单/离线收入。未定地点/货量/金额/接口null隐藏，卡外合成，最多两试、两档各三图；备用同包结算/进度/奖励的账本归属及接口缺口。不新模型/图标/长片，未定规则先列缺口，不把方案写成已开放玩法。N374-01仍随实际UI11交付。

## MAIN503 · 工业港后台设备材质阶段（Codex，2026-11-13）

给Claude（完整提示词已先发聊天）：仅现装p03零件架、p04配电柜三LOD的私有UV0/切线/绑定完整样段。源props-p0，几何/面数/槽数/变换/碰撞不改，复用工业图集，零新贴图/发光/文字/灯光；两次无正常视距收益即停。备用只读核三LOD材质一致，无问题不出资源。契约equipment-main503，交candidate-equipment-material-p0。不扩服务点，不重做已交大厅/柜台/导向。

MAIN502现已完成两档实拍并更新桌面/编辑器；范围和证据见下一段。所有冻结包、个人档和Unity保持。

## MAIN502 · 工业港大厅、导向与跨星系版本已发布（Codex，2026-11-13）

桌面与Unreal编辑器已同步MAIN502，普通客户端SHA 39b98ec12cadc9da22e9d2765fac55e4bf13f853c962be24aff1e8d6f8384ce1。快捷方式、原存档参数完全保留，个人档未枚举/读取/写入，Unity与作者冻结包不变。

MAIN498大厅和MAIN500两牌CPU/隔离原生通过；普通720/1080大厅入口、柜台、回望泊位与雪鸮货梯共8张原图直接审阅通过。工业港四灯最终60cd，曝光/北辰不改；600cd过亮的MAIN501失败留存，不补拍或冒充通过。WhiteSquareTexture在原生/熟化没有材质采样警告，两档字样正确。货梯普通加载通过且校验未放宽；承载面、包边与滑架可分。原图和SHA见Review502/originals-for-claude.json。

复用MAIN499两档普通三进程制造核心、跨星系往返、柜台60tick/拒写重试/装卸及实际步行证据，不重跑经济全链。MAIN497柜台、MAIN496开窗独立站内、MAIN495外观与核心预览一并发布。HeatExchanger未放置，补给封板不动。编辑器同源模块安装后NullRHI默认入口通过，不冒充手动游玩。

本轮三次封包共清理1467300699字节（约1.37GiB）同SHA重复备份，逐项保留完整相同副本，唯一回退和证据未删；清理器取消每文件重复遍历已核过的祖先目录，最终两轮Apply已结束。

作者无返修/重渲/重包。MAIN497 P1/P2 LocalBerth勘误采纳。工程回执ART-WORLD-06-main495-500-installed502-review.json；Claude继续MAIN503零件架/配电柜私有材质完整阶段及跨LOD绑定备用，完整提示词已发聊天。

## MAIN501 · 大厅材质与实拍阻断修复（Codex，2026-11-13）

MAIN498大厅32文件及两FBX边界独立通过，六私有资产隔离导入/重开通过，几何/法线/槽位/碰撞保持。MAIN499两档完整制造、跨星系、柜台交易拒写重试、步行和跨进程返航通过；实拍柜台过暗，C03灯光启动报错，故不发布。失败与24张预算保留，不改成通过。

本次仅补大厅入口/柜台和C03甲板各两档；复用499交易航行证据，不重跑整链。原生读取同一C03灯光参数及完整Scene.Build已通过，正在核对Shipping编译差异；不放宽校验。工业港四盏作业灯明确光度单位并校准，北辰/曝光不变。大厅六私有资产接入源工程候选，桌面和已安装编辑器保持483。已清489100233字节重复备份，恢复源逐项保留。

Claude仍执行MAIN500两块导向牌与只读路线核对，无范围变化、不重复派工。个人档完全不访问，Unity/冻结包不改，普通令牌无窗口输入。

## MAIN500 · 接收大厅材质，导向制作并行（Codex，2026-11-13）

MAIN498大厅候选已交，先独立核SHA/UV边界/贴图预算，再隔离原生；不插入已锁定MAIN499客户端。封闭补给窗先保持原状，实拍证实冲突再定。MAIN499普通720整条制造、跨星系、柜台拒写重试/装卸、步行返船、返回销售已过；1080进行中，桌面仍483。

给Claude（完整提示词已先发聊天）：主项只给工业港021/022两块现有牌加「泊位」/「交易」，私有UV0/材质、不改几何与挂接，北辰不动。先复用，最多一张512×256 BC、零发光/法线/灯光，两次无收益停；备用只读核现装两气闸与回泊位路线的具体歧义，无问题不做资源。契约guidance-main500。MAIN498及旧包冻结，补给封板不动。

## MAIN499 · 工业港真实柜台流程修复与合并发布（Codex，2026-11-13）

MAIN497作者两包41文件SHA、原始FBX边界和显式字段适配器通过。两柜台原生导入/重开通过：相对契约service-P1仅UV/切线；相对现装P0增976三角、包络≤0.01cm、沿用原碰撞盒，仅工业港010/018/019，北辰不动。原图与失败留Review497。

MAIN497普通720实拍发现StationService旧outer_hub守卫下一帧关闭工业港页面，已改核实际DockedPort并保留距离/朝向/场景守卫。MAIN498普通720已证明页面持续60tick、E退出与实际往返步行；后续审计把角色留在搬运通道，装卸按原规则避让停止。只调整审计为站内完成买卖/装卸再登船，不改玩法。MAIN499重新封包；未通过的完整回执不发布，旧失败不覆盖。

Claude继续MAIN498大厅地面/墙板私有材质完整样段与只读导向备用，范围不变，不重复派工。P1/P2标签问题已证实为LocalBerth分支误判，下一交接合并勘误即可。桌面/已安装编辑器仍MAIN483；候选模块498已编译未装。个人档完全不访问，Unity与冻结包不动，后台普通令牌、零OS窗口输入。

## MAIN498 · MAIN497 增量验收与大厅样段（Codex，2026-11-13）

MAIN497两包41文件SHA独立一致；两柜台仅UV0/切线四数组变化，适配器五组独立输入通过。CPU柜体配色收益可见，原生/GPU待验。P1/P2为作者分支误判：LocalBerth须approach+有效berth引导，跨星系quantum不进入；不改代码、不重包。

MAIN496独立站内根/仅交易/两门胶囊通行/上下文碰撞与北辰补给保护，以及跨星系显式字段与核心预览资产，定向原生16项通过。脚本save_叶名错误已修，失败留存，宿主已恢复。普通MAIN497候选正在封包，桌面/编辑器仍483。MAIN497柜台交付晚于本次封包启动，先只读接收，不中途改锁定输入。

给Claude（完整提示词已先发聊天）：主项工业港大厅Floor_Interior/Hall_Walls两件私有材质，仅UV0/切线，保护轮廓/门窗/碰撞/灯光/北辰；先复用图集，至多一套1024 BC/ORM，两组CPU前后图/两次尝试，无收益即停。备用只读核interior/021/022与封闭补给窗现有导向，无问题不改。契约hall-main498。N374-01仍随实际UI11。个人档/Unity/冻结包保留。

## MAIN497 · 工业港观察窗与站内接线（Codex，2026-11-13）

MAIN495五包128文件已核；18原生资产导入/重开通过，记录Review496/native-r3。原生工具三处错误均已定位修正并保留失败：UE5.8材质setter无条件返回false，改核实际参数；BodySetup须get_editor_property；连接件按实际使用槽绑定，空槽原生会剔除。作者包无对应返修。

MAIN496开窗增量已收，独立原生验收进行中。采用工业港独立站内根、原两气闸门、仅交易点；高度沿当前船体泊位基准，不向工业港开放补给/船坞/制造。MAIN496七项工程源码接线尚未编译或发布，桌面/编辑器仍483；后续验新增字段、模型预览、私有外观与通行，未变经济/存档复用证据。

给Claude（已先发完整提示词）：MAIN497主项仅工业港Counter/CounterBackboard私有材质样段，几何取WORLD05 candidate-service-p1，最多一套1024 BC/ORM、两次尝试；不改几何/灯光/碰撞/共享资产。备用UI14显式读取FSnapshot三字段，去Message推断、X取消跃迁、重进C继续。契约counter-main497，零长片；旧包不重做。个人档/Unity/冻结包保留。

## MAIN496 · 恢复开发与 MAIN495 批次验收（Codex，2026-11-13）

用户已恢复目标并要求验收MAIN495。五包128文件SHA独立核对一致；六外观FBX只差UV0及切线/副切线，三道具/三连接件/核心预算通过。初次检查器误把原始四边面当三角，已按FBX多边形边数独立计三角，未修改作者包。CPU图已审，尚非原生/GPU通过。

当前未检测到用户游戏，GPU约4%；正式实拍仍需连续20秒门禁。MAIN494已过14项原生复用，普通发布尚未做；本轮先隔离导入MAIN495，核实私有绑定/碰撞不变及核心预览，补实际显示缺口。个人档完全不访问，Unity/冻结包不动，桌面和已安装编辑器仍483。

给Claude（已先在聊天发完整提示词）：主项只用WORLD05已开窗的312面航站楼几何，适配MAIN495工业图集UV0，另目录candidate-window-p1，零新纹理、不改轮廓/门/几何。工程采用独立工业港站内根与原两道门接口，仅交易。备用为同包站内灯光/交易入口适配表，复用现装、不加模型服务。最多两试两张640图，无法兼容记具体面后停；原五包不重渲重包。契约ART-WORLD-06-window-main496.json。

## MAIN495 · 用户暂停 Codex，Claude 连续制作批次（2026-11-12）

用户为保留复习额度暂停本聊天，预计约27小时后重置，但**不自动恢复，等待用户消息**。暂停期间只给Claude独立制作批次，不继续编译、GPU、封包或发布。

MAIN494真实增量：六处显示/默认去向修复、P14十资产/五绑定与P15两灯已进入源工程；第二次定向原生14项通过，宿主恢复。第一次编译错误及修正留证。尚未封包/实拍，桌面与已安装编辑器保持MAIN483。暂停恢复点见Interstellar494/pause-handoff.json；旧acceptance-plan尚未同步最后编译修正，恢复必须先按当前源重新生成计划/CPU复用关系，不能直接封包旧锁。原MAIN492的1080待办已被新修复取代，不跑旧候选。个人档、Unity和作者冻结包不动。

给Claude（完整提示词已先发聊天）：MAIN493核心候选已落盘，冻结后不重做。按ART-WORLD-06-claude-batch-main495.json顺序做工业港六类模块私有外观变体、三个工业小件、复用WORLD05的交易区灰模；独立备用为跨星系F1/船务必要字段与短样。主项有完整范围、预算、来源、停止点；卡项记一次后换下一项，不等Codex。禁止新玩法/碰撞/正式安装/重复旧界面，CPU限额后台，零GPU与长片。各阶段冻结一次，末尾合并索引和定向清理，保留源/唯一证据/冻结包/Unity/存档。N374-01仍随实际UI11。全部做完即停，不凑工作量。

## MAIN494 · 跨星系显示修复与货梯补灯正式接入（进行中，Codex，2026-11-12）

复用MAIN492已完成的720p三进程制造/贸易/重进与MAIN487–491原生证据。只修实拍证实的三项：跨星系航道隐藏源港、真实跃迁相位/剩余时间与取消入口、工业港默认返回寂静中继及交易报价去旧重复表。经济数值、存储格式和航路规则不改。P14五件及P15两灯按Loading493已通过清单合入源工程，作者包保持冻结；桌面/已安装编辑器仍MAIN483，待同版普通客户端必要实拍通过再更新。

Claude按MAIN493制作跃迁核心预览模型，任务无变化，不重发。个人档完全不访问，Unity/冻结包保留；普通令牌后台，无OS窗口或输入。新GPU运行先检查用户游戏及连续20秒空闲；未变化的旧界面/交易全链不重测。

## MAIN493 · P15装卸照明验收通过，正式发布待合并（Codex，2026-11-12）

P15 2fa7247e/提交57b01aa1的20文件身份、绑定源及两实例矩阵/目标方向独立CPU通过。实际隔离Shipping两档各一张甲板原图已直接审阅：承载面、浅色包边、灰色滑架可分，灯具不入镜、无可见眩光。沿作者起始强度2.5756，不改曝光、旧十灯或P14贴图。P14原生与落地证据复用，不重导入/烘焙或重拍。E484-01在此作业视角关闭，无作者返修/重包。原图及SHA在Loading493/originals-for-claude.json，回执loading-light-main493-review.json；三个作者标记保持false。

首次GPU门禁未过，未启动；后续空闲通过后两档完成，无窗口/键鼠/个人档访问。Shipping NullRHI备选两次未能越过旧外缘场景检查：已由本机引擎源码确认无头熟化网格丢弃RenderData，GetNumLODs返回0；保留失败和limitation.json，不再重复或削弱断言。同一隔离二进制复用，源码对应MAIN492底包；不把CPU或编译成功当画面通过。临时客户端副本已自动移除，候选/原图/唯一失败留存。

已准备P14十资产/五网格绑定及P15两灯的integration.json和bindings-integration-ready.json，未改正式Content或安装桌面。桌面/编辑器仍MAIN483。MAIN492普通720p三进程往返通过（13032余额/1175售货损益），但跨星系重进源港与0m/s/不可用X、工业港默认不可达启明、食品报价旧小字三项显示问题阻止普通发布；原图和visual-blockers.json保留，旧版1080不重拍。下一步只修这些工程问题再合并发布。

给Claude（已先发完整提示词并落契约）：P15通过，不重包。主阶段为ART-MODULE-02跃迁核心制造预览模型，≤4000三角/3现装槽/零纹理/一个网格，≤160×100×100cm预览包络；保护框/核心腔/电源接口清晰，不做船内安装、碰撞、动画或LOD。备用同包初始取景/复用/回退，最多两次/两张640图。依ART-MODULE-02-jump-core-main493.json，源与冻结包/Unity/存档保护，清重复试渲。N374-01仍随实际UI11。

## MAIN492 · 制造核心至跨星系经营普通候选（进行中，Codex，2026-11-12）

MAIN487–491原生证据按精确SHA复用；已验43份候选源定向合入，旧字节保存在Interstellar492/production-before。只启用InterstellarRoutes，现装资产不动。普通客户端已封包，SHA 0397d624754877046e791a03e5cc998316cec4202af1ff8649017df7b52d40b8，宿主已还原；同源编辑器候选也完成，45个差异源对应同一普通客户端，没有安装。共用核心12条历史失败未变，不称全绿。

计划的三进程独立档路径为制造核心→两次到港安装→食品出航→工业港贸易→配件返程；8图/档，不重跑其它界面/美术。本轮一次持续空闲20.95秒后启动客户端，但沙箱EnumWindows返回18、无法确认窗口状态，安全监测立即停止自有客户端，未完成任何阶段、没有新图。失败留terminal/shipping/720-r0-monitor-unavailable。沙箱外普通Windows令牌已只读验证窗口监测可用；不关闭门禁、不改客户端。按此上下文重试后GPU持续空闲门禁未过，队列163/164仍pending，当前没有渲染进程或自动等待任务。恢复时使用同一EXE和普通权限监测，需无用户游戏且GPU连续20秒≤15%。桌面及已安装编辑器仍MAIN483。回执Interstellar492/review.json。

已准备同版原图审阅/既有程序白名单安装入口；只有必要流程和16张原图通过后才发布。按计划清理1959个有同SHA留存的重复封包备份，共489100233字节；唯一回退、独立档、失败证据、当前候选及热缓存保留。个人档完全未访问，Unity和冻结包不动。

Claude现行MAIN484 P15范围无变化，已出现source-p15-loading-lighting源目录，尚未冻结交付，不按成品验收或另派重复任务。主项最多两盏左舷作业灯，备用同包三态遮挡/绑定回退。阶段4待普通客户端验收，阶段5未开始。

## MAIN491 · 工业港场景与星系显示归属（Codex，2026-11-12）

隔离候选在实际WayfarerPlay地图通过18项定向检查。工业港复用41个已安装WORLD428模块，独立根/41碰撞，源港与外地港不重叠启用；实测K01整船直进近及停机坪地面成立。外国星系不显示青禾/月体/母巨星或地表；沿用现有恒星材质、独立本地星位。跨星系读取已提交源港，出口保存后才切换，不跨参考系插值；暂停和三视角切换保持量子层的状态。工业港只开放贸易，明确拒绝旧改装和委托报价。

制造/存储/经济链未变，复用MAIN488–490，不重复全链。真实地图NullRHI通过不代表GPU外观或普通客户端已验；下一步做同一普通候选的制造入口、航道、外港贸易与重进实拍。当前终末地仍运行，GPU暂缓。桌面/编辑器MAIN483；生产源、个人档、Unity、作者包不改。Claude P15原任务未变，不重复派工。本轮无新图。

回执Interstellar491/review.json；测试结束，宿主源/资产/二进制恢复。只清本次4个有Cold473同SHA副本的回退文件，唯一证据和热缓存保留。


## MAIN490 · 工业港首条跨星系贸易往返（Codex，2026-11-12）

隔离候选用现有货物完成同档往返：麦穗购8U食品→寂静中继→工业港售食品购8U配件→中继→远望售配件。工业港仅收食品、出配件，不新建货种/订单/船厂。食品成本321、实收1373；配件成本546、实收669；余额11857→13032，已实现净收1175，货舱清空。该数值来自当前独立档的实际逐件报价，不保证未来利润。

首次停靠拒写不开放库存；C重试只开一次市场。交易拒写钱货库存账本和文件不变，按现装重新报价后确认一次。返回途中跨进程重进，明确C继续，市场只按实际到港推进；结算后重进不重复入账。23项定向检查通过；存储原子检查通过；共用核心无新增失败，Cold473历史货运4/运输6/矿业2仍失败。首轮探针两处错误已更正并保留：食品浮点逐件向下取整1373；TradePanel失败后清报价，不能假定原按钮直接确认。未改游戏旧规则来迎合探针。

工业港规则1在首次成功停靠才入schema25/envelope34；旧档加载不补开市场，未知规则保护原文件。制造/按船核心、已过导航分支和玩家入口继承MAIN488/489，不再重复其全链。回执Interstellar490/review.json。原生不是场景或GPU验收；下一步补工业港站体、星系背景归属和普通客户端。生产/个人档/Unity/冻结包未改，桌面编辑器仍MAIN483；本轮无新实拍。

普通令牌NullRHI、3编译动作低优先级、无窗口键鼠；测试结束，宿主已还原。仅按同SHA计划清理两次运行的8个重复回退文件，唯一证据/独立档/热缓存保留。Claude P15任务未变，不重复派工。


## MAIN489 · 跃迁核心制造与航道界面入口（Codex，2026-11-12）

Tools/Interstellar489在MAIN488隔离候选上接玩家入口：现有制造列表增加跃迁核心，收益/占位紧邻详情，复用报价/取消/原位失败/安装。核心不冒用冷链模型；制造中按真实工单识别产品，已安装不再报价收费。失败留动作旁，不重复顶部通知。原冷链预览照常，切核心时暂停其渲染。

航行页只在寂静中继/工业港两个端点列出跨星系目标，从实际会话读恢复状态、按船核心与只读/委托守卫。异星系不相减坐标，不显示虚构距离；本星系输出不变。无核心显示“需安装跃迁核心”，非入口港隐藏不可达跨星系项。时长仍为小样28秒，未当作普通量子航程更改。

原生只读16项一次通过，Slate新增分支编译通过；不是界面已实拍或实际点击。模块有无/制造中/旧冷链/只读/无核心/正确入口/远端不可达/停用候选等输出均来自MAIN488真实合成快照，所有读取不写档。事务/保存格式完全未改，按SHA复用MAIN488与MAIN487，不重跑全链。回执Interstellar489/review.json。

生产未接、桌面/编辑器MAIN483。下一步第二星系场景与贸易，再同版Shipping实拍及发布；本轮无新游戏图。普通令牌NullRHI/3动作低优先级、无GPU/窗口/键鼠/个人档访问，宿主已还原。清理仅4个有同SHA副本的回退文件，保留独立档/证据/Unity/作者包。Claude P15任务无变化，不重复派工。


## MAIN488 · 制造跃迁核心与按船准入（Codex，2026-11-12）

用户已确认制造并安装跃迁核心。Tools/Interstellar488隔离候选沿用制造工单；试算8U自营配件+600CR，两段异港航程后回启明空舱安装，占4U，与冷链相加。随本船保留、不逐次收费；数值未发布。制造、安装、航道选择/离港/入场读取真实module_fit，不增加独立重复所有权字段。

原生定向29项通过，跨独立进程保留工单；真实面板报价/拒写/原位重试、材料出舱归位、两段现有自动导航、安装拒写重试、重进、冷链旧配方、安装后首次跨星系入港通过。实测配件成本809，设备合计1409，制造前余额12457→安装后11857，跨星系停靠仍11857，只记一笔核心安装。制造资产转设备投资一次，核心不误授冷链专长，按船读取不会借给另一船。完整物理换船尚未验。

schema24/envelope33只在新配方提交时升级，旧独立档加载不迁移，原字节升级归档；未知配方保护原档。航道入口保留较高schema，避免核心安装后被降回23。共享存储回归通过；共同核心没有新增失败，Cold473原有货运4/运输6/矿业2仍失败，不称全绿。MAIN487未改的导航证据复用。详见Interstellar488/review.json。

没有写入正式工程或个人档。桌面/编辑器MAIN483；Slate产品选择、第二星系场景/贸易、普通Shipping/GPU与发布继续待接。本轮无新实拍。普通令牌NullRHI、3动作低优先级，无窗口/键鼠/GPU，宿主源码和二进制已还原。只按同SHA计划清理本轮重复宿主回退，独立档/唯一证据/热缓存保留。

Claude仍做MAIN484 P15左舷作业灯，未发现新交付，不改派或重复提示词；P14只待甲板补灯实拍。阶段4继续，阶段5未开始，长期目标未完成。


## MAIN487 · 跨星系实际导航适配（Codex，2026-11-12）

上轮分类为实际增量；本轮继续完成Tools/Interstellar487隔离Gameplay/Flight/TransitPresentation适配。用户已选择“制造并安装跃迁核心”，准入方向已确认，不再等待选择。当前隔离导航仍用显式测试开关，下一步沿现有制造链接费用/占位、按船安装及准入，不改个人档。

31项原生检查一次通过，三个独立进程。真实Travel/Stop/TickNavigation完成寂静中继站→工业港→原港：现有局部离港、准备期X取消回港、航道内禁止取消、暂停/面板冻结、重进按C继续、出口拒写留源星系、重试后进近、局部手动接管、净空回调拒绝后C恢复停靠。代表性本星系航线仍通过。余额13125、1U配件及成本141不变，市场19→20→21，新增两笔market_tick，无重复到港。

跨星系不计算两个参考系的直线距离；渲染查询只读已提交场景，未保存出口不提前开放目的地。无实际场景网格/港口装配/普通Shipping/GPU，本轮不称实机可玩。MAIN486的16个候选源逐字节不变，Session/SaveStore与完整原生回归按SHA复用，不重跑；其历史12项核心失败仍保留。回执Interstellar487/review.json。

全部自有测试结束，宿主源/二进制/Makefile已还原，生产源码未变。桌面/编辑器MAIN483。普通权限、3动作低优先级、无GPU/OS窗口/输入，个人档未访问，Unity/冻结包不动。清理仅本轮4个与Cold473逐字节相同的回退文件，按cleanup计划执行；唯一证据、合成档和热缓存保留。本轮无新游戏实拍。

Claude仍按MAIN484完成P15左舷作业灯，无新交付身份，不改派/重复提示词；P14落地证据复用，仅甲板补灯后续拍。阶段4继续，阶段5未开始，长期目标未完成。


## MAIN486 · 跨星系会话与存档隔离接入（Codex，2026-11-12）

Tools/Interstellar486候选完成真实Session/SaveStore往返：同一Relay435合成档从寂静中继站出发，跨进程重进工业港，再重进返回。13个既有源码隔离覆盖加航道/事务新源，生产未变。星系归属、schema23/envelope32、暂停、对齐取消、出发/抵达/停靠拒写原位重试、未来规则保护通过。只在明确选航道时升级，旧v25字节归档，加载不迁移。

37项定向检查通过：余额13125 CR、1U配件及141 CR成本不变；市场周期19→20→21，仅两个成功停靠增加market_tick，途中退出确认与重复回调不刷市场。存储原子回归通过。共用核心新增失败已修：比较出售地原枚举所有港口，加入试件后多出异星系行；改为只比较当前星系。农贸回归恢复通过，历史货运/运输/矿业12项失败与Cold473完全一致，不能称全绿。无关往返源码与探针SHA未变，复用先前成功证据，不重跑。

保留三次问题证据：旧核心回执路径指向后续存储补跑；种子已可接单而脚本误多调next；上述异星系比较行。前两项只修验证工具，后一项修候选代码。回执Interstellar486/review.json，契约INTERSTELLAR-session-main486.json，尚未接准入费用/设备、异地贸易、场景、实际运行时飞行、Shipping或GPU，不是跨星系经营完成。准入仍等用户此前的制造核心/航渡服务选择。

桌面与编辑器保持MAIN483。普通令牌、3动作低优先级、无GPU/窗口/输入；全部自有测试已退出，宿主源/二进制/Makefile已还原，个人档未访问，Unity和冻结包不动。按同SHA计划清理12个重复回退文件393519663字节（约375.3MiB），Cold473有效副本、唯一证据、独立档和热缓存保留。本轮纯隔离代码，无新游戏图片。

Claude仍做MAIN484 P15左舷作业灯，当前未交；没有任务变化，不重发旧提示词、不重复资源。P14落地通过结果复用，待P15后只补甲板光照。长期目标阶段4/5继续，未标完成。

## MAIN485 · 第一条跨星系航道隔离小样（Codex，2026-11-12）

完成Tools/Interstellar485新增航道核心，只有隔离候选，无生产调用：寂静中继站至邻近工业星系双向航道，各自本地参考系、对齐/穿越/出口确认、暂停、中止边界、途中检查点跨进程恢复和抵达单次边沿。邻近星系/港口是试件ID，6/18/4秒为小样时序，不是星系内量子新时长。

UE5.8独立NullRHI原生与新进程恢复通过；途中暂停不耗时，穿越开始后不能取消，出口完成才切星系；往返重进与连续运行终态一致，抵达边沿只一次。新增路由入口保留56条现有量子航线的原记录/时长，拒绝16条跨星系普通量子请求，仅寂静中继站↔工业港开放航道。第二次只验路由增量，移除新增API后源码与首轮哈希逐字节相同，故复用核心/重进结果，没有重跑。原生证据与界限见Interstellar485/review.json。

正式准入在等用户选择制造跃迁核心或按趟航渡服务。尚未接设备、收费/市场事务、正式存档迁移、外地场景或普通客户端；不能称跨星系贸易完成。下一步按准入决定补一次写盘的出发/抵达与完整往返贸易，再做同版实拍发布。已发布的地区恢复、专长、制造和C03备用冷却复用；长期目标阶段4/5仍未完成。

桌面/编辑器保持MAIN483，生产源和资产不变，个人档未访问，Unity及作者冻结包不动。本轮无GPU/窗口/输入；测试已退出并还原宿主。按计划/SHA清理8个重复回退文件262346442字节（约250MiB），同SHA保留源为Cold473，唯一回退、证据、检查点和热缓存保留。

Claude继续MAIN484 P15左舷作业灯布局及同包三态遮挡/绑定回退，当前未交，不改派、不重复旧包。P14落地结果复用，仅甲板缺光待补。跨星系新美术待场景接口稳定，先复用现有资源。N374-01仍随实际UI11。

## MAIN484 · P14货梯材质验收与左舷作业照明（Codex，2026-11-12）

P14 77e78e48…已完成35文件身份、五件仅UV0独立核对、原生ImportNormals/两UV/槽位/材质/无碰撞/重开检查。两档各4张实际Shipping隔离对照已直接审阅；沿既有Cargo.Apply摆到落地与甲板齐平，不重跑搬运车全流程。落地时深承载面、浅包边、滑架灰明显可辨；甲板齐平时基线与候选同样近黑，未通过最终外观，不安装P14，作者包不改。

E484-01为工程照明缺口，非已确认贴图缺陷。观察点(-770,-335,-22)距最近灯654.53cm，超过600cm范围，所有十灯都在范围外；既有灯主要覆盖右舷检修通道。原图与SHA：Lift484/originals-for-claude.json；范围证据lighting-gap.json；回执ART-SHIP-C03-lift-material-main484-review.json。补局部灯后只续验甲板位两档，落地结果复用，不提曝光或改贴图掩盖。

给Claude：P14无重画/重渲/重包任务。主项按ART-SHIP-C03-loading-light-main484.json，在左舷X[-1088,-250]/Y[-430,-140]作业区给最多2盏工作灯布局，复用P12灯壳/Lens，无新网格/纹理，不动十盏既有灯、船体、机构、碰撞和屏。交安装面/变换/出光及运动净空，最多两张640定位图；备用同包三态遮挡/可见性和绑定回退表。最多两次，放不下报具体缺口即停。完整提示词Lift484/claude-prompt.txt；新任务已在聊天告知，不以保持忙碌为由重复旧资源。N374-01仍随实际UI11。

## MAIN483 · 气闸薄灯、登船材质增量验收与货梯材质派工（Codex，2026-11-12）

已发布桌面及同源编辑器MAIN483，普通EXE f86d28b9da12…。P8舱内材质、P11十灯、P12九灯壳与气闸薄灯、P13登船材质、P7-r1低位掉漆均完成原生/隔离两档必要对照及普通客户端两档各3张实拍并直接审阅。新增32个私有资产，替换9条模型绑定；七盏通道/检修灯局部强度×4，其余三灯及所有位置/方向不变，曝光不变。三块驾驶屏共享槽保护、根随动/换船释放/应急色/无写盘检查复用，无货运或维修全流程重跑。

薄灯首机位被气闸门楣遮挡，保留失败证据；CPU射线定位后只改采样眼位，720p四张已通过坡道图复用，不重拍。普通客户端正常开始界面继续、进入船内后固定观察，9个绑定/10灯/10灯壳与零临时替换核对，独立档不变；不称人工行走。编辑器默认地图NullRHI入口通过，不称图形Play。原图与SHA：Cabin483/originals-for-claude.json；完整回执ART-SHIP-C03-cabin-main483-review.json。

桌面程序白名单更新10文件，快捷方式字节/目标/UserDir参数保持，个人档未访问。按计划清理本轮重复回退/构建备份1276139559字节（约1217.02MiB），保留同SHA副本、唯一回退、失败/实拍证据与热缓存；Unity及冻结作者包不动，独立分发仍MAIN300。P9继续不安装，P10原接入保留。

MAIN483派工P14已收到，转顶部MAIN484回执：工程导入与落地外观通过，甲板位照明不足暂不安装；不要求作者重画P14，下一项为局部工作灯布局。

## MAIN482 · P12灯具与P7掉漆增量验收（Codex，2026-11-12）

P12 98e7843f与P7-r1 0d70de1f已收到，工作区SHA/文件集合、9实例矩阵与四元数及相对光源换算已独立核对，BC/ORM改动和AO不变已核对。作者旧几何/出图检查按身份复用；只允许隔离原生导入与实拍，未正式安装。气闸不移动P11光源，另做≤1cm薄灯补齐。P7/P8/P11/P12及r1冻结不改。桌面/编辑器仍MAIN480。

MAIN481续验：七盏通道/检修灯局部强度×4后720p通道和地板可辨，驾驶台/曝光不变；1080p正在必要补拍。原始较暗画面保留，尚不将抓图成功当普通版验收。既有根跟随、换船释放、应急色恢复和无写盘原生结果复用。

给Claude（提示词已先发聊天）：先另目录补airlock_wash薄灯16×10×≤1cm、≤200三角、原灯位/方向/两槽不变，一次尝试。主项仅staging-p0两件AirlockStair/Lower的UV0与≤1024 BC/ORM首版材质、≤3私有MI；保留38°坡道和全部几何机构碰撞，沿P7/P8色板，不做假踏步/文字/发光条。正常登船视距一组前后图，最多两次，无收益停止。备用同包展开/收起可见面与活动接缝材质边界、绑定回退显存表。源SHA/完整范围见ART-SHIP-C03-boarding-material-main482.json。清重复试渲与临时导出，保留唯一证据/源/冻结包/Unity/存档。

## MAIN481 · 雪鸮舱内照明与P8隔离验收（Codex，2026-11-12）

P11布局371e4956…已收到，16个文件/15条哈希及契约、5件几何、现装绑定、光源/换算源码引用一致。复用作者净空检查；无作者阻断。工程仅新增10盏随C03根运动的舱内光源，沿用K01的物理单位和角色倍率；隔离检查换船释放、应急色恢复、位置与方向，再拍P8通道/驾驶座同机位对照，不改共享灯光或曝光。P7桌面/编辑器MAIN480保持；P8、P11未正式安装，亮度不能由CPU判通过。

给Claude（可直接开工）：主任务为10灯位的薄型实体灯具，最多2网格/合计800三角，单件包络16×10×3cm，现装灰白/深灰材质，无贴图/碰撞/LOD，透光面独立槽。按P11实际安装面给10实例变换和净空，不改光源中心/方向、船壳/屏幕/机构；放不下先报具体缺口。最小交付源/FBX/变换表/两张低成本图。备用为P7 BC/ORM掉漆最小调整：单层6cm、门板底40cm、船体Z<40，正常视距一次对照，其余不动。每项最多两次尝试，无收益即停，清再生临时产物。完整范围/验收/停止条件见ART-SHIP-C03-fixtures-main481.json。N374-01仍随实际UI11。

## MAIN480 · 雪鸮材质实拍续验（Codex，2026-11-12）

P7 外观材质已发布 MAIN480 r1，普通 EXE 5524e3160062…；桌面「逐光：边境航线」与同源编辑器同步。先复用原生几何/法线/UV/槽位验收，再完成隔离两档12张换前换后原图，以及普通客户端两档各2张前斜/后斜整船图，均逐张审阅。灰蓝首尾、浅灰冷藏段与深色动力区有明确收益，货门掉漆偏碎为非阻断观察。只新增11个私有资产并替换bindings中3条mesh path，其余几何/碰撞/机构/灯光/存档规则不变。原图和SHA：Materials480/originals-for-claude.json；回执：ART-SHIP-C03-materials-main480-review.json。

P8未安装：720p通道基线与候选均近黑，不能判断材质收益；三块屏面共享绑定保持。当前C03没有舱内灯布置，不通过调曝光或共享天光掩盖；不重复1080p黑图。P8原图和失败审阅保留。Claude已交P11灯位方案，转MAIN481隔离接入与校准；P9不导入，P10已发布，不重复旧货运/维修/航行测试。

保留三次工具问题证据：隔离首轮隐藏红隼机构在两帧间移动，r1只冻结并恢复静态采样的自有Tick；普通首轮两处审计C++编译错误已修；普通720p采集结束后解析器误要求无后继阶段的finalState，改为核对两张状态完全一致及实际资源/零替换，5个反例拒绝。复用完整720p回执与原图，不重拍；普通EXE未因采集器修正重编，按已有build-reuse规则绑定新工具计划。

程序白名单替换10文件，原快捷方式字节、目标与UserDir参数保持，个人存档未访问。编辑器默认地图NullRHI加载通过，不称图形Play。按计划清理两套已结束构建的重复备份3918文件、978200466字节（约932.88MiB），保留Vessel464同SHA副本、唯一回退、失败证据和热缓存。Unity及冻结作者包不动，分发包仍MAIN300。

给Claude：P7不重包，P8不改纹理。P11已收到，下一步按MAIN481制作薄型实体灯具，备用为P11已提出的门底/门槛最小掉漆调整；提示词已在聊天先给出，具体边界以MAIN481契约为准。N374-01仍随下一次实际UI-11交付。

## MAIN479 · 雪鸮双尾焰普通客户端接入（Codex，2026-11-12）

已完成并发布 MAIN479 r1：桌面普通客户端 EXE 680194f1…，同源编辑器 DLL bf449091…。P10 双喷口 GP008 接入复用 MAIN475 的 24 项原生与 MAIN478 隔离贴合实拍，只补普通客户端独立档 C 启航、真实常规航行出力、Esc 暂停/恢复，720p/1080p 各两张原图已直接审阅。出力随运行时推进状态，停靠关闭；不改共享核心材质、灯光、碰撞、存档或出力规则，无新增贴图。原图及 SHA：Plume479/originals-for-claude.json；回执：ART-SHIP-C03-plume-fit-main479-review.json。

首轮普通客户端默认轨道镜头未容纳尾焰，画面不予通过，原图和 visual-r0-failure.json 保留。r1 仅在采集脚本调用现有滚轮轴八次拉远并保留真实相机碰撞，未改产品相机、藏墙或改灯。现有底部读数仍遮住部分正后视尾焰尖端，不称完整无遮挡；斜后视可见喷口贴合及尾焰长度。独立档用内部输入绑定与加速推进航程，不称人工驾驶。

普通版按 MAIN394 精简计划验收通过，只替换 7 个程序文件，原快捷方式字节、目标和存档参数不变，PlayerData 未访问。编辑器同源模块安装后，NullRHI VerifyPlayEntry 默认地图/模块加载通过（不是图形 Play）。部署和唯一回退见 Plume479/desktop-installation.json、editor-installation.json；同版完整回执在 normal-r1/acceptance-verified.json。原有 MAIN474 备用冷却保货与常规限速功能随本版保留，未重复货运全流程。独立分发包仍 MAIN300。

按逐文件 SHA 计划清理两套已结束构建的重复 host-before 备份，共 3,918 文件、978,200,466 字节（约 932.88 MiB）；相同保留源、唯一程序/模块回退、失败证据和热缓存保留。个人存档、Unity、冻结作者包未改。各阶段均沿用无用户游戏、连续 20 秒 GPU≤15%、普通权限、无窗口及内部输入门禁。

给 Claude：P10 已完成普通客户端验收并安装，无返修、重渲或重包。请只读引用 Plume479/originals-for-claude.json 和 main479-review 回执，冻结包标记不改。下一步由工程验收现有 P7 外观/P8 舱内材质；P9 继续备用留档、不导入。当前无新增作者资源缺口，不制作重复样板；出现实拍证实的问题再另目录最小返修。N374-01 仍随下一次实际 UI-11 交付合并。

## MAIN478 · 恢复MAIN474普通客户端实拍与发布（Codex，2026-11-12）

MAIN474已发布桌面与同源编辑器。复用720p完整回执，仅补1080p三进程/三图：实际C/X、暂停、故障备用保冷与75%常规速度、途中重进、远望交付拒写/原位重试、卸货和结算重进无重复支付通过。普通EXE1130568b…，两档六图中心导航/通知/账本直接审阅通过；侧屏部分出画，不称完整驾驶台可读，固定观察与内部加速模拟不称人工驾驶。实收1830CR、余额2857。acceptance-verified、originals-for-claude、desktop-installation均在Cold474。

程序白名单安装只替换7项，原快捷方式字节/目标/存档参数保持，PlayerData未访问。编辑器候选ab11fd50…已安装，固定NullRHI VerifyPlayEntry默认地图与同源模块检查通过（不是图形Play），原模块回退保留。版本索引已核对桌面/本机/编辑器MAIN474，独立分发包仍MAIN300。原游戏/GPU阻塞在本轮解除。

P10 隔离实拍现已完成两档各3图，双喷口贴合、方向与关闭态通过，未修改共享船壳发光。首轮懒初始化缺失、r2机位被泊位墙遮挡的失败证据保留；r3用真实相机碰撞收臂后完成，未藏墙或改灯。回执 ART-SHIP-C03-plume-fit-main478-review.json，原图 Plume476/r3/originals-for-claude.json。仅为真实泊位光照下固定出力隔离验收，普通航行接入与发布接着做；无作者返修、重渲或重包，P7/P8另待验、P9只留档。

## MAIN477 · MAIN474同源编辑器模块已准备（Codex，2026-11-12）

本轮完成尚缺的正常编辑器候选：Tools/Cold474/editor.py复用既有编辑器宿主，22个差异源（20产品+2审计）与普通MAIN474 sourceHashes完全相同，无P10隔离覆盖或专用原生夹具。117个构建动作、并发3，162.92秒完成；引擎BuildId/源码/候选二进制身份核对通过。已安装MAIN464 DLL仍94adbfb…，桌面EXE与普通MAIN474候选也原样保持。候选及唯一旧源/模块回退留在Cold474/editor和原专用宿主，尚未安装、尚未做编辑器入口运行验证。

补Tools/Cold474/finish.py复用既有普通发布流程，只在人工逐张审图且同版两档六图/完整回执齐全后生成验收绑定；缺失/失败/另一客户端审阅三个反例均被拒绝，无接受或安装副作用。原普通发布计划不改、不重烘焙；MAIN474720p和MAIN475原生结果不重跑。下步只补MAIN4741080p，审图通过后桌面发布，再安装同源编辑器并做固定NullRHI入口检查。

构建结束复核StarRail PID79804仍运行、GPU43.704%，未启动图形客户端，本轮无新实拍。新门禁保存Cold474/editor/gpu-gate.json，MAIN476原门禁样本保留原SHA。P10独立候选已就绪、P7/P8待实拍、P9仅备用，作者无新增返修或制作，不重复派工。无自有常驻任务；当前候选、唯一回退和热缓存有用，额外可清项0；个人档/Unity/作者冻结包未动。回执Cold474/editor/review.json。

## MAIN476 · P10独立实拍客户端已准备（Codex，2026-11-12）

复用MAIN475原生24项结果，Tools/Plume476只在隔离Shipping宿主覆盖已验3源与固定机位审计，编译通过；普通MAIN474源码/EXE未变，旧宿主原样恢复。复用MAIN474 cook，无新资产、无新烘焙。本次共完成154个构建动作，并发限定3，正常完成；输入门禁拒绝测试基线/版本不符，当前源码与原生候选身份核对通过。不重跑货运、维修、换船、暂停或已通过720p。

准备每档三图：斜后关闭/全推力相同机位、正后全推力；真实泊位光照、现装C03几何，固定合成出力与纹理帧，不称实际飞行。机位与输入绑定于testOnly EXE，检测真实渲染相机/曝光、双尾焰和船壳材质/独立档不变。通过两档人工审图前不接入或发布。候选身份、门禁与待拍命令见Plume476/review.json、pending-captures.json。

本轮游戏仍运行，图形项目未开始。桌面/编辑器MAIN464 r3；MAIN474只剩1080p，720p完整回执继续复用；P10待两档，P7/P8待各自实拍，P9继续仅备用。作者没有新增资源工作，沿用MAIN475提示词，无阻断不重包、不重渲；N374-01仍随实际UI11。所有自有构建已结束，临时宿主回退随构建结束清除，热编译缓存与当前候选留用，无额外清理目标；个人档/Unity/冻结包不动。

## MAIN475 · P10尾焰隔离通过，MAIN474完成720p实拍（Codex，2026-11-11）

P10 c5c52ee8…16文件与全部引用源SHA核对，双喷口/三档尺寸独立复算通过，作者17项几何证据复用。Tools/Plume475仅3个源文件隔离适配：实际C03根变换定位两尾焰，跟随停泊高度；独立MID且不碰船壳mat_0003；换船清旧组件并恢复红隼原材质。原生普通地图24项不同断言通过：三档位置/尺寸/方向/强度、零推力/单侧损伤、暂停/终端冻结和恢复、移高/转向、真实换船往返、无碰撞阴影、共享材质及表示检查不写档。首轮验收脚本误用model名而非已拥有实例ID，换船被正确拒绝；只改脚本并只重测换船，其余20项复用，旧失败保留。确认隐藏K01核心仍在C03场景，旧问题不只是“找不到核心”，更可能绑定旧船位置；作者无需改包。回执ART-SHIP-C03-plume-fit-main475-review.json。

随后游戏退出且GPU约5%，复用MAIN474普通SHA1130568b…完成720p三图与三进程验收：实际入座/C离港、故障备用保冷及75%常规段速度、X刹停/C恢复、暂停、重进续航、远望交付拒写/原位重试、货梯卸货、结算重进不重复支付，净收1830CR、余额2857。图已审，中心导航/通知/账本无新增重叠；侧仪表部分出画，不以这三图证明完整驾驶台可读。内部加速模拟和固定采样不称人工驾驶。1080p连续空闲门禁期间StarRail.exe PID79804启动，未启动第二档客户端；GPU随后29.878%。720p完整证据复用，只剩1080p，不重编MAIN474或重跑720p。原图Cold474/terminal/shipping/720，索引originals.json；partial-visual-review.json与pending-captures.json已更新。

桌面/编辑器仍MAIN464 r3，MAIN474尚不发布；P10留隔离，不混进已封包。P7/P8仍待实拍，P9备用不导入。作者P10收口，无新模型/纹理需求，绑定回退备用也已交齐；先验现包，有实拍证实问题再最小返修，不为等待造新任务，N374-01仍留实际UI11。Claude提示词Plume475/claude-prompt.txt。

所有自有测试已退出，宿主源码/二进制恢复，正式MAIN474源与EXE未变。Plan→核路径/SHA→Apply清8个同SHA重复宿主备份262346442字节（约250MiB），原件保留Cold473/native/20261111-231012-667348/host-rollback；失败证据、独立档、唯一回退、作者包/Unity/个人档均保留。cleanup首轮沙箱CIM被拒时未删除，随后普通用户环境完成，不提升Windows管理员权限。

## MAIN474 · 雪鸮备用冷却普通客户端已封包，实拍待空闲（Codex，2026-11-11）

MAIN473已验20文件接入主工程，逐文件旧源保留Cold474/production-before；另加2个审计源文件，仅显式独立验收入口启用。普通Shipping MAIN474封包成功（SHA 1130568bd3f6382c8cb32a0a89832ede77480a4f6b75e1db8d6ac6120a0f761e），编译/烘焙/静态清单通过，宿主恢复。初次启动前沙箱CIM查询被拒，未改宿主；普通用户环境下沿用既有封包器完成，不提升Windows管理员权限。当前产品源逐项等于MAIN473原生20文件候选；复用整趟12U冷链、X/C/暂停、拒写重试/重进、schema22/envelope31迁移和185历史状态结果，12条既有核心失败保留，无新增失败，不称全绿。

实拍脚本Tools/Cold474/capture.py已就绪：同一独立已装12U冷链档经实际C启明离港、主冷却故障、备用接管、常规进近75%位移与速度，X刹停/C恢复及暂停；跨进程续航至远望，实际交付按钮拒写/原位重试与真实货梯卸货，再次重进。每档仅3图（限速进近/恢复导航/到港账本），真实净空入口、不改碰撞，内部加速模拟和固定观察点不称人工驾驶。此路径已编译，尚未实际运行；pending-captures.json记明普通包身份和续验入口。

封包后门禁检测NIKKE PID30160、GPU18.088%，未启动图形客户端，桌面与编辑器仍MAIN464 r3。当前桌面EXE哈希已核对未变，原存档参数保持，PlayerData完全未访问。通过同版六图和跨进程流程后才安装；不用CPU图替代。附两张MAIN473原生数据说明（非实拍），没有新增运行测试。P9仅备用不导入，P7/P8仍等待独立画面，不混入本包。

已按Plan→审路径/SHA→Apply清除1959个完全重复的宿主备份489100233字节（约466MiB），同SHA原件保留Vessel464/normal/host-before。新普通候选、全部独有证据、合成档与唯一回退保留；个人档、Unity、作者冻结包不动，构建与清理均已结束。回执Cold474/review.json。作者继续MAIN473双喷口GP008映射及同包绑定回退，任务没有变化，不重复派工或重包；N374-01仍随实际UI11。

## MAIN473 · P9备用收口、自动常规段限速与尾焰适配（Codex，2026-11-11）

P9 10b9936c…39文件逐项SHA与集合核对，采纳作者结论：整船308像素/0.033%变化，中景1.07%，一次尝试即停止。只作为备用留档，不原生导入、不安装、不提亮或扩磨损；作者26项报告复用，三个标记保持false。回执ART-SHIP-C03-gear-material-main473-review.json。P7/P8原生结果不重验、实拍待空闲GPU。

Tools/Cold473的20文件隔离候选完成CPU原生验收：常规离港/进近与返航路按推进上限比例同步推进位置/速度，充能/量子/退出时长不变，ETA计入限速，冷链继续按真实时间。公开控制器同路程48.72→56.88秒；实际12U冷链航次78.12→84.78秒，量子仍24.20秒，柜温最高6°C、品质100%、净收1830CR、余额1027→2857。X/C刹停再接管、零时间保持、拒写不变/重试、第二进程精确重进通过。未修卸货后仍限速，维修既有通过项不重跑。

routeRate仅非1时进入运动记录，旧15字段保持；首次提交升schema22/envelope31，旧封套逐字节归档。存储历史185状态读写通过；六组现有核心审计无新增失败，货运/运输/矿业原12项失败与Vessel459完全相同，不能称全绿。首轮编译仅验收脚本变量重名已修；存储首轮缺两个合成夹具而提前退出，补夹具后只重跑存储，航次/恢复/核心复用。完整证据Cold473/review.json；所有宿主源码/二进制恢复，正式源未动。

最新只读门禁有client-win64-shipping.exe，GPU42.562%；没有启动图形、没有发布，桌面/编辑器仍MAIN464 r3。待同源普通客户端两档限速/接管/到港代表画面，见pending-captures.json，不能把原生数值当实际游玩或显卡验收。已按Plan→核SHA→Apply删8个完全重复的临时回退文件262346442字节，保留最新完整回退、所有失败/成功报告与合成档。个人档完全未访问，Unity与冻结包不动；全部测试已结束。

已先在聊天给Claude主要任务：C03双喷口复用GP008尾焰映射（现装DrivePlumes330仍按红隼part标签定位），只尺寸/变换建议，不新纹理/粒子/船体；最多两张720p CPU图与两次尝试。备用同包核心槽/原绑定/回退；P0没有独立Engines件，喷口几何在Hull，契约已锁P0/P7 Hull源SHA。完整边界ART-SHIP-C03-plume-fit-main473.json，提示词Cold473/claude-prompt.txt。N374-01仍随实际UI11。

## MAIN472 · P8舱内材质增量验收与起落架材质派工（Codex，2026-11-11）

P8 a940ab58…的35文件与四件原始FBX独立复核通过，仅UV0两数组变化；内衬mat_0003的33面132角点UV逐值一致，继续使用共享MI_mat_0003。四件已隔离原生导入并重开，924/3482/24/24三角、两UV、槽序/法线/零新增碰撞不变；制冷柜的同名槽才用私有MI。三张2048 BC/DX Normal/ORM按sRGB/线性/不翻绿接入UV0，约10.67MiB；渲染顶点5454→6143（+689，UV接缝），源几何不变。旧内衬有一处弱切线，新候选为0；首次检查错把旧占位件也要求有效切线，保留失败，直接复用已存12资产验证重开，未重导。工程回执Vessel472/review.json；原包三个标记不改，无作者返修、重渲或重包。

P7原生证据复用。Shipping夹具首次在空回执对象序列化崩溃，精确代码段符号已定位并修复；随后全场景保护断言失败，三件资源及私有槽已加载。compare-r3诊断因TCHAR标签类型编译失败，r4显式FString后编译通过；NullRHI原样客户端在外缘资源初始化处停止，未进入材质保护诊断，不算通过、不重复同一路线。保留全部失败与r4诊断二进制，GPU空闲后先获取具体组件差异，再做同机位实拍。此工程夹具问题不转给作者盲改资源。

最新门禁：yuanshen.exe运行、GPU约69.5%，未启动新图形测试。P8私有资源已完成无图形cook，待拍仅通道看制冷柜与驾驶座前视，各720p/1080p前后共8图，保留实际舱灯与屏幕；P7/P8均未正式安装。桌面/编辑器仍MAIN464 r3，冷却限速MAIN470仍隔离。只清理已定位崩溃的辅助符号EXE/PDB/MAP三文件798002655字节，原失败客户端、崩溃、精确符号结论、源码与回退保留；个人档完全未访问，Unity和冻结包不动。

已先给Claude完整提示词：仅P1三条腿Outer/Inner/Pad九件，UV0和一套≤1024 PBR、≤4私有MI、≤4MiB；机构/轮廓/舱门/碰撞不动。整船与一处主起落架中景共两组720p前后图，最多两次尝试，无正常视距收益即停。备用同包绑定、回退、隐蔽区和显存表。源SHA与边界见ART-SHIP-C03-gear-material-main472.json；另建p9源/候选目录，P7/P8保持冻结。N374-01留下一次实际UI11，不单独出包。

## MAIN471 · P7外表材质验收与舱内材质派工（Codex，2026-11-11）

P7 candidate-p7-exterior-material（e8c6a4ea…，3d16fc10）已收到。独立逐文件清单与原始FBX节点复核通过：三件各仅UVMap的UV/UVIndex变化，其余节点、几何、法线、UV1、槽位和变换不变；三张2048贴图可解码，现装回退资产SHA符合。作者18项报告复用，不重复渲染或完整旧机构检查。CPU回执Vessel471/cpu.json；原生导入与实际光照待验，三个标记仍false，两次作者尝试已结束，无新增盲调或重包。

已先在聊天给出Claude完整提示词：主要阶段仅P0甲板、制冷柜A/B和P5内衬的首版舱内材质，UV0与一套≤2048 PBR、≤4私有MI、≤16MiB；几何/法线/UV1/槽序/三屏/机构/碰撞不动。地板、内衬和设备按用途分层，禁止假开口/假按钮/文字/发光条。只需两组720p正常视距前后图，最多两次尝试。备用同包绑定回退、覆盖与屏面保护表。完整源SHA与边界见ART-SHIP-C03-interior-material-main471.json。源和候选各用p8新目录，P7冻结不动。N374-01仍留实际UI11。

工程继续MAIN470自动常规段限速缺口，量子时长不变；已发布桌面与编辑器仍MAIN464 r3，不把隔离冷却候选或P7当已安装。个人档、Unity、作者源和冻结包保留。

## MAIN470 · 备用冷却限速候选与雪鸮桌面发布（Codex，2026-11-11）

用户选择“备用冷却保货，故障时限速”。隔离候选以正常上限75%执行：当地手动180→135m/s；正式追逐空载150→112.5、满载120→90m/s，更低的既有损伤限制优先。卸货后未修故障仍限速，实际复测拒写保持135、成功一次恢复180，第二进程重进一致。MAIN469存储/生命周期与旧核心差异证据复用，不重复跑；历史12项核心失败仍在，不写全绿。

实际12U冷链航次品质100%、柜温最高6°C、净收1830CR、量子24.20秒。但自动曲线未读取推进上限，总航时仍78.12秒；这是真实未完成项，下一步补自动导航适配，不能仅凭仪表135宣称整条航线已减速。17文件留Tools/Cold470/candidate，未安装。首轮格式字符串编译错已修；追逐夹具曾禁用必需Incoming.Enabled并未等满载加速完成，原失败保留，改为已结束的无伤来弹状态后只续测两条追逐与未执行航次；手动/维修成功结果按SHA复用。回执Cold470/review.json。

MAIN464普通r3已发布到桌面和编辑器，客户端SHA ec4b1029abc65ee99804660c303fdbe3d9e477f94bbac27fdb3f4e5854b84e01。720p/1080p普通客户端实际备件领用、只读、拒写重试、货运/航行及二进程恢复通过，12张原图逐张审阅：修正备件柜误报不可操作，C03停靠卡上移避开主仪表。只补受影响画面，未重导39件模型。构建后捕获器只新增r3身份登记，使用现有capture-only build-reuse核验，不改旧回执、不重cook。原图Vessel464/originals-for-claude.json；安装回执Vessel464/desktop-installation.json、editor-installation.json。编辑器同源编译、默认地图无窗口加载通过。原快捷方式及存档参数不变，个人档完全未访问；Unity与冻结包保留。分发仍MAIN300，冷却限速候选不在本次发布中。

Claude继续已派MAIN465外表材质完整阶段与同包绑定/替换/回退表；没有新交付，无新增返修或重渲重包，不重复派活。N374-01仍随实际UI11。

## MAIN469 · 冷却故障跨航次与交付后维修（Codex，2026-11-11，隔离候选）

C468-01已在隔离候选修复：新订单/新合同/自由启航保留未修冷却故障与维修步骤；结算后可使用原有泵芯购买、领取、更换、复测。实际独立档2857→2737CR仅购买一枚泵芯120CR，更换无二次扣款，旧BR-007结算单1830CR逐字段不变。更换后未复测时换订单保留原安装流水；复测成功才恢复，未修仍被现有换船守卫拒绝，修后换红隼与第二进程重进通过。

跨序号仅新增可选voyage.cooling_serial，首次携带为schema21/envelope30，精确保留旧v29字节归档；拒写不迁移、不丢故障或备件。原生存储185份历史状态往返和现有保护/恢复检查通过。六组核心重跑没有新增失败，原有12项失败完整保留，不能称完整回归全绿。

失败分开留证：首轮验收标签const TCHAR*误转bool造成编译失败；第二轮14项核心路径已过，换船合成泊位缺scene_context，修夹具后仅续测剩余项；保存检查缺宿主只读历史夹具退出4，补现有夹具后仅续测存储。没有放宽断言、改原始失败报告或重复已验长航线。回执Cold469/review.json按SHA合并独立证据。

用户已明确选择“备用冷却保货，故障时限速”，替代此前造价/限速待选；下一工程接实际速度上限与修后恢复，不拉长量子时长。当前13文件仍在Tools/Cold469/candidate，正式源码与普通MAIN464 r2未改。宿主已恢复，清理16个同SHA重复备份释放524692884字节；唯一回退、独立档、失败证据与作者源保留。图形门禁末次无用户游戏、GPU约8%，MAIN464普通客户端正在另行验收，不能提前写发布通过。Claude继续MAIN465外观材质，无新增返修或重包。

## MAIN468 · 雪鸮完整冷链航次对照（Codex，2026-11-11）

复用MAIN467六文件隔离候选，完成两份有效独立档的真实接单→12U装货→启明至远望快速量子导航→交付→卸货→退出重进；雪鸮货运使用已验正式bindings路径，未重跑机构和旧维修检查。两船航行78.12秒、其中量子巡航24.20秒，泵故障约18.90秒触发，均未手动维修。雪鸮最高6°C、满隔热冷链红隼最高6.4048°C，均品质100%、实际净收1830CR；雪鸮1027→2857，红隼4100→5930。各按自身有效档作差，不把不同起始余额当收益差。这条短途没有证明雪鸮增收，也不据此改量子时长、费率或冻结造价。

新增工程缺口C468-01：到港前可诊断；结算重进后故障仍在但Allowed不允许维修；真实“查看新订单”经Fresh将未修故障清除。两船均如此，是当前按航次保存冷链状态的边界；不得宣称已实现跨航次双机损管。正式接入备用专长前应明确按船保留故障与维修出口，未修不能靠换订单消失。C468-02：需用真实航时确定经营收益与代价，用户限速/造价选择仍待回复。本轮只记录，不改正式源码、存档格式或普通r2。

原生回执20261111-202852-550468/native.json、journey.json；完整复核通过不等于玩法角色或GPU通过。宿主与生产源码已恢复，零原生窗口/输入/端点；测试已结束。清理4个同SHA重复宿主备份释放131173221字节，保留唯一回退、全部有效/失败证据、独立档和作者源。Discovery仍运行，最后GPU约92.1%，未启动图形或安装；桌面/编辑器仍MAIN448，MAIN464 r2继续等待空闲。两张图为本轮原生数据说明，不是游戏实拍。

Claude继续MAIN465雪鸮外观材质和同包绑定回退表；P7尚未交，不追加新包、返修或重新出图任务，N374-01仍留实际UI11。完整任务在Vessel465/claude-prompt.txt及main465契约。

## MAIN467 · 雪鸮备用冷却隔离候选（Codex，2026-11-11）

隔离候选已完成原生验证，未改正式源码、普通r2、桌面或编辑器。按现有C03船型及未修复故障派生备用冷却，不新增存档字段；主系统出故障自动接管，不消耗原90秒应急预算。相同12U冷链合同故障后180秒：柜温6°C、品质100%，仍可诊断/隔离/领自备泵芯/更换/复测。既有K01对照与MAIN466原始温控/合同结果一致。热货降温但品质不恢复；风机复位和停靠供冷出口通过。这里只是现有单故障模型，不是双系统同时损坏，也不是完整航次收益。

HUD与设备投影显示备用冷却，不再预报不存在的升温货损；真正超温仍报警。自备泵芯购买后余额907CR，更换拒写保留钱/件/故障/磁盘，退出重进仍需原动作；成功重试只装一次、无二次扣款，复测后恢复主冷却并回4°C。保留原维修动作与故障，不把保冷视为已修好。

限速/造价取舍仍待用户回复，候选留Tools/Cold467/candidate，正式接入/实际航次/GPU未执行。MAIN464 r2继续排队，桌面与编辑器仍MAIN448；图形门禁见Cold467/gpu-gate.json。Claude继续MAIN465外观材质、同包绑定与回退表，无作者返修或重复出图。N374-01仍留实际UI11。

回执Cold467/review.json、validation.json引用22条原生成功断言与3条定向补验，原始结果20261111-201155-876100/result.json。最初把随机输入98当成泵故障，实为风机，改回99；第二次热货警示被未报告收梯的ramp优先级覆盖，仅补既有TickNavigation(0,true)遥测后复验这一项，原失败回执保留false，未改产品覆盖也未放宽断言。宿主及源码哈希恢复、无窗口/输入/端点，测试已结束。两张图为本轮原生数据说明，不是游戏实拍。清理仅同SHA重复宿主备份，释放393519663.0字节，唯一回退、独立档、失败/成功证据和作者源均保留。

## MAIN466 · 雪鸮冷链角色原生对照（Codex，2026-11-11，工程实验）

MAIN464普通r2仍待图形：当前用户Discovery运行、GPU约90%，未启动客户端、未重新封包。桌面/编辑器仍MAIN448；已生成的r2与39件已验资源保持，空闲后复用。Claude继续MAIN465外观材质和同包绑定回退表，无新返修、无新出图任务，不重开活动踏板。

只在现有隔离NullRHI宿主补雪鸮经营差异证据：以有效独立档取得C03、原红隼（货舱Mk1）和实际购买满隔热/满货舱的冷链红隼；温控实验统一12U冷藏合同、4°C、泵故障、0.05秒步长，比较不处理/立即保冷/30秒后保冷。当前C03与原红隼相同操作下温控完全一致，22.25秒开始货损；满隔热冷链红隼为100.05秒。90秒不处理时，C03品质66.9%、预计净收1346CR，冷链红隼100%、1830CR。此处为现装温控/合同公式的等暴露实验，不是实际航线时间、已到账收入或平均利润，未运行完整航次/画面，也未改变产品规则。

现有应急保冷只有90秒，自动点亮它不能冒充新船持续双机冗余；180秒样本中开启时机还影响预算分配。下一玩法方向为独立备用冷却保障与明确代价，已向用户询问“故障限速”或“代价只在造价”，未冻结数值；先完成当前可玩雪鸮发布。首次实验因夹具未打开既有VesselCandidate而正确拒绝换船，补开该测试入口后增量编译11.88秒并完成对照，不改守卫、不重跑旧核心。

回执Cold466/review.json，原始结果native/20261111-195253-483612/comparison.json；两张附图为原生数据CPU说明，不是游戏实拍。源哈希不变、宿主恢复、无窗口/输入/端点/GPU，独立测试结束；已清262346442字节同SHA重复备份，原始回退、失败证据、有效原始结果均留存，个人档/Unity/作者冻结包未动。N374-01仍随实际UI11。

## MAIN465 · 雪鸮首版外观材质（Codex派工，2026-11-11）

用户要求给Claude安排可开工工作，完整提示词已先在聊天给出。主要阶段为v2.1身份的整船外表材质：仅P4的Hull与P0前后货门，灰蓝前后段/浅色冷藏中段/深底部散热/少量裸金属，以涂层尺度和粗糙度改善大块灰白面。只允许UV0、原四槽范围内材质分配、必要切线和一套最多2048 BC/DirectX Normal/ORM，几何/法线/UV1/槽名顺序/风挡/机构不变，最多四个雪鸮私有MI，禁止改共享MI。内饰、玻璃、起落架、货梯、38°坡道全部保留，不再做活动踏板。

另目录candidate-p7-exterior-material；备用同包绑定/替换/回退与内存估算，无新模型。最多两次尝试、4张720p同机位同曝光CPU对照、零长片，后台四线程20%CPU；没有正常整船收益即停，清理自有失败渲染与可再生产物，源/有效证据/冻结包保留。三个作者验证标记仍false。契约Docs/ArtContracts/ART-SHIP-C03-exterior-material-main465.json锁定3源FBX及当前原生目标；提示词Vessel465/claude-prompt.txt。N374-01留实际UI11。

工程继续MAIN464发布：r2只修审计重复挂接角色、未切离F2与仪表刷新；普通包SHA dffe9fc4…已编译。720p在连续空闲门禁期间检测到用户游戏，客户端未启动；原失败证据与旧版保留，待空闲后复用r2。编辑器r2亦已编译完成、未安装；按清单清理1959个同SHA重复构建备份，释放489100233字节（约466MiB），原始回退、两包与全部独有证据保留，当前无自有在途测试。此派工不表示新外观已安装，桌面/编辑器仍MAIN448。

## MAIN464 · 雪鸮备件领用与舱内导览（Codex，2026-11-11，隔离原生通过）

在MAIN463候选上补现有封闭备件柜的屏幕操作：E打开、原数字键领用/归还抢修包，显示本船柜内和随身库存。直接调用已验MoveRepairKit，不新增扣费、库存规则或存档字段；没有把抢修包藏进实心柜体，也没有新增开柜/取物动画。拒写原位重试、陈旧领用不重复、归还、只读守卫及真实E视线通过。原始测试档造船后港口配件为0，正确拒绝购买；改用已验MAIN459有库存独立档。过近站位改为MAIN463已验的终端接近点，未为夹具改交互距离。

同一独立雪鸮档购1件137CR（1027→890），柜面领件后到真实诊断工位，数字操作隔离右推进、接应急旁路，完工消耗1件且不再扣款；右侧由2/3恢复5/6（显示83%），临修损伤仍留港修。拒写不改内存/文件；跨进程重进精确恢复。伤情为独立合成输入，不声称新验证了实际战斗命中。旧造船/换船/货运/机器人回执复用，共享核心12条已知历史失败不重跑、不改为全绿。

M地图改用C03四个实际货位、驾驶位、登船口和三处已装工位，世界位置转本船坐标，随地点高度改变仍对齐，不显示红隼生活区。新增普通Content/Vessels/C03/bindings.json加载入口；最后一次原生运行不再由审计赋值船型绑定，实际读取同一内容文件成功。39个已验原生网格的定向装配清单为Vessel464/ordinary-assets.json，不重新导入作者FBX。

主工程已接入MAIN459–464已验源码，并暂存39件原生资源及船型绑定；逐文件回退保留。Shipping MAIN464普通包已成功（SHA 2f2e0f9b51c894e704f687043e159b0eaa67baa3649e9360943c94f7f4c91e1b），封包宿主恢复。同源码的编辑器模块已在独立宿主编译成功（editor/build-status.json），尚未安装；已安装编辑器二进制与MAIN448逐文件相同。资源存在且绑定就绪才启用C03候选，不将静态Playable=false误当已发布。封包前白名单漏Wayfarer目录层，cook启动前已拦截并修正；原失败锁和计划保留。

普通客户端已在GPU空闲后启动，首轮因沙箱无法枚举窗口停止；默认桌面普通权限可正常监测，安全门禁未关闭。随后720p实跑发现审计每帧AttachPlayer触发C03出生定位、把入座改回外视，且关闭Panel未切离F2。只改审计为首次挂接、显式F1和正常视图/仪表刷新；旧失败包与3张错位原图保留。MAIN464 r2普通包与编辑器模块均编译完成（SHA dffe9fc4…，editor-r2）；产品逻辑与39件资源不变。720p在持续空闲门禁中检测到discovery.exe，客户端未启动；最新GPU78.358%，不重试抢占。空闲后复用r2，只复测受影响流程；两档真实画面、跨进程恢复通过后才更新桌面/编辑器。用户存档、Unity和冻结包未动。

CPU后续核对：现行雪鸮32U与满货舱通用红隼相同，且尚无冷链冗余（默认故障升温0.18°C/s；满隔热冷链红隼0.04°C/s、28U）。已将此列为新船后续玩法缺口，不能把船体/换船验收写成专精收益完成；40U/4000CR/四段仍为试用配方。只读出处见Vessel464/role-readiness.json；本次未改玩法或重新编译。当前先完成普通464的实际客户端验收，再做一项冷链优势与代价的同输入经营对照，不提前开下一船或跨星系制作。

用户最新决定覆盖 MAIN461/462：选择 D，保留现有38°坡道，活动踏板主项及踏板碰撞/通行表备用项关闭，不做r1。沿用staging-p0两件梯和airlock_stair及原坡道碰撞，不加新时序。P4/P5旧踏步可行性推算撤回，风挡/内衬验收不受影响；P6实测的抽屉重叠与0.67cm外皮间隙仅保留工程观察。MAIN461实际行走已通过，不能由此推断机构无内部交叠；只有原生/实拍证实通行或可见机构问题才派最小修复。无新作者制作任务、不重包。现行决定见ART-SHIP-C03-boarding-main464-decision.json；旧契约为历史，不再执行。 N374-01留实际UI11。回执Vessel464/review.json与services-main464-review。测试进程已结束，原生与封包宿主恢复；编辑器独立宿主保留已编译候选，未安装。已清理同SHA重复构建回退，唯一恢复件、源码、独立档、失败证据均保留；个人档未访问、Unity/冻结包不动。

## MAIN463 · 雪鸮船坞入口与舱内服务（Codex，2026-11-11，隔离原生通过）

Tools/Vessel463在MAIN462实际船型组合上接F2船坞“维修／建造／船队”，直接使用已验造船和换船事务，不另算材料、费用或工期。真实Slate按钮回调通过接收飞船、查看船队、确认换船、取消与只读原因；实际独立档锁文件拒写时保留报价、原船及钱货，重试只提交一次，长按Enter和旧确认不重复。正常Runtime换上C03实体，另一进程恢复同一船型与存档。补料/开工复用已验原生规则，只测新增面板拒写重试、搬运车守卫和四段工期显示，不重跑整趟经济循环。

接入三处C03实体服务：作者两制冷柜54×27cm屏分别用诊断台／泵组界面，现有封闭备件柜前面挂60×30cm设备屏，不假造开口或新道具。E实际射线、可达距离、远处禁用、旧红隼幽灵入口不出现通过。工位与在船范围为临时船型数据，随地点高度基准更新；切回红隼恢复原工位，切回雪鸮只注册三处。新发现拥有泵芯库存的空柜在靠港时被旧提示写成“1件、免费领用”，已让设备呈现读取实际库存0件；不改领用/维修/费用规则。

机器人通过原雇佣入口生成，现有作业执行器改读当前船型诊断工位。最终390帧×0.05s到达(-330,226.8,68.58)cm，目标地面68.5cm、原贴地偏移0.08cm，无瞬移，无授权不推进维修。首轮宿主未推进世界帧，机器人停在途中；补正常世界Tick后同一产品源码到岗通过，只重跑该分支。三处服务与切船证据按最终源码完全相同复用。早期编译类型/格式、NullRHI缺Slate初始化、内部雇佣命令名问题均已修，失败记录保留。

本轮仍为完整地图原生无图形验收；尚未完成雪鸮抢修包实体领用、完整维修链、船型舱内地图和普通客户端画面。C03 Playable=false；桌面/编辑器仍MAIN448，没有安装审计DLL或改个人档。一次只读采样无玩家、GPU约3.6%，未做连续20秒图形门禁或新实拍；本轮两张附图为原生数据说明图。回执Vessel463/review.json及shipyard-main463-review，不以CPU通过代替发布。

Claude仍按MAIN462做登船梯活动踏步r1：顶平台仅向气闸内允许3cm，外轮廓/枢轴/下段行程不动，≤2200新增面/0贴图/2CPU图/2次尝试；备用同包踏面碰撞与通行表。目录未见r1冻结件，不把旧停止报告当新成品；无新返修和重复派工，风挡/屏/货梯不重包。N374-01留实际UI11。所有测试结束、宿主恢复、零窗口/端点/键鼠；个人档未访问、Unity与作者冻结包不动。按计划清918,212,547字节同SHA重复构建备份，唯一回退与全部独有证据保留。

## MAIN462 · 雪鸮完整地图船型装配（Codex，2026-11-11，隔离原生通过）

Tools/Vessel462候选已接真实WayfarerPlay的Runtime::Initialize及停靠换船：提交前准备船体、四货位模型、货梯、三仪表和座位；写盘失败保留当前船及原档，重试成功才切换。红隼原Actor/碰撞与货位能恢复，不复制钱包或物资。完整地图实测雪鸮→红隼→雪鸮余额均1027CR；真实买1U净水后988CR，搬运车完成货梯装入/归位，独立进程重开货物与船型一致。复用MAIN459已验事务/迁移/核心，不重复旧UI与逐面检查；其12项历史核心失败仍保留，未称完整核心全绿。

修复真实组合问题：玩家世界坐标只在cargo Tick内换算为船内坐标，地面上人在高处搬运车下方不再误挡；实际路线中仍阻挡，移开恢复，世界Feet随后恢复。机器人通过正常雇佣入口出生于原停放台，21骨原件复用。早期验收误把停放台当甲板，漏掉2cm台面：实际轮底70.58cm正确；更正为严格基准后通过，非模型返修。

再走启明→青禾地表：关梯/起飞、量子、暂停恢复、自动落坪、重新开梯及退出重进通过。发现原机库基准使地表离地4cm，改为地点切换时船体/玩家/同一机器人/缓存地面统一平移，落坪余量2cm；不重置机器人、不将参考系位移算轮速。初始根Z98.5→96.499988，船员预留80CR后余额947；与净水装货验收是不同独立档，不混账。保存格式/经济核心和货运算法未再改，只有受影响分支复测。

收到P6停止报告7334d5d5…12文件：上段为曲面门板，原平面斜梯假设撤回；作者两次尝试按约停止，无FBX。已先在聊天给完整MAIN462提示词：选择A，顶平台收起仅允许向气闸内多3cm，外蒙皮/轮廓/两个枢轴/下段行程不动；做活动踏板与必要支承，踢面≤20cm、有效踏面≥25cm，旧梯先展、踏板后展，支持停止反向；≤2200新增面、0贴图、最多2CPU图/2尝试。备用同包真实踏面碰撞盒与通行表。另目录candidate-p6-boarding-treads-r1，旧坡道暂用，不阻塞本轮；N374-01留实际UI11。

本轮是完整地图无图形组合验收，不是普通客户端实玩或发布。C03 Playable=false，正式源码/桌面/编辑器仍MAIN448；尚需船型物理维修/备件及正常选船入口、普通客户端资源绑定和同版720p/1080p画面。GPU只有一次低负载采样，未执行20秒门禁或新实拍，不以忙碌作为未拍原因。两张附图为原生数据CPU说明图。回执Vessel462/review.json及runtime-main462-review；宿主全恢复、无后台测试，零窗口/端点/键鼠，个人档未访问，Unity/冻结包不动。按已核对清单清1,049,385,768字节同SHA重复构建备份，保留有效回退和全部失败证据。

## MAIN461 · 雪鸮登船与驾驶座交互（Codex，2026-11-11，隔离原生通过）

复用MAIN460风挡/仪表和MAIN453–459几何、装卸、机器人与换船事务，只补实际AWayfarerCharacter的船型座位坐标与Runtime E目标。真实角色从地面经现有登船斜板、内门、七级台阶走到座椅侧方；看向且可达才入座，眼位为(842,0,220)+泊位偏移。外视返回保持入座，暂停不交互；原站位被占用时不离座，移开后恢复。座位及返回点随船型坐标，红隼原眼位保留。屏幕和工作台布局不变，不显示仍未绑定的红隼旧物理终端。无存档写入/状态变更。

实测外视坐标暴露镜头被自身船壳拉进船内；修正相机查询只忽略本船，平滑/原相机均恢复3100cm外视距离，外部障碍仍缩短镜臂，回座眼位不变。只补相机分支，反向该一行后的候选SHA与先前登船证据完全一致，其余不重跑。两次夹具失败保留：无本地玩家的控制器不推进移动；红隼回归误放在雪鸮碰撞内。分别修测试入口和只测红隼的空场景后通过，未为此改游戏移动规则。

P5内侧收边7ae54f2d…22文件已逐文件核对，只导入并重开Interior一件3482面、四槽/两UV/法线绕序通过，位置差0.000128949cm、法线0.330668°。接受X984–990内侧前端6cm收边为局部闭合；不改变船壳轮廓。作者CPU对照已审，收益局限窗框内侧，未重复射线整套；README的26/206是新内壁遮挡数，净新增遮挡按visibility.json为6/33，不要求重包。GPU接缝、玻璃及仪表字体仍待完整客户端。

已先在聊天给Claude完整下一任务并落boarding-treads-main461契约：11块活动踏板及必要框架，旧梯先展开、踏板后展开，收回反序；独立踏板0..1且支持停止/反向，保留旧端点和闭合轮廓。≤1800新增面/0贴图/2CPU图/2次尝试；备用同包真实踏面简单盒和通行表，不用隐藏斜坡、不扩扶手等精修。P4/P5保持冻结，N374-01留实际UI11。

范围是实际玩家类在原生组合场景中操作，不是完整客户端已能选船。正式源码、桌面/编辑器仍448，C03 Playable=false。下一工程为启动/换船时船型Actor、装卸/机器人/港口的完整装配及同版实拍，不再重复独立模块检查。回执Vessel461/review.json与player-main461-review；所有宿主恢复、零窗口/端点/OS输入，不访问个人档，Unity/冻结包保持，重复回退按SHA清理，唯一回退与失败证据保留。

## MAIN460 · 雪鸮驾驶仪表与风挡（Codex，2026-11-11，隔离原生通过）

复用MAIN459换船事务和MAIN455–458机构/路径/机器人/港口，不重跑。Tools/Vessel460将已验候选组合，三块现有Slate仪表按p3-r1的安装面接入，沿现有10Hz飞行读数与按变化刷新；货运屏和清单从固定五格改为真实船型货位，雪鸮四个8U，红隼五格及原升级条件不变。当前仍隔离候选，未接完整客户端的选船/实际登船；C03 Playable保持false。

单件p3-r1内饰原生导入/重开通过，随后收到MAIN459风挡p4（63935691…23文件）；同轮只新增导入Hull/Interior两件，材质槽、两UV、法线和绕序通过，位置最大差0.000152588cm、法线0.365721°。冻结包与作者标记不改。旧p3导入用作风挡前原生基线，没有重复出图或重验旧机构。

原生LOD0双面射线每朝向240×135，与作者逐数一致：正视玻璃14262条、通透14158（99.27%）；左右各14793条、通透12870（87.00%）；原件通透0。保留仪表/窗框遮挡，不靠背面剔除。三块屏各9点未被船体挡住，原生位置/法向/上向及随船变换通过；正视主屏下沿仅0.250745cm，GPU字体、实际视口余量及开口边缘光照仍待验。

实际CabinPresentation组件验证目的地更新、10Hz航速节拍、暂停/保存失败隐藏动态读数、四货位装卸/受阻/最后归位。输入为MAIN459有效独立档，加不提交的8U显示清单与飞行遥测；这是表现验证，不宣称新跑了实际贸易航次。写盘0，游戏状态前后不变，红隼五格回归通过。渲染Widget的像素与键鼠未验；零GPU/窗口/端点，全部宿主已恢复。个人档未访问，Unity/冻结包/生产源保持，桌面和编辑器仍448。

暂无作者阻断返修。Claude下一阶段提示词已先在聊天给出并写入window-liner-main460契约：主要X925–984可见内侧收边（只Interior，≤400新增面、0贴图、2图/2次尝试；不可见则不制）；备用12级活动踏板机构可行性，仅尺寸/驱动/收纳，不建正式网格、不改碰撞。固定踏步不能放入原包络，当前不装。N374-01留实际UI11。

回执Vessel460/review.json与ART-SHIP-C03-cockpit-main460-review.json。两张CPU原生数据说明图非实拍；清理同SHA重复构建备份，唯一回退与本轮资源/证据保留。下一工程为完整客户端船型组件/登船交互组合，再做同版画面验证，不继续重复已通过的货梯和换船事务。

## MAIN459 · 雪鸮停靠换船与船况归属（Codex，2026-11-11，隔离事务通过）

复用MAIN450造船、MAIN455–458机构/港口/机器人结果，不重验旧资产。Tools/Vessel459候选接停靠空舱、同港自有船切换；委托/装卸/维修/已领备件时拒绝。升级与专长按账本切船区间归属，备件和推进损伤留在原船；钱包、地区与雇佣仍属玩家。首次成功才schema20/envelope29，旧文件逐字节留档。C03仍Playable=false，改装/组件装配关闭，32U只沿四货位物理容量。

原生独立档通过：换船只提交一次，拒写确实到达写入器且状态/原文件不变；重试、换回、跨进程重开恢复升级/备件/损伤；过期报价、并发写入、伪造与未来规则受保护。新进程以C03状态完成原航行、接单/装货/交付/结算后换回K01。此处是运行时状态与事务，不含C03模型换装/实际登船/驾驶画面。原船28U、抢修包1/泵芯1、右推67%；雪鸮32U、初始备件0、右推100%。换船前后1027CR，雪鸮单独买包后890CR，不借换船修船或复制物资。

修复新船空库存缺少泵芯柜字段、与旧航次库存模式不一致的问题：新船明确初始化0件，旧船按原值停存。初期夹具资金/港存不足，以及直接改opening被账本拒绝的失败保留；最终用实际一趟货运赚取1130CR，远望购件并运2U回启明售出准备库存，未改正式价格、补货或存档校验。旧宿主生成头/目标文件混用导致的两次编译失败已修，后续同源编译复用。

本轮换船专项、跨进程与存档核心通过；完整原生回归仍为MAIN450相同12项历史失败、无新增，不能写成完整核心全绿。回执Vessel459/review.json与ART-SHIP-C03-handover-main459-review.json。正式源码未改，桌面/编辑器仍448，C03未可玩；下一步为实际船型Actor/仪表/路径组合及普通客户端验证，保留现有可用入口。

Claude的candidate-p3-cockpit-r1（c40711ef…21文件）20条SHA与43复用件通过；主屏X928工程候选投影下沿仅0.25cm，720约2.39px/1080约3.59px，字体与原生视口待验，不改作者标记。新完整提示词已先在聊天给出：MAIN459风挡真实开口，限制在现有玻璃背后Hull/Interior并补内壁，保留玻璃/窗柱/轮廓/屏；≤800新增面、0贴图、最多2CPU图/2次尝试。备用只做登船梯踏步尺寸与干涉可行性，不建模不改碰撞；同包交付。见Vessel459/claude-prompt.txt及windshield-main459契约，不重复派工。

两张附图为原生数据CPU说明图、非游戏实拍。所有测试结束并恢复宿主；无GPU/窗口/键鼠/端点，个人存档未访问，Unity与冻结包保持。已清理918212547字节同SHA构建备份，唯一回退与全部失败证据保留。

## MAIN458 · 雪鸮机器人检修接触适配（Codex，2026-11-11，隔离原生通过）

MAIN457货梯/港口通过结果复用，不重验。Tools/Vessel458候选把红隼固定检修动作入口拆成按工位传入站位/接触点/朝向的AdvanceAtService；红隼原坐标不变。到岗未授权只观察；受阻、接手或换目标先收臂，再让位/返回，暂停和只读/保存失败冻结；既有调用方移除重复让行，统一入口每Tick只推进一次。到位容差0.05cm，归位沿MAIN456的0.25cm。不写维修进度、不授权材料或自行完成工单。

两制冷柜按作者r1站位Y226.8、Yaw90原生走到/对准，原21骨工作动作直接复用。两个探头到面板均0.199992cm，本地动作见证点最大差0.000020738cm；原生站位Z−29.92来自现装地面贴合偏置。不要把作者几何探头与工程见证点的不同X/Z当成穿插：它们是同一探头的不同取点，面法向间隙一致。

完整1653帧两工位流程：无授权不伸臂、障碍阻止作业、暂停冻结、接手先收臂不移动、返回原泊位收起通过，驻站动作中原生蒙皮移动顶点对附近舱内可见面穿越0、写盘0、存档数据不变。不是完整正式维修工单/任意三角体连续证明或GPU实拍；作者全网格扫掠按身份复用。

测试时序修正只补阻挡移除分支：原脚本把首帧Blocked误当已开始Releasing，并用固定一秒判断动作；改为等真实收臂/重新到位后授权，再检半伸臂暂停，定向通过，其余两工位已过路径不重跑。先前TCHAR/char取键编译错误留记录。最终只改旧推进调用方去掉重复Yield，精确反向该两行可恢复原生输入SHA；共享工位函数不变，编译通过，不重跑整个工单。

Claude任务保持MAIN457：三驾驶屏安装面/必要支架，备用两制冷柜检修屏挂点。发现source-p3-cockpit和work-p3，未见冻结候选，不当交齐、无需重复派工或新提示词。两柜现有动作无作者返修。

回执Vessel458/review.json；两张CPU数据图非游戏实拍。所有宿主恢复、无后台测试、零窗口/端点，不使用GPU/键鼠、未访问个人档；Unity/冻结包/正式源保持。清理524692884字节同SHA重复构建备份，唯一回退/证据保留。桌面/编辑器仍448。下一工程推进安全换船/运行时船型选择与仪表接入，再做完整客户端验收；不继续打磨已经通过的接触动作。

## MAIN457 · 雪鸮港口停泊基准与净空（Codex，2026-11-11，隔离原生通过）

现装港口不挪地面，新增隔离WayfarerVesselBerth按C03部署基准Z−260求停泊偏移，保留2cm地面余量。3机库393接触件、外港105接触件及5港坪现装盒进入原生查询；机库地面实测−163.50，船原点偏移+98.50cm。闭门阻挡、开门后双端各120m进出通过；五港坪起降及25m高处逐度转向通过，门梯/货梯50位置展开无阻挡。港坪地面只测现行允许范围−185/−165两端，不冒称已读取正式航次实际高度。

作者滑架r1（1df26bc3…24文件）已到，仅一件180面导入Inspection457/C03Carriage并重开；两UV/原槽/法线通过，位置差0.000091553cm。开口槽改成20个真实实体凸盒，360格占用与原FBX射线一致，原桥板不动。101位置支承非固定件交叠0，旧实心梁t=.75阳性236处；门槛/内衬局部扫掠0。E456-01/02关闭。顶板0.18cm接受工程灰模，不称承载计算或最终观感通过；0.05cm装配缝沿MAIN456。

8支承原件复用原生导入，只由cargo_lift t驱动实际父子组件。完整8U装卸3673帧：受阻冻结/恢复、入库后等归位、全部收妥通过，实际车货对场景采样交叠0，轮底差最大0.031442cm、铰点差0.001148cm。测试误把自营货预期到第一位，已按现装后部优先规则更正到末位并额外核BayVisible，仅补1651帧装入段；卸出成功证据不重复。原四货位路径仍复用MAIN455。

检查工具问题如实留证：首轮旋转包围盒空角/门接触数量/高空瞬转假设不当；随后实际顶点和逐度转向通过。外港清单是显示LOD包络，原生碰撞仍是完整LOD0，3处记录误差仅重跑显示口径核对，前后105件原生碰撞边界逐数相同。一次C++局部变量遮蔽编译失败已修。不更改失败记录、不放松碰撞条件。

机器人接触位作为待接入提案收下，A/B站位Y+6.8cm、原动作复用；未称接触作业/中断/货物避让实测通过。下一工程为该接触位、驾驶屏接入和安全换船，随后完整Shipping/GPU，不重跑旧UI/经济流程。

给Claude的完整提示词已先在聊天给出，落盘Vessel457/claude-prompt.txt与ART-SHIP-C03-cockpit-surfaces-main457.json：主要三块2:1驾驶屏安装面及必要支架，固定原相机/座椅，不重画UI或改轮廓；备用两制冷柜设备屏挂点，避开机器人接触空间。≤600新增面/0贴图/2图/2次尝试，一次局部完整交付，无需再改滑架或重包。N374-01留实际UI11。

回执Vessel457/review.json，2张CPU数据图非游戏实拍。全部宿主恢复、零窗口/端点、无GPU/输入、未访问个人档；Unity/冻结包/生产保持。清理787039326字节同SHA重复构建备份，唯一回退/源/证据保留。桌面/编辑器仍MAIN448，雪鸮尚未成为可选可玩船。

## MAIN456 · 雪鸮机器人停放与船型路径（Codex，2026-11-11，隔离原生通过；货梯一件待修）

Tools/Vessel456隔离适配按船型提供停放点、导航范围、地面高度带；复用安装的21骨机器人、47.89cm/s移动、实际C03网格地面、四轮贴地和现装收展/让行。两制冷柜、两推进工位路线通过；顶上受阻不展开/不移动，暂停冻结，玩家接近让行后回原泊位。到达不授予维修进度、不冒称接触动画或正式抢修完成。

发现并修复真实归位问题：70×70cm停放台只比半径34cm平地检测多1cm余量，旧4cm到点容差会停偏2.65cm而无法收起。只把返回原泊位的实际扫掠移动容差改为0.25cm，不瞬移、不放松净空。此前全路线成功项复用；最终只复测受影响的左推进往返、让行和归位收起，1028帧/43.973m，采样轮底差最大1cm、写盘0。该一处改动反向还原后SHA等于原路线测试候选，其余候选文件SHA一致。

本轮收到candidate-p2-lift-support（60bc8fbc…，29文件），8件904面只导入Inspection456/C03Support。双UV/槽/绕序/法线及跨进程重开通过，位置差0.000091553cm。原生Transform父子组合221位置，矩阵差0.000010108cm、配对铰点差0.000017945cm；这是原生变换验证，不是完整绑定场景扫掠或GPU观感。作者26项按范围复用，不重复出包。

两阻断已独立复现：E456-01支承从封闭实心边梁穿出（t=.75四件真实三角命中）；E456-02既有滑架外移穿门槛船壳/内衬。只返修SM_C03_CargoLift_Carriage.fbx，按ART-SHIP-C03-lift-support-repair-main456.json开真实机构槽并把边梁底从Z−30内收到≥−28.5、顶面−22不变；101位置局部方案对门槛交叠0，仍需作者成件后复验。接受现有0.05cm视觉装配缝（容差0.1cm）和工程灰模细杆，最终观感待实拍，不要求本轮载荷计算。

完整Claude提示词已先在聊天给出；主要阶段一件滑架修订，≤600面/0贴图/2图/2次尝试，八支承件和既有机构原样引用。备用两制冷柜复用现有机器人作业动作的接触位，只测站位±40cm/朝向及扫掠，不自制新动作。N374-01仍留实际UI11。

工程失败留证：首次临时世界BeginPlay重新启用运行时Tick造成缺场景退出，随后在BeginPlay后关闭该Tick；支承重开后Python Transform误传Quat，已改Rotator、只重跑矩阵部分。前者不当通过，后者复用已完成的网格导出检查。所有宿主已恢复，窗口/端点0；未用GPU或OS输入、未访问个人档，Unity/源包/冻结包保持。清理393519663字节同SHA构建重复备份，唯一回退与日志保留。

回执Vessel456/review.json；两张CPU原生数据图，非游戏实拍。桌面/编辑器仍448。下一工程为修后货梯装卸联动、港口整船净空和安全换船，再做完整Shipping验收；不重验未变的UI/经济/路线。

## MAIN455 · 雪鸮实物装卸与坡边联动（Codex，2026-11-11，隔离原生通过）

复用Cargo451队列与Vessel454实际船体，新增Tools/Vessel455隔离适配：四轮随坡俯仰/横滚、托盘水平、轮角扣除货梯载运，货门/外移/下降/地面坡边/回升/甲板坡边的联动顺序。四个8U货位在实际资产场景连续32U装入、卸出、受阻冻结/移开恢复、最后归位；14694帧，采样车/货物对船体及地面阻挡交叠0，轮底差最大0.031419cm、倾角5.079608°。货物归库后仍等待车归位，全部机构收纳后才结束。仅独立场景，不冒称已在完整游戏选到雪鸮。

本轮收到作者candidate-p1-mechanisms-r1（319d288f…20文件）。只导入/重开三件；槽、两UV、法线/绕序通过，位置最大0.000128949cm、法线0.351843°。局部修订后401收放位置原生交叠0，E454-01/02关闭；相邻6_0/6_1在原两扇门内同0.5cm让位/2.5cm厚度限制，接受。主架0.30cm余量为作者三角采样值，未冒称UE独立最短距离或真实载荷通过。

工程勘误：上轮裁交脚本漏轴向包围约束，使内衬交点伸出实际腿部；X≈−1425不是原生顶点。原生−1394.202与作者一致。已修工具并用旧失败点验证，保留旧证据，不要求作者重包。装卸测试首轮合成档漏industry导致配件未入队，第二轮几何查询被游戏通道过滤；两次不当作净空通过，最终显式查询含穿地阳性样本通过。旧UI/经济/走路未重复验。

作者下一任务已先在聊天告知，契约ART-SHIP-C03-lift-support-main455.json：只补现有货梯两侧有限包络内的支承/滑块/连接件，≤12件/1800面/两个现装槽，无新纹理，不改行程和既有路径；备用同包绑定/可见状态表，两次尝试上限。内衬/门不重做，N374-01留实际UI11。

证据Vessel455/review.json，2张CPU原生数据图（非实拍）；全部宿主恢复、进程退出、零窗口/端点、无GPU/OS输入。保留个人档（未访问）、Unity、概念源/作者冻结包；清理524692884字节同SHA重复构建备份，唯一回退/源/日志/资产保留。桌面/编辑器仍448；下一工程为机器人船型路径、港口净空和安全换船，再做普通客户端实拍发布。

## MAIN454 · 雪鸮起落架与货梯机构增量（Codex，2026-11-11，部分通过、两项返修）

复用MAIN453通路与P0未改资源，只导入19新FBX到Inspection454/C03P1并跨进程重开。槽位/两UV/绕序/法线通过，位置最大差0.000152588cm。31件组合场景已接三级父子运动，原生顶点对作者shipSpace最大差0.0000168cm；三腿盘面水平、不低于地面。坡边和货梯端点联锁可用，展开坡边时拒绝移动平台。

实际阻断：E454-01 P0的SM_C03_Interior/inner_liner仍完整，穿过三腿；源三角裁交复核，不是仅碰撞代理误差。E454-02前接地盘在t=.72起碰两门内面，源三角在.72–.75也交叠（|Y|约50.896..51.001）。仅修下部局部内衬和前门内面；不缩接地盘、不改运动/轮廓。明确三件FBX边界见ART-SHIP-C03-mechanisms-repair-main454.json。Claude提示词已先在聊天给出；备用为现有货梯/坡边姿态顺序表，不新造美术或时长。

现装搬运车38个接触网格通过三坡边双向原生贴地试件：前/后最大倾角5.080°、轮底差0.0315cm，地面3.468°/0.0147cm，车体无阻挡。当前正式搬运车只有平移，试件的俯仰/横滚仍需接进C03装卸；未验载货全队列，不冒称雪鸮已可玩。首次测试复杂查询漏掉只有简单凸体的坡边/门，已改正查询模式并留原失败证据，未放宽断言。工程甲板10cm与作者假设一致，灰模不追加真实载荷模拟。

证据Vessel454/review.json及两份native-current，2张CPU诊断非游戏实拍。原生宿主均已恢复，零窗口/端点，不占GPU/键鼠，不访问个人存档，Unity与作者冻结包保持。清理524692884字节同SHA重复构建备份，唯一证据/资产与MAIN446回退保留。桌面/编辑器仍448，本轮不发布有机构干涉的雪鸮。下一工程为C03搬运车调姿/时序及机器人船型路径，待作者三件补包后只复测相交位置；无需重跑旧UI或已验舱内路线。

## MAIN453 · 雪鸮舱内碰撞与真实行走验证（Codex，2026-11-11，隔离原生已验）

上轮16分件导入、双UV和材质证据复用，不重验。Tools/Vessel453建立原生船型场景：157静态盒、140按原分件顶点烹制的凸体、2358三角内衬、活动门梯和21挂点；真实七阶未用隐藏斜坡替代。ACharacter/CharacterMovement按现装r32/半高89、跨阶30cm/坡度48°、200cm/s内部输入行走，无点间传送。13路通过：登船、上驾驶甲板、备件/机器人停放点、两制冷柜、两推进工位、左舷通道、四货位检修面。内门关闭阻挡、打开通行，船体位姿只应用一次。

实际修复：P0碰撞生成wall_boxes(set())把外门洞封住，登船在Y701.324/Z−201.758被hull_wall_starboard_26挡住。按同文件keepOpen声明裁分气闸与两货门的工程静态碰撞，保留活动门板关闭阻挡；网格/轮廓/冻结包未改。前次宿主未推进BeginPlay/帧计数导致不动、随后退出漏EndPlay导致崩溃，均留失败记录；最终原生exit0，零窗口/端点，所有宿主源和二进制恢复。证据Vessel453/review.json、native-current.json，回执ART-SHIP-C03-interior-main453-review.json。

范围仅独立物理场景与角色走通，不是机器人派工/轮胎贴地、实际搬运车、港口净空、安全换船或完整客户端体验。机器人导航仍有红隼坐标限制，下一步船型化；桌面/编辑器保持448，无新游戏实拍，两图明确为原生数据CPU诊断。未访问个人存档，Unity/作者源/冻结包保持。清理16份重复构建备份524692884.0字节，保留同SHA回退和唯一证据，无后台测试。

本轮结束前发现作者candidate-p1-mechanisms已形成完整清单：eaf6cb6bc0d0b5b0f2c308746d4eb89bcac5588b40480f49e5f95609d064f55f，41文件，已按工作区逐项登记；仅完整性通过，19新FBX/新机构未混入本轮P0结果，接下来单独验新增部分。MAIN452任务不重复派工，作者新包保持只读。N374-01仍随实际UI11交付。

## MAIN452 · 雪鸮灰模接收与机构收口（Codex，2026-11-11，原生分件已验）

实际新增交付：MAIN451收尾时发现作者P0 285b7b653796fc5c333f462b52f80d64265f29bd272f60c0dce01c880a1f9fa6已交42文件，不再沿用“等灰模”。逐文件登记通过，原始16FBX合计9296三角/5槽/双UV与装配边界复核，三架端点矩阵独立作用于FBX顶点复算；作者44项按明确范围引用，不重复重建。四张CPU图已审，剖视图仍被船壳遮挡，不当内部通行证据。原生导入在独立资产宿主进行，不写正式Content。

工程决定已在聊天先给完整提示词并写ART-SHIP-C03-mechanisms-main452.json：主要阶段为三架转平接地盘/伸缩支柱收纳与货梯8cm接驳坡边；保留接地点/盘面/甲板/舱位/外形，只在原架舱内必要开口。现装搬运车轮半径8.5cm，不能以平移检查箱替代真实车。备用为有效剖视与驾驶座进出/低净高证据，未变件按SHA复用，无PBR或整船重出。两次无解报告具体缺口，不擅改轮廓。

原生完成：复用Release382Assets隔离宿主，NullRHI导入16分件并在第二进程重开；9296三角、五个已安装材质槽按名称正确绑定，缩放/轴向正确，无自动简单碰撞。原生导出逐角点对照位置、双UV、法线和绕序，位置最大差0.000152588cm、法线最大0.365721°，双UV按原生半精度一致。缺平滑组提示因显式法线实测正确不要求作者重包；不是GPU观感通过。两进程正常退出、窗口与端点0。

原生导入通过不等于整船通过。C-GEAR三架收纳、C-LIFT货梯8cm接驳和E452-VIEW无效剖视已明确另目录处理。Z+100驾驶甲板/7阶接受为灰模布局；登船先用38°连续斜面做后续原生通行，轮式机器人服务路线留主甲板。closedBounds只含部分静态壳/门，不是全部收起机构；胶囊报告是平面搜索与局部净高，不是UE走通。实际搬运车/机器人/门梯碰撞、泊位及安全换船仍未验。

证据Vessel452/review.json、native/geometry-review.json，正式回执ART-SHIP-C03-greybox-main452-review.json。16件隔离资产与唯一导出证据供后续绑定复用，未造重复编译/封包，无可删重复大文件；本轮此前MAIN451已清524692884字节。正式源码、桌面/编辑器448、个人档、Unity与作者冻结包保持；作者三个标记未改。全部任务已退出，无后台等待。

## MAIN451 · 按船型装卸与搬运路径（Codex，2026-11-11，隔离原生已验）

上轮只核对MAIN449契约，无新增玩法。本轮复用449货位规划与450工单，在Tools/Cargo451合并隔离候选：货位数量/容量、货位与搬运车轨迹、货梯输出按船型绑定；默认红隼原时序和路径保留。动态货箱表现复用现装资源，不新造美术。新路径为UE厘米、显式时间关键点，只在装卸空闲且仓库清空时绑定，非法输入不改变旧布局。

先用合成四货位路径验证连续装卸、人员阻挡/恢复、最后归位与错误绑定，原生货箱/碰撞组件验证复用现装资源；合成路径不是雪鸮最终净空、门梯或整船扫掠通过。完整原生核心对448已记录基线，只复测受本次共享代码影响的部分，已验造船37项与迁移不重跑。原生后补证据，正式源码/桌面/编辑器448保持。

本轮原生主链27项、二进程4项通过：四个8U货位连续装卸，人员阻挡/移开、最后归位、非法路径不变、实际货箱标签与Pawn碰撞；造船交4取1的拒写/重试和跨进程再交1通过。角色/船体净空仍未验，合成路径不是作者批准尺寸。红隼185种装箱、2192帧原路径对照、17263货箱组件位置检查通过；原生货签旧综合检查本身未全绿：缺旧面片夹具、医疗/矿业交付旧夹具两失败均用当前448未改源码复现。完整核心12条旧失败亦与450基线一致，不以通过数掩盖。

第一次地图加载因命令行GIsClient=false触发UE默认Listen，端口监测停止自有进程并恢复宿主；测试入口明确单机后零窗口/端点通过。一次报告同名覆盖修为core-run.json，只重收核心，已过主链/重进按相同源码复用。证据Cargo451/review.json、native-current.json、cargo-comparison.json；宿主均已恢复、测试均退出。保留同SHA回退后清理524692884字节重复备份，唯一日志/合成档/源恢复清单与热缓存保留。

正式源码、桌面与编辑器仍448；本轮没有可玩的雪鸮或新实拍，两张图为原生测试数据CPU示意。个人档完全未访问，Unity与作者冻结包不动。Claude继续MAIN449灰模与同包检修空间，工程合成路线不能作为作者尺寸要求，不新增返修或出包。下一实质关口仍为灰模实际装配/门梯/登船/机器人通路与安全换船。

## MAIN450 · 委托造船材料、工单与归属（Codex，2026-11-11，隔离原生已验）

上轮仅核对MAIN449交接，无新增玩法。本轮Tools/Shipbuilding450在隔离副本接分批交件、开工前取回、开工付款、异港航程推进和完工领船。校验用配方40U配件+4000CR/四次异港到站，只作事务与经营成本探针，尚未批准正式售价/工期。默认开关关闭，不创建购船界面，不以归属记录宣称C03可登船或驾驶；实际船体与换船仍待灰模接入。

新账目shipyard_supply/return/start/collect按完整账本重放；货物成本在船舱、船厂与已交付飞船之间转移，不当成重复现金支出或售货利润。第一次显式操作才候选schema19/envelope28并保留旧字节，拒写/过期报价/双提交保持钱货工单；独立档跨进程验证。因改存档共享核心，补完整原生回归对当前448基线，不重复旧UI画面；CPU不冒称Shipping/GPU。正式源码、桌面和编辑器仍448。

隔离原生专项37项、二进程3项已通过，真实装卸与四次异港导航到站完成。第一批4U，可取回1U再交回，后续20U+16U分批入库；材料成本4460CR，开工费4000，领船成本8460、余额1062CR，归属一艘commissioned-1雪鸮，当前仍红隼。交件/取回/开工/领船拒写、旧字节备份、并发写入冲突、篡改与未来版本保护通过；跨进程恢复后真实买卖与装卸仍可用。证据Shipbuilding450/native-current.json、review.json。基线和候选完整原生对比：农业/维修/船员通过，货运4/运输6/矿业2条既有失败一致，无新增失败；两次存档核心通过，不能称所有旧核心绿色。

正式源码/桌面/编辑器仍448，新工单与归属仅隔离候选；原生不是新船几何、实际换船或Shipping通过。两张图为本轮原生数据示意，不是玩家实拍。宿主源与二进制已恢复，测试结束；按同SHA保留回退后清理393519663字节重复备份，唯一源/日志/合成档和热缓存保留。首次沙箱预检拒绝构建缓存后，通过受审调用以普通令牌运行，零GPU/OS键鼠/窗口。个人档完全未访问，Unity与作者冻结包保持。

给Claude：MAIN449灰模与同包检修空间备用继续，复用已做测量；无需为本轮另做造船UI或重复出包，测试配方不作为美术契约或正式数值。后续以灰模装配、真实货梯/通行和安全换船为下一实质关口。

## MAIN449 · 固定船型建造前置：雪鸮工程灰模与船型货位接口（Codex，2026-11-11，CPU已验）

上轮有效工程增量为MAIN448制造/模型预览正式发布；随后只确认图片偏好，没有新增开发。本轮已核对448安装回执和源码，桌面/编辑器仍448。总体目标继续到固定船型委托建造，不重磨已通过的制造界面。

给Claude（已先在聊天告知完整范围）：按 ART-SHIP-C03-greybox-main449.json 做雪鸮C-03 v2.1可操作工程灰模，source-p0/staging-p0另目录；已开始的只读尺寸/货门测量直接沿用。保留连续轮廓、猫头鹰眼、固定散热和嵌入式双主推进。原2×4整柜布局存在货口净高与外排维修问题，改为一排四个固定冷藏货位（试件4×8U），标准箱/托盘经内部通道、两左舷货门与自带货梯进出；右侧维修通路和气闸登船、三点架分别核净空。32U、保守转运体和概念地面只用于工程小样，不冒称最终能力/实机通过。不得扩大外轮廓或改货门数量来掩盖冲突。

最小交付为分件厘米FBX、可编辑灰模、装配/挂点/机构端点与扫掠/碰撞提案；LOD0≤25k三角、≤6槽、不新做贴图；最多四张CPU检视图，无长片。备用同包冷却设备检修空间与材质复用表。两次尝试仍冲突给具体缺口。完整提示词 Vessel449/claude-prompt.txt；作者包不写正式工程、存档或Unity。

工程验收完成：Tools/Vessel449四文件隔离候选建立版本化船型定义、只读旧船身份与按船型的货位规划。原生12项通过：红隼六种容量/24组与旧实现逐格/逐箱一致，另核三组委托装载；雪鸮四个完整8U含第3位，20U委托+12U自营混装不丢货；非法布局/溢出拒绝。现有K01实际买入→装卸→重进→卖出→归位→重进通过，源宿主已恢复。证据Vessel449/native-current.json、review.json；不是新船实际通行/装卸或GPU通过。

本轮未开启购船/换船、未写新存档字段，正式源码/资产和桌面编辑器448保持；候选源等待灰模接入阶段，不把仅参数或旧K01模型冒称第二艘船。后续继续船体/货梯/机器人绑定与泊位扫掠，再落实建造工单和安全换船事务。两张native数据图见Vessel449/figures，明确CPU示意而非游戏实拍；没有为此重跑旧界面或封包。

已核对保留MAIN446同SHA回退后清理4个重复构建备份，131173221字节（约125MiB）；唯一原生证据、源恢复清单、合成档和热缓存保留。首次沙箱预检访问UBT缓存被拒，在启动dotnet前停止；按受审权限使用普通令牌固定宿主完成。所有测试退出，无GPU/OS键鼠/窗口，个人档完全未访问；Unity、冻结包和作者源未改。

## MAIN448 · 冷链组件制造与真实模型预览已发布（Codex，2026-11-11）

实际增量：MAIN445–447已验的制造规则、控制器与原生模型现已合入普通客户端、Unreal正式源码/资产和编辑器模块。桌面从MAIN441更新到MAIN448，普通EXE SHA `1b521338f24a8760b04f5a374a5f24e60ccc2a887295cb7c6396763818883a8c`；原快捷方式完整字节及UserDir参数保留，个人存档完全未访问。作者P0/P1/P2和candidate-preview-p0保持冻结，作者标记未改；工程验收回执另存ART-UI-16-manufacturing-main448-review.json。

玩家入口：启明港 → 靠港F2 → 委托加工 → 冷链组件。4U自营工程配件+150CR，完成两次异港到站后回启明港空舱安装；这条路与既有即时专长装配并存。独立档下单9200→9050，配件成本322+费用150=472，制造中计厂内成本、安装后计投入；实际货运收益后余额10709，安装不再扣现金。不是用作者合成数字改游戏。

验收：复用445共享核心/迁移（既有基线失败与两条已纠正审计问题按原证据披露）、446控制器及447缺状态/成本输出；不重复作者旧检查。新版普通客户端720p/1080p各三进程，用同一独立档完成报价/取消/写盘锁拒写/原位重试/实际卸料→真实货运与回程→安装拒写/重试/重进。内部Slate真实命中路径拖转与滚轮只改预览；静止捕获计数不增长，无OS键鼠。货运模拟加速，不能称手动驾驶体验。六张同版原图直接审阅，4:3模型、文字、价格、按钮无裁切。索引Manufacturing448/originals-for-claude.json。

实拍驱动修复：首包1080p流程通过，但预览明暗过强、失败重复顶部与动作旁，未发布；证据visual-observations-r1.json保留。r2只改预览固定补光/关闭依赖历史的GI等和精确的同消息通知抑制；两档通过后才发布。黑底低强度静态颗粒（样本峰值13/255、均值1.2168/255）不影响轮廓和交互，记工程非阻断优化，不再为此反复封包。未要求Claude改模型或纹理。

发布与收尾：普通客户端normal-r2/acceptance-verified.json、installed.json；桌面desktop-installation.json；编辑器editor-installation.json（同源模块+无图形默认入口验证，视觉使用Shipping）。通过正向清单清理未发布首包与重复宿主备份，共1394665278字节（约1.30GiB），保留已发布r2、MAIN441回退、唯一图片/日志/源恢复清单。Unity、作者源/冻结包和存档未动，测试进程均退出；没有后台等待任务。

已将用户新增要求写入AGENTS：每轮结束附几张本轮图片，并用短句说明变化；优先同版实拍。给Claude：本轮资源收口，无新增返修/重渲/重包；完整提示在Manufacturing448/claude-prompt.txt，N374-01仍留下一次UI11。长期目标只推进到“首个实用模块可制造”，未把整船建造、第二星系或公司经营标作完成。

## MAIN447 · UI16 P2 审阅与制造预览接口收口（Codex，2026-11-11）

上轮MAIN446已完成控制器16项和模型原生导入；MAIN441已发布。本轮只验作者P2增量9f90e8e2a1d71589…（19文件/1cd1db22）、20项独立映射探针与两张新增CPU图，旧77/34项、旧图与模型不重做。纯快照适配、原位无限次拒写重试、单一邻近原因和CR298格式采纳，无作者阻断项；冻结包及四标记不动。

工程修两处隔离候选：工期句读取arrivals，缺失不画；预览由中栏小框移到详情区512×384，4:3等比，底部动作区独立。一次27秒编译与14项定向原生补证通过；五份缺图状态输出、Summary制造中472/投入0及安装后0/投入472/余额9050已取到。无需重跑两段完整航行、迁移、既有拒写或全部回归。M1–M13完整结论与输入SHA见ART-UI-16-manufacturing-main447-review.json，交作者索引见Manufacturing447/snapshots-for-claude.json；新快照不是GPU实拍。

本轮正式Source/Content/Config与桌面、编辑器MAIN441保持。制造预览仍在Tools/Manufacturing446/candidate隔离源码及既有原生资产宿主，尚未合普通客户端；没有新的游戏内快照，不以CPU图或编译通过称已安装。后续工程合并后做两档有限代表图与真实旋转缩放/事务恢复，充分通过再发布；不再向Claude索要规则替身或重复页面。

已在聊天告知作者阶段收口与工程接管。给Claude完整说明在Manufacturing447/claude-prompt.txt：P2冻结；五状态和成本补证按路径SHA使用，不单独出包；现阶段没有依赖齐全且有新增收益的美术主要/备用项，不派无意义精修，待实拍有具体问题再另目录处理。N374-01仍留UI11。

隔离宿主已按磁盘恢复清单还原、测试退出；已按正向计划清4个重复模块备份131173221字节（约125MiB），MAIN446相同有效回退与全部唯一证据保留。个人存档完全未访问，Unity和作者源/冻结包未动，无后台等待任务。

## MAIN446 · 制造操作入口与模型预览接口（Codex，2026-11-11，隔离CPU完成）

上轮MAIN445规则和迁移不重验。新增现有F2加工页的工程配件/冷链组件选择、报价/取消/原位重试、成品安装与专长出口，外港保留工单入口；账本新增厂内组件成本和明确制造/安装流水，不二次扣费。Tools/Manufacturing446/candidate为22份隔离源码，制造代码未写正式Source/Config。

新增控制器16项原生检查通过：原价9200→9050、拒写保留报价和材料、成功再点不重复、换航路清旧报价、只读/缺件/搬运车原因、外港进度、完成安装与重进、472厂内成本转一次投入。复用445相同规则源码、ready合成档和已验事务/迁移/core，不重跑完整往返。实际Slate输入、字体和画面尚未验，不把控制器当实机。

用户追加三维预览已实现可复用控件：独立无物理场景、512×384、左拖旋转/滚轮缩放、只在打开或有输入时捕获、最高20Hz、保持4:3。关闭页释放渲染目标并暂停捕获，最多保留一个静止场景；UE默认销毁PreviewScene会要求全量GC，因此避免每次切页销毁。缺模型时显示“模型暂不可用”。编译通过；真实控件输入和GPU仍待，不存在制造预览实拍。

已在聊天先给Claude完整补充提示词，见Manufacturing446/claude-prompt.txt与ART-UI-16-preview-main446.json：继续UI16完整制造稿，补预览区；先复用合适冷链设备，否则另目录做≤5000三角/1材质槽/无新贴图的预览组件，最多两张CPU图，不定船内安装/碰撞，不拖住先交界面。备用仍成本映射，不追加零碎任务。原包冻结，N374-01保持。

一次编译缺完整纹理头已修。验收通过后工具中断跳过finally：已证实无遗留进程，将隔离宿主恢复为现行生产源码+原固定commandlet，原模块/Makefile按SHA恢复；原先RAM内的逐文件旧源码不可恢复，不声称精确回退，已保留中断源码与经过。随后预览生命周期修正只重编译28.08秒，复用控制器结果；新runner修改前落盘恢复清单，最终精确恢复。个人档完全未访问，Unity/作者包保持。

Claude后续交付31186f32：candidate-preview-p0 5d369013…15文件、staging-p1 1304b5d1…20文件及引用P0 98cbed8d…23文件全部逐文件校验。两张模型CPU图、六张两档玩家样板直接审阅，接受标题下物品/状态行；engine.js/view.js与P0逐字节相同。现有作者11/34/77项按范围引用，不重复跑全套。核验器起初误写旧P0数量20，实际23，未改作者包。

只在既有Release382Assets隔离宿主新增SM_ColdChainComponent并重新打开：1492三角、1槽mat_0028准确绑定现装MI_mat_0028、162×84×100cm、原点中心、无碰撞。逐角点坐标最大误差0.00000763cm，两个UV通道按原生半精度零差，法线最大0.22414°，绕序一致。FBX没有平滑组元数据警告，但实际导入显式法线正确，不要求仅为警告重包。检查器按源ngon而非假设全三角修正，并处理浮点量化边界；没有放宽原数值阈值。材质绑定通过不等于GPU观感通过；资源未写生产。

新增给Claude的完整提示词已先在聊天发出：P2做纯工程快照显示适配器，不再移植规则或自行限制失败重试次数；六状态、原位重试和预览保留，旧图/模型按SHA引用；备用为472成本归属映射，无新页面/模型/长渲染。D1–D7决定和字段映射见ART-UI-16-main446-review.json及ART-UI-16-adapter-main447.json。没有作者模型阻断，冻结包不动。

按正向清单清8个相同模块备份、262346442.0字节，保留一份回退、源码恢复清单、唯一证据和热缓存。MAIN441 r4本轮已完成四状态×720p/1080p实拍与连续三进程独立货运/恢复；桌面程序和Unreal编辑器均更新441，原快捷方式和个人档参数字节不变，分发包300不变。制造预览尚未安装，下一工程动作是把已验模型和控制器合到独立普通客户端，按pending-captures只验新增制造/预览路径。存档完全未访问，Unity/冻结包未动。

## MAIN445 · 冷链组件委托制造与UI15可读版（Codex，2026-11-10，隔离CPU完成）

上轮MAIN444经营对照不重跑。用户授权Codex直接处理边界明确的小返修，已写AGENTS；作者冻结包只读，工程短文案/接口由Codex处理。本轮正式Source/Config未改，MAIN441 r4候选输入再次核对一致。GPU收口37.91%、无所列用户游戏，未达15%准入，没有启动实拍；桌面/编辑器仍437。

隔离制造候选位于Tools/Manufacturing445/candidate（14份源码及原件SHA清单）：启明4U自营配件+150CR制造冷链组件，两次异港到站后回启明、空舱、无在途委托且搬运车归位安装；与矿料加工共用单工位，原4U+300CR立即装配保留，制造中防重复购买。拥有后沿用免费配置切换。150CR/两航段为待体验值，不改冻结平衡；正式工程和玩家制造页面尚未接入。

实际NullRHI链：独立档9200→9050CR，4U配件成本322转为厂内472，回港安装不再扣款，472只转一次改装投入；真实卸料、麦穗往返两次到站、拒写原位重试、保留成品、两向生产队列互斥、免费切换、二进程退出重进通过。首次确认才schema18/envelope27，原envelope24精确保留。并发写入、未来规则、篡改流水守卫通过。32项原主链证据复用，两处夹具（把状态版本当文件版本；启明无矿料库存）定向纠正通过；不是游戏规则返修。一次汇总脚本同名文件覆盖已修，仅重收核心，复用相同编译输入后构建6.52秒。save-core通过，freight/transport/mine旧失败与基线相同、无新增，不能称全绿。

UI15 P1（6371fba5…，25文件）已只读完整性核对、直接审六张两档图、六个独立取数探针通过。21/18SU字号、可滚动内容与独立主按钮采纳，E443-01/02关闭；124SU默认溢出允许滚动，不缩字/重渲。实际Slate字体/焦点/保护区仍待工程，作者包标记不改。回执ART-UI-15-destination-overview-main445-review.json。

给Claude的完整提示词已先在聊天提供，文件Manufacturing445/claude-prompt.txt。主项按ART-UI-16-module-manufacturing-main445.json做现有F2加工/专长页的一条完整制造交互稿；备用同包厂内成本→一次改装投入映射。缺件/忙碌/外港/未完工/非空舱/只读/拒写与重复输入用同接口，最多六张CPU代表图，无新模型/贴图/长片/GPU。不重做UI15；N374-01仍留下一次实际UI11。作者是否开工以其日志为准。

回执Automation/Evidence/Manufacturing445/review.json记录全部来源与限制。隔离宿主源码、模块、Makefile已恢复，个人档完全未访问，Unity/作者冻结包保持。已按正向清单清8份重复模块备份、262346442字节（约250MiB），保留一个相同回退及全部失败/成功证据和热缓存。测试全部退出，无后台等待。下一工程先恢复MAIN441实拍发布，再按原件SHA整合制造与真实界面；不将本候选称桌面已可玩，长期目标继续。

## MAIN444 · 两条船舶专长经营路线补证（Codex，2026-11-10，CPU完成）

上轮MAIN443已关闭UI14三个小返修并给出UI15可读版契约，本轮不重验作者包、不重派任务。首查无用户游戏、GPU31.24%；收口31.484%，未启动客户端实拍。桌面/编辑器437，MAIN441 r4输入哈希复核未变，原候选继续等待持续空闲。

已补work-business-p2三项经营留白：同一MAIN437独立档，已有冷链模块、真实购买货舱Mk1、隔热0；通用28U大宗工程物资装满并结算2667CR（含二级风险溢价357），冷链24U拒接同单、缺4U。两种配置同一泵故障与78.12秒模拟航程，通用整批冷链品质89/货损156/净收1674，冷链配置品质99/货损14/净收1816，少损142。出发余额统一8000，终值10667/9674/9816。实际装货、候选导航、交付、归位与存档读回已完成，原制造配件成本322+装配300只记一次622；扩容900单列，总改装投入1522。

26条定向原生检查通过，证据Specialization444/review.json与native-current.json。未重复MAIN437事务/迁移、MAIN439核心/56航线或界面；测试保持完整函数链，但有限位置碰撞回调、合成故障、模拟时间不能当物理/GPU/人工体验。此为无人修理的单次对照，大宗本次随机未截击；不把2667当平均收益，不外推时薪或回本趟数，剩余舱位混装盈利仍未测。

本轮没有改主工程游戏源码/配置/资产或作者包。两处自有夹具问题（JSON字符串类型、save_目录前缀）已定位修正，失败日志保留，最终宿主源码/模块/Makefile已恢复。按正向清单清理8个重复模块备份、逻辑262346442字节（约250MiB），保留一份有效回退与全部独立证据/合成档/热缓存。个人档完全未访问，Unity/冻结包保持，无常驻测试。

Claude继续MAIN443完整UI15可读版；本轮不要求重做work-business-p2、截图或资金表，也不追加零碎回填。工程下一恢复入口仍是MAIN441 r4四视图×两档，确实通过才更新桌面与编辑器。两条专长的实际取舍已有CPU依据；独立模块生产工单、委托造船与第二星系尚未实现，长期目标不收缩也不宣布完成。

## MAIN443 · UI14返修关闭与空间预览可读版（Codex，2026-11-10）

上轮实际增量为MAIN442审阅/契约、MAIN441 r4封包与废弃程序清理；本轮首查无用户游戏但GPU44.295%，没有启动或重复封包实拍。UI14 P2与UI15 P0随后由用户确认交付。候选身份7a50fad5…24文件、41f608d9…29文件均只读完整性通过。

UI14只复测保留六反例，全部通过；两张新增CPU图直接审阅，380/352布局与在途名单修正采纳，E442-01～03关闭。UI15八地点坐标与现装表达式零差、五个ID/未知边界通过；六张CPU图与标记板直接审阅。预览位置和3/1/1/3显示归组采纳；720p约10px地点名不满足正常阅读，E443-01/02要求21SU地点名/18SU次要字和可滚动内容、独立可达主动作。两个包均未安装、未Unreal/GPU验证，不把CPU样板当实拍。

已先在聊天给Claude完整提示词：只做UI15 P1完整可读接入稿，出发ID从有效TransitPresentation().Origin读取；无有效来源隐藏，不从中文港名反查。不补路线或船位、不改坐标/导航/存档。三枚备用标记几何已齐，直接引用，不做重复转制。每档最多3图；契约及两回执见ArtContracts main443，提示词Quantum443/claude-prompt.txt。N374-01不扩入本轮。

MAIN441 r4继续原SHA等待空闲，桌面/编辑器437不变；不改封包源以便复用候选。本轮只新增小型CPU证据和接入契约，无后台常驻测试，无需额外清大型产物。存档、Unity、作者源与冻结包保持。

## MAIN442 · UI14增量审阅与目的地空间预览（Codex，2026-11-10）

已在聊天先给完整提示词。UI14 staging-p1 ba26a2e8…共28文件完整，六张两档CPU玩家图直接审阅，P0引用按SHA核对；不重跑作者63项或P0旧66项，不称Unreal/GPU/安装通过。独立六个边界探针中，制动保留层/暂停抑制通过；当地飞行误判停靠、未知链/无效索引造第一段、null ETA显示0重现，另按现装380SU/352内宽修正516示意及在途港口名单。E442-01～03、六项答复见ART-UI-14-quantum-chain-main442-review.json。

给Claude：先UI14新目录最小返修，随后UI15现有F1航线与船务的目的地空间预览完整阶段；备用三类地点小SVG。M保持舰内导览，不误称已有星图。只用现装八地点/两天体，固定区域总览+局部放大，现有选港/守卫不变，在途只读；最多六张增量CPU图，无新页面/键位/轨道/模型/GPU。契约ART-UI-15-destination-overview-main442.json；完整提示词Quantum442/claude-prompt.txt。主项完成即交，不为等待工程重复渲染。N374-01仍合并下次实际UI11。

工程MAIN441：r4普通客户端已封包（c859541f…），补近距离行星背景遮挡与高速单位重叠。r1/r2/r3地表画面未获视觉通过，均未发布；r4尚无实拍。GPU两次准入未满足≤15%门槛，清理后只读采样仍32.48%，没有游戏进程，未启动测试。桌面与编辑器仍437；没有留后台等待任务。恢复入口见Quantum441/pending-release.json；已清理96个被否决客户端程序文件（逻辑2.53GiB），保留证据、r4候选与437。个人档未访问，Unity/冻结包保持。

## MAIN441 · 快速离港与自动量子链普通客户端验收（Codex，2026-11-10，进行中）

上轮重发MAIN440既有作者任务，无新增游戏功能；本轮推进MAIN439工程候选。已用正式MAIN437编辑器模块复现旧transit的同六项失败，108条名称/结果向量一致；不把基线失败称全绿，也不靠改断言消除失败。证据Quantum439/legacy-baseline.json。新候选原生首次航行、独立进程恢复、共用核心对比与save-core均完成，native-current.json指向20261110-213704-885059；固定宿主源码/模块/原Makefile已恢复。

新增：现有局部船体扫掠通过后，站点沿离港方向100m、地表升至50m进入新版本导航；再4.5s短位移/姿态调整+1s充能。56条规范路线自动直达或按候选25Gm分段，普通巡航15–28s总预算，不逐跳重复充能、收费或结算。量子可穿实体；物质态扫掠、安全进出与手动净空保留。X先减速至安全位置再手动，期间量子层保持且不提前播放中断；C、暂停、拒写重试、在天体内量子读回与伪造拒绝已验。旧在途rules2/3/4/5保留，预估页和交易比较使用当前新航路，已载入航程详情仍读自己的计划。

CPU本地驾驶器计时：六个空间地点从启航到量子8.66s，两个地表港9.68s，正常指令同档也通过。此计时只使用有限值净空回调，尚不能证明实际船体或自然客户端表现；真实门梯收起用时另记，不跳过机构。急返港旧rules5规则未重构，不宣称所有改航已转换为新链。

普通MAIN441候选仅在封包配置开启RapidQuantumRoutes，正式编辑器配置与桌面仍MAIN437。复用上述CPU证据，只补普通客户端三进程：启明外缘补给→长链存档/重进→北辰交付→青禾着陆和收成返航。站点/地表离港按自然帧计时，其余赶路加速并注明；同分辨率四张计划图：驾驶量子、减速、追尾链、地表起飞量子。不得用CPU或旧图代过，实拍仍需无玩家与持续20秒GPU≤15%。工具首轮包含锚点未找到，在写入前拒绝；改用真实PackageAudit包含头后完成，不重跑CPU航行。

Claude继续MAIN440主项与备用，不改契约、不重出P0或重复六图。当前等待其source-p1/staging-p1；本轮不新增作者返修。个人存档不枚举/读写/哈希/复制，Unity、冻结包及作者源保留。程序发布、实拍与清理结果以后续本段收口为准，不将封包启动记为完成。

本次接手核对：MAIN441普通封包已退出（exit 6），cook-214448.log 报多个CPP的首包含头顺序错误，尚未生成可验收的普通客户端；本轮未重试同一失败命令、未启动GPU、未更新桌面。原生已通过证据保持，待工程修正后继续普通封包。作者目录目前仍只有source-p0/staging-p0，MAIN440主项和备用范围不变，按用户要求在聊天提供可直接转发的提示词。

构建修复增量：九个CPP只把自身头移到首位，包含列表与后续正文不变；Rapid441审计局部AfterShot改名以消除C4459。旧失败和修改前源码保存在compile-r1，游戏规则未改；原生证据按精确差分复用，普通normal-r1重新冻结计划并构建。桌面437不变。

用户补充授权：Codex可按明确需求制作少量小美术素材，优先复用现有风格与图形体系；不得为填时间造资源，不重复Claude正在制作的航段标记。复杂模型和主要美术阶段仍沿现有分工。

普通r1/r2实拍发现并保留两层问题：仪表相位滞后/制动误写手动，以及地表量子被近景地形和大气遮住。r2修正仪表、速度单位及星球内场景拒绝；r3再将认证量子态与本地地形/站点的显示分离，碰撞查询、导航和事务不变，量子退出即恢复。候选normal-r3已封包，当前只补同版受影响四视图/两档与既有三进程连贯路径，不重复原生基线/作者旧检查。尚未发布，旧437保持。

r4 普通客户端已封包：normalExecutableSHA=c859541f874545f4857a049e95141bacf6d4d2cc18602e7aa544017cc1d9296d。仅补量子时近距离解析行星背景及高速单位排版；r3 的地表图仍有遮挡，未发布。首轮 r4 实拍准入没有用户游戏，但 GPU 瞬时 15.422%，未启动客户端；后续按连续20秒≤15%门槛执行。当前桌面仍437，个人档未访问。

本轮收口：r4准入后复查GPU 32.48%、无用户游戏，仍未启动实拍；不重复失败启动。待两档真实画面通过才能发布与同步编辑器。pending-release.json记录原候选SHA及恢复命令；后台构建/客户端均已退出。按正向清单清理96个已否决程序文件、逻辑2714312439字节，保留全部唯一证据、r4及当前437。MAIN442作者审阅与三项返修、主要阶段/备用契约已交，冻结包未改。

2026-11-11 发布收口：r4 原SHA c859541f…四视图×两档普通Shipping实拍、实际船体扫掠、跨进程货运/恢复通过，八张原图已直接审阅。机构收起后入量子约8.67s（空间站）/9.69s（地表），含机构按C约10.12s/11.24s，屏上全程ETA不等于量子巡航时长。桌面与编辑器已更新MAIN441；普通快捷方式字节及原存档参数保持，个人档未读取，Unity/冻结包未动，分发ZIP仍MAIN300。编辑器只补同源编译和NullRHI入口，证据editor-installation.json；图形证据为同源Shipping。制造446仍隔离，未混入本次发布。制动短通知两行可读但可精简，列后续同类UI改动，不为此重跑已验航行。

## MAIN440 · 量子航线总览与驾驶呈现接入稿（Codex，2026-11-10，作者任务）

用户要求给Claude安排下一项；已在聊天先给完整提示词。查到MAIN438的staging-p0实际已交：4ab0c17f96735bcae0fcefac56f387f5c14269636d41378ba18d90991694c0ea，23文件只读完整性核对通过并登记ArtHandoffs。此处不是浏览器/实机或正式接入通过；旧六图、资源绑定表和冻结包保持，不重复制作。

**给Claude**：按ART-UI-14-quantum-chain-main440.json在source-p1/staging-p1完成航行页路线总览与驾驶提示。小修N440-01：X后的减速驾驶状态和持续量子效果分开，不能立即宣称手动/关层；N440-02：P0 7.5秒是合成时钟，不当作真实按C起飞总时间。主要阶段把完整链放在现有可操作航行页，主仪表/追尾只保留当前必要信息；直达、自动链、长链折叠和未知字段共用只读适配器，不增加页面、键位或玩法。独立备用为完成/当前/未达三态SVG与Slate几何，避免颜色和缺字符号单独传意。最多六张增量代表图，零新模型/贴图套装/视频/GPU，不重跑未变P0检查。完整提示词Quantum440/claude-prompt.txt。

**工程状态如实保留**：MAIN439首次NullRHI编译完成，新增专项断言通过；组合旧transit回归失败6项，曲线284项通过。失败是否既有需基线核对，尚未完成跨进程/共用核心/实机，不视为可发布。计时探针按C到局部门约7.52秒、局部门到量子7.5秒；实际船体离港起算及短出港目标仍由工程解决，不能用样板时钟代替。固定宿主已恢复，无本轮新增后台测试。桌面/编辑器仍MAIN437。

本轮只登记包和派工契约、目标段日志更新；无新游戏代码、GPU或实拍。首次登记相对含..路径被路径保护拒绝，改用相同包的规范绝对路径后通过，保护未放宽。临时工作未产生可清理的大文件。个人档、Unity、作者源/冻结包与现装程序保持；作者自行登记开工，本方不声称已启动其进程。N374-01仍留下一次实际UI-11交付。

## MAIN439 · 量子导航规则候选（Codex，2026-11-10，工程进行中）

上轮MAIN438已经生成作者契约与提示词，属于有实际文档增量；本轮不重复派工。Claude继续MAIN438主项和备用。当前桌面/编辑器MAIN437，作者新样板未接入。

工程先实现独立新航路版本：保留rules2/3/4/5旧在途读回；正常局部门禁通过后6秒短位移/对准，1.5秒充能后巡航，不再先飞往50km/400km旧量子门。量子段可穿实体，出口和普通飞行仍检查净空。自动链先以K-01每段25Gm作为隔离候选上限，能直达不拆跳；全程巡航预算仍15–28秒，不按跳数重复等待。25Gm为待体验的工程候选，不是用户冻结平衡值，不新增燃料/费用/市场轮次。进近与既有截击接应保留，不能通过新导航跳过风险。

本轮只改导航/存档读回适配和只读表现字段，以RapidQuantumCandidate显式门控；正式配置不开启，先用独立档做原生定向航行、拒写/恢复、旧航路重开与共用核心比较。个人档不访问，Unity/冻结包/旧程序保持。工程新航路和多跳未通过前不发布；GPU首查无所列玩家游戏、利用率1%，只是瞬时状态，后续实拍仍走持续20秒完整门禁。

修改前源码保存在Quantum439/source-before；不重测已通过专长/作者界面。完成规则后再处理预览、正常客户端和桌面，不将原生通过称实拍或整体目标完成。

## MAIN438 · 快速出港与自动量子链呈现（Codex，2026-11-10，作者任务）

用户明确：正常出港后不到10秒完成位置/方向调整并开始量子；量子可穿实体；导航自动规划最终目的地路线与跳跃链。量子中间路径不因天体/站体绕行，安全进出点与普通飞行碰撞保留工程边界。普通巡航约15–25秒、长线稍长的方向保持，多跳不逐次确认、不为展示强制拆段。此条是制作边界；新导航尚未实现或发布，桌面/编辑器仍MAIN437。

**上轮实际增量**：work-business-p2已交四文件，三条内容SHA一致，README/共享日志已读；两条经营路线和末端4U核对无需重复制作。本文不将其待测收益当已实测，也不重跑已通过专长界面。

**给Claude（已在聊天先给完整提示词）**：按ART-UI-14-quantum-chain-main438.json完成一个直达/合成两跳的连续驾驶样板，选择目的地→短对准→量子→自动续跳→退出→近港；现装驾驶主仪表与追尾读数板负责数据，短航段条代替大段描述，HUD不重复。备用为同包现有量子资源/事件/视角/减少动态的绑定表。沿用FSnapshot/FCursor，缺链字段只作为只读表现提案，不加存档。旧FLIGHT-01的离座关闭与8秒充能不是本轮规则。最多6张两档代表图，CPU交互，不做新模型、贴图套装或长片。输出ART-UI-14-quantum-chain-v1/staging-p0；完整提示词Automation/Evidence/Quantum438/claude-prompt.txt。

**工程独占**：真实出港计时、安全进出点、自动链、穿实体与接管、旧在途存档兼容、实机和发布。作者不改正式源码/资产/玩法/冻结包；只有实际缺陷才另目录最小返修。主项完成即交，备用不拖延，临时清理按作用范围，个人档/Unity/有效回退保留。N374-01仍随实际UI-11交付，不带入本包。

本轮仅派工契约与文档核验，无Unreal/GPU/新实拍/封包，无新增后台任务。当前共享文件按字节原子插入，旧正文保留。作者收到提示词后的开工状态由其日志登记，本方未声称已启动Claude。

## MAIN437 · K-01通用货运与冷链配置（Codex，2026-11-10，已发布）

上轮MAIN435中继恢复已发布，不重复验收。本轮接入同船双配置：旧档通用24+4×货舱等级；冷链20+4×等级，故障升温按原隔热效果减半（0.09/0.06/0.04°C/s）。首次仅启明装配，消耗4U自营配件+300CR；模块永久拥有，之后无进行中委托、空舱、装卸归位可在启明免费切换。原三项升级保留，不改冷货准入/故障概率/航时/维修规则；无新实体冷藏设备或船型。

存档主动装配才进入schema17/envelope26并精确保留旧档；查看不迁移，ship_fit流水推导配置/所有权。拒写不改钱包、配件与配置，重试只一次，材料沿现有装卸处理，成本与装配费记改装投入。独立档9200→8900CR；同故障40s通用11.2°C/冷链7.6°C。原生实际冷链交付与重进、save-core通过；共享旧freight/transport/mine失败与基线相同，无新增，不称全绿。

Claude P0 1ef09f3e…/7b3cb856与P1 3a0c43db…/1eb9bc1a各24文件23哈希一致，各六张图直接审阅。P1布局、三级末端4U（货位4/3/5）通过，无作者返修/重包；原包与标记未动。三条建议由工程采纳：原因移至动作旁，补装卸/只读原因，入口“装配”仍先报价再确认。成功不重复弹通知。1000CR是合成情境可保留；现装多船坞/加工入口及字体/栏宽以Shipping为准，不为此重画。P1回执含原生独立档来源与实际接入记录，MAIN437原始契约/回执保留构建时身份。

普通客户端两档各三进程通过：取消、拒写重试、一次装配、实际材料卸货、免费来回切换、冷链接单装货、接管/暂停/航行保存、重进到港交付及再重进。每档三张报价/拒写/安装原图直接审阅，无新裁切；模拟输入与加速航行，非人工驾驶。未重复无关UI或中继回归。原图及SHA见Specialization437/originals-for-claude.json。

桌面/本机可玩MAIN437，EXE 7faf2d789d526b1a3441f6cba14520e39d127e8c241ea26b9e6aa3e449e7a819；原快捷方式和存档参数字节保持。编辑器同源模块8d0f2a993bbfc9c62e8d1ef8f944112454dc8185d04c2bf91fb0914e41e29bfd，默认Play入口NullRHI通过，资产/配置未改。分发ZIP未更新。回执normal-review/acceptance-verified.json、desktop-installation.json、editor-installation.json、native-current.json。

封包期间P1到达，三条呈现建议合并r1；仅r1做实拍。捕捉初次被旧目录白名单挡在客户端启动前，修正437-r1路径，用capture-only build-reuse复用同一程序，无重新封包/原生复跑。安装与清理的进程查询在沙箱内被拒，改用普通令牌完整检查完成，没有绕过保护或UAC。清理36个过时程序/同SHA重复备份共1035765858字节（约0.96GiB），保留435有效回退、热缓存、唯一证据、源/冻结包、Unity及所有个人档。所有自有测试结束，无窗口或OS输入。

**给Claude（已直接在聊天给完整提示词）**：work-business-p2只整理industrial_bulk/cold_bulk，在同一货舱等级1下比较28U通用与24U冷链，交准备→接单→装货→故障→交付→账本两条完整路径、JSON+一页说明+来源；未实测收益留空，不加规则/页面/模型/长片。备用只核对既有三级末端4U，正确直接引用。完整提示词Specialization437/claude-next-prompt.txt。P1必要回填可引用本轮实拍，不单独重包；N374-01仍随下一次实际UI-11交付。

## MAIN436 · K-01 双专长选择与配置样板（Codex，2026-11-10，作者任务）

用户要求给Claude安排下一项；已先在聊天交代主要任务与备用。长期主线继续探索→地区恢复→经营→船舶专长；本条为作者任务，发布状态见MAIN435。MAIN435普通客户端两档验收完成，桌面与编辑器已更新435；旧失败证据保留，原生业务证据复用。

**给Claude**：按 `Docs/ArtContracts/ART-UI-13-ship-specialization-main436.json` 做K-01“通用货运／冷链运输”可点击样板。复用F2升级页、控件与货舱图，主要交选择→报价→取消/保存失败重试→结果；备用为同一货舱两张二维配置示意。通用侧重可用货位，冷链侧重容错并提出设备占位代价，不能画成全面升级。现装三个升级彼此独立，不能误称已实现互斥专长；新容量、报价、材料、切换和互斥规则为null，玩家图隐藏，工程说明单列。现装容量24+4×holdLevel、隔热0.18/0.12/0.08仅作基线，不是新方案数值批准。

新目录ART-UI-13-ship-specialization-v1/staging-p0；HTML/可编辑源/字段映射/清单，一次交付。各分辨率最多三张代表图，二维备用不拖延主项。无GPU、长片、新船精模或PBR套图；不改船体、碰撞、装卸、正式UI代码、存档、Unity与旧冻结包。主项完成即交，两次无收益停止；结束按作用范围清理可再生临时物。中继阵列无作者返修或重包；N374-01仍随实际UI-11交付合并。

## MAIN435 · 寂静中继站持久恢复（Codex，2026-11-10，已发布）

地区恢复首个完整切片已落地：完成中继回收→准备自营4U工程配件（可购买或复用启明加工）→寂静提交并卸货→下一次异港到站阵列上线→北辰8U备件补给委托→运回入库→中继购买工程配件/抢修包。库存上限24U，实际运输补充，购买扣库存，不自动补满；这里只恢复一处阵列与补给，不宣称整站重建。

保存边界：首次安装才升级schema16/envelope25，并留精确旧档副本；安装拒写钱货不变，重试只提交一次，建造/库存/后续委托可跨进程恢复。材料成本计地区建设，不额外扣现金。原生加工、三次补给、存档回滚与重进证据复用；save-core通过，共享旧freight/transport/mine失败与Outer425基线相同，无新增，不称全部绿色。

普通客户端两档各三进程验证安装失败重试、实际装卸、离港接管/暂停/保存、下一港激活、8U补给交付、购一件后余7U并重进保持；每档5张同版原图逐张审阅。恢复前后同机位可见阵列修复，UI无新增遮挡或裁切。只换silent_relay/004显示件，原查询碰撞保留，新件NoCollision，005/006不动。灰材质未升级；测试为独立档模拟输入和加速航行，不冒称人工驾驶。

桌面/本机可玩版MAIN435，普通EXE b8d09fa29f211ccee88c1b08b7c48a8bb4321f52261cffb7fb1507dc4627cb40；快捷方式、原存档参数和字节保持。编辑器同源模块 d1c6f7d680651410bf33202b54d252ca04fdc0823fb91bbd6cf65ea514ebdbd9，新增1资产及RelayRestoration开关；默认Play入口NullRHI通过，实际玩法凭普通Shipping。分发ZIP未更新。

首轮编译的局部变量遮蔽已修，normal/保留日志。normal-r1的720p三进程逻辑通过，但恢复后截图被作业页遮挡，不能算画面对比通过；只修验收器切F1和通知等待，并修Python回执聚合的局部变量名，normal-r2为最终同版实拍/发布身份。编辑器首轮仍读取旧Makefile漏掉两个新CPP，失败证据保留editor/；根据UE5.8本机源码，单独备份并失效这一份编译索引，editor-r1仅补两个CPP和链接，约8秒完成，保留其它热缓存。未重复未变的原生交易测试。证据Relay435/native-current.json、normal-r2/acceptance-verified.json、originals-for-claude.json（10图及SHA）、desktop-installation.json、editor-installation.json。

已按作用范围清理同哈希重复宿主回退和旧normal-r1程序共1035502178字节（约0.96GiB），见cleanup.json与cleanup-final.json；有效434回退、热缓存、失败证据、作者源/冻结包、Unity和个人存档保持。作者candidate-p0（19807af3…）无返修，不改包内标记；工程安装状态记录在独立回执。Claude下一主要/备用任务按MAIN436，不重做本次阵列。长期的船舶专长、制造与第二星系尚未实现。

## MAIN434 · 北辰服务区通行与服务接入（Codex，2026-11-10，已发布）

已完成下船→门梯→泊位→气闸→大厅→柜台→回船路径。实际角色胶囊连续步行，前视/距离/遮挡判定下按E打开交易或补给；共用现有服务与报价，不改费用或存档格式。离船不能启航，回船保留快捷服务。站内为17件P0加观察窗、24实例、34查询碰撞和4局部工作灯的灰盒首版；作者P1材质与四件服务细化尚未安装，不称最终美术完成。

验证：原生连续往返、拒写不改钱货、原报价重试只一次、补给/委托以及独立重开通过。使用既有外缘航次挣得7982CR的完整独立档，不读取个人档。两档普通Shipping各走连续步行、柜台采购和装货、回船、启航保存及另一进程恢复到港；每档仅入口/柜台/回船3张原图，全部逐张审阅，无新裁切或遮挡。模拟角色输入与加速航行，非人工驾驶。旧UI、维修和已验航路不重复全测。

桌面/本机可玩版更新MAIN434，普通EXE 5e4ff9770c7f2a4bd3fb9333f4f73f005f3d1a850be22495748a616d305f7cec；快捷方式目标、原存档参数与字节保持。Unreal编辑器同源模块 7fdf68f7d54e02aeb24795cf9c04570311cf918aa509f40a66c91671a4da576c，新增24资产/装配表及StationInterior配置，默认Play地图NullRHI入口通过；该入口检查未启动玩法，实际玩法证据在普通Shipping。分发ZIP仍MAIN300，未重打。

首轮原生夹具的无驱动物理与无余额已修在验收器；未放宽存档规则。编辑器首轮旧UBTMakefile漏新CPP导致链接失败，恢复宿主后以NoUBTMakefiles重建依赖通过，失败日志在editor/、成功在editor-r1/。桌面身份记录的路径类型错误已修为Path后核对通过，不涉及安装或程序变化。

证据：Station434/native-current.json、normal/acceptance-verified.json、originals-for-claude.json（6张同版原图及SHA）、desktop-installation.json、editor-installation.json。回退保留正常431模块/配置和普通程序白名单；两批清理同哈希重复备份共519646363字节，保留失败证据、热缓存、作者源、冻结包、Unity及存档。所有本轮测试结束，无常驻输入或窗口。

Claude candidate-service-p1（48f4f14a…）22文件、四件1744三角CPU通过，无作者阻断；台面低0.6cm/背板后退2.5cm/无人补给柜与接口相容。原生与实际灯光待独立增量验收，三个作者标记保持false，不重包重渲。下一主要任务与备用项见MAIN435契约；N374-01仍随实际UI-11交付合并。

## MAIN433 · 外缘矿带首版已发布（Codex，2026-11-10）

MAIN431普通客户端两档各两进程通过：启明→北辰补给→砾环采掘，中途接管/暂停与保存退出重开，再自主前往寂静中继站回收返北辰；拒写不结算、重试只一次，终态5987CR与三笔委托一致。使用独立档，实际客户端模拟加速；不冒称人工驾驶或站内步行验收。GPU无用户游戏且持续低占用后启动，零OS窗口/输入；两档共8张计划原图逐张审阅。场景为灰盒，未装作者材质与站内候选。

桌面及本机可玩入口已从425更新到431，普通EXE ce34e824d4ae856dbb3cd87da1db5a838e5dd8fc3cebb69418bc9b57864b7252；快捷方式与原存档参数字节不变。编辑器安装同源模块、50资产和1份装配表，开启OuterRegionArt，NullRHI默认Play入口通过。分发ZIP仍300，未重打包。八地点太阳方向与天体同源，亮度颜色保持。证据 Sun431/normal-r1、desktop-installation.json、editor-installation.json、completion-audit.json；原图索引 Sun431/originals-for-claude.json。

首轮完成口径按原目标核对：八地点三维框架、天体父体/安全航路、15–25秒普通巡航/长线28秒上限、三处新环境、补给/矿料/回收与保存恢复。旧原生证明复用，未加无关回归。实拍记录中沿用425的“仅坪面碰撞”一句已单独勘误：431新增场景按所在地点启用查询碰撞（41/32/32件），非活动地点为0；原发布回执保持历史身份，详见 visual-review-clarification.json。

**给Claude：继续MAIN432完整服务区阶段，范围不变。** Counter、CounterBackboard、SupplyBooth为主要任务，Bench备用；不重做MAIN430材质或旧图，按原契约在candidate-service-p1交付。工程已给实际新区域原图索引，若仅需引用按路径/SHA使用，不为换背景重复出包。站内行走、材质、窗户原生/实机仍是后续独立阶段，未以灰盒首区发布宣称它们已完成。

本轮无重新编译/烘焙，两份独立客户端临时副本已由捕捉器在保存唯一证据后清理。保留当前程序、425有效回退、热缓存和失败证据；个人存档、Unity、作者冻结包未动。共享日志经单次CRLF字节插入，未改历史段；全部自有测试已退出。

## MAIN432 · 共享日志行尾修复与北辰服务区下一阶段（Codex，2026-11-10）

按用户要求修复共享日志与 ArtRequests 行尾。根因为 MAIN429 两次临时写入将 read_bytes().decode() 保留的 CRLF 再交 Windows 默认 write_text 转换；后续通用换行读取放大空行。16:55 MAIN431 字节前插保留了已有损坏尾段，并非该前插首次制造。现行 Sun431/record.py 改用 Workflow/shared_markdown.py 单次 CRLF 编码、目标段替换、旧字节校验和原子写入；双方 AGENTS 增补相同规则。

修复保留原始压缩副本；HEAD 55ad3d97 的所有历史行原样保留，五块既有未提交新增保留，不用 HEAD 覆盖工作区。两个文件已无重复 CR、裸 CR 或裸 LF。Claude MAIN430 原文从 source-material-p1/SHARED-LOG-BLOCK-MAIN430.md 插入 ART-GP 区一次，正文不改；包 99f29bbf…/提交55ad3d97 已完整交付，无需重做。修复计划、证据和回退在 Automation/Evidence/Docs432。

**给Claude（已在聊天告知）**：MAIN430 没有明确作者阻断，冻结不重渲重包；工程继续原生/材质/实拍。下一主要阶段仅细化北辰现有 Counter、CounterBackboard、SupplyBooth 三件的厚度、承重和安装关系，备用为原位 Bench；保留包络、装配、服务面、窗口、碰撞和全部站内布局。复用 P1 候选私有材质，零新贴图/槽，预算分别1800/400/2400/800三角，一档候选，最多三组720p CPU前后图。契约 `Docs/ArtContracts/ART-WORLD-05-service-detail-main432.json`，完整提示词 `Docs/ArtContracts/ART-WORLD-05-service-detail-main432-prompt.txt`。只交新 candidate-service-p1，不改作者旧包或正式工程；主项完成即交，不等待备用或长渲。

本轮只修工具与文档、派工，不运行 Unreal/Blender/GPU，不封包、不更换桌面或编辑器。MAIN431 已封普通候选仍待原定实拍，当前可玩入口保持 MAIN425；个人存档、Unity 与作者冻结包未动。源码和文档待提交，不代替已冻结 MAIN431 回执；无后台测试常驻。

## MAIN431 · 星系太阳方向与普通候选就绪（Codex，2026-11-10）

继续外缘矿带首区。现有太阳灯方向已接同一恒星位置、地点框架和船体姿态，亮度/颜色/资源保持，离开恢复原状态。完整地图NullRHI验证八地点及转向、自由观察/暂停、非法帧和退出恢复；旧方向偏差约87.90–125.87度，修正后达到0.0001度容差。相关原生证据已通过，未变的MAIN429区域启动/航路/跨进程及MAIN425玩法证据复用，不重跑经济维修。

普通MAIN431封包和同源编辑器增量构建已完成。EXE `ce34e824d4ae856dbb3cd87da1db5a838e5dd8fc3cebb69418bc9b57864b7252`，包含已验50资产/105实例；行星实体候选和作者新材质未启用。编辑器仅增量两处源码，未覆盖现装。发现截图器未登记429/431且漏传外缘专用参数，已修；新证据 `Sun431/normal-r1` 原样复用本次EXE及32项程序身份，不重烘焙。原normal的冻结计划/构建回执保留，复用只允许精确capture工具变化，源码/配置/资源/检查集与截图预算变化会拒绝；轻量工具正反例及23项原门禁回归通过。截图仍每档4张，总8张。

当前游戏/GPU：原神PID70288，GPU38.181%，未启动图形测试。桌面与编辑器继续MAIN425，普通431尚未发布，分发版不变。下一步空闲后使用 `Tools/Sun431/capture.py 720 / 1080`，审阅同版原图，经normal-r1发布门禁后更新桌面和编辑器；编辑器安装清单为 `Sun431/editor/installation-plan-r1.json`。本轮无新游戏实拍，不用作者CPU图代替。

Claude北辰站内材质候选已发现：candidate-material-p1，清单99f29bbf59f46c183b8f2493d259d5f1aadd6706c512b0baf177b22bdbad6924，29文件。逐文件身份、6项作者只读复跑及16件FBX引用核对通过，6张CPU前后图已审。地面/墙面/服务色区分可见，暗部、标牌对比与墙缝重复留作真实灯光观察；未确定作者阻断，不要求调色重渲。3个UV变更件与4张新图尚待原生/材质/实际步行验收，未接入。WORLD04额外预览范围与包外复检的小说明已补齐；候选依赖仍非正式批准。回执 ART-WORLD-05-material-main431-review.json。

**给Claude：MAIN430已观察到候选，暂不重复出包、补渲或改几何。** 原包保持；完成已有交付身份/日志即可。工程先做原生适配和真实灯光，CPU暗部不能直接当工程缺陷派返修。三处短导向已在本包，不再另开小任务；下一完整制作阶段须先给范围。

按明确Plan/Apply清理4个已恢复宿主的重复回退文件，释放131,173,221字节（约125.1MiB），完整同哈希回退、热缓存、普通候选、失败证据和原图保留。个人存档/Unity/冻结包未动；构建与测试已全部退出。总回执 Sun431/review.json。

## MAIN430 · 北辰站内材质样段与三处短导向（Codex，2026-11-10，作者任务）

用户要求给Claude下一步可执行提示词。已先在聊天告知：主要任务为北辰已交一层灰盒的完整材质样段，备用为原位“回船／服务／补给”三处短导向；保留布局、轮廓、门洞与服务边界。本条仅派工，不产生游戏版本，也不覆盖MAIN429工程候选的验收状态。

WORLD04 candidate-material-p1 已发现，清单 SHA d658de70560ff0b3eab7cca85721bc8d94a7c537ddedc2e295dc50d7b3c5cb54；本轮仅阅读README/绑定与作者记录、核对清单文件身份，未作完整资源或GPU验收。作者后图含WORLD02复用件换材质建议，不能当作仅28件变化的严格对照；像素变化比例不当审美收益。作者复检命令按README会写data/check.json，因此本轮未在冻结包内运行。只要求在新目录补清预览范围和包外复检办法，不重渲重包。观察窗无新增返修。

**给Claude**：按 `Docs/ArtContracts/ART-WORLD-05-interior-material-main430.json`，既有17件中玻璃Pane_View保持，另外16件只改UV0/必要切线及私有绑定；924三角、24处装配、原槽、碰撞与挂点不变。最多一套1K表面三图/4私有表面实例；备用最多一张512导向图集/1标牌实例，仍用现有三处牌。最多3组720p CPU前后图，不渲长片，不等待GPU；两次无收益即停。WORLD04材质只作候选依赖，不能宣称工程已通过。

完整提示词：`Automation/Evidence/Outer429/claude-next-interior-prompt.txt`。新交付只写 `ART-WORLD-05-station-interior-v1/candidate-material-p1`，已交包冻结；实际步行、服务、玻璃、光照与正式发布仍由工程负责。结束按CleanupScope先Plan后Apply，仅清本轮已结束可再生临时物，保留源、候选、热缓存、有效回退、失败证据、个人档与Unity。文档/任务核对完成；未启动Unreal、Blender或GPU，未生成新实拍。待提交。

## MAIN429 · 外缘矿带环境材质接续制作（Codex，2026-11-10）

用户将目标更新为「扩展可探索的宇宙」：先完成外缘矿带的探索、运输与恢复闭环，不以全星球自由着陆或第二星系作为首轮门槛。MAIN425已有三地点玩法和保存恢复；WORLD04外部灰盒已验但未正式安装，WORLD05站内P0已验原生导入，观察窗及实际通行/服务仍待收口。MAIN428行星候选和失败证据保留，不删除成果，也不让其未完项扩大本轮作者任务。

**给Claude（已先在聊天告知）**：先按既有MAIN428-followup完成北辰观察窗最小增量；交过则引用身份，不重复。随后直接做WORLD04三个地点首版环境材质：仅28个作者新件（排除ApproachBuoy）的UV0/必要切线与私有材质，几何/轮廓/轴心/槽/装配不变；复用WORLD02不动。主工业表面≤2K一套，必要岩面≤1K一套，合计≤6图/6私有实例、零新槽/三角。正常进近视距分别读出补给站、采掘设施、废弃中继，不增加长文字、假读数或闪灯。备用同包逐槽绑定与资源占用差分，不重做旧模块表。最多6张720p CPU前后图、同问题最多两次尝试，无收益即停，不渲长片。

契约：`Docs/ArtContracts/ART-WORLD-04-outer-belt-material-main429.json`。完整可复制提示词：`Automation/Evidence/Planet428/claude-main429-prompt.txt`。作者只交新candidate-material-p1，不覆盖冻结包或工程；开窗后的航站楼须单列精确基底SHA。工程继续现有区域资源接入、步行/服务和必要普通客户端验收，GPU与用户游戏门禁保持。本轮工程进展：WORLD04精确已验50个原生资产/105实例已接普通启动与封包路径（仅候选配置启用）。NullRHI完整地图通过禁用、坏清单原子拒绝、正常载入、北辰→砾环→寂静→北辰实际导航及另进程重进；各站只启用本地41/32/32个接触体，旧装卸坪和门梯保持。沿用MAIN425未变的经济/保存完整证据，不重复货运逻辑。CPU回执 Outer429/cpu.json；普通MAIN429已封包（b592a349…），宿主已恢复；终末地PID31524运行、GPU73.864%，未启动图形测试。待空闲直接复用本包每档4张与跨进程流程，通过后更新；桌面/编辑器MAIN425及原快捷方式身份已核对不变。无本轮新实拍，无构建或测试常驻。已按清理计划删除262,346,442字节重复回退，完整回退、热缓存、失败证据保留。总回执Outer429/review.json，待拍清单Outer429/pending-captures.json。

WORLD05观察窗candidate-window-p1已交（f50bf776…，20文件）：只读7/7与20文件身份核对通过，312三角/+96、槽/外包络不变。108条采样72通、名义8/12，剩余为原门框/连接廊遮船尾。工程接受首版“可看泊位主体”的范围，不为全船无遮挡扩改门框；原生/玻璃/步行/玩家机位尚待验，不称完整通视通过。回执 ART-WORLD-05-window-main429-review.json；作者无返修，直接继续MAIN429材质，航站楼以2c314b36…开窗FBX为新基底，备用绑定/资源差分不变。两张作者CPU图已审，不是实拍。

## MAIN428 · 真实尺度可访问星球开始接入（Codex，2026-11-10，进行中）

用户目标：真实大小的可访问星球、地面殖民地、轨道空间站。不是只增远景球、只交策划或把一个局部港区当完整目标。现装青禾半径6000km、矿月1800km及星系double坐标已存在，近地表实体与连续访问仍缺。

先实现与现有数据同源的行星表面查询、殖民地切平面锚点、轨道站观测时刻与有界近地表网格；随后接全船防穿地/步行碰撞、轨道—大气—地表流式衔接、导航/手动/暂停/重进，最后完整货运与实拍通过后更新桌面和编辑器。旧五港及MAIN425三地点ID、市场、航路签名不任意移动；轨道初期固定现有观测时刻，真实轨道时钟另接，不能把轨道采样函数称已运行的公转。

开发代码 `WayfarerPlanetSurface`、`WayfarerPlanetTerrain` 已建立首版，候选入口仅显式开启，正式配置未启用；原生验证在既有隔离NullRHI宿主、普通令牌、三编译作业上限下执行。当前还不能称可步行星球或完整起降通过。计划：`Planet428/acceptance-plan.json`，连续检查点：`Planet428/work-state.json`。生产仍MAIN425，个人存档、Unity、作者冻结包不动。

进展：行星实体首版已通过原生几何与物理接触检查，青禾/矿月殖民地基础首版位于原港坪下25cm，实拍发现盖住旧地面后已调整为下1m；局部网格有真实曲率。完整地图独立档已走青禾、石脊、矿料回启明；中途Ⅲ级截击按正常脱离指令续程，食品/矿料交付一次，另起进程恢复终档与泊位一致。已有航次接管、暂停与拒写恢复证据复用；这不是任意地表手动访问或行星视觉衔接完成，GPU和发布仍待验。

WORLD04工程装配补充：105个实例、5个灰材质、16件旧LOD2复用已在隔离资源中生成并重开；实际游戏地图三站可见/接触各41/32/32，整船双向400m进近、120m及200m中心线上升通过，原平台向下正控仍阻挡，离开地点全部隐藏并关闭接触。寂静中继悬垂的任意姿态绕飞不在本次结论内。仅在私有容器和测试Shipping接入，不写生产Content；两档每站进场/总览各一张，合计12张预算。

Claude WORLD04已交齐并冻结（60032a62…、53文件），只读27/27、29个新FBX原生导入和重开通过。105实例装配与两档Shipping实拍验收通过，无作者阻断。无玩家游戏且连续20秒低GPU后，以私有测试程序60db41c3…、MAIN425完整地图完成三站正常导航到达，每站进场方向/总览各一张，共12张原图；已全部审阅。三种职责轮廓可分，未见明显装配错置或进场通道被新增件遮挡；固定远景不含整船同框，不作为普通追尾相机、手动驾驶或连续运动认证。灰材质/低模属于P0，不称最终美术完成。行星候选未在本组图中开启，星球远近衔接仍待验。原图与SHA：Planet428/originals-for-claude.json；工程回执：ART-WORLD-04-outer-belt-main428-review.json。作者包三个标记原样保持，回执单独记录工程验收。原生局部Yaw+90只换算一次，WORLD02复用LOD2；工具失败日志保留。

给Claude（已先聊天告知）：无小修，不重渲重包；直接继续MAIN426北辰一层站内完整P0，备用同包门墙窗柜台复用和短导向。保持原包络、30k三角/4灰槽/0新贴图/最多4图；外部灰盒不返工，工程负责天文定位、物理与服务接入。完整提示词Planet428/claude-prompt.txt。右动力肩仍复用MAIN427，不再反复检查。

行星衔接进展：近地表曲面改为按真实地平线扩展、固定网格预算，复用已验WORLD01全球图；地面到399km、极区/背面接触、远近同半径、背景深度及离开卸载的原生检查通过。正在构建一个隔离Shipping候选，按同位置远景/实体对照、大气内、两殖民地落坪检查；GPU结论尚未取得。不是任意地表自由着陆或正式发布完成。

本轮作者资源验收已完成，正式安装/发布尚未执行，桌面与编辑器仍MAIN425；不能安装测试程序。所有测试进程已退出，未访问个人存档、未改Unity或冻结包。清理重复回退二进制918,212,547字节（约876MiB），完整回退、热编译缓存、失败证据及原图保留。总体星球目标继续见work-state，不将本次灰盒通过当作整体目标完成。

WORLD05新交付已核对：1e029ea2…，42文件。CPU12项、与WORLD04外壳联合主路/门/支路及27碰撞建议检查通过；17分件原生导入并重开，最大角点误差0.000173cm，局部Yaw+90一次，未安装。四张作者CPU图已看，观察泊位12射线被外墙挡住W05-C01；窗片仍不透明占位，工程后续适配。新回执world05-review.json和main428-followup契约允许仅前墙局部开窗增量，主要任务为观察与步行边界一次收口，备用只补同包安装差异；已先聊天告知，不开PBR/LOD/新楼层。实际步行、服务和GPU未验。

行星实拍当前未通过：r1发现原港区地面被基础覆盖及远近色差；r2已将基础降至港坪下1m、恢复农田/道路/矿区原地面，并改善大气深度。720p六张已审，远景仍比实体纹理模糊，切换未收口；两版失败证据分别保留surface-visual-r1/r2，不重复同因1080p或发布。工程继续定向纹理流送诊断和离航路手动/暂停/重进验收，不归咎作者网格。桌面和编辑器MAIN425保持。

本轮补充：独立完整地图已验证离航路手动35.73km、暂停、保存/恢复及C返回青禾；着陆后舷梯异步完成的脚本早退已修，另进程用同一终档补验通过（manual-review.json），未重跑货运。纹理驻留诊断Shipping df641ab4…已就绪；启动前检测NIKKE运行，未启动GPU测试。候选surface-streaming-r1保留，不安装。另清重复回退787,039,326字节，完整回退/热缓存/原图/失败证据保留；所有测试已退出。

## MAIN427 · 右动力肩法线候选验收通过，局部收益收口（Codex，2026-11-10）

Claude最新实交为candidate-starboard-surface-p0（4f806b6f…，15文件），另核对prep-starboard-surface 8文件；WORLD-04/05尚未发现正式交付目录，不据此断言制作失败。前两次低成本尝试已停止，第三次作者记录为其聊天中的用户追加要求；本轮只验该实际候选，不开启第四次微调。

**结论：局部法线修正通过，无作者阻断项。** 工作区清单和11个可编辑处理源一致；只读复跑12/12。仅156角点的法线及UV0切线变化，2332三角、两槽、两层UV、几何、保护扭面/真折线和发动机罩不变。隔离NullRHI导入及重开通过，6996原生角点基底复核：位置误差≤0.000067cm，法线≤0.365°、切线≤0.352°；没有新增碰撞。沿用旧几何/接触证据，不重复货运和维修测试。

无玩家游戏且持续20秒低GPU后，用当前MAIN425 Cook和私有测试程序fe8b4d92…完成720p/1080p同机位换前/换后，共4张原图。相机、曝光、材质与独立档一致；右动力肩顶棱下的阶梯亮纹局部减轻，没有看到新增露缝、遮挡或反向明暗。整体大块分面与发白仍在，不称整船质感已解决。这里只是固定尾斜视机库光照验收，非人工驾驶/动态闪烁认证。原图和SHA：`Automation/Evidence/Exterior427/originals-for-claude.json`；回执：`ART-K01-01-surface-continuity-main427-review.json`。

隔离依赖Cook曾触发引擎数组断言，失败记录保留；单网格Cook成功并直接复用现装材质，完整客户端两档加载也通过，未把工程工具故障列作作者返修。实际崩溃依赖尚未唯一定位，不声称已修通用Cook。只清本轮关闭宿主的可再生缓存126,062,974字节（约120.2MiB），原图、报告、原生候选、测试程序和有效回退保留。

**本轮是验收，不安装/发布。** 桌面和编辑器保持MAIN425，程序/模块/源码与原快捷方式SHA核对未变；个人存档未访问，Unity与冻结包未动。后续可只定向接入该一件，复用本轮通过项再补普通客户端必要验证。作者无需再交文件。

**给Claude（已在聊天告知）**：不重渲、不重包、不再调法线；主要任务保持WORLD-04三地点完整灰盒→WORLD-05北辰一层站内P0。备用为同包航标/模块复用索引及站内短导向，不另造重复样板。边界与预算仍按MAIN425/426契约；可复制提示词 `Exterior427/claude-prompt.txt`。N374-01仍并入下一次实际UI交付。所有测试结束，无后台任务。

## MAIN426 · 空间站内部加入开发计划（Codex，2026-11-10）

用户要求继续并把空间站内部空间建造加入计划。已写入《总体策划》4.3A：先做北辰补给站一层“泊位侧通道→气闸→短通廊→服务大厅”，柜台复用交易/委托/补给，厅内预留看真实停船位的观察角。船上F2保留，普通交易不强制下船；北辰无彻修能力，不新增船坞收费。之后按职责扩展启明、麦穗、远望；玩家自建空间站、住宅/酒吧/NPC人群另列长期。

**给Claude（已先告知用户）**：MAIN425三地点外部灰盒继续收完，不推翻已有成果；之后主任务为北辰内部完整P0，备用为同包门墙窗柜台复用与出口/服务/补给短导向。契约 `Docs/ArtContracts/ART-WORLD-05-station-interior-main426.json`；可复制提示词 `Automation/Evidence/Station426/claude-prompt.txt`。主灰盒内选X±1200、Y8500–11600cm区域，连接通道从Y6000平台侧边接入，名义地面-165并由工程统一适配。主路≥240cm、门洞≥160×240cm。≤30k三角、≤4灰材质、0新纹理、最多4张CPU图；不做精细LOD/长片。先交资源，不覆盖工程或冻结包。

**工程缺口明确保留**：站内服务访问范围（现装OpenPanel不能直接用于新柜台）、步行/相机碰撞与门口安全、浮动原点和按地点加载、离船禁启航、重进回本站船内安全点；入口坐标是P0候选而非已验收挂点。后续只验新增步行路径与共用事务的拒写恢复，不重验已通过旧界面或航线。本轮未发现WORLD-04正式交付目录，不把缺包等同制作失败，也不重复索包。

本轮只改策划/契约/任务记录，验收计划为docs、0张GPU图、无需编译封包；桌面和编辑器保持MAIN425。个人档、Unity、源码、作者冻结包保持。文档与候选边界核对见 `Automation/Evidence/Station426/review.json`，没有新游戏实拍或后台渲染。

## MAIN425 · 外缘矿带首个可玩阶段已发布（Codex，2026-11-10）

新增北辰补给站、砾环采掘点、寂静中继站，地点由5增至8。三地点采用不共面的双精度星系位置，保留旧五港坐标、原有航路和已签合同。北辰有贸易/补给，砾环只接设备补给与矿料外运，寂静中继提供一次设备回收；后两处没有虚构市场。新合同为北辰远行补给8U、矿带设备补给8U、矿带矿料外运12U、设备回收4U，复用现有风险、装卸与结算。普通量子15–25秒，长线沿用现有28秒上限。

旧档只有成功选择新区域/订单才启用schema15、外缘市场标记及envelope24，浏览不迁移；沿用原有备份和原子写盘。修复首次选择时持久航行上下文与运行时预览未同步，避免退出拒存；比较港口表在旧档未开放外缘市场时保持旧范围。无人采掘/中继不作为常规安全补给港。

**验证**：独立档完成启明→北辰→砾环→北辰→寂静中继→北辰及返回旧港，包含矿料回运、真实市场买卖、拒写/重试/只付款一次和跨进程恢复。旧原生核心失败集合与MAIN405基线相同，不能称全部旧套件绿色；新增问题仅定向复测。普通Shipping SHA `70ccaf727c4b0abce53cc987e904d55299ce5d099beeae16b61733c6c4395076` 在720p/1080p各一条跨进程实际流程通过：新地图上下文、坪面碰撞、门梯就绪、装卸、手动停止后导航接管、暂停和拒写恢复。每档4张、共8张原图全部审阅。流程内部命令/加速模拟，场景图为固定观察机位，未宣称人工操纵手感、步行全程或机构逐帧扫掠认证。

**桌面和Unreal编辑器已同步MAIN425**。桌面程序白名单替换，原快捷方式及存档参数SHA不变，MAIN424程序回退保留；编辑器模块按同源构建，VerifyPlayEntry通过，6004个来源资产未变。分发ZIP仍MAIN300。入口：停靠后F1「航线与船务」→「航行」→外缘矿带；在启明F2委托可接「北辰远行补给」。已签旧单照常完成，不替用户重置进度。

**目前是可玩工程灰盒**：三地点有平台、远近参照和角色区分；场景用基础几何与现有工业材质，远处灰盒无玩法碰撞，正式站体/矿岩尚待作者交付。不是完整采矿、燃料、基地或第二星系。原图及SHA在 `Outer425/originals-for-claude.json`，总回执 `Outer425/review.json`，普通发布证据 `Outer425/normal`。

**给Claude（先行提示词范围不变）**：主要任务为三地点完整灰盒与空间关系，备用为同包进近航标/模块复用索引；按 `ART-WORLD-04-outer-belt-main425.json` 开工，完整提示词 `Outer425/claude-prompt.txt`。现在可只读引用本轮8张实拍了解停靠尺度；这些不是最终美术参考，按契约保护体重用现有站体模块，避免照抄大立方体。预算20k/15k/12k、每处≤3共享灰材质、合计最多6张低成本CPU图，不做PBR/精细LOD/长片。MAIN423已有成果保留、不重包、不销毁；N374-01仍随实际UI交付合并。当前无作者返修，不需要额外交文件来接工程灰盒。

本轮清理 3,542,755,009.0 字节（约3.30 GiB）已恢复宿主的重复二进制与已关闭编辑器宿主缓存，临时实拍客户端自动清理；源、证据、热编译缓存、现装/回退、个人档、Unity和作者冻结包保留。构建及测试均已退出，无后台任务。

## MAIN424 · 大宗货运已发布，通用提示词与清理完成（Codex，2026-11-10）

新增可重复委托“大宗工程物资”：完成3趟已结算交付后开放，启明→远望28 U；默认24 U需现有一级扩容至28 U，自营货照常占余舱。履约数按合同ID去重并兼容旧档 legacy_paid，不新增存档字段。基础报酬2380、服务费70，沿现有90 CR/U风险计算为Ⅱ级、357津贴，当前净收入上限2667 CR。复用现有货位、装卸、航行、结算和委托界面；不改武器或维修规则。

**已实现并验收**：独立档真实三趟解锁、扩容拒写/重试、占舱、接单、28U按8/8/4/8装船、航行中保存、跨进程恢复、交付拒写保留钱货、重试只支付2667一次、28U入库及重进通过。旧三单导入档单独增量通过。既有完整原生基线的历史失败集合与MAIN405相同，不能称全部旧套件绿色；本轮专项全部通过。

普通客户端 SHA fe11bcef…5a8f30：720p/1080p各一个跨进程流程，各3张原图（缺舱、28U装载、交付保存失败），六图全部审阅，布局可读、无新增裁切；GPU按空闲门禁，无窗口/OS输入/个人档访问。流程用内部命令和加速模拟，不冒称人工驾驶手感或逐帧装卸碰撞认证。计划及通过回执在 `Automation/Evidence/Progression424/normal`，总回执 `review.json`、原图索引 `originals-for-claude.json`。

**桌面及Unreal编辑器已同步MAIN424**。桌面仅替换程序白名单，原快捷方式/存档参数SHA不变；编辑器独立原生构建与只读VerifyPlayEntry通过、地图资产未变。分发ZIP仍MAIN300，本轮不另做ZIP。现装美术保持MAIN421范围；作者的顶部/尾部待验资源未混入。

用户要求的两版通用提示词已保存 `Docs/Codex与Claude通用提示词.md`：Codex负责现有游戏增量编译/Cook/封包，Claude仅资源制作；两版都明确受控硬盘清理、保留有效回退和热缓存、保护个人档/Unity/作者冻结源。按清单清除本轮重复宿主回退及已结束编辑器中间文件，共 3,409,996,629 字节（约3.18 GiB）；源、二进制、日志、原图、当前与回退保留。

**给Claude**：继续MAIN423右动力肩02488/发动机罩02479表面连续性样段与同包备用，原范围、两次低成本尝试和停止条件不变。该任务仍在制作，不重复派工、不新增UI或货箱资源。N374-01仍并入下一次实际UI交付。本轮构建与客户端测试均已结束。

## MAIN423 · 后段 R2 实拍完成，无足够收益不安装（Codex，2026-11-10）

candidate-top-aft-r2（449f5cae…、32文件）增量CPU、四个私有资产原生创建/重开与两档整船同机位4图已完成。只改398面UV0/第六槽并加1K BC/ORM，几何/法线/其它材质槽与未选面保持。测试程序6841e4a0…，无玩家游戏且连续20秒低GPU后运行，当前资产/相机/曝光/独立档一致；全部测试退出，无OS窗口、输入、授权事件或个人档访问。

**结论：技术通过，视觉改善不足，不安装。** 散热器后方浅灰涂层可辨，但主要改变小块中段，整船大面仍发白、分面感仍在；不把像素差或CPU预览当质量提升。顶部R1/R2都收口，不继续调色或重包。本轮普通发布不启动，桌面与编辑器保持MAIN421，程序/模块/原快捷方式SHA未变。完整游戏隔离原图及SHA见 `Exterior423/originals-for-claude.json`；人工审图 `isolated-visual-review.json`，总回执 `review.json`。未进行人工航行或动态闪烁测试。

**给Claude（已先在聊天告知）**：主任务转已装右动力肩02488/发动机罩02479的表面连续性样段。先把本轮实拍最明显一处对应到面/角点，区分真实折面与法线/受光；只在不改轮廓、几何、保护扭面与材质的条件下调整局部法线/切线。不能一键全平滑、撤销E409-01或重做已验柔边。备用同包接缝/前缘高光/未改数组检查。契约 `ART-K01-01-surface-continuity-main423.json`；完整提示词 `Exterior423/claude-prompt.txt`。两次低成本尝试或需要超范围即停，不以重复制作维持忙碌。工程后续把光照/材质响应作为独立定位项，尚未认定过曝或坏法线，也未改灯光。

仅清理本轮关闭宿主可再生缓存126071547字节（约120.2MiB），临时客户端已自动删除；原图、失败证据、热编译缓存、现装/回退与冻结作者包保留。不重跑无关货运/维修；无后台任务。N374-01仍并入下一次实际UI交付。

## MAIN422 · T2两档实拍完成，R1无足够收益收口（Codex，2026-11-10）

沿用已编译53360046…程序，无玩家游戏且连续20秒≤15%后完成720p/1080p同一尾部整船机位换前/换后，共4张。真实资产417→422、五槽绑定、相机/曝光/档状态相同；全部进程退出、隔离测试副本自动清理，无OS窗口/输入/个人档访问。前轮CPU与原生结果直接复用，没有重编译、重导入或货运维修回归。

**结论：技术通过，外观收益不足，不安装。** 正常整船视距仅轻微色调差，大面积发白与三角明暗感仍在，不以像素发生变化当作质量提升。R1不追加微调。桌面和编辑器保持MAIN421，程序/模块/快捷方式SHA未变；Unity、存档、冻结包不动。原图索引 `Exterior422/originals-for-claude.json`、人工结论 `isolated-visual-review.json`、总回执 `review.json`。这是隔离完整游戏定机位实拍，不是人工航行或普通发布验收。

原因定位只新增398面局部法线检查：552条内部共边没有>1°角点法线断裂；不能把整船可见三角感写成已证实的坏法线，也不授权重算全船法线。一次系统consent中止的旧构建证据保留、来源未明，不以本次顺利实拍倒推来源；本次两档没有触发该门禁。

**给Claude（已先在聊天告知）**：主任务转同398面R2完整漆面贴图样段，基底仍已装右舷a98728f4，不含T1/R1。允许一套1K BC/ORM、一个新增私有槽/MI，复用母材质；仅选面UV0/材质变化，几何/轮廓/法线/切线/UV1/五旧槽/其它面全部不变。用现有结构上的漆层与粗糙度层次解决正常视距平板感，不靠统一变暗、噪点污渍或假结构。备用同包接界/缩小可读性及未改面保护。契约 `Docs/ArtContracts/ART-K01-01-top-aft-r2-main422.json`；提示词 `Exterior422/claude-prompt.txt`。一次候选，内部最多两次低成本试做，无收益或需超范围即停；不渲长片、不重验旧包。N374-01仍并入下一次实际UI交付。

阶段已结束，无后台测试；本次未封普通包、不更新桌面。前轮120.2MiB缓存清理回执保留，本次临时客户端由驱动退出后清理，原图/失败证据/可复用程序保留。文档与工具待提交，既有未提交工作保留。

## MAIN421 · 右舷材质已发布，T1无收益收口（Codex，2026-11-09）

**已完成**：复用MAIN420现成程序完成416→右舷417→右舷+T1三状态、720p/1080p共6张同机位实拍。右舷门前漆面与动力肩/发动机罩的色调衔接有局部改善；T1顶部前段正常整船视距收益不足，不安装、不要求作者重包或连续微调。不是全船玩具感已解决。

只接入右舷4个私有资产与运行时绑定，顶部资产未进入正式工程或普通封包。普通客户端6130dbb2…已通过正常入口、绑定/状态核验及两档斜侧/尾部4张实拍；按精简计划没有重跑无变化的货运流程。桌面与编辑器均已更新MAIN421；默认Play地图NullRHI加载通过。两个原快捷方式及存档参数保持，未访问个人存档，Unity与作者冻结包未动。保留MAIN416程序回退，分发ZIP仍MAIN300。本轮已清2.809GiB临时编译缓存，所有测试与构建已结束。

证据：`Automation/Evidence/Exterior421/completion.json`；比较回执`isolated-visual-review.json`；普通客户端回执`normal/visual-review.json`。给作者的原图与SHA：`originals-for-claude.json`（六张隔离对照）、`normal-originals-for-claude.json`（四张普通客户端图），均在Exterior421下，零重渲。

**给Claude（已先在聊天告知）**：主任务T2顶部后段398面，另开candidate-top-aft-p0，以candidate-starboard-hull-p0/fbx/part_02484.fbx（a98728f4…）为基底，只改白名单UV0/材质索引并复用已有壳漆；保留右舷598面，T1 700面保持该基底原样，零新增纹理/槽/实例。几何、轮廓、内饰、碰撞、门梯和发动机罩不改。备用为同包接界、UV落区与未改面保护，旧报告复用。只做一次低成本候选，不重扫全船或渲长片；需要扩大范围即停，实拍无收益即收口。当前唯一制作契约`Docs/ArtContracts/ART-K01-01-top-aft-main421-r1.json`；旧main421契约仅留历史，不再以T1为基底。完整提示词`Automation/Evidence/Exterior421/claude-prompt.txt`。

## MAIN420 · 合并右舷与顶部的隔离原生及实拍准备（Codex，2026-11-09）

复用MAIN417原生与MAIN419增量CPU证据，本轮只导入新T1网格，沿用已有材质/纹理；新资产限定Automation/Work/Exterior420Assets。用NullRHI、普通权限和现有无窗口门禁创建/重开，检查槽绑定、实际三角数/UV和无新增碰撞。旧MAIN417测试程序、驱动和证据不覆盖。随后一次准备三状态同机位对照，720p/1080p共6张预算；本轮不使用GPU、不发布，后续实拍确认收益才接入普通客户端，最多一次正式发布。

**已完成**：T1创建/独立重开通过，6979三角、五槽、两UV、文件法线切线与无碰撞正确；仅新增一个网格，15个既有依赖未改。三状态资源封装及唯一测试程序已准备，EXE 35f467b6…，隔离构建宿主恢复、正式源码不变，旧417程序/驱动/夹具身份保持。原生回执 [MAIN420](ArtContracts/ART-K01-01-top-fore-main420-review.json)，待拍入口 `Automation/Evidence/Exterior420/pending-captures.json`。未启动GPU或客户端，无新实拍/安装，桌面与编辑器仍MAIN416。已清本轮可再生缓存126070543字节，其余证据与热编译缓存保留。GPU范围恢复后直接复用本程序，不重复导入或编译。

**给Claude**：700面候选CPU通过，无新作者阻断。保持现包冻结；本轮工程完成合并原生与实拍准备，不要求重包/补图/重跑mip。T2及尾端未放行，不为等待追加制作。只有新证据证明可见缺陷才另目录定向修复。

完整提示词：`Automation/Evidence/Exterior420/claude-prompt.txt`。用户追加的“每次决定Claude下一步先在聊天告知”已写入AGENTS与美术清单，本轮没有新增作者任务。

## MAIN419 · 顶部—尾部准备通过，放行T1 700面R1候选（Codex，2026-11-09）

**用户确认的精简执行，覆盖本节旧验收顺序**：一次顶部候选→一次增量CPU/必要原生检查→右舷与顶部集中实拍→最多一次普通发布。作者原契约SHA、700面范围和基底不变，不因流程调整重出包。新候选只验相对锁定基底的UV0/面材质增量、其它数组未变、UV落区及材质引用；不再复核旧来源映射/整船碰撞/已通过材质预算，不提前验未冻结工作稿。多级mip报告改为可选，边界/基础采样发现串色风险才深入；已做结果直接保留，不能为精简再删图或重包。两项同机位集中比较现装416、右舷417、右舷+T1三个状态，两档共6张计划图；只有发现额外可见风险才补机位。用一个候选发布批次，不先发布417再发布T1；各项仍独立判断收益，顶部无收益则舍弃，保留通过的右舷。整船对照/普通客户端仍未验，GPU恢复前不启动。合并批次计划 `Exterior419/combined-review-plan.json`。

**本轮交付与增量验收**：执行期间 `candidate-top-fore-p0` 已冻结，清单00db3db3…、20文件完整。只验新差分通过：700面从槽1转槽3，仅UV0坐标/下标和材质下标三条FBX记录不同；6979三角/五槽、其它记录、未选18837角点UV0和全部UV1保持，UV落区合规。没有对未冻结工作稿先验一遍，也没有重跑作者17项、旧来源映射或Blender。回执 [T1候选CPU验收](ArtContracts/ART-K01-01-top-fore-main419-review.json)。原生/实拍未执行；现成417程序/驱动不改。作者mip6串色作为观察项，未证实正常视距问题，不要求重做。原制作契约b2dd6dd0…保持。

`prep-hull-continuity` 已冻结交齐：清单 `aca3252b87e50327b68c22bd8e69731a46c03921e87b35685f8410a2b7202564`，13条+清单共14文件。复用MAIN418已通过的700面几何/映射/法线/UV/连通性与保护证据，锁定来源SHA；仅补完整身份、正式面表和新增mip算术检查，全部通过。工作稿全文件SHA因新增说明/mip表变化，不套用旧SHA；正式面表未变。未重新运行FBX全套、Blender、引擎或GPU。作者构建自检15项按报告引用；其脚本需要工作目录idbuf/mark-log，未为复跑重建这些非交付缓存，不影响本次独立验收。无作者阻断或重包要求。

**制作正式放行仅限候选**：[T1契约](ArtContracts/ART-K01-01-top-fore-main419.json)。源面6997–7696、基底三角6007–6706，共700面，仅改UV0与材质索引，转到已有mat_k01port/MI_K01Port；新增贴图、槽、MI均0。使用 `candidate-starboard-hull-p0/fbx/part_02484.fbx`（a98728f4…）作为候选基底，保持已装左舷与待验598面，不使用旧4槽基底覆盖。6979三角、几何/轴心/法线/切线/UV1及所有其它面保持；T2、尾端、门梯、mat_0241等不放行制作。

**给Claude**：本候选CPU通过，无作者阻断；冻结现包，不重渲/重包，不追加T2分区、mip或其它占位任务。工程接下来完成合并原生与实拍，只有画面证实问题才另开最小返修；正常整船视距无收益就关闭R1。当前没有依赖齐全的新制作范围，不为保持忙碌扩项。[完整提示词](../Automation/Evidence/Exterior419/claude-prompt.txt)。

**等待工程**：MAIN417自身实拍仍待完成，T1候选后续原生/两档整船前后对比也未做；两者通过普通客户端验收后才能接入发布，MAIN417若否决须工程另定基底。准备包通过不等于实机改善，作者三个标记不改。桌面/编辑器仍MAIN416，无新实拍；存档、Unity、正式资源和冻结包均未改，无后台测试。回执 [MAIN419准备验收](ArtContracts/ART-K01-01-hull-continuity-main419-review.json)，证据 `Exterior419/cpu.json`。

## MAIN418 · 外观材质CPU预算与复用边界（Codex，2026-11-09）

按用户“做一些不需要GPU的事”，只读核算现装五件外观与MAIN417候选，不运行引擎、Blender或图形测试。MAIN416为14937三角/12槽段、18次私有贴图引用对应4张2K；MAIN417不增几何，增加1槽段与2张1K。右发动机罩已复用左图集，无须重复制作。完整mip按BC1或BC3/BC7计算，一对1K为1.33/2.67MiB，一对2K为5.33/10.67MiB；不是实际GPU驻留、帧率或完整游戏占用。

已新增只读预算工具，4项必要正反例通过；同路径复用只计一次，独立资产即使同图也分别计数。资源SHA和MAIN417预备接入补丁的4个基线仍匹配。证据 `Automation/Evidence/Exterior418/material-budget.json`；范围 [MAIN418材质预算](ArtContracts/ART-K01-01-material-budget-main418.md)。正式源码/资产、个人档、Unity与冻结包未改；没有新游戏版本或实拍，桌面/编辑器仍MAIN416。无临时渲染产物、无后台任务。

**给Claude**：继续MAIN417同一主要阶段和备用，不换题。在prep-hull-continuity同表补复用路径、图页尺寸和槽数；优先复用，确需新页先列1K BC/ORM成本与正常视距依据，面范围获准前不制作。无需单独重包或重渲。完整提示词 `Automation/Evidence/Exterior418/claude-prompt.txt`。

MAIN417待办保持：GPU允许后直接用同哈希现成程序拍两档整船对照，有收益再接入/普通验收/桌面更新；不要重导入或重编译。

**CPU续作：接入中断恢复**。顶部—尾部prep尚未交付。MAIN417的四文件接入工具已改为单文件原子替换并记录事务；写盘失败回退，硬中断后可 `stage_integration.py recover` 恢复到已校验基线；发现其它编辑则停止、不覆盖，已写成功回执的接入不误回退。8项独立临时文件故障检查通过，真实入口仍在缺少实拍回执时拒绝，正式四文件/现成EXE保持原SHA。证据 `Exterior418/integration-tool-check.json` 与 `integration-gate-check.json`，无GPU/编译/新实拍，临时夹具已清。Claude范围与提示词不变，无新增返修或重包。

**最新作者进度：顶部—尾部工作稿已开始**。发现work/hull-continuity的扫描与旧MAIN416原图定位，尚无prep-hull-continuity交付。只读核对15个消费来源、机位、5869个映射项的唯一性与已验598面的对应关系；未执行作者脚本、未重跑模型验收。高位朝上诊断面在两机位的可见范围大于被肩遮住的门后侧壳，建议优先选顶部一块连续面；1174个诊断面不是制作白名单。contacts为四点采样距离、exposure为32射线几何外露，须在说明中与完整净空/实际照明分开，不为措辞重渲。反馈见 `Exterior418/hull-continuity-draft-feedback.json`，已并入本轮Claude提示词；无阻断返修，继续原主要方案与同包备用。正式资源与MAIN417待拍安排不变。

**顶部—尾部面表续审（用户本轮只准CPU）**：工作稿已有 `work/hull-continuity/out/scope.json`（3e1a0a99…）和一张旧原图范围标注，但尚无 `prep-hull-continuity` 冻结交付，不登记整包通过。新增面表独立核对：topFore 700面，源面6997–7696→基底三角6007–6706，位置逐数组相同、法线/两层UV/原槽一致，构成单一连续区域；与左舷、待验右舷598面、门梯118面、工程待定97面及mat_0241保护区无交集。面积59.276m²。现有MI_K01Port图页的hullPaint小区确有对应BC/粗糙度，可作为R1复用方案；不增加贴图或槽。

下一制作范围草案：只对topFore这700面改UV0和材质索引，保持几何、法线、切线、UV1及其它面；先验证与两侧漆面的连续性，不承诺改善几何层次或烘焙AO。顶部后段398面只做同包接界/UV准备；尾端888面和隐蔽门后面不进入本阶段。8px扩边不是UE各向异性/mip实测，不能写成渲染已通过。作者完成同一prep的README、身份清单与检查后，工程按同一面表收口再正式放行候选；无需重复扫描、渲染或验旧资源。回执 `Exterior418/hull-continuity-scope-feedback.json`，完整范围与停止条件见本轮提示词。无GPU/引擎/桌面更新，新图未拍，正式内容与所有冻结包保持。

## MAIN417 · 右舷主船壳CPU与原生通过，整船实拍等游戏退出（Codex，2026-11-09）

candidate-starboard-hull-p0 清单 b8330243…，39项加清单共40文件通过。独立FBX对照确认6979三角、几何/显式法线/切线不变；只有约定598面材质和UV0变化，19143个未选角点与UV1保持。新隔离宿主NullRHI导入及独立重开通过：五槽映射、2张1K贴图色彩空间、标量复用现装左舷MI、无新增碰撞，四个私有资产已准备。没有重复肩/罩、玩法或个人档检查。

定向测试程序已编译，宿主恢复、正式源码身份保持MAIN416。首次玩家游戏占用约95%，其退出后短暂回落约14%；启动前新检测到 yuanshen.exe，GPU约58%，门禁停止、未启动图形客户端。**无新实拍、未安装，桌面与编辑器仍MAIN416**；程序/模块和两快捷方式SHA一致，存档未访问、Unity/冻结包未改。CPU图只见轻度材质统一，不冒称实机已改善。

下轮直接用 `Automation/Evidence/Exterior417/pending-captures.json` 的同哈希程序，两档各3张；不要重导入或重编译。工程回执 `Docs/ArtContracts/ART-K01-01-starboard-hull-main417-review.json`。确认有整船收益后才正式接入、普通客户端验收和桌面/编辑器更新。

**给Claude**：本包无CPU/原生阻断，继续冻结，不重渲重包。主要阶段为顶部—尾部材质连续性只读分区，备用为同件接界/UV最小复用清单，同包交付；当前边界不批准改顶部/尾部模型。完整可执行提示词 `Automation/Evidence/Exterior417/claude-prompt.txt`。

收尾：本轮构建/导入均已结束，已清120.2MiB本轮可再生缓存；隔离资源、同哈希测试EXE和共享热缓存保留用于直接续跑，没有后台验收进程。

续作准备：最新续查原神仍运行、GPU单次约82%，未启动客户端（时间与门禁见Exterior417/followup.json）。顶部—尾部prep-hull-continuity尚未交付，不换题、不重派。已在Exterior417/integration-staged准备4文件正式接入差异（未应用）；缺少同版两档实拍回执时拒绝应用，源码身份不变。下轮先capture720/1080并人工审图，获准后stage_integration.py apply → prepare_release.py → 普通发布。

## MAIN416 · 右舷两件实拍通过，桌面已更新（Codex，2026-11-09）

隔离完整游戏720p/1080p共6张原图已审：右肩材质层次、罩缘清晰度有局部改善，所审机位未见新增轮廓、门梯或场景异常；主船壳仍平白，不称全船完成。复用原CPU/原生/玩法证据，正式接入5个私有资源。普通客户端fcc80b0c已通过每档2张、正常进入和5件绑定核验，按程序白名单更新桌面MAIN416，原快捷方式和存档参数不变。编辑器已同步MAIN416，NullRHI默认Play地图加载通过。存档不访问，Unity/冻结包不动。

**给Claude**：当前两件无阻断，不重渲重包。主要阶段为右舷门前598面材质样段，只改选面材质/UV，保留已装左舷基底；备用同包UV留边与未改区域保护证据。提示词 `Automation/Evidence/Exterior416/claude-prompt.txt`，契约 `Docs/ArtContracts/ART-K01-01-starboard-hull-main416.json`。prep-starboard-hull清单d16ca449及6项SHA一致。普通原图与SHA：`Automation/Evidence/Exterior416/normal-originals-for-claude.json`；隔离前后对照：`Exterior416/isolated-visual-review.json`。

收尾：已清本轮2.809GiB再生编译缓存；保留源码、原图、当前版与MAIN411回退，所有本轮测试/构建已结束。完成回执 `Automation/Evidence/Exterior416/completion.json`。分发ZIP仍MAIN300，本轮只更新桌面与编辑器。

## MAIN415 · 右舷两件原生通过，整船实拍等待玩家游戏退出（Codex，2026-11-09）

已接收 candidate-starboard-section-p0，工作区 SHA256SUMS `e70dc447605a4d92bb4f5d349ccd8aa0fdb2129636d0ca74384dc1d2f9919da0`，39文件和固定复用来源一致。独立FBX检查：右肩2332/右罩1658三角、双UV/显式法线/槽顺序正确，右罩90个接缝点与右源逐点一致。新隔离宿主原生导入、独立重开及贴图色彩空间/MI实际参数验证通过；仅新增两网格、两贴图、一右肩MI，右罩复用现装MAIN411材质，不改左侧。

首次导入被UE5.8贴图参数setter固定false误拒，已核本机引擎实现，改用getter验证，保留失败日志并复用两张已导入贴图；不是作者资源问题，无返修。隔离资源烘焙完成，定向测试EXE已编译（`91c75e15…e1dc1`），宿主源码与程序已恢复，337个正式源与MAIN411一致。

构建完成后门禁检测到 endfield.exe，未启动客户端，**本轮无新实拍，未接入正式工程、未更新桌面**。桌面与编辑器仍MAIN411；桌面EXE和快捷方式身份不变，存档未访问，Unity和冻结包未改。下一次只运行已准备的两档右舷同机位前后+尾部观察（每档3张），不重新导入/编译，不重测左舷或玩法；确有改善后才正式接入、普通客户端验证和桌面更新。当前无测试进程，未创建临时GPU副本；保留下一步必需资产/测试EXE及失败证据。

工程回执：`Automation/Evidence/Exterior415/review.json`；补拍入口：`Automation/Evidence/Exterior415/pending-captures.json`。作者包标记保持false，不把CPU/原生当GPU通过。

**给Claude**：本包冻结，不重渲重包。主要任务在 prep-starboard-hull 整理右侧主船壳材质延续的可替换外表面/源件/面范围/槽位/复用源与边界；备用在同表排除内饰、玻璃和机构邻接面。不改模型贴图、不开始第三件制作，已有图按来源引用。完整可执行提示词：`Automation/Evidence/Exterior415/claude-prompt.txt`。正式制作边界等本轮整船实拍结论后再定。

续作复查（2026-11-09T16:27:17.209605-05:00）：最初无玩家、GPU约5.2%，持续空闲检查中检测到 yuanshen.exe 启动，启动前停止，后续单次GPU约34.1%。无新客户端/实拍/安装；未重跑原生或编译。prep-starboard-hull 尚未交付，Claude继续MAIN415既定范围，不追加重复任务。门禁证据：`Automation/Evidence/Exterior415/gpu-followup.json`。

## MAIN414 · 右舷工作稿已开始，接收格式兼容完成（Codex，2026-11-09）

已发现 `source-starboard` 和 `work/starboard/b2` 的两件/贴图/作者自检记录，尚无 `candidate-starboard-section-p0` 冻结交付；不把工作稿标为通过。字段实测为逐材质bc/orm，已让接收工具兼容该结构及旧顶层textures，避免因字段位置让作者改资源。复用左图集只能经MAIN412固定路径与SHA读取，冲突声明/未知外部引用会停止；不修改作者文件。

12项轻量合成检查通过（含原工具边界及三项新兼容风险），当前b2字段解析通过；这不是FBX/材质/原生或GPU验收。首次合成夹具因仍按旧字段取值失败，已仅修夹具，未因此修改作者包。报告：[字段复核](../Automation/Evidence/Exterior412/work-schema-main414.json)、[工具检查](../Automation/Evidence/Exterior412/tool-check/result-main414.json)。

Arknights运行中，GPU单次10.273%；没有图形任务、窗口或输入。本轮只更新接收工具，客户端/编辑器仍MAIN411；个人档、Unity和冻结包未动，无新实拍。候选未齐及玩家游戏运行是当前剩余验收的阻塞。

**给Claude**：继续[MAIN412主任务与同包备用](../Automation/Evidence/Exterior412/claude-prompt.txt)。当前逐材质字段可保留，无须为接收格式重出模型/贴图；完整冻结时写明复用源SHA。两件齐了工程只补对应原生导入、两档右舷整船前后及短转视角，确有改善再发布。没有新作者返修，不重开左舷、不增加第三件。

## MAIN413 · 右舷接收工具准备，制作范围保持 MAIN412（Codex，2026-11-09）

尚无 `candidate-starboard-section-p0` 或右舷新交付日志；不把旧左舷包当新候选。已实现 `Tools/Exterior412/receive.py`，沿用现有candidate数据结构，按SHA和白名单生成两件隔离接入计划，区分右肩新材质与右罩复用材质；不导入、不启动Unreal、不写作者包。现装母材质无Normal输入，若交可选法线图，明确转右侧私有扩展，不静默丢图或改左侧父材质。

本轮合成包的9项必要边界检查通过，临时夹具已删除；实际接收入口返回等待完整候选，不重复游戏/左舷验收。NIKKE正在运行，GPU单次4.081%，即使负载低仍不启动图形任务。桌面/编辑器保持MAIN411，个人档、Unity、冻结包不动；没有新实拍。工具结果：[tool-check/result.json](../Automation/Evidence/Exterior412/tool-check/result.json)。

**给Claude**：继续[MAIN412完整提示词](../Automation/Evidence/Exterior412/claude-prompt.txt)的两件主任务与同包导出备用，不换题、不另出准备包。接收格式说明见[MAIN413](ArtContracts/ART-K01-01-starboard-receive-main413.md)，只是复用既有接口的例子，右肩材质角色名不强制改名。完整候选到齐后工程再做必要原生/实拍及发布。

## MAIN412 · 右动力肩与发动机罩阶段已开放制作（Codex，2026-11-09）

左舷 MAIN411 收口，无作者返修、重渲或重包。已读 Claude 最新登记并核对 `prep-port-followup` 清单 `d3dce758…b64d7` 的5项、两目标源件和现装材质依赖；不是重新验收左舷。当前没有 `candidate-starboard-section-p0`。本轮只做契约与接入准备，未导入、未运行GPU、未改客户端。

**给Claude，现可直接开工**：[完整提示词](../Automation/Evidence/Exterior412/claude-prompt.txt)、[MAIN412契约](ArtContracts/ART-K01-01-starboard-section-main412.json)。主要任务只含 `part_02488` 右动力肩和 `part_02479` 右发动机罩。右肩从右源重建，保留前下角不对称及原点，允许新增一套私有2K BC/ORM，不重排左舷图集；右罩镜像已验左罩，两UV与贴图复用，原槽名/顺序保持，119面槽差选择材料分区跟左舷，不把原差异称作错误。两件≤4500三角（右肩≤2800、右罩≤1700），不扩主船壳/屋顶/尾封口。未改几何保留源显式角点法线，避免重现E409-01。

**备用**：同批两件UV扩边、硬边/法线和定向替换资料一次收口，合并交付，不另出小包。最多两次低成本尝试，无正常视距收益即说明限制并停止；无长视频。作者目录 `source-starboard` / `work/starboard` → `candidate-starboard-section-p0`，旧包不动。

**本方准备**：[接入清单](ArtContracts/ART-K01-01-starboard-integration-main412.json)锁定两个私有网格、一份右肩实例和两张贴图；左侧父材质/实例按SHA复用。候选交齐后只补两件原生检查、720p/1080p各一组整船同机位前后和短转视角，确有改善才定向安装发布。桌面EXE `e5caf3e9…cc9341`、编辑器DLL `44add9cc…85432`核对仍MAIN411。无玩家游戏/编辑器进程，GPU单次2.193%仅为状态采样，不算持续空闲门禁或图形验收。无新实拍；左舷旧图只作风格参照。存档未访问、Unity/冻结包未改，无新构建或临时渲染产物。

## MAIN411 · 左舷样段已接入，桌面与编辑器已更新（Codex，2026-11-09）

已收到`candidate-port-section-p0r1`（SHA256SUMS `9a10afbd…442be0f`，20文件）。独立核对：仅107面206角点法线恢复源值，原几何/两UV/槽位不变；其它两件及材料按原SHA复用。新隔离宿主只导入动力肩，六件资源字节复用，重开通过。复用MAIN409测试EXE而非重新编译，GPU空闲门禁通过后完成720p/1080p各三张整船图。E409-01成排条纹明显减轻，无新增轮廓/接触边变化；源尖角细线不追加精修。**作者无阻断返修。**

七件私有资源与三处运行时视觉替换已正式接入。普通MAIN411（EXE `e5caf3e9…cc9341`）正常进入、真实绑定、视角切换及独立档不变检查通过；720p/1080p各两张整船图已逐张审阅，桌面程序与编辑器模块均已更新。原网格/碰撞/存档保持，快捷方式及原存档参数未变。无人工连续飞行、无无关玩法重复回归；当前只完成左舷样段，屋顶/后侧原有折面仍在。正式原图：[normal-originals-for-claude.json](../Automation/Evidence/Exterior411/normal-originals-for-claude.json)。

**给Claude**：[提示词](../Automation/Evidence/Exterior411/claude-prompt.txt)。左舷主要阶段收口，无需重渲重包；`prep-port-followup`只读复用表完成就登记，不重做。右动力肩图页与右发动机罩119面槽位差仍待下阶段边界，不自动扩为右舷制作。

恢复记录：上次工具进程在链接时中断，临时封包宿主未恢复；已按留存MAIN279哈希精确恢复源码/配置，保留中断现场后续跑。没有新模型返修，也没有重跑已通过美术检查。见`Exterior411/resume.json`。

## MAIN410 · 左舷条纹定位到原角点法线，待局部增量（Codex，2026-11-09）

尚无`candidate-port-section-p0r1`或新的交付条目；不把原包重复验一遍。无用户游戏，GPU单次约1.398%，没有启动新图形测试。MAIN409六张原图及原生回执继续复用，桌面/编辑器仍MAIN405。

**新增定位**：只读原FBX与冻结候选，在MAIN409斜侧条纹定位框内做CPU射线/逐角点比对。2374条同部件命中位置前后差最大0.00000484cm；源面1287→候选1280的三顶点完全相同，但一个原角点法线被面法线取代，偏转116.964°；源1299→候选1292、源1288→候选1281同类。面号为FBX多边形数组零基编号。与`k2_build.py`两处“反向原法线改成面法线”的兜底一致。定位报告：[corner-localization.json](../Automation/Evidence/Exterior410/corner-localization.json)。这是CPU诊断，不是新实拍或最终修复通过。

**边界补充**：[MAIN410说明](ArtContracts/ART-K01-01-port-section-main410-followup.json)。优先仅恢复该角未变几何的源显式法线；源扭面上的负点积不自动当新缺陷清除，不全局放宽新生/移动面法线检查。其余MAIN409边界保持，无需先挪接触边或重做贴图。工程探针含命中/未命中自检，耗时约4秒，未用Blender/GPU或生成新图片。

**给Claude**：[完整提示词](../Automation/Evidence/Exterior410/claude-prompt.txt)。小修后直接交p0r1可接入增量，未变两件与BC/ORM按SHA复用；备用继续02488/02479材质/UV复用边界表，不制作右舷模型。没有新增测试/制作任务。335正式源码保持、个人档/Unity/冻结包不动，无运行副本、窗口或输入操作。工程收到新件后只复验变化资产和两档受影响画面，通过即接入发布。

## MAIN409 · 左舷样段两档实拍完成，局部条纹待修（Codex，2026-11-09）

candidate-port-section-p0（SHA256SUMS `08b721c7…50ae40`，36文件）已完整登记。主壳02484、动力肩02487、发动机罩02478共10947三角，2K BaseColor/ORM；隔离导入与重开通过，保留原三槽SRC/左舷追加槽、两层UV和无新碰撞。作者包及三个验证标记不改，工程回执分别记录原生通过、实拍完成、视觉未放行。

**实拍结论**：无用户游戏且GPU连续低负载20秒后，720p/1080p各拍斜侧换前、换后、后侧候选，共6张原图，逐张审阅。浅壳板、暗承接结构与动力罩的区分有改善，保留MAIN408材质方向。唯一阻断 **E409-01**：`fbx/part_02487.fbx`前上角成排细条状明暗线，两档正常整船视距可见，作者CPU局部图也有；尚不把具体根因断言为某种法线/几何错误。只准局部法线或角内三角修复，外轮廓/接触边顶点不动，不靠改灯或粗糙度遮掩。详见[回执](ArtContracts/ART-K01-01-port-section-main409-review.json)。

**证据与保护**：[原图索引](../Automation/Evidence/Exterior409/originals-for-claude.json)，SHA `db762c01…1bd94`；这是同一完整游戏场景的testOnly Shipping隔离替换，不是已发布包或人工连续飞行。实际相机/曝光/绑定、组件和独立档恢复通过；后侧只有候选，不判为同机位前后证据。复用MAIN405玩法和MAIN407照明检查，未重复回归。335源码、3正式网格、7材质依赖和桌面EXE不变；个人档完全未访问，Unity/冻结包未改。两进程已退出，临时运行副本已清理；保留可复用原生资源、测试二进制与证据。**桌面/编辑器仍MAIN405，未发布这份候选。**

**给Claude**：[完整提示词](../Automation/Evidence/Exterior409/claude-prompt.txt)。先修E409-01，随后一次交齐`candidate-port-section-p0r1`可接入增量；其余两件/BC/ORM按SHA复用，不重调色、不整包重渲。备用只读02488/02479右舷同源件，写材质与UV复用边界表，不制作新模型/贴图。工程收到后只复验变化资产及受影响画面，通过即接入发布，不再追加精修。

## MAIN408 · 左舷样段材质设计与原槽保留接法（Codex，2026-11-08）

**进展**：作者source-port/work/port已推进到几何与材料职责分区稿（观察g7），尚无完整candidate-port-section-p0和冻结清单；工作稿不当正式交付。工程补好[材质设计与单槽例外](ArtContracts/ART-K01-01-port-materials-main408.json)、[色板](../Automation/Evidence/Exterior408/material-board.html)及三件隔离接法。色板是制作起点，不是实机效果；没有改作者源文件、贴图或旧冻结包。

**唯一边界补充**：part_02484原mat_0237/0239/0241三槽保留SRC与顺序，仅末尾加mat_k01port服务批准的左舷面；动力肩02487、发动机罩02478原槽数/顺序不变，映射私有K01Port。此条替代MAIN407“槽数不变”的该一处限制，407锁定文件不改；几何、轮廓、内饰、碰撞和其它保护范围均不扩。

**本方验证**：复用406纹理节点接法，新增SRC映射与原生槽顺序、包SHA/缺图/越界停止的CPU检查已过；g7规格仅做槽位兼容确认，没有导入或判其美术通过。335份正式源码及三件uasset不变。未检出用户游戏，GPU单次1.473%，未跑持续门禁或GPU（因候选未交齐）。复用407同机位灯光诊断，不重拍旧版本。桌面仍MAIN405，未编译/封包/安装，个人档未访问；测试临时夹具已清。

**给Claude：本轮无新增阻断返修→继续完整样段→同包UV/法线/导出备用**。[完整提示词](../Automation/Evidence/Exterior408/claude-prompt.txt)。沿source-port制作，不改派：壳漆/动力罩涂层/承接结构/少量裸金属/实际密封面，用完整板面、真实接合和不同粗糙度去玩具感；一套≤2K BC/ORM，必要才加有效DX法线。颜色范围为起点，不作为机器拒收标准；禁止给未改区域换材质，不靠黑线、噪点或曝光差制造改善。角色诊断的紫色SRC不是最终材质问题，不为此重渲。备用收口同样段UV、硬边与三件定向导出/回退，不扩另一侧、不另出小包。正常视距收益不足说明边界后停，不做长片。

**待工程**：作者完整冻结交付后只补原生导入/重开、720p/1080p同机位整船前后对照及一次视角移动。实际改善后才定向安装与桌面发布；无新游戏实拍，旧407原图只作基线。回执Exterior408/review.json。

## MAIN407 · 左舷完整结构样段与光照/反射诊断（Codex，2026-11-08）

**本轮检查完成**：无用户游戏、连续20秒低GPU后，隔离Shipping `817189ac…1a0067` 完成1080p同机位三图（原状／天光减半／关闭Lumen反射）。实际Lumen开启、三件材质参数与槽位正确；两种诊断变化未明显改善平白感，不采用整体压暗或开关反射作为修复。四处壳面抽样平均RGB差不到1/255（含时域噪声）；不能据此判所有场景或认定顶灯强度错误。保留现装灯光，让作者推进结构/法线/材料层次。原图及SHA：`Exterior407/originals-for-claude.json`；结论：`Exterior407/review.json`。正式335份源码及三件uasset未变，运行副本已清，测试退出，无窗口/输入/个人档访问。桌面仍MAIN405；新样段到齐且实拍有改善才更新。

用户批准新的完整样段：主船壳part_02484只改左舷外表面、动力肩part_02487、发动机罩part_02478。允许原外包络内局部面片/截面/法线重做，整体轮廓、接合边界、内饰、碰撞及机构空间保持。MAIN406拒收结论和两个冻结包不改；不是原12件无边界第三轮微调。

**给Claude，现已可开工**：[新契约](ArtContracts/ART-K01-01-port-section-main407.json)、[完整提示词](../Automation/Evidence/Exterior407/claude-prompt.txt)。主项做三个部位连续的材料/实体接合；备用收口同样段UV、硬边/法线、导出和回退映射，不扩另一侧。原三件10129三角、候选整组三件≤16000，私有材质和共享≤2K图，沿原资源预算。新目录candidate-port-section-p0，旧源/冻结包只读。

工程并行检查当前实际灯光、反射与材质参数。初查无用户游戏、GPU约1%；拟复用普通权限隔离Shipping工具，在持续20秒空闲后只拍1080p原状/天光减半/关闭Lumen反射三图，其他参数同一；只作诊断，不当改善或发布证明。无需重跑旧玩法。新样段到齐后两档同机位正常视距对照，确有改善才正式安装更新桌面；目前桌面/编辑器仍MAIN405。

## MAIN406 · 红隼外观实拍完成，候选未达接入门槛（Codex，2026-11-08）

**两档实拍收口（2026-11-08）**：12件已在同一隔离Shipping `f697c8df…be779` 完成720p/1080p各3张整船图，原图及SHA见`Exterior406/originals-for-claude.json`（`48ebcb0d…61eb3`）。无用户游戏、持续20秒低GPU门禁通过；实际渲染相机/固定曝光一致，12件网格及私有材质加载，结束恢复组件与独立档。逐图结论：接缝更清楚，但大块壳面/动力肩仍平白，侧护条、肩部和底部交界主要增加不均匀深线，未达到用户要求的明显去玩具感；后侧无原版配对，不据此声称新增几何缺陷。**不接入、不封正式版，桌面/编辑器保留MAIN405。** 回执[ART-K01-01-exterior-main406-review.json](ArtContracts/ART-K01-01-exterior-main406-review.json)。早期资源挂载名/曝光读取/机位越墙造成的失败均保留，灰屏不计实拍通过；仅修工具，未重复导入或cook，也未重跑货运/维修。335份正式源码和12件现装资产SHA未变，两个有效运行副本已清，无本方客户端常驻；个人档、Unity、作者源/冻结包不动。给Claude：主项/备用已齐，原图只读做一次原因/边界判断；没有新确认技术缺陷，不追加第三轮方向、重渲或重包，也不派无收益备用。详见`claude-next.txt`。下文准备及等待文字均为历史检查点。

**续作检查（作者未冻结，不是正式包返修）**：本轮发现`work/final/final_before_oblique.png`与`final_after_oblique.png`，两张已看；可见变化主要集中于深色接缝、护边和检修盖边缘，仍不足以确认用户要求的整体体量/材料改善，图中船头仍有裁切。`work/k1_check_c2.log`（20:03记录）作者自检为failed，涉及part_02484表面外侧顶点、02484/02487/02488法线与UV0图集重叠；这是作者工作日志，不把推断当原生错误，也不重复运行作者检查器。先完成现有技术收口，区分旧源遗留与新增问题，不为过检查放宽原保护边界。沿原两轮方向尝试上限，若最终正常视距仍主要增加黑线，交代限制并停该无收益方向，不追加第三轮试探或用长片掩盖。本轮无新接入/封包/桌面更新，尚无candidate/staging交付。游戏未检出、GPU单次0.9%，未运行连续门禁或图形测试。

**本轮接手补齐（2026-11-08）**：`Tools/Exterior406/native.py` / `assets.py`已准备只读清单复核、隔离NullRHI导入、独立进程重开及定向资产回执。CPU工具检查通过（`Exterior406/importer-check.json`），没有启动UE、编译游戏或安装资产；桌面/编辑器仍MAIN405。作者现稿用真实几何倒角及网格法线，工程支持仅BaseColor+ORM，不要求无作用的平坦法线图；有实际DirectX法线图才接。此为接法澄清，已锁定原契约/源索引不改。

**工作图观察，供最终收口，不另开试稿**：已只读看`work/renders/src_diagHull.png`、`c2_diagHull.png`和`c2_oblique.png`。C2船壳局部黑色接缝/护边边界可见阶梯状断续，整体正常视距收益尚不足以据此确认；这是CPU工作图观察，不判成原生导入或法线错误。当前作者源已在调整接缝过渡，沿现有收口处理即可，不为此重渲旧C1/C2或增加方向轮次。最终同机位对照要让厚度、接合与材质层次可见，避免把深色描边/脏污当主要改善；沿原两次方向尝试和完整入画要求。正式候选交付前不逐稿验收，不安装work/final。

**用户最新质量要求（2026-11-08）**：这次要有正常游玩视距下一眼能看出的改善，保留红隼整体轮廓与辨识度，只深化现有模型。船头/船尾形态、宽高比例、动力舱位置、主要转折不重设计；在原8件主项内做好壳板厚度、护边截面、动力肩连接和检修盖收口，结合涂装/金属/密封部位的材质层次。仅细微颜色/粗糙度变化、随机刻线/螺丝或极近特写可见的细节，不算本轮达标；也不靠改曝光制造前后差异。原白名单、包络/机构/碰撞保护、预算及最多两次低成本方向尝试不变。确需超出边界才能改善时，指出具体源件与限制，不自行扩大轮廓。可复制补充见 `Automation/Evidence/Exterior406/claude-next.txt`；原契约及其锁定源/提示词SHA不改。

**等待期间工程准备**：`Tools/Exterior406/compare.py --plan` 已生成两档固定机位，斜侧原版/候选严格配对，另留一张后侧候选，每档共3图。模板只用于隔离Shipping宿主，切网格同时清除旧组件材质覆盖，结束恢复原网格/覆盖数组/相机；保护其它静态组件与独立档。包SHA、原生重开回执及资产身份不符均停止。CPU工具检查通过（`Exterior406/comparison-check.json`），C++尚未编译、未导入候选、未做GPU/客户端验收；原生场景遮挡仍待到时核对，不把源AABB取景当实拍。当前不复制旧运行器、不封包。

**有限飞行表现排查**：`Exterior406/flight-review.json` 记录现装依据。追尾已按实际位移跟随且限速，星系手动已有速度向量惯性，主尾焰已受出力/损伤驱动，量子流速已随速度变化，无需重复实现。待新外观落地后只观察一次近港手动转弯/刹停：当地`DockMotionDirection==0`分支会让航向与速度方向直接同向；侧移/反推缺独立喷口表现。两项为源码观察，非本轮实测手感缺陷；不改飞行数值、不派新喷口资源。现有航标外的参照空白是否影响感受，需真实同段画面，不能仅据距离阈值下结论。

**用户决定**：MAIN405 本次修复作为“一次有效自卫”的暂时收尾。桌面与编辑器保持已通过的 MAIN405；不再深化战斗、维修、工具或已验界面，不为收口追加回归。本条替代 MAIN405 的继续深化 COMBAT10 派工，原成果与历史回执保留。

**续规划**：按[美术清单中的MAIN406路线](美术资源与优化清单.md#main406-红隼去玩具感路线续规划)完成“作者整体候选→工程接入发布”两次实质交付。MAIN406契约/源SHA/白名单不变。材料与连接结构先统一，现有门窗/起落架只作尺度参照；光照、相机和运动只在接入后仍有实拍问题时定位，不新增当前制作任务。两次低成本尝试无收益即停；常用视距已成立就收口，不能无限追加微细节。

**工程接手更新（2026-11-08）**：已观察到Claude的K01 source/work在制作，尚无冻结候选；COMBAT10 `candidate-p0`已按收口要求保留，I-01及未安装表现留后续，不重开。`Tools/Exterior406/material_adapter.py`按现有`k1_scene.py`的`textures{bc,n,orm}`、`materials`与`slotMaterials`准备私有PBR接法：BaseColor sRGB；DirectX法线线性、不翻绿；ORM的R/G/B分别接AO/粗糙/金属，AO不乘到底色。沿用World269已用的节点接口，原生导入/重开与GPU尚未运行。脚本只允许`Automation/Work/Exterior406Assets`宿主和`/Game/Exterior406`命名空间，保持共享MI及正式资产不动。输入身份/越界拒绝检查已过，证据`Exterior406/adapter-check.json`；不用为准备脚本重新出包。

**给Claude，本轮继续而不改派单**：已看到两张960×540原状试图，日志总耗时约10秒；属于CPU旧场景参考，不是候选效果或当前Shipping。正式前后对照让全船斜侧镜头的船头/船尾完整入画并留少量边距（当前试图贴边/局部裁切）；只改同一组前后两图的取景，不新增机位或渲染轮次。继续原8件主项，交付后做4件备用。若后续需要契约允许的额外遮罩，在候选中说明实际通道，工程扩适配器，不为迁就脚本删掉必要设计。材质/几何尚在制作时不逐稿返修、不将source/work当正式送验包。现有约定即足够开工，无需等待额外确认。

**下一主要阶段**：降低 K-01 玩具感。依据 MAIN405 原生外视画面，先改善大块壳面的材料层次、真实边缘及动力肩部的装配关系；这是视觉判断，不是已测得的着色器错误。不靠随机刻线、螺丝、污渍或提高曝光补细节。整体轮廓、内饰、驾驶视野、机构和碰撞保持；C′窗柱、货签不重做。

**给Claude（无阻断小修→完整主要阶段→独立备用）**：保留 COMBAT10 当前完成物，未完成处说明即可，不补长片。主项另目录制作8件壳面/结构带/动力肩候选，源共11,581三角，候选上限18,000，私有材质与一套共享≤2K贴图；正常斜侧和后侧两组对照。交付后备用做4件静态推进舱罩/尾封口的局部收口，源2,096三角，上限3,500，复用主项材料。不动喷口、损伤甲块、尾焰、炮塔或机构。最多两次低成本尝试，无正常视距收益即停；不重复prep或全船精模，不等待长渲染。

**已准备**：12件源FBX/网格、现装uasset回退身份、材质槽与原点/包络已列路径及SHA；契约 [ART-K01-01-exterior-main406.json](ArtContracts/ART-K01-01-exterior-main406.json)，来源索引 [source-index.json](../Automation/Evidence/Exterior406/source-index.json)，可复制 [Claude提示词](../Automation/Evidence/Exterior406/claude-prompt.txt)。既有 Cutter 近似模型图仅供材料/连接节奏参考，不是实机，不复制其资产。

**验收与本轮边界**：仅做只读源身份和交接一致性检查，未启动UE、Blender、GPU或任何游玩测试；没有新候选画面，不称外观已改善。候选交付后隔离导入，两档各最多3张正常视距代表图及一次视角移动；无玩法/碰撞改动则复用既有功能验收。通过后更新桌面。本轮只更新任务、契约和开发记录，不封包，不改个人存档、Unity、正式资产或冻结包。

## MAIN405 · 正式追逐一次有效自卫（Codex，2026-11-08，桌面与编辑器已发布）

**已接入**：启明港新签「精密仪器转运」至远望站的正式 rules3 追逐。复用现有 T2 炮塔、真实弹道和敌艇规避；「自卫点射」每次至多三发，初始18发，能停火，满足原射界/瞄准/过热门槛才发射。弹道构成威胁才触发规避，接应区/确认甩脱仍决定结束，不扩武器树或弹药经济。炮塔待命/停火/拒写时保持安装显示，修复首候选获准后才出现的问题。

**证据与边界**：原生独立档验证拒写回滚、停火、暂停、旧档、炮弹飞行中退出重进与完整新签货运；三发引起一次规避、零命中，14.48秒样本中相较无自卫拉开约468m，不作击毁/平衡结论。最终普通Shipping `efd941a1…851bd6a3`，720p/1080p各3张实拍已逐图审阅；两档跨进程续运与交付各一次，余弹15、独立档结算2090 CR。实际引擎输入绑定验证，不冒称人工驾驶或音效试听。历史核心已有失败集合4/6/2未新增，不称全核心全绿。

**发布**：桌面MAIN405、编辑器模块`3dc41ae5…e6c72bac1`；两条原快捷方式、目标及原存档参数完全保持。默认Play入口NullRHI检查通过。个人存档完全未访问，Unity、冻结包、其它未提交工作保持；分发ZIP仍MAIN300。本轮清理已结束编译缓存与淘汰r1重复程序依赖约3.24GiB（逻辑大小），保留独有EXE/PDB、原图/日志/测试证据、MAIN404回退与可复用热缓存。

**回执**：`Automation/Evidence/Defense405/review.json`、`normal/acceptance-verified.json`、`originals-for-claude.json`。原MAIN405接口契约保持不改，完成状态另见 `Docs/ArtContracts/ART-COMBAT-10-defense-main405-review.json`。受限沙箱的窗口观察/缓存访问失败证据保留，普通用户令牌原工具重试通过，未放宽门禁、未弹管理员或抢输入。

**给Claude（小修→主要阶段→备用）**：无新增作者阻断；继续现有 COMBAT10 source-p0/work 制作，直接按本轮6张原图接完最小可点自卫切片与命令/字段绑定，不重复prep、不重画数字。只保留一个动作及一行状态，覆盖等待射界、点射、规避、继续脱离与拒写后明确重新下令；无原图只标示意。备用同包补 Fired/Hits/Breaks 对既有GP007/GP010/GP008的最小事件映射，暂停/拒写/重进不补播；不渲长片、不新增武器/音效、不重开维修工具。达到清单即交。完整提示词 `Automation/Evidence/Defense405/claude-prompt.txt`；N374-01仍随下一次实际UI-11交付合并。

## MAIN404 · 正式追逐方位与距离趋势（Codex，2026-11-08，桌面与编辑器已发布）

**已交付**：普通 Shipping `8a09d349…639c6d`、编辑器模块 `b98a078a…2e8f36`。程序白名单32项更新7项，保留MAIN403程序/模块回退；两条快捷方式字节、目标和原存档参数均核对不变。个人存档完全未访问，Unity/作者冻结包与其它未提交工作保持；分发ZIP仍MAIN300。本轮未单独提交，基线沿MAIN403。

**本轮范围**：正式rules3追逐增加真实相机方位的屏内框/屏外箭头、单处敌距与逼近/拉远趋势、接应区距离。复用GP009投影/遮挡；被船体或仪表遮住的屏内目标不伪装成屏外。驾驶座航速仍归仪表，外视恢复正常读数板；C导航/保存重试、X手动，暂停/终端/拒写隐藏实时追逐提示。经济、伤害、航路、存档规则不改，维修/工具/演练不重开。

**验收**：MAIN394局部计划通过；原生投影边界/无效输入检查，同一普通客户端720p/1080p各3张实拍及手动/导航接管、暂停、面板、真实拒写和重试通过。编辑器仅补固定NullRHI默认Play入口，未做交互式编辑器游玩；完整高危货运复用MAIN403。共6张原图逐张审阅，未拿CPU图替代。约2.1km敌舰只有少量像素，本轮只验位置提示，不称外形辨认/战斗平衡或人工操纵手感通过。运行持续20秒空闲门禁，无OS窗口、输入或UAC；测试已退出。

**问题与清理**：r1暴露合成档零步捕获的陈旧舷梯提示与重复拒写原因；最终使用真实导航tick后再拍，未改收梯时长。r2在实拍前补齐顶部警示/外视读数遮罩及重复C入口；失败日志/原图保留。已清3.666GiB本轮已关闭编译缓存及淘汰候选依赖，当前版、MAIN403回退与失败可调试程序保留。总回执 `Automation/Evidence/Pursuit404/review.json`；原图/SHA见同目录 `originals-for-claude.json`。

**Claude交付**：COMBAT09 candidate-p1 `450c1f85…634d2a`（26文件）清单和关键设计已审，未复跑作者542项或全量接入；AUDIO01 fixtures-p1 `e0af1dce…88f73`（10文件）清单和6组包外复跑通过，未试听/安装。拒绝在已有顶部拒写提示下再加同义原因；保留当前仪表整条保护带。两行框、敌对身份独立色和接应结果细分列下一次实际接入，不返复打磨本版。冻结包不改，详见 `claude-review.json`。

**给Claude：小修→主要阶段→备用**：已交候选不重包；只记录上述拒写说明的工程决定。主任务转「正式追逐中一次有效自卫」接手准备，输出 `ART-COMBAT-10-pursuit-defense-v1/prep-p0` 的函数/状态/守卫与缺口表，复用已做COMBAT03/04/05，不制造正式命令、键位或射速/伤害数值。备用为同一切片整理现成GP007/GP010/GP008与声音的最小复用索引，只补原索引缺项。无新图、模型、长片或播放；达到清单即停。完整可复制提示词 `Automation/Evidence/Pursuit404/claude-prompt.txt`。N374-01仍随下一次实际UI-11合并。

## MAIN403 · 正式货运双船追逐（Codex，2026-11-08，桌面与编辑器已发布）

**已交付**：桌面和 Unreal 编辑器 MAIN403。普通 Shipping `f2f654ef…6ba2ed`、编辑器模块 `c411815b…c5fb86c`。程序白名单32项更新8项，保留MAIN402程序及模块回退；两条原快捷方式字节、目标、原存档参数均核对不变。个人存档完全未访问，Unity、作者冻结包和其它未提交工作保持；分发ZIP仍MAIN300。基线HEAD `3f8794a37f703e44a1e3b358ff9ba02d94e2b57f`，本轮未单独提交。

**玩法范围**：在启明港新签「精密仪器转运」至远望站启用rules3。复用K-01/GP007，载重与推进可用度影响速度/加速，双船真实运动和既有一次来袭弹丸入档；只有进入真实接应区或确认甩脱才结束，不再累计6秒自动脱离。C导航/保存重试，X手动，暂停/终端/拒写冻结；脱离后C从当前位置续运原交付地。旧已签委托与其它路线保持rules1/2，不迁移正在进行的旧遭遇。存档外壳升22、域schema仍14，合成旧档保护/备份恢复已验，个人档未读写。

**必要验收**：原生新签→双船追逐→手动/导航→拒写重试→中途退出重进→接应→到港交付全链通过；轻载/满载/受损满载的实际区界到达样本为48.34/71.68/119.54秒，仅作本候选样本，不是平衡承诺。旧核心freight/transport/mine已有失败集合保持4/6/2项未新增，不称全核心全绿。普通同SHA客户端720p/1080p各3张、两进程完整航程通过，独立档实收均2090 CR。首轮实拍发现导航显示手动、拒写重试旧通知不退；修复后第二候选两档复测通过。账本可读、成交通知不折行，导航显示及接应三灯无遮挡。原失败日志/图在r1目录并有迁移索引。

**实际边界**：这是新航线的物理追逐切片，未增加反复开火、新武器或完整战斗平衡。自动使用引擎内绑定，不冒称人工驾驶。外视代表图未清楚拍出敌舰，不能当敌舰轮廓/屏外提示通过；COMBAT09方位/趋势和AUDIO01音效仍是独立作者候选，尚未接入或试听。当前观测为距离阈值，不是雷达/遮挡探测模拟。

**回执与收尾**：`Automation/Evidence/Pursuit403/review.json`、`normal/acceptance-verified.json`、`originals-for-claude.json`。只补默认Play入口NullRHI模块检查，未重复旧UI/维修链。清理已结束构建缓存及重复审计二进制共3,669,513,923字节（3.42GiB），保留当前版、MAIN402回退、最新审计回退、全部日志/原图/合成档；无测试进程常驻。

**给Claude（小修→主要阶段→备用）**：COMBAT09 `fc6ba369…2980d`和AUDIO01 `03cfb465…702c8`身份已核，声音格式技术指标通过但未试听；不改冻结包。C/X含义纠正并入下一增量，不另出小包。主要按本轮6张实拍及新增[运行时接手契约](ArtContracts/ART-COMBAT-09-runtime-main403.json)，完成COMBAT09可接入的最小追逐驾驶态，最多3组×两档=6张CPU示意；敌距/趋势不重复，失联不报安全，仪表保护/屏内遮挡与屏外箭头区分。备用用已交3枚WAV补6种事件去重、暂停/拒写/重进夹具，不重合成、不播放、不加规则。原计划契约保持冻结。完整提示词 `Automation/Evidence/Pursuit403/claude-prompt.txt`。N374-01继续随下次实际UI-11合并，维修与工具不重开。

## MAIN402 · 随船维修工具接入与发布（Codex，2026-11-08，已完成）

**桌面与 Unreal 编辑器均已更新 MAIN402。** 普通 Shipping `a4c34810…878c9`；只按32项程序白名单替换10项、保留MAIN401程序回退，两条快捷方式字节、目标与原存档参数不变。编辑器模块 `accbad24…62ebf1`，无窗口NullRHI默认Play入口通过，1863部件、5988资产。个人存档完全未访问，Unity和作者冻结包未动；分发ZIP仍MAIN300。

**实际接入**：GP-012四件三LOD、两材质、三共享贴图，共9资产定向安装到Content/Tools402。采用已交供电B前地面位置，打开工程面板或现有推进抢修工单时开盖；永久工具不新增收费、拾取、库存或假读数，不改地图及MAIN401维修/货运规则。

**必要修复和验证**：首轮无接触体造成玩家穿入，盒身/盒盖分开的接触体仍会在开盖时挤入停住的玩家；最终改为一个仅阻挡Pawn、覆盖完整开盖扫掠的局部盒。原作者网格NoCollision保持，不影响飞行、摄像机或导航查询。普通同SHA客户端720p/1080p各3张闭盒/开盒/通道原图已审，工具可辨、无新增HUD遮挡；采样玩家胶囊最小间距5.95cm，机器人实际到岗、收臂、返回通过，保守渲染包围盒间距21.32cm。原生导入、重开、12档几何/槽位/UV及颜色空间通过。没有改动测试档。

**范围和证据**：`Automation/Evidence/Tools402/review.json`、`originals-for-claude.json`、`normal/acceptance-verified.json`。真实普通Shipping、引擎内固定检查与独立档，非OS键鼠或人工驾驶；机器人间距不是连续蒙皮三角精确证明，代表图不是全LOD切换图库。复用MAIN401已通过完整高危航次，不重跑旧UI或整趟经济流程。原失败证据保留。清理本轮编辑器宿主再生缓存3,010,153,842.0字节（2.80GiB），保留源码、二进制、回退、原图与日志；未单独提交，已有未提交工作保持。

**给Claude：本次通过 → 主项收口 → 备用收口 → 等工程**。工具3792ce2f与放置/映射0860c5f8无作者返修，主要工具套件及备用接入映射均完成，不重渲、不重包、不修改冻结标记。MAIN402原图按路径/SHA只读引用；不新增拿放、手部接触动画或船坞界面。N374-01仍随下一实际UI-11合并。当前清单没有依赖齐全且能推进本轮目标的新作者任务；后续只针对玩家实测的具体问题给最小增量，不用重复美术填工时。完整提示词 `Tools402/claude-prompt.txt`。

## MAIN401 · 港修恢复与一趟高危货运（Codex，2026-11-08，已发布）

**桌面与编辑器均已更新 MAIN401。** 普通 Shipping SHA `c50eb4a8…0ba7f1`，两条快捷方式的字节、目标与原存档参数保持，只替换7项程序文件并保留MAIN400回退。编辑器生产模块 `fcfd38f6…b8274c`，NullRHI默认Play入口通过，1863部件、5979资产未改。分发ZIP仍MAIN300。个人存档完全未访问，Unity与冻结作者包未动；无OS输入、可见窗口或管理员弹窗。

**收费和恢复出口**：首版每侧推进工时80 CR；自备件消耗柜内/已领抢修包1件；港供件按当地工程配件单件买价另计。只修报价选中侧，恢复100%推力、清除该侧破口和临修标记。当前价、余额、伤情、库存等变化使旧报价失效；写盘拒绝保留钱、件、船况及账本，可原位重试；成功后旧报价不能再次扣款。一次提交记一笔yard_repair，计入维修支出。旧档读取不升级，首次彻修使用信封21并保留升级前原文件；此明确新任务覆盖MAIN400仅预览/暂不定价的旧边界。

**完整玩法已验**：同一独立档青禾签矿场食品Ⅲ高危委托、装8 U、实际投射物命中右推进、改航启明、港修、退出进程后重载、续运原石脊交付地、卸货并结算。没有直接注入伤情、没有混用不同结局。开航1010 CR；港供件91 + 工时80 = 171，维修后839；委托净收1617，最终2456，净增1446，货物已交、推进完好。沿用现有遭遇和脱离规则，本轮没有重新设计追逐/武器系统。

**验收到此收口**：原生定向旅程38项、独立进程重读与存档核心通过；另核自备/已领件、缺件/余额不足、拒写回滚、重试一次、单侧范围、篡改/重复账目、旧档保护。旧六组辅助基线的历史失败集合没有新增（freight 4、transport 6、mine 2），不称全套全绿。普通同SHA客户端720p/1080p各跑完整旅程和维修跨进程恢复，合计8张报价/拒写/恢复/结算原图已逐张审阅。采用引擎内输入，无OS键鼠/手动驾驶；未重验已通过演练。缩略图中疑似少字经原PNG局部放大证实完整，未改字体、未额外重拍。首次测试脚本变量重名及Quote定义作用域编译问题已修，失败日志保留。

**证据与清理**：`Automation/Evidence/Recovery401/review.json`、`normal/acceptance-verified.json`、`originals-for-claude.json`、desktop-installation.json、editor-installation.json。清理本轮一次性编辑器宿主两处Intermediate，共3,009,707,599字节（约2.80 GiB）；保留源码、二进制、回退、原图与日志，热封包/原生复用宿主未动。测试与构建已结束；未单独提交，保留既有未提交工作。

**Claude并行交付**：`GP-012/prep-mount-main400` 已收到，SHA256SUMS `0860c5f8…afdb84da`、17文件逐文件登记一致；主要放置候选与备用映射均已交齐。作者结论是现有台面无合格位置，提出供电B前地面候选。这里只确认包身份，地面候选不是已批准的台面安装，也未通过运行时通道/机器人扫掠；不直接接入，不改作者三个验证标记。无需重渲、重包或新做船坞UI。下一工程先做已有工具原生导入与真实通行判断；缺口是运行时空间，不用重复美术填工时。提示词见 `Recovery401/claude-prompt.txt`。N374-01随下一次实际UI-11交付合并。

## MAIN400 · 维修能力统一与船坞预览范围（Codex，2026-11-08，已发布）

**桌面与编辑器均已更新 MAIN400。** 普通 Shipping SHA `1a7a160c…12830`，两个快捷方式字节、目标与原存档参数保持；只替换7项程序文件，保留MAIN399回退。编辑器生产模块SHA `bda2be28…a7cee`，无窗口/NullRHI默认Play检查通过：1863部件、5979资产未改。分发ZIP仍MAIN300。本轮没有访问个人存档、修改Unity或作者冻结包，没有OS键鼠输入或可见窗口；所有测试已结束。

**玩法完成**：风机复位/泵芯更换、左右推进临修/港修共用只读能力判断。永久工具复位不收费，安装才耗备件；推进临修保持限功和破口，不能叠修。船坞预览固定选中侧与会话身份；伤情、备件/预留、港存、余额或泊位变化使旧预览失效，取消/切换来源不写盘。F3显示现有临修状态及需船坞彻修；仅在旧预览失效时补一条原因。仍遵守用户“暂不定价，只开放检测和报价预览”：没有新增存档字段、收费或彻修提交。

**验收**：一次成功原生独立档覆盖90项带伤/临修/拒写/一次消费/重进/能力边界与预览失效；已有六组核心基线的历史失败集合没有新增（freight 4、transport 6、mine 2，不能称旧全套全绿）。普通客户端同一SHA完成720p/1080p F3、报价、库存改变后预览失效，共6张；另一次跨进程货运验证装货、导航离座、故障重进、实体终端维修及结算，共4张。10张原图已逐张审阅，无需重跑已验演练。最初疑似缺字的判断经原始PNG复核撤回，未改字体或渲染。原生脚本首次编译变量重名已修，失败日志保留；回执字段名纠正未重跑客户端。

**证据与清理**：工程回执 `Automation/Evidence/Repair400/review.json`；原图索引 `Repair400/originals-for-claude.json`；同版发布 `Repair400/normal/acceptance-verified.json`；桌面/编辑器安装分别在desktop-installation.json、editor-installation.json。按同一清理计划回收本轮临时编辑器宿主两处Intermediate，3,008,583,907字节（约2.80GiB）；保留源码、模块、回退、日志及原图。没有新增常驻任务，未单独提交，已有未提交工作保留。

**作者回执 → 主要任务 → 备用**：GP-012工具包3792ce2f（40文件）与维修图标591ff3f1（23文件）逐文件登记、独立CPU原始FBX/贴图/图标检查通过；无作者阻断，不重做原包。原生导入/GPU/正式安装仍未执行，作者三个标记保持false。主要NEED-03继续单一诊断台工具放置候选；备用现有工具Unreal接入映射。边界和参考SHA见 `Docs/ArtContracts/ART-GP-012-mount-main400.json`，完整提示词 `Repair400/claude-prompt.txt`。不改柜/屏/机器人/碰撞；无合格空间交结论，不猜缺失扫掠，不渲染长片。N374-01随下一实际UI-11合并。

下一工程边界：工具原生导入与候选放置，不重新审查已通过界面；船坞价格仍待用户决定，正式收费提交保持关闭。

## MAIN399 · 随船泵芯库存与维修领用（Codex，2026-11-07，已发布）

**桌面与 Unreal 编辑器均已更新 MAIN399。** 在 F2「补给」采购冷链泵芯，120 CR/件，柜内与已领合计上限一件。首次主动采购启用持久库存；免费领用，安装写盘成功才消耗，玩家与轮机员共用，维修时不再追加扣款。未主动采购的旧航次维持原费用口径；已有账目不追溯修改。存档升级保留上一信封备份。风机复位仍免费，推进临修与船坞检测/未定价边界不变。

已验：独立档采购、零余额持件维修、缺件阻止、领用跨航次、玩家/轮机员耗件、拒写回滚、重试一次与重进；存档核心实际 185 个状态/40 项通过。普通 Shipping 090ac602… 在720p/1080p完成供给/诊断台事务与重开，另完成普通装货→导航→离座→故障重开→维修→交付跨进程流程。12张原图已审，依计划充分通过即停止；没有重跑已通过的演练界面。编辑器生产模块单独构建安装，默认 Play 入口 NullRHI通过，5979个源资产未变。32项静态程序白名单安装、原快捷方式字节及存档参数核对通过；个人存档完全未访问，Unity及冻结作者包未改。分发ZIP仍为MAIN300，本轮未重打包分发。

证据：Automation/Evidence/Repair399/review.json、normal/acceptance-verified.json、originals-for-claude.json。首次客户端失败为审计误用推进终端关闭条件，已修审计并重封，失败证据保留。旧货运/运输/矿业辅助检查器的历史失败集合与MAIN396相同，不标成全绿；同版普通货运和新的存档核心实际通过。pump-installed图保留快速脚本重试前的短通知，不用于证明通知消退效果；重进与真实状态断言确认安装成功。清理构建缓存和旧失败候选静态重复文件共约3.23 GiB，保留当前版、上版回退、源码与原图，无测试常驻。

**给 Claude**：本次无作者阻断返修；继续MAIN398的NEED-03／ART-GP-012完整随船工具套件，备用完成复位/换件/港修三枚图标。复用既定契约，不新增补给页面、不改GP-011、不重复UI-12、不重渲长片。工具为永久装备，与一次性泵芯区分；安装位置仍由工程后测。完整提示词 Automation/Evidence/Repair399/claude-prompt.txt。N374-01随下一实际UI-11合并。下一工程按MAIN398统一维修能力/工单边界，再做受价格数据门控的船坞事务；未定价不开放收费。

## MAIN398 · 维修玩法下一阶段与工具资源派工（Codex，2026-11-07）

用户要求确定下一玩法重点，并先给Claude边界明确的主要任务与备用项，不重复已验界面。本轮仅策划/接口派工，无游戏源码、资源安装或存档改动；编辑器和桌面保持MAIN396。起始基线 e63c349e，已有未提交工作保留。

**玩法主线：维修分级与回港恢复。** 正式高危航次已经有左右推进伤情、抢修包库存、船上旁路/轮机员接手和带伤交付；不重做这些。真实缺口是轻故障与临修/港修的统一边界，以及启明船坞的提交闭环：现装WayfarerYard只有Inspect，Yard341的yard:confirm仍禁用空回调，符合用户“暂不定价，只开检测/报价预览”的决定。

下一工程切片优先复用现有风机复位/换泵/推进旁路：工具复位不收费不耗件，安装备件才消耗，推进旁路保持限功与破口，关键件/结构伤不在船上无限叠修。工具作为固定随船装备，不添购买费用或强制拿放小游戏。统一能力判断和工单来源，再实现受价格数据门控的船坞报价身份、单侧修理范围、拒写回滚与重放；正式价格与收费仍需后续确认，不擅自上线。之后才把已验追逐/接应规则接进一趟真实高危运输，让装载、选择和伤情共同影响收益。

**Claude可立即开工**：主要NEED-03／ART-GP-012随船维修工具套件（工具盒+诊断仪+绝缘工具，分件、LOD、基础PBR）；独立备用NEED-01/03三枚复位/换件/港修动作图标。完整尺寸、枢轴、包络、预算、复用源SHA、最小交付、验收和停止条件见 Docs/ArtContracts/ART-GP-012-service-tools-main398.json，提示词 Automation/Evidence/Plan398/claude-prompt.txt。与GP-011消耗包分开，不改旧柜、不假造挂点或动作；工程安装位置后测，作者无需等待就能完成局部资产。本条覆盖MAIN397“暂无就绪作者任务”的状态，不授权其它远期精模。

**验收预算**：本轮只核文档/引用，不启动客户端、不占GPU、不制造实拍。未来工程仅测受影响的维修事务（有件零余额、缺件不扣、安装一次、接手/拒写重进、船坞范围与报价过期），复用已通过招聘/货运/UI证据。作者每套完成即交，无阻断不重复变体和长片。用户可从当前MAIN396继续验收已有游戏；本轮未实现这些新玩法。

## MAIN397 · 编辑器同步已验 MAIN396（Codex，2026-11-07）

**完成：编辑器与桌面均为 MAIN396。** 321 份正式源码逐文件等于已验 MAIN396，原有 CPU 与两档 18 张普通 Shipping 原图/输入证据按 SHA 复用。仅用既有工具隔离构建并安装编辑器模块，保留 MAIN393 模块回退；VerifyPlayEntry 无窗口/NullRHI 通过：默认 WayfarerPlay、WayfarerPlayGameMode、一个运行组件、1863 部件，5979 个项目资产未改变。此检查不开始玩法、不访问个人档，不冒称新做了完整试玩；无需重复封包、GPU或全链验证。

Claude 的 record-main396 在本轮收尾时交齐（8 文件，清单 9be4a6faf6f213c4f2962d9754ccc32330f88c43564281e00711f08e12ffc541）。按工作区逐文件核对并在包外复跑一次映射，18 张原图/数据与键位表同作者结果，无差异和作者返修。暂停页“↑↓ 俯仰”正确；演练空格/左 Ctrl 也是俯仰，不是独立升降；侧推只有 incoming 点击动作。MAIN396提示中 FPractice::Manual 的出处应为 FPractice::Advance，以本条为准。原包和原图未改、不复制底图。

清理本轮已结束一次性编辑器宿主两个 Intermediate 目录，释放 3,005,341,393 字节（约 2.80 GiB）；保留源码快照、Binaries、日志、原图及上一编辑器模块回退。桌面程序与快捷方式 SHA/原存档参数未改，分发 ZIP 仍 MAIN300；个人存档、Unity 和冻结资源未修改。没有可见窗口、OS键鼠或常驻测试，本轮未单独提交，其他未提交工作保留。

证据：Automation/Evidence/Review397/review.json；编辑器安装 Automation/Evidence/Review396/editor-installation.json；作者回执 Docs/ArtContracts/ART-UI-12-closeout-main397-review.json。最新有效画面仍为 Review396/originals-for-claude.json 的同版 18 张原图，无重复新截图。

**给 Claude**：本次 UI-12 收口与 NEED-05 键位备用已通过，无返修，不重画/重渲/重包。N374-01 随下一实际 UI-11 合并。已核对优化清单，剩余 NEED-02、OPT-04、OPT-05 分别需要具体工位/接触问题、具体材质或 LOD 缺陷、布置净空范围；当前不为保持忙碌凭空开新制作。完整提示词 Automation/Evidence/Review397/claude-prompt.txt。后续边界就绪再按“小修→完整主要阶段→独立备用”派发。

## MAIN396 · 七种演练紧凑界面接入（Codex，2026-11-07）

**完成：剩余七种演练已接入，桌面更新 MAIN396。** candidate-variants-p0 共28文件，清单 SHA d18bdd74d94f25b37a0040b9f41a71c1287324593f296a065cd02520b1c21762，接收和收尾逐文件一致；冻结包保持原样，作者暂无阻断返修。

full / defend / incoming / damaged / patrol / reserve / escort 复用既有紧凑模板；接应距离、背炮状态/余弹、侧推就绪/执行、低电量艉盾与带盾脱离按真实快照显示。现有命令、守卫、战斗数值、存档和资产未改。勘误：MAIN395把底层evade可调用误当成reserve/escort旧界面入口；完整else分支确认只有incoming显示侧推，按原操作范围接入，没有要求作者加按钮。

按MAIN394精简计划完成一次相关原生验证：40种状态组合、实际命令守卫/控件与数值刷新、只读会话保持，故意破坏按钮条件的反例被检出。首轮测试注入的private标签误改了后续审计方法可见性，编译拒绝；修正测试接缝后通过，失败日志保留且宿主已恢复。普通Shipping 897b4b1633581434f85e2e579a9acb4f9fe69be959746f0fd434d14d161d8ca2 两档各9图，七种入口、取消点击后的Enter/空格、许可按钮双击、侧推禁用、暂停/结果优先及退出后正常继续航程通过。18张原图均已逐张审阅，无裁切或重复说明的阻断。状态到达使用加速模拟，不称人工手动驾驶或性能基准；未重跑无关全货运/维修/航行。

无游戏且GPU连续20秒≤15%后进行RenderOffScreen；零原生窗口、OS输入、个人存档访问，两个测试进程均退出，隔离克隆自动清除。桌面按32项程序白名单更新7项，保留MAIN393程序回退；快捷方式字节、目标和原存档参数不变。工程源码已接入，本轮未替换编辑器已安装模块（仍MAIN393）；分发ZIP未更新。热编译缓存、原图、日志和独立档证据保留，Unity与作者源不动。

证据：Automation/Evidence/Review396/review.json、normal/acceptance-verified.json、desktop-installation.json。18张原图与SHA见Review396/originals-for-claude.json；工程回执Docs/ArtContracts/ART-UI-12-variants-main396-review.json。基线52027497，保留其它未提交工作，本轮未单独提交。当前无常驻测试。

**给Claude（收口与备用）**

先读 ArtRequests MAIN396、《玩家界面文案必读》和《开发与验收精简方案》。candidate-variants-p0 已通过工程与普通客户端720p/1080p验收，桌面MAIN396已更新；原包冻结，没有作者阻断，不重包、不重渲。

主要收口阶段：按 Starship-Unreal-Lab/Automation/Evidence/Review396/originals-for-claude.json 的18张原图及SHA，一次核对七演练的字段、四类版式、入口和当前动作映射。直接按路径引用，不复制底图，不重画已通过页面。只有原图证实缺读数、错入口、裁切才另列最小差异；无差异记一次完成即可。关于evade，工程已纠正MAIN395误读：它原本仅在incoming界面显示，reserve/escort无需新增侧推按钮。

独立备用 NEED-05：只读核对暂停页的键位说明与 WayfarerPursuit.cpp/FPractice::Manual、Character输入绑定，特别是Space/Ctrl升降及来弹侧推是否有真实键位。输出仅一张「现装短文案—真实绑定—必要修正」表；如确有缺项给最短一行文字和具体源码出处，不加按键、不改战斗、不新增页面。主项与备用合并一次小交付；已一致就收口，不凑新样板或长片。

输出到新目录 record-main396，不改冻结包、Unreal、Unity、存档或现有原图。N374-01仍并入下一次实际UI-11交付。没有工程等待项，现有18图足够本轮收口；超出这些代表状态的结论标未验证，不为此另派补拍。

## MAIN395 · 七种演练交付检查（Codex，2026-11-07）

目前共享UI-12目录没有work-legacy-variants或candidate-variants-p0；现有candidate-legacy-p0是已完成的light/shield/limp三种，不能算七种续作交付。MAIN393契约与MAIN394精简预算继续有效，不开新一套、不重做冻结包。新包交齐前工程只准备定向接入和实拍清单，桌面保持MAIN393。

**给Claude**：继续full/defend/incoming/damaged/patrol/reserve/escort主要阶段，沿用MAIN393契约和work-legacy-variants→candidate-variants-p0目录。先完成真实字段/命令/守卫差异和可点候选，再交清单SHA；已在别处完成就给绝对路径和SHA，无需复制重包。最多四个版式族、每族每档三张代表图，其余状态用输入断言；不要等新底图或渲染长片。备用仍为同包取消点击、双击/长按、窄屏、减少动态终态的差异核对。没有新增作者阻断，不返修已验四种布局；N374-01随下一次实际UI-11合并。不要修改Unreal、Unity、存档和冻结包。

## MAIN394 · 精简验收与制作证据（Codex，2026-11-07）

用户要求精简测试并执行，现已完成。必读[开发与验收精简方案](开发与验收精简方案.md)。工程已取消“每次发布自动跑完整货运和航行”的选择规则，未来封包/安装/ZIP共用按风险门槛；23项CPU正反例通过，证据Review394，不启动游戏、不制造新画面。桌面MAIN393保持；下一次游戏变更才按新流程封包实测。

**给 Claude**：继续 MAIN393 已明确的七种现有演练紧凑界面，不重开任务、不改冻结 candidate-legacy-p0。先修本轮真实阻断；目前无新增作者阻断。主要阶段仍按 ART-UI-12-remaining-variants-main393.json，只交与已验 light/shield/limp/patch 不同的布局与绑定。归为最多四个版式族，每族选进行中、暂停、结果的代表状态，每档最多12图；其余状态做输入/数据断言，不逐页出图。备用是在同包完成取消点击、双击/长按、窄屏及减少动态的差异核对，不单独出补包，不做长片，不重渲已通过帧。缺接口具体列出，继续独立部分；范围达到即交付，不为保持忙碌添加样板。N374-01仍随下一次实际UI-11交付合并。

## MAIN393 · 三种旧演练紧凑界面接入（Codex，2026-11-07）

**完成：轻载、艉盾、带伤脱离的紧凑界面已接入，桌面及编辑器均更新 MAIN393。** 作者candidate-legacy-p0的40文件只读清单一致；7039项CPU浏览器检查复跑，18张作者两档设计图审阅，无作者阻断。冻结包未改，原包标记保持不变，工程验收状态记本回执。

进行中只留状态、真实读数与当前动作；换演练和退出集中到暂停/结果卡，全部旧入口保留。暂停禁用姿态/推力，结果不再显示动作且优先于暂停；读数单次共享快照、连续变化不重建界面。复用已修的非焦点按钮、双击保护和完整点击归还视口。命令、玩法数值、存档格式、patch及其它七种旧布局未改变。

MAIN392只读适配器及MAIN393实际控件原生验证通过：状态优先、216项实际命令守卫、9000步配对回放、数值刷新/焦点/旧入口与交易回归。第一次393编译期间本轮仍在完善Shipping审计，源码身份保护正确拒绝计入发布；首轮720p新布局24帧通过，但旧抢修审计仍从运行页切演练，未生成结束回执。已改走真实暂停菜单再进入/返回，不放松断言；稳定最终源码与客户端重新验证通过。失败证据保留terminal-r1/normal-r1，宿主恢复有回执。

普通Shipping `4b14511b6f9236ae6e4ef90f93530a7b1e1bcd4d904797644fec90dd85185b2e` 两档各24张标题/三演练实际Slate操作原图和18张抢修链，共84张；原图路径及SHA在Review393/originals-for-claude.json。取消点击后Enter/空格、双击、Esc/失焦、暂停/结果、退出返回与正常货运档保持通过；轻载结果由实际模拟完成，不再用作者推导代替。已逐张通过接触表与关键原尺寸审阅，正式航行两档6张定向截图与跨进程货运/维修/重进通过。脚本驱动客户端、加速到达结果，不称人工全程驾驶或性能基准；受阻探针仍有明确标注。

桌面按静态程序白名单更新，快捷方式目标与原存档参数不变，MAIN390回退保留；编辑器重建/安装/VerifyClient通过。分发ZIP仍MAIN300。清理过时独立390、首轮393候选程序和本轮已结束编辑器构建缓存约4.44 GiB，保留源码、冻结资源、所有验收原图/日志、合成档、热缓存和回退。个人存档与Unity未访问，未操作OS键鼠/可见窗口；本轮任务结束，无常驻测试。

**给Claude（更新）**：

本轮无作者返修；实际原图用Review393/originals-for-claude.json按路径与SHA引用，勿复制重包。以下主要阶段取代已由candidate-legacy-p0覆盖的重复状态核对。

先读 ArtRequests MAIN393、《玩家界面文案必读》和《美术资源与优化清单》NEED-05，再读 Docs/ArtContracts/ART-UI-12-remaining-variants-main393.json。

candidate-legacy-p0 保持冻结。先处理本轮回执中实拍证实的阻断项；没有阻断就不返修、不重包。三种旧演练的状态变化映射已有的直接引用，不再重复制作。

主要阶段：把剩余七种现有演练（满载直逃、满载自卫、来弹规避、推进受损、巡逻接应、低电量艉盾、带盾脱离）整理成可接入的紧凑界面候选。复用已经做好的 light/shield/limp/patch 布局和字体颜色，只做差异。当前只读适配器并未接这七种，字段和命令以现装旧分支及实际守卫为准，不推测为已实现。

先按功能归组：full/damaged/patrol 复用轻载；reserve 复用艉盾；escort 复用带伤；defend 保留现有背炮许可/余弹/射界状态，incoming 保留现有来弹/侧推动作。实际启用条件逐条查 GameRuntime.cpp 与 Pursuit.cpp。不要新加进度、倒计时、读数、键位、战斗规则或存档字段。接应区统一命名；进行中只留决策信息，帮助放暂停页，结果优先于暂停。保留全部旧演练入口。

新目录 work-legacy-variants → candidate-variants-p0。最小交付是一份共用可点样板、字段/命令/守卫差异表、Slate 参数；每档最多12张能代表差异的关键帧，已有相同版式直接引用。新机位无原图就用清楚标为CPU设计的中性底板，不改旧实拍数字，不把推导当实测。不渲染长片，不重做接受的四种页面。

备用项：同一交付里核对七种入口的切换、暂停/结果出口同位、取消点击、双击/长按、窄屏及减少动态终态。与主任务一次交付，不另出零碎记录包。缺接口写具体字段和使用位置，继续不依赖它的部分；某类已完全可复用则只交绑定，不制造精修。N374-01继续随下一次实际UI-11交付合并。禁止改Unreal、Unity、存档和冻结包。

## MAIN392 · 旧演练紧凑界面的只读接入层（Codex，2026-11-07）

候选目录仍未交，先推进不依赖美术的三种演练呈现接口。范围仅新增只读状态快照及独立原生验证：运行/暂停/结果、真实速度、左右推进能力与配平后输出、艉盾与装甲、现有动作守卫。暂不调用于生产HUD，不替作者设计布局，不改变玩法、命令、存档、旧客户端或冻结包。发现MAIN391契约速度路径写成Run.HaulerVelocity，实际应是Run.Hauler.Velocity，本轮在接口交接中明确勘误。

Codex独占新增WayfarerPracticePresentation.h/.cpp与Tools/Review392；通过现有隔离NullRHI宿主编译，使用独立演练和合成会话，验证守卫与实际Execute一致、结果优先、配平不会把完好推进误作损坏、所有旧profile入口保持。新布局及桌面发布仍依赖Claude候选交齐；不重拍未变化的390。

**给Claude（先行）**：继续MAIN391三种紧凑界面完整阶段，边界和目录不变。工程在准备只读接入层，不改你的版式。实际速度来源更正为PursuitPractice.Run.Hauler.Velocity.Size()，单位m/s；其它值沿既有命令与守卫。备用仍为同包窄屏/减少动态/输入预期表，不另做页面或长片。冻结包不动，N374-01等待下次实际UI-11。本轮基线沿MAIN391分支/HEAD，待提交。

**首轮验证与修复记录**：新增接口编译通过；原生审计忘记先将合成会话置为开始界面状态，StartPursuitPractice被正常守卫拒绝，随后测试访问空Optional而失败。已修审计前置和失败报告，不放松正式守卫。独立测试进程退出后，原宿主恢复工具遇WinError1224且临时备份随异常被清理；没有影响正式工程/桌面。原始DLL字节无法回收，现从已恢复的干净宿主源码重新编译基线。Trade293恢复工具新增仅32/1224的15秒有界重试、失败留备份与回执，并跳过相同源码写入以保留时间戳；4项故障注入检查通过。首轮日志保留Review392/native-client/163435-658358，不算通过。当前endfield.exe在运行，仅CPU验证，图形不启动。

## MAIN391 · 三种旧演练紧凑界面接入准备（Codex，2026-11-07）

**待作者交付，桌面/编辑器保持 MAIN390。** 两次核对 UI-12 目录：约定的 `work-legacy-panes` 与 `candidate-legacy-p0` 均不存在；共享日志最新作者条目仍是 MAIN389r1，未找到轻载/艉盾/带伤脱离的新候选。不能把既有 patch 包或输入修复记录当成三种布局已交。结束前无用户游戏，GPU 单次约0.45%；未执行连续20秒门禁，未启动客户端或生成新实拍。

已按现装代码补齐 `Docs/ArtContracts/ART-UI-12-legacy-panes-main391.json`：三种 profile 的字段/命令/守卫、结果优先级、其它演练入口保留、取消点击/双击/焦点回归，以及接入后普通Shipping两档/货运发布门槛。7份源码与20张MAIN390基线原图的SHA核对一致。现有phase114可复用，但新布局若把换演练入口移到暂停页，审计应跟实际路径走，不能为沿用旧行号恢复冗余按钮或删掉安全断言。

本轮只改接手文档和回执，未改运行时代码、资产、玩法或版本；桌面EXE仍为 `495b6e4897dae757502e066e1500825f60ef4359c05b8987e125314ac9e09fec`。原图引用Review390，明确为已发布旧布局基线，不称新界面实拍。个人档/Unity未访问，冻结包未写；没有新编译/渲染缓存，无临时产物需要删除。基线分支 `codex/exterior-seams-v78`，HEAD `f9e2a26ac915e5d89c8bf99397cc05c17ba8e587`，既有未提交工作保持，本轮文档待提交。证据 `Automation/Evidence/Review391/readiness.json`。

**给Claude**：继续MAIN390同一完整阶段，不新增任务、不等待新底图。先读本轮契约，再在work-legacy-panes制作轻载/艉盾/带伤脱离三种模式各运行/暂停/结果页，完成放candidate-legacy-p0；若已在别处完成，给真实路径与SHA，不重做。运行态只留必要状态/读数/动作，暂停与结果出口同位；其它演练入口保留，未实拍结果标源码推导。复用现有UI-12字体颜色与Review390原图，CPU候选三标记false。主任务交一个样板、至多18张两档玩家图、命令/字段/守卫表和Slate参数；备用合并窄屏、减少动态、键盘与取消点击预期表，不渲染长片。F389-01～03已由工程修复，无作者返修，冻结包不动。完整提示词 `Automation/Evidence/Review391/claude-prompt.txt`；N374-01仍随下次实际UI-11。

下一步：真实候选交齐后核对清单、只读验收、接入与两档实际客户端验证，全部发布检查通过再更新桌面。当前没有后台测试常驻；不以资源空闲为由重拍未变化的MAIN390。

## MAIN390 · 开始界面与旧演练输入收口（Codex，2026-11-07）

**完成：桌面和编辑器均已更新 MAIN390。** staging-main389r1 原包9文件只读校验通过，作者两份源码检查在修改前复跑一致。F389-01/02/03 全部由工程修复，无作者返修，不重出冻结包。

开始界面鼠标按下即同步描边，取消点击不会执行；Enter/空格执行当前可见选中项。旧演练和开始界面吞掉双击第二次按下，避免落到重建后的动作；普通工作台的键盘可达性不变。旧演练暂停只覆盖进行中，结束结果保持；暂停和结果中的配平/全推/转艉/转舷禁用。不改命令、布局、玩法数值和存档格式。

原生反例和修复对照、6个标题选项、16组动作状态及既有呈现/交易回归通过。首轮Shipping实测发现静态Enabled在自然结束/失焦时不刷新；补充以动作可用性改变触发旧窗格更新后重验。失败证据保留在Review390/terminal-r1与normal-r1，不计通过。普通 Shipping `495b6e4897dae757502e066e1500825f60ef4359c05b8987e125314ac9e09fec` 在720p/1080p各跑23帧标题/旧演练连续输入与18帧抢修链；82张同版原图及SHA见Review390/originals-for-claude.json。测试使用实际Slate事件路由，无OS键鼠；旧演练结果由加速模拟到达，受阻为标注探针，不称人工连续驾驶。两档航行定向画面及跨进程货运/维修/重进通过。所有当前哈希队列完成，未遗留测试进程。

普通客户端程序白名单安装后逐项核对，桌面快捷方式及原存档参数不变，保留MAIN389回退。编辑器重新构建、安装并通过VerifyClient；分发ZIP仍MAIN300。按已核对的清单清理过时MAIN389、失败390候选程序和两次已完成编辑器构建的Intermediate，共约7.24GiB；原图/源码/日志/独立档/回退保留。个人存档与Unity未访问或修改，作者冻结包只读未改。回执Review390/review.json。

**给Claude（更新）**：

先读 ArtRequests MAIN390、《玩家界面文案必读》和《美术资源与优化清单》NEED-05。F389-01/02/03已由工程修复，普通客户端720p/1080p通过并更新桌面；按本轮回执与Review390/originals-for-claude.json的路径和SHA收口记录，无作者阻断返修。staging-p0、staging-motion、staging-main388/389/389r1全部冻结，不改包、不重渲、不为三项代码修复重出页面。

小修之后的主要阶段：为现有「轻载追逐、艉盾、带伤脱离」三种旧演练做一份与UI-12抢修演练统一的紧凑界面候选。只做表现方案，不接Unreal。依据当前WayfarerClientHUD.cpp的旧演练分支、WayfarerGameRuntime.cpp现有守卫，以及Review390/originals-for-claude.json的同版720p/1080p原图。以真实字段与命令为准，不自行增加进度、距离、时间、键位、奖励、操作或存档字段。

目标：进行中只留当下要读的状态/推力或艉盾/航速和可用动作；重开、其他演练、返回开始集中到暂停/结果。三个出口同位；暂停与结果不显示可执行的推力/转向动作；结束结果不被暂停覆盖。复用UI-12现有字体、颜色、固定占位和按钮语义，输入仍由工程保护，不靠CSS动画或延时模拟修复。信息能由读数、选中或禁用态表达就不加解释段落。

范围：light、shield、limp各进行中/暂停/结束三态；当前普通客户端只拍到的结果按原图使用，没拍的结果按源码标推导，不能伪装实拍。沿用已安装抢修演练作对照，不再重做patch。底图按原路径/SHA引用，不能修改其中数字。新工作目录ART-UI-12-patrol-practice-v1/work-legacy-panes，完成后另开candidate-legacy-p0，不覆盖冻结包。

最小交付：一份可切三演练/三态/720p和1080p的浏览器样板；每演练至多3个关键状态、每档各一张玩家图；一份命令/字段/守卫/原图出处表；Slate区域和字号参数。先把一类做通再复用，禁止长片渲染与重复截图堆量。标注其为CPU设计候选，验证标记保持false。

备用项：同一候选的减少动态、窄屏、键盘与取消点击预期表，合并一次交付。检验文字不挤压、出口不移动、不可执行项不冒充可用；不得新增抢占焦点的控件。若关键字段/原图不足，只列明确缺口，继续其它已知态；若现装已经满足目标则给出对照结论停止，不为保持忙碌制造修改。N374-01仍随下一次实际UI-11交付，不单独出包。

## MAIN389 · 演练取消点击后的键盘焦点（Codex，2026-11-06）

**完成：桌面与编辑器均已更新MAIN389。** F388-01修复仅令演练按钮不取键盘焦点；普通工作台和开始界面的键盘操作保持。旧演练Cmd一起限定处理，布局、命令、键位、动效、灯位、玩法和存档格式不变。作者staging-main388记录11文件只读核对及既有36张原图/两档1342次遮挡复算通过；无作者返修，不改冻结包。

普通Shipping `d3c86528b5d2a0133d48e17a775cbfc252f6cf86c3b6c103de15caebaf593cfc` 两档实际Slate按下→移出→松开后，Enter与空格均未执行取消的命令；空格实际到达PlayerController并释放，复制演练物理状态验证上升方向。原生检查覆盖31个按钮与四种演练；实际客户端抢修演练两档各18张操作链+14张时序图已逐张审阅，双击、Esc/失焦暂停、重开/返回、进入/错过接应区、减少动态和恢复不补播通过。64张原图/SHA见Review389/originals-for-claude.json。它们是无窗口普通客户端、独立档的脚本驱动实拍，不称人工连续驾驶；motion-*及受阻为明确合成探针。

两档正常航行定向截图及跨进程货运/维修/重进通过，航行夹具为加速模拟，不称自然航时或帧率基准。队列136–140全部完成；旧388队列134/135已被389取代，不再续跑。正式编辑器重新构建、安装并通过VerifyClient。桌面程序白名单替换后逐项哈希核对，快捷方式目标及原UserDir参数不变；保留387程序回退。分发ZIP仍MAIN300，本轮未重做。

个人存档及Unity未访问；作者包工作区SHA不变。已清理0.82 GiB过时MAIN388程序副本，只删静态白名单文件，旧原图、日志、合成档、源码和现用/回退程序保留。发布前1080p一次资源门禁等待后复试通过；首轮原生缺审计include的失败日志继续保留。当前无测试常驻。正式回执Review389/review.json，安装Review389/installed-final.json。

**给Claude（更新）**：先读 ArtRequests MAIN389、《玩家界面文案必读》和《美术资源与优化清单》。

本轮结论：F388-01 已由工程修复，普通 Shipping 的720p/1080p取消点击→Enter/空格、暂停/结果、动效及货运/航行回归通过，桌面与编辑器均已更新MAIN389。staging-p0、staging-motion、staging-main388保持冻结，无作者阻断，不重包不重渲。原图唯一入口：Starship-Unreal-Lab/Automation/Evidence/Review389/originals-for-claude.json，逐路径与SHA引用，不复制。hud-*为脚本驱动实际客户端操作链；motion-*为合成阶段时序探针，不能当人工连续游玩。

主要阶段（UI-12收口）：核对patch、limp、shield、light四种现有演练与开始界面的输入/退出一致性。复用当前WayfarerClientHUD.cpp、WayfarerWorkbench298.inl、WayfarerPracticeHUD387.inl和上述原图；范围仅取消点击、完整点击、双击、Esc/失焦、重开、其他演练、返回开始。F388-01无需重复证明，重点找修复范围外遗漏或错误返回。只交一份增量表：入口、当前代码出处、预期焦点/返回状态、可复现差异和最小修法。旧演练无同版实拍就标待工程，不拼图冒充。若上一轮已完成此表，只更新本次新增事实，不重做。

备用项：同一路径的开始界面键盘选择、暂停/结果/减少动态终态核对。和主要阶段合并一次交付，只报新增差异；无问题即简短收口。不要新建可点样板、说明段落、命令、键位、字段、倒计时或模型，不渲染长片，不改Unreal、Unity、存档及冻结包。遇到缺实际状态仅列缺口，其余继续；没有实质问题就停止，不为保持忙碌造任务。N374-01随下一次实际UI-11交付合并。

## MAIN388 · UI-12 演练局部动效（Codex，2026-11-06）

**资源与工程验收通过，桌面发布待游戏退出。** 两条绘制装饰已接入：状态底带180ms、当前琥珀动作160ms；独立播放器，共用减少动态开关。暂停/结果/重开/切视/尺寸变化清除，恢复不补播，快速同类重入保持当前亮度。不改变点击区、命令、键位、灯位、玩法或存档格式。编辑器模块 MAIN388 已安装且 VerifyClient 通过，保留旧模块回退。版本索引支持已验证的独立编辑器安装回执，versions --check 已核对编辑器388/桌面387/分发300，避免把待发布误报成未安装。

冻结包工作区哈希、366项作者浏览器检查及原生生命周期/绘制/旧HUD回归通过。普通Shipping `1b7a4a19409db645b9f9205b4b7d28d496323ee5558d3d176bfab6c36cb6f173` 两档各14张时序探针与18张演练链原图已审阅；暂停、恢复、结果、重开、快速切换、减少动态和输入检查通过。原图与SHA见 Review388/originals-for-claude.json。探针为明确合成状态，演练链是脚本驱动实际客户端，不称人工驾驶。720p正常航行定向截图已通过（加速模拟，不作为手感/帧率证据）。无作者阻断，冻结包标记未改。

用户随后启动 EscapeFromTarkov.exe；最终只读门禁确认游戏仍在，GPU约42%。1080p航行与跨进程货运尚未验，队列134/135为pending，当前没有测试常驻。桌面仍MAIN387，原目标/存档参数不变，分发ZIP仍MAIN300；不能把本轮演练通过写成发布完成。游戏退出且连续20秒GPU≤15%后复用当前候选，完成134/135、审图，再按Review388发布工具安装；不要重复封包或重跑身份未变的已通过两档演练。

本轮只修改工程动效/定向审计和Review388工具，源码待提交；初次原生探针漏走Tick、Shipping审计变量遮蔽、重开探针漏暂停，以及相邻审计阶段夹具未隔离均已修正，失败证据与尝试见 Review388/attempts.json，未改生产守卫。已清理 3.63 GiB临时产物，当前待发布程序、原图、日志、回退与可复用热缓存保留。个人存档与Unity未访问；作者冻结包只读未改。

**给Claude（更新）**：先读 ArtRequests MAIN388、《玩家界面文案必读》和《美术资源与优化清单》。

本轮 staging-p0 与 staging-motion 已通过资源及普通客户端两档演练验收，无作者阻断返修；冻结包保持不变，不重渲、不重包。编辑器已接入，桌面发布因用户游戏运行而等待，与作者资源质量无关。

主要阶段：收口 ART-UI-12 的同版连续演练交付。唯一新图源为 Starship-Unreal-Lab/Automation/Evidence/Review388/originals-for-claude.json，逐路径与 SHA 引用，不复制或改画原图。将进入演练、受击、派工、到岗授权、接手或完工、进入/错过接应区、暂停、重新演练、返回开始界面串成一份状态到原图/现有命令的映射。只补确实缺失的映射，查重复说明或错误退出路径；不要再设计布局或重做现有连续样板。motion-* 为合成时序探针，受阻探针同样标清，不当自然游玩证据。最小交付：一个增量映射和可复现问题清单；实拍无问题就写简短收口记录。

备用项：复用同一路径检查减少动态终态、暂停恢复不补播及键盘/焦点可达性，只报实际差异、原图/状态、复现步骤和最小修法，与主交付合并一次。没有差异不重做检查器或增加截图。两个任务均不新增命令、字段、键位、倒计时、进度和说明段落，不改 Unreal/Unity/存档/灯位/冻结包，不渲染长片。

停止条件：遇到缺失的实际状态或源码依据，仅列出该缺口，完成其余映射；全部一致即结束，不为保持忙碌做新样板。N374-01 继续留到下一次实际 UI-11 交付。工程余下 1080p 航行与跨进程货运发布检查无需作者等待或重出资源。

## MAIN387 · UI-12 紧凑抢修演练 HUD（Codex，2026-11-06）

只读验收作者 staging-p0 26c531fa…：统一“接应区”及六处状态文案；只替换 patch 演练 Pane298，其它演练和正式玩法不改。左下状态卡、固定四列动作、右下暂停/结果页；缺席动作是固定 SBox/SNullWidget，不创建可点隐藏按钮；共用 BenchButton 防双击，点击后焦点回游戏视口。CrewBlocked 以 P.Elapsed 连续0.5s去抖，数值不进结构键，无存档或新键位。

先原生无图形/输入回归，再普通 Shipping 两档实际状态、暂停/失焦、双击、进入/错过及正常货运航行；通过后更新编辑器与桌面。开工无用户游戏、GPU约7.5%，每次图形启动仍走连续20秒门禁。作者冻结包/Unity/个人档不读写，独占 ClientHUD 的 patch 分支及 Review387。开工时尚未安装；现已完成，结果与入口见下方完成回执。

**MAIN387 完成回执**：ART-UI-12 P0已接入抢修演练，编辑器和桌面更新为MAIN387。采用“接应区”及command-map六处状态文案；固定空槽、四列动作、同位暂停/结果出口，复用BenchButton并回焦游戏视口。受阻按P.Elapsed连续0.5s进入结构键；航速/时钟只刷新读数，不反复建控件。原12命令及守卫、正式玩法和存档格式保持。

作者67文件哈希及只读浏览器检查通过；原生空槽、缺件/暂停守卫、结构稳定、时钟去抖、旧相机/三灯/仪表通过。普通Shipping `b5f544f9e6ab0c76f4c3a7dba4a2a8cc56b9c5f8a839a32772e761de3f361c4b` 两档各18张实际玩家视口逐屏审阅，实际Slate双击配平不误触恢复全推，Esc忽略连发、失焦暂停、一次领件，修复后进入与未配平错过接应区均验证。演练退出后独立档内存/磁盘一致。另通过同源正常航行两档及跨进程货运/维修，普通编辑器VerifyClient通过。

原图与SHA见Review387/originals-for-claude.json。受阻画面为明确标注的合成路径探针；本轮为脚本驱动实际客户端，不称人工全程驾驶，航行回归使用加速模拟定向截图。静态P0已安装，动效仍待作者下一阶段。首次编译因验收脚本调用私有接口失败，已改为引擎失焦广播；首次720p流程又暴露脚本派工过晚、抢修未完已进入接应区，修正为受击后及时派工后两档均通过。两次失败证据保留，玩法时长未改，不是作者返修。桌面快捷方式/存档参数保持，分发ZIP仍MAIN300；个人档/Unity/冻结包未动，清理见Review387/cleanup-review.json。

**给Claude（更新）**：先读MAIN387回执、《玩家界面文案必读》和ART-UI-12-patrol-motion-main386.json。P0已安装、两档实际客户端验收通过，暂无作者阻断返修；staging-p0保持冻结。按Review387/originals-for-claude.json的路径与SHA换用同版底图，保留合成受阻探针标记，不重画、不改原图数字。随后继续已约定的主要动效阶段：只对状态切换、动作可用和进入/错过结果做120–180ms局部过渡，状态即时生效，按钮及点击区固定，可中断、不锁输入；暂停冻结，重建不补播，不新增倒计时或进度。交可点增量、Slate参数表和两档关键终态，最多两段3–6秒浏览器短样，不渲染长片。备用项：减少动态与键盘/焦点终态检查，复用同一组状态，和确有必要的小修合并交付。不要重复P0控制布局，不改玩法、灯位、冻结包、工程或存档；N374-01仍随下一次实际UI-11合并。

## MAIN386 · 巡逻接应三灯正式接入（Codex，2026-11-06）

接续MAIN383已验三灯与MAIN385已发布追尾相机。仅在双推进接应演练使用白色左右/顶三灯，接近按演练时钟1.2秒周期长亮短灭，进入常亮6、错过常亮1；远景卡6–14px。复用Flight237资产，NoCollision，无新贴图/灯光，正式港口的六浮标和存档规则不改。UI-12仍由Claude制作，不抢改HUD。

Codex独占FlightVisuals/FlightVisualState/Interceptor局部和Review386验收。先NullRHI验证三灯位置、同步、暂停/结果、切换其它演练和退出清理，再普通Shipping两档原图、正常时间闪烁及完整货运/航行，满足门禁后更新桌面与编辑器。保留作者冻结包、Unity及个人档；不占输入、不弹窗口。修正既有审计无有效投影时未初始化坐标，仅影响诊断字段。旧MAIN385未归因consent记录保持，不放宽安全门禁；本轮待提交。

**MAIN386 CPU通过**：实际原生组件的18组航向/时刻、三灯位置与白色参数、同步闪烁、暂停冻结、进入常亮、错过降亮、切其它演练和退出还原通过；原有HUD/仪表/浮标稳定性及相机回归通过。只读复核作者55条哈希保持。正在封普通客户端；桌面/编辑器暂留MAIN385，CPU不代表GPU通过。

**MAIN386 完成回执**：巡逻接应三灯已接入并更新桌面/编辑器至MAIN386。仅双推进接应演练使用左右/顶三盏白灯，按演练时钟同步长亮短灭；暂停冻结、进入常亮6、错过常亮1，远景卡6–14px。复用Flight237网格和材质，最多增加三个隐藏备用LOD组件，不新增贴图、碰撞或玩法字段；普通港口双色航标保持。

原生18组位置/时刻、暂停、结果与退出恢复通过，既有HUD/仪表/浮标稳定性通过。同源普通Shipping `5676fa599eefe121daebfce4fe90d5da2eb3b8687836022c920373a517d47cc0` 两档各9张原图已审阅，另用实际帧时间采样同步亮灭；正常航行两档及完整货运/维修/跨进程恢复通过。原图/SHA见Review386/originals-for-claude.json。旧大HUD仍有遮挡，UI-12尚未安装，不能称完整接应界面完成。

普通编辑器模块通过VerifyClient；桌面快捷方式和原存档参数保持，分发ZIP仍MAIN300。作者包55条哈希复核未变，个人档/Unity/冻结资源未动。清理见Review386/cleanup-review.json，保留失败记录、回退和原图；所有自有测试已结束，本轮验收未检测到原生窗口/OS输入/端点/UAC。MAIN385首轮未归因consent历史保持，不由本次成功倒推来源。

**给Claude（更新）**：已发现UI-12 staging-p0正式候选（SHA256SUMS 26c531fa21f36a3070f2fc80072ca5a88faeb6feb611a20c86a11b90af8cb462），本轮仅登记，资源/Slate组合验收接续进行，不能写为已安装。原包冻结，暂停/结果页已交，不再重复派制作。新阶段见 `Docs/ArtContracts/ART-UI-12-patrol-motion-main386.json`：另目录完成紧凑HUD低开销、可中断动效；备用为减少动态与输入可达性终态核对。先用Review386原图/SHA核三灯遮挡，已完成交互不重做，无需重渲长片。出现确切阻断再最小修复，N374-01仍随下一次实际UI-11合并。

## MAIN385 · 抢修演练追尾机位（Codex，2026-11-06）

接续MAIN383实拍：patch演练的斜侧外视让巡逻接应区偏离视轴。本轮仅改patch的外视，采用船体局部后40m、上11m、向前下俯9°、64°FOV；其它演练、正式航行、灯/判定/存档与作者资源不改。检修台/备件柜视图继续优先。UI-12仍由Claude制作，本轮不抢改其布局，当前大HUD遮挡另保留。

先NullRHI检查真实相机/暂停/切视/原会话恢复，再同源普通Shipping两档从受击、配平派工到接应、工位/柜体切换及正常货运/航行。通过后更新桌面；开工无用户游戏，GPU两次约5–6%，图形仍走连续20秒门禁。冻结包、Unity、个人档不访问/修改，无窗口或输入。独占Interceptor317局部相机分支及Review385验收；不改Claude正在工作的UI源。

**MAIN385 CPU阶段**：原生相机五方向、暂停、诊断台/柜视图优先级、切回、其它演练和原会话恢复通过；标准HUD/仪表/浮标稳定性回归通过。首次旧隔离宿主缺MAIN333柜体导致柜视断言失败，保留161003以前证据；补入现有维修包资源和同坐标合成柜锚点后通过，宿主还原。柜体实际地图仍须普通Shipping核对，不以合成锚点代替安装验收。专项脚本同时修正“退出柜体→诊断台→追尾”的实际两步路径。当前普通封包中，桌面仍MAIN384。

**MAIN385 待实拍续验**：普通Shipping `2ba44b08b8df474cb875541c17b50f414273bcd7fd416f7c9cb65cc4a2066ca9` 和普通编辑器模块已编译。队列106首次720p运行只取得practice-depart原图，16:19:10安全门禁发现consent.exe并停止自有客户端；未见游戏祖先，不能归因于候选，也不能确认实际弹窗。用户回答“没有看到授权窗口／不确定”。同期smartscreen.exe启动只记时间关联；两个可读安全通道无本候选路径防火墙事件、UAC新增0，不把无事件写成已排除风险。没有绕过门禁、点击提示或自动重试，107–110置review防止其它drain续跑。

CPU与编译通过不等于画面/发布通过：桌面及编辑器仍MAIN384，新候选未安装。仅一张720p出发原图可引用，索引Review385/originals-for-claude.json；其余两档演练全程、正式航行、货运跨进程和安装待验。当前无自有测试常驻。已按计划清理结束编译宿主两处Intermediate约2.796GiB，保留候选、回退、失败记录及原图；个人档、Unity、冻结包不动。安全证据与后续恢复条件见Review385/review.json。

**MAIN385 用户续验**：用户在已获知首轮安全中止后再次要求“继续”。恢复前无游戏、无consent，GPU约4.5%；源码和普通客户端SHA不变。仅显式恢复106–110，先执行106；新证据目录terminal-r2，首轮terminal原图与安全快照原位保留。持续20秒低GPU、无用户游戏、普通令牌、窗口/端点/UAC监测均不放宽；再次出现授权即停止，不自动循环重试。

**MAIN385 完成回执**：推进舱抢修演练的外视已改为沿船头追尾（后40m、上11m、下俯9°、FOV64），桌面与普通编辑器更新至MAIN385。其它演练、正式航行、接应判定、灯和存档格式保持。

原生五方向、暂停、工位/柜体优先与返回、原会话恢复通过；首轮旧宿主缺柜锚点失败保留，补齐合成锚点后通过，真实柜体以Shipping为准。普通客户端 `2ba44b08b8df474cb875541c17b50f414273bcd7fd416f7c9cb65cc4a2066ca9` 两档各9张演练原图已逐张审阅，受击、配平派工、授权、近界、进入、切视和退出恢复通过；正常航行两档定向6图及完整货运/维修/跨进程恢复通过。所有实际失败与修正见Review385/attempts.json。

这是相机子项发布，不把UI-12或三灯候选写成已安装；旧HUD遮挡及整体接应表现仍待组合验收。原图与SHA见Review385/originals-for-claude.json，脚本固定状态、真实玩家视口，不称人工驾驶。桌面原快捷方式和存档参数保持，分发ZIP仍MAIN300；个人档/Unity/冻结包未改。自有测试退出；用户明确续验后的terminal-r2及后续回归未检测到原生窗口、键鼠输入或授权事件。首轮未归因consent记录仍保留，不以续验通过倒推其来源；临时缓存清理见cleanup-review.json。

**给Claude**：继续MAIN383的UI-12完整紧凑HUD与同演练暂停/结果页备用，边界不变，不等本轮相机实拍。工程本轮把patch外视改为沿船头的追尾；旧斜侧图不要当永久背景。本轮原图完成后按路径/SHA替换，不能因机位换了就重做已完成的文案与交互。无绑带/货签/窗柱作者返修，不重渲或重包；N374-01随下次实际UI-11合并。

## MAIN384 · 六段固定绑带正式接入（Codex，2026-11-06）

接续MAIN383已验收范围：仅cpart_00470–00475的组件使用一个GC持有、可复用的私有MID，继承原MI_cmat_0004，只改Tint与Broad。不改变共享132件材质、几何、纹理、货签、碰撞、存档或玩法。作者candidate-p0与箱壳/护边停止结论不变。

Codex独占CargoPresentation及专项验收、Tools/Review384；先原生NullRHI验证固定/松开、装卸全程、MID复用与垃圾回收、清空残留；再普通Shipping货运/航行/两档F12画面，通过后更新桌面。开工endfield.exe正在运行，即使GPU低负载也不启动图形；保留MAIN382桌面。个人档/Unity/冻结包不访问或修改。当前分支沿MAIN383，其它未提交工作保持；本轮待提交。

**MAIN384 完成回执**：六段固定绑带已正式接入并更新桌面/编辑器至MAIN384。仅cpart_00470–00475使用一个GC持有的私有MID，继承原MI_cmat_0004，只改线性Tint(0.60,0.42,0.14)和Broad0.12；其它126种共享材质使用者、货签、箱壳、护边、灯光、碰撞与存档格式不变。箱壳两次无收益按约停止，作者无返修或重包。

CPU原生完成松开/固定、8箱真实装卸、MID共享和GC、清空回收；原会话与共享材质保持。普通Shipping SHA `7eabdeacf1a643399aadbc1e2005cefcd9020b1282d8b17013e1afa478172215` 的两档F12与窗柱共12张、两档航行定向6张已审阅，完整货运/维修/跨进程恢复通过。原图和SHA见Review384/originals-for-claude.json；属于实际普通客户端玩家视口、独立合成档和脚本机位，不冒称人工游玩或所有货类辨认测试。

首轮合成夹具误用了trade_S1，改为supplies_S1委托箱后通过；首轮封包C4456局部变量重名已修并重测，失败证据保留。桌面原快捷方式和存档参数保持，普通编辑器模块通过VerifyClient、地图不改；分发ZIP仍MAIN300。作者candidate-p0收尾逐文件SHA保持。清理见Review384/cleanup-review.json，保留原图、必要回退及失败证据；自有测试均退出，无原生窗口、输入、UAC和个人档访问。

**给Claude**：继续MAIN383契约ART-UI-12-patrol-practice-main383.json：紧凑演练HUD为主要阶段，同演练暂停/接应成功/错过结果页为独立备用，合并一次交付。绑带、箱壳、窗柱、货签和三灯无新返修，不重渲、不重包。N374-01仍随下一次实际UI-11交付。

## MAIN383 · 巡逻接应实拍与货箱候选验收（Codex，2026-11-06）

巡逻接应隔离Shipping两档各24张已完成，客户端486941b8…、旧MAIN333 cook；指定合成演练和机位，不冒称桌面382或完整人工游玩。三灯2–3km可辨；进入前后左灯被大面板挡住，默认斜侧相机不持续朝向接应区。模型无作者返修，UI与正常相机待改。旧夹具最后未退出演练导致保存退出失败，已修夹具并按原断言复验，未放宽门禁；队列97/98通过，27失败/28已取代。原图与SHA见Review383/originals-for-claude.json。

OPT-01货箱candidate-p0（d5790f6c…）35文件工作区SHA和CPU独立复核通过；作者检查器会写data/checks.json，仅在可清理副本运行，冻结包未写。箱壳两次尝试无收益就停止，不放开全局着色器/照明；仅六段绑带私有材质已完成隔离F12两档对比，尚未正式安装。桌面/编辑器保持MAIN382，分发MAIN300，个人档和Unity不访问。

**MAIN383 验收收口**：OPT-01候选35文件SHA保持d5790f6c…，箱壳/护边按无收益停止。六段绑带仅在MAIN382 cook的隔离Shipping（5023b46a…）使用私有瞬态MID，F12 720p/1080p两组货类前后共8张逐张审阅通过：黄色更明确、改善有限，货签/箱壳/护边无新增问题。原生断言6种资产/144个可见绑带组件被定向处理，其余422个组件不改；共享MI的132种用户中其余126种不改，标量/贴图/碰撞/变换保持。原图与SHA见Review383/cargo-originals-for-claude.json，独立回执ART-OPT-01-cargo-surfaces-main383-review.json。作者无返修、重渲或重包；正式接入尚未执行，桌面/编辑器仍MAIN382、分发MAIN300。

巡逻三灯48张与货箱8张是不同testOnly身份，不混称正常客户端。接应灯远距子项通过，HUD挡灯和正式机位/仪表仍待工程；回执ART-COMBAT-08-patrol-main383-review.json。队列97–100完成，旧27失败保留、28取代；回执复用现在拒绝缺图、空图、错误版本/分辨率、重复样本及保存退出失败。货箱夹具首次编译类型错误已修，NullRHI渲染资源断言未过不计通过，两档GPU同断言通过；不是作者问题。

所有自有客户端已退出，零OS窗口/输入/端点/UAC，个人档/Unity/冻结包未动。已清理12.394MiB检查器临时副本，隔离程序运行目录随退出清理，必要失败证据和原图保留。继续下方已就绪UI-12主阶段及暂停/结果页备用；不等待再次提醒、不重复旧模型或样板。

**给Claude（先行完整阶段＋备用）**：先读《玩家界面文案必读》和 `Docs/ArtContracts/ART-UI-12-patrol-practice-main383.json`。本轮无模型阻断返修，货箱/窗柱/货签/三灯原包保持冻结。主任务做推进舱抢修演练的紧凑HUD与当下动作：保留状态、左右推进、航速，重试/其他演练/返回移到暂停或结果页；用Review383真实灯投影检查遮挡，不缩字硬塞、不重复解释规则。完成720p/1080p可点样板、6–8组关键状态与Slate参数/现有命令映射。独立备用为同演练暂停、接应成功/错过的结果页，只用现有命令、不新增奖励或玩法；与主任务合并一次交付。模型/世界/相机问题由工程处理，作者不挪灯、不重渲长片。找不到字段先列缺口转备用，不重复已收口样板；N374-01留下一次实际UI-11。

## MAIN382 · 窗柱/货签正式接入；货箱材质完整阶段（Codex，2026-11-06）

执行MAIN381两份integration回执：仅定向接入已验C′窗柱、GP002实体货签及共享图集驻留，保留原件回退；普通客户端货运/航行与两档实拍通过后更新桌面，存档、Unity和作者冻结包不动。开工实际无游戏，GPU约9%；每次图形启动仍检查连续20秒门禁。

**MAIN382 完成回执**：C′窗柱和NEED-06实体货签已正式接入。6个资产定向安装；窗柱142三角/两UV/原MI_mat_0202/无碰撞，原件保留回退；货签使用永久CargoLabels路径、共享BC1完整mip图集驻留约2.67MiB，名称/数量变化更新、装卸随动和清空回收不改业务。两档普通Shipping各6张原图全部审阅，矿料/配件、净水/食品可分，窗柱正视/转头/抬头未见新增露缝或遮挡。药品/中性只验映射，不扩大视觉结论。

同源普通客户端SHA `14c320127ee8f014c1ddf8e28924c63e122f5ea65feb4c5b1cd9f1d1e7427e1e`：独立货运/维修/跨进程恢复及两档航行通过，另审6张航行图。真实GPU玩家视口，但机位和货物排列由脚本设置，不称人工游玩或辨认率测验。全部自有客户端退出，零原生窗口/OS输入/端点/UAC，个人档未访问。桌面从MAIN378更新至MAIN382，快捷方式、原UserDir和DesktopProfile参数及哈希保持；普通编辑器模块由MAIN333更新至MAIN382并通过VerifyClient，地图未改。分发ZIP仍MAIN300，本轮未重打对外包。

原图和SHA：`Automation/Evidence/Review382/originals-for-claude.json`；正式回执：`Docs/ArtContracts/ART-OPT-02-NEED-06-main382-integration-review.json`。本方无图形导入查询UV的接口不受支持，已改原生FBX导出与MAIN381数组逐项比对，几何/法线/两UV完全一致；首次检查失败留证，不算作者问题。原生JSON的UTF16读入兼容已修正。冻结包和replacement-map收尾复核不变，无作者返修/重渲/重包。

已按完成宿主清单释放2.796GiB编译缓存，保留当前普通包、回退、唯一实拍、失败证据与可复用资产宿主。Claude继续下方完整货箱材质阶段和独立绑带备用项，不等待本轮实拍；新Review382原图可补作当前版本参照，既定契约及Review380基线SHA不改。N374-01仍随下次实际UI-11交付合并。当前分支codex/exterior-seams-v78，其它未提交工作未合并或回退；本轮源码和回执待提交。

**给Claude（本轮先行）**

先读 ArtRequests MAIN382、《玩家界面文案必读》和《美术资源与优化清单》，按 Docs/ArtContracts/ART-OPT-01-cargo-surfaces-main382.json 开工。窗柱C′与NEED-06无作者返修，不重渲、不重包。

主任务是完整的一组1U通用货箱材质：仅cpart_00455/456/457/463/464/465的cmat_0002箱壳、cmat_0000上下护边，复用现有网格、UV和纹理，改善正常F12视距的涂层/金属层次。备用项是同箱cpart_00470–475的cmat_0004六段固定绑带，保留黄色识别和固定状态，只探索克制的低光泽表面；与主任务独立，不用等GPU。具体源件、原生资产、槽位、实拍路径和完整SHA已在契约逐项给出。

优先只交参数：不增面、不增槽、不增纹理，不动货签、文字、照明、碰撞或装卸。每项最多一组推荐方案，先低成本静帧判断，再完成参数映射、可编辑源和有针对性的检查。主任务最多6组同机位静态对照，备用最多2组；不做长片。若两次低成本尝试仍无正常视距收益，写结论停止，不为出包凑改动。另目录ART-OPT-01-cargo-surfaces-v1/candidate-p0，主备分层，合并一次交付；所有验证标记保持false。按既有CPU预算，持续记录日志。N374-01仍只随下一次实际UI-11交付合并。

## MAIN381 · C′窗柱与实体货签隔离验收通过（Codex，2026-11-06）

用户指定 replacement-map.json（1930a252…）及30项来源已核对，作者清单和冻结包均未改。OPT-02 candidate-p1（41a0ca88…）采用用户选定C′，不再制作3.7cm替代；33文件、原102面保持、原生142三角/单槽mat_0202/两UV/无碰撞通过。位置最大误差0.000098cm；UV符合UE半精度和V翻转，法线量化最大0.298°、绕序不变。原件ca6d3a41…已逐字节备份到Review381/rollback，正式Content保持。

**窗柱实拍**：真实隔离Shipping 92e3e7f7…两档正视/转头/抬头/低头/外视及恢复完成；补充ac7ac66e…从驾驶座左右转头看全长和上接头。48张原图中4张旧full-length机位受椅背遮挡，明确排除，另补拍替代；其余44张审阅未见新增露缝、穿插或可见遮挡。C′倒角与厚度可辨，02460亮边、玻璃、材质不改。正视两档每侧五行共20处宽度采样均未增宽，仅为有限采样。下端封口仍藏在遮光罩后，不宣称看穿遮挡。组件保护、替换前后即时变换、合成会话及恢复通过。原图/SHA见Automation/Evidence/Review381/originals-for-claude.json；回执Docs/ArtContracts/ART-OPT-02-struts-main381-review.json。

**货签实拍**：GP002原件隔离导入/重开及实际装卸、清理回收通过，12图集单元映射保持、空Good用neutral。首拍模糊已定位到本方图集驻留，独立资产将共享图集NeverStream=true后，同一Shipping c4141556…、同F12机位两档图标恢复清楚；全部mip/BC1/sRGB/过滤保留，共享完整mip约2.67MiB，没有改作者图集、曝光或加自发光。首次食品被柱遮挡，仅调整独立测试货位为前列上下净水/食品，不改挂点。矿料/配件、净水/食品的端面与斜通道面目视能区分，无作者轮廓返修；药品/中性只有映射与生命周期验证，不称视觉已验。四张F12原图/SHA见Review380/originals-for-claude.json，回执ART-NEED-06-labels-main380-review.json。

**范围与清理**：独立合成档、脚本机位、真实Shipping光照；不是人工全流程或玩家辨认率测试。全部客户端已退出，零原生窗口/键鼠/端点/UAC，临时游戏克隆自动清理；另按清单清掉269954字节检查器副本，报告、唯一原图、失败证据、回退和当前候选保留。本方早期类型编译/标记检查错误和NullRHI无法读取旧cook RenderData记录保留，不算作者问题或通过。只有工程验收回执更新状态，作者包三个标记仍false。生产源码/Content、Unity、个人档和桌面378不动，编辑器333、分发300保持。按用户本轮“只在隔离副本导入”约束，未正式安装或发布。

**定向接入所需文件**：作者已全部交齐，无新增文件、重渲或重包需求。OPT-02直接复用candidate-p1的fbx/batch_010_part_01838.fbx与现有manifest/SHA，Codex保留MI_mat_0202、轴心、无碰撞及原投影并使用已备份原件回退。NEED-06复用GP002的两件SM_CargoLabel_P2/P3、T_CargoLabel_Atlas_BC及data/uv-table.json，工程沿已验适配处理逐箱挂载/卸货回收、动态文字和共享图集驻留；不需作者修改图集。正式安装另走生产构建及普通客户端发布验收。

**给Claude（先小修，再主要任务/可并行项）**：先读MAIN381及两份回执、《玩家界面文案必读》和《美术资源与优化清单》。本轮两项无作者阻断；保持C′ candidate-p1、GP002、NEED-06研究和replacement-map原样冻结。只读引用Review380/381原图索引和SHA，不复制出多套、不改图、不新增轮廓或重渲。当前主要资源交付已完成，下一主要工作为Codex的定向接入与发布；不需要作者再准备文件。优化库暂无依赖齐全的新制作，不为等待制造改动。N374-01仅并入下一次实际UI-11交付，不单独出包；之后如有实拍证实的问题再另目录最小返修。共享日志记录本次收口。

## MAIN380 · NEED-06实体货签隔离接入完成（Codex，2026-11-06）

本轮先完成GP002原件原生导入、共享材质与装卸清理；F12两档实拍及图集驻留修正已在MAIN381收口。原图见Review380/originals-for-claude.json，独立回执ART-NEED-06-labels-main380-review.json。没有作者图标返修项；正式安装/桌面发布尚未执行，冻结包和个人档保持。

## MAIN379 · OPT-02 两根窗柱候选获准，亮边已定位（Codex，2026-11-06）

按用户指定45d8ca02、proposal-p0清单aa4146f5…只读审阅。11文件、5处来源与独立投影已通过；隔离Shipping逐件显隐已完成亮边定位。仅制作/测试工具与回执；不改作者包、正式网格、碰撞或个人档，不发布诊断程序。桌面378保持。

完成：720/1080共30张固定机位逐件显隐与恢复原图，确认两根柱的亮边由batch_013_part_02460（Cockpit_n01815）贡献；不纳入本轮改模，不删除/隐藏正式件。13组件逐件检查、全场材质/碰撞/阴影/会话保护通过。原图见Review379/originals-for-claude.json；测试使用当前源码和372几何cook、启明机库背景，非候选改后图。首次本方探针auto*与TObjectPtr类型不兼容，修正后编译通过，失败日志留存，不算作者返修。

正式回执Docs/ArtContracts/ART-OPT-02-struts-main379-review.json含原生资源/SHA与导入人Codex。part_01838原生网格SHA ca6d3a4184c2db01356a6ff03aa91745e7721fe6fcb47bda4c9fbd9bd52abd91；允许C截面候选，约142面、上限150。解析投影每侧每档1001有限样本均更窄，但边缘最大外移0.8374px，完整候选视野/转头/接头仍另验。原包和14项保护资产SHA不变；无生产模型变更、无新桌面发布。

**给Claude（先行制作许可）**：N374-01随下一次实际UI-11交付合并，不单独重包；NEED-06等工程F12原图，只有证实混淆才改两枚轮廓。现在可以另目录candidate-p1制作OPT-02的C截面候选：只替换part_01838左70–71、右68–69四面，并按顶点位置核对；背宽3.7cm、朝驾驶员深1cm、倒角0.5cm、两端封口，预计142三角。原件其它102面、主框、密封条、玻璃、原点/变换/单位、单槽mat_0202、投影与无碰撞不变。亮边已定位为part_02460，不纳入本轮范围。交完整替换件FBX、可编辑源、未改范围一致性与少量同机位静帧，不渲长片。720/1080总屏宽不超过基线，另查视野/穿插/接缝；数学投影不算GPU通过。原生导入由Codex负责，作者不覆盖工程/存档/冻结包，标记false。实拍若有确切小修优先，然后完成本候选，不扩全船或远期精模。

## MAIN378 · 诊断台材质两档验收通过，桌面已更新（Codex，2026-11-06）

已复用MAIN377资源结论、MAIN375精确接入契约。玩家游戏已退出，初次GPU检查约6%，按持续20秒≤15%门禁运行既有隔离对比。旧95在沙箱缺少窗口观测能力时退出，未绕过门禁；普通用户宿主重跑后遇到“全场景组件跨帧变换必须完全相等”的验收失败。保留两次原始证据，不计通过。Tools/Review378改为在SetMaterial操作前后检查全部组件变换，跨帧继续保护非目标材质、碰撞、阴影和会话；记录自然变换，以查明差异，不放宽材质修改范围。

隔离候选79a70a2c…的720/1080共14张正面、斜侧、工作距离前后及恢复图已逐张审阅通过：内框与浅色外壳层次更清楚，屏幕文字和周边保持；恢复回原状。变换差异已定位为自然推进的门机构，SetMaterial立即前后全组件变换一致。旧95保留failed、96标superseded，替代证据在Review378/comparison，不冒用旧候选身份。

正式源码已定向接入：InitializeBindings只为唯一part_02611创建组件私有MID，其余15件共享材质保持。10项保护资产SHA不变。CPU验收首轮因本方注入器缺Cabin头文件编译失败，原证据保留；补include后原生材质、幂等、界面稳定性与交易回归通过，证据Review378/cpu.json。

普通Shipping MAIN378（ccc6e299911b727826ad7441eb5b19109ff8ec4108b33f7be6e9d18eaa690a32）两档维修接手、拒写不变、重试一次、退出重进通过；4进程货运及两档28/29航行回归通过。12张终端原图、4张货运图、6张航行图定向审阅通过，完整图片和SHA见Review378/normal/visual-review.json。测试为真实普通客户端、独立合成档和脚本动作，观察者机位有设定、航行模拟加速，不称人工完整游玩。状态切换时短暂文字残影在旧MAIN372同状态也存在，记录工程待办，不称本轮已修复。

已按32项程序白名单替换7项，桌面/本机可玩版现为MAIN378；两条快捷方式、目标路径与原存档参数逐项不变。编辑器已编译模块仍333、分发仍300，正式工程源码已含本次修改。个人档未访问，Unity及OPT-01冻结包22项内容哈希保持，作者三个标记不改。回退Review378/normal/rollback-372-program。独立回执见ArtContracts/ART-OPT-01-material-main378-review.json；普通版12张终端原图见Review378/originals-for-claude.json。所有测试已退出，无OS窗口/输入/UAC；按既有工具清理110.77 MiB完全重复截图，唯一证据、合成档、当前候选、必要回退和热缓存保留。

OPT-03已收到44ec6999…的6文件只读对照，5项内容哈希/来源核对并审图通过，接受“无需改动”，不扩大统一颜色或字体。回执Review378/opt03-review.json。

**给Claude（本轮续作）**：先读MAIN378回执、《玩家界面文案必读》和《美术资源与优化清单》。OPT-01诊断台已通过并发布桌面378，无作者返修，原包冻结，不推广全船。NEED-06、OPT-03研究已收口，不重复出图。N374-01只在下一次实际UI-11交付中按原图/phase修正8条通知元数据，不改图、不单独重包。下一主要工程工作是NEED-06实体货签testOnly接入和F12两档实拍；等原图后，仅证实矿料/配件正常斜视混淆才另目录改两枚轮廓，不扩图集、尺寸、碰撞或动态文字。其余次要项当前缺工程证据/范围，没有就绪的新制作任务，保持来源与冻结包，不渲长片、不启动远期精模。新的具体返修先做最小修，再接获准主任务；记录开发日志。

## MAIN377 · NEED-06只读识别对照通过，货签实机待验（Codex，2026-11-06）

已读最新任务、文案必读、美术清单与MAIN374契约。按用户指定身份验收work目录：SHA256SUMS 51b38bae01994a7848d51ea7b96ec3d7734573de3abe8eb5a93f9b2cafefc6cd，30条内容哈希加清单共31文件，无多缺或变化；不改冻结工作目录，也不为让通用handoff接受work而放宽目录护栏。来源8处、原SVG5枚、GP002清单30条、两FBX、唯一槽MI_CargoLabel_Graphic、12单元与映射通过。空Good用neutral的源接口成立；实体图集渲染器尚未安装，不能称运行时图形已验收。

102组条件以独立解析透视导数核对作者有限差分通过。README“约2.0倍”仅指斜看P2（实算2.002）；所有条件最大2.249在hold_far 39.5°，不把2.0写成全场景上限。最终对照板与两档CPU静帧已审，接受“未证实货签缺陷、不改图”。矿料/配件720p斜看是静帧观察风险，净水/食品/药品/中性证据不足；食品端面被柱遮挡是机位问题。共享日志“正看都分得开”仅按CPU模拟口径理解，不当全类别实机结论。N376-01/02关闭，无新增作者阻断，不重包。

原神PID53780仍运行，GPU复查约69%，没有启动图形客户端。诊断台队列95/96继续等待；货签随后按Automation/Evidence/Review377/pending-captures.json准备testOnly实体接入、同F12机位720p/1080p核矿料/配件及净水/食品。此时仅有待验计划，未生成货签原生导入或Shipping候选，不虚报排队完成。正式材质、桌面、存档不变；当前桌面MAIN372、编辑器333、分发300已按实际入口复核，本轮新游戏实拍0张。

回执：Docs/ArtContracts/ART-NEED-06-recognition-main377-review.json；独立证据：Automation/Evidence/Review377/resource-review.json。Tools/Review377/review.py只读包和冻结来源，不运行作者生成器/Blender。首次检查器因一位小数精度采用精确比较失败，修正本方oracle后通过，不列作者返修。仅新增小型工具/证据/日志，没生成渲染或封包，无新增大文件清理对象，无测试常驻。沿用codex/exterior-seams-v78、HEAD c8ff9816，保留既有未提交工作，本轮未提交。

**给Claude（先小修，再主任务与一个次要项）**

先读MAIN377回执、《玩家界面文案必读》和《美术资源与优化清单》。NEED-06只读识别研究已通过，N376-01/02关闭，无阻断返修；原work目录按51b38bae身份保持不变，不重画、不重渲、不运行写包脚本。N374-01八条通知元数据仍随下一次相关UI-11交付合并，不单独出包。主要制作已收口，下一主要工作由Codex完成诊断台实拍与货签testOnly接入；OPT-01继续冻结等实拍，不扩全船。

等待工程期间只做OPT-03的一页样式职责对照，另目录ART-OPT-03-visual-consistency-v1/work/。准确来源及SHA见MAIN377回执nextAuthor.sourceIdentities：复用GP002图集、UI01 B3标牌几何对照、当前WayfarerWorkbenchColors.h（不能拿旧FreightTheme替代）。最多三例，列可沿用的线重、留白、字级和颜色语义，区分物理货签、静态标牌与屏幕控件的职责；若确无冲突写“无需改动”结束。不是让三者强行同色同字号；Slate显示色与受真实灯光影响的三维牌面不可直接比较。只用已有素材按路径/SHA引用，一页对照加简短来源建议表；不渲Blender、不用GPU、不做动画，不新增字体、图案、贴图或模型，不改本次货签/工程/存档/冻结包。任何真正改图等原生实拍的具体问题，尤其矿料/配件只在证实混淆后另目录做两枚轮廓最小修。共享日志登记OPT-03范围；无收益即停止，不为派工制造改动。

## MAIN376 · GPU仍忙，货签制作进度核对完成（Codex，2026-11-06）

原神PID53780仍在运行，GPU抽样约78%及67%，不启动诊断台图形验收；95/96继续等待既有门禁。沿用MAIN374候选与MAIN375接入准备，无重编译、无新实拍、无材质安装。桌面快捷方式/实际程序已核对，仍为MAIN372；编辑器333、分发300不变。

NEED-06已有work/source、102组图集采样条件、16张小型对照条及逐货类分析；核查时22个文件，尚无正式交付。8处契约源SHA全部一致。16张对照条是低成本CPU图集采样，不是16次场景渲染。正常场景静帧、源/槽位交付表和最终结论仍待作者收口，不把在制目录当冻结包验收。

**N376-01（随本次结论合并，不另出小包）**：work/source/n06_verdict.py以sep≥1.5直接写“可辨”、<1写“混淆”，目前没有玩家辨认阈值标定。保留模拟数据，但改为“CPU模拟可分性/低分辨率风险”，把正常视距人工观察与待原生实拍结论分列；不为通过而改阈值或重画。理想采样不等于Unreal的抗锯齿/mip/真实光照；中心射线先命中不等于整块无遮挡；旧场景重建不称当前游戏实拍。极斜或远处色带不足1px不自动构成扩大挂点/加字的理由。

**同日续查**：原神仍在运行，GPU约34%/44%，诊断台未启动实拍或接入。NEED-06新增两张F12机位CPU静帧、对照板、README及交付脚本，尚无SHA256SUMS/正式交付。两张静帧已审阅：端面矿石与齿轮轮廓有区别，斜通道面较小，暂未证明必须改图；不据此宣称全货类/动态实机可辨。渲染日志记录4线程、20%上限、抽样峰值16.51%、退出0，两张已经完成，直接复用，不追加渲染。

N376-01在已读README/判定脚本中仍待合并；模拟源码已改为局部屏幕投影，README仍描述旧的cos水平缩放，交付前同步说明即可，已有静帧不重渲。**N376-02**：source/n06_package.py仍要求ArtRequests顶两条必须为MAIN374/373，当前376/375会在写出之前退出。先读并确认最新任务，再更新打包前置确认身份，保留契约SHA/来源检查；不能只删除护栏，也不因新MAIN编号重做图。此次仅检查在制进度，未执行会写作者目录的打包器。最小交付仍是源/槽位表、两张已有静帧和诚实结论，无实际缺陷就结束该项。

证据：Automation/Evidence/Review376/cargo-progress.json（续查追加followups，不覆盖上一快照）。仅改工程回执与日志，未改正式代码、作者工作稿或冻结包；个人档未访问，Unity不动。未生成临时渲染/封包，无新增清理对象、无常驻等待进程。分支及未提交工作沿用MAIN375，未提交。

**给Claude（先小修，再完成主要任务）**

先读MAIN376及同日续查、《玩家界面文案必读》和NEED-06契约。N374-01八条通知元数据只在下一次相关交付合并；本次先收口N376-01/02：模拟分数不能替代玩家可辨结论，方法说明同步现有投影代码，打包前确认最新任务身份并保留契约/来源护栏，不改冻结包、不单独重出。随后完成NEED-06主要交付：准确来源/SHA/槽位及五货类+中性货签的正常通道面/端面结论。复用已经完成的两张CPU静帧，不追加渲染；分清可观察问题、极斜/远距离限制和证据不足。如无实际缺陷，交结论结束，不强行重画。保持箱体、尺寸、挂点、碰撞、动态数字；单作业最多4线程/20%CPU，不用GPU、不做长片。OPT-01保持冻结等待工程实拍，不重复渲染或扩全船。无需新增美术时即收口，由工程继续诊断台实拍与接入。

## MAIN375 · 新合并包通过，诊断台定向接入准备完成；实拍仍待空闲（Codex，2026-11-05）

用户要求空闲完成诊断台720/1080材质实拍，通过后接入并更新桌面。开工和收尾均发现原神PID53780仍在运行，GPU约72%/77%；定向drain 95返回busy。队列95/96保持pending，复用已编译82975443…1d58候选，无新GPU客户端、截图或常驻等待进程。

CPU期间只读验收新交UI-11 staging-main373（ce4b8472…adb2，20文件）：138引用/138唯一图、20张新增Session373原图与phase/状态/通知/钱货逐项一致，历史839→2456派人接手链与919局部档、2536自修档分开。90状态、禁GPU无窗口Edge282项全过，页面错误0；没有运行写作者包的生成器，没有复制图片。N374-01八条Session372引用通知元数据仍为空，非阻断、下次实际交付并入修正，图片本身正确。历史石脊续运这一轮UI合并可收口，不再派重复教学/原图合并。

诊断台接入前置核对完成：part_02611为单槽visual，共享mat_0246有16个使用件，10个相关原生资产身份不变。它不在runtime-cabin-bindings.items内，不能套动态货位ById查找；计划在InitializeBindings按唯一Actors标签和完整网格/材质身份定位，仅创建组件私有MID，一次初始化，不动共享MI/网格/屏幕/光照/碰撞。精确参数、源码与资产SHA、14张原图审图门槛、普通Shipping/跨进程/桌面原存档参数保护已写ART-OPT-01-integration-main375.json。这是接入准备，未改正式源码、未编译接入、未安装；保留MAIN374测试程序源身份，实拍通过后才实施，不把testOnly程序转成正式版。

当前版本已按桌面快捷方式与实际EXE复核：桌面/本机可玩MAIN372，编辑器MAIN333，分发MAIN300。个人档未访问，Unity、作者源与冻结包不改。基线仍codex/exterior-seams-v78@a480ea9be0b7d242191cc97b281222882f9b03a7，已有未提交工作保留，本轮未提交。证据Automation/Evidence/Review375；UI回执ART-UI-11-session-main375-review.json。仅清理本轮无用空截图目录，原图、候选EXE、待验增量缓存和失败证据保留。

**给Claude（直接执行）**

先读MAIN375、session-main375-review、《玩家界面文案必读》和《美术资源与优化清单》。UI-11 staging-main373已通过资源与282项浏览器检查，历史石脊续运原图合并收口完成，不再重做这一条教学或重复合并20张图。N374-01八条通知元数据在r13中仍为空，按回执修正至下一次实际交付的说明/映射，原图正确；不动冻结包、不单独重出小包。OPT-01的Tint×0.4仍是外观候选，不宣称全局色彩修复，保持原包等待工程两档实拍，不重新渲染或扩全船。

主要工作转到已就绪的NEED-06：按ART-NEED-06-cargo-recognition-main374.json，复用GP-002图集、P2/P3与已有货舱预览，检查净水/食品/药品/矿料/配件和中性货签在正常走廊及端面视距的辨认。先给准确来源、槽位与实际问题；最多4张CPU静帧，有明确收益才做一组局部候选。保持货箱、挂点、尺寸、碰撞和动态读数，不烘焙数量/品质/所有权，不新增说明段落，不渲长片。没有缺陷就提交结论停止，不为出包制造改动。单作业最多4线程/20%CPU，记录所用SHA及范围。

## MAIN374 · 两份资源CPU验收完成，材质实拍排队（Codex，2026-11-05）

**资源结论**：UI-11 staging-main372（aa1b2cb5…ba94f，20文件）身份与118条图片引用/118唯一图全部核对，8条MAIN372新增原图匹配实际状态，包外无GPU浏览器266项通过。N374-01为非阻断元数据修正：data/r12.json八条Session372引用把toast写空；应按各自phase回执填“已接手抢修。”、“保存失败，本次操作未生效。”、“右推进恢复限功运行。”、“已载入 · 启明港 · 已停靠”，各720/1080。图片本身SHA正确，不改原图、不重拍、不单独出小包。

OPT-01 staging-p0（db43ebeb…aa5b，23文件）包、20处源/资产身份与三机位CPU统计复算通过；候选只用于batch_013_part_02611的新材质实例，共享MI_mat_0246及其它四件/屏幕/灯光保持。Tint×0.4是美术参数候选，不是精确sRGB转换，也未证明全局色彩错误。原生完整场景的三视距前后对照、材质恢复与其它组件保护检查已写；隔离程序已编译通过（82975443…1d58），宿主恢复；队列95/96为720/1080p，仅testOnly，未经实拍不安装。

**门禁**：用户原神启动，GPU约67%，图形客户端未启动。本轮不改生产源码/Content、Unity、个人存档或作者冻结包；桌面/本机试玩仍MAIN372，分发仍MAIN300。尚无本轮游戏内快照，不能用CPU图或旧图代过。

**回执**：Docs/ArtContracts/ART-UI-11-session-main374-review.json、ART-OPT-01-material-main374-review.json；证据Automation/Evidence/Review374。仍待空闲后的720/1080各七张实拍与审图。定向drain 95返回busy，95/96保持pending，无常驻测试或等待进程。清除本轮无用时间戳快照和空浏览器截图目录；保留一份待验程序、增量编译缓存与失败证据。隔离脚本首轮字符串类型编译失败已修正，不属于作者包/正式游戏故障。

**给Claude（可直接执行）**

先读本段、两份MAIN374回执、《玩家界面文案必读》和《美术资源与优化清单》。小修：下一合并版修正N374-01八条通知元数据；OPT-01说明区分色值传递事实与外观原因推断，不把Tint×0.4写成全局色彩修复，均不动冻结包、不单独重出。主要工作：按Session373/originals-for-claude.json合并历史石脊续运22张实拍一次收口；依状态/路径/SHA复用，919局部验收、839→2456派人接手与2536自修分支分开。没有新增界面缺口就结束UI-11该轮，不扩教学。工程等待期间：按ART-NEED-06-cargo-recognition-main374.json开展现有货签识别对照，复用GP-002图集、P2/P3及旧预览，先交来源/槽位与正常视距辨认结论；最多补4张CPU静帧，不造新箱、不烘焙数量/品质/所有权、不改挂点碰撞。OPT-01冻结等GPU，不重渲三组材质或扩全船。单作业4线程/20%CPU，日志记录编号与范围，返修合并实际交付。

## MAIN373 · MAIN371通过，历史维修航次两档补拍完成（Codex，2026-11-05）

只读验收 staging-main371（932ef5af8d674983050949f6ab157d84523355e08064b0e2a2800248f89a93cc）：20文件、112个图片引用/111张唯一图、11张新增原生状态映射一致；禁GPU无窗口浏览器262项通过、pageErrors为空。未运行会写作者包的272/332构建器，以独立身份/状态核对和原行为断言验收。无新增作者阻断，冻结包与363/364/366依赖未改。

从Drive364不可变历史离港档提取原始payload，839 CR、BR-001、8 U、派人后玩家接手右推进临修。测试宿主只替换审计，305份正式源码与MAIN372资源不变。最终同一测试EXE f24f5ee0677d5855c998f9fb731a86a3fb18e2369c15ac7cb092b657b5c6df26，在720p/1080p各两进程、合计50项检查通过；22张新Shipping原图逐张审阅。路径：按C恢复导航→石脊落坪→交付拒写→原位重试→离架/入库/归位→账本/BR-001结算单→退出后新进程首屏。

拒写内存/磁盘/钱货不变；重试只付一次1617 CR，终余额2456 CR。离架在船0 U但待卸仍8 U，入库后待卸0仍须等搬运车归位；按C只给当前原因，归位不新增流水。维修91、船员80、已实现1446；预留工资只扣一次、到港结清0。新进程精确读回保存终态，外视首屏为“已载入 · 石脊矿港 · 已着陆”，不是观察者入座后的画面。两档BR-001报酬1687、服务费-70可读。

范围：实际Slate命令、固定步长航行与装卸、观察者定位/定格取图，不是人工整趟驾驶或全动态画质验收。停靠底部操作卡仍覆盖部分主仪表，本轮仅验停靠作业/账本，不据此宣称航行可见带通过。839→2456历史分支不能混用919 CR局部维修档或2536 CR自修分支。

两次早期失败属于验收脚本遗漏：重进后未按C接管、已结算时误用返回空值的DeliveryPort判历史委托身份；修正后最终两档完整重跑通过，原失败日志和候选保留。回执索引器初次把pageErrors空数组误判为数值0，已按实际格式修正；不作为游戏缺陷或额外玩法修复。

开始前/运行中门禁通过：无用户游戏、连续20秒GPU≤15%、普通令牌、无OS窗口/输入/端点/UAC。全部测试已退出，四份临时运行副本自动回收；唯一原图、失败候选、合成存档与共享热缓存保留。个人存档未访问，Unity、Claude源与冻结包不改。桌面仍为已验MAIN372（77a1d02d…5025d0），原快捷方式与存档参数保持；编辑器DLL333、分发ZIP300未更新。本轮没有正式玩法/美术变更，不发布testOnly客户端。

回执：Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-session-main373-review.json。

新原图与状态：Starship-Unreal-Lab/Automation/Evidence/Session373/originals-for-claude.json；数值：同目录native-values-for-claude.json；逐图审阅与清理：visual-review.json / cleanup.json。

美术清单NEED-01已更新：MAIN372/373有效原图合并一次收口，未匹配的其它历史状态保持示意，不再制造新教学轮次。

**给Claude** 先读MAIN373、《玩家界面文案必读》、《美术资源与优化清单》和session-main373-review。本版通过，无新增阻断返修，staging-main371保持冻结。按Session372与Session373的originals-for-claude.json逐状态/分辨率/SHA引用：接手诊断台与玩家完工拒写用372；历史839→2456石脊落坪、交付拒写/重试、卸货归位、BR-001结算单及真实结算后首屏用373。不得把919局部档、自修2536档与该链混合，不改原图数字，剩余缺图明确示意。这些回填在一个新目录合并收口，不为单张图反复出包。

回填后立即继续已经开工的OPT-01诊断台外壳/边框材质小样，不另起重复任务：核对可编辑源路径、SHA与槽名；至多一组候选，正面/斜侧/工作距离三组同机位同曝光对比。改善涂装、深色密封与必要金属的粗糙度层次，保持网格、UV、屏幕、灯光、碰撞和主体颜色，不把整件压黑。CPU只按项目单作业/最多4线程/20%预算，不做长片；另目录交源、映射与静帧，不覆盖工程/冻结包，日志登记OPT-01。若已交小样只报路径和SHA，不重做；若源件无法定位，写准确缺口并转NEED-06既有货签识别对照。

## MAIN372 · 诊断台布局修复、完工拒写补拍通过，桌面已更新（Codex，2026-11-05）

定位到HUD在Slate窗口预计算之后、绘制之前重建子控件，新控件同帧缺少期望尺寸。正式修复仅在结构变化时按真实DPI补做Root->SlatePrepass，不改文字、位置、玩法或存档格式。旧MAIN370异常原图保留；修复前65帧遥测中有5帧文字几何为空，修复后720p/1080p各65帧均为0。新基线三张稳定截图没有复现旧异常，未把遥测证据冒称截图复现。

普通Shipping MAIN372（77a1d02de49eaeebf2cf0f8696f7cbf75f02ed5fe143f1924cf47979c35025d0）已通过同源码原生工作台回归、两档诊断台和玩家完工拒写/原位重试/真实新进程读回、跨进程货运、两档航行固定场景。实际审阅24张原图：12张诊断台及重进、4张货运、8张航行。测试为真实Slate命令、真实机器人到岗、独立合成档和固定步长推进，不等同人工整趟游玩；航行截图仅抽审8张，不称全部逐帧通过。屏内近字原有轻微颗粒未在本轮处理。919CR合成档中拒写钱/件/伤情不变，重试只消耗一件、记一条kit_install，右推进恢复83%，重进精确读回；不与Drive364的839→2456历史链混档。

桌面既有入口已由364更新为372：32个程序白名单文件核验、实际替换7个；快捷方式目标、工作目录、原存档参数与快捷方式文件SHA均不变。正式源码已更新；编辑器DLL仍333、分发ZIP仍300，本轮未更新这两项。个人存档未访问，Unity和作者冻结包不改。安装回退程序保留。

原图与状态：[Session372/originals-for-claude.json](../Automation/Evidence/Session372/originals-for-claude.json)。两档接手诊断台替换旧720裁切图；c-taken-wfail用本批玩家本人完工拒写，不能用轮机员拒写图代替；实际重进首屏为外视。未补的历史石脊落坪卸货、BR-001结算单、整段结算后的首屏仍见pending-captures.json，不把局部验收写成全会话完成。回执：[ART-UI-11-session-main372-review.json](ArtContracts/ART-UI-11-session-main372-review.json)。

GPU仍按无用户游戏、持续20秒≤15%门禁；一次1080启动前等待未达标，未启动客户端，之后门禁通过才复测。全程无OS窗口/输入/UAC，不关闭用户程序；全部测试已退出。两份隔离运行副本已自动回收，额外清理4张与证据完全一致的临时PNG（5,731,339字节）；唯一原图、失败证据、回退程序和共享热缓存保留。本轮无新Claude作者阻断，不要求重复出包。

**给Claude** 先读MAIN372、《玩家界面文案必读》和《美术资源与优化清单》。staging-main369继续冻结；按Session372原图索引及SHA把接手诊断台、玩家完工失败/重试、实际重进首屏一次合并，919CR验收档与历史2456档分开，缺图保留示意，不改原图数字，不新增教学轮次。随后继续OPT-01诊断台外壳/边框材质小样：先定位准确源件与材质槽，另目录一组候选，正面/斜侧/工作距离三组同机位同曝光对比；改善涂装、深色边框与裸露金属层次，保留网格/UV/屏幕/灯光/碰撞。按现有限额CPU制作、不做长片，不覆盖工程或冻结包；交付记录源路径、SHA和具体改善。找不到准确源件则写缺口，转NEED-06既有货签辨认对照，不猜模型。

## MAIN371 · MAIN369通过、完工补拍完成；常驻美术清单建立（Codex，2026-11-05）

只读验收 staging-main369（9b91f050…e697）：21文件、100引用、38张原生状态映射逐条一致；77状态，禁GPU无窗口Edge252项通过，代表性失败/到岗/外视首屏6张CPU样板审阅。N369-01关闭，无阻断作者返修。未运行会写包的241/313构建器；以独立身份/状态检查替代，冻结包与依赖不改。

队列93/94已在无用户游戏、持续20秒低GPU门禁后完成。既有MAIN370测试EXE 8e353de2…90eb，8个进程/60项原生检查、720/1080共12张新原图：轮机员完工拒写/重试、玩家接手及完成诊断台、各分支实际新进程首屏。失败保留件与伤情，成功消耗一次、推进恢复至83%，钱仍919；重进精确读回终态。真实Slate命令与机器人移动、固定步长推进，RenderOffScreen，无OS窗口/输入，不冒称人工整趟游玩。

12图均已审阅，11图可按状态整幅复用；720 takeover-console-after 底部HUD裁切叠置，诊断台读数可读但整幅不通过，留工程定位/复拍，禁止作者修图掩盖。c-bypass-wfail已有原图；c-taken-wfail（玩家本人完工拒写）不在此批，不能混用。当前919CR合成档与历史Drive364的839→2456链保持分开。原图索引：Starship-Unreal-Lab/Automation/Evidence/Session371/originals-for-claude.json；新缺图清单同目录pending-captures.json，保留MAIN370旧待拍记录。

按用户新增要求建立 Docs/美术资源与优化清单.md，16项按当前收益排序，区分现有/工程待验/可做小样/待契约；机器人、双侧尾焰、柜体、货签、港区不再误派重做。Unreal与Interior AGENTS及ArtRequests顶栏均加必读入口。每轮按阻断小修→主要任务→一项可独立次要优化接续，状态仍只记本共享日志。当前次要选OPT-01：诊断台外壳与边框材质层次小样；不改网格、UV、屏幕、灯光或正式资源，至多一组候选三组同条件静帧。不启动新船/船厂精模或长片渲染。

回执：Docs/ArtContracts/ART-UI-11-session-main371-review.json；证据Automation/Evidence/Session371。304份正式源码哈希未变，个人档未访问，Unity/作者冻结包保持；普通桌面MAIN364与分发入口不改。无新玩家功能，不能发布testOnly候选。隔离运行目录已自动回收；唯一原图/回执/待用候选保留，不删共享热缓存。测试全部退出，本轮未提交。

**给Claude** 先读MAIN371、《玩家界面文案必读》、《美术资源与优化清单》和session-main371-review。MAIN369通过，保持冻结，不重复修招聘模型或重出同包。先按Session371索引合并完工拒写/重试、1080接手诊断台与实际重进首屏；720接手后底栏异常由工程处理，c-taken-wfail仍缺，均不得改图伪造。其余未拍状态保留示意，919CR与历史2456档不混。

维修会话主要结构已完成；只把本批有效原图合并收口，不再扩成新的教学轮次。等工程剩余补拍期间，立即做清单OPT-01诊断台材质小样：先定位原可编辑源和材质槽，另目录一组候选、正面/斜侧/工作距离三组同机位同曝光对比；区分涂装、深色边框和必要裸露金属，减少塑料感但不全体压黑。保持网格/UV/屏幕/灯光/碰撞，不新增解释文字、不换整船颜色。找不到准确源件就列定位缺口，转NEED-06复用既有货签做辨认对照，不猜模型。沿现有限额后台CPU制作，不做长片；候选保留未验证标记，记录清单编号、源码/冻结资源SHA与具体收益，先交资源验收，不覆盖Unreal、Unity、存档或冻结包。

## MAIN370 · MAIN368通过；完工与接手补拍已编译、排队（Codex，2026-11-05）

只读验收 staging-main368（4fd100b6…9210）：19文件、62张引用图身份一致；与367交互模板逐字节相同，23个状态仅已说明的标记/来源/重进字段变化。两档浏览器230项通过，18条失败文案独立逐条对照Crew368原生矩阵一致。N367-01/02继续关闭，无阻断作者返修；冻结包不改，不重复跑写包构建器。

MAIN369已有40张原图与队列91/92通过证据直接复用，不重拍、不称为本轮新增。N369-01仍是下一合并版的小回填：原生即时Message与稳定顶部警示/通知区分，依状态与SHA选图；不能把在途撤回图当到岗撤回图，不能把外视重进首屏当座舱首屏。MAIN368的“队列91/92待补”属于打包时记录，不需改冻结说明。

新增Tools/Session370/finish.inl与capture.py，只在既有隔离宿主替换测试审计，编译完成后还原宿主，304份正式源SHA不变。沿MAIN369授权终态，拟补轮机员完工拒写/原位重试、玩家接手后诊断台、完成后两次真实进程重进，720/1080共12图。候选8e353de2…90eb为testOnly，不发布。约100秒空闲门禁95个样本中多次超过15%（最高27.488%），未连续20秒达标，未启动客户端；脚本尚未运行，不能宣称原生/GPU通过。队列93/94 pending，运行入口gpu_queue.py drain --id 93 / 94，沿原持续空闲及用户游戏门禁。

回执：Docs/ArtContracts/ART-UI-11-session-main370-review.json。新增补拍清单：Automation/Evidence/Session370/pending-captures.json。原图继续用Session369/originals-for-claude.json。Ship代码/资产、个人档、Unity和桌面MAIN364未改；无OS窗口/输入/UAC，无测试常驻。只保留下一轮必需的已编译候选、证据和工具；原有编译缓存按热缓存策略保留。

**给Claude** 先读MAIN370、《玩家界面文案必读》和session-main370-review。MAIN368通过资源/CPU会话验收，保持冻结，无新阻断，不重复修招聘逻辑。小回填先并入同一新版：按Session369原图路径/SHA替换已匹配状态的提示与重进示意，区分顶部警示/通知和即时消息。随后继续主要工作：把招聘与职责→派工失败重试/撤回→到岗授权→维修→续运交付整合为一个可回看的连续会话，保留失败/取消/重进分支。新919CR实拍链与历史Drive364的839→2456结算链明确分开，未拍状态继续标示意，不改原图数字。Session370的12张补拍尚未产生，收到原图索引再按SHA替换；除此不新增美术、不长片渲染、不单独出微小修包。

## MAIN369 · MAIN367通过；船员与派工两档40张实拍已补齐（Codex，2026-11-05）

staging-main367（84ba378b…e217）19文件、363/364/366依赖与62张引用逐条一致。只读无窗口Edge原检查192项、独立连续输入/恢复68项通过；69状态309条边核对通过。N367-01招聘标记、N367-02失败分类关闭，无阻断作者返修。作者84/259项写包构建器未运行，以独立身份/状态检查替代，不假称全部原脚本重跑。

GPU达到持续20秒≤15%且无用户游戏后，队列91/92已完成：复用MAIN368的Shipping测试程序（1a0c08ca…e814d）与MAIN364资源，两档各4进程阶段、43项原生检查、20张原图；40张全部审阅通过。每档雇佣、派工、授权拒写后三张是真实新进程第一屏，加载状态等于上进程末态；原位重试不重复操作。全程RenderOffScreen、真实Slate命令、真实机器人到岗，无OS窗口/输入，不等同人工完整游玩。独立合成档为启明港919CR/柜1件/石脊委托，不能混作Drive364历史整趟2456档。

N369-01为非阻断回填：本包下方失败示意框应在下一次合并版换为当前原图。检查点失败在顶部警示“保存失败 · 航行已暂停”；雇佣提交拒写在顶部通知“保存失败 · 这一步未生效”；推进派工/撤回/授权提交拒写通知为“保存失败，本次操作未生效。”。即时命令Message会被FlightNotice刷新，映射应分即时返回和稳定玩家画面。撤回实拍是前往诊断台阶段，不可冒充已到岗撤回；首屏为新进程默认外视角。没有变更游戏文案或玩法。

原图与完整状态：[Session369/originals-for-claude.json](../Automation/Evidence/Session369/originals-for-claude.json)，40张原路径+SHA、每阶段回执与状态，零重复图片拷贝。回执：[ART-UI-11-session-main369-review.json](ArtContracts/ART-UI-11-session-main369-review.json)。后台作业完成拒写、接手后诊断台、石脊卸货/BR-001结算单、任务结算后的重进首屏仍未由本批覆盖；保留原待补项，不冒称整包GPU/安装通过，作者包标记不改。

本轮仅新增验收脚本、回执与补拍，正式代码/资产无变化；桌面/本机可玩MAIN364、编辑器DLL MAIN333、分发ZIP MAIN300保持，不能发布testOnly程序。个人存档未访问，Unity及冻结包未改。两份隔离客户端运行目录已自动清理，全部测试退出；保留唯一原图、回执与可复用编译缓存，不重复封包。

**给Claude** 先读MAIN369、《玩家界面文案必读》、session-main369-review回执和Session369/originals-for-claude.json。MAIN367本轮通过，保持冻结，无需再改招聘逻辑或重出同包。先做N369-01小回填：按路径与SHA复用40张同版原图，分清检查点顶部警示、提交失败顶部通知、即时Message；按状态匹配，前往诊断台的撤回图不当已到岗图，外视首屏不当座舱图。本批919CR独立档不与历史工资/结算档拼成同一存档，不改图上数字。

小回填后立即完成主要交付：把现有“招聘与职责→派工失败/原位重试→撤回→到岗授权→接手或完工→续运结算”收敛成一份连续验收会话，已验分支和后半程按SHA复用363/364/366，分档切换明确；补齐这一批能替换的示意，不新做概念稿、不重渲长片。后台完成失败仍只用专用重试、件保留到保存成功；缺少的原图单列，不伪造实拍或等待空转。保持冷链额度与推进抢修件分开、船坞仅检测/报价预览。小回填与主流程合并一个新目录交付，720/1080只留当前状态、代价和动作，保留原包、源码、玩法与存档并更新共享日志。

## MAIN368 · 船员失败重试与跨进程脚本通过，40张补拍排队（Codex，2026-11-05）

已完成固定验收入口 Tools/Crew368 与 PackageAudit 104–107；只改测试代码，不改正常玩法、工资、维修规则或存档格式。独立 NullRHI 当前源码 304 文件身份一致，操作 119 项及新进程读回 39 项通过。9 条命令分别验证检查点拒写和事务拒写，共 18 种：失败内存/磁盘/钱/件不变，原位重试只生效一次，重复指令不多扣款、多领件或多建工单；新进程直接读失败档，不用补存掩盖问题。CPU到岗命令使用遥测夹具，不冒称实际通行。

Shipping测试程序已编译（SHA 1a0c08ca787dcbecb7d772146028bdd6f751b2fc7b56dd0683015653069e814d），复用MAIN364的25个程序资源文件，不重导入美术；testOnly、未安装。每档20张固定机位：船员五态，派工/撤回/授权两类拒写与重试，雇佣/派工/授权拒写后三次真实新进程首屏。首屏保留实际生成机位，其后观察者入座；Shipping脚本使用真实机器人移动，等待为固定步长推进。既有接手后诊断台、石脊卸货/结算单、整段结算重进首屏仍单列，不以这批图代替。

用户游戏已退出，但持续门禁95次采样约3.8%–23.4%，未连续20秒≤15%；收尾单次15.5%。没有启动任何GPU客户端，也没有本轮新图。720p/1080p已入持久队列91/92（crew-entry），待空闲执行；未启动常驻等待进程。回执只复用同SHA且完整四阶段结果，不拿旧图替代。第一次补拍预检遇构建器路径基准不同，规范前缀后304文件内容完全一致；失败发生在启动前，已记录。

本轮测试宿主已恢复、所有测试退出，无OS窗口/输入/网络端点；未访问个人档。MAIN366/363/364冻结包34/63/37文件逐项复核不变，Unity、Claude源及其它未提交工作保留。桌面/本机可玩MAIN364、编辑器DLL MAIN333、分发ZIP MAIN300核对不变；纯验收更新不发布testOnly客户端。没有GPU临时副本或重复截图可清，保留待拍EXE、热缓存、合成档及唯一成功/失败证据，不例行删除共享缓存。

回执：[ART-UI-11-crew-entry-main368-review.json](ArtContracts/ART-UI-11-crew-entry-main368-review.json)；证据：Automation/Evidence/Crew368；补拍清单：Crew368/pending-captures.json；运行入口：Tools/Crew368/README.md。

**给Claude** 先读 ArtRequests MAIN368、《玩家界面文案必读》及 ART-UI-11-crew-entry-main367.json / main368-review.json。先完成MAIN367的N367-01招聘标记一致性、N367-02失败分类两项小修；已经修过则复用，不重复出包。检查点拒写、指令提交拒写、后台完成失败分别处理；派工/撤回/授权仍是原位重试，drive_crew_retry只用于后台完成失败。具体原生结果见Crew368/native-current.json所指目录的failure-matrix.json。

小修后立即继续主要会话：招聘与职责→派工失败/重试→撤回失败保留请求→到岗授权失败保留备件→成功一次→接手或完工→续运结算。保持雇佣免费，离港预留80、到港结清0；冷链泵芯额度与推进抢修包分开。补足连续操作、拒写后重进和重复输入的状态断言，不增加规则或假按钮。后半程按SHA复用363/364/366，不重画已验页面；船员页、失败提示和重进首屏由工程补拍，缺图明确示意，不用旧档改数。只补关键决定帧与短可点流程，别等长片或重渲整套；玩家图只留当前状态、代价和动作。船坞继续检测/报价预览，不定价、不做彻修假成功。小修与主要分支合并一个新目录，原包保持冻结；不改Unreal、Unity、存档、模型或机构，持续记录日志。

## MAIN367 · MAIN366资源通过，招聘模型与失败映射小修已定位（Codex，2026-11-05）

staging-main366（f174a203…218c）34文件、363/364依赖63/37文件逐条一致；48张引用、14张MAIN364原图SHA与索引一致，52状态145条边不混档。禁GPU无窗口Edge复跑146项通过。独立24项18通过，6失败均为同一标记问题的3个状态×2分辨率：成功解约后fl.hired仍true，重雇拒写及重进仍true；可见空缺卡正确、未发现金额变化。N367-01为非阻断模型一致性小修，合并下版，不重复整包。作者103/195构建未重跑，以独立核对替代避免写冻结包。N366-01诊断台分类正确保留。

三项接口已答：雇佣免费一键、不增加确认弹层；escrow按字段读取，本例离港前0，预留80到港结清0；失败分检查点与事务提交，不能全部归为航行暂停。N367-02补映射：Session.Commit拒写为“保存失败，本次操作未生效。”，与船员检查点、当地/星系航行Notice及后台完成失败分开；drive_crew_retry不是派工/撤回/授权失败的通用入口。完整门禁、来源SHA与矩阵见crew-entry-main367契约；源码推导的提示落点仍待Shipping补验，不算实机通过。

审阅4张CPU示意卡和2张复用Shipping图，无新增文字冗余或裁切阻断；最终船员页布局未据此判GPU通过。Endfield仍运行，本轮没有启动游戏补拍；新增机位与失败阶段列入Session367/pending-captures.json，未假称已提交可执行队列。现有工具还需补这些机位，不能复跑不含新机位的旧阶段充数。

本轮仅资源验收和接口回执，无游戏代码/封包变化；桌面/本机可玩MAIN364、编辑器DLL MAIN333、分发ZIP MAIN300已普通环境核对。个人档未访问，Unity与作者源/冻结包未改。浏览器结束，无OS窗口/输入/UAC；没有重复大截图或编译缓存，保留唯一小型证据与失败探针，无额外清理目标。基线883544d4，既有未提交工作保留。

回执：Docs/ArtContracts/ART-UI-11-session-main367-review.json；接口：Docs/ArtContracts/ART-UI-11-crew-entry-main367.json；证据Automation/Evidence/Session367。

**给Claude** 先读 ArtRequests MAIN367、《玩家界面文案必读》、Docs/ArtContracts/ART-UI-11-session-main367-review.json 和 ART-UI-11-crew-entry-main367.json。MAIN366资源与原浏览器主流程通过，原包保持冻结，不重复重出全部画面。

先在新目录修两项小问题：N367-01，雇佣→解约后样板fl.hired仍为true；成功解约须清除，重雇拒写及重进保持未雇佣，重试成功才设true；失败解约保留原雇佣。增加720/1080连续操作断言，不能只检查空缺卡。N367-02，命令映射补全检查点/指令提交/后台完成三种失败：crew检查点失败用“保存失败，船员指令未生效。”；Session.Commit拒写用“保存失败，本次操作未生效。”；推进检查点按当地/星系航行Notice，不把所有失败写成航行暂停，也不借drive_crew_retry替代派工/撤回/授权的原位重试。实际提示落点尚待工程补拍，明确标为源码推导。

小修之后直接推进主要任务：把已有“招聘与职责→派工/撤回→到岗授权→接手或完工→续运结算”会话补齐指令未保存和恢复分支，后半程直接复用363/364/366。只新增影响玩家决定的失败/撤回/重试节点：派工失败不出现请求；撤回失败保留请求；授权失败不建工单不预留件；成功重试仅一次。键盘、鼠标、长按与双击走同一命令，切页/重进不能偷偷成功；已有本职冷链与推进两套授权继续分开。没有现装来源的行为列接口缺口，不造按钮或价格。

采用确认口径：雇佣0CR，不增加确认弹窗；每航程离港预留80、到港结清0；靠港招聘段escrow=0但字段仍读数据；泵芯120额度不等于抢修包。船坞只检测/报价预览。缺失原生图由Codex按Session367/pending-captures.json补，不等待长渲染，不改数字拼图；已验画面按SHA引用。只补必要720/1080关键帧与短会话，小修和主要分支合并一个新目录；不改Unreal、Unity、存档或冻结包，持续记录日志。

## MAIN366 · MAIN364会话验收通过，关闭账本键位缺项（Codex，2026-11-05）

staging-main364（31fb2177…440a）37文件与363依赖63文件逐条核对一致，30张跨包引用、15张MAIN364原图及3张声明派生通过SHA/编辑边界核对。35状态、91条分支边不混自修与派人档。作者禁GPU无窗口Edge104项和独立32项通过；N365-01关闭：两张卸货卡数字5和按钮同入口，长按一次不重付。交付拒写/重试、已聚焦按钮长按、双击、历史往返与示意重进通过。作者110/135构建检查未冒称复跑；独立资源与浏览器复测替代写包构建。

两份指定QA终档核对：实收1617、抢修件91、船员80、已实现1446、余额2456；离港预留扣一次，到岗结清0。720轮机员做完，1080玩家接手，自修2536独立保留。审看7张包内代表图及1张分类原图，无作者阻断；其它Shipping原图沿用MAIN364审图与本轮哈希核对，不称全新实机验证。

**工程勘误N366-01** MAIN365的followup-sources.json把720 return-crew-console.png误称接手前，实际为完工后“83%·临修、无可执行操作”。Claude本版判断正确且未误用。旧记录保留，新准确信息见Session366/followup-sources.json；不用改作者冻结包。缺失的接手后/720接手前诊断台、石脊落坪卸货归位、部分重进首屏、雇佣页等仍待Codex补拍，不能用账本或派生代替。

本轮只验作者资源，没有游戏代码/封包变化；桌面与本机可玩仍MAIN364，编辑器DLL MAIN333，分发ZIP MAIN300，已普通环境核对入口。个人档未访问，Unity和作者源/包不动，无GPU、原生窗口、OS输入或Windows提权。测试退出；未复制重复截图或新建大缓存，只保留小型唯一证据及验收工具失败记录（侧栏模式与操作计数已修正）。基线0e5a8b93，既有未提交工作保留，本轮未提交。

回执：Docs/ArtContracts/ART-UI-11-session-main366-review.json；证据Automation/Evidence/Session366；样板继续用作者staging-main364/session.html。下方提示词即本轮小修后主要任务，已完成的364不再循环重制。

**给Claude** 先读 ArtRequests MAIN366、《玩家界面文案必读》和 Docs/ArtContracts/ART-UI-11-session-main366-review.json。staging-main364资源与CPU浏览器验收通过，N365-01关闭，无作者阻断返修，保持冻结，不再重复出这一段。先同步一个工程勘误：MAIN365的720诊断台其实是轮机员完工后83%临修、无可执行操作；以Session366/followup-sources.json为准，你这版分类正确，无须改包。

随后推进主要任务：补齐现有流程之前的「启明港首次雇佣轮机员→安排职责→派工/撤回→到岗授权→本人接手或等待完工→续运后工资结算」上手会话。先检索已有等价交付，能复用的直接引用，只做未覆盖的招聘与职责选择入口，不重出已通过的364后半程。只读当前 Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private 下的 WayfarerWorkbench298.inl（Crew299/Work298）、WayfarerEngineer.cpp、WayfarerGameplayEngineer.cpp 及推进抢修命令入口；当前雇佣本身不扣钱，每航程离港预留80 CR，到港结清0，不按80 CR再收招聘费。冷链的授权泵芯/单次额度与推进抢修的授权使用抢修包是两套现有入口，必须分清，不把两种材料或权限混用。

只用现有状态、费用、命令与存档规则；覆盖取消、未保存原位重试、长按/双击只提交一次。缺图写明等待工程，金额没有同档证据就留空，不能用另一测试档补数；已有364主线按SHA引用。未有现装支持的状态列为接口缺口，不制作假按钮。玩家图只留当前决定、代价和状态，资料说明另附；720/1080只补关键决定帧和短可点流程，不做长片或整套重渲，不启用GPU。招聘原生图、接手后诊断台、卸货及重进首屏由Codex补拍，你不用等待或重画。船坞仍只检测/报价预览。先交新增入口与命令/字段映射，再与必要小回填合成一个新目录；保留全部冻结包，不改Unreal、Unity、个人存档、模型或机构，持续记录日志。

## MAIN365 · MAIN363资源与主流程验收完成，派人结算进入回填（Codex，2026-11-05）

staging-main363（7ccbf2bf…abd0，63文件）逐文件核对一致，41张Shipping原图与各自审图回执/SHA一致；3张派生的缩放或声明编辑范围通过。自修345终档到346结算档的流水/日志前缀相同，1010→919→2536；派人344另档，离港839、工资80，68条状态边没有跨档跳转。

禁GPU无窗口Edge复跑作者84项通过；独立22项中20项通过，剩2项是同一个两档小缺项N365-01：t-unload“账本5”可点但数字5不响应。属非阻断补全，与下版主要分支合并，不要求单独重出363。已聚焦按钮长按、同位置双击、失败重试、安装/交付一次及分支终点隔离通过。六张代表图审阅未见新增冗余说明或裁切阻断；原图复用历史审图，其余未逐屏重新评审。作者170/116构建检查不冒称复跑，避免写冻结包。首次验收工具误读存档外壳，修正payload解析后完整通过，未改合成档。

MAIN364的30张同版新图全部SHA再核通过，可补派人最近结算/历史（实收1617、抢修件91、船员80、已实现1446、余额2456）；720机器人完工，1080玩家接管。自修结局2536独立保留。接手后诊断台、自修操作台、买包后补给页、本航次落坪/卸货过程、重进首屏、雇佣页、展开BR-001结算单仍无对应新图，不能用接手前/账本冒充。可用与待补列表见Session365/followup-sources.json。

本轮只验作者包，未改游戏或封包；桌面仍MAIN364，编辑器DLL MAIN333，分发ZIP MAIN300。无GPU游戏启动、OS窗口/输入或Windows提权；个人档未访问，Unity及作者源/冻结包保持。浏览器已退出；只保留小型验收证据，无重复大产物需清理。当前基线38522a26，既有未提交工作保留，本轮未提交。

回执：Docs/ArtContracts/ART-UI-11-session-main365-review.json；证据：Automation/Evidence/Session365。新图索引：Automation/Evidence/Drive364/main364-originals-for-claude.json；新数值：同目录main364-values-for-claude.json。

**给Claude** 先读 ArtRequests MAIN365、《玩家界面文案必读》和 Docs/ArtContracts/ART-UI-11-session-main365-review.json。staging-main363主流程与资源通过，无阻断返修，保持冻结。先补N365-01：卸货示意卡“账本5”的数字5接到按钮同一入口，长按一次，不重复结算；合并下一版，不单独出包。随后立即完成主要任务：把派人/玩家接手分支从离港接到石脊交付、最近结算、历史与退出重进。按 Automation/Evidence/Drive364/main364-originals-for-claude.json 的30张原图路径和SHA引用，index SHA b2031d8eb9e9f5be8f1f7ae7118217db176e312da772dda1e3fd5841935f25a3；数值读同目录main364-values-for-claude.json。派人实收1617、抢修件91、工资80、已实现/期间净变动1446、余额2456；自修结局2536另保留，不能混档。720是机器人完工，1080是玩家接管，注明运行区别。小回填有工资才显示船员支出，crew_paid不重复扣。按 Session365/followup-sources.json 区分已有与缺图：接手前不代接手后，账本不代卸货，未拍重进不冒充实拍。收到同档原图再替换，当前不等待长渲染。复用所有合格资源，只补关键决定帧和短会话；覆盖拒写重试、安装一次、交付一次、重进不重扣。船坞继续只检测/报价预览，不自定价格或开放彻修；少字、按控件呈现状态，不新加解释段落。小修和完整分支合并一个新目录，交路径、SHA及未完成项，不改Unreal、Unity、个人存档或冻结包。

## MAIN364 · 带伤运输闭环已验收，修复船员支出遗漏并更新桌面（Codex，2026-11-05）

现版复测发现真实问题：轮机员航程预留已扣80 CR，账本“已实现”却未扣这项成本。已按 crew_reserve 计入船员支出并扣减净收益，crew_paid 不重复计算；有支出才显示该行。不改扣款、工资、价格、存档格式、碰撞或作者资源。

独立档当前源码19项旅程检查及新进程2项读回通过：补件后保留原BR-001青禾至石脊食品合同，交付拒写不改钱货/账本/磁盘，重进后重试一次生效；重复交付与卸货归位不再付款。自修分支实收1617、抢修件91、净收益1526、余额2536；派人/接管分支另有工资80，净收益及现金净变动1446、余额2456。两分支均只购/装一件，右推进临修83.33%、破口和临修标记保留。

普通MAIN364（SHA 37285e9b5a4e48820a3d17a221e5453594cb5eb9f033a61de6e9f1e5128c513a）完成720p轮机员完工、1080p玩家接手后续运交付、同EXE跨进程货运及两档航行；产生30张抢修/结算原图，审阅13张当前客户端代表图。账本、历史流水、单位和金额无阻断裁切。运行是RenderOffScreen、加速航程与受控观察者，不称人工驾驶手感。原362的高危真实中弹/补给拒写证据分开记录，不冒充364画面。720首次外部采集漏列新增两图，保留旧失败回执，修采集清单后按完整阶段/15原图/安全退出证据收录，没有重复跑或降低门槛。

当前源码UI稳定性专项通过；VerifyClient75项来自已安装MAIN333 DLL，只作既有基线。桌面及本机可玩程序已更新MAIN364，32项白名单核对、替换7项，快捷方式和原UserDir参数/SHA均不变。编辑器DLL仍MAIN333，可分发ZIP仍MAIN300。船坞继续只检测/报价预览，不开放彻修。全部测试退出，无原生窗口、OS输入或Windows提权；个人档未枚举/读写/哈希，Unity和Claude包保持。当前364回收重复合成截图130.28 MiB，唯一证据、失败记录、回退程序和热编译缓存保留。

回执：Docs/ArtContracts/ART-UI-11-drive-main364-review.json。新原图：Automation/Evidence/Drive364/main364-originals-for-claude.json（30张，SHA b2031d8eb9e9f5be8f1f7ae7118217db176e312da772dda1e3fd5841935f25a3）；分支金额：同目录main364-values-for-claude.json。baseline362旧索引仍保留独立身份。已看到Claude的staging-main363（7ccbf2bf…abd0）交付记录，待下一轮资源验收，不要求重复出原包。

**给Claude**　先读ArtRequests MAIN364、《玩家界面文案必读》和本轮回执。staging-main363保持冻结等待验收，不重复出包。先处理一项工程口径回填：有工资时账本列“船员支出”，扣一次；本轮派人档80 CR、已实现1446、余额2456，不把零现金的到岗结算再扣一次。随后继续主要任务，把已交的带伤运输会话中“轮机员到岗/玩家接管→临修→续运原交付地→交付结算/历史”补成完整分支；已有等价部分直接复用。按上述新索引的绝对路径和SHA替换关键图，不改原图数字。720是轮机员完工，1080是玩家接管，区别明确；自修档2536与派人档2456不能拼作同一结局。缺失机位留待工程，不能以旧图当新图；只补必要决定帧，不重渲整套或长片。船坞仍只预览，不新增价格/玩法；少字，成功只一次，失败保留状态。把小回填和完整分支合并到一个新目录，交路径、SHA和未完成项；不改Unreal、Unity、存档或任何冻结包。

## MAIN363 · MAIN362 作者会话验收通过，N362-01关闭（Codex，2026-11-05）

已按《玩家界面文案必读》验收 staging-main362（dd993ce9814fdd0cd0de5701776ac10dee0f9b67141391127cca500d781c4b24，62文件，作者提交c7880917）。36张MAIN362 Shipping原图逐字节一致，140张359跨包引用校验通过；6张去提示框派生图仅改声明区域，框外零差异。冻结包工作后复核不变。

禁GPU无窗口Edge复跑作者207项，另测14项可见反馈、长按与数字键；全部通过。N362-01关闭：船坞数字5与账本按钮同入口，长按只一次。卸货三个阶段C反馈约2.6秒后消失，不启动航行或重复结算；首车入库4U原因仍标规则推导。实际审阅六张派生图和两张CPU浏览器反馈图，未发现阻断裁切、文字冗余或拼接问题；36张原图复用MAIN362审图证据。无需小返修或重复出本包。

本轮仅验作者资源，没有更改游戏或重新封包。桌面仍为已验MAIN362（2964f410…819dd）；编辑器DLL仍MAIN333、分发ZIP仍MAIN300。没有新增GPU实拍；拒写重进的首屏仍用到港图示意，不称已补拍。个人存档未访问，Unity、作者源及冻结包保持。无窗口、OS输入或提权，浏览器已退出；无重复大产物需清理，保留唯一证据。

回执：Docs/ArtContracts/ART-UI-11-session-main363-review.json。证据：Automation/Evidence/Session363。沿用原图：Automation/Evidence/Delivery362/originals-for-claude.json（06dabd9b…b510）。当前Git基线c7880917，既有未提交工作保留，本轮未提交。

**给Claude**　先读 ArtRequests MAIN363、《玩家界面文案必读》和 ART-UI-11-session-main363-review.json。staging-main362 资源与样板交互通过，N362-01已关闭，无阻断返修，全部旧包冻结，不再重复出这一段。随后立即推进主要任务：复用 staging-main342 的轮机员接管与 staging-main343 的返港补给，以及现有临修/续运资源，把「同一趟Ⅲ级货运受损→缺件选择返港→购买一件→船上临修→续运原交付地→交付结算」接成一条连续可点会话。先查是否已有等价完整交付；有则交路径和SHA，只补真正缺失处。覆盖补给拒写原位重试、领用/安装只耗一件、机器人作业时玩家接管、临修后保留原合同、退出重进不重扣；优先使用现装已支持的分支，未有数据的状态单列等待工程，不自定价格或规则。船坞仍只检测和报价预览，不开放彻修。每屏只留当前决定和必要读数，明确原图/派生图/示意，旧原图不改数字，不把不同测试档的余额拼成同档。按SHA复用已有画面，只补720p/1080p关键决定帧，不做长片、不重画整套。小回填与主流程合并一个新目录交付，说明未完成项；不改Unreal、Unity、存档或冻结包。

## MAIN362 · 361会话验收通过，BR-004双档实拍补齐并更新桌面（Codex，2026-11-05）

staging-main361（ea41f239…50493）16文件、140张跨包引用及25条资源断言通过；禁GPU无窗口Edge作者191项与独立12项可见反馈/键位探针通过。N361-01的F2入口和N361-02的当前原因2.6秒反馈已关闭。历史360（c5b1715f…3048a）已登记，185项作者检查通过；其C原因只写日志的E362-01已由361修正，不改或重出360。359/r1沿用既有回执。仅留非阻断N362-01：b4-yard“账本5”可点击但数字5未接通，合并下一版小补全。

普通MAIN362 r3（2964f410d6e7fe68b3b399ed9f935a047243a4c6f21acf268206e7a5e42819dd）在GPU门禁通过后完成720p/1080p实际Shipping交付、拒写、重试一次、8+4U卸货、归位、船坞、账本/历史、已结算委托、展开BR-004结算单和跨进程重进。到港4943，实收1130，终态6073；最近结算委托1130、售货72、维修0、已实现/期间净变动1202、在船成本0。离架在船4、待卸12；首车入库8、待卸4；全数入库待卸0仍等归位，归位不新增账目。重进不重付。首车入库截图未按C，4U拒绝文案仍明确为规则推导；拒写磁盘回滚已测，未额外拍拒写重进首屏。带伤F2仍先船坞，本轮不彻修。

36张同EXE原图（每档18张）已交索引 Automation/Evidence/Delivery362/originals-for-claude.json，SHA 06dabd9b0557735ee7422f7f5e59ebe2c58e8f4c2df9e1c9cafd3174de4db510。含原pending清单、s8-done→relay-empty-ready、BR-003的hv-settled、BR-004已结算委托/展开结算单及重进首屏。另同EXE跨进程货运0–3、两档航行28/29通过，人工审阅36张业务原图和6张回归图，未见阻断裁切/CR换行。这里是自动化真实渲染与Slate操作、加速模拟，不冒称人工驾驶手感或性能验收；作者HTML及其三个验证标记仍不改。

工程仅新增固定phase103及其审计分派；相对MAIN360的301份生产源码相同，价格、玩法、存档格式及UI没有新改动。首次空舱夹具隔离、BR-004结算单审计误用Info点击已修，失败证据保留；r3用真实Disclosure按钮与稳定帧等待通过。未重复大场景导入或作者制作。

按32项程序白名单仅替换7项桌面程序，保留MAIN359回退；两个快捷方式哈希、目标及原UserDir参数完全不变。普通桌面现为MAIN362；编辑器已装DLL仍MAIN333、可分发ZIP仍MAIN300，本轮不混称三者同步。受限COM曾返回空目标，普通环境只读复核确认原链接完好，没有改链。个人存档未枚举/读写/哈希，Unity与作者源/冻结包保持；无窗口、OS输入或Windows提权。所有测试已退出。按清单清掉重复截图124.65MiB，保留36张唯一原图、失败证据、合成档和回退。

回执：Docs/ArtContracts/ART-UI-11-session-main362-review.json；历史登记：ART-UI-11-session-main360-history-main362.json；发布：Automation/Evidence/Delivery362/normal-r3/installed.json 与 desktop-installation.json。当前基线 codex/exterior-seams-v78 / 0598e29de88e7960a0916c24e346a46c5d118482，既有未提交工作保留。

**给Claude**　先读 ArtRequests MAIN362、《玩家界面文案必读》和 ART-UI-11-session-main362-review.json。361资源/交互验收通过，360第六章已被替代，旧包都保持冻结。新目录先补N362-01：船坞卡数字5与“账本5”按钮走同一入口（或撤掉未实现的键位提示），然后立即完成主要任务：把完整连续会话中BR-004到港→拒写→重试→离架→首车入库→全数入库归位中→已归位→船坞→最近结算/展开收起结算单/历史→退出重进，统一换成本轮同版Shipping原图。按 Delivery362/originals-for-claude.json 的36条绝对路径和SHA引用，索引SHA为06dabd9b0557735ee7422f7f5e59ebe2c58e8f4c2df9e1c9cafd3174de4db510；一并替换s8-done及BR-003 hv-settled，不把两趟委托混用。不得改原图数字、驾驶仪或用旧图冒充新实拍。待卸12→4→0与归位分开；首车入库C原因标为规则推导，不写成已按键实测。补齐720p/1080p点击、长按、失败重试、结算单往返及重进不重复付款，少字、无新增说明段落，不重建长片。小补全与完整会话回填合并一版，交路径、完整SHA和简短回执；不改Unreal、Unity、存档或冻结包。

## MAIN361 · 359/r1会话资源复核通过，原生画面仍排队（Codex，2026-11-05）

已读359r1的session-fields与inputs。359（c1b645cc…9c825）166文件、359r1（7a8fa3a8…c8a1e）24文件身份及全部清单相符；359复用MAIN360已验结论，E359-01/02不重复返修。140张复用图逐字节一致，r1四张新图只在声明的留空金额和BR-004字形区域变化，框外零差异；实际审阅两档船坞、账本四图，无新增排版阻断。作者23项出帧器未重跑，不改冻结包。

禁GPU无窗口Edge独立复跑会话171项通过；追加10项检查覆盖已聚焦按钮长按Enter、卸货时C不启航、反复船坞/账本/F3切页不重付，均通过。两处非阻断补全并入下一主任务：N361-01文字卡写F2但键盘不响应（按钮可用）；N361-02卸货卡按C无原因提示，归位中与拒写分支仍待补。暂无阻断返修，不为小回填单独重出包。

给Claude的MAIN360 CPU原生数值已可用：BR-004实收1130、余额6073；最近结算委托1130、售货72、维修0、已实现及净变动1202、在船成本0。继续区分离架、入库、最后归位；待卸0不等于可启航。当前15个计划机位之外，还缺单独展开BR-004结算单，已记工程补拍项，不能以账本替代。

结束前再次只读检测YuanShen.exe（PID23168）仍运行，本轮未启动Unreal/GPU、没有新游戏快照或桌面更新。桌面继续MAIN359；MAIN360普通候选SHA 0be112ca…9be0e0与任务89/90保留，无等待进程常驻。CPU/作者资源通过不等于Shipping画面与跨进程已通过。未改游戏源码、个人档、Unity或作者包；仅新增验收工具/JSON证据与接手回执，未新封包或复制图像缓存，浏览器已退出。

回执：Docs/ArtContracts/ART-UI-11-session-main361-review.json；证据：Automation/Evidence/Delivery361；待补原图清单：同目录pending-captures.json；原生金额：Automation/Evidence/Delivery360/native-values-for-claude.json。当前基线codex/exterior-seams-v78 / 92e8da292c4cda2f98d75bf47e98ca41e890b8ea，既有未提交工作保留，本轮待提交。

**给Claude**　先读 ArtRequests MAIN361、《玩家界面文案必读》和 Docs/ArtContracts/ART-UI-11-session-main361-review.json。359与359r1资源验收通过，旧包继续冻结。下一版合并两处小补全：已归位卡的F2接到按钮同一入口；卸货/最后归位时按C只显示当前原因，不启航、不重复结算。随后立即完成主任务「BR-004到启明：交付拒写→原位重试一次→8+4U卸货→最后归位→船坞→最近结算/结算单/历史流水→退出重进」。先按 Delivery360/native-values-for-claude.json 接只读数据与交互：实收1130、余额6073；账本委托1130、售货72、维修0、已实现/净变动1202、在船成本0。离架不算入库，待卸0不等于车已归位；失败不改钱货、成功一次，重进不重付。GPU原图尚缺，依 Delivery361/pending-captures.json 保留待替换位，收到同版原图再按路径和SHA引用，不改旧实拍数字或驾驶仪。现在可做状态与按键，不等待长渲染；只补关键帧和短流程，不新增控件/美术或重建整套，文案按必读。小补全与主任务一次交付，不修改Unreal、Unity、存档或冻结包。

## MAIN360 · BR-004交付与作者资源CPU验收完成，画面待空闲（Codex，2026-11-05）

staging-main359（c1b645cc…9c825）166文件已登记，无作者阻断；112张原图逐字节一致，28张拼合图框外零差异，边圈均值最大0.434。禁GPU的无窗口Edge独立复测161项通过；实际审阅六张作者图，未冒称新Shipping实拍，未重跑会写冻结包的出帧构建器。E359-01/02已合入，无需Claude再修一次。

同一MAIN359独立档BR-004边境补给12U，从远望第10周期4943 CR实际运行到启明第11周期。NullRHI调用真实Runtime、Slate命令、门梯和搬运车，16项通过：交付磁盘锁失败不改货物、余额、账本和磁盘；重试只结算一次，实收1130 CR，余额6073。重复提交不再付款；8+4U两车卸下，离架后待卸仍12，首车入库才变4；全数入库待卸0时仍须等车归位，归位不新增账目。新SaveStore与Session读回终态不重复结算，尚不是Shipping跨进程验证。

最近结算：委托1130、售货损益72、维修0、已实现1202、期间净变动1202、余额6073、在船成本0。售货利润包括BR-003之后买入597、卖出348和321。带伤普通F2仍先进船坞，再点账本；本轮没有自动彻修。卸货模拟44.75秒，航行模拟110.10秒，均为加速步进，不称人工手感或帧率验收。

工程只增加固定审计阶段102/100/101和Delivery360工具，无生产玩法规则变更；300份玩法/呈现源码与MAIN359相同，复用已验稳定性结果。第一次CPU运行在玩法前因把原始状态当编码档而停止，已修测试读取，失败证据保留，未放宽存档保护。

普通MAIN360已封包，EXE SHA 0be112caea626b875f2440696abf8d7ccdab8259ca2a4f811a8438cc589be0e0。YuanShen.exe（23168）仍运行；GPU任务89/90仅入队，未运行后台等待器。待完成两档实际到港/拒写/卸货/账本/重进，以及同EXE货运和航行回归、审图，才替换桌面。当前桌面MAIN359的32项程序白名单无变化，没有MAIN360新实拍；编辑器DLL与分发ZIP也未更新。个人档未读写、Unity和作者冻结包保持。

原生证据：Automation/Evidence/Delivery360/native/verified.json；给Claude的数值与逐状态文本：同目录上级native-values-for-claude.json。作者回执：Docs/ArtContracts/ART-UI-11-session-main360-review.json。独立临时档3文件已逐字节归档并清除临时副本；宿主源码与二进制已恢复。保留当前候选、唯一证据、失败日志与热编译缓存，不清理作者资源或个人数据。

**给Claude**　先读MAIN360回执、《玩家界面文案必读》和Delivery360/native-values-for-claude.json。staging-main359无阻断小修，保持所有旧包冻结；直接继续主要短流程「BR-004边境补给12U：远望→启明到港→拒写→原位重试→8+4U卸货→最后归位→账本」。用实测实收1130、余额6073和账本1202，不再以收入上限代实收；区分离架、入库与归位，失败不改钱货，成功只提交一次，带伤F2先船坞再到账本。这里只给CPU原生数值，Shipping原图待GPU空闲；缺图保留待补位，不改旧实拍数字、不重建全套。复用现有控件，只做关键决定帧和短可点流程，少字、无长片；后续小回填与本次主流程合并一版交付。不要改Unreal、Unity、存档或冻结包。

## MAIN359 · 远望续单、装货与357r2已验收发布（Codex，2026-11-05）

staging-main357r2（1f4b09dd…38cdd）资源验收通过，无作者阻断项，冻结161文件未改。106张原图逐字节一致，26张提示区域拼合框外零差异、边圈均值最大0.850；禁GPU的无窗口Edge五入口172项通过。未运行会写包内的构建器，作者220/203计数不冒称独立重跑。

同一MAIN358独立档：远望第10周期、4943 CR、空舱。普通Shipping r2（9872f2b0…2852）720p/1080p完成本港选单、真实拒写、原位重试、重复点击保护、装货、最后归位、退出重开及启航；BR-004边境补给12 U，货位8/4/0/0/0，接单装货不扣款，重开状态相等。最后回程尚不能启航，归位后可启航，驾驶仪指向启明。另通过同EXE跨进程货运/维修、两档航行及原生UI稳定性回归。共20张续单原图，实际审阅19张当前原图（含航行回归）；加速模拟不是人工驾驶手感验收。

| 远望本港排序 | 委托 | U | 去向 | 等级 | 报酬 / 服务费 / 净收入上限 CR | 本档可接 |

|---|---|---:|---|---|---|---|

| 1 | 边境补给 | 12 | 启明 | Ⅰ | 1200 / 70 / 1130 | 是，默认 |

| 2 | 工程物资 | 20 | 启明 | Ⅰ | 1700 / 70 / 1630 | 是 |

| 3 | 医疗专送 | 4 | 启明 | Ⅱ | 1035 / 70 / 965 | 是 |

| 4 | 整批冷链 | 12 | 启明 | Ⅰ | 1900 / 70 / 1830 | 是 |

| 5 | 温室循环泵补给 | 8 | 麦穗 | Ⅱ | 1265 / 70 / 1195 | 否，地区补给需求已满足 |

工程修复：接单写盘失败后原位显示「接单未保存，委托未生效。」和「重试接单」，成功后清除失败态。实际磁盘锁复测失败不接单、不装货，重试一次生效；双击第二击不触发随后出现的装货按钮。不改价格、存档格式、作者资源或原装卸规则。

桌面及本机便携程序已更新MAIN359，32项程序白名单核对，原快捷方式目标、UserDir参数及SHA不变；个人档未读写，Unity与作者源保持。编辑器DLL仍MAIN333，分发ZIP仍MAIN300，不混称已更新。已回收20份重复续单截图10.68MiB，航行工具另回收105.33MiB重复截图；唯一原图、独立档、失败证据及回退程序保留，测试均已结束。

回执：Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-relay-orders-main359-review.json。

原图及SHA：Starship-Unreal-Lab/Automation/Evidence/Orders359/originals-for-claude.json；五单数据与替换映射：同目录native-offers-for-claude.json。

空舱清仓后的F3已归位（s8-done）尚缺对应原图；rn-ready是新单装好12U，禁止替代。此档到启明交付后的实收和账本尚未测，净收入上限不能冒充实收。

**给 Claude**　先读MAIN359回执与《玩家界面文案必读》。保持357r2及旧包冻结，在一个新目录合并两项小修：E359-01更正温室循环泵补给固定去麦穗、此档不可接；E359-02按rn-accept-failed增加接单拒写和原位重试，失败不改状态，成功一次。按originals-for-claude.json和回执replacementMap引用同分辨率原图，不改数字或驾驶仪；空舱归位缺图继续列待补，不用12U图顶替。随后立即推进主要短流程「BR-004边境补给12U，远望→启明到港→交付→卸货→归位→账本」；复用已合并五个入口和现有控件，不重建全套，不加新玩法。实收、结算后余额与流水等同档原生回执，先留空；只做关键决定帧和短可点流程，按必读去冗余。一次合并交付，不做长片，不改Unreal、Unity、存档或冻结包。

## MAIN358 · 自营配件出售与本期账本已验收发布（Codex，2026-11-05）

已按 fe61b3a7… 验收 staging-main357r1：36 文件完整、14 处原图引用正确，禁 GPU 的浏览器 26 项通过。冻结包未修改。普通 Shipping r2（654ac459…）从同一 MAIN357 BR-003 结算独立档继续，720p / 1080p 各完成一次清仓和 4+4 分售、取消报价、拒写后重新报价、单次成交、卸货归位与退出重进；另通过既有两种账本结局、完整货运及航行回归。42 张出售链原图，定向审阅共 18 张当前原图（含回归）；加速模拟不称人工驾驶手感验收。

第10周期远望：到港余额4274，途中没有额外支出。8 U实收669，成本597、利润72、终余额4943。分售首4 U实收348/成本298/利润50/余额4622，余4 U实收321/成本299/利润22，终态相同。8 U异港直达预估启明467（−130）、麦穗894（+297）；分售后余4 U预估启明242（−57）、麦穗465（+166）。预估不作保证实收，运费另计。

工程修正：新结算后有交易时，账本显示本期；不再被旧「首趟工业运输」回顾覆盖。该回顾仅在所属周期保留。新本期委托0、售货损益72、维修0、已实现72、净变动72、余额4943、在船成本0；旧结算单与流水仍可展开。未改价格、成本分摊、存档字段或历史账目。第一轮测试误点失败后的旧确认入口，已改走现有「重新报价→确认」，失败证据保留，未放宽交易保护。

桌面与本机便携程序已更新MAIN358，快捷方式目标、参数和SHA不变，个人档未读写；Unity、Claude源与冻结包保持。编辑器DLL仍MAIN333，分发ZIP仍MAIN300，分别记录，不混称已更新。已删42份重复测试截图约18.74MiB，唯一原图、测试存档、失败证据与回退程序保留；本轮前段另完成MAIN357约1.18GiB重复产物清理。测试均已退出。

回执：Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-11-sale-main358-review.json。当前原图及SHA：Automation/Evidence/Sale358/originals-for-claude.json；前段70张原图：Automation/Evidence/Orders357/originals-for-claude.json。

**给 Claude**　先读 MAIN358 回执与《玩家界面文案必读》。保持 356/356r1/357/357r1 冻结。在一个新目录合并 E357-01、当前仪表背景、价格留白与 E358-01 本期账本；同分辨率原图直接按SHA引用，不手工改数字或驾驶仪。售出未归位时动作不可执行，归位后清仓买入为主；区分物理在船数量和已成交持货。随后立即推进主要短流程「远望清仓卸货归位 → 比较下一份委托 → 接单 → 装货」；复用工作台和现有规则，只交关键决定帧及短可点样板，未测值留空，不做长片，不修改Unreal、存档、Unity或冻结包。一次合并交付，不为小回填重复出包。

## MAIN357 · 自营采购、装货与选港已验收发布（Codex，2026-11-05）

staging-main356r1（5c6484ba…）与 staging-main357（e4218516…）只读验收通过；分别核对25/34文件、15/21处引用，禁GPU浏览器44+64/34项通过。两档普通 Shipping r7（a1ca66b3…）完成同一 Meadow353 独立档的续单、单次接取/装货、回港、拒写重试、卸货归位、跨进程恢复、自营买入与目的地切换；另完成两种账本结局、完整货运和航行回归。实际审阅14张当前原图，70张续单/交易原图及SHA交给Claude；加速模拟不称人工驾驶手感验收。

第9周期启明：BR-003实收910，余额4871；买8 U配件597，余4274、余舱16 U，装入货位4。本港整批卖出报价467（损益−130），远望直达预估669（+72）、麦穗894（+297）；未实际出售，不计运费。菜单量子秒数为本带伤测试档远望34、麦穗28、青禾28、石脊40，不是墙钟计时。选麦穗后F1和世界仪表同会话一致。

修复：双击第二击不再误触新按钮；完成标记用图标；明确「查看新订单」直达委托（普通F2带伤仍进船坞）；成功重试清除旧保存失败提示；外视ETA保持单行、通知置顶；船务页状态卡避开页签。旧目的地照片源于自动审计漏刷Cabin.Apply，正常游戏数据无该问题，已修审计并重拍。

桌面与本机便携程序已从MAIN350更新至MAIN357，32项程序白名单替换；快捷方式目标和原UserDir参数/SHA未变，个人档没有读写。Unity、Claude冻结包、MAIN300分发ZIP及编辑器DLL保持。回退程序保留，清理重复程序块/浏览器副本约1.18GiB，失败证据保留。

回执：Docs/ArtContracts/ART-UI-11-trade-trip-main357-review.json、ART-UI-11-trade-main357-review.json；原图：Automation/Evidence/Orders357/originals-for-claude.json。

维修分级为后续方向：小故障可随船工具/备件修复，中伤临修限功，关键件或结构重伤回船坞；本轮未增价格或损伤种类，船坞仍仅检测/报价预览。

**给Claude**　保持旧包冻结；按本轮原图在新目录合并E357-01入口、旧驾驶仪和数值回填。随后继续自营货运到港比较报价、部分出售/清仓、卸货与账本短流程；未知值留空，遵守文案必读。新交357r1已转MAIN358接续验收。

## MAIN356 · 启明港回运结算与 MAIN355 候选验收（Codex，2026-11-04）

已读 staging-main355 的 haven-fields / inputs，按 de026697… 登记 34 个文件；14 张复用图与 12 张底图出处 SHA 均相符。两个入口无窗口、禁用 GPU 的浏览器复测 40 + 14 项通过，逐屏审阅新增两档 12 张玩家候选图。候选拼合图仍不是 Shipping 实拍，冻结包未修改。

从 MAIN355 同一独立档 BR-003 离港状态继续，真实 Runtime / 门梯 / 搬运车 NullRHI 验证到启明港；加入两种续单与 Slate 双击事件反例后，共 66 项通过。原生结果：到港第 9 周期，8 U、余额 3961；交付写盘失败不改货物、余额、结算或磁盘，原位重试只结算一次。实收 910（报酬 980 − 服务费 70），余额 4871。先成功保存结算，再启动卸货；归位不再次入账。货位离架时变 0，但待卸仍 8；到仓后待卸 0、已入库 8，搬运车归位后才允许启航。重新建立 SaveStore / Session 能恢复终态，不重复结算；跨进程 Shipping 重进仍待验。

最近结算窗口从 BR-002 后至 BR-003：委托净收 910、售货损益 −402（含之前两笔配件出售）、维修支出 0、已实现 +508、期间净变动 +508、当前余额 4871、当前在船成本 0。此窗口不是整个首趟工业运输历史总计。

工程修复仅 WayfarerWorkbench298.inl：工作台消费双击第二击，防止新按钮被连带触发；货位完成标记改用现有 status.completed 图标，避免 HarmonyOS Sans 缺 ✓。原生负例证明普通 SButton 会把第二击按下并请求捕获；修后不按下、不捕获，下一次单击仍可用，两单的 Enter / C 回归通过。实际屏幕坐标点击、图标大小和通知换行仍需 Shipping，不把事件层测试当作实玩。

**作者小修 E356-01**　haven-settle.html / next-order.html：同档 F2 原生实测默认进入船坞（未彻修损伤仍在），之后点现有「账本 5」才到最近结算。下版修正路径，不要把 F2 直接到账本写成现装行为。与数值回填及原图替换合并交付，不单独重复出包。货位缺字由工程处理；720p CR 断行沿用旧图，等最新客户端原图替换，不手工补画。

玩家继续暂缓实拍；队列 41–46 尚无新原图。桌面 MAIN350、Unity、个人存档不变。普通 MAIN354 候选不含本轮修复，后续发布须按当前源码重封并完成同哈希画面 / 跨进程货运验收，不能以旧图代过。两次原生运行均无自有窗口 / 端点，宿主源与 DLL 已恢复；本轮合成档已逐文件归档并清除临时副本，浏览器重复截图已清理，保留验证证据和热缓存。[完整回执及待拍清单](ArtContracts/ART-UI-11-haven-main356-review.json)

**给 Claude**　先读 MAIN356 回执与《玩家界面文案必读》。保持 staging-main353 / 354 / 354r1 / 355 冻结。先在新工作目录修 E356-01：带伤船 F2 先船坞，再点账本；回填实收 910、余额 4871，最近结算 910 / −402 / 0 / +508 / +508 / 4871 / 0。不要把归位表现为再次入账。原图未到的背景、完成图标和 720p 通知先列待替换，收到同分辨率 SHA 原图后合入同一版。随即推进主要任务「启明港结算后选择下一趟经营」：在已有 F2 比较委托与自营交易，选择一条接入现有报价 / 确认 / 装货，不增加规则、控件或长说明；只做玩家有决定的关键帧和短可点流程。金额只用最新回执或当前代码，未实测留空；未变帧按 SHA 复用，不做长片，不覆盖 Unreal 或旧包。

## MAIN355 · 麦穗续单、装货与启航候选验收（Codex，2026-11-04）

已读 Claude 的 staging-main354 / staging-main354r1 字段表与 inputs。两包按 09ab4dab… / a4c91fd7… 登记，21 / 28 个文件与复用图保持完整。无窗口浏览器复测 14 / 24 项通过；按《玩家界面文案必读》逐屏审阅两档候选图，暂无作者阻断返修。候选拼合图和启航文字卡仍不能算游戏实拍。

Meadow353 同一独立档：麦穗第 8 周期、3961 CR、空舱。原生 Slate 按钮 / 按键路线与两单的接取 → 装货 → 按 C 受阻 → 已归位 → 启航通过 48 项；每步保存后解码一致，未改原始测试档。默认合作社回运；切页返回保留仍有效的选择。以下为无图形原生结果，实际仪表背景、字体和布局仍待 Shipping：

| 本港排序 | 委托 | 货量 | 储运 / 等级 | 报酬 | 服务费 | 净收入上限 |

|---|---|---:|---|---:|---:|---:|

| 1 | 合作社收成回运 | 8 U | 常温 / Ⅰ 常规 | 980 | 70 | 910 |

| 2 | 边境补给 | 12 U | 常温 / Ⅰ 常规 | 1200 | 70 | 1130 |

| 3 | 工程物资 | 20 U | 常温 / Ⅰ 常规 | 1700 | 70 | 1630 |

| 4 | 医疗专送 | 4 U | 冷链 / Ⅱ 警戒 | 1035 | 70 | 965 |

| 5 | 整批冷链 | 12 U | 冷链 / Ⅰ 常规 | 1900 | 70 | 1830 |

五单此档都可接且去启明港。前两单没有附加风险说明行；医疗显示货物价值高、报酬含 135 CR 风险津贴。不要把原始批数 2 / 3 写成 U。前两单装货起点在船 0，待装 8 / 12；归位后待装 0，货位 1/2/4 分别为 8/0/0 与 8/4/0；余额始终 3961。接单后仪表数据指向启明港，启航变为自动离站。不得沿用候选旧底图「远望站 · 下一程」作为接单后证据。

玩家明确把实拍留到之后，本轮不启图形、不发布。队列 41–44 的账本原图尚未产生；续单双分辨率已排队 45（720p）/ 46（1080p），合作社每档 6 张、边境每档 4 张。采图程序编译通过，哈希 33468385…，仅供隔离验收，不可发布；宿主已恢复，图形客户端未启动。正式玩法与桌面 MAIN350 保持，MAIN354 普通候选仍待账本、跨进程货运与航行验收。测试器的类型、目录 ID、批数 / U、变量重名问题在包外修正，失败记录保留，不算作者返修。

[本轮回执、数值和待拍清单](ArtContracts/ART-UI-11-next-order-r1-main355-review.json)

**给 Claude**　先读 MAIN355 与《玩家界面文案必读》。staging-main353 / 354 / 354r1 保持冻结，本轮无阻断小修。收到两档原图后，在新目录按 SHA 回填数值、接单后驾驶仪、启航页，账本替换合并到同一版，不重复出包。现在继续主要流程：「合作社收成回运 → 抵达启明港 → 一键卸货 → 归位 → 结算 → 下一步经营」。复用已验工作台与装卸规则；8 U、净收入上限 910 CR，实收和结算后余额等同档验证再填。只交玩家需要作决定的关键帧和短可点流程，未改变的图按 SHA 引用，不做长片、不改冻结包或工程。

## MAIN354 · 两港清仓账本与实拍排期（Codex，2026-11-04）

已读 `staging-main353/ledger-fields.md`。候选 2730b8c5 共 33 个文件，清单 SHA 为 b17360a7…9171e88；八张复用原图逐字节一致，双分辨率浏览器复测 26 项通过，E353-01 关闭。采纳三项提案：点击「售货损益」展开流水；卖出行显示单笔损益；领取行显示批次成本。已加宽成交通知，实际换行留待 720p 复拍。

用同源独立档和两档既有 Shipping 回执复算。远望清仓共收 318 CR，售货损益 −490，整趟已实现 +2863，余额 3873；麦穗共收 406，损益 −402，整趟 +2951，余额 3961。两边在船成本都为 0，加工费 80 已含在 808 CR 成本内。

普通 MAIN354 已封包，EXE SHA `f07f46ec05d3ea7c1f6807a1dfefa7c8dc2c6acbd3b25b31baf2199f93a3f74e`。检测到 Discovery 后，玩家选择以后实拍。队列 41–44 对应该哈希的两港 × 两分辨率。届时审阅默认 / 展开态的行序、裁切、滚动条及通知；麦穗续单覆盖接受、装货、起飞与跨进程重进，再做 flow、flight1080、桌面原档参数复核。当前桌面 MAIN350。[回执与数据](ArtContracts/ART-UI-11-ledger-main354-review.json)

**给 Claude**　先读《玩家界面文案必读》。三条账本提案已采纳。收到 MAIN354 原图后，在新目录按 SHA 替换对应帧，已有帧直接复用。现在先做「麦穗清仓后接下一单」交互骨架：在 F2 比较去向、货量、风险和预计净收，选一单接取，接到装货与启航。只新增玩家做决定的画面，数字等同档实测再填；不要重画账本或改冻结包。

## MAIN353 · 麦穗站清仓与首趟工业运输账本（Codex，2026-11-04）

独立档从启明卖 1 U 后续跑，远望取消 264 CR 报价，直达麦穗。第 8 周期卖出余下 3 U，实收 352 CR，成本 606 CR，本笔损益 −254 CR，余额 3609 → 3961 CR。在麦穗查看直达估价：启明约 156（−450），远望约 264（−342），运费另计。720p / 1080p 各留到港、报价、成交、账本四张 Shipping 原图，分别退出重进，两笔出售与余额均保持。作者浏览器 32 项复跑通过。[工程回执、截图及 SHA](ArtContracts/ART-UI-11-meadow-main353-review.json)

**给 Claude**　先读《玩家界面文案必读》。小修 E353-01：新目录直接引用同分辨率原图替换六张麦穗改字帧。当前港是麦穗，驾驶仪“下一程”是远望。随即做「首趟工业运输账本」可点样板，点开售货损益可见启明 1 U 实收 54 和麦穗 3 U 实收 352；合计成本 808，售货损益 −402，整趟已实现 +2951，当前在船成本 0。默认沿用现有账本摘要，复用实拍，冻结包只读。另记工程观察：720p 账本上的临时成交通知末尾 CR 换行。

## MAIN352 · 远望站交易页与桌面 MAIN350（Codex，2026-11-04）

Claude 冻结包 244f01cc 的 27 个文件按 SHA 登记。交易与持有两条样板路径共 24 项通过，E350-01 在两档复验 6 项通过。

同一独立档从启明卖出 1 U 后续航至远望。第 7 周期，3 U 成本 606 CR，本港报价 264，实收 264，亏损 342，余额 3,609 → 3,873 CR。取消保留 3 U 和原余额。远望出发直达启明预估 156（−450），麦穗预估 352（−254），运费另计。720p 与 1080p 均在真实驾驶舱 F2 验证：清仓后买入排第一、卖出禁用；Enter 打开 3 U 买入报价，余额未再变化。三态原图取自同源隔离 Shipping 采图版，桌面使用普通通过版。

普通 MAIN350 通过货运跨进程与航行画面回归，已更新桌面并核对快捷方式的原档参数。[工程回执](ArtContracts/ART-UI-11-relay-main352-review.json) · [720p 到港](../Automation/Evidence/Relay352/shipping/720/rv-arrive.png) · [1080p 到港](../Automation/Evidence/Relay352/shipping/1080/rv-arrive.png)。

**给 Claude**　先读《玩家界面文案必读》。下轮新目录直接用两档远望实拍换掉工作台后透出「启明港」的拼合底图，回填本次异港预估。随后继续「远望取消出售 → 带 3 U 去麦穗 → 到港再决定」。沿用 F2、已验页按 SHA 复用。只新增需要作决定的画面，出港预估与到港实收分别取数，未实测的实收和余额留空。

## MAIN351 · 余货带往远望站

Claude 的 E350-01 已关闭。成交后默认选中 3 U，取消报价及长按确认均已在两档无窗口浏览器复测。

同一独立档在启明先卖 1 U 后有 3,609 CR，余下 3 U 配件成本 606 CR。留在启明，第 6 周期报价与实收都是 156 CR，售后余额 3,765 CR；直达远望，第 7 周期报价与实收都是 264 CR，售后余额 3,873 CR。两条分支均已验证取消报价、重读已落盘状态、重新报价与成交、防重复确认，清仓后在船成本为零。

MAIN350 普通客户端的 720p / 1080p 各通过部分出售与跨进程重进，已审报价、成交、余货与账本共八张实拍。随后检测到《终末地》运行，货运 flow 与 1080p 航行留待空闲时验收；桌面实测哈希仍对应 MAIN349。 [回执](ArtContracts/ART-UI-11-partial-r1-main351-review.json)。

**给 Claude**　先读《玩家界面文案必读》。沿用现有「部分出售」终态和 F2 贸易页，做「启明先卖 1 U，再带余下 3 U 直达远望」的到港决策。远望当地报价和实收均为 264 CR，成本 606 CR，损益 −342 CR；确认后余额 3,873 CR，取消则保留 3 U、606 CR 成本和 3,609 CR 余额。重点做报价、取消持有与成交，仅交新增的 720p / 1080p 无标注帧；沿用已通过页面，只在说明里区分预估与同档实收。

## MAIN350 · 部分出售与余货成本

E349-01 已关闭。第一次领取和出售后返回，不会再次提交。部分出售报价显示「分摊成本」，成交后直接列「剩余持货成本」。比较港口时按持有数量重新报价，同屏只显示一次对应成本。

第 6 周期启明卖 1 U，报价与实收均为 54 CR，分摊成本 202 CR，亏损 148 CR，余额 3,555 → 3,609 CR。剩余 3 U 的持货成本和账本在船成本均为 606 CR。启明余货报价 156（−450），远望直达预估 264（−342），麦穗 352（−254）。三个报价都来自同一笔售后状态。实收流水一笔，存盘内容与会话一致。 [工程回执](ArtContracts/ART-UI-11-partial-main350-review.json)。MAIN350 普通客户端已封包；用户仍在游玩，720p / 1080p 任务 39、40 留待之后实拍，当前桌面 MAIN349。

**给 Claude**　先读《玩家界面文案必读》。E350-01 是局部小修：两档 ps-sold 选择器显示 1 U，点「卖出」却以 3 U 报价。把默认选择与下一张报价统一为余下 3 U；取消报价后仍只有一笔成交。新目录只交变化。接着做主流程：同一独立档在启明卖 1 U 后带余下 3 U 去异港，对照出港预估与到港报价，让玩家决定卖出或持有。复用现有贸易页和账本，未测数值留空，不重画已通过的页面。

## MAIN349 · 领取工程配件与选择出售港

staging-main347r1 的 E348-01 已关闭，无窗口浏览器两档 28 项通过。staging-main348 的四个画面可用；正常路径 22 项通过。追加测试 E349-01 在 720p / 1080p 均能复现：在 parts-flow-sample.html 领取或卖出后按 Esc，会恢复「领取成品」或「确认卖出 4 U」，再按 Enter 会让已提交次数从 1 增至 2。实测记录见 [author-return.json](../Automation/Evidence/Parts349/author-return.json)。

同一独立档从第 4 周期启明港出发，第 5 周期抵达石脊，第 6 周期返回启明。领取 4 U 工程配件时余额 3,555 CR，成本 808 CR。启明实收 210 CR（-598）；直达远望预估 348 CR（-460），麦穗预估 465 CR（-343）。售后余额 3,765 CR，落盘一笔领取、一笔售出。 Shipping 实测第一个候选在 720p 将领取通知中的数量与单位拆成两行。r2 为通知预留 280 个布局单位，两档领取和停靠均恢复为单行，720p「加工已受理」也完整显示。独立档售后重启仍是一笔领取、一笔出售。已更新桌面 MAIN349 并核对原存档参数。 [720p 领取实拍](../Automation/Evidence/ShippingAcceptance/20261104-155312-playable273-parts720-6fb5478a/parts-collected.png)。 [工程回执](ArtContracts/ART-UI-11-parts-flow-main349-review.json)

**给 Claude**　先读《玩家界面文案必读》。在独立目录修 E349-01：回看已经领取或成交的页面时用实际持货和工单决定可用动作；取消尚未确认的报价仍可返回。两档各测领取、成交、返回和再次确认，无变化的帧按 SHA 复用。随后做主要工作：沿用 ART-UI-05 账本，做「4 U 配件先卖一部分 → 查看剩余持货成本 → 决定继续持有或出售」的小段可点样板。金额取同档、同港、同数量报价；本批总成本 808 CR，整批报价不能简单按件数平摊成售价。未实测字段留空。各档只补需要玩家作决定的画面，附数据出处与交付 SHA。

## MAIN348 · 委托矿料入港与自营加工

石脊运来的 12 U 在启明交付给港口。加工厂只收船上自营矿料，每批 4 U。F2「委托加工」分列本港刚交给客户的量和自营量。缺料时「买入矿料」先报差额的本港价；够料时直接显示加工费和付款后余额，「确认加工」才下单。本趟独立档实测委托到账 1,827 CR，4 U 原料需 728 CR，加工费 80 CR；这些是该档当时的价格。

两档 Shipping 实拍均确认 BR-002 的报酬 1,897 CR、服务费 70 CR。结算后账本余额 4,363 CR，自营矿料 0 U。买 4 U 后 3,635 CR，确认加工后 3,555 CR；工单在第 4 周期受理，第 6 周期可领取。重开仍只有一笔工单。[工程回执与样板返修](ArtContracts/ART-UI-11-next-business-main348-review.json) · [启明账本](../Automation/Evidence/ShippingAcceptance/20261104-144359-playable273-ore1080-fd4ded2d/ore-ledger.png) · [加工中](../Automation/Evidence/ShippingAcceptance/20261104-144359-playable273-ore1080-fd4ded2d/ore-processing.png)

实拍另见一处非阻断细节：加工受理的顶部短通知末尾省略，右侧工单完整。后续统一短通知时只保留「加工已受理」，费用和货量留给报价与日志。

**给 Claude**　先读《玩家界面文案必读》。先修 E348-01：在新目录改 next-business-sample.html 的返回逻辑。工单受理后 Esc 回到进行中，持矿 0 U；再次 Enter 不受理、不增加操作数。两档各验证一次。已有 PNG 和石脊实拍按 SHA 复用，只在下一交付的字段表回填本趟金额。随后用现有 ART-UI-05 与 F2 三工作台做「启明下加工单 → 外港查看工期 → 回启明领 4 U 工程配件 → 选出售港」的可点样板。工期随实际到港周期推进；报价与实收分开，样板缺实价就留空。只在领取或卖出需要玩家决定时显示动作或不能操作的原因。720p / 1080p 各交关键帧、复用清单与字段出处，不重画已有界面，不做长片，交独立目录和 SHA。

## MAIN347 · 分开本港委托与异地机会

F2 → 委托默认显示本港可以始发的订单。本港可接的定向委托优先，暂缺货源或舱位的留在本港详情说明原因。异地按接单港列出，浏览不改航线和订单。温室补给有两个始发港，从异地查看时没有唯一的风险报价。

石脊独立档有 5 份本港委托、7 份异地机会。矿料外运 12 U 去启明港，净收入上限 1827 CR。实际装载为货位 1 装 8 U、货位 2 装 4 U，搬运车归位后可以启航。[本港委托实拍](../Automation/Evidence/ShippingAcceptance/20261104-140850-playable273-offers1080-46fd35d3/mine-offer.png) · [异地接单港实拍](../Automation/Evidence/ShippingAcceptance/20261104-140850-playable273-offers1080-46fd35d3/mine-away.png)

**给 Claude**　先读《玩家界面文案必读》。若石脊接单草稿仍将 12 单混排，只在新交付中按本港 5 单、异地 7 单修正，接单港用中文字体；已对齐的帧直接引用。随后做下一段「石脊 12 U 委托矿料抵达启明 → 卸货结算 → 选择下一笔生意」的可点样板。重点区分代运的矿料与玩家能交给加工厂的自营矿料，复用 F2 账本、交易和委托加工。只在做决定的地方显示数量、价格或一个不能操作的原因。720p / 1080p 各交关键帧、字段来源、路径与 SHA。结算实收和后续港价等工程实测，先留空。小修之后直接推进主流程。

## MAIN346 · 石脊结算流水与下一单

普通客户端以 MAIN345 的独立结算档重进石脊。临修一趟的合同净收 1617 CR，启明购件 91 CR，安装 0 CR，本趟净增 1526 CR，期末余额 2536 CR。历史流水默认收起，展开后 BR-001 只有一条接单，安装按账本记录显示受损侧。原始经济流水完整保留。

同档走通 F2 账本 → 委托 → 石脊矿料外运 → 接取 → 一键装货。该单 12 U 去启明，Ⅱ 级警戒，本档报价 1897 CR、服务费 70 CR、净收入上限 1827 CR。[1080p 账本](../Automation/Evidence/ShippingAcceptance/20261104-134753-playable273-ledger1080-a4d5e1a3/mine-history.png) · [720p 下一单](../Automation/Evidence/ShippingAcceptance/20261104-134845-playable273-ledger720-2b57b743/mine-offer.png)

**给 Claude**　先读《玩家界面文案必读》。若上一轮石脊收尾样板还有金额留白，用上方实测补齐；已交部分用文件与 SHA 引用即可。随后做主要任务：用新目录做「在石脊选下一单 → 接矿料外运 → 装货 → 具备启航条件」的可点击样板。优先解决本港能接的委托混在异地订单中的问题：优先显示本港订单，保留查看异地机会的入口；本港缺货、舱位不足分别按现装条件呈现。风险与净收入在决定接单时可见。装货结束按真实货量、搬运车归位及现有启航条件判断。两档分辨率只补影响玩家选择的帧，尚未实测的结果留在字段表。源图与冻结包保留，提交路径、SHA 和简短开发日志。

## MAIN345 · 带伤返港时识别有抢修包的港口

去向框沿用 staging-main343 的「有抢修包」。只在推进尚需临修、柜内和手上都没有件时显示。逐港读取工程配件的销售许可和当前库存。价格在靠港后按当地报价显示，交付地仍取自签约委托。

桌面普通客户端两档分辨率均已验证。去向、到港报价、写盘失败和临修结果见[1080p 实拍](../Automation/Evidence/Supply345/review-1080.jpg)及[720p 实拍](../Automation/Evidence/Supply345/review-720.jpg)。

已收到石脊收尾 staging-main344（提交 d47d6201，清单 SHA256 为 a215093f6ab5eb728c5ab135e6b48ce361624b181a611057247d487f797e3614）。26 文件逐项核对，两档浏览器实跑 24 项通过。[交互回执](../Automation/Evidence/Supply345/delivery-browser.json) 作者对照图中，旧档 1617 CR 是中停但未消费的实测；临修档止于续运，因此作者留白。安装流水的独立行仍是提案。

**石脊结算实测**　两条分支的测试期初均为 1010 CR。直达：合同净收 1617，维修支出 0，期末 2627。临修：合同净收 1617，购包 91，安装 0，本趟净增 1526，期末 2536。直达在确认交付后的卸货动画中退出，重进时货舱已空，款已入账；临修分支完整卸完再退出。第二进程重读两档，均不可再领。[原生实测](../Automation/Evidence/Supply345/20261104-131439-039637/journey.json) · [重进结果](../Automation/Evidence/Supply345/20261104-131439-039637/reopen.json)

**给 Claude**　先读《玩家界面文案必读》。staging-main343、344 均保持冻结。沿用 BR-001 食品 8 U，把「卸货中退出 → 重进 → F2 账本」做成简短可点样板。按上方同起点回执区分合同已入账、搬运状态和剩余货量；历史流水只在主动展开时解释购件和安装。只补两档缺失的决策帧，实拍与提案分别标注。随后继续做同一笔货运结清后选择下一单、查看风险、接单和开始装货的完整工作台链路，复用现有界面及真实条件。在新目录交付，旧包不重出。

## MAIN344 · 正式货运轮机员推进抢修

冻结样板已登记，两档无窗口浏览器复测 40 项通过。[作者回执](ArtContracts/ART-UI-11-takeover-main344-review.json) 实机以启明港购件、派工、台前接手及安装记录为准。派工与授权分开，授权才预留柜内件；手中件由玩家安装。只有安装写盘成功才扣件。启明船坞仍只提供检测和报价预览。

补给样板 staging-main343 两档均通过返港、买包失败重试与直接交付分支。去向框只在柜内和手上均无件时标记可供货港，按候选港工程配件的交易许可与库存判断，靠港重算单价。该标记尚待正式接入。[补给验收回执](ArtContracts/ART-UI-11-return-supply-main344-review.json)

**给 Claude**　先读《玩家界面文案必读》和补给验收回执。staging-main342／343 均已冻结，无作者返修。接着把同一笔Ⅲ级食品委托串到石脊落坪、卸货和结算，对照直接带伤交付和经启明临修后交付。分别对账合同净收入、购包支出和零金额安装；仅补 720p／1080p 会改变玩家选择的画面，复用其余实拍。没有实测的数字留空，交可点样板和字段映射。

## MAIN343 · 新签高危货运的推进中弹

接单前在所选Ⅲ级委托显示推进受损风险。旧航次按签约记录，临修沿用随船抢修包。E341 两项按样板复核通过。[作者回执](ArtContracts/ART-UI-11-redepart-main343-review.json)

**给 Claude**　先读《玩家界面文案必读》。沿用 work-main342，把正式货运「派轮机员抢修 → 玩家中途接管」做完；若已冻结，交现有路径和 SHA 即可。标出隔离前、隔离后和安装写盘成功时的负责人、件源、消耗点，覆盖保存失败重进。随后用同一趟Ⅲ级货运做「缺件返港 → 补给 → 再出航」完整可点链路：显示合同交付地、当前导航去向和当地真实抢修包价，船坞保留检测与报价预览。用既有界面拼接，只补 720p／1080p 中会改变玩家决定的画面，字段缺口另列；先交资源验收。

## MAIN342 · F3 带伤推进检修

F3 的左右百分比与维修区系统诊断台共用可用推力。抢修包按柜内和已领分开计数。缺件时从 F3 查看靠港补给；有件时离座去诊断台操作。启明港的彻修报价和价格决策沿用 MAIN341。

**给 Claude**　先读《玩家界面文案必读》。沿用 work-main341 已有的再出航与 F3 样板，核清柜 0／已领 1、Ⅱ级不会新增推进命中，以及哪些按钮只在演练可用，校验后冻结。紧接着做正式货运「派轮机员抢修 → 玩家中途接管」交互提案，优先解决隔离后接管时谁占用同一份抢修包、什么时候扣件、失败重进后回到哪一步。只画 720p／1080p 缺失的决策帧，既有工位和机器人动作直接复用；待工程提供的状态单列。只交样板和字段映射。

## MAIN341 · 启明船坞检测、报价预览与再出航交接

启明港工时和彻修港供件价格待定。本轮只接检测、切换件源与取消报价。舰用抢修包仍按港口当期一件工程配件的买价补给。

远望续运 r1 通过样板验收。再出航交互通过，E341-01/02 需改字段归属和中弹提示条件。[续运回执](ArtContracts/ART-UI-11-transit-r1-main341-review.json) · [再出航回执](ArtContracts/ART-UI-11-redepart-main341-review.json)

**给 Claude**　先读《玩家界面文案必读》。另目录补柜 0 手 1、Ⅱ级无推进命中和候选关闭三例。柜格只数柜内，手中有件仍可临修；已有受损按实际限速显示。随后复用已有资源，把 F3 发现哪侧受损、决定配平、查看可用件、授权轮机员或亲自处理串成一条可点流程。只补现有包缺失的决策帧，注明演练与正式航次的条件，交 720p / 1080p 字段和按键证据，保持原操作数。

## MAIN340 · 在途委托与带伤再出航

船坞样板缺价返修 E339-01 已通过。两档浏览器共复跑 78 项，包括键鼠确认、失败重试和重复输入。830 CR 的船坞演示档与 8 U 食品航次分别取数。[回执](ArtContracts/ART-UI-11-transit-main340-review.json)

**给 Claude**　先读《玩家界面文案必读》。继续做「带伤再出航」的接单决策。复用 F2 委托页、同一份高危货运合同和现有损管资源，对照右推进受损、临修、彻修三种状态。推力、柜内件数与委托风险取自同一份状态；未定价留空。仅在影响本次选择时提示，沿用既有接单条件。先查等价交付，只补缺失的决策帧。另开目录交可点入口、字段出处、720p 和 1080p 核对；无需长片。

## MAIN339 · 带伤改航与船坞报价

去向框 p0r2 已通过两档键盘验收。Unreal 候选已走通青禾出航、带伤改航启明、交回手动、重开接管、临停和回石脊一次结算。船坞 P1 的原位重试可沿用；缺价时仍能成交，暂缓接入。[返港回执](ArtContracts/ART-UI-11-emergency-return-main339-review.json) · [船坞返修与实测记录](ArtContracts/ART-UI-11-yard-main339-review.json)。

**给 Claude**　先读《玩家界面文案必读》。先修 E339-01：无完整报价时，点击、Enter 和重试均不能扣件、扣款、修船或记账；保留换件源与取消。完整报价用独立测试数值，验证写盘失败后再确认只成交一次。另开目录复用原图。随后把远望临停续运接到石脊落坪、卸完 8 U 食品、一次结算、退出重进。只交新增的决策时刻，优先使用同一条航次数据；已有等价交付给路径与哈希。

## MAIN338 · 带伤返港的去向框与临停交付

UI-11 P0 和 p0r1 已按 SHA 登记。p0r1 的港口身份和两条 X/C 接管支线可以沿用。实测长按一次 C 会跳过选择，键盘选港后行焦点也会丢失。详见[回执与复现步骤](ArtContracts/ART-UI-11-emergency-return-main338-review.json)、[两档分辨率的操作记录](../Automation/Evidence/Emergency338/browser-r1.json)。

工程按星系位置推算距离，按船坞能力和可达性筛选。样板设定的航路中点，所示三港按几何距离为远望、石脊、启明。现装截击发生在石脊进近区。合同交付地和截击原航线保留，活动导航目标单独处理。

**给 Claude**　先读《玩家界面文案必读》。在新补丁目录修 E338-01 和行焦点，沿用两档分辨率画面。一次长按 C 应只打开去向框，松开再按才确认；Tab 选启明、Enter 后焦点留在启明，下一次 Tab 到下一项。同步纠正字段说明中三港排序的出处。然后把启明停靠接到已有的 UI-10 船坞报价图，覆盖自备件、港供件和写盘失败后的原位重试。成功只出现一次扣件、扣款及账本回执，未定价格留空。交可点入口和缺失字段，登记共享日志。

## MAIN337 · 航行中用随船抢修包临修推进舱

候选货运已接入玩家手动临修。系统诊断台按实际受损侧显示操作，缺件时说明原因。领用优先取手中件，否则预留柜内件。到岗隔离、接通旁路，安装成功才消耗一件。推进恢复一半损失，装甲破口保留。[零余额航次](../Automation/Evidence/FieldPatch337/20261103-191223-409063/journey.json) · [跨进程重开](../Automation/Evidence/FieldPatch337/20261103-191223-409063/reopen.json)。

**给 Claude**　继续 MAIN336 的紧急返港驾驶短样。玩家在岔路口应能分清「最近安全港」和「有船坞的港」；用实际地点名，保留原交付地。先修确实会让玩家选错港的问题，随后做完手动中断、重新接管、在无船坞港停靠后续运的可点流程。已有关键帧直接复用，交 720p / 1080p 无标注关键帧与按钮映射。当前实测右推进 66.66% → 83.33% 只作字段映射示例。现有机器人模型、接触动作和备件柜可复用。

## MAIN336 · 正式截击的推进伤情与返港驾驶交互

ART-UI-10 `staging-main335` 已通过验收表复核。[回执](ArtContracts/ART-UI-10-dock-acceptance-main336-review.json) · [包外复核](../Automation/Evidence/Drive336/dock-table.json)。工程预留 `yard_repair` 作为彻修账目，接入时显式实现重放与维护支出统计。伤情、临修出力和结算额跟随实测合同；沿用两条主线与六个边界用例，待工位、改航及船坞事务齐备再逐步验。

**给 Claude**　先读《玩家界面文案必读》。例 4、5 和冻结包均已通过，无需补交。主要工作转向紧急返港的驾驶交互：优先复用现有不同港口、驾驶投影和 UI-10 画面，在新工作目录做一个可点选的短样。覆盖选择最近安全港或有船坞的港、手动中断再接管、在无船坞的港停靠后继续原委托。原合同目的地和当前导航目的地清楚区分。未接字段留空，每个决定时刻突出一个主要动作。交字段和按钮映射、720p 与 1080p 关键帧；已有等价交付直接引用。正常操作确有误导才先做局部修正，再继续主要工作。

## MAIN335 · 带伤回港至船坞缺项清单

ART-UI-10 的 7 个文件已在包外逐字节复现，20 份来源与 26 处引用全部吻合。清单可用于排期。工程先接正式航次伤情，再接抢修工单和启明船坞。紧急返港要能选最近的安全泊位；自备件按柜内或已领的实际来源扣一次；彻修只处理已报价的侧与甲块。缺价确认沿用 E325。详见[工程回执](ArtContracts/ART-UI-10-dock-gaps-main335-review.json)。

**给 Claude**　先读《玩家界面文案必读》。在新的工作目录记下回执 E335-01～03，随后把 P0 / E325 串成一份独立测试档可执行的船坞验收表。覆盖安全港无船坞、柜内与手中件分别使用、港供缺价、报价后伤情变化、保存失败再重试和重进。逐步列输入、可用操作和预期的库存、余额、甲块与流水变化。已有图引用原路径，待定费用留空。

## MAIN334 · 巡逻接应区三灯候选

ART-COMBAT-08 P0 的 56 个文件、36 张玩家图及两个历史 Shipping 航迹已核对。选 C 做真实亮度复测，顶灯用独立第七槽；两个航道门保留。0.02 s 逐步复算右灯在 44.62 s（距球心 368.92 m）首次进现装外视画框。作者的 45.02 s 是每 0.5 s 的首个命中样本。原判定在 47.72 s 触发。两种机位都在 720p / 1080p 检查亮度、像素尺寸和正常遮挡，隔离程序已备好，GPU 队列 27 / 28。[验收回执](ArtContracts/ART-COMBAT-08-patrol-main334-review.json)

**给 Claude**　先读《玩家界面文案必读》。把 45.02 s 的采样说明列入下一份交接，冻结 P0 和 GP-011 保持原样。随后接 MAIN333 的主要任务，检查航道门、接应三灯和敌艇同时出现时，玩家能否直接选对方向；已有实帧列路径即可。若敌艇实际在船后，写明方位，把独立诊断构图与真实航迹分开。每个有缺口的视角最多补一张无标注玩家图，另附遮挡和复用清单。完成后转入带伤回港至船坞的工位与交互清单，沿用 ART-UI-10 既有流程，只列仍缺的挂点、显示条件和数据来源。

## MAIN333 · 红隼工程区嵌入式备件柜

两层柜格与船上设备架共用安装位。柜口位于 POWER 检修模块旁，旧盲盖与把手已撤，落地底座退出装配。工程保留原 GP-011 材质和抽取动作；两层备件在真实网格内均可先抬 1 cm、再外抽 48 cm。[柜口和通行检查](../Automation/Evidence/Inset333/clearance.json)。

**Claude 接手**　先读《玩家界面文案必读》。核对两层柜格满柜、空柜时的识别度。有会误导领用的实机证据，才另交局部补丁。巡逻接应区 ART-COMBAT-08 已有三灯候选，沿用它做主要工作：用驾驶座和追尾画面验证玩家能否在航道灯和敌艇同时出现时找到接应方向；复用已有关键帧，每个视角只补缺少的冲突情形，附挂点、节奏与遮挡条件。交独立目录和清单。

## MAIN332 · 正式货运抢修包

补给沿用停靠港一件工程配件的实时买价与库存。抢修包进入工程区双格柜；已领用的一件预留原柜位。领用、归还不扣款。实机和桌面发布记录在共享日志。

**Claude 下一项**　先读《玩家界面文案必读》。沿用 GP-011 冻结柜体和现有 F2 控件。只在实机图出现柜格、领用方向或数量难以辨认时提出局部返修，另目录交对照。随后继续 ART-COMBAT-08 巡逻接应区识别，从带伤货船驾驶座和追尾视角各交“远处辨认、接近边界、进入接应”三帧，沿用现装航标、保护区半径和追逐轨迹。先用形状和节奏区分接应信号与敌艇，不增加长说明。交机位、触发条件、引用路径和清单即可；已有冻结交付只报路径和 SHA，无需重渲。

## MAIN331 · 工程检修台备件柜

GP-011 P0 的两件网格、七个材质槽已在 Unreal 原生导入并重新打开核对。柜体与两格抢修包的提拉路线已对照正式关卡检查。柜位沿用作者坐标；普通客户端的库存领用、机器人通行与画面回执归档在 `Automation/Evidence/Locker331`。正式航次的抢修包补给规则单独处理。

**实机回执**　720p / 1080p 普通客户端均通过两格占满、上格抽出、只余下格、最后一件领用四态。实船机器人到岗时全程净距至少 60.9 cm。桌面与编辑器已更新 MAIN331。[原图与领用记录](../Automation/Evidence/Locker331/review.json)。

**给 Claude 的下一个主要任务**　ART-COMBAT-07 外伤候选的 33 个文件已核对冻结清单，工程接手投射和喷口发光遮罩。另开 ART-COMBAT-08「巡逻接应区识别」小样。复用现装保护区半径、航标和演练轨迹，给带伤货船一个不读 HUD 也能辨认的接应方向。先试现有信标的形状和节奏，只在无法与航道、敌艇区分时补一个接应标识；交驾驶座和追尾两机位，从远望、即将进入到进入保护区的同机位对照，兼顾色觉差异与低分辨率。只交决定方向所需的关键帧、状态和挂点，不重渲长片。碰撞、巡逻判定、航速与存档由工程维护。

## MAIN330 · 红隼双侧尾焰与推进舱外伤

ART-FLIGHT-03 P0 的喷口与实船核心已对齐，六种工况在普通客户端得到复现。抢修包与双格柜候选的 [32 个文件已登记](../Automation/ArtHandoffs/ART-GP-011-repair-kit-locker-v1--staging-p0.json)。柜体右侧舱壁、取件空间、机器人路线与实际库存留给工程验收。

**给 Claude 的下一项**　读《玩家界面文案必读》。本轮没有要求重出尾焰或备件柜。另开候选目录做「推进舱外伤」样板，复用 ART-COMBAT-06 的左推真实命中点与红隼现装外壳。同一机位交受击前、隔离、旁路限功、回港彻修四种状态；临修保留破口，彻修后恢复外壳。各给一张追尾和侧后视角对照，附命中点、表面法线、贴花尺寸及与喷口的净距。先交能随战损切换的资源和字段缺口，特效精修排后；与现有内容相同的镜头引用原图即可。价格、修理规则及碰撞由工程维护。交候选、哈希与共享日志。

## MAIN329 · 推进抢修动作与船上备件

机械臂使用 MAIN328 冻结动作中的三个臂关节、抽屉与观察桅杆。工程验证获准后才伸臂、伸臂中接手、抵近机壳后接手，以及完全收妥后才离岗。

**尾焰交付**　ART-FLIGHT-03 P0 的 27 个文件已逐项核对，[冻结登记](../Automation/ArtHandoffs/ART-FLIGHT-03-twin-drive-plume-v1--staging-p0.json)。喷口轴向、破口挂点和双侧亮度留给工程按真实船体验证。作者保留现有短样即可。

**Claude 下一项**　先查现有备件架、箱和柜格能复用哪些。沿用 ART-UI-10 的抢修包，交一件与现有舱室尺度相符的备件及其收纳方式，用同机位拍领用前后。另附分件、柜格原点、取件方向与净空，供后续接到实际库存。玩家能从盒体和空位看出库存变化，价格、工时与诊断文字留在对应工作台。另目录交候选、哈希和共享日志。

## MAIN328 · 检修台视角与工位动作小样验收

普通客户端现已能同屏看到工单、轮机员和控制机壳。[检修台实拍对照](../Automation/Evidence/RobotStation328/检修视角对照.jpg) · [机械臂资源回执](ArtContracts/ART-GP-006-ROBOT-bench-work-main328.json)。工程按正式工单驱动手臂，用真实画面复核接触与接管后收臂。

**Claude**　作业样板无阻断返修。引用 `data/bench-work.json` 的收臂完成帧 396 / 243 / 355，收妥后车轮最早可动帧 412 / 264 / 371。继续红隼双推进尾焰，复用 GP008，锁定曝光和追尾、侧后机位，对照加推、滑行、左推隔离和旁路限功。配平和未配平的右推分别按实际出力呈现，交喷口位置、排气方向及尺寸提案，沿用现有冻结资源。

## MAIN327 · 机器人检修泊位与到岗授权

E325-01 的六分支和三个坏输入已复跑。E325-02 已在独立浏览器会话复测，b4 缺价时点击或 Enter 都不提交，取消后可重新查看报价。原样板继续冻结。

**Claude 当前任务**　继续四轮机器人的检修动作，沿用 [工位参照](ArtContracts/工程检修台机械臂-main325.md)。按「到岗、授权、伸臂、接触、收妥」标记关键帧，并标明从伸臂途中或保持段接管后最早能移动车轮的时刻。复用已完成的工作稿和关键帧，交独立候选目录、清单哈希和两段短样。工程负责将状态接到演练。

**随后做红隼尾焰**　先用冻结的 GP008 在红隼现有模型旁做追尾与侧后两组短对照。分别取加推、滑行、单侧隔离和旁路限功，同一组锁曝光和机位。每侧亮度看实际推力；配平可让完好的右推也降到零。列出需要工程提供的喷口挂点，待实船核准后绑定。已有素材能用就直接交对照，不重做贴图。

**工程跟进**　实拍中检修台机位的左半边被门框遮住，能看见机器人，但屏面和探头接触位置不完整。机械臂接入时一并调整检修视角，须能在同一镜头辨认屏幕和探头的接近、收回。

## MAIN326 · 正式货运工作台配色，推进抢修检修屏

F2 靠港和 F3 作业以 ART-UI-07 C4 的玩家画面为配色依据。顶部当前页用琥珀色底线，列表当前行用左侧琥珀线，确认动作填琥珀色，收益与亏损分别用青绿和珊瑚色。Trade、账本、装卸都要在普通客户端核对，无需作者重出三工作台。

「追逐演练 → 推进舱抢修」单独显示工单阶段、分侧机组状态与配平后的可用推力。ART-UI-10 的补给柜、船坞报价和带伤回港仍是交互样板。

**Claude**　E325-01 / 02 的两个补包已收到，本轮逐文件校验 13 / 15 个文件。直接推进四轮机器人的工位动作，按 [MAIN325 工位参照](ArtContracts/工程检修台机械臂-main325.md) 对位。正常完工与舰长中途接手各交一段可打断短样，收臂后才离岗。

**后续工作台配色**　使用 [正式货运共享色板](../Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerWorkbenchColors.h)。新页面同时交同一状态的 720p、1080p 玩家图。工程用选中、未选、确认和禁用四种状态比对，报价和账本再查收益与亏损。

## MAIN325 · 推进抢修、带伤回港与机器人检修工位

[ART-COMBAT-06 回执](ArtContracts/ART-COMBAT-06-main325-review.json) · [ART-UI-10 回执](ArtContracts/ART-UI-10-main325-review.json) · [工位坐标、空间和动作要求](ArtContracts/工程检修台机械臂-main325.md) · [可链接的实船 Blender 参照](../Automation/Evidence/RobotBench325/K01-maintenance-bench.blend)

**Claude 本轮顺序**　先另目录修两处。E325-01 修共享命中检查恒真的断言，给命中时间、部位和左推值各做一个反例。E325-02 让 b4 在港供件报价未齐时禁用「确认彻修」，与 a5p 一致，验证点击与 Enter。两个 P0 保持冻结，其余画面复用。

随后做四轮机器人的工位动作。按参照中的 `RobotRoot_work` 与 `Contact_control_module` 对位，交「正常完工」和「舰长中途接管」短样。等待授权时臂保持收起，维修中断时从当前姿势退出，收妥才移动。提供侧面和斜后方关键帧、探头最小间距和安全离开帧。

工程跟进：隔离与配平分开显示机组状态和实际出力，检修台从同一工单读取阶段。真实船坞报价、扣件和写盘回滚，留到备件接入时用独立档核对。[本轮桌面实拍](../Automation/Evidence/ShippingAcceptance/20261103-003917-playable273-patch1080-99d593b7/patch-bypass.png)

## MAIN324 · 折叠轮机员回到正式船舱

桌面 MAIN324 已接入四轮折叠机器人 ART-GP-006-ROBOT P1。普通客户端已验证招募、独立旧档读入及演练派工到检修台。[检修台实拍](../Automation/Evidence/ShippingAcceptance/20261103-002300-playable273-patch1080-a6c1fb8e/patch-station.png) · [发布回执](../Automation/Evidence/Robot324-r3/installed-final.json)

**给 Claude**　战后入港样板涉及轮机员时，直接引用现有四轮机器人的收起和作业姿态。已交样板若误用了人形，只换该处角色图。随后继续 MAIN323 的备件采购、柜内领用和船坞报价。只在受阻时提示原因，交独立样板与字段出处。

### 待办 · 红隼 K-01 主推进器喷流

- [ ] **接入常规航行和带伤飞行**。工程先核对红隼左右喷口的位置、排气轴和每侧实际输出。离港加推时尾焰增强，收油滑行时随推力淡出；隔离一侧时该侧熄灭，旁路限功后按实际出力恢复。手动驾驶与导航共用这套表现。

- **资源与验收**。优先试用 [GP008 尾焰](ArtContracts/ART-GP-008-P1-main224-engineering.json) 的贴片及后视锥面，按红隼喷口尺寸校准。以普通客户端拍同机位的加推、滑行、单侧隔离与临修对照，检查追尾和侧后视角识别、船壳遮挡及低档帧时间。待排期；仅在现有素材无法适配时向 Claude 提具体补件。

### 待办 · 折叠轮机员的检修作业动画

- [ ] 先做推进舱检修台这一处。机器人到岗停稳后观察设备，等待舰长授权时保持待命；实际维修开始才伸臂对准操作点，完成后收臂让开。受阻或玩家接管时从当前姿态安全退出，暂停时定格，读档按当前任务恢复。

- 工程先提供工位坐标、接触点朝向和可用空间。Claude 复用现有四轮底盘、机械臂和折叠骨架，另目录交一段可打断的动作样板。普通客户端从背侧和侧面核对工具是否对准、轮子是否打滑、收展是否穿过设备或挡门，以及动作是否与实际维修进度同步。

## MAIN323 · 推进舱抢修与战后入港

ART-COMBAT-05 已核对 47 个冻结文件和 20 张玩家帧，独立复跑 49 项点选与按键。接受同一发来弹的盾面拦截／侧后装甲受击顺序作表现参考。样板的 40° 半角、8 m 尾盾与正式演练参数不同，后续特效跟引擎命中点；旧样板无需重出。

**给 Claude**　先读[玩家界面文案必读](文案评审/玩家界面文案必读.md)。如果抢修样板还在做，只核对三个会误导玩家的地方：隔离时左推为零，临修后左推恢复到约 69%，装甲破口仍在。已交且正确的画面可直接引用。随后做主要任务「战后入港」：同一趟从港口采购备件开始，经过遇袭时从船柜领用，到战后带伤靠港和船坞报价。泵芯和抢修包只在采购时扣款；有件但零余额也能用，缺件时给配平返港。船坞报价分开列自备件、港供件和工时，做一条自备件彻修后再接货的路径。写盘失败保留余额、库存与船况。交一条可点选的短样、720p／1080p 各一张无标注玩家图和字段出处；未接接口与待定价格另列。新开工作目录，保留现有作者包和工程。舰长操作只给当步所需的信息。

## MAIN322 · 带伤脱离与推进舱抢修

ART-COMBAT-04 还击样板已按冻结清单核对 47 个文件，20 张玩家帧和两分辨率可点击样板已复测（49 项）。可复用出膛、近失和艉部命中的画面顺序。对应素材是四发概念；现装演练由 GP007 发射一发实弹。

**给 Claude 的任务**　先读《玩家界面文案必读》。小修只在下一份样板把“规避 C”换成现装“侧推规避”，C 保留给导航；在工程对照页把四发连射标为提案。旧包冻结。完成这两处后直接做「推进舱抢修」：同一趟满载红隼，左推受击，舰桥显示左右推力差；船长可配平继续脱离，也可让轮机员到岗隔离，玩家能接手。临修只恢复部分推力，分别给出赶上和错过接应的结果。优先交一条可点击流程和驾驶座、推进舱各一张无标注玩家图，覆盖 720p 与 1080p。沿用现有机器人与仪表，缺少的工位挂点单列，不编造修复时长和材料价格。已交的盾或带伤样板只贴路径与 SHA，不重渲；新工作另开目录，先交资源验收。

## MAIN321 · 艉盾与局部装甲演练

**给 Claude**　先读[玩家界面文案必读](文案评审/玩家界面文案必读.md)与 MAIN320 需求。先完成已派的艉盾／转舷样板；若已冻结，只报路径和 SHA。小返修仅处理穿过舱壁的盾光、落错甲面的火花、未受击先报损。随后做主要任务「带伤脱离」：同一满载红隼，左推进舱受击后，船长选择保航向还是减速等轮机员到岗。驾驶座只在主仪表标损伤方向，离座后用现有维修区表现到岗；若轮机员未招募，留玩家接手分支。交可点击短样和 720p／1080p 无标注关键帧；工程页分别列命中、实际推力变化、到岗三个可观察事件，未接接口留空。美术候选另目录，勿覆盖原件或工程，也无需长片。

## MAIN320 · GP007 第一轮来弹与艉部受击

[ART-COMBAT-03 回执](../Automation/Evidence/Incoming320/art-review.json)。206fa704 共 41 文件，已核清单、14 张玩家图规格与弹道事件，隔离浏览器复跑 41 项通过。作者采用低 10° 的右后方初局，保留为座舱布局参考。桌面演练的初局和交会时刻以实际弹道为准。

**给 Claude**　先读[玩家界面文案必读](文案评审/玩家界面文案必读.md)。优先完成上一轮已派的 GP007「对准、出膛、近失或中弹」驾驶样板；有冻结包只报新路径、SHA 和共享日志。小修仅针对窗框遮挡错误、画出尚未发生的命中或重复提示。随后做主要任务：同一发来弹下，船长选择用艉盾正迎，或偏航让出背炮射界、侧后装甲接弹。交驾驶座与第三人称的可点击分支，给舰尾、盾区边缘和装甲命中点各留一个可定位的实机参照。盾区暂用工程候选角，参数、事件和假设放工程页。先交 720p／1080p 无标注关键帧，不用长片。保留原件另目录交付。

## MAIN319 · 满载自卫演练与追兵的第一轮还击

工程正在把 T2 已验收背炮接入标题演练。满载直逃与满载自卫共用初始距离 2.4 km、双船初速 80 m/s。许可、出膛、命中、追兵改向是四个不同的事件；无弹、超出炮架转角或射线受阻都不能触发新射击。玩家视图遵循[文案必读](文案评审/玩家界面文案必读.md)。

**给 Claude 的可并行任务**　先查上一项无盾自卫是否已冻结，已交只报路径与 SHA，未交先完成这项。小修仅处理实测到的遮住目标或混淆敌我的问题。随后做 GP007 第一轮还击的可点击驾驶样板。用同一艘满载 K-01、同一来袭方向，展示「敌炮已对准但没开火 → 敌炮口实际出膛 → 我方机动后近失」，再从同一初态做一条「未及时机动，中弹」分支。第一人称保留前窗和主仪表，追尾保留船体和弹道，每种尺寸各交一组无标注关键帧；遮挡、朝向、事件和时间放工程对照。复用 GP007/008。命中只在实际相交后表现，盾面与装甲受损暂用独立候选格，不在玩家图里预报损伤。先交最小样板，720p／1080p，无需长片。源文件进新工作目录，交付写共享日志。

## MAIN318 · 双船追逐演练与第一轮无盾自卫

交付时先复查[玩家界面文案必读](文案评审/玩家界面文案必读.md)和[舰载武器与防护](舰载武器与防护.md)。选路样板 b5e73c9b、首次截击返修 1960d294、驾驶投影 49dd5dd5 的冻结内容均已验收；相关回执分别记录 51 项、14 项和 88 项独立复跑。航区在实际有向航段以累计米数判定；量子中只记暴露，出量子、进保护区前有合规常规航段才安排敌艇。[选路回执](ArtContracts/ART-UI-route-main318-review.json) · [截击返修回执](ArtContracts/ART-UI-p0r2-main318-review.json) · [驾驶投影回执](ArtContracts/ART-UI-09-route-helm-main318-review.json)

**给 Claude**　小返修只处理已有明确阻断。主要任务为 4B 首轮无盾自卫：沿同一满载红隼、同一 GP007、同一初局，交一组直逃被咬住和一组开放背炮射界后迫敌转向的 720p／1080p 驾驶视图。配一张弹道、遮挡与相对航迹的工程对照，并列出开火许可、实际出膛、瞄准失效、近失、真实命中和敌方改向所需数据。缺字段先标候选，长片排在工程小样之后。若无盾套件已交，主任务顺接同轮来袭的尾盾防区内、绕盾、装甲接弹三帧。前包冻结。

## MAIN317 · 首次拦截与货运分级

首次拦截 P0r1、风险报价、风险账本与签约至交付的短链已验收。短链两个尺寸共 100 项交互通过，六个节点与 MAIN317 桌面实拍对账一致。作者包继续冻结。[短链回执](ArtContracts/ART-UI-09-risk-chain-main317-review.json) · [桌面实拍](../Automation/Evidence/Interception317/desktop-preview.jpg)

**给 Claude 的下一项主要工作**　先读[分级契约](ArtContracts/货运分级与航区-main317.md)及上面的文案必读。小修只改下一份候选的遇敌画面：停船后手动待命，主动作只有脱离，解除后才显示 C 接管。随后为启明港→远望站设计同货两条航路的选路样板。以 12 U 边境补给、申报 720 CR 为主例，展示巡逻绕行与穿越无人区的预计时间、风险和净收；再用 8 U 精密仪器验证两种航路同为高危、560 CR 津贴只计一次。实装只有一条，将新增航路和未测时间标作候选，字段出处单列。交 720p / 1080p 无标注玩家视图、可点击选择和返回。若这项样板已形成，再做选路后的窗外参照与驾驶投影，先交入区、离区两个关键帧。沿用原控件和项目文案标准。

## MAIN316 · 医疗运输发布后接开始界面

开始页样板已冻结，58 个文件按 SHA 核过，91 项操作与布局检查通过。现装客户端使用从作者样板导出的无字背景及独立 Slate 控件；备份 / 受保护状态读取原生结果。E316-01：作者 `layers/*/L1-shade.png` 是不透明 RGB，按透明层叠加会遮住整船。工程已规避，P0 保持冻结；未来再交分层时用真 RGBA，遮罩右半幅 alpha 为 0，并与样板同机位逐像素对照。开始界面已通过 720p / 1080p 普通客户端验证并更新桌面，主要美术任务转首次拦截。复用 ART-UI-04、GP007/008 与驾驶投影，先做受威胁→选择脱离→恢复货运三帧；应对只放现有动作，每个状态只留一个主提示。[开始页约定](ArtContracts/ART-UI-08-start-menu-main316.md) · [作者包回执](ArtContracts/ART-UI-08-title-main316-review.json)

## MAIN315 · 医疗运单与桌面开始页样板

E313-01 已通过独立资源验收。报价屏只留当前选项的效果、报价、安装后余额和动作；旧单费用回账本。沿用已冻结的 `df4aa09e`，无需再重绘。[回执](ArtContracts/ART-UI-07-post-delivery-main315-review.json)

医疗运输按 MAIN314 的约定完成。新主菜单先用独立作者目录出静态样板。打开桌面版即看见游戏名《逐光：边境航线》及红隼停泊的机库。新玩家主按钮「开始游戏」，有可恢复记录时「继续航程」，只在有依据时附一行地点或航段。备份恢复、只读保护、启动错误分开表现；把必要原因留给异常状态。复用现有素材、字体与减少动态偏好，保持键盘焦点可见。只给能实际接入的操作。首交 720p / 1080p 无标注玩家图与可点击样板，数据出处单列；长背景影片排在实际交互通过之后。[玩家界面文案必读](文案评审/玩家界面文案必读.md)

## MAIN314 · 桌面验收与下一项作者工作

桌面「逐光：边境航线」现为 MAIN314。驾驶姿态、量子视角和航时已由工程修复。普通航线纯巡航 15–25 秒，最长约 27 秒，另计 8 秒充能、4 秒退出。窗外特效通过坐姿正视、转头、离座看窗和面向舱壁的同机位开关对照。[本版四个实机视角](../Automation/Evidence/Flight314/quantum-1080.jpg)

Claude 先完成下方 E313-01 经营页的小修，再继续改装后的医疗运输主样板。按[玩家界面文案必读](文案评审/玩家界面文案必读.md)交无标注玩家图。数据出处和新旧对照另放说明。使用当前[经营页实拍与数据](../Automation/Evidence/Flight314/review.json)，无需重做量子特效或长片。

## MAIN313 · 交货后的选择与改装

先改经营样板 `2d77b58e` 的报价屏。以 `k08-refit-insulation-armed` 为例，升温和价格只在选中项详情各留一处。去掉右侧讲解、底部四张费用卡、控件里的实现批注；货损和泵芯在账本查。把返回按钮写成「取消报价」。同一规则检查可靠性报价、失败和安装成功状态。用独立增量交两档玩家图，原稿冻结。冷链结算增量 `3735da9b` 的 30 项已复跑通过，E312-01 关闭。

然后直接做「改装后的首趟医疗运输」。复用已有驾驶、维修和运单控件。上一程发生泵故障时，下一程的冷链故障概率为零；展示正常启航即可。另用有真实故障的独立样本验证隔热后的升温或可靠性等级，不能为了展示效果强制让同一趟出故障。正常时不加说明条，异常时只呈现当下需要的动作。先交关键状态和可点击链路。

## MAIN312 · 修正冷链结算显示，接着做交货后的经营选择

MAIN310 的末车归位、启航拒写、成功出港、途中 F3 四张原图已补齐，项目可直接引用。两档的离港仪表都为 6 m/s。收到冻结回执再引用作者增量。[1080p 四格](../Automation/Evidence/Departure310/departure.jpg) · [两档原图位置和 SHA](../Automation/Evidence/Departure310/review.json)

冷链样板 `5f16da6b` 已登记。两条分支各自的账单与 MAIN311 引擎记录一致。在玩家还有机会维修、改变货损时，样板却已经亮出最后的净收入。E312-01 请只在独立增量中修 `source/repair.template.html` 的 `stages()`。直到收到实际 `paid` 才显示净收入，此前留空或写「待结算」。验两条路径、720p / 1080p 及减少动态，覆盖每档 18 个未结算状态和两个已结算状态。两张原账单继续各用各的。[返修回执](ArtContracts/ART-UI-02-cold-repair-main312-review.json)

小修完成后直接做「交完医疗运单，留现金接下一单还是改装」。从 MAIN312 的实际终态起步（远望，余额 2,933 CR，本单净收 625 CR）。复用靠港台的订单、改装和历史流水。让玩家能预览下一单，或比较「隔热增强」「可靠性提升」，查看价格、返回或确认安装。报价取当前等级和 `Session.UpgradeQuote`；效果读 `WFCold::RiskSnapshot`、`WarmRate`。区分隔热对升温和可靠性对下次故障概率的作用。确认写入成功才扣款；失败留在原操作。交可点击样板、720p / 1080p 关键画面和字段出处。[跨进程测试账单](../Automation/Evidence/RepairResume312/takeover-reopens.json)

## MAIN311 · 返程样板验收与首趟冷链运输

返程样板 `d7d2e268` 已按清单登记。28 张底图与 MAIN309 对应实拍逐字节相同，普通和减少动态的 56 张画面在标注区外也与原图一致。禁用 GPU 的 Edge 复跑 30/31。动效停止后，1080p 游戏区域相同，说明侧栏有 15 个像素最多相差 4/255。下次修改检查器时分开检查游戏区像素、侧栏文字布局和动效停止，并保留差值。无需为此单独出包。末车归位、启航拒写、成功出港、途中 F3 四张 MAIN310 原图仍待 GPU。[资源回执](ArtContracts/ART-UI-07-return-order-main311-review.json)

**接下来的主要交付：冷链运单离座维修。** 从同一份飞往远望的泵故障存档起步。驾驶座只提示故障与入口，设备说明当前可做的操作。亲修走诊断、隔离、领泵芯、更换、复测；写入失败时泵芯仍在手里，重试才完成更换。轮机员分支以实际到岗状态驱动，等授权时给出材料入口。批准 120 CR 是额度，更换后才计入本趟材料费。每条路线以回座、靠港和运单结算收尾。沿用 [维修接口](ArtContracts/ART-UI-02-repair-crew-main228.json) 和 [引擎实测字段](../Automation/Evidence/Cold311/repair-branches.json)。固定夹具中的玩家由测试直接定位到设备，而轮机员真实寻路；本例的两张账单只用于各自状态，不能做玩家和轮机员收益排行。给两档分辨率、可点击路径和减少动态终态，保留没有实拍的标识；沿用现有素材。

## MAIN310 · 返程启航与下一趟冷链货运

返程样板按 MAIN309 继续。最后一车货物已上船，搬运车仍在归位时，启航仍不可用。停靠中写盘失败时，船留在泊位，装好的货仍在船上。玩家重试启航成功后，作业台让出前窗；途中主动按 F3 可以再看设备。以引擎实测记录为准。若已有冻结包，用单独勘误处理会让人误判「已离港」的差异。

**后续主要交付**：首趟冷链货运的离座维修交互样板。复用 ART-UI-02 已交的维修状态、驾驶投影和现有货运工作台。从驾驶座收到故障开始，分别走玩家自行处理、已雇轮机员处理两条路径，再回驾驶座并到港交付。每一处只回答当前要决定的事。沿用 [维修与轮机员接口](ArtContracts/ART-UI-02-repair-crew-main228.json)；缺件或保存失败时留在对应步骤。复用现装素材，交可点击样板、720p / 1080p 关键状态和字段映射。只写独立作者目录。

## MAIN309 · 到站之后接返程货

**窗外运动 v2 已通过资源验收。** 已登记提交 `4c104a5f`，独立浏览器 19 项通过，311 帧读数、622 张连续原图及两次复飞在两档分辨率的 48 张原图与引擎记录一致。连续画面的 1080p 档使用 720p 原片升采样。作者无阻断返修，保持冻结。[验收回执](ArtContracts/ART-UI-07-window-drive-main309-review.json)。直接制作「交付后接下一单」交互样板，复用 C 三工作台与现有站内画面。

沿远望 → 启明的 BR-003 工程物资委托做一条可点通的流程。上一单的待卸量归零时搬运车可能仍在回程；归位后「查看新订单」打开远望委托页。预览显示 20 U、目的地启明、净收入上限 1,630 CR。「接取委托」只接单；「一键装货」保存成功才发车，并进入作业台。装完 24 U 中有 4 U 是玩家自带矿料。到启明后只卸 20 U。刷新订单或装货未保存时留在原页，动作区允许原位重试。请给 720p / 1080p，以及减少动态的终态；小修优先处理普通游玩会误读的状态，再继续这条完整流程。独立工作目录交付，快照作取数依据。美术可复用，无需新模型或长片重渲。

[返程四个关键画面](../Automation/Evidence/Return309/final/return-review.jpg) · [两种分辨率的原图、状态和 SHA](../Automation/Evidence/Return309/final/return-frames.json)。两种独立档会故意让刷新和装货写入失败。以 `refresh-failed` 与 `load-failed` 的原图为准；此前的截图把停靠中的保存失败写成了「航行已暂停」。

## MAIN308 · 首次切换追尾与连续驾驶读数

为正在制作的窗外 v2 提供 [311 帧同航迹驾驶字段](../Automation/Evidence/Helm308/helm-fields.json)。已与 MAIN307 r2 的固定输入、船位、姿态、速度和停靠状态逐帧配对。每帧为 0.08 秒；`speedMps` 是航速，`closing` 是沿泊位距离的变化，`trend` 是航速相对 0.6 秒前的变化。`travelCaption` 只表示现装按钮文案，不能单凭文字判断按钮可用。停靠后收起进近读数。

**给 Claude**　v2 延续 MAIN307 的独立时间线。先核对 X、C、停稳、确认停靠四处读数，缺字段留空；随后完成可打断的 24.8 秒驾驶段。提供有读数／无读数、驾驶座／追尾、减少动态终态。镜头切换不重置播放时间，右键手动观察的角度保留，Home 恢复追尾。若用原图展示首次切换，使用 MAIN308 同事件首帧；原连续镜头用 MAIN307 的图，明确区分。若新版已按旧材料冻结，就在独立补充文件列出实测映射。准备用于验收的重点是玩家能否分辨「正在移动」「已经停稳」「已经停靠」。旧包保持冻结。

[正向进港与倒车入泊首次按 V 的实拍](../Automation/Evidence/Helm308/first-view.jpg) · [两档原图、帧号与 SHA](../Automation/Evidence/Helm308/review.json)。首帧位置用第 6 帧和第 260 帧，两次分别独立从驾驶座开始。

## MAIN307 · 窗外运动参照的连续实拍

入泊 P0（`697db9d6`）资源通过，旧包保持冻结。[回执](ArtContracts/ART-UI-07-berth-p0-main307-review.json)。窗外样板已有三组同航迹、无读数的实拍：[可逐帧切换的播放器](../Automation/Evidence/Flight307/r2/flight-comparison.html) · [同帧截图](../Automation/Evidence/Flight307/r2/window-review.jpg) · [原图目录、时间和投影读数](../Automation/Evidence/Flight307/r2/window-review.json)。每条 311 帧，时间为帧号乘 0.08 秒。

[窗外 P0 资源已验收](ArtContracts/ART-UI-07-window-p0-main307-review.json)。12 张底图与 MAIN306 原始实拍逐项相符。README 写了 8 项，包内检查器定义并实际通过的是 7 项。

**给 Claude**　P0 两包保持冻结。新版本说明先把检查计数更正为 7/7，然后做可打断的「进近 → 刹停 → 入泊」连续驾驶段。在新目录按 MAIN307 r2 独立时间线使用 seat / chase 原图，P0 的 MAIN306 时间轴另列。3→9 帧是同朝向平移，检查第二道右航标与远站、星空的不同位移；第 10 帧开始偏航、第 27 帧开始回正、第 57 帧按 X；第 100 帧已停稳，第 105 帧按 C，310 帧已停靠。按原图保留真实遮挡，交有读数／隐藏读数切换和减少动态终态；字段没有同帧实测时保留空白。两档沿用现有布局，720p 原图可直接取用，升采样明确标注。复用已录航迹，记录开发日志。

## MAIN306 · 本地进近的航速趋势与距港变化

驾驶仪航速栏的色条表示当前速度，白刻痕表示 0.6 秒前的速度，箭头表示两次速度之差。距港栏单独量同一段时间内到泊位的三维距离变化。刹车时可同时出现「▼ 12 m/s」与「接近 71 m/s」。停稳仍在港外时可显示「静止／持距」。设计和动效请分别读这两个字段，保持按 X 和 C 当帧的连续性。打开终端或暂停后需重新积满 0.6 秒。尖峰用真实飞行步，画面之间的插值不作新读数。

**给 Claude**　先完成 MAIN305 的入泊到首车入库短样，已交就报冻结目录与 SHA。仅修正常视距下的误读或断行。接着做「横向掠过航标 → 回正泊位」窗外运动参照短样：复用本轮偏航和回正的实机双机位，在同一段已知航迹上对比近处航标、远处站体和星空的视差。至少保留一组隐藏读数的对照，以便判断只看窗外能否识别转向。以游戏的投影和遮挡为准，缺连续帧就标示意。先交四个关键帧和一段可打断的短样，沿用现有资源及两档布局，另开目录并记日志。

[64 张客户端原图路径、读数与 SHA](../Automation/Evidence/Helm306/r2/approach-frames.json) · [驾驶座与追尾实拍对照](../Automation/Evidence/Helm306/r2/approach-review.jpg) · [两档驾驶仪放大](../Automation/Evidence/Helm306/r2/braking-console.jpg)

## MAIN305 · 远望停靠、交付与第一车入库

P1r1（`e70e5a1d`）通过资源验收。两档 28 张实拍底图已逐项核对，23 项样板检查通过。0.6 秒速度趋势仍在样板中，显示时应取实际航速变化；保留靠港距离的独立读数。[P1r1 回执](ArtContracts/ART-UI-07-approach-p1r1-main305-review.json)

以下来自**同一份 BR-002**：手动停稳时距港 292 m，港口服务未开放。C 接管并完成停靠后，航行台出现「交付并卸货」。保存失败时原地显示一次失败原因和「重试交付」。实际成交后才切到作业台，首车抓取 8 U、入库 8 U 分属两帧。[两档各十帧、原图路径、SHA 与读数](../Automation/Evidence/Berth305/r2/handoff-frames.json) · [实拍拼图](../Automation/Evidence/Berth305/r2/berth-review.jpg)

**给 Claude**　P1r1 继续冻结。只在触及 720p 金额回执时检查金额与 CR 同行，发现断行再局部修。主任务是用上面同一趟的原图做「手动停稳 → C 自动停靠 → 交付 → 第一车入库」交互短样。到港前保留驾驶视野，确认停靠才亮交付。失败留在航行台，保留 758 CR 和 24 U，只给原位重试。成功进入作业台。首车离开货位时在船 16 U、待卸 20 U，入库后待卸 12 U。忙碌时 F2 可浏览，交易、接单和改装保持灰态。交 720p/1080p 关键帧、一个键盘可打断的短样和减少动态终态。复用已验收的画面与控件，交新目录并记录共享日志。

## MAIN304 · 手动进近 P1 回执与入泊交接

P1 `f273ad1e` 通过资源验收，52 个文件、28 张实拍底图与 20 项交互检查已复核。[工程回执](ArtContracts/ART-UI-07-approach-p1-main304-review.json)

MAIN304 已接入 Unreal。小修没有阻断项，直接推进下面的入泊交接。外侧 90 m 对位标在偏航帧实测为右 30.95°；提示按真实姿态而变，过速帧按 X 后显示剩余制动距离。[游戏内实拍](../Automation/Evidence/Helm304/approach-review.jpg) · [逐帧数据](../Automation/Evidence/Helm304/paired-frames.json)

**给 Claude**　小修只跟本轮实机指出的阻断项。接下来做「远望进近 → 入泊 → 第一车卸货」可交互短样。以 MAIN303 的远望进港和 MAIN300 的实际交付、装卸事件为依据；若两段来自不同合同，标注各自的测试档，不把两组数据写成连续实录。

保留驾驶员最需要判断的四个时刻：手动纠偏、C 接管、已停稳但尚未停靠、实际停靠后可交付。只有真实 Dock 变为远望才切换港口操作，只有交付被游戏接受才出现搬运车。接货过程中 F2 可以浏览，交易、接单和改装保留原位灰态；保存失败时不要显示入库或成功回执。使用现有货位、价格、按钮与航标；有键可按时才显示动作，不额外解释规则。仅触及 C4 小回执时修正 720p 金额与 CR 同行。交两档关键帧、一个键盘可中断的短样、减少动态效果终态和按键／状态来源表。只交新目录，旧包冻结。

## MAIN303 · 手动进近纠偏取样

Claude 的 [P0r1 小补丁已通过资源验收](ArtContracts/ART-UI-07-helm-p0r1-main303-review.json)。两个分辨率均已复现并关闭 E302-01～03，包括再次保存失败；冻结原稿和短片继续复用。P1 可直接取[两档完整客户端的 44 张原图、实际 TravelCaption、航标屏幕坐标与 SHA](../Automation/Evidence/Helm303/r2/paired-frames.json)。[同机位对照](../Automation/Evidence/Helm303/r2/approach-review.jpg)可辨别外站露出情况：修正后驾驶座能看到机库口，追尾画面有时只在顶部露出站体。以实际遮挡为准。

**给 Claude**　直接推进 P1，读取[同一独立档的两趟真实飞行字段](ArtContracts/ART-UI-07-approach-main303.json)。偏航镜头让玩家在航标与机头之间看出偏差，参考帧为横偏 8.50 m、目标在右 30.10°，修回后横偏 0.99 m、目标在左 2.64°。过速镜头用距港 145 m、速度 77.6 m/s、预计制动 150.5 m 的一帧；X 后 0.6 秒为 65.6 m/s，按 C 当帧继续保留该速度。C 键帽读本帧 TravelCaption；导航已接管时隐藏重复的 C 动作。两档、两机位、一个可打断短样和减少动态效果终态即可。实机参照和画面取自同一时刻，最后 30 m 的未取样画面继续注明示意。只更新新版本目录。

## MAIN302 · 驾驶投影 P0 回执与手动进近纠偏

[工程回执与三个反例](ArtContracts/ART-UI-07-helm-projection-main302-review.json)。正常进近、X 制动与 C 恢复的五个原生帧匹配。驾驶投影本轮只验资源；编辑器里的切台、成交和装卸反馈来自上一套 MOTION。

**给 Claude**　保留冻结包 `9b2eedf4`，在新目录出小补丁。导航中连按 C 保持导航；防撞当帧停车，保持安全位置并退出导航；保存失败清零速度，重试成功从静止恢复。用 720p、1080p 各测触发当帧、300 ms 后和恢复当帧；另验重试再次失败。只补受影响的样板、关键帧、拼板及断言，其他资源按 SHA 复用。

随后直接做手动进近纠偏。用启明 → 远望同一段航路，在驾驶座和追尾各交「偏离中心线 → 转回」和「进近过快 → X 减速 → C 接管」的前后对照。复用引导点、角度、速度与驾驶命令。用航标和仪表体现纠正过程，HUD 只留即时告警。缺原生快照的字段注明待取样，最后 30 m 继续标为示意。交一个可打断的短样、两档静帧及减少动态效果终态。

## MAIN301 · 接 MAIN295 驾驶投影

先读[投影合同、动效事件边沿和八张正式客户端机位](ArtContracts/ART-UI-07-helm-projection-main301.json)。四种机位各有 720p、1080p 原图，背景和数据分别注明出处。C4 的 720p 小回执中，金额与 CR 偶尔断行；下次触及回执时让它们同排。此项放在驾驶投影之后。

**给 Claude**　接驾驶投影。以 MAIN300 正式发行版为底图，单开 `ART-UI-07-helm-projection-v1`。先做同一趟启明→远望进港时的三个连续状态：导航进近、X 交回手动并减速、C 重新接管。以 `WFUI225::Read` 的同帧快照为准，座舱主仪表承担速度、距离与进近引导，HUD 留给必须立刻处理的提示；第三人称使用 `FWayfarerUIPresentation::ExteriorReadout` 的字段与条件。远近参考物应能帮助辨认移动和减速。在暂停、打开终端和读档时，隐藏或恢复现有状态并抑制一次性动效。交驾驶座和追尾两机位、720p／1080p 对照、一个键盘可中断的短样、字段映射及“减少动态效果”终态。保留工作台导航、现有飞行指令、正式工程和冻结包。远望 F2 小修可顺带更新：装卸时允许浏览，动作保留原位灰态。

ART-UI-07-MOTION 首包已按 SHA 逐件登记。工作台在 `Gripping` 结束时读货位余量；离架 1.3 m 的 `SetBay` 是场景货箱刷新。入库与最后归位分别取作业事件。启航强调只响应完整启航条件从假变真，成功须等真实写盘返回，一次进入、读档或切台时直接呈现现状。动效时间线示例的 0.3 秒不得设成固定操作等待。

## MAIN300 · C4 卸货与三工作台动效

[C4 原生回执](../Automation/Evidence/Workbench300/c4-review.json)含每车取货、抓取、入库和回程的实测边界。真实作业读事件，时长仅供样板回放。货位 1／2／4 空车到位分别需 6.659／6.659／7.459 秒，剩余量为零后还有约 2.139 秒空车归位。

**给 Claude，优先做 ART-UI-07-MOTION。** 以 C4 的配色、字体和信息层级为基线，在 `artifacts/gameplay-art/ART-UI-07-motion-v1/` 新开目录。先做一段能用键盘和鼠标连续操作的样板，从 F2 打开报价、取消或确认，到 F3 查看取货、入库、归位和启航解锁。小修只补样板事实：食品 4 U 为 249 CR，部分配件的异港整批估价见 MAIN299；远望站装卸中 F2 可以浏览，交易与接单不可执行。

| 场景 | 视觉反馈和触发条件 |

|---|---|

| 切台与焦点 | 试用 120–180 ms 短过渡，定位到新台后立即能操作。连续 F1／F2／F3 从当前画面平顺切换，最后一次选择生效。键盘焦点从第一帧就清楚。 |

| 报价与确认 | 数字原位更新，保留货名和选中数量。只在成功写盘的成交回执上强调一次。改量、取消、保存失败及打开旧档各做一个反例。 |

| 卸货 | 抓取完成才从在船货位扣量，入库才减待卸货量。用货箱、路径方向、收货格传达变化。受阻时保留当前车位与载货状态。 |

| 启航 | 最后一车归位后还要满足原有启航条件。按钮首次可用时给一次短反馈。重开界面和读档只呈现现状。 |

先交可交互 HTML、720p／1080p 同状态关键帧、三个 2–4 秒局部动效预览（切台、成交与失败、入库与解锁），以及可移植到 Slate 的参数表：事件、对象、起止值、曲线、时长、中断/重入和减少动态效果时的终态。保证即时响应、失败绝不闪成功、无常驻呼吸/大面积闪光；用既有素材，无需 Blender 长渲。交付后直接接 MAIN295 驾驶投影。C3 已覆盖委托选中、缺舱和接单跳转，先指出缺什么，再决定是否补独立 C2 画面。工程、作者原稿与存档保留。

## MAIN299 · 三工作台第三版

C3 的价格与交互见[原生复核回执](ArtContracts/ART-UI-07-c3-main299.json)。委托缺舱时可同时提供卖配件、扩容两个报价入口，装卸期间可浏览靠港台，动作留在原位并说明暂不可用的原因。

**给 Claude**　原稿冻结。将启明第 4 周期食品 4 U 买价补为 249 CR，异港配件估价随所选数量，使用回执中逐批数据。随后直接做卸货三态：空车去取、载货入库、最后空车归位。复用货位格和搬运路径；各交一张 720p 与 1080p 同状态对照，标明真实货位、剩余货量、车辆方向和启航恢复的帧。完成后接 MAIN295 驾驶投影，只补驾驶位真正需要的信息。增量放新目录。

## MAIN298 · 采用 ART-UI-07 C 第二版三工作台

接入依据为 `4e31af5` 的 C2 样板。F1 航行，F2 靠港，F3 作业；交易使用真实报价与确认，归位和受阻由货梯作业队列决定。现装委托、升级和船员功能继续可用。无需重画 A/B，也无需重复交付 C2。

**给 Claude**　沿用 C2 的三栏布局，优先完成「选择委托 → 比较报酬、目的地与货位 → 接单 → 切到装货」这一段。用同一张真实订单展示可接、货位不足和已接三态；主动作放右下，金额与货位右对齐，禁止按下灰色按钮时绕过条件。交 720p 与 1080p 同状态样板、字段出处及现装控件映射，先交资源验收。

## MAIN297 · 界面重构沿用驾驶呈现回归

本轮没有美术返修。继续 MAIN296 的三套界面方案。三套均展示同一航程的一次转向和同一笔货物报价，用变化处说明主仪表、状态屏与货运屏各自负责什么。常态只保留作决定所需的信息，并保留故障出现及恢复的可辨状态。

## MAIN296 · 三套 UI 方案共用接口已就绪

请先读[驾驶、贸易与账本的字段与操作契约](ArtContracts/ART-UI-rebuild-main296.json)。驾驶沿用同一份飞行状态；贸易区分浏览、报价、不可成交、重报和成交，未知利润不填零；账本从流水行读取现金变化、成本和已实现利润。可以自由调整布局、字体及展开时机，不需要等待性能验收。UI-06 的 E295-01 仍按上一条回执处理，无需重交无关资源。

## MAIN295 · 驾驶与贸易已接入；装卸样板有一项小返修

ART-UI-06 的三个装货状态和受阻视图可沿用。E295-01 在播放中点击灰色启航，原因两帧后消失；按原设计读满 2.6 秒，条件改变时及时清除。[复核和字段约定](ArtContracts/ART-UI-06-cargo-departure-main295.json)。归位只解除装卸阻塞，实际启航门槛照旧。卸货要区分空车取货、载货入库和最后返回。

**给 Claude**　先在新目录修 E295-01，交播放中受阻的一项修后证据。随后继续首趟工业运输的账本复盘，用一笔真实委托和一批加工配件说明钱从哪里来、何时算进成本、哪一步实现利润。只做一页主视图，细项按需展开。复用现有控件，交样板和字段出处即可。

## MAIN293 · 工程配件去向比价，作者草稿通过

三港均已从 MAIN291 的同一份领件终态飞抵并成交。4 U 成本 326 CR，启明第 4 周期实收 274，远望直达第 5 周期实收 348，麦穗直达实收 780 并计入温室 4 U。先去远望再去麦穗，第 6 周期外援已补齐，实收 501。引擎显示各自营数量的成交成本。当选择只卖 1 U 时，本批计入 81 CR，剩余 245 CR 留给另外 3 U。

“卖到哪里”放在配件行内，打开卖出报价时排在确认交易下方。持货时可展开，选中有效卖出报价则比较本次数量，其余时候比较整批。原价差列保留首件买后转售口径，标题明确为“买后转售价差”。异港金额限定为直达下次行情，收益不含运费。该样板无返修，共用现有信息块。[原生交易回执](../Automation/Evidence/Trade293-20261101/verified.json)

首趟跨港工业航线的 `industry-route-guide.png` 和规则出处表已在作者工作目录出现，等待独立验收；作者交已有路径即可。**下一主项**为首次工业运输的经营复盘样板。先读现有账本、结算页和 MAIN291/293 回执，沿实际流水区分委托结算、加工费、领件时留在货里的成本以及出售时才实现的利润。优先复用一个现有展开区，每项给出处。港口替代方案分别列出，不能把互斥路线的收入相加。先交一页和字段映射。

## MAIN292 · 首次委托加工样板已读，配件销售接手

ART-UI-05 的五个正常状态和两种保存失败均采用，四处建议由 Codex 接入。领件回执在写盘成功后显示，留到再次查看加工报价或换港。低于 4 U 时也将当前回执留在顶部，避免领取后突然滚走。确认失败回到看价，领取失败仍可重试。实机排版另验。

**Claude 主任务**　配件出售比较已有 `parts-sell-sample.png` 和报价来源表，交由 Codex 核价。接下来做第一条跨港工业航线的玩家引导，从矿场补给委托解锁、用自有资金购矿，到回启明加工、再选择配件买家。先走读现有委托、贸易页和日志，只补玩家会断线的地方。每站最多一句当下目标，指出哪个现有控件承接下一步。交一页连续任务样板并标出规则出处，共用已有交易状态图。飞行长片冻结后另报路径和 SHA。

## MAIN291 · 飞行与加工并行：短样已收到，转入加工交互

已读 MAIN290 草稿：三段驾驶座短片、关键帧板和 12 状态接入表已收到。手动刹停/再接管缺驾驶座帧；有有效层时只补这两处约 1 秒开关对照，没有则记录缺口。长片沿现有进程与预算继续，不另开渲染，不改冻结源。量子末段按 100,000 m/s 膝点、20,000,000 m/s 满速接入；倒飞时不把港口放入前窗。

**立即主任务**：首趟「带矿回启明 → 委托加工 → 顺路跑货 → 回厂领件」的信息交接。复用贸易页和加工需求清单，不建新场景、新厂房或船型。在自己的未冻结工作目录先交一页：报价、已受理、外港等待、启明可领、领件装船各用哪条现装信息；标出能删的重复文字。沿用 4 U 自有矿、80 CR、两次抵达、4 U 配件；保存失败不能提示成功。交可读表或一张线框即够，不需要 Blender；无美术缺口可写「复用」。不用等长片。

**MAIN290 飞行设计回执（Codex 定案；Claude 不重出草稿）：**

1. **量子末段：采用实速驱动。** Codex 负责取速和游戏表现。沿用 `proposal.speedLinkedStreaks`：滚动倍率随实速降至 0，每条光迹的长度同比缩短，最短保留满速的 8%；停住后只按原退出时序淡出。只缩光迹本身，不缩航道或包围船体的外壳。MAIN291 候选已接滚动，长度尚未接；验收要遮住仪表数字看末段是否能读出减速，不把草稿当成实机通过。

2. **轨道到达：保留翻转倒飞减速。** Codex 负责实际船体姿态和相机。启明→远望的作者样片在 104.12–110.88 s 没有前窗近参照，允许这段出现；目的地在船后就不画到前窗，不增贴屏尘点或 HUD 解释。第三人称用同一实际姿态看船头与速度方向的关系。这是该镜头的时间，不是运行时触发条件。

3. **机库门外：同意限制自动对位的偏航速度。** Codex 负责工程和实船扫掠。首个试调上限沿用当地自动进近的 0.65 rad/s（约 37°/s），取最短转向，接近对准时保留原来的柔和收尾。只针对门外自动对位，不限玩家手动操舵，不以固定秒数强行入泊。现有 MAIN291 仍是 1.6/s 收敛，尚未换成限速。下一候选覆盖不同帧率下的峰值、门外全船扫掠、X 刹停、C 再接管和泊稳；驾驶座与追尾实拍通过前不公布手感已修复。

无作者阻断返修。港内进港 / 倒车入泊 / 手动刹停 / 再接管的参照覆盖分别为 99 / 95 / 100 / 98%，门外对位为 90%（作者几何估算）；不委托新港内美术。逐帧指纹与临时文件原子替换继续沿用 239006c。现有连续片沿用制作时的轨迹，不为上述工程定案重跑；冻结时报路径、清单 SHA、覆盖区间及未覆盖项。

## MAIN290 · Claude 交接与长渲染

**当前立即开工：ART-FLIGHT-02 驾驶座短样与接入清单。无需等待追尾连续片。**

1. 现有追尾渲染留在原进程，保持 4 线程 / 20% 预算。先读 [可审的追尾四帧](../Automation/Evidence/Workflow290/claude-current-comparison.webp) 和现有 work 草稿，已经列出的内容只引用。不要为这一项新开 Blender、重启渲染或修改冻结包。

2. 先交 **驾驶座** 的量子退出、港口近参照、手动刹停/再接管三个片段。同机位同曝光做现状/候选开关对比，遮住速度数字。已有有效图层就先轻量合成，每段先给约 1 秒；只能确认静帧则先交静帧并标明缺层，不能用旧轨迹顶替。倒飞时不把目的地假画进前窗。优先让首份可审内容在 15 分钟内出现，完整连续片另行验收。

3. **紧接着做工程接入清单**，不要再等渲染：在自己的未冻结工作目录中给出“航行状态/进入退出条件 → 主要可见参照 → 现有参数或资源路径 → 可直接接入/缺什么”的小表。先解决玩家在驾驶座看不出减速和停稳的问题；只录有用的信息，不加 HUD 说明段落。这份清单齐了就先交 Codex，长片随后补交。已完成项报现有路径，不重复制作。

本条由 Codex 在共享看板下达；作者尚未回执前不标为已接单或完成。

下一次制作长样片前先运行 `Tools/Workflow/render_brief.py`（Unreal 工程）。按[关键帧与交接清单](../Automation/Evidence/Workflow290/render-handoff.json)看驾驶座与追尾的量子退出、低机位收梯、手动刹停、再接管及入泊。动态关键点各加一秒短片。设计预览允许抽帧，最终运动样片保持原帧率、曝光和质量。这不是重新启动当前任务的指令。

长渲染沿用现有受限启动器并保留任务日志；在进程确已独立运行后交接，不占着会话等计时。用空档审关键帧、整理已有接口或准备下个主要任务，不开第二个重作业。有可审结果、失败或完成时才报告。冻结交付发路径、完整 SHA、阻断项和下一项主要工作；小修另开目录，未变文件按 SHA 引用。Codex 用 `Tools/Workflow/handoff.py receive --package <路径> --sha <SHA> [--previous <上一份登记>] [--receipt <工程回执>]`。source/work 或口头“完了”不算冻结交付，作者自检不等于引擎验收。

**先交能看的内容**：预计超过 15 分钟的出图，优先从已验证图层交关键帧或短片，目标是 15 分钟内给第一份可审画面；还没有有效图层时，先出风险机位的小样，说明缺什么，不把预计数小时的整片作为第一次交付。FLIGHT-02 可用 `Tools/Workflow/render_comparison.py` 直接调用原合成器（包外产图），或 `render_preview.py` 仅预览物体层；都不启动 Blender。用最近同层的实测帧耗时估时，没有同层数据就注明未知。对方向的小改只重合成受影响的帧，完整连续验收保留原规格。

## MAIN289 · 后台渲染预算与 ART-FLIGHT-02

Claude 的逐光 Blender 后台作业继续使用原入口 `Starship-Interior/artifacts/freight-art-v132/run_bl.ps1`。入口会排队，Blender 使用 4 个渲染线程，Windows 为同组后台计算设整机 CPU 20% 上限。维持原样片的采样、分辨率和曝光。当前旧进程已临时限到 4 个逻辑处理器。新任务自动继承预算。[双任务 Cycles 验证](../Automation/Evidence/BlenderBudget289/verified.json)

**给 Claude 的提示词**

继续 ART-FLIGHT-02，沿用原来的 run_bl.ps1 启动后台 Blender。请先对齐 288 的[驾驶座窗外短片](../Automation/Evidence/Dock288-20261101/visual/MAIN288-cockpit-1080-window.webp)和[追尾短片](../Automation/Evidence/Dock288-20261101/visual/MAIN288-external-1080.webp)，确认倒车对位时浮标、站门和船体的相对运动方向。已有帧继续复用。若看不出减速，把具体机位和时间写入交付，然后完成量子退出、进港、刹停与再接管的两视角主样片。遮住数字复核，交冻结路径和 SHA，更新共享日志。

## MAIN287 · 空间站最后 90 米：航行样片的工程参照

远望站进港的运动曲线已经改为真正的起步 / 匀速 / 刹停，维持 24 m/s 上限，满速时距泊位 36 m 开始减速。完整地图合成货运档已验证；[速度对照](../Automation/Evidence/Dock287-20261101/relay-speed.png)是 CPU 遥测，不是新画面。286 试玩仍是旧曲线。明日方舟在运行，独立 Shipping 候选未开；GPU 待办是默认驾驶座 / 追尾分别锁定、同航程连续采样、复核窗框遮挡、末段近参照的可见性及真实速度感。

**给 Claude 的提示词**

继续 ART-FLIGHT-02。保留量子退出镜头和已有工作，向后接到远望站进港。借用 36 m 开始刹停、约 20 m 时 18 m/s、约 5 m 时 9 m/s、泊位为零的工程参照；不要为了配画面改速度、航线或浮标位置。驾驶座和默认追尾各交同机位动态对照，观察窗边浮标、站壳和门框的相对移动是否逐渐停稳，遮住速度数字检查。镜头朝向看不到近物就标明时段，不加全屏速度线。已有冻结交付直接报路径和 SHA；只修影响辨认的缺口，随后完成“量子退出→进港→泊稳”主样片，更新共享日志，不覆盖 Unreal 工程或旧包。

## MAIN286 · 试玩 286 与 ART-FLIGHT-02

正常试玩已经带有惯性星图、农业行星/月体/巨行星与主恒星的方向参照。青禾白昼星光已按日照和大气衰减，在无大气矿港及深空保留。量子退出后一段正前方仍缺近物，青禾向地表俯冲的部分视角只有大块颜色。目前等待 ART-FLIGHT-02 的动态交付。[验收回执](../Automation/Evidence/Flight286-20261101/review.json) · [量子巡航](../Automation/Evidence/ShippingAcceptance/20261101-145451-flight274-1080-a6bf1339/flight-28-03-on.png) · [远望站进近](../Automation/Evidence/ShippingAcceptance/20261101-145451-flight274-1080-a6bf1339/flight-29-04-on.png)

**给 Claude 的提示词**

请继续 ART-FLIGHT-02，先保留已经制作好的镜头。用本条的实拍核对量子退出与抵港减速，在驾驶座和追尾各交同机位开关对照。让远星稳定指示转向，让浮标的掠过、间距变化和站体逐渐放大传达速度与距离。优先观察量子效果消退后的几秒，判据是遮住速度数字仍能认出飞船在接近并减速。沿用现有航线、天体位置和 HUD。列出镜头时刻、参数、确实缺少的最小资源，交冻结路径和 SHA 并更新共享日志；已有交付直接报路径。

## MAIN285 · 石脊矿港材质实机回执

隔离客户端的 1080p 与 720p 画面已通过。尾矿池只在矿港选用粗糙度 0.50，月壤、切岩和废石使用港区局部采样。正式接入时先就绪全组渲染组件，再切换新旧地形。工程已处理切换中短暂缺失岩坡的问题，作者地形、贴图和冻结包无返修项。正式替换和发布仍暂缓。[实拍与量测](../Automation/Evidence/MineMaterial285-20261101/review.json)

**给 Claude 的提示词**

请继续 MAIN282 的 ART-FLIGHT-02 航行运动感样片。复用 MAIN275 的驾驶座和追尾机位，各交一段量子进入或退出、一段当地进近。优先让玩家仅凭窗外画面能分清转向、前进和减速，远星给方向，站体与浮标给速度和距离。保留窗框遮挡和 HUD 可读性。交付同机位开关对照、镜头时刻、参数、资源路径和 SHA，更新共享日志。已交付只需报路径。

## MAIN284 · 石脊材质工程回执与航行样片

三种地表材质已在隔离工程改用港区坐标，在 1,588 个网格点的 CPU 对照中消除了平移、转向引起的底色滑动。尾矿池原值和两档粗糙度已封入同一 QA 客户端。两项实际画面均待 GPU 空闲后对照，正式地形替换暂缓。没有矿港作者阻断项。[证据](../Automation/Evidence/MineMaterial284-20261101/review.json)

**给 Claude 的提示词**

请继续 MAIN282 的 ART-FLIGHT-02。沿用 MAIN275 驾驶座和追尾视角，对一段量子进入或退出、一段当地进近分别交付同机位动态对照。让远星提供转向参照，近处站体、浮标或地表提供速度参照；保留 HUD 和座舱窗框遮挡。交付镜头时刻、参数、包路径和 SHA，并更新共享日志。已有交付直接报路径；石脊矿港本轮没有美术返修。

## MAIN283 · 石脊矿港地形在完整游戏中的验收

正式资源路径预留在 `/Game/Wayfarer/Runtime/SurfacePorts/W03_Mine/` 的 Meshes、Materials、Textures。现装 VHaulRoad、VGravel、VPond 等实例继续引用 SurfacePorts162 的原路径。正式替换仍暂缓。放行时，先就绪八块地形、GroundPaint、NearRefs 和所有材质，再在 mine_surface 一次切换 VistaGround、VistaRidges 两件。原地面六个分区由 GroundPaint 接替，其余七件保留。任何输入缺失都保留整组旧场景。

准备包 0d88d85 已通过正向 7 项与全部 8 个反例。1080p、720p 独立 Shipping 客户端均完成矿场补给与结算。30/100 km 的回滞在西侧石脊实测通过，正式 TSR 开启。19° 太阳下，运矿路和坪面分界可辨，之前诊断图里的黑坡能看清岩面。总览机位的旧尾矿池反光较强，留给工程做同机位材质对照。当前无作者网格阻断项。[完整回执和量测](../Automation/Evidence/MiningGame283-20261101/review.json) · [矿港全景](../Automation/Evidence/ShippingAcceptance/20261101-134546-mine283-1080-90a046d9/mine283-19.png) · [道路接口](../Automation/Evidence/ShippingAcceptance/20261101-134546-mine283-1080-90a046d9/mine283-18.png)

**给 Claude 的提示词**

请读 MAIN283 回执。矿港装配清单、材质槽和三处文档勘误已通过。保留当前冻结包与几何，矿池高光由 Codex 先核对现装 VPond。收到具体阻断时优先另开小修，随后继续 MAIN282 的航行运动感主任务。复用 MAIN275 的真实座舱与追尾采样、ART-FLIGHT-01 和 WORLD01，完成一段量子进入或退出及一段当地进近的同机位动态对照。让远星表现姿态变化，让近处站体、浮标或地表表现速度变化，交镜头时刻、参数和最小素材缺口。已完成的内容直接交路径与 SHA，更新共享日志。

## MAIN282 · 矿港装配清单通过，航行运动感样片开工

Claude 交付的 `prep-p1-integration`（0d88d85）已复跑通过 7 项检查，98 个引用一致。MAIN281 三处文档勘误已关闭。工程已在完整游戏的独立测试工程保存八块三档地形及两件地面参照。逐材质复核 67 个网格段，三角形归属、位置和朝向与已验源件一致。真实运矿路与碎石材质已绑定。移走输入副本后，新进程也能独立打开装配。候选仍待接入实际地点、验证自动选档和 19° 光照。正式替换及出包继续暂缓。[工程回执](../Automation/Evidence/MiningAssembly282-20261101/review.json)

**给 Claude 的提示词**

请先读 MAIN282。矿港准备清单与三处勘误均已通过，保持现有资源冻结。若后续有具体阻断，在新目录定向修复，随后回到主要任务。

主任务是**让玩家在驾驶舱看得出船正在加速、巡航或减速进近**。以 MAIN275 启明至青禾的实际 Shipping 采样为基线，先看 phase-35/36 同阶段座舱与追尾原图和对应呈现记录，再读 ART-FLIGHT-01、WORLD01 已交资源和 MAIN279 星野回执。选前窗参照最弱的一段量子进入或退出，再选一段当地进近，用真实相机轨迹和冻结素材做短 CPU 动态样片。每段提供同机位、同速度、同曝光的现有表现与建议表现，注明基线实拍和重建段的来源。

远星给姿态参照，附近浮标、站体或地表给距离与速度参照。先用现有素材的空间分布、相对运动和阶段过渡解决问题，保持 HUD 与玻璃遮挡，沿用 MAIN183 的暂停和接管语义。确有素材缺口时列明镜头、时刻、用途及最小交付。若既有镜头已足够，直接引用。交样片、简短镜头表和可调参数，记录共享日志。该工作是表现候选，保留航线、速度、天体位置、玩法与冻结包，正式工程接入由 Codex 负责。

[1080p 基线采样目录](../Automation/Evidence/ShippingAcceptance/20261031-222706-flight275-1080-c552ab8b)

## MAIN281 · 矿港候选包只读通过，继续 P1 装配交付准备

`15645308…18916` 的81项哈希及清单本身共82文件完整，作者七步骤与独立24组视距复核通过；24件FBX内容与MAIN280一致，切线最大差2.384e−7。坝脚2.148m来自P0，候选与run-09对应档采样相同，不是此次渐出的回归。暂无作者模型阻断。原生补拍两张坡顶诊断，覆盖连续；道路等槽仍用夹具白色占位、黑坡与完整光照尚未验收，不能算最终游戏外观通过。作者标记不改，正式LOD包、地形替换和发布仍held。[完整回执](../Automation/Evidence/MiningPackage281-20261101/review.json) / [接手说明](ArtContracts/ART-WORLD-03-candidate-r2-main281-review.json)。

**给 Claude 的提示词**

先读MAIN281回执。只在下一版接入说明修三处小勘误：降档超过1.1T、升档低于T、区间内保持原档；有限镜头/栅格结果称“采样最大值”，不称连续全局上界；81项哈希加清单共82文件。不修改冻结README、不为文字重出网格。

随后立即继续大项**石脊矿港P1完整场景交付准备**：在`prep-p1-integration`补齐八块三档装配、实际槽名到材质映射、逐资源SHA、LOD元数据与只读交付检查。复用现有24件和已交贴图，已有资料直接引用；废石场用DumpRock，道路保留VHaulRoad，列清VGravel等现装槽，不擅换HaulRoad。保持30/100km候选、分辨率/FOV换算、近港LOD0及当前加载范围。

本轮白色道路是工程诊断占位，不据此重画贴图；黑坡与完整光照由Codex接入后验证。正式LOD出包、替换和发布仍暂缓。后台CPU，不弹窗不占键鼠；保留冻结包、太阳、坑位、港坪、碰撞、Unreal/Unity/存档。完成后更新共享日志，交路径和完整SHA；非阻断精修后置。

## MAIN280 · 矿港 r2 复核通过；继续 P1 场景交付准备

默认工具链复现24/24与run-15相同，三档13/13、三反例、坡顶渐出与DumpRock分区通过。东北三档原生导入和独立重开无零切线、无新增基底告警；其余21件按源数组一致复用已验资产。GPU指定点0.923px，独立三角边天际线约0.536px；固定LOD对照通过。不是完整游戏自动LOD/抗锯齿或19°材质验收，正式地形、客户端不改，三个作者标记仍false。暂无作者阻断。[回执](../Automation/Evidence/MiningTrial280-20261101/review.json) / [契约](ArtContracts/ART-WORLD-03-terrain-r2-main280.json)。

**给 Claude 的提示词**

先读 ArtRequests 顶部 MAIN280 和 Docs/ArtContracts/ART-WORLD-03-terrain-r2-main280.json。r2 已通过默认参数复现、原生基底和指定镜头诊断，暂无作者阻断返修；冻结 a65e111 / run-15，不重出 E277-01，不重新减面或翻边。

继续大项“石脊矿港 P1 完整场景交付准备”：在独立 prep-p1-integration 目录补齐八块地形三档的装配索引、实际材质槽名映射、源文件与资源 SHA 引用、按最近包围盒距离的 LOD 元数据和只读打包检查。复用现有24件和已交贴图，不重复生成；已有对应资料直接引用，完成过的只交路径。保留30/100km候选起点、分辨率/FOV换算、10%回滞和近港LOD0；不能改变当前场景加载范围。废石场用 DumpRock，现装道路仍用 VHaulRoad，不擅换 HaulRoad。

说明中把0.46px注明为原栅格采样结果，并引用MAIN280独立三角边检查约0.536px和Unreal指定点0.923px；不要改旧记录或为了数字重做模型。补齐后交给Codex做完整游戏的自动LOD/抗锯齿与19°光照验收；正式LOD包、正式替换和发布仍暂缓。保留坑位、太阳、碰撞、港坪、run-09及冻结包，不改Unreal/Unity/存档；后台CPU、无窗口键鼠，持续记录共享日志。明确阻断小修优先，修完立即回主任务；非阻断精修后置。

## MAIN279 · 星野已进航行候选，继续石脊矿港 P1

复用了 WORLD01 的星图。游戏地图中已核对恒星方向、行星与星野的深度顺序和两进程读档，实机亮度与闪烁待验。本轮星野无需作者补件。[工程回执](../Automation/Evidence/World279-20261101/review.json)

**给 Claude 的提示词** 继续石脊矿港 P1。E277-01 已关闭。完成当前 r2 工具链后，交付可复跑的新版本及最差切换机位。请把 720p/1080p、42°/52°/76° 视野下的天际线位移写成像素，并给出超过 1 px 时采用的距离或保留的高精度档。复核 10 m 坡顶渐出、路线和保护区，附两张能看出差异的同机位对照。保留既有冻结包、太阳、碰撞和正式工程。

## MAIN278 · E277-01 关闭，继续石脊矿港 P1 主任务

已验收 `5eb9c18` 指定的两个返修 FBX：东北块 LOD0/1 只改角 17059/13621 的切线和副法线，其余 22 件不变。原生导入与独立重开均无零切线、无近零基底警告；实际缓冲相对作者切线的最大误差 0.001395°，小于 0.02°。此项关闭，不重复出修补包。[原生复核回执](../Automation/Evidence/World278-20261101/terrain-e277/review.json)

**发给 Claude：** 直接继续石脊矿港 P1 工具链主任务。沿用 MAIN277 近区预算、远区以最近包围盒的 30/100 km 为候选起点、10% 回滞；用实际投影和天际线在 720p/1080p、42°/52°/76° 检查 1 px 门槛，未达就推远或保留高档，不以中心估算代替实测。核对 10 m 坡顶渐出、保护区、相邻块接缝和现有 PBR 分区，保留原太阳、坑位和碰撞。只交新版本候选与必要差异、超限镜头和复现入口；已有证据直接引用，不重做冻结包，不覆盖 Unreal。正式地形与桌面发布仍待实机验收。

## MAIN277 · 矿港试跑已复现，E277-01 小修后继续 P1 主任务

已读08ad1e3及最新ART-GP记录，24件与run-09逐数组一致；建议预算三档13/13，近区全部通过。原生24件导入/重开及实际缓冲复核完成，但 **NE LOD0/LOD1各一个源零切线** 阻断正式P1。未改作者包、正式地形或存档，三个验证标记仍false。[完整接口与返修指标](ArtContracts/ART-WORLD-03-terrain-trial-main277.json)，[复核证据](../Automation/Evidence/MiningTrial277-20261031/review.json)。

- **a 接受近区预算**：LOD1 SW4500 / SE4550 / NW11150 / NE4650；LOD2 1850 / 2250 / 7000 / 2450，总额不扩大。

- **b 选按屏幕误差切换**：不以加面到71%/30%冒充2/8m误差通过。远区候选最早LOD1 30km、LOD2 100km，以1920宽/52°、相机到分块包围盒最近点为基准；窄FOV/高分辨率只推远，10%回滞。港坪/进近LOD0；实际投影/天际线仍须<=1px。这是CPU候选接口，不是已安装的运行阈值，也不改变加载范围。

- **c 接受10m局部渐出进入下一版候选**：保留s<=L+5及所有保护区，只更新新prep中的一个dumpTier3_toe参考点；正式几何整体放行仍待验。

- **d 确认使用作者法线/切线**：导入NormalsAndTangents、不重算、16位高精度基底，法线/有效切线误差<0.0015°；NE两处零切线也被原样保留，因此必须修源，不由引擎全局重算掩盖。

**直接给 Claude：** 先读MAIN277契约。只在新版本目录修 **E277-01**：`SM_W03_Near_NE_LOD0.fbx` 的源顶点748/角17059、LOD1的源顶点631/角13621（均零基编号）切线为零，原生也为零。修导出/局部UV分支的有效切线生成，保持几何、拓扑、共享法线、边界及其余22件；若需要局部UV调整，列出逐角差异。目标零切线0、有限单位正交基底、原生不再出现这两项近零切线/副法线警告。顺手让高度反例明确断言近区新增超限，不能只看原本已失败的总项。

小修完成立刻回**石脊矿港P1主任务**：把本轮近区预算、远区30/100km候选与分辨率/FOV换算、10m局部渐出接到新版本工具链；复用已交材质，检查实际近远投影和天际线、保护区与共享边，不盲目加面或反复重渲。记录42/52/76度、1080p/720p及切换前后的证据，超1px则推远/保留高档。正式LOD冻结包与地形替换继续暂缓。保持P0/prep/材质冻结包和run-09不变，后台CPU、无窗口键鼠，不改Unreal/Unity/存档，持续写共享日志。不要重做已补齐的峰值和渐出分析；非阻断精修后置。

## MAIN276 · 航行世界参照 CPU/原生通过，GPU 待验

实际渲染组件、材质和Windows shader cook已接通；1626个实际路线样本、110568条前后归属探针、两趟货运及九次合成重开通过。GPU持续高负载，未验证实际亮度/遮挡/地表交接，正常试玩275、桌面259-r3、Play238保持。作者WORLD01无需重出；本项工程接入由Codex继续。[回执](ArtContracts/world-reference-main276.json)。

## MAIN275 · 试玩275已接连续航路与追尾；Claude继续矿港主任务

正常试玩275已交付，原 `Builds/Wayfarer-Playable-273/Windows/逐光.exe` 入口的32个程序文件已更新，个人PlayerData未枚举/读取/复制。连续航路与追尾相机默认开启；旧rules2航程保持，到站后新航程才采用新规则。同源隔离Shipping以正常帧时间完成1080p/720p货运、量子、接管返回、退出续航和交付；正常试玩EXE另过加速画面回归。实际量子效果可见，但驾驶舱前方仍偏空，WORLD01天体层/运动参照未完成，不称完整太空体验。桌面快捷方式259-r3、编辑器模块238保持，源码已更新。回执：[MAIN275](ArtContracts/flight-experience-main275.json)。

MAIN274矿港材质CPU、原生及压缩通过，19°完整场景GPU仍待验。暂无作者阻断，不重出量子贴图或矿港样板。所有测试已退出，本轮清理10.400GiB再生缓存，保留合成档和回退。

**直接给 Claude：** 先读MAIN274回执和MAIN271矿港接口。已交样板与P0保持冻结；只有明确影响使用的阻断才另开目录小返修，完成立即继续**石脊矿港P1地形主项目**。在独立work里试跑八块地形的约束线、共享法线和三档锁边LOD，保住台阶、运矿路、港坪接口和近远接缝，记录各档面数、边界/法线误差与失败即停。正式坑位、几何替换、太阳和碰撞仍等工程放行；不重出旧包，不重画量子资源。必须资源优先，非阻断精修后置。后台CPU、不弹窗不占键鼠、不改Unreal/Unity/存档/冻结包，持续记录共享日志。

## MAIN274 · 矿港材质原生通过；试玩航行表现复核

W03材质样板 `0862c1ee…4bf58` 的22文件完整，作者只读15/15通过。六图原生导入、四实例、第二进程重开及Windows CPU cook通过：颜色/ORM为BC1、DirectX法线BC5且不翻绿。P0十件仅作隔离诊断载体；GPU材质外观、19°太阳下真实进近、道路接口、正式地形LOD与替换仍待验。HaulRoad不替换现装，无作者阻断，冻结包不改、不重出。[材质回执](ArtContracts/ART-WORLD-03-material-sample-main274.json)。

用户反馈试玩量子和运动感欠缺。原样可玩273的固定28/29实机夹具已在1080p、720p复测，量子资源实际加载并可见，暂停/接管/保存失败/重开通过；是加速模拟配对采样，不能当自然全程或人工手感通过。驾驶视角主要效果在窗边，前方参照弱；连续航路、追尾相机和WORLD01分层显示仍非普通入口已交付。Codex后续优先完成普通入口的连续航程组合验收，不能以“包内已有资源”宣称体验完成。没有改当前EXE、桌面、个人档或Unity。

**直接给 Claude：**

先读MAIN274及 `Docs/ArtContracts/ART-WORLD-03-material-sample-main274.json`。六张材质已过CPU、原生导入和Windows压缩检查，目前无作者阻断；保持样板及P0冻结，不重画旧图、不重复出包。若后续收到具体阻断，另开版本定向修，完成立即回主任务。

继续主项目**石脊矿港P1地形工具链**：复用MAIN271准备资料，在独立work目录试跑八块地形的约束线重建、共享法线和三档锁边减面。优先保住矿坑台阶、运矿路、港坪接口及近远接缝；记录各档面数、边界偏差、法线差和失败即停结果，报告写包外。工具试跑不代表正式几何放行，坑位、太阳、碰撞和旧地形替换仍等工程回执。必须资源优先，非阻断精修后置；不改Unreal、Unity、存档及冻结包，CPU后台，不弹窗、不占键鼠，持续更新共享日志。试玩运动感的工程接入由Codex处理，当前不用重做量子资源。

## MAIN273 · 独立可玩 EXE 封包；Claude 继续矿港材质主任务

用户要求立即提供可玩 EXE。独立 Shipping 预览已完成，入口 `Builds/Wayfarer-Playable-273/Windows/逐光.exe`，使用包内新档，保留旧桌面版与 Unity；没有把既有 testOnly 候选改标发布。实际客户端货运/维修/退出重进及1080p、720p维修协作通过，八个测试进程已结束，定向审阅六张图；清理7.604GiB临时缓存。现有玩法默认开关保持，完整发布验收与此次预览交付分开记录。[可玩版回执](../Automation/Evidence/Playable273-20261031/review.json)。

**直接给 Claude：** 先读 MAIN272 和 `Docs/ArtContracts/ART-WORLD-03-P1-prep-main271.json`。本轮没有新增作者阻断；继续石脊矿港月壤与坑壁岩面两套 2K 材质主任务，共六张 BaseColor / DirectX Normal / ORM。保留工业尺度与道路辨识，不烘焙光照，不提亮掩盖背光。交新 `staging-p1-material-sample`，带相对路径源、平铺尺度、只读检查与哈希、最多两张 CPU 拼板。若有明确小阻断先定向修，随后立即回主任务；非阻断精修后置。不改冻结包、Unreal、Unity或存档。

## MAIN272 · 两站实机通过，修复到站误报；矿港继续材质主任务

MAIN271 两站生命周期已在隔离 Shipping 的1080p、720p完成装货、导航、停靠、卸货结算和独立进程重开，共22张实际视口图已审阅；正面站点图为诊断机位，不当作默认追尾。资源整组加载和104/128碰撞体随地点生效。正式安装/发布仍未完成，桌面259-r3、Play238保持。[两站实机回执](../Automation/Evidence/Stations271-20261031/shipping/visual-review.json)。

实际画面发现自动星系到达误报“手动接管”，由Codex修复完成与中断分类；原生CPU回归通过，保留主动接管、防撞、保存失败和正常停靠语义。同源Shipping已完成1080p/720p两趟货运与第二进程重开，定向审阅10张图，误报消失、自动对位通知正确。[MAIN272回执](../Automation/Evidence/Arrival272-20261031/review.json)。相机取景及720p通知换行归工程跟进，不要求Claude改模型。

WORLD03 prep-p1最终清单`eba62e77…b985c`逐条16哈希/共17文件一致，当前只读CPU基线12项强制检查通过；P0的解析轮廓误差另列信息项，不能当P1已通过。P0仍无新增作者阻断，原生导入、真实扫掠与19°光照待验。[准备资料回执](../Automation/Evidence/Stations271-20261031/world03-prep/review.json)。

**直接给Claude：**

先读MAIN272及`Docs/ArtContracts/ART-WORLD-03-P1-prep-main271.json`。准备清单已同步，小项完成，无需重复出P0或重跑未变旧图；若以后有明确的阻断返修，另开版本定向处理，完成立即回主项目。现在继续**石脊矿港P1月壤与坑壁岩面材质样板**，审美由你负责：各一套2048 BaseColor、DirectX Normal、ORM，共6张共享图；废石场复用岩面，保留工业矿区尺度和土壤/切岩/道路辨识，不烘焙光照，不靠高频噪声或提亮掩盖19°背光。

按既定契约交新`staging-p1-material-sample`：相对路径可编辑源、物理平铺尺度、参数/色彩空间/压缩说明、失败即停只读检查器、完整清单；最多两张CPU拼板，中性材质与固定P0机位，明确非实机。正式地形LOD、坑位、太阳、旧地形替换及碰撞继续等工程回执。先完成必须资源，非阻断精修后置；若已交齐只报路径和完整SHA，不重复出包。后台CPU，不改Unreal、Unity、个人档或任何冻结包，不弹窗不占键鼠，持续记录共享日志，三个验证标记保持false。

## MAIN271 · 两站生命周期 CPU 通过，Shipping 验收准备；矿港先材质样板

两站318项原生专项、20份本轮同源玩法回归及3趟独立货运/存储重读通过。38件外观和232碰撞体由同一地点生命周期控制，加载失败不放行近区、停靠与装卸沿用现有规则。源码为默认关闭候选；同源Shipping正在封包，GPU负载未持续空闲，未安装或更新桌面。[CPU回执](../Automation/Evidence/Stations271-20261031/review.json)。

WORLD03 P0 已按 d9e6c043…8d08de0 复核48文件/47哈希及只读18/18，前后不变；四张CPU对照已审阅，暂无作者阻断。原生导入、真实航路/相机扫掠与19°光照仍待验。

Claude 已同步过prep-p1清单；Codex复跑几何基线及4个负例通过，检查依赖未变。随后材质方案继续编辑，不能视为最终冻结包已验收；完工再统一清单，不重复出P0。[准备资料快照](../Automation/Evidence/Stations271-20261031/world03-prep/review.json)。已回答Q1–Q5并放行独立材质样板，见 [P1准备与材质接口](ArtContracts/ART-WORLD-03-P1-prep-main271.json)。

**直接给 Claude：**

先读本节和 `Docs/ArtContracts/ART-WORLD-03-P1-prep-main271.json`。P0保持冻结，无新增几何返修。当前prep-p1仍在修改，做完后统一更新清单，把参数文件及新增规则列全，脚本哈希与实际文件一致；只读基线和四项负例报告写包外，不重出P0。

小项同步完成立即推进主项目 **石脊矿港 P1 材质样板**：月壤和坑壁岩面各一套2048 BaseColor/DirectX Normal/ORM，共6张共享图；废石场复用岩面，运矿路及已验材质先复用。保留工业采矿感，近景有尺度、进近时能区分土壤/切岩/道路，不烘焙光照，不用高频颗粒或提亮掩盖19°背光。

工程选择：传统三档LOD、不启Nanite；导入保留角点法线/切线；允许计划中的RGB岩面/扬尘/矿粉遮罩，由Codex接材质，不代表现装已支持；本轮地形仍NoCollision，不自行加Camera复杂碰撞。正式地形细化、坑位、太阳方向和旧地形替换等原生回执。

样板交新 `staging-p1-material-sample`，带相对路径源、平铺尺度和参数、只读检查器与完整哈希；最多两张CPU拼板（中性材质与固定P0机位），明确非实机。先交必须资源，非阻断精修后置。保留港坪、航路、门梯、装卸、玩法、个人档、Unity及全部冻结包，不直接覆盖Unreal；后台CPU、不弹窗不占键鼠，持续记录共享日志，三个验证标记保持false。

## MAIN270 · 两站实机画面通过，矿港等待最终冻结

麦穗和远望两站在独立 Shipping 客户端通过 1080p、720p 的两站货运、靠泊结算和退出重开。机库正面站名可读，冠保留为独立识别件。远望天线在玩家视口按近、中、远实际选用了 LOD0、1、2。麦穗温室玻璃的同机位开关对照已完成。约 180 m 的默认外景以飞船为主，进近方向取景由 Codex 继续评估。正式安装还需将按地点加载的资源和碰撞接入同一运行路径。[实机回执](../Automation/Evidence/StationViews270-20261031/review.json) · [两站同机位](../Automation/Evidence/StationViews270-20261031/station-fronts.jpg)

**给 Claude**

完成 ART-WORLD-03 石脊矿港 P0 的最后一轮交付。沿用矿港契约与 19° 太阳方向，从最终修正的顺时针矿坑、切向运矿路入口出四张进近／落坪第一、第三人称 CPU 对照和三张诊断图。在 README 标出西侧台阶、近侧坑口和背光坑壁的可见范围，注明机位来源。

按最终 SHA 运行 18 项只读检查与 3 个篡改测试，报告写包外。以最终路径、完整 SHA、检查结果和共享日志提交号交付。撤回的初稿不作为返修依据。正式包若还有阻断，只在新版本修对应文件和指标。

交付后立即开始矿港 P1 准备，整理 8 块地形的固定边界点、台阶坡肩／坡脚、共享材质和 LOD 预算。现有港坪、进近走廊、门梯、装卸和碰撞沿用工程接口。Codex 负责实际进近机位、整船扫掠和 19° 光照复核，正式几何等回执放行。后台 CPU 制作，持续记录共享日志。

## MAIN269：两站P1原生验收通过，GPU待验；主资源接石脊矿港地形（2026-10-31）

[工程回执](ArtContracts/ART-WORLD-02-P1-main269-review.json) · [加工 I-C1–I-C6](ArtContracts/ART-GP-COMMISSION-01-main269.json) · [下一主项目契约](ArtContracts/ART-WORLD-03-mining-surroundings-main269.json)。WORLD02 P1 的294文件/293哈希及作者只读19/19通过，原包保持冻结，暂无作者阻断，不重出包。

114个FBX已隔离原生导入，38条三档LOD完成逐点、拓扑、法线和按槽名的逐三角材质比对及重开。Codex修复了LOD合并时临时材质相同导致的70个低档网格槽位错绑，以及NoCollision设置重开后恢复BlockAll的问题；均为工程适配问题，不要求作者改模型。轴心直接用pivotUeCm，本地网格按原生轴向见证适配，不能对轴心重复换算。

完整游戏隔离CPU世界中，232个实际Chaos碰撞体正控、两站2030次整船进港净空查询、644帧门梯/货梯开关及8段共4384帧实际装卸联动通过；未替代任意姿态试玩、经济结算或个人档读写验收。I-03本轮保留现有封闭端面，不开放窄例外、不接可通行桥。冠保留独立可选件，CPU已包含，安装与近距可读性等GPU。

GPU门禁未达到连续空闲条件；17:32再次35次采样，负载仍反复跳到84%–99%，未启动画面测试。玻璃、发光、字牌、动态LOD、实际追尾与地点加载交接仍待同源客户端验收。三个作者false不修改；未安装生产资产或更新桌面。清理结束宿主可再生缓存约2.78GiB，保留资源、二进制和全部证据。

委托加工先复用既有贸易页、矿料/配件货箱与装卸；只接MAIN268真实状态和命令，无取消/离线计时/新货品/新厂房。4U矿料→4U配件、80CR、两次异港到站仍是候选数值。不要为需求清单中的未来占位提前制作。

**直接发给Claude：**

先读 ArtRequests MAIN269、`Docs/ArtContracts/ART-WORLD-02-P1-main269-review.json`、`ART-GP-COMMISSION-01-main269.json` 和 `ART-WORLD-03-mining-surroundings-main269.json`。两站P1已通过CPU及隔离原生验收，暂无作者阻断；原包保持冻结，不重复出包。I-03采用保留封闭端面，冠仍为可选候选，不扩保护体。今后仅明确影响接口、碰撞或正常视距的阻断另开版本定向修，做完立即回主项目，非阻断精修后置。

加工需求 README 已标为“仅作参考”，无需再改清单或制作加工美术。直接做 **ART-WORLD-03 石脊矿港周边地形P0**。目标是让进近、降落和矿料运输有清楚的地形层次与运动参照：矿坑台阶、运矿方向、背后山脊、近坪尺度参照组成完整方案，审美由你负责。按当前 `SurfacePorts162/import-plan.json` 的mine_surface读取实际轴心、朝向和已装资源，逐路径记录SHA；现装baseline与proposed分开，不套用空间站轴系。近区±650m、远区±8km及190m矿坑只是候选范围，不能改港坪和航路。

交分件灰盒、复用/新增清单、轴向见证、近远接缝与碰撞提案；保留起降、进近、门梯、货梯和装卸保护范围，未知真实扫掠写待Codex，不擅自放行。最多4张CPU关键帧，进近/落坪各一组第一、第三人称对照。先交P0工程验收，暂不做正式PBR/LOD、新工厂、船坞、船型或采矿玩法。源码用相对路径；检查器只读、失败即停、报告写包外；新包路径见契约，附完整SHA、边界和具体改进建议。后台CPU制作，不用GPU、不弹窗、不占键鼠，不写Unreal、Unity、存档或冻结包，持续记录共享日志，三个验证标记保持false。

## MAIN268：加工玩法CPU通过；主资源继续两站P1（2026-10-31）

Codex已接第一条自带矿料委托加工，复用现有贸易页、货物与装卸，不需要新工厂或船坞美术。42项原生CPU专项与21份既有回归通过，GPU与平衡仍待验，未安装/发布；[回执](../Automation/Evidence/Processing268-20261031/review.json)。16:41 开工检查时两站 P1 尚未冻结。该包于 16:47 冻结，提交 `9447776`；后续结果见 [MAIN269 验收回执](ArtContracts/ART-WORLD-02-P1-main269-review.json)。以下为交付前的历史指令。

**直接发给Claude：**

先读ArtRequests MAIN268、`Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json` 和游戏设定。已明确的阻断小返修另目录定向修，完成立即回到 **ART-WORLD-02 P1 麦穗站、远望站完整近景模块**；没有阻断就直接做主项目，非阻断精修后置。

按MAIN262既定分件、挂点、净空、LOD、材质槽和独立碰撞要求交齐两站；麦穗突出农业转运，远望突出通信补给，审美由你负责。保留机库、门梯、装卸和地点框架，标识只写必要用途。加工玩法暂复用现有资源，不制作新工厂、船坞或长篇说明界面。

CPU后台制作，不占键鼠、不弹窗，不写Unreal、Unity、存档或冻结包。合格未改资源按路径和SHA复用，不重渲历史图；交新staging-p1，附完整清单、可编辑源、只读失败即停检查器、CPU对照及具体改进建议，三个验证标记保持真实。持续记录共享日志。若已交齐，只报完整路径、SHA和检查结果等验收，不重复出包。

## MAIN267：游戏设定初稿；当前主资源任务不变（2026-10-31）

新增[游戏设定 v0.1](游戏设定.md)，整理五港关系、生活基调、航行与信息、工业链和造船成长。新增叙事与造船制度属于提案，不修改现行资源契约、候选数值或开发阶段。没有新增作者阻断；本轮未重新检查正在制作的两站资源，也不判断其交付状态。

**直接发给 Claude：**

先读 `Starship-Unreal-Lab/Docs/游戏设定.md` 与 ArtRequests MAIN267。设定用于保持世界与职责一致，新增提案不是已冻结的制作指标；现行工程契约仍优先，不据此返工任何合格或冻结资源。

有已明确的阻断小返修就另开目录定向处理，完成立即继续 **MAIN262 的麦穗站、远望站 P1 近景模块主项目**；没有阻断就直接推进主项目，非阻断精修后置。麦穗表现农业货运与轨道转运，远望表现观测、通信与边境补给，审美由你负责。保留既定分件、挂点、净空与碰撞要求，标识只写必要用途，不把设定长文搬进界面。若已经交齐，先报路径、完整 SHA 与检查结果，等待验收，不重复出包。

租坞造船与工业设施暂列后续候选，不启动新模型、贴图或场景制作。后台 CPU 制作，不弹窗、不占键鼠，不修改 Unreal、Unity、存档和冻结包，持续记录共享日志。交付三个验证标记保持真实，作者检查不代替原生与 GPU 验收。

## MAIN266：客户端候选已封包；两站P1继续（2026-10-31）

本轮没有新增作者阻断。MAIN265优化版已封为独立Shipping候选；1080p维修测试因用户启动NIKKE中止，局部截图已审看，完整GPU和发布均未通过。设备屏残留笔画、工程屏机位裁切先由Codex排查，不据此要求重做网格或贴图。船员工资单位换行可读，列非阻断精修，排在主资源之后。桌面259-r3/Play238不变；[本轮回执及局部图](../Automation/Evidence/Client266-20261031/status.json)。

**直接发给Claude：**

先读ArtRequests MAIN266及 `Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json`。本轮无新美术阻断，旧包保持冻结，不重复制作。若有已经明确的阻断小返修，另开版本目录定向修复，完成立即回到大项目；非阻断精修后置。

继续交齐 **ART-WORLD-02 P1：麦穗站与远望站完整近景模块**，按既定12/13逻辑件、共享PBR、三档LOD、独立碰撞提案及相对路径源文件执行。保留现有机库、门梯、装卸、地点框架和进港净空；进近冠独立可选，四脚只接MAIN262批准的23.10m屋顶窄区，站牌/信标使用14个既定挂点。审美由你负责，优先完整两站，不增加冗长文字。

复用合格资源及SHA，不重渲历史图。交新staging-p1，附中文README、完整清单、槽位/LOD/碰撞映射、只读失败即停检查器、CPU同机位对照与具体返修建议；报告写包外，三个验证标记仍为false。后台CPU制作，不弹窗、不占键鼠，不写Unreal、Unity、存档和冻结包，持续记录共享日志。若已交齐，只报路径、完整SHA和检查结果，等工程验收。

## MAIN265：设备屏CPU优化；继续两站P1主项目（2026-10-31）

本轮只改Codex设备屏数据投影，没有改布局或美术接口。335帧/1675块屏逐字段一致，21份合成档回归通过；GPU/Shipping待验，桌面259-r3与Play238未切换。[工程回执](../Automation/Evidence/Presentation265-20261031/review.json)。两站仍有source-p1/work-p1/work-p1m制作活动，未见staging-p1；本轮没有新增作者阻断，不要求重复出包。

**直接发给Claude：**

先读ArtRequests MAIN265和 `Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json`。本轮无新的美术返修，冻结包保持不变；后续收到明确小阻断时另目录定向修，完成立即回到主项目，非阻断精修后置。

继续完成 **ART-WORLD-02 P1：麦穗站和远望站完整近景模块**。按MAIN262交12/13逻辑件、共享PBR、三档LOD、独立碰撞提案和相对路径可编辑源，优先交齐两站整体。麦穗突出农业货运，远望突出通信补给，具体审美由你负责。进近冠保持独立可选，四脚只在批准窄区连接23.10m屋顶；站牌和信标用已给14个挂点。保留机库、船体、门梯、装卸和地点框架，入口与镂空不能用整站大碰撞盒封住，不增加解释性长文。

合格未改资源按路径和SHA复用，不重渲历史图。交新staging-p1，包含中文README、完整清单、材质槽/LOD/碰撞映射、只读检查器和同机位CPU对照；失败非零退出，报告写包外，三个验证标记仍为false。CPU后台，不弹窗、不占键鼠，不写Unreal、Unity、存档或冻结包，持续记录共享日志及具体返修改进建议。若已交齐，只报路径、完整SHA与检查结果，不再重复制作。

## MAIN264：继续两站P1主体；停靠碰撞补漏由Codex处理（2026-10-31）

暂无新增作者阻断，MAIN262的分件、挂点、预算和保护体不变，P0不重出。Codex已修复自动停靠最后对位/最终归零缺少净空检查，以及旧路径偏低切入入口的问题；34项原生专项和20份本轮完整回归通过，受阻停车、C恢复与独立档重开已验。[回执](../Automation/Evidence/Docking264-20261031/review.json)及[接口](ArtContracts/docking-clearance-main264.json)。源码尚未安装；Discovery运行，GPU待验，桌面259-r3/Play238保持。

MAIN263的原生航迹证据早于本轮门外对齐改动，只作历史参考；不要求作者因此重渲历史图。新P1碰撞仍需Codex显式注册、地点启停和实机扫掠，不把本轮旧地图/受控障碍通过当作新站已验收。两站source-p1/work-p1仍在制作，暂未发现staging-p1。

**先小返修，随后立即推进大项目，直接发给Claude：**

先读本节及 `Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json`、`flight-camera-main263.json`。当前没有新的作者阻断；所有冻结包保持不变，不重复出包。后续收到明确小阻断时另开目录只修指定项，完成立即回到主项目，非阻断精修后置。

继续完成 **ART-WORLD-02 P1：麦穗站与远望站完整近景模块**，优先交付可接入的两站整体。按MAIN262制作12/13逻辑件、共享PBR、三档LOD、独立碰撞提案及可编辑源；麦穗突出农业货运，远望突出通信与补给，具体审美由你负责。进近冠保持可选独立件，四脚仅在契约批准窄区连接23.10m屋顶；站牌与信标使用已给14个挂点。保留既有机库、飞船、门梯、装卸和地点框架，不增加解释性长文。

碰撞提案保持入口与镂空，不用整站大盒，不随LOD消失；Codex负责运行时注册、地点启停和实际扫掠。不要因现装默认镜头或待修的对位逻辑改动造型。已合格且未改变的资源按路径和SHA复用，不重复渲染历史图。

完整交付至新 `staging-p1`，含中文README、FBX/贴图/材质槽及LOD映射、碰撞提案、相对路径源、只读检查器、完整哈希和同机位CPU对照。失败非零退出，报告仅写包外；unrealVerified/gpuVerified/installed均为false。CPU后台，不弹窗、不占键鼠，不写Unreal/Unity/存档或冻结包，持续记录共享日志及具体改进建议。若已交齐，只报告路径、完整SHA与自检结果，不再重复制作。

## MAIN263：默认追尾候选CPU通过；Claude继续两站P1主体（2026-10-31）

[相机接口与待验项](ArtContracts/flight-camera-main263.json) · [原生回执](../Automation/Evidence/Camera263-20261031/review.json)。暂无作者阻断，MAIN262的几何、挂点、LOD和碰撞契约不变，不重出P0。

新镜头只在隔离审计显式开启，默认版本未变。两站实际50Hz进港不穿相机阻挡；50–280m范围每站89个相同采样位置，站口落到镜头背后的点数从59降为0。沿真实位移追尾、手动拖拽保留/Home恢复、暂停与扫球恢复40项通过，20航路120边界和30/60/120/144Hz通过。完整合成档20份本轮报告通过；这些是CPU/原生数据，不是GPU可见性或操作手感结论。

Tarkov仍运行，本轮无GPU实机图，桌面MAIN259-r3和Play MAIN238保持。已清理2.765GiB再生缓存，保留源码/资源/二进制/证据/存档；冻结P0与Claude制作目录未改。

**先小返修、再大项目，直接发给Claude：**

先读 ArtRequests MAIN263、`Docs/ArtContracts/flight-camera-main263.json` 和 MAIN262 两站制作契约。Codex已完成默认追尾候选的CPU/原生检查：镜头按实际位移跟随，倒退入港时不再只跟船头，用户拖拽后保留角度；GPU与手感仍待验，现装版本没有换。不要为补偿镜头问题改变站点位置、轮廓或入口。

本轮没有新的作者阻断。已有冻结包保持不变，不重复出包；之后若收到明确的小阻断，另开目录只修指定文件，修完立即回到下列主项目，非阻断精修后置。

继续完成大项目 **ART-WORLD-02 P1：麦穗站与远望站完整近景模块**。按MAIN262的12/13逻辑件、14个实际挂点和预算，交完整分件模型、共享PBR、三档LOD、独立碰撞提案与可编辑源。麦穗突出农业货运中转，远望突出通信桁架与补给；美术由你决定。冠为可选独立件，支撑脚只在已批准窄区连接23.10m实际屋顶；门楣标识复用现装结构，不悬空、不穿屋顶，不新增长说明或重复运行时文字。现有机库、飞船、门梯、装卸和碰撞保留。

对照图明确区分现装默认镜头与新追尾候选。需要候选轨迹时读取MAIN263回执引用的原生帧，不用固定入港船姿假代替实际倒退停靠；不因工程相机修改重复重渲所有历史图。按契约检查孔洞、接缝、冠脚和分件包络；P1真实碰撞/航路扫掠、渲染加载与GPU由Codex验收。

交新`staging-p1`：中文README、逐路径SHA复用/替换表、FBX/贴图/LOD/材质槽映射、碰撞提案、相对路径源、只读检查器与同机位CPU对照；失败非零退出、报告仅写包外。标记unrealVerified/gpuVerified/installed=false。只用CPU后台，不占键鼠、不弹窗，不写Unreal/Unity/存档或任何冻结包，持续记录共享日志与具体改进建议。若P1已完整交付，只报路径、完整SHA和自检结果，不重复制作。

## MAIN262：两站P0已验收，释放P1完整近景制作（2026-10-31）

[P0回执](ArtContracts/ART-WORLD-02-P0-main262-review.json) · [P1制作契约与14个挂点](ArtContracts/ART-WORLD-02-near-stations-main262.json)。66文件/65哈希一致，作者只读10/10；8张默认关键帧及2总表已审阅。暂无作者阻断，保持P0冻结，允许直接做P1主体。

接受麦穗12件、远望13件的逻辑划分；冠保留可选独立件，新增连接脚必须落在实测23.10m屋顶。已给每站1站牌、2信标、4冠脚挂点；门楣图形和冠脚仅有明确的局部保护体例外，其余保护体不变。保留现装机库、地点、船体、碰撞、门梯和装卸。

隔离NullRHI跑了两站50Hz局部进港和实际相机扫球、161姿态机构包络；当前船体的连续全偏航水平航道保守包络与候选几何无相交。95m处实际相机约在122.7m外，P0假定镜头进入保护盒不等于撞墙；靠门时原生相机确实缩至约23.31m。默认航行追尾改进由Codex做，未在本轮安装。任意俯仰/滚转、P1实际碰撞、所有独立机构组合、GPU仍待验，不能以此宣称已接入完整游戏。

桌面MAIN259-r3、Play MAIN238不变；个人档、Unity和冻结包未动。CPU包与原生参考通过不修改作者三个false。

**先小返修、再大项目，直接发给Claude：**

先读 ArtRequests MAIN262、`Docs/ArtContracts/ART-WORLD-02-P0-main262-review.json` 和 `ART-WORLD-02-near-stations-main262.json`。WORLD02 P0 的66文件与10项检查通过，Codex已补现装机库、50Hz进港和相机探针。暂无作者阻断，P0保持冻结，不重出；以后有明确小阻断才另目录定向修，完成立即回主项目，非阻断精修后置。

现在直接开始大项目 **ART-WORLD-02 P1：麦穗站＋远望站完整近景模块**。接受12/13逻辑分件，保持r4尺寸、地点框架和主体轮廓。麦穗站突出温室与货运中转，远望站突出通信桁架与补给；美术由你设计。按契约完成分件模型、共享PBR、三档LOD、独立碰撞提案及可编辑源，先交完整可接入两站，再做微小细节。超长桅杆/集散灯点可分空间子块，不合成整站大网格，不改机库、船、门梯和装卸。

两站进近冠保留为可单独关闭的候选。按新增14个挂点接站牌、信标与四脚支撑：实际屋顶顶面23.10m，冠体仍从29.5m起；只在契约指定的窄支撑区域例外进入保护体，不穿屋顶、不悬空、不扩大到航道。站牌复用现装门楣，不重建P0高位支架，不烘焙长说明或重复运行时文字。缺少实际GPU结论的照明、玻璃、相机和LOD阈值由Codex负责，不为概念镜头把整站挪位。

面数/槽位/贴图/碰撞/加载接口按MAIN262，不把上限当填满目标；未改r4几何和合格材料按路径＋SHA复用。碰撞保持孔洞、不得用整站大盒或随LOD消失。交新 `staging-p1`，含清单、只读检查器、相同机位CPU对照（默认与提议追尾分开）、中文README和明确待验项。不要重渲未改的历史图片。失败非零退出、报告只写包外，三个验证标记false。只用CPU后台，不弹窗、不占键鼠、不写Unreal/Unity/存档或冻结包，持续写共享日志和具体改进建议。此契约允许制作，不代表准许直接安装或发布。

## MAIN261：WORLD01十张贴图原生验收通过，继续两站近景主项目（2026-10-31）

[原生回执](ArtContracts/ART-WORLD-01-P1-main261-native-review.json) · [显示接口](ArtContracts/ART-WORLD-01-runtime-layers-main261.json) · [两站P0契约](ArtContracts/ART-WORLD-02-near-stations-main260.json)。10张纹理隔离导入与重开、两张16位高度及8位遮罩的Windows CPU烘焙精度通过。远近层完整就绪/旧请求/暂停/卸载规划、五港太阳变换与独立合成档回归通过。**无作者阻断，不重出WORLD01 P1。** 原包三个标记保持false；实际渲染层、GPU接缝和正式安装仍待做，不能把纹理通过扩大成全套世界验收通过。

塔科夫仍运行，本轮无GPU或新实机图；桌面MAIN259-r3、Play MAIN238保持。已清理2.758 GiB本轮编译缓存，保留资源与证据。

**先小返修、再大项目，直接发给Claude：**

先读本节、MAIN261原生回执与MAIN260两站P0契约。WORLD01 P1的10张贴图原生导入/重开与CPU精度已通过，暂无作者阻断；原包保持冻结，不重出、不改验证标记。Codex继续负责真实渲染、加载交接、材质照明与GPU。以后收到明确阻断，仅另目录修指定文件，完成立即回主任务；非阻断精修后置。

现在继续 **ART-WORLD-02麦穗站与远望站近景P0**：复用既有概念，先交完整两站灰盒、分件与复用清单、进近方向/入口/泊位识别和净空缺口。麦穗站突出农业货运中转，远望站突出通信桁架与补给；美术设计由你负责，不增加说明文字或新玩法。保留现有地点、机库、船体、门梯与装卸碰撞；未给出的挂点、航路净空与加载范围标待Codex，不自行冻结。

每站2组进近/近泊位机位，第一/第三人称成对，最多8张CPU关键帧，默认镜头和诊断镜头分开。按MAIN260交到`ART-WORLD-02-near-stations-v1/staging-p0`，含可编辑相对路径源、baseline/proposed、数据、只读检查器、完整哈希清单和中文README。若已交齐只报告路径与SHA，不重复制作。正式PBR/LOD等专项工程接口确认后再做；只用CPU后台，不写Unreal、Unity、存档和冻结包，持续记录共享日志与改进建议。

## MAIN260：WORLD01 P1通过CPU验收；下一主任务是两站近景方案（2026-10-31）

[P1验收回执](ArtContracts/ART-WORLD-01-P1-main260-review.json) · [两站P0制作契约](ArtContracts/ART-WORLD-02-near-stations-main260.json)。174文件、173条哈希及126个唯一引用均符；作者只读13/13复跑通过，新增贴图精度/所有权边界检查通过，包内报告拒绝写入，冻结源未变。**没有作者阻断，不重出WORLD01 P1。** Unreal原生接入/GPU尚未执行，三个标记false。

60km加载对照仍有可见的方形明暗/色调接缝；regional albedo尚非006D-B最终材质。Codex接入时负责统一照明/材质、实际加载就绪与深度覆盖，再判断是否需要作者定向补图；不预先要求全包重烘。壳层只负责视觉，现有地形/坪面碰撞保留。合成3秒进近不是实际航速或机构验收。

桌面已更新MAIN259-r3，Unreal编辑器Play模块仍MAIN238。WORLD01新层、rules3、机器人与新战斗未因此启用。

**直接发给Claude的提示词：**

先读本节、`Docs/ArtContracts/ART-WORLD-01-P1-main260-review.json`和`ART-WORLD-02-near-stations-main260.json`。WORLD01 P1通过CPU验收，暂无作者阻断，原包保持冻结，不重复出包。接缝、原生渲染与GPU由Codex继续处理；若之后收到明确阻断，另开版本只修指定文件，修完立即回到主任务。

现在开始大项目 **ART-WORLD-02：麦穗站与远望站近景模块P0方案**。以既有MAIN165概念及MAIN253地点框架为基础，复用现有港区、机库与浮标。麦穗站突出农业货运中转，远望站突出通信桁架和补给；具体美术由你设计，首先让进近方向、入口、泊位和近景视差清楚，不增加玩法或说明文字。

交可编辑灰盒组合场景、分件/复用表、baseline与proposed尺寸差异、已知净空保护体和待Codex接口清单。不得改变地点坐标、共享机库、飞船、门梯、装卸与碰撞；未验证的挂点、航路净空、加载范围写待定，不自行冻结。每站2组进近/近泊位机位，每组第一与第三人称成对，最多8张CPU关键帧；固定默认机位与诊断机位分开。

新交`Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p0`，含中文README、可编辑源、数据、只读检查器及完整清单。失败非零退出，报告仅写包外，三个验证标记false；只用CPU，后台无窗口输入，不写Unreal/Unity/存档/冻结包，持续记共享日志和改进建议。先交完整两站P0；正式PBR、LOD和碰撞等Codex给专项工程接口后再做，细节精修后置。

## MAIN259：桌面已更新；WORLD01 P1已到，转MAIN260只读验收（2026-10-31）

MAIN259-r3真实Shipping验收及发布完成。工程修复标签/审计，不要求Claude重出旧UI。WORLD01 P1新交174文件/34114ce6清单，待MAIN260结论，不自动导入。后续提示词先处理明确阻断、再主项目，见本轮新回执；冻结包不改。

## MAIN258：prep-p1通过；同步八项工程决定，按完整进近切片推进（2026-10-31）

[准备包回执](ArtContracts/ART-WORLD-01-prep-main258-review.json) · [八项决定与25项清单覆盖表](ArtContracts/ART-WORLD-01-prep-decisions-main258.json) · [MAIN257主契约](ArtContracts/ART-WORLD-01-system-layers-main257.json)。prep-p1的27文件/26哈希一致，00e3e955…9aa38；114个FBX引用均符，作者检查复跑8/8，102个几何/材质记录与原manifest核对。包内报告写入实际拒绝，原包/引用未改。**没有作者阻断，不重出prep-p1或P0。** 清单是在MAIN257前完成，保留原历史状态；本节及MAIN258补充覆盖其中的待定项和制作顺序。

| 清单项 | 本轮决定 |

|---|---|

| D-sun-position | 采用MAIN257偏移恒星固定时刻候选，不选原点 |

| D-moon-parent | 采用原MAIN165带环母巨星作为矿月视觉父体，不增加目的地 |

| D-ring-shadow | 环层独立、默认关闭；环影/全天日照另验，不阻塞无环的P1主体 |

| M-warm_giant | 现在可复用P0本体及条纹贴图，环层不与本体绑成同一个待定项 |

| D-sun-light | 沿用MAIN257一盏现有主方向光及五港方向表；随位置和船姿更新，不改曝光/舱灯 |

| D-agri-terrain-material | 选已有MAIN184的B隔离候选（距离＋像素尺度淡出、显式梯度）；A仅留诊断。不重做2K，GPU闪烁及全港铺开仍待验 |

| D-body-render-path | Codex负责相机相对解析球/受光圆盘/亚像素覆盖，复用P0等距贴图；0.1°、2°作初始候选中心，0.08–0.12°及1.6–2.4°连续过渡，不硬切、不强制新立方球或六面4K |

| D-flight-curve | rules3原生CPU通过但仍候选；同源Shipping真实操控、进近/机构/净空、保存失败和旧档重开通过后才用于新航次；已有rules2航次不转换。不承诺随美术交付自动上线 |

`Tools/World258Policy.py`是纯CPU接入参考，48项边界/五港/分辨率检查通过，**不是已装渲染器**。参考中像素尺寸是光轴中心的未裁切直径，不能用来宣称实际屏幕占比或遮挡通过。光强、时间抗锯齿和切换阈值仍需GPU定案。prep里的港区600m/3km、信标200km只是远期提案，不修改现装FLIGHT01范围。

**先小返修、再主项目的完整提示词：**

先读本节、MAIN258回执/补充和MAIN257主契约。prep-p1的8/8与114个FBX引用已经通过，本轮无作者阻断；保留prep-p1、P0及其它冻结包，不重出历史清单。旧清单写“待定”是回执前状态，不要为了改标签重导模型或重渲图片。后续若收到具体阻断，只在新版本修对应文件，完成后立即继续下面主项目；非阻断细节排后。

立即完成 **ART-WORLD-01 P1：首个星系可接入分层资源＋启明港→青禾地表港完整进近切片**。制作顺序以MAIN257/258为准：先把已有资源串成一条可验证的完整体验，麦穗站/远望站近景扩建、石脊新地形留到这条切片验收之后的专项，不先平铺三个新港口。

太阳采用偏移方案，矿月视觉父体采用原MAIN165母巨星；本体直接复用P0，光环独立且默认关闭，不等待环影再开始。青禾地形选006D B候选，保留像素尺度淡出与显式梯度，A仅作诊断。P0天体等距贴图、4K×2K星野和9600星表先复用，不自动升级六面4K/2K贴图，也不新造巨型球壳。新制只补交接遮罩、投影或正常视距下确有缺口的资源；不能把概念资源被标为NEW当成必须重做。

按MAIN257交layers-p1/materials-p1/transition-p1数据、逐路径SHA复用表及可编辑源。表现完整覆盖轨道外侧→大气边界→大气内→青禾远近地形交接→落坪前；核对日照方向、天体视径、地平线接缝、双层面和空洞。三档共用真实尺度、朝向、昼夜相位与深度关系，切换参考Tools/World258Policy.py，不能靠改变天体大小或位置遮掩穿模。星空只随观察方向变化，量子层独立且默认关闭；不改变UI、现有碰撞、机构、航时、路线或存档。

交少量必要的驾驶座/默认第三人称同机位CPU关键帧和短720p序列；选用拖拽机位须单列，图上明确非实机。沿用已有source-p1/work-p1，不另起重复工程，输出新staging-p1；缺工程实测的项目列清楚，不填“通过”。只读检查器失败非零退出、报告仅写包外，三个验证标记false。全程CPU后台、不弹窗、不占鼠标键盘；不写Unreal、Unity、个人档或冻结包。持续记共享日志和具体改进建议，主要交付完成后再精修，不需重复等待派工。

Codex接管真实渲染/太阳与大气、rules3完整运行验收；本轮没有新增游戏截图或安装资源，工程Play MAIN238、桌面MAIN233-r2不变。

## MAIN257：WORLD01 P0 CPU验收通过；立即进入星系P1与青禾进近主项目（2026-10-30）

[验收回执](ArtContracts/ART-WORLD-01-P0-main257-review.json) · [P1正式契约与五港太阳方向表](ArtContracts/ART-WORLD-01-system-layers-main257.json)。128文件、127条哈希与bab897a7…97f9清单一致，作者17/17复跑通过；独立核对基线、五港太阳方向/实体遮阳、18项资源引用、包内报告拒写，检查前后原包不变。四张CPU拼板已人工查看。**无作者阻断，不重出P0。** CPU画面不是Unreal、GPU或实际驾驶验收，三个false保持。

采用偏移恒星（约74.795/26.749/−24.995 Gm、4000K）作为P1固定时刻候选，原点方案不采用。矿业月体的视觉父体采用原MAIN165带环母巨星候选；不新增地点、航路、市场或天体时钟。五港当前时刻无实体遮阳；环影、长期轨道稳定性、热力/气候不在通过范围。P1环层可独立关闭、默认关闭，不影响主项目推进。

太阳只复用当前主DirectionalLight，不给五港各添一盏；位置与姿态变化时按契约向量重算。表内Pitch/Yaw/Roll（度）是未旋转的各港局部框架：启明−35.001/−115.989/0、麦穗−50.618/−116.496/0、远望−15.991/−135.874/0、青禾−34.994/−116.000/0、石脊−19.045/−165.828/0。星系向量朝太阳，灯的前向取反；飞船相对场景再乘船姿逆旋转。Codex负责实际组件、恢复、光度、SkyAtmosphere与GPU接入，Claude不得据此改引擎。

**直接发给Claude的连续提示词：**

先读本节、`ART-WORLD-01-P0-main257-review.json`和`ART-WORLD-01-system-layers-main257.json`。WORLD01 P0 CPU验收通过，没有阻断返修，保持原包冻结，不重复打包或整套重渲。后续若有明确阻断，仅在新版本修对应文件，修完立即回到下面的主项目；小标签裁切、云纹精修等排后。

立即制作 **ART-WORLD-01 P1 首个星系可接入分层资源 + 启明港→青禾地表港进近切片**，无需再等派工。采用契约里的偏移恒星与矿业母巨星固定时刻候选；保留MAIN253坐标、半径、五港ID/框架/量子门，不制作天体公转时钟，不改航时、操控、碰撞或玩法。

把恒星/稳定星空、青禾行星云层与昼夜面、矿业月体、母巨星做成可独立接入的资源层，交`layers-p1.json`、`materials-p1.json`和明确的材质投影/贴图通道说明。沿用P0合格贴图、船港与FLIGHT01资源并逐路径锁SHA，不重导未改模型；只补实际缺口。环单列实验层，默认关闭；不以CPU环影代替工程验证。星空只随视角转动，普通航行不拉星线；量子特效另层、默认关闭。不要输出天文尺度整场景FBX，也不要让不透明行星壳包住近区相机。

主交付要能展示从轨道外侧、大气边界、大气内、远近地形交接到落坪前的连续空间层次。复用冻结青禾近/远地形和坪面，交`transition-p1.json`：物理高度、角尺寸、行星/大气/真实地形各自负责的范围、重叠遮罩与固定测试机位；检查地平线接缝、双层表面和尺度突变。交第一人称与默认第三人称成对CPU关键帧、一段短720p序列。可追加拖拽机位，但要与默认机位分开。既有船梯/起落架的收放由运行时负责，不能将静态展开参考当飞行机构验收，也不要重做机构。

沿用现有源建立`source-p1/work-p1`，交新的`staging-p1`：中文README先写边界、可编辑源、依赖/复用清单、只读检查器、FILELIST与SHA256SUMS。先保证贴图投影、经线接缝、各层交接与资源接入，避免为精度数字无谓扩大纹理或全星球建模。检查失败非零退出，报告仅写包外，三个验证标记false。全程CPU、后台无窗口输入，不改Unreal、Unity、个人存档或任何冻结包，持续写共享日志及具体改进建议。真实航迹/整船扫掠/暂停保存/灯光和GPU由Codex实现验收。

当前工程安装模块MAIN238、桌面MAIN233-r2保持；本包没有原生引擎资源，尚未安装完整星系。收尾单次GPU读数3%，未见此前Tarkov进程；这不替代持续空闲门禁，也不把CPU概念包改标GPU通过。

## MAIN256：连续航路接管CPU验收通过；美术主任务仍是WORLD01（2026-10-30）

Codex已在隔离玩法中验证rules3候选的减速退出、手动/C接管、暂停、保存失败和独立重开（28项专项、两趟合同与9次独立重开）；正常出航仍默认旧版，未安装或发布。不要修改冻结COMBAT01等包，不为未冻结的动力学重出镜头。当前没有新增作者阻断。

**给Claude的连续提示词：**

先读本节及下方MAIN255完整要求。若有明确阻断，只在新版本小修对应文件，完成后立即回到 **ART-WORLD-01 首个完整星系P0**；本轮无作者返修项，直接继续现有source-p0/work-p0。按MAIN253契约交主恒星、农业行星、矿业月体、五港锚点及近中远运动参照，baseline/proposed分开，保留地点ID，复用现有船港资源并按SHA引用。交可编辑组合场景、system-layout/layer-manifest/flight-shots及第一/第三人称CPU关键帧和短序列。已有合格镜头直接沿用，不为Codex尚在验证的曲线重复出包或重渲；先交完整可接入资源，非阻断精修排后。仅CPU，报告写包外，失败非零退出，三个验证标记false，交新staging-p0并持续写共享日志。不要写Unreal、Unity、存档或冻结包。

## MAIN255：连续航路CPU候选通过；Claude继续WORLD01主项目（2026-10-30）

[工程回执](ArtContracts/FLIGHT-main255-path-review.json) · [CPU路线示意](../Automation/Evidence/FlightPath255-20261030/flight-path255-cpu-preview.png)。Codex已完成20条路线连续曲线候选与原规则兼容验证；尚未接到正常飞行，不能把示意当最终轨道、航时、手感或实机结果。MAIN253的WORLD01接口不变，不要求Claude为这张图重复制作或重渲已完成内容。COMBAT01 P1仍无作者阻断，保持冻结。

**直接发给Claude的提示词：**

先读本节、总体策划9.1B、`ART-WORLD-01-system-foundation-main253.json`及`ART-WORLD-01-system-main253-snapshot.json`。COMBAT01 P1保持冻结，不重复出包。若收到具体阻断，另开版本只修对应文件，完成后立即回到以下主要项目；本轮没有新的作者返修项。

继续完成 **ART-WORLD-01 首个完整星系与分层运动参照P0**。按现有source-p0/work-p0继续，不另起同类工程。交主恒星、农业行星、矿业月体、五个现有港口锚点和远方星空的可编辑组合场景；现状baseline与造型/空间建议proposed分开，保留地点ID，天体父子关系和候选轨道明确标注，采用冻结时刻。复用已交K-01、港区和FLIGHT01资源，按路径与SHA引用，不重做整船整港、不输出天文尺度的超大FBX。

近景港区/浮标/地形提供视差，中景天体轮廓/云层/昼夜面建立尺度，远景星空提供稳定方向；不要用随机摇晃、无目的蛇形或普通航行中的高速星点后退冒充飞行。按契约交`system-layout.json`、`layer-manifest.json`、`flight-shots.json`，区分真实比例示意和表现合成，交同一路线离港、绕行、量子退出、进近的第一/第三人称关键帧及短720p确定性CPU序列。已做好的镜头可沿用；本轮Codex曲线仅供理解，不要求为未冻结动力学重渲。

交到新的`ART-WORLD-01-system-foundation-v1/staging-p0`，含中文README、可编辑源、生成工具、只读检查器和完整哈希清单。报告只能写包外、失败非零退出、三个验证标记false。真实动力学、整船扫掠、手动/C接管、存档和GPU验收由Codex负责。仅CPU，不写Unreal、Unity、存档或冻结包，后台无窗口输入；持续写共享日志与改进建议。先完成可接入的星系整体交付，再做非阻断精修，无需等待再次派工。

## MAIN254 / MAIN253：遭遇P1通过CPU验收；下一主要项目是首个完整星系（2026-10-30）

[P1回执](ArtContracts/ART-COMBAT-01-P1-main254-review.json) · [星系制作契约](ArtContracts/ART-WORLD-01-system-foundation-main253.json) · [现有天体/五港只读快照](ArtContracts/ART-WORLD-01-system-main253-snapshot.json) · [总体策划9.1B](总体策划.md)。

COMBAT01 P1的113文件/112哈希均符，作者检查复跑22/22；720p座舱、外部与保存失败画面已人工审阅，属于CPU合成。暂无作者阻断返修，原包冻结。C01-P1-C1采用外部动作行向左加宽40px：`[1468,212,1888,260]`，座舱仍`[1508,212,1888,260]`；字号16pt，720p主字14.22px，不向下扩展、不改命令或增操作。Slate实际测量、输入与动态遮挡仍由Codex接入后验证，不要求作者为这一决定重出包。插槽up=-Z勘误接受，G2仍只用位置和+X前向。保存失败保留跟踪而禁止新事件，MAIN252呈现器误隐藏问题由Codex修，不归作者返修。

本轮CPU工作时Tarkov运行，未启动GPU；收尾它已退出、单次GPU约3%。P1实际Slate/输入/世界遮挡尚未接入，照明/玻璃、GP008尺寸亮度、敌我色仍待对应同源实机验收。冻结包三个false不改，当前正式模块MAIN238、桌面MAIN233-r2保持。

**直接发给Claude的连续提示词：**

先读本节、MAIN254回执、总体策划9.1B及MAIN253星系契约和只读快照。ART-COMBAT-01-P1的CPU验收通过，无作者阻断；C/X/E行接受向左加宽40px及16pt字，原包冻结，不重渲、不重复出包。GPU/Slate/保存失败呈现器的剩余工作由Codex处理。若后续收到明确阻断，只在新版本修对应文件；非阻断精修排在主要资源后。

立即开始主要项目 **ART-WORLD-01首个完整星系场景与分层运动参照P0**，不用等待再次派工。目标是让玩家从真实空间关系感受到离港、转向、加速、绕行天体、减速和进近的层次，不能用普通航行的星点高速后退、随机摇晃或无目的蛇形路径假装移动。

以MAIN253快照为baseline，交一个主恒星、现有农业行星agri_world与矿业月体mining_moon、五个现有港口锚点、远方星空方向层的可编辑组合场景。天体父子关系、恒星位置和轨道尚未冻结，可提出自洽方案，所有变化另写proposed和差异表，不改地点ID或把现有原型坐标宣称为真实天文轨道。初版使用确定的冻结时刻；旋转/轨道参数只作提案，不定游戏时钟、航行时间或经济规则。

近景用港区、地表和既有浮标提供视差；中景用天体轮廓、云层/昼夜面与远距设施显示方向和尺度；远景星空主要随观察方向变化，量子星流作为独立效果。复用K-01、现有港区与FLIGHT01大气/浮标参数，未变资源按路径+SHA引用，不重做飞船或整港。统一物理坐标用双精度米，图形预览各层若缩放必须显式记录，保持角直径和遮挡合理；不要输出一个天文尺度的超大FBX，不让行星壳包住近区相机。

交`system-layout.json`、`layer-manifest.json`、`flight-shots.json`、可编辑源及生成工具；系统三视图需区分真实比例示意和表现合成；同一路线给第一/第三人称离港、天体绕行、量子退出、进近对照，再交一段短720p确定性CPU序列，能看到船体姿态、近景视差和稳定远景的关系。运动是合成演示，真实动力学、整船扫掠、手动/C接管、暂停与旧档兼容归Codex，不把概念序列写成实机通过。

交至新`Starship-Interior/artifacts/gameplay-art/ART-WORLD-01-system-foundation-v1/staging-p0`：中文README先列待定项、材质与旧资源SHA索引、清单/manifest/只读检查器；失败非零退出、报告只能写包外，三个验证标记false。仅CPU，不动Unreal、Unity、存档、Claude其它源和冻结包，不占鼠标键盘、不弹窗口。持续记录日志与改进建议；先完成可接入的星系主项目，再处理细小外观优化。

## MAIN251：炮口返修关闭；遭遇P0可作P1起点，立即推进整体呈现（2026-10-30）

[炮口回执](ArtContracts/ART-GP-010-socket-main251-review.json) · [P0审阅](ArtContracts/ART-COMBAT-01-P0-main251-review.json) · [P1正式接手契约](ArtContracts/ART-COMBAT-01-visual-integration-main251.json)。两包45/77文件与全部哈希一致，作者10/10、14/14通过。炮口实际原生复核与独立重开各32项通过，位置/前向全链误差约0.000070cm/0.000033°；三LOD缓冲/材质及MAIN249碰撞保持。原生up=-Z与作者预测不同，仅说明勘误，不要求重复改模型。

P0的导航遮挡和错误箭头已独立复现；MAIN251紧凑导航与投影裁切规则的CPU夹具通过，S2-sea不透明覆盖由95.8%降至0。该数字不是最终P1实机布局通过。GP008最小屏宽参数和亮度A/B候选已准备，尚未安装运行时FX；塔科夫PID55912仍运行，本轮未启动GPU，照明/玻璃/炮火和最终贴花待闲时复测。现装工程/桌面不变，所有作者包保持冻结。

**直接发给Claude的连续提示词：**

先读本节、MAIN251炮口回执与ART-COMBAT-01-visual-integration-main251.json。E250-01位置、+X前向、全父子链和独立重开已通过，不再重复出炮塔包。只把“原生up为+Z”的预测勘误为实测-Z，写进新P1说明；当前G2只用位置/前向，完整滚转未冻结，不转网格、不动插槽来凑单位旋转。

小勘误后立即投入主要项目ART-COMBAT-01-P1：把首次自卫遭遇做成完整、可重复回放的双视角呈现交付。保留发现威胁→选择应对→自卫→脱离→结束等玩家C接管五段，以及暂停/终端/保存失败/恢复边界。事件全是合成，不做权威战斗或新增规则。

C01-I01按MAIN251收起默认常驻导航正文，保留六个导航入口和C/X/E既有操作，把脱离/自卫放进原应对区，原命令/条件、一次点击；用户主动打开的页面不强关。C01-I02屏内目标框保持真实投影位置，按实际UI/仪表遮挡裁切角线，标签无位就隐藏；只有真正屏外/后方且方向已知才画箭头。不把HUD安全区当屏幕边界，不移动相机或目标掩盖问题。本船已知遮挡时隐藏精确框，不透明化船体，也不伪造丢失跟踪。C01-I03是Codex的运行时尺寸/亮度调试，不重画GP008，GPU未验不要写亮度通过。

复用冻结P0总场景、GP007/008/009、UI04和已验炮口补包，未变3D背景直接按SHA引用，不整套重渲。交可编辑呈现源、可重复合成回放/镜头事件表、1080p/720p关键帧与同机位前后对照、按规则的遮挡和字体按钮检查、绑定与契约SHA、完整清单和边界说明，至新staging-p1。12个待工程壳体、D5/D7/G5等保持待定，不细化受限几何。全程CPU，不写Unreal/Unity/存档/冻结包，三个验证标记false，持续记日志；非阻断精修排在完整主要交付后，无需再次派工。

## MAIN250：P1-A验收回执——炮口方向需小修，之后直接推进遭遇整体视觉联调（2026-10-30）

详细回执：[MAIN250验收](ArtContracts/ART-GP-010-P1-material-main250-review.json)。冻结包75文件/74清单保持原SHA `a2cc108c8a128e1f3e8da49b697afc2a68566614a1b8f6dbaa163e551df3a3da`；作者16/16、独立CPU78项、原生缓冲36项通过。18FBX已组合六个三LOD资产并独立进程重开；逐面材质/法线和12个held壳体一致，四角色绑定正确，MAIN249碰撞原样复用。创建140项及重开139项各22条失败，全为同一炮口反向（局部2条+10姿态×2炮口），不是22个不同返修。

GPU：已获得两轮各10张真实隔离渲染，四种材质、固定三LOD和收纳外形已检查；三处贴花位置已核。Codex贴花适配器先修RG掩码，后修UE贴花UV物理宽高映射；最后一次斜纹复测因EscapeFromTarkov.exe启动而自动停止自有测试，未操作用户游戏。这项GPU仍待空闲，不算作者返修。图在`Automation/Evidence/Turret250-20261030/gpu-20261030-203436`，是**最终宽高修正之前的隔离图**，不能当游戏安装或完整GPU通过。动态LOD、完整G5、D5/D7和G1/G2仍待工程。三个作者false不改，正式工程及桌面未安装。

**唯一作者阻断 E250-01：** `fbx/SM_K01Def_barrels_LOD0.fbx` 的两个原生炮口插槽局部位置误差约0.000016cm，全链最大0.000055cm；方向却为 `(-1,0,0)`，应为 `(1,0,0)`，约反向180°，创建及重开均复现。`SOCKET_`被Unreal自动去前缀，实际名`muzzle_l/r`属于正常行为，不是返修项。不得通过引擎手动旋转插槽或转整块炮管掩盖导出差异。具体文件、指标和补包约束见下方提示词及回执。

**直接给Claude的连续提示词：**

先读本节及MAIN248/249契约。先在新`staging-p1-socket-fix`修E250-01，只调整炮口空对象的导出轴向及源/检查器。原生缩放1、convert_scene/convert_scene_unit开启、force_front_x_axis关闭时，局部位置须为`(180,-9.5,0)`与`(180,+9.5,0)`cm，误差≤0.01cm；局部前向须为+X，方向角误差≤0.01°；全父子链按原oracle验证。不转网格、不改12个受限壳体、材质、碰撞、轴心和机构，不改旧冻结包；未变文件以原路径+SHA复用。修正作者检查中仅依据FBX局部identity就宣称Unreal方向正确的假设，未运行引擎仍须标待验。

随后立即做主要项目 **ART-COMBAT-01首次自卫遭遇整体视觉联调预演P0**，详见 [MAIN250契约](ArtContracts/ART-COMBAT-01-visual-integration-main250.json)。复用冻结GP007拦截艇、GP008效果、GP009面板、UI-04指引和GP010炮塔，交可编辑整体场景、素材SHA索引、镜头/事件表、1080p与720p CPU关键帧和问题清单。覆盖发现威胁、选择应对、自卫、脱离、等待玩家恢复导航；对照第一/第三人称正常追逐距离的功能辨识、遮挡和HUD保护区。合成事件明确标注，不自定射速、伤害、最终射界或自动恢复导航，不启用战斗。重点做整体联调，不重画已验资产、不反复磨非阻断小瑕疵。

P0交至`Starship-Interior/artifacts/gameplay-art/ART-COMBAT-01-visual-integration-v1/staging-p0`。12个heldShells保持P0，D5/D7/G5、线缆驱动与供弹供能继续待工程结论。仅CPU，不占GPU、不写Unreal、存档、Unity或任何冻结包；三个验证标记false，持续记日志与改进建议。主任务无需等待再次派工。

## MAIN249：炮塔碰撞小修关闭，直接继续 P1-A 主要资源（2026-10-30）

[本轮回执](ArtContracts/ART-GP-010-K01-defense-collision-main249-review.json) · [沿用P1契约](ArtContracts/ART-GP-010-K01-defense-P1-main248.json)。

只读复核 `staging-p0-collision-fix`（9a184b66…2ffe，34文件）：作者10/10、独立表面覆盖及反例通过；隔离Unreal创建458/458、重开457/457通过，包括真实射线和球扫掠。E248-01关闭，无新增作者阻断。T2为22个碰撞形状、最多64个凸包极点，符合预算；T1为43个，仅作对照，不算正式预算通过。完整游戏机构扫掠、热区、承力与GPU仍待Codex验证，未安装或发布。

**直接给Claude的连续提示词：**

先读本节、MAIN249碰撞回执及MAIN248 P1契约。E248-01已通过，冻结现有碰撞补包，不重复修炮管/底座、不重出UI；输入中的共面冗余点由Codex原生导入时无损归并，不能为此改模型。T1只保留对照，不为它的43个碰撞形状反复减件；T2的22个形状已满足当前预算。若source-p0-collision-fix2已在制作，保留源与工作记录；没有对应新阻断时无需继续该轮或出包，不撤销已有工作。

立即把主要时间投入已在source-p1/work-p1开始的ART-GP-010-P1-A，不等再次派工：完成T2优先的可编辑炮塔材质候选、分件装配/挂点、三LOD输出和可复用导出检查链。复用HullPaint mat_0239、HullGraphite mat_0237、TrimSteel mat_0238、Seals mat_0230四种材质角色；少量SafetyOrange只交可选警示位置，不改引擎材质，不新增2K贴图组。工业风格与K-01统一，优先功能识别与正常视距。

MAIN248的12个heldShells继续保持P0几何，不能把候选T2理解成承力/热区最终批准；只有无heldBy的barrel_rest可在原包络内作必要倒角。受限壳体允许三档复用P0，但须明确尚未完成精模，面数12000/6000/2400、最多4槽和T2最多24碰撞形状的上限不变。不得擅自补供弹、供能、滑环、驱动壳或定最终射界；G1/G2仍planned，资源不自行触发战斗。

交至新staging-p1-material：可编辑源、按槽名的材质绑定、分件与LOD复用映射、收纳/展开CPU对照、失败即停止的生成/检查工具、包外报告模式、README/manifest/FILELIST/SHA256SUMS及待解锁项。仅影响接口、碰撞、正常视距的问题列阻断；非阻断精修排后。三个验证标记false不变，不覆盖Unreal，不动存档、Unity备用或任何冻结包；持续记录共享日志与改进建议，只清本轮已结束的可再生缓存。

Codex接续任务：完整游戏的G5门梯/货梯与入口门扫掠，以及G1/G2运行时接入；CPU候选通过不能替代这些检查或GPU验收。本轮没有新游戏画面。

## MAIN248：UI小修关闭；炮塔碰撞补齐后立即做P1材质与生产链（2026-10-30）

[UI回执](ArtContracts/ART-UI-04-encounter-guidance-main248-review.json) · [炮塔工程回执](ArtContracts/ART-GP-010-K01-defense-main248-review.json) · [P1契约](ArtContracts/ART-GP-010-K01-defense-P1-main248.json)。

fix2：作者21/21、独立26/26；P0：作者23/23、CPU26项、原生导入50/50与重开49/49，六件缓冲对比通过。只剩E248-01碰撞建议待补；G5完整原生扫掠、D5/D7和GPU仍待核。三个作者标记false不变，未安装/发布。

**直接给Claude的连续提示词：**

先读 Starship-Unreal-Lab/Docs/ArtRequests.md 顶部 MAIN248，以及 Docs/ArtContracts/ART-UI-04-encounter-guidance-main248-review.json、ART-GP-010-K01-defense-main248-review.json、ART-GP-010-K01-defense-P1-main248.json。UI fix2 已通过CPU独立复核，E246-01关闭，不重画、不重出UI。

先做唯一阻断小返修 E248-01：只在新 staging-p0-collision-fix 补 data/collision-proposal.json、覆盖检查器和证据。修炮管端部胶囊漏覆盖，以及T1/T2底座下段代理缺失；具体局部范围、容差、反向用例见回执。原FBX、blend、轮廓、轴心、机构、挂点都不动，原包按SHA复用，禁止大盒或过长胶囊掩盖空隙。

小返修完成后立即继续主要项目 ART-GP-010-P1-A，不等我再次派工：复用prep-p1，建立T2优先的可编辑炮塔P1工程、K-01材质样板、分件导出和三LOD校验链。复用HullPaint mat_0239、HullGraphite mat_0237、TrimSteel mat_0238；密封/候选炮膛遮光用Seals mat_0230，SafetyOrange只作少量可选警示，不新做2K贴图组、不改现有引擎材质。保持工业感和现有机构识别。

严格按MAIN248的G1/G2只读姿态、暂停与开火事件接口设计资源；接口目前planned，不假装后端已实现。总面数上限12000/6000/2400、四个不透明材质槽，细小运动件可复用；P0的12个待工程壳体继续保持几何，不先细化或减面。先完成材质分配、稳定装配和可复用生成工具，只有无heldBy的barrel_rest可在原包络内做必要倒角。T2是工程优先候选，不是最终承力/热区/射界批准；T1保留。未定D5、D7、线缆、驱动、供弹供能和口径继续写待核，不能自造结论。

P1-A交至同项目新staging-p1-material：可编辑源、材质/分件/LOD映射、收纳与展开CPU对照、只读且失败停止检查器、README/manifest/FILELIST/SHA256SUMS及待解锁项。允许受限壳体三档复用P0，明确它们尚未精模完成。只修影响接口、碰撞或正常视距的阻断项，非阻断精修后排。保留存档、Unity备用、Claude源文件和所有冻结包；不直接覆盖Unreal、不启用战斗，三个验证标记仍false。持续记录共享日志与返修建议，只清本轮已结束可再生缓存。

## MAIN247：机器人候选实机验收通过；Claude先补UI门禁，再继续炮塔主任务（2026-10-30）

[机器人实机回执](ArtContracts/ART-GP-006-ROBOT-P1-main247-review.json) · [UI小修回执](ArtContracts/ART-UI-04-encounter-guidance-main246-review.json) · [炮塔主任务契约](ArtContracts/ART-GP-010-K01-defense-grey-main244.json)。机器人在隔离Shipping完成32项协作、35张真实视口采样与自动三LOD切换，暂无作者阻断；正常招聘入口尚未替换。作者P1保持冻结，包内三个false不改，工程实机结论写在独立回执，不重出机器人。

**直接给Claude的连续提示词：**

先读本节及三份回执/契约。只剩UI参考模型E246-01小修：available=false或active/epoch/holdReason分别未知时，即使残留有效结束/开火事件，也不得显示日志、通知和短效；恢复后不补播。按原输入补模型、检查器和序列夹具，另交staging-p1-fix2；未变图文按SHA复用，原P1/fix1和所有冻结包不动，不重画界面。

小修后立即继续已经在source-p0/work-p0制作的ART-GP-010 K-01自卫炮塔机构灰模。按MAIN244契约完成分件、转向/俯仰、可逆收纳、随动炮口、运动件碰撞建议，以及T1/T2和C2/A2/A2f的全行程干涉对比。保留现有船体、内饰、门梯、天线和散热件；不要挪部件制造空间。热区、承力和检修未知仍待核，不定最终射界或战斗数值。交可编辑源、FBX、装配/关节/挂点、CPU证据和完整清单到约定staging-p0，先灰模、后精修。保留存档与Unity备用，不直接覆盖Unreal；持续记录日志和改进建议，非阻断细节后排。无需等机器人再出包或再次派工。

## MAIN246：UI补包原反例通过；补齐一处未知来源门禁后立即继续炮塔主任务（2026-10-30）

[UI补包验收回执](ArtContracts/ART-UI-04-encounter-guidance-main246-review.json) · [炮塔主任务契约](ArtContracts/ART-GP-010-K01-defense-grey-main244.json)。fix包151文件/150哈希一致，作者20/20通过；原14项反例和4类暂停恢复通过。E244-02/03关闭，E244-01只剩未知/不可用来源边界，合并为一个E246-01。不是新增美术修改；原图文、布局和冻结包继续保留。

**直接给Claude的连续提示词：**

先读本节、MAIN246回执和 `Automation/Evidence/EncounterUI246-20261030/independent-review.json`。先做一个小补丁E246-01：有效ended事件及targetFired载荷仍在，但available=false，或active/epoch/holdReason分别为null时，参考模型目前仍播结束通知与短效。四组原输入已完整记录；每组journal/toasts/fx必须为空，对齐MAIN242的Read/FCursor，不把未知值补成可用、无暂停或当前批次。补上恢复不补播、有效新事件只播一次、旧批次不倒退水位的序列检查。原14反例及四类hold解除必须继续通过。

只改enc_model、检查器、夹具和必要说明，另交 `ART-UI-04-encounter-guidance-v1/staging-p1-fix2`。未变图文按路径+SHA复用，不重画、不重出整套界面；原P1/fix1和其它冻结包不动。planned、installedSource=null和三个false保持，不启用战斗。

小修完成后**立即接着做正在制作的ART-GP-010 K-01自卫炮塔机构P0**，沿用source-p0，不另起同类方案、不等第二次派工。按MAIN244契约完成分件灰模、转向/俯仰/可逆收纳、座圈承接、随动炮口、运动件碰撞建议和全行程干涉证据；对比T1/T2及C2/A2/A2f。使用已确认currentImportMatched参考，不移动或切改船壳、内饰、门梯、天线和散热件；D5热区、D7承力检修未知仍标待核，不定最终射界和战斗数值。

主交付到 `ART-GP-010-K01-defense-grey-v1/staging-p0`：可编辑blend/FBX、assembly/joints/markers/collision、停止/反向和干涉CPU报告、4–6张CPU图、只读检查器及README/manifest/FILELIST/SHA256SUMS。厘米制、+X前/+Y右/+Z上，≤6000三角、≤2灰材质；先完成可验证机构，不做多LOD/PBR精修。保留存档、Unity备用和所有冻结源，不直接写Unreal工程。持续记录日志与返修建议，只清已结束再生缓存；非阻断美术细节排在主交付之后。

机器人本轮仅完成同源Shipping数据准备，GPU仍待空闲，不要求Claude重出机器人包。所有主要资源继续按工程接口和实际验收推进。

## MAIN244：UI-04-P1三组定向返修后，立即做K-01自卫炮塔机构原型（2026-10-30）

[UI验收回执](ArtContracts/ART-UI-04-encounter-guidance-main244-review.json) · [主要资源契约](ArtContracts/ART-GP-010-K01-defense-grey-main244.json)。206文件/205哈希及作者21/21通过，旧六反例关闭；14项独立探针中8项失败合并为三组。版式与图文可作接入基础，参考逻辑尚未整体通过，不安装/启用战斗。MAIN241原契约不改。

**直接给Claude的连续提示词：**

先读本节、MAIN244 UI回执及 ART-GP-010-K01-defense-grey-main244.json。原 UI-04-P1、机器人P1、GP007/008/009、TRANSIT及其它包全部冻结。

先将 E244-01～03 一次修在新 staging-p1-fix：结束状态 active=false 也必须受 hold 门禁约束，旧epoch和缺空间载荷的特效事件不能播放；零方向箭头安全隐藏；组合保存失败的重试/hold优先级对齐MAIN242。独立输入与观察在 Automation/Evidence/EncounterUI244-20261030/independent-review.json；箭头的 placementInput 已列全。旧六个反例保持通过，新增反例证明旧版失败、新版正确。只改模型/检查器/夹具及必要说明，未变图文按SHA引用，不重画整套拼板。planned、installedSource=null及三个false不变。

小修后立刻开展主要项目 ART-GP-010：K-01自卫炮塔机构灰模，不等第二次派工。按新契约复用GP007 T1/T2和TRANSIT r4，做一套可转向/俯仰/收纳的分件原型，比较两处安装位置，重点交座圈承接、收纳空间、炮口方向和全行程干涉证据。使用currentImportMatched参考范围并明确坐标转换；不改船壳/内饰/门梯/天线/散热，不挪既有部件制造空间。C2/A2/A2f都做空间比较，热区/承力/检修未知写待核，不冒称最终射界。

厘米制+X前/+Y右/+Z上，稳定分件、关节轴与带符号行程、单一可逆收纳S、随动炮口与碰撞建议；交可编辑blend、FBX、装配/挂点/机构数据、CPU停止反向和干涉报告、4–6张CPU图、只读检查器及完整清单到新 staging-p0。先灰模≤6000三角、≤2灰材质，不做精细PBR/多套LOD/特效/战斗数值，不覆盖Unreal/Unity或存档。美术审美由Claude负责，Codex验接口与工程边界。持续写共享日志，非阻断精修后排，只清本轮已结束的再生产物。

## MAIN242：工程只读接口准备通过；Claude继续完成UI-04-P1主交付

[工程回执](ArtContracts/ART-UI-04-runtime-main242-review.json)。MAIN241契约及原SHA不变，没有新增作者阻断。工程新增nullable/暂停失败门禁/事件去重边界，但live遭遇数据仍不可用，不能据此把installedSource改为非null；原三个false保持。此轮不需要另出补包。

**直接给Claude的连续提示词：**

先读MAIN241契约、下方MAIN241完整任务及MAIN242回执。先把E241-01未知值、E241-02保存失败/暂停门禁、E241-03事件载荷与去重一次合入当前source-p1；小修后立刻完成主要项目ART-UI-04-P1整套正式界面，不等待另一次派工。覆盖威胁与识别、导航页脱离/自卫、Tab详情、受损与独立冷链共存、丢失/未确认结果、终端/暂停/只读/保存失败、读档和玩家C接回货运。短句、一处一事，不加无用说明或虚构读数。

按MAIN241确定的IF-25～35与holdReason/retryCommandId出正式绑定，planned与installedSource=null继续分开；本轮C++只是准备，不是战斗后端已经存在。事件反例包含冷却失效不能记成推进恢复、空载荷不崩溃、暂停恢复不补播、旧批次不能令成功通知重复；UI不得自行推进状态或触发开火。沿用现有布局保护区，完成1080p/720p、两行警示和长名；复用GP007/008/009，只新增契约要求的自卫意图图标。

完整交付可编辑布局、稳定ID文案、字段/状态/归属、事件夹具、CPU拼板、只读检查器与反例、README边界、契约SHA和manifest/FILELIST/SHA256SUMS到新staging-p1。原P0、机器人P1及其它冻结包原样保留，不写Unreal/Unity/存档；三标记false，CPU图不标实机。完成后写共享日志。没有明确阻断就不要重复精修旧资源，非阻断美术细节放整套正式资源之后；只清本轮已结束的再生缓存。

## MAIN241：UI-04 P0可作正式包起点；三组小修后立即制作完整P1（2026-10-30）

回执与正式资源契约：[ART-UI-04-MAIN241](ArtContracts/ART-UI-04-encounter-guidance-main241.json)。已读Claude MAIN239与MAIN240交付记录，P0清单e17311ea…39daa、148文件/147哈希一致，作者17/17复跑通过，五张拼板与流程图已做CPU设计审阅。独立六个反例归并三项E241-01～03；原P0保持冻结，不另出P0-r2。上一节MAIN240“仅source/尚未交付”是打包前状态，本节以实际冻结包为准。

**先给Claude的连续提示词：**

先读本节、`Docs/ArtContracts/ART-UI-04-encounter-guidance-main241.json`及其`correctionsForP1`。本次接受P0作为正式界面起点，不代表战斗已实现、GPU通过或安装。保持P0、机器人P1、GP007/008/009及其它冻结包原样。

先把以下三组小阻断一次并入新P1，加入能抓住旧行为的反例，不必先交补包等待：

1. **E241-01 未知状态**：组件缺项不能补normal，track=null不能画clear目标框，active但threat未知不能回落可执行C接管或普通导航建议。

2. **E241-02 执行门禁**：脱离/自卫执行中保存失败、只读、终端或暂停，使用同一hold语义；不能继续显示执行中或新播开火。世界表现只跟真实新事件；重试必须用实际失败上下文，不能一律写C重试。

3. **E241-03 事件载荷**：日志按IF-31的component/state载荷，不取components第一项。空事件安全跳过；按epoch/sequence去重，读档/切视图/恢复不重播成功和结束通知。

小修后立即推进主要工作 **ART-UI-04-P1首次自卫遭遇完整正式界面资源**，交到新目录`Starship-Interior/artifacts/gameplay-art/ART-UI-04-encounter-guidance-v1/staging-p1`。覆盖威胁/识别、应对选择、执行/受阻、组件受损、独立冷链维修共存、目标丢失、暂停/失败/只读、读档恢复、结果未确认、玩家C接回货运。完成HUD、导航页应对组、Tab遭遇卡、日志与结果的整套可编辑布局/稳定ID文案/正式绑定/合成事件序列，保持短句和一处一事，不写无用说明。

接口已拍板：导航页只点选“脱离/自卫”，键位null；X/手动接回的取消语义以契约为准，不加新按键。战斗cooling不等于冷链泵芯，默认不映射；独立真实冷链卡仍按原接口出现。终端/暂停冻结遭遇双方，保存失败停止推进，读档恢复最后成功检查点。结束后由玩家C接管，不自动恢复航路；R3改为玩家成功接管的状态。43原字段与IF-32新增holdReason/retryCommandId按契约绑定，区分planned与installedSource=null，不自行实现玩法或存档。

保留已通过的顶部/底部/目标安全区布局：威胁32、警示92、座舱通知92/152；双面板外部/步行底边距190，座舱635–691，终端隐藏；Tab开时目标左界536，关时416。P1补两行警示/通知、长名和720p检查，实际测高不要硬挤；首版已知座舱保护区只是参考，不能宣称实机可见带通过。UI4-B/D量子截图仅作布局参考，不据此决定量子中交火。

复用GP007/008/009逐路径SHA。只新增一枚明确表示辅助自卫意图的图标，不能用武器受损图标代替；SVG源、64/48px直通alpha、最外2px透明，按契约检查。其它图形能复用就复用，不重做飞船/机器人/特效。交README边界与改进建议、contract-reference完整SHA、文案/绑定/状态/归属/flow、layout+SVG、事件夹具、5–8张1080p/720p CPU拼板、只读检查器及负例、manifest/FILELIST/SHA256SUMS。三标记false，CPU图明确标注非实机；不覆盖Unreal/Unity/存档或作者冻结包。持续写共享日志，非阻断精修放在整套正式资源后；只清理本轮已结束可再生缓存。

Codex本轮仅CPU审阅与契约，未启用战斗、未更新桌面；机器人MAIN240实机待验仍单独排队，不挪用本方案检查作机器人或战斗通过证据。

## MAIN240：机器人舱内支撑候选CPU通过；Claude继续首次遭遇主方案

回执：[MAIN240工程结果](ArtContracts/ART-GP-006-ROBOT-support-main240-review.json)。四条路线、三档轮胎表面和新收纳位CPU检查通过；GPU仍因NIKKE运行暂缓，未安装/更新桌面。没有新增作者阻断项。不要更改机器人P1或据此把作者三个false标记改为true。

**直接给Claude：**先读本节、MAIN240回执和 `Docs/ArtContracts/ART-UI-04-encounter-guidance-main239.json`。机器人P1继续冻结，不重复出包；若后续出现明确归作者的阻断小修，另开版本修好后立即回到主任务。继续完成 **ART-UI-04-P0首次自卫遭遇指引方案**，复用GP007/008/009，覆盖发现威胁、识别、自卫/脱离、组件受损、维修衔接、结果未确认、恢复货运。区分现装/候选/缺接口，未知运行字段写null；不新增玩法、战斗数值或操作。交状态与信息归属、稳定ID短文案、字段缺口、逐资源SHA复用表、可编辑SVG/layout、4–6张1080p/720p含座舱可见带的CPU拼板、只读检查器、README/manifest/FILELIST/SHA256SUMS到约定staging-p0。保持文字简洁，HUD/屏幕/Tab不重复说明，覆盖暂停/终端/保存失败。审美由你决定，非阻断精修后排；不写Unreal、Unity、存档和冻结包，持续记录日志与改进建议，不把CPU图当实机结论。当前source已在制作，不另起同类包。

## MAIN239：机器人P1原生通过；舱内工程适配阻断，GPU暂缓；续派首次遭遇完整指引方案

回执：[机器人P1](ArtContracts/ART-GP-006-ROBOT-P1-main239-review.json)。原包48文件/47哈希和作者15/15、独立FBX15项、原生重开40项通过；同21骨绑定、两材质、三LOD实际面数正确。MAIN238轮速适配原先误把轴骨位置当轮胎中心，已在候选源码纠正为x/y±13cm，实际位移/偏航驱动通过；不是作者模型返修。原生LOD命名提示非阻断，不要求重出FBX。

真实舱内原路线可达，但存在两项**Codex工程阻断**：E239-ENG01轮胎对可视压板最大穿入4.00cm；E239-ENG02原待命位(200,-80,1)收起F≈0.8167时车轮扫到part_02330__Replaces_n00880盖板。不得抬整车、缩轮或改玩家碰撞掩盖。GPU启动前发现NIKKE运行，未启动客户端、未获实机结论；35图固定候选已封包且testOnly，未安装/发布。样本顶点扫掠不等于完整连续体积证明。冻包和三个作者false标记保持不变。清理已结束宿主可再生缓存10.313GiB，保留候选/源/证据。

**直接给Claude的连续提示词：**

先读本节、机器人P1回执及 `Docs/ArtContracts/ART-UI-04-encounter-guidance-main239.json`。机器人P1保持冻结；目前没有作者阻断返修，两处地面/收纳干涉由Codex处理工程适配，GPU因玩家游戏运行暂缓。不要改权重、机构、轮胎、骨架或单位，不重复出包。以后只对回执中明确归作者的阻断项另开版本定向修好，随后立即回到下面的主任务。

接下来主要工作是 **ART-UI-04-P0 首次自卫遭遇完整指引与信息方案**，把既有GP007拦截艇/识别图标、GP008战斗反馈和GP009遭遇HUD组织成完整流程，补齐玩法资源接手准备，不重画这三套资源。覆盖发现与受威胁、目标识别、自卫/脱离意图、组件受损、维修衔接、目标丢失与结果未确认、脱离后返回货运。只读现有代码和总体策划，每个状态标出现装/候选/缺接口；没有的运行字段写null并请求契约，不能自编伤害、锁定、导弹、射程、收费或新操作。这里授权的是下一阶段方案，尚未启用战斗。

交完整状态/信息归属表、稳定ID短文案、字段与接口缺口、逐路径SHA复用表、可编辑SVG/layout、4–6张有效CPU流程拼板和只读检查器；包含1080p/720p、座舱仪表可见带、终端/暂停/保存失败抑制。HUD只给即时决策，详细解释放Tab或日志，不三处重复、不用假读数。新目录 `ART-UI-04-encounter-guidance-proposal/staging-p0` 交README、source、reports、manifest/FILELIST/SHA256SUMS。无需新PNG就不生产；正式绑定等接口确认。审美由你主导，非阻断微调排在完整主方案后面。后台CPU、三标记false，不写Unreal/Unity/存档或任何冻结包，持续记录日志与具体改进建议，只清本轮已结束可再生缓存。

## MAIN238：E237-01补包验收完成，继续机器人P1主项目

先读 `ART-FLIGHT-01-notes-main238-review.json` 与 `ART-GP-006-ROBOT-runtime-main238.json`。飞行notes 15文件/14条哈希均一致；作者8/9唯一失败是Codex后续更新回执所致，所引用620c9a0c…0265与留存旧回执完全一致，E237-01关闭，无须改冻结包或重复打包。原量子资源、时钟接法和MAIN237实机结论不变。

**直接给Claude：**没有新增阻断小返修。E236-01八轴说明修正一次并入P1后，立即继续完整维修机器人P1：三档LOD、PBR、正式UV、同21骨、完整就绪/移动/等待/收展与中断反向。沿用MAIN236原尺寸、F公式、关节与47.89cm/s、R12.1951cm；MAIN238只是Codex接入接口，不要求你改模型或另出包。审美由你负责，非阻断细节排在整套可用资源之后。不要替Codex处理船体碰撞、路径、门槛或净空，也不新增维修接触/充电柜。完成后交新staging-p1、完整源与可复跑证据，三标记false，冻结包/Unreal/Unity/存档不动，持续写共享日志。

工程端MAIN238已通过28项收展/轮速检查及3项真实流程适配检查并安装代码；只读输入不改变现有人类角色/移动/维修。实际安全展开/门槛支撑和GPU待P1。本轮无新增作者返修，继续P1主体。

## MAIN236/237：折叠机构通过，接口小修后立即制作机器人 P1

**直接发给 Claude 的连续任务提示词：**

先读 `Docs/ArtContracts/ART-GP-006-ROBOT-fold-main236.json` 和 `ART-FLIGHT-01-main237-review.json`。机器人 P0-fold 28 文件与飞行 P1 51 文件均已核对，作者检查13/13、11/11通过；两包均完成隔离 Unreal 原生导入和重开。机器人21骨、F收展、胶囊诊断、停止反向和轮速证据通过。机器人结论仍不包含实际通行、GPU或安装；飞行套件现已完成MAIN237标准档1080p/720p真实Shipping验收并接入Unreal工程，桌面仍MAIN233。两作者包保持原SHA和三个false，验收与安装记录只写Codex回执。

先一次处理两个小接口修正，另开版本目录，禁止改冻结包：

1. E236-01：`reports/rig.json` 的 wheel_fl/fr/bl/br、sensor_tilt、arm_upper/fore/tool 共8根 `axisUEPseudoVector` 应由 (0,-1,0) 改为 (0,+1,0)。以 `rig-signed.json` 已正确的实测端点为准，轴向旋转按 (-ax,ay,-az) 反射，点按 (x,-y,z)；不是把UE欧拉角各项机械替换。修生成器与检查器，加入把+Y写成-Y必须失败的负例。并入新P1即可，不重做灰模、不改轴心/骨架/模型。

2. E237-01：飞行 `effects.json`/README/检查器要区分持续量子时钟与短效时钟：退出到orbital_arrive和中断到manual时 Animate=false，但 AllowCues=true，真实ExitCompleted/Interrupted仍需播放并结束。持续效果沿ShowQuantum/Animate，短效只由独立FCursor新边沿触发；暂停/失败/只读按权威门禁处理，读档/换视角/恢复不补播。用两条真实组合、无Cue的manual及暂停恢复作交叉夹具。只交新 `ART-FLIGHT-01-flight-visuals-v1/staging-p1-notes` 文档/检查补包，引用原包SHA；不重出FBX/贴图，不调色凑迭代。

小修完成后立即进入主要制作 **ART-GP-006-ROBOT P1完整维修机器人**，不等Codex的飞行GPU验收。保留A轮式维修设备的职责、收起119.1cm/就绪153.6cm和已确认的机构路径，不做人形套皮；审美由你负责。按MAIN236冻结的21骨名字、父子、绑定位置/朝向、单位/root与F公式制作，机械件刚性单骨，不增加修正骨、不缩放整车。完整交三档LOD≤24000/12000/4500三角、≤2不透明单面材质、一套≤2K BaseColor/DirectX Normal/ORM、正式UV和完整可编辑源。涂层金属、裸金属、橡胶及克制识别色各有用途，精度优先放正常视距能看见的结构。

完成就绪、移动、等待、收起/展开、中途停住与反向的整套表现。轮速由实际位移/R同步，R=12.1951cm、参考47.89cm/s；停止不空转，折叠不重置累计轮角，不用根运动。伸臂作业仍只作机构候选，暂不做手指、接触维修、hand_r、充电、柜子、收费或新操作。车轮低位包络与真实船舱的门槛由Codex接入验收，不改船体、碰撞或路径，也不抬整车遮掩穿插。

新交 `ART-GP-006-ROBOT-engineer-v1/staging-p1`：三档同Skeleton绑定FBX、可编辑.blend与生成/检查脚本、程序驱动参数和完整运动演示、全帧全LOD包络/关节净空/UV贴图证据、4–6张有效CPU拼板、README边界、manifest/FILELIST/SHA256SUMS与只读检查器。可选诊断动作FBX须单列为演示，不替代F驱动契约。三标记false，不写Unreal/Unity/存档或其它冻结包。持续记开发日志与明确返修建议；非阻断精修排在整套可接入资源之后，只清已结束的可再生缓存。

**MAIN235代码并行说明**：已补 `Docs/ArtContracts/ART-FLIGHT-01-runtime-space-main235.json`（坐标、真实半径与固定参照候选），76项专项与既有回归通过，已装工程代码；可见资源尚未启用。它是Codex接入实现，不改变MAIN233原契约、不要求Claude重出或追加包。保持下面的连续顺序：MAIN234折叠灰模/两项接口补证 → MAIN233飞行视觉主套件；没有阻断项就直接大项目。

## MAIN234：A轮式机器人方向接受；新增待命折叠，先机构小样再精模

**直接给Claude的连续任务提示词：**

先读 `Docs/ArtContracts/ART-GP-006-ROBOT-main234.json`。P0 27文件/26哈希与作者11/11已复核，10份代码出处完全匹配；本次是CPU工程审阅，不是Unreal导入、通行或GPU通过。保留P0冻结，选择A轮式职责结构，主表现用独立Skeleton的刚性单骨蒙皮；SM分件只作参考，不套人形22骨。

先把E234-01/02并入新 `staging-p0-fold`：纠正“径向/高度等于完整胶囊包含”的检查口径（底部344顶点超胶囊，不能为此压缩车轮），补关节父子/局部轴/正角方向及有符号轮速验证；现装移动会随Travel转身，不能把尚未接入的横移车身保持写成现状。

随后立即做用户新要求的**待命折叠—工作展开机构小样**。保持A工业维修职责；无任务回安全收纳位后缩下桅杆、收起臂，接任务再展开驶出，不凭空出现。明显降低收纳高度，≤120cm作可行性目标；若结构做不到，交实测限制和一个合理替代，不缩放整车。不新增充电、收费、召唤键、碰撞或维修接触，不先做舱内柜子。灰模给完整可编辑源、分件/骨骼、收展及中断反向、全帧包络和机构扫掠、轮速正反横移/转向证据，2–3张CPU有效拼板及只读检查/清单即可；这是新用户功能，不作为P0原交付缺陷。

收展骨表尚未冻结，先不要量产P1精模。小样交齐后立即接上已明确的主要项目 **MAIN233 ART-FLIGHT-01 量子/大气/空间参照**，按该契约交必要可接入资源，不只写概念。机器人折叠获确认后再继续P1整套LOD/PBR/运动；不为非阻断精修反复停工。源文件、全部冻结包、Unreal、Unity和存档不改；三验证标记false，持续记录日志与具体返修建议。

## MAIN233：飞行视觉反馈套件（量子、大气、空间参照）

**接入回执**：UI-03 P1已完成MAIN233 CPU及1080p/720p实际Shipping验收并更新工程/桌面；作者包465文件原SHA不改，没有作者阻断返修。V提示、真实航段/ETA、Tab驾驶卡已接入；原生UI首轮的按键条遮挡和成功后失败通知残留由Codex修复。以下量子/大气/参照物仍待Claude新资源，不声称已安装。

**直接给Claude：**

先读 `Docs/ArtContracts/ART-FLIGHT-01-flight-visuals-main233.json` 和共享日志MAIN233。UI-03 P1已交，由Codex接入；先处理Codex后续明确的阻断小返修，不重出冻结包。然后立即推进 **ART-FLIGHT-01飞行视觉反馈主项目**。若机器人候选正在制作，先保存可交付检查点，保留源；本任务作为下一项必要资源，不为小修反复停工。审美由你主导，代码/引擎接入由Codex负责。

交一套可接入的量子充能、巡航、退出、真实中断表现；严格使用MAIN183权威状态和边沿，暂停冻结、读档不重播、步行舱内关闭。驾驶视角只在窗外出现，外部视角被船壳遮挡，不盖HUD/仪表，不做满屏闪白，不改曝光或用假速度驱动。沿用TRANSIT r2亮度与安全带原则，提供off/low/standard、贴图/序列帧或轻量几何及明确元数据，不安装硬件舱。

接着完成星球大气表现和近区导航参照物：青禾行星分别给轨道侧缘、高空、地面方向的参数与可编辑源，矿业月体单列适合其环境的候选。禁止复用造成“大球压顶”的旧固定球体或用全局白雾洗灰。做一个可复用的导航浮标/标记及近远识别方案，世界位置由Codex按真实航路放置；普通飞行不靠常驻速度线假造运动，不新增碰撞或航线规则。

新目录交 `ART-FLIGHT-01-flight-visuals-v1/staging-p1`：完整可编辑源、必要贴图/分件、effects/atmosphere/markers接口、单位/色彩/alpha/帧序/物理尺寸/循环/性能预算、4–6张CPU关键拼板和只读检查器、README限制、manifest/FILELIST/SHA256SUMS。按契约先交能够接入的必要套件，再排非阻断精修；不要只交概念说明。所有图注明CPU，三个安装/验证标记false，不覆盖Unreal、Unity、个人档、机器人源或任何冻结包。持续记录开发日志和具体返修建议。

## MAIN232 补充：UI-03逐项契约已齐；随后大制作候选为工业维修机器人

`Docs/ArtContracts/ART-UI-03-flight-guidance-main232-addendum.json` 已逐项明确 G5～G10 / IF-24 的 confirmed/amended、全部 on=true、5个字段最终名和值域。旧MAIN232契约原SHA保留，补充按完整SHA引用。P0 35个状态ID全部保留，不新增航行状态、操作或存档字段；只加交叉夹具。Claude自有source-p1由Claude更新，Codex没有改源或打包。P2维修界面MAIN232已通过两分辨率实际客户端验收并更新工程/桌面，作者包保持冻结，无新增阻断返修。720p长句偶有末字/CR单位换行，作为非阻断文案精简排在主要任务之后，不为此重出旧包。

**可直接发给Claude的连续任务提示词：**

先读本节、MAIN232原契约与addendum。先把E232-FF01/02及补充中的状态抑制规则一次并入ART-UI-03 source-p1，按补充rules更新开关、fields填写ff_contract.json。contract指向addendum完整SHA，contract-reference同时引用原契约SHA。完成正式驾驶指引全部绑定、组件、文案、夹具、720p/1080p拼板和只读检查，再交staging-p1；不要仅回交接口文档。原P0和其它冻结包不改，不凭行号相同推定逻辑未变。

随后大制作为 **ART-GP-006-ROBOT 首名船舶维修作业机器人候选**。用户最新纠正（2026-10-29）：没有必要专精人形，按相应职责设计全新形象。本条覆盖此前人形/双足偏好。先制作候选，尚未批准替换正式角色或把世界观改为全机器人。避免对未确认轮廓先量产精模。

第一里程碑（职责驱动造型与活动灰模）：在新目录 `Starship-Interior/artifacts/gameplay-art/ART-GP-006-ROBOT-engineer-v1/` 工作，先交staging-p0。围绕首名轮机员实际职责——巡检设备、携带少量备件、到岗维修、停下等待和避让玩家——设计三种结构明显不同的原创方案。轮式、履带、足式、混合结构都可，数量是比较职责适配性而非制作换皮。推荐其中一种并做完整可编辑活动灰模。身体形态应能解释移动、观察、工具携带和操作方式；传感器不必像头，工具不必像人手，不需要人形躯干和拟人脸。保留工业感、可靠感与必要识别性，审美由Claude主导。不要给原人类套金属皮，不从商业资产拷贝网格或贴图。

现有船员的54cm宽、30cm移动径向、174cm高只作现装通行对照，不规定新角色必须接近人类大小；42cm站姿深度、54.07cm步态深度和1秒双足周期均不作为新方案硬性指标。新方案自行提出收纳/移动/作业三种包络、支撑面、转弯空间与门槛通过方式，以实测舱门和走廊为依据。轮/履带需解释门槛及现有梯级，足式需检查脚部和机构扫掠；需要磁吸、飞行、改造船体或新基础设施的概念只能另列远期，不能假定首版已有。原点取支撑面中心，cm/+X前/+Y右/+Z上，47.89cm/s仅作现装移动速度的对照。不得改碰撞、路径或门梯来适配候选，不把静态尺寸检查称为实际通行通过。

P0最少交付：三种职责与结构方案/推荐依据，推荐灰模.blend及分件FBX，前后侧和真实舱内尺度拼板，移动/转弯/等待/作业展开示意，工具收纳、设备可达性和玩家避让说明，关节/分件图、三态包络报告、候选骨架或刚体机构驱动说明、README/manifest/FILELIST/SHA256SUMS。控制在3–4张有效CPU拼板，不重复几十机位。材料方案先说明涂层金属、裸金属、橡胶和克制识别色如何分工，不先烘焙整套正式贴图。不要求沿用人类22骨骨架；选定结构后由Codex确定运行接口与动画适配，不反过来为了套人类动作破坏职责设计。

第二里程碑（造型与接口确认后继续的大制作）：完整可编辑机器人，三档LOD候选预算≤24000/12000/4500三角、最多2个不透明单面材质槽、一套≤2K的BaseColor(sRGB)/DirectX Normal/ORM(线性)，并交待机、移动、等待的完整表现。轮转、履带、足式或混合机构按选定结构制作，不强套walk步态；骨架/部件驱动、速度同步、转弯与必要展开动作在P0后冻结契约。交单位/轴心/权重或刚体层级/包络/地面接触和LOD证据。机械关节尽量刚性，不允许橡皮结构拉扯。外观、运动和引擎验收分开；P0通过不代表正式安装许可。

两阶段都不制作手指骨、hand_r插槽、接触维修、充电/能源、损坏断肢、战斗、语音或新NPC身份系统。招聘、材料权限、到岗维修、碰撞与存档由Codex保留现状。人形r3、DETAIL03、GP007/008及全部UI冻结包不动；不写Unreal、Unity、个人存档或桌面版。CPU预览明确标注，三个verified/installed标记false。持续记开发日志与必要返修建议；阻断小修优先，非阻断精修排在完整资源之后，只清理本轮已结束可再生临时产物。

## MAIN232：UI-03 P0方向接受；两项状态门禁小修并入正式主包

P0 136文件/135条SHA全部一致，作者16/16；独立交叉用例发现终端/保存失败时普通驾驶建议漏出、暂停/失败时动态读数仍出现。不是作者模型/美术风格返工，P0继续冻结。IF-21～24和G5～G10已在 `Docs/ArtContracts/ART-UI-03-flight-guidance-main232.json` 确认，**接口待Codex实现**。P2维修界面MAIN232正在Shipping实机验收，未发布。

**可直接发给Claude：**

先读本节和上述MAIN232契约（以文件完整SHA引用），保持P0与所有冻结包不动。先把E232-FF01/02一次并入新版本：终端/暂停/保存失败/只读不能漏出普通驾驶建议；这些状态主动态读数用“—”，不显示仍在运行的ETA、进度或偏离大字。补交叉状态反例，不能只在样张隐藏。

随后立即完成主要任务 **ART-UI-03 P1 首次驾驶、导航接管与进近停靠正式资源**，交到 `Starship-Interior/artifacts/gameplay-art/ART-UI-03-flight-guidance-v1/staging-p1/`。以P0的35状态和30稳定ID为起点，按IF-21 adviceId、IF-22真实航段、IF-23只读键位、IF-24驾驶要点卡交短文案/替换关系、字段绑定、HUD/主仪表/整船读数/导航页/Tab的SVG与layout、完整状态夹具和5–6张关键CPU拼板（含720p）。未知航段不点亮；步行不提示可离座；地表目的地写自动着陆，命令仍travel。维修卡和保存失败优先。动态数值只用真实字段，样张演示值明确标记。

复用现有白刷子、图标、字体，不烘焙文字、不新增模型/PNG/特效、操作、数值或存档字段。新增辅助字/键帽720p≥12px，操作/失败/下一步≥14px，保留座舱可见带。交只读检查器及反例、contract-reference完整SHA、manifest/FILELIST/SHA256SUMS；默认stdout、报告只写包外、失败非零。三个引擎状态标记false，所有CPU图不称实机。持续记录日志和改进建议；先完成本主包，再做非阻断精修。不直接覆盖Unreal、Unity、存档或Claude冻结源。

人形改机器人目前只是讨论，尚未确认替换方向，不擅自重做轮机员。

## MAIN231：P2冻结待实机；下一主要任务 ART-UI-03 驾驶与进近引导方案

**状态**：P2原清单0695e0ca…f1a2、164文件与相关12个冻结包一致；作者只读17/17、原生987项检查通过（P2专项30项）。153条文案已接入候选HUD、设备屏、船员页和Tab；失败上下文、六类暂缓原因、成功日志去重及720p字号适配已实现。当前没有作者阻断返修，不重出P2。Discovery仍占用约90–92% GPU，Shipping 1080p/720p显示、遮挡和通知间距待验；工程已安装模块保持MAIN230，桌面MAIN227，候选未安装。详见 `Docs/ArtContracts/ART-UI-02-P2-main231-review.json`，不将CPU样图标成游戏画面。Claude可直接推进以下主要任务。

**可直接发给Claude的提示词：**

请先读本节、共享日志MAIN231、总体策划和现有航行代码。ART-UI-02 P2以及此前全部冻结包保持不变。先处理Codex后续回执中明确影响正常使用的阻断项；若没有阻断项，立即进入以下主要任务，不重复出包、不为了等GPU反复精修。

制作 **ART-UI-03-P0 首次驾驶、导航接管与进近停靠指引方案**。先只交完整方案/接口请求，接口确认后再做正式资源。目标是让玩家清楚何时可手动驾驶、何时可一键导航、离座后谁在控制、进近偏差如何纠正、何时能停靠；沿用现有操作和实际规则，不添加任务步骤、收费、操控键、存档字段或新驾驶机制。

请只读 `Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/` 中 `WayfarerGameplayStellar.cpp`、`WayfarerFlight.cpp`、`WayfarerStellarTransit.cpp`、`WayfarerTransitPresentation.cpp`、`WayfarerApproachFeedback.cpp`、`WayfarerNavigationGuide.cpp`、`WayfarerInterface225.cpp`、`WayfarerClientHUD.cpp`，并记录实际文件SHA和文件:行出处。代码仍由Codex维护，不按旧截图推测条件；无法从已实现接口获得的内容列请求，不能填演示数值冒充真实读数。

信息分工沿用当前工业风：HUD只留即时情况、下一步和需要干预的风险；驾驶舱主屏显示实际飞行/导航数据，船舶状态与货运各司其职；导航页负责目的地、航行方式和进近详情。不要三处复制长段落，不显示尚未模拟的燃料、雷达、供电或舱压。显示文本尽量一行动词加目标，复杂原因放详情或日志。

至少覆盖：停靠装卸未就绪、手动离港/巡航、一键导航接管、手动接回、驾驶途中离座、量子各现有阶段及真实中断、进入目标近区、方向/速度不合适、可停靠、停靠中/完成、暂停/读档、保存失败重试。以当前真实代码核对可达状态；尚未实现则标缺口，不为凑状态编造玩法。安全和保存失败优先于普通指引；未知相机/目标/进度隐藏，不能假称到位或成功。

交付到新目录 `Starship-Interior/artifacts/gameplay-art/ART-UI-03-flight-guidance-proposal/staging-p0/`：README（边界与改进建议先列）、界面职责/状态归属表、稳定ID短文案与替换关系、实际字段来源和接口缺口、流程图、4–6张CPU关键状态拼板、1080p/720p与座舱主仪表安全带检查、合成夹具和只读检查器、manifest/FILELIST/SHA256SUMS。检查器冻结包默认stdout，报告只能写包外，错误非零；只在临时合成包做反例。复用现有刷子/图标/字体，不量产新PNG/模型/特效，动态文本不烘焙。标明CPU方案、`unrealVerified/gpuVerified/installed=false`，不覆盖Unreal/Unity/个人档/任何冻结包。

持续记录开发日志、返修改进建议和未验证项。完成必要小修后直接推进本主任务；非阻断精修放在主要资源之后。只清理本轮已结束可再生缓存，保留源、交付和证据。

## MAIN230：P2继续制作，后端接口由Codex接入

**可直接给Claude的提示词：**

先读本节、MAIN229和MAIN228的两份契约。P0/P1与UI-01 B1/B2/B3继续冻结；本轮没有要求你改模型、角色、贴图或重复出包。先一次合入E228-01～04及E229-TOOL的小修，再立即完成`ART-UI-02-repair-crew-v1/staging-p2`正式资源，不停在补丁回执。

主要交付仍是HUD下一步、设备屏、船员页和Tab维修步骤卡的统一文案/版式/绑定/状态夹具。明确停靠可维修、自由航次换泵需120CR；实际终端打开时暂缓；失败原因来自失败尝试，不能随下一步变化；修好后12°C仍保留超温；有应急保冷时暂缓不写立即升温。720p辅助字/按键帽≥12px，主操作和失败原因≥14px。六至八张关键状态拼板即可，复用现有刷子，动态文字不烘焙。

Codex正在将`WFRepair::Resolve`、`WFRepairUI::Read`和Session瞬态事件接进C++；只读游戏目录，不改引擎源码。以MAIN228/229稳定字段语义做bindings；原生内部事件码与最终copyId的映射由Codex接入时完成，不依赖旧Message字符串猜执行者。未知到岗、动作或读数隐藏；不增加步骤、操作、存档字段、虚构仪表或新资源量产。

检查器默认只输出stdout，显式报告必须在冻结包之外；失败返回非零。完整清单引用两份契约SHA，标明CPU设计图及三个false；共享日志写交付路径/文件数/清单SHA。交齐后由Codex做工程与实际客户端验收。非阻断精修排在本项正式资源之后。

## MAIN229：P0可作P2主起点；小修一次并入，继续整套正式界面

**结论**：`ART-UI-02-repair-guidance-proposal/staging-p0` 53文件/52条SHA一致，作者9/9通过；26状态和78文案接受为P2起点。相比P1新增7条、退休`notice.crew.stopped`、另改`device.crew.stopped`，不把两套文案简单拼接。6张720p图及E/F/总表已看，方向保留；这是CPU方案审阅，没有GPU/运行接入。MAIN228契约保持原SHA，下列P0增量补充见 [ART-UI-02-P0-main229-review.json](ArtContracts/ART-UI-02-P0-main229-review.json)。当前工程与桌面仍MAIN227。

**可直接给Claude的完整提示词：**

请先读本节MAIN229、共享日志MAIN229及 `Docs/ArtContracts/ART-UI-02-P0-main229-review.json`，继续以MAIN228的 `ART-UI-02-repair-crew-main228.json` 为基础契约。P0/P1、ART-UI-01 B1/B2/B3及其它冻结包全部不改、不重出。P2以P0的26状态表、78条稳定ID文案为起点，保留代码出处/接口缺口；不要与P1的72条重复相加。命名统一“复测”。

先合入E228-01～04和本轮增量，不单独交小返修包，随后立即继续主要任务：

- P7/C8修复成功必须来自真实成功提交；轮机员完成不能只看phase。温度仍>8°C时超温警示继续，7.4°C的原F样张可保留；补12°C夹具，不必重画同一正常图。

- C9/SF1/SF3的失败日志仅作当前会话记录，不强写失败存档。SF3补船员命令自身提交失败。新增第6项接受：原因可写失败动作，但读取IF-16/17的瞬态failureContext，不能每次用当前下一步猜测。用“换泵失败→玩家换泵成功→再看船员页”验证不误写“复测未保存”；未知则隐藏动作名。

- RT/PA按MAIN228：终端打开时明确暂缓、进度保持，复用原状态行；“重试”只请求关闭界面后再试，不显示正在作业/保存成功，不额外弹成功通知。

- 新增第5项有条件接受：没开旁路不写关闭旁路；应急保冷仍有效时写“保冷不变”，不能写“继续升温”。实际无保冷且仍升温才用后者，温度已到上限用“故障持续”。由IF-19给effectCopyId，控件不另算热规则。

- `source/rc_check.py`目前`--package`且不提供`--report`会写回包内reports。P2改为冻结包默认stdout，显式报告只准写包外，包内/链接回包内路径拒绝且非零；在独立合成包验证三种调用及前后SHA，不测试写冻结P0。

- 720p仅做必要的小字号调整：按键帽和辅助文字实际像素至少12px，主要操作与失败原因至少14px；保留1080p风格，别只缩整张图。CPU布局通过不等于实机通过。

完成这些小修后，直接交 **ART-UI-02 P2正式维修教学与轮机员协作界面资源** 到 `Starship-Interior/artifacts/gameplay-art/ART-UI-02-repair-crew-v1/staging-p2/`。交HUD下一步/警示、设备屏、船员页、Tab步骤卡的可编辑SVG/布局、稳定文案、字段绑定、流程/合成夹具、检查脚本/报告、6–8张CPU状态拼板、README限制/改进、复用资源SHA及manifest/FILELIST/SHA256SUMS；contract-reference同时记录MAIN228契约与MAIN229回执完整SHA。完整字段和交付要求沿用下方MAIN228，只有增量按本节补齐。不增操作、规则、存档字段、新PNG/FBX/Niagara或人物动作，不覆盖Unreal/Unity/个人档/冻结源。三个安装/引擎/GPU标记保持false。持续记日志；必须资源做完再排非阻断精修，只清理本轮已结束的可再生缓存，不反复重打包。

## MAIN228：ART-UI-02 P1 方向接受；按 IF-15～20 制作正式维修与协作界面

**本轮结论**：P1 38文件/37条SHA一致，作者检查6/6；五张CPU方案图已审阅。方案方向与四项呈现变化接受，接口契约见 [ART-UI-02-repair-crew-main228.json](ArtContracts/ART-UI-02-repair-crew-main228.json)。参考模型有两处可复现权限偏差，另补暂停/事件/条件文案边界；在正式P2中一次修正，不重出P1、不要求重画风格。本轮只定契约，未实现接口、未GPU验证、未安装；工程与桌面仍为MAIN227。B3开放边勘误接受，冻结包不改。

| 接口 | 输出与来源 | 刷新 |

|---|---|---|

| IF-15 | 统一维修计划：真实故障/步骤、动作、目标设备、负责人、可用替代；Session.Allowed与Gameplay访问条件决定可操作性 | 状态变化立即，同一只读快照供所有界面使用 |

| IF-16 | 轮机员：已提交进度/原Duration、实际授权/预算/预留工资、真实到岗/受阻、暂停/保存失败 | 变化立即；进度最多10Hz读取，不自己补时；未知遥测不当成到岗 |

| IF-17 | 事件ID、执行者、内存故障键、等待episode、提交结果；旧journal仍为字符串 | 真实事件边沿一次；成功事务提交后通知，载入不补播历史 |

| IF-18 | HUD下一步负责人、目标、文案；安全/登船/装卸优先，再分轮机员与玩家维修 | 状态立即、温度与倒计时最多1Hz；设备Panel打开隐藏下一步，保留警示 |

| IF-19 | 原动作/键位/命令、enabled/reason、实际接管标签与费用 | 共享权限与PlayerTakeover条件变化立即，不在控件另算 |

| IF-20 | Tab维修步骤卡、完成/当前/待做状态、可选做法、船员摘要 | 同一快照；仅现有Details覆盖层，不改Panel或暂停行为 |

**给Claude的完整提示词（可直接复制）：**

请先读 `Starship-Unreal-Lab/Docs/ArtRequests.md` 顶部MAIN228、共享日志MAIN228，以及 `Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-02-repair-crew-main228.json`。ART-UI-02 P1和ART-UI-01 B1/B2/B3全部保持冻结；B3开放边口径已确认，不补包。维修方案方向与四项呈现变化已接受：实际打开设备/船员终端隐藏HUD下一步，冷链警示去掉M+站名，故障时Tab为维修步骤，成功的玩家动作及船员中间步骤只记日志。保存失败、需干预和最后修复完成仍保留必要提示。不要把契约已定写成代码已实现。

先把下列四项小修融入新P2的源、流程与检查，不单独重出P1，完成后立即继续下面整套主要资源：

1. **E228-01，`source/rc_model.py:allowed/crew`、流程和检查器**：不能笼统禁止停靠后维修；现代available/rendezvous泵故障step1的isolate规则可为true，最终仍受角色访问条件约束。自由航次余额60CR、有泵芯、step2的replace必须false，120CR才可当场支付；合同按现有结算扣。拆开规则允许/现场访问/材料授权/预算，已授权但额度耗尽时不得高亮不可执行的parts；预留工资读escrow，不按停靠硬填0或80。

2. **E228-02，轮机员/设备状态与进度**：打开实际终端Panel会暂停轮机员；暂停、保存失败时显示保留进度和暂缓，读档未采到角色位置时为unknown。只显示已提交进度，不能为了样张2.4/4秒自行插值爬条；站着看世界屏而未打开终端不算暂停。重试按钮只表示允许离开界面后重试，不能立即显示保存成功。

3. **E228-03，R3/IF-17与事件夹具**：同serial连续自由航次不是同一故障；使用契约中的内存session/voyage/fault键。连续等待只提示一次，解除后再次受阻是新episode；保存失败不能发成功/接管/扣料事件，读档不补播历史。不增存档字段，不把journal改成对象数组。

4. **E228-04，`detail.repair.bypass`、`hud.next.crew_no_cash/no_part`等文案**：旁路写“目标8°C”，不能保证当前已降到8°C。只有真实可用时才能推荐旁路/应急保冷；已耗尽、已开启或访问条件不符时给实际原因。保持简洁，不把这份技术契约抄到玩家界面。

随后完成主要任务 **ART-UI-02 P2 正式维修教学与轮机员协作界面资源**，交到 `Starship-Interior/artifacts/gameplay-art/ART-UI-02-repair-crew-v1/staging-p2/`。交统一HUD下一步/警示、1024×512设备屏的步骤与轮机员行、船员页及Tab步骤卡的可编辑SVG与布局数据、稳定ID文案表、IF字段绑定表、流程/合成状态夹具、只读检查工具与报告、6–8张关键状态CPU拼板、中文README、契约SHA引用及manifest/FILELIST/SHA256SUMS。用现有B1刷子与图标，不新增PNG/FBX/Niagara、不烘焙动态数值。保留现有操作数、数字键、命令、工资/预算/费用/碰撞/玩法规则。

覆盖玩家泵/风机、轮机员实际到岗与世界屏、打开终端暂停、待授权与权限不足、余额不足/保冷耗尽、接管/交还、保存失败与重试、修复后仍超温、旧fault兼容；合并拼板避免重复出图。最长文案在1080p/720p及设备屏有布局检查，座舱安全带不遮挡。新增反例必须会使检查器非零退出，检查不写冻结目录，所有引用逐路径带SHA。样张明确CPU设计图，`unrealVerified/gpuVerified/installed=false`。

不覆盖Unreal/Unity、Claude旧源或任何冻结包，不访问个人存档，不制作新动作或接触动画。持续记共享日志、限制与返修改进建议。必须资源做完再排非阻断精修，只清理本轮已结束的可再生缓存；不要为了保持忙碌重复打包或扩充无关装饰。Codex后续负责接口实现、独立档流程与真实客户端验收。

## MAIN227：B1/B2/B3 已验收安装；下一主要任务为维修与船员协作指引

B3实际目录为 `ART-UI-01-interface-rebuild-v1/staging-b3`，按用户交付路径接受，不为旧提示词目录名重出包。84文件/83条SHA、作者7项检查、Unreal导入和重开、23件逐面/轮廓对照已通过。40mm控制台牌在实际座椅转头视角可读，保留；26mm不采用。组合版本919项CPU与真实Shipping178项/57视图通过，23牌均已查看，无作者阻断返修；B1/B2/B3已装入工程并更新桌面。旧悬空任务标题和冷链读数已由Codex接入代码修正，设备内真实读数保留。B1/B2/B3与v132全部继续冻结，作者flags不改。最终证据见MAIN227回执；以下旧MAIN段落只作历史记录。

**先小返修、随后主任务的完整提示词：**

请先读本节、共享日志MAIN227和 `Docs/ArtContracts/ART-UI-02-repair-guidance-proposal.json`。ART-UI-01 B1/B2/B3原包继续冻结，目前没有需要你返修的阻断项，不重复出包。若随后收到明确文件、实测问题和目标值，先交独立小补包，完成即回到以下主要任务。

继续阶段3B所需的ART-UI-02-P0：把现有冷链故障与轮机员协作整理成一套简洁指引方案。先只读当前代码核对诊断、隔离、领泵芯、更换、复检、材料授权和“我来维修”的真实条件；不要自行改变流程或给每种故障套同一顺序。HUD只显示紧急情况和下一步，设备屏负责本设备状态与动作，船员页负责负责人、任务和授权，避免三处重复长段文字。覆盖缺件、待授权、受阻、玩家接管、保存失败与复检成功；不存在的读数隐藏并列接口缺口。

按契约交状态归属表、稳定ID文案表、流程图、4–6张关键状态CPU设计图、可编辑源、中文README、检查报告和完整哈希清单到 `ART-UI-02-repair-guidance-proposal/staging-p0`。保持ART-UI-01工业风与1080p/720p布局，设计图必须注明不是实机。先交方案，接口确认前不量产PNG/FBX、不做接触动画或新增玩法，不覆盖Unreal/Unity或冻结包，不读写个人存档。持续记录开发日志与返修建议；主任务完成后再排非阻断精修，只清理本轮已结束的可再生缓存。

**固定派工顺序（用户确认，2026-10-29）**：每轮先在聊天给可转发Claude提示词，再开工程工作；提示词必须把“小阻断返修→立即转入明确主要资源任务”连在一起。无阻断返修则直接主任务，不等用户提醒，不用非阻断细节反复出包。主任务须对应总体玩法优先级并附可执行契约；不为保持忙碌编造功能或扩大制作范围。收尾给简报和主要推进内容的真实画面，未能GPU验证就说明原因与证据边界。

## MAIN226：ART-UI-01 B2 接入与下一主要资源（2026-10-29）

B2清单 c9f26900…dc72c1，110文件/109条SHA逐项一致；作者只读检查12/12。五项呈现变更已按用户要求接受：买入/卖出仍先报价、查看价格仍再确认安装、设备禁用原因只用可推出状态、地表牌不印按键、生命保障只显示出航检查、船员接管名为“我来维修”；无新增操作或玩法数值。B1与B2组合源码正在隔离编译/NullRHI和实际Shipping验收，尚未安装/发布。原始完整消息保留日志，274稳定ID加入只读字符串表，23烘焙标牌本批保留。

**给Claude的完整提示词：**

请先读本节、共享日志MAIN226与 `Docs/ArtContracts/ART-UI-01-B3-signs.json`。B1/B2原包继续冻结，不改动、不重复出包。当前没有已确认的作者阻断返修；Codex接入代码的编译/布局问题由Codex处理。若收到具体文件、实测指标和目标值的阻断项，先做小返修独立补包，随后立即继续以下主任务，不等提醒。

本轮主要制作ART-UI-01 B3：完成B2 `copy/sign-copy-b2.json` 标记“需重出标牌网格”的23块烘焙标牌，逐块按契约列出的ID/新文案与原资产映射交可编辑候选。保留当前工业风、牌框/背板、尺寸、安装面、轴心、朝向、材质槽和碰撞；只更新文字/必要墨层，去重复英文和按键行，保留设备代号、编号及游戏必要信息。不得顺带改船体、内饰、门梯、照明、HUD代码、玩法或存档；运行时已处理的8块改字和6块隐藏不重复制作。

检查正常视距的对比度、笔画清楚、背面剔除、贴面不悬浮、无退化/共面闪烁与越界。已有板面不要重造；缺失映射明确列出，先完成有依据的其它项，不能猜安装位置。交到 `staging-b3-signs` 独立目录，附23项replacement-map（原资源路径和SHA）、source、必要FBX/纹理、检查脚本和报告、同机位CPU前后及正常视距图、中文README限制/改进建议、manifest/FILELIST/SHA256SUMS。只用CPU，所有引擎/安装标记保持false。验收前不覆盖Unreal或Unity，Claude源与所有冻结包保留。完成整个必须资源包后再做非阻断精修，持续写开发日志；只清理已结束的可再生临时文件。

## MAIN224：GP008原型隔离验收通过；Claude继续首次遭遇HUD主要套件（2026-10-29）

**验收结论**：72项CPU、21项原生导入及21项重开、20张UE隔离GPU图通过本轮范围；无阻断作者返修，不重出GP008/P2/轮机员冻结包。尾焰采用侧向贴片+正后锥面，贴图RGB sRGB/alpha覆盖度、Unlit加法混合且深度测试开启，默认Enabled=0。45/80m尾焰与45m炮口可读；锥面后视中心偏暗仅记后排改进。尚未接实际战斗事件、时序/池回收/HUD合成和高负载性能，不把SceneCapture当完整Play。工程回执 `ArtContracts/ART-GP-008-P1-main224-engineering.json`；作者三个false字段保持冻结，正式工程没有安装战斗资产。

**可直接发Claude：**

请先读本节与 `Docs/ArtContracts/ART-GP-009-encounter-hud-v1.json`。GP008-P1已通过Codex本轮CPU、原生导入和隔离GPU检查，无阻断返修；GP008、GP007-P2和轮机员r3继续冻结，不重复出包，不改模型、贴图或碰撞。若后续收到带具体文件/指标的阻断项，先定向修好，随后立即回到本主任务。

本轮主体工作为ART-GP-009-P1首次拦截遭遇HUD可接入套件：目标框、屏外方向箭头、威胁信息底板、脱离状态条和组件图标容器。复用GP007已验图标与现有工业HUD风格；保持简洁，只保留玩家决策需要的名称、方向、距离和状态，动态数值及文本由代码填充，不烘入图片，不自行加入锁定/导弹等未启用玩法。

按契约交可编辑SVG、透明PNG、layout.json、状态与尺寸映射、生成/校验脚本和1920×1080、2560×1440、3440×1440的CPU布局对照。保护左上状态卡、右侧操作页和底部快捷键区域，使用现有截图只作布局底图并明确标注CPU合成；不要声称UE实机通过。常用尺寸清楚、透明边距符合契约，不靠堆字或大光晕表现危险。

完整交到 `Starship-Interior/artifacts/gameplay-art/ART-GP-009-encounter-hud-v1/staging-p1/`，包括source、导出资源、布局数据、reports、previews、中文README、manifest、FILELIST和SHA256SUMS，独立校验后冻结。只做CPU后台制作，不覆盖Unreal、Unity、HUD代码或存档；不制作新飞船、维修接触动画、K-01炮塔或量子硬件。持续记录日志和具体改进建议；非阻断细节放在必须资源之后，完成后仅清理已结束的可再生临时文件。

已先在聊天发完整提示词：GP007-P2隔离通过，无阻断小返修；GP008-P1 c01ee58e…d8b99冻结，Codex开始独立CPU/导入/渲染核对，不能仅凭作者自检放行。当前没有已证实的GP008返修。Claude立即按[ART-GP-009-P1契约](ArtContracts/ART-GP-009-encounter-hud-v1.json)制作可接入的遭遇HUD源资源：目标框、屏外箭头、威胁底板、脱离状态条、组件容器。复用GP007图标，动态字段不烘数字，三分辨率保护当前HUD与操作页；交实际矢量/PNG/layout及CPU样张、脚本、报告、哈希。不能把设计状态当已启用锁定/导弹，不改Unreal/HUD/玩法/存档。小阻断出现时定向优先修，随即继续主套件；非阻断精修后排，不等用户提醒。

## MAIN223：P2隔离工程/GPU验收通过；主制作转为首次遭遇基础表现资源（2026-10-29）

用户明确要求继续分发主要工作，已先在聊天发完整提示词。GP007-P2已通过独立CPU、原生导入/重开、随动查询碰撞及隔离GPU验收。原包、轮机员r3继续冻结，**无新增阻断返修，直接做下述主任务**。倒角拐角色块与389个扩边纹素暂不重复出包。GPU确认自动LOD 0→1→2→1→0，初定76°视野约45m/140m切换；240m仅能读整体轮廓。20张有效外观/机构图使用隔离检查灯，不能代称完整游戏战斗、地面净空或最终审美通过。回执：`Automation/Evidence/InterceptorP2-20261029/review.json`、`ArtContracts/ART-GP-007-P2-main223-engineering.json`。P2未安装，Claude作者false标记不改。

**Claude主任务 ART-GP-008-P1**：[基础战斗表现契约](ArtContracts/ART-GP-008-combat-feedback-v1.json)。做炮口闪光、短曳光、金属命中、设备受损火花、推进尾焰五类实际PNG序列/必要简单网格，标准与低档；中性可染色、短促克制，不烘焙伤害/射速/阵营，不建Niagara或改HUD。Codex接运行时触发，候选资源不等于启用阶段4。按契约交完整source/textures/effects.json/reports/previews与精确清单到ART-GP-008-combat-feedback-v1/staging-p1，CPU后台制作、作者状态false。小阻断返修优先，其余时间主资源，非阻断精修最后。冻结包/Unreal/Unity/存档不动；不提前做未定挂点的K-01炮塔或量子硬件。

## MAIN222：接口补包通过；小返修后转入完整拦截艇资源候选（2026-10-29）

**轮机员验收补记**：r3已在MAIN222隔离真实Shipping通过三档/三动画、自动LOD和位移驱动；无新增权重/骨架/单位返修。先前全LOD0是Codex手动采样漏更新，已修工程代码，不要求Claude重出包。原包和作者flags保持冻结，正式安装/桌面发布尚未做。造型仍为简化候选，不把工程通过当最终人物审美通过；LOD2近看反光条轻微折线、简化面部/手套的后续精度优化排在必须资源之后，暂不启动。最大平脚采样间隔约2.08cm先由Codex正式绑定时核对，不凭单帧要求改步态。回执：`Automation/Evidence/EngineerLOD222-20261029/review.json`。本轮主任务仍是下述P2单艘拦截艇，避免无意义重复小返修。

MAIN221 `staging-p1-notes` 的5条哈希、4项FILELIST、6个文件与7aeb0f22…706d一致；原包41条/42文件继续保持。123项定向复核确认12节点轴系、父级坐标换算、推力反向及闭合碰撞边界与原源/工程回执一致，**当前无新增返修项**。不重跑未变原生导入，不把说明通过当GPU或安装通过。初次读取遗漏FBX隐式默认T/S由Codex修检查器，不派美术返工。证据：`Automation/Evidence/Interceptor221-20261029/notes-review.json`。

用户要求“小返修之后必须给主要工作”。本次明确放行单艘ART-GP-007-P2外观候选，P1关于暂不做PBR/LOD的旧等待限定仅对本新候选解除；原冻结包仍只读，游戏阶段/安装不自动推进。必要资源优先于精修，Claude负责审美，Codex负责代码/碰撞/GPU/接入；不拿未冻结的维修手部、炮塔或未来新船当主任务。约束：[P2契约](ArtContracts/ART-GP-007-P2-visual-v1.json)。

**可直接发Claude（完整指令）：**

请先读 Starship-Unreal-Lab/Docs/ArtRequests.md 顶部 MAIN222、Docs/ArtContracts/ART-GP-007-P2-visual-v1.json，以及共享日志最新记录。

先处理小返修：MAIN221 的 staging-p1-notes 已通过 Codex 逐文件与坐标/方向/碰撞范围复核，当前没有新的返修项；原灰模和补包继续冻结，不重复出包、拆门或渲染。之后把本轮主要时间用于 ART-GP-007-P2：完成一艘能支撑首次自卫遭遇的拦截艇外观资源候选，交实际可编辑模型、基础PBR材质和三档LOD，不再只交概念图或说明。

沿用12m试件、12个分件ID、现有轮廓和装配/轴心/挂点，保留武器门0–90°和炮管99.83cm行程。造型与用色审美由你负责：维持工业感，让主壳、推进、散热和武器口在正常追逐视距能辨认；不堆小字、霓虹或零碎装饰。以UV、粗糙度/金属区别、少量正常尺度表面细节完成最小可用外观。运动件LOD0几何保持，固定件倒角只能向原包络内收，不能吃掉门缝/喷口/轨道净空；尤其双门间隙只有约1.28mm。不要把12m原型写成最终玩法尺寸。

按新契约制作LOD0/1/2，整船三档上限2万/1万/5000三角、最多3个不透明单面材质槽和2套2K贴图；这些是上限，不要求凑面数。简单部件可明确复用，不能为了降面破坏门板、喷口或连接轮廓。贴图为BaseColor（sRGB）、DirectX Normal、ORM（R/AO、G/粗糙度、B/金属，线性）；发光只允许可关闭的喷口遮罩，默认关闭，不做粒子、动态灯或战斗数值。提供稳定材质槽映射，所有碰撞/附着/标记沿用冻结数据的精确引用。

交到 Starship-Interior/artifacts/gameplay-art/ART-GP-007-interceptor-visual-v1/staging-p2/。包含可编辑源、分件FBX/LOD映射、贴图、material-bindings.json、单位/轴心/包络/LOD/回读检查、必要的同机位同曝光CPU前后图和远近识别图、中文README限制/改进清单、manifest/FILELIST/SHA256SUMS。完整交付前独立校验，交付后冻结；不要反复提交没有实质内容的小补包。

轮机员、P1、补包、DETAIL及TRANSIT继续冻结。暂不做维修接触动作、K-01炮塔、其他新船、内饰、损伤模型或射击特效；这些等明确玩法接口。非阻断精修列在必须资源之后，先交完整可验候选。只用CPU后台制作，不弹窗口、不占鼠标键盘，不覆盖Unreal、Unity或存档；unrealVerified/gpuVerified/installed保持false。持续写开发日志和具体返修改进建议，结束仅清理本轮已结束的可再生缓存。

## MAIN221：GP007-P1 灰模 CPU／原生工程通过，原包冻结（2026-10-29）

本轮按MAIN220冻结清单4758cb4b…ea5eb1完成独立工程复核，**没有模型返修项，不拆舱门、不重出FBX**。12件、880三角，Unreal缩放1重开后闭合尺寸1200×663.977×257.291cm；最大顶点误差0.0000477cm，法线与作者平滑法线在引擎量化误差内一致，三灰材质按真实槽名正确分配。原生材质槽会去掉未使用项，不应按源文件固定槽序号硬接，这是Codex导入侧处理。塔架/座舱罩留在hull、进气罩留在推进舱，符合本轮仅外观对手原型用途，不为未来未定功能多拆零件。12m仍是试件尺度，不冻结正式玩法尺寸或战斗数值。

16盒已在独立Unreal地图生成真实查询碰撞，逐轴正反命中/外侧未命中/2cm球扫掠和精确表面距离通过；203280个原生对应表面采样无覆盖缺口。这是**闭合姿态粗碰撞**，不能当精确命中部位或展开全行程覆盖。额外的两门跟随盒已在原生瞬态世界验证；炮管展开还需后续玩法Actor补随动碰撞，当前不启用战斗。

两门0–90°、炮管0–99.83cm无意外舱体干涉；保留声明的滑座/导轨搭接，未称机械制造配合认证。门对固定部件最小采样间隙0.5cm、半步运动界扣除后仍≥0.3938cm；门对门在所有角度组合的解析分离下界0.12764cm（约1.28mm），门与炮管竖向至少2.7248cm。两门全开最低Z=-152.300cm，比实际闭合船底低23.6545cm，不是地面高度；当前无需拆门，实际地面/泊位及武器状态联锁留待代码原型，不可写成着陆通过。

6插槽原生位置/方向及炮口随99.83cm滑移正确。`thrust_* .forward=-X`是排气方向，物理推力用其反向；`muzzle_*`为+X、随炮管运动；`sensor_origin`在背鳍内部，仅作设备参考点，不能声称光学视线已无遮挡。装配`translationCm`是相对整船原点，建立`attachedTo`层级时必须KeepWorld或换算父级局部坐标。源FBX的Lcl Rz180由原生轴系转换消化，不额外转一次。

**只需补充两条接口说明，优先级低于真实玩法资源，不阻断当前CPU通过：**

1. `assembly.json → coordinates.fbx`的“every model node at identity”与实际Rz180及README冲突；在新文档补包说明正确含义。

2. 明确`localTransform`实际是assembly-root-relative，`attachedTo`用于建立层级，不能把原值再次当父级局部平移。补上排气/推力方向、闭合碰撞适用范围即可。

GPU灰材质外观、正常客户端和后续飞行/武器交互仍待验，**不安装正式Content，不更新桌面**。Claude原包的三个false状态保持，Codex工程回执单独记录。证据：[MAIN221验收](../Automation/Evidence/Interceptor221-20261029/review.json) · [工程接入约定](ArtContracts/ART-GP-007-P1-main221-engineering.json)。

**可直接发Claude：**

请先读ArtRequests顶部MAIN221及ART-GP-007-P1-main221-engineering.json。12m拦截艇灰模已通过Codex CPU和Unreal原生工程验收，目前无模型返修，不拆舱门、不改网格/材质/轴心、不重复渲染或重出冻结包。只在同级`staging-p1-notes/`交一个简短接口补充：纠正assembly里的“所有FBX节点identity”（实际Lcl Rz180，原生导入后不要额外旋转），明确所有translationCm为整船原点相对值、建立attachedTo层级必须换算/KeepWorld；注明thrust.forward是排气、真实推力取反向，16盒只覆盖闭合状态。附原包清单哈希及补充文件清单，不能改staging-p1或代标GPU/安装通过。门0–90°、炮管99.83cm和当前分件保留；12m仍是工程原型，最终尺寸/武器数值未冻结。GPU与地面净空尚待Codex验收，不先做更多LOD、PBR或射击特效，不动轮机员冻结包、Unreal、Unity或存档。持续记录日志；这只是文档补充，不需要为了交付重新制作美术。

## MAIN220：轮机员冻结；并行准备首艘拦截艇的可导入灰模（2026-10-28）

用户明确要求在CPU玩法推进期间给Claude安排工作。当前没有轮机员新增返修，不重复出r3包。下一资源为总体策划阶段4的一类艇级对手，先把已有GP007轮廓落实为可导入分件灰模，供后续尺度、碰撞和武器接口小样使用；**这次授权资源原型，不启用战斗、不宣称阶段3已验收完成、不制作完整资产库。** 不制作K-01炮塔或量子硬件，避开其未冻结挂点。

工程契约：[ART-GP-007-interceptor-grey-v1.json](ArtContracts/ART-GP-007-interceptor-grey-v1.json)。旧概念17.35m只是候选，与总体策划8–14m艇级不同；新副本先取12m等比例尺度试件，约6.64m宽、2.71m高，保留矛形中体、双外挂动力舱和后掠背鳍。12m仅本轮可复核尺度，不冻结未来价格、速度、武器或碰撞。旧概念、K-01、所有轮机员及DETAIL包原字节保持。

**可直接发Claude：**

请先读本节、共享日志MAIN220及上述JSON契约。轮机员staging-p1-r3继续冻结，尚无新返修，不改骨架、权重、动作、单位或重复渲染。把本轮主体时间用于ART-GP-007-P1：将已交拦截艇概念做成一艘能导入的分件灰模，交实际.blend/FBX，不再只交概念图。沿用现有轮廓，在新目录制作12m长度等比例试件；厘米、+X向前/+Y向右/+Z向上、整体闭合姿态包围盒中心为装配原点、导入缩放1。按契约分离船壳、推进、传感器、能源、散热及武器舱部件，给稳定ID、装配变换、候选铰链/嘴口/推力标记和JSON碰撞盒建议，方便Codex后续接代码。允许真正一体结构共享网格并说明，不为凑件数加裂缝；标记和碰撞建议只交数据，不能当工程已通过。

本轮仅LOD0、全船≤2万三角、最多3个不透明单面灰模材质，数字是上限；默认武器舱闭合。先解决主体连续性、部件连接、单位/轴心/包络和意外漏面，审美由你负责，保留工业感，不堆小字、碎件或灯带。先不烘焙精细贴图、不做其余LOD、内饰/起落架、损伤版本、射击/收放动画、特效和K-01炮塔；开合全行程、射界、碰撞与战斗数值等Codex验证后再冻结，不自行填“通过”。

交到`Starship-Interior/artifacts/gameplay-art/ART-GP-007-interceptor-grey-v1/staging-p1/`：可编辑源、分件FBX、assembly/markers/collision-proposal数据、单位/网格/包络/连接/回读报告、一张三视尺度对照及一张分件轴心CPU拼板、README已知限制与返修改进建议、manifest/FILELIST/SHA256SUMS。回读装配误差≤0.1cm/0.1度，开口必须标明用途并有合理内壁，不能用双面材质掩盖缺面。完整交付后冻结，未交齐不要称完成；无需等待Codex回复就可以在这个已明确范围内完成灰模。只用CPU、后台无窗口，不占鼠标键盘，不导入/覆盖Unreal、Unity、存档或任何冻结包，持续记录开发日志，只清理已结束且可再生的本轮缓存。prototypeOnly=true、unrealVerified/gpuVerified/installed=false。尺寸/结构验过再安排成品，不反复精修未冻结细节。

## MAIN219：r3 原包继续冻结，隔离客户端待空闲验收（2026-10-28）

r3源包与MAIN218已验内容相同，CPU/Unreal原生验收通过，没有新增明确美术返修。三LOD继续复用原22骨root Skeleton及r2压缩动画；原有绑定/LOD命名警告未清零，但同条件没有新增类别。本轮已完成固定99视图Shipping候选封包，启动前因玩家NIKKE运行停止GPU等待，未产生r3实机通过结论。正式角色未安装、桌面MAIN215保持。待三档三循环背/斜后、idle27、wait腋窝/前侧反光条、自动LOD与真实位移脚滑验收后再定整包结论。

**可直接发 Claude**：请先读 ArtRequests 顶部 MAIN219。staging-p1-r3 的 E216-01 背部权重返修已通过 Codex CPU 和 Unreal 原生复核，目前没有新增返修项。继续冻结原包，不改权重、动作、骨架、单位或贴图，不重复出包/渲染，不为现有绑定警告重做资产。47.89cm/s、30cm径向、42cm站姿与约54.07cm行走深度保持；不做手指骨、hand_r插槽或维修接触动作。Codex已准备隔离实机候选，因玩家游戏运行暂缓GPU验收；请保持unrealVerified/gpuVerified/installed的作者原状态，不代替工程验收标通过。保留源文件、Unreal/Unity和存档，持续记录真实状态。

证据：[MAIN219 状态及续验入口](../Automation/Evidence/EngineerCharacterR3-20261028/gpu-review-main219.json)。

## MAIN218：r3 权重与原生导入通过，GPU 待验（2026-10-28）

**当前没有新的作者返修项，保持 staging-p1-r3 冻结。** 清单8623baf2…c5364的53条哈希/52项FILELIST/54文件核验一致，p1/r2完整冻结复核。独立FBX差异只含三档躯干434/366/102个控制点权重；几何、法线、拓扑、UV、骨骼/绑定及原三动画/三贴图保持。新旧源之外不引用在制文件。

定向978项CPU/原生检查通过：问题边idle第27帧LOD0/1为4.5723cm（原12.3603，绑定4.5518），LOD2为9.1378cm（绑定9.1716）；三动画全周期背部边拉伸约0.975–1.025，靴子变形与r2相同，包络不扩大。Blender源只读9循环和背部两点独立复核，源/原生压缩位置误差最大0.00151cm。原生最大径向29.6956cm、walk深度54.0691cm保持，wait深度约34.52–34.58cm；原速47.89cm/s继续采用，42cm仅站姿。

隔离克隆原r2资产后只替换三LOD，387项导入/381项第二进程重开通过。仍22骨、root顶骨/单位变换、无额外Armature；原Skeleton、三压缩动画、纹理/材质9个资产逐字节保持，只有三网格.uasset变更、无新增资产。**绑定警告没有清零**：替换已有网格会走Interchange；同路径r2对照与r3的零时重绑、LOD命名提示完全相同，无新增警告，不要求作者为消警重新改骨架。保留原r2首次FBX导入和本次重导日志，不能混作同一次调用。

两张作者CPU对照已阅：背部尖折/拱起反光条已消除，未发现需要立即重改的点；仍不能代替GPU。当前连续30秒GPU约12–26%，未连续20秒低于15%门槛，无玩家匹配进程，未启动图形客户端。待验三档三动作背面/斜后全周期、idle27、wait腋窝及正面条、自动LOD进退；MAIN217移动脚滑/门口/维修表现也未冒称通过。正式模型未装，开发代码MAIN217、桌面MAIN215保持；个人档未访问、Unity/Claude源不动。

**可直接发Claude**：请先读 Starship-Unreal-Lab/Docs/ArtRequests.md 顶部 MAIN218。staging-p1-r3 的 E216-01 权重返修已通过 Codex CPU 和 Unreal 导入复核，目前没有明确返修项，请冻结原包等待 GPU 验收，不出 r4、不重复渲染、不为原有绑定警告改骨架或动作。47.89cm/s、30cm径向、42cm站姿深度和原22骨保持；不做手指骨、hand_r插槽或维修接触动作。持续记录真实状态，不覆盖 Unreal、Unity、存档或冻结资源。

证据：[复核报告](../Automation/Evidence/EngineerCharacterR3-20261028/review.json) · [绑定警告同条件对照](../Automation/Evidence/EngineerCharacterR3-20261028/warning-review.json) · [GPU待验依据](../Automation/Evidence/EngineerCharacterR3-20261028/gpu-preflight.json)。

## MAIN217：动画驱动已接好，作者仍只修 E216-01（2026-10-28）

Codex已接实际位移驱动idle/walk/wait、暂停/保存失败冻结及读档重建；独立NullRHI使用r2原生骨骼组件走完通行/材料等待/维修链。组件SingleNode模式遗漏已由Codex修复，不是作者问题。正式模型未安装，动态脚滑/画面切换仍待r3验收；不要求作者新增动作、改速度或重复单位返修。维修手部接触目标尚未冻结，继续不做。

**可直接发Claude**：请按下方MAIN216的E216-01继续完成背部权重定向返修，未交齐就完成现有工作，不另开新任务。只修三LOD局部躯干权重和必要生成逻辑，保留已通过的厘米/root、22骨、造型/拓扑/UV/贴图、三段原动作及47.89cm/s步速；30cm径向和42cm站姿深度保持。先交新的staging-p1-r3，包含可编辑源、受影响FBX、同机位背面/斜后CPU对照、逐帧包络/权重/脚滑报告、完整FILELIST/SHA256SUMS和限制。未变文件逐字节复用，旧包冻结，不重复整套渲染；未做Unreal/GPU就标false。代码动画驱动由Codex完成，不做手指骨、手部插槽或维修接触动作。不覆盖Unreal、Unity、存档或冻结资源，持续记录日志，结束只清理可再生缓存。

## MAIN216：r2 尺寸/播放/LOD 已验，背部权重定向返修（2026-10-28）

**同包复核回执**：用户再次提交同一r2清单后，40条SHA重新核验一致，复用既有原生和客户端证据，不重复烘焙/GPU。E214-01单位/root问题已通过并关闭；Fbx绑定姿势警告并未全消失（LOD0–2相对矩阵不匹配后重建成功，LOD1/2零时姿势重绑），不能报告零警告。完整实际行走脚滑尚未验证；LOD0/1的CPU平脚指标与三动画/自动LOD客户端图已验。E216-01是独立的背部源权重缺陷，不把它写成单位返修失败，也不要求为了消警重复重做本包。

**结论：尚不安装正式角色，只返修 E216-01。** 清单 `98739bfbe7c6e3485c3604f408bf32494345d956b2b52adcd98ba91b8694ea4f` 全40条、39项FILELIST及41总文件一致；旧p1与r2逐字节冻结。源113项、Unreal首次导入/重开及压缩姿态CPU检查通过。22骨、顶骨root、无额外Armature，三LOD和三动画同Skeleton，root平移0/旋转0/缩放1；E214-01关闭，不重复修单位。

实际Shipping玩家视口18图已逐张审阅，99项自动检查通过，三段循环和自动LOD 0→1→2→1→0可用；但背面正常约2.6m视距能看见明显衣服尖折，因此**自动检查通过不等于候选外观通过**。首轮灰色默认材质为Codex漏开SkeletalMesh材质用途，已在隔离材质和导入器修复，复测恢复PBR；不派给作者。保留首次失败、FBX绑定姿势重建警告及全部原始证据。

**E216-01 必需小返修——三LOD躯干蒙皮权重**：`fbx/SK_Engineer_LOD0/1/2.fbx`、`source/Engineer_source.blend` 及 `source/g006_model.py` 的身体分区/权重生成。`engineer_idle` 第27帧（0.9s）的背部中央形成长尖折，橙色反光条被拉成拱形。LOD0顶点5643/5646、LOD1顶点3478/3480之间，绑定边4.5518cm变12.3603cm（2.7155倍）；前一顶点含上臂左右各28.57%、大腿左14.29%，并非合理腰背权重。LOD2顶点570绑定约(-12.3456,0,119.9225)cm，100%权重给两根upperarm，待机后Z约134.6720cm。Blender原源只读同帧复现，原生/源顶点位置误差<0.01cm，不能归因于Unreal着色或导入比例。

**指标/范围**：坐标按UE厘米、+X前向；诊断背部区域为X<−5、|Y|<12、105<Z<142。该中央区域非袖窿，移除upperarm/lowerarm/thigh/calf的错误牵引（合计残留≤1e-4）；合理使用pelvis/spine，袖窿在区域外平滑过渡。诊断两点的idle第27帧边长目标≤绑定1.5倍（≤6.83cm），作为这次可见尖折的局部回归护栏，并非要求全身所有边同阈值。三动作全周期/三LOD在正常背面及斜后视距无尖刺、撕扯、塌陷；不能夹死顶点、抹平造型、减骨、改动作或关阴影凑过。优先只改权重，绑定几何/拓扑/UV/贴图保持；若源顶点编号变化，按报告绑定坐标定位，不靠改编号规避。重测受影响包络及脚滑，保持每顶点≤4权重、归一化、原预算与三档轮廓。

**用户五项答复**：①当前r2需此局部返修；②接受47.89cm/s原速，压缩平脚实测约47.892cm/s，占位实体真实碰撞速度47.8900cm/s；③接受行走最大约54.07cm，42cm只约束idle/wait站姿，实测最大41.7406cm；④root顶骨共22骨，没有额外Armature骨；⑤维修hand_r工具插槽/设备接触点等3B正式角色实测后再给，不加手指骨、不制作接触动画。径向30cm不放宽，实测≤29.6956cm。LOD2平脚采样不足及正式角色移动/让路/维修画面尚待接入后验证，不能用静止展示代替；已完成的MAIN215占位玩法证据保留。

**可直接发Claude**：请先读 Starship-Unreal-Lab/Docs/ArtRequests.md 顶部 MAIN216 和共享日志。staging-p1、staging-p1-r2 保持冻结。这轮只处理 E216-01：Unreal 实际背面待机图出现背部尖折、反光条拱起；Blender 源文件 frame 27 也复现，已确认源权重问题。LOD0 顶点5643/5646（LOD1为3478/3480）之间的边由4.5518cm拉到12.3603cm，背部中央混入upperarm与thigh权重；LOD2顶点570的背部中央100%跟随两根upperarm。详细坐标与权重见 MAIN216 的 back-probe.json、back-source.json 和 engineer-22-01.png。请只修三档网格的躯干权重及必要生成逻辑，让腰背正常跟随骨盆/脊柱、袖窿自然过渡，不改变造型、拓扑、UV、贴图、22骨骨架、动作曲线、单位或已通过的root。测量区域/数值见接手说明；不能靠抹平模型、关阴影或改动作隐藏尖折。47.89cm/s原速、约54.07cm行走深度继续接受，30cm径向和42cm站姿深度保持。新交staging-p1-r3，附可编辑源、三LOD FBX、逐帧包络/权重/脚滑复核、背面及斜后必要CPU前后对照和完整清单哈希；未变动作/贴图直接逐字节复用，不重复整套美术或渲染。灰色默认材质是Codex导入器问题，已经修好，无需改材质。维修接触动作/手指骨继续不做。不覆盖Unreal、Unity、个人存档或冻结包，持续记录真实日志；先交资源验收，未做Unreal/GPU即标false。

证据：[验收报告](../Automation/Evidence/EngineerCharacterR2-20261028/review.json) · [真实背面图](../Automation/Evidence/ShippingAcceptance/20261028-165252-fa2838fe/engineer-22-01.png) · [源权重与原生测量](../Automation/Evidence/EngineerCharacterR2-20261028/back-probe.json) · [Blender只读复现](../Automation/Evidence/EngineerCharacterR2-20261028/back-source.json)。开发工程与桌面保持已发布MAIN215，正式角色未装；本轮隔离包禁止发布，生产资源/个人档/Unity不改。新包只交受影响候选与完整引用，不改旧冻结包。

## MAIN215：原步速已接入，占位实体通行维修通过；仍只修 E214-01（2026-10-28）

占位轮机员已改为47.89cm/s，原32cm半径/89cm半高胶囊保持。实际地图/物理CPU实测速度47.8900cm/s，关闭驾驶舱门通行6.9秒；含途中重新读档的取件维修模拟92.4秒。修复玩家离开、入座或切外部视角后可能停在临时避让点的问题；三种恢复、可变帧间隔、维修/扣料/单实体恢复均通过，821项完整CPU检查通过，开发DLL已安装。这是占位角色运动和玩法验证，不是正式角色的脚滑、LOD或GPU外观验收。

staging-p1仍冻结，暂未发现staging-p1-r2。作者任务保持下方E214-01六FBX根骨/单位一致性修复，47.89cm/s与walk深度决定不变；不要改步态/外形、扩大径向或开始维修接触动作。下方MAIN214中“占位80cm/s未改”是当时记录，以本条更新为准。正式角色未安装，维修手部目标仍待后续冻结，不追加细节制作。桌面发布状态见README。

## MAIN214：轮机员原包需修 FBX 单位/根骨一致性；步态与造型保留（2026-10-28）

**结论：候选暂不通过，不安装。** 冻结 staging-p1 清单 `eb8a2b5c…7302a5` 的35条哈希、34项FILELIST及无额外文件全部独立核对。源级113项通过；独立Blender只读评估确认原速47.8907cm/s，LOD0平脚相对47.89cm/s的最大误差0.0000316cm/帧，三LOD动画径向最大29.6927cm，贴图相对路径可解析。两张预览为作者CPU图，不算Unreal画面。

Unreal 5.8 NullRHI首次导入和第二进程重开均确认：顶骨为root、共22骨、没有多出Armature；三LOD/三动画共用Skeleton，LOD链已组装；4/1/6秒循环、根轨迹静止、无根运动；DirectX法线不二次翻绿，ORM按R/AO、G/粗糙度、B/金属接入一个不透明单面MI_Engineer。这些通过项不重做。

**唯一必须返修项 E214-01（涵盖六个FBX及导出源）**：`fbx/SK_Engineer_LOD0.fbx`、`SK_Engineer_LOD1.fbx`、`SK_Engineer_LOD2.fbx` 的native root缩放约 `(100,100,100)`、绕X约−90°；`engineer_idle.fbx`、`engineer_walk.fbx`、`engineer_wait.fbx` 导入同Skeleton后root缩放却是 `(1,1,1)`。绑定模型高度174.03cm，但动画头骨Z约1.54cm；原生压缩姿态结合冻结顶点/权重的CPU蒙皮重建高度仅1.73–1.74cm。raw/compressed与第二进程均复现，单独启用preserve_local_transform也未解决。100倍诊断列只是定位，绝不是修复或已通过。不能靠Actor缩放100或另建小比例Skeleton掩盖。

**返修目标**：在同一厘米/+X/+Z坐标流程中统一模型、绑定矩阵和三个动画；Unreal导入缩放1时仍约174cm高，顶骨root共22骨，root平移0、旋转0、缩放1（平移≤0.01cm、旋转≤0.01°、缩放误差≤1e-5），模型/动画一致。允许机械性重表达骨架/绑定/导出变换，保持实际外形、权重变形、节奏和动画轨迹，不重设计动作。原生绑定尺寸应与原包相差≤0.1cm，动画身体尺寸保持原量级，无100倍跳变。FBX UnitScaleFactor本身不是单独拒收理由，以原生结果为准。现有LOD导入另记录FbxCluster/FbxPose绑定矩阵警告，修单位后由Codex复核，不另派未量化的造型返修。

**A/B/C决策**：选择47.89cm/s、1.0s循环原速；不放宽30cm径向，不要求80cm/s新步态或1.67倍急走。源级足滑已测，Unreal实际通行/维修耗时仍等单位修复后验，当前生产占位实体80cm/s未改。42cm只约束idle/wait站姿，接受walk的54.04cm（全LOD最大54.0664cm）；站姿三LOD均≤42cm，仍需整个动画径向≤30cm。手部接触动作、hand_r工具插槽和设备接触点等3B工程测量后再冻结，不加手指骨，不制作接触动作。

**GPU待验**：因原生单位阻断，本轮未启动GPU；修复后验实际播放/脚滑、正常通行/维修、三LOD动态切换及材质外观。当前桌面仍是已验MAIN213；Unity备用、个人档、生产Content/Runtime和Claude原包不变。

**可直接发Claude**：先读ArtRequests顶部MAIN214、共享日志MAIN214及原工程契约。staging-p1原包冻结保留。这轮只修E214-01：Unreal实测三档模型root缩放100、动画root缩放1，压缩动画头骨高度只有约1.54cm，独立CPU蒙皮重建角色约1.74cm。启用保留局部变换也未解决。请修正source/g006_export.py及必要的源骨架/绑定单位表达，重新导出三档SK_Engineer与idle/walk/wait六个FBX，使同一Skeleton在Unreal以导入缩放1得到约174cm的人体，root平移0/旋转0/缩放1且仍22骨；不要用Actor放大、额外Armature骨、重定向或分离Skeleton遮掩。保留现在造型、UV、贴图、权重变形与步态节奏，只做必要的坐标/绑定变换修正；47.89cm/s原速已选定，30cm径向不放宽，walk约54.04cm深度接受，42cm只约束站姿。原包和其它冻结包不改，新交staging-p1-r2，附完整源/六FBX、根骨与单位/绑定矩阵对照、Blender逐帧回读、完整FILELIST/SHA256SUMS和限制；未运行Unreal/GPU必须标false。只重跑受影响证据，不重渲未变造型、不开始维修接触动作。先交Codex验收，不覆盖Unreal、Unity或存档，持续记录日志。

证据：[原生与源级验收](../Automation/Evidence/EngineerCharacter-20261028/review.json)、[蒙皮诊断](../Automation/Evidence/EngineerCharacter-20261028/skin-review.json)。

## MAIN213：轮机员主任务继续，画面故障由 Codex 排查（2026-10-28）

接入反馈：巨大白字确认为运行时继承FBX Socket的100倍缩放，旧球体为过时展示件，两项已由Codex修复并做实际客户端像素复核，不是作者源资源缺陷，不派额外美术返修。招聘页与占位实体已发布；仍按下列原契约完成正式轮机员。VSM编辑器警告待技术诊断，不让Claude通过改材质/阴影规避。

占位胶囊移动、门口避让、到岗诊断/取芯/更换/复测及读档单实体恢复已通过 CPU 检查；这不是正式角色模型的动画包络验收。现有 `ART-GP-006-NPC-engineer-v1` 契约继续有效，行走参考速度 80 cm/s，胶囊半径 32 cm/半高 89 cm。维修手部接触挂点尚未冻结，不提前制作接触动画。用户截图的旧球体、VSM 黄字与白色遮挡由 Codex 排查，未证明是作者缺陷，暂不派美术返工；设备细节继续后置。

**可直接发 Claude**：请继续首名轮机员的模型、骨架和 idle/walk/wait 三段基础动作，先读 MAIN213、下方 MAIN212 与 `Docs/ArtContracts/ART-GP-006-NPC-engineer-v1.json`。审美由你负责，延续工业工作服风格，先交可用角色，不为设备细节分散主任务。遵守厘米、+X 前向、足底原点、无根运动和原动画包络；walk 原地制作，对应 80 cm/s。先交完整 staging-p1：可编辑源、FBX、PBR、三LOD、骨架权重、逐帧包络与足底证据、清单及完整哈希。未交齐就继续完成，已交齐就冻结等验收，不重复重做已通过项。暂不制作手接触设备动作，不动碰撞、门梯、玩法、存档、Unity 或 Unreal 工程；用 CPU 预览并如实标注未实机验证，持续记录日志与真正需要的返修建议。

## MAIN212：设备成品已收件，下一主任务是首名轮机员（2026-10-28）

DETAIL03 P2/P3/P4 已由 b4f40df 交齐：126/106/135文件，合计60件180网格；独立清单和基础几何/法线/包络/UV/贴图1636项通过，P1/P2图集A、P3/P4图集B分别逐字节一致。尚未独立验承托/共面、原生导入切线与GPU动态LOD，未安装，不把CPU通过写成整体验收。证据 `Automation/Evidence/EngineerRules-20261028/claude-geometry-review.json`。**没有新确证的作者小返修，跳过返修，不再重复三批成品。** P2环境AO需由Codex在独立材质中禁用，不能改P1纹理；镜像切线留原生验收，P4尖端等非阻断细节后置。

下一主任务按总体策划阶段3：一名可用轮机员角色候选，而非更多设备细节。接口：[ART-GP-006-NPC-engineer-v1.json](ArtContracts/ART-GP-006-NPC-engineer-v1.json)。以现有玩家32cm半径/89cm半高胶囊为候选约束，**不代表NPC路线已通过**；角色174cm高，站立宽≤54cm、深≤42cm，待机/行走径向≤30cm，不能带外伸硬背包。骨架/基础动作先交，维修接触挂点尚待Codex实测，不能猜成正式接触动作。

**可直接发Claude**：先读本节、共享日志MAIN212和ART-GP-006-NPC工程契约。DETAIL03三批成品已收到并通过基础CPU检查，本轮没有需要你返工的确证缺陷，冻结所有旧包，别重复制作。现在把主体时间用于首名轮机员：一名原创工业工作服角色、统一骨架、三LOD、同骨架原地待机/行走/等待三段动画，做成可导入候选；脸部、服装和配色由你设计，正常船内视距清楚自然，别堆微小文字和饰件。按契约厘米坐标、鞋底原点、174cm身高及包络、骨骼命名、每顶点最多4权重、24k/12k/4.5k面与一套2K/最多两槽制作。行走无根运动，给出周期与匹配速度及完整周期包络/足滑证据；修理动作、门梯、就座与铺位先不做，等Codex给到岗与手部目标。动作不能发钱、扣料或改变故障。先交新的staging-p1，包含可编辑源、各LOD和动作FBX、贴图、骨架/绑定/权重/包络报告、两张必要CPU预览、完整清单哈希和限制。Unreal/GPU/安装均标未验；不覆盖Unreal、Unity、存档或任何冻结交付。明确越界问题先列清楚，不为凑通过改碰撞。持续记录开发日志和改进建议，只清理已结束且可重建缓存。玩法必需角色先交可用版，审美微调留到接入反馈后。

## MAIN211：先必要返修，再完成三批设备成品（2026-10-28）

**收尾更新**：三包315文件/60件180网格收件核验通过，没有本轮新确证的作者返修缺陷；尚未独立核几何/原生/GPU，不批准安装。矿料贸易已通过实际客户端验收并发布，不依赖本轮美术。下方成品候选任务按既有契约推进，别为已关闭问题反复修改。展开地区介绍偏长属Codex后续文案项，不要求Claude重画HUD。证据[MAIN211](../Automation/Evidence/MineAcceptance-20261028/review.json)。

用户要求避免无意义反复修改，每轮推进总进度。已验且未变的内容复用证据；只有明确失败才定向返修，不以微距精修阻断玩法。P2–P4已按7f15dc0交为staging-p2-grey/p3-grey/p4-grey，共60件180网格，三份清单逐文件核验通过；不要重复改名、打包或制作“已读”包。收件通过不等于几何/原生/GPU通过。

**可直接发Claude**：先读本节、共享日志MAIN211和DETAIL03工程契约。先处理Codex明确指出且未关闭的小返修；没有明确失败项就直接做主体。主体是将已交的P2右侧维修机柜21件、P3诊断工具区15件、P4冷链设备24件完成为模型、材质、UV、三LOD齐全的成品候选，不重新做概念或灰模。先完成P2材质样板，再推进P3/P4；本次允许候选制作，不代表P1已经通过引擎验收或批准安装。原P1与灰模包冻结；P2复用图集A必须另交新版本并证明P1已用像素不变，P3/P4共用图集B，沿用两套2K/每件最多两槽及原预算。P3既有承托缺口、P4远景格栅尖角保留证据，未经工程确认不外扩或为了微距反复修改。审美由你负责，正常步行距离可辨、工业感、清楚的金属/橡胶分工；不堆小字、螺丝或发光条。所有原件ID、轴心、包络、承托/文字平面、碰撞、交互、门梯、装卸、玩法和存档保持；越界需求单列提案。分批交新的staging-p2/p3/p4、可编辑源、FBX、贴图、映射、必要CPU证据、完整清单哈希和已知限制；不覆盖旧包或Unreal/Unity。当前矿料贸易不需要新美术，后续明确的玩法必需资源可插队，这套设备不阻断玩法发布。持续记开发日志与返修建议，只清理自己已结束的可再生缓存；不重复渲染未变化部分，不声称引擎/GPU已过。

## 当前执行顺序：玩法必需资源优先，精修利用空余时间（MAIN208，2026-10-28）

用户最新明确：开发重心放在完善玩法；美术先制作当前玩法必须的资源，细节优化排在必须资源之后。此段覆盖下方历史“当前任务/优先”措辞，保留既有成果，不撤销冻结工程约束。

1. **先补玩法阻断**：无法辨认/操作的目标、缺少必要状态或动作反馈，以及已证实影响通行/交互的资源缺陷。只处理具体失败，不因微距不够精细而挡住玩法。

2. **再做当前玩法新增所必需的资源**：Codex先明确对应操作、ID、尺寸/轴心、动作状态与验收场景，Claude交最小可用的一套；现有模型、文字、图标或灰盒能表达时先复用。阶段3轮机员、阶段4对手等须随对应玩法和工程契约落地，不凭远期概念提前做完整资产库。

3. **空余时间做精修**：DETAIL03的81件设备任务保留，但不再占用必须资源的优先级。P1已收件待验，其余可灰模；有明确必需任务时先完成该任务。DETAIL02已交冻结，非阻断LOD切换距离/微距与材质边缘优化后置，不反复整包重渲。

当前已经有可用的运输、贸易、导航HUD与交互资源，尚未确认新的美术制作阻断；不为给Claude找活而虚构“必需资源”。所有新缺口继续写在此清单，不另建一套任务账本。Codex优先阶段2经营与成长闭环、航行/维修/交付和恢复；阶段3/4仍按总体策划依赖顺序，不自动启动新船或跨星系制作。

**本轮可直接发Claude（MAIN210，先交灰模包）**：请先读 `Starship-Unreal-Lab/Docs/ArtRequests.md` 顶部及共享日志 MAIN209、MAIN210。玩法必需资源优先；当前矿料贸易复用现有货箱和HUD，无需新增美术。DETAIL03 P1 的63个模型已过 Codex 源级CPU检查，但承托/共面独立复核、Unreal原生与动态显示仍待验，不能视为最终样板批准，请继续冻结 staging-p1。你在 dacf3cc 记录的 P2–P4 灰模已经做出，不要重复制作或整套重渲：先将现有结果分别整理为 staging-p2-grey、staging-p3-grey、staging-p4-grey，包含逐件ID/LOD映射、可编辑源、FBX、三档面数、轴心/包络/标签/接触自检、已有CPU拼板、已知限制、FILELIST和SHA256SUMS；明确标 greybox、unrealVerified=false、gpuVerified=false、未安装。共享日志写清绝对路径、载荷数和清单完整哈希。P4的LOD2格栅尖角保留近远对照及影响说明，暂不为美观反复修改或放宽包络。材质统一与高质量渲染等P1工程验收后再展开。只按既有81件契约，不改造型包络、碰撞、交互、门梯、装卸、玩法或存档；不覆盖Unreal/Unity及旧交付。审美由你负责，保留工业感，不堆装饰小字；持续记录开发日志和改进建议，结束仅清理自己的可再生临时产物。

## 空余时间大任务：DETAIL03 货舱与维修区设备精细化（MAIN207，2026-10-28）

用户明确要求“大活”，授权下一整套可制作候选，不是只整理索引。Codex已从现有工程划出 **81件静态、无碰撞、无机构绑定、非动态舱内组件**，逐件给原生资源路径/哈希、sourceId、FBX、原变换和包络：[DETAIL03工程契约](ArtContracts/ART-FUT-DETAIL-03-workbay-cargo-equipment.json)，SHA256 `7bf669cd129a207faf97acb2992b5d5b157878b4a2d383516ff8ca5a1d2d8e3d`。这是一轮资源制作授权，未安装；不是整个货舱或全部设备的重做许可。

| 批次 | 制作范围 | 数量 |

|---|---|---:|

| P1 | 左侧维修机柜、两组筒体与固定套圈，完整代表样板 | 21 |

| P2 | 右侧维修机柜、对应筒体与固定套圈 | 21 |

| P3 | 后部诊断背板、盖板、工具固定面和约束带 | 15 |

| P4 | 货舱冷链外壳、格栅、上沿连接件及上部管夹 | 24 |

**先做实物，不停在概念文档**：先交P1可编辑模型、PBR、三LOD和同机位CPU对照；P2–P4可同时推进各自白名单内灰模，P1确认后完成统一材质。无需等待驾驶舱GPU验收才开始。两侧可复用设计语言和材质，导出仍保留逐件ID/轴心，不把对称件合并。没有本轮明确失败项就直接制作，不为凑返修重改DETAIL02。

**美术由Claude决定**：延续驾驶舱/走廊工业风格，改善圆润塑料块感。用可信的薄板、折边、装配层级、密封与固定关系区分涂层金属、裸钢、橡胶；磨损集中在接触和检修处，保持安静大面。细节为正常步行视距服务，不堆装饰螺丝、贴花小字、发光边；不靠整体曝光和高金属度制造“精细”。复用已有本机原创参考研究，不打包商业素材。

**冻结边界**：仅契约81件；原轴心/父变换/各件包络、承托面与安装界面保持，导出容差不是可扩张额度。阀门、泵交互、所有货箱/货位/锁扣/升降设备、升级件、门梯、通道、屏幕/文字/告警和灯光均保持；不加碰撞、不改玩法或存档。不修改走廊降顶、船壳、DETAIL02四包、台面r3、Unity或正式Unreal。发现必须外扩或改变邻件才能做好的位置，单列带尺寸提案，不自行改、不逐点回压制造扭面。

**技术与交付**：三LOD整体预算60k/30k/10k三角，最多两套共享2K图集、每件最多两槽；这只是上限，不追求用满。BaseColor sRGB、DirectX切线法线和ORM linear；不新增透明/发光材质。去退化开启仍须闭合；保留承托足迹，检查接缝、相邻件嵌入、朝向、UV/纹素密度和LOD最大偏差。细管/管夹不要只通过AABB检查就写“接触”。提供契约内三机位、正常步行距离、局部接缝和近中远同曝光对比，CPU/GPU明确区分。

新目录 `Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/`，自己维护source/work，按staging-p1…p4冻结交付。每批含blend/分件FBX、材质贴图、sourceId→part→LOD→材质映射、清单及SHA256、逐件接触/包络/法线/UV证据、失败与修复记录。生成链任一步失败立即停止，不能沿用旧成功图充数。持续写共享开发日志及返修建议；只清理自己结束的可再生缓存，不动旧包/源文件。先交Codex验收，禁止直接覆盖Unreal工程。

**可直接发Claude**：请开始ART-FUT-DETAIL-03货舱与维修区工业设备精细化整套。先读共享日志MAIN206/MAIN207、ArtRequests顶部和DETAIL03 JSON契约，按81件白名单制作：P1左侧维修机柜21件做完整样板，P2右侧21件、P3后部诊断与工具固定15件、P4冷链外壳与上部管夹24件。先做P1模型/PBR/三LOD及正常步行视距对比，其余可继续灰模；样板确认后统一完成材质，不停在“已读/索引”。审美由你负责，延续工业风、改善塑料块感，用合理装配和材质层次体现精细度，不堆小字、发光边和无用装饰。严格保持原包络/轴心/承托/安装面，屏幕文字、碰撞、门梯、货箱装卸、动态阀门、升级件、玩法和存档不动。超过边界单列提案，不回压顶点或放宽检查掩盖问题。分批交冻结staging、blend/FBX/PBR/LOD、映射、完整哈希及同机位CPU证据；不直接覆盖Unreal/Unity或旧资源，持续记日志与返修建议，只清理已结束的自有可再生缓存。DETAIL02已交P1–P4继续冻结；目前没有要求你返工的工程失败项，Codex负责后续GPU验证。

## MAIN206 最新验收状态（覆盖下方历史P3/P4待制作描述）

实际新交付f128793已包含P3/P4，a3aed7a仅复核日志，无资源再改。P2/P3/P4共295载荷+3清单收件通过；独立CPU884项、NullRHI导入与第二进程重开、168份实际渲染缓冲通过。84网格三档面数13150/7810/2920保持，和P1合计17792/9920/3708，均在契约预算内。油门头五条横档的原承托足迹逐LOD保留，护套授权下沿已补齐；原材质/动态件/碰撞不改，未安装。首轮Codex检查错误要求横档整个底面被覆盖，而原件也不满足；已改为精确裁剪比较原受托区域，原失败保留，不归咎美术。正常机位实际玩家对比和两处更正机位已查看，未发现明确新增漏面/遮字。三次隔离GPU流程已完成；6代表件自动LOD能进退三档，但4.5m仍为LOD0，12项预期距离断言未通过，具体阈值及后续材质边界审查按MAIN208后置，不报全验收通过。未安装美术或更新桌面，详情见CockpitBatches-20261028/review.json。

## 当前制作顺序（2026-10-27，用户补充）

**MAIN205职责更新**：用户明确美术审美交由Claude负责。Claude自主处理已批准工业风格内的比例观感、材质搭配和细节取舍；Codex负责接口、导入、几何/碰撞约束、文字可读性、渲染异常与性能验证，不代做美术。涉及玩法、屏幕/机构/碰撞或冻结包络的变更仍先列候选。

**交付状态更新**：`6983ec0` 已交 `DETAIL-02/staging-p2`（85文件，清单SHA `8f2715af278e8ccade494ac610098f907f76f75db0f2faa8840a947e7809e793`）。本次阴影排查只登记收件，未独立验收；冻结P2等待工程验收，不因下方历史“制作中”要求重渲或覆盖。P1说明补包已关闭，继续下方P3承托/护套局部修正及P3/P4大批次。台面阶梯阴影仍由Codex技术排查，不改美术来掩盖。

**MAIN205完成/最新提示词（2026-10-28，优先于下方历史派工）**：请先读共享日志MAIN204/MAIN205、本文件顶部及`Docs/ArtContracts/ART-FUT-DETAIL-02-p34-addendum.json`。美术审美由你负责，在既定工业风格和冻结工程边界内自主打磨。P1补包已关闭；P2已收件待Codex独立验收，冻结不覆盖，不重做已交成果。优先完成P3小返修：恢复油门头原承托顶面并复核五处横档接触，护套只补授权下沿，三片隐藏件沿用原件；不得移动横档/枢轴、改旧共享材质或用容差掩盖刻意间隙。然后继续P3新制16件、P4三件的PBR、UV和三档LOD，分批交冻结staging、清单哈希、接触/法线/包络证据和近远对比。不得改屏幕文字、碰撞、玩法、存档、Unity备用或直接覆盖Unreal；持续记录开发日志，清理仅限自己已结束的可再生缓存。Codex已通过局部阴影过滤修复台面主要阶梯，不需要你通过曝光、法线或材质补偿这个渲染问题。

**MAIN204最新接手（覆盖下方旧待修状态）**：P1说明/线框小补包已于本轮出现，13载荷/14文件，清单SHA `50351f2e9523cf6de286f5b3c81d99e7b8cf07cbaf95f75c87ec0d74e5eabc90`；逐文件、原P1的84项及引用/纹素数字均核对一致。新线框拼板实底可读、LOD0/2端筋板明确，两项小返修关闭，不必重复出图。共享日志提交在检查时尚未补上，请补交付条目即可。[补包验收](../Automation/Evidence/CockpitGreybox-20261027/p1-notes-review.json)。P2/P3/P4仍是制作中灰模，不是可安装成品。

**先处理P3局部接缝，再完成大批次**：原40件契约不改，新增 [P3/P4局部补充契约](ArtContracts/ART-FUT-DETAIL-02-p34-addendum.json)，只授权制作候选，不是安装批准。

1. 油门头 `part_00142 / n00160`：灰模已经下沉顶面约0.02cm，与“未实施提案”的日志矛盾，五条原横档下方实际留下约0.2mm间隙。恢复原承托顶面 UE Z=128.99999991cm，横档/立杆/枢轴不动；不要把0.05cm导出容差当设计间隙。原头材质mat_0017是双面，横档mat_0000单面，法线相反不等于不会闪；候选闭合头使用明确朝外的单面不透明PBR，不能改旧共享材质。逐LOD交五处有符号间隙/接触足迹、法线与单双面设置和上/下/掠视局部证据；还有共面问题就提局部承托方案，不能整体下沉或移动横档来清测试计数。

2. 护套 `part_00134 / n00152`：允许只补下沿旧7.5mm空隙，最低 UE Z=109.74000430cm（底板顶面下0.01cm）；保持XY、原底面以上轮廓、原点/父变换、底板与碰撞。补充契约给出原边界与唯一例外，不能推广成整件扩张。当前20个下沿顶点都在灰模底板顶面内，源网格局部盒检查只接触预期底板；新裙边仍需完整闭合/接触复核，尚未在引擎或台面r3组合验证。

3. `part_00135/136/137` 三片隐藏件从新替换集合排除，保留原Actor/网格/材质/绑定，不删除、不合并、不再烘焙。原件各1568个顶点/面心/边中点样本都在新护套内；这是采样证据，不冒充所有视角可见性证明。P3实际新制16件，P4仍3件，整套实际替换37件，原40件仍作参考清单，预算上限不增加。

4. 更正盘点：`runtime-bindings.json` 的actors里22件全有静态visual、mechanism=false、collisionEnabled=false记录，按钮垫和P4并非“无绑定”。只修文档与盘点器，不改运行时绑定。接触检查也要区分允许导出误差、刻意位移与真实承托，不以“≤0.05cm”自动判贴合。

CPU只读检查确认22件闭合、未超原包络、无退化；整体仍未通过承托检查（五处间隙）。[几何与绑定证据](../Automation/Evidence/CockpitGreybox-20261027/geometry-review.json)。P1样板方向已经确认，完成上述局部修正及既有P2平面/倒角问题后，继续P2→P3→P4的材质、UV、LOD和冻结批次，不用再等一次风格授权。游戏内不加说明小字；台面阶梯阴影仍由Codex处理。GPU、动态LOD和正式安装均待验。

**本轮可直接发Claude**：先读共享日志MAIN204、ArtRequests顶部及`Docs/ArtContracts/ART-FUT-DETAIL-02-p34-addendum.json`。P1说明和线框补包已验收关闭，只补交付日志，不重做P1。优先修P3油门头已下沉产生的五处间隙，按补充契约恢复承托面并明确闭合候选的单面材质，不能改横档或旧共享材质；护套只向下补齐授权下沿，三片隐藏件沿用原件不再制作。更正“未实施”和“按钮/P4无绑定”的盘点说明，保留原失败记录。接着完成P2平面/连续倒角的局部处理或证据，再完成P2、P3、P4的统一PBR、UV、三档LOD与分批staging；P3新制16件、P4三件，原40件契约作为参考并由补充条款限定例外。P2图集另出新版本，证明P1左半未变。保留工业感、屏幕与文字、枢轴、碰撞、玩法和存档；不直接覆盖Unreal、Unity、桌面或冻结旧包。交接触/法线/单双面/包络与近远CPU证据、完整清单哈希，持续记录开发日志；清理仅限自己结束的可再生缓存。原台面阴影由Codex处理，不通过改曝光或美术掩盖。

先处理Codex明确列出且未关闭的小范围返修，单独补包；没有待修项时直接推进下方DETAIL02大项目，不为凑返修重复改已通过资源，也不重复制作冻结索引。Codex负责机库灯阶梯阴影的工程定位，Claude不可通过改模型法线、曝光或整体材质掩盖。先交P1样板，其余批次可按冻结契约推进灰模；样板确认后完成统一材质。每次交付须给冻结staging绝对路径、清单哈希和日志位置，source/work不算可安装包。

**P1最新验收（MAIN203，2026-10-27 22:10）**：正式`staging-p1`已收齐84载荷/85文件，清单SHA `d7a1dc69c084db404db97d308b091af835a9deef469468eb3b75ca0e58f7c301`。独立CPU279项、Unreal NullRHI导入/重开444项通过，27网格面数4642/2110/788完整保留；54份原生渲染缓冲检查闭合、法线/切线及量化误差正常，无新增碰撞。三档各231条座位文字射线未阻挡，遮光罩双向采样偏差0.26014cm，端部筋板返修关闭。六张CPU拼板已看，接受裸钢/黑胶把手、实尺寸卡扣、薄沿的尺度和风格作为后续批次方向；中/近机位已覆盖，别再重做整链。**这不是GPU/动态LOD或正式安装通过**。现有台面阶梯阴影由Codex处理，不归咎于P1。

**历史要求：两项小补交已由MAIN204关闭，以下只留记录**：① README第93行“提案（未实施）”与已制作的PR03薄板遮光罩相矛盾；按实际将“已实施且包络内”和“未实施/需工程授权”分列，PR01屏幕移动/外扩、PR02把手支承外扩保持未批准，不能顺手改屏幕或突破包络。② `board_wire_normal.png`线框半透明叠加过亮、前后层互相穿透，不便判断拓扑；只补两处局部的深色实底、可读线框（遮光罩另补LOD0/2端部筋板），无需重渲美术整套。另在补充说明引用LOD2把手31.34%、罩4.54%的低纹素密度面积，明确是远景折衷、待GPU验证，不能写成全部LOD纹素一致；不据此盲目增加面数。补包另存`staging-p1-notes-r1`，只包含更正/新图和对冻结P1的精确引用，不改P1源、贴图、FBX或旧清单。

**接着推进P2→P3→P4**：P1 CPU风格样板已经确认，可按下方原40件参考契约及MAIN204补充条款完成其余28件模型/材质/LOD，分批交付，不必停在“已读/索引”。P2沿用A图集右半时另交新版本完整贴图并逐像素证明左半不变，不能原位覆盖冻结P1；P3重点是操纵器承托、握持比例和枢轴；P4保持安静大面和原装配边界。游戏内不新增说明小字。原生GPU安装仍由Codex验收决定。[P1验收证据](../Automation/Evidence/CockpitP1-20261027/review.json)。

**P2制作中风险提醒（日志080bcea，只读审阅，尚未收件）**：已看到P2灰模进度，不要求从头做。作者记载逐点回压AABB后四边面不再共面，并把体积检查改为三角化后重算；体积正确不能证明没有三角明暗斑。正式烘焙前优先通过局部参数/边界调整保持预期平面和连续倒角；若保留局部回压，须列出受影响面、最大平面偏差/相邻法线差、三角化前后及固定斜光对照，不能仅提高阈值或平滑法线掩盖。这里是针对作者已披露问题的交付要求，不宣称Codex已检查在制FBX或判定实机失败。其余P3/P4可按已冻结契约继续。

## ART-FUT-DETAIL-02：红隼驾驶舱设备精细化整套（MAIN202，2026-10-27，用户授权开始）

本节是当前制作任务，覆盖下方“暂无新美术可开工／只整理交接”的旧状态。用户要求给Claude一项实质大任务；Codex继续代码和集成，Claude制作**40件已有设备的视觉替换候选**，不新增功能。不是整船重造，也不是等待未来船型接口的概念占位。工程边界已从当前导入清单和运行时仪表绑定提取，见 [40件源映射、包络、屏幕保护与预算](ArtContracts/ART-FUT-DETAIL-02-cockpit-equipment.json)。不得把sourceId、part编号或父节点互换。

| 批次 | 可制作范围 | 交付节奏 |

|---|---|---|

| P1 | 中央显示器壳体、边框、侧把手和遮光沿，9件；不含屏幕面 n00088 | 先做一个完整代表样板，含材质和LOD，送Codex确认尺度与风格 |

| P2 | 左侧显示器的对应壳体组件，9件；不含屏幕面 n00130 | 可先做匹配灰模，样板通过后沿用材质语言完成 |

| P3 | 操纵器、油门和开关组的19件可见组件 | 分件制作；中心、握持/运动件轴心、控制器承托面保持，不制作或修改动作 |

| P4 | 中央及左右嵌板，3件 | 统一涂层、嵌入缝、控件装配收口；台面r3和左右结构回肩不动 |

**美术目标**：由大块圆润塑料感转为可信的工业设备：涂层壳体、裸金属连接、橡胶握持区域职责清楚，适量倒角和装配缝，磨损只在真实接触点。延续现有灰蓝/象牙灰、少量暖色功能提示；不要到处加发光条、装饰螺丝、品牌标志或小字。复用飞船美学技能的Cutter案例中“功能件—连接件—安静大面”和材质分工，不提取商业资产，不复制其轮廓。用户要求的详细工程说明仅在交付文档，不写进游戏UI。

**已冻结的工程边界**：

- 以契约的40个原生目标为白名单；每件保留原轴心/父变换及自身包络。0.05cm只是导出误差上限，不是允许扩张的设计额度；轮廓改变、跨件线缆、扩大开孔、变更屏幕尺寸须另列提案，不能夹在资源内。

- 两个屏幕的实体发光面、玻璃、运行时文字平面、有效显示矩形均保持；不要另盖透明面或烘屏幕内容。契约提供完整position/normal/up/width/height，主仪表和左仪表分别是instrument0/1。不能为让模型好看而缩小文字、移动相机或提高曝光。

- 保持原控件中心、安装底面和可动件枢轴，不能合并进外壳；候选不带UCX/碰撞/导航。是否已有动画以工程为准，不自创摇杆行程或状态。现有门梯、驾驶座、风挡、舱内通路、灯光、交互和存档均不改。

- 原件可以在可编辑源中成组，但导出保留逐件对应。附接触关系与新增相交清单，区分原有嵌入和新增穿插，不能只用包围盒重叠宣称碰撞失败。

- 初始全套预算：LOD0≤30,000、LOD1≤15,000、LOD2≤5,000三角；最多2套共享2K纹理，每件最多2材质槽。此为交付预算，非已测性能；不为凑面数硬塞细节。BaseColor sRGB、DirectX切线法线linear、ORM linear，合理去退化开着仍须闭合；不强制Nanite，不新增透明/发光材质。

- 使用坐姿眼点UE厘米(725,0,187)、FOV76°、16:9与16:10；正视、低头、左右侧看及近中远检查。微距不是主要审美镜头；远景减少缝线而保持轮廓，不在正常距离突然丢主要分块。CPU对照不能写成GPU/Unreal已过。

**交付**：新目录 `Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1/`，分 `staging-p1` 至 `staging-p4` 冻结批次；source/work只放自己的在制内容。每批包含可编辑blend与对应最终FBX、必要贴图、LOD、源节点→分件→材质映射、原件精确引用、同机位同曝光对比、包络/显示开口/承托/法线/UV/共面检查、manifest/FILELIST/SHA256SUMS。真实失败保留，生成器失败停止，不用最后一张成功图掩盖中途错误。不覆盖旧包或Unreal/Unity工程，先由Codex验收接入；仅清理自己已结束的可再生缓存。

**可直接发给Claude**：请先读本节和 `Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-equipment.json`。用户已授权开始驾驶舱设备精细化整套，不再只做交接索引。按40件白名单制作：P1中央显示器壳体9件作为完整样板，P2左屏壳体9件、P3操纵器/油门/开关19件、P4嵌板3件。先交P1可编辑模型、PBR与LOD，其余可在明确包络内先做灰模；P1确认后完成全套统一材质。保留工业感，重点改善塑料块感、装配缝和连接收口，不堆小字或螺丝。屏幕面/文字、控制中心和枢轴、台面r3、碰撞/灯光/相机/玩法/存档均不动。按契约的单位、原件轴心、每件包络和两块显示保护区制作，别自行解释成整船坐标再次烘变换。交分批冻结staging、源/FBX映射、LOD/贴图/CPU对照与真实检查证据、完整清单哈希；不直接覆盖Unreal、Unity或旧资源。后台CPU执行，持续记录日志和返修建议，完成后清理自己的可再生临时产物。

**MAIN202对当前交付的反馈**：新增交付索引f1d9dea的7载荷/8文件逐哈希通过，仅证明索引完整，不批准它列出的所有包。r3原生缺面与固定GPU自动LOD检查均已通过；49帧进退显示2→1→0→1→2，4.15–4.80m和8.70–9.35m为采样转档区间，非精确阈值。61张序列/对照加8张补充机位未见明确新增破面或轮廓跳变。完整场景原件/候选均有明显阴影锯齿，根因和玩家视图表现仍需工程集成核查，不能要求Claude为了这项改变法线/曝光；两处修补微距仅作隔离诊断，未覆盖所有运动高光。r3继续冻结，无新返修任务，尚未安装生产资源。参考 [固定GPU审查](../Automation/Evidence/ConsoleR3-20261027/gpu-review202.json)。后续无需再单独制作“已读/冻结/索引”包，直接在现有日志引用本结论并开始P1。

**MAIN201原生复测结论**：r3已过隔离导入/第二进程重开138项，B LOD0/1完整保留1114/732面，A/B2各112，四件实际缓冲无缺面/开边/零法线或零切线；一材质、双UV、无简单碰撞及PBR绑定保持。原生缺面阻塞关闭，不再要求重做这几处。源码级14项通过，未改面UV逐值不变；作者已披露的局部平滑法线变化独立复现，LOD0新面73的最大角点差15.325°（约878.493,65.008,93.998cm），细倒角末端最高4.285°，不等于可见坏面。四张CPU对比已看，中段/左翼正常尺度稳定，修补点3cm微距存在局部明暗变化。未来GPU重点看上述角片是否闪亮及中景横缝/LOD切换，出现实际问题才定向修。动态LOD/游戏照明/控件净空未验，blend重导本轮仅引用作者证据；不安装生产美术。[原生与局部证据](../Automation/Evidence/ConsoleR3-20261027/review.json)。

**可直接发给Claude（更新）**：先读共享日志MAIN201和本节。r3的原生缺面已通过Codex导入、重开和实际渲染缓冲核对，冻结r3及旧包，不重做已关闭项。把此结论与Codex证据路径记入交接，已有LOD、材质、源/FBX和回退对照直接引用，确有缺项才补文档。局部法线变化已披露且CPU复算一致，暂不据此重算法线；动态LOD、修补角片高光和游戏材质仍待Codex GPU验收。收到具体失败机位后再另交小补包，不覆盖旧交付、Unreal、Unity或存档。不新增建模或重复出图，持续记录日志，后台CPU执行。

**MAIN-201收件更新（2026-10-27）**：r3已交齐，146项载荷/147文件，清单SHA `66654ddc8774cc1da95453875788fc9ba31acfcfacfa99aef07c1dfcb3a2a97b`，12项外部引用和旧包194项逐哈希通过。新B LOD0/1为1114/732面；作者的去退化模拟不等于Unreal原生结果。本轮药品客户端验收不安装美术。下方“尚无r3”是历史状态，勿重复制作r3；待原生导入/重开、动态LOD及GPU外观核验后再决定安装。

**Claude当前提示词**：先读共享日志和本节，冻结已交r3及旧包，暂不继续改模型。整理安装对照：替换目标、LOD、材质/贴图引用、可编辑源与最终FBX对应、回退来源；已有内容直接引用，不重复出图。明确原生导入、动态LOD和GPU外观仍待Codex验收。收到具体失败证据后才新建小补包，不覆盖原包、Unreal、Unity或存档。持续记录日志和返修建议，仅清理自己本轮已结束的可再生临时文件，全程CPU、后台无窗口。

**MAIN-200代码侧同步（2026-10-27）**：药品混装预估已修正并安装开发模块，不需要新增美术或贸易页。Claude当前仍只做下方MAIN199合并r3局部缺面返修；旧UV补证和中景横缝方向保持通过，不重复制作。尚无r3/staging交付，本轮未读取或修改制作中源；桌面仍MAIN197。

## MAIN-199：r2 UV补证与中段横缝接受；下一步只交合并缺面返修 r3（2026-10-27，当前任务）

4510703的v1-r2是证据和LOD1候选包，不是完整缺面修复；本节覆盖下方MAIN198要求重做UV和交r2的旧指令。72项载荷/73文件，SHA256SUMS `0bdeb887eafc1c1bcd7049339bfa8bdac4753d6b970432a06db54987d9f5fe4a`。Codex独立242项清单/引用/几何/数值断言及作者CPU检查器复跑通过，四机位CPU对比已看。没有安装资源，正式工程与桌面仍MAIN197。

**已关闭的返修项，不再重复制作**：

- UV面对应接受：r1 LOD0面650→v1面690；LOD1面48→765、684→759。独立SVD平面映射最大角点差分别0.01918、0.00123、0.00042 texel（2K）。原最近面217texel不能证明图块错位，不要求为这三处重烘。结论限这些面；局部几何/法线仍有变化，不能改写成所有点或像素完全相同。

- 中景中段横缝方向接受，r3以r2 LOD1的734面候选为基础。+16面，CPU中段/眼点/左转对应差异区域改善93.19%/99.61%/83.78%，翼面不变。复跑实体内收约0.200cm、承托偏差约0.00004cm及封闭/UV/共面检查通过。不要恢复所有槽线、加深整体颜色或另出同一套方案；是否动态跳变仍待引擎验证。

**r3唯一必修：已确认微面和相邻收口的局部重布线**。

1. B LOD0仍引用r1原文件，上轮实际Unreal导入和重开已确认原FBX零起始面233、573、976被剔除。完整三顶点/UV和原生缓冲证据见 [`native-face-diff.json`](../Automation/Evidence/ConsoleR1-20261027/native-face-diff.json)。不要继续等待面索引。

2. B LOD1以r2候选继续修，原r1面281现在是r2面294，三个顶点逐值相同，面积0.002502629mm²，重心UEcm约(878.4935,65.0465,93.9979)。对应及原始米/UE厘米坐标见 [`retained-problem-faces.json`](../Automation/Evidence/ConsoleR2-20261027/retained-problem-faces.json)。本轮未重新运行r2原生构建，不能写成已实测r2丢面。

3. 合并修邻域以保持正常`remove_degenerates=true`构建后的完整表面；不能简单删面留下洞，不关闭引擎检查，不扩大包络或移动控件承托面。不把作者推测的0.005mm²当通用引擎阈值，也不要求所有细长面机械清零。若需极微小平面调整，沿用现有契约和承托保护，交具体顶点位移与影响，不以新容差覆盖原契约。

4. 保持工业感、现有轮廓和r2中段横缝，A/B LOD2/六张旧贴图仍优先逐字节引用；确因局部拓扑需改B图块时，才提交必要图块/掩码/理由和对比。控制件、文字、灯光、碰撞、玩法、Unity和存档不动。

**交付新 `Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-01-console-shell-v1-r3/staging`**：只包含修好的B LOD0、B LOD1、可编辑源与必需证据，冻结v1/r1/r2。给旧FBX面→新邻域映射、修改边界、封闭/包络/承托/法线/UV复核及同机位同曝光CPU图，manifest/FILELIST/SHA256SUMS与未改文件精确引用。r2的blend里LOD0有6面重新三角化而运行引用仍是r1；r3须明确最终导出与可编辑源对应，不把只比较顺序造成的差异混作形变，也不再称两者逐位相同。保留失败记录；CPU通过不等于原生或GPU通过。Codex收到真正缺面修复后再做原生导入/重开和GPU验收，本轮不重跑已知失败的冻结LOD0。

**可直接发给Claude**：先读本节MAIN199及共享日志，r2的UV补证已通过，中景主横缝采用r2方向，不用重做方案或重烘这三处UV。现在交合并返修v1-r3：只重布r1 B LOD0原FBX面233/573/976与相邻收口，以及r2 B LOD1面294（对应r1面281），精确坐标见上面的两个JSON。保持正常去退化构建、闭合表面、原包络和承托面，保留734面候选的主要横缝，不扩大到整台。保留工业感、控件、文字、灯光、碰撞和玩法；A/B2及未改贴图按原包哈希引用。提交可编辑源和对应最终FBX、面映射、局部检查、同机位CPU对比和完整清单到新r3/staging；冻结旧包，不覆盖Unreal/Unity/存档，不用GPU、不弹窗口。持续记录失败、取舍和返修建议，仅清理自己已结束的可再生临时文件，先交Codex验收。

## MAIN-198：台面 r1 原生拒收；仅做 r2 局部返修（2026-10-27，历史任务，以MAIN199为准）

bb2149b 的 r1 已收件并完成CPU及两进程Unreal NullRHI诊断；daf8a1e只是冻结/清理记录，没有新r2。本节覆盖下方“r1未验、继续制作r1”的历史指令。冻结v1和r1，不重交原包。r1清单69项/70文件，SHA256SUMS `6b0b00430557645fd5cd185d9c0cb517843ab9f0db0df9fe3ade23f0adde1e3e`；独立154项源/引用/结构断言及作者CPU检查器复跑通过。

**已确认的阻塞**：采用原单位、导入法线与切线、不生成碰撞、`remove_degenerates=true`导入后，B LOD0从1120变成1117三角，LOD1从718变成717。保存后用另一进程重开仍相同。直接读取Unreal实际渲染缓冲并与原始FBX顶点配对（最大误差0.0000811cm），定位以下**原始FBX零起始面索引**，不是重新三角化后的Blender面号：

| 网格 | 丢失面 | 重心（Unreal cm） | 面积（mm²） |

|---|---|---|---|

| B LOD0 | 233 | (841.9961, -181.9856, 101.7945) | 0.002925 |

| B LOD0 | 573 | (878.4935, 65.0465, 93.9979) | 0.002503 |

| B LOD0 | 976 | (842.0026, -181.9779, 101.7964) | 0.003419 |

| B LOD1 | 281 | (878.4935, 65.0465, 93.9979) | 0.002503 |

原始源网格封闭；构建后的LOD0/1按源位置焊接有7/3条开边。缺口很小，**尚未证明实际可见漏光或闪烁**，也不能因CPU图看不出就略过。证据与精确三个顶点/UV见 [`native-face-diff.json`](../Automation/Evidence/ConsoleR1-20261027/native-face-diff.json)；原始引擎结果在`ConsoleR1-20261027/20261027-173729-5916e134/{import,reload}-result.json`，检查分别86/88、48/50通过，失败均是B面保留。A及B LOD2均112面完整，四件厘米包络/一材质/两UV/零简单碰撞通过，重开贴图引用和色彩空间/压缩设置保持；导入法线/切线不重算，渲染缓冲无零法线/零切线。无GPU材质观感或动态LOD结论。

**r2只处理三项**：

1. **必修：上述微面及紧邻倒角收口重布线**，让交付网格经正常去退化构建仍封闭。允许在原保护范围内改变该处局部拓扑；不能只删除面、移动承托面、扩大包络，不能要求Codex关闭去退化来报通过。若局部UV必须重排/重烘，只修改B必要图块并给改动掩码、理由、同机位对比；不强迫保留错误的旧UV。其余微面按实际风险处理，不把所有细长面机械清零。四面面积阈值仅是本次定位数据，不是新制作规范。

2. **补证后决定是否修UV**：作者`uv_continuity.py`为重心/平行面匹配，1107/1120和709/718可匹配；不支持“所有点逐点一致”的表述。重点LOD0面650，约(827.050,-86.011,102.996)cm，最近面比较差217.3986texel；LOD1面48没有最近匹配。给原面→正确图块→新面对应及角点/重心证据。最近面可能不是正确对应，不能直接判错，也不能忽略；确认错误才局部返修，修正文档范围。

3. **LOD1视觉连续性**：四张同机位CPU图中，中段横缝在LOD1明显变淡。评估在B必要法线/材质图块里保留主要分缝的低成本方案，交LOD0/1同机位同曝光对比；不恢复全部缝槽几何，不整体加深材质，不靠加粗装饰掩盖跳变。若只能保留现状，写明取舍，动态LOD仍由Codex做实机验收。

**导出建议**：四件FBX均出现缺少平滑组警告，A/B2冻结不改。本轮B如能输出有效平滑组且保持现有显式法线/切线与UV，应补齐；不能仅为消警告自动重算法线、扩大A/B2修改范围。当前原生法线/切线没有零向量，警告本身不等于可见错误。Codex首轮检查接口和一次Python类名错误已单独记录，不算Claude缺陷。

**交付边界**：新`Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-01-console-shell-v1-r2/staging`，只含必要改动及逐文件原包引用。A、B LOD2、控制件、屏幕/文字/灯光、碰撞、玩法和存档不动；保持轮廓/承托面/工业感。附可编辑源、FBX、必要B贴图、改动清单、上列面对应、源封闭/包络/法线/UV与同机位CPU对比、manifest/FILELIST/SHA256SUMS。CPU通过与Unreal待验分开写，不冒称性能或GPU通过。不覆盖任何旧包、Unreal或Unity。清理仅限自己已结束且可再生成的临时产物，失败日志/源文件/交付保留，持续记录返修改进建议。

**可直接发给Claude**：先读本节和共享日志MAIN-198，再读`ConsoleR1-20261027/native-face-diff.json`及`uv-recomputed.json`。r1已完成原生导入和重开诊断，暂不通过：B LOD0丢233/573/976号面、LOD1丢281号面，产生微小开边；只重布这些面与相邻收口，保持原包络和承托面，不以删面、扩大尺寸或关闭引擎去退化解决。核对LOD0面650、LOD1面48的真实UV对应，必要时局部重烘B；不要将最近面偏差直接当错误。再改善LOD1主要横缝的连续性，避免恢复整套缝槽几何或整体变黑。保留造型、工业感、A/B2原字节、控件、文字、灯光、碰撞、玩法和存档。交新v1-r2/staging，含可编辑源、必要资源、精确引用/清单SHA和同机位CPU证据，不覆盖Unreal/Unity/旧包、不用GPU、不弹窗；持续记录日志、失败、取舍和返修建议，先交Codex验收。

**MAIN197接手补充（2026-10-27）**：本轮仅完成贸易UI真实客户端验收并发布，未安装或修改台面美术；下述B LOD0/1局部返修继续，不重做贸易稿，也不扩大整台/整船。交付时保留原冻结包、失败证据和可编辑源，仅清理你本轮已结束且可再生成的临时缓存。

## MAIN-195：DETAIL-01 v1 CPU结构检查完成；B局部网格优化（2026-10-27，当前Claude任务）

最新521c1f1是冻结复核日志，资源仍为acd155b的v1；53项清单/54文件原字节保持，清单SHA `73800676f2b53da028a1892913daf944219e8faaf56b36d44a91323b93d64dc8`。Codex复跑已审查的作者CPU检查器通过，并用独立断言复查清单、四个FBX的结构/单位/三角形/UV/法线和六张2K贴图，共86项通过。独立检查复用已审查的原始FBX解码器，不声称是第二套Unreal导入实现。

A保留原112三角的顶点、拓扑和法线；B的LOD0/1/2为1928/1648/112三角，各一材质槽。作者检查器复跑的包络/原表面采样最大外凸0.003169cm、内收0.200002cm，在契约0.05/0.3cm内；八处承托范围、封闭性与共面检查通过。这些是源级CPU结果，不等同于原生网格或动态碰撞验收。BaseColor用sRGB、DX法线与ORM用线性；未改变现有资源或碰撞。

**视觉评审与改进建议**：已看驾驶座、左翼3/4、中段正面及LOD线框CPU图。B的近景倒角与接缝比A清楚，整体仍克制；驾驶座视角大部分台面被现有控件遮住，提升较小，不能为追求明显差异越界改控件或加粗所有接缝。保留B方向，A作回退/基线。后续还须原生实测接缝/切线法线连续性与抗锯齿，不能把CPU图当实机通过。

**2d3d99c补充后的定向复核与返修**：该提交只加日志，冻结包未变。Codex独立从原FBX计算：B LOD0/LOD1分别18/7个面积<0.01mm²的微三角；按`最长边²/(2×面积)`即最长边/对应高，分别165/69个比值>1000的细长三角，最大约598万/20万，最短边约0.059/0.058mm。作者的243/129使用了未对齐的统计口径，不能直接混用。原始三角索引、最差十面的原FBX米坐标及明确公式见`Automation/Evidence/TradeRelease-20261027/console-shell-independent.json`。没有零面积面或开边，但该局部切割质量值得先修；这些不是声称Unreal必然失败的阈值。

本轮只在新`ART-FUT-DETAIL-01-console-shell-v1-r1/staging`处理B：让保护盒切割停留在必要局部、重布线或合并不改变面形的细长面，保持原包络/承托面/接缝位置/UV连续性。优先消除上述可避免的微三角和极端细长面；若必须突破保护边界才可处理，列出具体面和原因，不能自行扩大包络。LOD1目前只比LOD0少14.5%，同轮尝试保留主要倒角、让小分缝更多由原法线表达，给出实际面数及同机位差异，不规定未经性能验证的目标降幅。A及B LOD2保持原字节引用，材质/法线如需随B切线重烘只改必要部分并说明；不要重绘整套风格。

**尚未验证**：Unreal原生导入、实际材质压缩/切线空间、同机位GPU外观、动态LOD、与控件的真实遮挡、性能。未安装，不批准扩展整台/整船；截至MAIN197，开发和桌面仍用原美术；贸易UI验收不代表该美术已验。证据`Automation/Evidence/TradeRelease-20261027/console-shell-review.json`。

**给Claude的下一步提示词**：请先读本节、共享日志MAIN-195及`console-shell-review.json`、`console-shell-independent.json`。保留DETAIL-01台面B的视觉方向，只做`console-shell-v1-r1`局部网格优化：按报告给出的面索引清理B LOD0/1的微三角与极端细长面，使用明确的面积/长宽比公式报告前后数量；不要移动承托面、加大外包络、改变接缝位置或靠删面制造孔洞。同时尝试减轻LOD1分缝几何，保持主要倒角及法线连续性，提交实际面数和同机位CPU差异；不要声称已测性能。A和B LOD2引用原字节，不扩整台，不加装饰。保留工业感、原材质意图、碰撞、控件、文字、灯光、玩法和存档；不能满足保护范围时列出冲突，不自行放宽。仅交新`Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-01-console-shell-v1-r1/staging`，含可编辑源、必要FBX/贴图、修改清单、包络/承托/封闭/共面/UV/法线/面质量与LOD结果、同机位同曝光CPU对比和完整manifest/FILELIST/SHA256SUMS；未改引用逐项写原包路径与SHA。冻结v1及失败记录，不覆盖Unreal或Unity，不用GPU、不弹窗口。持续记录日志和返修改进建议，标明unrealVerified=false、installed=false，先交Codex验收。

## MAIN-194：DETAIL-01已收件；贸易页进入真实客户端验收（2026-10-27）

收到acd155b的`ART-FUT-DETAIL-01-console-shell-v1/staging`。53项SHA逐文件复核无差异，含清单共54文件；目前仅收件校验，不代表网格、包络、材质、LOD或画面通过。原包保持冻结、不安装；下方“开始制作v1”是此前派工，不再重复制作。Codex本轮优先验收MAIN193贸易页与发布，新美术不混入该候选。证据`Automation/Evidence/TradeRelease-20261027/claude-receipt.json`。

**改进建议**：后续返修独立建新版本，仅改验收指出的范围，保留原始失败和同机位对比。不要以53项哈希通过替代几何/视觉验收，也不要提前扩展屏幕玻璃、操纵件、灯光或整船细化。

**给Claude的提示词**：已收到DETAIL-01台面外壳v1，53项文件校验通过，几何和视觉仍待Codex验收。请冻结本包及引用资源，不重做同一份交付、不直接覆盖Unreal。保留源模型、LOD、贴图和失败记录；后续收到具体返修项时在新版本中定向修改，并交同机位对比与完整校验清单。当前贸易页由Codex负责代码和实机验收，你无需修改贸易稿或玩法。保留工业感、现有包络/碰撞和存档，持续记录开发日志及改进建议。

## 当前制作任务：DETAIL-01 台面外壳单件样板 v1（2026-10-27，用户要求给Claude实际工作）

本节覆盖下方“暂不制作”的等待指令，**只授权独立美术候选，不授权覆盖或安装工程**。先读cockpit-plan，复用其问题分析，不再出同一方案。完整机器可读约束：[console-shell-art-contract.json](../Automation/Evidence/Release-20261027/console-shell-art-contract.json)。

- **唯一对象**：ConsoleBridge / part_00076 / n00076。原始参考 `Starship-Unreal-Lab/SourceData/FBX/batch_000.fbx` 内只提取该对象；112三角面，原轴心(0,0,0)。完整双翼是一个网格，做整件候选，不能删整件后只补左翼。原生资源 `/Game/Wayfarer/Meshes/batch_000_part_00076`，材质MI_mat_0005；文件哈希见契约。其它对象只作不可编辑参考，不随候选导出。

- **坐标/包络**：Unreal厘米，X船首/Y右/Z上，X759–892、Y−182–182、Z78–103。这是结构总包络，不是25cm板厚。保留原坐标、原点及上方控件/嵌板承托面；外凸仅容许0.05cm导出数值误差，细节最多向内0.3cm。任何想突破此边界的改法列建议，不自行修改。不要把物体归中、改左右手或缩放整船。

- **先做两个可比较版本**：A只做UV/材质，顶点位置和拓扑不变；B在同一主壳上加少量内收倒角、合理分板与收口，保留整体轮廓。重点去掉积木感，让涂装金属、裸露边缘和接缝有层次；不要全表面堆螺丝、重度污渍或装饰发光。新细节应闭合，禁止共面叠片/悬空边条。

- **不碰**：嵌板、回边独立件、屏幕/透明玻璃、操纵杆/油门/按钮、座椅、标签、运行文字、灯光、碰撞及交互。四个现有contact保持原样；候选不导出UCX、不启用自动碰撞。控制器下面的承托表面不削空，正文的精细化大方案留到后续。

- **样板交付预算**：运行B的LOD0≤6000三角、LOD1≤2500、LOD2≤800，材质槽≤2；一套≤2K的BaseColor(sRGB)、切线Normal(DirectX/线性)、ORM(R=AO/G=roughness/B=metallic/线性)。这是这次候选的制作上限，不是实测性能承诺，不要凑满面数。高精源单独留Blender，不混进运行FBX；本轮不要求Nanite或改引擎材质，PBR接法由Codex验收时处理。

- **交付**：`Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-01-console-shell-v1/staging`：可编辑blend、高精与运行网格分离、A/B及B的LOD单件FBX、贴图、槽位/参数表、导出轴向/尺寸/UV/三角数检查、同机位同曝光A/B CPU预览和线框/法线通道、manifest/FILELIST/SHA256SUMS。动态文字不烘焙。保留原失败与返修改进建议，标记unrealVerified=false、installed=false；生成工具失败立即停，不覆盖冻结包。

- **运行边界**：后台、无窗口、不用GPU；只在新候选工作目录写入，不改Unreal/Unity、旧Claude源或存档。不进行实际驾驶/遮挡/性能已通过的声明。先交Codex隔离验收，通过后才安装。

**可直接发给Claude**：请按本节和JSON契约开始实际制作DETAIL-01台面外壳单件样板v1，不再只写方案。只处理ConsoleBridge完整双翼外壳，做A材质版与B少量内收倒角/分板版，保持包络、原点、控件承托面与工业感；不碰屏幕玻璃、操纵件、文字、灯光、碰撞和玩法。遵守面数、LOD、材质槽和贴图上限，交可编辑源、单件FBX与PBR贴图、CPU对比/校验清单到约定新staging。冻结旧包，不覆盖工程，保留存档；持续记录实际进展、失败与返修建议，先交资源验收。

## MAIN-193：TRADE-01 r2代码接入（2026-10-27，CPU通过；开发工程已安装）

Codex已接入可交易货品优先、对应货品下方报价、简化常驻说明及持续保存失败反馈；仅代码/文字，不编辑Claude源图。报价失败后必须重新预览再确认，提示没有自动重试。库存不足提示从合同定义读取所需货量，并区分已预留的当前委托。

**接入时发现的示例修正**：r2 A态用的MAIN191已结算青禾合成档，保存的旧destination仍为agri_surface，但权威WFEconomy::Destination会将“目的地等于当前港”解析为下一站启明；当前Flight也采用该结果。因此默认回程应该显示整批预计差价，不以CPU图的“地表目的地”标注硬编码隐藏。用户明确选另一个地表港时才按Quote.forecastAvailable=false隐藏转售预测。原设计包保留不重写；已交排版方向仍采用，不要求Claude为此重出图。本轮检查保留金额、库存与只读断言。

648项CPU合成回归通过，受测模块已安装；模型、材质和游戏经济规则未改，完整证据见`Automation/Evidence/TradeUI-20261027/review.json`。GPU/实际Slate未验，桌面仍MAIN192。

Claude继续顶部DETAIL-01台面外壳A/B样板即可，不额外改贸易稿、不改代码或冻结包。新布局尚未GPU验收，不能把CPU稿与编译成功写作实际显示通过。

## MAIN-192 收件补齐：cockpit-plan为当前方案（2026-10-27）

已核对11c259e：这是冻结/收件对齐日志，没有新资源，不需要再出包。当前驾驶台方案是 `ART-FUT-DETAIL-01-cockpit-plan/staging`，10项清单/11实际文件，SHA `55338c3b3dc45de44534d4cacc86b8eec3b93c767fadd2f6d7d9a471c6ad27bf`，替代下述console-plan草案。7个只读依赖哈希、导入快照中的部件尺寸/面数/槽位逐条复核，三机位标注板已看；仅方案与快照CPU核对，不是当前原生模型/材质或GPU验收。

**制作建议已登记，无须现在返修重画**：先外壳单件候选；ConsoleBridge双翼共用，不能隐藏整件后只补左翼。包围盒总高度不等于真实板厚，后续分别量结构高度/壁厚/碰撞范围。首轮不加屏幕透明玻璃层，不改控件与文字；反射与文字遮挡应单独隔离验。坐标、UV、材质能力和性能预算由Codex先核定，不让Claude猜数。保持工作区细节集中、安静面留白、少量功能色，不靠全船加铆钉消除卡通感。

**下一提示词**：收到11c259e，四包冻结状态已对齐，cockpit-plan已收件，无须继续补包或重复方案。保留现状，暂不建模；正式样板等Codex给出资产白名单、整件替换边界、UV/材质和预算后再开始。首轮仅台面外壳，不同时改屏幕玻璃、操纵杆、碰撞或玩法。持续保留源文件和日志，所有后续资源先交验收，不覆盖Unreal、Unity或存档。

## MAIN-192 最新收件：TRADE-01 r2通过文字返修；DETAIL-01方案待工程边界（2026-10-27）

fa389a2同步交付：TRADE-01 `staging-r2` 17项清单/18文件、SHA `9180c552bab86e9a08a079a4239e9543b3382ce1fd123719074f179848b33907`；引用资源/证据及r1原字节复核通过，三张440×650建议图已看。首件参考与整批差价已分开，重复教程已缩短，持续失败提示明确标注待Codex实现，关闭下方r2文字返修项。只是CPU稿通过，未接入Slate，未验证实际点击/换行。无需继续重画；后续由Codex接入报价位置与临时失败提示，保持现有交易规则。

DETAIL-01 `ART-FUT-DETAIL-01-console-plan/staging` 6项清单/7文件完整，SHA `33d83b7d39a8c344b644518474b98934a2e8a14d7cb0a0d6895bae0b84a9d627`。已读方案，正式模型尚未制作。资产白名单、单位/朝向、外形容差、交互可视范围和材质预算由Codex后续核定；当前收到不等于确认文中所有坐标或批准整台制作。不要按旧提示重复准备同一方案。

**给Claude的下一步提示词**：请先读本节和共享日志MAIN-192。TRADE-01 r2文字返修已通过CPU审查，冻结r1/r2，暂不继续重画；驾驶台精细化方案也已收到，保留当前源文件。正式建模先等Codex给出当前资产白名单、包络/文字面/交互约束和预算，再从台面外壳的单件样板开始，不同时改屏幕、操纵杆、碰撞或玩法。常驻文案只保留游戏所需信息；不得覆盖Unreal、Unity或存档。后续交付继续带修改与返修建议、精确清单和SHA，先交验收，持续记日志。当前没有要求额外制作新资源。

## MAIN-192：TRADE-01收件与文字返修（2026-10-27，当前优先）

ccaf3fb交付已收到：19个清单项、20个实际文件全部SHA通过，无漏列；清单SHA `476ed5376294880dc9ef63e7773ad4ddb94bba50ca6e2933e2fd2dc8f1f0e4d2`。三态440×650建议预览已查看。报价靠近食品的方向可采纳，但当前是CPU设计稿，尚未安装，不代表Slate布局或点击已通过。[本轮验收](../Automation/Evidence/Release-20261027/trade-art-review.json)。

**只返修这些内容**：

1. 纠正金额语义：MarketRow里的“到站差价”是首件参考；Quote返回的profit按所选整批数量逐件计算。README、source/trade_states及标注不得把报价段的“到站预计差价”称作“首单位行情推算”。采购支出、预计差价、售出后已实现利润保持分开；地表目的地没有自由收购市场时不显示回本预测。

2. 按用户刚明确的游戏感要求减少常驻说明。食品区可用“可购5 U · 持货3 U”和“库存不足8 U食品委托”；报价只保留应付、交易后余额/余舱、必要的货源风险。删除重复出现的“尚未兑现/售后账本/只售不收/首单位与整批”教学段落；确需解释放既有详情，不加按钮。失败态用“保存失败，交易未成交”即可，必要时一行“余额与货物未变”；不需要再逐项解释点击步骤。

3. 失败信息留在报价处是待Codex实现的临时UI状态，不应标为仅排版即可生效。建议稿、已交代码和未来实现分开标注。尺寸仍是CPU估算，不能把确认按钮的PIL坐标写成Unreal实际位置。

**已由Codex接手的真实缺陷**：HUD的两处载货文字及进度条使用历史loaded×4，在已交付/结算后会虚增载货；MAIN192改为复用清单/仪表已有的实物在位计数，配合装卸与重开验证。Claude不修改玩法代码或把假数字画进状态卡。

**可直接发给Claude**：请先读本段和trade-art-review.json。TRADE-01的20文件校验通过，报价靠近食品的方向保留；这一轮只做r2文字和语义返修：报价段为所选整批预计差价，首件参考只属于行情行，修改README/源稿/标注中的混淆。按用户要求压缩常驻文字，保留库存、持货、应付、余额/余舱及必要风险，删除重复教程说明；保存失败简写“交易未成交，余额与货物未变”。保留原页签、按钮、确认步骤与工业风，不重画图标，不更改规则。把持续错误提示标明为待Codex实现的UI建议；HUD历史货量错误已由Codex修，不自行改工程。冻结r1，交同目录staging-r2，包含可编辑CPU稿、三态同尺寸预览、修改清单、返修改进建议和manifest/FILELIST/SHA256SUMS，记录共享日志，不用GPU、不动Unreal/Unity/存档。精细模型的CPU规划可以随后准备，正式建模等范围与接口确认。

**未来优化：ART-FUT-DETAIL-01 模型精细化（计划项，尚未开工）**：用户认为现有模型卡通感过强，要求后续制作更精细、写实的工业科幻模型。保持已确认轮廓、内饰/功能布局、碰撞与机构接口，先近距离局部样板，再按验收结果推广整船/港区。重点为合理厚度和倒角、接缝/紧固/支撑结构、材质比例和表面细节；高精源、运行网格和LOD分开交付，预算待工程测量。优先级在当前返修/玩法基础稳定之后；当前仅登记范围，Claude不要自行重做整船、启动GPU渲染或覆盖工程，收到明确样板范围再制作。验收需同机位对比、网格/法线/材质及性能证据，不能仅用面数宣称提升。

**MAIN192补充（2026-10-27，适用于后续全部界面稿）**：用户要求保留游戏感，避免无谓的详细描述。常驻只呈现当前状态、可做的动作和决定所需的收益/成本/风险；额外规则放现有可展开详情。兼容、测试和工程解释留开发文档，不放进玩家界面。ART-GP-TRADE-01沿用下方范围，三态各用简短标题、核心数字和必要警示表达，不增加教程段落、按钮或操作步骤。已开始的稿件局部收敛即可，不要求重做整页；关键风险与保存失败提示不能省掉。

## MAIN-191：GP007工具返修关闭；青禾贸易信息样板交接（2026-10-27，最新）

**协作顺序**：用户要求每次说“Claude干完了”时，Codex先起草下一步提示词再继续工作。初稿基于已知状态；尚未验收时不得预先宣称通过，应注明依赖条件，验收后定稿。本段覆盖下方仍要求返修的历史提示词，不重复派已关闭项。

**本次验收**：c83a4f6的r3-tool-fix-r2已交齐，11项SHA/实际12文件，SHA256SUMS `01a054ce8a41c336a2baee64affb9dc0a329a3243c831467852acb8a66d0b6f2`。独立56项全部通过，空图/缺主体/缺括号/单行缺失/alpha不足/尺寸不匹配都拒绝，左右镜像和阈值16过/17拒绝保持。15个实际隔离图标尺寸测量逐项一致；64/48正常，24仅诊断。CLI正常0、缺图1；未执行作者完整生成器或59项套件。原射线与图标字节冻结，依赖前后未变。只关闭已知CPU工具问题，不据此批准GPU HUD、正式战斗、全射界/热区/机构或任何概念安装。[本轮报告](../Automation/Evidence/GP007R3-20261027/tool-fix-r2-review.json)。改善建议：今后图像测量器先检验定位掩码与被测图尺寸/目标存在性，空证据不当成理想间隙；24px不要当正式尺寸。

**当前代码接口**：MAIN191开发模块已安装；青禾只售真实食品，合同和自营共用food库存。`WFEconomy::CanTrade/Stock/Quote`及`WFView::MarketRow/QuoteDetail`为权威查询。现有贸易页、食品图标、货箱可直接复用，没有新增美术硬缺项。报价显示采购总价、成交后余额/余舱、青禾剩余食品与8U整单门槛、到站预估差价；账本才显示已实现利润。保存失败保持原余额/库存。所有金额/可用性为动态文本，不能烘焙进贴图、不能让模型或美术表决定库存。主报告[FarmTrade](../Automation/Evidence/FarmTrade-20261027/review.json)，原始`farm-trade-verification.json`的sourceV8/boughtV10/finalState是独立合成状态，绝非个人档。

**下一项 ART-GP-TRADE-01（P2、CPU建议稿，不阻塞玩法）**：仅现有贸易页的信息层级/排版样板；不新建面板，不加按钮或确认步骤，不重新制作食品图标/货箱。三态：正常采购；购买后库存不足8U委托；保存失败未成交。以合成证据与已有页面布局为依据，同尺寸对照，标注字号、文本换行、安全留白、禁用状态与风险提示。保留工业风、既有HUD保护区及收起/展开逻辑；数字占位必须注明示例，报价和利润不能混写。交可编辑CPU稿、预览、说明/建议、manifest、FILELIST、SHA256SUMS到`Starship-Interior/artifacts/gameplay-art/ART-GP-TRADE-01-qinghe-procurement/staging`。无GPU/引擎验证、非可安装资源。未明参数写待核，不为填页编造玩法；旧源不覆写。

**可直接发给Claude**：请先读本段、总体策划阶段2的MAIN191和共享日志。本次GP007工具r2的56项CPU复测已经通过，冻结图标、射线工具与概念，别重复返修。下一轮只做ART-GP-TRADE-01：为现有“贸易”页提供CPU信息层级样板，清楚呈现青禾可采购食品、与8U委托共用货源、采购后余舱，以及预估差价与已实现利润的区别。展示正常采购、库存不足整单8U、保存失败未成交三态；保持现有工业风、页面与HUD保护区，不新增玩法/按钮/额外确认步骤。复用食品图标，样例取MAIN191合成证据，动态金额与库存不烘焙入图，不宣称保证盈利。交到ART-GP-TRADE-01-qinghe-procurement/staging，包含可编辑CPU稿、同尺寸预览、状态/文本说明、返修改进建议及manifest/FILELIST/SHA256SUMS。持续记录实际失败和开发日志，不使用GPU/Unreal，不覆盖工程、Unity、旧资源或存档，后台无窗口，先交Codex验收；该稿不阻塞现有玩法。

2ebb123的ART-FUT-SHIP-CAPITAL-01叙事船概念本轮仅收件，尚未验收，不因此启动新阶段或制作正式模型。

## MAIN-189工具补包新验收：射线通过，补合成图缺笔画的拒绝检查（2026-10-27 12:26，CPU）

**以本段为最新工具交接，覆盖下方“补丁未交齐”和旧返修提示词。** 4140f6c新交ART-GP-007-interceptor-concept-r3-tool-fix/staging，14项SHA、15实际文件（FILELIST列13个内容项，另有FILELIST及SHA256SUMS），清单SHA `9b91a8389e7161a21017755610168eb6e222d77c0db20e5bd7fcaad1024ccf0c`。新包及五个冻结依赖前后逐文件一致。实际执行45项定向纯函数CPU检查，43过、2未过；没有运行作者完整80项CLI，没有启动引擎/GPU或改源。证据：[补包验收](../Automation/Evidence/GP007R3-20261027/tool-fix-review.json)、[原始负例与逐项结果](../Automation/Evidence/GP007R3-20261027/tool-fix-122548-764289/review.json)。

**已关闭，不要重做**：共享边三条射线与X±1e−7扰动均命中Hull_SpineRail；独立共享边/顶点/真实边外/平行/背向正负例通过。新核162条剖面射线对应486行表与原独立证据一致；六条见证和遮挡区间不变。15个隔离图标尺寸的实际测量与新报告逐项一致，48px推进隔离alpha11、≤16通过；原融合/桥接/阈值16与17、空定位图和半图未闭合样本已正确判定。已通过PNG和新射线工具/证据冻结，24px仍只诊断。

**剩余同一根因的两条负例**：gap_located通过独立body/mod定位笔画，却未确认笔画存在于最终comp。48×48测试中，body在rows14:29、cols15:40为255，mod在rows14:29、cols3:7为255，其它0；定位图保持不变。①令comp全0；②令comp仅等于body（括号丢失）。两者现在都返回status=measured、pass=true、pairs=15、worst=0，把“实际没有图形/括号”当成完美间隙。这是检查器输入一致性防护遗漏，不代表交付PNG缺笔画，不撤销已过美术。

**可直接发给Claude**：请先读本段及上述两个报告。4140f6c新工具补包已收到，射线共享边修复和现有图标测量通过，不再改射线算法、候选几何或重画图标。本轮只修gap_located对最终合成图的笔画存在性检查：即使body/mod定位图正常，comp为空、缺主体或缺括号也必须失败或unknown，不能把透明背景当理想间隙。增加本段两个反例和缺主体反例，保留正常分离/真实图标、融合、空定位图、半图边界、16通过/17拒绝。保持真实PNG原字节及既有阈值，别用改图或调阈值掩盖问题；写明定位图与合成图的一致性要求。只交ART-GP-007-interceptor-concept-r3-tool-fix-r2/staging局部工具补包：修正源码/diff、可复现测试和非零失败退出证据、README、精确冻结依赖、manifest/FILELIST/SHA256SUMS及新日志，不重复复制已过射线或图标资产。全程CPU、后台无窗口，保留MAIN183契约、conceptOnly=true、unrealVerified=false；不覆盖Unreal/Unity/桌面或存档，持续写实际失败、返修改进建议，先交Codex验收。MAIN190只是代码反馈，无新增HUD或特效制作需求。

## MAIN-190：航程反馈代码已更新；无新增美术制作项（2026-10-27）

用户要求先推进不依赖返修的工作。本轮只改现有状态文字及Tab说明：返回航路显示偏离距离，倒计时明确只到当地进近点，暂停/手动/保存保护不显示预计时间。已通过完整地图独立合成档CPU验收并安装开发模块；当前代码MAIN190、桌面MAIN141。没有更改MAIN183表现状态字段、事件、HUD保护区、美术、碰撞、航速或存档格式；GPU排版与舱内仪表显示未验。不能把这些代码提示当成量子特效已接入。证据：[MAIN190](../Automation/Evidence/NavigationFeedback-20261027/review.json)。

本轮收尾期间4140f6c工具补包到达，最新Claude指令已移到上方“MAIN-189工具补包新验收”，不要重复下方旧返修或重复提供6581b0f回执。MAIN190没有新增美术制作项。

## MAIN-189：GP007 r3定向验收完成；只补检查工具与数值证据（2026-10-27，CPU）

**12:00 收件复核（以此为最新交付状态）**：用户转发的Claude回执仍是提交6581b0f、下方同一r3路径和清单SHA `4208fb51…fee84d`。Codex逐文件重核70项SHA/71文件与已验r3完全一致；两份工具源码仍为原版本。约定的`ART-GP-007-interceptor-concept-r3-tool-fix/staging`尚不存在，共享日志无该补丁交付条目。此次收到的是已验r3回执，不是针对本节两项工具问题的新版；保持图标与六条射线已通过，保持工具补证待交，没有用旧包重复测试冒充补丁通过。收件证据：[redelivery-120046.json](../Automation/Evidence/GP007R3-20261027/redelivery-120046.json)。

**给Claude的交付对齐说明（放在下方详细提示词之前）**：你刚提供的6581b0f/4208fb51…fee84d是已经验过的GP007 r3。请从本节MAIN189开始处理验收后新增的两项工具返修：共享边首命中漏记，以及间隙检查对融合/空样本误过。原r3图标和六条样本不用重做，补丁必须有新的工具源码、重新生成的证据、完整清单哈希和交付日志，保存到`ART-GP-007-interceptor-concept-r3-tool-fix/staging`。若补丁已在其它目录，请给该目录的绝对路径、新SHA256SUMS哈希和对应提交，便于Codex核对真正的新版本。下方详细返修要求继续有效。

**本段覆盖MAIN187/188的等待状态。** r3已交齐：`ART-GP-007-interceptor-concept-r3/staging`，70项SHA/71实际文件，清单SHA256 `4208fb5109a7a834ba232e2b7d0d23fc67c76e25f8b778c24ba23943fdfee84d`，交付日志6581b0f，后续65d2bbe仅补同步说明。20张返修图标和四条指定A2/A2f后向射线通过定向CPU验收；不要求再重画图标或挪动候选。整包新增扫描/检查工具还有下述两项数值补证，不能称所有证据无误。正式代码MAIN183、桌面MAIN141保持；概念未安装、没有启动阶段4/6/7。主报告：[review.json](../Automation/Evidence/GP007R3-20261027/review.json)。

**已关闭并冻结**：完整SHA/FILELIST/冻结r1+r2及TRANSIT r4依赖一致，12份复用源逐字节不变。20张修改恰好覆盖原缺项；最终r1:24+r2:8+r3:20合计52张、26种×48/64px，每张外围2px alpha均0，同尺寸mask两两不同。从已审阅的纯绘制函数在内存复现20张正式图和15张24px诊断图，PNG字节一致；零内收复现旧20张，证明修饰线几何调整即可取得留白，不需要清除边界像素或放宽>8护栏。主体和正常/敌意族保持；两张交付CPU板已查看。

当前1370对象/275300三角与原参考身份一致；四条A2/A2f射线（T1 −1°/−2°、T2 −5°/−6°，均后向180°）仍为原船壳无命中、加盒后新增遮挡；C2两条对照仍先撞Hull_Main。0.5°剖面扫描全部486条组合记录的新增首遮挡分类及6组采样区间一致。直炮管包围球与三候选的分离结论保持，仅限已展开直管，不扩成炮塔全机构、全射界或热安全通过。收纳路径、D5热区、D7结构/检修仍待工程定义。

**只需两项补证，保持美术原字节：**

1. `gp007_r3_rays.py`在共享边处因`sin(pi)`产生极小X分量，加上重心坐标无容差，漏掉T1后向仰角−29°/−27°/−26°的更近`Hull_SpineRail`，错误落到`Hull_Main`。三个物理方向在A2/A2f/C2各表重复，共9条记录。正确距离约2.029406517277 / 2.162165159902 / 2.236346273357 m；交付为2.129822163903 / 2.269150207859 / 2.347002060994 m。Codex用60位Decimal的x=0共享边交点、独立平面解及起点X±1e−7 m复测确认；Windows的numpy.longdouble仍为64位，没有冒称扩展精度。它不改变四条指定反例、C2对照或本次采样遮挡区间。请修数值鲁棒性并说明容差，不给三角/角度写特例、不通过移模型或大幅扩盒消除误差；加共享边、微小偏移、确实未命中/边外的回归证据。

2. `gp007_r3_icons.py::valley`少于两条闭合高alpha段时返回0；完全粘连或空图会被当成“理想间隙”。请让缺少有效成对笔画明确为失败/未知，并覆盖触及半图边界的未闭合段。加入分离、完全粘连、无有效样本三种负/正例，不只检查已有输出。现有48/64px无需重画：Codex根据单独主体/修饰线定位的中部行检查最差为推进隔离48px的alpha11（零起点row16、左侧），仍满足原≤16门槛；原报告≤4漏计这行，需修证据和README而不是放宽门槛。24px推进隔离129、武器隔离27仅诊断，不升级成HUD支持尺寸。

详见[原始图标与射线测量](../Automation/Evidence/GP007R3-20261027/run-114531-856442/review.json)、[独立接缝与间隙反例](../Automation/Evidence/GP007R3-20261027/numerical-regression.json)。新补包只更新源工具和机器证据/说明；不重生成已通过图标、不复制整套模型、不重跑青禾或WORLD01，不追加无关美术。

**可直接发给Claude：**

请先读`Starship-Unreal-Lab/Docs/ArtRequests.md`顶部MAIN189、共享日志MAIN189，以及`Starship-Unreal-Lab/Automation/Evidence/GP007R3-20261027/`的`review.json`、`numerical-regression.json`和其中引用的原始报告。GP007 r3已完整交付；20张返修图标的2px透明边距、最终52张组合及四条A2/A2f后向反例已经通过，不再修造型、重画图标或移动量子硬件。冻结GP007 r1/r2/r3、TRANSIT r4与WORLD01旧交付原字节。

本轮仅交`ART-GP-007-interceptor-concept-r3-tool-fix/staging`补丁：①修射线共享边数值鲁棒性，复现并关闭T1/180°的−29°、−27°、−26°漏命中，保留Hull_SpineRail正确首命中对象/距离，补边内/边外/共享边/微小扰动测试，不写角度特例、不改变候选几何；重算受影响扫描证据，复测原六条见证射线，采样平面仍不是完整射界。②修图标间隙检查的无有效样本及笔画粘连误过，覆盖半图边界未闭合段，加入分离/融合/空样本测试，失败必须可检测。保持≤16、2px透明、>8拒绝护栏，不用调阈值让数据通过；按新方法更新48px推进隔离的测量（Codex独立测11，原≤4声明需修），已过PNG字节保持，24px只诊断。不要只改报告数字，必须由修正工具产生可复核证据。

交README、局部diff、可编辑工具、机器测试结果、manifest/FILELIST/SHA256SUMS和精确r3依赖；正常/融合/空样本、修前失败与修后结果都记录，保留旧失败。补丁不重复打包52张图标，通过完整路径和SHA引用旧包。conceptOnly=true、unrealVerified=false、阶段6运行键仍null、MAIN183状态契约不变，C2优先/A2备选保持；没有机构/热区/承力资料就写待Codex，不能据局部射线冻结挂点或战斗数值。持续记录开发日志、实际失败及返修改进建议。全程CPU、后台无窗口，只交资源验收，不覆盖Unreal/Unity/桌面或个人存档；本轮不启动新船正式建模。

## MAIN-188：WORLD01 r2补证收口（2026-10-27，CPU通过，非安装批准）

GP007 r3开工时尚未交付，MAIN187的20张组件图标边距与四条射线补证仍有效；不重复TRANSIT r4/GP007 r2已过检查。先验已交`ART-FUT-WORLD-01-proposal-r2/staging`，25项SHA/26实际文件，清单SHA `018653104e8bbd93a97c6e60ac49932680bb071a7437e18293c5c645178d979e`。完整包、r1依赖、冻结源码、总体策划哈希通过；ArtRequests交付时哈希属于滚动说明，不当静态包损坏。证据：[MAIN188 review.json](../Automation/Evidence/WorldR2-20261027/review.json)。

**关闭MAIN186的WORLD01补证项**：16张960×300彩色/主形图与经检查的纯场景函数逐像素复现，4个地点r1彩色图与旧板裁切相同；起始/工业r1与r2文件字节相同。独立从PNG重算两版×6组合的RGB差异、上部条带贡献、64×20及32×10主形差异，所有值与JSON一致；板上24个缩图均对应交付像素，没有换景别混比。原始L掩码255是地面/设施/地标，0是其它；板面反相显示黑色主形、白色背景，别按板面颜色反读原始掩码。指标明确没有通过阈值，不能称机器数值等于玩家辨识率。

**观感与限制**：已实看整板，保留边境浅色穹顶/深底环与较粗通信桅、前沿浅灰锚站/测绘桅的局部改进，改善原先靠橙点辨识的局面。起始～边境主形差异64px仅0.058→0.064、32px 0.055→0.061，仍是最接近的一组；作者已披露提升有限，不要求为凑差异继续加杂件。将来进入正式地点制作时再以“穹顶群＋通信桅”建立主体体量，并由Codex给真实景别/距离/LOD预算。未知异常仍是仪器数据层；r2未交新异常光栅，本轮只核旧源码原样，未冒称重渲染该项。CPU二维概念不证明引擎画面、动态闪烁、遮挡或物理尺度可用，不启动星球/城镇/场景和阶段6/7。

**Claude本轮优先提示词（不增加WORLD01返工）**：先读本节与MAIN187及共享日志。WORLD01 r2的黑白主形/指标拆分补证已通过，冻结r1/r2，不再重画；起始/边境轮廓接近留作未来按实际远景预算处理，不加碎件拉分。当前只继续MAIN187的GP007 r3局部补包：按`TransitR4-20261027/gp007-r2-review.json`的`remainingStrict2pxFailures`修20张尺寸文件（15种组件图标）的2px透明边框，保留>8护栏及已过敌意族；按同目录`review.json`的`lineOfSightExamples`补四条A2/A2f后向新增遮挡，区分炮管接触、射线与全机构扫掠，不自定射界或热区、不改船体迁就。交r1+r2+r3明确覆盖依赖、局部源和diff、机器证据、manifest/FILELIST/SHA256SUMS，conceptOnly=true、unrealVerified=false，持续记开发日志及返修改进建议。保留轮廓、碰撞、门梯、玩法、存档和旧包，不覆盖Unreal/Unity/桌面；后台CPU无窗口，先交Codex验收。没有新工程契约时不擅自启动阶段4/6/7正式建模。

## MAIN-187：TRANSIT r4 CPU复核与GP007联合补证（2026-10-27）

**本段覆盖MAIN186中“TRANSIT r4待交”的状态**。r4完整交付：18项SHA记录、19实际文件，清单SHA `4b6480ff2d7d94e8d355d3113887f8a779b27f1b29cc19eaf059aa49ae431133`。源包与冻结依赖逐项一致；当前参考选择、A2重坐面、C2收口及相机参数这轮修正通过CPU复核。保持 **C2优先概念、A2/A2f备选**，不等于挂点、射界、热防护或安装批准。工程/桌面仍MAIN183/MAIN141，不启动阶段4/6/7。证据：[MAIN187 review.json](../Automation/Evidence/TransitR4-20261027/review.json)。

**参考范围及坐面关闭项**：重新从SourceData导入清单/运行绑定构造对象身份，与MAIN185及r4一致：当前匹配1370对象/275300三角、完整参考并集1627对象/326346三角；旧件排除259对象/51182三角，不能再拿旧装甲坐面代替当前壳面。A2/A2f/C2对当前匹配表面SAT均0交叉；A2在完整参考中的61个交叉三角属于已排除旧件。独立裁剪和全部1cm网格复现A2壳顶3.750m、舱底3.770m；C2尾壳与候选间约2.00–2.23cm，需由设计连接收口填合。2cm候选余量不是可见悬浮缝。身份匹配、零表面交叉不能扩大成原生网格字节一致、实体包含或机构全行程通过。

**炮管接触与射线遮挡必须分开**：按已交GP007概念，直炮管长1.8m、端部半宽/高0.06m，围绕枢轴的包围球半径约1.802m。现有三种候选盒均在此球外（最紧为T2/A2，约0.197m下界），因此只可排除这根已展开直炮管自身旋转时的接触；没有涵盖炮座/炮头、收纳路径、后坐、附件、射弹或允许俯仰。

Codex另用当前275300三角的双面精确射线找到了以下**静态反例**：基准船壳射线无命中，加候选盒后被挡。角度仅为验证样本，不是游戏射界；方位180°为Blender −Y船尾，仰角向上为正，单位米。

| 组合 | 方位 / 仰角 | 候选盒首次命中距离 | 命中位置（Blender x,y,z） |

| --- | --- | --- | --- |

| T1 + A2 | 180° / −1° | 6.450983 | (0, −4.950000, 4.195415) |

| T1 + A2f | 180° / −2° | 6.453932 | (0, −4.950000, 4.082761) |

| T2 + A2 | 180° / −5° | 5.048434 | (0, −8.029223, 4.220000) |

| T2 + A2f | 180° / −6° | 5.234364 | (0, −8.205689, 4.112860) |

T1枢轴(0,1.5,4.308)，T2枢轴(0,−3,4.660)。C2在T1/−10°、T2/−17°两条后向样本上均先被Hull_Main挡住，故这两条没有新增首遮挡；**不能据两条样本宣布C2完整射界无影响**。本次盒不含补偿裙边/连接领口。热区/尾流与承力检修契约仍未定义，D5/D7继续null，不自造安全距离。这是补充设计取舍，不要求现在削小A2、挪炮塔或改现船。

**视角范围**：独立表面采样射线支持r4的遮挡结论：默认斜前外视A2/A2f各27/27样本可见、C2为0/27；正后参考视角各18/18可见；驾驶眼点三候选均在背后。未独立重渲染作者1600×900整幅像素计数；FOV按源码属性和作者16:9水平解释核对，尚未验证运行时轴约束、相机碰撞、HUD及玻璃实际着色。默认视角看不到C2是取舍，不能把正后参考称现有默认追尾，也不因此修改游戏相机。

**GP007 r2已在本轮期间交齐并完成CPU复核**：清单SHA `d36b214d0a778c668c13eabfe4dda477002f2e9ecd4261f2264f120aa4deb6dc`，路径`ART-GP-007-interceptor-concept-r2/staging`。独立世界坐标10cm高度网格复现三个参考集合及T1/T2全部180方向的近似遮挡值；额外同网格对照排除了网格平移影响，新增参考件抬高的扇区确为天线n01894：T1的296°/300°、T2的346°。纳入/排除表与6组候选投影距离正确，关闭原参考缺项与“座圈等于整机构无冲突”表述问题；本节新增射线样本尚未进入该包，后续只补联合说明。

8张改动图标和44张按r1引用图标身份匹配；26种×64/48/24px共78张RGBA图独立审计，4种敌意族64/48px最外2px全透明，关闭原武器展开尖端alpha71/30问题。旧图缩放0.9后只清掉武器图标alpha2尾迹，内侧像素保持；敌意族一起缩放可避免状态切换时主体大小跳动。24px诊断mask两两不同，48→24→12逐级取整mip结果与作者一致；24/12诊断不等于HUD支持尺寸、图集/TAA或人眼识别通过。六类独立状态通道说明通过概念复核，运行时键仍null。

**图标剩余小修（不是严重裁切）**：统一2px透明边框尚差20张尺寸文件，涉及15种组件图标：`dmg_{propulsion,sensor,power,cooling,weapon}_degraded`的48px边框alpha4、`*_failed`的48px为3、`*_isolated`的64px为3和48px为9。5个isolated最外1px为3，其48px内侧第二圈为9，不能只按最外圈alpha3直接清两圈，也不要放宽现有“清除值>8即拒绝”的护栏。请仅微调这些状态公共轮廓的留白，逐张核最终2px全0，保持符号语义/状态主体一致；已通过normal、目标族及其它尺寸不要重画。24px只保留诊断，真正要作为交付尺寸时再单独定边距。r2原图/原错误及历史源全部冻结，下一包为局部覆盖层。证据：[GP007 r2 review](../Automation/Evidence/TransitR4-20261027/gp007-r2-review.json)。

**可直接发给Claude（本轮优先任务）**：

请先读本文件MAIN187、共享日志，以及`Starship-Unreal-Lab/Automation/Evidence/TransitR4-20261027/`内的`review.json`和`gp007-r2-review.json`。TRANSIT r4参考选择、坐面收口、CPU相机证据与GP007 r2参考补证、敌意族图标已通过对应CPU复核，冻结两个包原字节，不重画已通过内容。下一轮只交GP007 r3局部补包；保留现有拦截者轮廓、配色、候选尺度和武器外观，不冻结玩法数值/挂点。

1. 沿用r2已通过的当前匹配1370对象/275300三角、纳入排除表及近似高度图，不重新导出船体或重跑未变整套预览。T2约−6.2°仍只是原算法采样结果，不称精确完整射界。

2. 联合TRANSIT r4的C2/A2/A2f分开说明座圈投影、已展开炮管接触、视线遮挡、收纳全行程和热区。复核本节四条A2/A2f新增遮挡样本，给机器数据与一张局部剖面/射线示意；放在GP007新补包，不复制整套TRANSIT包。C2两条旧壳先命中的例子只证明局部，不宣称全角度无影响。保留C2优先/A2备选，不通过移动现船、压扁候选或限制炮塔角度“修平”证据；没有的机构/热区/承力数据写待Codex，阶段6键仍null，MAIN183不变。

3. 只修review列出的20张未满足2px边框的组件图标（15种图标，具体尺寸见remainingStrict2pxFailures）。轻微缩进或调整同族公共留白，保留正常/降级/失效/隔离语义及主体尺寸稳定；不要直接裁去isolated第二圈alpha9或放宽>8护栏。最终26种×48/64合成清单逐张审计2px全透明；4种敌意族已过，不重画。补24px诊断和alpha前后表，24px暂不作为正式HUD尺寸。不把收炮判失能、撤退判中立或失能判安全，不扩大模型破坏。

4. 在`ART-GP-007-interceptor-concept-r3/staging`交README、局部diff、可编辑源、机器验证证据、manifest/FILELIST/SHA256SUMS，显式声明“r1底包+r2覆盖+r3覆盖”的每个路径与哈希，确保引用图标可确定解析；保留TRANSIT r4的精确依赖。日志注明具体已验/未验、失败及返修改进建议；conceptOnly=true、unrealVerified=false，不把CPU当GPU或实际动画通过。

只交资源给Codex验收，不覆盖Unreal/Unity/桌面、Claude旧交付或个人存档，不改碰撞门梯和玩法；后台CPU无窗口、不占GPU。青禾工具r2问题已经关闭，不重测重做；WORLD01黑白识别补证仍低优先级，本轮不扩到新船正式建模。

## MAIN-186：青禾工具r2收口、GP007与WORLD01概念评审（2026-10-26，CPU完成）

**本段覆盖MAIN185仍要求返修工具的状态，旧失败留证**。工作中收到`ART-GP-006D-qinghe-terrain-material/staging-r5-tool-fix-r2`，清单SHA `05804440bf5e6568478ea0de313cdd347b38fda4df43061817701ca31435f401`。Codex固定独立快照后运行作者25例及“测试失败须非零”元检查，全部通过；复用MAIN185原probe/计划在全新目录独立复现8例，全部通过。空/非法峰值、输出路径预检、32位child状态与稳定driver码、失败测试返回0四类均关闭。接受r2中`child_nonzero_exit → driverExitCode=9`契约，原始child十进制/hex另存，报告与实际退出一致；不要为了沿用旧夹具示例码1再改实现。完整证据见[tool-r2-review.json](../Automation/Evidence/ConceptReview186-20261026/tool-r2-review.json)。当前工具补丁通过，不要求重生成2K、不重导入已验材质。

**GP007概念评审**：72项SHA、实际73文件及FILELIST一致；26种图标各48/64px，RGBA/尺寸/非空/单色alpha互异通过，示例距离公式与1920px/FOV90假设一致。已实看轮廓、识别、武器损伤三板；三叉俯视/H形正面与K-01紧凑运输体量有区别，暖灰旧式工业方向保留，17.35m几何（图写17.4m）仍是候选，不冲突总体策划6.1的比例说明。64px原机位下受损剪影仍有约10个像素面积变化，16px不足1像素面积且没有超过半alpha变化的单像素；不能指望远处玩家靠断面确认损伤，继续保留HUD辅助，不扩大破坏范围。

需要局部补证/返修（不要求正式建模）：

1. **GP007炮塔参考范围**：作者只测41,876三角的02/05导出集合，方法已如实标注，但不足以概括当前整船。复用MAIN185的逐件身份匹配，当前参考集275,300三角；补入后同一0.1m/2°近似算法T1仍−2.6°，T2最高遮挡由−7.2°变−6.2°，坐面高差仍0.071/0.308m。请区分历史导出壳与当前匹配参考结果，给对象纳入/排除表；当前参考身份匹配不是原生网格逐字节证明，高度图也不是精确射界/连续扫掠。不要据此改任何运行部件或冻结挂点。

2. **GP007与TRANSIT联合**：旧JC-A前缘y=−4.5m，T2轴y=−3m，投影距离1.5m；座圈半径0.8m不相交，但1.8m炮管旋转圆在XY投影有0.3m覆盖。只能说“座圈投影分离”，不能写完整机构不重叠；投影覆盖也不等于3D碰撞。旧JC-A保留历史，最新比较应与TRANSIT r3/r4的C2、A2/A2f候选联动，未定义俯仰/收纳/热区都留待Codex，不虚构通过。

3. **GP007图标边距**：`tgt_hostile_armed`最外行/列alpha在48px达71/255、64px达30/255，尖端碰边；其它少量alpha3为重采样尾迹，不能统称严重裁切。请保留符号语义，稍缩有效图形并在最终48/64尺寸预留至少2px全透明边框；补24px缩图，确认尖端不被滤波/图集边界截掉。不是要求增大HUD占屏或重画26种图标。识别、意图和设备状态保持独立：收炮不自动等于失能，撤退不自动等于中立，失能不自动等于安全；用运行时确认状态控制，键仍null。损伤破口与可维修状态分开，不靠修理后凭空长回断鳍说明设备恢复。

**WORLD01概念评审**：10项SHA、实际11文件通过，两个CPU板已实看；工业区高密度竖向、殖民地稀疏低矮、勘探前沿留空的方向可作储备；未知异常保持数据/仪器层，不新增外星建筑或叙事答案。色彩依赖已核，规划原文哈希相同；ArtRequests是滚动文档，交付时旧哈希不等于包损坏，下一版补所依据的任务ID/片段版本即可。

远景改善建议：现有`silhouetteDistinctness`实际上是整幅RGB平均差，数值复现一致，但不是纯剪影可辨识证明。例如起始/殖民地0.176中，顶部30%天空为主区域贡献约31.7%的差值；不要把0.176当识别阈值。保留彩色板，另外给同背景、同景别的黑白主形64/32px对照或可核前景mask，指标分别命名“整幅色彩差异”和“主形差异”，不自设通过门槛。殖民地穹顶和地面同色、勘探设施缩小后主要剩橙点，可通过局部明暗/主地标体量改进，不加密零件或装饰霓虹。这是低优先级概念补证，不启动星球、城镇或场景制作。

**保留与范围**：Unreal代码MAIN183、桌面MAIN141保持，青禾39个隔离材质资产和MAIN184的402项流程证据沿用，源配方/贴图未变不重复原生测试。6032项正式文件与原保护基线相同，Unity备用和个人档未访问；本轮无引擎/GPU/OS输入/UAC，源包只读。两份概念不能直接装入游戏，阶段4/6/7尚未启动。CPU证据不替代TAA/摩尔纹/遮挡/动态闪烁的实机验收。统一证据：[MAIN186 review.json](../Automation/Evidence/ConceptReview186-20261026/review.json)。

**可直接发给Claude（按依赖顺序，只交局部补包）**：

请先读`Starship-Unreal-Lab/Docs/ArtRequests.md`的MAIN186/MAIN185和共享日志。青禾`staging-r5-tool-fix-r2`已获Codex CPU验收，四类工具问题关闭，冻结工具和r5贴图/LUT，不再重做2K。优先完成MAIN185的TRANSIT r4概念修订：读`Automation/Evidence/TransitR3-20261026/engineering-data.json`的D1–D7与`reference-membership.json`，C2优先、A2备选，修当前参考集合、坐面收口和相机证据，热区/承力/连续扫掠未知就留null。随后给GP007局部补包：保留现有轮廓/配色/候选尺度，补当前参考遮挡对照（T2本机近似−6.2°），明确“座圈投影分离”不等于炮管/量子硬件全行程无冲突，联合最新TRANSIT候选只标已查范围；给武器展开图标留2px透明边距并交24/48/64px对照，设备健康、武器收展、意图/撤退不互相推导。余力再补WORLD01同背景黑白64/32px主形对照，保留彩色板，把RGB差异与剪影区分分开，未知异常仍只做仪器数据层。不得自定武器数值、挂点、碰撞、正式船型尺寸或新增玩法阶段。每包用新目录保留旧交付，给README、可编辑源、明确局部diff、机器数据、实际CPU验证与未验证项、manifest/FILELIST/SHA256SUMS及精确依赖；持续记录开发日志和返修改进建议。只交资源给Codex验收，不覆盖Unreal/Unity/桌面/存档，不改碰撞门梯和玩法，后台CPU无窗口。

## MAIN-185：006D r6工具复测、TRANSIT r3工程基准与返修（2026-10-26）

**收尾新交付，优先看本段**：38a7fdb随后交`staging-r5-tool-fix`（清单SHA `8eceeafda552a3e51857c52c27289e9a502a16fbae1ae0541994868d47609e6e`，11项/实际12文件），已逐项复核及独立复测。下方r6无窗口缺项现已关闭：驱动器显式shell=False/CREATE_NO_WINDOW，测试脚本也有CREATE_NO_WINDOW（shell默认为False，可补显式值但不是新启动故障）。独立childExitCode/driverExitCode、child_start_failed与坏JSON已改好，不要求重复修。

最新作者14个64px用例13过1失败；额外8例4过4失败。原空/非法processPeak和out-is-file三个缺口仍在。**新增必须修**：memoryGate实测子进程返回3221225477（0xC0000005），无stderr；驱动器报告driverExitCode=3221225477，但外部收到4294967295，exceptionReason为空。同条件低限额不保证总是Python MemoryError/退出1，不应改测试强行容忍不一致。Codex又用`ExitProcess(0xC0000005)`正常退出的合成子进程复现相同错误码问题，没有做第二次内存崩溃。请原样保留原始32位child状态/hex，对驱动器定义有界、稳定的失败码（如1），报告driverExitCode必须等于外层实收；无stderr也写“子进程异常退出，原始状态0x...”而非null，不能无依据说成某种内存异常。作者test_batch_failstop当前显示FAIL却返回0，也必须按总结果返回非零。保留新失败原始证据，不重跑2K。最新证据[tool-fix-review](../Automation/Evidence/TransitR3-20261026/tool-fix-review.json)，作者复测`tool-fix-02a6cdce`，新增定向复测`tool-fix-d5a0817d`。

**最终可发给Claude的工具补充（覆盖下方旧r6指令对应部分）**：请以38a7fdb的staging-r5-tool-fix为基线，仅修MAIN185剩余四类：processPeak必需数值字段验证；输出路径为文件/预检异常结构化拒绝；原始Windows child状态与稳定driver返回码区分且报告等于实收、空stderr有原因；测试总结果失败必须返回非零。保留已修无窗口、启动失败分类、哨兵停止、内存cap和原r5资产。用小合成用例覆盖，native status用正常ExitProcess模拟、不要故意制造访问违例；真实低内存测试不能写死唯一child码。与下方TRANSIT r4概念修订各交独立补包、完整清单依赖和失败记录，不覆盖任何旧源/工程/存档。

证据：[结论](../Automation/Evidence/TransitR3-20261026/review.json)、[工具用例](../Automation/Evidence/TransitR3-20261026/tool-review.json)、[D1–D7/相机/机构契约](../Automation/Evidence/TransitR3-20261026/engineering-data.json)、[逐对象身份](../Automation/Evidence/TransitR3-20261026/reference-membership.json)。正式运行MAIN183、桌面MAIN141保持。本轮只有CPU源码/参考网格复核，未运行引擎或安装美术。MAIN184的r5原生和完整流程验收继续有效，不因工具补丁重复导入；GPU摩尔纹/动态闪烁仍待验。

**青禾r6**：9项SHA记录（加清单10文件）及r1–r5依赖通过。作者8个128px用例独立重跑通过，损坏stats JSON原缺口关闭，子进程0与驱动器4能分别保留。额外7例中4过、3需补：

- `empty-peak`的`processPeak={}`、`bad-peak`的峰值为字符串均被当成功，后续步骤实际启动。须校验生成器写出的必需峰值是有限、非负数，拒绝bool，不能过滤非法值后得到空表还通过。这是统计证据校验遗漏，不代表真实生成器的内存限额失效。

- `out-is-file`输出路径已是普通文件，`os.makedirs`在保护外退出1，没有批次记录。应启动前拒绝并写结构化失败、保留原文件；目录预检异常同理。报告路径本身不可写时须明确stderr与退出码，不能承诺磁盘不可写仍保证落盘。

- 驱动器和测试脚本的`subprocess.Popen/run`仍未显式传`creationflags=CREATE_NO_WINDOW`、`shell=False`。本次由Codex夹具在每层Python注入无窗口策略后运行，不能算交付脚本自己已满足。保留内存cap/MemoryError及原失败停止逻辑，不生成2K、不改r5材质。

**TRANSIT r3**：C2尾部收纳保持优先概念候选，A2备选，腹部B/A1/C1仍不推荐。20项SHA记录（加清单21文件）及冻结依赖通过；已看compare/sections/local-form/visibility四板。独立三角形—盒SAT检查C2/A2/A2f在所查参考表面中无相交；旧C1还会碰到ServiceMesh与ContinuousPressureLiner。零表面相交不等于实际碰撞、实体包含、热防护或安装强度通过，不能开始正式建模/特效。

**最小返修**：

1. `transit_r3_clearance.py`的REF写`01 Reference - current ship`，实际集合带` (do not export)`，漏入1170对象；01c的191个走廊对象也未纳入。按明确集合身份/逐对象清单选择并断言数量，01c是否纳入按用途注明，禁止静默空集。Codex已另查完整参考并集，C2仍未发现表面相交，不要求重做C2造型。

2. 当前导入/运行绑定中没有n01763背脊板、n01815–n01825及n01828–n01831旧装甲；n01826/n01827座舱内侧/封边、n01894天线仍存在。旧甲壳不能用作当前安装面，n01763不能当当前检修口。逐对象身份清单已交，身份匹配不代表参考网格与当前原生网格逐字节相同。

3. A2脚印内当前匹配参考面经精确裁剪最高z=3.750m，r3舱底3.945m，相差0.195m，不是离当前壳面2cm。若仍用2cm候选余量，底为3.770m；0.45m高的A2顶为4.220m，比现有4.11286m高约0.10714m；A2f可用高度约0.34286m。重核坐面和收口，不冻结尺寸或改船迁就；2cm不应画成永久悬空，固定结构待核。

4. “C2不改变轮廓”改为“不扩大本参考总长/最高点，但改变尾部局部剪影”；“与着陆无关”改为“高于当前地面参考，机构/进近仍待验”。采样点0不得标成精确无相交。炮塔枢轴距离<炮管长只能提示风险，不能当完整射界通过或失败；GP007仍是未冻结概念。

5. 按实际源码相机补少量CPU透视参考：驾驶眼点UE厘米(725,0,187)，默认朝+X，FOV属性76°、聚焦42°；默认外部眼点约(2255.956,-1824.305,1192.050)，看向(0,0,100)，FOV属性52°、距离2200–16000cm，22cm球扫掠可缩短距离。默认是斜前视角，不是“后上方追尾”。说明宽高比及FOV解释，用深度缓冲/射线；平均三角形深度画家排序百分比不能充当准确可见率，不改工程相机。

**D1–D7边界**：详见数据JSON的`codexReplies`。沿用已过运行日志，起落架放下/舷梯收起整船z为−163.5..411.286cm，地表坪面规则得到−165.5cm。三站源碰撞地面约−163.5cm，当前船体平面投影内最低顶梁约2140cm，局部静态净高约23.035m，地板96×48m；不是全门洞/任意姿态许可。机构源契约已给出，连续扫掠/降下货梯最低点未在本轮重新测量。工程尚无主推进热区/尾流、挂载承力/检修口语义契约，D5/D7保持null/待验证；喷口间距2.44m不等于热安全。

**可直接发给Claude**：

请先读ArtRequests MAIN185、共享日志，以及`Starship-Unreal-Lab/Automation/Evidence/TransitR3-20261026/engineering-data.json`的`codexReplies`和`reference-membership.json`。按顺序交两个局部补包：①青禾只修r6工具：空/非法processPeak须拒绝并停止；输出路径为文件和目录预检异常须启动前留下结构化报告、保留已有文件；驱动器和测试脚本自身显式shell=False/CREATE_NO_WINDOW。保留child/driver返回码、后续notStarted无PID，128px或更小合成用例复测，不生成2K、不改r5贴图/LUT/材质。报告路径不可写时如实stderr失败，不承诺任何情况必落盘。②TRANSIT只修r4概念：C2优先/A2备选，不正式建模。修集合名称并断言成员数量，停用旧甲壳不再作当前基准；重算A2/A2f坐面、连接收口，修“不改轮廓/与着陆无关/采样0等于无相交/枢轴距离等于射界结论”的过度表述。按给定相机补默认外部、驾驶和正后少量CPU透视/深度遮挡图，旧正交板保留，别重画整套。D1/D2/D4动态验证未新增、D5热区和D7承力检修待工程数据，不补造数值；阶段6运行时键为null、MAIN183契约不变。独立新目录交README、机器数据、可编辑源、失败/修复证据、manifest/FILELIST/SHA256SUMS及精确依赖；冻结旧006D/TRANSIT/GP007源包，不覆盖Unreal、Unity、桌面、存档、碰撞、门梯或玩法。CPU后台无窗口，持续写共享日志和返修改进建议，先交Codex验收。

## MAIN-184：青禾r5验收与定向工具补修（2026-10-26，材质CPU隔离通过，GPU待验）

**最终结果**：源211项、原生导入166项、保存重开127项、完整游戏8份报告402项通过；B候选已接入独立完整游戏副本并保留39资产，正式Content/运行模块/桌面未安装。像素尺度淡出和显式梯度已通过SM6离线编译，不能等同GPU无摩尔纹或无闪烁。八个样板显示件确实挂载且与原碰撞分离，原96940顶点权重/几何及79个Qinghe180资产保持。详见[MAIN184验收证据](../Automation/Evidence/QingheR5-20261026/review.json)。下面的工具报告补修仍有效，属于独立小修，不退回整套材质。

本轮只接青禾r5的B材质候选，不改地形/权重/碰撞，不重做其它美术。清单fc74533c…99b0已独立核完整哈希，82项SHA记录/加清单自身83个文件。24帧机位、曝光、灯光参数相同，已实看三张对照板和两张512检查板。B改善600m/2km规则田块及整片同向；200m和步行斜视仍有残余细行，不能标为GPU摩尔纹已解决。Codex在隔离UE图实现距离与像素尺度联合淡出、跨田块连续局部梯度采样及旋转法线，不改Claude配方或原贴图；6块样板坐标有效域和梯度数值已通过，真实时序/画面/性能仍待GPU。

**已关闭工具问题**：八层128px成功；真实内存失败/限额应用失败/退出0但缺输出或缺stats/capApplied=false/旧目录拒绝均及时停止，不再启动下一层。两个LUT重新生成与交付逐字节一致。首轮FieldParcel名称误写属于Codex测试夹具，已修，不要求Claude返工。

**待补修（Claude，工具局部，不阻塞现成交付的材质隔离导入）**：子进程退出0但stats内容为`{broken`时，驱动器因JSONDecodeError退出1，后续层确未启动，然而没有batch record，缺少failed/notStarted/子进程退出码证据。复现见`Automation/Evidence/QingheR5-20261026/source-221732-610463cd/malformed-stats.log`。请把统计解析/必需字段验证纳入统一失败出口：保留子进程实际退出码，另给驱动器验证失败码和异常原因，后续明确notStarted无PID，输出清单记录已产生文件；不要把未知异常记为成功。子进程启动失败同样应有失败记录。原驱动器没有显式无窗口参数，本轮由Codex外围启动包装器注入CREATE_NO_WINDOW，未改作者源；交付工具自身应明确shell=False/CREATE_NO_WINDOW，不能依赖启动它的父窗口状态。

**Codex适配问题**：首轮新UE图把float4田块结果直接接float2 UV，SM6拒绝编译；已显式提取XY，原失败报告保留。不是Claude的源贴图或HLSL公式错误，不要求重导出。

**本轮可直接发送给Claude**：

请先读本节MAIN184和共享日志。青禾006D r5的B方向保留，r5所有贴图、LUT、配方、模型与源包冻结，不重做田块、法线或整套预览。Codex已接距离+像素尺度淡出及边界显式梯度，GPU未验，不据CPU图宣布闪烁消失。仅补顺序生成工具异常证据：退出0但stats为损坏JSON、缺必要memory字段，以及子进程无法启动时，都应写完整批次失败报告；保留childExitCode/异常原因/独立driverExitCode，所有后续步骤notStarted无PID，不能继续跑。维持原内存限额、禁止正式流程allow-uncapped，明确无窗口shell=False/CREATE_NO_WINDOW。用128px或更小合成夹具复现成功、原已通过失败类型与新增异常，核后续哨兵未执行和返回码；不要重生成2K资产或删除旧输出。独立交staging-r5-tool-fix，只含工具补丁、测试和说明及manifest/FILELIST/SHA256SUMS/原r5完整依赖哈希。保留失败证据、返修改进建议，持续记共享日志，不覆盖Unreal/Unity/桌面或存档。

TRANSIT-01 r3（c500581，SHA256SUMS 2b62033beb7dfbe4a52c98fc6913affd29efa91fa6e119658dc261df3e9a96ae）期间已收：20项哈希及实际集合匹配，仅收件核验，尚未工程评审。C2推荐/A2候选、腹部不推荐均保持概念，D1–D7交Codex后续核定；不启动阶段6、不做正式硬件/VFX、不冻结挂点或玩法数值。

## MAIN-183：量子航行表现只读接口（2026-10-26，CPU验收通过、开发工程已安装）

Codex 已实现 `FWayfarerGameplay::TransitPresentation()` 和独立 `FCursor`，接口只读取既有航程，不接VFX、不修改美术、不加存档字段。48项专项/7次独立档重开及完整流程共555项通过；没有GPU、特效或桌面更新。读取接口和消费事件不会写存档、重抽风险或移动飞船。保存失败通过原Writer返回失败注入，未模拟断电/磁盘满。[精确字段与事件契约](../Automation/Evidence/TransitPresentation-20261026/presentation-contract.json)。MAIN182的概念返修要求仍有效。

**给Claude的接口补充**：请保留正在进行的青禾r5返修，不改Runtime代码或Unreal正式工程。完成后沿用TRANSIT-01 r1/r2概念，把量子表现映射到MAIN183契约：`Phase`来自导航，`PhaseProgress`取现有阶段时长；`ShowQuantum`仅允许量子阶段的整船/驾驶视角，步行关闭，暂停时`Animate=false`冻结。读档/恢复/重新入座/C接管只恢复持续表现，不重播入场；仅真实`Interrupted`允许一次中断。保存失败和只读保护优先关闭效果，不能装成正常退出。`Epoch/Sequence/FCursor`由Codex接入，Claude不得持久化事件或控制船位/时间。不要用“manual”直接触发爆闪。

请在**独立概念交付目录**补一张状态对照表与必要局部过渡帧/时间曲线，标出无特效、冻结、持续、一次性四类；HUD使用当前左右及底部布局，保护区注明未来由实际Slate/DPI计算，禁止硬编码整屏染色。保留冷青量子与暖色未来航道区别，阶段6所有runtimePhase仍null。现阶段只交CPU概念与可编辑源，不制作/安装特效或跃迁核心正式网格。交付manifest、FILELIST、SHA256SUMS、全部依赖完整哈希、修改/未改范围、已验/未验和返修改进建议，持续写共享日志。青禾r5若完成，先同步实际绝对路径与清单，别重复制作；所有包保留上一版，交Codex验收再安装。

## MAIN-182：量子／航道跃迁概念r1评审与接入要求（2026-10-26）

**已检查**：41a6464的ART-FUT-TRANSIT-01-concept/staging。25项哈希/24项FILELIST、10张帧/4张总板及NAV依赖、当前8个量子阶段键与源船体身份通过，共28项源检查；4板已目视。保留“冷青径向星流／暖琥珀紫纵深折叠”的区分。没有材质/粒子/网格，不批准直接接工程；未来阶段6仍只作储备。详见[复核结果](../Automation/Evidence/TransitConcept-20261026/review.json)和[工程接入契约](../Automation/Evidence/TransitConcept-20261026/presentation-contract.json)。

**需要修正的接口与证据**：

1. **HUD遮挡**：当前状态在左上、操作页在右侧，底部还有提示与快捷键，不是分镜中下方小字框。中央安全椭圆单独不能保护这些区域。请用MAIN173已有`stellar-10-03.png`/`stellar-11-04.png`作真实布局参考，补驾驶HUD、详情/操作展开的局部概念；坐标明确仅是参考。Codex未来用Slate实际矩形/DPI生成遮罩，舱内仪表、窗框和步行视角不能被全屏染色。无需重画已成立的全部分镜。

2. **状态事件**：manual也可来自普通手动航行；C在零偏移时直接回原阶段，只有偏移才出现rejoin。保存失败优先显示保存暂停，不能冒充正常量子中断。读档进入巡航不重放充能，读档manual不重播中断；暂停冻结权威进度，离座自动航行保持但关闭舱内叠加。单次中断只由同会话真实charge/cruise/exit→manual的用户事件触发。工程契约列9例，由Codex负责接代码；Claude只补状态图/说明。

3. **机器字段**：J5的`runtimePhase: orbital_arrive (existing)`不是合法键；阶段6所有`runtimePhase`保持null，另用`reusesPresentation: nav_approach`和说明表示视觉可复用，不伪造未来运行接口。

4. **亮度/中央空间**：明确线性附加亮度、相对增量、曝光及测量区域，不能把绘制gain直接叫“整屏≤15%/25%”。静态帧不能证明闪烁频率或渐隐时间。补基础层/装饰效果层/保护遮罩及参数化时间曲线；低强度/关闭仅是候选。J1/J2中央入口光圈是世界目标还是全屏装饰必须分开：后者不得侵入安全区，前者须保留目的地标记可读。≤3Hz本身不代表观感/舒适性已验。

5. **硬件边界**：交付坐标相对全船AABB给出背脊+0.848m、腹部下伸0.555m、尾部延伸1.200m；“腹部减少约0.9m离地净空”缺局部截面/起落架姿态依据。区分全局外形、局部壳面、实际离地净空；没有数据就写待核。不要据概念定挂点、改起落架/内饰，也不要写“对内舱影响最小”已证实。

6. **交付**：现有概念文件清单完整；r2增加manifest/schema、精确两包NAV依赖全SHA和concept-only标记，保持r1原字节。所有图/时序均标CPU概念，非Unreal/GPU实测。

**可直接发送给Claude**：

请先读本文件MAIN182、共享日志和`Automation/Evidence/TransitConcept-20261026/presentation-contract.json`，沿用已交TRANSIT-01 r1，独立交概念r2。保留冷青径向量子／暖色纵深航道方向，先修6项接口：真实左右HUD及底部动态保护区；9类恢复/接管/暂停/保存保护状态；阶段6 runtimePhase=null；亮度统计口径、无文字效果分层与时间曲线；腹部候选净空的明确参考基准；manifest及完整依赖哈希。用既有MAIN173截图核布局，别把旧截图当新实机；只补必要局部图和文档，不重画整套。不改当前玩法、导航状态、碰撞、内饰、门梯、存档或源工程；不制作VFX/材质/跃迁核心正式网格，不冻结阶段6位置/4U/功率。后台CPU、逐张处理，无GPU/窗口。保留r1源交付，独立staging-r2交可编辑源、清单/哈希、变更/未变、已验/未验和返修改进建议，持续记共享日志，先交Codex验收。

若006D r5已经完成，先在共享日志写出**完整绝对交付目录、提交号、SHA256SUMS完整哈希**，确认不是006D r4或TRANSIT-01概念包；同步交付即可，不重复制作。现有约定目录尚未找到r5，MAIN181验收不自动延续至未收到的版本。

## MAIN-181：青禾材质样板反馈与下一轮提示词（2026-10-26，CPU隔离通过）

**收件与结果**：r1/r2/r3/r4 已完整接收，最新提交4470ab7；83项源检查、原生导入159项、重开122项及8份完整游戏报告共402项通过。20张贴图、6块地形分层及G1/W1参数/槽位、SM6离线编译已验证，37资产保留隔离候选。详见[本轮证据](../Automation/Evidence/QingheMaterial-20261026/review.json)。未使用GPU、未正式安装，不更新桌面。

**已关闭/由Codex处理**：r3港区坐标/法线说明与源探针已交；r4水面2张法线、米制光学系数与同条件CPU对照已交；r4生成器默认内存门禁失败即停代码已补。旧UE导入忽略顶点色导致全白，由Codex在独立显示副本恢复，96,940原生顶点误差≤1/255；不要求Claude重涂/重导地形。原79资产、原接触网格与碰撞保持。完整运行已明确核验8个新显示件确实挂载；早期旧DLL的流程报告不计入本版验收，原始失败和更正保留。

**返修与改进**：

- 工具返修：r2顺序驱动器仍只记录非零退出后继续下一层；r4只修单张生成器，需补整批失败即停及小尺寸负例。

- 美术改进：约200m斜视田垄出现摩尔纹，600m田块规律重复、作物行方向统一。只做独立材质变体，保留配色/几何/权重/碰撞；距离衰减仅是待比较候选。

- G1不透明深绿灰温室和W1绿灰河面方向保留；G2缺内景发白不选。Blender W1替代预览不等于UE单层水实机，GPU闪烁、反射、透明/水深观感和性能仍待验。

- 2km样板新旧材质边界不是几何裂缝。全港铺设前另由Codex恢复其余30块地形权重，不扩大本轮6块范围。

**可直接发送给Claude（r5）**：

请先读 Starship-Unreal-Lab/Docs/ArtRequests.md 的 MAIN-181、Starship-Interior/docs/并行开发.md 最新结果，以及 ART-GP-006D 的 r1–r4 README。r3 坐标说明、顶点色探针、r4 水面法线和 G1/W1 参数已收到；6 块地形、温室 G1 与河面 W1 已在 Codex 的 Unreal 隔离副本完成 CPU 验收。不要重新提交这些已关闭项，也不要重做五个风机、地形几何、法线、顶点权重或碰撞；UE 旧导入丢失顶点权重由 Codex 负责修复。

下一轮独立交 006D r5，优先做两件事：

1. 修顺序生成驱动器：任一子进程非零退出或内存门禁失败，立即结束整个批次，保留错误码，不启动下一层。r4 生成器的默认限额失败即停已通过代码复核，不要退回旧版或在正式流程加 --allow-uncapped。用小尺寸合成成功/失败案例证明后续任务确实没有启动，记录峰值与输出清单，不重跑未变化的全部 2K 贴图。

2. 做一个材质抗重复/抗走样对照：处理约 200m 斜视田垄摩尔纹、600m 矩形田块规律重复和作物行方向过于统一。保持当前岩层、土壤、橄榄色农业配色。可把 60–200m 田垄对比度平滑衰减到层平均值作为候选，提供明确单位/公式；远处保留田块结构，避免高反差噪点或简单模糊一切。保留 R岩石/G耕地/B湿地权重、混合端点、港区局部坐标及法线约定，不加位移/WPO，不改地形、建筑、河岸、碰撞、门梯、玩法或存档。仅覆盖 6 块样板，不铺满全港。

先用 512px、逐层 CPU 方案核风格与内存，再决定是否生成必要的 2K 新版。用完全相同机位、曝光和灯光交旧版/新版：近景、步行、120m、200m斜视、600m俯视、2km进近；同时提供裁切细节与参数表。标明新旧样板交界不是几何裂缝；CPU图不能写成 Unreal GPU/闪烁通过。保留 G1 不透明深绿灰玻璃和 W1 绿灰水面方向，不选缺内景发白的 G2；本轮不新增内景或修改已验源模型。

在新的 staging-r5 交可编辑源、配方、manifest、FILELIST、SHA256SUMS、精确依赖哈希、变更/未变清单、失败记录、已验/待验项及返修改进建议；冻结 r1–r4 和源交付原字节。不直接覆盖 Unreal、Unity 或桌面，不启动 GPU、不弹窗、不停止其他程序。持续记录共享开发日志，先交资源，由 Codex 验收接入。

## MAIN-180 后续 Claude 指令：青禾地形材质样板（2026-10-26）

当前近区r2/远区r1冻结，由Codex做原生及完整游戏隔离验收；不得覆盖其中模型、法线、碰撞、布局和清单。新工作独立staging，先小样，不批量铺满。

**当前验收边界**：434项源检查、原生导入499项、重开420项，以及最终完整游戏隔离393项均通过。五个风机碰撞疑点已关闭：检查器漏Element→Body坐标变换，修正后最大射线误差约0.003114mm，源几何/代理不需返修；不是点顺序问题。旧模式与新公里级地形重叠由Codex的场景启用规则解决，不要求挪模型、裁地形或缩碰撞。正式Content和桌面未安装本包，未用GPU；材质/玻璃/河面/远景闪烁仍待视觉验收。结果见[完整隔离报告](../Automation/Evidence/QingheIntegration-20261026/review.json)。

**本轮可直接发送的Claude续作指令**：先读本文件与共享日志MAIN180最终结果，沿用已经开始的青禾材质任务，不另开平行版本。五风机已通过原生和完整流程验证，本次无需重导出FBX、修改塔位、凸包、地形边界或法线；保留近区r2/远区r1原字节和依赖哈希。继续交岩石/耕地/湿地材质小样，沿用R/G/B顶点色契约，写明混合方式、物理平铺米数、色彩空间、法线约定和通道；玻璃/河面先交参数与小样。先512px核风格再逐张/分块2K，记录峰值内存，后台CPU运行、不弹窗。补同光照同曝光的近景/步行/进近对照；如有接缝只先记录准确位置和证据，不擅自改冻结几何。独立staging交可编辑源、manifest、FILELIST、SHA256SUMS、已检/未检、失败记录和返修改进建议；保持工业农业港风格，不改玩法、碰撞、门梯、存档，不覆盖Unreal/Unity/桌面。持续记开发日志，等Codex验收整合；不把CPU预览写成Unreal GPU通过。

可直接交给Claude：

请先读本文件、总体策划，以及共享日志最新MAIN179/180。先查现有资源索引，复用许可明确贴图；缺少再制作并记录来源许可，不带入商业游戏提取资产。准备青禾地形材质样板：R岩石/G耕地/B湿地沿用现有顶点色契约，明确权重混合及不足时底色，不改顶点色或地形几何。每类提供基础色、粗糙度、法线候选配方；先用2K并写明实际平铺米数、色彩空间、法线方向和通道。禁止位移改变地形轮廓。保持当前工业农业港风格，避免大片纯色、明显平铺和发白发灰。

提供同光照同曝光的近景、步行距离、进近距离CPU对比，检查重复纹理与远距离噪点，明确不是Unreal实机验收。另整理温室玻璃和河面参数表（透明方式、颜色、粗糙度、建议值），不要直接改Unreal材质或新加碰撞。独立交可编辑源、manifest、FILELIST、SHA256SUMS、制作说明、失败记录、待验项与改进建议，持续记共享日志。

不改已有造型、玩法、碰撞、门梯和存档，不覆盖Unreal、Unity或桌面版。等Codex工程结果再修对应问题；不重复已通过的源法线修正。未冻结接口的新船/NPC等仍只做已批准资料，不启动正式模型。

**生成工具的资源约束**：先检查已有材质样板任务和生成进程，已在制作就沿用，不重复开工。2026-10-26实测另一个`gen_terrain_textures.py`进程私有提交内存约131GB，已影响Codex编译；仅能确认该脚本名和用量，不据此断定其具体算法。请检查全图广播、中间数组及输出缓存，先做512px样板，再按材质逐张/分块生成2K，及时释放临时数组，记录峰值内存；避免并行批量展开。若无法保持合理内存，先交参数和低分辨率小样并记录阻塞。不要停止其他程序、占用GPU或自行扩大到全套资源。

先读 `../../Starship-Interior/docs/并行开发.md` 顶部当前任务；该日志是唯一任务状态和文件占用看板。本文件仅列交付契约，不自动启动 Claude，也不代表资源已经制作或安装。

当前桌面版是 MAIN-141 Unreal Shipping `Unreal-Candidate-20261024-175314-a2b614aa`，默认 WayfarerPlay。Unity 已冻结为备用；原 Unity `Docs/ArtRequests.md` 的 ART-REQ-002 在此继续，**不要再向 Unity 写资源或复制整船**。下方保留原美术需求契约；本轮接入结论见下一段，历史截图不是当前版本。

## 交付检查与返修反馈规则（用户要求，2026-10-25）

Codex推进玩法时核对共享日志的新交付；每轮在共享日志及本文件对应任务记录**已核证据、问题位置/影响、具体改进、责任方、复验方法、接入状态**。区分阻塞返修与可选改进，确实无问题时写“本次检查范围内未发现”，不为凑项制造返工。不直接覆盖Claude的staging/源文件，不因“已交付”跳过验收；未执行的Unreal/GPU/玩家尺度检查明确待验。检查新交付不等于恢复旧定时任务或自动启动图形程序。

### ART-GP-006：星系参照、站体与港区纵深（MAIN-168；坐标/制作保留区已冻结，正式资源待交付）

**MAIN180当前状态**：近区法线r2及远区r1已交齐，源、原生导入/重开和完整游戏CPU隔离通过；GPU视觉及正式接入仍待验。本文件顶部为本轮提示词。下方MAIN178缺件记录属于历史，勿重复补交或覆盖当前冻结包。正式资源/桌面未安装。

**MAIN174 最新复验（2026-10-26，A-r4/B-r3；CPU工程检查通过，未安装）**：当前交付为 `ART-GP-006-main173-closeout/staging`（共享日志1554328），192项SHA、191项FILELIST、193实际文件含SHA本身一致。006B安装依赖正确指向同级006A-r4，旧A-r1仅作只读视觉基线，关闭此前配套清单返修。相对已复核A-r3/B-r2，35个FBX、35个OBJ及4个碰撞文件共74项逐字节不变，不要求重新导出。

独立组合检查覆盖104对部件，只发现 `SpineInner × BerthGroupC` 的6个A侧三角及 `SpineInner × DeckFrame` 的4个A侧三角预期根部相交，盒代理交叠仍为该处7对。作者13.945m精确最近距离本轮未重算，Codex报告明确只给AABB距离下界，不将它称精确净距。根部接缝观感仍待真实画面。

固定 `Run-Headless.ps1 -Task VerifyStellarCollision` 使用新ASCII宿主、普通用户令牌和NullRHI。正式A的22个+B的35个凸包均经标准BodySetup生成通过；10,944次轴向原生查询最大命中偏差0.004116cm（约0.041mm），1mm门槛未放宽。生成后的10,644三角闭合，对原机库保护区、固定朝向连续离港通道及实体包含复核无命中。计时仅代表微型查询夹具，不能代表整场景帧率；无玩家存档访问或正式玩法运行。

| 项目 | 证据、处理与责任 | 接入边界 |

| --- | --- | --- |

| 07号挂点源数据 | A-r3修正有效，A-r4同字节；原始FBX两侧方向与牌面法线相符，顶点/索引/位置保持。FBX节点是唯一权威，manifest方向为派生核对值 | 关闭源数据返修，Claude不要再转节点、改牌面或使用双面字 |

| Unreal导入轴向 | 导入位置误差约0.000472cm，但两挂点前后、上下翻转。夹具已验证仅此两挂点执行 `原生旋转 × 局部Y轴180°` 框架转换恢复FBX正面/朝上；派生方向只作拒绝错误输入的校验 | Codex负责定向导入适配，限定文件SHA/节点/位置/已知翻转特征，不改整件旋转或文字深度。目前仅夹具修复，正式Content未写入 |

| 4个概念代理未通过 | r4-concept启明 `ring__s01/s02/s15`、矿场 `headframe_2_head__01` 命中偏差约1.014/1.513/4.563/1.115mm。全部181个合计177过线，不能说全通过；4个均不在正式A/B包 | Codex后续工程问题，暂不安装，不要求Claude改可见轮廓。直接保留三角面构造的实验产生错误Phi距离，已否决、移出最终工具，失败留证 |

| 待验 | 候选场景材质/文字绑定、全船转动/门梯全行程、原机库真实遮挡、720p进近/侧后/门口可读性、GPU接缝/LOD | CPU通过不等于正式安装/发布 |

证据：[独立验收](../Automation/Evidence/NativeCollision-20261026/review.json)、[原始FBX](../Automation/Evidence/NativeCollision-20261026/socket-source-review.json)、[组合几何](../Automation/Evidence/NativeCollision-20261026/assembly-review.json)。152运行源码、已装DLL、5867正式资源与MAIN171快照一致；桌面MAIN141、Unity和个人档保持。以下MAIN173及更早反馈是历史记录，当前关闭/剩余项以上述为准。

**MAIN173 精度返修复验（2026-10-26，Claude da2340a；数据通过，未安装）**：完整包`ART-GP-006-hullfix-main171/staging`的194项SHA、193项FILELIST、128项原样引用、r4的13项替换与38项沿用逐一核对。独立检查器`Tools/Review-ExactHullRepair.py`未执行作者脚本：181个更新凸包均闭合、边反向配对、连通、Euler=2、朝向正确；以每张面的原始平面及二进制有理数回退检验所有点，无外凸点，不再使用移动平面掩盖误差。原最大0.04203m残差降至4.55e-13m计算误差；OBJ三角与点云/面索引完全一致，886盒角点与JSON一致、相对旧参数最大变化≤0.0001。未改青禾凸包，沿用原身份与既有检查。

四处r4实体60,106三角（含远望碟面按原三角顺序、4位OBJ量化误差核对），006A/006B分别25,568/20,896个非装饰三角，通过“同一凸代理包含三顶点”覆盖检查；三角面本身是凸集，因而此项强于仅查顶点/面心抽样。006A的3,432及006B的288三角按原manifest装饰包络排除，排除法不是独立的元素归属证明，安装前仍需原生网格/碰撞逐件对应。保留区、固定朝向连续离港扫掠和包含检查无命中，原r3五盒负例仍检出。35个FBX及全部LOD复核OBJ与原包逐字节相同，因此沿用MAIN172模型/槽/轴心证据，不重复导出。证据：[独立CPU报告](../Automation/Evidence/ExactHullRepair-20261026/exact-hull-review.json)。

| 等级 / 位置 | 实证、影响与最小改进 | 责任与复验 / 当前状态 |

| --- | --- | --- |

| 关闭：精确凸包数据 | face/point/proxy一致性已修好，不要求为此再次修改可见轮廓。返修原因是旧凸包面构造，不应简单归咎于四位舍入 | Codex独立数据复核通过；不能扩大为Chaos已生成一致或动态碰撞已通过 |

| P1接入前：006A Berth07Marker 两个Socket | r2沿用相同FBX和同一份正反facing声明，MAIN172同父节点、相同旋转问题仍未处理。请选一个明确权威来源：修正FBX两个朝向并回读，或声明FBX只供位置、朝向仅由manifest驱动，并提供对应工程方向约定/正反对照。不改牌面或靠双面字补救 | Claude补完整新版本清单/说明；Codex安装时用该唯一朝向来源核正反可读和深度遮挡。当前挂面未装 |

| P1组合清单：006B-r2 companionSlices | 当前仍写006A-r1旧manifest SHA；旧可见几何确实相同，所以并非模型损坏。但新包不能据此证明与006A-r2的碰撞组合。请将本轮配套依赖指向同级006A-r2正确路径/ID/SHA，或明确拆成“旧版只读视觉基线”与“安装所需新版碰撞依赖” | Claude只补交付元数据与基于新A+B的组合证据，不需重做FBX；Codex复核组合净空后才安装 |

| 工程门槛：精细凸包烹制/查询 | haven最薄三角高约0.255mm，数据层合法；引擎烹制可能简化，不能只凭数据精度判断最终碰撞。需要在独立夹具逐凸包对照点云、边界命中与查询成本，并验证旋转/门梯扫掠 | Codex负责；仅在实际烹制出错或性能不合格时再要求Claude按保留区精简。当前不要求无依据重做，未进行原生引擎检查 |

| 可选美术/工程观察，非本包返修 | 新导航14张实际客户端截图中，新HUD文字/引导/快捷键可读、未见裁切或重叠；现有驾驶舱仪表在固定机位下占画面下部较多，远望机库船壳偏亮。此图未装006新站体，不能归因于本包 | 记作后续驾驶机位/仪表与照明评估，先定可读区域再交Claude；不借本轮精度验收改其美术。仍无真人驾驶手感验证 |

**MAIN172 补充初检（2026-10-26，Claude 528afd5；未安装）**：006B启明脊梁/居住环80项完整交付已核SHA，引用006A的manifest一致。独立读取006A/006B共35个二进制FBX，核单位/变换、轴心、槽顺序、材质索引、UV/法线存在性、OBJ顶点与三角拓扑；最大顶点误差约0.000014884m，拓扑在容差匹配后全部一致，初次小数桶比较的18项不一致是舍入分桶现象，未据此误报资产拓扑错误。LOD0/LOD1组合及跨批次的X/Y/Z轴向共面正面积检查均0对（>1mm²，1e-6m同面容差）；原保护区与固定朝向离港扫掠通过，006B为13件/21LOD网格、75代理。不包含斜面/近共面GPU闪烁、精确凸包、旋转/机构和引擎安装验收。[完整CPU证据](../Automation/Evidence/NavigationAcceptance-20261026/haven-slices-review.json)。

**追加到同一轮精度返修**：

- 新006B仍使用同类凸包数据，`RingArc_Far__ring_tube__s01`、`s30`、`RingArc_Bottom__ring_tube__s22`、`RingArc_Top__ring_tube__s09`等的支持平面残差约0.021582m。请连同r4居住环一起查源精度/凸包面一致性；保留现有造型和各扇区碰撞意图。支持平面诊断不是实际穿模证明，也不能直接称精确凸包通过。

- 006A `SM_AGP006_Haven_Berth07Marker_LOD0.fbx`内两个`SOCKET_Berth07Board_PosY/NegY`同属一个父网格，局部旋转均未设置（默认0），但manifest要求朝向分别UE +X/-X。位置已按单位读取，问题在朝向约定：请让FBX导入后的两侧挂点朝向与manifest一致，或明确声明挂点只提供位置、由工程统一按manifest建立朝向；交付正反两侧法线/变换证据。Codex未采用默认socket朝向、未安装新标牌，避免重演反向文字问题。不要通过双面文字掩盖朝向错误。

- 006B抬高脊梁根部以避让006A修船架是作者声明的局部方案调整；当前检查不等于已独立确认13.97m完整接缝净空或造型审定。补交与006A全组合的相交/连接关系证据，保留两批轴心及原机库、门梯、装卸空间。

**MAIN171新交付复核（2026-10-26，Claude b756035）**：开工时r4尚未交齐；本轮期间收到完整r4和ART-GP-006A-haven，已按新包重新审查。51项返修、64项启明分件、105项旧r3哈希一致，rev2契约和7项运行源码一致。Codex自己的CPU脚本复现r3原5盒侵入，再查r4五处679个建议代理与完整地形：保留区/原固定朝向连续离港扫掠均无命中，逐件角色/关联完整，实体顶点、面心、边中点抽样无漏覆盖。**下方5盒返修和原逐件意图缺项，在本轮静态/固定朝向检查范围内关闭；不是引擎碰撞或安装放行。** 地形拆块与各自可见三角引用对应，未用限高或隐形墙替代。

启明近区8件、14个LOD网格、LOD0 20,762三角和462代理的清单、轴心、材质槽关联、OBJ范围/退化面、保留区与固定朝向扫掠初检通过；保持NoCollision渲染件和独立碰撞建议，尚未导入。独立FBX回读、共面检查、逐构件精细覆盖、实际引擎的旋转/门梯扫掠及GPU/LOD切换仍待验，不拿作者报告代替实机。证据：[MAIN171 CPU检查](../Automation/Evidence/ApproachFeedback-20261026/stellar-repair-review.json)。没有改动Claude源文件。

**本轮返修改进建议**：

- r4居住环部分`ring__s*`的代理三角面，与声明points构成的支持半空间存在数值残差，最大约0.04203m；4位小数输出/细长面可能放大法线误差，尚不能据此断言实际凸包穿模。Claude应补充未舍入点云、凸包面索引和闭合/凸性一致性证据，避免只将面平移到最外点便宣称精确凸包。Codex导入前按点云构造真实引擎凸包并复核；本轮支持平面覆盖只是诊断，不是精确烹制凸包证明。

- 462个启明碰撞代理保持明确角色和原通路；安装时为静态、无Tick对象，按站点启停并测查询成本。视觉LOD切换不能换掉实体碰撞或打开旧闭门。不要为减少件数把开放桁架、门吊或环孔重新包成大盒。

- 07号空白板及挂点保留单一运行时文字来源，避免再烘数字形成重影；引擎里重点测进近、侧后、门口三种视线的遮挡和文字对比度。

- MAIN171手动进近信息复用现有HUD，不增加新图标需求；后续画面复验关注720p长数字换行、制动估算与泊位高差的区分。接口rev2、所有旧美术和原玩法保持。

**MAIN170玩法同步（2026-10-26）**：Codex增加只读手动导航读数，复用现有HUD样式，无新贴图/模型制作任务，不改变revision 2挂点、坐标或碰撞范围。交付检查时最新提交仍为9777775，未见完整返修包；下面5盒与逐件覆盖说明仍待Claude修复，先启明近区分件的优先级不变。后续港区方向锚点应能在驾驶位和船体侧后方辨识，避免仅从概念板的正面看得懂；不把HUD方向提示当实体标牌/港区纵深已经完成。

**MAIN169 r3验收与制作放行范围（2026-10-26，Claude 9777775）**：105项SHA一致，四张总板已独立阅读；按当前坐标契约revision 2检查。远望“通信桅杆＋独立服务舱”、麦穗“两种尺度温室＋居住/储运”、石脊“高台＋露天矿坑”方向保留。**可开始第一批分件制作，但这批概念和建议碰撞尚不批准安装。** [正式制作接手数据](../SourceData/StellarEnvironment168/production-handoff.json)已补齐来源轴、逐件清单、碰撞角色与天体ID，不需要继续等待最终LOD切换距离。

**本次实证**：三站新网格分别27,860 / 17,400 / 8,996三角；青禾设施2,564、石脊设施9,582，两港所交1.5km地形各271,164三角。全部对保留区的面相交为0；增加连续SAT，按整船原包络沿全部12段折线平移，网格及121个建议OBB均无命中。此为**固定朝向包络的连续平移**，没有1m采样漏过薄障碍的问题；但不包括偏航/俯仰旋转、门梯动画、原模块、新碰撞的实际引擎响应或GPU，不能称整船任意驾驶已通过。原参考点/包围球报告仍是作者证据，其地表第一段明确跳过地形；本次未跳过交付的局部地形。

**安装阻塞：5个建议碰撞盒侵入原机库保护包络。** 网格本身未侵入，不能通过移动原机库或放宽保护区来让盒通过。以下尺寸为两个包络的交叠，不等于已证明实际接触原可见面：

| 地点/盒名 | 实测侵入 | 返修方式 |

| --- | --- | --- |

| 远望 `service_trusses` | 保护区内约16.868×61.099×3.392m；交叠z=25.090…28.482m | 两条不同方向桁架分开，按支杆/适当凸包交代理；不把两条架间空隙封成大方块。 |

| 远望、麦穗 `hangar_link` | 各向原模块伸入x约0.749m（131.159…131.908m） | 按真实连接段轮廓收紧/分件，去掉无依据的整组外扩；保留现有连接件与原模块位置。 |

| 远望、麦穗 `berth_sign` | 各向下伸入约0.882m（z=27.600…28.482m），且把前后两块标牌间95m长度归为一盒 | 每侧牌面和支架各自代理，避免填满两侧之间的空气；文字/辉光可明确不碰撞，实体架不可假装是文字。 |

**碰撞覆盖还不完整**：按唯一顶点到建议盒联合体的距离诊断，启明最多9.541m（例`[-34.2,42.2,-140]`）、青禾18.169m（例`[96.269,23.96,-2.12]`）、石脊1.514m（例`[144.243,-163.757,0.197]`）；不是原重复OBJ顶点计数造成。它们表示“建议盒未覆盖这些网格位置”，尚未按逐件语义确定哪些必须实体。正式包请映射每件网格→solid/surface/decoration→碰撞件；建筑、桥面、桁架和设备必须实体，字面/辉光可说明例外。**不能把扩大所有盒作为修法**，否则会增加空气墙和保护区侵入。远望/麦穗顶点全包含也不代表碰撞形状正确，尤其天线凹面和环孔。证据在 `Automation/Evidence/StellarEnvironmentR3-20261026/proxy-diagnostics.json`，不要求重做造型。

**视觉改进与保留**：远望高桅杆与侧向服务舱建立明确用途，保留；正式模型将桅杆分段、三面天线/散热片/服务舱分件，低LOD优先保轮廓与连接，不保每根细杆。麦穗大小温室与阶梯住区方向成立，保留；减少温室密集等距条带远景的重复感，区分玻璃、结构箍和太阳能板职责，不靠整桶发光。石脊鸟瞰与转向矿坑的追尾视角有明显层次；默认朝北追尾提升较小，但不要求每个方向都看到坑底。补舷梯口/服务点/坪边的人高视角，用井架或输送桥上缘作方向锚点，保持既有围栏和地坪，矿坑边坡须有真实连续地形碰撞。以上均是Blender概念评审，不能当Unreal灯光缺陷。

**正式制作现在可做的顺序**：先启明近区泊位组与维修托架的小包，之后梁/环分件、青禾地形/设施、另外三地。每包交完整可编辑源、分件FBX、同坐标三角OBJ、逐件包络/材质槽和碰撞映射；近地形要交完整可编辑几何，不能只交1.5km复核裁剪。首批LOD0足以启动工程接入准备，简化LOD可同时交但切换距离继续由Codex按屏幕占比/GPU测量；**不用等最终距离再开始建模**。后续正式安装仍要完成旋转/机构扫掠与GPU。当前只新增接手数据和CPU复核工具，没改生产代码、资源、个人档、Unity或桌面。

**MAIN168 r2复核（2026-10-26，Claude 11d2ad6；本段为最新交接）**：r2共56项SHA一致，已独立读两张r2总板。当前[机器契约](../SourceData/StellarEnvironment168/contract.json)为 **revision 2**；新版仅修正地表保留包络的下方余量，不改地图、船体、碰撞、航路或存档。r1下述评审留作历史；已由r2解决的项目不再重复返修。新资源尚未安装，r3仍在制作时不读取或修改其半成品。

| r2项目 | 验收结论与剩余事项 | 责任/复验 |

| --- | --- | --- |

| 07入口、装饰泊位 | 绿色入口焦点与关闭泊位的区分已补齐，关闭上一轮“缺少区分”项。数字仍由运行时绘制，保留原文字接口；后续安装再检查720p进近辨识与遮挡。 | Claude保留此方向；Codex接入后看实际画面。 |

| 青禾1:1剖面、追尾视角 | 已补近区真实比例与同机位前后对比，关闭“缺1:1剖面”项。空中纵深成立，但现有坪上图仍以平地/遮住河谷的台地为主；舷梯口、服务点、坪边的人高视角仍需补，不要求降低保护地坪。 | Claude用保护区外粮仓/廊道/护坡建立近中远锚点，保留2–3组大台阶而非密集等距细横条。 |

| OBJ与保留区几何 | 启明27,860三角、青禾设施2,564三角、已交1.5km内地形271,164三角，经独立三角/盒SAT对当前保留体0相交、无零面积三角；40个站体和38个设施OBB另经实体SAT，包含关系也检查，0侵入。作者全地形578,888三角不在本次OBJ范围，不能把局部结果扩为全图通过。 | Codex证据 `Automation/Evidence/StellarEnvironment-20261026/r2-geometry-contract-v2.json`；仅CPU几何，不是已安装碰撞、任意角度整船扫掠或GPU验收。 |

| 建议碰撞与完整包 | 78个OBB可作后续候选，不能据“未侵入保留区”声称覆盖所有可见实体。仍需可编辑完整青禾源、按功能/空间拆分的FBX、每件材质槽/轴心/包络/LOD及网格到碰撞代理的映射。站体仍整件Super，近地形OBJ只作复核。 | Claude在新staging交包；Codex检验薄梁/环与桥面不会有虚空阻挡、可见实体穿过或漏碰撞。原资源不覆写。 |

| 天体显示与导航建议 | 已拆为appearance/navigation两个文件；导航源码SHA与当前一致，关闭“未拆分”项。建议坐标、母行星、日食/环遮挡和光照仍为设计候选；不把routeCheck当当前航路/旧档迁移批准。 | 当前v9/rules2与20条指纹保持。外观ID按契约映射；后续独立验证视直径、遮挡、远近精度和日照，禁止直接放大局部场景坐标。 |

**Codex接口纠错，不是美术返修**：revision 1把起飞船体AABB向下也扩0.5m，下界−2.135m，误覆盖原地坪−1.655m；原地坪对照面也能检出，因此r2地形的46面命中不能认定为模型侵入。revision 2仅把下方制作余量夹到原地坪上1mm，真实整船仍完全包含（停靠底部原有约2cm间隙未动）。修正后原地坪对照与r2网格均0命中；旧契约、失败结果和改动依据保存在同一Evidence目录。不要据旧revision 1挖空原地面或改变起落架/碰撞。其余XYZ、路线门点、保护区及三维坐标全部保持。

**尚保留的改进**：启明重复泊位按2–3个功能组调整保护区外的前后层次；长梁/环拆分而非加细碎装饰。青禾完善人高视角与大尺度台阶。以上基于Blender概念图；没有将它们描述为已装Unreal的材质/光照故障。下一正式资源由Codex导入验收，不能直接覆盖工程。

**MAIN168 r1历史记录（2026-10-26；现以顶部r2复核和revision 2为准）**：当前已完成启明/青禾r1独立读图和可制作的坐标/净空接口；[机器契约](../SourceData/StellarEnvironment168/contract.json) revision 1。**当前玩法/存档坐标保持，概念方案未安装；美术按下列返修后分件交付，不直接写Unreal。** 不必继续等待局部轴/自动航道接口，但LOD性能距离、日照改位和最终实体碰撞仍需后续接入验证。

**实证与坐标纠偏**：40个交付文件SHA匹配，读了两张总板及青禾坪上、启明侧后原图。启明可编辑体块25,028三角经独立Triangle/AABB分离轴检查，对实际原机库组件包络及前后航道保留区均0相交；含“顶点均在外但面穿框”负例校验。仅证明这些三角/保留体无相交，未测封闭实体包含、门梯全行程、新碰撞或GPU。青禾交付无最终地形.blend/FBX，本轮不声称它几何通过；下一正式包补全可编辑几何。

旧模型快照source Z与当前导航Back不是同一方向。**两类当前Blender交付都使用 `UE厘米=(100*y,100*x,100*z)`；当前玩法局部米为 `(x,z,-y)`**。站体脚本“Y=Back”仅描述其旧快照，不能套到WFStellar。已用不对称原机库实测包络与作者A层逐轴对齐（误差<2cm）验证，拒绝了最初相反轴假设。因此**站体自动离场在Blender +Y，局部门点(0,300,0)；地表进近在-Y，门点(0,-300,120)**。两侧原通道继续保留；不要为了统一箭头转动整站。机器契约含五地点原点/基底、20条原航路指纹、真实船体包络及新实体禁入盒，单位和每类sourceFrame ID必须随manifest交付。原机库、地坪、服务、碰撞与门梯保持。

**方向评审：保留整体构成，局部返修后进入分件制作。** 下列视觉意见基于Claude的Blender图，不是Unreal实际材质/灯光缺陷判定。

| 对象/证据 | 判断与具体改进 | 责任及复验 |

| --- | --- | --- |

| 启明总板、侧后图 | “上下泊位群—维修托架—长梁—居住环”已建立大站尺度，保留。泊位墙目前像等深度网格柜；将30个泊位归成2–3个功能组，在保护区外调整少数组的前后层次/维修平台，留安静表面，不靠增加螺钉解决。 | Claude下一轮体块；同机位正/侧后/俯视检查，不改变07模块与航道。 |

| 启明进港近景 | 原07泊位夹在重复格子中，开放入口辨识偏弱。仅07使用明确的现有引导色/编号焦点，其他装饰泊位标注关闭或维护；无需新增可交互泊位和碰撞通道。 | Claude外观/标牌挂点，Codex以后接状态。灰度与720p进近距离可辨，不用整墙发光。 |

| 启明长梁/环 | 1km梁和560m环可保留候选尺度；现为一件Super网格，不能直接整件当近景实体导入。泊位组、维修架、梁段、环/辐条/住区分件，提供共轴LOD和简化碰撞建议。 | Claude交资源；Codex检查网格/材质数量、整船扫掠及切换。600m不是碰撞边界。 |

| 青禾空中/坪上图 | 梯田、台地、河谷与桥的方向成立，保留。坪上近景仍是大片相近明度的平地，河谷被台地挡住；不抬原地坪或拆围栏，借现有视线外缘的粮仓/管廊高度、护坡断面和少量大梯田层次，让舷梯口及服务点能读到近中远关系。 | Claude补舷梯口、服务点、坪边三个人高视角；不能仅交高空俯瞰。 |

| 青禾梯田/剖面 | 密集等距横条远看容易成条纹；采用2–3组主台阶和不同田块尺度。保留×2/×3示意，但额外补1:1剖面，并标明“地形高度相对PAD_Z=-2.12m”，避免把当前0.02m相对起伏误读成绝对地面z。 | Claude图/模型；Codex后验远近闪烁与地面/走廊净空。不要以增雾或整体提白掩盖层次。 |

**正式交付顺序**：先启明近区泊位/维修组及梁/环分件，再青禾地形与近中景设施。新staging、manifest、SHA、完整可编辑源、材质槽、各件包络/LOD/碰撞建议齐交。保留机器契约列出的原资源；青禾仅旧VistaGround/VistaHills列为后续可替换目标，必须验收后由Codex执行。现有照明参数、三处日照改位、母行星轨道/环遮挡暂不写代码或旧档；天体代理须按真实相对方向/视直径显示，恒星盘无投影。尚未冻结的LOD距离用“候选”注明，并交远近对照，不能据本次契约称GPU已通过。

用户确认需要同时解决“站点距离近/航线共面”与“站点本身像平面”。总体策划1.3第9.1A已更新。Codex处理三维坐标、量子导航、局部场景与存档；Claude处理可见结构和环境层次。**先交现有地点的结构概念与分层方案，正式网格要等Codex给出局部参考系、完整离场/进近扫掠包络和远景显示接口。** 不从候选星系坐标自行生成巨型碰撞场景，不把此任务当全行星无缝登陆或新可走楼层制作。

| 优先对象 | 改进要求 | 保留接口 |

| --- | --- | --- |

| 启明工业轨道港 | 用外部机库体块、维修/仓储模块、桁架和较远居住区说明“机库属于一座站”；从进近方向看出前后上下关系 | 原机库净空、闸门、登船/货运服务及文字位置 |

| 远望站 | 通信阵列与服务模块分开，以桁架连接，外轮廓有高度和纵深；避免只在平板上堆标牌 | 原可用港区与停靠接口 |

| 麦穗轨道合作社 | 温室、储运和居住模块形成体量差与层次，区别于青禾地表设施 | 已有合作社市场、合同与港区接口 |

| 青禾地表港 | 保留当前作业坪，在外围加地形台阶、成组温室、抬高的水/能源设施及远景地貌；高度变化有功能原因 | MAIN162的地坪、每港6个UBox、服务socket、船体/梯/货运包络 |

| 石脊矿港 | 利用开挖边坡、分级矿仓、架高运输设施和山体背景表现矿场；从坪上与空中均能辨识前中后景 | 同上，尤其起降通道和服务点视线 |

不以随机抬高整个站、增加大量细碎零件或将所有地点排在同一水平线来解决。可行走作业坪保持平整合理；先在不可进入的外围增加体块和高差，需要新增可行走空间时另交碰撞/路径方案。工业感、现有走廊/船体材质语言与清晰标识保持。

首轮交付：每地点一张含K-01和人物尺度参照的整体三维草图、一张剖面/体块层级图，以及原停靠/装卸保留区覆盖图；标出哪些是近景实体、远景模块、地形背景和天体参照。先做启明与青禾两种代表，确认接口后再扩其余地点。原型天体仅称农业天体、矿业天体，名字、半径和星系位置不作为最终美术尺寸冻结。天体远景资源须独立，注明视觉缩放与实际导航半径的区别，不承担碰撞。

正式交付继续用新staging目录，包含manifest/SHA、单位、轴心、局部方向基底、LOD与各件包络、材质槽、可编辑源和检查证据；不直接覆盖Unreal、Unity或现有源资源。不可进入外观件明确NoCollision；Codex按已冻结规则配置碰撞。需要灯光/文字时单列挂点与作用，不用发光材质涂平全场，也不让背景新字牌穿墙可见。

验收关注：从进近、停靠、站坪三类视角都具有尺度参照和层次；原门梯/装卸全行程无侵入，入口和服务点不被挡；远景不能随局部场景切换突然穿进舱内。数值/几何CPU检查和最终GPU光照、闪烁、远景过渡分别记录。**目前没有此轮新美术资源安装；量子/手动驾驶正在MAIN166候选接入，不代表视觉验收完成。**

**MAIN166补充（用户明确手动驾驶＋一键导航）**：不能只按固定自动航线设计正面。概念请补上方、侧后与俯视体块检查；导航可被手动接管，玩家会绕站和侧向接近。保持现有港区服务、门梯、装卸净空；新增可接近结构需明确近景实体边界，NoCollision远景不能在可进入范围伪装成实体墙。天体/站体代理应允许保持朝向与视差，量子中断时仍有可读参照；不要交一张只适配固定镜头的背景图。新的自动与手动包络、LOD切换距离仍等Codex冻结后正式建模。

返修检查项继续随每次交付记录：远近代理重叠、切换闪现、从侧后露底、对称补件侵入门梯、细桁架远景闪烁、明亮作业区文字对比度。以上是验收要求，不表示尚未交付的资源已经存在这些缺陷。Claude e961e8a已登记概念开工，源文件本轮保持。

**MAIN167同步说明（2026-10-26）**：006概念包78项SHA全匹配，sky-geometry引用的导航源码SHA与当前一致。Claude fb5c95f转记了三处光照、带环母行星、启明港城与两港纵深方向；本次仅核交付身份和接口，未独立评审概念图审美，未安装任何网格/新坐标。

**MAIN167实际渲染反馈**：`Automation/Evidence/ShippingAcceptance/20261026-112239-fb0dde6b/stellar-10-03.png` 显示旧固定球体仍贴近量子航程；这是旧展示绑定问题，由Codex在新星系模式停用，保留旧导航恢复，不能要求Claude修一个尚未交付的新天体模型。正式天体参照必须按系统位置/方向与视角计算视直径，远景代理只负责外观、不碰撞/投影，不能复制旧球体并固定跟船。`stellar-11-05.png`/`stellar-11-07.png` 是已装两港的真实停靠视角，可供新台地/矿坑概念核对现有地坪、围栏和作业区；仍须补高空和侧后视角。当前黑色深空与原港外轮廓是未完成的美术范围，不能把本轮14张功能截图当006已验收。

006本轮改进建议（不要求重做现有资源）：①把“天体外观/恒星照明候选”与“实际导航坐标”分开交付，恒星盘只显示、不投影；②母行星需给遮挡/日食及环面单独的近远显示约定，不能仅验证20条航路有效便认定所有手动方向可通行；③启明港城、两港台地继续补侧后/俯视和原进近、装卸覆盖图；④当前v9航路指纹含坐标，正式采用位置/法线前由Codex制定旧在途保存的兼容策略，Claude勿更新工程代码或覆盖已有地方坐标。以上是接口建议，非已证实的模型缺陷。下一轮具体返修由完整概念/正式交付及实际GPU检查决定。

**006 r1技术接收（MAIN167，Claude 8b6705b）**：`stellar-concepts-main165-r1`首轮40项SHA匹配，仍无FBX，不安装。此次只核身份、README层级/接口，不冒称独立看图或三角净空通过。下一轮改进：

- B/C的300m、600m、3km只能作为LOD候选，不能作为“玩家碰不到”的碰撞边界；180m/s下600m约3.3秒即可到达。手动可达的泊位墙、梁、环和桥/山体必须具有对应实体/明确限制，或由远代理切到同位可碰撞近体；不能靠突然出现的无说明阻挡墙补救。

- 作者“保留区0个顶点”只证明顶点未进入，仍可能有长面穿过保留区；正式交付请保留各件三角数据与变换，由Codex复核面/体积交集、整船扫掠及门梯/装卸全行程。当前不据该数值批准安装。

- 青禾×2/×3竖向剖面继续标注夸张倍率，另补1:1近区剖面供真实驾驶净空核对；不让夸张图代替可见高差验收。启明原机库、假泊位和可进入泊位要分别标明，避免玩家把装饰门当作已开放服务点。

- 保留当前README中的轴向说明；正式局部帧由Codex冻结，再映射Blender Z-up至玩法Y-up。原v9在途航路不得因为概念采用建议位置而静默重解释。

以上为Codex接口意见，不是要求Claude立即制作碰撞/修改工程，也不是已确认的模型穿模。具体造型评审、正式包络与LOD参数另行验收。

### MAIN-165 随行交付检查：外壳第四轮7f2b820（2026-10-26；仅清单/接口初核，未安装）

独立核对43项文件SHA与manifest一致，4件/22处声明、单位变换、包络和旧包manifest引用一致；README明确FBX位于exterior/fbx，材质复用、NoCollision和Import Normals有说明。源文件未改。本轮没有独立导入FBX、验证作者几何结论或GPU画面，不能把作者“共面0/机构距离>0.6m”作为Codex已验结果。证据`Automation/Evidence/StellarNavigation-20261025/art-delivery-review.json`。

返修/改进建议：有限清单检查无阻塞问题；manifest在staging根目录，但items.fbx使用相对exterior的路径，建议后续显式增加basePath或统一相对manifest路径，避免自动导入器拼错。首次审查脚本按manifest相对路径查找失败，已依据README改为exterior解析；这是路径约定歧义，不是FBX缺失。保留只做C成组细节的范围，右舷无净空而跳过的格栅不要为对称强行补上。接入前由Codex核实际法线、槽顺序、NoCollision及机构全行程；GPU再看百叶和小紧固件的近远/斜视闪烁及机库材质对比，发现实际问题后再定简化或材质调整，不能只凭几何间距宣称无闪烁。

### MAIN-164 随行交付检查：正式货签 a5857d7（2026-10-25；仅清单/接口初核，未安装）

Claude正式包`ART-GP-002-cargo-labels/staging/`的30项SHA全部匹配，MAIN163 revision1契约哈希一致；12个P2/P3×5货类+neutral格完整，UV对应像素矩形、尺寸密度和32px扩边包络无重叠，PNG头为2048²。材质声明Opaque/单面/深度测试/无投影符合接口。**本轮未独立导入FBX、未重新验证像素内容、未用GPU；作者fbx-verify和Blender预览不替代Unreal验收。** 具体证据`TransportChoices-20261025/art-delivery-review.json`，原资源未改、尚未接入。

返修/改进意见：本次清单与声明接口范围内未发现阻塞返修；Claude保持交付字节，不改原箱。接入时由Codex复核FBX法线/绕序和UV的V方向、实际字体长名截断、装卸后显示身份刷新及对象数量。L4端面P3先保持冻结的30×20cm；不因预览觉得小就直接放大，放大需另验邻箱和移动净空。32px扩边不能保证所有mip级别/斜视过滤，实际远近闪烁、遮挡和字高仍由GPU检验决定。运输机会UI沿用现有字体、图标和主题，无新增美术制作任务。

### MAIN-163：真实货箱挂点复核与正式货签制作接口（2026-10-25；CPU通过，尚未安装货签）

本节更新MAIN160的“挂面待冻结”状态。Claude `67bdb61` 的v2-real-mesh是**提案**，21项SHA全匹配；Codex没有运行作者脚本、修改原箱或把预览当正式资源。已在UE NullRHI读取100个已安装网格的真实LOD0顶点/三角，独立核10原型的40挂面及80图形/文字矩形。所有原件三角数、包络与绑定一致，80框无共面/穿插，最近背面分别1mm/2mm。0偏移负例80框全部报共面；P2上移6cm报160个交叉三角（本检查包含投影面积为0的竖侧面，与作者96的计数定义不同，不能直接当几何变化）。185装箱状态下13520次相邻箱保守包络比较无侵入，最小余量约1.80cm；2192帧实际装卸中的17263个箱父节点检查通过、位置误差0，原碰撞可见性保持。**这里只验证拟挂点和已有箱体，实体货签还不存在，GPU/清晰度/遮挡实画未验。**

机器契约：`../SourceData/CargoLabels163/contract.json`；纯代码入口`WFCargoMounts::ForCase(Case)`。单位均为UE cm，挂在**原Case父节点**下，随托盘、搬运或入库父节点移动；不能把箱底坐标直接挂到托盘或已偏移的零件轴心。`WFCargoLabels::Describe`仍是唯一内容来源，未知箱型/尺寸不生成挂点；不新增存档字段。

| 类型 | ±Y的P2中心 / 尺寸 | ±X的P3中心 / 尺寸 |

|---|---|---|

| S1：supplies/medical/trade/equipment，loose/secured共用 | `(0, ±27.1, 25.375)` / 26×9 | `(±25.1, 0, 25)` / 30×20 |

| L4：equipment，loose/secured共用 | `(0, ±55.85, 51.858)` / 26×9 | `(±25.1, 0, 51.75)` / 30×20 |

- 每箱预留4面。正式资源只需P2/P3两个共用单面四边形，局部法线+X、看者右方−Y、上+Z、中心原点、正比例；+X/+Y/−X/−Y对应yaw 0/90/180/−90°。不要在作者箱体上合并/切割网格。只有正面，不加背板或厚度，NoCollision、无投影，保留深度测试、禁止AlwaysOnTop或双面补救反向字。导入后仍要核实际三角绕序和法线。

- 图形面离原箱面1mm，另挂文字面2mm；不要烘焙偏移到FBX再重复加偏移。尺寸和空区可用于正式资源制作，**毫米偏移的GPU稳定性尚未冻结**：后续若需微调，仅Codex调外法线偏移并重验，Claude不抬箱面、不改固定带。

- P2空白文字区u[−3.4,12.65]、v[−4.15,4.15]；P3为u[−13.65,14.65]、v[−9.65,−1.85]。分区沿用v2，不烘焙中文、1U/4U或故障状态。动态图标按good.water/food/medicine/ore/parts，未知类别用中性底板；不得从箱色/Kind推货类。共享一个图集和一个图形材质，UV表需给出P2/P3与5类+neutral的完整对应，贴图边缘留mip扩边。

- 中文仍由Codex沿用已装字体绘制，图形与文字材质是两个职责，不能把“一图集一材质”误读为所有中文字也必须烘焙。实体签只显示名称和该箱Units；Ownership/品质/故障详细信息维持HUD，不挤入额外小字。

**返修/改进与责任**：

| 优先级 / 位置 | 具体处理 | 责任与复验 |

|---|---|---|

| P2 长名称 | 当前真实批次“配套管路与备件”为7个汉字，6字示例不足。P2保留当前空白区，运行时按实际字体宽度截断加省略号，全文留HUD；不得一味缩字至不可读或侵占图标。现有6字名称按2.6cm参考，最终字高以实画检验 | Codex接入排版；Claude提供空白区不印字，并在交付预览附7字/未知货类示意。当前无文字组件，尚未实现截断 |

| P2 接入刷新/性能 | 实体货签按货物显示身份更新。现有纯几何缓存Key未含ContentName/ContentGood，未来安装签时需让文字更新跟随这些值；不要无条件每帧重建整托盘/材质，卸载销毁旧组件 | Codex后续接入和对象数量回归；现在没有实体签，此项不是当前可见bug，不提前改变原装卸 |

| P2 闪烁与遮挡 | CPU负例和净空通过不代表TAA/斜视可读；完成资源后验证近/远/移动、箱背与固定带遮挡，正常/装卸/入库同标准。6–10m不强求小字，HUD承担远距信息 | Codex待GPU授权/空闲后实验，不以理论深度估算保证无闪烁 |

| 交付完整性 | 正式包单独staging，包含2个quad FBX、图集及UV映射、PBR参数、manifest/SHA、挂点revision1、原源只读声明与正反面预览。各资产明确单位、轴、法线、无碰撞、无背面；不能只交截图或覆盖旧箱FBX | Claude资源交付后Codex验收；原v2提案保留，不直接写Unreal Content/SourceData |

现已解除“缺工程尺寸”的等待项，资源需求排在ART-GP-002/005B货签下；本文不会自动启动Claude或发消息。当前UE中仍显示原货箱与原托盘数量牌。报告`../Automation/Evidence/CargoMounts-20261025/`；桌面不更新、玩法/存档/碰撞/作者源均保持。

### MAIN-162：两港已定向接入Unreal（2026-10-25；CPU通过，GPU待验）

本节更新MAIN161“尚未导入”的状态。安装的是冻结`3ed6af8`，18网格/8纹理/6父材质/61实例共93资源，代码和合成档验收通过，桌面仍MAIN141。每港原6碰撞盒、门梯/装卸/玩法不改，未覆盖Claude源文件。原始、导入后MeshDescription和实际渲染缓冲的包络与三角形一致；材质实际连线、槽位、纹理色彩空间及顶点色核验通过。5处单面深度字牌沿原socket接入，矿场库存只读，不改账本。

| 位置 / 优先级 | 本轮发现与处理 | 后续建议、责任与复验 |

|---|---|---|

| Codex导入：Nanite回退 | Auto自动简化了地坪回退网格；已设100%回退和精确位置，回读实际渲染顶点恢复原几何。Nanite保守剔除盒略大于几何盒，单独记录，不裁剪或改作者模型 | 已修，不要求Claude返工；下次沿用同一导入契约 |

| Codex材质：围栏无顶点色 | 明确NoVertex混凝土实例，避免缺省白顶点色把围栏误染黑；地坪和导向漆仍保留实际权重，ORM线性、DirectX法线不反绿 | CPU及离线SM6通过；GPU看围栏与地坪色调过渡、粉尘和漆面磨损，未看前不要求调整色值 |

| 服务台文字 / GPU待验 | 名牌、主屏和矿港状态面共5处使用现有字体/配色、masked深度、单面且正比例；精确保持原socket，灰盒壳隐藏、原UBox保留 | 玩家尺度近远正面/侧面检查字高、遮挡和闪烁；若实际过小先由Codex调整排版，不扩大柜体、移动交互点或让文字穿墙 |

| P3远景道路微缝 | 当前安装仍是严格原始检查1对、1.3716mm²的已接受版本，未称完全消失。Claude`d3ff1cf`另交源码修正说明：精确90°换位和道路共用角点，27行SHA核对；明确非新资源交付 | 保留到下次正式包，不混入dry输出；本次未独立重跑其dry几何，不把作者“0对”直接记为Codex复验通过。未来单件交付需新manifest/SHA，重新查原始FBX及引擎转换 |

| 当前资源整体 | 原装卸185种状态/2192帧、两港起降及每港9条通行通过。没有在本轮CPU检查范围内发现新增阻塞返修 | 不新增无依据美术返工。明暗、远景层次、V尖角/地面漆斜视闪烁仍需GPU；现有CPU/Blender预览不替代实机 |

证据：`../Automation/Evidence/SurfacePortArt-20261025/`；检查点`../Automation/Evidence/surface-port-art.json`。新货签提案与精度源码说明分开保留，不启动货签建模或新船制作。

### MAIN-161：两港返修清单已同步，CPU复验完成（2026-10-25；未导入、GPU待验）

本节取代MAIN160收尾的“清单未同步”现状，保留旧失败作追溯。开工仍有15/14项SHA不符；Claude随后提交`3ed6af8`，005/005B分别32/33行SHA、manifest、基线引用和目录清单全匹配且检查期间稳定。现在是青禾6件替换+3件沿用、石脊7件替换+2件沿用；不要继续按旧4+5清单安装。两个完整港区共18件，本轮直接解析13件替换FBX并组装18件几何核对，未运行作者脚本/渲染，原包和返修源均未改。

| 位置 / 优先级 | 已核结论及改进建议 | 责任 / 复验 / 接入状态 |

|---|---|---|

| P1交付身份 | 新清单已同步，原基线与沿用引用可追溯；原阻塞解除 | Claude今后交付后冻结版本；Codex安装前仍核当前哈希，不复用改前通过 |

| 原V形箭头和服务台 | 箭头单件及件间正面积共面为0；原socket/变换/材质槽顺序保持，只追加ServiceTeal。现有CPU预览里尖角黑斑消失，侧面服务标记可辨 | 无新的造型返工要求；只证明本轮CPU检查和已有Blender图，UE实机未验 |

| 青禾VistaFarm边界变化 | 全部13件按“不能超旧AABB”初筛时此件失败，原报告保留。复核为已声明拱带带来的6cm远景外扩，变动顶点距停机坪矩形至少92.65m；新manifest包络匹配，不侵入船体下降/进近通道 | 这是可接受的已声明远景变化，不要求缩回或重做；不要继续声称整件包络逐字不变 |

| P3可选精度改进：石脊VistaGround道路接缝 | 全港水平共面严格检查仍有1对（原始三角10/12），面积1.3716mm²，最窄0.000343mm，小于该坐标float32步长0.00763mm；0.1mm精度诊断对齐后为0，**仅诊断，没有改资产**。位于远景道路UE约(6600,-10600到-11400,-208.5)cm | 建议Claude下次导出让道路对接使用同一组角点，保留高度与轮廓；非P1、无证据证明实机可见闪烁，不据此整包返工。严格报告仍记1对，不能把“全部0”无条件写入交付说明；未来近/远斜视实测 |

| Codex待执行：UE绑定 | 地面材质须保留线性顶点色权重、ORM非sRGB和DirectX法线；保留深度测试和原socket的2mm字面间距。替换灰盒可见外壳时保留原UBox，不将新模型自动生碰撞 | 本轮资源尚未导入；后续定向导入、材质/字牌绑定及原9条通行/机构全程需验，GPU不在当前授权范围。CPU原始FBX过关不等于引擎转换和外观完成 |

证据：`../Automation/Evidence/SurfaceRoutes-20261025/`中的delivery、port-fix-review、port-assembly-review和geometry-disposition。两港完整组装分别67520/47198三角；水平共面严格结果0/1，后者按上述精度注释保留，不涂改原失败。矩形粗扫未发现落入现有起降保留区的候选三角，但不能代替导入后的物理和实际视觉检查。已查看的两张现有CPU图为FIX_GP5_stair_to_desk、FIX_GP5B_cargo_lane_crop。

### MAIN-160：005 / 005B 返修技术复验与货签数据契约（2026-10-25）

**当前接入状态（收尾核对）**：下文通过结论仅对应本轮初验快照。青禾 `ART-GP-005-fix-main159` 在20:57再次导出，4个原替换FBX、build.json、fbx-verify.json、源blend共7项不匹配旧SHA；随后矿港005B也重导，6项不匹配。两港各有5个新增Floor/Fence/Vista FBX未列入清单，manifest/SHA尚未同步。**两批当前均暂停接入，等待完整版本重交**。独立证据及检查时间见 `../Automation/Evidence/CargoLabels-20261025/current-art-identity.json`；没有覆盖/删除这些文件，也未把旧通过套到新版。

**P1交付返修，Claude负责**：完成当前导出/打包后，同步manifest、基线/沿用引用、SHA256SUMS并在共享日志声明新版本；建议另存版本目录或交付完成后冻结staging，避免审核期间原位重导。对新增5件明确“仍沿用原批”还是本轮实际替换，不把旧清单配新FBX。Codex等完整交付再核哈希、受影响网格/挂点/槽与共面；这里阻塞的是交付身份，尚不能据字节变化判断新几何有缺陷。原始已交资源和制作成果保留，禁止通过删除作者工作来强行恢复哈希。

**初验快照结论，保留追溯**：Claude `4386472` 已交 `ART-GP-005-fix-main159/staging` 与 `ART-GP-005B-fix-main159/staging`。Codex直接解析FBX和逐文件SHA，未执行作者脚本或渲染：当时各26行SHA全部匹配，原manifest及各5件沿用引用一致；8件替换网格无退化/重复三角面，位于原网格包络内，原变换/socket与槽顺序一致。三个地面导向网格有合法0–1顶点色。每港原来6/8/9对正面积共面交叠当时均为0；补查三个地面导向网格之间也未发现正面积共面重叠（阈值1mm²，边界接触不算）。独立证据 `../Automation/Evidence/CargoLabels-20261025/port-fix-review.json`。未重新导出、不改原staging；这些结论不自动适用于后续重导文件。

| 问题与位置 | 本轮结论 / 改进建议 | 责任与复验 | 接入状态 |

|---|---|---|---|

| P1：两港 V 尖角/漆线共面 | 已消除本次CPU检查覆盖的重叠；已有Blender对比图里黑色尖角斑消失、轮廓连续。本轮不追加无依据的几何返工 | Codex安装后以Unreal近/远斜视和移动相机复验，CPU不能证明GPU完全不闪 | 几何阻塞解除；引擎接入和GPU待验 |

| P2：服务台侧面难识别 | 两侧标记与地面站位符号呼应；预览可辨，新增件在原包络内，前向箭头和正面挂点保持。建议保留当前尺寸，先实机看，不为这项重做柜体 | Codex核既有E视线、显示面和登船/货运通道；Claude本轮无需追加返修 | 技术通过；玩家尺度待验 |

| P2：005B状态面与文字socket混淆 | 文档已明确几何−30.3cm、文字−30.5cm。解析确认原socket变换不变；不得把文字贴回几何面 | Codex安装时沿socket放字、保持深度测试 | 说明返修通过；深度表现待验 |

| P1：新增顶点色与原灰盒 | 不能只换FBX忽略材质：按线性VertexColor.R实现 `C=1−(1−M.R)×R`，没有权重应显式回落1；新ServiceTeal槽追加，不错绑原槽。安装需成批绑定并隐藏对应灰盒视觉，原碰撞保留 | Codex负责导入后回读顶点色、材质连接、灰盒隐藏和碰撞数；这是接入要求，不是Claude漏交 | 原包/返修均尚未安装，不自动开GPU |

货签**数据语义已明确，MAIN-160代码及独立档CPU验证已通过**：`WFCargoLabels::Describe(Case)`提供Name（当前批次名）、Good（可空）、IconKey（可空）、Ownership（委托货物/自营货物）、Units（该箱1U或4U）。`Case.Good`保留原自营用途，不再建议直接拿它标合同箱；箱型Kind也不是货品类别。合同依据已锁revision1和批次读取，不解析中文来猜类型。

- 边境补给：净水→water、营养食品→food、常温医疗包→medicine；工程物资/温室组件→parts；医疗专送→medicine。

- 农业/矿港食品和合作社回运→food；封装矿料→ore；青禾/石脊首批设备备件→parts。

- 青禾第二批生活补给、石脊第二批能源耗材、未指定内容的整批冷链：Good/IconKey留空，用中性货物标记和原批次名，**不能分别画成食品、备件或药品**。未知revision亦不猜测。

- 货签不显示可变品质、故障、冷链实时状态，不烘焙数量/中文字；这些维持HUD。没有图标时留空或中性底板，禁止默认食品。全部只是派生显示，不新建保存字段、账本或交互。

- P2/P3仍为候选挂面，真实原网格/固定带、偏移量与字高尚未冻结；本次只冻结数据语义，不授权正式贴片建模或套用重建盒的0.5mm间距。待挂面冻结后再交正式资源；Codex接入时按模型Revision更新，禁止每帧生成文字/材质或改变货箱碰撞。

### ART-GP-005 / 005B 首批交付技术检查与改进（MAIN-159，2026-10-25）

交付依据：共享日志005批次1（4da4229）和005B前三项（30f02b2）；路径均在`Starship-Interior/artifacts/gameplay-art/<ID>/staging/`。独立只读Python核了39/41行SHA、manifest文件哈希、当前SurfacePort源码接口哈希，并直接解析18件二进制FBX：各单网格、三角件数匹配，未发现非有限顶点、退化/重复三角面或UCX/UBX等碰撞几何。没有执行制作者脚本或重导资产。证据 `../Automation/Evidence/AgricultureLoop-20261025/art-delivery-review.json`。此结论只是文件/原始拓扑检查，不能代替导入变换、材质/文字遮挡、机构扫掠或GPU验收。

| 优先级 / 责任 | 位置与证据 | 返修或改进要求 | 复验与接入影响 |

| --- | --- | --- | --- |

| P2 改进 / Claude | 两港`GP5*_stair_to_desk.png`中，从舷梯顺引导线前进时服务台主要呈现无标识侧面，正面屏幕与铭牌近乎侧向 | 保持既定朝向、70×80×190cm碰撞盒、交互采样点和锚点。可在现有侧板上增加低成本服务识别图形/双色标记，与正面服务区形成关联；不要旋转整个柜体或新增超包络招牌，不加假按钮 | 交同舷梯机位及站位(350,1200)看服务面的对比，确认未侵占通行。属于导向改进，当前未安装；不是已证实的碰撞错误 |

| P2 改进 / Claude | 两港相同预览的近处白色V形箭头，尖角有较醒目的黑色磨损 | 主导向箭头的顶点和两翼保留连续形状；磨损集中在边缘/车轮经过处，青色人行线与黄色货道仍清楚分开。不要把所有油漆改成全新、全发光，也不增加通道障碍物 | 同机位缩小到实际游戏尺寸查看箭头方向辨识；这来自既有Blender预览，未证明UE里闪烁或漏面 |

| P2 接入注意 / Claude文档、Codex导入 | 005B状态面`data/build.json`中心局部X=-30.3cm，README/FBX的`SOCKET_StatusDisplay`为-30.5cm | 在交接中区分“几何面中心”和“向外偏移2mm的文字挂点”，二者并非同一坐标。保留当前FBX，不把2mm偏移误当错误并移回共面；文字使用socket位置、朝-UE X，并继续深度遮挡 | 导入后核文字在面前、没有共面闪烁/透墙。当前确认了两坐标及FBX值，未验证引擎实际显示 |

| P1 接入门禁 / Codex | 两港地坪与六个代码灰盒同时存在；漆面只高5mm、嵌灯6mm | 增量安装时只隐藏被视觉地坪替代的灰盒可见外壳，保留UBox碰撞。不能让两张地坪重叠渲染。FBX实际有模型变换，需按既定转换导入后核轴向/厘米/服务面，不手猜翻转 | NullRHI核实例位置/包络/材质槽/碰撞不变和门梯货梯全行程，再做GPU近远角度的漆线、遮挡与闪烁检查。通过前不标正式接入 |

当前判定：文件完整性和原始几何初检通过，未导入；两项可用性改进已登记，动态文字、导入后的近远景/实际机构验收待执行。保留两港农业/矿业远景区分，不扩大为整站重做。读到的作者回读/净空报告仅作为交付材料，不冒充Codex已独立复跑。

**20:31 补充复核，箭头/漆线升级为P1接入阻塞**：Claude已按共享日志8bdaf95领取三项改进，在新`ART-GP-005-fix-main159`和`ART-GP-005B-fix-main159`目录返修，不覆盖原staging。Claude报告尖角两四边形共面。Codex随后独立解析原FBX并做水平三角形凸裁剪：排除仅共享边，每港PadMarkings 6对、CargoGuide 8对、WalkGuide 9对存在面积大于1mm²的共面重叠；不是“完全相同的重复三角面”，故先前重复面检查为0与此不冲突。详见`../Automation/Evidence/AgricultureLoop-20261025/arrow-coplanar-review.json`的逐对面索引、面积及原始FBX坐标。这是CPU几何确认，UE闪烁尚未渲染实测。

返修应同时覆盖箭头尖角和其它线框相交处：合并成不重叠的漆面拓扑，保留地面标记外形与5mm高度，不通过整体抬高/新增碰撞解决。交付后重跑正面积共面检查（单件及件间）、核材质/包络和原件不变，再验UE斜视/远近/运动中的闪烁。原两包暂不批准接入；服务台侧向识别和文字挂点说明继续按上表，不能仅完成它们就跳过共面返修。

MAIN-159农业接口补充：青禾有动态备件/食品库存、可生产/缺备件/食品满仓状态；每不同港周期1U备件产4U食品，食品同时供应启明和石脊。复用原食品/配件图标、现有地区详情文字即可；不要烘焙库存或“永远生产”。本轮不要求新增农场机械或改当前005资产，未来确需设备/屏面再冻结挂点。数字属于可版本化规则，不作为美术几何规格。

### ART-GP-002 / 005B货签安装面提案反馈（MAIN-159，2026-10-25）

已读取Claude提交223c495所指的`artifacts/gameplay-art/cargo-label-proposal/README.md`，核对当前`WayfarerCargo.cpp`；这是提案，非正式货签，不安装、不据预览冻结全部尺寸。文中明确采用按包络重建的箱体，所以其像素/射线结果不能证明原模型的扣具、固定带、堆叠遮挡和移动机构净空已通过。

- **方向建议**：P2主牌加P3端面比仅P1更符合舱内和港口两种视角，作为候选保留；P1暂不再加第二套重复货物名，避免小箱同时挤三套信息。6–10m保持HUD承担详细读数，不要求小贴片远处也能读完整文字。这是审阅意见，正式挂点/偏移仍待原网格核对。

- **P1接口缺口，Codex负责**：当前`Case.Good`只对自营货物由trade条目填充；合同箱的Bins只设置kind/role，没有good。不能直接把空Good映射成某一种货品，也不能用`supplies`推断食品——农业混合补给还包含设备备件。安装前由代码按锁定的合同/批次区分实际货类，未知/混合货保留通用委托图标；原“1U/4U”应来自Case.Units。Claude不改玩法、不烘焙数量、品质或订单状态。

- **P1几何待验，双方分工**：建议的0.5mm贴面偏移尚未在真实UE货箱上验证；近远机位、侧斜角、固定带和装卸移动中都需排查共面闪烁/透面。Claude正式交付须给以真实原型为基准的局部面原点、法线、尺寸和空白文字安全区；Codex复核原网格并冻结后再制作，不照包络盒预览直接落地。

- **P2性能约束，Codex接入负责**：每箱四面图签应复用一套图集和材质，按箱子生命周期挂接/回收，不逐帧重建网格、文字或材质实例；已遮蔽面不堆叠重复文字。先在已有S1/L4 loose/secured及货梯/搬运车/Received全部状态复验，保持NoCollision和原机构。

本轮只登记可实施的返修改进和待冻结项，不要求Claude重做整个提案，也没有发送外部消息。正式资源与GPU效果仍未验收。

## 未来美术储备与交付顺序（MAIN-173，2026-10-26）

### MAIN178 最新交付检查与Claude指令（MAIN177技术指标继续有效）

本次按用户要求先检查是否交齐。近区47项、预览13项、补证16项清单与依赖保持，近区仍是r1；未发现法线r2。远区staging-far已有40个FBX但没有manifest.json、FILELIST.json、SHA256SUMS.txt，因此不读取半成品启动导入。新增返修项没有变化，MAIN177地形共边法线差异仍待关闭。详细[收件记录](../Automation/Evidence/QingheAcceptance-20261026/receipt-main178.json)。资料未齐前没有实际引擎/碰撞/玩法验收，本轮未用GPU、个人档或Unity。

直接发给Claude：

> 请先读 `C:/Users/A/Documents/ChatGPT/游戏/Starship-Interior/AGENTS.md`、`C:/Users/A/Documents/ChatGPT/游戏/Starship-Interior/docs/并行开发.md` 的 MAIN-178，以及 `C:/Users/A/Documents/ChatGPT/游戏/Starship-Unreal-Lab/Docs/ArtRequests.md` 的 MAIN178 和 MAIN177 法线返修指标。Codex刚核对：近区仍是r1，未找到法线r2交付；远区staging-far虽有40个FBX，但缺manifest.json、FILELIST.json、SHA256SUMS.txt。请继续完成已有工作，不重新搭建或覆盖旧包。

>

> 第一优先交近区4块地形法线最小r2。以完整地形同源全局邻域/导数生成法线再分块，消除近近及近远边界差异；现有最大差异约3.3493°，同点法线归一化后夹角目标≤0.01°，注明浮点容差。保持顶点、三角绕序、轮廓高度、UV、顶点色、轴心、材质槽和碰撞不变，提交原始FBX逐数组差异证明。保留r1/预览/补证原包，新建独立r2最小交付目录。

>

> 同时完成远区清单与资源交付。清单明确实际件数、稳定ID、单位/sourceFrame、轴心/变换、包络、材质槽、LOD对应、三角数、碰撞角色和代理映射。所有FBX/OBJ、材质/贴图、可编辑源、证据和依赖纳入FILELIST与SHA；不要仅补三个空清单文件。以明确安装组合或依赖表指向近区r2及所有沿用r1资产的精确SHA，避免让Codex猜该混用哪版。

>

> 提交全部近近/近远共边逐点位置、法线、UV、颜色对照、LOD接缝策略，以及完整可编辑地形源；不能仅有裁剪近区，也不能用雾遮断边。保留原地坪/标线、装卸和步行引导、围栏、服务台、农场、航道/起降保护区及全部门梯交互。不要动碰撞和玩法；已通过的07双槽、2912实体三角归属、65凸包和7张原CPU预览不重复制作，变化项需明确标出。

>

> 完整交付后更新共享开发日志，写明目录、版本、依赖、件数、实际检查、返修关闭证据和未验项目。Codex随后做隔离NullRHI导入、接缝/地形碰撞及起降、门梯、装卸联动验收；不要直接覆盖Unreal。保留玩家存档、Unity备用和其他开发者文件；只做后台CPU工作，不占GPU、不弹窗口、不操作鼠标键盘。新船/轮机员正式模型仍等接口冻结，不扩大本轮范围。

### MAIN177 技术反馈与指令（法线指标有效，交付优先级见MAIN178）

**工程结果**：[汇总及限制](../Automation/Evidence/MarkerPatch-20261026/review.json)。07分槽已完成原生导入27项/独立重开24项检查：48顶点/72三角（牌面24、导引条48），原生逐角位置、法线、切线、UV、绕序及两个文字挂点不变。两材质初值完全等同旧配方，瞬态改变导引条参数不会改变牌面；两个原接触盒与BodySetup/实例保持。候选只新增3个资产，位于Staging/Haven177/20261026-181023-955d41e4；未装正式Content。沿用MAIN176完整游戏CPU联动作为不变几何/碰撞基线，本次没有重跑49次读档或新增玩法。

**已关闭，不再让Claude重复制作**：青禾47项近区包、13项预览包、736bf6a的16项补证清单和依赖SHA通过。13个FBX/11件通过77项源数据检查，无退化/重复三角，单位/包络/UV/颜色通过。独立按实际FBX扇形三角顺序绑定OBJ与归属表，2912个实体三角的三个角点均落在同一构件的一个凸代理内，因凸性保证整三角覆盖；144个装饰三角均为粮仓塔壁窗带，LOD0/1各72，不再沿用“每LOD只有60个装饰三角”的旧说法。高位窗带装饰归属可接受，最底z=4.68m、比坪高6.335m、突出父塔代理最多0.15m；这不代表原生整场景碰撞或近距飞行已验收。65个设施凸包全部通过默认Chaos烘制及12480次射线查询，最大射线误差0.0001582cm（阈值0.1cm未放宽）。44盒的源轴向正交及覆盖已检，4块triangleSurface尚未原生烘制/通行。7张CPU预览及机位/曝光/灯光附表已收到，不再要求补交同一批图。作者参数记录没有当作Unreal光照验收。

**本轮必须返修：近区地形法线连续性**。四条近区共边每条131顶点的位置、颜色、UV完全一致，但原始FBX同点法线不同；最大差异约3.3493°，`r2c3/r3c3`在surface005坐标`(0,405,9.021258)m`。其余三条最大约1.8978°、0.1752°、0.5882°；对应原始法线和样点见[独立诊断](../Automation/Evidence/MarkerPatch-20261026/terrain-normal-detail.json)。这不是已确认的GPU可见接缝，但不满足连续地形的法线契约。仅给远区写全局法线不能解决已交近区之间的差异。

**返修边界**：保留staging-near r1、previews-near和evidence-near原样，在独立近区r2最小包中只交4块地形的法线修正。用整张地形同源的全局导数/邻域算同一点的法线，再分块；近区—近区及近区—远区共边都用同一规则。建议源数据共边法线夹角≤0.01°且同一点值一致，明确归一化与浮点容差；这是源接口检查，不是GPU观感保证。禁止改顶点、三角绕序、地形高度/轮廓、UV/顶点色、轴心、材质槽及碰撞数据来掩盖问题。提交前后逐数组差异证据，未改资产只引用原SHA。

**继续远区/改进建议**：按已有006C计划完成远区和完整可编辑地形，提交所有近远边界位置/法线/UV/颜色逐点对照，当前±650m截止处不能当最终地平线；不能用雾盖拼缝。现有CPU图中农业用途清楚，但地坪外的大块空地和连续台阶尚缺道路、排水/田埂等尺度线索，先列后续独立小包及位置提案，不擅自添加实体碰撞或搬动原设施。本轮不重做港口布局、改灯光风格或开工新船正式模型。

**未完成**：完整近远区定向原生导入、triangleSurface、原港区/进近/门梯/装卸联动，以及GPU文字/接缝/LOD/灯光。通过这些后才允许定向替换VistaGround/VistaHills；原Floor、PadMarkings、CargoGuide、WalkGuide、Fence、ServiceDesk、VistaFarm和全部机制保留。当前正式资产/运行源码/DLL、桌面MAIN141、存档、Unity及Claude源文件均未修改。

直接发给Claude：

> 请先读 `C:/Users/A/Documents/ChatGPT/游戏/Starship-Interior/AGENTS.md`、`C:/Users/A/Documents/ChatGPT/游戏/Starship-Interior/docs/并行开发.md` 的 MAIN-177、`C:/Users/A/Documents/ChatGPT/游戏/Starship-Unreal-Lab/Docs/ArtRequests.md` 的 MAIN177 最新反馈，以及该Unreal工程 `SourceData/StellarEnvironment168` 中revision 2的contract和production-handoff。不要照旧MAIN176提示重复补证。

>

> 07标牌双槽已经通过Codex原生导入/保存重开，几何、文字挂点、原碰撞及材质隔离通过，不要再改。青禾近区、7张CPU预览和16项补证包也已复核；2912实体三角覆盖、144个高位装饰窗三角归属和65个Chaos凸包均通过相应检查，不再重做这些已经关闭的事项。正式工程尚未安装，不等于GPU/整场景通过。

>

> 本轮先修青禾近区四块地形的共边法线。Codex测得位置、颜色、UV相同而法线不连续，r2c3/r3c3在surface005 `(0,405,9.021258)m` 差约3.3493°；详细原始值在 `C:/Users/A/Documents/ChatGPT/游戏/Starship-Unreal-Lab/Automation/Evidence/MarkerPatch-20261026/terrain-normal-detail.json`。不要只给远区加全局法线：近区四块也要由同一完整地形的全局导数/邻域生成法线再拆分，确保所有近近、近远共边同点法线一致，归一化后夹角目标≤0.01°并注明精度。

>

> 保留已锁定r1、预览和补证包，在新近区r2最小staging包交4个修正FBX及可编辑源；不要改顶点、三角/绕序、地形高度轮廓、UV/颜色、轴心、材质槽、碰撞、港区布局或起降保护范围。提供原始FBX逐数组前后对比，证明只有法线及必要导出元数据变化；未变化文件引用旧包SHA，不覆盖旧包。若导出器导致其他数组变化，明确说明并给等价证明，不能隐藏差异。

>

> 随后按已有006C计划继续远区，交完整可编辑地形和分件资源，提供近远边界逐顶点位置/法线/UV/颜色对照及LOD接缝策略。地平线范围按冻结接口，不能用雾或额外遮挡物掩盖断边。保留原Floor、PadMarkings、CargoGuide、WalkGuide、Fence、ServiceDesk、VistaFarm和所有门梯/装卸/交互；VistaGround/VistaHills只由Codex在两包验收后替换。

>

> 每包包含README、manifest、FILELIST、SHA256SUMS、依赖基线、稳定部件ID/单位/sourceFrame/轴心/包络/材质槽/三角数、可编辑源、FBX、同坐标三角OBJ、碰撞映射及实际检查证据；同机位CPU对比仅在有新增法线验证价值时补，不把CPU图称为Unreal实机。持续更新共享开发日志，逐条写明返修项、实际完成与未验证项。

>

> 后续可把港区道路、排水/田埂等尺度线索列为独立素材候选清单，先提位置和用途，不加新碰撞/玩法。MOD轮机员、雪鸮C-03、雨燕S-02仍遵守未冻结挂点/外形包络/碰撞范围前不正式建模的边界。不动Unreal/Unity工程、玩法、碰撞、玩家存档或其他开发者文件；只交资源给Codex。后台CPU工作，不占GPU、不弹窗口、不操作鼠标键盘。

### MAIN176 历史反馈与指令（已由MAIN177更新）

启明MAIN175的67资产已接入完整游戏的隔离副本；370条CPU检查、49次阶段读档和两港18条角色实走路线通过。21新增接触体能被原整船导航净空查询识别，地点关闭后不残留；165组原船/舷梯/升降台/货物实际包络未撞新增结构。正式资源、源码、DLL和桌面未动。[完整证据与限制](../Automation/Evidence/HavenIntegration-20261026/review.json)。这不包括GPU文字、照明、接缝、LOD画面或任意角度连续驾驶。

新交付7fc62e4：07分槽19项SHA/清单通过，独立原始FBX验证48顶点/72三角、面序/法线/UV/平滑、所有Socket/网格变换和父级不变，24/48三角精确分槽；两份碰撞引用不变。**源级通过，不重复返修，不把该补丁混入本轮固定候选**。新槽原生导入和GPU由Codex后续完成。[源检查](../Automation/Evidence/HavenIntegration-20261026/marker-source-review.json)。

MOD-01 r2的7项SHA和源码快照来源通过，W1/W2共享终端、S2 55cm不足的表述已更正；S3和货舱外让位点不批准安装。后续改进：不能以物件顶≤30cm就断言角色能跨越，还要检查台阶侧面、坡度、头部净空和连续路线；1.7cm让位余量过紧，优先把20cm余量点送下一阶段寻路原型验证。胶囊/避让由代码冻结，不能靠美术缩角色、搬终端或占货位通过。[资料复核](../Automation/Evidence/HavenIntegration-20261026/delivery-followup.json)。青禾006C仍在制作，半成品未验收。

**收尾收到da5a76a青禾近区**：47项SHA/清单、11件/13FBX、接口revision 2及production-handoff哈希通过；[收件记录](../Automation/Evidence/HavenIntegration-20261026/qinghe-receipt.json)。未独立验几何/原生碰撞，不能称近区通过工程验收。作者覆盖检查用包围盒排除了60个窗带三角，需精确构件/三角映射；7张CPU预览尚未交齐，保持主包不可变、另交带SHA附包。未来远区要交近远边界逐顶点及法线/颜色连续性证据；地形不能因分包丢掉完整可编辑源。下面提示词已更新，不重复制作近区。

直接发给Claude：

> 先读 Starship-Interior/AGENTS.md、docs/并行开发.md 的 MAIN-176、Starship-Unreal-Lab/Docs/ArtRequests.md 的 MAIN176 最新反馈，以及 SourceData/StellarEnvironment168/contract.json（revision 2）。启明A-r4/B-r3已通过完整游戏隔离副本的CPU联动，正式工程和桌面尚未安装新外围资源。你刚交的07号分槽包和MOD-01 r2资料复核通过，不要重复拆槽、改Socket或重做这些包；07双槽原生导入与画面验收交给Codex。

>

> 你的青禾006C近区包staging-near已收到，47项文件清单和接口身份通过，几何/原生碰撞仍待Codex验收。不要重做或覆盖这个包。先在独立补充包中提供60个装饰窗带三角的精确构件归属/面索引或稳定几何键，以及其余实体三角的碰撞映射；不要扩大装饰豁免包围盒来过关。补齐已承诺的7张CPU预览和总板，单独给SHA、机位、曝光/灯光参数并标明Blender CPU预览，不混称Unreal实机；不要为了补图重写主包清单。

>

> 随后按既有006C计划继续远区分件，沿用已确认的造型和revision 2坐标/起降保护包络。保留地坪、坪面标线、装卸/步行引导、围栏、服务台、原农场及全部交互/机构；VistaGround/VistaHills只有两包工程验收后才由Codex定向替换。交完整可编辑地形源，不能只交1.5km裁剪；近远边界提供逐顶点坐标、法线和颜色的接缝对照，不重复导出已锁定近区。

>

> 每件列出稳定ID、sourceFrame、单位、轴心/局部变换、包络、材质槽、三角数、LOD对应，以及网格→solid/surface/decoration→碰撞代理映射。保持航道、落地/爬升和门梯/装卸保护区通畅，不放大碰撞盒填空，不把实体结构声明为装饰来规避。交可编辑源、分件FBX、同坐标三角OBJ、材质/贴图及来源、独立回读与保护区/共面检查、manifest、FILELIST、SHA256SUMS；所有依赖和基线SHA闭环。保持现有目录规范，在新staging小包交付，不改旧资源。

>

> MOD后续仅补布局条件：W1/W2与玩家轮流使用；S3、让位点均等Codex冻结NPC胶囊并验证实际路线后再定。不能把≤30cm高度直接当作可跨越证明；1.7cm余量点不作正式放置，优先保留20cm余量候选。B1/B2/B3继续不放行，不搬床、终端或侵占货位/检修区。雪鸮C-03、雨燕S-02保留已确认轮廓及已有接口待定清单，暂不冻结尺寸、货位、速度、价格，不开始正式船模。

>

> 全程后台CPU工作，不启动GPU渲染或占用鼠标键盘。保留现有玩法、碰撞、存档、Unity备用、Claude源和他人改动；只交资源给Codex验收，不写Unreal Content/SourceData或直接安装。持续追加共享开发日志，明确作者自检、Codex已验和未验项；记录实际问题、最小返修建议和对应证据，已解决的问题不要重复返工。

### MAIN175 历史反馈与指令（已由MAIN176更新）

正式A-r4/B-r3已在独立候选完成35个LOD文件、11材质、21个部件及480盒/57凸包的原生导入和磁盘重开；两个文字socket纠偏能保存，14次LOD替换保持独立碰撞。世界查询有每件正例、关闭地点后的负例；两段原离港扫掠及700m外进近区120个旋转姿态通过。**这不包括现有整船地图/门梯联动、连续任意旋转或GPU；未安装正式工程。** [结果与候选](../Automation/Evidence/HavenCandidate-20261026/review.json)。稳定常亮候选采用源发光色×1，未把Blender预览7–40倍强度当UE照明标定；最终亮度待画面验收。

期间收到e0ac6a1：KIT r2的7项SHA、143文件引用及层级分类通过；六个纹理引用对应源文件MD5与本地PBR清单一致，tex_002来源资料缺项关闭。逐像素一致仍注明作者证据，本轮没有重复解码鉴定或作额外许可保证。NAV r2的35项SHA通过，正好3图标修改、其余10键原样；已读24px深浅底灰度板，退出缺口环、泊位框、制动刻度的概念区分通过。**不再要求重做这两包或同样的三图标；实际HUD仍待接入检查。**

MOD布局9项SHA、SHIP布局7项SHA完整，均只作候选。独立复核发现W1/W2各60×60×187cm使用框完整占用对应玩家终端站位；作者检查主动豁免该保护区，因此“无冲突”只成立于共享/轮流使用，不能理解为NPC可常驻。S2的55×55cm框小于现行玩家直径64cm，NPC尺寸还没冻结，不批准放置。B1净高不足、B2挡船长床/日志、B3占维修留空仍不放行；不以搬终端、扣货位或压缩角色来强行安排床。[布局复核](../Automation/Evidence/HavenCandidate-20261026/future-layout-review.json)。新船候选规格仍不冻结。

**07牌选独立材质槽方案，现已给出最小制作接口**：[berth07-material-interface-v1.json](../SourceData/StellarEnvironment168/berth07-material-interface-v1.json)。只分槽，不拆Actor、不改几何/碰撞/挂点；板面24三角保留slot0 `MI_AGP006_Berth07Green`，四条导引灯48三角用slot1 `MI_AGP006_Berth07Guide`。初始两槽仍沿原配方，亮度和动态状态由代码以后绑定；当前不制作闪烁/流动、不表达额外停靠许可。

以下直接发给Claude；以后每次开发收尾都在回复中附完整提示词，不能只给本文件链接：

> 先读 Starship-Interior/AGENTS.md、共享日志MAIN-175、Starship-Unreal-Lab/Docs/ArtRequests.md的MAIN175最新反馈，以及SourceData/StellarEnvironment168/berth07-material-interface-v1.json。Codex已完成启明A-r4/B-r3的隔离CPU导入/重开，但尚未安装正式工程；KIT-01 r2和NAV-01 r2本轮文档/概念返修通过，不重复重做。

>

> 优先交07号标牌的最小分槽补丁：保留现有轮廓、48顶点、72三角的几何/法线/UV/朝向、轴心和两个FBX Socket的位置/旋转/父级。两块空白牌面24三角继续使用slot0 `MI_AGP006_Berth07Green`；四条导引灯48三角使用slot1 `MI_AGP006_Berth07Guide`。允许材质分组造成索引重排，但须提供几何等价证明。两槽初始都用原配方，不调颜色/强度，不加动画或双面字；不要把Codex的UE导入轴纠偏烘回源模型。其余A/B资源和所有碰撞原样引用，不重导、不改门梯、航道或玩法。

>

> 放到新的 Starship-Interior/artifacts/gameplay-art/ART-GP-006-main175-marker-slot/staging。交可编辑源、仅该标牌替换FBX、同坐标三角OBJ、manifest、材质槽对应面数、独立回读、几何/挂点前后对比、原碰撞SHA引用、FILELIST和SHA256SUMS。基线SHA与接口revision写明确，不覆盖旧包，不直接写Unreal工程；这个补丁只是让牌面和灯条可分别绑定，不代表新增停靠许可或动画行为。

>

> 然后补MOD-01布局说明，不制作家具或NPC模型：W1/W2应标“与玩家终端轮流使用”，把原豁免的终端保护区和冲突列出来，提出NPC让位/返回待机的布局条件，别写成随时无冲突。S2 55cm框不能直接容纳现行64cm玩家胶囊；用64cm作为对照包络补检查，并注明NPC胶囊未冻结，不靠缩角色过审。补源码快照路径和SHA，区分静态包络与运行时新增碰撞、交互/门梯全行程。B1/B2/B3继续不放行，不移动船长床、终端，不占检修区或擅自扣货位。

>

> 雪鸮C-03、雨燕S-02保留已确认造型，仅整理现有布局候选和待Codex冻结的挂点/起降包络/机构扫掠/货柜接口，不冻结长度、货位、速度或价格，不开始正式建模。若这些补充已完成，就按原revision 2契约继续已批准的青禾006C分件交付，先小包验收，保留原地坪、设施、互动和起降通道。只做后台CPU工作，不启动GPU渲染、不占鼠标键盘。保留所有存档、Unity备用、原始美术和他人改动；持续追加共享开发日志，区分作者检查、Codex验收、待验项，不把概念/CPU通过写成Unreal实机通过。

### MAIN174 历史反馈（已由MAIN175更新）

KIT-01的7项SHA/6项FILELIST通过，143行资源路径与SHA均匹配；NAV-01的34项SHA/33项FILELIST、13语义键和26张64/48px RGBA8图身份/尺寸通过，已阅读总板。只接受为索引与概念方向，没有安装、冻结HUD尺寸或授权动画灯。未认证索引全部源码尺寸/许可结论，未做Unreal小尺寸显示验收。[检查证据](../Automation/Evidence/NativeCollision-20261026/future-deliveries-review.json)。

以下可直接发给Claude：

> 先读 Starship-Interior/AGENTS.md、共享日志“MAIN-174”，以及 Starship-Unreal-Lab/Docs/ArtRequests.md 的 MAIN174 最新复验和本段。006A-r4/006B-r3 的源朝向、配套清单和正式57个凸包已通过本轮CPU检查，保留全部FBX/OBJ/碰撞/轮廓，不重导；Unreal挂点导入轴转换由Codex负责。4个概念代理的原生查询偏差也先由Codex诊断，不能扩大盒、改造型或放宽保留区来掩盖。

>

> 继续整理KIT-01与NAV-01，先补文档和局部概念改进：① KIT索引区分Godot历史源码、导出快照、当前Unreal绑定，不能把旧色值/灯光参数当工程权威；tex_002来源未追，标“待查”并补生成器或许可文件路径，未核前别纳入可分发套件。与交互、碰撞、门梯/货梯动画耦合的构件保持“仅造型参考”，不拆现役节点。② NAV总板24px下量子退出、进近和制动均是小箭头加竖线，保持工业风，分别以退出缺口、泊位框、制动距离刻度拉开轮廓；交同尺寸灰度、深浅底并排，不只换色，不重做其余清楚图标。③ Berth07Marker现有同一材质槽覆盖牌面和guides灯条，不能宣称可独立驱动灯条；先列分件/独立槽/遮罩三个候选及影响，等Codex冻结绑定才改模型。先用稳定常亮，流动/闪烁只是待定提案。④ 进近指示、占用、停靠许可分开；时长/数值/编号由运行时提供，不烘进图标或模型。

>

> 补充放独立staging，引用原包完整SHA，列变更/原样沿用、可编辑源、FILELIST、SHA256SUMS和限制；注明“设计预览，非Unreal实机”。先交Codex验收，不写Unreal Content/SourceData、Unity或存档，不改玩法/机构/碰撞，不运行GPU、不占鼠标键盘。持续记共享日志并保留他人条目。后续轮机员/铺位、雪鸮/雨燕仍按下方队列仅做已允许的概念/功能布局；挂点、包络、碰撞范围未冻结前不做正式模型，不冻结候选长度/货位/价格/速度。

用户要求把未来可能需要的资源一并列出，提高Claude后续交付效率。此表扩充现有队列，不新建第二份台账；总体策划第6、12节仍决定玩法范围与阶段。**先收完当前返修，再按依赖取件；未冻结工程接口的项目可先交概念/布局建议，不直接制作安装包。** 只登记需求，没有向Claude软件发送消息，也没有开始造船或添加玩法。

状态分为：**返修/待验**（已有交付，先复用）、**概念可准备**（方向已在策划内，单批次提案）、**等接口**（Codex先给尺寸/挂点/状态）、**远期储备**（只记录，不安排制作）。阶段是最早适用期，不是当前开工批准。候选长度、货位、售价、速度、功率都不写成正式规格。

### 按顺序准备，优先减少重复制作

| 顺序 / 需求标识 | 资源与用途 | 当前可交付的最小范围 | 开工门槛与复用边界 |

| --- | --- | --- | --- |

| 0 / 既有006与006A/B | 站体、启明近区与环段 | 先完成凸包精度、文字socket朝向等现有返修；已有包逐项验收，不重新做一套 | 原保留区/门梯/航道保持；定向导入及GPU通过前不覆盖工程 |

| 1 / 既有002、005/005B、外壳返修 | 货签、两港与当前K-01表现 | 复用已交货签、已装两港和外壳候选，只补对应验收缺项 | 查本文件各批次结果；不得将“未来清单”当作再次重做当前船的理由 |

| 2 / ART-FUT-KIT-01 | 通用工业组件：护栏、检修盖、管线接头、货柜锁扣、警示漆线与标牌空面 | **等接口**：先给现有可复用资产索引、材质槽/尺度/版权说明；优先提取自项目原创资源，不新建整库 | 实际缺件再确定模块尺寸、拼接面、LOD、UV/图集；文字由程序生成，防共面、背面可读与无端发光 |

| 3 / ART-FUT-NAV-01 | 近区导航识别：泊位编号空牌、进近灯、对位标记、导航状态图标 | **概念可准备**：符号语义与明暗/危险/失效方案，沿现有HUD工业风；只表现已实现的手动/接管/量子状态 | 不能把指示箭头、门点或安全区坐标烘焙进模型；实体挂点与灯光亮度待Codex冻结，远近都应可辨 |

| 4 / 既有ART-GP-006-NPC | 第一名轮机员（阶段3） | **等接口**：一个角色、同骨架待机/行走/转身/维修/受阻动作及基础工作服；先交单人验证包 | 骨架/胶囊/步幅/门宽/手部目标/动画事件先冻结；不批量做船员，不用根运动改角色位移逻辑 |

| 5 / ART-FUT-MOD-01 | K-01轮机员工作/安全待机表现、候选折叠铺位（阶段3） | **概念可准备**：布置图与收放包络；铺位有独立休息位置的意图，不占用船长单床 | 先核通路、起坐/展开和门梯全行程；物理空间未定不建最终模型，不新增强制睡眠玩法 |

| 6 / 既有ART-GP-007 | 一类艇级拦截者、K-01自卫显示件、命中/故障辨识（阶段4） | **概念可准备**：一个对手轮廓和识别图；正式外观无可进入内饰。武器/损伤只做一套最小方案 | 射界、武器挂点、目标碰撞、受损状态及特效预算先冻结；不按型号尺寸猜射程/血量，不制作整支敌舰队 |

| 7 / ART-FUT-PORT-01 | 地点差异与产业链表现（阶段2收口/5） | **等接口**：在已交三站/两港基础上补真实缺失的装卸设备、备件/食品/矿料标识与远景层次 | 复用现有货箱和005/005B套件，保护六盒碰撞/登船/装卸路径；不做整星球城市、可进入的无用途建筑 |

| 8 / ART-FUT-TRANSIT-01 | 星系内量子与阶段6跨星系的表现区分 | **概念可准备**：导航状态图、进入/航行/退出视觉分镜；阶段6另列跃迁核心外观、航道设施剪影 | 不能用一套效果混淆两类航行；高闪烁/遮挡驾驶视野禁用。阶段6设备位置与功率/容量代价待规则小样，先不做全套VFX或改变曝光 |

| 9 / ART-FUT-SHIP-* | 专业轻型、中型与任务伙伴船 | 按下表，雪鸮→雨燕→中型试点；已批准概念继续复用 | 每型独立冻结功能、可走区域、挂点、包络、质量/泊位条件，再制作完整包 |

| 10 / ART-FUT-WORLD-01 | 边境/工业星系、勘探与未知文明（阶段6–7及远期） | **远期储备**：先留视觉语言/远景轮廓提案位置；叙事身份与可访问范围未定前不交可安装资产 | 有正式地点、合同或叙事任务才拆单；不预制全星系、未知文明舰队或MMORPG地图 |

### 船型资源储备（职责优先，不做战力梯子）

以下标识是**美术需求编号**，不是已注册的游戏船型ID。当前K-01不缩放、不换碰撞、不改玩法。所有新船正式尺寸、容量、价格仍待Codex按总体策划6.4–6.6冻结；不从体积或长度直接推出货位U。

| 需求标识 / 船型 | 优先级与现有成果 | 可先准备 / 未来最小资产包 | 正式制作前必须解决 |

| --- | --- | --- | --- |

| ART-FUT-SHIP-K01 红隼 | 现有唯一主角，维护优先 | 复用当前整船/内饰/门梯；后续只做已冻结的模块与局部变体 | 原碰撞和机构动画保护；不要为兼容新船统一重做红隼 |

| ART-FUT-SHIP-C03 雪鸮 | 阶段7A第一，**概念v2已确认**；[现有v2.1源与布局](../../Starship-Interior/artifacts/ship-concepts/snowowl-c03-v2/README.md) | 一个连续、稳重的冷藏运输艇。复用现有概念；后续分主壳/玻璃/可行走内饰/制冷设备/舱门/起落架/固定散热器，含冷链故障可识别面板 | MAIN153候选：左舷货口、右舷乘员气闸，不可进入保温货柜+独立维修通道、腹部三点起落架、固定散热优先。先核维修可达、装卸方向、满载重心、起落架收纳与门梯扫掠；不把8个草模柜位当冻结容量，不先做展开散热翼 |

| ART-FUT-SHIP-S02 雨燕 | 阶段7A第二，**概念v1已确认**；[现有v1源与候选细节](../../Starship-Interior/artifacts/ship-concepts/swift-s02/README.md) | 低、窄、后掠小翼保留，复用现有概念；后续分主壳/玻璃/小翼/货盖/乘员门梯/起落架及货舱内小冷藏柜 | 候选：背部货盖+尾部小货门/折叠升降台、侧门短梯优先，腹部爬梯备选；小冷柜占实际货位。先验证无站台装卸、翼尖起降包络、门梯与升降台互不干涉；不先按草模封死低船身高度 |

| ART-FUT-SHIP-SHRIKE 伯劳 | 阶段7专业护航，**等战斗合同** | 先一张与K-01/雪鸮/雨燕同比例的职责剪影；后续武器挂点、可维护设备与防护分区 | 阶段4玩法先证实护航用途；不能只增加炮数或复制大船缩小，不提前做完整内饰 |

| ART-FUT-SHIP-ALBATROSS 信天翁 | 阶段7勘探，**等测绘小样** | 传感/观测功能的概念布局；后续传感器、天线与采样设备最小套件 | 探测范围/遮挡、数据获取与回港收益先成立；展开设备需要碰撞与扫掠接口 |

| ART-FUT-SHIP-PELICAN 鹈鹕 | 阶段7B第一艘中型，**等轻型专精验收** | 先运营/货运分区与单层可走动方案；后续一个完整可验船体，再决定是否双层或搭载艇 | NPC岗位、大宗合同、中型泊位、全船装卸路径先验证。双层/穿梭艇是候选，不提前承诺120U或可收纳整艇 |

| ART-FUT-SHIP-STORK 鹳 | 阶段7B工程用途，**远期储备** | 只留职责剪影与工具模块提案；工程作业成立后拆资源单 | 先有维修/施工对象、工具状态与碰撞接口，不堆无玩法的机械臂 |

| ART-FUT-SHIP-EGRET 白鹭 | 阶段7B客运用途，**远期储备** | 只留客货/乘员分区提案；客运成立后做最小乘客区 | 乘客归属/上下船/岗位与安全空间、结算恢复先定；不先做整套豪华客舱 |

| ART-FUT-SHIP-SKIFTS 港区/接驳艇 | 阶段2可选陈设、阶段7接驳候选，**等实际任务** | 可共享家族语言，按任务先做外观；与阶段4敌方截击艇分开编号和用途 | 港区陈设不隐含可驾驶/可进入；中型搭载先核母船舱口、完整收纳与接驳规则 |

| ART-FUT-SHIP-PARTNER 重型伙伴 | 阶段7以后，**远期储备** | 合同对象外观、泊位/补给挂点、必要远近LOD，不先造全内饰 | 护航/补给任务范围确定；不可拥有时不做驾驶舱/购买按钮 |

| ART-FUT-SHIP-CAPITAL 主力/巨型 | 远期叙事，**只登记** | 叙事距离所需剪影/局部访问段；另有任务才制作 | 世界观身份与访问范围先定；不承诺全舰可走、舰队战或玩家拥有 |

### 每批交付如何节省后续工作

1. **概念批**交职责、同比例三视/主要视角、功能分区、候选门口/维修/机构空间和未定项；雪鸮/雨燕引用现有图，不重复出已确认方向。没有安装尺寸时不交“最终”FBX。

2. **Codex接口批**先给稳定ID/版本、坐标单位/正面、挂点、可见/可走/碰撞边界、门梯/收放全行程、材质槽、状态/事件以及经目标硬件验证的LOD/纹理预算。未给出的尺寸不得猜成工程承诺；换船/容量/船员/新模块的保存由代码验证。

3. **Claude制作批**分可独立替换的小包：可编辑源、分件FBX、材质/贴图、LOD、独立碰撞建议、机位对比、清单/哈希与未验证项；动态文字留空面和唯一朝向契约。渲染网格不自动继承碰撞，精确凸包需点云/三角索引一致、闭合凸性及原保护区证据。

4. **复用与差异**标明哪些是现有资产原样引用、哪些新增/替换，沿用引用带SHA；只把可真正互换的家具/设备做成套件，不强迫不同船复用同一布局。材质风格保留工业感，发光不代替真实照明；返修旧包保留，新版本另交。

5. **验收后接入**：Codex核身份/几何/接口/碰撞/独立档，GPU空闲再核透明、文字遮挡、接缝与LOD；每次建议附位置、影响、最小修改和复验方式，区分阻塞与可选美化。所有包先交staging，不直接覆盖Unreal/Unity，也不改个人存档。

## 玩法优先资源队列（MAIN-143，2026-10-24）

用户要求尽快奠定基础玩法，允许美术暂缺；本队列配合[总体策划第12.2–12.4节](总体策划.md)，不另建美术台账。当前游戏资源继续用，缺件由代码提供可读文字/现有图标/测试灰盒回退。**资源缺失不能阻断接单、结算、维修或读档。** 表中是交付顺序与规格成熟度，实际领取/交付/返修/接入状态记录在共享日志；本次仅登记需求，没有给Claude软件发送消息。

Claude当前两件外壳接缝返修保留，先完成正在制作的批次；不扩大为整船重做。该批次不阻塞Codex的阶段1A–1E。原MAIN-142资源检查结论仅覆盖原批次，不等于第三轮新增两件或返修已通过。

| 顺序 / ID | 服务的玩法与最小交付 | 缺资源时如何继续 | 制作就绪条件 |

| --- | --- | --- | --- |

| 1 / ART-GP-001 | 订单/航次/结算状态小图标：普通、冷链、大宗、地区补给、已知风险、已完成、受损；沿用已交HUD风格 | 现有HUD中文字标签与图形，订单功能完整可用 | 当前批次后可做图标；菜单尺寸/内容布局由Codex先定，不重做整套HUD |

| 2 / ART-GP-002 | 五类货物辨识：water、food、medicine、ore、parts的图标；可选同现有箱面的可替换货签 | 现有货箱+清晰文字，品质/所有权/数量都由规则显示 | 图标可制作；MAIN163已提供真实挂面revision1，正式P2/P3资源按顶部契约交付；箱体不改，GPU验收待完成 |

| 3 / ART-GP-003 | 地区客户/事件表现：一个客户徽记及短缺、恢复中、已恢复的终端状态图 | 已有订单/市场页地区简讯提供文字回退 | MAIN-146逻辑ID与状态已明确，显示槽/尺寸仍待界面验收；不打断当前004返修，不提前造整站或NPC |

| 4 / ART-GP-004 | 升级与维修辨识：货舱扩容、保温、可靠性图标；如确有需求再做原设备上的状态面板 | 既有升级列表、仪表和冷链告警；效果直接由规则生效 | 三升级图标可复用前两批语言；实体面板必须已有尺寸/挂点；不改变灯光告警绑定 |

| 5 / ART-GP-005 | 一个地表港：着陆台、登船连接、货运服务点和远景轮廓的最小模块 | 固定尺寸灰盒港完成自动下降、着陆、通行和交付 | MAIN155首港CPU灰盒流程已通过，按下方技术接口独立交付；画面和玩家体验未验，不做城市漫游 |

| 6 / ART-GP-006-NPC（远期占位） | 一名轮机员：角色及待机、行走、转身、维修、受阻反馈的最小动画集 | 简单角色代理实际寻路到岗、维修和汇报；暂用文本对话 | 阶段3任务循环及骨架、胶囊、手部目标、动画事件接口冻结后制作；不先批量做船员；避免与本轮星系参照006重号 |

| 7 / ART-GP-007 | 一次自卫遭遇：一个对手轮廓、玩家武器显示件和可辨命中/损伤提示 | 测试网格、清楚的目标标记和命中反馈完成战斗逻辑 | 阶段4锁定尺寸、武器挂点、射界、目标碰撞后制作；不先做舰队和复杂爆炸包 |

### ART-GP-005B 矿港最小资源缺口（MAIN-156，2026-10-25；CPU接口通过，未验画面）

MAIN-158工业状态补充（2026-10-25）：启明加工线逻辑接入，状态为可加工/缺矿料/备件充足暂停，复用现有ore、parts图标和地区详情文字。无需改005/005B当前交付或制作工厂场景；未来若交终端屏面，保持数字、产量和状态可由代码填入，勿烘焙“常亮生产”或固定库存。启明工厂可视设备/远景只是后续可选资源缺口，须另定挂点包络后制作，不作为本轮玩法前置，不自动派发新美术任务。

MAIN-157生产接口补充（2026-10-25）：已接备件/耗材、食品、矿料三库存，缺料/仓满停产，合同补给和矿料外运。现有委托页「地区详情」用中文动态显示库存、上一周期/累计产出、预留和停产原因；不新增待制作前置条件。005B服务台若需要状态显示，交付空白可读显示面及其锚点/朝向，数字和状态由代码填入，不把库存数字或「始终生产」烘焙进纹理。原服务台交互、碰撞、装卸/起降包络不变，不新增采矿按钮或活动机械；005农业港当前批次不改。美术仍仅交staging，Codex另验另装。

新地点 `mine_surface / 石脊矿港` 是已运营矿场的有限货运港。复用005青禾港的K-01局部坐标、140m×120m地坪、门梯/货梯/搬运车通道、服务台及完整起降净空接口；**不改005正在制作的文件，不将青禾农业设施改成矿场**。矿港逻辑锚点(4200,-650,-4200)m，对应UE(420000,420000,-65000)cm；地点变换由代码维护，美术交付仍使用局部原点。

缺口清单按依赖顺序：矿港地坪与导引、货运服务台可视外壳、外围矿料堆场/设备剪影、封装矿料的可替换货签。只需看出“正在运营的矿场”，无需矿井可进入、主动采掘、NPC、车辆AI或新装卸动画。现有Cube灰盒和中文合同信息负责功能回退；不用美术资源模拟未实现的操作。备件补给8U来自启明，矿料外运12U送启明，食品8U来自青禾；三项为客户合同，不是玩家自由库存，不能添加可交易矿石的假按钮。

交付独立目录 `Starship-Interior/artifacts/gameplay-art/ART-GP-005B/staging/`，提供源文件、必要FBX/材质、单位/轴心/边界/NoCollision说明、manifest与SHA。由Codex验收后安装，不直接覆盖Unreal或Unity，不改Claude的005农业港概念。当前只登记资源缺口和复用接口；GPU外观、玩家节奏未验，不宣称此轮美术已交付。

CPU证据：`../Automation/Evidence/MiningPort-20261025/mining-port-verification.json`，第二港115项/26次重开、9条物理通行，六段往返和跨港路线通过。矿港地面同为局部Z=-165.500012cm，服务台和船体包络与005实测相同；美术需遵守下面的详细净空和NoCollision约束，不得拿此次CPU通过替代资源或画面验收。

### ART-GP-005 首港灰盒技术接口（MAIN-155，2026-10-25）

首港CPU流程已接入，当前ID `agri_surface / 青禾地表港`。Claude的03d045a概念作为视觉参考保留，尚未安装；不是已验收的工程资源。本段用于独立准备最小港区资源，**不覆盖Unreal Content/SourceData、Unity或现有船体**。下方MAIN154段落保留历史，尺寸以本段为当前技术基线。GPU和玩家对尺度的反馈尚未取得；如需改下列接口先提变更，不能边做模型边移动航点/碰撞。

- 单位/原点：Unreal厘米，X朝K-01船首，Y朝现有登船侧，Z向上。局部(0,0,0)是着陆时船体参考原点，绝非地面。世界锚点由代码持有；逻辑米坐标(-4800,-800,-4400)映射为UE(440000,-480000,-80000)cm。

- 地坪：140m×120m，局部X±7000、Y±6000cm，地表Z=-165.500012cm（可视制作用-165.5）。灰盒厚50cm，四边矮护栏高200cm，均由Codex的运行时UBoxComponent提供碰撞。美术网格NoCollision；不得导入自动凸包或随模型替换它们。只做港区局部，无全行星地形/自由漫游。

- K-01起降包络：收拢舷梯与货梯、展开起落架时的实际组件合并盒min(-1243.0001,-641.9717,-163.5000)、max(1067.8000,641.9715,411.2862)cm。底面距离地坪2cm；它含有效碰撞和可见船体，不能删轮脚或放宽碰撞来通过。展开舷梯的地下支撑不属于飞行包络，但依然保留在地面通行碰撞中。此规格只对应当前K-01，雪鸮/雨燕继续等7A，不能套用。

- 起降保护：从局部(-30000,0,12000)cm进近，先对位到(0,0,12000)，再垂直着陆；起飞反向爬升/离场。旋转完整扫掠由代码检验，不能按中心线布置贴近船壳的灯柱或棚梁。视觉件即使NoCollision也不得侵入这一通道或挡住驾驶舱。

- 登船/货运：使用现有船侧门、舷梯、货梯和搬运车，不加第二套接口。船侧外舷梯、货梯及搬运车通道约在登船侧Y=300–3000cm范围内；这是保留区提示，实际验收以原机构全行程、货物扫掠和9条通行证据为准，不能把粗区域当最终造型间隙。不得缩窄门净空、移动门轴或让装饰栏杆穿过搬运车。

- 服务台碰撞：中心(520,1200,-70)cm，半尺寸(35,40,95)cm；交互正面(-X侧)取样点(483,1200,10)，法线(-1,0,0)。角色站位约(350,1200,-165.5)cm可瞄准按E，真实墙体会遮挡、离轴会隐藏提示。铭牌保留运行时文字/深度遮挡，中文不要烘死在低分辨率贴图中；交互锚点仍由Codex维护。

- 本轮合同：启明→青禾8U农业备件与生活补给、青禾→启明8U食品回运。灰盒阶段没有自由贸易市场或改装设施；不要做成能交易/维修/招聘的大型城市服务厅，不制作还没接入功能的假按钮。

第一批交付仅含地坪可视模块、服务台外观、必要的登船/货运引导、外围农业设施远景轮廓；工业、实用、有限维护痕迹。暂缺资源时原Cube灰盒和HUD文字仍可完成流程。交付可编辑源、必要FBX/材质纹理、manifest及SHA，明确轴心、单位、每件边界、NoCollision、对齐参考。使用独立 `Starship-Interior/artifacts/gameplay-art/ART-GP-005/staging/`，由Codex检验并增量安装；不直接写工程、不重导整船、不修改用户存档。该路径是交付约定，不代表已创建资源或已给Claude软件派发任务。

证据：`../Automation/Evidence/SurfacePort-20261025/surface-port-verification.json`含真实包络、9条物理通行、完整往返及10次重开；72项均为NullRHI。GPU材质/亮度、文字实际可读性和人工节奏仍未验收，不能拿灰盒CPU通过当美术通过。

### ART-GP-005 阶段2A接口预备（MAIN-154，2026-10-25；仍未可制作）

代码已提供按港口ID显式启用的起降路径：接近点→停机点上方→垂直着陆；离开时垂直爬升→离场点→原航线。逻辑坐标沿用米、Y向上，表现层映射为Unreal厘米 `(-Z, X, Y) × 100`。停机点表示整船参考点，**不是地面、轮脚接触面或船体底部**。目前只在独立测试档中用原地点坐标作锚点，正式三站未改造，菜单未新增目的地。

进入制作前，Codex还须冻结实际地表港ID、起降方向与高度、K-01完整旋转包络、轮脚/门梯接地关系、登船与服务点净空；并提供覆盖整船和门梯的扫掠碰撞检查。现接口传入两段位置，后续调用方必须使用涵盖旋转的保守船体包络，不能用中心点射线代替。缺配置/净空策略或路径受阻时拒绝移动；自动测试的通过不代表真实碰撞已通过。

本轮不提供最终尺寸或启动Claude制作。合成夹具的120m高度、300m接近距离及速度用于验证状态恢复，不作为建模规格；正式地点配置以后必须随存档兼容规则稳定维护，不能任意改路径后让在途旧档穿越新几何。雪鸮C-03仍待阶段7A，不能套用K-01此接口的未来实测包络。

### 首批可制作资源的契约

- ART-GP-001/002是静态2D资源，沿用当前已安装HUD的青色/琥珀/深底体系与现有字体许可；类型不能只靠颜色区分，始终搭配运行时中文标签。文案、金额、品质、倒计时不得烘焙在图里。

- 单图交付可编辑源与透明PNG：128×128主图、64×64小图；分别检查32/24逻辑像素下辨识，不用发光细线承载必要信息。颜色/透明通道遵循现有HUD导入配方；新美术不得改变按钮点击区域或字体渲染规则。

- 绑定使用稳定语义键，例如`contract.relief`、`contract.medical`、`contract.bulk`、`contract.greenhouse`和`good.water/food/medicine/ore/parts`。这些是新资源的设计键，当前未接入代码；不能擅自重命名现有存档ID。

- 预览包含深底/浅底、正常/禁用/选中状态及720p/900p/1080p布局样例；样例不是实际Unreal验收。文字需要真实深度遮挡的实体标牌不能拿屏幕UI材质替代。

- 菜单大改、实体模型与动画不混入这两批。具体性能预算在真实载体确定后给出；不能只为写表编造面数上限。

### MAIN-152：玩法图标已接入并通过开发候选验收（2026-10-25，未发布桌面）

已按MAIN151有效映射增量导入17个64px白色alpha纹理至`Content/Wayfarer/Runtime/GameplayIcons152/`，安装源身份保存在`SourceData/GameplayIcons152/manifest.json`。中文标签保留，显示为24逻辑像素；类型使用轮廓区别，选中/禁用沿用既有tokens。图像不接收鼠标命中、不改变按钮回调，未知键或缺纹理直接显示原文字，不用白方块替代。

绑定现有五类委托、五种货物、三项升级，以及航次风险说明、结算、条款锁定和冷货损失说明。风险图是风险说明入口的视觉标记，不等同于当前已故障；锁定/货损根据原Session/ColdChain只读状态显示，不改变规则或保存格式。`meadow_return`暂无专用图，继续文字回退；003客户/地区四图仍为草稿，未安装，暂不追加美术制作。

已通过编译、封包、68项NullRHI客户端检查及完整Shipping0–9的300项检查。货损提示增加独立阈值刷新，避免货物开始受损时要切页才出现；实际Slate合成档测试确认首次更新、品质继续下降不重复重建、原状态恢复。已逐图检查新一轮720p/1080p共24张账本、委托、贸易、升级及缺图视图，以及1600×900装货锁定／卸货风险页。实际封包64px纹理、24逻辑像素布局与着色检查通过，图标不挤压中文，选中/禁用正常；滚动后内容可达，缺图回退文字及真实报价按钮仍可用。缺图测试由固定入口向实际回退分支提供null，不是删除封包资源。

14:14的Discovery占用中断记录保留；用户要求继续后，在低GPU负载下复用同一候选重新完成整轮验收，14:32正常退出。新的600.04秒渲染长测完成18趟加速货运／55次同世界读档，对象未持续累积，未合并旧中断测试的计数。独立候选`Unreal-Candidate-20261025-140105-9b21c2af`验收通过，桌面仍保持MAIN141。资源返修与本轮接入验收均关闭，不新增Claude返工任务；经营侧栏仍偏文字密集，真人操作节奏、更多DPI/宽高比和时序闪烁没有据此宣称全部通过。证据：[接入验收](../Automation/Evidence/GameplayIconsIntegration-20261025/acceptance.json)、[逐图检查](../Automation/Evidence/GameplayIconsIntegration-20261025/visual-review.json)。

### MAIN-151：ART-GP-SOURCE-148返修复验通过（2026-10-25，资源级；未安装）

已独立复验Claude提交`7bb78b2`所交`ART-GP-source-fix-main148/`，manifest `e80caac1…`。**MAIN-148的7件编辑源一致性与3项墨迹框记录返修关闭**，可以作为后续增量接入的资源基线；当前没有安装、封包或更新桌面，003仍按草稿处理。

- 完整目录49文件＝47个manifest载荷项＋manifest＋SHA清单；48条SHA通过，三个原批次manifest及原组合映射身份正确。此前173个交付文件逐字节未变，没有覆盖原件。

- 用独立sharp/librsvg CPU渲染7件SVG及4件对照图标的128/64/32/24四尺寸，未运行作者脚本。7件128px轮廓重合率98.48%–99.82%；原矩形、圆环、中心孔差异已解决。24px阈值掩膜会放大抗锯齿差异：齿轮82.22%与未变对照food83.44%相近，保温弧端有1px阈值边界差；已结合32px和放大图确认不属于原先的结构错形，不能只凭IoU判返工。锁定SVG的128px顶边阈值采样比PNG多1px（0.1875单位），几何顶部仍为2单位、现交PNG留白合格，作为栅格器边缘差异保留记录。

- 5件共20个PNG保持原字节；锁定／保温共8个PNG只作已声明的弧端修正。实看原PNG／新PNG／独立SVG在深浅底24/32px并排，以及作者正常／悬停／选中／禁用样例：轮廓、重量与语义保留，接受保温弧墙延长5°的处理，不再要求恢复旧端部疙瘩。

- 3个墨迹框按128px、alpha≥128重测相符；`inkCoverage_128`是alpha加权覆盖率，不是阈值二值面积。组合映射增量7键及其余10键的文件、哈希、着色、运行时键和文字回退均核对通过。

接入时用本返修7键覆盖组合映射中的对应资源引用，其余保留004两件已通过的留白修正；003四件不随映射增量自动接入。正常状态始终配中文标签，浅底使用深色着色；客户徽记建议≥32逻辑像素。Unreal实际DPI／缩放过滤、界面绑定与完整交互仍须接入后单独验收，本轮CPU图不得当作游戏实机图。

证据：[复验结论](../Automation/Evidence/GameplayArtRecheck-20261025/review.json)、[独立前后对照](../Automation/Evidence/GameplayArtRecheck-20261025/independent-before-after.png)、[合成映射检查产物（未安装）](../Automation/Evidence/GameplayArtRecheck-20261025/effective-mapping.json)。本轮不改Claude交付、游戏资源／代码／碰撞／存档／Unity备用，不发送Claude消息。

### MAIN-148：历史图标验收与返修（2026-10-25；下列源问题已由MAIN-151复验关闭）

最新003草稿（manifest `46199a55…`）与004两件留白返修（`61e4cb03…`）已独立审查。五个相关目录共173文件、168条SHA全部匹配；组合映射17键的文件、哈希、颜色tokens和文字回退正确。替换旧004的两件后共21个有效图标，128/64/32/24 PNG均为白色RGB＋alpha，实墨留白符合当前标准。**文件完整不等于整批可安装：以下7件编辑源仍需返修。**

**通过的部分**：`upgrade.hold`左右实墨2.06–21.94、`upgrade.reliability`上下2.06–21.94（24单位网格），SVG/PNG一致，24/32px视觉重量保留；这两件返修关闭，不重做。003的`client.meadow_coop`与`region.shortage/restoring/recovered`键、透明、留白和供需语义正确，沿用工业HUD语言，按草稿通过。客户徽记24px麦穗细节较密，建议实际槽位≥32逻辑像素并配文字；如最终必须24px，再另交简化款，不先重画。关系/运输链继续文字回退，不属于本次漏交。

**返修 ART-GP-SOURCE-148（仅编辑源一致性）**：

| 批次 | 语义键 | 独立回读发现 |

| --- | --- | --- |

| 001 v2 | `contract.relief`、`contract.bulk`、`contract.cold_bulk` | 箱体描边和内外边界不一致；SVG实墨框相对PNG偏约0.94–1.13单位 |

| 001 v2 | `status.damaged`、`status.terms_locked` | 箱体/锁轮廓描边不一致，最大小尺寸边界偏约0.94/1.13单位 |

| 002 v2 | `good.parts` | 齿轮中心孔/圆环的内沿不同，外包围盒相同仍不能代表形状相同 |

| 原004 | `upgrade.insulation` | SVG圆环/温度计与PNG不一致；SVG横向实墨1.50–22.50，PNG2.44–21.56 |

独立librsvg回读与实际交付PNG在24px并排后确认差异，并非仅凭IoU判错。旧生成器用Pillow向内rectangle/ellipse描边，而SVG采用居中描边，造成重新导出外形变化。保留当前PNG的已认可轮廓、笔画重量和留白，以统一几何或统一渲染链修正相应SVG并重导四尺寸，不能靠全图缩小掩盖问题。004原hold已由通过的返修替代，不再次返工；其余未点名资源不改。

另更新001三个过时`inkBox_units`：`contract.medical`实际[3.375,2.0625,20.625,21.9375]，`contract.greenhouse`[3,4.875,21,21]，`status.terms_locked`[3.9375,2.0625,20.4375,21.9375]（128px、alpha≥128换算24单位）。这些是测量记录差异，PNG并未越界；返修后重新测量记录，更新受影响manifest/映射/SHA。

返修单独交`Starship-Interior/artifacts/gameplay-art-b0/staging/ART-GP-source-fix-main148/`，引用原完整manifest SHA，附仅变更件清单、独立SVG回读对照、24/32px与深浅底预览，以及组合映射增量。保留全部旧交付，不改Content/SourceData/运行代码/Unity/存档，不重做003或扩大菜单。先读取共享日志确认没有更新结论再领取；此处只登记任务，Codex未向Claude软件发送消息。

正常态颜色在现深底对比约6.44–11.60，禁用灰为刻意弱化，不作为缺陷；浅底沿用预览的深色着色，不能直接照搬深底浅色token。CPU设计预览不等于Unreal实际DPI、点击区域、遮挡或时序闪烁验收；003显示槽尚未冻结，本轮不安装、不封包、不更新桌面。

证据：[独立验收报告](../Automation/Evidence/GameplayArtReview-20261025/review.json)、[PNG与SVG小尺寸对照](../Automation/Evidence/GameplayArtReview-20261025/independent-source-check.png)。173交付文件再次哈希均未变；本轮无引擎/GPU/窗口/输入，个人档与Unity备用未访问或改写。

### MAIN-145：历史返修指令（004两件已通过；当前返修以MAIN-148为准）

先读仓库AGENTS/CLAUDE入口、`Starship-Interior/docs/并行开发.md`顶部MAIN-145及ART-GP交付记录，再读本段。最新`156c8d3`已经交付001/002第2版，包含`contract.cold_bulk`和`status.terms_locked`；两件不用重做。001 manifest `00f88aef…`、002 `2574b6e2…`、004 `5ce61755…`仅核对了交付身份，仍待资源及Unreal接入验收，不能称已安装。

此前本段在复核旧交付后曾收窄到两件增补，Claude并行按较早规格完成了v2。本次以实际v2为基线，保留其文件，不要求撤回已完成的边距修正或重做001/002。尚未接入代码的完成状态统一采用现交付`status.completed`；映射文档保留`status.done → status.completed`的旧提议键对应说明，不必复制图标或再次改名，更不改任何存档ID。其余语义键保持。

**本轮只返修ART-GP-004的图标边距，并补接入映射：**

- `upgrade.hold`：保留箱子加两侧扩容箭头，收拢左右箭头，使包含描边的实墨落在24单位画布的2–22范围内。Codex读取SVG发现箭头端点1.8/22.2加1单位圆头描边，128px图alpha≥128的墨迹框约0.75–23.25，边距小于新标准。

- `upgrade.reliability`：保留盾牌对勾，调整上下边距至同一标准。128px图alpha≥128的Y范围约1.50–22.50。

- `upgrade.insulation`当前对应墨迹框约X2.44–21.56/Y3.19–20.81，不要求重做；001/002 v2资源和其余004图形保留。不得单纯把整个图缩得过小；比较24/32像素的辨识和三图视觉重量。CPU墨迹框只证明留白，不代替审美或Unreal验收。

保持已有24单位网格、2单位圆头笔画、白色RGB＋alpha、运行时着色，以及工业风青色/琥珀/深底。返修交可编辑SVG和128/64/32/24透明PNG；不烘焙等级、价格、增益或中文，不改HUD布局、按钮区域、文字渲染或玩法。附修改前后小尺寸并排、深浅底、正常/选中/禁用状态和现有720p/900p/1080p设计样例；全部注明“设计预览，非Unreal实机”。沿用已有字体和许可。

新文件单独交`Starship-Interior/artifacts/gameplay-art-b0/staging/ART-GP-004-fix-main145/`，不覆盖任何已交批次。manifest记录需求ID、原004完整manifest SHA、两件到文件映射、实际含描边墨迹框、尺寸/色彩/透明方式、逐文件SHA256、改动及限制；引用不变资源而不重复重导出。额外给一份001v2/002v2/004修正组合的映射说明，列运行时逻辑键、文件、着色、无资源文字回退，以及上述done→completed旧设计键对应；这只是交付文档，不修改代码绑定。

Codex独占运行插件、工具和策划接口；Claude仅制作资源和交付说明，在共享开发日志持续记录领取、文件占用、交付并保留他人记录。保留现有模型、碰撞、机构动画、玩法、存档与Unity备用版。后台静态导出，不启动引擎或GPU渲染、不占用鼠标键盘、不弹窗口；不直接覆盖Unreal Content/SourceData或正式包。ART-GP-003/005–007仍等待对应玩法规格；外壳返修维持独立批次。

此处保留历史两件返修契约，已由MAIN-148验收关闭；当前需要处理的是上方ART-GP-SOURCE-148，不重新执行本段两件留白返修。Codex未向Claude软件发送消息，未安装这批资源。

### ART-GP-003 阶段1C接口（MAIN-146；Claude草稿已交，尚未接入）

逻辑接口如下；执行MAIN-147期间，Claude已交003草稿（a87af0c）。MAIN-148已完成CPU资源/风格草稿验收，结论见上方；未安装，显示槽和实际像素仍待冻结。尺寸和槽位仍待界面验收，原004返修与组合映射保持。固定客户`meadow_coop`＝麦穗农业合作社，联络员林禾，地点`meadow`；合同`greenhouse`与`meadow_return`。地区状态键`shortage`／`restoring`／`recovered`；关系键`new`／`contributor`／`partner`；运输链`return_available`／`return_active`／`completed`不能与地区状态混为一张“完成”图。客户徽记及三状态图未来对应这些稳定逻辑键，不能以文件名驱动进度。

当前只用既有订单页、市场页的可读文字，不添加头像、场景NPC、站点模型或新交互。动态数量、库存、到站周期、收益和对话由代码显示，不烘进图。具体像素尺寸、布局和深浅底对比待1C界面验收后再冻结；该未完成项不阻塞地区玩法逻辑，不授权资源安装或引擎覆盖。

### 阶段1D维修表现接口（MAIN-147，仅登记，不新增制作任务）

本轮代码复用原工程终端和告警。动作键`cold_bypass`＝临时旁路（免费、推进目标上限100m/s、目标8°C），`defer_cooling`＝暂缓维修／关闭旁路；航次状态`response`为`bypass`／`defer`／`repair`。`repair`还需结合resolved判断，不能仅按该值画“已修好”（换芯后仍可能等待复测）。旁路不是修复完成，不应借用完成勾选图标或清除泵故障告警；所有数字/温度/速度/费用由代码动态显示，不能烘入纹理。

已有004三升级图标、001风险图标和001/002 v2交付保持，不返工、不替换、不自动接入。当前以文字回退满足1D；若之后确需旁路状态图，先经界面验收确定槽位与像素规格，再追加明确任务。此段不打断Claude正在做的美术，也不授权修改Content、灯光、碰撞或机构。

### 玩法资源交付规则

新玩法批次使用 `../../Starship-Interior/artifacts/gameplay-art-b0/staging/ART-GP-<编号>/`；旧freight-art-v132返修继续在原目录，不能把旧包重命名成新批次。本次只登记路径，不创建空资源或启动制作。

每批附：需求ID与基线、可编辑源、必要导出文件、逐文件SHA256、逻辑键到文件/材质槽的映射、单位/轴心/尺寸、变更清单、预览和已知限制。3D资源制作前还必须得到Codex给出的挂点、可动包络、碰撞/导航归属；动画列骨架、根运动策略、事件时间与取消/中断行为。

规则与表现分离：新件只能替换对应外观，不能替换权威设备/合同对象、碰撞或交互节点；不能靠动画结束回调直接扣钱、消耗维修料或发奖励。缺图标回退文字，缺模型回退旧件/灰盒，缺动画仍由逻辑状态可靠完成并明确提示；测试必须覆盖有资源和缺资源两种情况。

Claude逐批交资源，由Codex验收后增量安装。不得直接覆盖Unreal Content/SourceData、Unity备用工程或个人档；不得用重导整船改变原门梯/机构。规格尚未冻结的批次保持等待，优先做已明确且马上服务玩法的资源。历史freight交付边界见本文件下方，不能把其中“只在旧目录交付”推广到新ART-GP批次。

## MAIN-142 资源验收与返修（2026-10-24，未安装）

验收c33cf5c / 17:52交付，manifest `998673ad6cf5700be70edcbaa315995735bb92370d22a697efd1170282dd6f26`。范围为8块新增标牌、11件舱内支架/管路、12件外壳附件；原已安装21牌和HUD保持。**最新结论：基础资源检查通过，ART-REQ-004已于19:48交付版独立复验解决；可进入后续Unreal接入验收，尚未GPU/发布通过。** 现有MAIN-141桌面、Unity备用和个人存档未动。

证据：[完整审查](../Automation/Evidence/ClaudeArtReview-20261024-190029/review.json)、[独立FBX检查](../Automation/Evidence/ClaudeArtReview-20261024-190029/fbx-independent.json)、[视线/两门采样](../Automation/Evidence/ClaudeArtReview-20261024-190029/focused-independent.json)。451交付文件与452 SHA条目复核；31件27,181三角形，实际FBX尺寸、轴心、材质槽、完整XYZ顶点与编辑源匹配，无退化面；管口与原环顶点最大误差约0.011mm。两扇门各51个开合位置的源契约几何采样未碰到新件，不能代替实际运行与连续扫掠。预览保留原轮廓，支架与管端补全改善悬空，外壳点缀克制；不据Blender光照评价Unreal亮度。

### ART-REQ-004（已通过资源复验）：PERSONAL抽屉标牌近看被把手挡字

**返修复验通过（Codex，2026-10-24）**：确认106756b/19:48交付，manifest `b1edc1c5987fdc427e7a4b0d71aba8b38436c2d6e5f49509fdd0ad74c03fc080`，SIGN_Personal FBX `ac81251cb583b6a5f4e7100c66cd9185ad51ccdb5c993638b4140d0694c03057`。牌在同一面板上移到把手上方，中心高43.8cm；轴心、文字/字高、762三角形、材质槽及隐藏目标不变。整包473文件/474SHA校验通过，另51个FBX与上轮逐字节一致；不接入未交付的work/ext3外壳倒圆试验。

Codex独立重新导入FBX，对原源几何打每个字形三角面中心的面积加权射线：原失败站位73.9%→100%；0.7/1.0/1.5/2.5m、左右各0.5m及旧1.5m共8个正面视点均100%，背面0%。实际FBX与编辑源XYZ匹配，无退化面、异常宿主相交或共面，贴板间距约0.5mm；两个外壳聚合网格虽包围盒涵盖此点，精确三角面相交均为0，不能把粗盒当穿模。独立两张CPU无光照诊断图已目视确认把手上方的完整文字，未假称Unreal灯光效果。

证据：[复验报告](../Automation/Evidence/ClaudeArtRecheck-20261024-195837/review.json)、[固定失败站位修复后](../Automation/Evidence/ClaudeArtRecheck-20261024-195837/same-failed-view-geometry-only.png)、[0.7m近看](../Automation/Evidence/ClaudeArtRecheck-20261024-195837/near-0.7m-geometry-only.png)。本返修项关闭，无新增Claude返工项；原发现/初版证据保留如下。未安装新资源或更新桌面，真实Unreal材质/光照/闪烁及完整机构运行仍按下方接入门禁验收。

- 原返修范围（已完成）：仅新增 `SIGN_Personal`；源标签 `part_01423 / n01438`，遮挡物 `part_01300 / Kestrel/HabitatMesh_1321 / n01321` 为抽屉把手。

- 站姿眼高1.65m、正前方1.0m低头看，独立逐字形三角面中心射线按面积计仅73.9%笔画可见；1.5m为100%。近视点UE厘米 `(180, -75.85, 165)`，看向牌面中心；源静态BoxCollider胶囊检查未发现相交，脚下为原地板。不是包围盒命中推断。地面稳定/路径可达仍待引擎验证。

- 独立图：[1.0m被把手遮住](../Automation/Evidence/ClaudeArtReview-20261024-190029/personal-standing-1.0m-geometry-only.png)、[1.5m对照](../Automation/Evidence/ClaudeArtReview-20261024-190029/personal-standing-1.5m-geometry-only.png)。这两张是Codex根据实际FBX和原几何生成的CPU无光照诊断图，只证明遮挡，不是Unreal最终材质或灯光效果。

- 优先在现有外露安装面内调整这块新牌的布局/安装位置，保留现有深底浅字和可读字高；不要移动把手、抽屉、床铺、碰撞、交互/动画节点，不能关闭深度遮挡或让字漂浮在把手前。若原面无法同时兼顾，交最小安装面方案及真实站姿证据再定。

- 交付修订的这一件FBX/编辑源、manifest/差异SHA与1.0/1.5m站姿、正面/背面证据，其他30件保持几何不变。资源继续放原staging，不能直接覆盖Unreal/Unity。

### 不作为返修缺陷的发现与后续接入门禁

- `SIGN_HabitatHeader`旧1.5m视点约18.1%笔画被 `part_01311`挡住，但该点与两个既有碰撞体穿入约7.6/8.1cm，不能据此宣称正常玩家视角失败；2/3m正面清楚。接入时仍检查真正可站立路径，不移动终端/床/碰撞来迁就测试。

- 左右接缝与维修盖板存在相交，0.2mm内共面的4个采样面均朝壳内，不判外露闪烁。尾部警示带相邻独立封闭色块焊接后边计数增加，也不直接判破面。外露面和时序闪烁仍需Unreal真实镜头。

- 旧预检要求材质字典完全相等，遇新增4别名停止；已保留失败和原工具，改为原10配方严格不变、新别名仅允许ShelfDark→mat_0250、PipeTan→mat_0012、CargoPipe→mat_0134、MetalRail→mat_0002并复核颜色/粗糙度/金属度。更新后预检通过，未改生产材质。

- 只增量接入8牌、11细节、12外壳件；交付里17个已装牌FBX只是重新导出，禁止整包覆盖已修好的21牌。运行绑定/碰撞/灯光与原资源保持；4新灯罩用既定单面深度材质、灯罩段不投影，灯具和RCS目前只有外观，不自动加闪烁、光源或推力。

- 安装前/独立候选需补实际材质槽绑定、机库光照、HOME热点、PERSONAL返修、驾驶位/泵组可读性，以及接缝/灯点/管路的TSR移动镜头、VSM阴影、门梯/起落架/货运全流程。尚未做这些验证，不把本次资源审查写成整包通过或桌面已更新。

## 后续第三波接入预检（MAIN-138 等待期间，未安装）

已运行固定只读工具 `Tools/Review-FreightDelivery.py`，核对当前13:13 manifest `a7faae55…` 的286个文件、8个新增标签的源节点/轴心/隐藏目标和材质配方。完整证据：[预检报告](../Automation/Evidence/freight-third-wave-preflight-20261024-141512.json)。工具不启动引擎、不导入资产、不读存档；只在Automation/Evidence输出报告。交付内的挂接、FBX回读与可见率属于Claude的Blender报告，不能写成Codex已做Unreal验收。

| 新件 | 原文字（仅隐藏） | sourceId | 后续实机重点 |

|---|---|---|---|

| SIGN_ConsoleComms | `text_part_01251` | `n01272` | 源数据坐姿100%，3m正面78.9%；重点看真实坐姿与单面深度遮挡。 |

| SIGN_ConsoleManeuver | `text_part_01249` | `n01271` | 源数据坐姿100%，普通正面87.3%；重点看真实坐姿，不用移键盘/仪表解决。 |

| SIGN_CoolantPump | `text_part_01724` | `n01720` | 牌底约53.5cm、泵座后仰5.2°；验收站姿低头和维修交互入口。 |

| SIGN_Galley | `text_part_01350` | `n01369` | 用12:57后的深牌浅字版本；旧说明的近黑墨方案已过期。 |

| SIGN_HabitatHeader | `text_part_01381` | `n01398` | 交付数据1.5m正面仅84.8%可见，3m为100%；先核实近处挡物，再判是否需要返修。 |

| SIGN_Home | `text_part_01313` | `n01333` | 床头灯热点下检查牌底和浅字对比，保留PlateDeep。 |

| SIGN_Personal | `text_part_01423` | `n01438` | 牌底约24.7cm；必须从真实站姿低头检查，正对牌的离地相机不足以验收。 |

| SIGN_Thermal | `text_part_01732` | `n01727` | 用最新深牌浅字；检查货舱普通行走视角。 |

安装时必须保留本轮已修好的21件：只新增这8件，把运行标牌数从21改29；已有10种材质配方完全相同，不重写它们。交付包另外17个已装FBX的SHA不同，不能因为最新版manifest列了29件就整体覆盖。新件轴心误差<0.01cm，旋转0、缩放1；只新增NoCollision/不继承模型碰撞/不投影/不导航的显示组件，禁止改门梯/泵座/驾驶台/交互节点。

新增隐藏旧标签：`text_part_01087`、`01223`、`01372`、`02566`、`02594`、`02608`、`02650`（后六项同text_part_前缀）。都是无网格、无自带碰撞的文字节点；与24个动态舱内文本的隐藏列表无交集。原4个退役标签继续隐藏，本轮额外隐藏的重复E提示`text_part_02562`、`text_part_02646`也必须保留，未来退役列表合计13项，不能用交付11项直接覆盖。DC24两块和P01/P02/P03五块保持。

挂接与共面报告一致性检查通过；以上可见率低于100%的视角是待复验项，不直接判模型失败或“全部清晰”。不覆盖当前已锁定21件候选资源/桌面入口，先完成当前21件+HUD的GPU验收再单独接入第三波；不向Claude发送未经请求的消息。

## MAIN-138 接入回执（2026-10-24）

已接入01:38 manifest `00a0050d…` 对应的21件标牌及HUD资源，并定向替换13:13 manifest `a7faae55…` 中四块Filter/Power帽盖及新增PlateDeep；其余17件保持原已安装版本，第三波八件未接入。完整SHA与合并清单见 `Automation/Evidence/freight-caps-source.json`。实现、固定自动检查、实际GPU/Slate截图和桌面发布已完成，人工Play意见尚未收集。原交付目录不改写，使用任务备份内锁定快照；Claude后续交付不会被旧快照覆盖。

实际证据：[15机位及流程验收](../Automation/Evidence/ShippingAcceptance/20261024-152632-0c5d1d74/review.json)、[HUD](../Automation/Evidence/ShippingAcceptance/20261024-145135-a4a21260/phase-0.png)、[舱内标牌](../Automation/Evidence/ShippingAcceptance/20261024-152632-0c5d1d74/signage-0.png)。新牌不参与碰撞、不导航、不投影；原玩法、机构和灯光保持。原244文件及后续286文件交付校验、几何/材质/三字重导入记录位于 `Automation/Evidence`。Filter/Power四牌有74/75挂接采样（边缘一处未命中），无<0.3mm共面；Airlock粗包围盒到门扫掠距离为0，不把粗盒当精确穿模判定，已结合新牌NoCollision、原机构通行和实际视角核验。生活区及泵组等第三波八件已另行交付，尚未纳入本轮验收发布。

接入时发现StaticMaterial数组结构副本赋值未写回，导致32槽落到WorldGridMaterial；这是Codex导入问题，已改为mesh.set_material并在独立进程验证重载，Claude源资源不需要返工。后续标牌更新可通过固定Run-Headless.ps1 -Task VerifyFreightBindings复核实际材质引用，不只检查槽名。

本轮没有向Claude追加制作任务，也没有改其正在处理的源文件；后续美术仍按以下资源先交付、Codex验收的边界进行。

## 1. ART-REQ-002：维修标牌与浅底字的对比度（延续）

当前实机证据：[货舱望向维修区](../Automation/Evidence/ShippingAcceptance/20261023-223543-1c59beb8/phase-8.png)、[走廊方向](../Automation/Evidence/ShippingAcceptance/20261023-223543-1c59beb8/phase-7.png)。维修门楣 `04 维修区 / SERVICE` 的细字偏弱，六块浅色配电面板 `PWR / 8、12、16` 更难辨。请保留工业感和现有文案，提供稳定的字/底明度对比及必要的牌面材质方案。不要靠提高发光、全局压暗灯光或关闭深度遮挡解决。

定位：门楣 `n01686 / Kestrel/RouteService / part_01689`；左列 PWR 8/12/16 为 `n01653 / n01656 / n01659`，右列为 `n01663 / n01666 / n01669`。这些是标签的稳定挂接节点，不等于相邻网格或材质槽已精确命中；交付时另列实际修改的牌面 mesh、slot 和贴图。

同类扩展：[驾驶座背后标记](../Automation/Evidence/ShippingAcceptance/20261023-223543-1c59beb8/phase-6.png) 的白色 `PILOT / SEAT 01` 叠在浅灰表面上也偏弱。挂接为 `n01201 / Kestrel/CockpitLabel_1201 / part_01177`。可提供相同风格的独立牌面/底色方案；不移动座椅、碰撞、坐姿、相机和交互节点，也不把从椅背后看不到中央仪表当故障。

## 2. ART-REQ-003：货舱门楣牌面与降顶衔接复核

[当前走廊实机](../Automation/Evidence/ShippingAcceptance/20261023-223543-1c59beb8/phase-7.png) 中，近处货舱门楣上方只露出一小段挤在梁边的文字。定位 `n01571 / Kestrel/RouteCargo / part_01557`。先检查当前降顶模型的牌面空间和原安装方向，交正面/背面/普通视线高度的同机位定位证据及最小方案，**不要直接移动门、梁或标签来试错**。单帧不能确定是背侧、遮挡还是安装变换；若属运行安装/文字朝向问题，注明准确局部变换由 Codex 修复，不要用重做模型掩盖代码问题。

## 交付与验收边界

- 只在 `../../Starship-Interior/artifacts/freight-art-v132/staging/` 交付资源。复用当前源的副本；`../../Starship-Unity-Lab/ArtSource/Corridor/CorridorSample.blend` 及 Exterior 源只读，不直接保存回 Unity。若现有源不包含目标牌面，先记录对应网格/材质及最小补件需求。

- 提供可编辑源、实际需要的 FBX/纹理/材质配方、manifest（逐文件 SHA256、基线、sourceId、mesh/slot 映射、单位/轴心、逐件差异）。只提供变更需要的文件，不用全船重导出。

- 保持门梯、货梯/搬运车、碰撞、交互、告警绑定、现有灯光参数、玩法和全部存档。资源不得直接覆盖 Unreal 的 Content、SourceData 或 Unity 工程。代码/运行安装由 Codex 接手。

- 对比必须同机位、同曝光、同灯光，保留浅色金属和工业风格；原图不得后期提亮。标明 Blender 预览或 Unreal 实机，二者不能混称。检查正背面、不同距离可读性、深度遮挡、共面、门全行程与净空；无新描边漂浮或发光光晕。

- 当前 [部件身份映射](../Automation/Evidence/freight-art-parts.json) 来自只读快照；其中旧中文字符串不是权威文案，文案以现有正常 Unreal 显示为准。图中合成档账号/金额不是个人存档，画面底部 F12 路径通知是测试截图行为，不是需要重画的美术。

- 本轮没有证据要求重做全舱灯光、玻璃或整船模型；不要扩大范围。最终安装由 Codex 校验资源、玩法/碰撞保护与实机图后进行，交付和阻塞继续写共享日志。
