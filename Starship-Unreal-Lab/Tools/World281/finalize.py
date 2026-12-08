"""Record bounded acceptance; never change the author package or production assets."""
import sys
sys.dont_write_bytecode = True
from verify import LAB, OUT, PKG, R, W, B, snapshot


def main():
    assert snapshot() == R(OUT / 'inputs-before.json'), 'Protected author inputs changed'
    assert B.snapshot() == R(OUT / 'production-before.json'), 'Production inputs changed'
    author = R(OUT / 'author-rerun.json')
    independent = R(OUT / 'independent-review.json')
    native = R(OUT / 'visual-status.json')
    assert all(s['ok'] for s in author['steps']) and independent['passed']
    assert native['passed'] and native['pid'] is None and native['hostPlanRestored']
    render = OUT / 'render-125147'
    visual = {
        'task': 'MAIN281', 'captured': True, 'imagesInspected': ['ramp-r2-pbr.png', 'ramp-r2-mask.png'],
        'nativeCaptureSucceeded': True, 'fullVisualAcceptance': False,
        'captureType': 'Isolated Unreal SM5 SceneCapture; fixed LOD0, 1920x1080, no HUD or gameplay',
        'host': 'Reused MAIN280 preview binary and map, actual eight mesh assets recorded in preview.json',
        'camera': R(OUT / 'visual-plan.json')['shots'][0],
        'findings': [
            'The same-view white coverage mask covers the dark central ramp region: no background hole is visible there at this camera/resolution.',
            'PBR frame has a deeply black slope region and high-contrast transitions. This is not approved as final lighting/material appearance.',
            'The diagnostic commandlet deliberately replaces all non-sample material slots with M_Silhouette, including road/gravel slots; the white regions are fixture substitutions, not evidence of missing author textures.',
            'These are two diagnostic modes of the same candidate, not a native before/after pair. The author before/after images remain CPU images.'
        ],
        'limitations': ['No production VHaulRoad/VGravel mapping', 'No complete game lighting, exposure/AA history or HUD', 'No temporal LOD or player operation', 'Mask coverage does not certify global watertightness or slope drivability'],
        'engineeringNext': 'Complete the isolated full-game material-slot mapping and use actual game lighting before judging the dark slope, road interfaces or terrain appearance. Do not brighten author textures or change the sun to compensate for this diagnostic fixture.',
        'authorBlockingRepair': None,
        'safety': {k: native[k] for k in ('ordinaryToken', 'windows', 'endpoints', 'productionUnchanged', 'hostPlanRestored')},
    }
    W(render / 'visual-review.json', visual)
    prompt = '''先读 ArtRequests MAIN281 和 ART-WORLD-03-candidate-r2-main281-review.json。候选包15645308…已通过只读CPU复核，暂无模型阻断；保持包、run-09/run-15及贴图冻结，不重复生成。

先在下一版接入说明中修三处小勘误：LOD降档在超过1.1T，升档在低于T，区间内保持原档；有限镜头/栅格结果称“采样最大值”，不称连续全局上界；清单81项加SHA256SUMS共82文件。不要修改冻结README或为此重出网格。

随后立即继续主项目“石脊矿港P1完整场景交付准备”：在prep-p1-integration补齐八块三档装配、实际槽名到材质的映射、逐资源SHA、LOD元数据及只读交付检查。复用现有24件和已交贴图，已有资料直接引用；DumpRock用于废石场，道路保留VHaulRoad，列清VGravel等现装槽，不擅换HaulRoad。保留30/100km候选、分辨率/FOV换算、近港LOD0与当前加载范围。

本轮原生图只用于坡面覆盖诊断，白色道路是工程夹具占位，不能据此重画贴图；黑坡及完整光照由Codex继续在游戏内验证。正式LOD出包、地形替换和发布仍暂缓。后台CPU、不弹窗不占键鼠，不动Unreal/Unity/存档、太阳、坑位、港坪、碰撞及冻结包。完成后更新共享日志，只交路径和完整SHA；非阻断精修后置。'''
    receipt = {
        'task': 'MAIN281', 'date': '2026-11-01', 'baselineCommit': 'f6fdcd0fe491a594dd23c6297a04631f3930460e',
        'package': str(PKG), 'inventory': R(OUT / 'package-inventory.json'),
        'decision': 'Read-only CPU candidate accepted for MAIN280 integration preparation. No blocking author mesh repair. Full-game visual acceptance remains pending.',
        'authorChecksPassed': '7/7', 'reuseExistingTrial': True,
        'fbx': next(s['detail'] for s in author['steps'] if s['step'] == 'fbx'),
        'independentReview': independent,
        'nativeReuse': 'MAIN277/278/280 imports reused based on the verified 24 source identities; no redundant import or rebuild.',
        'nativeDiagnostic': 'render-125147/visual-review.json',
        'blockingAuthorRepairs': [], 'formalLodPackageHeld': True, 'formalTerrainReplacementAllowed': False,
        'frozenAuthorFlagsUnchanged': True, 'installed': False, 'desktopUpdated': False,
        'protectedInputsUnchanged': True, 'productionUnchanged': True, 'personalSaveAccessed': False,
        'pending': ['Complete isolated game material bindings and 19-degree lighting', 'Shipping automatic LOD and temporal AA', 'Actual terrain integration and its landing/boarding/loading regression'],
        'cleanup': 'No mesh rebuild or compilation this round. Retain the two native diagnostic images, reports, logs and tiny restored-host evidence; no large disposable build cache created. All task processes exited.',
        'deliveryRule': 'Every future round includes freshly captured in-game snapshots where visual verification is allowed; show identity/version and distinguish isolated diagnostics, CPU design images and old snapshots. If GPU is busy, report no new game capture rather than presenting old images as new.',
        'claudePrompt': prompt,
    }
    W(OUT / 'review.json', receipt)
    W(LAB / 'Docs/ArtContracts/ART-WORLD-03-candidate-r2-main281-review.json', {
        'id': 'ART-WORLD-03-candidate-r2-main281-review', 'task': 'MAIN281',
        'packageSha256sums': receipt['inventory']['sha256sums'], 'status': receipt['decision'],
        'evidence': '../../Automation/Evidence/MiningPackage281-20261101/review.json',
        'nonblockingNotes': independent['nonblockingNotes'], 'blockingAuthorRepairs': [],
        'formalLodPackageHeld': True, 'formalTerrainReplacementAllowed': False,
        'allowedNext': 'MAIN280 P1 assembly/material/LOD metadata and read-only delivery preparation; no formal pack or production installation.',
        'claudePrompt': prompt,
    })
    print('MAIN281 review recorded. Author and production inputs unchanged; full-game visual acceptance remains pending.')


if __name__ == '__main__':
    main()
