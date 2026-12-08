"""Bound the next author task to the observed unlit cargo work area."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Lift484'
A=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha

refs=[L/'Content/Vessels/C03/bindings.json',
      A/'candidate-p11-cabin-lighting/data/lighting-layout.json',
      A/'candidate-p12-cabin-fixtures/data/instances.json',
      A/'candidate-p12-airlock-thin/data/instances.json',
      A/'candidate-p14-lift-material/data/bindings.json',
      A/'candidate-p14-lift-material/data/reuse.json',
      E/'originals-for-claude.json',E/'lighting-gap.json']
c=dict(task='MAIN484',title='雪鸮左舷装卸作业照明补齐',
    basis='P14 CPU及原生导入通过，落地两档实拍有收益；甲板齐平时旧件与候选同样近黑，观察点不在现有十灯范围内。先补照明布局，不重画P14。',
    sources=[dict(path=str(p),sha256=sha(p)) for p in refs],
    main=dict(goal='在原曝光下看清左舷转运通道、后货梯甲板齐平时的承载面、包边与滑架。',
        scope='仅现有左舷通道及前/后货门内侧的作业灯布局；最多2盏，不改变既有十灯、船体、机构、碰撞、材质或屏幕。',
        regionUECm=dict(x=[-1088,-250],y=[-430,-140],deckZ=-30),
        targetUECm=[-770,-335,-22],
        reuse='复用P12 Panel/Task或薄灯及已安装私有Lens；无需新FBX、贴图、LOD、标牌。源与原生路径从现装bindings及上述冻结表读取。',
        lightProposal=dict(type='spot',maximum=2,role='Ceiling',rangeCm=[400,650],source='P11的ServiceSpotLight_1022色温与换算；工程实机定强度，作者不宣称亮度通过。'),
        delivery=['data/lighting-layout.json：船体cm位置/方向、光源参数、fixturePath、实例矩阵/四元数、局部变换、安装面与源SHA',
                  'reports/clearance.json：安装面、出光、货门/货梯/三坡边和支承全程扫掠、搬运车/货物/人物通行净空；已知边界之外不要宣称通过',
                  '两张最多640px的低成本定位检视图，明确为CPU；README先列限制、SHA清单；不复制任何旧资源'],
        acceptance=['灯壳贴合现有安装面、透光面不包住光源；角色通行与机构扫掠不被侵入',
                    '指向目标承载面/包边的射线不被货门或固定蒙皮遮住；甲板齐平、外移、落地分别记录',
                    '不直接照进驾驶员前视或五块屏的镜面方向；工程只补甲板两档验收，落地已有证据复用'],
        stop='最多两次定向尝试。现有灯具放不下或必须改船体才可照亮时，报告具体位置与缺口即停；不自行加灯数量、改曝光、提亮贴图或重出P14。'),
    backup=dict(goal='让工程直接绑定并在后续装卸中保持灯位有效。',scope='同一布局附甲板齐平/外移/落地三态可见性与遮挡表、绑定/回退路径。无需新效果、UI、网格或长片。',delivery='data/loading-light-states.json，引用现有cargo_lift、三坡边和货门参数，不新增运行时状态。'),
    cleanup='清理本任务可再生临时导出、重复试渲和缓存；保留源、唯一失败/验收证据及全部冻结包。不读写个人存档，不动Unity。',
    flags='作者候选installed/unrealVerified/gpuVerified保持false，原包不改；P14材料暂无作者阻断返修。')
contract=L/'Docs/ArtContracts/ART-SHIP-C03-loading-light-main484.json';write(contract,c)
prompt='''先读 ArtRequests 最新 MAIN、《玩家界面文案必读》和《美术资源与优化清单》，再读 Docs/ArtContracts/ART-SHIP-C03-loading-light-main484.json。

P14（77e78e48…）CPU和原生导入通过；两档落地实拍有明确收益，甲板齐平时旧件和候选都近黑。不是要求你重画材质，P14保持冻结、不重渲、不重包。原图与SHA在 Automation/Evidence/Lift484/originals-for-claude.json；E484-01及灯光范围证据在 lift-material-main484-review 回执和 lighting-gap.json。

主任务：为雪鸮左舷转运通道和后货梯的甲板作业位补齐最多2盏局部工作灯布局，范围船体厘米 X[-1088,-250]、Y[-430,-140]，甲板Z=-30，重点照亮(-770,-335,-22)。复用P12平板/作业/薄灯及现装Lens，不新建模型或纹理，不改P11十灯、曝光、船体、货门、机构、碰撞、屏幕或P14材质。灯色和单位换算沿P11，强度最终由工程实机确定。

另开candidate-p15-loading-lighting目录，交灯位/方向/实例矩阵/相对变换、安装面与源SHA、出光和运动/通行净空报告；最多两张640px定位检视图，不做长片。检查甲板齐平、外移、落地，确实无可安装空间就报告，不改船壳硬塞。

备用项：同包补三态遮挡/可见性与绑定回退表，只引用现有cargo_lift和坡边参数，不新增玩法字段。

最多两次定向尝试。通过条件是现有灯具能装、出光不被挡、机构和通行不受影响；CPU不证明亮度通过。清理重复试渲和可再生临时产物，保留源、冻结包、唯一证据，勿改Unreal、Unity或存档。N374-01仍随下一次实际UI-11交付。'''
(E/'claude-prompt.txt').write_text(prompt,encoding='utf8')
print(dict(contract=str(contract),sha256=sha(contract),prompt=str(E/'claude-prompt.txt')))
