"""Prepare, but do not install, the narrow environment visual substitution."""
import ast
import copy
import difflib
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/RockEnvironment585'
sys.path.insert(0, str(L / 'Tools'))
from RockEnvironment585.check_scope import check_bindings, read, sha
from Workflow import shared_markdown as md


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode())


def main():
    source = L / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerBeltEnvironment.cpp'
    raw = source.read_bytes()
    baseline = raw.decode().replace('\r\n', '\n')
    code = baseline
    changes = [
        ('#include "Engine/StaticMesh.h"', '#include "Engine/StaticMesh.h"\n#include "Materials/MaterialInstanceDynamic.h"'),
        ('struct FPiece {FString Id,Layer;UStaticMesh* Visual;UStaticMesh* Contact;FTransform Transform;};',
         'struct FPiece {FString Id,Layer,Kind;UStaticMesh* Visual;UStaticMesh* Contact;FTransform Transform;double Scale=1;};'),
        ('        P.Visual=LoadObject<UStaticMesh>(nullptr,*Asset);\n        P.Contact=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/World428/Placed/SM_W04_Mine_")+Asset.Mid(Prefix.Len())));',
         '''        P.Kind=Asset.Mid(Prefix.Len());P.Scale=Scale;
        const FString PrivateRoot=P.Kind==TEXT("RockC")?TEXT("/Game/World428/RockC579/Meshes/"):
            P.Kind==TEXT("RockMain")?TEXT("/Game/World428/RockMain583/Meshes/"):FString();
        const FString VisualAsset=PrivateRoot.IsEmpty()?Asset:PrivateRoot+TEXT("SM_W04_Mine_")+P.Kind;
        P.Visual=LoadObject<UStaticMesh>(nullptr,*VisualAsset);
        // The original type identity selects query geometry, never the private visual path.
        P.Contact=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/World428/Placed/SM_W04_Mine_")+P.Kind));'''),
        ('        C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(Query?P.Contact:P.Visual);C->SetRelativeTransform(P.Transform);',
         '''        C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(Query?P.Contact:P.Visual);C->SetRelativeTransform(P.Transform);
        if(!Query&&(P.Kind==TEXT("RockC")||P.Kind==TEXT("RockMain"))){
            // Once at creation: keep detail periods at 3m/7.5m as authored instances scale.
            // Macro UV stays unchanged; shared accepted materials are never written.
            auto MI=C->CreateDynamicMaterialInstance(0);
            const double MetresPerUV=P.Kind==TEXT("RockC")?290.:420.;
            MI->SetScalarParameterValue(TEXT("DetailTiling"),MetresPerUV*P.Scale/3.);
            MI->SetScalarParameterValue(TEXT("SecondTiling"),MetresPerUV*P.Scale/7.5);
        }'''),
    ]
    for old, new in changes:
        assert code.count(old) == 1
        code = code.replace(old, new, 1)
    target = E / 'prepared/WayfarerBeltEnvironment.cpp'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(code.replace('\n', '\r\n').encode())
    patch = ''.join(difflib.unified_diff(baseline.splitlines(True), code.splitlines(True),
        fromfile=source.relative_to(L).as_posix(), tofile='prepared/WayfarerBeltEnvironment.cpp'))
    (E / 'prepared/runtime.diff').write_bytes(patch.encode())

    inputs = read(E / 'reuse-inputs.json')
    fields = ('id', 'mesh', 'visualAsset', 'material', 'DetailTiling', 'SecondTiling', 'rollback')
    fixture = dict(task='MAIN585', instances=[{k: r[k] for k in fields} for r in inputs['instances']])
    check_bindings(fixture, inputs)
    probes = []
    bad = copy.deepcopy(fixture)
    bad['instances'][0]['visualAsset'] = inputs['instances'][0]['current']['asset']
    probes.append(('new-macro-on-old-UV-mesh', bad))
    bad = copy.deepcopy(fixture)
    row = bad['instances'][0]
    row['DetailTiling'] /= inputs['instances'][0]['scale']
    probes.append(('instance-scale-not-applied', bad))
    bad = copy.deepcopy(fixture)
    bad['instances'][0]['id'] = inputs['unaffectedIds'][0]
    probes.append(('unapproved-RockB-or-Boulder', bad))
    rejected = []
    for name, bad in probes:
        try:
            check_bindings(bad, inputs)
        except AssertionError:
            rejected.append(name)
        else:
            raise AssertionError('Bad binding accepted: ' + name)
    assert len(rejected) == 3
    for p in Path(__file__).parent.glob('*.py'):
        ast.parse(p.read_text('utf-8'))
    # This is preparation, not a native/runtime claim. Existing query/context/LOD lines stay exact.
    protected = ['if(P.Id.IsEmpty()||Ids.Contains(P.Id)||!Asset.StartsWith(Prefix)||',
        'P.Transform=FTransform(', 'C->SetForcedLodModel(1);', 'Record.Collision=Query?',
        'return SetStellarContext(Id,Enabled);']
    for marker in protected:
        old = [s for s in baseline.splitlines() if marker in s]
        new = [s for s in code.splitlines() if marker in s]
        assert old == new and old, marker
    assert source.read_bytes() == raw
    result = dict(task='MAIN585', passed=True, status='engineering-prepared-awaiting-author-candidate',
        source=dict(path=str(source), sha256=hashlib.sha256(raw).hexdigest()),
        prepared=dict(path=str(target), sha256=sha(target)), instances=22, references=sha(E / 'reuse-inputs.json'),
        rejectedKnownFailures=rejected, pythonSyntaxPassed=True,
        layoutUnchanged=sha(inputs['layout']['path']) == inputs['layout']['sha256'],
        productionSourceUnchanged=True, sharedAssetsChanged=False,
        installed=False, unrealVerified=False, gpuVerified=False, gameBuildRequired=False,
        personalSaveAccessed=False, liveHandle=None, noProgressTurns=0,
        next='Read frozen author mapping/CPU comparison once; apply prepared diff only after scope review, then one ordinary pair per resolution.')
    write(E / 'preparation.json', result)
    write(E / 'binding-probes.json', dict(passed=True, positive='synthetic exact22 mapping, not author approval',
        negativeCases=rejected, scripts={p.name: sha(p) for p in Path(__file__).parent.glob('*.py')}))
    block = '''MAIN585 工程准备 N585-01：22实例输入/源SHA/两项物理尺度已锁定，绑定检查能拒绝新宏观图误配旧UV网格、忘乘实例缩放、越界改RockB/Boulder三种具体错误；工具定向正反例通过。prepared/runtime.diff只分离私有可见路径与原Placed query，参数在组件创建时设置一次，保持位置/碰撞/LOD/显隐代码不变。该差异仅存在证据目录，未改生产运行时代码，未编译/原生/GPU，也未生成新游戏版本。

作者冻结映射与一组对照仍待交；不把派工记录当运行进程，不重跑已验RockC/RockMain导入。准备记录RockEnvironment585/preparation.json；收到同SHA交接后复用本检查和原普通四图流程。桌面MAIN584保持，个人档/Unity/冻结包未动。
'''
    for p in (L / 'Docs/ArtRequests.md', L.parent / 'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p, '## MAIN584 · RockMain 单件', block, identity='MAIN585 工程准备 N585-01')
    print('Prepared private22 visual substitution; 3 realistic bad mappings rejected; production unchanged.')


if __name__ == '__main__':
    main()
