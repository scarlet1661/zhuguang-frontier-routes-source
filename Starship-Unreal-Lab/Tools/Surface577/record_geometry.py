"""Record only this turn's source-geometry findings in the existing MAIN577."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from diagnose import L, A, E, read, write, ref, sha
sys.path.insert(0, str(L / 'Tools/Workflow'))
import shared_markdown as md


def main():
    volume = read(E / 'hull-panel-volume.json')
    regions = read(E / 'hull-scope.json')
    assert volume['triangleCount'] == 343 and len(volume['excluded']) == 71
    assert len(regions['components']) == 2
    assert sha(L / 'Docs/ArtContracts/ART-WORLD-14-surface-readability-main577.json') == '7a9d35882e4d4f8e520acaefffa618ee19bc60af52a4f453fe88c755ac27cea9'
    block = '''MAIN577 工程补充 N577-02：后续红隼板面范围已完成源几何筛查。343个漆面沿导入平均法线向内5cm构成闭合三棱柱，对原可视邻件做逐三角分离轴检测，71面需避开、272面未命中邻件；先前四点射线只找到31面，不能把采样当全域净空。邻件含加强带、接缝背板、姿控基座与座舱边框，保持这些原连接，不统一全壳内凹。

剩余源面分成两个连续域：上部约4.97平方米、下部约2.93平方米。后续优先上部一段完整板面与收边，保护MAIN550型号/赭带的原UV、外轮廓、周界与内饰；不是把272面全部授权重做。源几何示意 hull-scope-side/top.png 不代表新涂装或实拍。5cm只是此次棱柱查询深度，不是统一获准切入量；实际候选仍须核自身接缝/保护面和当前邻件，不追加全量回归。

证据：Surface577/hull-clearance.json、hull-panel-volume.json、hull-scope.json。无网格/材质/正式工程修改，无GPU或封包；桌面MAIN576 r3保持。本次未增加作者任务，MAIN577母岩/两设备主备继续；已看到source-surface-p1及纹理制作脚本，尚无冻结candidate-surface-p1，不能作为交付验收。绘图先因环境无matplotlib停止，改用已有Pillow生成几何诊断图，无下载或新增依赖。

'''
    for p in (L / 'Docs/ArtRequests.md', A.parents[1] / 'docs/并行开发.md'):
        md.insert_before(p, '## MAIN576 ·', block, identity='MAIN577 工程补充 N577-02：')
    checklist = L / 'Docs/美术资源与优化清单.md'
    raw = checklist.read_bytes()
    old = '| 2 | 红隼正常游玩可见硬表面及材料层次 | N577-01原生只读确认材质无误绑、Normal未接，源漆面约149像素/米；优先厚度/收边/接合。精确几何域待定，尚未派工；保轮廓与MAIN550标记 |'
    new = '| 2 | 红隼正常游玩可见硬表面及材料层次 | N577-01/02完成材质与源几何筛查；343面中71面需避让邻件，优先约4.97平方米上部连续域的板面/收边。保轮廓、内饰及MAIN550标记；仍未追加作者任务，实际改形深度按候选核定 |'
    if old.encode() in raw:
        assert raw.count(old.encode()) == 1
        md.atomic_write(checklist, raw.replace(old.encode(), new.encode()), expected=raw)
    else:
        assert raw.count(new.encode()) == 1
    files = ['hull_clearance.py', 'hull_panel_volume.py', 'hull_scope.py', 'record_geometry.py']
    for name in files:
        p = Path(__file__).parent / name
        compile(p.read_text(encoding='utf-8'), str(p), 'exec')
    for name in ('hull-clearance.json', 'hull-panel-volume.json', 'hull-scope.json'):
        for item in read(E / name)['sources']:
            assert sha(Path(item['path'])) == item['sha256'], item['path']
    write(E / 'geometry-progress.json', dict(task='MAIN577', increment='N577-02',
        scripts=[ref(Path(__file__).parent / n) for n in files],
        reports=[ref(E / n) for n in ('hull-clearance.json', 'hull-panel-volume.json', 'hull-scope.json')],
        diagrams=[ref(E / n) for n in ('hull-scope-side.png', 'hull-scope-top.png')],
        sourceIdentitiesCurrent=True, analyticSeparationChecks='run by report generators',
        limitations='Source-neighbour geometry feasibility; no native/GPU acceptance or model alteration.',
        fullRegression=False, desktopUpdated=False, goalComplete=False))
    print('N577-02 recorded; source identities current; no model/build/desktop changes.')


if __name__ == '__main__':
    main()
