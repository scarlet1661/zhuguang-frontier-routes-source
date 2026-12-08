"""Record the fixed MAIN249 result without changing any author or production asset."""
from pathlib import Path
import json,hashlib,importlib.util,sys
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent
OUT=LAB/'Automation/Evidence/Turret249-20261030'
ART=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/staging-p0-collision-fix'
def J(p):return json.loads(p.read_text('utf-8-sig'))
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def W(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf-8')
def relative(p):return p.relative_to(ROOT).as_posix()
def main():
    run=J(OUT/'native-run.json');ev=Path(run['evidence'])
    assert run['passed'] and run['state']=='completed' and run['pid'] is None
    assert run['productionUnchanged'] and run['packageUnchanged']
    before=J(OUT/'package-before.json')
    after={p.relative_to(ART).as_posix():H(p) for p in ART.rglob('*') if p.is_file()}
    assert before==after and len(after)==34
    assert H(ART/'SHA256SUMS.txt')=='9a184b660735208334491dcfb3e92cdd7b75062a1d56b4be73276c5990052ffe'
    author=J(OUT/'author.json');ind=J(OUT/'independent.json');assert author['pass'] and ind['passed']
    assert ind['budgets']['T2']['shapes']<=24 and ind['budgets']['T2']['maxExtremeVertices']<=64
    assert all(x['outsideRejected'] for x in ind['negative'])
    native={}
    for phase in ('create','reload'):
        r=J(ev/(phase+'-result.json'));assert r['passed'] and all(x['passed'] for x in r['checks'])
        native[phase]=dict(checks=len(r['checks']),sitePoseSamples=len(r['queries']),
            surfaceQueries=sum(x['detail']['points'] for x in r['checks'] if 'surface collision coverage' in x['name']),
            maxDistanceCm=max(x['detail']['maxDistanceCm'] for x in r['checks'] if 'surface collision coverage' in x['name']))
    spec=importlib.util.spec_from_file_location('verify248',LAB/'Tools/Verify-Turret248.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    protected=m.snap();assert protected==J(ev/'production-before.json')
    old=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/staging-p0/SHA256SUMS.txt'
    assert H(old)=='fa12e7e6da6d1b59d40d1e9bf28aa20a7b8ee94afe8b7f4a4acea02441ac9c96'
    sources=[ART/'SHA256SUMS.txt',ART/'data/collision-proposal.json',old,LAB/'Docs/ArtContracts/ART-GP-010-K01-defense-P1-main248.json',OUT/'author.json',OUT/'independent.json',OUT/'native-plan.json',ev/'create-result.json',ev/'reload-result.json',LAB/'Tools/Turret249-native.py']
    receipt=dict(id='ART-GP-010-K01-defense-collision-main249-review',date='2026-10-30',
        decision='E248-01关闭：表面覆盖修复通过CPU独立复算和隔离原生碰撞创建、保存、重开查询。T2预算通过；不代表最终安装或完整游戏扫掠通过。',
        received=dict(path=relative(ART),files=34,hashEntries=33,sha256sums=H(ART/'SHA256SUMS.txt'),sharedDeliveryEntryAtStart=False,packageBeforeAfterIdentical=True),
        authorCpu=dict(passed=author['passed'],total=author['total']),independentCpu=dict(coverage=ind['coverage'],budgets=ind['budgets'],negative=ind['negative']),
        native=dict(passed=True,host=run['host'],evidence=relative(ev),phases=native,
            method='真实Chaos凸包：两安装位各11姿态、原网格顶点/面心最近点；ready/stowed/yaw-positive逐形状射线与0.2cm球扫掠，并以外部射线反例验证。重新启动原生进程后重复。',
            sourceMeshGeometryUnchanged=True,enginePointNormalization='仅剔除严格冗余的共面/内部点，不改变凸包。输入最大69点，实际极点最多64；全部独立半空间复核。',
            profile='仅查询Visibility；Pawn/Camera忽略，不模拟物理、不生成重叠。StaticMeshComponent需Custom并关闭use_default_collision，否则重开会恢复网格默认通道。',
            scope='独立Assembly物理场景；不是完整游戏门梯连续扫掠，也不是GPU或实机游玩。',
            warning='仅Python废弃API别名警告；未发现碰撞烹饪错误。成功证据对应留存脚本SHA，不为了消除无害别名重复测试。'),
        authorRepair=dict(blockers=[],closed=['E248-01'],instructions='不要求重复出包。冻结本包；T1仅对照，43形状未通过P1的24形状预算，T2为22形状。不要为了备选T1或输入冗余点做无必要模型返修。'),
        engineeringPending=['G5：当前完整游戏、最新替换件和门梯/货梯/入口门的运动扫掠；MAIN248仅归档oracle预筛。','D5热区、D7承力/检修、线缆/驱动/供弹供能及最终射界。','G1/G2仅MAIN248契约planned，本轮未实现/启用遭遇后端或开火。','P1材质/LOD及GPU真实画面；本轮无GPU截图。'],
        nextMajor='继续MAIN248的ART-GP-010-P1-A：四角色材质、稳定分件装配/挂点、LOD输出与失败停止生产链；12个heldShells保持P0几何。',
        flags=dict(cpuVerified=True,nativeCollisionVerified=True,fullGameSweepVerified=False,gpuVerified=False,installed=False,desktopChanged=False,gameplayChanged=False,personalSaveAccessed=False,unityChanged=False,authorPackageChanged=False),
        protection=dict(productionFileCount=len(protected),productionUnchanged=True,originalP0Unchanged=True),
        sources={relative(p):H(p) for p in sources})
    W(LAB/'Docs/ArtContracts/ART-GP-010-K01-defense-collision-main249-review.json',receipt)
    W(OUT/'package-after.json',after)
    W(OUT/'assets.json',{p.relative_to(Path(run['host'])).as_posix():H(p) for p in (Path(run['host'])/'Content/Turret249').rglob('*') if p.is_file()})
    W(OUT/'completion.json',dict(task='MAIN249',accepted='CPU and isolated native collision',native=run,productionUnchanged=True,productionFileCount=len(protected),packageUnchanged=True,gpuVerified=False,installed=False,cleanupPending=True))
    print(json.dumps(dict(receipt=receipt['id'],author=author['passed'],native=native,productionFiles=len(protected)),ensure_ascii=False))
if __name__=='__main__':main()
