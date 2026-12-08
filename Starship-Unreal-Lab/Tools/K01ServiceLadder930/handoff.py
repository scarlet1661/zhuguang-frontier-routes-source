from pathlib import Path
import client as c
from Workflow.shared_markdown import insert_before
def record():
    results=c.game.read(c.OUT/'result.json')
    release=c.game.read(c.OUT/'playable.json')
    assert c.game.digest(Path(release['executable']))==results['binary']
    review=c.game.read(c.OUT/'review/review.json')
    geometry=c.game.read(c.OUT/'standing-geometry.json')
    log=c.art.LAB.parent/'Starship-Interior/docs/并行开发.md'
    section=f"""## MAIN930 · 红隼左舷检修舷梯与双手抽换控制器（隔离）
- 在 MAIN929 左舷累计壳体切口安装检修柜、上翻舱盖、三节舷梯和可承托人物的折叠平台。先展开至地坪，再开盖；右端控制器抽出 32 cm，旧件落托板，备件移入工作位，然后旧件停入备用位，最后关盖收梯。停靠并落架时按 F9 演示。
- 原生重开与烹制 11 个网格。平台 317 × 102 cm。按现装高 178、直径 64 cm 胶囊实测支承及双脚落点；导出网格站姿边余 {geometry['minCapsuleEdgeMarginCm']:.1f} cm、托板到胶囊 {geometry['shelfToFrontOfCapsuleCm']:.2f} cm、梯脚距停机坪 {geometry['ladderFloorClearanceCm']:.2f} cm。站姿握点为工程员骨架示范，不含手动攀梯和维修经营规则。
- 普通 Shipping 共 {results['frames']} 张 1080p 实拍，原 MAIN929 左舷镜头和曝光复用，全程 18 秒、12 帧/秒，另附同眼点长焦和抽件手部近景。原片、影片、站姿复核见 Automation/Evidence/K01ServiceLadder930；试玩 Builds/{Path(release['workingDirectory']).name}/逐光.exe。存档使用独立副本。回退取 MAIN929。
- Claude 听澜折叠副座 B（a65a9abb）45 项清单逐项相符，作者标记均 false，待原生验收。下一批选稿为休息舱衣柜、实验室记录桌及分析台工作凳。"""
    insert_before(log,'## MAIN929 ·',section,identity='## MAIN930 · 红隼左舷检修舷梯与双手抽换控制器')
if __name__=='__main__':record()

