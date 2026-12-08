import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import shared_markdown as md
E=L/'Automation/Evidence/Interstellar491';current=read(E/'native-current.json');out=Path(current['folder'])
r=read(out/'scene-result.json');assert current['passed'] and r['passed']
assert all(sha(L/n)==v for n,v in current['candidateHashes'].items())
previous=read(L/'Automation/Evidence/Interstellar490/cleanup-provenance.json')
kept={Path(x['retained']).name:x['retained'] for x in previous['files']};files=[]
for p in (out/'host-rollback').iterdir():
 q=Path(kept[p.name]);assert sha(p)==sha(q)
 files.append(dict(path=str(p),retained=str(q),sha256=sha(p),bytes=p.stat().st_size))
write(E/'cleanup-provenance.json',dict(host=previous['host'],files=files))
s=(L/'Tools/Interstellar490/cleanup.ps1').read_text('utf-8').replace('Interstellar490','Interstellar491').replace('MAIN490','MAIN491').replace('$rows.Count -ne 8','$rows.Count -ne 4')
(H/'cleanup.ps1').write_text(s,encoding='utf-8',newline='\n')
write(E/'review.json',dict(task='MAIN491',status='native-scene-verified',checks=len(r['checks']),
 candidateHashes=current['candidateHashes'],receipts={str(out/n):sha(out/n) for n in ('scene-result.json','scene-values.json','world-art.json','world-context.json','asset-inputs.json','scene-safety.json','host-restored.json')},
 values=read(out/'scene-values.json'),reusedEconomicProof=dict(path=str(L/'Automation/Evidence/Interstellar490/review.json'),sha256=sha(L/'Automation/Evidence/Interstellar490/review.json')),
 productionSourceUnchanged=True,hostRestored=True,personalSaveAccessed=False,installed=False,gpuVerified=False,newImages=[],
 limits=['No ordinary-client clicks, GPU appearance or publication yet','Reused Beichen geometry is the first foreign port layout; no new station assets','Only K01 measured physical approach here; C03 presentation is not certified']))
block='''## MAIN491 · 工业港场景与星系显示归属（Codex，2026-11-12）

隔离候选在实际WayfarerPlay地图通过18项定向检查。工业港复用41个已安装WORLD428模块，独立根/41碰撞，源港与外地港不重叠启用；实测K01整船直进近及停机坪地面成立。外国星系不显示青禾/月体/母巨星或地表；沿用现有恒星材质、独立本地星位。跨星系读取已提交源港，出口保存后才切换，不跨参考系插值；暂停和三视角切换保持量子层的状态。工业港只开放贸易，明确拒绝旧改装和委托报价。

制造/存储/经济链未变，复用MAIN488–490，不重复全链。真实地图NullRHI通过不代表GPU外观或普通客户端已验；下一步做同一普通候选的制造入口、航道、外港贸易与重进实拍。当前终末地仍运行，GPU暂缓。桌面/编辑器MAIN483；生产源、个人档、Unity、作者包不改。Claude P15原任务未变，不重复派工。本轮无新图。

回执Interstellar491/review.json；测试结束，宿主源/资产/二进制恢复。只清本次4个有Cold473同SHA副本的回退文件，唯一证据和热缓存保留。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
 md.replace_section(p,'## MAIN491 · 工业港场景与星系显示归属','## MAIN490 · 工业港首条跨星系贸易往返',block+'\n\n')
print('MAIN491 native scene recorded; four duplicate backups ready for cleanup plan')
