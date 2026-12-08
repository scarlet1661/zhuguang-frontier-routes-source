"""Generate launch entries from installed identities, not from folder names or last build time."""
import argparse,base64,datetime,json,os,re,subprocess,sys
from pathlib import Path
from builds import BUILDS, EV, LAB, OUT, digest, load, safe, write
from public_release import label
DOC=LAB/'Docs/当前版本.md'
def shortcuts():
    ps="""[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);$d=[Environment]::GetFolderPath('DesktopDirectory');$s=New-Object -ComObject WScript.Shell;$f=Join-Path $d '逐光：边境航线.lnk';if(Test-Path -LiteralPath $f){$v=$s.CreateShortcut($f);@{path=$f;target=$v.TargetPath}|ConvertTo-Json -Compress}else{'{}'}"""
    r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',base64.b64encode(ps.encode('utf-16le')).decode()],capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    link=json.loads(r.stdout.decode('utf-8-sig'))
    return shortcut_identity(link,latest('*/desktop-installation.json'))

def shortcut_identity(link,receipts):
    """COM may relocate a target under the sandbox profile. Recover only from exact installed link bytes."""
    if not link.get('path') or (link.get('target') and Path(link['target']).is_file()):return link
    path=Path(link['path'])
    if not path.is_file():return link
    identity=digest(path)
    for receipt in receipts:
        installed=load(receipt)
        for row in installed.get('links',[]):
            if Path(row.get('path',''))==path and row.get('sha256','').lower()==identity:
                target=row.get('target') or installed.get('executable')
                if target and Path(target).is_file():
                    return dict(link,target=target,identityMethod='unchanged-installed-shortcut-sha256',
                        shortcutSHA256=identity,identityReceipt=str(receipt))
    return link
def select(cases,sha,key):
    for p in cases:
        d=load(p)
        if key(d)==sha:return d,p
    return {},None
def installed_game(cases,root,rel,exe_sha):
    matches=[]
    for receipt in cases:
        record=load(receipt)
        if record.get('installed') and Path(record.get('target',''))==root and record.get('hashes',{}).get(rel)==exe_sha:
            matches.append((record,receipt))
    if len(matches)<2:return matches[0] if matches else ({},None)
    # A content-only update shares its executable with its rollback.
    manifests=[record['hashes'] for record,_ in matches]
    actual={}
    for name in set().union(*manifests):
        if len({m.get(name) for m in manifests})>1:
            path=safe(root/name,root)
            actual[name]=digest(path) if path.is_file() else None
    for record,receipt in matches:
        if all(record['hashes'].get(n)==v for n,v in actual.items()):return record,receipt
    return {},None
def latest(pattern):
    return sorted(EV.glob(pattern),key=lambda p:p.stat().st_mtime_ns,reverse=True)
