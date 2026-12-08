"""Record one bounded lighting experiment; shared text is atomically merged."""
import sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
HEAD='## MAIN520 · 驾驶区单灯明度对照（Codex，2026-11-14）'
BLOCK=HEAD+'''

长期美术目标阶段一的工程独立项。上轮只读调查未确定暗部根因，本轮不再重复检查已验P22材质/法线或P23几何。现装灯罩已不投影，sRGB/线性绑定沿用原生回执；不把作者直射估算当作实机结论。只将C03 cockpit_ambient的sourceIntensity由0.7改为1.4，实际4.9→9.8cd；灯位、方向、曝光、楼梯灯、全局K01光照、材质/贴图/碰撞均不变。单值差异已独立还原对比，其余JSON完全一致。

普通候选MAIN520按原发布流程构建；phase108在同客户端临时切该灯4.9/9.8cd并核对真实组件、单位、位置和强度，三个固定机位（走近/坐姿/楼梯）各前后两档，对比后恢复9.8cd。独立合成档、10FPS、无OS窗口/输入；同身份旧几何/玩法证据复用。通过直接看图后才准安装；没有结构辨识收益、屏幕/窗外或高光受损则撤回这一字段，不为本实验扩大灯光或材质范围。证据Automation/Evidence/Cabin520；当前桌面仍MAIN519。

Claude继续MAIN519已派P24接缝和engineering机器人接触只读备用，不改范围、不重复派工。当前只见source-p24-cockpit-joints，尚无冻结候选；不能把源目录当交付或运行状态。作者冻结包、Unity与个人存档保持。
'''
if __name__=='__main__':
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,'## MAIN519 · P23前舱封板已发布；下一项完整接缝收口（Codex，2026-11-14）',BLOCK,identity=HEAD)
    print('MAIN520 scope recorded; P24 assignment unchanged.')
