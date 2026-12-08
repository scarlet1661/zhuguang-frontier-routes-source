import sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
HEAD='## MAIN521 · 驾驶区向下配光候选（Codex，2026-11-14）'
BLOCK=HEAD+'''

MAIN520普通1080p已证实全向点光加倍扩大顶棚亮斑，原字段已恢复、不安装。现做同批第二次且最后一次：保持cockpit_ambient原灯位(770,0,330.98)、方向-Z、灯壳、颜色和半径，只改type为spot、sourceIntensity为1.4；沿现装转换得到9.8cd、内锥50/外锥78度。目标是把现有向下平板灯的光投向驾驶工作区，避免照亮紧贴灯后的顶棚，不新增灯或曝光补偿。

三机位1080p先筛选，通过才补720p和普通发布。原4.9cd点光基线直接引用MAIN520三张before原图及原生回执，不重拍；本版每档只出走近、坐姿、楼梯三图。phase108核对真实spot类型、方向、位置、角度、强度与存档不变。工程源码、场景结构、资产/碰撞/纹理沿MAIN519；只加该观察入口。失败停止本批配光尝试，恢复原值，不继续加新灯或让作者重绘材质。

Claude P24接缝主项和engineering机器人映射备用保持MAIN519范围，无新作者返修。个人存档、Unity、作者包只读；普通权限、RenderOffScreen、无OS输入/窗口，静态10FPS。证据Automation/Evidence/Cabin521；通过安装前桌面仍MAIN519。长期目标阶段一未完成。
'''
if __name__=='__main__':
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,'## MAIN520 · 驾驶区单灯明度对照（Codex，2026-11-14）',BLOCK,identity=HEAD)
    print('MAIN521 recorded; same P24 assignment.')
