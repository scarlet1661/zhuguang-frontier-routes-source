"""Freeze the next exterior scope; never edits author assets or runtime content."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];ROOT=L.parent
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
E=L/'Automation/Evidence/Detail511'
sys.path.insert(0,str(L/'Tools'))
sys.path.insert(0,str(L/'Tools/Workflow'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import insert_before

def ref(p):return dict(path=str(p),sha256=sha(p))

def main():
    from Workflow import handoff
    handoff.verify(P/'candidate-p17-cockpit-detail','88d641170eeb4eb32c9e57a63c43667334a7175339f186fe0272f2634b172e82')
    scope=P/'candidate-p17-cockpit-detail/backup/hull-nozzle-scope.json';s=read(scope)
    hull=ROOT/s['sources']['hullFbx']['path'];assert sha(hull)==s['sources']['hullFbx']['sha256']
    contract=L/'Docs/ArtContracts/ART-SHIP-C03-hull-nozzles-main511.json'
    assert not contract.exists()
    allowed=['nozzle_left','nozzle_right','nozzle_lip_left','nozzle_lip_right','tail_cap','aux_exhaust','nose_cap',
             'hull_shell_coat','hull_shell_dark','hull_shell_insulation']
    data=dict(task='MAIN511',date='2026-11-14',phase=3,
        goal='Refine the existing Snow Owl hull and paired engine exits at normal whole-ship distance, preserving its established silhouette.',
        source=ref(hull),proposal=ref(scope),partMap=ref(P/'candidate-p4-windshield/data/p4.json'),
        mesh='SM_C03_Hull',sourceTriangles=4250,editablePieces=allowed,
        protectedPieces=[n for n in s['hull']['pieces'] if n not in allowed],
        boundaries=dict(nozzles='Recess the flat exit disc into a throat; create an inner bell and lip within the existing radius and external envelope. Mounting transition may only use the original nozzle/lip or tail-cap volume.',
            tail='Shallow recesses and complete mount transitions inside the present tail silhouette; no new protruding fins, armour or decorative piping.',
            loft='Only original faces wholly in X <= -900 or X >= 600 cm may be refined. Preserve every original outline section; subdivided skin within 0.5 cm of the old triangulated skin and never outside the old silhouette. Faces touching protected apertures or their borders remain exact.',
            nose='Shallow inward cap/bevel, X <= 1200; no growth beyond the old outline.',
            protected='All window/cargo/airlock/gear openings and their boundary vertices, brows/mullion, cooling fairing, radiators/louvres, interior, doors, stairs, landing gear, lift, collision and binding interfaces unchanged.'),
        outlets=dict(left=[-1685,-387,79.67],right=[-1685,387,79.67],outerExitRadiusCm=56,
            rule='Preserve exit centres, exit-plane outer radius, thrust markers and P10 card/cone mapping. New lip occupies space inside the original envelope; document inner radius. No dynamic emission or new core slot.'),
        materials=dict(slots=['mat_0028','mat_0000','mat_0004','mat_0003'],reuse='Installed P7-r1 BaseColor/ORM, P7 Normal and the four private exterior MI. No new textures or shared-material edits.',
            core='Existing mat_0003 remains non-emissive; do not brighten the shared slot. Keep recessed core as a distinct polygon group for inspection.'),
        stageNetAddedLOD0Limit=8000,totalGoalNetAddedLOD0Limit=30000,priorCandidateNet=3044,
        lod='Propose old installed P7 Hull as LOD1; engineering sets actual screen threshold after same-camera comparison. Do not generate extra LODs yet.',
        views=[dict(name='exterior-front',eye=[3200,-3400,1550],target=[-300,0,40],horizontalFov=64),
               dict(name='exterior-rear',eye=[-4400,-3400,1550],target=[-400,0,40],horizontalFov=64)],
        evidence=[ref(L/('Automation/Evidence/Materials480/terminal-r1/shipping/720/'+n+'.png')) for n in ('exterior-front','exterior-rear')],
        preview='At most two before/after 720p pairs; same camera/light/exposure/material, no long video. These are nominal ship-local cameras; native berth camera collision may shorten distance and must be recorded.',
        attempts=2,stop='If normal whole-ship views show no meaningful structural improvement in two bounded attempts, stop and report; close-up-only benefit is not approval to install.',
        delivery=dict(source='source-p18-hull-nozzles',package='candidate-p18-hull-nozzles',
            minimum=['one FBX','editable source','part/face replacement map','protected comparisons','materials/UV mapping','bounds and nozzle coordinates','two camera pairs','rollback and SHA256SUMS']),
        backup=dict(scope='Phase 4 boarding/loading structural boundary table only',
            parts=['AirlockStair','AirlockStair_Lower','CargoLift_Carriage','CargoLift_Platform','CargoLift_RampFore','CargoLift_RampAft','CargoLift_RampGround','existing eight supports'],
            deliver='Name exact installed source paths/SHA, normal-view structural problem, allowed local surfaces, moving-parent transforms and protected continuous sweeps; propose one coherent useful refinement without building meshes.',
            preserve='Existing 38-degree boarding ramp; no active treads, new mechanisms, altered collision/walk surface, sill height, load capacity or transfer timing.'),
        flags=dict(installed=False,unrealVerified=False,gpuVerified=False),
        p17Status='Identity verified and CPU approach previews inspected; native/ordinary-client acceptance pending. No request to rerender or repack P16/P17.')
    write(contract,data)
    write(E/'author-handoff.json',dict(task='MAIN511',p17Package=ref(P/'candidate-p17-cockpit-detail/SHA256SUMS.txt'),
        contract=ref(contract),authorRepairRequired=False,nativeVerified=False,gpuVerified=False))
    block='''## MAIN511 · 驾驶舱P17已交；第三批主壳与双喷口完整阶段（Codex，2026-11-14）

Claude candidate-p17-cockpit-detail（88d64117…）身份已核，净增252，P16+P17累计3044；CPU走近前后图已审，台壳斜面、端封、座椅支承可辨，原生与实拍待验，不把CPU图当安装依据。P16普通r1补包正在验收，桌面在MAIN510验收发布前仍MAIN507。P17 README“P16尚未原生导入”为制作时快照，工程已有Detail509/native-r1，不需为这句重包。

给Claude（完整提示词已先发聊天）：按ART-SHIP-C03-hull-nozzles-main511.json做第三批source-p18-hull-nozzles/candidate-p18-hull-nozzles。只替换Hull，双喷口内腔/唇口/喉部/安装过渡、尾板连接及机头机尾局部折面；保整体轮廓、门窗/起落架开口、出口外径与P10尾焰，核心不发光。复用P7/P7-r1四槽，净增≤8000，最多两组720同机位前后/两次尝试，正常整船无收益即停。备用同包只列第四批登船装卸的源件/局部重建/扫掠边界，保38度坡道，不重开活动踏板，不建新机构。P16/P17冻结不动，只有工程证实阻断再最小返修。此阶段属于已批准四批目标，不扩船站和玩法。

'''
    for p in (L/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
        insert_before(p,'## MAIN510 · P16已交，隔离验收；',block,identity='## MAIN511 · 驾驶舱P17已交；')
    print('MAIN511 contract written; P17 registered for incremental review.')

if __name__=='__main__':main()
