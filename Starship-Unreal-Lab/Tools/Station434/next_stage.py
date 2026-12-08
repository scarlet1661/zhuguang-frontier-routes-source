"""Issue one bounded relay restoration art stage from the accepted station baseline."""
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
sys.path.insert(0, str(LAB / 'Tools'))
from Session370.capture import read, write, sha
from Workflow import shared_markdown as md


def main():
    package = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-04-outer-belt-v1/staging-p0'
    material = package.parent / 'candidate-material-p1'
    assembly = read(package / 'data/assembly.json')
    site = assembly['sites']['silent_relay']
    piece = next(p for p in site['pieces'] if p['piece'] == 'SM_W04_Relay_TornPanel')
    instance = next(p for p in site['instances'] if p['id'] == 'silent_relay/004')
    contract = LAB / 'Docs/ArtContracts/ART-WORLD-06-relay-restoration-main435.json'
    prompt = contract.with_name('ART-WORLD-06-relay-restoration-main435-prompt.txt')
    assert not contract.exists() and not prompt.exists(), 'Do not reissue an existing contract'
    refs = [package / 'SHA256SUMS.txt', package / 'data/assembly.json', package / piece['fbx'],
            material / 'SHA256SUMS.txt', material / 'data/bindings.json',
            LAB / 'Content/World428/Data/assembly.json', LAB / 'Automation/Evidence/Sun431/originals-for-claude.json']
    values = dict(task='MAIN435', status='author-candidate-authorized',
        purpose='寂静中继站一处阵列恢复样段；由地区恢复完成状态切换，残骸轮廓与其它系统不动。',
        sourceReferences=[dict(path=p.relative_to(ROOT).as_posix(), sha256=sha(p)) for p in refs],
        site='silent_relay', instance=instance, sourcePiece=piece,
        output='Starship-Interior/artifacts/gameplay-art/ART-WORLD-06-relay-restoration-v1/candidate-p0',
        main=dict(mesh='SM_W06_Relay_ArrayRestored', replacesInstanceOnly='silent_relay/004',
            requirement='保留原外框边界、厚度、轴心和安装位置，修复板内撕裂缺口，形成完整连续阵列。其它两块同源破板保持损坏，不替换共享原资产。',
            maxTriangles=600, maxNewTextures=0, slots=piece['slots'],
            boundsPieceLocalUeCm=piece['boundsPieceLocalUeCm'], boundsToleranceCm=0.01,
            units='cm', axes='Inherit source FBX; native Unreal placement uses the supplied instance axes.',
            collision='No authored collision; existing engineering query box unchanged, no walkable surface.',
            materials='Reuse slot bindings from WORLD04 candidate-material-p1; candidate is not installed. No new glow, lamps or runtime brightness.',
            lods=1),
        backup=dict(task='同件进近可读性与最小替换清单',
            content='只读引用相同几何，200/800/2000m 720p 投影轮廓；原件→单实例候选→回退路径和SHA。与主件同包，不重导出。'),
        presentation=dict(plannedStates=['damaged', 'online'], engineeringRuntimeImplemented=False,
            damaged='Exact current assembly; completed legacy recovery alone does not restore the array.',
            online='Replace only instance silent_relay/004 after the future durable regional restoration transaction succeeds.',
            noChanges=['station name','site/route coordinates','sun','other wrecks','pad','walkway','cargo','collision','save','rewards','service capabilities']),
        deliverables=['candidate FBX','editable source and generation step','assembly delta with axis witnesses',
                      'source/candidate/rollback SHA mapping','bounds, slots, winding, normals and UV check','two same-camera 720p before/after pairs at most','README limits'],
        acceptance=['Only the selected instance differs; two other torn panels unchanged',
                    'Normal approach view distinguishes a complete array without adding explanatory text',
                    'No silhouette expansion, new intersection, collision or route intrusion',
                    'At most two low-cost visual attempts; stop if benefit is not visible'],
        stop=['No long animation or full-station reconstruction','No gameplay values or unapproved interfaces invented',
              'Do not modify or repack frozen WORLD04/WORLD05 assets','GPU/native verification belongs to Codex'],
        resourceBudget=dict(gpu=False, maxCpuComparisonPairs=2, longRender=False, followProjectWorkerBudget=True),
        installed=False, unrealVerified=False, gpuVerified=False)
    write(contract, values)
    text = '''先读 ArtRequests MAIN435、《玩家界面文案必读》和《美术资源与优化清单》，执行 ART-WORLD-06-relay-restoration-main435.json。

MAIN432 四件服务区细化 CPU 通过，没有作者返修；WORLD05 材质、窗口和旧包冻结，不重渲、不重包。

主要任务：做寂静中继站的“一处阵列恢复”完整候选。只针对 WORLD04 的 silent_relay/004（SM_W04_Relay_TornPanel），在原外框、厚度和包络内填复撕裂缺口，保留现有安装关系，形成正常进近视距可辨认的完整阵列。只换这个实例，其它两块破板、桁架、碎片、回收托架、港坪和航标全部保持；不是把全站修好。源件、轴系、局部包络、坐标、槽位和 SHA 已写入契约。

预算：一个 FBX、一档≤600三角、原两槽、零新贴图。复用 WORLD04 已交候选材质，不新增发光、灯或运行时特效。无碰撞、不改玩法、服务、金额和存档。损坏态直接引用原件；完成态的显示由 Codex 之后的持久任务状态驱动，不自行改工程。

备用：同一候选的 200/800/2000m 720p 进近轮廓可读性与最小替换/回退清单，随主件一起交，不另出小包。最多两组低成本720p前后图，不做长片；两次看不出正常视距收益就写明并停，不连环微调。遵守现有 CPU 并发预算。

交 ART-WORLD-06-relay-restoration-v1/candidate-p0：FBX、可编辑源、装配差分和轴向见证、原件/候选/回退SHA、边界/绕序/法线/槽位/UV检查、最小对照图与README。三个验证标记保持false。只提交候选，正式导入和GPU由Codex负责。

清理自己这轮可再生中间产物，保留可编辑源、交付、检查证据与回退引用；不得清理其它任务、冻结包、Unity或存档。共享Markdown只通过shared_markdown.py按段原子写入；N374-01仍随下一次实际UI-11交付合并。
'''
    prompt.write_bytes(text.encode('utf-8'))
    block = '''## MAIN435 · 寂静中继站持久恢复准备（Codex，2026-11-10）

下一玩法为回收→准备工程配件→运回安装→留下持久地区变化。先完成一处系统恢复，不同时修好整站、不扩武器/船型。功能尚未实现；经营事务与旧档兼容由工程确定。MAIN434北辰服务路径普通客户端两档已通过并安装桌面，编辑器同步中；作者P1材质/服务件仍待原生与实际灯光验收。

**给Claude（已先在聊天告知）**：MAIN432四件CPU通过，无返修重包。主要阶段只做 silent_relay/004 阵列板的恢复态候选，保留原外框/厚度/包络，修板内缺口，其它残骸不动；单件≤600三角、原两槽、0新贴图/灯/碰撞。备用为同件200/800/2000m可读性和最小替换/回退清单。完整边界与SHA见 `Docs/ArtContracts/ART-WORLD-06-relay-restoration-main435.json`，可复制提示词同名 `-prompt.txt`。最多两组720p低成本前后图，两次无可见收益即停，不做长片；只交新candidate-p0，不覆盖正式工程或冻结包。

'''
    for path in (LAB / 'Docs/ArtRequests.md', ROOT / 'Starship-Interior/docs/并行开发.md'):
        md.insert_before(path, '## MAIN434 · 北辰服务区通行与服务接入', block, identity='## MAIN435 · 寂静中继站持久恢复准备')
    print('MAIN435 bounded relay art contract and prompt issued.')


if __name__ == '__main__':
    main()
