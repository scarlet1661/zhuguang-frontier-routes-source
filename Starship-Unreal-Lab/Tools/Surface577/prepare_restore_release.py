"""Plan only the observed r7 packaging regression and its normal-client proof."""
import ast,sys
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,E,read,write,ref,sha
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
from Surface577.check_supports import STATES

O=E/'normal-r8'
assert not O.exists()
bad=read(E/'packaged-assembly-r7/review.json')
assert not bad['passed'] and bad['actualInstances']==106 and bad['expectedInstances']==108
assert not bad['unexpected'] and {x['id'] for x in bad['missing']}=={'belt_mine/pad577/baseN','belt_mine/pad577/baseS'}
assert sha(L/'Content/World428/Data/assembly.json')==read(E/'production-supports-install.json')['assemblySHA']
paths=['Tools/UI298/release.py','Tools/Session370/capture.py']
paths += ['Tools/Surface577/'+n for n in ('check_packaged_assembly.py','release_r8.py','capture_r8.py','prepare_restore_release.py')]
for path in paths:ast.parse((L/path).read_bytes())
q=plan.create(paths,task='MAIN577',publish=True,impacts=['visual'],surfaces=1,
    baseline='Automation/Evidence/Surface577/normal-r7/static.json',
    scope_review='Fix demonstrated packaging regression: r7 archive contains the old 106-row world assembly and omits two already-approved visual-only pad supports. Stage the canonical 108-row production assembly independently of evidence folder names, retain the two native assets, and verify the actual cooked UFS table on every >=577 build. No game source, geometry, UV, material, collision, route or save changes. Reuse r6 native geometry/contact proof and r7 hull pictures; current ordinary two-resolution near-support views and original query/arrival assertions prove restoration. No unrelated trade/repair/hull reruns.')
assert not q['fullRegression'] and q['sourceHashes']==read(E/'normal-r7/acceptance-plan.json')['sourceHashes']
O.mkdir();write(O/'acceptance-plan.json',q)
write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True,
    actualOldPackageRejected=ref(E/'packaged-assembly-r7/review.json'),
    productionAssemblySHA=sha(L/'Content/World428/Data/assembly.json'),
    scope='Real old-package omission reproduced. New archive verification and runtime result still pending.'))
block='''MAIN577 工程补充 N577-20：在检查剩余工程项时发现并实证r7封包回归：正式工程为108件，但直接提取r7成品PAK的World428/Data/assembly.json只有106件，缺pad577/baseN、baseS，其他条目相同。原因是release.py把支座与108件表限定在normal-r5/r6；r7退回旧equipment表。N577-18关于“旧支座保持”的描述不成立，r7宽收边实拍仍有效，不重验；原r6支座资源/几何验收保持。

已移除按证据目录名限定的分支及旧106件覆盖，>=577封包读正式装配表；封包完成后直接提取实际UFS表，与本轮正式输入比较，不一致即停止发布。准备r8，仅复用现有两档支座同位前后图和原query/到港断言，不重导入/重建网格，不改玩法或存档。失败原包与提取证据保留在Surface577/packaged-assembly-r7；普通修复版尚待封包/实拍/桌面切换。

Claude机匣source-drive-material-p3已出现制作源，但没有冻结候选，不验初稿、不改其文件；原N577-19主备继续。母岩/玻璃旧诊断不重复，无新增作者任务或第三次美术尝试。个人档、Unity与冻结包不动。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(p,'## MAIN576 · 砾环大型母岩已验收并更新桌面（Codex，2026-11-15）',block,identity='MAIN577 工程补充 N577-20：')
    raw=p.read_bytes();s=raw.decode('utf8');old=next(x for x in s.splitlines() if x.startswith('**当前有效状态（N577-19'))
    new='**当前有效状态（N577-20，2026-11-16）**：r7宽收边已验；另实证r7封包漏掉已验的两件泊位支座，正在修复封包为r8并补必要两档实拍。正式工程108件表与旧资源未损坏。Claude两件发动机机匣主项继续，未见冻结候选。整体质感目标未完成。下方旧记录按时序保留。'
    md.atomic_write(p,md.crlf(s.replace(old,new,1)),expected=raw)
print(q['requiredChecks'])
