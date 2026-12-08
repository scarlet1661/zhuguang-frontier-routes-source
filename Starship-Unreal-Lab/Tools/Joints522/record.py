from common import *
import sys
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
HEAD='## MAIN522 · P24前舱接缝隔离验收（Codex，2026-11-14）'
BLOCK=HEAD+'''

已收Claude P24（candidate-p24-cockpit-joints，SHA256SUMS 5a3f9418…，32文件），只替换独立SM_C03_CockpitClosure，233三角、零纹理/材质/碰撞。CPU核身份、范围和真实三角相交；采用审阅后的作者相交函数重算，不称独立算法。作者边界距离只选400个最近三角重心，不能称全局精确距离；前沿仍有3.6–29厘米间隙，待普通画面判断，不宣称完整封闭。

隔离路径Inspection522/C03Joints已导入并重开。233个三角一一对应，最大角点误差0.000107厘米；两UV、单槽、P22材质、无碰撞通过。首次坐标舍入桶比较和随后“法线长度精确为1”检查失败均保留：实际为小数舍入边界及UE FPackedNormal每分量int8/127量化；修为角点距离≤0.001厘米、对应角点法线误差≤0.5/127+1e-5，没有放宽真实几何要求或让作者重包。

普通MAIN522正在封包；只替换该资产路径，全部其它场景行与已验原灯光保持。走近、坐姿、左右30度每档四张对照，复用MAIN519同机位原图；1080p筛选有收益再补720p与桌面。封板新遮住的不透明前内衬下缘需目视取舍，玻璃/屏/台体保护不变。测试只用合成档、普通权限离屏，无OS输入/窗口。桌面仍MAIN519，个人存档、Unity和作者冻结包未改。

P24备用engineering机器人接触映射已交，指出现有驱动完整但缺C03原生尖端/地面姿态证据；不凭静态推算要求作者重做动作。当前没有新的作者制作派工；长期目标阶段一仍在进行，照明两次无收益实验已停止。
'''
if __name__=='__main__':
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,'## MAIN521 · 驾驶区向下配光候选',BLOCK,identity=HEAD)
    print('MAIN522 recorded; no duplicate author dispatch.')
