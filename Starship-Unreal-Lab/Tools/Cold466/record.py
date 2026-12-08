"""Record only this experiment; preserve the pending ordinary release and art task."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cold466'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import insert_before,atomic_write,crlf

def main():
    current=read(E/'native-current.json');folder=Path(current['folder'])
    assert current['passed'] and current['hostRestored'] and sources()==read(folder/'source-hashes.json')
    r=read(folder/'native.json');data=read(folder/'comparison.json');assert r['passed'] and data['passed']
    for label in ('compile','thermal'):
        guard=read(folder/(label+'-safety.json'));assert guard['exitCode']==0 and guard['windows']==0 and guard['endpoints']==0
    capture.OUT=E;_,gate=capture.gate()
    cleanup=read(E/'cleanup.json');assert cleanup['completed']
    rows={(x['ship'],x['response']):x for x in data['outcomes']}
    def sample(ship,response,seconds):return next(x for x in rows[ship,response]['timeline'] if x['seconds']==seconds)
    review=dict(task='MAIN466',scope='Native equal-exposure thermal and projected invoice experiment; not flight, actual paid settlement or GPU acceptance.',
        passed=True,native=str(folder/'native.json'),nativeSHA256=sha(folder/'native.json'),comparison=str(folder/'comparison.json'),comparisonSHA256=sha(folder/'comparison.json'),
        inputs=read(folder/'inputs.json'),current90Seconds={name:sample(name,'none',90) for name in ('C03-current','K01-current','K01-cold-max')},
        firstLossSeconds={name:rows[name,'none']['firstQualityLossSeconds'] for name in ('C03-current','K01-current','K01-cold-max')},
        finding='C03 currently has no independent cooling advantage. The existing90s emergency cooling produces identical C03/K01 thermal results at equal response. Automatic activation alone is not a sustained redundant cooling plant.',
        proposedNext='After current playable acceptance, prototype C03 dual cooling with persistent fault repair exit; user preference on failure-speed tradeoff requested, no balance values frozen.',
        authorTask='MAIN465 exterior material remains unchanged; no extra sample or repack requested.',
        desktop=448,editor=448,ordinary464Pending=True,releaseSHA256=read(L/'Automation/Evidence/Vessel464/normal-r2/plan.json')['normalExecutableSHA'],
        gate=gate,productionSourceUnchanged=True,hostRestored=True,personalSaveAccessed=False,gpuVerified=False,installed=False,noBackgroundTests=True,
        cleanupBytes=cleanup['bytes'],images=read(E/'figures/index.json'),
        harnessCorrection='First attempt correctly rejected fleet switch because test session omitted existing VesselCandidate opt-in. Only harness changed; corrected incremental compile11.88s. Prior failed evidence retained.')
    write(E/'review.json',review);write(L/'Docs/ArtContracts/C03-cold-role-main466-review.json',review)
    old=read(L/'Automation/Evidence/Vessel464/release-status.json');old['latestGate']=gate;old['coldRoleExperiment']=str(E/'review.json');write(L/'Automation/Evidence/Vessel464/release-status.json',old)
    block='''## MAIN466 · 雪鸮冷链角色原生对照（Codex，2026-11-11，工程实验）

MAIN464普通r2仍待图形：当前用户Discovery运行、GPU约90%，未启动客户端、未重新封包。桌面/编辑器仍MAIN448；已生成的r2与39件已验资源保持，空闲后复用。Claude继续MAIN465外观材质和同包绑定回退表，无新返修、无新出图任务，不重开活动踏板。

只在现有隔离NullRHI宿主补雪鸮经营差异证据：以有效独立档取得C03、原红隼（货舱Mk1）和实际购买满隔热/满货舱的冷链红隼；温控实验统一12U冷藏合同、4°C、泵故障、0.05秒步长，比较不处理/立即保冷/30秒后保冷。当前C03与原红隼相同操作下温控完全一致，22.25秒开始货损；满隔热冷链红隼为100.05秒。90秒不处理时，C03品质66.9%、预计净收1346CR，冷链红隼100%、1830CR。此处为现装温控/合同公式的等暴露实验，不是实际航线时间、已到账收入或平均利润，未运行完整航次/画面，也未改变产品规则。

现有应急保冷只有90秒，自动点亮它不能冒充新船持续双机冗余；180秒样本中开启时机还影响预算分配。下一玩法方向为独立备用冷却保障与明确代价，已向用户询问“故障限速”或“代价只在造价”，未冻结数值；先完成当前可玩雪鸮发布。首次实验因夹具未打开既有VesselCandidate而正确拒绝换船，补开该测试入口后增量编译11.88秒并完成对照，不改守卫、不重跑旧核心。

回执Cold466/review.json，原始结果native/20261111-195253-483612/comparison.json；两张附图为原生数据CPU说明，不是游戏实拍。源哈希不变、宿主恢复、无窗口/输入/端点/GPU，独立测试结束；已清262346442字节同SHA重复备份，原始回退、失败证据、有效原始结果均留存，个人档/Unity/作者冻结包未动。N374-01仍随实际UI11。

'''
    marker='## MAIN465 · 雪鸮首版外观材质（Codex派工，2026-11-11）'
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        insert_before(p,marker,block,identity='## MAIN466 · 雪鸮冷链角色原生对照')
    plan=L/'Docs/总体策划.md';raw=plan.read_bytes();assert raw==crlf(raw)
    marker='**船型经营仍未完成**：'.encode();assert raw.count(marker)==1
    note='**MAIN466证据补充**：已用现装C++温控与合同公式做同条件实验。当前雪鸮与原红隼同操作的货损一致，泵故障后约22.25秒开始货损；满隔热冷链红隼约100.05秒。现有90秒应急保冷不是独立双机冗余，不能只自动开启就宣称新船有持续保障。详见Cold466/review.json；仅CPU等暴露结果，不代表实际航时或平均盈利。后续双机保障与故障代价待选择，未改正式玩法，当前仍先完成464实拍发布。\n\n'
    atomic_write(plan,raw.replace(marker,crlf(note)+marker,1),expected=raw)
    print('MAIN466 native evidence, figures and cleanup recorded; MAIN465 unchanged.')

if __name__=='__main__':main()
