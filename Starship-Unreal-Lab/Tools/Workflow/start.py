"""Regenerate short working index. Long logs and the author's board stay authoritative."""
import argparse, hashlib, os, re
from pathlib import Path
from builds import LAB, OUT, digest, load, write
DOC=LAB/'Docs/开发入口.md'
ART=LAB.parent/'Starship-Interior'
LOG=ART/'docs/并行开发.md'; BOARD=LAB/'Docs/ArtRequests.md'
RECEIPTS=[
 ('构建归类与相同文件合并','intern-applied.json'),('公开包与调试符号分开','share-qa/symbols.json'),
 ('重作业内存与并发准入','memory-admission.json'),('按改动选择测试，发布从严','test-routing.json'),
 ('游戏实拍分级保留','media-check.json'),('Blender 分层续跑与坏帧恢复','frame-cache-check.json'),
 ('热缓存保留、关闭后回收','cache-check.json'),('同航程计时与截图分开','shipping/timing.json'),
 ('GPU 验收排队与去重','gpu-queue-live.json'),('Claude 冻结交接与差异','handoff-check.json'),
 ('共用清理边界','cleanup-check.json'),('按真实程序生成版本入口','version-check.json'),
 ('当前工作索引','start-check.json')]
def first(path):
    for i,l in enumerate(path.read_text('utf-8-sig').splitlines(),1):
        if re.match(r'^#{1,4}\s+.*MAIN[- ]?\d+',l,re.I):return i,l.lstrip('# ').strip()
    raise ValueError('No current MAIN heading in '+str(path))
def rel(p):return os.path.relpath(p,DOC.parent).replace('\\','/')
def link(title,p):return '['+title+'](<'+rel(p)+'>)'
def save_text(p,t):
    if p.exists() and p.read_text('utf-8')==t:return
    tmp=p.with_suffix('.new-'+__import__('uuid').uuid4().hex);tmp.write_text(t,encoding='utf-8');os.replace(tmp,p)
def render():
    from handoff import catalog
    li,lh=first(LOG);bi,bh=first(BOARD);v=load(OUT/'versions.json')['entries'];art=catalog()
    copy_rules=LAB/'Docs/文案评审/玩家界面文案必读.md'
    policy=LAB/'Docs/开发与验收精简方案.md'
    handoff=LAB/'Docs/开发交接/当前.md'
    anchors=[LOG,BOARD,OUT/'versions.json',LAB/'Docs/总体策划.md',LAB/'Docs/游戏设定.md',copy_rules,policy,handoff]
    src={rel(x):digest(x) for x in anchors}
    recent='、'.join(f"{r['role']} {r['version']}" for r in v[:4])
    lines=['# 逐光开发入口','','**先看什么**','',
        '- '+link('Codex 与 Claude 当前交接',handoff)+'。优先读顶部共享段。正在进行的任务和暂停状态以实时回执及玩家最新决定为准。',
        '- '+link('玩家界面文案必读',copy_rules)+'。界面出样、接入和验收前阅读，按 720p / 1080p 无标注玩家图检查。',
        '- '+link('开发与验收精简方案 · MAIN394',policy)+'。按风险选择检查与代表图，完整同版证据复用；充分通过即交付。',
        '- '+link('共享日志',LOG)+f' 第 {li} 行：{lh}。查具体结论、占用和未完成项只展开相关条目。',
        '- '+link('历史美术任务',BOARD)+f' 第 {bi} 行：{bh}。当前工单在 Automation/WorkRelay/desktop/jobs，按回执确认交付。',
        '- '+link('总体策划',anchors[3])+' · '+link('游戏设定',anchors[4])+' · '+link('实际游戏入口与实拍',LAB/'Docs/当前版本.md')+'。'+recent+'。',
        '- '+link('Claude 冻结包登记',LAB/'Automation/ArtHandoffs')+' · '+link('长渲染关键帧',OUT/'render-handoff.json')+'。飞行动感交接：'+art['flight02']['status']+'，发现目录不等于验收。',
        '', '**常用入口**','','- 开工/交接运行 `python Tools/Workflow/start.py refresh`；只看索引是否过期用 `status`。长日志保留原位。',
        '- 图形验收用 `gpu_queue.py status / drain`；普通流程不接管键鼠。清理先走 Plan，使用共用边界 CleanupScope.ps1。',
        '', '**MAIN290 的十三项验收**','']
    for i,(label,f) in enumerate(RECEIPTS,1):lines.append(f'{i}. '+link(label,OUT/f))
    output='\n'.join(lines)+'\n'
    return output,dict(sources=src,indexSHA=hashlib.sha256(output.encode()).hexdigest(),activeLog=lh,activeArt=bh)
def refresh():
    out,state=render();save_text(DOC,out);write(OUT/'start-state.json',state);return state
def status():
    out,state=render()
    return DOC.is_file() and DOC.read_text('utf-8')==out and (OUT/'start-state.json').is_file() and load(OUT/'start-state.json')==state
def check():
    assert status();s=load(OUT/'start-state.json')
    for label,name in RECEIPTS[:-1]:assert (OUT/name).is_file(),name
    for path in s['sources']:assert (DOC.parent/path).resolve().is_file()
    txt=DOC.read_text('utf-8');assert len(txt.splitlines())<46
    # Verify changes to source content/heading invalidate the index using a separate scratch file.
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        global LOG
        original=LOG
        try:
            t=Path(d)/'log.md';t.write_text('## MAIN900 synthetic\n',encoding='utf-8');LOG=t
            assert not status() and 'MAIN900' in render()[1]['activeLog']
        finally:LOG=original
    assert status()
    write(OUT/'start-check.json',dict(passed=True,linkedChecks=13,staleChangeDetected=True,lines=len(txt.splitlines()),authoritativeSources=s['sources']))
    refs=re.findall(r'\]\(<([^>]+)>\)',txt)
    assert all((DOC.parent/r).exists() for r in refs),'broken link'
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('action',choices=['refresh','status','check']);o=a.parse_args()
    if o.action=='refresh':
        from versions import generate
        generate()
    elif o.action=='status':print('current' if status() else 'stale');raise SystemExit(0 if status() else 1)
    else:check();print('validated 13 entries, stale detection and links')