def ref(p):return '<'+os.path.relpath(p,DOC.parent).replace('\\','/')+'>'
def generate():
    rows=[]
    def add(role,ver,path,proof,details):rows.append(dict(role=role,version=ver,path=str(path) if path else None,proof=str(proof) if proof else None,details=details))
    cfg=(LAB/'Config/DefaultEngine.ini').read_text('utf-8-sig')
    level=re.search(r'^EditorStartupMap=(.+)$',cfg,re.M)[1].strip()
    dl=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
    # Editor verification may complete before a GPU-gated desktop release.
    editorReceipts=latest('*/installed-final.json')+[p for p in latest('*/editor-installation.json') if load(p).get('installed') and load(p).get('verified')]
    ed,ep=select(sorted(editorReceipts,key=lambda p:p.stat().st_mtime_ns,reverse=True),digest(dl),lambda r:r.get('module',{}).get('sha256'))
    add('Unreal 编辑器',ed.get('task','模块未匹配回执'),LAB/'逐光：边境航线.uproject',ep,'默认地图 '+level.split('/')[-1]+'；编辑器模块版本与试玩版分别记录。')
    live=BUILDS/'Wayfarer-Playable-273/Windows';rel='WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
    live_sha=digest(live/rel)
    game,gp=installed_game(latest('*/*/installed.json'),live,rel,live_sha)
    link=shortcuts()
    desk,dp=({},None)
    if link.get('target'):
        t=Path(link['target'])
        if t.is_relative_to(BUILDS) and safe(t,BUILDS).is_file():
            at_live=t==live/rel
            desk,dp=select(latest('*/desktop-installation.json'),live_sha if at_live else digest(t),
                lambda r:r.get('executableSha256') if Path(r.get('executable',''))==t and
                (not at_live or (game and r.get('task',f"MAIN{r.get('version')}")==game['task'])) else None)
    desktopVersion=(f"MAIN{desk['version']}" if 'version' in desk else '-'.join(Path(desk['executable']).relative_to(BUILDS).parts[0].split('-')[-2:])) if desk else '未匹配'
    detail='快捷方式完整 SHA 与已安装回执一致，目标程序哈希匹配；未启动游戏。' if link.get('identityMethod') else '读取 Windows 桌面快捷方式的实际目标，未启动游戏。'
    if desk.get('publicVersion'): desktopVersion=label(desk)
    add('桌面快捷方式',desktopVersion,link.get('path'),dp,detail)
    if game and digest(live/'逐光.exe')!=game['hashes']['逐光.exe']:raise ValueError('unexpected portable launcher')
    add('本机可玩版',label(game) if game.get('publicVersion') else game.get('task','未匹配'),live/'逐光.exe',gp,'目录名沿用 273，同程序版本按有差异的安装文件核对。')
    summaries=sorted((i for i in OUT.glob('share-*.json') if i.stem[6:].isdigit()),key=lambda p:int(p.stem[6:]),reverse=True)
    if summaries:
        sp=summaries[0];z=load(sp);path=Path(z['zip']);v=int(sp.stem[6:])
        ok=path.is_file() and digest(path)==z['archiveSHA']
        add('发送给别人',f'MAIN{v}' if ok else '压缩包身份不符',path if ok else None,sp,'发送整个 ZIP，解压后运行 Windows/逐光.exe。')
        qa=OUT/('share-qa' if v==288 else f'share-qa-{v}')
        for h in (1080,720):
            ar=qa/f'flight{h}.json'
            if not ar.is_file():continue
            r=load(ar);out=Path(r['output']);img=out/'flight-29-04-on.png'
            if ok and r['passed'] and r['sha256']==load(Path(z['sourceReceipt']))['hashes'][rel] and img.is_file() and load(out/'status.json')==r:
                add('分发包实拍',f'MAIN{v} · {h}p',img,ar,'从分发包解压件、独立档、实际游戏视口录得。');break
    if dp:
        ar=(gp.parent if gp and gp.parent.parent==dp.parent else dp.parent/'normal')/'flight1080.json'
        if ar.is_file():
            r=load(ar);out=Path(r['output']);img=out/'flight-28-02-on.png'
            if r['passed'] and r['sha256']==desk['executableSha256'] and img.is_file() and load(out/'status.json')==r:
                add('桌面版实拍',desktopVersion+' · 1080p',img,ar,'与桌面实际程序 SHA 一致，使用独立档拍摄。')
    timing=OUT/'shipping/ready.json'
    if timing.is_file():
        q=load(timing);exe=timing.parent/Path(rel).name
        assert q['testOnly']
        add('计时测试专用',q['task']+' QA' if exe.exists() and digest(exe)==q['exeSHA'] else '未保留程序',None,timing,'只从受保护的 QA 工具运行，不能作为发给玩家的版本。')
    write(OUT/'versions.json',dict(entries=rows))
    md=['# 逐光当前版本','', '由 Tools/Workflow/versions.py 根据实际快捷方式、文件哈希及安装回执生成。','', '| 用途 | 版本 | 实际入口 | 核对 |','|---|---|---|---|']
    for r in rows:
        path=r['path'];proof=r['proof']
        line=('['+Path(path).name+']('+ref(path)+')') if path else '无玩家入口'
        evidence=('[回执]('+ref(proof)+') ') if proof else ''
        md.append(f"| {r['role']} | {r['version']} | {line} | {evidence}{r['details']} |")
    doc='\n'.join(md)+'\n'
    if not DOC.exists() or DOC.read_text('utf-8')!=doc:DOC.write_text(doc,encoding='utf-8')
    from start import refresh
    refresh()
    return rows
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();rows=generate()
    if o.check:
        by={r['role']:r for r in rows}
        assert all(by[k]['proof'] and Path(by[k]['path']).is_file() for k in ('桌面快捷方式','本机可玩版','发送给别人','Unreal 编辑器','分发包实拍'))
        assert by['计时测试专用']['path'] is None and all(by[k]['version']!='未匹配' for k in ('桌面快捷方式','本机可玩版'))
        assert select([], 'absent',lambda r:r)==({},None)
        write(OUT/'version-check.json',dict(passed=True,entries=rows))
    print([(x['role'],x['version']) for x in rows])
